# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for the campaign Studio (DRAFT). Every check names the known-bad input it must reject.

    python test_campaign.py
"""
import copy
import json
import os
import unittest

import campaign as c

HERE = os.path.dirname(os.path.abspath(__file__))


def srd_only(option_ids):
    """The ids that are not SRD 5.2.1 rows in the store (an empty list means clean)."""
    bad = []
    for o in option_ids:
        key = o.split(":")[1] if o.startswith("feat:") else o
        if key not in c.FEAT and key not in c.SPELL:
            bad.append(o)
    return bad


class SRDOnly(unittest.TestCase):
    def test_every_option_and_link_is_an_srd_row(self):
        ids = [l[0] for l in c.LINKS] + [l[0] for l in c.REJECTED] + [c.option_id(k, s) for k, s, _ in c.FEAT_OPTIONS]
        self.assertEqual(srd_only(ids), [])
        # known-bad: a popular feat the SRD 5.2.1 doesn't hold
        self.assertEqual(srd_only(["feat:war-caster"]), ["feat:war-caster"])

    def test_sheet_spells_are_srd_rows(self):
        self.assertEqual([k for k, _, _ in c.CANTRIPS + c.SPELLBOOK + c.ALWAYS_PREPARED if k not in c.SPELL], [])

    def test_attribution_travels_with_the_text(self):
        self.assertIn("Creative Commons Attribution 4.0", c.SRD["attribution"])
        self.assertIn("SRD 5.2.1", c.SRD["attribution"])
        page = os.path.join(HERE, "studio-campaign.html")
        if os.path.exists(page):
            with open(page, encoding="utf-8") as f:
                self.assertIn("creativecommons.org/licenses/by/4.0", f.read())


class KnowledgeScope(unittest.TestCase):
    def test_player_never_sees_gm_or_other_characters_rows(self):
        ids = {p[0] for p in c.visible("tamsin", include_rumours=True)}
        self.assertFalse(ids & {"g1", "g2", "p16"})
        self.assertTrue({"g1", "g2", "p16"} <= {p[0] for p in c.visible("gm", include_rumours=True)})

    def test_gm_rows_cannot_move_a_player_ranking(self):
        opts = [o for o, *_ in c.LINKS]
        player = c.rank(opts, "tamsin")
        saved = c.PROBLEMS[:]
        try:
            # known-bad: a GM secret that points at See Invisibility. The player ranking must not change.
            c.PROBLEMS.append(("g9", None, "invisible_foe", "Secret: three invisible stalkers.", "gm", "canon", "GM", 0))
            self.assertEqual(c.rank(opts, "tamsin"), player)
            self.assertNotEqual(c.rank(opts, "gm"), c.rank(opts, "tamsin"))
        finally:
            c.PROBLEMS[:] = saved

    def test_gate_refuses_evidence_outside_scope(self):
        good = {"feat": ("alert", None), "spellbook": ["shatter", "see-invisibility"], "cantrip": "ray-of-frost", "evidence": ["p4"]}
        self.assertTrue(all(x["ok"] for x in c.gate(good)))
        bad = dict(good, evidence=["p4", "g1"])          # known-bad: cites the GM's prep notes
        res = c.gate(bad)
        self.assertEqual(res[-1]["check"], "G5 knowledge scope")
        self.assertFalse(res[-1]["ok"])
        self.assertNotIn("stalker", res[-1]["detail"])   # the refusal itself doesn't leak the secret


class Rumours(unittest.TestCase):
    def test_rumours_never_score(self):
        r = c.rank(["flaming-sphere", "dragons-breath"], include_rumours=True)
        self.assertEqual([x["helped"] for x in r], [0, 0])
        self.assertEqual([len(x["rumours"]) for x in r], [1, 1])
        # known-bad: if the rumour were canon it would score
        saved = c.PROBLEMS[:]
        try:
            c.PROBLEMS[:] = [p if p[0] != "p18" else p[:5] + ("canon",) + p[6:] for p in saved]
            self.assertEqual(c.rank(["flaming-sphere"])[0]["helped"], 1)
        finally:
            c.PROBLEMS[:] = saved

    def test_rejected_links_never_score(self):
        self.assertEqual(c.rank(["darkvision"])[0]["helped"], 0)
        self.assertIn("Darkvision can't penetrate", dict((o, w) for o, t, w in c.REJECTED)["darkvision"])


class Eligibility(unittest.TestCase):
    def test_srd_prerequisites(self):
        ok = {c.option_id(k, s): c.eligible_feat(k, s)[0] for k, s, _ in c.FEAT_OPTIONS}
        self.assertTrue(ok["feat:alert"] and ok["feat:magic-initiate:cleric"] and ok["feat:ability-score-improvement:int+1/con+1"])
        for bad in ["feat:grappler", "feat:magic-initiate:wizard", "feat:archery", "feat:boon-of-fate"]:
            self.assertFalse(ok[bad], bad)
        self.assertIn("Str 8, Dex 12", c.eligible_feat("grappler", None)[1][0])

    def test_check_is_live_not_a_lookup(self):
        sh = c.sheet(); sh["dex"] = 13                   # known-bad for the old answer: Dex 13 now qualifies
        self.assertTrue(c.eligible_feat("grappler", None, sh=sh)[0])
        sh = c.sheet(); sh["int"] = 19                   # known-bad: +2 would pass 20
        self.assertFalse(c.eligible_feat("ability-score-improvement", "int+2", sh=sh)[0])

    def test_spell_rules(self):
        self.assertTrue(c.eligible_spell("see-invisibility", "spellbook")[0])
        self.assertFalse(c.eligible_spell("shield", "spellbook")[0])           # already in the book
        self.assertFalse(c.eligible_spell("healing-word", "spellbook")[0])     # not on the Wizard list
        self.assertFalse(c.eligible_spell("ray-of-frost", "spellbook")[0])     # a cantrip
        self.assertFalse(c.eligible_spell("fire-bolt", "cantrip")[0])          # already known
        self.assertFalse(c.eligible_spell("fireball", "spellbook")[0])         # not in the store's level 0-2 rows


class Gate(unittest.TestCase):
    GOOD = {"feat": ("alert", None), "spellbook": ["hold-person", "see-invisibility"], "cantrip": "ray-of-frost", "evidence": ["p4", "p6"]}

    def first_failure(self, p):
        res = c.gate(p)
        return next((x["check"] for x in res if not x["ok"]), None), len(res)

    def test_good_passes_all_six(self):
        self.assertEqual(self.first_failure(self.GOOD), (None, 6))

    def test_each_check_has_a_known_bad(self):
        g = self.GOOD
        self.assertEqual(self.first_failure(dict(g, spellbook=["hold-person", "see-invisibility", "shatter"]))[0], "G1 counts")
        self.assertEqual(self.first_failure(dict(g, spellbook=["hold-person", "hold-person"]))[0], "G1 counts")
        self.assertEqual(self.first_failure(dict(g, feat=("war-caster", None)))[0], "G2 source")
        self.assertEqual(self.first_failure(dict(g, feat=("grappler", None)))[0], "G3 feat prerequisites")
        self.assertEqual(self.first_failure(dict(g, spellbook=["shield", "see-invisibility"]))[0], "G4 spell eligibility")
        self.assertEqual(self.first_failure(dict(g, evidence=["g2"]))[0], "G5 knowledge scope")

    def test_first_failure_stops(self):
        self.assertEqual(self.first_failure(dict(self.GOOD, feat=("grappler", None))), ("G3 feat prerequisites", 3))


class NoOverwrite(unittest.TestCase):
    def test_apply_adds_rows_and_recomputes_hp(self):
        before = copy.deepcopy(c.SHEET)
        rows = c.apply(Gate.GOOD)
        self.assertEqual(c.SHEET, before)                # level-3 rows untouched
        self.assertEqual({r["attr"]: r["value"] for r in rows if r["attr"] in ("level", "hp_max")}, {"level": 4, "hp_max": 26})
        asi = c.apply(dict(Gate.GOOD, feat=("ability-score-improvement", "int+1/con+1")))
        got = {r["attr"]: r["value"] for r in asi}
        self.assertEqual((got["int"], got["con"], got["hp_max"]), (18, 16, 30))   # SRD fixed HP 6+3, then 3 x (4+3)


class Ranking(unittest.TestCase):
    def test_payload_carries_the_same_ranking_the_page_must_show(self):
        store = c.payload()
        opts = [o["id"] for o in store["feat_options"] if o["eligible"]] + [s["id"] for s in store["spell_options"] if s["eligible"]]
        self.assertEqual([r["option"] for r in store["expected_rank"]["player"]], [r["option"] for r in c.rank(opts)[:8]])
        self.assertEqual(store["expected_rank"]["player"][0]["option"], "feat:alert")
        # See Invisibility climbs in the GM view only because of g1
        pos = lambda v: [r["option"] for r in c.rank(opts, v)].index("see-invisibility")
        self.assertLess(pos("gm"), pos("tamsin"))

    def test_already_covered_is_not_new(self):
        r = c.rank(["shatter"])[0]
        self.assertEqual((r["helped"], r["new"]), (2, 0))  # Thunderwave and Burning Hands already answer bunched foes

    def test_store_json_matches_module(self):
        path = os.path.join(HERE, "campaign_store.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.assertEqual(json.load(f)["expected_rank"], json.loads(json.dumps(c.payload()["expected_rank"])))


class KernelGate(unittest.TestCase):
    """The same level-up through the reference kernel's gate (kernel/derpybase_mini.py + semantic_layer.py)."""

    def test_proposal_leaves_the_sheet_until_the_gm_decides(self):
        import kernel_bridge as kb
        conn = kb.build()
        pids = kb.propose_level_up(conn, dict(Gate.GOOD, feat=("ability-score-improvement", "int+1/con+1")))
        self.assertEqual(kb.current(conn, "char:tamsin", "level"), ("3", "approved"))
        kb.accept_all(conn, pids)
        self.assertEqual(kb.current(conn, "char:tamsin", "level"), ("4", "approved"))
        self.assertEqual(kb.current(conn, "char:tamsin", "hp_max"), ("30", "approved"))
        old = conn.execute("SELECT value FROM store WHERE entity='char:tamsin' AND attr='level' AND superseded_at IS NOT NULL").fetchall()
        self.assertEqual(old, [("3",)])                  # C6: archived, not overwritten

    def test_kernel_refuses_a_malformed_value(self):
        import kernel_bridge as kb
        conn = kb.build()
        pid = kb.sl.propose(conn, "char:tamsin", "level", "four", "Tamsin (player)", kb.T1)   # known-bad: not an integer
        with self.assertRaises(kb.k.Refusal):
            kb.sl.accept_proposal(conn, pid, "GM", kb.T2)
        self.assertEqual(kb.current(conn, "char:tamsin", "level"), ("3", "approved"))


