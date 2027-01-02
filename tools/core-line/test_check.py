# SPDX-License-Identifier: Apache-2.0
"""Every rule in check.py with a known-bad input it must catch (spec 15.1), and the real tree passing on its baseline.

    python tools/core-line/test_check.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402

PARTS = """path,part,side,needs,note
kernel/,kernel,core,,
semantic-layer/ux/,viewer,core,,
installer/,installer,core,,
modules/tab/,tab,adapter,tableau,
modules/pk/,pk,pack,,
modules/other/,other,adapter,postgres,
tools/,tools,workshop,,
"""
MANIFEST = """key,value
id,{id}
version,0.1.0
kind,{kind}
title,t
for,f
needs,{needs}
depends,{depends}
core_contract,merge-5
licence,Apache-2.0
tests,x
status_design,proposed
status_source,none
status_run,none
"""


class Tree:
    def __init__(self):
        self.root = tempfile.mkdtemp()
        self.put("tools/core-line/parts.csv", PARTS)
        self.put("installer/packages.csv", "option,pip\neverything,duckdb\n")
        self.put("kernel/gate.py", "import json\n")
        self.put("semantic-layer/ux/page.html", '<script src="viz.js"></script>')
        self.put("semantic-layer/ux/viz.js", "")
        self.manifest("tab", "adapter", "tableau")
        self.manifest("pk", "pack", "")
        self.manifest("other", "adapter", "postgres")
        self.put("modules/tab/tab.py", "import gate\n")
        self.put("modules/other/other.py", "")

    def put(self, rel, text):
        p = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)

    def manifest(self, mid, kind, needs, depends="", extra=""):
        self.put("modules/%s/module.csv" % mid, MANIFEST.format(id=mid, kind=kind, needs=needs, depends=depends) + extra)

    def rules(self):
        return sorted({f[0] for f in check.run(self.root)[3]})

    def close(self):
        shutil.rmtree(self.root)


class Rules(unittest.TestCase):
    def setUp(self):
        self.t = Tree()

    def tearDown(self):
        self.t.close()

    def test_clean_tree_has_no_findings(self):
        self.assertEqual(self.t.rules(), [])

    def test_r0_unplaced_file(self):
        self.t.put("loose/thing.py", "")
        self.assertIn("R0", self.t.rules())

    def test_r1_core_imports_adapter(self):
        self.t.put("kernel/gate.py", "import os, sys\nsys.path.insert(0, os.path.join(HERE, '..', 'modules', 'tab'))\nimport tab\n")
        self.assertIn("R1", self.t.rules())

    def test_r1_core_page_loads_module_script(self):
        self.t.put("modules/tab/panel.js", "")
        self.t.put("semantic-layer/ux/page.html", '<script src="../../modules/tab/panel.js"></script>')
        self.assertIn("R1", self.t.rules())

    def test_r1_core_names_a_module_path(self):
        self.t.put("installer/home.py", 'from pathlib import Path\nREPO = Path(".")\nIO = REPO / "modules" / "tab"\n')
        self.assertIn("R1", self.t.rules())

    def test_r1_module_path_in_a_docstring_is_not_a_link(self):
        self.t.put("installer/home.py", '"""Reads stores written by modules/tab/ (see its README)."""\n# also modules/tab/\nx = 1\n')
        self.assertNotIn("R1", self.t.rules())

    def test_r1_sys_path_append(self):
        self.t.put("kernel/gate.py", "import os, sys\nsys.path.append(os.path.join(ROOT, 'modules', 'tab'))\nimport tab\n")
        self.assertIn("R1", self.t.rules())

    def test_r1_shipped_check_file_is_not_a_test(self):
        self.t.put("kernel/check_gate.py", "import sys\nsys.path.insert(0, os.path.join(HERE, '..', 'modules', 'tab'))\nimport tab\n")
        self.assertIn("R1", self.t.rules())

    def test_r1_core_script_fetches_from_a_module(self):
        self.t.put("semantic-layer/ux/viz.js", "// see ../../modules/tab/ for more\nfetch('../../modules/tab/data.json')\n")
        self.assertIn("R1", self.t.rules())
        self.t.put("semantic-layer/ux/viz.js", "// see ../../modules/tab/ for more\n")
        self.assertNotIn("R1", self.t.rules())

    def test_r1_page_loads_module_script_with_a_query(self):
        self.t.put("modules/tab/panel.js", "")
        self.t.put("semantic-layer/ux/page.html", '<script src="../../modules/tab/panel.js?v=3"></script>')
        self.assertIn("R1", self.t.rules())

    def test_r1_hash_inside_a_string_hides_nothing(self):
        self.t.put("installer/home.py", 'IO = "#1 " + "modules/tab/run.py"\n')
        self.assertIn("R1", self.t.rules())

    def test_r1_ignores_core_tests(self):
        self.t.put("kernel/test_gate.py", "import sys\nsys.path.insert(0, os.path.join(HERE, '..', 'modules', 'tab'))\nimport tab\n")
        self.assertNotIn("R1", self.t.rules())

    def test_r2_undeclared_module_dependency(self):
        self.t.put("modules/tab/tab.py", "import sys\nsys.path.insert(0, os.path.join(HERE, '..', 'other'))\nimport other\n")
        self.assertIn("R2", self.t.rules())
        self.t.manifest("tab", "adapter", "tableau", depends="other")
        self.assertNotIn("R2", self.t.rules())

    def test_r3_shipped_code_uses_workshop(self):
        self.t.put("tools/rec.py", "")
        self.t.put("modules/tab/tab.py", "import sys\nsys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))\nimport rec\n")
        self.assertIn("R3", self.t.rules())

    def test_r4_adapter_code_in_kernel(self):
        self.t.put("tools/core-line/parts.csv", PARTS.replace("kernel/,kernel", "kernel/bi.py,tab,adapter,tableau,\nkernel/,kernel"))
        self.t.put("kernel/bi.py", "")
        self.assertIn("R4", self.t.rules())

    def test_r4_core_code_in_modules(self):
        self.t.put("tools/core-line/parts.csv", PARTS.replace("modules/tab/,", "modules/tab/io.py,kernel,core,,\nmodules/tab/,"))
        self.t.put("modules/tab/io.py", "")
        self.assertIn("R4", self.t.rules())

    def test_r5_missing_key(self):
        self.t.put("modules/tab/module.csv", "key,value\nid,tab\nkind,adapter\nneeds,tableau\n")
        self.assertIn("R5", self.t.rules())

    def test_r5_wrong_id(self):
        self.t.put("modules/tab/module.csv", MANIFEST.format(id="tabby", kind="adapter", needs="tableau", depends=""))
        self.assertIn("R5", self.t.rules())

    def test_r5_bad_kind(self):
        self.t.manifest("tab", "plugin", "tableau")
        self.assertIn("R5", self.t.rules())

    def test_r5_adapter_without_needs(self):
        self.t.manifest("tab", "adapter", "")
        self.assertIn("R5", self.t.rules())

    def test_r5_pack_with_needs(self):
        self.t.manifest("pk", "pack", "tableau")
        self.assertIn("R5", self.t.rules())

    def test_r5_unknown_dependency(self):
        self.t.manifest("tab", "adapter", "tableau", depends="nowhere")
        self.assertIn("R5", self.t.rules())

    def test_r5_unknown_python_option(self):
        self.t.manifest("tab", "adapter", "tableau", extra="python,kitchen-sink\n")
        self.assertIn("R5", self.t.rules())

    def test_r5_missing_panel_file(self):
        self.t.manifest("tab", "adapter", "tableau", extra="panel,gone.html|Gone|x\n")
        self.assertIn("R5", self.t.rules())
        self.t.put("modules/tab/gone.html", "")
        self.assertNotIn("R5", self.t.rules())

    def test_r5_cycle(self):
        self.t.manifest("tab", "adapter", "tableau", depends="other")
        self.t.manifest("other", "adapter", "postgres", depends="tab")
        self.assertIn("R5", self.t.rules())

    def test_r6_pack_depends_on_adapter(self):
        self.t.manifest("pk", "pack", "", depends="tab")
        self.assertIn("R6", self.t.rules())

    def test_r6_pack_imports_adapter(self):
        self.t.put("modules/pk/pk.py", "import sys\nsys.path.insert(0, os.path.join(HERE, '..', 'tab'))\nimport tab\n")
        self.assertIn("R6", self.t.rules())


class RealTree(unittest.TestCase):
    def test_repository_passes_on_its_baseline(self):
        r = subprocess.run([sys.executable, os.path.join(HERE, "check.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_a_new_crossing_fails(self):
        root = os.path.normpath(os.path.join(HERE, "..", ".."))
        tmp = tempfile.mkdtemp()
        try:
            for d in ("tools/core-line", "installer", "kernel", "modules/bi-blend"):
                os.makedirs(os.path.join(tmp, d), exist_ok=True)
            for f in ("tools/core-line/parts.csv", "tools/core-line/baseline.csv", "installer/packages.csv"):
                shutil.copy(os.path.join(root, f), os.path.join(tmp, f))
            with open(os.path.join(tmp, "modules/bi-blend/blend.py"), "w") as f:
                f.write("")
            with open(os.path.join(tmp, "kernel/derpybase_mini.py"), "w") as f:
                f.write("import sys\nsys.path.insert(0, os.path.join(HERE, '..', 'modules', 'bi-blend'))\nimport blend\n")
            r = subprocess.run([sys.executable, os.path.join(HERE, "check.py"), "--root", tmp], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("NEW   R1", r.stdout)
        finally:
            shutil.rmtree(tmp)


class Map(unittest.TestCase):
    def test_map_draws_every_known_crossing(self):
        root = os.path.normpath(os.path.join(HERE, "..", ".."))
        out = os.path.join(tempfile.mkdtemp(), "map.html")   # never the tracked map.html (audit3 AG-P2-2)
        self.addCleanup(shutil.rmtree, os.path.dirname(out))
        before = os.path.getmtime(os.path.join(HERE, "map.html"))
        r = subprocess.run([sys.executable, os.path.join(HERE, "build_map.py"), out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(os.path.getmtime(os.path.join(HERE, "map.html")), before)
        with open(out, encoding="utf-8") as f:
            page = f.read()
        for b in check.load_baseline(root):
            self.assertIn(b["fix"].split(":")[-1].strip()[:30].replace("'", "&#x27;"), page)
        self.assertNotIn("{{", page)


if __name__ == "__main__":
    unittest.main()
