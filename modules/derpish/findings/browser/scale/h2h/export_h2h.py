# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The same data for Studio, Tableau and Power BI (head-to-head plan: h2h/plan.md).

For a scale it writes OUT/<scale>/:
  parquet/<table>.parquet   every source, for Power BI (Power Query's Parquet connector) and for Studio's DuckDB
  derpy-h2h.hyper           the same tables in Tableau's own engine (Hyper API), so Tableau isn't timed on a
                            connector it doesn't ship with
  truth.json                row counts and the answers to every question and zoom step, from DuckDB's asof path,
                            so all three tools are checked against one set of numbers
Tables: the six sources from gen.py plus `snap` (member-month attributes taken as of each month from the tall
table). snap is help we give Tableau and Power BI: neither can do an as-of range join in its model, so without it
they couldn't answer the county questions at all. Studio uses it too: the fold that its zoom reads is built from snap.
Usage: python export_h2h.py OUT 50 200 [--no-hyper]"""
import json
import os
import tempfile
import sys
import time

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import gen  # noqa: E402
import layer  # noqa: E402

TABLES = ("robots", "tall", "mm", "claims", "cap", "payments", "ledger", "snap")


def zoom_truth(con):
    """the zoom steps of zoom.csv, answered by DuckDB from raw rows (no rolls)"""
    import csv
    out = {}
    for r in csv.DictReader(open(os.path.join(HERE, "zoom.csv"), encoding="utf-8")):
        if r["truth_sql"]:
            out[r["step"]] = [list(map(lambda v: v if isinstance(v, (int, float, str)) or v is None else str(v), row))
                              for row in con.execute(r["truth_sql"]).fetchall()]
    return out


def main(out, scales, hyper=True):
    for s in scales:
        db = os.path.join(os.environ.get("H2H_DB_DIR", tempfile.gettempdir()), "scale-%d.duckdb" % s)   # builds it if missing
        if not os.path.exists(db):
            con = duckdb.connect(db)
            gen.build(con, s)
            con.close()
        con = duckdb.connect(db)
        if not con.execute("SELECT count(*) FROM duckdb_tables() WHERE table_name = 'snap'").fetchone()[0]:
            con.execute(layer.SNAP)   # never replace a snap that a fold was built from
        d = os.path.join(out, str(s))
        os.makedirs(os.path.join(d, "parquet"), exist_ok=True)
        t = time.time()
        for tb in TABLES:
            con.execute("COPY %s TO '%s' (FORMAT parquet, COMPRESSION zstd)" % (tb, os.path.join(d, "parquet", tb + ".parquet")))
        L = layer.Layer()
        truth = {"scale": s, "rows": {tb: con.execute("SELECT count(*) FROM " + tb).fetchone()[0] for tb in TABLES},
                 "questions": {}, "zoom": zoom_truth(con),
                 "built_with": {"duckdb": duckdb.__version__, "threads": con.execute("SELECT current_setting('threads')").fetchone()[0],
                                "claims_paid": str(con.execute("SELECT sum(paid) FROM claims").fetchone()[0])}}
        for q in L.questions:
            truth["questions"][q] = [[float(v) if type(v).__name__ == "Decimal" else (str(v) if hasattr(v, "isoformat") else v) for v in row]
                                     for row in con.execute(L.sql(q, "asof")).fetchall()]
        json.dump(truth, open(os.path.join(d, "truth.json"), "w"))
        con.close()
        print(s, "parquet", round(time.time() - t, 1), "s", truth["rows"])
        if hyper:
            write_hyper(d)


def write_hyper(d):
    from tableauhyperapi import Connection, CreateMode, HyperProcess, Telemetry
    path = os.path.join(d, "derpy-h2h.hyper")
    t = time.time()
    with HyperProcess(telemetry=Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp:
        with Connection(hp.endpoint, path, CreateMode.CREATE_AND_REPLACE) as c:
            for tb in TABLES:
                src = os.path.join(d, "parquet", tb + ".parquet").replace("'", "''")
                c.execute_command('CREATE TABLE "%s" AS (SELECT * FROM external(\'%s\'))' % (tb, src))
            n = {tb: c.execute_scalar_query('SELECT count(*) FROM "%s"' % tb) for tb in TABLES}
    print("hyper", round(time.time() - t, 1), "s", round(os.path.getsize(path) / 2 ** 20), "MB", n)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0], [int(x) for x in args[1:]], hyper="--no-hyper" not in sys.argv)
