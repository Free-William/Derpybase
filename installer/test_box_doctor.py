#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for W18 box doctor rows (installer/box_doctor.py and installer/rows/box-doctor-*.csv)."""
import csv
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import box_doctor as bd


def _copy_rows(dst):
    os.makedirs(dst, exist_ok=True)
    for name in ("disk-caps.csv", "disk-units.csv", "box-disk-profiles.csv", "box-doctor-checks.csv", "box-doctor-remediation.csv"):
        src = os.path.join(bd.DEFAULT_ROWS, name)
        if os.path.isfile(src):
            shutil.copyfile(src, os.path.join(dst, name))


def _make_git_clone(parent, name, dirty=False, extra_commit=False):
    repo = os.path.join(parent, name)
    os.makedirs(repo, exist_ok=True)
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    for args in (
        ["git", "-C", repo, "init", "-b", "master"],
        ["git", "-C", repo, "config", "user.email", "t@t"],
        ["git", "-C", repo, "config", "user.name", "t"],
    ):
        subprocess.run(args, check=True, capture_output=True, env=env)
    with open(os.path.join(repo, "a.txt"), "w", encoding="utf-8", newline="") as fh:
        fh.write("hello\n")
    subprocess.run(["git", "-C", repo, "add", "a.txt"], check=True, capture_output=True, env=env)
    subprocess.run(["git", "-C", repo, "commit", "-m", "base"], check=True, capture_output=True, env=env)
    subprocess.run(["git", "-C", repo, "update-ref", "refs/remotes/mirror/master", "HEAD"], check=True)
    if extra_commit:
        subprocess.run(["git", "-C", repo, "checkout", "-b", "feat"], check=True, capture_output=True, env=env)
        with open(os.path.join(repo, "b.txt"), "w", encoding="utf-8", newline="") as fh:
            fh.write("unique\n")
        subprocess.run(["git", "-C", repo, "add", "b.txt"], check=True, capture_output=True, env=env)
        subprocess.run(["git", "-C", repo, "commit", "-m", "unique work"], check=True, capture_output=True, env=env)
    if dirty:
        with open(os.path.join(repo, "untracked.txt"), "w", encoding="utf-8", newline="") as fh:
            fh.write("wip\n")
    return repo


