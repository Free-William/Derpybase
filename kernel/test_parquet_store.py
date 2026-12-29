# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for kernel/parquet_store.py (DuckDB/Parquet switch-over part 2: store-parquet).

Verifies:
  - Rows-first contract (`kernel/rows/parquet-store.csv`) matches `derpybase_mini` SQLite schema.
  - Full-table `EXCEPT ALL` in BOTH directions against SQLite (approved rows + holds) is empty.
  - Boundary dates (valid_from, valid_to inclusive, day before/after, 1-day span, 0001-01-01,
    9999-12-31, YYYY-MM-01, leap day, timestamp anchors, open NULL ends, trimmed cross-batch
    overlap pieces, superseded rows, overtaken retried holds) match SQLite `believed()` and
    `semantic_layer.covers_day` / `covers_month` with empty `EXCEPT ALL` both ways.
  - Multi-hop carried holds (open before carry, open at each carry hop, closed after release,
    and permanently open final hop) match `semantic_layer.hold_open` with empty `EXCEPT ALL`
    both ways (never doubled, never stuck open after release).
  - Proposed and rejected rows are excluded from approved Parquet files; NULL vs '' vs '007'
    stays exact.
  - Physical sort order `(attr, entity, valid_from NULLS FIRST, learned_at, stmt_id)` holds
    across multiple row groups, and `parquet_metadata()` min/max zone maps on `attr` prune
    untouched row groups.
  - `KV_METADATA` carries meanings, types, sort order, store revision and dictionary entries
    with zero pyarrow dependency (including special characters/quotes/Unicode).
  - Case-colliding / Windows-special entity kinds (`pay_a`, `PAY_A`, `pay|x`, `CON`, `_root`),
    empty stores, atomic re-export, and fail-closed verification on file/manifest tampering,
    path traversal, stray files, and simulated verification failure.
