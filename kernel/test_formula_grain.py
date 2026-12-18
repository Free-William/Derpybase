"""Check grain evidence independently of dictionary coverage and input order."""
import unittest

import derpybase_mini as db
import semantic_layer as sl


class FormulaGrain(unittest.TestCase):
    def test_ratio_grain(self):
        cases = [
            (None, None, "unknown"),
            ("bill", None, "unknown"),
            (None, "visit", "unknown"),
            ("bill", "bill", "same"),
            ("bill", "visit", "different"),
        ]
        for left, right, expected in cases:
            with self.subTest(left=left, right=right):
                conn = db.connect()
                try:
                    sl.install(conn, "2026-01-01T00:00Z")
                    sl.admit_rows(conn, "defs", [
                        ("term:" + name, attr, value)
                        for name in ("cost", "tax")
                        for attr, value in [("meaning", name), ("type", "decimal"), ("unit", "USD")]
                    ], "2026-01-01T00:01Z")
                    facts = [(kind + ":1", name, "5.00")
                             for kind, name in [(left, "cost"), (right, "tax")] if kind]
                    if facts:
                        sl.admit_rows(conn, "facts", facts, "2026-01-01T00:02Z")
                    for a, b in [("cost", "tax"), ("tax", "cost")]:
                        result = sl.compile_formula(conn, f"ratio(sum({a}), sum({b}))")
                        self.assertTrue(result["ok"], result)
                        note = result["grain_check"]
                        if expected == "unknown":
                            self.assertRegex(note, "unknown|not yet populated")
                        else:
                            self.assertIn(expected, note)
                finally:
                    conn.close()


if __name__ == "__main__":
    unittest.main()
