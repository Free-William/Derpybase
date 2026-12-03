# SPDX-License-Identifier: Apache-2.0
"""Snap pieces, parameters and hierarchy stacks (snap/): the browser checks and the mutation run, on the built studio.html. Run: python test_studio_snap.py"""
import os
import shutil
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, "snap")
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "node is not installed")
class Snap(unittest.TestCase):
    page = os.path.join(HERE, "studio.html")

    def run_js(self, name):
        r = subprocess.run([NODE, os.path.join(SNAP, name), self.page], capture_output=True, text=True, timeout=1200)
        if "SKIP" in r.stdout:
            self.skipTest(r.stdout.strip())
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-2000:])

    def test_page_embeds_snap_not_a_copy(self):
        app = open(os.path.join(HERE, "app.html")).read()
        self.assertIn("<script>/*SNAPJS*/</script>", app)
        page = open(self.page).read()
        for js in ("snap.js", "links.js", "pull.js"):
            self.assertIn(open(os.path.join(SNAP, js)).read().replace("</script", "<\\/script"), page, "studio.html is stale: run embed.py")

    def test_browser_checks(self):
        self.run_js("test_snap.js")

    def test_every_mutation_caught(self):
        self.run_js("mutations.js")

    def test_link_checks(self):
        self.run_js("test_links.js")

    def test_every_link_mutation_caught(self):
        self.run_js("mutations_links.js")

    def test_pull_checks(self):
        self.run_js("test_pull.js")

    def test_every_pull_mutation_caught(self):
        self.run_js("mutations_pull.js")


if __name__ == "__main__":
    unittest.main(verbosity=1)
