# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Every question in layer/questions.csv, three ways (asof, snapshot, folded where it applies), at several scales, memory limits and thread
counts, in DuckDB. Checks every way gives the asof answer. Appends to results.csv.
Usage: python bench.py --scales 1 10 50 200 --mem 1GB 4GB 12GB --threads 1 4 [--profile name] [--hows asof rolled]"""
import argparse
import csv
import os
import platform
import statistics
import subprocess
import sys
import time

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layer  # noqa: E402


def norm(rows):
    out = []
    for r in rows:
        out.append(tuple(round(float(x), 4) if isinstance(x, (float,)) or type(x).__name__ == "Decimal" else x for x in r))
    return sorted(out, key=repr)


def timed(con, sql, reps):
    ts, res = [], None
    for _ in range(reps):
        t = time.perf_counter()
        res = con.execute(sql).fetchall()
        ts.append((time.perf_counter() - t) * 1000)
    return res, ts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scales", type=int, nargs="+", default=[1, 10])
    ap.add_argument("--mem", nargs="+", default=["12GB"])
    ap.add_argument("--threads", type=int, nargs="+", default=[4])
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--profile", default="cloud-container")
    ap.add_argument("--hows", nargs="+", default=["asof", "snapshot", "folded", "rolled", "best"])
    ap.add_argument("--out", default=os.path.join(HERE, "results.csv"))
    a = ap.parse_args()
    L = layer.Layer()
    cols = ["profile", "cpu", "scale", "robots", "member_months", "claims", "db_mb", "memory_limit", "threads", "question", "how",
            "first_ms", "warm_ms", "rows_out", "same_answer", "note"]
    new = not os.path.exists(a.out)
    f = open(a.out, "a", newline="")
    w = csv.DictWriter(f, cols, lineterminator="\n")
    if new:
        w.writeheader()
    cpu = platform.processor() or platform.machine()
    for s in a.scales:
        db = "/tmp/scale-%d.duckdb" % s
        if not os.path.exists(db):
            subprocess.run([sys.executable, os.path.join(HERE, "gen.py"), "--scale", str(s), "--db", db], check=True)
        con = duckdb.connect(db)
        t = time.perf_counter()
        con.execute(layer.SNAP)
        snap_ms = (time.perf_counter() - t) * 1000
        t = time.perf_counter()
        con.execute(layer.FOLD)
        fold_ms = (time.perf_counter() - t) * 1000
        t = time.perf_counter()
        for st in L.roll_sql():
            con.execute(st)
        roll_ms = (time.perf_counter() - t) * 1000
        roll_rows = con.execute("SELECT sum(estimated_size) FROM duckdb_tables() WHERE table_name LIKE 'roll %'").fetchone()[0]
        sizes = {tb: con.execute("SELECT count(*) FROM " + tb).fetchone()[0] for tb in ("robots", "mm", "claims")}
        con.close()
        db_mb = round(os.path.getsize(db) / 2 ** 20, 1)
        base = dict(profile=a.profile, cpu=cpu, scale=s, robots=sizes["robots"], member_months=sizes["mm"], claims=sizes["claims"], db_mb=db_mb)
        w.writerow(dict(base, memory_limit="", threads="", question="(build snapshot)", how="snapshot", first_ms=round(snap_ms, 1), warm_ms="",
                        rows_out="", same_answer="", note="member-month attribute table from the tall table, built once"))
        w.writerow(dict(base, memory_limit="", threads="", question="(build fold)", how="folded", first_ms=round(fold_ms, 1), warm_ms="",
                        rows_out="", same_answer="", note="claims folded to robot x service month beside the attributes, built once"))
        w.writerow(dict(base, memory_limit="", threads="", question="(build rolls)", how="rolled", first_ms=round(roll_ms, 1), warm_ms="",
                        rows_out=roll_rows, same_answer="", note="every additive measure summed once per roll in rolls.csv"))
        for mem in a.mem:
            for th in a.threads:
                con = duckdb.connect(db, read_only=True)
                con.execute("SET memory_limit='%s'; SET threads=%d; SET temp_directory='/tmp/duck-spill'" % (mem, th))
                for q in L.questions:
                    answers = {}
                    for how in ["asof"] + [h for h in a.hows if h != "asof"]:
                        row = dict(base, memory_limit=mem, threads=th, question=q, how=how)
                        try:
                            sql = L.sql(q, how)
                            res, ts = timed(con, sql, a.reps + 1)
                            answers[how] = norm(res)
                            row.update(first_ms=round(ts[0], 1), warm_ms=round(statistics.median(ts[1:]), 1), rows_out=len(res))
                        except layer.Refused as e:
                            row.update(note="refused: %s" % e)
                        except duckdb.Error as e:
                            row.update(note="failed: %s" % str(e).splitlines()[0][:160])
                        if how != "asof" and how in answers and "asof" in answers:
                            row["same_answer"] = answers["asof"] == answers[how]
                        w.writerow(row)
                        f.flush()
                        print(s, mem, th, q[:34], how, row.get("warm_ms"), row.get("same_answer", ""), row.get("note", "")[:80], flush=True)
                con.close()
    f.close()


if __name__ == "__main__":
    main()
