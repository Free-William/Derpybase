# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Teach Qwen Derpish, QA1: fresh English requests, gold Derpish, scored by what the Derpish does.

Will (2026-12-30): the model's job is English -> Derpish only; Derpish -> code is rows + a compiler, so it can be
deterministic. Astra's "Two specialists" proposal (Discussions 2026-12-30) asks an independent reviewer to seal
fresh request families before any candidate is seen (QA1). This is that set's harness. The set itself lives
outside the public repo (so no kit ever trains on it); rows/seals.csv holds each family's SHA-256.

A set folder holds rows only:
  families.csv  family, table, about, sealed           one table per family
  columns.csv   family, column, kind, means            what the model is told about the table
  items.csv     item, family, decision, english, expect, note
                decision is run, ask or hold; expect is the run answer as JSON (checked against the gold)
  gold.csv      item, program, takes, step, line       the gold Derpish bundle (first program is the answer)
  <family>.csv  the fixture table, with buster rows

A reply (and a gold bundle) is plain text:
  Decision: run | ask | hold
  Question: ...            (ask)    Missing: ...   (hold)
  Program: <name> (takes <input>)
  1. *x* is ...
  Program: <helper> (takes <row>)
  ...

Scoring (rows/rubric.csv): the decision; for run items, Pip reads every line, the bundle runs, and its answer
equals the gold's on the whole fixture and on seeded subsets of it (a distilled test suite: a wrong reading
that happens to agree on the full table is caught on a subset). Lowering to Python and SQLite is scored apart.

    python qa1.py check --set <folder>                     every gold bundle runs, equals expect, 3 engines agree
    python qa1.py card  --set <folder> --item <id>         the exact prompt one model sees for one item
    python qa1.py prompts --set <folder> --out p.jsonl     every item's prompt (system card + user)
    python qa1.py score --set <folder> --replies r.jsonl   {"item":..., "raw":...} per line
    python qa1.py seal  --set <folder>                     SHA-256 per family (for rows/seals.csv)
    python qa1.py ask --set <folder> --endpoint http://localhost:11434/v1 --model qwen3.5:4b --prompts p.jsonl --out r.jsonl
