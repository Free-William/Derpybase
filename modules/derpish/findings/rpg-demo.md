# The RPG demo: a rules helper and a riverbank companion

**Rules:** the [Ironsworn SRD](https://www.ironswornrpg.com) by **Shawn Tomkin**, the free game of perilous quests (CC BY 4.0). Every rule here is his, put into Derpish rows. This demo is not affiliated with or endorsed by him.
**World:** *[The Wind in the Willows](https://www.gutenberg.org/ebooks/289)* by **Kenneth Grahame** (1908, public domain): the River Bank, the Wild Wood, Ratty, Mole, Badger and Toad.

Two helpers, one table: the **rules helper** reads the dice in plain Derpish, and **Ratty**, a companion who talks, says the same rows in his own voice. Neither pack is loaded until an ask needs it.

## 1. "Ratty, I want to row across the river tonight to find Badger's house in the Wild Wood. I rolled a 5 on the action die, my edge is 2, and the challenge dice show 3 and 8."

**Packs pulled in:** ironsworn, willows

**The ask, in pieces:** [1] I want to row across the river tonight to find Badger's house in the Wild Wood / [2] I rolled a 5 on the action die / [3] my edge is 2 / [4] the challenge dice show 3 and 8

**In the world:** is the Wild Wood risky? yes, so it means facing danger.

**Ratty, before the roll:** *answer* is yes: the Wild Wood is risky. — says Ratty.

**The rules helper thinks** (`action roll`, in Derpish):

```
1. *die*: *roll*, its "action die".
2. *stat*: *roll*, its "stat".
3. *adds*: *roll*, its "adds".
4. *with stat*: *die* and *stat* added.
5. *total*: *with stat* and *adds* added.
6. *score*: the smaller one of *total* and *highest score* [here: 10].
7. *first*: *roll*, its "challenge one".
8. *second*: *roll*, its "challenge two".
9. *over first*: *first* and 1 added.
10. *over second*: *second* and 1 added.
11. *beats first*: yes if *score* is *over first* or more.
12. *beats second*: yes if *score* is *over second* or more.
13. *with first*: if *beats second*, then *strong* [here: strong hit], if not, then *weak* [here: weak hit].
14. *without first*: if *beats second*, then *weak* [here: weak hit], if not, then "miss".
15. *answer*: if *beats first*, then *with first*, if not, then *without first*.
```

**It works out:** *die* = 5; *stat* = 2; *with stat* = 7; *adds* = no; *total* = 7; *score* = 7; *first* = 3; *over first* = 4; *beats first* = yes; *second* = 8; *over second* = 9; *beats second* = no; *with first* = weak hit; *answer* = weak hit

**Rules helper:** *answer* is "weak hit". Face Danger says: a cost.

**Ratty says:** *answer* is "weak hit": a cost. — says Ratty.

## 2. "Ratty, let's take the boat down the River to Toad Hall for lunch."

**Packs pulled in:** none new (already loaded)

**The ask, in pieces:** [1] let's take the boat down the River to Toad Hall for lunch

**In the world:** is Toad Hall risky? no: no roll needed.

**Ratty says:** *answer* is no: Toad Hall is safe, no dice. — says Ratty.

## 3. "I try again with Ratty helping, he adds 1. Action die 4, edge 2, challenge dice 7 and 7."

**Packs pulled in:** none new (already loaded)

**The ask, in pieces:** [1] I try again with Ratty helping / [2] he adds 1 / [3] Action die 4 / [4] edge 2 / [5] challenge dice 7 and 7

**In the world:** is the Wild Wood risky? yes, so it means facing danger.

**Ratty, before the roll:** *answer* is yes: the Wild Wood is risky. — says Ratty.

**The rules helper thinks** (`action roll`, in Derpish):

```
1. *die*: *roll*, its "action die".
2. *stat*: *roll*, its "stat".
3. *adds*: *roll*, its "adds".
4. *with stat*: *die* and *stat* added.
5. *total*: *with stat* and *adds* added.
6. *score*: the smaller one of *total* and *highest score* [here: 10].
7. *first*: *roll*, its "challenge one".
8. *second*: *roll*, its "challenge two".
9. *over first*: *first* and 1 added.
10. *over second*: *second* and 1 added.
11. *beats first*: yes if *score* is *over first* or more.
12. *beats second*: yes if *score* is *over second* or more.
13. *with first*: if *beats second*, then *strong* [here: strong hit], if not, then *weak* [here: weak hit].
14. *without first*: if *beats second*, then *weak* [here: weak hit], if not, then "miss".
15. *answer*: if *beats first*, then *with first*, if not, then *without first*.
```

**It works out:** *die* = 4; *stat* = 2; *with stat* = 6; *adds* = yes; *total* = 7; *score* = 7; *first* = 7; *over first* = 8; *beats first* = no; *second* = 7; *over second* = 8; *beats second* = no; *without first* = miss; *answer* = miss

**Rules helper:** *answer* is "miss", and the challenge dice match, so a twist is coming. Face Danger says: pay the price.

**Ratty says:** *answer* is "miss" and a twist: pay the price. — says Ratty.

## The code the words write

The rules helper's `action roll`, written out from the same rows:

```python
"""action roll at games/ironsworn: written from Derpish rows by modules/derpish/compile.py. Change the rows, not this file."""

import calendar
import csv
import datetime as dt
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


def month_of(d):
    return "%04d-%02d" % (d.year, d.month)


def day_of_month(month, n):
    y, m = (int(x) for x in month.split("-"))
    return D(y, m, n) if n <= calendar.monthrange(y, m)[1] else None


def share_out(amount, groups):
    keys = sorted(groups)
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


__both = _both
__any_of = _any_of
___held2 = _held2


def groups_by(xs, key):
    out = {}
    for x in xs:
        out.setdefault(key(x), []).append(x)
    return {k: out[k] for k in sorted(out)}


def action_roll(roll):
    """Add your stat and adds to the action die, never more than 10. Beat both challenge dice for a strong hit, one for a weak hit, and neither for a miss; a tie goes to the challenge die. (how {1} turns out, set at games/ironsworn)"""
    # *die* is the "action die" of *roll*.
    @functools.cache
    def _die():
        return roll['action die']
    # *stat* is the "stat" of *roll*.
    @functools.cache
    def _stat():
        return roll['stat']
    # *adds* is the "adds" of *roll*.
    @functools.cache
    def _adds():
        return roll['adds']
    # *with stat* is *die* plus *stat*.
    @functools.cache
    def _with_stat():
        return ___held2(lambda a, b: a + b, 'plus')(None, _die(), _stat())
    # *total* is *with stat* plus *adds*.
    @functools.cache
    def _total():
        return ___held2(lambda a, b: a + b, 'plus')(None, _with_stat(), _adds())
    # *score* is the smaller of *total* and *highest score* [here: 10].
    @functools.cache
    def _score():
        return ___held2(min, 'smaller of')(None, _total(), (10))
    # *first* is the "challenge one" of *roll*.
    @functools.cache
    def _first():
        return roll['challenge one']
    # *second* is the "challenge two" of *roll*.
    @functools.cache
    def _second():
        return roll['challenge two']
    # *over first* is *first* plus 1.
    @functools.cache
    def _over_first():
        return ___held2(lambda a, b: a + b, 'plus')(None, _first(), 1)
    # *over second* is *second* plus 1.
    @functools.cache
    def _over_second():
        return ___held2(lambda a, b: a + b, 'plus')(None, _second(), 1)
    # *beats first* is whether *score* is at least *over first*.
    @functools.cache
    def _beats_first():
        return ___held2(lambda a, b: a >= b, 'at least')(None, _score(), _over_first())
    # *beats second* is whether *score* is at least *over second*.
    @functools.cache
    def _beats_second():
        return ___held2(lambda a, b: a >= b, 'at least')(None, _score(), _over_second())
    # *with first* is *strong* [here: strong hit] when *beats second*, and if not, *weak* [here: weak hit].
    @functools.cache
    def _with_first():
        return ((_beats_second()) if isinstance((_beats_second()), Held) else (('strong hit')) if (_beats_second()) else (('weak hit')))
    # *without first* is *weak* [here: weak hit] when *beats second*, and if not, "miss".
    @functools.cache
    def _without_first():
        return ((_beats_second()) if isinstance((_beats_second()), Held) else (('weak hit')) if (_beats_second()) else ('miss'))
    # *answer* is *with first* when *beats first*, and if not, *without first*.
    @functools.cache
    def _answer():
        return ((_beats_first()) if isinstance((_beats_first()), Held) else (_with_first()) if (_beats_first()) else (_without_first()))
    return _answer()


answer = action_roll
```

## Credits

- **Shawn Tomkin**, *Ironsworn* (Tomkin Press). The SRD is CC BY 4.0: [ironswornrpg.com](https://www.ironswornrpg.com). Rules used: the action roll, matches, Face Danger, companions.
- **Kenneth Grahame**, *The Wind in the Willows* (1908), public domain: [Project Gutenberg](https://www.gutenberg.org/ebooks/289).
- The Rat's voice here is ours, written to be warm and plain. His words in the book are Grahame's.
- No pictures yet: E. H. Shepard's 1931 drawings for the book are not public domain everywhere, so we left them out rather than guess. A thumbnail goes here once we find one that is free to share.
- Checked before use: no controversy found for either creator that fails the Mister Rogers test.
