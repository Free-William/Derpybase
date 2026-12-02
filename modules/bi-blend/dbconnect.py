# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""dbconnect (DRAFT): read-only connections to a team's own database, for the T1 blend module (docs/19-bi-modules.md).

Two jobs, both read-only:
  catalog(db)   what exists: tables, columns, types, primary keys, foreign keys, and the comments the owners wrote.
  profile(db)   what the values look like, in the gathering pack's five columns (tbl, col, metric, v, n), so
                bi_roundtrip.ingest_profile() and synthetic_rows() read it unchanged. A value seen fewer than
                SMALL_CELL times is never written as itself (small-cell guard): only a count of how many were held back.

Adapters (standard library only):
  sqlite:///path/to/file.db       sqlite3, opened with mode=ro, so the database itself refuses writes.
  postgresql://host:port/db?schema=s
                                  psycopg if it's installed, else the psql command line (--csv). The session runs
                                  with default_transaction_read_only=on, so the server refuses writes too.

Two locks on writing, so one mistake isn't enough: query() accepts one SELECT or WITH statement and nothing else, and
the connection itself is read-only at the database. Credentials: a password may be in the URL or the environment
(PGPASSWORD, ~/.pgpass); safe_url() and connection_facts() never return it, and nothing this module writes contains it.
"""
import csv
import io
import os
import re
import shutil
import sqlite3
import subprocess
import urllib.parse

SMALL_CELL = 11      # the usual public-health suppression threshold: counts of 1 to 10 aren't shown
TOP_VALUES = 12


class ReadOnlyRefused(Exception):
    """A statement that could change the database. The module never sends one."""


_WRITE = re.compile(r"\b(insert|update|delete|merge|upsert|create|alter|drop|truncate|grant|revoke|copy|call|do|"
                    r"vacuum|analyze|attach|detach|pragma|reindex|set|reset|lock|comment|refresh|cluster|listen|notify)\b", re.I)


def guard(sql):
    """One read-only statement: starts with SELECT or WITH, no second statement, no write keyword outside quotes."""
    bare = re.sub(r"'(?:[^']|'')*'", "''", sql)            # string literals can say anything
    bare = re.sub(r'"(?:[^"]|"")*"', '""', bare)           # so can quoted identifiers
    bare = re.sub(r"--[^\n]*|/\*.*?\*/", " ", bare, flags=re.S).strip().rstrip(";").strip()
    if not re.match(r"(?is)^(select|with)\b", bare):
        raise ReadOnlyRefused("only SELECT or WITH is sent: %r" % sql[:60])
    if ";" in bare:
        raise ReadOnlyRefused("one statement at a time: %r" % sql[:60])
    hit = _WRITE.search(bare)
    if hit:
        raise ReadOnlyRefused("%r could change the database" % hit.group(1).upper())
    return sql


def qi(name):
    """Quote an identifier (both dialects use double quotes)."""
    return '"%s"' % name.replace('"', '""')


def lit(s):
    return "'%s'" % str(s).replace("'", "''")


# ------------------------------------------------------------------------------------------------ adapters

class SQLite:
    dialect = "sqlite"

    def __init__(self, path):
        self.path = os.path.abspath(path)
        if not os.path.exists(self.path):
            raise FileNotFoundError(self.path)
        self.schema = "main"
        self.con = sqlite3.connect("file:%s?mode=ro" % urllib.parse.quote(self.path), uri=True)

    def query(self, sql):
        cur = self.con.execute(guard(sql))
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def _raw(self, sql):          # for the test that proves the database itself refuses writes
        self.con.execute(sql)
        self.con.commit()

    def __del__(self):
        con = getattr(self, "con", None)
        if con is not None:
            con.close()

    def rel(self, table):
        return qi(table)

    def facts(self):
        return {"kind": "sqlite", "file": os.path.basename(self.path)}


class Postgres:
    dialect = "postgres"

    def __init__(self, url):
        u = urllib.parse.urlsplit(url)
        q = urllib.parse.parse_qs(u.query)
        self.schema = (q.pop("schema", ["public"]) or ["public"])[0]
        self.host, self.port, self.db = u.hostname or "localhost", u.port or 5432, u.path.lstrip("/") or "postgres"
        self.user = urllib.parse.unquote(u.username) if u.username else None
        self._password = urllib.parse.unquote(u.password) if u.password else None
        self._libpq = urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, urllib.parse.urlencode(q, doseq=True), ""))
        self.driver = None
        try:
            import psycopg  # noqa: F401  (optional)
            self.driver = "psycopg"
            self.con = psycopg.connect(self._libpq, options="-c default_transaction_read_only=on", autocommit=True)
        except ImportError:
            if not shutil.which("psql"):
                raise RuntimeError("Postgres needs psycopg or the psql command line")
            self.driver = "psql"

    def _env(self):
        env = dict(os.environ, PGOPTIONS="-c default_transaction_read_only=on", PGCONNECT_TIMEOUT="10")
        return env

    def _run(self, sql):
        if self.driver == "psycopg":
            with self.con.cursor() as cur:
                cur.execute(sql)
                if cur.description is None:
                    return []
                cols = [d.name for d in cur.description]
                return [dict(zip(cols, r)) for r in cur.fetchall()]
        p = subprocess.run(["psql", "-X", "-q", "--csv", "-v", "ON_ERROR_STOP=1", "-d", self._libpq, "-c", sql],
                           capture_output=True, text=True, env=self._env())
        if p.returncode:
            raise RuntimeError(p.stderr.strip().splitlines()[-1] if p.stderr.strip() else "psql failed")
        return list(csv.DictReader(io.StringIO(p.stdout)))

    def query(self, sql):
        return self._run(guard(sql))

    def _raw(self, sql):          # for the test that proves the server itself refuses writes
        return self._run(sql)

    def rel(self, table):
        return "%s.%s" % (qi(self.schema), qi(table))

    def facts(self):
        """What a Tableau connection needs, minus credentials: the username is left for Tableau to ask."""
        return {"kind": "postgres", "server": self.host, "port": self.port, "dbname": self.db, "schema": self.schema}


def connect(url):
    if url.startswith("sqlite:///"):
        return SQLite(url[len("sqlite:///"):] if not url.startswith("sqlite:////") else url[len("sqlite:///"):])
    if url.startswith(("postgres://", "postgresql://")):
        return Postgres(url)
    raise ValueError("no adapter for %r (sqlite:/// and postgresql:// are built in)" % safe_url(url))


def safe_url(url):
    """The URL with any password and username removed: the only form of it that is ever written down."""
    u = urllib.parse.urlsplit(url)
    if u.scheme.startswith("sqlite"):
        return url
    host = u.hostname or ""
    netloc = host + (":%d" % u.port if u.port else "")
    return urllib.parse.urlunsplit((u.scheme, netloc, u.path, u.query, ""))


# ------------------------------------------------------------------------------------------------ catalog

def _norm_type(t):
    """A database type -> the interchange model's datatype (bi_roundtrip.DATATYPES)."""
    t = (t or "").lower()
    if re.search(r"bool", t):
        return "boolean"
    if re.search(r"timestamp|datetime", t):
        return "datetime"
    if t == "date":
        return "date"
    if re.search(r"int", t):
        return "int64"
    if re.search(r"numeric|decimal|money", t):
        return "decimal"
    if re.search(r"real|double|float", t):
        return "double"
    return "string"


