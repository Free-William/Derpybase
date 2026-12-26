# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for std-Q3: every process document has rows that reproduce it, checked equal in CI.

Stdlib only.
Run: python modules/process-log/test_process_docs.py -v
"""
import copy
import csv
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process as pl  # noqa: E402
import process_docs as pd  # noqa: E402


class TestProcessDocsRegistry(unittest.TestCase):
    def test_committed_registry_and_stops_are_valid(self):
        doc_rows, stop_rows = pd.load_registry()
        self.assertGreaterEqual(len(doc_rows), 25)
        self.assertEqual(pd.validate_registry(doc_rows=doc_rows, stop_rows=stop_rows), [])
        checked = [r for r in doc_rows if r["status"] == "checked_equal"]
        stops = [r for r in doc_rows if r["status"] == "stop"]
        self.assertEqual(len(checked), 25)
        self.assertEqual(len(stops), len(stop_rows))
        # Every verifier in VERIFIERS must be exercised by at least one committed row
        used_verifiers = {r["verifier"] for r in checked}
        self.assertEqual(used_verifiers, set(pd.VERIFIERS))

    def test_all_checked_equal_docs_match_rows_byte_for_byte(self):
        errs = pd.check_all()
        self.assertEqual(errs, [], "Process doc drift detected: %r" % (errs,))

    def test_process_py_check_runs_C10_and_passes(self):
        results = {cid: (ok, detail) for cid, ok, _says, detail in pl.run_checks()}
        self.assertIn("C10", results)
        self.assertTrue(results["C10"][0], results["C10"][1])


class TestProcessDocsDriftDetection(unittest.TestCase):
    def test_every_verifier_family_catches_one_byte_drift_and_missing_file(self):
        doc_rows, stop_rows = pd.load_registry()
        # Pick one representative row per verifier family (plus all 4 doc_rows installer docs)
        targets = []
        seen_verifiers = set()
        for r in doc_rows:
            if r["status"] != "checked_equal":
                continue
            if r["verifier"] == "doc_rows" or r["verifier"] not in seen_verifiers:
                targets.append(r)
                seen_verifiers.add(r["verifier"])
        self.assertEqual(seen_verifiers, set(pd.VERIFIERS))

        for r in targets:
            rel = r["path"]
            full = os.path.join(pd.REPO, *rel.split("/"))
            with open(full, encoding="utf-8", newline="") as fh:
                orig = fh.read()
            single = [r]

            with self.subTest(doc=r["id"], verifier=r["verifier"], case="mutated_byte"):
                drifted = orig + " "
                errs = pd.check_all(doc_rows=single, stop_rows=[], overrides={rel: drifted})
                self.assertTrue(any(r["id"] in e and rel in e and "drifted" in e for e in errs), errs)

            with self.subTest(doc=r["id"], verifier=r["verifier"], case="stripped_newline"):
                drifted = orig.rstrip("\n")
                errs = pd.check_all(doc_rows=single, stop_rows=[], overrides={rel: drifted})
                self.assertTrue(any(r["id"] in e and rel in e and "drifted" in e for e in errs), errs)

            with self.subTest(doc=r["id"], verifier=r["verifier"], case="missing_file"):
                errs = pd.check_all(doc_rows=single, stop_rows=[], overrides={rel: None})
                self.assertTrue(any(r["id"] in e and rel in e and "missing" in e for e in errs), errs)

        # Also verify full-registry check catches drift on a newly-wired doc (DERPY.md) and a doc_rows doc (FOR-CHATGPT.md)
        errs = pd.check_all(
            doc_rows=doc_rows,
            stop_rows=stop_rows,
            overrides={
                "modules/handover/DERPY.md": "stale",
                "installer/FOR-CHATGPT.md": "stale",
            },
        )
        self.assertTrue(any("PD06" in e and "DERPY.md" in e for e in errs), errs)
        self.assertTrue(any("PD22" in e and "FOR-CHATGPT.md" in e for e in errs), errs)

    def test_registry_validation_fails_closed_on_bad_entries(self):
        doc_rows, stop_rows = pd.load_registry()

        # 1. Undocumented stop
        missing_stop = stop_rows[:-1]
        errs = pd.validate_registry(doc_rows=doc_rows, stop_rows=missing_stop)
        self.assertTrue(any("undocumented stop" in e for e in errs), errs)

        # 2. Orphan stop row
        orphan_stop = copy.deepcopy(stop_rows) + [{
            "id": "PD99", "path": "AGENTS.md", "category": "x",
            "why_not_rows_yet": "y", "partial_checks": "z", "next_step": "n",
        }]
        errs = pd.validate_registry(doc_rows=doc_rows, stop_rows=orphan_stop)
        self.assertTrue(any("orphan stop row" in e for e in errs), errs)

        # 3. Unknown verifier on checked_equal
        bad_ver = copy.deepcopy(doc_rows)
        bad_ver[0]["verifier"] = "nonexistent_verifier"
        errs = pd.validate_registry(doc_rows=bad_ver, stop_rows=stop_rows)
        self.assertTrue(any("unknown verifier" in e for e in errs), errs)

        # 4. Stop row declaring a verifier
        stop_with_ver = copy.deepcopy(doc_rows)
        for r in stop_with_ver:
            if r["status"] == "stop":
                r["verifier"] = "doc_rows"
                break
        errs = pd.validate_registry(doc_rows=stop_with_ver, stop_rows=stop_rows)
        self.assertTrue(any("must not declare verifier" in e for e in errs), errs)

        # 5. Unsafe path traversal
        traversal = copy.deepcopy(doc_rows)
        traversal[0]["path"] = "../outside.md"
        errs = pd.validate_registry(doc_rows=traversal, stop_rows=stop_rows)
        self.assertTrue(any("unsafe path" in e for e in errs), errs)

        # 6. Missing rows_source file
        missing_src = copy.deepcopy(doc_rows)
        missing_src[0]["rows_source"] = "modules/process-log/rows/does-not-exist.csv"
        errs = pd.validate_registry(doc_rows=missing_src, stop_rows=stop_rows)
        self.assertTrue(any("rows_source missing" in e for e in errs), errs)

        # 7. Duplicate id
        dup_id = copy.deepcopy(doc_rows)
        dup_id[1]["id"] = dup_id[0]["id"]
        errs = pd.validate_registry(doc_rows=dup_id, stop_rows=stop_rows)
        self.assertTrue(any("duplicate id" in e for e in errs), errs)


class TestDocRowsRenderer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def _write_csv(self, name, rows, header=None):
        p = os.path.join(self.tmp, name)
        with open(p, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(pd.DOC_ROWS_HEADER if header is None else header)
            w.writerows(rows)
        return p

    def test_doc_rows_round_trips_all_four_installer_docs(self):
        pairs = [
            ("installer/rows/for-chatgpt.csv", "installer/FOR-CHATGPT.md"),
            ("installer/rows/box-doctor-doc.csv", "installer/BOX-DOCTOR.md"),
            ("installer/rows/digest-doc.csv", "installer/DIGEST.md"),
            ("installer/rows/seal-doc.csv", "installer/SEAL.md"),
        ]
        for csv_rel, md_rel in pairs:
            with self.subTest(md=md_rel):
                rendered = pd.render_doc_rows(os.path.join(pd.REPO, *csv_rel.split("/")))
                with open(os.path.join(pd.REPO, *md_rel.split("/")), encoding="utf-8", newline="") as fh:
                    disk = fh.read()
                self.assertEqual(rendered, disk)

    def test_doc_rows_mutated_row_fails_byte_equality(self):
        src = os.path.join(pd.REPO, "installer", "rows", "for-chatgpt.csv")
        rows = pd._read_csv(src, expected_header=pd.DOC_ROWS_HEADER)
        mutated_path = self._write_csv(
            "mutated.csv",
            [[r["seq"], r["kind"], r["meta"], r["text"].replace("owner's call", "bot's call")] for r in rows],
        )
        with open(os.path.join(pd.REPO, "installer", "FOR-CHATGPT.md"), encoding="utf-8", newline="") as fh:
            disk = fh.read()
        self.assertNotEqual(pd.render_doc_rows(mutated_path), disk)

    def test_doc_rows_fails_closed_on_malformed_csv(self):
        # Empty CSV
        p_empty = self._write_csv("empty.csv", [])
        with self.assertRaises(ValueError):
            pd.render_doc_rows(p_empty)

        # Wrong header
        p_hdr = self._write_csv("hdr.csv", [[1, "title", "", "Hi"]], header=["n", "kind", "meta", "text"])
        with self.assertRaises(ValueError):
            pd.render_doc_rows(p_hdr)

        # Gap in seq
        p_gap = self._write_csv("gap.csv", [[1, "title", "", "Hi"], [3, "paragraph", "", "Body"]])
        with self.assertRaises(ValueError):
            pd.render_doc_rows(p_gap)

        # Unknown kind
        p_kind = self._write_csv("kind.csv", [[1, "marquee", "", "Hi"]])
        with self.assertRaises(ValueError):
            pd.render_doc_rows(p_kind)

        # Blank text
        p_blank = self._write_csv("blank.csv", [[1, "paragraph", "", "   "]])
        with self.assertRaises(ValueError):
            pd.render_doc_rows(p_blank)

        # Non-sequential step numbering
        p_step = self._write_csv("step.csv", [[1, "step", "2", "Wrong start"]])
        with self.assertRaises(ValueError):
            pd.render_doc_rows(p_step)

        # Multiline heading
        p_head = self._write_csv("head.csv", [[1, "title", "", "Line1\nLine2"]])
        with self.assertRaises(ValueError):
            pd.render_doc_rows(p_head)

        # Triple backticks inside code block
        p_code = self._write_csv("code.csv", [[1, "code", "bash", "echo ```oops```"]])
        with self.assertRaises(ValueError):
            pd.render_doc_rows(p_code)


class TestProcessDocsWorkflowTriggers(unittest.TestCase):
    def _read_workflow(self, name="process-log.yml"):
        with open(os.path.join(pd.WORKFLOWS_DIR, name), encoding="utf-8", newline="") as fh:
            return fh.read()

    def test_all_registered_targets_and_sources_trigger_ci_on_pr_and_push(self):
        doc_rows, _ = pd.load_registry()
        errs = pd.check_ci_triggers(doc_rows=doc_rows)
        self.assertEqual(errs, [], "CI workflow trigger gaps: %r" % (errs,))

    def test_decision_trail_readme_triggers_process_log_on_pr_and_push(self):
        events = pd.parse_workflow_triggers(self._read_workflow("process-log.yml"))
        for ev in ("pull_request", "push"):
            self.assertIn(ev, events)
            self.assertTrue(
                pd.match_github_paths("team/decision-trail/README.md", events[ev]["paths"]),
                "process-log.yml on.%s.paths must match team/decision-trail/README.md" % ev,
            )

    def test_missing_decision_trail_in_pr_or_push_trigger_fails_closed(self):
        doc_rows, stop_rows = pd.load_registry()
        wf_text = self._read_workflow("process-log.yml")
        needle = '      - "team/decision-trail/README.md"\n'
        self.assertEqual(wf_text.count(needle), 2)

        # Drop from pull_request only
        no_pr = wf_text.replace(needle, "", 1)
        errs_pr = pd.check_ci_triggers(doc_rows=doc_rows, workflow_overrides={"process-log.yml": no_pr})
        self.assertTrue(any("PD21" in e and "on.pull_request.paths" in e and "team/decision-trail/README.md" in e for e in errs_pr), errs_pr)

        # Drop from push only
        first_idx = wf_text.index(needle)
        second_idx = wf_text.index(needle, first_idx + len(needle))
        no_push = wf_text[:second_idx] + wf_text[second_idx + len(needle):]
        errs_push = pd.check_ci_triggers(doc_rows=doc_rows, workflow_overrides={"process-log.yml": no_push})
        self.assertTrue(any("PD21" in e and "on.push.paths" in e and "team/decision-trail/README.md" in e for e in errs_push), errs_push)

        # check_all also fails closed when trigger is missing
        errs_all = pd.check_all(doc_rows=doc_rows, stop_rows=stop_rows, workflow_overrides={"process-log.yml": no_pr})
        self.assertTrue(any("PD21" in e and "on.pull_request.paths" in e for e in errs_all), errs_all)

    def test_trigger_checks_catch_negation_single_star_missing_source_and_wrong_workflow(self):
        doc_rows, _ = pd.load_registry()
        wf_text = self._read_workflow("process-log.yml")

        # 1. Negated path exclusion
        negated = wf_text.replace(
            '      - "team/decision-trail/README.md"\n',
            '      - "team/decision-trail/README.md"\n      - "!team/decision-trail/README.md"\n',
            1,
        )
        errs = pd.check_ci_triggers(doc_rows=doc_rows, workflow_overrides={"process-log.yml": negated})
        self.assertTrue(any("PD21" in e and "on.pull_request.paths" in e for e in errs), errs)

        # 2. Single `*` does not cross `/` (team/coordination/* misses team/coordination/views/duties.md)
        single_star = wf_text.replace('      - "team/coordination/**"\n', '      - "team/coordination/*"\n', 1)
        errs = pd.check_ci_triggers(doc_rows=doc_rows, workflow_overrides={"process-log.yml": single_star})
        self.assertTrue(any("PD09" in e and "team/coordination/views/duties.md" in e for e in errs), errs)

        # 3. Missing rows_source (drop team/project/batches/**)
        no_batches = wf_text.replace('      - "team/project/batches/**"\n', "", 1)
        errs = pd.check_ci_triggers(doc_rows=doc_rows, workflow_overrides={"process-log.yml": no_batches})
        self.assertTrue(any("PD21" in e and "rows_source" in e and "team/project/batches" in e for e in errs), errs)

        # 4. Declaring kernel.yml on PD21 fails because kernel.yml does not watch team/decision-trail/README.md
        bad_wf = copy.deepcopy(doc_rows)
        for r in bad_wf:
            if r["id"] == "PD21":
                r["ci_workflow"] = "kernel.yml|process-log.yml"
        errs = pd.check_ci_triggers(doc_rows=bad_wf)
        self.assertTrue(any("PD21" in e and "kernel.yml" in e and "team/decision-trail/README.md" in e for e in errs), errs)

        # 5. Dropping process-log.yml from a checked_equal row fails closed
        no_central = copy.deepcopy(doc_rows)
        for r in no_central:
            if r["id"] == "PD07":
                r["ci_workflow"] = "get-derpy.yml"
        errs = pd.check_ci_triggers(doc_rows=no_central)
        self.assertTrue(any("PD07" in e and "must include process-log.yml" in e for e in errs), errs)

        # 6. Push branch filter excluding master fails closed
        wrong_branch = wf_text.replace("branches: [master]", "branches: [release]")
        errs = pd.check_ci_triggers(doc_rows=doc_rows, workflow_overrides={"process-log.yml": wrong_branch})
        self.assertTrue(any("excludes master" in e for e in errs), errs)

        # 7. paths-ignore excluding a registered target fails closed
        ignored = wf_text.replace(
            '  workflow_dispatch:',
            '    paths-ignore:\n      - "team/decision-trail/**"\n  workflow_dispatch:',
        )
        errs = pd.check_ci_triggers(doc_rows=doc_rows, workflow_overrides={"process-log.yml": ignored})
        self.assertTrue(any("PD21" in e and "paths-ignore" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
