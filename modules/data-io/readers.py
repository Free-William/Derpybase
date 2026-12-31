# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""readers (DRAFT): every source becomes streams (io_core.Stream). Each reader names its row in connectors.csv.

  path.csv | path.tsv              csv-stdlib        Python's csv module; types inferred, never guessed generously
  path.jsonl | path.ndjson         jsonl-stdlib      one JSON object per line
  path.parquet | .arrow | .feather arrow-pyarrow     Apache Arrow's reader (pyarrow); duckdb-files if pyarrow is absent
  path.xlsx                        xlsx-openpyxl     every sheet is a stream; the first row is the header
  sqlite:///path.db                sqlite-stdlib     read-only (dbconnect: the same two locks T1 uses)
  duckdb:///path.duckdb            duckdb-files      read-only (dbconnect)
  postgresql://host/db?schema=s    postgres-psql     read-only (dbconnect)
  singer:path | singer:-           singer-protocol   any Singer tap's output (SCHEMA, RECORD, STATE messages); dlt
                                                     pipelines land here too, through dlt_bridge.landing()
  airbyte:path[?catalog=c.json]    airbyte-protocol  any Airbyte source's `read` output (RECORD messages), with the
                                                     `discover` catalog for types and keys when given
  a directory                      (per file)        every file above in it, one stream per file

