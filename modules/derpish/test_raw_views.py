"""Raw identifiers must survive SQLite staging before grouping or set operations."""
import sqlite3
import unittest

import compile as cp
import derpish as dl


class RawViews(unittest.TestCase):
    def test_identity(self):
        for pack, name, scope, key, extra, values, expected in [
            ("library-circulation", "circulation report", "business/library circulation", "loan",
             "kind,day,due", [("out", "2024-02-20", "2024-02-27"), ("back", "2024-02-21", "")],
             [("007", None, "late", None), ("7", None, None, "return without checkout")]),
            ("bi", "checked people in both", "business/reporting", "person", "period",
             [("before",), ("now",)], [(0, None)]),
            ("bi", "checked people only before", "business/reporting", "person", "period",
             [("before",), ("now",)], [(1, None)]),
        ]:
            lang = dl.Language(packs=[pack])
            # Master 04004088 cannot compile the outer list-valued either. Exercise
            # its actual group and each-pile steps until the library split lands.
            if key == "loan" and lang.steps[name, scope][-1]["args"] == "ready|report|report":
                lang.programs[name, scope]["gives"] = "report"
            for kind, projection, safe in [
                ("", "*", True), ("", f'seq,"{key}",{extra}', True),
                (" ANY", "*", False), (" ANY", f"seq,cast({key} as text) as {key},{extra}", False),
                ("", f"seq,cast({key} as integer) as {key},{extra}", False),
            ]:
                with self.subTest(name=name, kind=kind, projection=projection):
                    db = sqlite3.connect(":memory:")
                    self.addCleanup(db.close)
                    db.execute(f"create table src(seq,{key}{kind},{extra})")
                    for i, (ident, data) in enumerate(zip(("007", "7"), values)):
                        row = (i, ident, *data)
                        db.execute("insert into src values (" + ",".join("?" * len(row)) + ")", row)
                    db.execute(f"create view v as select {projection} from src")
                    args = db, "v", lang, name, scope
                    with self.assertRaisesRegex(cp.SQLTableError, "view .*allow_raw_view"):
                        cp.run_sql_table(*args, order_col="seq")
                    opts = dict(order_col="seq", allow_raw_view=True)
                    if safe:
                        self.assertEqual(cp.run_sql_table(*args, **opts), expected)
                    else:
                        with self.assertRaisesRegex(cp.SQLTableError, "view .*raw"):
                            cp.run_sql_table(*args, **opts)

    def test_provenance(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""
            create table src(seq integer, person any, period any) strict;
            insert into src values (0,'007','before'),(1,'7','now');
            create view clean as select * from src;
            create view nested as select * from clean;
            create table calculated(seq, raw, period, person as (cast(raw as integer)));
            create view computed as select * from calculated;
            create temp view temporary as select * from src;
        """)
        args = dl.Language(packs=["bi"]), "checked people in both", "business/reporting"
        opts = dict(order_col="seq", allow_raw_view=True)
        self.assertEqual(cp.run_sql_table(db, "clean", *args, **opts), [(0, None)])
        for view in ("nested", "computed", "temporary"):
            self.assertTrue(cp.sql_table_problems(db, view, *args, **opts))
            with self.assertRaises(cp.SQLTableError):
                cp.check_sql_table(db, view, *args, **opts)
        self.assertEqual(cp.run_sql_table(db, "nested", *args, order_col="seq",
                                          require_raw=False), [(0, None)])

    def test_projection_names(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute('''create table src(seq, person, period, bad integer, "bad:1",
                    "TRUE" integer, "FALSE" text, column2, "NULL", "CURRENT_DATE",
                    "CURRENT_TIME", "CURRENT_TIMESTAMP", "a,b""c")''')
        args = dl.Language(packs=["bi"]), "checked people in both", "business/reporting"
        for projection, safe in [
            ("bad, bad", False), ('bad, "BAD"', False),
            ('"a,b""c"', True),
            *((word, False) for word in ("TRUE", "FALSE", "Null", "CURRENT_DATE",
                                         "current_time", "CURRENT_TIMESTAMP")),
            *((f'"{word}"', True) for word in ("NULL", "CURRENT_DATE", "CURRENT_TIME",
                                                "CURRENT_TIMESTAMP")),
        ]:
            with self.subTest(projection=projection):
                db.execute("drop view if exists v")
                db.execute(f"create view v as select seq,{projection},person,period from src")
                problems = cp.sql_table_problems(db, "v", *args, order_col="seq", allow_raw_view=True)
                self.assertEqual(not problems, safe, problems)

    def test_renamed_keys(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute('''create table src(seq, raw, bad as (cast(raw as integer)), "bad:1",
                    "TRUE" integer, "FALSE" text, column2)''')
        for projection in ('bad,bad', '"TRUE"', '"FALSE"'):
            with self.subTest(projection=projection):
                db.execute("drop view if exists v")
                db.execute(f"create view v as select seq,{projection} from src")
                columns = [r[1] for r in db.execute("pragma table_xinfo(v)")]
                self.assertTrue(cp._raw_view_problem(db, "main", "v", [columns[-1]], columns))

    def test_generated_table_keys(self):
        lang = dl.Language(packs=["bi"])
        for mode in ("virtual", "stored"):
            for dtype, suffix in [("", ""), ("ANY", " strict")]:
                if suffix and sqlite3.sqlite_version_info < (3, 37, 0):
                    continue
                with self.subTest(mode=mode, suffix=suffix):
                    db = sqlite3.connect(":memory:")
                    db.execute(f"create table src(seq {dtype}, period {dtype}, original {dtype}, "
                               f"person {dtype} as (cast(cast(original as integer) as text)) {mode}){suffix}")
                    db.execute("insert into src values (1,'before','007'),(2,'now','7')")
                    args = db, "src", lang, "checked people in both", "business/reporting"
                    with self.assertRaisesRegex(cp.SQLTableError, "generated.*person"):
                        cp.run_sql_table(*args, order_col="seq")
                    self.assertEqual(cp.run_sql_table(*args, order_col="seq", require_raw=False), [(1, None)])
                    db.execute("alter table src rename column person to unused")
                    db.execute("alter table src rename column original to person")
                    self.assertEqual(cp.run_sql_table(*args, order_col="seq"), [(0, None)])
                    db.close()
