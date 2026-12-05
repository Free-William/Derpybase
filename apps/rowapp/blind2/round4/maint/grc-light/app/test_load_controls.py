"""T1 checks: the control-library load. Run: python3 test_load_controls.py"""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))
import rowapp  # noqa: E402


def read_report():
    with open(os.path.join(HERE, "out", "control_load_report.txt"), encoding="utf-8") as f:
        return f.read()


def store_value(data, entity, attr):
    rows = [r for r in data["store"] if r["entity"] == entity and r["attr"] == attr and r["superseded_at"] in (None, "")]
    return rows[-1]["value"] if rows else None


class LoadControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn, cls.data = rowapp.build(os.path.join(HERE, "pack"))

    def test_ac01_keeps_hand_entry_and_conflict_is_reported(self):
        self.assertEqual(store_value(self.data, "control:AC-01", "frequency"), "Quarterly")
        report = read_report()
        self.assertIn("control:AC-01", report)
        self.assertIn("frequency: stored 'Quarterly', file 'Annual'", report)

    def test_rejected_rows_have_reasons(self):
        report = read_report()
        self.assertIn("line 4 AC-03: owner_email is blank", report)
        self.assertIn("line 8 BC-02: framework_ref 'NIST-CSF-RC.RP.9' is not set up", report)
        self.assertIn("line 12 VM-01: frequency 'Continuous' is not a known frequency", report)
        for cid in ("control:AC-03", "control:BC-02", "control:VM-01"):
            self.assertFalse([r for r in self.data["store"] if r["entity"] == cid], cid)

    def test_ac02_created_once(self):
        kinds = [r for r in self.data["store"] if r["entity"] == "control:AC-02" and r["attr"] == "kind"]
        self.assertEqual(len(kinds), 1)

    def test_values_after_load(self):
        self.assertEqual(store_value(self.data, "control:BC-01", "last_tested"), "2026-04-15")
        self.assertEqual(store_value(self.data, "control:VM-02", "frequency"), "Quarterly")
        self.assertEqual(store_value(self.data, "control:FN-02", "status"), "Retired")
        self.assertEqual(store_value(self.data, "control:DP-01", "status"), "Draft")

    def test_reload_creates_nothing(self):
        os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
        tmp = tempfile.mkdtemp(dir=os.path.join(HERE, "out"))
        try:
            dst = os.path.join(tmp, "app")
            shutil.copytree(HERE, dst, ignore=shutil.ignore_patterns("out", "__pycache__", ".git"))
            path = os.path.join(dst, "pack", "control_load.csv")
            with open(path, encoding="utf-8") as f:
                before = f.read()
            subprocess.run([sys.executable, os.path.join(dst, "pack", "load_controls.py")], check=True,
                           stdout=subprocess.DEVNULL)
            with open(path, encoding="utf-8") as f:
                after = f.read()
            self.assertEqual(before, after)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