What a source declares (a primary key, a column comment, a Singer key_properties or description, DERPYBase's own
meanings in a Parquet file's metadata or a CSVW sidecar) comes back as `declared`, so the plan can approve it under
policy P-SOURCE-DECLARED instead of asking a person to retype what the owners already wrote.
"""
import contextlib
import csv
import decimal
import json
import os
import sys
import urllib.parse

import io_core as ioc  # noqa: E402
from io_core import IORefused, Stream, json_schema_type, typed_columns, kernel_value, typed_value  # noqa: F401

FILE_KINDS = {".csv": "csv", ".tsv": "csv", ".jsonl": "jsonl", ".ndjson": "jsonl", ".parquet": "arrow",
              ".arrow": "arrow", ".feather": "arrow", ".ipc": "arrow", ".xlsx": "xlsx"}


def stem(path):
    b = os.path.basename(path)
    for suf in (".singer.jsonl", ".airbyte.jsonl"):
        if b.endswith(suf):
            return b[: -len(suf)]
    return os.path.splitext(b)[0]


def open_source(spec):
    """(connector ids used, [Stream]) for a source spec."""
    if spec.startswith("singer:"):
        return ["singer-protocol"], read_singer(spec[len("singer:"):])
    if spec.startswith("airbyte:"):
        return ["airbyte-protocol"], read_airbyte(spec[len("airbyte:"):])
    if spec.startswith(("sqlite:///", "postgres://", "postgresql://", "duckdb:///")):
        return read_database(spec)
    if os.path.isdir(spec):
        used, out = [], []
        for name in sorted(os.listdir(spec)):
            p = os.path.join(spec, name)
            if name.endswith(".singer.jsonl"):
                u, s = ["singer-protocol"], read_singer(p)
            elif name.endswith(".airbyte.jsonl"):
                u, s = ["airbyte-protocol"], read_airbyte(p)
            elif os.path.splitext(name)[1].lower() in FILE_KINDS:
                u, s = open_source(p)
            else:
                continue
            used += [x for x in u if x not in used]
            out += s
        if not out:
            raise IORefused("%s holds no file a reader knows" % spec)
        if len({stream.name for stream in out}) != len(out):
            raise IORefused("duplicate stream name in %s" % spec)
        return used, out
    ext = os.path.splitext(spec)[1].lower()
    kind = FILE_KINDS.get(ext)
    if not kind:
        import dbconnect as dbc
        raise IORefused("no reader for %r: give a .csv, .jsonl, .parquet, .arrow, .xlsx, a database URL, singer: or airbyte:" % dbc.safe_url(spec))
    if not os.path.exists(spec):
        raise IORefused("%s doesn't exist" % spec)
    if kind == "csv":
        return ["csv-stdlib"], [read_csv(spec)]
    if kind == "jsonl":
        stream = read_jsonl(spec)
        if not stream.columns:
            raise IORefused("%s has no columns and no CSVW schema" % spec)
        return ["jsonl-stdlib"], [stream]
    if kind == "xlsx":
        return ["xlsx-openpyxl"], read_xlsx(spec)
    return read_arrow(spec)


def typed_rows(stream, types=None, keep_empty_text=False):
    """Convert a Stream (or row dicts with a column->type map) from kernel text to exact Python values.

    Returns (rows, holds). Invalid cells keep their raw value in `rows` and record a hold dict
    {"row", "column", "type", "value", "reason"} (plus "stream" when given a Stream) instead of
    guessing or converting through floats. Set keep_empty_text=True to keep '' distinct from None
    in text columns.
    """
    if isinstance(stream, Stream):
        col_types = {c["name"]: c["type"] for c in stream.columns}
        if types:
            col_types.update(types)
        src_rows, stream_name = stream.rows, stream.name
    else:
        col_types, src_rows, stream_name = dict(types or {}), stream, None
    out, holds = [], []
    for idx, r in enumerate(src_rows):
        rec = {}
        for col, raw in r.items():
            it = col_types.get(col, "string")
            val, reason = typed_value(raw, it, keep_empty_text=keep_empty_text)
            rec[col] = val
            if reason is not None:
                h = {"row": idx, "column": col, "type": it, "value": raw, "reason": reason}
                if stream_name is not None:
                    h["stream"] = stream_name
                holds.append(h)
        out.append(rec)
    return out, holds


def typed_stream(stream, types=None, keep_empty_text=False):
    """Convert a Stream's rows to exact Python values; returns (Stream, holds)."""
    rows, holds = typed_rows(stream, types=types, keep_empty_text=keep_empty_text)
    cols = [dict(c, type=(types or {}).get(c["name"], c["type"])) for c in stream.columns]
    return Stream(stream.name, cols, rows, key=stream.key, source=stream.source, comment=stream.comment,
                  entity_id=stream.entity_id), holds


def open_typed(spec, types=None, keep_empty_text=False):
    """open_source(spec) with exact typed values per stream; returns (connector ids, [Stream], holds)."""
    used, streams = open_source(spec)
    out, holds = [], []
    for s in streams:
        ts, hs = typed_stream(s, types=types, keep_empty_text=keep_empty_text)
        out.append(ts)
        holds.extend(hs)
    return used, out, holds


# ------------------------------------------------------------------------------------------------ files

class _JsonNum:
    """Preserves a raw JSON numeric token spelling (e.g. '1.0', '1e0', or an oversized integer)
    through JSON parsing so declared-type validation sees the original source spelling."""
    __slots__ = ("raw", "is_float")

    def __init__(self, raw, is_float=True):
        self.raw = raw
        self.is_float = is_float

    def __str__(self):
        return self.raw


def _parse_json_int(s):
    digits = s[1:] if s.startswith("-") else s
    limit = ioc._int_str_limit()
    if limit and len(digits) > limit:
        return _JsonNum(s, is_float=False)
    return int(s)


def _parse_json_float(s):
    return _JsonNum(s, is_float=True)


def _no_dup_pairs(where):
    def hook(pairs):
        obj = {}
        for kk, v in pairs:
            if kk in obj:
                raise IORefused("%s repeats field %r" % (where, kk))
            obj[kk] = v
        return obj
    return hook


def _json_loads(line, where):
    return json.loads(line, parse_float=_parse_json_float, parse_int=_parse_json_int,
                      object_pairs_hook=_no_dup_pairs(where))


def _extract_entity_id_mark(cols, key, where):
    """Find an explicit [derpybase entity_id] column marker (written by send_out for SQLite/Postgres/Excel)."""
    marked = []
    for c in cols:
        comment = (c.get("comment") or "").rstrip()
        if comment.endswith(ioc.ENTITY_ID_MARK):
            marked.append(c["name"])
            cleaned = comment[: -len(ioc.ENTITY_ID_MARK)].strip()
            c["comment"] = cleaned or None
    if len(marked) > 1:
        raise IORefused("%s marks multiple columns as entity_id: %s" % (where, marked))
    if not marked:
        return None
    eid = marked[0]
    if key and list(key) != [eid]:
        raise IORefused("%s entity_id %r disagrees with primary key %s" % (where, eid, list(key)))
    return eid


def _csvw_meta(path):
    """A W3C CSVW sidecar (path + '-metadata.json'): declared types, meanings, key, dialect delimiter, column order, entity_id."""
    side = path + "-metadata.json"
    if not os.path.exists(side):
        return {}, {}, [], None, [], None
    with open(side, encoding="utf-8") as f:
        try:
            meta = json.load(f, object_pairs_hook=_no_dup_pairs(side))
        except ValueError as e:
            raise IORefused("%s isn't valid JSON: %s" % (side, e))
    if not isinstance(meta, dict):
        raise IORefused("%s isn't a JSON object" % side)
    schema = meta.get("tableSchema")
    if schema is None:
        schema = {}
    elif not isinstance(schema, dict):
        raise IORefused("%s tableSchema isn't a JSON object" % side)
    back = ioc.type_map("csvw.to.interchange")
    cols_meta = schema.get("columns")
    if cols_meta is None:
        cols_meta = []
    elif not isinstance(cols_meta, list):
        raise IORefused("%s tableSchema.columns isn't a list" % side)
    col_order = []
    for c in cols_meta:
        if not isinstance(c, dict) or not isinstance(c.get("name"), str) or not c["name"]:
            raise IORefused("%s has an invalid column entry in tableSchema: %r" % (side, c))
        col_order.append(c["name"])
    if len(set(col_order)) != len(col_order):
        raise IORefused("%s repeats a column name in tableSchema: %s" % (side, col_order))
    types = {}
    entity_ids = []
    for c in cols_meta:
        dt = c.get("datatype", "string")
        if not isinstance(dt, str) or dt not in back:
            raise IORefused("%s has an unsupported datatype for %r: %r" % (side, c["name"], dt))
        types[c["name"]] = back[dt]
        eid = c.get("derpybase:entityId")
        if eid is not None and not isinstance(eid, bool):
            raise IORefused("%s has an invalid derpybase:entityId for %r: %r" % (side, c["name"], eid))
        if eid:
            entity_ids.append(c["name"])
    if len(entity_ids) > 1:
        raise IORefused("%s marks multiple columns as derpybase:entityId: %s" % (side, entity_ids))
    entity_id = entity_ids[0] if entity_ids else None
    notes = {c["name"]: c.get("dc:description") for c in cols_meta if c.get("dc:description")}
    raw_key = schema.get("primaryKey")
    if raw_key is None:
        key = []
    elif isinstance(raw_key, str) and raw_key:
        key = [raw_key]
    elif isinstance(raw_key, list) and all(isinstance(k, str) and k for k in raw_key):
        key = list(raw_key)
    else:
        raise IORefused("%s has an invalid primaryKey in tableSchema: %r" % (side, raw_key))
    if len(set(key)) != len(key):
        raise IORefused("%s repeats a column name in primaryKey: %s" % (side, key))
    if col_order and any(k not in types for k in key):
        raise IORefused("%s primaryKey %s names a column not in tableSchema.columns" % (side, key))
    if entity_id and key and key != [entity_id]:
        raise IORefused("%s derpybase:entityId %r disagrees with primaryKey %s" % (side, entity_id, key))
    dialect = meta.get("dialect")
    if dialect is not None and not isinstance(dialect, dict):
        raise IORefused("%s dialect isn't a JSON object" % side)
    dialect_delim = (dialect or {}).get("delimiter")
    if dialect_delim is not None and (not isinstance(dialect_delim, str) or len(dialect_delim) != 1
                                      or dialect_delim in "\r\n\0"):
        raise IORefused("%s has an invalid CSVW delimiter" % side)
    return types, notes, key, dialect_delim, col_order, entity_id


def _csvw(path):
    """A W3C CSVW sidecar (path + '-metadata.json'), as send_out writes it: declared types, meanings, key."""
    types, notes, key, _delim, _cols, _eid = _csvw_meta(path)
    return types, notes, key


def _csv_delimiter(f, path, dialect_delim=None, csvw_cols=()):
    """Choose CSV delimiter: honor CSVW dialect first, then .tsv extension, else check candidate widths."""
    if dialect_delim:
        return dialect_delim
    if path.lower().endswith(".tsv"):
        return "\t"
    stats = {}
    failures = {}
    for d in (",", "\t"):
        f.seek(0)
        rd = csv.reader(f, delimiter=d)
        sample = []
        for _ in range(25):
            try:
                row = next(rd, None)
            except csv.Error as exc:
                failures[d] = (rd.line_num, exc)
                break
            if row is None:
                break
            sample.append(row)
        hdr = sample[0] if sample else []
        data = [row for row in sample[1:] if row]  # DictReader skips [] but retains quoted empty cells.
        width = len(hdr)
        stats[d] = {
            "csvw": bool(csvw_cols and hdr == list(csvw_cols)),
            "splits": width >= 2,
            "consistent": width >= 2 and all(len(r) == width for r in data),
        }
    f.seek(0)
    if failures:
        # A wrong delimiter can combine several legal fields into one oversized field.
        # Never reinterpret a failed multi-column header or a declared schema.
        for d, other in stats.items():
            if (d not in failures and other["consistent"] and
                    (not csvw_cols or other["csvw"]) and
                    all(not stats[k]["splits"] for k in failures)):
                return d
        line_num, exc = next(iter(failures.values()))
        raise IORefused("%s line %d: %s" % (path, line_num, exc)) from exc
    if csvw_cols:
        csvw_hits = [d for d in (",", "\t") if stats[d]["csvw"]]
        if len(csvw_hits) == 1:
            return csvw_hits[0]
    consistent = [d for d in (",", "\t") if stats[d]["consistent"]]
    if len(consistent) == 1:
        return consistent[0]
    if len(consistent) == 2:
        return ","
    splitters = [d for d in (",", "\t") if stats[d]["splits"]]
    if len(splitters) == 1:
        return splitters[0]
    return ","


def _check_csvw_key(path, key, names):
    missing = [k for k in key if k not in names]
    if missing:
        raise IORefused("%s-metadata.json primaryKey names columns absent from the source: %s" % (path, missing))


def read_csv(path):
    types, notes, key, dialect_delim, csvw_cols, entity_id = _csvw_meta(path)
    with open(path, newline="", encoding="utf-8-sig") as f:
        delim = _csv_delimiter(f, path, dialect_delim=dialect_delim, csvw_cols=csvw_cols)
        rd = csv.DictReader(f, delimiter=delim, strict=True)
        try:
            rows = [dict(r) for r in rd]
            names = rd.fieldnames or []
        except csv.Error as exc:
            raise IORefused("%s line %d: %s" % (path, rd.reader.line_num, exc)) from exc
    if not names:
        raise IORefused("%s has no header row" % path)
    if len(set(names)) != len(names):
        raise IORefused("%s repeats a column name in its header: %s" % (path, names))
    if entity_id and entity_id not in names:
        raise IORefused("%s derpybase:entityId %r is not in header %s" % (path, entity_id, names))
    for i, r in enumerate(rows):
        if None in r:
            raise IORefused("%s row %d has more cells than the header" % (path, i + 2))
        # DictReader pads short records with None. Explicit empty cells are strings.
        if None in r.values():
            raise IORefused("%s row %d has fewer cells than the header" % (path, i + 2))
    _check_csvw_key(path, key, names)
    cols = typed_columns(names, rows, types)
    for c in cols:
        if c["name"] in types:
            c["declared_type"] = True
        c["comment"] = notes.get(c["name"])
    return Stream(stem(path), cols, rows, key=key or ([entity_id] if entity_id else []),
                  source=os.path.basename(path), entity_id=entity_id)


def read_jsonl(path):
    paths = {}
    rows, names = [], []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f):
            if not line.strip():
                continue
            where = "%s line %d" % (path, i + 1)
            try:
                obj = _json_loads(line, where)
            except ValueError as e:
                raise IORefused("%s isn't JSON: %s" % (where, e))
            if not isinstance(obj, dict):
                raise IORefused("%s isn't an object" % where)
            obj = _flat(obj, where, _seen=paths)
            for kk in obj:
                if kk not in names:
                    names.append(kk)
            rows.append(obj)
    declared = {}
    for n in names:
        vals = [r.get(n) for r in rows if r.get(n) is not None]
        if vals and all(isinstance(v, bool) for v in vals):
            declared[n] = "boolean"
        elif vals and all(isinstance(v, int) and not isinstance(v, bool) and ioc.INT64_MIN <= v <= ioc.INT64_MAX for v in vals):
            declared[n] = "int64"
        elif vals and all(((isinstance(v, (int, float)) and not isinstance(v, bool)) or isinstance(v, _JsonNum)) for v in vals):
            declared[n] = "decimal"
    side_types, notes, key, _delim, _cols, entity_id = _csvw_meta(path)       # send_out writes the same CSVW sidecar beside JSON lines
    declared.update(side_types)
    if not rows:
        names = list(side_types)  # Empty exports carry their column order only in CSVW.
    if entity_id and entity_id not in names:
        raise IORefused("%s derpybase:entityId %r is not in columns %s" % (path, entity_id, names))
    rows = [{n: (None if r.get(n) is None else
                 r[n].raw if isinstance(r[n], _JsonNum) else
                 r[n] if isinstance(r[n], str) else
                 kernel_value(r[n], declared.get(n, "string")))
             for n in names} for r in rows]
    _check_csvw_key(path, key, names)
    cols = typed_columns(names, rows, declared)
    for c in cols:
        if c["name"] in side_types:
            c["declared_type"] = True
        c["comment"] = notes.get(c["name"])
    return Stream(stem(path), cols, rows, key=key or ([entity_id] if entity_id else []),
                  source=os.path.basename(path), entity_id=entity_id)


