# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Writes DATA/<scale>/<table>.csv and DATA/q.json (the compiled questions, three ways) for wasm_bench.js."""
import json
import os
import subprocess
import sys

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layer  # noqa: E402


def main(data, scales):
    L = layer.Layer()
    qs = []
    for q in L.questions:
        for how in ("asof", "snapshot", "folded", "rolled", "best"):
            try:
                qs.append({"question": q, "how": how, "sql": L.sql(q, how)})
            except layer.Refused as e:
                qs.append({"question": q, "how": how, "note": "refused: %s" % e})
    os.makedirs(data, exist_ok=True)
    import gen
    json.dump({"gen": gen.statements(), "snap": layer.SNAP, "fold": layer.FOLD, "roll": L.roll_sql(), "questions": qs}, open(os.path.join(data, "q.json"), "w"), indent=1)
    for s in scales:
        db = "/tmp/scale-%d.duckdb" % s
        if not os.path.exists(db):
            subprocess.run([sys.executable, os.path.join(HERE, "gen.py"), "--scale", str(s), "--db", db], check=True)
        con = duckdb.connect(db, read_only=True)
        os.makedirs(os.path.join(data, str(s)), exist_ok=True)
        for tb in ("tall", "mm", "claims", "cap", "payments", "ledger"):
            # CSV, not Parquet: DuckDB-WASM fetches its Parquet reader from extensions.duckdb.org at run time.
            con.execute("COPY %s TO '%s' (FORMAT csv, HEADER)" % (tb, os.path.join(data, str(s), tb + ".csv")))
        con.close()


def rolls(data, scale):
    """only the rolls of a scale, as CSV, for a tab that never sees a robot-grain row (?source=rolls)"""
    con = duckdb.connect("/tmp/scale-%d.duckdb" % scale)
    for st in layer.Layer().roll_sql():
        con.execute(st)
    out = os.path.join(data, "rolls-%d" % scale)
    os.makedirs(out, exist_ok=True)
    names = [r[0] for r in con.execute("SELECT table_name FROM duckdb_tables() WHERE table_name LIKE 'roll %' ORDER BY 1").fetchall()]
    for nm in names:
        con.execute("COPY \"%s\" TO '%s' (FORMAT csv, HEADER)" % (nm, os.path.join(out, nm.replace(" ", "_") + ".csv")))
    json.dump(names, open(os.path.join(out, "names.json"), "w"))
    con.close()


if __name__ == "__main__":
    if sys.argv[2:3] == ["--rolls"]:
        rolls(sys.argv[1], int(sys.argv[3]))
        sys.exit()
    main(sys.argv[1], [int(x) for x in sys.argv[2:]])
