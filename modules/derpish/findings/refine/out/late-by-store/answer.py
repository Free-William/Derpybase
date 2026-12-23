# Built from the Derpish rows of sketch late-by-store (findings/refine). The rows are the source.
# Decision fork:refine-late-by-store-late chose more-than-3-days: change the sketch's picks.csv and rerun to rebuild.
"""late orders by store at business/shop: written from Derpish rows by modules/derpish/compile.py. Change the rows, not this file."""

import calendar
import csv
import datetime as dt
import decimal
import fractions
import functools
import os
import re

D = dt.date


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
    t = (text or "").strip()
    m = re.fullmatch(r"(-?)(\d+)(?:\.(\d{1,2}))?", t)
    if not m:
        raise ValueError("%r is not an amount" % text)
    cents = int(m.group(2)) * 100 + int((m.group(3) or "0").ljust(2, "0"))
    return -cents if m.group(1) else cents


def days_from(a, b):
    out, d = [], a
    while d <= b:
        out.append(d)
        d += dt.timedelta(days=1)
    return out


def _day(d, what):
    """A day to work on, or a hold saying which one is missing (date words used to raise on a missing day)."""
    if d is None or isinstance(d, Held):
        return d if isinstance(d, Held) else Held("no day to take the %s of" % what, "missing")
    return d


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


def day_of_month(month, n):
    """Day n of a month written year-month. Past the month's end there is no such day (None, as before); a month or a
    day number that can't be read holds instead of raising (B35 month-end probe, 2026-12-19: 6 inputs raised)."""
    if isinstance(month, Held) or isinstance(n, Held):
        return month if isinstance(month, Held) else n
    if month is None or n is None:
        return Held("no month supplied" if month is None else "no day number supplied", "missing")
    try:
        y, m = (int(x) for x in str(month).split("-"))
        n = int(n)
        # monthrange accepts years outside the range of datetime.date.
        if not dt.MINYEAR <= y <= dt.MAXYEAR:
            return Held("no day %r of %r" % (n, month), "cannot judge")
        last = calendar.monthrange(y, m)[1]
    except (TypeError, ValueError, OverflowError, calendar.IllegalMonthError):
        return Held("no day %r of %r" % (n, month), "cannot judge")
    if n < 1:
        return Held("day %d of a month is not a day" % n, "cannot judge")
    return D(y, m, n) if n <= last else None


