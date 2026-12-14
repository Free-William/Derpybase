# SPDX-License-Identifier: Apache-2.0
"""Tests for testing/os-gates.csv and testing/check_os_gates.py."""
import io
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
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

        row_no_lf = dict(row_ok, id="demo-no-lf", check_path="")
        ok3, detail3, _ = cg.run_gate(row_no_lf, repo=d, lf_only=True)
        self.assertFalse(ok3)
        self.assertIn("no LF check_path", detail3)

    def test_unknown_gate_id_and_empty_selection_fail_nonzero(self):
        err = io.StringIO()
        with redirect_stderr(err):
            rc = cg.main(["--only", "studio-embed-typo"])
        self.assertEqual(rc, 2)
        self.assertIn("studio-embed-typo", err.getvalue())

        err_list = io.StringIO()
        with redirect_stderr(err_list):
            rc_list = cg.main(["--list", "--only", "studio-embed-typo"])
        self.assertEqual(rc_list, 2)
        self.assertIn("studio-embed-typo", err_list.getvalue())

        # Valid ID excluded by --self-contained -> empty execution selection must fail non-zero
        err_empty = io.StringIO()
        with redirect_stderr(err_empty):
            rc_empty = cg.main(["--self-contained", "--only", "mod-savant"])
        self.assertEqual(rc_empty, 2)
        self.assertIn("0 gates", err_empty.getvalue())

        # Valid ID without a check_path in --check-lf-only mode must fail non-zero instead of passing vacuously
        err_lf = io.StringIO()
        with redirect_stderr(err_lf):
            rc_lf = cg.main(["--check-lf-only", "--only", "mutate-runner"])
        self.assertEqual(rc_lf, 2)
        self.assertIn("0 gates", err_lf.getvalue())

        out_lf_list = io.StringIO()
        with redirect_stdout(out_lf_list):
            rc_lf_list = cg.main(["--check-lf-only", "--list"])
        self.assertEqual(rc_lf_list, 0)
        self.assertIn("studio-embed-lf", out_lf_list.getvalue())
        self.assertNotIn("mutate-runner", out_lf_list.getvalue())

        out_list = io.StringIO()
        with redirect_stdout(out_list):
            rc_ok = cg.main(["--list"])
        self.assertEqual(rc_ok, 0)
        self.assertIn("studio-embed-lf", out_list.getvalue())


if __name__ == "__main__":
    unittest.main()
