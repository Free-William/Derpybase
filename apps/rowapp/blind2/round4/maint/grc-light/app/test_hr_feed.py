"""T13 checks: the HR feed never silently overrides a person's owner. Run: python3 test_hr_feed.py"""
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


def owner_of(app, cid):
    conn, data = rowapp.build(os.path.join(app, "pack"))
    rows = [r for r in data["store"] if r["entity"] == "control:" + cid and r["attr"] == "owner" and not r["superseded_at"]]
    return rows[-1]["value"], rows[-1]["source"]


def run(app, *args):
    return subprocess.run([sys.executable] + list(args), cwd=app, check=True, capture_output=True, text=True).stdout


class HrFeed(unittest.TestCase):
    def setUp(self):
        os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
        self.tmp = tempfile.mkdtemp(dir=os.path.join(HERE, "out"))
        self.app = os.path.join(self.tmp, "app")
        shutil.copytree(HERE, self.app, ignore=shutil.ignore_patterns("out", "__pycache__", ".git"))
        self.feed = os.path.join(self.tmp, "feed.csv")
        with open(self.feed, "w", newline="", encoding="utf-8") as f:
            f.write("control_id,owner_email\nAC-01,hr-ops@corp.example\nAC-02,hr-ops@corp.example\n")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_disagreement_is_listed_and_not_written(self):
        out = run(self.app, "pack/hr_feed_load.py", self.feed)
        self.assertIn("AC-01: stored 'it-security@corp.example' (source: entered by hand at go-live); feed 'hr-ops@corp.example'", out)
        self.assertEqual(owner_of(self.app, "AC-01")[0], "it-security@corp.example")
        with open(os.path.join(self.app, "pack", "hr_conflicts.csv"), encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r["control_id"] for r in rows], ["AC-01"])
        self.assertEqual(rows[0]["status"], "open")

    def test_agreeing_row_is_skipped(self):
        out = run(self.app, "pack/hr_feed_load.py", self.feed)
        self.assertIn("Agree with the stored owner, skipped (1): AC-02", out)

    def test_keep_records_who_and_when(self):
        run(self.app, "pack/hr_feed_load.py", self.feed)
        run(self.app, "pack/hr_resolve.py", "AC-01", "keep", "--by", "person:owen")
        self.assertEqual(owner_of(self.app, "AC-01")[0], "it-security@corp.example")
        conn, data = rowapp.build(os.path.join(self.app, "pack"))
        vals = {r["attr"]: r["value"] for r in data["store"] if r["entity"] == "control:AC-01" and not r["superseded_at"]}
        self.assertEqual((vals["owner_decision"], vals["owner_decided_by"]), ("keep", "person:owen"))
        self.assertTrue(vals["owner_decided_on"])

    def test_feed_decision_takes_the_feed_owner_with_a_record(self):
        run(self.app, "pack/hr_feed_load.py", self.feed)
        run(self.app, "pack/hr_resolve.py", "AC-01", "feed", "--by", "person:owen")
        owner, source = owner_of(self.app, "AC-01")
        self.assertEqual(owner, "hr-ops@corp.example")
        self.assertIn("resolved by person:owen", source)

    def test_resolving_twice_is_refused(self):
        run(self.app, "pack/hr_feed_load.py", self.feed)
        run(self.app, "pack/hr_resolve.py", "AC-01", "keep", "--by", "person:owen")
        with self.assertRaises(subprocess.CalledProcessError):
            run(self.app, "pack/hr_resolve.py", "AC-01", "feed", "--by", "person:owen")


if __name__ == "__main__":
    unittest.main()
