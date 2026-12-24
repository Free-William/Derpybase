import unittest
import blind


class Trial(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(model=m, item=str(i), seconds="1.5", reply="first,\nsecond")
                     for m in ("model-A", "model-B") for i in range(5)]
        self.key, self.sheet = blind.blind(self.rows)
        for row in self.sheet:
            row.update(claim="1", job="0", verdict="1", inventions="2", why="branch absent")

    def test_roundtrip(self):
        self.assertFalse(any("model" in r or "seconds" in r for r in self.sheet))
        scored = blind.reconcile(self.key, self.sheet[::-1])
        self.assertEqual([(r["model"], r["item"]) for r in scored],
                         [(r["model"], r["item"]) for r in self.key])

    def test_empty_answer(self):
        self.key[0]["reply"] = self.sheet[0]["reply"] = ""
        self.assertRaises(ValueError, blind.reconcile, self.key, self.sheet)
        self.sheet[0].update(claim="0", verdict="0")
        self.assertEqual(len(blind.reconcile(self.key, self.sheet)), 10)

    def test_bad_inputs(self):
        for rows in ([], self.rows[:-1], self.rows + self.rows[:1]):
            self.assertRaises(ValueError, blind.blind, rows)
        for change in (dict(seconds="nan"), dict(reply="I am MODEL-A")):
            self.assertRaises(ValueError, blind.blind, [dict(self.rows[0], **change)] + self.rows[1:])

    def test_bad_returns(self):
        for rows in (self.sheet[:-1], self.sheet + self.sheet[:1]):
            self.assertRaises(ValueError, blind.reconcile, self.key, rows)
        for change in (dict(reply="edited"), dict(claim="2"), dict(item="other"),
                       dict(why=""), dict(inventions="-1"), dict(id="unknown")):
            rows = [dict(self.sheet[0], **change)] + self.sheet[1:]
            self.assertRaises(ValueError, blind.reconcile, self.key, rows)
