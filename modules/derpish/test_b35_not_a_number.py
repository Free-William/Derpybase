"""B35 seats free, core (rule 0): arithmetic on a non-number holds as "not a number: <value>" and never raises.

Cloud's ruling 2026-12-27 (msg:cloud/590, 1a). Direct `seats free` with booked "1" raised TypeError at `at least`
("1" >= 0), and with booked 1.5 or True it answered a count (claude-derpy's scalar-shapes review). The pack's own
whole-number guard is codex-beast's part (1b). This core part makes the shared words hold:

- plus, minus, times, distance between: text or a list on either side holds.
- at least, more than, less than, smaller of, larger of: text against a number, or a list, holds. Text against text
  still orders (names and codes), as the BINARY-collation rows promise.
- A missing or held side keeps its own hold first, as before.

Every case runs through the interpreter, the loaded compiled Python and the standalone export, and every case
SQLite can store runs through the row SQL too.
"""

import csv
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp
import derpish as dl
from testkit import norm_held

SC = "tables"
ARITHMETIC = ["plus", "minus", "times", "distance between"]
ORDERING = ["at least", "more than", "less than", "smaller of", "larger of", "is before", "earlier of", "later of"]
NO_SQL = {"distance between"}


def _language():
    T = dl.Language()
    for word in ARITHMETIC + ORDERING:
        name = "nan " + word
        T.programs[(name, SC)] = dict(program=name, scope=SC, takes="row", gives="answer",
                                      says="%s on a row" % word, about=word, source="B35")
        T.steps[(name, SC)] = [
            dict(program=name, scope=SC, step="1", name="a", word="field", args='row|"a"'),
            dict(program=name, scope=SC, step="2", name="b", word="field", args='row|"b"'),
            dict(program=name, scope=SC, step="3", name="got", word=word, args="a|b"),
            # A never-firing hold gives the row SQL its hold_reason column, so reasons compare too.
            dict(program=name, scope=SC, step="4", name="answer", word="held when", args='0|got|"never"'),
        ]
    return T


def _python(T, word, a, b):
    name = "nan " + word
    row = {"a": a, "b": b}
    got = []
    for run in (lambda: dl.run(T, name, SC, {"row": dict(row)}),
                lambda: cp.load_python(T, name, SC)(dict(row)),
                lambda: _standalone(T, name)(dict(row))):
        try:
            got.append(norm_held(run()))
        except TypeError as e:  # rule 0: a raise is a failure, not a pass
            got.append(("raised TypeError", str(e)))
    assert got[0] == got[1] == got[2], (word, a, b, got)
    return got[0]


def _standalone(T, name):
    ns = {}
    exec(cp.to_python(T, name, SC), ns)
    return ns["answer"]


def _sql(T, word, a, b):
    con = sqlite3.connect(":memory:")
    con.execute('CREATE TABLE t_rows("a", "b")')
    con.execute("INSERT INTO t_rows VALUES (?, ?)", (a, b))
    try:
        return cp.run_sql_table(con, "t_rows", T, "nan " + word, SC)[0]
    finally:
        con.close()


def _held(reason):
    return ("Held", "cannot judge", reason)


def test_text_is_not_a_number_in_arithmetic():
    T = _language()
    for word in ARITHMETIC:
        for a, b, shown in [("abc", 2, "abc"), (2, "abc", "abc"), ("1", 2, "1"), (2, "1", "1"), ("", 2, "")]:
            want = _held("not a number: " + shown)
            assert _python(T, word, a, b) == want, (word, a, b)
            if word not in NO_SQL:
                assert _sql(T, word, a, b) == (None, "not a number: " + shown), (word, a, b, _sql(T, word, a, b))
        # Text on both sides names the first, and never joins them ("1" plus "2" is not "12").
        assert _python(T, word, "1", "2") == _held("not a number: 1"), word
        if word not in NO_SQL:
            assert _sql(T, word, "1", "2") == (None, "not a number: 1"), word


def test_text_against_a_number_holds_in_ordering():
    T = _language()
    for word in ORDERING:
        for a, b, shown in [("abc", 2, "abc"), (2, "abc", "abc"), ("1", 0, "1"), (0, "1", "1"), (1.5, "x", "x")]:
            assert _python(T, word, a, b) == _held("not a number: " + shown), (word, a, b)
            assert _sql(T, word, a, b) == (None, "not a number: " + shown), (word, a, b, _sql(T, word, a, b))


def test_text_against_text_still_orders():
    T = _language()
    want = {"at least": False, "more than": False, "less than": True, "smaller of": "apple", "larger of": "pear",
            "is before": True, "earlier of": "apple", "later of": "pear"}
    for word in ORDERING:
        assert _python(T, word, "apple", "pear") == want[word], word
        got = _sql(T, word, "apple", "pear")
        assert got[1] is None and got[0] == (int(want[word]) if isinstance(want[word], bool) else want[word]), (word, got)


