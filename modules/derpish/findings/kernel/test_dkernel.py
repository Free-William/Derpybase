# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the Derpish Kernel fork: the gate rows give the reference kernel's answer, row by row and table by
table, on messy invented batches; every rung agrees with the interpreter; the chain is gate.csv's own order.
Run: python3 test_dkernel.py [batches]   (exit 1 on any failure, or if no checks ran)"""
import contextlib
import io
import os
import random
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dkernel as D  # noqa: E402

K = D.K
CHECKS = [0, 0]   # run, failed

TERMS = [  # attr, type, allowed, blank meaning, term origin (inferred = proposed), complete
    ("name", "text", None, None, "supplied", True), ("age", "integer", None, None, "supplied", True),
    ("balance", "decimal", None, "no balance on file", "supplied", True), ("born", "date", None, None, "supplied", True),
    ("status", "code", "OPEN|CLOSED|HOLD", None, "supplied", True), ("handle", "name", None, None, "supplied", True),
    ("nickname", "text", None, None, "inferred", True), ("region", "code", None, "unknown region", "supplied", True),
    ("tier", "text", None, None, "supplied", False)]
VALUES = {"text": ["Aster", "Birch & Co", "  ", "", None, "x"], "integer": ["42", "-7", "---42", "\u00b2", "4.2", "", None],
          "decimal": ["3.14", ".5", "-0.25", ".-14", "abc", "", None], "date": ["1990-01-31", "1990-02-31", "1990-1-5", "", None],
          "code": ["OPEN", "CLOSED", "HOLD", "PAUSED", "open", " ", None], "name": ["a.b@c", "has space", "x|y=z", "", None]}
DATES = [None, None, None, "2026-01-01", "2026-03-31", "2026-02-30", "26-01-01", "", "2025-12-31"]


def check(ok, what):
    CHECKS[0] += 1
    if not ok:
        CHECKS[1] += 1
        print("  FAIL", what)


def dictionary():
    rows = []
    for a, t, allowed, blank, origin, complete in TERMS:
        rows.append(dict(source_row="t-%s-m" % a, entity="term:" + a, attr="meaning", value="the " + a, source="steward", origin=origin))
        if complete:
            rows.append(dict(source_row="t-%s-t" % a, entity="term:" + a, attr="type", value=t, source="steward", origin=origin))
        if allowed:
            rows.append(dict(source_row="t-%s-a" % a, entity="term:" + a, attr="allowed", value=allowed, source="steward", origin=origin))
        if blank:
            rows.append(dict(source_row="t-%s-b" % a, entity="term:" + a, attr="blank_meaning", value=blank, source="steward", origin=origin))
    return rows


def batch(rnd, i, mode):
    """mode 'clean': approved terms, mostly good values (holds, few refusals); 'messy': anything goes."""
    good = [t for t in TERMS if t[4] == "supplied" and t[5]]
    pool = TERMS + [("ghost", "text", None, None, "supplied", True)] if mode == "messy" else good
    out = []
    for j in range(rnd.randint(5, 60)):
        srow = "b%d-r%d" % (i, j)
        ent = "cust:%d" % rnd.randint(1, 60)
        vf, vt = (rnd.choice(DATES), rnd.choice(DATES)) if rnd.random() < (0.5 if mode == "messy" else 0.15) else (None, None)
        if mode == "clean" and vf is not None and D._day(vf) is None:
            vf = None
        if mode == "clean" and vt is not None and D._day(vt) is None:
            vt = None
        for a, t, *_ in rnd.sample(pool, rnd.randint(1, 3)):
            vals = VALUES.get(t, VALUES["text"])
            if mode == "clean" and t in ("integer", "decimal", "date", "name"):
                vals = [v for v in vals if v is None or not v.strip() or K._type_ok(t, v)]
            out.append(dict(source_row=srow, entity=ent, attr=a, value=rnd.choice(vals),
                            source=rnd.choice(["crm", "billing", "ai-draft"]), origin=rnd.choice(["observed", "inferred", "supplied"]),
                            valid_from=vf, valid_to=vt))
        if rnd.random() < 0.15:   # a link, with parts that may disagree
            e = "edge:%d" % rnd.randint(1, 4)
            evf, evt = (vf, vt) if rnd.random() < 0.3 else (None, None)
            for part, val in (("from", ent), ("kind", rnd.choice(["owns", "knows"])), ("to", "cust:%d" % rnd.randint(1, 12))):
                out.append(dict(source_row=srow + "e", entity=e, attr=part, value=val, source=rnd.choice(["crm", "billing"]),
                                origin="observed", valid_from=evf, valid_to=evt))
    return out


def snapshot(conn):
    """Each table by content: ids replaced by what they point to, so two stores that differ only in numbering match."""
    st = {r[0]: r[1:] for r in conn.execute("SELECT stmt_id, entity, attr, value, source, origin, approval, approved_by,"
                                             " valid_from, valid_to, learned_at, superseded_at, came_from, admitted_in, superseded_by FROM store")}
    store = sorted((tuple(v[:-1]) + (st.get(v[-1], (None,))[:3] if v[-1] else (),) for v in st.values()), key=repr)
    holds = {r[0]: r[1:] for r in conn.execute("SELECT hold_id, batch_id, source_row, entity, attr, value, source, origin,"
                                               " valid_from, valid_to, code, reason, held_at, released_by FROM holds")}
    outs = sorted(((r[:5] + ((st.get(r[5]) or ())[:4] if r[4] != "held" else holds.get(r[5]),) + r[6:])
                   for r in conn.execute("SELECT * FROM outcomes")), key=repr)
    rec = sorted(conn.execute("SELECT * FROM receipts"), key=repr)
    return {"store": store, "holds": sorted(holds.values(), key=repr), "outcomes": outs, "receipts": rec,
            "admitted_batches": sorted(conn.execute("SELECT * FROM admitted_batches"), key=repr)}


def run_pair(n_batches, seed, rung="interpret"):
    rnd = random.Random(seed)
    a, b = K.connect(), K.connect()
    for c in (a, b):
        K.stage(c, "dict", dictionary())
        K.admit(c, "dict", "2026-01-01T00:00Z")
    T = D.language()
    built = D.build_c(T) if rung == "c" else None
    tally = {"batches": 0, "refused": 0, "rows": 0, "held": 0, "fast": 0, "kernel store step": 0, "same": 0}
    for i in range(n_batches):
        rows = batch(rnd, i, "messy" if rnd.random() < 0.3 else "clean")
        at = "2026-01-%02dT%02d:00Z" % (2 + i // 24, i % 24)
        for c in (a, b):
            K.stage(c, "b%d" % i, rows)
        res = []
        for c, fn in ((a, lambda c: K.admit(c, "b%d" % i, at)), (b, lambda c: D.admit(c, "b%d" % i, at, rung, T, built))):
            try:
                res.append(fn(c))
            except K.Refusal as e:
                res.append(("refused", e.reasons))
        tally["batches"] += 1
        tally["rows"] += len(rows)
        if isinstance(res[0], tuple):
            tally["refused"] += 1
            same = res[0] == res[1]
        else:
            same = isinstance(res[1], dict) and (res[0]["admitted"], res[0]["held"]) == (res[1]["admitted"], res[1]["held"])
            if same:
                tally["held"] += res[1]["held"]
                tally["fast"] += res[1].get("fast", 0)
                tally["kernel store step"] += res[1].get("kernel store step", 0)
        same = same and snapshot(a) == snapshot(b)
        tally["same"] += same
        if not same:
            print("  batch %d differs: kernel %r, derpish %r" % (i, res[0], res[1]))
            sa, sb = snapshot(a), snapshot(b)
            for t in sa:
                if sa[t] != sb[t]:
                    print("   table", t, [x for x in sa[t] if x not in sb[t]][:3], "|", [x for x in sb[t] if x not in sa[t]][:3])
            break
    return tally


def test_chain_is_the_table():
    T = D.language()
    chain = [s for s in T.steps[(D.PROGRAM, D.SCOPE)] if s["from"] == "gate.csv"]
    gate = D.rows("gate.csv")
    check(len(chain) == len(gate) - 1, "one either per gate row but the default")
    check(chain[-1]["name"] == "outcome" and chain[-1]["args"].startswith(gate[0]["when"] + "|"), "the first gate row is the outermost test")
    names = {s["name"] for s in T.steps[(D.PROGRAM, D.SCOPE)]}
    check(all(g["when"] in names or g["when"] == "always" for g in gate), "every gate row's condition is a step")


def test_dictionary_coverage():
    start, end, past = "2026-01-01", "2026-06-30", "2025-12-31"

    def trial(rung):
        with contextlib.closing(K.connect(real_clock=False)) as c:
            if terms:
                K.stage(c, "dict", [dict(r, valid_from=lo, valid_to=hi) for r in dictionary()[:2]])
                K.admit(c, "dict", "2026-01-01T00:00Z")
            K.stage(c, "b", [dict(source_row="1", entity="cust:y", attr="name", value="abc",
                                  source="crm", origin="observed", valid_from=vf, valid_to=vt)])
            try:
                args = c, "b", "2026-01-02T00:00Z"
                result = D.admit(*args, rung=rung) if rung else K.admit(*args)
                result = result["admitted"], result["held"]
            except K.Refusal as exc:
                result = exc.reasons
            return result, snapshot(c)

    for terms, lo, hi, vf, vt in [
            (False, None, None, None, None), (True, None, past, None, past),
            (True, start, None, None, None), (True, None, end, start, None),
            (True, None, end, start, end), (True, start, None, start, None)]:
        expected = trial(None)
        for rung in ("interpret", "c"):
            check(trial(rung) == expected, f"{rung} dictionary {terms} {lo}..{hi}, fact {vf}..{vt}")


def test_same_as_kernel(n):
    for rung, seed in (("interpret", 3), ("c", 4)):
        t = run_pair(n, seed, rung)
        print("  %s rung:" % rung, t)
        check(t["same"] == t["batches"], "%s rung, every batch: same result and same tables as derpybase_mini.admit" % rung)
        check(t["refused"] > 5 and t["held"] > 50 and t["fast"] > 100 and t["kernel store step"] > 100,
              "%s rung reaches refusals, holds, bulk and kernel store paths" % rung)


def test_rungs_agree():
    rnd = random.Random(9)
    c = K.connect()
    K.stage(c, "dict", dictionary())
    K.admit(c, "dict", "2026-01-01T00:00Z")
    rows = []
    for i in range(40):
        rows += batch(rnd, i, "messy")
    K.stage(c, "x", rows)
    data = c.execute("SELECT row_id, source_row, entity, attr, value, source, origin, valid_from, valid_to FROM intake WHERE batch_id='x'").fetchall()
    T = D.language()
    F = D.facts(c, data)
    ref = D.decide(T, F, "interpret")
    kinds = {o: ref.count(o) for o in set(ref)}
    print("  %d rows, outcomes %s" % (len(ref), kinds))
    check(len(kinds) >= 8, "the rows reach at least 8 of the gate's outcomes")
    for rung in ("c", "duckdb"):
        got = D.decide(T, F, rung)
        check(got == ref, "rung %s gives the interpreter's outcome on every row (%d differ)" % (rung, sum(x != y for x, y in zip(got, ref))))


def test_a_changed_row_changes_every_rung():
    """Data first: swap two gate rows (conflict before wrong type) and the gate answers differently, as the hostile
    hunt's GEMINI-HH-03 bug did; the rows, not the code, carry the order."""
    T = D.language()
    f = {"bad bound": 0, "from": D.LANE_LO, "to": D.LANE_HI, "link part": 0, "term": "approved", "known type": 1,
         "fits type": 0, "versions": 2, "overlaps": 0, "value": "x", "blank ok": 0, "in domain": 1}
    check(D.decide(T, {k: [v] for k, v in f.items()}, "interpret") == ["misfit"], "a wrong type refuses even on a disagreeing key")
    import csv
    path = os.path.join(HERE, "gate.csv")
    keep = open(path, encoding="utf-8").read()
    try:
        g = swap(D.rows("gate.csv"), "misfit", "disagree")
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, list(g[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(g)
        T2 = D.language()
        for rung in ("interpret", "c"):
            check(D.decide(T2, {k: [v] for k, v in f.items()}, rung) == ["disagree"], "swapped rows: %s now holds it (the old bug, from rows alone)" % rung)
    finally:
        open(path, "w", encoding="utf-8").write(keep)


def swap(g, a, b):
    o = {r["when"]: r["order"] for r in g}
    return [dict(r, order=o[b] if r["when"] == a else o[a] if r["when"] == b else r["order"]) for r in g]


def test_k2_cases():
    """Codex's hostile read (K2, 2026-12-18): a NUL inside a term key, and a row staged by another connection just as
    the unit takes its write lock. The fork must answer as the kernel does in both. Since kernel v0.3.7 the NUL key is
    refused when the dictionary is admitted, and a data row naming it goes to the kernel, so both answer the same."""
    import tempfile

    def row(e, a, v, s="s"):
        return dict(source_row=s, entity=e, attr=a, value=v, source="s", origin="supplied")

    def trial(fn, key, attr, race):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = [K.connect(os.path.join(tmp, "store.db")) for _ in range(2)]
            K.stage(a, "dict", [row("term:" + key, "meaning", "label"), row("term:" + key, "type", "text")])
            try:   # since kernel v0.3.7 a NUL in a key is refused at the door (cold read 2026-12-25, break 9)
                K.admit(a, "dict", "2026-01-01T00:00Z")
            except K.Refusal:
                a.close()
                b.close()
                return "dictionary refused", []
            K.stage(a, "data", [row("item", attr, "one")])

            def stage_at_lock(sql):
                if sql == "BEGIN IMMEDIATE":
                    a.set_trace_callback(None)
                    K.stage(b, "data", [row("item", attr, "two", "other")])
            if race:
                a.set_trace_callback(stage_at_lock)
            try:
                r = fn(a, "data", "2026-01-02T00:00Z")
                res = (r["admitted"], r["held"])
            except K.Refusal:
                res = "refused"
            holds = a.execute("SELECT code FROM holds").fetchall()
            a.close()
            b.close()
            return res, holds
    for case in (("x\0y", "x", False), ("x\0y", "x\0y", False), ("x", "x", True)):
        k, d = trial(K.admit, *case), trial(lambda c, bid, at: D.admit(c, bid, at), *case)
        check(k == d, "K2 case %r: kernel %r, fork %r" % (case, k, d))



def test_subname_after_prefix():
    """Fourth cross-family pass on v0.3.8 (Antigravity): the name after 'term:' or 'edge:' is checked by the fork as by
    the kernel, so 'edge: bad' is refused on both."""
    def trial(fn):
        c = K.connect()
        K.stage(c, "b", [dict(source_row="1", entity="edge: bad", attr="from", value="cust:aster", source="s",
                              origin="supplied")])
        try:
            fn(c, "b", "2026-01-02T00:00Z")
            return "admitted"
        except K.Refusal as e:
            return "refused" if "name after" in str(e) else str(e)
    k, d = trial(K.admit), trial(lambda c, bid, at: D.admit(c, bid, at))
    check(k == d == "refused", "'edge: bad': kernel %r, fork %r" % (k, d))


def test_person_approved_store():
    """Kernel v0.3.9 (blind read SEC-03): in a store opened with approval='person', the fork approves nothing by
    origin either: a row its caller calls observed is only proposed, as in the kernel."""
    def trial(fn):
        c = K.connect(approval="person", real_clock=False)
        K.stage(c, "d", [dict(source_row=a, entity="term:x", attr=a, value=v, source="s", origin="supplied")
                         for a, v in (("meaning", "a count"), ("type", "integer"))])
        K.admit(c, "d", "2026-01-01T00:00Z")
        K.approve(c, "term:x", "owner", "T", "2026-01-01T00:01Z")
        K.stage(c, "b", [dict(source_row="1", entity="cust:aster", attr="x", value="1", source="s", origin="observed")])
        try:
            fn(c, "b", "2026-01-02T00:00Z")
        except K.Refusal:
            return "refused"
        return c.execute("SELECT approval FROM current WHERE entity='cust:aster'").fetchall()
    k, d = trial(K.admit), trial(lambda c, bid, at: D.admit(c, bid, at))
    check(k == d == [("proposed",)], "person-approved store: kernel %r, fork %r" % (k, d))


def test_c91_fresh_overlapping_and_origin():
    """Challenge C91 (Antigravity): fresh same-batch agreeing overlapping periods must trim identically to the
    kernel, and an invalid origin must refuse identically with a receipt instead of crashing inside SAVEPOINT."""
    def setup():
        c = K.connect(real_clock=False)
        K.stage(c, "d", [dict(source_row=a, entity="term:x", attr=a, value=v, source="s", origin="supplied")
                         for a, v in (("meaning", "plan"), ("type", "code"), ("allowed", "A|B"))])
        K.admit(c, "d", "2026-01-01T00:00Z")
        return c

    c1, c2 = setup(), setup()
    rows = [dict(source_row="1", entity="cust:fresh", attr="x", value="A", source="crm", origin="observed",
                 valid_from="2026-01-01", valid_to="2026-12-31"),
            dict(source_row="2", entity="cust:fresh", attr="x", value="A", source="crm", origin="observed",
                 valid_from="2026-06-01", valid_to="2026-12-31")]
    K.stage(c1, "b1", rows)
    K.stage(c2, "b1", rows)
    K.admit(c1, "b1", "2026-01-02T00:00Z")
    D.admit(c2, "b1", "2026-01-02T00:00Z")
    q = "SELECT stmt_id, value, valid_from, valid_to, superseded_at FROM store WHERE entity='cust:fresh' ORDER BY stmt_id"
    r1, r2 = c1.execute(q).fetchall(), c2.execute(q).fetchall()
    check(r1 == r2, "fresh agreeing overlapping periods match kernel: mini=%r fork=%r" % (r1, r2))

    c1, c2 = setup(), setup()
    bad = [dict(source_row="1", entity="cust:bad", attr="x", value="A", source="crm", origin="bogus_origin")]
    K.stage(c1, "b2", bad)
    K.stage(c2, "b2", bad)
    got = []
    for fn, c in ((K.admit, c1), (D.admit, c2)):
        try:
            fn(c, "b2", "2026-01-02T00:00Z")
            got.append(("admitted", []))
        except K.Refusal:
            got.append(("refused", c.execute("SELECT step, name, result FROM receipts WHERE run_id='run:b2'").fetchall()))
        except Exception as e:
            got.append((type(e).__name__, []))
    check(got[0][0] == got[1][0] == "refused" and got[0][1] == got[1][1] and bool(got[0][1]),
          "invalid origin refuses identically with receipt: mini=%r fork=%r" % (got[0], got[1]))

MUTANTS = [  # (what, gate.csv rows -> broken rows); each must make some batch differ from the kernel
    ("conflict before wrong type (GEMINI-HH-03)", lambda g: swap(g, "misfit", "disagree")),
    ("links before reversed spans", lambda g: swap(g, "reversed", "link part")),
    ("link disagreements admitted", lambda g: [r for r in g if r["when"] != "link disagree"]),
    ("no blank hold", lambda g: [r for r in g if r["when"] != "blank unexplained"]),
    ("declared blank stored as given", lambda g: [dict(r, stores="as given") if r["when"] == "blank explained" else r for r in g]),
    ("link blanks stored as nothing", lambda g: [dict(r, stores="nothing") if r["when"] == "link part" else r for r in g]),
    ("unknown code refuses", lambda g: [dict(r, kind="refuse") if r["when"] == "off list" else r for r in g]),
    ("approval not checked", lambda g: [r for r in g if r["when"] != "unapproved"]),
    ("interval checked after the dictionary", lambda g: [dict(r, order="5.5") if r["when"] == "bad bound" else r for r in g]),
]


def test_mutants():
    import csv
    path = os.path.join(HERE, "gate.csv")
    keep = open(path, encoding="utf-8").read()
    try:
        for what, mut in MUTANTS:
            g = mut(D.rows("gate.csv"))
            with open(path, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, list(g[0]), lineterminator="\n")
                w.writeheader()
                w.writerows(g)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                t = run_pair(60, 3)
            check(t["same"] < t["batches"], "mutant caught: %s (first differing batch %d)" % (what, t["same"]))
    finally:
        open(path, "w", encoding="utf-8").write(keep)


def test_fact_guarantees():
    """std-R10: every fact column in facts.csv declares its guarantees, checked on generated data."""
    import unittest
    import test_fact_guarantees as tfg
    suite = unittest.defaultTestLoader.loadTestsFromModule(tfg)
    res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    check(res.wasSuccessful() and res.testsRun >= 6,
          "facts.csv guarantees verified on generated data and planted mutants (%d tests, %d failures, %d errors)"
          % (res.testsRun, len(res.failures), len(res.errors)))


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    for t in (test_chain_is_the_table, test_fact_guarantees, test_dictionary_coverage, lambda: test_same_as_kernel(n), test_rungs_agree,
              test_a_changed_row_changes_every_rung, test_k2_cases, test_subname_after_prefix, test_person_approved_store,
              test_c91_fresh_overlapping_and_origin, test_mutants):
        print(getattr(t, "__name__", "test_same_as_kernel"))
        t()
    print("%d checks, %d failed" % tuple(CHECKS))
    sys.exit(1 if CHECKS[1] or not CHECKS[0] else 0)
