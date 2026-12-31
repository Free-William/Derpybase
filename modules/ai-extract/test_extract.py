"""Checks for AI extracts: budgets hold, each gate rule rejects its known-bad SQL and passes its good one,
the truth is the sealed one, and the r1/r2 scores reproduce. Run: python modules/ai-extract/test_extract.py"""
import csv, hashlib, os, re, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extract  # noqa: E402


class Extract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, os.path.join(HERE, "extract.py"), "build"], check=True, capture_output=True)
        cls.conn = extract.connect()

    def test_budgets(self):
        for x in extract.rows(os.path.join(HERE, "out", "sizes.csv")):
            if x["budget"]:
                self.assertLessEqual(int(x["bytes"]), int(x["budget"]), x["recipe"])

    def test_protected_sections_stay(self):
        for rec in extract.r("recipes.csv"):
            text = open(os.path.join(HERE, "out", "extract-%s.md" % rec["id"]), encoding="utf-8").read()
            for s in filter(None, rec["protect"].split("|")):
                self.assertIn("## %s " % s, text, rec["id"])

    def test_rule_examples(self):
        rules = {x["id"]: x for x in extract.r("rules.csv")}
        ex = extract.r("rule_examples.csv")
        self.assertTrue({x["rule"] for x in ex} >= {k for k, v in rules.items() if v["check"] == "pattern"})
        for x in ex:
            flags, ok, _ = extract.gate({"sql": x["sql"], "cites": ["R01"]}, "R01", self.conn)
            self.assertTrue(ok, x["sql"])
            self.assertEqual("G3:" + x["rule"] in flags, x["expect"] == "flag", x["sql"])

    def test_empty_result_flags(self):
        flags, _, _ = extract.gate({"sql": "SELECT sum(paid) FROM gw_month WHERE month = '2026-12'", "cites": ["R07"]}, "R07", self.conn)
        self.assertIn("G5", flags)

    def test_cites_must_exist(self):
        flags, _, _ = extract.gate({"sql": "SELECT 1", "cites": ["gw-month.made_up"]}, "gw-month.paid", self.conn)
        self.assertIn("G2", flags)

    def test_truth_is_sealed(self):
        subprocess.run([sys.executable, os.path.join(HERE, "extract.py"), "truth"], check=True, capture_output=True)
        got = hashlib.sha256(open(os.path.join(HERE, "out", "truth.csv"), "rb").read()).hexdigest()
        for run in ("r1", "r2"):
            self.assertEqual(got, extract.rows(os.path.join(HERE, "trials", run, "seal.csv"))[0]["sha256"])

    def test_pack_is_the_superset(self):
        """The main layer (pack) holds every kind and attribute any projection reads, and every id an AI extract cites."""
        tall = extract.pack_rows(self.conn)
        have = {(k, a) for k, _, a, _ in tall}
        ids = {i for _, i, _, _ in tall}
        for p in extract.r("projections.csv"):
            for a in p["from_attr"].split("|"):
                self.assertIn((p["from_kind"], a), have, (p["target"], p["element"]))
        for rec in extract.r("recipes.csv"):
            text = open(os.path.join(HERE, "out", "extract-%s.md" % rec["id"]), encoding="utf-8").read()
            for line in text.splitlines():
                m = re.match(r"(flag:[\w-]+|R\d+|gw-[a-z]+\.\w+|HOLD-[A-Z-]+)\b", line)
                if m:
                    self.assertIn(m.group(1), ids, line)

    def test_scores_reproduce(self):
        for run in ("r1", "r2"):
            d = os.path.join(HERE, "trials", run)
            before = open(os.path.join(d, "summary.csv")).read()
            subprocess.run([sys.executable, os.path.join(HERE, "extract.py"), "score", d], check=True, capture_output=True)
            self.assertEqual(before, open(os.path.join(d, "summary.csv")).read())


if __name__ == "__main__":
    unittest.main()
