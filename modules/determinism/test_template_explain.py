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

    def test_number_and_confidence_labels_pass_while_outside_numbers_still_fail(self):
        F = TE._faithful(REPO)
        for name in ("Top Ten", "Two Year Total", "Confidence 95", "Thousands Sold", "95% Confident"):
            with self.subTest(label=name):
                rows = [
                    {"subject": f"column:{name}", "attr": "role", "value": "measure",
                     "origin": "savant", "note": "confidence 0.9; numeric"},
                    {"subject": f"column:{name}", "attr": "caption", "value": name,
                     "origin": "savant", "note": "confidence 1.0; word table"},
                    {"subject": f"column:{name}", "attr": "folder", "value": name,
                     "origin": "savant", "note": "confidence 1.0; rule"},
                ]
                res = TE.serve_explain(rows)
                self.assertTrue(res["ok"], res)
                self.assertEqual(res["source"], "template")
                self.assertIn(f"{name} looks like a measure", res["text"])
                self.assertTrue(F.check(res["text"], rows)[0])

        # Exact single-row review repros (Top Ten, Two Year Total, Confidence 95).
        for name in ("Top Ten", "Two Year Total", "Confidence 95"):
            with self.subTest(single_row=name):
                row = {"subject": f"column:{name}", "attr": "role", "value": "measure",
                       "origin": "savant", "note": "confidence 0.9; numeric"}
                res = TE.serve_explain([row])
                self.assertTrue(res["ok"], res)
                self.assertEqual(res["source"], "template")
                self.assertIn(f"{name} looks like a measure", res["text"])

        # Unsupported numbers or confidences OUTSIDE the label span must still fail.
        top_ten = [{"subject": "column:Top Ten", "attr": "role", "value": "measure",
                    "origin": "savant", "note": "confidence 0.9; numeric"}]
        ok_num, bad_num = F.check("Top Ten is a measure (0.9 sure), with 42 rows.", top_ten, label_spans=[(0, 7)])
        self.assertFalse(ok_num)
        self.assertIn(("number", "42"), bad_num)

        ok_spelled, bad_spelled = F.check(
            "Top Ten is a measure (0.9 sure), ten times bigger.", top_ten, label_spans=[(0, 7)]
        )
        self.assertFalse(ok_spelled)
        self.assertIn(("number", "10"), bad_spelled)

        conf95 = [{"subject": "column:Confidence 95", "attr": "role", "value": "measure",
                   "origin": "savant", "note": "confidence 0.9; numeric"}]
        ok_conf, bad_conf = F.check(
            "Confidence 95 is a measure (95% sure).", conf95, label_spans=[(0, 13)]
        )
        self.assertFalse(ok_conf)
        self.assertIn(("confidence", "95%"), bad_conf)

        # Rewrite path without trusted spans also rejects unsupported numbers outside the label.
        rej = TE.serve_explain(top_ten, rewrite="Top Ten is a measure (0.9 sure) across 42 claims.")
        self.assertFalse(rej["rewrite_kept"])
        self.assertEqual(rej["source"], "template")

    def test_note_word_exemption_scoped_to_copied_rationale_spans(self):
        rows = [{
            "subject": "column:amount", "attr": "role", "value": "measure",
            "origin": "savant", "note": "confidence 0.9; dimension candidate",
        }]
        tpl = TE.serve_explain(rows)
        self.assertTrue(tpl["ok"], tpl)
        self.assertEqual(tpl["source"], "template")

        # Exact review repro: note mentioning "dimension" must NOT admit a contradictory role rewrite.
        bad = TE.serve_explain(rows, rewrite="amount is a dimension.")
        self.assertFalse(bad["rewrite_kept"])
        self.assertEqual(bad["source"], "template")
        self.assertEqual(bad["text"], tpl["text"])
        self.assertTrue(any("dimension" in msg for _, msg in bad["rejected"]), bad["rejected"])

        # Copying the rationale phrase while also asserting a contradictory role must STILL fail.
        both = TE.serve_explain(rows, rewrite="amount is a dimension, because of dimension candidate.")
        self.assertFalse(both["rewrite_kept"])
        self.assertEqual(both["source"], "template")
        self.assertTrue(any("dimension" in msg for _, msg in both["rejected"]), both["rejected"])

        # Copying the exact multi-word rationale phrase with the true role passes.
        good = TE.serve_explain(rows, rewrite="amount is a measure (0.9 sure), because of dimension candidate.")
        self.assertTrue(good["rewrite_kept"], good)
        self.assertEqual(good["source"], "rewrite")

        # A single-word note rationale passes in the exact template slot, never in free prose.
        one_word_note = [{
            "subject": "column:amount", "attr": "role", "value": "measure",
            "origin": "savant", "note": "confidence 0.9; dimension",
        }]
        tpl_one = TE.serve_explain(one_word_note)
        self.assertTrue(tpl_one["ok"])
        self.assertEqual(tpl_one["source"], "template")
        bad_one = TE.serve_explain(one_word_note, rewrite="amount is a dimension.")
        self.assertFalse(bad_one["rewrite_kept"])
        self.assertEqual(bad_one["source"], "template")

    def test_rationale_with_article_cannot_mask_contradictory_predicate(self):
        # Exact review repro: note supplies the article ("a dimension"), rewrite asserts contradictory role.
        for why in ("dimension candidate", "a dimension", "is a dimension"):
            row = {
                "subject": "column:amount", "attr": "role", "value": "measure",
                "origin": "savant", "note": "confidence 0.9; " + why,
            }
            with self.subTest(why=why):
                tpl = TE.serve_explain([row])
                self.assertTrue(tpl["ok"], tpl)
                self.assertEqual(tpl["source"], "template")

                for bad_rewrite in (
                    "amount is a dimension.",
                    "amount is a dimension candidate.",
                    "amount looks like a dimension.",
                    "amount is a measure because it is a dimension.",
                    "amount is a dimension, because of " + why + ".",
                ):
                    res = TE.serve_explain([row], rewrite=bad_rewrite)
                    self.assertFalse(res["rewrite_kept"], (why, bad_rewrite, res))
                    self.assertEqual(res["source"], "template")
                    self.assertEqual(res["text"], tpl["text"])
                    self.assertTrue(any("dimension" in msg for _, msg in res["rejected"]), res["rejected"])

        # True role preceding a copied reason in an explicit rationale context is kept.
        for why, rewrite in (
            ("dimension candidate", "amount is a measure (0.9 sure), because of dimension candidate."),
            ("a dimension", "amount is a measure (0.9 sure), because of a dimension."),
            ("a dimension", "amount is a measure (0.9 sure), due to a dimension."),
            ("dimension candidate", "amount is a measure (reason: dimension candidate)."),
        ):
            row = {
                "subject": "column:amount", "attr": "role", "value": "measure",
                "origin": "savant", "note": "confidence 0.9; " + why,
            }
            with self.subTest(kept_why=why, rewrite=rewrite):
                res = TE.serve_explain([row], rewrite=rewrite)
                self.assertTrue(res["rewrite_kept"], res)
                self.assertEqual(res["source"], "rewrite")
                self.assertEqual(res["text"], rewrite)

        # Unset summarize op inside a note phrase also cannot excuse an imperative outside a rationale cue.
        sum_note = [{
            "subject": "column:amount", "attr": "role", "value": "measure",
            "origin": "savant", "note": "confidence 0.9; sum it",
        }]
        self.assertTrue(TE.serve_explain(sum_note)["ok"])
        bad_sum = TE.serve_explain(sum_note, rewrite="amount is a measure. Sum it.")
        self.assertFalse(bad_sum["rewrite_kept"])
        self.assertEqual(bad_sum["source"], "template")

    def test_caption_and_calendar_key_contexts_pass_while_wrong_claims_fail(self):
        # e18-like: unquoted multi-word caption "Claim count" with summarize=sum.
        e18_rows = [
            {"subject": "column:fct_claim.claim_count", "attr": "role", "value": "measure", "origin": "savant",
             "note": "confidence 0.70; val:is_num (+1.7)"},
            {"subject": "column:fct_claim.claim_count", "attr": "summarize", "value": "sum", "origin": "savant",
             "note": "confidence 1.00; val:int_only (+0.7)"},
            {"subject": "column:fct_claim.claim_count", "attr": "caption", "value": "Claim count", "origin": "savant",
             "note": "confidence 1.00; word table: claim->claim count->count"},
            {"subject": "column:fct_claim.claim_count", "attr": "folder", "value": "Claims", "origin": "savant",
             "note": "confidence 1.00; rule: from the table it describes"},
            {"subject": "column:fct_claim.claim_count", "attr": "hidden", "value": "false", "origin": "savant",
             "note": "confidence 0.70; shown"},
        ]
        for good in (
            "fct_claim.claim_count is a measure captioned Claim count in the Claims folder, summed by default, and it is shown.",
            "The proposal would show Claim count as a measure in the Claims folder and summarize its integer values by sum.",
        ):
            with self.subTest(e18_good=good):
                res = TE.serve_explain(e18_rows, rewrite=good)
                self.assertTrue(res["rewrite_kept"], res)

        for bad in (
            "Claim count is a measure. Count it.",
            "fct_claim.claim_count is a measure captioned Claim count, summarized by count.",
            "fct_claim.claim_count is a measure summarized by Claim count.",
            "fct_claim.claim_count is a measure, so confirm it really is a count to add up.",
        ):
            with self.subTest(e18_bad=bad):
                res = TE.serve_explain(e18_rows, rewrite=bad)
                self.assertFalse(res["rewrite_kept"], res)
                self.assertTrue(any("count" in msg for _, msg in res["rejected"]), res["rejected"])

        # e26-like: role=date with hidden note "a fact's copy of the calendar key".
        e26_rows = [
            {"subject": "column:fct_claim.paid_month", "attr": "role", "value": "date", "origin": "savant",
             "note": "confidence 0.41; links to the calendar dim_month.month_key (0.97)"},
            {"subject": "column:fct_claim.paid_month", "attr": "caption", "value": "Paid month", "origin": "savant",
             "note": "confidence 1.00; word table: paid->paid month->month"},
            {"subject": "column:fct_claim.paid_month", "attr": "folder", "value": "Time", "origin": "savant",
             "note": "confidence 1.00; rule: from the table it describes"},
            {"subject": "column:fct_claim.paid_month", "attr": "hidden", "value": "true", "origin": "savant",
             "note": "confidence 0.41; a fact's copy of the calendar key"},
        ]
        for good in (
            "fct_claim.paid_month is a date captioned Paid month in the Time folder, and it is hidden as a copy of the calendar key.",
            "fct_claim.paid_month is proposed as a date (confidence 0.41). It is hidden as a fact's copy of the calendar key (confidence 0.41).",
            'The proposal is to classify "Paid month" as a date in the Time folder (confidence 0.41), based on its link to the calendar key dim_month.month_key (0.97). It would be hidden because it is the fact table\'s copy of the calendar key.',
        ):
            with self.subTest(e26_good=good):
                res = TE.serve_explain(e26_rows, rewrite=good)
                self.assertTrue(res["rewrite_kept"], res)

        for bad in (
            "fct_claim.paid_month is a key in the Time folder.",
            "fct_claim.paid_month is a calendar key in the Time folder.",
            "fct_claim.paid_month is proposed as a calendar key.",
            "fct_claim.paid_month looks like the calendar key.",
        ):
            with self.subTest(e26_bad=bad):
                res = TE.serve_explain(e26_rows, rewrite=bad)
                self.assertFalse(res["rewrite_kept"], res)
                self.assertTrue(any("key" in msg for _, msg in res["rejected"]), res["rejected"])

    def test_distinct_count_caption_rejects_false_aggregation_claims_but_keeps_label_and_subject_refs(self):
        # Exact review repros from PR 1126 rechecks: caption "Distinct count" while summarize=sum.
        rows = [dict(r) for r in SAMPLE_ROWS]
        next(r for r in rows if r["attr"] == "caption")["value"] = "Distinct count"
        bad_templates = [
            "The measure uses distinct count.",
            "Default aggregation: distinct count.",
            "Summarized by distinct count.",
            "Distinct count is the default aggregation.",
            "Distinct count is used.",
            "The chart shows distinct count.",
            "The default aggregation is shown as distinct count.",
            "The aggregation is displayed as distinct count.",
            "The chart shows distinct count as the default aggregation.",
            "The proposal shows distinct count as the default aggregation.",
            "The aggregation of the column is shown as distinct count.",
            "It is shown as distinct count.",
            "Distinct count is shown as the default aggregation.",
            "Distinct count is shown in the chart as the default aggregation.",
            "The column is shown as distinct count by default.",
            "paid_amt is shown as distinct count by default.",
            "The default aggregation is called distinct count.",
            "The default aggregation is labeled as distinct count.",
            "The default aggregation is named distinct count.",
            "The default aggregation is labelled distinct count.",
            "The aggregation is titled distinct count.",
            "The summarization is called distinct count.",
            "The default is called distinct count.",
            "The default is labeled as distinct count.",
            "The default aggregation is sum, and it is called distinct count.",
            "paid_amt is a measure whose default aggregation is labeled as distinct count.",
            "The measure uses an aggregation called distinct count.",
            "paid_amt is called distinct count by default.",
            "paid_amt is labeled as distinct count as the default aggregation.",
            "Aggregation label: distinct count.",
            "Default aggregation name: distinct count.",
        ]
        for mark in ("'", "\u2019"):
            bad_templates.extend([
                f"The chart displays distinct count as the measure{mark}s default aggregation.",
                f"Distinct count is the field{mark}s default aggregation.",
                f"The field{mark}s default aggregation is shown as distinct count.",
                f"paid_amt{mark}s default aggregation is shown as distinct count.",
                f"The field{mark}s default aggregation is called distinct count.",
                f"paid_amt{mark}s aggregation is labeled as distinct count.",
            ])
        for subj in ("paid_amt", "fct_claim.paid_amt", "column:fct_claim.paid_amt"):
            for sep in (" ", "\n", "\r\n", "\n  ", "\n\n"):
                bad_templates.extend([
                    f"The default aggregation for{sep}{subj} is called distinct count.",
                    f"The default aggregation for{sep}{subj} is labeled as distinct count.",
                    f"The default aggregation for{sep}{subj} caption: distinct count.",
                    f"The default aggregation for{sep}{subj} is shown as distinct count.",
                    f"The default aggregation for{sep}{subj} is displayed as distinct count.",
                ])
            bad_templates.extend([
                f"The default aggregation\nfor {subj} is shown as distinct count.",
                f"The default aggregation for {subj}\nis called distinct count.",
                f"The default aggregation for {subj}\n\nis called distinct count.",
                f"The default aggregation for {subj}\nis shown as distinct count.",
                f"The default aggregation for {subj}\ncaption: distinct count.",
            ])
        bad_templates.extend([
            "The default aggregation\ncaption: distinct count.",
            "Default aggregation\nname: distinct count.",
            "paid_amt is a measure, its default\nis sum, and is shown as distinct count.",
        ])
        for bad in bad_templates:
            with self.subTest(bad=bad):
                res = TE.serve_explain(rows, rewrite=bad)
                self.assertFalse(res["rewrite_kept"], res)
                self.assertEqual(res["source"], "template")
                self.assertTrue(any("count" in msg for _, msg in res["rejected"]), res["rejected"])

        # Positive controls: subject position, explicit label-reference cues, and field/label display wording pass.
        good_templates = [
            "Distinct count is a measure summed by default in Claims.",
            "Distinct count (paid_amt) is a measure (99% sure), summed by default.",
            "paid_amt is a measure summed by default. Caption: Distinct count.",
            "paid_amt is a measure captioned Distinct count and summed by default.",
            "paid_amt is called Distinct count.",
            "The column is labeled as Distinct count.",
            "paid_amt is summed by default and labeled as Distinct count.",
            "The default aggregation is sum, and paid_amt is labeled as Distinct count.",
            "The proposal would show paid_amt as a measure called Distinct count.",
            "paid_amt is shown as Distinct count.",
            "The column is displayed as Distinct count.",
            "Its caption is shown as Distinct count.",
            "The field's caption is shown as Distinct count.",
            "The field\u2019s caption is shown as Distinct count.",
            "paid_amt\u2019s label is displayed as Distinct count.",
            "paid_amt is a measure summed by default and shown as Distinct count.",
            "The proposal would show Distinct count as a measure summed by default.",
            "The proposal shows Distinct count as the label.",
            "Default aggregation: sum\nCaption: Distinct count.",
            "The default aggregation is sum.\nCaption: Distinct count.",
            "The default aggregation is sum.\nDistinct count is a measure summed by default.",
            "The default aggregation is sum\n\npaid_amt is shown as Distinct count.",
            "The default aggregation is sum\n\nCaption: Distinct count.",
        ]
        for subj in ("paid_amt", "fct_claim.paid_amt", "column:fct_claim.paid_amt"):
            good_templates.extend([
                f"{subj} is called Distinct count.",
                f"{subj} is shown as Distinct count.",
                f"{subj} is displayed as Distinct count.",
                f"The default aggregation for {subj} is called sum.",
                f"The default aggregation for {subj} is sum. {subj} is called Distinct count.",
                f"The default aggregation for {subj} is sum. {subj} is shown as Distinct count.",
                f"The default aggregation for {subj} is sum; {subj} is displayed as Distinct count.",
                f"The default aggregation for {subj} is sum; caption: Distinct count.",
                f"The default aggregation is sum.\n{subj} is called Distinct count.",
                f"The default aggregation is sum.\n{subj} is shown as Distinct count.",
                f"The default aggregation is sum;\n{subj} is displayed as Distinct count.",
                f"The default aggregation for\n{subj} is called sum.",
                f"{subj} is a measure summed by default and is shown as Distinct count.",
            ])
        for good in good_templates:
            with self.subTest(good=good):
                res = TE.serve_explain(rows, rewrite=good)
                self.assertTrue(res["rewrite_kept"], res)
                self.assertEqual(res["source"], "rewrite")


if __name__ == "__main__":
    unittest.main()
