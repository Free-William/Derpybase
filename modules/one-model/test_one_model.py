import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import one_model as om  # noqa: E402


class Rows(unittest.TestCase):
    def test_check_is_clean(self):
        self.assertEqual(om.check(), [])

    def test_check_catches_a_bad_cover_reference(self):
        """Known-bad input: a fit row naming a cover that no home carries must be refused."""
        real = om.R
        def fake(name):
            rs = real(name)
            if name == "fit":
                rs[0] = dict(rs[0], covers="rivet-pocket:no such habit")
            return rs
        om.R = fake
        try:
            self.assertTrue(any("unknown cover" in e for e in om.check()))
        finally:
            om.R = real

    def test_round_one_totals(self):
        """The README quotes these; if results.csv changes, the README must change with it."""
        t = om.tally()
        self.assertEqual(sum(v[0] for v in t[(1, "A")].values()), 16.5)
        self.assertEqual(sum(v[0] for v in t[(1, "B")].values()), 16.0)
        self.assertEqual(sum(v[1] for v in t[(1, "A")].values()), 21)
        self.assertEqual(sum(v[0] for v in t[(2, "C")].values()), 15.0)
        self.assertEqual(sum(v[0] for v in t[(2, "D")].values()), 13.0)

    def test_every_home_carries_a_cover_in_its_pack(self):
        sys.path.insert(0, os.path.join(om.HERE, "..", "pocket-kin"))
        import kin
        for m in kin.R("members"):
            if kin.covers(m["member"]):
                self.assertIn("When you work with no other model to check you:", kin.pack(m["member"], "box"), m["member"])


if __name__ == "__main__":
    unittest.main()
