# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""C28 handbook hardening & U6 row-driven invariant tests for DERPY.md + FOR-CHATGPT.md.

Stdlib only.
Run: python -W error -m unittest -v modules/handover/test_c28_handbooks.py
"""
import csv
import io
import os
import re
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import handover as ho  # noqa: E402


def _independent_trigger_line(r, reverse=False):
    a = r["must_do"].strip().rstrip(".")
    b = r["never_do"].strip().rstrip(".")
    if reverse:
        a, b = b, a
    return "- **IF %s:** **DO** %s. **NEVER** %s (`%s`)." % (
        r["situation"].strip(), a, b, r["rule_ref"].strip())


def _extract_section(text, heading):
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.strip() == heading:
            out = []
            for nxt in lines[i + 1:]:
                if nxt.startswith("## "):
                    break
                out.append(nxt)
            return out
    return None


class TestC28Handbooks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="c28-hb-")
        self.addCleanup(shutil.rmtree, self.tmp)

    def _read(self, rel):
        with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8", newline="") as fh:
            return fh.read()

    def test_triggers_rows_exist_and_render_exact_ordered_lines_into_derpy_md(self):
        path = os.path.join(ho.ROWS, "triggers.csv")
        self.assertTrue(os.path.exists(path), "missing modules/handover/rows/triggers.csv")
        rows = ho.read_csv(path)
        self.assertGreaterEqual(len(rows), 7)
        self.assertEqual(list(rows[0].keys()), ["id", "situation", "must_do", "never_do", "rule_ref"])
        text = ho.essentials()
        sec = _extract_section(text, "## Operational triggers (IF -> DO / NEVER)")
        self.assertIsNotNone(sec, "missing Operational triggers section")
        actual_bullets = [ln for ln in sec if ln.startswith("- ")]
        expected_bullets = [_independent_trigger_line(r) for r in rows]
        self.assertEqual(actual_bullets, expected_bullets)
        all_lines = text.splitlines()
        for exp in expected_bullets:
            self.assertEqual(all_lines.count(exp), 1)

    def test_handbook_invariants_csv_exists_and_passes_check_handbooks(self):
        inv_path = os.path.join(ho.ROWS, "handbook-invariants.csv")
        self.assertTrue(os.path.exists(inv_path), "missing modules/handover/rows/handbook-invariants.csv")
        rows = ho.read_csv(inv_path)
        self.assertGreaterEqual(len(rows), 26)
        self.assertEqual(list(rows[0].keys()), ["id", "target", "kind", "expect", "why"])
        self.assertTrue(hasattr(ho, "check_handbooks"), "handover.check_handbooks() missing")
        errs = ho.check_handbooks()
        self.assertEqual(errs, [], "check_handbooks failed: %r" % (errs,))

    def test_conciseness_budgets_beat_legacy_baseline_substantially(self):
        derpy = self._read("modules/handover/DERPY.md")
        chatgpt = self._read("installer/FOR-CHATGPT.md")
        self.assertLessEqual(len(derpy.split()), 920, "DERPY.md must stay <= 920 words (was 1429)")
        self.assertLessEqual(len(chatgpt.split()), 260, "FOR-CHATGPT.md must stay <= 260 words")
        self.assertLessEqual(len(derpy.split()) + len(chatgpt.split()), 1150, "Combined handbooks must stay <= 1150 words (was 1584)")

    def test_critical_operational_rules_covered_in_handbooks(self):
        derpy = self._read("modules/handover/DERPY.md")
        chatgpt = self._read("installer/FOR-CHATGPT.md")
        for needle in (
            "owner approval",
            "park as-is",
            "safety-stops.csv",
            "Mr. Rogers read",
            "failing-test-first",
            "push back plainly",
            "wake_on",
            "DERPYBASE-ALL-IN-ONE.md",
            "DERPYBASE-ESSENTIALS.md",
            "PUBLISHED-FILES.sha256",
            "gates.py finish --run",
            "modules/forks",
        ):
            self.assertIn(needle.lower(), derpy.lower(), "DERPY.md missing %r" % (needle,))
        # Verify FOR-CHATGPT.md Team drop bullets structurally (not substring 'd:' which falsely matches 'published:').
        sec = _extract_section(chatgpt, "## Team drop (Q / I / D / A)")
        self.assertIsNotNone(sec, "FOR-CHATGPT.md missing Team drop heading")
        parsed = [m.groups() for ln in sec for m in (re.match(r"^- `([A-Za-z]+:)` (.+)$", ln),) if m]
        self.assertEqual([lbl for lbl, _ in parsed], ["Q:", "I:", "D:", "A:"])
        by_lbl = dict(parsed)
        self.assertIn("exact quote of our human's words", by_lbl["Q:"].lower())
        self.assertIn("interpretation + claim labels", by_lbl["I:"].lower())
        self.assertIn("concrete draft first", by_lbl["D:"].lower())
        self.assertIn("open assumptions and the smallest ask", by_lbl["A:"].lower())
        for needle in ("Boot Baton", "owner's call", "remembered mute", "publish.sh", "Mr. Rogers read"):
            self.assertIn(needle.lower(), chatgpt.lower(), "FOR-CHATGPT.md missing %r" % (needle,))
        self.assertNotIn("(FOR-AGENTS.md", chatgpt, "no-shell ChatGPT doc must not carry broken local markdown link")

    def test_short_why_brief_preserves_reconstructed_and_grammar(self):
        self.assertTrue(hasattr(ho, "short_why_brief"), "handover.short_why_brief() missing")
        self.assertEqual(ho.short_why_brief("First clause; second clause (Habitat 1)."), "First clause.")
        self.assertEqual(ho.short_why_brief("A point; extra (reconstructed from X)"), "A point. (Reconstructed.)")
        self.assertEqual(ho.short_why_brief("No semicolon here."), "No semicolon here.")

    def test_check_handbooks_fails_closed_on_word_bloat_missing_rule_or_drift(self):
        derpy = self._read("modules/handover/DERPY.md")
        chatgpt = self._read("installer/FOR-CHATGPT.md")
        # 1. Word-budget breach
        bloated = derpy + (" filler" * 200)
        errs_bloat = ho.check_handbooks(derpy_text=bloated, chatgpt_text=chatgpt)
        self.assertTrue(any("HB01" in e for e in errs_bloat), errs_bloat)
        # 2. Missing P56 park-as-is guard
        no_p56 = derpy.replace("park as-is", "retry quietly").replace("Park as-is", "Retry quietly")
        errs_p56 = ho.check_handbooks(derpy_text=no_p56, chatgpt_text=chatgpt)
        self.assertTrue(any("HB05" in e for e in errs_p56), errs_p56)
        # 3. Missing Boot Baton in FOR-CHATGPT.md
        no_bb = chatgpt.replace("Boot Baton", "reminder")
        errs_bb = ho.check_handbooks(derpy_text=derpy, chatgpt_text=no_bb)
        self.assertTrue(any("HB11" in e for e in errs_bb), errs_bb)
        # 4. Forbidden relative link re-introduced in FOR-CHATGPT.md
        bad_link = chatgpt + "\nSee [FOR-AGENTS.md](FOR-AGENTS.md#x).\n"
        errs_link = ho.check_handbooks(derpy_text=derpy, chatgpt_text=bad_link)
        self.assertTrue(any("HB14" in e for e in errs_link), errs_link)

    def test_check_handbooks_rejects_all_13_adversarial_reversals_and_label_edits(self):
        derpy = self._read("modules/handover/DERPY.md")
        chatgpt = self._read("installer/FOR-CHATGPT.md")
        trows = ho.read_csv(os.path.join(ho.ROWS, "triggers.csv"))
        # Original passes cleanly.
        self.assertEqual(ho.check_handbooks(derpy_text=derpy, chatgpt_text=chatgpt), [])

        # 1..7: Reversing DO and NEVER on each trigger T1..T7 must fail both exact-line and rendered trigger_clause.
        for r in trows:
            orig_ln = _independent_trigger_line(r, reverse=False)
            rev_ln = _independent_trigger_line(r, reverse=True)
            self.assertEqual(derpy.count(orig_ln), 1, r["id"])
            errs = ho.check_handbooks(derpy_text=derpy.replace(orig_ln, rev_ln), chatgpt_text=chatgpt)
            self.assertTrue(any("rendered %s" % r["id"] in e for e in errs), (r["id"], errs))
            self.assertTrue(any("trigger lines differ" in e for e in errs), (r["id"], errs))

        # Reordering two intact triggers (T1 <-> T2) without changing polarity must still fail exact order check.
        l1 = _independent_trigger_line(trows[0])
        l2 = _independent_trigger_line(trows[1])
        reordered = derpy.replace(l1 + "\n" + l2, l2 + "\n" + l1)
        self.assertNotEqual(reordered, derpy)
        errs_ord = ho.check_handbooks(derpy_text=reordered, chatgpt_text=chatgpt)
        self.assertTrue(any("trigger lines differ" in e for e in errs_ord), errs_ord)

        # 8..11: Omitting each Q/I/D/A label independently (including D: despite 'published:') must fail HB12 + binding.
        bind_ids = {"Q": "HB23", "I": "HB24", "D": "HB25", "A": "HB26"}
        for ch in "QIDA":
            mutated = chatgpt.replace("`%s:` " % ch, "")
            self.assertNotEqual(mutated, chatgpt, ch)
            errs = ho.check_handbooks(derpy_text=derpy, chatgpt_text=mutated)
            self.assertTrue(any("HB12" in e for e in errs), (ch, errs))
            self.assertTrue(any(bind_ids[ch] in e for e in errs), (ch, errs))

        # 12: Exchanging I: and D: labels must fail HB12 (order) and HB24/HB25 (bindings).
        swapped_lbl = chatgpt.replace("`I:`", "TEMP_LBL").replace("`D:`", "`I:`").replace("TEMP_LBL", "`D:`")
        errs_lbl = ho.check_handbooks(derpy_text=derpy, chatgpt_text=swapped_lbl)
        self.assertTrue(any("HB12" in e for e in errs_lbl), errs_lbl)
        self.assertTrue(any("HB24" in e for e in errs_lbl), errs_lbl)
        self.assertTrue(any("HB25" in e for e in errs_lbl), errs_lbl)

        # 13: Exchanging I: and D: explanations (leaving order intact) must fail HB24 and HB25 bindings.
        i_ln, d_ln = [ln for ln in chatgpt.splitlines() if ln.startswith(("- `I:`", "- `D:`"))]
        swapped_body = chatgpt.replace(i_ln, i_ln[:7] + d_ln[7:]).replace(d_ln, d_ln[:7] + i_ln[7:])
        errs_body = ho.check_handbooks(derpy_text=derpy, chatgpt_text=swapped_body)
        self.assertTrue(any("HB24" in e for e in errs_body), errs_body)
        self.assertTrue(any("HB25" in e for e in errs_body), errs_body)

    def test_check_handbooks_rejects_reversed_source_trigger_rows_even_after_regen(self):
        chatgpt = self._read("installer/FOR-CHATGPT.md")
        trows = ho.read_csv(os.path.join(ho.ROWS, "triggers.csv"))
        for r in trows:
            swapped = [dict(row) for row in trows]
            for row in swapped:
                if row["id"] == r["id"]:
                    row["must_do"], row["never_do"] = row["never_do"], row["must_do"]
            tp = os.path.join(self.tmp, "triggers-%s.csv" % r["id"])
            with open(tp, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(ho.TRIGGER_COLS), lineterminator="\n")
                w.writeheader()
                w.writerows(swapped)
            # Even when DERPY.md is freshly regenerated from the reversed triggers.csv, source + rendered polarity fail.
            regen_derpy = ho.essentials(triggers=swapped)
            errs = ho.check_handbooks(derpy_text=regen_derpy, chatgpt_text=chatgpt, triggers_path=tp)
            self.assertTrue(any("triggers.csv source %s" % r["id"] in e for e in errs), (r["id"], errs))
            self.assertTrue(any("rendered %s" % r["id"] in e for e in errs), (r["id"], errs))

    def test_check_handbooks_fails_closed_on_malformed_triggers_and_invariants(self):
        # Bad triggers.csv: duplicate id & blank field
        bad_trig = os.path.join(self.tmp, "triggers.csv")
        with open(bad_trig, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "situation", "must_do", "never_do", "rule_ref"])
            w.writerow(["T1", "sit", "do", "", "P01"])
            w.writerow(["T1", "sit2", "do2", "never2", "P02"])
        errs_t = ho.check_handbooks(triggers_path=bad_trig)
        self.assertTrue(any("empty" in e.lower() for e in errs_t), errs_t)
        self.assertTrue(any("duplicate" in e.lower() for e in errs_t), errs_t)

        # Bad handbook-invariants.csv: unknown kind + malformed structured kinds
        bad_inv = os.path.join(self.tmp, "invariants.csv")
        with open(bad_inv, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "target", "kind", "expect", "why"])
            w.writerow(["HB96", "DERPY.md", "trigger_clause", "T1|MAYBE|x", "bad polarity"])
            w.writerow(["HB97", "FOR-CHATGPT.md", "bullet_order", "## Missing|Q:,I:", "missing heading"])
            w.writerow(["HB98", "FOR-CHATGPT.md", "bullet_bind", "badformat", "missing pipes"])
            w.writerow(["HB99", "DERPY.md", "unknown_kind", "x", "bad"])
        errs_i = ho.check_handbooks(invariants_path=bad_inv)
        self.assertTrue(any("HB96" in e and "malformed trigger_clause" in e for e in errs_i), errs_i)
        self.assertTrue(any("HB97" in e and "missing heading" in e for e in errs_i), errs_i)
        self.assertTrue(any("HB98" in e and "malformed bullet_bind" in e for e in errs_i), errs_i)
        self.assertTrue(any("HB99" in e and "unknown kind" in e.lower() for e in errs_i), errs_i)

    def test_cli_check_handbooks_subcommand_succeeds(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            ho.main(["check-handbooks"])
        self.assertIn("ok:", buf.getvalue().lower())

    def test_mutants_csv_has_zero_stale_anchors(self):
        mut_path = os.path.join(HERE, "mutants.csv")
        rows = ho.read_csv(mut_path)
        self.assertGreaterEqual(len(rows), 48)
        cache = {}
        for r in rows:
            fpath = os.path.join(HERE, r["file"])
            if fpath not in cache:
                with open(fpath, encoding="utf-8") as fh:
                    cache[fpath] = fh.read()
            old = r["old"].replace("\\n", "\n")
            count = cache[fpath].count(old)
            self.assertEqual(count, 1, "mutant %r anchor count=%d in %s" % (r["why"], count, r["file"]))

    def test_readme_and_docstring_no_longer_claim_stale_counts_or_communities(self):
        readme = self._read("modules/handover/README.md")
        self.assertNotIn("(37 tests)", readme)
        self.assertNotIn("(32 deliberate breaks", readme)
        self.assertNotIn("switchboard's genesis", readme)
        self.assertNotIn("communities in the switchboard's genesis", ho.essentials.__doc__ or "")


if __name__ == "__main__":
    unittest.main(verbosity=1)