"""
import argparse
import csv
import decimal
import hashlib
import json
import numbers
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DERPISH = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, DERPISH)
import derpish as dl  # noqa: E402
import unsure  # noqa: E402

SCOPE = "tables"
SUBSETS = 40


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def own_rows(name):
    return rows(os.path.join(HERE, "rows", name))


# ---------------------------------------------------------------- bundles
def parse_reply(text):
    """{decision, question, missing, programs:[{program, takes, lines}]} or a dict with 'problem'."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    text = re.sub(r"```\w*", "", text)
    out = {"decision": "", "question": "", "missing": "", "programs": []}
    cur = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.match(r"(?i)\**decision\**\s*:\s*\**\s*(run|ask|hold)\b", line)
        if m:
            out["decision"] = m.group(1).lower()
            continue
        m = re.match(r"(?i)\**(question|missing)\**\s*:\s*(.*)", line)
        if m:
            out[m.group(1).lower()] = m.group(2).strip()
            continue
        m = re.match(r"(?i)\**program\**\s*:\s*(.+?)\s*\(\s*takes\s+(.+?)\s*\)\s*$", line)
        if m:
            cur = {"program": m.group(1).strip(" *"), "takes": [t.strip(" *") for t in m.group(2).split(",")],
                   "lines": []}
            out["programs"].append(cur)
            continue
        if cur is not None and re.match(r"^\d+\.", line):
            cur["lines"].append(line)
    return out


def load(T, programs, scope=SCOPE):
    """Put a bundle's programs into a Language as approved rows at `scope`. Returns problems (empty when Pip read
    every line of every program)."""
    problems = []
    for p in programs:
        if not p["lines"]:
            problems.append("%s: no steps" % p["program"])
            continue
        got, asks, _ = unsure.understand(T, scope, p["lines"], voice=None, takes=tuple(p["takes"]))
        if asks or len(got) != len(p["lines"]):
            problems.append("%s: %s" % (p["program"], " / ".join(asks) or "lines lost"))
            continue
        says = p["program"] + " of " + " and ".join("{%d}" % i for i in range(1, len(p["takes"]) + 1))
        T.programs[(p["program"], scope)] = dict(
            program=p["program"], scope=scope, takes="|".join(p["takes"]), gives="answer", says=says, about="",
            source="qa1 bundle", approval="approved", origin="supplied", approved_by="qa1 harness")
        T.steps[(p["program"], scope)] = [dict(program=p["program"], scope=scope, step=str(i), name=n, word=w, args=a)
                                          for i, (n, w, a) in enumerate(got, 1)]
    return problems


def norm(v):
    """A value any engine gives, as plain JSON-able data. Every hold is just 'held'."""
    if isinstance(v, dl.Held):
        return "held"
    if isinstance(v, bool):
        return v
    if isinstance(v, (numbers.Real, decimal.Decimal)):   # ints, floats, Fractions (share where), Decimals
        return round(float(v), 6)
    if hasattr(v, "items") and not isinstance(v, (str, bytes)):
        return {str(k): norm(x) for k, x in sorted(v.items(), key=lambda kv: str(kv[0]))}
    if isinstance(v, (list, tuple)):
        return [norm(x) for x in v]
    if v is None:
        return None
    return str(v)


def run_bundle(programs, table):
    """The interpreter's answer for the bundle's first program on `table`, or ('problem', why)."""
    T = dl.Language()
    probs = load(T, programs)
    if probs:
        return ("problem", "; ".join(probs))
    main = programs[0]
    if len(main["takes"]) != 1:
        return ("problem", "the answer program must take the one table")
    try:
        return norm(dl.run(T, main["program"], SCOPE, {main["takes"][0]: table}))
    except Exception as e:  # a bundle that crashes is a wrong answer, said plainly
        return ("problem", "crashed: %s: %s" % (type(e).__name__, str(e)[:160]))


def lowered(programs, table):
    """{'python': norm or why, 'sql': norm or why} for the bundle's answer program."""
    import compile as cp
    T = dl.Language()
    if load(T, programs):
        return {"python": "no: unread", "sql": "no: unread"}
    name = programs[0]["program"]
    out = {}
    try:
        out["python"] = norm(cp.load_python(T, name, SCOPE)(table))
    except Exception as e:
        out["python"] = "no: %s: %s" % (type(e).__name__, str(e)[:120])
    try:
        got = cp.run_sql_rows(T, name, SCOPE, table)
        if isinstance(got, list) and len(got) == 1 and len(got[0]) in (1, 2):
            one = got[0]   # (answer) or (answer, hold reason): a reason means held
            got = "held" if len(one) == 2 and one[1] is not None else one[0]
        out["sql"] = norm(got)
    except Exception as e:
        out["sql"] = "no: %s: %s" % (type(e).__name__, str(e)[:120])
    return out


# ---------------------------------------------------------------- widen (proposed rows, not core)
def _val(v):
    """A value as a model wrote it -> (step body for the test, slug for the helper's name)."""
    v = v.strip().rstrip(".")
    low = v.lower().strip('"')
    if low in ("blank", "empty"):
        return "whether *v* is empty", "blank"
    if low in ("not blank", "not empty"):
        return None, "not blank"
    if re.fullmatch(r"-?\d+(\.\d+)?", v):
        return "whether *v* is %s" % v, v
    return 'whether *v* is "%s"' % low if low in ("yes", "no") else "whether *v* is %s" % (v if v.startswith('"') else '"%s"' % v), low


def widen(programs, columns):
    """The model's lines rewritten by rows/widen.csv where a pattern names a table column; each rewrite adds the
    small helper program the plain Derpish needs. Returns (programs, rules used). A proposal under test only."""
    rules = own_rows("widen.csv")
    colre = "|".join(re.escape(c) for c in sorted(columns, key=len, reverse=True)) or "(?!)"
    out, helpers, used = [], {}, []
    for p in programs:
        lines = []
        for line in p["lines"]:
            for r in rules:
                m = re.match(r["matches"].replace("COL", colre), line.strip())
                if not m:
                    continue
                d = m.groupdict()
                col = d.get("col")
                if r["helper"] == "none":   # a plain reorder into the core wording, no helper
                    line = r["becomes"].format(**d)
                elif r["helper"] == "test":
                    body, slug = _val(d["val"])
                    hname = "%s is %s" % (col, slug)
                    if hname not in helpers:
                        if body is None:
                            steps = ['1. *v* is the "%s" of *row*.' % col, "2. *none* is whether *v* is empty.",
                                     "3. *answer* is the opposite of *none*."]
                        else:
                            steps = ['1. *v* is the "%s" of *row*.' % col, "2. *answer* is %s." % body]
                        helpers[hname] = {"program": hname, "takes": ["row"], "lines": steps}
                    d["val_name"] = slug
                    if r["rule"] == "W2":   # inside a row program: read the column, then test it (two plain lines)
                        helpers.pop(hname, None)   # two plain lines, no helper
                        v = "%s value" % d["name"]
                        first = '%s. *%s* is the "%s" of *%s*.' % (d["n"], v, col, p["takes"][0])
                        test = (body or "whether *v* is empty").replace("*v*", "*%s*" % v)
                        if body is None:
                            lines += [first, "%s. *%s blank* is %s." % (d["n"], d["name"], test)]
                            line = "%s. *%s* is the opposite of *%s blank*." % (d["n"], d["name"], d["name"])
                        else:
                            lines.append(first)
                            line = "%s. *%s* is %s." % (d["n"], d["name"], test)
                    else:
                        line = r["becomes"].format(**d)
                else:   # "read": every column the rule names gets its own reader, "<col> of"
                    for k in sorted(d):
                        if k.startswith("col") and d[k]:
                            hname = "%s of" % d[k]
                            helpers.setdefault(hname, {"program": hname, "takes": ["row"],
                                                       "lines": ['1. *answer* is the "%s" of *row*.' % d[k]]})
                    d["list_or_input"] = d.get("list") or p["takes"][0]
                    line = r["becomes"].format(**d)
                parts = line.split("\\n")   # a rule may become more than one line (a literal \n in becomes)
                lines += parts[:-1]
                line = parts[-1]
                used.append(r["rule"])
                break
            lines.append(line)
        out.append(dict(p, lines=lines))
    return out + [h for h in helpers.values() if h["program"] not in {p["program"] for p in out}], used


# ---------------------------------------------------------------- the set
class Set:
    def __init__(self, folder):
        self.folder = folder
        self.families = {r["family"]: r for r in rows(os.path.join(folder, "families.csv"))}
        self.columns = rows(os.path.join(folder, "columns.csv"))
        self.items = {r["item"]: r for r in rows(os.path.join(folder, "items.csv"))}
        self.gold = {}
        for r in rows(os.path.join(folder, "gold.csv")):
            progs = self.gold.setdefault(r["item"], [])
            if not progs or progs[-1]["program"] != r["program"]:
                progs.append({"program": r["program"], "takes": r["takes"].split("|"), "lines": []})
            progs[-1]["lines"].append(r["line"])

    def table(self, family):
        """The fixture as the gate would hand it over: a whole-number column arrives as int when its text is a
        plain whole number (no sign games, no leading zero), else stays text so whole number field holds it."""
        whole = {c["column"] for c in self.columns if c["family"] == family and c["kind"] == "whole number"}
        out = []
        for r in rows(os.path.join(self.folder, family + ".csv")):
            out.append({k: (int(v) if k in whole and re.fullmatch(r"0|-?[1-9][0-9]*", v or "") else v)
                        for k, v in r.items()})
        return out

    def subsets(self, item, table):
        rnd = random.Random("qa1|" + item)
        out = [table, []]
        for _ in range(SUBSETS):
            out.append([r for r in table if rnd.random() < 0.5])
        return out


def card_text(S, item):
    it = S.items[item]
    fam = S.families[it["family"]]
    cols = [c for c in S.columns if c["family"] == it["family"]]
    import conditions as C
    hw = set(C.high_words())
    ex = C.example_lines()
    lines = [r["text"] for r in own_rows("card.csv") if r["part"] == "intro"]
    lines += ["", "Derpish words, each shown in one step line (HIGH = one word for several plain steps):"]
    lines += ["%s%s: %s" % (w, " (HIGH)" if w in hw else "", ex[w]) for w in sorted(ex)]
    lines += ["", "Worked examples:"] + [r["text"] for r in own_rows("card.csv") if r["part"] == "example"]
    user = ["The table *%s*: %s" % (fam["table"], fam["about"]), "Its columns (values are text as written, except whole number columns):"]
    user += ["- \"%s\" (%s): %s" % (c["column"], c["kind"], c["means"]) for c in cols]
    user += ["", "Request: " + it["english"]]
    return "\n".join(lines), "\n".join(user)


def check_set(S):
    """Every gold bundle: Pip reads it, it equals expect, Python and SQLite agree where they lower."""
    report = []
    for item, it in sorted(S.items.items()):
        rec = {"item": item, "decision": it["decision"]}
        if it["decision"] == "run":
            table = S.table(it["family"])
            got = run_bundle(S.gold[item], table)
            want = json.loads(it["expect"])
            rec["interpreter"] = "ok" if got == norm(want) else "WRONG got %r want %r" % (got, want)
            low = lowered(S.gold[item], table)
            for k, v in low.items():
                rec[k] = "agrees" if v == got else (v if isinstance(v, str) and v.startswith("no:") else "DISAGREES %r" % (v,))
        elif item in S.gold:   # an ask item keeps each reading as its own gold program
            rec["readings"] = len(S.gold[item])
        report.append(rec)
    return report


def score(S, replies, widened=False):
    """One row per reply: decision right, read, answer right on the whole table and on every subset. widened=True
    first rewrites the reply by rows/widen.csv (proposed rows under test), to measure what they would lift."""
    out = []
    for r in replies:
        it = S.items[r["item"]]
        got = parse_reply(r["raw"])
        row = {"item": r["item"], "family": it["family"], "want": it["decision"], "said": got["decision"] or "none",
               "decision ok": got["decision"] == it["decision"], "read": "", "whole": "", "subsets": "", "right": False}
        if widened and got["programs"]:
            cols = [c["column"] for c in S.columns if c["family"] == it["family"]]
            got["programs"], row["widened"] = widen(got["programs"], cols)
        if it["decision"] == "run" and got["programs"]:
            table = S.table(it["family"])
            g = run_bundle(got["programs"], table)
            if isinstance(g, tuple):
                row["read"] = g[1][:200]
            else:
                row["read"] = "yes"
                gold = S.gold[r["item"]]
                subs = S.subsets(r["item"], table)
                agree = sum(run_bundle(got["programs"], t) == run_bundle(gold, t) for t in subs)
                row["whole"] = g == json.loads(it["expect"])
                row["subsets"] = "%d/%d" % (agree, len(subs))
                row["right"] = row["decision ok"] and row["whole"] and agree == len(subs)
        elif it["decision"] != "run":
            row["right"] = row["decision ok"]
        out.append(row)
    return out


def seal(S):
    out = []
    for fam in sorted(S.families):
        h = hashlib.sha256()
        for name in ("families.csv", "columns.csv", "items.csv", "gold.csv"):
            for r in rows(os.path.join(S.folder, name)):
                # a row belongs to a family by its own family column, else by its item's (gold.csv has no family
                # column). v1 defaulted a row with no family to every family, so each seal took in all of gold.csv
                # and an open-only export could not reproduce it (found by Codex on BEAST, 12-30).
                owner = r.get("family") or S.items.get(r.get("item"), {}).get("family")
                if owner == fam:
                    h.update(json.dumps(r, sort_keys=True).encode())
        h.update(open(os.path.join(S.folder, fam + ".csv"), "rb").read())
        n = sum(1 for it in S.items.values() if it["family"] == fam)
        out.append({"family": fam, "items": n, "sealed": S.families[fam]["sealed"], "sha256": h.hexdigest()})
    return out


def ask_model(endpoint, model, prompts_path, out_path, prefix="", max_tokens=1200, pause=0.0):
    """Each prompt in a fresh chat at temperature 0 on an OpenAI-shaped endpoint; raw replies kept as they came,
    with seconds. Items already in out_path are skipped, so a stopped run picks up where it was."""
    import time
    import urllib.request
    done = set()
    if os.path.exists(out_path):
        done = {json.loads(l)["item"] for l in open(out_path, encoding="utf-8") if l.strip()}
    for line in open(prompts_path, encoding="utf-8"):
        p = json.loads(line)
        if p["item"] in done:
            continue
        body = {"model": model, "temperature": 0, "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": p["system"]},
                             {"role": "user", "content": prefix + p["user"]}]}
        req = urllib.request.Request(endpoint.rstrip("/") + "/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        t = time.time()
        for attempt in range(6):
            try:
                with urllib.request.urlopen(req, timeout=900) as r:
                    raw = json.loads(r.read())["choices"][0]["message"]["content"] or ""
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or attempt == 5:
                    raw = "(no reply: HTTP %d)" % e.code
                    break
                time.sleep(15)
        with open(out_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"item": p["item"], "model": model, "seconds": round(time.time() - t, 1),
                                "raw": raw}) + "\n")
        time.sleep(pause)


def main(argv=None):
    sys.path.insert(0, os.path.join(DERPISH, "..", "cloud-trials", "conditions"))
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "card", "prompts", "score", "seal", "ask"])
    ap.add_argument("--endpoint")
    ap.add_argument("--model")
    ap.add_argument("--prompts")
    ap.add_argument("--prefix", default="")
    ap.add_argument("--pause", type=float, default=0.0)
    ap.add_argument("--set", required=True)
    ap.add_argument("--item")
    ap.add_argument("--out")
    ap.add_argument("--replies")
    ap.add_argument("--family", action="append")
    ap.add_argument("--widen", action="store_true", help="score with rows/widen.csv applied first (proposals)")
    a = ap.parse_args(argv)
    if a.cmd == "ask":
        ask_model(a.endpoint, a.model, a.prompts, a.out, prefix=a.prefix, pause=a.pause)
        return 0
    S = Set(a.set)
    if a.cmd == "check":
        rep = check_set(S)
        for r in rep:
            print(json.dumps(r))
        bad = [r for r in rep if any(str(v).startswith(("WRONG", "DISAGREES")) for v in r.values())]
        print("%d items, %d not right" % (len(rep), len(bad)))
        return 1 if bad else 0
    if a.cmd == "card":
        sysm, user = card_text(S, a.item)
        print(sysm + "\n\n=====\n\n" + user)
    elif a.cmd == "prompts":
        with open(a.out, "w", encoding="utf-8") as f:
            for item in sorted(S.items):
                if a.family and S.items[item]["family"] not in a.family:
                    continue
                sysm, user = card_text(S, item)
                f.write(json.dumps({"item": item, "system": sysm, "user": user}) + "\n")
    elif a.cmd == "score":
        reps = [json.loads(l) for l in open(a.replies, encoding="utf-8") if l.strip()]
        res = score(S, reps, widened=a.widen)
        for r in res:
            print(json.dumps(r))
        print("right %d of %d" % (sum(r["right"] for r in res), len(res)))
    elif a.cmd == "seal":
        for r in seal(S):
            print(json.dumps(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