def _arrow_type(t):
    import pyarrow as pa
    if pa.types.is_boolean(t):
        return "boolean"
    if pa.types.is_integer(t):
        return "int64"
    if pa.types.is_floating(t):
        return "double"
    if pa.types.is_decimal(t):
        return "decimal"
    if pa.types.is_date(t):
        return "date"
    if pa.types.is_timestamp(t):
        return "datetime"
    return "string"


def _parse_derpybase_meta(info, col_names, path):
    if not isinstance(info, dict):
        raise IORefused("%s has invalid derpybase metadata %r" % (path, info))
    entity_id = info.get("entity_id")
    raw_key = info.get("key")
    if raw_key is None:
        key = []
    elif isinstance(raw_key, list) and all(isinstance(k, str) and k for k in raw_key):
        key = list(raw_key)
    else:
        raise IORefused("%s has invalid derpybase key %r" % (path, raw_key))
    if len(set(key)) != len(key):
        raise IORefused("%s repeats a column in derpybase key: %s" % (path, key))
    missing_keys = [k for k in key if k not in col_names]
    if missing_keys:
        raise IORefused("%s derpybase key names columns absent from the table: %s" % (path, missing_keys))
    if entity_id is not None:
        if not isinstance(entity_id, str) or entity_id not in col_names:
            raise IORefused("%s has invalid derpybase entity_id %r" % (path, entity_id))
        if key and list(key) != [entity_id]:
            raise IORefused("%s derpybase entity_id %r disagrees with key %s" % (path, entity_id, key))
    return info.get("table") or stem(path), key or ([entity_id] if entity_id else []), entity_id, info.get("comment")