def test_lists_and_maps_hold_on_python_paths():
    T = _language()
    for word in ARITHMETIC + ORDERING:
        for a, b, shown in [([1], 0, "[1]"), (0, [1], "[1]"), ({"n": 1}, 2, "{'n': 1}"), ([1], [2], "[1]")]:
            if word == "plus" and (a, b) == ([1], [2]):
                continue  # plus joins two piles (groovy's drums), below
            assert _python(T, word, a, b) == _held("not a number: " + shown), (word, a, b)
    assert _python(T, "plus", [1], [2]) == [1, 2]
    assert _python(T, "plus", [1], (2,)) == _held("not a number: [1]")


def test_missing_and_held_sides_keep_their_own_hold():
    T = _language()
    for word in ARITHMETIC + ORDERING:
        for a, b in [("abc", None), (None, "abc")]:
            assert _python(T, word, a, b) == ("Held", "missing", "nothing on one side of %s" % word), (word, a, b)


def test_numbers_are_unchanged():
    T = _language()
    want = {"plus": 5, "minus": 1, "times": 6, "distance between": 1, "at least": True, "more than": True,
            "less than": False, "smaller of": 2, "larger of": 3, "is before": False, "earlier of": 2, "later of": 3}
    for word in ARITHMETIC + ORDERING:
        assert _python(T, word, 3, 2) == want[word], word
        assert _python(T, word, 3.0, 2) == want[word], word
        if word not in NO_SQL:
            assert _sql(T, word, 3, 2) == (int(want[word]), None), (word, _sql(T, word, 3, 2))


def test_seats_free_holds_text_counts_instead_of_raising():
    T = dl.Language(packs=["ticketing"])
    scope = "business/ticketing"
    # PR 1305 validates counts before arithmetic. The pack then owns the message.
    guarded = any(step["word"] == "is whole number" for step in T.steps[("seats free", scope)])
    for size, booked, cancelled, shown in [(5, "1", 0, "1"), (5, 1, "0", "0"), ("5", 1, 0, "5"), (5, [1], 0, "[1]")]:
        inputs = dict(size=size, booked=booked, cancelled=cancelled)
        fields = T.program("seats free", scope)["takes"].split("|")
        for run in (lambda: dl.run(T, "seats free", scope, dict(inputs)),
                    lambda: cp.load_python(T, "seats free", scope)(*(inputs[k] for k in fields))):
            got = run()
            assert isinstance(got, dl.Held) and got.note == ("bad seat counts" if guarded else "not a number: " + shown), (inputs, got)


def test_sql_reason_rows_match_the_python_word_lists():
    """Rows and code are two copies of one rule: the words whose SQL reason row says 'not a number' are exactly the
    words _held2 checks (AGENTS.md: never code alone)."""
    with open(os.path.join(HERE, "rows", "targets.csv"), newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["lang"] == "sql reason" and "not a number: " in r["template"]]
    assert sorted({r["word"] for r in rows}) == sorted(w for w in ARITHMETIC + ORDERING if w not in NO_SQL)
    # And the other way: _held2's other words (dates, rounding) are left as they were.
    for word in ("days from", "rounded to places"):
        assert dl._held2(lambda a, b: (a, b), word)(None, "x", 1) == ("x", 1), word


def test_order_templates_execute_without_compiler_special_cases():
    with open(os.path.join(HERE, "rows", "targets.csv"), newline="", encoding="utf-8") as f:
        templates = {r["word"]: r["template"] for r in csv.DictReader(f) if r["lang"] == "sql"}
    con = sqlite3.connect(":memory:")
    try:
        for word, expected in zip(ORDERING, [0, 0, 1, 1, 2, 1, 1, 2]):
            query = "SELECT " + cp.fill(templates[word], ["?1", "?2"])
            assert con.execute(query, (1, 2)).fetchone() == (expected,), word
            assert con.execute(query, ("1", 2)).fetchone() == (None,), word
    finally:
        con.close()


def test_binary_holds_are_readable_even_for_invalid_utf8():
    T = _language()
    for word in ARITHMETIC + ORDERING:
        for a, b in [(b"\xff\x00", 1), (1, b"\xff\x00")]:
            reason = "not a number: 0xFF00"
            assert _python(T, word, a, b) == _held(reason), word
            if word not in NO_SQL:
                assert _sql(T, word, a, b) == (None, reason), word


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except Exception as e:  # report every test, then fail once
                failed += 1
                print("FAIL", name, "%s: %s" % (type(e).__name__, str(e)[:300]))
    sys.exit(1 if failed else 0)
