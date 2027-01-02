# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""audit3 CX-14: the two-meanings demo's count and its wiki page must read the same stored row.

Codex found the count tested hard-coded columns while the wiki page printed the dictionary, so a change to the
dictionary moved one and not the other. The demo now reads which date to test from the measure's stored
period_anchor; these tests change that row once and require both the count and the page to follow.
Run: python3 test_audit3_two_meanings.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_two_meanings as demo  # noqa: E402


def with_anchor(measure, anchor):
    return [(a, k, anchor if (a, k) == (measure, "period_anchor") else v) for a, k, v in demo.TERMS]


class TwoMeanings(unittest.TestCase):
    def test_published_counts(self):
        conn, result = demo.build()
        self.addCleanup(conn.close)
        self.assertEqual(result["admitted"], 15)
        self.assertEqual(demo.members(conn, "active_customer_sales"), ["Aster Bakery", "Cobalt Studio", "Elm Street Florist"])
        self.assertEqual(demo.members(conn, "active_customer_support"), ["Aster Bakery", "Birch & Co", "Elm Street Florist"])

    def test_one_row_change_moves_count_and_page_together(self):
        conn, _ = demo.build(with_anchor("active_customer_support", "last_order"))
        self.addCleanup(conn.close)
        page = demo.db.wiki_pages(conn)["active_customer_support.md"]
        self.assertIn("| period anchor | last_order |", page)
        # no last order falls on or after the report date, so Support's window on last_order is empty
        self.assertEqual(demo.members(conn, "active_customer_support"), [])
        conn, _ = demo.build(with_anchor("active_customer_sales", "contract_end"))
        self.addCleanup(conn.close)
        self.assertIn("| period anchor | contract_end |", demo.db.wiki_pages(conn)["active_customer_sales.md"])
        # contract ends from 1 April to the report date: none of the contract end dates fall in this window
        self.assertEqual(demo.members(conn, "active_customer_sales"), [])

    def test_every_measure_has_a_window_and_an_anchor(self):
        conn, _ = demo.build()
        self.addCleanup(conn.close)
        measures = {a for a, k, _ in demo.TERMS if k == "period_anchor"}
        self.assertEqual(measures, set(demo.WINDOWS))


if __name__ == "__main__":
    unittest.main()
