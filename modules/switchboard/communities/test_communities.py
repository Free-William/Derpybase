# SPDX-License-Identifier: Apache-2.0
"""Tests for the communities rows and their three new companions (swatch, almanac, pinboard).
Run from anywhere: python modules/switchboard/communities/test_communities.py
The page check needs node and Playwright; a page that won't run is a failure, never a skip."""
import copy
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in (HERE, os.path.join(HERE, ".."), os.path.join(ROOT, "modules", "swatch"),
          os.path.join(ROOT, "modules", "almanac"), os.path.join(ROOT, "modules", "pinboard")):
    sys.path.insert(0, p)
import communities as cm  # noqa: E402
import switchboard as sb  # noqa: E402
import swatch  # noqa: E402
import almanac  # noqa: E402
import pinboard  # noqa: E402

D = cm.load()


def rules(d):
    return {f[0] for f in cm.check(d)}


def edit(fn):
    d = copy.deepcopy(D)
    fn(d)
    return d


class Rows(unittest.TestCase):
    def test_rows_pass(self):
        self.assertEqual(cm.check(D), [])

    def test_c1_one_home(self):
        d = edit(lambda d: d["roster"].append(dict(d["roster"][0], community="kite")))
        self.assertIn("C1", rules(d))

    def test_c2_cap(self):
        old = cm.BOX_MODELS
        try:
            cm.BOX_MODELS = 200
            self.assertIn("C2", rules(D))
        finally:
            cm.BOX_MODELS = old

    def test_c3_makers(self):
        def one_maker(d):
            for r in d["roster"]:
                if r["community"] == "orchard":
                    r["maker"] = "Mistral"
        self.assertIn("C3", rules(edit(one_maker)))

    def test_c4_every_step_done(self):
        d = edit(lambda d: d["workflow"].append(dict(d["workflow"][0], step="9", stage="juggling")))
        self.assertIn("C4", rules(d))

    def test_c5_local_first(self):
        def premium_only(d):
            for r in d["roster"]:
                if r["community"] == "kite" and r["stage"] == "brief":
                    r["tier"] = "premium"
        self.assertIn("C5", rules(edit(premium_only)))

    def test_c6_known_bad(self):
        d = edit(lambda d: d["workflow"][0].update(known_bad=""))
        self.assertIn("C6", rules(d))

    def test_c7_self_keeps_its_bar(self):
        d = edit(lambda d: d.update(self=[s for s in d["self"] if not (s["community"] == "kite" and s["key"] == "the-bar")]))
        self.assertIn("C7", rules(d))

    def test_c8_play_licence_cant_ship(self):
        d = edit(lambda d: next(r for r in d["roster"] if r["id"] == "fennick").update(lane="ship"))
        self.assertIn("C8", rules(d))

    def test_c9_residents_are_local(self):
        d = edit(lambda d: next(r for r in d["roster"] if r["id"] == "zip").update(family="openai"))
        self.assertIn("C9", rules(d))

    def test_c10_changes_say_why(self):
        d = edit(lambda d: next(r for r in d["roster"] if r["id"] == "sketchley").update(why=""))
        self.assertIn("C10", rules(d))

    def test_c11_companion_module_has_manifest(self):
        d = edit(lambda d: d["companions"][0].update(module="modules/nowhere"))
        self.assertIn("C11", rules(d))

    def test_c12_custom_models_explain_themselves(self):
        for k in ("provenance", "bar", "explains_by"):
            d = edit(lambda d, k=k: d["custom-models"][0].update({k: ""}))
            self.assertIn("C12", rules(d), k)
        d = edit(lambda d: d["custom-models"][0].update(base="ghost"))
        self.assertIn("C12", rules(d))

    def test_art_has_a_local_painter_per_stage(self):
        for stage in ("thumbnails", "critique", "refine", "finish", "sound"):
            self.assertTrue(any(r["tier"] != "premium" for r in cm.doers(D, "kite", stage)), stage)


