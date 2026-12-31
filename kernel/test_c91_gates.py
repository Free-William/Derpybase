"""C91 audit fixtures adapted from antigravity-derpy, 2026-12-31."""
import csv
import os
import tempfile
import unittest
from pathlib import Path

import derpybase_mini as db
import durability as dur


def _fact(value, attr="status", start=None, end=None, source="crm", origin="observed", entity="cust:1", srow="r1"):
    return dict(source_row=srow, entity=entity, attr=attr, value=value, source=source, origin=origin,
                valid_from=start, valid_to=end)


def _term(attr, field, value, start=None, end=None, source="owner", origin="supplied", srow="t1"):
    return _fact(value, field, start, end, source, origin, "term:" + attr, srow)


def _put(db, c, batch, at, rows, **kw):
    db.stage(c, batch, rows)
    return db.admit(c, batch, at, **kw)



def witnesses():
    results = {}

    def fresh_status(allowed="A"):
        c = db.connect(":memory:", real_clock=False)
        _put(db, c, "d0", "2026-01-01T00:00Z", [
            _term("status", "meaning", "status", srow="t1"),
            _term("status", "type", "code", srow="t2"),
            _term("status", "allowed", allowed, srow="t3"),
        ])
        return c

    # --- N6 ---
    c = db.connect(":memory:", real_clock=False)
    _put(db, c, "d0", "2026-01-01T00:00Z", [
        _term("amt", "meaning", "amount", srow="t1"), _term("amt", "type", "decimal", srow="t2"), _term("amt", "blank_meaning", "unknown", srow="t3"),
        _term("qty", "meaning", "qty", srow="t4"), _term("qty", "type", "integer", srow="t5"),
        _term("note", "meaning", "note", srow="t6"), _term("note", "type", "text", srow="t7"),
    ])
    # N6a: NaN refused
    try:
        _put(db, c, "b_nan", "2026-01-02T00:00Z", [_fact(float("nan"), "amt")])
        results['N6a_stage_nan_refused_never_admitted_as_null'] = str('admitted_null')
    except db.Refusal:
        results['N6a_stage_nan_refused_never_admitted_as_null'] = str('Refusal')
    # N6b: bool refused
    try:
        _put(db, c, "b_bool", "2026-01-03T00:00Z", [_fact(True, "qty")])
        results['N6b_stage_bool_refused_never_coerced_to_1_0'] = str('admitted_1')
    except db.Refusal:
        results['N6b_stage_bool_refused_never_coerced_to_1_0'] = str('Refusal')
    # N6c: bytes refused (both text and integer -> no BLOB, no TypeError)
    b_act = []
    for nm, val, attr in [("t", b"hi", "note"), ("i", b"123", "qty")]:
        try:
            _put(db, c, "b_bytes_" + nm, "2026-01-04T00:00Z", [_fact(val, attr)])
            b_act.append(nm + ":admitted_blob")
        except db.Refusal:
            b_act.append(nm + ":Refusal")
        except Exception as e:
            b_act.append(nm + ":" + type(e).__name__)
    results['N6c_stage_bytes_refused_never_blob_or_typeerror'] = str(b_act)
    # N6d ctrl: int and finite float still stage/restage cleanly
    try:
        db.stage(c, "b_num", [_fact(42, "qty", srow="r1"), _fact(3.14, "amt", srow="r2")])
        db.stage(c, "b_num", [_fact(42, "qty", srow="r1"), _fact(3.14, "amt", srow="r2")])
        db.admit(c, "b_num", "2026-01-05T00:00Z")
        vals = sorted(c.execute("SELECT attr, value FROM current WHERE entity='cust:1' AND attr IN ('qty','amt')").fetchall())
        results['N6d_ctrl_stage_int_and_finite_float_still_work'] = str(vals)
    except Exception as e:
        results['N6d_ctrl_stage_int_and_finite_float_still_work'] = str(repr(e))
    c.close()

    # --- N8 ---
    # N8a: reserved trim-marker source_row raises Refusal (not sqlite3.IntegrityError)
    c = db.connect(":memory:", real_clock=False)
    _put(db, c, "d0", "2026-01-01T00:00Z", [_term("note", "meaning", "note", srow="t1"), _term("note", "type", "text", srow="t2")])
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("A", "note", "2026-01-01", "2026-12-31", srow="r1")])
    sid = c.execute("SELECT stmt_id FROM current WHERE entity='cust:1'").fetchone()[0]
    try:
        _put(db, c, "b2", "2026-01-03T00:00Z", [
            _fact("B", "note", "2026-06-01", "2026-06-30", srow="r1"),
            _fact("C", "note", "2026-08-01", "2026-08-31", source="erp", srow=f"r1 (trims #{sid}, part 1)"),
        ])
        results['N8a_stage_reserved_trims_source_row_refused_not_integrityerror'] = str('admitted')
    except db.Refusal:
        results['N8a_stage_reserved_trims_source_row_refused_not_integrityerror'] = str('Refusal')
    except Exception as e:
        results['N8a_stage_reserved_trims_source_row_refused_not_integrityerror'] = str(type(e).__name__)
    c.close()

    # N8b: retry_holds with None learned_at raises Refusal (not TypeError)
    c = fresh_status("A")
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("B", "status")])
    db.decide(c, "rel", "term:status", "release", "ok", "owner", "2026-01-03T00:00Z", effect="release")
    try:
        db.retry_holds(c, "ret", None, "rel")
        results['N8b_retry_holds_nonstring_time_refused_not_typeerror'] = str('succeeded')
    except db.Refusal:
        results['N8b_retry_holds_nonstring_time_refused_not_typeerror'] = str('Refusal')
    except Exception as e:
        results['N8b_retry_holds_nonstring_time_refused_not_typeerror'] = str(type(e).__name__)
    c.close()

    # N8c: term:from scope must not sweep edge:1.from holds
    c = db.connect(":memory:", real_clock=False)
    _put(db, c, "d0", "2026-01-01T00:00Z", [_term("from", "meaning", "from", srow="t1"), _term("from", "type", "text", srow="t2")])
    _put(db, c, "e1", "2026-01-02T00:00Z", [_fact("cust:1", "from", "2026-06-01", "2026-05-01", entity="edge:1")])
    db.decide(c, "rel", "term:from", "release", "ok", "owner", "2026-01-03T00:00Z", effect="release")
    try:
        r = db.retry_holds(c, "ret", "2026-01-04T00:00Z", "rel", codes=("HOLD-REVERSED-SPAN",))
        results['N8c_term_from_scope_does_not_sweep_edge_holds'] = str(str(r))
    except db.Refusal:
        results['N8c_term_from_scope_does_not_sweep_edge_holds'] = str('Refusal')
    # N8f ctrl: explicit holds:<id> scope CAN retry edge:1.from hold
    hid = c.execute("SELECT hold_id FROM holds WHERE released_by IS NULL AND carried_to IS NULL").fetchone()[0]
    db.decide(c, "rel_e", f"holds:{hid}", "release", "ok", "owner", "2026-01-05T00:00Z", effect="release")
    r_e = db.retry_holds(c, "ret_e", "2026-01-06T00:00Z", "rel_e", codes=("HOLD-REVERSED-SPAN",))
    results['N8f_ctrl_holds_id_scope_still_retries_edge_hold'] = str(r_e['held'])
    c.close()

    # N8d + N8e ctrl: engine_holds validation & durability I2
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "eh.sqlite")
        c = db.connect(p, real_clock=False)
        _put(db, c, "d0", "2026-01-01T00:00Z", [_term("tier", "meaning", "tier", srow="t1"), _term("tier", "type", "text", srow="t2")])
        bad_eh = [{
            "source_row": "retry-of-hold-9", "entity": "   ", "attr": "tier", "value": "x",
            "source": "eng", "origin": "BOGUS", "valid_from": "bad-date", "valid_to": None,
            "code": "HOLD-ENG", "reason": "bad",
        }]
        bad_ref = False
        try:
            db.admit(c, "eh_bad", "2026-01-02T00:00Z", engine_holds=bad_eh)
        except db.Refusal:
            bad_ref = True
        good_eh = [{
            "source_row": "eh1", "entity": "cust:1", "attr": "tier", "value": "x",
            "source": "eng", "origin": "observed", "valid_from": "2026-01-01", "valid_to": "2026-12-31",
            "code": "HOLD-ENG", "reason": "rule",
        }]
        db.stage(c, "eh_mix", [_fact("gold", "tier", srow="r1")])
        db.admit(c, "eh_mix", "2026-01-03T00:00Z", engine_holds=good_eh)
        r_only = db.admit(c, "eh_only", "2026-01-04T00:00Z", engine_holds=[dict(good_eh[0], source_row="eh2")])
        rec_only = db.receipts(c, "run:eh_only")
        c.close()
        invs = dur.check_invariants(p, positive_control=False)
        results['N8d_engine_holds_validated_and_durability_i2_clean'] = str((bad_ref, invs))
        results['N8e_ctrl_valid_engine_holds_only_batch_still_commits'] = str((r_only['held'], rec_only[-1][1] if rec_only else None))

    for field in ("entity", "attr", "source", "origin", "valid_from", "valid_to"):
        bad = [b"blob", float("nan")]
        if field in ("entity", "attr", "source"):
            bad.append(None)
        with db.connect(":memory:", real_clock=False) as c:
            for value in bad:
                try:
                    db.stage(c, "bad", [_fact("ok"), dict(_fact("x", srow="r2"), **{field: value})])
                except db.Refusal:
                    continue
                break
            else:
                results["N6_" + field] = str(c.execute("SELECT COUNT(*) FROM intake").fetchone()[0])
                continue
            results["N6_" + field] = "accepted invalid metadata"

    for i, source in enumerate((None, "", "  ")):
        c = fresh_status()
        hold = dict(_fact("A", source=source), code="HOLD-ENG", reason="rule")
        try:
            db.admit(c, "bad", "2026-01-02T00:00Z", engine_holds=[hold])
        except db.Refusal:
            pass
        failed = any(r[1] == "gate data rows" and r[3] == "fail" for r in db.receipts(c, "run:bad"))
        results[f"N8_source_{i}"] = str((failed, c.execute("SELECT COUNT(*) FROM holds").fetchone()[0]))
        c.close()

    c = fresh_status()
    hold = dict(_term("foo", "type", "text"), code="HOLD-ENG", reason="rule")
    db.admit(c, "seed", "2026-01-02T00:00Z", engine_holds=[hold])
    db.decide(c, "rel", "term:type", "release", "ok", "owner", "2026-01-03T00:00Z", effect="release")
    try:
        db.retry_holds(c, "ret", "2026-01-04T00:00Z", "rel", codes=("HOLD-ENG",))
    except db.Refusal:
        pass
    results["N8_seed_scope"] = str(c.execute("SELECT COUNT(*) FROM holds WHERE released_by IS NULL AND carried_to IS NULL").fetchone()[0])
    c.close()
    return results


class Audit(unittest.TestCase):
    def test_cases(self):
        results = witnesses()
        with Path(__file__).with_name("c91_gates.csv").open() as f:
            expected = {r["case_id"]: r["expected"] for r in csv.DictReader(f)}
        self.assertEqual(results.keys(), expected.keys())
        for case, value in expected.items():
            with self.subTest(case=case):
                self.assertEqual(results[case], value)

    def test_infinite_values_roll_back_staging(self):
        with db.connect(":memory:", real_clock=False) as c:
            for v in (float("inf"), -float("inf")):
                with self.assertRaises(db.Refusal):
                    db.stage(c, "bad", [_fact("ok"), _fact(v, srow="r2")])
                self.assertEqual(c.execute("SELECT COUNT(*) FROM intake").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
