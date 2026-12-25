# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for W09: template explain as the default with faithful.check gating (T17).

Written before implementation so every check and fallback case is witnessed failing first.
  python -m unittest modules/determinism/test_template_explain.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import template_explain as TE  # noqa: E402

SAMPLE_ROWS = [
    {"subject": "column:fct_claim.paid_amt", "attr": "role", "value": "measure", "origin": "savant",
     "note": "confidence 0.99; val:is_num (+1.7), val:has_dot (+1.6)"},
    {"subject": "column:fct_claim.paid_amt", "attr": "summarize", "value": "sum", "origin": "savant",
     "note": "confidence 1.00; cue:money_word (+0.5)"},
    {"subject": "column:fct_claim.paid_amt", "attr": "caption", "value": "Paid amount", "origin": "savant",
     "note": "confidence 1.00; word table: paid->paid amt->amount"},
    {"subject": "column:fct_claim.paid_amt", "attr": "folder", "value": "Claims", "origin": "savant",
     "note": "confidence 1.00; rule: from the table it describes"},
    {"subject": "column:fct_claim.paid_amt", "attr": "hidden", "value": "false", "origin": "savant",
     "note": "confidence 0.99; shown"},
]


class TemplateExplain(unittest.TestCase):
    def test_default_serves_template_without_calling_any_model(self):
        res = TE.serve_explain(SAMPLE_ROWS)
        self.assertTrue(res["ok"])
        self.assertEqual(res["source"], "template")
        self.assertFalse(res["rewrite_attempted"])
        self.assertFalse(res["rewrite_kept"])
        self.assertEqual(res["rejected"], [])
        self.assertIn("paid_amt", res["text"])
        self.assertIn("Paid amount", res["text"])

    def test_faithful_model_rewrite_is_kept(self):
        good = 'paid_amt is a measure (99% sure) summed by default and shown as "Paid amount" in Claims.'
        res = TE.serve_explain(SAMPLE_ROWS, rewrite=good)
        self.assertTrue(res["ok"])
        self.assertEqual(res["source"], "rewrite")
        self.assertTrue(res["rewrite_attempted"])
        self.assertTrue(res["rewrite_kept"])
        self.assertEqual(res["text"], good)
        self.assertEqual(res["rejected"], [])

    def test_unfaithful_model_rewrite_falls_back_to_template(self):
        # Invents an unsupported average statistic and wrong role word.
        bad = "paid_amt is a dimension that averages 412.50 per claim."
        tpl = TE.serve_explain(SAMPLE_ROWS)["text"]
        res = TE.serve_explain(SAMPLE_ROWS, rewrite=bad)
        self.assertTrue(res["ok"])
        self.assertEqual(res["source"], "template")
        self.assertTrue(res["rewrite_attempted"])
        self.assertFalse(res["rewrite_kept"])
        self.assertEqual(res["text"], tpl)
        self.assertTrue(res["rejected"])

    def test_blank_nonstring_and_crashing_rewrites_fall_back_to_template(self):
        tpl = TE.serve_explain(SAMPLE_ROWS)["text"]
        for bad in ("", "   \n\t ", 12345):
            with self.subTest(bad=bad):
                res = TE.serve_explain(SAMPLE_ROWS, rewrite=bad)
                self.assertEqual(res["source"], "template")
                self.assertFalse(res["rewrite_kept"])
                self.assertEqual(res["text"], tpl)
                self.assertTrue(res["rejected"])

        def boom(_rows, _tpl):
            raise RuntimeError("model timed out")

        res = TE.serve_explain(SAMPLE_ROWS, rewrite=boom)
        self.assertEqual(res["source"], "template")
        self.assertTrue(res["rewrite_attempted"])
        self.assertFalse(res["rewrite_kept"])
        self.assertEqual(res["text"], tpl)
        self.assertEqual(res["rejected"][0][0], "error")

    def test_callable_rewrite_receives_rows_and_template(self):
        seen = {}

        def polisher(rows, tpl):
            seen["n"] = len(rows)
            seen["tpl"] = tpl
            return "Paid amount (paid_amt) is a measure (0.99 sure), totaled with sum in the Claims folder."

        res = TE.serve_explain(SAMPLE_ROWS, rewrite=polisher)
        self.assertEqual(seen["n"], len(SAMPLE_ROWS))
        self.assertIn("paid_amt", seen["tpl"])
        self.assertEqual(res["source"], "rewrite")
        self.assertTrue(res["rewrite_kept"])

    def test_empty_rows_and_mixed_subjects_handled_safely(self):
        empty = TE.serve_explain([])
        self.assertFalse(empty["ok"])
        self.assertEqual(empty["source"], "empty")
        mixed = [SAMPLE_ROWS[0], dict(SAMPLE_ROWS[0], subject="column:other.col")]
        with self.assertRaises(ValueError):
            TE.serve_explain(mixed)

    def test_replay_matches_shipped_w09_rows_and_every_output_is_faithful(self):
        live = TE.replay(repo=REPO)
        shipped = TE.load_shipped()
        self.assertEqual(live, shipped)
        self.assertGreaterEqual(len(live), 9)
        for row in live:
            self.assertEqual(row["faithful_out"], row["items"], row)
            self.assertEqual(row["faithful_rate"], "1.0000", row)
        # At least some real R1 cloud rewrites were caught and replaced by the template.
        total_rejected = sum(int(r["rewrites_rejected"]) for r in live)
        self.assertGreater(total_rejected, 0)
        self.assertEqual(TE.main(["--check"]), 0)

    def test_savant_serve_explain_rows_uses_template_default_and_gates_rewrite(self):
        sys.path.insert(0, os.path.join(REPO, "modules", "savant", "fallback"))
        import serve  # noqa: E402

        user = "\n".join(
            "%s | %s | %s | %s" % (r["subject"], r["attr"], r["value"], r["note"])
            for r in SAMPLE_ROWS
        )
        default_text = serve.explain_rows(user)
        self.assertIn("paid_amt", default_text)
        # Unfaithful rewrite is rejected and falls back to the exact template.
        self.assertEqual(
            serve.explain_rows(user, rewrite="paid_amt averages 999.99 under HIPAA-5010."),
            default_text,
        )
        # Faithful rewrite is kept.
        good = 'paid_amt is a measure (99% sure) shown as "Paid amount".'
        self.assertEqual(serve.explain_rows(user, rewrite=good), good)
        # OpenAI-shaped completion serves template default without numpy or a model call.
        resp = serve.completion({
            "messages": [
                {"role": "system", "content": "Explain these rows."},
                {"role": "user", "content": user},
            ]
        })
        self.assertEqual(resp["choices"][0]["message"]["content"], default_text)

    def test_copied_field_names_matching_value_words_do_not_false_fail(self):
        sys.path.insert(0, os.path.join(REPO, "modules", "savant", "fallback"))
        import serve  # noqa: E402

        # Exact repro from review: single-word field name 'count' with no summarize row.
        count_rows = [
            {"subject": "column:count", "attr": "role", "value": "measure", "origin": "savant",
             "note": "confidence 0.9; numeric"},
        ]
        res = TE.serve_explain(count_rows)
        self.assertTrue(res["ok"])
        self.assertEqual(res["source"], "template")
        self.assertIn("count looks like a measure", res["text"])

        # Unrelated value words (wrong role or invented summarize op) are still rejected.
        bad_role = TE.serve_explain(count_rows, rewrite="count is a dimension (90% sure).")
        self.assertFalse(bad_role["rewrite_kept"])
        self.assertEqual(bad_role["source"], "template")
        bad_sum = TE.serve_explain(count_rows, rewrite="count is a measure; sum it.")
        self.assertFalse(bad_sum["rewrite_kept"])
        self.assertEqual(bad_sum["source"], "template")

        # HTTP completion path serves HTTP 200 / valid content instead of raising ValueError (HTTP 400).
        resp = serve.completion({
            "messages": [
                {"role": "system", "content": "Explain these rows."},
                {"role": "user", "content": "column:count | role | measure | confidence 0.9; numeric"},
            ]
        })
        self.assertIn("count looks like a measure", resp["choices"][0]["message"]["content"])

        # Other domain-colliding bare field names (sum, date, key, avg) and multiword labels also pass default path.
        for field in ("sum", "dimension", "date", "key", "avg", "scale", "Unit Cost", "Total Count", "Order Date"):
            with self.subTest(field=field):
                rows = [
                    {"subject": f"column:{field}", "attr": "role", "value": "measure", "origin": "savant",
                     "note": "confidence 0.9; numeric"},
                    {"subject": f"column:{field}", "attr": "folder", "value": "Date", "origin": "savant",
                     "note": "confidence 1.0; rule"},
                ]
                out = TE.serve_explain(rows)
                self.assertTrue(out["ok"], out)
                self.assertEqual(out["source"], "template")
                self.assertIn(f"{field} looks like a measure", out["text"])
                # Direct check(template, rows) also recognizes the exact template label spans.
                self.assertTrue(TE._faithful(REPO).check(out["text"], rows)[0])

    def test_copied_names_cannot_conceal_invented_ops_or_contradictory_roles(self):
        def one_row(name):
            return [{
                "subject": f"column:{name}", "attr": "role", "value": "measure",
                "origin": "savant", "note": "confidence 0.9; numeric",
            }]

        # Exact review regressions: copied field name must NOT exempt second occurrence or ambiguous prose.
        for name, rewrite, expect_word in (
            ("amount", "amount is a measure. Sum it.", "sum"),
            ("sum", "sum is a measure. Sum it.", "sum"),
            ("dimension", "dimension is a dimension.", "dimension"),
            ("sum", '"sum" is a measure. Sum it.', "sum"),
            ("dimension", '"dimension" is a dimension.', "dimension"),
            ("Total Count", '"Total Count" is a measure. Count it.', "count"),
            ("Order Date", '"Order Date" is a date.', "date"),
        ):
            with self.subTest(name=name, rewrite=rewrite):
                rows = one_row(name)
                tpl = TE.serve_explain(rows)["text"]
                res = TE.serve_explain(rows, rewrite=rewrite)
                self.assertTrue(res["ok"])
                self.assertEqual(res["source"], "template")
                self.assertFalse(res["rewrite_kept"])
                self.assertEqual(res["text"], tpl)
                self.assertTrue(any(expect_word in msg for _, msg in res["rejected"]), res["rejected"])

        # Identified quoted label spans without conflicting claim words are kept cleanly.
        for name, rewrite in (
            ("sum", '"sum" is a measure (90% sure).'),
            ("dimension", '"dimension" is a measure (90% sure).'),
            ("Total Count", '"Total Count" is a measure (90% sure).'),
            ("Order Date", '"Order Date" is a measure (90% sure).'),
        ):
            with self.subTest(kept=name):
                res = TE.serve_explain(one_row(name), rewrite=rewrite)
                self.assertTrue(res["ok"])
                self.assertEqual(res["source"], "rewrite")
                self.assertTrue(res["rewrite_kept"])
                self.assertEqual(res["text"], rewrite)

        # Multiword default-path regression (Total Count, Order Date, Unit Cost) with single role row.
        for name in ("count", "Unit Cost", "Total Count", "Order Date"):
            with self.subTest(default_name=name):
                res = TE.serve_explain(one_row(name))
                self.assertTrue(res["ok"])
                self.assertEqual(res["source"], "template")
                self.assertIn(f"{name} looks like a measure", res["text"])


if __name__ == "__main__":
    unittest.main()
