#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for the row-driven review pre-pass (W04).

Covers:
  - Row schema, enum, uniqueness, and regex validation (`prepass.py check`)
  - Every security & portability hygiene rule (positive detection, `unless` allowlist,
    `tests_count=no` skip on test files, diff-only scoping ignoring untouched legacy lines)
  - Strict Python SyntaxError & SyntaxWarning detection with exact line numbers
  - CSV structural & primary-key integrity checks (ragged rows, duplicate headers, duplicate keys, CRLF)
  - Path routing via rows/suites.csv + auto-discovery of local tests and mutants.csv
  - Git temp-repo integration: merge-tree clean vs conflict, committed vs worktree mode,
    head-mismatch warning, canonical SHA-256 receipt determinism, Markdown & JSON rendering, CLI exit codes

    python tools/review-prepass/test_prepass.py
"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prepass  # noqa: E402


def git_ok(cwd, *args):
    proc = subprocess.run(
        ["git", "-C", cwd] + list(args),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return proc.stdout.strip()


class TempGitRepo(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="prepass_test_")
        git_ok(self.root, "init", "-q", "-b", "master")
        with open(os.path.join(self.root, ".git", "config"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write("[user]\n\temail = test@example.com\n\tname = Test User\n[core]\n\tautocrlf = false\n")
        self.write_bytes("README.md", b"# Demo Repo\n")
        git_ok(self.root, "add", "README.md")
        git_ok(self.root, "commit", "-q", "-m", "init")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def write_bytes(self, rel, data):
        full = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as fh:
            fh.write(data)
        return full

    def write_text(self, rel, text):
        return self.write_bytes(rel, text.encode("utf-8"))

    def commit_all(self, msg):
        git_ok(self.root, "add", "-A")
        git_ok(self.root, "commit", "-m", msg)


class RowValidationTests(unittest.TestCase):
    def test_real_rows_pass_validation(self):
        self.assertEqual(prepass.validate_rows(prepass.DEFAULT_ROWS), [])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = prepass.main(["check"])
        self.assertEqual(rc, 0)
        self.assertIn("ok: rows valid", buf.getvalue())

    def test_duplicate_id_and_bad_regex_rejected(self):
        tmp = tempfile.mkdtemp(prefix="prepass_rows_")
        try:
            shutil.copytree(prepass.DEFAULT_ROWS, os.path.join(tmp, "rows"))
            rows_dir = os.path.join(tmp, "rows")
            p = os.path.join(rows_dir, "hygiene.csv")
            with open(p, "a", encoding="utf-8", newline="\n") as fh:
                fh.write("H01,security,bogus,added_line,*.py,[unclosed,,,no,short\n")
            errs = prepass.validate_rows(rows_dir)
            joined = "\n".join(errs)
            self.assertIn("duplicate id 'H01'", joined)
            self.assertIn("unknown severity 'bogus'", joined)
            self.assertIn("invalid match regex", joined)
            self.assertIn("at least 4 words", joined)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_bad_header_rejected(self):
        tmp = tempfile.mkdtemp(prefix="prepass_hdr_")
        try:
            shutil.copytree(prepass.DEFAULT_ROWS, os.path.join(tmp, "rows"))
            rows_dir = os.path.join(tmp, "rows")
            p = os.path.join(rows_dir, "suites.csv")
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write("id,wrong_col,why\nS01,x,at least four words here\n")
            errs = prepass.validate_rows(rows_dir)
            self.assertTrue(any("header is" in e for e in errs), errs)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class HygieneAndSyntaxTests(TempGitRepo):
    def test_diff_scoped_ignores_untouched_legacy_line(self):
        # Legacy bad line committed on master
        self.write_text("app/legacy.py", "import os\nos.system('echo legacy')\n\ndef ok():\n    return 1\n")
        self.commit_all("add legacy")
        git_ok(self.root, "checkout", "-b", "feat")
        # Touch only a clean line; legacy line is NOT in the diff
        self.write_text("app/legacy.py", "import os\nos.system('echo legacy')\n\ndef ok():\n    return 2\n")
        self.commit_all("clean edit")
        report = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C01", "C02", "C03"])
        self.assertTrue(report["ok"], report["findings"])
        c03 = [c for c in report["checks"] if c["id"] == "C03"][0]
        self.assertEqual(c03["status"], "PASS")

    def test_security_and_hygiene_rules_catch_known_bad_and_respect_unless(self):
        git_ok(self.root, "checkout", "-b", "bad")
        self.write_text(
            "app/vuln.py",
            "import subprocess, pickle, tarfile\n"
            "subprocess.run('ls', shell=True)\n"
            "cur.execute(f'SELECT * FROM t WHERE id={x}')\n"
            "pickle.loads(blob)\n"
            "tarfile.open('a.tar').extractall('/tmp')\n"
            "api_key = 'sk_live_0123456789abcdef'\n"
            "breakpoint()\n"
            "open('foo.txt', 'r').read()\n"
            "subprocess.run(['git', 'diff', user_ref])\n",
        )
        self.write_text(
            "app/ui.js",
            "el.innerHTML = userInput;\n"
            "eval(code);\n"
            "const csp = \"Content-Security-Policy: script-src 'unsafe-inline'\";\n",
        )
        self.write_text(
            "app/allowed.py",
            "import subprocess\n"
            "subprocess.run('ls', shell=True)  # prepass:allow-shell\n"
            "open('foo.txt', 'r', encoding='utf-8').read()\n"
            "open('foo.bin', 'rb').read()\n"
            "subprocess.run(['git', 'diff', '--', user_ref])\n",
        )
        # Test file should NOT trigger tests_count=no rules like shell=True or open()
        self.write_text("app/test_vuln.py", "import os\nos.system('echo ok')\nopen('x.txt').read()\n")
        self.commit_all("add vulnerable samples")

        report = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C03"])
        self.assertFalse(report["ok"])
        rules_hit = {(f["rule"], f["path"]) for f in report["findings"]}
        for rid in ("H01", "H05", "H06", "H07", "H08", "H09", "H11", "H12"):
            self.assertIn((rid, "app/vuln.py"), rules_hit, "missing rule %s" % rid)
        for rid in ("H02", "H03", "H04"):
            self.assertIn((rid, "app/ui.js"), rules_hit, "missing rule %s" % rid)
        # Allowed file and test file must have zero findings
        self.assertEqual([f for f in report["findings"] if f["path"] == "app/allowed.py"], [])
        self.assertEqual([f for f in report["findings"] if f["path"] == "app/test_vuln.py"], [])

    def test_file_byte_rules_crlf_bom_non_utf8_and_conflict_marker(self):
        git_ok(self.root, "checkout", "-b", "bytes")
        self.write_bytes("app/crlf.py", b"x = 1\r\n")
        self.write_bytes("fixtures/sample_crlf.csv", b"a,b\r\n1,2\r\n")
        self.write_bytes("app/bom.csv", b"\xef\xbb\xbfa,b\n1,2\n")
        self.write_bytes("app/bad.py", b"x = '\xff'\n")
        self.write_bytes("app/win.ps1", b"Write-Host 'ok'\r\n")
        self.write_text("app/conflict.md", "<<<<<<< HEAD\nfoo\n=======\nbar\n>>>>>>> other\n")
        self.commit_all("add byte issues")

        report = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C03"])
        rules_hit = {(f["rule"], f["path"]) for f in report["findings"]}
        self.assertIn(("H14", "app/crlf.py"), rules_hit)
        self.assertNotIn(("H14", "fixtures/sample_crlf.csv"), rules_hit)
        self.assertNotIn(("H14", "app/win.ps1"), rules_hit)
        self.assertIn(("H15", "app/bom.csv"), rules_hit)
        self.assertIn(("H16", "app/bad.py"), rules_hit)
        self.assertIn(("H10", "app/conflict.md"), rules_hit)

    def test_syntax_warning_and_error_detected_with_line(self):
        git_ok(self.root, "checkout", "-b", "syn")
        # Identity comparison with a literal emits SyntaxWarning across Python 3.8-3.13+.
        self.write_text("app/warn.py", "x = 1\nif x is 1:\n    pass\n")
        self.write_text("app/broken.py", "x = (\n")
        self.commit_all("add portable syntax warning and syntax error")
        report = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C02"])
        self.assertFalse(report["ok"])
        by_path = {f["path"]: f for f in report["findings"]}
        self.assertIn("app/warn.py", by_path)
        self.assertEqual(by_path["app/warn.py"]["line"], 2)
        self.assertIn("SyntaxWarning", by_path["app/warn.py"]["detail"])
        self.assertIn("app/broken.py", by_path)
        self.assertIn("SyntaxError", by_path["app/broken.py"]["detail"])
        if sys.version_info >= (3, 12):
            self.write_text("app/esc.py", "x = 1\npat = '\\d+'\n")
            self.commit_all("add invalid escape")
            r_esc = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C02"])
            esc_hits = [f for f in r_esc["findings"] if f["path"] == "app/esc.py"]
            self.assertEqual(len(esc_hits), 1)
            self.assertEqual(esc_hits[0]["line"], 2)
            self.assertIn("SyntaxWarning", esc_hits[0]["detail"])

    def test_h02_empty_innerhtml_both_spellings_and_nonempty_control(self):
        git_ok(self.root, "checkout", "-b", "h02")
        self.write_text(
            "app/clear.js",
            "el.innerHTML = '';\n"
            "el.innerHTML='';\n"
            "el.innerHTML = \"\";\n"
            "el.outerHTML = ``;\n",
        )
        self.write_text(
            "app/dirty.js",
            "el.innerHTML = userInput;\n"
            "el.innerHTML = '<b>x</b>';\n",
        )
        self.commit_all("h02 innerHTML variants")
        report = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C03"])
        self.assertFalse(report["ok"])
        self.assertEqual([f for f in report["findings"] if f["path"] == "app/clear.js"], [])
        dirty_hits = [f for f in report["findings"] if f["path"] == "app/dirty.js" and f["rule"] == "H02"]
        self.assertEqual(len(dirty_hits), 2, dirty_hits)

    def test_unresolved_refs_block_and_exit_nonzero(self):
        git_ok(self.root, "checkout", "-b", "broken_ctrl")
        self.write_text("app.py", "x = (\n")
        self.commit_all("add broken app.py")

        # Clean control: HOLD with C02 FAIL
        ctrl = prepass.run_prepass(self.root, base="HEAD^", head="HEAD", only=["C01", "C02"])
        self.assertFalse(ctrl["ok"])
        self.assertIn("HOLD", ctrl["verdict"])

        # Bad --base and bad --head must each FAIL C01, return HOLD, and exit 1 on CLI
        for args, needle in (
            (["--root", self.root, "--base", "does-not-exist", "--head", "HEAD", "--format", "json"], "unresolved --base"),
            (["--root", self.root, "--base", "HEAD^", "--head", "does-not-exist", "--format", "json"], "unresolved --head"),
        ):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = prepass.main(args)
            self.assertEqual(rc, 1, args)
            data = json.loads(buf.getvalue())
            self.assertFalse(data["ok"])
            self.assertIn("HOLD", data["verdict"])
            c01 = [c for c in data["checks"] if c["id"] == "C01"][0]
            self.assertEqual(c01["status"], "FAIL")
            self.assertIn(needle, c01["detail"])

        # Unrelated history surfaces unavailable merge-tree separately
        git_ok(self.root, "checkout", "--orphan", "orphan_branch")
        git_ok(self.root, "rm", "-rf", ".")
        self.write_text("other.py", "y = 1\n")
        self.commit_all("orphan root")
        r_unrel = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C01"])
        c01_u = [c for c in r_unrel["checks"] if c["id"] == "C01"][0]
        self.assertEqual(r_unrel["git"]["merge_clean"], "unavailable")
        self.assertEqual(c01_u["status"], "WARN")
        self.assertTrue(any("merge-tree check unavailable" in f["detail"] for f in c01_u["findings"]))

    def test_dirty_checkout_cannot_mask_broken_commit_and_inverse_dirty_case(self):
        # Case A: broken commit (x = (), repaired only on disk (x = 1)
        git_ok(self.root, "checkout", "-b", "dirty_mask")
        self.write_text("app.py", "x = (\n")
        self.commit_all("broken commit")
        self.write_text("app.py", "x = 1\n")  # disk-only repair

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_commit = prepass.main(["--root", self.root, "--base", "HEAD^", "--head", "HEAD", "--format", "json"])
        self.assertEqual(rc_commit, 1)
        data_commit = json.loads(buf.getvalue())
        self.assertFalse(data_commit["ok"])
        self.assertIn("HOLD", data_commit["verdict"])
        self.assertTrue(data_commit["git"]["worktree_dirty"])
        c02_commit = [c for c in data_commit["checks"] if c["id"] == "C02"][0]
        self.assertEqual(c02_commit["status"], "FAIL")

        # Explicit WORKTREE mode reads the repaired disk copy
        r_wt = prepass.run_prepass(self.root, base="HEAD^", head="WORKTREE", only=["C01", "C02"])
        self.assertTrue(r_wt["ok"], r_wt["findings"])
        c02_wt = [c for c in r_wt["checks"] if c["id"] == "C02"][0]
        self.assertEqual(c02_wt["status"], "PASS")

        # Case B (inverse): clean commit + passing test, broken dirty disk copy
        self.write_text("app.py", "x = 1\n")
        self.write_text(
            "pkg/test_ok.py",
            "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertEqual(1, 1)\n"
            "if __name__ == '__main__': unittest.main()\n",
        )
        self.commit_all("clean commit with test")
        r_clean = prepass.run_prepass(self.root, base="HEAD^", head="HEAD")
        self.assertEqual(r_clean["verdict"], "READY FOR AI-EDGE REVIEW")

        self.write_text("app.py", "x = (1 +\n")  # break disk differently from both HEAD^ and HEAD
        r_inv_commit = prepass.run_prepass(self.root, base="HEAD^", head="HEAD")
        c02_inv = [c for c in r_inv_commit["checks"] if c["id"] == "C02"][0]
        c05_inv = [c for c in r_inv_commit["checks"] if c["id"] == "C05"][0]
        self.assertEqual(c02_inv["status"], "PASS")
        self.assertEqual(c05_inv["status"], "INCOMPLETE")
        self.assertTrue(r_inv_commit["verdict"].startswith("INCOMPLETE"), r_inv_commit["verdict"])
        self.assertNotEqual(r_clean["receipt"], r_inv_commit["receipt"])

        r_inv_wt = prepass.run_prepass(self.root, base="HEAD^", head="WORKTREE")
        self.assertFalse(r_inv_wt["ok"])
        self.assertIn("HOLD", r_inv_wt["verdict"])

    def test_unicode_spaced_paths_and_unreadable_live_file(self):
        git_ok(self.root, "config", "core.quotePath", "true")
        git_ok(self.root, "checkout", "-b", "unicode_paths")
        self.write_text("caf\u00e9.py", "x = (\n")
        self.write_text("app/caf\u00e9 ui.js", "eval('1+1');\n")
        self.commit_all("broken unicode python and js")

        r_bad = prepass.run_prepass(self.root, base="HEAD^", head="HEAD", only=["C01", "C02", "C03"])
        self.assertFalse(r_bad["ok"])
        self.assertIn("caf\u00e9.py", r_bad["git"]["changed_files"])
        c02 = [c for c in r_bad["checks"] if c["id"] == "C02"][0]
        c03 = [c for c in r_bad["checks"] if c["id"] == "C03"][0]
        self.assertEqual(c02["status"], "FAIL")
        self.assertEqual(c03["status"], "FAIL")

        # Fix broken files and add a spaced test filename; auto-discovery must pass argv without splitting
        self.write_text("caf\u00e9.py", "x = 1\n")
        self.write_text("app/caf\u00e9 ui.js", "const ok = 1;\n")
        self.write_text(
            "pkg/test_with space.py",
            "import unittest\nclass S(unittest.TestCase):\n    def test_sp(self): self.assertTrue(True)\n"
            "if __name__ == '__main__': unittest.main()\n",
        )
        self.write_text("my pkg/mod.py", "VAL = 1\n")
        self.write_text(
            "my pkg/test_mod.py",
            "import unittest\nclass M(unittest.TestCase):\n    def test_m(self): self.assertTrue(True)\n"
            "if __name__ == '__main__': unittest.main()\n",
        )
        self.commit_all("clean unicode and spaced test")
        r_good = prepass.run_prepass(self.root, base="master", head="HEAD")
        self.assertTrue(r_good["ok"], r_good["findings"])
        c05 = [c for c in r_good["checks"] if c["id"] == "C05"][0]
        self.assertEqual(c05["status"], "PASS", c05)

        # Unreadable live file must FAIL C02/C03/C04, never silently pass
        fake_ctx = {
            "root": self.root,
            "worktree_mode": True,
            "head_sha": "",
            "live_files": ["missing.py", "missing.csv"],
            "added_lines": {},
        }
        s2, _, f2 = prepass.check_syntax_warnings(fake_ctx)
        s3, _, f3 = prepass.check_diff_hygiene(fake_ctx, prepass.load_table(prepass.DEFAULT_ROWS, "hygiene.csv")[1])
        s4, _, f4 = prepass.check_csv_integrity(fake_ctx, prepass.load_table(prepass.DEFAULT_ROWS, "csv_rules.csv")[1])
        self.assertEqual((s2, s3, s4), ("FAIL", "FAIL", "FAIL"))
        self.assertTrue(all("unreadable" in f[0]["detail"] for f in (f2, f3, f4)))

    def test_derpish_raw_sum_warning(self):
        git_ok(self.root, "checkout", "-b", "derp")
        self.write_text("modules/derpish/calc.py", "def tot(xs):\n    return sum(xs)\n")
        self.commit_all("raw sum in derpish")
        report = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C03"])
        self.assertTrue(report["ok"])  # warn, not block
        self.assertIn("H13", [f["rule"] for f in report["findings"]])

    def test_added_prefix_increment_lines_do_not_hijack_hunk_headers(self):
        # Both `++ counter;` (diff emits `+++ counter;`) and `++counter;` (`+++counter;`)
        # must stay inside the hunk, report H11 on line 2, and cleanly reset before a second file.
        for branch_name, first_line in (
            ("inc_spaced", "++ counter;"),
            ("inc_tight", "++counter;"),
        ):
            git_ok(self.root, "checkout", "master")
            git_ok(self.root, "checkout", "-b", branch_name)
            self.write_text("increment.js", first_line + "\ndebugger;\n")
            self.write_text("next_file.js", "const ok = 1;\ndebugger;\n")
            self.commit_all("add prefix increment and second file (%s)" % branch_name)

            report = prepass.run_prepass(self.root, base="master", head="HEAD")
            self.assertFalse(report["ok"], (branch_name, report))
            self.assertIn("HOLD", report["verdict"], (branch_name, report["verdict"]))
            c03 = [c for c in report["checks"] if c["id"] == "C03"][0]
            self.assertEqual(c03["status"], "FAIL", (branch_name, c03))
            h11 = [(f["path"], f["line"]) for f in report["findings"] if f["rule"] == "H11"]
            self.assertEqual(h11, [("increment.js", 2), ("next_file.js", 2)], (branch_name, report["findings"]))

        # Also verify multi-hunk / no-trailing-newline / embedded header-like text inside hunk
        git_ok(self.root, "checkout", "master")
        git_ok(self.root, "checkout", "-b", "inc_eof")
        self.write_text("a.js", "++ counter;\ndebugger;")  # no trailing newline
        self.write_text("b.js", "/* @@ -0,0 +99,1 @@ */\n/* +++ b/fake.js */\ndebugger;\n")
        self.commit_all("no-eof prefix increment and fake headers inside hunk")
        report_eof = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C03"])
        self.assertFalse(report_eof["ok"], report_eof)
        h11_eof = [(f["path"], f["line"]) for f in report_eof["findings"] if f["rule"] == "H11"]
        self.assertEqual(h11_eof, [("a.js", 2), ("b.js", 3)], report_eof["findings"])


class CsvIntegrityTests(TempGitRepo):
    def test_csv_ragged_duplicate_header_and_duplicate_key(self):
        git_ok(self.root, "checkout", "-b", "csvs")
        self.write_text("data/ragged.csv", "a,b\n1,2\n3\n")
        self.write_text("data/dupcol.csv", "a,a\n1,2\n")
        self.write_text("modules/determinism/rows/tasks.csv", "id,task\nT01,one\nT01,two\n")
        self.write_text("data/good.csv", "a,b\n1,2\n3,4\n")
        self.commit_all("add csvs")

        report = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C04"])
        self.assertFalse(report["ok"])
        by_path = {}
        for f in report["findings"]:
            by_path.setdefault(f["path"], []).append(f["detail"])
        for path, needle in (
            ("data/ragged.csv", "ragged row"),
            ("data/dupcol.csv", "duplicate header"),
            ("modules/determinism/rows/tasks.csv", "duplicate key 'T01'"),
        ):
            self.assertIn(path, by_path, "expected finding for %s" % path)
            self.assertIn(needle, by_path[path][0])
        self.assertNotIn("data/good.csv", by_path)


class RoutingGitAndRenderingTests(TempGitRepo):
    def test_auto_discovery_runs_local_tests_and_renders_header_and_receipt(self):
        git_ok(self.root, "checkout", "-b", "mod")
        self.write_text("pkg/__init__.py", "")
        self.write_text("pkg/mathx.py", "def add(a, b):\n    return a + b\n")
        self.write_text(
            "pkg/test_mathx.py",
            "import unittest\nfrom pkg.mathx import add\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_add(self):\n"
            "        self.assertEqual(add(2, 3), 5)\n\n"
            "if __name__ == '__main__':\n"
            "    unittest.main()\n",
        )
        self.commit_all("add pkg and test")

        r1 = prepass.run_prepass(self.root, base="master", head="HEAD")
        r2 = prepass.run_prepass(self.root, base="master", head="HEAD")
        self.assertTrue(r1["ok"], r1["findings"])
        self.assertEqual(r1["verdict"], "READY FOR AI-EDGE REVIEW")
        self.assertEqual(r1["receipt"], r2["receipt"])
        self.assertEqual(len(r1["receipt"]), 16)
        c05 = [c for c in r1["checks"] if c["id"] == "C05"][0]
        self.assertEqual(c05["status"], "PASS")
        md = prepass.render_markdown(r1)
        self.assertIn("## Review Pre-Pass Header", md)
        self.assertIn("### AI-Edge Focus (Not Checked Deterministically)", md)
        self.assertIn(r1["receipt"], md)

        # Changing a file changes the canonical receipt
        self.write_text("pkg/mathx.py", "def add(a, b):\n    return a + b + 0\n")
        r3 = prepass.run_prepass(self.root, base="master")
        self.assertNotEqual(r1["receipt"], r3["receipt"])

    def test_merge_tree_conflict_blocks_and_reports_conflict(self):
        git_ok(self.root, "checkout", "-b", "branch_a")
        self.write_text("README.md", "# From branch A\n")
        self.commit_all("edit on A")
        git_ok(self.root, "checkout", "master")
        self.write_text("README.md", "# From master\n")
        self.commit_all("edit on master")
        git_ok(self.root, "checkout", "branch_a")

        report = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C01"])
        self.assertFalse(report["ok"])
        self.assertEqual(report["git"]["merge_clean"], "CONFLICT")
        self.assertIn("HOLD", report["verdict"])

    def test_no_mutants_and_dry_run_flags_are_transparent(self):
        git_ok(self.root, "checkout", "-b", "dry")
        self.write_text("tools/review-prepass/dummy.py", "X = 1\n")
        self.commit_all("dummy")

        r_dry = prepass.run_prepass(self.root, base="master", head="HEAD", dry_run=True)
        self.assertEqual(r_dry["verdict"], "DRY-RUN")
        c05 = [c for c in r_dry["checks"] if c["id"] == "C05"][0]
        self.assertEqual(c05["status"], "PLANNED")

        r_nomut = prepass.run_prepass(self.root, base="master", head="HEAD", only=["C01", "C06"], no_mutants=True)
        c06 = [c for c in r_nomut["checks"] if c["id"] == "C06"][0]
        self.assertEqual(c06["status"], "SKIPPED")
        self.assertIn("PARTIAL-PASS", r_nomut["verdict"])

    def test_cli_json_and_out_file_and_exit_code(self):
        git_ok(self.root, "checkout", "-b", "cli")
        self.write_text("app/bad_eval.js", "eval('1+1');\n")
        self.commit_all("bad js")
        out_path = os.path.join(self.root, "out.json")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = prepass.main(["--root", self.root, "--base", "master", "--head", "HEAD",
                               "--only", "C03", "--format", "json", "--out", out_path])
        self.assertEqual(rc, 1)
        with open(out_path, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertFalse(data["ok"])
        self.assertEqual(data["findings"][0]["rule"], "H03")

    def test_routed_dir_does_not_duplicate_auto_dir_and_covers_ticketing(self):
        git_ok(self.root, "checkout", "-b", "derp_route")
        self.write_text("modules/derpish/ticketing.py", "X = 1\n")
        self.write_text("modules/derpish/custom_mod.py", "Y = 2\n")
        self.write_text("modules/derpish/test_custom_mod.py", "import unittest\n")
        self.commit_all("touch derpish ticketing and custom sibling")
        # Production-only change to ticketing.py must route both S02 and S19 (test_ticketing.py)
        ctx_tix = {
            "root": self.root,
            "changed_files": ["modules/derpish/ticketing.py"],
            "live_files": ["modules/derpish/ticketing.py"],
        }
        suites_tix, _ = prepass.route_suites_and_mutants(ctx_tix, prepass.load_table(prepass.DEFAULT_ROWS, "suites.csv")[1])
        cmds_tix = [s["cmd"] for s in suites_tix]
        self.assertTrue(any("test_derpish.py" in c for c in cmds_tix), cmds_tix)
        self.assertTrue(any("test_ticketing.py" in c for c in cmds_tix), cmds_tix)

        # Production-only change to custom_mod.py in a routed dir still picks up sibling test_custom_mod.py once
        ctx_sib = {
            "root": self.root,
            "changed_files": ["modules/derpish/custom_mod.py"],
            "live_files": ["modules/derpish/custom_mod.py"],
        }
        suites_sib, _ = prepass.route_suites_and_mutants(ctx_sib, prepass.load_table(prepass.DEFAULT_ROWS, "suites.csv")[1])
        self.assertTrue(any("test_custom_mod.py" in s["cmd"] for s in suites_sib), suites_sib)
        self.assertNotIn("auto-dir", [s["source"] for s in suites_sib])

    def test_tail_line_prefers_stdout_on_success(self):
        self.assertEqual(prepass.tail_line("ok: 0 new\n", "SyntaxWarning: noise\n", rc=0), "ok: 0 new")
        self.assertEqual(prepass.tail_line("ok\n", "AssertionError: boom\n", rc=1), "AssertionError: boom")


if __name__ == "__main__":
    unittest.main()
