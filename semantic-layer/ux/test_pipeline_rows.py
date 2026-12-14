# SPDX-License-Identifier: Apache-2.0
"""Change the inputs and check the dictionary, kernel outcomes and explainer together."""
import csv
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import explain_bridge as eb
import pipeline_bridge as pb
import pipeline_rows as rules


class PipelineRows(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = shutil.copytree(rules.ROWS, Path(tmp.name) / "pipeline")

    def edit(self, file, old, new):
        path = self.folder / file
        s = path.read_text(encoding="utf-8")
        self.assertEqual(s.count(old), 1, old)
        path.write_text(s.replace(old, new), encoding="utf-8")

    def test_a_different_code_cannot_release_the_original_value(self):
        self.edit("adjustments.csv", ",sex,U,", ",sex,V,")
        _, _, _, patches, _ = rules.load(pb.INPUTS, self.folder)
        with patch.object(pb, "PATCHES", patches), patch.object(pb, "FIXES", ("sex_u",)):
            self.assertEqual(pb.term_spec()["sex"].allowed, "M|F")
            self.assertEqual(pb.term_spec({"sex_u"})["sex"].allowed, "M|F|V")
            gate = eb.build()["gate"]
            self.assertEqual(gate["patches"]["sex_u"]["sex"]["allowed"], "M|F|V")
            held, = [h for h in gate["holds"] if h["attr"] == "sex"]
            self.assertEqual(held["value"], "U")
            self.assertIsNone(held["release"])

    def test_mapping_matches_the_union_of_real_headers(self):
        for table, sources in pb.MAPPINGS.items():
            for source, mapping in sources.items():
                seen = set()
                for path in Path(pb.INPUTS).glob(f"{source.lower()}_*{table[:4]}*.csv"):
                    with path.open(encoding="utf-8", newline="") as f:
                        seen.update(next(csv.reader(f)))
                self.assertFalse(mapping.keys() - seen, (table, source, mapping.keys() - seen))
        for spelling in ("paid_amt", "paid_amount"):
            self.assertEqual(pb.LINE["BB"][spelling], "line_paid_total")

    def test_bad_configuration_names_the_file(self):
        for file, old, new in [
            ("terms.csv", ",ALL:bill_kind,", ",ALL:missing,"),
            ("terms.csv", ",code,,M|F,", ",text,,M|F,"),
            ("terms.csv", ",BB|HW|EC,", ",BB|HW|EC|XX,"),
            ("mappings.csv", "header,BB,statement_from,svc_from", "header,BB,statement_from,svc_to"),
            ("mappings.csv", "lines,BB,paid_amount,", "lines,BB,paid_amt,"),
            ("mappings.csv", "eligibility,HW,sex,sex", "eligibility,HW,sex,typo"),
            ("adjustments.csv", ",sex,U,", ",sex,M,"),
            ("adjustments.csv", ",sex,U,", ",sex,U,meaning"),
            ("adjustments.csv", ",bb_line_status,SUSP-RVW,", ",sex,Q,"),
            ("adjustments.csv", "zip_pad,intake,", "zip_pad,typo,"),
            ("adjustments.csv", "yes,sex,U,\n", "yes,sex,U\n"),
            ("adjustments.csv", "yes,sex,U,\n", "yes,sex,U,,extra\n"),
        ]:
            with self.subTest(old=old):
                self.edit(file, old, new)
                with self.assertRaisesRegex(ValueError, "mappings.csv" if "XX" in new else file):
                    rules.load(pb.INPUTS, self.folder)
                shutil.copy(rules.ROWS / file, self.folder / file)

    def test_duplicate_check_is_refused(self):
        self.edit("checks.csv", ",interval,", ",blank,")
        with self.assertRaisesRegex(ValueError, "checks.csv"):
            eb.gate_rules(self.folder)

    def test_unknown_hold_names_the_missing_check_and_batch(self):
        with patch.object(pb, "FIXES", ()), patch.object(eb, "gate_rules", return_value=({}, [])):
            with self.assertRaisesRegex(ValueError, "checks.csv.*HOLD-UNKNOWN-CODE.*ELIG-A-BB"):
                eb.build()


if __name__ == "__main__":
    unittest.main()
