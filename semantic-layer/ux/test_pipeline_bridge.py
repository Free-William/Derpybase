# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witnesses for pipeline_bridge.py (DRAFT). Run: python -m unittest test_pipeline_bridge   (from this folder)

They check that the page shows what the kernel did, not what we hoped it did: the refusal is a real refusal, holds
carry the kernel's codes, the two-clock counts come from the kernel's own believed(), and the page reuses Studio's
stylesheet and chart functions instead of copies.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline_bridge as pb  # noqa: E402

k = pb.k


class PipelineBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn, cls.it, cls.log, cls.manifest = pb.run()
        cls.data = pb.export(cls.conn, cls.it, cls.log, cls.manifest)
        cls.by = {x["batch"]: x for x in cls.log}

    def test_east_calder_first_attempt_is_refused_and_leaves_nothing(self):
        refused = self.by["ELIG-A-EC"]
        self.assertFalse(refused["ok"])
        self.assertTrue(all("is not a valid date" in r for r in refused["reasons"]))
        n = self.conn.execute("SELECT COUNT(*) FROM store WHERE admitted_in = 'ELIG-A-EC'").fetchone()[0]
        self.assertEqual(n, 0, "a refused unit must leave no store rows (C7)")
        steps = k.receipts(self.conn, "run:ELIG-A-EC")
        self.assertEqual(steps[-1][1], "refuse admission unit", "the refusal receipt survives")

    def test_re_admission_is_a_new_batch_after_a_recorded_decision(self):
        self.assertTrue(self.by["ELIG-A-EC.r2"]["ok"])
        d = self.conn.execute("SELECT decided_by FROM decisions WHERE decision_id = 'D-PIPE-01'").fetchone()
        self.assertIn("not a person", d[0], "a scripted rule must never be presented as a person's decision")

    def test_every_other_unit_is_admitted(self):
        self.assertEqual([x["batch"] for x in self.log if not x["ok"]], ["ELIG-A-EC"])

    def test_holds_use_kernel_codes_and_keep_evidence(self):
        codes = {h[6] for h in self.data["holds"]}
        self.assertTrue(codes <= {"HOLD-UNKNOWN-CODE", "HOLD-BLANK", "HOLD-CONFLICT"}, codes)
        self.assertTrue(all(h[2] and h[3] for h in self.data["holds"]), "every hold names its source row and entity")

    def test_two_meanings_stay_two_keys(self):
        heron = self.conn.execute("SELECT COUNT(*) FROM current WHERE attr = 'paid_total' AND source LIKE 'HW %'").fetchone()[0]
        others = self.conn.execute("SELECT COUNT(*) FROM current WHERE attr = 'paid_delta' AND source NOT LIKE 'HW %'").fetchone()[0]
        self.assertEqual((heron, others), (0, 0), "Heronwood deltas and other payers' totals must not share a key (C8)")

    def test_two_clock_counts_come_from_believed(self):
        for c in self.data["cutoffs"]:
            n = sum(1 for r in k.believed(self.conn, c["as_of_utc"]) if r[0].startswith("clm:") and r[1] == "svc_from")
            self.assertEqual(n, sum(self.data["known"][c["cutoff_id"]].values()))
        ye, final = self.data["known"]["CUT-2024-YE"], self.data["known"]["CUT-FINAL"]
        self.assertLess(sum(ye.values()), sum(final.values()), "later loads add claim versions")

    def test_never_reads_the_planted_list(self):
        src = open(os.path.join(HERE, "pipeline_bridge.py")).read()
        self.assertNotIn("planted_cases", src)
        self.assertNotIn('"planted"', src)

    def test_page_reuses_studio(self):
        page = open(os.path.join(HERE, "pipeline_app.html")).read()
        self.assertIn("/*STUDIO_CSS*/", page)
        self.assertNotIn("function vizSankey(", page, "the Sankey comes from app.html at build time, not a copy")
        app = open(os.path.join(HERE, "app.html")).read()
        js = app[app.index("<script>", app.index('id="bi-export"')) + 8: app.rindex("</script>")]
        for name in ("vizSankey", "vizSankey3D", "s3dLayout", "s3dStep", "heatCol"):
            self.assertTrue(pb.studio_function(js, name).startswith("function " + name))


if __name__ == "__main__":
    unittest.main()
