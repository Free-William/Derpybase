"""Regression and negative-control suite for evidence/compare (C93 K12/K14/K15/K16)."""
import copy
import csv
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "derpy"))
sys.path.insert(0, str(ROOT / "kernel"))

import bi_roundtrip as bi
import check_results as cr
import check_pbir as cp


def _write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def _load_results():
    with (HERE / "results.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


class K12PbirBindingControls(unittest.TestCase):
    """K12: pbir_files emits Power BI-valid Series and multi-measure visuals; check_pbir catches dropped/mutated/inactive."""

    def setUp(self):
        self.ir = bi.new_ir("Trial", tables=[dict(
            name="Sales",
            columns=[dict(name="Region")],
            measures=[dict(name="Revenue"), dict(name="Cost")],
        )])
        files = bi.pbir_files(self.ir, "Report", "Model", {"pages": [{"name": "Trial", "visuals": [
            dict(type="bar", title="Revenue by Region", series=["Region"], values=["Revenue"]),
            dict(type="bar", title="Revenue and Cost", values=["Revenue", "Cost"]),
        ]}]})
        visuals = [v for name, v in sorted(files.items()) if name.endswith("/visual.json")]
        by_title = {}
        for v in visuals:
            title_lit = v["visual"]["visualContainerObjects"]["title"][0]["properties"]["text"]["expr"]["Literal"]["Value"]
            by_title[title_lit.strip("'")] = v
        self.series_visual = by_title["Revenue by Region"]
        self.multi_visual = by_title["Revenue and Cost"]
        self.req_series = {
            ("Series", "Column", "Sales", "Region"),
            ("Y", "Measure", "Sales", "Revenue"),
        }
        self.req_multi = {
            ("Y", "Measure", "Sales", "Revenue"),
            ("Y", "Measure", "Sales", "Cost"),
        }

    def test_intact_visuals_need_no_hand_patch(self):
        self.assertEqual(cp.missing_bindings(self.series_visual, self.req_series), set())
        self.assertEqual(cp.missing_bindings(self.multi_visual, self.req_multi), set())

    def test_dropped_series_and_second_measure_caught(self):
        v_ser = copy.deepcopy(self.series_visual)
        del v_ser["visual"]["query"]["queryState"]["Series"]
        v_mul = copy.deepcopy(self.multi_visual)
        v_mul["visual"]["query"]["queryState"]["Y"]["projections"].pop()
        self.assertEqual(cp.missing_bindings(v_ser, self.req_series), {("Series", "Column", "Sales", "Region")})
        self.assertEqual(cp.missing_bindings(v_mul, self.req_multi), {("Y", "Measure", "Sales", "Cost")})

    def test_mutated_field_property_caught_even_with_intact_query_ref(self):
        vis = copy.deepcopy(self.multi_visual)
        cost = vis["visual"]["query"]["queryState"]["Y"]["projections"][1]
        self.assertEqual(cost["queryRef"], "Sales.Cost")
        cost["field"]["Measure"]["Property"] = "Revenue"
        self.assertEqual(cp.missing_bindings(vis, self.req_multi), {("Y", "Measure", "Sales", "Cost")})

    def test_mutated_field_kind_or_entity_caught(self):
        vis = copy.deepcopy(self.multi_visual)
        cost = vis["visual"]["query"]["queryState"]["Y"]["projections"][1]
        cost["field"] = {"Column": cost["field"]["Measure"]}
        self.assertEqual(cp.missing_bindings(vis, self.req_multi), {("Y", "Measure", "Sales", "Cost")})

        vis2 = copy.deepcopy(self.series_visual)
        reg = vis2["visual"]["query"]["queryState"]["Series"]["projections"][0]
        reg["field"]["Column"]["Expression"]["SourceRef"]["Entity"] = "Other"
        self.assertEqual(cp.missing_bindings(vis2, self.req_series), {("Series", "Column", "Sales", "Region")})

    def test_inactive_projections_caught(self):
        v_ser = copy.deepcopy(self.series_visual)
        v_ser["visual"]["query"]["queryState"]["Series"]["projections"][0]["active"] = False
        v_mul = copy.deepcopy(self.multi_visual)
        v_mul["visual"]["query"]["queryState"]["Y"]["projections"][1]["active"] = False
        self.assertEqual(cp.missing_bindings(v_ser, self.req_series), {("Series", "Column", "Sales", "Region")})
        self.assertEqual(cp.missing_bindings(v_mul, self.req_multi), {("Y", "Measure", "Sales", "Cost")})

    def test_mutated_native_query_ref_caught(self):
        vis = copy.deepcopy(self.multi_visual)
        vis["visual"]["query"]["queryState"]["Y"]["projections"][1]["nativeQueryRef"] = "Revenue"
        self.assertEqual(cp.missing_bindings(vis, self.req_multi), {("Y", "Measure", "Sales", "Cost")})

    def test_non_bool_active_and_missing_field_rejected(self):
        v_ser = copy.deepcopy(self.series_visual)
        v_ser["visual"]["query"]["queryState"]["Series"]["projections"][0]["active"] = 0
        v_mul = copy.deepcopy(self.multi_visual)
        v_mul["visual"]["query"]["queryState"]["Y"]["projections"][1]["field"] = None
        self.assertEqual(cp.missing_bindings(v_ser, self.req_series), {("Series", "Column", "Sales", "Region")})
        self.assertEqual(cp.missing_bindings(v_mul, self.req_multi), {("Y", "Measure", "Sales", "Cost")})

    def test_check_pbir_main_runs_cleanly(self):
        cp.main()


class K14ResultsSemanticControls(unittest.TestCase):
    """K14: check_results refuses inverted verdicts, zero-planted/nonzero-repaired, cross-tool drift, and bogus defaults."""

    def test_real_matrix_and_docs_pass(self):
        matrix = cr.read(HERE / "results.csv")
        self.assertEqual(len(matrix), 162)
        cr.check_docs()

    def _expect_fail(self, mutate_fn):
        header, rows = _load_results()
        mutated = [list(r) for r in rows]
        mutate_fn(mutated)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "results.csv"
            _write_csv(p, header, mutated)
            with self.assertRaises((AssertionError, ValueError)):
                cr.read(p)

    def test_inverted_false_pass_verdicts_rejected(self):
        def mutate(rows):
            for r in rows:
                if r[2]:
                    r[3] = "MUTATED_DEFAULT"
                    r[4] = "mismatches planted=0 repaired=999 (FALSE PASS)"
        self._expect_fail(mutate)

    def test_zero_planted_rejected(self):
        def mutate(rows):
            for r in rows:
                if r[0] == "K10" and r[2]:
                    r[4] = "mismatches planted=0 repaired=0"
        self._expect_fail(mutate)

    def test_nonzero_repaired_rejected(self):
        def mutate(rows):
            for r in rows:
                if r[0] == "K10" and r[2]:
                    r[4] = "mismatches planted=1 repaired=1"
        self._expect_fail(mutate)

    def test_cross_tool_planted_disagreement_rejected(self):
        def mutate(rows):
            for r in rows:
                if r[0] == "K12" and r[1] == "dbt Core + DuckDB":
                    r[4] = "mismatches planted=1 repaired=0"
        self._expect_fail(mutate)

    def test_uniform_planted_count_change_rejected(self):
        """Codex K14: changing planted=2 to planted=1 for ALL three K12 tools together must fail."""
        def mutate_k12(rows):
            for r in rows:
                if r[0] == "K12" and r[2]:
                    r[4] = "mismatches planted=1 repaired=0"
        self._expect_fail(mutate_k12)

        def mutate_k10(rows):
            for r in rows:
                if r[0] == "K10" and r[2]:
                    r[4] = "mismatches planted=2 repaired=0"
        self._expect_fail(mutate_k10)

    def test_non_k07_default_rejection_or_unneeded_check_rejected(self):
        def mutate(rows):
            for r in rows:
                if r[0] == "K01" and r[1] == "Tableau Hyper API":
                    r[3] = "typed timestamp conversion rejected"
                    r[4] = "unneeded"
        self._expect_fail(mutate)

    def test_bogus_default_text_rejected(self):
        def mutate(rows):
            for r in rows:
                if r[0] == "K03" and r[1] == "dbt Core + DuckDB":
                    r[3] = "some other thing"
        self._expect_fail(mutate)

    def test_unrun_missing_reason_rejected(self):
        def mutate(rows):
            for r in rows:
                if r[0] == "K01" and r[1] == "Looker":
                    r[3] = "unrun"
        self._expect_fail(mutate)

    def test_half_batch_replays_validate_against_matrix(self):
        header, rows = _load_results()
        matrix = cr.read(HERE / "results.csv")
        for batch in ({f"K{i:02}" for i in range(1, 10)}, {f"K{i:02}" for i in range(10, 19)}):
            sub = [list(r[:-1]) + [""] for r in rows if r[0] in batch]
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / "replay.csv"
                _write_csv(p, header, sub)
                replay = cr.read(p)
                self.assertEqual(len(replay), 81)
                for k, v in replay.items():
                    self.assertEqual(matrix[k], v, k)


class K15K16DocsAndRubricControls(unittest.TestCase):
    """K15/K16: README matches catches.csv and results.csv; rubric symmetry and fixture caveats are documented."""

    def test_readme_drift_from_catches_csv_caught(self):
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        # Drift 1: alter Built in / If someone writes it count
        bad_count = readme.replace("| Built in | 1 | 1 | 1 | 1 | 1 | 1 | 1 |", "| Built in | 2 | 1 | 1 | 1 | 1 | 1 | 1 |", 1)
        self.assertNotEqual(bad_count, readme)
        with self.assertRaises(AssertionError):
            cr.check_docs(readme_text=bad_count)

        # Drift 2: alter the summary sentence ("For 7 of the 18")
        bad_sum = readme.replace("For 7 of the 18", "For 8 of the 18", 1)
        self.assertNotEqual(bad_sum, readme)
        with self.assertRaises(AssertionError):
            cr.check_docs(readme_text=bad_sum)

    def test_readme_k16_per_tool_falsifications_rejected(self):
        """Codex K16-A/B/C + Claude F2: every tool's derived count and paraphrases must be checked independently."""
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        # Derived counts come directly from results.csv rows
        matrix = cr.read(HERE / "results.csv")
        counts = cr.tool_default_counts(matrix)
        self.assertEqual(counts["Tableau Hyper API"], {"accepted": 17, "rejected": 1, "read_rejected": 0})
        self.assertEqual(counts["dbt Core + DuckDB"], {"accepted": 18, "rejected": 0, "read_rejected": 1})
        self.assertEqual(counts["Great Expectations"], {"accepted": 18, "rejected": 0, "read_rejected": 0})

        mutations = [
            # K16-A: Hyper accepted 17 -> 18
            ("Hyper API accepted 17", "Hyper API accepted 18"),
            # K16-A2: Hyper rejected 1 -> 0
            ("rejected 1 (K07) during timestamp conversion", "rejected 0 (K07) during timestamp conversion"),
            # K16-B: Great Expectations accepted 18 -> 17
            ("Great Expectations accepted 18 of the 18", "Great Expectations accepted 17 of the 18"),
            # K16-B2: Great Expectations accepted only 17
            ("Great Expectations accepted 18 of the 18", "Great Expectations accepted only 17 of the 18"),
            # K16-C: dbt created 18 -> 17
            ("dbt Core with DuckDB created 18 of the 18", "dbt Core with DuckDB created 17 of the 18"),
            # K16-C2: dbt created only 17
            ("dbt Core with DuckDB created 18 of the 18", "dbt Core with DuckDB created only 17 of the 18"),
            # K16-C3: dbt rejected on read 1 -> 0
            ("rejected 1 (K07) on read", "rejected 0 (K07) on read"),
            # Claude F2: paraphrase "all three tools accepted 17 of the 18"
            ("Tableau's Hyper API accepted 17 of the 18", "all three tools accepted 17 of the 18"),
        ]
        for old, new in mutations:
            mutated = readme.replace(old, new, 1)
            self.assertNotEqual(mutated, readme, f"target phrase missing in README.md: {old!r}")
            with self.assertRaises(AssertionError, msg=(old, new)):
                cr.check_docs(readme_text=mutated)

        # Paraphrase appended even while keeping valid tool sentences must also fail
        with self.assertRaises(AssertionError):
            cr.check_docs(readme_text=readme + "\nNote: all three tools accepted 17 of the 18.\n")

    def test_readme_names_both_batch_versions_and_checks_derpy_counts(self):
        """Codex versions + derpy/README.md fixture count lockstep."""
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        for ver in ("1.12.8", "1.9.8", "1.25.0", "1.5.11", "0.0.27579", "0.0.21200"):
            self.assertIn(ver, readme)
            bad = readme.replace(ver, "0.0.0", 1)
            with self.assertRaises(AssertionError, msg=ver):
                cr.check_docs(readme_text=bad)

        derpy_readme = (HERE / "derpy" / "README.md").read_text(encoding="utf-8")
        bad_k12 = derpy_readme.replace("| K12 | Expected and exported chart roles | 2 |",
                                       "| K12 | Expected and exported chart roles | 1 |", 1)
        self.assertNotEqual(bad_k12, derpy_readme)
        with self.assertRaises(AssertionError):
            cr.check_docs(derpy_readme_text=bad_k12)

        bad_total = derpy_readme.replace("13 mismatched rows", "12 mismatched rows", 1)
        self.assertNotEqual(bad_total, derpy_readme)
        with self.assertRaises(AssertionError):
            cr.check_docs(derpy_readme_text=bad_total)

    def test_k07_built_in_vs_replay_and_k16_k18_rubric_notes_present(self):
        """Claude F2b + F3: catches.csv notes explain K07 replay vs typed warehouse and K16/K18 rubric scope."""
        with (HERE / "catches.csv").open(encoding="utf-8", newline="") as f:
            by_id = {r["id"]: r for r in csv.DictReader(f)}
        self.assertIn("replay", by_id["K07"]["notes"].lower())
        self.assertIn("bi tools", by_id["K16"]["notes"].lower())
        self.assertIn("looker", by_id["K18"]["notes"].lower())
        self.assertIn("power bi", by_id["K18"]["notes"].lower())

    def test_looker_and_powerbi_rubric_symmetry_on_k01_k06(self):
        with (HERE / "catches.csv").open(encoding="utf-8", newline="") as f:
            by_id = {r["id"]: r for r in csv.DictReader(f)}
        for cid in ("K01", "K02", "K03", "K04", "K05", "K06"):
            self.assertEqual(by_id[cid]["looker"], "c", cid)
            self.assertEqual(by_id[cid]["powerbi"], "c", cid)
        with (HERE / "tools.csv").open(encoding="utf-8", newline="") as f:
            tools = {r["id"]: r for r in csv.DictReader(f)}
        self.assertIn("param-model-test", tools["looker"]["sources"])
        self.assertIn("Power Query", tools["powerbi"]["features_weighed"])

    def test_replay_documents_fixture_caveats(self):
        replay = (HERE / "REPLAY.md").read_text(encoding="utf-8")
        self.assertIn("'1'='1.0'", replay)
        self.assertIn("casefold", replay.lower())
        self.assertIn("median", replay.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
