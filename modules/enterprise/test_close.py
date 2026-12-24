# SPDX-License-Identifier: Apache-2.0
import csv
import gzip
import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import close


class Close(unittest.TestCase):
    month = "2025-01"

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "staging" / self.month
        self.folder.mkdir(parents=True)
        (self.root / "answer_key").mkdir()
        with gzip.open(self.root / "answer_key/busters_planted.csv.gz", "wt") as f:
            f.write("delivery_month,buster,feed,detail\n,B31,MCD_ROSTER,twin\n2025-01,B14,MCD_ROSTER,term\n")
        self.roster = ["medicaid_id,maintenance_type,eligibility_start,eligibility_end,rate_cell"] + [
            "M%d,030,2024-01-01,9999-12-31,A" % i for i in (1, 2, 3, 4, 4, 5)]
        self.cap = ["remittance_id,medicaid_id,payment_month,coverage_month,rate_cell,capitation_amount,adjustment_reason",
                    "r1,M1,2025-01,2025-01,A,10.00,", "r2,M2,2025-01,2025-01,A,20.01,",
                    "r3,M3,2025-01,2025-01,B,40.00,", "r4,M4,2025-01,2025-01,A,40.00,",
                    "r6,M6,2025-01,2025-01,A,40.00,", "r7,M1,2025-01,2024-12,A,-10.00,retro"]
        self.drop()

    def drop(self):
        with (self.folder.parent / "MANIFEST.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow("delivery_month feed file rows bytes sha256".split())
            for name, lines in (("MCD_ROSTER", self.roster), ("CAP_820", self.cap)):
                data = ("\n".join(lines) + "\n").encode()
                (self.folder / name).write_bytes(data)
                w.writerow([self.month, name, name, len(lines)-1, len(data), hashlib.sha256(data).hexdigest()])

    def test_handoff(self):
        rows = close.config("close-steps")
        rows[3]["done_by"] = "person"
        def replay(decisions=None):
            return close.run(self.root, self.month, decisions, rows)
        paused = replay()
        self.assertNotIn("dashboard", paused)
        self.assertEqual(paused["waiting"]["step"], "refresh")
        approved = {"refresh": paused["waiting"]["digest"]}
        result = replay(approved)
        self.assertEqual(result, close.run(self.root, self.month))
        self.assertEqual(result["waiting"]["step"], "sign")
        approved["sign"] = {"digest": result["waiting"]["digest"], "by": "user:sam"}
        done = replay(approved)
        self.assertEqual(done["signed"], approved["sign"]["digest"])
        self.assertEqual(done["signed_by"], "user:sam")
        self.cap[1] = self.cap[1].replace("10.00", "11.00")
        self.drop()
        self.assertEqual(replay(approved)["waiting"]["step"], "refresh")
        rows[-1]["done_by"] = "tool"
        with self.assertRaisesRegex(ValueError, "sign: assignment"):
            replay({"refresh": replay()["waiting"]["digest"]})

    def test_digest_is_the_same_on_any_box(self):
        # Box run E4 found the review digest moved between runs: it held the drop's folder path.
        rows = close.config("close-steps")
        rows[3]["done_by"] = "person"
        first = close.run(self.root, self.month, None, rows)["waiting"]["digest"]
        with TemporaryDirectory() as other:
            moved = Path(other) / "elsewhere"
            import shutil
            shutil.copytree(self.root, moved)
            self.assertEqual(close.run(moved, self.month, None, rows)["waiting"]["digest"], first)
        self.cap[1:] = reversed(self.cap[1:])   # a reordered file is a different delivery, so it signs differently
        self.drop()
        self.assertNotEqual(close.run(self.root, self.month, None, rows)["waiting"]["digest"], first)

    def test_one_handoff_row_moves_refresh_to_a_person(self):
        from unittest import mock
        real = close.config
        move = [{"task_kind": "close", "step": "refresh", "done_by": "person", "since": "", "why": "look first"}]
        with mock.patch.object(close, "config", lambda n: move if n == "close-handoffs" else real(n)):
            self.assertEqual(close.run(self.root, self.month)["waiting"]["step"], "refresh")
        bad = [{"task_kind": "close", "step": "nope", "done_by": "person", "since": "", "why": ""}]
        with mock.patch.object(close, "config", lambda n: bad if n == "close-handoffs" else real(n)):
            with self.assertRaisesRegex(ValueError, "no such step"):
                close.run(self.root, self.month)
        tool_sign = [{"task_kind": "close", "step": "sign", "done_by": "tool", "since": "", "why": ""}]
        with mock.patch.object(close, "config", lambda n: tool_sign if n == "close-handoffs" else real(n)):
            with self.assertRaisesRegex(ValueError, "sign: assignment refused"):
                close.run(self.root, self.month)

    def test_conservation(self):
        s = close.run(self.root, self.month)
        cells = s["dashboard"].pop("by_rate_cell")
        self.assertEqual(s["dashboard"], dict(month=self.month, capitation=30.01, months=2, pmpm=15.00))
        self.assertEqual([(r["rate_cell"], r["capitation"], r["months"], r["pmpm"]) for r in cells], [("A", 30.01, 2, 15.00)])
        self.assertEqual([t["member"] for t in s["tickets"]], ["M3", "M4", "M5", "M6"])
        self.assertEqual([t["reason"] for t in s["tickets"]], ["rate cell mismatch",
                         "missing or duplicate 834", "missing or duplicate 820", "missing or duplicate 834"])
        self.assertEqual([h[2] for h in s["holds"][:2]], ["B31", "B14"])
        self.assertEqual(s["holds"][2][:2], ("820", 7))
        for source, side in (("MCD_ROSTER", "roster"), ("CAP_820", "payments")):
            side_id = "834" if side == "roster" else "820"
            self.assertEqual(len(s[source]), len(s["matched"]) + sum(len(t[side]) for t in s["tickets"])
                             + sum(h[0] == side_id for h in s["holds"]))
        self.cap.append(self.cap[1])
        self.drop()
        with self.assertRaisesRegex(ValueError, "reconcile: .*repeated"):
            close.run(self.root, self.month)
        (self.folder / "CAP_820").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "receive: manifest"):
            close.run(self.root, self.month)

    def test_empty_and_runout(self):
        self.cap = self.cap[:1]
        self.drop()
        s = close.run(self.root, self.month)
        self.assertIsNone(s["dashboard"]["pmpm"])
        self.assertEqual(len(s["tickets"]), 5)
        with self.assertRaisesRegex(ValueError, "receive: outside service window"):
            close.run(self.root, "2026-12")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            close.run(self.root, self.month, steps=close.config("close-steps")[:-1])

    def test_every_principal(self):
        tickets = close.run(self.root, self.month)["tickets"]
        snap = close.policy()
        expected = {"user:cog": {"M3", "M5"}, "user:bolt": {"M4", "M6"},
                    "user:relay": {"•••"}, "user:sam": set()}
        self.assertEqual(set(snap.principals()), set(expected))
        for p in snap.principals():
            output = self.root / p[5:]
            page = Path(close.tracker(tickets, p, output)).read_text()
            data = json.loads((output / "store.json").read_text())
            values = {r["value"] for r in data["store"] if r["attr"] == "requester"}
            self.assertEqual(values, expected[p])
            actual = {r["entity"] for r in data["store"] if r["attr"] == "title"}
            oracle = set()
            for i, t in enumerate(tickets, 1):
                key = "ticket:GW-%05d" % i
                owner = "user:cog" if t["member"] in ("M3", "M5") else "user:bolt"
                if snap.row_decision(p, "ticket", key, dict(t, owner=owner))["visible"]:
                    oracle.add(key)
                if t["member"] not in expected[p]:
                    self.assertNotIn('"' + t["member"] + '"', page)
            self.assertEqual(actual, oracle)
        self.assertEqual(close.project(tickets, "unknown", snap), {})

    def test_whitespace_rate_cell_held_not_crash(self):
        # ENT-01: whitespace-only rate_cell must be held at intake, never reaching refresh() -> HOLD-BLANK.
        self.roster = [self.roster[0], "M1,030,2024-01-01,9999-12-31,   "]
        self.cap = [self.cap[0], "r1,M1,2025-01,2025-01,   ,10.00,"]
        self.drop()
        s = close.run(self.root, self.month)
        self.assertEqual(s["waiting"]["step"], "sign")
        self.assertEqual(s["matched"], [])
        self.assertEqual(s["dashboard"]["months"], 0)
        self.assertTrue(any(h[0] == "834" and h[1] == 2 for h in s["holds"]))
        self.assertTrue(any(h[0] == "820" and h[1] == 2 for h in s["holds"]))

    def test_invalid_roster_date_held_not_crash(self):
        # ENT-02: a single invalid calendar date or short row in MCD_ROSTER is held as an 834 hold; valid rows still close.
        self.roster = [
            self.roster[0],
            "M1,030,2024-01-01,9999-12-31,A",
            "M2,030,2024-01-01,2025-02-30,A",
            "M7,030,2025-01-01",
        ]
        self.cap = [self.cap[0], "r1,M1,2025-01,2025-01,A,10.00,"]
        self.drop()
        s = close.run(self.root, self.month)
        self.assertEqual(s["waiting"]["step"], "sign")
        self.assertEqual(len(s["matched"]), 1)
        self.assertEqual(s["matched"][0][0], "M1")
        self.assertTrue(any(h[0] == "834" and h[1] == 3 for h in s["holds"]))
        self.assertTrue(any(h[0] == "834" and h[1] == 4 for h in s["holds"]))

    def test_auxiliary_manifest_row_count_verified(self):
        # ENT-03: MANIFEST.csv row count must be present and accurate for every CSV file listed, not just MCD_ROSTER and CAP_820.
        extra = ("CLAIMS_837", "CLAIMS_837.csv", ["id,val", "1,x", "2,y"])
        for bad_count in (999999, ""):
            with (self.folder.parent / "MANIFEST.csv").open("w", newline="") as f:
                w = csv.writer(f)
                w.writerow("delivery_month feed file rows bytes sha256".split())
                for feed, name, lines, row_count in (
                    ("MCD_ROSTER", "MCD_ROSTER", self.roster, len(self.roster) - 1),
                    ("CAP_820", "CAP_820", self.cap, len(self.cap) - 1),
                    (extra[0], extra[1], extra[2], bad_count),
                ):
                    data = ("\n".join(lines) + "\n").encode()
                    (self.folder / name).write_bytes(data)
                    w.writerow([self.month, feed, name, row_count, len(data), hashlib.sha256(data).hexdigest()])
            with self.assertRaisesRegex(ValueError, "receive: row count CLAIMS_837.csv"):
                close.run(self.root, self.month)

    def test_handoffs_validation_can_do_grammar_and_signer_identity(self):
        # ENT-04: unknown task_kind and duplicate handoff steps refused; person|tool can_do accepted;
        # sign requires an authenticated principal and records signed_by.
        from unittest import mock
        real = close.config
        typo = [{"task_kind": "Close", "step": "refresh", "done_by": "person", "since": "", "why": "typo"}]
        with mock.patch.object(close, "config", lambda n: typo if n == "close-handoffs" else real(n)):
            with self.assertRaisesRegex(ValueError, "unknown task_kind"):
                close.run(self.root, self.month)
        dup = [
            {"task_kind": "close", "step": "refresh", "done_by": "person", "since": "", "why": "first"},
            {"task_kind": "close", "step": "refresh", "done_by": "tool", "since": "", "why": "override"},
        ]
        with mock.patch.object(close, "config", lambda n: dup if n == "close-handoffs" else real(n)):
            with self.assertRaisesRegex(ValueError, "duplicate handoff"):
                close.run(self.root, self.month)
        pipe_steps = [dict(r, can_do="person|tool") if r["step"] == "refresh" else dict(r) for r in real("close-steps")]
        with mock.patch.object(close, "config", lambda n: pipe_steps if n == "close-steps" else real(n)):
            paused = close.run(self.root, self.month)
            self.assertEqual(paused["waiting"]["step"], "sign")
        digest = paused["waiting"]["digest"]
        with self.assertRaisesRegex(ValueError, "sign: .*signer"):
            close.run(self.root, self.month, decisions={"sign": digest})
        with self.assertRaisesRegex(ValueError, "sign: .*signer"):
            close.run(self.root, self.month, decisions={"sign": {"digest": digest, "by": "attacker:stranger"}})
        signed = close.run(self.root, self.month, decisions={"sign": {"digest": digest, "by": "user:sam"}})
        self.assertEqual(signed["signed"], digest)
        self.assertEqual(signed["signed_by"], "user:sam")

    def test_payment_row_width_missing_and_extra_fields(self):
        # Missing trailing adjustment_reason (None) must be held and never enter payment totals;
        # surplus CSV columns (None key in DictReader) must fail in receive before any digest.
        self.roster = self.roster[:3]  # header + M1, M2
        self.cap = [
            self.cap[0],
            "r1,M1,2025-01,2025-01,A,10.00,",
            "r2,M2,2025-01,2025-01,A,20.00",
        ]
        self.drop()
        s = close.run(self.root, self.month)
        self.assertEqual(s["waiting"]["step"], "sign")
        self.assertEqual(s["matched"], [("M1", "10.00", "A")])
        self.assertEqual(s["dashboard"]["months"], 1)
        self.assertEqual(s["dashboard"]["capitation"], 10.0)
        self.assertEqual(s["dashboard"]["pmpm"], 10.0)
        self.assertTrue(any(h[0] == "820" and h[1] == 3 for h in s["holds"]))
        self.assertEqual([t["member"] for t in s["tickets"]], ["M2"])

        self.cap[2] = "r2,M2,2025-01,2025-01,A,20.00,,retro"
        self.drop()
        with self.assertRaisesRegex(ValueError, r"receive: extra fields in CAP_820 at line 3"):
            close.run(self.root, self.month)


if __name__ == "__main__":
    unittest.main()
