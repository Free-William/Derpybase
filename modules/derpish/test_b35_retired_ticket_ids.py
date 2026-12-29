"""B35 ticketing (4d): replay keeps retired ticket IDs as rows, so reusing one is Held.

All rules live in packs/ticketing (no new core words). Every case checks interpreter,
compiled Python, and standalone Python exports where applicable.
"""
from itertools import product
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import compile as compiler
import derpish
import sqlite3
import ticketing


def _oracle(size, history):
    active = []
    retired = []
    for pos, (ticket, event) in enumerate(history, 1):
        if event == "C":
            if ticket not in active:
                rows = [{"ticket": t, "status": "retired"} for t in retired] + [
                    {"ticket": t, "status": "active"} for t in active
                ]
                return None, rows, pos, "inactive ticket"
            active.remove(ticket)
            retired.append(ticket)
        elif event == "S":
            if ticket in active or ticket in retired:
                rows = [{"ticket": t, "status": "retired"} for t in retired] + [
                    {"ticket": t, "status": "active"} for t in active
                ]
                return None, rows, pos, "used ticket"
            if len(active) + 1 > size:
                rows = [{"ticket": t, "status": "retired"} for t in retired] + [
                    {"ticket": t, "status": "active"} for t in active
                ]
                return None, rows, pos, "oversold"
            active.append(ticket)
        else:
            rows = [{"ticket": t, "status": "retired"} for t in retired] + [
                {"ticket": t, "status": "active"} for t in active
            ]
            return None, rows, pos, "unknown event"
    rows = [{"ticket": t, "status": "retired"} for t in retired] + [
        {"ticket": t, "status": "active"} for t in active
    ]
    return size - len(active), rows, None, None


def _row_set(rows):
    return {(r["ticket"], r["status"]) for r in rows}


def _standalone(language, name):
    ns = {}
    code = compiler.to_python(language, name, ticketing.SCOPE, data="sandbox")
    exec(code, ns)
    fn_name = [ln.split()[1].split("(")[0] for ln in code.splitlines() if ln.startswith("def ")][-1]
    return ns[fn_name]


