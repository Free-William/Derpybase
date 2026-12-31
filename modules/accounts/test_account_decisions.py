"""C86 F7. Every pending row and the actual decision time count."""
from test_accounts import NOW, TODAY, ac, k, unittest


class Decisions(unittest.TestCase):
    def setUp(self):
        self.c = ac.demo()

    def stage(self, *rows):
        self.n = getattr(self, "n", 0) + 1
        ac.propose(self.c, "changes" if self.n == 1 else "changes%d" % self.n, [dict(entity="acct:bob", attr="acct."+a, value=v, **dates)
                                      for a, v, dates in rows], NOW, "user:sam")

    def test_terminal_state_cannot_expire(self):
        self.stage(("status", "closed", dict(valid_from=TODAY, valid_to="2026-12-13")))
        with self.assertRaisesRegex(k.Refusal, "expire"):
            ac.approve(self.c, "acct:bob", "user:carol", "close", NOW)

    def test_every_principal_is_checked(self):
        # Two batches: the gate now holds two values for one attr in a single batch as a conflict.
        self.stage(("principal", "user:unknown", dict(valid_from=TODAY)))
        self.stage(("principal", "user:bob", dict(valid_from="2026-12-15")))
        with self.assertRaisesRegex(k.Refusal, "unknown"):
            ac.approve(self.c, "acct:bob", "user:carol", "change", NOW)

    def test_rejecting_label_leaves_status_proposer(self):
        self.stage(("status", "suspended", {}), ("label", "Robert", {}))
        k.reject(self.c, "acct:bob", "user:carol", "label", NOW, attr="acct.label")
        self.assertEqual(ac._proposers(self.c, "acct:bob"), {"user:sam"})

    def test_minute_means_zero_seconds(self):
        ac.ask(self.c, "req:later", "acct:m06", "forget", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:later", "user:pat", NOW[:-1]+":59Z", on=TODAY)
        with self.assertRaisesRegex(k.Refusal, "before"):
            ac.resume_request(self.c, s, "user:dana", NOW, approve_it=False, decision_id="decline")
