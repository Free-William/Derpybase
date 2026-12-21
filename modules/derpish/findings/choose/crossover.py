# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Where each rung wins for the kernel gate, and what the chooser lost by guessing (regret).
Every rung is timed at each size (fresh process state, build included the first time), then a fresh chooser with an
empty receipts file picks at each size in the same order a real day would see them. Writes crossover.csv."""
import csv
import itertools
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "kernel"))
import dkernel as D

SIZES = [10, 100, 1000, 10000, 50000]


def batch(n):
    one = {"bad bound": 0, "from": D.LANE_LO, "to": D.LANE_HI, "link part": 0, "term": "approved", "known type": 1,
           "fits type": 1, "versions": 1, "value": "x", "blank ok": 0, "in domain": 1}
    vs = [dict(one), dict(one, versions=2), dict(one, value=" "), dict(one, **{"in domain": 0}),
          dict(one, term="proposed")]
    rows = list(itertools.islice(itertools.cycle(vs), n))
    return {k: [r[k] for r in rows] for k in one}


def main():
    T = D.language()
    os.environ["DERPISH_BUILT"] = tempfile.mkdtemp()
    t = time.perf_counter(); built = D.build_c(T); build_ms = (time.perf_counter() - t) * 1000
    t = time.perf_counter(); D.decide(T, batch(10), "duckdb"); duck_first = (time.perf_counter() - t) * 1000
    alone = {}
    for n in SIZES:
        cols = batch(n)
        for rung in ("interpret", "c", "duckdb"):
            t = time.perf_counter()
            D.interpret(T, D.as_rows(cols)) if rung == "interpret" else D.decide(T, cols, rung, built)
            alone[n, rung] = (time.perf_counter() - t) * 1000
    out = []
    for state in ("cold", "warm"):   # cold: nothing built on this machine yet; warm: the gate library was kept
        if state == "cold":
            os.environ["DERPISH_BUILT"] = tempfile.mkdtemp()
        rec = os.path.join(tempfile.mkdtemp(), "m.csv")
        D._BUILT.clear(); D._CHOOSERS.clear()
        for n in SIZES:
            t = time.perf_counter()
            _, pick, _ = D.choose(T, batch(n), rec)
            took = (time.perf_counter() - t) * 1000
            best = min(("interpret", "c", "duckdb"), key=lambda r: alone[n, r])
            out.append({"machine state": state, "rows": n, "interpret ms": "%.2f" % alone[n, "interpret"],
                        "c ms": "%.2f" % alone[n, "c"], "duckdb ms": "%.2f" % alone[n, "duckdb"],
                        "fastest once built": best, "chose": pick,
                        "chooser ms (incl. any build and shadow run)": "%.2f" % took,
                        "regret ms": "%.2f" % (took - alone[n, best])})
    with open(os.path.join(HERE, "crossover.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(r)
    print("c build: %.0f ms" % build_ms)
    print("duckdb first call (open + load): %.0f ms" % duck_first)


if __name__ == "__main__":
    main()
