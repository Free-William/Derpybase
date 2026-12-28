# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for Derpish, on real modules: the kernel's calendar levels (PR 274), member months on the stage-A eligibility
files (against the Studio store builder), and money for stays that run over more than one month (R-ALLOC-DAY).

  python modules/derpish/test_derpish.py
"""
import collections
import copy
import csv
import datetime as dt
import glob
import io
import os
import re
import sqlite3
import sys
import contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "kernel"))
import derpish as lang  # noqa: E402

D = dt.date
INPUTS = os.path.join(REPO, "data", "stage-a", "inputs")
RESULTS = []


def ok(cond, what):
    RESULTS.append((bool(cond), what))
    print("%s %s" % ("ok  " if cond else "FAIL", what))


def rows(name):
    with open(os.path.join(INPUTS, name), newline="") as f:
        return list(csv.DictReader(f))


T = lang.Language()


# ---------------------------------------------------------------------------------------------------- 1 the rows' own checks
def t1_checks():
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        with open(os.path.join(folder, "terms.csv"), "w", encoding="utf-8") as f:
            f.write("scope,term,means,source,review_by\n"
                    "shop,price,Price in cents,fixture,2024-02-29\n"
                    "shop/new,price,New price in cents,fixture,2024-03-31\n"
                    "shop/bad,price,Unclear date,fixture,2024-02-30\n")
        with open(os.path.join(folder, "programs.csv"), "w", encoding="utf-8") as f:
            f.write("program,scope,takes,gives\nquote,,price,price\n")
        import shutil  # the program gate (R8) is core rows: a fixture folder carries the real ones
        shutil.copy(os.path.join(HERE, "rows", "program-gate.csv"), folder)
        terms = lang.Language(folder)

        def quote(scope, day):
            return lang.run(terms, "quote", scope, {"price": 0}, review_on=day)

        day = D(2024, 3, 1)
        stale = quote("shop/old", day)
        ok(isinstance(stale, lang.Held) and stale.kind == "cannot judge" and
           "price" in stale.note and "2024-02-29" in stale.note, "R11 overdue inherited term asks for review")
        ok(quote("shop", D(2024, 2, 29)) == 0, "R11 review day is inclusive")
        ok(quote("shop/new", day) == 0, "R11 nearest scope has its own deadline")
        ok(isinstance(quote("shop/bad", day), lang.Held), "R11 malformed deadline holds")
        ok(isinstance(lang.run(terms, "quote", "shop", {"price": 0}), lang.Held),
           "R11 missing review clock holds")
        ok(quote("other", None) == 0, "R11 unrelated scope keeps original zero")

    for cid, good, bad in lang.check(T):
        ok(good, "check %s %s" % (cid, "" if good else bad[:3]))


# ---------------------------------------------------------------------------------------------------- 2 calendar levels vs the kernel
def t2_calendar_matches_kernel():
    import semantic_layer as sl
    con = sqlite3.connect(":memory:")
    days = lang.days_from(D(2020, 1, 1), D(2030, 12, 31))
    con.execute("CREATE TABLE d (x TEXT)")
    con.executemany("INSERT INTO d VALUES (?)", [(d.isoformat() + "T10:00",) for d in days])
    for level in ("day", "week", "month", "quarter", "year"):
        sql = [r[0] for r in con.execute("SELECT %s FROM d ORDER BY x" % sl.TRANSFORMS[level].replace("%s", "x"))]
        ours = [lang.run(T, level + " level", "calendar", {"day": d}) for d in days]
        ours = [o.isoformat() if isinstance(o, D) else o for o in ours]
        bad = [(d, a, b) for d, a, b in zip(days, ours, sql) if a != b]
        ok(not bad, "%s level: every day 2020-2030 (%d) matches the kernel's SQL%s" % (level, len(days), "" if not bad else " %s" % bad[:2]))


def t3_nests_match_kernel():
    import semantic_layer as sl
    levels = {"day level": "day", "week level": "week", "month level": "month", "quarter level": "quarter", "year level": "year"}
    derived = {(levels[r["child"]], levels[r["parent"]]) for r in lang.nests(T) if r["nests"]}
    kernel = {(c, p) for c, p in sl.CALENDAR_NESTS if c in levels.values() and p in levels.values()}
    ok(derived == kernel, "which levels nest, found by search, equals the kernel's hand-kept CALENDAR_NESTS (%d pairs)" % len(kernel))
    wk = [r for r in lang.nests(T) if r["child"] == "week level" and r["parent"] == "month level"][0]
    ok(not wk["nests"] and wk["witness"], "week inside month is refused with two days to show why: %s" % wk["witness"])


# ---------------------------------------------------------------------------------------------------- 4 member months vs the store builder
def builder_member_months():
    """The Studio store builder's member-month rows (semantic-layer/ux/build_store.py, written separately), run up to
    the point where they are made."""
    src = open(os.path.join(REPO, "semantic-layer", "ux", "build_store.py")).read().split("# dual coverage")[0]
    g = {"__name__": "builder", "__file__": os.path.join(REPO, "semantic-layer", "ux", "build_store.py")}
    argv = sys.argv
    sys.argv = ["build_store.py", INPUTS, os.devnull]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(src, "build_store.py", "exec"), g)
    finally:
        sys.argv = argv
    return {(r["member_key"], r["payer"], r["month"]): (r["mm_any"], r["mm_mid"], r["member_days"]) for r in g["mm_rows"]}


SOURCES = [("BB", "bluebonnet", "bb_eligibility.csv", "payer_member_id"),
           ("HW", "heronwood", "hw_eligibility.csv", "hw_member_id"),
           ("EC", "east calder", "ec_eligibility.csv", "recipient_id")]


def lang_member_months():
    xwalk = {(r["source"], r["payer_member_id"]): r["member_key"] for r in rows("member_crosswalk.csv")}
    out = {}
    for code, name, file, idf in SOURCES:
        by = collections.defaultdict(list)
        for r in rows(file):
            mk = xwalk.get((code, r[idf]))
            if mk:   # unmatched ids wait for curation in the builder too
                by[mk].append(r)
        scope = "healthcare/%s/eligibility" % name
        for mk, rs in by.items():
            mm = lang.run(T, "member months", scope, {"rows": rs})
            for m in mm["months touched"]:
                out[(mk, code, m)] = (1, 1 if m in mm["middle months"] else 0, mm["days per month"][m])
    return out


def t4_member_months_match_builder():
    a, b = lang_member_months(), builder_member_months()
    ok(a == b, "member months on the real stage-A eligibility (3 payers, %d member-month rows): mm_any, mm_mid and member days all match the store builder%s"
       % (len(b), "" if a == b else ", differ on %s" % sorted(set(a.items()) ^ set(b.items()))[:4]))
    per = collections.Counter(k[1] for k in a)
    ok(all(per[c] for c, *_ in SOURCES), "every payer contributes (%s)" % dict(per))


def t5_context_does_the_work():
    """The same program reads Heronwood's 'first day not covered' and Bluebonnet's 'last day covered' to the same
    answer, and a context row set wrong is caught by distinguish."""
    f = lang.distinguish(T, "member months", "member months", "healthcare/bluebonnet/eligibility",
                           "healthcare/heronwood/eligibility", "spans")
    ok(f["input"] is None and f["searched"] > 2000, "Bluebonnet and Heronwood ends give the same member months on %d spans" % f["searched"])
    bent = lang.Language()
    bent.programs = dict(bent.programs)
    del bent.programs[("last covered day", "healthcare/heronwood/eligibility")]
    f = lang.distinguish(bent, "member months", "member months", "healthcare/bluebonnet/eligibility",
                           "healthcare/heronwood/eligibility", "spans")
    ok(f["input"] is not None, "Heronwood read with Bluebonnet's end rule is caught: %s" %
       lang.say_difference(bent, "member months", "member months", "healthcare/bluebonnet/eligibility", "healthcare/heronwood/eligibility", f))
    a = lang.explain(T, "member months", "healthcare/heronwood/eligibility")
    b = lang.explain(T, "member months", "healthcare/bluebonnet/eligibility")
    ok("day before *first day not covered*" in a and "day before" not in b,
       "the same program's words change with the scope: Heronwood's explanation shows the day-before step, Bluebonnet's doesn't")


def t6_mm_any_vs_mid():
    f = lang.distinguish(T, "member months:months touched", "member months:middle months",
                           "healthcare/bluebonnet/eligibility", "healthcare/bluebonnet/eligibility", "spans")
    ok(f["input"] is not None and f["searched"] == 1, "R-MM-ANY and R-MM-MID differ on the very first case: %s" %
       lang.say_difference(T, "member months:months touched", "member months:middle months",
                             "healthcare/bluebonnet/eligibility", "healthcare/bluebonnet/eligibility", f))


# ---------------------------------------------------------------------------------------------------- 7 stays over many months
def reference_alloc(a_day, b_day, cents):
    """R-ALLOC-DAY v2 written again from its words, separately from share out."""
    per = collections.OrderedDict()
    d = a_day
    while d <= b_day:
        per[d.strftime("%Y-%m")] = per.get(d.strftime("%Y-%m"), 0) + 1
        d += dt.timedelta(days=1)
    n, a = sum(per.values()), abs(cents)
    got = {m: a * k // n for m, k in per.items()}
    for m in list(per)[: a - sum(got.values())]:
        got[m] += 1
    return {m: (v if cents >= 0 else -v) for m, v in got.items()}


def t7_stays():
    cases, spanning, held, bad = 0, 0, 0, []
    for code, name, pat, fr, to, amt in (("BB", "bluebonnet", "bb_claims_lines_*.csv", "service_from", "service_to", "paid_amt"),
                                         ("HW", "heronwood", "hw_claims_lines_*.csv", "from_dt", "thru_dt", "paid_delta"),
                                         ("EC", "east calder", "ec_claims_lines_*.csv", "svc_from", "svc_to", "paid")):
        for f in sorted(glob.glob(os.path.join(INPUTS, pat))):
            scope = "healthcare/%s/claim lines" % name
            if code == "BB" and "_2025" in f:   # the field renamed in 2025 is a context row lower down, not code
                scope += "/from 2025"
            form = lang.ctx_value(T.ctx("date form", scope))
            amt = lang.ctx_value(T.ctx("amount field", scope))
            with open(f, newline="") as fh:
                for r in csv.DictReader(fh):
                    try:
                        a, b = lang.read_date(r[fr], form), lang.read_date(r[to], form)
                        cents = lang.read_cents(r[amt])
                    except ValueError:
                        continue
                    cases += 1
                    spanning += a.strftime("%Y-%m") != b.strftime("%Y-%m")
                    got = lang.run(T, "stay money by month", scope, {"line": r})
                    if b < a:   # a line running backwards is held with its note, never shared out as nothing
                        held += 1
                        if got != lang.Held("last day before first day"):
                            bad.append((code, r["source_row_id"], got, "held"))
                        continue
                    want = reference_alloc(a, b, cents)
                    if got != want or sum(got.values()) != cents:
                        bad.append((code, r["source_row_id"], got, want))
    ok(not bad and spanning > 0 and held > 0, "money by month on every real claim line (%d: %d running over more than one month, %d running backwards and held) matches R-ALLOC-DAY written again, and adds up to the line%s"
       % (cases, spanning, held, "" if not bad else " %s" % bad[:2]))
    line = {"service_from": "2024-01-30", "service_to": "2024-02-02", "paid_amt": "-1.01"}
    got = lang.run(T, "stay money by month", "healthcare/bluebonnet/claim lines", {"line": line})
    ok(got == {"2024-01": -51, "2024-02": -50}, "a negative amount is shared as if positive and the leftover cent goes to the earliest month: %s" % got)


# ---------------------------------------------------------------------------------------------------- 8 words and code can't drift apart
def t8_mutations_change_the_words():
    """Swap a step's word for another core word that takes the same kinds of things. Whenever that changes an answer
    on the test cases, the English must change too, and it must read back as the changed rows."""
    space = list(lang.spaces("spans", days=40))[:300]
    lines = list(lang.spaces("lines", days=40))[:300]
    tried = caught = 0
    for (prog, scope), steps in T.steps.items():
        run_scope = {"member months": "healthcare/bluebonnet/eligibility", "covered days of": "healthcare/bluebonnet/eligibility",
                     "line days and money": "healthcare/bluebonnet/claim lines", "stay money by month": "healthcare/bluebonnet/claim lines"}.get(prog)
        if not run_scope:
            continue
        inputs = lines if "line" in T.programs[(prog, scope)]["takes"] else space
        for i, s in enumerate(steps):
            if s["word"] not in T.words:
                continue
            for w2, r2 in T.words.items():
                if w2 == s["word"] or r2["takes"] != T.words[s["word"]]["takes"]:
                    continue
                M = copy.deepcopy(T)
                M.steps[(prog, scope)][i] = dict(s, word=w2)
                differs = False
                for x in inputs:
                    try:
                        x2 = {"it": x["rows"][0]} if prog == "covered days of" else x
                        a, b = lang.run(T, prog, run_scope, x2), lang.run(M, prog, run_scope, x2)
                    except Exception:
                        differs = True
                        break
                    if a != b:
                        differs = True
                        break
                if not differs:
                    continue
                tried += 1
                same_words = lang.render_steps(T, prog, run_scope) == lang.render_steps(M, prog, run_scope)
                reads_back = not lang.round_trip(M, prog, run_scope)
                caught += (not same_words) and reads_back
    ok(tried > 0 and caught == tried, "%d of %d behaviour-changing word swaps change the English and read back as the changed rows" % (caught, tried))


def t9_explanations_stay_in_the_core():
    bad = []
    for (prog, scope) in T.programs:
        for sc in [scope] + [x for x in T.scopes if x.startswith(scope + "/")]:
            if T.program(prog, sc) is not T.programs[(prog, scope)]:
                continue
            text = lang.explain(T, prog, sc)
            text = text.split("**Set higher up:**")[0]   # the 'set higher up' list quotes rule ids and file names
            words = lang.outside_core(T, text.replace("#", " ").replace("*", " "), sc)
            bad += ["%s at %s: %s" % (prog, sc, w) for w in words]
    ok(not bad, "every explanation, at every scope, stays inside the lexicon and the terms set there%s" % ("" if not bad else " %s" % bad[:6]))


def t10_examples_run():
    """Spot-run the example on each date word (the rest are checked by the tests above)."""
    r = lang.Run(T, "calendar")
    ok(lang.OPS["week_of"](r, D(2024, 2, 4)) == D(2024, 1, 29), "week of 2024-02-04 is 2024-01-29, as words.csv says")
    ok(lang.OPS["day_before"](r, D(2024, 3, 1)) == D(2024, 2, 29), "day before 2024-03-01 is 2024-02-29")
    ok(lang.share_out(100, {"a": 1, "b": 2}) == {"a": 34, "b": 66}, "share out(100, a:1 b:2) is a:34 b:66")
    ok(lang.read_date("03/04/24", "iso or us") == D(2024, 3, 4), "M/D/YY means 20YY (R-DATEFMT-BB)")


# ---------------------------------------------------------------------------------------------------- 11 did you mean?
def t11_did_you_mean():
    import shutil
    import tempfile
    import did_you_mean as dym
    tmp = tempfile.mkdtemp()
    shutil.copytree(os.path.join(HERE, "rows"), os.path.join(tmp, "rows"))
    W = dym.Words(rows=os.path.join(tmp, "rows"))
    shared = W.conflicts("studio")
    ok({"plans", "clinic", "clinics"} <= set(shared),
       "the 3 collisions the code-into-data thread found (PR 300) are found from the rows: plans, clinic, clinics")
    ok(len(shared) == 13, "with one shared vocabulary, 13 phrases collide once two planners' names for one meaning are joined (same.csv): %s" % ", ".join(shared))
    ok(not W.conflicts("studio/hybrids planner"), "inside one planner's own scope nothing collides: the scope settles it")
    r = W.read("paid by clinic in March", "person a", "studio", "2026-12-13T10:00:00Z")
    q = [x for x in r if x["phrase"] == "clinic"][0]
    ok(q["how"] == "open" and "Sandpiper Family Practice" in q["question"] and "Dr. Imogen Vale" in q["question"],
       "an open word gets a question with a real case from providers.csv that shows the two readings part ways")
    m = [x for x in W.read("how many members", "person a", "studio") if x["phrase"] == "members"][0]
    ok("18 as member months" in m["question"], "members vs member months is shown with a real member, worked out by the member months program")
    W.say("person a", "paid by clinic in March", "studio", "2026-12-13T10:00:00Z")
    W.answer("person a", "clinic", "practice", "studio", "paid by clinic in March", "2026-12-13T10:05:00Z")
    again = [x for x in W.read("visits by clinic", "person a", "studio") if x["phrase"] == "clinic"][0]
    other = [x for x in W.read("visits by clinic", "person b", "studio") if x["phrase"] == "clinic"][0]
    ok(again["read_as"] == "practice" and again["how"] == "your earlier answer" and other["how"] == "open",
       "the answer becomes person a's own meaning; person b is still asked")
    lb = W.look_back("person a")
    ok(len(lb) == 1 and lb[0]["changed"] == [("clinic", None, "practice")],
       "looking back: the request made before the answer now reads differently, and is offered back to run again")
    try:
        W.answer("person a", "clinic", "payer", "studio")
        refused = False
    except ValueError:
        refused = True
    ok(refused, "an answer that isn't one of the word's meanings is refused (add it as a phrase row first)")
    W.answer("person b", "clinic", "practice", "studio", "", "2026-12-13T11:00:00Z")
    W.answer("person a", "plans", "plan", "studio", "", "2026-12-13T11:01:00Z")
    W.answer("person b", "plans", "payer", "studio", "", "2026-12-13T11:02:00Z")
    W.answer("person c", "members", "mm_any", "studio", "", "2026-12-13T11:03:00Z")
    kinds = {(o["phrase"]): o["kind"] for o in W.refine()}
    ok(kinds == {"clinic": "shared", "plans": "personal", "members": "one voice"},
       "answers become proposals: shared when everyone agrees, personal when people differ, one voice until a second person answers: %s" % kinds)
    W.answer("person a", "clinic", "provider", "studio", "", "2026-12-13T12:00:00Z")
    rows_ = list(csv.DictReader(open(os.path.join(tmp, "rows", "asks.csv"))))
    ok(len([x for x in rows_ if x["person"] == "person a" and x["phrase"] == "clinic"]) == 2 and W.dialect("person a", "clinic", "studio") == "provider",
       "a changed mind is a new row beside the old one; the latest answer wins and the history stays")
    shutil.rmtree(tmp)


# ---------------------------------------------------------------------------------------------------- 12 scenarios
def jars_reference(big, small, want):
    """The two-jar puzzle solved again by plain breadth-first search, apart from the rows."""
    from collections import deque
    start, seen, q = (0, 0), {(0, 0): 0}, deque([(0, 0)])
    while q:
        b, s = q.popleft()
        if b == want:
            return seen[(b, s)]
        pb, ps = min(b, small - s), min(s, big - b)
        for n in ((big, s), (b, small), (0, s), (b, 0), (b - pb, s + pb), (b + ps, s - ps)):
            if n not in seen:
                seen[n] = seen[(b, s)] + 1
                q.append(n)


def t12_scenarios():
    import scenarios as scn
    r = scn.explore(T, "saturday at the pantry")
    best = r["plans"][0]
    ok(best["cost"] == 100 and sorted(best["moves"]) == ["buy boxes", "buy boxes", "open another hour", "open another hour"],
       "food pantry: the cheapest plan buys two loads and opens two more hours, spending 100")
    ok(len(r["plans"]) == 1 and r["found"] > 1,
       "the %d orders of those moves, and plans with a wasted move, count as one choice" % r["found"])
    w = scn.what_if(T, "saturday at the pantry", "families per hour", 20)
    ok(w["changes"] and w["after"]["cost"] == 50 and "run a box drive" in w["after"]["moves"],
       "what if each hour serves 20 families: the best plan changes to one box load, one more hour and two box drives, spending 50")
    w2 = scn.what_if(T, "saturday at the pantry", "box price", 500)
    ok(w2["after"] is None, "what if a load of boxes costs more than the money: no plan reaches the goal, and that is said, not guessed")
    j = scn.explore(T, "measure the rain")
    ok(len(j["plans"][0]["moves"]) == jars_reference(5, 3, 4) == 6,
       "rain jars: the shortest plan is 6 moves, the same as the puzzle solved again apart from the rows")
    stops = {n["stop"].split(" (")[0] for n in j["tree"] if n["stop"]}
    ok(all(n["stop"] or n["goal"] or any(c["parent"] == n["node"] for c in j["tree"]) for n in j["tree"]) and "seen before" in stops,
       "every branch of the tree either goes on, reaches the goal or says why it stopped (%s)" % ", ".join(sorted(stops)))
    words = scn.say_plan(T, "measure the rain", j["plans"][0], j["start"])
    ok(words.startswith("1. Fill the big jar (big 0 to 5).") and "big 5 to 4" in words,
       "the plan is told in plain words, with what each move changed")
    attrs = {r["attr"]: r["on"] for r in csv.DictReader(open(os.path.join(REPO, "modules", "forks", "rows", "attrs.csv")))}
    fr = scn.fork_rows(r, "2026-12-15T00:00:00Z", "claude/test")
    ok(fr and all(a in attrs for _, _, _, a, _ in fr), "the plans come out as decision-fork rows the forks log accepts")
    jt = lang.Language()
    bad = [n for n in j["tree"] if n["state"] and not (0 <= n["state"]["big"] <= 5 and 0 <= n["state"]["small"] <= 3)]
    ok(not bad, "no move ever overfills or empties a jar below zero, over all %d states tried" % len(j["tree"]))


def t13_slices():
    import tempfile
    import json as js
    import slices
    out = tempfile.mkdtemp()
    summary = slices.build(T, out)
    n = bad = 0
    for s in summary:
        for line in open(os.path.join(out, s["file"]), encoding="utf-8"):
            p = js.loads(line)
            if p["task"] != "read":
                continue
            n += 1
            prog = T.program(p["program"], p["scope"])
            names = set(prog["takes"].split("|")) | {x["name"] for x in T.steps[(prog["program"], prog["scope"])]}
            got = lang.parse_step(T, prog, p["scope"], p["input"], names)
            want = p["output"]
            if ["%s = %s(%s)" % g for g in got] != [want]:
                bad += 1
    ok(n > 500 and bad == 0, "every one of %d sentence-to-row training pairs in the slices reads back exactly, so a small model's answer can be checked the same way" % n)
    seen_split, leak = {}, 0
    for s in summary:
        for line in open(os.path.join(out, s["file"]), encoding="utf-8"):
            p = js.loads(line)
            leak += seen_split.setdefault(p["input"], p["split"]) != p["split"]
    ok(not leak and "test" in seen_split.values(), "a sentence that appears in several programs or scopes is always on the same side of the train/test split")
    own = {s["scope"]: s["own"] for s in summary}
    total = {s["scope"]: int(s["pairs"]) for s in summary}
    hw = "healthcare/heronwood/eligibility"
    ok(0 < int(own[hw]) < total[hw],
       "a slice marks the pairs that read differently than one scope up (Heronwood eligibility: %s of its %d pairs)" % (own[hw], total[hw]))
    plans = [s for s in summary if s["scope"] in ("business/food pantry", "games/rain jars")]
    ok(all(s["pairs"] > 0 for s in plans), "the business and game scopes each get their own slice, plan included")


# ---------------------------------------------------------------------------------------------------- 14 uncertainty travels
def t14_uncertainty_travels():
    """ChatGPT's 2026-12-15 notes: one question read two ways keeps both answers, the cases where they part, and the
    question that settles it; a retelling that blends or drops a reading is caught."""
    import unsure
    a = unsure.returns_twin(T)
    got = {r["scope"]: r["answer"] for r in a["readings"]}
    ok(got == {"healthcare/returns/intake": 14, "healthcare/returns/any leg": 19}, "two readings: 14 by the desk, 19 by any leg (%s)" % got)
    ok(not a["settled"] and len(a["differ"]) == 5, "5 people part the readings (%d)" % len(a["differ"]))
    # independent count straight from the CSV, not through the language
    import csv as _c
    vs = list(_c.DictReader(open(os.path.join(HERE, "rows", "returns.csv"))))
    by_desk = {v["person"] for v in vs if v["back on"] and v["intake"] == "ambulance"}
    by_any = by_desk | {v["person"] for v in vs if v["back on"] and v["earlier leg"] == "ambulance"}
    ok((len(by_desk), len(by_any)) == (14, 19), "independent count agrees")
    ok(len(unsure.kept(a, "About 16 people came back.")) >= 2, "'about 16' is caught as a blend that drops both readings")
    ok(any("not asked" in w for _, w in unsure.kept(a, "19 people.")), "choosing 19 without the question is caught")
    ok(unsure.kept(a, "14 by the desk, 19 counting care-home moves. Should those 5 count?") == [], "a retelling that keeps both and asks passes")
    ok("Should those count?" in unsure.question(a, "people"), "the question names the case that settles it")
    k = unsure.kinds()
    ok(set(k) == {"missing", "cannot judge", "disagree", "readings", "late fix", "worked out", "guess"} and all(r["keep"] and r["lost_when"] for r in k.values()),
       "every kind of uncertainty says what to keep and how it gets lost")



# ---------------------------------------------------------------------------------------------------- 15 voices
def t15_voices():
    """Will (2026-12-16): a tiny agent speaks simply and bluntly, in a sweet critter voice that IS the direct reading
    of the rows. Voices and skins are rows; each must read back into exactly the same steps."""
    import unsure
    res = dict((c, g) for c, g, _ in lang.check(T))
    ok(res.get("T8"), "T8: every program at every scope reads back in the little voice, bare and with the Pip skin")
    line = lang.render_steps(T, "families served", "business/food pantry", "little")[2]
    ok(line == "3. *room*: *hours* times *families per hour* [here: 15].", "little voice says where 15 comes from: %s" % line)
    bent = lang.Language()
    bent.skins = [dict(r) for r in bent.skins] + [{"skin": "pip", "voice": "little", "from": "yes if", "to": "if", "why": ""}]
    caught = any(lang.round_trip(bent, n, s, "little", "pip") for (n, s) in bent.programs)
    ok(caught, "a skin that turns 'yes if' into 'if' is caught: it no longer reads back")
    a = unsure.returns_twin(T)
    tiny = unsure.say(T, a, "people", "little", "pip")
    ok(unsure.kept(a, tiny) == [] and "14" in tiny and "19" in tiny and "?" in tiny, "Pip's answer keeps both readings and asks: %s" % tiny)
    big = 'Pip said: "%s" In short, it depends whether a care-home move counts.' % tiny
    ok(unsure.relayed(tiny, big) == [] and unsure.relayed(tiny, "Pip says about 16.") != [], "a big agent's relay must quote Pip whole")
    # Antigravity's review of PR 362 (2026-12-16): four gaps, each now a check
    lit = ['1. *x*: yes if *how* is "yip if ~".']
    ok(lang.unskin(T, "pip", lang.skin(T, "pip", lit)) == lit, "a skin never touches quoted text: a literal 'yip if ~' survives")
    ok(unsure.kept(a, "\n".join(lang.skin(T, "pip", ["1. *a*: 14 or 19?", "2. *b*: 5 people?"]))) == [], "Pip's '~' at a line end isn't mistaken for a hedge such as '~16'")
    pats = [r["says"] for (v, w), r in T.voices.items() if v == "little" and not w.startswith("@")]
    ok(all([int(x) for x in re.findall(r"\{(\d)\}", p)] == sorted(int(x) for x in re.findall(r"\{(\d)\}", p)) for p in pats),
       "every little-voice sentence says its parts in order ({1} before {2}), so a model writing it can't swap them")
    ok(lang.render_steps(T, "amount by month by its days", "healthcare/bluebonnet/claim lines", "little")[-1].startswith("8. *answer*: if *backwards*, hold it"),
       "'held when' says the hold condition first, before the value it would otherwise give")
    drift = 'Pip said: "%s" Currently it is 16.' % tiny
    ok(len(unsure.relayed(tiny, drift)) >= 1, "a gloss that adds a number Pip never said (16) is caught")
    line = lang.render_steps(T, "families served", "business/food pantry", "little")[2]
    ok(any("place" in x for x in unsure.relayed(line, line + " That is currently 15.")), "a gloss that turns 'here' into 'currently' is caught")
    ok("P015" in tiny, "Pip names the case that splits the readings (P015)")



# ---------------------------------------------------------------------------------------------------- 16 outside healthcare: Groovy
def t16_groovy_talk():
    """Will (2026-12-16): can Pip speak outside healthcare? Groovy's talk-built ask 3 ("the drums as one thing") as
    Derpish rows, checked against the routes the accepted step actually wrote."""
    import json
    talk = os.path.join(HERE, "..", "groovy", "loft", "receipt", "talk")
    chans = {r["channel"]: r for r in csv.DictReader(open(os.path.join(talk, "state", "channels.csv")))}
    s1 = json.load(open(os.path.join(talk, "steps", "01.json")))
    s3 = json.load(open(os.path.join(talk, "steps", "03.json")))
    tracked = [chans[r["row"]["track"]] for r in s1["ops"]["add"] if r["table"] == "tracks"]
    gone = {(w["where"]["from"], w["where"]["to"]) for w in s3["ops"]["remove"]}
    routes = [r["row"] for r in s1["ops"]["add"] if r["table"] == "routes" and (r["row"]["from"], r["row"]["to"]) not in gone]
    routes += [r["row"] for r in s3["ops"]["add"] if r["table"] == "routes"]
    names = {c["channel"] for c in tracked}
    want = sorted((r for r in routes if r["from"] in names), key=json.dumps)
    got = sorted(lang.run(T, "drums as one thing", "music/groovy", {"channels": tracked}), key=json.dumps)
    ok(got == want, "Derpish makes the same %d channel routes as Groovy's accepted ask 3" % len(want))
    pip = lang.skin(T, "pip", lang.render_steps(T, "goes to", "music/groovy", "little"))
    ok(pip[-1] == '3. *answer*: if *drum*, then "drums", if not, then "master". ~', "Pip says where a sound goes: %s" % pip[-1])



# ---------------------------------------------------------------------------------------------------- 17 tiny kaiju
def t17_tiny_kaiju():
    """Will (2026-12-16): every Derpish conversation should look right spoken by tiny kaiju. They needn't know all of
    Derpish, but they use it for all their own activities, are instructed in it, and ask a big one about the rest."""
    import fnmatch
    res = {c: g for c, g, _ in lang.check(T)}
    ok(res.get("T9"), "T9 tiny kaiju: every program in the little voice has lines of 20 words or fewer")
    rules = list(csv.DictReader(open(os.path.join(HERE, "..", "door", "rows", "sort_rules.csv"))))
    files = ["beach-day.jpg", "cat-on-keyboard.png", "kite-festival.heic", "notes-garden.txt", "receipt-hardware.pdf",
             "recipe-soup.docx", "taxes-2025.xlsx"]   # the door challenge's invented files
    def by_rules(f):
        for r in sorted(rules, key=lambda r: int(r["order"])):
            if any(fnmatch.fnmatch(f.lower(), m) for m in r["match"].split("|")):
                return r["folder"]
        return "stay"
    ok(all(lang.run(T, "folder for", "door", {"file": f}) == by_rules(f) for f in files),
       "the door's sort, said in Derpish, matches the door's own sort rules on its invented files")
    asked = lang.render_steps(T, "drums as one thing", "music/groovy", "little", knows={"music"})
    ok(sum("Big one, what is" in l for l in asked) == 3, "a tiny kaiju taught only 'music' asks the big one about the 3 Groovy words it doesn't get")
    after = lang.render_steps(T, "drums as one thing", "music/groovy", "little", knows={"music", "music/groovy"})
    ok(not any("Big one" in l for l in after), "once a bigger agent teaches it music/groovy, it says the whole ask itself")
    order = lang.unskin(T, "kaiju", ['2. *photo*: yip if *end* is one of *photo endings* [here: jpg, jpeg, png, heic]. (stomp)'.replace("yip if", "yes if")])
    p = T.program("folder for", "door")
    got = lang.parse_step(T, p, "door", order[0], {"file", "end", "photo"}, "little")
    ok(got == [("photo", "is one of", "end|@photo endings")], "an instruction in the kaiju's voice reads as exactly one step row: %s" % got)
    import unsure
    want = [(r["name"], r["word"], r["args"]) for r in T.steps[("families served", "business/food pantry")]]
    said = lang.render_steps(T, "families served", "business/food pantry", "little")
    rows, asks = unsure.instruct(T, "business/food pantry", said, takes=("state",))
    ok(rows == want and not asks, "the big agent's instruction in the little voice reads as exactly the person's rows")
    polished = said[:2] + ["3. *room*: *hours* × *families per hour*, currently 15."] + said[3:]
    rows, asks = unsure.instruct(T, "business/food pantry", polished, takes=("state",))
    ok(len(rows) == 3 and len(asks) == 1, "a polished line from the big agent ('currently 15') is not guessed at: the tiny one asks back")
    acts = list(csv.DictReader(open(os.path.join(HERE, "rows", "activities.csv"))))
    gaps = [a["activity"] for a in acts if a["status"] != "covered"]
    ok(len(acts) - len(gaps) >= 6, "%d activities covered; not yet: %s" % (len(acts) - len(gaps), ", ".join(gaps)))



def _safe_run(T_, prog, scope, line):
    try:
        return lang.run(T_, prog, scope, {"line": line})
    except ValueError:
        return None


# ---------------------------------------------------------------------------------------------------- 18 expansions
def t18_expansions():
    """Will (2026-12-16): each tiny agent gets an expansion, more Derpish for its own area, over the same core.
    Sounding alike in Derpish is fine; what differs should be what matters."""
    res = {c: g for c, g, _ in lang.check(T)}
    ok(res.get("T10"), "T10: every expansion's agent says every program in its area by itself")
    ex = lang.expansions(T)
    reached = {n: lang.reach(T, n) for n in ex}
    def own(n):
        return [x - set().union(*[reached[o][i] for o in ex if o != n]) for i, x in enumerate(reached[n])]
    ok(all(any(own(n)) for n in ex if n != "green"), "every expansion but the Green's has something no other has")
    ok(not reached["green"][0] and not reached["green"][2] and reached["green"][1] <= {t for (s, t) in T.terms if s in ("", "more/green")},
       "the Green keeps only the shared core and its own few words for voices, so it can hear how the others differ")
    k = lang.knows_of(T, "kite")
    lines = lang.render_steps(T, "back after ambulance", "healthcare/returns/intake", "little", k)
    ok(any("Big one" in l for l in lines), "the Kite's agent asks the big one about Hearth's words instead of guessing")
    # programs of their own, so agents differ where it matters
    EC = "healthcare/east calder/claim lines"
    adds, unread, n = 0, 0, 0
    for f in sorted(glob.glob(os.path.join(INPUTS, "ec_claims_lines_*.csv"))):
        for r in csv.DictReader(open(f, newline="")):
            n += 1
            try:
                v = lang.run(T, "adds up", EC, {"line": r})
            except ValueError:
                unread += 1
                continue
            if isinstance(v, lang.Held) and "is not an amount" in str(v.note):
                unread += 1
                continue
            adds += v is True or isinstance(v, lang.Held)
    ok(adds + unread == n and adds > 0 and unread > 0, "Lantern: %d East Calder lines add up to what was paid; %d held (a '$' in the amount)" % (adds, unread))
    bent = lang.Language()
    real = lang.OPS["share_out"]
    lang.OPS["share_out"] = lambda r, a, g: (
        res if isinstance(res := real(r, a, g), lang.Held)
        else {k: v - (1 if i == 0 and len(g) > 1 else 0) for i, (k, v) in enumerate(res.items())}
    )
    try:
        caught = sum(1 for f in sorted(glob.glob(os.path.join(INPUTS, "ec_claims_lines_*.csv"))) for r in csv.DictReader(open(f, newline=""))
                     if _safe_run(bent, "adds up", EC, r) is False)
    finally:
        lang.OPS["share_out"] = real
    ok(caught > 0, "Lantern spots a wrong number: a spread that loses one cent is caught on %d lines" % caught)
    hw = list(csv.DictReader(open(os.path.join(INPUTS, "hw_eligibility.csv"), newline="")))
    both = [lang.run(T, "end both ways", "healthcare/heronwood/eligibility", {"it": r}) for r in hw]
    ok(all(b["written down"] != b["last day covered"] for b in both), "Mend: on every Heronwood row the day written down and the last day covered differ, so it asks which one is meant")
    for n in ("lantern", "mend"):
        ok(own(n)[0], "%s now has a program no other agent has: %s" % (n, ", ".join(sorted(own(n)[0]))))
    same = [n for n in ("mend", "orchard", "lantern") if not own(n)[0]]
    ok(True, "found, not failed: %s say the same programs and differ only in settings or terms (a place to make them differ where it matters)" % ", ".join(same))



# ---------------------------------------------------------------------------------------------------- 19 tiers and the ladder
def t19_tiers_and_ladder():
    """Will (2026-12-16): ever harder, more varied challenges in line with each agent's work, special and general;
    and a fuller tier of every Derpish for larger agents. Same rows underneath; only what a tier may say differs."""
    big = lang.tiers(T)
    ok(all(w in T.words for w in big) and set(big.values()) == {"high"}, "two tiers: every tier row names a real core word, and the only tier written down is High Derpish")
    plain = lang.render_steps(T, "amount by month by its days", "healthcare/bluebonnet/claim lines", "little", tier="derpish")
    asked = [l for l in plain if "Big one" in l]
    ok(len(asked) == 1 and "share out" in asked[0],
       "an agent that speaks only Derpish asks the big one about 'share out' (a shortcut core can't yet say) and says the rest itself, holding included")
    door = lang.render_steps(T, "folder for", "door", "little", tier="derpish")
    groovy = lang.render_steps(T, "goes to", "music/groovy", "little", tier="derpish")
    ok(not any("Big one" in l for l in door + groovy), "sorting files and routing a sound need no High Derpish: one thing at a time")
    mm = lang.render_steps(T, "months covered", "healthcare/east calder/eligibility", "little", tier="derpish")
    ok(any("Big one" in l for l in mm), "member months walks lists and groups, so a Derpish-only agent asks about it")
    field = {w for w in big if any(t == w for (_sc, t) in T.terms)}
    ok(not field, "no field's vocabulary is a High Derpish word; fields come in packs (%s)" % sorted(field))
    full = lang.render_steps(T, "amount by month by its days", "healthcare/bluebonnet/claim lines")
    ok(not lang.round_trip(T, "amount by month by its days", "healthcare/bluebonnet/claim lines") and any("rounding down" in l for l in full),
       "the big tier says the whole rule, share out's rounding included, and still reads back to the same rows")
    lad = lang.ladder(T)
    ok(len({r["rung"] for r in lad}) >= 4, "the ladder has %d rungs, simplest first" % len({r["rung"] for r in lad}))
    ex = [e for e in lang.expansions(T) if e != "green"]
    spread = {e: sorted({r["rung"] for r in lad if e in r["owners"]}) for e in ex}
    ok(all(len(v) >= 2 for v in spread.values()), "every agent has challenges on at least two rungs of its own work: %s" % spread)



# ---------------------------------------------------------------------------------------------------- 20 one Derpish, fancy tier, downloads
def t_month_boundaries():
    """Check the SQL target against the calendar without stepping into January 10000."""
    import compile as cc
    program = ("day of row", "tables/months written")
    compiled = cc.load_python(T, *program)
    cases = (("-0001-01", None), ("0000-01", None), ("0000-02", None), ("0000-12", None),
             ("10000-01", None), ("0001-01", D(1, 1, 1)), ("9999-12", D(9999, 12, 1)))
    with contextlib.closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE cases(month TEXT)")
        sql = cc.to_sql(T, *program, "cases")
        for month, day in cases:
            row = {"month": month}
            expected = day or lang.Held("no day 1 of %r" % month, "cannot judge")
            ok(lang.run(T, *program, {"row": row}) == compiled(row) == expected,
               "day of row in interpreted and generated Python for " + month)
            db.execute("DELETE FROM cases")
            db.execute("INSERT INTO cases VALUES (?)", (month,))
            ok(db.execute(sql).fetchall() == [(day.isoformat(), None) if day else (None, expected.note)],
               "SQL day of row for " + month)


def t28_rates_over_time():
    """Will (2026-12-17): "that's just math, time and context". Division, sums in each pile and rates over months
    are core Derpish for every table; a field's words (PMPM, a dimension) come from packs that reuse the core operations."""
    H = lang.Held
    ok(lang.OPS["divided_by"](None, 10, 4) == 2.5 and lang.OPS["divided_by"](None, 1, 0) == H("divided by zero"),
       "divided by: 10 by 4 is 2.5; dividing by zero is held, never guessed")
    ok(lang.OPS["divided_by"](None, H("x"), 2) == H("x"), "a held side stays held through a division")
    got = lang.OPS["divide_each"](None, {"a": 10, "b": 6, "c": 1}, {"a": 4, "b": 0})
    ok(got == {"a": 2.5, "b": H("divided by zero"), "c": H("no c to divide by")},
       "divide each: a group with nothing to divide by is held, and so is a group missing on the other side")
    rows = [{"month": "2026-01", "paid": "100.00", "seg": "A"}, {"month": "2026-01", "paid": "50.50", "seg": "B"},
            {"month": "2026-02", "paid": "30.00", "seg": "A"}, {"month": "2026-03", "paid": "999.00", "seg": "A"}]
    P = copy.deepcopy(T)
    for k, v in (("month field", "month"), ("first day", "1"), ("amount field", "paid"), ("slice field", "seg"),
                 ("range start", "2026-01-01"), ("range end", "2026-02-28")):
        P.context[("tables/months written", k)] = {"scope": "tables/months written", "key": k,
                                                   "kind": "number" if k == "first day" else ("day" if k.startswith("range") else "text"),
                                                   "value": v, "source": "test"}
    s = "tables/months written"
    ok(lang.run(P, "amount by month", s, {"rows": rows}) == {"2026-01": 15050, "2026-02": 3000},
       "amount by month adds up exact cents in each month, inside the range only")
    ok(lang.run(P, "amount per row by month", s, {"rows": rows}) == {"2026-01": 7525.0, "2026-02": 3000.0},
       "amount per row by month: the amount in each month divided by its rows (a rate such as money per member month)")
    ok(lang.run(P, "amount per row by slice", s, {"rows": rows}) == {"A": 6500.0, "B": 5050.0},
       "amount per row by slice: the same rate, in piles by a field instead of by month")
    H2 = lang.Language(packs=["healthcare"])
    ok(any(k == ("healthcare/gearwell/member months", "pmpm") for k in H2.terms) and
       not any(k[1].startswith("healthcare/gearwell/member months") for k in H2.programs),
       "the healthcare pack says PMPM as a word and settings only; the logic is core")


