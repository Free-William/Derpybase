# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Can the generator's witness tests fail? Run `python team/project/mutations.py` to find out (spec 13.3).

Each mutation is one deliberate break, written as an exact text replacement in build_project.py. For each, the script
copies what the generator reads (team/project/, the kernel, the hand-kept files that carry spans, and the documents the
blind brief pins) into a fresh temporary folder, applies that one break, runs test_project.py there, and counts the
failed checks. Nothing in the repository is changed. A mutation passes when the suite fails; the script exits non-zero
if any mutation survives, or if a replacement no longer matches the source exactly once.

The sixteen breaks follow the table in team/project/README.md, which draft 2 applied by hand on 2026-12-01; draft 3 scripts
them so anyone can rerun them.
"""
import csv
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))

# (name, exact text in build_project.py, replacement)
MUTATIONS = [
    ("Ignore the item's version",
     'cur = lambda a: not ver or a.get("on_version") == ver', 'cur = lambda a: True'),
    ("Count the owner's own check as independent",
     'and a.get("by") not in owners and any(', 'and any('),
    ("Let an old build lift a new version",
     'if r and (any(a["kind"] == "built" for _, a in now) or passing_runs):',
     'if r and (any(a["kind"] == "built" for _, a in evs) or passing_runs):'),
    ("Let an old \"opened\" record lift a new version",
     'if r == 4 and any(a["kind"] == "opened" for _, a in now):', 'if r == 4 and any(a["kind"] == "opened" for _, a in evs):'),
    ("Count an unclosed acceptance \"with changes\"",
     '(a.get("result") == "accepted-with-changes" and a.get("closed_by"))', '(a.get("result") == "accepted-with-changes")'),
    ("Ignore exclude rules",
     'if a.get("effect") == "exclude-sensitivity" and sens in a.get("match", "").split():', 'if False:'),
    ("Treat a row with no sensitivity as visible",
     '        if not sens:\n            return False, "rule:deny-unrecorded"', '        if False:\n            pass'),
    ("Ignore allow-list rules",
     'allow = [r for r in self.rules if self.state.ents[r].get("effect") == "allow-kinds"]', 'allow = []'),
    ("Leak check never fires",
     'leaks = []\n    for path, text in outs.items():', 'leaks = []\n    for path, text in {}.items():'),
    ("Leak check skips generated spans",
     'leaks = []\n    for path, text in outs.items():', 'leaks = []\n    for path, text in [(p, t) for p, t in outs.items() if "#" not in p]:'),
    ("References never checked",
     '    bad = []\n    for eid, attrs in sorted(state.ents.items()):', '    bad = []\n    for eid, attrs in []:'),
    ("A hand edit reads as stale",
     '            res[path] = "diverged"', '            res[path] = "stale"'),
    ("An untracked page reads as stale",
     'res[path] = "untracked"   #', 'res[path] = "stale"   #'),
    ("The index records ids the audience can't see",
     'deps = [d for d in rd.deps if d[0] != "entity" or probe.visible(d[1])[0]]', 'deps = list(rd.deps)'),
    ("Decision acceptance ignores the validators list",
     'if r >= 2 and need and not info["awaiting"]:', 'if r >= 2:'),
    ("The clock dependency not recorded",
     '        self.deps.add(("clock",))\n        return self.state.as_of', '        return self.state.as_of'),
]


def needed_files():
    """What a build reads outside team/project/: the kernel, the files that carry spans, and the pinned documents."""
    files = set(glob.glob(os.path.join(ROOT, "kernel", "*.py")))
    sys.path.insert(0, HERE)
    import build_project as bp
    files |= {os.path.join(ROOT, f) for f in bp.HOSTS}
    for path in glob.glob(os.path.join(HERE, "batches", "*", "documents.csv")):
        with open(path, encoding="utf-8", newline="") as fh:
            files |= {os.path.join(ROOT, r["path"]) for r in csv.DictReader(fh) if r.get("path")}
    return sorted(f for f in files if os.path.isfile(f))


def run_suite(folder):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    p = subprocess.run([sys.executable, "-E", "-s", "-B", os.path.join("project", "test_project.py")], cwd=folder, env=env,
                       capture_output=True, text=True, timeout=1800)
    m = re.search(r"(\d+) tests, (\d+) checks, (\d+) failed", p.stdout)
    if not m:   # the suite didn't finish: never counted as a kill
        return (0, 0, -1, p.returncode)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), p.returncode)


def main():
    src = open(os.path.join(HERE, "build_project.py"), encoding="utf-8").read()
    problems, rows = [], []
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(HERE, os.path.join(tmp, "team", "project"), ignore=shutil.ignore_patterns("__pycache__"))
        for f in needed_files():
            dest = os.path.join(tmp, os.path.relpath(f, ROOT))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy(f, dest)
        target = os.path.join(tmp, "team", "project", "build_project.py")
        tests, checks, failed, code = run_suite(tmp)
        print("Unmutated: %d tests, %d checks, %d failed" % (tests, checks, failed))
        if failed != 0 or checks == 0 or code != 0:
            problems.append("the unmutated suite must pass")
        for name, old, new in MUTATIONS:
            if src.count(old) != 1:
                problems.append("%s: its text matches %d times, not once" % (name, src.count(old)))
                continue
            open(target, "w", encoding="utf-8").write(src.replace(old, new))
            _, _, mfailed, code = run_suite(tmp)
            rows.append((name, mfailed))
            if mfailed < 0:
                problems.append("%s: the suite didn't finish, so this isn't a kill" % name)
            elif mfailed == 0 or code == 0:
                problems.append("%s: survived (no check failed, or the suite exited 0)" % name)
        open(target, "w", encoding="utf-8").write(src)
    print()
    print("| Mutation | Checks that failed |")
    print("|---|---|")
    for name, mfailed in rows:
        print("| %s | %s |" % (name, mfailed if mfailed >= 0 else "suite did not finish"))
    print()
    print("%d mutations, %d killed, %d problems" % (len(MUTATIONS), sum(1 for r in rows if r[1] > 0), len(problems)))
    for p in problems:
        print("PROBLEM " + p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
