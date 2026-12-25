# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""How long does a one-row load take as the store grows? (cold read 2026-12-25, break 10: 2 ms at 10k rows, 62 ms at
about 260k, blamed on an unindexed time check.) Grows an in-memory store in 5,000-row batches, half of them replacing
earlier values so supersession times exist, and times 30 one-row admissions at each size. Prints CSV:
rows,median_ms. Run `python3 bench_single_row.py` (about a minute), or with a path to another kernel folder to compare.
"""
import datetime
import importlib.util
import os
import statistics
import sys
import time

folder = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("k", os.path.join(folder, "derpybase_mini.py"))
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
T0 = datetime.datetime(2026, 1, 1)
tick = [0]


def at():
    tick[0] += 1
    return (T0 + datetime.timedelta(minutes=tick[0])).strftime("%Y-%m-%dT%H:%MZ")


def row(i, ent, attr, value):
    return {"source_row": str(i), "entity": ent, "attr": attr, "value": value, "source": "crm", "origin": "observed",
            "valid_from": None, "valid_to": None}


conn = k.connect()
k.stage(conn, "dict", [row(1, "term:status", "meaning", "account status"), row(2, "term:status", "type", "text"),
                       row(3, "term:name", "meaning", "trading name"), row(4, "term:name", "type", "text")])
k.admit(conn, "dict", at())
print("rows,median_ms")
size, b = 0, 0
for target in (10000, 50000, 130000, 260000):
    while size < target:
        b += 1
        k.stage(conn, "g%d" % b, [row(i, "cust:%d" % (i % 2500 + 2500 * (b // 2)), "status", "v%d" % b) for i in range(5000)])
        k.admit(conn, "g%d" % b, at())
        size = conn.execute("SELECT COUNT(*) FROM store").fetchone()[0]
    times = []
    for j in range(30):
        tag = "one-%d-%d" % (target, j)
        k.stage(conn, tag, [row(0, "cust:one-%d-%d" % (target, j), "name", "x")])
        t = time.perf_counter()
        k.admit(conn, tag, at())
        times.append((time.perf_counter() - t) * 1000)
    print("%d,%.2f" % (size, statistics.median(times)))
