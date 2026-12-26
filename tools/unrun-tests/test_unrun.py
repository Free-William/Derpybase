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
        text = "      - run: python test_root.py && cd sub && python test_sub.py\n"
        self.assertTrue(unrun.named_in_workflows("test_root.py", text))
        self.assertTrue(unrun.named_in_workflows("sub/test_sub.py", text))
        self.assertFalse(unrun.named_in_workflows("sub/test_root.py", text))
        self.assertFalse(unrun.named_in_workflows("test_sub.py", text))

    def test_unittest_module_names_count(self):
        text = "      - working-directory: kernel\n        run: python -m unittest test_first_seen && python test_r.py\n"
        self.assertTrue(unrun.named_in_workflows("kernel/test_first_seen.py", text))
        self.assertFalse(unrun.named_in_workflows("kernel/test_first.py", text))
        for filt in ("python -m pytest test_a.py -k test_other", "python -m pytest test_a.py::test_other",
                     "python -m unittest test_a -k test_other"):
            text = "      - run: %s\n" % filt
            self.assertTrue(unrun.named_in_workflows("test_a.py", text), filt)
            self.assertFalse(unrun.named_in_workflows("test_other.py", text), filt)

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
            "test_c.py": "def test_x(tmp):\n    pass\n\nif __name__ == '__main__':\n    test_x('/tmp')\n",
            "test_u.py": "import unittest\nclass T(unittest.TestCase):\n    pass\n\nif __name__ == '__main__':\n    unittest.main()\n",
            "test_v.py": "import unittest\ndef test_x():\n    pass\nclass T(unittest.TestCase):\n    pass\n\nif __name__ == '__main__':\n    unittest.main()\n",
            "test_d.py": '"""Run as __main__ for details."""\ndef test_x():\n    pass\n',
        }
        with tempfile.TemporaryDirectory() as d:
            for name, body in bodies.items():
                with open(os.path.join(d, name), "w") as f:
                    f.write(body)
            kinds = {n: ["pytest" if "pytest" in c else "script" for c in unrun.commands(n, d)] for n in bodies}
        self.assertEqual(kinds, {"test_s.py": ["script"], "test_p.py": ["pytest"], "test_t.py": ["script"],
                                 "test_m.py": ["script", "pytest"], "test_n.py": ["script", "pytest"], "test_c.py": ["script"], "test_u.py": ["script"], "test_v.py": ["script", "pytest"],
            "test_d.py": ["pytest"]})

    def test_skip_rows_need_a_why(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "skip.csv")
            with open(p, "w") as f:
                f.write("path,kind,why\nx/,frozen,\n")
            with self.assertRaises(ValueError):
                unrun.load_skips(p)

    def test_committed_skip_rows_load(self):
        rows = unrun.load_skips()
        self.assertTrue(all(r["kind"] for r in rows))


if __name__ == "__main__":
    unittest.main()
