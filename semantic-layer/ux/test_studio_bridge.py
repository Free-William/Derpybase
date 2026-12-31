# SPDX-License-Identifier: Apache-2.0
"""Exercise the real Studio draft without overwriting generated files."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import studio_bridge as bridge  # noqa: E402


class StudioBridge(unittest.TestCase):
    def test_rejected_field_round_trip(self):
        with tempfile.TemporaryDirectory(dir=HERE) as folder:
            script = shutil.copy(HERE / "make_dictionary.py", folder)
            subprocess.run([sys.executable, script], check=True)
            draft = json.loads((Path(folder) / "dictionary.json").read_text(encoding="utf-8"))
        conn = bridge.load_into_store(draft)
        self.addCleanup(conn.close)
        model = bridge.to_studio(conn, draft)
        fields = {f["id"]: f for f in model["sem_fields"]}
        with (HERE / "rows/studio_bridge.csv").open(encoding="utf-8", newline="") as source:
            cases = list(csv.DictReader(source))
        self.assertTrue(cases)
        for case in cases:
            fid = case["field"]
            with self.subTest(field=fid):
                original = next(f for f in draft["sem_fields"] if f["id"] == fid)
                self.assertEqual(fields[fid], original)
                for key in ("status", "approval", "deprecated_by"):
                    self.assertEqual(fields[fid][key], case[key])
                reviews = conn.execute("SELECT value, approval FROM current WHERE entity=? AND attr=?",
                                       ("field:" + fid, bridge.sl.P + "review")).fetchall()
                self.assertEqual(reviews, [(case["approval"], case["review_approval"])])
        self.assertEqual(bridge.diff(draft, model), [])


if __name__ == "__main__":
    unittest.main()
