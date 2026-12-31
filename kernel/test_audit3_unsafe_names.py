# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""audit3 AG-P1-12c: stored names and key-filter values never become SQL outside plan() either.

Antigravity (on 1abf99e1): key_filter()'s list form built unquoted "attr = value" text ('M or sex = F' returned all
members; 'Family medicine' broke on its space), and _unsafe_names() guarded plan() only, not profile() or the surface
builders, which splice stored attribute names into SQL text. A store admitted before the kernel's 'name' type existed
can hold such a name (t21 in test_semantic_layer.py simulates one the same way: an UPDATE on the store).
Run: python3 test_audit3_unsafe_names.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import semantic_demo as demo  # noqa: E402
import semantic_layer as sl  # noqa: E402

BAD = "claim_form' OR 1=1 OR 'a'='"


class ParentChain(unittest.TestCase):
    def test_parent_chain_link_is_a_quoted_literal(self):
        """Review of PR 178: transform_sql's dimval chain quoted its link by hand; profile() reaches it outside plan()."""
        import sqlite3
        sql = sl.transform_sql({"transform": "parent", "_chain": [BAD]}, "x")
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE sem_dimvals (dim_field, dim_value, parent_value, approval)")
        con.execute("INSERT INTO sem_dimvals VALUES ('claim_form', 'a', 'P', 'approved')")
        self.assertEqual(con.execute("SELECT %s FROM (SELECT 'a' AS x)" % sql).fetchone()[0], b"\x04")


class UnsafeNames(unittest.TestCase):
    def setUp(self):
        self.conn, _ = demo.build()

    def test_key_filter_list_values_are_literals(self):
        m = sl.key_filter(self.conn, "member", [{"attribute": "sex", "value": "M"}], record=False)
        self.assertEqual(m["status"], "ok")
        self.assertLess(m["count"], m["of"])
        for v in ("M or sex = F", ["M) or (sex = F"], "M' OR '1'='1"):
            r = sl.key_filter(self.conn, "member", [{"attribute": "sex", "value": v}], record=False)
            self.assertEqual((r["status"], r["count"]), ("ok", 0), v)
        r = sl.key_filter(self.conn, "provider", [{"attribute": "specialty", "value": ["Family medicine", "Cardiology"]}],
                          record=False)
        self.assertEqual(r["status"], "ok")
        self.assertGreater(r["count"], 0)

    def test_profile_reads_an_old_unsafe_source_attr_as_a_name(self):
        good = sl.profile(self.conn)["fields"]["claim_form"]["rows"]
        self.assertGreater(good, 0)
        self.conn.execute("UPDATE store SET value = ? WHERE entity = 'field:claim_form' AND attr = ? AND superseded_at IS NULL",
                          (BAD, sl.P + "source_attr"))
        p = sl.profile(self.conn)["fields"].get("claim_form")
        # no attribute has that name, so it counts nothing; before the fix the quote ended the literal and it counted
        # every approved claim row
        self.assertEqual(p["rows"], 0, p)

    def test_surface_builders_quote_an_old_unsafe_attribute(self):
        sid = self.conn.execute("SELECT stmt_id FROM store WHERE entity LIKE 'hwclm:%' AND attr = 'bill_kind'"
                                " AND superseded_at IS NULL LIMIT 1").fetchone()[0]
        self.conn.execute("UPDATE store SET attr = ? WHERE stmt_id = ?", ("bill_kind' THEN 1 END), (SELECT 'x", sid))
        sl.build_surfaces(self.conn, "hwclm", ["member", "provider", "practice"],
                          ("paid_by_service_month_form", "paid_amount", ["service_month", "claim_form"]), "2099-05-01T00:00:00Z")
        cols = [r[1] for r in self.conn.execute("PRAGMA table_info(sm_wide_hwclm)")]
        self.assertIn("bill_kind' THEN 1 END), (SELECT 'x", cols)


if __name__ == "__main__":
    unittest.main()
