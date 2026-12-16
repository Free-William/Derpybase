# SPDX-License-Identifier: Apache-2.0
"""Hojak marks: the rows check clean, the build matches what is committed, and planted breaks are caught."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hojak  # noqa: E402

REAL = hojak.rows


def planted(name, change):
    def fake(n):
        got = REAL(n)
        return change(got) if n == name else got
    return mock.patch.object(hojak, "rows", side_effect=fake)


class Marks(unittest.TestCase):
    def test_rows_check_clean(self):
        _, fails = hojak.check()
        self.assertEqual(fails, [])

    def test_committed_svgs_match_rows(self):
        pal, parts = hojak.palette(), REAL("parts")
        for m in REAL("marks"):
            for theme in hojak.THEMES:
                with open(os.path.join(hojak.OUT, "%s-%s.svg" % (m["mark"], theme)), encoding="utf-8") as f:
                    self.assertEqual(f.read(), hojak.render(m, theme, pal, parts), m["mark"] + " is stale: run build")

    def test_wired_pages_carry_the_mark(self):
        self.assertEqual(hojak.wire(write=False), [], "a wired page is stale: run build")

    def test_small_sizes_drop_fine_parts(self):
        mark = next(m for m in REAL("marks") if m["mark"] == "seal-favicon")
        self.assertNotIn("M27 63 L5 59", hojak.render(mark, "light", px=16))      # whiskers gone at 16 px
        self.assertIn("M27 63 L5 59", hojak.render(mark, "light", px=512))        # and back at 512

    def test_reduced_motion_respected(self):
        mark = next(m for m in REAL("marks") if m.get("animate") == "yes")
        self.assertIn("prefers-reduced-motion:reduce", hojak.render(mark, "light"))

    def test_planted_low_contrast_caught(self):
        def dim(ps):
            return [dict(p, light="#e6d9bb") if p["token"] == "ink" else p for p in ps]
        with planted("palette", dim):
            _, fails = hojak.check()
        self.assertTrue(any(f[0] == "C1" for f in fails))

    def test_planted_unknown_token_caught(self):
        with planted("parts", lambda ps: ps[:1] + [dict(ps[1], fill="gold_leaf")] + ps[2:]):
            _, fails = hojak.check()
        self.assertTrue(any("gold_leaf" in str(f) for f in fails))

    def test_planted_bad_geometry_caught(self):
        with planted("parts", lambda ps: [dict(ps[0], geom="1 2")] + ps[1:]):
            _, fails = hojak.check()
        self.assertTrue(any("bad geometry" in str(f) for f in fails))

    def test_planted_orphan_placement_caught(self):
        with planted("placements", lambda ps: ps + [dict(ps[0], group="dragon")]):
            _, fails = hojak.check()
        self.assertTrue(any("missing" in str(f) for f in fails))

    def test_every_source_has_a_url_or_says_why(self):
        for s in REAL("sources"):
            self.assertTrue(s["url"] or "not reused" in s["rights"], s["source"])


if __name__ == "__main__":
    unittest.main()
