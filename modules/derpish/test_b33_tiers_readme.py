# SPDX-License-Identifier: Apache-2.0
import unittest
from pathlib import Path
import derpish as d


class TierReadme(unittest.TestCase):
    def test_checked_in_line(self):
        self.assertEqual(d.check(d.Language(), only={"T12"}), [("T12", True, [])])

    def test_regenerate_only_one_line(self):
        t = d.Language()
        text = Path(d.HERE, "README.md").read_text(encoding="utf-8")
        old = next(x for x in text.splitlines() if x.startswith("- **Shortcut words"))
        stale = old.split("** (")[0] + "** stale"
        source = "before\r\n" + stale + "\r\nafter"
        expected = source.replace(stale, old)
        self.assertEqual(d.tier_readme(t, source), expected)
        self.assertEqual(d.tier_readme(t, expected), expected)
        for broken in ("", source + "\n" + stale):
            with self.assertRaises(ValueError):
                d.tier_readme(t, broken)

    def test_same_count_change(self):
        from unittest.mock import patch
        t = d.Language()
        high = d.tiers(t)
        high["each"] = high.pop("count each")
        with patch.object(d, "tiers", return_value=high):
            self.assertFalse(d.check(t, only={"T12"})[0][1])
