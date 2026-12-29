"""C86 F6. Compare exported access with a dated, authorized read."""
import csv
import os
import tempfile
from unittest.mock import patch
from test_accounts import NOW, TODAY, ac, rt, unittest


class RightsScope(unittest.TestCase):
    def setUp(self):
        self.c = ac.demo()

    def test_read_defaults_to_acting_day(self):
        def read(on):
            return rt.read(self.c, "user:bob", "claim", "project:claims", NOW, on=on, record=False)
        self.assertEqual(len(read(None)["rows"]), len(read(TODAY)["rows"]))
        self.assertGreater(len(read("2026-11-15")["rows"]), len(read(None)["rows"]))

    def test_inactive_account(self):
        self.assertTrue(rt.read(self.c, "user:frank", "claim", "project:claims", NOW)["refused"])

    def test_writers(self):
        with tempfile.TemporaryDirectory() as out:
            power = rt.write_powerbi(self.c, "claim", "Claims", out, NOW)
            tab = rt.write_tableau(self.c, "claim", "claim.id", out, NOW)
            for name in ("Entitlements.csv", "Entitlements (exact).csv"):
                with open(os.path.join(out, name)) as f:
                    rows = list(csv.DictReader(f))
                logins = {r["Login"] for r in rows}
                self.assertIn("bob@heronwood.example", logins)
                self.assertNotIn("frank@heronwood.example", logins)
                self.assertFalse(any(r["Login"] == "bob@heronwood.example" and r.get("Value") == "North"
                                     for r in rows))
            self.assertNotIn("frank@heronwood.example", tab["columns"])
            self.assertFalse(any("frank@heronwood.example" in r["members"] for r in power["roles"].values()))

    def test_no_capability_no_export(self):
        with patch.object(rt.Rights, "can", return_value={"allowed": False}), tempfile.TemporaryDirectory() as out:
            self.assertFalse(rt.write_powerbi(self.c, "claim", "Claims", out, NOW)["roles"])
            self.assertFalse(rt.write_tableau(self.c, "claim", "claim.id", out, NOW)["pairs"])

    def aggregate(self, groups):
        snap = rt.Rights(self.c, NOW, TODAY)
        snap.data["claim"] = {str(i): {"claim.region": g, "claim.amount": "5"} for i,g in enumerate(groups)}
        with patch.object(rt, "Rights", return_value=snap), patch.object(snap, "visible", return_value={
                e: {"visible": True} for e in snap.data["claim"]}):
            return rt.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.region", "project:claims", NOW)

    def test_all_suppressed(self):
        self.assertIsNone(self.aggregate(["East"])["total"])

    def test_missing_group(self):
        # both cells are under min_cell; dana may only aggregate claim.region, so their keys are withheld (C86 RT-01)
        self.assertEqual(self.aggregate(["East", None])["cells"], {"(suppressed 1)": None, "(suppressed 2)": None})