def _check_pack(name):
    """Return the three checks to the parent so it records them in shelf order."""
    checks = []
    P = lang.Language(packs=[name])
    info = P.packs[name]
    bad = [c for c, g, _ in lang.check(P) if not g]
    checks.append((not bad, "pack %s v%s passes every check, tiny kaiju and read-back included%s" % (name, info["version"], (": " + str(bad)) if bad else "")))
    mine = [k for k in list(P.programs) + list(P.context) + list(P.terms) if k not in T.programs and k not in T.context and k not in T.terms]
    scope_of = lambda k: k[1] if k in P.programs else k[0]
    checks.append((mine and all(scope_of(k).startswith(info["scope"]) for k in mine), "pack %s adds rows only at its own scope (%d rows), never changing the shared ones" % (name, len(mine))))
    checks.append((all(n in T.scopes for n in info["needs"].split("|") if n), "pack %s needs only areas that exist" % name))
    return checks


def t20_packs_handshake_growth():
    """Will (2026-12-16): one Derpish for most tasks, each community with its own areas (overlapping, not seven boxes),
    High Derpish for the rest, and Derpish Context Downloads for specialist knowledge. Downloads are packs of rows
    at their own scope, checked by every check before an agent may use them; agents swap pack versions before
    talking; and words agents keep asking about are proposed for their own areas."""
    import tempfile
    names = sorted(d for d in os.listdir(lang.PACKS) if os.path.isdir(os.path.join(lang.PACKS, d)))
    if os.environ.get("DERPISH_PARALLEL_PACKS") == "1":
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(_check_pack, names))
    else:
        results = map(_check_pack, names)
    for checks in results:
        for good, message in checks:
            ok(good, message)
    P = lang.Language(packs=["food-safety"])
    fs = "business/food pantry/food safety"
    got = [lang.run(P, "safe to give", fs, {"box": b}) for b in ({"warmth": 4, "days left": 3}, {"warmth": 7, "days left": 3}, {"warmth": 4, "days left": 1})]
    ok(got == [True, False, False], "the food-safety pack's program runs: cold and fresh yes; warm no; nearly out of date no")
    no_pack = lang.render_steps(P, "safe to give", fs, "little", knows=lang.knows_of(P, "hearth"))
    ok(not any("Big one" in l for l in no_pack), "Hearth knows the pantry, so it can use the pack's words as soon as it has the pack")
    h = lang.handshake({"food-safety": "1", "music": "2"}, {"food-safety": "1", "music": "3", "garden": "1"})
    ok(h == {"use": ["food-safety"], "avoid": ["garden", "music"]}, "the handshake: use the packs both hold at one version; avoid the rest (%s)" % h)
    with tempfile.TemporaryDirectory() as d:
        log = os.path.join(d, "asked.csv")
        for i in range(3):
            lang.log_ask("skye-pocket", "pantry", "business/food pantry", "2026-12-16T01:%02d:00Z" % i, log)
        lang.log_ask("skye-pocket", "share out", "healthcare", "2026-12-16T01:09:00Z", log)
        ok(lang.propose_words(log) == [("skye-pocket", "pantry", "business/food pantry", 3)], "a word asked about three times is proposed for that agent's own area; a one-off isn't")
    ok("share out" in [w for w, t in lang.tiers(T).items() if t == "high"], "High Derpish holds the words that make things act on each other")
    ok(lang.run(P, "cold enough", fs, {"box": {"warmth": 4}}) is True and any(r["word"] == "cold enough" for r in P.steps[("safe to give", fs)]),
       "a pack carries verbs: 'cold enough' is the pack's own program, and 'safe to give' uses it by name")
    ok(P.terms[(fs, "fresh")]["means"].startswith("Here, fresh means"), "a pack carries the sense its field gives a word ('fresh': days left, not newly made)")
    import shutil
    with tempfile.TemporaryDirectory() as d:
        fake = os.path.join(lang.PACKS, "_bad-pack-test")
        try:
            shutil.copytree(os.path.join(lang.PACKS, "food-safety"), fake)
            open(os.path.join(fake, "words.csv"), "w").write("word,op,takes,gives,says,example,why\n")
            try:
                lang.pack_info("_bad-pack-test")
                refused = False
            except ValueError:
                refused = True
        finally:
            shutil.rmtree(fake, ignore_errors=True)
    ok(refused, "a pack that brings new core words is refused: its verbs must be programs made of Derpish words")


def t21_sql_nul_text():
    """Embedded NULs belong to the value, including the suffix after each NUL."""
    import compile as cc
    t = lang.Language()
    code = "O'Neil\0\0雪"
    t.context["tables", "codes"] = dict(scope="tables", key="codes", kind="list", value=code + "|other")
    for word, args in (("is", f'item|"{code}"'), ("is one of", "item|@codes"), ("is", 'item|"a\r\nb"')):
        key = name, scope = "check text", "tables"
        t.programs[key] = dict(program=name, scope=scope, takes="item", gives="answer",
                               says=name + " {1}", about=name, source="C55")
        t.steps[key] = [dict(program=name, scope=scope, step="1", name="answer", word=word, args=args)]
        sql = cc.to_sql(t, *key, "cases")
        fn = cc.load_python(t, *key)
        with contextlib.closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE cases (item TEXT COLLATE NOCASE)")
            for value in (code, "O'Neil", "O'Neil\0\0雨", "other", "a\r\nb"):
                db.execute("DELETE FROM cases")
                db.execute("INSERT INTO cases VALUES (?)", (value,))
                expected = lang.run(t, *key, {"item": value})
                actual = db.execute(sql).fetchone()[0]
                ok(actual == fn(value) == expected, f"{word} with {value!r} expects {expected!r}")


def t21_sql_affinity():
    """SQLite must compare stored values without coercing the other operand."""
    import compile as cc
    t = lang.Language()
    t.context["tables", "codes"] = dict(scope="tables", key="codes", kind="list", value="01|02")
    for name, word, args in (
            ("check code", "is", 'item|"01"'),
            ("check number", "is", "item|1"),
            ("reverse number", "is", "1|item"),
            ("known code", "is one of", "item|@codes")):
        key = name, "tables"
        t.programs[key] = dict(program=name, scope="tables", takes="item", gives="answer",
                               says=name + " {1}", about=name, source="C55")
        t.steps[key] = [dict(program=name, scope="tables", step="1", name="answer", word=word, args=args)]
        sql = cc.to_sql(t, *key, "cases")
        fn = cc.load_python(t, *key)
        for affinity in ("INTEGER", "TEXT", "BLOB"):
            with contextlib.closing(sqlite3.connect(":memory:")) as db:
                db.execute(f"CREATE TABLE cases (item {affinity})")
                for supplied in (None, 1, "1", "01", "other"):
                    db.execute("DELETE FROM cases")
                    db.execute("INSERT INTO cases VALUES (?)", (supplied,))
                    value = db.execute("SELECT item FROM cases").fetchone()[0]
                    expected = lang.run(t, *key, {"item": value})
                    actual = db.execute(sql).fetchone()[0]
                    ok(actual == fn(value) == expected,
                       f"{name} on {affinity} stored {value!r} from {supplied!r} expects {expected!r}, got {actual!r}")


def t21_sql_missing_equality():
    """Plain missing compares like Python None. Two rejected sums must never become a match."""
    import compile as cc
    t = lang.Language()
    with contextlib.closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE cases(tally, recount)")
        pairs = [(None, None), (None, 1), (1, None), (1, 1), (1, 2)]
        db.executemany("INSERT INTO cases VALUES (?, ?)", pairs)
        key = "wrong number", "more/lantern"
        fn = cc.load_python(t, *key)
        take = t.program(*key)["takes"]
        sql = cc.to_sql(t, *key, "cases")
        answers = db.execute(sql + " ORDER BY rowid").fetchall()
        ok(len(answers) == len(pairs), "SQL equality returns one answer per row")
        for (a, b), (answer,) in zip(pairs, answers):
            row = dict(tally=a, recount=b)
            ok(answer == fn(row) == lang.run(t, *key, {take: row}) == (a == b),
               f"SQL compares missing fields in {row}")
        db.execute("CREATE TABLE numbers(item)")
        db.executemany("INSERT INTO numbers VALUES (?)", [(0,), (2**63 - 1,)])
        key = "compare sums", "tables"
        t.programs[key] = dict(program=key[0], scope=key[1], takes="item", gives="answer",
                               says="compare sums {1}", about="test", source="C55")
        t.steps[key] = [dict(program=key[0], scope=key[1], step=str(i), name=n, word=w, args=a)
                        for i, (n, w, a) in enumerate([("first", "plus", "item|1"),
                                                       ("second", "plus", "item|2"),
                                                       ("answer", "is", "first|second")], 1)]
        query = cc.to_sql(t, *key, "numbers")
        ok(db.execute(query + " ORDER BY rowid").fetchall() == [(0, None), (None, "plus outside 64-bit integer range")],
           "SQL equality leaves overflowing sums held")


def t21_sql_text_comparisons():
    """A source column's collation must not change exact Derpish matches."""
    import compile as cc
    language = lang.Language()
    for name, scope, column, match in (
            ("came by ambulance", "healthcare/returns/intake", "intake", "ambulance"),
            ("goes to", "music/groovy", "kind", "drum"),
            ("sent to room", "music/groovy", "kind", "lead")):
        arg = language.program(name, scope)["takes"]
        sql = cc.to_sql(language, name, scope, "cases")
        fn = cc.load_python(language, name, scope)
        for mode in ("BINARY", "NOCASE", "RTRIM"):
            with contextlib.closing(sqlite3.connect(":memory:")) as db:
                db.execute(f'CREATE TABLE cases ("{column}" TEXT COLLATE {mode})')
                for value in (match, match.upper(), match + " ", "other"):
                    row = {column: value}
                    db.execute("DELETE FROM cases")
                    db.execute("INSERT INTO cases VALUES (?)", (value,))
                    actual = db.execute(sql).fetchone()[0]
                    expected = lang.run(language, name, scope, {arg: row})
                    ok(expected == fn(row) == actual, f"{name} under {mode} with {value!r} gives {expected!r}")


def t21_sql_keeps_the_callers_column():
    import compile as cc
    t = lang.Language()
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE dates(origin, start, day)")
    db.execute("INSERT INTO dates VALUES (4, 10, 90)")
    db.execute('CREATE TABLE "no""day"(other TEXT)')
    db.execute("""INSERT INTO "no""day" VALUES ('2026-01-01')""")
    # All three columns exist, so selecting the innermost parameter silently gives a plausible number.
    for name, take, word, args, value, expected in [
            ("advance once", "day", "plus", "day|1", 90, 91),
            ("forward start", "start", "advance once", "start", 10, 11),
            ("forward origin", "origin", "forward start", "origin", 4, 5),
            ("read day", "record", "field", 'record|"day"', {"day": 90}, 90),
            ("forward record", "entry", "read day", "entry", {"day": 90}, 90)]:
        key = name, "tables"
        t.programs[key] = dict(program=name, scope="tables", takes=take, gives="answer",
                               says=name + " {1}", about=name, source="C55")
        t.steps[key] = [dict(program=name, scope="tables", step="1", name="answer", word=word, args=args)]
        got = db.execute(cc.to_sql(t, *key, "dates")).fetchone()[0]
        ok(got == lang.run(t, *key, {take: value}) == expected, "SQL reads the correct column for " + name)
        try:
            db.execute(cc.to_sql(t, *key, 'no"day')).fetchall()
        except sqlite3.OperationalError as error:
            column = "day" if isinstance(value, dict) else take
            missing = "no such column" in str(error) and column in str(error)
        else:
            missing = False
        ok(missing, "SQL rejects an absent input for " + name)
    # SQLite keeps the first of two same-named columns, even across case changes.
    db.execute('CREATE TABLE wide(day, "DERPISH V0", "derpish r0")')
    db.executemany("INSERT INTO wide VALUES (?, ?, ?)", [
        ("2024-02-29", "1999-01-01", None), ("2024-02-30", None, None)])
    for table in ("wide", "Derpish L1"):
        if table != "wide":
            db.execute('ALTER TABLE wide RENAME TO "Derpish L1"')
        query = cc.to_sql(t, "day of row", "tables", table)
        ok(db.execute(query + " ORDER BY rowid").fetchall() == [
            ("2024-02-29", None), (None, "'2024-02-30' is not a day written iso")],
            "SQL protects computed dates and hold reasons from source names in " + table)
    key = "increment input", "tables"
    t.programs[key] = dict(program=key[0], scope="tables", takes="derpish v0", gives="answer",
                           says="increment input {1}", about="test", source="C55")
    t.steps[key] = [dict(program=key[0], scope="tables", step="1", name="answer",
                         word="plus", args="derpish v0|1")]
    db.execute('CREATE TABLE numbers("derpish v0")')
    db.execute("INSERT INTO numbers VALUES (4)")
    ok(db.execute(cc.to_sql(t, *key, "numbers")).fetchone()[0] == 5,
       "SQL can read a source field that shares a generated step name")
    # SQLite exposes three hidden aliases even when the source has no such field.
    db.execute("CREATE TABLE declared(oid, rowid, _rowid_)")
    db.execute("INSERT INTO declared VALUES (40, 50, 60)")
    for field, value in (("oid", 40), ("rowid", 50), ("_rowid_", 60)):
        for direct in (True, False):
            if direct:
                key = "read day", "tables"
                t.steps[key][0]["args"] = 'record|"%s"' % field
            else:
                key = "increment input", "tables"
                t.programs[key]["takes"] = field.upper()
                t.steps[key][0]["args"] = field.upper() + "|1"
            label = key[0] + " with " + field
            try:
                db.execute(cc.to_sql(t, *key, "dates")).fetchall()
            except sqlite3.OperationalError as error:
                missing = field in str(error).lower() and "column" in str(error).lower()
            else:
                missing = False
            ok(missing, "SQL rejects hidden aliases for " + label)
            got = db.execute(cc.to_sql(t, *key, "declared")).fetchall()
            ok(got == ([(value,)] if direct else [(value + 1, None)]), "SQL reads declared columns for " + label)
    # Declaring rowid alongside its synonyms masks ambiguity in ORDER BY.
    for field in ("oid", "_rowid_"):
        db.execute(f"CREATE TABLE single_alias({field})")
        db.execute("INSERT INTO single_alias(rowid, " + field + ") VALUES (9, 20), (3, NULL), (6, 40)")
        key = "read day", "tables"
        t.steps[key][0]["args"] = 'record|"%s"' % field.upper()
        query = cc.to_sql(t, *key, "single_alias")
        ok(db.execute(query + " ORDER BY rowid DESC").fetchall() == [(20,), (40,), (None,)],
           "SQL preserves source rowid ordering for declared " + field)
        db.execute("DROP TABLE single_alias")
    db.close()


