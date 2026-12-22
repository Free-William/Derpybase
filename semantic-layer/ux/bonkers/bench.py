# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Time the whole road at a scale: generate, read through the crosswalk, roll, then answer the page's questions
(rows/questions.csv) twice: live on every line, and from the rolls. Additive answers must match exactly.

  python bench.py --scale 1 10 100 --box container      (writes runs/<box>-s<scale>.json and prints a table)

Peak memory is the process's peak resident set (ru_maxrss), so run one scale per process when it matters (--fresh).
"""
import argparse
import csv
import json
import os
import platform
import resource
import subprocess
import sys
import time

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen  # noqa: E402
import rolls  # noqa: E402


def questions():
    with open(os.path.join(HERE, "rows", "questions.csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def timed(con, sql, reps=3):
    best, out = None, None
    for _ in range(reps):
        t = time.perf_counter()
        out = con.execute(sql).fetchall()
        dt = time.perf_counter() - t
        best = dt if best is None else min(best, dt)
    return best, out


def norm(res):
    return sorted(tuple(round(float(v), 2) if isinstance(v, (int, float)) or hasattr(v, "as_tuple") else v
                        for v in r) for r in res)


def run(scale, years, box, memory=None, threads=None, keep=False):
    db = os.path.join(HERE, "out", f"bench-s{scale:g}.duckdb")
    os.makedirs(os.path.dirname(db), exist_ok=True)
    for p in (db, db + ".wal"):
        if os.path.exists(p):
            os.remove(p)
    con = duckdb.connect(db)
    if memory:
        con.execute(f"SET memory_limit = '{memory}'")
    if threads:
        con.execute(f"SET threads = {threads}")
    t = time.time()
    g = gen.build(con, scale, years, log=lambda *_: None)
    t_gen = time.time() - t
    t = time.time()
    r = rolls.build(con, log=lambda *_: None)
    t_roll = time.time() - t
    out = dict(box=box, scale=scale, years=years, robots=g["robots"], lines=g["lines"], gen_s=round(t_gen, 2),
               roll_s=round(t_roll, 2), lines_per_s=round(g["lines"] / max(t_gen, 1e-9)), rolls=r,
               cpu=platform.processor() or platform.machine(), cores=os.cpu_count(),
               threads=con.execute("SELECT current_setting('threads')").fetchone()[0],
               memory_limit=con.execute("SELECT current_setting('memory_limit')").fetchone()[0],
               db_mb=round(os.path.getsize(db) / 1e6), questions=[])
    for q in questions():
        live_s, live = timed(con, q["live"])
        row = dict(id=q["id"], asks=q["asks"], live_ms=round(live_s * 1000, 1))
        if q["rolled"]:
            roll_s, rolled = timed(con, q["rolled"])
            row["rolled_ms"] = round(roll_s * 1000, 1)
            row["match"] = norm(live) == norm(rolled)
        out["questions"].append(row)
    out["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    con.close()
    if not keep:
        for p in (db, db + ".wal"):
            if os.path.exists(p):
                os.remove(p)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--scale", type=float, nargs="+", default=[1])
    ap.add_argument("--years", type=int, default=100)
    ap.add_argument("--box", default=platform.node() or "box")
    ap.add_argument("--memory")
    ap.add_argument("--threads", type=int)
    ap.add_argument("--keep", action="store_true", help="keep the .duckdb file (export.py reads it)")
    ap.add_argument("--fresh", action="store_true", help="one process per scale, so peak memory is per scale")
    a = ap.parse_args()
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    for s in a.scale:
        if a.fresh and len(a.scale) > 1:
            cmd = [sys.executable, __file__, "--scale", str(s), "--years", str(a.years), "--box", a.box]
            cmd += (["--memory", a.memory] if a.memory else []) + (["--threads", str(a.threads)] if a.threads else [])
            cmd += ["--keep"] if a.keep else []
            subprocess.run(cmd, check=True)
            continue
        o = run(s, a.years, a.box, a.memory, a.threads, a.keep)
        path = os.path.join(HERE, "runs", f"{a.box}-s{s:g}-y{a.years}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(o, f, indent=1)
        print(f"{a.box} scale {s:g}: {o['robots']:,} robots, {o['lines']:,} lines, generate {o['gen_s']}s "
              f"({o['lines_per_s']:,} lines/s), roll {o['roll_s']}s, peak {o['peak_rss_mb']:,} MB")
        for q in o["questions"]:
            print(f"   {q['id']} live {q['live_ms']:>9} ms   rolled {q.get('rolled_ms', '-'):>7} ms   "
                  f"match {q.get('match', '-')}   {q['asks']}")


if __name__ == "__main__":
    main()
