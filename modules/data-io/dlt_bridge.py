# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""dlt_bridge (DRAFT): DERPYBase on both ends of a dlt pipeline. dlt (dlthub, Apache-2.0) is imported only here,
only when asked, and never bundled: `pip install dlt` plus the extra for the destination (dlt[postgres], dlt[snowflake]).

In:   landing(DIR) is a dlt destination. Point any dlt source at it (dlt's verified sources, its REST API source, its
      sql_database source, your own @dlt.resource) and it writes what arrives as Singer messages in DIR, one
      <table>.singer.jsonl per table (splitting to <table>__v2.singer.jsonl, ... whenever a table's columns, types,
      descriptions, or primary key change, so every Singer file and stream keeps one immutable SCHEMA), keys and types
      from dlt's schema. Then `bring_in.py plan DIR ...` as usual: dlt does the extracting, paging, retries and
      flattening; the gate does the deciding.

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
            if line.startswith('{"type": "SCHEMA"') or line.startswith('{"type":"SCHEMA"'):
                last = json.loads(line)
    return tuple(sorted((last or {}).get("schema", {}).get("properties", {})))


_OCCUPIED = object()


def _flat_schema_props(props, prefix=""):
    out = {}
    for n, p in props.items():
        name = prefix + n
        t = p.get("type") if isinstance(p, dict) else None
        ts = t if isinstance(t, list) else [t]
        if isinstance(p, dict) and isinstance(p.get("properties"), dict) and "object" in ts:
            out.update(_flat_schema_props(p["properties"], name + "__"))
        else:
            out[name] = p
    return out


def _schema_signature(msg):
    """Canonical signature matching readers.read_singer's per-stream SCHEMA declaration check."""
    props = _flat_schema_props((msg.get("schema") or {}).get("properties") or {})
    fields = tuple(sorted(
        (c, ioc.json_schema_type(p), p.get("description") or None, bool(p.get("x-derpybase-entity-id")))
        for c, p in props.items()
    ))
    raw_kp = msg.get("key_properties")
    if raw_kp is None:
        keys = ()
    elif isinstance(raw_kp, list) and all(isinstance(k, str) and k for k in raw_kp):
        keys = tuple(raw_kp)
    else:
        raise TypeError("invalid key_properties: %r" % (raw_kp,))
    return fields, keys


def _file_schema(path, expected_stream):
    """Canonical schema signature of a single-stream Singer file for `expected_stream`,
    None if empty, or _OCCUPIED if it belongs to another stream or has malformed/conflicting lines."""
    sig = None
    saw_line = False
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            saw_line = True
            try:
                msg = json.loads(line)
            except ValueError:
                return _OCCUPIED
            if not isinstance(msg, dict):
                return _OCCUPIED
            t = msg.get("type")
            if t == "SCHEMA":
                if msg.get("stream") != expected_stream:
                    return _OCCUPIED
                try:
                    cur = _schema_signature(msg)
                except (AttributeError, TypeError):
                    return _OCCUPIED
                if sig is not None and sig != cur:
                    return _OCCUPIED
                sig = cur
            elif t == "RECORD":
                if sig is None or msg.get("stream") != expected_stream:
                    return _OCCUPIED
            elif t in ("STATE", "ACTIVATE_VERSION"):
                continue
            else:
                return _OCCUPIED
    if not saw_line:
        return None
    return sig if sig is not None else _OCCUPIED


def _version_num(name, stem):
    """Return integer N >= 2 when `stem` is `<name>__v<N>`, else None."""
    prefix = name + "__v"
    if not stem.startswith(prefix):
        return None
    suffix = stem[len(prefix):]
    if not suffix or not suffix.isascii() or not suffix.isdigit() or suffix.startswith("0"):
        return None
    n = int(suffix)
    return n if n >= 2 else None


def _pick_stream(name, sig, written, directory):
    """Pick (stream_name, need_schema) for table `name` and signature `sig`.
    Reuses `<name>` or an existing `<name>__v<N>` whose schema matches `sig`; otherwise allocates
    the next free `<name>__v<N>` so every Singer file and stream keeps one immutable SCHEMA."""
    if name not in written:
        p = os.path.join(directory, name + ".singer.jsonl")
        if os.path.exists(p):
            written[name] = _file_schema(p, name)
    cur = written.get(name)
    if cur is None:
        return name, True
    if cur == sig:
        return name, False
    versions = sorted((n, st) for st in written for n in (_version_num(name, st),) if n is not None)
    for _n, st in versions:
        if written.get(st) == sig:
            return st, False
    n = 2
    while True:
        cand = "%s__v%d" % (name, n)
        if cand not in written:
            p = os.path.join(directory, cand + ".singer.jsonl")
            if os.path.exists(p):
                existing = _file_schema(p, cand)
                written[cand] = existing
                if existing is None:
                    return cand, True
                if existing == sig:
                    return cand, False
                n += 1
                continue
            return cand, True
        if written[cand] is None:
            return cand, True
        n += 1


def landing(directory):
    import dlt
    os.makedirs(directory, exist_ok=True)
    # Each .singer.jsonl file holds one stream with one immutable SCHEMA; schema changes split to <table>__v2.singer.jsonl, ...
    written = {n[: -len(".singer.jsonl")]: _file_schema(os.path.join(directory, n), n[: -len(".singer.jsonl")])
               for n in sorted(os.listdir(directory)) if n.endswith(".singer.jsonl")}

    def derpybase_landing(items, table):
        name = table["name"]
        cols = {c: spec for c, spec in table.get("columns", {}).items() if not c.startswith("_dlt_")}
        props = {c: dict(DLT_TO_JSON.get(spec.get("data_type"), DLT_TO_JSON["text"]),
                         **({"description": spec["description"]} if spec.get("description") else {}))
                 for c, spec in cols.items()}
        key = [c for c, spec in cols.items() if spec.get("primary_key")]
        schema_msg = {"type": "SCHEMA", "stream": name, "schema": {"type": "object", "properties": props},
                      "key_properties": key}
        sig = _schema_signature(schema_msg)
        stream_name, need_schema = _pick_stream(name, sig, written, directory)
        path = os.path.join(directory, stream_name + ".singer.jsonl")
        lines = []
        if need_schema:
            schema_msg["stream"] = stream_name
            lines.append(dumps_exact(schema_msg) + "\n")
        for it in items:
            lines.append(dumps_exact({"type": "RECORD", "stream": stream_name,
                                      "record": {c: v for c, v in it.items() if not c.startswith("_dlt_")}}) + "\n")
        with open(path, "a", encoding="utf-8") as f:
            f.writelines(lines)
        if need_schema:
            written[stream_name] = sig
    return dlt.destination(derpybase_landing, name="derpybase_landing", batch_size=500,
                           skip_dlt_columns_and_tables=True, naming_convention="direct")()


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