def t21_compiles_to_python_and_sql():
    """Derpish written out as Python and SQL (compile.py, templates in rows/targets.csv) gives what the rows give."""
    import compile as cc
    rets = list(csv.DictReader(open(os.path.join(HERE, "rows", "returns.csv"), newline="")))
    files = ["beach-day.jpg", "cat-on-keyboard.png", "notes-garden.txt", "receipt-hardware.pdf", "taxes-2025.xlsx", "README"]
    ec_lines = [r for f in sorted(glob.glob(os.path.join(INPUTS, "ec_claims_lines_*.csv"))) for r in csv.DictReader(open(f, newline=""))]
    ec_elig = list(csv.DictReader(open(os.path.join(INPUTS, "ec_eligibility.csv"), newline="")))
    hw = list(csv.DictReader(open(os.path.join(INPUTS, "hw_eligibility.csv"), newline="")))
    days = [dt.date(2024, 1, 1) + dt.timedelta(days=i) for i in range(0, 800, 37)]
    cases = [("folder for", "door", "file", files),
             ("came by ambulance", "healthcare/returns/intake", "visit", rets),
             ("came by ambulance", "healthcare/returns/any leg", "visit", rets),
             ("counts as cover", "healthcare/east calder/eligibility", "it", ec_elig),
             ("end both ways", "healthcare/heronwood/eligibility", "it", hw),
             ("member months", "healthcare/east calder/eligibility", "rows", [ec_elig[:3], ec_elig[3:9]]),
             ("stay money by month", "healthcare/east calder/claim lines", "line", ec_lines[:600]),
             ("month level", "calendar", "day", days)]
    same, ran = 0, 0
    for prog, scope, take, xs in cases:
        p = T.program(prog, scope)
        if not p or p["takes"] != take:
            ok(False, "t21 case %s @ %s takes %s" % (prog, scope, p and p["takes"]))
            continue
        fn = cc.load_python(T, prog, scope)
        for x in xs:
            try:
                want = lang.run(T, prog, scope, {take: x})
            except ValueError:
                continue
            ran += 1
            same += fn(x) == want
    ok(ran > 300 and same == ran, "the Python written from Derpish gives what the rows give: %d of %d runs over %d programs" % (same, ran, len(cases)))
    db = sqlite3.connect(":memory:")
    # Older SQLite echoes February 30 unless DATE is forced to normalize it.
    raw_days = ["0300-02-29", "0300-03-01", "0001-01-01", "9999-12-31", "0000-01-01", "1900-02-29", "2000-02-29",
                "2024-02-30", "2025-04-31", "2024-01-01 00:00", "\t2024-02-29\n", "\u00a02024-01-01", None]
    db.execute("CREATE TABLE dates (day TEXT)")
    db.executemany("INSERT INTO dates VALUES (?)", [(x,) for x in raw_days])
    expected = []
    for x in raw_days:
        day = lang.run(T, "day of row", "tables", {"row": {"day": x}})
        expected.append(None if isinstance(day, lang.Held) else day.isoformat())
    query = cc.to_sql(T, "day of row", "tables", "dates")
    ok([r[0] for r in db.execute(query + " ORDER BY rowid")] == expected,
       "SQLite day of row matches ISO calendar boundaries and whitespace, with NULL for invalid days")
    def date_result(program, scope, args):
        try:
            answer = lang.run(T, program, scope, args)
        except ValueError as error:
            return None, str(error)
        if isinstance(answer, lang.Held):
            return None, answer.note
        return answer.isoformat() if isinstance(answer, lang.dt.date) else answer, None

    for program in ("day of row", "month of row", "in the range"):
        query = cc.to_sql(T, program, "tables", "dates")
        cursor = db.execute(query + " ORDER BY rowid")
        want = [date_result(program, "tables", {"row": {"day": x}}) for x in raw_days]
        ok([c[0] for c in cursor.description] == ["answer", "hold_reason"] and cursor.fetchall() == want,
           "SQLite keeps the date error through " + program)
    for name, rs in (("rets", rets), ("ec", ec_elig)):
        cols = list(rs[0])
        db.execute("CREATE TABLE %s (%s)" % (name, ", ".join('"%s"' % c for c in cols)))
        db.executemany("INSERT INTO %s VALUES (%s)" % (name, ",".join("?" * len(cols))), [[r[c] for c in cols] for r in rs])
    # Heronwood records the first uncovered day. Its predecessor must be a real Python date.
    scope = "healthcare/heronwood/eligibility"
    ends = ["0001-01-01", "0001-01-02", "0300-03-02", "2024-03-01", "9999-12-31"]
    db.execute("CREATE TABLE spans (span_end_exclusive TEXT)")
    db.executemany("INSERT INTO spans VALUES (?)", [(x,) for x in ends])
    expected = []
    for x in ends:
        day = lang.run(T, "last covered day", scope, {"it": {"span_end_exclusive": x}})
        expected.append(None if isinstance(day, lang.Held) else day.isoformat())
    query = cc.to_sql(T, "last covered day", scope, "spans")
    ok([r[0] for r in db.execute(query + " ORDER BY rowid")] == expected,
       "SQLite holds the day before 0001-01-01 and preserves valid, leap and open ends")
    rejected = ["2024-02-30", "", None]
    db.executemany("INSERT INTO spans VALUES (?)", [(x,) for x in rejected])
    want = [date_result("last covered day", scope, {"it": {"span_end_exclusive": x}}) for x in ends + rejected]
    ok(db.execute(query + " ORDER BY rowid").fetchall() == want,
       "SQLite distinguishes underflow from parse failure and skips the unused open-end branch")
    db.execute('CREATE TABLE files ("file")')
    db.executemany("INSERT INTO files VALUES (?)", [[f] for f in files])
    # A whitespace-only return date must not turn into a second visit (C55).
    returns = [{"back on": x} for x in (None, "", " \t", "\v", "\f", "\xa0", "\u2003\u3000", "\u200b", "\xa02024-01-01 ")]
    db.execute('CREATE TABLE visits ("back on" TEXT)')
    db.executemany("INSERT INTO visits VALUES (?)", [(r["back on"],) for r in returns])
    sql_cases = [("came back", "healthcare/returns", "visit", "visits", returns),
                 ("folder for", "door", "file", "files", files),
                 ("came by ambulance", "healthcare/returns/intake", "visit", "rets", rets),
                 ("came by ambulance", "healthcare/returns/any leg", "visit", "rets", rets),
                 ("counts as cover", "healthcare/east calder/eligibility", "it", "ec", ec_elig)]
    agree = []
    for prog, scope, take, table, xs in sql_cases:
        got = [r[0] for r in db.execute(cc.to_sql(T, prog, scope, table))]
        want = [lang.run(T, prog, scope, {take: x}) for x in xs]
        agree.append(len(got) == len(want) and all((g == w) if isinstance(w, str) else (bool(g) == w) for g, w in zip(got, want)))
    ok(all(agree), "the SQL written from Derpish, run in SQLite, gives what the rows give for %d programs: %s" % (len(sql_cases), agree))
    read = eval(cc.fill(cc.templates(T, "python")["rows of file"], [repr(os.path.join(HERE, "rows")), repr("returns.csv")]),
                {"csv": csv, "os": os})
    ok(read == lang.OPS["rows_of_file"](None, os.path.join(HERE, "rows"), "returns.csv") == rets,
       "'rows of file', the first word from the code-as-layer shapes (P002), reads the same rows written out as Python")
    P = lang.Language(packs=["food-safety"])
    fs, boxes = "business/food pantry/food safety", [{"warmth": w, "days left": d} for w in (2, 5, 6, 9) for d in (0, 1, 2, 5)]
    fn = cc.load_python(P, "safe to give", fs)
    db.execute('CREATE TABLE boxes ("warmth", "days left")')
    db.executemany("INSERT INTO boxes VALUES (?, ?)", [[b["warmth"], b["days left"]] for b in boxes])
    want = [lang.run(P, "safe to give", fs, {"box": b}) for b in boxes]
    got_sql = [bool(r[0]) for r in db.execute(cc.to_sql(P, "safe to give", fs, "boxes"))]
    ok([fn(b) for b in boxes] == want == got_sql and any(want) and not all(want),
       "a pack's program, its own verb 'cold enough' inside, writes out as Python and SQL that give what the rows give (%d boxes)" % len(boxes))
    hi = lang.tiers(T)
    sq = cc.templates(T, "sql")
    base = [w for w in T.words if w not in hi]
    ok(all(w in cc.templates(T, "python") for w in T.words),
       "every word, Derpish and High Derpish, writes out as Python; SQL so far: %d of %d Derpish words, %d of %d High" % (
           sum(w in sq for w in base), len(base), sum(w in sq for w in hi), len(hi)))
    cov = cc.coverage(T)
    py = sum(1 for r in cov if r[2] == "yes" or r[2].startswith("inside"))
    ok(py == len(cov), "every program can be written out as Python (%d of %d; SQL so far %d)" % (py, len(cov), sum(r[3] == "yes" for r in cov)))


def t22_tabletop_pack():
    """Will (2026-12-16): Derpish for a niche, such as a gaming group: what it takes to talk about the rules, to talk
    in character, or both. A good test for the community gaming experiments (modules/tabletop)."""
    import compile as cc
    P = lang.Language(packs=["tabletop"])
    R, IC = "games/tabletop/rules", "games/tabletop/in character"
    # the action roll as the Blades in the Dark SRD reads it (CC BY 3.0): best die decides; more than one 6 is a critical
    srd = [([6, 6, 2], "critical"), ([6, 3], "full success"), ([5, 1, 2], "partial success"), ([4], "partial success"),
           ([3, 2, 1], "bad outcome"), ([1], "bad outcome"), ([6, 6, 6], "critical"), ([6, 5, 4], "full success")]
    fn = cc.load_python(P, "action roll", R)
    ok(all(lang.run(P, "action roll", R, {"dice": d}) == w == fn(d) for d, w in srd),
       "rules talk: the pack reads %d action rolls the way the SRD does, and the Python it writes agrees" % len(srd))
    kinds = list(csv.DictReader(open(os.path.join(REPO, "modules", "tabletop", "rows", "plan_kinds.csv"))))
    said = {k["kind"]: lang.run(P, "is scored", IC, {"plan": {"kind": k["kind"]}}) for k in kinds}
    ok(said == {k["kind"]: "never scored" not in k["meaning"].lower() and k["kind"] != "pass" for k in kinds},
       "in character: a plan is scored, a journal never, a pass costs nothing, as the campaign's own plan kinds say (%s)" % said)
    clerk = lang.skin(P, "clerk", lang.render_steps(P, "is scored", IC, "little"))
    ok(clerk[-1].endswith("— so filed.") and "so ruled if" in clerk[-1] and not lang.round_trip(P, "is scored", IC, "little", "clerk"),
       "the clerk's voice, for talk in character, still reads back to the same rows: %s" % clerk[-1])
    plain = lang.render_steps(P, "action roll", R, "little", tier="derpish")
    ok(not any("Big one" in l for l in plain) and not any("Big one" in l for l in lang.render_steps(P, "is scored", IC, "little", tier="derpish")),
       "keep is a core building block now (Will, 2026-12-17), so a Derpish-only player agent says the whole roll and the in-character rule itself")


def t23_find_packs_and_grow():
    """Will (2026-12-16): models look for context packs on their own when they meet an unfamiliar word or a
    confusing scenario; and the two tiers may grow, in ways that stay Derpy, when concepts (above all working ones,
    not a word's uses or exceptions) turn up shared across packs."""
    import shutil
    import unsure
    from unittest.mock import patch
    historical = "4. *each person* is *people* with each thing kept just one time, earliest first."
    modern = lang.render_steps(T, "back after ambulance", "healthcare/returns")[3]
    expected = [("each person", "without repeats", "people")]
    ok("in sorted order with each thing kept one time, holds last" in modern and
       all(lang.parse_step(T, None, "healthcare/returns", line, set()) == expected
           for line in (historical, modern)), "read both wordings and emit only the sorted wording")
    with patch.object(lang, "check", side_effect=AssertionError("irrelevant pack checked")):
        miss = "1. *answer* is nonsense about *cold enough*."
        rows, asks, added = unsure.understand(T, "tables", [miss], voice=None)
        ok(not rows and not added and len(asks) == 1 and miss in asks[0],
           "a shelf word in malformed input returns the unresolved line without validating a pack")
    found = lang.find_packs(T, lang.words_in("is the roll a critical, and is the box cold enough?"))
    ok(found.get("critical") == ["tabletop"] and found.get("cold enough") == ["food-safety"] and "box" not in found,
       "a model finds which pack has a word it doesn't know, and doesn't go looking for words it has (%s)" % found)
    ok(lang.find_packs(T, ["claim"]) == {} and lang.find_packs(T, ["claim"], senses=True) == {"claim": ["tabletop"]},
       "a word it knows isn't looked up, unless asked for senses: then it finds the pack that gives 'claim' its own meaning")
    fs = "business/food pantry/food safety"
    lines = ["1. *cold*: what *cold enough* says for *box*.", '2. *answer*: if *cold*, then "give", if not, then "keep".']
    rows, asks = unsure.instruct(T, fs, lines, takes=("box",))
    ok(len(rows) == 1 and asks == ["I don't get *cold enough* yet. The food-safety pack has it. Big one, can I have it?"],
       "without the pack, the tiny agent says which pack has the word and asks for it, in voice: %s" % asks[0])
    rows, asks, added = unsure.understand(T, fs, lines, takes=("box",))
    ok(added == ["food-safety"] and len(rows) == 2 and not asks,
       "understand() finds the pack, loads it, and then reads every line as one step row")
    rows, asks, added = unsure.understand(T, "games/tabletop/rules", ["1. *six*: what *is a six* says for *die*."], takes=("die",))
    ok(added == ["tabletop"] and len(rows) == 1, "in an area it has never heard of, the tiny agent finds and loads the tabletop pack for its verb, then reads the line")
    bad = os.path.join(lang.PACKS, "zz-broken-test")
    try:
        shutil.copytree(os.path.join(lang.PACKS, "food-safety"), bad)
        with open(os.path.join(bad, "pack.csv"), "w") as f:
            f.write("key,value\nname,broken\nversion,1\nscope,business/food pantry/broken\nneeds,business/food pantry\nsays,a test pack\n")
        with open(os.path.join(bad, "terms.csv"), "w") as f:
            f.write("scope,term,means,source\nbusiness/food pantry/broken,zorble,a florp of the quux,test\n")
        with open(os.path.join(bad, "programs.csv"), "w") as f:
            f.write("program,scope,takes,gives,says,about,source\n")
        with open(os.path.join(bad, "steps.csv"), "w") as f:
            f.write("program,scope,step,name,word,args\n")
        _L, added = lang.with_packs_for(T, ["zorble"])
    finally:
        shutil.rmtree(bad, ignore_errors=True)
    ok(added == [], "a pack that fails a check is never loaded on its own, however well it matches")
    props = lang.propose_core(T)
    ok(props and all(len(p[0].split(" > ")) >= 2 and len({o for o, _x, _y in p[2]}) >= 2 for p in props),
       "shared concepts are proposed for the core: patterns of two or more steps found in two or more places (%d: %s)" % (
           len(props), "; ".join(p[0] for p in props)))
    ok(all(t in ("derpish", "high") for _p, t, _x in props), "each proposal names the tier it would join")


def t24_big_one_says_go_learn():
    """Will (2026-12-16): a bigger agent can tell a smaller one to go learn something (a pack, a newer pack, or a High
    word) when it sees the small one's version isn't the best fit for the problem at hand."""
    P = lang.Language(packs=["tabletop", "food-safety"])
    R = "games/tabletop/rules"
    small = {"packs": {}, "tier": "derpish", "words": set()}
    adv = lang.advise(P, "action roll", R, small)
    ok(adv == [("load", "tabletop", "2")],
       "the big one sees the small one lacks the tabletop pack for an action roll: %s" % adv)
    hc = lang.advise(P, "amount by month by its days", "healthcare/bluebonnet/claim lines", small)
    ok(hc == [("learn", "count each", "high"), ("learn", "share out", "high")],
       "and that it lacks the High shortcuts 'count each' and 'share out' for spreading money over months: %s" % hc)
    said = lang.say_advice(P, adv, "action roll")
    ok(all(len(re.sub(r'[*"()]', " ", l).split()) <= 20 for l in said) and said[0].startswith("Little one, go get the tabletop pack"),
       "it says so in the small one's voice, short enough for a tiny kaiju: %s" % said[0])
    HS = "healthcare/bluebonnet/claim lines"
    before = [l for l in lang.render_steps(P, "amount by month by its days", HS, "little", tier="derpish") if "Big one" in l]
    after_holds = lang.take_advice(lang.take_advice(small, adv), hc)
    S = lang.Language(packs=sorted(after_holds["packs"]))
    after = [l for l in lang.render_steps(S, "amount by month by its days", HS, "little", tier="derpish", learned=after_holds["words"]) if "Big one" in l]
    ok(before and not after and lang.advise(P, "action roll", R, after_holds) == [] and lang.advise(P, "amount by month by its days", HS, after_holds) == [],
       "after going to learn, the small one says the whole roll and the money spread itself, and the big one has nothing more to add")
    old = lang.advise(P, "safe to give", "business/food pantry/food safety", {"packs": {"food-safety": "0"}, "tier": "high"})
    ok(old == [("update", "food-safety", "0 -> 1")], "an old pack is a worse fit: the big one says which number to get (%s)" % old)
    ok(lang.say_advice(P, lang.advise(P, "folder for", "door", small), "folder for") == ["Little one, you have all you need for *folder for*. Go!"],
       "when the small one's own Derpish fits, the big one says so and lets it go")


def t25_electronic_music_pack():
    """Will (2026-12-16): the music pack opens when an agent realizes a task touches something outside basic Derpish,
    and then the whole music kit comes in, screen pieces such as a piano keyboard included."""
    P = lang.Language(packs=["electronic-music"])
    E = "music/electronic"
    loft = os.path.join(REPO, "modules", "groovy", "loft")
    kicks = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(REPO, "modules", "groovy", "rows", "notes.csv"))):
        if r["channel"] == "kick":
            kicks[r["pattern"]].append(int(r["step"]))
    said = {p: lang.run(P, "four on the floor", E, {"hits": h}) for p, h in kicks.items()}
    ok(said.get("groove") is True and said.get("intro") is False,
       "the pack hears four on the floor in Groovy's own song: the groove has it, the intro (kick on 1 and 3) doesn't (%s)" % said)
    for hits, expected in [([0, 0, 4, 8], False), ([12, 8, 4, 0, 0, 3], True)]:
        ok(lang.run(P, "four on the floor", E, {"hits": hits}) is expected,
           "each beat needs a kick and extra hits are allowed (%s)" % hits)
    L0, added0, ux0 = lang.pull_in(T, "Where should my file cat-on-keyboard.png go?")
    ok(added0 == [] and ux0 == [], "a plain ask stays in basic Derpish: no pack is pulled in")
    L, added, ux = lang.pull_in(T, "Can you put four on the floor on the kick for the drop?")
    ok(added == ["electronic-music"] and L.program("four on the floor", E),
       "an ask that touches music outside basic Derpish pulls in the electronic music pack, and only then")
    loft = os.path.join(REPO, "modules", "groovy", "loft")   # Groovy's panels are rows in its saved state (PR 422)
    panels = {r["panel"] for r in csv.DictReader(open(os.path.join(loft, "receipt", "state", "panels.csv")))}
    page = open(os.path.join(loft, "loft.html"), encoding="utf-8").read()
    real = [u for u in ux if u["where"].split("#")[1].split()[0] in panels and (".in-keys" not in u["where"] or "in-keys" in page)]
    ok({u["collection"] for u in ux} >= {"piano keyboard", "step grid", "mixer"} and len(real) == len(ux),
       "the whole kit comes in with it: the pack's screen pieces, and each names a real Groovy panel (the piano keyboard is the instrument panel's keys)")
    ok(lang.pull_in(L, "four on the floor again")[1] == [], "once the kit is in, the same words don't pull it in twice")
    import shutil
    import json
    import subprocess
    if shutil.which("node"):
        js = os.path.join(HERE, "views", "derpish-learn.js")
        out = subprocess.run(["node", "-e", "const D=require(%r);const u=D.understand('put four on the floor on the kick');"
                              "const p=D.understand('where should cat.png go');const music=D.learn(u.packs[0]);"
                              "console.log(JSON.stringify([u.packs,p.packs,music.kits.map(k=>k.id),"
                              "music.rows.filter(r=>r.table==='steps').map(r=>r.row)]))" % js],
                             capture_output=True, text=True, check=True).stdout
        packs, plain, kits, steps = json.loads(out)
        ok([packs, plain, kits] == [["electronic-music"], [], ["kit:piano-keyboard", "kit:step-grid", "kit:mixer"]],
           "the browser file gives the Groovy studio the same answer: understand() names the pack, learn() hands over its kits")
        with open(os.path.join(HERE, "packs", "electronic-music", "steps.csv"), newline="", encoding="utf-8") as f:
            ok(steps == list(csv.DictReader(f)), "learn() gives Groovy every music step in source order")


def t27_real_runs_feed_back():
    """Will (2026-12-17): keep developing Pip and Derpish from real model runs; every failed test is data. Run 1's
    failures (Qwen3-1.7B on BEAST) each became a check, and the run itself is rows in findings/trials.csv."""
    import csv
    import unsure
    here = os.path.dirname(os.path.abspath(__file__))
    rows = list(csv.DictReader(open(os.path.join(here, "findings", "trials.csv"), newline="", encoding="utf-8")))
    ok(len(rows) >= 13 and {r["leg"] for r in rows} >= {"up", "pip", "down", "teach"}, "every run is kept as rows, one per case and leg (%d)" % len(rows))
    ok(all(r["ok"] == "yes" for r in rows if r["leg"] == "pip"), "Pip (rows, not a model) got every case right in every run")
    ok(all(r["kind"] for r in rows if r["ok"] == "no"), "every failure says what kind it was")
    tiny = 'Ooh. Two answers. Which one you mean? Pip waits! ~'
    ok(unsure.relayed(tiny, '"\\"Ooh. Two answers. Which one you mean? Pip waits!\\"" Pip asked which reading.') == [],
       "quote marks, escapes and Pip's closing '~' are wrapping: a word-for-word quote passes")
    ok(unsure.relayed(tiny + " like V015.", '"%s like V015." The other is V016.' % tiny[:-2]) != [], "a visit the gloss invents (V016) is caught")
    T = lang.Language()
    said = lang.render_steps(T, "folder for", "door", "little")
    rows2, asks = unsure.instruct(T, "door", said + ['6. *move to*: if *photo*, then "Music", if not, then "stay".'], takes=("file",))
    ok(len(rows2) == 6 and asks == ["*move to* goes nowhere. Big one, where does it go?"],
       "a taught step that nothing uses makes Pip ask where it goes, instead of saying yes to a rule that does nothing")
    ok(unsure.instruct(T, "door", said, takes=("file",))[1] == [], "the person's own rows have no step that goes nowhere")


def t29_three_layers():
    """Will (2026-12-17): core Derpish is feature complete (even when it takes more words than English); High Derpish
    adds shortcuts and ways to keep answers short, not functionality; packs are mostly terms and how they relate."""
    import csv
    here = os.path.dirname(os.path.abspath(__file__))
    layers = {r["layer"]: r for r in csv.DictReader(open(os.path.join(here, "rows", "layers.csv"), encoding="utf-8"))}
    ok(set(layers) == {"core", "high", "home", "dialect", "shared"} and all(layers[k]["in a codebase"] for k in layers),
       "the layers (core, High, a home, Dialect packs), what each may add, and what each is in a codebase are rows (words and code grow the same way)")
    rows = list(csv.DictReader(open(os.path.join(here, "rows", "tiers.csv"), encoding="utf-8")))
    hi = {r["word"] for r in rows}
    spelled = [r for r in rows if not r["said in core"].startswith("gap:")]
    ok(all(r["said in core"] for r in rows), "every High word says how it is said in core, or names the core gap")
    ok(all(r["core words"] and all(w in T.words and w not in hi for w in r["core words"].split("|")) for r in spelled),
       "a High word's core spelling uses core words only: %s" % ", ".join(r["word"] for r in spelled))

    class R:
        def one(self, p, x):
            return p(x)
    O, r = lang.OPS, R()
    g = {"a": [1, 2, 3], "b": [], "c": [10]}
    ok(O["count_each"](r, g) == O["each_pile"](r, g, len), "count each is each pile, then count: the same answer")
    ok(O["total_of"](r, {"a": 2, "b": 3}) == O["add_up"](r, O["values_of"](r, {"a": 2, "b": 3})), "total of is add up of values of: the same answer")
    dbl = lambda x: x * 2
    ok(O["add_up_each"](r, g, dbl) == O["each_pile"](r, g, lambda v: O["add_up"](r, O["each"](r, v, dbl))),
       "add up each is each pile, then each, then add up: the same answer")
    gaps = [r["word"] for r in rows if r["said in core"].startswith("gap:")]
    ok(gaps, "found, not failed: High words core can't say yet, each naming the building block core lacks (%s)" % ", ".join(gaps))
    ok(not hi & {"each", "keep", "group", "keys of", "days from", "held when"},
       "building blocks (each, keep, group, keys of, days from, held when) are core, not High")
    ok(all(not os.path.exists(os.path.join(here, "packs", p, "words.csv")) for p in os.listdir(os.path.join(here, "packs"))),
       "no pack brings a building block of its own")
    alias = [(n, s_) for (n, s_), st in T.steps.items() if s_ == "healthcare" and n in ("member months", "stay money by month")]
    ok(len(alias) == 2 and all(len(T.steps[k]) == 1 for k in alias) and T.program("months covered", "calendar"),
       "spreading over days and months is core (calendar); 'member months' and 'stay money' are healthcare's words for it, one step each")


def t30_unsure_tries_and_intent():
    """Will (2026-12-17): agents need the full ability to turn uncertainty into ideas they can pass on; 'try stuff and
    see how it goes' is a branch point said exactly; and workflow rows clarify intent, they don't command."""
    H, O = lang.Held, lang.OPS
    ok(lang.unsure_kinds() == ["missing", "cannot judge", "disagree", "readings", "late fix", "worked out", "guess"],
       "the seven kinds of unsure are rows every agent shares (guess added by the gap speedrun, G8)")
    ok(O["unsure_as"](None, "missing", "no end day") == H("no end day", "missing") and H("x", "missing") != H("x"),
       "unsure as says which kind, and the kind travels with the held answer")
    try:
        O["unsure_as"](None, "kinda", "x")
        bad = False
    except ValueError:
        bad = True
    ok(bad, "an unsure kind that isn't in the rows is refused, so nobody invents a new shade of maybe")

    class R:
        def one(self, p, x):
            return p(x)
    fast, careful = (lambda b: b["warmth"] <= 8), (lambda b: b["warmth"] <= 5)
    tried = O["try_each"](R(), [fast, careful], {"warmth": 7}, lambda got: "kept" if got else "turned away")
    ok([v["how it went"] for v in tried.values()] == ["kept", "turned away"] and all("result" in v for v in tried.values()),
       "try each keeps every way it tried, each with how it went; nothing is chosen")
    named = {"fast": tried[fast], "careful": tried[careful]}
    rows = lang.branch_rows(named, "fork:box-rule", "claude/derpish", "branch:claude/derpish-code")
    ok([(r["option"], r["depth"]) for r in rows] == [("careful", "tried"), ("fast", "tried")] and all("how it went" in r["label"] for r in rows),
       "the ways tried become decision-fork option rows (depth: tried), so the ones not chosen stay saved")
    boom = O["try_each"](R(), [lambda b: H("too hot to tell", "cannot judge")], {}, lambda g: "x")
    ok(list(boom.values())[0]["how it went"] == H("too hot to tell", "cannot judge"), "a way that couldn't be worked out stays held, not judged")
    w = O["your_way"](None, "make it cheerful", "the picture")
    ok(w == H("your way: make it cheerful", "cannot judge"),
       "your way says the intent and hands over: held until an agent's own skill does it and says what it did")
    T2 = lang.Language()
    ok(all(x in T2.words for x in ("try each", "unsure as", "your way")) and not set(lang.tiers(T2)) & {"try each", "unsure as", "your way"},
       "trying, being unsure and handing over are core Derpish, for every agent")


def t31_pieces_of_an_ask():
    """Will (2026-12-17): work breaks where sentences break; tie every step to the piece of the ask it serves."""
    import sys as _s
    _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "findings"))
    import clauses
    ok(clauses.pieces("Can we give out this box? It's at 7 degrees and has 3 days left.") == ["Can we give out this box", "It's at 7 degrees", "has 3 days left"],
       "an ask splits at its punctuation and joining words")
    ok(clauses.pieces("Where should my file cat-on-keyboard.png go?") == ["Where should my file cat-on-keyboard.png go"], "a dot inside a file name is not a break")
    P = lang.Language(packs=["food-safety"])
    ps, rows, unserved = clauses.tie(P, "Can we give out this box? It's at 7 degrees and has 3 days left.", "safe to give", "business/food pantry/food safety")
    ok(unserved == [1] and any(r["serves"] == "piece 3" for r in rows),
       "the tie says which piece no step serves ('7 degrees': nothing says warmth is in degrees), the gap run 3 found too")


