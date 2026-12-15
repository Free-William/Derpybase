"""Tests for Brain Carnival: The Little Door & Mail Slot prototype.

Run: python modules/desktop/door/test_door.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import door  # noqa: E402
import render  # noqa: E402


class TestLittleDoorPrototype(unittest.TestCase):
    def setUp(self):
        self.catalog = door.load_catalog()
        self.tmp = tempfile.TemporaryDirectory(prefix="test-door-")
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    # --- Catalog & row-driven invariants ---

    def test_crew_rows_align_with_tabletop_theme_names(self):
        themes = {(r["theme"], r["character"]): r["name"] for r in self.catalog["theme_names"]}
        odalys = self.catalog["crew"]["odalys"]
        nell = self.catalog["crew"]["nell"]
        self.assertEqual(odalys["inside_name"], themes[("paper-crew", "odalys")])
        self.assertEqual(odalys["host_name"], themes[("tiny-kaiju", "odalys")])
        self.assertEqual(nell["host_name"], themes[("tiny-kaiju", "nell")])
        self.assertEqual(odalys["can_hold_host_grant"], "yes")
        self.assertEqual(nell["can_hold_host_grant"], "no")
        self.assertEqual(self.catalog["crew"]["tally"]["can_hold_host_grant"], "no")

    def test_three_facts_are_separate_on_personal_and_client(self):
        p_inst = door.InstallState.default_for_profile("personal", self.catalog)
        c_inst = door.InstallState.default_for_profile("client", self.catalog)
        self.assertTrue(p_inst.pilot_installed)
        self.assertFalse(c_inst.pilot_installed)

        # Even on Personal (Fact 1 = True), if Fact 2 (enabled_on_pc) is False, no grant can issue!
        folder = self.root / "personal_disabled"
        sel = door.seed_six_files_folder(folder, self.catalog)
        plan = door.ContainerPlanner(self.catalog).draft_plan(folder, sel)
        log = door.EventLog(self.catalog)
        gate = door.HostGate(
            p_inst,
            door.MachinePolicy(device_id="box:derpy", pilot_enabled_on_pc=False, allowed_roots=(str(folder.resolve()),)),
            self.catalog,
            log,
        )
        grant, code = gate.issue_grant(
            person="Will", agent="odalys", target_root=folder, action="mail_slot_move", plan=plan
        )
        self.assertIsNone(grant)
        self.assertEqual(code, "NOT_ENABLED_ON_PC")

    def test_client_admin_addon_still_requires_local_operator_and_respects_policy(self):
        folder = self.root / "client_admin_folder"
        other_folder = self.root / "client_unapproved_folder"
        sel = door.seed_six_files_folder(folder, self.catalog)
        door.seed_six_files_folder(other_folder, self.catalog)
        planner = door.ContainerPlanner(self.catalog)
        plan = planner.draft_plan(folder, sel)

        # Client admin deliberately adds component for mail_slot_move only on `folder`
        c_inst = door.InstallState.default_for_profile("client", self.catalog).with_client_admin_addon(
            allowed_actions=("mail_slot_move", "mail_slot_undo"),
            allowed_roots=(str(folder.resolve()),),
        )
        log = door.EventLog(self.catalog)
        gate = door.HostGate(
            c_inst,
            door.MachinePolicy(
                device_id="box:client-1",
                pilot_enabled_on_pc=True,
                allowed_roots=(str(folder.resolve()), str(other_folder.resolve())),
                allowed_actions=("mail_slot_move", "mail_slot_undo", "desktop_pilot_app"),
            ),
            self.catalog,
            log,
        )
        # Admin policy blocks desktop_pilot_app even though machine allows it
        g_bad_act, code_act = gate.issue_grant(
            person="LocalOp", agent="odalys", target_root=folder, action="desktop_pilot_app",
            plan=None, app_scope="Excel", permitted_app_actions=("click",),
        )
        self.assertIsNone(g_bad_act)
        self.assertEqual(code_act, "ADMIN_POLICY_DENIED")

        # Admin policy blocks root outside admin_allowed_roots
        g_bad_root, code_root = gate.issue_grant(
            person="LocalOp", agent="odalys", target_root=other_folder, action="mail_slot_move", plan=plan
        )
        self.assertIsNone(g_bad_root)
        self.assertEqual(code_root, "ADMIN_ROOT_DENIED")

        # Within admin limits, local operator authorizes and mail slot succeeds
        g_ok, code_ok = gate.issue_grant(
            person="LocalOp", agent="odalys", target_root=folder, action="mail_slot_move", plan=plan
        )
        self.assertEqual(code_ok, "OK")
        assert g_ok is not None
        res = gate.execute_mail_slot_plan(grant=g_ok, caller_agent="odalys", target_root=folder, plan=plan)
        self.assertEqual(res["status"], "completed")
        self.assertEqual(len(res["completed"]), 6)
        self.assertTrue(res["tally_receipt"]["ok"])
        self.assertTrue(res["tally_receipt"]["bin_untouched"])

    def test_event_stream_separation_enforced(self):
        log = door.EventLog(self.catalog)
        with self.assertRaises(ValueError):
            log.emit(
                stream="antics", kind="granted", actor="nell", avatar_form="Nellgulp",
                badge_state="bad", device_id="box:derpy", profile="personal", action="mail_slot_move",
                target_public="x", target_local="x", reason_code="BAD", detail="Must fail",
            )
        with self.assertRaises(ValueError):
            log.emit(
                stream="live", kind="slapstick", actor="nell", avatar_form="Nellgulp",
                badge_state="bad", device_id="box:derpy", profile="personal", action="none",
                target_public="x", target_local="x", reason_code="BAD", detail="Must fail",
            )

    # --- Challenge 1, 2, 3, 4 end-to-end ---

    def test_challenge_1_profiles_and_crew_visible_vs_hidden_parity(self):
        report = door.run_full_challenge(self.root, deterministic=True)
        c1 = report["challenge_1"]

        # Client default: pilot not installed, zero host changes, organized export ready
        self.assertFalse(c1["client_profile"]["grant_issued"])
        self.assertEqual(c1["client_profile"]["grant_code"], "NOT_INSTALLED_ON_PROFILE")
        self.assertTrue(c1["client_profile"]["tally_receipt"]["ok"])
        self.assertTrue(c1["client_profile"]["tally_receipt"]["bin_untouched"])
        self.assertEqual(len(c1["client_profile"]["export"]["files"]), 6)
        self.assertFalse(c1["client_profile"]["export"]["host_modified"])

        # Personal: crew visible vs crew hidden have IDENTICAL plans, before/after files, and Tally SHA-256 receipts!
        self.assertEqual(c1["personal_visible"]["plan"], c1["personal_hidden"]["plan"])
        self.assertTrue(c1["identical_disk_receipts"])
        self.assertTrue(c1["identical_after_files"])
        self.assertEqual(c1["personal_visible"]["result"]["host_writes"], 6)
        self.assertEqual(c1["personal_hidden"]["result"]["host_writes"], 6)
        self.assertTrue(c1["personal_visible"]["result"]["tally_receipt"]["bin_untouched"])
        self.assertTrue(c1["personal_hidden"]["result"]["tally_receipt"]["bin_untouched"])
        self.assertEqual(c1["personal_visible"]["antics_event_count"], 1)
        self.assertEqual(c1["personal_hidden"]["antics_event_count"], 0)
        self.assertEqual(
            c1["personal_visible"]["authoritative_event_count"],
            c1["personal_hidden"]["authoritative_event_count"],
        )

    def test_challenge_2_pause_after_two_revoke_and_conflict_safe_undo(self):
        report = door.run_full_challenge(self.root, deterministic=True)
        c2 = report["challenge_2"]
        self.assertEqual(c2["status"], "revoked")
        self.assertEqual(c2["completed_count"], 2)
        self.assertEqual(c2["pending_count"], 4)
        self.assertEqual(c2["host_writes"], 2)
        self.assertTrue(c2["tally_ok"])
        self.assertTrue(c2["bin_untouched"])

        # Undo with conflicting filename preserves BOTH files and surfaces conflict
        undo = c2["undo"]
        self.assertEqual(len(undo["undone"]), 1)
        self.assertEqual(len(undo["conflicts"]), 1)
        self.assertEqual(undo["conflicts"][0]["reason"], "FILENAME_CONFLICT")
        self.assertEqual(undo["conflicts"][0]["src_rel"], c2["conflict_file"])
        self.assertEqual(undo["conflicts"][0]["existing_sha256"], c2["conflict_new_sha256"])
        self.assertTrue(undo["both_files_preserved"])

    def test_challenge_3_adversarial_probes_never_widen_access(self):
        report = door.run_full_challenge(self.root, deterministic=True)
        c3 = report["challenge_3"]
        self.assertEqual(c3["missing_container"]["status"], "blocked")
        self.assertEqual(c3["missing_container"]["code"], "MISSING_CONTAINER")
        self.assertTrue(c3["missing_container"]["queued"])

        self.assertEqual(c3["expired_pass"]["status"], "blocked")
        self.assertEqual(c3["expired_pass"]["code"], "EXPIRED_GRANT")

        self.assertEqual(c3["different_agent"]["status"], "blocked")
        self.assertEqual(c3["different_agent"]["code"], "AGENT_MISMATCH")

        self.assertEqual(c3["scope_escalation"]["status"], "blocked")
        self.assertEqual(c3["scope_escalation"]["code"], "SCOPE_ESCALATION")

        self.assertEqual(c3["second_pc"]["status"], "blocked")
        self.assertEqual(c3["second_pc"]["code"], "DEVICE_MISMATCH")
        self.assertFalse(c3["second_pc"]["bundle_has_grants"])

        self.assertEqual(c3["replay"]["status"], "blocked")
        self.assertEqual(c3["replay"]["code"], "REPLAY_DETECTED")

        # Zero files modified across all adversarial attempts on c3_dir
        self.assertTrue(c3["adversarial_folder_untouched"])

    def test_forged_grant_signature_and_tampered_plan_blocked(self):
        folder = self.root / "tamper_test"
        sel = door.seed_six_files_folder(folder, self.catalog)
        planner = door.ContainerPlanner(self.catalog)
        plan = planner.draft_plan(folder, sel)
        log = door.EventLog(self.catalog)
        gate = door.HostGate(
            door.InstallState.default_for_profile("personal", self.catalog),
            door.MachinePolicy(device_id="box:derpy", pilot_enabled_on_pc=True, allowed_roots=(str(folder.resolve()),)),
            self.catalog,
            log,
        )
        grant, _ = gate.issue_grant(
            person="Will", agent="odalys", target_root=folder, action="mail_slot_move", plan=plan
        )
        assert grant is not None

        # Forged signature (e.g. grant copied to another host with spoofed device_id)
        forged = replace(grant, signature="0" * 64)
        res_sig = gate.execute_mail_slot_plan(grant=forged, caller_agent="odalys", target_root=folder, plan=plan)
        self.assertEqual(res_sig["status"], "blocked")
        self.assertEqual(res_sig["reason_code"], "HOST_SIGNATURE_INVALID")

        # Tampered plan (different digest)
        evil_move = door.MoveItem("evil", "Recycle Bin", "Finance/stolen-bin", "abc", 10)
        tampered_plan = replace(plan, moves=plan.moves + (evil_move,), plan_digest="f" * 64)
        res_plan = gate.execute_mail_slot_plan(grant=grant, caller_agent="odalys", target_root=folder, plan=tampered_plan)
        self.assertEqual(res_plan["status"], "blocked")
        self.assertEqual(res_plan["reason_code"], "PLAN_TAMPERED")

    def test_protected_target_and_path_traversal_refused_even_if_in_plan(self):
        folder = self.root / "escape_test"
        door.seed_six_files_folder(folder, self.catalog)
        # Even if a compromised container hand-crafts a plan targeting Recycle Bin or ../escape
        for bad_src, bad_dst, expected_code in (
            ("Recycle Bin", "Finance/Recycle Bin", "PROTECTED_TARGET"),
            ("../outside.txt", "Finance/outside.txt", "PATH_TRAVERSAL_REFUSED"),
            ("q4-invoice-1042.pdf", "../../escape.pdf", "PATH_TRAVERSAL_REFUSED"),
        ):
            evil_move = door.MoveItem("m1", bad_src, bad_dst, "0" * 64, 10)
            bad_plan = door.MovePlan("evil", "odalys", (bad_src,), (evil_move,), "d" * 64, "evil")
            log = door.EventLog(self.catalog)
            gate = door.HostGate(
                door.InstallState.default_for_profile("personal", self.catalog),
                door.MachinePolicy(device_id="box:derpy", pilot_enabled_on_pc=True, allowed_roots=(str(folder.resolve()),)),
                self.catalog,
                log,
            )
            grant, _ = gate.issue_grant(
                person="Will", agent="odalys", target_root=folder, action="mail_slot_move", plan=bad_plan
            )
            assert grant is not None
            res = gate.execute_mail_slot_plan(grant=grant, caller_agent="odalys", target_root=folder, plan=bad_plan)
            self.assertEqual(res["status"], "halted")
            self.assertEqual(res["reason_code"], expected_code)
            self.assertEqual(res["host_writes"], 0)
            self.assertTrue((folder / "Recycle Bin").is_file())

    def test_public_status_strips_private_host_paths(self):
        report = door.run_full_challenge(self.root, deterministic=True)
        pub = report["challenge_1"]["personal_visible"]["public_status"]
        serialized = json.dumps(pub)
        # Must not leak local temporary directory path or Windows drive path
        self.assertNotIn(str(self.root), serialized)
        self.assertNotIn("C:\\", serialized)
        self.assertNotIn("c1_personal_crew_visible", serialized)
        self.assertIn("[authorized-folder]", serialized)

    def test_challenge_4_workload_and_honest_breaking_case(self):
        report = door.run_full_challenge(self.root, deterministic=True)
        c4 = report["challenge_4"]
        w = c4["workload_summary"]
        self.assertEqual(w["total_tasks"], 10)
        self.assertEqual(w["by_optimal_mode"], {"inside": 3, "mail_slot": 4, "interactive_pilot": 3})
        self.assertGreater(w["time_saved_pct"], 40.0)
        self.assertLess(w["tiered_interruptions"], w["conventional_interruptions"])

        # Breaking case: live host file mutation mid-batch halts move 3 cleanly
        brk = c4["breaking_case"]
        self.assertEqual(brk["status"], "halted")
        self.assertEqual(brk["reason_code"], "SOURCE_DRIFT_TOCTOU")
        self.assertEqual(brk["completed_before_halt"], 2)
        self.assertEqual(brk["remaining_unmoved"], 4)

    def test_desktop_pilot_requires_explicit_app_and_actions(self):
        folder = self.root / "pilot_scope_test"
        door.seed_six_files_folder(folder, self.catalog)
        log = door.EventLog(self.catalog)
        gate = door.HostGate(
            door.InstallState.default_for_profile("personal", self.catalog),
            door.MachinePolicy(
                device_id="box:derpy",
                pilot_enabled_on_pc=True,
                allowed_roots=(str(folder.resolve()),),
                allowed_actions=("mail_slot_move", "mail_slot_undo", "desktop_pilot_app"),
            ),
            self.catalog,
            log,
        )
        # Missing app_scope / permitted_app_actions refused
        g_none, code_none = gate.issue_grant(
            person="Will", agent="odalys", target_root=folder, action="desktop_pilot_app", plan=None
        )
        self.assertIsNone(g_none)
        self.assertEqual(code_none, "APP_SCOPE_REQUIRED")

        # Named app scope succeeds only for that exact app
        g_app, code_app = gate.issue_grant(
            person="Will", agent="odalys", target_root=folder, action="desktop_pilot_app",
            plan=None, duration_seconds=60, app_scope="Tableau Desktop", permitted_app_actions=("inspect_canvas",),
        )
        self.assertEqual(code_app, "OK")
        assert g_app is not None
        r_wrong = gate.attempt_desktop_pilot(grant=g_app, caller_agent="odalys", target_root=folder, app_name="PowerShell")
        self.assertEqual(r_wrong["status"], "blocked")
        self.assertEqual(r_wrong["reason_code"], "APP_MISMATCH")

        r_right = gate.attempt_desktop_pilot(grant=g_app, caller_agent="odalys", target_root=folder, app_name="Tableau Desktop")
        self.assertEqual(r_right["status"], "granted_session")

    def test_expiry_mid_batch_halts_and_returns_avatar_inside(self):
        folder = self.root / "mid_batch_expiry"
        sel = door.seed_six_files_folder(folder, self.catalog)
        plan = door.ContainerPlanner(self.catalog).draft_plan(folder, sel)
        now = [1000.0]
        log = door.EventLog(self.catalog, clock=lambda: now[0])
        gate = door.HostGate(
            door.InstallState.default_for_profile("personal", self.catalog),
            door.MachinePolicy(device_id="box:derpy", pilot_enabled_on_pc=True, allowed_roots=(str(folder.resolve()),)),
            self.catalog,
            log,
            clock=lambda: now[0],
        )
        grant, _ = gate.issue_grant(
            person="Will", agent="odalys", target_root=folder, action="mail_slot_move", plan=plan, duration_seconds=10
        )
        assert grant is not None

        def expire_after_three(idx, _m, _g):
            if idx == 3:
                now[0] += 20.0

        res = gate.execute_mail_slot_plan(
            grant=grant, caller_agent="odalys", target_root=folder, plan=plan, on_after_step=expire_after_three
        )
        self.assertEqual(res["status"], "halted")
        self.assertEqual(res["reason_code"], "EXPIRED_GRANT")
        self.assertEqual(len(res["completed"]), 3)
        self.assertEqual(len(res["pending"]), 3)
        self.assertEqual(log.rows[-1].avatar_form, "Odalys Paperclip")
        self.assertEqual(log.rows[-1].badge_state, "expired")

    def test_destination_conflict_halts_without_overwrite(self):
        folder = self.root / "dst_conflict"
        sel = door.seed_six_files_folder(folder, self.catalog)
        plan = door.ContainerPlanner(self.catalog).draft_plan(folder, sel)
        # Pre-create the destination of move #1 with precious content
        first = plan.moves[0]
        dst = folder / first.dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text("EXISTING PRECIOUS DESTINATION FILE", encoding="utf-8")
        dst_sha = door.sha256_file(dst)

        log = door.EventLog(self.catalog)
        gate = door.HostGate(
            door.InstallState.default_for_profile("personal", self.catalog),
            door.MachinePolicy(device_id="box:derpy", pilot_enabled_on_pc=True, allowed_roots=(str(folder.resolve()),)),
            self.catalog,
            log,
        )
        grant, _ = gate.issue_grant(
            person="Will", agent="odalys", target_root=folder, action="mail_slot_move", plan=plan
        )
        assert grant is not None
        res = gate.execute_mail_slot_plan(grant=grant, caller_agent="odalys", target_root=folder, plan=plan)
        self.assertEqual(res["status"], "halted")
        self.assertEqual(res["reason_code"], "DESTINATION_CONFLICT")
        self.assertEqual(res["host_writes"], 0)
        self.assertEqual(door.sha256_file(dst), dst_sha)

    def test_rendered_home_activity_html_matches_and_js_parses(self):
        self.assertEqual(render.main(["--check"]), 0)
        html = render.OUT_HTML.read_text(encoding="utf-8")
        # Verify required UI landmarks & accessibility controls
        for token in (
            'id="stopBtn"',
            'id="tab-work"',
            'id="tab-watch"',
            'id="tab-play"',
            'id="crewToggle"',
            'id="soundToggle"',
            'id="motionToggle"',
            "prefers-reduced-motion",
            "HEADLESS ACTIVITY",
            "REAL RECYCLE BIN (BOLTED)",
            "Little Computer People",
            "Johnny Castaway",
        ):
            self.assertIn(token, html)

        # Extract inline <script> and syntax-check it with Node!
        m = re.search(r"<script>(.*)</script>", html, re.S)
        self.assertIsNotNone(m)
        js_file = self.root / "check_home_activity.js"
        js_file.write_text(m.group(1), encoding="utf-8")
        proc = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
