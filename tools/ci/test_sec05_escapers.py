"""SEC-05: every page's own esc() helper escapes all five HTML-special characters, so text from rows can't close
an attribute, whichever quote the page used. Frozen build snapshots (blind rounds, baselines, workout entries) are
records of what an agent built then and are left as they were."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FROZEN = ("apps/rowapp/blind", "apps/rowapp/baseline", "modules/workouts/entries")
VENDORED = ("modules/bi-plugin/recipes/powerbi/webpack.statistics.prod.html",)   # minified third-party build stats
CLASS = re.compile(r"/\[&<>[^\]]*\]/g")
ONE_LINE = re.compile(r"""(?:const|let|var)\s+esc\s*=\s*\w+\s*=>\s*String\(.*?\)\.replace\(/\[[^\]]*\]/g,.*?\[\w+\]\)?\)?;""")


def helpers():
    files = subprocess.run(["git", "grep", "-lE", r"(const|let|var)\s+esc\s*=", "--", "*.js", "*.html"],
                           cwd=ROOT, capture_output=True, text=True, errors="replace").stdout.split()
    for f in files:
        if f.startswith(FROZEN):
            continue
        for m in ONE_LINE.finditer((ROOT / f).read_text("utf-8", "replace")):
            yield f, m.group(0)


@unittest.skipUnless(shutil.which("node"), "needs node")
class Escapers(unittest.TestCase):
    def test_every_one_line_esc_escapes_both_quotes(self):
        found = list(helpers())
        self.assertGreater(len(found), 30)
        js = ("const out = [];\nfor (const [f, code] of %s) {\n  try { const esc = new Function(code + ' return esc;')();"
              "\n    out.push([f, esc(`<a title=\"x\" alt='y'>&`)]); } catch (e) { out.push([f, 'ERR ' + e.message]); }\n}"
              "\nconsole.log(JSON.stringify(out));" % json.dumps(found))
        res = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
        bad = sorted({f for f, o in res if o.replace("&apos;", "&#39;") != "&lt;a title=&quot;x&quot; alt=&#39;y&#39;&gt;&amp;"})
        self.assertEqual(bad, [])

    def test_no_escape_class_anywhere_leaves_out_a_quote(self):
        """Catches what the one-line pattern can't see (PR 201 review SEC05-F1..F5): helpers declared after a comma,
        named escH, E or X, written as function expressions, or embedded copies in built pages."""
        files = subprocess.run(["git", "grep", "-lE", r"/\[&<>[^]]*\]/g", "--", "*.js", "*.html"], cwd=ROOT,
                               capture_output=True, text=True, errors="replace").stdout.split()
        bad = []
        for f in files:
            if f.startswith(FROZEN) or f in VENDORED:
                continue
            text = (ROOT / f).read_text("utf-8", "replace")
            for m in CLASS.finditer(text):
                if '"' not in m.group(0) or "'" not in m.group(0):
                    bad.append("%s:%d" % (f, text.count("\n", 0, m.start()) + 1))
        self.assertEqual(bad, [])

    def test_wiki_context_links_are_http_only(self):
        for page in ("semantic-layer/ux/app.html", "semantic-layer/ux/studio.html"):
            s = (ROOT / page).read_text("utf-8")
            self.assertNotIn('href="${esc(c.link)}"', s, page)
            self.assertIn("/^https?:\\/\\//i.test(String(c.link", s, page)


if __name__ == "__main__":
    unittest.main()
