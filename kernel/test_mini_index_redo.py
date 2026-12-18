# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for Core 1B redo fork: covering indexes for _latest_time() and seamless v1/v2 -> v3 upgrade."""
import os
import sqlite3
import sys
import tempfile

import derpybase_mini as db

CHECKS = {"n": 0, "failed": []}


def check(name, cond):
    CHECKS["n"] += 1
    if not cond:
        CHECKS["failed"].append(name)
        print("FAIL", name)


def test_latest_time_uses_covering_indexes():
    conn = db.connect()
    db.stage(conn, "b0", [
        {"source_row": "t1", "entity": "term:amt", "attr": "meaning", "value": "amount", "source": "s", "origin": "supplied"},
        {"source_row": "t2", "entity": "term:amt", "attr": "type", "value": "decimal", "source": "s", "origin": "supplied"},
    ])
    db.admit(conn, "b0", "2026-01-01T00:00Z")
    db.stage(conn, "b1", [{"source_row": "r1", "entity": "c:1", "attr": "amt", "value": "10", "source": "s", "origin": "observed"}])
    db.admit(conn, "b1", "2026-01-02T00:00Z")
    db.stage(conn, "b2", [{"source_row": "r2", "entity": "c:1", "attr": "amt", "value": "20", "source": "s", "origin": "observed"}])
    db.admit(conn, "b2", "2026-01-03T00:00Z")
    plan_lines = [r[3] for r in conn.execute(
        "EXPLAIN QUERY PLAN SELECT MAX(t) FROM (SELECT MAX(learned_at) AS t FROM store UNION ALL "
        "SELECT MAX(superseded_at) FROM store WHERE superseded_at IS NOT NULL UNION ALL "
        "SELECT MAX(decided_at) FROM decisions UNION ALL SELECT MAX(learned_at) FROM admitted_batches)"
    ).fetchall()]
    for idx_name in ("store_learned", "store_superseded", "decisions_decided", "batches_learned"):
        check("_latest_time uses covering index %s" % idx_name,
              any("COVERING INDEX " + idx_name in line for line in plan_lines))
    check("_latest_time returns exact latest timestamp", db._latest_time(conn) == "2026-01-03T00:00Z")
    conn.close()


def test_v2_store_upgrades_to_v3():
    d = tempfile.mkdtemp(prefix="derpy-v2-")
    path = os.path.join(d, "store.db")
    old = sqlite3.connect(path)
    old.executescript(db.SCHEMA)
    old.execute("CREATE INDEX store_key ON store (entity, attr, valid_from) WHERE superseded_at IS NULL")
    old.execute("CREATE INDEX store_learned ON store (learned_at)")
    old.execute("PRAGMA user_version = 2")
    old.commit()
    old.close()
    c = db.connect(path)
    check("v2 file store upgrades cleanly to STORE_VERSION (3)",
          c.execute("PRAGMA user_version").fetchone()[0] == db.STORE_VERSION == 3)
    idxs = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='index'")}
    check("v2 upgrade adds store_superseded, decisions_decided, batches_learned",
          {"store_superseded", "decisions_decided", "batches_learned"} <= idxs)
    c.close()
    os.remove(path)
    os.rmdir(d)


if __name__ == "__main__":
    test_latest_time_uses_covering_indexes()
    test_v2_store_upgrades_to_v3()
    print("%d checks, %d failed" % (CHECKS["n"], len(CHECKS["failed"])))
    sys.exit(1 if CHECKS["failed"] else 0)
