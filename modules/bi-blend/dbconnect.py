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
import json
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
                    r"vacuum|analyze|attach|detach|pragma|reindex|set|reset|lock|comment|refresh|cluster|listen|notify|"
                    r"prepare|execute|deallocate|begin|commit|rollback|savepoint|release|start|load|import|discard)\b", re.I)
# functions that change settings, read the server's files, or reach other servers, even inside a SELECT
_DENY_FN = re.compile(r"\b(set_config|pg_read_file|pg_read_binary_file|pg_ls_dir|pg_stat_file|dblink\w*|lo_\w+|"
                      r"pg_terminate_backend|pg_cancel_backend|pg_reload_conf|pg_rotate_logfile|pg_sleep\w*|"
                      r"nextval|setval|pg_advisory\w*|query_to_xml\w*|load_extension|readfile|writefile|glob|read_blob|read_text|read_csv\w*|read_json\w*|read_parquet|duckdb_secrets|fts\d)\s*\(", re.I)


def _bare(sql, sqlite):
    """One left-to-right pass: string literals, quoted identifiers and comments removed, in the order the database
    reads them. Refuses what this simple reader can't follow safely: dollar quoting, E'' strings, backslashes."""
    out, i, n = [], 0, len(sql)
    while i < n:
        ch = sql[i]
        if ch == "\\" or ch == "$":
            raise ReadOnlyRefused("dollar quotes and backslashes aren't sent: %r" % sql[:60])
        if ch in "eE" and i + 1 < n and sql[i + 1] == "'" and (i == 0 or not (sql[i - 1].isalnum() or sql[i - 1] == "_")):
            raise ReadOnlyRefused("E'' strings aren't sent: %r" % sql[:60])
        if ch in ("'", '"') or (sqlite and ch in "[`"):
            end = "]" if ch == "[" else ch
            j = i + 1
            while True:
                k = sql.find(end, j)
                if k < 0:
                    raise ReadOnlyRefused("unterminated quote: %r" % sql[:60])
                if ch != "[" and k + 1 < n and sql[k + 1] == ch:
                    j = k + 2
                    continue
                break
            # Preserve only reserved names so guard can check for a call after comments.
            ident = sql[i+1:k]
            if ch != "'" and _DENY_FN.fullmatch(ident + "("):
                out.append(" " + ident + " ")
            else:
                out.append(" '' " if ch == "'" else ' "" ')
            i = k + 1
        elif sql.startswith("--", i):
            k = sql.find("\n", i)
            i = n if k < 0 else k + 1
            out.append(" ")
        elif sql.startswith("/*", i):
            k = sql.find("*/", i + 2)
            if k < 0:
                raise ReadOnlyRefused("unterminated comment: %r" % sql[:60])
            if "/*" in sql[i+2:k]:
                raise ReadOnlyRefused("nested comments differ by dialect")
            i = k + 2
            out.append(" ")
        else:
            out.append(ch)
            i += 1
    return "".join(out).strip()


