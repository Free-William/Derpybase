# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""W06: SQL compilation for `with`, `new row`, `first group`, `last group`,
`count each`, `add up each`, `divide each`, `total of`, `read cents`, `quarter of`,
and `days from` — verified row-for-row against the Derpish interpreter and Python target."""
import datetime as dt
import json
import math
import os
import sqlite3
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compile as cp  # noqa: E402
import derpish as dl  # noqa: E402


def _norm_py(v):
    if isinstance(v, dl.Held):
        return ("held", v.note)
    if isinstance(v, dl.Counted):
        return ("counted", _norm_py(v["value"]), v["held"])
    if isinstance(v, dt.date):
        return ("val", v.isoformat())
    if isinstance(v, list):
        return ("list", [_norm_py(x) for x in v])
    if isinstance(v, dict):
        return ("dict", {k: _norm_py(val) for k, val in v.items()})
    return ("val", v)


def _decode_json_val(v):
    if isinstance(v, dict) and set(v.keys()) == {"held"}:
        return ("held", v["held"])
    if isinstance(v, dict) and set(v.keys()) == {"value", "held"}:
        return ("counted", _decode_json_val(v["value"]), v["held"])
    if isinstance(v, list):
        return ("list", [_decode_json_val(x) for x in v])
    if isinstance(v, dict):
        return ("dict", {k: _decode_json_val(val) for k, val in v.items()})
    return ("val", v)


def _run_patch_sql(con, sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    # Every projected column must be unique (even under SQLite ASCII case folding) so outer SELECT by name is exact.
    folded = [c.lower() for c in cols]
    if len(set(folded)) != len(cols):
        raise AssertionError("duplicate column names in record_patch SQL: %r" % (cols,))
    out = []
    for raw in cur.fetchall():
        rec = {}
        hold_map = {}
        for c, v in zip(cols, raw):
            if c == "derpish hold_reason":
                if v is not None:
                    hold_map = json.loads(v)
            else:
                rec[c] = v
        norm = {}
        for k, v in rec.items():
            if k in hold_map:
                norm[k] = ("held", hold_map[k])
            else:
                norm[k] = ("val", v)
        out.append(("dict", norm))
    return out


def _matches_norm(py_n, sql_n):
    if py_n[0] == "held" and sql_n[0] == "held":
        return True
    if py_n[0] != sql_n[0]:
        return False
    if py_n[0] == "counted":
        return py_n[2] == sql_n[2] and _matches_norm(py_n[1], sql_n[1])
    if py_n[0] == "dict":
        if set(py_n[1].keys()) != set(sql_n[1].keys()):
            return False
        return all(_matches_norm(py_n[1][k], sql_n[1][k]) for k in py_n[1])
    if py_n[0] == "list":
        return len(py_n[1]) == len(sql_n[1]) and all(_matches_norm(a, b) for a, b in zip(py_n[1], sql_n[1]))
    a, b = py_n[1], sql_n[1]
    if isinstance(a, bool):
        return bool(b) == a
    if isinstance(a, float) or isinstance(b, float):
        return abs(float(a) - float(b)) < 1e-9
    return a == b


def _decode_group_answer(ans, hr):
    if hr is not None:
        return ("held", hr)
    if isinstance(ans, str) and ans.startswith("{"):
        try:
            parsed = json.loads(ans)
            if isinstance(parsed, dict) and set(parsed.keys()) == {"value", "held"}:
                return _decode_json_val(parsed)
        except ValueError:
            pass
    return ("val", ans)


def _decode_sql_groups(rows):
    out = []
    for gk, gkr, ans, hr in rows:
        k = ("held", gkr) if gkr is not None else ("val", gk)
        out.append((k, _decode_group_answer(ans, hr)))
    return out


def _encode_py_groups(got):
    out = []
    for k, v in got.items():
        ks = ("held", k.note) if isinstance(k, dl.Held) else ("val", k)
        out.append((ks, _norm_py(v)))
    return out


class TestW06SQLCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = dl.Language()

    def test_with_row_patch_pantry_and_rain_jars(self):
        pantry_rows = [
            {"money": 100, "boxes": 0, "helpers": 4, "hours": 0, "tag": "ok"},
            {"money": 25, "boxes": 10, "helpers": 1, "hours": 3, "tag": "low"},
            {"money": None, "boxes": 5, "helpers": None, "hours": 2, "tag": "blank"},
        ]
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE pantry (money, boxes, helpers, hours, tag)")
        con.executemany(
            "INSERT INTO pantry VALUES (?, ?, ?, ?, ?)",
            [(r["money"], r["boxes"], r["helpers"], r["hours"], r["tag"]) for r in pantry_rows],
        )
        for prog in ("buy boxes", "open another hour", "run a box drive"):
            with self.subTest(prog=prog):
                self.assertEqual(cp.sql_kind(self.T, prog, "business/food pantry"), "record_patch")
                sql = cp.checked_sql(con, "pantry", self.T, prog, "business/food pantry")
                got = _run_patch_sql(con, sql)
                want = [_norm_py(dl.run(self.T, prog, "business/food pantry", {"state": dict(r)})) for r in pantry_rows]
                self.assertEqual(len(got), len(want))
                for g, w in zip(got, want):
                    self.assertTrue(_matches_norm(w, g), (prog, w, g))

        # Verify outer named projection on checked_sql returns updated values (not stale originals)
        q_buy = cp.checked_sql(con, "pantry", self.T, "buy boxes", "business/food pantry")
        self.assertEqual(
            con.execute("SELECT money, boxes, tag FROM (" + q_buy + ")").fetchall(),
            [(50, 20, "ok"), (-25, 30, "low"), (None, 25, "blank")],
        )
        # Also verify load_sql deduplicates columns for outer SELECT
        q_buy_load = cp.load_sql(con, self.T, "buy boxes", "business/food pantry", "pantry")
        self.assertIsInstance(q_buy_load, str)
        self.assertEqual(
            con.execute("SELECT money, boxes, tag FROM (" + q_buy_load + ")").fetchall(),
            [(50, 20, "ok"), (-25, 30, "low"), (None, 25, "blank")],
        )

        # Verify explicit order_col on record_patch (no reliance on implicit rowid)
        con.execute("CREATE TABLE pantry_ord (seq INTEGER, money, boxes, helpers, hours)")
        con.executemany(
            "INSERT INTO pantry_ord VALUES (?, ?, ?, ?, ?)",
            [(10 * (i + 1), r["money"], r["boxes"], r["helpers"], r["hours"]) for i, r in enumerate(pantry_rows)],
        )
        sql_ord = cp.checked_sql(con, "pantry_ord", self.T, "buy boxes", "business/food pantry", order_col="seq")
        got_ord = _run_patch_sql(con, sql_ord)
        self.assertEqual([g[1]["seq"][1] for g in got_ord], [10, 20, 30])
        want0 = dl.run(self.T, "buy boxes", "business/food pantry", {"state": dict(pantry_rows[0])})
        self.assertEqual(got_ord[0][1]["money"][1], want0["money"])
        self.assertEqual(got_ord[0][1]["boxes"][1], want0["boxes"])
        self.assertEqual(
            con.execute("SELECT seq, money, boxes FROM (" + sql_ord + ")").fetchall(),
            [(10, 50, 20), (20, -25, 30), (30, None, 25)],
        )

        jar_rows = [
            {"big": 0, "small": 0, "label": "empty"},
            {"big": 5, "small": 2, "label": "mid"},
            {"big": 3, "small": 3, "label": "same"},
            {"big": None, "small": 1, "label": "blank"},
        ]
        con.execute("CREATE TABLE jars (big, small, label)")
        con.executemany(
            "INSERT INTO jars VALUES (?, ?, ?)",
            [(r["big"], r["small"], r["label"]) for r in jar_rows],
        )
        for prog in (
            "fill the big jar", "empty the big jar",
            "fill the small jar", "empty the small jar",
            "pour big into small", "pour small into big",
        ):
            with self.subTest(prog=prog):
                self.assertEqual(cp.sql_kind(self.T, prog, "games/rain jars"), "record_patch")
                sql = cp.checked_sql(con, "jars", self.T, prog, "games/rain jars")
                got = _run_patch_sql(con, sql)
                want = [_norm_py(dl.run(self.T, prog, "games/rain jars", {"state": dict(r)})) for r in jar_rows]
                for g, w in zip(got, want):
                    self.assertTrue(_matches_norm(w, g), (prog, w, g))

        # Outer named projection on 0-layer record_patch (`fill the big jar`)
        q_fill = cp.checked_sql(con, "jars", self.T, "fill the big jar", "games/rain jars")
        self.assertEqual(
            con.execute("SELECT big, small, label FROM (" + q_fill + ")").fetchall(),
            [(5, 0, "empty"), (5, 2, "mid"), (5, 3, "same"), (5, 1, "blank")],
        )

        # Schema-free to_sql emits only the single JSON `"derpish patch"` column (no wildcard) so selecting it by name
        # never collides with unknown source columns (including existing `"derpish patch"` / mixed-case `"Derpish Patch"`).
        q_raw_buy = cp.to_sql(self.T, "buy boxes", "business/food pantry", "pantry")
        cur_raw = con.execute('SELECT "derpish patch" FROM (' + q_raw_buy + ')')
        self.assertEqual([d[0] for d in con.execute(q_raw_buy).description], ["derpish patch"])
        raw_rows = cur_raw.fetchall()
        self.assertEqual(json.loads(raw_rows[0][0]), {"money": 50, "boxes": 20})
        blank_patch = json.loads(raw_rows[2][0])
        self.assertIn("held", blank_patch["money"])
        self.assertEqual(blank_patch["boxes"], 25)

        q_raw_fill = cp.to_sql(self.T, "fill the big jar", "games/rain jars", "jars")
        self.assertEqual([d[0] for d in con.execute(q_raw_fill).description], ["derpish patch"])
        self.assertEqual(
            con.execute(
                'SELECT json_extract("derpish patch", \'$.big\') FROM (' + q_raw_fill + ')'
            ).fetchall(),
            [(5,), (5,), (5,), (5,)],
        )

        # Regression: pre-existing `"derpish patch"` and mixed-case `"Derpish Patch"` source columns cannot shadow the
        # schema-free patch column in either 0-layer (`fill the big jar`) or layered (`buy boxes`) queries.
        for label_col, suffix in (("derpish patch", "lc"), ("Derpish Patch", "mc")):
            jtbl = "jars_patch_" + suffix
            con.execute('CREATE TABLE %s (big, small, label, "%s")' % (jtbl, label_col))
            con.execute("INSERT INTO %s VALUES (0, 0, 'empty', 'prior')" % jtbl)
            q_j = cp.to_sql(self.T, "fill the big jar", "games/rain jars", jtbl)
            self.assertEqual([d[0] for d in con.execute(q_j).description], ["derpish patch"])
            self.assertEqual(
                json.loads(con.execute('SELECT "derpish patch" FROM (' + q_j + ')').fetchone()[0]),
                {"big": 5},
            )
            # Checked path preserves the spare source column alongside updated fields
            q_jc = cp.checked_sql(con, jtbl, self.T, "fill the big jar", "games/rain jars")
            self.assertEqual(
                con.execute('SELECT big, small, label, "%s" FROM (%s)' % (label_col, q_jc)).fetchone(),
                (5, 0, "empty", "prior"),
            )

            ptbl = "pantry_patch_" + suffix
            con.execute('CREATE TABLE %s (money, boxes, helpers, hours, "%s")' % (ptbl, label_col))
            con.execute("INSERT INTO %s VALUES (100, 0, 4, 0, 'prior')" % ptbl)
            q_p = cp.to_sql(self.T, "buy boxes", "business/food pantry", ptbl)
            self.assertEqual([d[0] for d in con.execute(q_p).description], ["derpish patch"])
            self.assertEqual(
                json.loads(con.execute('SELECT "derpish patch" FROM (' + q_p + ')').fetchone()[0]),
                {"money": 50, "boxes": 20},
            )
            q_pc = cp.checked_sql(con, ptbl, self.T, "buy boxes", "business/food pantry")
            self.assertEqual(
                con.execute('SELECT money, boxes, "%s" FROM (%s)' % (label_col, q_pc)).fetchone(),
                (50, 20, "prior"),
            )

    def test_record_patch_reverse_unordered_selects(self):
        # Regression (B35 PR 1122): direct 0-layer record_patch must default to ORDER BY src.rowid
        # so PRAGMA reverse_unordered_selects=ON cannot reverse rows or mispair patch-only outputs.
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.executescript(
            'CREATE TABLE copy_jars(tag, "Derpish Patch");'
            "INSERT INTO copy_jars VALUES (0, 'A'), (1, 'B'), (2, 'C');"
            "PRAGMA reverse_unordered_selects=ON;"
        )
        syn = dl.Language()
        sc = "tables"
        syn.programs[("copytag", sc)] = {
            "program": "copytag", "scope": sc, "takes": "row", "gives": "answer",
            "says": "copytag of {1}", "about": "test", "source": "W06",
        }
        syn.steps[("copytag", sc)] = [
            {"program": "copytag", "scope": sc, "step": "1", "name": "t", "word": "field", "args": 'row|"tag"'},
            {"program": "copytag", "scope": sc, "step": "2", "name": "answer", "word": "with", "args": 'row|"note"|t'},
        ]
        for ordinal in ("tag", None):
            with self.subTest(case="copytag_raw", ordinal=ordinal):
                q = cp.to_sql(syn, "copytag", sc, "copy_jars", order_col=ordinal)
                self.assertEqual([json.loads(r[0])["note"] for r in con.execute(q)], [0, 1, 2])
            with self.subTest(case="copytag_checked", ordinal=ordinal):
                qc = cp.checked_sql(con, "copy_jars", syn, "copytag", sc, order_col=ordinal)
                self.assertEqual(
                    con.execute('SELECT tag, "Derpish Patch", note FROM (' + qc + ")").fetchall(),
                    [(0, "A", 0), (1, "B", 1), (2, "C", 2)],
                )
        q_load = cp.load_sql(con, syn, "copytag", sc, "copy_jars")
        self.assertEqual(
            con.execute('SELECT tag, "Derpish Patch", note FROM (' + q_load + ")").fetchall(),
            [(0, "A", 0), (1, "B", 1), (2, "C", 2)],
        )

        # WITHOUT ROWID table with explicit order_col and load_sql under reverse_unordered_selects=ON
        con.execute('CREATE TABLE copy_jars_wr(tag INTEGER PRIMARY KEY, "Derpish Patch") WITHOUT ROWID')
        con.executemany("INSERT INTO copy_jars_wr VALUES (?, ?)", [(0, "A"), (1, "B"), (2, "C")])
        q_wr_raw = cp.to_sql(syn, "copytag", sc, "copy_jars_wr", order_col="tag")
        self.assertEqual([json.loads(r[0])["note"] for r in con.execute(q_wr_raw)], [0, 1, 2])
        q_wr_load = cp.load_sql(con, syn, "copytag", sc, "copy_jars_wr")
        self.assertEqual(
            con.execute('SELECT tag, "Derpish Patch", note FROM (' + q_wr_load + ")").fetchall(),
            [(0, "A", 0), (1, "B", 1), (2, "C", 2)],
        )

        # All 6 rain jars programs (4 direct 0-layer + 2 layered) and 3 pantry programs preserve row order
        jar_rows = [
            {"big": 0, "small": 0, "tag": 0},
            {"big": 5, "small": 2, "tag": 1},
            {"big": 3, "small": 3, "tag": 2},
            {"big": 1, "small": 0, "tag": 3},
        ]
        con.execute("CREATE TABLE rev_jars (big, small, tag)")
        con.executemany("INSERT INTO rev_jars VALUES (?, ?, ?)", [(r["big"], r["small"], r["tag"]) for r in jar_rows])
        for prog in (
            "fill the big jar", "empty the big jar",
            "fill the small jar", "empty the small jar",
            "pour big into small", "pour small into big",
        ):
            want = [dl.run(self.T, prog, "games/rain jars", {"state": dict(r)}) for r in jar_rows]
            for ordinal in (None, "tag"):
                with self.subTest(prog=prog, ordinal=ordinal):
                    q_chk = cp.checked_sql(con, "rev_jars", self.T, prog, "games/rain jars", order_col=ordinal)
                    cur = con.execute(q_chk)
                    cols = [d[0] for d in cur.description]
                    got = []
                    for row in cur.fetchall():
                        rec = dict(zip(cols, row))
                        self.assertIsNone(rec.pop("derpish hold_reason", None))
                        got.append(rec)
                    self.assertEqual([g["tag"] for g in got], [0, 1, 2, 3])
                    self.assertEqual(got, want)
                    q_raw = cp.to_sql(self.T, prog, "games/rain jars", "rev_jars", order_col=ordinal)
                    patches = [json.loads(r[0]) for r in con.execute(q_raw)]
                    self.assertEqual([dict(r, **p) for r, p in zip(jar_rows, patches)], want)

        pantry_rows = [
            {"money": 100, "boxes": 0, "helpers": 4, "hours": 0, "tag": 0},
            {"money": 25, "boxes": 10, "helpers": 1, "hours": 3, "tag": 1},
            {"money": 60, "boxes": 2, "helpers": 2, "hours": 1, "tag": 2},
        ]
        con.execute("CREATE TABLE rev_pantry (money, boxes, helpers, hours, tag)")
        con.executemany(
            "INSERT INTO rev_pantry VALUES (?, ?, ?, ?, ?)",
            [(r["money"], r["boxes"], r["helpers"], r["hours"], r["tag"]) for r in pantry_rows],
        )
        for prog in ("buy boxes", "open another hour", "run a box drive"):
            want = [dl.run(self.T, prog, "business/food pantry", {"state": dict(r)}) for r in pantry_rows]
            for ordinal in (None, "tag"):
                with self.subTest(prog=prog, ordinal=ordinal):
                    q_chk = cp.checked_sql(con, "rev_pantry", self.T, prog, "business/food pantry", order_col=ordinal)
                    cur = con.execute(q_chk)
                    cols = [d[0] for d in cur.description]
                    got = []
                    for row in cur.fetchall():
                        rec = dict(zip(cols, row))
                        rec.pop("derpish hold_reason", None)
                        got.append(rec)
                    self.assertEqual([g["tag"] for g in got], [0, 1, 2])
                    self.assertEqual(got, want)
                    q_raw = cp.to_sql(self.T, prog, "business/food pantry", "rev_pantry", order_col=ordinal)
                    patches = [json.loads(r[0]) for r in con.execute(q_raw)]
                    self.assertEqual([dict(r, **p) for r, p in zip(pantry_rows, patches)], want)

    def test_record_patch_collisions_and_new_fields(self):
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)

        # Diagnostic column collision: source table declares "derpish hold_reason" (exact or different case)
        for bad_name, tbl in (("derpish hold_reason", "pantry_diag"), ("DERPISH HOLD_REASON", "pantry_diag_uc")):
            con.execute('CREATE TABLE %s (money, boxes, helpers, hours, "%s")' % (tbl, bad_name))
            con.execute("INSERT INTO %s VALUES (100, 0, 4, 0, 'user_note')" % tbl)
            probs = cp.sql_table_problems(con, tbl, self.T, "buy boxes", "business/food pantry")
            self.assertTrue(any("derpish hold_reason" in p for p in probs), (tbl, probs))
            with self.assertRaises(cp.SQLTableError):
                cp.checked_sql(con, tbl, self.T, "buy boxes", "business/food pantry")
            with self.assertRaises(cp.SQLTableError):
                cp.run_sql_table(con, tbl, self.T, "buy boxes", "business/food pantry")
            held_load = cp.load_sql(con, self.T, "buy boxes", "business/food pantry", tbl)
            self.assertIsInstance(held_load, dl.Held)
            self.assertIn("derpish hold_reason", held_load.note)

        # When a record_patch has no diagnostic column (cannot hold), a source "derpish hold_reason" column is untouched
        con.execute('CREATE TABLE jars_diag (big, small, "derpish hold_reason")')
        con.execute("INSERT INTO jars_diag VALUES (0, 2, 'keep_me')")
        q_ok = cp.checked_sql(con, "jars_diag", self.T, "fill the big jar", "games/rain jars")
        self.assertEqual(
            con.execute('SELECT big, small, "derpish hold_reason" FROM (' + q_ok + ')').fetchall(),
            [(5, 2, "keep_me")],
        )

        # Patch adding a brand-new column projects once; case-only collision against a declared column is rejected
        syn = dl.Language()
        sc = "tables"
        syn.programs[("add_note", sc)] = {
            "program": "add_note", "scope": sc, "takes": "row", "gives": "answer",
            "says": "add_note of {1}", "about": "test", "source": "W06",
        }
        syn.steps[("add_note", sc)] = [
            {"program": "add_note", "scope": sc, "step": "1", "name": "answer", "word": "with", "args": 'row|"note"|"ok"'},
        ]
        con.execute("CREATE TABLE items (id, val)")
        con.execute("INSERT INTO items VALUES (1, 42)")
        q_new = cp.checked_sql(con, "items", syn, "add_note", sc)
        self.assertEqual(con.execute("SELECT id, val, note FROM (" + q_new + ")").fetchall(), [(1, 42, "ok")])

        con.execute("CREATE TABLE items_ci (id, NOTE)")
        con.execute("INSERT INTO items_ci VALUES (1, 'old')")
        probs_ci = cp.sql_table_problems(con, "items_ci", syn, "add_note", sc)
        self.assertTrue(any("case-insensitively" in p for p in probs_ci), probs_ci)
        with self.assertRaises(cp.SQLTableError):
            cp.checked_sql(con, "items_ci", syn, "add_note", sc)

        # Program patching a field literally named "derpish hold_reason" while another field can hold is rejected
        syn.programs[("patch_diag_clash", sc)] = {
            "program": "patch_diag_clash", "scope": sc, "takes": "row", "gives": "answer",
            "says": "patch_diag_clash of {1}", "about": "test", "source": "W06",
        }
        syn.steps[("patch_diag_clash", sc)] = [
            {"program": "patch_diag_clash", "scope": sc, "step": "1", "name": "x", "word": "field", "args": 'row|"x"'},
            {"program": "patch_diag_clash", "scope": sc, "step": "2", "name": "y", "word": "plus", "args": "x|1"},
            {"program": "patch_diag_clash", "scope": sc, "step": "3", "name": "r1", "word": "with", "args": 'row|"x"|y'},
            {"program": "patch_diag_clash", "scope": sc, "step": "4", "name": "answer", "word": "with", "args": 'r1|"derpish hold_reason"|"boom"'},
        ]
        con.execute("CREATE TABLE xs (x)")
        con.execute("INSERT INTO xs VALUES (1)")
        with self.assertRaises(cp.SQLTableError):
            cp.checked_sql(con, "xs", syn, "patch_diag_clash", sc)

    def test_with_new_row_groovy_and_heronwood(self):
        channels = [
            {"channel": "kick", "kind": "drum"},
            {"channel": "snare", "kind": "drum"},
            {"channel": "bass", "kind": "bass"},
            {"channel": "vox", "kind": "lead"},
        ]
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE channels (channel, kind)")
        con.executemany("INSERT INTO channels VALUES (?, ?)", [(r["channel"], r["kind"]) for r in channels])

        for prog in ("main route", "room send"):
            with self.subTest(prog=prog):
                self.assertEqual(cp.sql_kind(self.T, prog, "music/groovy"), "record")
                rows = cp.run_sql_table(con, "channels", self.T, prog, "music/groovy")
                got = [_decode_json_val(json.loads(r[0])) for r in rows]
                want = [_norm_py(dl.run(self.T, prog, "music/groovy", {"channel": r})) for r in channels]
                self.assertEqual(got, want)

        # Table-level list of records + list concatenation (`plus`)
        self.assertEqual(cp.sql_kind(self.T, "drums as one thing", "music/groovy"), "list")
        rows = cp.run_sql_table(con, "channels", self.T, "drums as one thing", "music/groovy")
        got = [json.loads(r[0]) for r in rows]
        want = dl.run(self.T, "drums as one thing", "music/groovy", {"channels": channels})
        self.assertEqual(got, want)

        # Heronwood `end both ways`: valid date, open end (written down holds, last covered day succeeds), underflow, invalid
        hw_rows = [
            {"span_end_exclusive": "2024-03-01"},
            {"span_end_exclusive": "9999-12-31"},
            {"span_end_exclusive": "0001-01-01"},
            {"span_end_exclusive": "2024-02-30"},
            {"span_end_exclusive": None},
        ]
        con.execute("CREATE TABLE hw (span_end_exclusive)")
        con.executemany("INSERT INTO hw VALUES (?)", [(r["span_end_exclusive"],) for r in hw_rows])
        self.assertEqual(cp.sql_kind(self.T, "end both ways", "healthcare/heronwood/eligibility"), "record")
        rows = cp.run_sql_table(con, "hw", self.T, "end both ways", "healthcare/heronwood/eligibility")
        for r_in, (ans_json,) in zip(hw_rows, rows):
            try:
                py_res = dl.run(self.T, "end both ways", "healthcare/heronwood/eligibility", {"it": r_in})
            except ValueError as exc:
                # Interpreter raises ValueError inside read_date when not wrapped; check SQL held field.
                parsed = json.loads(ans_json)
                self.assertIn("held", parsed["written down"])
                continue
            self.assertTrue(_matches_norm(_norm_py(py_res), _decode_json_val(json.loads(ans_json))), (r_in, py_res, ans_json))

    def test_read_cents_and_quarter_of(self):
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        # quarter level
        self.assertEqual(cp.sql_kind(self.T, "quarter level", "calendar"), "row")
        days = [dt.date(2024, m, 15) for m in range(1, 13)] + [dt.date(2024, 2, 29), None]
        con.execute("CREATE TABLE days (day)")
        con.executemany("INSERT INTO days VALUES (?)", [(d.isoformat() if d else None,) for d in days])
        rows = cp.run_sql_table(con, "days", self.T, "quarter level", "calendar")
        for d, (ans,) in zip(days, rows):
            want = dl.run(self.T, "quarter level", "calendar", {"day": d})
            if isinstance(want, dl.Held):
                self.assertIsNone(ans)
            else:
                self.assertEqual(ans, want)

        # amount of row (read cents): common ASCII digit rule across interpreter, compiled Python, and SQL,
        # including exact signed INT64_MIN (-92233720368547758.08 -> -9223372036854775808)
        self.assertEqual(cp.sql_kind(self.T, "amount of row", "tables"), "row")
        py_fn = cp.load_python(self.T, "amount of row", "tables")
        amounts = [
            "0", "0.0", "0.00", "-0", "-0.00", "12", "12.5", "12.05", "12.34", "-0.01", "-42.3",
            " 0012.3 ", "\u00a07.25\t", "0" * 40 + "1.50",
            "92233720368547758.07", "-92233720368547758.07",
            "-92233720368547758.08", "-00092233720368547758.08", " -92233720368547758.08 ",
            "92233720368547758.08", "-92233720368547758.09", "-92233720368547758.8",
            "\uff11\uff12.\uff13\uff14", "\u0661\u0662.\u0663\u0664", "12.\uff13",
            "$12.00", "+12.00", "12\x00.34",
            "12.", ".50", "12.345", "1.2.3", "", "abc", None, 123,
        ]
        sql_overflow = {"92233720368547758.08", "-92233720368547758.09", "-92233720368547758.8"}
        con.execute("CREATE TABLE amts (amount)")
        con.executemany("INSERT INTO amts VALUES (?)", [(a,) for a in amounts])
        q_amts = cp.checked_sql(con, "amts", self.T, "amount of row", "tables")
        rows = con.execute("SELECT answer, hold_reason, typeof(answer) FROM (" + q_amts + ")").fetchall()
        for a, (ans, hr, typ) in zip(amounts, rows):
            if a in sql_overflow:
                # Positive overflow (> INT64_MAX) and below INT64_MIN hold cleanly in SQLite 64-bit integer cents
                self.assertIsNone(ans, a)
                self.assertIsNotNone(hr, a)
                continue
            if a == "12\x00.34":
                self.assertIsNone(ans)
                self.assertIn("text hex", hr)
                with self.assertRaises(ValueError):
                    dl.run(self.T, "amount of row", "tables", {"row": {"amount": a}})
                with self.assertRaises(ValueError):
                    py_fn({"amount": a})
                continue
            try:
                want = dl.run(self.T, "amount of row", "tables", {"row": {"amount": a}})
            except ValueError:
                self.assertIsNone(ans, a)
                self.assertIsNotNone(hr, a)
                with self.assertRaises(ValueError, msg=repr(a)):
                    py_fn({"amount": a})
            else:
                self.assertEqual(ans, want, a)
                self.assertEqual(typ, "integer", a)
                self.assertEqual(py_fn({"amount": a}), want, a)
                self.assertIsNone(hr, a)

    def test_group_summary_words_count_add_divide_and_total(self):
        rows_in = [
            {"day": "2024-01-10", "kind": "B", "amount": "10.00"},
            {"day": "2024-01-20", "kind": "A", "amount": "20.50"},
            {"day": "2024-02-05", "kind": "A", "amount": "5.25"},
            {"day": "2024-02-15", "kind": "B", "amount": "bad"},
            {"day": "2024-02-16", "kind": "B", "amount": "4.00"},
            {"day": "2023-12-31", "kind": "OUT", "amount": "99.00"},  # out of range
        ]
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE t (day, kind, amount)")
        con.executemany("INSERT INTO t VALUES (?, ?, ?)", [(r["day"], r["kind"], r["amount"]) for r in rows_in])

        # Clean subset (no invalid amounts) + full subset (with invalid amount -> Counted!)
        clean_rows = [r for r in rows_in if r["amount"] != "bad"]
        con.execute("CREATE TABLE t_clean (day, kind, amount)")
        con.executemany("INSERT INTO t_clean VALUES (?, ?, ?)", [(r["day"], r["kind"], r["amount"]) for r in clean_rows])

        for prog in (
            "count by slice", "count by month",
            "amount by slice", "amount by month",
            "amount per row by slice", "amount per row by month",
        ):
            with self.subTest(prog=prog, dataset="clean"):
                self.assertEqual(cp.sql_kind(self.T, prog, "tables"), "groups")
                sql_rows = cp.run_sql_table(con, "t_clean", self.T, prog, "tables")
                py_res = dl.run(self.T, prog, "tables", {"rows": clean_rows})
                got_g = _decode_sql_groups(sql_rows)
                want_g = _encode_py_groups(py_res)
                self.assertEqual(len(got_g), len(want_g), (prog, got_g, want_g))
                for (gk, gv), (wk, wv) in zip(got_g, want_g):
                    self.assertEqual(gk, wk)
                    self.assertTrue(_matches_norm(wv, gv), (prog, gk, wv, gv))

        # With invalid amount ("bad"): count_by works; add_up_each produces Counted; divide_each holds mismatched missing count
        for prog in ("count by slice", "count by month"):
            sql_rows = cp.run_sql_table(con, "t", self.T, prog, "tables")
            py_res = dl.run(self.T, prog, "tables", {"rows": rows_in})
            self.assertEqual(_decode_sql_groups(sql_rows), _encode_py_groups(py_res))

        # Test add_up_each and divide_each with Held/None items directly via a program that uses whole_field
        syn = dl.Language()
        sc = "tables"
        syn.programs[("amt_whole", sc)] = {
            "program": "amt_whole", "scope": sc, "takes": "row", "gives": "answer",
            "says": "amt_whole of {1}", "about": "test", "source": "W06",
        }
        syn.steps[("amt_whole", sc)] = [
            {"program": "amt_whole", "scope": sc, "step": "1", "name": "answer", "word": "whole number field", "args": 'row|"val"'},
        ]
        syn.programs[("sum_piles", sc)] = {
            "program": "sum_piles", "scope": sc, "takes": "rows", "gives": "answer",
            "says": "sum_piles of {1}", "about": "test", "source": "W06",
        }
        syn.steps[("sum_piles", sc)] = [
            {"program": "sum_piles", "scope": sc, "step": "1", "name": "piles", "word": "group", "args": "rows|slice of"},
            {"program": "sum_piles", "scope": sc, "step": "2", "name": "answer", "word": "add up each", "args": "piles|amt_whole"},
        ]
        syn.programs[("div_piles", sc)] = {
            "program": "div_piles", "scope": sc, "takes": "rows", "gives": "answer",
            "says": "div_piles of {1}", "about": "test", "source": "W06",
        }
        syn.steps[("div_piles", sc)] = [
            {"program": "div_piles", "scope": sc, "step": "1", "name": "piles", "word": "group", "args": "rows|slice of"},
            {"program": "div_piles", "scope": sc, "step": "2", "name": "s", "word": "add up each", "args": "piles|amt_whole"},
            {"program": "div_piles", "scope": sc, "step": "3", "name": "c", "word": "count each", "args": "piles"},
            {"program": "div_piles", "scope": sc, "step": "4", "name": "answer", "word": "divide each", "args": "s|c"},
        ]
        syn.programs[("tot_piles", sc)] = {
            "program": "tot_piles", "scope": sc, "takes": "rows", "gives": "answer",
            "says": "tot_piles of {1}", "about": "test", "source": "W06",
        }
        syn.steps[("tot_piles", sc)] = [
            {"program": "tot_piles", "scope": sc, "step": "1", "name": "piles", "word": "group", "args": "rows|slice of"},
            {"program": "tot_piles", "scope": sc, "step": "2", "name": "s", "word": "add up each", "args": "piles|amt_whole"},
            {"program": "tot_piles", "scope": sc, "step": "3", "name": "answer", "word": "total of", "args": "s"},
        ]
        syn.programs[("first_grp", sc)] = {
            "program": "first_grp", "scope": sc, "takes": "rows", "gives": "answer",
            "says": "first_grp of {1}", "about": "test", "source": "W06",
        }
        syn.steps[("first_grp", sc)] = [
            {"program": "first_grp", "scope": sc, "step": "1", "name": "piles", "word": "group", "args": "rows|slice of"},
            {"program": "first_grp", "scope": sc, "step": "2", "name": "n", "word": "count", "args": "rows"},
            {"program": "first_grp", "scope": sc, "step": "3", "name": "answer", "word": "first group", "args": "piles|n"},
        ]
        syn.programs[("last_grp", sc)] = {
            "program": "last_grp", "scope": sc, "takes": "rows", "gives": "answer",
            "says": "last_grp of {1}", "about": "test", "source": "W06",
        }
        syn.steps[("last_grp", sc)] = [
            {"program": "last_grp", "scope": sc, "step": "1", "name": "piles", "word": "group", "args": "rows|slice of"},
            {"program": "last_grp", "scope": sc, "step": "2", "name": "n", "word": "count", "args": "rows"},
            {"program": "last_grp", "scope": sc, "step": "3", "name": "answer", "word": "last group", "args": "piles|n"},
        ]
        partial_rows = [
            {"kind": "B", "val": 10},
            {"kind": "B", "val": None},
            {"kind": "A", "val": 6},
            {"kind": "A", "val": 4},
            {"kind": "C", "val": "bad"},
        ]
        con.execute("CREATE TABLE p (kind, val)")
        con.executemany("INSERT INTO p VALUES (?, ?)", [(r["kind"], r["val"]) for r in partial_rows])

        for prog in ("sum_piles", "div_piles", "first_grp", "last_grp"):
            with self.subTest(prog=prog):
                sql_rows = cp.run_sql_table(con, "p", syn, prog, sc)
                py_res = dl.run(syn, prog, sc, {"rows": partial_rows})
                got_g = _decode_sql_groups(sql_rows)
                want_g = _encode_py_groups(py_res)
                self.assertEqual(len(got_g), len(want_g))
                for (gk, gv), (wk, wv) in zip(got_g, want_g):
                    self.assertEqual(gk, wk)
                    self.assertTrue(_matches_norm(wv, gv), (prog, gk, wv, gv))

        # total_of partial groups
        self.assertEqual(cp.sql_kind(syn, "tot_piles", sc), "table")
        tot_rows = cp.run_sql_table(con, "p", syn, "tot_piles", sc)
        py_tot = dl.run(syn, "tot_piles", sc, {"rows": partial_rows})
        sql_tot = _decode_group_answer(tot_rows[0][0], tot_rows[0][1] if len(tot_rows[0]) > 1 else None)
        self.assertTrue(_matches_norm(_norm_py(py_tot), sql_tot), (py_tot, sql_tot))

    def test_first_and_last_group_claim_lines_and_days_from(self):
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        # Bluebonnet claim lines use iso dates in SQL (test with east calder scope which uses iso dates, and bluebonnet which compiles too)
        sc = "healthcare/east calder/claim lines"
        claims = [
            {"svc_from": "2024-01-25", "svc_to": "2024-02-03", "paid": "120.50"},
            {"svc_from": "2024-03-10", "svc_to": "2024-03-10", "paid": "50.00"},
            {"svc_from": "2024-04-10", "svc_to": "2024-04-05", "paid": "10.00"},  # backwards -> {}
            {"svc_from": "2024-02-30", "svc_to": "2024-03-01", "paid": "10.00"},  # bad date -> held
        ]
        con.execute("CREATE TABLE claims (svc_from, svc_to, paid)")
        con.executemany(
            "INSERT INTO claims VALUES (?, ?, ?)",
            [(r["svc_from"], r["svc_to"], r["paid"]) for r in claims],
        )
        for prog in (
            "amount all in its first month",
            "amount all in its last month",
            "stay money to first month",
            "stay money to last month",
        ):
            with self.subTest(prog=prog):
                self.assertEqual(cp.sql_kind(self.T, prog, sc), "record")
                sql_rows = cp.run_sql_table(con, "claims", self.T, prog, sc)
                for r_in, srow in zip(claims, sql_rows):
                    ans, hr = srow[0], (srow[1] if len(srow) > 1 else None)
                    try:
                        want = dl.run(self.T, prog, sc, {"line": r_in})
                    except ValueError:
                        self.assertIsNone(ans)
                        self.assertIsNotNone(hr)
                    else:
                        self.assertIsNone(hr)
                        self.assertEqual(json.loads(ans), want, (prog, r_in, ans, want))

        # covered days of (east calder eligibility uses iso dates)
        el_sc = "healthcare/east calder/eligibility"
        elig = [
            {"span_start": "2024-01-01", "span_end": "2024-01-03"},
            {"span_start": "2024-01-05", "span_end": "2024-01-03"},
            {"span_start": "2024-02-30", "span_end": "2024-03-01"},
        ]
        con.execute("CREATE TABLE elig (span_start, span_end)")
        con.executemany("INSERT INTO elig VALUES (?, ?)", [(r["span_start"], r["span_end"]) for r in elig])
        self.assertEqual(cp.sql_kind(self.T, "covered days of", el_sc), "row_list")
        sql_rows = cp.run_sql_table(con, "elig", self.T, "covered days of", el_sc)
        for r_in, (ans, hr) in zip(elig, sql_rows):
            try:
                want = dl.run(self.T, "covered days of", el_sc, {"it": r_in})
            except ValueError:
                self.assertIsNone(ans)
                self.assertIsNotNone(hr)
            else:
                self.assertIsNone(hr)
                self.assertEqual(json.loads(ans), [d.isoformat() for d in want])

        # within days
        pair_sc = "calendar"
        syn = dl.Language()
        syn.context[(pair_sc, "first day field")] = {"scope": pair_sc, "key": "first day field", "kind": "text", "value": "d1"}
        syn.context[(pair_sc, "second day field")] = {"scope": pair_sc, "key": "second day field", "kind": "text", "value": "d2"}
        syn.context[(pair_sc, "date form")] = {"scope": pair_sc, "key": "date form", "kind": "text", "value": "iso"}
        syn.context[(pair_sc, "days allowed")] = {"scope": pair_sc, "key": "days allowed", "kind": "number", "value": "5"}
        pairs = [
            {"d1": "2024-01-01", "d2": "2024-01-05"},  # 5 days -> True
            {"d1": "2024-01-01", "d2": "2024-01-06"},  # 6 days -> False
            {"d1": "2024-01-05", "d2": "2024-01-01"},  # backwards -> Held
            {"d1": "9999-12-30", "d2": "9999-12-31"},  # max date boundary -> True (no OverflowError)
        ]
        con.execute("CREATE TABLE pairs (d1, d2)")
        con.executemany("INSERT INTO pairs VALUES (?, ?)", [(r["d1"], r["d2"]) for r in pairs])
        self.assertEqual(cp.sql_kind(syn, "within days", pair_sc), "row")
        sql_rows = cp.run_sql_table(con, "pairs", syn, "within days", pair_sc)
        for r_in, (ans, hr) in zip(pairs, sql_rows):
            want = dl.run(syn, "within days", pair_sc, {"pair": r_in})
            if isinstance(want, dl.Held):
                self.assertIsNone(ans)
                self.assertIsNotNone(hr)
            else:
                self.assertIsNone(hr)
                self.assertEqual(bool(ans), want)

    def test_uncompiled_programs_refused_by_name_and_coverage_increases(self):
        cov = cp.coverage(self.T)
        total = len(cov)
        sql_yes = [r for r in cov if r[3] == "yes"]
        sql_no = [r for r in cov if r[3] != "yes"]
        # Target: strictly more than 31 of 66 (all 13 `with` + group words + read cents + quarter of + days from)
        self.assertEqual(total, 66)
        self.assertGreaterEqual(len(sql_yes), 56, [(r[0], r[4]) for r in sql_no])
        # Every remaining uncompiled program must carry an explicit non-empty refusal naming why
        for prog, scope, _py, _sql, why in sql_no:
            self.assertTrue(why.strip(), (prog, scope))
        # None of the W06 target words should remain as first blockers
        for word in ("with", "first group", "last group", "add up each", "divide each", "count each", "read cents", "quarter of", "days from"):
            blocked = [r[0] for r in sql_no if ("the word %r" % word) in r[4]]
            self.assertEqual(blocked, [], (word, blocked))
        # `share out` is explicitly refused by name
        with self.assertRaisesRegex(cp.NoSQL, "share out"):
            cp.to_sql(self.T, "amount by month by its days", "healthcare/east calder/claim lines", "rows")

    def test_record_patch_json_fidelity_booleans_blobs_reals_and_non_scalars(self):
        """Regression tests for W06 schema-free patch JSON fidelity and non-scalar NoSQL refusal."""
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE srcdata (x, existing, keep)")
        lang = dl.Language()
        sc = "tables"

        def add_prog(name, steps):
            lang.programs[name, sc] = {
                "program": name, "scope": sc, "takes": "row", "gives": "answer",
                "says": name + " of {1}", "about": "w06 fidelity test", "source": "W06",
            }
            lang.steps[name, sc] = [
                {"program": name, "scope": sc, "step": str(i), "name": n, "word": w, "args": a}
                for i, (n, w, a) in enumerate(steps, 1)
            ]

        # 1. Computed boolean preserves JSON true/false type in schema-free patch; checked_sql keeps SQLite 1/0.
        add_prog("patch flag", [
            ("n", "field", 'row|"x"'),
            ("v", "is whole number", "n"),
            ("answer", "with", 'row|"ok"|v'),
        ])
        con.executemany("INSERT INTO srcdata VALUES (?, ?, ?)", [(7, "old", "stay"), ("seven", "old", "stay")])
        patch_sql = cp.to_sql(lang, "patch flag", sc, "srcdata")
        patch_rows = con.execute(patch_sql).fetchall()
        for (raw_json,), want_bool in zip(patch_rows, (True, False)):
            self.assertEqual(con.execute("SELECT json_valid(?)", (raw_json,)).fetchone()[0], 1)
            self.assertEqual(
                con.execute("SELECT json_type(?, '$.ok')", (raw_json,)).fetchone()[0],
                "true" if want_bool else "false",
            )
            parsed = json.loads(raw_json)
            self.assertIs(parsed["ok"], want_bool)
        checked_sql = cp.checked_sql(con, "srcdata", lang, "patch flag", sc)
        cur = con.execute(checked_sql)
        cols = [d[0] for d in cur.description]
        checked_rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        self.assertEqual([(r["ok"], r["keep"]) for r in checked_rows], [(1, "stay"), (0, "stay")])

        # 2. BLOB and +/-infinity always produce local field holds with valid JSON in patch mode;
        #    every finite REAL (including signed zero -0.0 and +0.0, 1.0000000000000002, the SQLite
        #    3.40.1 one-ULP trap 5.6597103977770296, and the SQLite 3.50.4 one-ULP trap
        #    8.245412206940929e-268) must either decode bit-exact (including sign bit via float.hex())
        #    through an independent JSON decoder (json.loads) or hold locally when precision cannot
        #    be preserved — never silently changing sign or magnitude by even 1 ULP.
        #    Sibling fields remain unaffected and checked_sql keeps exact values (including -0.0).
        add_prog("patch copy and flag", [
            ("n", "field", 'row|"x"'),
            ("flag", "is whole number", "n"),
            ("r1", "with", 'row|"existing"|n'),
            ("answer", "with", 'r1|"ok"|flag'),
        ])
        con.execute("DELETE FROM srcdata")
        fine_real = 1.0000000000000002
        one_ulp_340 = 5.6597103977770296
        one_ulp_340_next = math.nextafter(one_ulp_340, math.inf)
        one_ulp_350 = 8.245412206940929e-268
        samples = [
            b"\xff",
            -0.0,
            0.0,
            fine_real,
            one_ulp_340,
            -one_ulp_340,
            one_ulp_340_next,
            one_ulp_350,
            float("inf"),
            float("-inf"),
            1.5,
            1e-22,
            0,
            17,
            None,
        ]
        con.executemany("INSERT INTO srcdata VALUES (?, ?, ?)", [(v, "old", "untouched") for v in samples])
        patch_sql = cp.to_sql(lang, "patch copy and flag", sc, "srcdata")
        patch_rows = con.execute(patch_sql).fetchall()
        for v, (raw_json,) in zip(samples, patch_rows):
            self.assertEqual(con.execute("SELECT json_valid(?)", (raw_json,)).fetchone()[0], 1, (v, raw_json))
            parsed = json.loads(raw_json)
            if isinstance(v, bytes):
                self.assertEqual(parsed["existing"], {"held": cp._BLOB_JSON_HOLD})
                self.assertIs(parsed["ok"], False)
            elif isinstance(v, float) and math.isinf(v):
                self.assertEqual(parsed["existing"], {"held": cp._REAL_JSON_HOLD})
                self.assertIs(parsed["ok"], False)
            elif isinstance(v, float):
                # Independent JSON decoder oracle with float.hex() sign+bit comparison
                # (never trust SQLite's CAST(json_quote(?) AS REAL)=? or plain == which equates -0.0 and 0.0).
                if v == 0.0:
                    # Signed zero (-0.0 and +0.0) is emitted explicitly bit-exact across all SQLite versions.
                    self.assertIsInstance(parsed["existing"], float, (v, raw_json))
                    self.assertEqual(parsed["existing"].hex(), v.hex(), (v, raw_json))
                else:
                    raw_jq = con.execute("SELECT json_quote(?)", (v,)).fetchone()[0]
                    decoded_jq = json.loads(raw_jq)
                    independent_exact = (isinstance(decoded_jq, float) and decoded_jq.hex() == v.hex())
                    if independent_exact:
                        self.assertIsInstance(parsed["existing"], float, (v, raw_json))
                        self.assertEqual(parsed["existing"], v, (v, raw_json))
                        self.assertEqual(parsed["existing"].hex(), v.hex(), (v, raw_json))
                    else:
                        self.assertEqual(parsed["existing"], {"held": cp._REAL_JSON_HOLD}, (v, raw_json))
                self.assertIs(parsed["ok"], False, (v, raw_json))
            elif isinstance(v, int):
                self.assertIsInstance(parsed["existing"], int)
                self.assertEqual(parsed["existing"], v)
                self.assertIs(parsed["ok"], True)
            else:
                self.assertIsNone(parsed["existing"])
                self.assertIs(parsed["ok"], False)
        cur = con.execute(cp.checked_sql(con, "srcdata", lang, "patch copy and flag", sc))
        cols = [d[0] for d in cur.description]
        checked_rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        for got_v, want_v in zip((r["existing"] for r in checked_rows), samples):
            if isinstance(want_v, float):
                self.assertIsInstance(got_v, float)
                self.assertEqual(got_v.hex(), want_v.hex())
            else:
                self.assertEqual(type(got_v), type(want_v))
                self.assertEqual(got_v, want_v)
        self.assertTrue(all(r["keep"] == "untouched" for r in checked_rows))

        # Signed zero also survives new-row, nested-row, dynamic-bool either, mixed row/scalar either,
        # table-level each, and computed times(0.0, -1) JSON serialization bit-exact.
        add_prog("new row signed zero", [
            ("n", "field", 'row|"x"'),
            ("flag", "is whole number", "n"),
            ("val", "either", "flag|flag|n"),
            ("inner", "new row", '"v"|val'),
            ("r0", "new row", '"flat"|n'),
            ("answer", "with", 'r0|"nested"|inner'),
        ])
        add_prog("mixed signed zero", [
            ("n", "field", 'row|"x"'),
            ("flag", "is whole number", "n"),
            ("sub", "new row", '"k"|n'),
            ("pick", "either", "flag|sub|n"),
            ("answer", "new row", '"m"|pick'),
        ])
        lang.programs["all mixed signed zero", sc] = {
            "program": "all mixed signed zero", "scope": sc, "takes": "rows", "gives": "answer",
            "says": "all mixed signed zero of {1}", "about": "w06 table signed zero", "source": "W06",
        }
        lang.steps["all mixed signed zero", sc] = [
            {"program": "all mixed signed zero", "scope": sc, "step": "1",
             "name": "answer", "word": "each", "args": "rows|mixed signed zero"},
        ]
        add_prog("computed signed zero", [
            ("n", "field", 'row|"x"'),
            ("neg", "times", "n|-1"),
            ("answer", "with", 'row|"existing"|neg'),
        ])
        con.execute("DELETE FROM srcdata")
        con.executemany("INSERT INTO srcdata VALUES (?, ?, ?)", [(-0.0, "old", "s"), (0.0, "old", "s"), (0, "old", "s")])
        nr_rows = con.execute(cp.to_sql(lang, "new row signed zero", sc, "srcdata")).fetchall()
        nr_parsed = [json.loads(r[0]) for r in nr_rows]
        self.assertEqual(nr_parsed[0]["flat"].hex(), (-0.0).hex())
        self.assertEqual(nr_parsed[0]["nested"]["v"].hex(), (-0.0).hex())
        self.assertEqual(nr_parsed[1]["flat"].hex(), (0.0).hex())
        self.assertEqual(nr_parsed[1]["nested"]["v"].hex(), (0.0).hex())
        self.assertEqual(nr_parsed[2]["flat"], 0)
        self.assertIs(nr_parsed[2]["nested"]["v"], True)
        for pname in ("mixed signed zero", "all mixed signed zero"):
            m_parsed = [json.loads(r[0])["m"] for r in con.execute(cp.to_sql(lang, pname, sc, "srcdata")).fetchall()]
            self.assertEqual(m_parsed[0].hex(), (-0.0).hex())
            self.assertEqual(m_parsed[1].hex(), (0.0).hex())
            self.assertEqual(m_parsed[2], {"k": 0})
        c_parsed = [json.loads(r[0])["existing"] for r in con.execute(cp.to_sql(lang, "computed signed zero", sc, "srcdata")).fetchall()]
        self.assertEqual(c_parsed[0].hex(), (0.0).hex())
        self.assertEqual(c_parsed[1].hex(), (-0.0).hex())
        self.assertEqual(c_parsed[2], 0)

        # 3. Non-scalar values (days from, group, count each) inside `with` on source or new row raise NoSQL, never TypeError.
        add_prog("patch dates", [
            ("n", "field", 'row|"x"'),
            ("v", "days from", "n|n"),
            ("answer", "with", 'row|"ok"|v'),
        ])
        add_prog("new row dates", [
            ("n", "field", 'row|"x"'),
            ("v", "days from", "n|n"),
            ("answer", "new row", '"ok"|v'),
        ])
        add_prog("with new row dates", [
            ("n", "field", 'row|"x"'),
            ("v", "days from", "n|n"),
            ("r0", "new row", '"a"|1'),
            ("answer", "with", 'r0|"ok"|v'),
        ])
        add_prog("patch groups", [
            ("n", "field", 'row|"x"'),
            ("d", "days from", "n|n"),
            ("g", "group", "d|month of"),
            ("answer", "with", 'row|"ok"|g'),
        ])
        for pname in ("patch dates", "new row dates", "with new row dates"):
            with self.assertRaisesRegex(cp.NoSQL, "cannot serialize"):
                cp.to_sql(lang, pname, sc, "srcdata")
            with self.assertRaisesRegex(cp.NoSQL, "cannot serialize"):
                cp.checked_sql(con, "srcdata", lang, pname, sc)
        with self.assertRaises(cp.NoSQL):
            cp.to_sql(lang, "patch groups", sc, "srcdata")
        with self.assertRaises(cp.NoSQL):
            cp.checked_sql(con, "srcdata", lang, "patch groups", sc)


if __name__ == "__main__":
    unittest.main()
