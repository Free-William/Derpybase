"""C91 audit fixtures adapted from antigravity-derpy, 2026-12-31."""
import csv
import os
import tempfile
import unittest
from pathlib import Path

import derpybase_mini as db
from test_c91_gates import _fact, _term, _put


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

    # --- N1 ---
    # N1a: Trial 47 reverse-seq resurrects C [Apr 2..Apr 30]
    c = fresh_status("A|C")
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("B", "status", None, "2026-04-30")])
    _put(db, c, "b2", "2026-01-03T00:00Z", [_fact("C", "status", None, "2026-04-30")])
    _put(db, c, "b3", "2026-01-04T00:00Z", [_fact("B", "status", None, "2026-03-31")])
    _put(db, c, "b4", "2026-01-05T00:00Z", [_fact("B", "status", "2026-01-31", "2026-04-01")])
    _put(db, c, "w1", "2026-01-06T00:00Z", [_term("status", "allowed", "A|B|C")])
    db.decide(c, "rel", "term:status", "release", "ok", "owner", "2026-01-07T00:00Z", effect="release")
    db.retry_holds(c, "ret", "2026-01-08T00:00Z", "rel")
    cur = c.execute("SELECT value, valid_from, valid_to FROM current WHERE entity='cust:1' AND approval='approved' ORDER BY valid_from").fetchall()
    results['N1a_retry_reverse_seq_resurrects_tail'] = str(cur)
    c.close()

    # N1b: P8 tail-trimmed piece keeps stated start for C6 same-start replacement
    c = db.connect(":memory:", real_clock=False)
    _put(db, c, "d0", "2026-01-01T00:00Z", [_term("tier", "meaning", "tier", srow="t1"), _term("tier", "type", "text", srow="t2")])
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("A", "tier", "2026-01-01", "2026-12-31", source="crm")])
    _put(db, c, "b2", "2026-01-03T00:00Z", [_fact("X", "tier", "2026-11-01", "2026-12-31", source="crm")])
    _put(db, c, "b3", "2026-01-04T00:00Z", [_fact("B", "tier", "2026-01-01", "2026-06-30", source="erp")])
    cur = c.execute("SELECT value, source, valid_from, valid_to FROM current WHERE entity='cust:1' ORDER BY valid_from, source").fetchall()
    results['N1b_tail_trimmed_piece_same_start_c6'] = str(cur)
    c.close()

    # N1c ctrl: head-cut piece stays conflict with another source starting at cut boundary
    c = db.connect(":memory:", real_clock=False)
    _put(db, c, "d0", "2026-01-01T00:00Z", [_term("tier", "meaning", "tier", srow="t1"), _term("tier", "type", "text", srow="t2")])
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("A", "tier", "2026-01-01", "2026-12-31", source="crm")])
    _put(db, c, "b2", "2026-01-03T00:00Z", [_fact("X", "tier", "2025-12-01", "2026-03-31", source="crm")])
    _put(db, c, "b3", "2026-01-04T00:00Z", [_fact("B", "tier", "2026-04-01", "2026-04-30", source="erp")])
    cur = c.execute("SELECT value, source, valid_from, valid_to FROM current WHERE entity='cust:1' AND valid_from='2026-04-01' ORDER BY source").fetchall()
    results['N1c_ctrl_head_cut_piece_stays_conflict'] = str(cur)
    c.close()

    # --- N2 ---
    # N2a: Trial 393 overtaken intermediate hold must shadow older hold
    c = fresh_status("A|C")
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("B", "status", "2026-03-01", "2026-03-31")])
    _put(db, c, "b2", "2026-01-03T00:00Z", [_fact("B", "status", "2026-02-01", "2026-03-31")])
    _put(db, c, "b3", "2026-01-04T00:00Z", [_fact("A", "status", "2026-02-01", "2026-02-28")])
    _put(db, c, "w1", "2026-01-05T00:00Z", [_term("status", "allowed", "A|B|C")])
    db.decide(c, "rel", "term:status", "release", "ok", "owner", "2026-01-06T00:00Z", effect="release")
    db.retry_holds(c, "ret", "2026-01-07T00:00Z", "rel")
    cur = c.execute("SELECT value, valid_from, valid_to FROM current WHERE entity='cust:1' AND approval='approved' ORDER BY valid_from").fetchall()
    results['N2a_overtaken_intermediate_hold_shadows_older'] = str(cur)
    c.close()

    # N2b: Trial 326 archived same-source same-start shortening blocks older retry
    c = fresh_status("A|C")
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("B", "status", "2026-01-01", None)])
    _put(db, c, "b2", "2026-01-03T00:00Z", [_fact("A", "status", "2026-03-01", "2026-03-31")])
    _put(db, c, "b3", "2026-01-04T00:00Z", [_fact("A", "status", "2026-01-01", "2026-01-31")])
    _put(db, c, "b4", "2026-01-05T00:00Z", [_fact("C", "status", None, "2026-01-31")])
    _put(db, c, "w1", "2026-01-06T00:00Z", [_term("status", "allowed", "A|B|C")])
    db.decide(c, "rel", "term:status", "release", "ok", "owner", "2026-01-07T00:00Z", effect="release")
    db.retry_holds(c, "ret", "2026-01-08T00:00Z", "rel")
    feb = c.execute("SELECT value FROM current WHERE entity='cust:1' AND approval='approved' AND (valid_from IS NULL OR valid_from<='2026-02-15') AND (valid_to IS NULL OR valid_to>='2026-02-15')").fetchall()
    results['N2b_archived_same_start_shortening_blocks_retry'] = str(feb)
    c.close()

    # N2c ctrl: cross-source overtaken hold preserves older same-source row (test_r7)
    c = fresh_status("A|C")
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("A", "status", "2026-01-01", None, source="crm")])
    _put(db, c, "b2", "2026-01-03T00:00Z", [_fact("B", "status", "2026-04-02", "2026-04-30", source="crm")])
    _put(db, c, "b3", "2026-01-04T00:00Z", [_fact("C", "status", "2026-04-01", "2026-04-30", source="erp")])
    _put(db, c, "w1", "2026-01-05T00:00Z", [_term("status", "allowed", "A|B|C")])
    db.decide(c, "rel", "term:status", "release", "ok", "owner", "2026-01-06T00:00Z", effect="release")
    res = db.retry_holds(c, "ret", "2026-01-07T00:00Z", "rel")
    apr2 = sorted(c.execute("SELECT source, value FROM current WHERE entity='cust:1' AND approval='approved' AND (valid_from IS NULL OR valid_from<='2026-04-02') AND (valid_to IS NULL OR valid_to>='2026-04-02')").fetchall())
    results['N2c_ctrl_cross_source_overtaken_preserves_older'] = str((res['overtaken'], apr2))
    c.close()

    # --- N3 ---
    # N3a: P4 newer same-start proposed piece overtakes older proposal's tail
    c = fresh_status("A|D")
    _put(db, c, "b2", "2026-01-02T00:00Z", [_fact("B", "status", "2026-03-01", "2026-12-31", source="crm", origin="inferred")])
    _put(db, c, "b3", "2026-01-03T00:00Z", [_fact("C", "status", "2026-03-01", "2026-06-30", source="erp", origin="inferred")])
    _put(db, c, "b4", "2026-01-04T00:00Z", [_fact("D", "status", "2026-02-01", "2026-04-30", source="hr", origin="observed")])
    _put(db, c, "b5", "2026-01-05T00:00Z", [_term("status", "allowed", "A|B|C|D")])
    db.decide(c, "rel", "term:status", "release", "ok", "owner", "2026-01-06T00:00Z", effect="release")
    res = db.retry_holds(c, "ret", "2026-01-07T00:00Z", "rel")
    cur = c.execute("SELECT value, valid_from, valid_to, approval FROM current WHERE entity='cust:1' ORDER BY valid_from").fetchall()
    results['N3a_newer_proposed_piece_overtakes_older_proposal'] = str((res['overtaken'], cur))
    c.close()

    # N3b ctrl: test_r8 older proposal keeps unrecovered days when newer same-start retry is partial
    c = fresh_status("A|C")
    _put(db, c, "b3", "2026-01-03T00:00Z", [_fact("A", "status", "2026-04-02", "2026-12-31", source="crm", origin="inferred")])
    _put(db, c, "b4", "2026-01-04T00:00Z", [_fact("B", "status", "2026-04-02", "2026-06-01", source="crm", origin="inferred")])
    _put(db, c, "b5", "2026-01-05T00:00Z", [_fact("C", "status", "2026-04-01", "2026-05-31", source="erp", origin="inferred")])
    _put(db, c, "b6", "2026-01-06T00:00Z", [_term("status", "allowed", "A|B|C")])
    db.decide(c, "rel", "term:status", "release", "ok", "owner", "2026-01-07T00:00Z", effect="release")
    db.retry_holds(c, "ret", "2026-01-08T00:00Z", "rel")
    cur = c.execute("SELECT value, valid_from, valid_to FROM current WHERE entity='cust:1' AND approval='proposed' ORDER BY valid_from, value").fetchall()
    results['N3b_ctrl_older_proposal_trimmed_only_on_recovered'] = str(cur)
    c.close()

    # --- N4 ---
    # N4a: Trial 101 approved write supersedes identical/same-source proposal beside existing approved row
    c = fresh_status("A|C")
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("C", "status", None, "2026-12-31", source="ai", origin="observed")])
    _put(db, c, "b2", "2026-01-03T00:00Z", [_fact("A", "status", None, "2026-02-28", source="ai", origin="inferred")])
    _put(db, c, "b3", "2026-01-04T00:00Z", [_fact("A", "status", None, "2026-02-28", source="ai", origin="observed")])
    props = c.execute("SELECT value, approval FROM current WHERE entity='cust:1' AND approval='proposed'").fetchall()
    results['N4a_approved_write_supersedes_identical_same_source_proposal'] = str(props)
    c.close()

    # N4b: D6 retry observed 'B' then agreeing inferred 'B' leaves 0 redundant proposals
    c = fresh_status("A")
    _put(db, c, "b2", "2026-01-02T00:00Z", [_fact("B", "status", "2026-01-01", "2026-12-31", source="crm", origin="observed")])
    _put(db, c, "b3", "2026-01-03T00:00Z", [_fact("B", "status", "2026-01-01", "2026-12-31", source="ai", origin="inferred")])
    _put(db, c, "b4", "2026-01-04T00:00Z", [_term("status", "allowed", "A|B")])
    db.decide(c, "rel", "term:status", "release", "ok", "owner", "2026-01-05T00:00Z", effect="release")
    db.retry_holds(c, "ret", "2026-01-06T00:00Z", "rel")
    cur = c.execute("SELECT value, source, approval FROM current WHERE entity='cust:1' ORDER BY approval").fetchall()
    results['N4b_retry_obs_then_agreeing_inf_no_redundant_proposal'] = str(cur)
    c.close()

    # N4c ctrl: different-source disagreeing proposal stays pending
    c = fresh_status("A|B|C")
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("C", "status", "2026-01-01", "2026-12-31", source="crm", origin="observed")])
    _put(db, c, "b2", "2026-01-03T00:00Z", [_fact("A", "status", "2026-01-01", "2026-12-31", source="ai", origin="inferred")])
    _put(db, c, "b3", "2026-01-04T00:00Z", [_fact("B", "status", "2026-01-01", "2026-12-31", source="crm", origin="observed")])
    props = c.execute("SELECT value, source FROM current WHERE entity='cust:1' AND approval='proposed'").fetchall()
    results['N4c_ctrl_different_source_disagreeing_proposal_stays_pending'] = str(props)
    c.close()

    # --- N5 ---
    # N5a: narrow allowed refused when approved value violates it
    c = fresh_status("A|B")
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("B", "status", "2026-01-01", "2026-12-31")])
    try:
        _put(db, c, "d2", "2026-01-03T00:00Z", [_term("status", "allowed", "A")])
        results['N5a_narrow_allowed_refused_with_approved_misfit'] = str('admitted')
    except db.Refusal:
        results['N5a_narrow_allowed_refused_with_approved_misfit'] = str('Refusal')
    c.close()

    # N5b: text -> code + allowed='X' refused when approved 'INVALID' exists
    c = db.connect(":memory:", real_clock=False)
    _put(db, c, "d0", "2026-01-01T00:00Z", [_term("tag", "meaning", "tag", srow="t1"), _term("tag", "type", "text", srow="t2")])
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("INVALID", "tag")])
    try:
        _put(db, c, "d2", "2026-01-03T00:00Z", [_term("tag", "type", "code", srow="t1"), _term("tag", "allowed", "X", srow="t2")])
        results['N5b_text_to_code_with_allowed_refused_with_misfit'] = str('admitted')
    except db.Refusal:
        results['N5b_text_to_code_with_allowed_refused_with_misfit'] = str('Refusal')
    c.close()

    # N5c: shortening term validity refused when it orphans approved rows
    c = db.connect(":memory:", real_clock=False)
    _put(db, c, "d0", "2026-01-01T00:00Z", [
        _term("status", "meaning", "status", "2026-01-01", "2026-12-31", srow="t1"),
        _term("status", "type", "text", "2026-01-01", "2026-12-31", srow="t2"),
    ])
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("ok", "status", "2026-01-01", "2026-12-31")])
    try:
        _put(db, c, "d2", "2026-01-03T00:00Z", [
            _term("status", "meaning", "status", "2026-01-01", "2026-03-31", srow="t1"),
            _term("status", "type", "text", "2026-01-01", "2026-03-31", srow="t2"),
        ])
        results['N5c_shorten_term_validity_refused_when_orphaning_approved'] = str('admitted')
    except db.Refusal:
        results['N5c_shorten_term_validity_refused_when_orphaning_approved'] = str('Refusal')
    c.close()

    # N5d: edge:* structural attr does not falsely block term:from type tightening
    c = db.connect(":memory:", real_clock=False)
    _put(db, c, "e1", "2026-01-01T00:00Z", [
        _fact("cust:1", "from", entity="edge:1", srow="e1"),
        _fact("owns", "kind", entity="edge:1", srow="e2"),
        _fact("cust:2", "to", entity="edge:1", srow="e3"),
        _fact("manual", "rule", entity="edge:1", srow="e4"),
        _term("from", "meaning", "numeric origin", srow="t1"),
        _term("from", "type", "text", srow="t2"),
    ])
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("123", "from", entity="cust:1")])
    try:
        _put(db, c, "d2", "2026-01-03T00:00Z", [_term("from", "type", "integer")])
        results['N5d_edge_structural_attr_does_not_block_term_from_tighten'] = str('admitted')
    except db.Refusal:
        results['N5d_edge_structural_attr_does_not_block_term_from_tighten'] = str('Refusal')
    c.close()

    # N5e ctrl: shortening term when only a PROPOSED row exists still works (test_f06)
    c = db.connect(":memory:", real_clock=False)
    _put(db, c, "d0", "2026-01-01T00:00Z", [_term("tag", "meaning", "tag", srow="t1"), _term("tag", "type", "text", srow="t2")])
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("blue", "tag", origin="inferred")])
    try:
        _put(db, c, "d2", "2026-01-03T00:00Z", [_term("tag", "meaning", "tag", None, "2026-01-05")])
        ap_ref = False
        try:
            db.approve(c, "cust:1", "owner", "D1", "2026-01-06T00:00Z", attr="tag")
        except db.Refusal:
            ap_ref = True
        results['N5e_ctrl_shorten_term_allowed_when_only_proposed_row_exists'] = str((True, ap_ref))
    except db.Refusal:
        results['N5e_ctrl_shorten_term_allowed_when_only_proposed_row_exists'] = str('Refusal')
    c.close()

    # N5f ctrl: narrowing allowed succeeds when all approved rows fit
    c = fresh_status("A|B")
    _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("A", "status")])
    try:
        _put(db, c, "d2", "2026-01-03T00:00Z", [_term("status", "allowed", "A")])
        results['N5f_ctrl_narrow_allowed_succeeds_when_all_approved_fit'] = str('admitted')
    except db.Refusal:
        results['N5f_ctrl_narrow_allowed_succeeds_when_all_approved_fit'] = str('Refusal')
    c.close()

    # --- N7 ---
    # N7a: v2->v4 upgrade with same-minute approval + held-only batch
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "v2.sqlite")
        c = db.connect(p, real_clock=False)
        _put(db, c, "d0", "2026-01-01T00:00Z", [
            _term("status", "meaning", "status", srow="t1"),
            _term("status", "type", "code", srow="t2"),
            _term("status", "allowed", "A", srow="t3"),
        ])
        _put(db, c, "b1", "2026-01-02T00:00Z", [_fact("A", "status", "2026-01-01", "2026-12-31", origin="inferred")])
        db.approve(c, "cust:1", "owner", "D1", "2026-01-02T00:01Z")
        _put(db, c, "b2", "2026-01-02T00:01Z", [_fact("B", "status", "2026-01-01", "2026-12-31")])
        c.execute("UPDATE decisions SET seen_hold=NULL")
        c.execute("UPDATE holds SET after_stmt=NULL, origin_batch=NULL, origin_hold=NULL")
        c.execute("PRAGMA user_version = 2")
        c.close()
        c2 = db.connect(p, real_clock=False)
        _put(db, c2, "d2", "2026-01-03T00:00Z", [_term("status", "allowed", "A|B")])
        db.decide(c2, "rel", "term:status", "release", "ok", "owner", "2026-01-04T00:00Z", effect="release")
        res = db.retry_holds(c2, "ret", "2026-01-05T00:00Z", "rel")
        cur = c2.execute("SELECT value FROM current WHERE entity='cust:1' AND approval='approved'").fetchall()
        results['N7a_v2_upgrade_same_minute_approval_preserves_hold_order'] = str((res['overtaken'], cur))
        c2.close()

    # N7b ctrl: v3 carried hold still behind later CLOSED
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "v3.sqlite")
        c = db.connect(p, real_clock=False)
        _put(db, c, "d0", "2026-01-01T00:00Z", [
            _term("status", "meaning", "status", srow="t1"),
            _term("status", "type", "code", srow="t2"),
            _term("status", "allowed", "A|C", srow="t3"),
        ])
        _put(db, c, "h1", "2026-01-02T00:00Z", [_fact("B", "status")])
        _put(db, c, "c1", "2026-01-03T00:00Z", [_fact("C", "status")])
        db.decide(c, "D1", "term:status", "try", "ok", "owner", "2026-01-04T00:00Z", effect="release")
        db.retry_holds(c, "r1", "2026-01-04T00:01Z", "D1")
        c.execute("UPDATE holds SET after_stmt=NULL, origin_batch=NULL, origin_hold=NULL")
        c.execute("PRAGMA user_version = 3")
        c.close()
        c2 = db.connect(p, real_clock=False)
        _put(db, c2, "d2", "2026-01-05T00:00Z", [_term("status", "allowed", "A|B|C")])
        db.decide(c2, "D2", "term:status", "ok", "ok", "owner", "2026-01-05T00:01Z", effect="release")
        res = db.retry_holds(c2, "r2", "2026-01-06T00:00Z", "D2")
        cur = c2.execute("SELECT value FROM current WHERE entity='cust:1'").fetchall()
        results['N7b_ctrl_v3_upgrade_carried_hold_stays_behind_later_write'] = str((res['overtaken'], cur))
        c2.close()


    return results


