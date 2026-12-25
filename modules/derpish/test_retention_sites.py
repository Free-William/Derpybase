import unittest

import compile as compiler
import derpish


class RetentionSites(unittest.TestCase):
    def test_group_before_filtering(self):
        lang = derpish.Language(packs=["bi"])
        rows = [dict(site="A", period="before", person="01"),
                dict(site="A", period="now", person="1"),
                dict(site="B", period="older"),
                dict(site="C", period="now"),
                dict(site="D", period="before", person="1"),
                dict(site="D", period="now", person="1")]
        for report, a, d in (("people in both", 0, 1), ("people only before", 1, 0),
                             ("people only now", 1, 0), ("retention by subtraction", 0, 1)):
            key = "site checked " + report, "business/reporting"
            for result in (derpish.run(lang, *key, {"rows": rows}), compiler.load_python(lang, *key)(rows)):
                self.assertEqual(set(result), set("ABCD"))
                self.assertEqual((result["A"], result["B"], result["D"]), (a, 0, d))
                self.assertEqual(result["C"].note, "person is missing")