def t26_personal_derpy_grows():
    """Will (2026-12-16): Personal Derpy has a way to grow both the language and the toolkit when its person names a gap."""
    import shutil
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        gaps = os.path.join(d, "gaps.csv")
        lang.note_gap("sam", "word", "hook", "personal/sam", "The catchy part of a song that comes back again.", "2026-12-16T23:58:00Z", gaps)
        lang.note_gap("sam", "tool", "drum pads", "personal/sam", "Big squares to tap the drums in by hand.", "2026-12-16T23:59:00Z", gaps)
        lang.note_gap("sam", "word", "zorp", "personal/sam", "not approved", "2026-12-17T00:00:00Z", gaps)
        name = "zz-personal-sam-test"
        pack = os.path.join(lang.PACKS, name)
        try:
            os.makedirs(pack)
            with open(os.path.join(pack, "pack.csv"), "w") as f:
                f.write("key,value\nname,sam's own\nversion,1\nscope,personal/sam\nneeds,\nsays,What Sam has taught their Derpy.\n")
            with open(os.path.join(pack, "scopes.csv"), "w") as f:
                f.write("scope,uses,says,source\npersonal/sam,,The words one person gave it.,the person\n")
            wrote = lang.grow_personal(pack, gaps, approved=[("word", "hook"), ("tool", "drum pads")])
            P = lang.Language(packs=[name])
            bad = [c for c, g, _ in lang.check(P) if not g]
            ux = lang.pack_ux(name)
        finally:
            shutil.rmtree(pack, ignore_errors=True)
    ok(len(wrote) == 2 and ("personal/sam", "hook") in P.terms and ("personal/sam", "zorp") not in P.terms,
       "the gaps the person approved go into their own pack, a word to its terms and a tool to its toolkit; the rest wait")
    ok(not bad and [u["collection"] for u in ux] == ["drum pads"], "the grown pack passes every check before it is used, and carries the new tool (%s)" % bad)


def t32_rpg_packs():
    """Will (2026-12-17/18): an RPG demo on human-made work we can credit: Ironsworn rules (Shawn Tomkin, CC BY 4.0)
    and The Wind in the Willows world (Kenneth Grahame, 1908, public domain), a rules helper and a companion who talks."""
    R, W = "games/ironsworn", "games/river bank"
    base = lang.Language()
    ok(base.program("action roll", R) is None, "the RPG packs stay shelved until an ask needs them")
    T, added, _ = lang.pull_in(base, "Ratty, I rolled a 5 on the action die in the Wild Wood and the challenge dice show 3 and 8.")
    ok({"ironsworn", "willows"} <= set(added) and "tabletop" not in added,
       "an ask with Ironsworn and Willows words pulls in both packs, and 'dice' inside 'challenge dice' does not pull in another game (%s)" % added)
    roll = lambda d, s, a, c1, c2: {"action die": d, "stat": s, "adds": a, "challenge one": c1, "challenge two": c2}
    cases = [(roll(5, 2, 0, 3, 8), "weak hit"), (roll(6, 3, 2, 9, 10), "weak hit"), (roll(6, 3, 0, 2, 5), "strong hit"),
             (roll(1, 1, 0, 9, 9), "miss"), (roll(4, 2, 1, 7, 7), "miss")]
    got = [lang.run(T, "action roll", R, {"roll": r}) for r, _ in cases]
    ok(got == [w for _, w in cases], "the action roll reads as the SRD says: the score is capped at 10, ties go to the challenge dice (%s)" % got)
    ok(lang.run(T, "is a match", R, {"roll": roll(4, 2, 1, 7, 7)}) and not lang.run(T, "is a match", R, {"roll": roll(5, 2, 0, 3, 8)}),
       "matching challenge dice say a twist")
    ok([lang.run(T, "face danger", R, {"roll": r}) for r in (roll(6, 3, 0, 2, 5), roll(5, 2, 0, 3, 8), roll(1, 1, 0, 9, 9))]
       == ["take 1 momentum", "a cost", "pay the price"], "face danger: strong takes momentum, weak succeeds at a cost, a miss pays the price")
    ok(lang.run(T, "is risky", W, {"place": "the Wild Wood"}) and not lang.run(T, "is risky", W, {"place": "Toad Hall"}),
       "the world says where it is risky to go, from Grahame's own places")
    line = "*answer* is yes: the Wild Wood is risky."
    said = lang.skin(T, "ratty", [line])
    ok(said != [line] and lang.unskin(T, "ratty", said) == [line], "Ratty says the rows his own way, and his words read back to the same rows")
    credit = {p: open(os.path.join(lang.PACKS, p, "pack.csv")).read() for p in ("ironsworn", "willows")}
    ok("Shawn Tomkin" in credit["ironsworn"] and "CC BY 4.0" in credit["ironsworn"] and "Kenneth Grahame" in credit["willows"],
       "each pack credits the human who made the work, with its licence")


def t33_high_is_the_full_shelf():
    """Will (2026-12-18): High Derpish is Derpish, plus every community's pack, plus the shortcut procedures. A tiny agent
    speaks Derpish and its own home. Packs for a field, a context or a person's own RPG are Dialect packs, outside High
    until a community adopts one."""
    shelf = lang.high_shelf(T)
    ok(shelf["homes"] == sorted(lang.expansions(T)) and len(shelf["homes"]) == 7, "High carries all seven homes' own words")
    ok(shelf["shortcuts"] and all(lang.tiers(T)[w] == "high" for w in shelf["shortcuts"]), "High carries the shortcut procedures")
    ok(lang.speaks(T) == set(T.scopes), "a big agent speaks all of High Derpish")
    mend = lang.speaks(T, "mend")
    ok("more/mend" in mend and "more/lantern" not in mend and "calendar" in mend,
       "a tiny Mend agent speaks Derpish and Mend's own words, not Lantern's")
    ok("ironsworn" in lang.dialect_packs() and "ironsworn" not in shelf["dialects adopted"],
       "a Dialect pack stays outside High until a home names one of its scopes")
    ok(all(a in lang.dialect_packs() for a in shelf["dialects adopted"]), "only packs on the shelf can be adopted")


def t34_dialect_home_cuts():
    """Will (2026-12-18): each Dialect pack comes as its full High Derpish version plus a version for each of the seven
    archetypes, which sharpens their differences and gives each a clear role, so adding dialects doesn't wash out the
    homes. Hearth speaks the whole thing, High Derpish included."""
    P = lang.Language(packs=["ironsworn", "willows"])
    for pack in ("ironsworn", "willows"):
        ok(lang.cut_problems(P, pack) == [], "%s has a cut for every home, each with a role, its own words, none the same (%s)"
           % (pack, lang.cut_problems(P, pack)))
    full = lang.dialect_for(P, "ironsworn")
    ws, ln = lang.dialect_for(P, "ironsworn", "workshop"), lang.dialect_for(P, "ironsworn", "lantern")
    ok(lang.dialect_for(P, "ironsworn", "hearth") == full and ws < full and ln < full,
       "Hearth says the whole dialect; the Workshop and the Lantern each say only their cut")
    ok("is a fair roll" in ws and "is a fair roll" not in ln and "goes past the cap" in ln,
       "each home gets its own job in the dialect: the Workshop checks the dice, the Lantern checks the cap")
    r = lambda a, b, c, x, y: {"action die": a, "stat": b, "adds": c, "challenge one": x, "challenge two": y}
    ok(lang.run(P, "is a fair roll", "games/ironsworn/workshop", {"roll": r(5, 2, 0, 3, 8)})
       and not lang.run(P, "is a fair roll", "games/ironsworn/workshop", {"roll": r(7, 2, 0, 3, 8)}), "a d6 can't show 7")
    ok(lang.run(P, "goes past the cap", "games/ironsworn/lantern", {"roll": r(6, 3, 2, 9, 10)})
       and not lang.run(P, "goes past the cap", "games/ironsworn/lantern", {"roll": r(5, 2, 0, 3, 8)}), "6 + 3 + 2 goes past 10")
    lt = lang.speaks(P, "lantern")
    ok("games/ironsworn/lantern" in lt and "games/ironsworn/workshop" not in lt and lang.speaks(P, "hearth") == set(P.scopes),
       "a tiny Lantern agent speaks its own cut and not the Workshop's; Hearth speaks every cut and all of High")


def t35_in_order_of():
    """Will (2026-12-18, Gearwell playback): 'newest row for each key' comes up in every feed. Core gets the building
    blocks (in order of, first of, last of); High says newest of; first group and last group are now spelled in core."""
    class R:
        def one(self, p, x):
            return p(x)
    O, r = lang.OPS, R()
    rows = [{"id": "a", "file": "2025-03"}, {"id": "a", "file": "2025-05"}, {"id": "a", "file": "2025-04"}]
    by_file = lambda x: x["file"]
    ok([x["file"] for x in O["in_order_of"](r, rows, by_file)] == ["2025-03", "2025-04", "2025-05"], "in order of lines rows up by a field")
    ok(O["newest_of"](r, rows, by_file) == O["last_of"](r, O["in_order_of"](r, rows, by_file)) == rows[1],
       "newest of is the last of them in order: the same answer, said shorter")
    ok(isinstance(O["first_of"](r, []), lang.Held), "the first of nothing is held, not guessed")
    g = {"2025-01": [1], "2025-02": [2]}
    ok(O["first_group"](r, g, 100) == O["new_row"](r, O["first_of"](r, O["keys_of"](r, g)), 100)
       and O["last_group"](r, g, 100) == O["new_row"](r, O["last_of"](r, O["keys_of"](r, g)), 100),
       "first group and last group are now said in core words")


def t40_derpish_as_bits():
    """Will (2026-12-18): Derpish in binary, with AND/OR on clean blocks, and the logic split so there is a road down
    to machine code. Bytecode reads back to the same rows; bit-planes lowered from rows/lowering.csv agree with the
    interpreter, held rows included."""
    import sys as _s
    _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "findings"))
    import bits
    P = lang.Language(packs=["ironsworn", "willows", "food-safety"])
    H = lang.Held("pending", "missing")
    shelf = lang.Language(packs=bits.PACKS)
    dice = {"challenge one": 2, "challenge two": 2}
    for program, scope, arg, rows in [
            ("is a six", "games/tabletop/rules", "die", [6, H, None, 5]),
            ("families served", "business/food pantry", "state",
             [{"hours": h, "boxes": b} for h in (2, H, None, 0) for b in (H, None, 31, 0)] + [H]),
            ("is a match", "games/ironsworn", "roll",
             [dice, H, {}, {"challenge one": None, "challenge two": None}, {"challenge one": H, "challenge two": H}, {"challenge one": H, "challenge two": 2}]),
            ("action roll", "games/ironsworn", "roll",
             [dict(dice, stat=1, adds=x, **{"action die": 4}) for x in (0, H, None, 1)] + [H]),
            ("goes to", "music/groovy", "channel", [{"kind": x} for x in ("drum", H, None, "voice")] + [H]),
            ("came by ambulance", "healthcare/returns/intake", "visit",
             [{"intake": x} for x in ("ambulance", H, None, "walk")] + [H]),
            ("came by ambulance", "healthcare/returns/any leg", "visit",
             [{"intake": x, "earlier leg": H} for x in ("ambulance", "walk")])]:
        report = bits.check_planes(shelf, program, scope, arg, rows)
        ok(report["agree"] == len(rows), "%s/%s distinguishes missing and held lanes" % (scope, program))
    # C53 in lowering.csv requires a hold here even though Python's "x in xs" returns False.
    places = bits.Planes(shelf, "games/river bank", bits.Block([None, H]), "place")
    ok(places.run("is risky") == ("bits", 0, 1) and places.no_from_missing == 1,
       "only plain missing counts as a membership no")
    back = [k for k in P.steps if bits.unpack_program(P, k, bits.pack_program(P, k))
            != [{c: r[c] for c in ("program", "scope", "step", "name", "word", "args")} for r in P.steps[k]]]
    ok(not back, "every program packs to bytes and reads back to the same step rows (%s)" % back[:3])
    for program, scope, rows in [("is a fair roll", "games/ironsworn/workshop", bits.rolls(400)),
                                 ("action roll", "games/ironsworn", bits.rolls(400, seed=3)),
                                 ("is risky", "games/river bank", bits.places(400))]:
        r = bits.check_planes(P, program, scope, "place" if program == "is risky" else "roll", rows)
        ok(r["agree"] == r["rows"], "%s on bit-planes agrees with the interpreter on %d/%d rows, %d held" % (program, r["agree"], r["rows"], r["held"]))
    pantry = [{"hours": h, "boxes": b} for h in (None, 0, 2, -3, 2**64) for b in (None, 1, 30, 2**70)]
    r = bits.check_planes(P, "families served", "business/food pantry", "state", pantry)
    ok(r["agree"] == len(pantry) and r["held"] == 8, "times broadcasts the pantry rate and preserves holds and large products")
    operands = ([None, -2, 0, 2**63, 7, 0], [7, 3, None, 2, 0, 7])
    kernels = bits.kernels(bits.Block([{} for _ in operands[0]]))
    ok(kernels["mul"](*operands) == [None, -6, None, 2**64, 0, 0], "times preserves zero products and missing lanes")
    ok(kernels["fits_mul"](*operands) == 0b111010, "times marks pairs known when both operands are present, including zero")
    prim = {r["primitive"] for r in csv.DictReader(open(os.path.join(lang.ROWS, "primitives.csv"), encoding="utf-8"))}
    used = {x for r in bits.lowering(P).values() for x in r["lanes"].split("|") if x}
    ok(used <= prim, "every primitive a word lowers to has a kernel row (%s)" % sorted(used - prim))
def t41_words_from_the_chips():
    """Will (2026-12-18): ideas met at the chip level go into Derpish when they help us with our data. From the metal
    thread: larger of, both, any of, out of and look up are core; date words and keep treat a hold honestly."""
    import fractions

    class R:
        def one(self, p, x):
            return p(x)
    O, r, H = lang.OPS, R(), lang.Held("not known", "missing")
    ok(O["larger_of"](r, 20, 30) == 30, "larger of: core had only the smaller")
    ok(O["both"](r, False, H) is False and O["both"](r, True, H) == H and O["both"](r, True, True) is True,
       "both: a known no decides it even beside a hold; otherwise the hold travels")
    ok(O["any_of"](r, True, H) is True and O["any_of"](r, False, H) == H and O["any_of"](r, False, False) is False,
       "any of: a known yes decides it even beside a hold; otherwise the hold travels")
    ok(O["out_of"](r, 3, 4) == fractions.Fraction(3, 4) and O["out_of"](r, 1, 3) * 3 == 1 and isinstance(O["out_of"](r, 1, 0), lang.Held),
       "out of is exact (a third times three is one) and out of nothing is held")
    ok(O["look_up"](r, {"a": 1}, "a") == 1 and isinstance(O["look_up"](r, {"a": 1}, "b"), lang.Held), "look up reads one pile; a missing key is held")
    ok(isinstance(O["month_of"](r, None), lang.Held) and isinstance(O["year_of"](r, None), lang.Held), "a missing day is held, not an error")
    ok(O["keep"](r, [1, 2, 3], lambda x: H if x == 2 else True) == [1, 3], "keep doesn't keep a row whose answer is held")


def t42_compares_hold():
    """The metal thread (2026-12-18): compare and number words hold on a missing side instead of raising, so both and
    any of can follow their own rule: a known no (or yes) on one side decides, even when the other side is missing."""
    class R:
        def one(self, p, x):
            return p(x)
    O, r = lang.OPS, R()
    ok(all(isinstance(O[w](r, None, 1), lang.Held) for w in ("at_least", "is_before", "plus", "minus", "times", "smaller_of", "larger_of", "out_of")),
       "a missing side is held, not an error")
    ok(isinstance(O["not_"](r, O["is_before"](r, None, 5)), lang.Held) and O["not_"](r, None) is True,
       "not of a held answer holds (Held is falsy, so plain not gave yes); plain missing still counts as no")
    h = O["smaller_of"](r, None, 65536)
    ok(isinstance(O["is_same"](r, h, None), lang.Held) and isinstance(O["is_same"](r, 7, h), lang.Held)
       and O["is_same"](r, None, None) is True and O["is_same"](r, None, 7) is False,
       "is: a held side travels; plain missing stays a value (missing is missing, missing is not 7)")
    ok(O["out_of"](r, O["divided_by"](r, 35, 1), -1) == -35, "out of takes a whole float from divided by (35 / 1 = 35.0, out of -1 is -35)")
    ok(isinstance(O["out_of"](r, 402, None), lang.Held), "out of with a missing bottom holds (Fraction(402, None) would quietly give 402)")
    ok(O["both"](r, O["at_least"](r, None, 5), O["at_least"](r, 1, 5)) is False, "both: the known no decides, the missing side doesn't matter")
    ok(O["any_of"](r, O["at_least"](r, None, 5), O["at_least"](r, 9, 5)) is True, "any of: the known yes decides")
    ok(isinstance(O["both"](r, O["at_least"](r, None, 5), O["at_least"](r, 9, 5)), lang.Held), "otherwise the hold travels")


def t43_holds_sort_last():
    """The metal break-it round (Antigravity and Codex, 2026-12-18): sorting texts with a hold raised, once could not
    take a hold, and the day before the first day raised. Holds now sort after every value, in input order."""
    class R:
        def one(self, p, x):
            return p(x)
    O, r, H = lang.OPS, R(), lang.Held
    xs = ["b", "", H("m"), "a", H("k")]
    ok(O["in_order_of"](r, xs, lambda x: x) == ["", "a", "b", H("m"), H("k")], "in order of: holds after every value, in input order")
    ok(O["once"](r, xs + [H("m"), "a"]) == ["", "a", "b", H("m"), H("k")], "once takes holds (equal holds hash alike)")
    ok(O["put_together"](r, [["b", H("m")], ["a", H("m")]]) == ["a", "b", H("m")], "put together takes holds too")
    ok(isinstance(O["day_before"](r, lang.dt.date.min), H) and isinstance(O["day_before"](r, None), H)
       and O["day_before"](r, lang.dt.date(2026, 1, 1)) == lang.dt.date(2025, 12, 31), "day before the first day (or no day) holds")
    import compile as cp
    ns = {"dt": lang.dt, "collections": lang.collections}
    for h in cp.HELPERS:
        exec(cp.inspect.getsource(h), ns)
    ok(eval("held_last(list(dict.fromkeys(xs)))", ns, {"xs": [x if not isinstance(x, H) else ns["Held"](x.note) for x in xs]})[:3] == ["", "a", "b"],
       "the Python template sorts the same way")


def t_b35_held_groups():
    """DP2/3. Exercise a date word already available before the date-parts patch."""
    import compile as gen
    t = lang.Language()
    name, scope = key = "calendar piles", "calendar"

    def engines(word, takes, args):
        t.programs[key] = dict(program=name, scope=scope, takes=takes, gives="result",
                               says="calendar piles", about="test", source="B35")
        t.steps[key] = [dict(program=name, scope=scope, step="1", name="result", word=word, args=args)]
        ns = {}
        exec(gen.to_python(t, *key), ns)
        yield "interpreter", lambda *xs: lang.run(t, *key, dict(zip(takes.split("|"), xs))), lang.Held
        yield "loaded", gen.load_python(t, *key), lang.Held
        yield "standalone", ns["answer"], ns["Held"]

    day = dt.date(2024, 3, 1)
    leap = dt.date(2024, 2, 29)
    for word in ("group", "count by"):
        for mode, fn, H in engines(word, "days", "days|day before"):
            h = H("disputed", "cannot judge")
            missing = H("no day to take the day before of", "missing")
            result = fn([h, day, None, leap, None])
            piles = [[leap], [day], [h], [None, None]]
            ok(list(result) == [dt.date(2024, 2, 28), leap, h, missing]
               and list(result.values()) == (piles if word == "group" else [1, 1, 1, 2]),
               mode + " " + word + " keeps distinct holds in input order and merges equal holds")
    for word, args in (("keys of", "piles"), ("values of", "piles"), ("first group", "piles|amount"),
                       ("last group", "piles|amount"), ("share out", "amount|piles")):
        for mode, fn, H in engines(word, args, args):
            h, k = H("z"), H("a")
            piles = {h: 2, day: 1, k: 3}
            want = {"keys of": [day, h, k], "values of": [1, 2, 3], "first group": {day: 7},
                    "last group": {k: 7}, "share out": {day: 2, h: 2, k: 3}}
            ok(fn(*[7 if x == "amount" else piles for x in args.split("|")]) == want[word],
               mode + " " + word + " follows the same held-last order")
    for mode, fn, H in engines("day of month", "period|number", "period|number"):
        h = H("disputed", "cannot judge")
        ok(fn(h, 1) is h and fn("2024-02", h) is h and fn(None, 1).kind == "missing"
           and fn("2024-02", None).kind == "missing" and fn("2024-02", 29) == leap
           and fn("2024-02", 30) is None, mode + " day of month guards both inputs")


def t44_high_shortcuts_for_hearth():
    """2026-12-19: the Hearth model's kit needs more High words it can translate. Seven shortcuts that say how steps act
    together (no field words), each the same answer as its core spelling, in the interpreter and the Python template."""
    class R:
        def one(self, p, x):
            return p(x)
    O, r, H = lang.OPS, R(), lang.Held
    xs, odd, key = [3, 8, 5, 2, 7, 4], (lambda x: x % 2 == 1), (lambda x: -x)
    kept = O["keep"](r, xs, odd)
    same = {
        "oldest_of": (O["oldest_of"](r, xs, key), O["first_of"](r, O["in_order_of"](r, xs, key))),
        "count_where": (O["count_where"](r, xs, odd), O["count"](r, kept)),
        "any_where": (O["any_where"](r, xs, odd), O["at_least"](r, O["count"](r, kept), 1)),
        "every_where": (O["every_where"](r, xs, odd), O["is_same"](r, O["count"](r, kept), O["count"](r, xs))),
        "share_where": (O["share_where"](r, xs, odd), O["out_of"](r, O["count"](r, kept), O["count"](r, xs))),
        "average_of": (O["average_of"](r, xs), O["divided_by"](r, O["add_up"](r, xs), O["count"](r, xs))),
        "count_different": (O["count_different"](r, xs + xs[:2]), O["count"](r, O["once"](r, xs + xs[:2]))),
        "count_by": (O["count_by"](r, xs, odd), O["each_pile"](r, O["group"](r, xs, odd), lambda v: O["count"](r, v))),
    }
    ok(all(a == b for a, b in same.values()), "each new High word gives the same answer as its core spelling (%s)"
       % [k for k, (a, b) in same.items() if a != b])
    ok(isinstance(O["share_where"](r, [], odd), H) and isinstance(O["average_of"](r, []), H) and O["every_where"](r, [], odd) is True,
       "an empty list: share and average hold, every one of nothing says yes")
    import compile as cp
    tpl = cp.templates(lang.Language(), "python")
    ns = {"dt": lang.dt, "collections": lang.collections}
    for h in cp.HELPERS:
        exec(cp.inspect.getsource(h), ns)
    exec(cp.inspect.getsource(cp._groups_by).replace("_groups_by", "groups_by"), ns)
    args = {"oldest of": ("xs", "key"), "count where": ("xs", "odd"), "any where": ("xs", "odd"), "every where": ("xs", "odd"),
            "share where": ("xs", "odd"), "average of": ("xs",), "count by": ("xs", "odd"),
            "count different": ("xs",)}
    env = {"xs": xs, "odd": odd, "key": key}
    bad = []
    for w, a in args.items():
        code = tpl[w]
        for i, n in enumerate(a, 1):
            code = code.replace("{%d}" % i, n)
        got = eval(code, {**ns, **env})  # Comprehensions read globals on Python 3.11.
        want = same[w.replace(" ", "_")][0]
        if got != want:
            bad.append((w, got, want))
    ok(not bad, "the Python template for each says the same (%s)" % bad)


def t50_pile_inputs():
    """Loop variables in a target row must leave same-named program inputs visible."""
    import compile as cp
    table = lang.Language()
    cases = [
        ("values of", {"k": {"b": 6, "a": 10}}, [10, 6]),
        ("divide each", {"amounts": {"a": 10}, "k": {"a": 4}}, {"a": 2.5}),
        ("divide each", {"amounts": {"a": 10}, "v": {"a": 4}}, {"a": 2.5}),
    ]
    for word, inputs, expected in cases:
        key = "check piles", "tables"
        takes = "|".join(inputs)
        table.programs[key] = dict(program=key[0], scope=key[1], takes=takes, gives="result",
                                   says=word + " {1}" + (" by {2}" if len(inputs) == 2 else ""),
                                   about=word, source="C55")
        table.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="result", word=word, args=takes)]
        want = lang.run(table, *key, inputs)
        got = cp.load_python(table, *key)(**inputs)
        ok(got == want == expected, "%s keeps input %s visible" % (word, takes))

    # Exercise the callable template directly, as in the try_each operator test.
    def identity(x):
        return x

    expr = cp.fill(cp.templates(table, "python")["try each"], ["ways", "o", "judge"])
    tried = eval(expr, dict(ways=[identity], o=7, judge=identity, Held=lang.Held))
    ok(tried == {identity: {"result": 7, "how it went": 7}}, "try each passes input o to the option")


def t45_compiled_names_stay_apart():
    """C55 (Codex on DERPY, 2026-12-19): two step names that read alike in Python became one function, so compiled
    code answered 22 or 24 where the interpreter said 23; and the number 01 was a SyntaxError in Python."""
    import compile as cp
    names = {n for (_p, _s), sts in lang.Language().steps.items() for st in sts for n in [st["name"]]}
    names |= {"a b", "a-b", "A b", "a  b", "a_b", "1x", "n 1x", "class"}
    ids = {}
    for n in names:
        ids.setdefault(cp.ident(n), set()).add(n)
    clash = {i: ns for i, ns in ids.items() if len(ns) > 1}
    ok(not clash and all(i.isidentifier() for i in ids), "every name gets its own Python name (%s)" % clash)
    ok(cp.ident("member months") == "member_months", "a plain name still reads as itself")
    ok(cp.number("01") == "1" and cp.number("-007") == "-7" and eval(cp.number("01")) == 1, "01 is written as 1")


def t45_nested_program_names():
    """A program and an input can share a name, both in a call and when passed to each."""
    import compile as cp
    table = lang.Language()

    def add(name, take, steps):
        key = name, "tables"
        table.programs[key] = dict(program=name, scope="tables", takes=take, gives="result",
                                   says=name + " {1}", about=name, source="C55")
        table.steps[key] = [dict(program=name, scope="tables", step=str(i), name=n, word=w, args=a)
                            for i, (n, w, a) in enumerate(steps, 1)]
        return key

    # A comprehension must not rebind the exclusion list inside its own test.
    for arg in ("excluded", "x"):
        key = add("omit matches", "items|" + arg, [("result", "not in", "items|" + arg)])
        fn = cp.load_python(table, *key)
        for items, excluded, want in [(["a", "b", "b"], ["a"], ["b", "b"]), ([1, 2], [2], [1])]:
            ref = lang.run(table, *key, {"items": items, arg: excluded})
            ok(fn(items, excluded) == ref == want, "not in keeps the list named %s for %r" % (arg, items))

    add("increment", "amount", [("result", "plus", "amount|1")])
    for arg in ("expected", "increment"):
        key = add("check increment", arg, [("actual", "increment", "2"), ("result", "is", arg + "|actual")])
        fn = cp.load_python(table, *key)
        for value in (3, 4):
            ok(fn(value) is lang.run(table, *key, {arg: value}) is (value == 3),
               "direct call keeps input %s = %s" % (arg, value))
        key = add("raise amounts", arg, [("result", "each", arg + "|increment")])
        ok(cp.load_python(table, *key)([2, 3]) == lang.run(table, *key, {arg: [2, 3]}) == [3, 4],
           "each keeps input %s" % arg)


def t46_empty_lists_hold_in_python():
    """B35 diaries (Codex on DERPY, 2026-12-19): first of an empty list raised IndexError in compiled Python on all
    2,792 full schedules, where Derpish holds. The same for last of, newest of and oldest of."""
    import compile as cp
    tpl = cp.templates(lang.Language(), "python")
    ns = {"dt": lang.dt, "collections": lang.collections}
    for h in cp.HELPERS:
        exec(cp.inspect.getsource(h), ns)
    got = {w: eval(cp.fill(tpl[w], ["xs", "key"]), ns, {"xs": [], "key": lambda x: x})
           for w in ("first of", "last of", "newest of", "oldest of")}
    ok(all(type(v).__name__ == "Held" for v in got.values()), "an empty list holds in the Python too (%s)" % got)
    ok(eval(cp.fill(tpl["first of"], ["xs"]), ns, {"xs": [4, 5]}) == 4, "a list with things in it still gives its first")


