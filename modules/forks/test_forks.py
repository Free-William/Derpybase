"""Tests for decision forks.  python -m unittest modules/forks/test_forks.py"""
import csv
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forks  # noqa: E402

AT = "2026-12-08T10:00Z"


def row(item, attr, value, at=AT, by="claude/t"):
    return {"at": at, "by": by, "item": item, "attr": attr, "value": value}


def pick(option, at=AT, receipt="github:https://github.com/x/y/pull/1#r1", who="will", d="x"):
    """A recorded human pick: the person, the receipt, then the pick (any writer may record them)."""
    return [row("fork:" + d, "picked_by", who, at), row("fork:" + d, "pick_receipt", receipt, at),
            row("fork:" + d, "human_pick", option, at)]


class Tmp(unittest.TestCase):
    """A scratch rows folder with the real rule rows and an empty log."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for f in ("attrs.csv", "depths.csv", "checks.csv", "people.csv", "receipts.csv", "shorthand.csv"):
            src = os.path.join(HERE, "rows", f)
            if os.path.exists(src):
                shutil.copy(src, self.tmp)
        self.attrs, self.depths, self.checks = forks.load_rules(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def cli(self, *args):
        return forks.main(["--rows", self.tmp] + list(args))

    def opened(self, d="x", stakes="reversible"):
        self.assertEqual(self.cli("open", d, "--ask", "Which?", "--stakes", stakes, "--by", "claude/t", "--at", AT), 0)

    def flags(self, at="2026-12-08T11:00Z"):
        self.log = forks.load_log(self.tmp)
        st = forks.fold(self.log)
        return st, forks.run_checks(self.log, self.depths, self.checks, at)

    def ids(self, flags):
        return sorted((f["check"], f["item"]) for f in flags)  # duplicates kept, so a doubled check shows


class GateTest(Tmp):
    def refuse(self, rows, words):
        with self.assertRaises(forks.Refused) as e:
            forks.append(rows, self.tmp)
        self.assertIn(words, str(e.exception))
        self.assertEqual(forks.load_log(self.tmp) and len(forks.load_log(self.tmp)), self.before)

    def setUp(self):
        super().setUp()
        self.opened()
        self.before = len(forks.load_log(self.tmp))

    def test_good_rows_pass(self):
        forks.append([row("fork:x/a", "label", "A"), row("fork:x/a", "depth", "tried"),
                      row("fork:x/a", "minutes", "12"), row("fork:x", "chose", "a")], self.tmp)
        self.assertEqual(len(forks.load_log(self.tmp)), self.before + 4)

    def test_unknown_attr(self):
        self.refuse([row("fork:x", "colour", "red")], "no attribute")

    def test_attr_on_wrong_kind(self):
        self.refuse([row("fork:x", "depth", "tried")], "no attribute")

    def test_value_outside_list(self):
        self.refuse([row("fork:x", "stakes", "huge")], "must be one of")

    def test_minutes_not_number(self):
        self.refuse([row("fork:x/a", "label", "A"), row("fork:x/a", "minutes", "lots")], "number")

    def test_minutes_not_finite(self):
        for v in ("nan", "inf", "-inf", "NaN"):
            self.refuse([row("fork:x/a", "label", "A"), row("fork:x/a", "minutes", v)], "finite")

    def test_impossible_dates(self):
        for at in ("2026-13-40T99:99Z", "2026-02-30T10:00Z", "2026-12-08T24:00Z", "2026-12-08T10:00:60Z"):
            self.refuse([row("fork:x", "why", "w", at=at)], "UTC")

    def test_seconds_form_accepted(self):
        forks.append([row("fork:x", "why", "w", at="2026-12-08T10:00:05Z")], self.tmp)

    def test_bad_time_in_existing_log_named(self):
        with open(os.path.join(self.tmp, "log.csv"), "a", newline="") as f:
            csv.writer(f, lineterminator="\n").writerow(["2026-02-30T10:00Z", "x", "fork:x", "why", "w"])
        with self.assertRaises(forks.Refused) as e:
            forks.check_log(forks.load_log(self.tmp))
        self.assertIn("log.csv line", str(e.exception))
        self.assertEqual(self.cli("check", "--at", AT), 2)
        self.assertEqual(self.cli("set", "fork:x", "why", "v", "--by", "claude/t", "--at", AT), 2)

    def test_minutes_negative(self):
        self.refuse([row("fork:x/a", "minutes", "-3")], "number")

    def test_option_before_open(self):
        self.refuse([row("fork:y/a", "label", "A")], "open fork:y")

    def test_decision_first_row_is_ask(self):
        self.refuse([row("fork:z", "stakes", "costly")], "first row of a decision")

    def test_chose_must_be_option(self):
        self.refuse([row("fork:x", "chose", "ghost")], "not one of its options")

    def test_human_pick_must_be_option(self):
        self.refuse(pick("ghost"), "not one of its options")

    def test_human_pick_needs_person_and_receipt(self):
        forks.append([row("fork:x/a", "label", "A")], self.tmp)
        self.before += 1
        self.refuse([row("fork:x", "human_pick", "a", by="will")], "needs picked_by and pick_receipt")
        self.refuse([row("fork:x", "picked_by", "will"), row("fork:x", "human_pick", "a")], "needs picked_by and pick_receipt")

    def test_picked_by_must_be_a_person(self):
        self.refuse([row("fork:x", "picked_by", "claude/t")], "not a person")

    def test_receipt_kind_from_rows(self):
        self.refuse([row("fork:x", "pick_receipt", "trustme:yes")], "kind from rows/receipts.csv")
        self.refuse([row("fork:x", "pick_receipt", "github:")], "kind from rows/receipts.csv")
        self.refuse([row("fork:x", "pick_receipt", "github")], "kind from rows/receipts.csv")

    def test_bad_item(self):
        self.refuse([row("forks:x", "ask", "?")], "is not fork")

    def test_bad_item_case(self):
        self.refuse([row("fork:X", "ask", "?")], "is not fork")

    def test_bad_time(self):
        self.refuse([row("fork:x", "why", "w", at="yesterday")], "UTC")

    def test_no_writer(self):
        self.refuse([row("fork:x", "why", "w", by=" ")], "writer")

    def test_empty_value(self):
        self.refuse([row("fork:x", "why", "")], "empty")

    def test_untrimmed_value(self):
        self.refuse([row("fork:x", "why", " w")], "untrimmed")

    def test_removal_on_single_attr(self):
        self.refuse([row("fork:x", "why", "-w")], "removals")

    def test_incident_needs_recorded_fork(self):
        self.refuse([row("incident:i", "decision", "fork:nope")], "not a recorded fork")

    def test_whole_batch_refused(self):
        self.refuse([row("fork:x", "why", "fine"), row("fork:x", "stakes", "huge")], "must be one of")

    def test_cli_refusal_exit_code(self):
        self.assertEqual(self.cli("set", "fork:x", "stakes", "huge", "--by", "claude/t"), 2)


class RulesTest(Tmp):
    def rewrite(self, name, edit):
        rows = forks.read_csv(os.path.join(self.tmp, name))
        rows = edit(rows)
        with open(os.path.join(self.tmp, name), "w", newline="") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    def test_duplicate_check_id_refused(self):
        self.rewrite("checks.csv", lambda rows: rows + [dict(rows[0])])
        with self.assertRaises(forks.Refused) as e:
            forks.load_rules(self.tmp)
        self.assertIn("appears twice", str(e.exception))

    def test_unknown_kind_refused(self):
        self.rewrite("checks.csv", lambda rows: rows + [dict(rows[0], id="K99", kind="vibes")])
        with self.assertRaises(forks.Refused) as e:
            forks.load_rules(self.tmp)
        self.assertIn("unknown kind", str(e.exception))

    def test_duplicate_attr_refused(self):
        self.rewrite("attrs.csv", lambda rows: rows + [dict(rows[0])])
        self.assertRaises(forks.Refused, forks.load_rules, self.tmp)

    def test_duplicate_depth_refused(self):
        self.rewrite("depths.csv", lambda rows: rows + [dict(rows[0])])
        self.assertRaises(forks.Refused, forks.load_rules, self.tmp)

    def test_many_comes_from_attrs(self):
        self.assertEqual(forks.many_attrs(self.attrs), {"where", "evidence"})
        self.rewrite("attrs.csv", lambda rows: [dict(r, many="yes") if r["attr"] == "area" else r for r in rows])
        attrs, _, _ = forks.load_rules(self.tmp)
        st = forks.fold([row("fork:x", "ask", "?"), row("fork:x", "area", "a"), row("fork:x", "area", "b")], forks.many_attrs(attrs))
        self.assertEqual(st["decisions"]["x"]["area"], ["a", "b"])


class AppendOnlyTest(unittest.TestCase):
    def test_prefix_ok(self):
        log = forks.load_log()
        forks.check_append_only(log[:-3], log)

    def test_reorder_refused(self):
        log = forks.load_log()
        moved = log[:2] + [log[3], log[2]] + log[4:]
        with self.assertRaises(forks.Refused) as e:
            forks.check_append_only(log, moved)
        self.assertIn("line 4", str(e.exception))

    def test_edit_refused(self):
        log = forks.load_log()
        edited = [dict(r) for r in log]
        edited[5]["value"] = "something else"
        self.assertRaises(forks.Refused, forks.check_append_only, log, edited)

    def test_lost_rows_refused(self):
        log = forks.load_log()
        self.assertRaises(forks.Refused, forks.check_append_only, log, log[:-1])

    def test_cli(self):
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(os.path.join(HERE, "rows"), os.path.join(tmp, "rows"))
            base = os.path.join(tmp, "base.csv")
            shutil.copy(os.path.join(HERE, "rows", "log.csv"), base)
            self.assertEqual(forks.main(["--rows", os.path.join(tmp, "rows"), "append-only", "--base", base]), 0)
            log = forks.load_log(os.path.join(tmp, "rows"))
            with open(os.path.join(tmp, "rows", "log.csv"), "w", newline="") as f:
                w = csv.DictWriter(f, forks.LOG_HEAD, lineterminator="\n")
                w.writeheader()
                w.writerows([log[1], log[0]] + log[2:])
            self.assertEqual(forks.main(["--rows", os.path.join(tmp, "rows"), "append-only", "--base", base]), 2)
        finally:
            shutil.rmtree(tmp)


class SealTest(unittest.TestCase):
    """Codex's confirm pass: with no log on the base branch, CI had nothing to compare; seals pin the order anyway."""

    def test_committed_log_matches_its_seals(self):
        seals = forks.load_seals()
        self.assertTrue(seals)
        forks.check_seals(forks.load_log(), seals)
        self.assertEqual(int(seals[-1]["rows"]), len(forks.load_log()), "run python forks.py build to seal new rows")

    def test_swapped_same_time_rows_refused(self):
        log = forks.load_log()
        i = next(k for k in range(len(log) - 1) if log[k]["at"] == log[k + 1]["at"] and log[k] != log[k + 1])
        swapped = log[:i] + [log[i + 1], log[i]] + log[i + 2:]
        with self.assertRaises(forks.Refused) as e:
            forks.check_seals(swapped, forks.load_seals())
        self.assertIn("moved or changed", str(e.exception))

    def test_edit_refused(self):
        log = [dict(r) for r in forks.load_log()]
        log[0]["value"] += "!"
        self.assertRaises(forks.Refused, forks.check_seals, log, forks.load_seals())

    def test_seals_only_grow_and_fit(self):
        log = forks.load_log()
        good = {"rows": "3", "sha256": forks.prefix_digest(log, 3)}
        self.assertRaises(forks.Refused, forks.check_seals, log, [good, {"rows": "2", "sha256": forks.prefix_digest(log, 2)}])
        with self.assertRaises(forks.Refused) as e:
            forks.check_seals(log[:2], [good])
        self.assertIn("log.csv has 2", str(e.exception))
        forks.check_seals(log, [good, good])

    def test_seal_appends_when_grown_and_guards_writes(self):
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(os.path.join(HERE, "rows"), os.path.join(tmp, "rows"))
            r = os.path.join(tmp, "rows")
            self.assertFalse(forks.seal(r))
            forks.append([row("fork:forks-storage", "why", "again", "2026-12-08T21:00Z")], r)
            self.assertTrue(forks.seal(r))
            self.assertEqual(int(forks.load_seals(r)[-1]["rows"]), len(forks.load_log(r)))
            log = forks.load_log(r)
            with open(os.path.join(r, "log.csv"), "w", newline="") as f:
                w = csv.DictWriter(f, forks.LOG_HEAD, lineterminator="\n")
                w.writeheader()
                w.writerows([log[1], log[0]] + log[2:])
            self.assertRaises(forks.Refused, forks.append, [row("fork:forks-storage", "why", "x", "2026-12-08T21:01Z")], r)
            self.assertEqual(forks.main(["--rows", r, "check", "--at", AT]), 2)
            base = os.path.join(tmp, "base.csv")
            open(base, "w").close()
            self.assertEqual(forks.main(["--rows", r, "append-only", "--base", base]), 2)
        finally:
            shutil.rmtree(tmp)

    def test_committed_seals_cant_be_rewritten(self):
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(os.path.join(HERE, "rows"), os.path.join(tmp, "rows"))
            r = os.path.join(tmp, "rows")
            base_log, base_seals = os.path.join(tmp, "l.csv"), os.path.join(tmp, "s.csv")
            shutil.copy(os.path.join(r, "log.csv"), base_log)
            with open(base_seals, "w", newline="") as f:
                f.write("rows,sha256\n3,%s\n" % forks.prefix_digest(forks.load_log(r), 3))
            self.assertEqual(forks.main(["--rows", r, "append-only", "--base", base_log, "--base-seals", base_seals]), 2)
            shutil.copy(os.path.join(r, "seals.csv"), base_seals)
            self.assertEqual(forks.main(["--rows", r, "append-only", "--base", base_log, "--base-seals", base_seals]), 0)
        finally:
            shutil.rmtree(tmp)


