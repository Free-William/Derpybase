import itertools
import json
import sqlite3
import unittest

import compile as compiler
import derpish as d


class Slots(unittest.TestCase):
    def test_endpoints(self):
        lang = d.Language(packs=["booking"])
        scope = "calendar/booking"
        fields = ["first start", "first end", "second start", "second end", "duration"]
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute('CREATE TABLE pairs("first start","first end","second start","second end",duration)')
        slot_sql = compiler.checked_sql(con, "pairs", lang, "pair slot", scope)
        names = ["checked slot start", "checked slot end"]
        sql = [compiler.checked_sql(con, "pairs", lang, name, scope) for name in names]
        loaded = [compiler.load_python(lang, name, scope) for name in names]
        for name in names:
            self.assertFalse(d.round_trip(lang, name, scope))
        maximum = 2**63 - 1
        limits = [-maximum, -1, 0, 1, 2**53 + 1, maximum - 1, maximum]
        samples = itertools.chain(itertools.product(range(-1, 3), repeat=5),
                                  ((a, b, a, b, n) for a, b, n in itertools.product(limits, repeat=3)),
                                  [(540, 600, 570, 630, 30), (540, 600, 570, 630, 31)])
        for row in samples:
            a, b, c, end, duration = row
            start = max(a, c)
            finish = start + duration
            fits = duration > 0 and finish <= min(b, end)
            con.execute("DELETE FROM pairs")
            con.execute("INSERT INTO pairs VALUES (?,?,?,?,?)", row)
            value, reason = con.execute(slot_sql).fetchone()
            if fits:
                self.assertIsNone(reason, row)
                self.assertEqual(json.loads(value), {"start": start, "end": finish}, row)
            else:
                self.assertEqual((value, reason), (None, "no shared slot long enough"), row)
            pair = dict(zip(fields, row))
            for name, query, run, expected in zip(names, sql, loaded, (start, finish)):
                want = (expected, None) if fits else (None, "no shared slot long enough")
                self.assertEqual(con.execute(query).fetchone(), want, row)
                for v in (run(pair), d.run(lang, name, scope, {"pair": pair})):
                    self.assertEqual((None, v.note) if isinstance(v, d.Held) else (v, None), want, row)
        for i, bad in itertools.product(range(5), (None, "1", b"1", 1.5, -2**63)):
            row = [0, 3, 1, 4, 2]
            row[i] = bad
            con.execute("DELETE FROM pairs")
            con.execute("INSERT INTO pairs VALUES (?,?,?,?,?)", row)
            held = d.run(lang, "pair slot", scope, {"pair": dict(zip(fields, row))})
            self.assertIsInstance(held, d.Held, row)
            self.assertEqual(con.execute(slot_sql).fetchone(), (None, held.note), row)
            for query in sql:
                value, reason = con.execute(query).fetchone()
                self.assertIsNone(value)
                self.assertIn(fields[i], reason)
