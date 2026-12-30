"""Offline P71 regressions. No host commands, live credentials or installer actions."""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import connect
import derpy
import mirror
import share


class Boundaries(unittest.TestCase):
    def test_c58_01(self):
        self.assertFalse(share.home_net("fd00::1%zone"))
        plan = share.plan("fd00::1", "fd00::2")
        self.assertTrue(share.url(plan).startswith("http://[fd00::2]:"))
        with self.assertRaises(ValueError):
            share.firewall_commands(dict(plan, bind="fd00::2%zone"))

    def test_c58_02(self):
        plan = share.plan("192.168.1.2", "192.168.1.3")
        self.assertNotIn(plan["token"], share.offer_body(plan, "test"))
        for url in ("file:///test", "http://example.invalid/", "http://127.0.0.1:8775/"):
            self.assertIsNone(share.parse_offer("url=" + url + " for=192.168.1.2 box=test"))

    def test_c58_03(self):
        for path in ("/work/", "/dossier/", "/api/dossier", "//api/door", "/API/DOOR", "/api/./door"):
            self.assertTrue(share.is_denied(path), path)

    def test_c58_04(self):
        source = (HERE / "launchers/Make this PC a front door.bat").read_text()
        self.assertNotIn("%DERPY_REF%", source)
        self.assertIn("-cnotmatch", source)

    def test_home_01(self):
        page = (HERE / "home/index.html").read_text(encoding="utf-8")
        self.assertNotIn("${t.rows}", page)
        self.assertIn("Number(r[k])", page)
        handler = object.__new__(derpy.Home)
        handler._send = Mock()
        handler._file(derpy.REPO, "installer/home/derpy.svg")
        self.assertIn("sandbox", handler._send.call_args.args[3]["Content-Security-Policy"])

    def test_home_02(self):
        for n in ("-1", "bad"):
            h = object.__new__(derpy.Home)
            h.path = "/api/approve"
            h._host_ok = lambda: True
            h._send = Mock()
            h.headers = {"Content-Length": n, "X-Derpy-Token": "test"}
            h.token = "test"
            h.rfile = io.BytesIO(b"{}")
            with patch.object(derpy, "post"):
                h.do_POST()
            self.assertEqual(h._send.call_args.args[0], 400)
            self.assertEqual(h.rfile.tell(), 0)

    def test_home_03(self):
        source = (HERE / "derpy.py").read_text(encoding="utf-8")
        self.assertNotIn("rmdir /s /q", source)
        self.assertIn("Remove-Item -LiteralPath", source)

    def test_inst_01(self):
        with tempfile.TemporaryDirectory() as d, patch.object(derpy, "WORK", Path(d)), \
                patch.object(derpy, "load_config", return_value={"auto_update": False}):
            Path(d, ".derpy-update-request").touch()
            launch = Mock()
            derpy.requested_update(launch)
            launch.assert_not_called()
            with patch.object(derpy, "under_an_agent", return_value=True), patch.object(derpy, "save_config"), \
                    patch.object(derpy, "ensure_timer"), self.assertRaises(SystemExit):
                derpy.agents_cli(["--wake", "on", "claude"])

    def test_conn_01(self):
        for ext in ("pyw", "vbs", "hta", "exe", "lnk", "htm", "svg"):
            self.assertEqual(connect.file_kind(Path("sample." + ext)).get("check"), "hash")

    def test_conn_02(self):
        with tempfile.TemporaryDirectory() as d, patch.object(connect, "say") as say:
            root = Path(d)
            replies = root / ".sandbox/replies"
            replies.mkdir(parents=True)
            (replies / "claude-1.txt").write_text("unclaimed")
            connect.post_replies({}, root, root)
            say.assert_not_called()
            (root / "link-outbox").mkdir()
            (root / "link-outbox/a.json").write_text("[]")
            self.assertFalse(connect.flush({}, root, root))
            q = root / "publish-outbox/sample"
            q.mkdir(parents=True)
            (q / "request.csv").write_bytes(b"\xff")
            self.assertFalse(connect.publish_queue({}, root, root))

    def test_conn_03(self):
        with self.assertRaises(ValueError):
            mirror.validate_ref("--all")
        with self.assertRaises(SystemExit):
            connect.sandbox_cmd(["unknown-image"], HERE)
        with self.assertRaises(SystemExit):
            connect.sandbox_cmd(["--with", "codex-auth", "python"], HERE)

    def test_share_limits_failures_and_redacts_status(self):
        h = object.__new__(derpy.ShareHome)
        h.path = "/api/status"
        h.allowed = "192.168.1.2"
        h.client_address = (h.allowed, 1234)
        h._failures = []
        with patch.object(derpy.Home, "_send") as send:
            h._send(200, {"doctor": ["local"], "agents": ["local"], "work": str(derpy.WORK)})
            status = send.call_args.args[1]
            self.assertFalse(status["agents"])
            self.assertNotEqual(status["work"], str(derpy.WORK))
            for _ in range(int(share.setting("attempts"))):
                self.assertTrue(h._gate())
                h._send(401, "")
            self.assertFalse(h._gate())
            self.assertEqual(send.call_args.args[0], 429)
        self.assertTrue(share.is_denied("/api/postgres"))
        self.assertTrue(share.is_denied("/api/future"))
        self.assertFalse(share.is_denied("/work/exports/report.csv"))

    def test_receipts_follow_case_and_unknown_types_stay_out(self):
        with tempfile.TemporaryDirectory() as d:
            root, local = Path(d, "bus"), Path(d, "team")
            folder = root / "Discussions"
            folder.mkdir(parents=True)
            for name in ("Note.py", "new.unknown", "new.svg"):
                (folder / name).write_text("unverified")
            rows = [dict(part="discussions", folder="Discussions", keep="shared", max_mb="1", agent_files="code")]
            known = {"Discussions/note.py": {"a" * 64: {"sent"}}}
            held = []
            with patch.object(connect, "receipts", return_value=known):
                connect._team_in(rows, {}, root, local, held=held)
            self.assertEqual({name for name, digest in held}, {"Discussions/Note.py", "Discussions/new.svg"})
            self.assertFalse(list(local.rglob("*.*")))

    def test_pending_reply_is_consumed_once(self):
        with tempfile.TemporaryDirectory() as d, patch.object(connect, "say") as say:
            root = Path(d)
            (root / "agent-wake.json").write_text('{"codex":{"reply_of":12,"sandbox_reply":"codex-12.txt"}}')
            replies = root / ".sandbox/replies"
            replies.mkdir(parents=True)
            for i in range(2):
                (replies / "codex-12.txt").write_text("done")
                connect.post_replies({}, root, root)
            say.assert_called_once()

    def test_bad_offsets_and_empty_approvals(self):
        h = object.__new__(derpy.Home)
        h._send = Mock()
        h._host_ok = lambda: True
        h._authed = lambda q: True
        h.path = "/api/jobs/test?since=bad"
        with patch.dict(derpy.Job.jobs, {"test": Mock()}):
            h.do_GET()
        self.assertEqual(h._send.call_args.args[0], 400)
        with self.assertRaises(ValueError):
            derpy.post("/api/approve", b"{}", {"Content-Type": "application/json"})

    def test_ref_rules(self):
        for ref in ("-flag", "master\n", "a/../b"):
            self.assertFalse(derpy.valid_update_ref(ref))
        self.assertTrue(derpy.valid_update_ref("box/codex-beast/p71-installer-fixes"))
        self.assertIsNone(connect.MIRROR_PATTERN_OK.fullmatch("-flag"))


if __name__ == "__main__":
    unittest.main()
