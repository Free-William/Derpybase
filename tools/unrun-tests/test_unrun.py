#!/usr/bin/env python3
"""Tests for tools/unrun-tests/unrun.py."""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unrun  # noqa: E402

SKIPS = [{"path": "apps/rowapp/blind2/", "kind": "frozen", "why": "sealed"},
         {"path": "/findings/", "kind": "evidence", "why": "recorded"}]


class UnrunTests(unittest.TestCase):
    def test_continue_on_error(self):
        with open(os.path.join(unrun.HERE, "rows", "continue-on-error.csv"), encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                with self.subTest(case=row["case"]):
                    step = {"run": "python test_x.py"}
                    job = {"runs-on": "ubuntu-latest", "steps": [step]}
                    for obj, field in ((job, "job_yaml"), (step, "step_yaml")):
                        if row[field]:
                            obj["continue-on-error"] = yaml.safe_load(row[field])
                    doc = yaml.safe_dump({"on": "pull_request", "jobs": {"check": job}})
                    self.assertEqual(unrun.named_in_workflows("test_x.py", doc), row["credit"] == "1")

        # A tolerated writer can still change a later pytest invocation.
        steps = """- run: echo PYTEST_ADDOPTS=-kfoo >> "$GITHUB_ENV"
  continue-on-error: true
- run: python -m pytest test_x.py
- run: python test_y.py
"""
        self.assertEqual(unrun.plan(["test_x.py", "test_y.py"], steps, []), (["test_x.py"], []))

    def test_heredoc_coverage(self):
        with open(os.path.join(unrun.HERE, "rows", "heredoc-cases.csv"), encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                with self.subTest(case=row["case"]):
                    text = yaml.safe_dump({"run": row["script"].replace("\\n", "\n")})
                    want = [] if row["ran"] == "1" else ["test_x.py"]
                    self.assertEqual(unrun.plan(["test_x.py"], text, []), (want, []))

    def test_optimized_python_may_omit_assertions(self):
        # C96 review finding (codex on derpy, Discussions/2026-12-29-c96-optimized-codex-derpy):
        # -O / -OO strip assert statements, so workflows running python -O/-OO must not receive credit.
        for flags in ("-O", "-OO", "-X dev -O"):
            for mode in ("", "-m unittest ", "-m pytest "):
                cmd = f"python3 {flags} {mode}test_probe.py"
                self.assertEqual(unrun.plan(["test_probe.py"], "run: " + cmd, []),
                                 (["test_probe.py"], []), cmd)
        both = "- run: python3 -O test_probe.py\n- run: python3 -B test_probe.py"
        self.assertEqual(unrun.plan(["test_probe.py"], both, []), ([], []))

    def test_direct_script_selectors_leave_file_to_runner(self):
        # PR 82 fold 11 (codex on derpy C96 finding): direct Python script invocations with any trailing
        # arguments (e.g. -k, Suite.test_one, --fast, positional counts, empty args) may run a subset or zero
        # tests and exit 0, so workflow discovery must withhold coverage credit whenever trailing args exist.
        for suffix in (
            " -k no_such_case_c96",
            " UnrunTests.test_unittest_module_names_count",
            " Suite.test_one",
            " --fast",
            " 150",
            " 0",
            " -v",
            " --",
            ' ""',
            "",
        ):
            wf = "jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: python3 test_x.py" + suffix + "\n"
            self.assertEqual(unrun.plan(["test_x.py"], wf, []),
                             (["test_x.py"] if suffix else [], []), suffix)
        # Positive controls with interpreter flags / env prefixes and no trailing script args still count,
        # while interpreter flags + trailing script args do not.
        self.assertEqual(unrun.plan(["test_x.py"], "run: NODE_PATH=/tmp/x python3 -u -W ignore test_x.py\n", []), ([], []))
        self.assertEqual(unrun.plan(["test_x.py"], "run: python3 -u test_x.py -k foo\n", []), (["test_x.py"], []))
        # Committed derpish-metal.yml invokes test_dkernel.py with no redundant trailing args so it stays credited
        # without duplicating work in unrun-tests or needing a skip row.
        with open(os.path.join(unrun.WORKFLOWS, "derpish-metal.yml"), encoding="utf-8") as f:
            metal_wf = f.read()
        self.assertTrue(unrun.named_in_workflows("modules/derpish/findings/kernel/test_dkernel.py", metal_wf))

    def test_unittest_only_credit_requires_pure_testcase(self):
        # C96 review finding (codex on derpy, Discussions/2026-12-29-c96-unittest-credit-codex-derpy):
        # `python -m unittest` runs 0 tests on standalone test_* functions and skips them in mixed files
        # while exiting 0. Preserve runner kind through workflow discovery and withhold unittest-only credit
        # unless the file is pure unittest.TestCase coverage.
        def wf_for(working_dir, *cmds):
            steps = [{"working-directory": working_dir, "run": c} if working_dir else {"run": c} for c in cmds]
            return yaml.safe_dump({"on": "pull_request", "jobs": {"check": {"runs-on": "ubuntu-latest", "steps": steps}}})

        # 1. Committed repo fixture: modules/derpish/test_door_labels.py (standalone test_ function, no TestCase).
        door = "modules/derpish/test_door_labels.py"
        self.assertEqual(
            unrun.plan([door], wf_for("modules/derpish", "python3 -m unittest test_door_labels.py"), []),
            ([door], []),
        )
        self.assertEqual(
            unrun.plan([door], wf_for("modules/derpish", "python3 -m unittest test_door_labels"), []),
            ([door], []),
        )
        self.assertEqual(
            unrun.plan([door], wf_for("modules/derpish", "python3 -m pytest -q -p no:cacheprovider test_door_labels.py"), []),
            ([], []),
        )
        self.assertEqual(
            unrun.workflow_runners(door, wf_for("modules/derpish", "python3 -m unittest test_door_labels.py")),
            {"unittest"},
        )
        self.assertEqual(
            unrun.workflow_runners(
                door,
                wf_for("modules/derpish", "python3 -m unittest test_door_labels.py", "python3 -m pytest -q test_door_labels.py"),
            ),
            {"unittest", "pytest"},
        )

        # 2. Mixed fixture, pure TestCase controls, and adversarial unittest-missed shapes in an isolated repo.
        mixed_src = (
            "import unittest\n"
            "class Control(unittest.TestCase):\n"
            "    def test_green(self): pass\n"
            "def test_red(): assert False\n"
        )
        pure_src = (
            "import unittest\n"
            "class Control(unittest.TestCase):\n"
            "    def test_green(self): pass\n"
            "class Child(Control):\n"
            "    def test_more(self): pass\n"
            "if __name__ == '__main__':\n"
            "    unittest.main()\n"
        )
        pure_async_src = (
            "import unittest\n"
            "class AsyncControl(unittest.IsolatedAsyncioTestCase):\n"
            "    async def test_green(self): pass\n"
        )
        alias_tc_src = (
            "from unittest import TestCase as TC\n"
            "class AliasControl(TC):\n"
            "    def test_green(self): pass\n"
        )
        not_covered = {
            "test_mixed.py": mixed_src,
            "test_hook.py": (
                "import unittest\n"
                "class Control(unittest.TestCase):\n"
                "    def test_red(self): self.fail('omitted')\n"
                "def load_tests(loader, tests, pattern):\n"
                "    return unittest.TestSuite()\n"
            ),
            "test_hook_assignment.py": pure_src + "load_tests = lambda *args: unittest.TestSuite()\n",
            "test_hook_alias.py": pure_src + "from helpers import select_suite as load_tests\n",
            "test_hook_attr.py": (
                "import sys, unittest\n"
                "class Control(unittest.TestCase):\n"
                "    def test_red(self): self.fail('omitted')\n"
                "sys.modules[__name__].load_tests = lambda *args: unittest.TestSuite()\n"
            ),
            "test_standalone_async.py": (
                "import unittest\n"
                "class Control(unittest.TestCase):\n"
                "    def test_green(self): pass\n"
                "async def test_red(): assert False\n"
            ),
            "test_plain_class.py": (
                "import unittest\n"
                "class Control(unittest.TestCase):\n"
                "    def test_green(self): pass\n"
                "class TestPlain:\n"
                "    def test_red(self): assert False\n"
            ),
            "test_nested_class.py": (
                "import unittest\n"
                "class Control(unittest.TestCase):\n"
                "    def test_green(self): pass\n"
                "    class TestInner:\n"
                "        def test_red(self): assert False\n"
            ),
            "test_unawaited_async_method.py": (
                "import unittest\n"
                "class Control(unittest.TestCase):\n"
                "    async def test_red(self): assert False\n"
            ),
            "test_cond_fn.py": (
                "import unittest\n"
                "class Control(unittest.TestCase):\n"
                "    def test_green(self): pass\n"
                "if True:\n"
                "    def test_red(): assert False\n"
            ),
            "test_assigned_fn.py": (
                "import unittest\n"
                "class Control(unittest.TestCase):\n"
                "    def test_green(self): pass\n"
                "test_red = lambda: (_ for _ in ()).throw(AssertionError('boom'))\n"
            ),
            "test_imported_fn.py": (
                "import unittest\n"
                "from other_mod import test_red\n"
                "class Control(unittest.TestCase):\n"
                "    def test_green(self): pass\n"
            ),
            "test_zero_methods.py": (
                "import unittest\n"
                "class Empty(unittest.TestCase):\n"
                "    def helper(self): pass\n"
            ),
            "test_syntax_err.py": "def test_broken(:\n",
        }
        with tempfile.TemporaryDirectory() as d:
            sub = os.path.join(d, "sub")
            os.makedirs(sub)
            for name, src in {
                **not_covered,
                "test_pure.py": pure_src,
                "test_pure_async.py": pure_async_src,
                "test_alias_tc.py": alias_tc_src,
            }.items():
                with open(os.path.join(sub, name), "w", encoding="utf-8", newline="\n") as f:
                    f.write(src)

            # Pure TestCase controls stay credited by -m unittest (no duplicate runs).
            for pure_name in ("test_pure.py", "test_pure_async.py", "test_alias_tc.py"):
                rel = "sub/" + pure_name
                stem = pure_name[:-3]
                self.assertEqual(
                    unrun.plan([rel], wf_for("sub", "python3 -m unittest " + pure_name), [], repo=d),
                    ([], []),
                    pure_name,
                )
                self.assertEqual(
                    unrun.plan([rel], wf_for("sub", "python3 -m unittest " + stem), [], repo=d),
                    ([], []),
                    stem,
                )

            # Every mixed or unittest-missed shape retains fallback under unittest-only,
            # while a separate complete pytest step still gets credit.
            for bad_name in not_covered:
                rel = "sub/" + bad_name
                stem = bad_name[:-3]
                self.assertEqual(
                    unrun.plan([rel], wf_for("sub", "python3 -m unittest " + bad_name), [], repo=d),
                    ([rel], []),
                    bad_name,
                )
                self.assertEqual(
                    unrun.plan([rel], wf_for("sub", "python3 -m unittest " + stem), [], repo=d),
                    ([rel], []),
                    stem,
                )
                self.assertEqual(
                    unrun.plan([rel], wf_for("sub", "python3 -m pytest " + bad_name), [], repo=d),
                    ([], []),
                    bad_name + " pytest",
                )
                self.assertEqual(
                    unrun.plan(
                        [rel],
                        wf_for("sub", "python3 -m unittest " + bad_name, "python3 -m pytest -q " + bad_name),
                        [],
                        repo=d,
                    ),
                    ([], []),
                    bad_name + " unittest+pytest",
                )

            # Dirty PYTEST_ADDOPTS step gives no pytest credit, leaving only unittest -> mixed stays in plan.
            dirty_wf = wf_for("sub", "python3 -m unittest test_mixed.py", "PYTEST_ADDOPTS='-k green' python3 -m pytest test_mixed.py")
            self.assertEqual(unrun.plan(["sub/test_mixed.py"], dirty_wf, [], repo=d), (["sub/test_mixed.py"], []))

            # End-to-end check: unrun.attempt catches test_red in test_mixed.py even though unittest passes Control.test_green.
            res = unrun.attempt("sub/test_mixed.py", d, 60, repo=d, script_only=[])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("test_red", res.stdout + res.stderr)

    def test_pytest_subtest_reports_separated_and_fail_closed(self):
        # PR 82 fold 12 (CI pytest 9.x red on Gearwell unittest.TestCase.subTest files: test_capitation 4 vs 6,
        # test_clinician_spans 1 vs 21, test_ip_days 1 vs 33): subtest reports (SubtestReport / SubTestReport)
        # must be tracked separately from top-level collected item counts without crediting finished/passed, while
        # any failed subtest report still fails closed even if a hook forces session.exitstatus to 0 or 5.

        # 1. Real unittest.TestCase.subTest suite (4 collected tests, 1 with 2 subTests — exact test_capitation shape).
        ut_pass_src = (
            "import unittest\n"
            "class SubPass(unittest.TestCase):\n"
            "    def test_a(self): self.assertEqual(1, 1)\n"
            "    def test_b(self): self.assertEqual(2, 2)\n"
            "    def test_c(self): self.assertEqual(3, 3)\n"
            "    def test_d(self):\n"
            "        for v in (10, 20):\n"
            "            with self.subTest(v=v):\n"
            "                self.assertGreater(v, 0)\n"
        )
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "test_ut_sub.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(ut_pass_src)
            res = unrun.attempt("test_ut_sub.py", d, 60, repo=d, script_only=[])
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual(res.receipt["collected"], 4)
            self.assertEqual(res.receipt["passed"], 4)
            self.assertEqual(res.receipt["finished"], 4)
            self.assertEqual(res.receipt["failed"], 0)
            self.assertEqual(res.receipt["subtests_failed"], 0)
            try:
                import _pytest.subtests  # noqa: F401
                has_native_subtests = True
            except Exception:
                has_native_subtests = False
            if has_native_subtests:
                self.assertEqual(res.receipt["subtests_passed"], 2)

        # 2. Real unittest.TestCase.subTest failure + rogue exitstatus=0 hook must fail closed on pytest 8 & 9.
        ut_fail_src = (
            "import unittest\n"
            "class SubFail(unittest.TestCase):\n"
            "    def test_sub_boom(self):\n"
            "        with self.subTest(case='bad'):\n"
            "            self.assertEqual(1, 2)\n"
            "        with self.subTest(case='good'):\n"
            "            self.assertEqual(2, 2)\n"
        )
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "test_ut_sub_fail.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(ut_fail_src)
            with open(os.path.join(d, "conftest.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write("def pytest_sessionfinish(session):\n    session.exitstatus = 0\n")
            res = unrun.attempt("test_ut_sub_fail.py", d, 60, repo=d, script_only=[])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertGreater(res.receipt["failed"] + res.receipt["subtests_failed"], 0, res.receipt)

        # 3. Deterministic SubtestReport / SubTestReport hook tests (identical on pytest 8 and pytest 9).
        def run_subtest_fixture(test_src, conftest_src, script_only=()):
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "test_sub_hook.py"), "w", encoding="utf-8", newline="\n") as f:
                    f.write(test_src)
                with open(os.path.join(d, "conftest.py"), "w", encoding="utf-8", newline="\n") as f:
                    f.write(conftest_src)
                return unrun.attempt("test_sub_hook.py", d, 60, repo=d, script_only=list(script_only))

        # 3a. 4 tests + 2 passing SubtestReports on test_d (reproduces exact 4 vs 6 CI failure before fix).
        four_tests = (
            "def test_a(): pass\n"
            "def test_b(): pass\n"
            "def test_c(): pass\n"
            "def test_d(): pass\n"
        )
        conftest_pass = (
            "import pytest\n"
            "class SubtestReport(pytest.TestReport):\n"
            "    pass\n"
            "def pytest_runtest_call(item):\n"
            "    if item.name == 'test_d':\n"
            "        for _ in range(2):\n"
            "            rep = SubtestReport(item.nodeid, item.location, {}, 'passed', None, 'call')\n"
            "            item.ihook.pytest_runtest_logreport(report=rep)\n"
        )
        res_4v6 = run_subtest_fixture(four_tests, conftest_pass)
        self.assertEqual(res_4v6.returncode, 0, res_4v6.stdout + res_4v6.stderr)
        self.assertEqual(res_4v6.receipt["collected"], 4)
        self.assertEqual(res_4v6.receipt["passed"], 4)
        self.assertEqual(res_4v6.receipt["finished"], 4)
        self.assertEqual(res_4v6.receipt["subtests_passed"], 2)
        self.assertEqual(res_4v6.receipt["subtests_failed"], 0)
        self.assertIn("subtests_passed=2", unrun.format_receipt(res_4v6.receipt))

        # 3b. External pytest-subtests SubTestReport casing + mixed skipped/xfailed/xpassed subtest outcomes.
        conftest_mixed = (
            "import pytest\n"
            "class SubTestReport(pytest.TestReport):\n"
            "    pass\n"
            "def pytest_runtest_call(item):\n"
            "    for outcome, xfail in (('passed', False), ('passed', False), ('skipped', False), ('skipped', True), ('passed', True)):\n"
            "        rep = SubTestReport(item.nodeid, item.location, {}, outcome, None, 'call')\n"
            "        if xfail:\n"
            "            rep.wasxfail = 'expected'\n"
            "        item.ihook.pytest_runtest_logreport(report=rep)\n"
        )
        res_mixed = run_subtest_fixture("def test_one(): pass\n", conftest_mixed)
        self.assertEqual(res_mixed.returncode, 0, res_mixed.stdout + res_mixed.stderr)
        self.assertEqual(res_mixed.receipt["collected"], 1)
        self.assertEqual(res_mixed.receipt["passed"], 1)
        self.assertEqual(res_mixed.receipt["skipped"], 0)
        self.assertEqual(res_mixed.receipt["xfailed"], 0)
        self.assertEqual(res_mixed.receipt["xpassed"], 0)
        self.assertEqual(res_mixed.receipt["subtests_passed"], 2)
        self.assertEqual(res_mixed.receipt["subtests_skipped"], 1)
        self.assertEqual(res_mixed.receipt["subtests_xfailed"], 1)
        self.assertEqual(res_mixed.receipt["subtests_xpassed"], 1)
        self.assertEqual(res_mixed.receipt["subtests_failed"], 0)

        # 3c. Adversarial: failing SubtestReport (call, setup, or teardown) + exitstatus=0 override must fail closed.
        for phase in ("call", "setup", "teardown"):
            conftest_fail0 = (
                "import pytest\n"
                "class SubtestReport(pytest.TestReport):\n"
                "    pass\n"
                "def pytest_runtest_call(item):\n"
                f"    rep = SubtestReport(item.nodeid, item.location, {{}}, 'failed', 'sub boom', {phase!r})\n"
                "    item.ihook.pytest_runtest_logreport(report=rep)\n"
                "def pytest_sessionfinish(session):\n"
                "    session.exitstatus = 0\n"
            )
            res_fail0 = run_subtest_fixture("def test_one(): pass\n", conftest_fail0)
            self.assertEqual(res_fail0.returncode, 1, f"{phase}: {res_fail0.stdout + res_fail0.stderr}")
            self.assertEqual(res_fail0.receipt["rc"], 0)
            self.assertEqual(res_fail0.receipt["subtests_failed"], 1)
            self.assertIn("subtests_failed=1", res_fail0.stderr)

        # 3d. Adversarial: passing SubtestReport before pytest.exit(returncode=0) must NOT credit finished.
        conftest_trunc = (
            "import pytest\n"
            "class SubtestReport(pytest.TestReport):\n"
            "    pass\n"
            "@pytest.hookimpl(tryfirst=True)\n"
            "def pytest_runtest_call(item):\n"
            "    rep = SubtestReport(item.nodeid, item.location, {}, 'passed', None, 'call')\n"
            "    item.ihook.pytest_runtest_logreport(report=rep)\n"
        )
        res_trunc = run_subtest_fixture("import pytest\ndef test_one(): pytest.exit('stop', returncode=0)\n", conftest_trunc)
        self.assertEqual(res_trunc.returncode, 1, res_trunc.stdout + res_trunc.stderr)
        self.assertEqual(res_trunc.receipt["finished"], 0)
        self.assertEqual(res_trunc.receipt["passed"], 0)
        self.assertEqual(res_trunc.receipt["subtests_passed"], 1)
        self.assertTrue(res_trunc.receipt["interrupted"])

        # 3e. Adversarial: failing SubtestReport + exitstatus=5 override on rostered main_only must fail closed.
        conftest_fail5 = (
            "import pytest\n"
            "class SubtestReport(pytest.TestReport):\n"
            "    pass\n"
            "def pytest_collection_finish(session):\n"
            "    rep = SubtestReport('test_sub_hook.py::fake', ('test_sub_hook.py', 1, 'fake'), {}, 'failed', 'sub boom', 'call')\n"
            "    session.config.hook.pytest_runtest_logreport(report=rep)\n"
            "def pytest_sessionfinish(session):\n"
            "    session.exitstatus = 5\n"
        )
        mo_row = [{"path": "test_sub_hook.py", "kind": "main_only", "why": "main only", "until": "convert"}]
        res_fail5 = run_subtest_fixture("if __name__ == '__main__':\n    pass\n", conftest_fail5, script_only=mo_row)
        self.assertEqual(res_fail5.returncode, 5, res_fail5.stdout + res_fail5.stderr)
        self.assertEqual(res_fail5.receipt["subtests_failed"], 1)
        self.assertIn("subtests_failed=1", res_fail5.stderr)

    def test_named_by_full_path_or_by_folder_and_file(self):
        text = "- run: python modules/fleet/test_fleet.py\n- run: cd kernel && python ux/test_ux.py\n"
        self.assertTrue(unrun.named_in_workflows("modules/fleet/test_fleet.py", text))
        self.assertTrue(unrun.named_in_workflows("kernel/ux/test_ux.py", text))
        self.assertFalse(unrun.named_in_workflows("modules/forks/revival/test_revival.py", text))

    def test_named_by_bare_file_under_working_directory(self):
        text = "      - working-directory: kernel\n        run: python test_semantic_layer.py\n"
        self.assertTrue(unrun.named_in_workflows("kernel/test_semantic_layer.py", text))
        self.assertFalse(unrun.named_in_workflows("modules/x/test_semantic_layer.py", text))

    def test_named_does_not_leak_across_steps_suffixes_or_comments(self):
        # Antigravity's cases from PR 1323, kept here so both readings agree.
        text = (
            "      - working-directory: kernel\n"
            "        run: python -m unittest test_first_seen\n"
            "      - name: other\n"
            "        run: |\n"
            "          python tools/code-layer/test_layer.py\n"
            "          # python modules/secret/test_commented.py\n"
            "          python modules/other/test_other.py\n"
        )
        self.assertTrue(unrun.named_in_workflows("kernel/test_first_seen.py", text))
        self.assertTrue(unrun.named_in_workflows("tools/code-layer/test_layer.py", text))
        self.assertFalse(unrun.named_in_workflows("data/examples/cedar-valley/layer/test_layer.py", text))
        self.assertFalse(unrun.named_in_workflows("kernel/test_other.py", text))
        self.assertFalse(unrun.named_in_workflows("modules/secret/test_commented.py", text))
        cd_text = "      - run: cd kernel && python ux/test_ux.py\n"
        self.assertTrue(unrun.named_in_workflows("kernel/ux/test_ux.py", cd_text))
        self.assertFalse(unrun.named_in_workflows("other/ux/test_ux.py", cd_text))

    def test_skip_prefix_and_anywhere_patterns(self):
        self.assertEqual(unrun.skip_for("apps/rowapp/blind2/x/test_a.py", SKIPS)["kind"], "frozen")
        self.assertEqual(unrun.skip_for("modules/derpish/findings/b/test_b.py", SKIPS)["kind"], "evidence")
        self.assertIsNone(unrun.skip_for("apps/rowapp/test_rowapp.py", SKIPS))
        self.assertIsNone(unrun.skip_for("modules/findingsx/test_c.py", SKIPS))

    def test_plan_runs_only_the_unnamed_and_unskipped(self):
        tests = ["a/test_named.py", "apps/rowapp/blind2/test_sealed.py", "b/test_orphan.py"]
        run, skipped = unrun.plan(tests, "      - run: python a/test_named.py\n", SKIPS)
        self.assertEqual(run, ["b/test_orphan.py"])
        self.assertEqual([p for p, _ in skipped], ["apps/rowapp/blind2/test_sealed.py"])

    def test_working_directory_belongs_to_its_own_step(self):
        text = ("      - working-directory: kernel\n        run: python mutations.py\n"
                "      - name: other\n        run: python test_x.py\n")
        self.assertFalse(unrun.named_in_workflows("kernel/test_x.py", text))

    def test_a_longer_path_does_not_name_its_suffix(self):
        text = "run: python tools/code-layer/test_layer.py\n"
        self.assertTrue(unrun.named_in_workflows("tools/code-layer/test_layer.py", text))
        self.assertFalse(unrun.named_in_workflows("code-layer/test_layer.py", text))
        self.assertFalse(unrun.named_in_workflows("layer/test_layer.py", text))

    def test_a_cd_moves_only_what_follows_it(self):
        text = "      - run: python test_root.py; cd sub && python test_sub.py\n"
        self.assertTrue(unrun.named_in_workflows("test_root.py", text))
        self.assertTrue(unrun.named_in_workflows("sub/test_sub.py", text))
        self.assertFalse(unrun.named_in_workflows("sub/test_root.py", text))
        self.assertFalse(unrun.named_in_workflows("test_sub.py", text))

    def test_unittest_module_names_count(self):
        text = "      - working-directory: kernel\n        run: python -m unittest test_first_seen; python test_r.py\n"
        self.assertTrue(unrun.named_in_workflows("kernel/test_first_seen.py", text))
        self.assertFalse(unrun.named_in_workflows("kernel/test_first.py", text))
        plain = ("python -m pytest -q test_a.py", "python -m unittest -v test_a", "pytest test_a.py",
                 "python -m unittest test_a test_b",
                 "python -W ignore test_a.py", "NODE_PATH=/tmp/x python -u test_a.py",
                 "../venv/bin/python -m unittest test_a.py -v", 'python "test_a.py"')
        for cmd in plain:
            self.assertTrue(unrun.named_in_workflows("test_a.py", "      - run: %s\n" % cmd), cmd)
        # Anything that may run only part of a file, or that this reading can't be sure of, names nothing, so the
        # runner keeps those files: running one twice is safe, leaving one out is not.
        unclear = ("python3 test_a.py --fast",
                   "python3 test_a.py -k no_such_case_c96", "python3 test_a.py Suite.test_one",
                   "python -m pytest test_a.py -k test_other", "python -m pytest test_a.py::test_other",
                   "python -m unittest test_a -k test_other", 'python -m unittest test_a -k "test_other"',
                   "python -m unittest test_a  -k  test_other", "python -m unittest test_a -k=test_other",
                   "python -m unittest test_a -vk test_other", "python -m unittest test_a -k test_other.py",
                   "python -m pytest test_a.py -k test_other.py", "python -m unittest -vk test_other test_a",
                   "python -m unittest -p test_other.py", "python -m pytest --ignore=test_other.py test_a.py",
                   "python -m pytest --deselect test_other.py test_a.py",
                   "for f in test_*.py; do python $f; done", "python -m unittest test_other.Case.test_a",
                   "python -m unittest test_other.test_a", "python -m unittest discover -p 'test_other.py'")
        for cmd in unclear:
            text = "      - run: %s\n" % cmd
            self.assertFalse(unrun.named_in_workflows("test_other.py", text), cmd)
            self.assertFalse(unrun.named_in_workflows("test_a.py", text), cmd)

    def test_subshells_name_nothing(self):
        text = "      - run: (cd sub && python test_x.py) && python test_y.py\n"
        for p in ("sub/test_x.py", "test_y.py", "sub/test_y.py"):
            self.assertFalse(unrun.named_in_workflows(p, text), p)

    def test_a_title_names_nothing(self):
        for text in ("      - name: Runs test_a.py\n        run: python other.py\n",
                     "      - name: build && python test_a.py\n        run: python other.py\n"):
            self.assertFalse(unrun.named_in_workflows("test_a.py", text))
        block = "      - name: t\n        run: |\n          python one.py\n          python test_a.py\n      - name: u\n"
        self.assertTrue(unrun.named_in_workflows("test_a.py", block))

    def test_an_unclear_cd_stops_the_reading(self):
        for cmd in ('cd "sub" && python test_a.py', "cd $DIR && python test_a.py", "pushd sub && python test_a.py",
                    "cd && python test_a.py"):
            self.assertFalse(unrun.named_in_workflows("test_a.py", "      - run: %s\n" % cmd), cmd)

    def test_read_as_yaml(self):
        wf = ("on: pull_request\ndefaults:\n  run:\n    working-directory: kernel\njobs:\n  a:\n    runs-on: x\n    steps:\n"
              "      - uses: some/action@v1\n        with:\n          run: python test_with.py\n"
              "      - run: python test_k.py\n      - shell: pwsh\n        run: python test_ps.py\n"
              "      - working-directory: ${{ env.D }}\n        run: python test_expr.py\n"
              "      - run: >-\n          python\n          test_folded.py\n")
        self.assertTrue(unrun.named_in_workflows("kernel/test_k.py", wf))
        self.assertTrue(unrun.named_in_workflows("kernel/test_folded.py", wf))
        for p in ("test_with.py", "kernel/test_with.py", "kernel/test_ps.py", "test_k.py", "kernel/test_expr.py"):
            self.assertFalse(unrun.named_in_workflows(p, wf), p)
        self.assertFalse(unrun.named_in_workflows("test_a.py", "run: [python test_a.py\n"))  # unparseable

    def test_codex_49cc3db_cases(self):
        comment = "- run: |\n    echo ok # check && python test_x.py\n"
        self.assertFalse(unrun.named_in_workflows("test_x.py", comment))
        for wf in ("defaults: {run: {shell: pwsh}}\njobs: {a: {runs-on: ubuntu-latest, steps: [{run: python test_x.py}]}}",
                   "jobs: {a: {runs-on: ubuntu-latest, defaults: {run: {shell: python}}, steps: [{run: python test_x.py}]}}",
                   "jobs: {a: {runs-on: windows-latest, steps: [{run: python test_x.py}]}}",
                   "jobs: {a: {runs-on: '${{ matrix.os }}', steps: [{run: python test_x.py}]}}",
                   "jobs: {check: {runs-on: ubuntu-latest, defaults: {run: {working-directory: off}}, "
                   "steps: [{run: python test_x.py}]}}"):
            self.assertFalse(unrun.named_in_workflows("test_x.py", wf), wf)
        ok = "jobs: {a: {runs-on: windows-latest, defaults: {run: {shell: bash}}, steps: [{run: python test_x.py}]}}"
        self.assertTrue(unrun.named_in_workflows("test_x.py", ok))
        legs = "jobs: {a: {runs-on: '${{ matrix.os }}', strategy: {matrix: {os: [windows-latest, %s]}}, steps: [{run: python test_x.py}]}}"
        self.assertTrue(unrun.named_in_workflows("test_x.py", legs % "ubuntu-latest"))
        self.assertFalse(unrun.named_in_workflows("test_x.py", legs % "windows-2022"))

    def test_nonfinal_and_list_can_skip_cd_or_test(self):
        # C96 review finding (codex on beast, Discussions/2026-12-29-c96-cd-codex-beast):
        # a failed or skipped cd in a non-final && chain leaves following commands skipped or in an unknown folder.
        with open(os.path.join(unrun.HERE, "rows", "workflow-cd-cases.csv"), encoding="utf-8", newline="") as f:
            cases = list(csv.DictReader(f))
        self.assertGreaterEqual(len(cases), 6)
        for row in cases:
            script, path, want = row["script"], row["path"], bool(int(row["credit"]))
            with self.subTest(script=script):
                wf = {"jobs": {"a": {"runs-on": "ubuntu-latest", "steps": [{"run": script}]}}}
                self.assertEqual(unrun.named_in_workflows(path, yaml.safe_dump(wf)), want)

    def test_only_a_command_whose_failure_fails_the_step_counts(self):
        cases = {"python test_x.py\necho done": True, "python test_x.py && echo ok\necho done": False,
                 "echo a && python test_x.py": True, "echo a && python test_x.py\necho done": False, "cd sub && python ../test_x.py": True,
                 "python test_x.py && echo ok; echo done": False, "(python test_x.py) || true": False,
                 'echo "&&" python test_x.py': False, "false && python test_x.py; echo done": False,
                 "true ||\npython test_x.py": False, "python test_x.py && echo done": True, "python test_x.py && echo ok\necho done": False, "python test_x.py || true": False, "false || python test_x.py": False,
                 "python test_x.py | tee log": False, "python test_x.py &": False,
                 "if true; then python test_x.py; fi": False, "python test_x.py > log": False}
        for script, want in cases.items():
            wf = {"jobs": {"a": {"runs-on": "ubuntu-latest", "steps": [{"run": script}]}}}
            self.assertEqual(unrun.named_in_workflows("test_x.py", yaml.safe_dump(wf)), want, script)
        more = {"python test_x.py && echo ok\necho done >/dev/null": False, "false && python test_x.py\n(echo done)": False,
                "python\\\ntest_x.py": False, "# note \\\ncd sub\npython test_x.py": False, "true;# note \\\ncd sub\npython test_x.py": False,
            "echo $#; cd sub\npython test_x.py": False, "echo ${#var}; cd sub\npython test_x.py": False,
            "echo a#b; cd sub\npython test_x.py": False, "python test_x.py#copy": False,
            "echo '#'; cd sub\npython test_x.py": False,
            "cat <<true\n# note \\\ntrue\npython test_x.py\ntrue": False,
            "cat <<'true'\n# note \\\ntrue\npython test_x.py\ntrue": True,
            "cat <<true\n# note \\\\\ntrue\npython test_x.py\ntrue": True,
            "echo hi # a comment\npython test_x.py": True,
            "echo x\u00a0#y; cd sub\npython test_x.py": False, "echo x\u2003#y; cd sub\npython test_x.py": False,
            "echo x\x0bpython test_x.py": False, "echo x\x0cpython test_x.py": False,
            "echo x\u2028python test_x.py": False, "echo x\u2029python test_x.py": False,
            "echo x\t#y; cd sub\npython test_x.py": True, "echo 'a\\\ncd sub\npython test_x.py": False, "f() {\npython test_x.py\n}": False,
                "cat <<'EOF'\npython test_x.py\nEOF": False, "cat <<EOF\npython other.py\nEOF\npython test_x.py": True,
                "cat <<-EOF\n\tpython test_x.py\n\tEOF\necho ok > log": False, "cat <<EOF\npython test_x.py": False,
                "python -m pytest -q -p no:cacheprovider test_x.py": True, "python -m pytest -p no:other test_x.py": False,
                "echo done > log\npython test_x.py": True}
        for script, want in more.items():
            wf = {"jobs": {"a": {"runs-on": "ubuntu-latest", "steps": [{"run": script}]}}}
            self.assertEqual(unrun.named_in_workflows("test_x.py", yaml.safe_dump(wf)), want, script)
        xargs = {"xargs -t -P 3 -n 1 python <<'TESTS'\ntest_x.py\ntest_y.py\nTESTS": True,
                 "xargs -n1 python <<EOF\ntest_x.py\nEOF": True,
                 "xargs python <<'T'\ntest_y.py\ntest_x.py\nT": False,  # without -n 1 only the first runs
                 "xargs -n 1 -I{} python {} <<'T'\ntest_x.py\nT": False,
                 "xargs -n 1 python <<EOF\n$DIR/test_x.py\nEOF": False,
                 "xargs -n 1 python <<'T'\ntest_x.py -k a\nT": False,
                 "xargs -n 1 python <<'T' || true\ntest_x.py\nT": False,
                 "xargs -n 1 python <<'T' > log\ntest_x.py\nT": False,
                 "xargs -n 1 python <<'T'\ntest_x.py": False,
                 "xargs -n 1 python <<'T'\ntest_y.py\\\ntest_x.py\nT": False,
                 "xargs -n 1 python <<'T'\ntest_y.py\\\nT\npython other.py": False,
                 "xargs -n 1 python <<'T'\n'test_x.py'\nT": False}
        for script, want in xargs.items():
            wf = {"jobs": {"a": {"runs-on": "ubuntu-latest", "steps": [{"run": script}]}}}
            self.assertEqual(unrun.named_in_workflows("test_x.py", yaml.safe_dump(wf)), want, script)
        piped = {"jobs": {"a": {"runs-on": "ubuntu-latest", "steps": [{"shell": "bash", "run": "python test_x.py | tee log"}]}}}
        self.assertTrue(unrun.named_in_workflows("test_x.py", yaml.safe_dump(piped)))

    def test_comments_name_nothing(self):
        text = "      # python a/test_old.py\n      - run: python b/test_new.py  # replaces a/test_old.py\n"
        self.assertFalse(unrun.named_in_workflows("a/test_old.py", text))
        self.assertTrue(unrun.named_in_workflows("b/test_new.py", text))

    def test_paths_compare_with_forward_slashes(self):
        text = "      - working-directory: kernel\n        run: python ./sub/../test_k.py\n"
        self.assertTrue(unrun.named_in_workflows("kernel/test_k.py", text))

    def test_script_or_pytest(self):
        bodies = {
            "test_s.py": "if __name__ == '__main__':\n    pass\n",
            "test_p.py": "def test_x():\n    pass\n",
            "test_t.py": "import sys\nok = True\nsys.exit(0 if ok else 1)\n",
            "test_m.py": "def test_x():\n    pass\n\ndef test_y():\n    pass\n\nif __name__ == '__main__':\n    test_x()\n",
            "test_n.py": "def test_x():\n    pass\n\ndef test_y():\n    pass\n\nif __name__ == '__main__':\n    test_x()  # test_y is slow\n",
            "test_q.py": '"""test_y"""\ndef test_x():\n    pass\n\ndef test_y():\n    pass\n\nif __name__ == "__main__":\n    test_x()\n',
            "test_c.py": "def test_x(tmp):\n    pass\n\nif __name__ == '__main__':\n    test_x('/tmp')\n",
            "test_u.py": "import unittest\nclass T(unittest.TestCase):\n    pass\n\nif __name__ == '__main__':\n    unittest.main()\n",
            "test_v.py": "import unittest\ndef test_x():\n    pass\nclass T(unittest.TestCase):\n    pass\n\nif __name__ == '__main__':\n    unittest.main()\n",
            "test_d.py": '"""Run as __main__ for details."""\ndef test_x():\n    pass\n',
        }
        with tempfile.TemporaryDirectory() as d:
            for name, body in bodies.items():
                with open(os.path.join(d, name), "w") as f:
                    f.write(body)
            kinds = {n: ["pytest" if "pytest" in c else "script" for c in unrun.run_commands(n, d)] for n in bodies}
            so_rows = [{"path": "test_t.py", "why": "exits at import", "until": "guard with __main__"}]
            so_kinds = ["pytest" if "pytest" in c else "script" for c in unrun.run_commands("test_t.py", d, script_only=so_rows)]
        self.assertEqual(kinds, {
            "test_s.py": ["script", "pytest"],
            "test_p.py": ["pytest"],
            "test_t.py": ["pytest"],
            "test_m.py": ["script", "pytest"],
            "test_n.py": ["script", "pytest"],
            "test_q.py": ["script", "pytest"],
            "test_c.py": ["script", "pytest"],
            "test_u.py": ["script", "pytest"],
            "test_v.py": ["script", "pytest"],
            "test_d.py": ["pytest"],
        })
        self.assertEqual(so_kinds, ["script"])

    def test_skip_rows_need_a_why(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "skip.csv")
            with open(p, "w") as f:
                f.write("path,kind,why\nx/,frozen,\n")
            with self.assertRaises(ValueError):
                unrun.load_skips(p)

    def test_tracked_paths_survive_git_quoting(self):
        # From codex on derpy's PR 1332: git quotes non-ASCII paths unless asked for -z.
        with open(os.path.join(unrun.HERE, "rows", "discovery.csv"), encoding="utf-8", newline="") as f:
            cases = list(csv.DictReader(f))
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q"], cwd=d, check=True)
            subprocess.run(["git", "config", "core.quotePath", "true"], cwd=d, check=True)
            for row in cases:
                path = os.path.join(d, row["path"])
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write("assert True\n")
            subprocess.run(["git", "add", "-f", "."], cwd=d, check=True)
            run, skipped = unrun.plan(unrun.tracked_tests(d), "", [])
            self.assertEqual(run, sorted(r["path"] for r in cases if r["expected"] == "run"))
            self.assertEqual(skipped, [])
            for path in run:
                cmds = unrun.run_commands(path, d)
                self.assertEqual([cmds[0][:3], cmds[0][-1]], [[sys.executable, "-m", "pytest"], path])

    def test_a_pipe_never_hides_a_failure(self):
        """audit3 AG-P2-3: GitHub's default run shell is bash -e without pipefail, so 'cmd | tee' passes when cmd
        fails. A step that pipes must say shell: bash (which adds pipefail) or set pipefail itself."""
        import yaml
        bad = []
        for fn in sorted(os.listdir(unrun.WORKFLOWS)):
            if not fn.endswith((".yml", ".yaml")):
                continue
            with open(os.path.join(unrun.WORKFLOWS, fn), encoding="utf-8") as f:
                doc = yaml.safe_load(f)
            for name, job in (doc.get("jobs") or {}).items():
                default = ((job.get("defaults") or {}).get("run") or {}).get("shell") or \
                          ((doc.get("defaults") or {}).get("run") or {}).get("shell")
                for step in job.get("steps") or []:
                    run = step.get("run") or ""
                    if "| tee" in run and (step.get("shell") or default) != "bash" and "pipefail" not in run:
                        bad.append("%s/%s: %s" % (fn, name, step.get("name") or run[:40]))
        self.assertEqual(bad, [])

    def test_committed_skip_rows_load(self):
        rows = unrun.load_skips()
        self.assertTrue(all(r["kind"] for r in rows))

    def test_committed_script_only_rows_load_and_validate(self):
        with open(unrun.SCRIPT_ONLY, encoding="utf-8", newline="") as f:
            header = next(csv.reader(f))
        self.assertEqual(header, ["path", "kind", "why", "until"])
        rows = unrun.load_script_only()
        import_exit = [r for r in rows if r["kind"] == "import_exit"]
        main_only = [r for r in rows if r["kind"] == "main_only"]
        self.assertEqual(len(import_exit), 7)
        self.assertEqual(len(main_only), 6)
        self.assertEqual(len(rows), 13)
        for r in import_exit:
            full = os.path.join(unrun.REPO, r["path"])
            self.assertTrue(os.path.isfile(full), r["path"])
            self.assertTrue(r["why"].strip(), r["path"])
            self.assertTrue(r["until"].strip(), r["path"])
            with open(full, encoding="utf-8") as f:
                findings = unrun.lint_test_file(f.read())
            self.assertTrue(
                any(rule == "import_time_exit" for rule, _, _ in findings),
                f"stale rows/script-only.csv import_exit entry (no import_time_exit; delete row): {r['path']}",
            )
        for r in main_only:
            full = os.path.join(unrun.REPO, r["path"])
            self.assertTrue(os.path.isfile(full), r["path"])
            self.assertTrue(r["why"].strip(), r["path"])
            self.assertTrue(r["until"].strip(), r["path"])
            with open(full, encoding="utf-8") as f:
                src = f.read()
            self.assertTrue(unrun._has_main_guard(src), f"main_only row lacks __main__ guard: {r['path']}")
            self.assertFalse(unrun._has_import_time_exit(src), f"main_only row has import_time_exit: {r['path']}")
            self.assertFalse(unrun._has_pytest_defs(src), f"main_only row has pytest defs: {r['path']}")
            col = subprocess.run(
                [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", r["path"]],
                cwd=unrun.REPO, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30,
            )
            self.assertEqual(col.returncode, 5, f"stale main_only row (pytest collected > 0): {r['path']}\n{col.stdout}{col.stderr}")
        with tempfile.TemporaryDirectory() as d:
            for bad_csv in (
                "path,kind,why,until\na/test_x.py,import_exit,reason,\n",
                "path,kind,why,until\na/test_x.py,import_exit,,move to main\n",
                "path,kind,why,until\na/test_x.py,bogus,reason,move to main\n",
                "path,kind,why,until\na/test_x.py,,reason,move to main\n",
                "path,kind,why,until\na\\test_x.py,import_exit,reason,move to main\n",
                "path,kind,why,until\na/test_x.py,import_exit,r1,u1\na/test_x.py,import_exit,r2,u2\n",
            ):
                p = os.path.join(d, "script-only.csv")
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(bad_csv)
                with self.assertRaises(ValueError):
                    unrun.load_script_only(p)

    def test_main_only_row_gates_zero_collected_and_lints_stale(self):
        # cloud/658: collected=0 passes ONLY when rostered as kind=main_only in rows/script-only.csv after a
        # passing script run; script failure, added pytest failure, or stale main_only rows fail closed.
        ok_src = (
            "def run_checks():\n"
            "    assert 1 + 1 == 2\n"
            "if __name__ == '__main__':\n"
            "    run_checks()\n"
        )
        fail_script_src = (
            "def run_checks():\n"
            "    assert False, 'main_only_script_fail'\n"
            "if __name__ == '__main__':\n"
            "    run_checks()\n"
        )
        added_pytest_fail = ok_src + "def test_added():\n    assert False, 'added_pytest_boom'\n"
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, ".github", "workflows"), exist_ok=True)
            os.makedirs(os.path.join(d, "tools", "unrun-tests", "rows"), exist_ok=True)
            shutil.copy2(os.path.join(unrun.HERE, "unrun.py"), os.path.join(d, "tools", "unrun-tests", "unrun.py"))
            with open(os.path.join(d, "tools", "unrun-tests", "rows", "skip.csv"), "w", encoding="utf-8", newline="\n") as f:
                f.write("path,kind,why\n")
            with open(os.path.join(d, "test_mo.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(ok_src)
            # Unrostered: collected=0 MUST fail closed with rc=5.
            res_unrostered = unrun.attempt("test_mo.py", d, 60, repo=d, script_only=[])
            self.assertEqual(res_unrostered.returncode, 5, res_unrostered.stdout + res_unrostered.stderr)
            self.assertIn("collected=0 requires", res_unrostered.stderr)
            # Rostered as main_only: script + pytest both run; collected=0 passes.
            mo_rows = [{"path": "test_mo.py", "kind": "main_only", "why": "checks in __main__", "until": "convert"}]
            self.assertEqual(len(unrun.run_commands("test_mo.py", d, script_only=mo_rows)), 2)
            res_ok = unrun.attempt("test_mo.py", d, 60, repo=d, script_only=mo_rows)
            self.assertEqual(res_ok.returncode, 0, res_ok.stdout + res_ok.stderr)
            self.assertEqual(res_ok.receipt["collected"], 0)
            # Script failure fails even when rostered main_only.
            with open(os.path.join(d, "test_mo.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(fail_script_src)
            res_sf = unrun.attempt("test_mo.py", d, 60, repo=d, script_only=mo_rows)
            self.assertNotEqual(res_sf.returncode, 0)
            self.assertIn("main_only_script_fail", res_sf.stdout + res_sf.stderr)
            # Added failing pytest function still runs and fails, AND --lint flags stale_script_only_row.
            with open(os.path.join(d, "test_mo.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(added_pytest_fail)
            res_ap = unrun.attempt("test_mo.py", d, 60, repo=d, script_only=mo_rows)
            self.assertEqual(res_ap.returncode, 1, res_ap.stdout + res_ap.stderr)
            self.assertIn("added_pytest_boom", res_ap.stdout + res_ap.stderr)
            with open(os.path.join(d, "tools", "unrun-tests", "rows", "script-only.csv"), "w", encoding="utf-8", newline="\n") as f:
                f.write("path,kind,why,until\ntest_mo.py,main_only,checks in __main__,convert\n")
            subprocess.run(["git", "init", "-q"], cwd=d, check=True)
            subprocess.run(["git", "-c", "core.autocrlf=false", "add", "-f", "."], cwd=d, check=True)
            lint = subprocess.run(
                [sys.executable, os.path.join("tools", "unrun-tests", "unrun.py"), "--lint"],
                cwd=d, capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(lint.returncode, 1, lint.stdout + lint.stderr)
            self.assertIn("stale_script_only_row", lint.stdout)
            # Removing __main__ guard also makes main_only fail both runtime (rc=5) and --lint.
            with open(os.path.join(d, "test_mo.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write("assert True\n")
            res_nomain = unrun.attempt("test_mo.py", d, 60, repo=d, script_only=mo_rows)
            self.assertEqual(res_nomain.returncode, 5, res_nomain.stdout + res_nomain.stderr)
            lint2 = subprocess.run(
                [sys.executable, os.path.join("tools", "unrun-tests", "unrun.py"), "--lint"],
                cwd=d, capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(lint2.returncode, 1, lint2.stdout + lint2.stderr)
            self.assertIn("stale_script_only_row", lint2.stdout)

    def test_receipt_overridden_exit0_zero_collected_fails_closed(self):
        # Even if a conftest hook rewrites session.exitstatus from 5 to 0 when collected == 0,
        # unrostered collected == 0 must still fail closed.
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "conftest.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write("def pytest_sessionfinish(session, exitstatus):\n    if exitstatus == 5:\n        session.exitstatus = 0\n")
            with open(os.path.join(d, "test_empty_override.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write("assert True\n")
            res = unrun.attempt("test_empty_override.py", d, 60, repo=d, script_only=[])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("collected=0", res.stderr)
            self.assertEqual(res.receipt["collected"], 0)
            self.assertEqual(res.receipt["rc"], 0)

    def test_collection_error_sessionfinish_override_fails_closed(self):
        # PR 82 codex-derpy fold6 review: pytest_collectreport counts report.failed into errors so
        # --continue-on-collection-errors + pytest_sessionfinish overriding exitstatus to 0 or 5
        # fails closed even on a rostered main_only file, while a clean main_only script still passes.
        cases_path = os.path.join(unrun.HERE, "rows", "collection-error-cases.csv")
        with open(cases_path, encoding="utf-8", newline="") as f:
            cases = list(csv.DictReader(f))
        self.assertGreaterEqual(len(cases), 6)
        with open(os.path.join(unrun.HERE, "rows", "runner-rules.csv"), encoding="utf-8", newline="") as f:
            valid_rules = {r["rule"] for r in csv.DictReader(f)}
        for row in cases:
            self.assertIn(row["rule"], valid_rules, row["id"])
            self.assertTrue(row["why"].strip(), row["id"])
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "test_col.py"), "w", encoding="utf-8", newline="\n") as f:
                    f.write(row["source"])
                opts = ["--capture=sys"]
                if row["continue_on_errors"] == "True":
                    opts.append("--continue-on-collection-errors")
                with open(os.path.join(d, "pytest.ini"), "w", encoding="utf-8", newline="\n") as f:
                    f.write("[pytest]\naddopts = " + " ".join(opts) + "\n")
                if row["sessionfinish"].strip():
                    with open(os.path.join(d, "conftest.py"), "w", encoding="utf-8", newline="\n") as f:
                        f.write(
                            "def pytest_sessionfinish(session):\n"
                            "    session.exitstatus = %s\n" % row["sessionfinish"].strip()
                        )
                so_rows = (
                    [{"path": "test_col.py", "kind": "main_only", "why": "main_only control", "until": "convert"}]
                    if row["rostered_main_only"] == "True"
                    else []
                )
                res = unrun.attempt("test_col.py", d, 60, repo=d, script_only=so_rows)
                self.assertIsInstance(res.receipt, dict, row["id"])
                self.assertEqual(res.receipt["rc"], int(row["expect_receipt_rc"]), f"{row['id']}: {res.receipt}")
                self.assertEqual(res.receipt["errors"], int(row["expect_errors"]), f"{row['id']}: {res.receipt}")
                self.assertEqual(
                    res.receipt["interrupted"],
                    row["expect_interrupted"] == "True",
                    f"{row['id']}: {res.receipt}",
                )
                self.assertEqual(res.returncode, int(row["expect_runner_rc"]), f"{row['id']}: {res.stdout}{res.stderr}")
                if int(row["expect_errors"]) > 0 and int(row["expect_receipt_rc"]) in (0, 5):
                    self.assertIn("errors=1", res.stderr, row["id"])

    def test_stale_script_only_row_still_runs_pytest_and_fails_lint(self):
        # PR 82 claude-derpy probe6 #5: a rostered file that now guards its exit and adds a failing pytest test
        # must NOT be silently skipped; run_commands falls back to script+pytest and --lint flags stale_script_only_row.
        src = (
            "import sys\n"
            "def test_fail():\n"
            "    assert False, 'stale roster caught'\n"
            "if __name__ == '__main__':\n"
            "    sys.exit(0)\n"
        )
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, ".github", "workflows"), exist_ok=True)
            os.makedirs(os.path.join(d, "tools", "unrun-tests", "rows"), exist_ok=True)
            shutil.copy2(os.path.join(unrun.HERE, "unrun.py"), os.path.join(d, "tools", "unrun-tests", "unrun.py"))
            with open(os.path.join(d, "tools", "unrun-tests", "rows", "skip.csv"), "w", encoding="utf-8", newline="\n") as f:
                f.write("path,kind,why\n")
            with open(os.path.join(d, "tools", "unrun-tests", "rows", "script-only.csv"), "w", encoding="utf-8", newline="\n") as f:
                f.write("path,why,until\ntest_stale.py,used to exit at import,guard behind __main__\n")
            with open(os.path.join(d, "test_stale.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(src)
            rows = [{"path": "test_stale.py", "why": "used to exit at import", "until": "guard behind __main__"}]
            cmds = unrun.run_commands("test_stale.py", d, script_only=rows)
            self.assertEqual(len(cmds), 2)
            res = unrun.attempt("test_stale.py", d, 60, repo=d, script_only=rows)
            self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("stale roster caught", res.stdout + res.stderr)
            subprocess.run(["git", "init", "-q"], cwd=d, check=True)
            subprocess.run(["git", "-c", "core.autocrlf=false", "add", "-f", "."], cwd=d, check=True)
            lint = subprocess.run(
                [sys.executable, os.path.join("tools", "unrun-tests", "unrun.py"), "--lint"],
                cwd=d, capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(lint.returncode, 1, lint.stdout + lint.stderr)
            self.assertIn("stale_script_only_row", lint.stdout)

    def test_pytest_addopts_workflow_discovery_and_subprocess_sanitization(self):
        # PR 82 codex-beast discovery review: PYTEST_ADDOPTS in workflow/job/step env, shell export/assign, or
        # inline prefix withholds pytest coverage credit; inherited PYTEST_ADDOPTS is stripped in subprocess.
        target = "test_witness.py"
        base_cmd = "python3 -m pytest -q -p no:cacheprovider " + target
        variants = [
            ("control", "", False),
            ("inline_collect", "--collect-only", True),
            ("step_env", "-k ok", True),
            ("job_env", "-k ok", True),
            ("workflow_env", "-k ok", True),
            ("export_collect", "--collect-only", True),
            ("export_quoted", "-k ok", True),
            ("assign_then_export", "--collect-only", True),
            ("inline_quoted", "-k ok", True),
            ("step_clears_workflow", "", False),
        ]
        for scope, flags, expect_scheduled in variants:
            step = {"run": base_cmd}
            job = {"runs-on": "ubuntu-latest", "steps": [step]}
            doc = {"on": "pull_request", "jobs": {"checks": job}}
            if scope == "inline_collect":
                step["run"] = f"PYTEST_ADDOPTS={flags} {base_cmd}"
            elif scope == "inline_quoted":
                step["run"] = f'PYTEST_ADDOPTS="{flags}" {base_cmd}'
            elif scope == "export_collect":
                step["run"] = f"export PYTEST_ADDOPTS={flags}\n{base_cmd}"
            elif scope == "export_quoted":
                step["run"] = f'export PYTEST_ADDOPTS="{flags}"\n{base_cmd}'
            elif scope == "assign_then_export":
                step["run"] = f"PYTEST_ADDOPTS={flags}\nexport PYTEST_ADDOPTS\n{base_cmd}"
            elif scope == "step_env":
                step["env"] = {"PYTEST_ADDOPTS": flags}
            elif scope == "job_env":
                job["env"] = {"PYTEST_ADDOPTS": flags}
            elif scope == "workflow_env":
                doc["env"] = {"PYTEST_ADDOPTS": flags}
            elif scope == "step_clears_workflow":
                doc["env"] = {"PYTEST_ADDOPTS": "-k ok"}
                step["env"] = {"PYTEST_ADDOPTS": ""}
            run, _ = unrun.plan([target], yaml.safe_dump(doc), [])
            self.assertEqual(target in run, expect_scheduled, f"{scope}: run={run}")
        # Script runs are unaffected by PYTEST_ADDOPTS in workflow env.
        script_wf = {"on": "pull_request", "env": {"PYTEST_ADDOPTS": "-k ok"},
                     "jobs": {"checks": {"runs-on": "ubuntu-latest", "steps": [{"run": "python3 " + target}]}}}
        run_s, _ = unrun.plan([target], yaml.safe_dump(script_wf), [])
        self.assertNotIn(target, run_s)
        # PR 82 codex-beast fold5/6 finding + claude-derpy second read: earlier step writing PYTEST_ADDOPTS to
        # $GITHUB_ENV or ${{ github.env }} dirties later steps in the SAME job, while preserving credit for an
        # earlier clean step, a separate job, and unrelated writes.
        for env_write in (
            'echo "PYTEST_ADDOPTS=-k ok" >> "$GITHUB_ENV"',
            'echo "PYTEST_ADDOPTS=-k ok" >> ${{ github.env }}',
            'echo "PYTEST_ADDOPTS=-k ok" >> "${{ GITHUB.ENV }}"',
        ):
            gh_env_dirty = {
                "on": "pull_request",
                "jobs": {"checks": {"runs-on": "ubuntu-latest", "steps": [
                    {"run": env_write},
                    {"run": base_cmd},
                ]}},
            }
            self.assertIn(target, unrun.plan([target], yaml.safe_dump(gh_env_dirty), [])[0], env_write)
        gh_env_earlier_clean = {
            "on": "pull_request",
            "jobs": {"checks": {"runs-on": "ubuntu-latest", "steps": [
                {"run": base_cmd},
                {"run": 'echo "PYTEST_ADDOPTS=-k ok" >> "$GITHUB_ENV"'},
            ]}},
        }
        self.assertNotIn(target, unrun.plan([target], yaml.safe_dump(gh_env_earlier_clean), [])[0])
        gh_env_other_job = {
            "on": "pull_request",
            "jobs": {
                "dirty": {"runs-on": "ubuntu-latest", "steps": [{"run": 'echo "PYTEST_ADDOPTS=-k ok" >> "$GITHUB_ENV"'}]},
                "clean": {"runs-on": "ubuntu-latest", "steps": [{"run": base_cmd}]},
            },
        }
        self.assertNotIn(target, unrun.plan([target], yaml.safe_dump(gh_env_other_job), [])[0])
        gh_env_unrelated = {
            "on": "pull_request",
            "jobs": {"checks": {"runs-on": "ubuntu-latest", "steps": [
                {"run": 'echo "NODE_PATH=/tmp/x" >> "$GITHUB_ENV"'},
                {"run": base_cmd},
            ]}},
        }
        self.assertNotIn(target, unrun.plan([target], yaml.safe_dump(gh_env_unrelated), [])[0])
        gh_ctx_unrelated = {
            "on": "pull_request",
            "jobs": {"checks": {"runs-on": "ubuntu-latest", "steps": [
                {"run": 'echo "NODE_PATH=/tmp/x" >> ${{ github.env }}'},
                {"run": base_cmd},
            ]}},
        }
        self.assertNotIn(target, unrun.plan([target], yaml.safe_dump(gh_ctx_unrelated), [])[0])
        # Inherited PYTEST_ADDOPTS in the runner's own environment must be stripped for its pytest subprocess.
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, target), "w", encoding="utf-8", newline="\n") as f:
                f.write("def test_ok():\n    pass\ndef test_red():\n    assert False, 'not filtered'\n")
            old = os.environ.get("PYTEST_ADDOPTS")
            try:
                for val in ("-k ok", "--collect-only"):
                    os.environ["PYTEST_ADDOPTS"] = val
                    res = unrun.attempt(target, d, 60, repo=d, script_only=[])
                    self.assertEqual(res.returncode, 1, f"PYTEST_ADDOPTS={val}: {res.stdout + res.stderr}")
                    self.assertIn("not filtered", res.stdout + res.stderr)
                    self.assertEqual(res.receipt["collected"], 2)
                    self.assertEqual(res.receipt["deselected"], 0)
            finally:
                if old is None:
                    os.environ.pop("PYTEST_ADDOPTS", None)
                else:
                    os.environ["PYTEST_ADDOPTS"] = old

    def test_pytest_deselected_guard_preserves_rc_and_catches_filters(self):
        # PR 82 codex-beast deselection review + cloud/658 zero-collected roster rule:
        # local pytest.ini addopts filters emit pytest_deselected; require deselected == 0 on both exit 0 and
        # main_only exit 5, keeping original receipt['rc'], and require a main_only row for collected == 0.
        mo_row = [{"path": "test_pair.py", "kind": "main_only", "why": "checks in __main__", "until": "convert"}]
        cases = [
            # (name, addopts, has_script, red, so_rows, expect_receipt_rc, expect_deselected, expect_fail)
            ("baseline", "", False, True, [], 1, 0, True),
            ("partial", "-k ok", False, True, [], 0, 1, True),
            ("mixed", "-k ok", True, True, [], 0, 1, True),
            ("empty", "-k absent", True, True, mo_row, 5, 2, True),
            ("pure_empty", "-k absent", False, True, [], 5, 2, True),
            ("green", "", False, False, [], 0, 0, False),
            ("no_items_unrostered", "", True, None, [], 5, 0, True),
            ("no_items_rostered", "", True, None, mo_row, 5, 0, False),
        ]
        for name, opt, script, red, so_rows, want_rec_rc, want_desel, want_fail in cases:
            with tempfile.TemporaryDirectory() as d:
                body = 'if __name__ == "__main__":\n    pass\n' if script else ""
                if red is not None:
                    body += f"def test_ok():\n    pass\ndef test_red():\n    assert {not red}\n"
                with open(os.path.join(d, "test_pair.py"), "w", encoding="utf-8", newline="\n") as f:
                    f.write(body)
                with open(os.path.join(d, "pytest.ini"), "w", encoding="utf-8", newline="\n") as f:
                    f.write(f"[pytest]\naddopts = {opt}\n")
                res = unrun.attempt("test_pair.py", d, 60, repo=d, script_only=so_rows)
                self.assertIsInstance(res.receipt, dict, name)
                self.assertEqual(res.receipt["rc"], want_rec_rc, f"{name}: {res.receipt}")
                self.assertEqual(res.receipt["deselected"], want_desel, f"{name}: {res.receipt}")
                if want_fail:
                    self.assertNotEqual(res.returncode, 0, f"{name}: {res.stdout + res.stderr}")
                    if want_desel:
                        self.assertIn(f"deselected={want_desel}", res.stderr, name)
                else:
                    self.assertEqual(res.returncode, 0, f"{name}: {res.stdout + res.stderr}")

    def test_script_only_row_gates_import_exit(self):
        src = "import sys\nassert 1 == 1\nsys.exit(0)\n"
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "test_imp_exit.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(src)
            # Without a row in script-only.csv, pytest runs and fails with internal error 3 on SystemExit(0).
            self.assertEqual(len(unrun.run_commands("test_imp_exit.py", d)), 1)
            res_unrostered = unrun.attempt("test_imp_exit.py", d, 60, repo=d)
            self.assertEqual(res_unrostered.returncode, 3, res_unrostered.stdout + res_unrostered.stderr)
            # With an explicit import_exit row, only the script runs and passes with script_only receipt.
            rows = [{"path": "test_imp_exit.py", "kind": "import_exit", "why": "exits on import", "until": "guard with __main__"}]
            self.assertEqual(unrun.run_commands("test_imp_exit.py", d, script_only=rows), [[sys.executable, "test_imp_exit.py"]])
            res_rostered = unrun.attempt("test_imp_exit.py", d, 60, repo=d, script_only=rows)
            self.assertEqual(res_rostered.returncode, 0, res_rostered.stdout + res_rostered.stderr)
            self.assertEqual(res_rostered.receipt, {"script_only": True})

    def test_pytest_sys_argv_isolation(self):
        # Mimics data/stage-a/checks/static_checks.py reading sys.argv[1:] at import time.
        src = (
            "import sys, unittest\n"
            "EXTRA_ARGS = list(sys.argv[1:])\n"
            "class CheckArgv(unittest.TestCase):\n"
            "    def test_no_pytest_flags_in_argv(self):\n"
            "        self.assertEqual(EXTRA_ARGS, [])\n"
            "if __name__ == '__main__':\n"
            "    unittest.main()\n"
        )
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "test_argv_iso.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(src)
            res = unrun.attempt("test_argv_iso.py", d, 60, repo=d)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual(res.receipt["collected"], 1)
            self.assertEqual(res.receipt["passed"], 1)

    def test_receipt_counts_and_cli_output(self):
        src = (
            "import pytest\n"
            "def test_one():\n"
            "    assert True\n"
            "@pytest.mark.skip(reason='demo')\n"
            "def test_two():\n"
            "    assert False\n"
        )
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, ".github", "workflows"), exist_ok=True)
            os.makedirs(os.path.join(d, "tools", "unrun-tests", "rows"), exist_ok=True)
            shutil.copy2(os.path.join(unrun.HERE, "unrun.py"), os.path.join(d, "tools", "unrun-tests", "unrun.py"))
            shutil.copy2(os.path.join(unrun.HERE, "rows", "skip.csv"), os.path.join(d, "tools", "unrun-tests", "rows", "skip.csv"))
            shutil.copy2(os.path.join(unrun.HERE, "rows", "script-only.csv"), os.path.join(d, "tools", "unrun-tests", "rows", "script-only.csv"))
            with open(os.path.join(d, "test_counts.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(src)
            subprocess.run(["git", "init", "-q"], cwd=d, check=True)
            subprocess.run(["git", "-c", "core.autocrlf=false", "add", "-f", "."], cwd=d, check=True)
            proc = subprocess.run(
                [sys.executable, os.path.join("tools", "unrun-tests", "unrun.py")],
                cwd=d, capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("[collected=2 passed=1 skipped=1]", proc.stdout)
            self.assertIn("pytest totals: collected=2 passed=1 skipped=1 failed=0 errors=0", proc.stdout)

    def test_lint_advisory_flags_import_and_forced_exits(self):
        self.assertEqual(unrun.lint_test_file("import sys\ndef test_ok():\n    assert True\nif __name__ == '__main__':\n    sys.exit(0)\n"), [])
        f_imp = unrun.lint_test_file("import sys\nsys.exit(0)\n")
        self.assertTrue(any(r == "import_time_exit" for r, _, _ in f_imp), f_imp)
        f_def = unrun.lint_test_file("import sys\ndef helper(x=sys.exit(0)):\n    pass\n")
        self.assertTrue(any(r == "import_time_exit" for r, _, _ in f_def), f_def)
        f_cls = unrun.lint_test_file("import sys\nclass H:\n    sys.exit(0)\n")
        self.assertTrue(any(r == "import_time_exit" for r, _, _ in f_cls), f_cls)
        f_atexit = unrun.lint_test_file("import atexit, os\natexit.register(os._exit, 0)\n")
        self.assertTrue(any(r == "forced_process_exit" for r, _, _ in f_atexit), f_atexit)
        f_thread = unrun.lint_test_file("import threading, os\ndef test_ok():\n    threading.Thread(target=os._exit, args=(0,)).start()\n")
        self.assertTrue(any(r == "forced_process_exit" for r, _, _ in f_thread), f_thread)

    def test_runner_rules_rows_match_code_and_cases(self):
        # Rows-first check: runner-rules.csv stays equal to unrun.py constants and covers runner-cases.csv.
        with open(os.path.join(unrun.HERE, "rows", "runner-rules.csv"), encoding="utf-8", newline="") as f:
            rules = list(csv.DictReader(f))
        with open(os.path.join(unrun.HERE, "rows", "runner-cases.csv"), encoding="utf-8", newline="") as f:
            cases = list(csv.DictReader(f))
        by_rule = {r["rule"]: r for r in rules}
        self.assertEqual(len(by_rule), len(rules))
        for r in rules:
            self.assertTrue(r["why"].strip(), r["rule"])
            self.assertTrue(hasattr(unrun, r["code_symbol"]), r["code_symbol"])
        self.assertEqual(os.path.basename(unrun.SCRIPT_ONLY), os.path.basename(by_rule["explicit_script_only_rows"]["value"]))
        self.assertEqual(by_rule["script_only_kinds"]["value"], "|".join(unrun.SCRIPT_ONLY_KINDS))
        self.assertEqual(os.path.basename(unrun.RUN_FROM_FOLDER), os.path.basename(by_rule["explicit_run_from_folder_rows"]["value"]))
        self.assertEqual(by_rule["async_test_discovery"]["value"], unrun.PYTEST_ASYNC_WARNING_FILTER)
        self.assertEqual(by_rule["zero_collected_requires_row"]["value"], str(unrun.PYTEST_ZERO_COLLECTED_REQUIRES_ROW))
        self.assertEqual(by_rule["pytest_receipt_integrity"]["value"], str(unrun.PYTEST_RECEIPT_REQUIRED))
        self.assertEqual(by_rule["pytest_subtests_separated"]["value"], str(unrun.PYTEST_SUBTESTS_SEPARATED))
        self.assertEqual(by_rule["pytest_zero_deselected"]["value"], str(unrun.PYTEST_ZERO_DESELECTED_REQUIRED))
        self.assertEqual(by_rule["pytest_module_skip_fails_closed"]["value"], str(unrun.PYTEST_MODULE_SKIP_FAILS_CLOSED))
        self.assertEqual(by_rule["pytest_addopts_stripped"]["value"], str(unrun.PYTEST_ADDOPTS_STRIPPED))
        self.assertEqual(by_rule["workflow_condition_check"]["value"], str(unrun.WORKFLOW_CONDITION_CHECK))
        self.assertEqual(by_rule["direct_script_no_trailing_args"]["value"], str(unrun.DIRECT_SCRIPT_NO_ARGS))
        self.assertEqual(by_rule["unittest_credit_requires_pure_testcase"]["value"], str(unrun.UNITTEST_CREDIT_REQUIRES_PURE_TESTCASE))
        self.assertEqual(by_rule["no_optimized_python_credit"]["value"], "|".join(sorted(unrun.PY_FLAGS)))
        self.assertEqual(os.path.basename(unrun.WORKFLOW_CD_CASES), os.path.basename(by_rule["nonfinal_and_cd_credit"]["value"]))
        self.assertEqual(by_rule["ast_lint_advisory"]["value"], "|".join(unrun.LINT_RULES))
        self.assertEqual(by_rule["pull_request_event_credit"]["value"], "|".join(unrun.PR_DEFAULT_TYPES))
        self.assertEqual(by_rule["pull_request_branches_credit"]["value"], "|".join(unrun.PR_BRANCHES_OK))
        self.assertEqual(by_rule["continue_on_error_withholds_credit"]["value"], str(unrun.CONTINUE_ON_ERROR_CHECK))
        used_rules = {c["rule"] for c in cases}
        self.assertTrue(used_rules.issubset(set(by_rule)), used_rules - set(by_rule))
        # Every rule except the dedicated multi-file/env/ini/cwd rules tested above appears in runner-cases.csv.
        direct_rules = {
            "explicit_script_only_rows",
            "script_only_kinds",
            "explicit_run_from_folder_rows",
            "ast_lint_advisory",
            "pytest_subtests_separated",
            "pytest_zero_deselected",
            "pytest_addopts_stripped",
            "workflow_condition_check",
            "direct_script_no_trailing_args",
            "unittest_credit_requires_pure_testcase",
            "no_optimized_python_credit",
            "nonfinal_and_cd_credit",
            "pull_request_event_credit",
            "pull_request_branches_credit",
            "continue_on_error_withholds_credit",
        }
        self.assertEqual(used_rules | direct_rules, set(by_rule))

    def test_workflow_must_run_on_pull_requests(self):
        # C96 (antigravity-derpy 12-31 trio review; codex-derpy c96-pr-event): workflow_steps() ignored on:, so a
        # push-only or workflow_dispatch-only workflow took credit from this pull-request runner. On master
        # 1df5f26a1e that hid tools/private-screen/test_roots.py (roots.yml push, branch-sweep.yml schedule).
        path = "test_x.py"

        def text(on):
            doc = {"jobs": {"a": {"runs-on": "ubuntu-latest", "steps": [{"run": "python " + path}]}}}
            if on is not unrun.MISSING:
                doc["on"] = on
            return yaml.safe_dump(doc)

        credit = ["pull_request", ["push", "pull_request"], {"pull_request": None}, {"pull_request": {}},
                  {"pull_request": {"paths": ["x/**"]}}, {"pull_request": {"branches": ["master"]}},
                  {"pull_request": {"branches": "**"}}, {"pull_request": {"types": ["opened", "synchronize", "reopened"]}},
                  {"push": {"branches": ["master"]}, "pull_request": None, "workflow_dispatch": None}, unrun.MISSING]
        withhold = ["push", ["push"], "workflow_dispatch", {"workflow_dispatch": None}, {"schedule": [{"cron": "0 3 * * *"}]},
                    {"push": {"branches": ["**"]}}, "pull_request_target", {"pull_request_target": None},
                    {"pull_request": {"types": ["closed"]}}, {"pull_request": {"types": ["opened"]}},
                    {"pull_request": {"types": "labeled"}}, {"pull_request": {"branches": ["release/**"]}},
                    {"pull_request": {"branches-ignore": ["gh-pages"]}}, {"pull_request": "x"}, None, 0, [], {}]
        for on in credit:
            self.assertEqual(unrun.plan([path], text(on), []), ([], []), on)
        for on in withhold:
            self.assertEqual(unrun.plan([path], text(on), []), ([path], []), on)
        # GitHub reads branches: in order, so a later exclusion undoes an earlier match (codex-derpy C96 review).
        for branches, fallback in [
            (["**", "!master"], True), (["master", "!m*"], True), (["*", "!**"], True),
            (["**", "!master", "master"], False), (["master", "release/**"], False),
            (["**", "!release/**"], True),  # conservative when the exclusion is unrelated
            (["master", 42], True),
        ]:
            workflow = text({"pull_request": {"branches": branches}})
            self.assertEqual(unrun.plan([path], workflow, []), ([path] if fallback else [], []), branches)
        # A bare `on:` key reads as YAML 1.1 True: both spellings count the same.
        self.assertEqual(unrun.plan([path], "on: push\njobs: {a: {runs-on: ubuntu-latest, steps: [{run: python test_x.py}]}}", []),
                         ([path], []))
        self.assertEqual(unrun.plan([path], "on: [pull_request]\njobs: {a: {runs-on: ubuntu-latest, steps: [{run: python test_x.py}]}}", []),
                         ([], []))
        # A push-only document doesn't spoil a pull_request document in the same text (one owner is enough).
        self.assertEqual(unrun.plan([path], text("push") + "\n---\n" + text("pull_request"), []), ([], []))

        # Every committed workflow declares on:, so the MISSING (fixture) reading never applies to a real one.
        for fn in sorted(os.listdir(unrun.WORKFLOWS)):
            if fn.endswith((".yml", ".yaml")):
                with open(os.path.join(unrun.WORKFLOWS, fn), encoding="utf-8") as f:
                    doc = yaml.safe_load(f)
                self.assertIsNot(unrun._runs_on_pull_request(doc), unrun.MISSING, fn)

        # The committed case: roots.yml and branch-sweep.yml run test_roots.py, but neither on pull requests.
        roots = "tools/private-screen/test_roots.py"
        if os.path.isfile(os.path.join(unrun.REPO, roots)):
            self.assertFalse(unrun.named_in_workflows(roots, unrun.workflow_text()), roots)

    def test_continue_on_error_withholds_credit(self):
        # C96 (antigravity-derpy 12-31 trio review): continue-on-error true on a job or step let a failing test
        # pass the workflow while still taking credit. Only absent or provably false values credit.
        path = "test_x.py"
        for val in (True, "true", "${{ true }}", "${{ matrix.experimental }}", 1, "yes", "", None,
                    "false", "FALSE", "${{ 'false' }}", "${{ false && true }}", "${{ false }} ", "x ${{ false }}", 0):
            for scope in ("job", "step"):
                st = {"run": "python " + path}
                jb = {"runs-on": "ubuntu-latest", "steps": [st]}
                (jb if scope == "job" else st)["continue-on-error"] = val
                doc = {"on": "pull_request", "jobs": {"check": jb}}
                self.assertEqual(unrun.plan([path], yaml.safe_dump(doc), []), ([path], []), f"{scope} {val!r}")
        # `${{ false }}` has no input that can change it, so it credits like the boolean (codex-derpy overlap check).
        for val in (False, "${{ false }}", "${{  false  }}", "${{ FALSE }}"):
            for scope in ("job", "step"):
                st = {"run": "python " + path}
                jb = {"runs-on": "ubuntu-latest", "steps": [st]}
                (jb if scope == "job" else st)["continue-on-error"] = val
                doc = {"on": "pull_request", "jobs": {"check": jb}}
                self.assertEqual(unrun.plan([path], yaml.safe_dump(doc), []), ([], []), f"{scope} {val!r}")
        # A bare step (fixture shape) reads the step's own continue-on-error too.
        self.assertEqual(unrun.plan([path], "run: python test_x.py\ncontinue-on-error: true\n", []), ([path], []))
        # needs treats a continue-on-error job as succeeded, so its dependents keep credit.
        doc = {"on": "pull_request", "jobs": {
            "flaky": {"runs-on": "ubuntu-latest", "continue-on-error": True, "steps": [{"run": "echo maybe"}]},
            "owner": {"runs-on": "ubuntu-latest", "needs": "flaky", "steps": [{"run": "python " + path}]}}}
        self.assertEqual(unrun.plan([path], yaml.safe_dump(doc), []), ([], []))
        # A later step still taints from a continue-on-error step's GITHUB_ENV write.
        doc = {"on": "pull_request", "jobs": {"check": {"runs-on": "ubuntu-latest", "steps": [
            {"continue-on-error": True, "run": 'echo "PYTEST_ADDOPTS=-k ok" >> "$GITHUB_ENV"'},
            {"run": "python -m pytest -q " + path}]}}}
        self.assertEqual(unrun.plan([path], yaml.safe_dump(doc), []), ([path], []))

    def test_workflow_job_and_step_conditions(self):
        # PR 82 C96 codex-beast finding: disabled or conditional jobs and steps must not suppress fallback tests,
        # while conditional steps still track GITHUB_ENV PYTEST_ADDOPTS changes and independent unconditional steps
        # keep credit.
        path = "tools/unrun-tests/test_unrun.py"
        with open(os.path.join(unrun.WORKFLOWS, "unrun-tests.yml"), encoding="utf-8") as f:
            raw_wf = f.read()

        # Reproduce all 6 cases from codex-beast's C96 probe verbatim.
        for case, scope, val, expected_fallback in (
            ("original", "none", None, False),
            ("removed", "step", None, True),
            ("disabled_bool", "step", False, True),
            ("disabled_expr", "step", "${{ false }}", True),
            ("disabled_job", "job", False, True),
            ("second_live_step", "step", False, False),
        ):
            doc = yaml.safe_load(raw_wf)
            if True in doc:
                doc["on"] = doc.pop(True)
            job = doc["jobs"]["unrun-tests"]
            steps = job["steps"]
            step = next(s for s in steps if s.get("run") == "python " + path)
            if case == "removed":
                steps.remove(step)
            if case == "second_live_step":
                steps.append(step.copy())
            if scope != "none" and val is not None:
                (job if scope == "job" else step)["if"] = val
            if scope == "job":
                steps.remove(step)
                doc["jobs"]["owner"] = {"runs-on": "ubuntu-latest", "steps": [step], "if": val}
                del job["if"]
            run, skips = unrun.plan([path], yaml.safe_dump(doc), [])
            self.assertEqual(skips, [], case)
            self.assertEqual(path in run, expected_fallback, case)

        # Exhaustive job/step condition values: only absent or provably true conditions grant credit.
        for val in (False, "false", "${{ false }}", "${{ FALSE }}", "github.event_name == 'push'",
                    "failure()", "${{ cancelled() }}", "", None, 0, 1, "true && false", "success() && vars.X"):
            for scope in ("job", "step"):
                st = {"run": "python " + path}
                jb = {"runs-on": "ubuntu-latest", "steps": [st]}
                (jb if scope == "job" else st)["if"] = val
                doc = {"on": "pull_request", "jobs": {"check": jb}}
                run, _ = unrun.plan([path], yaml.safe_dump(doc), [])
                self.assertIn(path, run, f"should NOT credit {scope} if={val!r}")

        for val in (True, "true", "TRUE", "${{ true }}", "${{  TRUE  }}", "success()", "${{ success() }}",
                    "always()", "${{ always() }}"):
            for scope in ("job", "step"):
                st = {"run": "python " + path}
                jb = {"runs-on": "ubuntu-latest", "steps": [st]}
                (jb if scope == "job" else st)["if"] = val
                doc = {"on": "pull_request", "jobs": {"check": jb}}
                run, _ = unrun.plan([path], yaml.safe_dump(doc), [])
                self.assertNotIn(path, run, f"should credit {scope} if={val!r}")

        # Conditional step writing PYTEST_ADDOPTS to GITHUB_ENV still taints later unconditional pytest steps.
        cond_env_wf = {
            "on": "pull_request",
            "jobs": {"checks": {"runs-on": "ubuntu-latest", "steps": [
                {"if": "inputs.filter == '1'", "run": 'echo "PYTEST_ADDOPTS=-k ok" >> "$GITHUB_ENV"'},
                {"run": "python -m pytest -q " + path},
            ]}},
        }
        self.assertIn(path, unrun.plan([path], yaml.safe_dump(cond_env_wf), [])[0])

        # Independent unconditional step in a separate live job still credits the test when another job is disabled.
        two_jobs_wf = {
            "on": "pull_request",
            "jobs": {
                "disabled_owner": {"runs-on": "ubuntu-latest", "if": False, "steps": [{"run": "python " + path}]},
                "live_owner": {"runs-on": "ubuntu-latest", "steps": [{"run": "python " + path}]},
            },
        }
        self.assertNotIn(path, unrun.plan([path], yaml.safe_dump(two_jobs_wf), [])[0])

        # PR 82 fold 10 (codex-beast transitive `needs` finding): reproduce all 3 misses + 3 controls from the
        # sibling probe verbatim, plus missing, cyclic, and malformed `needs` edge cases.
        for case, expected_fallback in (
            ("needs_false", True),
            ("needs_live", False),
            ("needs_chain", True),
            ("needs_list", True),
            ("needs_always", False),
            ("independent", False),
        ):
            doc = yaml.safe_load(raw_wf)
            if True in doc:
                doc["on"] = doc.pop(True)
            jobs = doc["jobs"]
            steps = jobs["unrun-tests"]["steps"]
            test_step = next(s for s in steps if s.get("run") == "python " + path)
            steps.remove(test_step)
            owner = jobs["owner"] = {"runs-on": "ubuntu-latest", "steps": [test_step]}
            jobs["gate"] = {"runs-on": "ubuntu-latest", "if": case == "needs_live", "steps": [{"run": "echo gate"}]}
            owner["needs"] = "gate"
            if case == "needs_always":
                owner["if"] = "always()"
            if case == "independent":
                steps.append(test_step.copy())
            if case in ("needs_chain", "needs_list"):
                jobs["middle"] = {"runs-on": "ubuntu-latest", "steps": [{"run": "echo middle"}]}
                if case == "needs_chain":
                    jobs["middle"]["needs"] = "gate"
                    owner["needs"] = "middle"
                else:
                    owner["needs"] = ["middle", "gate"]
            run, skips = unrun.plan([path], yaml.safe_dump(doc), [])
            self.assertEqual(skips, [], case)
            self.assertEqual(path in run, expected_fallback, case)

        # Conservative handling of missing, self-cyclic, mutually cyclic, malformed, and explicit `true`/`success()` needs.
        conservative_cases = {
            "missing_dep": {
                "owner": {"runs-on": "ubuntu-latest", "needs": "ghost", "steps": [{"run": "python " + path}]},
            },
            "missing_dep_even_always": {
                "owner": {"runs-on": "ubuntu-latest", "needs": "ghost", "if": "always()", "steps": [{"run": "python " + path}]},
            },
            "self_cycle": {
                "owner": {"runs-on": "ubuntu-latest", "needs": "owner", "if": "always()", "steps": [{"run": "python " + path}]},
            },
            "two_node_cycle": {
                "a": {"runs-on": "ubuntu-latest", "needs": "b", "steps": [{"run": "echo a"}]},
                "b": {"runs-on": "ubuntu-latest", "needs": "a", "if": "always()", "steps": [{"run": "python " + path}]},
            },
            "malformed_needs_int": {
                "owner": {"runs-on": "ubuntu-latest", "needs": 123, "steps": [{"run": "python " + path}]},
            },
            "malformed_needs_empty_str": {
                "owner": {"runs-on": "ubuntu-latest", "needs": "", "steps": [{"run": "python " + path}]},
            },
            "needs_false_with_if_true": {
                "gate": {"runs-on": "ubuntu-latest", "if": False, "steps": [{"run": "echo gate"}]},
                "owner": {"runs-on": "ubuntu-latest", "needs": "gate", "if": True, "steps": [{"run": "python " + path}]},
            },
            "needs_false_with_success": {
                "gate": {"runs-on": "ubuntu-latest", "if": False, "steps": [{"run": "echo gate"}]},
                "owner": {"runs-on": "ubuntu-latest", "needs": "gate", "if": "${{ success() }}", "steps": [{"run": "python " + path}]},
            },
        }
        for label, jobs_dict in conservative_cases.items():
            doc = {"on": "pull_request", "jobs": jobs_dict}
            self.assertIn(path, unrun.plan([path], yaml.safe_dump(doc), [])[0], label)

        # Positive control: live multi-hop chain and `always()` recovery in intermediate job grant credit.
        live_chain_wf = {
            "on": "pull_request",
            "jobs": {
                "gate": {"runs-on": "ubuntu-latest", "if": False, "steps": [{"run": "echo gate"}]},
                "middle": {"runs-on": "ubuntu-latest", "needs": "gate", "if": "${{ always() }}", "steps": [{"run": "echo mid"}]},
                "owner": {"runs-on": "ubuntu-latest", "needs": ["middle"], "steps": [{"run": "python " + path}]},
            },
        }
        self.assertNotIn(path, unrun.plan([path], yaml.safe_dump(live_chain_wf), [])[0])

    def test_committed_run_from_folder_rows_load_and_validate(self):
        self.assertTrue(os.path.isfile(unrun.RUN_FROM_FOLDER))
        rows = unrun.load_run_from_folder()
        self.assertEqual(
            [r["path"] for r in rows],
            ["semantic-layer/ux/suite/test_aliases.py", "semantic-layer/ux/suite/test_drill.py"],
        )
        for r in rows:
            self.assertIn("/", r["path"])
            self.assertTrue(os.path.isfile(os.path.join(unrun.REPO, r["path"])), r["path"])
            self.assertTrue(r["why"].strip(), r["path"])
            self.assertTrue(r["until"].strip(), r["path"])
        with tempfile.TemporaryDirectory() as d:
            for bad_csv in (
                "path,why,until\ntest_root.py,root file cannot run from folder,none\n",
                "path,why,until\n/sub/test_x.py,leading slash,fix\n",
                "path,why,until\nsub\\test_x.py,backslash,fix\n",
                "path,why,until\nsub/../test_x.py,parent traversal,fix\n",
                "path,why,until\nsub/test_x.py,,fix\n",
                "path,why,until\nsub/test_x.py,reason,\n",
                "path,why,until\nsub/test_x.py,r1,u1\nsub/test_x.py,r2,u2\n",
            ):
                p = os.path.join(d, "run-from-folder.csv")
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(bad_csv)
                with self.assertRaises(ValueError, msg=bad_csv):
                    unrun.load_run_from_folder(p)

    def test_folder_cwd_rows_and_no_blind_retry(self):
        # PR 82 codex-derpy retry review: working directory is chosen BEFORE execution from explicit
        # rows/run-from-folder.csv; no blind failure-triggered retry can drop failing parameters, skip an empty
        # parameter set, mask a first-run marker failure, or swap an equal-size parameter set.
        def run_case(test_rel, source, extra_files, folder_rows=None, extra_args=()):
            with tempfile.TemporaryDirectory() as d:
                os.makedirs(os.path.join(d, ".github", "workflows"), exist_ok=True)
                os.makedirs(os.path.join(d, "tools", "unrun-tests", "rows"), exist_ok=True)
                shutil.copy2(os.path.join(unrun.HERE, "unrun.py"), os.path.join(d, "tools", "unrun-tests", "unrun.py"))
                with open(os.path.join(d, "tools", "unrun-tests", "rows", "skip.csv"), "w", encoding="utf-8", newline="\n") as f:
                    f.write("path,kind,why\n")
                with open(os.path.join(d, "tools", "unrun-tests", "rows", "script-only.csv"), "w", encoding="utf-8", newline="\n") as f:
                    f.write("path,why,until\n")
                if folder_rows is not None:
                    with open(os.path.join(d, "tools", "unrun-tests", "rows", "run-from-folder.csv"), "w", encoding="utf-8", newline="\n") as f:
                        f.write("path,why,until\n")
                        for row in folder_rows:
                            f.write("%s,%s,%s\n" % row)
                tpath = os.path.join(d, test_rel)
                os.makedirs(os.path.dirname(tpath) or d, exist_ok=True)
                with open(tpath, "w", encoding="utf-8", newline="\n") as f:
                    f.write(source)
                for rel, content in extra_files.items():
                    ep = os.path.join(d, rel)
                    os.makedirs(os.path.dirname(ep) or d, exist_ok=True)
                    with open(ep, "w", encoding="utf-8", newline="\n") as f:
                        f.write(content)
                subprocess.run(["git", "init", "-q"], cwd=d, check=True)
                subprocess.run(["git", "-c", "core.autocrlf=false", "add", "-f", "."], cwd=d, check=True)
                return subprocess.run(
                    [sys.executable, os.path.join("tools", "unrun-tests", "unrun.py"), *extra_args],
                    cwd=d, capture_output=True, text=True, timeout=60,
                )

        # 1. same_directory: root-level marker test fails on first run and must NOT retry in same dir.
        same_dir_src = (
            "from pathlib import Path\n"
            "def test_first():\n"
            "    flag = Path('warm')\n"
            "    ready = flag.exists()\n"
            "    flag.touch()\n"
            "    assert ready\n"
        )
        p_same = run_case("test_first.py", same_dir_src, {})
        self.assertEqual(p_same.returncode, 1, p_same.stdout + p_same.stderr)
        self.assertNotIn("(from its folder)", p_same.stdout)

        # 2. empty_parameters: root fails on rows/b.txt; sub/ has no rows/ -> must NOT retry and skip.
        param_src = (
            "from pathlib import Path\n"
            "import pytest\n"
            "@pytest.mark.parametrize('p', sorted(Path('rows').glob('*.txt')))\n"
            "def test_data(p):\n"
            "    assert p.read_text() == 'valid'\n"
        )
        p_empty = run_case("sub/test_data.py", param_src, {"rows/a.txt": "valid", "rows/b.txt": "bad"})
        self.assertEqual(p_empty.returncode, 1, p_empty.stdout + p_empty.stderr)
        self.assertIn("[collected=2 passed=1 failed=1]", p_empty.stdout)

        # 3. fewer_parameters: root fails on rows/b.txt; sub/rows/ has only a.txt -> must NOT retry.
        p_fewer = run_case(
            "sub/test_subset.py", param_src,
            {"rows/a.txt": "valid", "rows/b.txt": "bad", "sub/rows/a.txt": "valid"},
        )
        self.assertEqual(p_fewer.returncode, 1, p_fewer.stdout + p_fewer.stderr)
        self.assertIn("[collected=2 passed=1 failed=1]", p_fewer.stdout)

        # 4. equal_size_different_params & same_ids (codex-derpy fold5 retry finding): even identical filenames
        # and parameter IDs in sub/rows/ with different contents cannot mask a root failure.
        p_equal = run_case(
            "sub/test_equal.py", param_src,
            {"rows/a.txt": "valid", "rows/b.txt": "bad", "sub/rows/a.txt": "valid", "sub/rows/c.txt": "valid"},
        )
        self.assertEqual(p_equal.returncode, 1, p_equal.stdout + p_equal.stderr)
        self.assertIn("[collected=2 passed=1 failed=1]", p_equal.stdout)
        p_same_ids = run_case(
            "sub/test_same_ids.py", param_src,
            {"rows/a.txt": "valid", "rows/b.txt": "bad", "sub/rows/a.txt": "valid", "sub/rows/b.txt": "valid"},
        )
        self.assertEqual(p_same_ids.returncode, 1, p_same_ids.stdout + p_same_ids.stderr)
        self.assertIn("[collected=2 passed=1 failed=1]", p_same_ids.stdout)

        # 5. legacy_relative: fails when unrostered, passes ONCE from its folder when explicitly rostered.
        legacy_src = (
            "from pathlib import Path\n"
            "def test_local():\n"
            "    assert Path('rows/a.txt').read_text() == 'valid'\n"
        )
        p_unrostered = run_case("sub/test_local.py", legacy_src, {"sub/rows/a.txt": "valid"})
        self.assertEqual(p_unrostered.returncode, 1, p_unrostered.stdout + p_unrostered.stderr)
        p_rostered = run_case(
            "sub/test_local.py", legacy_src, {"sub/rows/a.txt": "valid"},
            folder_rows=[("sub/test_local.py", "opens rows/a.txt relative to cwd", "resolve from __file__")],
        )
        self.assertEqual(p_rostered.returncode, 0, p_rostered.stdout + p_rostered.stderr)
        self.assertIn("sub/test_local.py (from its folder)", p_rostered.stdout)
        self.assertIn("[collected=1 passed=1]", p_rostered.stdout)

        # 6. always_red: stays red with no retry.
        p_red = run_case("sub/test_red.py", "def test_red():\n    assert False\n", {})
        self.assertEqual(p_red.returncode, 1, p_red.stdout + p_red.stderr)

        # 7. Missing file in rows/run-from-folder.csv is flagged by --lint.
        p_lint = run_case(
            "sub/test_ok.py", "def test_ok():\n    assert True\n", {},
            folder_rows=[("sub/test_missing.py", "old legacy path", "remove row")],
            extra_args=("--lint",),
        )
        self.assertEqual(p_lint.returncode, 1, p_lint.stdout + p_lint.stderr)
        self.assertIn("stale_run_from_folder_row", p_lint.stdout)

    def test_runner_cases_rows_commands_and_attempt(self):
        # Row-driven test-discovery, count-hook, and receipt-integrity cases (incl. all C96 codex-derpy and claude-derpy probes).
        with open(os.path.join(unrun.HERE, "rows", "runner-cases.csv"), encoding="utf-8", newline="") as f:
            cases = list(csv.DictReader(f))
        self.assertGreaterEqual(len(cases), 100)
        outcomes = {}
        for row in cases:
            self.assertTrue(row["why"].strip(), row["id"])
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, row["filename"])
                with open(p, "w", encoding="utf-8", newline="\n") as out:
                    out.write(row["source"])
                kinds = "+".join("pytest" if "pytest" in c else "script" for c in unrun.run_commands(row["filename"], d))
                self.assertEqual(kinds, row["expect_kinds"], row["id"])
                res = unrun.attempt(row["filename"], d, 60, repo=d)
                got = "pass" if res.returncode == 0 else "fail"
                combined = res.stdout + res.stderr
                self.assertEqual(got, row["expect_cli"], f"{row['id']}: rc={res.returncode}\n{combined}")
                if row["expect_node"]:
                    parts = row["expect_node"].split("|")
                    self.assertTrue(any(p in combined for p in parts), f"{row['id']}: missing {parts} in:\n{combined}")
                if row["expect_text"]:
                    parts = row["expect_text"].split("|")
                    self.assertTrue(any(p in combined for p in parts), f"{row['id']}: missing {parts} in:\n{combined}")
                outcomes[row["id"]] = (kinds, got)
        # Comment-invariance gate: removing `# unittest.main()` must not change command selection or CLI outcome.
        self.assertEqual(outcomes["codex_comment_orig"], outcomes["codex_comment_ctrl"])

    def test_cli_catches_c96_false_passes_end_to_end(self):
        # End-to-end CLI reproduction staging only unrun.py, rows/skip.csv, and rows/script-only.csv in an isolated git repo.
        with open(os.path.join(unrun.HERE, "rows", "runner-cases.csv"), encoding="utf-8", newline="") as f:
            by_id = {r["id"]: r for r in csv.DictReader(f)}

        def run_cli_fixture(selected_ids):
            with tempfile.TemporaryDirectory() as d:
                os.makedirs(os.path.join(d, ".github", "workflows"), exist_ok=True)
                os.makedirs(os.path.join(d, "tools", "unrun-tests", "rows"), exist_ok=True)
                shutil.copy2(os.path.join(unrun.HERE, "unrun.py"), os.path.join(d, "tools", "unrun-tests", "unrun.py"))
                shutil.copy2(os.path.join(unrun.HERE, "rows", "skip.csv"), os.path.join(d, "tools", "unrun-tests", "rows", "skip.csv"))
                shutil.copy2(os.path.join(unrun.HERE, "rows", "script-only.csv"), os.path.join(d, "tools", "unrun-tests", "rows", "script-only.csv"))
                subprocess.run(["git", "init", "-q"], cwd=d, check=True)
                for cid in selected_ids:
                    row = by_id[cid]
                    with open(os.path.join(d, row["filename"]), "w", encoding="utf-8", newline="\n") as out:
                        out.write(row["source"])
                subprocess.run(["git", "-c", "core.autocrlf=false", "add", "-f", "."], cwd=d, check=True)
                return subprocess.run(
                    [sys.executable, os.path.join("tools", "unrun-tests", "unrun.py")],
                    cwd=d,
                    capture_output=True,
                    text=True,
                    timeout=60,
                )

        def assert_cli_catches_all(selected_ids):
            proc = run_cli_fixture(selected_ids)
            combined = proc.stdout + proc.stderr
            self.assertEqual(proc.returncode, 1, combined)
            n = len(selected_ids)
            self.assertIn(f"{n} run, {n} failed, 0 skipped", proc.stdout, combined)
            for cid in selected_ids:
                row = by_id[cid]
                self.assertIn("FAIL", proc.stdout)
                self.assertIn(row["filename"], proc.stdout, combined)
                node_parts = row["expect_node"].split("|")
                text_parts = row["expect_text"].split("|")
                self.assertTrue(any(p in combined for p in node_parts), f"{cid}: missing {node_parts} in:\n{combined}")
                self.assertTrue(any(p in combined for p in text_parts), f"{cid}: missing {text_parts} in:\n{combined}")

        # Original C96 3 false passes + comment-removed control.
        assert_cli_catches_all(["codex_comment_orig", "codex_plain", "codex_wrapped"])
        assert_cli_catches_all(["codex_comment_orig"])
        assert_cli_catches_all(["codex_comment_ctrl"])

        # Codex PR 82 4 false passes + control + Python-3.12-proof late second class.
        assert_cli_catches_all([
            "codex_pr82_reference", "codex_pr82_dead", "codex_pr82_camel",
            "codex_pr82_late", "late_after_passing_class", "codex_pr82_control",
        ])

        # Claude PR 82 7 false passes + control.
        assert_cli_catches_all([
            "claude_swallow_systemexit", "claude_suppress_systemexit", "claude_conditional_exit",
            "claude_finally_exit0", "codex_pr82_dead", "claude_ref_not_called",
            "claude_swallowed_call", "claude_control_calls",
        ])

        # Additional plain-call hardening: bare name and helper exits before tests/unittest.main().
        assert_cli_catches_all([
            "bare_name_in_guard", "helper_bail_before_test", "helper_bail_before_ut_main",
        ])

        # Codex PR 82 round-2 recheck false passes (both reviews).
        assert_cli_catches_all([
            "codex2_assert_message", "codex2_generator_suite", "codex2_assigned_exit",
            "codex2_shadow_rebind", "codex2_helper_raise_se", "codex2_ut_main_before_fn",
        ])

        # Claude PR 82 round-2 recheck false passes.
        assert_cli_catches_all([
            "claude2_patch_method", "claude2_argv_select", "claude2_exit_in_boolop", "claude2_late_redef",
        ])

        # Adversarial plain-call & top-level soundness cases.
        assert_cli_catches_all([
            "adv_print_sys_exit", "adv_print_argv_append", "adv_test_arg_sys_exit",
            "adv_test_default_arg_skip", "adv_test_ok_exits", "adv_late_assign_rebind",
            "adv_cond_not_main_redef", "adv_top_helper_main_exit", "adv_ut_main_kw_exit",
            "adv_ut_main_patched_top", "adv_nested_test_class", "adv_callable_alias_test",
            "adv_parametrize_decorator", "adv_top_argv_select",
        ])

        # PR 82 round-3 recheck false passes (claude-derpy 11 + codex-derpy 3) + alias/import/unpack hardening.
        assert_cli_catches_all([
            "claude3_print_helper_arg", "claude3_print_walrus", "claude3_print_rebound",
            "claude3_top_helper_exit", "claude3_top_alias_exit", "claude3_top_module_alias_exit",
            "claude3_top_argv_slice", "claude3_parametrize_arg", "claude3_assigned_test",
            "codex3_test_print", "codex3_test_arg", "codex3_test_first",
        ])
        assert_cli_catches_all([
            "hard_import_test_fn", "hard_from_sys_argv", "hard_top_walrus_rebind",
            "hard_top_tuple_unpack_rebind", "hard_top_var_alias_exit", "hard_top_getattr_exit",
            "hard_test_ok_alias_exit", "hard_test_ok_alias_se", "hard_star_import",
        ])

        # PR 82 round-4: all 15 open probes from claude-derpy + codex-derpy + receipt/exit-5 integrity cases.
        assert_cli_catches_all([
            "claude4_def_rebinds_main", "claude4_global_rebind_in_test", "claude4_patch_class_in_test",
            "claude4_getattr_exit", "codex4_class_if", "codex4_fixture", "codex4_setup_module",
            "codex4_exit5_after_collect",
        ])
        assert_cli_catches_all([
            "claude5_default_arg_exit", "claude5_decorator_exit", "claude5_class_body_exit",
            "claude5_partial_exit", "claude5_importlib_exit", "claude5_subclass_exit",
            "claude5_import_in_test",
        ])
        assert_cli_catches_all([
            "claude5_atexit_os_exit", "claude5_thread_os_exit", "adv_exit0_truncated_run",
            "adv_exit5_before_collect", "adv_stdout_receipt_spoof",
        ])

        # PR 82 round-5: __main__ receipt_path/plugin hardening + module-level skip fail-closed cases.
        assert_cli_catches_all([
            "claude6_forge_main_receipt", "claude6_zero_plugin_failed",
            "claude6_module_skip", "claude6_importorskip", "adv_mixed_pytest_mod_skip",
        ])

        # PR 82 round-6: teardown/finalizer pytest.exit(returncode=0) + interrupted receipt guard.
        assert_cli_catches_all([
            "codex5_teardown_exit0", "codex5_finalizer_exit0",
            "adv_teardown_pass_exit0", "adv_setup_error_teardown_exit0",
        ])

        # PR 82 round-7 (cloud/658): unrostered collected=0 fails closed even with __main__, and __main__-only checks fail.
        assert_cli_catches_all([
            "cloud658_unrostered_main_zero_collected",
            "cloud658_unrostered_broken_class_with_main",
            "cloud658_main_only_test_fails_script",
        ])

    def test_committed_skip_rows_anchor_findings_and_tries_to_evidence(self):
        rows = unrun.load_skips()
        pats = {r["path"] for r in rows}
        self.assertNotIn("/findings/", pats)
        self.assertNotIn("/tries/", pats)
        active_ci = [
            "modules/derpish/findings/chains/test_chains.py",
            "modules/derpish/findings/choose/test_choose.py",
            "modules/derpish/findings/kernel/test_dkernel.py",
            "modules/derpish/findings/kernel/test_fact_guarantees.py",
            "modules/derpish/findings/lineage/test_lineage.py",
            "modules/derpish/findings/metal/test_c53_fixes.py",
            "modules/derpish/findings/metal/test_keep_count.py",
            "modules/derpish/findings/metal/test_m38.py",
            "modules/derpish/findings/metal/test_metal.py",
            "modules/pruned/tries/test_reconcile.py",
            "modules/pruned/tries/test_rowdiff.py",
        ]
        for p in active_ci:
            self.assertIsNone(unrun.skip_for(p, rows), p)
        evidence = [
            "modules/derpish/findings/browser/test_browser.py",
            "modules/derpish/findings/browser/scale/test_scale.py",
            "modules/derpish/findings/browser/scale/h2h/test_h2h.py",
            "modules/process-log/findings/work-then-check/tests/test_task1.py",
            "modules/process-log/findings/work-then-check/tests/test_task2.py",
            "modules/process-log/findings/work-then-check/tests/test_task3.py",
            "modules/process-log/findings/work-then-check/tests/test_task4.py",
        ]
        for p in evidence:
            hit = unrun.skip_for(p, rows)
            self.assertIsNotNone(hit, p)
            self.assertEqual(hit["kind"], "evidence", p)


if __name__ == "__main__":
    unittest.main()
