# SPDX-License-Identifier: Apache-2.0
"""Every check in check.py with a known-bad input it must catch (spec 15.1), and the real tree passing on its baseline.

    python tools/dup-scan/test_check.py
"""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import check  # noqa: E402

FN = "def total(rows):\n    out = 0\n    for r in rows:\n        if r.get('n'):\n            out += int(r['n'])\n        else:\n            out -= 1\n    return out\n"
JS = ("function paint(el, rows) {\n  el.innerHTML = '';\n  for (const r of rows) {\n    const d = document.createElement('div');\n"
      "    d.textContent = r.name + ' ' + r.value;\n    el.appendChild(d);\n  }\n}\n")
RUNNER = 'import subprocess, shutil, sys\nshutil.copy(f, f + ".bak")\nsubprocess.run([sys.executable, "-m", "unittest"])\n'


class Tree(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, "tools", "dup-scan"))
        for name in ("patterns.csv", "skip.csv"):
            shutil.copy(os.path.join(HERE, name), os.path.join(self.root, "tools", "dup-scan", name))
        self.put("tools/dup-scan/generated.csv", "output,built_from,builder\nmod/page.html,mod/page_src.html,mod/build.py\n")

    def tearDown(self):
        shutil.rmtree(self.root)

    def put(self, path, text):
        p = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)

    def found(self):
        return check.scan(self.root)[0]

    def run_main(self, *extra):
        return check.main(["--root", self.root] + list(extra))


class Functions(Tree):
    def test_same_python_function_in_two_files(self):
        self.put("a/one.py", FN)
        self.put("b/two.py", "# another task wrote this\n" + FN.replace("        if r.get", "        # skip blanks\n        if r.get"))
        f = self.found()
        self.assertIn(("F", "a/one.py::total"), f)
        self.assertIn(("F", "b/two.py::total"), f)

    def test_docstring_does_not_hide_a_copy(self):
        self.put("a/one.py", FN)
        self.put("b/two.py", FN.replace("def total(rows):\n", 'def total(rows):\n    """Adds them up."""\n'))
        self.assertIn(("F", "b/two.py::total"), self.found())

    def test_different_bodies_are_not_copies(self):
        self.put("a/one.py", FN)
        self.put("b/two.py", FN.replace("out -= 1", "out -= 2"))
        self.assertNotIn(("F", "a/one.py::total"), self.found())

    def test_short_functions_are_ignored(self):
        self.put("a/one.py", "def f(x):\n    return x + 1\n")
        self.put("b/two.py", "def f(x):\n    return x + 1\n")
        self.assertEqual({k for k in self.found() if k[0] == "F"}, set())

    def test_short_js_functions_are_ignored(self):
        short = "function f(a) {\n  return [a.name, a.value, a.extra, a.more, a.other, a.thing, a.last, a.first, a.again].join(' - ');\n}\n"
        self.put("a/x.js", short)
        self.put("b/y.js", short)
        self.assertEqual({k for k in self.found() if k[0] == "F"}, set())

    def test_generated_pages_do_not_count_for_patterns(self):
        self.put("mod/page.html", "<script>const esc = s => s;</script>")      # listed in generated.csv
        self.put("mod/page_src.html", "<script>const esc = s => s;</script>")
        f = self.found()
        self.assertNotIn(("P", "esc-helper::mod/page.html"), f)
        self.assertIn(("P", "esc-helper::mod/page_src.html"), f)

    def test_same_function_in_one_file_is_not_a_cross_file_copy(self):
        self.put("a/one.py", FN + "\n\nclass K:\n" + "".join("    " + line + "\n" for line in FN.splitlines()))
        self.assertNotIn(("F", "a/one.py::total"), self.found())

    def test_js_function_inside_a_page_and_a_script(self):
        self.put("a/page.html", "<html><script>\n" + JS + "</script></html>")
        self.put("b/view.js", JS.replace("  ", "    "))
        f = self.found()
        self.assertIn(("F", "a/page.html::paint"), f)
        self.assertIn(("F", "b/view.js::paint"), f)

    def test_json_data_blocks_are_not_code(self):
        self.put("a/page.html", '<script type="application/json">' + JS + "</script>")
        self.put("b/view.js", JS)
        self.assertNotIn(("F", "b/view.js::paint"), self.found())


