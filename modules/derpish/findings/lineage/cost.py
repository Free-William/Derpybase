# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The cost of lineage (R2's measure): the plain run against the lineage run, same rows, same answers, on a few
thousand rows. Time is the best of 3 runs; memory is the tracemalloc peak of one run. Writes cost.csv.

  python3 cost.py"""
import csv
import os
import random
import sys
import time
import tracemalloc

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "kernel"))
import lineage as L  # noqa: E402
import test_lineage as TL  # noqa: E402

dl = L.dl


def measure(f):
    best = None
    for _ in range(3):
        t = time.perf_counter()
        out = f()
        dt = time.perf_counter() - t
        best = dt if best is None else min(best, dt)
    tracemalloc.start()
    f()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return out, best, peak


def main():
    T = dl.Language()
    rows_out = []
    for n in (1000, 5000):
        rows = TL.table(random.Random(n), n)
        for prog in TL.PROGRAMS:
            plain, tp, mp = measure(lambda: dl.run(T, prog, "tables", {"rows": rows}))
            (got, lin), tl, ml = measure(lambda: L.run(T, prog, "tables", {"rows": rows}))
            assert got == plain, prog
            tags = sum(len(t) for t in lin.values())
            rows_out.append([prog, n, len(plain), tags, "%.4f" % tp, "%.4f" % tl, "%.2f" % (tl / tp), mp, ml,
                             "%.2f" % (ml / mp), (ml - mp) // n])
    import dkernel as D
    TK = D.language()
    rnd = random.Random(3)
    facts = [L.Row(i, {"bad bound": 0, "from": rnd.randint(0, 9), "to": rnd.randint(0, 9), "link part": 0,
                       "term": rnd.choice(["approved", "missing"]), "known type": 1, "fits type": int(rnd.random() < .9),
                       "versions": rnd.choice([1, 2]), "value": rnd.choice(["x", ""]), "blank ok": 0, "in domain": 1})
             for i in range(5000)]
    plain, tp, mp = measure(lambda: [dl.run(TK, D.PROGRAM, D.SCOPE, {"row": f}) for f in facts])
    ran, tl, ml = measure(lambda: [L.run(TK, D.PROGRAM, D.SCOPE, {"row": f}) for f in facts])
    assert [a for a, _ in ran] == plain
    tags = sum(len(t) for _, t in ran)
    rows_out.append(["kernel gate (one run per row)", 5000, 5000, tags, "%.4f" % tp, "%.4f" % tl, "%.2f" % (tl / tp),
                     mp, ml, "%.2f" % (ml / mp), (ml - mp) // 5000])
    with open(os.path.join(HERE, "cost.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["program", "rows", "answers", "lineage tags", "plain seconds", "lineage seconds", "time x",
                    "plain peak bytes", "lineage peak bytes", "memory x", "extra bytes per row"])
        w.writerows(rows_out)
    for r in rows_out:
        print(r)


if __name__ == "__main__":
    main()
