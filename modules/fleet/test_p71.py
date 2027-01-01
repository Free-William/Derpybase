# SPDX-License-Identifier: Apache-2.0
"""Local contract tests for switchboard and fleet. No real VMs or services."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_fleet import sb, fleet, new_bus, ask, fold, host, T0
from ask_ids import Journal
import box


class Contracts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_sw01_csv_clock(self):
        name, data = sb.encode("codex", 1, "genesis", sb.utc(T0), [("msg:codex/1", "body", "ok", "supplied")])
        quoted = data.replace(b",seen,", b',"seen",')
        self.assertEqual(sb.seen_of(quoted), 1)
        self.assertEqual(sb.seen_of(data + data.splitlines(keepends=True)[1]), 0)

    def test_sw02_positive_capacity(self):
        bus, clock = new_bus()
        ask(bus, clock, cpus=0)
        self.assertNotIn("vm:codex/box1", fold(bus)[1])

    def test_sw02_resumption(self):
        grant = dict(id="grant:g", kind="grant", may="run-vms", box="box:b", max_cpus="2", max_mem_mb="512", max_vms="1")
        vm = dict(kind="vm", host="box:b", want="gone", cpus="3", mem_mb="512")
        rows = [dict(entity="vm:x/1", attr="want", value="running")]
        self.assertTrue(sb.fleet_caps(rows, {"grant:g": grant, "vm:x/1": vm}, T0))

    def test_sw02_grant_counts_the_whole_batch(self):
        bus, clock = new_bus(max_vms=1)
        grant = dict(home="community:workshop", box="box:beast")
        rows = []
        for member in ("vm-beast-1", "vm-beast-2"):
            rows.extend(fleet.mint_rows(member, grant, {"provider": "fake", "image": "local"}, "2026-12-04"))
        sb.publish(bus, "beast-claude", rows, written_at=clock.step())
        members = [e for key, e in fold(bus)[1].items() if key.startswith("member:vm-beast-")]
        self.assertEqual([e["family"] for e in members if e.get("writer") == "yes"], ["tool"])

    def test_sw03_account_for_labels(self):
        batch = sb.encode("codex", 1, "genesis", sb.utc(T0), [("msg:codex/1", "body", "ok", "supplied")])
        with patch.object(sb, "BATCH_MAX", 10), self.assertRaises(ValueError):
            sb.decode(*batch)

    def test_sw04_bus_names(self):
        with self.assertRaises(ValueError):
            sb.FolderBus(self.root).write("notes.txt", b"")

    def test_sw05_local_claim(self):
        key = "work:codex/1"
        claim = dict(entity=key, attr="owner", value="member:codex")
        staged = {key: [claim, dict(entity=key, attr="tier", value="local")]}
        self.assertTrue(sb.scope_problem(claim, "codex", "will", {}, T0, staged, {}))

    def test_sw06_attempt(self):
        journal = Journal(self.root / "asks.db")
        journal.move("1", "worker", "ready")
        self.assertIsNone(journal.move("1", "worker", "claim"))
        journal.move("1", "worker", "claim", attempt=1)
        self.assertEqual(journal.move("1", "worker", "recover", attempt=1, result_ref="worker stopped")["state"], "failed")

    def test_sw06_cache(self):
        bus = sb.FolderBus(self.root)
        with patch.object(sb, "_code_key", side_effect=["one", "two"]):
            self.assertIsNot(sb.fold_bus(bus), sb.fold_bus(bus))

    def test_fl01_length_contract(self):
        from email.message import Message
        from unittest.mock import Mock
        handler = Mock(path="/bus/entry", headers=Message())
        handler._member.return_value = "member"
        fleet.RelayHandler.do_PUT(handler)
        handler._send.assert_called_once_with(400)
        handler.rfile.read.assert_not_called()

    def test_fl02_mirror_listing(self):
        mirror = fleet.Mirror(self.root)
        self.assertEqual(mirror.update([dict(name="notes.txt", data=b"", at=T0, id="1")]), [])

    def test_fl03_failed_create_releases_slot(self):
        bus, clock = new_bus(max_vms=1)
        ask(bus, clock)
        h = host(bus)
        with patch.object(h.provider("fake"), "create", side_effect=OSError("unavailable")):
            clock.step()
            h.tick(now=clock.t)
        self.assertEqual(fold(bus)[1]["member:vm-beast-1"]["writer"], "no")

    def test_fl04_paths(self):
        with patch.object(box, "BOX", "My, VMs"), patch.object(box, "accel", return_value=("tcg", "")):
            args = box.qemu_cmd(dict(port=12000, cpus=1, mem_mb=512, seed_token="fixture"), 12001)
        self.assertIn("My,, VMs", args[args.index("-drive") + 1])


if __name__ == "__main__":
    unittest.main()