def read_arrow(path):
    """Parquet, Arrow IPC or Feather through pyarrow (Apache-2.0); through duckdb (MIT) when pyarrow isn't there."""
    try:
        import pyarrow as pa  # noqa: F401
        import pyarrow.parquet as pq
        import pyarrow.feather as feather
    except ImportError:
        return read_with_duckdb(path)
    table = pq.read_table(path) if path.lower().endswith(".parquet") else feather.read_table(path)
    meta = {kk.decode(): v.decode() for kk, v in (table.schema.metadata or {}).items()}
    info = json.loads(meta.get("derpybase", "{}"))
    cols = []
    for f in table.schema:
        fm = {kk.decode(): v.decode() for kk, v in (f.metadata or {}).items()}
        cols.append({"name": f.name, "declared_type": True, "type": _arrow_type(f.type), "comment": fm.get("derpybase.meaning") or fm.get("description")})
    table_name, key, entity_id, comment = _parse_derpybase_meta(info, [c["name"] for c in cols], path)
    rows = []
    for r in table.to_pylist():
        rows.append({c["name"]: kernel_value(r[c["name"]], c["type"]) for c in cols})
    return ["arrow-pyarrow"], [Stream(table_name, cols, rows, key=key,
                                      source=os.path.basename(path), comment=comment, entity_id=entity_id)]


def _duckdb_glob_escape(path):
    # DuckDB's read_parquet and parquet_kv_metadata expand *, ? and [ as globs; escape them so literal paths stay literal (C98-F2)
    return "".join("[*]" if c == "*" else "[?]" if c == "?" else "[[]" if c == "[" else c for c in path)


def _duckdb_qi(name):
    return '"' + name.replace('"', '""') + '"'


def _duckdb_interchange_type(typ, back, path, col_name):
    t = " ".join(str(typ).upper().split())
    if t.endswith("]") or t.startswith(("LIST", "STRUCT", "MAP", "UNION")):
        raise IORefused("%s column %r has nested DuckDB type %s; flatten it before loading" % (path, col_name, t))
    if t in back:
        return back[t]
    if t.startswith(("DECIMAL(", "NUMERIC(")):
        return "decimal"
    if t.startswith("TIMESTAMP"):
        return "datetime"
    return "string"


