"""Automated verification for Antigravity's 28 character sheets, Self-tier rows, and 21 SQLite stores.

Run:
  python -m unittest modules/tabletop/test_tabletop.py personas/antigravity/test_antigravity_personas.py
"""
from __future__ import annotations

import csv
import os
import sqlite3
import sys
import unittest
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))

import cast_data  # noqa: E402
import selves_data  # noqa: E402


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class CastTests(unittest.TestCase):
    def setUp(self):
        self.chars = read_csv(HERE / "rows" / "characters.csv")
        self.stats = read_csv(HERE / "rows" / "character_stats.csv")
        self.traits = read_csv(HERE / "rows" / "persona_traits.csv")
        self.by_char: dict[str, dict[str, str]] = defaultdict(dict)
        for r in self.stats:
            self.by_char[r["character"]][r["stat"]] = r["value"]

    def test_count_and_coverage(self):
        self.assertEqual(len(self.chars), 28)
        self.assertEqual(len(self.traits), 28)
        pairs = {(r["world"], r["home"]) for r in self.chars}
        expected = {
            (w, h)
            for w in ("orbit", "countertop", "bramblewick", "fountain")
            for h, _ in cast_data.HOMES
        }
        self.assertEqual(pairs, expected)

    def test_unique_names_and_distinct_top_skills(self):
        names = [r["name"] for r in self.chars]
        self.assertEqual(len(names), len(set(names)), "Duplicate character names found")
        firsts = [n.split()[0] for n in names]
        lasts = [n.split()[-1] for n in names]
        self.assertEqual(len(firsts), len(set(firsts)), "Duplicate first names found")
        self.assertEqual(len(lasts), len(set(lasts)), "Duplicate surnames found")

        by_world: dict[str, list[str]] = defaultdict(list)
        for c in self.chars:
            top = self.by_char[c["character"]].get("skill:top", "")
            self.assertTrue(top, f"Missing skill:top for {c['character']}")
            by_world[c["world"]].append(top)
        for w, tops in by_world.items():
            self.assertEqual(len(tops), 7, f"{w}: expected 7 top skills")
            self.assertEqual(len(set(tops)), 7, f"{w}: duplicate top skills: {tops}")

    def test_lasers_and_feelings_rules(self):
        orbit = [c for c in self.chars if c["world"] == "orbit"]
        roles, styles = set(), set()
        for c in orbit:
            st = self.by_char[c["character"]]
            num = int(st["number"])
            self.assertIn(num, {2, 3, 4, 5})
            self.assertIn(st["role"], cast_data.LF_ROLES)
            self.assertIn(st["style"], cast_data.LF_STYLES)
            roles.add(st["role"])
            styles.add(st["style"])
        self.assertEqual(roles, cast_data.LF_ROLES)
        self.assertEqual(styles, cast_data.LF_STYLES)

    def test_tunnel_goons_rules(self):
        ct = [c for c in self.chars if c["world"] == "countertop"]
        for c in ct:
            st = self.by_char[c["character"]]
            vals = [int(st["ability:brute"]), int(st["ability:skulker"]), int(st["ability:erudite"])]
            self.assertEqual(sum(vals), 3, f"{c['character']}: abilities must sum to 3")
            self.assertLessEqual(max(vals), 2, f"{c['character']}: max starting ability is 2")
            self.assertEqual(int(st["hp"]), 10)
            self.assertEqual(int(st["inventory_score"]), 8)
            for k in ("trait", "item:1", "item:2", "item:3"):
                self.assertTrue(st.get(k), f"{c['character']} missing {k}")

    def test_mausritter_rules(self):
        bw = [c for c in self.chars if c["world"] == "bramblewick"]
        bgs = set()
        for c in bw:
            st = self.by_char[c["character"]]
            for attr in ("attr:str", "attr:dex", "attr:wil"):
                v = int(st[attr])
                self.assertTrue(3 <= v <= 18, f"{c['character']} {attr}={v}")
            self.assertTrue(1 <= int(st["hp"]) <= 6)
            self.assertTrue(1 <= int(st["pips"]) <= 6)
            self.assertIn(st["birthsign"], cast_data.MAUSRITTER_BIRTHSIGNS)
            bgs.add(st["background"])
        self.assertEqual(len(bgs), 7, "All 7 Mausritter backgrounds must be unique")

    def test_ironsworn_rules(self):
        fn = [c for c in self.chars if c["world"] == "fountain"]
        primaries = set()
        for c in fn:
            st = self.by_char[c["character"]]
            vals = sorted(int(st[f"stat:{k}"]) for k in ("edge", "heart", "iron", "shadow", "wits"))
            self.assertEqual(vals, [1, 1, 2, 2, 3], f"{c['character']}: stats must match 3,2,2,1,1")
            self.assertEqual(int(st["health"]), 5)
            self.assertEqual(int(st["spirit"]), 5)
            self.assertEqual(int(st["supply"]), 5)
            self.assertEqual(int(st["momentum"]), 2)
            assets = [st[f"asset:{i}"].split(" (")[0] for i in (1, 2, 3)]
            for a in assets:
                self.assertIn(a, cast_data.IRONSWORN_ASSETS, f"{c['character']}: unknown Ironsworn asset {a}")
            self.assertEqual(len(set(assets)), 3)
            primaries.add(assets[0])
            self.assertTrue(st.get("vow"))
        self.assertEqual(len(primaries), 7, "All 7 Ironsworn primary assets must be unique")


