"""Check the shipped Studio trace against the feed map and its offline copy."""
import csv
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
SUITE = HERE.parents[3] / "semantic-layer/ux/suite"


class ClaimOrigins(unittest.TestCase):
    def test_equipment(self):
        with (HERE / "rows/claim_feeds.csv").open(newline="", encoding="utf-8") as f:
            equipment = [r for r in csv.DictReader(f) if r["src"] == "D"]
        self.assertEqual([(r["feed"], r["raw"]) for r in equipment], [("CCLF6", "raw_cclf6")])

        js = (SUITE / "data-js/gw-trail.js").read_text(encoding="utf-8")
        offline, _ = json.JSONDecoder().raw_decode(js[js.index("{"):])
        with (SUITE / "data/gw-trail.csv").open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, offline["cols"])
            count = 0
            for row, values in zip(reader, offline["rows"], strict=True):
                if row["stage"] != "conform" or not row["ref"].startswith("D|"):
                    continue
                count += 1
                self.assertEqual(row["feed"], "CCLF6", row)
                self.assertIn(".ZC6", row["file"], row)
                self.assertGreater(int(row["line"]), 1)
                self.assertEqual(list(row.values()), list(map(str, values)))
            # Pin the shipped sample so a loss in both copies cannot pass.
            self.assertEqual(count, 594)   # the 201 robots Studio keeps (lite/rows/sample.csv); 1181 on the full 400


if __name__ == "__main__":
    unittest.main()