def _duckdb_select_expr(name, typ):
    q = _duckdb_qi(name)
    t = " ".join(str(typ).upper().split())
    if t in ("TIMESTAMP_NS", "TIMESTAMP_S", "TIMESTAMP_MS", "TIMESTAMP"):
        # Python datetime truncates nanoseconds and maps infinities to finite endpoints.
        # Keep the source text until the interchange check.
        return "replace(CAST(%s AS VARCHAR), ' ', 'T') AS %s" % (q, q)
    if t in ("TIMESTAMPTZ", "TIMESTAMP WITH TIME ZONE"):
        # Format TIMESTAMPTZ as UTC ISO-8601 text in SQL via timezone('UTC', col) so Python never needs pytz or
        # host-local TZ, even on locked read-only DuckDB connections where SET TimeZone is disallowed (C98-F3)
        u = "timezone('UTC', %s)" % q
        return (
            "CASE WHEN %s IS NULL THEN NULL WHEN NOT isfinite(%s) THEN 'infinity' "
            "WHEN date_part('microsecond', %s) %% 1000000 = 0 THEN strftime(%s, '%%Y-%%m-%%dT%%H:%%M:%%SZ') "
            "ELSE rtrim(rtrim(strftime(%s, '%%Y-%%m-%%dT%%H:%%M:%%S.%%f'), '0'), '.') || 'Z' END AS %s"
            % (q, q, u, u, u, q)
        )
    return q


def _duckdb_value(value, column):
    if column["type"] == "datetime" and value in ("infinity", "-infinity"):
        raise IORefused("nonfinite timestamp in DuckDB column %r" % column["name"])
    return kernel_value(value, column["type"])


def read_with_duckdb(path):
    try:
        import duckdb
    except ImportError:
        raise IORefused("%s needs pyarrow (pip install pyarrow) or duckdb (pip install duckdb)" % path)
    fn = "read_parquet" if path.lower().endswith(".parquet") else None
    if not fn:
        raise IORefused("duckdb reads Parquet here; Arrow IPC and Feather need pyarrow (pip install pyarrow)")
    escaped = _duckdb_glob_escape(path)
    back = ioc.type_map("duckdb.to.interchange")
    with contextlib.closing(duckdb.connect()) as con:
        con.execute("SET TimeZone = 'UTC'")
        rel = con.sql("SELECT * FROM %s(?) LIMIT 0" % fn, params=[escaped])
        cols = []
        exprs = []
        for name, typ in zip(rel.columns, rel.types):
            it = _duckdb_interchange_type(typ, back, path, name)
            cols.append({"name": name, "declared_type": True, "type": it, "comment": None})
            exprs.append(_duckdb_select_expr(name, typ))
        kv_rows = con.execute(
            "SELECT decode(key), decode(value) FROM parquet_kv_metadata(?) WHERE key = encode('derpybase')",
            [escaped],
        ).fetchall()
        info = {}
        for _k, v in kv_rows:
            if v is not None:
                try:
                    info = json.loads(v)
                except ValueError:
                    raise IORefused("%s has invalid derpybase JSON metadata" % path)
        table_name, key, entity_id, comment = _parse_derpybase_meta(info, [c["name"] for c in cols], path)
        meanings = info.get("meanings") if isinstance(info.get("meanings"), dict) else {}
        for c in cols:
            if c["name"] in meanings and meanings[c["name"]]:
                c["comment"] = str(meanings[c["name"]])
        data = con.execute("SELECT %s FROM %s(?)" % (", ".join(exprs), fn), [escaped]).fetchall()
    rows = [{c["name"]: _duckdb_value(v, c) for c, v in zip(cols, r)} for r in data]
    return ["duckdb-files"], [Stream(table_name, cols, rows, key=key,
                                     source=os.path.basename(path), comment=comment, entity_id=entity_id)]


def read_xlsx(path):
    try:
        import openpyxl
    except ImportError:
        raise IORefused("%s needs openpyxl (pip install openpyxl)" % path)
    wb = openpyxl.load_workbook(path, data_only=True)      # not read_only: header-cell notes carry meanings
    out = []
    for ws in wb.worksheets:
        notes = {}
        for cell in next(ws.iter_rows(min_row=1, max_row=1), ()):
            if cell.comment is not None and cell.value is not None:
                notes[str(cell.value)] = cell.comment.text
        it = ws.iter_rows(values_only=True)
        header = next(it, None)
        if not header or all(h is None for h in header):
            continue
        names = [str(h) if h is not None else "column_%d" % (i + 1) for i, h in enumerate(header)]
        if len(set(names)) != len(names):
            raise IORefused("%s!%s repeats a column name in its header: %s" % (path, ws.title, names))
        raw = [r for r in it if any(v is not None for v in r)]
        declared = {}
        for i, n in enumerate(names):
            vals = [r[i] for r in raw if i < len(r) and r[i] is not None]
            if vals and all(isinstance(v, bool) for v in vals):
                declared[n] = "boolean"
            elif vals and all(isinstance(v, int) and not isinstance(v, bool) for v in vals):
                declared[n] = "int64"
            elif vals and all(hasattr(v, "date") and hasattr(v, "hour") for v in vals):
                declared[n] = "date" if all((v.hour, v.minute, v.second, v.microsecond) == (0, 0, 0, 0) for v in vals) else "datetime"
        rows = [{n: kernel_value(r[i] if i < len(r) else None, declared.get(n, "string")) for i, n in enumerate(names)} for r in raw]
        cols = typed_columns(names, rows, declared)
        for c in cols:
            c["comment"] = notes.get(c["name"])
        entity_id = _extract_entity_id_mark(cols, [], "%s!%s" % (path, ws.title))
        key = [entity_id] if entity_id else []
        out.append(Stream(ws.title, cols, rows, key=key, source="%s!%s" % (os.path.basename(path), ws.title),
                          entity_id=entity_id))
    if not out:
        raise IORefused("%s has no sheet with a header row" % path)
    return out