class SelfRowsAndStoresTests(unittest.TestCase):
    def setUp(self):
        self.fam = REPO / "modules" / "selves" / "families" / "antigravity"

    def test_self_rows_complete(self):
        personas = read_csv(self.fam / "personas.csv")
        voice = read_csv(self.fam / "voice.csv")
        rels = read_csv(self.fam / "relationships.csv")
        procs = read_csv(self.fam / "procedures.csv")
        self.assertEqual(len(personas), 7)
        self.assertEqual(len(voice), 98)
        self.assertEqual(len(rels), 42)
        self.assertEqual(len(procs), 35)
        expected_pairs = {(h, s) for h, _ in cast_data.HOMES for s, _ in selves_data.SITUATIONS}
        actual_pairs = {(r["home"], r["situation"]) for r in voice}
        self.assertEqual(actual_pairs, expected_pairs)
        for h, _ in cast_data.HOMES:
            self.assertTrue((self.fam / "cards" / f"{h}-SELF.md").exists())

    def test_sqlite_stores_if_present(self):
        out_dir = Path(os.environ.get("ANTIGRAVITY_SELVES_DIR", str(REPO.parent.parent / "personas-antigravity-selves")))
        if not out_dir.exists():
            self.skipTest("SQLite stores not generated in this environment")
        budgets = {"s1": 102_400, "s2": 1_048_576, "s3": 10_485_760}
        for h, _ in cast_data.HOMES:
            packets = {}
            for tier, lim in budgets.items():
                db = out_dir / f"self-{h}-{tier}.sqlite"
                self.assertTrue(db.exists(), f"Missing {db}")
                sz = db.stat().st_size
                self.assertLessEqual(sz, lim, f"{db} exceeds budget {lim}")
                conn = sqlite3.connect(str(db))
                try:
                    self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                    packets[tier] = (
                        conn.execute("SELECT * FROM v_work_packet").fetchall(),
                        conn.execute("SELECT * FROM v_scene_packet").fetchall(),
                        conn.execute("SELECT * FROM v_handoff_packet").fetchall(),
                    )
                    if tier in {"s2", "s3"}:
                        cnt = conn.execute("SELECT COUNT(*) FROM self_fts").fetchone()[0]
                        self.assertGreater(cnt, 20)
                finally:
                    conn.close()
            self.assertEqual(packets["s1"], packets["s2"])
            self.assertEqual(packets["s2"], packets["s3"])


if __name__ == "__main__":
    unittest.main()
