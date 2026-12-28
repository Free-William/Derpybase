# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""dlt_bridge (DRAFT): DERPYBase on both ends of a dlt pipeline. dlt (dlthub, Apache-2.0) is imported only here,
only when asked, and never bundled: `pip install dlt` plus the extra for the destination (dlt[postgres], dlt[snowflake]).

In:   landing(DIR) is a dlt destination. Point an append-only dlt source at it (dlt's verified sources, its REST API source, its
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
import json
import os
import tempfile
import re
import urllib.parse

import io_core as ioc
from io_core import IORefused, dumps_exact

# dlt sends anonymous usage telemetry by default; a team's data tool shouldn't phone home unless the team says so
os.environ.setdefault("RUNTIME__DLTHUB_TELEMETRY", "false")

DLT_TO_JSON = {"bigint": {"type": ["integer", "null"]}, "double": {"type": ["number", "null"]},
               "decimal": {"type": ["number", "null"]}, "bool": {"type": ["boolean", "null"]},
               "date": {"type": ["string", "null"], "format": "date"},
               "timestamp": {"type": ["string", "null"], "format": "date-time"}, "text": {"type": ["string", "null"]}}
RESERVED = {"public", "main", "information_schema", "pg_catalog", "sys", "dbo"}
COMMENTS = ("postgres", "duckdb", "snowflake", "redshift")   # all take COMMENT ON COLUMN; others keep dlt's hints only
ITYPE_TO_DLT = ioc.type_map("interchange.to.dlt")


def _last_schema(path):
    last = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                message = json.loads(line)
                if message.get("type") == "SCHEMA":
                    last = message
    return last


def _require_append(table):
    mode = table.get("write_disposition", "append")
    for hint in ("hard_delete", "dedup_sort"):
        if any(spec.get(hint) for spec in table.get("columns", {}).values()):
            raise IORefused("dlt landing is append-only. Table %r requests %s with %s" %
                            (table["name"], mode, hint))
    if mode != "append":
        raise IORefused("dlt landing is append-only. Table %r requests %r" % (table["name"], mode))


def _landing_sink(directory):
    os.makedirs(directory, exist_ok=True)
    # Compare the complete emitted declaration. Dict order is immaterial, composite key order matters.
    written = {n[: -len(".singer.jsonl")]: _last_schema(os.path.join(directory, n))
               for n in os.listdir(directory) if n.endswith(".singer.jsonl")}

    def derpybase_landing(items, table):
        _require_append(table)
        name = table["name"]
        path = os.path.join(directory, name + ".singer.jsonl")
        cols = {c: spec for c, spec in table.get("columns", {}).items() if not c.startswith("_dlt_")}
        props = {c: dict(DLT_TO_JSON.get(spec.get("data_type"), DLT_TO_JSON["text"]),
                         **({"description": spec["description"]} if spec.get("description") else {}))
                 for c, spec in cols.items()}
        key = [c for c, spec in cols.items() if spec.get("primary_key")]
        declaration = {"type": "SCHEMA", "stream": name, "schema": {"type": "object", "properties": props},
                       "key_properties": key}
        with open(path, "a", encoding="utf-8") as f:
            if written.get(name) != declaration:
                f.write(dumps_exact(declaration) + "\n")
                written[name] = declaration
            for it in items:
                f.write(dumps_exact({"type": "RECORD", "stream": name,
                                     "record": {c: v for c, v in it.items() if not c.startswith("_dlt_")}}) + "\n")
    return derpybase_landing


def landing(directory):
    import dlt
    destination = dlt.destination(_landing_sink(directory), name="derpybase_landing", batch_size=500,
                                  skip_dlt_columns_and_tables=True, naming_convention="direct")()

    # Empty replacements have no batch callback. Check the load before any job writes.
    class AppendClient(destination.client_class):
        def verify_schema(self, *args, **kwargs):
            tables = super().verify_schema(*args, **kwargs)
            for table in tables:
                if not table["name"].startswith("_dlt_"):
                    _require_append(table)
            return tables

    class AppendDestination(type(destination)):
        @property
        def destination_type(self):
            # Preserve the generated destination identity across pipeline restarts.
            return destination.destination_type

        @property
        def client_class(self):
            return AppendClient

    return AppendDestination()


# each dlt destination send() may run, and the registry row whose licence must allow importing it
DESTINATION_ROW = {"postgres": "dlt-postgres", "duckdb": "dlt-duckdb", "motherduck": "dlt-duckdb",
                   "snowflake": "dlt-snowflake", "filesystem": "dlt-filesystem",
                   **{d: "dlt-bigquery-databricks-redshift" for d in
                      ("bigquery", "databricks", "redshift", "mssql", "synapse", "clickhouse", "athena")}}


def destination_allowed(dest):
    """Refuses a destination with no registry row, or one whose licence doesn't allow `import`."""
    row_id = DESTINATION_ROW.get(dest)
    rows = {r["id"]: r for r in ioc.read_registry()}
    if not row_id or row_id not in rows:
        raise IORefused("dlt destination %r has no row in connectors.csv; add one (with its licence) first" % dest)
    if not ioc.license_ok(rows[row_id]["license"], "import"):
        raise IORefused("dlt destination %r: its licence (%s) doesn't allow importing it" % (dest, rows[row_id]["license"]))
    return row_id


def _shape(vals):
    import send_out
    return send_out.decimal_shape(vals)


def _checks(t, rows):
    import send_out
    return send_out.checks_from_rows(t, rows)


def send(tables, where, pipelines_dir=None):
    """(files written, {table: check numbers read back}) after a dlt run of `tables` into destination `where`."""
    import dlt
    u = urllib.parse.urlsplit(where)
    dest = u.path or u.netloc
    destination_allowed(dest)
    q = dict(urllib.parse.parse_qsl(u.query))
    dataset = q.get("dataset", "derpy_out")
    kwargs = {}
    if dest == "duckdb" and q.get("file"):
        kwargs["destination"] = dlt.destinations.duckdb(q["file"])
    else:
        kwargs["destination"] = dest
    if not re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", dataset) or dataset in RESERVED:
        raise IORefused("dataset %r: name a dataset send_out may own (letters, digits, _), never %s" % (dataset, ", ".join(sorted(RESERVED))))
    pipelines_dir = pipelines_dir or tempfile.mkdtemp(prefix="derpy_dlt_")
    p = dlt.pipeline(pipeline_name="derpybase_send_out", dataset_name=dataset, pipelines_dir=pipelines_dir, **kwargs)
    sql = dest in COMMENTS                     # destinations whose schema we can inspect and comment through dlt's client
    if sql:
        # the same rule as postgresql://: a dataset that already holds tables dlt didn't load is someone else's
        with p.sql_client() as client:
            rows = client.execute_sql("SELECT table_name FROM information_schema.tables WHERE lower(table_schema) = '%s'" % dataset) or []
            have = {r[0].lower() for r in rows}
            ours = False
            if "_dlt_pipeline_state" in have:
                n = client.execute_sql("SELECT count(*) FROM %s WHERE pipeline_name = 'derpybase_send_out'"
                                       % client.make_qualified_table_name("_dlt_pipeline_state"))
                ours = bool(n and n[0][0])
        # a dataset that already exists is ours only if send_out's own pipeline loaded it; dlt's "replace" then
        # touches only the tables it names, so anything else in it is left alone
        if have and not ours:
            raise IORefused("dataset %s already exists and send_out's pipeline didn't create it (%s); pick a new dataset"
                            % (dataset, ", ".join(sorted(have)[:5])))
    resources = []
    for t in tables:
        def _desc(col):
            m = t.meanings.get(col) or ""
            return (m + " " + ioc.ENTITY_ID_MARK).strip() if getattr(t, "entity_id", None) == col else m

        hints = {c: {"data_type": ITYPE_TO_DLT[it], "nullable": c not in t.key,
                     **(dict(zip(("precision", "scale"), _shape([r.get(c) for r in t.rows]))) if it == "decimal" else {}),
                     **({"description": _desc(c)} if _desc(c) else {}),
                     **({"primary_key": True} if c in t.key else {})} for c, it in t.columns}
        rows = [{c: r.get(c) for c in t.names} for r in t.rows]
        resources.append(dlt.resource(rows, name=t.name, write_disposition="replace", columns=hints,
                                      primary_key=t.key or None))
    p.run(resources)
    got = {}
    with p.sql_client() as client:
        if sql:
            # dlt keeps descriptions in its own schema only; write them where the database (and T1) can read them
            for t in tables:
                rel = client.make_qualified_table_name(t.name)
                for c, _it in t.columns:
                    m = ((t.meanings.get(c) or "") + (" " + ioc.ENTITY_ID_MARK if getattr(t, "entity_id", None) == c else "")).strip()
                    if m:
                        client.execute_sql("COMMENT ON COLUMN %s.%s IS '%s'" % (rel, client.escape_column_name(c), m.replace("'", "''")))
        for t in tables:
            # fetch the values and compare them the same way as every other target (see send_out.checks)
            rows = client.execute_sql("SELECT %s FROM %s" % (", ".join(client.escape_column_name(c) for c in t.names),
                                                             client.make_qualified_table_name(t.name))) or []
            got[t.name] = _checks(t, [dict(zip(t.names, r)) for r in rows])
    return [], got
