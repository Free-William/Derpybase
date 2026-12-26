#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Reality checks: contradictions no single row can show, flagged beside the data and never fixed in it.

Everything the checks know is rows in rows/: parts.csv (what is part of what), bodymap.csv (which code takes a part
away or needs it), ages.csv (codes that belong in an age band), prep.csv (the working tables), rules.csv (one SQL per
check), frames.csv (the trace, step by step, from file and line to flag) and fixes.csv (what a proposed fix would
change, for one flag and for every flag like it). This file only interprets them.

  python reality.py run   --work WORK            # run the checks on a finished load (run.py does this at the end)
  python reality.py trace --work WORK [--out reality.json] [--per-rule 40]
  python reality.py check [--meta META]          # rows are consistent; with --meta, every code is a real code

A flag's id is the rule plus a short hash of its robot and its two pieces of evidence, so it is the same on every
run. A flag whose evidence goes away (the claim was cancelled, the death date corrected) is not deleted: its status
becomes "evidence changed" and r_flag_log says when."""
import argparse
import csv
import fnmatch
import gzip
import hashlib
import json
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
PIPE = os.path.dirname(HERE)
sys.path.insert(0, PIPE)


def rows(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def statements(sql):
    return [s.strip() for s in sql.split(";") if s.strip()]


def flag_id(rule, member, a_chain, b_chain):
    return "%s-%s" % (rule, hashlib.sha256("|".join((rule, member or "", a_chain or "", b_chain or "")).encode()).hexdigest()[:10])


def descendants(parts):
    """(ancestor, descendant) for every part, itself included: taking away an arm takes away its hand."""
    kids = {}
    for p in parts:
        kids.setdefault(p["parent"], []).append(p["part"])
    out = []
    for p in parts:
        stack = [p["part"]]
        while stack:
            x = stack.pop()
            out.append((p["part"], x))
            stack.extend(kids.get(x, []))
    return out


# numbers in the rows are compared as numbers, never as text
NUMERIC = {"min_years": " INTEGER", "max_years": " INTEGER", "min_days": " INTEGER"}


RAW_FEEDS = ("CCLF1", "CCLF2", "CCLF3", "CCLF4", "CCLF5", "CCLF8", "MCD_CLAIMS", "MCD_ROSTER")


def ensure_raw(db):
    """The raw tables the checks read, with every column the layout names: a load may lack a feed, or have made its
    table from fewer columns. A missing column is only ever empty, never invented."""
    cols = {}
    with open(os.path.join(PIPE, "..", "spec", "layouts.csv"), newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["feed"] in RAW_FEEDS:
                cols.setdefault(r["feed"], []).append(r["column"])
    for feed, want in cols.items():
        have = [r[1] for r in db.execute("PRAGMA table_info(raw_%s)" % feed)]
        if not have:
            db.execute("CREATE TABLE raw_%s (%s, _drop, _file, _line INTEGER, _held)" % (feed, ", ".join('"%s"' % c for c in want)))
            continue
        for c in want + ["_held"]:
            if c not in have:
                db.execute('ALTER TABLE raw_%s ADD COLUMN "%s"' % (feed, c))


def install(db):
    """The knowledge rows as tables beside the load, and the flag tables if a saved load predates them."""
    db.execute("CREATE TABLE IF NOT EXISTS c_px (ver, px, day)")
    db.execute("CREATE TABLE IF NOT EXISTS r_flag (flag PRIMARY KEY, rule, kind, member, day, a_chain, a_what, a_day, "
               "b_chain, b_what, detail, found_drop, status, first_run, last_run)")
    db.execute("CREATE TABLE IF NOT EXISTS r_flag_log (run, flag, status, note)")
    ensure_raw(db)
    from run import nd, nx   # the same date and code clean-up conform uses, so a test database reads like a load
    for name, fn in (("nd", nd), ("nx", nx)):
        db.create_function(name, 1, fn, deterministic=True)
    parts, body, ages = rows("parts.csv"), rows("bodymap.csv"), rows("ages.csv")
    for t, cols, data in (("r_part", ["part", "parent", "label", "sex_expected"], parts),
                          ("r_bodymap", ["system", "prefix", "part", "effect", "label", "source"], body),
                          ("r_age", ["system", "prefix", "min_years", "max_years", "kind", "label", "source"], ages),
                          ("r_rule", ["rule", "label", "kind", "reads", "why_not_etl", "plain", "credit"], rows("rules.csv")),
                          ("r_office_billed", ["code", "label", "why"], rows("office_billed.csv")),
                          ("r_repeat", ["grp", "system", "prefix", "min_days", "label", "source"], rows("repeats.csv")),
                          ("r_trait", ["grp", "prefix", "value", "label", "source"], rows("traits.csv"))):
        db.execute("DROP TABLE IF EXISTS %s" % t)
        db.execute("CREATE TABLE %s (%s)" % (t, ", ".join(c + NUMERIC.get(c, "") for c in cols)))
        db.executemany("INSERT INTO %s VALUES (%s)" % (t, ",".join("?" * len(cols))), [[r[c] for c in cols] for r in data])
    db.execute("DROP TABLE IF EXISTS r_desc")
    db.execute("CREATE TABLE r_desc (anc, des)")
    db.executemany("INSERT INTO r_desc VALUES (?,?)", descendants(parts))
    for t in ("raw_CCLF2", "raw_CCLF3", "raw_CCLF5", "raw_MCD_CLAIMS"):
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (t,)).fetchone():
            cols = {"raw_CCLF2": "cur_clm_uniq_id, clm_line_prod_rev_ctr_cd",
                    "raw_CCLF3": "cur_clm_uniq_id, clm_val_sqnc_num, clm_prcdr_cd, clm_prcdr_prfrm_dt",
                    "raw_CCLF5": "cur_clm_uniq_id, clm_pos_cd, clm_line_hcpcs_cd",
                    "raw_MCD_CLAIMS": "claim_id"}[t]
            db.execute("CREATE TABLE %s (%s, _drop, _file, _line INTEGER, _held)" % (t, cols))


def run(db, label=None):
    """Run every check over the whole load; returns {rule: open flags}."""
    install(db)
    last = db.execute("SELECT max(drop_month) FROM c_ver").fetchone()[0] or ""
    label = label or last
    db.execute("BEGIN")
    for step in rows("prep.csv"):
        for s in statements(step["sql"]):
            db.execute(s)
    seen, counts = set(), {}
    kinds = {r["rule"]: r["kind"] for r in rows("rules.csv")}
    for r in rows("rules.csv"):
        hits = db.execute(r["sql"]).fetchall()
        counts[r["rule"]] = len(hits)
        for hit in hits:
            # a rule may return a ninth column: this flag's own kind (R06 makes questions and verdicts)
            member, day, a_chain, a_what, a_day, b_chain, b_what, detail = hit[:8]
            kind = hit[8] if len(hit) > 8 and hit[8] else kinds[r["rule"]]
            f = flag_id(r["rule"], member, a_chain, b_chain)
            if f in seen:
                continue
            seen.add(f)
            found = db.execute("SELECT max(drop_month) FROM r_cc WHERE chain IN (?, ?)", (a_chain or "", b_chain)).fetchone()[0]
            old = db.execute("SELECT status FROM r_flag WHERE flag = ?", (f,)).fetchone()
            if old is None:
                db.execute("INSERT INTO r_flag VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (f, r["rule"], kind, member, day, a_chain, a_what, a_day, b_chain, b_what, detail,
                            found, "open", label, label))
                db.execute("INSERT INTO r_flag_log VALUES (?,?,?,?)", (label, f, "open", "first seen"))
            else:
                status = old[0] if old[0] == "answered" else "open"
                if old[0] != status:
                    db.execute("INSERT INTO r_flag_log VALUES (?,?,?,?)", (label, f, status, "evidence is back"))
                db.execute("UPDATE r_flag SET day = ?, a_what = ?, a_day = ?, b_what = ?, detail = ?, found_drop = ?, "
                           "status = ?, last_run = ?, kind = ? WHERE flag = ?", (day, a_what, a_day, b_what, detail, found, status, label, kind, f))
    for (f,) in db.execute("SELECT flag FROM r_flag WHERE status = 'open'").fetchall():
        if f not in seen:
            db.execute("UPDATE r_flag SET status = 'evidence changed', last_run = ? WHERE flag = ?", (label, f))
            db.execute("INSERT INTO r_flag_log VALUES (?,?,?,?)", (label, f, "evidence changed",
                                                                   "the check no longer finds it: a claim was replaced or cancelled, or a roster changed"))
    db.execute("COMMIT")
    return counts


# ------------------------------------------------------------------ trace
def frame(db, sql, params):
    need = {k: v for k, v in params.items() if ":" + k in sql}
    cur = db.execute(sql, need)
    cols = [d[0] for d in cur.description]
    data = cur.fetchmany(60)
    return cols, [list(r) for r in data]


def trace_one(db, flag, frames, fixes):
    f = dict(zip([d[0] for d in db.execute("SELECT * FROM r_flag LIMIT 0").description],
                 db.execute("SELECT * FROM r_flag WHERE flag = ?", (flag,)).fetchone()))
    src = {}
    for side in ("a", "b"):
        ch = f[side + "_chain"]
        s = db.execute("SELECT src FROM r_cc WHERE chain = ?", (ch,)).fetchone() if ch else None
        src[side] = s[0] if s else None
    base = {"flag": flag, "member": f["member"], "a_chain": f["a_chain"] or "", "b_chain": f["b_chain"] or "",
            "b_code": f["b_what"] or "", "day": f["day"] or ""}
    steps = []
    for side in ("a", "b", "member", "rows", "flag", "impact"):
        if side in ("a", "b") and not src[side]:
            continue
        for fr in frames:
            if fr["side"] != ("a" if side in ("a", "b") else side):
                continue
            if side in ("a", "b") and fr["src"] not in ("*", src[side]):
                continue
            params = dict(base, chain=f[side + "_chain"] if side in ("a", "b") else "")
            cols, data = frame(db, fr["sql"], params)
            steps.append({"side": side, "stage": fr["stage"], "caption": fr["caption"], "empty": fr["empty"],
                          "columns": cols, "rows": data})
    fx = []
    for x in fixes:
        if x["rule"] != f["rule"]:
            continue
        cols, data = frame(db, x["sql"], base)
        fx.append({"fix": x["fix"], "scope": x["scope"], "label": x["label"], "what_changes": x["what_changes"],
                   "columns": cols, "rows": data})
    return {"flag": f, "src": src, "steps": steps, "fixes": fx}


def planted(answer):
    """The answer key's ledger of planted reality cases, mapped to claim ids as the files carry them."""
    p = os.path.join(answer or "", "reality_planted.csv.gz")
    if not answer or not os.path.exists(p):
        return []
    with gzip.open(p, "rt", newline="", encoding="utf-8") as fh:
        cases = list(csv.DictReader(fh))
    wanted = {cid for case in cases for cid in case["claims"].split()}
    vers = {}
    with gzip.open(os.path.join(answer, "claim_versions.csv.gz"), "rt", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["claim_id"] in wanted:
                vers[r["claim_id"]] = r["cur_clm_uniq_id"]
    for c in cases:
        c["files_ids"] = " ".join(vers.get(x, "") for x in c["claims"].split())
    blind = os.path.join(answer, "reality_blind_antigravity.csv")
    if os.path.exists(blind):
        with open(blind, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                cases.append({"scenario": r["scenario"], "buster": "AG", "member_id": r["member_id"],
                              "claims": r["internal_claim_ids"].replace("|", " "), "first_day": r["first_day"],
                              "last_day": r["last_day"], "label": r["title"],
                              "files_ids": r["cclf_claim_ids"].replace("|", " ")})
    return cases


def trace(db, per_rule=40, answer=None):
    install(db)
    frames, fixes = rows("frames.csv"), rows("fixes.csv")
    cases = planted(answer)
    want_ids = {x for c in cases for x in c["files_ids"].split()}
    picked = []
    for r in rows("rules.csv"):
        ids = [x for (x,) in db.execute("SELECT flag FROM r_flag WHERE rule = ? ORDER BY day, flag", (r["rule"],))]
        mine = []
        if want_ids:
            mine = [x for (x,) in db.execute(
                "SELECT DISTINCT f.flag FROM r_flag f JOIN r_cc c ON c.chain IN (f.a_chain, f.b_chain) "
                "WHERE f.rule = ? AND c.ver IN (%s)" % ",".join("?" * len(want_ids)), [r["rule"]] + sorted(want_ids))]
        keep = list(dict.fromkeys(mine + ids[:per_rule]))
        picked += keep
    planted_flags = {}
    for c in cases:
        ids = c["files_ids"].split()
        if not ids:
            continue
        got = [x for (x,) in db.execute(
            "SELECT DISTINCT f.flag FROM r_flag f JOIN r_cc c ON c.chain IN (f.a_chain, f.b_chain) WHERE c.ver IN (%s)"
            % ",".join("?" * len(ids)), ids)]
        c["flags"] = got
        for g in got:
            planted_flags[g] = c["scenario"]
    out = {"rules": [], "flags": [], "traces": {}, "planted": cases, "totals": {},
           "parts": rows("parts.csv"), "fix_rows": fixes}
    for r in rows("rules.csv"):
        n = db.execute("SELECT count(*), count(DISTINCT member), sum(status = 'open') FROM r_flag WHERE rule = ?", (r["rule"],)).fetchone()
        out["rules"].append({k: r[k] for k in ("rule", "label", "kind", "reads", "why_not_etl", "plain", "credit")} |
                            {"flags": n[0], "robots": n[1], "open": n[2] or 0, "sql": r["sql"]})
    cols = [d[0] for d in db.execute("SELECT * FROM r_flag LIMIT 0").description]
    for row in db.execute("SELECT * FROM r_flag ORDER BY rule, day, flag"):
        d = dict(zip(cols, row))
        d["planted"] = planted_flags.get(d["flag"], "")
        d["traced"] = 0
        out["flags"].append(d)
    for f in picked:
        out["traces"][f] = trace_one(db, f, frames, fixes)
    for d in out["flags"]:
        d["traced"] = int(d["flag"] in out["traces"])
    out["totals"] = {"flags": len(out["flags"]), "traced": len(out["traces"]),
                     "claims": db.execute("SELECT count(*) FROM r_cc").fetchone()[0],
                     "robots": db.execute("SELECT count(*) FROM c_member").fetchone()[0],
                     "last_drop": db.execute("SELECT max(drop_month) FROM c_ver").fetchone()[0]}
    return out


# ------------------------------------------------------------------ check
def check(meta=None):
    """Rows refer to each other correctly; with the metadata shelf, every code prefix is a real ICD-10 code."""
    problems = []
    parts = {p["part"]: p for p in rows("parts.csv")}
    for p in parts.values():
        if p["parent"] and p["parent"] not in parts:
            problems.append("part %s: parent %s is not a part" % (p["part"], p["parent"]))
    for b in rows("bodymap.csv"):
        if b["part"] not in parts:
            problems.append("bodymap %s: part %s is not a part" % (b["prefix"], b["part"]))
        if b["effect"] not in ("removes", "needs"):
            problems.append("bodymap %s: effect %s" % (b["prefix"], b["effect"]))
    rules = {r["rule"] for r in rows("rules.csv")}
    for x in rows("fixes.csv"):
        if x["rule"] not in rules:
            problems.append("fix %s %s: no such rule" % (x["rule"], x["fix"]))
    for name, lead in (("bodymap.csv", 3), ("repeats.csv", 3), ("traits.csv", 3), ("ages.csv", 1)):
        for b in rows(name):
            if not re.fullmatch(r"[A-Z0-9]{%d}[A-Z0-9?\[\]-]*" % lead, b["prefix"]):
                problems.append("%s prefix %s: start with %d plain characters (they find the row fast), then "
                                "letters, digits, ? or [a-b]" % (name, b["prefix"], lead))
    for r in rows("rules.csv"):
        if not r.get("credit", "").strip():
            problems.append("rule %s: say who found it (credit)" % r["rule"])
        if len(r["why_not_etl"].split()) < 8:
            problems.append("rule %s: say why the load can't catch it" % r["rule"])
    if meta:
        def codes(name):
            for root, _d, files in os.walk(meta):
                for fn in files:
                    if fn.startswith(name):
                        with gzip.open(os.path.join(root, fn), "rt", encoding="utf-8") as fh:
                            return {r[0] for r in csv.reader(fh)}
            return set()
        cm, pcs = codes("terminology__icd_10_cm"), codes("terminology__icd_10_pcs")
        tables = rows("bodymap.csv") + [dict(a, part="") for a in rows("ages.csv")] + rows("repeats.csv") + \
            [dict(t, system="dx") for t in rows("traits.csv")]
        for b in tables:
            pool = cm if b["system"] == "dx" else pcs
            if pool and not any(fnmatch.fnmatchcase(c, b["prefix"] + "*") for c in pool):
                problems.append("%s prefix %s matches no real code" % (b["system"], b["prefix"]))
        for e in csv.DictReader(open(os.path.join(PIPE, "..", "spec", "reality_events.csv"), encoding="utf-8")):
            for c in filter(None, e["dx"].split("|")):
                if c not in cm:
                    problems.append("planted dx %s (%s) is not a billable ICD-10-CM code" % (c, e["scenario"]))
            for c in filter(None, e["px"].split("|")):
                if c not in pcs:
                    problems.append("planted px %s (%s) is not an ICD-10-PCS code" % (c, e["scenario"]))
    return problems


def connect(work):
    from run import nd, num, nx, lpad, npi_ok, ulower
    db = sqlite3.connect(os.path.join(work, "work.db"), isolation_level=None)
    for name, fn, n in (("nd", nd, 1), ("nx", nx, 1), ("num", num, 1), ("lpad", lpad, 2), ("npi_ok", npi_ok, 1), ("ulower", ulower, 1)):
        db.create_function(name, n, fn, deterministic=True)
    return db


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "trace", "check"])
    ap.add_argument("--work")
    ap.add_argument("--answer", help="answer key folder: marks the planted cases (B50-B54) in the trace")
    ap.add_argument("--meta")
    ap.add_argument("--out", default=os.path.join(HERE, "reality.json"))
    ap.add_argument("--per-rule", type=int, default=40)
    a = ap.parse_args(argv)
    if a.what == "check":
        p = check(a.meta)
        print("\n".join(p) or "reality rows: ok")
        return 1 if p else 0
    db = connect(a.work)
    if a.what == "run":
        print(json.dumps(run(db)))
        return 0
    out = trace(db, a.per_rule, a.answer)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), default=str)
    print("%d flags, %d traced -> %s" % (out["totals"]["flags"], out["totals"]["traced"], a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
