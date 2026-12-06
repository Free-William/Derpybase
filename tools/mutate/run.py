#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""One mutation runner for every folder: the mutants are rows, the runner is shared.

A mutant is a row in a CSV (file, old, new, why; new may be blank to delete): `old` must occur exactly once in `file`, and the folder's tests must
fail once it is replaced by `new`. Each mutant runs in a fresh temporary copy of the folder, so the real source is
never touched, even when a run is killed.

The verdict is strict, as in semantic-layer/ux/mut_verdict.js: a mutant is caught only when the suite exits non-zero
AND reports a failed check (a unittest "FAIL:" or a "FAIL " line). A crash (an exception, an import error, no checks
run) or a timeout is reported separately and counts as not caught, so a broken mutant can't pass for a witness.

  python tools/mutate/run.py FOLDER [--mutants CSV] [--suite "CMD"] [--timeout SECONDS]

FOLDER is copied as a whole; CSV defaults to FOLDER/mutants.csv; CMD defaults to "python -m unittest" and runs inside the
copy (the word "python" means this interpreter). In a mutants CSV, \\n in old or new means a newline.
Exit 0 only when every mutant is caught. Standard library only.
"""
import argparse
import csv
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

FAILED = re.compile(r"^(FAIL: |FAIL )", re.M)


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        missing = [k for k in ("file", "old", "why") if not (r.get(k) or "").strip()]
        if missing:
            raise ValueError("mutant row %r is missing %s" % (r, ", ".join(missing)))
        r["old"] = r["old"].replace("\\n", "\n")
        r["new"] = r["new"].replace("\\n", "\n")
    return rows


def verdict(rc, out):
    if rc is None:
        return "timeout"
    if rc != 0 and FAILED.search(out):
        return "caught"
    return "crash" if rc != 0 else "survived"


def run_one(folder, m, suite, timeout):
    src_path = os.path.join(folder, m["file"])
    with open(src_path, encoding="utf-8") as f:
        src = f.read()
    n = src.count(m["old"])
    if n != 1:
        return "stale", "old text found %d times (must be exactly once)" % n
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, os.path.basename(os.path.abspath(folder)))
        shutil.copytree(folder, copy, ignore=shutil.ignore_patterns("__pycache__", "node_modules", ".git"))
        with open(os.path.join(copy, m["file"]), "w", encoding="utf-8") as f:
            f.write(src.replace(m["old"], m["new"]))
        cmd = [sys.executable if w == "python" else w for w in shlex.split(suite)]
        try:
            r = subprocess.run(cmd, cwd=copy, capture_output=True, text=True, timeout=timeout,
                               env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            out = r.stdout + "\n" + r.stderr
            return verdict(r.returncode, out), _why(out)
        except subprocess.TimeoutExpired:
            return "timeout", "over %ss" % timeout


def _why(out):
    m = re.search(r"^FAIL:? ?([^\n]*)", out, re.M)
    if m:
        return m.group(1)[:100]
    err = [ln for ln in out.splitlines() if re.search(r"Error|Exception", ln)]
    return (err[-1] if err else "")[:100]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder")
    ap.add_argument("--mutants")
    ap.add_argument("--suite", default="python -m unittest")
    ap.add_argument("--timeout", type=float, default=600)
    a = ap.parse_args(argv)
    rows = load(a.mutants or os.path.join(a.folder, "mutants.csv"))
    tally = {}
    for m in rows:
        v, why = run_one(a.folder, m, a.suite, a.timeout)
        tally[v] = tally.get(v, 0) + 1
        print("%-8s %-40s %s" % (v.upper(), m["why"][:40], why if v != "caught" else ""))
    caught = tally.get("caught", 0)
    print("%d of %d mutants caught" % (caught, len(rows)) +
          "".join("; %d %s" % (n, k) for k, n in sorted(tally.items()) if k != "caught"))
    return 0 if caught == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