class Audit(unittest.TestCase):
    def test_pending_domain_rechecked_at_approval(self):
        c = db.connect(":memory:", real_clock=False)
        self.addCleanup(c.close)
        _put(db, c, "seed", "2026-01-01T00:00Z", [
            _term("status", "meaning", "status", srow="1"),
            _term("status", "type", "code", srow="2"),
            _term("status", "allowed", "A|B", srow="3")])
        _put(db, c, "fact", "2026-01-02T00:00Z", [_fact("B")])
        _put(db, c, "draft", "2026-01-03T00:00Z", [
            _term("status", "allowed", "A", origin="inferred", start="2026-02-01")])
        with self.assertRaisesRegex(db.Refusal, "outside the domain"):
            db.approve(c, "term:status", "owner", "D", "2026-01-04T00:00Z")
        self.assertEqual(db._term(c, "status", on="2026-02-01")["allowed"], "A|B")
        self.assertFalse(c.execute("SELECT 1 FROM decisions WHERE decision_id='D'").fetchone())

    def test_cases(self):
        results = witnesses()
        with Path(__file__).with_name("c91_replay.csv").open() as f:
            expected = {r["case_id"]: r["expected"] for r in csv.DictReader(f)}
        self.assertEqual(results.keys(), expected.keys())
        for case, value in expected.items():
            with self.subTest(case=case):
                self.assertEqual(results[case], value)


if __name__ == "__main__":
    unittest.main()
