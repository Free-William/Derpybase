# SPDX-License-Identifier: Apache-2.0
"""Failing-first tests for W11: history.py gather as rows (T11)."""
import csv
import itertools
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
HISTORY_DIR = os.path.join(REPO, "modules", "history")
sys.path.insert(0, HERE)
sys.path.insert(0, HISTORY_DIR)

import determinism as D  # noqa: E402
import history as H  # noqa: E402


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _git(repo, *args, env_extra=None):
    env = dict(os.environ)
    env.update(
        GIT_AUTHOR_NAME="Test Author",
        GIT_AUTHOR_EMAIL="test@example.invalid",
        GIT_COMMITTER_NAME="Test Author",
        GIT_COMMITTER_EMAIL="test@example.invalid",
    )
    if env_extra:
        env.update(env_extra)
    r = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, env=env, check=True)
    return r.stdout


class TestW11HistoryGather(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="w11_gather_")
        self.bus_md = os.path.join(self.tmp, "BUS.md")
        _write(
            self.bus_md,
            "# The bus, newest first\n\n"
            "- 2026-12-25 00:05  beast: next day item should be excluded\n"
            "- 2026-12-24 23:43  agent-a on derpy: published: W08 PR 1125\n"
            "  continuation line for W08 details\n"
            "- 2026-12-24 21:29  cloud: posted W11 pool item\n"
            "- 2026-12-23 19:00  agent-b on beast: yesterday item excluded\n",
        )

        self.prs_csv = os.path.join(self.tmp, "prs.csv")
        _write(
            self.prs_csv,
            "pr,title,opened,merged,closed,branch,thread,tests_cited,breaks_caught,breaks_planted,ci_passed,ci_failed,reviews,commits_after_review\n"
            "1088,W15 property rows,2026-12-24T10:00:00Z,2026-12-24T21:10:00Z,2026-12-24T21:10:00Z,w15,,15,18,18,4,0,2,1\n"
            "1089,W18 box doctor,2026-12-24T11:00:00Z,2026-12-24T21:20:00Z,2026-12-24T21:20:00Z,w18,,12,0,0,4,0,2,1\n"
            "1090,Open draft PR,2026-12-24T12:00:00Z,,,open-draft,,5,0,0,2,0,0,0\n"
            "1080,Yesterday merge,2026-12-23T08:00:00Z,2026-12-23T18:00:00Z,2026-12-23T18:00:00Z,old,,10,0,0,4,0,1,0\n",
        )

        self.prs_json = os.path.join(self.tmp, "prs.json")
        _write(
            self.prs_json,
            json.dumps([
                {"number": 1088, "title": "W15 property rows", "merged_at": "2026-12-24T21:10:00Z", "head": {"ref": "w15"}},
                {"number": 1091, "title": "Unmerged PR", "merged_at": None, "head": {"ref": "open"}},
                {"number": 1092, "title": "Next day merge", "merged_at": "2026-12-25T00:01:00Z", "head": {"ref": "next"}},
            ]),
        )

        self.changes_csv = os.path.join(self.tmp, "changes.csv")
        _write(
            self.changes_csv,
            "n,date,rule,change,affects,source,checks\n"
            "1,2026-12-22,P01,Initial rule,all,seed,C01\n"
            "2,2026-12-23,P02,Second rule,all,seed,C01\n"
            "3,2026-12-23,P03,Third rule,all,seed,C01\n"
            "4,2026-12-24,P65,First Dec 24 rule,all,seed,C01\n"
            "5,2026-12-24,P66,Second Dec 24 rule,all,seed,C01\n"
            "6,2026-12-25,P67,Future Dec 25 rule,all,seed,C01\n",
        )

        self.status_dir = os.path.join(self.tmp, "team")
        _write(os.path.join(self.status_dir, "status-alpha.md"), "# alpha\n- observed-at: 2026-12-24T22:00:00Z\n- process-seen: 5\n")
        _write(os.path.join(self.status_dir, "status-beta.md"), "# beta\n- observed-at: 2026-12-24T21:00:00Z\n- process-seen: 3\n")
        _write(os.path.join(self.status_dir, "status-gamma.md"), "# gamma\n- observed-at: 2026-12-24T20:00:00Z\nno seen line yet\n")

        self.git_repo = os.path.join(self.tmp, "repo")
        os.makedirs(self.git_repo)
        _git(self.git_repo, "init")
        _write(os.path.join(self.git_repo, "f.txt"), "1\n")
        _git(self.git_repo, "add", "f.txt")
        _git(
            self.git_repo,
            "commit",
            "-m",
            "Yesterday commit",
            env_extra={"GIT_AUTHOR_DATE": "2026-12-23T23:59:59Z", "GIT_COMMITTER_DATE": "2026-12-23T23:59:59Z"},
        )
        _write(os.path.join(self.git_repo, "f.txt"), "2\n")
        _git(self.git_repo, "add", "f.txt")
        _git(
            self.git_repo,
            "commit",
            "-m",
            "Target day UTC commit",
            env_extra={"GIT_AUTHOR_DATE": "2026-12-24T14:30:00Z", "GIT_COMMITTER_DATE": "2026-12-24T14:30:00Z"},
        )
        _write(os.path.join(self.git_repo, "f.txt"), "3\n")
        _git(self.git_repo, "add", "f.txt")
        # 2026-12-24T20:00:00-05:00 == 2026-12-25T01:00:00Z -> must NOT land on 2026-12-24 UTC!
        _git(
            self.git_repo,
            "commit",
            "-m",
            "Offset next-day UTC commit",
            env_extra={"GIT_AUTHOR_DATE": "2026-12-24T20:00:00-05:00", "GIT_COMMITTER_DATE": "2026-12-24T20:00:00-05:00"},
        )

    def tearDown(self):
        def _rm_ro(func, path, _exc):
            os.chmod(path, stat.S_IWRITE)
            func(path)
        if sys.version_info >= (3, 12):
            shutil.rmtree(self.tmp, onexc=_rm_ro)
        else:
            shutil.rmtree(self.tmp, onerror=_rm_ro)

    def test_w11_gather_rows_config_exists_and_valid(self):
        cfg_path = os.path.join(HERE, "rows", "w11_gather.csv")
        self.assertTrue(os.path.isfile(cfg_path), "missing modules/determinism/rows/w11_gather.csv")
        with open(cfg_path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        sources = {r["source"] for r in rows}
        self.assertTrue({"bus", "prs", "commits", "process", "behind", "narrative"}.issubset(sources))
        narr = next(r for r in rows if r["source"] == "narrative")
        self.assertEqual(int(narr["limit"]), 3)

    def test_gather_collects_all_five_sources_for_day(self):
        rows = H.gather_day(
            "2026-12-24",
            bus=self.bus_md,
            prs=self.prs_csv,
            repo=self.git_repo,
            process_changes=self.changes_csv,
            status_dir=self.status_dir,
        )
        by_kind = {}
        for r in rows:
            by_kind.setdefault(r["kind"], []).append(r)

        # Bus: 2 entries on 2026-12-24, continuation preserved, Dec 23/25 excluded.
        self.assertEqual(len(by_kind["bus"]), 2)
        self.assertTrue(any("continuation line for W08 details" in r["summary"] + " " + r["detail"] for r in by_kind["bus"]))

        # Merged PRs: 1088 and 1089 only (not open 1090, not Dec 23 1080).
        self.assertEqual([r["ref"] for r in by_kind["pr_merged"]], ["pr:1088", "pr:1089"])

        # Commits: only exact UTC 2026-12-24 commit (timezone-shifted Dec 25 UTC excluded).
        self.assertEqual(len(by_kind["commit"]), 1)
        self.assertEqual(by_kind["commit"][0]["summary"], "Target day UTC commit")
        self.assertTrue(by_kind["commit"][0]["at"].startswith("2026-12-24T"))

        # Process: tip as of 2026-12-24 is #5 (not #6 from Dec 25), plus 2 changes on Dec 24.
        self.assertEqual(len(by_kind["process_tip"]), 1)
        self.assertEqual(by_kind["process_tip"][0]["ref"], "process:#5")
        self.assertEqual([r["ref"] for r in by_kind["process_change"]], ["process:#4", "process:#5"])

        # Status: evaluated against tip #5; every signer emitted with explicit state & observed_at (including current alpha).
        self.assertEqual(len(by_kind["behind_summary"]), 1)
        self.assertIn("#5", by_kind["behind_summary"][0]["summary"])
        by_signer = {r["ref"]: r for r in by_kind["status"]}
        self.assertEqual(set(by_signer.keys()), {"status:alpha", "status:beta", "status:gamma"})
        self.assertEqual(by_signer["status:alpha"]["state"], "current")
        self.assertEqual(by_signer["status:alpha"]["observed_at"], "2026-12-24T22:00:00Z")
        self.assertEqual(by_signer["status:beta"]["state"], "behind")
        self.assertEqual(by_signer["status:beta"]["observed_at"], "2026-12-24T21:00:00Z")
        self.assertEqual(by_signer["status:gamma"]["state"], "unsigned")
        self.assertEqual(by_signer["status:gamma"]["observed_at"], "2026-12-24T20:00:00Z")

    def test_undated_status_is_unknown_and_later_signing_leaves_historical_report_unchanged(self):
        # Exact Codex-derpy repro: undated status-ana.md must report unknown regardless of live edits.
        mini_changes = os.path.join(self.tmp, "mini_changes.csv")
        _write(mini_changes, "n,date,rule,change\n1,2026-12-23,A,one\n2,2026-12-24,B,two\n")
        ana_dir = os.path.join(self.tmp, "ana_team")
        ana_file = os.path.join(ana_dir, "status-ana.md")
        _write(ana_file, "# ana\n- process-seen: 1\n")
        r1 = H.gather_day("2026-12-24", process_changes=mini_changes, status_dir=ana_dir)
        _write(ana_file, "# ana\n- process-seen: 2\n")
        r2 = H.gather_day("2026-12-24", process_changes=mini_changes, status_dir=ana_dir)
        self.assertEqual(r1, r2)
        ana_rows = [r for r in r1 if r["kind"] == "status"]
        self.assertEqual(len(ana_rows), 1)
        self.assertEqual(ana_rows[0]["ref"], "status:ana")
        self.assertEqual(ana_rows[0]["state"], "unknown")
        self.assertEqual(ana_rows[0]["observed_at"], "")
        summary_row = next(r for r in r1 if r["kind"] == "behind_summary")
        self.assertIn("unknown", summary_row["summary"])

        # Archived dated observations: adding a Dec 25 signing leaves the Dec 24 report byte-for-byte unchanged,
        # and current signers remain visible by name.
        obs_csv = os.path.join(self.tmp, "status_obs.csv")
        _write(
            obs_csv,
            "who,observed_at,seen\n"
            "alpha,2026-12-24T22:00:00Z,2\n"
            "ana,2026-12-24T21:00:00Z,1\n",
        )
        day24_before = H.render_gather_csv(H.gather_day("2026-12-24", process_changes=mini_changes, status_observations=obs_csv))
        _write(
            obs_csv,
            "who,observed_at,seen\n"
            "alpha,2026-12-24T22:00:00Z,2\n"
            "ana,2026-12-24T21:00:00Z,1\n"
            "ana,2026-12-25T09:00:00Z,2\n",
        )
        day24_after = H.render_gather_csv(H.gather_day("2026-12-24", process_changes=mini_changes, status_observations=obs_csv))
        self.assertEqual(day24_before, day24_after)
        rows24 = H.gather_day("2026-12-24", process_changes=mini_changes, status_observations=obs_csv)
        by_ref = {r["ref"]: r for r in rows24 if r["kind"] == "status"}
        self.assertEqual(by_ref["status:alpha"]["state"], "current")
        self.assertEqual(by_ref["status:ana"]["state"], "behind")
        self.assertEqual(by_ref["status:ana"]["observed_at"], "2026-12-24T21:00:00Z")

        # Renaming current signer alpha -> delta visibly changes the emitted status rows.
        _write(
            obs_csv,
            "who,observed_at,seen\n"
            "delta,2026-12-24T22:00:00Z,2\n"
            "ana,2026-12-24T21:00:00Z,1\n",
        )
        rows24_renamed = H.gather_day("2026-12-24", process_changes=mini_changes, status_observations=obs_csv)
        self.assertIn("status:delta", {r["ref"] for r in rows24_renamed if r["kind"] == "status"})
        self.assertNotIn("status:alpha", {r["ref"] for r in rows24_renamed if r["kind"] == "status"})

    def test_gather_supports_json_pr_input(self):
        rows = H.gather_day("2026-12-24", prs=self.prs_json, process_changes=self.changes_csv)
        merged = [r for r in rows if r["kind"] == "pr_merged"]
        self.assertEqual([r["ref"] for r in merged], ["pr:1088"])

    def test_gather_rejects_invalid_calendar_date(self):
        for bad in ("2026-02-30", "2026-13-01", "not-a-date", ""):
            with self.assertRaises(H.Refused):
                H.gather_day(bad, bus=self.bus_md)

    def test_narrative_validation_enforces_three_sentence_edge(self):
        ok_three = (
            "Two pull requests merged on 2026-12-24, including PR #1088 at v0.3.4 accuracy 0.9861. "
            "Process log advanced to #5 with two new rules. "
            "One agent is behind and one is unsigned."
        )
        self.assertEqual(H.check_narrative(ok_three), [])

        too_many = "First sentence. Second sentence. Third sentence. Fourth sentence."
        errs = H.check_narrative(too_many)
        self.assertTrue(errs, "4 sentences must be rejected")

        self.assertTrue(H.check_narrative(""), "empty narrative must be rejected when checked")
        self.assertTrue(H.check_narrative("# Heading\nOne sentence."), "heading smuggling must be rejected")

    def test_render_gathered_markdown_without_narrative_leaves_slot(self):
        rows = H.gather_day(
            "2026-12-24",
            bus=self.bus_md,
            prs=self.prs_csv,
            repo=self.git_repo,
            process_changes=self.changes_csv,
            status_dir=self.status_dir,
        )
        md1 = H.render_gather_md("2026-12-24", rows)
        md2 = H.render_gather_md("2026-12-24", rows)
        self.assertEqual(md1, md2)
        self.assertIn("<!-- narrative:start (max 3 sentences) -->", md1)
        self.assertIn("pr:1088", md1)
        self.assertIn("process:#5", md1)

    def test_public_screen_filters_names_and_screened_terms(self):
        leaky_bus = os.path.join(self.tmp, "LEAKY_BUS.md")
        _write(
            leaky_bus,
            "- 2026-12-24 10:00  codex on derpy: checked salary bands and cold audit notes\n"
            "- 2026-12-24 11:00  agent-a: Claude reviewed PR 1088\n"
            "- 2026-12-24 12:00  system: Neutral test suite passed 42 checks\n",
        )
        rows = H.gather_day("2026-12-24", bus=leaky_bus, process_changes=self.changes_csv, public=True)
        bus_rows = [r for r in rows if r["kind"] == "bus"]
        self.assertEqual(len(bus_rows), 1)
        self.assertIn("Neutral test suite passed 42 checks", bus_rows[0]["summary"])
        self.assertTrue(H.check_narrative("Claude merged PR 1088.", public=True))
        self.assertTrue(H.check_narrative("Updated salary bands.", public=True))

    def test_cli_gather_writes_lf_csv_and_md_and_enforces_narrative(self):
        out_csv = os.path.join(self.tmp, "out", "2026-12-24.csv")
        out_md = os.path.join(self.tmp, "out", "2026-12-24.md")
        cmd = [
            sys.executable,
            os.path.join(HISTORY_DIR, "history.py"),
            "gather",
            "--date", "2026-12-24",
            "--bus", self.bus_md,
            "--prs", self.prs_csv,
            "--repo", self.git_repo,
            "--process-changes", self.changes_csv,
            "--status-dir", self.status_dir,
            "--narrative", "Two PRs merged. Process reached #5. Two status files need attention.",
            "--out-csv", out_csv,
            "--out-md", out_md,
        ]
        r = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        with open(out_csv, "rb") as fh:
            raw_csv = fh.read()
        with open(out_md, "rb") as fh:
            raw_md = fh.read()
        self.assertNotIn(b"\r\n", raw_csv)
        self.assertNotIn(b"\r\n", raw_md)
        self.assertIn(b"Two PRs merged.", raw_md)

        bad_cmd = cmd[:-4] + ["--narrative", "One. Two. Three. Four.", "--out-csv", out_csv, "--out-md", out_md]
        r_bad = subprocess.run(bad_cmd, cwd=REPO, capture_output=True, text=True)
        self.assertNotEqual(r_bad.returncode, 0)

    def test_gather_refuses_missing_explicit_paths(self):
        with self.assertRaises(H.Refused):
            H.gather_day("2026-12-24", bus=os.path.join(self.tmp, "missing-bus.md"))
        with self.assertRaises(H.Refused):
            H.gather_day("2026-12-24", prs=os.path.join(self.tmp, "missing-prs.csv"))
        with self.assertRaises(H.Refused):
            H.gather_day("2026-12-24", status_dir=os.path.join(self.tmp, "missing-team"))
        self.assertTrue(H.check_narrative("1. Numbered list item."))

    def test_bus_same_minute_preserves_source_order_and_flags_ties(self):
        # B35 regression (2026-12-25-b35-bus-order-codex-derpy.md):
        # 1) All 24 permutations of 4 same-minute updates in a newest-first BUS.md must preserve
        #    oldest-first source order without alphabetical scrambling, retain source_ordinal and
        #    source_direction, and mark time_tie='yes'.
        subjects = ("start", "pause", "resume", "finish")
        bus_tied = os.path.join(self.tmp, "BUS_TIED.md")
        for order in itertools.permutations(subjects):
            lines = [f"- 2026-12-24 12:00  agent-a on derpy: {s}\n" for s in order]
            _write(bus_tied, "# The bus, newest first\n\n" + "".join(reversed(lines)))
            rows = H.gather_day("2026-12-24", bus=bus_tied)
            self.assertEqual([r["summary"] for r in rows], list(order))
            self.assertEqual([r["source_ordinal"] for r in rows], ["4", "3", "2", "1"])
            self.assertTrue(all(r["source_direction"] == "newest_first" for r in rows))
            self.assertTrue(all(r["time_tie"] == "yes" for r in rows))

        # 2) Reversing two tied messages in oldest-first and unknown-direction files keeps both
        #    candidates visible, updates source_ordinal/order, and marks time_tie='yes' (while a
        #    distinct-minute message in the same file has time_tie='no').
        bus_oldest = os.path.join(self.tmp, "BUS_OLDEST.md")
        _write(
            bus_oldest,
            "# The bus, oldest first\n\n"
            "- 2026-12-24 12:00  agent-a: zebra\n"
            "- 2026-12-24 12:00  agent-a: alpha\n"
            "- 2026-12-24 12:05  agent-a: solo\n",
        )
        rows_ab = H.gather_day("2026-12-24", bus=bus_oldest)
        self.assertEqual([r["summary"] for r in rows_ab], ["zebra", "alpha", "solo"])
        self.assertEqual([r["source_ordinal"] for r in rows_ab], ["1", "2", "3"])
        self.assertEqual([r["source_direction"] for r in rows_ab], ["oldest_first"] * 3)
        self.assertEqual([r["time_tie"] for r in rows_ab], ["yes", "yes", "no"])

        _write(
            bus_oldest,
            "# The bus, oldest first\n\n"
            "- 2026-12-24 12:00  agent-a: alpha\n"
            "- 2026-12-24 12:00  agent-a: zebra\n"
            "- 2026-12-24 12:05  agent-a: solo\n",
        )
        rows_ba = H.gather_day("2026-12-24", bus=bus_oldest)
        self.assertEqual([r["summary"] for r in rows_ba], ["alpha", "zebra", "solo"])
        self.assertNotEqual(rows_ab, rows_ba)

        # 3) Without a direction header, source_direction is 'unknown', file order is still
        #    preserved via source_ordinal, and both tied candidates carry time_tie='yes'.
        bus_undir = os.path.join(self.tmp, "BUS_UNDIR.md")
        _write(
            bus_undir,
            "# Bus dump\n\n"
            "- 2026-12-24 12:00  agent-a: zebra\n"
            "- 2026-12-24 12:00  agent-a: alpha\n",
        )
        rows_u = H.gather_day("2026-12-24", bus=bus_undir)
        self.assertEqual([r["summary"] for r in rows_u], ["zebra", "alpha"])
        self.assertEqual([r["source_direction"] for r in rows_u], ["unknown", "unknown"])
        self.assertEqual([r["time_tie"] for r in rows_u], ["yes", "yes"])

    def test_fractional_second_status_observations_compare_at_full_precision_in_both_orders(self):
        # PR 1127 review regression (2026-12-25-rechecks-codex-derpy.md):
        # Same-second fractional timestamps, whole-second vs fractional-second, timezone offsets,
        # and nanosecond precision must pick the later UTC instant regardless of CSV input order
        # and preserve the winning observation time verbatim in UTC.
        mini_changes = os.path.join(self.tmp, "mini_changes_frac.csv")
        _write(mini_changes, "n,date,rule,change\n1,2026-12-23,A,one\n2,2026-12-24,B,two\n")
        obs_csv = os.path.join(self.tmp, "status_frac.csv")

        cases = [
            # Exact Codex-derpy repro (.900Z vs .100Z)
            (
                ("ana", "2026-12-24T06:00:00.900Z", "2"),
                ("ana", "2026-12-24T06:00:00.100Z", "1"),
                "current",
                "2026-12-24T06:00:00.900Z",
            ),
            # Whole second vs fractional second (lexical '.' < 'Z' trap)
            (
                ("ana", "2026-12-24T06:00:00.100Z", "2"),
                ("ana", "2026-12-24T06:00:00Z", "1"),
                "current",
                "2026-12-24T06:00:00.100Z",
            ),
            # Different fractional digit lengths (.9Z > .100Z)
            (
                ("ana", "2026-12-24T06:00:00.9Z", "2"),
                ("ana", "2026-12-24T06:00:00.100Z", "1"),
                "current",
                "2026-12-24T06:00:00.9Z",
            ),
            # Timezone offset converted to UTC with fractional precision preserved
            (
                ("ana", "2026-12-24T01:00:00.900-05:00", "2"),
                ("ana", "2026-12-24T06:00:00.100Z", "1"),
                "current",
                "2026-12-24T06:00:00.900Z",
            ),
            # Nanosecond precision (>6 digits)
            (
                ("ana", "2026-12-24T06:00:00.000000009Z", "2"),
                ("ana", "2026-12-24T06:00:00.000000001Z", "1"),
                "current",
                "2026-12-24T06:00:00.000000009Z",
            ),
        ]

        for rec_a, rec_b, want_state, want_obs in cases:
            for pair in ((rec_a, rec_b), (rec_b, rec_a)):
                _write(
                    obs_csv,
                    "who,observed_at,seen\n"
                    + "".join(f"{w},{t},{s}\n" for w, t, s in pair),
                )
                rows = H.gather_day("2026-12-24", process_changes=mini_changes, status_observations=obs_csv)
                ana = next(r for r in rows if r["kind"] == "status" and r["ref"] == "status:ana")
                self.assertEqual(ana["state"], want_state, f"failed for pair {pair}")
                self.assertEqual(ana["observed_at"], want_obs, f"failed for pair {pair}")
                self.assertEqual(ana["at"], want_obs, f"failed for pair {pair}")

        # Also verify cross-signer sorting orders whole seconds before fractional seconds in the same second.
        _write(
            obs_csv,
            "who,observed_at,seen\n"
            "beta,2026-12-24T06:00:00.100Z,2\n"
            "alpha,2026-12-24T06:00:00Z,2\n",
        )
        rows_sorted = H.gather_day("2026-12-24", process_changes=mini_changes, status_observations=obs_csv)
        status_refs = [r["ref"] for r in rows_sorted if r["kind"] == "status"]
        self.assertEqual(status_refs, ["status:alpha", "status:beta"])

    def test_mixed_precision_utc_instant_cases_from_b35_latest(self):
        # Codex-derpy's 4 mixed-precision UTC timestamp pairs (2026-12-25-b35-latest):
        # whole vs tenth, tenth vs hundredth, equal instant (.1Z == .10Z), and equal-width control (.1Z < .9Z).
        day = "2026-12-25"
        mini_changes = os.path.join(self.tmp, "mini_changes_b35.csv")
        _write(mini_changes, "n,date,rule,change\n1,2026-12-24,A,one\n2,2026-12-25,B,two\n")
        obs_csv = os.path.join(self.tmp, "status_b35_mixed.csv")

        pairs = [
            ("", ".1", False),
            (".1", ".11", False),
            (".1", ".10", True),
            (".1", ".9", False),
        ]
        for fa, fb, is_equal in pairs:
            ta = H._iso_to_utc(f"{day}T12:00:00{fa}Z")
            tb = H._iso_to_utc(f"{day}T12:00:00{fb}Z")
            ka, kb = H._utc_sort_key(ta), H._utc_sort_key(tb)
            if is_equal:
                self.assertEqual(ka, kb, f"expected equal instant for {ta} and {tb}")
            else:
                self.assertLess(ka, kb, f"expected {ta} < {tb}")

            # Grouping by _utc_sort_key picks the latest instant in both input orders (keeping ties together).
            for seq in (
                [("first", ta), ("second", tb)],
                [("second", tb), ("first", ta)],
            ):
                rows = [{"ref": "writer", "summary": lbl, "at": at} for lbl, at in seq]
                H._flag_time_ties(rows)
                self.assertEqual(
                    [r["time_tie"] for r in rows],
                    ["yes", "yes"] if is_equal else ["no", "no"],
                    f"time_tie mismatch for {ta} vs {tb}",
                )
                by_key = {}
                for r in rows:
                    by_key.setdefault(H._utc_sort_key(r["at"]), []).append(r["summary"])
                latest = sorted(by_key[max(by_key)])
                want = ["first", "second"] if is_equal else ["second"]
                self.assertEqual(latest, want, f"latest instant mismatch for {seq}")

            # End-to-end through gather_day for the 3 strict pairs in both CSV orders.
            if not is_equal:
                for rec_pair in (
                    (("ana", ta, "1"), ("ana", tb, "2")),
                    (("ana", tb, "2"), ("ana", ta, "1")),
                ):
                    _write(
                        obs_csv,
                        "who,observed_at,seen\n" + "".join(f"{w},{t},{s}\n" for w, t, s in rec_pair),
                    )
                    rows = H.gather_day(day, process_changes=mini_changes, status_observations=obs_csv)
                    ana = next(r for r in rows if r["kind"] == "status" and r["ref"] == "status:ana")
                    self.assertEqual(ana["state"], "current", f"wrong state for {rec_pair}")
                    self.assertEqual(ana["observed_at"], tb, f"wrong observed_at for {rec_pair}")

    def test_existing_history_and_determinism_checks_stay_green(self):
        self.assertEqual(H.run_checks(), [])
        self.assertEqual(D.problems(D.load()), [])


if __name__ == "__main__":
    unittest.main()