class Identical(Tree):
    def test_identical_files_at_two_paths(self):
        body = FN * 4
        self.put("a/x.py", body)
        self.put("b/y.py", body)
        self.assertEqual(self.found().get(("I", "a/x.py")), 2)

    def test_tiny_identical_files_are_ignored(self):
        self.put("a/__init__.py", "# x\n")
        self.put("b/__init__.py", "# x\n")
        self.assertNotIn(("I", "a/__init__.py"), self.found())

    def test_built_output_is_not_a_copy(self):
        self.put("mod/page_src.html", "<script>\n" + JS + "</script>")
        self.put("mod/page.html", "<script>\n" + JS + "</script>")     # listed in generated.csv
        self.put("mod/out/app.html", "<script>\n" + JS + "</script>")  # an out/ folder
        self.assertEqual({k for k in self.found() if k[0] in "IF"}, set())

    def test_skipped_folders_are_left_out(self):
        self.put("kernel/a.py", FN)
        self.put("apps/rowapp/blind2/b.py", FN)
        self.put("c/d.py", FN)
        self.assertEqual({k for k in self.found() if k[0] == "F"}, set())


class Patterns(Tree):
    def test_hand_copied_python_runner(self):
        self.put("modules/m/mutate.py", RUNNER)
        f = self.found()
        self.assertIn(("P", "mutation-runner-py::modules/m/mutate.py"), f)
        self.assertIn(("P", "mutation-runner-inplace::modules/m/mutate.py"), f)

    def test_runner_using_the_shared_one_passes(self):
        self.put("modules/m/mutate.py", "import subprocess\n# runs tools/mutate/run.py\nsubprocess.run(['python', 'tools/mutate/run.py'])\n")
        self.assertNotIn(("P", "mutation-runner-py::modules/m/mutate.py"), self.found())

    def test_in_place_runner_with_finally_is_safe(self):
        self.put("modules/m/mutate.py", RUNNER.replace('shutil.copy(f, f + ".bak")\n',
                                                       'try:\n    shutil.copy(f, f + ".bak")\nfinally:\n    pass\n'))
        self.assertNotIn(("P", "mutation-runner-inplace::modules/m/mutate.py"), self.found())

    def test_finally_inside_a_mutant_string_does_not_count(self):
        self.put("modules/m/mutate.py", RUNNER + "M = [('x.py', '        finally:\\n            y', 'pass')]\n")
        self.assertIn(("P", "mutation-runner-inplace::modules/m/mutate.py"), self.found())

    def test_js_runner_without_the_strict_verdict(self):
        loose = "const {spawnSync} = require('child_process');\nconst r = spawnSync('node', ['t.js']);\nif (r.status === 0) survived++;\n"
        self.put("m/mutations.js", loose)
        self.put("n/mutations.js", "const {verdict} = require('../mut_verdict');\n" + loose)
        f = self.found()
        self.assertIn(("P", "mutation-runner-js-loose::m/mutations.js"), f)
        self.assertNotIn(("P", "mutation-runner-js-loose::n/mutations.js"), f)

    def test_page_fill_counts_each_fill(self):
        self.put("m/make_page.py", 'a = json.dumps(d).replace("</", "<\\\\/")\nb = json.dumps(e, default=str).replace(\'</\', "")\n')
        self.assertEqual(self.found().get(("P", "page-fill::m/make_page.py")), 2)

    def test_own_audio_engine_but_not_in_its_home(self):
        self.put("m/page.html", "<script>const ctx = new (window.AudioContext || window.webkitAudioContext)();</script>")
        self.put("semantic-layer/ux/feel/feel.js", "const ctx = new AudioContext();")
        f = self.found()
        self.assertIn(("P", "audio-engine::m/page.html"), f)
        self.assertNotIn(("P", "audio-engine::semantic-layer/ux/feel/feel.js"), f)

    def test_tests_do_not_count_for_ui_patterns(self):
        self.put("m/test_page.js", "const esc = s => s;")
        self.put("m/page.js", "const esc = s => s;")
        f = self.found()
        self.assertNotIn(("P", "esc-helper::m/test_page.js"), f)
        self.assertIn(("P", "esc-helper::m/page.js"), f)

    def test_esc_helper_allows_ui_core_and_ignores_aliases(self):
        self.put("semantic-layer/ux/pagekit/ui_core.js", "function esc(s) { return s; }")
        self.put("m/alias.js", "const esc = UI.esc;\nconst other = api.esc;")
        self.put("m/copy.js", "function esc(s) { return String(s); }")
        f = self.found()
        self.assertNotIn(("P", "esc-helper::semantic-layer/ux/pagekit/ui_core.js"), f)
        self.assertNotIn(("P", "esc-helper::m/alias.js"), f)
        self.assertIn(("P", "esc-helper::m/copy.js"), f)

    def test_pasted_colour_tokens(self):
        self.put("m/page.html", "<style>:root{--accent:#4b3fd1}</style>")
        self.put("m/theme.html", "<style>:root{--accent:var(--f-accent)}</style>")
        f = self.found()
        self.assertIn(("P", "accent-token::m/page.html"), f)
        self.assertNotIn(("P", "accent-token::m/theme.html"), f)

    def test_committed_node_modules(self):
        self.put("m/recipe/node_modules/left-pad/index.js", "module.exports = 1;")
        self.put("m/recipe/node_modules/left-pad/package.json", "{}")
        f = self.found()
        self.assertEqual(f.get(("P", "vendored-deps::m/recipe/node_modules")), 1)
        self.assertNotIn(("F", "m/recipe/node_modules/left-pad/index.js"), f)