def guard(sql, *, sqlite=True):
    """One read-only statement: starts with SELECT or WITH, no second statement, no write keyword or risky function
    outside quotes. A lock against the module's own mistakes; the database's read-only session is the second lock, and
    a SELECT-only role (README) is the one that holds whatever this misses."""
    bare = _bare(sql, sqlite)
    bare = bare[:-1].rstrip() if bare.endswith(";") else bare
    if not re.match(r"(?is)^(select|with)\b", bare):
        raise ReadOnlyRefused("only SELECT or WITH is sent: %r" % sql[:60])
    if ";" in bare:
        raise ReadOnlyRefused("one statement at a time: %r" % sql[:60])
    hit = _WRITE.search(bare) or _DENY_FN.search(bare)
    if hit:
        raise ReadOnlyRefused("%r could change the database or reach past it" % hit.group(1).upper())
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
        if any(k.lower() in ("options", "service", "servicefile", "passfile") for k in q):
            raise ValueError("options, service and passfile aren't accepted in the URL: they could turn the read-only session off")
        self.schema = (q.pop("schema", ["public"]) or ["public"])[0]
        self.sslmode = (q.get("sslmode") or [""])[0]
        self.host, self.port, self.db = u.hostname or "localhost", u.port or 5432, u.path.lstrip("/") or "postgres"
        user = urllib.parse.unquote(u.username) if u.username else (q.pop("user", [None]) or [None])[0]
        pw = urllib.parse.unquote(u.password) if u.password else None
        pw = (q.pop("password", [None]) or [None])[0] or pw
        self.user, self._password = user, pw
        netloc = ("[%s]" % self.host if ":" in self.host else self.host) + (":%d" % u.port if u.port else "")
        if user:
            netloc = urllib.parse.quote(user, safe="") + "@" + netloc
        # the password never goes on a command line or into a written URL: it travels in PGPASSWORD only
        self._libpq = urllib.parse.urlunsplit((u.scheme, netloc, u.path, urllib.parse.urlencode(q, doseq=True), ""))
        self.driver, self._con = None, None
        try:
            import psycopg  # noqa: F401  (optional)
            self.driver = "psycopg"
        except ImportError:
            if not shutil.which("psql"):
                raise RuntimeError("Postgres needs psycopg or the psql command line")
            self.driver = "psql"

    @property
    def con(self):
        """Opened on first use, so building the adapter never touches the network (same as the psql path)."""
        if self._con is None:
            import psycopg
            try:
                self._con = psycopg.connect(self._libpq, password=self._password,
                                            options="-c default_transaction_read_only=on", autocommit=True, connect_timeout=10)
            except psycopg.Error as e:
                raise RuntimeError(str(e).strip().splitlines()[0] if str(e).strip() else "connection failed") from None
        return self._con

    def _env(self):
        env = dict(os.environ, PGOPTIONS="-c default_transaction_read_only=on", PGCONNECT_TIMEOUT="10")
        if self._password:
            env["PGPASSWORD"] = self._password
        return env

    def _run(self, sql):
        if self.driver == "psycopg":
            import psycopg
            try:
                with self.con.cursor() as cur:
                    cur.execute(sql)
                    if cur.description is None:
                        return []
                    cols = [d.name for d in cur.description]
                    return [dict(zip(cols, r)) for r in cur.fetchall()]
            except psycopg.Error as e:   # one error type for callers, whichever driver ran
                raise RuntimeError(str(e).strip().splitlines()[0] if str(e).strip() else "query failed") from None
        p = subprocess.run(["psql", "-X", "-q", "--csv", "-v", "ON_ERROR_STOP=1", "-d", self._libpq, "-c", sql],
                           capture_output=True, text=True, env=self._env())
        if p.returncode:
            raise RuntimeError(p.stderr.strip().splitlines()[-1] if p.stderr.strip() else "psql failed")
        return list(csv.DictReader(io.StringIO(p.stdout)))

    def query(self, sql):
        return self._run(guard(sql, sqlite=False))

    def _raw(self, sql):          # for the test that proves the server itself refuses writes
        return self._run(sql)

    def rel(self, table):
        return "%s.%s" % (qi(self.schema), qi(table))

    def facts(self):
        """What a Tableau connection needs, minus credentials: the username is left for Tableau to ask."""
        return {"kind": "postgres", "server": self.host, "port": self.port, "dbname": self.db, "schema": self.schema,
                "sslmode": self.sslmode}


class DuckDB:
    """A DuckDB file, read-only. Its catalog comes from sql/duckdb/*.sql like every other dialect's."""
    dialect = "duckdb"

    def __init__(self, path):
        import duckdb   # optional: registry row duckdb-files
        self.path = os.path.abspath(path)
        if not os.path.exists(self.path):
            raise FileNotFoundError(self.path)
        self.schema = "main"
        self.con = duckdb.connect(self.path, read_only=True)

    def query(self, sql):
        cur = self.con.execute(guard(sql, sqlite=False))
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def rel(self, table):
        return qi(table)

    def facts(self):
        return {"kind": "duckdb", "file": os.path.basename(self.path)}

    def close(self):
        if getattr(self, "con", None) is not None:
            try:
                self.con.close()
            finally:
                self.con = None

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass


def connect(url):
    if url.startswith("sqlite:///"):
        return SQLite(url[len("sqlite:///"):])
    if url.startswith(("postgres://", "postgresql://")):
        return Postgres(url)
    if url.startswith("duckdb:///"):
        return DuckDB(url[len("duckdb:///"):])
    raise ValueError("no adapter for %r (sqlite:/// and postgresql:// are built in)" % safe_url(url))