class FoldTest(Tmp):
    def test_last_wins_and_multi(self):
        self.opened()
        forks.append([row("fork:x", "where", "pr:1"), row("fork:x", "where", "pr:2"), row("fork:x", "where", "-pr:1"),
                      row("fork:x", "why", "one"), row("fork:x", "why", "two")], self.tmp)
        d = forks.fold(forks.load_log(self.tmp))["decisions"]["x"]
        self.assertEqual(d["where"], ["pr:2"])
        self.assertEqual(d["why"], "two")

    def test_choose_command(self):
        self.opened()
        self.cli("option", "x", "a", "--label", "A", "--depth", "built", "--by", "claude/t", "--at", AT)
        self.cli("choose", "x", "a", "--why", "best", "--by", "claude/t", "--at", AT)
        d = forks.fold(forks.load_log(self.tmp))["decisions"]["x"]
        self.assertEqual((d["chose"], d["status"], d["options"]["a"]["verdict"]), ("a", "chosen", "chosen"))

    def test_prefer_records_who(self):
        self.opened()
        self.cli("option", "x", "a", "--label", "A", "--by", "claude/t", "--at", AT)
        self.assertEqual(self.cli("prefer", "x", "a", "--why", "nice", "--by", "claude/t", "--at", AT), 2)
        self.assertEqual(self.cli("prefer", "x", "a", "--why", "nice", "--picked-by", "will", "--receipt", "chat:cmsg_1",
                                  "--by", "claude/t", "--at", AT), 0)
        d = forks.fold(forks.load_log(self.tmp))["decisions"]["x"]
        self.assertEqual((d["human_pick"], d["picked_by"], d["pick_receipt"]), ("a", "will", "chat:cmsg_1"))