# ------------------------------------------------------------------------------------------------ databases

def read_database(url):
    import dbconnect as dbc   # modules/bi-blend: read-only, two locks
    db = dbc.connect(url)
    try:
        cat = dbc.catalog(db)
        used = [{"sqlite": "sqlite-stdlib", "duckdb": "duckdb-files"}.get(db.dialect, "postgres-psql")]
        duckdb_types = ioc.type_map("duckdb.to.interchange") if db.dialect == "duckdb" else None
        out = []
        for t in cat["tables"]:
            where = "%s %s" % (dbc.safe_url(url), t["name"])
            if db.dialect == "duckdb":
                cols = [{"name": c["name"], "declared_type": True,
                         "type": _duckdb_interchange_type(c.get("native") or "", duckdb_types, where, c["name"]),
                         "comment": c["comment"]} for c in t["columns"]]
                select_list = ", ".join(_duckdb_select_expr(c["name"], c.get("native") or "") for c in t["columns"])
            else:
                # send_out stores SQLite decimals as DECIMAL_TEXT (text affinity, so SQLite never rounds them to doubles)
                cols = [{"name": c["name"], "declared_type": True, "type": "decimal" if (c.get("native") or "").upper() == "DECIMAL_TEXT" else c["datatype"],
                         "comment": c["comment"]} for c in t["columns"]]
                select_list = ", ".join(dbc.qi(c["name"]) for c in cols)
            entity_id = _extract_entity_id_mark(cols, t["primary_key"], where)
            rows = db.query("SELECT %s FROM %s" % (select_list, db.rel(t["name"])))
            if db.dialect == "duckdb":
                rows = [{c["name"]: _duckdb_value(_pg_value(r.get(c["name"])), c) for c in cols} for r in rows]
            else:
                rows = [{c["name"]: kernel_value(_pg_value(r.get(c["name"])), c["type"]) for c in cols} for r in rows]
            out.append(Stream(t["name"], cols, rows, key=t["primary_key"] or ([entity_id] if entity_id else []),
                              source=where, comment=t["comment"], entity_id=entity_id))
        return used, out
    finally:
        if hasattr(db, "close"):
            db.close()


def _pg_value(v):
    # psql --csv returns '' for NULL and for an empty string alike; both are blanks for the gate
    return None if v == "" else v


# ------------------------------------------------------------------------------------------------ protocols

def _messages(path):
    f = sys.stdin if path in ("", "-") else open(path, encoding="utf-8")
    try:
        for i, line in enumerate(f):
            if not line.strip():
                continue
            where = "%s line %d" % (path or "stdin", i + 1)
            try:
                yield i + 1, _json_loads(line, where)
            except ValueError:
                raise IORefused("%s isn't a JSON message" % where)
    finally:
        if f is not sys.stdin:
            f.close()


def _fmt_path(parts):
    if all("." not in p for p in parts):
        return ".".join(parts)
    return " -> ".join(repr(p) for p in parts)


def _flat(record, path, prefix="", _src=(), _out=None, _seen=None):
    """Nested objects become prefix__child columns (as dlt and most warehouse loaders name them). A list can't become
    one column without guessing, so it's refused: dlt turns lists into child tables, and that's the tool for it.
    Two distinct source paths that flatten to the same column name are refused rather than silently overwriting."""
    out = {} if _out is None else _out
    seen = {} if _seen is None else _seen
    for kk, v in record.items():
        name = prefix + kk
        src = _src + (kk,)
        if isinstance(v, dict):
            if not v:
                raise IORefused("%s: empty object in %s" % (path, name))
            _flat(v, path, name + "__", src, out, seen)
        elif isinstance(v, list):
            raise IORefused("%s: %r is a list; land it through dlt (child tables) or flatten it in the source first" % (path or "stdin", name))
        else:
            if name in seen and seen[name] != src:
                raise IORefused("%s: flattened column %r collides between %s and %s"
                                % (path or "stdin", name, _fmt_path(seen[name]), _fmt_path(src)))
            seen[name] = src
            out[name] = v
    return out


def _flat_props(props, prefix="", where="", _src=(), _out=None, _seen=None):
    out = {} if _out is None else _out
    seen = {} if _seen is None else _seen
    for n, p in props.items():
        name = prefix + n
        src = _src + (n,)
        if isinstance(p, dict) and "properties" in p and "object" in (p.get("type") if isinstance(p.get("type"), list) else [p.get("type")]):
            _flat_props(p["properties"], name + "__", where, src, out, seen)
        else:
            if name in seen and seen[name] != src:
                raise IORefused("%s: flattened schema column %r collides between %s and %s"
                                % (where or "schema", name, _fmt_path(seen[name]), _fmt_path(src)))
            seen[name] = src
            out[name] = p
    return out


def _proto_cell(v, itype):
    if isinstance(v, _JsonNum):
        return v.raw
    return kernel_value(v, itype)


def _with_extras(cols, data):
    """Fields a record carries that its schema didn't declare are kept, typed by inference like any CSV column (so
    the plan proposes them), never dropped."""
    have = {c["name"] for c in cols}
    extra = []
    for r in data:
        extra += [kk for kk in r if kk not in have and kk not in extra]
    if not extra:
        return cols
    inferred = typed_columns(extra, [{kk: (None if r.get(kk) is None else str(r.get(kk))) for kk in extra} for r in data])
    return cols + [dict(c, comment=None) for c in inferred]


