# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness tests for derpybase_mini (v0.3.5). Plain Python, no test framework: run `python3 test_derpybase_mini.py`.

Each check is paired with a known-bad input it must reject, or with a positive control it must accept (spec 13.3:
a check that can't fail is decoration). Where a gate guards an action, the gate is forced to fail once to confirm the
guarded action doesn't happen (spec 8.5, witness 4). The runner fails if it discovers no checks, or if any test
records none. Labels say what is checked and no more; the README's mutation table says which checks can fail.
"""
import datetime
import inspect
import os
import sqlite3
import sys
import tempfile
import derpybase_mini as db

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))


def refused(fn, *args, **kw):
    """Run fn; return the Refusal's text if it refused, else None."""
    try:
        fn(*args, **kw)
    except db.Refusal as e:
        return str(e)
    return None


def outcome(fn, *args, **kw):
    """Run fn; return the Refusal's text, "error: <repr>" for any other exception, or None. A check on this text fails
    on the assertion path when a break turns a refusal into a crash (audit 3, CW-P2-8: crash-only kills)."""
    try:
        fn(*args, **kw)
    except db.Refusal as e:
        return str(e)
    except Exception as e:   # noqa: BLE001 - reported to the check, never swallowed
        return "error: %r" % (e,)
    return None


def row(source_row, entity, attr, value, source="crm", origin="observed", vf=None, vt=None):
    return {"source_row": source_row, "entity": entity, "attr": attr, "value": value, "source": source, "origin": origin,
            "valid_from": vf, "valid_to": vt}


def dictionary_batch(conn, batch="dict-1", at="2026-01-01T00:00Z", origin="supplied", extra=()):
    rows = [
        ("t1", "term:customer_name", "meaning", "the customer's trading name"), ("t2", "term:customer_name", "type", "text"),
        ("t3", "term:last_order", "meaning", "date of the customer's most recent order"), ("t4", "term:last_order", "type", "date"),
        ("t5", "term:contract_end", "meaning", "last day of the customer's current contract"), ("t6", "term:contract_end", "type", "date"),
        ("t7", "term:contract_end", "blank_meaning", "no recorded contract"),
        ("t8", "term:status", "meaning", "account status"), ("t9", "term:status", "type", "code"),
        ("t10", "term:status", "allowed", "OPEN|CLOSED"),
        ("t11", "term:amount", "meaning", "order amount before tax"), ("t12", "term:amount", "type", "decimal"),
        ("t13", "term:amount", "unit", "USD"),
    ] + list(extra)
    db.stage(conn, batch, [row(s, e, a, v, "steward", origin) for (s, e, a, v) in rows])
    return db.admit(conn, batch, at)


def fresh():
    conn = db.connect()
    dictionary_batch(conn)
    return conn


def store_count(conn):
    return conn.execute("SELECT COUNT(*) FROM store").fetchone()[0]


def snapshot(conn):
    """Everything an admission unit may write, except receipts (a refusal's receipt is meant to survive)."""
    return tuple(conn.execute("SELECT * FROM %s ORDER BY 1, 2" % t).fetchall()
                 for t in ("store", "holds", "outcomes", "admitted_batches", "decisions"))


# 1. C1/C3/C7: an undefined attribute refuses the whole unit; nothing the unit would have written remains.
def test_undefined_attribute_refuses_whole_unit():
    conn = fresh()
    before = snapshot(conn)
    db.stage(conn, "b1", [row("r1", "cust:aster", "customer_name", "Aster Bakery"),
                          row("r2", "cust:aster", "status", "SUSPENDED"),          # would have been held
                          row("r3", "cust:aster", "shoe_size", "9")])
    err = refused(db.admit, conn, "b1", "2026-02-01T00:00Z")
    check("undefined attribute refuses the unit", err and "shoe_size" in err, str(err))
    check("refusal leaves store, holds, outcomes, batch marker and decisions unchanged", snapshot(conn) == before)
    db.stage(conn, "b1-ok", [row("r1", "cust:aster", "customer_name", "Aster Bakery")])
    check("positive control: the same good row alone is admitted", db.admit(conn, "b1-ok", "2026-02-01T00:00Z")["admitted"] == 1)


# 2. Types: malformed values refuse; the dictionary refuses unsupported types; a term needs a meaning AND a type.
def test_types():
    conn = fresh()
    db.stage(conn, "b2", [row("r1", "cust:aster", "last_order", "June-ish")])
    check("a malformed date refuses", refused(db.admit, conn, "b2", "2026-02-01T00:01Z"))
    db.stage(conn, "b2b", [row("r1", "cust:aster", "amount", "$1,20.00")])
    check("a malformed decimal refuses", refused(db.admit, conn, "b2b", "2026-02-01T00:02Z"))
    db.stage(conn, "b2c", [row("r1", "cust:aster", "last_order", "2026-06-12")])
    check("positive control: a well-formed date is admitted", db.admit(conn, "b2c", "2026-02-01T00:03Z")["admitted"] == 1)
    db.stage(conn, "b2e", [row("r1", "cust:birch", "last_order", "2026-02-31")])
    check("a date that isn't on the calendar refuses (31 February)", refused(db.admit, conn, "b2e", "2026-02-01T00:04Z"))
    db.stage(conn, "b2g", [row("r1", "cust:birch", "last_order", "\uff12\uff10\uff12\uff16-02-28")])
    check("a date in non-ASCII digits refuses", refused(db.admit, conn, "b2g", "2026-02-01T00:05Z"))
    db.stage(conn, "b2h", [row("r1", "cust:birch", "status", "OPEN", vf="2026-02-31", vt="banana")])
    check("a valid interval that isn't a calendar date refuses", refused(db.admit, conn, "b2h", "2026-02-01T00:06Z"))
    db.stage(conn, "b2i", [row("r1", "cust:birch", "status", "OPEN", vf="2026-02-31"),
                           row("r1", "cust:birch", "customer_name", "Birch", vf="2026-02-31")])
    err = refused(db.admit, conn, "b2i", "2026-02-01T00:07Z") or ""
    check("a bad interval on a row with two attributes gives one reason, naming an attribute",
          err.count("valid interval") == 1 and ("'status'" in err or "'customer_name'" in err), err)
    db.stage(conn, "b2f", [row("r1", "cust:birch", "last_order", "2024-02-29")])
    check("positive control: a leap day is admitted", db.admit(conn, "b2f", "2026-02-01T00:08Z")["admitted"] == 1)
    # numbers: one optional minus and ASCII digits (isdigit() took "---42" and "\u00b2", and int("\u00b2") fails)
    db.stage(conn, "d-qty", [row("t1", "term:qty", "meaning", "units ordered", "steward", "supplied"),
                             row("t2", "term:qty", "type", "integer", "steward", "supplied")])
    db.admit(conn, "d-qty", "2026-02-01T00:09Z")
    for i, (attr, bad) in enumerate((("qty", "---42"), ("qty", "\u00b2"), ("qty", "\u0663"), ("qty", "4-2"),
                                     ("amount", "---3.14"), ("amount", ".-14"), ("amount", "\u00b2.5"), ("amount", "1.2.3"))):
        db.stage(conn, "bn%d" % i, [row("r1", "cust:fig", attr, bad)])
        check("a malformed %s %r refuses" % (attr, bad), refused(db.admit, conn, "bn%d" % i, "2026-02-01T00:10Z"))
    db.stage(conn, "bn-ok", [row("r1", "cust:fig", "qty", "-42"), row("r2", "cust:fig", "amount", "-.5"),
                             row("r3", "cust:gum", "amount", "3."), row("r4", "cust:gum", "qty", "0")])
    check("positive control: -42, -.5, 3. and 0 are admitted", db.admit(conn, "bn-ok", "2026-02-01T00:11Z")["admitted"] == 4)
    db.stage(conn, "d-bad", [row("t1", "term:weight", "meaning", "parcel weight", "steward", "supplied"),
                             row("t2", "term:weight", "type", "kilograms", "steward", "supplied")])
    err = refused(db.admit, conn, "d-bad", "2026-02-01T00:12Z")
    check("a dictionary row naming an unsupported type is refused", err and "supported type" in err, str(err))
    db.stage(conn, "d-half", [row("t1", "term:colour", "meaning", "brand colour", "steward", "supplied")])
    db.admit(conn, "d-half", "2026-02-01T00:13Z")
    db.stage(conn, "b2d", [row("r1", "cust:aster", "colour", "teal")])
    err = refused(db.admit, conn, "b2d", "2026-02-02T00:00Z")
    check("a term with a meaning but no type can't admit values", err and "meaning and type" in err, str(err))


# 3. Blanks: a blank with a declared meaning is admitted; a blank without one is held with its evidence.
def test_blanks():
    conn = fresh()
    db.stage(conn, "b3", [row("r1", "cust:cobalt", "contract_end", ""),
                          row("r2", "cust:cobalt", "last_order", " ", "billing", "observed", "2026-01-01", "2026-12-31")])
    res = db.admit(conn, "b3", "2026-02-01T00:00Z")
    check("declared blank admitted, undeclared blank held", res == {"run_id": "run:b3", "admitted": 1, "held": 1}, str(res))
    hold = conn.execute("SELECT code, source, origin, valid_from, valid_to FROM holds WHERE attr='last_order'").fetchone()
    check("the hold names its code and keeps source, origin and interval",
          hold == ("HOLD-BLANK", "billing", "observed", "2026-01-01", "2026-12-31"), str(hold))


# 4. Unknown codes are held; a recorded decision plus a gated domain change releases only holds whose own row is admitted.
def test_unknown_code_hold_and_release():
    conn = fresh()
    db.stage(conn, "b4", [row("r1", "cust:aster", "status", "SUSPENDED", "crm", "observed", "2026-01-01", "2026-06-30"),
                          row("r2", "cust:birch", "status", "OPEN"),
                          row("r3", "cust:cobalt", "status", "FROZEN", "billing")])
    res = db.admit(conn, "b4", "2026-02-01T00:00Z")
    check("unknown codes held, known code admitted", res["admitted"] == 1 and res["held"] == 2, str(res))
    db.stage(conn, "dict-2", [row("t10b", "term:status", "allowed", "OPEN|CLOSED|SUSPENDED", "owner", "supplied")])
    db.admit(conn, "dict-2", "2026-02-01T12:00Z")

    def released_count():
        return conn.execute("SELECT COUNT(*) FROM holds WHERE released_by IS NOT NULL").fetchone()[0]
    err = outcome(db.retry_holds, conn, "retry-0", "2026-02-02T00:00Z", "D-1")
    check("a retry citing an unrecorded decision is refused", err and "not recorded" in err, str(err))
    check("...and releases nothing", released_count() == 0)
    db.decide(conn, "D-0", "term:amount", "allow negative amounts", "finance confirmed refunds", "owner", "2026-02-02T00:00Z", effect="release")
    err = refused(db.retry_holds, conn, "retry-0b", "2026-02-02T00:00Z", "D-0")
    check("a recorded decision about an unrelated term covers no holds and is refused", err and "covers no open holds" in err, str(err))
    check("...and releases zero", released_count() == 0)
    db.decide(conn, "D-00", "status domain", "add SUSPENDED", "vague subject", "owner", "2026-02-02T00:00Z", effect="release")
    err = refused(db.retry_holds, conn, "retry-0c", "2026-02-02T00:00Z", "D-00")
    check("a decision whose subject names no hold scope is refused", err and "names no hold scope" in err, str(err))
    db.decide(conn, "D-1", "term:status", "add SUSPENDED", "the account team confirmed the code", "owner", "2026-02-02T00:00Z", effect="release")
    db.stage(conn, "b4b", [row("r1", "cust:dune", "status", "PAUSED")])
    db.admit(conn, "b4b", "2026-02-05T00:00Z")   # held after D-1 was decided, so D-1 can't cover it
    res = db.retry_holds(conn, "retry-1", "2026-02-06T00:00Z", "D-1")
    check("only the hold whose code is now allowed is released", res["released"] == 1, str(res))
    paused = conn.execute("SELECT released_by, carried_to FROM holds WHERE value='PAUSED'").fetchall()
    check("a hold created after the decision is not retried by it", paused == [(None, None)], str(paused))
    rel = conn.execute("SELECT released_by FROM holds WHERE value='SUSPENDED' AND batch_id='b4'").fetchone()[0]
    check("the released hold references the decision", rel == "D-1", str(rel))
    stored = conn.execute("SELECT source, origin, valid_from, valid_to FROM current WHERE entity='cust:aster' AND attr='status'").fetchone()
    check("the released value keeps its original source, origin and interval",
          stored == ("crm", "observed", "2026-01-01", "2026-06-30"), str(stored))
    frozen = conn.execute("SELECT released_by, carried_to FROM holds WHERE value='FROZEN' AND batch_id='b4'").fetchone()
    check("a still-unknown code is not released; its hold is carried to the new one", frozen[0] is None and frozen[1], str(frozen))
    open_frozen = conn.execute("SELECT COUNT(*) FROM holds WHERE value='FROZEN' AND released_by IS NULL AND carried_to IS NULL").fetchone()[0]
    check("exactly one open hold remains for the still-unknown code", open_frozen == 1, str(open_frozen))
    src = conn.execute("SELECT source FROM holds WHERE value='FROZEN' AND carried_to IS NULL").fetchone()[0]
    check("the carried hold keeps its original source", src == "billing", str(src))


# 5. C6 replace and archive: a new value, or the same value with a changed interval, supersedes; a repeat doesn't.
def test_replace_and_archive():
    conn = fresh()
    db.stage(conn, "b5", [row("r1", "cust:dune", "contract_end", "2026-12-31")])
    db.admit(conn, "b5", "2026-03-01T00:00Z")
    db.stage(conn, "b6", [row("r1", "cust:dune", "contract_end", "2026-03-31")])
    db.admit(conn, "b6", "2026-06-01T00:00Z")
    rows = conn.execute("SELECT value, superseded_at FROM store WHERE entity='cust:dune' ORDER BY stmt_id").fetchall()
    check("the old value is kept and marked superseded", rows == [("2026-12-31", "2026-06-01T00:00Z"), ("2026-03-31", None)], str(rows))
    april = [r for r in db.as_of(conn, "2026-04-01T00:00Z") if r[0] == "cust:dune"]
    july = [r for r in db.as_of(conn, "2026-07-01T00:00Z") if r[0] == "cust:dune"]
    check("recorded time: as of April we believed 2026-12-31", april and april[0][2] == "2026-12-31", str(april))
    check("recorded time: as of July we believe 2026-03-31", july and july[0][2] == "2026-03-31", str(july))
    db.stage(conn, "b6r", [row("r1", "cust:dune", "contract_end", "2026-03-31")])
    db.admit(conn, "b6r", "2026-06-02T00:00Z")
    check("an identical restatement in a new batch adds no version", store_count(conn) == 13 + 2, str(store_count(conn)))
    db.stage(conn, "b7", [row("r1", "cust:fir", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "b7", "2026-06-03T00:00Z")
    db.stage(conn, "b8", [row("r1", "cust:fir", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-04-30")])
    db.admit(conn, "b8", "2026-07-01T00:00Z")
    fir = conn.execute("SELECT valid_to, superseded_at FROM store WHERE entity='cust:fir' ORDER BY stmt_id").fetchall()
    check("the same value with a changed valid_to supersedes", fir == [("2026-12-31", "2026-07-01T00:00Z"), ("2026-04-30", None)], str(fir))


# 6. Two clocks: what we knew at recorded time T about valid date D.
def test_two_clocks():
    conn = fresh()
    db.stage(conn, "c1", [row("r1", "cust:fir", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "c1", "2026-01-15T00:00Z")
    db.stage(conn, "c2", [row("r1", "cust:fir", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-04-30"),
                          row("r2", "cust:fir", "status", "CLOSED", "crm", "observed", "2026-05-01", None)])
    db.admit(conn, "c2", "2026-06-01T00:00Z")

    def status(recorded, valid):
        return [r[2] for r in db.believed(conn, recorded, valid) if r[0] == "cust:fir"]
    check("known in March, about 15 June: OPEN", status("2026-03-01T00:00Z", "2026-06-15") == ["OPEN"], str(status("2026-03-01T00:00Z", "2026-06-15")))
    check("known in July, about 15 June: CLOSED", status("2026-07-01T00:00Z", "2026-06-15") == ["CLOSED"], str(status("2026-07-01T00:00Z", "2026-06-15")))
    check("known in July, about 15 February: OPEN", status("2026-07-01T00:00Z", "2026-02-15") == ["OPEN"], str(status("2026-07-01T00:00Z", "2026-02-15")))
    allrows = [r for r in db.as_of(conn, "2026-07-01T00:00Z") if r[0] == "cust:fir"]
    check("witness: without the valid date, July holds two rows (so the valid-time filter does work)", len(allrows) == 2, str(allrows))


# 7. Conflicting sources in one batch: both held, no winner by arrival order; agreeing sources make one version.
def test_conflicts_and_corroboration():
    conn = fresh()
    db.stage(conn, "b7", [row("r1", "cust:elm", "last_order", "2026-04-15", "crm"), row("r2", "cust:elm", "last_order", "2026-04-16", "billing")])
    res = db.admit(conn, "b7", "2026-02-01T00:00Z")
    check("both conflicting rows held, neither admitted", res["held"] == 2 and res["admitted"] == 0, str(res))
    db.stage(conn, "b7b", [row("r1", "cust:elm", "last_order", "2026-04-15", "crm"), row("r2", "cust:elm", "last_order", "2026-04-15", "billing")])
    res = db.admit(conn, "b7b", "2026-02-02T00:00Z")
    versions = conn.execute("SELECT COUNT(*) FROM store WHERE entity='cust:elm'").fetchone()[0]
    outs = conn.execute("SELECT outcome FROM outcomes WHERE batch_id='b7b' ORDER BY source_row").fetchall()
    check("positive control: agreeing sources make one version", res["admitted"] == 1 and versions == 1, str((res, versions)))
    check("the second source is recorded as corroboration", sorted(outs) == [("admitted",), ("corroborated",)], str(outs))
    ev = conn.execute("SELECT outcome, source, value FROM outcomes WHERE batch_id='b7b' ORDER BY outcome").fetchall()
    check("both sources stay readable in the outcomes, with their own evidence",
          ev == [("admitted", "billing", "2026-04-15"), ("corroborated", "crm", "2026-04-15")], str(ev))
    # Corroboration is scoped to one admission unit, not to a shared run label.
    db.stage(conn, "s1", [row("r1", "cust:fir", "last_order", "2026-05-01", "crm")])
    db.admit(conn, "s1", "2026-03-01T00:00Z", run_id="run:shared")
    db.stage(conn, "s2", [row("r1", "cust:fir", "last_order", "2026-05-01", "billing")])
    db.admit(conn, "s2", "2026-03-02T00:00Z", run_id="run:shared")
    o = conn.execute("SELECT outcome FROM outcomes WHERE batch_id='s2'").fetchone()[0]
    check("an agreeing source in a different batch with the same run label is a new version, not corroboration", o == "admitted", o)
    # Input order never decides which source is stored; corroboration never lends approval.
    stored = []
    for order in ((("r1", "ai-draft", "inferred"), ("r2", "crm", "observed")), (("r1", "crm", "observed"), ("r2", "ai-draft", "inferred"))):
        c2 = fresh()
        db.stage(c2, "ord", [row(s, "cust:gale", "customer_name", "Gale Books", src, org) for (s, src, org) in order])
        db.admit(c2, "ord", "2026-02-01T00:00Z")
        stored.append(c2.execute("SELECT source, approval, approved_by FROM current WHERE entity='cust:gale'").fetchone()
                      + c2.execute("SELECT origin FROM outcomes WHERE batch_id='ord' AND outcome='corroborated'").fetchone())
    want = ("crm", "approved", db.DEFAULT_POLICY["name"], "inferred")
    check("either input order stores the policy-approved source; the inferred one corroborates", stored == [want, want], str(stored))
    c3 = fresh()
    db.stage(c3, "inf", [row("r1", "cust:hazel", "customer_name", "Hazel Co", "ai-draft", "inferred"),
                         row("r2", "cust:hazel", "customer_name", "Hazel Co", "ai-draft-2", "inferred")])
    db.admit(c3, "inf", "2026-02-01T00:00Z")
    h = c3.execute("SELECT approval FROM current WHERE entity='cust:hazel'").fetchone()[0]
    check("two agreeing proposed sources stay proposed (corroboration grants no approval)", h == "proposed", h)
    # A prior approved value restated unchanged in a new batch keeps winning; a weaker agreeing source in that same
    # batch is evidence, not a replacement (Codex 927.3). Both input orders.
    kept = []
    for order in ((("r1", "crm", "observed"), ("r2", "ai-draft", "inferred")), (("r1", "ai-draft", "inferred"), ("r2", "crm", "observed"))):
        c4 = fresh()
        db.stage(c4, "p1", [row("r1", "cust:ivy", "customer_name", "Ivy Ltd", "crm", "observed")])
        db.admit(c4, "p1", "2026-02-01T00:00Z")
        first = c4.execute("SELECT stmt_id FROM current WHERE entity='cust:ivy'").fetchone()[0]
        db.stage(c4, "p2", [row(s, "cust:ivy", "customer_name", "Ivy Ltd", src, org) for (s, src, org) in order])
        db.admit(c4, "p2", "2026-03-01T00:00Z")
        cur = c4.execute("SELECT stmt_id, source, approval FROM current WHERE entity='cust:ivy'").fetchone()
        outs = sorted(c4.execute("SELECT outcome, source FROM outcomes WHERE batch_id='p2'").fetchall())
        kept.append((cur == (first, "crm", "approved"), outs))
    want = (True, [("corroborated", "ai-draft"), ("unchanged", "crm")])
    check("a restated approved value keeps winning; the weaker agreeing source in the same batch corroborates",
          kept == [want, want], str(kept))


# 8. Origin and approval: the default policy leaves inferred rows proposed; approved_by names the policy or decision.
def test_origin_and_approval():
    conn = fresh()
    db.stage(conn, "b8", [row("r1", "cust:aster", "customer_name", "Aster Bakery Ltd", "ai-draft", "inferred"),
                          row("r2", "cust:birch", "customer_name", "Birch & Co", "crm", "observed")])
    db.admit(conn, "b8", "2026-02-01T00:00Z")
    a = conn.execute("SELECT approval, origin, approved_by FROM current WHERE entity='cust:aster'").fetchone()
    b = conn.execute("SELECT approval, approved_by FROM current WHERE entity='cust:birch'").fetchone()
    check("default policy: an inferred value stays proposed", a == ("proposed", "inferred", None), str(a))
    check("default policy: an observed value is approved, naming the policy", b == ("approved", db.DEFAULT_POLICY["name"]), str(b))
    check("an approved-only spin-off refuses proposed values", refused(db.values, conn, require_approved=True))
    db.approve(conn, "cust:aster", "owner", "D-2", "2026-02-03T00:00Z")
    a2 = conn.execute("SELECT approval, approved_by FROM current WHERE entity='cust:aster'").fetchone()
    check("after approve(), the row is approved by the decision", a2 == ("approved", "D-2"), str(a2))
    check("the decision is recorded", conn.execute("SELECT 1 FROM decisions WHERE decision_id='D-2'").fetchone())
    check("after approval the spin-off renders", len(db.values(conn, require_approved=True)) == 2)
    check("the proposed row stays in history", conn.execute("SELECT COUNT(*) FROM store WHERE entity='cust:aster'").fetchone()[0] == 2)
    db.stage(conn, "b9", [{"source_row": "r1", "entity": "cust:cobalt", "attr": "customer_name", "value": "Cobalt", "source": "legacy sheet"}])
    db.admit(conn, "b9", "2026-02-03T00:01Z")
    check("a missing origin is labelled 'origin not recorded'",
          conn.execute("SELECT origin FROM current WHERE entity='cust:cobalt'").fetchone()[0] == "origin not recorded")
    loose = {"name": "trusted-drafts-v1", "auto_approve": ("observed", "supplied", "inferred")}
    db.stage(conn, "b10", [row("r1", "cust:dune", "customer_name", "Dune Outfitters", "ai-draft", "inferred")])
    db.admit(conn, "b10", "2026-02-04T00:00Z", policy=loose)
    d = conn.execute("SELECT approval, approved_by FROM current WHERE entity='cust:dune'").fetchone()
    check("a named policy that approves inferred rows says so in approved_by", d == ("approved", "trusted-drafts-v1"), str(d))


# 9. approve() is one atomic unit: forced failure part-way, a reused decision ID, and nothing proposed all change nothing.
def test_approve_is_atomic():
    conn = fresh()
    db.stage(conn, "b11", [row("r1", "cust:aster", "customer_name", "Aster Bakery", "ai-draft", "inferred"),
                           row("r2", "cust:aster", "last_order", "2026-06-12", "ai-draft", "inferred")])
    db.admit(conn, "b11", "2026-02-01T00:00Z")
    before = snapshot(conn)
    conn.execute("CREATE TEMP TRIGGER boom BEFORE INSERT ON store WHEN NEW.came_from='D-9' AND NEW.attr='last_order'"
                 " BEGIN SELECT RAISE(ABORT, 'forced failure'); END")
    try:
        db.approve(conn, "cust:aster", "owner", "D-9", "2026-02-03T00:00Z")
        check("forced failure part-way through approve() raises", False)
    except Exception:
        check("forced failure part-way through approve() raises", True)
    conn.execute("DROP TRIGGER boom")
    check("...and leaves no decision and no approved copy behind", snapshot(conn) == before)
    db.approve(conn, "cust:aster", "owner", "D-3", "2026-02-03T00:00Z", attr="customer_name")
    before = snapshot(conn)
    err = refused(db.approve, conn, "cust:aster", "owner", "D-3", "2026-02-04T00:00Z", attr="last_order")
    check("a reused decision ID is refused, changing nothing", err and "already exists" in err and snapshot(conn) == before, str(err))
    err = refused(db.approve, conn, "cust:aster", "owner", "D-4", "2026-02-04T00:00Z", attr="customer_name")
    check("approving with nothing proposed is refused, recording no decision",
          err and "nothing proposed" in err and snapshot(conn) == before, str(err))
    db.approve(conn, "cust:aster", "owner", "D-5", "2026-02-04T00:00Z", attr="last_order")
    check("positive control: a fresh decision approves the remaining row",
          conn.execute("SELECT approved_by FROM current WHERE entity='cust:aster' AND attr='last_order'").fetchone()[0] == "D-5")


# 10. C3: an unapproved term can't admit data. C8: one key can't take a second meaning; a new key can.
def test_dictionary_gate_and_one_meaning():
    conn = db.connect()
    dictionary_batch(conn, origin="inferred")
    db.stage(conn, "b10", [row("r1", "cust:aster", "customer_name", "Aster Bakery")])
    err = refused(db.admit, conn, "b10", "2026-02-01T00:00Z")
    check("data under a proposed term is refused", err and "proposed" in err, str(err))
    conn2 = fresh()
    meaning = "date of the customer's most recent shipment"
    db.stage(conn2, "dict-x", [row("t1x", "term:last_order", "meaning", meaning, "ops", "supplied")])
    err = refused(db.admit, conn2, "dict-x", "2026-02-01T00:00Z")
    check("a second meaning under one key is refused (C8)", err and "C8" in err, str(err))
    db.stage(conn2, "dict-y", [row("t1y", "term:last_shipment", "meaning", meaning, "ops", "supplied"),
                               row("t2y", "term:last_shipment", "type", "date", "ops", "supplied")])
    db.admit(conn2, "dict-y", "2026-02-01T00:00Z")
    check("positive control: the same meaning under a new key is admitted",
          conn2.execute("SELECT meaning FROM dictionary WHERE attr='last_shipment'").fetchone()[0] == meaning)


# 11. Batch identity: an identical retry is a no-op with its own receipt; changed input or policy is refused.
def test_batch_identity():
    conn = fresh()
    db.stage(conn, "b11", [row("r1", "cust:aster", "customer_name", "Aster Bakery")])
    db.admit(conn, "b11", "2026-02-01T00:00Z")
    before = snapshot(conn)
    res = db.admit(conn, "b11", "2026-02-01T00:00Z")
    check("an identical retry writes nothing", snapshot(conn) == before and res["admitted"] == 0, str(res))
    attempts = conn.execute("SELECT COUNT(DISTINCT attempt) FROM receipts WHERE run_id='run:b11'").fetchone()[0]
    check("...and leaves its own receipt as attempt 2, keeping attempt 1", attempts == 2, str(attempts))
    reordered = {"name": db.DEFAULT_POLICY["name"], "auto_approve": tuple(reversed(db.DEFAULT_POLICY["auto_approve"]))}
    try:
        res = db.admit(conn, "b11", "2026-02-01T00:00Z", policy=reordered)
    except db.Refusal as e:
        res = {"refused": str(e)}
    check("the same policy listed in a different order is still an identical retry", res.get("note", "").startswith("already"), str(res))
    other = {"name": "trusted-drafts-v1", "auto_approve": ("observed", "supplied", "inferred")}
    err = refused(db.admit, conn, "b11", "2026-02-01T00:00Z", policy=other)
    check("the same batch under a different policy is refused", err and "different input or policy" in err, str(err))
    err = refused(db.stage, conn, "b11", [row("r1", "cust:aster", "customer_name", "Aster Bakery PLC")])
    check("staging different content under an existing key is refused", err and "different content" in err, str(err))
    err = refused(db.stage, conn, "b11", [row("r2", "cust:aster", "last_order", "2026-06-12")])
    check("the same batch with an added row is refused (at staging, since review lenses R1 finding 7)",
          err and "already admitted" in err and snapshot(conn) == before, str(err))
    err = refused(db.admit, conn, "empty", "2026-02-01T00:01Z")
    check("an empty batch is refused", err and "no rows" in err, str(err))
    check("...and still leaves a receipt", db.receipts(conn, "run:empty"))


# 12. C5: relationships are rows with a rule and approval; why() returns them.
def test_relationships():
    conn = fresh()
    db.stage(conn, "b12", [row("e1", "edge:1", "from", "claim:9", "rule run 4", "inferred"),
                           row("e2", "edge:1", "kind", "part_of_event", "rule run 4", "inferred"),
                           row("e3", "edge:1", "to", "event:stay-7", "rule run 4", "inferred"),
                           row("e4", "edge:1", "rule", "R-EVENT-INTERIM v1", "rule run 4", "inferred")])
    db.admit(conn, "b12", "2026-02-01T00:00Z")
    rows = db.why(conn, "claim:9")
    check("why() returns the edge with its rule, still proposed",
          rows == [("edge:1", "claim:9", "part_of_event", "event:stay-7", "R-EVENT-INTERIM v1", "proposed", "inferred")], str(rows))


# 13. Receipts: a refusal keeps its receipt; a success receipt is part of the unit (forced receipt failure rolls back).
def test_receipts():
    conn = fresh()
    db.stage(conn, "b13", [row("r1", "cust:x", "nope", "1")])
    refused(db.admit, conn, "b13", "2026-02-01T00:00Z")
    steps = db.receipts(conn, "run:b13")
    names = [s[1] for s in steps]
    check("a refused run keeps receipts ending in the refusal", names and names[-1] == "refuse admission unit", str(names))
    before = snapshot(conn)
    real, calls = db._receipts, []

    def failing(conn_, run_id, steps_):
        calls.append(run_id)
        if len(calls) == 1:
            raise RuntimeError("forced receipt failure")
        return real(conn_, run_id, steps_)
    db._receipts = failing
    try:
        db.stage(conn, "b14", [row("r1", "cust:aster", "customer_name", "Aster Bakery")])
        try:
            db.admit(conn, "b14", "2026-02-01T00:00Z")
            check("a failed success receipt fails the admission", False)
        except RuntimeError:
            check("a failed success receipt fails the admission", True)
    finally:
        db._receipts = real
    check("...and nothing from that unit remains", snapshot(conn) == before)
    names = [s[1] for s in db.receipts(conn, "run:b14")]
    check("...and the surviving receipt is a refusal with no commit step (Codex 927.1)",
          names and names[-1] == "refuse admission unit" and "commit admission unit" not in names, str(names))


# 15. A retry's releases and carries are part of its unit: a forced failure there rolls everything back, and the
#     receipt ends as a failure with no commit step. A success receipt shows the finalize step before the commit.
def test_retry_finalize_is_atomic():
    conn = fresh()
    db.stage(conn, "h1", [row("r1", "cust:aster", "status", "SUSPENDED"), row("r2", "cust:cobalt", "status", "FROZEN")])
    db.admit(conn, "h1", "2026-02-01T00:00Z")
    db.stage(conn, "dict-2", [row("t10b", "term:status", "allowed", "OPEN|CLOSED|SUSPENDED", "owner", "supplied")])
    db.admit(conn, "dict-2", "2026-02-01T06:00Z")
    db.decide(conn, "D-7", "term:status", "add SUSPENDED", "confirmed", "owner", "2026-02-02T00:00Z", effect="release")
    before = snapshot(conn)
    conn.execute("CREATE TEMP TRIGGER boom BEFORE UPDATE ON holds BEGIN SELECT RAISE(ABORT, 'forced finalize failure'); END")
    try:
        db.retry_holds(conn, "retry-x", "2026-02-03T00:00Z", "D-7")
        check("a forced failure while releasing holds fails the retry", False)
    except Exception:
        check("a forced failure while releasing holds fails the retry", True)
    conn.execute("DROP TRIGGER boom")
    check("...and leaves store, holds, outcomes, batch markers and decisions as they were", snapshot(conn) == before)
    names = [(s[1], s[3]) for s in db.receipts(conn, "run:retry-x")]
    check("...and its receipt ends as a refusal, with the finalize step failed and no commit step",
          names and names[-1][0] == "refuse admission unit" and ("finalize", "fail") in names
          and not any(n == "commit admission unit" for n, _ in names), str(names))
    err = refused(db.retry_holds, conn, "retry-early", "2026-02-01T12:00Z", "D-7")
    check("a retry recorded earlier than its approving decision is refused before staging (Codex 927.2)",
          err and "earlier than decision" in err and snapshot(conn) == before
          and not conn.execute("SELECT 1 FROM intake WHERE batch_id='retry-early'").fetchone(), str(err))
    res = db.retry_holds(conn, "retry-y", "2026-02-02T00:00Z", "D-7")   # equal to the decision time
    names = [s[1] for s in db.receipts(conn, "run:retry-y")]
    check("positive control: the same retry, unforced and at the decision's own time, releases one hold and carries one",
          res["released"] == 1 and conn.execute("SELECT COUNT(*) FROM holds WHERE carried_to IS NOT NULL").fetchone()[0] == 1, str(res))
    check("...and its receipt shows finalize before the commit step",
          names[-2:] == ["finalize", "commit admission unit"], str(names))


# 16. A file store survives a restart, and a crash part-way through a unit leaves nothing from that unit.
def test_file_store_survives_restart():
    import os, subprocess, tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "store.sqlite")
        conn = db.connect(path)
        dictionary_batch(conn)
        db.stage(conn, "f1", [row("r1", "cust:aster", "status", "OPEN")])
        db.admit(conn, "f1", "2026-02-01T00:00Z")
        before = snapshot(conn)
        conn.close()
        conn = db.connect(path)
        check("after a restart the file store holds every committed unit", snapshot(conn) == before and store_count(conn) == 14,
              str(store_count(conn)))
        check("...and its receipts", [r[1] for r in db.receipts(conn, "run:f1")][-1] == "commit admission unit", str(db.receipts(conn, "run:f1")))
        conn.close()
        crash = ("import os, sys; sys.path.insert(0, %r); import derpybase_mini as db; c = db.connect(%r);"
                 " db.stage(c, 'f2', [dict(source_row='r1', entity='cust:birch', attr='status', value='CLOSED', source='crm',"
                 " origin='observed')]); db.admit(c, 'f2', '2026-02-02T00:00Z', finalize=lambda c: os._exit(3))"
                 % (os.path.dirname(os.path.abspath(db.__file__)), path))
        code = subprocess.run([sys.executable, "-c", crash]).returncode
        conn = db.connect(path)
        check("the process really died inside the unit", code == 3, str(code))
        check("a crash inside a unit leaves nothing from it, not even a receipt",
              snapshot(conn) == before and not db.receipts(conn, "run:f2"), str(store_count(conn)))
        db.stage(conn, "f3", [row("r1", "cust:birch", "status", "CLOSED")])
        check("positive control: the reopened store admits the next batch", db.admit(conn, "f3", "2026-02-03T00:00Z")["admitted"] == 1)
        conn.close()
        other = os.path.join(tmp, "other.sqlite")
        import sqlite3
        c = sqlite3.connect(other)
        c.execute("CREATE TABLE store (x)")
        c.commit()
        c.close()
        err = outcome(db.connect, other)
        check("a file that isn't a derpybase_mini store is refused", err and "not a derpybase_mini store" in err, str(err))


# 17. Recorded time keeps one UTC shape and never moves backwards, across admissions, approvals and decisions.
def test_recorded_time_moves_forward():
    conn = fresh()
    db.stage(conn, "t1", [row("r1", "cust:aster", "status", "OPEN")])
    db.admit(conn, "t1", "2026-03-01T00:00Z")
    before = snapshot(conn)
    db.stage(conn, "t0", [row("r1", "cust:aster", "status", "CLOSED")])
    err = refused(db.admit, conn, "t0", "2026-02-01T00:00Z")
    check("a backdated admission is refused", err and "earlier than the latest recorded time" in err, str(err))
    check("...and changes nothing", snapshot(conn) == before)
    check("...and keeps its receipt", any(r[1] == "check recorded time" and r[3] == "fail" for r in db.receipts(conn, "run:t0")), str(db.receipts(conn, "run:t0")))
    db.stage(conn, "t2", [row("r1", "cust:aster", "status", "CLOSED")])
    check("positive control: the same recorded time is accepted (an open moment; see 26.5)",
          db.admit(conn, "t2", "2026-03-01T00:00Z")["admitted"] == 1)
    db.stage(conn, "t3", [row("r1", "cust:birch", "customer_name", "Birch", "ai-draft", "inferred")])
    db.admit(conn, "t3", "2026-03-02T00:00Z")
    db.approve(conn, "cust:birch", "owner", "D-T", "2026-06-01T00:00Z")
    db.stage(conn, "t4", [row("r1", "cust:birch", "customer_name", "Birch & Co")])
    err = refused(db.admit, conn, "t4", "2026-04-01T00:00Z")
    check("an admission earlier than an approval is refused too", err and "earlier than the latest recorded time" in err, str(err))
    err = refused(db.decide, conn, "D-OLD", "term:status", "note", "why", "owner", "2026-05-01T00:00Z")
    check("a backdated decision is refused", err and "earlier" in err, str(err))
    for bad, why in (("zzz", "isn't a UTC time"), ("2026-07-01T00:00:30Z", "shape"), ("2026-07-01T00:30+01:00", "isn't a UTC time")):
        db.stage(conn, "t5-" + bad, [row("r1", "cust:elm", "status", "OPEN")])
        err = refused(db.admit, conn, "t5-" + bad, bad)
        check("a recorded time %r is refused (%s)" % (bad, why), err and why in err, str(err))
    check("positive control: a later time in the store's shape is accepted",
          db.admit(conn, "t5-zzz", "2026-07-01T00:00Z")["admitted"] == 1)
    # The right shape isn't enough: an impossible day or minute, once recorded, would sort after every real time
    # and block all later work as "backdated". Each public writer refuses it and changes nothing.
    for bad in ("2026-99-99T99:99Z", "2026-13-01T00:00Z", "2026-02-30T00:00Z", "2026-07-32T00:00Z",
                "2026-07-02T24:00Z", "2026-07-02T12:60Z", "2027-02-29T00:00Z"):
        before = snapshot(conn)
        db.stage(conn, "t6-" + bad, [row("r1", "cust:elm", "status", "CLOSED")])
        err = outcome(db.admit, conn, "t6-" + bad, bad)
        check("an impossible recorded time %s is refused by admit" % bad, err and "isn't a real calendar" in err, str(err))
        check("...and admit changes nothing", snapshot(conn) == before)
    db.stage(conn, "t6-proposed", [row("r1", "cust:fir", "customer_name", "Fir", "ai-draft", "inferred")])
    db.admit(conn, "t6-proposed", "2026-07-01T00:01Z")
    db.decide(conn, "D-RETRY", "term:status", "note", "why", "owner", "2026-07-01T00:01Z", effect="release")
    for name, call in (("decide", lambda at: db.decide(conn, "D-BAD", "term:status", "note", "why", "owner", at)),
                       ("approve", lambda at: db.approve(conn, "cust:fir", "owner", "D-BAD2", at)),
                       ("retry_holds", lambda at: db.retry_holds(conn, "t6-retry", at, "D-RETRY"))):
        before = snapshot(conn)
        err = outcome(call, "2026-99-99T99:99Z")
        check("an impossible recorded time is refused by %s" % name, err and "isn't a real calendar" in err, str(err))
        check("...and %s changes nothing" % name, snapshot(conn) == before)
    sim = db.connect(real_clock=False)   # 2028 is ahead of the real clock: a simulation's store
    dictionary_batch(sim)
    db.stage(sim, "t7", [row("r1", "cust:elm", "status", "CLOSED")])
    check("positive control: a real leap day is accepted", db.admit(sim, "t7", "2028-02-29T23:59Z")["admitted"] == 1)
    secs = db.connect()
    dictionary_batch(secs, at="2026-01-01T00:00:00Z")
    db.stage(secs, "s1", [row("r1", "cust:elm", "status", "OPEN")])
    err = refused(db.admit, secs, "s1", "2026-07-02T12:00:60Z")
    check("an impossible second (:60) is refused in a seconds-shaped store", err and "isn't a real calendar" in err, str(err))
    check("positive control: a real seconds-shaped time is accepted",
          db.admit(secs, "s1", "2026-07-02T12:00:59Z")["admitted"] == 1)


# 18. D1, actual interruption: a worker killed from outside (SIGKILL) at random moments, often inside a unit, leaves
#     a store that passes every durability invariant; durability.py runs the same at length.
def test_killed_process_leaves_a_whole_store():
    import random, tempfile
    import durability as d
    with tempfile.TemporaryDirectory() as tmp:
        stats = d.kill_trials(6, random.randrange(10 ** 6), tmp, max_delay=0.15)
    check("six real kills, every invariant holds after each (I1 to I7)", not stats["failures"], str(stats["failures"][:3]))
    check("...and the kills interrupted real work (a hot journal, or a batch staged but not admitted)",
          stats["hot_journal"] + stats["staged_not_admitted"] > 0, str(stats))
    check("positive control: work committed between the kills", stats["batches_committed"] > 0, str(stats))


# 19. D1, several processes on one file: no writer fails with "database is locked", every unit is whole, and
#     recorded time never moves backwards in the store (the time check and its unit hold one write lock).
def test_concurrent_writers_on_one_file():
    import tempfile
    import durability as d
    with tempfile.TemporaryDirectory() as tmp:
        stats = d.concurrent_writers(3, 8, tmp)
    check("three writers at once: no lock errors, no unexpected refusals, invariants hold; four processes can create one new file at once", not stats["failures"],
          str(stats["failures"][:3]))
    check("positive control: the writers committed work", stats["committed"] + stats["backdated"] == 24 and stats["committed"] > 0 and stats["approved"] + stats["approve_backdated"] == stats["committed"], str(stats))


# 19b. D1, deterministic: while another process holds the write lock on a brand-new file and is creating the schema,
#      connect() waits for it and then reopens the finished store instead of racing it ("database is locked").
def test_new_file_waits_for_the_creator():
    import os, sqlite3, tempfile, threading, time
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "new.sqlite")
        creator = sqlite3.connect(path, isolation_level=None)
        creator.execute("BEGIN IMMEDIATE")
        out = {}

        def second():
            try:
                c = db.connect(path)
                out["version"] = c.execute("PRAGMA user_version").fetchone()[0]
                c.close()
            except Exception as e:   # a lock error here is the failure this test witnesses
                out["error"] = repr(e)
        t = threading.Thread(target=second)
        t.start()
        time.sleep(0.5)   # the second opener is now inside connect(), before the creator commits
        for statement in db.SCHEMA.split(";"):
            if statement.strip():
                creator.execute(statement)
        creator.execute("PRAGMA user_version = %d" % db.STORE_VERSION)
        creator.execute("COMMIT")
        creator.close()
        t.join(30)
    check("a second process opening a new file waits for its creator, then reopens the finished store",
          out.get("version") == db.STORE_VERSION and "error" not in out, str(out))


# 20. Persistence through the command line: an approval made in one process is there in the next; staging is all or
#     nothing; a file store runs with synchronous=FULL.
def test_cli_keeps_approvals_between_runs():
    import os, subprocess, tempfile
    here = os.path.dirname(os.path.abspath(db.__file__))
    with tempfile.TemporaryDirectory() as tmp:
        store = os.path.join(tmp, "my.sqlite")

        def cli(*args):
            return subprocess.run([sys.executable, os.path.join(here, "derpybase_cli.py"), "--store", store] + list(args),
                                  capture_output=True, text=True)
        steps = [cli("stage", "dict-1", os.path.join(here, "examples", "dictionary.csv")), cli("admit", "dict-1", "2026-01-01T00:00Z"),
                 cli("stage", "b1", os.path.join(here, "examples", "customers.csv")), cli("admit", "b1", "2026-01-02T00:00Z")]
        check("the CLI stages and admits the examples", all(r.returncode == 0 for r in steps), str([r.stderr for r in steps]))
        r = cli("show", "--approved")
        check("a spin-off needing approval refuses while a name is proposed (exit 2)", r.returncode == 2 and "proposed" in r.stderr, r.stderr)
        r = cli("approve", "cust:birch", "--by", "owner", "--decision", "D-1", "--at", "2026-01-03T00:00Z")
        check("an approval succeeds in its own process", r.returncode == 0, r.stderr)
        r = cli("show", "--approved")
        check("...and is still there in the next process", r.returncode == 0 and "Birch & Co\tapproved" in r.stdout, r.stdout + r.stderr)
        r = cli("admit", "b2", "2026-01-01T00:00Z")
        check("a refusal exits 2 with its reason", r.returncode == 2 and "REFUSED" in r.stderr, r.stderr)
        conn = db.connect(store)
        check("a file store runs with synchronous=FULL", conn.execute("PRAGMA synchronous").fetchone()[0] == 2)
        bad = [row("r1", "cust:elm", "status", "OPEN"), row("r2", "cust:elm", "status", "CLOSED")]
        db.stage(conn, "s1", bad[:1])
        err = refused(db.stage, conn, "s1", [row("r3", "cust:fir", "status", "OPEN"), dict(bad[0], value="CLOSED")])
        n = conn.execute("SELECT COUNT(*) FROM intake WHERE batch_id='s1'").fetchone()[0]
        check("a stage call refused part-way keeps none of its rows", err and n == 1, "%s, %d rows" % (err, n))
        conn.close()


# 14. The generated wiki: pages for the listed terms plus an index; proposed terms badged.
def test_wiki():
    conn = db.connect()
    dictionary_batch(conn, extra=[("t14", "term:region", "meaning", "shipping region of an order"), ("t15", "term:region", "type", "text")])
    db.stage(conn, "d-prop", [row("t16", "term:discount", "meaning", "discount applied to an order", "ai-draft", "inferred"),
                              row("t17", "term:discount", "type", "decimal", "ai-draft", "inferred")])
    db.admit(conn, "d-prop", "2026-01-02T00:00Z")
    pages = db.wiki_pages(conn)
    check("pages exist for the listed terms plus an index", {"index.md", "region.md", "discount.md"} <= set(pages), str(sorted(pages)))
    check("a proposed term carries a visible badge", "[proposed]" in pages["discount.md"])
    check("an approved term carries none", "[proposed]" not in pages["region.md"])
    check("a declared blank meaning appears on its page", "no recorded contract" in pages["contract_end.md"])


# 22. Blind review run 2 (2026-12-12), findings 1 to 5: authority, proposals, intervals, link dates, type changes.
def test_blind_review_kernel_findings():
    # Finding 1: same value, same valid_from, different valid_to is a disagreement: both held, the AI row can't win.
    conn = fresh()
    db.stage(conn, "f1", [row("r1", "cust:oak", "last_order", "2026-04-15", "crm", "observed", "2026-01-01", "2026-06-01"),
                          row("r2", "cust:oak", "last_order", "2026-04-15", "ai-draft", "inferred", "2026-01-01", "2026-03-01")])
    res = db.admit(conn, "f1", "2026-02-01T00:00Z")
    approved = conn.execute("SELECT COUNT(*) FROM store WHERE entity='cust:oak' AND approval='approved'").fetchone()[0]
    check("finding 1: rows disagreeing only on valid_to are both held", res["held"] == 2 and res["admitted"] == 0, str(res))
    check("finding 1: no approved row was written and then archived by the AI row", approved == 0, str(approved))
    db.stage(conn, "f1b", [row("r1", "cust:oak", "last_order", "2026-04-15", "crm", "observed", "2026-01-01", "2026-06-01"),
                           row("r2", "cust:oak", "last_order", "2026-04-15", "ai-draft", "inferred", "2026-01-01", "2026-06-01")])
    db.admit(conn, "f1b", "2026-02-02T00:00Z")
    cur = conn.execute("SELECT source, approval FROM current WHERE entity='cust:oak'").fetchall()
    check("finding 1, positive control: fully agreeing rows store the approved one", cur == [("crm", "approved")], str(cur))
    # Finding 2: a later proposal waits beside the approved value; approved readers keep it; reject() writes 'rejected'.
    conn = fresh()
    db.stage(conn, "a1", [row("r1", "cust:pine", "customer_name", "Pine Ltd", "crm", "observed")])
    db.admit(conn, "a1", "2026-02-01T00:00Z")
    db.stage(conn, "a2", [row("r1", "cust:pine", "customer_name", "Pine Limited", "ai-draft", "inferred")])
    db.admit(conn, "a2", "2026-02-02T00:00Z")
    cur = conn.execute("SELECT value, approval FROM current WHERE entity='cust:pine' ORDER BY stmt_id").fetchall()
    check("finding 2: the approved value stays current beside the proposal",
          cur == [("Pine Ltd", "approved"), ("Pine Limited", "proposed")], str(cur))
    try:
        vals = db.values(conn, require_approved=True)
    except Exception as e:   # a refused or crashed read fails this check, not the whole test (audit 3, CW-P2-8)
        vals = ["read failed: %r" % (e,)]
    check("finding 2: an approved-only reader still gets the approved value", ("cust:pine", "customer_name", "Pine Ltd",
          "approved", "observed") in vals, str(vals))
    db.reject(conn, "cust:pine", "steward", "D-R1", "2026-02-03T00:00Z")
    cur = conn.execute("SELECT value, approval FROM current WHERE entity='cust:pine'").fetchall()
    rej = conn.execute("SELECT value, approved_by FROM store WHERE entity='cust:pine' AND approval='rejected'").fetchall()
    check("finding 2: reject() leaves the approved value standing", cur == [("Pine Ltd", "approved")], str(cur))
    check("finding 2: the rejection is a row bound to its decision", rej == [("Pine Limited", "D-R1")], str(rej))
    check("finding 2: reject() refuses when nothing is proposed",
          refused(db.reject, conn, "cust:pine", "steward", "D-R2", "2026-02-04T00:00Z"))
    db.stage(conn, "a3", [row("r1", "cust:pine", "customer_name", "Pine Group", "ai-draft", "inferred")])
    db.admit(conn, "a3", "2026-02-05T00:00Z")
    db.approve(conn, "cust:pine", "steward", "D-A1", "2026-02-06T00:00Z")
    cur = conn.execute("SELECT value, approval, approved_by FROM current WHERE entity='cust:pine'").fetchall()
    check("finding 2: approve() replaces the approved value the proposal waited beside",
          cur == [("Pine Group", "approved", "D-A1")], str(cur))
    # Finding 3: one interval contract everywhere: valid_to is the last day the fact holds (spec 18.6, inclusive).
    conn = fresh()
    db.stage(conn, "h1", [row("r1", "cust:yew", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-02-28")])
    db.admit(conn, "h1", "2026-02-01T00:00Z")
    check("finding 3: believed() on valid_to itself still finds the fact (the last day is included)",
          [r for r in db.believed(conn, "2026-02-01T00:00Z", "2026-02-28") if r[0] == "cust:yew"])
    check("finding 3, control: the day after valid_to doesn't",
          not [r for r in db.believed(conn, "2026-02-01T00:00Z", "2026-03-01") if r[0] == "cust:yew"])
    db.stage(conn, "h2", [row("r1", "cust:yew", "amount", "5", "crm", "observed", "2026-03-02", "2026-03-01")])
    res = db.admit(conn, "h2", "2026-02-02T00:00Z")
    code = conn.execute("SELECT code FROM holds WHERE batch_id='h2'").fetchone()
    check("finding 3: a reversed span is held (F-F3), not stored and not refused",
          res["held"] == 1 and res["admitted"] == 0 and code == ("HOLD-REVERSED-SPAN",), str((res, code)))
    db.stage(conn, "h3", [row("r1", "cust:yew", "amount", "5", "crm", "observed", "2026-03-01", "2026-03-01")])
    res = db.admit(conn, "h3", "2026-02-03T00:00Z")
    check("finding 3, control: a one-day span (valid_from = valid_to) is stored", res["admitted"] == 1, str(res))
    # Finding 4: links and dictionary rows pass the same calendar check as data.
    conn = fresh()
    db.stage(conn, "e1", [row("r1", "edge:x", "from", "cust:a", "crm", "observed", "banana")])
    check("finding 4: a link with a non-date valid_from is refused",
          "calendar date" in (refused(db.admit, conn, "e1", "2026-02-01T00:00Z") or ""))
    db.stage(conn, "e2", [row("r1", "term:colour", "meaning", "brand colour", "steward", "supplied", None, "2026-99-99")])
    check("finding 4: a dictionary row with an impossible valid_to is refused",
          "calendar date" in (refused(db.admit, conn, "e2", "2026-02-01T00:00Z") or ""))
    # Finding 5: a type change must fit every stored value.
    conn = fresh()
    db.stage(conn, "v1", [row("r1", "cust:elm", "customer_name", "Elm & Co", "crm", "observed")])
    db.admit(conn, "v1", "2026-02-01T00:00Z")
    db.stage(conn, "v2", [row("t1", "term:customer_name", "type", "integer", "steward", "supplied")])
    check("finding 5: changing a type that stored values don't fit is refused",
          "don't fit" in (refused(db.admit, conn, "v2", "2026-02-02T00:00Z") or ""))
    db.stage(conn, "v3", [row("t1", "term:customer_name", "type", "code", "steward", "supplied")])
    db.admit(conn, "v3", "2026-02-03T00:00Z")
    check("finding 5, positive control: a type every stored value fits is accepted",
          db._term(conn, "customer_name")["type"] == "code")
    # Finding 8 support: engine holds are written inside the unit, and a held-only batch has a receipt.
    conn = fresh()
    h = {"source_row": "x1", "entity": "cust:ash", "attr": "status", "value": "CLOSED", "source": "crm",
         "origin": "observed", "valid_from": None, "valid_to": None, "code": "HOLD-TRANSITION", "reason": "no rule"}
    res = db.admit(conn, "eh1", "2026-02-01T00:00Z", engine_holds=[h])
    check("an engine-held-only batch is one unit with a receipt",
          res["held"] == 1 and db.receipts(conn, "run:eh1")[-1][1] == "commit admission unit", str(res))
    db.stage(conn, "eh2", [row("r1", "cust:ash", "nonsense_attr", "x")])
    refused(db.admit, conn, "eh2", "2026-02-02T00:00Z", engine_holds=[dict(h, source_row="x2")])
    check("a refused unit leaves none of its engine holds", not conn.execute(
        "SELECT 1 FROM holds WHERE batch_id='eh2'").fetchone())


# 23. Store v2: the name type, indexes, and a v1 file store upgraded in place.
def test_store_v2():
    conn = fresh()
    db.stage(conn, "n1", [row("t1", "term:src", "meaning", "a store attribute", "steward", "supplied"),
                          row("t2", "term:src", "type", "name", "steward", "supplied")])
    db.admit(conn, "n1", "2026-02-01T00:00Z")
    db.stage(conn, "n2", [row("r1", "field:x", "src", "amount') OR 1=1 --")])
    check("a 'name' refuses quotes, spaces and comment marks", refused(db.admit, conn, "n2", "2026-02-02T00:00Z"))
    db.stage(conn, "n3", [row("r1", "field:x", "src", "claim.paid_amount")])
    db.admit(conn, "n3", "2026-02-03T00:00Z")
    check("a 'name', positive control: a plain dotted identifier is admitted",
          conn.execute("SELECT value FROM current WHERE entity='field:x'").fetchone()[0] == "claim.paid_amount")
    plan = " ".join(r[3] for r in conn.execute("EXPLAIN QUERY PLAN SELECT stmt_id FROM current WHERE entity='cust:a'"
                                               " AND attr='status' AND valid_from IS NULL"))
    check("the key lookup uses an index, not a scan of the store", "store_key" in plan, plan)
    import os, tempfile
    path = os.path.join(tempfile.mkdtemp(), "v1.db")
    import sqlite3
    old = sqlite3.connect(path)
    v1 = db.SCHEMA.replace("FROM authoritative WHERE entity GLOB 'term:*'", "FROM current WHERE entity GLOB 'term:*'") \
                  .replace("FROM authoritative WHERE entity GLOB 'edge:*'", "FROM current WHERE entity GLOB 'edge:*'")
    v1 = v1[:v1.index("CREATE VIEW authoritative")] + v1[v1.index("CREATE VIEW dictionary"):]
    old.executescript(v1)
    old.execute("PRAGMA user_version = 1")
    old.commit()
    old.close()
    c = db.connect(path)
    check("a v1 file store opens as v2", c.execute("PRAGMA user_version").fetchone()[0] == db.STORE_VERSION)
    check("its upgrade adds the indexes and the authoritative view", c.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE name IN ('store_key', 'authoritative')").fetchone()[0] == 2)


# 24. Hostile hunt (P37, 2026-12-13), each claim reproduced by a second model family before this fix: the CLI's date
#     and approval flags, type refusal inside a conflict, reading clocks, retries into a used batch, type approval,
#     and engine holds in the retry check.
def test_hostile_hunt_findings():
    import os, subprocess, tempfile
    here = os.path.dirname(os.path.abspath(db.__file__))
    with tempfile.TemporaryDirectory() as tmp:
        store = os.path.join(tmp, "h.sqlite")
        conn = db.connect(store)
        dictionary_batch(conn)
        db.stage(conn, "b1", [row("1", "acct:1", "status", "OPEN", vf="2026-02-01", vt="2026-02-28"),
                              row("2", "cust:birch", "customer_name", "Birch & Co", "ai", "inferred")])
        db.admit(conn, "b1", "2026-01-02T00:00Z")
        conn.close()

        def cli(*args):
            return subprocess.run([sys.executable, os.path.join(here, "derpybase_cli.py"), "--store", store,
                                   "--backend", getattr(conn, "backend", "sqlite")] + list(args),
                                  capture_output=True, text=True)
        r = cli("show", "--valid-on", "2026-03-01")
        check("OPENAI-HH-01: --valid-on without --at is a usage refusal, not an expired row (exit 2)",
              r.returncode == 2 and "acct:1" not in r.stdout and "--at" in r.stderr, r.stdout + r.stderr)
        r = cli("show", "--at", "2026-01-02T00:00Z", "--valid-on", "2026-03-01")
        check("...control: with --at, the expired row is left out", r.returncode == 0 and "acct:1" not in r.stdout, r.stdout)
        r = cli("show", "--at", "2026-01-02T00:00Z", "--valid-on", "2026-02-28")
        check("...control: its last valid day still shows it", r.returncode == 0 and "acct:1" in r.stdout, r.stdout)
        r = cli("show", "--approved", "--at", "2026-01-02T00:00Z")
        check("GEMINI-HH-01: --approved holds at a recorded time too: a proposed-only name refuses (exit 2)",
              r.returncode == 2 and "Birch" not in r.stdout and "proposed" in r.stderr, r.stdout + r.stderr)

    # GEMINI-HH-03: a wrong type on a key whose sources disagree refuses the unit; nothing commits around it
    conn = fresh()
    db.stage(conn, "h3", [row("1", "acct:1", "amount", "100"), row("2", "acct:1", "amount", "NOT_A_NUMBER", "erp"),
                          row("3", "acct:2", "amount", "50")])
    before = snapshot(conn)
    err = refused(db.admit, conn, "h3", "2026-01-02T00:00Z")
    check("GEMINI-HH-03: a wrong type inside a conflicted key refuses the whole unit",
          err and "NOT_A_NUMBER" in err and snapshot(conn) == before, str(err))
    db.stage(conn, "h3c", [row("1", "acct:1", "amount", "100"), row("2", "acct:1", "amount", "101", "erp"),
                           row("3", "acct:2", "amount", "50")])
    res = db.admit(conn, "h3c", "2026-01-02T00:00Z")
    check("...control: two well-typed disagreeing values are still held, the unrelated row admitted",
          (res["admitted"], res["held"]) == (1, 2), str(res))

    # GEMINI-HH-04: reading clocks: a seconds time on a minutes store, and impossible times and dates
    conn = fresh()
    db.stage(conn, "h4", [row("1", "cust:oak", "customer_name", "Oak")])
    db.admit(conn, "h4", "2026-01-02T00:00Z")
    names = lambda t: [r[2] for r in db.believed(conn, t) if r[0] == "cust:oak"]
    check("GEMINI-HH-04: a seconds time 30 s after admission still sees it on a minutes store",
          names("2026-01-02T00:00:30Z") == ["Oak"] and [r[2] for r in db.as_of(conn, "2026-01-02T00:00:59Z")
                                                        if r[0] == "cust:oak"] == ["Oak"], str(names("2026-01-02T00:00:30Z")))
    check("...control: a second before it doesn't", names("2026-01-01T23:59:59Z") == [], str(names("2026-01-01T23:59:59Z")))
    check("...an impossible valid date (30 February) refuses", refused(db.believed, conn, "2026-01-03T00:00Z", "2026-02-30"))
    check("...and so does a recorded time that isn't UTC-shaped", refused(db.believed, conn, "2026-01-03 00:00"))

    # GEMINI-HH-05: a hold retry into an already-admitted batch refuses before it stages anything
    conn = fresh()
    db.stage(conn, "h5", [row("1", "acct:1", "status", "PENDING")])
    db.admit(conn, "h5", "2026-01-02T00:00Z")
    db.decide(conn, "D-5", "term:status", "add PENDING", "pending is real", "owner", "2026-01-03T00:00Z", effect="release")
    intake = conn.execute("SELECT COUNT(*) FROM intake WHERE batch_id='h5'").fetchone()[0]
    err = refused(db.retry_holds, conn, "h5", "2026-01-03T00:00Z", "D-5")
    check("GEMINI-HH-05: a retry naming a used batch is refused and stages nothing", err and "already used" in err and
          conn.execute("SELECT COUNT(*) FROM intake WHERE batch_id='h5'").fetchone()[0] == intake, str(err))
    check("...so the original batch still replays as an identical retry",
          db.admit(conn, "h5", "2026-01-02T00:00Z").get("note") == "already admitted (identical retry)")

    # BEAST-DEC13-02: approving a proposed type rechecks values admitted while it waited
    conn = fresh()
    db.stage(conn, "p", [row("1", "term:amount", "type", "integer", "ai", "inferred")])
    db.admit(conn, "p", "2026-01-02T00:00Z")
    db.stage(conn, "d", [row("1", "acct:1", "amount", "12.50")])
    db.admit(conn, "d", "2026-01-03T00:00Z")
    err = refused(db.approve, conn, "term:amount", "owner", "D-T", "2026-01-04T00:00Z", "type")
    t = db._term(conn, "amount")
    check("BEAST-DEC13-02: approving integer over a stored 12.50 refuses; the old type and the proposal stay",
          err and "12.50" in err and t["type"] == "decimal" and conn.execute(
              "SELECT COUNT(*) FROM current WHERE entity='term:amount' AND attr='type' AND approval='proposed'").fetchone()[0] == 1
          and not conn.execute("SELECT 1 FROM decisions WHERE decision_id='D-T'").fetchone(), str(err))
    conn = fresh()
    db.stage(conn, "p", [row("1", "term:amount", "type", "integer", "ai", "inferred")])
    db.admit(conn, "p", "2026-01-02T00:00Z")
    db.stage(conn, "d", [row("1", "acct:1", "amount", "12")])
    db.admit(conn, "d", "2026-01-03T00:00Z")
    check("...control: with only whole amounts stored, the approval succeeds",
          not refused(db.approve, conn, "term:amount", "owner", "D-T", "2026-01-04T00:00Z", "type")
          and db._term(conn, "amount")["type"] == "integer")

    # BEAST-DEC13-03: an identical retry restates the engine's holds; a changed or missing hold is different input
    conn = fresh()
    hold = lambda v: [dict(source_row="1", entity="acct:1", attr="amount", value=v, source="app", origin="observed",
                           valid_from=None, valid_to=None, code="HOLD-TRANSITION", reason="no rule allows it")]
    db.admit(conn, "e1", "2026-01-02T00:00Z", engine_holds=hold("12"))
    check("BEAST-DEC13-03: the same engine hold replays as an identical retry",
          db.admit(conn, "e1", "2026-01-02T00:00Z", engine_holds=hold("12")).get("note") == "already admitted (identical retry)")
    check("...a changed engine hold is refused as different input", refused(db.admit, conn, "e1", "2026-01-02T00:00Z",
                                                                             engine_holds=hold("34")))
    check("...and so is a missing one", refused(db.admit, conn, "e1", "2026-01-02T00:00Z"))
    conn = fresh()
    db.stage(conn, "plain", [row("1", "acct:1", "amount", "5")])
    db.admit(conn, "plain", "2026-01-02T00:00Z")
    check("...control: a batch with no engine holds keeps its earlier hash, so old receipts still match",
          conn.execute("SELECT input_hash FROM admitted_batches WHERE batch_id='plain'").fetchone()[0] == db._input_hash(
              conn.execute("SELECT row_id, source_row, entity, attr, value, source, origin, valid_from, valid_to FROM intake"
                           " WHERE batch_id='plain' ORDER BY row_id").fetchall(), db.DEFAULT_POLICY))


# 25. Extended metadata on term:* entities crosses the C3 data gate (spec 4.1; AG-08/CD154-1).
def test_term_extended_metadata_gate():
    conn = db.connect()
    dictionary_batch(conn, extra=[
        ("t20", "term:names_fields", "meaning", "how an attribute names fields"),
        ("t21", "term:names_fields", "type", "code"),
        ("t22", "term:names_fields", "allowed", "formula|list"),
        ("t23", "term:rank", "meaning", "display order"),
        ("t24", "term:rank", "type", "integer"),
    ])
    # Undefined non-seed attribute on term:* is still refused by C3
    db.stage(conn, "bad-undef", [row("1", "term:customer_name", "bogus_meta", "x")])
    check("undefined non-seed attribute on term:* is refused (C3)",
          bool(refused(db.admit, conn, "bad-undef", "2026-01-02T00:00Z")))
    # Wrong type on term:* extended attribute is refused
    db.stage(conn, "bad-type", [row("1", "term:customer_name", "rank", "not-an-integer")])
    err = refused(db.admit, conn, "bad-type", "2026-01-02T00:00Z")
    check("wrong-typed non-seed attribute on term:* is refused", err and "integer" in err, str(err))
    # Defined approved attribute is admitted, respects code domain, and keeps inferred as proposed without unapproving the term
    db.stage(conn, "good-ext", [
        row("1", "term:customer_name", "names_fields", "formula", "steward", "supplied"),
        row("2", "term:status", "names_fields", "list", "ai", "inferred"),
        row("3", "term:amount", "names_fields", "badcode", "steward", "supplied"),
    ])
    rec = db.admit(conn, "good-ext", "2026-01-03T00:00Z")
    got = {(e, a): (v, o, ap) for e, a, v, o, ap in conn.execute(
        "SELECT entity, attr, value, origin, approval FROM current WHERE attr='names_fields'")}
    check("approved non-seed term attr admitted, inferred stays proposed, bad code held",
          rec["admitted"] == 2 and rec["held"] == 1
          and got.get(("term:customer_name", "names_fields")) == ("formula", "supplied", "approved")
          and got.get(("term:status", "names_fields")) == ("list", "inferred", "proposed"),
          str((rec, got)))
    check("proposed non-seed attr on term:status does not unapprove term:status in dictionary",
          db._term(conn, "status")["approval"] == "approved"
          and conn.execute("SELECT approval FROM dictionary WHERE attr='status'").fetchone()[0] == "approved")
    # Type change check also covers stored non-seed rows on term:* entities
    db.stage(conn, "bad-retype", [row("1", "term:names_fields", "type", "integer")])
    err2 = refused(db.admit, conn, "bad-retype", "2026-01-04T00:00Z")
    check("narrowing an extension term's type checks values stored on term:* entities",
          err2 and "formula" in err2, str(err2))



# 26.1 Cold read (2026-12-25), break 1: an AI proposing an optional setting (an owner) on an approved term waits beside
# it; the term still admits data, and a proposed domain or blank meaning changes nothing until approved.
def test_cold_read_01_optional_proposal_waits_beside():
    conn = fresh()
    db.stage(conn, "ai-owner", [row("p1", "term:status", "owner", "billing team", "ai", "inferred"),
                                row("p2", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "ai", "inferred"),
                                row("p3", "term:customer_name", "blank_meaning", "name not collected", "ai", "inferred")])
    db.admit(conn, "ai-owner", "2026-02-01T00:00Z")
    check("the AI's owner is stored as a proposal", conn.execute(
        "SELECT approval FROM current WHERE entity='term:status' AND attr='owner'").fetchone() == ("proposed",))
    db.stage(conn, "after-owner", [row("r1", "cust:aster", "status", "OPEN")])
    err = refused(db.admit, conn, "after-owner", "2026-02-02T00:00Z")
    check("data under the approved term is still admitted while the owner proposal waits", err is None, str(err))
    check("the dictionary still calls the term approved, and _term() names what is pending",
          conn.execute("SELECT approval, owner FROM dictionary WHERE attr='status'").fetchone() == ("approved", None)
          and db._term(conn, "status")["pending"] == "allowed|owner",
          str((conn.execute("SELECT * FROM dictionary WHERE attr='status'").fetchall(), db._term(conn, "status"))))
    db.stage(conn, "paused", [row("r1", "cust:birch", "status", "PAUSED"), row("r2", "cust:birch", "customer_name", "")])
    res = db.admit(conn, "paused", "2026-02-03T00:00Z")
    check("a proposed domain doesn't widen the gate, and a proposed blank meaning doesn't admit a blank",
          res.get("held") == 2 and res.get("admitted") == 0, str(res))
    db.approve(conn, "term:status", "owner", "D-OWN", "2026-02-04T00:00Z", attr="owner")
    check("positive control: once approved, the owner is the term's owner", db._term(conn, "status")["owner"] == "billing team")


# 26.2 Cold read, break 2: an AI proposing a field's meaning first doesn't block the person's own definition, which
# replaces the draft (kept in history); an AI meaning that differs from an approved one is still refused (C8).
def test_cold_read_02_person_definition_after_ai_draft():
    conn = fresh()
    db.stage(conn, "ai-region", [row("p1", "term:region", "meaning", "sales region of the account", "ai", "inferred"),
                                 row("p2", "term:region", "type", "text", "ai", "inferred")])
    db.admit(conn, "ai-region", "2026-02-01T00:00Z")
    db.stage(conn, "me-region", [row("m1", "term:region", "meaning", "region the customer is billed in", "steward", "supplied"),
                                 row("m2", "term:region", "type", "text", "steward", "supplied")])
    err = refused(db.admit, conn, "me-region", "2026-02-02T00:00Z")
    check("the person's definition is admitted although an AI drafted a different one first", err is None, str(err))
    term = db._term(conn, "region")
    check("the person's meaning is the approved one", term and term["meaning"] == "region the customer is billed in"
          and term["approval"] == "approved", str(term))
    kept = conn.execute("SELECT approval, superseded_at IS NOT NULL FROM store WHERE entity='term:region' AND attr='meaning'"
                        " AND origin='inferred'").fetchall()
    check("the AI's draft stays in history, superseded", kept == [("proposed", 1)], str(kept))
    db.stage(conn, "ai-again", [row("p3", "term:region", "meaning", "sales territory", "ai", "inferred")])
    err = refused(db.admit, conn, "ai-again", "2026-02-03T00:00Z")
    check("an AI meaning that differs from an approved one is still refused (C8)", err and "C8" in err, str(err))
    db.stage(conn, "ai-tier", [row("p1", "term:tier", "meaning", "price tier", "ai", "inferred"),
                               row("p2", "term:tier", "type", "code", "ai", "inferred"),
                               row("p3", "term:tier", "unit", "level", "ai", "inferred")])
    db.admit(conn, "ai-tier", "2026-02-04T00:00Z")
    check("a draft term shows its draft settings", db._term(conn, "tier")["unit"] == "level"
          and conn.execute("SELECT unit, approval FROM dictionary WHERE attr='tier'").fetchone() == ("level", "proposed"))
    db.stage(conn, "ai-tier2", [row("p4", "term:tier", "meaning", "support tier", "bot", "inferred")])
    err = refused(db.admit, conn, "ai-tier2", "2026-02-05T00:00Z")
    check("a second draft meaning that differs from the first is refused (C8)", err and "proposed meaning" in err, str(err))


# 26.3 Cold read, break 3: retry_holds() reads the decision's effect. A decision that says not to release (or says
# nothing about releasing) releases nothing; a decision recorded with effect 'release' does.
def test_cold_read_03_decision_choice_is_read():
    conn = fresh()
    db.stage(conn, "b", [row("r1", "cust:aster", "status", "SUSPENDED")])
    db.admit(conn, "b", "2026-02-01T00:00Z")
    db.stage(conn, "dict-2", [row("t10b", "term:status", "allowed", "OPEN|CLOSED|SUSPENDED", "owner", "supplied")])
    db.admit(conn, "dict-2", "2026-02-02T00:00Z")
    db.decide(conn, "D-NO", "term:status", "DO NOT RELEASE", "wait for the audit", "owner", "2026-02-03T00:00Z")
    err = refused(db.retry_holds, conn, "retry-no", "2026-02-04T00:00Z", "D-NO")
    check("a decision whose choice is DO NOT RELEASE releases nothing", err is not None, str(err))
    check("...and the hold stays open", conn.execute("SELECT COUNT(*) FROM holds WHERE released_by IS NULL"
                                                     " AND carried_to IS NULL").fetchone()[0] == 1)
    db.decide(conn, "D-KEEP", "term:status", "keep them held", "wait for the audit", "owner", "2026-02-04T00:00Z", effect="keep")
    err = refused(db.retry_holds, conn, "retry-keep", "2026-02-04T00:00Z", "D-KEEP")
    check("a decision recorded with effect 'keep' releases nothing", err and "keep" in err, str(err))
    err = refused(db.decide, conn, "D-BAD", "term:status", "release", "why", "owner", "2026-02-05T00:00Z", effect="maybe")
    check("an effect outside the declared list is refused", err and "effect" in err, str(err))
    db.stage(conn, "ai-allowed", [row("p1", "term:status", "allowed", "OPEN|CLOSED|SUSPENDED|PAUSED", "ai", "inferred")])
    db.admit(conn, "ai-allowed", "2026-02-04T00:01Z")
    db.reject(conn, "term:status", "owner", "D-REJ", "2026-02-04T00:02Z", attr="allowed")
    err = refused(db.retry_holds, conn, "retry-rej", "2026-02-04T00:03Z", "D-REJ")
    check("a reject() decision on the term releases nothing either (a second path to the same break)",
          err and "reject" in err, str(err))
    db.decide(conn, "D-YES", "term:status", "add SUSPENDED", "confirmed", "owner", "2026-02-05T00:00Z", effect="release")
    res = db.retry_holds(conn, "retry-yes", "2026-02-06T00:00Z", "D-YES")
    check("positive control: a decision with effect 'release' releases the hold", res["released"] == 1, str(res))


# 26.4 Cold read, break 4: a recorded time far ahead of the real clock is refused, so one bad load can't lock the store.
def test_cold_read_04_far_future_time_refused():
    conn = fresh()
    db.stage(conn, "far", [row("r1", "cust:aster", "status", "OPEN")])
    err = refused(db.admit, conn, "far", "9999-12-31T00:00Z")
    check("a load dated 9999-12-31 is refused (ahead of the real clock)", err and "ahead" in err, str(err))
    db.stage(conn, "next", [row("r1", "cust:birch", "status", "OPEN")])
    err = refused(db.admit, conn, "next", "2026-02-01T00:00Z")
    check("...so later writes still work", err is None, str(err))
    sim = db.connect(real_clock=False)
    dictionary_batch(sim, at="2099-01-01T00:00Z")
    check("a store opened with real_clock=False (a simulation) may use future times",
          sim.execute("SELECT COUNT(*) FROM store").fetchone()[0] == 13)


# 26.5 Cold read, break 5: what we believed at T never changes without a word. A read at a time that is still open
# (nothing recorded after it) says so, and becomes final once something is; a store opened with same_time='closed'
# refuses a second load at the same recorded minute, so its answer at T stays 5.
def test_cold_read_05_same_minute_disclosed_or_closed():
    for mode in ("open", "closed"):
        conn = db.connect(same_time=mode)
        dictionary_batch(conn)
        db.stage(conn, "m1", [row("r%d" % i, "cust:c%d" % i, "status", "OPEN") for i in range(5)])
        db.admit(conn, "m1", "2026-02-01T00:00Z")
        first = db.believed(conn, "2026-02-01T00:00Z")
        check("%s: a read at the latest recorded time says it is still open" % mode, first.final is False)
        db.stage(conn, "m2", [row("r9", "cust:c9", "status", "OPEN")])
        err = refused(db.admit, conn, "m2", "2026-02-01T00:00Z")
        n = len([r for r in db.believed(conn, "2026-02-01T00:00Z") if r[1] == "status"])
        if mode == "closed":
            check("closed: a second load at the same recorded minute is refused", err and "already has rows" in err, str(err))
            check("closed: ...so what we believed at T stays 5", n == 5, str(n))
            err = refused(db.admit, conn, "m2", "2026-02-01T00:01Z")
            check("closed: positive control, the next minute is accepted", err is None, str(err))
        else:
            check("open: a second load at the same minute joins the open moment (6), as the first read warned", err is None
                  and n == 6, "%s %s" % (err, n))
            db.stage(conn, "m3", [row("r1", "cust:c10", "status", "OPEN")])
            db.admit(conn, "m3", "2026-02-01T00:01Z")
        later = db.believed(conn, "2026-02-01T00:00Z")
        check("%s: once something is recorded later, the answer at T is final" % mode, later.final is True
              and db.as_of(conn, "2026-02-01T00:00Z").final is True)
    check("a same_time setting other than open or closed is refused", refused(db.connect, same_time="maybe"))


# 26.6 Cold read, break 6: values() and believed() read approved values by one rule: a pending proposal for another
# period, with nothing approved beside it, refuses in both.
def test_cold_read_06_one_approved_rule():
    conn = fresh()
    db.stage(conn, "a", [row("r1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-05-31")])
    db.admit(conn, "a", "2026-02-01T00:00Z")
    db.stage(conn, "p", [row("r1", "cust:aster", "status", "CLOSED", "ai", "inferred", "2026-06-01", None)])
    db.admit(conn, "p", "2026-02-02T00:00Z")
    e1 = refused(db.values, conn, require_approved=True)
    e2 = refused(db.believed, conn, "2026-02-02T00:00Z", require_approved=True)
    check("values(approved) refuses the pending proposal for another period, as believed(approved) does",
          bool(e1) and bool(e2), "values: %s | believed: %s" % (e1, e2))
    db.approve(conn, "cust:aster", "owner", "D-P", "2026-02-03T00:00Z")
    check("positive control: after approval both read the same two rows",
          [r[2] for r in db.values(conn, True) if r[1] == "status"]
          == [r[2] for r in db.believed(conn, "2026-02-03T00:00Z", require_approved=True) if r[1] == "status"]
          == ["OPEN", "CLOSED"])


# 26.7 Cold read, break 7: two sources in one batch whose periods overlap but start a day apart, with different
# values, are a conflict: both held. Consecutive periods that don't overlap are both admitted.
def test_cold_read_07_overlapping_periods_conflict():
    conn = fresh()
    db.stage(conn, "o", [row("r1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", None),
                         row("r2", "cust:aster", "status", "CLOSED", "billing", "observed", "2026-01-02", None)])
    res = db.admit(conn, "o", "2026-02-01T00:00Z")
    check("overlapping periods with different values are both held as a conflict", res["held"] == 2 and res["admitted"] == 0
          and conn.execute("SELECT COUNT(*) FROM holds WHERE code='HOLD-CONFLICT'").fetchone()[0] == 2, str(res))
    db.stage(conn, "c", [row("r1", "cust:birch", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-01-31"),
                         row("r2", "cust:birch", "status", "CLOSED", "billing", "observed", "2026-02-01", None)])
    res = db.admit(conn, "c", "2026-02-02T00:00Z")
    check("positive control: consecutive periods are both admitted", res["admitted"] == 2 and res["held"] == 0, str(res))


# 26.8 Cold read, break 8: a dictionary change dated 2099 governs data valid from 2099, not data valid today.
def test_cold_read_08_future_dictionary_change():
    conn = fresh()
    db.stage(conn, "d2099", [row("t1", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "steward", "supplied", "2099-01-01", None)])
    db.admit(conn, "d2099", "2026-02-01T00:00Z")
    db.stage(conn, "now", [row("r1", "cust:aster", "status", "PAUSED", "crm", "observed", "2026-03-01", None),
                           row("r1", "cust:birch", "status", "PAUSED")])
    try:
        res = db.admit(conn, "now", "2026-02-02T00:00Z")
    except db.Refusal as exc:
        check("today's out-of-domain rows must be held without refusing the batch", False, str(exc))
        return
    check("a domain change dated 2099 doesn't widen the gate for today's data", res["held"] == 2 and res["admitted"] == 0, str(res))
    db.stage(conn, "later", [row("r1", "cust:cobalt", "status", "PAUSED", "crm", "observed", "2099-02-01", None)])
    res = db.admit(conn, "later", "2026-02-03T00:00Z")
    check("positive control: data valid from 2099 uses the 2099 domain", res["admitted"] == 1, str(res))


# 26.9 Cold read, break 9: zero-width or empty names, padded dates and whitespace-only meanings are refused.
def test_cold_read_09_input_hygiene():
    for label, rows_ in (
            ("a zero-width character in an attribute name", [row("1", "term:status\u200b", "meaning", "x", "steward", "supplied")]),
            ("a zero-width character in an entity ID", [row("1", "cust:\u200baster", "status", "OPEN")]),
            ("an empty entity ID", [row("1", "", "status", "OPEN")]),
            ("a whitespace-only entity ID", [row("1", "   ", "status", "OPEN")]),
            ("a padded date ' 2026-01-01\\n'", [row("1", "cust:aster", "last_order", " 2026-01-01\n")]),
            ("a whitespace-only meaning", [row("1", "term:region", "meaning", "   ", "steward", "supplied"),
                                           row("2", "term:region", "type", "text", "steward", "supplied")])):
        conn = fresh()
        db.stage(conn, "h", rows_)
        err = refused(db.admit, conn, "h", "2026-02-01T00:00Z")
        check("refused: " + label, err is not None, str(err))
    conn = fresh()
    db.stage(conn, "ok", [row("1", "cust:aster", "last_order", "2026-01-01"), row("2", "cust:aster", "customer_name", "Aster Bakery")])
    check("positive control: a clean date and a name with an inner space are admitted",
          db.admit(conn, "ok", "2026-02-01T00:00Z")["admitted"] == 2)


# 26.10 Cold read, break 10: the recorded-time check reads indexes, never a whole table, so a one-row load doesn't slow
# down as the store grows.
def test_cold_read_10_time_check_uses_indexes():
    conn = fresh()
    for name in ("LATEST_TIME_SQL", "LATEST_STORE_TIME_SQL"):
        plan = [r[-1] for r in conn.execute("EXPLAIN QUERY PLAN " + getattr(db, name)).fetchall()]
        tables = [p for p in plan if p.startswith(("SCAN ", "SEARCH ")) and "subquery" not in p]
        check("%s reads every table through an index" % name, len(tables) >= 3 and all("INDEX" in p for p in tables),
              " | ".join(plan))


# 27.1 Review lenses R1, finding 1: a retried hold never replays an older word over a newer one. PAUSED is held, CLOSED is
# admitted later, then PAUSED is allowed and retried: it goes into history as the older word, and CLOSED stays current.
def test_lens_r1_01_retry_never_replays_older_word():
    conn = fresh()
    db.stage(conn, "b", [row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "b", "2026-02-01T00:00Z")
    db.stage(conn, "b2", [row("r1", "cust:aster", "status", "CLOSED")])
    db.admit(conn, "b2", "2026-02-02T00:00Z")
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-03T00:00Z")
    db.decide(conn, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-03T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry", "2026-02-04T00:00Z", "D")
    cur = conn.execute("SELECT value FROM current WHERE entity='cust:aster' AND attr='status'").fetchall()
    check("CLOSED, learned after PAUSED was held, stays the current word", cur == [("CLOSED",)], str(cur))
    hist = conn.execute("SELECT superseded_by IS NOT NULL FROM store WHERE entity='cust:aster' AND value='PAUSED'").fetchall()
    check("...PAUSED is kept, as history the newer word already replaced", hist == [(1,)], str(hist))
    check("...the hold is released (its row passed the gate) and the result counts it as overtaken",
          res["released"] == 1 and res.get("overtaken") == 1, str(res))


# 27.2 Review lenses R1, finding 2: approve() never installs a proposal that is older than the approved value it waited
# beside. A newer approved value came in after the proposal; approving the stale proposal is refused.
def test_lens_r1_02_stale_proposal_not_approved():
    conn = fresh()
    db.stage(conn, "a1", [row("r1", "cust:aster", "status", "OPEN")])
    db.admit(conn, "a1", "2026-02-01T00:00Z")
    db.stage(conn, "p", [row("r1", "cust:aster", "status", "CLOSED", "ai", "inferred")])
    db.admit(conn, "p", "2026-02-02T00:00Z")
    db.stage(conn, "a3", [row("r1", "cust:aster", "status", "CLOSED", "billing")])
    db.admit(conn, "a3", "2026-02-03T00:00Z")
    db.stage(conn, "a4", [row("r1", "cust:aster", "status", "OPEN", "billing")])
    db.admit(conn, "a4", "2026-02-04T00:00Z")
    err = refused(db.approve, conn, "cust:aster", "owner", "D-STALE", "2026-02-05T00:00Z", attr="status")
    check("a proposal older than the approved value it waited beside isn't approved over it", err and "older" in err, str(err))
    cur = conn.execute("SELECT value FROM current WHERE entity='cust:aster' AND attr='status' AND approval='approved'").fetchall()
    check("...the newer approved OPEN stays", cur == [("OPEN",)], str(cur))
    db.stage(conn, "p2", [row("r1", "cust:aster", "status", "CLOSED", "ai-2", "inferred")])
    db.admit(conn, "p2", "2026-02-06T00:00Z")
    err = refused(db.approve, conn, "cust:aster", "owner", "D-FRESH", "2026-02-07T00:00Z", attr="status")
    check("positive control: a proposal newer than the approved value is approved", err is None, str(err))


# 27.3 Review lenses R1, finding 3: approve() can be bound to what the person reviewed. With reviewed={attr: value}, a
# proposal swapped in between is refused; the decision row names the values it approved.
def test_lens_r1_03_approve_what_was_reviewed():
    conn = fresh()
    db.stage(conn, "p", [row("r1", "cust:aster", "status", "OPEN", "ai", "inferred")])
    db.admit(conn, "p", "2026-02-01T00:00Z")
    db.stage(conn, "swap", [row("r1", "cust:aster", "status", "CLOSED", "ai", "inferred")])
    db.admit(conn, "swap", "2026-02-02T00:00Z")
    err = refused(db.approve, conn, "cust:aster", "owner", "D-SEEN", "2026-02-03T00:00Z", attr="status",
                  reviewed={"status": "OPEN"})
    check("approve(reviewed=...) refuses when what is proposed now differs from what was reviewed",
          err and "reviewed" in err, str(err))
    err = refused(db.approve, conn, "cust:aster", "owner", "D-OK", "2026-02-03T00:00Z", attr="status",
                  reviewed={"status": "CLOSED"})
    check("positive control: it approves when they match", err is None, str(err))
    reason = conn.execute("SELECT reason FROM decisions WHERE decision_id='D-OK'").fetchone()[0]
    check("the decision row names the value it approved", "status='CLOSED'" in reason, reason)


# 27.4 Review lenses R1, finding 4: a COMMIT that fails (another process holding the file) never leaves the transaction
# open, so later writes aren't silently lost on reopen.
def test_lens_r1_04_failed_commit_rolls_back():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "s.db")
    conn = db.connect(path)
    dictionary_batch(conn)
    real = conn.execute
    state = {"fail": True}

    def flaky(sql, *a):
        if sql == "COMMIT" and state["fail"]:
            state["fail"] = False
            raise sqlite3.OperationalError("database is locked")
        return real(sql, *a)
    db.stage(conn, "b", [row("r1", "cust:aster", "status", "OPEN")])
    conn.execute = flaky
    err = None
    try:
        db.admit(conn, "b", "2026-02-01T00:00Z")
    except sqlite3.OperationalError as e:
        err = str(e)
    check("a failed COMMIT is reported", err is not None, str(err))
    check("...and leaves no transaction open", not conn.in_transaction)
    db.stage(conn, "b2", [row("r1", "cust:birch", "status", "OPEN")])
    db.admit(conn, "b2", "2026-02-02T00:00Z")
    conn.close()
    again = db.connect(path)
    n = again.execute("SELECT COUNT(*) FROM current WHERE entity='cust:birch'").fetchone()[0]
    check("a later admit that reported success is still there after reopening", n == 1, str(n))


# 27.5 Review lenses R1, finding 5: two sources that disagree about a dictionary setting in one batch refuse the batch,
# so sort order never decides a term's allowed codes or type.
def test_lens_r1_05_dictionary_disagreement_in_batch():
    conn = fresh()
    db.stage(conn, "dd", [row("a", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "steward", "supplied"),
                          row("b", "term:status", "allowed", "OPEN|CLOSED|FROZEN", "owner", "supplied")])
    err = refused(db.admit, conn, "dd", "2026-02-01T00:00Z")
    check("two supplied rows disagreeing about term:status.allowed in one batch refuse it", err and "disagree" in err, str(err))
    db.stage(conn, "dd2", [row("a", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "steward", "supplied"),
                           row("b", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    err = refused(db.admit, conn, "dd2", "2026-02-02T00:00Z")
    check("positive control: two rows that agree are admitted", err is None, str(err))
    db.stage(conn, "dd3", [row("a", "term:status", "allowed", "OPEN|CLOSED|PAUSED|GONE", "steward", "supplied"),
                           row("b", "term:status", "allowed", "OPEN|CLOSED|PAUSED|LOST", "ai", "inferred")])
    err = refused(db.admit, conn, "dd3", "2026-02-03T00:00Z")
    check("positive control: an AI proposal beside a supplied value still waits beside it", err is None, str(err))


# 27.6 Review lenses R1, finding 6: two open holds on one key, held at different times, don't turn into a conflict on
# retry. The newer one is retried; the older one is carried to it.
def test_lens_r1_06_two_holds_one_key():
    conn = fresh()
    db.stage(conn, "h1", [row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "h1", "2026-02-01T00:00Z")
    db.stage(conn, "h2", [row("r1", "cust:aster", "status", "FROZEN")])
    db.admit(conn, "h2", "2026-02-02T00:00Z")
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED|FROZEN", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-03T00:00Z")
    db.decide(conn, "D", "term:status", "add both", "confirmed", "owner", "2026-02-03T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry", "2026-02-04T00:00Z", "D")
    cur = conn.execute("SELECT value FROM current WHERE entity='cust:aster' AND attr='status'").fetchall()
    check("the newer held value becomes current, with no HOLD-CONFLICT", cur == [("FROZEN",)] and res["held"] == 0,
          str((cur, res)))
    open_ = conn.execute("SELECT COUNT(*) FROM holds WHERE released_by IS NULL AND carried_to IS NULL").fetchone()[0]
    check("...and no hold is left open that nothing could release", open_ == 0, str(open_))


# 27.7 Review lenses R1, finding 7: stage() refuses new rows for a batch that is already admitted, so the identical
# replay of that batch still works.
def test_lens_r1_07_no_staging_into_admitted_batch():
    conn = fresh()
    db.stage(conn, "b", [row("r1", "cust:aster", "status", "OPEN")])
    db.admit(conn, "b", "2026-02-01T00:00Z")
    err = refused(db.stage, conn, "b", [row("r2", "cust:birch", "status", "OPEN")])
    check("a new row for an admitted batch is refused at staging", err and "already admitted" in err, str(err))
    err = refused(db.stage, conn, "b", [row("r1", "cust:aster", "status", "OPEN")])
    check("positive control: re-staging an identical row is still a no-op", err is None, str(err))
    res = db.admit(conn, "b", "2026-02-02T00:00Z")
    check("...and the identical replay is accepted", "identical" in res.get("note", ""), str(res))


# 28.1 Cross-family review of v0.3.7 (Codex on both boxes, Antigravity): approve() keeps C8. An AI's dated draft meaning
# that waited beside a person's undated definition can't be approved into a second, different meaning for the key.
def test_review_0371_approve_keeps_c8():
    conn = db.connect()
    db.stage(conn, "a", [row("1", "term:x", "meaning", "draft", "ai", "inferred", "2026-01-01")])
    db.admit(conn, "a", "2026-02-01T00:00Z")
    db.stage(conn, "b", [row("2", "term:x", "meaning", "human", "owner", "supplied"), row("3", "term:x", "type", "text", "owner", "supplied")])
    db.admit(conn, "b", "2026-02-01T00:01Z")
    err = refused(db.approve, conn, "term:x", "owner", "D", "2026-02-01T00:02Z")
    check("approving a draft meaning that differs from the approved one is refused (C8)", err and "C8" in err, str(err))
    meanings = conn.execute("SELECT value FROM current WHERE entity='term:x' AND attr='meaning' AND approval='approved'").fetchall()
    check("...one approved meaning remains, the person's, and _term() reads it",
          meanings == [("human",)] and db._term(conn, "x")["meaning"] == "human", str(meanings))
    db.stage(conn, "c", [row("4", "term:y", "meaning", "same words", "ai", "inferred")])
    db.admit(conn, "c", "2026-02-01T00:03Z")
    err = refused(db.approve, conn, "term:y", "owner", "D2", "2026-02-01T00:04Z")
    check("positive control: a draft meaning with no approved meaning beside it is approved", err is None, str(err))


# 28.2 Cross-family review of v0.3.7: a release decision covers only holds that existed when it was recorded, even
# within one minute (a matching minute can't establish order; the decision keeps a watermark of the holds it saw).
def test_review_0372_decision_sees_only_earlier_holds():
    conn = fresh()
    db.decide(conn, "D", "term:status", "release", "confirmed", "owner", "2026-02-01T00:00Z", effect="release")
    db.stage(conn, "late", [row("1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "late", "2026-02-01T00:00Z")
    db.stage(conn, "dom", [row("2", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "dom", "2026-02-01T00:01Z")
    err = refused(db.retry_holds, conn, "r", "2026-02-01T00:02Z", "D")
    check("a decision recorded before a same-minute hold doesn't release it", err and "covers no open holds" in err, str(err))
    db.decide(conn, "D2", "term:status", "release", "confirmed", "owner", "2026-02-01T00:02Z", effect="release")
    res = db.retry_holds(conn, "r2", "2026-02-01T00:03Z", "D2")
    check("positive control: a decision recorded after the hold releases it", res["released"] == 1, str(res))
    conn = fresh()   # a decision from before the watermark (an upgraded store) still covers only earlier minutes
    db.decide(conn, "OLD", "term:status", "release", "confirmed", "owner", "2026-02-01T00:00Z", effect="release")
    conn.execute("UPDATE decisions SET seen_hold = NULL WHERE decision_id = 'OLD'")
    db.stage(conn, "later", [row("1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "later", "2026-02-01T00:01Z")
    err = refused(db.retry_holds, conn, "r3", "2026-02-01T00:02Z", "OLD")
    check("a decision with no watermark doesn't release a hold from a later minute", err and "covers no open holds" in err, str(err))


# 28.3 Cross-family review of v0.3.7: a read takes its rows and its finality from one snapshot, so a second process
# correcting T and moving on between the two can't make two reads of T both final with different answers.
def test_review_0373_read_is_one_snapshot():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "s.db")
    a = db.connect(path)
    dictionary_batch(a)
    db.stage(a, "old", [row("1", "cust:aster", "amount", "1")])
    db.admit(a, "old", "2026-02-01T00:00Z")
    b = db.connect(path)
    b.execute("PRAGMA busy_timeout = 50")
    state = {"done": False}

    def between(sql):
        if sql == db.LATEST_STORE_TIME_SQL and not state["done"]:
            state["done"] = True
            try:
                db.stage(b, "fix", [row("1", "cust:aster", "amount", "2")])
                db.admit(b, "fix", "2026-02-01T00:00Z")
                db.stage(b, "tick", [row("2", "cust:birch", "amount", "3")])
                db.admit(b, "tick", "2026-02-01T00:01Z")
            except sqlite3.OperationalError:   # the reader's snapshot holds the file: the writer waits, then gives up
                if b.in_transaction:
                    b.execute("ROLLBACK")
    a.set_trace_callback(between)
    reads = []
    for _ in range(2):
        out = db.believed(a, "2026-02-01T00:00Z")
        reads.append((out.final, [r[2] for r in out if r[0] == "cust:aster"]))
    a.set_trace_callback(None)
    finals = [v for f, v in reads if f]
    check("two reads of one time that both say final give the same answer", len({tuple(v) for v in finals}) <= 1, str(reads))
    check("...and a read never says final for a time a write can still change", not (reads[0][0] and reads[0][1] == ["1"]
          and reads[1][1] == ["2"]), str(reads))
    a.close()
    b.close()


# 28.4 Cross-family review of v0.3.7: the name checks apply to the attribute inside a term: or edge: ID too, so
# "term:", "term: x" and "edge:" aren't keys.
def test_review_0374_prefixed_names_checked():
    for ent in ("term:", "term: x", "edge:", "term:x\u200b"):
        conn = db.connect()
        db.stage(conn, "n", [row("1", ent, "meaning", "a", "owner", "supplied"), row("2", ent, "type", "text", "owner", "supplied")])
        err = refused(db.admit, conn, "n", "2026-02-01T00:00Z")
        check("%r is refused as an entity ID" % ent, err is not None, str(err))
    conn = db.connect()
    db.stage(conn, "n", [row("1", "term:x", "meaning", "a", "owner", "supplied"), row("2", "term:x", "type", "text", "owner", "supplied")])
    check("positive control: term:x is a key", refused(db.admit, conn, "n", "2026-02-01T00:00Z") is None)


# 28.5 Cross-family review of v0.3.7: a meaning or blank meaning with nothing visible in it (only spaces or zero-width
# characters) says nothing, so it is refused.
def test_review_0375_invisible_meanings_refused():
    for attr, value in (("meaning", "\u200b"), ("meaning", " \u2060 "), ("blank_meaning", "   "), ("blank_meaning", "\u200b")):
        conn = fresh()   # a new key, so the refusal can only be about what the text says
        db.stage(conn, "m", [row("1", "term:mood", attr, value, "owner", "supplied")])
        err = refused(db.admit, conn, "m", "2026-02-01T00:00Z")
        check("a %s of %r is refused" % (attr, value), err is not None, str(err))
    conn = fresh()
    db.stage(conn, "m", [row("1", "term:mood", "blank_meaning", "not recorded", "owner", "supplied")])
    check("positive control: a blank meaning with words is admitted", refused(db.admit, conn, "m", "2026-02-01T00:00Z") is None)


# 28.6 Cross-family review of v0.3.7: a file store keeps its same-time rule, so reopening it with the defaults can't
# quietly change what its reads mean.
def test_review_0376_same_time_rule_persists():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "s.db")
    c = db.connect(path, same_time="closed")
    c.close()
    again = db.connect(path)
    check("reopened with the defaults, a closed store stays closed", again.same_time == "closed", again.same_time)
    again.close()
    err = refused(db.connect, path, same_time="open")
    check("...and opening it as open is refused", err and "closed" in err, str(err))
    path2 = os.path.join(d, "t.db")
    db.connect(path2).close()
    check("positive control: a store opened with the defaults stays open", db.connect(path2).same_time == "open")


# 29.1 Cross-family review of v0.3.8 (Codex on both boxes): a stale proposal is found by write order, not by minute.
# Every write below shares one minute; the approved OPEN was written after the proposal, so the proposal is stale.
def test_review_0381_stale_approve_by_order():
    conn = fresh()
    t = "2026-02-01T00:00Z"
    db.stage(conn, "a1", [row("r1", "cust:aster", "status", "OPEN")])
    db.admit(conn, "a1", t)
    db.stage(conn, "p", [row("r1", "cust:aster", "status", "CLOSED", "ai", "inferred")])
    db.admit(conn, "p", t)
    db.stage(conn, "a3", [row("r1", "cust:aster", "status", "CLOSED", "billing")])
    db.admit(conn, "a3", t)
    db.stage(conn, "a4", [row("r1", "cust:aster", "status", "OPEN", "billing")])
    db.admit(conn, "a4", t)
    err = refused(db.approve, conn, "cust:aster", "owner", "D-STALE", t, attr="status")
    check("in one minute, a proposal written before the approved value isn't approved over it", err and "older" in err, str(err))
    db.stage(conn, "p2", [row("r1", "cust:aster", "status", "CLOSED", "ai-2", "inferred")])
    db.admit(conn, "p2", t)
    err = refused(db.approve, conn, "cust:aster", "owner", "D-FRESH", t, attr="status")
    check("positive control: a proposal written after it, in the same minute, is approved", err is None, str(err))


# 29.2 Cross-family review of v0.3.8: a retried hold is overtaken by any word written after it was held, even in the
# same minute.
def test_review_0382_retry_overtaken_same_minute():
    conn = fresh()
    t = "2026-02-01T00:00Z"
    db.stage(conn, "b", [row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "b", t)
    db.stage(conn, "b2", [row("r1", "cust:aster", "status", "CLOSED")])
    db.admit(conn, "b2", t)
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-01T00:01Z")
    db.decide(conn, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-01T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry", "2026-02-01T00:02Z", "D")
    cur = conn.execute("SELECT value FROM current WHERE entity='cust:aster' AND attr='status'").fetchall()
    check("CLOSED, written after PAUSED was held in the same minute, stays current", cur == [("CLOSED",)], str((cur, res)))


# 29.3 Cross-family review of v0.3.8: a hold carried forward keeps the time of the word it holds. PAUSED is held, CLOSED
# comes in later, a retry holds PAUSED again (its code still unknown), then PAUSED is allowed: CLOSED stays current.
def test_review_0383_carried_hold_keeps_its_time():
    conn = fresh()
    db.stage(conn, "b", [row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "b", "2026-02-01T00:00Z")
    db.stage(conn, "b2", [row("r1", "cust:aster", "status", "CLOSED")])
    db.admit(conn, "b2", "2026-02-02T00:00Z")
    db.decide(conn, "D1", "term:status", "try again", "confirmed", "owner", "2026-02-03T00:00Z", effect="release")
    res = db.retry_holds(conn, "retry1", "2026-02-03T00:01Z", "D1")
    check("a retry whose code is still unknown carries the hold forward", res["held"] == 1, str(res))
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-04T00:00Z")
    db.decide(conn, "D2", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-04T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry2", "2026-02-05T00:00Z", "D2")
    cur = conn.execute("SELECT value FROM current WHERE entity='cust:aster' AND attr='status'").fetchall()
    check("CLOSED, learned after PAUSED was first held, stays current", cur == [("CLOSED",)], str((cur, res)))


# 29.4 Cross-family review of v0.3.8 (Antigravity): a retried proposal doesn't wait beside an approved value written
# after it was held; it goes into history, so approving it later can't bring back the older word.
def test_review_0384_retried_proposal_overtaken():
    conn = fresh()
    db.stage(conn, "a0", [row("r1", "cust:aster", "status", "OPEN")])
    db.admit(conn, "a0", "2026-02-01T00:00Z")
    db.stage(conn, "p", [row("r1", "cust:aster", "status", "PAUSED", "ai", "inferred")])
    db.admit(conn, "p", "2026-02-02T00:00Z")
    db.stage(conn, "a1", [row("r1", "cust:aster", "status", "CLOSED")])
    db.admit(conn, "a1", "2026-02-03T00:00Z")
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-04T00:00Z")
    db.decide(conn, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-04T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry", "2026-02-05T00:00Z", "D")
    cur = conn.execute("SELECT value, approval FROM current WHERE entity='cust:aster' AND attr='status'").fetchall()
    check("the retried proposal isn't left waiting beside the newer approved CLOSED", cur == [("CLOSED", "approved")],
          str((cur, res)))
    check("...it is released and counted as overtaken", res["released"] == 1 and res.get("overtaken") == 1, str(res))


# 29.5 Cross-family review of v0.3.8: a retry never picks a winner among holds. Holds from different batches are
# retried in the order they were held; holds that conflicted in one batch still conflict.
def test_review_0385_retry_picks_no_winner():
    conn = fresh()   # a newer hold that still can't pass doesn't swallow an older one that now can
    db.stage(conn, "h1", [row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "h1", "2026-02-01T00:00Z")
    db.stage(conn, "h2", [row("r1", "cust:aster", "status", "FROZEN")])
    db.admit(conn, "h2", "2026-02-02T00:00Z")
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-03T00:00Z")
    db.decide(conn, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-03T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry", "2026-02-04T00:00Z", "D")
    cur = conn.execute("SELECT value FROM current WHERE entity='cust:aster' AND attr='status'").fetchall()
    check("the older PAUSED, now allowed, is admitted", cur == [("PAUSED",)], str((cur, res)))
    check("...and FROZEN, still unknown, is held again", res["held"] == 1, str(res))

    conn = fresh()   # an observed hold isn't dropped for a newer inferred one
    db.stage(conn, "h1", [row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "h1", "2026-02-01T00:00Z")
    db.stage(conn, "h2", [row("r1", "cust:aster", "status", "FROZEN", "ai", "inferred")])
    db.admit(conn, "h2", "2026-02-02T00:00Z")
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED|FROZEN", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-03T00:00Z")
    db.decide(conn, "D", "term:status", "add both", "confirmed", "owner", "2026-02-03T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry", "2026-02-04T00:00Z", "D")
    cur = sorted(conn.execute("SELECT value, approval FROM current WHERE entity='cust:aster' AND attr='status'").fetchall())
    check("the observed PAUSED is stored as approved, and the inferred FROZEN waits beside it",
          cur == [("FROZEN", "proposed"), ("PAUSED", "approved")], str((cur, res)))

    conn = fresh()   # two sources that disagreed in one batch still disagree on retry
    db.stage(conn, "c", [row("r1", "cust:aster", "status", "OPEN", "crm"), row("r2", "cust:aster", "status", "CLOSED", "billing")])
    db.admit(conn, "c", "2026-02-01T00:00Z")
    db.decide(conn, "D", "term:status", "retry", "confirmed", "owner", "2026-02-01T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry", "2026-02-02T00:00Z", "D", codes=("HOLD-CONFLICT",))
    cur = conn.execute("SELECT value FROM current WHERE entity='cust:aster' AND attr='status'").fetchall()
    check("retrying a conflict picks no winner: both are held again", cur == [] and res["held"] == 2, str((cur, res)))


# 29.6 Cross-family review of v0.3.8: reviewed= binds the exact rows. Statement IDs name an exact set; a dict may give
# (value, valid_from, valid_to); a dict is refused when an attribute has more than one proposal.
def test_review_0386_reviewed_binds_rows():
    conn = fresh()
    db.stage(conn, "p", [row("r1", "cust:aster", "status", "CLOSED", "ai", "inferred")])
    db.admit(conn, "p", "2026-02-01T00:00Z")
    seen = [i for (i,) in conn.execute("SELECT stmt_id FROM current WHERE entity='cust:aster' AND approval='proposed'")]
    db.stage(conn, "swap", [row("r1", "cust:aster", "status", "CLOSED", "ai", "inferred", None, "2026-03-01")])
    db.admit(conn, "swap", "2026-02-02T00:00Z")
    err = refused(db.approve, conn, "cust:aster", "owner", "D1", "2026-02-03T00:00Z", attr="status", reviewed=seen)
    check("a proposal swapped for one with the same words but a new end date is refused by statement IDs",
          err and "reviewed" in err, str(err))
    err = refused(db.approve, conn, "cust:aster", "owner", "D2", "2026-02-03T00:00Z", attr="status",
                  reviewed={"status": ("CLOSED", None, None)})
    check("...and by (value, valid_from, valid_to)", err and "reviewed" in err, str(err))
    now = [i for (i,) in conn.execute("SELECT stmt_id FROM current WHERE entity='cust:aster' AND approval='proposed'")]
    err = refused(db.approve, conn, "cust:aster", "owner", "D3", "2026-02-03T00:00Z", attr="status", reviewed=now)
    check("positive control: the statement IDs on screen now are approved", err is None, str(err))
    db.stage(conn, "p3", [row("r1", "cust:aster", "status", "OPEN", "ai", "inferred")])
    db.admit(conn, "p3", "2026-02-04T00:00Z")
    seen = [i for (i,) in conn.execute("SELECT stmt_id FROM current WHERE entity='cust:aster' AND approval='proposed'")]
    db.stage(conn, "extra", [row("r1", "cust:aster", "amount", "12.50", "ai", "inferred")])
    db.admit(conn, "extra", "2026-02-04T00:01Z")
    err = refused(db.approve, conn, "cust:aster", "owner", "D5", "2026-02-04T00:02Z", reviewed=seen)
    check("a proposal added since the review (another attribute) is refused by statement IDs", err and "#" in err, str(err))
    conn = fresh()
    db.stage(conn, "p", [row("r1", "cust:aster", "status", "CLOSED", "ai", "inferred", "2026-01-01", "2026-05-31"),
                         row("r2", "cust:aster", "status", "OPEN", "ai", "inferred", "2026-06-01")])
    db.admit(conn, "p", "2026-02-01T00:00Z")
    err = refused(db.approve, conn, "cust:aster", "owner", "D4", "2026-02-03T00:00Z", attr="status",
                  reviewed={"status": "CLOSED"})
    check("a dict can't stand for two proposals of one attribute", err and "statement" in err, str(err))


# 29.7 Cross-family review of v0.3.8: dictionary rows of one standing whose periods overlap with different values
# refuse the batch, even when they start on different days; consecutive periods still load.
def test_review_0387_dictionary_overlap_in_batch():
    conn = fresh()
    db.stage(conn, "dd", [row("a", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "steward", "supplied", "2026-03-01"),
                          row("b", "term:status", "allowed", "OPEN|CLOSED|FROZEN", "owner", "supplied", "2026-04-01")])
    err = refused(db.admit, conn, "dd", "2026-02-01T00:00Z")
    check("overlapping dictionary periods that disagree refuse the batch", err and "disagree" in err, str(err))
    db.stage(conn, "dd2", [row("a", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "steward", "supplied", "2026-03-01", "2026-03-31"),
                           row("b", "term:status", "allowed", "OPEN|CLOSED|FROZEN", "owner", "supplied", "2026-04-01")])
    check("positive control: consecutive periods load", refused(db.admit, conn, "dd2", "2026-02-01T00:01Z") is None)


def _status_rows(conn):
    return sorted(conn.execute("SELECT value, approval FROM current WHERE entity='cust:aster' AND attr='status'").fetchall())


def _open_holds(conn):
    return conn.execute("SELECT COUNT(*) FROM holds WHERE released_by IS NULL AND carried_to IS NULL").fetchone()[0]


def _two_holds(conn, allowed):
    """PAUSED held, then FROZEN held a day later (different batches), then the domain set to `allowed`."""
    db.stage(conn, "h1", [row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "h1", "2026-02-01T00:00Z")
    db.stage(conn, "h2", [row("r1", "cust:aster", "status", "FROZEN")])
    db.admit(conn, "h2", "2026-02-02T00:00Z")
    if allowed:
        db.stage(conn, "d", [row("t", "term:status", "allowed", allowed, "owner", "supplied")])
        db.admit(conn, "d", "2026-02-03T00:00Z")
    return [h for (h,) in conn.execute("SELECT hold_id FROM holds ORDER BY hold_id")]


# 30.1 Cross-family re-review of v0.3.8 (Codex on both boxes, Antigravity): reviewed= is exact. A single value covers
# only a proposal with no period; an attribute proposed but missing from the dict is unreviewed whatever its value
# ("nothing" included); a reviewed attribute with nothing proposed is refused.
def test_rereview_0381_reviewed_is_exact():
    conn = fresh()
    db.stage(conn, "p", [row("r1", "cust:aster", "status", "CLOSED", "ai", "inferred", None, "2026-03-01")])
    db.admit(conn, "p", "2026-02-01T00:00Z")
    err = refused(db.approve, conn, "cust:aster", "owner", "D1", "2026-02-02T00:00Z", attr="status", reviewed={"status": "CLOSED"})
    check("a single reviewed value doesn't cover a proposal with an end date", err and "reviewed" in err, str(err))
    err = refused(db.approve, conn, "cust:aster", "owner", "D2", "2026-02-02T00:00Z", attr="status",
                  reviewed={"status": ("CLOSED", None, "2026-03-01")})
    check("positive control: the value with its period is approved", err is None, str(err))
    conn = fresh()
    db.stage(conn, "p", [row("r1", "cust:aster", "status", "CLOSED", "ai", "inferred"),
                         row("r1", "cust:aster", "customer_name", "nothing", "ai", "inferred")])
    db.admit(conn, "p", "2026-02-01T00:00Z")
    err = outcome(db.approve, conn, "cust:aster", "owner", "D3", "2026-02-02T00:00Z", reviewed={"status": "CLOSED"})
    check("a proposal the dict doesn't name is unreviewed, even one whose value is 'nothing'",
          err and not err.startswith("error:") and "customer_name" in err, str(err))
    err = refused(db.approve, conn, "cust:aster", "owner", "D4", "2026-02-02T00:00Z", attr="status",
                  reviewed={"status": "CLOSED", "amount": "5"})
    check("a reviewed attribute with nothing proposed is refused", err and "amount" in err, str(err))


# 30.2 Cross-family re-review of v0.3.8 (Antigravity, Codex on derpy): a retried row that is already stored unchanged
# releases its hold, so no hold stays open that nothing can release.
def test_rereview_0382_unchanged_retry_releases():
    conn = fresh()
    db.stage(conn, "h", [row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "h", "2026-02-01T00:00Z")
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-02T00:00Z")
    db.stage(conn, "again", [row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "again", "2026-02-03T00:00Z")
    db.decide(conn, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-03T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry", "2026-02-04T00:00Z", "D")
    check("a retried row already stored as it is releases its hold", _open_holds(conn) == 0 and res["released"] == 1, str(res))


# 30.3 Cross-family re-review of v0.3.8 (Codex on beast, Antigravity): holds carried forward keep their original batch
# and order, so two words from different batches, held again together, don't meet as a conflict on the next retry.
def test_rereview_0383_carried_holds_keep_batch_order():
    conn = fresh()
    _two_holds(conn, None)
    db.decide(conn, "D1", "term:status", "try", "confirmed", "owner", "2026-02-03T00:00Z", effect="release")
    res = db.retry_holds(conn, "retry1", "2026-02-03T00:01Z", "D1")
    check("both are held again and carried", res["held"] == 2, str(res))
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED|FROZEN", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-04T00:00Z")
    db.decide(conn, "D2", "term:status", "add both", "confirmed", "owner", "2026-02-04T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry2", "2026-02-05T00:00Z", "D2")
    check("the later FROZEN is current, with no conflict and no hold left open",
          _status_rows(conn) == [("FROZEN", "approved")] and _open_holds(conn) == 0, str((_status_rows(conn), res)))


# 30.4 Cross-family re-review of v0.3.8 (Codex on both boxes, Antigravity): retrying holds one at a time gives the
# same answer as retrying them together, in either order: the later word is current.
def test_rereview_0384_split_retries_keep_order():
    for first, second in ((1, 0), (0, 1)):
        conn = fresh()
        ids = _two_holds(conn, "OPEN|CLOSED|PAUSED|FROZEN")
        for n, i in enumerate((first, second)):
            db.decide(conn, "D%d" % n, "holds:%d" % ids[i], "release", "confirmed", "owner", "2026-02-0%dT00:00Z" % (4 + 2 * n),
                      effect="release")
            db.retry_holds(conn, "retry%d" % n, "2026-02-0%dT00:00Z" % (5 + 2 * n), "D%d" % n)
        check("retrying %s first, then %s, leaves the later FROZEN current" % (("PAUSED", "FROZEN")[first],
              ("PAUSED", "FROZEN")[second]), _status_rows(conn) == [("FROZEN", "approved")], str(_status_rows(conn)))


# 30.5 Cross-family re-review of v0.3.8 (Codex on derpy): retrying one side of a conflict can't settle it.
def test_rereview_0385_one_side_of_a_conflict():
    conn = fresh()
    db.stage(conn, "c", [row("r1", "cust:aster", "status", "OPEN", "crm"), row("r2", "cust:aster", "status", "CLOSED", "billing")])
    db.admit(conn, "c", "2026-02-01T00:00Z")
    ids = [h for (h,) in conn.execute("SELECT hold_id FROM holds ORDER BY hold_id")]
    db.decide(conn, "D", "holds:%d" % ids[0], "take crm", "confirmed", "owner", "2026-02-01T00:01Z", effect="release")
    err = refused(db.retry_holds, conn, "retry", "2026-02-02T00:00Z", "D", codes=("HOLD-CONFLICT",))
    check("retrying one side of a conflict is refused", err and "together" in err, str(err))
    check("...and nothing became current", _status_rows(conn) == [], str(_status_rows(conn)))


# 30.6 Cross-family re-review of v0.3.8 (Antigravity, Codex on derpy): a store made by v0.3.7 (same version number,
# fewer hold columns) is upgraded when opened, so its first hold doesn't crash.
def test_rereview_0386_upgrade_v037_store():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "s.db")
    c = db.connect(path)
    old = ("hold_id", "batch_id", "source_row", "entity", "attr", "value", "source", "origin", "valid_from", "valid_to",
           "code", "reason", "held_at", "released_by", "released_at", "carried_to")
    for col in [r[1] for r in c.execute("PRAGMA table_info(holds)")]:
        if col not in old:
            c.execute("ALTER TABLE holds DROP COLUMN %s" % col)
    c.execute("PRAGMA user_version = 3")
    c.close()
    err, c = None, None
    try:   # opening is inside the check too: refusing to upgrade fails it, not the runner (audit 3, CW-P2-8)
        c = db.connect(path)
        dictionary_batch(c)
        db.stage(c, "h", [row("r1", "cust:aster", "status", "PAUSED")])
        db.admit(c, "h", "2026-02-01T00:00Z")
    except Exception as e:
        err = repr(e)
    check("a v0.3.7 store opens and takes its first hold", err is None, str(err))
    if c is not None:
        c.close()


# 28.7 Cross-family re-review of v0.3.7 (Codex on both boxes, Antigravity): a COMMIT that a real second connection
# blocks rolls back, so the next write that reports success (a decision, an admission) is still there after reopening.
def test_review_0377_commit_blocked_by_reader():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "s.db")
    a = db.connect(path)
    dictionary_batch(a)
    reader = sqlite3.connect(path, isolation_level=None)
    reader.execute("BEGIN")
    reader.execute("SELECT COUNT(*) FROM store").fetchone()   # a shared lock: a writer can't finish its COMMIT
    a.execute("PRAGMA busy_timeout = 50")
    err = None
    try:
        db.stage(a, "b", [row("r1", "cust:aster", "status", "OPEN")])
        db.admit(a, "b", "2026-02-01T00:00Z")
    except sqlite3.OperationalError as e:
        err = str(e)
    check("a COMMIT blocked by another connection's reader is reported", err is not None and "locked" in err, str(err))
    check("...and leaves no transaction open", not a.in_transaction)
    reader.execute("COMMIT")
    reader.close()
    db.decide(a, "D", "term:status", "note", "noted", "owner", "2026-02-02T00:00Z", effect="note")
    db.stage(a, "b2", [row("r1", "cust:birch", "status", "OPEN")])
    db.admit(a, "b2", "2026-02-02T00:00Z")
    a.close()
    again = db.connect(path)
    n = again.execute("SELECT COUNT(*) FROM current WHERE entity='cust:birch'").fetchone()[0]
    dec = again.execute("SELECT COUNT(*) FROM decisions WHERE decision_id='D'").fetchone()[0]
    check("the next decision and admit that reported success are there after reopening", (n, dec) == (1, 1), str((n, dec)))
    again.close()


def _legacy_reopen(conn, path):
    """Make a file store look like one v0.3.7 wrote (store version 3, holds without the v0.3.8 columns), then reopen it."""
    keep = ("hold_id", "batch_id", "source_row", "entity", "attr", "value", "source", "origin", "valid_from", "valid_to",
            "code", "reason", "held_at", "released_by", "released_at", "carried_to")
    for col in [r[1] for r in conn.execute("PRAGMA table_info(holds)")]:
        if col not in keep:
            conn.execute("ALTER TABLE holds DROP COLUMN %s" % col)
    conn.execute("PRAGMA user_version = 3")
    conn.close()
    return db.connect(path)


def _file_store():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "s.db")
    conn = db.connect(path)
    dictionary_batch(conn)
    return conn, path


# 31.1 Second cross-family re-review of v0.3.8 (Codex on both boxes): upgrading a v0.3.7 store keeps the order of the
# holds it had, including one a retry carried forward: a carried PAUSED never replaces a CLOSED learned after it.
def test_rereview2_0381_upgrade_keeps_carried_hold_time():
    conn, path = _file_store()
    db.stage(conn, "h", [row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "h", "2026-02-01T00:00Z")
    db.stage(conn, "c", [row("r1", "cust:aster", "status", "CLOSED")])
    db.admit(conn, "c", "2026-02-02T00:00Z")
    db.decide(conn, "D1", "term:status", "try", "confirmed", "owner", "2026-02-03T00:00Z", effect="release")
    db.retry_holds(conn, "retry1", "2026-02-03T00:01Z", "D1")
    conn = _legacy_reopen(conn, path)
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-04T00:00Z")
    db.decide(conn, "D2", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-04T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry2", "2026-02-05T00:00Z", "D2")
    check("after the upgrade, the carried PAUSED doesn't replace the later CLOSED", _status_rows(conn) == [("CLOSED", "approved")],
          str((_status_rows(conn), res)))
    conn.close()
    conn, path = _file_store()   # same minute: the hold's batch stored a row, so the later CLOSED is known to be later
    db.stage(conn, "h", [row("r0", "cust:birch", "status", "OPEN"), row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "h", "2026-02-01T00:00Z")
    db.stage(conn, "c", [row("r1", "cust:aster", "status", "CLOSED")])
    db.admit(conn, "c", "2026-02-01T00:00Z")
    conn = _legacy_reopen(conn, path)
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-01T00:01Z")
    db.decide(conn, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-01T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry", "2026-02-01T00:02Z", "D")
    check("...and a CLOSED written later in the hold's own minute stays current", _status_rows(conn) == [("CLOSED", "approved")],
          str((_status_rows(conn), res)))
    conn.close()
    conn, path = _file_store()   # same minute, and the hold's batch stored nothing: batch order still says CLOSED is later
    db.stage(conn, "h", [row("r1", "cust:aster", "status", "PAUSED")])
    db.admit(conn, "h", "2026-02-01T00:00Z")
    db.stage(conn, "c", [row("r1", "cust:aster", "status", "CLOSED")])
    db.admit(conn, "c", "2026-02-01T00:00Z")
    conn = _legacy_reopen(conn, path)
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-01T00:01Z")
    db.decide(conn, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-01T00:01Z", effect="release")
    res = db.retry_holds(conn, "retry", "2026-02-01T00:02Z", "D")
    check("...and so does a CLOSED from a later batch in the minute of a hold-only batch",
          _status_rows(conn) == [("CLOSED", "approved")] and res.get("overtaken") == 1, str((_status_rows(conn), res)))
    conn.close()
    for legacy in (False, True, "v2"):   # fourth pass (Codex on derpy): an approval earlier in the minute of a batch
        conn, path = _file_store()   # that stored a row and held another is before the hold, upgraded or not, even if
        # the decision came from a store too old to record the last hold it saw ("v2")
        db.stage(conn, "p", [row("r1", "cust:aster", "status", "OPEN", "ai", "inferred")])
        db.admit(conn, "p", "2026-01-31T00:00Z")
        db.approve(conn, "cust:aster", "owner", "A", "2026-02-01T00:00Z", attr="status")
        db.stage(conn, "h", [row("r0", "cust:birch", "status", "OPEN"), row("r1", "cust:aster", "status", "PAUSED")])
        db.admit(conn, "h", "2026-02-01T00:00Z")
        if legacy == "v2":
            conn.execute("UPDATE decisions SET seen_hold = NULL")
        if legacy:
            conn = _legacy_reopen(conn, path)
        db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
        db.admit(conn, "d", "2026-02-01T00:01Z")
        db.decide(conn, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-01T00:01Z", effect="release")
        res = db.retry_holds(conn, "retry", "2026-02-01T00:02Z", "D")
        rows = _status_rows(conn)
        check("...and a PAUSED held after a same-minute approval becomes current (%s)"
              % {False: "fresh", True: "upgraded", "v2": "upgraded, decision without seen_hold"}[legacy],
              rows and rows[0][0] == "PAUSED", str((rows, res)))
        conn.close()


# 31.2 Second cross-family re-review of v0.3.8 (Codex on derpy): after the upgrade, two words from different batches that
# a retry carried together keep their batches and order, retried together or one at a time.
def test_rereview2_0382_upgrade_keeps_batch_order():
    for split in (False, True):
        conn, path = _file_store()
        _two_holds(conn, None)
        db.decide(conn, "D1", "term:status", "try", "confirmed", "owner", "2026-02-03T00:00Z", effect="release")
        db.retry_holds(conn, "retry1", "2026-02-03T00:01Z", "D1")
        conn = _legacy_reopen(conn, path)
        db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED|FROZEN", "owner", "supplied")])
        db.admit(conn, "d", "2026-02-04T00:00Z")
        open_ids = {v: h for (h, v) in conn.execute("SELECT hold_id, value FROM holds WHERE released_by IS NULL"
                                                    " AND carried_to IS NULL")}
        if split:
            for n, v in enumerate(("FROZEN", "PAUSED")):
                db.decide(conn, "S%d" % n, "holds:%d" % open_ids[v], "release", "confirmed", "owner",
                          "2026-02-0%dT00:00Z" % (5 + 2 * n), effect="release")
                db.retry_holds(conn, "rs%d" % n, "2026-02-0%dT00:00Z" % (6 + 2 * n), "S%d" % n)
        else:
            db.decide(conn, "D2", "term:status", "add both", "confirmed", "owner", "2026-02-05T00:00Z", effect="release")
            db.retry_holds(conn, "retry2", "2026-02-06T00:00Z", "D2")
        check("after the upgrade, retried %s, the later FROZEN is current with no hold left open"
              % ("one at a time" if split else "together"),
              _status_rows(conn) == [("FROZEN", "approved")] and _open_holds(conn) == 0, str(_status_rows(conn)))
        conn.close()


# 31.3 Second cross-family re-review of v0.3.8 (Antigravity): a caller can't stage a row that poses as a retry's.
def test_rereview2_0383_no_posing_as_a_retry():
    conn = fresh()
    err = refused(db.stage, conn, "b", [row("retry-of-hold-1", "cust:aster", "status", "OPEN")])
    check("a source row named like a retry's is refused at staging", err and "retry" in err, str(err))


# 31.4 Second cross-family re-review of v0.3.8 (Antigravity): a malformed reviewed entry is refused, not a crash.
def test_rereview2_0384_malformed_reviewed():
    conn = fresh()
    db.stage(conn, "p", [row("r1", "cust:aster", "status", "CLOSED", "ai", "inferred")])
    db.admit(conn, "p", "2026-02-01T00:00Z")
    err = outcome(db.approve, conn, "cust:aster", "owner", "D", "2026-02-02T00:00Z", attr="status",
                  reviewed={"status": ("CLOSED", None)})
    check("a reviewed entry that isn't (value, valid_from, valid_to) is refused", err and "reviewed" in err, str(err))


# 31.5 Second cross-family re-review of v0.3.8 (Antigravity): conflicts over separate periods are separate conflicts,
# so retrying both sides of one doesn't wait on the other.
def test_rereview2_0385_separate_period_conflicts():
    conn = fresh()
    db.stage(conn, "c", [row("j1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-01-31"),
                         row("j2", "cust:aster", "status", "CLOSED", "billing", "observed", "2026-01-01", "2026-01-31"),
                         row("m1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-03-01", "2026-03-31"),
                         row("m2", "cust:aster", "status", "CLOSED", "billing", "observed", "2026-03-01", "2026-03-31")])
    db.admit(conn, "c", "2026-02-01T00:00Z")
    jan = [h for (h,) in conn.execute("SELECT hold_id FROM holds WHERE valid_from='2026-01-01' ORDER BY hold_id")]
    db.decide(conn, "D", "holds:%d,%d" % tuple(jan), "retry January", "confirmed", "owner", "2026-02-01T00:01Z", effect="release")
    err = refused(db.retry_holds, conn, "retry", "2026-02-02T00:00Z", "D", codes=("HOLD-CONFLICT",))
    check("both sides of the January conflict retry without the March one", err is None, str(err))


# 32.1 Review lenses NB60: a reversed period never hides an undefined attribute or a wrong type. The batch is refused,
# as it is with a forward period; a well-formed reversed period is still held.
def test_lens_nb60_reversed_span_after_term_checks():
    for r, why in ((row("1", "cust:aster", "no_such_attr", "x", "crm", "observed", "2026-03-01", "2026-02-01"), "undefined attribute"),
                   (row("1", "cust:aster", "amount", "lots", "crm", "observed", "2026-03-01", "2026-02-01"), "wrong type")):
        conn = fresh()
        db.stage(conn, "b", [r])
        err = refused(db.admit, conn, "b", "2026-02-02T00:00Z")
        check("a row with an %s and a reversed period is refused, not held" % why, err is not None, str(err))
    conn = fresh()
    db.stage(conn, "b", [row("1", "cust:aster", "amount", "5", "crm", "observed", "2026-03-01", "2026-02-01")])
    res = db.admit(conn, "b", "2026-02-02T00:00Z")
    check("positive control: a well-formed row with a reversed period is held", res["held"] == 1, str(res))


# 33.1 Fourth cross-family pass on v0.3.8 (Antigravity on derpy): an approval earlier in the minute of a batch that
# stored nothing but holds is before the hold, upgraded or not (the decision saw no hold yet).
def test_pass4_0331_approval_before_hold_only_batch():
    for legacy in (False, True):
        conn, path = _file_store()
        db.stage(conn, "p", [row("r1", "cust:aster", "status", "OPEN", "ai", "inferred")])
        db.admit(conn, "p", "2026-01-31T00:00Z")
        db.approve(conn, "cust:aster", "owner", "A", "2026-02-01T00:00Z", attr="status")
        db.stage(conn, "h", [row("r1", "cust:aster", "status", "PAUSED")])
        db.admit(conn, "h", "2026-02-01T00:00Z")
        label = "fresh"
        if legacy:
            if getattr(conn, "backend", None) == "duckdb":
                conn.close()
                conn = db.connect(path)
                label = "native reopen"
            else:
                conn = _legacy_reopen(conn, path)
                label = "upgraded"
        db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
        db.admit(conn, "d", "2026-02-01T00:01Z")
        db.decide(conn, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-01T00:01Z", effect="release")
        res = db.retry_holds(conn, "retry", "2026-02-01T00:02Z", "D")
        rows = _status_rows(conn)
        check("a PAUSED held after a same-minute approval, in a batch of holds only, becomes current (%s)"
              % label, rows == [("PAUSED", "approved")], str((rows, res)))
        conn.close()


# 33.2 Fourth cross-family pass on v0.3.8 (Antigravity on derpy): an AI proposal written after a held observed word
# doesn't overtake it. The retried word becomes the approved value and the proposal keeps waiting beside it, so
# rejecting the proposal leaves the observed value, and approving it replaces it.
def test_pass4_0332_proposal_never_overtakes_approved_retry():
    for verdict in ("reject", "approve"):
        conn = fresh()
        db.stage(conn, "h", [row("r1", "cust:aster", "status", "PAUSED")])
        db.admit(conn, "h", "2026-02-01T00:00Z")
        db.stage(conn, "p", [row("r1", "cust:aster", "status", "CLOSED", "ai", "inferred")])
        db.admit(conn, "p", "2026-02-02T00:00Z")
        db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
        db.admit(conn, "d", "2026-02-03T00:00Z")
        db.decide(conn, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-03T00:01Z", effect="release")
        res = db.retry_holds(conn, "retry", "2026-02-03T00:02Z", "D")
        rows = _status_rows(conn)
        check("after the retry, the observed PAUSED is approved and the AI's CLOSED still waits (%s next)" % verdict,
              rows == [("CLOSED", "proposed"), ("PAUSED", "approved")], str((rows, res)))
        try:
            getattr(db, verdict)(conn, "cust:aster", "owner", "V", "2026-02-04T00:00Z", attr="status")
            err = None
        except db.Refusal as e:
            err = str(e)
        want = [("PAUSED", "approved")] if verdict == "reject" else [("CLOSED", "approved")]
        check("...and %sing the proposal leaves %s" % (verdict[:-1] if verdict.endswith("e") else verdict, want[0][0]),
              err is None and _status_rows(conn) == want, str((_status_rows(conn), err)))


# 32.2 Review lenses NB61: a 'name' value can't hold an SQL comment ("--").
def test_lens_nb61_name_refuses_comment():
    check("'a--b' isn't a name", not db._type_ok("name", "a--b"))
    check("positive control: 'a-b' is a name", db._type_ok("name", "a-b"))


# 32.3 Review lenses NB71a: a number padded with Unicode spaces isn't a number (it would be stored as given, and SQLite
# reads it as 0). Witnesses the cold read's break 9 fix, which stopped trimming typed values.
def test_lens_nb71a_unicode_padding_not_a_number():
    check("an ideographic space before 500.00 isn't a decimal", not db._type_ok("decimal", "\u3000500.00"))
    check("...nor before an integer", not db._type_ok("integer", "\u30005"))


# 34.1 Blind read 2026-12-26 (Antigravity, BUG-09): C8 binds a key's whole reading, not just its meaning. Which
# dictionary attributes bind is a row (term-attrs.csv, binds=yes): a different unit, grain or period anchor under a key
# that already has one is refused, by the gate and at approval; an attribute that doesn't bind (owner) may change.
def test_blind_bug09_bound_attributes_are_fixed():
    conn = fresh()
    db.stage(conn, "g", [row("1", "term:amount", "grain", "one order", "steward", "supplied"),
                         row("2", "term:amount", "owner", "finance", "steward", "supplied")])
    db.admit(conn, "g", "2026-01-02T00:00Z")
    for key, attr, value in (("amount", "unit", "EUR"), ("amount", "grain", "one order line"),
                             ("contract_end", "blank_meaning", "contract not yet signed")):
        db.stage(conn, "x" + attr, [row("1", "term:" + key, attr, value, "steward", "supplied")])
        err = refused(db.admit, conn, "x" + attr, "2026-01-03T00:00Z")
        check("a different %s under a key that has one is refused (C8)" % attr, err and "C8" in err, str(err))
    db.stage(conn, "o", [row("1", "term:amount", "owner", "sales", "steward", "supplied")])
    err = refused(db.admit, conn, "o", "2026-01-03T00:00Z")
    check("positive control: the owner, which doesn't bind, may change", err is None, str(err))
    db.stage(conn, "ai", [row("1", "term:amount", "unit", "EUR", "ai", "inferred")])
    err = refused(db.admit, conn, "ai", "2026-01-04T00:00Z")
    check("an AI unit that differs from the approved one is refused (C8)", err and "C8" in err, str(err))
    db.stage(conn, "ai2", [row("1", "term:customer_name", "unit", "characters", "ai", "inferred", "2026-03-01")])
    db.admit(conn, "ai2", "2026-01-04T00:01Z")   # a dated AI draft waits while the key has no unit
    db.stage(conn, "u", [row("1", "term:customer_name", "unit", "letters", "steward", "supplied")])
    db.admit(conn, "u", "2026-01-04T00:02Z")
    err = refused(db.approve, conn, "term:customer_name", "owner", "A", "2026-01-05T00:00Z", attr="unit")
    check("approving the dated AI unit beside the person's unit is refused (C8)", err and "C8" in err, str(err))
    conn = fresh()
    db.stage(conn, "p", [row("1", "term:amount", "period_anchor", "order day", "steward", "supplied")])
    db.admit(conn, "p", "2026-01-02T00:00Z")
    db.stage(conn, "p2", [row("1", "term:amount", "period_anchor", "ship day", "steward", "supplied")])
    err = refused(db.admit, conn, "p2", "2026-01-03T00:00Z")
    check("a different period anchor is refused too (C8)", err and "C8" in err, str(err))



def _spans(conn, ent="cust:aster"):
    return sorted((r[2] or "", r[3] or "", r[0], r[1]) for r in conn.execute(
        "SELECT value, approval, valid_from, valid_to FROM current WHERE entity=? AND attr='status'", (ent,)))


# 34.2 Blind read 2026-12-26 (Antigravity, BUG-02): an approved value from a later batch whose period overlaps an
# approved value the same source stated earlier, with a different start, replaces it for the overlap, as a later value
# for the same start always did (C6): the older value keeps only the days outside the newer period, and its full span
# stays in history. A proposal waits beside and trims only once approved. Two sources disagreeing is a conflict that
# stays visible (never won by arrival order).
def test_blind_bug02_overlap_across_batches():
    conn = fresh()
    db.stage(conn, "b1", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "b1", "2026-02-01T00:00Z")
    db.stage(conn, "b2", [row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-06-01", "2026-12-31")])
    db.admit(conn, "b2", "2026-02-02T00:00Z")
    check("a later CLOSED from June ends the earlier OPEN on May 31",
          _spans(conn) == [("2026-01-01", "2026-05-31", "OPEN", "approved"), ("2026-06-01", "2026-12-31", "CLOSED", "approved")],
          str(_spans(conn)))
    july = [r[2] for r in db.believed(conn, "2026-02-02T00:00Z", "2026-07-01") if r[0] == "cust:aster"]
    check("July reads one approved value, CLOSED", july == ["CLOSED"], str(july))
    before = [(r[2], r[5], r[6]) for r in db.believed(conn, "2026-02-01T00:00Z") if r[0] == "cust:aster"]
    check("what was believed before the second batch is unchanged: OPEN for the whole year",
          before == [("OPEN", "2026-01-01", "2026-12-31")], str(before))
    conn = fresh()   # a later period inside an earlier one splits it
    db.stage(conn, "b1", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "b1", "2026-02-01T00:00Z")
    db.stage(conn, "b2", [row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-03-01", "2026-03-31")])
    db.admit(conn, "b2", "2026-02-02T00:00Z")
    check("a CLOSED March inside an OPEN year leaves OPEN before and after it",
          _spans(conn) == [("2026-01-01", "2026-02-28", "OPEN", "approved"), ("2026-03-01", "2026-03-31", "CLOSED", "approved"),
                           ("2026-04-01", "2026-12-31", "OPEN", "approved")], str(_spans(conn)))
    conn = fresh()   # open-ended periods, and a value with no period at all
    db.stage(conn, "b1", [row("1", "cust:aster", "status", "OPEN")])
    db.admit(conn, "b1", "2026-02-01T00:00Z")
    db.stage(conn, "b2", [row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-06-01")])
    db.admit(conn, "b2", "2026-02-02T00:00Z")
    check("a CLOSED from June on ends an always-valid OPEN on May 31",
          _spans(conn) == [("", "2026-05-31", "OPEN", "approved"), ("2026-06-01", "", "CLOSED", "approved")], str(_spans(conn)))
    conn = fresh()   # a proposal waits beside and trims nothing until approved
    db.stage(conn, "b1", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "b1", "2026-02-01T00:00Z")
    db.stage(conn, "p", [row("1", "cust:aster", "status", "CLOSED", "ai", "inferred", "2026-06-01", "2026-12-31")])
    db.admit(conn, "p", "2026-02-02T00:00Z")
    check("an AI's overlapping CLOSED waits beside the OPEN year, which stays whole",
          _spans(conn) == [("2026-01-01", "2026-12-31", "OPEN", "approved"), ("2026-06-01", "2026-12-31", "CLOSED", "proposed")],
          str(_spans(conn)))
    db.approve(conn, "cust:aster", "owner", "A", "2026-02-03T00:00Z", attr="status")
    check("...and approving it ends the OPEN on May 31",
          _spans(conn) == [("2026-01-01", "2026-05-31", "OPEN", "approved"), ("2026-06-01", "2026-12-31", "CLOSED", "approved")],
          str(_spans(conn)))
    conn = fresh()   # the same value restated over an overlapping period: one row per day, so readers never count
    db.stage(conn, "b1", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "b1", "2026-02-01T00:00Z")   # two agreeing rows as two values (fourth pass on v0.3.9, B11)
    db.stage(conn, "b2", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-06-01", "2027-06-30")])
    db.admit(conn, "b2", "2026-02-02T00:00Z")
    check("an agreeing restatement from the same source trims too: one approved row per day",
          _spans(conn) == [("2026-01-01", "2026-05-31", "OPEN", "approved"), ("2026-06-01", "2027-06-30", "OPEN", "approved")],
          str(_spans(conn)))
    conn = fresh()   # two sources disagreeing over overlapping days is a conflict: both stay, as the semantic layer expects
    db.stage(conn, "b1", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "b1", "2026-02-01T00:00Z")
    db.stage(conn, "b2", [row("1", "cust:aster", "status", "CLOSED", "billing", "observed", "2026-06-01", "2026-12-31")])
    db.admit(conn, "b2", "2026-02-02T00:00Z")
    check("another source's overlapping CLOSED trims nothing: the disagreement stays visible, not won by arrival",
          _spans(conn) == [("2026-01-01", "2026-12-31", "OPEN", "approved"), ("2026-06-01", "2026-12-31", "CLOSED", "approved")],
          str(_spans(conn)))
    conn = fresh()   # a retried word is as old as when it was held: a newer overlapping value keeps its days
    db.stage(conn, "h", [row("1", "cust:aster", "status", "PAUSED", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "h", "2026-02-01T00:00Z")
    db.stage(conn, "c", [row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-06-01", "2026-12-31")])
    db.admit(conn, "c", "2026-02-02T00:00Z")
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-03T00:00Z")
    db.decide(conn, "D", "term:status", "add PAUSED", "confirmed", "owner", "2026-02-03T00:01Z", effect="release")
    db.retry_holds(conn, "retry", "2026-02-03T00:02Z", "D")
    check("a retried PAUSED year, held before a CLOSED from June, keeps only January to May",
          _spans(conn) == [("2026-01-01", "2026-05-31", "PAUSED", "approved"), ("2026-06-01", "2026-12-31", "CLOSED", "approved")],
          str(_spans(conn)))



# 35.1 Cross-family review of v0.3.9 (Codex on both boxes, Antigravity): a retried word overlapping two newer periods
# kept the days of the second one too; a trimmed piece took a new place in write order, so a word held before the trim
# lost to it (and a proposal looked stale beside it); an undated value corrected from the first calendar day crashed.
# A piece keeps the place of the word it came from; a retried word yields to every newer period it overlaps.
def _held_then(conn, held, later, allow):
    """Hold `held` (its value isn't allowed yet), admit `later` batches, then allow it and retry."""
    db.stage(conn, "h", [held])
    db.admit(conn, "h", "2026-02-01T00:10Z")
    for i, batch in enumerate(later):
        db.stage(conn, "l%d" % i, batch)
        db.admit(conn, "l%d" % i, "2026-02-02T00:%02dZ" % i)
    db.stage(conn, "d", [row("t", "term:status", "allowed", allow, "owner", "supplied")])
    db.admit(conn, "d", "2026-02-03T00:00Z")
    db.decide(conn, "D", "term:status", "allow", "confirmed", "owner", "2026-02-03T00:01Z", effect="release")
    return db.retry_holds(conn, "retry", "2026-02-03T00:02Z", "D")


def test_review_v039_overlap_order():
    conn = fresh()
    result = _held_then(conn, row("1", "cust:aster", "status", "PAUSED", "ai", "inferred", "2026-01-01", "2026-06-30"),
                        [[row("1", "cust:aster", "status", "CLOSED", "erp", "observed", "2025-12-01", "2026-01-31")],
                         [row("1", "cust:aster", "status", "LATE", "erp", "observed", "2026-02-01", "2026-06-30")]],
                        "OPEN|CLOSED|PAUSED|LATE")
    check("two newer periods fully cover the older pending retry",
          result["overtaken"] == 1 and all(v != "PAUSED" for _, _, v, _ in _spans(conn)), str(_spans(conn)))
    conn = fresh()
    _held_then(conn, row("1", "cust:aster", "status", "PAUSED", "crm", "observed", "2026-01-01", "2026-12-31"),
               [[row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-03-01", "2026-03-31")],
                [row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-09-01", "2026-09-30")]],
               "OPEN|CLOSED|PAUSED")
    check("a retried PAUSED year yields March and September to the two newer CLOSED months",
          _spans(conn) == [("2026-01-01", "2026-02-28", "PAUSED", "approved"), ("2026-03-01", "2026-03-31", "CLOSED", "approved"),
                           ("2026-04-01", "2026-08-31", "PAUSED", "approved"), ("2026-09-01", "2026-09-30", "CLOSED", "approved"),
                           ("2026-10-01", "2026-12-31", "PAUSED", "approved")], str(_spans(conn)))
    for approve in (False, True):   # a piece is as old as the word it came from
        conn = fresh()
        db.stage(conn, "b", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
        db.admit(conn, "b", "2026-02-01T00:00Z")
        mar = row("1", "cust:aster", "status", "CLOSED", "ai" if approve else "crm", "inferred" if approve else "observed",
                  "2026-03-01", "2026-03-31")
        db.stage(conn, "h", [row("1", "cust:aster", "status", "LATE", "crm", "observed", "2026-07-01", "2026-07-31")])
        db.admit(conn, "h", "2026-02-01T00:10Z")
        db.stage(conn, "m", [mar])
        db.admit(conn, "m", "2026-02-02T00:00Z")
        if approve:
            db.approve(conn, "cust:aster", "owner", "A", "2026-02-02T00:01Z", attr="status")
        db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|LATE", "owner", "supplied")])
        db.admit(conn, "d", "2026-02-03T00:00Z")
        db.decide(conn, "D", "term:status", "allow", "confirmed", "owner", "2026-02-03T00:01Z", effect="release")
        db.retry_holds(conn, "retry", "2026-02-03T00:02Z", "D")
        check("a LATE July held before a March correction%s still replaces the OPEN days left after it"
              % (" approved by a person" if approve else ""),
              _spans(conn) == [("2026-01-01", "2026-02-28", "OPEN", "approved"), ("2026-03-01", "2026-03-31", "CLOSED", "approved"),
                               ("2026-04-01", "2026-06-30", "OPEN", "approved"), ("2026-07-01", "2026-07-31", "LATE", "approved"),
                               ("2026-08-01", "2026-12-31", "OPEN", "approved")], str(_spans(conn)))
    conn = fresh()   # a retried word between an older value and a newer one
    db.stage(conn, "b", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "b", "2026-02-01T00:00Z")
    _held_then(conn, row("1", "cust:aster", "status", "PAUSED", "crm", "observed", "2026-06-01", "2026-12-31"),
               [[row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-09-01", "2026-09-30")]], "OPEN|CLOSED|PAUSED")
    check("a retried PAUSED from June replaces the older OPEN and yields September to the newer CLOSED",
          _spans(conn) == [("2026-01-01", "2026-05-31", "OPEN", "approved"), ("2026-06-01", "2026-08-31", "PAUSED", "approved"),
                           ("2026-09-01", "2026-09-30", "CLOSED", "approved"), ("2026-10-01", "2026-12-31", "PAUSED", "approved")],
          str(_spans(conn)))
    conn = fresh()   # a piece doesn't make an older proposal look stale
    db.stage(conn, "b", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "b", "2026-02-01T00:00Z")
    db.stage(conn, "p", [row("1", "cust:aster", "status", "CLOSED", "ai", "inferred", "2026-01-01", "2026-02-28")])
    db.admit(conn, "p", "2026-02-01T00:10Z")
    db.stage(conn, "m", [row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-03-01", "2026-03-31")])
    db.admit(conn, "m", "2026-02-02T00:00Z")
    err = refused(db.approve, conn, "cust:aster", "owner", "A", "2026-02-03T00:00Z", attr="status")
    check("a January-February proposal written after the OPEN year can be approved after a March trim", err is None, str(err))
    conn = fresh()   # the first calendar day
    db.stage(conn, "b", [row("1", "cust:aster", "status", "OPEN")])
    db.admit(conn, "b", "2026-02-01T00:00Z")
    db.stage(conn, "c", [row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "0001-01-01", "2026-05-31")])
    err = refused(db.admit, conn, "c", "2026-02-02T00:00Z")
    check("a correction from the first calendar day leaves the undated OPEN only after it, without a crash",
          err is None and _spans(conn) == [("0001-01-01", "2026-05-31", "CLOSED", "approved"), ("2026-06-01", "", "OPEN", "approved")],
          "%s %s" % (err, _spans(conn)))


# 35.3 Second pass on v0.3.9 (Codex on both boxes): a piece a trim left starts where the trim ended, so a held word
# with that same start replaced the whole piece (C6 keys on the start) and its later days were lost; admitting the word
# when it was held would have kept them. A piece's start isn't a statement: a word with the same start replaces only
# its own days of it, at the gate, on a retry and at approval.
def test_review_v039_piece_start():
    expect = [("2026-01-01", "2026-02-28", "OPEN", "approved"), ("2026-03-01", "2026-03-31", "CLOSED", "approved"),
              ("2026-04-01", "2026-04-30", "PAUSED", "approved"), ("2026-05-01", "2026-12-31", "OPEN", "approved")]
    conn = fresh()
    db.stage(conn, "b", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "b", "2026-02-01T00:00Z")
    _held_then(conn, row("1", "cust:aster", "status", "PAUSED", "crm", "observed", "2026-04-01", "2026-04-30"),
               [[row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-03-01", "2026-03-31")]], "OPEN|CLOSED|PAUSED")
    check("a PAUSED April held before a March correction keeps OPEN from May on when retried", _spans(conn) == expect,
          str(_spans(conn)))
    conn = fresh()   # the same, admitted in that order with no hold: the two must agree
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-01-31T00:00Z")
    for i, (v, vf, vt) in enumerate((("OPEN", "2026-01-01", "2026-12-31"), ("CLOSED", "2026-03-01", "2026-03-31"),
                                     ("PAUSED", "2026-04-01", "2026-04-30"))):
        db.stage(conn, "b%d" % i, [row("1", "cust:aster", "status", v, "crm", "observed", vf, vt)])
        db.admit(conn, "b%d" % i, "2026-02-0%dT00:00Z" % (i + 1))
    check("...as when April is admitted after the March correction", _spans(conn) == expect, str(_spans(conn)))
    conn = fresh()   # and through a person's approval
    db.stage(conn, "b", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "b", "2026-02-01T00:00Z")
    db.stage(conn, "c", [row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-03-01", "2026-03-31")])
    db.admit(conn, "c", "2026-02-02T00:00Z")
    db.stage(conn, "p", [row("1", "cust:aster", "status", "OPEN", "ai", "inferred", "2026-04-01", "2026-04-30")])
    db.admit(conn, "p", "2026-02-02T00:01Z")
    db.approve(conn, "cust:aster", "owner", "A", "2026-02-03T00:00Z", attr="status")
    days = len({datetime.date.fromisoformat(a) + datetime.timedelta(n) for a, b, v, _ in _spans(conn) if v == "OPEN"
                for n in range((datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days + 1)})
    check("approving an April with a piece's start keeps every OPEN day outside March (334 days)", days == 334, str(_spans(conn)))

# 35.4 Third pass on v0.3.9 (Codex on BEAST, Antigravity): a piece still entered C6's same-start match, so a held word
# older than a piece was overtaken whole and lost the days the piece doesn't cover, and a piece's start let another
# source's value replace it (or a source's own correction pick the piece instead of its own row). A piece is matched
# by its days only, in _trim_overlaps, never by its start.
def test_review_v039_piece_not_a_start():
    conn = fresh()
    db.stage(conn, "h", [row("1", "cust:aster", "status", "PAUSED", "crm", "observed", "2026-04-01", "2027-06-30")])
    db.admit(conn, "h", "2026-02-01T00:00Z")
    for i, (v, vf, vt) in enumerate((("OPEN", "2026-01-01", "2026-12-31"), ("CLOSED", "2026-03-01", "2026-03-31"))):
        db.stage(conn, "b%d" % i, [row("1", "cust:aster", "status", v, "crm", "observed", vf, vt)])
        db.admit(conn, "b%d" % i, "2026-02-02T00:0%dZ" % i)
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-03T00:00Z")
    db.decide(conn, "D", "term:status", "allow", "confirmed", "owner", "2026-02-03T00:01Z", effect="release")
    db.retry_holds(conn, "retry", "2026-02-03T00:02Z", "D")
    check("a PAUSED held before the OPEN year keeps its 2027 days when a newer piece starts where it does",
          _spans(conn) == [("2026-01-01", "2026-02-28", "OPEN", "approved"), ("2026-03-01", "2026-03-31", "CLOSED", "approved"),
                           ("2026-04-01", "2026-12-31", "OPEN", "approved"), ("2027-01-01", "2027-06-30", "PAUSED", "approved")],
          str(_spans(conn)))
    conn = fresh()
    db.stage(conn, "h", [row("1", "cust:aster", "status", "LATE", "crm", "observed", "2026-07-01", "2026-12-31")])
    db.admit(conn, "h", "2026-02-01T00:00Z")
    for i, (v, vf, vt) in enumerate((("OPEN", "2026-01-01", "2026-09-30"), ("CLOSED", "2026-02-01", "2026-06-30"))):
        db.stage(conn, "b%d" % i, [row("1", "cust:aster", "status", v, "crm", "observed", vf, vt)])
        db.admit(conn, "b%d" % i, "2026-02-02T00:0%dZ" % i)
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|LATE", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-03T00:00Z")
    db.decide(conn, "D", "term:status", "allow", "confirmed", "owner", "2026-02-03T00:01Z", effect="release")
    db.retry_holds(conn, "retry", "2026-02-03T00:02Z", "D")
    check("a LATE July-December held before a newer July-September piece keeps October to December",
          _spans(conn) == [("2026-01-01", "2026-01-31", "OPEN", "approved"), ("2026-02-01", "2026-06-30", "CLOSED", "approved"),
                           ("2026-07-01", "2026-09-30", "OPEN", "approved"), ("2026-10-01", "2026-12-31", "LATE", "approved")],
          str(_spans(conn)))
    conn = fresh()
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-01-31T00:00Z")
    for i, (v, src, vf, vt) in enumerate((("OPEN", "crm", "2026-01-01", "2026-12-31"), ("CLOSED", "crm", "2026-03-01", "2026-03-31"),
                                          ("PAUSED", "billing", "2026-04-01", "2026-04-30"))):
        db.stage(conn, "b%d" % i, [row("1", "cust:aster", "status", v, src, "observed", vf, vt)])
        db.admit(conn, "b%d" % i, "2026-02-0%dT00:00Z" % (i + 1))
    check("another source's April beside a piece that starts in April is a conflict, as it would be in May",
          ("2026-04-01", "2026-12-31", "OPEN", "approved") in _spans(conn)
          and ("2026-04-01", "2026-04-30", "PAUSED", "approved") in _spans(conn), str(_spans(conn)))
    db.stage(conn, "b9", [row("1", "cust:aster", "status", "CLOSED", "billing", "observed", "2026-04-01", "2026-04-30")])
    db.admit(conn, "b9", "2026-02-09T00:00Z")
    billing = [r[0] for r in conn.execute("SELECT value FROM current WHERE entity='cust:aster' AND source='billing'"
                                          " AND approval='approved'")]
    check("...and billing's own April correction replaces billing's April, not crm's piece", billing == ["CLOSED"],
          str(billing))

# 35.5 Fourth pass on v0.3.9 (Antigravity, Codex on both boxes): an approved April that agreed with an April-December
# piece stood beside it, two rows for one day that the semantic layer read as a conflict; and approve()'s stale check
# matched a piece by its start, so an older April proposal was refused when March ended on the 31st but approved when it
# ended on the 30th.
def _one_row_per_day(conn, source="crm"):
    days = {}
    for vf, vt in conn.execute("SELECT valid_from, valid_to FROM current WHERE entity='cust:aster' AND attr='status'"
                               " AND approval='approved' AND source=?", (source,)):
        d = datetime.date.fromisoformat(vf)
        while d <= datetime.date.fromisoformat(vt):
            days[d] = days.get(d, 0) + 1
            d += datetime.timedelta(1)
    return max(days.values()) == 1


def test_review_v039_agreeing_and_stale():
    conn = fresh()
    db.stage(conn, "b", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "b", "2026-02-01T00:00Z")
    db.stage(conn, "c", [row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-03-01", "2026-03-31")])
    db.admit(conn, "c", "2026-02-02T00:00Z")
    db.stage(conn, "p", [row("1", "cust:aster", "status", "OPEN", "ai", "inferred", "2026-04-01", "2026-04-30")])
    db.admit(conn, "p", "2026-02-02T00:01Z")
    db.approve(conn, "cust:aster", "owner", "A", "2026-02-03T00:00Z", attr="status")
    check("an approved April that agrees with the April-December piece leaves one approved row per day",
          _one_row_per_day(conn) and _one_row_per_day(conn, "ai") and len(conn.execute(
              "SELECT 1 FROM current WHERE entity='cust:aster' AND approval='approved' AND valid_from <= '2026-04-15'"
              " AND valid_to >= '2026-04-15'").fetchall()) == 1, str(_spans(conn)))
    for march_end in ("2026-03-30", "2026-03-31"):
        conn = fresh()
        db.stage(conn, "p", [row("1", "cust:aster", "status", "CLOSED", "ai", "inferred", "2026-04-01", "2026-04-30")])
        db.admit(conn, "p", "2026-02-01T00:00Z")
        db.stage(conn, "b", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
        db.admit(conn, "b", "2026-02-01T00:01Z")
        db.stage(conn, "c", [row("1", "cust:aster", "status", "CLOSED", "crm", "observed", "2026-03-01", march_end)])
        db.admit(conn, "c", "2026-02-02T00:00Z")
        err = refused(db.approve, conn, "cust:aster", "owner", "A", "2026-02-03T00:00Z", attr="status")
        check("an April proposal predating the OPEN year stays stale whether March ends on %s" % march_end[-2:],
              err and "older" in err, str(err))
    conn = fresh()   # fifth pass (Codex derpy): a later September restatement cut the newer April word into a piece
    span = ("2026-04-01", "2026-12-31")
    for i, (b, value, source, origin) in enumerate([("a1", "OPEN", "crm", "observed"), ("p", "CLOSED", "ai", "inferred"),
                                                    ("a3", "CLOSED", "billing", "observed"),
                                                    ("a4", "OPEN", "billing", "observed")]):
        db.stage(conn, b, [row("1", "cust:aster", "status", value, source, origin, *span)])
        db.admit(conn, b, "2026-02-0%dT00:00Z" % (i + 1))
    before = refused(db.approve, conn, "cust:aster", "owner", "A", "2026-02-05T00:00Z", attr="status")
    db.stage(conn, "s", [row("1", "cust:aster", "status", "OPEN", "billing", "observed", "2026-09-01", "2026-12-31")])
    db.admit(conn, "s", "2026-02-06T00:00Z")
    err = refused(db.approve, conn, "cust:aster", "owner", "B", "2026-02-07T00:00Z", attr="status")
    check("a stale April proposal stays stale after a September restatement cuts the newer April word into a piece",
          before and "older" in before and err and "older" in err, "%s / %s" % (before, err))

# 35.2 Cross-family review of v0.3.9 (Antigravity): a bound setting (unit, grain, period anchor) could be left empty, and
# approval's C8 check compared with <>, so a proposed empty unit slipped past an approved one.
def test_review_v039_bound_blank():
    conn = fresh()
    for attr in ("unit", "grain", "period_anchor"):
        db.stage(conn, "b" + attr, [row("1", "term:amount", attr, "  ", "steward", "supplied")])
        err = refused(db.admit, conn, "b" + attr, "2026-01-03T00:00Z")
        check("an empty %s says nothing and is refused" % attr.replace("_", " "), err and "say" in err, str(err))
    db.stage(conn, "ai", [row("1", "term:customer_name", "unit", None, "ai", "inferred", "2026-03-01")])
    refused(db.admit, conn, "ai", "2026-01-04T00:01Z")
    db.stage(conn, "u", [row("1", "term:customer_name", "unit", "letters", "steward", "supplied")])
    db.admit(conn, "u", "2026-01-04T00:02Z")
    refused(db.approve, conn, "term:customer_name", "owner", "A", "2026-01-05T00:00Z", attr="unit")
    units = [r[0] for r in conn.execute("SELECT value FROM current WHERE entity='term:customer_name' AND attr='unit'"
                                        " AND approval='approved'")]
    check("the approved unit stays the only one: a blank unit can't be proposed or approved beside it", units == ["letters"],
          str(units))
    conn.execute("INSERT INTO store (entity, attr, value, source, origin, approval, valid_from, learned_at, came_from,"
                 " admitted_in) VALUES ('term:customer_name', 'unit', NULL, 'ai', 'inferred', 'proposed', '2026-04-01',"
                 " '2026-01-04T00:03Z', 'old', 'old')")   # a blank proposal an older kernel let in
    err = refused(db.approve, conn, "term:customer_name", "owner", "B", "2026-01-05T00:01Z", attr="unit")
    check("...and approving a blank unit an older store holds is refused (C8 compares with IS NOT, so NULL counts)",
          err and "C8" in err, str(err))


# 34.3 Blind read 2026-12-26 (Antigravity, SEC-03): origin is declared by whoever stages a row, so under the casual
# policy a caller can skip approval by calling a row observed. A store several actors share can be opened with
# approval='person': it keeps that rule (store_rules), nothing approves itself by origin there, a policy that would
# auto-approve is refused, and reopening it with the casual rule is refused. The policies themselves are rows.
def test_blind_sec03_person_only_store():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "shared.db")
    conn = db.connect(path, real_clock=False, approval="person")
    dictionary_batch(conn)
    terms = [e for (e,) in conn.execute("SELECT DISTINCT entity FROM current WHERE approval='proposed'")]
    check("in a person-approved store, a dictionary 'supplied' by its caller waits for a person",
          len(terms) == 5 and not conn.execute("SELECT 1 FROM current WHERE approval='approved'").fetchone(), str(terms))
    for n, e in enumerate(sorted(terms)):
        db.approve(conn, e, "owner", "T%d" % n, "2026-01-01T00:01Z")
    db.stage(conn, "b", [row("1", "cust:aster", "status", "OPEN", "crm", "observed")])
    db.admit(conn, "b", "2026-02-01T00:00Z")
    got = conn.execute("SELECT approval FROM current WHERE entity='cust:aster'").fetchall()
    check("...and a row its caller calls 'observed' is only proposed", got == [("proposed",)], str(got))
    db.stage(conn, "c", [row("1", "cust:birch", "status", "OPEN", "crm", "observed")])
    err = refused(db.admit, conn, "c", "2026-02-01T00:01Z", policy=dict(db.DEFAULT_POLICY))
    check("...a policy that approves by origin is refused there", err and "person" in err, str(err))
    conn.close()
    err = refused(db.connect, path, real_clock=False, approval="origin")
    check("...and the store can't be reopened with approval by origin", err and "approval" in err, str(err))
    conn = db.connect(path, real_clock=False)
    check("...reopened with no rule, it keeps approval by a person", conn.approval == "person", conn.approval)
    conn.close()
    check("the policies are rows: the casual default and the strict one",
          db.POLICIES["default-casual-v1"]["auto_approve"] == ("observed", "supplied")
          and db.POLICIES["strict-v1"]["auto_approve"] == (), str(db.POLICIES))
    conn = fresh()
    check("positive control: a store opened without the rule still approves by origin", conn.approval == "origin",
          conn.approval)


# 36.1 Challenge C91 (Antigravity): approve() on multiple overlapping proposals must apply them in write order
# (_word_pos), never SQLite's store_key (valid_from) order, so an older proposal can't overwrite a newer one.
def test_c91_01_approve_order():
    conn = fresh()
    db.stage(conn, "p1", [row("1", "cust:aster", "status", "CLOSED", "ai", "inferred", "2026-06-01", "2026-12-31")])
    db.admit(conn, "p1", "2026-02-01T00:00Z")
    db.stage(conn, "p2", [row("1", "cust:aster", "status", "OPEN", "ai", "inferred", "2026-01-01", "2026-12-31")])
    db.admit(conn, "p2", "2026-02-02T00:00Z")
    db.approve(conn, "cust:aster", "owner", "A1", "2026-02-03T00:00Z", attr="status")
    check("approving two overlapping proposals lets the newer proposal win over the older one",
          _spans(conn) == [("2026-01-01", "2026-12-31", "OPEN", "approved")], str(_spans(conn)))
    # Also when the older proposal arrived late via retry_holds() (larger stmt_id, older _word_pos):
    conn = fresh()
    db.stage(conn, "h1", [row("1", "cust:aster", "status", "PAUSED", "ai", "inferred", "2026-06-01", "2026-12-31")])
    db.admit(conn, "h1", "2026-02-01T00:00Z")
    db.stage(conn, "p2", [row("1", "cust:aster", "status", "OPEN", "ai", "inferred", "2026-01-01", "2026-12-31")])
    db.admit(conn, "p2", "2026-02-02T00:00Z")
    db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|PAUSED", "owner", "supplied")])
    db.admit(conn, "d", "2026-02-03T00:00Z")
    db.decide(conn, "D", "term:status", "allow", "ok", "owner", "2026-02-03T00:01Z", effect="release")
    db.retry_holds(conn, "r1", "2026-02-03T00:02Z", "D")
    db.approve(conn, "cust:aster", "owner", "A2", "2026-02-04T00:00Z", attr="status")
    check("...and a retried older proposed hold can't overwrite a newer proposal either",
          _spans(conn) == [("2026-01-01", "2026-12-31", "OPEN", "approved")], str(_spans(conn)))


# 36.2 Challenge C91 (Antigravity): tightening a dated dictionary term's type must check stored values in that
# period even when a later date on the same term already has the target type.
def test_c91_02_dated_type_tightening():
    conn = fresh()
    db.stage(conn, "d", [
        row("t1", "term:score", "meaning", "score value", "steward", "supplied"),
        row("t2", "term:score", "type", "text", "steward", "supplied", "2026-01-01", "2026-06-30"),
        row("t3", "term:score", "type", "integer", "steward", "supplied", "2026-07-01", None),
    ])
    db.admit(conn, "d", "2026-01-02T00:00Z")
    db.stage(conn, "v1", [row("1", "cust:aster", "score", "not-an-int", "crm", "observed", "2026-03-01", "2026-03-31")])
    try:
        db.admit(conn, "v1", "2026-01-03T00:00Z")
    except db.Refusal as exc:
        check("March text is valid before July tightens the type", False, str(exc))
        return
    db.stage(conn, "tighten", [row("t1", "term:score", "type", "integer", "steward", "supplied", "2026-01-01", "2026-06-30")])
    err = refused(db.admit, conn, "tighten", "2026-01-04T00:00Z")
    check("tightening an earlier dated type refuses when a stored value in that period doesn't fit",
          err and "don't fit" in err, str(err))
    # Positive control: restating the later integer period (which holds no misfits) still succeeds
    db.stage(conn, "later", [row("t1", "term:score", "type", "integer", "steward", "supplied", "2026-07-01", None)])
    db.admit(conn, "later", "2026-01-05T00:00Z")
    check("positive control: restating the later integer period without misfits succeeds",
          conn.execute("SELECT value FROM current WHERE entity='term:score' AND attr='type' AND valid_from='2026-01-01'").fetchone()
          == ("text",))
    # Kernel-owner K91-2 overlap check: an open-ended value starting before a type's period still runs into it
    conn = fresh()
    db.stage(conn, "v1", [row("1", "cust:aster", "amount", "12.50", "crm", "observed", "2025-06-01", None)])
    db.admit(conn, "v1", "2026-01-02T00:00Z")
    db.stage(conn, "tighten", [row("t1", "term:amount", "type", "integer", "steward", "supplied", "2026-01-01", None)])
    err_ov = refused(db.admit, conn, "tighten", "2026-01-03T00:00Z")
    check("admit() refuses tightening when an earlier-starting open-ended value overlaps the new type period",
          err_ov and "don't fit" in err_ov, str(err_ov))
    # Same overlap check at approve() when the value arrived while the dated type tightening waited as proposed
    conn = fresh()
    db.stage(conn, "p", [row("t1", "term:amount", "type", "integer", "ai", "inferred", "2026-01-01", None)])
    db.admit(conn, "p", "2026-01-02T00:00Z")
    db.stage(conn, "v1", [row("1", "cust:aster", "amount", "12.50", "crm", "observed", "2025-06-01", None)])
    db.admit(conn, "v1", "2026-01-03T00:00Z")
    err_ap = refused(db.approve, conn, "term:amount", "owner", "A-ov", "2026-01-04T00:00Z", attr="type")
    check("approve() refuses tightening when an earlier-starting open-ended value overlaps the proposed type period",
          err_ap and "don't fit" in err_ap, str(err_ap))


# 36.3 Challenge C91 (Antigravity): a stale retried hold stays overtaken when the newer same-start approved word
# from another source was later trimmed into a piece (mirrors approve()'s _stated_start check).
def test_c91_03_stale_retry_trimmed_cross_source():
    # An extra day distinguishes same-start supersession from full coverage by newer spans.
    for held_end in ("2026-12-31", "2027-01-01"):
        conn = fresh()
        db.stage(conn, "h", [row("1", "cust:aster", "status", "LATE", "crm", "observed", "2026-01-01", held_end)])
        db.admit(conn, "h", "2026-02-01T00:00Z")
        db.stage(conn, "b1", [row("1", "cust:aster", "status", "OPEN", "billing", "observed", "2026-01-01", "2026-12-31")])
        db.admit(conn, "b1", "2026-02-02T00:00Z")
        db.stage(conn, "b2", [row("1", "cust:aster", "status", "CLOSED", "billing", "observed", "2026-06-01", "2026-12-31")])
        db.admit(conn, "b2", "2026-02-03T00:00Z")
        db.stage(conn, "d", [row("t", "term:status", "allowed", "OPEN|CLOSED|LATE", "owner", "supplied")])
        db.admit(conn, "d", "2026-02-04T00:00Z")
        db.decide(conn, "D", "term:status", "allow", "ok", "owner", "2026-02-04T00:01Z", effect="release")
        res = db.retry_holds(conn, "r1", "2026-02-04T00:02Z", "D")
        check("a stale retried hold is still overtaken after a newer same-start cross-source row was cut into a piece",
              res["overtaken"] == 1 and "LATE" not in [v for _, _, v, _ in _spans(conn)],
              "%s | %s" % (res, _spans(conn)))


# 36.4 Challenge C91 (Antigravity): approval='person' refusal writes a receipt in admit() and leaves no leaked
# intake rows in retry_holds(), so the batch ID isn't burned.
def test_c91_04_person_policy_refusal_clean():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "person.db")
    conn = db.connect(path, real_clock=False, approval="person")
    dictionary_batch(conn)
    for n, (e,) in enumerate(conn.execute("SELECT DISTINCT entity FROM current WHERE approval='proposed' ORDER BY entity").fetchall()):
        db.approve(conn, e, "owner", "T%d" % n, "2026-01-01T00:01Z")
    db.stage(conn, "b1", [row("1", "cust:aster", "status", "LATE", "crm", "observed")])
    db.admit(conn, "b1", "2026-02-01T00:00Z")
    db.stage(conn, "b2", [row("1", "cust:birch", "status", "OPEN", "crm", "observed")])
    err = refused(db.admit, conn, "b2", "2026-02-01T00:01Z", policy=dict(db.DEFAULT_POLICY))
    rc = db.receipts(conn, "run:b2")
    check("admit() under approval='person' with an auto-approving policy refuses and writes a receipt",
          err and rc and rc[-1][3] == "fail", "%s | %s" % (err, rc))
    db.decide(conn, "D-rel", "term:status", "release", "retry", "owner", "2026-02-01T00:02Z", effect="release")
    err = refused(db.retry_holds, conn, "retry-1", "2026-02-01T00:03Z", "D-rel", policy=dict(db.DEFAULT_POLICY))
    leaked = conn.execute("SELECT COUNT(*) FROM intake WHERE batch_id='retry-1'").fetchone()[0]
    check("retry_holds() refuses an auto-approving policy before staging anything",
          err and leaked == 0, "%s | leaked=%d" % (err, leaked))
    db.stage(conn, "d2", [row("t", "term:status", "allowed", "OPEN|CLOSED|LATE", "owner", "supplied")])
    db.admit(conn, "d2", "2026-02-01T00:04Z")
    db.approve(conn, "term:status", "owner", "T-d2", "2026-02-01T00:05Z")
    res = db.retry_holds(conn, "retry-1", "2026-02-01T00:06Z", "D-rel")
    check("...and the batch ID can still be used with the store's strict policy",
          res["released"] == 1, str(res))
    conn.close()


# 36.5 Challenge C91 (Antigravity): an invalid origin is refused cleanly (with a receipt) even on a row that would
# otherwise be held, never stored in holds to crash retry_holds() with a raw SQLite IntegrityError.
def test_c91_05_invalid_origin_refused():
    conn = fresh()
    db.stage(conn, "b1", [row("1", "cust:aster", "status", "UNKNOWN_CODE", "crm", "made_up_origin")])
    err = refused(db.admit, conn, "b1", "2026-02-01T00:00Z")
    holds = conn.execute("SELECT COUNT(*) FROM holds").fetchone()[0]
    rc = db.receipts(conn, "run:b1")
    check("invalid origin on a held row is refused cleanly with zero holds and a refusal receipt",
          err and "origin" in err and holds == 0 and rc and rc[-1][1] == "refuse admission unit",
          "%s | holds=%d | %s" % (err, holds, rc))
    db.stage(conn, "b2", [row("1", "cust:aster", "status", "OPEN", "crm", "made_up_origin")])
    err2 = refused(db.admit, conn, "b2", "2026-02-01T00:01Z")
    check("invalid origin on an otherwise-admissible row raises Refusal, not IntegrityError",
          err2 and "origin" in err2, str(err2))


# 36.6 Challenge C91 (Antigravity): values(require_approved=True) and believed(require_approved=True) refuse a
# proposal that extends past the approved row's valid_to, matching believed(valid_on=..., require_approved=True).
def test_c91_06_approved_only_valid_to_coverage():
    conn = fresh()
    db.stage(conn, "a", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-06-30")])
    db.admit(conn, "a", "2026-02-01T00:00Z")
    db.stage(conn, "p", [row("1", "cust:aster", "status", "CLOSED", "ai", "inferred", "2026-01-01", "2026-12-31")])
    db.admit(conn, "p", "2026-02-02T00:00Z")
    e_val = refused(db.values, conn, require_approved=True)
    e_bel = refused(db.believed, conn, "2026-02-02T00:00Z", require_approved=True)
    e_day = refused(db.believed, conn, "2026-02-02T00:00Z", valid_on="2026-09-01", require_approved=True)
    check("values(approved) and believed(approved) both refuse a proposal extending past approved valid_to",
          bool(e_val) and bool(e_bel) and bool(e_day), "values=%s | believed=%s | day=%s" % (e_val, e_bel, e_day))
    # Positive control: a proposal whose entire span is covered by approved rows still lets approved-only views read
    conn = fresh()
    db.stage(conn, "a", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-12-31")])
    db.admit(conn, "a", "2026-02-01T00:00Z")
    db.stage(conn, "p", [row("1", "cust:aster", "status", "CLOSED", "ai", "inferred", "2026-01-01", "2026-06-30")])
    db.admit(conn, "p", "2026-02-02T00:00Z")
    vals = db.values(conn, require_approved=True)
    bel = db.believed(conn, "2026-02-02T00:00Z", require_approved=True)
    check("positive control: a proposal fully covered by an approved span doesn't refuse approved-only views",
          len(vals) == 1 and vals[0][2] == "OPEN" and any(r[0] == "cust:aster" and r[2] == "OPEN" for r in bel),
          "%s | %s" % (vals, bel))


# 36.7 Challenge C91 review (Codex on beast): two adjacent approved periods with different start dates must not cover
# a proposal spanning both in whole-history approved-only reads (must match day queries under the same-start rule).
def test_c91_07_approved_only_split_coverage():
    conn = fresh()
    db.stage(conn, "a1", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-01-01", "2026-06-30")])
    db.admit(conn, "a1", "2026-02-01T00:00Z")
    db.stage(conn, "a2", [row("1", "cust:aster", "status", "OPEN", "crm", "observed", "2026-07-01", "2026-12-31")])
    db.admit(conn, "a2", "2026-02-02T00:00Z")
    db.stage(conn, "p", [row("1", "cust:aster", "status", "CLOSED", "ai", "inferred", "2026-01-01", "2026-12-31")])
    db.admit(conn, "p", "2026-02-03T00:00Z")
    e_val = refused(db.values, conn, require_approved=True)
    e_bel = refused(db.believed, conn, "2026-02-03T00:00Z", require_approved=True)
    e_jul1 = refused(db.believed, conn, "2026-02-03T00:00Z", valid_on="2026-07-01", require_approved=True)
    e_jul2 = refused(db.believed, conn, "2026-02-03T00:00Z", valid_on="2026-07-02", require_approved=True)
    jun30 = [r for r in db.believed(conn, "2026-02-03T00:00Z", valid_on="2026-06-30", require_approved=True)
             if r[0] == "cust:aster"]
    check("values(approved) and believed(approved) both refuse when a second approved key starts mid-proposal",
          bool(e_val) and bool(e_bel) and bool(e_jul1) and bool(e_jul2),
          "values=%s | believed=%s | jul1=%s | jul2=%s" % (e_val, e_bel, e_jul1, e_jul2))
    check("...while June 30 (covered by the same-start approved row) still reads OPEN",
          len(jun30) == 1 and jun30[0][2] == "OPEN", str(jun30))


# 36.8 Challenge C91 review (Codex on derpy): approving an undated proposal moves its effective day to the decision
# date, so approve() must revalidate the value against the dictionary in force on (valid_from or decision day) before
# recording the decision, refusing atomically on any mismatch and leaving the proposal pending.
def test_c91_08_approve_revalidates_effective_day():
    def setup_score():
        conn = fresh()
        db.stage(conn, "d", [
            row("t1", "term:score", "meaning", "score value", "steward", "supplied"),
            row("t2", "term:score", "type", "text", "steward", "supplied", None, "2026-06-30"),
            row("t3", "term:score", "type", "integer", "steward", "supplied", "2026-07-01", None),
        ])
        db.admit(conn, "d", "2026-01-02T00:00Z")
        return conn

    # Recreate an undated proposal persisted by the previous kernel, before full-span checks.
    def legacy_proposal(conn):
        db.stage(conn, "p", [row("1", "cust:aster", "score", "blue", "ai", "inferred", None, "2026-06-30")])
        db.admit(conn, "p", "2026-03-01T00:00Z")
        conn.execute("UPDATE store SET valid_to=NULL WHERE admitted_in='p'")
        conn.commit()

    conn = setup_score()
    try:
        legacy_proposal(conn)
    except db.Refusal as exc:
        check("a proposal ending in June follows the earlier text rule", False, str(exc))
        return
    err = refused(db.approve, conn, "cust:aster", "owner", "A-aug", "2026-08-01T00:00Z", attr="score")
    dec = conn.execute("SELECT 1 FROM decisions WHERE decision_id='A-aug'").fetchone()
    cur = conn.execute("SELECT value, approval, learned_at FROM current WHERE entity='cust:aster' AND attr='score'").fetchall()
    check("approving an undated text proposal in a later integer period refuses atomically",
          bool(err) and "integer" in err and dec is None and cur == [("blue", "proposed", "2026-03-01T00:00Z")],
          "err=%s | dec=%s | cur=%s" % (err, dec, cur))
    # Rejecting the pending undated proposal clears it so restating the July integer rule succeeds
    db.reject(conn, "cust:aster", "owner", "R-aug", "2026-08-02T00:00Z", attr="score")
    db.stage(conn, "restate", [row("t1", "term:score", "type", "integer", "steward", "supplied", "2026-07-01", None)])
    db.admit(conn, "restate", "2026-08-03T00:00Z")
    check("...and after rejecting that pending proposal, restating the July integer rule succeeds",
          conn.execute("SELECT value FROM current WHERE entity='term:score' AND attr='type' AND valid_from='2026-07-01'").fetchone()
          == ("integer",))

    # Even in April, an unbounded proposal would be invalid in July.
    conn = setup_score()
    legacy_proposal(conn)
    err = refused(db.approve, conn, "cust:aster", "owner", "A-apr", "2026-04-01T00:00Z", attr="score")
    check("a legacy proposal cannot outlive its type", bool(err) and "integer" in err
          and not conn.execute("SELECT 1 FROM decisions WHERE decision_id='A-apr'").fetchone(), str(err))

    # 3. Positive control: approving a dated March proposal in August still uses its valid_from (March -> text)
    conn = setup_score()
    db.stage(conn, "p", [row("1", "cust:aster", "score", "blue", "ai", "inferred", "2026-03-01", "2026-03-31")])
    db.admit(conn, "p", "2026-03-01T00:00Z")
    db.approve(conn, "cust:aster", "owner", "A-aug-dated", "2026-08-01T00:00Z", attr="score")
    cur = conn.execute("SELECT value, approval, valid_from FROM current WHERE entity='cust:aster' AND attr='score'").fetchall()
    check("positive control: approving a dated March proposal in August uses valid_from and succeeds",
          cur == [("blue", "approved", "2026-03-01")], str(cur))

    # 4. Also refuses an undated code proposal whose code is outside the decision day's allowed domain
    conn = fresh()
    db.stage(conn, "d", [
        row("t1", "term:tier", "meaning", "customer tier", "steward", "supplied"),
        row("t2", "term:tier", "type", "code", "steward", "supplied"),
        row("t3", "term:tier", "allowed", "GOLD|LEGACY", "steward", "supplied", "2026-01-01", "2026-06-30"),
        row("t4", "term:tier", "allowed", "GOLD|SILVER", "steward", "supplied", "2026-07-01", None),
    ])
    db.admit(conn, "d", "2026-01-02T00:00Z")
    db.stage(conn, "p", [row("1", "cust:aster", "tier", "LEGACY", "ai", "inferred", None, "2026-06-30")])
    db.admit(conn, "p", "2026-03-01T00:00Z")
    conn.execute("UPDATE store SET valid_to=NULL WHERE admitted_in='p'")
    conn.commit()
    err_code = refused(db.approve, conn, "cust:aster", "owner", "A-tier", "2026-08-01T00:00Z", attr="tier")
    dec_code = conn.execute("SELECT 1 FROM decisions WHERE decision_id='A-tier'").fetchone()
    check("approving an undated code proposal outside the decision day's allowed domain refuses atomically",
          bool(err_code) and "domain" in err_code and dec_code is None,
          "err=%s | dec=%s" % (err_code, dec_code))



def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        n = len(RESULTS)
        RESULTS.append(("#", None, (inspect.getcomments(t) or "# " + t.__name__).splitlines()[0]))
        try:
            t()
        except Exception as e:   # a crash is a failure, never a skip
            check(t.__name__ + " crashed", False, repr(e))
        if len(RESULTS) == n + 1:
            check(t.__name__ + " recorded no checks", False)
    if not RESULTS:
        check("the runner discovered no checks", False)
    headers = [r for r in RESULTS if r[1] is None]
    for name, ok, detail in RESULTS:
        if ok is None:
            print(detail)   # the test's own heading, numbered as the README cites it
            continue
        print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else "  -- " + detail))
    RESULTS[:] = [r for r in RESULTS if r[1] is not None]
    failed = [r for r in RESULTS if not r[1]]
    print("%d tests, %d checks, %d failed" % (len(tests), len(RESULTS), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