class RetiredTicketReplayTests(unittest.TestCase):
    def test_program_gate_waits_for_approval(self):
        language = derpish.Language(packs=["ticketing"])
        language.program("ticket change", ticketing.SCOPE).update(approval="proposed", approved_by="")
        with patch.object(ticketing.derpish, "Language", return_value=language):
            for compiled in (False, True):
                for state in ("unstated", "approved"):
                    with self.assertRaisesRegex(ValueError, "program gate"):
                        ticketing.make_ticket_replay(compiled, data=state)

    def test_retired_ticket_kept_as_row_and_reuse_or_stale_cancel_is_held(self):
        for compiled in (False, True):
            replay = ticketing.make_ticket_replay(compiled, data="sandbox")

            # Sell A, cancel A -> retired row kept
            free, rows, step, reason = replay(1, [("A", "S"), ("A", "C")])
            self.assertEqual((free, step, reason), (1, None, None))
            self.assertEqual(rows, [{"ticket": "A", "status": "retired"}])

            # Reusing retired ticket ID A on a new sale is Held
            free, rows, step, reason = replay(1, [("A", "S"), ("A", "C"), ("A", "S")])
            self.assertEqual((free, step, reason), (None, 3, "used ticket"))
            self.assertEqual(rows, [{"ticket": "A", "status": "retired"}])

            # Stale cancel of retired A after B buys the seat leaves B seated and holds step 4
            free, rows, step, reason = replay(
                1,
                [
                    {"ticket": "A", "event": "S"},
                    {"ticket": "A", "event": "C"},
                    {"ticket": "B", "event": "S"},
                    {"ticket": "A", "event": "C"},
                ],
            )
            self.assertEqual((free, step, reason), (None, 4, "inactive ticket"))
            self.assertEqual(_row_set(rows), {("A", "retired"), ("B", "active")})

            # Cancelling B retires both A and B and frees the seat
            free, rows, step, reason = replay(
                1,
                [("A", "S"), ("A", "C"), ("B", "S"), ("B", "C")],
            )
            self.assertEqual((free, step, reason), (1, None, None))
            self.assertEqual(_row_set(rows), {("A", "retired"), ("B", "retired")})

            # Duplicate active sale holds as used ticket before oversold
            free, rows, step, reason = replay(1, [("A", "S"), ("A", "S")])
            self.assertEqual((free, step, reason), (None, 2, "used ticket"))
            self.assertEqual(rows, [{"ticket": "A", "status": "active"}])

            # Fresh ticket past capacity holds as oversold and does not add a row for B
            free, rows, step, reason = replay(1, [("A", "S"), ("B", "S")])
            self.assertEqual((free, step, reason), (None, 2, "oversold"))
            self.assertEqual(rows, [{"ticket": "A", "status": "active"}])

    def test_exhaustive_2730_histories_match_oracle_in_both_engines(self):
        engines = [ticketing.make_ticket_replay(mode, data="sandbox") for mode in (False, True)]
        tokens = (("A", "S"), ("A", "C"), ("B", "S"), ("B", "C"))
        total = 0
        legal = 0
        for size in (1, 2):
            for length in range(6):
                for history in product(tokens, repeat=length):
                    total += 1
                    exp_free, exp_rows, exp_step, exp_reason = _oracle(size, history)
                    if exp_free is not None:
                        legal += 1
                    got0 = engines[0](size, history)
                    got1 = engines[1](size, history)
                    self.assertEqual(got0, got1, (size, history))
                    free, rows, step, reason = got0
                    self.assertEqual((free, step, reason), (exp_free, exp_step, exp_reason), (size, history))
                    self.assertEqual(_row_set(rows), _row_set(exp_rows), (size, history, rows))
                    self.assertEqual(len(rows), len(_row_set(rows)), (size, history, rows))
                    if free is not None:
                        active_count = sum(1 for r in rows if r["status"] == "active")
                        self.assertEqual(active_count, size - free, (size, history, rows))
        self.assertEqual((total, legal), (2730, 28))

    def test_lazy_stopping_and_input_validation(self):
        for compiled in (False, True):
            replay = ticketing.make_ticket_replay(compiled, data="sandbox")

            def stream():
                yield ("A", "S")
                yield ("A", "C")
                yield ("A", "S")
                raise AssertionError("replay must stop at the first held event")

            free, rows, step, reason = replay(2, stream())
            self.assertEqual((free, step, reason), (None, 3, "used ticket"))
            self.assertEqual(rows, [{"ticket": "A", "status": "retired"}])

            # Bad capacity and non-iterable / string / dict event streams raise ValueError
            for bad_size in (-1, True, False, 1.5, "1", None):
                with self.assertRaises(ValueError):
                    replay(bad_size, [])
            for bad_events in ("AS", b"AS", {"ticket": "A", "event": "S"}, None, 42):
                with self.assertRaises(ValueError):
                    replay(1, bad_events)

            # Malformed event items hold at their 1-based step without raising
            self.assertEqual(replay(1, [("A", "X")])[2:], (1, "unknown event"))
            self.assertEqual(replay(1, [("", "S")])[2:], (1, "missing ticket"))
            self.assertEqual(replay(1, [("   ", "S")])[2:], (1, "missing ticket"))
            self.assertEqual(replay(1, [(None, "S")])[2:], (1, "missing ticket"))
            self.assertEqual(replay(1, [(1, "S")])[2:], (1, "1 is not text"))
            self.assertEqual(replay(1, [(True, "S")])[2:], (1, "True is not text"))
            self.assertEqual(replay(1, [derpish.Held("upstream failure", "cannot judge")])[2:], (1, "upstream failure"))
            self.assertEqual(replay(1, ["AS"])[2:], (1, "bad ticket event"))
            self.assertEqual(replay(1, [("A",)])[2:], (1, "bad ticket event"))

    def test_direct_ticket_change_three_engines_and_immutability(self):
        language = derpish.Language(packs=["ticketing"])
        loaded = compiler.load_python(language, "ticket change", ticketing.SCOPE, data="sandbox")
        standalone = _standalone(language, "ticket change")

        def run_all(size, free, tickets, ticket, event):
            snap = [dict(r) for r in tickets]
            r_interp = derpish.run(
                language,
                "ticket change",
                ticketing.SCOPE,
                dict(size=size, free=free, tickets=list(snap), ticket=ticket, event=event),
                data="sandbox",
            )
            r_loaded = loaded(size, free, list(snap), ticket, event)
            r_standalone = standalone(size, free, list(snap), ticket, event)

            def norm(res):
                return {
                    k: ("Held", v.kind, v.note) if isinstance(v, derpish.Held) else v
                    for k, v in res.items()
                }

            self.assertEqual(norm(r_interp), norm(r_loaded))
            self.assertEqual(norm(r_interp), norm(r_standalone))
            self.assertEqual(tickets, snap)
            return r_interp

        # Direct valid sale and cancel
        t0 = []
        out1 = run_all(2, 2, t0, "A", "S")
        self.assertEqual(out1, {"left": 1, "rows": [{"ticket": "A", "status": "active"}]})
        out2 = run_all(2, 1, out1["rows"], "A", "C")
        self.assertEqual(out2, {"left": 2, "rows": [{"ticket": "A", "status": "retired"}]})

        # Direct reuse of retired row holds BOTH left and rows
        out3 = run_all(2, 2, out2["rows"], "A", "S")
        self.assertIsInstance(out3["left"], derpish.Held)
        self.assertEqual(out3["left"].note, "used ticket")
        self.assertIsInstance(out3["rows"], derpish.Held)
        self.assertEqual(out3["rows"].note, "used ticket")

        # Direct bad checkpoint counts hold BOTH left and rows
        for size, free in [(-1, 0), (1, 2), (2, -1), (True, 1), (2, True), (2, 1.5), (2, "1"), (None, 0)]:
            out_bad = run_all(size, free, [], "A", "S")
            self.assertIsInstance(out_bad["left"], derpish.Held)
            self.assertEqual(out_bad["left"].note, "bad seat counts")
            self.assertIsInstance(out_bad["rows"], derpish.Held)
            self.assertEqual(out_bad["rows"].note, "bad seat counts")

        # Append-only rows containing both active and retired entries for A still treat A as retired
        append_only = [{"ticket": "A", "status": "active"}, {"ticket": "A", "status": "retired"}]
        out_stale = run_all(2, 2, append_only, "A", "C")
        self.assertIsInstance(out_stale["left"], derpish.Held)
        self.assertEqual(out_stale["left"].note, "inactive ticket")
        out_reuse = run_all(2, 2, append_only, "A", "S")
        self.assertIsInstance(out_reuse["left"], derpish.Held)
        self.assertEqual(out_reuse["left"].note, "used ticket")

    def test_ticket_row_helpers_match_across_python_and_sqlite(self):
        language = derpish.Language(packs=["ticketing"])
        sample_rows = [
            {"ticket": "A", "status": "active"},
            {"ticket": "B", "status": "retired"},
            {"ticket": "C", "status": "other"},
            {"ticket": "D", "status": None},
        ]
        con = sqlite3.connect(":memory:")
        try:
            con.execute('CREATE TABLE t ("ticket", "status")')
            for r in sample_rows:
                con.execute("INSERT INTO t VALUES (?, ?)", (r["ticket"], r["status"]))
            for prog in ("ticket id", "ticket status", "ticket is active", "ticket is retired"):
                loaded = compiler.load_python(language, prog, ticketing.SCOPE, data="sandbox")
                standalone = _standalone(language, prog)
                sql_vals = [row[0] for row in compiler.run_sql_table(con, "t", language, prog, ticketing.SCOPE, data="sandbox")]
                for idx, row in enumerate(sample_rows):
                    interp = derpish.run(language, prog, ticketing.SCOPE, {"row": dict(row)}, data="sandbox")
                    got_loaded = loaded(dict(row))
                    got_standalone = standalone(dict(row))
                    self.assertEqual(interp, got_loaded, (prog, row))
                    self.assertEqual(interp, got_standalone, (prog, row))
                    expected_sql = int(interp) if isinstance(interp, bool) else interp
                    self.assertEqual(sql_vals[idx], expected_sql, (prog, row, sql_vals[idx]))
        finally:
            con.close()

    def test_pack_integrity_and_no_new_core_words(self):
        language = derpish.Language(packs=["ticketing"])
        self.assertFalse(derpish.cut_problems(language, "ticketing"))
        for key, ok, detail in derpish.check(language):
            self.assertTrue(ok, (key, detail))
        self.assertEqual(len(language.words), 132)


if __name__ == "__main__":
    unittest.main()
