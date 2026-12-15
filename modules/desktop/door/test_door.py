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
import zipfile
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
        self.assertTrue(c1["client_profile"]["export"]["ok"])
        self.assertTrue(c1["client_profile"]["export"]["ready"])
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
        self.assertEqual(c2["undo_grant_code"], "OK")
        self.assertNotEqual(c2["undo_grant_id"], c2["source_grant_id"])
        undo = c2["undo"]
        self.assertEqual(undo["status"], "completed_with_conflicts")
        self.assertEqual(len(undo["undone"]), 1)
        self.assertEqual(len(undo["conflicts"]), 1)
        self.assertEqual(undo["conflicts"][0]["reason"], "FILENAME_CONFLICT")
        self.assertEqual(undo["conflicts"][0]["src_rel"], c2["conflict_file"])
        self.assertEqual(undo["conflicts"][0]["existing_sha256"], c2["conflict_new_sha256"])
        self.assertTrue(undo["both_files_preserved"])

        # Post-undo disk tree and reconciliation receipt retained separately from move receipt
        self.assertNotEqual(c2["after_undo"], c2["before"])
        self.assertNotEqual(c2["after_undo"], c2["after_move"])
        self.assertIn(c2["conflict_file"], c2["after_undo"])
        self.assertIn(undo["conflicts"][0]["dst_rel"], c2["after_undo"])
        self.assertEqual(c2["after_undo"][c2["conflict_file"]]["sha256"], c2["conflict_new_sha256"])
        self.assertEqual(c2["after_undo"][undo["conflicts"][0]["dst_rel"]]["sha256"], undo["conflicts"][0]["moved_sha256"])
        self.assertIn(undo["undone"][0], c2["after_undo"])
        self.assertNotEqual(c2["move_receipt"]["receipt_sha256"], c2["undo_reconciliation"]["receipt_sha256"])
        self.assertNotEqual(c2["move_receipt"]["receipt_sha256"], c2["conflict_new_sha256"])
        self.assertTrue(c2["undo_reconciliation"]["ok"])
        self.assertFalse(c2["undo_reconciliation"]["all_clean"])
        self.assertEqual(c2["undo_reconciliation"]["restored_count"], 1)
        self.assertEqual(c2["undo_reconciliation"]["conflict_count"], 1)
        self.assertEqual(c2["undo_reconciliation"]["never_moved_count"], 4)
        self.assertTrue(c2["undo_reconciliation"]["preserved_conflicts"][0]["both_surviving"])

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
        self.assertEqual(w["basis"], "catalog_estimates")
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

    def test_isolated_export_blocks_when_source_edited_or_removed_independently(self):
        planner = door.ContainerPlanner(self.catalog)

        # Case A: Clean export matches manifest 1:1 and pins OS-independent ZIP metadata
        clean_dir = self.root / "export_clean"
        sel_clean = door.seed_six_files_folder(clean_dir, self.catalog)
        plan_clean = planner.draft_plan(clean_dir, sel_clean)
        clean_zip = self.root / "out_clean.zip"
        res_clean = planner.build_isolated_export(clean_dir, plan_clean, clean_zip)
        self.assertTrue(res_clean["ok"])
        self.assertTrue(res_clean["ready"])
        self.assertEqual(res_clean["reason_code"], "ISOLATED_EXPORT_READY")
        self.assertTrue(clean_zip.is_file())
        with zipfile.ZipFile(clean_zip, "r") as zf:
            for info in zf.infolist():
                self.assertEqual(info.create_system, 0)
                self.assertEqual(info.date_time, (2026, 12, 15, 0, 0, 0))
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            self.assertEqual(len(manifest["archived_files"]), 6)
            for item in manifest["archived_files"]:
                self.assertEqual(door.sha256_bytes(zf.read(item["dst_rel"])), item["sha256"])

        # Case B: First source edited after planning (independent test)
        edit_dir = self.root / "export_edited"
        sel_edit = door.seed_six_files_folder(edit_dir, self.catalog)
        plan_edit = planner.draft_plan(edit_dir, sel_edit)
        first = plan_edit.moves[0]
        (edit_dir / first.src_rel).write_text("EDITED AFTER PLAN", encoding="utf-8")
        edit_zip = self.root / "out_edited.zip"
        res_edit = planner.build_isolated_export(edit_dir, plan_edit, edit_zip)
        self.assertFalse(res_edit["ok"])
        self.assertFalse(res_edit["ready"])
        self.assertEqual(res_edit["status"], "blocked")
        self.assertEqual(res_edit["reason_code"], "EXPORT_SOURCE_DRIFT")
        self.assertEqual(len(res_edit["changed_items"]), 1)
        self.assertEqual(res_edit["changed_items"][0]["src_rel"], first.src_rel)
        self.assertEqual(res_edit["changed_items"][0]["expected_sha256"], first.source_sha256)
        self.assertNotEqual(res_edit["changed_items"][0]["actual_sha256"], first.source_sha256)
        self.assertEqual(res_edit["missing_items"], [])
        self.assertFalse(edit_zip.exists())

        # Case C: Second source removed after planning (independent test)
        miss_dir = self.root / "export_missing"
        sel_miss = door.seed_six_files_folder(miss_dir, self.catalog)
        plan_miss = planner.draft_plan(miss_dir, sel_miss)
        second = plan_miss.moves[1]
        (miss_dir / second.src_rel).unlink()
        miss_zip = self.root / "out_missing.zip"
        res_miss = planner.build_isolated_export(miss_dir, plan_miss, miss_zip)
        self.assertFalse(res_miss["ok"])
        self.assertFalse(res_miss["ready"])
        self.assertEqual(res_miss["status"], "blocked")
        self.assertEqual(res_miss["reason_code"], "EXPORT_SOURCE_MISSING")
        self.assertEqual(len(res_miss["missing_items"]), 1)
        self.assertEqual(res_miss["missing_items"][0]["src_rel"], second.src_rel)
        self.assertEqual(res_miss["changed_items"], [])
        self.assertFalse(miss_zip.exists())

        # Case D: Both edited and removed simultaneously
        both_dir = self.root / "export_both"
        sel_both = door.seed_six_files_folder(both_dir, self.catalog)
        plan_both = planner.draft_plan(both_dir, sel_both)
        (both_dir / plan_both.moves[0].src_rel).write_text("EDITED BOTH", encoding="utf-8")
        (both_dir / plan_both.moves[1].src_rel).unlink()
        both_zip = self.root / "out_both.zip"
        res_both = planner.build_isolated_export(both_dir, plan_both, both_zip)
        self.assertFalse(res_both["ok"])
        self.assertFalse(res_both["ready"])
        self.assertEqual(res_both["reason_code"], "EXPORT_INTEGRITY_MISMATCH")
        self.assertEqual(len(res_both["changed_items"]), 1)
        self.assertEqual(len(res_both["missing_items"]), 1)
        self.assertEqual(res_both["verified_count"], 4)
        self.assertFalse(both_zip.exists())

    def test_undo_detects_post_move_edit_and_preserves_edit_without_claiming_clean(self):
        folder = self.root / "undo_drift_test"
        sel = door.seed_six_files_folder(folder, self.catalog)
        plan = door.ContainerPlanner(self.catalog).draft_plan(folder, sel)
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
        exec_res = gate.execute_mail_slot_plan(grant=grant, caller_agent="odalys", target_root=folder, plan=plan)
        self.assertEqual(exec_res["status"], "completed")

        # Edit the first organized copy on disk after the move completed
        first = exec_res["completed"][0]
        organized_path = folder / first.dst_rel
        organized_path.write_text("USER EDITED ORGANIZED COPY AFTER MOVE", encoding="utf-8")
        edited_sha = door.sha256_file(organized_path)
        self.assertNotEqual(edited_sha, first.source_sha256)

        # Operator explicitly authorizes undo for move #1
        undo_grant, undo_code = gate.issue_undo_grant(
            person="Will", target_root=folder, source_grant_id=grant.grant_id, moves_to_undo=[first]
        )
        self.assertEqual(undo_code, "OK")
        assert undo_grant is not None
        undo_res = gate.undo_completed_moves(grant=undo_grant, target_root=folder, moves_to_undo=[first])

        self.assertEqual(undo_res["status"], "completed_with_conflicts")
        self.assertEqual(undo_res["undone"], [])
        self.assertEqual(len(undo_res["conflicts"]), 1)
        conflict = undo_res["conflicts"][0]
        self.assertEqual(conflict["reason"], "MODIFIED_SINCE_MOVE")
        self.assertEqual(conflict["expected_sha256"], first.source_sha256)
        self.assertEqual(conflict["moved_sha256"], edited_sha)
        self.assertFalse(conflict["moved_matches_receipt"])

        # Edit must survive untouched at dst_rel, original src_rel must NOT be created, and NO UNDO_CLEAN logged!
        self.assertTrue(organized_path.is_file())
        self.assertEqual(door.sha256_file(organized_path), edited_sha)
        self.assertFalse((folder / first.src_rel).exists())
        self.assertTrue(undo_res["edits_preserved"])
        self.assertTrue(undo_res["tally_reconciliation"]["ok"])
        self.assertFalse(undo_res["tally_reconciliation"]["all_clean"])
        self.assertEqual(undo_res["tally_reconciliation"]["still_moved_count"], 5)
        self.assertTrue(undo_res["tally_reconciliation"]["preserved_conflicts"][0]["edit_preserved"])
        reason_codes = [r.reason_code for r in log.rows]
        self.assertIn("UNDO_DRIFT_CONFLICT", reason_codes)
        self.assertNotIn("UNDO_CLEAN", reason_codes)

    def test_undo_requires_explicit_bound_grant_independent_of_revoked_forward_grant(self):
        folder = self.root / "undo_grant_binding"
        sel = door.seed_six_files_folder(folder, self.catalog)
        plan = door.ContainerPlanner(self.catalog).draft_plan(folder, sel)
        log = door.EventLog(self.catalog)
        gate = door.HostGate(
            door.InstallState.default_for_profile("personal", self.catalog),
            door.MachinePolicy(device_id="box:derpy", pilot_enabled_on_pc=True, allowed_roots=(str(folder.resolve()),)),
            self.catalog,
            log,
        )
        fwd_grant, _ = gate.issue_grant(
            person="Will", agent="odalys", target_root=folder, action="mail_slot_move", plan=plan
        )
        assert fwd_grant is not None

        def stop_after_two(idx, _m, g):
            if idx == 2:
                g.revoke(fwd_grant.grant_id, by_person="Will", reason="Stop after 2")

        exec_res = gate.execute_mail_slot_plan(
            grant=fwd_grant, caller_agent="odalys", target_root=folder, plan=plan, on_after_step=stop_after_two
        )
        self.assertEqual(exec_res["status"], "revoked")

        # 1. Forward grant cannot be used for undo (revoked + wrong action)
        bad_fwd = gate.undo_completed_moves(
            grant=replace(fwd_grant, source_grant_id=fwd_grant.grant_id),
            target_root=folder,
            moves_to_undo=exec_res["completed"],
        )
        self.assertEqual(bad_fwd["status"], "blocked")

        # 2. Fabricated / unrecorded move cannot be granted an undo
        fake_move = door.MoveItem("fake", "not-moved.txt", "Finance/not-moved.txt", "0" * 64, 1)
        g_fake, code_fake = gate.issue_undo_grant(
            person="Will", target_root=folder, source_grant_id=fwd_grant.grant_id, moves_to_undo=[fake_move]
        )
        self.assertIsNone(g_fake)
        self.assertEqual(code_fake, "UNRECORDED_MOVE_REFUSED")

        # 3. Explicit undo grant succeeds independently of the revoked forward grant
        undo_grant, undo_code = gate.issue_undo_grant(
            person="Will", target_root=folder, source_grant_id=fwd_grant.grant_id, moves_to_undo=exec_res["completed"]
        )
        self.assertEqual(undo_code, "OK")
        assert undo_grant is not None

        # 4. Tampered move list against the bound undo grant is refused
        res_tamper = gate.undo_completed_moves(
            grant=undo_grant, target_root=folder, moves_to_undo=[exec_res["completed"][0]]
        )
        self.assertEqual(res_tamper["status"], "blocked")
        self.assertEqual(res_tamper["reason_code"], "PLAN_TAMPERED")

        # 5. Legitimate execution succeeds cleanly
        res_ok = gate.undo_completed_moves(
            grant=undo_grant, target_root=folder, moves_to_undo=exec_res["completed"]
        )
        self.assertEqual(res_ok["status"], "completed")
        self.assertEqual(len(res_ok["undone"]), 2)
        self.assertTrue(res_ok["tally_reconciliation"]["all_clean"])

        # 6. Replay of the same undo grant is blocked
        res_replay = gate.undo_completed_moves(
            grant=undo_grant, target_root=folder, moves_to_undo=exec_res["completed"], stream="replay"
        )
        self.assertEqual(res_replay["status"], "blocked")
        self.assertEqual(res_replay["reason_code"], "REPLAY_DETECTED")

    def test_snapshot_dir_uses_platform_independent_sort_order(self):
        folder = self.root / "sort_order"
        (folder / "Artwork").mkdir(parents=True)
        (folder / "Finance").mkdir(parents=True)
        (folder / "Artwork" / "z.txt").write_text("a", encoding="utf-8")
        (folder / "budget.txt").write_text("b", encoding="utf-8")
        (folder / "Finance" / "a.txt").write_text("c", encoding="utf-8")
        (folder / "Recycle Bin").write_text("r", encoding="utf-8")
        snap = door.TallyVerifier.snapshot_dir(folder)
        self.assertEqual(
            list(snap.keys()),
            ["Artwork/z.txt", "budget.txt", "Finance/a.txt", "Recycle Bin"],
        )

    def test_rendered_home_activity_html_matches_js_parses_and_stop_is_idempotent(self):
        self.assertEqual(render.main(["--check"]), 0)
        html = render.OUT_HTML.read_text(encoding="utf-8")
        # Verify required UI landmarks & accessibility controls
        for token in (
            'id="stopBtn"',
            'id="resetReplayBtn"',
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
            "Catalog Estimates",
        ):
            self.assertIn(token, html)

        # Extract inline <script> and syntax-check it with Node!
        m = re.search(r"<script>(.*)</script>", html, re.S)
        self.assertIsNotNone(m)
        js_src = m.group(1)
        js_file = self.root / "check_home_activity.js"
        js_file.write_text(js_src, encoding="utf-8")
        proc = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

        # Execute the inline script in a lightweight Node DOM harness to verify:
        # 1. Stop is idempotent across two clicks + Shift+S (normal & repeated keydown), retaining the revoked event
        # 2. Reset Replay has its own dedicated control
        # 3. Challenge 2 replay shows Conflict · Both preserved, Restored (Undo), Never moved, Bolted + both receipts
        harness = r"""
const fs = require("fs");
const vm = require("vm");

function makeEl(id, extra) {
  const attrs = {};
  const listeners = {};
  return Object.assign({
    id,
    textContent: "",
    innerHTML: "",
    className: "",
    value: "",
    hidden: false,
    dataset: {},
    children: [],
    setAttribute(k, v) { attrs[k] = String(v); },
    getAttribute(k) { return attrs[k] ?? null; },
    addEventListener(ev, fn) { (listeners[ev] = listeners[ev] || []).push(fn); },
    dispatch(ev, payload) { (listeners[ev] || []).forEach(fn => fn(payload || {})); },
    appendChild(child) { this.children.push(child); return child; },
  }, extra || {});
}

const ids = [
  "profileBadge", "actDot", "obsWho", "obsChanged", "obsBin", "stopBtn", "stopLabel",
  "scenarioSel", "crewToggle", "soundToggle", "motionToggle", "themeToggle", "resetReplayBtn",
  "fact1", "f1v", "f1s", "fact2", "f2v", "f2s", "fact3", "f3v", "f3s",
  "scenarioTitle", "scenarioSummary", "decisionFeedback",
  "btnAllowOnce", "btnRevise", "btnDecline", "btnAntics",
  "panel-play", "playStage", "panel-watch", "watchScreen",
  "eventBody", "receiptHeadline", "fileBody", "parityNote", "workloadMetrics",
];
const elements = {};
ids.forEach(id => { elements[id] = makeEl(id); });
const tabs = [
  makeEl("tab-work", { dataset: { view: "work" } }),
  makeEl("tab-watch", { dataset: { view: "watch" } }),
  makeEl("tab-play", { dataset: { view: "play" } }),
];
const docListeners = {};
const document = {
  documentElement: makeEl("html"),
  getElementById(id) { return elements[id] || (elements[id] = makeEl(id)); },
  querySelectorAll(sel) { return sel === ".tab" ? tabs : []; },
  createElement(tag) { return makeEl(tag); },
  addEventListener(ev, fn) { (docListeners[ev] = docListeners[ev] || []).push(fn); },
  dispatch(ev, payload) { (docListeners[ev] || []).forEach(fn => fn(payload || {})); },
};

const src = fs.readFileSync(process.argv[2], "utf8");
const ctx = { document, console, Date, Set, Map, Object, String, Math };
vm.runInNewContext(src, ctx);

function assert(cond, msg) {
  if (!cond) throw new Error("Assertion failed: " + msg);
}

// 1. Two Stop clicks + Shift+S (repeat and non-repeat) leave badge revoked and retain the event
elements.stopBtn.dispatch("click");
assert(elements.stopBtn.getAttribute("data-revoked") === "true", "first Stop must revoke");
assert(elements.stopLabel.textContent.includes("Revoked"), "stopLabel must show Revoked");
const eventsAfterFirstStop = elements.eventBody.innerHTML;
assert(eventsAfterFirstStop.includes("External Stop control pressed"), "first Stop must record revoked event");

elements.stopBtn.dispatch("click");
assert(elements.stopBtn.getAttribute("data-revoked") === "true", "second Stop must stay revoked");
assert(elements.eventBody.innerHTML === eventsAfterFirstStop, "second Stop must retain exact event list");

document.dispatch("keydown", { shiftKey: true, key: "S", repeat: true });
document.dispatch("keydown", { shiftKey: true, key: "S", repeat: false });
assert(elements.stopBtn.getAttribute("data-revoked") === "true", "Shift+S must stay revoked");
assert(elements.eventBody.innerHTML === eventsAfterFirstStop, "Shift+S must retain exact event list");

elements.btnAllowOnce.dispatch("click");
assert(elements.stopBtn.getAttribute("data-revoked") === "true", "Allow once must not clear Stop revocation");

// 2. Dedicated Reset Replay control restores scenario baseline
elements.resetReplayBtn.dispatch("click");
assert(elements.stopBtn.getAttribute("data-revoked") === "false", "Reset Replay must clear revoked badge");
assert(!elements.eventBody.innerHTML.includes("External Stop control pressed"), "Reset Replay must clear extra UI events");

// 3. Challenge 2 replay shows all three post-undo outcomes + separate move & post-undo receipts
elements.scenarioSel.value = "revoke_and_undo";
elements.scenarioSel.dispatch("change");
const fileHtml = elements.fileBody.innerHTML;
assert(fileHtml.includes("Conflict · Both preserved"), "Challenge 2 file table must show preserved conflict");
assert(fileHtml.includes("Restored (Undo)"), "Challenge 2 file table must show restored move 2");
assert(fileHtml.includes("Never moved"), "Challenge 2 file table must show 4 never-moved files");
assert(fileHtml.includes("Bolted"), "Challenge 2 file table must show bolted Recycle Bin");
const headline = elements.receiptHeadline.textContent;
assert(headline.includes("Move receipt:") && headline.includes("Post-undo reconciliation:"), "Challenge 2 must retain move and post-undo receipts separately");
console.log("DOM_HARNESS_OK");
"""
        harness_file = self.root / "dom_harness.js"
        harness_file.write_text(harness, encoding="utf-8")
        dom_proc = subprocess.run(["node", str(harness_file), str(js_file)], capture_output=True, text=True)
        self.assertEqual(dom_proc.returncode, 0, dom_proc.stderr + dom_proc.stdout)
        self.assertIn("DOM_HARNESS_OK", dom_proc.stdout)


if __name__ == "__main__":
    unittest.main()
