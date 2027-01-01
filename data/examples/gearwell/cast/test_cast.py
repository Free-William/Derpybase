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


class C114Record(unittest.TestCase):
    """Box-lane record rows (rows/c114_proof.csv, rows/c114_verdicts.csv) stay consistent with picked/ and out/."""

    HEX40 = re.compile(r"^[0-9a-f]{40}$")
    HEX64 = re.compile(r"^[0-9a-f]{64}$")

    def test_proof_rows_and_master_parity(self):
        proof = rows(HERE / "rows" / "c114_proof.csv")
        by_id = {r["regime_id"]: r for r in proof}
        self.assertEqual(len(by_id), len(proof))
        need = {"master_shipped_k7", "regime_a_master_contract", "regime_a2_inwindow_b12",
                "regime_c_all33_person", "regime_d_expanded42"}
        self.assertTrue(need.issubset(by_id), sorted(need - set(by_id)))
        story_id = rows(GW / "spec" / "stories.csv")[0]["member_id"]
        seals = set()
        for r in proof:
            self.assertEqual(r["challenge"], "C114")
            self.assertRegex(r["base_head"], self.HEX40)
            self.assertTrue(r["seal_path"].startswith("Process/seals/"), r["regime_id"])
            self.assertRegex(r["seal_prediction_sha256"], self.HEX64)
            self.assertTrue(r["evidence_path"].startswith("Discussions/"), r["regime_id"])
            self.assertRegex(r["evidence_sha256"], self.HEX64)
            seals.add((r["seal_path"], r["seal_prediction_sha256"]))
            k_min, k_cast = int(r["k_proven_min"]), int(r["k_cast"])
            ids = r["cast_member_ids"].split()
            self.assertGreaterEqual(k_cast, k_min)
            self.assertGreater(k_min, 0)
            self.assertEqual(len(ids), k_cast)
            self.assertEqual(ids[0], story_id)
            self.assertLessEqual(int(r["busters_covered"]), int(r["busters_universe"]))
            self.assertLessEqual(int(r["families_covered_2x"]), int(r["families_universe"]))
        self.assertEqual(len(seals), 1)

        cast = rows(HERE / "picked" / "cast.csv")
        grid = rows(HERE / "picked" / "grid.csv")
        ev = {r["buster"]: r for r in rows(HERE / "rows" / "evidence.csv")}
        busters = {r["id"]: r for r in rows(GW / "spec" / "busters.csv")}
        pick = {r["key"]: r["value"] for r in rows(HERE / "rows" / "pick.csv")}
        cj = json.loads((HERE / "out" / "cast.json").read_text(encoding="utf-8"))
        m = by_id["master_shipped_k7"]
        cast_ids = [c["member_id"] for c in cast]
        self.assertEqual((int(m["k_proven_min"]), int(m["k_cast"])), (7, len(cast)))
        self.assertEqual(m["cast_member_ids"].split(), cast_ids)
        self.assertEqual(int(m["busters_covered"]), sum(int(g["times"]) > 0 for g in grid))
        self.assertEqual(int(m["busters_universe"]), len(grid))
        self.assertEqual(m["uncovered_busters"].split(), sorted(g["buster"] for g in grid if int(g["times"]) == 0))
        fams = {}
        for g in grid:
            if ev[g["buster"]]["scope"] == "person":
                fams.setdefault(busters[g["buster"]]["family"], set()).update(mid for mid in cast_ids if g[mid] == "1")
        self.assertEqual(int(m["families_universe"]), len(fams))
        self.assertEqual(int(m["families_covered_2x"]), sum(len(who) >= int(pick["times_family"]) for who in fams.values()))
        months = [int(c["months"]) for c in cast]
        self.assertEqual((int(m["min_months"]), int(m["total_months"])), (min(months), sum(months)))
        self.assertEqual(int(m["master_flagged_count"]), sum(1 for p in cj["people"] if p["report_breaker"]))
        self.assertEqual(int(m["master_total_signals"]), sum(len(p["signals"]) for p in cj["people"]))
        inwin_b12 = sum(1 for p in cj["people"] if p["death_reported"] and p["death_date"]
                        and p["death_reported"] > p["death_date"][:7] and p["death_reported"] <= "2026-12")
        self.assertEqual(int(m["inwindow_b12_count"]), inwin_b12)

        ra, ra2 = by_id["regime_a_master_contract"], by_id["regime_a2_inwindow_b12"]
        self.assertEqual((int(ra["k_proven_min"]), int(ra["k_cast"])), (7, 7))
        self.assertEqual(ra["method"], "exact_branch_and_bound")
        self.assertGreater(int(ra["solver_nodes"]), 0)
        self.assertGreater(int(ra["master_flagged_count"]), int(m["master_flagged_count"]))
        self.assertGreaterEqual(int(ra2["inwindow_b12_count"]), 1)
        rc, rd = by_id["regime_c_all33_person"], by_id["regime_d_expanded42"]
        self.assertEqual((int(rc["k_proven_min"]), int(rc["busters_covered"]), int(rc["busters_universe"])), (10, 33, 33))
        self.assertEqual(rc["uncovered_busters"], "")
        self.assertEqual((int(rd["k_proven_min"]), int(rd["busters_covered"]), int(rd["busters_universe"]),
                          int(rd["families_covered_2x"])), (9, 39, 42, 15))

    def test_verdict_rows_and_seal(self):
        verdicts = rows(HERE / "rows" / "c114_verdicts.csv")
        proof = rows(HERE / "rows" / "c114_proof.csv")
        self.assertEqual([r["hypothesis"] for r in verdicts], ["H1", "H2", "H3", "H4", "H5"])
        self.assertEqual([r["verdict"] for r in verdicts], ["falsified", "confirmed", "confirmed", "confirmed", "confirmed"])
        proof_seal = {(r["seal_path"], r["seal_prediction_sha256"]) for r in proof}
        for r in verdicts:
            self.assertEqual(r["challenge"], "C114")
            self.assertRegex(r["base_head"], self.HEX40)
            self.assertEqual(r["targets_read_before_seal"], "false")
            self.assertIn((r["seal_path"], r["seal_prediction_sha256"]), proof_seal)
            self.assertTrue(r["evidence_path"].startswith("Discussions/"), r["hypothesis"])
            self.assertRegex(r["evidence_sha256"], self.HEX64)
            self.assertTrue(r["predicted"].strip() and r["observed"].strip(), r["hypothesis"])


if __name__ == "__main__":
    unittest.main()
