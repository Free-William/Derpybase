# SPDX-License-Identifier: Apache-2.0
"""Checks for the report-breaker cast: the pick covers what its rows promise, the story member's history is rewritten
the way spec/stories.csv says, the renderer shows the old values until the state learns of the change, FHIR resources
flatten by fhir_paths.csv, the earned flag is read from rows, and the page carries its data in pagekit's slot.

    python test_cast.py
"""
import csv
import json
import os
import re
import sqlite3
import sys
import tempfile
import types
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
GW = HERE.parent
sys.path.insert(0, str(GW))
sys.path.insert(0, str(GW / "pipeline"))
import render  # noqa: E402
import run  # noqa: E402
import sim  # noqa: E402


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class Pick(unittest.TestCase):
    """picked/ was written by cast.py from a full build; these read it against rows/ and spec/."""

    @classmethod
    def setUpClass(cls):
        cls.cast = rows(HERE / "picked" / "cast.csv")
        cls.grid = rows(HERE / "picked" / "grid.csv")
        cls.evidence = {r["buster"]: r for r in rows(HERE / "rows" / "evidence.csv")}
        cls.busters = {r["id"]: r for r in rows(GW / "spec" / "busters.csv")}
        cls.pick = {r["key"]: r["value"] for r in rows(HERE / "rows" / "pick.csv")}

    def test_every_buster_has_evidence_or_a_reason(self):
        self.assertEqual(sorted(self.busters), sorted(self.evidence))
        for b, r in self.evidence.items():
            self.assertIn(r["scope"], ("person", "weather", "provider", "untraced"), b)
            if r["scope"] == "person":
                self.assertTrue(r["sql"].strip(), b)

    def test_cast_is_small_and_story_first(self):
        self.assertLessEqual(len(self.cast), int(self.pick["max_cast"]))
        self.assertGreaterEqual(len(self.cast), 6)
        stories = [s["member_id"] for s in rows(GW / "spec" / "stories.csv")]
        self.assertEqual([c["member_id"] for c in self.cast[:len(stories)]], stories)

    def test_every_traced_person_buster_is_carried(self):
        loose = set(self.pick.get("family_only", "").split())
        ids = [c["member_id"] for c in self.cast]
        for g in self.grid:
            b = g["buster"]
            if self.evidence[b]["scope"] != "person" or self.busters[b]["family"] in loose:
                continue
            self.assertTrue(any(g[m] == "1" for m in ids), "no cast member carries " + b)

    def test_every_family_twice(self):
        ids = [c["member_id"] for c in self.cast]
        need = int(self.pick["times_family"])
        fams = {}
        for g in self.grid:
            if self.evidence[g["buster"]]["scope"] != "person":
                continue
            f = self.busters[g["buster"]]["family"]
            fams.setdefault(f, set()).update(m for m in ids if g[m] == "1")
        for f, who in fams.items():
            self.assertGreaterEqual(len(who), need, f)

    def test_cast_busters_match_the_grid(self):
        for c in self.cast:
            mine = sorted(g["buster"] for g in self.grid if g[c["member_id"]] == "1")
            self.assertEqual(sorted(c["busters"].split()), mine, c["member_id"])

    def test_one_look_per_person(self):
        looks = rows(HERE / "rows" / "looks.csv")
        self.assertEqual(len({r["colour"] for r in looks}), len(looks))
        self.assertEqual(len({r["glyph"] for r in looks}), len(looks))
        for c in self.cast:
            self.assertEqual((c["colour"], c["glyph"]), (looks[int(c["slot"]) - 1]["colour"], looks[int(c["slot"]) - 1]["glyph"]))


class Story(unittest.TestCase):
    """The SSA retro: a childless adult found disabled years later, with Medicare after the 24-month wait."""

    @classmethod
    def setUpClass(cls):
        cls.spec = rows(GW / "spec" / "stories.csv")[0]
        w = sim.World()
        w.build_providers()
        w.calibrate()
        w.dropped_in_stays = {}
        before = (len(w.members), len(w.claims), w.rng.getstate())
        w.simulate_stories(log=lambda *a: None)
        cls.w, cls.before = w, before
        cls.m = w.story["members"][0]

    def test_story_leaves_the_world_alone(self):
        w = self.w
        self.assertEqual((len(w.members), len(w.claims), w.rng.getstate()), self.before)

    def test_segment_changes_at_effective_month(self):
        w, m, s = self.w, self.m, self.spec
        eff = sim.parse_ym(s["effective"]) if "effective" in s else m["seg_retro"]["effective"]
        self.assertEqual(m["seg_retro"]["old"], "EXP_ADULT")
        self.assertEqual(w.seg_at(m, (eff[0], eff[1] - 1) if eff[1] > 1 else (eff[0] - 1, 12)), "EXP_ADULT")
        self.assertEqual(w.seg_at(m, eff), "DIS_COMM")
        self.assertGreater(m["seg_retro"]["known"], eff)

    def test_dual_after_medicare(self):
        w, m = self.w, self.m
        start = m["medicare_start"]
        ym = (start.year, start.month)
        self.assertEqual(w.dual_at(m, (ym[0], ym[1] - 1)), "00")
        self.assertEqual(w.dual_at(m, ym), "08")
        self.assertGreaterEqual(m["medicare_known"], ym)

    def test_feeds_show_the_old_story_until_known(self):
        m = self.m
        r = render.Render(self.w, None, None, None)
        eff, known = m["seg_retro"]["effective"], m["seg_retro"]["known"]
        self.assertEqual(r.seg_shown(m, eff, eff), "EXP_ADULT")
        self.assertEqual(r.seg_shown(m, eff, known), "DIS_COMM")
        self.assertEqual(r.dual_shown(m, (2024, 6), (2024, 6)), m["dual0"])
        self.assertEqual(r.mbi_shown(m, m["medicare_start"], (2024, 6)), "")
        other = dict(m, seg_retro=None, medicare_known=None)
        self.assertEqual(r.seg_shown(other, eff, eff), "DIS_COMM")

    def test_no_medicare_claims_before_entitlement(self):
        start = self.m["medicare_start"]
        for c in self.w.story["claims"]:
            if c.get("payer", "") == "MEDICARE":
                self.assertGreaterEqual(c["from"], start)


