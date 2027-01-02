# SPDX-License-Identifier: Apache-2.0
"""C110 cross-lane security guards (CG-01..CG-11): L1 installer, L5 code paths, L4 pages, SEC-05 escapers.

Reads the canonical guard table tools/ci/c110-guards.csv and verifies every reproduced hole stays closed.
Run: python tools/ci/test_c110_guards.py
"""
import csv
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "installer"))
sys.path.insert(0, str(ROOT / "kernel"))
sys.path.insert(0, str(ROOT / "modules" / "get-derpy"))
sys.path.insert(0, str(ROOT / "modules" / "desktop"))
sys.path.insert(0, str(ROOT / "modules" / "library"))
sys.path.insert(0, str(ROOT / "tools" / "ci"))


class C110Guards(unittest.TestCase):
    def test_guard_table_rows_are_well_formed(self):
        with open(ROOT / "tools" / "ci" / "c110-guards.csv", newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        ids = [r["guard_id"] for r in rows]
        self.assertEqual(ids, ["CG-%02d" % i for i in range(1, 12)])
        self.assertTrue(all(r["lane"] in ("L1", "L4", "L5", "SEC-05") and r["why"].strip() for r in rows))

    def test_cg01_canonical_ref_ok_across_all_l1_validators(self):
        import connect, derpy, mirror
        bad = ["", "-opt", ".hidden", "_lead", "/abs", "a..b", "a//b", "a/", "a.", "a./b",
               "a.lock", "a.LOCK", "a.lock/b", "a.LOCK/b", "foo/-bar", "foo/.bar", "foo/_bar", "a b", "a\nb"]
        good = ["master", "box/antigravity-derpy/c110-fix", "v0.3.9", "claude/sec-l1_installer", "a1234567"]
        for ref in bad:
            self.assertFalse(mirror.ref_ok(ref), ref)
            self.assertFalse(connect.ref_ok(ref), ref)
            self.assertFalse(derpy.ref_ok(ref), ref)
            self.assertFalse(derpy.valid_update_ref(ref), ref)
            with self.assertRaises(ValueError, msg=ref):
                mirror.validate_ref(ref)
        for ref in good:
            self.assertTrue(mirror.ref_ok(ref), ref)
            self.assertTrue(connect.ref_ok(ref), ref)
            self.assertTrue(derpy.ref_ok(ref), ref)
            mirror.validate_ref(ref)
        # Verify shell/PowerShell ref rules also reject intermediate .lock and trailing-dot segments
        sh_text = (ROOT / "installer" / "install.sh").read_text("utf-8")
        pub_text = (ROOT / "installer" / "publish.sh").read_text("utf-8")
        ps1_text = (ROOT / "installer" / "install.ps1").read_text("utf-8")
        self.assertIn("[Ll][Oo][Cc][Kk]/*", sh_text)
        self.assertIn("[Ll][Oo][Cc][Kk]/*", pub_text)
        self.assertIn("*./*", sh_text)
        self.assertIn("*./*", pub_text)
        self.assertIn('ToLowerInvariant().EndsWith(".lock")', ps1_text)

    def test_cg01_ref_ok_does_not_grow_sys_path(self):
        import connect, derpy, mirror
        derpy.ref_ok("master")
        connect.ref_ok("master")
        before = list(sys.path)
        for _ in range(1000):
            self.assertTrue(derpy.ref_ok("master"))
            self.assertTrue(connect.ref_ok("master"))
            self.assertTrue(derpy.valid_update_ref("master"))
            self.assertTrue(mirror.ref_ok("master"))
        self.assertEqual(sys.path, before)

    def test_cg02_owner_only_covers_host_privileged_and_shares_cli_parsers(self):
        import derpy
        for argv in (["link-tick"], ["mirror", "sync"], ["voices", "--run"]):
            self.assertTrue(derpy.owner_only(argv[0], argv[1:], headless=True), argv)
        self.assertTrue(derpy.owner_only("postgres", ["url"], headless=False))
        # After '--', '--file' is message text, never a file flag
        self.assertEqual(derpy.owner_only("say", ["--from", "codex", "--", "--file", "/etc/passwd"], headless=True), "")
        # publish --body-file outside workspace still refused; --title swallowing '--body-file' is not a file read
        self.assertTrue(derpy.owner_only("publish", ["--from", "codex", "n", "--body-file", str(pathlib.Path.home() / "outside.md")], headless=False))
        self.assertEqual(derpy.owner_only("publish", ["--from", "codex", "n", "--title", "--body-file"], headless=False), "")

    def test_cg03_install_ps1_path_guard_and_content_disposition(self):
        ps1 = (ROOT / "installer" / "install.ps1").read_text("utf-8")
        self.assertIn('[&"%^|<>`\\r\\n]', ps1)
        derpy_src = (ROOT / "installer" / "derpy.py").read_text("utf-8")
        self.assertNotIn('attachment; filename="%s"\' % p.name', derpy_src)
        self.assertIn("safe_name", derpy_src)

    def test_cg04_semantic_layer_ddl_quotes_unsafe_attributes(self):
        import semantic_demo as demo, semantic_layer as sl
        conn, _ = demo.build()
        bad_ts = 'x_inj" TEXT, pwned_ts TEXT, "z'
        sid = conn.execute("SELECT stmt_id FROM store WHERE entity LIKE 'member:%' AND attr = 'sex' AND superseded_at IS NULL LIMIT 1").fetchone()[0]
        conn.execute("UPDATE store SET attr = ? WHERE stmt_id = ?", (bad_ts, sid))
        sl.admit_rows(conn, "b-ts-c110", [("kind:member", sl.P + "series_on", "sex"), ("kind:member", sl.P + "series_window", "2026-01|2026-01")],
                      "2026-06-01T00:00:00Z", origin="observed", source="test")
        sl.build_timeseries(conn, "member", "2026-06-01T00:00:00Z")
        cols = [r[1] for r in conn.execute("PRAGMA table_info(ts_member)")]
        self.assertIn(bad_ts, cols)
        self.assertNotIn("pwned_ts", cols)

        conn2, _ = demo.build()
        bad_obt = 'x_obt" TEXT, pwned_obt TEXT, "z'
        sid2 = conn2.execute("SELECT stmt_id FROM store WHERE entity LIKE 'hwclm:%' AND attr = 'bill_kind' AND superseded_at IS NULL LIMIT 1").fetchone()[0]
        conn2.execute("UPDATE store SET attr = ? WHERE stmt_id = ?", (bad_obt, sid2))
        sl.build_obt(conn2, "hwclm", {"member": ["sex"]}, "service_date", "2099-05-01T00:00:00Z", name="obt_c110")
        cols2 = [r[1] for r in conn2.execute("PRAGMA table_info(obt_c110)")]
        self.assertIn(bad_obt, cols2)
        self.assertNotIn("pwned_obt", cols2)

    def test_cg05_get_derpy_blocks_ads_cmd_wrapper_extra_meta_and_newlines(self):
        import get_derpy as gd
        calls = []
        real_which, real_run = gd.shutil.which, gd.subprocess.run
        gd.subprocess.run = lambda *a, **k: calls.append(a)
        try:
            gd.shutil.which = lambda name: "C:/Users/x/probe.cmd::$DATA"
            self.assertIn("refused", gd.run("probe '\"x\\\" & whoami'"))
            gd.shutil.which = lambda name: "C:/Users/x/probe.cmd"
            for payload in ("'a;b'", "'a)whoami'", "'a(b'", "'a\x1ab'"):
                self.assertIn("refused", gd.run("probe " + payload), payload)
            self.assertEqual(calls, [])
        finally:
            gd.shutil.which, gd.subprocess.run = real_which, real_run
        for bad_cmd in ("echo 'hi\nwhoami'", "echo 'hi\rwhoami'", "echo 'hi\x00x'"):
            with self.assertRaises(ValueError):
                gd.argv_of(bad_cmd)

    def test_cg06_workflow_runs_parser_and_untrusted_expressions(self):
        import test_audit3_workflows as tw
        sample = "jobs:\n  t:\n    steps:\n      - run: |2\n          echo ${{ github.head_ref }}\n      - run: |+\n          echo ${{ github.event.pull_request.title }}\n"
        got = tw.runs(sample)
        self.assertEqual(len(got), 2)
        self.assertTrue(all(tw.UNTRUSTED_EXPR.search(r) for r in got))

    def test_cg07_desktop_csp_refuses_case_tail_duplicate_and_object_bypasses(self):
        import gen
        base = gen.merged("derpy")
        bad_csps = [
            "default-src 'none'; script-src 'UNSAFE-EVAL'; base-uri 'none'; form-action 'none'",
            "default-src 'none' https://evil.example; base-uri 'none' https://evil.example; form-action 'none' https://evil.example",
            "default-src 'none'; object-src https://evil.example; base-uri 'none'; form-action 'none'",
            "base-uri 'self'; base-uri 'none'; default-src 'none'; form-action 'none'",
        ]
        for csp in bad_csps:
            rows = [dict(r) for r in base if not (r["kind"] == "security" and r["key"] == "csp")]
            rows.append({"kind": "security", "key": "csp", "label": "", "value": csp, "note": ""})
            with self.assertRaises(ValueError, msg=csp):
                gen.build(rows, "derpy")

    def test_cg08_music_inside_refuses_drive_relative_and_supports_root(self):
        import music
        tmp = tempfile.mkdtemp(prefix="c110_music_test_")
        try:
            for bad in ("C:evil.xml", "foo:stream", "bad.", "bad ", "a\x00b", "a\nb"):
                with self.assertRaises(ValueError, msg=bad):
                    music.inside(tmp, bad)
            drive = os.path.splitdrive(tmp)[0]
            if drive:
                self.assertEqual(music.inside(drive + os.sep, "ok.xml"), os.path.realpath(os.path.join(drive + os.sep, "ok.xml")))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_cg09_cg10_byom_module_pin_and_home_safe_href(self):
        byom_src = (ROOT / "semantic-layer" / "ux" / "byom" / "byom.js").read_text("utf-8")
        m = re.search(r"const pinnedModuleUrl = .*?^};", byom_src, re.S | re.M)
        self.assertIsNotNone(m)
        js = (m.group(0) + "\nconst bad = ['https://evil.com/pwn.js?x=@0.2.80','https://user@evil.com/x@1.2.3',"
              "'https://esm.run/@mlc-ai/web-llm@0.2.80/../../evil.js?@0.0.1','https://esm.run/@mlc-ai/web-llm@0.2.80#evil@1.0.0',"
              "'https://evil.com/foo bar@1.2.3','http://esm.run/x@1.2.3'];\n"
              "const good = ['https://esm.run/@mlc-ai/web-llm@0.2.80'];\n"
              "console.log(JSON.stringify({bad: bad.filter(pinnedModuleUrl), good: good.filter(pinnedModuleUrl)}));")
        res = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(res["bad"], [])
        self.assertEqual(res["good"], ["https://esm.run/@mlc-ai/web-llm@0.2.80"])

        home_src = (ROOT / "installer" / "home" / "index.html").read_text("utf-8")
        m2 = re.search(r"function safeHref\(raw\) \{.*?\n\}", home_src, re.S)
        self.assertIsNotNone(m2)
        js2 = (m2.group(0) + "\nconsole.log(JSON.stringify(['javascript:alert(1)','data:text/html,x','//evil.com','/app/x.html','https://ok.example'].map(safeHref)));")
        res2 = json.loads(subprocess.run(["node", "-e", js2], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(res2, ["#", "#", "#", "/app/x.html", "https://ok.example"])


if __name__ == "__main__":
    unittest.main()