class Fold(unittest.TestCase):
    def test_batch_folds_with_nothing_held_and_self_travels(self):
        d = tempfile.mkdtemp(prefix="cm-test-")
        try:
            bus = sb.FolderBus(d)
            sb.publish(bus, "will", sb.genesis_rows("2026-12-04"), written_at="2026-12-04T03:00:00Z")
            sb.publish(bus, "will", cm.batch_rows(D), written_at="2026-12-05T01:00:00Z")
            f = sb.fold(bus.entries())
            self.assertEqual([r["state"] for r in f.ledger], ["admitted", "admitted"])
            self.assertEqual(f.data["holds"], [])
            e = sb.current(f)
            self.assertEqual(e["member:peeper"]["home"], "community:lantern")
            self.assertEqual(e["holding:kite/pinny"]["link"], "modules/pinboard/module.csv")
            name, data = sb.export_self(f, "kite")
            self.assertIn(b"Skye's rubric", data)
            self.assertIn(b"holding:kite/swatch", data)
        finally:
            shutil.rmtree(d)

    def test_batch_by_a_member_is_held(self):
        d = tempfile.mkdtemp(prefix="cm-test-")
        try:
            bus = sb.FolderBus(d)
            sb.publish(bus, "will", sb.genesis_rows("2026-12-04"), written_at="2026-12-04T03:00:00Z")
            sb.publish(bus, "codex", [r for r in cm.batch_rows(D) if r[0].startswith("member:")][:5],
                       written_at="2026-12-05T01:00:00Z")
            f = sb.fold(bus.entries())
            self.assertTrue(f.data["holds"])
        finally:
            shutil.rmtree(d)


class Space(unittest.TestCase):
    def test_space_grows_to_100mb(self):
        self.assertEqual(cm.self_space(0), 10 * 2 ** 20)
        self.assertEqual(cm.self_space(400), 100 * 2 ** 20)

    def test_new_companions_travel_whole(self):
        s = {x["id"]: x for x in cm.space(D)}
        for cid in ("pinny", "swatch", "almanac"):
            self.assertEqual(s[cid]["travels"], "travels whole", cid)

    def test_too_big_travels_as_recipe(self):
        old = cm.SELF_START
        try:
            cm.SELF_START = 10
            s = {x["id"]: x for x in cm.space(D)}
            self.assertIn("recipe", s["pinny"]["travels"])
        finally:
            cm.SELF_START = old

    def test_new_manifests_are_complete(self):
        need = ("id", "version", "kind", "title", "for", "needs", "depends", "core_contract", "licence",
                "command", "tests", "status_design", "status_source", "status_run")
        for mid in ("swatch", "almanac", "pinboard", "green", "switchboard"):
            m = cm.manifest("modules/" + mid)
            for k in need:
                self.assertIn(k, m, "%s lacks %s" % (mid, k))
            self.assertEqual(m["id"], mid)
            self.assertEqual(m["kind"], "pack")
            self.assertEqual(m["needs"], "")


class Palette(unittest.TestCase):
    def test_homes_palette_passes_for_every_eye_on_both_themes(self):
        light = [p["light"] for p in D["palette"]]
        dark = [p["dark"] for p in D["palette"]]
        self.assertEqual(swatch.check(light, "#ffffff"), [])
        self.assertEqual(swatch.check(dark, "#211c17"), [])

    def test_old_palette_fails(self):
        self.assertTrue(swatch.check([p["was"] for p in D["palette"]], "#ffffff"))

    def test_batch_carries_changed_colours_only(self):
        got = {r[0]: r[2] for r in cm.batch_rows(D) if r[1] == "colour"}
        self.assertEqual(got, {"community:hearth": "#9a3412", "community:kite": "#0284c7", "community:green": "#a16207"})


class Swatch(unittest.TestCase):
    def test_contrast_known_values(self):
        self.assertAlmostEqual(swatch.contrast(swatch.parse("#000"), swatch.parse("#fff")), 21.0, places=2)
        self.assertAlmostEqual(swatch.contrast(swatch.parse("#777"), swatch.parse("#fff")), 4.48, places=2)

    def test_low_contrast_flagged(self):
        self.assertTrue(any(f[0] == "contrast" for f in swatch.check(["#eeeeee"], "#ffffff")))

    def test_red_green_pair_flagged_for_deutan_only_not_typical(self):
        found = swatch.check(["#d97706", "#ca8a04"], "#000000", min_text=1)
        visions = {f[2] for f in found if f[0] == "tell-apart"}
        self.assertIn("deutan", visions)
        self.assertNotIn("typical", visions)

    def test_good_pair_passes(self):
        self.assertEqual(swatch.check(["#1d4ed8", "#b45309"], "#ffffff", min_text=3), [])

    def test_bad_colour_refused(self):
        with self.assertRaises(ValueError):
            swatch.parse("#12345g")