class Helpers(Tmp):
    def signed_ok(self):
        """Pretend modules/approvals has landed: approval receipts become verifiable."""
        rows = forks.read_csv(os.path.join(self.tmp, "receipts.csv"))
        with open(os.path.join(self.tmp, "receipts.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows([dict(r, verifiable="yes") if r["kind"] == "approval" else r for r in rows])

    def k7(self):
        st = forks.fold(forks.load_log(self.tmp))
        return [f for f in forks.run_checks(forks.load_log(self.tmp), self.depths, self.checks, AT,
                                            receipts=forks.load_receipts(self.tmp)) if f["check"] == "K7"]

    def option(self, o, depth="tried", verdict=None, at=AT, d="x", **kw):
        rows = [row("fork:%s/%s" % (d, o), "label", o.upper(), at), row("fork:%s/%s" % (d, o), "depth", depth, at)]
        if verdict:
            rows.append(row("fork:%s/%s" % (d, o), "verdict", verdict, at))
        for k, v in kw.items():
            rows.append(row("fork:%s/%s" % (d, o), k, v, at))
        forks.append(rows, self.tmp)

    def good(self, stakes="reversible"):
        self.opened(stakes=stakes)
        self.option("a", "built", evidence="branch:a")
        self.option("b", "tried", "saved", evidence="branch:b", revisit_if="if speed matters")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "simpler"), row("fork:x", "status", "chosen")], self.tmp)


