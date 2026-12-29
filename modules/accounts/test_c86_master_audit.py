# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""C86 round two (Antigravity, 12-29, read on master): the accounts findings ACC-01 to ACC-09. The ones PR 1096 had
already fixed stay here as guards, written the way the audit broke them."""
import json
import tempfile

from test_accounts import IDP, NOW, TODAY, ac, k, latest, unittest

rt = ac.rt


def finish(c, s):
    """Walk a forget through its person steps, each by someone allowed to take it."""
    while s["status"] == "waiting":
        step = s["steps"][s["next"]]["step"]
        kw = dict(approve_it=True, decision_id="d-%s-%s" % (s["ctx"]["req_id"], step))
        if step == "approve":
            kw["digest"] = s["ctx"].get("erase_digest")
        s = ac.resume_request(c, s, {"approve": "user:dana", "close": "user:carol", "decide": "user:carol"}.get(step, "user:pat"),
                              latest(c), **kw)
    return s


class ErasureLeavesNoText(unittest.TestCase):   # ACC-02
    def test_decision_reasons_lose_the_erased_values(self):
        c = ac.demo()
        ac.ask(c, "req:m06-corr", "acct:m06", "correct", "user:member-m06", "2026-12-12T05:00Z",
               target="claim:c01.claim.dx", value="G43-SECRET-DX", why="m06 private migraine note")
        finish(c, ac.handle(c, "req:m06-corr", "user:pat", "2026-12-12T05:00Z", on=TODAY))
        reasons = lambda: " ".join(r for r, in c.execute("SELECT reason FROM decisions"))  # noqa: E731
        self.assertIn("G43-SECRET-DX", reasons())   # the approval named the corrected value
        # someone else's record that happens to hold the same text: its decision is not the person's to erase
        rt._stage_admit(c, "other", [{"entity": "claim:c02", "attr": "claim.dx", "value": "G43-SECRET-DX"}],
                        "2026-12-12T05:20Z", "user:erin", rt.STRICT)
        k.approve(c, "claim:c02", "user:carol", "dec-c02", "2026-12-12T05:25Z", attr="claim.dx")
        ac.ask(c, "req:f", "acct:m06", "forget", "user:member-m06", NOW)
        s = finish(c, ac.handle(c, "req:f", "user:pat", NOW, on=TODAY))
        self.assertEqual(s["status"], "done")
        text = " ".join(r for d, r in c.execute("SELECT decision_id, reason FROM decisions") if d != "dec-c02")
        for gone in ("G43-SECRET-DX", "Member m06", "'m06'", "'member-m06'", "migraine"):
            self.assertNotIn(gone, text)
        self.assertIn("rights.kind='user'", text)   # what wasn't the person's stays as it was
        self.assertIn("G43-SECRET-DX", c.execute("SELECT reason FROM decisions WHERE decision_id='dec-c02'").fetchone()[0])

    def test_hold_reasons_and_escaped_values_go_too(self):   # PR 122 review F01, F02, P2-3 (antigravity 12-29)
        c = ac.demo()
        v = "O'Brien\nSECRET-LINE"
        ac.ask(c, "req:m06-nl", "acct:m06", "correct", "user:member-m06", "2026-12-12T05:00Z",
               target="claim:c01.claim.dx", value=v, why="m06 note")
        finish(c, ac.handle(c, "req:m06-nl", "user:pat", "2026-12-12T05:00Z", on=TODAY))
        # an older decision that quoted the value the way %r and JSON write it, and one naming m06 inside longer tokens
        k.decide(c, "dec-m06-r", "claim:c01.claim.dx", "approve", "approved by user:carol: claim.dx=%r (#1044)" % v,
                 "user:carol", "2026-12-12T05:30Z")
        k.decide(c, "dec-m06-j", "claim:c01.claim.dx", "approve", "approved by user:carol: claim.dx=%s" % json.dumps(v),
                 "user:carol", "2026-12-12T05:31Z")
        k.decide(c, "dec-m06-t", "claim:c01.claim.dx", "approve", "for m06-patient, mail m06@other.example",
                 "user:carol", "2026-12-12T05:32Z")
        # two sources disagree about one of m06's claims: both values are held, each quoted in its hold's reason
        k.stage(c, "conflict", [{"source_row": "x-%d" % i, "entity": "claim:c01", "attr": "claim.dx", "value": val,
                                 "source": src, "origin": "supplied", "valid_from": None, "valid_to": None}
                                for i, (src, val) in enumerate((("s1", "HLD-SECRET-A"), ("s2", "HLD-SECRET-B")))])
        k.admit(c, "conflict", "2026-12-12T05:40Z")
        held = lambda: " ".join(r for r, in c.execute(  # noqa: E731
            "SELECT reason FROM holds WHERE entity='claim:c01' AND attr='claim.dx'"))
        self.assertIn("HLD-SECRET-A", held())
        ac.ask(c, "req:f", "acct:m06", "forget", "user:member-m06", NOW)
        s = finish(c, ac.handle(c, "req:f", "user:pat", NOW, on=TODAY))
        self.assertEqual(s["status"], "done")
        for gone in ("HLD-SECRET-A", "HLD-SECRET-B"):
            self.assertNotIn(gone, held())
        self.assertIn("sources disagree", held())   # the hold and why it was held stay
        text = " ".join(r for r, in c.execute("SELECT reason FROM decisions WHERE decision_id LIKE 'dec-m06-%'"))
        for gone in ("SECRET-LINE", "Brien", "m06-patient", "m06@"):
            self.assertNotIn(gone, text)
        self.assertIn("approved by user:carol", text)

    def test_json_with_non_ascii_and_both_quotes_goes_too(self):   # PR 122 fold recheck F2-04 (antigravity 12-29)
        c = ac.demo()
        v = 'Ren\u00e9e\'s "VIP"\nSECRET-JU'
        ac.ask(c, "req:m06-ju", "acct:m06", "correct", "user:member-m06", "2026-12-12T05:00Z",
               target="claim:c01.claim.dx", value=v, why="m06 note")
        finish(c, ac.handle(c, "req:m06-ju", "user:pat", "2026-12-12T05:00Z", on=TODAY))
        k.decide(c, "dec-mix-ju", "claim:c01.claim.dx", "approve",
                 "approved by user:carol: claim.dx=%s" % json.dumps(v, ensure_ascii=False), "user:carol", "2026-12-12T05:30Z")
        ac.ask(c, "req:f", "acct:m06", "forget", "user:member-m06", NOW)
        self.assertEqual(finish(c, ac.handle(c, "req:f", "user:pat", NOW, on=TODAY))["status"], "done")
        reason = c.execute("SELECT reason FROM decisions WHERE decision_id='dec-mix-ju'").fetchone()[0]
        self.assertNotIn("SECRET-JU", reason)
        self.assertNotIn("Ren\u00e9e", reason)


class ClosedAccountsHoldNothing(unittest.TestCase):   # ACC-06
    def setUp(self):
        self.c = ac.demo()
        ac.change_status(self.c, "acct:pat", "closed", "user:sam", "2026-12-12T05:00Z")
        ac.approve(self.c, "acct:pat", "user:carol", "close-pat", "2026-12-12T05:05Z")

    def test_closed_handler_cannot_run_requests_what_if_or_audit(self):
        ac.ask(self.c, "req:p1", "acct:m06", "see", "user:member-m06", NOW)
        with self.assertRaises(k.Refusal):
            ac.handle(self.c, "req:p1", "user:pat", NOW, on=TODAY)
        with self.assertRaises(k.Refusal):
            ac.what_if(self.c, "user:pat", "user:bob", NOW, TODAY, join=["grp:east-analysts"], record=False)
        with self.assertRaises(k.Refusal):
            ac.rights_audit(self.c, "user:pat", NOW)

    def test_closed_account_cannot_approve_rights(self):
        rt.propose(self.c, "r", [{"entity": "rule:x", "attr": "rights.applies_to", "value": "claim"}], NOW, "user:sam")
        with self.assertRaises(k.Refusal):
            rt.approve(self.c, "rule:x", "user:pat", "x", NOW)

    def test_suspended_frank_holds_no_capability(self):
        snap = rt.Rights(self.c, NOW, TODAY)
        self.assertFalse(snap.can("user:frank", "view", "project:claims")["allowed"])

    def test_one_closed_account_beside_an_active_one_does_not_block(self):
        c = ac.demo()
        ac.propose(c, "old", [{"entity": "acct:bob-old", "attr": a, "value": v} for a, v in
                              (("acct.principal", "user:bob"), ("acct.label", "Bob (old)"), ("acct.status", "active"))],
                   "2026-12-12T05:00Z", "user:sam")
        ac.approve(c, "acct:bob-old", "user:carol", "bob-old", "2026-12-12T05:05Z")
        ac.change_status(c, "acct:bob-old", "closed", "user:sam", "2026-12-12T05:10Z")
        ac.approve(c, "acct:bob-old", "user:carol", "bob-old-close", "2026-12-12T05:15Z")
        snap = rt.Rights(c, "2026-12-12T05:20Z", TODAY)
        self.assertNotIn("user:bob", snap.inactive)
        self.assertEqual(ac.sign_in(c, IDP, "b71c-bob", "2026-12-12T05:20Z", on=TODAY)["principal"],
                         ac.sign_in(ac.demo(), IDP, "b71c-bob", NOW, on=TODAY)["principal"])


    def test_preview_with_a_closed_old_account_matches_doing_it(self):   # PR 122 review F1 (codex on beast)
        c = ac.demo()
        ac.propose(c, "old", [{"entity": "acct:bob-old", "attr": a, "value": v} for a, v in
                              (("acct.principal", "user:bob"), ("acct.label", "Bob (old)"), ("acct.status", "active"))],
                   "2026-12-12T05:00Z", "user:sam")
        ac.approve(c, "acct:bob-old", "user:carol", "bob-old", "2026-12-12T05:05Z")
        ac.change_status(c, "acct:bob-old", "closed", "user:sam", "2026-12-12T05:10Z")
        ac.approve(c, "acct:bob-old", "user:carol", "bob-old-close", "2026-12-12T05:15Z")
        w = ac.what_if(c, "user:dana", "user:bob", NOW, TODAY, join=["grp:east-analysts"], record=False)
        self.assertEqual(w["can_read"], [True, True])
        ids = lambda out: {x.get("_entity") or x.get("entity") for x in out["rows"]}  # noqa: E731
        old = ids(rt.read(c, "user:bob", "claim", "project:claims", NOW, on=TODAY))
        eid = ac.add_member(c, "user:bob", "grp:east-analysts", "user:sam", NOW)
        ac.approve(c, eid, "user:pat", "do-it", "2026-12-12T06:30Z")
        new = ids(rt.read(c, "user:bob", "claim", "project:claims", "2026-12-12T06:30Z", on=TODAY))
        self.assertTrue(new - old)
        self.assertEqual(w["readable_rows_gained"], sorted(new - old))
        self.assertEqual(w["readable_rows_lost"], sorted(old - new))


class RequestsKeepTheirShape(unittest.TestCase):   # ACC-07
    def test_a_request_id_must_be_a_request(self):
        c = ac.demo()
        with self.assertRaises(k.Refusal):
            ac.ask(c, "acct:alice", "acct:m06", "see", "user:member-m06", NOW)
        self.assertFalse(c.execute("SELECT 1 FROM store WHERE entity='acct:alice' AND attr LIKE 'req.%'").fetchone())

    def test_a_proposal_cannot_rewrite_a_live_request(self):   # guard: fixed in PR 1096
        c = ac.demo()
        ac.ask(c, "req:h1", "acct:m06", "see", "user:member-m06", NOW)
        ac.propose(c, "hij", [{"entity": "req:h1", "attr": "req.kind", "value": "forget"}], NOW, "user:erin")
        self.assertEqual(ac.Accounts(c, known_at=NOW).requests()["req:h1"]["req.kind"], "see")

    def test_a_finished_request_is_not_overdue(self):   # guard: fixed in PR 1096
        c = ac.demo()
        ac.ask(c, "req:d1", "acct:m06", "see", "user:member-m06", NOW)
        self.assertEqual(ac.handle(c, "req:d1", "user:pat", NOW, on=TODAY)["status"], "done")
        self.assertEqual(ac.due(c, NOW, "2027-03-01"), [])


class AuditTime(unittest.TestCase):   # ACC-08
    def test_audit_at_a_minute_leaves_out_later_seconds(self):
        c = ac.demo()
        ac.sign_in(c, IDP, "8f3a-alice", "2026-12-12T06:00:59Z", on=TODAY)
        runs = [s["run"] for s in ac.rights_audit(c, "user:dana", NOW)["sign_ins"]]
        self.assertFalse([r for r in runs if "06:00:59" in r])
        runs = [s["run"] for s in ac.rights_audit(c, "user:dana", "2026-12-12T06:01Z")["sign_ins"]]
        self.assertTrue([r for r in runs if "06:00:59" in r])

    def test_what_if_writes_nothing_when_told_not_to(self):   # guard: fixed in PR 1096
        c = ac.demo()
        before = c.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
        w = ac.what_if(c, "user:dana", "user:bob", NOW, TODAY, join=["grp:east-analysts"], record=False)
        self.assertFalse(w["written"])
        self.assertEqual(c.execute("SELECT COUNT(*) FROM receipts").fetchone()[0], before)


class RecordedOrder(unittest.TestCase):
    def test_the_later_of_two_pending_status_changes_is_the_one_shown(self):
        # the kernel now supersedes an approved row itself, so the recorded order shows on pending rows
        c = ac.demo()
        ac.propose(c, "s1", [{"entity": "acct:bob", "attr": "acct.status", "value": "suspended", "valid_from": "2026-12-01"}],
                   "2026-12-12T05:00Z", "user:sam")
        ac.propose(c, "s2", [{"entity": "acct:bob", "attr": "acct.status", "value": "closed"}], "2026-12-12T05:01Z", "user:sam")
        self.assertEqual(ac.Accounts(c, known_at="2026-12-12T05:02Z", on=TODAY).proposed["acct:bob"]["acct.status"], "closed")

    def test_what_if_shows_what_the_rules_give_a_suspended_person(self):
        w = ac.what_if(ac.demo(), "user:dana", "user:frank", NOW, TODAY, leave=["grp:contractors"], record=False)
        self.assertEqual(w["capabilities_gained"], ["download_summary on project:claims"])   # view was never lost
        self.assertEqual(w["can_read"], [False, False])   # but a suspended account reads nothing either way


class Guards(unittest.TestCase):   # ACC-01, 03, 04, 05, 09: fixed in PR 1096, kept as the audit broke them
    def setUp(self):
        self.c = ac.demo()

    def test_acc01_frank_sees_no_patients_claims(self):
        ac.ask(self.c, "req:f1", "acct:frank", "see", "user:frank", NOW)
        try:
            s = ac.handle(self.c, "req:f1", "user:pat", NOW, on=TODAY)
        except k.Refusal:
            return
        recs = (s["ctx"].get("answer") or {}).get("records") or {}
        self.assertFalse([e for e in recs if e.startswith("claim:")])

    def test_acc03_unknown_principal_cannot_decide_a_correction(self):
        ac.ask(self.c, "req:a1", "acct:m06", "correct", "user:member-m06", NOW, target="claim:c01.claim.dx", value="x")
        s = ac.handle(self.c, "req:a1", "user:pat", NOW, on=TODAY)
        self.assertEqual(s["status"], "waiting")
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:nobody-attacker", latest(self.c), approve_it=True, decision_id="rogue")

    def test_acc04_rights_approve_refuses_accounts_rows(self):
        ac.change_status(self.c, "acct:frank", "active", "user:sam", NOW)
        with self.assertRaises(k.Refusal):
            rt.approve(self.c, "acct:frank", "user:pat", "res", NOW)

    def test_acc05_expired_sign_in_with_no_day_given(self):
        ac.propose(self.c, "s", [{"entity": "signin:old", "attr": a, "value": v, "valid_to": "2026-12-05"} for a, v in
                                 (("acct.account", "acct:alice"), ("acct.method", "oidc"), ("acct.issuer", IDP),
                                  ("acct.subject", "old-alice"))], "2026-12-06T10:00Z", "user:sam")
        ac.approve(self.c, "signin:old", "user:carol", "old", "2026-12-06T10:05Z")
        self.assertIsNone(ac.sign_in(self.c, IDP, "old-alice", NOW)["principal"])

    def test_acc09_handed_steps_still_fill_what_comes_next(self):
        for kind, step in (("forget", "retain"), ("export", "others"), ("see", "others")):
            c = ac.demo()
            ac.ask(c, "req:x", "acct:m06", kind, "user:member-m06", NOW)
            s = ac.handle(c, "req:x", "user:pat", NOW, on=TODAY, out_dir=tempfile.mkdtemp(),
                          handoffs=[{"task_kind": kind, "step": step, "done_by": "person"}])
            s = ac.resume_request(c, s, "user:pat", latest(c), ok=True, detail="looked")
            self.assertIn(s["status"], ("done", "waiting"), (kind, step))
            if kind != "forget":
                self.assertTrue(s["ctx"]["answer"]["records"], (kind, step))


if __name__ == "__main__":
    unittest.main()
