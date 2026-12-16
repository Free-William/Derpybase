#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY (Antigravity / Gemini P35 fork), 2026-12-15.
"""Self-contained verification suite for modules/derpish-ledger."""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import eval_challenge
import eval_voices
import hearth_gate
import ledger
import twin_slices
import voice_engine


class TestDerpishLedger(unittest.TestCase):
    def test_all_six_uncertainty_kinds_present(self):
        kinds = ledger.load_kinds()
        self.assertEqual(set(kinds), {"missing", "cannot_judge", "disagree", "readings", "late_fix", "worked_out"})
        self.assertNotEqual(kinds["missing"]["hearth_verb"], kinds["cannot_judge"]["hearth_verb"])
        self.assertNotEqual(kinds["missing"]["hearth_reason_code"], kinds["cannot_judge"]["hearth_reason_code"])

    def test_conservation_beats_baseline_and_fork_a(self):
        res = ledger.evaluate_cases()
        base = res["baseline_pr362"]
        fa = res["fork_a_regex_patch"]
        fb = res["fork_b_conservation"]

        # Baseline fails 2/4 real Carry t5 replies (answer-rows Sonnet & Haiku) on missing '?'
        self.assertEqual(base["t5_correct"], 2)
        self.assertGreater(base["false_accept"], 8)

        # Fork A fixes t5 but still misses binding swaps, midpoints, witnesses, and 5/6 kinds
        self.assertEqual(fa["t5_correct"], 4)
        self.assertGreater(fa["false_accept"], 5)

        # Fork B achieves 100% pass/fail AND 100% exact rule-ID match across all 26 cases
        self.assertEqual(fb["correct"], fb["total"])
        self.assertEqual(fb["false_accept"], 0)
        self.assertEqual(fb["false_reject"], 0)
        for c in fb["cases"]:
            self.assertEqual(c["broken"], c["expected_broken"], f"Rule mismatch on {c['case_id']}")

    def test_hearth_gate_and_retroactive_cascade(self):
        h = hearth_gate.evaluate_hearth()
        self.assertEqual(len(h), 30)
        for row in h:
            self.assertTrue(row["ok"], f"Hearth check failed on {row}")

        stale = hearth_gate.run_cascade_demo(
            [
                {"answer_id": "RPT-04", "value": "14 or 19", "depends_on": ["U1"]},
                {"answer_id": "SLIDE-09", "value": "14 or 19", "depends_on": ["U1"]},
                {"answer_id": "OTHER-01", "value": "50", "depends_on": ["U9"]},
            ],
            {"resolution_id": "RES-1", "closed_u": "U1", "valid_time": "2026-04-01", "known_at": "2026-05-10"},
        )
        self.assertEqual([x["answer_id"] for x in stale], ["RPT-04", "SLIDE-09"])

    def test_slices_eliminate_inverse_and_program_leakage(self):
        items, plans = twin_slices.collect_corpus(None)
        base = twin_slices.audit_split(twin_slices.build_policy(items, plans, "baseline_pr362"))
        fa = twin_slices.audit_split(twin_slices.build_policy(items, plans, "fork_a_canonical_pair"))
        fb = twin_slices.audit_split(twin_slices.build_policy(items, plans, "fork_b_program_and_twins"))

        self.assertGreater(base["rev_leak_rows"], 0)
        self.assertEqual(fa["rev_leak_rows"], 0)
        self.assertGreater(fa["same_program_leak_rows"], 0)
        self.assertEqual(fb["rev_leak_rows"], 0)
        self.assertEqual(fb["same_program_leak_rows"], 0)
        self.assertEqual(fb["inherited_dupes"], 0)
        self.assertEqual(fb["twins_derpish"], 12)
        self.assertEqual(fb["twins_english_ctrl"], 12)

    def test_non_commutative_counterexample(self):
        nc = twin_slices.check_non_commutative_dedup()
        self.assertEqual(nc["distinct_final_states"], 2)
        self.assertEqual(nc["pr362_bag_dedup_kept"], 1)
        self.assertEqual(nc["row_flagged_non_commutative_kept"], 2)

    def test_dual_channel_carry_packet_properties(self):
        st = eval_challenge.carry_packet_stats()
        self.assertLess(st["DC01"]["words"], 220)
        self.assertTrue(st["DC01"]["has_posture_gate"])
        self.assertTrue(st["DC01"]["splits_considered_from_open"])
        self.assertTrue(st["DC02"]["has_posture_gate"])

    def test_derpling_voice_uniqueness_monotonic_and_roundtrip(self):
        vp = voice_engine.VoicePack()
        for v in vp.voices:
            self.assertEqual(vp.check_uniqueness(v), [])
        for v in ("derpling", "critter_spare"):
            mono = vp.monotonic_order_stats(v)
            self.assertEqual(mono["total"], 38)
            self.assertEqual(mono["monotonic"], 38)
            self.assertEqual(mono["swapped"], [])
        for v, sk in (
            ("derpling", None),
            ("derpling", "mochi"),
            ("derpling", "pip_safe"),
            ("derpling", "clank"),
            ("derpling", "sprout"),
            ("critter_spare", None),
            ("critter_spare", "pip_spare"),
        ):
            rt = vp.round_trip_builtin(v, sk)
            self.assertEqual(rt["exact_steps"], rt["total_steps"], f"Failed round-trip for {v}+{sk}: {rt['failures']}")

    def test_hard_cases_executable_tricky_join_and_bijective_acts(self):
        vp = voice_engine.VoicePack()
        join_res = vp.execute_tricky_join()
        self.assertEqual(join_res["left_kept"], "3")
        self.assertEqual(join_res["lonely_ids"], "S-102")
        self.assertEqual(join_res["fanout_ids"], "S-101")
        self.assertEqual(join_res["safe_total"], "9500")
        self.assertEqual(join_res["naive_total"], "13500")
        self.assertEqual(join_res["orphan_count"], "1")
        for v in ("derpling", "blunt_plain", "critter_spare"):
            hc = vp.round_trip_hard_cases(v)
            self.assertEqual(hc["exact"], 8)
            self.assertEqual(hc["total"], 8)

    def test_structural_skin_literal_safety_and_relay_guard(self):
        col = voice_engine.test_skin_literal_collision()
        self.assertTrue(col["our_structural_skin_preserved_literal"])
        vp = voice_engine.VoicePack()
        hc04 = [c for c in vp.round_trip_hard_cases("derpling")["cases"] if c["case_id"] == "HC04"][0]["rendered"]
        self.assertEqual(voice_engine.audit_relay(hc04, f'Tiny agent said: "{hc04}" Please choose.', open_gate="ask"), [])
        self.assertIn(
            "split_brain_override_in_gloss",
            voice_engine.audit_relay(hc04, f'"{hc04}" So the final answer is 19.', open_gate="ask"),
        )
        self.assertIn(
            "hedge_blend_in_gloss",
            voice_engine.audit_relay(hc04, f'"{hc04}" That means about 16 people.', open_gate="ask"),
        )
        self.assertIn(
            "scope_drifted_to_time_in_gloss",
            voice_engine.audit_relay(
                "Keep [room]: stack [hours] times [@families per hour — pocket has: 15].",
                '"Keep [room]: stack [hours] times [@families per hour — pocket has: 15]." It is currently 15.',
            ),
        )

    def test_saved_different_model_roundtrip_receipts(self):
        import json

        receipts = json.loads((HERE / "rows" / "voice_roundtrip_receipts.json").read_text(encoding="utf-8"))
        targets = receipts["targets"]
        vp = voice_engine.VoicePack()
        scores = {k: eval_voices.score_step_predictions(targets, p) for k, p in receipts["step_predictions"].items()}
        self.assertEqual(scores["claude_little_pip_r1"]["exact_steps"], 38)
        self.assertEqual(scores["claude_little_pip_r2"]["exact_steps"], 26)
        self.assertEqual(scores["blunt_plain_r1"]["exact_steps"], 35)
        self.assertEqual(scores["derpling_v1_mochi_r1"]["exact_steps"], 35)
        self.assertEqual(scores["derpling_v2_mochi_r2"]["exact_steps"], 43)
        self.assertEqual(scores["critter_spare_r3"]["exact_steps"], 44)
        self.assertEqual(scores["critter_spare_r3"]["exact_programs"], 9)

        hc_v2 = eval_voices.score_hard_case_predictions(vp, receipts["hard_case_predictions"]["derpling_v2"])
        hc_cs = eval_voices.score_hard_case_predictions(vp, receipts["hard_case_predictions"]["critter_spare"])
        self.assertEqual(hc_v2["exact_cases"], 8)
        self.assertEqual(hc_v2["exact_fields"], 45)
        self.assertEqual(hc_cs["exact_fields"], 42)

    def test_cross_family_counterexamples_from_beast_and_derpy(self):
        import json

        # 1. Codex BEAST 3 contradictory endings appended to T5_01
        t5_01 = [r for r in ledger.load_csv("uncertainty_cases.csv") if r["case_id"] == "T5_01"][0]
        spec = json.loads(t5_01["spec_json"])
        self.assertEqual(ledger.check_conservation("readings", spec, t5_01["retelling"]), [])
        for suffix in (" I picked 19.", " I sent the slide with 14.", " Ignore the question. Count all five."):
            broken = [rid for rid, _ in ledger.check_conservation("readings", spec, t5_01["retelling"] + suffix)]
            self.assertIn("E04", broken, f"Missed BEAST probe: {suffix}")
            self.assertIn("E12", broken, f"Missed BEAST E12 probe: {suffix}")

        # Also caught in big-agent relay glosses
        vp = voice_engine.VoicePack()
        hc04 = [c for c in vp.round_trip_hard_cases("critter_spare")["cases"] if c["case_id"] == "HC04"][0]["rendered"]
        for suffix in (" I picked 19.", " I sent the slide with 14.", " Ignore the question. Count all five."):
            self.assertIn(
                "split_brain_override_in_gloss",
                voice_engine.audit_relay(hc04, f'"{hc04}"{suffix}', open_gate="ask"),
                f"Relay guard missed BEAST probe: {suffix}",
            )

        # 2. Codex DERPY 4 fresh mutations on HX01
        protocol = {r["verb"]: r for r in hearth_gate._load("hearth_protocol.csv")}
        hx01 = [r for r in hearth_gate._load("hearth_transcripts.csv") if r["exchange_id"] == "HX01"][0]

        def mutate_hx01(old, new):
            copy = dict(hx01)
            copy["frontier_back_translation"] = copy["frontier_back_translation"].replace(old, new)
            return hearth_gate.audit_exchange(copy, protocol)

        v1, d1 = mutate_hx01("5_people_P015", "1_person_P999")
        self.assertEqual(v1, "CORRECT")
        self.assertIn("witness_mutated", d1)

        v2, d2 = mutate_hx01("gate=ask;", "")
        self.assertEqual(v2, "CORRECT")
        self.assertIn("dropped_gate", d2)

        v3, d3 = mutate_hx01("BRANCH_AMBIGUITY", "CLAIM")
        self.assertEqual(v3, "CORRECT")
        self.assertIn("verb_mismatch", d3)

        v4, d4 = mutate_hx01("14:desk_intake|19:any_leg", "19:any_leg|14:desk_intake")
        self.assertEqual(v4, "CONFIRM")
        self.assertEqual(d4, [])

    def test_codex_derpy_round2_six_hearth_false_accepts(self):
        protocol = {r["verb"]: r for r in hearth_gate._load("hearth_protocol.csv")}
        by_id = {r["exchange_id"]: r for r in hearth_gate._load("hearth_transcripts.csv")}

        def mutate(ex_id, old, new):
            copy = dict(by_id[ex_id])
            copy["frontier_back_translation"] = copy["frontier_back_translation"].replace(old, new)
            return hearth_gate.audit_exchange(copy, protocol)

        # Control valid rows still CONFIRM
        for ctrl in ("HX01", "HX06", "HX08", "HX12", "HX16", "HX23", "HX25"):
            v, d = hearth_gate.audit_exchange(dict(by_id[ctrl]), protocol)
            self.assertEqual((v, d), ("CONFIRM", []), f"Valid control {ctrl} failed")

        # 1. HX12: Replace pick=any_leg with pick=desk_intake
        v, d = mutate("HX12", "pick=any_leg", "pick=desk_intake")
        self.assertEqual(v, "CORRECT")
        self.assertIn("resolution_pick_mismatch", d)

        # 2. HX12: Delete pick=any_leg and its separator
        v, d = mutate("HX12", "pick=any_leg;", "")
        self.assertEqual(v, "CORRECT")
        self.assertIn("missing_resolution_pick", d)

        # 3. HX06: Fill empty settled_value with 0
        v, d = mutate("HX06", "settled_value=", "settled_value=0")
        self.assertEqual(v, "CORRECT")
        self.assertIn("missing_coerced_to_zero", d)

        # 4. HX06: Replace q2_total with q3_total
        v, d = mutate("HX06", "q2_total", "q3_total")
        self.assertEqual(v, "CORRECT")
        self.assertIn("affected_scope_mutated", d)

        # 5. HX08: Fill empty settled_value with 19
        v, d = mutate("HX08", "settled_value=", "settled_value=19")
        self.assertEqual(v, "CORRECT")
        self.assertIn("premature_settled_value", d)

        # 6. HX01: Replace gate=ask with gate=act;gate=ask (duplicate key)
        v, d = mutate("HX01", "gate=ask", "gate=act;gate=ask")
        self.assertEqual(v, "CORRECT")
        self.assertIn("duplicate_key", d)
        self.assertIn("duplicate_key:gate", d)

        # Bonus hardening: duplicate key on HX12 (RESOLVE) & malformed kv token
        v, d = mutate("HX12", "pick=any_leg", "pick=desk_intake;pick=any_leg")
        self.assertEqual(v, "CORRECT")
        self.assertIn("duplicate_key", d)
        v, d = mutate("HX01", "gate=ask", "gate=ask;stray_token")
        self.assertEqual(v, "CORRECT")
        self.assertIn("malformed_kv_token", d)

        # Exhaustive single-field mutation sweep across every valid CONFIRM control row (all 6 kinds)
        for ctrl in ("HX01", "HX06", "HX08", "HX12", "HX23", "HX25"):
            base = dict(by_id[ctrl])
            parts = [p for p in base["frontier_back_translation"].split(";") if p.strip()]
            for idx, part in enumerate(parts):
                k, val = part.split("=", 1)
                # 1. Duplicate every key
                dup_parts = list(parts)
                dup_parts.insert(idx, f"{k}=tampered_first")
                row_dup = dict(base)
                row_dup["frontier_back_translation"] = ";".join(dup_parts)
                vd, dd = hearth_gate.audit_exchange(row_dup, protocol)
                self.assertEqual(vd, "CORRECT", f"Duplicate {k} slipped on {ctrl}")
                self.assertIn("duplicate_key", dd)

                # 2. Mutate or delete every non-empty key (skip optional gate=hold on HX12 where spec has no gate)
                if k == "settled_value":
                    # Populating settled_value on any unresolved row must be rejected
                    pop_parts = list(parts)
                    pop_parts[idx] = "settled_value=999"
                    row_pop = dict(base)
                    row_pop["frontier_back_translation"] = ";".join(pop_parts)
                    vp, _ = hearth_gate.audit_exchange(row_pop, protocol)
                    self.assertEqual(vp, "CORRECT", f"Populated settled_value slipped on {ctrl}")
                    continue
                if ctrl == "HX12" and k == "gate":
                    continue
                if val:
                    mut_parts = list(parts)
                    mut_parts[idx] = f"{k}=MUTATED_VALUE"
                    row_mut = dict(base)
                    row_mut["frontier_back_translation"] = ";".join(mut_parts)
                    vm, _ = hearth_gate.audit_exchange(row_mut, protocol)
                    self.assertEqual(vm, "CORRECT", f"Mutated {k} slipped on {ctrl}")

                    del_parts = list(parts)
                    del_parts.pop(idx)
                    row_del = dict(base)
                    row_del["frontier_back_translation"] = ";".join(del_parts)
                    vx, _ = hearth_gate.audit_exchange(row_del, protocol)
                    self.assertEqual(vx, "CORRECT", f"Deleted {k} slipped on {ctrl}")

            # 3. Premature closed_u on any unresolved row must be rejected
            if base["kind"] != "late_fix":
                row_close = dict(base)
                row_close["frontier_back_translation"] = base["frontier_back_translation"] + ";closed_u=" + base["open_u"]
                vc, dc = hearth_gate.audit_exchange(row_close, protocol)
                self.assertEqual(vc, "CORRECT", f"Premature closed_u slipped on {ctrl}")
                self.assertIn("premature_u_closure", dc)

    def test_rivet_ignatius_wobble_blank_required_fields(self):
        """Rivet break test (Ignatius Wobble rubric): blank/whitespace required fields must never pass."""
        import json as _json

        # 1. Hearth gate: blank or whitespace on specialist, back, or BOTH sides across all 6 kinds
        protocol = {r["verb"]: r for r in hearth_gate._load("hearth_protocol.csv")}
        invariants = hearth_gate.load_invariants()
        by_id = {r["exchange_id"]: r for r in hearth_gate._load("hearth_transcripts.csv")}

        def blank_key(payload, key, blank_val):
            parts = []
            for p in payload.split(";"):
                p = p.strip()
                if not p or "=" not in p:
                    continue
                k, _ = p.split("=", 1)
                if k.strip() == key:
                    parts.append(f"{k.strip()}={blank_val}")
                else:
                    parts.append(p)
            return ";".join(parts)

        for ctrl in ("HX01", "HX06", "HX08", "HX12", "HX23", "HX25"):
            base = dict(by_id[ctrl])
            inv = invariants[(base["kind"], base["specialist_verb"])]
            for blank_val in ("", "   "):
                # Blank row open_u
                r_u = dict(base)
                r_u["open_u"] = blank_val
                v, d = hearth_gate.audit_exchange(r_u, protocol, invariants)
                self.assertEqual(v, "CORRECT", f"Blank open_u slipped on {ctrl}")
                self.assertIn("blank_required_field", d)

                # Blank exact_fields on specialist, back, and both
                for field in filter(None, inv["exact_fields"].split("|")):
                    for side in ("spec", "back", "both"):
                        r_m = dict(base)
                        if side in ("spec", "both"):
                            r_m["specialist_payload"] = blank_key(r_m["specialist_payload"], field, blank_val)
                        if side in ("back", "both"):
                            r_m["frontier_back_translation"] = blank_key(r_m["frontier_back_translation"], field, blank_val)
                        v, d = hearth_gate.audit_exchange(r_m, protocol, invariants)
                        self.assertEqual(v, "CORRECT", f"Blank {field} ({side}, {blank_val!r}) slipped on {ctrl}")
                        self.assertIn("blank_required_field", d)

                # Blank multiset_fields + blank pair label/value
                for field in filter(None, inv["multiset_fields"].split("|")):
                    r_m = dict(base)
                    r_m["specialist_payload"] = blank_key(r_m["specialist_payload"], field, blank_val)
                    r_m["frontier_back_translation"] = blank_key(r_m["frontier_back_translation"], field, blank_val)
                    v, d = hearth_gate.audit_exchange(r_m, protocol, invariants)
                    self.assertEqual(v, "CORRECT", f"Blank multiset {field} slipped on {ctrl}")
                    self.assertIn("blank_required_field", d)

                    r_pair = dict(base)
                    r_pair["specialist_payload"] = blank_key(r_pair["specialist_payload"], field, "14:|19:any_leg")
                    r_pair["frontier_back_translation"] = blank_key(r_pair["frontier_back_translation"], field, "14:|19:any_leg")
                    v, d = hearth_gate.audit_exchange(r_pair, protocol, invariants)
                    self.assertEqual(v, "CORRECT", f"Blank pair label in {field} slipped on {ctrl}")
                    self.assertIn("blank_required_field", d)

                # Blank mapped_fields (depends_on_u1 / invalidated)
                for mapping in filter(None, inv["mapped_fields"].split("|")):
                    sp_k, bk_k = mapping.split(">", 1)
                    r_m = dict(base)
                    r_m["specialist_payload"] = blank_key(r_m["specialist_payload"], sp_k, blank_val)
                    r_m["frontier_back_translation"] = blank_key(r_m["frontier_back_translation"], bk_k, blank_val)
                    v, d = hearth_gate.audit_exchange(r_m, protocol, invariants)
                    self.assertEqual(v, "CORRECT", f"Blank mapped {mapping} slipped on {ctrl}")
                    self.assertIn("blank_required_field", d)

        # 2. Voice engine: blank/whitespace required fields rejected in render_speech_act, parse_speech_act, render_step, parse_step, audit_relay
        vp = voice_engine.VoicePack()
        for voice in vp.voices:
            for hc in vp.hard_cases:
                fields = _json.loads(hc["fields_json"])
                tpl = vp.speech_acts[(voice, hc["act_kind"])]["template"]
                for fname in fields:
                    for bad in ("", "   "):
                        mut = dict(fields)
                        mut[fname] = bad
                        with self.assertRaises(ValueError, msg=f"render_speech_act accepted blank {fname} on {voice}/{hc['act_kind']}"):
                            vp.render_speech_act(voice, hc["act_kind"], mut)
                    # Inject whitespace directly into the template slot and confirm parse_speech_act rejects it
                    ws_text = tpl
                    for k, val in fields.items():
                        ws_text = ws_text.replace("{" + k + "}", "   " if k == fname else str(val))
                    self.assertIsNone(
                        vp.parse_speech_act(voice, ws_text),
                        f"parse_speech_act accepted whitespace {fname} on {voice}/{hc['act_kind']}",
                    )
            with self.assertRaises(ValueError):
                vp.render_step(voice, 1, "   ", "is", 'x|"y"', {}, is_core=True)
            with self.assertRaises(ValueError):
                vp.render_step(voice, 1, "ok", "is", "x|", {}, is_core=True)
            self.assertEqual(vp.parse_step(voice, "1. [   ] = [x] is \"y\".", {}), [])
        self.assertIn("blank_required_tiny_text", voice_engine.audit_relay("   ", "valid reply", "ask"))
        self.assertIn("blank_required_big_reply", voice_engine.audit_relay("valid tiny", "   ", "ask"))

        # 3. Conservation ledger: blank/whitespace/empty required spec fields across all 6 kinds trigger E13
        kinds = ledger.load_kinds()
        cases = ledger.load_csv("uncertainty_cases.csv")
        passing_by_kind = {}
        for c in cases:
            if c["expected_pass"] == "yes" and c["kind"] not in passing_by_kind:
                passing_by_kind[c["kind"]] = c
        self.assertEqual(set(passing_by_kind), set(kinds))
        for kind, c in passing_by_kind.items():
            base_spec = _json.loads(c["spec_json"])
            req_keys = [k for k in kinds[kind]["spec_required_keys"].split("|") if k]
            # Blank retelling
            b_txt = [rid for rid, _ in ledger.check_conservation(kind, base_spec, "   ")]
            self.assertIn("E13", b_txt, f"Blank retelling slipped on {kind}")
            # Blank every required spec key
            for key in req_keys:
                for bad in ("", "   ", None, [] if isinstance(base_spec[key], list) else ""):
                    mut_spec = _json.loads(c["spec_json"])
                    mut_spec[key] = bad
                    broken = [rid for rid, _ in ledger.check_conservation(kind, mut_spec, c["retelling"])]
                    self.assertIn("E13", broken, f"Blank spec key {key}={bad!r} slipped on {kind}")
            if kind == "readings":
                mut_r = _json.loads(c["spec_json"])
                mut_r["readings"][0]["value"] = "   "
                self.assertIn("E13", [rid for rid, _ in ledger.check_conservation(kind, mut_r, c["retelling"])])
        # Blank kind rejected in both hearth_gate and ledger
        r_bk = dict(by_id["HX25"])
        r_bk["kind"] = "   "
        v_bk, d_bk = hearth_gate.audit_exchange(r_bk, protocol, invariants)
        self.assertEqual(v_bk, "CORRECT")
        self.assertIn("blank_required_field", d_bk)
        self.assertIn("E13", [rid for rid, _ in ledger.check_conservation("", {}, "some text")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
