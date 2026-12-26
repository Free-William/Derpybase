#!/usr/bin/env python3
"""Run every tracked test_*.py that no CI workflow names (see README.md). Skips come from rows/skip.csv."""
import argparse
import ast
import csv
import os
import posixpath
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SKIP = os.path.join(HERE, "rows", "skip.csv")
WORKFLOWS = os.path.join(REPO, ".github", "workflows")


def tracked_tests(repo=REPO):
    out = subprocess.run(["git", "ls-files", "*test_*.py"], cwd=repo, capture_output=True, text=True, check=True)
    return sorted(p for p in out.stdout.splitlines() if os.path.basename(p).startswith("test_"))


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


# A test file named in a step: a token with nothing path-like before it (so "layer/test_layer.py" inside
# "tools/code-layer/test_layer.py" is not a match), resolved against that step's working-directory and any cd in it.
TEST_TOKEN = re.compile(r"(?<![\w./-])[\w./-]*test_\w*\.py")
WORKDIR = re.compile(r"working-directory:\s*[\"']?([\w./-]+)")
# python -m unittest test_x: module names count only as arguments of unittest itself (not pytest's -k or ::name,
# not unittest's own -k pattern), up to the end of that command.
UNITTEST_ARGS = re.compile(r"-m\s+unittest\b([^&|;\n]*)")
TEST_MODULE = re.compile(r"(?<![\w./:-])(?<!-k )test_\w+(?![\w./:-])")
CD = re.compile(r"(?<![\w-])cd\s+[\"']?([\w./-]+)")
COMMENT = re.compile(r"(^|\s)#.*$")
STEP = re.compile(r"\s*- ")


def steps(text):
    """Split workflow text into list items (steps, mostly), with YAML and shell comments dropped."""
    out, cur = [], []
    for line in text.splitlines():
        line = COMMENT.sub("", line)
        if STEP.match(line) and cur:
            out.append("\n".join(cur))
            cur = []
        cur.append(line)
    if cur:
        out.append("\n".join(cur))
    return out


def named_in_workflows(path, text):
    """A workflow names a test by its repo path, or by a path relative to the folder the step is in at that
    point: its working-directory, then each cd in order. Paths compare in git's forward-slash form on every OS."""
    for step in steps(text):
        modules = [(u.start(1) + m.start(), m.group(0) + ".py") for u in UNITTEST_ARGS.finditer(step)
                   for m in TEST_MODULE.finditer(u.group(1))]
        if not (TEST_TOKEN.search(step) or modules):
            continue
        here = (WORKDIR.findall(step) or [""])[0]
        events = sorted([(m.start(), "cd", m.group(1)) for m in CD.finditer(step)] +
                        [(m.start(), "test", m.group(0)) for m in TEST_TOKEN.finditer(step)] +
                        [(at, "test", name) for at, name in modules])
        for _, kind, value in events:
            if kind == "cd":
                here = posixpath.normpath(posixpath.join(here, value))
            elif posixpath.normpath(posixpath.join(here, value)) == path:
                return True
    return False


def plan(tests, text, skips):
    run, skipped = [], []
    for p in tests:
        if named_in_workflows(p, text):
            continue
        r = skip_for(p, skips)
        (skipped.append((p, r)) if r else run.append(p))
    return run, skipped


MAIN = re.compile(r"""^if\s+__name__\s*==\s*['"]__main__['"]\s*:(.*)""", re.M | re.S)
UNITTEST_MAIN = re.compile(r"unittest\.main")
PYTEST_MAIN = re.compile(r"pytest\.main")


def referenced(body):
    """Names the code itself uses (calls, lists of tests, getattr strings), so a comment or docstring that only
    mentions a test does not count as running it."""
    try:
        tree = ast.parse(body)
    except SyntaxError:
        return set()
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            out.add(node.id)
        elif isinstance(node, ast.Attribute):
            out.add(node.attr)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith("test_"):
            out.add(node.value)
    return out


def commands(path, repo=REPO):
    """How to run a file, from the repository root as the workflows do. A file with its own __main__ block, or
    one that checks at import time, runs as the script it was written as. pytest also runs it when the script
    would leave tests out: a test function the file never calls, or TestCases with no unittest/pytest runner."""
    with open(os.path.join(repo, path), encoding="utf-8") as f:
        body = f.read()
    main = MAIN.search(body)
    funcs = re.findall(r"^def (test_\w+)", body, re.M)
    cases = re.search(r"^class \w+\(.*TestCase", body, re.M)
    if not main:
        script, pytest = not (funcs or cases), bool(funcs or cases)
    else:
        block = main.group(1)
        uncalled = [n for n in funcs if n not in referenced(body)]
        runs_cases = UNITTEST_MAIN.search(block) or PYTEST_MAIN.search(block)
        script, pytest = True, bool(not PYTEST_MAIN.search(block) and (uncalled or (cases and not runs_cases)))
    out = []
    if script:
        out.append([sys.executable, path])
    if pytest:
        out.append([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", path])
    return out


def attempt(path, cwd, timeout):
    """Run each command for path in cwd; the first failure is the result. pytest's "no tests collected" (5)
    counts as a pass, since the script run already covered the file."""
    res = None
    for cmd in commands(path):
        if cwd != REPO:
            cmd = cmd[:-1] + [os.path.basename(path)]
        try:
            res = subprocess.run(cmd, cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL, text=True, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            return subprocess.CompletedProcess(cmd, 124, out, "timed out after %ss" % timeout)
        if res.returncode == 5 and "pytest" in cmd:
            res = subprocess.CompletedProcess(cmd, 0, res.stdout, res.stderr)
        if res.returncode:
            return res
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", action="store_true", help="print the plan and exit")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args(argv)
    run, skipped = plan(tracked_tests(), workflow_text(), load_skips())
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
