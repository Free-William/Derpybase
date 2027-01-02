# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Derpish: programs written as rows that read as plain English and run exactly (EXPERIMENT).

One set of rows is both the code and its explanation:

  rows/words.csv     the core verbs. Each has an exact meaning (op, below) and one plain-English sentence pattern.
  rows/lexicon.csv   the limited plain-English core every sentence must stay inside.
  rows/programs.csv  named programs, each defined at a scope (calendar, healthcare, healthcare/heronwood/...).
  rows/steps.csv     a program's steps: name = word(args). Args are names, "text", numbers, or @context keys.
  rows/context.csv   values set at a scope (a field name, a date form, the report window).
  rows/terms.csv     what a name or a domain word means at a scope, in core words.
  rows/scopes.csv    what each scope is.

Context comes from higher up. A program runs IN a scope (healthcare/heronwood/eligibility). Every word, program and
context key is looked up from that scope upward, most specific first. So 'last covered day' can mean the end field
for Bluebonnet and the day before the end field for Heronwood, while 'member months' is written once.

The same rows render as numbered English sentences, and those sentences parse back into the same rows (the round
trip, check T3), so the English is not a comment that can drift: it is the program.

  python derpish.py explain PROGRAM [--scope S]     the program in words, with what it means at that scope
  python derpish.py run PROGRAM --scope S --json '{"day": "2024-02-04"}'
  python derpish.py distinguish A B [--scope S] [--scope-b S2] --space days|spans|lines
  python derpish.py nests                           which calendar levels nest, derived by search
  python derpish.py check                           every check in rows/checks.csv
  python derpish.py build                           writes views/
"""
import argparse
import collections.abc
import calendar
import csv
import fractions
import datetime as dt
import decimal
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
D = dt.date


# ---------------------------------------------------------------------------------------------------- the rows
def _csv(name, rows=ROWS):
    p = os.path.join(rows, name)
    if not os.path.exists(p):
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


PACKS = os.path.join(HERE, "packs")


def _conflicts(rows, key, fields):
    """{key: [rows]} for keys said more than once: when `fields` is None any repeat counts, else only rows that
    differ in one of `fields`. Used where a dict built from rows would otherwise keep whichever row came last."""
    seen = {}
    for r in rows:
        seen.setdefault(tuple(r[k] for k in key), []).append(r)
    return {k: v for k, v in seen.items() if len(v) > 1 and (
        fields is None or len({tuple(r.get(f) or "" for f in fields) for r in v}) > 1)}


def pack_info(name):
    """A Dialect pack (Will, 2026-12-18; was "Context Download"): packs/<name>/pack.csv (name, version, scope, needs, says) plus any of the usual
    row files. It carries a field's words (terms, with the senses they have there), its processes and verbs
    (programs, which other steps use by name), and its settings, all at its own scope and all said in Derpish.
    It never adds a core word: a new core word would need code, and the core stays small (Will, 2026-12-16)."""
    if os.path.exists(os.path.join(PACKS, name, "words.csv")):
        raise ValueError("pack %s brings core words; a pack's verbs are programs made of Derpish words" % name)
    return {r["key"]: r["value"] for r in _csv("pack.csv", os.path.join(PACKS, name))}


class Language:
    def __init__(self, rows=ROWS, packs=()):
        self.rows, self.packs = rows, {p: pack_info(p) for p in packs}
        dirs = [rows] + [os.path.join(PACKS, p) for p in packs]

        def load(name):
            return [r for d in dirs for r in _csv(name, d)]
        self.words = {r["word"]: r for r in load("words.csv")}
        # Core input only. Rendering always uses the current words.csv row.
        self.historical_readings = [(r["word"], r["says"]) for r in _csv("historical-readings.csv", rows)
                                    if r["status"] == "deprecated" and r["word"] in self.words]
        self.programs = {(r["program"], r["scope"]): r for r in load("programs.csv")}
        # Two program rows for one program and scope that disagree on approval: the dict above keeps whichever came
        # last, so the gate refuses these rather than let row order decide (check T11 names them).
        self.program_conflicts = _conflicts(load("programs.csv"), ("program", "scope"), ("approval",))
        self.steps = {}
        for r in load("steps.csv"):
            self.steps.setdefault((r["program"], r["scope"]), []).append(r)
        for k in self.steps:
            self.steps[k].sort(key=lambda r: int(r["step"]))
        self.context = {(r["scope"], r["key"]): r for r in load("context.csv")}
        self.scopes = {r["scope"]: r for r in load("scopes.csv")}
        self.terms = {(r["scope"], r["term"]): r for r in load("terms.csv")}
        self.lexicon = {r["word"].lower(): r for r in load("lexicon.csv")}
        self.checks = _csv("checks.csv", rows)
        self.t9_exceptions = {r["word"]: r for r in _csv("t9-exceptions.csv", rows)}
        self.t9_exception_conflicts = _conflicts(_csv("t9-exceptions.csv", rows), ("word",), None)
        self.voices = {(r["voice"], r["word"]): r for r in load("voices.csv")}
        self.skins = load("skins.csv")
        # Most Derpish (Will, 2026-12-22): a cosmetic register over the little or the butler voice. Its swaps may use
        # any word (charm over core words), but every line must still read back as exactly the same step rows.
        self.most = load("most.csv")
        self.overreg = load("overreg.csv")
        # Programs wait at a gate like rows do (R8, the timeline where curation won): which approval state may run
        # on which data, from rows/program-gate.csv. Core rows only: a pack can't loosen the gate.
        self.program_states = {(r["field"], r["value"]): r for r in _csv("program-states.csv", rows)}
        self.program_gate = {(r["approval"], r["data"]): r for r in _csv("program-gate.csv", rows)}
        # Any pair said twice, even the same way, is a conflict: one gate row per pair, never pick by order.
        self.program_state_conflicts = _conflicts(_csv("program-states.csv", rows), ("field", "value"), None)
        self.program_gate_conflicts = _conflicts(_csv("program-gate.csv", rows), ("approval", "data"), None)

    # ---- lookup from a scope upward
    def chain(self, scope):
        """The scope, then each scope above it, then the scopes those draw on (scopes.csv uses), then everywhere."""
        out, todo = [], [scope]
        while todo:
            s = todo.pop(0)
            while s:
                if s not in out:
                    out.append(s)
                    todo += [u for u in (self.scopes.get(s, {}).get("uses") or "").split("|") if u]
                s = s.rsplit("/", 1)[0] if "/" in s else ""
        return out + [""]

    def program(self, name, scope):
        for s in self.chain(scope):
            if (name, s) in self.programs:
                return self.programs[(name, s)]
        return None

    def gate(self, p, data):
        """None when program row `p` may run on `data` rows (rows/program-states.csv data values), else a Held
        with the gate row's reason. A pair with no gate row waits too: nothing runs on a missing yes."""
        approval = p.get("approval") or "unstated"
        key = (p["program"], p["scope"])
        if key in self.program_conflicts:
            return Waits("program %r at %s waits at the gate: its rows disagree on approval (%s), and the gate does "
                        "not pick one by row order" % (p["program"], p["scope"] or "everywhere", " vs ".join(
                            sorted({r.get("approval") or "unstated" for r in self.program_conflicts[key]}))), "cannot judge")
        if (approval, data) in self.program_gate_conflicts:
            return Waits("program %r at %s waits at the gate: program-gate.csv says %s programs on %s rows more than "
                        "once, and the gate does not pick one by row order" % (p["program"], p["scope"] or "everywhere",
                                                                               approval, data), "cannot judge")
        g = self.program_gate.get((approval, data))
        if g is not None and g["runs"] == "yes":
            return None
        why = g["why"] if g is not None else "no row in program-gate.csv says a %s program may run on %s rows" % (approval, data)
        return Waits("program %r at %s waits at the gate (%s program, %s rows): %s"
                    % (p["program"], p["scope"] or "everywhere", approval, data, why), "cannot judge")

    def ctx(self, key, scope):
        for s in self.chain(scope):
            if (s, key) in self.context:
                return self.context[(s, key)]
        return None

    def term(self, word, scope):
        for s in self.chain(scope):
            if (s, word) in self.terms:
                return self.terms[(s, word)]
        return None

    def word(self, w, scope):
        """('program', row) or ('core', row): a program at the scope wins over a core word of the same name."""
        p = self.program(w, scope)
        if p:
            return "program", p
        if w in self.words:
            return "core", self.words[w]
        raise KeyError("no word or program %r at scope %r" % (w, scope))

    def slots(self, w, scope):
        kind, r = self.word(w, scope)
        if kind == "core":
            return r["takes"].split("|"), r["says"]
        return ["thing"] * len(r["takes"].split("|")), r["says"]


def ctx_value(row):
    v, k = row["value"], row["kind"]
    if k == "day":
        return D.fromisoformat(v)
    if k == "number":
        return int(v)
    if k == "list":
        return v.split("|")
    if k == "numbers":   # a list of whole numbers, such as the faces of a die
        return [int(x) for x in v.split("|")]
    return v


# ---------------------------------------------------------------------------------------------------- core ops
def read_date(text, form):
    t = (text or "").strip()
    forms = form.split(" or ")
    for f in forms:
        try:
            if f == "iso" and re.fullmatch(r"\d{4}-\d\d-\d\d", t):
                return D.fromisoformat(t)
            if f == "us" and re.fullmatch(r"\d{1,2}/\d{1,2}/\d{2,4}", t):
                m, d, y = (int(x) for x in t.split("/"))
                return D(2000 + y if y < 100 else y, m, d)
        except ValueError:
            pass
    raise ValueError("%r is not a day written %s" % (text, form))


def read_cents(text):
    if not isinstance(text, str):
        raise ValueError("%r is not an amount" % (text,))
    t = text.strip()
    m = re.fullmatch(r"(-?)([0-9]+)(?:\.([0-9]{1,2}))?", t)
    if not m:
        raise ValueError("%r is not an amount" % (text,))
    cents = int(m.group(2).lstrip("0") or "0") * 100 + int((m.group(3) or "0").ljust(2, "0"))
    return -cents if m.group(1) else cents


def days_from(a, b):
    out, d = [], a
    while d <= b:
        out.append(d)
        d += dt.timedelta(days=1)
    return out


def month_of(d):
    d = _day(d, "month")
    return d if isinstance(d, Held) else "%04d-%02d" % (d.year, d.month)


def week_of(d):
    """The Monday on or before a day, as a day (B35 weekly probe 2026-12-19: text failed 2,667 checks against a day)."""
    d = _day(d, "week")
    return d if isinstance(d, Held) else d - dt.timedelta(days=d.weekday())


