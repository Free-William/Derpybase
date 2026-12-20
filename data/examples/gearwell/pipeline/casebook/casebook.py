#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The buster casebook: for each case in cases.csv, run its frames (frames.csv) against a finished load and write
what came back. Each frame is one stage's view of the same robot or claim, so a case reads as: as sent, what the
stage did, the result.

Run:  python casebook.py --work /tmp/gwp/full [--store /tmp/gwp/full/store.db] [--out casebook.json]"""
import argparse
import csv
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import nd, num, nx, lpad, npi_ok  # noqa: E402


def rows(name):
    with open(os.path.join(HERE, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True, help="a work folder from run.py (work.db)")
    ap.add_argument("--store", help="the kernel store (default WORK/store.db, if there)")
    ap.add_argument("--out", default=os.path.join(HERE, "casebook.json"))
    a = ap.parse_args()
    dbs = {"work": sqlite3.connect(os.path.join(a.work, "work.db"))}
    store = a.store or os.path.join(a.work, "store.db")
    if os.path.exists(store):
        dbs["store"] = sqlite3.connect(store)
    for name, fn, n in (("nd", nd, 1), ("nx", nx, 1), ("num", num, 1), ("lpad", lpad, 2), ("npi_ok", npi_ok, 1)):
        dbs["work"].create_function(name, n, fn, deterministic=True)
    frames = rows("frames.csv")
    out = []
    for c in rows("cases.csv"):
        params = dict(p.split("=", 1) for p in c["params"].split(";") if p)
        case = dict(c, frames=[])
        for f in (f for f in frames if f["case"] == c["case"]):
            db = dbs.get(f["db"])
            if db is None:
                case["frames"].append(dict(f, columns=[], rows=[], note="no %s database given" % f["db"]))
                continue
            cur = db.execute(f["sql"], {k: v for k, v in params.items() if ":" + k in f["sql"]})
            case["frames"].append(dict(f, columns=[d[0] for d in cur.description], rows=[list(r) for r in cur.fetchall()]))
        out.append(case)
        empty = [f["step"] for f in case["frames"] if not f["rows"]]
        print("%s %-8s %s%s" % (c["case"], c["outcome"], c["title"], "  (empty frames: %s)" % ", ".join(empty) if empty else ""))
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, default=str)


if __name__ == "__main__":
    main()
