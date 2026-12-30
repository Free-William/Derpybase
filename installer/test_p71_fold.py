"""Offline checks for the Windows review of PR 121."""
import base64
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import connect
import derpy
import share


class Review(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_process_log_keeps_the_higher_number(self):
        rows = connect.team_rows()
        installed = self.root / "modules/process-log/PROCESS.md"
        installed.parent.mkdir(parents=True)
        team = self.root / "team"
        team.mkdir()
        dest = team / "PROCESS.md"
        with patch.object(connect, "REPO", self.root), patch.object(connect, "team_talk", return_value="summary"):
            for source, shared, replace in [(63, 66, False), (99, 100, False), (100, 99, True),
                                            (66, 66, True), (None, 66, False)]:
                with self.subTest(source=source, shared=shared):
                    installed.write_bytes(b"unknown" if source is None else
                                          f"Log. Latest: **#{source}** (installed)".encode())
                    before = f"Log. Latest: **#{shared}** (shared)\r\n".encode()
                    dest.write_bytes(before)
                    made = connect._team_made({}, rows, team, self.root, self.root)
                    self.assertEqual(dest.read_bytes(), installed.read_bytes() if replace else before)
                    self.assertEqual("PROCESS.md" in made, replace)

    def test_shared(self):
        src, dst = self.root / "src", self.root / "team"
        for folder in ("Process", "Shared/derpybase", "Shared/selves", "Process/wakes", "Process/majordomo"):
            base = src / folder
            base.mkdir(parents=True, exist_ok=True)
            for ext in ("exe", "py", "vbs", "svg", "unknown", "csv"):
                p = base / ("sample." + ext)
                p.write_text("sample")
                os.utime(p, (100, 100))
        (src / "switchboard.html").write_text("generated")
        connect._team_in(connect.team_rows(), {"link_name": "test"}, src, dst)
        self.assertEqual(sorted(p.suffix for p in dst.rglob("*") if p.is_file()), [".csv"] * 5 + [".html"])

    def test_literals(self):
        for mark in "‘’‚‛":
            value = "A" + mark + "B"
            with patch.object(connect, "system", return_value="windows"), patch.object(connect, "find_runner", return_value=value):
                self.assertNotIn(mark, connect.open_sign_in({}, launch=False)[-1])
            literal = share.ps_literal(value)
            self.assertEqual(base64.b64decode(literal.split("'")[1]).decode(), value)
            self.assertNotIn(mark, share.quote(["netsh", value]))
        self.assertIn("'O''Brien'", share.quote(["netsh", "O'Brien"]))

    def test_queue(self):
        box = self.root / "link-outbox"
        box.mkdir()
        target = self.root / "data"
        target.write_text('{"text":"sample"}')
        try:
            (box / "a.json").symlink_to(target)
        except OSError as exc:
            self.skipTest(str(exc))
        with patch.object(connect, "_send") as send:
            connect.flush({}, self.root, self.root)
            send.assert_not_called()
        q = self.root / "publish-outbox/sample"
        q.mkdir(parents=True)
        (q / "request.csv").write_text("key,value\nname,sample\n")
        for name in ("body.md", "changes.patch", "changes.bundle", "request.csv"):
            p = q / name
            p.unlink(missing_ok=True)
            p.symlink_to(target)
            with patch.object(connect, "push_rule") as rule:
                connect.publish_queue({}, self.root, self.root)
                rule.assert_not_called()
            p.unlink()

    def test_install(self):
        with patch.object(derpy, "under_an_agent", return_value=True), patch.object(connect, "runners", return_value=[]), self.assertRaises(SystemExit):
            derpy.agents_cli(["--install"])

    def test_family(self):
        plan = share.plan("192.168.1.2", "192.168.1.3")
        self.assertFalse(share.valid_offer({"box": "test", "for": "fd00::1", "url": share.endpoint(plan)}, "test"))
        for change in ({"port": True}, {"for": "fd00::1"}):
            with self.assertRaises(ValueError):
                share.firewall_commands(dict(plan, **change))

    def test_invalid(self):
        box = self.root / "link-outbox"
        box.mkdir()
        (box / "bad.json").write_text("[]")
        (box / "ok.json").write_text('{"text":"ok"}')
        with patch.object(connect, "_send", return_value="ok"):
            self.assertEqual(connect.flush({}, self.root, self.root), {"ok.json": "ok"})
        self.assertEqual([p.suffix for p in box.iterdir()], [".invalid"])

    def test_ref(self):
        self.assertFalse(derpy.valid_update_ref("release."))