def quarter_of(d):
    d = _day(d, "quarter")
    return d if isinstance(d, Held) else "%04d-Q%d" % (d.year, (d.month + 2) // 3)


def year_of(d):
    d = _day(d, "year")
    return d if isinstance(d, Held) else "%04d" % d.year


def _no_day(n, month, month_read=False):
    """The hold for a day of month that can't be found. A real month or day number is left out of the note: Python and
    SQLite spell reals differently (1e+20 vs 1.0e+20, inf vs 9.0e+999, -0.0 vs 0.0), so printing one can't match (C93)."""
    real_n = isinstance(n, (float, decimal.Decimal))
    if isinstance(month, (float, decimal.Decimal)):
        return Held("no day of that month" if real_n else "no day %r of that month" % (n,), "cannot judge")
    if real_n:
        if month_read:
            return Held("a day number that is not finite is no day of %r" % (month,), "cannot judge")
        return Held("no day of %r" % (month,), "cannot judge")
    return Held("no day %r of %r" % (n, month), "cannot judge")


def day_of_month(month, n):
    """Day n of a month written year-month. Past the month's end there is no such day (None, as before); a month or a
    day number that can't be read holds instead of raising (B35 month-end probe, 2026-12-19: 6 inputs raised)."""
    if isinstance(month, Held) or isinstance(n, Held):
        return month if isinstance(month, Held) else n
    if month is None or n is None:
        return Held("no month supplied" if month is None else "no day number supplied", "missing")
    given = n
    m_match = re.fullmatch(r"[ \t\n\r]*(\d{1,4})-(\d{1,2})[ \t\n\r]*", month, re.ASCII) if isinstance(month, str) else None
    if m_match is None or isinstance(n, (bool, bytes, bytearray)):
        return _no_day(n, month)
    if isinstance(n, str):
        n_match = re.fullmatch(r"[ \t\n\r]*([+-]?)(\d+)[ \t\n\r]*", n, re.ASCII)
        if n_match is None:
            return Held("no day %r of %r" % (n, month), "cannot judge")
        sign, digits = n_match.group(1), n_match.group(2).lstrip("0")
        if not digits:
            n = 0
        elif len(digits) > 19:
            # Classify oversized digit strings before int() to avoid Python's 4,300-digit conversion limit
            # while matching SQLite's int64 positive (> last day -> None) and negative (<= -2^63 -> Held) behavior.
            n = -(1 << 63) if sign == "-" else (1 << 63)
        else:
            n = int(sign + digits)
    # C93: the month is judged before the day, and the note spells the day as given (text '15' stays '15'), so a
    # month that can't be read says the same thing in Python and SQLite.
    y, m = int(m_match.group(1)), int(m_match.group(2))
    # monthrange accepts years outside the range of datetime.date.
    if not dt.MINYEAR <= y <= dt.MAXYEAR or not 1 <= m <= 12:
        return _no_day(given, month)
    last = calendar.monthrange(y, m)[1]
    try:
        whole = int(n)
    except (TypeError, ValueError, OverflowError):
        return _no_day(given, month, month_read=True)
    fraction, n = not isinstance(n, int) and n != whole, whole
    if fraction:
        # C93 K05: 15.7 is no day; truncating it to the 15th answered a question nobody asked. The note leaves the
        # number out because SQLite and Python spell reals differently (0.9999999999999999 vs 9.99999999999999889e-01).
        return Held("a day number with a fraction is no day of %r" % (month,), "cannot judge")
    if n < 1:
        if n <= -(1 << 63):
            return Held("a negative day number out of range is not a day", "cannot judge")
        return Held("day %d of a month is not a day" % n, "cannot judge")
    return D(y, m, n) if n <= last else None


def share_out(amount, groups):
    if isinstance(amount, Held) or isinstance(groups, Held):
        return amount if isinstance(amount, Held) else groups
    keys = group_keys(groups)
    total = sum(groups[k] for k in keys)
    if not keys or total == 0:
        return {}
    sign, a = (-1 if amount < 0 else 1), abs(amount)
    got = [a * groups[k] // total for k in keys]
    left = a - sum(got)
    return _pile_map((k, sign * (v + (i < left))) for i, (k, v) in enumerate(zip(keys, got)))


def divided_by(a, b):
    """A rate. Dividing by zero can't be worked out, so it is held, never guessed; a held side stays held."""
    if isinstance(a, Held) or isinstance(b, Held):
        return a if isinstance(a, Held) else b
    if a is None or b is None:  # B35 null cents (Codex on BEAST): a missing side holds, as plus and minus do
        return Held("nothing on one side of divided by", "missing")
    return Held("divided by zero") if b == 0 else a / b


class _HeldType(type):
    """Independently exported Python programs each define their own Held."""
    def __instancecheck__(cls, value):
        return (super().__instancecheck__(value) or
                (cls is Held and getattr(type(value), '_derpish_held_v1', False) is True))


class Held(metaclass=_HeldType):
    """An answer that could not be worked out, kept with its note (spec: held, not guessed)."""

    _derpish_held_v1 = True

    def __init__(self, note, kind=None):
        self.note, self.kind = note, kind   # kind: one of rows/unsure.csv (missing, cannot judge, ...) when said

    @staticmethod
    def join(errors):
        """Join distinct diagnostics without parsing punctuation in user data."""
        errors = list(errors)
        by_note = {str(error.note): error for error in errors}
        kinds = {error.kind for error in errors}
        if len(by_note) == len(kinds) == 1:
            return next(iter(by_note.values()))
        # a gate hold (Waits, a kind of Held) stays one when joined; type() keeps compiled exports free of the name
        joined = next((type(e) for e in errors if type(e) is not Held), Held)
        return joined("; ".join(sorted(by_note)), kinds.pop() if len(kinds) == 1 else "cannot judge")

    def __eq__(self, other):
        return isinstance(other, Held) and other.note == self.note and other.kind == self.kind

    def __hash__(self):
        return hash((self.note, self.kind))   # equal holds hash alike, so once and put together can take them

    def __repr__(self):
        return "held%s: %s" % (" (%s)" % self.kind if self.kind else "", self.note)

    def __bool__(self):
        """A held answer is not a yes: keep, either and not treat it as no (policy: missing counts as no, PR 493),
        and the hold itself is still there to be read (the metal thread's finding, 2026-12-18)."""
        return False


class Waits(Held):
    """A hold from the program gate (rows/program-gate.csv): the program was not let run on these rows. Unlike a data
    hold, which a per-row test may count as no, it is never a no: an answer that leans on a program that waits, waits
    too (Antigravity review of PR 1202: keep and the count, every, any and first where words used to drop the row)."""


def _day(d, what):
    """A day to work on, or a hold saying which one is missing (date words used to raise on a missing day)."""
    if isinstance(d, Held):
        return d
    if d is None:
        return Held("no day to take the %s of" % what, "missing")
    if not isinstance(d, dt.date) or isinstance(d, dt.datetime):
        return Held("%r is not a day" % (d,), "cannot judge")
    return d



def days_after(d, n):
    """The day n days after d (gap speedrun G2, 2026-12-19); past the last day there is, it holds."""
    if type(n) is not int:
        return Held("days after needs a whole number of days", "cannot judge")
    try:
        return d + dt.timedelta(days=n)
    except (OverflowError, ValueError):
        return Held("no day %s days after %s" % (n, d), "cannot judge")


def _ends(xs, what, pick):
    if not xs:
        return Held("nothing to take the %s of" % what)
    errors = [Held("a missing one, so the %s is not known" % what, "missing")
              if x is None else x for x in xs if x is None or isinstance(x, Held)]
    if errors:
        return Held.join(errors)
    return pick(xs)


def smallest_of(xs):
    """The smallest in a list (G6). A hold or a missing one travels: then nobody knows which is smallest."""
    return _ends(list(xs), "smallest", min)


def largest_of(xs):
    """The largest in a list (G6), holding as smallest of does."""
    return _ends(list(xs), "largest", max)


def _count(n, word):
    """Keep int's truncation for finite counts and carry an unusable count as a hold."""
    if isinstance(n, Held):
        return n
    if n is None:
        return Held("no count for %s" % word, "missing")
    try:
        return int(n)
    except (TypeError, ValueError, OverflowError):
        return Held("%s cannot use %s as a count" % (word, n), "cannot judge")


def numbered_from(xs, n):
    if isinstance(xs, Held):
        return xs
    n = _count(n, "numbered from")
    return n if isinstance(n, Held) else [{"n": n + i, "item": x} for i, x in enumerate(xs)]


def from_place(xs, n):
    if isinstance(xs, Held):
        return xs
    place = _count(n, "from place")
    if isinstance(place, Held):
        return place
    return list(xs)[place - 1:] if place >= 1 else Held("place %s is before the first" % n, "cannot judge")


def first_n_of(xs, n):
    """The first n of a list (G6); a held count travels, and fewer than n gives what there is."""
    n = _count(n, "first n of")
    if isinstance(n, Held):
        return n
    return list(xs)[:max(0, n)]


def last_n_of(xs, n):
    """The last n of a list (G6)."""
    n = _count(n, "last n of")
    if isinstance(n, Held):
        return n
    return list(xs)[-n:] if n > 0 else []


def _round_mode():
    with open(os.path.join(HERE, "rows", "rounding.csv"), newline="", encoding="utf-8") as f:
        row, = csv.DictReader(f)
    if row != {"mode": "half away from zero"}:
        raise ValueError("unknown rounding policy")
    return row["mode"]


ROUND_MODE = _round_mode()


def _round_units(k, way):
    """Compare the exact remainder to half a unit, even beyond Decimal context precision."""
    if way == "down":
        return k.numerator // k.denominator
    if way == "up":
        return -((-k.numerator) // k.denominator)
    if way != "nearest" or ROUND_MODE != "half away from zero":
        raise ValueError("unknown rounding policy")
    units, rest = divmod(abs(k.numerator), k.denominator)
    units += 2 * rest >= k.denominator
    return -units if k < 0 else units


def _round_ratio(x):
    if isinstance(x, bool):
        raise TypeError("boolean is not a number")
    if isinstance(x, decimal.Decimal) and abs(x.as_tuple().exponent) > decimal.getcontext().Emax:
        raise ValueError("decimal outside numeric range")
    return fractions.Fraction(str(x) if isinstance(x, float) else x)


def _scaled_decimal(units, places):
    sign, digits, _ = decimal.Decimal(units).as_tuple()
    return decimal.Decimal((sign, digits, -places))


def rounded_to(x, places):
    return rounded_dir(x, places, "nearest")


def next_after(xs, x):
    """The one after x, going round (G9: taking turns). Not in the list: held, since nobody knows whose turn it is."""
    xs = list(xs)
    return xs[(xs.index(x) + 1) % len(xs)] if x in xs else Held("%s is not in the turn order" % (x,), "missing")


def every_nth(xs, n):
    """Every nth one (G9: every fourth time); places count from 1."""
    n = _count(n, "every nth")
    if isinstance(n, Held):
        return n
    return list(xs)[n - 1::n] if n > 0 else Held("every 0th is not a place", "cannot judge")


def as_it_was_at(versions, at):
    """What a thing held at a version or time (G7): the latest key not after it. Nothing is deleted, so undo is a read."""
    keys = held_last([k for k in versions if not isinstance(k, Held) and k <= at]) if not isinstance(at, Held) else []
    return versions[keys[-1]] if keys else (at if isinstance(at, Held) else Held("nothing as early as %s" % (at,), "missing"))


def up_to_n_tries(f, x, n):
    """f on x, again while held, at most n times (G9): the bound is said out loud, so it cannot loop."""
    n = _count(n, "up to n tries")
    if isinstance(n, Held):
        return n
    out = Held("tried 0 times", "cannot judge")
    for _ in range(max(0, n)):
        out = f(x)
        if not isinstance(out, Held):
            return out
    return out


def _held3(f, what):
    """A three-sided word that holds on a missing or held side, as _held2 does."""
    def g(a, b, c):
        for v in (a, b, c):
            if isinstance(v, Held):
                return v
            if v is None:
                return Held("nothing on one side of %s" % what, "missing")
        return f(a, b, c)
    return g


def then_(a, b):
    """Two acts in order (G4/R3): the second carries an after field naming the first, so the order is in the data and
    not only in list position, which models lost silently."""
    if isinstance(b, dict) and "act" in b:
        b = dict(b, after=a.get("what", a.get("act")) if isinstance(a, dict) else a)
    return [a, b]


def came_in_time(wait, days):
    """What a wait for row waited for, or held when it took longer than the wait allows (R3): a wait that runs out
    holds, never guesses. The host says how many days it took."""
    if isinstance(days, Held) or days is None:
        return days if isinstance(days, Held) else Held("no time given for %s" % wait.get("what"), "missing")
    if days <= wait.get("within", 0):
        return wait.get("what")
    return Held("%s did not come within %s days" % (wait.get("what"), wait.get("within")), "missing")


def rounded_dir(x, places, way):
    """x rounded down (toward the smaller number) or up, to so many places (R20: how many full strips; boxes needed)."""
    places = _count(places, "rounded to places" if way == "nearest" else "rounded %s to places" % way)
    if isinstance(places, Held):
        return places
    try:
        if not isinstance(x, fractions.Fraction) and not decimal.Decimal(str(x)).is_finite():
            return Held("rounding needs a finite value", "cannot judge")
        if abs(places) > decimal.getcontext().Emax:
            return Held("places outside decimal range", "cannot judge")
        scale = fractions.Fraction(10) ** places
        units = _round_units(_round_ratio(x) * scale, way)
        if isinstance(x, decimal.Decimal):
            return _scaled_decimal(units, places)
        out = units / scale
        if isinstance(x, fractions.Fraction):
            return out
        return int(out) if isinstance(x, int) or (places <= 0 and way != "nearest") else float(out)
    except (ArithmeticError, TypeError, ValueError):
        return Held("rounding outside numeric range", "cannot judge")


def multiple(x, n, way):
    """x rounded up or down to a whole number of n (R26: trays of 12); a step of 0 or less can't be judged."""
    try:
        if any(isinstance(v, (float, decimal.Decimal)) and not decimal.Decimal(str(v)).is_finite()
               for v in (x, n)):
            return Held("rounding needs a finite value and step", "cannot judge")
        try:
            nonpositive = n <= 0
        except TypeError:
            return Held("rounding needs a numeric step", "cannot judge")
        if nonpositive:
            return Held("no step of %s to round to" % n, "cannot judge")
        step = _round_ratio(n)
        whole = _round_units(_round_ratio(x) / step, way)
        out = whole * step
        if isinstance(n, fractions.Fraction) or isinstance(x, fractions.Fraction):
            return out
        if isinstance(n, decimal.Decimal) or isinstance(x, decimal.Decimal):
            places = max(0, -decimal.Decimal(str(n)).as_tuple().exponent)
            return _scaled_decimal(int(out * 10**places), places)
        return int(out) if out.denominator == 1 else float(out)
    except (ArithmeticError, TypeError, ValueError):
        return Held("rounding outside numeric range", "cannot judge")


def writer_sheet(short=False):
    """The words a writer is shown: all of them by default; with short=True, those rows/sheet.csv doesn't mark "more".
    Every word stays in the language and in programs. The short sheet is a trial (PR 613): cutting rare words held
    meaning under a lenient judge, but one strict-judge f6 sample collapsed on ordering asks, so it isn't the default."""
    more = {r["word"] for r in more_words()} if short else set()
    with open(os.path.join(HERE, "rows", "words.csv"), newline="") as f:
        return [r["word"] for r in csv.DictReader(f) if r["word"] not in more]


def more_words():
    """The words kept off the default writer sheet, with why (rows/sheet.csv)."""
    with open(os.path.join(HERE, "rows", "sheet.csv"), newline="") as f:
        return [r for r in csv.DictReader(f) if r["sheet"] == "more"]


def habits():
    """How to write Derpish, one line per habit (rows/habits.csv). Held-out asks, 2026-12-19: one sentence of writer
    guidance beat a new word for purpose; habits are tested the same way as words."""
    with open(os.path.join(HERE, "rows", "habits.csv"), newline="") as f:
        return list(csv.DictReader(f))


def who_can(rows, what):
    """Those of the rows who can do what (R31, held-out f3: skill was the worst-kept meaning). A row says what someone
    can do in its can field: one skill, a list, or skills split by ';' (a can() row is the plain way to write one).
    A row with no can field holds: nobody said, so leaving them out would be a guess."""
    out = []
    for row in rows:
        if isinstance(row, Held):
            return row
        has = row.get("can") if isinstance(row, dict) else None
        if has is None:
            return Held("who can: nobody said what %s can do" % (row.get("who", row) if isinstance(row, dict) else row), "missing")
        skills = has if isinstance(has, (list, tuple, set)) else [x.strip() for x in str(has).split(";")]
        if what in skills:
            out.append(row)
    return out


def local_time(day, clock, zone, offset=None):
    """The one instant a wall clock names (B35 fold, Codex on BEAST): day, clock "HH:MM" and zone give a UTC time.
    A time the clocks skip holds; when the clocks fall back and two instants fit, the offset (minutes east of UTC)
    picks one, and without it the ask holds with both readings; an offset that fits neither holds as a disagreement."""
    import zoneinfo
    try:
        tz = zoneinfo.ZoneInfo(str(zone))
    except (zoneinfo.ZoneInfoNotFoundError, ValueError):
        return Held("no time zone called %s" % (zone,), "cannot judge")
    try:
        h, m = (int(x) for x in str(clock).split(":"))
        wall = dt.datetime(day.year, day.month, day.day, h, m)
    except (ValueError, TypeError, AttributeError):
        return Held("%s on %s is not a clock time" % (clock, day), "cannot judge")
    fits = {}
    for fold in (0, 1):
        at = wall.replace(tzinfo=tz, fold=fold)
        utc = at.astimezone(dt.timezone.utc)
        if utc.astimezone(tz).replace(tzinfo=None) == wall:
            fits[int(at.utcoffset().total_seconds() // 60)] = utc
    where = "%s %s in %s" % (day, clock, zone)
    if not fits:
        return Held("%s never happens: the clocks skip it" % where, "missing")
    if offset not in (None, ""):
        offset = _count(offset, "local time offset")
        if isinstance(offset, Held):
            return offset
        return fits.get(offset, Held("%s is not at %s minutes from UTC" % (where, offset), "disagree"))
    if len(fits) > 1:
        return Held("%s happens twice (%s minutes from UTC): say which" % (where, " or ".join(str(k) for k in sorted(fits))), "readings")
    return next(iter(fits.values()))


def every_day_at(first, days, clock, zone):
    """The same wall-clock time on each of so many days (B35 recur): step the date, then read the clock in its zone each
    day, so a clock change never moves the booking. A day whose time is skipped or doubled holds, naming its date."""
    days = _count(days, "every day at")
    if isinstance(days, Held):
        return days
    return [local_time(first + dt.timedelta(days=i), clock, zone) for i in range(days)]


def day_each_month(n, first, last):
    """Day n of every month that touches first..last, the last day of a short month standing in (B35 anchor: whole
    months are worked out before the window is applied, so a one-day view of a booked day still shows it)."""
    day = _count(n, "day each month")
    if isinstance(day, Held):
        return day
    if not 1 <= day <= 31:
        return Held("there is no day %s of a month" % n, "cannot judge")
    out, y, m = [], first.year, first.month
    while (y, m) <= (last.year, last.month):
        d = dt.date(y, m, min(day, calendar.monthrange(y, m)[1]))
        if first <= d <= last:
            out.append(d)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def median_of(xs):
    """The middle value (f6: median per supplier was lost); holds on an empty list or a hold inside, like smallest of."""
    xs = list(xs)
    if not xs:
        return Held("no middle of nothing", "missing")
    bad = next((x for x in xs if isinstance(x, Held) or x is None), False)
    if bad is not False:
        return bad if isinstance(bad, Held) else Held("a missing value in the list", "missing")
    xs, k = sorted(xs), len(xs) // 2
    return xs[k] if len(xs) % 2 else divided_by(xs[k - 1] + xs[k], 2)


def is_allowed(who, act):
    """Whether who may do act (R35, held-out f4: "only the duty manager may change it" was the biggest loss). An act
    with no only field is anyone's; one with only names who may (one or a list)."""
    if isinstance(act, Held):
        return act
    only = act.get("only") if isinstance(act, dict) else None
    if only is None:
        return True
    return who in (only if isinstance(only, (list, tuple, set)) else [only])


def match_by(xs, ys, key):
    """Each row of xs beside the row of ys with the same key (R36: gate tickets against the release list by bill of
    lading). No partner holds as missing and two partners hold as readings, in place, so nothing drops silently."""
    out = []
    for x in xs:
        if isinstance(x, Held):
            out.append(x)
            continue
        k = x.get(key)
        same = [y for y in ys if isinstance(y, dict) and y.get(key) == k]
        right = same[0] if len(same) == 1 else Held("nothing in the other list with %s %s" % (key, k), "missing") \
            if not same else Held("%d in the other list with %s %s" % (len(same), key, k), "readings")
        out.append({"key": k, "this": x, "that": right})
    return out


def match_all_by(xs, ys, key):
    """match by that keeps every row of both lists (f6: "retain unmatched recordings", "even if one file is missing"):
    a row with no partner gets None beside it, which the ask said is fine. Two partners still hold as readings."""
    out, used = [], set()
    for x in xs:
        if isinstance(x, Held):
            out.append(x)
            continue
        k = x.get(key)
        same = [i for i, y in enumerate(ys) if isinstance(y, dict) and y.get(key) == k]
        used.update(same)
        right = ys[same[0]] if len(same) == 1 else None if not same else Held("%d in the other list with %s %s" % (len(same), key, k), "readings")
        out.append({"key": k, "this": x, "that": right})
    for i, y in enumerate(ys):
        if i not in used and isinstance(y, dict):
            out.append({"key": y.get(key), "this": None, "that": y})
    return out


def compare(a, b):
    """Two values side by side with the change from the first to the second (f6: before/after and A-versus-B asks were
    written as two numbers and a missing: line). Change holds when a side is held, blank or not a number."""
    if isinstance(a, Held) or isinstance(b, Held):
        change = a if isinstance(a, Held) else b
    elif a is None or b is None:
        change = Held("nothing on one side to compare", "missing")
    elif isinstance(a, bool) or isinstance(b, bool) or not all(isinstance(v, __import__('numbers').Number) for v in (a, b)):
        change = Held("these are not numbers, so only side by side", "cannot judge")
    elif any(isinstance(v, decimal.Decimal) and not v.is_finite() for v in (a, b)):
        change = Held("not a number", "cannot judge")
    elif isinstance(a, decimal.Decimal) and isinstance(b, decimal.Decimal) and a == b:
        # Equal readings can have a scale below Etiny. Subtraction would signal Clamped.
        change = decimal.Decimal(0)
    else:
        change = b - a
    return {"this": a, "that": b, "change": change}


def split_at(xs, moment, at):
    """Rows put into two piles, before a moment and from it on (f6: "before and after switching to synthetic towlines").
    A row whose own moment is held or blank holds in place, in a pile of its own, so nothing drops silently."""
    out = {"before": [], "from then on": []}
    for x in xs:
        m = moment(x)
        if isinstance(m, Held) or m is None or isinstance(at, Held) or at is None:
            out.setdefault("held", []).append(m if isinstance(m, Held) else at if isinstance(at, Held) else Held("no moment for this row", "missing"))
        else:
            out["before" if m < at else "from then on"].append(x)
    return out


def set_aside(xs, test):
    """Rows the test picks are set apart from the rest, before any other rule sees them (f6: "keep fuel boats on their
    own even if they fit"). The exception is a step of its own, so it wins over what comes after."""
    out = {"set aside": [], "rest": []}
    for x in xs:
        out["set aside" if test(x) is True else "rest"].append(x)
    return out


def first_where(xs, test):
    """The first row in order that the test says yes to (f6: "the first time the bird comes within six metres"); held as
    missing when none does."""
    for x in xs:
        if test(x) is True:
            return x
    return Held("nothing passes the test", "missing")


def pair_up(xs, ok, limit=20000):
    """Pairs, in input order where it can, that ok says yes to (ok sees the pair as a two-item list); one left alone
    when the count is odd. Held when no pairing fits, or when the search passes its bound (R23: never force one)."""
    xs, tries = list(xs), [0]
    def go(rest):
        tries[0] += 1
        if tries[0] > limit:
            raise OverflowError
        if len(rest) <= 1:
            return [rest] if rest else []
        a = rest[0]
        for j in range(1, len(rest)):
            if ok([a, rest[j]]) is True:
                tail = go(rest[1:j] + rest[j + 1:])
                if tail is not None:
                    return [[a, rest[j]]] + tail
        if len(rest) % 2 == 1:  # a works alone, once, only when the count is odd
            tail = go(rest[1:]) if len(rest) > 1 else []
            if tail is not None and all(len(p) == 2 for p in tail):
                return [[a]] + tail
        return None
    try:
        got = go(xs)
    except OverflowError:
        return Held("too many ways to pair %d to try them all" % len(xs), "cannot judge")
    return got if got is not None else Held("no pairing fits the rule", "cannot judge")

def _held2(f, what):
    """A two-sided word that holds when a side is missing or held, instead of raising (so both / any of can follow
    their own rule: a known no or yes still decides; the metal thread's finding, 2026-12-18).

    B35 seats free (rule 0, cloud's ruling 2026-12-27): arithmetic on text or a list holds as "not a number: <value>"
    instead of raising or joining ("1" plus "2" is not "12"); plus still joins two lists. The order words hold text against a number the same way;
    text against text still orders. rows/targets.csv's 'sql reason' rows say the same for SQL (test_b35_not_a_number)."""
    arithmetic = what in ("plus", "minus", "times", "distance between")
    ordering = what in ("at least", "more than", "less than", "smaller of", "larger of",
                        "is before", "earlier of", "later of")
    texts = (str, bytes, bytearray)

    def g(r, a, b):
        for x in (a, b):
            if isinstance(x, Held):
                return x
            if x is None:
                return Held("nothing on one side of %s" % what, "missing")
        if arithmetic or ordering:
            odd = [x for x in (a, b) if isinstance(x, texts + (list, tuple, dict, set, frozenset))]
            # plus still joins two piles of one kind (groovy's "main routes plus to the room"); text never joins.
            piles = what == "plus" and isinstance(a, (list, tuple)) and type(a) is type(b)
            if odd and not piles and (arithmetic or not (isinstance(a, texts) and type(a) is type(b))):
                shown = "0x" + odd[0].hex().upper() if isinstance(odd[0], (bytes, bytearray)) else odd[0]
                return Held("not a number: %s" % (shown,), "cannot judge")
            try:
                return f(a, b)
            except TypeError:  # any other pair Python can't add or order (a date against a count): never raise
                bad = [x for x in (a, b) if isinstance(x, bool) or not isinstance(x, (int, float, complex, decimal.Decimal, fractions.Fraction))]
                return Held("not a number: %s" % ((bad or [a])[0],), "cannot judge")
        return f(a, b)
    return g


def _both(a, b):
    if (a is False or (not isinstance(a, Held) and not a)) or (b is False or (not isinstance(b, Held) and not b)):
        return False
    if isinstance(a, Held) and isinstance(b, Held):
        return Held.join([a, b])
    return a if isinstance(a, Held) else b if isinstance(b, Held) else True


def _any_of(a, b):
    if (a and not isinstance(a, Held)) or (b and not isinstance(b, Held)):
        return True
    return a if isinstance(a, Held) else b if isinstance(b, Held) else False


def unsure_kinds():
    with open(os.path.join(ROWS, "unsure.csv"), encoding="utf-8") as source:
        return [r["kind"] for r in csv.DictReader(source)]


def unsure_as(kind, note):
    """Uncertainty said out loud, as a core idea (Will, 2026-12-17: agents need the full ability to turn uncertainty
    into concepts they can pass on). The kind is one of rows/unsure.csv, so every agent means the same thing by it."""
    if kind not in unsure_kinds():
        raise ValueError("%r is not a kind of unsure (rows/unsure.csv: %s)" % (kind, ", ".join(unsure_kinds())))
    if isinstance(note, list) and all(isinstance(part, str) for part in note):
        note = "".join(note)
    return Held(note, kind)


def your_way(intent, x):
    """A step said as what is wanted, not how (Will, 2026-12-17: workflow rows clarify the person's intent, they are
    not commands; nobody tells a picture model how pictures work). The rows stop here and hand over, held with the
    intent, until an agent's own skill fills it in and says what it did."""
    return Held("your way: %s" % intent, "cannot judge")


def field_spelling(names, name):
    if name not in names and isinstance(name, str):
        for actual in names:
            if isinstance(actual, str) and actual.casefold() == name.casefold():
                return Held("field %r is spelled %r in the source" % (name, actual), "cannot judge")
    return None


def _field(x, name):
    if isinstance(x, Held):  # B35 parcel: a held row passes through with its own reason and kind, as other words do
        return x
    if name not in x:
        mismatch = field_spelling(x, name)
        if mismatch is not None:
            return mismatch
        raise KeyError("no %r in this row" % name)
    return x[name]


def id_gate(x, mode):
    """Apply a declared '<field> id' rule (rows/identity.csv): 'trim' strips edge str.isspace characters first;
    then any remaining edge whitespace or any Unicode Cf/Cc character (including NUL, inner CR/LF/tab) is Held.
    Non-text values pass unchanged."""
    if isinstance(x, Held) or not isinstance(x, str):
        return x
    if mode == "trim":
        x = x.strip()
    elif mode != "as written":
        return Held("unknown id rule %r" % (mode,), "cannot judge")
    if x != x.strip() or any(unicodedata.category(c) in ("Cf", "Cc") for c in x):
        return Held("invisible or padded characters in id", "cannot judge")
    return x


def _field_op(r, x, n):
    v = _field(x, n)
    if r is not None and isinstance(n, str):
        row = r.T.ctx(n + " id", r.scope)
        if row is not None:
            return id_gate(v, str(ctx_value(row)))
    return v


def same_value(a, b):
    """Hold a Python equality that depends on treating a flag as an integer ID."""
    if isinstance(a, Held):
        return a
    if isinstance(b, Held):
        return b
    if a != b:
        return False

    def collision(x, y, path):
        if {type(x), type(y)} == {bool, int}:
            return Held("%s compares a yes/no flag with a whole number" % path, "cannot judge")
        if isinstance(x, collections.abc.Mapping) and isinstance(y, collections.abc.Mapping):
            # Equal maps may also have distinct keys (a pile keyed by True vs 1).
            keys = _pile_map((key, key) for key in y) if getattr(y, "_typed_groups", False) else {key: key for key in y}
            for key in x:
                problem = collision(key, keys[key], "%s key %r" % (path, key))
                if problem is not None:
                    return problem
                problem = collision(x[key], y[key], "%s.%s" % (path, key))
                if problem is not None:
                    return problem
        elif isinstance(x, (list, tuple)) and isinstance(y, (list, tuple)):
            for index, (left, right) in enumerate(zip(x, y)):
                problem = collision(left, right, "%s[%d]" % (path, index))
                if problem is not None:
                    return problem
        return None

    problem = collision(a, b, "value")
    return True if problem is None else problem


def ending_of(t):
    if isinstance(t, Held):
        return t
    if not isinstance(t, str):
        return Held("file name must be text", "cannot judge")
    if any(ord(c) < 32 or ord(c) == 127 for c in t):
        return Held("control character in file name")
    return t.rsplit(".", 1)[1].lower() if "." in t else ""


def one_of_values(value, choices):
    """An exact match settles membership. Otherwise retain an ambiguous match."""
    if isinstance(value, Held):
        return value
    if isinstance(choices, Held):
        return choices
    if isinstance(choices, str):
        return value in choices
    pending = False
    for choice in choices:
        if isinstance(choice, Held):
            continue
        match = same_value(value, choice)
        if match is True:
            return True
        if isinstance(match, Held):
            pending = match
    return pending


def whole_field(x, name):
    """Hold missing or non-whole fields before summing. Show blobs as SQLite literals.
    The symmetric integer bounds allow a later negation without overflow."""
    if isinstance(x, Held):
        return x
    if isinstance(x, dict) and name not in x:
        mismatch = field_spelling(x, name)
        if mismatch is not None:
            return mismatch
    if not isinstance(x, dict) or name not in x or x[name] is None:
        return Held("%s is blank" % name, "missing")
    v = x[name]
    if isinstance(v, Held):
        return v
    if type(v) is not int or abs(v) >= 2 ** 63:
        shown = "X'%s'" % v.hex().upper() if type(v) is bytes else repr(v)
        return Held("%s %s is not a whole number" % (name, shown), "cannot judge")
    return v


def is_empty(t):
    """Whether text is blank or missing: None and whitespace-only text are empty, a Held value travels
    (matching rows/lowering.csv C53), and non-text inputs (0, 1, yes/no, ...) hold consistently with their value
    instead of silently dropping 0 while raising AttributeError on 1 (B35 sparse retention)."""
    if isinstance(t, Held):
        return t
    if t is None:
        return True
    if not isinstance(t, str):
        return Held("%r is not text" % (t,), "cannot judge")
    return not t.strip()


class _CountedType(type):
    """A partial total may come from a separately exported Python program."""
    def __instancecheck__(cls, value):
        return (super().__instancecheck__(value) or
                (cls is Counted and getattr(type(value), '_derpish_counted_v1', False) is True))


class Counted(dict, metaclass=_CountedType):
    """A partial result. Complete results keep their original scalar shape."""

    _derpish_counted_v1 = True

    # Preserve the two-key public result while distinguishing a real zero from
    # the additive identity of a pile containing only missing members.
    empty = False


def counted_total(xs, average=False):
    if isinstance(xs, Held):
        return xs
    if xs is None:
        return Held("nothing to total", "missing")
    present = missing = 0

    def values():
        nonlocal present, missing
        for x in xs:
            if isinstance(x, Counted):
                missing += x["held"]
                if x.empty:
                    continue
                x = x["value"]
                if isinstance(x, Held):
                    continue
            if isinstance(x, Held) or x is None:
                missing += 1
            else:
                present += 1
                yield x

    total = sum(values())
    value = divided_by(total, present) if average else total
    if not missing:
        return value
    result = Counted(value=value, held=missing)
    result.empty = not present
    return result


def total_of(groups):
    return counted_total(groups if groups is None or isinstance(groups, Held) else [groups[k] for k in group_keys(groups)])


def add_up_each(groups, read):
    if isinstance(groups, Held) or groups is None:
        return counted_total(groups)

    def members(rows):
        for row in rows:
            yield row if row is None or isinstance(row, Held) else read(row)

    return _pile_map((key, counted_total(rows if rows is None or isinstance(rows, Held) else members(rows)))
                     for key in group_keys(groups) for rows in [groups[key]])


def divide_each(totals, sizes):
    for side in (totals, sizes):
        if isinstance(side, Held):
            return side
    if totals is None or sizes is None:
        return Held("nothing on one side of divide each", "missing")
    # The site program validates the same sample for both sums. Count that sample once.
    def ratio(key, total):
        if key not in sizes:
            return Held("no %s to divide by" % (key,))
        size = sizes[key]
        if isinstance(total, Counted) or isinstance(size, Counted):
            if not (isinstance(total, Counted) and isinstance(size, Counted) and total["held"] == size["held"]):
                return Held("different missing counts in divide each", "cannot judge")
            return Counted(value=divided_by(total["value"], size["value"]), held=total["held"])
        return divided_by(total, size)

    return _pile_map((key, ratio(key, total)) for key in group_keys(totals) for total in [totals[key]])


def add_up(xs):
    """Number issues in list order. Signed ledger entries may cancel exactly."""
    if isinstance(xs, Held):
        return xs
    if xs is None:
        return Held("nothing to add up", "missing")
    total, overflow, errors = 0, None, []
    infinity = float("inf")
    for line, x in enumerate(xs, 1):
        label = "line %d: " % line
        if isinstance(x, Held):
            errors.append(type(x)(label + str(_with_hold_note(x).note), x.kind))
        elif x is None:
            errors.append(Held(label + "a missing value in add up", "missing"))
        elif type(x) not in (int, float):
            errors.append(Held(label + "not a number", "cannot judge"))
        elif type(x) is int and not -2**63 <= x < 2**63:
            errors.append(Held(label + "add up outside 64-bit integer range", "cannot judge"))
        elif not -infinity < x < infinity:
            errors.append(Held(label + "not a finite number", "cannot judge"))
        else:
            previous = total
            total += x
            if type(total) is int and not -2**63 <= total < 2**63:
                if overflow is None:
                    overflow = Held(label + "add up outside 64-bit integer range", "cannot judge")
            elif not -infinity < total < infinity:
                if overflow is None or type(previous) is int:
                    overflow = Held(label + "add up outside finite range", "cannot judge")
            else:
                overflow = None
    return Held.join(errors) if errors else overflow if overflow is not None else total


def _checked_date(text, form):
    """Carry invalid ISO input as a hold through program evaluation."""
    if isinstance(text, Held):
        return text
    try:
        return read_date(text, form)
    except (TypeError, ValueError, AttributeError):
        if form != "iso":
            raise
        return Held("%r is not a day written %s" % (text, form), "cannot judge")


def _checked_cents(text):
    """Carry invalid money input as a hold through program evaluation."""
    if isinstance(text, Held):
        return text
    try:
        return read_cents(text)
    except (TypeError, ValueError, AttributeError):
        return Held("%r is not an amount" % (text,), "cannot judge")


class _TypedGroups(collections.abc.Mapping):
    """Retain raw keys on iteration even when ordinary dict equality would merge them."""
    # Standalone Python exports define their own class in each namespace.
    _typed_groups = True

    def __init__(self, pairs):
        self.data = {(type(k), k): v for k, v in pairs}

    def __iter__(self):
        return (k for _, k in self.data)

    def __len__(self):
        return len(self.data)

    def __getitem__(self, key):
        return self.data[type(key), key]

    def __eq__(self, other):
        return hasattr(other, "items") and self.data == {(type(k), k): v for k, v in other.items()}


def _pile_map(pairs):
    pairs = list(pairs)
    # Even a single numeric key must reject a differently typed lookup.
    return dict(pairs) if all(type(k) is str for k, _ in pairs) else _TypedGroups(pairs)


def _groups(xs, key):
    out = {}
    for x in xs:
        k = key(x)
        out.setdefault((type(k), k), []).append(x)
    return _pile_map((k, out[type(k), k]) for k in group_keys(k for _, k in out))


def group_keys(xs):
    """Order group and direct-map keys with SQLite's scalar class order (None, numbers, text, bytes), then dates/datetimes/tuples,
    retaining distinct types (e.g. 1 before '1'), numeric order within numbers, Unicode code-point order within text,
    and held keys last in first-seen input order (B35)."""
    dec_type = __import__("decimal").Decimal
    frac_type = __import__("fractions").Fraction

    class _Num:
        __slots__ = ("v",)

        def __init__(self, v):
            self.v = v

        def __eq__(self, other):
            return self.v == other.v

        def __lt__(self, other):
            a, b = self.v, other.v
            try:
                return a < b
            except TypeError:
                # Only finite Decimal vs Fraction hits here in Python 3.
                dec, frac, flip = (a, b, False) if isinstance(a, dec_type) else (b, a, True)
                if dec == 0:
                    res = 0 < frac
                elif dec.is_signed() != (frac < 0):
                    res = dec.is_signed()
                elif abs(dec.as_tuple().exponent) <= 1000:
                    res = frac_type(dec) < frac
                else:
                    neg = dec.is_signed()
                    f_ord = (abs(frac.numerator).bit_length() - frac.denominator.bit_length()) * 30103 // 100000
                    d_ord = dec.adjusted()
                    res = (d_ord > f_ord) if neg else (d_ord < f_ord)
                return (not res) if flip else res

    def rank(k):
        if k is None:
            return (0,)
        if isinstance(k, float):
            if k != k:
                return (1, 2, 0)
            if k == float("-inf"):
                return (1, -1, 0)
            if k == float("inf"):
                return (1, 1, 0)
            return (1, 0, _Num(k))
        if isinstance(k, dec_type):
            if k.is_nan():
                return (1, 2, 0)
            if k.is_infinite():
                return (1, -1 if k.is_signed() else 1, 0)
            return (1, 0, _Num(k))
        if isinstance(k, (int, frac_type)):
            return (1, 0, _Num(k))
        if isinstance(k, str):
            return (2, k)
        if isinstance(k, (bytes, bytearray)):
            return (3, bytes(k))
        if isinstance(k, dt.datetime):
            aware = 0 if (k.tzinfo is None or k.tzinfo.utcoffset(k) is None) else 1
            return (5, aware, k)
        if isinstance(k, dt.date):
            return (4, k)
        if isinstance(k, tuple):
            return (6, tuple(rank(e) for e in k))
        if isinstance(k, Held):
            return (9,)
        return (7, type(k).__qualname__, k)

    items = list(xs)
    return (sorted([k for k in items if not isinstance(k, Held)], key=rank)
            + [k for k in items if isinstance(k, Held)])


def held_last(xs, key=None):
    """Sorted, with every held value (or held sort key) after every other value, holds kept in input order: the metal
    contract (break-it round, 2026-12-18), where sorting a mix of texts and a hold used to raise."""
    key = key or (lambda x: x)
    ks = [(x, key(x)) for x in xs]
    return ([x for x, k in sorted([p for p in ks if not isinstance(p[1], Held)], key=lambda p: p[1])]
            + [x for x, k in ks if isinstance(k, Held)])


def day_before(d):
    """The day before, or a hold: a missing day, or nothing before the first day the calendar has (0001-01-01)."""
    if d is None or isinstance(d, Held):
        return d if isinstance(d, Held) else Held("no day to take the day before of", "missing")
    if d == dt.date.min:
        return Held("no day before the first day", "cannot judge")
    return d - dt.timedelta(days=1)


def _sort(xs):
    return group_keys({(type(x), x): x for x in xs}.values())


def _list_holds(*lists):
    """Collect holds at the level the operation consumes, including a held list."""
    errors = [item for xs in lists for item in ([xs] if isinstance(xs, Held) else xs)
              if isinstance(item, Held)]
    return Held.join(errors) if errors else None


def put_together(xss):
    error = _list_holds(xss)
    # A held list prevents the union. Held elements of a known list stay in the union.
    return error if error is not None else _sort(x for xs in xss for x in xs)


def _with_hold_note(value):
    if isinstance(value, Held) and value.note is None:
        return type(value)("held, no reason given", value.kind)
    return value


def every_where(xs, predicate):
    """Visit every row so an earlier no cannot hide a later hold."""
    if isinstance(xs, Held):
        return _with_hold_note(xs)
    if not isinstance(xs, list):
        return False
    results = [_with_hold_note(x if isinstance(x, Held) else predicate(x)) for x in xs]
    error = _list_holds(results)
    return error if error is not None else all(results)


def keep_where(xs, predicate):
    """The items a test says yes to. An item whose test is held holds the whole answer, with every reason joined, the
    same way every where does: dropping it as a no gave totals that all three engines agreed on and that were wrong
    (BR1 gA1, gap Q10, 12-30; rows/held-policy.csv: never count a hold as false). Held items reach the test as before."""
    if isinstance(xs, Held):
        return _with_hold_note(xs)
    kept, holds = [], []
    for x in xs:
        v = predicate(x)
        if isinstance(v, Held):
            holds.append(_with_hold_note(v))
        elif v:
            kept.append(x)
    return Held.join(holds) if holds else kept


def count_where(xs, predicate):
    kept = keep_where(xs, predicate)
    return kept if isinstance(kept, Held) else len(kept)


def any_where(xs, predicate):
    kept = keep_where(xs, predicate)
    return kept if isinstance(kept, Held) else len(kept) >= 1


def list_count(xs):
    error = _list_holds(xs)
    return error if error is not None else len(xs)


def not_in(xs, ys):
    error = _list_holds(xs, ys)
    return error if error is not None else [x for x in xs if x not in ys]


def out_of(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return Held("out of needs numbers, not flags", "cannot judge")
    if b == 0:
        return Held("out of nothing", "cannot judge")
    return fractions.Fraction(a) / fractions.Fraction(b)


OPS = {
    "field": _field_op,
    "whole_field": lambda r, x, n: whole_field(x, n),
    "read_date": lambda r, t, f: _checked_date(t, f),
    "read_cents": lambda r, t: _checked_cents(t),
    "day_before": lambda r, d: day_before(d),
    "later_of": _held2(lambda a, b: max(a, b), "later of"),
    "earlier_of": _held2(lambda a, b: min(a, b), "earlier of"),
    "days_from": _held2(days_from, "days from"),
    "month_of": lambda r, d: month_of(d),
    "week_of": lambda r, d: week_of(d),
    "quarter_of": lambda r, d: quarter_of(d),
    "year_of": lambda r, d: year_of(d),
    "day_of_month": lambda r, m, n: day_of_month(m, n),
    "each": lambda r, xs, p: [r.one(p, x) for x in xs],
    "keep": lambda r, xs, p: keep_where(xs, lambda x: r.one(p, x)),
    "put_together": lambda r, xss: put_together(xss),
    "once": lambda r, xs: _sort(xs),
    "count": lambda r, xs: list_count(xs),
    "group": lambda r, xs, p: _groups(xs, lambda x: r.one(p, x)),
    "count_each": lambda r, g: _pile_map((k, len(v)) for k in group_keys(g) for v in [g[k]]),
    "keys_of": lambda r, g: group_keys(g),
    # core building blocks (Will, 2026-12-17: core is feature complete; High only makes it shorter)
    "each_pile": lambda r, g, p: _pile_map((k, r.one(p, v)) for k in group_keys(g) for v in [g[k]]),
    "values_of": lambda r, g: [g[k] for k in group_keys(g)],
    "add_up": lambda r, xs: add_up(xs),
    "in_order_of": lambda r, xs, p: held_last(xs, lambda x: r.one(p, x)),
    "first_of": lambda r, xs: xs if isinstance(xs, Held) else xs[0] if xs else Held("nothing to take the first of"),
    "last_of": lambda r, xs: xs if isinstance(xs, Held) else xs[-1] if xs else Held("nothing to take the last of"),
    # High shortcuts for the Hearth model (2026-12-19): each is a run of core words, said shorter (tiers.csv "said in core")
    "nearest_of": lambda r, xs, p: held_last(xs, lambda x: r.one(p, x))[0] if xs else Held("nothing to take the nearest of"),
    "oldest_of": lambda r, xs, p: held_last(xs, lambda x: r.one(p, x))[0] if xs else Held("nothing to take the oldest of"),
    "count_where": lambda r, xs, p: count_where(xs, lambda x: r.one(p, x)),
    "any_where": lambda r, xs, p: any_where(xs, lambda x: r.one(p, x)),
    "every_where": lambda r, xs, p: every_where(xs, lambda x: r.one(p, x)),
    "share_where": lambda r, xs, p: xs if isinstance(xs, Held) else Held("out of nothing", "cannot judge") if not xs else (lambda k: k if isinstance(k, Held) else fractions.Fraction(len(k), len(xs)))(keep_where(xs, lambda x: r.one(p, x))),
    "average_of": lambda r, xs: counted_total(xs, average=True),
    "count_different": lambda r, xs: len({(type(x), x) for x in xs}),
    # Gap speedrun core words (PR 613, 2026-12-19)
    "more_than": _held2(lambda a, b: a > b, "more than"),
    "less_than": _held2(lambda a, b: a < b, "less than"),
    "days_between": _held2(lambda a, b: (b - a).days, "days between"),
    "days_after": _held2(days_after, "days after"),
    "smallest_of": lambda r, xs: smallest_of(xs),
    "largest_of": lambda r, xs: largest_of(xs),
    "first_n_of": lambda r, xs, n: first_n_of(xs, n),
    "last_n_of": lambda r, xs, n: last_n_of(xs, n),
    "rounded_to": _held2(rounded_to, "rounded to places"),
    "is_within": lambda r, a, b, t: _held3(lambda a, b, t: abs(a - b) <= t, "is within")(a, b, t),
    "next_after": lambda r, xs, x: next_after(xs, x),
    "every_nth": lambda r, xs, n: every_nth(xs, n),
    "as_it_was_at": lambda r, v, at: as_it_was_at(v, at),
    "up_to_n_tries": lambda r, p, x, n: up_to_n_tries(lambda v: r.one(p, v), x, n),
    # Acts are rows (G1/G3/G4/G13): saying what to do is data; doing it, and stamping who and when, is the host's job
    "hand_to": lambda r, who, what: {"act": "hand to", "who": who, "what": what},
    "ask": lambda r, who, what: {"act": "ask", "who": who, "what": what},
    "tell": lambda r, who, what: {"act": "tell", "who": who, "what": what},
    "remind": lambda r, who, what, when: {"act": "remind", "who": who, "what": what, "when": when},
    "wait_for": lambda r, what, days: {"act": "wait for", "what": what, "within": days},
    "then": lambda r, a, b: then_(a, b),
    "by": lambda r, act, t: dict(act, by=t),
    "because": lambda r, act, why: dict(act, why=why),
    "do_": lambda r, what: {"act": "do", "what": what},
    "message": lambda r, who, what, how: {"act": "message", "who": who, "what": what, "how": how},
    "days_after_within": lambda r, a, b, n: _held3(lambda a, b, n: 0 <= (a - b).days <= n, "days after within")(a, b, n),
    "not_in": lambda r, xs, ys: not_in(xs, ys),
    "rounded_down_to": _held2(lambda x, p: rounded_dir(x, p, "down"), "rounded down to places"),
    "rounded_up_to": _held2(lambda x, p: rounded_dir(x, p, "up"), "rounded up to places"),
    "rounded_up_to_multiple": _held2(lambda x, n: multiple(x, n, "up"), "rounded up to nearest"),
    "rounded_down_to_multiple": _held2(lambda x, n: multiple(x, n, "down"), "rounded down to nearest"),
    "rounded_to_multiple": _held2(lambda x, n: multiple(x, n, "nearest"), "rounded to nearest"),
    "according_to": lambda r, v, src: {"value": v, "source": src},
    "can": lambda r, who, what: {"who": who, "can": what},
    "who_can": lambda r, xs, what: who_can(xs, what),
    "local_time": lambda r, day, clock, zone, off: local_time(day, clock, zone, off),
    "every_day_at": lambda r, first, n, clock, zone: every_day_at(first, n, clock, zone),
    "day_each_month": lambda r, n, first, last: day_each_month(n, first, last),
    "is_whole_number": lambda r, x: type(x) is int,
    "allowed_only_for": lambda r, act, who: dict(act, only=who),
    "is_allowed": lambda r, who, act: is_allowed(who, act),
    "match_by": lambda r, xs, ys, key: match_by(xs, ys, key),
    "numbered_from": lambda r, xs, n: numbered_from(xs, n),
    "from_place": lambda r, xs, n: from_place(xs, n),
    "length_of": lambda r, t: t if isinstance(t, Held) else Held("no text to measure", "missing") if t is None else len(str(t)),
    "lines_of": lambda r, t: t if isinstance(t, Held) else Held("no text to split", "missing") if t is None else str(t).splitlines(),
    "median_of": lambda r, xs: median_of(xs),
    "match_all_by": lambda r, xs, ys, key: match_all_by(xs, ys, key),
    "compare": lambda r, a, b: compare(a, b),
    "split_at": lambda r, xs, p, at: split_at(xs, lambda x: r.one(p, x), at),
    "set_aside": lambda r, xs, p: set_aside(xs, lambda x: r.one(p, x)),
    "first_where": lambda r, xs, p: first_where(xs, lambda x: r.one(p, x)),
    "is_between": lambda r, x, lo, hi: _held3(lambda x, lo, hi: lo <= x <= hi, "is between")(x, lo, hi),
    "distance_between": _held2(lambda a, b: abs(a - b), "distance between"),
    "hours_between": _held2(lambda a, b: fractions.Fraction(int((b - a).total_seconds()), 3600), "hours between"),
    "pair_up": lambda r, xs, p: pair_up(xs, lambda pr: r.one(p, pr)),
    "lasting": lambda r, act, how: dict(act, lasts=how),
    "ahead_of": lambda r, act, ev, lead: dict(act, before=ev, lead=lead),
    "undo": lambda r, act: {"act": "undo", "what": act},
    "together": lambda r, a, b: {"act": "together", "what": [a, b]},
    "until": lambda r, when, what: {"act": "until", "when": when, "what": what},
    "came_in_time": lambda r, w, d: came_in_time(w, d),
    "every": lambda r, when, what: {"act": "every", "when": when, "what": what},
    "when": lambda r, when, what: {"act": "when", "when": when, "what": what},
    "count_by": lambda r, xs, p: _pile_map((k, len(v)) for k, v in _groups(xs, lambda x: r.one(p, x)).items()),
    "newest_of": lambda r, xs, p: held_last(xs, lambda x: r.one(p, x))[-1] if xs else Held("nothing to take the newest of"),
    # trying things is a branch point said exactly: what is tried, on what, and what counts as how it went
    "try_each": lambda r, options, x, judge: {o: (lambda got: {"result": got, "how it went": got if isinstance(got, Held) else r.one(judge, got)})(r.one(o, x)) for o in options},
    "unsure_as": lambda r, kind, note: unsure_as(kind, note),
    "your_way": lambda r, intent, x: your_way(intent, x),
    "is_one_of": lambda r, x, xs: one_of_values(x, xs),
    "is_empty": lambda r, t: is_empty(t),
    "is_same": lambda r, a, b: same_value(a, b),
    "not_": lambda r, a: a if isinstance(a, Held) else not a,   # a held answer travels; plain missing still counts as no
    "always": lambda r, x: True,
    "plus": _held2(lambda a, b: a + b, "plus"),
    "minus": _held2(lambda a, b: a - b, "minus"),
    "times": _held2(lambda a, b: a * b, "times"),
    "smaller_of": _held2(lambda a, b: min(a, b), "smaller of"),
    "larger_of": _held2(lambda a, b: max(a, b), "larger of"),
    "both": lambda r, a, b: _both(a, b),
    "any_of": lambda r, a, b: _any_of(a, b),
    "out_of": _held2(out_of, "out of"),
    "look_up": lambda r, g, k: g[k] if isinstance(g, collections.abc.Mapping) and k in g else Held("nothing kept under %r" % (k,), "missing"),
    "at_least": _held2(lambda a, b: a >= b, "at least"),
    "with_": lambda r, x, k, v: dict(x, **{k: v}),
    "new_row": lambda r, k, v: {k: v},
    "total_of": lambda r, g: total_of(g),
    "divided_by": lambda r, a, b: divided_by(a, b),
    "add_up_each": lambda r, g, p: add_up_each(g, lambda x: r.one(p, x)),
    "divide_each": lambda r, a, b: divide_each(a, b),
    "ending_of": lambda r, t: ending_of(t),
    "rows_of_file": lambda r, d, n: list(csv.DictReader(open(os.path.join(d, n), newline="", encoding="utf-8"))),
    "is_before": _held2(lambda a, b: a < b, "is before"),
    "share_out": lambda r, a, g: share_out(a, g),
    "first_group": lambda r, g, a: {group_keys(g)[0]: a} if g else {},
    "last_group": lambda r, g, a: {group_keys(g)[-1]: a} if g else {},
}
LAZY = {"either", "held_when"}   # only the branch chosen is worked out


# ---------------------------------------------------------------------------------------------------- running
def arg_kind(a):
    if a.startswith("@"):
        return "ctx"
    if len(a) >= 2 and a[0] == a[-1] == '"':
        return "text"
    if re.fullmatch(r"-?\d+", a):
        return "number"
    return "name"


class Env:
    """The names a program can see: its inputs, its steps (worked out when first needed), then its caller's."""

    def __init__(self, run, prog, scope, values, parent=None):
        self.run, self.prog, self.scope, self.values, self.parent = run, prog, scope, dict(values), parent
        self.pending = {s["name"]: s for s in run.T.steps.get((prog["program"], prog["scope"]), [])}

    def has(self, name):
        return name in self.values or name in self.pending or (self.parent is not None and self.parent.has(name))

    def get(self, name):
        if name in self.values:
            return self.values[name]
        if name in self.pending:
            s = self.pending.pop(name)
            self.values[name] = self.run.step(self, s)
            return self.values[name]
        if self.parent is not None:
            return self.parent.get(name)
        raise KeyError("%s: no name %r" % (self.prog["program"], name))


def collection_hold(*values):
    """Check only whole list/group slots. A held element belongs to its word."""
    for value in values:
        if isinstance(value, Held):
            return _with_hold_note(value)
    if any(value is None for value in values):
        return Held("missing collection", "missing")


class Run:
    def __init__(self, T, scope, trace=None, data="unstated"):
        # data: the state of the rows this run reads (rows/program-states.csv). A caller reading approved rows must
        # say so; rows/program-gate.csv decides what may run when it does not (only approved programs and programs
        # built in memory that say nothing, never a proposed or rejected one).
        self.T, self.scope, self.trace, self.cur, self.data = T, scope, trace, None, data
        self.waiting = []   # one list per core word now running a handed program: the gate holds its runs met

    def value(self, env, a, slot):
        k = arg_kind(a)
        if k == "ctx":
            row = self.T.ctx(a[1:], self.scope)
            if row is None:
                raise KeyError("no %r set at %r or above" % (a[1:], self.scope))
            return ctx_value(row)
        if k == "text":
            return a[1:-1]
        if k == "number":
            return int(a)
        if slot == "program":
            return a
        return env.get(a)

    def step(self, env, s):
        w = s["word"]
        args = s["args"].split("|") if s["args"] else []
        slots, _ = self.T.slots(w, self.scope)
        kind, row = self.T.word(w, self.scope)
        prev, self.cur = self.cur, env
        try:
            out = self._step(env, w, args, slots, kind, row)
        finally:
            self.cur = prev
        if self.trace is not None:
            self.trace.append((env.prog["program"], s["name"], out))
        return out

    def _step(self, env, w, args, slots, kind, row):
        if kind == "core" and row["op"] == "either":
            test = self.value(env, args[0], slots[0])
            # a held test is neither branch: the hold travels on (a held answer is falsy, so it must be caught first)
            out = test if isinstance(test, Held) else self.value(env, args[1] if test else args[2], slots[1])
        elif kind == "core" and row["op"] == "held_when":
            test = self.value(env, args[0], slots[0])
            out = test if isinstance(test, Held) else Held(self.value(env, args[2], slots[2])) if test else self.value(env, args[1], slots[1])
        else:
            vals = [self.value(env, a, sl) for a, sl in zip(args, slots)]
            if kind == "core":
                out = self.op(row["op"], vals, slots)
            else:
                out = self.call(w, vals, env)
        return out

    def call(self, name, vals, parent=None):
        p = self.T.program(name, self.scope)
        if p is None:   # a core word handed on by name, such as 'month of' to group
            return self.op(self.T.words[name]["op"], vals, self.T.slots(name, self.scope)[0])
        waits = self.T.gate(p, self.data)
        if waits is not None:   # every program a run reaches waits at the gate, not just the first
            return waits
        takes = p["takes"].split("|")
        env = Env(self, p, self.scope, dict(zip(takes, vals)), parent)
        gives = p["gives"].split("|")
        if len(gives) == 1:
            return env.get(gives[0])
        return {g: env.get(g) for g in gives}

    def op(self, op, vals, slots):
        """A core word. One that is handed a program (keep, every where, first where, group, ...) runs it per row; if
        any of those runs waits at the program gate, the whole answer waits with the gate's reason. A per-row test
        may count a data hold as no (PR 493), but a gate hold is not an answer at all, so it is never dropped. A core
        word handed a value that waits at the gate waits too, before it can read the hold as a list or a no."""
        waits = [v for v in vals if isinstance(v, Waits)]
        if waits:
            return waits[0]
        missing = collection_hold(*(v for v, slot in zip(vals, slots) if slot in ("list", "groups")))
        if missing is not None:
            return missing
        if "program" not in slots:
            return OPS[op](self, *vals)
        self.waiting.append([])
        try:
            out = OPS[op](self, *vals)
        finally:
            waits = self.waiting.pop()
        return waits[0] if waits else out

    def one(self, prog, x):
        # a program handed to each/keep/group also sees the names of the program that handed it on
        v = self.call(prog, [x], self.cur)
        if isinstance(v, Waits) and self.waiting:
            self.waiting[-1].append(v)
        return v


def branch_rows(tried, decision, by, evidence):
    """A 'try each' answer as decision-fork option rows (modules/forks): each option tried, with how it went. Nothing
    is chosen here: choosing is a later step, by a rule or a person, and the options not chosen stay saved."""
    return [{"decision": decision, "option": o, "depth": "tried", "evidence": evidence, "by": by,
             "label": "how it went: %s" % (v["how it went"],)} for o, v in sorted(tried.items())]


def run(T, program, scope, inputs, trace=None, data="unstated", *, review_on=None):
    """Run a program on inputs. `data` says what state the rows are in (sandbox, proposed or approved); a program
    the gate does not let run on that state gives a Held with the gate's reason instead of an answer.

    R11: scoped input terms are first checked against an explicit review date. Optional terms.csv review_by is
    inclusive. Never infer the clock from the host.
    """
    p = T.program(program, scope)
    holds = []
    for name in p["takes"].split("|"):
        term = T.term(name, scope)
        deadline = (term or {}).get("review_by")
        if not deadline:
            continue
        try:
            due = D.fromisoformat(deadline)
            if due.isoformat() != deadline:
                raise ValueError
        except ValueError:
            reason = "invalid review_by date"
        else:
            if type(review_on) is D and review_on <= due:
                continue
            reason = "review overdue" if type(review_on) is D else "review date required"
        holds.append(Held("%s: %s (review by %s)" % (name, reason, deadline), "cannot judge"))
    if holds:
        return Held.join(holds)
    return Run(T, scope, trace, data).call(program, [inputs[t] for t in p["takes"].split("|")])


# ---------------------------------------------------------------------------------------------------- words
def show(v):
    if isinstance(v, Held):
        return repr(v)
    if isinstance(v, list):
        return ", ".join(show(x) for x in v) if v else "nothing"
    if isinstance(v, str) and v == "":
        return "blank"
    return str(v)


TINY_WORDS = 20   # the tiny kaiju barometer: no line a tiny agent says is longer than this
CORE_MARKS = {"@line": "{n}. *{name}* is {body}.", "@here": "[here: {v}]", "@lower": "[set lower down]",
              "@pack": "*{w}* is in the {p} pack.",
              "@readings": "There are two answers: {a} going by {ra}, and {b} going by {rb}. {n} {about} differ, such as {w}. Which one is meant?"}


def mark(T, voice, m):
    """A piece of a voice's frame (the line, the 'here' and 'lower down' notes, a call), from rows/voices.csv."""
    if voice is None:
        return CORE_MARKS[m]
    return T.voices[(voice, m)]["says"]


def voice_says(T, w, scope, voice=None):
    """The sentence pattern for word or program `w` in `voice` (None: the core voice in words.csv)."""
    slots, says = T.slots(w, scope)
    if voice is None:
        return slots, says
    kind, _ = T.word(w, scope)
    if kind == "core":
        return slots, T.voices[(voice, w)]["says"]
    args = " and ".join("{%d}" % i for i in range(1, len(slots) + 1))
    return slots, mark(T, voice, "@call").replace("{p}", w).replace("{args}", args)


def render_arg(T, prog, scope, a, slot, voice=None):
    k = arg_kind(a)
    if k == "ctx":
        row = T.ctx(a[1:], scope)
        return "*%s* " % a[1:] + (mark(T, voice, "@here").replace("{v}", show(ctx_value(row))) if row else mark(T, voice, "@lower"))
    if k in ("text", "number"):
        return a
    return "*%s*" % a


def fill(says, parts):
    return re.sub(r"\{(\d)\}", lambda m: parts[int(m.group(1)) - 1], says)


# Shortcut words (Will, 2026-12-16; High Derpish became the butler register for people and big models on 2026-12-19,
# rows/registers.csv): each High word in tiers.csv says how it is spelled in core. Field vocabulary is never High: it
# comes in a Dialect pack.
TIER_ASKS = {"derpish": {"high"}}   # an agent that speaks only Derpish asks a bigger one about High Derpish words


def tier_readme(T, text):
    """Replace the tier paragraph, preserving surrounding text and line endings."""
    prefix = "- **Shortcut words**"
    lines = text.splitlines(keepends=True)
    hits = [i for i, line in enumerate(lines) if line.startswith(prefix)]
    if len(hits) != 1:
        raise ValueError("expected one Shortcut words paragraph in README.md")
    high = [w for w, tier in tiers(T).items() if tier == "high"]
    words = {r["word"] for r in _csv("words.csv", T.rows)}
    plain = len(words.difference(high))
    names = ", ".join("*%s*" % w for w in high)
    i = hits[0]
    ending = lines[i][len(lines[i].rstrip("\r\n")):]
    lines[i] = (f"{prefix} (first split on 2026-12-16; High Derpish became the butler register on 2026-12-19). "
                f"Of the {len(words)} base words, {plain} are plain Derpish. "
                f"[`rows/tiers.csv`](rows/tiers.csv) lists {len(high)} High Derpish words. "
                f"These are {names}. Each says how it is spelled in core, so an agent that speaks only plain "
                f"Derpish can ask a bigger agent about one in its own voice, and gets back the same step rows.{ending}")
    return "".join(lines)


def tiers(T):
    """{word: tier} from rows/tiers.csv: the High Derpish words. A core word not listed is plain Derpish, which
    every agent may say."""
    return {r["word"]: r["tier"] for r in _csv("tiers.csv", T.rows)}


def render_steps(T, program, scope, voice=None, knows=None, tier=None, learned=()):
    """`knows`: the scopes a tiny agent was taught. A step that uses a program set at a scope outside them is said
    with the voice's @ask line instead: it doesn't get that word yet and asks a bigger agent."""
    p = T.program(program, scope)
    lines = []
    for i, s in enumerate(T.steps.get((p["program"], p["scope"]), []), 1):
        args = s["args"].split("|") if s["args"] else []
        if (knows is not None or tier is not None) and voice is not None:
            slots0, _ = T.slots(s["word"], scope)
            used_words = [s["word"]] + [a for a, sl in zip(args, slots0) if sl == "program"]
            strange = [w for w in used_words if knows is not None and T.program(w, scope) and T.program(w, scope)["scope"] not in knows]
            if tier in TIER_ASKS:
                big = tiers(T)
                strange += [w for w in used_words if not T.program(w, scope) and (
                    big.get(w) in TIER_ASKS[tier] or (voice == "little" and w in T.t9_exceptions)) and w not in learned]
            if strange:
                body = mark(T, voice, "@ask").replace("{w}", strange[0])
                lines.append(mark(T, voice, "@line").replace("{n}", str(i)).replace("{name}", s["name"]).replace(
                    "{body}", body.rstrip(".?")).rstrip(".") + "?")
                continue
        slots, says = voice_says(T, s["word"], scope, voice)
        body = fill(says, [render_arg(T, p, scope, a, sl, voice) for a, sl in zip(args, slots)])
        lines.append(mark(T, voice, "@line").replace("{n}", str(i)).replace("{name}", s["name"]).replace("{body}", body))
    return lines


def expansions(T):
    """{name: row} from rows/expansions.csv: the extra Derpish each tiny agent gets for its area (Will, 2026-12-16)."""
    return {r["expansion"]: r for r in _csv("expansions.csv", T.rows)}


def knows_of(T, name):
    """The scopes an expansion teaches: its own, each scope above them and the scopes those draw on."""
    out = []
    for sc in [x for x in expansions(T)[name]["scopes"].split("|") if x]:
        out += [c for c in T.chain(sc) if c not in out]
        out += [x for x in T.scopes if x.startswith(sc + "/") and x not in out]
    return set(out)


def reach(T, name):
    """The programs and terms an expansion's agent can say itself: those set at a scope it knows."""
    k = knows_of(T, name)
    return ({n for (n, s) in T.programs if s in k}, {t for (s, t) in T.terms if s in k},
            {"%s at %s" % (key, s) for (s, key) in T.context if s in k})


def dialect_packs():
    """{name: scope} for every Dialect pack on the shelf: a field's, context's or person's words (Will, 2026-12-18)."""
    return {n: pack_info(n)["scope"] for n in sorted(os.listdir(PACKS))
            if os.path.isdir(os.path.join(PACKS, n)) and not n.startswith("_")}


def _pathway_rows(T, name):
    """Read each table once per Language, like its word and program tables."""
    tables = vars(T).setdefault("_pathway_tables", {})
    if name not in tables:
        tables[name] = _csv(name, T.rows)
    return tables[name]


def phrasings(T):
    """[row] from rows/phrasings.csv: the everyday ways people and big models say each High word (Will, 2026-12-19:
    High Derpish is the side that faces people and big models, so the hand-off from a big model to a middleman to plain
    Derpish flows). Two guardrails, both checked: every phrasing opens into exactly one High word, and so exactly one
    set of core steps; and no phrasing carries a field word, which stays in its Dialect pack."""
    return _pathway_rows(T, "phrasings.csv")


def phrasing_guards(T):
    """[row] from rows/phrasing-guards.csv: row-driven structural guardrails (query leads, lead-in stripping,
    existential tails, slot blocks, and pathway ask-back cues) keeping phrasings exact and non-hijacking."""
    return _pathway_rows(T, "phrasing-guards.csv")


def vague_cues(T):
    """[row] from rows/vague-cues.csv: domain-neutral vague qualifiers that must trigger an explicit clarifying
    question in pathway() rather than a silent guess ('never vague')."""
    return _pathway_rows(T, "vague-cues.csv")


_PHRASE_RE_CACHE = {}


def _phrase_re(phrasing):
    pat = _PHRASE_RE_CACHE.get(phrasing)
    if pat is None:
        lit = re.escape(phrasing.lower())
        pat = re.compile("^" + re.sub(r"\\\{(\d)\\\}", lambda m: "(?P<s%s>.+?)" % m.group(1), lit) + "$")
        _PHRASE_RE_CACHE[phrasing] = pat
    return pat


def _guard_rules(T):
    guards = phrasing_guards(T)
    query_leads = [re.compile(r["pattern"]) for r in guards if r["kind"] == "query_lead" and r["pattern"]]
    multi_sent = [re.compile(r["pattern"]) for r in guards if r["kind"] == "multi_sentence" and r["pattern"]]
    lead_strips = sorted((r["pattern"].lower() for r in guards if r["kind"] == "lead_strip" and r["pattern"]),
                         key=lambda x: (-len(x), x))
    lead_words = {r["target"] for r in guards if r["kind"] == "lead_word" and r["target"]}
    existential = {}
    filter_cues = {}
    slot_blocks = []
    pathway_asks = []
    for r in guards:
        k, tgt, pat = r["kind"], r["target"], r["pattern"]
        if k == "existential_tail" and pat:
            existential.setdefault(tgt, set()).add(pat.lower())
        elif k == "filter_cue" and pat:
            filter_cues.setdefault(tgt, []).append(re.compile(pat))
        elif k == "slot_block" and pat and ":" in tgt:
            w, sl = tgt.rsplit(":", 1)
            slot_blocks.append((w, sl, re.compile(pat)))
        elif k == "pathway_ask" and pat and ":" in tgt:
            w, sl = tgt.rsplit(":", 1)
            pathway_asks.append((w, sl, re.compile(pat), r["question"]))
    return {
        "query_leads": query_leads, "multi_sent": multi_sent, "lead_strips": lead_strips,
        "lead_words": lead_words, "existential": existential, "filter_cues": filter_cues,
        "slot_blocks": slot_blocks, "pathway_asks": pathway_asks,
    }


def _strip_lead(said, lead_strips):
    for lead in lead_strips:
        if said.startswith(lead + " "):
            return said[len(lead) + 1:].strip()
    return said


def meet(T, text):
    """The middleman's first step: an everyday sentence to the High word it says, with what fills each slot.
    [(word, {slot: text}, phrasing)] for the most specific phrasings that fit (the most fixed words), so 'how many of
    the orders are late' reads as 'how many of the {1} are {2}', not 'how many {1} are {2}' with {1} = 'of the orders'.
    Row-driven guardrails (rows/phrasing-guards.csv) stop infix statement phrasings from hijacking data queries, strip
    polite/verb lead-ins onto aggregate phrasings, and reject bare existential tails on count where.
    More than one word in the answer means the sentence is ambiguous: ask, don't guess."""
    raw = re.sub(r"\s+", " ", text.strip().lower()).rstrip("?.! ")
    if not raw:
        return []
    g = _guard_rules(T)
    if any(p.search(raw) for p in g["multi_sent"]):
        return []
    is_query = any(p.search(raw) for p in g["query_leads"])
    candidates = [raw]
    stripped = _strip_lead(raw, g["lead_strips"])
    if stripped != raw:
        candidates.append(stripped)
    found = []
    for cand_idx, said in enumerate(candidates):
        for r in phrasings(T):
            phr = r["phrasing"]
            w = r["word"]
            if is_query and phr.startswith("{"):
                continue
            if cand_idx > 0 and (phr.startswith("{") or w not in g["lead_words"]):
                continue
            m = _phrase_re(phr).match(said)
            if not m:
                continue
            slots = {int(k[1:]): v for k, v in m.groupdict().items()}
            # Existential tail guard (e.g., "how many continents are there?" is unfiltered count, not count where)
            ex_tails = g["existential"].get(w)
            if ex_tails and slots.get(2) in ex_tails:
                fc = g["filter_cues"].get(w, [])
                if not any(p.search(slots.get(1, "")) for p in fc):
                    continue
            # Row-driven per-word slot block rules
            blocked = False
            for bw, bslot, bpat in g["slot_blocks"]:
                if bw != w:
                    continue
                vals = slots.values() if bslot == "*" else [slots.get(int(bslot), "")]
                if any(bpat.search(v) for v in vals):
                    blocked = True
                    break
            if blocked:
                continue
            if w == "average of" and phr == "the average {1}" and slots.get(1, "").startswith("of "):
                continue
            fixed = len(re.sub(r"\{\d\}", "", phr))
            found.append((fixed, w, slots, phr))
    if not found:
        return []
    top = max(f[0] for f in found)
    seen, out = set(), []
    for fixed, w, slots, ph in found:
        if fixed != top:
            continue
        key = (w, tuple(sorted(slots.items())))
        if key not in seen:
            seen.add(key)
            out.append((w, slots, ph))
    return out


def open_up(T, word, slots):
    """A High or core word with its slots filled, opened into the core words it stands for (tiers.csv 'said in core',
    or words.csv 'says' when phrasings.csv points directly at a core word)."""
    tiers_map = {r["word"]: r for r in _csv("tiers.csv", T.rows)}
    row = tiers_map.get(word)
    if row is not None:
        core = row["said in core"]
        if core.startswith("gap:"):
            return Held("%s has no core spelling yet (%s)" % (word, core), "cannot judge")
        return re.sub(r"\{(\d)\}", lambda m: slots.get(int(m.group(1)), m.group(0)), core)
    words_map = {r["word"]: r for r in _csv("words.csv", T.rows)}
    if word in words_map:
        return re.sub(r"\{(\d)\}", lambda m: slots.get(int(m.group(1)), m.group(0)), words_map[word]["says"])
    raise KeyError(word)


def signals(T):
    """[row] from rows/signals.csv: words inside a slot that show the ask holds more than one High word can say: a
    filter (keep first), a grouping, a second measure, or a field to read. Each has its settling question."""
    return _pathway_rows(T, "signals.csv")


def _signals_in(T, text):
    """All signals in a slot's text, in order of appearance: [(row, before, after)]."""
    hits = []
    for r in signals(T):
        m = re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(r["signal"]), text)
        if m and (m.start() > 0 or r["kind"] == "two"):
            hits.append((m.start(), r, text[:m.start()].strip(), text[m.end():].strip()))
    hits.sort(key=lambda x: x[0])
    return [(r, before, after) for _, r, before, after in hits]


def _signal_in(T, text):
    """The first signal in a slot's text: (row, before, after), or None."""
    hits = _signals_in(T, text)
    return hits[0] if hits else None


def vague_in(T, text):
    """All vague qualifiers in `text` from rows/vague-cues.csv: [(cue, kind, question)]."""
    low = text.lower()
    out = []
    for r in vague_cues(T):
        cue = r["cue"].strip()
        if not cue:
            continue
        pat = r"(?<![\w-])%s(?![\w-])" % re.escape(cue)
        not_after = r.get("not_after", "").strip()
        if not_after:
            pat = r"(?<!\b%s\s)" % re.escape(not_after) + pat
        if re.search(pat, low):
            out.append((cue, r["kind"], r["question"]))
    return out


def pathway(T, text):
    """English to High Derpish to plain Derpish, settling what is unclear on the way (Will, 2026-12-19: High Derpish is
    the language of process and workflow: it organizes the work into stages and clears up uncertainty before the
    plain steps). Returns {"reading", "unclear", "high", "plain"}:
      reading  the High word and slots the sentence says (meet); several means ask which
      unclear  the settling questions (rows/signals.csv, rows/vague-cues.csv, rows/phrasing-guards.csv),
               each a 'readings' unsure row until a person answers
      high     High step rows in order: a filter or field the slot hid becomes its own stage before the High word
      plain    the same steps opened into plain Derpish (rows/opens.csv)"""
    found = meet(T, text)
    vague = vague_in(T, text)
    if len(found) != 1:
        words = sorted({w for w, _, _ in found})
        if not found:
            kind = "nothing fits"
        elif len(words) == 1:
            kind = "two ways to split %s" % words[0]
        else:
            kind = "fits %s" % " and ".join(words)
        return {"reading": found, "unclear": [q for _, _, q in vague] + ["Which do you mean? (%s)" % kind],
                "high": [], "plain": []}
    word, slots, phrasing = found[0]
    g = _guard_rules(T)
    unclear, high, slots = [q for _, _, q in vague], [], dict(slots)
    has_two = False

    def _check_pathway_asks(w, slot_idx, val):
        for pw, pslot, ppat, pq in g["pathway_asks"]:
            if pw != w:
                continue
            if pslot != "*" and int(pslot) != slot_idx:
                continue
            if ppat.search(val):
                q = pq.format(slot=val)
                if q not in unclear:
                    unclear.append(q)

    for k in sorted(slots):
        val = slots[k]
        if word == "average of" and k == 1:
            m_proj = re.search(r"(?<![\w-])(of|across)(?![\w-])", val)
            if m_proj and m_proj.start() > 0:
                before = val[:m_proj.start()].strip()
                after = re.sub(r"^(?:all\s+(?:the\s+)?|the\s+)", "", val[m_proj.end():].strip())
                _check_pathway_asks(word, k, after)
                for ir, ib, ia in _signals_in(T, before) + _signals_in(T, after):
                    if ir["kind"] == "two":
                        has_two = True
                    unclear.append(ir["question"].format(before=ib or word, after=ia))
                    if ir["kind"] == "filter":
                        high.append(dict(name="%s kept" % ib, word="keep", args="%s|%s %s" % (ib, ir["signal"], ia)))
                        after = "%s kept" % ib
                high.append(dict(name="%s of each" % before, word="each", args="%s|%s" % (after, before)))
                slots[k] = "%s of each" % before
                continue
        _check_pathway_asks(word, k, val)
        for r, before, after in _signals_in(T, val):
            if word == "count where" and "between" in phrasing and k == 2 and r["kind"] == "two":
                continue
            if r["kind"] == "two":
                has_two = True
            unclear.append(r["question"].format(before=before or word, after=after))
            if r["kind"] == "filter" and k == 1:
                high.append(dict(name="%s kept" % before, word="keep", args="%s|%s %s" % (before, r["signal"], after)))
                slots[k] = "%s kept" % before
            elif r["kind"] == "field" and k == 1:
                lst = after
                for ir, ib, ia in _signals_in(T, after):
                    if ir["kind"] == "two":
                        has_two = True
                    unclear.append(ir["question"].format(before=ib, after=ia))
                    if ir["kind"] == "filter":
                        high.append(dict(name="%s kept" % ib, word="keep", args="%s|%s %s" % (ib, ir["signal"], ia)))
                        lst = "%s kept" % ib
                high.append(dict(name="%s of each" % before, word="each", args="%s|%s" % (lst, before)))
                slots[k] = "%s of each" % before
    if vague:
        return {"reading": found, "unclear": unclear, "high": [], "plain": []}
    if has_two:
        return {"reading": found, "unclear": unclear, "high": [], "plain": []}
    high.append(dict(name="answer", word=word, args="|".join(slots[k] for k in sorted(slots))))
    return {"reading": found, "unclear": unclear, "high": high, "plain": open_steps(T, high)}


def opens(T):
    """{high word: [row]} from rows/opens.csv: each High word as the plain step rows it stands for, in order."""
    out = {}
    for r in _pathway_rows(T, "opens.csv"):
        out.setdefault(r["high"], []).append(r)
    return out


def open_steps(T, steps):
    """A step set with High words, opened into plain Derpish step rows (same names for every step that was already
    plain, and for the last step of each High word). Words with no opens.csv rows yet stay as they are."""
    ops, out = opens(T), []
    for st in steps:
        rows = ops.get(st["word"])
        if not rows:
            out.append(dict(st))
            continue
        a = st["args"].split("|") if st["args"] else []
        need = max((int(x) for r in rows for x in re.findall(r"\{(\d)\}", r["args"])), default=0)
        if len(a) < need:
            raise ValueError("%s needs %d arg(s), got %d (%r)" % (st["word"], need, len(a), st["args"]))
        def fill(x):
            return re.sub(r"\{out\}|\{(\d)\}",
                          lambda m: st["name"] if m.group(1) is None else a[int(m.group(1)) - 1], x)
        for r in rows:
            out.append(dict(st, name=fill(r["name"]), word=r["word"], args="|".join(fill(x) for x in r["args"].split("|"))))
    return out


def raise_steps(T, steps):
    """The other way: a plain step set with every run that one High word stands for put back as that word. Longest
    shapes first; a temporary step used anywhere else stays plain, since raising it would lose a name."""
    ops = sorted(opens(T).items(), key=lambda kv: -len(kv[1]))
    out, i = [], 0
    uses = lambda n, rest: any(n in s["args"].split("|") for s in rest)
    while i < len(steps):
        for high, rows in ops:
            run = steps[i:i + len(rows)]
            if len(run) < len(rows) or any(s["word"] != r["word"] for s, r in zip(run, rows)):
                continue
            last, slots, ok = run[-1]["name"], {}, True
            names = {r["name"].replace("{out}", last): s["name"] for s, r in zip(run, rows)}
            for s, r in zip(run, rows):
                pat_args = r["args"].split("|") if r["args"] else []
                got_args = s["args"].split("|") if s["args"] else []
                if len(pat_args) != len(got_args):
                    ok = False
                    break
                for pat, got in zip(pat_args, got_args):
                    pat = pat.replace("{out}", last)
                    m = re.fullmatch(r"\{(\d)\}", pat)
                    if m:
                        ok &= slots.setdefault(int(m.group(1)), got) == got
                    else:
                        ok &= names.get(pat, pat) == got
            temps = [s["name"] for s in run[:-1]]
            if ok and len(rows) > 1 and not any(uses(t, steps[i + len(rows):]) for t in temps):
                out.append(dict(run[-1], word=high, args="|".join(slots[k] for k in sorted(slots))))
                i += len(rows)
                break
            if ok and len(rows) == 1:
                out.append(dict(run[-1], word=high, args="|".join(slots[k] for k in sorted(slots))))
                i += 1
                break
        else:
            out.append(dict(steps[i]))
            i += 1
    return out


def high_shelf(T):
    """High Derpish (Will, 2026-12-18): Derpish, plus the shortcut procedures (tiers.csv), plus every community's own
    words (expansions.csv). A Dialect pack joins only once a home adopts it, that is, a home names a scope inside it."""
    homes = expansions(T)
    named = {sc for h in homes.values() for sc in h["scopes"].split("|") if sc}
    adopted = sorted(n for n, sc in dialect_packs().items() if any(x == sc or x.startswith(sc + "/") for x in named))
    return {"shortcuts": sorted(w for w, t in tiers(T).items() if t == "high"), "homes": sorted(homes),
            "scopes": set().union(*(knows_of(T, h) for h in homes)), "dialects adopted": adopted}


def home_cuts(pack):
    """{home: row} from packs/<pack>/homes.csv: each archetype's own version of a Dialect pack (Will, 2026-12-18): its
    role in this dialect and which of the pack's words it takes. Its own extra words live at <pack scope>/<home>."""
    return {r["home"]: r for r in _csv("homes.csv", os.path.join(PACKS, pack))}


def _home_scopes(T, home):
    """The scopes that are one home's own: more/<home>, and <dialect scope>/<home> in each Dialect pack loaded."""
    roots = ["more"] + [pack_info(p)["scope"] for p in T.packs]
    return {x for x in T.scopes for r in roots if x == "%s/%s" % (r, home) or x.startswith("%s/%s/" % (r, home))}


def speaks(T, home=None):
    """The scopes an agent speaks. With a home, a tiny agent: Derpish plus its own home's words (in core and in each
    Dialect pack), leaving out the other homes' own. With no home, or for Hearth, who speaks for everyone: all of it."""
    if home is None or home == "hearth":
        return set(T.scopes)
    others = set().union(*(_home_scopes(T, h) for h in expansions(T) if h != home))
    return set(T.scopes) - others


def dialect_for(T, pack, home=None):
    """The words of a Dialect pack an agent says: the full High Derpish version (every word in the pack, every home's
    cut) for a big agent or Hearth; for any other home, the words its cut takes plus its own (Will, 2026-12-18)."""
    sc = pack_info(pack)["scope"]
    inside = lambda x: x == sc or x.startswith(sc + "/")
    full = {n for (n, s) in T.programs if inside(s)} | {t for (s, t) in T.terms if inside(s)}
    if home is None or home == "hearth":
        return full
    cut = home_cuts(pack).get(home)
    own = sc + "/" + home
    mine = {n for (n, s) in T.programs if s == own} | {t for (s, t) in T.terms if s == own}
    return ({w for w in cut["takes"].split("|") if w} if cut else set()) | mine


def cut_problems(T, pack):
    """What is wrong with a Dialect pack's home cuts, if it has any: every home has one, takes only the pack's own
    words, has a role, and no two homes take and own exactly the same words."""
    cuts = home_cuts(pack)
    if not cuts:
        return []
    out = ["no cut for %s" % h for h in sorted(set(expansions(T)) - set(cuts))]
    full = dialect_for(T, pack)
    for h, r in sorted(cuts.items()):
        out += ["%s takes %s, which the pack doesn't have" % (h, w) for w in r["takes"].split("|") if w and w not in full]
        out += ["%s has no role" % h] if not r["role"].strip() else []
    seen = {}
    for h in sorted(cuts):
        k = frozenset(dialect_for(T, pack, h))
        if k in seen:
            out.append("%s and %s say exactly the same words" % (seen[k], h))
        seen[k] = h
    return out


def ladder(T):
    """Every program, from simplest to hardest, as rungs for challenges: steps it takes (with the programs inside it),
    programs inside, settings it reads, and big-tier words. Owners are the expansions whose agents can say it."""
    big = tiers(T)
    ex = expansions(T)
    know = {n: knows_of(T, n) for n in ex}
    out = []
    for (n, s) in sorted(T.programs):
        u = used(T, n, s)
        steps = sum(len(T.steps.get(k, [])) for k in u["programs"])
        words = {r["word"] for k in u["programs"] for r in T.steps.get(k, [])}
        bigw = sorted(w for w in words if big.get(w) == "high")
        out.append({"program": n, "scope": s, "steps": steps, "inside": len(u["programs"]) - 1, "settings": len(u["ctx"]),
                    "big": bigw, "owners": sorted(e for e in ex if s in know[e]),
                    "score": steps + 3 * (len(u["programs"]) - 1) + len(u["ctx"]) + 4 * len(bigw)})
    out.sort(key=lambda r: (r["score"], r["scope"], r["program"]))
    for r in out:
        r["rung"] = 1 + min(4, r["score"] // 8)
    return out


def handshake(a, b):
    """Two agents say which pack versions they hold ({pack: version}) before they talk. Returns the packs both can
    use, and the ones to avoid: held by one only, or at different versions."""
    both = sorted(p for p in a if b.get(p) == a[p])
    avoid = sorted(set(a) ^ set(b) | {p for p in a if p in b and a[p] != b[p]})
    return {"use": both, "avoid": avoid}


def pack_index():
    """{word: [(pack, version, scope, what)]} over every pack on the shelf, loaded or not: the terms, programs (verbs
    and processes) and settings each one brings. A model that meets a word it doesn't know looks here first."""
    out = {}
    for name in sorted(os.listdir(PACKS)):
        d = os.path.join(PACKS, name)
        if not os.path.isdir(d) or name.startswith("_"):
            continue
        info = pack_info(name)
        for r in _csv("terms.csv", d):
            out.setdefault(r["term"], []).append((name, info["version"], r["scope"], "term"))
        for r in _csv("programs.csv", d):
            out.setdefault(r["program"], []).append((name, info["version"], r["scope"], "verb"))
        for r in _csv("context.csv", d):
            out.setdefault(r["key"], []).append((name, info["version"], r["scope"], "setting"))
        for r in _csv("scopes.csv", d):
            out.setdefault(r["scope"], []).append((name, info["version"], r["scope"], "area"))
    return out


def knows_word(T, word):
    """Whether this Language already has `word`: a core word, a lexicon word, or a term, program or setting anywhere."""
    return (word in T.words or word.lower() in T.lexicon or any(t == word for (_s, t) in T.terms)
            or any(n == word for (n, _s) in T.programs) or any(k == word for (_s, k) in T.context))


def find_packs(T, words, senses=False):
    """{word: [pack, ...]} for each word (or area) this Language doesn't know but some pack on the shelf does (Will,
    2026-12-16: models look for Dialect packs on their own when they meet an unfamiliar word or a confusing
    scenario). With `senses`, also a word it does know that a pack gives its own meaning, as a field does."""
    idx = pack_index()
    out = {}
    for w in words:
        if w in idx and (not knows_word(T, w) and w not in T.scopes or
                         senses and any(k == "term" for _p, _v, _s, k in idx[w])):
            out[w] = sorted({p for p, _v, _s, _k in idx[w] if p not in T.packs})
    return {w: ps for w, ps in out.items() if ps}


def words_in(text):
    """The pack-shelf words that appear whole in `text`, longest first, so a model can look up what it read."""
    idx = pack_index()
    low, out = text.lower(), []
    # longest first, and a word inside a longer one already read doesn't count again ("dice" in "challenge dice"),
    # so a short shared word doesn't pull in a second pack the ask isn't about
    for w in sorted(idx, key=lambda w: (-len(w), w)):
        pat = r"(?<![\w])%s(?![\w])" % re.escape(w.lower())
        if re.search(pat, low):
            out.append(w)
            low = re.sub(pat, " | ", low)
    return out


def with_packs_for(T, words, *, useful=None):
    """The automatic step: find the packs that know `words`, load them, and keep only packs that pass every check.
    An optional syntax probe can reject irrelevant candidates before expensive checks. Its input is
    unvalidated and must never be run. Only checked packs contribute to the returned Language."""
    want = sorted({p for ps in find_packs(T, words).values() for p in ps})
    added = []
    current = T
    for p in want:
        L = Language(T.rows, packs=list(T.packs) + added + [p])
        if useful is not None and not useful(current, L):
            continue
        if all(g for _c, g, _d in check(L)):
            added.append(p)
            current = L
    return current, added


def pack_of_scope(scope):
    """(pack, version) whose area holds `scope`, from the shelf; None for the shared core."""
    best = None
    for name in sorted(os.listdir(PACKS)):
        d = os.path.join(PACKS, name)
        if os.path.isdir(d) and not name.startswith("_"):
            info = pack_info(name)
            if scope == info["scope"] or scope.startswith(info["scope"] + "/"):
                if best is None or len(info["scope"]) > len(best[2]):
                    best = (name, info["version"], info["scope"])
    return best[:2] if best else None


def advise(T, program, scope, holds):
    """A bigger agent looks at a task and at what a smaller one holds, and says what it should go and learn first
    (Will, 2026-12-16: the big one can tell a small one to go learn something when the version it has isn't the best
    fit). `T` is the big agent's Language, with every pack the task needs; `holds` is the small agent's
    {"packs": {name: version}, "tier": "derpish" or "high", "words": High words it has been taught}.
    Returns [(kind, what, detail)]: ("load", pack, version), ("update", pack, "held -> shelf"), ("learn", word, tier)."""
    out, seen = [], set()
    u = used(T, program, scope)
    for (_n, s) in u["programs"]:
        pv = pack_of_scope(s)
        if pv and pv[0] not in seen:
            seen.add(pv[0])
            held = holds.get("packs", {}).get(pv[0])
            if held is None:
                out.append(("load", pv[0], pv[1]))
            elif held != pv[1]:
                out.append(("update", pv[0], "%s -> %s" % (held, pv[1])))
    if holds.get("tier", "derpish") in TIER_ASKS:
        hi = tiers(T)
        words = sorted({r["word"] for k in u["programs"] for r in T.steps.get(k, []) if hi.get(r["word"]) in TIER_ASKS[holds.get("tier", "derpish")]})
        out += [("learn", w, hi[w]) for w in words if w not in holds.get("words", ())]
    return out


def pack_ux(name):
    """The screen pieces a pack brings with it (packs/<name>/ux.csv: collection, piece, where, why): loading the
    electronic music pack also brings the piano keyboard, the step grid and the mixer (Will, 2026-12-16)."""
    return _csv("ux.csv", os.path.join(PACKS, name))


def pull_in(T, text):
    """Will (2026-12-16): a pack isn't loaded up front. It comes in when an agent realizes what it was asked touches
    something outside basic Derpish, and then the whole kit comes with it: the pack's words, verbs and settings, and
    the screen pieces it names (ux.csv), such as the piano keyboard for music. Returns (Language, packs, ux rows)."""
    L, added = with_packs_for(T, words_in(text))
    return L, added, [dict(u, pack=p) for p in added for u in pack_ux(p)]


GAPS = os.path.join(ROWS, "gaps.csv")


def note_gap(who, kind, what, area, means, at, path=GAPS):
    """A person names a gap (Will, 2026-12-16: Personal Derpy grows both the language and the toolkit when its person
    finds one). kind is 'word' (a word or a sense they use) or 'tool' (a screen piece they miss). Append-only."""
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["at", "who", "kind", "what", "area", "means", "status"])
        w.writerow([at, who, kind, what, area, means, "proposed"])


def grow_personal(pack_dir, gaps_path=GAPS, approved=()):
    """Write the person's approved gaps into their own pack (a folder like any pack, at personal/<who>): words go to
    terms.csv, tools to ux.csv. Nothing goes in until the person approves it, and the pack must then pass every check
    before it is loaded. Returns the rows written."""
    rows = [r for r in _csv(os.path.basename(gaps_path), os.path.dirname(gaps_path)) if (r["kind"], r["what"]) in set(approved)]
    wrote = []
    for name, cols, kind, make in (("terms.csv", ["scope", "term", "means", "source"], "word",
                                     lambda r: [r["area"], r["what"], r["means"], "named by %s %s" % (r["who"], r["at"])]),
                                    ("ux.csv", ["collection", "piece", "where", "why"], "tool",
                                     lambda r: [r["what"], r["what"], "asked for", r["means"]])):
        mine = [make(r) for r in rows if r["kind"] == kind]
        if not mine:
            continue
        path = os.path.join(pack_dir, name)
        new = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            if new:
                w.writerow(cols)
            w.writerows(mine)
        wrote += mine
    if rows:   # the person's own words join the pack's lexicon, so the checks can read what they said
        core = {r["word"].lower() for r in _csv("lexicon.csv", ROWS)}
        have = {r["word"].lower() for r in _csv("lexicon.csv", pack_dir)}
        said = sorted({w for r in rows for w in re.findall(r"[a-z][a-z'-]*", " ".join((r["area"], r["what"], r["means"])).lower())} - core - have)
        if said:
            path = os.path.join(pack_dir, "lexicon.csv")
            new = not os.path.exists(path)
            with open(path, "a", newline="", encoding="utf-8") as f:
                w = csv.writer(f, lineterminator="\n")
                if new:
                    w.writerow(["word", "why"])
                w.writerows([[x, "said by the person"] for x in said])
    return wrote


def say_advice(T, advice, program, voice="little", voice_rows=None):
    """The big agent tells the small one, in the small one's voice, what to go and learn."""
    get = (lambda m: next(r["says"] for r in voice_rows if r["voice"] == voice and r["word"] == m)) if voice_rows else (lambda m: mark(T, voice, m))
    if not advice:
        return [get("@ready").replace("{task}", program)]
    lines = []
    for kind, what, detail in advice:
        m = {"load": "@go load", "update": "@go update", "learn": "@go learn"}[kind]
        shown = pack_info(what).get("name", what) if kind in ("load", "update") and os.path.isdir(os.path.join(PACKS, what)) else what
        lines.append(get(m).replace("{p}", shown).replace("{w}", what).replace("{v}", detail.split(" -> ")[-1]).replace("{task}", program))
    return lines


def take_advice(holds, advice):
    """The small agent does what it was told: the packs and words it holds afterwards."""
    h = {"packs": dict(holds.get("packs", {})), "tier": holds.get("tier", "derpish"), "words": set(holds.get("words", ()))}
    for kind, what, detail in advice:
        if kind in ("load", "update"):
            h["packs"][what] = detail.split(" -> ")[-1]
        elif kind == "learn":
            h["words"].add(what)
    return h


SHAPE_MIN_STEPS = 2   # one step is a use of a word, not a concept


def shapes(T, packs=None):
    """{shape: [(pack or 'core', program, scope)]}: each program's steps as a pattern of core words, with any
    program it calls by name written as 'a verb'. The same pattern in two or more places is a shared concept."""
    names = sorted(d for d in os.listdir(PACKS) if os.path.isdir(os.path.join(PACKS, d)) and not d.startswith("_")) if packs is None else packs
    L = Language(T.rows, packs=names)
    owner = {}
    for p in names:
        for r in _csv("programs.csv", os.path.join(PACKS, p)):
            owner[(r["program"], r["scope"])] = p
    out = {}
    for k, rows in L.steps.items():
        if len(rows) < SHAPE_MIN_STEPS:
            continue
        sh = tuple("a verb" if r["word"] not in L.words else r["word"] for r in rows)
        out.setdefault(sh, []).append((owner.get(k, "core"), k[0], k[1]))
    return out


def propose_core(T, at_least=2):
    """Will (2026-12-16): the two tiers may grow, in ways that stay Derpy, when a concept (above all a working one,
    not a word's use or an exception) turns up shared across packs. [(shape, tier, places)] for each step pattern
    found in at least `at_least` different packs, or in a pack and in the core: proposed as one new word, for High
    Derpish if it uses a High word, otherwise for Derpish. A person or the challenge round accepts it."""
    hi = tiers(T)
    out = []
    for sh, places in sorted(shapes(T).items()):
        owners = {o for o, _p, _s in places}
        if len(owners) >= at_least:
            out.append((" > ".join(sh), "high" if any(w in hi for w in sh) else "derpish", places))
    return out


ASKED = os.path.join(ROWS, "asked.csv")


def log_ask(agent, word, scope, at, path=ASKED):
    """Every 'I don't get X yet' is kept (append-only), so the words an agent keeps needing can grow its own Derpish."""
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["at", "agent", "word", "scope"])
        w.writerow([at, agent, word, scope])


def propose_words(path=ASKED, at_least=3):
    """[(agent, word, scope, times)] asked about at least `at_least` times: proposals for that agent's own area."""
    if not os.path.exists(path):
        return []
    n = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            k = (r["agent"], r["word"], r["scope"])
            n[k] = n.get(k, 0) + 1
    return sorted((a, w, s, c) for (a, w, s), c in n.items() if c >= at_least)


_HERE_PREFIX = re.compile(r"\[(?:[^:\[\]]+: |that's )")


def _split_spans(line):
    """Split line into (protected, text) spans: *names*, "quoted text", and the value payload inside [here: {v}] /
    [as provided: {v}] stay protected while the bracket prefix itself stays transformable by skin rows."""
    out, buf = [], []
    i, n = 0, len(line)
    while i < n:
        ch = line[i]
        if ch == "*":
            j = line.find("*", i + 1)
            if j > i + 1:
                if buf:
                    out.append((False, "".join(buf)))
                    buf.clear()
                out.append((True, line[i:j + 1]))
                i = j + 1
                continue
        elif ch == '"':
            j = line.find('"', i + 1)
            if j >= i + 1:
                if buf:
                    out.append((False, "".join(buf)))
                    buf.clear()
                out.append((True, line[i:j + 1]))
                i = j + 1
                continue
        elif ch == "[":
            pm = _HERE_PREFIX.match(line, i)
            if pm:
                # Values can contain their own bracketed labels.
                depth, end = 1, -1
                for pos in range(pm.end(), n):
                    if line[pos] == "[":
                        depth += 1
                    elif line[pos] == "]":
                        depth -= 1
                        if not depth:
                            end = pos
                            break
                if end != -1:
                    buf.append(line[i:pm.end()])
                    out.append((False, "".join(buf)))
                    buf.clear()
                    out.append((True, line[pm.end():end + 1]))
                    i = end + 1
                    continue
        buf.append(ch)
        i += 1
    if buf:
        out.append((False, "".join(buf)))
    return out


def _swap_outside(line, a, b):
    """Replace a with b only outside names, quoted text, and context value payloads."""
    return "".join(p if prot else p.replace(a, b) for prot, p in _split_spans(line))


def skin(T, name, lines):
    """A skin is a thin flavour over a voice: whole-phrase swaps and a line ending, from rows/skins.csv.
    It never touches names, quoted text, or context payloads, and fails closed on an unknown skin name."""
    rows = skin_rows(T, name)
    if not rows:
        raise KeyError("unknown skin: %r" % (name,))
    kid_off = any(r["from"] == "@kidwords" and r["to"] == "off" for r in rows)   # the gentle layer turns kid words off
    out = []
    for line in lines:
        for r in rows:
            if r["from"].startswith("^"):          # only at the start of a line, such as a step number
                if line.startswith(r["from"][1:]):
                    line = r["to"] + line[len(r["from"]) - 1:]
            elif r["from"] == "@overreg":
                if not kid_off:
                    line = _overreg(T, r["to"].split("|"), line)
            elif r["from"] not in ("@end", "@kidwords"):
                line = _swap_outside(line, r["from"], r["to"])
        end = [r["to"] for r in rows if r["from"] == "@end"]
        out.append(line + (" " + end[-1] if end else ""))
    return out


def _overreg(T, kinds, line, back=False):
    """Overregularizing, from rows/overreg.csv (Will, 2026-12-22): the regular rule on an irregular word, the way a
    child says bringed for brought. Whole words only, outside names, quoted text, and context value payloads."""
    rows = [r for r in T.overreg if r["kind"] in kinds]
    pairs = [(r["kid"], r["word"]) for r in rows] if back else [(r["word"], r["kid"]) for r in rows]
    table = {a.lower(): b for a, b in pairs}
    pat = re.compile(r"\b(%s)\b" % "|".join(re.escape(a) for a, _ in pairs), re.I) if pairs else None

    def swap(m):
        w, b = m.group(0), table[m.group(0).lower()]
        return b[0].upper() + b[1:] if w[0].isupper() else b
    return "".join(p if prot or pat is None else pat.sub(swap, p) for prot, p in _split_spans(line))


def skin_rows(T, name):
    """A skin's rows, in order. A Most Derpish skin named <base>-<home> stacks on <base> when <base> is a skin of the
    same voice: the base's rows come first, then the home's own few rows (Will, 2026-12-22)."""
    all_rows = T.skins + T.most
    own = [r for r in all_rows if r["skin"] == name]
    base = name.rsplit("-", 1)[0]
    if own and base != name and any(r["skin"] == base and r["voice"] == own[0]["voice"] for r in T.most):
        return skin_rows(T, base) + own
    return own


_SYNTH_ARGS = [
    {"thing": "item", "name": '"col"', "text": '"abc"', "form": '"iso"', "day": "d1", "month": "m1",
     "number": "5", "list": "xs", "program": "pred", "groups": "gs", "yes or no": "flag"},
    {"thing": "other", "name": '"col2"', "text": '"xyz"', "form": '"us"', "day": "d2", "month": "m2",
     "number": "10", "list": "ys", "program": "pred2", "groups": "gs2", "yes or no": "flag2"},
    {"thing": "third", "name": '"col3"', "text": '"note"', "form": '"uk"', "day": "d3", "month": "m3",
     "number": "2", "list": "zs", "program": "pred3", "groups": "gs3", "yes or no": "flag3"},
    {"thing": "fourth", "name": '"col4"', "text": '"extra"', "form": '"eu"', "day": "d4", "month": "m4",
     "number": "-240", "list": "ws", "program": "pred4", "groups": "gs4", "yes or no": "flag4"},
]


def word_round_trip(T, include_most=False, voices=None):
    """Verify every core word's placeholder completeness and round-trip across bare voices and skins (C72-F05)."""
    bad = []
    voice_list = [None] + sorted({v for v, _ in T.voices}) if voices is None else list(voices)
    for v in voice_list:
        if v is not None and any((v, w) not in T.voices for w in T.words):
            continue
        skin_names = []
        if v is not None:
            skin_names += sorted({r["skin"] for r in T.skins if r["voice"] == v})
            if include_most:
                skin_names += sorted({r["skin"] for r in T.most if r["voice"] == v})
        for w, row in sorted(T.words.items()):
            takes = row["takes"].split("|")
            args = [_SYNTH_ARGS[min(i, 3)].get(sl, "arg%d" % (i + 1)) for i, sl in enumerate(takes)]
            slots, says = voice_says(T, w, "", v)
            seen = {int(x) for x in re.findall(r"\{(\d)\}", says)}
            want_slots = set(range(1, len(takes) + 1))
            if seen != want_slots:
                bad.append("voice %s, %r: slots %s != expected %s" % (v or "core", w, sorted(seen), sorted(want_slots)))
                continue
            body = fill(says, [render_arg(T, None, "", a, sl, v) for a, sl in zip(args, slots)])
            line = mark(T, v, "@line").replace("{n}", "1").replace("{name}", "ans").replace("{body}", body)
            want = ("ans", w, "|".join(args))
            got = parse_step(T, None, "", line, {"ans"} | set(args), v)
            if got != [want]:
                bad.append("word %r in %s: %r reads back as %r (expected %r)" % (w, v or "core", line, got, want))
                continue
            for sk in skin_names:
                unsk = unskin(T, sk, skin(T, sk, [line]))[0]
                if unsk != line:
                    bad.append("word %r in %s+%s: %r unskinned to %r" % (w, v, sk, line, unsk))
    return bad


def most_round_trip(T):
    """Every program at every scope and every core word reads back through every Most Derpish skin. Kept out of T8,
    which runs on each check: Most skins are many (every home, both families) and only cosmetic, so checked here."""
    bad = word_round_trip(T, include_most=True, voices=sorted({v for v, _ in T.voices}))
    for v in sorted({v for v, _ in T.voices}):
        skins = sorted({r["skin"] for r in T.most if r["voice"] == v})
        for (n, s) in T.programs:
            for scope in [s] + [x for x in T.scopes if x.startswith(s + "/") or (s == "" and x)]:
                if T.program(n, scope) is not T.programs[(n, s)]:
                    continue
                for sk in skins:
                    bad += ["%s at %s in %s+%s: %r reads back as %r" % (n, scope, v, sk, line, got)
                            for line, got, want in round_trip(T, n, scope, v, sk)]
    return bad


def most_misses(T, name, line):
    """Words in a Most Derpish line that no row maps (Will, 2026-12-22): unskin it, and if it doesn't read back as a
    step, return the words that neither the voice's own sentences, the skin's rows nor the lexicon know. Each one is a
    hint of where Derpish may need to grow; log it in rows/most-misses.csv."""
    rows = skin_rows(T, name)
    voice = rows[0]["voice"] if rows else "little"
    plain = unskin(T, name, [line])[0]
    known = set(T.lexicon)
    for (v, _), r in T.voices.items():
        if v == voice:
            known |= {w.lower() for w in TOKEN.findall(r["says"])}
    for r in rows:
        known |= {w.lower() for w in TOKEN.findall(r["from"] + " " + r["to"])}
    text = re.sub(r'\*[^*]*\*|"[^"]*"|\[[^\]]*\]', " ", plain)
    out = []
    for w in TOKEN.findall(text):
        if not (stems(w) & known) and w not in out:
            out.append(w)
    return out


def unskin(T, name, lines):
    rows = skin_rows(T, name)
    if not rows:
        raise KeyError("unknown skin: %r" % (name,))
    kid_off = any(r["from"] == "@kidwords" and r["to"] == "off" for r in rows)
    out = []
    for line in lines:
        end = [r["to"] for r in rows if r["from"] == "@end"]
        if end and line.endswith(" " + end[-1]):
            line = line[:-len(end[-1]) - 1]
        for r in reversed(rows):
            if r["from"].startswith("^"):
                if line.startswith(r["to"]):
                    line = r["from"][1:] + line[len(r["to"]):]
            elif r["from"] == "@overreg":
                if not kid_off:
                    line = _overreg(T, r["to"].split("|"), line, back=True)
            elif r["from"] not in ("@end", "@kidwords"):
                line = _swap_outside(line, r["to"], r["from"])
        out.append(line)
    return out


def used(T, program, scope, seen=None):
    """Every program, context key and name a program reaches at a scope, depth first, each once."""
    seen = seen if seen is not None else {"programs": [], "ctx": [], "names": []}
    p = T.program(program, scope)
    key = (p["program"], p["scope"])
    if key in seen["programs"]:
        return seen
    seen["programs"].append(key)
    for t in p["takes"].split("|"):
        if t not in seen["names"]:
            seen["names"].append(t)
    for s in T.steps.get(key, []):
        if s["name"] not in seen["names"]:
            seen["names"].append(s["name"])
        slots, _ = T.slots(s["word"], scope)
        if T.word(s["word"], scope)[0] == "program":
            used(T, s["word"], scope, seen)
        for a, sl in zip(s["args"].split("|") if s["args"] else [], slots):
            if arg_kind(a) == "ctx" and a[1:] not in seen["ctx"]:
                seen["ctx"].append(a[1:])
            elif arg_kind(a) == "name" and sl == "program" and T.program(a, scope):
                used(T, a, scope, seen)
    return seen


def explain(T, program, scope=None):
    if scope is None:
        scope = min((s for (n, s) in T.programs if n == program), key=lambda s: s.count("/"))
    p = T.program(program, scope)
    out = ["### %s" % program, ""]
    path = " > ".join(scope.split("/")) if scope else "everywhere"
    out.append("At **%s**%s %s" % (path, (": " + T.scopes[scope]["says"]) if scope in T.scopes else ".", p["about"]))
    out.append("")
    out.append("It takes %s and gives %s." % (" and ".join("*%s*" % t for t in p["takes"].split("|")),
                                               " and ".join("*%s*" % g for g in p["gives"].split("|"))))
    out.append("")
    out += render_steps(T, program, scope)
    u = used(T, program, scope)
    inner = [k for k in u["programs"][1:]]
    if inner:
        out += ["", "**The words it uses, as they are here:**"]
        for name, defscope in inner:
            q = T.programs[(name, defscope)]
            out += ["", "*%s* (set at %s): %s" % (name, defscope, q["about"]), ""]
            out += ["    " + line for line in render_steps(T, name, scope)]
    rows = [(k, T.ctx(k, scope)) for k in u["ctx"]]
    if rows:
        out += ["", "**Set higher up:**", ""]
        for k, r in rows:
            out.append("- *%s* is %s, set at %s (%s)." % (k, show(ctx_value(r)) if r else "not set here", r["scope"] if r else "-", r["source"] if r else "-"))
    meant = [(n, T.term(n, scope)) for n in u["names"] + u["ctx"]]
    meant = [(n, t) for n, t in meant if t]
    if meant:
        out += ["", "**What the names mean here:**", ""]
        for n, t in meant:
            out.append("- *%s*: %s" % (n, t["means"]))
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------------- words back to rows
def _arg_re(T, voice):
    here = re.escape(mark(T, voice, "@here")).replace(re.escape("{v}"), r"[^\[\]()]*")
    lower = re.escape(mark(T, voice, "@lower"))
    return re.compile(r'^(?:\*([^*]+)\*(?: (%s|%s))?|("[^"]*")|(-?\d+))$' % (here, lower))


ARG = _arg_re(None, None)
# what one argument can look like in a sentence: a *name* (with its note in brackets), "text", or a number. Matching
# whole arguments, not any text, keeps a note such as "(here it is 5)" from being split at its own "is".
ARG_SHAPE = r'(\*[^*]+\*(?: (?:\([^()]*\)|\[[^\[\]]*\]))?|"[^"]*"|-?\d+)'


def parse_step(T, prog, scope, line, names, voice=None):
    """One numbered sentence back to (name, word, args). Every reading that fits is returned, so a check can insist on
    exactly one."""
    frame = re.escape(mark(T, voice, "@line"))
    frame = frame.replace(re.escape("{n}"), r"\d+").replace(re.escape("{name}"), r"([^*]+)").replace(re.escape("{body}"), "(.*)")
    m = re.match("^" + frame + "$", line)
    if not m:
        return []
    name, body = m.groups()
    arg_re = ARG if voice is None else _arg_re(T, voice)
    cands = [(w, voice_says(T, w, scope, voice)[1]) for w in T.words]
    if voice is None:
        cands.extend(T.historical_readings)
    cands += [(n, voice_says(T, n, scope, voice)[1]) for (n, s), r in T.programs.items() if T.program(n, scope) is r]
    found = []
    for w, says in cands:
        order = [int(x) for x in re.findall(r"\{(\d)\}", says)]
        pat = "^" + re.sub(r"\\\{(\d)\\\}", lambda m: ARG_SHAPE, re.escape(says)) + "$"
        mm = re.match(pat, body)
        if not mm:
            continue
        by_slot = {}
        consistent = True
        for slot_idx, g in zip(order, mm.groups()):
            if slot_idx in by_slot and by_slot[slot_idx] != g:
                consistent = False
                break
            by_slot[slot_idx] = g
        if not consistent:
            continue
        groups = [by_slot[k] for k in sorted(by_slot)]
        args, ok = [], True
        for g in groups:
            am = arg_re.match(g)
            if not am:
                ok = False
                break
            if am.group(1) is not None:
                args.append(("@" if am.group(2) else "") + am.group(1))
            else:
                args.append(am.group(3) or am.group(4))
        if ok:
            found.append((name, w, "|".join(args)))
    return found


def round_trip(T, program, scope, voice=None, skin_name=None):
    """[(sentence, readings, expected)] for every step whose sentence does not read back as exactly its own row."""
    p = T.program(program, scope)
    rows = T.steps.get((p["program"], p["scope"]), [])
    names = set(p["takes"].split("|")) | {s["name"] for s in rows}
    bad = []
    lines = render_steps(T, program, scope, voice)
    if skin_name:
        lines = unskin(T, skin_name, skin(T, skin_name, lines))
    for line, s in zip(lines, rows):
        got = parse_step(T, p, scope, line, names, voice)
        want = (s["name"], s["word"], s["args"])
        if got != [want]:
            bad.append((line, got, want))
    return bad


# ---------------------------------------------------------------------------------------------------- the plain-English core
TOKEN = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def stems(w):
    w = w.lower().strip("'")
    out = {w}
    for suf, rep in (("'s", ""), ("s'", "s"), ("ies", "y"), ("es", ""), ("s", ""), ("ed", ""), ("ed", "e"), ("d", ""),
                     ("ing", ""), ("ing", "e"), ("er", ""), ("est", ""), ("ly", "")):
        if w.endswith(suf) and len(w) > len(suf) + 1:
            out.add(w[: -len(suf)] + rep)
    return out


def outside_core(T, text, scope=None):
    """Words in `text` that are neither in the lexicon nor part of a term set at the scope or above. Quoted text,
    [here: ...] values, *names* checked separately, numbers and dates are data, not words."""
    allowed = set(T.lexicon)
    for (s, term), r in T.terms.items():
        if scope is None or s in T.chain(scope):
            allowed |= {w.lower() for w in TOKEN.findall(term)}
    text = re.sub(r'"[^"]*"|\[here: [^\]]*\]|\([^)]*\)$', " ", text)
    bad = []
    for w in TOKEN.findall(text):
        if not (stems(w) & allowed) and w not in bad:
            bad.append(w)
    return bad


# ---------------------------------------------------------------------------------------------------- distinguish
def spaces(kind, start=D(2024, 1, 1), days=70):
    if kind == "days":
        for i in range(days * 6):
            yield {"day": start + dt.timedelta(days=i)}
    elif kind == "spans":
        # a one-row history: every span inside the first `days` days, shortest first
        for length in range(1, days):
            for i in range(days - length + 1):
                a = start + dt.timedelta(days=i)
                b = a + dt.timedelta(days=length - 1)
                yield {"rows": [{"span_start": a.isoformat(), "span_end": b.isoformat(), "status": "A",
                                 "span_end_exclusive": (b + dt.timedelta(days=1)).isoformat()}]}
    elif kind == "lines":
        for length in range(1, days):
            for i in range(days - length + 1):
                a = start + dt.timedelta(days=i)
                b = a + dt.timedelta(days=length - 1)
                for cents in ("1.00", "1.01", "-1.01"):
                    yield {"line": {"service_from": a.isoformat(), "service_to": b.isoformat(), "paid_amt": cents,
                                    "svc_from": a.strftime("%m/%d/%Y"), "svc_to": b.strftime("%m/%d/%Y"), "paid": cents,
                                    "from_dt": a.isoformat(), "thru_dt": b.isoformat(), "paid_delta": cents}}


def distinguish(T, a, b, scope_a, scope_b, space, limit=200000):
    """The first input (smallest first) on which program a at scope_a and program b at scope_b give different
    answers, or None after searching `limit` inputs. A None is bounded evidence, not proof they agree."""
    n = 0
    for x in spaces(space):
        n += 1
        if n > limit:
            break
        ra, rb = _pick(run(T, a.split(":")[0], scope_a, x), a), _pick(run(T, b.split(":")[0], scope_b, x), b)
        if ra != rb:
            return {"input": x, "a": ra, "b": rb, "searched": n}
    return {"input": None, "searched": n}


def _pick(v, name):
    """'member months:middle months' picks one of a program's answers."""
    return v[name.split(":", 1)[1]] if ":" in name else v


def say_difference(T, a, b, scope_a, scope_b, found):
    if found["input"] is None:
        return "No difference in the %d cases searched; that is not proof they always agree." % found["searched"]
    x = found["input"]
    if "day" in x:
        what = "the day %s" % x["day"]
    elif "rows" in x:
        r = x["rows"][0]
        what = "cover from %s to %s, both counted" % (r["span_start"], r["span_end"])
    else:
        r = x["line"]
        what = "a line from %s to %s for %s" % (r["service_from"], r["service_to"], r["paid_amt"])
    la = a if scope_a == scope_b else "%s (at %s)" % (a, scope_a)
    lb = b if scope_a == scope_b else "%s (at %s)" % (b, scope_b)
    return "On %s, *%s* gives %s, but *%s* gives %s (case %d of those searched, smallest first)." % (
        what, la, show_any(found["a"]), lb, show_any(found["b"]), found["searched"])


def show_any(v):
    if isinstance(v, collections.abc.Mapping):
        return "; ".join("%s: %s" % (k, show_any(x)) for k, x in v.items()) or "nothing"
    return show(v)


# ---------------------------------------------------------------------------------------------------- nests
LEVELS = ["day level", "week level", "month level", "quarter level", "year level"]


def nests(T, start=D(2020, 1, 1), end=D(2030, 12, 31)):
    """For each pair of calendar levels, does the lower one sit wholly inside the higher one? Worked out by search,
    not by a hand-kept list: two days with the same lower value and different higher values prove it does not."""
    days = days_from(start, end)
    vals = {lv: [run(T, lv, "calendar", {"day": d}) for d in days] for lv in LEVELS}
    out = []
    for c in LEVELS:
        for p in LEVELS:
            if c == p:
                continue
            seen, witness = {}, None
            for d, cv, pv in zip(days, vals[c], vals[p]):
                if cv in seen and seen[cv][1] != pv:
                    witness = (seen[cv][0], d)
                    break
                seen.setdefault(cv, (d, pv))
            out.append({"child": c, "parent": p, "nests": witness is None,
                        "witness": "" if witness is None else "%s and %s" % (witness[0], witness[1])})
    return out


# ---------------------------------------------------------------------------------------------------- checks
def registers():
    """The two registers (rows/registers.csv, Will 2026-12-19): Derpish in the little voice (a smart alien still
    learning English, core words only) and High Derpish in the butler voice (verbose English that reads back exactly)."""
    with open(os.path.join(HERE, "rows", "registers.csv"), newline="") as f:
        return list(csv.DictReader(f))


def check(T, only=None):
    """[(id, ok, detail)] for every row in rows/checks.csv (or only the ids in `only`)."""
    res = []
    for c in T.checks:
        if only is not None and c["id"] not in only:
            continue
        cid, kind = c["id"], c["kind"]
        bad = []
        if kind == "tier_readme":
            with open(os.path.join(HERE, "README.md"), encoding="utf-8", newline="") as f:
                text = f.read()
            try:
                if text != tier_readme(T, text):
                    bad.append("README tier line is stale. Run python modules/derpish/derpish.py build")
            except ValueError as exc:
                bad.append(str(exc))
        elif kind == "lexicon":
            for w, r in T.words.items():
                bad += ["word %r: %s" % (w, x) for x in outside_core(T, re.sub(r"\{\d\}", " ", r["says"]))]
            for (n, s), r in T.programs.items():
                for field in ("program", "about", "says", "takes", "gives"):
                    bad += ["program %r at %s, %s: %s" % (n, s, field, x)
                            for x in outside_core(T, re.sub(r"\{\d\}", " ", r[field]), s)]
            for (n, s), rows in T.steps.items():
                for r in rows:
                    bad += ["step %r of %r: %s" % (r["name"], n, x) for x in outside_core(T, r["name"], s)]
            for (s, k), r in T.context.items():
                bad += ["context %r at %s: %s" % (k, s, x) for x in outside_core(T, k, s)]
            for s, r in T.scopes.items():
                bad += ["scope %s: %s" % (s, x) for x in outside_core(T, r["says"] + " " + s, s)]
        elif kind == "terms":
            for (s, t), r in T.terms.items():
                lex = set(T.lexicon)
                for x in TOKEN.findall(re.sub(r'"[^"]*"', " ", r["means"])):
                    near = {w.lower() for (ss, tt) in T.terms if ss in T.chain(s) for w in TOKEN.findall(tt)}
                    if not (stems(x) & (lex | near)):
                        bad.append("term %r at %s uses %r" % (t, s, x))
        elif kind == "round_trip":
            for (n, s) in T.programs:
                for scope in [s] + [x for x in T.scopes if x.startswith(s + "/") or (s == "" and x)]:
                    if T.program(n, scope) is not T.programs[(n, s)]:
                        continue
                    bad += ["%s at %s: %r reads back as %r" % (n, scope, line, got) for line, got, want in round_trip(T, n, scope)]
        elif kind == "resolves":
            for (n, s), rows in T.steps.items():
                if (n, s) not in T.programs:
                    bad.append("steps for %r at %s have no program row" % (n, s))
                    continue
                p = T.programs[(n, s)]
                names = set(p["takes"].split("|"))
                for r in rows:
                    try:
                        slots, _ = T.slots(r["word"], s)
                    except KeyError as e:
                        bad.append(str(e))
                        continue
                    args = r["args"].split("|") if r["args"] else []
                    if len(args) != len(slots):
                        bad.append("%s step %s: %s takes %d, given %d" % (n, r["step"], r["word"], len(slots), len(args)))
                    names.add(r["name"])
                for g in p["gives"].split("|"):
                    if g not in names:
                        bad.append("%s at %s gives %r, which no step makes" % (n, s, g))
        elif kind == "sourced":
            for (s, k), r in T.context.items():
                if not r["source"].strip():
                    bad.append("context %r at %s has no source" % (k, s))
            for (n, s), r in T.programs.items():
                if not r["source"].strip():
                    bad.append("program %r at %s has no source" % (n, s))
        elif kind == "examples":
            for w, r in T.words.items():
                if not r["example"].strip():
                    bad.append("word %r has no example" % w)
        elif kind == "unique_sentences":
            pats = {}
            for w, r in T.words.items():
                key = re.sub(r"\{\d\}", "{}", r["says"])
                if key in pats:
                    bad.append("%r and %r say the same thing" % (w, pats[key]))
                pats[key] = w
        elif kind == "voices":
            open_words = {r["voice"] for r in registers() if r["words"] == "open"}
            for (v, w), r in T.voices.items():
                if v in open_words:
                    continue  # the butler register may use any English word; it must still read back (below)
                bad += ["voice %s, %s: %s" % (v, w, x) for x in outside_core(T, re.sub(r"\{\w+\}", " ", r["says"]))]
            for r in T.skins:
                bad += ["skin %s: %s" % (r["skin"], x) for x in outside_core(T, r["to"])]
            for v in sorted({v for v, _ in T.voices}):
                missing = [w for w in T.words if (v, w) not in T.voices]
                bad += ["voice %s has no sentence for %r" % (v, w) for w in missing]
                pats = {}
                for w in T.words:
                    if (v, w) in T.voices:
                        key = re.sub(r"\{\d\}", "{}", T.voices[(v, w)]["says"])
                        if key in pats:
                            bad.append("voice %s: %r and %r say the same thing" % (v, w, pats[key]))
                        pats[key] = w
                if missing:
                    continue
                skins = [None] + sorted({r["skin"] for r in T.skins if r["voice"] == v})   # Most skins: most_round_trip, run once
                for (n, s) in T.programs:
                    for scope in [s] + [x for x in T.scopes if x.startswith(s + "/") or (s == "" and x)]:
                        if T.program(n, scope) is not T.programs[(n, s)]:
                            continue
                        for sk in skins:
                            bad += ["%s at %s in %s%s: %r reads back as %r" % (n, scope, v, "+" + sk if sk else "", line, got)
                                    for line, got, want in round_trip(T, n, scope, v, sk)]
            bad += word_round_trip(T, include_most=False)
        elif kind == "tiny_kaiju":
            for w, rs in sorted(T.t9_exception_conflicts.items()):
                bad.append("t9-exceptions.csv lists %r %d times: one row per word" % (w, len(rs)))
            for w, r in sorted(T.t9_exceptions.items()):
                if w not in T.words:
                    bad.append("t9-exceptions.csv names unknown core word %r" % w)
                if not (r.get("reason") or "").strip() or not (r.get("handoff") or "").strip():
                    bad.append("t9-exceptions.csv row %r must state handoff and reason" % w)
            for a in _csv("activities.csv", T.rows):
                if a["status"] != "covered" or (a.get("pack") and a["pack"] not in T.packs):
                    continue   # an activity a pack covers is checked whenever that pack is loaded
                p = T.program(a["program"], a["scope"])
                if p is None:
                    bad.append("activity %r: no program %r at %s" % (a["activity"], a["program"], a["scope"]))
                    continue
                for st, line in zip(T.steps.get((p["program"], p["scope"]), []), render_steps(T, a["program"], a["scope"], "little")):
                    n = len(re.sub(r'[*"()]', " ", line).split())
                    if n > TINY_WORDS and st["word"] not in T.t9_exceptions:
                        bad.append("activity %r: %d words in %r" % (a["activity"], n, line))
            for (n, s) in T.programs:
                for st, line in zip(T.steps.get((n, s), []), render_steps(T, n, s, "little")):
                    k = len(re.sub(r'[*"()]', " ", line).split())
                    if k > TINY_WORDS and st["word"] not in T.t9_exceptions:
                        bad.append("%s at %s: %d words in %r" % (n, s, k, line))
        elif kind == "expansions":
            for n, r in expansions(T).items():
                for sc in [x for x in r["scopes"].split("|") if x]:
                    if sc not in T.scopes:
                        bad.append("expansion %s names no scope %r" % (n, sc))
                k = knows_of(T, n)
                for (p, s) in T.programs:
                    if s in k:
                        for sc in [x for x in r["scopes"].split("|") if x and T.program(p, x) is T.programs[(p, s)]]:
                            lines = render_steps(T, p, sc, "little", k)
                            bad += ["expansion %s can't say %s at %s by itself: %r" % (n, p, sc, l) for l in lines if "Big one" in l]
        elif kind == "approved_programs":
            states = {f: {v for (ff, v) in T.program_states if ff == f} for f in ("approval", "origin", "data")}
            for a in states["approval"]:
                for d in states["data"]:
                    if (a, d) not in T.program_gate:
                        bad.append("program-gate.csv says nothing for a %s program on %s rows" % (a, d))
            for (a, d), rs in sorted(T.program_gate_conflicts.items()):
                bad.append("program-gate.csv has %d rows for a %s program on %s rows (%s): one row per pair, the gate "
                           "never picks by order" % (len(rs), a, d, "|".join(r["runs"] for r in rs)))
            for (f, v), rs in sorted(T.program_state_conflicts.items()):
                bad.append("program-states.csv names %s %s %d times: one row per state" % (f, v, len(rs)))
            for (n, sc), rs in sorted(T.program_conflicts.items()):
                bad.append("program %r at %s has rows that disagree on approval (%s)"
                           % (n, sc, "|".join(r.get("approval") or "unstated" for r in rs)))
            for (a, d), g in T.program_gate.items():
                if a not in states["approval"] or d not in states["data"] or g["runs"] not in ("yes", "no") or not g["why"]:
                    bad.append("program-gate.csv row %s on %s is not a known state with yes or no and a why" % (a, d))
            shelf = [("rows", r) for r in _csv("programs.csv", T.rows)]
            shelf += [(pk, r) for pk in sorted(os.listdir(PACKS)) for r in _csv("programs.csv", os.path.join(PACKS, pk))]
            for (n, sc), rs in sorted(_conflicts([r for _w, r in shelf], ("program", "scope"), ("approval",)).items()):
                bad.append("programs.csv: program %r at %s is written more than once with different approval (%s)"
                           % (n, sc, "|".join(r.get("approval") or "unstated" for r in rs)))
            for where, r in shelf:
                if r.get("approval") not in states["approval"] - {"unstated"}:
                    bad.append("%s: program %r at %s has approval %r" % (where, r["program"], r["scope"], r.get("approval")))
                if r.get("origin") not in states["origin"]:
                    bad.append("%s: program %r at %s has origin %r" % (where, r["program"], r["scope"], r.get("origin")))
                if r.get("approval") == "approved" and not r.get("approved_by"):
                    bad.append("%s: program %r at %s is approved but names no approved_by" % (where, r["program"], r["scope"]))
        res.append((cid, not bad, bad))
    return res


# ---------------------------------------------------------------------------------------------------- views
def build(T, out=os.path.join(HERE, "views")):
    os.makedirs(out, exist_ok=True)
    parts = ["# Derpish: every program in words", "",
             "Generated by `python modules/derpish/derpish.py build` from the rows; change the rows, not this file.", ""]
    shown = set()
    for (n, s) in sorted(T.programs, key=lambda k: (k[1].count("/"), k[1], k[0])):
        if n in shown:
            continue
        shown.add(n)
        scopes = [s] + sorted(x for x in T.scopes if x.startswith(s + "/") and x.count("/") == 2)
        for sc in scopes if s == "healthcare" and n in ("member months", "stay money by month") else [s]:
            parts += [explain(T, n, sc), ""]
    with open(os.path.join(out, "EXPLAIN.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    with open(os.path.join(out, "nests.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["child", "parent", "nests", "witness"], lineterminator="\n")
        w.writeheader()
        for r in nests(T):
            w.writerow(dict(r, nests="yes" if r["nests"] else "no"))
    ex = expansions(T)
    reached = {n: reach(T, n) for n in ex}
    with open(os.path.join(out, "expansions.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["expansion", "home", "programs", "terms", "own programs", "own terms", "own settings"])
        for n, r in ex.items():
            others = [set().union(*[reached[o][i] for o in ex if o != n]) for i in range(3)]
            p, t, c = reached[n]
            w.writerow([n, r["home"], len(p), len(t)] + ["|".join(sorted(x - o)) for x, o in zip((p, t, c), others)])
    with open(os.path.join(out, "ladder.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["rung", "program", "scope", "steps", "programs inside", "settings", "big words", "owners"])
        for r in ladder(T):
            w.writerow([r["rung"], r["program"], r["scope"], r["steps"], r["inside"], r["settings"], "|".join(r["big"]), "|".join(r["owners"])])
    with open(os.path.join(out, "promotions.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pattern", "proposed tier", "packs", "found in"])
        for sh, tier, places in propose_core(T):
            w.writerow([sh, tier, "|".join(sorted({o for o, _p, _s in places})), "|".join("%s @ %s" % (p, s) for _o, p, s in places)])
    with open(os.path.join(out, "pack-shelf.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["word", "pack", "version", "scope", "what"])
        for word, hits in sorted(pack_index().items()):
            for h in sorted(hits):
                w.writerow([word] + list(h))
    write_learn_js(T, os.path.join(out, "derpish-learn.js"))
    if out == os.path.join(HERE, "views"):
        import slices
        slices.build(T, os.path.join(out, "slices"))


def _slug(x):
    return re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")


def write_learn_js(T, path):
    """A small browser file, generated from the rows: window.DERPISH.understand(text) says which words of an ask are
    basic Derpish, which are not, and which packs cover those; window.DERPISH.learn(pack) gives that pack's rows and
    the kits (screen pieces) it brings, as kit:<name>. The Groovy studio calls these (thread: Studio suite)."""
    known = sorted({w.lower() for w in T.lexicon} | set(T.words) | {t for (_s, t) in T.terms} | {n for (n, _s) in T.programs})
    packs = {}
    for name in sorted(os.listdir(PACKS)):
        d = os.path.join(PACKS, name)
        if not os.path.isdir(d) or name.startswith(("_", "zz")):
            continue
        rows = [{"table": t[:-4], "row": r} for t in ("terms.csv", "programs.csv", "steps.csv", "context.csv", "scopes.csv")
                for r in _csv(t, d)]
        kits = [dict(u, id="kit:" + _slug(u["collection"])) for u in pack_ux(name)]
        packs[name] = {"info": pack_info(name), "rows": rows, "kits": kits}
    shelf = {w: sorted({h[0] for h in hits}) for w, hits in pack_index().items()}
    js = r"""// Generated by modules/derpish/derpish.py build from the rows. Change the rows, not this file.
(function (root) {
  var KNOWN = new Set(%s), SHELF = %s, PACKS = %s;
  function pat(w) { return new RegExp("(^|[^\\w])(" + w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")(?![\\w])", "gi"); }
  function understand(text, holding) {
    holding = holding || [];
    var low = String(text).toLowerCase(), rest = low, words = low.match(/[a-z][a-z'-]*/g) || [];
    var hits = [];
    Object.keys(SHELF).filter(function (w) { return !KNOWN.has(w); })
      .sort(function (a, b) { return b.length - a.length || (a < b ? -1 : a > b ? 1 : 0); })
      .forEach(function (w) {
        var re = pat(w.toLowerCase());
        if (re.test(rest)) {
          hits.push(w);
          rest = rest.replace(re, "$1 | ");
        }
      });
    var packs = [];
    hits.forEach(function (w) { SHELF[w].forEach(function (p) { if (packs.indexOf(p) < 0 && holding.indexOf(p) < 0) packs.push(p); }); });
    return { known: words.filter(function (w) { return KNOWN.has(w); }),
             unknown: hits.concat(words.filter(function (w) { return !KNOWN.has(w) && !hits.some(function (h) { return h.toLowerCase().indexOf(w) >= 0; }); })),
             packs: packs };
  }
  function learn(pack) { var p = PACKS[pack]; return p ? { pack: pack, info: p.info, rows: p.rows, kits: p.kits } : null; }
  root.DERPISH = { understand: understand, learn: learn, packs: function () { return Object.keys(PACKS); } };
  if (typeof module !== "undefined") module.exports = root.DERPISH;
})(typeof window !== "undefined" ? window : globalThis);
""" % (json.dumps(known), json.dumps(shelf, sort_keys=True), json.dumps(packs, sort_keys=True))
    with open(path, "w", encoding="utf-8") as f:
        f.write(js)


# ---------------------------------------------------------------------------------------------------- command line
def _jsonable(v):
    if isinstance(v, collections.abc.Mapping) and getattr(v, "_typed_groups", False):
        # JSON object keys are strings. Ordered pairs preserve key types and ties.
        return [[_jsonable(k), _jsonable(x)] for k, x in v.items()]
    if isinstance(v, Held):
        return {"held": v.note, "kind": v.kind}
    if isinstance(v, (D,)):
        return v.isoformat()
    if isinstance(v, dict):
        return {k: _jsonable(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, set)):
        return [_jsonable(x) for x in v]
    return v


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("explain"); e.add_argument("program"); e.add_argument("--scope")
    r = sub.add_parser("run"); r.add_argument("program"); r.add_argument("--scope", required=True); r.add_argument("--json", required=True)
    d = sub.add_parser("distinguish"); d.add_argument("a"); d.add_argument("b"); d.add_argument("--scope", default="healthcare")
    d.add_argument("--scope-b"); d.add_argument("--space", default="spans", choices=["days", "spans", "lines"])
    sub.add_parser("nests"); sub.add_parser("check"); sub.add_parser("build")
    a = ap.parse_args(argv)
    T = Language()
    if a.cmd == "explain":
        print(explain(T, a.program, a.scope))
    elif a.cmd == "run":
        x = json.loads(a.json)
        if "day" in x:
            x["day"] = D.fromisoformat(x["day"])
        print(json.dumps(_jsonable(run(T, a.program, a.scope, x)), indent=1))
    elif a.cmd == "distinguish":
        sb = a.scope_b or a.scope
        print(say_difference(T, a.a, a.b, a.scope, sb, distinguish(T, a.a, a.b, a.scope, sb, a.space)))
    elif a.cmd == "nests":
        for r in nests(T):
            print("%-14s inside %-14s %s %s" % (r["child"], r["parent"], "yes" if r["nests"] else "no ", r["witness"]))
    elif a.cmd == "check":
        fails = 0
        for cid, ok, bad in check(T):
            print("%s %s%s" % (cid, "ok" if ok else "FAIL", "" if ok else ": %d" % len(bad)))
            for b in bad[:40]:
                print("   ", b)
            fails += not ok
        return 1 if fails else 0
    elif a.cmd == "build":
        path = os.path.join(HERE, "README.md")
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        updated = tier_readme(T, text)
        build(T)
        if updated != text:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(updated)
        print("wrote views/EXPLAIN.md, views/nests.csv and views/slices/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