def share_out(amount, groups):
    keys = held_last(groups)
    total = sum(groups[k] for k in keys)
    if not keys or total == 0:
        return {}
    sign, a = (-1 if amount < 0 else 1), abs(amount)
    got = {k: a * groups[k] // total for k in keys}
    left = a - sum(got.values())
    for k in keys[:left]:
        got[k] += 1
    return {k: sign * v for k, v in got.items()}


def divided_by(a, b):
    """A rate. Dividing by zero can't be worked out, so it is held, never guessed; a held side stays held."""
    if isinstance(a, Held) or isinstance(b, Held):
        return a if isinstance(a, Held) else b
    if a is None or b is None:  # B35 null cents (Codex on BEAST): a missing side holds, as plus and minus do
        return Held("nothing on one side of divided by", "missing")
    return Held("divided by zero") if b == 0 else a / b


class Held:
    """An answer that could not be worked out, kept with its note (spec: held, not guessed)."""

    def __init__(self, note, kind=None):
        self.note, self.kind = note, kind   # kind: one of rows/unsure.csv (missing, cannot judge, ...) when said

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


def days_after(d, n):
    """The day n days after d (gap speedrun G2, 2026-12-19); past the last day there is, it holds."""
    try:
        return d + dt.timedelta(days=int(n))
    except (OverflowError, ValueError):
        return Held("no day %s days after %s" % (n, d), "cannot judge")


def _ends(xs, what, pick):
    if not xs:
        return Held("nothing to take the %s of" % what)
    for x in xs:
        if x is None:
            return Held("a missing one, so the %s is not known" % what, "missing")
        if isinstance(x, Held):
            return x
    return pick(xs)


def smallest_of(xs):
    """The smallest in a list (G6). A hold or a missing one travels: then nobody knows which is smallest."""
    return _ends(list(xs), "smallest", min)


def largest_of(xs):
    """The largest in a list (G6), holding as smallest of does."""
    return _ends(list(xs), "largest", max)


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


def rounded_to(x, places):
    """x rounded to so many places, halves away from zero as people round by hand (G10), not banker's rounding."""
    places = _count(places, "rounded to places")
    if isinstance(places, Held):
        return places
    try:
        if not isinstance(x, fractions.Fraction) and not decimal.Decimal(str(x)).is_finite():
            return Held("rounding needs a finite value", "cannot judge")
        if abs(places) > decimal.getcontext().Emax:
            return Held("places outside decimal range", "cannot judge")
        q = decimal.Decimal(1).scaleb(-places)
        return type(x)(decimal.Decimal(str(x)).quantize(q, rounding=decimal.ROUND_HALF_UP)) if not isinstance(x, fractions.Fraction) \
            else fractions.Fraction(decimal.Decimal(x.numerator) / decimal.Decimal(x.denominator)).limit_denominator(10 ** places)
    except (ArithmeticError, ValueError):
        return Held("rounding outside numeric range", "cannot judge")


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
    places = _count(places, "rounded %s to places" % way)
    if isinstance(places, Held):
        return places
    try:
        if not isinstance(x, fractions.Fraction) and not decimal.Decimal(str(x)).is_finite():
            return Held("rounding needs a finite value", "cannot judge")
        if abs(places) > decimal.getcontext().Emax:
            return Held("places outside decimal range", "cannot judge")
        q = decimal.Decimal(1).scaleb(-places)
        out = decimal.Decimal(str(x)).quantize(q, rounding=decimal.ROUND_FLOOR if way == "down" else decimal.ROUND_CEILING)
        return int(out) if places <= 0 else type(x)(out) if isinstance(x, float) else float(out)
    except (ArithmeticError, ValueError):
        return Held("rounding outside numeric range", "cannot judge")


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
        k = fractions.Fraction(str(x)) / fractions.Fraction(str(n))
        if way == "nearest":  # R32: nearest five minutes, nearest quarter; a half goes away from zero, as people round by hand
            whole = int((decimal.Decimal(k.numerator) / decimal.Decimal(k.denominator)).quantize(1, rounding=decimal.ROUND_HALF_UP))
        else:
            whole = -((-k.numerator) // k.denominator) if way == "up" else k.numerator // k.denominator
        out = whole * fractions.Fraction(str(n))
        return int(out) if out.denominator == 1 else float(out)
    except (ArithmeticError, ValueError):
        return Held("rounding outside numeric range", "cannot judge")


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


def is_allowed(who, act):
    """Whether who may do act (R35, held-out f4: "only the duty manager may change it" was the biggest loss). An act
    with no only field is anyone's; one with only names who may (one or a list)."""
    if isinstance(act, Held):
        return act
    only = act.get("only") if isinstance(act, dict) else None
    if only is None:
        return True
    return who in (only if isinstance(only, (list, tuple, set)) else [only])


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


def _both(a, b):
    if (a is False or (not isinstance(a, Held) and not a)) or (b is False or (not isinstance(b, Held) and not b)):
        return False
    return a if isinstance(a, Held) else b if isinstance(b, Held) else True


def _any_of(a, b):
    if (a and not isinstance(a, Held)) or (b and not isinstance(b, Held)):
        return True
    return a if isinstance(a, Held) else b if isinstance(b, Held) else False


def _held2(f, what):
    """A two-sided word that holds when a side is missing or held, instead of raising (so both / any of can follow
    their own rule: a known no or yes still decides; the metal thread's finding, 2026-12-18)."""
    def g(r, a, b):
        for x in (a, b):
            if isinstance(x, Held):
                return x
            if x is None:
                return Held("nothing on one side of %s" % what, "missing")
        return f(a, b)
    return g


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


def whole_field(x, name):
    """A field that must be a whole number (B35 input gate, Codex on BEAST): blank or absent holds as missing, and
    anything else that isn't an exact whole number (text '01', 1.0, yes/no) holds, naming the field and the value,
    before any sum can quietly use it."""
    if isinstance(x, Held):
        return x
    if isinstance(x, dict) and name not in x:
        mismatch = field_spelling(x, name)
        if mismatch is not None:
            return mismatch
    if not isinstance(x, dict) or name not in x or x[name] is None:
        return Held("%s is blank" % name, "missing")
    v = x[name]
    if type(v) is not int or abs(v) >= 2 ** 63:
        return Held("%s %r is not a whole number" % (name, v), "cannot judge")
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


def add_up(xs):
    """Sum a list of numbers, propagating the first Held or missing item cleanly."""
    if isinstance(xs, Held):
        return xs
    if xs is None:
        return Held("nothing to add up", "missing")
    total = 0
    for x in xs:
        if isinstance(x, Held):
            return x
        if x is None:
            return Held("a missing value in add up", "missing")
        total = total + x
    return total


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
        if isinstance(x, dict) and isinstance(y, dict):
            # Equal maps may also have distinct keys (a pile keyed by True vs 1).
            keys = {key: key for key in y}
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


__both = _both
__any_of = _any_of
___held2 = _held2
___held3 = _held3


def groups_by(xs, key):
    out = {}
    for x in xs:
        out.setdefault(key(x), []).append(x)
    return {k: out[k] for k in held_last(out)}


def late_orders_by_store(orders):
    """Refined from sketch late-by-store (late orders by store of {1}, set at business/shop)"""
    def __store_of_one(one):
        """Refined from sketch late-by-store (store of one of {1}, set at business/shop)"""
        # *answer* is the "store" of *one*.
        @functools.cache
        def _answer():
            return _field(one, 'store')
        return _answer()
    def __how_many_of_the_orders_are_late(orders):
        """Refined from sketch late-by-store (how many of the orders are late of {1}, set at business/shop)"""
        def __late(order):
            """Refined from sketch late-by-store (late of {1}, set at business/shop)"""
            # *wait* is the "days to ship" of *order*.
            @functools.cache
            def _wait():
                return _field(order, 'days to ship')
            # *answer* is whether *wait* is more than 3.
            @functools.cache
            def _answer():
                return ___held2(lambda a, b: a > b, 'more than')(None, _wait(), 3)
            return _answer()
        # *answer ~1* is those of *orders* for which *late*.
        @functools.cache
        def _answer_1__h46b2632b():
            return [x for x in orders if __late(x)]
        # *answer* is how many there are in *answer ~1*.
        @functools.cache
        def _answer():
            return len(_answer_1__h46b2632b())
        return _answer()
    # *answer: piles* is *orders* put into groups by *store of one*, earliest group first.
    @functools.cache
    def _answer_piles__h22cd2768():
        return groups_by(orders, __store_of_one)
    # *answer* is *how many of the orders are late* for each pile of *answer: piles*.
    @functools.cache
    def _answer():
        return {k: __how_many_of_the_orders_are_late(v) for k, v in _answer_piles__h22cd2768().items()}
    return _answer()


answer = late_orders_by_store