def t47_outer_program_names():
    """C55. The outer definition must leave template calls and decorators intact."""
    import compile as cp
    T = lang.Language()
    pairs = [(2, 9), (9, 2), (4, 4), (-7, -3)]
    for name in ("pick right", "max", "min", "functools", "read date", "pick\0right", "pick\nright"):
        key = (name, "tables")
        T.programs[key] = dict(program=name, scope="tables", takes="left|right", gives="picked",
                               says="pick right from {1} and {2}", about="return right", source="C55")
        rows = [("descending", "at least", "left|right"), ("low", "smaller of", "left|right"),
                ("high", "larger of", "right|left"), ("picked", "either", "descending|low|high")]
        T.steps[key] = [dict(program=name, scope="tables", step=str(i), name=n, word=w, args=a)
                        for i, (n, w, a) in enumerate(rows, 1)]
        ns = {}
        exec(cp.to_python(T, *key), ns)
        if name == "read date":
            ok(ns["read_date"] is not ns["answer"], "the read_date helper survives the export")
        if name == "pick right":
            ok(ns["pick_right"] is ns["answer"], "ordinary exports retain their readable names")
        loaded = cp.load_python(T, *key)
        filename = loaded.__code__.co_filename
        ok(filename.isprintable() and (name != "pick right" or filename == "<derpish pick right>"),
           "readable traceback label for %r" % name)
        ok(not lang.round_trip(T, *key) and all(
            lang.run(T, *key, dict(left=a, right=b)) == b == ns["answer"](a, b) == loaded(a, b)
            for a, b in pairs), "%r picks right in both input orders" % name)


def t_python_docstrings():
    """C55. Row text survives both standalone export and loading, including public wrappers."""
    import compile as cp
    t = lang.Language()
    key = ("day level", "calendar")
    day = D(2026, 12, 21)
    row = t.programs[key]
    for about in (r"Read day\Up", r"Read day\next", 'Read "day"', "one\r\ntwo", "a\0b"):
        row["about"] = about
        expected = "%s (%s, set at %s)" % (about, row["says"], row["scope"])
        ns = {}
        exec(cp.to_python(t, *key), ns)
        want = lang.run(t, *key, {"day": day})
        ok(all(fn(day) == want == day and fn.__doc__ == expected
               for fn in (ns["answer"], cp.load_python(t, *key))), "literal description " + repr(about))


def t48_input_globals():
    """C55. A parameter must leave the decorator and template functions callable."""
    import compile as cp
    T = lang.Language()
    key = ("probe input", "tables")
    for arg, word, value, expected in [
            ("max", "larger of", 3, 3), ("min", "smaller of", 3, 2),
            ("functools", "larger of", 1, 2), ("len", "count", [7, 8, 9], 3)]:
        T.programs[key] = dict(program=key[0], scope=key[1], takes=arg, gives="result",
                               says="probe input {1}", about="check input", source="C55")
        T.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="result",
                             word=word, args=arg if word == "count" else arg + "|2")]
        fn = cp.load_python(T, *key)
        ok(fn.__doc__ == "check input (probe input {1}, set at tables)" and not lang.round_trip(T, *key) and
           lang.run(T, *key, {arg: value}) == expected == fn(value) == fn(**{arg: value}),
           "input %s leaves Python globals available" % arg)


def t_import_names():
    """C55. Imports used by helpers and inline templates survive public names."""
    import compile as cp
    from fractions import Fraction
    t = lang.Language()
    for module, word, left, right, expected in [
            ("fractions", "hours between", dt.datetime(2026, 1, 1), dt.datetime(2026, 1, 1, 1, 30), Fraction(3, 2)),
            ("decimal", "rounded to places", 2.345, 2, 2.35)]:
        for name, arg in [(module, "start"), ("probe imports", module)]:
            key = (name, "tables")
            t.programs[key] = dict(program=name, scope="tables", takes=arg + "|other", gives="result",
                                   says="probe {1} and {2}", about="check imports", source="C55")
            t.steps[key] = [dict(program=name, scope="tables", step="1", name="result", word=word,
                                 args=arg + "|other")]
            inputs = {arg: left, "other": right}
            ns = {}
            exec(cp.to_python(t, *key), ns)
            want = lang.run(t, *key, inputs)
            ok(not lang.round_trip(t, *key) and want == expected and all(
                type(got) is type(want) and got == want for got in
                (ns["answer"](**inputs), cp.load_python(t, *key)(**inputs))),
               "%s with %s as program and %s as input" % (word, name, arg))


def t_text_holds():
    """C55: missing text is distinct from the four characters 'None'."""
    import compile as cp
    t = lang.Language()
    key = ("text probe", "tables")
    t.programs[key] = dict(program=key[0], scope=key[1], takes="text", gives="result",
                           says="inspect {1}", about="text probe", source="C55")
    for word, note in (("length of", "no text to measure"), ("lines of", "no text to split")):
        t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="result", word=word, args="text")]
        ns = {}
        exec(cp.to_python(t, *key), ns)
        for mode, fn, held in (("loaded", cp.load_python(t, *key), lang.Held),
                               ("standalone", ns["answer"], ns["Held"])):
            missing = lang.run(t, *key, {"text": None})
            ok(missing == lang.Held(note, "missing") and fn(None) == held(note, "missing"),
               "%s %s keeps the missing text reason" % (mode, word))
            prior = held("earlier problem", "cannot judge")
            ok(fn(prior) is prior and all(fn(x) == lang.run(t, *key, {"text": x})
                                         for x in ("", "None", "a\r\nb\n", 0, False)),
               "%s %s passes holds through and converts present values" % (mode, word))


def t_binary_holds():
    """C55: preserve the first missing or held side, including its reason."""
    import compile as cp
    import itertools
    t = lang.Language()
    key = ("binary probe", "tables")
    t.programs[key] = dict(program=key[0], scope=key[1], takes="left|right", gives="held2",
                           says="compare {1} and {2}", about="binary probe", source="C55")

    def norm(x):
        return (x.note, x.kind) if hasattr(x, "note") else x

    for word in ("plus", "minus", "times", "smaller of", "larger of", "at least",
                 "later of", "earlier of", "days from", "is before"):
        dates = word in ("later of", "earlier of", "days from", "is before")
        values = [D(2024, 2, 28), D(2024, 3, 1)] if dates else [-2, 0, 3]
        t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="held2", word=word, args="left|right")]
        ns = {}
        exec(cp.to_python(t, *key), ns)
        for mode, fn, held in (("loaded", cp.load_python(t, *key), lang.Held),
                               ("standalone", ns["answer"], ns["Held"])):
            def cases(cls):
                return values + [None, cls("left reason", "missing"), cls("right reason", "cannot judge")]

            pairs = list(zip(cases(lang.Held), cases(held)))
            for (a, x), (b, y) in itertools.product(pairs, repeat=2):
                want = lang.run(t, *key, {"left": a, "right": b})
                assert norm(fn(x, y)) == norm(want), (word, mode, a, b, want)
            ok(True, "%s %s preserves both operand orders across %d cases" % (mode, word, len(pairs)**2))
def t52_sql_numbers_never_flip():
    """C55 numbers (codex/beast, 2026-12-19): past 2^53 SQLite rounds whole numbers before dividing, and past 64 bits it
    turns a sum into an inexact decimal, so yes/no answers flipped. Now SQL holds (NULL) there instead of answering wrong."""
    import compile as cp
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE cases(item INTEGER)")
    wrong = []
    for label, steps, center in [("rate", [("n", "plus", "item|1"), ("r", "divided by", "item|n"), ("a", "at least", "r|1")], 2 ** 53),
                                 ("step", [("n", "plus", "item|1"), ("d", "minus", "n|item"), ("a", "at least", "d|1")], 2 ** 63 - 1)]:
        t = lang.Language()
        key = ("numeric check", "tables")
        t.programs[key] = dict(program=key[0], scope=key[1], takes="item", gives=steps[-1][0], says="check {1}", about="", source="C55")
        t.steps[key] = [dict(program=key[0], scope=key[1], step=str(i), name=n, word=w, args=a) for i, (n, w, a) in enumerate(steps, 1)]
        q = cp.to_sql(t, *key, "cases")
        for x in [1, *range(center - 3, min(center + 6, 2 ** 63))]:
            db.execute("DELETE FROM cases")
            db.execute("INSERT INTO cases VALUES (?)", (x,))
            got = db.execute(q).fetchone()[0]
            want = lang.run(t, *key, {"item": x})
            if got is not None and bool(got) != bool(want):
                wrong.append((label, x, want, got))
    ok(not wrong, "SQLite holds rather than flips a yes or no near 2^53 and 2^63 (%s)" % wrong[:3])


def t52_compiled_share():
    """C55: out of checks each side in order before checking for a zero bottom."""
    import compile as cp
    t = lang.Language()
    key = ("check share", "tables")
    t.programs[key] = dict(program=key[0], scope=key[1], takes="left|right", gives="result",
                           says="check share {1} against {2}", about="check share", source="C55")
    t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="result", word="out of", args="left|right")]
    fn = cp.load_python(t, *key)
    cases = [(a, b) for a in (3, None, lang.Held("left")) for b in (4, 0, None, lang.Held("right"))]
    for a, b in cases:
        want = lang.run(t, *key, dict(left=a, right=b))
        got = fn(a, b)
        ok(got == want and type(got) is type(want), "compiled out of (%r, %r) matches %r" % (a, b, want))
    t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="rate", word="divided by", args="left|right"),
                    dict(program=key[0], scope=key[1], step="2", name="result", word="out of", args="rate|right")]
    ok(not lang.round_trip(t, *key) and cp.load_python(t, *key)(1, 0) ==
       lang.run(t, *key, dict(left=1, right=0)) == lang.Held("divided by zero"),
       "a held rate keeps its reason even when the share denominator is zero")


def t49_compiled_held_logic():
    """C55: a decisive boolean wins, both joins undecided holds and any of keeps the first."""
    import compile as cp
    t = lang.Language()
    key = ("check answers", "tables")
    t.programs[key] = dict(program=key[0], scope=key[1], takes="left|right", gives="result",
                           says="check {1} against {2}", about="check answers", source="C55")
    t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="result", word="out of", args="left|right")]
    expected = lang.run(t, *key, {"left": 1, "right": 0})
    produced = cp.load_python(t, *key)(1, 0)
    ok(isinstance(expected, lang.Held) and expected == produced, "loaded producer returns an interpreter hold")
    for word in ("both", "any of"):
        # Give the step the word's name too, so it cannot silently shadow the helper.
        t.programs[key]["gives"] = word
        t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name=word, word=word, args="left|right")]
        fn = cp.load_python(t, *key)
        for source, value in (("interpreter", expected), ("loaded producer", produced)):
            for flag in (True, False):
                for reverse in (False, True):
                    left, right = (flag, expected) if reverse else (expected, flag)
                    want = lang.run(t, *key, {"left": left, "right": right})
                    args = (flag, value) if reverse else (value, flag)
                    got = fn(*args)
                    ok(got is want if isinstance(want, bool) else got is value and want == got,
                       "%s %s%r expected %r, got %r" % (source, word, args, want, got))

        # Standalone exports still carry their own Held definition.
        ns = {}
        exec(cp.to_python(t, *key), ns)
        fn, held = ns["answer"], ns["Held"]
        def local(x):
            return held(x.note, x.kind) if isinstance(x, lang.Held) else x
        for a in (True, False, lang.Held("left unknown", "missing")):
            for b in (True, False, lang.Held("right unknown", "cannot judge")):
                want = local(lang.run(t, *key, {"left": a, "right": b}))
                got = fn(local(a), local(b))
                ok(type(got) is type(want) and got == want,
                   "%s(%r, %r) expected %r, got %r" % (word, a, b, want, got))


def t51_named_options():
    """A list of options arrives as data, after compilation."""
    import compile as cp
    T = lang.Language()
    def add(name, takes, word, args, scope="tables"):
        key = name, scope
        T.programs[key] = dict(program=name, scope=scope, takes=takes, gives="answer",
                               says=name + " " + " and ".join("{%d}" % (i+1) for i in range(len(takes.split("|")))),
                               about=name, source="C55")
        T.steps[key] = [dict(program=name, scope=scope, step="1", name="answer", word=word, args=args)]
        return key

    add("adjust probe", "item", "plus", "item|1", "")
    add("adjust probe", "item", "plus", "item|bonus")
    add("judge probe", "item", "larger of", "item|5")
    add("increment probe", "item", "plus", "item|1")
    for arg in ("o", "max", "functools"):
        key = add("choose probe", "ways|" + arg, "try each", "ways|" + arg + "|judge probe")
        fn = cp.load_python(T, *key)
        for ways, value in (([], 3), (["count"], [1, 2]), (["increment probe"], 3)):
            inputs = {"ways": ways, arg: value}
            expected = lang.run(T, *key, inputs)
            ok(fn(ways, value) == fn(**inputs) == expected, "options %r with %s" % (ways, arg))
        key = add("choose probe", "ways|" + arg + "|extra", "try each", "ways|" + arg + "|judge probe")
        T.steps[key].append(dict(program=key[0], scope=key[1], step="2", name="bonus", word="plus", args="extra|1"))
        fn = cp.load_python(T, *key)
        inputs = {"ways": ["adjust probe"], arg: 3, "extra": 2}
        expected = lang.run(T, *key, inputs)
        ok(fn(*inputs.values()) == fn(**inputs) == expected == {"adjust probe": {"result": 6, "how it went": 6}},
           "scoped option sees a caller step with " + arg)
        try:
            fn(["missing probe"], 3, 2)
        except KeyError as exc:
            ok(exc.args == ("missing probe",), "unknown option keeps its name")
        else:
            ok(False, "unknown option should fail")


    held = fn(["first of"], [], 0)["first of"]
    ok(held["result"] is held["how it went"] and held["result"].note == "nothing to take the first of",
       "a named option that holds bypasses the judge")
    add("nested probe", "item", "try each", "inner ways|item|judge probe")
    key = add("outer probe", "ways|value|inner ways|bonus", "try each", "ways|value|count")
    inputs = {"ways": ["nested probe"], "value": 4, "inner ways": ["adjust probe"], "bonus": 3}
    got = cp.load_python(T, *key)(*inputs.values())
    ok(got == lang.run(T, *key, inputs) and got["nested probe"]["result"]["adjust probe"]["result"] == 7,
       "nested options inherit the original caller's names")


def t53_compiled_lookup():
    """C55: an absent key holds without creating a default pile."""
    from collections import defaultdict
    import compile as cp
    t = lang.Language()
    key = ("find pile", "tables")
    t.programs[key] = dict(program=key[0], scope=key[1], takes="piles|label", gives="result",
                           says="find in {1} under {2}", about="find pile", source="C55")
    t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="result",
                         word="look up", args="piles|label")]
    fn = cp.load_python(t, *key)
    for label in ("full", "empty", "missing", ("two", 2)):
        piles = {"full": [4], "empty": []}
        want = lang.run(t, *key, {"piles": piles, "label": label})
        got = fn(piles, label)
        ok(got == want, "compiled look up under %r agrees with interpreter" % (label,))
    piles = defaultdict(list)
    got = fn(piles, "absent")
    ok(not piles and got == lang.Held("nothing kept under 'absent'", "missing"),
       "missing lookup preserves the key in the reason and leaves the piles untouched")


def t52_high_faces_people():
    """Will (2026-12-19): High Derpish is the side that faces people and big models, phrased the way they talk, so the
    hand-off from a big model to a middleman to plain Derpish flows. Guardrails: natural but never vague (each phrasing
    opens into exactly one High word, so one set of steps), and field words stay in the Dialect packs."""
    import csv
    T = lang.Language()
    rows = lang.phrasings(T)
    high = lang.tiers(T)
    core = {w for (w, _sc) in T.words} if isinstance(next(iter(T.words), None), tuple) else set(T.words)
    ok(rows and all(r["word"] in high or r["word"] in core for r in rows),
       "every phrasing names a Derpish word: High, or a core word models failed to find (gap speedrun G12) (%d phrasings)" % len(rows))
    fill = {1: "apples", 2: "red", 3: "5"}
    bad = []
    for r in rows:
        said = re.sub(r"\{(\d)\}", lambda m: fill[int(m.group(1))], r["phrasing"])
        got = lang.meet(T, said)
        if {w for w, _, _ in got} != {r["word"]}:
            bad.append((r["phrasing"], [w for w, _, _ in got]))
    ok(not bad, "each phrasing reads back as exactly its own High word, never two (%s)" % bad)
    field = {k.lower() for k in lang.pack_index() if " " not in k}
    leaks = [(r["phrasing"], w) for r in rows for w in re.findall(r"[a-z]+", r["phrasing"].lower()) if w in field]
    ok(not leaks, "no phrasing carries a field word from a Dialect pack (%s)" % leaks)
    opened = [lang.open_up(T, w, s) for w, s, _ in lang.meet(T, "how many of the orders are late?")]
    ok(opened == ["how many there are in those of orders for which late"], "a phrasing opens into its core steps (%s)" % opened)
    ok(len({w for w, _, _ in lang.meet(T, "how many visits are there per month")}) == 1, "the most specific phrasing wins")
    ok(lang.meet(T, "tell me a story about apples") == [], "a sentence no phrasing fits is not forced into one")


def have_zones(check, *zones):
    try:
        import zoneinfo
        for zone in zones:
            zoneinfo.ZoneInfo(zone)
    except (ImportError, KeyError) as exc:
        if os.environ.get("DERPISH_REQUIRE_TZDATA") == "1":
            raise
        print("%s skipped: no tzdata (%s)" % (check, exc))
        return False
    return True


def t54_gap_speedrun_words():
    """Gap speedrun (PR 613, 2026-12-19): strict compares, days between/after, smallest/largest of, first/last n of,
    rounded to. Interpreter and compiled Python agree, edges included, and holds travel instead of raising."""
    import compile as cp
    t = lang.Language()
    d = dt.date
    two = [("more than", [(60, 60), (61, 60), (None, 1)]), ("less than", [(59, 60), (60, 60), (lang.Held("x"), 1)]),
           ("days between", [(d(2024, 1, 30), d(2024, 2, 1)), (d(2024, 2, 1), d(2024, 1, 30)), (None, d(2024, 1, 1))]),
           ("days after", [(d(2024, 1, 30), 2), (d(9999, 12, 31), 1), (d(2024, 3, 1), -1)]),
           ("rounded to places", [(2.345, 2), (-2.5, 0), (2.675, 2), (None, 2)]),
           ("first n of", [([1, 2, 3], 2), ([1], 5), ([1, 2], 0)]), ("last n of", [([1, 2, 3], 2), ([1], 5), ([1, 2], 0)])]
    one = [("smallest of", [[3, 1, 2], [], [3, None], [lang.Held("h"), 1]]), ("largest of", [[3, 1, 2], [], [2, lang.Held("h")]])]
    bad = []
    for word, cases in two + one:
        key = ("try " + word, "tables")
        takes = "a|b" if (word, cases) in two else "a"
        t.programs[key] = dict(program=key[0], scope=key[1], takes=takes, gives="r", says="try {1}", about="", source="t54")
        t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="r", word=word, args=takes)]
        fn = cp.load_python(t, *key)
        for c in cases:
            ins = dict(zip(takes.split("|"), c if takes == "a|b" else [c]))
            want = lang.run(t, *key, ins)
            got = fn(*ins.values())
            same = (isinstance(want, lang.Held) and isinstance(got, lang.Held)) or want == got
            if not same:
                bad.append((word, c, want, got))
    ok(not bad, "each gap speedrun word gives the same answer compiled as interpreted, holds included (%s)" % bad[:3])
    # A count can come from arithmetic, including overflow. Neither Python path may guess a count.
    date = d(2024, 2, 1)
    for word, args, pos in [
            ("first n of", ([1, 2], 1), 1), ("last n of", ([1, 2], 1), 1), ("every nth", ([1, 2], 1), 1),
            ("rounded to places", (1.25, 1), 1), ("rounded down to places", (1.25, 1), 1),
            ("rounded up to places", (1.25, 1), 1), ("day each month", (1, date, date), 0),
            ("every day at", (date, 1, "09:00", "UTC"), 1),
            ("numbered from", (["a"], 1), 1), ("from place", (["a"], 1), 1),
            ("local time", (date, "09:00", "UTC", 0), 3),
            ("up to n tries", (date, 1), 1),
            *((word, (1.25, 1), pos) for suffix in ("places", "nearest")
              for word in ("rounded to " + suffix, "rounded down to " + suffix, "rounded up to " + suffix)
              for pos in (range(2) if suffix == "nearest" else [0]))]:
        if word == "local time" and not have_zones("local time offset checks", "UTC"):
            continue
        key = ("try " + word, "tables")
        names = "abcd"[:len(args)]
        takes = "|".join(names)
        t.programs[key] = dict(program=key[0], scope=key[1], takes=takes, gives="r", says="try {1}", about="", source="t54")
        t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="r", word=word, args=("month of|" if word == "up to n tries" else "") + takes)]
        fn = cp.load_python(t, *key)
        cases = [float("inf"), float("-inf"), float("nan")]
        if word.endswith("places") and pos == 1:
            cases.extend([10**50, -10**50])
        if word in ("from place", "numbered from", "up to n tries", "local time"):
            cases.append(lang.Held("already held", "missing"))
        if word.endswith("nearest") and pos == 1:
            cases.extend(["abc", [1], 1 + 2j])
        if word in ("numbered from", "from place"):
            held = lang.Held("list awaiting review", "missing")
            ok(lang.run(t, *key, dict(a=held, b=1)) == held and fn(held, 1) == held,
               "%s carries a held list with its original reason in both Python paths" % word)
        for count in cases:
            inputs = dict(zip(names, args))
            inputs[names[pos]] = count
            result = lang.run(t, *key, inputs)
            ok(isinstance(result, lang.Held) and (result == count if isinstance(count, lang.Held) else result.kind == "cannot judge") and fn(*inputs.values()) == result,
               "%s holds count %s with the same reason in both Python paths" % (word, count))
    O, r = lang.OPS, None
    ok(O["more_than"](r, 60, 60) is False and O["at_least"](r, 60, 60) is True and O["less_than"](r, 60, 60) is False,
       "more than is strict at the edge, where at least says yes")
    ok(O["rounded_to"](r, 2.675, 2) == 2.68 and O["rounded_to"](r, -2.5, 0) == -3.0,
       "rounded to rounds a half away from zero, as people do by hand, not to even")
    ok(isinstance(O["smallest_of"](r, [3, None]), lang.Held) and isinstance(O["days_after"](r, d(9999, 12, 31), 1), lang.Held),
       "a missing one in the list holds smallest of; a day past the last day there is holds")
    ok(O["first_n_of"](r, [1, 5, 9], 2) == [1, 5] and O["last_n_of"](r, [1], 5) == [1] and O["first_n_of"](r, [1], 0) == [],
       "first and last n of give what there is when the list is shorter, and nothing for 0")


def t55_workflow_as_rows():
    """Gap speedrun (PR 613, 2026-12-19) G1/G3/G4/G7/G8/G9/G13: acts are rows (who, act, what, when), so a workflow is
    data and provenance is read from the rows; repeats say their bound; going back is a read. Compiled = interpreted."""
    import compile as cp
    t = lang.Language()
    H = lang.Held
    cases = [("is within", "a|b|c", [(196, 200, 5), (190, 200, 5), (None, 1, 1)]),
             ("next after", "a|b", [(["ann", "bo", "cy"], "cy"), (["ann"], "zed")]),
             ("every nth", "a|b", [([1, 2, 3, 4, 5, 6, 7, 8], 4), ([1, 2], 0)]),
             ("as it was at", "a|b", [({1: "a", 3: "b"}, 2), ({1: "a"}, 0)]),
             ("hand to", "a|b", [("Codex", "the fix")]), ("ask", "a|b", [("Will", "which home?")]),
             ("tell", "a|b", [("Will", 3)]), ("remind", "a|b|c", [("Ann", "dues", dt.date(2024, 2, 5))]),
             ("wait for", "a|b", [("the review", 1)]), ("then", "a|b", [("build", "review")]),
             ("every", "a|b", [("week", "count")]), ("when", "a|b", [("the merge breaks", "fix")])]
    bad = []
    for word, takes, cs in cases:
        key = ("try " + word, "tables")
        t.programs[key] = dict(program=key[0], scope=key[1], takes=takes, gives="r", says="try {1}", about="", source="t55")
        t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="r", word=word, args=takes)]
        fn = cp.load_python(t, *key)
        for c in cs:
            ins = dict(zip(takes.split("|"), c))
            want, got = lang.run(t, *key, ins), fn(*ins.values())
            if not ((isinstance(want, H) and isinstance(got, H)) or want == got):
                bad.append((word, c, want, got))
    ok(not bad, "each workflow word gives the same answer compiled as interpreted (%s)" % bad[:3])
    O = lang.OPS
    act = O["hand_to"](None, "Codex", "the fix")
    ok(act == {"act": "hand to", "who": "Codex", "what": "the fix"}, "an act is a row naming who and what: who did what is read from rows")
    ok(isinstance(O["next_after"](None, ["ann"], "zed"), H) and O["next_after"](None, ["ann", "bo"], "bo") == "ann",
       "turns go round; someone not in the order is held, not guessed")
    calls = []
    def flaky(x):
        calls.append(x)
        return H("not yet") if len(calls) < 2 else "done"
    ok(lang.up_to_n_tries(flaky, "build", 2) == "done" and len(calls) == 2, "up to n tries stops at the first answer that is not held")
    calls.clear()
    ok(isinstance(lang.up_to_n_tries(lambda x: (calls.append(x), H("no"))[1], "build", 3), H) and len(calls) == 3,
       "and never tries more than the bound it says out loud")
    ok(O["as_it_was_at"](None, {"2024-01": 10, "2024-03": 12}, "2024-02") == 10, "going back reads the latest version not after the time asked")
    T = lang.Language()
    for said, word in [("sort orders by date", "in order of"), ("summarize the notes for Will", "your way"), ("the score is over 70", "more than"),
                       ("hand the fix to Codex", "hand to"), ("try send on build at most 2 times", "up to n tries"), ("the top 10 of sales", "first n of")]:
        got = [w for w, _, _ in lang.meet(T, said)]
        ok(got == [word], "a person's '%s' meets %s (%s)" % (said, word, got))


