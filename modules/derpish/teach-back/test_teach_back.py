#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Unit and cross-language parity tests for C52 High Derpish Teach-Back."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_workbench as bw
import reconstruct as rc
import score_trials as st
import teach_back as tb


class TestC52TeachBack(unittest.TestCase):
    def test_u6_invariants_without_grid(self):
        probs = tb.check_all(run_grids=False)
        self.assertEqual(probs, [], f"unexpected problems: {probs}")

    def test_handcrafted_changed_cases_three_languages(self):
        for cid in ("ledger_transfer", "token_bucket"):
            pkt = rc.load_packet(cid)
            res = rc.verify_packet_parity(pkt)
            self.assertTrue(res["ok"], f"{cid} parity failed: {res['mismatches']}")
            self.assertGreaterEqual(res["n_cases"], 12)

    def test_exhaustive_grid_three_languages(self):
        total = 0
        for cid in ("ledger_transfer", "token_bucket"):
            pkt = rc.load_packet(cid)
            res = rc.verify_grid_parity(pkt)
            self.assertTrue(res["ok"], f"{cid} grid mismatch: {res['mismatches'][:3]}")
            self.assertEqual(res["n_states"], 2592)
            self.assertEqual(res["n_executions"], 7776)
            total += res["n_states"]
            # Ensure rich branch coverage in the exhaustive grid
            self.assertGreaterEqual(len(res["status_counts"]), 5)
            self.assertGreater(res["status_counts"].get("OK", 0), 0)
        self.assertEqual(total, 5184)

    def test_ledger_subtle_traps_strict_type_replay_and_rollback(self):
        pkt = rc.load_packet("ledger_transfer")
        cases = rc.packet_cases_parsed(pkt)
        py = rc.run_python_batch(pkt, cases)
        js = rc.run_js_batch(pkt, cases)
        sql = rc.run_sql_batch(pkt, cases)
        # Bool true rejected identically across all 3 languages
        for res in (py, js, sql):
            self.assertEqual(res["LT-C03"]["status"], "HOLD")
            self.assertEqual(res["LT-C03"]["hold_code"], "HOLD:INVALID_AMOUNT")
            # Replay bypasses freeze and zero balance with zero journal write
            self.assertEqual(res["LT-C08"]["status"], "REPLAY")
            self.assertTrue(res["LT-C08"]["output"]["replayed"])
            self.assertEqual(len(res["LT-C08"]["state"]["journal"]), 1)
            # Daily limit hold rolls back completely (zero partial debit)
            self.assertEqual(res["LT-C11"]["status"], "HOLD")
            self.assertEqual(res["LT-C11"]["hold_code"], "HOLD:LIMIT_EXCEEDED")
            self.assertEqual(res["LT-C11"]["state"]["balances"]["A"], 1000)
            self.assertEqual(res["LT-C11"]["state"]["journal"], [])

    def test_token_bucket_selective_refill_on_deny_and_floor_div(self):
        pkt = rc.load_packet("token_bucket")
        cases = rc.packet_cases_parsed(pkt)
        py = rc.run_python_batch(pkt, cases)
        js = rc.run_js_batch(pkt, cases)
        sql = rc.run_sql_batch(pkt, cases)
        for res in (py, js, sql):
            # TB-C08: refill_on_deny=True advances tokens 500->900 and last_ts 1000->1400
            self.assertEqual(res["TB-C08"]["status"], "HOLD")
            self.assertEqual(res["TB-C08"]["hold_code"], "HOLD:RATE_LIMITED")
            self.assertEqual(res["TB-C08"]["state"]["tokens_milli"], 900)
            self.assertEqual(res["TB-C08"]["state"]["last_ts_ms"], 1400)
            self.assertEqual(res["TB-C08"]["state"]["held_count"], 1)
            # TB-C09: refill_on_deny=False freezes tokens=500 and last_ts=1000 but still audits
            self.assertEqual(res["TB-C09"]["state"]["tokens_milli"], 500)
            self.assertEqual(res["TB-C09"]["state"]["last_ts_ms"], 1000)
            self.assertEqual(res["TB-C09"]["state"]["held_count"], 1)
            self.assertEqual(len(res["TB-C09"]["state"]["audit_log"]), 1)
            # TB-C05: clock regression leaves audit_log empty even with refill_on_deny=True
            self.assertEqual(res["TB-C05"]["hold_code"], "HOLD:CLOCK_REGRESSION")
            self.assertEqual(res["TB-C05"]["state"]["audit_log"], [])

    def test_blind_quiz_rendering_has_no_leaks(self):
        for cid in ("ledger_transfer", "token_bucket"):
            pkt = rc.load_packet(cid)
            for reg in rc.REGISTERS:
                for wl in (False, True):
                    q = rc.render_quiz_packet(pkt, reg, with_learner=wl)
                    self.assertEqual(len(q["steps"]), len(pkt["steps"]))
                    self.assertEqual("learner_package" in q, wl)
                    blob = json.dumps(q)
                    for leak in tb.LEAK_KEYS:
                        self.assertNotIn(leak, blob)
            with self.assertRaises(ValueError):
                rc.render_quiz_packet(pkt, "bogus_register")

    def test_strict_scorer_refuses_bad_rows_and_scores_calibration(self):
        key = st.expected_answer_key(["ledger_transfer", "token_bucket"])
        good_c01 = {
            "trial_id": "t1",
            "register": "high_contract",
            "with_learner": "true",
            "case_id": "LT-C01",
            "pred_status": "OK",
            "pred_hold_code": "",
            "confidence": "high",
            "pred_state_sig": json.dumps(key["LT-C01"]["state_sig"]),
        }
        wrong_ce = {
            "trial_id": "t1",
            "register": "high_verbose",
            "with_learner": "false",
            "case_id": "LT-C08",
            "pred_status": "HOLD",
            "pred_hold_code": "HOLD:ACCOUNT_FROZEN",
            "confidence": "high",
            "pred_state_sig": json.dumps(key["LT-C08"]["state_sig"]),
        }
        wrong_he = {
            "trial_id": "t1",
            "register": "core_only",
            "with_learner": "false",
            "case_id": "TB-C08",
            "pred_status": "HOLD",
            "pred_hold_code": "HOLD:RATE_LIMITED",
            "confidence": "low",
            "pred_state_sig": json.dumps({**key["TB-C08"]["state_sig"], "tokens_milli": 500}),
        }
        scored = st.score_predictions([good_c01, wrong_ce, wrong_he], key)
        by_key = {(s["register"], s["with_learner"]): s for s in scored["summary"]}
        self.assertEqual(by_key[("high_contract", True)]["first_pred_accuracy"], 1.0)
        self.assertEqual(by_key[("high_contract", True)]["confident_errors"], 0)
        self.assertEqual(by_key[("high_verbose", False)]["first_pred_accuracy"], 0.0)
        self.assertEqual(by_key[("high_verbose", False)]["confident_errors"], 1)
        self.assertAlmostEqual(by_key[("high_verbose", False)]["brier_score"], 0.9025, places=4)
        # TB-C08 wrong state_sig must NOT count as exact_ok even though status & hold_code match!
        self.assertEqual(by_key[("core_only", False)]["first_pred_accuracy"], 0.0)
        self.assertEqual(by_key[("core_only", False)]["hedged_errors"], 1)
        self.assertEqual(by_key[("core_only", False)]["confident_errors"], 0)

        # Negative refusal tests
        with self.assertRaises(ValueError):
            st.score_predictions([], key)
        with self.assertRaises(ValueError):
            st.score_predictions([good_c01, dict(good_c01)], key)  # duplicate
        with self.assertRaises(ValueError):
            st.score_predictions([{**good_c01, "confidence": "very_high"}], key)
        with self.assertRaises(ValueError):
            st.score_predictions([{**good_c01, "case_id": "UNKNOWN-99"}], key)
        with self.assertRaises(ValueError):
            st.score_predictions([{**good_c01, "pred_status": "HOLD", "pred_hold_code": ""}], key)
        with self.assertRaises(ValueError):
            st.score_predictions([{**good_c01, "pred_hold_code": "HOLD:EXTRA"}], key)
        with self.assertRaises(ValueError):
            st.score_predictions([{**good_c01, "pred_state_sig": "{bad json"}], key)
        with self.assertRaises(ValueError):
            st.score_predictions(
                [good_c01],
                key,
                expected_cells=[("t1", "high_contract", True)],
                expected_case_ids=["LT-C01", "LT-C02"],
            )

    def test_workbench_html_offline_and_js_valid(self):
        html = bw.render_workbench_html()
        self.assertEqual(bw.check_workbench_html(html), [])
        # Verify negative TB12 external URL detection specifically (not masked by missing tokens)
        bad_url_html = html.replace("</body>", "<script src='https://cdn.example/x.js'></script></body>")
        url_probs = bw.check_workbench_html(bad_url_html)
        self.assertTrue(any("external URL" in p for p in url_probs), f"expected external URL problem, got {url_probs}")
        # Verify embedded <script> parses cleanly in Node.js (syntax check)
        start = html.index("<script>") + len("<script>")
        end = html.rindex("</script>")
        js_body = html[start:end]
        with tempfile.TemporaryDirectory(prefix="tb_wb_") as td:
            p = Path(td) / "wb_check.js"
            p.write_text(js_body, encoding="utf-8", newline="\n")
            proc = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, f"workbench JS syntax error: {proc.stderr}")

    def test_tb07_rollback_invariant_catches_mutated_hold(self):
        import csv
        import shutil

        with tempfile.TemporaryDirectory(prefix="tb_rb_") as td:
            pdir = Path(td) / "packets"
            shutil.copytree(rc.PACKETS_DIR, pdir)
            cases_p = pdir / "ledger_transfer" / "cases.csv"
            with cases_p.open("r", encoding="utf-8", newline="") as f:
                hdr, *rows = list(csv.reader(f))
            after_idx = hdr.index("expected_state_after_json")
            mutated = False
            for row in rows:
                if row[0] == "LT-C11":
                    st_obj = json.loads(row[after_idx])
                    st_obj["balances"]["A"] = 800
                    row[after_idx] = json.dumps(st_obj, separators=(",", ":"))
                    mutated = True
            self.assertTrue(mutated)
            with cases_p.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(hdr)
                w.writerows(rows)
            probs = tb.check_all(run_grids=False, packets_dir=pdir)
            self.assertTrue(any("TB07:ledger_transfer:LT-C11" in p for p in probs), f"expected TB07 failure, got {probs}")

    def test_wave1_archived_predictions_score_strictly(self):
        csv_path = HERE / "rows" / "trials" / "2027-01-02-wave1-predictions.csv"
        rows = st.load_predictions_csv(csv_path)
        self.assertEqual(len(rows), 72)
        key = st.expected_answer_key(["ledger_transfer", "token_bucket"])
        res = st.score_predictions(rows, key, allow_partial=True)
        by_arm = {(s["register"], s["with_learner"]): s for s in res["summary"]}
        self.assertEqual(by_arm[("high_verbose", False)]["confident_errors"], 3)
        self.assertEqual(by_arm[("high_verbose", True)]["confident_errors"], 0)
        self.assertEqual(by_arm[("high_contract", False)]["confident_errors"], 1)
        self.assertEqual(by_arm[("high_contract", True)]["confident_errors"], 0)
        self.assertEqual(by_arm[("core_only", False)]["first_pred_accuracy"], 1.0)

    def test_wave2_complete_manifest_and_archived_packets(self):
        import hashlib
        trials_dir = HERE / "rows" / "trials"
        manifest_path = trials_dir / "2027-01-02-wave2-manifest.csv"
        pred_path = trials_dir / "2027-01-02-wave2-predictions.csv"
        m_rows = rc.read_csv(manifest_path)
        self.assertEqual(len(m_rows), 72)
        # Verify every archived delivered packet matches its SHA-256 in the manifest and has zero leaks
        checked_packets = set()
        for r in m_rows:
            pf = trials_dir / r["packet_file"]
            self.assertTrue(pf.is_file(), f"missing archived packet {pf}")
            if pf not in checked_packets:
                digest = hashlib.sha256(pf.read_bytes()).hexdigest()
                self.assertEqual(digest, r["packet_sha256"])
                txt = pf.read_text(encoding="utf-8")
                for lk in tb.LEAK_KEYS:
                    self.assertNotIn(lk, txt)
                checked_packets.add(pf)
        self.assertEqual(len(checked_packets), 6)

        m_keys = st.load_wave_manifest(manifest_path)
        preds = st.load_predictions_csv(pred_path)
        key = st.expected_answer_key(["ledger_transfer", "token_bucket"])
        res = st.score_predictions(preds, key, expected_keys=m_keys)
        self.assertEqual(res["score_mode"], "complete_wave")
        self.assertTrue(res["complete_wave"])
        self.assertEqual(res["observed_count"], 72)
        self.assertEqual(res["expected_count"], 72)
        self.assertEqual(res["missing_count"], 0)
        self.assertEqual(res["extra_count"], 0)
        by_arm = {(s["register"], s["with_learner"]): s for s in res["summary"]}
        self.assertEqual(by_arm[("core_only", False)]["n_correct"], 8)
        self.assertEqual(by_arm[("core_only", True)]["n_correct"], 10)
        self.assertEqual(by_arm[("high_verbose", False)]["n_correct"], 9)
        self.assertEqual(by_arm[("high_verbose", True)]["n_correct"], 10)
        self.assertEqual(by_arm[("high_contract", False)]["n_correct"], 11)
        self.assertEqual(by_arm[("high_contract", True)]["n_correct"], 11)
        self.assertEqual(tb.main(["score", str(pred_path)]), 0)

    def test_r1_r2_r3_r4_cross_language_contracts_and_two_call_sequence(self):
        lt = rc.load_packet("ledger_transfer")
        tb_pkt = rc.load_packet("token_bucket")
        lt0 = rc.packet_cases_parsed(lt)[0]
        tb0 = rc.packet_cases_parsed(tb_pkt)[0]

        def assert_all3(pkt, case, status, hold_code, expect_changed):
            for lang, fn in (("py", rc.run_python_batch), ("js", rc.run_js_batch), ("sql", rc.run_sql_batch)):
                out = fn(pkt, [case])[case["case_id"]]
                self.assertEqual(out["status"], status, f"{lang} status mismatch")
                self.assertEqual(out["hold_code"], hold_code, f"{lang} hold_code mismatch")
                changed = rc.canonical_json(out["state"]) != rc.canonical_json(case["state_before"])
                self.assertEqual(changed, expect_changed, f"{lang} state mutation mismatch")
            return rc.run_python_batch(pkt, [case])[case["case_id"]]

        # R1: ASCII whitespace (tab, CR, LF, VT, FF) rejected across Python, JS, and SQLite
        for ws_key in ("\t", "\r\n", "\x0b\x0c", " \t "):
            c_ws = copy.deepcopy(lt0)
            c_ws["input"]["idempotency_key"] = ws_key
            assert_all3(lt, c_ws, "HOLD", "HOLD:MISSING_KEY", False)

        # R2: integral float 250.0 rejected at ingress across Python, JS, and SQLite
        c_f250 = copy.deepcopy(lt0)
        c_f250["input"]["amount_cents"] = 250.0
        assert_all3(lt, c_f250, "HOLD", "HOLD:INVALID_AMOUNT", False)

        # Direct JS run() call (without JSON ingress) must still reject fractional floats via Number.isSafeInteger
        js_src = rc.emit_js(lt)
        direct_case = copy.deepcopy(lt0)
        direct_case["input"]["amount_cents"] = 100.5
        probe_js = (
            js_src
            + "\nconst res = run("
            + json.dumps(direct_case["state_before"])
            + ", "
            + json.dumps(direct_case["input"])
            + ");\nprocess.stdout.write(JSON.stringify(res));\n"
        )
        proc = subprocess.run(["node", "-e", probe_js], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        direct_res = json.loads(proc.stdout)
        self.assertEqual(direct_res["status"], "HOLD")
        self.assertEqual(direct_res["hold_code"], "HOLD:INVALID_AMOUNT")

        # R4: integral float 800.0 rejected at ingress across Python, JS, and SQLite
        c_f800 = copy.deepcopy(tb0)
        c_f800["input"]["cost_milli"] = 800.0
        assert_all3(tb_pkt, c_f800, "HOLD", "HOLD:INVALID_COST", False)

        # R3: two-call sequential transfer from A|B -> C then reuse key for A -> B|C
        setup = copy.deepcopy(lt0)
        setup["state_before"]["balances"].update({"A|B": 1000, "B|C": 400, "C": 400})
        setup["state_before"]["daily_spent"].update({"A|B": 0, "B|C": 0, "C": 0})
        setup["input"].update(from_acct="A|B", to_acct="C")
        s_py = rc.run_python_batch(lt, [setup])[setup["case_id"]]["state"]
        s_js = rc.run_js_batch(lt, [setup])[setup["case_id"]]["state"]
        s_sql = rc.run_sql_batch(lt, [setup])[setup["case_id"]]["state"]
        self.assertEqual(rc.canonical_json(s_py), rc.canonical_json(s_js))
        self.assertEqual(rc.canonical_json(s_py), rc.canonical_json(s_sql))
        self.assertEqual(len(s_py["journal"]), 1)

        # Identical retry of A|B -> C replays without writes
        retry = copy.deepcopy(setup)
        retry["state_before"] = s_py
        assert_all3(lt, retry, "REPLAY", "", False)

        # Pipe-shifted A -> B|C conflicts without writes
        conflict = copy.deepcopy(setup)
        conflict["state_before"] = s_py
        conflict["input"].update(from_acct="A", to_acct="B|C")
        assert_all3(lt, conflict, "HOLD", "HOLD:IDEMPOTENCY_CONFLICT", False)

    def test_r7_sql_decoded_map_keys_roundtrip_replay_and_conflict(self):
        import re

        lt = rc.load_packet("ledger_transfer")
        lt0 = rc.packet_cases_parsed(lt)[0]

        # Static SQLite 3.40.1+ portability guard: emitted SQL must never interpolate
        # data keys into SQLite JSON path labels (e.g. '$.receipts."' || ...).
        sql_src = rc.emit_sql(lt)
        self.assertIsNone(
            re.search(r"'\$\.[a-z_]+\.\"'", sql_src),
            "R7 regression: emit_sql must not construct quoted JSON paths from data keys",
        )
        for map_name in ("balances", "daily_spent", "receipts"):
            self.assertIn(f"json_each(cur_state, '$.{map_name}')", sql_src)
        self.assertIn("json_group_object(", sql_src)

        # 1) Special idempotency keys (exact Codex R7 probes + edge cases):
        #    run each target separately, feed its own returned state back as state_before,
        #    require exact first receipt key, unchanged REPLAY, and unchanged CONFLICT.
        special_keys = [
            "a.b",
            'a"b',
            "a\\b",
            "a\nb",
            "a\rb",
            "a\tb",
            'a\\"b',
            "a'b",
            "$.receipts[0]",
            "café-🚀",
        ]
        runners = (
            ("py", rc.run_python_batch),
            ("js", rc.run_js_batch),
            ("sql", rc.run_sql_batch),
        )
        for key in special_keys:
            c1 = copy.deepcopy(lt0)
            c1["case_id"] = "R7-FIRST"
            c1["input"]["idempotency_key"] = key
            first_states = {}
            for lang, fn in runners:
                r1 = fn(lt, [c1])["R7-FIRST"]
                self.assertEqual(r1["status"], "OK", f"{lang} key={key!r} first status")
                self.assertEqual(r1["hold_code"], "", f"{lang} key={key!r} first hold_code")
                self.assertEqual(r1["state"]["balances"]["A"], 750, f"{lang} key={key!r} first bal A")
                self.assertEqual(len(r1["state"]["journal"]), 1, f"{lang} key={key!r} first journal")
                self.assertEqual(
                    list(r1["state"]["receipts"].keys()),
                    [key],
                    f"{lang} key={key!r} receipt keys must match exact decoded key",
                )
                first_states[lang] = r1["state"]

                # Exact retry using this target's own returned state
                c2 = copy.deepcopy(c1)
                c2["case_id"] = "R7-RETRY"
                c2["state_before"] = copy.deepcopy(r1["state"])
                r2 = fn(lt, [c2])["R7-RETRY"]
                self.assertEqual(r2["status"], "REPLAY", f"{lang} key={key!r} retry must REPLAY")
                self.assertEqual(r2["hold_code"], "", f"{lang} key={key!r} retry hold_code")
                self.assertTrue(r2["output"]["replayed"], f"{lang} key={key!r} retry replayed flag")
                self.assertEqual(r2["state"]["balances"]["A"], 750, f"{lang} key={key!r} retry no double-debit")
                self.assertEqual(len(r2["state"]["journal"]), 1, f"{lang} key={key!r} retry journal unchanged")
                self.assertEqual(
                    rc.canonical_json(r2["state"]),
                    rc.canonical_json(r1["state"]),
                    f"{lang} key={key!r} retry state must be unchanged",
                )

                # Changed-amount conflict using this target's own returned state
                c3 = copy.deepcopy(c1)
                c3["case_id"] = "R7-CONFLICT"
                c3["state_before"] = copy.deepcopy(r1["state"])
                c3["input"]["amount_cents"] = 251
                r3 = fn(lt, [c3])["R7-CONFLICT"]
                self.assertEqual(r3["status"], "HOLD", f"{lang} key={key!r} conflict must HOLD")
                self.assertEqual(
                    r3["hold_code"],
                    "HOLD:IDEMPOTENCY_CONFLICT",
                    f"{lang} key={key!r} conflict hold_code",
                )
                self.assertEqual(r3["state"]["balances"]["A"], 750, f"{lang} key={key!r} conflict no double-debit")
                self.assertEqual(len(r3["state"]["journal"]), 1, f"{lang} key={key!r} conflict journal unchanged")
                self.assertEqual(
                    rc.canonical_json(r3["state"]),
                    rc.canonical_json(r1["state"]),
                    f"{lang} key={key!r} conflict state must be unchanged",
                )

            self.assertEqual(rc.canonical_json(first_states["py"]), rc.canonical_json(first_states["js"]))
            self.assertEqual(rc.canonical_json(first_states["py"]), rc.canonical_json(first_states["sql"]))

        # 2) Special account names (from_acct, to_acct in balances, daily_spent, frozen, receipts)
        acct_pairs = [
            ('a"b', "b\\c", 'k"1'),
            ("a\\b", "c\nd", "k\\2"),
            ("a\nb", 'x\\"y', "k\n3"),
        ]
        for src_acct, dst_acct, rkey in acct_pairs:
            ca1 = copy.deepcopy(lt0)
            ca1["case_id"] = "R7-ACCT-1"
            ca1["state_before"] = {
                "balances": {src_acct: 1000, dst_acct: 400},
                "frozen": [],
                "daily_spent": {src_acct: 100, dst_acct: 0},
                "receipts": {},
                "journal": [],
            }
            ca1["input"].update(from_acct=src_acct, to_acct=dst_acct, idempotency_key=rkey, amount_cents=250)
            per_lang_a1 = {}
            for lang, fn in runners:
                ra1 = fn(lt, [ca1])["R7-ACCT-1"]
                self.assertEqual(ra1["status"], "OK", f"{lang} acct pair {(src_acct, dst_acct)!r}")
                self.assertEqual(ra1["state"]["balances"][src_acct], 750)
                self.assertEqual(ra1["state"]["balances"][dst_acct], 650)
                self.assertEqual(ra1["state"]["daily_spent"][src_acct], 350)
                self.assertEqual(ra1["output"]["from_balance"], 750)
                self.assertEqual(ra1["output"]["to_balance"], 650)
                self.assertEqual(list(ra1["state"]["receipts"].keys()), [rkey])
                per_lang_a1[lang] = ra1

                # Exact retry with special account names + special key
                ca2 = copy.deepcopy(ca1)
                ca2["case_id"] = "R7-ACCT-RETRY"
                ca2["state_before"] = copy.deepcopy(ra1["state"])
                ra2 = fn(lt, [ca2])["R7-ACCT-RETRY"]
                self.assertEqual(ra2["status"], "REPLAY")
                self.assertEqual(ra2["output"]["from_balance"], 750)
                self.assertEqual(ra2["output"]["to_balance"], 650)
                self.assertEqual(rc.canonical_json(ra2["state"]), rc.canonical_json(ra1["state"]))

                # Changed amount conflict with special account names + special key
                ca3 = copy.deepcopy(ca1)
                ca3["case_id"] = "R7-ACCT-CONFLICT"
                ca3["state_before"] = copy.deepcopy(ra1["state"])
                ca3["input"]["amount_cents"] = 300
                ra3 = fn(lt, [ca3])["R7-ACCT-CONFLICT"]
                self.assertEqual(ra3["status"], "HOLD")
                self.assertEqual(ra3["hold_code"], "HOLD:IDEMPOTENCY_CONFLICT")
                self.assertEqual(rc.canonical_json(ra3["state"]), rc.canonical_json(ra1["state"]))

            self.assertEqual(rc.canonical_json(per_lang_a1["py"]), rc.canonical_json(per_lang_a1["js"]))
            self.assertEqual(rc.canonical_json(per_lang_a1["py"]), rc.canonical_json(per_lang_a1["sql"]))

            # Frozen special account name holds cleanly across all 3 targets
            cf = copy.deepcopy(ca1)
            cf["case_id"] = "R7-ACCT-FROZEN"
            cf["state_before"]["frozen"] = [src_acct]
            for lang, fn in runners:
                rf = fn(lt, [cf])["R7-ACCT-FROZEN"]
                self.assertEqual(rf["status"], "HOLD", f"{lang} frozen {src_acct!r}")
                self.assertEqual(rf["hold_code"], "HOLD:ACCOUNT_FROZEN")
                self.assertEqual(rc.canonical_json(rf["state"]), rc.canonical_json(cf["state_before"]))

            # Unknown special account name holds cleanly across all 3 targets
            cu = copy.deepcopy(ca1)
            cu["case_id"] = "R7-ACCT-UNK"
            cu["input"]["to_acct"] = dst_acct + '"\n\\missing'
            for lang, fn in runners:
                ru = fn(lt, [cu])["R7-ACCT-UNK"]
                self.assertEqual(ru["status"], "HOLD", f"{lang} unknown acct")
                self.assertEqual(ru["hold_code"], "HOLD:UNKNOWN_ACCOUNT")
                self.assertEqual(rc.canonical_json(ru["state"]), rc.canonical_json(cu["state_before"]))

        # 3) Multi-key sequential accumulation (quotes, backslash, newline coexisting in receipts)
        chain_keys = ['a"b', "a\\b", "a\nb"]
        for lang, fn in runners:
            st_cur = copy.deepcopy(lt0["state_before"])
            for idx_k, ck in enumerate(chain_keys, start=1):
                step_case = copy.deepcopy(lt0)
                step_case["case_id"] = f"R7-CHAIN-{idx_k}"
                step_case["state_before"] = copy.deepcopy(st_cur)
                step_case["input"]["idempotency_key"] = ck
                step_case["input"]["amount_cents"] = 100
                res_step = fn(lt, [step_case])[step_case["case_id"]]
                self.assertEqual(res_step["status"], "OK", f"{lang} chain {ck!r}")
                st_cur = res_step["state"]
            self.assertEqual(sorted(st_cur["receipts"].keys()), sorted(chain_keys))
            self.assertEqual(st_cur["balances"]["A"], 700)
            self.assertEqual(len(st_cur["journal"]), 3)
            # Every accumulated key must REPLAY on identical retry and HOLD on changed amount
            for ck in chain_keys:
                c_rep = copy.deepcopy(lt0)
                c_rep["case_id"] = "R7-CHAIN-REP"
                c_rep["state_before"] = copy.deepcopy(st_cur)
                c_rep["input"]["idempotency_key"] = ck
                c_rep["input"]["amount_cents"] = 100
                r_rep = fn(lt, [c_rep])["R7-CHAIN-REP"]
                self.assertEqual(r_rep["status"], "REPLAY", f"{lang} chain replay {ck!r}")
                self.assertEqual(rc.canonical_json(r_rep["state"]), rc.canonical_json(st_cur))

                c_cnf = copy.deepcopy(lt0)
                c_cnf["case_id"] = "R7-CHAIN-CNF"
                c_cnf["state_before"] = copy.deepcopy(st_cur)
                c_cnf["input"]["idempotency_key"] = ck
                c_cnf["input"]["amount_cents"] = 101
                r_cnf = fn(lt, [c_cnf])["R7-CHAIN-CNF"]
                self.assertEqual(r_cnf["status"], "HOLD", f"{lang} chain conflict {ck!r}")
                self.assertEqual(r_cnf["hold_code"], "HOLD:IDEMPOTENCY_CONFLICT")
                self.assertEqual(rc.canonical_json(r_cnf["state"]), rc.canonical_json(st_cur))

        # 4) Raw Unicode-escaped JSON key (\u0022) in SQLite state_before matches decoded a"b without duplicates
        import sqlite3

        raw_state_json = (
            '{"balances":{"a\\u0022b":1000,"B":400},"frozen":[],'
            '"daily_spent":{"a\\u0022b":100,"B":0},"receipts":{'
            '"k\\u00220":{"request":{"from_acct":"a\\u0022b","to_acct":"B","amount_cents":50},'
            '"status":"COMMITTED","out_cents":50}},"journal":[]}'
        )
        con = sqlite3.connect(":memory:")
        try:
            con.execute("CREATE TABLE _tb_cases (case_id TEXT PRIMARY KEY, state_json TEXT, inp_json TEXT)")
            con.executemany(
                "INSERT INTO _tb_cases (case_id, state_json, inp_json) VALUES (?, ?, ?)",
                [
                    ("U1-OK", raw_state_json, json.dumps({"from_acct": 'a"b', "to_acct": "B", "amount_cents": 250, "idempotency_key": 'k"1', "daily_limit_cents": 1000})),
                    ("U2-REP", raw_state_json, json.dumps({"from_acct": 'a"b', "to_acct": "B", "amount_cents": 50, "idempotency_key": 'k"0', "daily_limit_cents": 1000})),
                    ("U3-CNF", raw_state_json, json.dumps({"from_acct": 'a"b', "to_acct": "B", "amount_cents": 51, "idempotency_key": 'k"0', "daily_limit_cents": 1000})),
                ],
            )
            u_rows = {cid: (st_s, hc_s, json.loads(out_s), st_raw) for cid, st_s, hc_s, out_s, st_raw in con.execute(sql_src).fetchall()}
        finally:
            con.close()
        self.assertEqual(u_rows["U1-OK"][0], "OK")
        self.assertEqual(json.loads(u_rows["U1-OK"][3])["balances"], {'a"b': 750, "B": 650})
        self.assertEqual(u_rows["U1-OK"][3].count("1000"), 0, "old \\u0022 key must be replaced, not duplicated")
        self.assertEqual(u_rows["U2-REP"][0], "REPLAY")
        self.assertEqual(u_rows["U3-CNF"][0], "HOLD")
        self.assertEqual(u_rows["U3-CNF"][1], "HOLD:IDEMPOTENCY_CONFLICT")

        # 5) TB15 negative check: dynamic quoted JSON path interpolation must be flagged
        #    specifically (not masked by missing json_group_object/json_object tokens)
        bad_sql = sql_src + "\n-- bad: '$.receipts.\"' || k || '\"'"
        tb15_probs = tb.check_sql_map_keys(bad_sql, "ledger_transfer", {"write_receipt"})
        self.assertTrue(
            any("interpolates data keys" in p for p in tb15_probs),
            f"expected TB15 dynamic path failure, got {tb15_probs}",
        )

    def test_r7_nul_domain_two_step_witness_and_literal_backslash_u_control(self):
        import sqlite3

        lt = rc.load_packet("ledger_transfer")
        lt0 = rc.packet_cases_parsed(lt)[0]
        runners = (
            ("py", rc.run_python_batch),
            ("js", rc.run_js_batch),
            ("sql", rc.run_sql_batch),
        )

        # 1) Codex's exact two-step embedded-NUL witness:
        #    Start with LT-C01 in each runner, set idempotency_key to "a\u0000b",
        #    carry returned state into state_before, change only key to "a\u0000c".
        #    Under explicit shared text_nul_policy (forbid_embedded_nul_u0000 before lossy decode),
        #    BOTH steps HOLD:MISSING_KEY identically across Python, JS, and SQLite 3.40.1+
        #    with zero state mutation (no silent truncation to "a", no false REPLAY).
        for lang, fn in runners:
            c1 = copy.deepcopy(lt0)
            c1["case_id"] = "NUL-STEP1"
            c1["input"]["idempotency_key"] = "a\x00b"
            r1 = fn(lt, [c1])["NUL-STEP1"]
            self.assertEqual(r1["status"], "HOLD", f"{lang} step1 status")
            self.assertEqual(r1["hold_code"], "HOLD:MISSING_KEY", f"{lang} step1 hold_code")
            self.assertEqual(r1["state"]["balances"]["A"], 1000, f"{lang} step1 A unchanged")
            self.assertEqual(r1["state"]["receipts"], {}, f"{lang} step1 receipts empty")
            self.assertEqual(r1["state"]["journal"], [], f"{lang} step1 journal empty")
            self.assertEqual(rc.canonical_json(r1["state"]), rc.canonical_json(lt0["state_before"]))

            c2 = copy.deepcopy(lt0)
            c2["case_id"] = "NUL-STEP2"
            c2["state_before"] = copy.deepcopy(r1["state"])
            c2["input"]["idempotency_key"] = "a\x00c"
            r2 = fn(lt, [c2])["NUL-STEP2"]
            self.assertEqual(r2["status"], "HOLD", f"{lang} step2 status")
            self.assertEqual(r2["hold_code"], "HOLD:MISSING_KEY", f"{lang} step2 hold_code")
            self.assertEqual(r2["state"]["balances"]["A"], 1000, f"{lang} step2 A unchanged")
            self.assertEqual(r2["state"]["receipts"], {}, f"{lang} step2 receipts empty")
            self.assertEqual(r2["state"]["journal"], [], f"{lang} step2 journal empty")
            self.assertEqual(rc.canonical_json(r2["state"]), rc.canonical_json(lt0["state_before"]))

        # 2) Literal backslash-u control ("a\\u0000b" then "a\\u0000c"):
        #    Eight-character literal strings containing \u0000 MUST NOT be rejected;
        #    both transfers commit cleanly, preserve distinct receipts, replay on retry,
        #    and conflict on changed amount across Python, JS, and SQLite 3.40.1+.
        lit_b = "a\\u0000b"
        lit_c = "a\\u0000c"
        self.assertEqual(len(lit_b), 8)
        self.assertNotIn("\x00", lit_b)
        per_lang_lit2 = {}
        for lang, fn in runners:
            c1 = copy.deepcopy(lt0)
            c1["case_id"] = "LIT-STEP1"
            c1["input"]["idempotency_key"] = lit_b
            r1 = fn(lt, [c1])["LIT-STEP1"]
            self.assertEqual(r1["status"], "OK", f"{lang} literal step1 must commit")
            self.assertEqual(r1["state"]["balances"]["A"], 750)
            self.assertEqual(list(r1["state"]["receipts"].keys()), [lit_b])
            self.assertEqual(len(r1["state"]["journal"]), 1)

            c2 = copy.deepcopy(lt0)
            c2["case_id"] = "LIT-STEP2"
            c2["state_before"] = copy.deepcopy(r1["state"])
            c2["input"]["idempotency_key"] = lit_c
            r2 = fn(lt, [c2])["LIT-STEP2"]
            self.assertEqual(r2["status"], "OK", f"{lang} literal step2 must commit")
            self.assertEqual(r2["state"]["balances"]["A"], 500)
            self.assertEqual(sorted(r2["state"]["receipts"].keys()), [lit_b, lit_c])
            self.assertEqual(len(r2["state"]["journal"]), 2)
            per_lang_lit2[lang] = r2["state"]

            # Retry first literal key -> REPLAY with zero writes
            c3 = copy.deepcopy(lt0)
            c3["case_id"] = "LIT-REPLAY"
            c3["state_before"] = copy.deepcopy(r2["state"])
            c3["input"]["idempotency_key"] = lit_b
            r3 = fn(lt, [c3])["LIT-REPLAY"]
            self.assertEqual(r3["status"], "REPLAY", f"{lang} literal replay")
            self.assertEqual(rc.canonical_json(r3["state"]), rc.canonical_json(r2["state"]))

            # Conflict second literal key -> HOLD:IDEMPOTENCY_CONFLICT with zero writes
            c4 = copy.deepcopy(lt0)
            c4["case_id"] = "LIT-CONFLICT"
            c4["state_before"] = copy.deepcopy(r2["state"])
            c4["input"]["idempotency_key"] = lit_c
            c4["input"]["amount_cents"] = 251
            r4 = fn(lt, [c4])["LIT-CONFLICT"]
            self.assertEqual(r4["status"], "HOLD", f"{lang} literal conflict")
            self.assertEqual(r4["hold_code"], "HOLD:IDEMPOTENCY_CONFLICT")
            self.assertEqual(rc.canonical_json(r4["state"]), rc.canonical_json(r2["state"]))

        self.assertEqual(rc.canonical_json(per_lang_lit2["py"]), rc.canonical_json(per_lang_lit2["js"]))
        self.assertEqual(rc.canonical_json(per_lang_lit2["py"]), rc.canonical_json(per_lang_lit2["sql"]))

        # 3) Odd/even backslash parity and quote + NUL edge cases
        parity_cases = [
            ("a\\\x00b", "HOLD", "HOLD:MISSING_KEY"),
            ("a\\\\u0000b", "OK", ""),
            ("a\\\\\x00b", "HOLD", "HOLD:MISSING_KEY"),
            ('a"\x00b', "HOLD", "HOLD:MISSING_KEY"),
            ('a"\\u0000b', "OK", ""),
            ("\x00", "HOLD", "HOLD:MISSING_KEY"),
            (" \x00 ", "HOLD", "HOLD:MISSING_KEY"),
        ]
        for key_val, exp_st, exp_hc in parity_cases:
            cp = copy.deepcopy(lt0)
            cp["case_id"] = "PARITY"
            cp["input"]["idempotency_key"] = key_val
            for lang, fn in runners:
                rp = fn(lt, [cp])["PARITY"]
                self.assertEqual(rp["status"], exp_st, f"{lang} key={key_val!r} status")
                self.assertEqual(rp["hold_code"], exp_hc, f"{lang} key={key_val!r} hold_code")
                if exp_st == "OK":
                    self.assertEqual(list(rp["state"]["receipts"].keys()), [key_val])
                else:
                    self.assertEqual(rc.canonical_json(rp["state"]), rc.canonical_json(lt0["state_before"]))

        # 4) Account-key NUL guards (LT04/LT05/LT06) + cross-field isolation
        acct_cases = [
            # NUL in from_acct must NOT truncate to "A"
            ("A\x00x", "B", "k-a1", "HOLD", "HOLD:UNKNOWN_ACCOUNT"),
            # Distinct NUL accounts must NOT collide into HOLD:SELF_TRANSFER on SQLite 3.40.1
            ("A\x00x", "A\x00y", "k-a2", "HOLD", "HOLD:UNKNOWN_ACCOUNT"),
            # Identical NUL accounts still trigger HOLD:SELF_TRANSFER at LT04
            ("A\x00x", "A\x00x", "k-a3", "HOLD", "HOLD:SELF_TRANSFER"),
            # Cross-field isolation: literal backslash-u key passes LT01; NUL from_acct holds LT05
            ("A\x00x", "B", "a\\u0000b", "HOLD", "HOLD:UNKNOWN_ACCOUNT"),
            # NUL in to_acct must NOT truncate to "B"
            ("A", "B\x00y", "k-a5", "HOLD", "HOLD:UNKNOWN_ACCOUNT"),
        ]
        for fa, ta, ik, exp_st, exp_hc in acct_cases:
            ca = copy.deepcopy(lt0)
            ca["case_id"] = "ACCT-NUL"
            ca["input"].update(from_acct=fa, to_acct=ta, idempotency_key=ik)
            for lang, fn in runners:
                ra = fn(lt, [ca])["ACCT-NUL"]
                self.assertEqual(ra["status"], exp_st, f"{lang} ({fa!r},{ta!r},{ik!r}) status")
                self.assertEqual(ra["hold_code"], exp_hc, f"{lang} ({fa!r},{ta!r},{ik!r}) hold_code")
                self.assertEqual(rc.canonical_json(ra["state"]), rc.canonical_json(lt0["state_before"]))

        # 5) Literal backslash-u account names present in balances commit and replay cleanly
        ca_ok = copy.deepcopy(lt0)
        ca_ok["case_id"] = "ACCT-LIT"
        ca_ok["state_before"] = {
            "balances": {"A\\u0000x": 1000, "B\\u0000y": 400},
            "frozen": [],
            "daily_spent": {"A\\u0000x": 0, "B\\u0000y": 0},
            "receipts": {},
            "journal": [],
        }
        ca_ok["input"].update(from_acct="A\\u0000x", to_acct="B\\u0000y", idempotency_key="k\\u0000z")
        for lang, fn in runners:
            ra_ok = fn(lt, [ca_ok])["ACCT-LIT"]
            self.assertEqual(ra_ok["status"], "OK", f"{lang} literal acct OK")
            self.assertEqual(ra_ok["state"]["balances"]["A\\u0000x"], 750)
            self.assertEqual(ra_ok["state"]["balances"]["B\\u0000y"], 650)

        # 6) Raw JSON \u005c escape controls directly in SQLite (including Codex's raw0/raw1/raw2 LT04 witness):
        #    - "a\u005cu0000b" decodes to literal "a\u0000b" (OK) while
        #      "a\u005c\u0000b" decodes to "a\" + NUL + "b" (HOLD:MISSING_KEY).
        #    - Mixed-escape identical NUL accounts raw1 ("A\u005c\u0000" vs "A\\\u0000") and controls
        #      raw0 ("A\\\u0000" vs "A\\\u0000") and raw2 ("A\u005c\u0000" vs "A\u005c\u0000") all decode
        #      to identical objects and MUST return HOLD:SELF_TRANSFER with unchanged state.
        sql_src = rc.emit_sql(lt)
        base_state_raw = json.dumps(lt0["state_before"])
        lit_acct_state_raw = json.dumps(
            {
                "balances": {"A\\u0000": 1000, "B\\u0000": 400},
                "frozen": [],
                "daily_spent": {"A\\u0000": 0, "B\\u0000": 0},
                "receipts": {},
                "journal": [],
            }
        )
        raw0_json = '{"from_acct": "A\\\\\\u0000", "to_acct": "A\\\\\\u0000", "amount_cents": 250, "idempotency_key": "k", "daily_limit_cents": 1000}'
        raw1_json = '{"from_acct": "A\\u005c\\u0000", "to_acct": "A\\\\\\u0000", "amount_cents": 250, "idempotency_key": "k", "daily_limit_cents": 1000}'
        raw2_json = '{"from_acct": "A\\u005c\\u0000", "to_acct": "A\\u005c\\u0000", "amount_cents": 250, "idempotency_key": "k", "daily_limit_cents": 1000}'
        self.assertEqual(json.loads(raw0_json), json.loads(raw1_json))
        self.assertEqual(json.loads(raw1_json), json.loads(raw2_json))
        self.assertEqual(json.loads(raw1_json)["from_acct"], "A\\\x00")

        direct_raw_cases = [
            ("U5C-LIT", base_state_raw, '{"from_acct":"A","to_acct":"B","amount_cents":250,"idempotency_key":"a\\u005cu0000b","daily_limit_cents":1000}'),
            ("U5C-NUL", base_state_raw, '{"from_acct":"A","to_acct":"B","amount_cents":250,"idempotency_key":"a\\u005c\\u0000b","daily_limit_cents":1000}'),
            ("RAW0", base_state_raw, raw0_json),
            ("RAW1", base_state_raw, raw1_json),
            ("RAW2", base_state_raw, raw2_json),
            ("RAW1-REV", base_state_raw, '{"from_acct":"A\\\\\\u0000","to_acct":"A\\u005c\\u0000","amount_cents":250,"idempotency_key":"k","daily_limit_cents":1000}'),
            ("RAW1-UPPER", base_state_raw, '{"from_acct":"A\\u005C\\u0000","to_acct":"A\\\\\\u0000","amount_cents":250,"idempotency_key":"k","daily_limit_cents":1000}'),
            ("RAW-HEX-OTHER", base_state_raw, '{"from_acct":"\\u0041\\u005c\\u0000x","to_acct":"A\\\\\\u0000x","amount_cents":250,"idempotency_key":"k","daily_limit_cents":1000}'),
            ("RAW-DOUBLE-BS", base_state_raw, '{"from_acct":"A\\u005c\\\\\\u0000","to_acct":"A\\\\\\\\\\u0000","amount_cents":250,"idempotency_key":"k","daily_limit_cents":1000}'),
            ("RAW-DIFF-NUL", base_state_raw, '{"from_acct":"A\\u005c\\u0000x","to_acct":"A\\\\\\u0000y","amount_cents":250,"idempotency_key":"k","daily_limit_cents":1000}'),
            ("RAW-SOH-NEQ", base_state_raw, '{"from_acct":"A\\u0001\\u0000","to_acct":"A\\u0000\\u0001","amount_cents":250,"idempotency_key":"k","daily_limit_cents":1000}'),
            ("RAW-STX-NEQ", base_state_raw, '{"from_acct":"A\\u0002\\u0000","to_acct":"A\\u0000\\u0002","amount_cents":250,"idempotency_key":"k","daily_limit_cents":1000}'),
            ("RAW-NUL-VS-LIT", base_state_raw, '{"from_acct":"A\\u005c\\u0000","to_acct":"A\\\\u0000","amount_cents":250,"idempotency_key":"k","daily_limit_cents":1000}'),
            ("RAW-LIT-EQ", base_state_raw, '{"from_acct":"A\\u005cu0000","to_acct":"A\\\\u0000","amount_cents":250,"idempotency_key":"k","daily_limit_cents":1000}'),
            ("RAW-LIT-COMMIT", lit_acct_state_raw, '{"from_acct":"A\\u005cu0000","to_acct":"B\\\\u0000","amount_cents":250,"idempotency_key":"a\\u005cu0000b","daily_limit_cents":1000}'),
        ]
        con = sqlite3.connect(":memory:")
        try:
            con.execute("CREATE TABLE _tb_cases (case_id TEXT PRIMARY KEY, state_json TEXT, inp_json TEXT)")
            con.executemany(
                "INSERT INTO _tb_cases (case_id, state_json, inp_json) VALUES (?, ?, ?)",
                direct_raw_cases,
            )
            u5c_rows = {cid: (st_s, hc_s, json.loads(st_raw)) for cid, st_s, hc_s, _out, st_raw in con.execute(sql_src).fetchall()}
        finally:
            con.close()
        self.assertEqual(u5c_rows["U5C-LIT"][0], "OK")
        self.assertEqual(list(u5c_rows["U5C-LIT"][2]["receipts"].keys()), ["a\\u0000b"])
        self.assertEqual(u5c_rows["U5C-NUL"][0], "HOLD")
        self.assertEqual(u5c_rows["U5C-NUL"][1], "HOLD:MISSING_KEY")
        for self_cid in ("RAW0", "RAW1", "RAW2", "RAW1-REV", "RAW1-UPPER", "RAW-HEX-OTHER", "RAW-DOUBLE-BS", "RAW-LIT-EQ"):
            self.assertEqual(u5c_rows[self_cid][0], "HOLD", f"{self_cid} status")
            self.assertEqual(u5c_rows[self_cid][1], "HOLD:SELF_TRANSFER", f"{self_cid} hold_code")
            self.assertEqual(rc.canonical_json(u5c_rows[self_cid][2]), rc.canonical_json(lt0["state_before"]))
        for unk_cid in ("RAW-DIFF-NUL", "RAW-SOH-NEQ", "RAW-STX-NEQ", "RAW-NUL-VS-LIT"):
            self.assertEqual(u5c_rows[unk_cid][0], "HOLD", f"{unk_cid} status")
            self.assertEqual(u5c_rows[unk_cid][1], "HOLD:UNKNOWN_ACCOUNT", f"{unk_cid} hold_code")
            self.assertEqual(rc.canonical_json(u5c_rows[unk_cid][2]), rc.canonical_json(lt0["state_before"]))
        self.assertEqual(u5c_rows["RAW-LIT-COMMIT"][0], "OK")
        self.assertEqual(u5c_rows["RAW-LIT-COMMIT"][2]["balances"]["A\\u0000"], 750)
        self.assertEqual(u5c_rows["RAW-LIT-COMMIT"][2]["balances"]["B\\u0000"], 650)
        self.assertEqual(list(u5c_rows["RAW-LIT-COMMIT"][2]["receipts"].keys()), ["a\\u0000b"])

        # Follow-up direct SQL replay using alternate escape spelling ("a\\u0000b" vs stored "a\u005cu0000b")
        con = sqlite3.connect(":memory:")
        try:
            con.execute("CREATE TABLE _tb_cases (case_id TEXT PRIMARY KEY, state_json TEXT, inp_json TEXT)")
            con.execute(
                "INSERT INTO _tb_cases (case_id, state_json, inp_json) VALUES (?, ?, ?)",
                (
                    "RAW-LIT-REPLAY",
                    json.dumps(u5c_rows["RAW-LIT-COMMIT"][2]),
                    '{"from_acct":"A\\\\u0000","to_acct":"B\\u005cu0000","amount_cents":250,"idempotency_key":"a\\\\u0000b","daily_limit_cents":1000}',
                ),
            )
            rep_row = con.execute(sql_src).fetchone()
        finally:
            con.close()
        self.assertEqual(rep_row[1], "REPLAY")
        self.assertEqual(rc.canonical_json(json.loads(rep_row[4])), rc.canonical_json(u5c_rows["RAW-LIT-COMMIT"][2]))

        # 7) TB16 positive + negative checks: emitted Python/JS/SQL enforce pre-decode NUL restriction
        py_src = rc.emit_python(lt)
        js_src = rc.emit_js(lt)
        ops_used = {s["op"] for s in lt["steps"]}
        self.assertEqual(tb.check_text_nul_domain(py_src, js_src, sql_src, "ledger_transfer", ops_used), [])
        bad_sql_nul = sql_src.replace("replace(inp, char(92,92), char(92) || 'u005c')", "inp")
        tb16_probs = tb.check_text_nul_domain(py_src, js_src, bad_sql_nul, "ledger_transfer", ops_used)
        self.assertTrue(
            any("pre-decode NUL guard" in p for p in tb16_probs),
            f"expected TB16 SQL pre-decode guard failure, got {tb16_probs}",
        )

    def test_r5_csv_widths_and_rendered_step_texts_verified(self):
        self.assertEqual(tb.check_csv_widths(), [])
        lt = rc.load_packet("ledger_transfer")
        tb_pkt = rc.load_packet("token_bucket")
        # Verify exact reviewed text on previously shifted steps (LT02, LT17, TB01, TB11)
        self.assertEqual(
            rc.render_quiz_packet(lt, "core_only")["steps"][1]["text"],
            "if not strict_int(amount_cents, 1..1e9) -> hold HOLD:INVALID_AMOUNT",
        )
        self.assertTrue(
            rc.render_quiz_packet(lt, "high_contract")["steps"][1]["text"].startswith("[2 GUARD] amount_cents strict JSON integer")
        )
        self.assertTrue(
            rc.render_quiz_packet(lt, "high_verbose")["steps"][1]["text"].startswith("Next, check that the transfer amount")
        )
        self.assertEqual(
            rc.render_quiz_packet(lt, "core_only")["steps"][16]["text"],
            "return OK {settled_cents, replayed:false, from_balance, to_balance}",
        )
        self.assertEqual(
            rc.render_quiz_packet(tb_pkt, "core_only")["steps"][0]["text"],
            "if not strict_int(capacity_milli, 1..1e9) -> hold HOLD:INVALID_CONFIG",
        )
        self.assertEqual(
            rc.render_quiz_packet(tb_pkt, "core_only")["steps"][10]["text"],
            "return OK {allowed:true, tokens_after, refilled_milli}",
        )
        # Negative test: unquoted comma widening a CSV row must fail read_csv immediately
        with tempfile.TemporaryDirectory(prefix="tb_csv_") as td:
            bad = Path(td) / "bad.csv"
            bad.write_text("a,b,c\n1,2,3,4\n", encoding="utf-8", newline="\n")
            with self.assertRaises(ValueError):
                rc.read_csv(bad)

    def test_r6_cli_score_enforces_manifest_and_labels_partial(self):
        key = st.expected_answer_key(["ledger_transfer", "token_bucket"])
        with tempfile.TemporaryDirectory(prefix="tb_r6_") as td:
            td_p = Path(td)
            one_csv = td_p / "one.csv"
            w1_lines = (HERE / "rows" / "trials" / "2027-01-02-wave1-predictions.csv").read_text(encoding="utf-8").splitlines()
            one_csv.write_text("\n".join(w1_lines[:2]) + "\n", encoding="utf-8", newline="\n")

            # Without manifest and without --allow-partial: must fail non-zero!
            self.assertEqual(tb.main(["score", str(one_csv)]), 2)

            # With --manifest (72-row wave2 manifest) on 1-row CSV: must fail non-zero!
            manifest = HERE / "rows" / "trials" / "2027-01-02-wave2-manifest.csv"
            self.assertEqual(tb.main(["score", str(one_csv), "--manifest", str(manifest)]), 1)

            # Extra row not in manifest (with zero missing keys!) must also be rejected!
            m_keys = st.load_wave_manifest(manifest)
            one_rows = st.load_predictions_csv(one_csv)
            extra_row = dict(one_rows[0], case_id="LT-C03")
            expected_one = {(one_rows[0]["trial_id"], one_rows[0]["register"], False, one_rows[0]["case_id"])}
            with self.assertRaises(ValueError):
                st.score_predictions(
                    [one_rows[0], extra_row],
                    key,
                    expected_keys=expected_one,
                )

            # Explicit --allow-partial exits 0 and labels exploratory_partial
            partial_res = st.score_predictions(one_rows, key, expected_keys=m_keys, allow_partial=True)
            self.assertEqual(partial_res["score_mode"], "exploratory_partial")
            self.assertFalse(partial_res["complete_wave"])
            self.assertIn("EXPLORATORY PARTIAL", partial_res["warning"])
            self.assertEqual(tb.main(["score", str(one_csv), "--allow-partial"]), 0)

    def test_cli_emit_and_workbench(self):
        with tempfile.TemporaryDirectory(prefix="tb_cli_") as td:
            out_html = Path(td) / "wb.html"
            rc_code = tb.main(["workbench", "--out", str(out_html)])
            self.assertEqual(rc_code, 0)
            self.assertTrue(out_html.is_file())
            self.assertGreater(out_html.stat().st_size, 8000)


if __name__ == "__main__":
    unittest.main()