_SECRET_KEYS = {"user", "password", "passfile", "sslpassword", "sslkey", "sslcert", "sslrootcert", "options", "service", "servicefile", "pgpassfile"}


def safe_url(url):
    """The URL with username, password and other credential settings removed, from the user-info part and the query
    string alike: the only form of it that is ever written down."""
    try:
        u = urllib.parse.urlsplit(url)
        host = u.hostname or ""
        netloc = ("[%s]" % host if ":" in host else host) + (":%d" % u.port if u.port else "")
    except ValueError:
        return "[invalid database URL]"
    q = [(k, v) for k, v in urllib.parse.parse_qsl(u.query) if k.lower() not in _SECRET_KEYS]
    query = urllib.parse.urlencode(q)
    if u.scheme in ("sqlite", "duckdb") and not netloc and url.startswith(u.scheme + ":///"):
        return u.scheme + "://" + u.path + ("?" + query if query else "")
    return urllib.parse.urlunsplit((u.scheme, netloc, u.path, query, ""))


# ------------------------------------------------------------------------------------------------ catalog

def _norm_type(t):
    """A database type -> the interchange model's datatype (bi_roundtrip.DATATYPES). Anything not recognized exactly
    (arrays, intervals, ranges, geometry, money, json) is a string, so it's never summed or compared as a number."""
    t = re.sub(r"\s+", " ", (t or "").lower().strip())
    if t.endswith("[]"):
        return "string"
    base = re.sub(r"\(.*\)", "", t).strip()
    if base in ("bool", "boolean"):
        return "boolean"
    if re.fullmatch(r"timestamp( (with|without) time zone)?|timestamptz|datetime|datetime2|smalldatetime", base):
        return "datetime"
    if base == "date":
        return "date"
    if base in ("smallint", "integer", "int", "bigint", "int2", "int4", "int8", "tinyint", "mediumint", "serial",
                "bigserial", "smallserial", "utinyint", "usmallint", "uinteger"):
        return "int64"
    if base in ("numeric", "decimal", "number", "ubigint", "hugeint", "uhugeint"):
        return "decimal"
    if base in ("real", "double precision", "double", "float", "float4", "float8"):
        return "double"
    return "string"


SQL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sql")


def catalog_sql(dialect, purpose, schema=None):
    """The catalog query for one dialect and purpose, from sql/queries.csv and its .sql file. :schema becomes the
    schema name as a literal. A new dialect is three .sql files and three rows that return the same columns."""
    with open(os.path.join(SQL_DIR, "queries.csv"), encoding="utf-8", newline="") as f:
        row = next((r for r in csv.DictReader(f) if r["dialect"] == dialect and r["purpose"] == purpose), None)
    if row is None:
        raise RuntimeError("no %s query for %s in sql/queries.csv" % (purpose, dialect))
    with open(os.path.join(SQL_DIR, row["file"]), encoding="utf-8") as f:
        sql = f.read().strip()
    return sql.replace(":schema", lit(schema)) if schema is not None else sql