def _singer_field(schema, path, prop, where):
    # Interchange types alone lose nullability, source types and formats.
    raw = prop.get("type", "string")
    types = raw if isinstance(raw, list) else [raw]
    if not types or not all(isinstance(t, str) for t in types):
        raise IORefused("%s has invalid type for %r" % (where, path))
    required = []
    for part in path:
        names = schema.get("required", [])
        if not isinstance(names, list):
            raise IORefused("%s has invalid required list for %r" % (where, path))
        required.append(part in names)
        schema = schema["properties"][part]
    return (json_schema_type(prop), prop.get("description"), bool(prop.get("x-derpybase-entity-id")),
            tuple(sorted(types)), prop.get("format"), tuple(required))


def _singer_growth(previous, current, records, where, first):
    """Keep the original order and meaning. Earlier rows can only acquire blanks."""
    old, keys = previous
    fields, new_keys = current

    def refuse(reason):
        raise IORefused("%s changes SCHEMA within a stream (first declared at line %d): %s"
                        % (where, first, reason))

    if keys != new_keys:
        refuse("changed key_properties from %r to %r" % (keys, new_keys))
    for name, field in old.items():
        if name not in fields:
            refuse("dropped or renamed column %r" % name)
        labels = ("type", "description", "identity", "source type", "format", "required status")
        for label, before, after in zip(labels, field, fields[name]):
            if before != after:
                refuse("changed %s of column %r" % (label, name))
    added = {n: f for n, f in fields.items() if n not in old}
    for name, (_, _, identity, types, _, required) in added.items():
        if identity or name in keys:
            refuse("new identity column %r" % name)
        if any(required):
            refuse("new required column %r" % name)
        if len(types) != 2 or types.count("null") != 1:
            refuse("new non-nullable or ambiguous column %r" % name)
        if any(name in record for record in records):
            refuse("earlier RECORD already contains column %r" % name)
    old.update(added)


def read_singer(path):
    """The Singer spec (github.com/singer-io/getting-started): SCHEMA before RECORDs, key_properties for keys."""
    schemas, schema_lines, rows, order = {}, {}, {}, []
    paths = {}
    for line, m in _messages(path):
        t = m.get("type")
        if t == "SCHEMA":
            s = m["stream"]
            where = "%s line %d stream %r" % (path or "stdin", line, s)
            props = _flat_props(m["schema"].get("properties", {}), where=where,
                                _seen=paths.setdefault(s, {}))
            # A Stream has one column set and key. Never reinterpret prior rows.
            entity_ids = []
            for n, p in props.items():
                eid = p.get("x-derpybase-entity-id")
                if eid is not None and not isinstance(eid, bool):
                    raise IORefused("%s has invalid x-derpybase-entity-id for %r: %r" % (where, n, eid))
                if eid:
                    entity_ids.append(n)
            if len(entity_ids) > 1:
                raise IORefused("%s marks multiple properties as x-derpybase-entity-id: %s" % (where, entity_ids))
            entity_id = entity_ids[0] if entity_ids else None
            raw_kp = m.get("key_properties")
            if raw_kp is None:
                key_props = []
            elif isinstance(raw_kp, list) and all(isinstance(k, str) and k for k in raw_kp):
                key_props = list(raw_kp)
            else:
                raise IORefused("%s has invalid key_properties: %r" % (where, raw_kp))
            if len(set(key_props)) != len(key_props):
                raise IORefused("%s repeats a column in key_properties: %s" % (where, key_props))
            if entity_id and key_props and list(key_props) != [entity_id]:
                raise IORefused("%s x-derpybase-entity-id %r disagrees with key_properties %s" % (where, entity_id, key_props))
            fields = {n: _singer_field(m["schema"], paths[s][n], p, where) for n, p in props.items()}
            declaration = fields, key_props
            if s in schemas and schemas[s] != declaration:
                _singer_growth(schemas[s], declaration, rows.get(s, ()), where, schema_lines[s])
            if s not in schemas:
                schemas[s] = declaration
                schema_lines[s] = line
                order.append(s)
        elif t == "RECORD":
            s = m.get("stream")
            if s not in schemas:
                raise IORefused("%s line %d: RECORD for %r before its SCHEMA (the Singer spec requires one)" % (path or "stdin", line, s))
            rows.setdefault(s, []).append(_flat(m["record"], "%s line %d" % (path or "stdin", line), _seen=paths.setdefault(s, {})))
        elif t == "BATCH":
            raise IORefused("%s line %d: Singer BATCH for %r is unsupported. Request inline RECORD messages."
                            % (path or "stdin", line, m.get("stream")))
        elif t in ("STATE", "ACTIVATE_VERSION"):
            continue
        else:
            raise IORefused("%s line %d: %r isn't a Singer message type" % (path or "stdin", line, t))
    out = []
    for s in order:
        fields, key = schemas[s]
        cols = [{"name": n, "declared_type": True, "type": typ, "comment": note} for n, (typ, note, _eid, *_) in fields.items()]
        entity_id = next((n for n, (_typ, _note, eid, *_) in fields.items() if eid), None)
        cols = _with_extras(cols, rows.get(s, []))
        col_names = {c["name"] for c in cols}
        missing_keys = [k for k in key if k not in col_names]
        if missing_keys:
            raise IORefused("%s stream %r key_properties names columns absent from schema/records: %s"
                            % (path or "stdin", s, missing_keys))
        data = [{c["name"]: _proto_cell(r.get(c["name"]), c["type"]) for c in cols} for r in rows.get(s, [])]
        out.append(Stream(s, cols, data, key=key or ([entity_id] if entity_id else []),
                          source="singer:%s" % (os.path.basename(path) or "stdin"), entity_id=entity_id))
    if not out:
        raise IORefused("%s has no SCHEMA message" % (path or "stdin"))
    return out


