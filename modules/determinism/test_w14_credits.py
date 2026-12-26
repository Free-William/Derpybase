# SPDX-License-Identifier: Apache-2.0
"""Failing-first tests for W14: credit lines from the read log (T26, P28, P29)."""
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
HANDOVER_DIR = os.path.join(REPO, "modules", "handover")
sys.path.insert(0, HERE)
sys.path.insert(0, HANDOVER_DIR)

import determinism as D  # noqa: E402


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


class TestW14CreditLines(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="w14_credits_")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def _import_credits(self):
        import credits as C  # noqa: E402
        return C

    def test_w14_credits_rows_config_exists_and_matches_homes(self):
        cfg_path = os.path.join(HERE, "rows", "w14_credits.csv")
        self.assertTrue(os.path.isfile(cfg_path), "missing modules/determinism/rows/w14_credits.csv")
        homes_path = os.path.join(REPO, "modules", "switchboard", "communities", "rows", "homes.csv")
        with open(homes_path, encoding="utf-8", newline="") as fh:
            homes = {r["home"] for r in csv.DictReader(fh)}
        with open(cfg_path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        ids = [r["id"] for r in rows]
        self.assertEqual(len(ids), len(set(ids)), "duplicate ids in w14_credits.csv")
        covered = {r["community"] for r in rows}
        self.assertEqual(covered, homes, "w14_credits.csv must cover all 7 homes exactly")
        self.assertTrue(all(r["scope"] in ("record", "holding") for r in rows))

    def test_plain_read_log_computes_deduped_canonical_consulted(self):
        C = self._import_credits()
        log = os.path.join(self.tmp, "reads.txt")
        _write(
            log,
            "# sample read log\n"
            "README.md\n"
            r"C:\Users\lears\DERPYBase\team\Shared\selves\self-lantern.csv" + "\n"
            "team/Shared/selves/self-hearth.csv\n"
            "modules/handover/handover.py\n"
            "team/Shared/selves/self-lantern.csv\n"
            "kernel/README.md\n",
        )
        res = C.compute_credits(log_paths=[log])
        self.assertEqual(res["consulted"], ["Hearth (Ember)", "Lantern (Wick)"])
        self.assertEqual(res["live"], [])
        self.assertEqual(res["agents_created"], [])
        text = C.render_credits(res)
        self.assertEqual(text, "Consulted: Hearth (Ember), Lantern (Wick)\n")

    def test_empty_or_non_community_read_log_omits_all_empty_categories(self):
        C = self._import_credits()
        log = os.path.join(self.tmp, "reads.txt")
        _write(log, "README.md\nkernel/README.md\nSTATUS.md\n")
        res = C.compute_credits(log_paths=[log])
        self.assertEqual(res["consulted"], [])
        self.assertEqual(C.render_credits(res), "")

    def test_csv_and_jsonl_read_logs_ignore_failed_and_non_read_events(self):
        C = self._import_credits()
        csv_log = os.path.join(self.tmp, "reads.csv")
        _write(
            csv_log,
            "action,path,ok,community,speaker\n"
            "read,team/Shared/selves/self-orchard.csv,true,,\n"
            "read,team/Shared/selves/self-kite.csv,false,,\n"
            "list,team/Shared/selves/self-workshop.csv,true,,\n"
            "write,modules/handover/handover.py,true,,\n",
        )
        jsonl_log = os.path.join(self.tmp, "transcript.jsonl")
        _write(
            jsonl_log,
            "\n".join([
                json.dumps({"tool": "read_file", "Path": r"C:\Users\lears\DERPYBase\team\status-rivet.md"}),
                json.dumps({"tool": "Read", "file_path": "modules/savant/rules.py", "ok": True}),
                json.dumps({"tool": "read_file", "Path": "team/status-skye.md", "status": "error"}),
                json.dumps({"event": "live_ask", "community": "kite", "speaker": "Delphine"}),
                json.dumps({"event": "live_reply", "community": "workshop", "speaker": "Barnaby"}),
            ]) + "\n",
        )
        res = C.compute_credits(log_paths=[csv_log, jsonl_log])
        self.assertEqual(res["consulted"], ["Mend (Patch)", "Workshop (Rivet)", "Orchard (Bramble)"])
        self.assertEqual(res["live"], ["Workshop (Rivet) (Barnaby)"])
        rendered = C.render_credits(res)
        self.assertIn("Consulted: Mend (Patch), Workshop (Rivet), Orchard (Bramble)", rendered)
        self.assertIn("Live contribution: Workshop (Rivet) (Barnaby)", rendered)
        self.assertNotIn("Kite", rendered)
        self.assertNotIn("Agent created:", rendered)

    def test_scope_record_vs_all_filtering(self):
        C = self._import_credits()
        log = os.path.join(self.tmp, "reads.txt")
        _write(log, "modules/handover/handover.py\nteam/Shared/selves/self-lantern.csv\n")
        rec_only = C.compute_credits(log_paths=[log], scope="record")
        all_scope = C.compute_credits(log_paths=[log], scope="all")
        self.assertEqual(rec_only["consulted"], ["Lantern (Wick)"])
        self.assertEqual(all_scope["consulted"], ["Hearth (Ember)", "Lantern (Wick)"])

    def test_p29_persona_creation_json_and_single_persona_rejection(self):
        C = self._import_credits()
        hdir = os.path.join(self.tmp, "handoffs")
        # Valid multi-persona creation
        _write(
            os.path.join(hdir, "persona-creation-evt01.json"),
            json.dumps({
                "event_id": "evt01",
                "created_at": "2026-12-24T18:00:00Z",
                "creator": "antigravity-derpy",
                "work_ref": "W14",
                "agent_name": "AuditScribe",
                "source_persona_ids": ["lantern", "workshop"],
                "reason": "Needed receipt checks and adversarial test generation together",
            }),
        )
        # Delivery retry with same event_id -> deduplicated
        _write(
            os.path.join(hdir, "persona-creation-evt01-retry.json"),
            json.dumps({
                "event_id": "evt01",
                "created_at": "2026-12-24T18:05:00Z",
                "creator": "antigravity-derpy",
                "work_ref": "W14",
                "agent_name": "AuditScribe",
                "source_persona_ids": ["lantern", "workshop"],
                "reason": "Retry delivery",
            }),
        )
        # Single-persona record -> must NOT be counted as P29 multi-persona creation
        _write(
            os.path.join(hdir, "persona-creation-evt02.json"),
            json.dumps({
                "event_id": "evt02",
                "created_at": "2026-12-24T18:10:00Z",
                "creator": "antigravity-derpy",
                "work_ref": "W14",
                "agent_name": "SoloHelper",
                "source_persona_ids": ["hearth"],
                "reason": "Single persona only",
            }),
        )
        res = C.compute_credits(log_paths=[], handoffs_dir=hdir)
        self.assertEqual(res["agents_created"], ["AuditScribe (from Workshop (Rivet), Lantern (Wick))"])
        rendered = C.render_credits(res)
        self.assertEqual(rendered, "Agent created: AuditScribe (from Workshop (Rivet), Lantern (Wick))\n")

    def test_multi_agent_roundtrip_gate_line_coexistence_and_path_boundaries(self):
        C = self._import_credits()
        log = os.path.join(self.tmp, "reads.jsonl")
        _write(
            log,
            "\n".join([
                # Must NOT match modules/handover/** due to boundary check
                json.dumps({"event": "read", "path": "my-modules/handover/x.py"}),
                json.dumps({"event": "read", "path": "modules/handover-extra/x.py"}),
                # OpenAI/Codex tool_calls nested JSON string shape
                json.dumps({"tool_calls": [{"function": {"name": "read_file", "arguments": json.dumps({"path": "team/Shared/selves/self-kite.csv"})}}]}),
                # Two distinct P29 agents
                json.dumps({"event": "persona_creation", "event_id": "e1", "agent_name": "Alpha", "source_persona_ids": ["hearth", "kite"]}),
                json.dumps({"event": "persona_creation", "event_id": "e2", "agent_name": "Beta", "source_persona_ids": ["workshop", "lantern"]}),
            ]) + "\n",
        )
        res = C.compute_credits(log_paths=[log])
        self.assertEqual(res["consulted"], ["Kite (Skye)"])
        self.assertEqual(len(res["agents_created"]), 2)
        reply = (
            "Answer first.\n\n"
            "Consulted: finish gate(build) -> G01, G11, P28\n"
            + C.render_credits(res)
        )
        self.assertEqual(C.audit_reply(res, reply), [])

    def test_nested_tool_calls_check_child_ok_error_and_status_independently(self):
        C = self._import_credits()
        # Exact review repro: single failed nested read must produce empty output.
        fail_only = os.path.join(self.tmp, "nested_fail.jsonl")
        _write(
            fail_only,
            json.dumps({
                "tool_calls": [{
                    "status": "error",
                    "function": {"name": "read_file", "arguments": json.dumps({"path": "team/status-skye.md"})},
                }]
            }) + "\n",
        )
        res_fail = C.compute_credits(log_paths=[fail_only])
        self.assertEqual(res_fail["consulted"], [])
        self.assertEqual(C.render_credits(res_fail), "")

        # Mixed success and failure siblings in the same tool_calls list:
        # failed siblings (status=error, ok=false, error=...) earn no credit and never suppress valid siblings.
        mixed = os.path.join(self.tmp, "nested_mixed.jsonl")
        _write(
            mixed,
            json.dumps({
                "tool_calls": [
                    {"status": "error", "function": {"name": "read_file", "arguments": json.dumps({"path": "team/status-skye.md"})}},
                    {"ok": False, "function": {"name": "read_file", "arguments": json.dumps({"path": "team/status-rivet.md"})}},
                    {"error": "permission denied", "function": {"name": "read_file", "arguments": json.dumps({"path": "team/status-bramble.md"})}},
                    {"status": "ok", "function": {"name": "read_file", "arguments": json.dumps({"path": "team/Shared/selves/self-lantern.csv"})}},
                    {"ok": True, "function": {"name": "read_file", "arguments": json.dumps({"path": "team/Shared/selves/self-hearth.csv"})}},
                ]
            }) + "\n",
        )
        res_mixed = C.compute_credits(log_paths=[mixed])
        self.assertEqual(res_mixed["consulted"], ["Hearth (Ember)", "Lantern (Wick)"])
        self.assertEqual(C.render_credits(res_mixed), "Consulted: Hearth (Ember), Lantern (Wick)\n")

    def test_audit_reply_catches_missed_invented_empty_and_false_live_credits(self):
        C = self._import_credits()
        log = os.path.join(self.tmp, "reads.txt")
        _write(log, "team/Shared/selves/self-hearth.csv\nteam/Shared/selves/self-lantern.csv\n")
        computed = C.compute_credits(log_paths=[log])

        good_reply = "Answer first.\n\nConsulted: Hearth (Ember), Lantern (Wick)\n"
        self.assertEqual(C.audit_reply(computed, good_reply), [])

        missed_reply = "Answer first.\n\nConsulted: Hearth (Ember)\n"
        errs = C.audit_reply(computed, missed_reply)
        self.assertTrue(any("missed" in e.lower() and "Lantern" in e for e in errs), errs)

        invented_reply = "Answer first.\n\nConsulted: Hearth (Ember), Lantern (Wick), Kite (Skye)\n"
        errs = C.audit_reply(computed, invented_reply)
        self.assertTrue(any("invented" in e.lower() and "Kite" in e for e in errs), errs)

        empty_cat_reply = "Answer first.\n\nConsulted: Hearth (Ember), Lantern (Wick)\nAgent created: none\n"
        errs = C.audit_reply(computed, empty_cat_reply)
        self.assertTrue(any("empty" in e.lower() for e in errs), errs)

        false_live_reply = "Answer first.\n\nConsulted: Hearth (Ember), Lantern (Wick)\nLive contribution: Hearth (Ember)\n"
        errs = C.audit_reply(computed, false_live_reply)
        self.assertTrue(any("live" in e.lower() for e in errs), errs)

    def test_cli_and_handover_credits_subcommand(self):
        log = os.path.join(self.tmp, "reads.txt")
        _write(log, "team/Shared/selves/self-hearth.csv\n")
        reply_ok = os.path.join(self.tmp, "reply_ok.md")
        _write(reply_ok, "Done.\n\nConsulted: Hearth (Ember)\n")
        reply_bad = os.path.join(self.tmp, "reply_bad.md")
        _write(reply_bad, "Done.\n\nConsulted: Hearth (Ember), Kite (Skye)\n")

        r1 = subprocess.run(
            [sys.executable, os.path.join(HERE, "credits.py"), "render", "--log", log],
            cwd=REPO, capture_output=True, text=True,
        )
        self.assertEqual(r1.returncode, 0, r1.stderr + r1.stdout)
        self.assertEqual(r1.stdout.strip(), "Consulted: Hearth (Ember)")

        r2 = subprocess.run(
            [sys.executable, os.path.join(HANDOVER_DIR, "handover.py"), "credits", "--log", log, "--check-reply", reply_ok],
            cwd=REPO, capture_output=True, text=True,
        )
        self.assertEqual(r2.returncode, 0, r2.stderr + r2.stdout)

        r3 = subprocess.run(
            [sys.executable, os.path.join(HANDOVER_DIR, "handover.py"), "credits", "--log", log, "--check-reply", reply_bad],
            cwd=REPO, capture_output=True, text=True,
        )
        self.assertNotEqual(r3.returncode, 0, "invented credit must fail --check-reply")

    def test_existing_determinism_checks_stay_green(self):
        self.assertEqual(D.problems(D.load()), [])


if __name__ == "__main__":
    unittest.main()