LENS_JS = r"""
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + process.argv[1]);
  const got = {};
  for (const v of ['tamsin', 'gm']) {
    got[v] = await p.evaluate(v => { window.__studio.state.viewer = v; renderCampaign();
      return [...document.querySelectorAll('#v-campaign .claim')].filter(e => e.textContent.includes('\u{1F392}')).map(e => e.textContent); }, v);
  }
  console.log(JSON.stringify({got, errs})); await b.close();
})();"""


class PageLens(unittest.TestCase):
    """audit3 AG-P1-07b: Tamsin's lens shows her own loot only; the GM sees every item. Known-bad: the old
    `|| true` in the loot filter showed Mira's and Ada's items to Tamsin. Runs the built page (studio-campaign.html)."""

    def test_tamsins_lens_hides_others_loot(self):
        import shutil
        import subprocess
        import tempfile
        if not shutil.which("node"):
            self.skipTest("needs node and Playwright")
        r = subprocess.run(["node", "-e", LENS_JS, os.path.join(HERE, "studio-campaign.html")], capture_output=True,
                           text=True, cwd=tempfile.gettempdir(), timeout=120)
        if "Cannot find module 'playwright'" in r.stderr:
            self.skipTest("needs Playwright (npm install playwright)")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(out["errs"], [])
        held = {l[3] for l in c.LOOT}
        self.assertEqual(len(out["got"]["gm"]), len(c.LOOT))
        self.assertEqual(len(out["got"]["tamsin"]), sum(1 for l in c.LOOT if l[3] == "tamsin"))
        for other in held - {"tamsin"}:
            self.assertFalse(any("\u00b7 %s \u00b7" % other in t for t in out["got"]["tamsin"]), other)


if __name__ == "__main__":
    unittest.main(verbosity=2)
