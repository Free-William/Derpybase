# Fork (2026-12-16): does the layout's load order alone, with no index, speed up a columnar engine? Run: python forks/duckdb_load_order.py CLAIMS.csv.gz 400000 (needs duckdb, pandas).
import os, sys, time
UP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, UP)
import duckdb, pandas as pd, bench, layout
cols = layout.read_columns(os.path.join(UP, "examples", "cedar-claims.csv"))
rows = bench.tall(sys.argv[1], int(sys.argv[2]), cols)
df = pd.DataFrame([(r[0], r[1], r[2]) for r in rows], columns=["entity", "attr", "value"])
rank = {a: i for i, a in enumerate(layout.load_order(cols))}
con = duckdb.connect(":memory:")
con.execute("SET threads=1")
con.register("df", df)
con.execute("CREATE OR REPLACE TABLE plain AS SELECT * FROM df")
con.execute("CREATE OR REPLACE TEMP TABLE rk AS SELECT * FROM (VALUES %s) t(attr, g)" % ",".join("('%s',%d)" % kv for kv in rank.items()))
con.execute("CREATE OR REPLACE TABLE ordered AS SELECT df.* FROM df JOIN rk USING (attr) ORDER BY rk.g, df.value")
con.execute("CHECKPOINT")
qs = {"E11 category": "SELECT COUNT(DISTINCT entity) FROM {t} WHERE attr IN ('dx1','dx2') AND left(value,3)='E11'",
      "allowed > 10000": "SELECT COUNT(*) FROM {t} WHERE attr='allowed' AND TRY_CAST(value AS DOUBLE) > 10000",
      "from_date week": "SELECT COUNT(*) FROM {t} WHERE attr='from_date' AND value BETWEEN '2024-03-01' AND '2024-03-07'",
      "one member": "SELECT COUNT(*) FROM {t} WHERE attr='member_id' AND value='M0000123'"}
for n, q in qs.items():
    out = []
    for t in ("plain", "ordered"):
        best = 9
        for _ in range(5):
            t0 = time.perf_counter(); a = con.execute(q.format(t=t)).fetchone()[0]; best = min(best, time.perf_counter() - t0)
        out.append((t, a, round(best * 1000, 2)))
    assert out[0][1] == out[1][1]
    print(n, out)
