"""Audit3 (2026-12-26) regressions for the little door, AG-P1-09 and AG-P0-9b:
an empty or missing key never signs or accepts a pass; undo never follows a link out of the folder; a request whose
JSON isn't the right shape is refused, not a crash; page.html escapes every value it draws.
python -m unittest modules/door/test_audit3_door.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import door as D  # noqa: E402


def can_link():
    p = Path(tempfile.mkdtemp())
    try:
        (p / "l").symlink_to(p)
        return True
    except OSError:
        return False
    finally:
        shutil.rmtree(p, ignore_errors=True)


REFUSED = ("BAD-SIG", "BAD-PLAN")


class Door(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="door-a3-"))
        self.root = self.base / "desk"
        self.root.mkdir()
        (self.root / "a.txt").write_text("a", encoding="utf-8")
        self.d = D.Door(self.base / "state")
        self.d.install("personal")
        self.d.target("desk", self.root)
        self.plan = [{"n": 1, "verb": "mkdir", "src": "", "dst": "Notes"},
                     {"n": 2, "verb": "move", "src": "a.txt", "dst": "Notes/a.txt"}]

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def test_empty_or_missing_key_never_signs_or_accepts(self):
        for content in ("", "   \n"):
            (self.base / "state" / "door.key").write_text(content, encoding="utf-8")
            with self.assertRaises(SystemExit):
                self.d.grant("will", "odalys", "desk", self.plan)
            forged = {"id": "pass-x", "person": "will", "agent": "odalys", "device": self.d.device(), "target": "desk",
                      "verbs": ["mkdir", "move"], "plan": D.plan_hash(self.plan), "steps": 2,
                      "issued": "2026-12-26T00:00:00Z", "expires": "2099-01-01T00:00:00Z", "sig": ""}
            # master's door (C43 F01) refuses before signing anything; the code it names is one of these
            self.assertIn(self.d.check(forged, "odalys", self.plan), REFUSED)
            res = self.d.apply(forged, "odalys", self.plan)
            self.assertIn(res["blocked"], REFUSED)
            self.assertTrue((self.root / "a.txt").exists())
        (self.base / "state" / "door.key").unlink()
        self.assertIn(self.d.check(forged, "odalys", self.plan), REFUSED)
        self.assertTrue(set(REFUSED) <= set(D.keyed("holds", "code")))

    @unittest.skipUnless(can_link(), "this machine can't make links")
    def test_undo_never_follows_a_link_out_of_the_folder(self):
        g = self.d.grant("will", "odalys", "desk", self.plan)
        self.assertEqual(self.d.apply(g, "odalys", self.plan)["completed"], [1, 2])
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "a.txt").write_text("secret", encoding="utf-8")
        # after the job, someone swaps the folder for a link to somewhere else
        shutil.rmtree(self.root / "Notes")
        (self.root / "Notes").symlink_to(outside, target_is_directory=True)
        rep = self.d.report(g["id"])
        self.assertEqual(rep["undo_safe"], [])
        res = self.d.undo(g["id"])
        self.assertEqual(res["undone"], [])
        self.assertTrue((outside / "a.txt").exists())          # nothing was pulled in from outside the folder
        self.assertFalse((self.root / "a.txt").exists())
        self.assertTrue(any(e.get("code") == "OUTSIDE-TARGET" for e in self.d.events()))

    def test_badly_shaped_requests_are_refused_not_a_crash(self):
        inbox = self.base / "inbox" / "odalys"
        inbox.mkdir(parents=True)
        bodies = [[1, 2], "text", 7, None, {"pass": [], "plan": []}, {"pass": "x", "plan": []},
                  {"pass": {}, "plan": "x"}, {"pass": {"id": "p"}, "plan": [1]}, {"pass": {"id": ["p"]}, "plan": []}]
        for i, b in enumerate(bodies):
            (inbox / ("req-%02d.json" % i)).write_text(json.dumps(b), encoding="utf-8")
        (inbox / "req-99.json").write_text("{not json", encoding="utf-8")
        out = self.d.slot(self.base / "inbox")
        self.assertEqual(len(out), len(bodies) + 1)
        for agent, name, res in out:
            self.assertTrue(res.get("blocked"), (name, res))
        self.assertEqual(sorted(p.suffix for p in inbox.iterdir()), [".bad"] * (len(bodies) + 1))
        self.assertTrue((self.root / "a.txt").exists())


ESC_JS = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[2], 'utf8');
// master embeds viz.js's one shared escaper in the built page (C43, dup-scan esc-helper)
const m = /const esc = s => [^\n]*;/.exec(src);
if (!m) { console.log('NO-ESC'); process.exit(0); }
const esc = new Function(m[0] + ' return esc;')();
console.log(JSON.stringify([esc('<img src=x onerror=alert(1)>'), esc('"\' &'), esc(null), esc(3)]));
"""


class Page(unittest.TestCase):
    """page.html runs on Derpy Home's origin with the API token in it, so every value from the event rows, passes,
    folders and pilots is escaped before it reaches innerHTML (AG-P0-9b)."""

    def setUp(self):
        self.src = (HERE / "page.html").read_text(encoding="utf-8")

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_esc_escapes_markup(self):
        f = tempfile.NamedTemporaryFile("w", suffix=".js", delete=False)
        f.write(ESC_JS)
        f.close()
        try:
            page = tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8")
            page.write(D.build_page(None, None, live=True))
            page.close()
            out = subprocess.run(["node", f.name, page.name], capture_output=True, text=True).stdout.strip()
            os.unlink(page.name)
        finally:
            os.unlink(f.name)
        self.assertNotEqual(out, "NO-ESC")
        a, b, c, d = json.loads(out)
        self.assertNotIn("<", a)
        self.assertEqual(b, "&quot;&#39; &amp;")
        self.assertEqual((c, d), ("", "3"))

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_live_page_draws_hostile_values_as_text(self):
        """The real live page in a real browser (Playwright), fed a stand-in /api/door full of <img onerror>."""
        html = D.build_page(None, None, live=True).replace("__DERPY_TOKEN__", "t0k3n")
        f = tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8")
        f.write(html)
        f.close()
        try:
            r = subprocess.run(["node", str(HERE / "test_audit3_page.js"), f.name], capture_output=True, text=True,
                               timeout=120, cwd=str(HERE.parent.parent / "semantic-layer" / "ux"))
        finally:
            os.unlink(f.name)
        out = (r.stdout + r.stderr).strip()
        if out.startswith("SKIP"):
            self.skipTest(out)
        self.assertEqual(r.returncode, 0, out)

if __name__ == "__main__":
    unittest.main()
