# SPDX-License-Identifier: Apache-2.0
"""Tests for testing/os-gates.csv and testing/check_os_gates.py."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import check_os_gates as cg  # noqa: E402


class OSGates(unittest.TestCase):
    def test_os_gates_rows_are_valid_and_point_at_real_paths(self):
        rows = cg.load_gates()
        ids = {r["id"] for r in rows}
        self.assertTrue({"mutate-runner", "studio-embed-lf", "repo-mirror"} <= ids)
        for r in rows:
            self.assertTrue((REPO / r["suite"]).exists(), (r["id"], r["suite"]))
            self.assertTrue((REPO / r["cwd"]).is_dir(), (r["id"], r["cwd"]))

    def test_check_lf_catches_crlf_and_accepts_lf(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        lf_file = d / "lf.html"
        crlf_file = d / "crlf.html"
        lf_file.write_bytes(b"line1\nline2\n")
        crlf_file.write_bytes(b"line1\r\nline2\r\n")
        self.assertEqual(cg.check_lf(lf_file), (True, 0))
        self.assertEqual(cg.check_lf(crlf_file), (False, 2))

    def test_run_gate_enforces_command_and_lf_check(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        row_ok = {
            "id": "demo-ok", "suite": "x", "cwd": ".", "must_pass_windows": "true",
            "line_endings": "lf", "check_path": "out.txt", "why": "test",
            "command": "python -c \"open('out.txt','w',newline='\\n').write('a\\nb\\n')\"",
        }
        ok, detail, _ = cg.run_gate(row_ok, repo=d)
        self.assertTrue(ok, detail)

        row_bad = dict(row_ok, id="demo-crlf",
                       command="python -c \"open('out.txt','wb').write(b'a\\r\\nb\\r\\n')\"")
        ok2, detail2, _ = cg.run_gate(row_bad, repo=d)
        self.assertFalse(ok2)
        self.assertIn("CRLF", detail2)


if __name__ == "__main__":
    unittest.main()
