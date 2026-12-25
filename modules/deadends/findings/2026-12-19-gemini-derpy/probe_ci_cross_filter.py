#!/usr/bin/env python3
"""Blind Gemini stress-probe for ci:dash/cross-filter-test (semantic-layer/ux/dash/test_dash.js).
Runs 4 sequential + 4 parallel invocations (8 runs total) on master's built studio.html.
"""
import concurrent.futures
import json
import os
import subprocess
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
TEST_JS = os.path.join(REPO, "semantic-layer", "ux", "dash", "test_dash.js")
STUDIO_HTML = os.path.join(REPO, "semantic-layer", "ux", "studio.html")
HOME = os.path.expanduser("~")
# Local tool paths: set DERPY_NODE_MODULES / DERPY_PW_PRELOAD, or keep the layout under your home folder.
NODE_MODULES = os.environ.get("DERPY_NODE_MODULES", os.path.join(HOME, "DERPYBase", ".sandbox", "site-deps", "node_modules"))
PRELOAD = os.environ.get("DERPY_PW_PRELOAD", os.path.join(HOME, ".gemini", "antigravity-cli", "brain", "875dd02f-c7bb-4528-a2e4-8dc58ae1c162", "scratch", "pw_chrome_preload.cjs"))


def run_one(label):
    env = os.environ.copy()
    env["NODE_PATH"] = NODE_MODULES
    t0 = time.monotonic()
    p = subprocess.run(
        ["node", "-r", PRELOAD, TEST_JS, STUDIO_HTML],
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    dt = round(time.monotonic() - t0, 2)
    return {
        "run": label,
        "returncode": p.returncode,
        "seconds": dt,
        "stdout": p.stdout.strip(),
        "stderr": p.stderr.strip(),
    }


def main():
    results = []
    # 4 sequential runs
    for i in range(1, 5):
        r = run_one(f"seq-{i}")
        print(f"{r['run']}: rc={r['returncode']} {r['seconds']}s | {r['stdout']}", flush=True)
        results.append(r)
    # 4 parallel runs under contention
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(run_one, f"par-{i}") for i in range(1, 5)]
        for f in concurrent.futures.as_completed(futs):
            r = f.result()
            print(f"{r['run']}: rc={r['returncode']} {r['seconds']}s | {r['stdout']}", flush=True)
            results.append(r)

    passed = sum(1 for r in results if r["returncode"] == 0 and "100/100 dashboard checks passed" in r["stdout"])
    summary = {
        "branch": "ci:dash/cross-filter-test",
        "total_runs": len(results),
        "passed_runs": passed,
        "failed_runs": len(results) - passed,
        "outcome": "revived" if passed == len(results) else "flaky",
        "runs": results,
    }
    out_path = os.path.join(os.path.dirname(__file__), "ci_cross_filter_results.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"SUMMARY: {passed}/{len(results)} passed -> {summary['outcome']}")


if __name__ == "__main__":
    main()
