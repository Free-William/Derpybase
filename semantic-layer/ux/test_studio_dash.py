# SPDX-License-Identifier: Apache-2.0
"""Dashboard slicers and click-to-cross-filter (dash/): the browser checks and the mutation run, on the built studio.html. Run: python test_studio_dash.py"""
import os
import shutil
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DASH = os.path.join(HERE, "dash")
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "node is not installed")
class Dash(unittest.TestCase):
    page = os.path.join(HERE, "studio.html")

    def run_js(self, name):
        r = subprocess.run([NODE, os.path.join(DASH, name), self.page], capture_output=True, text=True, timeout=1800)
        if "SKIP" in r.stdout:
            self.skipTest(r.stdout.strip())
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-2000:])

    def test_page_embeds_dash_not_a_copy(self):
        app = open(os.path.join(HERE, "app.html")).read()
        self.assertIn("<script>/*DASHJS*/</script>", app)
        page = open(self.page).read()
        self.assertIn(open(os.path.join(DASH, "dash.js")).read().replace("</script", "<\\/script"), page, "studio.html is stale: run embed.py")
        self.assertIn(open(os.path.join(DASH, "dash.css")).read(), page, "studio.html is stale: run embed.py")

    def test_browser_checks(self):
        self.run_js("test_dash.js")

    def test_every_mutation_caught(self):
        self.run_js("mutations.js")


if __name__ == "__main__":
    unittest.main()
