# SPDX-License-Identifier: Apache-2.0
"""Experimental native DuckDB writer for the mini kernel. No SQLite data connection."""
import contextlib
import threading
import time

# Serialize complete gate calls, including the two transactions of a refusal.
_writer = threading.RLock()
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
                    self.execute("ROLLBACK")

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


def open_duck(path, schema, version, busy_ms, refusal):
    import duckdb
    deadline = time.monotonic() + busy_ms / 1000
    delay = .01
    with _writer:
        while True:
            try:
                raw = duckdb.connect(str(path), config={"threads": 1})
                break
            except duckdb.IOException as exc:
                if "lock" not in str(exc).lower() or time.monotonic() >= deadline:
                    raise
                time.sleep(delay)
                delay = min(delay * 2, .2)
        try:
            raw.execute("BEGIN")
            tables = {r[0] for r in raw.execute("SHOW TABLES").fetchall()}
            if not tables:
                for key in _ids.values():
                    raw.execute("CREATE SEQUENCE seq_" + key)
                    schema = schema.replace(key + " INTEGER PRIMARY KEY",
                                            key + " INTEGER PRIMARY KEY DEFAULT nextval('seq_" + key + "')")
                raw.execute(schema)
                raw.execute("INSERT INTO store_rules VALUES ('duck_version', ?)", [str(version)])
            elif "store_rules" not in tables or raw.execute(
                    "SELECT value FROM store_rules WHERE name='duck_version'").fetchone() != (str(version),):
                raise refusal(["unsupported DuckDB store"])
            raw.execute("COMMIT")
            return DuckStore(raw)
        except BaseException:
            raw.close()
            raise
