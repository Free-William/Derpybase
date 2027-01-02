#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""C15 Grandma Gate install & agent-safety regression tests. Standard library only."""
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import connect  # noqa: E402
import derpy  # noqa: E402


class TestC15GrandmaGate(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_f01_derpy_agent_env_triggers_owner_only(self):
        """GG01/C15-F01: DERPY_AGENT=1 must be treated as an agent session by derpy.py."""
        clean = {k: v for k, v in os.environ.items() if k not in set(derpy.AGENT_ENV) | {"DERPY_AGENT", "DERPY_HEADLESS"}}
        clean["DERPY_AGENT"] = "1"
        with mock.patch.dict(os.environ, clean, clear=True):
            self.assertIn("DERPY_AGENT", derpy.AGENT_ENV)
            self.assertTrue(derpy.under_an_agent())
            for argv in (["uninstall", "--everything"], ["update", "--auto", "on"], ["agents", "--wake", "on"],
                         ["postgres", "url"], ["self-update"], ["update", "--refresh"]):
                with self.subTest(argv=argv), self.assertRaises(SystemExit) as ctx:
                    derpy.main(list(argv))
                self.assertIn("person's command", str(ctx.exception))

    def test_f02_write_agent_files_uses_write_in_work_no_symlink_follow(self):
        """GG03/C15-F02: write_agent_files must route every workspace write through connect.write_in_work."""
        work = self.root / "work"
        work.mkdir()
        called = []
        real_write = connect.write_in_work

        def spy(w, path, data, mode=None):
            called.append(Path(path).relative_to(work).as_posix())
            return real_write(w, path, data, mode=mode)

        with mock.patch.object(derpy, "WORK", work), \
                mock.patch.object(derpy, "load_config", return_value={}), \
                mock.patch.object(connect, "write_in_work", side_effect=spy), \
                mock.patch.object(connect, "stage_mirror_bridge"):
            derpy.write_agent_files(quiet=True)

        for rel in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".derpy/publish.sh"):
            self.assertIn(rel, called, "write_agent_files bypassed write_in_work for %s" % rel)
            self.assertTrue((work / rel).is_file())

    def test_f03_install_sh_reinstall_preserves_postgres_and_work(self):
        """GG05/C15-F03: install.sh must preserve saved postgres extra and custom work path on reinstall."""
        src = (HERE / "install.sh").read_text("utf-8")
        # ShellReinstall slice anchors must remain intact
        pos = src.index("# Nothing runs on its own")
        choices = src[pos:src.index("\n\n", pos)]
        self.assertIn("extras", choices)
        self.assertIn("work", choices)
        self.assertIn("CUR_PG", src)
        self.assertIn("CUR_WORK", src)

    def test_f04_installers_input_trim_case_and_flag_parity(self):
        """GG06-GG08/C15-F04: ps1 re-validates config work; both accept YES/trimmed ask & flag parity."""
        ps1 = (HERE / "install.ps1").read_text("utf-8-sig")
        sh = (HERE / "install.sh").read_text("utf-8")
        # GG06: ps1 re-validates $Work loaded from config.json
        after_cfg_work = ps1[ps1.index('$Work = $cfg["work"]'):ps1.index("New-Item -ItemType Directory")]
        self.assertRegex(after_cfg_work, r'\$Work\s+-match\s+\'\[&"%')
        # GG07: Ask/ask trim whitespace and install.sh accepts uppercase YES / env YES
        ask_ps1 = ps1[ps1.index("function Ask("):ps1.index('\nWrite-Host ""', ps1.index("function Ask("))]
        self.assertIn(".Trim()", ask_ps1)
        ask_sh = sh[sh.index("ask() {"):sh.index("fetch() {")]
        self.assertIn("tr '[:upper:]' '[:lower:]'", ask_sh)
        self.assertRegex(sh, r"YES\|true\|True\|TRUE|tr '\[:upper:\]' '\[:lower:\]'")
        # GG08: comma-separated DERPY_WITH in sh & -Postgres in ps1
        self.assertIn("tr ',' ' '", sh)
        param_block = ps1[ps1.index("param("):ps1.index("$ErrorActionPreference")]
        self.assertIn("[switch]$Postgres", param_block)

    def test_f05_uninstall_unschedules_and_preserves_reg_expand_sz(self):
        """GG09-GG10/C15-F05: uninstall calls unschedule() and preserves REG_EXPAND_SZ User PATH on Windows."""
        home = self.root / "home"
        work = self.root / "work"
        home.mkdir()
        work.mkdir()
        (home / ".derpybase-home").write_text("marker", "utf-8")
        run_cmds = []

        def fake_run(cmd, **kw):
            run_cmds.append((cmd, kw))
            return mock.Mock(returncode=0)

        env = dict(os.environ, APPDATA=str(self.root / "appdata"))
        env.pop("DERPY_NO_SCHEDULE", None)
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(Path, "home", return_value=self.root / "userhome"), \
                mock.patch.object(derpy, "HOME", home), \
                mock.patch.object(derpy, "WORK", work), \
                mock.patch.object(derpy, "PGDATA", work / "postgres-data"), \
                mock.patch.object(derpy, "MARKER", home / ".derpybase-home"), \
                mock.patch.object(derpy, "WINDOWS", True), \
                mock.patch.object(derpy.subprocess, "run", side_effect=fake_run), \
                mock.patch.object(derpy.subprocess, "Popen"), \
                mock.patch.object(connect, "unschedule") as unsched:
            derpy.uninstall(everything=False)

        unsched.assert_called_once()
        ps_calls = [(c, kw) for c, kw in run_cmds if c and str(c[0]).lower().startswith("powershell")]
        self.assertTrue(ps_calls)
        ps_cmd, ps_kw = ps_calls[0]
        joined = " ".join(ps_cmd)
        self.assertIn("DoNotExpandEnvironmentNames", joined)
        self.assertNotIn("SetEnvironmentVariable('Path'", joined)
        self.assertEqual(ps_kw.get("env", {}).get("DERPY_REMOVE_BIN"), str(home / "bin"))

    def test_f06_connect_path_normalization_in_place_link_and_validation(self):
        """GG11-GG13/C15-F06: connect expands/unquotes paths, joins link folder in place, rejects bad names."""
        drive = self.root / "My Drive"
        link_dir = drive / "DERPYBase Link"
        link_dir.mkdir(parents=True)
        home1 = self.root / "h1"
        home2 = self.root / "h2"
        # First box creates the link in drive
        c1 = connect.connect({}, home1, name="boxone", folder='"%s"' % drive, schedule_it=False, say=lambda *_: None)
        self.assertEqual(Path(c1["link_path"]).resolve(), link_dir.resolve())
        # Second box points directly at link_dir (quoted) -> must join IN PLACE, not nest DERPYBase Link/DERPYBase Link
        c2 = connect.connect({}, home2, name="boxtwo", folder='"%s"' % link_dir, schedule_it=False, say=lambda *_: None)
        self.assertEqual(Path(c2["link_path"]).resolve(), link_dir.resolve())
        self.assertFalse((link_dir / "DERPYBase Link").exists())
        # File instead of folder -> plain message
        not_dir = self.root / "file.txt"
        not_dir.write_text("hi", "utf-8")
        with self.assertRaises(SystemExit) as ctx_f:
            connect.connect({}, home2, name="boxtwo", folder=str(not_dir), schedule_it=False, say=lambda *_: None)
        self.assertIn("not a folder", str(ctx_f.exception).lower())
        # Punctuation-only name -> refused
        with self.assertRaises(SystemExit) as ctx_n:
            connect.connect({}, home2, name="!!!", folder=str(drive), schedule_it=False, say=lambda *_: None)
        self.assertIn("letter or digit", str(ctx_n.exception).lower())
        # Sub-minute wait says seconds, not "0 minutes"
        msgs = []
        empty = self.root / "empty-drive"
        empty.mkdir()
        with mock.patch.object(connect.time, "sleep"), \
                mock.patch.object(connect.time, "time", side_effect=[100.0, 200.0]):
            with self.assertRaises(SystemExit):
                connect.connect({}, home2, name="boxtwo", folder=str(empty), join=True, wait=30,
                                schedule_it=False, say=msgs.append)
        joined = "\n".join(msgs)
        self.assertIn("30 seconds", joined)
        self.assertNotIn("0 minutes", joined)
        # Dry-run makes no writes
        dry_home = self.root / "h_dry"
        plan = connect.connect({}, dry_home, name="boxthree", folder=str(link_dir), schedule_it=False,
                               say=lambda *_: None, dry_run=True)
        self.assertEqual(plan["action"], "join")
        self.assertFalse(dry_home.exists())

    def test_f07_owner_only_parity_and_agents_cli_fail_closed_and_json(self):
        """GG04/GG14-GG15/C15-F07: owner-only matches derpy.py; agents CLI rejects typos & supports JSON/dry-run."""
        with open(HERE / "owner-only.csv", newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        by_key = {(r["command"], r["match"]): r["who"] for r in rows}
        self.assertEqual(by_key.get(("agents", "has:--install")), "any-agent")
        self.assertEqual(by_key.get(("agents", "seq:--wake off")), "any-agent")
        self.assertEqual(by_key.get(("update", "has:--refresh")), "any-agent")
        # Typo / unknown app in agents --wake and --install fail closed without mutating config
        cfg = {"wake_apps": ["claude"]}
        with mock.patch.object(derpy, "under_an_agent", return_value=False), \
                mock.patch.object(derpy, "load_config", return_value=cfg), \
                mock.patch.object(derpy, "save_config") as save:
            with self.assertRaises(SystemExit):
                derpy.agents_cli(["--wake", "bogus"])
            with self.assertRaises(SystemExit):
                derpy.agents_cli(["--wake", "on", "not_a_real_agent"])
            with self.assertRaises(SystemExit):
                derpy.agents_cli(["--install", "not_a_real_agent"])
            save.assert_not_called()
        # --json and --setup --dry-run
        buf = io.StringIO()
        home = self.root / "home"
        home.mkdir()
        with mock.patch.object(sys, "stdout", buf), \
                mock.patch.object(derpy, "HOME", home), \
                mock.patch.object(derpy, "load_config", return_value={}):
            rc = derpy.agents_cli(["--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertIn("apps", parsed)
        self.assertTrue(parsed["apps"])
        buf2 = io.StringIO()
        work = self.root / "dry_work"
        with mock.patch.object(sys, "stdout", buf2), \
                mock.patch.object(derpy, "WORK", work), \
                mock.patch.object(derpy, "load_config", return_value={}):
            rc2 = derpy.agents_cli(["--setup", "--dry-run", "--json"])
        self.assertEqual(rc2, 0)
        parsed2 = json.loads(buf2.getvalue())
        self.assertTrue(parsed2["dry_run"])
        self.assertFalse(work.exists())

    def test_f08_grandma_ux_quick_mode_no_mid_install_ambush_and_recovery_hints(self):
        """GG16-GG17/C15-F08: quick mode <=2 prompts, 0 fresh mid-install prompts, recovery hint & 6-step doc."""
        import grandma_gate
        ps1 = (HERE / "install.ps1").read_text("utf-8-sig")
        sh = (HERE / "install.sh").read_text("utf-8")
        # Quick mode flags present
        self.assertIn("[switch]$Quick", ps1)
        self.assertIn("--quick", sh)
        # Recovery hint in corrupt config.json message in both
        self.assertIn("move it aside", ps1)
        self.assertIn("move it aside", sh)
        # Metrics from grandma_gate
        ps1_m = grandma_gate.extract_script_prompts(ps1, "ps1")
        sh_m = grandma_gate.extract_script_prompts(sh, "sh")
        self.assertLessEqual(ps1_m["quick_prompts"], 2)
        self.assertLessEqual(sh_m["quick_prompts"], 2)
        self.assertEqual(sh_m["fresh_mid_install_prompts"], 0)
        self.assertEqual(ps1_m["step_count"], 6)
        self.assertEqual(sh_m["step_count"], 6)

    def test_f09_u6_rows_and_grandma_gate_check_and_planted_violations(self):
        """GG02/GG18-GG19/C15-F09: U6 rows validate cleanly and catch planted drift/jargon/schema bugs."""
        import grandma_gate
        inv = grandma_gate.load_invariants()
        prm = grandma_gate.load_prompts()
        self.assertGreaterEqual(len(inv), 14)
        self.assertGreaterEqual(len(prm), 8)
        res = grandma_gate.check(HERE)
        self.assertTrue(res["ok"], res["problems"])
        # Planted violation: drop DERPY_AGENT from a copy of derpy.py
        copy_dir = self.root / "installer_copy"
        shutil.copytree(HERE, copy_dir, ignore=shutil.ignore_patterns("__pycache__", "test_*.py"))
        # Plant jargon into install.sh ask prompt + break owner-only.csv
        sh_p = copy_dir / "install.sh"
        sh_p.write_text(sh_p.read_text("utf-8").replace(
            'ask "Open Derpy Home now?" y', 'ask "Open Derpy Home via sudo chmod stderr?" y'), "utf-8")
        oo_p = copy_dir / "owner-only.csv"
        oo_p.write_text(oo_p.read_text("utf-8").replace(
            "agents,has:--install,any-agent", "agents,has:--install,headless"), "utf-8")
        bad_res = grandma_gate.check(copy_dir)
        self.assertFalse(bad_res["ok"])
        joined = "\n".join(bad_res["problems"])
        self.assertIn("jargon", joined.lower())
        self.assertIn("owner-only.csv", joined)

    def test_f10_cli_json_receipts_for_grandma_gate_and_doctor(self):
        """GG20/C15-F10: grandma_gate.py check --json and derpy doctor --json emit valid deterministic JSON."""
        import grandma_gate
        buf = io.StringIO()
        with mock.patch.object(sys, "stdout", buf):
            rc = grandma_gate.main(["check", "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["ok"])
        self.assertIn("metrics", data)
        # derpy doctor --json (offline mocked network_checks so test needs zero network)
        buf2 = io.StringIO()
        with mock.patch.object(sys, "stdout", buf2), \
                mock.patch.object(derpy, "doctor_checks", return_value=[{"name": "Python", "ok": True, "detail": "3.12", "fix": ""}]), \
                mock.patch.object(derpy, "network_checks", return_value=[]):
            rc2 = derpy.main(["doctor", "--json"])
        self.assertEqual(rc2, 0)
        doc_json = json.loads(buf2.getvalue())
        self.assertTrue(doc_json["ok"])
        self.assertIn("grandma_gate", doc_json)
        self.assertTrue(doc_json["grandma_gate"]["ok"])


if __name__ == "__main__":
    unittest.main()
