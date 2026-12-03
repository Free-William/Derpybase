# SPDX-License-Identifier: Apache-2.0
"""Can the coordination tests fail? Each mutation breaks one rule in a copy of ledger.py; the suite must fail.

  python coordination/mutations.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))

MUTATIONS = [
    ("Order by file id before server time",
     'return (r["created"], r["drive_id"])', 'return (r["drive_id"], r["created"])'),
    ("Labels ignore the series",
     'k = (p["series"], int(p["number"]))\n        seen[k]', 'k = ("all", int(p["number"]))\n        seen[k]'),
    ("Next number ignores claims",
     'for r in list(posts) + list(claims) if', 'for r in list(posts) if'),
    ("The claim winner is the latest, not the earliest",
     "return min(mine, key=order_key) if mine else None", "return max(mine, key=order_key) if mine else None"),
    ("Claim without verifying",
     '        if w and w["nonce"] == nonce:\n            return n', '        return n'),
    ("A lease runs past its expiry",
     'ts(l["created"]) <= now < ts(l["until"])', 'ts(l["created"]) <= now'),
    ("A release is ignored",
     'and not (rel and rel <= now)', 'and True'),
    ("No cap on lease length",
     "if until - start > datetime.timedelta(hours=MAX_LEASE_HOURS):", "if False:"),
    ("The latest lease holds",
     "live.sort(key=order_key)", "live.sort(key=order_key, reverse=True)"),
    ("The owner may check their own work",
     "        if o in (f, i):\n", "        if False:\n"),
    ("Same-family checkers pass",
     'if agents[o].get("family") in fams and len(fams) == 1:', "if False:"),
    ("The steward keeps any duty",
     'if o == "agent:steward" and d.get("needs_sandbox") != "yes":', "if False:"),
    ("No owner load cap", "if n > MAX_OPEN_DUTIES:", "if False:"),
    ("No checker load cap", "if n > MAX_OPEN_CHECKS:", "if False:"),
    ("A missing checker passes", "if not f or not i:", "if False:"),
    ("Receipts trust the claimed source",
     'ok = r.get("source_sha256") == r["sha256"]', "ok = True"),
    ("Held rows don't stop the build", "    if held:\n        raise Stop", "    if False:\n        raise Stop"),
    ("A diverged view is overwritten",
     'if any(s.startswith(path + " (diverged") for s in stale):', "if False:"),
    ("Stale views pass --check", "return 1 if (stale or probs) else 0", "return 1 if probs else 0"),
]


def main():
    src = open(os.path.join(HERE, "ledger.py")).read()
    survived = []
    for name, old, new in MUTATIONS:
        if src.count(old) != 1:
            print("BROKEN MUTATION (pattern found %d times): %s" % (src.count(old), name))
            survived.append(name)
            continue
        d = tempfile.mkdtemp()
        shutil.copytree(os.path.join(ROOT, "kernel"), os.path.join(d, "kernel"))
        shutil.copytree(HERE, os.path.join(d, "coordination"), ignore=shutil.ignore_patterns("__pycache__"))
        open(os.path.join(d, "coordination", "ledger.py"), "w").write(src.replace(old, new))
        p = subprocess.run([sys.executable, os.path.join(d, "coordination", "test_ledger.py")],
                           capture_output=True, text=True, timeout=300)
        failed = [l.strip() for l in p.stdout.splitlines() if l.strip().startswith("FAIL")]
        killed = p.returncode != 0
        print("%-55s %s" % (name, (("killed (%d checks failed)" % len(failed)) if failed else "killed (the suite stopped)") if killed else "SURVIVED"))
        if not killed:
            survived.append(name)
        shutil.rmtree(d)
    print("\n%d of %d mutations killed" % (len(MUTATIONS) - len(survived), len(MUTATIONS)))
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
