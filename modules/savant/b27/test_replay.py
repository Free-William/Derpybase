# SPDX-License-Identifier: Apache-2.0
import csv
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import savant


class TestReplay(unittest.TestCase):
    def test_saved_rows_and_native_proposals(self):
        saved = (HERE / "results.csv").read_text(encoding="utf-8")
        self.assertEqual(saved, subprocess.check_output(
            [sys.executable, str(HERE / "replay.py")], text=True))
        model = savant.Savant()
        rows = list(csv.DictReader(saved.splitlines()))
        for row in rows:
            col = {"name": row["column"], "type": row["type"],
                   "values": list(map(float, row["sample"].split()))}
            proposals = model.propose({"tables": [{"name": "observations", "columns": [col]}]})
            self.assertEqual([p["value"] for p in proposals if p["attr"] == "summarize"],
                             [row["learned"]], row["column"])
        for scale, expected in [("1", [7, 10, 7]), ("10", [9, 10, 7])]:
            group = [r for r in rows if r["scale"] == scale]
            self.assertEqual(len(group), 12)
            self.assertEqual([sum(r[k] == r["expected"] for r in group)
                              for k in ("learned", "rule", "masked")], expected)
