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
                 "python3 test_a.py --fast", "python -m unittest test_a test_b",
                 "python -W ignore test_a.py", "NODE_PATH=/tmp/x python -u test_a.py",
                 "../venv/bin/python -m unittest test_a.py -v", 'python "test_a.py"')
        for cmd in plain:
            self.assertTrue(unrun.named_in_workflows("test_a.py", "      - run: %s\n" % cmd), cmd)
        # Anything that may run only part of a file, or that this reading can't be sure of, names nothing, so the
        # runner keeps those files: running one twice is safe, leaving one out is not.
        unclear = ("python -m pytest test_a.py -k test_other", "python -m pytest test_a.py::test_other",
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
        wf = ("on: push\ndefaults:\n  run:\n    working-directory: kernel\njobs:\n  a:\n    runs-on: x\n    steps:\n"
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
            "test_t.py": ["script", "pytest"],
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
                self.assertEqual([cmds[0], cmds[1][:3], cmds[1][-1]], [[sys.executable, path], [sys.executable, "-m", "pytest"], path])

    def test_committed_skip_rows_load(self):
        rows = unrun.load_skips()
        self.assertTrue(all(r["kind"] for r in rows))

    def test_committed_script_only_rows_load_and_validate(self):
        rows = unrun.load_script_only()
        self.assertEqual(len(rows), 7)
        for r in rows:
            full = os.path.join(unrun.REPO, r["path"])
            self.assertTrue(os.path.isfile(full), r["path"])
            self.assertTrue(r["why"].strip(), r["path"])
            self.assertTrue(r["until"].strip(), r["path"])
            with open(full, encoding="utf-8") as f:
                findings = unrun.lint_test_file(f.read())
            self.assertTrue(
                any(rule == "import_time_exit" for rule, _, _ in findings),
                f"stale rows/script-only.csv entry (no import_time_exit; delete row): {r['path']}",
            )
        with tempfile.TemporaryDirectory() as d:
            for bad_csv in (
                "path,why,until\na/test_x.py,reason,\n",
                "path,why,until\na/test_x.py,,move to main\n",
                "path,why,until\na\\test_x.py,reason,move to main\n",
                "path,why,until\na/test_x.py,r1,u1\na/test_x.py,r2,u2\n",
            ):
                p = os.path.join(d, "script-only.csv")
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(bad_csv)
                with self.assertRaises(ValueError):
                    unrun.load_script_only(p)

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
            doc = {"on": "push", "jobs": {"checks": job}}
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
        script_wf = {"on": "push", "env": {"PYTEST_ADDOPTS": "-k ok"},
                     "jobs": {"checks": {"runs-on": "ubuntu-latest", "steps": [{"run": "python3 " + target}]}}}
        run_s, _ = unrun.plan([target], yaml.safe_dump(script_wf), [])
        self.assertNotIn(target, run_s)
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
        # PR 82 codex-beast deselection review: local pytest.ini addopts filters emit pytest_deselected;
        # require deselected == 0 on both exit 0 and exit-5 script fallback, keeping original receipt['rc'].
        cases = [
            # (name, addopts, has_script, red, expect_receipt_rc, expect_deselected, expect_fail)
            ("baseline", "", False, True, 1, 0, True),
            ("partial", "-k ok", False, True, 0, 1, True),
            ("mixed", "-k ok", True, True, 0, 1, True),
            ("empty", "-k absent", True, True, 5, 2, True),
            ("pure_empty", "-k absent", False, True, 5, 2, True),
            ("green", "", False, False, 0, 0, False),
            ("no_items", "", True, None, 5, 0, False),
        ]
        for name, opt, script, red, want_rec_rc, want_desel, want_fail in cases:
            with tempfile.TemporaryDirectory() as d:
                body = 'if __name__ == "__main__":\n    pass\n' if script else ""
                if red is not None:
                    body += f"def test_ok():\n    pass\ndef test_red():\n    assert {not red}\n"
                with open(os.path.join(d, "test_pair.py"), "w", encoding="utf-8", newline="\n") as f:
                    f.write(body)
                with open(os.path.join(d, "pytest.ini"), "w", encoding="utf-8", newline="\n") as f:
                    f.write(f"[pytest]\naddopts = {opt}\n")
                res = unrun.attempt("test_pair.py", d, 60, repo=d, script_only=[])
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
            # Without a row in script-only.csv, pytest also runs and fails with internal error 3 on SystemExit(0).
            self.assertEqual(len(unrun.run_commands("test_imp_exit.py", d)), 2)
            res_unrostered = unrun.attempt("test_imp_exit.py", d, 60, repo=d)
            self.assertEqual(res_unrostered.returncode, 3, res_unrostered.stdout + res_unrostered.stderr)
            # With an explicit row, only the script runs and passes with script_only receipt.
            rows = [{"path": "test_imp_exit.py", "why": "exits on import", "until": "guard with __main__"}]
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
        self.assertEqual(os.path.basename(unrun.RUN_FROM_FOLDER), os.path.basename(by_rule["explicit_run_from_folder_rows"]["value"]))
        self.assertEqual(by_rule["test_prefix_discovery"]["value"], unrun.TEST_PREFIX)
        self.assertEqual(by_rule["class_prefix_discovery"]["value"], unrun.CLASS_PREFIX)
        self.assertEqual(by_rule["async_test_discovery"]["value"], unrun.PYTEST_ASYNC_WARNING_FILTER)
        self.assertEqual(by_rule["pytest_exit5_requires_zero_collected"]["value"], str(unrun.PYTEST_EXIT5_REQUIRES_ZERO_COLLECTED))
        self.assertEqual(by_rule["pytest_receipt_integrity"]["value"], str(unrun.PYTEST_RECEIPT_REQUIRED))
        self.assertEqual(by_rule["pytest_zero_deselected"]["value"], str(unrun.PYTEST_ZERO_DESELECTED_REQUIRED))
        self.assertEqual(by_rule["pytest_module_skip_fails_closed"]["value"], str(unrun.PYTEST_MODULE_SKIP_FAILS_CLOSED))
        self.assertEqual(by_rule["pytest_addopts_stripped"]["value"], str(unrun.PYTEST_ADDOPTS_STRIPPED))
        self.assertEqual(by_rule["ast_lint_advisory"]["value"], "|".join(unrun.LINT_RULES))
        used_rules = {c["rule"] for c in cases}
        self.assertTrue(used_rules.issubset(set(by_rule)), used_rules - set(by_rule))
        # Every rule except the dedicated multi-file/env/ini/cwd rules tested above appears in runner-cases.csv.
        direct_rules = {
            "explicit_script_only_rows",
            "explicit_run_from_folder_rows",
            "ast_lint_advisory",
            "pytest_zero_deselected",
            "pytest_addopts_stripped",
        }
        self.assertEqual(used_rules | direct_rules, set(by_rule))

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

        # 4. equal_size_different_params: even equal parameter counts in sub/rows/ cannot mask root failure.
        p_equal = run_case(
            "sub/test_equal.py", param_src,
            {"rows/a.txt": "valid", "rows/b.txt": "bad", "sub/rows/x.txt": "valid", "sub/rows/y.txt": "valid"},
        )
        self.assertEqual(p_equal.returncode, 1, p_equal.stdout + p_equal.stderr)
        self.assertIn("[collected=2 passed=1 failed=1]", p_equal.stdout)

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


if __name__ == "__main__":
    unittest.main()
