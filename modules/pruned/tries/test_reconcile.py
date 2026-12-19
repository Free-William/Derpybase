"""Tests for tries/reconcile.py: blind validation, seal checks, fence clashes, and revisit hits."""
import csv
import hashlib
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reconcile  # noqa: E402
import pruned  # noqa: E402


def make_row(rid, realm="data", layer="SQL NULL", closed="Typed missingness",
             reason="cost-then", verdict="try", unlocks="Distinguish missing causes",
             cost_or_risk="Export adapter needed", evidence="B35 replay",
             constraint_then="Disk scarce", constraint_now="RLE bitmaps cheap",
             revisit_if="If SQL adds typed missingness"):
    return {
        "id": rid,
        "realm": realm,
        "layer": layer,
        "closed_off": closed,
        "how_it_happened": "Early standard collapsed missing marks",
        "born": "1986",
        "constraint_then": constraint_then,
        "constraint_now": constraint_now,
        "reason": reason,
        "verdict": verdict,
        "unlocks": unlocks,
        "cost_or_risk": cost_or_risk,
        "evidence": evidence,
        "found_by": "test-agent",
        "revisit_if": revisit_if,
    }


def write_rows(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=pruned.COLUMNS["prunings"], lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def valid_bundle(prefix="A"):
    rows = []
    realms = ["ours", "ours", "data", "languages", "standards", "ux", "methods", "work", "rules"]
    for idx in range(12):
        rows.append(make_row(f"{prefix}{idx+1:02d}", realm=realms[idx % len(realms)],
                             layer=f"Layer {idx} custom token{idx}", closed=f"Closed branch alpha{idx}"))
    for idx, (realm, reason) in enumerate([("ours", "integrity"), ("data", "harm"), ("ux", "physics")]):
        rows.append(make_row(f"{prefix}F{idx+1}", realm=realm, layer=f"Fence {idx} safety guard",
                             closed=f"Bypassing safety guard {idx}", reason=reason, verdict="keep-closed",
                             unlocks="", cost_or_risk="Breaks safety", constraint_now="Unchanged",
                             revisit_if="Only with verified enclave"))
    return rows


class ReconcileTests(unittest.TestCase):
    def test_valid_submission_and_seal_match_and_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "hunt.csv")
            write_rows(p, valid_bundle("AG"))
            with open(p, "rb") as fh:
                sha = hashlib.sha256(fh.read()).hexdigest()

            ok = reconcile.inspect_submission(p, expected_seal=sha)
            self.assertTrue(ok["ok"])
            self.assertEqual(ok["seal_status"], "match")
            self.assertEqual(ok["pf_bad"], [])
            self.assertEqual(ok["target_misses"], [])

            prefix_ok = reconcile.inspect_submission(p, expected_seal=sha[:16])
            self.assertTrue(prefix_ok["ok"])
            self.assertEqual(prefix_ok["seal_status"], "match")

            bad_seal = reconcile.inspect_submission(p, expected_seal="0" * 64)
            self.assertFalse(bad_seal["ok"])
            self.assertEqual(bad_seal["seal_status"], "mismatch")

    def test_target_misses_and_pf_violation_caught_without_seed(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "tiny.csv")
            rows = [make_row("T1", reason="physics", verdict="try")]  # trips PF6 + targets
            write_rows(p, rows)
            sub = reconcile.inspect_submission(p)
            self.assertFalse(sub["ok"])
            self.assertIn("PF6", {c for c, _, _ in sub["pf_bad"]})
            self.assertGreaterEqual(len(sub["target_misses"]), 4)

    def test_fence_clash_detected_across_families(self):
        with tempfile.TemporaryDirectory() as td:
            pa, pb = os.path.join(td, "a.csv"), os.path.join(td, "b.csv")
            ra = valid_bundle("A")
            rb = valid_bundle("B")
            ra.append(make_row("AC1", realm="data", layer="Destructive update in place",
                               closed="Overwriting historical audit ledger rows",
                               reason="integrity", verdict="keep-closed", unlocks="",
                               constraint_now="Unchanged"))
            rb.append(make_row("BC1", realm="data", layer="Destructive update in place",
                               closed="Overwriting historical audit ledger rows freely",
                               reason="cost-then", verdict="try"))
            write_rows(pa, ra)
            write_rows(pb, rb)
            subs = [reconcile.inspect_submission(pa, "famA"), reconcile.inspect_submission(pb, "famB")]
            pairs = reconcile.find_pairs(subs)
            clashes = [p for p in pairs if p["kind"] == "fence-clash"]
            self.assertTrue(any(p["left_id"] == "AC1" and p["right_id"] == "BC1" for p in clashes))

    def test_revisit_fact_matching(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "hunt.csv")
            rows = valid_bundle("R")
            rows[0]["revisit_if"] = "When Snapdragon SVE2 native hardware benchmarks land"
            write_rows(p, rows)
            subs = [reconcile.inspect_submission(p, "famR")]
            hits = reconcile.match_revisit_facts(subs, ["Snapdragon SVE2 native timing run posted"])
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0]["id"], "R01")

    def test_cli_compare_writes_csv_artifacts(self):
        with tempfile.TemporaryDirectory() as td:
            pa, pb = os.path.join(td, "a.csv"), os.path.join(td, "b.csv")
            out_dir = os.path.join(td, "out")
            write_rows(pa, valid_bundle("A"))
            write_rows(pb, valid_bundle("B"))
            rc = reconcile.main(["compare", f"a={pa}", f"b={pb}", "--csv-out", out_dir])
            self.assertEqual(rc, 0)
            for name in ("submissions.csv", "steering.csv", "pairs.csv"):
                self.assertTrue(os.path.exists(os.path.join(out_dir, name)))

    def test_plural_normalization_matches_line_and_lines(self):
        rules = reconcile.load_rules()
        ta = reconcile.informative_tokens("1D text lines and line-based diffs", rules["stopwords"])
        tb = reconcile.informative_tokens("Text is a line stream with diff", rules["stopwords"])
        self.assertTrue({"line", "diff", "text"} <= (ta & tb))


if __name__ == "__main__":
    unittest.main()
