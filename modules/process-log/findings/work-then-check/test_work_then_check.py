"""Tests for the C64 work-then-check trial kit (score.py, sieve.py, rows/examples.csv, ref/)."""
import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


class TestWorkThenCheckScore(unittest.TestCase):
    def _run_score(self, *args):
        return subprocess.run(
            [sys.executable, os.path.join(HERE, "score.py"), *args],
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_n3_fuzz_inputs(self):
        import score

        path = os.path.join(HERE, "ref", "t1.py")
        with open(os.path.join(HERE, "rows", "fuzz-cases.csv"), encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                with self.subTest(row=row):
                    p = self._run_score(path, "1", "--json", "--fuzz", row["count"],
                                        "--seeds", row["seeds"])
                    if row["expected"] == "reject":
                        self.assertEqual(p.returncode, 2, p.stderr)
                        self.assertIn("--fuzz" if row["count"] == "-1" else "--seeds", p.stderr)
                        self.assertEqual(p.stdout, "")
                    else:
                        self.assertEqual(p.returncode, 0, p.stderr)
                        data = json.loads(p.stdout)
                        self.assertEqual(data["seeds"], list(map(int, row["seeds"].split(","))))
                        self.assertEqual(data["fuzz"], "" if row["expected"] == "disabled" else row["expected"])
        for count, seeds in [(1, iter(())), (0, [2]), (-1, [2]), (1, ["1,2"])]:
            with self.subTest(count=count, seeds=seeds), self.assertRaises(ValueError):
                score.fuzz(path, count, seeds=seeds, task=1)

    def test_f01_fuzz_supports_all_four_tasks_and_multi_seeds(self):
        import score

        for task, ref_name in [(1, "t1.py"), (2, "t2.py"), (3, "t3.py"), (4, "t4.py")]:
            ref_path = os.path.join(HERE, "ref", ref_name)
            res = score.fuzz(ref_path, 40, seeds=(1, 2), task=task)
            self.assertEqual(res, "80/80", f"task {task}: {res}")

        p = self._run_score(os.path.join(HERE, "ref", "t3.py"), "3", "--fuzz", "20", "--seeds", "1,2")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("hidden 8/8", p.stdout)
        self.assertIn("fuzz   40/40", p.stdout)

    def test_f02_fuzz_reports_errors_and_handles_unloadable_files(self):
        import score

        # Runs that raise inside tidy() must surface error counts rather than silent misses
        qwen_a4 = os.path.join(HERE, "runs", "A4_qwen36-35b.py")
        out = score.fuzz(qwen_a4, 30, seeds=(2,), task=4)
        self.assertIn("errors:", out, out)

        # Unloadable .py.txt snapshot must not crash score.py with AttributeError
        bad_txt = os.path.join(HERE, "runs", "C4beastq4.py.txt")
        out_bad = score.fuzz(bad_txt, 10, seeds=(2,), task=4)
        self.assertIn("0/10", out_bad)
        self.assertIn("did not load", out_bad)

        # Valid .py.txt snapshot must load cleanly via SourceFileLoader fallback
        with tempfile.TemporaryDirectory() as td:
            valid_txt = os.path.join(td, "valid_t1.py.txt")
            with open(os.path.join(HERE, "ref", "t1.py"), encoding="utf-8") as src_f:
                with open(valid_txt, "w", encoding="utf-8", newline="\n") as dst_f:
                    dst_f.write(src_f.read())
            self.assertEqual(score.load(valid_txt).parse_duration("1h"), 3600)
            self.assertEqual(score.fuzz(valid_txt, 10, seeds=(1,), task=1), "10/10")

        p = self._run_score(bad_txt, "4", "--fuzz", "10", "--seed", "2")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("did not load", p.stdout)

    def test_f03_timeout_and_subprocess_isolation_and_json(self):
        import score

        with tempfile.TemporaryDirectory() as td:
            hang = os.path.join(td, "hang_t1.py")
            with open(hang, "w", encoding="utf-8", newline="\n") as f:
                f.write("def parse_duration(s):\n    while True:\n        pass\n")
            hid = score.hidden(hang, 1, timeout=1.0)
            self.assertIn("timeout", hid.lower(), hid)
            fz = score.fuzz(hang, 5, seeds=(1,), task=1, timeout=1.0)
            self.assertIn("timeout", fz.lower(), fz)

        # Import-time print in A3_qwen25coder-3b.py must not pollute score.py --json stdout
        noisy = os.path.join(HERE, "runs", "A3_qwen25coder-3b.py")
        p = self._run_score(noisy, "3", "--fuzz", "5", "--seed", "1", "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        payload = json.loads(p.stdout)
        self.assertEqual(payload["task"], 3)
        self.assertIn("did not load", payload["hidden"])
        self.assertIn("did not load", payload["fuzz"])

    def test_f04_refs_reject_non_ascii_digits(self):
        import score

        t1 = score.load(os.path.join(HERE, "ref", "t1.py"))
        with self.assertRaises(ValueError):
            t1.parse_duration("\u0662h")
        with self.assertRaises(ValueError):
            t1.parse_duration("\u0665")

        t3 = score.load(os.path.join(HERE, "ref", "t3.py"))
        with self.assertRaises(ValueError):
            t3.compare_versions("1.1\u0662.0", "1.12.0")
        with self.assertRaises(ValueError):
            t3.compare_versions("1.12.0", "1.1\u0662.0")


class TestWorkThenCheckSieve(unittest.TestCase):
    def test_empty_rule_slice_cannot_accept_a_candidate(self):
        import sieve

        result = sieve.gate_step(os.path.join(HERE, "ref", "t2.py"), 2, max_rule=0)
        self.assertFalse(result["ok"])
        self.assertIn("no examples", result["witness"])

    def test_rows_check_passes_for_all_refs(self):
        import sieve

        errors = sieve.check_rows()
        self.assertEqual(errors, [], errors)

    def test_tier0_catches_static_regex_and_syntax_and_truncation(self):
        import sieve

        # Static regex errors in archived qwen36-35b runs
        for name, expected_kind in [
            ("A4_qwen36-35b.py", "RegexPatternError"),
            ("C4_qwen36-35b.py", "RegexTemplateError"),
            ("G4_qwen36-35b.py", "RegexPatternError"),
            ("A4_gemma3-4b.py", "RegexTemplateError"),
            ("C4beastq4.py.txt", "SyntaxError"),
            ("A3_qwen25coder-3b.py", "TopLevelCall"),
        ]:
            issues = sieve.static_check(os.path.join(HERE, "runs", name), 4 if "4" in name[:2] else 3)
            kinds = {i["kind"] for i in issues}
            self.assertIn(expected_kind, kinds, f"{name}: {issues}")

        # Task 1 R8 third-party import check
        with tempfile.TemporaryDirectory() as td:
            bad_imp = os.path.join(td, "t1_bad.py")
            with open(bad_imp, "w", encoding="utf-8", newline="\n") as f:
                f.write("import nonexistent_third_party_pkg\ndef parse_duration(s): return 0\n")
            issues = sieve.static_check(bad_imp, 1)
            self.assertTrue(any(i["kind"] == "ThirdPartyImport" for i in issues), issues)

        # Truncation stop_reason="length" rejected immediately
        res = sieve.gate_step(os.path.join(HERE, "ref", "t4.py"), 4, stop_reason="length")
        self.assertFalse(res["ok"])
        self.assertEqual(res["action"], "rollback")
        self.assertEqual(res["tier"], "tier0")

    def test_tier1_catches_dropped_helper_and_local_failures(self):
        import sieve

        # H3_codex_beast dropped R2 helper -> caught by Tier-1 spec-example smoke
        h3 = sieve.gate_step(os.path.join(HERE, "runs", "H3_codex_beast.py"), 3)
        self.assertFalse(h3["ok"])
        self.assertEqual(h3["tier"], "tier1")

        # Repaired H3 passes cleanly
        h3_ok = sieve.gate_step(os.path.join(HERE, "runs", "H3_repaired_codex_beast.py"), 3)
        self.assertTrue(h3_ok["ok"], h3_ok)

        # All 4 reference implementations pass Tier-0 + Tier-1 + Tier-2
        for task in (1, 2, 3, 4):
            res = sieve.gate_step(os.path.join(HERE, "ref", f"t{task}.py"), task, metamorphic=True)
            self.assertTrue(res["ok"], f"ref/t{task}.py failed: {res}")

    def test_monotonic_rollback_prevents_regression(self):
        import sieve

        # Stepping from a passing prev (C3_qwen36-35b) to a regressed candidate (G3_qwen36-35b) rolls back
        prev = os.path.join(HERE, "runs", "C3_qwen36-35b.py")
        cand = os.path.join(HERE, "runs", "G3_qwen36-35b.py")
        res = sieve.gate_step(cand, 3, prev_path=prev)
        self.assertFalse(res["ok"])
        self.assertEqual(res["action"], "rollback")
        self.assertGreater(res["prev_passed"], res["cand_passed"])
        self.assertTrue(res["witness"])

    def test_tier2_metamorphic_catches_unicode_and_d4fix_non_idempotence(self):
        import sieve

        # C3_qwen36-35b passed shipped 8/8 but accepts non-ASCII '1.1\u0662.0'
        c3 = sieve.gate_step(os.path.join(HERE, "runs", "C3_qwen36-35b.py"), 3, metamorphic=True)
        self.assertFalse(c3["ok"])
        self.assertEqual(c3["tier"], "tier2")

        # D4fix passed shipped 12/12 but fails zero-oracle idempotence on '! etc. x'
        d4 = sieve.gate_step(os.path.join(HERE, "runs", "D4fix.py"), 4, metamorphic=True)
        self.assertFalse(d4["ok"])
        self.assertEqual(d4["tier"], "tier2")

        # CLI --json exit codes
        p_ok = subprocess.run(
            [sys.executable, os.path.join(HERE, "sieve.py"), os.path.join(HERE, "ref", "t3.py"), "3", "--metamorphic", "--json"],
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(p_ok.returncode, 0, p_ok.stderr)
        self.assertTrue(json.loads(p_ok.stdout)["ok"])

        p_fail = subprocess.run(
            [sys.executable, os.path.join(HERE, "sieve.py"), os.path.join(HERE, "runs", "G4_qwen36-35b.py"), "4", "--json"],
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(p_fail.returncode, 1, p_fail.stderr)
        self.assertFalse(json.loads(p_fail.stdout)["ok"])


if __name__ == "__main__":
    unittest.main()