class Almanac(unittest.TestCase):
    def row(self, **kw):
        r = {"id": "f1", "made": "2026-12-05", "due": "2026-12-20", "claim": "x", "p": "0.8", "by": "agatha", "outcome": ""}
        r.update(kw)
        return r

    def test_brier(self):
        out = almanac.score([self.row(id="a", outcome="yes"), self.row(id="b", p="0.3", outcome="no")])
        self.assertAlmostEqual(out["brier"], (0.04 + 0.09) / 2)
        self.assertIsNone(out["beats_baseline"])

    def test_beats_baseline_after_twenty(self):
        rows = [self.row(id=str(i), p="0.9", outcome="yes") for i in range(20)]
        self.assertTrue(almanac.score(rows)["beats_baseline"])

    def test_refuses_undated_and_bad_odds(self):
        for bad in (dict(due=""), dict(due="2026-12-01"), dict(p="1.4"), dict(p="lots"), dict(outcome="maybe")):
            self.assertIsNotNone(almanac.problems(self.row(**bad)), bad)

    def test_poor_forecaster_doesnt_beat_baseline(self):
        rows = [self.row(id=str(i), p="0.9", outcome="no") for i in range(20)]
        self.assertFalse(almanac.score(rows)["beats_baseline"])

    def test_by_filter(self):
        out = almanac.score([self.row(id="a", outcome="yes"), self.row(id="b", by="oswin", outcome="no")], by="oswin")
        self.assertEqual(out["resolved"], 1)


class Pinboard(unittest.TestCase):
    R = {r["id"]: r for r in D["roster"]}
    GOOD = {"piece": "p", "brief": "b", "character": "kite", "makers": "sketchley|lindy|delphine",
            "critics": "marjoram|seraphina", "scores": "4|3", "source": "a.svg", "destination": "public"}

    def test_good_piece_signs(self):
        self.assertEqual(pinboard.problems(self.GOOD, self.R), [])

    def test_refusals(self):
        cases = {"brief": dict(brief=""), "character": dict(character=""), "roster": dict(makers="banksy"),
                 "play": dict(makers="fennick"), "two critics": dict(critics="marjoram", scores="4"),
                 "one maker": dict(critics="tilly|zip", scores="4|4"), "median": dict(scores="2|2"),
                 "source": dict(source=""), "score count": dict(scores="4")}
        for name, kw in cases.items():
            self.assertTrue(pinboard.problems(dict(self.GOOD, **kw), self.R), name)

    def test_play_piece_may_use_play_maker(self):
        self.assertEqual(pinboard.problems(dict(self.GOOD, makers="fennick", destination="play"), self.R), [])

    def test_crests_wait_for_critics(self):
        import csv
        with open(os.path.join(HERE, "rows", "portfolio.csv"), newline="", encoding="utf-8") as fh:
            for p in csv.DictReader(fh):
                self.assertIn("needs two critics, has 0", pinboard.problems(p, self.R))


class Page(unittest.TestCase):
    def test_board_renders_every_community_without_errors(self):
        out = os.path.join(tempfile.mkdtemp(prefix="cm-page-"), "board.html")
        cm.write_page(D, out)
        js = r"""
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + process.argv[1]);
  const seen = [];
  for (let i = 1; i <= 6; i++) { await p.keyboard.press(String(i)); seen.push(await p.locator('#hero h2 a').textContent());
    seen.push(await p.locator('.card').count()); }
  await p.keyboard.press('2'); await p.keyboard.press('ArrowRight'); const hit = await p.locator('.card.hit').count();
  await p.emulateMedia({ reducedMotion: 'reduce' });
  console.log(JSON.stringify({ errs, seen, hit })); await b.close();
})();"""
        env = dict(os.environ)
        try:
            env["NODE_PATH"] = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        except OSError:
            pass
        r = subprocess.run(["node", "-e", js, out], capture_output=True, text=True, env=env, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        import json
        got = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(got["errs"], [])
        self.assertEqual(got["seen"][0::2], ["Ember", "Skye", "Wick", "Bramble", "Rivet", "Chorus"])
        self.assertTrue(all(n > 0 for n in got["seen"][1::2]))
        self.assertGreater(got["hit"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=1)
