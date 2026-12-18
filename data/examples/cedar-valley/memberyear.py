#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Pop health view: one row per member per year, every column defined by a row in spec/member_year.csv.
Run: python memberyear.py TABLEDIR   (reads the fact tables there, writes TABLEDIR/fact_member_year.csv)
how: key | last | count | any | sum:<field> | readmit:<days> | pdc.  where: field=a|b;field!=x (all must hold)."""
from bisect import bisect_left
import csv
import datetime as dt
import os
import sys
import warnings
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def rd(path):
    with open(path, newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def test(where):
    conds = []
    for part in filter(None, where.split(";")):
        neg = "!=" in part
        f, v = part.split("!=" if neg else "=")
        conds.append((f, set(v.split("|")), neg))
    return lambda r: all((r[f] in vs) != neg for f, vs, neg in conds)


DATE = {"fact_eligibility": "month", "fact_claim": "from_date", "fact_rx": "fill_date", "fact_member_condition": None}


def readmissions(stays, days):
    """Count once per admission, using the latest strictly earlier discharge across years."""
    counts = defaultdict(int)
    starts, ends = [], []
    for start, end in stays:
        if end < start:
            warnings.warn(f"HOLD-ORDER: excluded stay from readmissions, discharge {end} precedes admission {start}")
            continue
        starts.append(start)
        ends.append(end)
    ends.sort()
    for start in starts:
        i = bisect_left(ends, start)
        if i and (dt.date.fromisoformat(start) - dt.date.fromisoformat(ends[i - 1])).days <= days:
            counts[start[:4]] += 1
    return counts


def main(tdir):
    spec = list(rd(os.path.join(HERE, "spec", "member_year.csv")))
    cols = [s["field"] for s in spec]
    out = {}
    years = sorted({r["month"][:4] for r in rd(os.path.join(tdir, "fact_eligibility.csv"))})
    stays, fills = defaultdict(list), defaultdict(lambda: defaultdict(list))
    for table in DATE:
        mine = [s for s in spec if s["from"] == table and s["how"] != "key"]
        tests = [(s, test(s["where"])) for s in mine]
        for r in rd(os.path.join(tdir, table + ".csv")):
            if not r["member_id"]:
                continue   # held: no member to count it for
            ys = [DATE[table] and r[DATE[table]][:4]] if DATE[table] else years
            for y in ys:
                k = (r["member_id"], y)
                if table == "fact_eligibility":
                    row = out.setdefault(k, {"member_id": k[0], "year": y})
                else:
                    row = out.get(k)
                    if row is None:
                        continue   # no eligibility that year: those claims are held elsewhere, not counted here
                for s, ok in tests:
                    if not ok(r):
                        continue
                    f, how = s["field"], s["how"]
                    if how == "last":
                        row[f] = r[f]
                    elif how == "count":
                        row[f] = row.get(f, 0) + 1
                    elif how == "any":
                        row[f] = 1
                    elif how.startswith("sum:"):
                        v = r[how[4:]]
                        row[f] = row.get(f, 0.0) + (float(v) if v else 0.0)
                    elif how.startswith("readmit:"):
                        stays[f, k[0]].append((r["from_date"], r["thru_date"]))
                    elif how == "pdc":
                        fills[k][r["drug_class"]].append((r["fill_date"], int(r["days_supply"])))
    for s in spec:
        f, how = s["field"], s["how"]
        if how.startswith("readmit:"):
            for k, row in out.items():
                row[f] = 0
            for (field, member), history in stays.items():
                if field == f:
                    for year, count in readmissions(history, int(how[8:])).items():
                        out[member, year][f] = count
            continue
        for k, row in out.items():
            if how == "pdc":
                ratios = []
                for cls, fs in fills.get(k, {}).items():
                    if len(fs) < 2:
                        continue
                    fs.sort()
                    first = dt.date.fromisoformat(fs[0][0])
                    # window: first fill to year end, or to the end of the last fill when the member left before then
                    last = min(dt.date(int(k[1]), 12, 31), dt.date.fromisoformat(fs[-1][0]) + dt.timedelta(fs[-1][1] - 1))
                    covered = set()
                    for d, n in fs:
                        d0 = dt.date.fromisoformat(d)
                        covered.update(d0 + dt.timedelta(i) for i in range(n) if d0 + dt.timedelta(i) <= last)
                    ratios.append(len(covered) / ((last - first).days + 1))
                row[f] = "%.3f" % (sum(ratios) / len(ratios)) if ratios else ""
            elif how.startswith("sum:"):
                row[f] = "%.2f" % row.get(f, 0.0)
            elif how in ("count", "any"):
                row[f] = row.get(f, 0)
            else:
                row.setdefault(f, "")
    with open(os.path.join(tdir, "fact_member_year.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["member_year"] + cols, lineterminator="\n")
        w.writeheader()
        for k in sorted(out):
            w.writerow(dict(out[k], member_year="%s:%s" % k))
    print("%d member-years" % len(out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "tables"))
