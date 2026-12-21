"""Tests for pruned.py: the seed rows pass, and a planted bad row trips each check."""
import copy
import csv
import io
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pruned  # noqa: E402

DATA = pruned.load()


def first(verdict):
    return next(r for r in DATA["prunings"] if r["verdict"] == verdict)


def trip(mutate, verdict="reopened"):
    d = copy.deepcopy(DATA)
    row = next(r for r in d["prunings"] if r["verdict"] == verdict)
    mutate(row, d)
    return {c for c, _, _ in pruned.check(d)}


class Pruned(unittest.TestCase):
    def test_seed_rows_pass(self):
        self.assertEqual(pruned.check(DATA), [])

    def test_pf1_unknown_reason(self):
        self.assertIn("PF1", trip(lambda r, d: r.update(reason="vibes")))

    def test_pf2_missing_context(self):
        self.assertIn("PF2", trip(lambda r, d: r.update(how_it_happened="")))

    def test_pf3_reopened_without_evidence(self):
        self.assertIn("PF3", trip(lambda r, d: r.update(evidence="")))

    def test_pf4_opening_without_unlocks(self):
        self.assertIn("PF4", trip(lambda r, d: r.update(unlocks=""), "try"))

    def test_pf5_fence_without_reason(self):
        self.assertIn("PF5", trip(lambda r, d: r.update(revisit_if=""), "keep-closed"))

    def test_pf6_uranium_reopened(self):
        self.assertIn("PF6", trip(lambda r, d: r.update(verdict="try", unlocks="glow"), "keep-closed"))

    def test_pf7_reopen_without_change(self):
        self.assertIn("PF7", trip(lambda r, d: r.update(constraint_now="Unchanged"), "try"))

    def test_pf8_duplicate_id(self):
        self.assertIn("PF8", trip(lambda r, d: r.update(id=first("keep-closed")["id"])))

    def test_packet_is_blind(self):
        text = pruned.packet(DATA)
        for r in DATA["prunings"]:
            self.assertNotIn(r["closed_off"], text)

    def test_views_fresh(self):
        with open(pruned.DOC, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), pruned.draw_doc(DATA), "PRUNED.md is stale: run pruned.py build")
        with open(pruned.PAGE, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), pruned.draw_page(DATA), "index.html is stale: run pruned.py build")

    def test_pf6_driven_from_reasons_csv(self):
        d = copy.deepcopy(DATA)
        d["reasons"].append({
            "id": "radioactive",
            "reason": "Synthetic test fence",
            "test_question": "Does it glow?",
            "default_stance": "keep closed: a fence, not a habit",
        })
        row = next(r for r in d["prunings"] if r["verdict"] == "try")
        row["reason"] = "radioactive"
        self.assertIn("PF6", {c for c, _, _ in pruned.check(d)})

    def test_pf7_catches_punctuation_and_still_true_spoofs_cxb02(self):
        for spoof in ("Unchanged.", "Unchanged: faster GPUs do not change optics", "Still true, for agents", "No change!"):
            self.assertIn("PF7", trip(lambda r, d, s=spoof: r.update(constraint_now=s), "try"), msg=spoof)
        # Punctuation-only rewrite of constraint_then must also fail PF7
        self.assertIn("PF7", trip(lambda r, d: r.update(constraint_now=r["constraint_then"].upper() + "!!!"), "try"))
        # Contrast clause in a partly-reopened branch (like X7) remains allowed
        self.assertNotIn("PF7", trip(lambda r, d: r.update(
            constraint_now="Still true on glass, but we can show what it pruned"), "partly"))

    def test_pf8_catches_duplicate_vocab_ids_cxb15(self):
        d = copy.deepcopy(DATA)
        d["reasons"].append(copy.deepcopy(d["reasons"][0]))
        bad = pruned.check(d)
        self.assertTrue(any(c == "PF8" and rid.startswith("reasons:") for c, rid, _ in bad))

    def test_duplicate_csv_header_rejected_cxb07_cxd09(self):
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "bad.csv"), "w", encoding="utf-8", newline="") as fh:
                fh.write("a,a\n1,2\n")
            with self.assertRaises(ValueError):
                pruned.rd("bad", td)

    def test_packet_and_hunt_work_without_prunings_csv_cxb01_cxd01(self):
        with tempfile.TemporaryDirectory() as td:
            for name in pruned.PUBLIC_TABLES:
                shutil.copyfile(os.path.join(pruned.ROWS, name + ".csv"), os.path.join(td, name + ".csv"))
            self.assertFalse(os.path.exists(os.path.join(td, "prunings.csv")))
            buf = io.StringIO()
            old = sys.stdout
            try:
                sys.stdout = buf
                rc1 = pruned.main(["packet", "--rows-dir", td])
                rc2 = pruned.main(["hunt", "OAuth", "--clean", "--rows", "0", "--rows-dir", td])
            finally:
                sys.stdout = old
            self.assertEqual(rc1, 0)
            self.assertEqual(rc2, 0)
            self.assertIn("**Q1**", buf.getvalue())

    def test_packet_cites_stable_prompt_ids_cxb14(self):
        text = pruned.packet(DATA)
        for p in DATA["prompts"]:
            self.assertIn(f"**{p['id']}** {p['prompt']}", text)

    def test_hunt_clean_and_row_count_cxb08_cxb13(self):
        clean0 = pruned.hunt_sheet(DATA, "OAuth", count=0, clean=True)
        parsed0 = list(csv.reader(io.StringIO(clean0)))
        self.assertEqual(parsed0, [pruned.COLUMNS["prunings"]])

        clean2 = pruned.hunt_sheet(DATA, "OAuth", count=2, clean=True)
        parsed2 = list(csv.reader(io.StringIO(clean2)))
        self.assertEqual(len(parsed2), 3)
        self.assertEqual(parsed2[1][2], "OAuth")

    def test_s7_wrong_fence_reclassified_while_cxd12_fence_holds(self):
        by_id = {r["id"]: r for r in DATA["prunings"]}
        self.assertEqual((by_id["S7"]["reason"], by_id["S7"]["verdict"]), ("coordination", "partly"))
        self.assertEqual((by_id["CXD12"]["reason"], by_id["CXD12"]["verdict"]), ("integrity", "keep-closed"))


if __name__ == "__main__":
    unittest.main()
