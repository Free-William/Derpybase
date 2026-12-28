#!/usr/bin/env python3
"""Tests for tools/unrun-tests/unrun.py."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unrun  # noqa: E402

SKIPS = [{"path": "apps/rowapp/blind2/", "kind": "frozen", "why": "sealed"},
         {"path": "/findings/", "kind": "evidence", "why": "recorded"}]


class UnrunTests(unittest.TestCase):
    def test_named_by_full_path_or_by_folder_and_file(self):
        text = "run: python modules/fleet/test_fleet.py\nrun: cd kernel && python ux/test_ux.py"
        self.assertTrue(unrun.named_in_workflows("modules/fleet/test_fleet.py", text))
        self.assertTrue(unrun.named_in_workflows("kernel/ux/test_ux.py", text))
        self.assertFalse(unrun.named_in_workflows("modules/forks/revival/test_revival.py", text))

    def test_named_by_bare_file_under_working_directory(self):
        text = "      - working-directory: kernel\n        run: python test_semantic_layer.py\n"
        self.assertTrue(unrun.named_in_workflows("kernel/test_semantic_layer.py", text))
        self.assertFalse(unrun.named_in_workflows("modules/x/test_semantic_layer.py", text))

    def test_skip_prefix_and_anywhere_patterns(self):
        self.assertEqual(unrun.skip_for("apps/rowapp/blind2/x/test_a.py", SKIPS)["kind"], "frozen")
        self.assertEqual(unrun.skip_for("modules/derpish/findings/b/test_b.py", SKIPS)["kind"], "evidence")
        self.assertIsNone(unrun.skip_for("apps/rowapp/test_rowapp.py", SKIPS))
        self.assertIsNone(unrun.skip_for("modules/findingsx/test_c.py", SKIPS))

    def test_plan_runs_only_the_unnamed_and_unskipped(self):
        tests = ["a/test_named.py", "apps/rowapp/blind2/test_sealed.py", "b/test_orphan.py"]
        run, skipped = unrun.plan(tests, "python a/test_named.py", SKIPS)
        self.assertEqual(run, ["b/test_orphan.py"])
        self.assertEqual([p for p, _ in skipped], ["apps/rowapp/blind2/test_sealed.py"])

    def test_script_or_pytest(self):
        with tempfile.TemporaryDirectory() as d:
            for name, body in (("test_s.py", "if __name__ == '__main__':\n    pass\n"), ("test_p.py", "def test_x():\n    pass\n"),
                               ("test_t.py", "import sys\nok = True\nsys.exit(0 if ok else 1)\n")):
                with open(os.path.join(d, name), "w") as f:
                    f.write(body)
            self.assertNotIn("pytest", unrun.command("test_s.py", d))
            self.assertIn("pytest", unrun.command("test_p.py", d))
            self.assertNotIn("pytest", unrun.command("test_t.py", d))

    def test_skip_rows_need_a_why(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "skip.csv")
            with open(p, "w") as f:
                f.write("path,kind,why\nx/,frozen,\n")
            with self.assertRaises(ValueError):
                unrun.load_skips(p)

    def test_extra_rows_need_a_why_and_a_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "extra.csv")
            for body in ("path,why\nx.py,\n", "path,why\nnot/there.py,because\n"):
                with open(p, "w") as f:
                    f.write(body)
                with self.assertRaises(ValueError):
                    unrun.load_extras(p, d)

    def test_committed_extras_join_the_plan(self):
        extras = unrun.load_extras()
        self.assertTrue(extras)
        run, _ = unrun.plan(unrun.tracked_tests() + extras, unrun.workflow_text(), unrun.load_skips())
        for e in extras:
            self.assertIn(e, run)          # not test_*.py, not named by a workflow, so it runs here

    def test_every_workflow_parses(self):
        """audit3 AG-P0-12a: a workflow that isn't valid YAML never runs at all (sandbox.yml did, until PR 416)."""
        try:
            import yaml
        except ImportError:
            self.skipTest("needs pyyaml (the unrun-tests workflow installs it)")
        for fn in sorted(os.listdir(unrun.WORKFLOWS)):
            if fn.endswith((".yml", ".yaml")):
                with open(os.path.join(unrun.WORKFLOWS, fn), encoding="utf-8") as f:
                    doc = yaml.safe_load(f)
                self.assertIn("jobs", doc, fn)
                self.assertTrue(doc.get(True) or doc.get("on"), fn)   # PyYAML reads the bare key on as True

    def test_a_pipe_never_hides_a_failure(self):
        """audit3 AG-P2-3: GitHub's default run shell is bash -e without pipefail, so 'cmd | tee' passes when cmd
        fails. A step that pipes must say shell: bash (which adds pipefail) or set pipefail itself."""
        try:
            import yaml
        except ImportError:
            self.skipTest("needs pyyaml (the unrun-tests workflow installs it)")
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


if __name__ == "__main__":
    unittest.main()