class Fhir(unittest.TestCase):
    def stage(self, lines):
        stub = types.SimpleNamespace(db=sqlite3.connect(":memory:"), raw_cols={}, receipts=[])
        stub.db.isolation_level = None
        stub.receipt = lambda *a: stub.receipts.append(a)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.ndjson")
            with open(p, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
            n = run.Run.stage_ndjson(stub, "2024-01", "FHIR_HIE", "x.ndjson", p)
        cur = stub.db.execute("SELECT * FROM raw_FHIR_HIE")
        names = [c[0] for c in cur.description]
        return n, [dict(zip(names, r)) for r in cur], stub.receipts

    def test_paths_flatten_patient_and_encounter(self):
        patient = {"resourceType": "Patient", "id": "p1", "meta": {"lastUpdated": "2024-01-03"},
                   "identifier": [{"system": "urn:oid:2.16.840.1.113883.3.360001", "value": "M9",
                                   "type": {"coding": [{"code": "MR"}]}},
                                  {"system": "urn:gearwell:medicaid-id", "value": "770000000404"}],
                   "name": [{"family": "Marlowe", "given": ["Gasket"]}], "birthDate": "1971-08-14", "gender": "male"}
        enc = {"resourceType": "Encounter", "id": "e1", "status": "finished", "class": {"code": "IMP"},
               "subject": {"reference": "Patient/p1"}, "period": {"start": "2024-01-01", "end": "2024-01-04"}}
        n, got, rec = self.stage([json.dumps(patient), "not json", json.dumps(enc)])
        self.assertEqual(n, 2)
        self.assertIn("1 line(s) not JSON", rec[0][-1])
        p, e = got
        self.assertEqual((p["resource_type"], p["family"], p["birth_date"]), ("Patient", "Marlowe", "1971-08-14"))
        self.assertEqual(p["medicaid_id"], "770000000404")
        self.assertEqual(p["mrn"], "M9")
        self.assertEqual((e["resource_type"], e["status"], e["class"], e["patient_ref"]), ("Encounter", "finished", "IMP", "Patient/p1"))
        self.assertEqual(e["family"], "")

    def test_patient_without_plan_id_leaves_it_blank(self):
        patient = {"resourceType": "Patient", "id": "p2", "identifier": [{"system": "urn:oid:2.16.840.1.113883.3.360001", "value": "M2",
                                                                    "type": {"coding": [{"code": "MR"}]}}]}
        n, got, _ = self.stage([json.dumps(patient)])
        self.assertEqual((got[0]["medicaid_id"], got[0]["mrn"]), ("", "M2"))


class FlagAndPage(unittest.TestCase):
    def test_signal_rows(self):
        sig = rows(HERE / "rows" / "signals.csv")
        self.assertEqual(len({r["signal"] for r in sig}), len(sig))
        for r in sig:
            self.assertTrue(r["sql"].strip().upper().startswith("SELECT"), r["signal"])
        flag = {r["key"]: r["value"] for r in rows(HERE / "rows" / "flag.csv")}
        self.assertTrue(1 <= int(flag["min_signals"]) <= len(sig))

    def test_flow_and_labels_rows(self):
        for r in rows(HERE / "rows" / "flow.csv"):
            self.assertTrue(r["sql"].startswith("SELECT member,"), r["lane"])
        kinds = {r["xwalk"] for r in rows(HERE / "rows" / "xwalks.csv")} | {"money"}  # money is a format, not a lookup
        for r in rows(HERE / "rows" / "labels.csv"):
            if r["xwalk"]:
                self.assertIn(r["xwalk"], kinds, r["label"])

    def test_page_takes_its_data_from_the_slot(self):
        sys.path.insert(0, str(HERE))
        import build_page  # noqa: F401
        tpl = (HERE / "page.html").read_text(encoding="utf-8")
        self.assertEqual(tpl.count("/*DATA*/"), 1)
        self.assertIsNone(re.search(r"\brobots?\b", tpl, re.I), "the page says patients, never robots")


if __name__ == "__main__":
    unittest.main()
