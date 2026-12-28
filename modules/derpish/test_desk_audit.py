"""Registration order, review rows and SQLite parity for the judged-events desk."""
import sys
from pathlib import Path
import sqlite3
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compile as compiler
import derpish as d

SCOPE = "games/judged events"


def panel(entry, judges="abcde"):
    return [dict(entry=entry, judge=j, mark=i) for i, j in enumerate(judges)]


class Desk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lang = d.Language(packs=["judged-events"])

    def engines(self):
        key = "desk audit", SCOPE
        yield lambda r, m: d.run(self.lang, *key, dict(roster=r, rows=m), data="sandbox")
        yield compiler.load_python(self.lang, *key)
        namespace = {}
        exec(compiler.to_python(self.lang, *key), namespace)
        yield namespace["answer"]

    def test_missing(self):
        for audit in self.engines():
            for label in ("Rae", "Lee"):
                row = dict(name=label)
                report = audit([row, {}], [row, {}])
                for side in ("review roster", "review marks"):
                    named, unknown = report[side]
                    self.assertEqual(named["entry"].note, "missing entry")
                    self.assertEqual(named["entry"].kind, "missing")
                    self.assertEqual(named["name"], label)
                    self.assertEqual(unknown["entry"].note, "missing entry <name>")
                self.assertEqual(row, dict(name=label))
                self.assertEqual(report["scores"], {})

    def test_order(self):
        for audit in self.engines():
            bad = [dict(entry=x) for x in (" ", None, False, 1, d.Held("pending"))]
            out = audit([dict(entry=x) for x in "CAACB"] + bad,
                        bad + panel("X", "abcd") + panel("B") + panel("Q"))
            self.assertEqual(out["absent"], ["C", "A"])
            self.assertEqual(out["duplicates"], ["C", "A"])
            self.assertEqual(out["unexpected"], ["Q", "X"])
            self.assertEqual(out["scores"]["B"], 6)
            self.assertEqual(out["scores"]["X"].note, "need five rows and five judges")
            for side in ("review roster", "review marks"):
                self.assertEqual(out[side], bad)

    def test_incomplete_mark_fields(self):
        marks = [dict(entry="X", judge="a"), dict(entry="X", mark=5)]
        for audit in self.engines():
            out = audit([], marks + panel("Y"))
            self.assertEqual(out["review marks"], marks)
            self.assertEqual(out["scores"], {"Y": 6})

    def test_sql_parity(self):
        # SQL lowering takes one table. Independently derive the two-input desk
        # lists in SQLite, feeding named panels through both real SQL emitters.
        import json
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE marks(entry ANY, judge ANY, mark ANY) STRICT")
        db.execute("CREATE TABLE source(side TEXT, pos INTEGER, body TEXT)")
        # SQLite trim defaults to ASCII space. Match the language's whitespace
        # set for blank detection while retaining the original label in notes.
        whitespace = "".join(chr(i) for i in range(sys.maxunicode + 1) if chr(i).isspace())
        db.create_function("whitespace", 0, lambda: whitespace)
        db.execute("""
            CREATE VIEW desk AS SELECT side, pos, body, body ->> 'entry' AS id,
              CASE WHEN json_type(body,'$.entry') IS NULL THEN
                CASE WHEN json_type(body,'$.name')='text'
                  AND trim(body ->> 'name', whitespace())<>''
                  THEN 'missing entry' ELSE 'missing entry <name>' END END AS reason,
              coalesce(json_type(body,'$.entry')='text' AND trim(body ->> 'entry', whitespace())<>''
                AND (side='roster' OR (json_type(body,'$.judge') IS NOT NULL
                     AND json_type(body,'$.mark') IS NOT NULL)),0) AS accepted
            FROM source""")
        key = "checked results", SCOPE
        queries = [compiler.checked_sql(db, "marks", self.lang, *key, data="sandbox"),
                   compiler.to_sql(self.lang, *key, "marks", data="sandbox")]
        for audit in self.engines():
            for ids in ("", "CAACB", "BAACCB", "XCCX"):
                roster = [dict(entry=x) for x in ids] + [dict(name="Jo"), {}]
                marks = panel("X", "aabcd") + panel("B") + [dict(name="Bo"), dict(entry=" ")]
                for rows in (roster, marks):
                    rows.extend(dict(name=x) for x in (42, True, " Rae ", "\t", "\u00a0"))
                    rows.extend(dict(entry=x, judge="z", mark=1) for x in ("\t", "\u00a0"))
                db.execute("DELETE FROM source")
                db.execute("DELETE FROM marks")
                for side, rows in (("roster", roster), ("marks", marks)):
                    db.executemany("INSERT INTO source VALUES(?,?,?)",
                                   [(side, i, json.dumps(row)) for i, row in enumerate(rows)])
                db.execute("""INSERT INTO marks SELECT id, body ->> 'judge', body ->> 'mark'
                              FROM desk WHERE side='marks' AND accepted ORDER BY pos""")
                out = audit(roster, marks)
                for side in ("roster", "marks"):
                    expected = db.execute("""SELECT body,reason FROM desk WHERE side=?
                                             AND NOT accepted ORDER BY pos""", (side,)).fetchall()
                    actual = out["review " + side]
                    self.assertEqual(len(actual), len(expected))
                    for row, (body, reason) in zip(actual, expected):
                        self.assertEqual(getattr(row["entry"], "note", None), reason)
                        self.assertEqual({k: row[k] for k in json.loads(body)}, json.loads(body))
                for query in queries:
                    got = db.execute(query).fetchall()
                    self.assertEqual(len(got), len(out["scores"]))
                    self.assertEqual({k: (score, note) for k, _, score, note in got},
                                     {k: (None, v.note) if isinstance(v, d.Held) else (v, None)
                                      for k, v in out["scores"].items()})
                reg = "SELECT id FROM desk WHERE side='roster' AND accepted"
                for name, sql in [
                    ("duplicates", reg + " GROUP BY id HAVING count(*)>1 ORDER BY min(pos)"),
                    ("absent", reg + " AND id NOT IN (SELECT entry FROM marks) GROUP BY id ORDER BY min(pos)"),
                    ("unexpected", "SELECT entry FROM marks EXCEPT " + reg + " ORDER BY 1"),
                ]:
                    self.assertEqual(out[name], [r[0] for r in db.execute(sql)])


if __name__ == "__main__":
    unittest.main()
