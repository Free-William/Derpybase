# SPDX-License-Identifier: Apache-2.0
"""The feel layer (feel/): sound, motion and themes for Studio. Runs the browser checks and the mutation run on the
built studio.html, and checks the theme rows and the skin without a browser. Run: python test_studio_feel.py"""
import csv
import os
import shutil
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FEEL = os.path.join(HERE, "feel")
NODE = shutil.which("node")
sys.path.insert(0, FEEL)
import skin as SK  # noqa: E402


def rows(name):
    with open(os.path.join(FEEL, name + ".csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def lum(h):
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = SK._rgb(h)
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


class Rows(unittest.TestCase):
    def test_the_music_toys_notes_are_rows_that_fit(self):
        pads = {r["pad"]: r for r in rows("toy_pads")}
        pats = {r["pattern"]: r for r in rows("toy_patterns")}
        self.assertGreaterEqual(len(pats), 4)
        seen = set()
        for n in rows("toy_notes"):
            self.assertIn(n["pad"], pads, n)
            self.assertEqual(pads[n["pad"]]["player"], n["player"], n)
            self.assertIn(n["pattern"], pats, n)
            self.assertTrue(0 <= int(n["step"]) < int(pats[n["pattern"]]["steps"]), n)
            self.assertTrue(0 < float(n["velocity"]) <= 1, n)
            key = (n["pattern"], n["player"], n["step"])  # a player is at one pad at a step: that is what makes it a flow
            self.assertNotIn(key, seen, n)
            seen.add(key)
        for p in pats:
            self.assertTrue(any(k[0] == p for k in seen), p)

    def test_themes_point_at_rows_that_exist(self):
        looks = {r["look"] for r in rows("looks")}
        packs = {r["pack"] for r in rows("sound_packs")}
        sets = {r["set"] for r in rows("motion_sets")}
        themes = rows("themes")
        self.assertGreaterEqual(len(themes), 12)
        self.assertGreaterEqual(sum(t["kind"] == "pro" for t in themes), 3)
        self.assertEqual(themes[0]["theme"], "studio", "the first row is the default")
        self.assertEqual(themes[0]["look"], "", "the default theme leaves the page as it is")
        for t in themes:
            self.assertTrue(t["look"] == "" or t["look"] in looks, t)
            self.assertIn(t["sound_pack"], packs, t)
            self.assertIn(t["motion_set"], sets, t)
        quiet = [t for t in themes if t["sound_pack"] == "silent" and t["motion_set"] == "still"]
        self.assertTrue(quiet, "one theme is silent and still")

    def test_every_motion_set_decides_every_trick(self):
        tricks = {r["trick"] for r in rows("tricks")}
        by = {}
        for r in rows("motion_sets"):
            self.assertIn(r["on"], ("0", "1"))
            by.setdefault(r["set"], set()).add(r["trick"])
        for s, got in by.items():
            self.assertEqual(got, tricks, s)

    def test_every_pack_has_a_default_row(self):
        by = {}
        for r in rows("sound_packs"):
            by.setdefault(r["pack"], set()).add(r["cue"])
        cues = {r["cue"] for r in rows("cues")}
        for p, got in by.items():
            self.assertIn("*", got, p)
            self.assertLessEqual(got - {"*", "level"}, cues, p)  # "level" trims a whole pack

    def test_each_look_has_every_variable_and_readable_pairs(self):
        by = {}
        for r in rows("looks"):
            by.setdefault(r["look"], {})[r["var"]] = r["value"]
        want = set(by["studio"])
        for look, v in by.items():
            self.assertEqual(set(v), want, look)
            for fg, bg in (("f-ink", "f-panel"), ("f-ink", "f-bg"), ("f-ink2", "f-panel"), ("f-ink2", "f-bg"), ("f-muted", "f-panel"), ("f-muted", "f-bg"), ("f-muted", "f-panel2"),
                           ("f-accent", "f-panel"), ("f-on-accent", "f-accent"), ("f-ink", "f-accent-soft"), ("f-hink", "f-hbg"), ("f-hmut", "f-hbg")):
                self.assertGreaterEqual(ratio(v[fg], v[bg]), 4.5, "%s: %s on %s is %.2f" % (look, fg, bg, ratio(v[fg], v[bg])))

    def test_no_audio_or_image_files(self):
        for f in os.listdir(FEEL):
            self.assertFalse(f.lower().endswith((".wav", ".mp3", ".ogg", ".m4a", ".flac", ".png", ".jpg")), f + ": sounds and looks are made in the page")


class Skin(unittest.TestCase):
    def test_grey_becomes_the_looks_variable_and_data_colours_stay(self):
        out = SK.skin(".a{background:#fff;color:#45454d;border:1px solid #e4e2dc}.b{background:#fdf6e3;color:#7a4b00}.c{fill:#0072B2}")
        self.assertIn(":where([data-feel-look]) .a{background:var(--f-panel);color:var(--f-ink2);border:1px solid #e4e2dc;border-color:var(--f-line)}", out)
        self.assertIn(":where([data-feel-look]) .b{background:#fdf6e3;color:#7a4b00}", out, "a tinted box is repeated as it was, in order")
        self.assertIn(".c{fill:#0072B2}", out, "a payer colour is never remapped")

    def test_same_order_and_no_added_specificity(self):
        out = SK.skin(".x{background:#fff}.y{background:#fdf6e3}")
        self.assertLess(out.index(".x{"), out.index(".y{"))
        self.assertNotIn("[data-feel-look] .x", out.replace(":where([data-feel-look]) .x", ""))

    def test_dark_looks_get_dark_tints_and_light_status_text(self):
        out = SK.skin(".b{background:#fdf6e3;color:#7a4b00}")
        self.assertIn(":where([data-feel-dark]) .b:not(:where([data-feel-light],[data-feel-light] *)){background-color:color-mix(in srgb,#fdf6e3 26%,var(--f-panel));color:", out)
        m = out.split("color:")[-1].rstrip("}")
        self.assertGreater(lum(m), 0.45, m)

    def test_layer_colours_are_meaning(self):
        out = SK.skin(".tile.l-fin{border-top:3px solid #4b3fd1}.btn{background:#4b3fd1;color:#fff}")
        self.assertIn(".l-fin{border-top:3px solid #4b3fd1}", out)
        self.assertIn("background:var(--f-accent)", out)
        self.assertIn("color:var(--f-on-accent)", out)

    def test_media_rules_stay_in_their_media(self):
        out = SK.skin("@media (max-width:700px){.p{background:#fff}}")
        self.assertTrue(out.startswith("@media (max-width:700px){:where([data-feel-look]) .p{background:var(--f-panel)}}"), out)

    def test_important_is_kept(self):
        self.assertIn("background:var(--f-panel) !important", SK.skin(".n{background:#fff !important}"))


@unittest.skipUnless(NODE, "node is not installed")
class Feel(unittest.TestCase):
    page = os.path.join(HERE, "studio.html")

    def run_js(self, name):
        r = subprocess.run([NODE, os.path.join(FEEL, name), self.page], capture_output=True, text=True, timeout=3600)
        if "SKIP" in r.stdout:
            self.skipTest(r.stdout.strip())
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-2000:])

    def test_page_embeds_feel_and_leaves_the_other_sheets_alone(self):
        app = open(os.path.join(HERE, "app.html"), encoding="utf-8").read()
        self.assertIn("<script>/*FEELJS*/</script>", app)
        self.assertIn("/*FEELCSS*/", app)
        page = open(self.page, encoding="utf-8").read()
        self.assertIn(open(os.path.join(FEEL, "feel.js"), encoding="utf-8").read().replace("</script", "<\\/script"), page, "studio.html is stale: run embed.py")
        self.assertIn(open(os.path.join(FEEL, "looks.css"), encoding="utf-8").read(), page, "studio.html is stale: run embed.py")
        for name in ("toy.js", "toy.css"):
            self.assertIn(open(os.path.join(FEEL, name), encoding="utf-8").read().replace("</script", "<\\/script"), page, "studio.html is stale: run embed.py")
        for other in (("dash", "dash.css"), ("flow", "flow.css"), ("snap", "snap.css"), ("viz", "viz.css")):
            self.assertIn(open(os.path.join(HERE, *other), encoding="utf-8").read(), page, "%s is not in the page byte for byte" % other[1])
        self.assertLess(page.index("window.FEEL_ROWS="), page.rindex("</script>"))
        self.assertGreater(page.index("window.FEEL_ROWS="), page.index("window.FLOWS"), "feel.js runs after the other modules")

    def test_browser_checks(self):
        self.run_js("test_feel.js")

    def test_every_mutation_caught(self):
        self.run_js("mutations.js")


if __name__ == "__main__":
    unittest.main()
