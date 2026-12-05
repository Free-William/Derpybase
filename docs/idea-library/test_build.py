#!/usr/bin/env python3
"""Each known-bad library must be refused by build.check; the real rows must pass."""
import copy, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build

ideas, pairs, trend, short = (build.rows(n) for n in ("ideas.csv", "pairings.csv", "trend.csv", "shortlist.csv"))
assert build.check(ideas, pairs, trend, short) == [], build.check(ideas, pairs, trend, short)


def bad(name, fn, expect):
    i, p, t, s = (copy.deepcopy(x) for x in (ideas, pairs, trend, short))
    fn(i, p, t, s)
    errs = build.check(i, p, t, s)
    assert any(expect in e for e in errs), f"{name}: not caught ({errs})"
    print("caught:", name)


bad("link on the wrong site", lambda i, p, t, s: i[0].update(url="https://example.com/x"), "url is not on")
bad("duplicate id", lambda i, p, t, s: i[1].update(id=i[0]["id"]), "duplicate id")
bad("id prefix vs site", lambda i, p, t, s: i[0].update(site="Information is Beautiful", url="https://informationisbeautiful.net/x"), "prefix")
bad("pairing from one site", lambda i, p, t, s: p[0].update(chart="FD-02"), "one idea from each site")
bad("pairing without a flex", lambda i, p, t, s: p[0].update(flex=" "), "names its flex")
bad("pairing to a missing idea", lambda i, p, t, s: p[0].update(technique="FD-999"), "is not an idea")
bad("trend cue from nowhere", lambda i, p, t, s: t[0].update({"from": "FD-01,ZZ-1"}), "is not an idea or pairing")
bad("shortlist skips a rank", lambda i, p, t, s: s[3].update(rank="5"), "ranks must run")
bad("shortlist names nothing", lambda i, p, t, s: s[0].update(ref="P-99"), "is not in the library")
bad("bad effort", lambda i, p, t, s: i[2].update(effort="XL"), "effort")
bad("unread status", lambda i, p, t, s: i[2].update(read="guessed"), "read must be")
bad("post too old", lambda i, p, t, s: i[2].update(date="2019-01-01"), "outside the window")
bad("empty technique", lambda i, p, t, s: i[2].update(technique=""), "empty technique")
print("all known-bad libraries refused")
