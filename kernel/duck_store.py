# SPDX-License-Identifier: Apache-2.0
"""Experimental native DuckDB writer for the mini kernel. No SQLite data connection."""
import contextlib
import functools
import os
import threading
import time

# Serialize complete gate calls, including the two transactions of a refusal.
_writer = threading.RLock()
OPEN_CONFIG = {"threads": 1, "autoload_known_extensions": False, "autoinstall_known_extensions": False}
_ids = {"intake": "row_id", "store": "stmt_id", "holds": "hold_id"}


class Result:
    """Detach results before a nested query can replace DuckDB's connection result."""
    def __init__(self, rows=(), lastrowid=None):
        self.rows = iter(rows)
        self.lastrowid = lastrowid

    def __iter__(self):
        return self.rows

    def fetchone(self):
        return next(self.rows, None)

    def fetchall(self):
        return list(self.rows)


class DuckStore:
    backend = "duckdb"

    def __init__(self, raw):
        self.raw = raw
        self.in_transaction = False
        self.owner = threading.get_ident()
        self.writing = False
        self.staged = []
        self.mark = None

    def close(self):
        self.raw.close()

    def commit(self):
        # As sqlite3: end an open transaction; outside one, DuckDB has already committed.
        if self.writing:
            raise RuntimeError("commit inside a gate unit")
        if self.in_transaction:
            self.execute("COMMIT")

    @contextlib.contextmanager
    def write_unit(self):
        with _writer:
            if self.writing:  # decide() inside approve/reject
                yield
                return
            if self.in_transaction:
                raise RuntimeError("DuckDB gate requires its own transaction")
            self.execute("BEGIN")
            self.writing = True
            self.receipt_complete = False
            try:
                try:
                    yield
                except Exception:
                    if self.in_transaction and self.mark is None and self.receipt_complete:
                        self.execute("COMMIT")  # a completed refusal receipt
                    raise
                self.execute("COMMIT")
            finally:
                self.writing = False
                self.staged.clear()
                self.mark = None
                if self.in_transaction:
                    import duckdb
                    try:
                        self.execute("ROLLBACK")
                    except duckdb.TransactionException as exc:
                        # A failed COMMIT can already have ended the transaction.
                        if "no transaction is active" not in str(exc).lower():
                            raise
                        self.in_transaction = False

    def executemany(self, sql, rows):
        for row in rows:
            self.execute(sql, row)
        if sql.startswith("INSERT INTO receipts ") and self.mark is None:
            self.receipt_complete = True

    def execute(self, sql, args=()):
        if threading.get_ident() != self.owner:
            raise RuntimeError("open one DuckStore per thread")
        if sql in ("BEGIN", "COMMIT", "ROLLBACK"):
            self.raw.execute(sql)
            self.in_transaction = sql == "BEGIN"
            return Result()
        if sql.startswith("SAVEPOINT "):
            if self.mark is not None:
                raise RuntimeError("nested units are unsupported")
            self.mark = (sql.split()[-1], len(self.staged))
            return Result()
        if sql.startswith(("RELEASE ", "ROLLBACK TO ")):
            if self.mark is None or self.mark[0] != sql.split()[-1]:
                raise RuntimeError("wrong admission unit")
            if sql.startswith("ROLLBACK"):
                # Only retry intake can precede a failed admission in a kernel call.
                # No intermediate commit. The replay and failure receipt commit together.
                self.execute("ROLLBACK")
                self.execute("BEGIN")
                del self.staged[self.mark[1]:]
                for query, params in self.staged:
                    self.raw.execute(query, params)
            else:
                self.mark = None
            return Result()
        if self.writing and sql.startswith("INSERT INTO intake "):
            self.staged.append((sql, args))
        if sql.startswith(("INSERT INTO store ", "INSERT INTO holds ")):
            key = _ids[sql.split()[2]]
            return Result(lastrowid=self.raw.execute(sql + " RETURNING " + key, args).fetchone()[0])
        return Result(self.raw.execute(sql, args).fetchall())


