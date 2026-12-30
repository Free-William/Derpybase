"""C86 F4. Only complete requests from the recorded requester enter the queue."""
from test_accounts import NOW, TODAY, ac, k, unittest


class RequestSource(unittest.TestCase):
    def setUp(self):
        self.c = ac.demo()
        ac.ask(self.c, "req:ok", "acct:m06", "see", "user:member-m06", NOW)

    def test_source_must_match(self):
        fields = {"req.kind": "see", "req.subject": "acct:m06",
                  "req.asked_by": "user:member-m06", "req.asked_on": TODAY}
        ac.propose(self.c, "ask-other", [{"entity": "req:other", "attr": a, "value": v}
                                        for a, v in fields.items()], NOW, "user:bob")
        with self.assertRaisesRegex(k.Refusal, "source"):
            ac.handle(self.c, "req:other", "user:pat", NOW)

    def test_incomplete_request_does_not_hide_valid_deadlines(self):
        before = ac.due(self.c, NOW, TODAY)
        self.assertEqual(len(before), 1)
        ac.propose(self.c, "ask-part", [{"entity": "req:part", "attr": "req.kind", "value": "see"}],
                   NOW, "user:bob")
        self.assertEqual(ac.due(self.c, NOW, TODAY), before)
        with self.assertRaisesRegex(k.Refusal, "incomplete"):
            ac.handle(self.c, "req:part", "user:pat", NOW)
