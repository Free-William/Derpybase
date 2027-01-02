# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""rows/guards.csv really refuses a light that breaks the feel library's guards: each guard is shown one bad row of
rows/effects.csv and must name it, and the real rows must pass.  python3 test_guards.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402


class Guards(unittest.TestCase):
    def setUp(self):
        self.R = build.rows()
        self.good = dict(next(r for r in self.R["effects"] if r["look"] == "arcade" and r["mark"] == "bar"))

    def broken(self, **change):
        row = dict(self.good, **{k: str(v) for k, v in change.items()})
        return build.check_guards({"guards": self.R["guards"], "effects": [row]})

    def test_real_rows_pass(self):
        self.assertEqual(build.check_guards(self.R), [])

    def test_each_guard_fires(self):
        cases = {"G01": dict(pulse_hz=3.5), "G02": dict(pulse_hz=0.2), "G06": dict(rebound_damp=8),
                 "G01trail": dict(trail_speed=3.5), "G02trail": dict(trail_speed=0.18),
                 "G09a": dict(bloom=0.9), "G09b": dict(hover_swell=1.4), "G09c": dict(press_dip=0.8)}
        for gid, change in cases.items():
            with self.subTest(gid):
                self.assertTrue(any(b.startswith(gid + " ") for b in self.broken(**change)), (gid, change))

    def test_edges_allowed(self):
        self.assertEqual(self.broken(pulse_hz=0, bloom=0.6, hover_swell=1.25, press_dip=0.85), [])

    def test_trail_band_is_inclusive(self):
        for rate in (0.15, 0.16, 0.18, 0.30):
            self.assertTrue(any(b.startswith("G02trail ") for b in self.broken(trail_speed=rate)))
        for rate in (0, 0.12, 0.31):
            self.assertEqual(self.broken(trail_speed=rate), [])

    def test_release_kick_counts(self):
        """A spring that settles a hover in time can still ring after a hard release kick."""
        slow = build.settle_ms(180, 17, 1.0, 40)
        self.assertGreater(slow, build.settle_ms(180, 17, 0.0, 0.0))
        self.assertTrue(any(b.startswith("G06 ") for b in self.broken(rebound_kick=40)))

    def test_settle_matches_physics(self):
        """Critically damped spring k=100, c=20 from 0 to 1: 1-(1+10t)e^-10t falls under 0.1 at t = 0.389 s."""
        self.assertAlmostEqual(build.settle_ms(100, 20, 0.0, 0.0), 389, delta=3)

    def test_share_rows_check(self):
        """Share rows reject invalid gpu_light, power_preference, and unknown set_aside caps."""
        build.check_rows(self.R)
        for field, bad_val, needle in (
            ("gpu_light", "maybe", "gpu_light"),
            ("power_preference", "turbo", "power_preference"),
            ("set_aside", "no_such_cap", "unknown capability"),
        ):
            with self.subTest(field=field):
                bad_share = [dict(r) for r in self.R["share"]]
                bad_share[0][field] = bad_val
                with self.assertRaises(SystemExit) as ctx:
                    build.check_rows(dict(self.R, share=bad_share))
                self.assertIn(needle, str(ctx.exception))


class ThemeContrast(unittest.TestCase):
    """W08 / T20: deterministic WCAG contrast ratios over theme and palette rows."""

    def test_theme_and_palette_contrast_rows_pass(self):
        repo = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
        det_dir = os.path.join(repo, "modules", "determinism")
        if det_dir not in sys.path:
            sys.path.insert(0, det_dir)
        import contrast_guards as CG  # noqa: E402

        rules = [r for r in CG.load_rules() if r["kind"] == "contrast"]
        self.assertGreaterEqual(len(rules), 5)
        for rule in rules:
            with self.subTest(rule["id"]):
                checks, fails = CG.check_rule(rule, repo=repo)
                self.assertGreater(checks, 0)
                self.assertEqual(fails, [], fails)


if __name__ == "__main__":
    unittest.main()
