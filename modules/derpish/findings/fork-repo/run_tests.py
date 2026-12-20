"""Run the repo's own tests that reach the functions the fork said in Derpish, and record how each went.

    python run_tests.py --label before     on the plain repo (the baseline)
    python run_tests.py --label after      on the fork (functions wearing @_dfork.said)

A test file is picked when it sits in the same folder as a said function's file, or names that file's module in an
import. Each runs as CI runs it (python <file>, from the repo root), with a time limit. Results go to out/tests.csv,
one row per test file and label; compare.py reads the two labels side by side.
"""
import argparse
import csv
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))


def picked():
    said = list(csv.DictReader(open(os.path.join(HERE, "out", "said.csv"), encoding="utf-8")))
    files = sorted({r["file"] for r in said})
    dirs = {os.path.dirname(f) for f in files}
    mods = {os.path.splitext(os.path.basename(f))[0] for f in files}
    tests = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True).stdout.split()
    tests = [t for t in tests if re.search(r"(^|/)test_[^/]*\.py$", t) and not t.startswith("modules/derpish/findings/fork-repo/")]
    out = []
    pat = re.compile(r"^\s*(?:import|from)\s+(%s)\b|import_module\(['\"](%s)['\"]|spec_from_file_location\([^)]*(%s)\.py" % (
        "|".join(map(re.escape, mods)), "|".join(map(re.escape, mods)), "|".join(map(re.escape, mods))), re.M)
    for t in tests:
        if os.path.dirname(t) in dirs:
            out.append(t)
            continue
        try:
            src = open(os.path.join(ROOT, t), encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        if pat.search(src):
            out.append(t)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--label", required=True)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--only", default="", help="run only test files containing this text")
    ap.add_argument("--passed", default="", help="run only tests this label passed (skips ones that can't run here)")
    a = ap.parse_args()
    tests = [t for t in picked() if a.only in t]
    path = os.path.join(HERE, "out", "tests.csv")
    if a.passed:
        ok = {r["test"] for r in csv.DictReader(open(path, encoding="utf-8")) if r["label"] == a.passed and r["result"] == "pass"}
        tests = [t for t in tests if t in ok]
    fields = ["label", "test", "result", "code", "seconds", "last_line"]
    done = {r["test"] for r in csv.DictReader(open(path, encoding="utf-8")) if r["label"] == a.label} if os.path.exists(path) else set()
    env = dict(os.environ, DERPISH_FORK_LOG=os.path.join(HERE, "out", "breaks-%s.csv" % a.label))
    rows = []
    for t in tests:
        if t in done:   # resumes: a row is written as each test finishes
            continue
        t0 = time.time()
        try:
            p = subprocess.run([sys.executable, t], cwd=ROOT, capture_output=True, text=True, timeout=a.timeout, env=env)
            code, tail = p.returncode, (p.stdout + p.stderr).strip().splitlines()[-1:] or [""]
        except subprocess.TimeoutExpired:
            code, tail = "timeout", ["over %ds" % a.timeout]
        row = {"label": a.label, "test": t, "result": "pass" if code == 0 else "fail", "code": code,
               "seconds": round(time.time() - t0, 1), "last_line": tail[0][:160]}
        rows.append(row)
        new = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fields)
            if new:
                w.writeheader()
            w.writerow(row)
        print("%-4s %6.1fs %s" % (row["result"], row["seconds"], t), flush=True)
    print("%d tests: %d pass, %d fail" % (len(rows), sum(r["result"] == "pass" for r in rows), sum(r["result"] != "pass" for r in rows)))


if __name__ == "__main__":
    main()
