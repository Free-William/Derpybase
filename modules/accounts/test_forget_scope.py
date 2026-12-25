"""C86 F3. Forget includes old identities and binds approval to current data."""
from test_accounts import m06_claims, NOW, TODAY, ac, k, rt, unittest


class ForgetScope(unittest.TestCase):
    def setUp(self):
        self.c = ac.demo()

    def start(self):
        ac.ask(self.c, "req:erase", "acct:m06", "forget", "user:member-m06", NOW)
        return ac.handle(self.c, "req:erase", "user:pat", NOW, on=TODAY)

    def approve(self, s):
        return ac.resume_request(self.c, s, "user:dana", NOW, approve_it=True,
                                 decision_id="erase", digest=s["ctx"]["erase_digest"])

    def identity(self, e, value, expired=False):
        fields = {"acct.account": "acct:m06"}
        if e.startswith("link:"):
            fields.update({"acct.kind": "claim.member", "acct.value": value})
        else:
            fields["acct.subject"] = value
        ac.propose(self.c, e, [dict(entity=e, attr=a, value=v, valid_to="2026-12-01" if expired else None)
                               for a, v in fields.items()], NOW, "user:sam")
        if expired:
            ac.approve(self.c, e, "user:carol", "approve-"+e, NOW)

    def claim(self, member):
        rt.load_data(self.c, "visit", [dict(entity="claim:visit", attr=a, value=v)
                                      for a, v in (("claim.member", member), ("claim.dx", "old-note"))], NOW)

    def test_expired_and_pending(self):
        self.identity("link:old", "old-id", True)
        self.identity("signin:old", "old-login", True)
        self.identity("signin:pending", "pending-login")
        self.identity("link:pending", "m02")
        self.claim("old-id")
        s = self.start()
        self.assertNotIn("claim:c04", s["ctx"]["records"])
        self.approve(s)
        for e, a in (("claim:visit", "claim.dx"), ("link:old", "acct.value"),
                     ("signin:old", "acct.subject"), ("signin:pending", "acct.subject"),
                     ("link:pending", "acct.value")):
            self.assertEqual({v for v, in self.c.execute("SELECT value FROM store WHERE entity=? AND attr=?", (e,a))},
                             {ac.ERASED}, e)

    def test_new_record_needs_review(self):
        s = self.start()
        self.claim("m06")
        with self.assertRaisesRegex(k.Refusal, "review"):
            self.approve(s)

    def test_new_signin_needs_review(self):
        s = self.start()
        self.identity("signin:extra", "extra-login")
        with self.assertRaisesRegex(k.Refusal, "review"):
            self.approve(s)

    def test_short_and_numeric_tokens(self):
        self.identity("signin:x", "XY")
        self.identity("signin:y", "123456789")
        k._receipts(self.c, "request:req:erase:note", [("note", "", "", "", "pass", "XY 123456789 XYZ")])
        self.approve(self.start())
        self.assertEqual(self.c.execute("SELECT detail FROM receipts WHERE run_id='request:req:erase:note'").fetchone()[0],
                         "[erased] [erased] XYZ")

    def test_correction_receipt_omits_value(self):
        ac.ask(self.c, "req:edit", "acct:m06", "correct", "user:member-m06", NOW,
               target=sorted(m06_claims())[0] + ".claim.dx", value="private-note")
        ac.handle(self.c, "req:edit", "user:pat", NOW, on=TODAY)
        detail, = self.c.execute("SELECT detail FROM receipts WHERE run_id='request:req:edit:propose'").fetchone()
        self.assertIn("proposed", detail)
        self.assertNotIn("private-note", detail)

    def test_legacy_escaped_proposal_and_similar_request_id(self):
        secret = "line one\nline two"
        ac.ask(self.c, "req:old", "acct:m06", "correct", "user:member-m06", NOW, value=secret)
        detail = "claim:c01.claim.dx proposed as %r beside the original (tool)" % secret
        for req in ("req:old", "req:old:other"):
            k._receipts(self.c, "request:%s:propose" % req, [("propose", "", "", "", "pass", detail)])
        self.approve(self.start())
        notes = dict(self.c.execute("SELECT run_id, detail FROM receipts WHERE run_id GLOB 'request:*:propose'"))
        self.assertEqual(notes["request:req:old:propose"], detail.replace(repr(secret), ac.ERASED))
        self.assertEqual(notes["request:req:old:other:propose"], detail)