def catalog(db):
    """{"database": facts, "tables": [{"name", "comment", "columns": [{"name", "native", "datatype", "nullable",
    "comment"}], "primary_key": [...], "foreign_keys": [{"columns", "ref_table", "ref_columns", "name"}]}]}
    Every dialect answers the same three queries (sql/queries.csv): relations, columns and constraints."""
    schema = None if db.dialect == "sqlite" else db.schema
    rels, cols, cons = (db.query(catalog_sql(db.dialect, p, schema)) for p in ("relations", "columns", "constraints"))
    def names(value):
        return json.loads(value) if db.dialect in ("sqlite", "duckdb") else value.split(",")

    primary = {k["tbl"].casefold(): names(k["cols"]) for k in cons if k["kind"] == "p"}
    tables = []
    for r in rels:
        t = {"name": r["name"], "comment": r["comment"] or None, "columns": [], "primary_key": [], "foreign_keys": []}
        for c in cols:
            if c["tbl"] == r["name"]:
                nn = c["nn"] in (True, 1, "1", "t", "true")
                t["columns"].append({"name": c["col"], "native": c["native"], "datatype": _norm_type(c["native"]),
                                     "nullable": not nn, "comment": c["comment"] or None})
        for k in cons:
            if k["tbl"] != r["name"]:
                continue
            if k["kind"] == "p":
                t["primary_key"] = names(k["cols"])
            else:
                refs = names(k["ref_cols"]) if k["ref_cols"] else []
                if not refs or all(x is None for x in refs):
                    refs = primary.get(k["ref_table"].casefold(), [])
                    if len(refs) != len(names(k["cols"])):
                        raise ValueError("cannot resolve implicit key for " + k["name"])
                t["foreign_keys"].append({"columns": names(k["cols"]), "ref_table": k["ref_table"],
                                          "ref_columns": refs, "name": k["name"]})
        tables.append(t)
    # SQLite has no COMMENT ON; a table named _derpy_comments (tbl, col, comment) stands in for it, if present
    if db.dialect in ("sqlite", "duckdb") and any(t["name"] == "_derpy_comments" and
            {"tbl", "col", "comment"} <= {c["name"] for c in t["columns"]} for t in tables):
        tables = [t for t in tables if t["name"] != "_derpy_comments"]
        for r in db.query('SELECT tbl, col, "comment" FROM ' + db.rel("_derpy_comments")):
            for t in tables:
                if t["name"] == r["tbl"]:
                    if not r["col"]:
                        t["comment"] = r["comment"]
                    for c in t["columns"]:
                        if c["name"] == r["col"]:
                            c["comment"] = r["comment"]
    return {"database": db.facts(), "tables": tables}


# ------------------------------------------------------------------------------------------------ profile

NUMERIC = ("int64", "double", "decimal")


IDENT = re.compile(r"(^|_)(id|key|ssn|mrn|npi|email|phone|name|dob|birth_?date|zip|zipcode|postal|address|street|date_of_birth)(?:_|$)", re.I)


def is_identifier(cat, t, c):
    """A key or a column that names a person or place: primary and foreign keys, a column named like another table's
    single-column key (an undeclared foreign key), and names such as *_id, mrn, npi, *_name, dob, zip, address."""
    if c in t["primary_key"] or any(c in fk["columns"] for fk in t["foreign_keys"]) or IDENT.search(c):
        return True
    return any(u["primary_key"] == [c] for u in cat["tables"] if u["name"] != t["name"])


