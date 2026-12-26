# SPDX-License-Identifier: Apache-2.0
"""Can the coordination tests fail? Each mutation breaks one rule in a copy of ledger.py; the suite must fail.

  python team/coordination/mutations.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))

MUTATIONS = [
    ("Order by file id before server time",
     'return (ts(r["created"]), r["drive_id"])', 'return (r["drive_id"], ts(r["created"]))'),
    ("Compare server times as text",
     'return (ts(r["created"]), r["drive_id"])', 'return (r["created"], r["drive_id"])'),
    ("Labels ignore the series",
     'used.add((p["series"], lab))', 'used.add(("all", lab))'),
    ("Published labels are recomputed",
     '        if p.get("label"):\n            out[p["id"]]', '        if False:\n            out[p["id"]]'),
    ("Next number ignores claims",
     'for r in list(posts) + list(claims) if', 'for r in list(posts) if'),
    ("The claim winner is the latest, not the earliest",
     "return min(mine, key=order_key) if mine else None", "return max(mine, key=order_key) if mine else None"),
    ("A claim beats an earlier post",
     'mine += [dict(p, kind="post")', 'mine += [] and [dict(p, kind="post")'),
    ("Claim without verifying",
     '        if w and w.get("nonce") == nonce:\n            return n', '        return n'),
    ("The folder bus orders by file time",
     'rec = parse_name(name, "%012d" % (i + 1), name.split(SEP)[-1])',
     'rec = parse_name(name, "%012d" % int(os.stat(self.log).st_mtime), name.split(SEP)[-1])'),
    ("A lease runs past its expiry",
     'ts(l["created"]) <= now < ts(l["until"])', 'ts(l["created"]) <= now'),
    ("A release is ignored",
     'and not (rel is not None and rel <= now)', 'and True'),
    ("The last release read counts", 'min(t, released.get(r["nonce"], t))', 't'),
    ("A release before its lease counts", ' or ts(r["created"]) <= ts(l["created"])', ''),
    ("Anyone's release counts", ' or r.get("holder") != l["holder"]', ''),
    ("No cap on lease length",
     "until - start > datetime.timedelta(hours=MAX_LEASE_HOURS):", "False:"),
    ("A lease may end before it starts", "    if until <= start:\n", "    if False:\n"),
    ("The latest lease holds",
     "live.sort(key=order_key)", "live.sort(key=order_key, reverse=True)"),
    ("The owner may check their own work",
     "        if o in (f, i):\n", "        if False:\n"),
    ("Same-family checkers pass",
     'if agents[o].get("family") in fams and len(fams) == 1:', "if False:"),
    ("The steward keeps any duty",
     'if o == "agent:steward" and d.get("needs_sandbox") != "yes" and d.get("state") == "open":', "if False:"),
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
        shutil.copytree(HERE, os.path.join(d, "team", "coordination"), ignore=shutil.ignore_patterns("__pycache__"))
        open(os.path.join(d, "team", "coordination", "ledger.py"), "w").write(src.replace(old, new))
        p = subprocess.run([sys.executable, os.path.join(d, "team", "coordination", "test_ledger.py")],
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
