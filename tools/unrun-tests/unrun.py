#!/usr/bin/env python3
"""Run every tracked test_*.py that no CI workflow names (see README.md). Skips come from rows/skip.csv; checks that
aren't named test_*.py (mutation runners, check scripts) join from rows/extra.csv."""
import argparse
import csv
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SKIP = os.path.join(HERE, "rows", "skip.csv")
EXTRA = os.path.join(HERE, "rows", "extra.csv")
WORKFLOWS = os.path.join(REPO, ".github", "workflows")


def tracked_tests(repo=REPO):
    out = subprocess.run(["git", "ls-files", "*test_*.py"], cwd=repo, capture_output=True, text=True, check=True)
    return sorted(p for p in out.stdout.splitlines() if os.path.basename(p).startswith("test_"))


def load_extras(path=EXTRA, repo=REPO):
    """Checks with other names that should run here too, each with a why; a listed file that is gone is an error."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if not r["path"] or not r["why"].strip():
            raise ValueError("extra row needs a path and a why: %r" % r)
        if not os.path.exists(os.path.join(repo, r["path"])):
            raise ValueError("extra row names a file that isn't there: %s" % r["path"])
    return [r["path"] for r in rows]


def workflow_text(folder=WORKFLOWS):
    parts = []
    for fn in sorted(os.listdir(folder)):
        if fn.endswith((".yml", ".yaml")):
            with open(os.path.join(folder, fn), encoding="utf-8") as f:
                parts.append(f.read())
    return "\n".join(parts)


def load_skips(path=SKIP):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if not r["path"] or not r["why"].strip():
            raise ValueError("skip row needs a path and a why: %r" % r)
    return rows


def skip_for(path, skips):
    """The first skip row that covers path: a leading-slash pattern matches anywhere, otherwise a prefix."""
    for r in skips:
        pat = r["path"]
        if (pat.startswith("/") and pat in "/" + path) or path.startswith(pat):
            return r
    return None


TEST_TOKEN = re.compile(r"[\w./-]*test_\w*\.py")
WORKDIR = re.compile(r"working-directory:\s*[\"']?([\w./-]+)")


def named_in_workflows(path, text):
    """A workflow names a test by its repo path, by folder/file when it cds into a parent first, or by a bare or
    relative name in a step that sets working-directory."""
    if path in text or "/".join(path.split("/")[-2:]) in text:
        return True
    tokens = set(TEST_TOKEN.findall(text))
    return any(os.path.normpath(os.path.join(wd, t)) == path for wd in set(WORKDIR.findall(text)) for t in tokens)


def plan(tests, text, skips):
    run, skipped = [], []
    for p in tests:
        if named_in_workflows(p, text):
            continue
        r = skip_for(p, skips)
        (skipped.append((p, r)) if r else run.append(p))
    return run, skipped


def command(path, repo=REPO):
    """Run from the repository root, as the workflows do (a few suites import siblings by repo path)."""
    with open(os.path.join(repo, path), encoding="utf-8") as f:
        body = f.read()
    # pytest only for a file of bare test functions or TestCases with no runner of its own; a file with a
    # __main__ block, or one that runs its checks at import time, runs as the script it was written as.
    script = "__main__" in body or not re.search(r"^(def test_|class \w+\(.*TestCase)", body, re.M)
    if script:
        return [sys.executable, path]
    return [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", path]


def attempt(path, cwd, timeout):
    cmd = command(path)
    if cwd != REPO:
        cmd = cmd[:-1] + [os.path.basename(path)]
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        return subprocess.CompletedProcess(cmd, 124, out, "timed out after %ss" % timeout)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", action="store_true", help="print the plan and exit")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args(argv)
    run, skipped = plan(tracked_tests() + load_extras(), workflow_text(), load_skips())
    if a.list:
        for p in run:
            print("run   %s" % p)
        for p, r in skipped:
            print("skip  %s  (%s: %s)" % (p, r["kind"], r["why"]))
        print("%d to run, %d skipped by rows/skip.csv" % (len(run), len(skipped)))
        return 0
    failed = []
    for p in run:
        t0 = time.time()
        res, where = attempt(p, REPO, a.timeout), ""
        if res.returncode:
            # Some older suites open their rows by a path relative to their own folder; try them there too.
            again = attempt(p, os.path.join(REPO, os.path.dirname(p)), a.timeout)
            if again.returncode == 0:
                res, where = again, " (from its folder)"
        tail = (res.stdout + res.stderr).strip().splitlines()[-1:] or [""]
        print("%s %5.1fs  %s%s  %s" % ("ok  " if res.returncode == 0 else "FAIL", time.time() - t0, p, where, tail[0][:120]))
        if res.returncode:
            failed.append((p, res.stdout + res.stderr))
    for p, log in failed:
        print("\n==== %s\n%s" % (p, log[-4000:]))
    print("\n%d run, %d failed, %d skipped by rows/skip.csv" % (len(run), len(failed), len(skipped)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
