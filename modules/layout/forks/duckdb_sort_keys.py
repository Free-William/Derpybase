# Fork (2026-12-18): which sort key on load? Five orders of the same 5.6M tall rows in DuckDB, answers witnessed equal.
# Run: python forks/duckdb_sort_keys.py CLAIMS.csv.gz 400000 (needs duckdb, pandas; writes a scratch file in the temp folder)
import os, sys, tempfile, time
UP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, UP)
import duckdb, pandas as pd, bench, layout
cols = layout.read_columns(os.path.join(UP, "examples", "cedar-claims.csv"))
rows = bench.tall(sys.argv[1], int(sys.argv[2]), cols)
df = pd.DataFrame([(r[0], r[1], r[2]) for r in rows], columns=["entity", "attr", "value"])
del rows
rank = {a: i for i, a in enumerate(layout.load_order(cols))}
df["g"] = df["attr"].map(rank)
keys = {"as loaded (claim by claim)": None, "attribute only": "attr", "metadata group, attribute": "g, attr",
        "group, attribute, value": "g, attr, value", "group, attribute, entity": "g, attr, entity"}
qs = {"E11 category": "SELECT COUNT(DISTINCT entity) FROM t WHERE attr IN ('dx1','dx2') AND left(value,3)='E11'",
      "allowed > 10000": "SELECT COUNT(*) FROM t WHERE attr='allowed' AND TRY_CAST(value AS DOUBLE) > 10000",
      "date week": "SELECT COUNT(*) FROM t WHERE attr='from_date' AND value BETWEEN '2024-03-01' AND '2024-03-07'",
      "one member": "SELECT COUNT(*) FROM t WHERE attr='member_id' AND value='M0000123'",
      "paid by month": "SELECT m.value, ROUND(SUM(TRY_CAST(p.value AS DECIMAL(18,2))), 2) FROM t m JOIN t p ON p.entity=m.entity AND p.attr='paid' WHERE m.attr='service_month' GROUP BY 1"}
print("key," + ",".join(qs) + ",file_mb")
ans0 = None
for name, k in keys.items():
    path = os.path.join(tempfile.gettempdir(), "layout-sort.duckdb")
    for f in (path, path + ".wal"):
        if os.path.exists(f): os.remove(f)
    con = duckdb.connect(path); con.execute("SET threads=1"); con.register("df", df)
    con.execute("CREATE TABLE t AS SELECT entity, attr, value FROM df" + (" ORDER BY " + k if k else ""))
    con.execute("CHECKPOINT"); con.close()
    mb = os.path.getsize(path) / 1e6
    con = duckdb.connect(path); con.execute("SET threads=1")
    out, ans = [], []
    for q in qs.values():
        best = 9
        for _ in range(5):
            t0 = time.perf_counter(); a = con.execute(q).fetchall(); best = min(best, time.perf_counter() - t0)
        ans.append(sorted(a)); out.append("%.2f" % (best * 1000))
    if ans0 is None: ans0 = ans
    assert ans == ans0, name
    con.close()
    print('"%s",%s,%.1f' % (name, ",".join(out), mb), flush=True)
