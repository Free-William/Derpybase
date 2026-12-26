# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for std-R10: every fact column in facts.csv declares its guarantees, checked on generated data.

Stdlib only (runs in CI without clang, numpy or duckdb).
Run: python modules/derpish/findings/kernel/test_fact_guarantees.py
"""
import copy
import csv
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dkernel as D  # noqa: E402
import test_dkernel as TD  # noqa: E402

K = D.K


def _generated_batches(n_batches=150, seed=10):
    """Build a kernel store with approved, proposed, rejected and incomplete terms, then yield (conn, data)
    for `n_batches` generated clean/messy batches plus targeted edge batches."""
    rnd = random.Random(seed)
    conn = K.connect()
    try:
        K.stage(conn, "dict", TD.dictionary() + [
            # Proposed term that will be rejected (exercises term='rejected')
            dict(source_row="t-rej-m", entity="term:obsolete", attr="meaning", value="retired field",
                 source="ai-draft", origin="inferred"),
            dict(source_row="t-rej-t", entity="term:obsolete", attr="type", value="text",
                 source="ai-draft", origin="inferred"),
            # Incomplete term with type but no meaning (exercises term='missing' while known type=1)
            dict(source_row="t-nom-t", entity="term:typ_only", attr="type", value="integer",
                 source="steward", origin="supplied"),
        ])
        K.admit(conn, "dict", "2026-01-01T00:00Z")
        K.reject(conn, "term:obsolete", "dec:rej-obsolete", "steward", "2026-01-01T01:00Z")

        # Empty batch edge case
        yield conn, []

        # Targeted batch covering rejected, incomplete, missing, bad-bound, blank and nonblank rows
        edge_rows = [
            dict(source_row="e1", entity="cust:1", attr="obsolete", value="v", source="crm", origin="observed"),
            dict(source_row="e2", entity="cust:1", attr="typ_only", value="42", source="crm", origin="observed"),
            dict(source_row="e3", entity="cust:1", attr="ghost", value="x", source="crm", origin="observed",
                 valid_from="2026-02-30"),
            dict(source_row="e4", entity="cust:1", attr="ghost", value="   ", source="crm", origin="observed"),
            dict(source_row="e5", entity="cust:1", attr="status", value=None, source="crm", origin="observed"),
            dict(source_row="e6", entity="cust:1", attr="status", value="PAUSED", source="crm", origin="observed"),
            dict(source_row="e7", entity="edge:1", attr="from", value="cust:1", source="crm", origin="observed",
                 valid_from="2026-03-01", valid_to="2026-01-01"),
        ]
        K.stage(conn, "edge", edge_rows)
        yield conn, conn.execute(
            "SELECT row_id, source_row, entity, attr, value, source, origin, valid_from, valid_to "
            "FROM intake WHERE batch_id = 'edge' ORDER BY row_id"
        ).fetchall()

        for i in range(n_batches):
            rows = TD.batch(rnd, i, "messy" if rnd.random() < 0.35 else "clean")
            bid = "g%d" % i
            K.stage(conn, bid, rows)
            yield conn, conn.execute(
                "SELECT row_id, source_row, entity, attr, value, source, origin, valid_from, valid_to "
                "FROM intake WHERE batch_id = ? ORDER BY row_id", (bid,)
            ).fetchall()
    finally:
        conn.close()


class TestFactGuarantees(unittest.TestCase):
    def test_every_fact_in_facts_csv_declares_valid_guarantees(self):
        fact_rows = D.rows("facts.csv")
        self.assertEqual(len(fact_rows), 12)  # 11 + overlaps (kernel v0.3.7)
        parsed = D.parse_guarantees(fact_rows)
        self.assertEqual(set(parsed), {r["fact"] for r in fact_rows})
        for fact, clauses in parsed.items():
            self.assertGreaterEqual(len(clauses), 1, fact)

    def test_parser_fails_closed_on_missing_or_bad_guarantees(self):
        base = D.rows("facts.csv")
        # Blank guarantees cell must raise
        blank = copy.deepcopy(base)
        blank[0]["guarantees"] = ""
        with self.assertRaises(ValueError):
            D.parse_guarantees(blank)
        # Unknown clause must raise
        bad_clause = copy.deepcopy(base)
        bad_clause[0]["guarantees"] = "positive_ish"
        with self.assertRaises(ValueError):
            D.parse_guarantees(bad_clause)
        # Unknown referenced fact in conditional guarantee must raise
        bad_ref = copy.deepcopy(base)
        bad_ref[1]["guarantees"] = "int; when nonexistent=1 then =0"
        with self.assertRaises(ValueError):
            D.parse_guarantees(bad_ref)

    def test_generated_batches_satisfy_all_declared_guarantees_nonvacuously(self):
        parsed = D.parse_guarantees()
        when_hits = {(fact, cl[1]): 0 for fact, cls in parsed.items() for cl in cls if cl[0] == "when"}
        term_seen = set()
        total_rows = 0
        for conn, data in _generated_batches(150, seed=10):
            cols = D.facts(conn, data)
            violations = D.check_guarantees(cols)
            self.assertEqual(violations, [], "Guarantee violation: %r" % (violations[:3],))
            n = len(cols["value"])
            total_rows += n
            term_seen.update(cols["term"])
            for fact, cls in parsed.items():
                for cl in cls:
                    if cl[0] == "when":
                        for i in range(n):
                            if all(D._cond_holds(c, cols, i) for c in cl[2]):
                                when_hits[(fact, cl[1])] += 1
        self.assertGreater(total_rows, 5000)
        self.assertTrue({"missing", "proposed", "approved"}.issubset(term_seen), term_seen)
        for key, count in when_hits.items():
            self.assertGreater(count, 0, "Conditional guarantee %r was never triggered (vacuous pass)" % (key,))

    def test_planted_mutants_violate_every_declared_clause(self):
        # One clean reference batch covering all conditional antecedents
        base_cols = None
        for conn, data in _generated_batches(2, seed=10):
            if data and len(data) == 7:
                base_cols = D.facts(conn, data)
                break
        self.assertIsNotNone(base_cols)
        self.assertEqual(D.check_guarantees(base_cols), [])

        # Planted mutants targeting EVERY single declared clause across all 12 facts
        mutants = [
            ("bad bound", "in 0|1", lambda c: c["bad bound"].__setitem__(0, 2)),
            ("bad bound", "in 0|1", lambda c: c["bad bound"].__setitem__(0, True)),
            ("from", "int", lambda c: c["from"].__setitem__(0, "2026-01-01")),
            ("from", "range LANE_LO..LANE_HI", lambda c: c["from"].__setitem__(0, D.LANE_HI + 1)),
            ("from", "when bad bound=1 then =LANE_LO", lambda c: c["from"].__setitem__(2, 0)),
            ("to", "int", lambda c: c["to"].__setitem__(0, None)),
            ("to", "range LANE_LO..LANE_HI", lambda c: c["to"].__setitem__(0, D.LANE_LO - 1)),
            ("to", "when bad bound=1 then =LANE_HI", lambda c: c["to"].__setitem__(2, 0)),
            ("link part", "in 0|1", lambda c: c["link part"].__setitem__(0, -1)),
            ("term", "in missing|proposed|rejected|approved", lambda c: c["term"].__setitem__(0, "unknown")),
            ("known type", "in 0|1", lambda c: c["known type"].__setitem__(0, 3)),
            ("known type", "when term!=missing then =1", lambda c: c["known type"].__setitem__(4, 0)),
            ("fits type", "in 0|1", lambda c: c["fits type"].__setitem__(0, False)),
            ("fits type", "when value is blank then =1", lambda c: c["fits type"].__setitem__(3, 0)),
            ("fits type", "when known type=0 and value is nonblank then =0", lambda c: c["fits type"].__setitem__(2, 1)),
            ("versions", "int", lambda c: c["versions"].__setitem__(0, 1.0)),
            ("versions", "min 1", lambda c: c["versions"].__setitem__(0, 0)),
            ("overlaps", "in 0|1", lambda c: c["overlaps"].__setitem__(0, 2)),
            ("value", "text_or_none", lambda c: c["value"].__setitem__(0, 123)),
            ("blank ok", "in 0|1", lambda c: c["blank ok"].__setitem__(0, 2)),
            ("in domain", "in 0|1", lambda c: c["in domain"].__setitem__(0, None)),
            ("in domain", "when value is blank then =1", lambda c: c["in domain"].__setitem__(4, 0)),
            ("in domain", "when known type=0 then =1", lambda c: c["in domain"].__setitem__(2, 0)),
        ]
        # Verify our mutant table covers 100% of clauses declared in facts.csv
        declared = {(f, cl[1]) for f, cls in D.parse_guarantees().items() for cl in cls}
        tested = {(f, clause) for f, clause, _ in mutants}
        self.assertEqual(declared, tested, "Every declared clause must have a planted mutant")

        for fact, clause, mutate in mutants:
            with self.subTest(fact=fact, clause=clause):
                mutated = copy.deepcopy(base_cols)
                mutate(mutated)
                violations = D.check_guarantees(mutated)
                self.assertTrue(
                    any(v[0] == fact and v[1] == clause for v in violations),
                    "Expected (%r, %r) violation, got %r" % (fact, clause, violations),
                )

    def test_schema_mismatch_fails_closed(self):
        conn = K.connect()
        try:
            cols = D.facts(conn, [])
        finally:
            conn.close()
        dropped = {k: v for k, v in cols.items() if k != "value"}
        self.assertTrue(D.check_guarantees(dropped))
        extra = dict(cols, stray=[])
        self.assertTrue(D.check_guarantees(extra))

    def _verify_implied_rows(self, rows, parsed):
        """Verify every (if, then) pair in implied.csv matches facts.csv guarantees, including polarity."""
        supported = {
            ("no term", "not approved"): lambda p: any(
                cl[0] == "in" and "missing" in cl[2] and "approved" in cl[2] for cl in p.get("term", ())
            ),
            ("empty", "fits"): lambda p: any(
                cl[1] == "when value is blank then =1" for cl in p.get("fits type", ())
            ),
            ("empty", "listed"): lambda p: any(
                cl[1] == "when value is blank then =1" for cl in p.get("in domain", ())
            ),
        }
        seen = set()
        for row in rows:
            pair = ((row.get("if") or "").strip(), (row.get("then") or "").strip())
            if not pair[0] or not pair[1]:
                raise AssertionError("Blank if/then cell in implied.csv: %r" % (row,))
            if pair in seen:
                raise AssertionError("Duplicate implication in implied.csv: %r" % (pair,))
            seen.add(pair)
            if pair not in supported:
                raise AssertionError("Unsupported or contradicted LUT implication: %r" % (pair,))
            if not supported[pair](parsed):
                raise AssertionError("facts.csv guarantees do not entail LUT implication: %r" % (pair,))
        missing = set(supported) - seen
        if missing:
            raise AssertionError("Expected LUT implications missing from implied.csv: %r" % (sorted(missing),))

    def test_implied_csv_matches_facts_csv_guarantees(self):
        implied_path = os.path.join(D.ROOT, "modules", "timelines", "why-hard", "tries", "lut", "implied.csv")
        if not os.path.exists(implied_path):
            self.skipTest("implied.csv not present")
        with open(implied_path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        parsed = D.parse_guarantees()
        self._verify_implied_rows(rows, parsed)

    def test_reversed_or_unknown_implied_row_fails_consistency_check(self):
        implied_path = os.path.join(D.ROOT, "modules", "timelines", "why-hard", "tries", "lut", "implied.csv")
        if not os.path.exists(implied_path):
            self.skipTest("implied.csv not present")
        with open(implied_path, encoding="utf-8", newline="") as fh:
            base_rows = list(csv.DictReader(fh))
        parsed = D.parse_guarantees()
        self._verify_implied_rows(base_rows, parsed)

        # Reversing any LUT implication (including polarity flip empty -> not fits) must fail
        reversals = [
            ("empty", "fits", "not fits"),
            ("empty", "listed", "not listed"),
            ("no term", "not approved", "approved"),
        ]
        for lhs, orig_rhs, rev_rhs in reversals:
            with self.subTest(reversal=(lhs, rev_rhs)):
                mutated = copy.deepcopy(base_rows)
                changed = False
                for r in mutated:
                    if r["if"].strip() == lhs and r["then"].strip() == orig_rhs:
                        r["then"] = rev_rhs
                        changed = True
                self.assertTrue(changed)
                with self.assertRaises(AssertionError):
                    self._verify_implied_rows(mutated, parsed)

        # Unknown or missing implication must fail
        with self.assertRaises(AssertionError):
            self._verify_implied_rows(base_rows + [{"if": "empty", "then": "approved", "why": "bogus"}], parsed)
        with self.assertRaises(AssertionError):
            self._verify_implied_rows(base_rows[:-1], parsed)

        # Dropping a required guarantee clause from parsed facts must fail
        dropped_clause = copy.deepcopy(parsed)
        dropped_clause["fits type"] = [cl for cl in dropped_clause["fits type"] if cl[1] != "when value is blank then =1"]
        with self.assertRaises(AssertionError):
            self._verify_implied_rows(base_rows, dropped_clause)


if __name__ == "__main__":
    unittest.main()
