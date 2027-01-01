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

    def drop(self, rows=None):
        with (self.folder.parent / "MANIFEST.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow("delivery_month feed file rows bytes sha256".split())
            for name, lines in (("MCD_ROSTER", self.roster), ("CAP_820", self.cap)):
                data = ("\n".join(lines) + "\n").encode()
                (self.folder / name).write_bytes(data)
                w.writerow([self.month, name, name, (rows or {}).get(name, len(lines)-1), len(data),
                            hashlib.sha256(data).hexdigest()])

    def test_handoff(self):
        rows = close.config("close-steps")
        rows[3]["done_by"] = "person"
        def replay(decisions=None):
            return close.run(self.root, self.month, decisions, rows)
        paused = replay()
        self.assertNotIn("dashboard", paused)
        self.assertEqual(paused["waiting"]["step"], "refresh")
        approved = {"refresh": paused["waiting"]["digest"], "by": "user:lin"}
        result = replay(approved)
        plain = close.run(self.root, self.month)
        for key in ("dashboard", "tickets", "holds", "matched"):   # a handed step gives the same answer
            self.assertEqual(result[key], plain[key], key)
        # and who decided it is part of what the signer signs
        self.assertEqual(result["decisions"], [{"step": "refresh", "digest": approved["refresh"], "by": "user:lin"}])
        self.assertNotEqual(result["waiting"]["digest"], plain["waiting"]["digest"])
        self.assertEqual(result["waiting"]["step"], "sign")
        approved["sign"] = result["waiting"]["digest"]
        self.assertEqual(replay(approved)["signed"], approved["sign"])
        self.cap[1] = self.cap[1].replace("10.00", "11.00")
        self.drop()
        self.assertEqual(replay(approved)["waiting"]["step"], "refresh")
        rows[-1]["done_by"] = "tool"
        with self.assertRaisesRegex(ValueError, "sign: assignment"):
            replay({"refresh": replay()["waiting"]["digest"], "by": "user:lin"})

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

    def test_swapped_columns_sign_differently(self):
        # C86 ENT-02: _canon sorted inside each hold, so B14,MCD_ROSTER and MCD_ROSTER,B14 signed the same.
        rows = close.config("close-steps")
        rows[3]["done_by"] = "person"
        def digest(ledger):
            # mtime=0: same rows, same bytes, so the equal case below tests the hold and not the clock
            with gzip.GzipFile(self.root / "answer_key/busters_planted.csv.gz", "wb", mtime=0) as f:
                f.write(ledger.encode())
            return close.run(self.root, self.month, None, rows)["waiting"]["digest"]
        head = "delivery_month,buster,feed,detail\n"
        first = digest(head + "2025-01,B14,MCD_ROSTER,term\n")
        self.assertNotEqual(digest(head + "2025-01,MCD_ROSTER,B14,term\n"), first)
        self.assertEqual(digest(head + "2025-01,B14,MCD_ROSTER,term\n"), first)
        # a row for another month holds nothing here, but it is still part of what the person signs
        self.assertNotEqual(digest(head + "2025-01,B14,MCD_ROSTER,term\n2025-02,B9,CAP_820,x\n"), first)
        # the ledger hash alone would catch the swap above, so check the hold itself too
        self.assertNotEqual(close._canon([("ledger", 2, "B14", "MCD_ROSTER", "term")]),
                            close._canon([("ledger", 2, "MCD_ROSTER", "B14", "term")]))
        self.assertNotEqual(close._canon([("M1", 10.0, "A")]), close._canon([("M1", "A", 10.0)]))
        self.assertEqual(close._canon(("a", 2, "b")), ["a", 2, "b"])
        self.assertEqual(close._canon(["b", "a"]), ["a", "b"])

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

    def test_termination_void_and_bad_date_stop_clearance(self):
        # C86 ENT-01: a same-month 024 termination and a same-month VOID were held, yet M1 still cleared;
        # one impossible date aborted the whole close.
        self.roster.append("M1,024,2024-01-01,2025-01-15,A")
        self.cap.append("r8,M2,2025-01,2025-01,A,-20.01,VOID")
        self.roster.append("M9,030,2024-02-30,9999-12-31,A")
        self.roster.append("M2,024,2020-01-01,2020-06-30,A")   # an old termination says nothing about this month
        self.drop()
        s = close.run(self.root, self.month)
        self.assertEqual(s["matched"], [])
        self.assertIsNone(s["dashboard"]["pmpm"])
        by = {t["member"]: t for t in s["tickets"]}
        self.assertEqual(by["M1"]["reason"], "held 834 row this month")
        self.assertEqual(by["M1"]["held"], ["834:8"])
        self.assertEqual(by["M2"]["reason"], "held 820 row this month")
        self.assertEqual(by["M2"]["held"], ["820:8"])
        self.assertIn(("834", 9, "unreadable eligibility date"), s["holds"])
        self.assertNotIn("M9", by)
        for source, side in (("MCD_ROSTER", "roster"), ("CAP_820", "payments")):
            side_id = "834" if side == "roster" else "820"
            self.assertEqual(len(s[source]), len(s["matched"]) + sum(len(t[side]) for t in s["tickets"])
                             + sum(h[0] == side_id for h in s["holds"]))
        # a 024 that ended last year and a void for another coverage month leave M1 and M2 clearing as before
        self.roster[-3] = "M1,024,2023-01-01,2023-12-31,A"
        self.cap[-1] = "r8,M2,2025-01,2024-11,A,-20.01,VOID"
        self.drop()
        s = close.run(self.root, self.month)
        self.assertEqual([m[0] for m in s["matched"]], ["M1", "M2"])

    def test_retro_termination_of_the_active_span_stops_clearance(self):
        # C86 review (antigravity F2): a 024 ending before this month still ends the span the 030 claims
        self.roster += ["M1,024,2024-01-01,2024-12-31,A", "M2,024,2024-01-01,2024-11-15,A",
                        "M3,024,2020-01-01,2020-06-30,B"]   # an old closed span: no overlap, no flag
        self.drop()
        s = close.run(self.root, self.month)
        self.assertEqual(s["matched"], [])
        by = {t["member"]: t for t in s["tickets"]}
        self.assertEqual((by["M1"]["held"], by["M2"]["held"]), (["834:8"], ["834:9"]))
        self.assertEqual(by["M3"]["reason"], "rate cell mismatch")

    def test_unreadable_coverage_month_stops_clearance(self):
        # C86 review (antigravity F3): a void with a blank, padded or impossible coverage month failed open
        for cm in ("", "2025-01 ", "2025-13", "25-01"):
            self.cap = self.cap[:7] + ["r8,M2,2025-01,%s,A,-20.01,VOID" % cm]
            self.drop()
            s = close.run(self.root, self.month)
            self.assertEqual([m[0] for m in s["matched"]], ["M1"], cm)
            self.assertIn(("820", 8, "unreadable coverage month"), s["holds"])
        self.cap[-1] = "r8,M2,2025-01,2024-11,A,-20.01,VOID"   # a readable other month still clears
        self.drop()
        self.assertEqual([m[0] for m in close.run(self.root, self.month)["matched"]], ["M1", "M2"])

    def test_tracker_shows_held_refs_only_to_who_sees_the_member(self):
        self.roster.append("M3,024,2024-01-01,2025-01-15,B")
        self.roster.append("M5,024,2024-01-01,2025-01-15,A")
        self.drop()
        tickets = close.run(self.root, self.month)["tickets"]
        m3 = next(t for t in tickets if t["member"] == "M3")
        self.assertEqual(m3["reason"], "rate cell mismatch; held 834 row this month")
        snap = close.policy()
        shown = close.project(tickets, "user:cog", snap)
        self.assertIn("rate cell mismatch; held 834 row this month (834:8)", {r["reason"] for r in shown.values()})
        masked = close.project(tickets, "user:relay", snap)
        self.assertFalse(any("834:" in r.get("reason", "") for r in masked.values()), masked)

    def test_late_payment_follows_coverage_month(self):
        self.cap.append("r8,M1,2025-02,2025-01,A,10.00,")
        self.drop()
        s = close.run(self.root, self.month)
        self.assertEqual(s["matched"], [("M2", "20.01", "A")])
        ticket, = [t for t in s["tickets"] if t["member"] == "M1"]
        self.assertEqual(ticket["held"], ["820:8"])
        self.assertEqual(ticket["payments"], [2])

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
                    "user:relay": {"•••"}, "user:sam": set(), "user:lin": set()}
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


