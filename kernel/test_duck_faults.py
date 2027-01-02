# SPDX-License-Identifier: Apache-2.0
"""Native crash, fault and replay controls, counted separately from portable parity."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import derpybase_mini as db
from test_derpybase_mini import dictionary_batch, row, snapshot


def connect(path=":memory:"):
    return db.connect(path, backend="duckdb")


def fail_retry(c, crash=False):
    execute = c.execute

    def inject(sql, args=()):
        if sql.startswith("UPDATE holds SET released_by"):
            raise RuntimeError("forced finalization failure")
        result = execute(sql, args)
        if crash and sql == "ROLLBACK TO unit":
            os._exit(71)  # retry intake replayed, refusal receipt not written
        return result

    with patch.object(c, "execute", inject):
        db.retry_holds(c, "retry", "2026-02-03T00:00Z", "D")


class Native(unittest.TestCase):
    def test_writer_version_refused_before_open(self):
        import duckdb
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "new.duckdb"
            for version in ("1.4.3", "1.3.0", "2.0.0", "2.0.2"):
                with self.subTest(version=version), patch.object(duckdb, "__version__", version):
                    with self.assertRaisesRegex(db.Refusal, "requires DuckDB 2[.]0[.]1.*" + version):
                        connect(path).close()
                    self.assertFalse(path.exists())

    def test_reopen_requires_kernel_catalog(self):
        import duckdb
        for ddl in ("CREATE TABLE store_rules(id INTEGER, label VARCHAR)",
                    "CREATE VIEW store_rules AS SELECT 'duck_version' AS name, '4' AS value",
                    "CREATE TABLE store_rules(name VARCHAR, value VARCHAR);"
                    "INSERT INTO store_rules VALUES ('duck_version','4'); CREATE TABLE user_orders(id INT)",
                    "CREATE TABLE store_rules(name VARCHAR PRIMARY KEY, value VARCHAR NOT NULL);"
                    "INSERT INTO store_rules VALUES ('duck_version','4'); CREATE TABLE user_orders(id INT)",
                    "DROP TABLE holds", "DROP VIEW current", "DROP SEQUENCE seq_hold_id CASCADE",
                    "ALTER TABLE store_rules ADD COLUMN extra INTEGER", "CREATE SCHEMA sales",
                    "UPDATE store_rules SET value='999' WHERE name='duck_version'"):
            with self.subTest(ddl=ddl), tempfile.TemporaryDirectory() as folder:
                path = str(Path(folder) / "foreign.db")
                if not ddl.startswith(("CREATE TABLE", "CREATE VIEW")):
                    connect(path).close()
                with duckdb.connect(path) as raw:
                    raw.execute(ddl)
                    before = raw.execute("SELECT * FROM store_rules ORDER BY 1").fetchall()
                with self.assertRaises(db.Refusal):
                    connect(path).close()
                with duckdb.connect(path, read_only=True) as raw:
                    self.assertEqual(raw.execute("SELECT * FROM store_rules ORDER BY 1").fetchall(), before)

    def test_failed_commit(self):
        import duckdb
        from unittest.mock import Mock
        c = connect()
        self.addCleanup(c.close)
        raw = c.raw
        for ended in (True, False):
            def execute(sql, *args):
                if sql == "COMMIT":
                    if ended:
                        raw.execute("ROLLBACK")
                    raise duckdb.IOException("forced commit failure")
                return raw.execute(sql, *args)

            with patch.object(c, "raw", Mock(execute=execute)):
                with self.assertRaisesRegex(duckdb.IOException, "forced commit failure"):
                    with c.write_unit():
                        c.execute("INSERT INTO store_rules VALUES ('probe', 'x')")
            self.assertFalse(c.in_transaction)
            with c.write_unit():
                self.assertIsNone(c.execute("SELECT * FROM store_rules WHERE name='probe'").fetchone())

    def test_wiki_link_order(self):
        c = connect()
        self.addCleanup(c.close)
        dictionary_batch(c)
        names = ["zeta", "alpha", "mu", "beta"]
        for i, name in enumerate(names):
            db.stage(c, name, [row(k, "edge:" + name, k, v, "test", "inferred")
                               for k, v in (("from", "term:status"), ("kind", "links"),
                                            ("to", "dest:" + name), ("rule", "test"))])
            db.admit(c, name, "2026-02-01T0%d:00Z" % i)
        page = db.wiki_pages(c)["status.md"]
        positions = [page.index("dest:" + name) for name in sorted(names)]
        self.assertEqual(positions, sorted(positions))

    def test_sharing_retry(self):
        import duckdb
        from duck_store import OPEN_CONFIG
        real = duckdb.connect
        for message in ("The file is being used by another process.", "Sharing violation",
                        "Could not set lock on file"):
            with patch.object(duckdb, "connect", side_effect=[duckdb.IOException(message), real(config=OPEN_CONFIG)]), \
                    patch("time.sleep") as sleep:
                connect().close()
                sleep.assert_called_once()

    def test_native_only(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "other.duckdb"
            sqlite3.connect(str(path)).execute("CREATE TABLE x(y)").connection.close()
            with patch("duckdb.connect") as native, self.assertRaises(db.Refusal):
                connect(str(path))
            native.assert_not_called()
            for contents in (path.read_bytes(), b"malformed file"):
                path.write_bytes(contents)
                with self.assertRaises(db.Refusal):
                    connect(str(path)).close()
                self.assertEqual(path.read_bytes(), contents)
        c = connect()
        self.assertEqual(c.execute("SELECT current_setting('autoload_known_extensions'), "
                                   "current_setting('autoinstall_known_extensions')").fetchone(), (False, False))
        c.close()

    def test_foreign_catalog_stays_unchanged(self):
        import duckdb
        cases = ("CREATE TABLE orders(id INTEGER)",
                 "CREATE SCHEMA sales; CREATE TABLE sales.orders AS SELECT 7 AS id",
                 "CREATE SCHEMA sales", "CREATE SEQUENCE counter",
                 "CREATE VIEW summary AS SELECT 1 AS n",
                 "CREATE TYPE color AS ENUM ('red', 'blue')",
                 "CREATE MACRO twice(x) AS x + x")
        for ddl in cases:
            with self.subTest(ddl=ddl), tempfile.TemporaryDirectory() as folder:
                path = str(Path(folder) / "other.duckdb")
                with duckdb.connect(path) as raw:
                    raw.execute(ddl)
                with self.assertRaises(db.Refusal):
                    connect(path).close()
                with duckdb.connect(path, read_only=True) as raw:
                    self.assertEqual(raw.execute("SHOW TABLES").fetchall(),
                                     [("orders",)] if ddl.startswith("CREATE TABLE") else
                                     [("summary",)] if ddl.startswith("CREATE VIEW") else [])
                    self.assertEqual(raw.execute("SELECT sequence_name FROM duckdb_sequences()").fetchall(),
                                     [("counter",)] if ddl.startswith("CREATE SEQUENCE") else [])
                    if "sales.orders" in ddl:
                        self.assertEqual(raw.execute("SELECT * FROM sales.orders").fetchall(), [(7,)])

    def test_retry_evidence_commits_together(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "retry.duckdb")
            c = connect(path)
            dictionary_batch(c)
            db.stage(c, "h", [row("1", "cust:a", "status", "PAUSED")])
            db.admit(c, "h", "2026-02-01T00:00Z")
            db.stage(c, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
            db.admit(c, "d", "2026-02-01T01:00Z")
            db.decide(c, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-02T00:00Z", effect="release")
            before = snapshot(c)
            c.close()
            worker = subprocess.run([sys.executable, __file__, "--crash", path], timeout=30)
            self.assertEqual(worker.returncode, 71)
            c = connect(path)
            self.assertEqual(snapshot(c), before)
            query = "SELECT COUNT(*) FROM intake WHERE batch_id='retry'"
            self.assertEqual(c.execute(query).fetchone(), (0,))
            self.assertFalse(db.receipts(c, "run:retry"))
            with self.assertRaisesRegex(RuntimeError, "forced finalization"):
                fail_retry(c)
            c.close()
            c = connect(path)
            self.assertEqual(snapshot(c), before)
            self.assertEqual(c.execute(query).fetchone(), (1,))
            self.assertEqual(db.receipts(c, "run:retry")[-1][1], "refuse admission unit")
            res = db.retry_holds(c, "retry-next", "2026-02-03T00:00Z", "D")
            self.assertEqual(res["released"], 1)
            c.close()

    def test_mid_approval(self):
        c = connect()
        dictionary_batch(c)
        db.stage(c, "p", [row(str(i), "cust:a", attr, value, "ai", "inferred")
                          for i, (attr, value) in enumerate([("status", "OPEN"), ("customer_name", "A")])])
        db.admit(c, "p", "2026-02-01T00:00Z")
        before = snapshot(c)
        execute = c.execute

        def fault(sql, args=()):
            result = execute(sql, args)
            if sql.startswith("UPDATE store SET superseded_at"):
                raise RuntimeError("forced approval failure")
            return result

        with patch.object(c, "execute", fault), self.assertRaisesRegex(RuntimeError, "forced approval"):
            db.approve(c, "cust:a", "owner", "D", "2026-02-02T00:00Z")
        self.assertEqual(snapshot(c), before)
        db.approve(c, "cust:a", "owner", "D", "2026-02-02T00:00Z")
        self.assertEqual(c.execute("SELECT count(*) FROM current WHERE approved_by='D'").fetchone(), (2,))
        c.close()

    def test_replay(self):
        import duckdb
        original = connect()
        dictionary_batch(original)
        digest = "SELECT input_hash FROM admitted_batches WHERE batch_id='dict-1'"
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "reverse.parquet")
            original.raw.sql("SELECT * FROM intake ORDER BY row_id DESC").write_parquet(path)
            scan = duckdb.read_parquet(path)
            rows = [dict(zip(scan.columns, r)) for r in scan.fetchall()]
        self.assertGreater(rows[0]["row_id"], rows[-1]["row_id"])
        for backend in ("sqlite", "duckdb"):
            c = db.connect(backend=backend)
            for invalid in ([], ["bad"], rows + rows[:1]):
                with self.assertRaises(db.Refusal):
                    db.stage_replay(c, "dict-1", invalid)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM intake").fetchone(), (0,))
            db.stage_replay(c, "dict-1", rows)
            db.admit(c, "dict-1", "2026-01-01T00:00Z")
            self.assertEqual(c.execute(digest).fetchone(), original.execute(digest).fetchone())
            c.close()
        original.close()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--crash"]:
        fail_retry(connect(sys.argv[2]), crash=True)
    else:
        unittest.main()