def t56_acts_open_into_plain():
    """Will (2026-12-19, round 2 of the gap speedrun): a small model that knows only plain Derpish must see every act
    opened into plain steps. Each act word, run as itself and run as its opened core steps, gives the same row; a wait
    that runs out holds; then keeps the order in the data (an after field), not just in list position."""
    H = lang.Held
    t = lang.Language()
    cases = {"hand to": ("Codex", "build the fix"), "ask": ("Will", "which home?"), "tell": ("Ana", "it shipped"),
             "remind": ("Ann", "dues", dt.date(2024, 2, 5)), "wait for": ("the check", 1), "every": ("week", "count"),
             "when": ("the merge breaks", "fix"), "until": ("the song ends", "loop"),
             "by": ({"act": "hand to", "who": "Ana", "what": "publish"}, dt.date(2024, 2, 9)),
             "because": ({"act": "ask", "who": "Will", "what": "which home?"}, "the pick changes the pack"),
             "came in time": ({"act": "wait for", "what": "the check", "within": 1}, 1),
             "do": ("publish the post",), "according to": (12, "the vendor sheet"), "lasting": ({"act": "do", "what": "hold the price"}, "ten days"),
             "ahead of": ({"act": "do", "what": "start the click"}, "I come in", "two bars"), "undo": ({"act": "do", "what": "show the hint"},), "message": ("Priya", "the code", "email")}
    bad = []
    for word, args in cases.items():
        names = ["a", "b", "c"][:len(args)]
        key = ("try " + word, "tables")
        t.programs[key] = dict(program=key[0], scope=key[1], takes="|".join(names), gives="r", says="try {1}", about="", source="t56")
        high = [dict(program=key[0], scope=key[1], step="1", name="r", word=word, args="|".join(names))]
        plain = lang.open_steps(t, high)
        if all(s["word"] == word for s in plain):
            bad.append((word, "does not open"))
            continue
        ins = dict(zip(names, args))
        t.steps[key] = high
        want = lang.run(t, *key, ins)
        t.steps[key] = [dict(s, step=str(i)) for i, s in enumerate(plain, 1)]
        got = lang.run(t, *key, ins)
        if not ((isinstance(want, H) and isinstance(got, H)) or want == got):
            bad.append((word, want, got))
    ok(not bad, "every act word opens into plain steps that give the same row (%s)" % bad)
    O = lang.OPS
    w = O["wait_for"](None, "the check", 1)
    ok(O["came_in_time"](None, w, 1) == "the check" and isinstance(O["came_in_time"](None, w, 2), H),
       "a wait that runs out is held, not guessed")
    chain = O["then"](None, w, O["hand_to"](None, "Ana", "publish"))
    ok(chain[1]["after"] == "the check", "then writes the order into the second act: publish carries after: the check")
    ok(O["day_of_month"](None, "2024-02", 0).__class__ is H and O["day_of_month"](None, "2024-13", 1).__class__ is H
       and O["day_of_month"](None, "2024-02", 30) is None and O["day_of_month"](None, "2024-02", 29) == dt.date(2024, 2, 29),
       "day of month holds on a month or day it can't read, and past the month's end there is no such day (B35 month-end)")
    ok(O["week_of"](None, dt.date(2024, 2, 4)) == dt.date(2024, 1, 29), "week of gives a day, as it declares (B35 weekly)")
    ok(not [w for w, _, _ in lang.meet(t, "count visits by month")] == ["by"], "a deadline phrasing never claims a grouping by")
    ok(O["rounded_down_to"](None, 3.7, 0) == 3 and O["rounded_up_to"](None, 3.2, 0) == 4 and O["rounded_down_to"](None, -1.5, 0) == -2
       and O["rounded_up_to"](None, 2.341, 2) == 2.35, "rounded down and up go the way they say, to so many places (fresh asks R20)")
    sib = {"ann": "a", "bo": "a", "cy": "b", "di": "c", "ed": "c"}
    apart = lambda pr: sib[pr[0]] != sib[pr[1]]
    got = lang.pair_up(["ann", "bo", "cy", "di", "ed"], apart)
    ok(isinstance(got, list) and all(len(p) == 1 or apart(p) for p in got) and sorted(x for p in got for x in p) == sorted(sib)
       and sum(len(p) == 1 for p in got) == 1, "pair up keeps siblings apart and leaves one alone when the count is odd (R23)")
    ok(isinstance(lang.pair_up(["ann", "bo"], apart), H), "when no pairing fits the rule, pair up holds rather than forcing one")
    ok(O["rounded_up_to_multiple"](None, 30, 12) == 36 and O["rounded_down_to_multiple"](None, 30, 12) == 24
       and isinstance(O["rounded_up_to_multiple"](None, 30, 0), H), "rounding to a step size: trays of 12 (held-out R26)")
    crew = [O["can"](None, "Ada", "drive the punt"), {"who": "Bo", "can": ["bind thatch", "row"]}, {"who": "Cy", "can": "row; drive the punt"}]
    ok([c["who"] for c in O["who_can"](None, crew, "drive the punt")] == ["Ada", "Cy"]
       and isinstance(O["who_can"](None, crew + [{"who": "Di"}], "row"), H),
       "who can keeps people by skill, and holds when someone never said what they can do (held-out f3 R31)")
    ok(O["rounded_to_multiple"](None, 17, 5) == 15 and O["rounded_to_multiple"](None, 17.5, 5) == 20 and O["rounded_to_multiple"](None, 0.3, 0.25) == 0.25
       and O["rounded_to_multiple"](None, 2.675, 0.01) == 2.68 and isinstance(O["rounded_to_multiple"](None, 3, 0), H),
       "rounding to the nearest step: nearest five minutes, nearest quarter (held-out f3 R32)")
    D, utc = dt.date, dt.timezone.utc
    if have_zones("B35 fold and recurrence", "America/New_York", "Australia/Lord_Howe", "Pacific/Apia"):
        ny = "America/New_York"
        ok(O["local_time"](None, D(2024, 11, 3), "01:30", ny, -240) == dt.datetime(2024, 11, 3, 5, 30, tzinfo=utc)
           and O["local_time"](None, D(2024, 11, 3), "01:30", ny, -300) == dt.datetime(2024, 11, 3, 6, 30, tzinfo=utc)
           and O["local_time"](None, D(2024, 11, 3), "01:30", ny, None).kind == "readings"
           and O["local_time"](None, D(2024, 3, 10), "02:30", ny, None).kind == "missing"
           and O["local_time"](None, D(2024, 11, 3), "01:30", ny, -60).kind == "disagree",
           "local time: a doubled 1:30 asks which, a skipped 2:30 holds, a wrong offset disagrees (B35 fold)")
        lh = O["every_day_at"](None, D(2024, 4, 6), 2, "09:00", "Australia/Lord_Howe")
        ok((lh[1] - lh[0]) == dt.timedelta(minutes=1470) and all(isinstance(x, H) is False for x in lh)
           and O["every_day_at"](None, D(2011, 12, 29), 3, "09:00", "Pacific/Apia")[1].kind == "missing",
           "every day at moves the date, not 24 hours; a skipped day holds (B35 recur: Lord Howe, Apia)")
    ok(O["day_each_month"](None, 31, D(2024, 1, 1), D(2024, 4, 30)) == [D(2024, 1, 31), D(2024, 2, 29), D(2024, 3, 31), D(2024, 4, 30)]
       and O["day_each_month"](None, 31, D(2024, 2, 29), D(2024, 2, 29)) == [D(2024, 2, 29)]
       and O["day_each_month"](None, 31, D(2024, 2, 15), D(2024, 3, 15)) == [D(2024, 2, 29)],
       "day each month works out whole months, then the window: a one-day view still shows its booking (B35 anchor)")
    ok([O["is_whole_number"](None, x) for x in (3, True, 1.0, "3")] == [True, False, False, False],
       "is whole number: yes or no and 1.0 are not counts (B35 ledger)")
    act = O["allowed_only_for"](None, {"act": "do", "what": "waive destruction"}, "the supervisor")
    ok(O["is_allowed"](None, "the supervisor", act) is True and O["is_allowed"](None, "a porter", act) is False
       and O["is_allowed"](None, "anyone", {"act": "do", "what": "sweep"}) is True,
       "only the supervisor may waive it: an act names who may do it (held-out f4 R35)")
    got = O["match_by"](None, [{"bol": "B1"}, {"bol": "B2"}, {"bol": "B3"}], [{"bol": "B1", "ok": 1}, {"bol": "B3"}, {"bol": "B3"}], "bol")
    ok(got[0]["that"] == {"bol": "B1", "ok": 1} and got[1]["that"].kind == "missing" and got[2]["that"].kind == "readings",
       "match by keeps every row: no partner and two partners hold in place (held-out f4 R36)")
    ok(O["hours_between"](None, dt.datetime(2024, 5, 1, 8), dt.datetime(2024, 5, 4, 9)) == 73,
       "parked over 72 hours is a span in hours (held-out f4 R37)")
    ok(O["numbered_from"](None, ["a", "b"], 1) == [{"n": 1, "item": "a"}, {"n": 2, "item": "b"}]
       and O["from_place"](None, list("abcd"), 3) == ["c", "d"] and O["length_of"](None, "hi there") == 8
       and O["lines_of"](None, "A1\nB2") == ["A1", "B2"] and O["length_of"](None, None).kind == "missing",
       "numbered from, from place, length of, lines of: counting and positions (held-out f5 R41)")
    with open(os.path.join(os.path.dirname(os.path.abspath(lang.__file__)), "rows", "words.csv"), newline="") as f:
        all_words = {r["word"] for r in csv.DictReader(f)}
    more = lang.more_words()
    ok(all(m["word"] in all_words and m["why"] and m["evidence"] for m in more) and set(lang.writer_sheet()) == all_words and set(lang.writer_sheet(short=True)) | {m["word"] for m in more} == all_words,
       "the writer sheet hides rarely used words, each with its evidence, and every word stays in the language (word-removal)")
    ok(O["median_of"](None, [3, 1, 4, 1]) == 2 and O["median_of"](None, [5, 1, 3]) == 3 and O["median_of"](None, []).kind == "missing",
       "median of is the middle value, halfway between two middles (held-out f6)")
    hb = lang.habits()
    ok(len(hb) >= 5 and all(len(h["says"].split()) <= 25 and h["evidence"] for h in hb),
       "writer habits are short rows, each with the run that earned it (held-out: one line beat a new word)")
    ok(O["not_in"](None, ["ann", "bo", "cy"], ["bo"]) == ["ann", "cy"], "not in: bought last year but not this year")
    ok(O["days_after_within"](None, dt.date(2024, 1, 20), dt.date(2024, 1, 1), 30) is True
       and O["days_after_within"](None, dt.date(2023, 12, 31), dt.date(2024, 1, 1), 30) is False,
       "days after within keeps the direction: the day before discharge is not within 30 days after it")
    ok(O["together"](None, "a", "b") == {"act": "together", "what": ["a", "b"]}, "do both and wait holds both acts, done when both are")
    for said, word in [("the different claims", "without repeats"), ("count it again since I misread the dice", "because"),
                       ("ask Priya, then publish", "then"), ("sort the boxes and count the cans at the same time", "do both and wait"), ("the nearest sites by miles", "nearest of")]:
        got = [w for w, _, _ in lang.meet(t, said)]
        ok(got == [word], "round 3: '%s' meets %s (%s)" % (said, word, got))
    ok("without repeats" in lang.Language().words and "once" not in lang.Language().words,
       "once is renamed without repeats: readers took once as one time and lost the dedupe (round 3, 3 of 3)")
    ok(not [h for h in lang.tiers(t) if h not in lang.opens(t) and h not in ("share out", "divide each", "add up each")],
       "every High word opens into plain steps, apart from the three core still can't say (%s)"
       % [h for h in lang.tiers(t) if h not in lang.opens(t)])


def t57_two_registers():
    """Will (2026-12-19): Derpish holds everything programs and workflow need, said as a smart alien still learning
    English (little voice, core words only); High Derpish is the butler: verbose English that still reads back as
    exactly the same step rows. Every word has both, and every program reads back in both."""
    T = lang.Language()
    regs = {r["voice"]: r for r in lang.registers()}
    ok(set(regs) == {"little", "butler"} and regs["little"]["words"] == "core" and regs["butler"]["words"] == "open",
       "two registers: little speaks only core words, butler may use any English")
    ok(all((v, w) in T.voices for v in regs for w in T.words), "every Derpish word has a little line and a butler line")
    bad = [(n, s) for (n, s) in T.programs for _ in [0] if lang.round_trip(T, n, s, "butler", None)]
    ok(not bad, "every program reads back from the butler register as exactly its own steps (%s)" % bad[:3])
    ok(any(len(set(T.voices[("butler", w)]["says"].split()) - set(T.lexicon)) > 0 for w in T.words),
       "the butler really does use English beyond the core words")


def t53_open_and_raise():
    """2026-12-19 (Will: train on pathways English -> High -> plain Derpish): rows/opens.csv says, for each High word,
    the plain step rows it stands for. Opening uses only plain words; raising the opened rows gives the High step back."""
    T = lang.Language()
    ops, high = lang.opens(T), lang.tiers(T)
    bad_words = [(h, r["word"]) for h, rows in ops.items() for r in rows if r["word"] in high]
    ok(not bad_words and set(ops) <= set(high), "every opening uses plain words only (%s)" % bad_words)
    bad = []
    for h, rows in ops.items():
        n = max(int(x) for r in rows for x in re.findall(r"\{(\d)\}", r["args"])) if rows else 0
        st = [dict(name="answer", word=h, args="|".join("in%d" % i for i in range(1, n + 1)))]
        opened = lang.open_steps(T, st)
        shape = lambda w: [(r["name"], r["word"], r["args"]) for r in ops[w]]
        back = lang.raise_steps(T, opened)
        # two High words may share one shape when only the name differs (oldest of, nearest of: round 6, R17, a
        # name a cold reader gets right); raising may then give either, and both open into the same steps
        same = len(back) == 1 and back[0]["args"] == st[0]["args"] and back[0]["word"] in ops and shape(back[0]["word"]) == shape(h)
        if [r["word"] for r in opened] != [r["word"] for r in rows] or not same:
            bad.append(h)
    ok(not bad, "each High word opens into its rows and raises back to itself, or to a word with the same shape (%s)" % bad)
    st = [dict(name="late", word="keep", args="orders|is late"), dict(name="n late", word="count", args="late"),
          dict(name="all", word="count", args="orders"), dict(name="share late", word="out of", args="n late|all")]
    ok([r["word"] for r in lang.raise_steps(T, st)] == ["share where"], "a plain set with free names raises to High")
    st2 = st + [dict(name="list", word="first of", args="late")]
    ok("share where" not in [r["word"] for r in lang.raise_steps(T, st2)], "a run whose middle step is used later stays plain")
def t_b35_reporting():
    """Complete teams first, and close rates judged before display rounding."""
    import compile as cp
    from fractions import Fraction
    from itertools import product

    t = lang.Language(packs=["bi"])
    scope = "business/reporting"
    errors = [detail for _, passed, detail in lang.check(t) if not passed]
    ok(not errors, "BI pack checks %s" % errors)

    order = ("score order", scope)
    rank = cp.load_python(t, *order)
    for missing in (None, lang.Held("pending", "missing")):
        failures = []
        for values in product((0, 1, missing), repeat=6):
            rows = [dict(team=i, wins=w, points=p)
                    for i, (w, p) in enumerate(zip(values[::2], values[1::2]))]
            complete = [r for r in rows if r["wins"] is not missing and r["points"] is not missing]
            expected = sorted(complete, key=lambda r: (-r["wins"], -r["points"]))
            expected.extend(r for r in rows if r not in complete)
            if lang.run(t, *order, {"rows": rows}) != expected or rank(rows) != expected:
                failures.append(values)
        ok(not failures, "729 standings with %r, first mismatch %r" % (missing, failures[:1]))

    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE scores(wins INTEGER, points INTEGER)")
    pending = lang.Held("pending", "missing")
    for field in ("wins", "points"):
        key = (field + " key", scope)
        get_key = cp.load_python(t, *key)
        query = cp.to_sql(t, *key, "scores")
        failures = []
        for w, p in product((-3, 0, 7, None, pending), repeat=2):
            row = dict(wins=w, points=p)
            db.execute("DELETE FROM scores")
            db.execute("INSERT INTO scores VALUES (?,?)", tuple(None if x is pending else x for x in (w, p)))
            result = db.execute(query).fetchone()[0]
            values = (lang.run(t, *key, {"line": row}), get_key(row))
            if all(isinstance(x, int) for x in (w, p)):
                passed = all(x == -row[field] for x in values + (result,))
            else:
                passed = result is None and all(isinstance(x, lang.Held) for x in values)
            if not passed:
                failures.append(row)
        ok(not failures, "%s standalone across three engines %r" % (key[0], failures[:1]))

    checked = ("checked rate order", scope)
    guarded = cp.load_python(t, *checked)
    check_sql = cp.to_sql(t, "rate check", scope, "pairs")
    rate = ("rate at least as high", scope)
    compare = cp.load_python(t, *rate)
    sql = cp.to_sql(t, *rate, "pairs")
    db.execute("CREATE TABLE pairs(first_count INTEGER, first_total INTEGER, next_count INTEGER, next_total INTEGER)")
    failures = []
    pairs = []
    for base in (10, 10**6, 10**8, 2*10**8, 10**9, 3*10**9, 4*10**9):
        for n in range(base, base + 10):
            x, y = (n, n + 1), (n + 1, n + 2)
            pairs.extend([(x, y), (y, x), (x, x)])
    # Unequal misses, equivalent fractions, zero and full completion.
    pairs.extend([((2, 3), (4, 6)), ((3, 5), (5, 8)), ((1, 1), (0, 5)), ((0, 2), (1, 3))])
    for (a, b), (c, d) in pairs:
        row = dict(first_count=a, first_total=b, next_count=c, next_total=d)
        expected = Fraction(a, b) >= Fraction(c, d)
        db.execute("DELETE FROM pairs")
        db.execute("INSERT INTO pairs VALUES (?,?,?,?)", (a, b, c, d))
        if (lang.run(t, *rate, {"line": row}) is not expected or compare(row) is not expected
                or guarded(row) is not expected or lang.run(t, *checked, {"line": row}) is not expected
                or db.execute(check_sql).fetchone()[0] != 1 or db.execute(sql).fetchone()[0] != expected):
            failures.append(row)
    invalid = []
    for a, b in [(-1, 2), (3, 2), (0, 0), (0, -2), (None, 2), (1, None), (pending, 2), (1, pending)]:
        for values in ((a, b, 1, 2), (1, 2, a, b)):
            row = dict(zip(("first_count", "first_total", "next_count", "next_total"), values))
            db.execute("DELETE FROM pairs")
            db.execute("INSERT INTO pairs VALUES (?,?,?,?)", tuple(None if x is pending else x for x in values))
            if (not isinstance(guarded(row), lang.Held)
                    or not isinstance(lang.run(t, *checked, {"line": row}), lang.Held)
                    or db.execute(check_sql).fetchone()[0] == 1
                    or ((a is pending or b is pending or a is None or b is None)
                        and db.execute(sql).fetchone()[0] is not None)):
                invalid.append(row)
    ok(not invalid, "bad rates held or excluded by SQL check %r" % invalid[:1])
    db.execute("DELETE FROM pairs")
    db.execute("INSERT INTO pairs VALUES (1,4000000000,3000000000,3000000001)")
    big = dict(first_count=1, first_total=4000000000, next_count=3000000000, next_total=3000000001)
    ok(db.execute(check_sql).fetchone()[0] == 1 and db.execute(sql).fetchone()[0] is None
       and guarded(big) is False and lang.run(t, *checked, {"line": big}) is False,
       "one overflowing product leaves SQLite undecided while Python gives the exact order")
    db.close()
    ok(not failures, "rates match exact fractions across three engines, first mismatch %r" % failures[:1])


def t58_b35_holds():
    """B35 (Codex on DERPY, 2026-12-20): a return before discharge is held, not counted as in time; a held row passes
    through field in both engines."""
    import compile as gen
    t = lang.Language(packs=["population-health"])
    sc, name = "healthcare/population health", "came back within 30 days"
    fn = gen.load_python(t, name, sc)
    start = dt.date(2026, 3, 1)
    got = []
    for gap in (-1, 0, 30, 31):
        pair = dict(discharge_date=start.isoformat(), next_admit_date=(start + dt.timedelta(days=gap)).isoformat())
        got.append((lang.run(t, name, sc, {"pair": pair}), fn(pair)))
    ok(all(isinstance(g, lang.Held) for g in got[0]) and got[1:] == [(True, True), (True, True), (False, False)],
       "a return one day before discharge is held in both engines; same day and day 30 still count (B35 readmit)")
    ok(lang.divided_by(5, None).kind == "missing" and lang.divided_by(None, 5).kind == "missing",
       "a missing divisor or amount holds in divided by instead of raising (B35 null cents)")
    h = lang.Held("no price", "missing")
    ok(lang.OPS["field"](None, h, "price") is h, "field passes a held row through with its own reason (B35 parcel)")


def t_receipt_ids():
    """B35. A yes/no flag cannot establish an integer identity, even in a row."""
    import compile as gen
    t = lang.Language()
    for word in ("is", "is one of"):
        name, scope = key = "compare ids", "tables"
        t.programs[key] = dict(program=name, scope=scope, takes="left|right", gives="answer",
                               says="compare {1} and {2}", about="test", source="B35")
        t.steps[key] = [dict(program=name, scope=scope, step="1", name="answer", word=word, args="left|right")]
        ns = {}
        exec(gen.to_python(t, *key), ns)
        for mode, fn, held in (("interpreted", lambda a, b: lang.run(t, *key, dict(left=a, right=b)), lang.Held),
                               ("loaded", gen.load_python(t, *key), lang.Held),
                               ("emitted", ns["answer"], ns["Held"])):
            def compare(a, b):
                return fn(a, [b] if word == "is one of" else b)

            for field in ("order", "receipt"):
                for flag in (False, True):
                    row = dict(order=1, receipt=1, revision=1, units=3)
                    a, b = dict(row, **{field: flag}), dict(row, **{field: int(flag)})
                    for x, y in ((a, b), (b, a)):
                        result = compare(x, y)
                        ok(isinstance(result, held) and result.kind == "cannot judge" and field in result.note,
                           "%s %s holds %s flag %s against its integer" % (mode, word, field, flag))
            ok(compare(True, True) is True and compare(0, 1) is False and compare(None, None) is True
               and compare(1, 1.0) is True and isinstance(compare(False, 0), held)
               and isinstance(compare({False: 3}, {0: 3}), held)
               and isinstance(compare([{"id": 1}], [{"id": True}]), held),
               "%s %s checks nested values and preserves ordinary equality" % (mode, word))
            if word == "is one of":
                ok(fn(True, [1, True]) is True and fn(True, [True, 1]) is True and fn(True, []) is False,
                   "%s an exact match wins in either order" % mode)

    # Set aside confirmed matches: definite non-matches stay in rest, and held comparisons
    # (e.g. bool vs int receipt/order collisions) stay in holds with their exact reason (cloud 560 Rule 0).
    import json
    for name, takes, gives, steps in [
        ("accepted event", "event", "answer", [("answer", "is one of", "event|accepted")]),
        ("review events", "events|accepted", "rest|holds", [("parts", "set aside", "events|accepted event"),
                                                            ("rest", "field", 'parts|"rest"'),
                                                            ("holds", "field", 'parts|"holds"')]),
    ]:
        key = name, "tables"
        t.programs[key] = dict(program=name, scope="tables", takes=takes, gives=gives,
                               says=name, about="test", source="B35")
        t.steps[key] = [dict(program=name, scope="tables", step=str(i), name=n, word=w, args=args)
                        for i, (n, w, args) in enumerate(steps, 1)]
    ns = {}
    exec(gen.to_python(t, *key), ns)
    with open(os.path.join(HERE, "findings", "receipt-ids", "recovery.csv"), newline="") as f:
        cases = list(csv.DictReader(f))
    for mode, fn in (("interpreted", lambda a, b: lang.run(t, *key, dict(events=a, accepted=b))),
                     ("loaded", gen.load_python(t, *key)), ("emitted", ns["answer"])):
        failures = []
        for case in cases:
            events = json.loads(case["events"])
            accepted = [e for e in events if all(type(e.get(k)) is int for k in ("order", "receipt"))]
            out = fn(events, accepted)
            is_bool_case = case["case"].startswith("boolean ")
            if is_bool_case:
                got_rows = [h["row"] for h in out["holds"]]
                ok_shape = (out["rest"] == []
                            and all(getattr(type(h["reason"]), "_derpish_held_v1", False)
                                    and "yes/no flag" in h["reason"].note for h in out["holds"]))
            else:
                got_rows = out["rest"]
                ok_shape = (out["holds"] == [])
            if (not ok_shape
                    or json.dumps(got_rows, sort_keys=True, separators=(",", ":")) != case["review"]):
                failures.append(case["case"])
        ok(len(cases) == 42 and not failures, "%s B35 review rows, failures %s" % (mode, failures))


def t_b35_membership():
    """C53 distinguishes a held place from a blank place in the Willows pack."""
    import compile as gen
    t = lang.Language(packs=["willows"])
    key = "is risky", "games/river bank"
    ns = {}
    exec(gen.to_python(t, *key), ns)
    for mode, fn, held in (("interpreter", lambda x: lang.run(t, *key, {"place": x}), lang.Held),
                           ("loaded", gen.load_python(t, *key), lang.Held),
                           ("standalone", ns["answer"], ns["Held"])):
        h = held("place disputed", "cannot judge")
        ok(fn(h) is h and fn(None) is False and fn("the Wild Wood") is True and fn("home") is False,
           "%s preserves a held place and still decides blank, member and nonmember (B35)" % mode)


def t_b35_date_parts():
    """A reporting period must preserve the reason a date could not be determined."""
    import compile as gen
    t = lang.Language()
    name, scope = key = "report period", "healthcare/heronwood/eligibility"
    t.programs[key] = dict(program=name, scope=scope, takes="it", gives="answer",
                           says="report period of {1}", about="test", source="B35 DP1")
    for part, expected in zip(("month", "week", "quarter", "year"),
                              ("2024-02", dt.date(2024, 2, 26), "2024-Q1", "2024")):  # week of gives a day, as words.csv declares (B35 weekly)
        word = part + " of"
        t.steps[key] = [dict(program=name, scope=scope, step="1", name="answer", word=word, args="it")]
        ns = {}
        exec(gen.to_python(t, *key), ns)
        for mode, fn, held in (("loaded", gen.load_python(t, *key), lang.Held),
                               ("standalone", ns["answer"], ns["Held"])):
            h = held("disputed date", "cannot judge")
            ok(fn(None) == held("no day to take the %s of" % part, "missing")
               and fn(h) is h and fn(dt.date(2024, 2, 29)) == expected,
               "%s %s handles missing, disputed and leap days" % (mode, word))
    t.steps[key] = [dict(program=name, scope=scope, step="1", name="end day", word="last covered day", args="it"),
                    dict(program=name, scope=scope, step="2", name="answer", word="month of", args="end day")]
    row = {"span_end_exclusive": "0001-01-01"}
    result = lang.run(t, *key, {"it": row})
    ok(isinstance(result, lang.Held) and result.note == "no day before the first day"
       and gen.load_python(t, *key)(row) == result, "Heronwood reporting preserves the calendar boundary hold")


def t59_python_works_out_both_sides():
    """C55 eager is (Codex on BEAST, 2026-12-20): generated Python works out both sides of is and your way, as the
    interpreter does, so a bad date raises in both instead of hiding behind a hold in one."""
    import compile as gen
    diffs = 0
    for word, args in [("is", "first day|read day"), ("is", "read day|first day"), ("your way", '"report"|read day')]:
        t = lang.Language()
        key = name, scope = "report dates", "tables"
        t.programs[key] = dict(program=name, scope=scope, takes="dates|text|test", gives="answer", says="report {1} with {2} and {3}", about="test", source="C55")
        t.steps[key] = [dict(program=name, scope=scope, step=str(i), name=n, word=w, args=a) for i, (n, w, a) in
                        enumerate([("first day", "first of", "dates"), ("read day", "read date", 'text|"iso"'), ("answer", word, args)], 1)]
        fn = gen.load_python(t, *key)
        for dates in ([], [dt.date(2024, 2, 29)]):
            for text in ("2024-02-30", "2024-02-29"):
                got = []
                for f in (lambda: lang.run(t, *key, dict(dates=dates, text=text, test=True)), lambda: fn(dates, text, True)):
                    try:
                        x = f()
                        got.append((x.kind, x.note) if isinstance(x, lang.Held) else x)
                    except ValueError:
                        got.append("ValueError")
                diffs += got[0] != got[1]
    ok(diffs == 0, "generated Python works out both sides of is and your way, as the interpreter does (C55 eager is)")


def t63_most_derpish():
    """Will (2026-12-22): Most Derpish is a cosmetic register over Derpish or High Derpish that brings back tiny-kaiju
    energy. Its swaps may use any word, but must lose nothing: every line reads back as exactly the same step rows."""
    bad = lang.most_round_trip(T)
    ok(not bad, "every program reads back through each Most Derpish skin (rows/most.csv): %s" % bad[:3])
    skins = {(r["skin"], r["voice"]) for r in T.most}
    ok({v for _, v in skins} == {"little", "butler"}, "Most Derpish sits over both registers: %s" % sorted(skins))
    lines = lang.render_steps(T, "days in each month", "calendar", "little")
    most = lang.skin(T, "most-kid-fun", lines)
    ok(most != lines and lang.unskin(T, "most-kid-fun", most) == lines, "Most Derpish reads differently and back exactly: %s" % most[1])
    bent = lang.Language()
    bent.most = [dict(r) for r in bent.most] + [{"skin": "most-kid", "voice": "little", "from": " of ", "to": " ", "why": ""}]
    ok(any(lang.round_trip(bent, n, s, "little", "most-kid") for (n, s) in bent.programs),
       "a Most Derpish swap that drops 'of' is caught: it no longer reads back")
    home = lang.skin(T, "most-kid-high-fun-hearth", lang.render_steps(T, "families served", "business/food pantry", "butler"))
    ok(home[0].startswith("Okay okay, go go! First,") and "scribbled for" in home[0],
       "a home's skin stacks on its branch, which stacks on the base: %s" % home[0])
    kid = [r["kid"] for r in T.overreg]
    ok(len(kid) == len(set(kid)), "every overregularized word is its own, so it reads back to one word")
    said = ['Step 2, *x*: the "brought" box brought by *helper*, and People went home.']
    grown = lang.skin(T, "most-kid-high", said)
    ok("bringed by" in grown[0] and "Peoples goed" in grown[0] and '"brought"' in grown[0] and lang.unskin(T, "most-kid-high", grown) == said,
       "the regular rule on irregular words, quoted text untouched, and back exactly: %s" % grown[0])
    import csv as _csv
    picks = {r["setting"]: r["skin"] for r in _csv.DictReader(open(os.path.join(lang.HERE, "rows", "most-defaults.csv")))}
    pantry = lang.render_steps(T, "families served", "business/food pantry", "butler")
    soft, kidish = lang.skin(T, picks["default"], pantry), lang.skin(T, picks["kid words on"], pantry)
    ok("telled" not in " ".join(soft) and "telled" in " ".join(kidish) and lang.unskin(T, picks["default"], soft) == pantry,
       "gentle wording by default, kid words one switch away, both read back (Will 2026-12-23): %s" % soft[2])
    miss = lang.most_misses(T, "most-kid-high-fun", 'First, *boxes*: the "boxes" scribbled for *state*, unless it\'s raining.')
    ok(miss == ["raining"] and lang.most_misses(T, "most-kid-high-fun", home[0].replace("Okay okay, go go! ", "")) == [],
       "a word no row maps is named, so it can be logged in rows/most-misses.csv: %s" % miss)