if __name__ == "__main__":
    unittest.main()


class BreakItRest(Close):
    """The rest of the 12-24 break-it of the close (ENT-01, ENT-03, ENT-04), each failing on master first."""

    def handoffs(self, rows):
        from unittest import mock
        real = close.config
        return mock.patch.object(close, "config", lambda n: rows if n == "close-handoffs" else real(n))

    def test_ent01_a_blank_rate_cell_is_held_not_matched(self):
        self.roster[1] = "M1,030,2024-01-01,9999-12-31,   "
        self.cap[1] = "r1,M1,2025-01,2025-01,   ,10.00,"
        self.drop()
        s = close.run(self.root, self.month)
        self.assertNotIn("M1", [m[0] for m in s["matched"]])
        self.assertIn(("834", 2, "missing key, invalid span or termination"), s["holds"])
        self.assertTrue(any(h[:2] == ("820", 2) for h in s["holds"]), s["holds"])

    def test_ent01_a_padded_rate_cell_matches_its_trimmed_value(self):
        self.roster[1] = "M1,030,2024-01-01,9999-12-31, A "
        self.drop()
        s = close.run(self.root, self.month)
        self.assertIn("M1", [m[0] for m in s["matched"]])

    def test_ent03_every_listed_csv_has_its_row_count_checked(self):
        data = b"a,b\n1,2\n"
        (self.folder / "EXTRA.csv").write_bytes(data)
        with (self.folder.parent / "MANIFEST.csv").open("a", newline="") as f:
            csv.writer(f).writerow([self.month, "EXTRA", "EXTRA.csv", 999999, len(data),
                                    hashlib.sha256(data).hexdigest()])
        with self.assertRaisesRegex(ValueError, "receive: row count EXTRA.csv"):
            close.run(self.root, self.month)

    def extra(self, name, data, rows):
        (self.folder / name).write_bytes(data)
        with (self.folder.parent / "MANIFEST.csv").open("a", newline="") as f:
            csv.writer(f).writerow([self.month, name.split(".")[0], name, rows, len(data),
                                    hashlib.sha256(data).hexdigest()])

    def test_b43_a_repeated_header_is_dropped_and_held_not_counted(self):
        # codex on derpy 12-31: GWIC_FACILITIES_202502.csv (B43: BOM + header twice) stopped the Feb 2025 close at
        # 112 records vs 111 declared. busters.csv says strip the BOM and drop repeated headers; the person sees it.
        self.extra("FAC.csv", b"\xef\xbb\xbffacility_id,name\nF1,North\nfacility_id,name\nF2,South\n", 2)
        s = close.run(self.root, self.month)
        self.assertIn(("receive", 3, "repeated header dropped", "FAC.csv"), s["holds"])

    def test_b43_a_repeated_header_in_a_read_feed_never_reaches_the_close(self):
        plain = close.run(self.root, self.month)
        self.roster.insert(3, self.roster[0])
        self.cap.insert(2, self.cap[0])
        self.drop({"MCD_ROSTER": len(self.roster) - 2, "CAP_820": len(self.cap) - 2})   # the records, not the lines
        s = close.run(self.root, self.month)
        self.assertEqual((s["matched"], s["dashboard"]), (plain["matched"], plain["dashboard"]))
        for ticket in plain["tickets"]:
            for side, start in (("roster", 4), ("payments", 3)):
                ticket[side] = [i + (i >= start) for i in ticket[side]]
        self.assertEqual(s["tickets"], plain["tickets"])
        self.assertIn(("receive", 4, "repeated header dropped", "MCD_ROSTER"), s["holds"])
        self.assertIn(("receive", 3, "repeated header dropped", "CAP_820"), s["holds"])

    def test_b43_holds_keep_source_lines(self):
        self.roster[1] = self.roster[1].replace("2024-01-01", "bad")
        self.cap[2] = self.cap[2].replace("20.01", "oops")
        for lines in (self.roster, self.cap):
            lines[1:1] = [lines[0], lines[0]]
        self.drop({"MCD_ROSTER": len(self.roster)-3, "CAP_820": len(self.cap)-3})
        s = close.run(self.root, self.month)
        self.assertIn(("834", 4, "unreadable eligibility date"), s["holds"])
        self.assertIn(("820", 5, "invalid current amount"), s["holds"])
        held = {t["member"]: t["held"] for t in s["tickets"]}
        self.assertEqual(held["M1"], ["834:4"])
        self.assertEqual(held["M2"], ["820:5"])

    def test_b43_blanks_before_header_and_multiline_payment(self):
        self.cap[2] = self.cap[2].replace('20.01,', '"two\nlines",')
        self.cap[2:2] = ["", self.cap[0], "", ""]
        self.drop({"CAP_820": 6})
        s = close.run(self.root, self.month)
        self.assertIn(("receive", 4, "repeated header dropped", "CAP_820"), s["holds"])
        self.assertIn(("820", 8, "invalid current amount"), s["holds"])
        self.assertEqual(next(t["held"] for t in s["tickets"] if t["member"] == "M2"), ["820:8"])

    def test_b43_blank_before_final_duplicate(self):
        self.cap.extend(["", self.cap[1]])
        self.drop({"CAP_820": 7})
        with self.assertRaisesRegex(ValueError, r"repeated remittance at line 9$"):
            close.run(self.root, self.month)

    def test_b43_extra_columns_in_read_feed_refused_with_physical_line(self):
        # C86-B43-F1: extra-column near-header or unquoted comma in a read feed must fail closed with its
        # physical line rather than crashing _canon() with TypeError on DictReader restkey=None at sign.
        self.roster.insert(1, self.roster[0])
        self.roster.insert(2, self.roster[0] + ",EXTRA")
        self.drop({"MCD_ROSTER": len(self.roster) - 2})
        with self.assertRaisesRegex(ValueError, r"receive: extra columns in MCD_ROSTER at line 3$"):
            close.run(self.root, self.month)
        self.assertEqual(close._canon({None: ["x"], "a": "1"}), [[None, ["x"]], ["a", "1"]])

    def test_b43_cr_newline_and_tuple_source_lines(self):
        # Kills M08 (tuple vs list in _canon) and M10 (io.StringIO newline="" on CR/embedded CR).
        cap = list(self.cap)
        cap[2] = cap[2].replace("20.01,", '"two\rlines",')
        cap[2:2] = ["", cap[0]]
        data = ("\r".join(cap) + "\r").encode("utf-8")
        (self.folder / "CAP_820").write_bytes(data)
        rdata = ("\n".join(self.roster) + "\n").encode("utf-8")
        (self.folder / "MCD_ROSTER").write_bytes(rdata)
        with (self.folder.parent / "MANIFEST.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow("delivery_month feed file rows bytes sha256".split())
            w.writerow([self.month, "MCD_ROSTER", "MCD_ROSTER", len(self.roster) - 1,
                        len(rdata), hashlib.sha256(rdata).hexdigest()])
            w.writerow([self.month, "CAP_820", "CAP_820", 6, len(data), hashlib.sha256(data).hexdigest()])
        s = close.run(self.root, self.month)
        self.assertIsInstance(s["source_lines"]["CAP_820"], tuple)
        self.assertEqual(s["source_lines"]["CAP_820"], (2, 6, 7, 8, 9, 10))
        self.assertEqual(close._canon((2, 4, 10, 11)), [2, 4, 10, 11])
        self.assertIn(("820", 6, "invalid current amount"), s["holds"])

    def test_b43_only_an_exact_repeat_is_dropped(self):
        # a near-header is a record: it still counts, so a manifest that left it out is refused
        for i, near in enumerate(("facility_id,name ", "Facility_id,name", "facility_id,name,", "facility_id")):
            name = "NEAR%d.csv" % i
            self.extra(name, ("facility_id,name\nF1,North\n%s\n" % near).encode(), 1)
            with self.assertRaisesRegex(ValueError, "receive: row count " + name):
                close.run(self.root, self.month)
            (self.folder / name).unlink()
            self.drop()

    def test_b43_a_header_with_a_repeated_name_is_never_dropped(self):
        # a,b,a reads as {a: last, b}: a row "x,b,a" would look like the header, so with repeated names nothing is dropped
        self.extra("DUP.csv", b"a,b,a\n1,2,3\nx,b,a\n", 1)
        with self.assertRaisesRegex(ValueError, "receive: row count DUP.csv"):
            close.run(self.root, self.month)

    def test_ent04_an_unknown_task_kind_is_refused(self):
        typo = [{"task_kind": "clsoe", "step": "refresh", "done_by": "person", "since": "", "why": ""}]
        with self.handoffs(typo), self.assertRaisesRegex(ValueError, "no such task kind"):
            close.run(self.root, self.month)

    def test_ent04_two_handoffs_for_one_step_are_refused(self):
        dup = [{"task_kind": "close", "step": "refresh", "done_by": "person", "since": "", "why": ""},
               {"task_kind": "close", "step": "refresh", "done_by": "tool", "since": "", "why": ""}]
        with self.handoffs(dup), self.assertRaisesRegex(ValueError, "more than one handoff"):
            close.run(self.root, self.month)

    def test_ent04_can_do_reads_like_the_accounts_steps(self):
        from unittest import mock
        real = close.config
        move = [{"task_kind": "close", "step": "refresh", "done_by": "person", "since": "", "why": ""}]
        for can_do, ok in (("person|tool", True), ("tool|agent", False)):
            steps = real("close-steps")
            steps[3]["can_do"] = can_do
            rows = {"close-steps": steps, "close-handoffs": move}
            with mock.patch.object(close, "config", lambda n: rows.get(n) or real(n)):
                if ok:
                    self.assertEqual(close.run(self.root, self.month)["waiting"]["step"], "refresh")
                else:
                    with self.assertRaisesRegex(ValueError, "refresh: assignment refused"):
                        close.run(self.root, self.month)

    def test_ent04_a_person_step_is_decided_by_a_named_signer_who_may_sign(self):
        # P32's fourth part: the sign-off was a digest with no one behind it. The principal comes from the customer's
        # identity provider through accounts.sign_in; the close checks that principal may sign and records who did.
        paused = close.run(self.root, self.month)
        digest = paused["waiting"]["digest"]
        for by in (None, "user:cog", "user:sam", "user:nobody"):
            with self.assertRaisesRegex(ValueError, "sign: .*may not sign"):
                close.run(self.root, self.month, dict(sign=digest, **({"by": by} if by else {})))
        done = close.run(self.root, self.month, {"sign": digest, "by": "user:lin"})
        self.assertEqual(done["signed"], digest)
        self.assertEqual(done["decisions"], [{"step": "sign", "digest": digest, "by": "user:lin"}])


class SignInAtTheCommandLine(unittest.TestCase):
    """Codex's review of PR 173: the command line took --by on its word, and close.json dropped who decided."""
    month, drop = Close.month, Close.drop

    def setUp(self):
        Close.setUp(self)
        sys.path.insert(0, str(Path(close.ROOT) / "modules" / "accounts"))
        import accounts
        sys.path.insert(0, str(Path(close.ROOT) / "kernel"))
        import derpybase_mini as k
        self.store = str(self.root / "accounts.db")
        conn = k.connect(self.store)
        accounts.demo(conn)
        conn.close()
        from unittest import mock
        real = close.config
        signers = [{"principal": "user:alice", "why": "test signer"}]
        patch = mock.patch.object(close, "config", lambda n: signers if n == "signers" else real(n))
        patch.start()
        self.addCleanup(patch.stop)

    def cli(self, *extra):
        out = self.root / "out"
        return close.main([str(self.root), self.month, "user:relay", str(out), *extra]), out

    def test_the_signer_comes_from_a_sign_in_not_a_name(self):
        digest = close.run(self.root, self.month)["waiting"]["digest"]
        idp = "https://login.heronwood.example"
        for refused in (["--by", "user:alice"],                                                 # a name alone
                        ["--accounts", self.store, "--issuer", idp, "--subject", "nobody"],     # no such sign-in
                        ["--accounts", self.store, "--issuer", "urn:contractor-idp.example",     # a suspended account
                         "--subject", "frank@contractor.example"]):
            with self.assertRaises(SystemExit, msg=refused):
                self.cli("--sign", digest, *refused)
        rc, out = self.cli("--sign", digest, "--accounts", self.store, "--issuer", idp, "--subject", "8f3a-alice")
        self.assertEqual(rc, 0)
        saved = json.loads((out / self.month / "user-relay" / "close.json").read_text())
        self.assertEqual(saved["signed"], digest)
        self.assertEqual([(d["step"], d["digest"], d["by"]) for d in saved["decisions"]],
                         [("sign", digest, "user:alice")])
        self.assertTrue(saved["decisions"][0]["sign_in"].startswith("signin:"))


class CanonTies(unittest.TestCase):
    """1 and "1" as keys of one dict sort by type too, so the order they were inserted can't change the digest
    (Claude on DERPY's PR 241 note)."""

    def test_mixed_keys_sign_the_same_whatever_the_order(self):
        import close
        a, b = {1: "x", "1": "y"}, {"1": "y", 1: "x"}
        self.assertEqual(json.dumps(close._canon(a), default=str), json.dumps(close._canon(b), default=str))
