#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""send_out (DRAFT): data out of the store, into the formats and places a team's other tools already read.

  python send_out.py STORE TARGET [--shape wide|tall|both] [--as-of T] [--approved-only] [--kinds a,b] [--out DIR]

  TARGET                                   writes                                        connector row
  csv:DIR                                  one CSV per table + a W3C CSVW sidecar         csv-stdlib, csvw
                                           (types, meanings, key) per CSV
  jsonl:DIR                                one JSON-lines file per table                  jsonl-stdlib
  parquet:DIR | arrow:DIR                  Parquet / Arrow IPC, meanings in the schema    arrow-pyarrow
  xlsx:FILE                                one sheet per table + a dictionary sheet       xlsx-openpyxl
  sqlite:///FILE                           tables + _derpy_comments (T1 reads it back)    sqlite-stdlib
  postgresql://host/db?schema=S            tables in a schema send_out owns, COMMENT ON   postgres-psql
                                           every column, in one transaction
  singer:FILE | singer:-                   SCHEMA/RECORD/STATE for any Singer target      singer-protocol
                                           (target-snowflake, target-bigquery, ... via Meltano)
  dlt:DESTINATION[?dataset=D]              a dlt pipeline to any dlt destination          dlt
                                           (snowflake, bigquery, databricks, redshift, postgres, duckdb, motherduck,
                                           filesystem/S3 with delta or iceberg, ...); credentials stay in dlt's config

What goes out, and what never goes out quietly:
  wide    one table per entity kind (the part before ':' in an entity id): id + one column per attribute, plus
          derpy_status naming every cell that is proposed or held. A held value is never written as a blank or a zero
          without its flag
  tall    the store itself: every row with both clocks, superseded rows included, plus open holds as rows with
          approval 'held'. Lossless: bring_in reads it back to the same store
  derpy_dictionary goes with both: every key's meaning, type, unit, domain and blank meaning
  --approved-only refuses (and names them) when any selected cell is proposed or held, instead of leaving it out
  --as-of T writes what the store believed at recorded time T (kernel believed())