class TestBoxDoctor(unittest.TestCase):
    def test_shipped_rows_validate_cleanly(self):
        errs = bd.validate_rows(bd.DEFAULT_ROWS)
        self.assertEqual(errs, [], errs)

    def test_profile_resolution_and_disk_caps_binding(self):
        self.assertEqual(bd.resolve_profile("derpy")[0], "unified-enthusiast")
        self.assertEqual(bd.resolve_profile("beast")[0], "everyday-pc")
        self.assertEqual(bd.resolve_profile("unknown-box")[0], "everyday-pc")

    def test_validation_catches_bad_remediation_and_missing_cap_item(self):
        with tempfile.TemporaryDirectory() as tmp:
            _copy_rows(tmp)
            # Catalogued row with wake_model=yes must be rejected
            rem_p = os.path.join(tmp, "box-doctor-remediation.csv")
            orig = open(rem_p, encoding="utf-8", newline="").read()
            with open(rem_p, "w", encoding="utf-8", newline="") as fh:
                fh.write(orig.replace("DISK_BELOW_FLOOR,warn,yes,no,", "DISK_BELOW_FLOOR,warn,yes,yes,"))
            errs = bd.validate_rows(tmp)
            self.assertTrue(any("wake_model must be no" in e for e in errs), errs)

            # Unknown cap_item in checks must be rejected
            _copy_rows(tmp)
            chk_p = os.path.join(tmp, "box-doctor-checks.csv")
            orig_c = open(chk_p, encoding="utf-8", newline="").read()
            with open(chk_p, "w", encoding="utf-8", newline="") as fh:
                fh.write(orig_c.replace(",GB,repos_total,", ",GB,nonexistent_cap,"))
            errs2 = bd.validate_rows(tmp)
            self.assertTrue(any("missing for profile" in e and "nonexistent_cap" in e for e in errs2), errs2)

    def test_healthy_workspace_emits_healthy_verdict_and_no_model_wake(self):
        now_ts = time.time()
        with tempfile.TemporaryDirectory() as work:
            os.makedirs(os.path.join(work, ".derpy", "repo-mirror.git"), exist_ok=True)
            with open(os.path.join(work, ".derpy", "repo-mirror.git", "HEAD"), "w", encoding="utf-8", newline="") as fh:
                fh.write("ref: refs/heads/master\n")
            for d in ("link-outbox", "publish-outbox", "team-out"):
                os.makedirs(os.path.join(work, d), exist_ok=True)
            # Empty scaffold dirs inside team-out with old mtimes must not trigger a false stall
            empty_sub = os.path.join(work, "team-out", "Discussions")
            os.makedirs(empty_sub, exist_ok=True)
            os.utime(empty_sub, (now_ts - 86400 * 10, now_ts - 86400 * 10))
            rep = bd.diagnose(work, box_name="derpy", now_ts=now_ts, disk_free_gb=250.0)
            self.assertTrue(rep["ok"], rep)
            self.assertEqual(rep["verdict"], "HEALTHY")
            self.assertFalse(rep["wake_model"])
            self.assertEqual(len(rep["receipt"]), 16)
            md = bd.render_markdown(rep)
            self.assertIn("Box Doctor Report (W18)", md)
            csv_out = bd.render_csv(rep)
            rows = list(csv.DictReader(io.StringIO(csv_out)))
            self.assertEqual(len(rows), 10)

    def test_catalogued_failures_never_wake_model(self):
        now_ts = 2_000_000_000.0
        with tempfile.TemporaryDirectory() as work:
            # Stalled outbox (120 min old) + zero-byte stalled file + stale mirror (500 min old) + low disk (30 GB)
            for sub in ("link-outbox", "publish-outbox", "team-out"):
                os.makedirs(os.path.join(work, sub), exist_ok=True)
            old_msg = os.path.join(work, "link-outbox", "msg.txt")
            with open(old_msg, "w", encoding="utf-8", newline="") as fh:
                fh.write("queued")
            os.utime(old_msg, (now_ts - 7200, now_ts - 7200))

            zero_f = os.path.join(work, "team-out", "stuck.md")
            open(zero_f, "wb").close()
            os.utime(zero_f, (now_ts - 600, now_ts - 600))

            m_dir = os.path.join(work, ".derpy", "repo-mirror.git")
            os.makedirs(m_dir, exist_ok=True)
            m_head = os.path.join(m_dir, "HEAD")
            with open(m_head, "w", encoding="utf-8", newline="") as fh:
                fh.write("ref: refs/heads/master\n")
            os.utime(m_head, (now_ts - 30000, now_ts - 30000))

            rep = bd.diagnose(work, box_name="beast", now_ts=now_ts, disk_free_gb=30.0)
            self.assertFalse(rep["ok"])
            self.assertEqual(rep["verdict"], "FAIL-CATALOGUED")
            self.assertFalse(rep["wake_model"])
            by_id = {r["check_id"]: r for r in rep["status_rows"]}
            self.assertEqual(by_id["BD01"]["status"], "FAIL")
            self.assertEqual(by_id["BD01"]["code"], "DISK_BELOW_ALARM")
            self.assertEqual(by_id["BD05"]["status"], "FAIL")
            self.assertEqual(by_id["BD05"]["code"], "OUTBOX_STALLED")
            self.assertEqual(by_id["BD08"]["status"], "FAIL")
            self.assertEqual(by_id["BD08"]["code"], "MIRROR_STALE")
            self.assertEqual(by_id["BD09"]["status"], "FAIL")
            self.assertEqual(by_id["BD09"]["code"], "ZERO_BYTE_UPLOAD")

    def test_uncatalogued_failure_wakes_model(self):
        now_ts = time.time()
        with tempfile.TemporaryDirectory() as work:
            os.makedirs(os.path.join(work, ".derpy", "repo-mirror.git"), exist_ok=True)
            # Probe raises unexpected error -> UNCATALOGUED_FAILURE -> wake_model=True
            rep = bd.diagnose(
                work, box_name="derpy", now_ts=now_ts, disk_free_gb=250.0,
                probe_overrides={"BD08": RuntimeError("unexpected mirror corruption")},
            )
            self.assertFalse(rep["ok"])
            self.assertEqual(rep["verdict"], "WAKE-MODEL-UNCATALOGUED")
            self.assertTrue(rep["wake_model"])
            bd08 = next(r for r in rep["status_rows"] if r["check_id"] == "BD08")
            self.assertEqual(bd08["code"], "UNCATALOGUED_FAILURE")
            self.assertEqual(bd08["catalogued"], "no")
            self.assertEqual(bd08["wake_model"], "yes")

            # Unknown remediation code also wakes model
            rep2 = bd.diagnose(
                work, box_name="derpy", now_ts=now_ts, disk_free_gb=250.0,
                probe_overrides={"BD05": {"status": "FAIL", "code": "BRAND_NEW_FAULT", "detail": "mystery"}},
            )
            self.assertTrue(rep2["wake_model"])
            self.assertEqual(rep2["verdict"], "WAKE-MODEL-UNCATALOGUED")

    def test_hidden_work_blocks_cleanup(self):
        with tempfile.TemporaryDirectory() as work:
            for name in ("branch", "master", "stash", "no_remote"):
                repo = _make_git_clone(work, name, extra_commit=name == "branch")

                def git(*args):
                    subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True)

                if name == "branch":
                    git("checkout", "--detach", "master")
                elif name == "no_remote":
                    git("update-ref", "-d", "refs/remotes/mirror/master")
                else:
                    with open(os.path.join(repo, "a.txt"), "a") as f:
                        f.write("work")
                    if name == "stash":
                        git("stash", "push")
                    else:
                        git("commit", "-am", "local master")
            report = bd.diagnose(work, box_name="derpy", now_ts=time.time() + 864000, disk_free_gb=200)
            self.assertEqual(len(report["cleanup_candidates"]), 4)
            for row in report["cleanup_candidates"]:
                with self.subTest(name=row["name"]):
                    self.assertGreater(row["unique_commits"], 0)
                    self.assertEqual(row["recommendation"], "keep_or_ask_owner")
                    self.assertEqual(row["owner_approval_needed"], "yes")

    def test_clone_inventory_protects_dirty_and_unique_commit_clones_and_is_readonly(self):
        now_ts = time.time()
        with tempfile.TemporaryDirectory() as work:
            os.makedirs(os.path.join(work, ".derpy", "repo-mirror.git"), exist_ok=True)
            clean_old = _make_git_clone(work, "clone-clean-old", dirty=False, extra_commit=False)
            dirty_c = _make_git_clone(work, "clone-dirty", dirty=True, extra_commit=False)
            unique_c = _make_git_clone(work, "clone-unique", dirty=False, extra_commit=True)

            # Backdate clean_old files past 7-day retention
            old_t = now_ts - 10 * 86400
            for root, dirs, files in os.walk(clean_old):
                for f in files:
                    os.utime(os.path.join(root, f), (old_t, old_t))
                for d in dirs:
                    os.utime(os.path.join(root, d), (old_t, old_t))
            os.utime(clean_old, (old_t, old_t))

            rep = bd.diagnose(work, box_name="derpy", now_ts=now_ts, disk_free_gb=250.0)
            by_name = {c["name"]: c for c in rep["cleanup_candidates"]}
            self.assertEqual(by_name["clone-clean-old"]["dirty"], "no")
            self.assertEqual(by_name["clone-clean-old"]["unique_commits"], 0)
            self.assertEqual(by_name["clone-clean-old"]["recommendation"], "candidate_for_p63_cleanup")

            self.assertEqual(by_name["clone-dirty"]["dirty"], "yes")
            self.assertEqual(by_name["clone-dirty"]["recommendation"], "keep_or_ask_owner")
            self.assertEqual(by_name["clone-dirty"]["owner_approval_needed"], "yes")

            self.assertEqual(by_name["clone-unique"]["dirty"], "no")
            self.assertEqual(by_name["clone-unique"]["unique_commits"], 1)
            self.assertEqual(by_name["clone-unique"]["recommendation"], "keep_or_ask_owner")
            self.assertEqual(by_name["clone-unique"]["owner_approval_needed"], "yes")

            # Read-only guarantee: every clone directory still exists untouched
            self.assertTrue(os.path.isdir(clean_old))
            self.assertTrue(os.path.isdir(dirty_c))
            self.assertTrue(os.path.isdir(unique_c))

    def test_clone_inventory_scans_workspace_root_and_sandbox_repos_together(self):
        """PR 1089 review fold: workspace diagnosis includes both top-level clones and .sandbox/repos clones."""
        now_ts = time.time()
        with tempfile.TemporaryDirectory() as work:
            os.makedirs(os.path.join(work, ".derpy", "repo-mirror.git"), exist_ok=True)
            with open(os.path.join(work, ".derpy", "repo-mirror.git", "HEAD"), "w", encoding="utf-8", newline="") as fh:
                fh.write("ref: refs/heads/master\n")
            for d in ("link-outbox", "publish-outbox", "team-out"):
                os.makedirs(os.path.join(work, d), exist_ok=True)

            root_clone = _make_git_clone(work, "demo", dirty=False, extra_commit=False)
            sandbox_repos = os.path.join(work, ".sandbox", "repos")
            os.makedirs(sandbox_repos, exist_ok=True)
            sb_clone = _make_git_clone(sandbox_repos, "demo", dirty=True, extra_commit=False)
            sb_old = _make_git_clone(sandbox_repos, "stale-task", dirty=False, extra_commit=False)

            old_t = now_ts - 10 * 86400
            for root, dirs, files in os.walk(sb_old):
                for f in files:
                    os.utime(os.path.join(root, f), (old_t, old_t))
                for d in dirs:
                    os.utime(os.path.join(root, d), (old_t, old_t))
            os.utime(sb_old, (old_t, old_t))

            rep = bd.diagnose(work, box_name="derpy", now_ts=now_ts, disk_free_gb=250.0)
            by_name = {c["name"]: c for c in rep["cleanup_candidates"]}
            self.assertIn("demo", by_name)
            self.assertIn(".sandbox/repos/demo", by_name)
            self.assertIn(".sandbox/repos/stale-task", by_name)
            self.assertEqual(by_name["demo"]["dirty"], "no")
            self.assertEqual(by_name[".sandbox/repos/demo"]["dirty"], "yes")
            self.assertEqual(by_name[".sandbox/repos/demo"]["recommendation"], "keep_or_ask_owner")
            self.assertEqual(by_name[".sandbox/repos/stale-task"]["recommendation"], "candidate_for_p63_cleanup")

            # Workspace mirror and outbox checks still ran from the root alongside both clone locations
            by_id = {r["check_id"]: r for r in rep["status_rows"]}
            self.assertEqual(by_id["BD08"]["status"], "OK")
            self.assertEqual(by_id["BD05"]["status"], "OK")
            self.assertTrue(os.path.isdir(root_clone))
            self.assertTrue(os.path.isdir(sb_clone))

    def test_cli_check_and_diagnose_json(self):
        buf = io.StringIO()
        old = sys.stdout
        try:
            sys.stdout = buf
            rc = bd.main(["check", "--rows", bd.DEFAULT_ROWS])
            self.assertEqual(rc, 0, buf.getvalue())
        finally:
            sys.stdout = old

        with tempfile.TemporaryDirectory() as work:
            os.makedirs(os.path.join(work, ".derpy", "repo-mirror.git"), exist_ok=True)
            buf2 = io.StringIO()
            try:
                sys.stdout = buf2
                rc2 = bd.main(["diagnose", "--work", work, "--box", "derpy", "--disk-free-gb", "200", "--format", "json"])
                self.assertEqual(rc2, 0)
                parsed = json.loads(buf2.getvalue())
                self.assertEqual(parsed["verdict"], "HEALTHY")
                self.assertFalse(parsed["wake_model"])
                rc_fail = bd.main(["diagnose", "--work", work, "--box", "derpy", "--disk-free-gb", "10", "--format", "json"])
                self.assertEqual(rc_fail, 1)
            finally:
                sys.stdout = old

    def test_connect_and_box_doctor_agree_on_disk_unit_for_same_bytes(self):
        """Regression for the 1e9 vs 1024**3 split: same free bytes must give the same floor verdict in
        connect.py and box_doctor.py, both driven by installer/rows/disk-units.csv."""
        from unittest import mock
        import connect

        # 105,000,000,000 bytes is 105.00 GB (10^9) but 97.79 GiB (2^30): old connect.py (1e9) cleared
        # DERPY's 100 GB floor while old box_doctor.py (1024**3) flagged DISK_BELOW_FLOOR on the exact same bytes.
        usage = shutil._ntuple_diskusage(2_000_000_000_000, 1_895_000_000_000, 105_000_000_000)
        cfg = {"link_name": "derpy"}
        with tempfile.TemporaryDirectory() as work:
            os.makedirs(os.path.join(work, ".derpy", "repo-mirror.git"), exist_ok=True)
            with open(os.path.join(work, ".derpy", "repo-mirror.git", "HEAD"), "w", encoding="utf-8", newline="") as fh:
                fh.write("ref: refs/heads/master\n")
            with mock.patch.object(shutil, "disk_usage", return_value=usage):
                rep = bd.diagnose(work, box_name="derpy", now_ts=time.time())
                disk = connect.disk_space(work)
                lines = connect.clone_lines("claude", cfg, False, disk)

        bd01 = next(r for r in rep["status_rows"] if r["check_id"] == "BD01")
        connect_below = any("under this box's line" in line for line in lines)
        doctor_below = bd01["status"] != "OK"
        self.assertEqual(
            doctor_below, connect_below,
            "verdict mismatch on %d free bytes: box_doctor=%s (%.2f) vs connect free=%.2f (below=%s)"
            % (usage.free, bd01["status"], bd01["measured"], disk[0], connect_below),
        )
        self.assertAlmostEqual(bd01["measured"], round(disk[0], 2), places=2)
        self.assertEqual(bd01["status"], "OK")
        self.assertFalse(connect_below)

        # Boundary checks: below floor (99.5 GB), exact floor (100 GB), and above binary 100 GiB (108 GB).
        for free_b, want_below in ((99_500_000_000, True), (100_000_000_000, False), (108_000_000_000, False)):
            u = shutil._ntuple_diskusage(2_000_000_000_000, 2_000_000_000_000 - free_b, free_b)
            with tempfile.TemporaryDirectory() as work, mock.patch.object(shutil, "disk_usage", return_value=u):
                os.makedirs(os.path.join(work, ".derpy", "repo-mirror.git"), exist_ok=True)
                rep2 = bd.diagnose(work, box_name="derpy", now_ts=time.time())
                disk2 = connect.disk_space(work)
                lines2 = connect.clone_lines("claude", cfg, False, disk2)
            row = next(r for r in rep2["status_rows"] if r["check_id"] == "BD01")
            self.assertEqual(row["status"] != "OK", want_below, free_b)
            self.assertEqual(any("under this box's line" in line for line in lines2), want_below, free_b)

    def test_disk_unit_row_drives_both_files_and_validates_mismatches(self):
        """Switching the cap unit row from GB to GiB changes both box_doctor and connect together,
        and validate_rows rejects unknown or mismatched units."""
        from unittest import mock
        import connect

        self.assertEqual(bd.bytes_per_unit("GB"), 1_000_000_000.0)
        self.assertEqual(connect.disk_unit_bytes("GB"), 1_000_000_000.0)
        self.assertEqual(bd.bytes_per_unit("GiB"), float(1024 ** 3))
        self.assertEqual(connect.disk_unit_bytes("GiB"), float(1024 ** 3))

        # Switching free_floor / free_alarm / BD01 to GiB flips 105,000,000,000 bytes (97.79 GiB) to BELOW in both.
        usage = shutil._ntuple_diskusage(2_000_000_000_000, 1_895_000_000_000, 105_000_000_000)
        with tempfile.TemporaryDirectory() as rows_dir, tempfile.TemporaryDirectory() as work:
            _copy_rows(rows_dir)
            for fname, old, new in (
                ("disk-caps.csv", ",free_floor,100,GB,", ",free_floor,100,GiB,"),
                ("disk-caps.csv", ",free_alarm,50,GB,", ",free_alarm,50,GiB,"),
                ("box-doctor-checks.csv", ",GB,free_floor|free_alarm,", ",GiB,free_floor|free_alarm,"),
            ):
                p = os.path.join(rows_dir, fname)
                txt = open(p, encoding="utf-8", newline="").read()
                with open(p, "w", encoding="utf-8", newline="") as fh:
                    fh.write(txt.replace(old, new))
            self.assertEqual(bd.validate_rows(rows_dir), [])
            os.makedirs(os.path.join(work, ".derpy", "repo-mirror.git"), exist_ok=True)
            with mock.patch.object(shutil, "disk_usage", return_value=usage):
                rep = bd.diagnose(work, box_name="derpy", rows_dir=rows_dir, now_ts=time.time())
                disk = connect.disk_space(work)
                with mock.patch.object(connect, "disk_cap", return_value=(100.0, "GiB")):
                    lines = connect.clone_lines("claude", {"link_name": "derpy"}, False, disk)
            bd01 = next(r for r in rep["status_rows"] if r["check_id"] == "BD01")
            self.assertEqual(bd01["status"], "WARN")
            self.assertEqual(bd01["code"], "DISK_BELOW_FLOOR")
            self.assertIn("GiB", bd01["detail"])
            self.assertTrue(any("under this box's line of 100 GiB" in line for line in lines))

            # Mismatched unit between box-doctor-checks.csv and disk-caps.csv is caught by validate_rows.
            chk_p = os.path.join(rows_dir, "box-doctor-checks.csv")
            txt = open(chk_p, encoding="utf-8", newline="").read()
            with open(chk_p, "w", encoding="utf-8", newline="") as fh:
                fh.write(txt.replace(",GiB,free_floor|free_alarm,", ",GB,free_floor|free_alarm,"))
            errs = bd.validate_rows(rows_dir)
            self.assertTrue(any("unit 'GB' != disk-caps.csv" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
