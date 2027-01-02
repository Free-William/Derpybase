#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Load Gearwell's monthly drops in delivery order, timing every stage: land, stage, gate, conform, admit, analytic,
risk, layer (stages.csv). What each stage does is rows in this folder; this file only interprets them.

  checks.csv   the gate: one test per row, as a SQL condition over a feed's raw columns (hold | note | file)
  conform.csv  ordered SQL steps that build the conformed c_* tables, incrementally per drop
  tables.csv   the work tables and their indexes
  attrs.csv    which conformed columns go through the DERPYBase kernel gate, with their dictionary meaning
  witness.csv  the checks against the answer key, run once at the end

Run:  python run.py --staging DIR [--answer DIR] [--meta DIR] [--work DIR] [--drops N] [--box NAME] [--no-admit]
Writes WORK/timing.csv, WORK/receipts.csv, WORK/holds.csv, WORK/witness.csv and WORK/hardware.csv."""
import argparse
import calendar
import csv
import datetime as dt
import gzip
import hashlib
import json
import os
import platform
import re
import sqlite3
import sys
import time
import unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
GW = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(GW, "..", "..", "..", "kernel"))
sys.path.insert(0, GW)


def rows(name):
    with open(os.path.join(HERE, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def measures(db, answer):
    """Quality measures as rows (measures.csv, measure_views.csv (built as indexed tables), ../spec/measure_codes.csv).
    Each measure's SQL returns (unit, year) for denominator, numerator and exclusions; a rate measure's denominator
    returns (year, exposure). The same measure runs on the answer key when it is loaded. Returns one row per
    measure, year and side, and keeps the units in a_measure so a dashboard can drill into them."""
    for name, fn, n in (("nd", nd, 1), ("registry_dob", registry_dob, 1), ("nx", nx, 1), ("lpad", lpad, 2), ("ulower", ulower, 1)):
        db.create_function(name, n, fn, deterministic=True)
    db.execute("DROP TABLE IF EXISTS g_codes")
    db.execute("CREATE TABLE g_codes (code_set, code, code_system, valid_from, valid_to, about)")
    with open(os.path.join(GW, "spec", "measure_codes.csv"), newline="", encoding="utf-8") as f:
        db.executemany("INSERT INTO g_codes VALUES (:code_set, :code, :code_system, :valid_from, :valid_to, :about)",
                       csv.DictReader(f))
    db.execute("CREATE INDEX IF NOT EXISTS g_codes_code ON g_codes(code, code_set)")
    # a run that never landed a feed (a few drops, or no May yet) still gets its empty raw table
    cols = defaultdict(list)
    with open(os.path.join(GW, "spec", "layouts.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            cols[r["feed"]].append('"%s"' % r["column"])
    for c in dict.fromkeys(r["column"] for r in rows("fhir_paths.csv")):   # NDJSON feeds: columns from fhir_paths.csv
        cols["FHIR_HIE"].append('"%s"' % c)
    for feed, cs in cols.items():
        db.execute("CREATE TABLE IF NOT EXISTS raw_%s (%s, _drop, _file, _line INTEGER, _held)" % (feed, ", ".join(cs)))
        have = {r[1] for r in db.execute("PRAGMA table_info(raw_%s)" % feed)}
        for col in cs:
            name = col.strip('"')
            if name not in have:
                db.execute('ALTER TABLE raw_%s ADD COLUMN "%s"' % (feed, name))
    db.execute("DROP TABLE IF EXISTS temp.measure_years")
    db.execute("CREATE TEMP TABLE measure_years (measure, year, PRIMARY KEY(measure, year))")
    for rule in rows("measures.csv"):
        lo, hi = map(int, rule["years"].split("-"))
        db.executemany("INSERT OR IGNORE INTO measure_years VALUES (?, ?)",
                       [(rule["measure"], str(y)) for y in range(lo, hi + 1)])
    db.execute("CREATE TABLE IF NOT EXISTS a_stay_claim (stay_rowid INTEGER, ver, seq INTEGER, is_open INTEGER, is_close INTEGER, ccn, status)")
    sides = ["pipeline"] + (["answer"] if answer else [])
    for v in rows("measure_views.csv"):
        if v["side"] in sides:
            db.execute("DROP TABLE IF EXISTS " + v["view"])
            db.execute("CREATE TABLE %s AS %s" % (v["view"], v["sql"]))
            if v["index"]:
                db.execute("CREATE INDEX %s_ix ON %s(%s)" % (v["view"], v["view"], v["index"]))
    db.execute("DROP TABLE IF EXISTS a_measure")
    db.execute("CREATE TABLE a_measure (measure, variant, side, year, unit, excluded INT, met INT)")
    out = []
    for m in rows("measures.csv"):
        y0, y1 = (int(x) for x in m["years"].split("-"))
        years = {str(y) for y in range(y0, y1 + 1)}
        head = {k: m[k] for k in ("measure", "variant", "method", "name", "better", "kind", "per")}
        for side in sides:
            pre = "" if side == "pipeline" else "answer_"
            num = {(str(u), str(y)) for u, y in db.execute(m[pre + "numer_sql"]) if str(y) in years}
            if m["kind"] == "rate":
                expo = {str(y): e for y, e in db.execute(m[pre + "denom_sql"]) if str(y) in years}
                for y in sorted(years):
                    n = sum(1 for _, yy in num if yy == y)
                    e = expo.get(y) or 0
                    out.append({**head, "side": side, "year": y, "denominator": round(e, 1),
                                "excluded": 0, "numerator": n, "rate": round(n / e * float(m["per"]), 1) if e else ""})
                db.executemany("INSERT INTO a_measure VALUES (?,?,?,?,?,0,1)",
                               [(m["measure"], m["variant"], side, y, u) for u, y in num])
                continue
            den = {(str(u), str(y)) for u, y in db.execute(m[pre + "denom_sql"]) if str(y) in years}
            exc = {(str(u), str(y)) for u, y in db.execute(m[pre + "excl_sql"]) if u is not None} & den
            db.executemany("INSERT INTO a_measure VALUES (?,?,?,?,?,?,?)",
                           [(m["measure"], m["variant"], side, y, u, int((u, y) in exc), int((u, y) in num and (u, y) not in exc))
                            for u, y in den])
            for y in sorted(years):
                d = {k for k in den if k[1] == y}
                e = {k for k in exc if k[1] == y}
                n = (d - e) & num
                out.append({**head, "side": side, "year": y, "denominator": len(d - e),
                            "excluded": len(e), "numerator": len(n), "rate": round(len(n) / len(d - e), 4) if d - e else ""})
    # the yearly results as a table too, so evidence can see configured years with nobody in the denominator
    db.execute("DROP TABLE IF EXISTS a_measure_year")
    db.execute("CREATE TABLE a_measure_year (measure, variant, side, year TEXT, denominator, excluded, numerator)")
    db.executemany("INSERT INTO a_measure_year VALUES (?,?,?,?,?,?,?)", [
        (r["measure"], r["variant"], r["side"], str(r["year"]), r["denominator"], r["excluded"], r["numerator"])
        for r in out])
    return out


def measure_evidence(db):
    """The counts behind each measure buster (measure_evidence.csv), from the tables measures() left."""
    return [{"evidence": r["evidence"], "buster": r["buster"], "what": r["what"],
             "value": db.execute(r["sql"]).fetchone()[0]} for r in rows("measure_evidence.csv")]


# ------------------------------------------------------------------ SQL helpers (registered as functions)
PLACEHOLDER = {"9999-12-31", "1900-01-01", "0001-01-01"}


def registry_dob(value):
    """Registry name matching requires one complete date, with no time or suffix."""
    text = str(value or "").strip()
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{8}|[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}", text):
        return nd(text)
    return None


def nd(x):
    """Any date form the feeds use, as YYYY-MM-DD; placeholders and blanks are NULL."""
    x = (x or "").strip()
    if not x:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", x):
        d = x[:10]
    elif re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", x):
        m, dd, y = x.split("/")
        d = "%s-%02d-%02d" % (y, int(m), int(dd))
    elif re.fullmatch(r"\d{8}(\d{4,6})?", x):
        d = "%s-%s-%s" % (x[:4], x[4:6], x[6:8])
    else:
        return None
    if d in PLACEHOLDER:
        return None
    try:
        dt.date(int(d[:4]), int(d[5:7]), int(d[8:10]))
    except ValueError:
        return None
    return d


def nx(x):
    return (x or "").replace(".", "").strip().upper()


def ulower(x):
    return unicodedata.normalize("NFC", (x or "").strip().casefold())


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def lpad(x, n):
    x = (x or "").strip()
    return x.zfill(int(n)) if x and x.isdigit() else x


def npi_ok(npi):
    s = (npi or "").strip()
    if not re.fullmatch(r"\d{10}", s):
        return 0
    digits = [int(c) for c in "80840" + s[:9]]
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return int((10 - total % 10) % 10 == int(s[9]))


def preview(done, drops):
    """What a resumed run will do, said before it writes. `done` holds the layer markers already timed, which
    include the dictionary's 'start'; only dated months count. A gap (February missing between January and March)
    shows as a count below the latest month, and February is still the next drop loaded."""
    months = sorted(d for d in done if re.fullmatch(r"\d{4}-\d{2}", d))
    have = "No completed months." if not months else "%d months complete. Latest completed month %s." % (len(months), months[-1])
    return "%s This run loads %s." % (have, ", ".join(drops) if drops else "no drops (use --finish to rerun the checks)")


def statements(sql):
    out, depth, quote, cur = [], 0, False, ""
    for ch in sql:
        if ch == "'":
            quote = not quote
        if not quote:
            depth += ch == "("
            depth -= ch == ")"
            if ch == ";" and depth == 0:
                out.append(cur.strip())
                cur = ""
                continue
        cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


# ------------------------------------------------------------------ the run
# the feeds conform reads, made empty when a load has not seen them yet
RAW_ALWAYS = ("CCLF1", "CCLF2", "CCLF3", "CCLF4", "CCLF5", "CCLF6", "CCLF8", "CCLF9", "MCD_CLAIMS", "MCD_ROSTER", "FAC_ROSTER",
              "CMS_RISK", "CAP_820", "ADT")  # ADT: the HIE match reads its record numbers


class Run:
    def __init__(self, a):
        self.a = a
        os.makedirs(a.work, exist_ok=True)
        path = os.path.join(a.work, "work.db")
        for p in (path, path + "-wal", os.path.join(a.work, "store.db")):
            if os.path.exists(p) and not (a.finish or a.resume):
                os.remove(p)
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=OFF")
        self.db.execute("PRAGMA cache_size=-400000")
        for name, fn, n in (("nd", nd, 1), ("registry_dob", registry_dob, 1), ("nx", nx, 1), ("num", num, 1), ("lpad", lpad, 2), ("npi_ok", npi_ok, 1), ("ulower", ulower, 1)):
            self.db.create_function(name, n, fn, deterministic=True)
        if a.finish:
            self.checks, self.hcc, self.store = {}, None, None
            return
        if a.resume:
            self.setup(a)
            self.reload()
            return
        self.fresh = True
        self.setup(a)

    def setup(self, a):
        self.fresh = getattr(self, "fresh", False)
        if self.fresh:
            for t in rows("tables.csv"):
                self.db.execute("CREATE TABLE %s (%s)" % (t["table"], t["columns"]))
                for i, cols in enumerate(c for c in t["index"].split("|") if c):
                    self.db.execute("CREATE INDEX ix_%s_%d ON %s (%s)" % (t["table"], i, t["table"], cols))
            self.db.execute("CREATE TABLE months (ym PRIMARY KEY, first, last)")
        else:       # a saved load from before a table was added (c_px, r_flag) gets it empty
            for t in rows("tables.csv"):
                self.db.execute("CREATE TABLE IF NOT EXISTS %s (%s)" % (t["table"], t["columns"]))
        self.checks = defaultdict(list)
        for c in rows("checks.csv"):
            self.checks[c["feed"]].append(c)
        self.conform = rows("conform.csv")
        self.attrs = rows("attrs.csv")
        self.feeds = {r["feed"]: r for r in csv.DictReader(open(os.path.join(GW, "spec", "feeds.csv"), encoding="utf-8"))}
        self.manifest = defaultdict(list)
        for r in csv.DictReader(open(os.path.join(a.staging, "MANIFEST.csv"), encoding="utf-8")):
            self.manifest[r["delivery_month"]].append(r)
        self.bodies = {}
        self.raw_cols = {}
        self.fac_kind = {}
        self.t = None
        self.store = None
        self.seconds = 0
        self.dirty, self.status, self.status_new = set(), {}, set()
        if not a.no_admit:
            import derpybase_mini as k
            import semantic_layer as sl
            self.k, self.sl = k, sl
            self.store = k.connect(os.path.join(a.work, "store.db"))
        if a.meta:
            import score
            self.hcc = score.HCC(score.Meta(a.meta))
        else:
            self.hcc = None

    def reload(self):
        """Pick up a saved load (WORK/work.db + store.db) where it stopped, so the last drops can be loaded live."""
        for (t,) in self.db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name GLOB 'raw_*'").fetchall():
            self.raw_cols[t[4:]] = [r[1] for r in self.db.execute("PRAGMA table_info(%s)" % t) if not r[1].startswith("_")]
        self.bodies = {(f, b): n for f, b, n in self.db.execute("SELECT feed, body, file FROM bodies")}
        for ccn, kind in self.db.execute("SELECT ccn, facility_type FROM raw_FAC_ROSTER WHERE _held IS NULL ORDER BY _drop, rowid"):
            self.fac_kind[lpad(ccn, 6)] = kind
        for r in self.db.execute("SELECT mbi, payment_month, sex, dob, medicaid, dual_status_code, orec, lti, raf_part_c, run_month "
                                 "FROM raw_CMS_RISK WHERE _held IS NULL ORDER BY run_month"):
            self.status[(r[0], r[1])] = r
        self.dirty = {(m, int(y)) for m, y in self.db.execute("SELECT member, dx_year FROM risk_dirty")}
        self.seconds = self.db.execute("SELECT count(*) FROM timing WHERE stage = 'admit'").fetchone()[0] + 1
        self.done = {d for (d,) in self.db.execute("SELECT DISTINCT drop_month FROM timing WHERE stage = 'layer'")}
        if self.store is not None:
            self.admitted = {(e, a_): v for e, a_, v in self.store.execute(
                "SELECT entity, attr, value FROM current WHERE NOT entity GLOB 'term:*' AND admitted_in GLOB 'gw-2*'")}

    # -------------------------------------------------- bookkeeping
    def time(self, drop, stage, t0, n=0):
        self.db.execute("INSERT INTO timing VALUES (?,?,?,?)", (drop, stage, round(time.time() - t0, 3), n))

    def receipt(self, drop, stage, feed, file, n, status, detail=""):
        self.db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?)", (drop, stage, feed, file, n, status, detail))

    def learned(self, drop):
        self.seconds += 1
        return "%s-08T00:%02d:%02dZ" % (drop, (self.seconds // 60) % 60, self.seconds % 60)

    # -------------------------------------------------- 1 land
    def land(self, drop):
        t0 = time.time()
        landed = []
        got = set()
        for m in self.manifest[drop]:
            p = os.path.join(self.a.staging, drop, m["file"])
            got.add(m["feed"])
            if not os.path.exists(p):
                self.receipt(drop, "land", m["feed"], m["file"], 0, "held", "file named in the manifest is missing")
                continue
            data = open(p, "rb").read()
            n = data.count(b"\n") - (0 if p.endswith(".ndjson") else 1)
            problems = []
            if len(data) != int(m["bytes"]):
                problems.append("bytes %d, manifest says %s" % (len(data), m["bytes"]))
            if hashlib.sha256(data).hexdigest() != m["sha256"]:
                problems.append("sha256 differs from the manifest")
            if problems:
                self.receipt(drop, "land", m["feed"], m["file"], n, "held", "; ".join(problems))
                continue
            body = hashlib.sha256(data.split(b"\n", 1)[-1]).hexdigest()
            if n > 0 and (m["feed"], body) in self.bodies:
                first = self.bodies[(m["feed"], body)]
                same_drop = any(x["file"] == first for x in self.manifest[drop])
                self.receipt(drop, "land", m["feed"], m["file"], n, "resend" if same_drop else "unchanged",
                             "same rows as %s; not staged again" % first)
                continue
            self.bodies[(m["feed"], body)] = m["file"]
            self.db.execute("INSERT INTO bodies VALUES (?,?,?)", (m["feed"], body, m["file"]))
            self.receipt(drop, "land", m["feed"], m["file"], n, "landed", "empty file" if n <= 0 else "")
            landed.append((m["feed"], m["file"], p))
        for feed, f in self.feeds.items():
            if f["cadence"] == "monthly" and feed not in got:
                self.receipt(drop, "land", feed, "", 0, "missing", "no file this month")
        self.time(drop, "land", t0, len(landed))
        return landed

    # -------------------------------------------------- 2 stage
    def stage(self, drop, landed):
        t0 = time.time()
        total = 0
        for feed, name, p in landed:
            if name.endswith(".ndjson"):
                total += self.stage_ndjson(drop, feed, name, p)
                continue
            with open(p, newline="", encoding="utf-8-sig") as f:
                rd = csv.reader(f)
                head = next(rd, None)
                if not head:
                    continue
                head = [h.strip().lstrip("\ufeff") for h in head]
                t = "raw_" + feed
                have = self.raw_cols.get(feed)
                if have is None:
                    self.db.execute('CREATE TABLE %s (%s, _drop, _file, _line INTEGER, _held)' % (t, ", ".join('"%s"' % h for h in head)))
                    self.db.execute("CREATE INDEX ix_%s_drop ON %s (_drop)" % (t, t))
                    if feed == "MCD_ROSTER":
                        self.db.execute("CREATE INDEX ix_roster_mid ON raw_MCD_ROSTER (medicaid_id, _drop)")
                    have = self.raw_cols[feed] = list(head)
                added = [h for h in head if h not in have]
                for h in added:
                    self.db.execute('ALTER TABLE %s ADD COLUMN "%s"' % (t, h))
                    have.append(h)
                cols = head + ["_drop", "_file", "_line"]
                sql = "INSERT INTO %s (%s) VALUES (%s)" % (t, ", ".join('"%s"' % c for c in cols), ", ".join("?" * len(cols)))
                batch, repeats = [], 0
                for i, r in enumerate(rd, start=2):
                    if [x.strip().lstrip("\ufeff") for x in r] == head:
                        repeats += 1
                        continue
                    if len(r) < len(head):
                        r = r + [""] * (len(head) - len(r))
                    batch.append(r[:len(head)] + [drop, name, i])
                self.db.execute("BEGIN")
                self.db.executemany(sql, batch)
                self.db.execute("COMMIT")
                total += len(batch)
                detail = []
                if repeats:
                    detail.append("%d repeated header line(s) skipped" % repeats)
                if added:
                    detail.append("new column(s): " + ", ".join(added))
                self.receipt(drop, "stage", feed, name, len(batch), "staged", "; ".join(detail))
        self.time(drop, "stage", t0, total)

    def stage_ndjson(self, drop, feed, name, p):
        """FHIR NDJSON: one resource per line, flattened by the paths in fhir_paths.csv (a path step is a key, a list
        index, or [field.path=value] to pick the list entry whose field matches). Every column of every resource
        type goes in one raw table; a resource leaves the others blank."""
        paths = rows("fhir_paths.csv")
        cols = []
        for r in paths:
            if r["column"] not in cols:
                cols.append(r["column"])
        t = "raw_" + feed
        if feed not in self.raw_cols:
            self.db.execute('CREATE TABLE IF NOT EXISTS %s (%s, _drop, _file, _line INTEGER, _held)' % (t, ", ".join('"%s"' % c for c in cols)))
            self.db.execute("CREATE INDEX IF NOT EXISTS ix_%s_drop ON %s (_drop)" % (t, t))
            self.raw_cols[feed] = list(cols)

        def walk(obj, path):
            for step in re.findall(r"\[[^\]]*\]|[^.\[]+", path):
                if obj is None:
                    return None
                if step.startswith("["):
                    k, v = step[1:-1].split("=", 1)
                    obj = next((x for x in obj if walk(x, k) == v), None) if isinstance(obj, list) else None
                elif isinstance(obj, list):
                    obj = obj[int(step)] if step.isdigit() and int(step) < len(obj) else None
                else:
                    obj = obj.get(step) if isinstance(obj, dict) else None
            return obj if not isinstance(obj, (dict, list)) else json.dumps(obj)

        batch, bad = [], 0
        with open(p, encoding="utf-8") as f:
            for i, line in enumerate(f, start=1):
                if not line.strip():
                    continue
                try:
                    res = json.loads(line)
                except ValueError:
                    bad += 1
                    continue
                rt = res.get("resourceType")
                val = {c: "" for c in cols}
                for r in paths:
                    if r["resource"] in ("*", rt):
                        v = walk(res, r["path"])
                        val[r["column"]] = "" if v is None else str(v)
                batch.append([val[c] for c in cols] + [drop, name, i])
        sql = "INSERT INTO %s (%s) VALUES (%s)" % (t, ", ".join('"%s"' % c for c in cols + ["_drop", "_file", "_line"]),
                                                  ", ".join("?" * (len(cols) + 3)))
        self.db.execute("BEGIN")
        self.db.executemany(sql, batch)
        self.db.execute("COMMIT")
        self.receipt(drop, "stage", feed, name, len(batch), "staged", "%d line(s) not JSON" % bad if bad else "")
        return len(batch)

    # -------------------------------------------------- 3 gate
    def gate(self, drop, landed):
        t0 = time.time()
        y, m = int(drop[:4]), int(drop[5:7])
        params = {"drop": drop, "drop_end": "%s-%02d" % (drop, calendar.monthrange(y, m)[1])}
        held = 0
        self.db.execute("BEGIN")
        for feed in sorted({f for f, _, _ in landed}):
            t = "raw_" + feed
            for c in self.checks.get(feed, []):
                if c["level"] == "file":
                    hit = self.db.execute("SELECT " + c["test"], params).fetchone()[0]
                    if hit:
                        cur = self.db.execute("UPDATE %s SET _held = :code WHERE _drop = :drop AND _held IS NULL" % t,
                                              dict(params, code=c["code"]))
                        self.db.execute("INSERT INTO holds VALUES (?,?,?,?,?,?,?,?)",
                                        (feed, drop, "*", 0, c["check"], c["code"], c["reason"], "file"))
                        held += cur.rowcount
                    continue
                where = "_drop = :drop AND (%s)" % c["test"]
                self.db.execute("INSERT INTO holds SELECT :feed, _drop, _file, _line, :check, :code, :reason, :level FROM %s "
                                "WHERE %s AND _held IS NULL" % (t, where),
                                dict(params, feed=feed, check=c["check"], code=c["code"], reason=c["reason"], level=c["level"]))
                if c["level"] == "hold":
                    held += self.db.execute("UPDATE %s SET _held = :code WHERE %s AND _held IS NULL" % (t, where),
                                            dict(params, code=c["code"])).rowcount
        self.db.execute("COMMIT")
        self.time(drop, "gate", t0, held)

    # -------------------------------------------------- 4 conform
    def months(self, drop):
        self.db.execute("DELETE FROM months")
        y, m = 2022, 1
        while "%d-%02d" % (y, m) <= drop:
            self.db.execute("INSERT INTO months VALUES (?,?,?)", ("%d-%02d" % (y, m), "%d-%02d-01" % (y, m),
                                                                  "%d-%02d-%02d" % (y, m, calendar.monthrange(y, m)[1])))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)

    def ensure_raw(self):
        """A feed that has not arrived yet still needs an empty raw table for conform's SQL to read, with every column
        its layout names (spec/layouts.csv), so a first drop without a monthly feed loads like any other."""
        need = {}
        with open(os.path.join(HERE, "..", "spec", "layouts.csv"), newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                need.setdefault(r["feed"], []).append(r["column"])
        if "FHIR_HIE" not in self.raw_cols:      # NDJSON feeds take their columns from fhir_paths.csv
            cols = list(dict.fromkeys(r["column"] for r in rows("fhir_paths.csv")))
            self.db.execute('CREATE TABLE IF NOT EXISTS raw_FHIR_HIE (%s, _drop, _file, _line INTEGER, _held)' % ", ".join('"%s"' % c for c in cols))
            self.raw_cols["FHIR_HIE"] = cols
        for feed in RAW_ALWAYS:
            if feed not in self.raw_cols and feed in need:
                head = need[feed]
                self.db.execute('CREATE TABLE IF NOT EXISTS raw_%s (%s, _drop, _file, _line INTEGER, _held)' % (feed, ", ".join('"%s"' % h for h in head)))
                self.raw_cols[feed] = head

    def conform_drop(self, drop):
        t0 = time.time()
        y, m = int(drop[:4]), int(drop[5:7])
        params = {"drop": drop, "drop_end": "%s-%02d" % (drop, calendar.monthrange(y, m)[1])}
        self.months(drop)
        self.ensure_raw()
        self.db.execute("BEGIN")
        for step in self.conform:
            for s in statements(step["sql"]):
                self.db.execute(s, {k: v for k, v in params.items() if ":" + k in s})
        self.db.execute("COMMIT")
        old_fk = dict(self.fac_kind)
        for r in self.db.execute("SELECT ccn, facility_type FROM raw_FAC_ROSTER WHERE _drop = ? AND _held IS NULL ORDER BY rowid", (drop,)):
            self.fac_kind[lpad(r[0], 6)] = r[1]
        changed = [ccn for ccn, kind in self.fac_kind.items() if old_fk.get(ccn) != kind]
        if changed:
            self.db.execute("BEGIN")
            self.db.executemany(
                "INSERT OR IGNORE INTO touched SELECT DISTINCT chain FROM c_claim WHERE src = 'A' AND lpad(ccn, 6) = ?",
                [(ccn,) for ccn in changed],
            )
            self.db.execute("COMMIT")
        n = self.db.execute("SELECT count(*) FROM touched").fetchone()[0]
        self.time(drop, "conform", t0, n)

    # -------------------------------------------------- 5 admit (DERPYBase kernel gate)
    def dictionary(self):
        terms = []
        for a in self.attrs:
            e = "term:" + a["attr"]
            terms += [(e, "meaning", a["meaning"]), (e, "type", a["type"]), (e, "owner", "Gearwell pipeline (invented plan)")]
            terms.append((e, "blank_meaning", "not sent"))
        self.sl.install(self.store, "2022-01-01T00:00:00Z")
        self.sl.admit_rows(self.store, "gw-dictionary", terms, "2022-01-01T00:00:01Z")
        self.admitted = {}

    def admit(self, drop):
        if self.store is None:
            return
        t0 = time.time()
        staged = []
        by_kind = defaultdict(list)
        for a in self.attrs:
            by_kind[a["kind"]].append(a)
        cols = [a["column"] for a in by_kind["member"]]
        for r in self.db.execute("SELECT medicaid_id, %s FROM c_member" % ", ".join(cols)):
            ent = "member:" + r[0]
            for a, v in zip(by_kind["member"], r[1:]):
                if v in (None, ""):
                    continue
                if self.admitted.get((ent, a["attr"])) != v:
                    staged.append((ent, a["attr"], v))
        q = ("SELECT c.chain, c.src, " + self.MEMBER + ","
             " c.type_cd, c.from_dt, c.thru_dt, c.ccn, c.pdx, printf('%.2f', c.paid), c.ver FROM c_claim c LEFT JOIN c_mbi m ON m.mbi = trim(c.mbi)"
             " WHERE c.chain IN (SELECT chain FROM touched)")
        alive = set()
        for r in self.db.execute(q):
            ent = "claim:" + r[0]
            alive.add(r[0])
            for attr, v in zip(("gw_claim_source", "gw_claim_member", "gw_claim_type", "gw_service_from", "gw_service_thru",
                                "gw_facility_ccn", "gw_principal_dx", "gw_paid", "gw_claim_version"), r[1:]):
                if v in (None, ""):
                    continue
                if self.admitted.get((ent, attr)) != v:
                    staged.append((ent, attr, v))
        for (ch,) in self.db.execute("SELECT chain FROM touched").fetchall():
            if ch not in alive and ("claim:" + ch, "gw_paid") in self.admitted:
                staged += [("claim:" + ch, "gw_paid", "0.00"), ("claim:" + ch, "gw_claim_version", "cancelled")]
        if staged:
            self.sl.admit_rows(self.store, "gw-" + drop, staged, self.learned(drop), origin="observed", source="gearwell-" + drop)
            for e, at, v in staged:
                self.admitted[(e, at)] = v
        self.time(drop, "admit", t0, len(staged))

    # -------------------------------------------------- 6 analytic
    MEMBER = ("CASE WHEN c.medicaid_id <> '' THEN coalesce((SELECT a.member FROM c_member_alias a WHERE a.alias = c.medicaid_id), c.medicaid_id) ELSE"
              " coalesce(m.member, 'mbi:' || trim(c.mbi)) END")   # a second Medicaid id reads as the id it folds into (B31)

    def analytic(self, drop):
        t0 = time.time()
        db = self.db
        db.execute("BEGIN")
        db.execute("DELETE FROM a_cost_month")
        db.execute("INSERT INTO a_cost_month SELECT %s, substr(c.from_dt, 1, 7), c.src, sum(c.paid) FROM c_claim c "
                   "LEFT JOIN c_mbi m ON m.mbi = trim(c.mbi) GROUP BY 1, 2, 3" % self.MEMBER)
        db.execute("DELETE FROM a_cap_month")
        db.execute("INSERT INTO a_cap_month SELECT coalesce((SELECT a.member FROM c_member_alias a WHERE a.alias = medicaid_id), medicaid_id), "
                   "coverage_month, sum(num(capitation_amount)) FROM raw_CAP_820 "
                   "WHERE _held IS NULL GROUP BY 1, 2")
        # stays and ED visits, rebuilt for every member a touched chain ever belonged to: c_ver keeps the old versions,
        # so a voided claim still names its member and a claim moved from M to N names both (B35, Codex on BEAST and DERPY)
        members = [r[0] for r in db.execute(
            "SELECT DISTINCT %s FROM c_ver c LEFT JOIN c_mbi m ON m.mbi = trim(c.mbi) WHERE c.src = 'A' AND c.chain IN "
            "(SELECT chain FROM touched)" % self.MEMBER)]
        db.execute("CREATE TEMP TABLE IF NOT EXISTS tm (member PRIMARY KEY)")
        db.execute("DELETE FROM tm")
        db.executemany("INSERT OR IGNORE INTO tm VALUES (?)", [(x,) for x in members])
        # a chain can change owner without being touched, when the id crosswalk or roster later links its MBI to a
        # member: rebuild both the old and the new owner (a save made before a_owner existed rebuilds everyone once)
        db.execute("CREATE TABLE IF NOT EXISTS a_owner (chain PRIMARY KEY, member)")
        db.execute("DROP TABLE IF EXISTS temp.own")
        db.execute("CREATE TEMP TABLE own AS SELECT c.chain, %s AS member FROM c_claim c LEFT JOIN c_mbi m ON m.mbi = trim(c.mbi) "
                   "WHERE c.src = 'A'" % self.MEMBER)
        db.execute("CREATE INDEX temp.ix_own ON own (chain)")
        db.execute("INSERT OR IGNORE INTO tm SELECT o.member FROM a_owner o LEFT JOIN own n ON n.chain = o.chain "
                   "WHERE n.member IS NOT o.member")
        db.execute("INSERT OR IGNORE INTO tm SELECT n.member FROM own n LEFT JOIN a_owner o ON o.chain = n.chain "
                   "WHERE o.member IS NOT n.member")
        db.execute("DELETE FROM a_owner")
        db.execute("INSERT INTO a_owner SELECT chain, member FROM own")
        members = [m_ for (m_,) in db.execute("SELECT member FROM tm")]
        db.execute("CREATE TABLE IF NOT EXISTS a_stay_claim (stay_rowid INTEGER, ver, seq INTEGER, is_open INTEGER, is_close INTEGER, ccn, status)")
        db.execute("CREATE INDEX IF NOT EXISTS ix_a_stay_claim_0 ON a_stay_claim (stay_rowid)")
        db.execute("CREATE INDEX IF NOT EXISTS ix_a_stay_claim_1 ON a_stay_claim (ver)")
        db.execute("DELETE FROM a_stay_claim WHERE stay_rowid IN (SELECT rowid FROM a_stay WHERE member IN (SELECT member FROM tm))")
        db.execute("DELETE FROM a_stay WHERE member IN (SELECT member FROM tm)")
        db.execute("DELETE FROM a_ed WHERE member IN (SELECT member FROM tm)")
        claims = defaultdict(list)
        for r in db.execute("SELECT %s, c.type_cd, c.from_dt, c.thru_dt, c.ccn, c.status, c.paid, c.ed, c.obs, c.chain, c.ver "
                            "FROM c_claim c LEFT JOIN c_mbi m ON m.mbi = trim(c.mbi) WHERE c.src = 'A' AND %s IN (SELECT member FROM tm) "
                            "ORDER BY c.from_dt, c.thru_dt, CASE c.status WHEN '02' THEN 0 WHEN '30' THEN 1 ELSE 2 END, c.ccn, c.ver" % (self.MEMBER, self.MEMBER)):
            claims[r[0]].append(r)
        stays, eds = [], []
        for mem, cl in claims.items():
            inst = [c for c in cl if c[1] in ("60", "20", "50") and c[2] and (c[3] or c[1] == "50")]
            active = {}
            for c in inst:
                kind = {"20": "SNF", "50": "HOSPICE"}.get(c[1]) or {"IRF": "IRF", "LTCH": "LTCH"}.get(self.fac_kind.get(c[4]), "IP")
                d0, d1 = dt.date.fromisoformat(c[2]), dt.date.fromisoformat(c[3]) if c[3] else None
                cur = active.get(kind)
                if cur and (cur["d1"] is None or (d0 - cur["d1"]).days <= 1) and (
                        (c[4] == cur["fac"][-1] and (kind != "IP" or cur["status"] == "30"))
                        or (kind == "IP" and (cur["status"] == "02" or d0 < cur["d1"]))):
                    if c[4] != cur["fac"][-1]:
                        cur["fac"].append(c[4])
                        cur["transfers"] += 1
                    cur["d1"] = max(cur["d1"], d1) if cur["d1"] and d1 else None
                    cur["claims"] += 1
                    cur["paid"] += c[6] or 0
                    if d1 == cur["d1"]:
                        cur["status"] = c[5]
                        cur["close_idx"] = len(cur["claim_rows"])
                    if c[7] and kind == "IP":
                        cur["via_ed"] = 1
                    cur["claim_rows"].append((c[10], c[4], c[5]))
                    continue
                if cur:
                    stays.append(cur)
                cur = {"member": mem, "kind": kind, "d0": d0, "d1": d1, "fac": [c[4]], "claims": 1, "transfers": 0,
                       "status": c[5], "paid": c[6] or 0, "via_ed": int(bool(c[7]) and kind == "IP"),
                       "claim_rows": [(c[10], c[4], c[5])], "close_idx": 0}  # ED revenue on the IP claim (B06)
                active[kind] = cur
            stays.extend(active.values())
            # an ED visit became this admission when it is on the admit day or the day before, at the first hospital or
            # sent from another hospital (status 02). Link only one-to-one: a visit that could belong to two admissions,
            # or an admission with two possible visits, stays standalone rather than guessing (B35)
            mine = [x for x in stays if x["member"] == mem and x["kind"] == "IP"]
            visits = [c for c in cl if c[1] == "40" and c[7] and not c[8] and c[2]]
            cand = {}
            for i, c in enumerate(visits):
                d0 = dt.date.fromisoformat(c[2])
                cand[i] = [k for k, x in enumerate(mine) if x["d0"] in (d0, d0 + dt.timedelta(days=1))
                           and (c[4] == x["fac"][0] or c[5] == "02")]
            per_stay = defaultdict(list)
            for i, ks in cand.items():
                for k in ks:
                    per_stay[k].append(i)
            linked = {i for i, ks in cand.items() if len(ks) == 1 and len(per_stay[ks[0]]) == 1}
            for i in linked:
                mine[cand[i][0]]["via_ed"] = 1
            eds.extend((mem, c[2], c[4], c[6]) for i, c in enumerate(visits) if i not in linked)
        for s in stays:
            cur_ins = db.execute(
                "INSERT INTO a_stay VALUES (?,?,?,?,?,?,?,?,?,?)",
                (s["member"], s["kind"], s["d0"].isoformat(), s["d1"].isoformat() if s["d1"] else None, " ".join(s["fac"]), s["claims"],
                 s["transfers"], s["status"], round(s["paid"], 2), s["via_ed"]),
            )
            sid = cur_ins.lastrowid
            db.executemany(
                "INSERT INTO a_stay_claim (stay_rowid, ver, seq, is_open, is_close, ccn, status) VALUES (?,?,?,?,?,?,?)",
                [(sid, ver, idx + 1, int(idx == 0), int(idx == s["close_idx"]), ccn, st)
                 for idx, (ver, ccn, st) in enumerate(s["claim_rows"])],
            )
        db.executemany("INSERT INTO a_ed VALUES (?,?,?,?)", eds)
        db.execute("COMMIT")
        self.time(drop, "analytic", t0, len(stays) + len(eds))
        return members

    # -------------------------------------------------- 7 risk
    def risk(self, drop):
        """Score each member-year whose diagnoses changed, once CMS has sent the member's status for the payment year."""
        if not self.hcc:
            return
        t0 = time.time()
        db = self.db
        for (mem, y) in db.execute("SELECT DISTINCT %s, substr(c.thru_dt, 1, 4) FROM c_claim c LEFT JOIN c_mbi m ON m.mbi = trim(c.mbi) "
                                   "WHERE c.chain IN (SELECT chain FROM touched) AND c.thru_dt IS NOT NULL AND c.src IN ('A', 'B')"
                                   % self.MEMBER):
            if mem and y and int(y) + 1 in self.hcc.adj:
                self.dirty.add((mem, int(y)))
        for r in db.execute("SELECT mbi, payment_month, sex, dob, medicaid, dual_status_code, orec, lti, raf_part_c, run_month "
                            "FROM raw_CMS_RISK WHERE _drop = ? AND _held IS NULL ORDER BY run_month", (drop,)):
            self.status[(r[0], r[1])] = r
            if r[1].endswith("-01"):
                self.status_new.add((r[0], int(r[1][:4]) - 1))
        mbis = defaultdict(set)
        for mbi, mem in db.execute("SELECT mbi, member FROM c_mbi"):
            mbis[mem].add(mbi)
        member_of = {}
        for mem, ms in mbis.items():
            for mbi in ms:
                member_of[mbi] = mem
        for mbi, y in self.status_new:
            if mbi in member_of:
                self.dirty.add((member_of[mbi], y))
        self.status_new = set()

        def status_for(mem, y):
            ids = mbis.get(mem) or ({mem[4:]} if mem.startswith("mbi:") else set())
            for pm in ("%d-01" % (y + 1), "%d-12" % y):
                for mbi in ids:
                    if (mbi, pm) in self.status:
                        return self.status[(mbi, pm)]
            return None
        ready = defaultdict(set)
        for mem, y in self.dirty:
            if status_for(mem, y):
                ready[mem].add(y)
        db.execute("CREATE TEMP TABLE IF NOT EXISTS rm (member PRIMARY KEY)")
        db.execute("DELETE FROM rm")
        db.executemany("INSERT INTO rm VALUES (?)", [(m_,) for m_ in ready])
        dx = defaultdict(lambda: defaultdict(set))
        for mem, ty, code, src, svc, d in db.execute(
                "SELECT %s, c.type_cd, x.dx, c.src, c.svc, substr(c.thru_dt, 1, 4) FROM c_claim c LEFT JOIN c_mbi m ON m.mbi = trim(c.mbi) "
                "JOIN c_dx x ON x.ver = c.ver WHERE c.src IN ('A', 'B') AND %s IN (SELECT member FROM rm)" % (self.MEMBER, self.MEMBER)):
            if (src == "A" and ty in ("40", "60")) or (src == "B" and ty == "71" and svc == "1"):
                dx[mem][int(d)].add(code)
        db.execute("BEGIN")
        n = 0
        for mem, years in ready.items():
            for y in years:
                py = y + 1
                st_row = status_for(mem, y)
                dob = nd(st_row[3])
                if not dob:
                    continue
                age = py - int(dob[:4]) - ((2, 1) < (int(dob[5:7]), int(dob[8:10])))
                inst = st_row[7] == "Y"
                st = {"enrollment_status": "Institutional" if inst else "Continuing", "medicaid_status": "Yes",
                      "dual_status": "Full" if st_row[5] in ("02", "04", "08") else "Partial",
                      "orec": "Aged" if age >= 65 else "Disabled", "institutional_status": "Yes" if inst else "No",
                      "gender": "Female" if st_row[2] == "2" else "Male", "age": age,
                      "orig_disabled": st_row[6] == "1" and age >= 65}
                if inst:
                    st["medicaid_status"], st["dual_status"], st["orec"] = "", "", ""
                ps, lists = self.hcc.payment_score(py, st, dx[mem][y])
                db.execute("DELETE FROM a_risk WHERE member = ? AND py = ?", (mem, py))
                db.execute("INSERT INTO a_risk VALUES (?,?,?,?,?,?,?,?)",
                           (mem, py, y, ps["risk_score"], ps.get("raw_v24"), ps.get("raw_v28"),
                            " ".join(sorted({h for v in lists.values() for h in v[0]})), num(st_row[8])))
                self.dirty.discard((mem, y))
                n += 1
        db.execute("DELETE FROM risk_dirty")
        db.executemany("INSERT INTO risk_dirty VALUES (?,?)", sorted(self.dirty))
        db.execute("COMMIT")
        self.time(drop, "risk", t0, n)

    # -------------------------------------------------- 8 layer + witnesses
    def layer(self, drop):
        """The drop is done: mark it, so a saved load can be picked up after it (--resume)."""
        t0 = time.time()
        self.time(drop, "layer", t0, 0)

    @staticmethod
    def _has(conn, name):
        return conn.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (name,)).fetchone() is not None

    def witnesses(self):
        if not self.a.answer:
            return []
        t0 = time.time()
        key = {"member_month": "k_member_month", "discharges": "k_discharges", "episodes": "k_episodes",
               "ed_visits": "k_ed_visits", "member_year": "k_member_year", "members": "k_members",
               "claims": "k_claims", "measure_events": "k_measure_events"}
        for f, t in key.items():
            if not os.path.exists(os.path.join(self.a.answer, f + ".csv.gz")):
                continue        # older answer keys have no measure_events
            with gzip.open(os.path.join(self.a.answer, f + ".csv.gz"), "rt", newline="", encoding="utf-8") as fh:
                rd = csv.reader(fh)
                head = next(rd)
                self.db.execute("CREATE TABLE %s (%s)" % (t, ", ".join('"%s"' % h for h in head)))
                self.db.executemany("INSERT INTO %s VALUES (%s)" % (t, ",".join("?" * len(head))), rd)
        out = []
        for w in rows("witness.csv"):
            p = self.db.execute(w["pipeline_sql"]).fetchone()[0] or 0
            k = self.db.execute(w["answer_sql"]).fetchone()[0] or 0
            gap = (p - k) / k if k else 0
            out.append({"witness": w["witness"], "what": w["what"], "pipeline": p, "answer_key": k,
                        "gap": round(gap, 4), "within": int(abs(gap) <= float(w["tolerance"]))})
        self.time("end", "witness", t0, len(out))
        return out

    # -------------------------------------------------- driver
    def go(self):
        if self.a.finish:
            for t in ("k_member_month", "k_discharges", "k_episodes", "k_ed_visits", "k_member_year", "k_members",
                      "k_claims", "k_measure_events"):
                self.db.execute("DROP TABLE IF EXISTS " + t)
            self.reality("end")
            self.dump(self.witnesses())
            return
        drops = sorted(d for d in os.listdir(self.a.staging) if re.fullmatch(r"\d{4}-\d{2}", d))
        if self.a.drops:
            drops = drops[:self.a.drops]
        done = getattr(self, "done", set())
        drops = [d for d in drops if d not in done]
        if self.a.last:
            drops = drops[:self.a.last]
        # say what this run will do before it writes anything: a resumed copy may already hold a demo's months
        if self.a.resume:
            print(preview(done, drops), flush=True)
        if self.store is not None and not self.a.resume:
            t0 = time.time()
            self.dictionary()
            self.time("start", "layer", t0, len(self.attrs))
        for d in drops:
            t0 = time.time()
            landed = self.land(d)
            self.stage(d, landed)
            self.gate(d, landed)
            self.conform_drop(d)
            self.admit(d)
            self.analytic(d)
            self.risk(d)
            self.layer(d)
            if not self.a.quiet:
                print("%s  %6.1f s" % (d, time.time() - t0), file=sys.stderr, flush=True)
        self.reality("end")
        wit = self.witnesses()
        self.dump(wit)

    def reality(self, drop):
        """9 reality: contradictions no single row can show, flagged beside the data (reality/rows)."""
        t0 = time.time()
        sys.path.insert(0, os.path.join(HERE, "reality"))
        import reality
        n = reality.run(self.db)
        self.time(drop, "reality", t0, sum(n.values()))

    def dump(self, wit):
        w = self.a.work

        def save(name, cur):
            with open(os.path.join(w, name), "w", newline="", encoding="utf-8") as f:
                out = csv.writer(f, lineterminator="\n")
                out.writerow([c[0] for c in cur.description])
                out.writerows(cur)
        save("timing.csv", self.db.execute("SELECT * FROM timing"))
        save("receipts.csv", self.db.execute("SELECT * FROM receipts WHERE status <> 'landed' OR detail <> '' OR stage <> 'land'"))
        save("holds.csv", self.db.execute("SELECT feed, check_id, code, level, reason, count(*) n, min(drop_month), max(drop_month) "
                                          "FROM holds GROUP BY 1, 2, 3, 4, 5 ORDER BY n DESC"))
        if wit:
            with open(os.path.join(w, "witness.csv"), "w", newline="", encoding="utf-8") as f:
                out = csv.DictWriter(f, list(wit[0]), lineterminator="\n")
                out.writeheader()
                out.writerows(wit)
        t0 = time.time()
        have_key = bool(self.a.answer) and self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE name = 'k_measure_events'").fetchone() is not None
        res = measures(self.db, have_key)
        ev = measure_evidence(self.db)
        self.time("end", "measures", t0, len(res))
        with open(os.path.join(w, "measure_evidence.csv"), "w", newline="", encoding="utf-8") as f:
            out = csv.DictWriter(f, list(ev[0]), lineterminator="\n")
            out.writeheader()
            out.writerows(ev)
        with open(os.path.join(w, "measures.csv"), "w", newline="", encoding="utf-8") as f:
            out = csv.DictWriter(f, list(res[0]), lineterminator="\n")
            out.writeheader()
            out.writerows(res)
        hw = {"box": self.a.box, "os": platform.platform(), "python": platform.python_version(),
              "sqlite": sqlite3.sqlite_version, "cpus": os.cpu_count(), "cpu": cpu_name(), "memory_gb": memory_gb(),
              "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        with open(os.path.join(w, "hardware.csv"), "w", newline="", encoding="utf-8") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(["box", "key", "value"])
            for kk, v in hw.items():
                out.writerow([self.a.box, kk, v])


def cpu_name():
    try:
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def memory_gb():
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemTotal"):
                return round(int(line.split()[1]) / 1048576, 1)
    except OSError:
        pass
    try:
        import ctypes

        class M(ctypes.Structure):
            _fields_ = [("l", ctypes.c_ulong), ("p", ctypes.c_ulong), ("t", ctypes.c_ulonglong)] + [("x%d" % i, ctypes.c_ulonglong) for i in range(6)]
        m = M()
        m.l = ctypes.sizeof(M)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return round(m.t / 2 ** 30, 1)
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--staging", required=True)
    ap.add_argument("--answer")
    ap.add_argument("--meta", help="metadata folder from fetch_metadata.py (enables the risk stage)")
    ap.add_argument("--work", default=os.path.join(HERE, "out"))
    ap.add_argument("--drops", type=int, default=0)
    ap.add_argument("--box", default=platform.node())
    ap.add_argument("--no-admit", action="store_true", help="skip the kernel gate (the plain ETL route)")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--resume", action="store_true", help="carry on from a saved load in WORK: load the drops it hasn't")
    ap.add_argument("--last", type=int, default=0, help="with --resume: load only this many more drops")
    ap.add_argument("--finish", action="store_true", help="reopen WORK/work.db from a finished load and only run the witnesses and outputs")
    a = ap.parse_args()
    t0 = time.time()
    Run(a).go()
    print(json.dumps({"seconds": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    main()