Every run writes receipt.json: per table its rows, columns, flagged cells and check numbers (row count, non-blank
count per column, sum of every numeric column) computed from the store, and the same numbers read back from the
target after writing. A mismatch fails the run.
"""
import argparse
import csv
import datetime as dt
import decimal
import io
import json
import os
import shutil
import subprocess
import sys
import urllib.parse
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import io_core as ioc  # noqa: E402

k = ioc.k
ITYPE = {"integer": "int64", "decimal": "decimal", "date": "date", "code": "string", "text": "string"}
TALL_COLUMNS = [("entity", "string"), ("attr", "string"), ("value", "string"), ("approval", "string"),
                ("origin", "string"), ("source", "string"), ("approved_by", "string"), ("valid_from", "string"),
                ("valid_to", "string"), ("learned_at", "string"), ("superseded_at", "string"), ("hold_code", "string")]
DICT_COLUMNS = [("attr", "string"), ("meaning", "string"), ("type", "string"), ("unit", "string"),
                ("allowed", "string"), ("blank_meaning", "string"), ("approval", "string")]
MARKER = "derpybase send_out: this schema's tables are rewritten on every export; nothing else is touched"


class Table:
    def __init__(self, name, columns, rows, key=(), meanings=None, comment=""):
        self.name, self.columns, self.rows, self.key = name, list(columns), rows, list(key)
        self.meanings, self.comment = meanings or {}, comment

    @property
    def names(self):
        return [c for c, _t in self.columns]


# ------------------------------------------------------------------------------------------------ tables from the store

def _rows(conn, as_of):
    if as_of:
        return [dict(zip(("entity", "attr", "value", "approval", "origin", "valid_from", "valid_to", "learned_at"), r))
                for r in k.believed(conn, as_of)]
    cur = conn.execute("SELECT entity, attr, value, approval, origin, valid_from, valid_to, learned_at FROM current ORDER BY stmt_id")
    return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]


def _open_holds(conn, as_of):
    q = ("SELECT entity, attr, value, source, origin, valid_from, valid_to, held_at, code FROM holds "
         "WHERE released_at IS NULL AND entity IS NOT NULL")
    args = []
    if as_of:
        q = ("SELECT entity, attr, value, source, origin, valid_from, valid_to, held_at, code FROM holds WHERE entity IS NOT NULL "
             "AND held_at <= ? AND (released_at IS NULL OR released_at > ?)")
        args = [as_of, as_of]
    cur = conn.execute(q, args)
    return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]


def _typed(v, itype):
    if v is None or v == "":
        return None
    if itype == "int64":
        return int(v)
    if itype == "decimal":
        return decimal.Decimal(v)
    if itype == "date":
        return dt.date.fromisoformat(v)
    return v


def wide_tables(conn, as_of=None, kinds=None):
    d = ioc.dictionary(conn)
    rows = [r for r in _rows(conn, as_of) if not r["entity"].startswith(("term:", "edge:"))]
    holds = _open_holds(conn, as_of)
    by_kind = defaultdict(lambda: defaultdict(dict))
    attrs = defaultdict(list)
    for r in rows:
        if ":" not in r["entity"]:
            continue
        kind, ident = r["entity"].split(":", 1)
        cell = by_kind[kind][ident]
        if r["attr"] in cell and r["valid_from"]:
            # several valid-time versions of one attribute: wide keeps the latest valid one; tall keeps them all
            if (cell[r["attr"]]["valid_from"] or "") > r["valid_from"]:
                continue
        cell[r["attr"]] = r
        if r["attr"] not in attrs[kind]:
            attrs[kind].append(r["attr"])
    held = defaultdict(lambda: defaultdict(list))
    for h in holds:
        if ":" not in h["entity"]:
            continue
        kind, ident = h["entity"].split(":", 1)
        by_kind[kind].setdefault(ident, {})
        held[kind][ident].append(h)
        if h["attr"] and h["attr"] not in attrs[kind]:
            attrs[kind].append(h["attr"])
    out = []
    for kind in sorted(by_kind):
        if kinds and kind not in kinds:
            continue
        # a key named after its kind (pharmacy_fill_paid_amt in pharmacy_fill) is written as paid_amt, unless that
        # would collide; the meaning travels with the column either way
        col_of = {}
        for a in attrs[kind]:
            short = a[len(kind) + 1:] if a.startswith(kind + "_") and len(a) > len(kind) + 1 else a
            col_of[a] = short if short not in attrs[kind] and short not in col_of.values() and short not in ("id", "derpy_status") else a
        cols = [("id", "string")] + [(col_of[a], ITYPE.get((d.get(a) or {}).get("type") or "text", "string")) for a in attrs[kind]]
        cols.append(("derpy_status", "string"))
        tab = []
        for ident in sorted(by_kind[kind]):
            cell = by_kind[kind][ident]
            rec, flags = {"id": ident}, []
            for a in attrs[kind]:
                r = cell.get(a)
                rec[col_of[a]] = _typed(r["value"], ITYPE.get((d.get(a) or {}).get("type") or "text", "string")) if r else None
                if r and r["approval"] != "approved":
                    flags.append("%s:%s" % (col_of[a], r["approval"]))
            for h in held[kind].get(ident, []):
                f = "%s:held %s%s" % (col_of.get(h["attr"], h["attr"]), h["code"], " (newer value; stored value kept)" if h["attr"] in cell else "")
                if f not in flags:
                    flags.append(f)
            rec["derpy_status"] = "; ".join(flags) or None
            tab.append(rec)
        meanings = {col_of[a]: (d.get(a) or {}).get("meaning") for a in attrs[kind]}
        meanings["id"] = "the %s's key, as its source declared it (entity %s:<id>)" % (kind, kind)
        meanings["derpy_status"] = "cells in this row that are proposed or held, with the hold code; blank means every value is approved"
        out.append(Table(kind, cols, tab, key=["id"], meanings=meanings, comment="%s, from a DERPYBase store" % kind))
    return out


def tall_table(conn, as_of=None):
    if as_of:
        base = [dict(r, source=None, approved_by=None, superseded_at=None, hold_code=None) for r in _rows(conn, as_of)]
    else:
        cur = conn.execute("SELECT entity, attr, value, approval, origin, source, approved_by, valid_from, valid_to, learned_at, "
                           "superseded_at FROM store ORDER BY stmt_id")
        base = [dict(zip([d[0] for d in cur.description], r), hold_code=None) for r in cur.fetchall()]
    for h in _open_holds(conn, as_of):
        base.append({"entity": h["entity"], "attr": h["attr"], "value": h["value"], "approval": "held", "origin": h["origin"],
                     "source": h["source"], "approved_by": None, "valid_from": h["valid_from"], "valid_to": h["valid_to"],
                     "learned_at": h["held_at"], "superseded_at": None, "hold_code": h["code"]})
    meanings = {"entity": "kind:id", "attr": "dictionary key (see derpy_dictionary)", "value": "the value as the kernel holds it (text)",
                "approval": "approved, proposed, rejected, or held (an open hold; value is what arrived)",
                "origin": "observed, inferred, inherited, supplied, or origin not recorded", "source": "where the value came from",
                "approved_by": "the policy or decision that approved it", "valid_from": "valid time: from (source's clock)",
                "valid_to": "valid time: to", "learned_at": "recorded time: when the store learned it",
                "superseded_at": "recorded time a later row replaced it (kept, never deleted)", "hold_code": "why it is held"}
    return Table("derpy_tall", TALL_COLUMNS, base, meanings=meanings, comment="every row of a DERPYBase store, both clocks")


def dictionary_table(conn):
    rows = [{c: r.get(c) for c, _t in DICT_COLUMNS} for r in ioc.dictionary(conn).values()]
    return Table("derpy_dictionary", DICT_COLUMNS, rows, key=["attr"],
                 meanings={"attr": "the key", "meaning": "what it means (one meaning per key, C8)", "type": "kernel type",
                           "unit": "unit", "allowed": "allowed codes, | separated", "blank_meaning": "what a blank means",
                           "approval": "approved, proposed or rejected"},
                 comment="the dictionary: the gate every value passed")


def select(conn, shape="wide", as_of=None, approved_only=False, kinds=None):
    tables = []
    if shape in ("wide", "both"):
        tables += wide_tables(conn, as_of, kinds)
    if shape in ("tall", "both"):
        tables.append(tall_table(conn, as_of))
    if not tables:
        raise ioc.IORefused("the store has nothing to send%s" % (" for kinds %s" % ", ".join(kinds) if kinds else ""))
    tables.append(dictionary_table(conn))
    if approved_only:
        bad = []
        for t in tables:
            if t.name == "derpy_tall":
                bad += ["%s.%s is %s" % (r["entity"], r["attr"], r["approval"]) for r in t.rows
                        if r["approval"] != "approved" and not r["superseded_at"]]
            elif "derpy_status" in t.names:
                bad += ["%s %s: %s" % (t.name, r["id"], r["derpy_status"]) for r in t.rows if r["derpy_status"]]
        if bad:
            raise ioc.IORefused("--approved-only, and %d cell(s) aren't approved: %s%s"
                                % (len(bad), "; ".join(bad[:6]), " ..." if len(bad) > 6 else ""))
    return tables


# ------------------------------------------------------------------------------------------------ check numbers

def _num(v):
    return decimal.Decimal(str(v)) if v not in (None, "") else None


def checks(t):
    """Row count, non-blank count per column, and the sum of every numeric column: what the target must show."""
    c = {"rows": len(t.rows), "non_blank": {}, "sums": {}}
    for name, it in t.columns:
        vals = [r.get(name) for r in t.rows]
        c["non_blank"][name] = sum(1 for v in vals if v not in (None, ""))
        if it in ("int64", "decimal"):
            c["sums"][name] = str(sum((_num(v) for v in vals if v not in (None, "")), decimal.Decimal(0)).normalize())
    return c


def same(a, b):
    if a["rows"] != b["rows"] or a["non_blank"] != b["non_blank"]:
        return False
    return all(decimal.Decimal(a["sums"][kk]) == decimal.Decimal(b["sums"].get(kk, "NaN")) for kk in a["sums"])


def checks_from_rows(t, rows):
    return checks(Table(t.name, t.columns, rows))


# ------------------------------------------------------------------------------------------------ writers

def _text(v):
    if v is None:
        return ""
    if isinstance(v, decimal.Decimal):
        return format(v, "f")
    return v.isoformat() if isinstance(v, (dt.date, dt.datetime)) else str(v)


CSVW_TYPE = {"int64": "integer", "decimal": "decimal", "date": "date", "string": "string"}


def write_csv(tables, out):
    os.makedirs(out, exist_ok=True)
    files = []
    for t in tables:
        p = os.path.join(out, t.name + ".csv")
        with open(p, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(t.names)
            for r in t.rows:
                w.writerow([_text(r.get(c)) for c in t.names])
        meta = {"@context": "http://www.w3.org/ns/csvw", "url": os.path.basename(p), "dc:title": t.name,
                "dc:description": t.comment, "dc:source": "DERPYBase send_out",
                "tableSchema": {"columns": [{"name": c, "titles": c, "datatype": CSVW_TYPE[it],
                                             **({"dc:description": t.meanings[c]} if t.meanings.get(c) else {})}
                                            for c, it in t.columns],
                                **({"primaryKey": t.key[0] if len(t.key) == 1 else t.key} if t.key else {})}}
        ioc.write_json(p + "-metadata.json", meta)
        files += [p, p + "-metadata.json"]
    return files


def write_jsonl(tables, out):
    os.makedirs(out, exist_ok=True)
    files = []
    for t in tables:
        p = os.path.join(out, t.name + ".jsonl")
        with open(p, "w") as f:
            for r in t.rows:
                # integers as JSON numbers; decimals as text, so no digit is lost to floating point
                f.write(json.dumps({c: (None if r.get(c) is None else r[c] if it == "int64" else _text(r[c]))
                                    for c, it in t.columns}) + "\n")
        files.append(p)
    return files


def _arrow_schema(t):
    import pyarrow as pa
    pat = {"int64": pa.int64(), "decimal": pa.decimal128(38, 10), "date": pa.date32(), "string": pa.string()}
    fields = [pa.field(c, pat[it], metadata={"derpybase.meaning": t.meanings.get(c) or ""}) for c, it in t.columns]
    return pa.schema(fields, metadata={"derpybase": json.dumps({"table": t.name, "key": t.key, "comment": t.comment})})


def write_arrow(tables, out, fmt="parquet"):
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
        import pyarrow.feather as feather
    except ImportError:
        raise ioc.IORefused("Parquet and Arrow need pyarrow (pip install pyarrow); csv: and jsonl: need nothing")
    os.makedirs(out, exist_ok=True)
    files = []
    for t in tables:
        schema = _arrow_schema(t)
        cols = {}
        for c, it in t.columns:
            vals = [r.get(c) for r in t.rows]
            if it == "decimal":
                vals = [None if v is None else decimal.Decimal(v).quantize(decimal.Decimal("1e-10")) for v in vals]
            cols[c] = vals
        tab = pa.Table.from_pydict(cols, schema=schema)
        p = os.path.join(out, t.name + (".parquet" if fmt == "parquet" else ".arrow"))
        if fmt == "parquet":
            pq.write_table(tab, p)
        else:
            feather.write_feather(tab, p, compression="uncompressed")
        files.append(p)
    return files


def write_xlsx(tables, path):
    try:
        import openpyxl
        from openpyxl.comments import Comment
        from openpyxl.styles import Font
    except ImportError:
        raise ioc.IORefused("Excel needs openpyxl (pip install openpyxl)")
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for t in tables:
        ws = wb.create_sheet(t.name[:31])
        ws.append(t.names)
        for i, c in enumerate(t.names):
            cell = ws.cell(row=1, column=i + 1)
            cell.font = Font(bold=True)
            if t.meanings.get(c):
                cell.comment = Comment(t.meanings[c], "DERPYBase")
        for r in t.rows:
            ws.append([float(v) if isinstance(v, decimal.Decimal) else v for v in (r.get(c) for c in t.names)])
        ws.freeze_panes = "A2"
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    wb.save(path)
    return [path]


SQL_TYPE = {"int64": "bigint", "decimal": "numeric", "date": "date", "string": "text"}


def _qi(n):
    return '"%s"' % n.replace('"', '""')


def _lit(s):
    return "'%s'" % str(s).replace("'", "''")


def write_sqlite(tables, path):
    import sqlite3
    con = sqlite3.connect(path)
    with con:
        for t in tables:
            con.execute("DROP TABLE IF EXISTS %s" % _qi(t.name))
            pk = ", PRIMARY KEY (%s)" % ", ".join(map(_qi, t.key)) if t.key else ""
            con.execute("CREATE TABLE %s (%s%s)" % (_qi(t.name), ", ".join("%s %s" % (_qi(c), {"int64": "INTEGER", "decimal": "NUMERIC",
                        "date": "DATE", "string": "TEXT"}[it]) for c, it in t.columns), pk))
            con.executemany("INSERT INTO %s VALUES (%s)" % (_qi(t.name), ",".join("?" * len(t.columns))),
                            [[_text(r.get(c)) if r.get(c) is not None and it in ("decimal", "date") else r.get(c)
                              for c, it in t.columns] for r in t.rows])
        # SQLite has no COMMENT ON; T1's dbconnect reads this table as the owners' comments
        con.execute("CREATE TABLE IF NOT EXISTS _derpy_comments (tbl text, col text, \"comment\" text)")
        for t in tables:
            con.execute("DELETE FROM _derpy_comments WHERE tbl = ?", (t.name,))
            con.executemany("INSERT INTO _derpy_comments VALUES (?,?,?)",
                            [(t.name, None, t.comment)] + [(t.name, c, m) for c, m in t.meanings.items() if m])
    con.close()
    return [path]


def _pg_env_and_url(url):
    """libpq URL without the password or our schema=, and an environment carrying the password. Write access."""
    u = urllib.parse.urlsplit(url)
    q = [(a, b) for a, b in urllib.parse.parse_qsl(u.query) if a.lower() not in ("schema", "password", "options", "service", "passfile")]
    pw = urllib.parse.unquote(u.password) if u.password else dict(urllib.parse.parse_qsl(u.query)).get("password")
    netloc = (u.hostname or "localhost") + (":%d" % u.port if u.port else "")
    if u.username:
        netloc = urllib.parse.quote(urllib.parse.unquote(u.username), safe="") + "@" + netloc
    env = dict(os.environ, PGCONNECT_TIMEOUT="10")
    env.pop("PGOPTIONS", None)
    if pw:
        env["PGPASSWORD"] = pw
    return urllib.parse.urlunsplit(("postgresql", netloc, u.path, urllib.parse.urlencode(q), "")), env


def write_postgres(tables, url, workdir):
    u = urllib.parse.urlsplit(url)
    schema = (urllib.parse.parse_qs(u.query).get("schema") or [""])[0]
    if not schema or schema.lower() in ("public", "pg_catalog", "information_schema") or schema.startswith("pg_"):
        raise ioc.IORefused("name a schema send_out may own (?schema=derpy_out); it never writes to public or a system schema")
    if not shutil.which("psql"):
        raise ioc.IORefused("Postgres export needs the psql command line")
    libpq, env = _pg_env_and_url(url)

    def psql(args, stdin=None):
        p = subprocess.run(["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", libpq] + args, input=stdin,
                           capture_output=True, text=True, env=env)
        if p.returncode:
            raise ioc.IORefused("Postgres refused: %s" % (p.stderr.strip().splitlines() or ["psql failed"])[-1])
        return p.stdout

    # ownership: a schema that exists must carry send_out's marker, or be empty; anything else is someone else's
    got = psql(["-At", "-c", "SELECT coalesce(obj_description(n.oid, 'pg_namespace'), '') || '|' || "
                "(SELECT count(*) FROM pg_class c WHERE c.relnamespace = n.oid) FROM pg_namespace n WHERE nspname = %s" % _lit(schema)])
    if got.strip():
        comment, count = got.strip().rsplit("|", 1)
        if comment != MARKER and int(count) > 0:
            raise ioc.IORefused("schema %s already holds tables send_out didn't write; pick a new schema" % schema)
    s = _qi(schema)
    sql = ["CREATE SCHEMA IF NOT EXISTS %s;" % s, "COMMENT ON SCHEMA %s IS %s;" % (s, _lit(MARKER))]
    for t in tables:
        rel = "%s.%s" % (s, _qi(t.name))
        pk = ", PRIMARY KEY (%s)" % ", ".join(map(_qi, t.key)) if t.key else ""
        sql.append("DROP TABLE IF EXISTS %s;" % rel)
        sql.append("CREATE TABLE %s (%s%s);" % (rel, ", ".join("%s %s" % (_qi(c), SQL_TYPE[it]) for c, it in t.columns), pk))
        if t.comment:
            sql.append("COMMENT ON TABLE %s IS %s;" % (rel, _lit(t.comment)))
        for c, m in t.meanings.items():
            if m:
                sql.append("COMMENT ON COLUMN %s.%s IS %s;" % (rel, _qi(c), _lit(m)))
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        for r in t.rows:
            w.writerow(["\\N" if r.get(c) is None else _text(r.get(c)) for c in t.names])
        sql.append("COPY %s FROM STDIN WITH (FORMAT csv, NULL '\\N');" % rel)
        sql.append(buf.getvalue() + "\\.")
    script = os.path.join(workdir, "send_out_postgres.sql")
    with open(script, "w") as f:
        f.write("\n".join(sql) + "\n")
    psql(["-1", "-f", script])        # one transaction: all tables or none
    os.remove(script)                 # it held the data; the receipt holds its hash instead
    return []


def write_singer(tables, path):
    f = sys.stdout if path in ("", "-") else open(path, "w")
    jt = {"int64": {"type": ["integer", "null"]}, "decimal": {"type": ["number", "null"]},
          "date": {"type": ["string", "null"], "format": "date"}, "string": {"type": ["string", "null"]}}
    try:
        for t in tables:
            props = {c: dict(jt[it], **({"description": t.meanings[c]} if t.meanings.get(c) else {})) for c, it in t.columns}
            f.write(json.dumps({"type": "SCHEMA", "stream": t.name, "schema": {"type": "object", "properties": props},
                                "key_properties": t.key}) + "\n")
            for r in t.rows:
                rec = {}
                for c, it in t.columns:
                    v = r.get(c)
                    rec[c] = None if v is None else (v if it in ("int64", "decimal") else _text(v))
                f.write(ioc.dumps_exact({"type": "RECORD", "stream": t.name, "record": rec}) + "\n")
        f.write(json.dumps({"type": "STATE", "value": {"derpybase": {"tables": [t.name for t in tables]}}}) + "\n")
    finally:
        if f is not sys.stdout:
            f.close()
    return [] if f is sys.stdout else [path]


# ------------------------------------------------------------------------------------------------ read back

def readback(tables, target, kind):
    """The check numbers as the target itself reports them."""
    got = {}
    if kind in ("csv", "jsonl", "parquet", "arrow"):
        import readers
        ext = {"csv": ".csv", "jsonl": ".jsonl", "parquet": ".parquet", "arrow": ".arrow"}[kind]
        for t in tables:
            _u, streams = readers.open_source(os.path.join(target, t.name + ext))
            got[t.name] = checks_from_rows(t, streams[0].rows)
    elif kind == "xlsx":
        import readers
        streams = {s.name: s for s in readers.read_xlsx(target)}
        for t in tables:
            got[t.name] = checks_from_rows(t, streams[t.name[:31]].rows)
    elif kind == "singer":
        import readers
        streams = {s.name: s for s in readers.read_singer(target)}
        for t in tables:
            got[t.name] = checks_from_rows(t, streams[t.name].rows)
    elif kind in ("sqlite", "postgres"):
        import dbconnect as dbc
        db = dbc.connect(target)
        for t in tables:
            parts = ["count(*) AS n"] + ["count(%s) AS %s" % (dbc.qi(c), dbc.qi("nb_" + c)) for c in t.names]
            parts += ["sum(%s) AS %s" % (dbc.qi(c), dbc.qi("s_" + c)) for c, it in t.columns if it in ("int64", "decimal")]
            r = db.query("SELECT %s FROM %s" % (", ".join(parts), db.rel(t.name)))[0]
            got[t.name] = {"rows": int(r["n"]), "non_blank": {c: int(r["nb_" + c]) for c in t.names},
                           "sums": {c: str(decimal.Decimal(str(r["s_" + c] if r["s_" + c] not in (None, "") else 0)).normalize())
                                    for c, it in t.columns if it in ("int64", "decimal")}}
    return got


# ------------------------------------------------------------------------------------------------ run

def target_kind(target):
    if target.startswith(("postgres://", "postgresql://")):
        return "postgres", target
    if target.startswith("sqlite:///"):
        return "sqlite", target
    if ":" in target:
        kind, rest = target.split(":", 1)
        if kind in ("csv", "jsonl", "parquet", "arrow", "xlsx", "singer", "dlt"):
            return kind, rest
    raise ioc.IORefused("no writer for %r (csv:, jsonl:, parquet:, arrow:, xlsx:, sqlite:///, postgresql://, singer:, dlt:)" % target)


CONNECTOR = {"csv": ["csv-stdlib", "csvw"], "jsonl": ["jsonl-stdlib"], "parquet": ["arrow-pyarrow"], "arrow": ["arrow-pyarrow"],
             "xlsx": ["xlsx-openpyxl"], "sqlite": ["sqlite-stdlib"], "postgres": ["postgres-psql"], "singer": ["singer-protocol"],
             "dlt": ["dlt"]}


def send(store_path, target, shape="wide", as_of=None, approved_only=False, kinds=None, out=None):
    conn = ioc.open_store(store_path)
    kind, where = target_kind(target)
    tables = select(conn, shape, as_of, approved_only, kinds)
    expected = {t.name: checks(t) for t in tables}
    workdir = out or (where if kind in ("csv", "jsonl", "parquet", "arrow") else os.path.dirname(os.path.abspath(store_path)))
    os.makedirs(workdir, exist_ok=True)
    if kind == "csv":
        files = write_csv(tables, where)
    elif kind == "jsonl":
        files = write_jsonl(tables, where)
    elif kind in ("parquet", "arrow"):
        files = write_arrow(tables, where, kind)
    elif kind == "xlsx":
        files = write_xlsx(tables, where)
    elif kind == "sqlite":
        files = write_sqlite(tables, where[len("sqlite:///"):])
    elif kind == "postgres":
        files = write_postgres(tables, where, workdir)
    elif kind == "singer":
        files = write_singer(tables, where)
    else:
        import dlt_bridge
        files, got_dlt = dlt_bridge.send(tables, where)
    if kind == "dlt":
        got = got_dlt
    elif kind == "singer" and where in ("", "-"):
        got = {}
    else:
        got = readback(tables, where, kind)
    import dbconnect as dbc
    receipt = {"store": os.path.basename(store_path), "target": dbc.safe_url(target) if kind == "postgres" else target,
               "connectors": CONNECTOR[kind], "shape": shape, "as_of": as_of, "approved_only": approved_only,
               "tables": [], "files": {os.path.basename(f): ioc.sha256_file(f) for f in files}}
    ok = True
    for t in tables:
        match = same(expected[t.name], got[t.name]) if t.name in got else None
        ok = ok and match is not False
        flagged = sum(1 for r in t.rows if r.get("derpy_status")) if "derpy_status" in t.names else \
            sum(1 for r in t.rows if r.get("approval") not in (None, "approved") and not r.get("superseded_at")) if t.name == "derpy_tall" else 0
        receipt["tables"].append({"table": t.name, "rows": len(t.rows), "columns": t.names, "flagged_rows": flagged,
                                  "check_numbers": expected[t.name], "read_back": got.get(t.name),
                                  "read_back_matches": match})
    receipt["result"] = "pass" if ok else "fail"
    rpath = os.path.join(workdir, "receipt.json")
    ioc.write_json(rpath, receipt)
    if not ok:
        bad = [t["table"] for t in receipt["tables"] if t["read_back_matches"] is False]
        raise ioc.IORefused("read-back didn't match for %s (receipt: %s)" % (", ".join(bad), rpath))
    return receipt


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("store")
    ap.add_argument("target")
    ap.add_argument("--shape", choices=("wide", "tall", "both"), default="wide")
    ap.add_argument("--as-of")
    ap.add_argument("--approved-only", action="store_true")
    ap.add_argument("--kinds", help="comma-separated entity kinds (default: all)")
    ap.add_argument("--out", help="where receipt.json goes (default: the target folder, or beside the store)")
    a = ap.parse_args(argv)
    try:
        r = send(a.store, a.target, a.shape, a.as_of, a.approved_only, a.kinds.split(",") if a.kinds else None, a.out)
    except (ioc.IORefused, k.Refusal) as e:
        print("refused: %s" % e, file=sys.stderr)
        return 2
    if a.target not in ("singer:-", "singer:"):
        for t in r["tables"]:
            print("%-22s %6d rows  %3d flagged  read back: %s" % (t["table"], t["rows"], t["flagged_rows"],
                                                                 {True: "matches", False: "MISMATCH", None: "n/a"}[t["read_back_matches"]]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