def t62_f7_round_words():
    """Last round before the word freeze (held-out f6, strict judges): exceptions and keeping, before/after, thresholds.
    Every new word gives the same answer in the interpreter and in generated Python, holds included."""
    import compile as gen
    t = lang.Language()
    sc = "tables"
    def prog(name, takes, steps):
        t.programs[(name, sc)] = dict(program=name, scope=sc, takes=takes, gives="answer", says="f7 %s {1}" % name, about="test", source="f7")
        t.steps[(name, sc)] = [dict(program=name, scope=sc, step=str(i), name=n, word=w, args=a) for i, (n, w, a) in enumerate(steps, 1)]
    prog("is big", "it", [("v", "field", 'it|"v"'), ("answer", "more than", "v|5")])
    prog("moment", "it", [("answer", "field", 'it|"v"')])
    prog("f7 match all", "xs|ys", [("answer", "match all by", 'xs|ys|"k"')])
    prog("f7 compare", "a|b", [("answer", "compare", "a|b")])
    prog("f7 split", "xs|at", [("answer", "split at", "xs|moment|at")])
    prog("f7 aside", "xs", [("answer", "set aside", "xs|is big")])
    prog("f7 first", "xs", [("answer", "first where", "xs|is big")])
    prog("f7 between", "a|lo|hi", [("answer", "is between", "a|lo|hi")])
    prog("f7 distance", "a|b", [("answer", "distance between", "a|b")])
    H = lang.Held("h", "cannot judge")
    rows = [{"k": 1, "v": 3}, {"k": 2, "v": 9}, {"k": 3, "v": 6}]
    cases = [("f7 match all", (rows, [{"k": 2, "v": 0}, {"k": 4, "v": 1}])), ("f7 match all", (rows, [{"k": 1}, {"k": 1}])),
             ("f7 compare", (4, 7)), ("f7 compare", (H, 7)), ("f7 compare", (None, 7)), ("f7 compare", ("a", "b")),
             ("f7 split", (rows, 6)), ("f7 split", (rows + [{"k": 9, "v": None}], 6)), ("f7 aside", (rows,)), ("f7 aside", (rows + [{"k": 9, "v": H}],)),
             ("f7 first", (rows,)), ("f7 first", ([{"v": 1}],)), ("f7 between", (10, 9, 11)), ("f7 between", (12, 9, 11)), ("f7 between", (9, 9, 11)),
             ("f7 between", (None, 9, 11)), ("f7 distance", (2, 7)), ("f7 distance", (7, 2)), ("f7 distance", (H, 2))]
    show = lambda x: (x.kind, x.note) if isinstance(x, lang.Held) else {k: show(v) for k, v in x.items()} if isinstance(x, dict) else [show(v) for v in x] if isinstance(x, list) else x
    bad = []
    for name, args in cases:
        fn = gen.load_python(t, name, sc)
        takes = t.programs[(name, sc)]["takes"].split("|")
        a, b = show(lang.run(t, name, sc, dict(zip(takes, args)))), show(fn(*args))
        if a != b:
            bad.append((name, a, b))
    ok(not bad, "the f7 words give the same answer in the interpreter and generated Python, holds included %s" % bad[:2])
    O = lang.OPS
    m = O["match_all_by"](None, rows, [{"k": 2}, {"k": 4}], "k")
    ok(len(m) == 4 and m[0]["that"] is None and m[-1]["this"] is None, "match all by keeps a row with no partner on either side (retain unmatched recordings)")
    c = O["compare"](None, 4, 7)
    ok(c["change"] == 3 and O["compare"](None, "a", "b")["change"].kind == "cannot judge", "compare puts two values side by side with the change (before and after)")
    ok(O["is_between"](None, 9, 9, 11) is True and O["is_between"](None, 12, 9, 11) is False and O["distance_between"](None, 2.5, 3) == 0.5,
       "is between counts both ends, and distance between is the same either way (thresholds)")
    ok(any(h["habit"] == "exception" for h in lang.habits()), "the exception habit writes even if and unless as a step of its own (exceptions)")
    ok(all("{" in lang.mark(lang.Language(), None, m) for m in ("@pack", "@readings")),
       "with no voice, a pack word and two readings still have a plain line (translator kit, voice=None)")


def t60_sql_grows_with_the_program():
    """B35 BP1 (Codex on BEAST, 2026-12-20): templates that repeat their inputs (the overflow guards) made SQL grow about
    6x per doubling of a program. Each step is now one named column, worked out once, so size and run time grow with
    the number of steps, and the answers still agree with the interpreter."""
    import compile as gen
    import time as _time
    t = lang.Language()
    key = ("add up", "tables")
    k = 32
    t.programs[key] = dict(program="add up", scope="tables", takes="row", gives="s%d" % k, says="add up {1}", about="test", source="BP1")
    t.steps[key] = [dict(program="add up", scope="tables", step="1", name="s0", word="field", args='row|"x"')] + [
        dict(program="add up", scope="tables", step=str(i + 1), name="s%d" % i, word="plus", args="s%d|s%d" % (i - 1, i - 1)) for i in range(1, k + 1)]
    q = gen.to_sql(t, *key, "rows")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE rows(x)")
    xs = [1, None, 2 ** 20, 2 ** 31 - 1, 2 ** 31, -(2 ** 31 - 1), -(2 ** 31), 2 ** 40]
    db.executemany("INSERT INTO rows VALUES (?)", [(x,) for x in xs])
    t0 = _time.time()
    got = [r[0] for r in db.execute(q + " ORDER BY rowid")]
    took = _time.time() - t0
    want = [lang.run(t, *key, {"row": {"x": x}}) for x in xs]
    # SQL holds (NULL) past symmetric signed 64-bit range ±(2^63 - 1) where Python's whole numbers keep going (t52_sql_numbers_never_flip / B35 / C55 S1)
    ok(len(q) < 40000 and took < 1 and [None if isinstance(w, lang.Held) or abs(w) >= 2 ** 63 else w for w in want] == got,
       "SQL for a 32-step doubling chain stays small (%d bytes) and quick, and agrees with the interpreter (B35 BP1)" % len(q))
    import hashlib
    ok(len(q) == 27678 and '"derpish h' not in q and '"derpish e' not in q
       and hashlib.sha256(q.encode("utf-8")).hexdigest() == "6d2bcaf6ae39ae70b7b543c66330eb24c7dc0e5388b32f7721ea324a4e4cbcf4",
       "SQL for the 32-step BP1 doubling chain stays compact with zero extra held/eager columns (B34/B35/C55 S1 exact int64 + hold_reason guard)")


def t61_whole_number_inputs():
    """B35 input gate (Codex on BEAST; Gemini replay 92/92): text '-1', a blank or yes/no were added as numbers in every
    engine. whole number field holds them, naming the field, in the interpreter, generated Python and SQL."""
    import compile as gen
    t = lang.Language()
    key = ("page count", "tables")
    t.programs[key] = dict(program="page count", scope="tables", takes="row", gives="pages", says="page count {1}", about="test", source="B35")
    t.steps[key] = [dict(program="page count", scope="tables", step="1", name="pages", word="whole number field", args='row|"copies"')]
    fn = gen.load_python(t, *key)
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE rows(copies ANY) STRICT")
    xs = [3, -1, "-1", "01", "", 1.0, 1.5, True, None]
    db.executemany("INSERT INTO rows VALUES (?)", [(x,) for x in xs[:7] + [None]])
    sql = [tuple(r) for r in db.execute(gen.to_sql(t, *key, "rows") + " ORDER BY rowid")]
    got = [(lang.run(t, *key, {"row": {"copies": x}}), fn({"copies": x})) for x in xs]
    same = all((a == b) if not isinstance(a, lang.Held) else (isinstance(b, lang.Held) and a.kind == b.kind) for a, b in got)
    ok(same and [a for a, _ in got[:2]] == [3, -1] and all(isinstance(a, lang.Held) for a, _ in got[2:])
       and got[2][0].kind == "cannot judge" and got[-1][0].kind == "missing"
       and [r[0] for r in sql] == [3, -1, None, None, None, None, None, None] and all(r[1] for r in sql[2:]) and sql[0][1] is None,
       "whole number field passes only exact whole numbers and holds text, blanks, 1.0 and yes/no in all three engines (B35 input gate)")
    query = gen.to_sql(t, *key, "rows")
    for x in (-2**63, 1 - 2**63, 2**63 - 1, "1\0a", "1\0b"):
        db.execute("DELETE FROM rows")
        db.execute("INSERT INTO rows VALUES (?)", (x,))
        expected = lang.run(t, *key, {"row": {"copies": x}})
        actual = db.execute(query).fetchone()
        if isinstance(x, str):
            note = "copies text hex %s is not a whole number" % x.encode().hex().upper()
            want = (None, note)
        elif isinstance(expected, lang.Held):
            want = (None, expected.note)
        else:
            want = (expected, None)
        ok(expected == fn({"copies": x}) and actual == want, f"whole number field preserves {x!r}")
    db.close()