def profile(db, cat, skip=(), small_cell=SMALL_CELL, top=TOP_VALUES, keys=False):
    """Rows in the gathering pack's shape: tbl, col, metric, v, n. Aggregates only.

    The small-cell guard covers every count, not just values: a count from 1 to small_cell-1 is written as
    metric 'suppressed' (v names what was held back, n empty). Value lists use complementary suppression: if what's
    held back adds up to fewer than small_cell rows, the smallest written values are held back too, so no single small
    count can be recovered by subtraction. A column with fewer than small_cell non-empty values gets no mean, min or
    max. Columns named in skip ('table.column' or 'table.*') are counted, never read. Identifiers (is_identifier) are
    counted, not read, unless keys=True: a live connection doesn't need them."""
    out = []

    def add(t, c, metric, v, n):
        out.append({"tbl": t, "col": c, "metric": metric, "v": "" if v is None else str(v), "n": n})

    def count(t, c, metric, n):
        n = int(n or 0)
        if 0 < n < small_cell:
            add(t, c, "suppressed", "%s (between 1 and %d)" % (metric, small_cell - 1), "")
        else:
            add(t, c, metric, "", n)
    for t in cat["tables"]:
        rel = db.rel(t["name"])
        for c in t["columns"]:
            key = "%s.%s" % (t["name"], c["name"])
            col = qi(c["name"])
            base = db.query("SELECT COUNT(*) AS n, COUNT(DISTINCT %s) AS d, SUM(CASE WHEN %s IS NULL THEN 1 ELSE 0 END) AS b FROM %s"
                            % (col, col, rel))[0]
            rows, blank = int(base["n"]), int(base["b"] or 0)
            count(t["name"], c["name"], "rows", rows)
            count(t["name"], c["name"], "distinct", base["d"])
            count(t["name"], c["name"], "blank", blank)
            if key in skip or "%s.*" % t["name"] in skip:
                add(t["name"], c["name"], "skipped", "values not read (asked)", 0)
                continue
            if is_identifier(cat, t, c["name"]) and not keys:
                add(t["name"], c["name"], "identifier", "values not read: a key or identifier", 0)
                continue
            if rows - blank < small_cell:
                add(t["name"], c["name"], "suppressed", "values (fewer than %d non-empty)" % small_cell, "")
                continue
            if c["datatype"] in NUMERIC:
                cast = "CAST(%s AS DOUBLE PRECISION)" % col if db.dialect in ("postgres", "duckdb") else "CAST(%s AS REAL)" % col
                r = db.query("SELECT MIN(%s) AS lo, MAX(%s) AS hi, AVG(%s) AS mean, SUM(CASE WHEN %s < 0 THEN 1 ELSE 0 END) AS neg FROM %s"
                             % (col, col, cast, col, rel))[0]
                # min and max are single values: written only when at least small_cell rows share them
                for metric, v in (("p0", r["lo"]), ("p1", r["hi"])):
                    if v is None:
                        continue
                    k = int(db.query("SELECT COUNT(*) AS n FROM %s WHERE %s = %s" % (rel, col, lit(v)))[0]["n"])
                    if k >= small_cell:
                        add(t["name"], c["name"], metric, v, 0)
                    else:
                        add(t["name"], c["name"], "suppressed", "%s (a value fewer than %d rows share)" % (metric, small_cell), "")
                if r["mean"] is not None:
                    add(t["name"], c["name"], "mean", round(float(r["mean"]), 6), 0)
                count(t["name"], c["name"], "negative", r["neg"])
            else:
                vals = db.query("SELECT %s AS v, COUNT(*) AS n FROM %s WHERE %s IS NOT NULL GROUP BY %s ORDER BY COUNT(*) DESC, %s LIMIT %d"
                                % (col, rel, col, col, col, top))
                keep = [v for v in vals if int(v["n"]) >= small_cell]
                rest = (rows - blank) - sum(int(v["n"]) for v in keep)     # everything not written as itself
                while keep and 0 < rest < small_cell:                      # complementary suppression
                    rest += int(keep.pop()["n"])
                for v in keep:
                    add(t["name"], c["name"], "value", v["v"], int(v["n"]))
                if rest:
                    add(t["name"], c["name"], "small_cells", "values not listed (rare, or past the top %d)" % top, "")
    for t in cat["tables"]:
        for fk in t["foreign_keys"]:
            out += relationship_profile(db, t["name"], fk["columns"][0], fk["ref_table"], fk["ref_columns"][0], small_cell)
    return out


def _guarded(n, small_cell=SMALL_CELL):
    """A count as it may be written: exact at 0 or small_cell and above, else a phrase."""
    n = int(n)
    return str(n) if n == 0 or n >= small_cell else "fewer than %d" % small_cell


def orphans(db, ft, fc, tt, tc):
    """Rows of ft whose fc has no match in tt.tc (NULLs aren't orphans)."""
    return int(db.query("SELECT COUNT(*) AS n FROM %s f WHERE f.%s IS NOT NULL AND NOT EXISTS (SELECT 1 FROM %s d WHERE d.%s = f.%s)"
                        % (db.rel(ft), qi(fc), db.rel(tt), qi(tc), qi(fc)))[0]["n"])


def dupkeys(db, tt, tc):
    return int(db.query("SELECT COUNT(*) - COUNT(DISTINCT %s) AS n FROM %s" % (qi(tc), db.rel(tt)))[0]["n"])


def relationship_profile(db, ft, fc, tt, tc, small_cell=SMALL_CELL):
    out = []
    for metric, n in (("orphans->%s.%s" % (tt, tc), orphans(db, ft, fc, tt, tc)), ("dupkeys@%s.%s" % (tt, tc), dupkeys(db, tt, tc))):
        if 0 < n < small_cell:
            out.append({"tbl": ft, "col": fc, "metric": "suppressed", "v": metric, "n": ""})
        else:
            out.append({"tbl": ft, "col": fc, "metric": metric, "v": "", "n": n})
    return out


def write_profile(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["tbl", "col", "metric", "v", "n"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
