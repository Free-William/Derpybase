# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""dlt_bridge (DRAFT): DERPYBase on both ends of a dlt pipeline. dlt (dlthub, Apache-2.0) is imported only here,
only when asked, and never bundled: `pip install dlt` plus the extra for the destination (dlt[postgres], dlt[snowflake]).

In:   landing(DIR) is a dlt destination. Point any dlt source at it (dlt's verified sources, its REST API source, its
      sql_database source, your own @dlt.resource) and it writes what arrives as Singer messages in DIR, one
      <table>.singer.jsonl per table, keys and types from dlt's schema. Then `bring_in.py plan DIR ...` as usual:
      dlt does the extracting, paging, retries and flattening; the gate does the deciding.

          pipeline = dlt.pipeline("pharmacy", destination=dlt_bridge.landing("landing/"))
          pipeline.run(my_source())
          # python bring_in.py plan landing/ out/

Out:  send(tables, "DESTINATION[?dataset=D]") runs a dlt pipeline from the store's tables to any dlt destination:
      snowflake, bigquery, databricks, redshift, postgres, mssql, synapse, clickhouse, duckdb, motherduck, athena,
      filesystem (S3, GCS, Azure, local; parquet, delta or iceberg). Credentials stay where dlt keeps them
      (.dlt/secrets.toml or DESTINATION__<NAME>__CREDENTIALS): this module never reads or writes one. Meanings travel as
      column descriptions; keys as primary keys. Check numbers are read back through the pipeline's own SQL client.
"""
import decimal
import os
import tempfile
import urllib.parse

from io_core import dumps_exact

# dlt sends anonymous usage telemetry by default; a team's data tool shouldn't phone home unless the team says so
os.environ.setdefault("RUNTIME__DLTHUB_TELEMETRY", "false")

DLT_TO_JSON = {"bigint": {"type": ["integer", "null"]}, "double": {"type": ["number", "null"]},
               "decimal": {"type": ["number", "null"]}, "bool": {"type": ["boolean", "null"]},
               "date": {"type": ["string", "null"], "format": "date"},
               "timestamp": {"type": ["string", "null"], "format": "date-time"}, "text": {"type": ["string", "null"]}}
ITYPE_TO_DLT = {"int64": "bigint", "decimal": "decimal", "date": "date", "string": "text"}


def landing(directory):
    import dlt
    os.makedirs(directory, exist_ok=True)
    written = set(n[: -len(".singer.jsonl")] for n in os.listdir(directory) if n.endswith(".singer.jsonl"))

    def derpybase_landing(items, table):
        name = table["name"]
        path = os.path.join(directory, name + ".singer.jsonl")
        cols = {c: spec for c, spec in table.get("columns", {}).items() if not c.startswith("_dlt_")}
        with open(path, "a") as f:
            if name not in written:
                props = {c: dict(DLT_TO_JSON.get(spec.get("data_type"), DLT_TO_JSON["text"]),
                                 **({"description": spec["description"]} if spec.get("description") else {}))
                         for c, spec in cols.items()}
                key = [c for c, spec in cols.items() if spec.get("primary_key")]
                f.write(dumps_exact({"type": "SCHEMA", "stream": name, "schema": {"type": "object", "properties": props},
                                     "key_properties": key}) + "\n")
                written.add(name)
            for it in items:
                f.write(dumps_exact({"type": "RECORD", "stream": name,
                                     "record": {c: it.get(c) for c in cols}}) + "\n")
    return dlt.destination(derpybase_landing, name="derpybase_landing", batch_size=500,
                           skip_dlt_columns_and_tables=True, naming_convention="direct")()


def send(tables, where, pipelines_dir=None):
    """(files written, {table: check numbers read back}) after a dlt run of `tables` into destination `where`."""
    import dlt
    u = urllib.parse.urlsplit(where)
    dest = u.path or u.netloc
    q = dict(urllib.parse.parse_qsl(u.query))
    dataset = q.get("dataset", "derpy_out")
    kwargs = {}
    if dest == "duckdb" and q.get("file"):
        kwargs["destination"] = dlt.destinations.duckdb(q["file"])
    else:
        kwargs["destination"] = dest
    pipelines_dir = pipelines_dir or tempfile.mkdtemp(prefix="derpy_dlt_")
    p = dlt.pipeline(pipeline_name="derpybase_send_out", dataset_name=dataset, pipelines_dir=pipelines_dir, **kwargs)
    resources = []
    for t in tables:
        hints = {c: {"data_type": ITYPE_TO_DLT[it], "nullable": c not in t.key,
                     **({"description": t.meanings[c]} if t.meanings.get(c) else {}),
                     **({"primary_key": True} if c in t.key else {})} for c, it in t.columns}
        rows = [{c: r.get(c) for c in t.names} for r in t.rows]
        resources.append(dlt.resource(rows, name=t.name, write_disposition="replace", columns=hints,
                                      primary_key=t.key or None))
    p.run(resources)
    got = {}
    with p.sql_client() as client:
        for t in tables:
            q_sum = ["count(*)"] + ["count(%s)" % client.escape_column_name(c) for c in t.names]
            nums = [c for c, it in t.columns if it in ("int64", "decimal")]
            q_sum += ["sum(%s)" % client.escape_column_name(c) for c in nums]
            row = client.execute_sql("SELECT %s FROM %s" % (", ".join(q_sum), client.make_qualified_table_name(t.name)))[0]
            got[t.name] = {"rows": int(row[0]), "non_blank": {c: int(v) for c, v in zip(t.names, row[1:1 + len(t.names)])},
                           "sums": {c: str(decimal.Decimal(str(v if v is not None else 0)).normalize())
                                    for c, v in zip(nums, row[1 + len(t.names):])}}
    return [], got
