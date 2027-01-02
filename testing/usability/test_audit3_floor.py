# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The usability floor's own guards (audit3 AG-P0-12e, CW-P2-11): what used to let it pass without measuring.

  - the probe without Playwright exits non-zero (it used to print SKIP and exit 0);
  - the ratchet refuses a missing or empty master baseline instead of ratcheting against the PR's own copy;
  - a probe's depth is its worst window size, not its best;
  - rows CLAIMED at the floor with no probe ratchet too: a new one fails, and the list may only shrink;
  - the CI workflow has no '|| true' and no fallback to an empty baseline.
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import check_floor as cf  # noqa: E402


class Floor(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_probe_without_playwright_fails(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        empty = tmpdir.name
        env = dict(os.environ, NODE_PATH=empty)
        # copy the probe where no node_modules can be found above it
        probe = os.path.join(empty, "probe_workspace.js")
        shutil.copy(os.path.join(HERE, "probe_workspace.js"), probe)
        r = subprocess.run(["node", probe, os.path.join(HERE, "fixture_conventional.html"), os.path.join(empty, "o.json")],
                           capture_output=True, text=True, env=env, cwd=empty, timeout=60)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("Playwright", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(empty, "o.json")))

    def test_missing_or_empty_master_baseline_fails(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        d = tmpdir.name
        empty = os.path.join(d, "empty.json")
        open(empty, "w").close()
        # main() needs probe results for the page; give it a minimal, current one through a temp copy of the folder
        tmp = os.path.join(d, "usability")
        shutil.copytree(HERE, tmp, ignore=shutil.ignore_patterns("results", "__pycache__"))
        os.makedirs(os.path.join(tmp, "results"))
        page = os.path.join(tmp, "fixture_conventional.html")
        import hashlib
        with open(page, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        with open(os.path.join(tmp, "results", "probe.json"), "w") as f:
            json.dump({"page": os.path.relpath(page, os.path.join(tmp, "..", "..")), "page_sha256": sha, "probes": {}}, f)
        for b in (empty, os.path.join(d, "nope.json")):
            r = subprocess.run([sys.executable, os.path.join(tmp, "check_floor.py"), "--baseline", b], capture_output=True,
                               text=True, timeout=60)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("no master baseline", r.stdout)

    def test_extra_input_fails_even_at_unchanged_script_depth(self):
        limits = [{"probe": "Q", "keydown": "2", "wheel": "0"}]
        events = {"keydown": 2, "wheel": 0}
        probes = {"Q": {"pass": True, "detail": [{"actions": 1, "inputs": events}]}}
        self.assertEqual(cf.check_inputs(probes, limits), [])
        for bad in ({"keydown": 3}, {"wheel": 1}, {"wheel": None}, {"wheel": False}):
            probes["Q"]["detail"][0]["inputs"] = {**events, **bad}
            self.assertTrue(cf.check_inputs(probes, limits))
        self.assertTrue(cf.check_inputs({}, limits))

    def test_input_limits_cover_the_task_scripts(self):
        with open(os.path.join(HERE, "probe_workspace.js"), encoding="utf-8") as src:
            tasks = re.findall(r"await task\('([^']+)'", src.read())
        with open(os.path.join(HERE, "input_limits.csv"), newline="", encoding="utf-8") as src:
            names = [row["probe"] for row in csv.DictReader(src)]
        self.assertEqual(len(tasks), len(set(tasks)))
        self.assertCountEqual(tasks, names)

    def test_worst_window_size_counts(self):
        base = dict(tableau_depth="1", powerbi_depth="1", studio_depth="1", probe="", feature="", _mapped=["Q"])
        probes = {"Q": {"pass": True, "detail": [{"actions": 1}, {"actions": 3}]}}
        self.assertEqual(cf.classify(base, probes)[0], "DEEPER")
        probes = {"Q": {"pass": True, "detail": [{"actions": 1}, {"actions": 1}]}}
        self.assertEqual(cf.classify(base, probes)[0], "MEETS")

    def test_claimed_rows_ratchet(self):
        master = {"below_floor": ["R1"], "claimed": ["C1", "C2"]}
        self.assertEqual(cf.ratchet({"R1", "C1", "C2"} - {"C1", "C2"}, {"C1", "C2"}, master), 0)
        self.assertEqual(cf.ratchet({"R1"}, {"C1", "C2", "C3"}, master), 1)          # a new unprobed claim
        self.assertEqual(cf.ratchet({"R1"}, {"C1"}, master), 0)                      # one got a probe: fine
        self.assertEqual(cf.ratchet({"R1", "R2"}, {"C1"}, master), 1)                # a new gap
        self.assertEqual(cf.ratchet({"R1"}, {"C1"}, master, {"below_floor": ["R1"], "claimed": ["C1", "C9"]}), 1)  # list grew
        self.assertEqual(cf.ratchet({"R1"}, {"C1", "C3"}, {"below_floor": ["R1"]}), 0)   # master lists no claims yet

    def test_committed_baseline_lists_every_claimed_row(self):
        with open(os.path.join(HERE, "parity_floor.csv"), newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        with open(os.path.join(HERE, "probe_map.csv"), newline="", encoding="utf-8") as f:
            for m in csv.DictReader(f):
                for r in rows:
                    if r["id"] == m["row"]:
                        r.setdefault("_mapped", []).append(m["probe"].strip())
        # CLAIMED needs no probe result: a row with no probe at the floor's depth
        claimed = {r["id"] for r in rows if cf.classify(r, {})[0] == "CLAIMED"}
        with open(os.path.join(HERE, "baseline.json"), encoding="utf-8") as f:
            self.assertEqual(sorted(json.load(f)["claimed"]), sorted(claimed))

    def test_workflow_blocks_and_never_falls_back(self):
        with open(os.path.join(REPO, ".github", "workflows", "usability-floor.yml"), encoding="utf-8") as f:
            wf = f.read()
        self.assertNotIn("|| true", wf)
        self.assertNotIn("|| :", wf)
        self.assertRegex(wf, r"check_floor\.py --baseline")
        self.assertRegex(wf, r"run: python testing/usability/check_floor\.py --gate\n")
        self.assertRegex(wf, r"push:\s*\n\s*branches: \[master\]")


if __name__ == "__main__":
    unittest.main()