class Ratchet(Tree):
    def test_known_copies_pass_and_a_new_one_fails(self):
        self.put("a/one.py", FN)
        self.put("b/two.py", FN)
        self.assertEqual(self.run_main("--write-baseline"), 0)
        self.assertEqual(self.run_main(), 0)
        self.put("c/three.py", FN)
        self.assertEqual(self.run_main(), 1)

    def test_more_of_a_known_pattern_fails(self):
        self.put("m/make_page.py", 'a = json.dumps(d).replace("</", "")\n')
        self.run_main("--write-baseline")
        self.put("m/make_page.py", 'a = json.dumps(d).replace("</", "")\nb = json.dumps(e).replace("</", "")\n')
        self.assertEqual(self.run_main(), 1)

    def test_a_fixed_copy_is_reported_not_failed(self):
        self.put("a/one.py", FN)
        self.put("b/two.py", FN)
        self.run_main("--write-baseline")
        os.remove(os.path.join(self.root, "b", "two.py"))
        new, gone = check.compare(self.found(), check.load_baseline(self.root))
        self.assertEqual(new, [])
        self.assertIn(("F", "a/one.py::total"), [g[0] for g in gone])
        self.assertEqual(self.run_main(), 0)

    def test_rewriting_the_baseline_keeps_reasons(self):
        self.put("a/one.py", FN)
        self.put("b/two.py", FN)
        self.run_main("--write-baseline")
        p = os.path.join(self.root, "tools", "dup-scan", "baseline.csv")
        rows = check.read_csv(p)
        rows[0]["reason"] = "kept on purpose: the two tasks diverge next week"
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=check.BASE_FIELDS, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        self.run_main("--write-baseline")
        again = check.read_csv(p)
        self.assertEqual(again[0]["reason"], "kept on purpose: the two tasks diverge next week")

    def test_every_baseline_row_has_a_reason(self):
        for r in check.read_csv(os.path.join(HERE, "baseline.csv")):
            self.assertTrue(r["reason"].strip(), r["key"])


@unittest.skipUnless(os.path.isdir(os.path.join(REPO, "kernel")), "not inside the repository (a mutation copy)")
class Fat(Tree):
    def test_literal_lines_are_data_written_as_code(self):
        import fat
        for line in ('  ["crm", "CRM", 12],', '  {id: "a", label: "Alpha", n: 3},', '    ("blend.py", "x", "y"),'):
            self.assertTrue(fat.literal_line(line), line)
        for line in ("const x = [1, 2];", '  return "a";', "  foo(1, 2)", "  {id: x, n: 3},", "  ]"):
            self.assertFalse(fat.literal_line(line), line)

    def test_one_row_per_part_with_code_rows_and_data_in_code(self):
        import fat
        import io
        from contextlib import redirect_stdout
        self.put("modules/m/m.py", "ROSTER = [\n" + "".join('    ("p%d", "Person %d", %d),\n' % (i, i, i) for i in range(30)) + "]\n")
        self.put("modules/m/rows/people.csv", "id,name\n" + "".join("p%d,Person %d\n" % (i, i) for i in range(60)))
        self.put("modules/m/test_m.py", "import unittest\n" * 5)
        buf = io.StringIO()
        with redirect_stdout(buf):
            fat.main(["--root", self.root])
        row = next(r for r in csv.DictReader(io.StringIO(buf.getvalue())) if r["part"] == "modules/m")
        self.assertEqual((row["code_lines"], row["row_lines"], row["test_lines"], row["data_in_code_lines"]), ("32", "60", "5", "30"))
        self.assertEqual(row["rows_per_100_code"], "188")


@unittest.skipUnless(os.path.isdir(os.path.join(REPO, "kernel")), "not inside the repository (a mutation copy)")
class RealTree(unittest.TestCase):
    def test_the_repository_passes_on_its_baseline(self):
        r = subprocess.run([sys.executable, os.path.join(HERE, "check.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:])

    def test_every_pattern_row_is_complete(self):
        for p in check.read_csv(os.path.join(HERE, "patterns.csv")):
            for k in ("id", "applies_to", "match", "shared_home", "why"):
                self.assertTrue(p[k].strip(), (p["id"], k))
            self.assertIn(p["tests"], ("yes", "no"), p["id"])

    def test_every_generated_page_and_its_template_exist(self):
        for g in check.read_csv(os.path.join(HERE, "generated.csv")):
            for k in ("output", "built_from", "builder"):
                self.assertTrue(os.path.exists(os.path.join(REPO, g[k])), g[k])


if __name__ == "__main__":
    unittest.main()