def catalog(db):
    """{"database": facts, "tables": [{"name", "comment", "columns": [{"name", "native", "datatype", "nullable",
    "comment"}], "primary_key": [...], "foreign_keys": [{"columns", "ref_table", "ref_columns", "name"}]}]}"""
    tables = []
    if db.dialect == "sqlite":
        names = [r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type IN ('table','view') "
                                              "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        for n in names:
            cols = db.query("SELECT name, type, \"notnull\" AS nn, pk FROM pragma_table_info(%s) ORDER BY cid" % lit(n))
            fks = db.query("SELECT id, \"from\" AS c, \"table\" AS rt, \"to\" AS rc FROM pragma_foreign_key_list(%s) "
                           "ORDER BY id, seq" % lit(n))
            byid = {}
            for f in fks:
                g = byid.setdefault(f["id"], {"columns": [], "ref_table": f["rt"], "ref_columns": [], "name": "fk_%s_%s" % (n, f["id"])})
                g["columns"].append(f["c"])
                g["ref_columns"].append(f["rc"])
            tables.append({"name": n, "comment": None,
                           "columns": [{"name": c["name"], "native": c["type"], "datatype": _norm_type(c["type"]),
                                        "nullable": not c["nn"], "comment": None} for c in cols],
                           "primary_key": [c["name"] for c in sorted(cols, key=lambda c: c["pk"]) if c["pk"]],
                           "foreign_keys": list(byid.values())})
        # SQLite has no COMMENT ON; a table named _derpy_comments (tbl, col, comment) stands in for it, if present
        if "_derpy_comments" in names:
            tables = [t for t in tables if t["name"] != "_derpy_comments"]
            for r in db.query('SELECT tbl, col, "comment" FROM _derpy_comments'):
                for t in tables:
                    if t["name"] == r["tbl"]:
                        if not r["col"]:
                            t["comment"] = r["comment"]
                        for c in t["columns"]:
                            if c["name"] == r["col"]:
                                c["comment"] = r["comment"]
    else:
        s = lit(db.schema)
        rels = db.query("SELECT c.relname AS name, obj_description(c.oid, 'pg_class') AS \"comment\" FROM pg_class c "
                        "JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = %s AND c.relkind IN ('r','v','m','p') "
                        "ORDER BY c.relname" % s)
        cols = db.query("SELECT c.relname AS tbl, a.attname AS col, format_type(a.atttypid, a.atttypmod) AS native, "
                        "a.attnotnull AS nn, col_description(c.oid, a.attnum) AS \"comment\", a.attnum AS pos FROM pg_attribute a "
                        "JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace "
                        "WHERE n.nspname = %s AND a.attnum > 0 AND NOT a.attisdropped AND c.relkind IN ('r','v','m','p') "
                        "ORDER BY c.relname, a.attnum" % s)
        cons = db.query("SELECT con.conname AS name, con.contype AS kind, c.relname AS tbl, rc.relname AS ref_table, "
                        "(SELECT string_agg(a.attname, ',' ORDER BY k.ord) FROM unnest(con.conkey) WITH ORDINALITY k(num, ord) "
                        " JOIN pg_attribute a ON a.attrelid = con.conrelid AND a.attnum = k.num) AS cols, "
                        "(SELECT string_agg(a.attname, ',' ORDER BY k.ord) FROM unnest(con.confkey) WITH ORDINALITY k(num, ord) "
                        " JOIN pg_attribute a ON a.attrelid = con.confrelid AND a.attnum = k.num) AS ref_cols "
                        "FROM pg_constraint con JOIN pg_class c ON c.oid = con.conrelid JOIN pg_namespace n ON n.oid = c.relnamespace "
                        "LEFT JOIN pg_class rc ON rc.oid = con.confrelid WHERE n.nspname = %s AND con.contype IN ('p','f') "
                        "ORDER BY con.conname" % s)
        for r in rels:
            t = {"name": r["name"], "comment": r["comment"] or None, "columns": [], "primary_key": [], "foreign_keys": []}
            for c in cols:
                if c["tbl"] == r["name"]:
                    nn = c["nn"] in (True, "t", "true")
                    t["columns"].append({"name": c["col"], "native": c["native"], "datatype": _norm_type(c["native"]),
                                         "nullable": not nn, "comment": c["comment"] or None})
            for k in cons:
                if k["tbl"] != r["name"]:
                    continue
                if k["kind"] == "p":
                    t["primary_key"] = k["cols"].split(",")
                else:
                    t["foreign_keys"].append({"columns": k["cols"].split(","), "ref_table": k["ref_table"],
                                              "ref_columns": k["ref_cols"].split(","), "name": k["name"]})
            tables.append(t)
    return {"database": db.facts(), "tables": tables}


# ------------------------------------------------------------------------------------------------ profile

NUMERIC = ("int64", "double", "decimal")


def profile(db, cat, skip=(), small_cell=SMALL_CELL, top=TOP_VALUES, keys=False):
    """Rows in the gathering pack's shape: tbl, col, metric, v, n. Aggregates only. Columns named in skip
    ('table.column' or 'table.*') are counted, never read for values. Keys and identifiers (primary and foreign keys,
    and names like *_id, *_key, mrn, npi, email) are counted, not read, unless keys=True: a live connection doesn't
    need them, and an identifier beside its count says something about a person."""
    out = []

    def add(t, c, metric, v, n):
        out.append({"tbl": t, "col": c, "metric": metric, "v": "" if v is None else str(v), "n": n})
    for t in cat["tables"]:
        rel = db.rel(t["name"])
        for c in t["columns"]:
            key = "%s.%s" % (t["name"], c["name"])
            col = qi(c["name"])
            base = db.query("SELECT COUNT(*) AS n, COUNT(DISTINCT %s) AS d, SUM(CASE WHEN %s IS NULL THEN 1 ELSE 0 END) AS b FROM %s"
                            % (col, col, rel))[0]
            add(t["name"], c["name"], "rows", "", int(base["n"]))
            add(t["name"], c["name"], "distinct", "", int(base["d"]))
            add(t["name"], c["name"], "blank", "", int(base["b"] or 0))
            if key in skip or "%s.*" % t["name"] in skip:
                add(t["name"], c["name"], "skipped", "values not read (asked)", 0)
                continue
            ident = c["name"] in t["primary_key"] or any(c["name"] in fk["columns"] for fk in t["foreign_keys"]) \
                or re.search(r"(^|_)(id|key|ssn|mrn|npi|email|phone)$", c["name"], re.I)
            if ident and not keys:
                add(t["name"], c["name"], "identifier", "values not read: a key or identifier", 0)
                continue
            if c["datatype"] in NUMERIC:
                cast = "CAST(%s AS DOUBLE PRECISION)" % col if db.dialect == "postgres" else "CAST(%s AS REAL)" % col
                r = db.query("SELECT MIN(%s) AS lo, MAX(%s) AS hi, AVG(%s) AS mean, SUM(CASE WHEN %s < 0 THEN 1 ELSE 0 END) AS neg FROM %s"
                             % (col, col, cast, col, rel))[0]
                # min and max are single values: written only when at least small_cell rows share them
                for metric, v in (("p0", r["lo"]), ("p1", r["hi"])):
                    if v is None:
                        continue
                    k = int(db.query("SELECT COUNT(*) AS n FROM %s WHERE %s = %s" % (rel, col, v))[0]["n"])
                    if k >= small_cell:
                        add(t["name"], c["name"], metric, v, 0)
                    else:
                        add(t["name"], c["name"], "small_cells", metric, k)
                if r["mean"] is not None:
                    add(t["name"], c["name"], "mean", round(float(r["mean"]), 6), 0)
                add(t["name"], c["name"], "negative", "", int(r["neg"] or 0))
            else:
                vals = db.query("SELECT %s AS v, COUNT(*) AS n FROM %s WHERE %s IS NOT NULL GROUP BY %s ORDER BY COUNT(*) DESC, %s LIMIT %d"
                                % (col, rel, col, col, col, top))
                held = 0
                for v in vals:
                    if int(v["n"]) >= small_cell:
                        add(t["name"], c["name"], "value", v["v"], int(v["n"]))
                    else:
                        held += 1
                if held:
                    add(t["name"], c["name"], "small_cells", "values seen fewer than %d times" % small_cell, held)
    for t in cat["tables"]:
        for fk in t["foreign_keys"]:
            out += relationship_profile(db, t["name"], fk["columns"][0], fk["ref_table"], fk["ref_columns"][0])
    return out


def orphans(db, ft, fc, tt, tc):
    """Rows of ft whose fc has no match in tt.tc (NULLs aren't orphans)."""
    return int(db.query("SELECT COUNT(*) AS n FROM %s f WHERE f.%s IS NOT NULL AND NOT EXISTS (SELECT 1 FROM %s d WHERE d.%s = f.%s)"
                        % (db.rel(ft), qi(fc), db.rel(tt), qi(tc), qi(fc)))[0]["n"])


def dupkeys(db, tt, tc):
    return int(db.query("SELECT COUNT(*) - COUNT(DISTINCT %s) AS n FROM %s" % (qi(tc), db.rel(tt)))[0]["n"])


def relationship_profile(db, ft, fc, tt, tc):
    return [{"tbl": ft, "col": fc, "metric": "orphans->%s.%s" % (tt, tc), "v": "", "n": orphans(db, ft, fc, tt, tc)},
            {"tbl": ft, "col": fc, "metric": "dupkeys@%s.%s" % (tt, tc), "v": "", "n": dupkeys(db, tt, tc)}]


def write_profile(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["tbl", "col", "metric", "v", "n"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