def read_airbyte(spec):
    """The Airbyte protocol (MIT): RECORD messages from a source's `read`; CATALOG (from `discover`) for types/keys."""
    u = urllib.parse.urlsplit(spec)
    path = u.path
    catalog_path = (urllib.parse.parse_qs(u.query).get("catalog") or [None])[0]
    streams = {}
    paths = {}
    namespaces = {}

    def check_namespace(name, obj, where):
        # Stream and downstream mapping keys carry only a name. Never combine two source identities.
        ns = obj.get("namespace")
        prior = namespaces.setdefault(name, ns)
        if prior != ns:
            raise IORefused("%s: Airbyte stream %r has conflicting namespaces %r and %r; import separately"
                            % (where, name, prior, ns))

    declarations = {}

    def register(stream, where):
        name = stream["name"]
        check_namespace(name, stream, where)
        # One Stream has one key and one interpretation for every row, including earlier rows.
        origins = {}
        props = _flat_props((stream.get("json_schema") or {}).get("properties") or {}, where=where, _seen=origins)
        entity_ids = []
        for n, p in props.items():
            eid = p.get("x-derpybase-entity-id")
            if eid is not None and not isinstance(eid, bool):
                raise IORefused("%s has invalid x-derpybase-entity-id for %r: %r" % (where, n, eid))
            if eid:
                entity_ids.append(n)
        if len(entity_ids) > 1:
            raise IORefused("%s marks multiple properties as x-derpybase-entity-id: %s" % (where, entity_ids))
        fields = {n: (origins[n], json_schema_type(p), p.get("description"), bool(p.get("x-derpybase-entity-id"))) for n, p in props.items()}
        pk = stream.get("source_defined_primary_key")
        signature = (fields, [] if pk is None else pk, stream.get("json_schema") or {})
        previous, location = declarations.setdefault(name, (signature, where))
        if previous != signature:
            raise IORefused("%s: conflicting Airbyte catalogs for stream %r (first at %s)"
                            % (where, name, location))
        streams.setdefault(name, stream)

    if catalog_path:
        with open(catalog_path, encoding="utf-8") as f:
            cat = json.load(f, object_pairs_hook=_no_dup_pairs(catalog_path))
        cat = cat.get("catalog", cat)
        for index, s in enumerate(cat.get("streams", []), 1):
            s = s.get("stream", s)          # configured catalogs wrap each stream
            register(s, "%s entry %d" % (catalog_path, index))
    rows, order = {}, []
    for line, m in _messages(path):
        t = m.get("type")
        if t == "CATALOG":
            for index, s in enumerate(m["catalog"]["streams"], 1):
                register(s, "%s line %d entry %d" % (path or "stdin", line, index))
        elif t == "RECORD":
            rec = m["record"]
            name = rec["stream"]
            check_namespace(name, rec, "%s line %d" % (path or "stdin", line))
            if name not in order:
                order.append(name)
            rows.setdefault(name, []).append(_flat(rec["data"], "%s line %d" % (path or "stdin", line), _seen=paths.setdefault(name, {})))
        elif t in ("STATE", "LOG", "TRACE", "CONTROL", "SPEC", "CONNECTION_STATUS"):
            continue
        else:
            raise IORefused("%s line %d: %r isn't an Airbyte message type" % (path, line, t))
    out = []
    for name in order:
        s = streams.get(name)
        data = rows[name]
        if s:
            props = _flat_props((s.get("json_schema") or {}).get("properties") or {},
                                where="%s stream %r" % (catalog_path or path or "stdin", name),
                                _seen=paths.get(name))
            cols = [{"name": n, "declared_type": True, "type": json_schema_type(p), "comment": p.get("description")} for n, p in props.items()]
            entity_id = next((n for n, p in props.items() if p.get("x-derpybase-entity-id")), None)
            pk = s.get("source_defined_primary_key")
            pk = [] if pk is None else pk
            if not isinstance(pk, list):
                raise IORefused("%s: invalid Airbyte primary key %r" % (name, pk))
            key = []
            for part in pk:
                src = tuple(part) if isinstance(part, list) else (part,)
                if not src or not all(isinstance(field, str) for field in src):
                    raise IORefused("%s: invalid Airbyte primary key path %r" % (name, part))
                field = "__".join(src)
                if paths[name].get(field) != src:
                    raise IORefused("%s: Airbyte primary key path %r does not match a column" % (name, part))
                if field in key:
                    raise IORefused("%s: Airbyte primary key path %r is repeated" % (name, part))
                key.append(field)
            if entity_id and key and key != [entity_id]:
                raise IORefused("%s: x-derpybase-entity-id %r disagrees with Airbyte primary key %s" % (name, entity_id, key))
            cols = _with_extras(cols, data)
        else:
            names = []
            for r in data:
                names += [kk for kk in r if kk not in names]
            cols = typed_columns(names, [{kk: (None if v is None else str(v)) for kk, v in r.items()} for r in data])
            key, entity_id = [], None
        data = [{c["name"]: _proto_cell(r.get(c["name"]), c["type"]) for c in cols} for r in data]
        out.append(Stream(name, cols, data, key=key or ([entity_id] if entity_id else []),
                          source="airbyte:%s" % os.path.basename(path), entity_id=entity_id))
    if not out:
        raise IORefused("%s has no RECORD message" % path)
    return out
