# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The prose counts of the stage-A kernel run must be the run's counts (audit3 CW-P1-2).

STATUS.md, README.md and docs 16, 17 and 26 quote counts from one kernel run on the frozen stage-A inputs. They had
drifted from pipeline.json after the kernel's 12-25 fixes while the bridge tests sat red and row-skipped. This test runs
the kernel the way tall_table_bridge does, takes every quoted count from that run (and from pipeline.json's truth
table, which test_pipeline_bridge checks against the kernel), and requires each sentence to carry exactly those numbers.
Run: python test_audit3_prose_counts.py   (from this folder)
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import pipeline_bridge as pb  # noqa: E402
import tall_table_bridge as tb  # noqa: E402


def n(x):
    return "{:,}".format(x)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


class ProseCounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        conn, it, log, _ = pb.run()
        try:
            cls.d = tb.build(conn, it, log)
        finally:
            conn.close()
        with open(os.path.join(HERE, "pipeline.json"), encoding="utf-8") as f:
            cls.p = json.load(f)
        d = cls.d
        cls.facts = d["store_rows"] - d["intake_kinds"]["dictionary"]
        cls.kinds = {c["kind"]: c["rows"] for c in d["composition"]}
        cls.things = {c["kind"]: c["things"] for c in d["composition"]}

    def has(self, rel, *parts):
        text = read(rel)
        for part in parts:
            self.assertTrue(part in text, "%s should say %r (from the kernel run)" % (rel, part))

    def test_store_rows_match_pipeline_json(self):
        self.assertEqual(self.d["store_rows"], self.p["generated"]["store_rows"])
        self.assertEqual(self.d["intake_fate"]["admitted"] + self.d["trim_parts"], self.d["store_rows"])

    def test_status_row(self):
        tests = sum(open(os.path.join(HERE, f), encoding="utf-8").read().count("\n    def test_")
                    for f in ("test_architecture_bridge.py", "test_tall_table_bridge.py"))
        self.has("STATUS.md", "(%s intake rows, %s store rows" % (n(self.d["intake_rows"]), n(self.d["store_rows"])),
                 "%d bridge tests pass" % tests)

    def test_readme_held_share(self):
        d = self.d
        share = 100.0 * d["holds"] / d["intake_rows"]
        self.has("README.md", "%s of %s rows (about %.2f%%) were held for a person" % (d["holds"], n(d["intake_rows"]), share))

    def test_doc17(self):
        d, k = self.d, self.kinds
        ik = d["intake_kinds"]
        self.has("docs/17-the-whole-architecture.md",
                 "2,204 rows end as %s admitted facts; %.2f per row" % (n(self.facts), self.facts / d["rows_in"]),
                 "%d values held for a person (%d by the kernel's gate, %d by the adapter at staging)"
                 % (d["holds"] + d["holds_intake"], d["holds"], d["holds_intake"]),
                 "One tall table: %s rows (%s facts plus %s dictionary rows)" % (n(d["store_rows"]), n(self.facts), ik["dictionary"]),
                 "| %s: %s facts, %s links, %s dictionary rows |" % (n(d["intake_rows"]), n(ik["facts"]), ik["links"], ik["dictionary"]),
                 "| Admitted to the tall table | %s |" % n(d["store_rows"]),
                 "| Refused: East Calder's first eligibility file, re-sent and then admitted | %s |" % d["intake_fate"]["refused unit"],
                 "| Repeats of facts already known | %s |" % d["intake_fate"]["unchanged"],
                 "| Held for a person at the gate | %d (plus %d held by the adapter before intake) |" % (d["holds"], d["holds_intake"]),
                 "claim versions %s · claim lines %s · members %s · links %s · dictionary %s"
                 % (n(k["clm"]), n(k["line"]), n(k["mbr"]), k["edge"], k["term"]),
                 "| %s approved · %s proposed" % (n(d["approvals"]["approved"]), d["approvals"]["proposed"]),
                 " / ".join(str(c["claims"]) for c in d["known"]),
                 "The %d dots that drop into the held tray" % (d["holds"] + d["holds_intake"]))

    def test_doc26_gate_preset(self):
        f = self.d["intake_fate"]
        staged = f["admitted"] - self.d["intake_kinds"]["dictionary"] + f["unchanged"] + f["held"] + f["refused unit"]
        self.has("docs/26-every-row.md", "all %s values staged" % n(staged),
                 "%s values became store rows; %d repeated something already known; %d were held with a code; %d went back"
                 % (n(self.facts), f["unchanged"], f["held"], f["refused unit"]))

    def test_doc16_truth_table(self):
        t = self.p["truth"]
        left = ", ".join("%d %s" % (v, c) for c, v in sorted(t["all_fixes"]["holds"].items()))
        self.has("docs/16-studio-the-whole-road.md",
                 "%s store rows, %d links (%d link rows) and %d holds at the gate, plus %d values held at intake"
                 % (n(self.d["store_rows"]), self.things["edge"], self.kinds["edge"], self.d["holds"], self.d["holds_intake"]),
                 "| All five together | | %s remain |" % left,
                 "| Strict approval policy | policy | 0 data rows approved; %s proposed |" % n(t["strict_policy"]["proposed"]))

    def test_other_quotes(self):
        self.has("docs/cost-estimate/spec.md",
                 "%s intake rows and %s store rows" % (n(self.d["intake_rows"]), n(self.d["store_rows"])))
        self.has("semantic-layer/ux/hybrids/README.md",
                 "(%s intake rows, %s tall rows" % (n(self.d["intake_rows"]), n(self.d["store_rows"])))


if __name__ == "__main__":
    unittest.main()
