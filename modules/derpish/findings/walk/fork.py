# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Fork walk-to-rows: run five of our own functions and their Derpish rows side by side.

The architecture walk (tools/data-in-code/walk) calls a function "rows today" when every piece of it has a Derpish
word. This checks that claim on a random sample (seed 20261220, product functions of 6 to 25 lines that the walk put
wholly in rows): each was said again as rows in pack/, and both are run on the same generated inputs. Agreement,
or the first case where they part, is written to results.csv. A function that could not be said in rows at all is
recorded too, with the missing piece.

    python modules/derpish/findings/walk/fork.py          # writes results.csv, exits 1 on an unexpected result
"""
import csv
import importlib.util
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "modules", "derpish"))
import derpish  # noqa: E402

SCOPE = "code/walk"


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def same(a, b):
    """Python's 'nothing' (None, or a KeyError) and a Derpish hold are the same answer: it couldn't be found."""
    if isinstance(b, derpish.Held):
        return a is None or a == "raised"
    if isinstance(b, str) and b.startswith("raised"):
        return a == "raised"
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return abs(float(a) - float(b)) < 1e-9
    return a == b


def run_d(T, program, **inputs):
    try:
        return derpish.run(T, program, SCOPE, inputs)
    except Exception as e:  # noqa: BLE001  (a word that can't take this input is a finding, not a crash)
        return "raised %s: %s" % (e.__class__.__name__, e)


def case_may_see(T, rng):
    camp = load("semantic-layer/campaign/campaign.py", "campaign_walk")
    names = ["pid", "enc", "tag", "detail", "scope", "status", "teller", "hp"]
    rows = [dict(zip(names, p)) for p in camp.PROBLEMS]
    viewers = ["gm"] + sorted({r["scope"] for r in rows} - {"party"}) + ["nobody"]
    n = bad = 0
    first = ""
    for v in viewers:
        for rum in (False, True):
            want = [p[0] for p in camp.visible(v, rum)]
            got = run_d(T, "may see", problems=rows, viewer=v, **{"with rumours": rum})
            got = [r["pid"] for r in got] if isinstance(got, list) else got
            n += 1
            if want != got:
                bad += 1
                first = first or "viewer %s rumours %s: python %s, rows %s" % (v, rum, want, got)
    return n, bad, first


def case_headroom(T, rng, fixed_empty=False):
    ho = load("modules/handover/handover.py", "handover_walk")
    vals = [None, "", "0", "0%", "12%", "50", "73.5%", "100%", "n/a"]
    n = bad = 0
    first = ""
    for w in vals:
        for k in vals:
            want = ho.headroom({"window_used": w, "week_used": k}, None)
            # pct() reads '73.5%' as a number; Derpish has no 'read number' word yet (walk gap), so it is done here
            got = run_d(T, "headroom", **{"window used": ho.pct(w), "week used": ho.pct(k)})
            n += 1
            if not same(want, got):
                bad += 1
                first = first or "window %r week %r: python %r, rows %r" % (w, k, want, got)
    return n, bad, first


def case_headroom_missing(T, rng):
    """Proposed word 'is missing', added for this run only (core words are the Derpish thread's to add)."""
    T.words["is missing"] = {"word": "is missing", "op": "is_missing", "takes": "thing", "gives": "yes or no",
                             "says": "whether {1} is missing", "example": "", "why": "fork walk-to-rows"}
    derpish.OPS["is_missing"] = lambda r, x: x is None or isinstance(x, derpish.Held)
    ho = load("modules/handover/handover.py", "handover_walk2")
    vals = [None, "", "0", "0%", "12%", "50", "73.5%", "100%", "n/a"]
    n = bad = 0
    first = ""
    for w in vals:
        for k in vals:
            want = ho.headroom({"window_used": w, "week_used": k}, None)
            got = run_d(T, "headroom with is missing", **{"window used": ho.pct(w), "week used": ho.pct(k)})
            n += 1
            if not same(want, got):
                bad += 1
                first = first or "window %r week %r: python %r, rows %r" % (w, k, want, got)
    return n, bad, first


def add_says(T):
    """Proposed word 'says': a text with named blanks filled from a row (the top missing word in the walk's gaps.csv).
    Added for this run only; core words are the Derpish thread's to add."""
    T.words["says"] = {"word": "says", "op": "says", "takes": "text|thing", "gives": "text",
                       "says": "{1} with its blanks filled from {2}", "example": "", "why": "fork walk-to-rows"}
    derpish.OPS["says"] = lambda r, pat, row: row if isinstance(row, derpish.Held) else pat.format_map(row)


def lookups(rng, n):
    names = ["a", "b", "c", "d"]
    for _ in range(n):
        yield [{"name": x, "columns": [{"name": "k%d" % i} for i in range(rng.randrange(0, 3))]}
               for x in rng.sample(names, rng.randrange(0, 4))], rng.choice(names), "k%d" % rng.randrange(3)


def note_of(fn, *a):
    try:
        return fn(*a)
    except (KeyError, SystemExit) as e:
        return ("held", e.args[0] if e.args else "")


def agree_held(want, got):
    if isinstance(want, tuple):
        return isinstance(got, derpish.Held) and got.note == want[1]
    return want == got


def case_find_table(T, rng):
    add_says(T)
    rt = load("kernel/bi_roundtrip.py", "roundtrip_walk")
    n = bad = 0
    first = ""
    for tables, tname, cname in lookups(rng, 300):
        for want, got in ((note_of(rt.table, {"tables": tables}, tname), run_d(T, "find table", ir={"tables": tables}, name=tname)),):
            n += 1
            if not agree_held(want, got):
                bad += 1
                first = first or "table %s: python %r, rows %r" % (tname, want, got)
        t = next((x for x in tables if x["name"] == tname), None)
        if t is not None:
            want, got = note_of(rt.column, t, cname), run_d(T, "find column", table=t, name=cname)
            n += 1
            if not agree_held(want, got):
                bad += 1
                first = first or "column %s: python %r, rows %r" % (cname, want, got)
    return n, bad, first


def case_find_suite(T, rng):
    add_says(T)
    tr = load("modules/cloud-trials/trials.py", "trials_walk")
    suites = tr.rows("suites.csv")
    n = bad = 0
    first = ""
    for s in sorted({r["suite"] for r in suites}) + ["no-such-suite"]:
        want, got = note_of(tr.suite_row, s), run_d(T, "find suite", suites=suites, suite=s)
        n += 1
        if not agree_held(want, got):
            bad += 1
            first = first or "suite %s: python %r, rows %r" % (s, want, got)
    return n, bad, first


def case_ink(T, rng):
    sk = load("semantic-layer/ux/feel/skin.py", "skin_walk")
    n = bad = 0
    first = ""
    for _ in range(400):
        h = "#%06x" % rng.randrange(0, 0x1000000)
        want = sk.fg_var(h)
        light = sk._ls(h)[0]
        got = run_d(T, "ink for", lightness=light)
        n += 1
        if want != got:
            bad += 1
            first = first or "%s (lightness %.4f): python %s, rows %s" % (h, light, want, got)
    return n, bad, first


def case_measure(T, rng):
    bl = load("modules/bi-blend/blend.py", "blend_walk")
    n = bad = 0
    first = ""
    for _ in range(200):
        tables = []
        for t in range(rng.randrange(0, 4)):
            ms = [{"name": "m%d" % rng.randrange(6)} for _ in range(rng.randrange(0, 3))]
            for m in ms:
                if rng.random() < 0.4:
                    m["caption"] = "c%d" % rng.randrange(4)
            tables.append({"name": "t%d" % t, "measures": ms})
        name = rng.choice(["m%d" % i for i in range(6)] + ["c%d" % i for i in range(4)])
        try:
            t, m = bl._measure({"tables": tables}, name)
            want = {"table": t, "measure": m}
        except KeyError:
            want = "raised"
        got = run_d(T, "find measure", tables=tables, name=name)
        n += 1
        if not same(want, got):
            bad += 1
            first = first or "name %s in %s: python %r, rows %r" % (name, tables, want, got)
    return n, bad, first


def case_measure_missing(T, rng):
    """The same, with a table that has no measures key at all (blend.py reads t.get('measures', []))."""
    bl = load("modules/bi-blend/blend.py", "blend_walk2")
    tables = [{"name": "t0"}, {"name": "t1", "measures": [{"name": "m1"}]}]
    want = bl._measure({"tables": tables}, "m1")
    got = run_d(T, "find measure", tables=tables, name="m1")
    ok = isinstance(got, dict) and (got.get("table"), got.get("measure")) == want
    return 1, 0 if ok else 1, "" if ok else "a table with no measures key: python %r, rows %r" % (want, got)


def case_helper(T, rng):
    cn = load("installer/connect.py", "connect_walk")
    rows = cn.runners() + cn.helper_tools()
    apps = sorted({r["app"] for r in rows}) + ["not-an-app"]
    n = bad = 0
    first = ""
    for a in apps:
        want = cn.helper_row(a)
        got = run_d(T, "helper row", runners=rows, app=a)
        n += 1
        if not same(want, got):
            bad += 1
            first = first or "app %s: python %r, rows %r" % (a, want, got)
    return n, bad, first


CASES = [
    ("may see", "semantic-layer/campaign/campaign.py visible", case_may_see, "agree"),
    ("headroom", "modules/handover/handover.py headroom", case_headroom, "part"),
    ("headroom + 'is missing'", "modules/handover/handover.py headroom", case_headroom_missing, "agree"),
    ("ink for", "semantic-layer/ux/feel/skin.py fg_var", case_ink, "agree"),
    ("find measure", "modules/bi-blend/blend.py _measure", case_measure, "agree"),
    ("find measure, no measures key", "modules/bi-blend/blend.py _measure", case_measure_missing, "part"),
    ("helper row", "installer/connect.py helper_row", case_helper, "agree"),
    ("find table/column + 'says'", "kernel/bi_roundtrip.py table, column", case_find_table, "agree"),
    ("find suite + 'says'", "modules/cloud-trials/trials.py suite_row", case_find_suite, "agree"),
]
NOT_SAID = [
    ("look (bi_flex)", "kernel/bi_flex.py look", "not said",
     "A loop that carries its answer from one step to the next (follow a path of lookups, stop at the first gap) "
     "is a fold, not 'each'. Derpish has no fold or 'follow' word, so the walk's map of for-loops to 'each' "
     "over-counts here. Proposed word: follow (a list of steps, a start, a program)."),
]


def main():
    T = derpish.Language(packs=(os.path.join(HERE, "pack"),))
    rng = random.Random(20261220)
    out = []
    unexpected = 0
    for name, src, fn, expect in CASES:
        n, bad, first = fn(T, rng)
        got = "agree" if bad == 0 else "part"
        unexpected += got != expect
        out.append({"program": name, "source": src, "cases": n, "parted": bad, "result": got, "expected": expect,
                    "first_difference": first})
    for name, src, res, why in NOT_SAID:
        out.append({"program": name, "source": src, "cases": 0, "parted": 0, "result": res, "expected": res,
                    "first_difference": why})
    with open(os.path.join(HERE, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
    for r in out:
        print("%-30s %-6s %4s cases, %3s parted  %s" % (r["program"], r["result"], r["cases"], r["parted"], r["first_difference"][:110]))
    sys.exit(1 if unexpected else 0)


if __name__ == "__main__":
    main()
