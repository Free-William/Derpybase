# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""prove: run a store's approved checks against a folder of CSV tables, and record what each one gave.

A check is rows: a query, the value it expects, and a break (the tempting wrong way), which must give something else.
This file only runs them, in an in-memory SQLite that may do nothing but read, and hands the results to the door as
observed rows. The gate, not this file, decides whether a check may be called passed: rules.csv refuses one whose
break never ran or never differed. A query gets a budget of steps and no value past a megabyte.

A result is written as one line: columns joined by ' | ', rows by '; ', numbers as SQLite prints them. A check's
expected value must be written the same way.

  python modules/trace/prove.py DATA_FOLDER --dir STORE [--pack PACK] [--at YYYY-MM-DDTHH:MM]"""
import csv
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "paper-trail"))
import paper_trail as pt  # noqa: E402
from paper_trail import door, rowapp  # noqa: E402

STEPS, FAILED = 20000000, "could not run"
READS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


def tables(folder):
    """Every .csv in the folder as a table of the same name. Whole numbers and decimals are stored as numbers, a
    blank as NULL, everything else as text."""
    db = sqlite3.connect(":memory:")
    for name in sorted(n for n in os.listdir(folder) if n.endswith(".csv")):
        with open(os.path.join(folder, name), newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        if not rows or len(set(rows[0])) != len(rows[0]) or any(len(r) != len(rows[0]) for r in rows):
            raise ValueError("%s isn't a table: it needs a header of distinct names and rows of the same width" % name)
        table = re.sub(r"\W", "_", name[:-4])
        cols = [re.sub(r"\W", "_", c) for c in rows[0]]
        db.execute('CREATE TABLE "%s" (%s)' % (table, ", ".join('"%s"' % c for c in cols)))
        typed = [[None if v == "" else int(v) if re.fullmatch(r"-?\d+", v) else float(v) if re.fullmatch(r"-?\d+\.\d+", v) else v
                  for v in r] for r in rows[1:]]
        db.executemany('INSERT INTO "%s" VALUES (%s)' % (table, ", ".join("?" * len(cols))), typed)
    db.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in READS else sqlite3.SQLITE_DENY)
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1000000)   # no value, and no query, longer than a megabyte
    return db


def answer(db, query):
    """A query's result as one line: columns joined by ' | ', rows by '; '. An error is the answer, said as one, and so is a
    query that runs past its budget of steps."""
    budget = [STEPS]

    def tick():   # called every thousand steps; a true answer stops the query
        budget[0] -= 1000
        return budget[0] < 0
    db.set_progress_handler(tick, 1000)
    try:
        return "; ".join(" | ".join("" if v is None else str(v) for v in row) for row in db.execute(query).fetchall())
    except sqlite3.Error as e:
        return "%s: %s" % (FAILED, "it ran past its budget of steps" if budget[0] < 0 else e)
    finally:
        db.set_progress_handler(None, 0)


def main(argv):
    argv, opt = list(argv), {}
    for flag in ("dir", "pack", "at"):
        if "--" + flag in argv:
            i = argv.index("--" + flag)
            opt[flag] = argv[i + 1]
            del argv[i:i + 2]
    if len(argv) != 1 or not opt.get("dir"):
        print(__doc__)
        return 2
    pack, d = opt.get("pack", os.path.join(HERE, "pack")), opt["dir"]
    db = tables(argv[0])
    ents = rowapp.state(rowapp.build(pack, d)[0], approved=True)[0]   # a proposed check is never run
    facts = []
    for e in sorted((e for e in ents.values() if e.get("kind") == "check" and e.get("query")), key=lambda e: e["id"]):
        got, broke = answer(db, e["query"]), answer(db, e["break_query"]) if e.get("break_query") else ""
        ok = got == e.get("expects", "") and broke not in ("", e.get("expects", "")) and not broke.startswith(FAILED)
        facts += [(e["id"], "got", got), (e["id"], "break_got", broke), (e["id"], "result", "passed" if ok else "failed")]
        print("%s %s: expected %s, got %s; the break gave %s" % ("ok  " if ok else "FAIL", e["id"], e.get("expects", ""), got, broke or "nothing"))
    if not facts:
        raise ValueError("no approved check with a query in %s" % d)
    page, held = door.save(pack, d, facts, "the prover (sqlite %s)" % sqlite3.sqlite_version, "observed",
                           what="paper trail", now=opt.get("at"), limit=20000)
    for h in held:
        print("HELD %s %s: %s" % (h["entity"], h["attr"], h["reason"]))
    print("page: %s" % page)
    return 1 if held or any(f[2] == "failed" for f in facts) else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError, OSError) as e:
        print("not done: %s" % e)
        sys.exit(3)
