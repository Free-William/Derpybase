#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for the real-data example sets. Run: python check.py [set ...]   or   python check.py --self-test

For each set: the raw file matches MANIFEST.csv's sha256; build.py runs and every table it writes is described
column for column in semantic/dictionary.csv (and nothing described is missing); every value parses as its type and
sits in its allowed list; keys are unique; every relationship resolves (no orphans); measures and hierarchies name
real tables and fields; every hold names a real row and that row's held field is blank (held, never guessed).
--self-test breaks a copy of a set in five known ways and requires each break to fail."""
import csv
import datetime as dt
import gzip
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import exlib  # noqa: E402


def rd(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def type_ok(t, v):
    try:
        if t == "integer":
            int(v)
        elif t == "decimal":
            float(v)
        elif t == "date":
            dt.date.fromisoformat(v)
        elif t == "month":
            dt.date.fromisoformat(v + "-01")
        elif t == "boolean":
            return v in ("0", "1", "true", "false")
        return True
    except ValueError:
        return False


def check_set(d, build=True):
    probs = []
    if build:   # a set whose big raw file is fetched on build (MANIFEST keep=fetch) gets it before the check below
        r = subprocess.run([sys.executable, os.path.join(d, "build.py")], capture_output=True, text=True)
        if r.returncode:
            return probs + ["build.py failed: " + (r.stderr.strip().splitlines() or ["?"])[-1]]
        build = False
    for m in rd(os.path.join(d, "raw", "MANIFEST.csv")):
        p = os.path.join(d, "raw", m["file"])
        try:
            data = gzip.open(p, "rb").read() if p.endswith(".gz") else open(p, "rb").read()
        except (OSError, EOFError) as e:
            probs.append("raw %s: can't be read (%s)" % (m["file"], e))
            continue
        if hashlib.sha256(data).hexdigest() != m["sha256"]:
            probs.append("raw %s: sha256 doesn't match MANIFEST.csv" % m["file"])
    if build:
        r = subprocess.run([sys.executable, os.path.join(d, "build.py")], capture_output=True, text=True)
        if r.returncode:
            return probs + ["build.py failed: " + (r.stderr.strip().splitlines() or ["?"])[-1]]
    dic = rd(os.path.join(d, "semantic", "dictionary.csv"))
    tables = {}
    for f in sorted(os.listdir(os.path.join(d, "tables"))):
        if f.endswith(".csv"):
            tables[f[:-4]] = rd(os.path.join(d, "tables", f))
    by = {}
    for x in dic:
        by.setdefault(x["table"], {})[x["field"]] = x
        if x["type"] not in exlib.TYPES:
            probs.append("dictionary %s.%s: type %r isn't one of %s" % (x["table"], x["field"], x["type"], exlib.TYPES))
    for t, rows in tables.items():
        cols = list(rows[0]) if rows else []
        desc = by.get(t, {})
        for c in cols:
            if c not in desc:
                probs.append("%s.%s: in the table but not in the dictionary" % (t, c))
        for c in desc:
            if c not in cols:
                probs.append("%s.%s: in the dictionary but not in the table" % (t, c))
        for c in cols:
            x = desc.get(c)
            if not x:
                continue
            allowed = set(x["allowed"].split("|")) if x["allowed"] else None
            bad = [v for v in (r[c] for r in rows) if v != "" and (not type_ok(x["type"], v) or (allowed and v not in allowed))]
            if bad:
                probs.append("%s.%s: %d values break type %s or the allowed list, e.g. %r" % (t, c, len(bad), x["type"], bad[0]))
            if x["role"] == "key" and t.startswith("dim_") or (x["role"] == "key" and c == cols[0]):
                vals = [r[c] for r in rows]
                if len(set(vals)) != len(vals) or "" in vals:
                    probs.append("%s.%s: key not unique or has blanks" % (t, c))
    for rel in rd(os.path.join(d, "semantic", "relationships.csv")):
        if rel["from_table"] not in tables or rel["to_table"] not in tables:
            probs.append("relationship %s -> %s: table missing" % (rel["from_table"], rel["to_table"]))
            continue
        keys = {r[rel["to_field"]] for r in tables[rel["to_table"]]}
        orphans = [r[rel["from_field"]] for r in tables[rel["from_table"]] if r[rel["from_field"]] not in ("",) and r[rel["from_field"]] not in keys]
        if orphans:
            probs.append("relationship %s.%s -> %s.%s: %d orphans, e.g. %r" % (rel["from_table"], rel["from_field"], rel["to_table"],
                                                                               rel["to_field"], len(orphans), orphans[0]))
    for m in rd(os.path.join(d, "semantic", "measures.csv")):
        if m["table"] not in tables:
            probs.append("measure %s: no table %s" % (m["name"], m["table"]))
            continue
        names = set(re.findall(r"\b[a-z_][a-z0-9_]*\b", re.sub(r"'[^']*'", "", m["expr"]))) - {"sum", "count", "avg", "min", "max", "where", "and", "or", "not", "distinct"}
        missing = names - set(by.get(m["table"], {}))
        if missing:
            probs.append("measure %s: names unknown fields %s" % (m["name"], sorted(missing)))
    for h in rd(os.path.join(d, "semantic", "hierarchies.csv")):
        if h["field"] not in by.get(h["table"], {}):
            probs.append("hierarchy %s: no field %s.%s" % (h["hierarchy"], h["table"], h["field"]))
    hp = os.path.join(d, "holds.csv")
    if os.path.exists(hp):
        index = {t: {r[list(r)[0]]: r for r in rows} for t, rows in tables.items() if rows}
        for h in rd(hp):
            row = index.get(h["table"], {}).get(h["key"])
            if row is None:
                probs.append("hold %s %s: no such row" % (h["table"], h["key"]))
            elif h["code"] != "HOLD-NO-GUESTS" and row.get(h["field"], "") != "":
                probs.append("hold %s %s.%s: the held value is still in the table (%r)" % (h["table"], h["key"], h["field"], row[h["field"]]))
    return probs


def sets(names=None):
    return [os.path.join(HERE, n) for n in (names or sorted(os.listdir(HERE)))
            if os.path.isdir(os.path.join(HERE, n, "semantic"))]


def self_test():
    """Each break must fail; a checker that passes them all checks nothing."""
    src = next(d for d in sets() if rd(os.path.join(d, "raw", "MANIFEST.csv")))   # first set with a raw file to break
    fails = 0

    def broken(name, mutate):
        nonlocal fails
        tmp = tempfile.mkdtemp()
        d = os.path.join(tmp, os.path.basename(src))
        shutil.copytree(src, d)
        shutil.copy(os.path.join(HERE, "exlib.py"), tmp)
        mutate(d)
        probs = check_set(d, build=False)
        ok = bool(probs)
        print(("PASS " if ok else "FAIL ") + "self-test: %s is caught %s" % (name, probs[:1]))
        fails += not ok

    def edit_table(d, fn):
        t = os.path.join(d, "tables", sorted(f for f in os.listdir(os.path.join(d, "tables")) if f.startswith("dim_"))[0])
        rows = rd(t)
        fn(rows)
        exlib.write(t, list(rows[0]), rows)

    def bad_type(d):
        dic = os.path.join(d, "semantic", "dictionary.csv")
        rows = rd(dic)
        for r in rows:
            if r["type"] == "text" and r["role"] == "attribute":
                r["type"] = "integer"
                break
        exlib.write(dic, exlib.DICT_COLS, rows)
    broken("a text column declared as integer", bad_type)
    broken("an undeclared column", lambda d: edit_table(d, lambda rows: [r.__setitem__("extra", "x") for r in rows]))
    broken("a dimension key removed (orphans)", lambda d: edit_table(d, lambda rows: rows.pop(0)))
    broken("a raw file that isn't the published one", lambda d: open(os.path.join(d, "raw", rd(os.path.join(d, "raw", "MANIFEST.csv"))[0]["file"]), "ab").write(b"x"))

    def unheld(d):
        holds = rd(os.path.join(d, "holds.csv"))
        h = next(x for x in holds if x["code"] != "HOLD-NO-GUESTS")
        t = os.path.join(d, "tables", h["table"] + ".csv")
        rows = rd(t)
        for r in rows:
            if r[list(r)[0]] == h["key"]:
                r[h["field"]] = h["value"]
        exlib.write(t, list(rows[0]), rows)
    broken("a held value put back in the table", unheld)
    return fails


def main(argv):
    if "--self-test" in argv:
        return 1 if self_test() else 0
    bad = 0
    for d in sets([a for a in argv if not a.startswith("-")] or None):
        probs = check_set(d)
        print(("PASS " if not probs else "FAIL ") + os.path.basename(d) + ("" if not probs else ":"))
        for p in probs:
            print("   " + p)
        bad += bool(probs)
    if not argv or "--suite" in argv:
        bad += suite_room()
    return 1 if bad else 0


def suite_room():
    """Every Studio cut must leave room to explore (suite/rules.csv); export.py enforces it."""
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "suite", "export.py"), tmp],
                           capture_output=True, text=True)
    print(("PASS " if r.returncode == 0 else "FAIL ") + "suite cuts leave room to explore (suite/rules.csv)")
    if r.returncode:
        print("   " + (r.stderr or r.stdout).strip().replace("\n", "\n   "))
    return r.returncode != 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