"""
import importlib.util
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import derpybase_mini as k  # noqa: E402
import parquet_store as ps  # noqa: E402
import semantic_layer as sl  # noqa: E402

HAVE_DUCKDB = importlib.util.find_spec("duckdb") is not None


def _row(src_row, entity, attr, value, source="crm", origin="observed", vf=None, vt=None):
    return {
        "source_row": src_row, "entity": entity, "attr": attr, "value": value,
        "source": source, "origin": origin, "valid_from": vf, "valid_to": vt,
    }


def _build_rich_store(path=":memory:"):
    """Build a SQLite store exercising every tricky kernel state:
    - approved dictionary terms (including unit, allowed, blank_meaning, special chars in meaning)
    - proposed and rejected data rows beside approved rows
    - boundary dates: 0001-01-01, 2024-02-29, 2026-03-01, 2026-03-31, 1-day span, 9999-12-31, NULL ends
    - cross-batch same-source overlap producing trimmed pieces
    - superseded approved rows (two clocks)
    - raw string preservation: '' (declared blank), NULL (declared blank), '007' (leading zero), quotes/Unicode
    - multi-hop carried hold (held T2 -> carried T3 -> carried T4 -> released T5) AND an un-released carried hold
    - overtaken retried hold (held T2, superseded by newer approved value at T3, released into history at T5)
    - approved edge:* link
    - case-colliding and Windows-special entity kinds (pay_a, PAY_A, pay|x, CON)
    """
    conn = k.connect(path, real_clock=False)

    # T1: dictionary + edge
    dict_rows = [
        _row("d1", "term:status", "meaning", "Customer lifecycle status (quote 'test' & \u00e9)"),
        _row("d2", "term:status", "type", "code"),
        _row("d3", "term:status", "allowed", "ACTIVE|CLOSED"),
        _row("d4", "term:code_id", "meaning", "Raw identifier keeping leading zeros"),
        _row("d5", "term:code_id", "type", "text"),
        _row("d6", "term:code_id", "blank_meaning", "explicitly blank"),
        _row("d7", "term:amount", "meaning", "Billed amount"),
        _row("d8", "term:amount", "type", "decimal"),
        _row("d9", "term:amount", "unit", "USD"),
        _row("d10", "term:plan", "meaning", "Assigned plan tier"),
        _row("d11", "term:plan", "type", "text"),
        _row("d12", "term:flag", "meaning", "Special kind marker"),
        _row("d13", "term:flag", "type", "text"),
        _row("e1", "edge:cust-link", "from", "cust:a"),
        _row("e2", "edge:cust-link", "kind", "belongs_to"),
        _row("e3", "edge:cust-link", "to", "org:one"),
        _row("e4", "edge:cust-link", "rule", "manual link"),
    ]
    k.stage(conn, "b-dict", dict_rows)
    k.admit(conn, "b-dict", "2026-01-01T00:00Z")

    # T2: initial data + boundary spans + blanks/NULLs/'007' + proposals + holds
    b1_rows = [
        # Boundary date spans
        _row("r1", "cust:a", "plan", "EARLY", vf="0001-01-01", vt="2024-02-29"),
        _row("r2", "cust:a", "plan", "MAR-FIRST", vf="2026-02-01", vt="2026-03-01"),   # ends on YYYY-MM-01
        _row("r3", "cust:a", "plan", "ONE-DAY", vf="2026-03-15", vt="2026-03-15"),     # 1-day span
        _row("r4", "cust:a", "plan", "Q1-END", vf="2026-03-16", vt="2026-03-31"),      # inclusive end
        _row("r5", "cust:a", "plan", "FAR-FUTURE", vf="9999-12-01", vt="9999-12-31"),  # Dec 9999
        _row("r6", "cust:open", "plan", "ALWAYS", vf=None, vt=None),                   # open ends
        _row("r7", "cust:open-start", "plan", "UNTIL-MAR", vf=None, vt="2026-03-31"),
        _row("r8", "cust:open-end", "plan", "FROM-APR", vf="2026-04-01", vt=None),
        # Cross-batch overlap base span (will be trimmed in T3 -> creates pieces!)
        _row("r9", "cust:trim", "plan", "BASE", source="erp", vf="2026-01-01", vt="2026-06-30"),
        # Raw string preservation: '' vs NULL vs '007' vs spaces/quotes
        _row("r10", "cust:raw1", "code_id", "007"),
        _row("r11", "cust:raw2", "code_id", ""),
        _row("r12", "cust:raw3", "code_id", None),
        _row("r13", "cust:raw4", "code_id", "a'b\"c\\d"),
        _row("r14", "cust:a", "amount", "12.50"),
        # Proposed rows (inferred -> proposed, must NOT appear in approved Parquet)
        _row("r15", "cust:prop", "plan", "DRAFT-ONLY", origin="inferred"),
        _row("r17", "cust:rej", "plan", "TO-REJECT", origin="inferred"),
        # Holds: PAUSED (unknown code -> will be carried twice then released),
        # STILL_BAD (unknown code -> will be carried and STAY open),
        # OVER_PAUSED (unknown code -> will be overtaken by newer CLOSED before release)
        _row("r18", "cust:hold1", "status", "PAUSED", vf="2026-01-01", vt="2026-12-31"),
        _row("r19", "cust:hold2", "status", "STILL_BAD", vf="2026-01-01", vt="2026-12-31"),
        _row("r20", "cust:over", "status", "PAUSED"),
        # Case-colliding & Windows-special entity kinds
        _row("r21", "pay_a:1", "flag", "lower"),
        _row("r22", "PAY_A:1", "flag", "upper"),
        _row("r23", "pay|x:1", "flag", "pipe"),
        _row("r24", "CON:1", "flag", "win-reserved"),
    ]
    k.stage(conn, "b-1", b1_rows)
    k.admit(conn, "b-1", "2026-01-02T00:00Z")

    # T3: reject cust:rej; supersede cust:a.amount; trim cust:trim middle span; set cust:over.status=CLOSED;
    # propose cust:a.amount=99.99 in a later batch so it waits beside approved 15.00;
    # first retry of status holds (PAUSED and STILL_BAD still unknown -> carried forward!)
    k.reject(conn, "cust:rej", "steward", "D-REJ", "2026-01-03T00:00Z")
    k.stage(conn, "b-2", [
        _row("u1", "cust:a", "amount", "15.00"),                                           # supersedes 12.50
        _row("u2", "cust:trim", "plan", "MID", source="erp", vf="2026-03-01", vt="2026-04-30"),  # trims BASE into 2 pieces!
        _row("u3", "cust:over", "status", "CLOSED"),                                       # overtakes held PAUSED
    ])
    k.admit(conn, "b-2", "2026-01-03T01:00Z")
    k.stage(conn, "b-2b", [
        _row("u4", "cust:a", "amount", "99.99", origin="inferred"),                        # waits beside approved 15.00
    ])
    k.admit(conn, "b-2b", "2026-01-03T01:30Z")

    k.decide(conn, "D-TRY1", "term:status", "retry1", "first retry before domain update", "steward", "2026-01-03T02:00Z", "release")
    k.retry_holds(conn, "b-retry1", "2026-01-03T03:00Z", "D-TRY1")

    # T4: second retry while still unknown -> multi-hop carry chain!
    k.decide(conn, "D-TRY2", "term:status", "retry2", "second retry still unknown", "steward", "2026-01-04T00:00Z", "release")
    k.retry_holds(conn, "b-retry2", "2026-01-04T01:00Z", "D-TRY2")

    # T5: allow PAUSED in dictionary, then retry:
    # - cust:hold1 PAUSED releases & admits
    # - cust:over PAUSED releases into history (overtaken behind CLOSED)
    # - cust:hold2 STILL_BAD carries one more time and remains OPEN!
    k.stage(conn, "b-dict2", [_row("d3b", "term:status", "allowed", "ACTIVE|CLOSED|PAUSED")])
    k.admit(conn, "b-dict2", "2026-01-05T00:00Z")
    k.decide(conn, "D-ALLOW", "term:status", "allow PAUSED", "PAUSED added to domain", "steward", "2026-01-05T01:00Z", "release")
    k.retry_holds(conn, "b-retry3", "2026-01-05T02:00Z", "D-ALLOW")

    return conn


class ContractRowsTest(unittest.TestCase):
    """Rows-first contract checks (run even without duckdb installed)."""

    def test_rows_match_sqlite_schema_and_sort_order(self):
        conn = k.connect(":memory:", real_clock=False)
        try:
            store_cols = tuple(r[1] for r in conn.execute("PRAGMA table_info(store)").fetchall())
            holds_cols = tuple(r[1] for r in conn.execute("PRAGMA table_info(holds)").fetchall())
        finally:
            conn.close()
        self.assertEqual(ps.APPROVED_COLUMNS, store_cols)
        self.assertEqual(ps.HOLDS_COLUMNS, holds_cols)
        self.assertEqual(ps.SORT_COLUMNS, ("attr", "entity", "valid_from", "learned_at", "stmt_id"))
        self.assertEqual(ps.LOCK_SCOPE, "source_read_to_publish")
        self.assertEqual(ps.PRUNE_LOCK_FILE, ".prune.lock")
        self.assertTrue(ps.REQUIRE_VERIFIED_SOURCE_PATH)
        self.assertTrue(ps.REQUIRE_NON_EMPTY_PROBES)
        self.assertGreaterEqual(ps.DEFAULT_BOUNDARY_PROBES_CAP, 1)
        self.assertGreaterEqual(ps.DEFAULT_HOLD_PROBES_CAP, 1)


@unittest.skipUnless(HAVE_DUCKDB, "needs duckdb")
class ParquetStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="derpy-pq-store-")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_full_except_all_boundary_dates_and_carried_holds(self):
        conn = _build_rich_store()
        try:
            out_dir = os.path.join(self.tmp, "pq")
            manifest = ps.export_store(conn, out_dir)
            self.assertEqual(manifest["verified"], {
                "approved_sqlite_minus_parquet": 0,
                "approved_parquet_minus_sqlite": 0,
                "holds_sqlite_minus_parquet": 0,
                "holds_parquet_minus_sqlite": 0,
            })
            # Pending proposals and rejected rows were counted in revision metadata, never exported as approved.
            self.assertEqual(manifest["store_revision"]["pending_proposal_count"], 2)
            self.assertEqual(manifest["store_revision"]["rejected_row_count"], 1)

            boundary_probes = [
                # Historical clock before T3 trim & supersession
                ("2026-01-02T00:00Z", None),
                ("2026-01-02T00:00Z", "2026-03-15"),
                ("2026-01-02T00:00Z", "2026-03-31"),
                # Seconds-shaped query against minutes-shaped store
                ("2026-01-02T00:00:30Z", "2026-03-01"),
                # Current clock across every boundary date
                ("2026-01-05T02:00Z", None),
                ("2026-01-05T02:00Z", "0001-01-01"),
                ("2026-01-05T02:00Z", "2024-02-29"),
                ("2026-01-05T02:00Z", "2024-03-01"),
                ("2026-01-05T02:00Z", "2026-02-28"),   # trimmed piece 1 end
                ("2026-01-05T02:00Z", "2026-03-01"),   # ends on YYYY-MM-01 AND MID start
                ("2026-01-05T02:00Z", "2026-03-02"),   # day after MAR-FIRST
                ("2026-01-05T02:00Z", "2026-03-14"),   # day before 1-day span
                ("2026-01-05T02:00Z", "2026-03-15"),   # 1-day span
                ("2026-01-05T02:00Z", "2026-03-16"),   # day after 1-day span / Q1-END start
                ("2026-01-05T02:00Z", "2026-03-31"),   # inclusive valid_to
                ("2026-01-05T02:00Z", "2026-04-01"),   # day after valid_to / open-end start
                ("2026-01-05T02:00Z", "2026-04-30"),   # MID end
                ("2026-01-05T02:00Z", "2026-05-01"),   # trimmed piece 2 start
                ("2026-01-05T02:00Z", "9999-12-01"),   # Dec 9999 start
                ("2026-01-05T02:00Z", "9999-12-31"),   # Dec 9999 inclusive end
            ]
            hold_probes = [
                None,                  # now: only cust:hold2's latest hop (1 hold, never 4)
                "2026-01-01T00:00Z",   # before any holds (0)
                "2026-01-02T00:00Z",   # initial 3 holds
                "2026-01-03T03:00Z",   # after carry hop 1 (still 3, never 6)
                "2026-01-04T01:00Z",   # after carry hop 2 (still 3, never 9)
                "2026-01-05T02:00Z",   # after release of PAUSED + overtake of cust:over (only 1 STILL_BAD!)
            ]
            res = ps.verify_against_sqlite(conn, out_dir, boundary_probes=boundary_probes, hold_probes=hold_probes)
            self.assertTrue(res["ok"], res)
            self.assertEqual(res["approved"]["sqlite_minus_parquet"], 0)
            self.assertEqual(res["approved"]["parquet_minus_sqlite"], 0)
            self.assertEqual(res["holds"]["sqlite_minus_parquet"], 0)
            self.assertEqual(res["holds"]["parquet_minus_sqlite"], 0)

            # Verify exact carried-hold counts at every hop (carried holds never doubled or stuck open)
            self.assertEqual(res["hold_probes"]["2026-01-01T00:00Z"]["row_count"], 0)
            self.assertEqual(res["hold_probes"]["2026-01-02T00:00Z"]["row_count"], 3)
            self.assertEqual(res["hold_probes"]["2026-01-03T03:00Z"]["row_count"], 3)
            self.assertEqual(res["hold_probes"]["2026-01-04T01:00Z"]["row_count"], 3)
            self.assertEqual(res["hold_probes"]["2026-01-05T02:00Z"]["row_count"], 1)
            self.assertEqual(res["hold_probes"]["None"]["row_count"], 1)

            with ps.open_parquet_store(out_dir) as store:
                # Proposed & rejected rows excluded
                bad_approvals = store.con.execute(
                    "SELECT COUNT(*) FROM store_approved WHERE approval <> 'approved'"
                ).fetchone()[0]
                self.assertEqual(bad_approvals, 0)
                self.assertEqual(
                    store.con.execute("SELECT COUNT(*) FROM store_approved WHERE entity IN ('cust:prop', 'cust:rej')").fetchone()[0],
                    0,
                )
                # Raw VARCHAR values preserved exactly as SQLite stores them ('007', declared blank, quotes/backslashes)
                sq_raw = dict(conn.execute(
                    "SELECT entity, value FROM current WHERE approval = 'approved' AND attr = 'code_id'"
                ).fetchall())
                raw = dict(store.con.execute(
                    "SELECT entity, value FROM current_approved WHERE attr = 'code_id'"
                ).fetchall())
                self.assertEqual(raw, sq_raw)
                self.assertEqual(raw["cust:raw1"], "007")
                self.assertIsNone(raw["cust:raw3"])
                self.assertEqual(raw["cust:raw4"], "a'b\"c\\d")

                # Case-colliding & Windows-special kinds kept distinct
                kinds = {e["entity_kind"] for e in store.manifest["approved_files"]}
                self.assertTrue({"cust", "term", "edge", "pay_a", "PAY_A", "pay|x", "CON"}.issubset(kinds))
                flags = dict(store.con.execute("SELECT entity, value FROM current_approved WHERE attr = 'flag'").fetchall())
                self.assertEqual(flags, {"pay_a:1": "lower", "PAY_A:1": "upper", "pay|x:1": "pipe", "CON:1": "win-reserved"})

                # Belief.final matches SQLite
                b_past = store.believed("2026-01-02T00:00Z")
                b_now = store.believed("2026-01-05T02:00Z")
                self.assertTrue(b_past.final)
                self.assertFalse(b_now.final)

                # KV_METADATA carries meanings, units, allowed values, quotes & Unicode
                kv_cust = store.kv_metadata("cust")["cust"]
                self.assertEqual(kv_cust["entity_kind"], "cust")
                self.assertEqual(kv_cust["sort_order"], ["attr", "entity", "valid_from NULLS FIRST", "learned_at", "stmt_id"])
                self.assertEqual(kv_cust["dictionary"]["amount"]["unit"], "USD")
                self.assertEqual(kv_cust["dictionary"]["status"]["allowed"], "ACTIVE|CLOSED|PAUSED")
                self.assertIn("quote 'test' & \u00e9", kv_cust["dictionary"]["status"]["meaning"])
                self.assertEqual(store.holds_kv_metadata()["table"], "holds")
        finally:
            conn.close()

    def test_macros_match_semantic_layer_on_boundary_dates_and_months(self):
        conn = _build_rich_store()
        try:
            out_dir = os.path.join(self.tmp, "pq-macros")
            ps.export_store(conn, out_dir)
            with ps.open_parquet_store(out_dir) as store:
                # covers_day with both YYYY-MM-DD and timestamp anchors (day-grain slicing)
                test_days = ["0001-01-01", "2024-02-29", "2024-03-01", "2026-03-01",
                             "2026-03-15", "2026-03-31", "2026-03-31T23:59Z", "2026-04-01", "9999-12-31"]
                for d in test_days:
                    sq_sql = (
                        "SELECT stmt_id FROM store WHERE approval='approved' AND "
                        + sl.covers_day("", "?", "?") + " ORDER BY stmt_id"
                    )
                    sq_ids = [r[0] for r in conn.execute(sq_sql, (d, d)).fetchall()]
                    pq_ids = [r[0] for r in store.con.execute(
                        "SELECT stmt_id FROM store_approved WHERE covers_day(valid_from, valid_to, ?) ORDER BY stmt_id", [d]
                    ).fetchall()]
                    self.assertEqual(pq_ids, sq_ids, "covers_day mismatch on %s" % d)

                # covers_month including YYYY-MM-01 ending spans, leap Feb, and 9999-12 (NB65)
                test_months = ["0001-01-01", "2024-02-01", "2025-02-01", "2026-02-01",
                               "2026-03-01", "2026-04-01", "9999-12-01"]
                for m in test_months:
                    sq_sql = (
                        "SELECT stmt_id FROM store WHERE approval='approved' AND "
                        + sl.covers_month("", sl._qs(m)) + " ORDER BY stmt_id"
                    )
                    sq_ids = [r[0] for r in conn.execute(sq_sql).fetchall()]
                    pq_ids = [r[0] for r in store.con.execute(
                        "SELECT stmt_id FROM store_approved WHERE covers_month(valid_from, valid_to, ?) ORDER BY stmt_id", [m]
                    ).fetchall()]
                    self.assertEqual(pq_ids, sq_ids, "covers_month mismatch on %s" % m)
        finally:
            conn.close()

    def test_multi_row_group_sort_order_and_zone_map_pruning(self):
        conn = k.connect(":memory:", real_clock=False)
        try:
            attrs = ["a_alpha", "b_beta", "c_gamma", "d_delta", "e_epsilon", "f_zeta"]
            drows = []
            for i, a in enumerate(attrs):
                drows.append(_row("dm%d" % i, "term:" + a, "meaning", "Attr " + a))
                drows.append(_row("dt%d" % i, "term:" + a, "type", "text"))
            k.stage(conn, "bd", drows)
            k.admit(conn, "bd", "2026-01-01T00:00Z")

            # Insert deliberately out of sort order (reverse attrs, reverse entities, mixed NULL/dated valid_from)
            # 1050 entities x 6 attrs = 6,300 rows -> 4 row groups at DuckDB's 2048 vector granularity.
            # Admit the first 60 rows through k.admit() and bulk-load the remaining 6,240 directly into store
            # so the suite stays fast while exercising genuine multi-row-group Parquet layout & zone maps.
            admit_rows = []
            bulk_rows = []
            n = 0
            for e_idx in range(1050, 0, -1):
                for a in reversed(attrs):
                    n += 1
                    vf = None if e_idx % 3 == 0 else ("2026-01-%02d" % ((e_idx % 28) + 1))
                    if e_idx <= 10:
                        admit_rows.append(_row("r%d" % n, "item:%04d" % e_idx, a, "v%d" % n, vf=vf))
                    else:
                        bulk_rows.append((
                            "item:%04d" % e_idx, a, "v%d" % n, "crm", "observed", "approved",
                            "default-casual-v1", vf, None, "2026-01-02T00:00Z", None, None, "b1", "b1",
                        ))
            k.stage(conn, "b1", admit_rows)
            k.admit(conn, "b1", "2026-01-02T00:00Z")
            conn.executemany(
                "INSERT INTO store (entity, attr, value, source, origin, approval, approved_by, "
                "valid_from, valid_to, learned_at, superseded_at, superseded_by, came_from, admitted_in) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                bulk_rows,
            )

            out_dir = os.path.join(self.tmp, "pq-rg")
            ps.export_store(conn, out_dir, row_group_size=2048)

            with ps.open_parquet_store(out_dir) as store:
                self.assertTrue(store.verify_sort_order())
                item_rgs = [s for s in store.zone_map_stats() if s["entity_kind"] == "item"]
                self.assertGreaterEqual(len(item_rgs), 3)
                # Monotonic min/max attr zone maps prove attr-first clustering across row groups
                for i in range(1, len(item_rgs)):
                    self.assertLessEqual(item_rgs[i - 1]["attr_max"], item_rgs[i]["attr_min"])
                # Searching for a single attribute ('f_zeta') touches far fewer than all row groups via min/max stats
                matching = [s for s in item_rgs if s["attr_min"] <= "f_zeta" <= s["attr_max"]]
                self.assertLess(len(matching), len(item_rgs))
                # Verify unsorted Parquet is caught by verify_sort_order (planted-drift check)
                item_entry = next(e for e in store.manifest["approved_files"] if e["entity_kind"] == "item")
                item_path = Path(out_dir) / item_entry["path"]
                unsorted_path = Path(self.tmp) / "unsorted.parquet"
                store.con.execute(
                    "COPY (SELECT * FROM read_parquet(%s) ORDER BY stmt_id DESC) TO %s (FORMAT PARQUET)"
                    % (ps._sql_path(item_path), ps._sql_path(unsorted_path))
                )
            # Swap in the unsorted file with a matching forged manifest digest to prove verify_sort_order catches it
            mpath = Path(out_dir) / ps.MANIFEST_FILE
            bad_m = json.loads(mpath.read_text(encoding="utf-8"))
            import shutil
            shutil.copy(unsorted_path, item_path)
            for e in bad_m["approved_files"]:
                if e["entity_kind"] == "item":
                    e["byte_size"] = item_path.stat().st_size
                    e["sha256"] = ps._sha256_file(item_path)
            bad_m["manifest_digest"] = ps._manifest_digest(bad_m)
            mpath.write_text(json.dumps(bad_m), encoding="utf-8")
            with ps.open_parquet_store(out_dir) as bad_store:
                with self.assertRaises(ps.ParquetStoreError):
                    bad_store.verify_sort_order()

            # Re-export cleanly and confirm full EXCEPT ALL is empty
            ps.export_store(conn, out_dir, row_group_size=2048)
            res = ps.verify_against_sqlite(conn, out_dir)
            self.assertTrue(res["ok"], res)
        finally:
            conn.close()

    def test_empty_string_stays_distinct_from_null(self):
        """Even if a store contains literal '' alongside NULL, Parquet preserves both identically."""
        conn = k.connect(":memory:", real_clock=False)
        try:
            conn.execute(
                "INSERT INTO store (entity, attr, value, source, origin, approval, approved_by, "
                "valid_from, valid_to, learned_at, superseded_at, superseded_by, came_from, admitted_in) "
                "VALUES ('cust:e1','note','','crm','observed','approved','p',NULL,NULL,'2026-01-01T00:00Z',NULL,NULL,'b','b'),"
                "       ('cust:e2','note',NULL,'crm','observed','approved','p',NULL,NULL,'2026-01-01T00:00Z',NULL,NULL,'b','b')"
            )
            out_dir = os.path.join(self.tmp, "pq-empty-str")
            ps.export_store(conn, out_dir)
            res = ps.verify_against_sqlite(conn, out_dir)
            self.assertTrue(res["ok"], res)
            with ps.open_parquet_store(out_dir) as store:
                got = dict(store.con.execute("SELECT entity, value FROM store_approved").fetchall())
                self.assertEqual(got["cust:e1"], "")
                self.assertIsNone(got["cust:e2"])
        finally:
            conn.close()

    def test_empty_store_round_trip(self):
        conn = k.connect(":memory:", real_clock=False)
        try:
            out_dir = os.path.join(self.tmp, "pq-empty")
            manifest = ps.export_store(conn, out_dir)
            self.assertEqual(manifest["store_revision"]["approved_row_count"], 0)
            self.assertEqual(manifest["store_revision"]["holds_row_count"], 0)
            res = ps.verify_against_sqlite(conn, out_dir, boundary_probes=[("2026-01-01T00:00Z", None)])
            self.assertTrue(res["ok"], res)
            with ps.open_parquet_store(out_dir) as store:
                self.assertEqual(store.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], 0)
                self.assertEqual(store.con.execute("SELECT COUNT(*) FROM holds").fetchone()[0], 0)
                self.assertEqual(store.kv_metadata()["_empty"]["row_count"], 0)
        finally:
            conn.close()

    def test_tamper_detection_path_traversal_stray_files_and_atomic_reexport(self):
        conn = _build_rich_store()
        try:
            out_dir = os.path.join(self.tmp, "pq-sec")
            m1 = ps.export_store(conn, out_dir)

            # 1. Stray parquet file in generations/eav is NEVER read by open_parquet_store
            stray_dir = Path(out_dir) / ps.GENERATIONS_DIR / m1["generation"] / ps.EAV_DIR
            stray_file = stray_dir / "stray-unlisted.parquet"
            import shutil
            first_file = Path(out_dir) / m1["approved_files"][0]["path"]
            shutil.copy(first_file, stray_file)
            res = ps.verify_against_sqlite(conn, out_dir)
            self.assertTrue(res["ok"], "stray file leaked into store_approved")

            # 2. Tampering a Parquet file byte is refused by SHA-256 verification
            orig_bytes = first_file.read_bytes()
            tampered = bytearray(orig_bytes)
            tampered[-1] ^= 0xFF
            first_file.write_bytes(bytes(tampered))
            with self.assertRaises(ps.ParquetStoreError):
                ps.open_parquet_store(out_dir)
            first_file.write_bytes(orig_bytes)
            with ps.open_parquet_store(out_dir) as store:
                self.assertGreater(store.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], 0)

            # 3. Editing manifest.json without matching manifest_digest is refused
            mpath = Path(out_dir) / ps.MANIFEST_FILE
            orig_manifest = mpath.read_text(encoding="utf-8")
            bad_m = json.loads(orig_manifest)
            bad_m["store_revision"]["approved_row_count"] = 999999
            mpath.write_text(json.dumps(bad_m), encoding="utf-8")
            with self.assertRaises(ps.ParquetStoreError):
                ps.load_manifest(out_dir)

            # 4. Path traversal even with a forged valid manifest_digest is refused
            trav_m = json.loads(orig_manifest)
            trav_m["approved_files"][0]["path"] = "../escape.parquet"
            trav_m["manifest_digest"] = ps._manifest_digest(trav_m)
            mpath.write_text(json.dumps(trav_m), encoding="utf-8")
            with self.assertRaises(ps.ParquetStoreError):
                ps.load_manifest(out_dir)
            mpath.write_text(orig_manifest, encoding="utf-8")

            # 5. Atomic re-export updates generation, retains old generation by default for open readers,
            #    and explicit prune_generations() reclaims old unreferenced snapshots once no reader holds them.
            k.stage(conn, "b-more", [_row("m1", "cust:new", "plan", "FRESH", vf="2026-06-01")])
            k.admit(conn, "b-more", "2026-01-06T00:00Z")
            m2 = ps.export_store(conn, out_dir)
            self.assertNotEqual(m1["generation"], m2["generation"])
            self.assertTrue((Path(out_dir) / ps.GENERATIONS_DIR / m1["generation"]).exists())
            prune_res = ps.prune_generations(out_dir)
            self.assertIn(m1["generation"], prune_res["removed"])
            self.assertFalse((Path(out_dir) / ps.GENERATIONS_DIR / m1["generation"]).exists())
            self.assertTrue(ps.verify_against_sqlite(conn, out_dir)["ok"])

            # 6. Failed verification during re-export leaves the live manifest intact and cleans up staging
            orig_except = ps._except_all_counts
            try:
                ps._except_all_counts = lambda *_a, **_kw: (1, 0)
                with self.assertRaises(ps.ParquetStoreError):
                    ps.export_store(conn, out_dir)
            finally:
                ps._except_all_counts = orig_except
            # Live manifest still points to m2 and no stray failed generation or staging dir remains
            live_m = ps.load_manifest(out_dir)
            self.assertEqual(live_m["generation"], m2["generation"])
            gen_dirs = [p.name for p in (Path(out_dir) / ps.GENERATIONS_DIR).iterdir() if p.is_dir()]
            self.assertEqual(gen_dirs, [m2["generation"]])
            staging_root = Path(out_dir) / ps.STAGING_DIR
            staging_dirs = [p.name for p in staging_root.iterdir() if p.is_dir()] if staging_root.is_dir() else []
            self.assertEqual(staging_dirs, [])

            # 7. EXCEPT ALL catches a deliberate Parquet-vs-SQLite divergence (proves the gate bites!)
            k.stage(conn, "b-drift", [_row("dr1", "cust:drift", "plan", "UNEXPORTED")])
            k.admit(conn, "b-drift", "2026-01-07T00:00Z")
            drift_res = ps.verify_against_sqlite(conn, out_dir)
            self.assertFalse(drift_res["ok"])
            self.assertEqual(drift_res["approved"]["sqlite_minus_parquet"], 1)
            self.assertEqual(drift_res["approved"]["parquet_minus_sqlite"], 0)
        finally:
            conn.close()

    def test_seconds_store_conflicts_and_input_refusals(self):
        """Seconds-shaped timestamps, HOLD-CONFLICT rows, cross-source overlaps, and invalid-time refusals."""
        conn = k.connect(":memory:", real_clock=False)
        try:
            k.stage(conn, "bd", [
                _row("d1", "term:tier", "meaning", "Account tier"),
                _row("d2", "term:tier", "type", "text"),
            ])
            k.admit(conn, "bd", "2026-01-01T00:00:00Z")
            # In-batch conflict (two sources disagree) + valid row at 00:00:30Z
            k.stage(conn, "b1", [
                _row("c1", "cust:conf", "tier", "GOLD", source="crm"),
                _row("c2", "cust:conf", "tier", "SILVER", source="erp"),
                _row("v1", "cust:ov", "tier", "GOLD", source="crm", vf="2026-01-01", vt="2026-06-30"),
            ])
            k.admit(conn, "b1", "2026-01-01T00:00:30Z")
            # Cross-source overlapping period stays as TWO approved rows (never hidden)
            k.stage(conn, "b2", [
                _row("v2", "cust:ov", "tier", "PLATINUM", source="erp", vf="2026-03-01", vt="2026-09-30"),
            ])
            k.admit(conn, "b2", "2026-01-01T00:01:00Z")

            out_dir = os.path.join(self.tmp, "pq-sec-ts")
            ps.export_store(conn, out_dir)
            res = ps.verify_against_sqlite(
                conn, out_dir,
                boundary_probes=[
                    ("2026-01-01T00:00Z", "2026-04-01"),      # minutes query against seconds store -> 00:00:00Z (before b1!)
                    ("2026-01-01T00:00:30Z", "2026-04-01"),   # sees crm GOLD only
                    ("2026-01-01T00:01:00Z", "2026-04-01"),   # sees BOTH overlapping cross-source approved rows
                ],
                hold_probes=[None, "2026-01-01T00:00Z", "2026-01-01T00:00:30Z"],
            )
            self.assertTrue(res["ok"], res)
            self.assertEqual(res["hold_probes"]["2026-01-01T00:00Z"]["row_count"], 0)
            self.assertEqual(res["hold_probes"]["2026-01-01T00:00:30Z"]["row_count"], 2)

            with ps.open_parquet_store(out_dir) as store:
                # Two overlapping cross-source approved rows both remain visible on 2026-04-01
                ov = [r for r in store.believed("2026-01-01T00:01:00Z", valid_on="2026-04-01") if r[0] == "cust:ov"]
                self.assertEqual({r[2] for r in ov}, {"GOLD", "PLATINUM"})
                # Invalid timestamps and invalid calendar dates are refused
                with self.assertRaises(ps.ParquetStoreError):
                    store.believed("2026-02-30T00:00:00Z")
                with self.assertRaises(ps.ParquetStoreError):
                    store.believed("2026-01-01T00:01:00Z", valid_on="2026-02-30")
        finally:
            conn.close()

    def test_file_store_and_cli_export_verify_inspect(self):
        db_path = os.path.join(self.tmp, "store.sqlite")
        out_dir = os.path.join(self.tmp, "pq-cli")
        conn = _build_rich_store(db_path)
        conn.close()

        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ps.main(["export", "--store", db_path, "--out", out_dir]), 0)
            self.assertEqual(ps.main(["verify", "--store", db_path, "--out", out_dir]), 0)
            self.assertEqual(ps.main(["inspect", "--out", out_dir]), 0)
            self.assertEqual(ps.main(["prune", "--out", out_dir]), 0)

    def test_missing_and_invalid_sqlite_sources_fail_closed_without_creating_files(self):
        """PR 97 P1: missing/invalid SQLite inputs fail closed, create no files, and leave live manifest byte-identical."""
        conn = _build_rich_store()
        try:
            out_dir = os.path.join(self.tmp, "pq-p1")
            m_live = ps.export_store(conn, out_dir)
            mpath = Path(out_dir) / ps.MANIFEST_FILE
            live_bytes = mpath.read_bytes()
            live_approved = m_live["store_revision"]["approved_row_count"]
            live_holds = m_live["store_revision"]["holds_row_count"]
            self.assertGreater(live_approved, 0)
            self.assertGreater(live_holds, 0)

            missing_exp = Path(self.tmp) / "does-not-exist-export.db"
            missing_ver = Path(self.tmp) / "does-not-exist-verify.db"
            import io, contextlib
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(ps.main(["export", "--store", str(missing_exp), "--out", out_dir]), 2)
                self.assertEqual(ps.main(["verify", "--store", str(missing_ver), "--out", out_dir]), 2)

            self.assertFalse(missing_exp.exists(), "export must not create a missing SQLite file")
            self.assertFalse(missing_ver.exists(), "verify must not create a missing SQLite file")
            self.assertEqual(mpath.read_bytes(), live_bytes, "live manifest must stay byte-identical")

            # Also refuse non-DERPYBase SQLite files without modifying them
            bogus_db = Path(self.tmp) / "bogus.sqlite"
            bc = sqlite3.connect(str(bogus_db))
            bc.execute("CREATE TABLE other (x INTEGER)")
            bc.commit()
            bc.close()
            bogus_bytes = bogus_db.read_bytes()
            with self.assertRaises(ps.ParquetStoreError):
                ps.export_store(bogus_db, out_dir)
            with self.assertRaises(ps.ParquetStoreError):
                ps.verify_against_sqlite(bogus_db, out_dir)
            self.assertEqual(bogus_db.read_bytes(), bogus_bytes)
            self.assertEqual(mpath.read_bytes(), live_bytes)

            # Valid empty initialized SQLite file store still exports and verifies cleanly
            empty_db = Path(self.tmp) / "valid-empty.sqlite"
            ec = k.connect(str(empty_db), real_clock=False)
            ec.close()
            empty_out = Path(self.tmp) / "pq-valid-empty"
            em = ps.export_store(empty_db, empty_out)
            self.assertEqual(em["store_revision"]["approved_row_count"], 0)
            self.assertTrue(ps.verify_against_sqlite(empty_db, empty_out)["ok"])
        finally:
            conn.close()

    def test_one_shot_iterators_match_lists_in_verify_against_sqlite(self):
        """PR 97 P2: generator/iterator probe inputs produce identical non-empty verification results as lists."""
        conn = _build_rich_store()
        try:
            out_dir = os.path.join(self.tmp, "pq-p2")
            ps.export_store(conn, out_dir)
            b_list = [("2026-03-01T00:00Z", None), ("2026-01-05T02:00Z", "2026-03-15")]
            h_list = [None, "2026-01-02T00:00Z"]
            res_list = ps.verify_against_sqlite(conn, out_dir, boundary_probes=b_list, hold_probes=h_list)
            res_iter = ps.verify_against_sqlite(
                conn, out_dir,
                boundary_probes=(x for x in b_list),
                hold_probes=iter(h_list),
            )
            self.assertTrue(res_list["ok"])
            self.assertTrue(res_iter["ok"])
            self.assertEqual(len(res_iter["boundary_probes"]), len(b_list))
            self.assertEqual(len(res_iter["hold_probes"]), len(h_list))
            self.assertEqual(res_iter["boundary_probes"], res_list["boundary_probes"])
            self.assertEqual(res_iter["hold_probes"], res_list["hold_probes"])
            self.assertGreater(res_iter["boundary_probes"]["2026-03-01T00:00Z|None"]["row_count"], 0)
            self.assertEqual(res_iter["hold_probes"]["None"]["row_count"], 1)
        finally:
            conn.close()

    def test_interrupt_before_and_after_manifest_replace_preserves_live_snapshot(self):
        """PR 97 Continuity #1: KeyboardInterrupt before or after os.replace never deletes the live snapshot."""
        from unittest.mock import patch
        conn = _build_rich_store()
        try:
            real_replace = os.replace
            for when in ("before", "after"):
                out_dir = os.path.join(self.tmp, "pq-int-" + when)
                m1 = ps.export_store(conn, out_dir)
                expected_rows = m1["store_revision"]["approved_row_count"]
                with ps.open_parquet_store(out_dir) as old:
                    def hooked_replace(src, dst, _when=when):
                        if _when == "before":
                            raise KeyboardInterrupt("before replace")
                        real_replace(src, dst)
                        if _when == "after":
                            raise KeyboardInterrupt("after replace")

                    with patch.object(os, "replace", hooked_replace):
                        with self.assertRaises(KeyboardInterrupt):
                            ps.export_store(conn, out_dir)

                    with ps.open_parquet_store(out_dir) as fresh:
                        self.assertEqual(
                            fresh.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0],
                            expected_rows,
                            "fresh reader failed for interrupt=%s" % when,
                        )
                    self.assertEqual(
                        old.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0],
                        expected_rows,
                        "existing reader failed for interrupt=%s" % when,
                    )
                    # No temp manifest files left behind
                    tmps = [p.name for p in Path(out_dir).iterdir() if p.name.endswith(".tmp")]
                    self.assertEqual(tmps, [])
        finally:
            conn.close()

    def test_open_readers_survive_reexport_and_explicit_prune(self):
        """PR 97 Continuity #3: open readers survive default re-export, prune_old=True, and prune_generations until closed."""
        conn = _build_rich_store()
        try:
            out_dir = os.path.join(self.tmp, "pq-reader")
            m1 = ps.export_store(conn, out_dir)
            r1_count = m1["store_revision"]["approved_row_count"]

            old = ps.open_parquet_store(out_dir)
            try:
                k.stage(conn, "b-re", [_row("re1", "cust:reader2", "plan", "V2")])
                k.admit(conn, "b-re", "2026-01-06T00:00Z")

                # Default re-export retains m1
                m2 = ps.export_store(conn, out_dir)
                self.assertTrue((Path(out_dir) / ps.GENERATIONS_DIR / m1["generation"]).is_dir())
                self.assertEqual(old.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], r1_count)

                # Even explicit prune_old=True or prune_generations() skips pinned generation while old reader is open
                m3 = ps.export_store(conn, out_dir, prune_old=True)
                self.assertTrue((Path(out_dir) / ps.GENERATIONS_DIR / m1["generation"]).is_dir())
                self.assertEqual(old.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], r1_count)
                pr = ps.prune_generations(out_dir)
                self.assertIn(m1["generation"], pr["skipped_pinned"])
                self.assertEqual(old.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], r1_count)

                with ps.open_parquet_store(out_dir) as new:
                    self.assertEqual(new.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], r1_count + 1)
                    self.assertEqual(new.manifest["generation"], m3["generation"])
            finally:
                old.close()

            # Once old reader closes, explicit prune_generations removes m1 cleanly while m3 stays live
            pr_after = ps.prune_generations(out_dir)
            self.assertIn(m1["generation"], pr_after["removed"])
            self.assertFalse((Path(out_dir) / ps.GENERATIONS_DIR / m1["generation"]).exists())
            self.assertTrue(ps.verify_against_sqlite(conn, out_dir)["ok"])
        finally:
            conn.close()

    def test_concurrent_publishers_serialized_and_staging_excluded_from_prune(self):
        """PR 97 Continuity #2: competing publishers serialize cleanly, re-entrant same-thread fails closed, staging is never pruned."""
        import threading
        from unittest.mock import patch

        db_path = os.path.join(self.tmp, "conc.sqlite")
        conn = _build_rich_store(db_path)
        expected_rows = conn.execute("SELECT COUNT(*) FROM store WHERE approval='approved'").fetchone()[0]
        conn.close()

        # (a) Multi-threaded concurrent publishers with prune_old=True serialize without corrupting live or open readers
        out_dir = os.path.join(self.tmp, "pq-conc-threads")
        ps.export_store(db_path, out_dir)
        errors = []
        manifests = []
        barrier = threading.Barrier(3)

        def worker():
            try:
                barrier.wait(timeout=10)
                for _ in range(3):
                    manifests.append(ps.export_store(db_path, out_dir, prune_old=True))
            except BaseException as exc:
                errors.append(exc)

        with ps.open_parquet_store(out_dir) as old:
            threads = [threading.Thread(target=worker) for _ in range(3)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(timeout=60)
            self.assertEqual(errors, [])
            self.assertEqual(len(manifests), 9)
            self.assertEqual(old.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], expected_rows)
            with ps.open_parquet_store(out_dir) as fresh:
                self.assertEqual(fresh.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], expected_rows)

        # (b) Same-thread re-entrant export inside os.replace refuses cleanly (no deadlock) and leaves snapshot intact
        out_re = os.path.join(self.tmp, "pq-reentrant")
        ps.export_store(db_path, out_re)
        real_replace = os.replace
        with ps.open_parquet_store(out_re) as old:
            def nested_swap(src, dst):
                with patch.object(os, "replace", real_replace):
                    ps.export_store(db_path, out_re, prune_old=True)
                real_replace(src, dst)

            with patch.object(os, "replace", nested_swap):
                with self.assertRaises(ps.ParquetStoreError):
                    ps.export_store(db_path, out_re, prune_old=True)

            with ps.open_parquet_store(out_re) as fresh:
                self.assertEqual(fresh.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], expected_rows)
            self.assertEqual(old.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], expected_rows)

        # (c) Active staging directory is never deleted by competing prune_generations()
        stage_sentinel = Path(out_re) / ps.STAGING_DIR / "gen-in-flight"
        stage_sentinel.mkdir(parents=True, exist_ok=True)
        (stage_sentinel / "marker.txt").write_text("active", encoding="utf-8")
        ps.prune_generations(out_re)
        self.assertTrue((stage_sentinel / "marker.txt").is_file())

    def test_older_export_cannot_replace_newer_snapshot(self):
        """PR 97 Fold 2 P1: destination lock held across source read prevents a slower older export replacing a newer snapshot."""
        import threading
        from unittest.mock import patch

        db_path = os.path.join(self.tmp, "stale-race.sqlite")
        conn = _build_rich_store(db_path)
        rev_before = conn.execute("SELECT MAX(stmt_id) FROM store").fetchone()[0]
        rows_before = conn.execute("SELECT COUNT(*) FROM store WHERE approval='approved'").fetchone()[0]
        conn.close()

        # (a) Two-thread barrier after A reads rev_before: B waits until A finishes, then B reads & publishes rev_before+1
        out_dir = os.path.join(self.tmp, "pq-stale-threads")
        orig_snapshot = ps._snapshot_sqlite
        a_read_done = threading.Event()
        release_a = threading.Event()
        b_done = threading.Event()
        a_tid_box = []
        results = {}
        errors = []

        def paused_snapshot(c):
            snap = orig_snapshot(c)
            if a_tid_box and threading.get_ident() == a_tid_box[0]:
                a_read_done.set()
                release_a.wait(timeout=10)
            return snap

        def run_a():
            a_tid_box.append(threading.get_ident())
            try:
                results["A"] = ps.export_store(db_path, out_dir)
            except BaseException as exc:
                errors.append(("A", exc))

        def run_b():
            try:
                results["B"] = ps.export_store(db_path, out_dir)
            except BaseException as exc:
                errors.append(("B", exc))
            finally:
                b_done.set()

        with patch.object(ps, "_snapshot_sqlite", paused_snapshot):
            t_a = threading.Thread(target=run_a)
            t_a.start()
            self.assertTrue(a_read_done.wait(timeout=10), "writer A did not reach snapshot barrier")

            # Admit a new approved row (statement rev_before + 1) while A is paused after reading rev_before
            wconn = k.connect(db_path, real_clock=False)
            try:
                k.stage(wconn, "later", [_row("next", "cust:later", "flag", "ok")])
                k.admit(wconn, "later", "2026-04-01T00:00Z")
            finally:
                wconn.close()

            t_b = threading.Thread(target=run_b)
            t_b.start()
            # B must block waiting for A's destination lock instead of racing ahead and getting overwritten by A
            self.assertFalse(b_done.wait(timeout=0.3), "writer B bypassed writer A's publish lock")
            release_a.set()
            t_a.join(timeout=30)
            t_b.join(timeout=30)

        self.assertEqual(errors, [])
        live = ps.load_manifest(out_dir)
        self.assertEqual(live["store_revision"]["max_stmt_id"], rev_before + 1)
        self.assertEqual(live["store_revision"]["approved_row_count"], rows_before + 1)
        ver = ps.verify_against_sqlite(db_path, out_dir)
        self.assertTrue(ver["ok"], ver)
        self.assertEqual(ver["approved"]["sqlite_minus_parquet"], 0)
        self.assertEqual(ver["approved"]["row_count"], rows_before + 1)

        # (b) Same-thread nested export inside _snapshot_sqlite refuses cleanly instead of clobbering newer snapshot
        mem = _build_rich_store()
        try:
            out_nested = os.path.join(self.tmp, "pq-stale-nested")
            ps.export_store(mem, out_nested)

            def nested_snapshot(c):
                old = orig_snapshot(c)
                k.stage(c, "later", [_row("next", "cust:later", "flag", "ok")])
                k.admit(c, "later", "2026-04-01T00:00Z")
                with patch.object(ps, "_snapshot_sqlite", orig_snapshot):
                    ps.export_store(c, out_nested)
                return old

            with patch.object(ps, "_snapshot_sqlite", nested_snapshot):
                with self.assertRaises(ps.ParquetStoreError):
                    ps.export_store(mem, out_nested)
        finally:
            mem.close()

        # (c) Missing SQLite source into a brand-new output dir still creates zero files (not even .publish.lock)
        missing_db = Path(self.tmp) / "never-existed.sqlite"
        virgin_out = Path(self.tmp) / "virgin-out-dir"
        with self.assertRaises(ps.ParquetStoreError):
            ps.export_store(missing_db, virgin_out)
        self.assertFalse(virgin_out.exists(), "failed export must not create out_dir or lock file")

    def test_duplicate_probes_preserve_failures_and_empty_probes_refuse(self):
        """PR 97 Fold 2 P2: transient probe failures are never erased by later duplicate passes, and empty probes refuse."""
        from unittest.mock import patch

        conn = _build_rich_store()
        try:
            out_dir = os.path.join(self.tmp, "pq-p2-fold2")
            ps.export_store(conn, out_dir)

            # (a) Duplicate hold probes: transient fault on call #1 must survive call #2 passing
            orig_holds = ps.ParquetStore.open_holds
            hold_calls = []

            def flaky_holds(self_ps, known_at=None):
                rows = orig_holds(self_ps, known_at=known_at)
                hold_calls.append(len(rows))
                return [] if len(hold_calls) == 1 else rows

            for probes in ([None], [None, None]):
                hold_calls.clear()
                with patch.object(ps.ParquetStore, "open_holds", flaky_holds):
                    res = ps.verify_against_sqlite(conn, out_dir, hold_probes=iter(probes))
                self.assertFalse(res["ok"], "transient hold failure erased for probes=%r: %r" % (probes, res))
                self.assertGreater(res["hold_probes"]["None"]["sqlite_minus_parquet"], 0)
                self.assertEqual(len(res["hold_probe_runs"]), len(probes))
                self.assertFalse(res["hold_probe_runs"][0]["ok"])
                if len(probes) > 1:
                    self.assertTrue(res["hold_probe_runs"][1]["ok"])
                self.assertTrue(
                    any(f["kind"] == "hold" and f["ordinal"] == 0 for f in res["probe_failures"]),
                    res["probe_failures"],
                )

            # (b) Duplicate boundary probes: transient fault on call #1 must survive call #2 passing
            orig_believed = ps.ParquetStore.believed
            b_calls = []

            def flaky_believed(self_ps, recorded_at, valid_on=None):
                rows = orig_believed(self_ps, recorded_at, valid_on=valid_on)
                b_calls.append(len(rows))
                return k.Belief([]) if len(b_calls) == 1 else rows

            target_probe = ("2026-01-05T02:00Z", "2026-03-15")
            for probes in ([target_probe], [target_probe, target_probe]):
                b_calls.clear()
                with patch.object(ps.ParquetStore, "believed", flaky_believed):
                    res = ps.verify_against_sqlite(conn, out_dir, boundary_probes=iter(probes))
                self.assertFalse(res["ok"], "transient boundary failure erased for probes=%r: %r" % (probes, res))
                key = "%s|%s" % target_probe
                self.assertGreater(res["boundary_probes"][key]["sqlite_minus_parquet"], 0)
                self.assertEqual(len(res["boundary_probe_runs"]), len(probes))
                self.assertFalse(res["boundary_probe_runs"][0]["ok"])
                if len(probes) > 1:
                    self.assertTrue(res["boundary_probe_runs"][1]["ok"])
                self.assertTrue(
                    any(f["kind"] == "boundary" and f["ordinal"] == 0 for f in res["probe_failures"]),
                    res["probe_failures"],
                )

            # (c) Explicitly empty / exhausted probe iterators are refused by the switch-over gate
            with self.assertRaises(ps.ParquetStoreError):
                ps.verify_against_sqlite(conn, out_dir, boundary_probes=iter([]))
            with self.assertRaises(ps.ParquetStoreError):
                ps.verify_against_sqlite(conn, out_dir, hold_probes=iter([]))
            with self.assertRaises(ps.ParquetStoreError):
                ps.verify_against_sqlite(conn, out_dir, boundary_probes=[], hold_probes=[])

            # (d) Default verify_against_sqlite derives non-empty boundary & hold probes for the gate
            default_res = ps.verify_against_sqlite(conn, out_dir)
            self.assertTrue(default_res["ok"], default_res)
            self.assertGreaterEqual(len(default_res["boundary_probes"]), 2)
            self.assertGreaterEqual(len(default_res["hold_probes"]), 2)
            self.assertIn("None", default_res["hold_probes"])
            self.assertEqual(default_res["probe_failures"], [])
        finally:
            conn.close()

    def test_cross_process_reader_pins_survive_prune_and_recover_after_close_or_crash(self):
        """PR 97 Fold 3: cross-process prune_generations respects OS-locked reader pins and reclaims after close or crash."""
        import subprocess

        conn = _build_rich_store()
        try:
            out_dir = os.path.join(self.tmp, "pq-xproc-pin")
            m1 = ps.export_store(conn, out_dir)
            r1_count = m1["store_revision"]["approved_row_count"]
            env = dict(os.environ)
            env["PYTHONPATH"] = HERE + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

            # (a) Reader open in Process A, re-export, then explicit prune from Process B (API + CLI)
            with ps.open_parquet_store(out_dir) as old:
                m2 = ps.export_store(conn, out_dir)
                self.assertNotEqual(m1["generation"], m2["generation"])
                self.assertEqual(old.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], r1_count)

                proc = subprocess.run(
                    [sys.executable, "-c",
                     "import json, parquet_store as p, sys; print(json.dumps(p.prune_generations(sys.argv[1])))",
                     out_dir],
                    capture_output=True, text=True, check=True, env=env,
                )
                pr_b = json.loads(proc.stdout)
                self.assertIn(m1["generation"], pr_b["skipped_pinned"])
                self.assertNotIn(m1["generation"], pr_b["removed"])
                self.assertEqual(old.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], r1_count)

                cli_proc = subprocess.run(
                    [sys.executable, os.path.join(HERE, "parquet_store.py"), "prune", "--out", out_dir],
                    capture_output=True, text=True, check=True, env=env,
                )
                pr_cli = json.loads(cli_proc.stdout)
                self.assertIn(m1["generation"], pr_cli["skipped_pinned"])
                self.assertEqual(old.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], r1_count)

            # Once Process A closes `old`, Process B reclaims m1 cleanly
            proc_after = subprocess.run(
                [sys.executable, "-c",
                 "import json, parquet_store as p, sys; print(json.dumps(p.prune_generations(sys.argv[1])))",
                 out_dir],
                capture_output=True, text=True, check=True, env=env,
            )
            pr_after = json.loads(proc_after.stdout)
            self.assertIn(m1["generation"], pr_after["removed"])
            self.assertFalse((Path(out_dir) / ps.GENERATIONS_DIR / m1["generation"]).exists())

            # (b) Hard-killed child reader releases its OS lock automatically so stale pin never leaks the generation
            with subprocess.Popen(
                [sys.executable, "-c",
                 "import parquet_store as p, sys, time; s = p.open_parquet_store(sys.argv[1]); "
                 "print('PINNED', flush=True); time.sleep(60)",
                 out_dir],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
            ) as child:
                try:
                    self.assertEqual(child.stdout.readline().strip(), "PINNED")
                    m3 = ps.export_store(conn, out_dir)
                    self.assertNotEqual(m2["generation"], m3["generation"])
                    pr_live = ps.prune_generations(out_dir)
                    self.assertIn(m2["generation"], pr_live["skipped_pinned"])
                finally:
                    child.kill()
                    child.wait(timeout=10)

            pr_reaped = ps.prune_generations(out_dir)
            self.assertIn(m2["generation"], pr_reaped["removed"])
            self.assertFalse((Path(out_dir) / ps.GENERATIONS_DIR / m2["generation"]).exists())
            self.assertTrue(ps.verify_against_sqlite(conn, out_dir)["ok"])

            # (c) CLI prune help documents cross-process pin coordination and offline caveat
            help_proc = subprocess.run(
                [sys.executable, os.path.join(HERE, "parquet_store.py"), "prune", "--help"],
                capture_output=True, text=True, check=True, env=env,
            )
            self.assertIn("pinned", help_proc.stdout.lower())
        finally:
            conn.close()

    def test_open_sqlite_transactions_refused_without_touching_destination(self):
        """PR 97 Fold 4 P1: open SQLite transactions (stale WAL read or uncommitted write) refuse cleanly; caller keeps tx control."""
        db_path = os.path.join(self.tmp, "tx-guard.sqlite")
        out_dir = Path(self.tmp) / "pq-tx-guard"
        a = _build_rich_store(db_path)
        try:
            self.assertEqual(a.execute("PRAGMA journal_mode=wal").fetchone()[0].lower(), "wal")
            base_count = a.execute("SELECT COUNT(*) FROM store WHERE approval='approved'").fetchone()[0]

            # (a) Reverse direction (codex-beast & codex-derpy): stale WAL read tx on A (43) vs committed 44
            a.execute("BEGIN")
            self.assertEqual(a.execute("SELECT COUNT(*) FROM store WHERE approval='approved'").fetchone()[0], base_count)
            self.assertTrue(a.in_transaction)

            b = k.connect(db_path, real_clock=False)
            try:
                k.stage(b, "later", [_row("next", "cust:later", "flag", "ok")])
                k.admit(b, "later", "2026-04-01T00:00Z")
            finally:
                b.close()

            m_44 = ps.export_store(db_path, out_dir)
            self.assertEqual(m_44["store_revision"]["approved_row_count"], base_count + 1)
            mpath = out_dir / ps.MANIFEST_FILE
            bytes_44 = mpath.read_bytes()

            with self.assertRaises(ps.ParquetStoreError):
                ps.export_store(a, out_dir)
            self.assertEqual(mpath.read_bytes(), bytes_44, "manifest must stay byte-identical on stale-tx refusal")
            self.assertTrue(a.in_transaction, "export_store must not commit or roll back caller's transaction")
            self.assertEqual(a.execute("SELECT COUNT(*) FROM store WHERE approval='approved'").fetchone()[0], base_count)
            a.rollback()
            self.assertFalse(a.in_transaction)
            self.assertTrue(ps.verify_against_sqlite(db_path, out_dir)["ok"])

            # (b) Forward direction (codex-derpy): uncommitted write inside BEGIN on A (44 -> 45) rolled back
            a.execute("BEGIN")
            k.stage(a, "uncommitted", [_row("u1", "cust:uncomm", "flag", "draft")])
            k.admit(a, "uncommitted", "2026-04-02T00:00Z")
            self.assertTrue(a.in_transaction)
            self.assertEqual(a.execute("SELECT COUNT(*) FROM store WHERE approval='approved'").fetchone()[0], base_count + 2)

            with self.assertRaises(ps.ParquetStoreError):
                ps.export_store(a, out_dir)
            self.assertEqual(mpath.read_bytes(), bytes_44, "manifest must stay byte-identical on uncommitted-tx refusal")
            self.assertTrue(a.in_transaction, "export_store must preserve caller's open write transaction")
            self.assertEqual(a.execute("SELECT COUNT(*) FROM store WHERE approval='approved'").fetchone()[0], base_count + 2)
            a.rollback()
            self.assertEqual(a.execute("SELECT COUNT(*) FROM store WHERE approval='approved'").fetchone()[0], base_count + 1)
            ver = ps.verify_against_sqlite(db_path, out_dir)
            self.assertTrue(ver["ok"], ver)
            self.assertEqual(ver["approved"]["parquet_minus_sqlite"], 0)
            self.assertEqual(ver["approved"]["sqlite_minus_parquet"], 0)

            # (c) File-backed idle connection with an unconsumed WAL cursor still reads fresh committed state under lock
            cur = a.execute("SELECT stmt_id FROM store WHERE approval='approved'")
            self.assertIsNotNone(cur.fetchone())
            self.assertFalse(a.in_transaction)
            b2 = k.connect(db_path, real_clock=False)
            try:
                k.stage(b2, "later2", [_row("next2", "cust:later2", "flag", "ok2")])
                k.admit(b2, "later2", "2026-04-03T00:00Z")
            finally:
                b2.close()
            m_45 = ps.export_store(a, out_dir)
            cur.close()
            self.assertEqual(m_45["store_revision"]["approved_row_count"], base_count + 2)
            self.assertTrue(ps.verify_against_sqlite(db_path, out_dir)["ok"])
        finally:
            a.close()

        # (d) In-memory uncommitted transaction also refuses before creating destination
        mem = _build_rich_store()
        try:
            mem.execute("BEGIN")
            k.stage(mem, "mem-uncomm", [_row("mu1", "cust:mem", "flag", "draft")])
            k.admit(mem, "mem-uncomm", "2026-04-04T00:00Z")
            self.assertTrue(mem.in_transaction)
            virgin_out = Path(self.tmp) / "pq-mem-tx-refused"
            with self.assertRaises(ps.ParquetStoreError):
                ps.export_store(mem, virgin_out)
            self.assertFalse(virgin_out.exists(), "refused export must not create destination directory")
            self.assertTrue(mem.in_transaction)
            mem.rollback()
        finally:
            mem.close()

    def test_reader_pin_errors_fail_closed_cleanup_and_explicit_allow_unpinned(self):
        """PR 97 Fold 4 P1: pin open/write/second-lock errors fail closed with cleanup; offline read-only uses allow_unpinned=True."""
        import errno
        import subprocess
        from unittest.mock import patch

        conn = _build_rich_store()
        try:
            out_dir = Path(self.tmp) / "pq-pin-fail"
            m1 = ps.export_store(conn, out_dir)
            r1_count = m1["store_revision"]["approved_row_count"]
            gen1_dir = out_dir / ps.GENERATIONS_DIR / m1["generation"]
            env = dict(os.environ)
            env["PYTHONPATH"] = HERE + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

            # (a) ENOSPC on os.open during pin creation (codex-beast reproducer) must refuse open
            orig_open = os.open
            def enospc_open(path, *args, **kwargs):
                if str(path).endswith(".lock") and ps.READER_PINS_DIR in str(path):
                    raise OSError(errno.ENOSPC, "no space on device")
                return orig_open(path, *args, **kwargs)

            with patch.object(os, "open", enospc_open):
                with self.assertRaises(ps.ParquetStoreError):
                    ps.open_parquet_store(out_dir)
            self.assertEqual(ps._PINNED_GENERATIONS.get(gen1_dir.resolve(), 0), 0)

            # (b) ENOSPC on os.write after pin creation (codex-derpy reproducer) must refuse and unlink partial pin
            orig_write = os.write
            def enospc_write(fd, data):
                raise OSError(errno.ENOSPC, "no space on device")

            with patch.object(os, "write", enospc_write):
                with self.assertRaises(ps.ParquetStoreError):
                    ps.open_parquet_store(out_dir)
            pins_dir1 = gen1_dir / ps.READER_PINS_DIR
            leftover1 = list(pins_dir1.glob("pin-*.lock")) if pins_dir1.is_dir() else []
            self.assertEqual(leftover1, [], "failed os.write must unlink partial pin file")
            self.assertEqual(ps._PINNED_GENERATIONS.get(gen1_dir.resolve(), 0), 0)

            # Re-export and verify cross-process prune cleanly reclaims m1 after refused opens (no leaked pin)
            m2 = ps.export_store(conn, out_dir)
            pr_after_refuse = json.loads(subprocess.check_output(
                [sys.executable, "-c",
                 "import json, parquet_store as p, sys; print(json.dumps(p.prune_generations(sys.argv[1])))",
                 str(out_dir)],
                text=True, env=env,
            ))
            self.assertIn(m1["generation"], pr_after_refuse["removed"])
            self.assertEqual(pr_after_refuse["skipped_pinned"], [])

            # (c) Failure on a SECOND generation pin cleans up the first pin and lets cross-process prune proceed
            out_two = Path(self.tmp) / "pq-pin-second"
            t1 = ps.export_store(conn, out_two)
            t2 = ps.export_store(conn, out_two)
            mpath_two = out_two / ps.MANIFEST_FILE
            # Craft a valid manifest referencing t1 (approved) and t2 (holds) so open_parquet_store pins 2 generations
            combo = json.loads(mpath_two.read_text(encoding="utf-8"))
            combo["approved_files"] = t1["approved_files"]
            combo["manifest_digest"] = ps._manifest_digest(combo)
            mpath_two.write_text(json.dumps(combo, indent=2, sort_keys=True), encoding="utf-8")

            lock_calls = []
            def fail_second_open(path, *args, **kwargs):
                if str(path).endswith(".lock") and ps.READER_PINS_DIR in str(path):
                    lock_calls.append(str(path))
                    if len(lock_calls) == 2:
                        raise OSError(errno.ENOSPC, "no space on second pin")
                return orig_open(path, *args, **kwargs)

            with patch.object(os, "open", fail_second_open):
                with self.assertRaises(ps.ParquetStoreError):
                    ps.open_parquet_store(out_two)
            self.assertEqual(len(lock_calls), 2)
            for gid in (t1["generation"], t2["generation"]):
                gdir = out_two / ps.GENERATIONS_DIR / gid
                pdir = gdir / ps.READER_PINS_DIR
                self.assertEqual(list(pdir.glob("pin-*.lock")) if pdir.is_dir() else [], [],
                                 "partial pin leaked in %s" % gid)
                self.assertEqual(ps._PINNED_GENERATIONS.get(gdir.resolve(), 0), 0)

            # Re-export fresh t3 and verify cross-process prune reclaims BOTH t1 and t2 cleanly
            t3 = ps.export_store(conn, out_two)
            pr_two = json.loads(subprocess.check_output(
                [sys.executable, "-c",
                 "import json, parquet_store as p, sys; print(json.dumps(p.prune_generations(sys.argv[1])))",
                 str(out_two)],
                text=True, env=env,
            ))
            self.assertIn(t1["generation"], pr_two["removed"])
            self.assertIn(t2["generation"], pr_two["removed"])
            self.assertEqual(pr_two["skipped_pinned"], [])
            self.assertEqual(t3["store_revision"]["approved_row_count"], r1_count)

            # (d) Explicit offline read-only opt-in (allow_unpinned=True) succeeds without writing pin files
            def erofs_open(path, *args, **kwargs):
                if str(path).endswith(".lock") and ps.READER_PINS_DIR in str(path):
                    raise OSError(errno.EROFS, "read-only file system")
                return orig_open(path, *args, **kwargs)

            with patch.object(os, "open", erofs_open):
                with self.assertRaises(ps.ParquetStoreError):
                    ps.open_parquet_store(out_dir)
                with ps.open_parquet_store(out_dir, allow_unpinned=True) as ro_store:
                    self.assertFalse(ro_store.pinned)
                    self.assertEqual(ro_store._pin_handles, [])
                    self.assertEqual(ro_store.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], r1_count)
            import io, contextlib
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(ps.main(["inspect", "--out", str(out_dir), "--allow-unpinned"]), 0)
        finally:
            conn.close()

    def test_failed_sqlite_path_discovery_refused_without_touching_destination(self):
        """PR 97 Fold 5 P1: denied PRAGMA database_list, missing main row, or unavailable path must refuse export."""
        db_path = os.path.join(self.tmp, "wal-auth.sqlite")
        out_dir = Path(self.tmp) / "pq-wal-auth"
        a = _build_rich_store(db_path)
        try:
            self.assertEqual(a.execute("PRAGMA journal_mode=wal").fetchone()[0].lower(), "wal")
            base_count = a.execute("SELECT COUNT(*) FROM store WHERE approval='approved'").fetchone()[0]

            # Hold a partially consumed WAL SELECT cursor on A (in_transaction stays False).
            cur = a.execute("SELECT stmt_id FROM store WHERE approval='approved'")
            first_row = cur.fetchone()
            self.assertIsNotNone(first_row)
            self.assertFalse(a.in_transaction)

            # Commit the 44th approved row on B and publish by path.
            b = k.connect(db_path, real_clock=False)
            try:
                k.stage(b, "later-auth", [_row("la1", "cust:later-auth", "flag", "ok")])
                k.admit(b, "later-auth", "2026-04-01T00:00Z")
            finally:
                b.close()

            m_44 = ps.export_store(db_path, out_dir)
            self.assertEqual(m_44["store_revision"]["approved_row_count"], base_count + 1)
            mpath = out_dir / ps.MANIFEST_FILE
            bytes_44 = mpath.read_bytes()

            # (a) Deny ONLY PRAGMA database_list on A: export_store must fail closed, keep 44-row manifest & cursor.
            def deny_db_list(op, arg, *rest):
                if op == sqlite3.SQLITE_PRAGMA and arg == "database_list":
                    return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK

            a.set_authorizer(deny_db_list)
            with self.assertRaises(ps.ParquetStoreError):
                ps.export_store(a, out_dir)
            self.assertEqual(mpath.read_bytes(), bytes_44, "manifest must remain byte-identical on denied database_list")

            # Also verify a virgin destination is not created when discovery fails.
            virgin_out = Path(self.tmp) / "pq-wal-auth-virgin"
            with self.assertRaises(ps.ParquetStoreError):
                ps.export_store(a, virgin_out)
            self.assertFalse(virgin_out.exists(), "refused export must not create virgin destination")

            # Caller can still consume the rest of its cursor cleanly.
            remaining = cur.fetchall()
            self.assertEqual(1 + len(remaining), base_count)
            cur.close()
            self.assertTrue(ps.verify_against_sqlite(db_path, out_dir)["ok"])

            # (b) Ordinary idle WAL control with authorizer restored still publishes committed state.
            a.set_authorizer(None)
            cur2 = a.execute("SELECT stmt_id FROM store WHERE approval='approved'")
            self.assertIsNotNone(cur2.fetchone())
            self.assertFalse(a.in_transaction)
            b2 = k.connect(db_path, real_clock=False)
            try:
                k.stage(b2, "later-auth2", [_row("la2", "cust:later-auth2", "flag", "ok2")])
                k.admit(b2, "later-auth2", "2026-04-02T00:00Z")
            finally:
                b2.close()
            m_45 = ps.export_store(a, out_dir)
            cur2.close()
            self.assertEqual(m_45["store_revision"]["approved_row_count"], base_count + 2)
            bytes_45 = mpath.read_bytes()
            self.assertTrue(ps.verify_against_sqlite(db_path, out_dir)["ok"])

            # (c) Missing 'main' entry or unavailable file path in PRAGMA database_list must also refuse cleanly.
            class _FakeDbListConn:
                def __init__(self, real_conn, db_list_rows):
                    self._real = real_conn
                    self._db_list_rows = db_list_rows

                @property
                def in_transaction(self):
                    return self._real.in_transaction

                def execute(self, sql, *args, **kwargs):
                    if sql.strip().upper() == "PRAGMA DATABASE_LIST":
                        rows = self._db_list_rows
                        return type("_Cur", (), {"fetchall": staticmethod(lambda: list(rows))})()
                    return self._real.execute(sql, *args, **kwargs)

            for bad_rows in ([], [(2, "temp", "")], [(0, "main", os.path.join(self.tmp, "missing-unlinked.sqlite"))]):
                fake = _FakeDbListConn(a, bad_rows)
                with self.assertRaises(ps.ParquetStoreError):
                    ps.export_store(fake, out_dir)
                self.assertEqual(mpath.read_bytes(), bytes_45)
        finally:
            a.close()

        # (d) Positive controls: confirmed in-memory and unnamed temporary SQLite databases still export cleanly.
        for label, target in (("memory", ":memory:"), ("temp", "")):
            mem = _build_rich_store(target)
            try:
                out_mem = Path(self.tmp) / ("pq-ctrl-" + label)
                m_mem = ps.export_store(mem, out_mem)
                self.assertGreater(m_mem["store_revision"]["approved_row_count"], 0)
                self.assertTrue(ps.verify_against_sqlite(mem, out_mem)["ok"])
            finally:
                mem.close()

    def test_reader_open_serialized_with_prune_and_concurrent_publication(self):
        """PR 97 Fold 5 P1: manifest selection through pin acquisition is serialized with prune across threads/processes."""
        import shutil
        import threading
        from unittest.mock import patch

        db_path = os.path.join(self.tmp, "open-prune-race.sqlite")
        out_dir = Path(self.tmp) / "pq-open-prune-race"
        conn = _build_rich_store(db_path)
        base_count = conn.execute("SELECT COUNT(*) FROM store WHERE approval='approved'").fetchone()[0]
        conn.close()

        # (a) Exact codex-derpy barrier schedule:
        #   1. Pause reader immediately before _pin_generations after selecting G1.
        #   2. Publish G2. Start prune(keep_generations=1).
        #   3. Let reader finish opening (pinned=True, 1 handle, COUNT succeeds).
        #   4. Let prune finish: G1 must be skipped_pinned (NOT removed) and reader COUNT must still succeed.
        m1 = ps.export_store(db_path, out_dir)
        gen1 = m1["generation"]

        orig_pin_gens = ps._pin_generations
        orig_is_pinned = ps._is_generation_pinned
        reader_at_pin = threading.Event()
        release_reader = threading.Event()
        prune_checked_g1 = threading.Event()
        prune_done = threading.Event()
        reader_box = {}
        prune_box = {}
        errors = []

        def paused_pin_gens(gen_dirs):
            reader_at_pin.set()
            release_reader.wait(timeout=10)
            return orig_pin_gens(gen_dirs)

        def spy_is_pinned(gen_dir):
            res = orig_is_pinned(gen_dir)
            if Path(gen_dir).name == gen1:
                prune_checked_g1.set()
            return res

        def run_reader():
            try:
                reader_box["store"] = ps.open_parquet_store(out_dir)
            except BaseException as exc:
                errors.append(("reader", exc))

        def run_prune():
            try:
                prune_box["res"] = ps.prune_generations(out_dir, keep_generations=1)
            except BaseException as exc:
                errors.append(("prune", exc))
            finally:
                prune_done.set()

        with patch.object(ps, "_pin_generations", paused_pin_gens), \
             patch.object(ps, "_is_generation_pinned", spy_is_pinned):
            t_r = threading.Thread(target=run_reader)
            t_r.start()
            self.assertTrue(reader_at_pin.wait(timeout=10), "reader did not reach _pin_generations barrier")

            # Publish G2 while reader is paused after selecting G1.
            wconn = k.connect(db_path, real_clock=False)
            try:
                k.stage(wconn, "g2-race", [_row("g2r", "cust:g2r", "flag", "v2")])
                k.admit(wconn, "g2-race", "2026-04-01T00:00Z")
            finally:
                wconn.close()
            m2 = ps.export_store(db_path, out_dir)
            self.assertNotEqual(m2["generation"], gen1)

            # Start prune while reader is still paused before _pin_generations.
            t_p = threading.Thread(target=run_prune)
            t_p.start()
            # Prune must NOT check/remove G1 while reader is inside manifest-select -> pin!
            self.assertFalse(prune_checked_g1.wait(timeout=0.3), "prune bypassed reader manifest-select-through-pin lock")

            release_reader.set()
            t_r.join(timeout=20)
            t_p.join(timeout=20)

        self.assertEqual(errors, [])
        reader = reader_box["store"]
        try:
            self.assertTrue(reader.pinned)
            self.assertEqual(len(reader._pin_handles), 1)
            self.assertEqual(reader.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], base_count)
            pr = prune_box["res"]
            self.assertIn(gen1, pr["skipped_pinned"])
            self.assertNotIn(gen1, pr["removed"])
            # Still-open reader must continue querying cleanly after prune finished.
            self.assertEqual(reader.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], base_count)
        finally:
            reader.close()

        # After reader closes, prune reclaims G1 cleanly.
        pr_after = ps.prune_generations(out_dir, keep_generations=1)
        self.assertIn(gen1, pr_after["removed"])

        # (b) Reverse schedule: prune pauses after _is_generation_pinned returns False, before rmtree.
        # A reader starting now must wait for prune and open the live generation (G3), never the deleted G2.
        wconn2 = k.connect(db_path, real_clock=False)
        try:
            k.stage(wconn2, "g3-race", [_row("g3r", "cust:g3r", "flag", "v3")])
            k.admit(wconn2, "g3-race", "2026-04-02T00:00Z")
        finally:
            wconn2.close()
        m3 = ps.export_store(db_path, out_dir)
        gen2 = m2["generation"]
        gen3 = m3["generation"]

        orig_rmtree = shutil.rmtree
        prune_before_rm = threading.Event()
        release_prune = threading.Event()
        reader2_done = threading.Event()
        reader2_box = {}
        errors2 = []

        def paused_rmtree(path, *args, **kwargs):
            if Path(path).name == gen2:
                prune_before_rm.set()
                release_prune.wait(timeout=10)
            return orig_rmtree(path, *args, **kwargs)

        def run_prune2():
            try:
                ps.prune_generations(out_dir, keep_generations=1)
            except BaseException as exc:
                errors2.append(("prune2", exc))

        def run_reader2():
            try:
                reader2_box["store"] = ps.open_parquet_store(out_dir)
            except BaseException as exc:
                errors2.append(("reader2", exc))
            finally:
                reader2_done.set()

        with patch.object(shutil, "rmtree", paused_rmtree):
            t_p2 = threading.Thread(target=run_prune2)
            t_p2.start()
            self.assertTrue(prune_before_rm.wait(timeout=10), "prune did not reach rmtree barrier")

            t_r2 = threading.Thread(target=run_reader2)
            t_r2.start()
            self.assertFalse(reader2_done.wait(timeout=0.3), "reader bypassed active prune lock")
            release_prune.set()
            t_p2.join(timeout=20)
            t_r2.join(timeout=20)

        self.assertEqual(errors2, [])
        with reader2_box["store"] as r2:
            self.assertTrue(r2.pinned)
            self.assertEqual(r2.manifest["generation"], gen3)
            self.assertEqual(r2.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], base_count + 2)

        # (c) Reader starting DURING publication (export_store with prune_old=True):
        # Reader opens G3 without deadlocking on the publisher, pins G3, and survives publisher's post-swap prune.
        wconn3 = k.connect(db_path, real_clock=False)
        try:
            k.stage(wconn3, "g4-race", [_row("g4r", "cust:g4r", "flag", "v4")])
            k.admit(wconn3, "g4-race", "2026-04-03T00:00Z")
        finally:
            wconn3.close()

        orig_snap = ps._snapshot_sqlite
        pub_in_snapshot = threading.Event()
        release_pub = threading.Event()
        pub_box = {}
        errors3 = []

        def paused_snap(c):
            snap = orig_snap(c)
            pub_in_snapshot.set()
            release_pub.wait(timeout=10)
            return snap

        def run_pub():
            try:
                pub_box["m4"] = ps.export_store(db_path, out_dir, prune_old=True)
            except BaseException as exc:
                errors3.append(("pub", exc))

        with patch.object(ps, "_snapshot_sqlite", paused_snap):
            t_pub = threading.Thread(target=run_pub)
            t_pub.start()
            self.assertTrue(pub_in_snapshot.wait(timeout=10), "publisher did not reach snapshot barrier")

            # Reader starts mid-publication while live manifest is still G3.
            r_mid = ps.open_parquet_store(out_dir)
            try:
                self.assertTrue(r_mid.pinned)
                self.assertEqual(r_mid.manifest["generation"], gen3)
                self.assertEqual(r_mid.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], base_count + 2)

                # Now let publisher finish publishing G4 AND running prune_old=True.
                release_pub.set()
                t_pub.join(timeout=30)
                self.assertEqual(errors3, [])
                self.assertEqual(pub_box["m4"]["store_revision"]["approved_row_count"], base_count + 3)

                # G3 must still be intact for r_mid!
                self.assertEqual(r_mid.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], base_count + 2)
            finally:
                r_mid.close()

        # Once r_mid closes, explicit prune reclaims G3 and leaves G4 live.
        pr_final = ps.prune_generations(out_dir, keep_generations=1)
        self.assertIn(gen3, pr_final["removed"])
        self.assertTrue(ps.verify_against_sqlite(db_path, out_dir)["ok"])

        # (d) Cross-process serialization: child process prune_generations blocks while parent reader is
        # between manifest selection and pin acquisition, then sees the OS pin and spares G4.
        import subprocess
        env = dict(os.environ)
        env["PYTHONPATH"] = HERE + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        gen4 = pub_box["m4"]["generation"]
        x_at_pin = threading.Event()
        x_release = threading.Event()
        x_reader_box = {}
        x_errors = []

        def x_paused_pin(gen_dirs):
            x_at_pin.set()
            x_release.wait(timeout=10)
            return orig_pin_gens(gen_dirs)

        def run_x_reader():
            try:
                x_reader_box["store"] = ps.open_parquet_store(out_dir)
            except BaseException as exc:
                x_errors.append(exc)

        with patch.object(ps, "_pin_generations", x_paused_pin):
            t_xr = threading.Thread(target=run_x_reader)
            t_xr.start()
            self.assertTrue(x_at_pin.wait(timeout=10), "cross-process reader did not reach pin barrier")

            # Publish G5 while parent reader holds .prune.lock on G4.
            wconn4 = k.connect(db_path, real_clock=False)
            try:
                k.stage(wconn4, "g5-xproc", [_row("g5x", "cust:g5x", "flag", "v5")])
                k.admit(wconn4, "g5-xproc", "2026-04-04T00:00Z")
            finally:
                wconn4.close()
            m5 = ps.export_store(db_path, out_dir)
            self.assertNotEqual(m5["generation"], gen4)

            child_prune = subprocess.Popen(
                [sys.executable, "-c",
                 "import json, parquet_store as p, sys; print(json.dumps(p.prune_generations(sys.argv[1], keep_generations=1)))",
                 str(out_dir)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
            )
            try:
                # Child prune must block on OS .prune.lock until parent finishes pinning G4.
                with self.assertRaises(subprocess.TimeoutExpired):
                    child_prune.wait(timeout=0.5)
                x_release.set()
                out_s, err_s = child_prune.communicate(timeout=20)
                self.assertEqual(child_prune.returncode, 0, err_s)
            finally:
                x_release.set()
                if child_prune.poll() is None:
                    child_prune.kill()
                    child_prune.wait(timeout=5)
            t_xr.join(timeout=20)

        self.assertEqual(x_errors, [])
        pr_x = json.loads(out_s)
        self.assertIn(gen4, pr_x["skipped_pinned"])
        self.assertNotIn(gen4, pr_x["removed"])
        with x_reader_box["store"] as xr:
            self.assertTrue(xr.pinned)
            self.assertEqual(xr.manifest["generation"], gen4)
            self.assertEqual(xr.con.execute("SELECT COUNT(*) FROM store_approved").fetchone()[0], base_count + 3)

        pr_x_after = json.loads(subprocess.check_output(
            [sys.executable, "-c",
             "import json, parquet_store as p, sys; print(json.dumps(p.prune_generations(sys.argv[1], keep_generations=1)))",
             str(out_dir)],
            text=True, env=env,
        ))
        self.assertIn(gen4, pr_x_after["removed"])
        self.assertTrue(ps.verify_against_sqlite(db_path, out_dir)["ok"])


if __name__ == "__main__":
    unittest.main()
