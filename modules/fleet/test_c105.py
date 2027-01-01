"""Regression contracts for C105-B, using only local fixtures."""
import os
import shutil
import subprocess
import unittest
from unittest.mock import MagicMock, patch
import tempfile
from test_fleet import new_bus, ask, host, sb, fold
import box


class Contracts(unittest.TestCase):
    def test_listing(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                sb.ListingBus("", d).write("invalid", b"")

    def test_activation(self):
        vm = dict(host="box:beast", cpus="1", mem_mb="1024", want="running")
        row = dict(entity="vm:a", attr="kind", value="vm")
        self.assertTrue(sb.fleet_caps([row], {"vm:a":vm}, 0))

    def test_model(self):
        with self.assertRaises(ValueError):
            box.Seed("local", 8000, "invalid name")

    def test_revocation(self):
        bus, c = new_bus()
        ask(bus, c)
        h = host(bus)
        c.step()
        h.tick(now=c.t)
        member = "vm-beast-1"
        token = h.token_for(member)
        self.assertEqual(h.member_for(token), member)
        name, data = sb.encode(member, 1, "genesis", c.step(), [])
        self.assertIsNone(h.mirror.drop(member, name, data))
        sb.publish(bus, "beast-claude", [("member:" + member, "writer", "no", "observed")], written_at=c.step())
        ents = fold(bus)[1]
        self.assertEqual(ents["member:" + member]["writer"], "no")
        self.assertIsNone(h.member_for(token))
        self.assertIsNone(h.seed(token))
        self.assertTrue(h.mirror.drop(member, name, data))
        self.assertEqual(h.take_in(ents), [])
        h.prune_tokens(ents)
        self.assertNotIn(member, h._tokens())
        with self.assertRaises(ValueError):
            h.token_for(member)

    def test_read_and_replace_share_lock(self):
        bus, _ = new_bus()
        h = host(bus)
        h.token_lock = MagicMock()
        h._save_tokens({})
        h.token_lock.__enter__.assert_called_once()
        h.token_lock.reset_mock()
        self.assertEqual(h._tokens(), {})
        h.token_lock.__enter__.assert_called_once()

    def test_failed_save_leaves_previous_file_only(self):
        bus, _ = new_bus()
        h = host(bus)
        h._save_tokens({})
        before = set(os.listdir(h.home))
        with patch("os.replace", side_effect=PermissionError), self.assertRaises(PermissionError):
            h._save_tokens({"fixture": "local"})
        with self.assertRaises(TypeError):
            h._save_tokens({"fixture": object()})
        self.assertEqual(set(os.listdir(h.home)), before)
        self.assertEqual(h._tokens(), {})

    @unittest.skipUnless(shutil.which("sh"), "requires a POSIX shell")
    def test_archive_cleanup_preserves_resident_failure_notice(self):
        start = box.USER_DATA.index("        (\n          archive=")
        part = box.USER_DATA[start:box.USER_DATA.index("        id ollama", start)]
        # Stub every external setup command. Fail during download or after extraction.
        script = """
set -e
trap 'echo notice' EXIT
mktemp() { echo fixture; }
rm() { echo cleanup; }
curl() { return "CURL_STATUS"; }
sha256sum() { cat >/dev/null; }
tar() { echo extracted; }
""" + part + "exit 7"
        for status in (0, 1):
            result = subprocess.run(["sh", "-c", script.replace("CURL_STATUS", str(status))],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, status or 7)
            self.assertEqual(result.stdout.splitlines(), ([] if status else ["extracted"]) + ["cleanup", "notice"])

    def test_empty_approval(self):
        bus, _ = new_bus()
        h = host(bus)
        self.assertFalse(h.allowed("unassigned"))