def _create(raw, schema):
    raw.execute("CREATE SEQUENCE seq_row_id")
    raw.execute("CREATE SEQUENCE seq_stmt_id")
    raw.execute("CREATE SEQUENCE seq_hold_id")
    for key in _ids.values():
        schema = schema.replace(key + " INTEGER PRIMARY KEY",
                                key + " INTEGER PRIMARY KEY DEFAULT nextval('seq_" + key + "')")
    raw.execute(schema)


def _catalog(raw):
    # Compare engine-rendered definitions, excluding mutable sequence counters.
    return frozenset(raw.execute("""
        SELECT 'table', schema_name, table_name, sql FROM duckdb_tables()
          WHERE database_name=current_database() AND NOT internal
        UNION ALL SELECT 'view', schema_name, view_name, sql FROM duckdb_views()
          WHERE database_name=current_database() AND NOT internal
        UNION ALL SELECT 'sequence', schema_name, sequence_name, NULL FROM duckdb_sequences()
          WHERE database_name=current_database()
        UNION ALL SELECT 'schema', schema_name, NULL, NULL FROM duckdb_schemas()
          WHERE database_name=current_database() AND NOT internal
        UNION ALL SELECT 'type', schema_name, type_name, NULL FROM duckdb_types()
          WHERE database_name=current_database() AND NOT internal
        UNION ALL SELECT 'function', schema_name, function_name, NULL FROM duckdb_functions()
          WHERE database_name=current_database() AND NOT internal
        UNION ALL SELECT 'index', schema_name, index_name, sql FROM duckdb_indexes()
          WHERE database_name=current_database()
    """).fetchall())


@functools.lru_cache(maxsize=1)
def _expected_catalog(schema):
    import duckdb
    with duckdb.connect(config=OPEN_CONFIG) as reference:
        _create(reference, schema)
        return _catalog(reference)


def open_duck(path, schema, version, busy_ms, refusal):
    import duckdb
    if duckdb.__version__ != "2.0.1":
        raise refusal([f"Experimental writer requires DuckDB 2.0.1, found {duckdb.__version__}"])
    deadline = time.monotonic() + busy_ms / 1000
    delay = .01
    with _writer:
        # DuckDB can recognize SQLite and request its scanner even with autoload off.
        if str(path) != ":memory:" and os.path.isfile(path):
            try:
                with open(path, "rb") as source:
                    if source.read(16) == b"SQLite format 3\x00":
                        raise refusal(["SQLite file supplied for a native DuckDB store"])
            except (FileNotFoundError, PermissionError):
                # A concurrent owner can deny reads on Windows. Let DuckDB arbitrate.
                pass
        while True:
            try:
                raw = duckdb.connect(str(path), config=OPEN_CONFIG)
                break
            except duckdb.Error as exc:
                message = str(exc).lower()
                busy = ("could not set lock", "conflicting lock", "being used by another process",
                        "sharing violation", "could not obtain lock")
                if not isinstance(exc, duckdb.IOException) or not any(x in message for x in busy):
                    raise refusal(["cannot open native DuckDB store", str(exc)]) from exc
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise
                time.sleep(min(delay, remaining))
                delay = min(delay * 2, .2)
        try:
            raw.execute("BEGIN")
            try:
                catalog = _catalog(raw)
                if catalog and (catalog != _expected_catalog(schema) or raw.execute(
                        "SELECT value FROM store_rules WHERE name='duck_version'").fetchall() != [(str(version),)]):
                    raise refusal(["unsupported DuckDB store"])
            except duckdb.Error as exc:
                raise refusal(["unsupported DuckDB store"]) from exc
            if not catalog:
                _create(raw, schema)
                raw.execute("INSERT INTO store_rules VALUES ('duck_version', ?)", [str(version)])
            raw.execute("COMMIT")
            return DuckStore(raw)
        except BaseException:
            raw.close()
            raise
