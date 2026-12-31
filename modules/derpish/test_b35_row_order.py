#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""B35 row-order regressions: explicit cross-engine ordering across SQLite encodings,
collations, covering indexes, primary keys, and Python map/list exits.

Starts from the 12 SQLite UTF-16 receipt-replay runs that differed from Python's
Unicode code-point order (`byte` U+00FF/U+0100 and `plane` U+E000/U+10000), then
covers every ordering operator and result exit across interpreter, loaded Python,
standalone Python, and SQLite (UTF-8, UTF-16le, UTF-16be).
"""
import csv
import datetime as dt
from collections.abc import Mapping
import decimal
import fractions
import hashlib
import itertools
from pathlib import Path
import sqlite3
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import compile as cp  # noqa: E402
import derpish as dl  # noqa: E402


def _standalone(T, program, scope):
    ns = {}
    exec(cp.to_python(T, program, scope), ns)
    return ns["answer"]


def _norm(v):
    if type(v).__name__ == "Held" and hasattr(v, "note") and hasattr(v, "kind"):
        return ("Held", v.kind, v.note)
    if isinstance(v, list):
        return [_norm(x) for x in v]
    if isinstance(v, Mapping):
        # Preserve exact key order by comparing items as an ordered list.
        return [(_norm(k), _norm(val)) for k, val in v.items()]
    return v


def _make_lang():
    T = dl.Language()
    sc = "tables"

    def add(name, takes, gives, steps):
        T.programs[(name, sc)] = dict(
            program=name, scope=sc, takes=takes, gives=gives,
            says="%s {1}" % name, about="B35 row-order test", source="B35",
        )
        T.steps[(name, sc)] = [
            dict(program=name, scope=sc, step=str(i), name=n, word=w, args=a)
            for i, (n, w, a) in enumerate(steps, 1)
        ]

    # Basic field extractors
    add("key of", "row", "k", [("k", "field", 'row|"k"')])
    add("val of", "row", "v", [("v", "field", 'row|"v"')])
    add("a of", "row", "a", [("a", "field", 'row|"a"')])
    add("b of", "row", "b", [("b", "field", 'row|"b"')])
    add("whole key", "row", "k", [("k", "whole number field", 'row|"k"')])
    add("pile count", "rows", "n", [("n", "count", "rows")])
    add("pile sum", "rows", "tot", [
        ("vs", "each", "rows|val of"),
        ("tot", "add up", "vs"),
    ])

    # Table-level ordering programs
    add("distinct keys", "rows", "out", [
        ("ks", "each", "rows|key of"),
        ("out", "without repeats", "ks"),
    ])
    add("first distinct key", "rows", "out", [
        ("ks", "each", "rows|key of"),
        ("u", "without repeats", "ks"),
        ("out", "first of", "u"),
    ])
    add("last distinct key", "rows", "out", [
        ("ks", "each", "rows|key of"),
        ("u", "without repeats", "ks"),
        ("out", "last of", "u"),
    ])
    add("vals ordered by key", "rows", "out", [
        ("ordered", "in order of", "rows|key of"),
        ("out", "each", "ordered|val of"),
    ])
    add("first val ordered", "rows", "out", [
        ("ordered", "in order of", "rows|key of"),
        ("vs", "each", "ordered|val of"),
        ("out", "first of", "vs"),
    ])
    add("last val ordered", "rows", "out", [
        ("ordered", "in order of", "rows|key of"),
        ("vs", "each", "ordered|val of"),
        ("out", "last of", "vs"),
    ])
    add("keys ordered self", "rows", "out", [
        ("ks", "each", "rows|key of"),
        ("out", "in order of", "ks|always"),
    ])
    add("sorted keys directly", "rows", "out", [
        ("ks", "each", "rows|key of"),
        ("id", "in order of", "ks|self_id"),
    ])
    add("self_id", "x", "x", [])
    add("smallest key", "rows", "out", [
        ("ks", "each", "rows|key of"),
        ("out", "smallest of", "ks"),
    ])
    add("largest key", "rows", "out", [
        ("ks", "each", "rows|key of"),
        ("out", "largest of", "ks"),
    ])
    add("group sum by key", "rows", "out", [
        ("g", "group", "rows|key of"),
        ("out", "each pile", "g|pile sum"),
    ])
    add("group keys of", "rows", "out", [
        ("g", "group", "rows|key of"),
        ("out", "keys of", "g"),
    ])
    add("group count whole", "rows", "out", [
        ("g", "group", "rows|whole key"),
        ("out", "each pile", "g|pile count"),
    ])

    # Scalar ordering comparison programs
    for pname, word in (
        ("cmp is before", "is before"),
        ("cmp less than", "less than"),
        ("cmp more than", "more than"),
        ("cmp at least", "at least"),
        ("pick smaller", "smaller of"),
        ("pick larger", "larger of"),
        ("pick earlier", "earlier of"),
        ("pick later", "later of"),
    ):
        add(pname, "row", "out", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("out", word, "a|b"),
        ])

    # Python map-exit programs taking a map directly (not built by `group`)
    add("direct count each", "piles", "out", [("out", "count each", "piles")])
    add("direct each pile", "piles", "out", [("out", "each pile", "piles|pile count")])
    add("direct add up each", "piles", "out", [("out", "add up each", "piles|val of")])
    add("direct divide each", "a|b", "out", [("out", "divide each", "a|b")])
    add("direct total of", "piles", "out", [("out", "total of", "piles")])

    # Correlated predicate with nested scalar ordering ops (linear SQL growth guard)
    add("nested pred", "row", "out", [
        ("a", "field", 'row|"a"'),
        ("b", "field", 'row|"b"'),
        ("s1", "smaller of", "a|b"),
        ("s2", "larger of", "s1|a"),
        ("s3", "smaller of", "s2|b"),
        ("s4", "larger of", "s3|s1"),
        ("out", "less than", "s3|s4"),
    ])
    add("count nested pred", "rows", "out", [
        ("out", "count where", "rows|nested pred"),
    ])
    add("any nested pred", "rows", "out", [
        ("out", "any where", "rows|nested pred"),
    ])
    add("every nested pred", "rows", "out", [
        ("out", "every where", "rows|nested pred"),
    ])
    add("group count nested", "rows", "out", [
        ("g", "group", "rows|key of"),
        ("out", "each pile", "g|count nested pred"),
    ])
    add("keep then count nested", "rows", "out", [
        ("kept", "keep", "rows|nested pred"),
        ("out", "count where", "kept|nested pred"),
    ])
    return T, sc


class TestB35RowOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T, cls.sc = _make_lang()
        cls.receipt_lang = dl.Language(packs=["receipt-replay"])

    def test_receipt_replay_162_utf16_order_exact_parity(self):
        """Reproduce all 162 receipt-replay runs (including the 12 UTF-16le/be failures) with 100% ordered parity."""
        args = (self.receipt_lang, "receipt report", "tables/replay")
        engines = {
            "interpreter": lambda rows: dl.run(*args, {"rows": rows}),
            "loaded": cp.load_python(*args),
            "standalone": _standalone(*args),
        }
        pairs = [
            ("case", "A", "a"),
            ("space", "A", "A "),
            ("nul", "A\x00x", "A\x00y"),
            ("nul_utf16", "A\x00\u00ff", "A\x00\u0100"),
            ("nul_plane", "A\x00\ue000", "A\x00\U00010000"),
            ("delimiter", "x,y", "x|y"),
            ("accent", "e\u0301", "\u00e9"),
            ("tab", "A", "A\t"),
            ("byte", "\u00ff", "\u0100"),
            ("plane", "\ue000", "\U00010000"),
            ("bom", "A", "\ufeffA"),
        ]
        checked = 0
        for (tag, a, b), rev in itertools.product(pairs, [False, True]):
            rows = [{"id": a, "rev": 1, "units": 10}, {"id": b, "rev": 1, "units": 20}]
            expected = sorted([(a, 10), (b, 20)])
            if rev:
                rows.reverse()
            for name, fn in engines.items():
                got = list(fn(rows).items())
                self.assertEqual(got, expected, (tag, rev, name, got, expected))
                checked += 1
            for enc, coll in itertools.product(["UTF-8", "UTF-16le", "UTF-16be"], ["NOCASE", "RTRIM"]):
                con = sqlite3.connect(":memory:")
                try:
                    con.execute("PRAGMA encoding='%s'" % enc)
                    con.execute("CREATE TABLE scans(id ANY COLLATE %s, rev ANY, units ANY) STRICT" % coll)
                    self.assertEqual(con.execute("PRAGMA encoding").fetchone()[0].lower(), enc.lower())
                    con.executemany("INSERT INTO scans VALUES (:id, :rev, :units)", rows)
                    res = cp.run_sql_table(con, "scans", *args)
                    self.assertTrue(all(kr is None and vr is None for _k, kr, _v, vr in res), res)
                    got = [(k, v) for k, _kr, v, _vr in res]
                    self.assertEqual(got, expected, (tag, rev, enc, coll, got, expected))
                    checked += 1
                finally:
                    con.close()
        self.assertEqual(checked, len(pairs) * 2 * (3 + 6))

    def test_table_and_group_ordering_words_across_all_encodings_and_collations(self):
        """group, keys of, without repeats, in order of, first/last of, smallest/largest of match Python on UTF-16."""
        keys = [
            "", "\x00", "\x00\x00", "A", "A\x00x", "A\x00y", "A\x00\u00ff", "A\x00\u0100",
            "A\x00\ue000", "A\x00\U00010000", "A ", "a", "e\u0301", "\u00e9",
            "\u00ff", "\u0100", "\ud7ff", "\ue000", "\ufeffA", "\uff21", "\ufffd",
            "\U00010000", "\U00010000\x00", "\U00010000a", "\U00010000\U00010000",
            "\U0001f600", "\U0010ffff",
        ]
        # Store in reverse Unicode order + duplicates to defeat any accidental insertion-order match.
        base_rows = [{"k": k, "v": i + 1} for i, k in enumerate(reversed(keys))]
        # Duplicate a few keys so `without repeats` and `group` actually deduplicate and aggregate.
        base_rows += [{"k": "\u00ff", "v": 100}, {"k": "\U00010000", "v": 200}, {"k": "A\x00\u0100", "v": 300}]

        list_progs = ["distinct keys", "vals ordered by key", "group keys of"]
        scalar_progs = ["first distinct key", "last distinct key", "first val ordered", "last val ordered",
                        "smallest key", "largest key"]
        group_progs = ["group sum by key"]

        expected = {}
        for prog in list_progs + scalar_progs + group_progs:
            py_i = dl.run(self.T, prog, self.sc, {"rows": base_rows})
            py_l = cp.load_python(self.T, prog, self.sc)(base_rows)
            py_s = _standalone(self.T, prog, self.sc)(base_rows)
            self.assertEqual(_norm(py_i), _norm(py_l), prog)
            self.assertEqual(_norm(py_i), _norm(py_s), prog)
            expected[prog] = py_i

        for enc, coll in itertools.product(["UTF-8", "UTF-16le", "UTF-16be"], ["BINARY", "NOCASE", "RTRIM"]):
            con = sqlite3.connect(":memory:")
            try:
                con.execute("PRAGMA encoding='%s'" % enc)
                con.execute("CREATE TABLE t(k ANY COLLATE %s, v ANY) STRICT" % coll)
                con.executemany("INSERT INTO t VALUES (:k, :v)", base_rows)

                for prog in list_progs:
                    got = cp.run_sql_table(con, "t", self.T, prog, self.sc)
                    self.assertTrue(all(r[1] is None for r in got), (prog, enc, coll, got))
                    self.assertEqual([r[0] for r in got], expected[prog], (prog, enc, coll))

                for prog in scalar_progs:
                    got = cp.run_sql_table(con, "t", self.T, prog, self.sc)
                    self.assertEqual(got, [(expected[prog], None)], (prog, enc, coll))

                for prog in group_progs:
                    got = cp.run_sql_table(con, "t", self.T, prog, self.sc)
                    self.assertTrue(all(kr is None and vr is None for _k, kr, _v, vr in got), (prog, enc, coll, got))
                    self.assertEqual([(k, v) for k, _kr, v, _vr in got], list(expected[prog].items()), (prog, enc, coll))
            finally:
                con.close()

    def test_held_keys_and_mixed_types_preserve_explicit_order_on_utf16(self):
        """Held keys stay last in first-seen input order; mixed SQLite types stay NULL < num < text < blob."""
        h_rows = [{"k": "zzz"}, {"k": 2}, {"k": "aaa"}, {"k": None}, {"k": 1}, {"k": "zzz"}, {"k": 2}]
        exp_h = dl.run(self.T, "group count whole", self.sc, {"rows": h_rows})
        exp_items = [
            (("held", k.note) if isinstance(k, dl.Held) else ("val", k), v)
            for k, v in exp_h.items()
        ]
        for enc in ("UTF-8", "UTF-16le", "UTF-16be"):
            con = sqlite3.connect(":memory:")
            try:
                con.execute("PRAGMA encoding='%s'" % enc)
                con.execute("CREATE TABLE h(k ANY COLLATE NOCASE) STRICT")
                con.executemany("INSERT INTO h VALUES (:k)", h_rows)
                got = cp.run_sql_table(con, "h", self.T, "group count whole", self.sc)
                got_items = [
                    (("held", kr) if kr is not None else ("val", k), v)
                    for k, kr, v, _vr in got
                ]
                self.assertEqual(got_items, exp_items, (enc, got_items, exp_items))

                # Mixed SQLite storage classes in `without repeats` and `group`
                mixed = [
                    b"\xff", b"\x00", "\U00010000", "\ue000", "\u0100", "\u00ff",
                    "A\x00\u0100", "A\x00\u00ff", "", 10, 1.5, 0, -5, None,
                ]
                want_mixed = [
                    None, -5, 0, 1.5, 10, "", "A\x00\u00ff", "A\x00\u0100",
                    "\u00ff", "\u0100", "\ue000", "\U00010000", b"\x00", b"\xff",
                ]
                con.execute("CREATE TABLE m(k ANY COLLATE NOCASE, v ANY) STRICT")
                con.executemany("INSERT INTO m VALUES (?, 1)", [(x,) for x in mixed])
                got_u = [r[0] for r in cp.run_sql_table(con, "m", self.T, "distinct keys", self.sc)]
                self.assertEqual(got_u, want_mixed, (enc, got_u))
                got_g = [r[0] for r in cp.run_sql_table(con, "m", self.T, "group sum by key", self.sc)]
                self.assertEqual(got_g, want_mixed, (enc, got_g))

                # smallest_of / largest_of tie-breaking: first occurrence wins (1 vs 1.0)
                con.execute("CREATE TABLE ties(k ANY) STRICT")
                con.executemany("INSERT INTO ties VALUES (?)", [(1.0,), (1,)])
                got_s = cp.run_sql_table(con, "ties", self.T, "smallest key", self.sc)
                got_l = cp.run_sql_table(con, "ties", self.T, "largest key", self.sc)
                self.assertIs(type(got_s[0][0]), float, (enc, got_s))
                self.assertIs(type(got_l[0][0]), float, (enc, got_l))
            finally:
                con.close()

    def test_scalar_ordering_comparisons_on_utf16(self):
        """is before, less than, more than, at least, smaller/larger/earlier/later of match Python on UTF-16."""
        pairs = [
            ("\u00ff", "\u0100"),
            ("\u0100", "\u00ff"),
            ("\ue000", "\U00010000"),
            ("\U00010000", "\ue000"),
            ("A\x00\u00ff", "A\x00\u0100"),
            ("A\x00\u0100", "A\x00\u00ff"),
            ("A", "a"),
            ("A", "A "),
            ("\u00ff", "\u00ff"),
            (1, 2),
            (2, 1),
            (1, 1.0),
            (1.0, 1),
            (None, "\u00ff"),
            ("\u00ff", None),
        ]
        rows = [{"a": a, "b": b} for a, b in pairs]
        progs = [
            "cmp is before", "cmp less than", "cmp more than", "cmp at least",
            "pick smaller", "pick larger", "pick earlier", "pick later",
        ]
        expected = {}
        for prog in progs:
            fn = cp.load_python(self.T, prog, self.sc)
            out = []
            for r in rows:
                vi = dl.run(self.T, prog, self.sc, {"row": r})
                vl = fn(r)
                self.assertEqual(_norm(vi), _norm(vl), (prog, r))
                if isinstance(vi, dl.Held):
                    out.append(None)
                elif isinstance(vi, bool):
                    out.append(int(vi))
                else:
                    out.append(vi)
            expected[prog] = out

        for enc, coll in itertools.product(["UTF-8", "UTF-16le", "UTF-16be"], ["BINARY", "NOCASE", "RTRIM"]):
            con = sqlite3.connect(":memory:")
            try:
                con.execute("PRAGMA encoding='%s'" % enc)
                con.execute("CREATE TABLE p(a ANY COLLATE %s, b ANY COLLATE %s) STRICT" % (coll, coll))
                con.executemany("INSERT INTO p VALUES (:a, :b)", rows)
                for prog in progs:
                    got = [r[0] for r in cp.run_sql_table(con, "p", self.T, prog, self.sc)]
                    self.assertEqual(got, expected[prog], (prog, enc, coll, got, expected[prog]))
                    if prog.startswith("pick "):
                        # Verify tie-preserving types on (1, 1.0) and (1.0, 1)
                        self.assertIs(type(got[11]), int, (prog, enc, coll, got[11]))
                        self.assertIs(type(got[12]), float, (prog, enc, coll, got[12]))
            finally:
                con.close()

    def test_covering_index_never_scrambles_checked_sql_or_load_sql_row_order(self):
        """checked_sql, run_sql_table, and load_sql emit explicit ORDER BY so covering indexes cannot reorder rows."""
        core = dl.Language()
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)

        # Plain rowid table with a narrow covering index on `person` (extra columns make SQLite pick the covering index).
        con.execute("CREATE TABLE visits(person, pad1, pad2, pad3)")
        con.execute("CREATE INDEX ix_person ON visits(person)")
        people = ["Zed", "Amy", "Mid", "Bob", "Ada"]
        con.executemany("INSERT INTO visits VALUES (?, 'x', 'y', 'z')", [(p,) for p in people])

        # Confirm SQLite's planner actually uses the covering index when ORDER BY is absent!
        plan = " ".join(str(r) for r in con.execute("EXPLAIN QUERY PLAN SELECT person FROM visits").fetchall())
        self.assertIn("COVERING INDEX", plan.upper(), plan)
        unord = [r[0] for r in con.execute("SELECT person FROM visits").fetchall()]
        self.assertEqual(unord, sorted(people), "expected covering index scan to reorder unordered SELECT")

        # Direct row program (`person of`): checked_sql, run_sql_table, and load_sql must all keep insertion order.
        sql_checked = cp.checked_sql(con, "visits", core, "person of", "healthcare/returns")
        self.assertIn("ORDER BY", sql_checked)
        self.assertEqual([r[0] for r in con.execute(sql_checked).fetchall()], people)
        self.assertEqual(
            [r[0] for r in cp.run_sql_table(con, "visits", core, "person of", "healthcare/returns")],
            people,
        )
        sql_loaded = cp.load_sql(con, core, "person of", "healthcare/returns", "visits")
        self.assertIsInstance(sql_loaded, str, sql_loaded)
        self.assertIn("ORDER BY", sql_loaded)
        self.assertEqual([r[0] for r in con.execute(sql_loaded).fetchall()], people)

        # Layered row program (`day of row`): covering index on `day` must not scramble row order!
        con.execute("CREATE TABLE dates(day, pad1, pad2, pad3)")
        con.execute("CREATE INDEX ix_day ON dates(day)")
        raw_days = ["2025-12-31", "2024-02-30", "2020-01-01", "2024-02-29", "not-a-day"]
        con.executemany("INSERT INTO dates VALUES (?, 'x', 'y', 'z')", [(d,) for d in raw_days])
        unord_days = [r[0] for r in con.execute("SELECT day FROM dates").fetchall()]
        self.assertNotEqual(unord_days, raw_days, "expected covering index scan to reorder unordered SELECT")

        want_days = [
            ("2025-12-31", None),
            (None, "'2024-02-30' is not a day written iso"),
            ("2020-01-01", None),
            ("2024-02-29", None),
            (None, "'not-a-day' is not a day written iso"),
        ]
        self.assertEqual(cp.run_sql_table(con, "dates", core, "day of row", "tables"), want_days)
        sql_day_loaded = cp.load_sql(con, core, "day of row", "tables", "dates")
        self.assertIsInstance(sql_day_loaded, str, sql_day_loaded)
        self.assertEqual(con.execute(sql_day_loaded).fetchall(), want_days)

    def test_load_sql_primary_key_uses_unicode_order_on_utf16_and_nocase(self):
        """load_sql orders declared primary keys in exact Unicode code-point order across encodings and collations."""
        core = dl.Language()
        pk_rows = [
            ("\U00010000", "plane"),
            ("\ue000", "pua"),
            ("\u0100", "latin_ext"),
            ("\u00ff", "latin1"),
            ("a", "lower"),
            ("A ", "space"),
            ("A", "upper"),
        ]
        want = [v for _k, v in sorted(pk_rows, key=lambda kv: kv[0])]
        for enc, coll in itertools.product(["UTF-8", "UTF-16le", "UTF-16be"], ["BINARY", "NOCASE", "RTRIM"]):
            con = sqlite3.connect(":memory:")
            try:
                con.execute("PRAGMA encoding='%s'" % enc)
                # Use WITHOUT ROWID only under BINARY (NOCASE/RTRIM PK would merge keys on insert);
                # under NOCASE/RTRIM test distinct-under-collation UTF-16 pairs.
                if coll == "BINARY":
                    rows_in = pk_rows
                    want_in = want
                else:
                    rows_in = [("\U00010000", "plane"), ("\ue000", "pua"), ("\u0100", "latin_ext"), ("\u00ff", "latin1")]
                    want_in = [v for _k, v in sorted(rows_in, key=lambda kv: kv[0])]
                con.execute(
                    "CREATE TABLE visits(k TEXT COLLATE %s PRIMARY KEY, person TEXT) WITHOUT ROWID" % coll
                )
                con.executemany("INSERT INTO visits VALUES (?, ?)", rows_in)
                sql = cp.load_sql(con, core, "person of", "healthcare/returns", "visits")
                self.assertIsInstance(sql, str, (enc, coll, sql))
                got = [r[0] for r in con.execute(sql).fetchall()]
                self.assertEqual(got, want_in, (enc, coll, got, want_in))
            finally:
                con.close()

    def test_load_sql_shadowed_rowid_uses_unshadowed_alias_or_holds(self):
        """load_sql uses _rowid_/oid when rowid is shadowed, and holds when no stable row order exists."""
        for cols_ddl, insert_rows, want in [
            ("rowid, k", [(9, "z"), (1, "a")], ["z", "a"]),
            ("RoWiD, _rowid_, k", [(9, 8, "z"), (1, 2, "a")], ["z", "a"]),
        ]:
            con = sqlite3.connect(":memory:")
            try:
                con.execute("CREATE TABLE p(%s)" % cols_ddl)
                con.executemany(
                    "INSERT INTO p VALUES (%s)" % ",".join(["?"] * len(insert_rows[0])),
                    insert_rows,
                )
                con.execute("CREATE INDEX ix_k ON p(k)")
                sql = cp.load_sql(con, self.T, "key of", self.sc, "p")
                self.assertIsInstance(sql, str, (cols_ddl, sql))
                for rev in (0, 1):
                    con.execute("PRAGMA reverse_unordered_selects=%d" % rev)
                    got = [r[0] for r in con.execute(sql).fetchall()]
                    self.assertEqual(got, want, (cols_ddl, rev, got, want))
            finally:
                con.close()

        # Recipe reading the declared `rowid` column itself still preserves insertion order via `_rowid_`.
        T2 = dl.Language()
        T2.programs[("read rowid", "tables")] = dict(
            program="read rowid", scope="tables", takes="row", gives="r",
            says="read rowid {1}", about="test", source="B35",
        )
        T2.steps[("read rowid", "tables")] = [
            dict(program="read rowid", scope="tables", step="1", name="r", word="field", args='row|"rowid"'),
        ]
        con = sqlite3.connect(":memory:")
        try:
            con.execute("CREATE TABLE p(rowid, k)")
            con.executemany("INSERT INTO p VALUES (?, ?)", [(9, "z"), (1, "a")])
            sql = cp.load_sql(con, T2, "read rowid", "tables", "p")
            self.assertIsInstance(sql, str, sql)
            for rev in (0, 1):
                con.execute("PRAGMA reverse_unordered_selects=%d" % rev)
                self.assertEqual([r[0] for r in con.execute(sql).fetchall()], [9, 1])

            # Shadowing all three implicit rowid aliases without a PK holds cleanly as 'cannot judge'.
            con.execute("CREATE TABLE all_shadow(rowid, _rowid_, oid, k)")
            held_all = cp.load_sql(con, self.T, "key of", self.sc, "all_shadow")
            self.assertIsInstance(held_all, dl.Held)
            self.assertEqual(held_all.kind, "cannot judge")

            # A view without a primary key or implicit rowid holds cleanly as 'cannot judge'.
            con.execute("CREATE VIEW pv AS SELECT k FROM p")
            held_view = cp.load_sql(con, self.T, "key of", self.sc, "pv")
            self.assertIsInstance(held_view, dl.Held)
            self.assertEqual(held_view.kind, "cannot judge")

            # A misspelled column still reports the field spelling mismatch first.
            con.execute("CREATE TABLE wrong_col(rowid, _rowid_, oid, K)")
            held_col = cp.load_sql(con, self.T, "key of", self.sc, "wrong_col")
            self.assertIsInstance(held_col, dl.Held)
            self.assertIn("K", held_col.note)
        finally:
            con.close()

    def test_python_map_exits_mixed_type_keys_both_insertion_orders(self):
        """All five direct-map operations handle mixed key types (1 vs '1', None, numbers, text, bytes, dates,
        tuples, and Held) consistently across interpreter, loaded Python, and standalone Python in both orders."""
        # Exact reproducer pairs from review: {1, "1"} and {"a", 1} in both insertion orders.
        for k_num, k_txt in [(1, "1"), (1, "a")]:
            for order in [(k_num, k_txt), (k_txt, k_num)]:
                piles = {k: [{"v": 2 if k == k_num else 4}] for k in order}
                totals = {k: (2 if k == k_num else 4) for k in order}
                sizes = {k: (1 if k == k_num else 2) for k in order}
                want_keys = [(int, k_num), (str, k_txt)]

                for prog, args, want_vals in [
                    ("direct count each", {"piles": piles}, [1, 1]),
                    ("direct each pile", {"piles": piles}, [1, 1]),
                    ("direct add up each", {"piles": piles}, [2, 4]),
                    ("direct divide each", {"a": totals, "b": sizes}, [2.0, 2.0]),
                ]:
                    res_i = dl.run(self.T, prog, self.sc, args)
                    res_l = cp.load_python(self.T, prog, self.sc)(*args.values())
                    res_s = _standalone(self.T, prog, self.sc)(*args.values())
                    for tag, res in (("interp", res_i), ("loaded", res_l), ("standalone", res_s)):
                        got_keys = [(type(k), k) for k in res.keys()]
                        self.assertEqual(got_keys, want_keys, (prog, order, tag, got_keys))
                        self.assertEqual(list(res.values()), want_vals, (prog, order, tag, res))

                tot_i = dl.run(self.T, "direct total of", self.sc, {"piles": totals})
                tot_l = cp.load_python(self.T, "direct total of", self.sc)(totals)
                tot_s = _standalone(self.T, "direct total of", self.sc)(totals)
                self.assertEqual((tot_i, tot_l, tot_s), (6, 6, 6), (order,))

        # Rich mixed-type direct map: None < numbers (int/float/Decimal/Fraction/inf/NaN) < text (Unicode)
        # < bytes < date < datetime (naive then aware) < tuple < Held (first-seen input order).
        d_day = dt.date(2025, 1, 2)
        d_naive = dt.datetime(2025, 1, 2, 3, 4)
        d_aware = dt.datetime(2025, 1, 2, 3, 4, tzinfo=dt.timezone.utc)

        def make_rich(held_cls, rev=False):
            entries = [
                (held_cls("z"), 100),
                (("b", 1), 15),
                ((1, "a"), 14),
                (d_aware, 13),
                (d_naive, 12),
                (d_day, 11),
                (b"b", 10),
                (b"a", 9),
                ("\U00010000", 8),
                ("\ue000", 7),
                ("\u0100", 6),
                ("\u00ff", 5),
                ("1", 4),
                (float("inf"), 3),
                (decimal.Decimal("1.5"), 2),
                (1, 1),
                (fractions.Fraction(1, 2), 0),
                (-2, -1),
                (float("-inf"), -2),
                (None, -3),
                (held_cls("a"), 200),
            ]
            if rev:
                non_held = [e for e in entries if not isinstance(e[0], held_cls)]
                held = [e for e in entries if isinstance(e[0], held_cls)]
                entries = list(reversed(non_held)) + held
            return {k: [{"v": v}] for k, v in entries}

        want_rich_order = [
            None,
            float("-inf"),
            -2,
            fractions.Fraction(1, 2),
            1,
            decimal.Decimal("1.5"),
            float("inf"),
            "1",
            "\u00ff",
            "\u0100",
            "\ue000",
            "\U00010000",
            b"a",
            b"b",
            d_day,
            d_naive,
            d_aware,
            (1, "a"),
            ("b", 1),
            dl.Held("z"),
            dl.Held("a"),
        ]
        for rev in (False, True):
            piles = make_rich(dl.Held, rev=rev)
            res_i = dl.run(self.T, "direct add up each", self.sc, {"piles": piles})
            res_l = cp.load_python(self.T, "direct add up each", self.sc)(piles)
            ns = {}
            exec(cp.to_python(self.T, "direct add up each", self.sc), ns)
            res_s = ns["answer"](make_rich(ns["Held"], rev=rev))
            self.assertEqual([_norm(k) for k in res_i.keys()], [_norm(k) for k in want_rich_order], rev)
            self.assertEqual(_norm(res_i), _norm(res_l), rev)
            self.assertEqual(_norm(res_i), _norm(res_s), rev)

        # Mixed-key direct total_of counts held values consistently and sums floats in deterministic key order.
        h1 = {1: dl.Held("num hold"), "1": dl.Held("txt hold")}
        h2 = {"1": dl.Held("txt hold"), 1: dl.Held("num hold")}
        for d in (h1, h2):
            self.assertEqual(_norm(dl.run(self.T, "direct total of", self.sc, {"piles": d})), [("value", 0), ("held", 2)])
            self.assertEqual(_norm(cp.load_python(self.T, "direct total of", self.sc)(d)), [("value", 0), ("held", 2)])
            ns = {}
            exec(cp.to_python(self.T, "direct total of", self.sc), ns)
            d_s = {k: ns["Held"](v.note, v.kind) for k, v in d.items()}
            self.assertEqual(_norm(ns["answer"](d_s)), [("value", 0), ("held", 2)])

        mf1 = {"2": -1e16, 1: 1e16, "1": 1.0}
        mf2 = {"1": 1.0, "2": -1e16, 1: 1e16}
        got_mf = []
        for d in (mf1, mf2):
            t_i = dl.run(self.T, "direct total of", self.sc, {"piles": d})
            t_l = cp.load_python(self.T, "direct total of", self.sc)(d)
            t_s = _standalone(self.T, "direct total of", self.sc)(d)
            self.assertEqual(t_i, t_l)
            self.assertEqual(t_i, t_s)
            got_mf.append(t_i)
        self.assertEqual(got_mf[0], got_mf[1])

    def test_python_map_exits_sort_explicitly_independent_of_input_dict_order(self):
        """count each, each pile, add up each, divide each, and total of never rely on input dict order."""
        def make_piles(held_cls):
            return {
                held_cls("z reason"): [{"v": 9}],
                "\U00010000": [{"v": 1}, {"v": 2}],
                "\ue000": [{"v": 3}],
                "\u0100": [{"v": 4}],
                "\u00ff": [{"v": 5}],
                "b": [{"v": 6}],
                "a": [{"v": 7}],
                held_cls("a reason"): [{"v": 8}],
            }

        piles = make_piles(dl.Held)
        want_key_order = ["a", "b", "\u00ff", "\u0100", "\ue000", "\U00010000", dl.Held("z reason"), dl.Held("a reason")]

        for prog in ("direct count each", "direct each pile", "direct add up each"):
            res_i = dl.run(self.T, prog, self.sc, {"piles": piles})
            res_l = cp.load_python(self.T, prog, self.sc)(piles)
            ns = {}
            exec(cp.to_python(self.T, prog, self.sc), ns)
            res_s = ns["answer"](make_piles(ns["Held"]))
            self.assertEqual(list(res_i.keys()), want_key_order, (prog, "interp"))
            self.assertEqual(list(res_l.keys()), want_key_order, (prog, "loaded"))
            self.assertEqual(_norm(res_i), _norm(res_l), prog)
            self.assertEqual(_norm(res_i), _norm(res_s), prog)

        totals = {"\U00010000": 10, "\ue000": 20, "\u0100": 30, "\u00ff": 40}
        sizes = {"\u00ff": 2, "\u0100": 3, "\ue000": 4, "\U00010000": 5}
        want_div_keys = ["\u00ff", "\u0100", "\ue000", "\U00010000"]
        div_i = dl.run(self.T, "direct divide each", self.sc, {"a": totals, "b": sizes})
        div_l = cp.load_python(self.T, "direct divide each", self.sc)(totals, sizes)
        div_s = _standalone(self.T, "direct divide each", self.sc)(totals, sizes)
        self.assertEqual(list(div_i.keys()), want_div_keys)
        self.assertEqual(list(div_l.keys()), want_div_keys)
        self.assertEqual(list(div_s.keys()), want_div_keys)
        self.assertEqual(_norm(div_i), _norm(div_l))
        self.assertEqual(_norm(div_i), _norm(div_s))

        # total_of on floats sums in sorted key order regardless of input dict insertion order
        f1 = {"c": -1e16, "a": 1e16, "b": 1.0}
        f2 = {"b": 1.0, "c": -1e16, "a": 1e16}
        for d in (f1, f2):
            t_i = dl.run(self.T, "direct total of", self.sc, {"piles": d})
            t_l = cp.load_python(self.T, "direct total of", self.sc)(d)
            t_s = _standalone(self.T, "direct total of", self.sc)(d)
            self.assertEqual(t_i, t_l)
            self.assertEqual(t_i, t_s)
        self.assertEqual(
            dl.run(self.T, "direct total of", self.sc, {"piles": f1}),
            dl.run(self.T, "direct total of", self.sc, {"piles": f2}),
        )

    def test_nested_correlated_order_ops_stay_linear_and_accurate(self):
        """Nested smaller/larger/less-than inside count where stays linear in SQL length and exact on UTF-16."""
        sql5 = cp.to_sql(self.T, "count nested pred", self.sc, "p")
        # The mixed-type guard and C55 limits bring the five-step query to 17384 characters; the Q10 row-test hold
        # (12-31) adds one EXISTS per keep/count where, 18235 characters. Linear growth is checked below.
        self.assertLess(len(sql5), 19000, "unexpected SQL blowup: %d bytes" % len(sql5))
        # Build a 10-step version to verify strictly linear growth (not exponential blowup)
        T2, sc = _make_lang()
        steps10 = [("a", "field", 'row|"a"'), ("b", "field", 'row|"b"')]
        prev = "a"
        for i in range(1, 10):
            w = "smaller of" if i % 2 else "larger of"
            rhs = "b" if i % 2 else "a"
            steps10.append(("s%d" % i, w, "%s|%s" % (prev, rhs)))
            prev = "s%d" % i
        steps10.append(("out", "less than", "s8|s9"))
        T2.programs[("nested pred 10", sc)] = dict(
            program="nested pred 10", scope=sc, takes="row", gives="out",
            says="nested pred 10 {1}", about="linear guard", source="B35",
        )
        T2.steps[("nested pred 10", sc)] = [
            dict(program="nested pred 10", scope=sc, step=str(i), name=n, word=w, args=a)
            for i, (n, w, a) in enumerate(steps10, 1)
        ]
        T2.programs[("count nested 10", sc)] = dict(
            program="count nested 10", scope=sc, takes="rows", gives="out",
            says="count nested 10 {1}", about="linear guard", source="B35",
        )
        T2.steps[("count nested 10", sc)] = [
            dict(program="count nested 10", scope=sc, step="1", name="out", word="count where", args="rows|nested pred 10"),
        ]
        sql10 = cp.to_sql(T2, "count nested 10", sc, "p")
        self.assertLess(len(sql10), 2 * len(sql5) + 4000, (len(sql5), len(sql10)))

        rows = [{"a": "\u00ff", "b": "\u0100"}, {"a": "\ue000", "b": "\U00010000"}, {"a": "\U00010000", "b": "\ue000"}]
        want = dl.run(self.T, "count nested pred", self.sc, {"rows": rows})
        self.assertEqual(want, cp.load_python(self.T, "count nested pred", self.sc)(rows))
        g_rows = [
            {"k": "\U00010000", "a": "\u00ff", "b": "\u0100"},
            {"k": "\ue000", "a": "\U00010000", "b": "\ue000"},
            {"k": "\u0100", "a": "\ue000", "b": "\U00010000"},
            {"k": "\u00ff", "a": "\u00ff", "b": "\u0100"},
        ]
        want_g = list(dl.run(self.T, "group count nested", self.sc, {"rows": g_rows}).items())
        for enc in ("UTF-8", "UTF-16le", "UTF-16be"):
            con = sqlite3.connect(":memory:")
            try:
                con.execute("PRAGMA encoding='%s'" % enc)
                # Use table name `_u` to verify zero CTE-name collision with internal `_derpish_uk`/`_derpish_pk`.
                con.execute("CREATE TABLE _u(a ANY COLLATE NOCASE, b ANY COLLATE NOCASE) STRICT")
                con.executemany("INSERT INTO _u VALUES (:a, :b)", rows)
                got = cp.run_sql_table(con, "_u", self.T, "count nested pred", self.sc)
                # the answer can hold now (gap Q10, 12-31), so SQL gives a reason column beside the value
                self.assertEqual(got, [(want, None)], (enc, got, want))
                got_any = cp.run_sql_table(con, "_u", self.T, "any nested pred", self.sc)
                self.assertEqual(bool(got_any[0][0]), dl.run(self.T, "any nested pred", self.sc, {"rows": rows}))
                got_ev = cp.run_sql_table(con, "_u", self.T, "every nested pred", self.sc)
                self.assertEqual(bool(got_ev[0][0]), dl.run(self.T, "every nested pred", self.sc, {"rows": rows}))
                got_kc = cp.run_sql_table(con, "_u", self.T, "keep then count nested", self.sc)
                self.assertEqual(got_kc, [(dl.run(self.T, "keep then count nested", self.sc, {"rows": rows}), None)])

                con.execute("CREATE TABLE _p(k ANY COLLATE NOCASE, a ANY COLLATE NOCASE, b ANY COLLATE NOCASE) STRICT")
                con.executemany("INSERT INTO _p VALUES (:k, :a, :b)", g_rows)
                got_g = [(k, v) for k, _kr, v, _vr in cp.run_sql_table(con, "_p", self.T, "group count nested", self.sc)]
                self.assertEqual(got_g, want_g, (enc, got_g, want_g))
            finally:
                con.close()

    def test_load_sql_nullable_pk_tie_stable_across_covering_index(self):
        """PR 1092 review fold: nullable PKs break NULL ties via unshadowed rowid alias (or hold if all 3 shadowed)."""
        T = dl.Language(packs=["healthcare"])
        con = sqlite3.connect(":memory:")
        try:
            # 1. Nullable TEXT PRIMARY KEY with NULL ties: covering index must NOT flip row order.
            con.execute("CREATE TABLE visits(k TEXT PRIMARY KEY, person TEXT, pad INT)")
            con.executemany(
                "INSERT INTO visits VALUES (?, ?, ?)",
                [(None, "Z", 0), (None, "A", 1), ("b", "B", 2), ("a", "C", 3)],
            )
            sql_before = cp.load_sql(con, T, "person of", "healthcare/returns", "visits")
            self.assertIsInstance(sql_before, str)
            rows_before = [r[0] for r in con.execute(sql_before).fetchall()]
            self.assertEqual(rows_before, ["Z", "A", "C", "B"])

            con.execute("CREATE INDEX cov ON visits(k, person)")
            sql_after = cp.load_sql(con, T, "person of", "healthcare/returns", "visits")
            self.assertIsInstance(sql_after, str)
            rows_after = [r[0] for r in con.execute(sql_after).fetchall()]
            self.assertEqual(rows_after, rows_before)

            # 2. Nullable PK with `rowid` shadowed falls back to `_rowid_` and stays index-invariant.
            con.execute("CREATE TABLE visits_r(k TEXT PRIMARY KEY, rowid TEXT, person TEXT)")
            con.executemany(
                "INSERT INTO visits_r VALUES (?, ?, ?)",
                [(None, "r9", "Z"), (None, "r1", "A")],
            )
            con.execute("CREATE INDEX cov_r ON visits_r(k, person)")
            sql_r = cp.load_sql(con, T, "person of", "healthcare/returns", "visits_r")
            self.assertIsInstance(sql_r, str)
            self.assertIn("src._rowid_", sql_r)
            self.assertEqual([r[0] for r in con.execute(sql_r).fetchall()], ["Z", "A"])

            # 3. Nullable PK with all three rowid aliases shadowed holds fail-closed.
            con.execute("CREATE TABLE visits_sh(k TEXT PRIMARY KEY, rowid TEXT, _rowid_ TEXT, oid TEXT, person TEXT)")
            con.execute("INSERT INTO visits_sh VALUES (NULL, 'r1', 'r2', 'r3', 'Z')")
            held = cp.load_sql(con, T, "person of", "healthcare/returns", "visits_sh")
            self.assertIsInstance(held, dl.Held)
            self.assertEqual(held.kind, "cannot judge")

            # 4. NOT NULL PK with all three rowid aliases shadowed still compiles cleanly (no NULL ties possible).
            con.execute("CREATE TABLE visits_nn(k TEXT PRIMARY KEY NOT NULL, rowid TEXT, _rowid_ TEXT, oid TEXT, person TEXT)")
            con.executemany(
                "INSERT INTO visits_nn VALUES (?, 'r', 'r', 'r', ?)",
                [("b", "B"), ("a", "A")],
            )
            sql_nn = cp.load_sql(con, T, "person of", "healthcare/returns", "visits_nn")
            self.assertIsInstance(sql_nn, str)
            self.assertEqual([r[0] for r in con.execute(sql_nn).fetchall()], ["A", "B"])

            # 5. True INTEGER PRIMARY KEY rowid alias (notnull=0 in table_xinfo, no pk-origin index) with all three
            # implicit rowid aliases shadowed is guaranteed non-null and unique — must compile, not hold.
            con.execute("CREATE TABLE visits_ipk(k INTEGER PRIMARY KEY, rowid TEXT, _rowid_ TEXT, oid TEXT, person TEXT)")
            con.executemany("INSERT INTO visits_ipk(k, person) VALUES (?, ?)", [(2, "A"), (1, "Z")])
            sql_ipk = cp.load_sql(con, T, "person of", "healthcare/returns", "visits_ipk")
            self.assertIsInstance(sql_ipk, str, sql_ipk)
            self.assertEqual([r[0] for r in con.execute(sql_ipk).fetchall()], ["Z", "A"])

            # 6. INTEGER PRIMARY KEY DESC is NOT a rowid alias (has pk-origin index, allows NULL ties):
            # holds when all three rowid aliases are shadowed, and breaks NULL ties via rowid when unshadowed.
            con.execute("CREATE TABLE visits_ipk_desc_sh(k INTEGER PRIMARY KEY DESC, rowid TEXT, _rowid_ TEXT, oid TEXT, person TEXT)")
            con.executemany("INSERT INTO visits_ipk_desc_sh(k, person) VALUES (?, ?)", [(None, "Z"), (None, "A")])
            held_desc = cp.load_sql(con, T, "person of", "healthcare/returns", "visits_ipk_desc_sh")
            self.assertIsInstance(held_desc, dl.Held, held_desc)
            self.assertEqual(held_desc.kind, "cannot judge")

            con.execute("CREATE TABLE visits_ipk_desc(k INTEGER PRIMARY KEY DESC, person TEXT, pad INT)")
            con.executemany("INSERT INTO visits_ipk_desc VALUES (?, ?, ?)", [(None, "Z", 0), (None, "A", 1), (2, "B", 2), (1, "C", 3)])
            con.execute("CREATE INDEX cov_desc ON visits_ipk_desc(k, person)")
            sql_desc = cp.load_sql(con, T, "person of", "healthcare/returns", "visits_ipk_desc")
            self.assertIsInstance(sql_desc, str, sql_desc)
            self.assertEqual([r[0] for r in con.execute(sql_desc).fetchall()], ["Z", "A", "C", "B"])

            # 7. INT PRIMARY KEY (not exact INTEGER) is also NOT a rowid alias and holds when all three are shadowed.
            con.execute("CREATE TABLE visits_int_sh(k INT PRIMARY KEY, rowid TEXT, _rowid_ TEXT, oid TEXT, person TEXT)")
            con.executemany("INSERT INTO visits_int_sh(k, person) VALUES (?, ?)", [(None, "Z"), (None, "A")])
            held_int = cp.load_sql(con, T, "person of", "healthcare/returns", "visits_int_sh")
            self.assertIsInstance(held_int, dl.Held, held_int)
            self.assertEqual(held_int.kind, "cannot judge")
        finally:
            con.close()

    def test_bp1_sha256_and_frozen_word_count_intact(self):
        """Core word count stays frozen at 132 and BP1 32-step doubling SQL stays byte-for-byte identical."""
        with (HERE / "rows/words.csv").open(newline="", encoding="utf-8") as f:
            words = [r["word"] for r in csv.DictReader(f)]
        self.assertEqual(len(words), 132)

        T = dl.Language()
        key = ("add up", "tables")
        k = 32
        T.programs[key] = dict(program="add up", scope="tables", takes="row", gives="s%d" % k,
                               says="add up {1}", about="test", source="BP1")
        T.steps[key] = [dict(program="add up", scope="tables", step="1", name="s0", word="field", args='row|"x"')] + [
            dict(program="add up", scope="tables", step=str(i + 1), name="s%d" % i, word="plus",
                 args="s%d|s%d" % (i - 1, i - 1))
            for i in range(1, k + 1)
        ]
        q = cp.to_sql(T, *key, "rows")
        # With numeric input and hold reason guards, 8/16/32 steps produce 9400/19004/38348 characters.
        self.assertEqual(len(q), 38348)
        self.assertEqual(
            hashlib.sha256(q.encode("utf-8")).hexdigest(),
            "66ee4cb7501a4b56c63a4bd3193787c9746dcb2f4a3638f4fe5359e1db4ced48",
        )


if __name__ == "__main__":
    unittest.main()