def t_b34_sql_held_predicates():
    """B34 / CK1: SQLite tracks held steps separately from plain blank fields across all SQL consumers
    (`either`, `not`, `both`, `any of`, `is`, `is one of`, `day of month`, `is empty`, `always`)."""
    import compile as cp
    import itertools
    import json

    def _norm_py_json(val):
        if isinstance(val, dt.date):
            return val.isoformat()
        if isinstance(val, dict):
            return {k: _norm_py_json(v) for k, v in val.items()}
        if isinstance(val, list):
            return [_norm_py_json(x) for x in val]
        return val

    from testkit import json_exact_equal as _json_exact_equal

    def norm_py(v):
        if isinstance(v, lang.Held):
            return ("held", v.note)
        if isinstance(v, dt.date):
            return ("val", v.isoformat())
        if isinstance(v, bool):
            return ("val", int(v))
        if isinstance(v, dict):
            return ("val", _norm_py_json(v))
        return ("val", v)

    def norm_sql(row, has_reason):
        if has_reason:
            ans, reason = row[0], row[1]
            if reason is not None:
                return ("held", reason)
            return ("null", None) if ans is None else ("val", ans)
        return ("null", None) if row[0] is None else ("val", row[0])

    def sql_matches(py_norm, sql_norm):
        pk, pv = py_norm
        sk, sv = sql_norm
        if pk == "held":
            return sk in ("held", "null")
        if pk == "val" and pv is None:
            return sk == "null"
        if pk == "val" and sk == "val":
            if isinstance(pv, dict) and isinstance(sv, str):
                try:
                    return _json_exact_equal(json.loads(sv), pv)
                except Exception:
                    return False
            if isinstance(pv, float) or isinstance(sv, float):
                return abs(float(pv) - float(sv)) < 1e-9
            return pv == sv
        return False

    def run_sql(sql, cols, row_dicts):
        con = sqlite3.connect(":memory:")
        cols_def = ", ".join('"%s"' % c.replace('"', '""') for c in cols)
        con.execute("CREATE TABLE rows (%s)" % cols_def)
        ph = ", ".join("?" for _ in cols)
        for r in row_dicts:
            vals = [r.get(c) for c in cols]
            sql_vals = [v.isoformat() if isinstance(v, dt.date) else (int(v) if isinstance(v, bool) else v) for v in vals]
            con.execute("INSERT INTO rows VALUES (%s)" % ph, sql_vals)
        cur = con.execute(sql + " ORDER BY rowid")
        out = cur.fetchall()
        has_reason = any(d[0] == "hold_reason" for d in cur.description)
        con.close()
        return out, has_reason

    # 1. Shipped corpus: all unique SQL-compilable (program, scope) targets across core + all 10 packs (663 cases)
    packs_dir = os.path.join(HERE, "packs")
    packs = sorted(d for d in os.listdir(packs_dir) if os.path.isdir(os.path.join(packs_dir, d)))
    targets, seen = [], set()
    for label, L in [("core", lang.Language())] + [(pk, lang.Language(packs=[pk])) for pk in packs]:
        for prog_name in sorted({n for n, _ in L.programs}):
            for sc in [""] + sorted(L.scopes):
                if L.program(prog_name, sc) is None:
                    continue
                if cp.sql_kind(L, prog_name, sc) != "row":
                    continue
                try:
                    sql = cp.to_sql(L, prog_name, sc, "rows")
                except cp.NoSQL:
                    continue
                if (prog_name, sql) not in seen:
                    seen.add((prog_name, sql))
                    targets.append((label, L, prog_name, sc, sql))

    def collect_meta(L, prog, sc):
        pr0 = L.program(prog, sc)
        cols = set()
        def walk(pname):
            pr = L.program(pname, sc)
            key_vars = set()
            for st in L.steps.get((pr["program"], pr["scope"]), []):
                w = st["word"]
                args = st["args"].split("|") if st["args"] else []
                if w in ("field", "whole number field") and len(args) == 2 and args[0] == pr["takes"]:
                    a = args[1]
                    cols.add(a[1:-1] if lang.arg_kind(a) == "text" else str(lang.ctx_value(L.ctx(a[1:], sc))))
                elif w == "keys of" and args == [pr["takes"]]:
                    key_vars.add(st["name"])
                elif w == "is one of" and len(args) == 2 and args[1] in key_vars:
                    a = args[0]
                    if lang.arg_kind(a) == "text":
                        cols.add(a[1:-1])
                    elif lang.arg_kind(a) == "ctx":
                        cols.add(str(lang.ctx_value(L.ctx(a[1:], sc))))
                if L.word(w, sc)[0] == "program":
                    walk(w)
        walk(prog)
        return pr0["takes"], sorted(cols)

    def shipped_cases(label, takes, cols):
        if not cols:
            if takes == "day":
                vals = [dt.date(2024, 2, 4), dt.date(2024, 2, 29), dt.date(1, 1, 1), dt.date(9999, 12, 31), None]
            elif takes == "file":
                vals = ["cat.png", "bill.pdf", "README", "a.b.JPG", ""]
            elif takes == "die":
                vals = [1, 4, 5, 6, 0, None, "6"]
            elif takes == "place":
                vals = ["the Wild Wood", "the River Bank", None, ""]
            elif takes == "step":
                vals = [0, 4, 8, 12, 2, None]
            elif takes == "it":
                vals = [1, 0, None, "x"]
            else:
                vals = [None, "", 0, 1, "x"]
            return [("%s=%r" % (takes, v), v, {takes: v}) for v in vals], [takes]
        base, alts = {}, {}
        for c in cols:
            cl = c.lower()
            if c == "action die":
                base[c], alts[c] = 4, [1, 6, 7, 0, None]
            elif c == "stat":
                base[c], alts[c] = 3, [0, 5, None]
            elif c == "adds":
                base[c], alts[c] = 1, [0, 4, None]
            elif c in ("challenge one", "challenge two"):
                base[c], alts[c] = 5, [1, 10, 11, None]
            elif c == "health":
                base[c], alts[c] = 2, [0, 1, -1, None]
            elif c == "momentum":
                base[c], alts[c] = 2, [-6, -4, -1, 0, 10, -7, 11, None]
            elif c in ("money", "boxes", "helpers", "hours", "big", "rank", "tally", "recount",
                       "capacity", "opening", "rain", "demand",
                       "rain1", "demand1", "rain2", "demand2", "rain3", "demand3"):
                base[c], alts[c] = 10, [0, -1, 100, None]
            elif c in ("first_count", "next_count"):
                base[c], alts[c] = 3, [0, -1, 5, 10, None]
            elif c in ("first_total", "next_total"):
                base[c], alts[c] = 10, [0, -1, 3, None]
            elif c in ("wins", "points"):
                base[c], alts[c] = 5, [0, -3, None]
            elif c == "warmth":
                base[c], alts[c] = 3, [4, 5, 10, None]
            elif c == "days left":
                base[c], alts[c] = 3, [0, 1, 2, None]
            elif "month" in cl:
                base[c], alts[c] = "2024-06", ["2024-02", "2020-01", "2025-12", "bad", "", "   ", None]
            elif any(k in cl for k in ("date", "day", "due", "start", "end", "back on")):
                base[c] = "2024-06-15"
                alts[c] = ["2024-01-01", "2024-12-31", "0001-01-01", "2024-02-30", "9999-12-31", "open", "", "   ", "bad", None]
            elif c == "status":
                base[c], alts[c] = "active", ["on hold", "hold", "held", "", None]
            elif c == "maintenance_type":
                base[c], alts[c] = "024", ["021", "", None]
            elif c == "clm_type_cd":
                base[c], alts[c] = "60", ["20", "30", "40", "", None]
            elif c == "bene_ptnt_stus_cd":
                base[c], alts[c] = "02", ["03", "61", "01", "", None]
            elif c in ("intake", "earlier leg"):
                base[c], alts[c] = "ambulance", ["walk-in", "", None]
            elif c == "kind":
                base[c], alts[c] = "drum", ["bass", "synth", "action", "", None]
            elif c == "via_ed":
                base[c], alts[c] = "Y", ["N", "", None]
            elif c == "pqi":
                base[c], alts[c] = "PQI01", ["", "   ", None]
            elif c == "risk_tier":
                base[c], alts[c] = "high", ["very high", "low", "", None]
            elif c == "hfrs_band":
                base[c], alts[c] = "high", ["intermediate", "low", "", None]
            else:
                base[c], alts[c] = "x", ["", "   ", "y", 0, 1, None]
        cases, seen_rows = [], set()
        def add(name, row):
            key = tuple((k, type(row[k]).__name__, row[k]) for k in cols)
            if key not in seen_rows:
                seen_rows.add(key)
                cases.append((name, dict(row), dict(row)))
        add("baseline", base)
        for c in cols:
            for v in alts[c]:
                r = dict(base); r[c] = v
                add("%s=%r" % (c, v), r)
        if len(cols) <= 5:
            for mask in itertools.product([False, True], repeat=len(cols)):
                if any(mask):
                    r = dict(base)
                    for c, blank in zip(cols, mask):
                        if blank:
                            r[c] = None
                    add("blank:" + "+".join(c for c, b in zip(cols, mask) if b), r)
        if label == "ironsworn" and set(cols) >= {"action die", "stat", "adds", "challenge one", "challenge two"}:
            for tag, r in [
                ("strong_c2_blank", {"action die": 5, "stat": 3, "adds": 1, "challenge one": 4, "challenge two": None}),
                ("weak_c1_blank", {"action die": 5, "stat": 3, "adds": 1, "challenge one": None, "challenge two": 4}),
                ("miss_c2_blank", {"action die": 1, "stat": 1, "adds": 0, "challenge one": 8, "challenge two": None}),
                ("high_c1_blank", {"action die": 5, "stat": 3, "adds": 1, "challenge one": None, "challenge two": 10}),
            ]:
                add(tag, {**base, **r})
        return cases, cols

    ship_total = ship_pass = 0
    ship_fails = []
    for label, L, prog, sc, sql in targets:
        takes, cols = collect_meta(L, prog, sc)
        cases, sql_cols = shipped_cases(label, takes, cols)
        sql_out, has_reason = run_sql(sql, sql_cols, [r for _, _, r in cases])
        for (cname, py_in, _), srow in zip(cases, sql_out):
            try:
                # shipped_cases builds synthetic inputs for both engines.
                iv = lang.run(L, prog, sc, {takes: py_in}, data="sandbox")
            except Exception as exc:
                iv = lang.Held("EXC:%s:%s" % (type(exc).__name__, exc))
            inorm, snorm = norm_py(iv), norm_sql(srow, has_reason)
            if snorm[0] == "held" and "SQL cannot read date form" in str(snorm[1]):
                continue
            ship_total += 1
            if sql_matches(inorm, snorm):
                ship_pass += 1
            else:
                ship_fails.append((label, prog, sc, cname, inorm, snorm))
    ok(ship_total >= 663 and not ship_fails,
       "SQLite matches interpreter across all %d shipped target cases (%d/%d pass; %s)"
       % (ship_total, ship_pass, ship_total, ship_fails[:2]))

    # 2. Synthetic Operator Matrix (Classes A-G: 74 exact-parity + 3 C55 int64-overflow hold cases)
    syn = lang.Language()
    sc = "probe/b34"
    syn.scopes[sc] = {"scope": sc, "uses": "", "says": "B34 SQLite blank-vs-held matrix"}
    syn.context[(sc, "nums")] = {"scope": sc, "key": "nums", "kind": "numbers", "value": "1|2|5"}
    syn.context[(sc, "tags")] = {"scope": sc, "key": "tags", "kind": "list", "value": "a|b"}
    syn.context[(sc, "dates")] = {"scope": sc, "key": "dates", "kind": "list", "value": "2024-01-01|2024-02-29"}
    syn.context[(sc, "months")] = {"scope": sc, "key": "months", "kind": "list", "value": "2024-01|2024-02"}
    syn.context[(sc, "cutoff")] = {"scope": sc, "key": "cutoff", "kind": "day", "value": "2024-01-01"}

    def add_prog(name, steps):
        syn.programs[(name, sc)] = {
            "program": name, "scope": sc, "takes": "row", "gives": "answer",
            "says": name + " of {1}", "about": name, "source": "B34",
        }
        syn.steps[(name, sc)] = [
            {"program": name, "scope": sc, "step": str(i + 1), "name": sname, "word": word, "args": args}
            for i, (sname, word, args) in enumerate(steps)
        ]

    add_prog("a1_either_blank_field", [("f", "field", 'row|"flag"'), ("answer", "either", 'f|"yes"|"no"')])
    add_prog("a2_either_at_least", [("x", "field", 'row|"x"'), ("c", "at least", "x|1"), ("answer", "either", 'c|"yes"|"no"')])
    add_prog("a3_either_more_than", [("x", "field", 'row|"x"'), ("c", "more than", "x|1"), ("answer", "either", 'c|"yes"|"no"')])
    add_prog("a4_either_less_than", [("x", "field", 'row|"x"'), ("c", "less than", "x|1"), ("answer", "either", 'c|"yes"|"no"')])
    add_prog("a5_either_is_before", [("d", "field", 'row|"d"'), ("c", "is before", 'd|"2024-06-01"'), ("answer", "either", 'c|"yes"|"no"')])
    add_prog("a6_either_overflow", [("x", "field", 'row|"x"'), ("s", "plus", "x|1"), ("answer", "either", 's|"yes"|"no"')])
    add_prog("a7_either_div_zero", [("x", "field", 'row|"x"'), ("q", "divided by", "10|x"), ("answer", "either", 'q|"yes"|"no"')])
    add_prog("a8_either_computed_blank", [("sel", "field", 'row|"sel"'), ("b", "field", 'row|"blank"'), ("picked", "either", "sel|b|1"), ("answer", "either", 'picked|"yes"|"no"')])
    add_prog("a9_either_day_of_month", [("m", "field", 'row|"m"'), ("n", "field", 'row|"n"'), ("d", "day of month", "m|n"), ("answer", "either", 'd|"has_day"|"no_day"')])
    add_prog("b1_not_blank_field", [("f", "field", 'row|"flag"'), ("answer", "not", "f")])
    add_prog("b2_not_at_least", [("x", "field", 'row|"x"'), ("c", "at least", "x|1"), ("answer", "not", "c")])
    add_prog("b3_not_is_before_dom", [("m", "field", 'row|"m"'), ("d", "day of month", "m|1"), ("early", "is before", "d|@cutoff"), ("answer", "not", "early")])
    add_prog("b4_not_overflow", [("x", "field", 'row|"x"'), ("s", "plus", "x|1"), ("answer", "not", "s")])
    add_prog("b5_not_div_zero", [("x", "field", 'row|"x"'), ("q", "divided by", "10|x"), ("answer", "not", "q")])
    add_prog("b6_not_computed_blank", [("sel", "field", 'row|"sel"'), ("b", "field", 'row|"blank"'), ("picked", "either", "sel|b|1"), ("answer", "not", "picked")])
    add_prog("b7_not_dom_past_end", [("m", "field", 'row|"m"'), ("n", "field", 'row|"n"'), ("d", "day of month", "m|n"), ("answer", "not", "d")])
    add_prog("c1_both_fields", [("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'), ("answer", "both", "a|b")])
    add_prog("c2_any_fields", [("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'), ("answer", "any of", "a|b")])
    add_prog("c3_both_cmp_and_field", [("x", "field", 'row|"x"'), ("b", "field", 'row|"b"'), ("c", "at least", "x|1"), ("answer", "both", "c|b")])
    add_prog("c4_any_cmp_and_field", [("x", "field", 'row|"x"'), ("b", "field", 'row|"b"'), ("c", "at least", "x|1"), ("answer", "any of", "c|b")])
    add_prog("c5_both_readdate_and_field", [("d", "field", 'row|"d"'), ("b", "field", 'row|"b"'), ("parsed", "read date", 'd|"iso"'), ("answer", "both", "parsed|b")])
    add_prog("c6_any_readdate_and_field", [("d", "field", 'row|"d"'), ("b", "field", 'row|"b"'), ("parsed", "read date", 'd|"iso"'), ("answer", "any of", "parsed|b")])
    add_prog("c7_both_whole_and_field", [("w", "whole number field", 'row|"w"'), ("b", "field", 'row|"b"'), ("answer", "both", "w|b")])
    add_prog("c8_any_whole_and_field", [("w", "whole number field", 'row|"w"'), ("b", "field", 'row|"b"'), ("answer", "any of", "w|b")])
    add_prog("d1_in_blank_field", [("t", "field", 'row|"t"'), ("answer", "is one of", "t|@tags")])
    add_prog("d2_in_plus_held", [("x", "field", 'row|"x"'), ("s", "plus", "x|1"), ("answer", "is one of", "s|@nums")])
    add_prog("d3_in_div_zero", [("x", "field", 'row|"x"'), ("q", "divided by", "10|x"), ("answer", "is one of", "q|@nums")])
    add_prog("d4_in_month_of", [("d", "field", 'row|"d"'), ("m", "month of", "d"), ("answer", "is one of", "m|@months")])
    add_prog("d5_in_computed_blank", [("sel", "field", 'row|"sel"'), ("b", "field", 'row|"blank"'), ("picked", "either", 'sel|b|"a"'), ("answer", "is one of", "picked|@tags")])
    add_prog("d6_in_dom", [("m", "field", 'row|"m"'), ("n", "field", 'row|"n"'), ("d", "day of month", "m|n"), ("answer", "is one of", "d|@dates")])
    add_prog("e1_is_fields", [("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'), ("answer", "is", "a|b")])
    add_prog("e2_is_computed_blank", [("sel", "field", 'row|"sel"'), ("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'), ("picked", "either", 'sel|a|"x"'), ("answer", "is", "picked|b")])
    add_prog("e3_is_dom_vs_blank", [("m", "field", 'row|"m"'), ("n", "field", 'row|"n"'), ("b", "field", 'row|"b"'), ("d", "day of month", "m|n"), ("answer", "is", "d|b")])
    add_prog("e4_is_two_helds", [("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'), ("pa", "plus", "a|1"), ("pb", "plus", "b|1"), ("answer", "is", "pa|pb")])
    add_prog("f1_either_held_cond_bad_else", [("x", "field", 'row|"x"'), ("d", "field", 'row|"d"'), ("c", "at least", "x|1"), ("parsed", "read date", 'd|"iso"'), ("answer", "either", 'c|"ok"|parsed')])
    add_prog("f2_either_blank_cond_bad_then", [("f", "field", 'row|"flag"'), ("d", "field", 'row|"d"'), ("parsed", "read date", 'd|"iso"'), ("answer", "either", 'f|parsed|"fallback"')])
    add_prog("f3_either_true_cond_bad_else", [("f", "field", 'row|"flag"'), ("d", "field", 'row|"d"'), ("parsed", "read date", 'd|"iso"'), ("answer", "either", 'f|"ok"|parsed')])
    add_prog("g1_is_empty_readdate", [("d", "field", 'row|"d"'), ("parsed", "read date", 'd|"iso"'), ("answer", "is empty", "parsed")])
    add_prog("g2_is_empty_month_of", [("d", "field", 'row|"d"'), ("m", "month of", "d"), ("answer", "is empty", "m")])

    syn_cases = [
        ("a1_either_blank_field", {"flag": None}, False),
        ("a1_either_blank_field", {"flag": 0}, False),
        ("a1_either_blank_field", {"flag": 1}, False),
        ("a2_either_at_least", {"x": None}, False),
        ("a2_either_at_least", {"x": 0}, False),
        ("a2_either_at_least", {"x": 2}, False),
        ("a3_either_more_than", {"x": None}, False),
        ("a4_either_less_than", {"x": None}, False),
        ("a5_either_is_before", {"d": None}, False),
        ("a5_either_is_before", {"d": "2024-01-01"}, False),
        ("a6_either_overflow", {"x": 9223372036854775807}, True),
        ("a6_either_overflow", {"x": None}, False),
        ("a6_either_overflow", {"x": -1}, False),
        ("a7_either_div_zero", {"x": 0}, False),
        ("a7_either_div_zero", {"x": None}, False),
        ("a7_either_div_zero", {"x": 2}, False),
        ("a8_either_computed_blank", {"sel": 1, "blank": None}, False),
        ("a8_either_computed_blank", {"sel": 0, "blank": None}, False),
        ("a9_either_day_of_month", {"m": "2024-02", "n": 30}, False),
        ("a9_either_day_of_month", {"m": "bad", "n": 1}, False),
        ("a9_either_day_of_month", {"m": None, "n": 1}, False),
        ("a9_either_day_of_month", {"m": "2024-02", "n": 0}, False),
        ("a9_either_day_of_month", {"m": "2024-02", "n": 15}, False),
        ("b1_not_blank_field", {"flag": None}, False),
        ("b1_not_blank_field", {"flag": 1}, False),
        ("b2_not_at_least", {"x": None}, False),
        ("b2_not_at_least", {"x": 0}, False),
        ("b3_not_is_before_dom", {"m": None}, False),
        ("b3_not_is_before_dom", {"m": "bad"}, False),
        ("b3_not_is_before_dom", {"m": "2024-06"}, False),
        ("b4_not_overflow", {"x": 9223372036854775807}, True),
        ("b5_not_div_zero", {"x": 0}, False),
        ("b6_not_computed_blank", {"sel": 1, "blank": None}, False),
        ("b7_not_dom_past_end", {"m": "2024-02", "n": 30}, False),
        ("b7_not_dom_past_end", {"m": "bad", "n": 1}, False),
        ("c1_both_fields", {"a": None, "b": 1}, False),
        ("c1_both_fields", {"a": 1, "b": None}, False),
        ("c1_both_fields", {"a": None, "b": None}, False),
        ("c1_both_fields", {"a": 1, "b": 1}, False),
        ("c2_any_fields", {"a": None, "b": 0}, False),
        ("c2_any_fields", {"a": 0, "b": None}, False),
        ("c2_any_fields", {"a": None, "b": None}, False),
        ("c2_any_fields", {"a": None, "b": 1}, False),
        ("c3_both_cmp_and_field", {"x": None, "b": None}, False),
        ("c3_both_cmp_and_field", {"x": None, "b": 0}, False),
        ("c3_both_cmp_and_field", {"x": None, "b": 1}, False),
        ("c4_any_cmp_and_field", {"x": None, "b": None}, False),
        ("c4_any_cmp_and_field", {"x": None, "b": 0}, False),
        ("c4_any_cmp_and_field", {"x": None, "b": 1}, False),
        ("c5_both_readdate_and_field", {"d": "bad", "b": 0}, False),
        ("c5_both_readdate_and_field", {"d": "bad", "b": None}, False),
        ("c5_both_readdate_and_field", {"d": "bad", "b": 1}, False),
        ("c6_any_readdate_and_field", {"d": "bad", "b": 1}, False),
        ("c6_any_readdate_and_field", {"d": "bad", "b": 0}, False),
        ("c7_both_whole_and_field", {"w": "abc", "b": 0}, False),
        ("c7_both_whole_and_field", {"w": "abc", "b": None}, False),
        ("c8_any_whole_and_field", {"w": "abc", "b": 1}, False),
        ("d1_in_blank_field", {"t": None}, False),
        ("d1_in_blank_field", {"t": "a"}, False),
        ("d2_in_plus_held", {"x": None}, False),
        ("d2_in_plus_held", {"x": 9223372036854775807}, True),
        ("d2_in_plus_held", {"x": 1}, False),
        ("d3_in_div_zero", {"x": 0}, False),
        ("d4_in_month_of", {"d": None}, False),
        ("d5_in_computed_blank", {"sel": 1, "blank": None}, False),
        ("d6_in_dom", {"m": "2024-02", "n": 30}, False),
        ("d6_in_dom", {"m": "bad", "n": 1}, False),
        ("e1_is_fields", {"a": None, "b": None}, False),
        ("e2_is_computed_blank", {"sel": 1, "a": None, "b": None}, False),
        ("e3_is_dom_vs_blank", {"m": "2024-02", "n": 30, "b": None}, False),
        ("e3_is_dom_vs_blank", {"m": "bad", "n": 1, "b": None}, False),
        ("e4_is_two_helds", {"a": None, "b": None}, False),
        ("f1_either_held_cond_bad_else", {"x": None, "d": "bad"}, False),
        ("f2_either_blank_cond_bad_then", {"flag": None, "d": "bad"}, False),
        ("f3_either_true_cond_bad_else", {"flag": 1, "d": "bad"}, False),
        ("g1_is_empty_readdate", {"d": "bad"}, False),
        ("g2_is_empty_month_of", {"d": None}, False),
    ]
    by_prog = {}
    for prog, row, is_ovf in syn_cases:
        by_prog.setdefault(prog, []).append((row, is_ovf))
    syn_ok = syn_n = ovf_ok = ovf_n = 0
    syn_fails = []
    for prog, pcases in by_prog.items():
        sql = cp.to_sql(syn, prog, sc, "rows")
        cols = sorted({k for r, _ in pcases for k in r})
        sql_out, has_reason = run_sql(sql, cols, [r for r, _ in pcases])
        for (row, is_ovf), srow in zip(pcases, sql_out):
            try:
                iv = lang.run(syn, prog, sc, {"row": row})
            except Exception as exc:
                iv = lang.Held("EXC:%s:%s" % (type(exc).__name__, exc))
            inorm, snorm = norm_py(iv), norm_sql(srow, has_reason)
            if is_ovf:
                ovf_n += 1
                good = snorm[0] in ("held", "null")
                ovf_ok += int(good)
            else:
                syn_n += 1
                good = sql_matches(inorm, snorm)
                if good and prog == "f1_either_held_cond_bad_else" and snorm[0] == "held" and "is not a day" in str(snorm[1]):
                    good = False
                syn_ok += int(good)
            if not good:
                syn_fails.append((prog, row, inorm, snorm))
    ok(syn_n == 74 and syn_ok == 74 and ovf_n == 3 and ovf_ok == 3,
       "SQLite matches synthetic blank-vs-held matrix (%d/%d exact parity, %d/%d C55 int64-overflow hold; %s)"
       % (syn_ok, syn_n, ovf_ok, ovf_n, syn_fails[:2]))

    # 3. Months-written & Gearwell member months: blank or malformed month holds in `in the range`, never True
    hc = lang.Language(packs=["healthcare"])
    mw_bad = [None, "", "   ", "bad", "2024-13", "2024-00", "0000-01", "2024", "2024-06\x00"]
    mw_fails = []
    for L, scope, valid_cases in (
        (T, "tables/months written", [("2026-06", 1), ("2026-12", 1), ("2024-06", 0), ("2027-01", 0)]),
        (hc, "healthcare/gearwell/member months", [("2026-06", 1), ("2026-11", 1), ("2024-06", 0), ("2026-12", 0)]),
    ):
        mw_all = [(m, None) for m in mw_bad] + valid_cases
        sql = cp.to_sql(L, "in the range", scope, "rows")
        fn = cp.load_python(L, "in the range", scope)
        sql_out, _ = run_sql(sql, ["month"], [{"month": m} for m, _ in mw_all])
        for (m, expected), srow in zip(mw_all, sql_out):
            got = srow[0]
            reason = srow[1] if len(srow) > 1 else None
            iv = lang.run(L, "in the range", scope, {"row": {"month": m}})
            pv = fn({"month": m})
            if expected is None:
                if not (isinstance(iv, lang.Held) and isinstance(pv, lang.Held) and got is None and reason):
                    mw_fails.append((scope, m, iv, pv, srow))
            else:
                if not (iv is bool(expected) and pv is bool(expected) and got == expected and reason is None):
                    mw_fails.append((scope, m, iv, pv, srow))
    ok(not mw_fails,
       "months-written and gearwell member months hold blank/malformed months (never true) across all three engines (%s)"
       % mw_fails[:2])

    # 4. CK1 + column-name collision safety + edge guards (`always`, `any of` with empty string)
    ck_fails = []
    add_prog("ck1_always_held", [("x", "field", 'row|"x"'), ("c", "at least", "x|1"), ("answer", "always", "c")])
    add_prog("ck1_col_collision", [("m", "field", 'row|"derpish h0"'), ("d", "day of month", "m|1"), ("answer", "either", 'd|"ok"|"no"')])
    for prog, cols, rows_in, expect in [
        ("ck1_always_held", ["x"], [{"x": None}, {"x": 2}], [1, 1]),
        ("c2_any_fields", ["a", "b"], [{"a": "", "b": 0}, {"a": "", "b": 1}], [0, 1]),
        ("ck1_col_collision", ["derpish h0"], [{"derpish h0": "2024-06"}, {"derpish h0": "bad"}, {"derpish h0": None}], ["ok", None, None]),
    ]:
        got = [r[0] for r in run_sql(cp.to_sql(syn, prog, sc, "rows"), cols, rows_in)[0]]
        if got != expect:
            ck_fails.append((prog, got, expect))
    ok(not ck_fails, "CK1 edge cases (always on held, empty-string any of, derpish h0 column name) match (%s)" % ck_fails[:2])

    # 5. Cross-family 100/100 Ironsworn check (all 6 Ironsworn programs, all 3 engines: interpreter, Python, SQLite)
    iron = lang.Language(packs=["ironsworn"])
    roll_cols = ["action die", "stat", "adds", "challenge one", "challenge two"]
    base_roll = {"action die": 4, "stat": 3, "adds": 1, "challenge one": 5, "challenge two": 5}
    iron_roll_extra = [
        {"action die": 6, "stat": 3, "adds": 2, "challenge one": 9, "challenge two": 8},   # capped at 10 -> strong hit
        {"action die": 5, "stat": 3, "adds": 1, "challenge one": 4, "challenge two": 9},   # weak hit
        {"action die": 1, "stat": 1, "adds": 0, "challenge one": 8, "challenge two": 9},   # miss
        {"action die": 4, "stat": 2, "adds": 0, "challenge one": 6, "challenge two": 6},   # tie goes to challenge die -> miss
        {"action die": 5, "stat": 3, "adds": 1, "challenge one": 4, "challenge two": None},
        {"action die": 5, "stat": 3, "adds": 1, "challenge one": None, "challenge two": 4},
        {"action die": 1, "stat": 1, "adds": 0, "challenge one": 8, "challenge two": None},
        {"action die": 6, "stat": 4, "adds": 2, "challenge one": 10, "challenge two": 10}, # cap tie -> miss
    ]
    all_5_masks = [
        {c: (None if blank else base_roll[c]) for c, blank in zip(roll_cols, mask)}
        for mask in itertools.product([False, True], repeat=5)
    ]
    fair_cols = ["action die", "challenge one", "challenge two"]
    fair_base = {"action die": 4, "challenge one": 5, "challenge two": 5}
    fair_rows = [
        {c: (None if blank else fair_base[c]) for c, blank in zip(fair_cols, mask)}
        for mask in itertools.product([False, True], repeat=3)
    ] + [
        {"action die": 0, "challenge one": 5, "challenge two": 5},
        {"action die": 7, "challenge one": 5, "challenge two": 5},
        {"action die": 4, "challenge one": 0, "challenge two": 5},
        {"action die": 4, "challenge one": 5, "challenge two": 11},
    ]
    cap_cols = ["action die", "stat", "adds"]
    cap_base = {"action die": 6, "stat": 3, "adds": 2}
    cap_rows = [
        {c: (None if blank else cap_base[c]) for c, blank in zip(cap_cols, mask)}
        for mask in itertools.product([False, True], repeat=3)
    ]
    match_rows = [
        {"challenge one": 5, "challenge two": 5},
        {"challenge one": 5, "challenge two": 6},
        {"challenge one": 5, "challenge two": None},
        {"challenge one": None, "challenge two": 5},
        {"challenge one": None, "challenge two": None},
    ]
    comp_rows = [{"health": 2}, {"health": 0}, {"health": None}]
    iron_suite = [
        ("action roll", "games/ironsworn", "roll", roll_cols, all_5_masks + iron_roll_extra),       # 40
        ("face danger", "games/ironsworn", "roll", roll_cols, all_5_masks + iron_roll_extra),       # 40
        ("is a fair roll", "games/ironsworn/workshop", "roll", fair_cols, fair_rows),               # 12
        ("goes past the cap", "games/ironsworn/lantern", "roll", cap_cols, cap_rows),               #  8
        ("is a match", "games/ironsworn", "roll", ["challenge one", "challenge two"], match_rows),  #  5
        ("companion can help", "games/ironsworn", "companion", ["health"], comp_rows),              #  3
    ]
    # Trim match_rows/comp_rows or keep all 108? Wait: 40 + 40 + 12 + 8 = 100 across the 4 roll programs,
    # or include all 6 programs (108 total, >= 100)! Let's verify all 100 roll cases + 8 match/companion cases!
    iron_total = iron_pass = 0
    iron_fails = []
    for prog, scope, take, cols, rlist in iron_suite:
        fn = cp.load_python(iron, prog, scope)
        sql_out, has_reason = run_sql(cp.to_sql(iron, prog, scope, "rows"), cols, rlist)
        for row, srow in zip(rlist, sql_out):
            iv = lang.run(iron, prog, scope, {take: row})
            pv = fn(row)
            inorm, pnorm, snorm = norm_py(iv), norm_py(pv), norm_sql(srow, has_reason)
            iron_total += 1
            if inorm[0] == pnorm[0] and (inorm[0] == "held" or inorm == pnorm) and sql_matches(inorm, snorm):
                iron_pass += 1
            else:
                iron_fails.append((prog, row, inorm, pnorm, snorm))
    ok(iron_total >= 100 and iron_pass == iron_total,
       "Ironsworn cross-family check agrees across interpreter, Python and SQLite (%d/%d pass; %s)"
       % (iron_pass, iron_total, iron_fails[:2]))

    # 6. B34 review regression (codex-beast): day of month with divided by / REAL days & downstream consumers
    add_prog("dom_div_direct", [
        ("m", "field", 'row|"m"'), ("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'),
        ("q", "divided by", "a|b"), ("answer", "day of month", "m|q"),
    ])
    add_prog("dom_div_either", [
        ("m", "field", 'row|"m"'), ("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'),
        ("q", "divided by", "a|b"), ("d", "day of month", "m|q"),
        ("answer", "either", 'd|d|"fallback"'),
    ])
    add_prog("dom_div_not", [
        ("m", "field", 'row|"m"'), ("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'),
        ("q", "divided by", "a|b"), ("d", "day of month", "m|q"), ("answer", "not", "d"),
    ])
    add_prog("dom_div_is_blank", [
        ("m", "field", 'row|"m"'), ("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'),
        ("blank", "field", 'row|"blank"'),
        ("q", "divided by", "a|b"), ("d", "day of month", "m|q"), ("answer", "is", "d|blank"),
    ])
    add_prog("dom_div_daybefore", [
        ("m", "field", 'row|"m"'), ("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'),
        ("q", "divided by", "a|b"), ("d", "day of month", "m|q"), ("answer", "day before", "d"),
    ])
    add_prog("dom_real_field", [
        ("m", "field", 'row|"m"'), ("n", "field", 'row|"n"'),
        ("d", "day of month", "m|n"), ("answer", "either", 'd|d|"fallback"'),
    ])
    div_dom_rows = [
        {"m": "2024-03", "a": 10, "b": 2, "blank": None},   # 5.0 -> 2024-03-05
        {"m": "2024-03", "a": 30, "b": 2, "blank": None},   # 15.0 -> 2024-03-15
        {"m": "2024-03", "a": 15, "b": 2, "blank": None},   # 7.5 -> Held (C93 K05: no truncation)
        {"m": "2024-03", "a": 63, "b": 2, "blank": None},   # 31.5 -> Held
        {"m": "2023-02", "a": 57, "b": 2, "blank": None},   # 28.5 -> Held
        {"m": "2023-02", "a": 58, "b": 2, "blank": None},   # 29.0 -> None (plain blank)
        {"m": "2024-02", "a": 58, "b": 2, "blank": None},   # 29.0 -> 2024-02-29
        {"m": "2024-02", "a": 59, "b": 2, "blank": None},   # 29.5 -> Held
        {"m": "2024-02", "a": 60, "b": 2, "blank": None},   # 30.0 -> None (plain blank)
        {"m": "2024-03", "a": 64, "b": 2, "blank": None},   # 32.0 -> None (plain blank)
        {"m": "2024-03", "a": 1, "b": 2, "blank": None},    # 0.5 -> Held
        {"m": "2024-03", "a": 0, "b": 2, "blank": None},    # 0.0 -> Held
        {"m": "2024-03", "a": -4, "b": 2, "blank": None},   # -2.0 -> Held
        {"m": "2024-03", "a": 10, "b": 0, "blank": None},   # div0 -> Held
        {"m": "2024-03", "a": None, "b": 2, "blank": None}, # missing -> Held
        {"m": "2024-03", "a": 1e308, "b": 0.5, "blank": None},   # +inf -> Held
        {"m": "2024-03", "a": -1e308, "b": 0.5, "blank": None},  # -inf -> Held
        {"m": "2024-03", "a": 1e308, "b": 1, "blank": None},     # finite -> plain blank
    ]
    div_dom_fails = []
    div_dom_total = 0
    for pname, cols in [
        ("dom_div_direct", ["m", "a", "b"]),
        ("dom_div_either", ["m", "a", "b"]),
        ("dom_div_not", ["m", "a", "b"]),
        ("dom_div_is_blank", ["m", "a", "b", "blank"]),
        ("dom_div_daybefore", ["m", "a", "b"]),
    ]:
        fn = cp.load_python(syn, pname, sc)
        sql_out, has_reason = run_sql(cp.to_sql(syn, pname, sc, "rows"), cols, div_dom_rows)
        for row, srow in zip(div_dom_rows, sql_out):
            iv = lang.run(syn, pname, sc, {"row": row})
            pv = fn(row)
            inorm, pnorm, snorm = norm_py(iv), norm_py(pv), norm_sql(srow, has_reason)
            div_dom_total += 1
            if not (inorm[0] == pnorm[0] and (inorm[0] == "held" or inorm == pnorm) and sql_matches(inorm, snorm)):
                div_dom_fails.append((pname, row, inorm, pnorm, snorm))
    real_edge_rows = [
        {"m": "2024-03", "n": v} for v in [
            -9223372036854775808, -1, 0, 1, 31, 32, 9223372036854775807,
            -1e308, -1.5, -0.5, -0.0, 0.0, 0.5, 0.9999999999999999,
            1.0, 5.0, 7.5, 31.5, 31.999999, 32.0, 1e20, 1e308, float("inf"), float("-inf"), None,
        ]
    ]
    fn_rf = cp.load_python(syn, "dom_real_field", sc)
    sql_rf, has_r_rf = run_sql(cp.to_sql(syn, "dom_real_field", sc, "rows"), ["m", "n"], real_edge_rows)
    for row, srow in zip(real_edge_rows, sql_rf):
        iv = lang.run(syn, "dom_real_field", sc, {"row": row})
        pv = fn_rf(row)
        inorm, pnorm, snorm = norm_py(iv), norm_py(pv), norm_sql(srow, has_r_rf)
        div_dom_total += 1
        if not (inorm[0] == pnorm[0] and (inorm[0] == "held" or inorm == pnorm) and sql_matches(inorm, snorm)):
            div_dom_fails.append(("dom_real_field", row, inorm, pnorm, snorm))
    # Verify +-inf holds in SQLite rather than silently mapping to plain blank
    inf_out, _ = run_sql(cp.to_sql(syn, "dom_real_field", sc, "rows"), ["m", "n"],
                         [{"m": "2024-03", "n": float("inf")}, {"m": "2024-03", "n": float("-inf")}])
    div_dom_total += 2
    if [r[0] for r in inf_out] != [None, None]:
        div_dom_fails.append(("dom_real_field_inf", inf_out))
    ok(not div_dom_fails,
       "day of month accepts divided by / finite whole real days (a fractional day holds, C93 K05) across all consumers (%d/%d pass; %s)"
       % (div_dom_total - len(div_dom_fails), div_dom_total, div_dom_fails[:2]))


def t_b35_pack_gaps():
    """B35 pack-boundary gaps (cloud/321): 10 pack rows only, zero core words, zero lowering."""
    import compile as cp

    def both(L, prog, scope, inputs):
        want = lang.run(L, prog, scope, inputs, data="sandbox")
        fields = L.program(prog, scope)["takes"].split("|")
        got = cp.load_python(L, prog, scope)(*(inputs[f] for f in fields))
        ok(want == got, "b35-pack %s agrees compiled vs interpreted" % prog)
        return want

    L = lang.Language(packs=["bi"])
    r = both(L, "checked score order", "business/reporting", {"rows": [
        {"wins": 2, "points": 1}, {"wins": 3, "points": 0}, {"wins": 4, "points": None}, {"wins": 5},
    ]})
    ok(r == {"ordered": [{"wins": 3, "points": 0}, {"wins": 2, "points": 1}, {"wins": 4, "points": None}],
             "absent": [{"wins": 5}], "holds": []},
       "bi checked score order reports absent keys and keeps present nulls last")

    L = lang.Language(packs=["electronic-music"])
    ok(both(L, "valid bar hits", "music/electronic", {"hits": [0, 4, 8, 12]}) is True
       and both(L, "valid bar hits", "music/electronic", {"hits": [0, 4, 8, 12, 16]}) is False
       and both(L, "valid bar hits", "music/electronic", {"hits": [0, "4"]}) is False
       and both(L, "four on the floor", "music/electronic", {"hits": [0, 4, 8, 12, 16]}) is False
       and both(L, "four on the floor", "music/electronic", {"hits": [0, 4, 8, 12, "4"]}) is False
       and both(L, "four on the floor", "music/electronic", {"hits": [0, 4, 8, 12, None]}) is False
       and both(L, "four on the floor", "music/electronic", {"hits": [0, 4, 8, 12, True]}) is False,
       "electronic-music rejects out-of-range, text, null and boolean bar hits without crashing")

    L = lang.Language(packs=["food-safety"])
    fs = "business/food pantry/food safety"
    ok(both(L, "check box", fs, {"box": {"warmth": 4, "days left": 3}}) is True
       and both(L, "check box", fs, {"box": {"days left": 3}}) == {"box": {"days left": 3}, "missing field": "warmth", "status": "review"},
       "food-safety flags incomplete boxes with missing field for review")

    L = lang.Language(packs=["healthcare"])
    r = both(L, "checked hospital stays", "healthcare/gearwell/stays", {"stays": [
        {"id": 1, "clm_type_cd": "60"}, {"id": 2}, {"id": 3, "clm_type_cd": "60"},
        {"id": 4, "clm_type_cd": "20"}, {"id": 5, "clm_type_cd": None}, {"id": 6, "clm_type_cd": ""},
    ]})
    ok(r == {"kept": [{"id": 1, "clm_type_cd": "60"}, {"id": 3, "clm_type_cd": "60"}],
             "rejected": [{"stay": {"id": 2}, "reason": "missing clm_type_cd"},
                          {"stay": {"id": 5, "clm_type_cd": None}, "reason": "missing clm_type_cd"},
                          {"stay": {"id": 6, "clm_type_cd": ""}, "reason": "missing clm_type_cd"}],
             "holds": []},
       "healthcare separates absent, null and blank clm_type_cd claims from valid hospital stays")

    L = lang.Language(packs=["population-health"])
    r = both(L, "checked high risk members", "healthcare/population health", {"years": [
        {"id": 1, "risk_tier": "4 top 5%"}, {"id": 2, "risk_tier": "1 low"},
        {"id": 3}, {"id": 4, "risk_tier": None}, {"id": 5, "risk_tier": ""},
    ]})
    ok(r == {"high risk": [{"id": 1, "risk_tier": "4 top 5%"}],
             "unclassified": [{"id": 4, "risk_tier": None}, {"id": 5, "risk_tier": ""}],
             "holds": [{"row": {"id": 3}, "reason": lang.Held("missing column risk_tier", "missing")}]},
       "population-health separates missing-column holds and null/blank risk_tier years from classified lower-risk years")

    L = lang.Language(packs=["studio-suite"])
    L.context["studio/suite", "picked field"]["value"] = "town"
    L.context["studio/suite", "picked value"]["value"] = "A"
    rows = [{"town": "A"}, {"town": "B"}, {"id": 3}]
    ok(both(L, "checked keep only", "studio/suite/answers", {"rows": rows}) == {"kept": [{"town": "A"}], "unresolved": [{"id": 3}], "holds": []}
       and both(L, "checked leave out", "studio/suite/answers", {"rows": rows}) == {"kept": [{"town": "B"}], "unresolved": [{"id": 3}], "holds": []},
       "studio-suite returns marks missing the picked field as unresolved")

    L = lang.Language(packs=["tabletop"])
    ok(all(isinstance(both(L, "action roll", "games/tabletop/rules", {"dice": bad}), lang.Held)
           for bad in ([], [7], [0], [1.5], [True], [1, "6"], ["6", "6"], [None])),
       "tabletop rejects empty, out-of-range, fractional, boolean, text and null dice pools")

    L = lang.Language(packs=["ticketing"])
    ok(all(isinstance(o["fits"], lang.Held) and isinstance(o["left"], lang.Held)
           for o in (both(L, "offer seats", "business/ticketing", {"free": 2, "it": {"rank": 1, "size": 1.5}}),
                     both(L, "offer seats", "business/ticketing", {"free": 2, "it": {"rank": 1, "size": "2"}}),
                     both(L, "offer seats", "business/ticketing", {"free": "2", "it": {"rank": 1, "size": 2}}))),
       "ticketing offer seats holds fractional and text-valued seat or group counts")

    L = lang.Language(packs=["willows"])
    rb = "games/river bank"
    ok([both(L, "place status", rb, {"place": p}) for p in ("the Wild Wood", "Toad Hall", "unmapped")]
       == ["risky", "safe", "unknown"],
       "willows distinguishes risky, safe and unfamiliar places")

    L = lang.Language(packs=["booking"])
    bk = "calendar/booking"
    ok(isinstance(both(L, "overlap slot", bk, {"first": {"start": 540, "end": 600}, "second": {"start": 600, "end": 660}, "duration": 30}), lang.Held)
       and isinstance(both(L, "overlap slot", bk, {"first": {"start": 0, "end": 30}, "second": {"start": 1, "end": 31}, "duration": "5"}), lang.Held)
       and isinstance(both(L, "overlap slot", bk, {"first": {"start": "0", "end": 30}, "second": {"start": 1, "end": 31}, "duration": 5}), lang.Held)
       and isinstance(both(L, "overlap slot", bk, {"first": {"start": 0, "end": 30}, "second": {"start": None, "end": 31}, "duration": 5}), lang.Held)
       and isinstance(both(L, "common free slot", bk, {"pairs": [
           {"first start": 0, "first end": 30, "second start": 1, "second end": 31, "duration": "5"},
       ]}), lang.Held)
       and both(L, "overlap slot", bk, {"first": {"start": 540, "end": 600}, "second": {"start": 570, "end": 630}, "duration": 30}) == {"start": 570, "end": 600}
       and both(L, "common free slot", bk, {"pairs": [
           {"first start": 540, "first end": 600, "second start": 600, "second end": 660, "duration": 30},
           {"first start": 720, "first end": 800, "second start": 750, "second end": 840, "duration": 30},
           {"first start": 600, "first end": 660, "second start": 615, "second end": 645, "duration": 30},
       ]}) == {"start": 615, "end": 645},
       "booking intersects free intervals in common minute units, holds text/null/touching spans and picks earliest exact slot")


if __name__ == "__main__":
    for t in (t1_checks, t2_calendar_matches_kernel, t3_nests_match_kernel, t4_member_months_match_builder,
              t5_context_does_the_work, t6_mm_any_vs_mid, t7_stays, t8_mutations_change_the_words,
              t9_explanations_stay_in_the_core, t10_examples_run, t11_did_you_mean,
              t12_scenarios, t13_slices, t14_uncertainty_travels, t15_voices, t16_groovy_talk, t17_tiny_kaiju, t18_expansions, t19_tiers_and_ladder, t20_packs_handshake_growth,
              t53_compiled_lookup, t_b35_held_groups,
              t21_sql_nul_text, t21_sql_affinity, t21_sql_missing_equality, t21_sql_text_comparisons, t21_sql_keeps_the_callers_column, t21_compiles_to_python_and_sql, t22_tabletop_pack,
              t23_find_packs_and_grow, t24_big_one_says_go_learn,
              t25_electronic_music_pack, t26_personal_derpy_grows, t27_real_runs_feed_back, t_month_boundaries, t28_rates_over_time, t29_three_layers, t30_unsure_tries_and_intent, t31_pieces_of_an_ask, t32_rpg_packs, t33_high_is_the_full_shelf, t34_dialect_home_cuts, t35_in_order_of, t41_words_from_the_chips, t42_compares_hold, t43_holds_sort_last, t44_high_shortcuts_for_hearth, t45_compiled_names_stay_apart, t45_nested_program_names, t46_empty_lists_hold_in_python, t47_outer_program_names, t_python_docstrings, t48_input_globals, t_import_names, t_text_holds, t_binary_holds, t49_compiled_held_logic, t50_pile_inputs, t51_named_options, t52_compiled_share, t52_sql_numbers_never_flip, t58_b35_holds, t_receipt_ids, t_b35_membership, t59_python_works_out_both_sides, t_b35_reporting, t52_high_faces_people, t53_open_and_raise, t54_gap_speedrun_words, t55_workflow_as_rows, t56_acts_open_into_plain, t57_two_registers, t40_derpish_as_bits, t62_f7_round_words, t63_most_derpish, t60_sql_grows_with_the_program, t61_whole_number_inputs, t_b35_date_parts, t_b34_sql_held_predicates, t_b35_pack_gaps):
        t()
    n_bad = sum(1 for g, _ in RESULTS if not g)
    print("\n%d checks, %d failed" % (len(RESULTS), n_bad))
    sys.exit(1 if n_bad else 0)
