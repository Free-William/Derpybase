# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness tests for derpybase_mini. Plain Python, no test framework: run `python test_derpybase_mini.py`.

Every check is paired with a known-bad input it must reject (spec 13.3: a check that can't fail is decoration),
and each gate is forced to fail once to confirm the guarded action doesn't happen (spec 8.5, witness 4).
"""
import sys
import derpybase_mini as db

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))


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
    db.stage(conn, batch, [{"source_row": s, "entity": e, "attr": a, "value": v, "source": "steward", "origin": origin}
                           for (s, e, a, v) in rows])
    return db.admit(conn, batch, at)


def fresh():
    conn = db.connect()
    dictionary_batch(conn)
    return conn


def store_count(conn):
    return conn.execute("SELECT COUNT(*) FROM store").fetchone()[0]


# 1. C1/C3/C7: an undefined attribute refuses the whole unit, and the store is untouched (forced gate failure).
def test_undefined_attribute_refuses_whole_unit():
    conn = fresh()
    before = store_count(conn)
    db.stage(conn, "b1", [{"source_row": "r1", "entity": "cust:aster", "attr": "customer_name", "value": "Aster Bakery", "source": "crm", "origin": "observed"},
                          {"source_row": "r2", "entity": "cust:aster", "attr": "shoe_size", "value": "9", "source": "crm", "origin": "observed"}])
    try:
        db.admit(conn, "b1", "2026-02-01T00:00Z")
        check("undefined attribute refuses", False, "admit did not raise")
    except db.Refusal as e:
        check("undefined attribute refuses", "shoe_size" in str(e), str(e))
    check("refusal leaves store untouched (the good row didn't land either)", store_count(conn) == before)
    # positive control: the same good row alone is admitted
    db.stage(conn, "b1-ok", [{"source_row": "r1", "entity": "cust:aster", "attr": "customer_name", "value": "Aster Bakery", "source": "crm", "origin": "observed"}])
    check("positive control: a defined attribute is admitted", db.admit(conn, "b1-ok", "2026-02-01T00:00Z")["admitted"] == 1)


# 2. Type checks refuse; positive control passes.
def test_type_check():
    conn = fresh()
    db.stage(conn, "b2", [{"source_row": "r1", "entity": "cust:aster", "attr": "last_order", "value": "June-ish", "source": "crm", "origin": "observed"}])
    try:
        db.admit(conn, "b2", "2026-02-01T00:00Z")
        check("bad date refuses", False)
    except db.Refusal:
        check("bad date refuses", True)
    db.stage(conn, "b2b", [{"source_row": "r1", "entity": "cust:aster", "attr": "amount", "value": "$1,20.00", "source": "crm", "origin": "observed"}])
    try:
        db.admit(conn, "b2b", "2026-02-01T00:00Z")
        check("malformed money refuses", False)
    except db.Refusal:
        check("malformed money refuses", True)
    db.stage(conn, "b2c", [{"source_row": "r1", "entity": "cust:aster", "attr": "last_order", "value": "2026-06-12", "source": "crm", "origin": "observed"}])
    check("positive control: a valid date is admitted", db.admit(conn, "b2c", "2026-02-01T00:00Z")["admitted"] == 1)


# 3. Blanks: a blank with a declared meaning is admitted; a blank without one is held, never guessed.
def test_blanks():
    conn = fresh()
    db.stage(conn, "b3", [{"source_row": "r1", "entity": "cust:cobalt", "attr": "contract_end", "value": "", "source": "crm", "origin": "observed"},
                          {"source_row": "r2", "entity": "cust:cobalt", "attr": "last_order", "value": " ", "source": "crm", "origin": "observed"}])
    res = db.admit(conn, "b3", "2026-02-01T00:00Z")
    check("declared blank admitted, undeclared blank held", res == {"run_id": "run:b3", "admitted": 1, "held": 1}, str(res))
    hold = conn.execute("SELECT code FROM holds WHERE attr='last_order'").fetchone()
    check("held blank names its reason", hold and hold[0] == "HOLD-BLANK")


# 4. Unknown codes are held, then released through a dictionary change and a decision (never mapped silently).
def test_unknown_code_hold_and_release():
    conn = fresh()
    db.stage(conn, "b4", [{"source_row": "r1", "entity": "cust:aster", "attr": "status", "value": "SUSPENDED", "source": "crm", "origin": "observed"},
                          {"source_row": "r2", "entity": "cust:birch", "attr": "status", "value": "OPEN", "source": "crm", "origin": "observed"}])
    res = db.admit(conn, "b4", "2026-02-01T00:00Z")
    check("unknown code held, known code admitted", res["admitted"] == 1 and res["held"] == 1, str(res))
    # the domain change goes through the gate as dictionary data, then a decision releases the hold
    db.stage(conn, "dict-2", [{"source_row": "t10b", "entity": "term:status", "attr": "allowed", "value": "OPEN|CLOSED|SUSPENDED",
                               "source": "owner", "origin": "supplied"}])
    db.admit(conn, "dict-2", "2026-02-02T00:00Z")
    db.decide(conn, "D-1", "status domain", "add SUSPENDED", "the account team confirmed the code", "owner", "2026-02-02T00:00Z")
    db.retry_holds(conn, "retry-1", "2026-02-02T00:00Z", "D-1")
    released = conn.execute("SELECT released_by FROM holds WHERE value='SUSPENDED'").fetchone()[0]
    check("hold released by the named decision", released == "D-1")
    check("released value now in the store", conn.execute("SELECT 1 FROM current WHERE entity='cust:aster' AND value='SUSPENDED'").fetchone())


# 5. C6 replace and archive, with two clocks: as_of answers what we believed then.
def test_replace_archive_two_clocks():
    conn = fresh()
    db.stage(conn, "b5", [{"source_row": "r1", "entity": "cust:dune", "attr": "contract_end", "value": "2026-12-31", "source": "crm", "origin": "observed"}])
    db.admit(conn, "b5", "2026-03-01T00:00Z")
    db.stage(conn, "b6", [{"source_row": "r1", "entity": "cust:dune", "attr": "contract_end", "value": "2026-03-31", "source": "crm", "origin": "observed"}])
    db.admit(conn, "b6", "2026-06-01T00:00Z")
    rows = conn.execute("SELECT value, superseded_at FROM store WHERE entity='cust:dune' ORDER BY stmt_id").fetchall()
    check("old value kept, marked superseded", rows == [("2026-12-31", "2026-06-01T00:00Z"), ("2026-03-31", None)], str(rows))
    april = [r for r in db.as_of(conn, "2026-04-01T00:00Z") if r[0] == "cust:dune"]
    july = [r for r in db.as_of(conn, "2026-07-01T00:00Z") if r[0] == "cust:dune"]
    check("as of April we believed 2026-12-31", april and april[0][2] == "2026-12-31")
    check("as of July we know 2026-03-31", july and july[0][2] == "2026-03-31")


# 6. Conflicting sources in one batch: both held; no winner by arrival order.
def test_conflict_holds_both():
    conn = fresh()
    db.stage(conn, "b7", [{"source_row": "r1", "entity": "cust:elm", "attr": "last_order", "value": "2026-04-15", "source": "crm", "origin": "observed"},
                          {"source_row": "r2", "entity": "cust:elm", "attr": "last_order", "value": "2026-04-16", "source": "billing", "origin": "observed"}])
    res = db.admit(conn, "b7", "2026-02-01T00:00Z")
    check("both conflicting rows held", res["held"] == 2 and res["admitted"] == 0, str(res))
    # positive control: two sources that agree are admitted once
    db.stage(conn, "b7b", [{"source_row": "r1", "entity": "cust:elm", "attr": "last_order", "value": "2026-04-15", "source": "crm", "origin": "observed"},
                           {"source_row": "r2", "entity": "cust:elm", "attr": "last_order", "value": "2026-04-15", "source": "billing", "origin": "observed"}])
    check("positive control: agreeing sources admitted once", db.admit(conn, "b7b", "2026-02-02T00:00Z")["admitted"] == 1)


# 7. Origin and approval: inferred values stay proposed, and a spin-off needing approved values refuses them.
def test_origin_approval():
    conn = fresh()
    db.stage(conn, "b8", [{"source_row": "r1", "entity": "cust:aster", "attr": "customer_name", "value": "Aster Bakery Ltd", "source": "ai-draft", "origin": "inferred"}])
    db.admit(conn, "b8", "2026-02-01T00:00Z")
    row = conn.execute("SELECT approval, origin FROM current WHERE entity='cust:aster'").fetchone()
    check("inferred value is proposed", row == ("proposed", "inferred"), str(row))
    try:
        db.values(conn, require_approved=True)
        check("approved-only spin-off refuses proposed values", False)
    except db.Refusal:
        check("approved-only spin-off refuses proposed values", True)
    db.approve(conn, "cust:aster", "owner", "D-2", "2026-02-03T00:00Z")
    check("after a recorded decision, the spin-off renders", len(db.values(conn, require_approved=True)) == 1)
    check("the proposed row stays in history", conn.execute("SELECT COUNT(*) FROM store WHERE entity='cust:aster'").fetchone()[0] == 2)
    # origin not recorded is labelled, never invented
    db.stage(conn, "b9", [{"source_row": "r1", "entity": "cust:birch", "attr": "customer_name", "value": "Birch & Co", "source": "legacy sheet"}])
    db.admit(conn, "b9", "2026-02-01T00:00Z")
    check("missing origin is labelled 'origin not recorded'",
          conn.execute("SELECT origin FROM current WHERE entity='cust:birch'").fetchone()[0] == "origin not recorded")


# 8. C3: an unapproved dictionary term can't admit data; C8: one key can't take a second meaning.
def test_dictionary_gate_and_one_meaning():
    conn = db.connect()
    dictionary_batch(conn, origin="inferred")   # an AI drafted the dictionary: everything stays proposed
    db.stage(conn, "b10", [{"source_row": "r1", "entity": "cust:aster", "attr": "customer_name", "value": "Aster Bakery", "source": "crm", "origin": "observed"}])
    try:
        db.admit(conn, "b10", "2026-02-01T00:00Z")
        check("data under a proposed term is refused", False)
    except db.Refusal as e:
        check("data under a proposed term is refused", "proposed" in str(e), str(e))
    conn2 = fresh()
    db.stage(conn2, "dict-x", [{"source_row": "t1x", "entity": "term:last_order", "attr": "meaning",
                                "value": "date of the customer's most recent shipment", "source": "ops", "origin": "supplied"}])
    try:
        db.admit(conn2, "dict-x", "2026-02-01T00:00Z")
        check("a second meaning under one key is refused (C8)", False)
    except db.Refusal as e:
        check("a second meaning under one key is refused (C8)", "C8" in str(e), str(e))


# 9. Idempotent retry: admitting the same batch twice changes nothing.
def test_idempotent_retry():
    conn = fresh()
    db.stage(conn, "b11", [{"source_row": "r1", "entity": "cust:aster", "attr": "customer_name", "value": "Aster Bakery", "source": "crm", "origin": "observed"}])
    db.admit(conn, "b11", "2026-02-01T00:00Z")
    n = store_count(conn)
    res = db.admit(conn, "b11", "2026-02-01T00:00Z")
    check("retry admits nothing new", store_count(conn) == n and res["admitted"] == 0, str(res))


# 10. C5: relationships are rows with a rule and approval; 'why' is one query.
def test_relationships():
    conn = fresh()
    db.stage(conn, "b12", [
        {"source_row": "e1", "entity": "edge:1", "attr": "from", "value": "claim:9", "source": "rule run 4", "origin": "inferred"},
        {"source_row": "e2", "entity": "edge:1", "attr": "kind", "value": "part_of_event", "source": "rule run 4", "origin": "inferred"},
        {"source_row": "e3", "entity": "edge:1", "attr": "to", "value": "event:stay-7", "source": "rule run 4", "origin": "inferred"},
        {"source_row": "e4", "entity": "edge:1", "attr": "rule", "value": "R-EVENT-INTERIM v1", "source": "rule run 4", "origin": "inferred"}])
    db.admit(conn, "b12", "2026-02-01T00:00Z")
    rows = db.why(conn, "claim:9")
    check("why() returns the edge with its rule, still proposed",
          rows == [("edge:1", "claim:9", "part_of_event", "event:stay-7", "R-EVENT-INTERIM v1", "proposed", "inferred")], str(rows))


# 11. Receipts: every admission leaves numbered steps, including a refused one.
def test_receipts():
    conn = fresh()
    db.stage(conn, "b13", [{"source_row": "r1", "entity": "cust:x", "attr": "nope", "value": "1", "source": "crm", "origin": "observed"}])
    try:
        db.admit(conn, "b13", "2026-02-01T00:00Z")
    except db.Refusal:
        pass
    steps = db.receipts(conn, "run:b13")
    check("a refused run still leaves receipts", steps and steps[-1][1] == "refuse admission unit", str(steps))


# 12. The generated wiki: one page per term, a badge on proposed terms, an index; nothing hand-written.
def test_wiki():
    conn = db.connect()
    dictionary_batch(conn, extra=[("t14", "term:region", "meaning", "shipping region of an order"), ("t15", "term:region", "type", "text")])
    db.stage(conn, "d-prop", [{"source_row": "t16", "entity": "term:discount", "attr": "meaning", "value": "discount applied to an order",
                               "source": "ai-draft", "origin": "inferred"},
                              {"source_row": "t17", "entity": "term:discount", "attr": "type", "value": "decimal", "source": "ai-draft", "origin": "inferred"}])
    db.admit(conn, "d-prop", "2026-01-02T00:00Z")
    pages = db.wiki_pages(conn)
    check("one page per term plus an index", "index.md" in pages and "region.md" in pages and "discount.md" in pages, str(sorted(pages)))
    check("a proposed term carries a visible badge", "[proposed]" in pages["discount.md"])
    check("an approved term carries none", "[proposed]" not in pages["region.md"])
    check("a declared blank meaning appears on the page", "no recorded contract" in pages["contract_end.md"])


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        try:
            t()
        except Exception as e:   # a crash is a failure, never a skip
            check(t.__name__ + " crashed", False, repr(e))
    failed = [r for r in RESULTS if not r[1]]
    for name, ok, detail in RESULTS:
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -- " + detail))
    print("%d checks, %d failed" % (len(RESULTS), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