class CheckTest(Helpers):
    def test_clean_decision_has_no_flags(self):
        self.good()
        self.assertEqual(self.flags()[1], [])

    def irreversible_picked_first(self, receipt):
        self.opened(stakes="irreversible")
        self.option("a", "built", evidence="e")
        self.option("b", "tried", "saved", evidence="e", revisit_if="r")
        forks.append([*pick("a", receipt=receipt), row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)

    def test_k7_clean_with_verifiable_signature(self):
        self.signed_ok()
        self.irreversible_picked_first("approval:tok-1")
        self.assertEqual(self.k7(), [])

    def test_k7_signature_not_verifiable_yet(self):
        self.irreversible_picked_first("approval:tok-1")
        self.assertIn("can't be verified", self.k7()[0]["detail"])

    def test_k7_github_receipt_too_weak(self):
        self.signed_ok()
        self.irreversible_picked_first("github:https://github.com/x/y/pull/1#r1")
        self.assertIn("too weak", self.k7()[0]["detail"])

    def test_k7_pick_of_other_option(self):
        self.signed_ok()
        self.opened(stakes="irreversible")
        self.option("a", "built", evidence="e")
        self.option("b", "built", evidence="e")
        forks.append([*pick("b", receipt="approval:t"), row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        self.assertIn("human picked b", self.k7()[0]["detail"])

    def test_every_shipped_receipt_leaves_k7_flagged(self):
        """Until a verifier binds an approval token to the person, fork and option, no shipped receipt clears K7.
        (The clean K7 tests flip approval to verifiable in a scratch copy to simulate that verifier.)"""
        for kind in forks.load_receipts():
            with self.subTest(kind=kind):
                self.tearDown()
                self.setUp()
                self.irreversible_picked_first(kind + ":ref")
                self.assertEqual(len(self.k7()), 1)

    def test_pick_strength_reads_rows(self):
        st = forks.fold(pick("a", receipt="note:x") + [row("fork:x", "ask", "?")])
        rec = forks.load_receipts(self.tmp)
        self.assertEqual(forks.pick_strength({"human_pick": "a", "pick_receipt": "note:x"}, rec)["strength"], 0)
        self.assertEqual(forks.pick_strength({"human_pick": "a", "pick_receipt": "approval:x"}, rec)["strength"], 2)
        self.assertIsNone(forks.pick_strength({}, rec))

    def test_k7_note_receipt_too_weak(self):
        self.signed_ok()
        self.irreversible_picked_first("note:someone said")
        self.assertEqual(len(self.k7()), 1)

    def test_k1_single_option(self):
        self.opened()
        self.option("a")
        self.assertIn(("K1", "fork:x"), self.ids(self.flags()[1]))

    def test_k1_not_fired_at_two(self):
        self.opened()
        self.option("a")
        self.option("b")
        self.assertNotIn(("K1", "fork:x"), self.ids(self.flags()[1]))

    def test_k2_costly_one_explored(self):
        self.opened(stakes="costly")
        self.option("a", "built", evidence="e")
        self.option("b", "sketched")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        self.assertIn(("K2", "fork:x"), self.ids(self.flags()[1]))

    def test_k2_skips_reversible(self):
        self.opened()
        self.option("a", "built", evidence="e")
        self.option("b", "sketched")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        self.assertNotIn("K2", {f["check"] for f in self.flags()[1]})

    def test_k3_chose_without_why(self):
        self.opened()
        self.option("a", evidence="e")
        self.option("b", evidence="e")
        forks.append([row("fork:x", "chose", "a")], self.tmp)
        self.assertIn(("K3", "fork:x"), self.ids(self.flags()[1]))

    def test_k4_saved_without_revisit(self):
        self.opened()
        self.option("a", "sketched", "saved")
        self.assertIn(("K4", "fork:x/a"), self.ids(self.flags()[1]))

    def test_k5_explored_without_evidence(self):
        self.opened()
        self.option("a", "tried", "data")
        self.assertIn(("K5", "fork:x/a"), self.ids(self.flags()[1]))

    def test_k5_explored_dropped_or_undecided(self):
        self.opened()
        self.option("a", "tried", "dropped")
        self.option("b", "built")
        ids = self.ids(self.flags()[1])
        self.assertIn(("K5", "fork:x/a"), ids)
        self.assertIn(("K5", "fork:x/b"), ids)

    def test_k5_sketched_needs_none(self):
        self.opened()
        self.option("a", "sketched", "data")
        self.assertNotIn("K5", {f["check"] for f in self.flags()[1]})

    def test_k6_late_option(self):
        self.good()
        self.option("c", "named", at="2026-12-08T10:30Z")
        self.assertIn(("K6", "fork:x/c"), self.ids(self.flags()[1]))

    def test_k6_same_time_not_late(self):
        self.good()
        self.assertNotIn("K6", {f["check"] for f in self.flags()[1]})

    def test_k7_irreversible_needs_human(self):
        self.good("irreversible")
        self.assertIn(("K7", "fork:x"), self.ids(self.flags()[1]))

    def test_k8_incident_single_path(self):
        self.opened()
        self.option("a", "built", evidence="e")
        self.option("b", "named")
        forks.append([row("incident:i", "says", "broke"), row("incident:i", "decision", "fork:x")], self.tmp)
        self.assertIn(("K8", "incident:i"), self.ids(self.flags()[1]))

    def test_k8_not_when_two_explored(self):
        self.good()
        forks.append([row("incident:i", "says", "broke"), row("incident:i", "decision", "fork:x")], self.tmp)
        self.assertNotIn("K8", {f["check"] for f in self.flags()[1]})

    def test_k9_open_too_long(self):
        self.opened()
        self.option("a")
        self.option("b")
        self.assertNotIn("K9", {f["check"] for f in self.flags("2026-12-09T10:00Z")[1]})
        self.assertIn(("K9", "fork:x"), self.ids(self.flags("2026-12-10T10:01Z")[1]))

    def test_k10_pick_not_option(self):
        log = [row("fork:x", "ask", "?"), row("fork:x/a", "label", "A"), row("fork:x", "chose", "ghost")]
        fl = forks.run_checks(log, self.depths, self.checks, AT)
        self.assertIn(("K10", "fork:x"), self.ids(fl))
        self.assertEqual([f["severity"] for f in fl if f["check"] == "K10"], ["error"])

    def test_threshold_is_a_row(self):
        self.opened()
        self.option("a")
        self.option("b")
        rows = forks.read_csv(os.path.join(self.tmp, "checks.csv"))
        for r in rows:
            if r["id"] == "K1":
                r["n"] = "3"
        with open(os.path.join(self.tmp, "checks.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        _, _, checks = forks.load_rules(self.tmp)
        self.assertIn(("K1", "fork:x"), self.ids(forks.run_checks(forks.load_log(self.tmp), self.depths, checks, AT)))

    def test_check_exit_codes(self):
        self.opened()
        self.option("a")
        self.assertEqual(self.cli("check", "--at", AT), 0)
        self.assertEqual(self.cli("check", "--strict", "--at", AT), 1)


class HistoryTest(Helpers):
    """Codex's review: later rows must not rewrite what was true at the choice, the pick or the incident."""

    def test_k1_not_cleared_by_late_option(self):
        self.opened()
        self.option("a", evidence="e")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        self.option("b", "named", at="2026-12-08T10:30Z")
        self.assertIn(("K1", "fork:x"), self.ids(self.flags()[1]))

    def test_k1_unchosen_uses_now(self):
        self.opened()
        self.option("a")
        self.option("b", at="2026-12-08T10:30Z")
        self.assertNotIn("K1", {f["check"] for f in self.flags()[1]})

    def test_k2_not_cleared_by_later_trial(self):
        self.opened(stakes="costly")
        self.option("a", "built", evidence="e")
        self.option("b", "named")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        forks.append([row("fork:x/b", "depth", "built", "2026-12-08T12:00Z"), row("fork:x/b", "evidence", "e", "2026-12-08T12:00Z")], self.tmp)
        self.assertIn(("K2", "fork:x"), self.ids(self.flags("2026-12-08T13:00Z")[1]))

    def test_k8_not_cleared_by_exploration_after_incident(self):
        self.opened()
        self.option("a", "built", evidence="e")
        self.option("b", "named")
        forks.append([row("incident:i", "says", "broke", "2026-12-08T11:00Z"), row("incident:i", "decision", "fork:x", "2026-12-08T11:00Z")], self.tmp)
        forks.append([row("fork:x/b", "depth", "tried", "2026-12-08T12:00Z")], self.tmp)
        self.assertIn(("K8", "incident:i"), self.ids(self.flags("2026-12-08T13:00Z")[1]))

    def test_k8_unchosen_fork_at_incident(self):
        self.opened()
        self.option("a", "sketched")
        forks.append([row("incident:i", "says", "broke"), row("incident:i", "decision", "fork:x")], self.tmp)
        self.assertIn(("K8", "incident:i"), self.ids(self.flags()[1]))

    def test_k2_every_choice(self):
        """Codex 3: one tried option chosen while reversible, then stakes raised and an untried option chosen."""
        self.opened()
        self.option("a", "tried", evidence="e")
        self.option("b", "named")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        self.assertNotIn("K2", {f["check"] for f in self.flags()[1]})
        forks.append([row("fork:x", "stakes", "costly", "2026-12-08T11:00Z"), row("fork:x", "chose", "b", "2026-12-08T11:00Z"),
                      row("fork:x", "why", "w2", "2026-12-08T11:00Z")], self.tmp)
        self.assertIn(("K2", "fork:x"), self.ids(self.flags()[1]))

    def test_k1_every_choice(self):
        self.opened()
        self.option("a", "tried", evidence="e")
        self.option("b", "tried", evidence="e")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        self.cli("open", "y", "--ask", "Y?", "--by", "claude/t", "--at", AT)
        forks.append([row("fork:y/a", "label", "A"), row("fork:y", "chose", "a"), row("fork:y", "why", "w"),
                      row("fork:y/b", "label", "B", "2026-12-08T11:00Z"), row("fork:y", "chose", "b", "2026-12-08T11:00Z"),
                      row("fork:y", "why", "w2", "2026-12-08T11:00Z")], self.tmp)
        ids = self.ids(self.flags()[1])
        self.assertNotIn(("K1", "fork:x"), ids)
        self.assertIn(("K1", "fork:y"), ids)

    def test_k8_uses_choice_in_force(self):
        """Codex 3: a well-explored first choice must not mask a thin replacement choice in force at the link."""
        self.opened()
        self.option("a", "built", evidence="e")
        self.option("b", "built", evidence="e")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        forks.append([row("fork:x/b", "depth", "named", "2026-12-08T10:30Z"), row("fork:x", "chose", "a", "2026-12-08T10:30Z"),
                      row("fork:x", "why", "again", "2026-12-08T10:30Z")], self.tmp)
        forks.append([row("incident:i", "says", "broke", "2026-12-08T11:00Z"), row("incident:i", "decision", "fork:x", "2026-12-08T11:00Z")], self.tmp)
        self.assertIn(("K8", "incident:i"), self.ids(self.flags()[1]))

    def test_k8_relink_does_not_clear(self):
        self.opened()
        self.option("a", "built", evidence="e")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        self.cli("open", "y", "--ask", "Other?", "--by", "claude/t", "--at", AT)
        forks.append([row("fork:y/a", "label", "A"), row("fork:y/a", "depth", "built"), row("fork:y/a", "evidence", "e"),
                      row("fork:y/b", "label", "B"), row("fork:y/b", "depth", "built"), row("fork:y/b", "evidence", "e")], self.tmp)
        forks.append([row("incident:i", "says", "broke"), row("incident:i", "decision", "fork:x")], self.tmp)
        forks.append([row("incident:i", "decision", "fork:y", "2026-12-08T11:00Z")], self.tmp)
        self.assertIn(("K8", "incident:i"), self.ids(self.flags()[1]))

    def test_k8_any_link_counts(self):
        self.opened()
        self.option("a", "built", evidence="e")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        self.cli("open", "y", "--ask", "Other?", "--by", "claude/t", "--at", AT)
        forks.append([row("fork:y/a", "label", "A"), row("fork:y/a", "depth", "built"), row("fork:y/a", "evidence", "e"),
                      row("fork:y/b", "label", "B"), row("fork:y/b", "depth", "built"), row("fork:y/b", "evidence", "e")], self.tmp)
        forks.append([row("incident:i", "says", "broke"), row("incident:i", "decision", "fork:y")], self.tmp)
        self.assertNotIn("K8", {f["check"] for f in self.flags()[1]})
        forks.append([row("incident:i", "decision", "fork:x", "2026-12-08T11:00Z")], self.tmp)
        self.assertIn(("K8", "incident:i"), self.ids(self.flags()[1]))

    def test_k8_stakes_downgrade_does_not_clear(self):
        rows = forks.read_csv(os.path.join(self.tmp, "checks.csv"))
        self.checks = [dict(r, stakes="costly|irreversible") if r["id"] == "K8" else r for r in rows]
        self.opened(stakes="costly")
        self.option("a", "built", evidence="e")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        forks.append([row("incident:i", "says", "broke"), row("incident:i", "decision", "fork:x")], self.tmp)
        forks.append([row("fork:x", "stakes", "reversible", "2026-12-08T11:00Z")], self.tmp)
        self.assertIn(("K8", "incident:i"), self.ids(self.flags()[1]))

    def test_k8_uses_choice_not_later_trials(self):
        self.opened()
        self.option("a", "built", evidence="e")
        self.option("b", "named")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        forks.append([row("fork:x/b", "depth", "tried", "2026-12-08T10:30Z")], self.tmp)
        forks.append([row("incident:i", "says", "broke", "2026-12-08T11:00Z"), row("incident:i", "decision", "fork:x", "2026-12-08T11:00Z")], self.tmp)
        self.assertIn(("K8", "incident:i"), self.ids(self.flags()[1]))

    def test_k6_mixed_precision(self):
        self.opened()
        self.option("a", evidence="e", at="2026-12-08T10:00Z")
        forks.append([row("fork:x", "chose", "a", "2026-12-08T10:00Z"), row("fork:x", "why", "w", "2026-12-08T10:00Z")], self.tmp)
        self.option("b", "named", at="2026-12-08T10:00:59Z")
        self.assertIn(("K6", "fork:x/b"), self.ids(self.flags()[1]))

    def test_k9_counts_seconds(self):
        self.opened()
        self.option("a")
        self.option("b")
        self.assertNotIn("K9", {f["check"] for f in self.flags("2026-12-10T10:00:00Z")[1]})
        self.assertIn(("K9", "fork:x"), self.ids(self.flags("2026-12-10T10:00:59Z")[1]))

    def test_k3_new_choice_needs_new_why(self):
        self.good()
        forks.append([row("fork:x", "chose", "b", "2026-12-08T11:00Z")], self.tmp)
        self.assertIn(("K3", "fork:x"), self.ids(self.flags()[1]))
        forks.append([row("fork:x", "why", "faster after all", "2026-12-08T11:00Z")], self.tmp)
        self.assertNotIn("K3", {f["check"] for f in self.flags()[1]})

    def test_k7_late_different_pick_does_not_clear(self):
        self.good("irreversible")
        forks.append([*pick("b", "2026-12-08T12:00Z")], self.tmp)
        self.assertIn(("K7", "fork:x"), self.ids(self.flags()[1]))

    def test_k7_late_matching_pick_does_not_clear(self):
        self.good("irreversible")
        forks.append([*pick("a", "2026-12-08T12:00Z")], self.tmp)
        self.assertIn(("K7", "fork:x"), self.ids(self.flags()[1]))

    def test_k7_pick_first_is_clean(self):
        self.signed_ok()
        self.opened(stakes="irreversible")
        self.option("a", "built", evidence="e")
        self.option("b", "tried", "saved", evidence="e", revisit_if="r")
        forks.append([*pick("a", receipt="approval:t"), row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        self.log = forks.load_log(self.tmp)
        self.assertEqual(forks.run_checks(self.log, self.depths, self.checks, AT, receipts=forks.load_receipts(self.tmp)), [])

    def test_same_time_rows_after_choice_dont_rewrite(self):
        """Codex 2: rows appended later with the same time (02:00Z vs 02:00:00Z) must not change the past."""
        self.opened(stakes="irreversible")
        self.option("a", "built", evidence="e", at="2026-12-08T02:00Z")
        forks.append([row("fork:x", "chose", "a", "2026-12-08T02:00Z"), row("fork:x", "why", "w", "2026-12-08T02:00Z")], self.tmp)
        self.option("b", "built", evidence="e", at="2026-12-08T02:00:00Z")
        forks.append(pick("a", "2026-12-08T02:00:00Z", "approval:t"), self.tmp)
        ids = self.ids(self.flags()[1])
        for k in ("K1", "K2", "K7", "K6"):
            self.assertIn((k, "fork:x" if k != "K6" else "fork:x/b"), ids, k)

    def test_stakes_downgrade_keeps_k2_and_k7(self):
        self.opened(stakes="irreversible")
        self.option("a", "built", evidence="e")
        self.option("b", "named")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        forks.append([row("fork:x", "stakes", "reversible", "2026-12-08T11:00Z")], self.tmp)
        ids = self.ids(self.flags()[1])
        self.assertIn(("K2", "fork:x"), ids)
        self.assertIn(("K7", "fork:x"), ids)

    def test_late_pick_and_repeat_choice_keep_k7(self):
        self.signed_ok()
        self.opened(stakes="irreversible")
        self.option("a", "built", evidence="e")
        self.option("b", "built", evidence="e")
        forks.append([row("fork:x", "chose", "a"), row("fork:x", "why", "w")], self.tmp)
        forks.append([*pick("a", "2026-12-08T11:00Z", "approval:t"), row("fork:x", "chose", "a", "2026-12-08T11:00Z"),
                      row("fork:x", "why", "again", "2026-12-08T11:00Z")], self.tmp)
        self.assertEqual(len(self.k7()), 1)


class AnalysisTest(Helpers):
    def test_pick_tried_after_pick_is_not_ready(self):
        self.opened()
        self.option("a", "built", evidence="e", at="2026-12-08T10:00Z")
        self.option("b", "named", at="2026-12-08T10:00Z")
        forks.append([row("fork:x", "chose", "a", "2026-12-08T10:00Z"), row("fork:x", "why", "w", "2026-12-08T10:00Z")], self.tmp)
        forks.append([*pick("b", "2026-12-08T12:00Z")], self.tmp)
        forks.append([row("fork:x/b", "depth", "tried", "2026-12-08T13:00Z")], self.tmp)
        st, fl = self.flags()
        a = forks.analyse(st, self.depths, fl, self.log)
        self.assertEqual((a["swaps"], a["swaps_ready"], a["swaps_not_ready"]), (["x"], [], ["x"]))

    def test_order_not_time_decides_ready(self):
        """An option appended in an earlier row than the pick was on the table, even with the same time."""
        self.good()
        self.option("c", "built", at="2026-12-08T12:00Z", evidence="e")
        forks.append([*pick("c", "2026-12-08T12:00Z")], self.tmp)
        st, fl = self.flags()
        a = forks.analyse(st, self.depths, fl, self.log)
        self.assertEqual((a["swaps"], a["swaps_ready"]), (["x"], ["x"]))

    def test_option_in_pick_batch_after_pick_not_ready(self):
        self.good()
        forks.append([*pick("b", "2026-12-08T12:00Z")[:2], row("fork:x/c", "label", "C", "2026-12-08T12:00Z")], self.tmp)
        forks.append([row("fork:x", "human_pick", "c", "2026-12-08T12:00Z"), row("fork:x/c", "depth", "built", "2026-12-08T12:00Z")], self.tmp)
        st, fl = self.flags()
        self.assertEqual(forks.analyse(st, self.depths, fl, self.log)["swaps_not_ready"], ["x"])

    def test_pick_batch_row_order(self):
        """Within one batch: the option row written before the pick row was on the table; strict means the pick row
        itself and anything after it don't count."""
        self.good()
        forks.append([*pick("b", "2026-12-08T12:00Z")[:2], row("fork:x/c", "label", "C", "2026-12-08T12:00Z"),
                      row("fork:x/c", "depth", "built", "2026-12-08T12:00Z"), row("fork:x/c", "evidence", "e", "2026-12-08T12:00Z"),
                      row("fork:x", "human_pick", "c", "2026-12-08T12:00Z")], self.tmp)
        st, fl = self.flags()
        self.assertEqual(forks.analyse(st, self.depths, fl, self.log)["swaps_ready"], ["x"])
        log = forks.load_log(self.tmp)
        i = len(log) - 1
        self.assertNotIn("human_pick", forks.upto(log, i, strict=True)["decisions"]["x"])
        self.assertIn("human_pick", forks.upto(log, i)["decisions"]["x"])

    def test_backdated_trial_after_pick_not_ready(self):
        self.good()
        self.option("c", "named", at="2026-12-08T10:00Z")
        forks.append(pick("c", "2026-12-08T12:00Z"), self.tmp)
        forks.append([row("fork:x/c", "depth", "built", "2026-12-08T09:00Z"), row("fork:x/c", "evidence", "e", "2026-12-08T09:00Z")], self.tmp)
        st, fl = self.flags()
        self.assertEqual(forks.analyse(st, self.depths, fl, self.log)["swaps_not_ready"], ["x"])

    def test_same_time_rechoice_after_pick_keeps_swap(self):
        self.good()
        forks.append(pick("b", "2026-12-08T12:00Z"), self.tmp)
        forks.append([row("fork:x", "chose", "b", "2026-12-08T12:00:00Z")], self.tmp)
        st, fl = self.flags()
        self.assertEqual(forks.analyse(st, self.depths, fl, self.log)["swaps"], ["x"])

    def test_origin_changed_after_pick_keeps_readiness(self):
        self.good()
        forks.append(pick("b", "2026-12-08T12:00Z"), self.tmp)
        forks.append([row("fork:x", "origin", "reconstructed", "2026-12-08T13:00Z")], self.tmp)
        st, fl = self.flags()
        a = forks.analyse(st, self.depths, fl, self.log)
        self.assertEqual((a["swaps_ready"], a["swaps_unknown"]), (["x"], []))

    def test_choice_after_pick_is_not_a_swap(self):
        self.opened()
        self.option("a", at="2026-12-08T10:00Z")
        self.option("b", at="2026-12-08T10:00Z")
        forks.append([*pick("b", "2026-12-08T11:00Z")], self.tmp)
        forks.append([row("fork:x", "chose", "a", "2026-12-08T12:00Z")], self.tmp)
        st, fl = self.flags()
        a = forks.analyse(st, self.depths, fl, self.log)
        self.assertEqual((a["human_picks"], a["compared"], a["swaps"], a["swap_rate"]), (1, 0, [], None))

    def test_later_rechoice_keeps_the_swap(self):
        self.good()
        forks.append([*pick("b", "2026-12-08T12:00Z")], self.tmp)
        forks.append([row("fork:x", "chose", "b", "2026-12-08T13:00Z")], self.tmp)
        st, fl = self.flags()
        self.assertEqual(forks.analyse(st, self.depths, fl, self.log)["swaps"], ["x"])

    def test_reconstructed_readiness_unknown(self):
        self.good()
        forks.append([row("fork:x", "origin", "reconstructed"), *pick("b", "2026-12-08T12:00Z")], self.tmp)
        st, fl = self.flags()
        a = forks.analyse(st, self.depths, fl, self.log)
        self.assertEqual((a["swaps_ready"], a["swaps_unknown"]), ([], ["x"]))

    def test_swap_and_ready(self):
        self.good()
        forks.append([*pick("b", "2026-12-08T12:00Z")], self.tmp)
        st, fl = self.flags()
        a = forks.analyse(st, self.depths, fl, self.log)
        self.assertEqual((a["swaps"], a["swaps_ready"], a["swap_rate"]), (["x"], ["x"], 1.0))
        self.assertEqual(a["by_stakes"]["reversible"], {"decisions": 1, "picked": 1, "swaps": 1})

    def test_swap_not_ready_when_added_with_pick(self):
        self.good()
        self.option("c", "named", at="2026-12-08T12:00Z")
        forks.append([*pick("c", "2026-12-08T12:00Z")], self.tmp)
        st, fl = self.flags()
        a = forks.analyse(st, self.depths, fl, self.log)
        self.assertEqual((a["swaps"], a["swaps_ready"]), (["x"], []))

    def test_agree_is_not_swap(self):
        self.good()
        forks.append([*pick("a")], self.tmp)
        st, fl = self.flags()
        a = forks.analyse(st, self.depths, fl, self.log)
        self.assertEqual((a["swaps"], a["swap_rate"]), ([], 0.0))

    def test_saved_waiting_and_closed(self):
        self.good()
        st, fl = self.flags()
        self.assertEqual([s["item"] for s in forks.analyse(st, self.depths, fl, self.log)["saved_waiting"]], ["fork:x/b"])
        forks.append([row("fork:x", "status", "closed")], self.tmp)
        st, fl = self.flags()
        self.assertEqual(forks.analyse(st, self.depths, fl, self.log)["saved_waiting"], [])

    def test_explored_counts_depth_rows(self):
        self.good()
        st, fl = self.flags()
        a = forks.analyse(st, self.depths, fl, self.log)
        self.assertEqual((a["options"], a["explored"], a["depth_mix"]["built"], a["depth_mix"]["tried"]), (2, 2, 1, 1))


class BuildTest(unittest.TestCase):
    def test_committed_views_are_fresh(self):
        """views/ and index.html must equal a rebuild from the committed rows (at the recorded time)."""
        _, _, _, out = forks.build(write=False, at=open(os.path.join(HERE, "views", "built-at.txt")).read().strip())
        for p, text in out.items():
            with open(os.path.join(HERE, p), encoding="utf-8") as f:
                self.assertEqual(f.read(), text, p + " is stale: run python forks.py build --at <built-at.txt>")

    def test_page_embeds_data_safely(self):
        log = [row("fork:x", "ask", "</script><b>hi"), row("fork:x/a", "label", "A")]
        st = forks.fold(log)
        _, depths, checks = forks.load_rules()
        html_out = forks.page(forks.public(st), forks.analyse(st, depths, [], log), [], depths, checks)
        self.assertNotIn("</script><b>", html_out)
        blob = re.search(r"const DATA = (.*);\n", html_out).group(1)
        self.assertEqual(json.loads(blob.replace("<\\/", "</"))["decisions"]["x"]["ask"], "</script><b>hi")

    def test_wide_views(self):
        st = forks.fold([row("fork:x", "ask", "?"), row("fork:x", "where", "pr:1"), row("fork:x", "where", "pr:2"),
                         row("fork:x/a", "label", "A, with comma")])
        w = forks.wide(forks.public(st))
        d = list(csv.DictReader(io.StringIO(w["views/decisions.csv"])))
        o = list(csv.DictReader(io.StringIO(w["views/options.csv"])))
        self.assertEqual((d[0]["where"], o[0]["label"], o[0]["decision"]), ("pr:1; pr:2", "A, with comma", "x"))

    def test_incremental_fold_matches_full_fold(self):
        log = forks.load_log()
        state = forks.fold(log[:5])
        for i in range(6, len(log) + 1, 97):
            state = forks.fold(log[:i], state=state)
        state = forks.fold(log, state=state)
        self.assertEqual(state, forks.fold(log))

    def test_seed_log_passes_its_own_gate(self):
        attrs, _, _ = forks.load_rules()
        log = forks.load_log()
        self.assertTrue(log)
        forks.gate(log, [], attrs)


class QuickAndHarvestTest(Tmp):
    def test_quick_records_complete_clean_fork_in_one_command(self):
        rc = self.cli(
            "quick", "How should we escape JSON inside script tags?",
            "--win", "Escape </ and <!-- | 11-line fix, 0 blank pages in Chrome",
            "--alt", "Base64 JSON payload | data | Unreadable HTML diffs and slower boot",
            "--by", "antigravity-derpy", "--at", AT,
        )
        self.assertEqual(rc, 0)
        st, fl = self.flags()
        self.assertEqual(fl, [])
        d = st["decisions"]["how-should-we-escape-json-inside-scr"]
        self.assertEqual(d["chose"], "escape-and")
        self.assertEqual(d["status"], "chosen")
        self.assertIn("Why not: Unreadable HTML diffs", d["options"]["base64-json-payload"]["result"])

    def test_quick_refuses_missing_why_not_and_writes_nothing(self):
        self.assertEqual(self.cli(
            "quick", "Which parser?",
            "--win", "Streaming CSV | Constant RAM",
            "--alt", "Full DOM load | data",
            "--by", "antigravity-derpy", "--at", AT,
        ), 2)
        self.assertEqual(forks.load_log(self.tmp), [])

    def test_quick_saved_option_requires_revisit_and_passes_k4(self):
        self.assertEqual(self.cli(
            "quick", "Cache layer?",
            "--win", "SQLite WAL | Already in stdlib",
            "--alt", "DuckDB parquet cache | saved | Overkill under 50k rows",
            "--by", "antigravity-derpy", "--at", AT,
        ), 2)
        self.assertEqual(self.cli(
            "quick", "Cache layer?",
            "--win", "SQLite WAL | Already in stdlib",
            "--alt", "DuckDB parquet cache | saved | Overkill under 50k rows | revisit:when tables top 1M rows",
            "--by", "antigravity-derpy", "--at", AT,
        ), 0)
        self.assertEqual(self.flags()[1], [])

    def test_u9_harvest_commit_trailers_records_clean_fork_and_enforces_why_not(self):
        good_msg = (
            "Fix pagekit script escaping\n\n"
            "Fork: How to keep JSON safe inside HTML <script>?\n"
            "Fork-Win: Escape </ and <!-- in pagekit.js | Zero runtime overhead and readable source\n"
            "Fork-Alt: External .json fetch | data | Breaks single-file offline file:// pages\n"
        )
        self.assertEqual(self.cli("harvest", "--message", good_msg, "--by", "antigravity-derpy", "--at", AT), 0)
        st, fl = self.flags()
        self.assertEqual(fl, [])
        self.assertEqual(len(st["decisions"]), 1)
        bad_msg = (
            "Fork: Missing why_not?\n"
            "Fork-Win: Option A | Works\n"
            "Fork-Alt: Option B | data\n"
        )
        before = len(forks.load_log(self.tmp))
        self.assertEqual(self.cli("harvest", "--message", bad_msg, "--by", "antigravity-derpy", "--at", AT), 2)
        self.assertEqual(len(forks.load_log(self.tmp)), before)

    def test_non_chosen_needs_why_not_check_kind(self):
        rows = forks.read_csv(os.path.join(self.tmp, "checks.csv"))
        rows.append({"id": "K11", "kind": "non_chosen_needs_why_not", "stakes": "reversible|costly|irreversible",
                     "n": "", "severity": "warn", "says": "Non-chosen option lacks why_not.", "why": "Avoid repeats."})
        with open(os.path.join(self.tmp, "checks.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        _, _, checks = forks.load_rules(self.tmp)
        self.opened()
        forks.append([row("fork:x/a", "label", "A"), row("fork:x/b", "label", "B"),
                      row("fork:x", "chose", "a"), row("fork:x", "why", "faster")], self.tmp)
        fl = forks.run_checks(forks.load_log(self.tmp), self.depths, checks, AT)
        self.assertIn(("K11", "fork:x/b"), self.ids(fl))


if __name__ == "__main__":
    unittest.main()
