#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The pull-request counts EVIDENCE.md quotes, as one dated row (audit3 CW-P2-12).

GitHub's list of pull requests, cut at a master commit's time, gives: opened, merged, and merged from the other
families' branches (head ref box/...). The row goes into pr_counts.csv with the commit it was cut at, so the numbers
stay true for that commit instead of drifting. Needs the gh CLI, signed in.

  python tools/mutation-totals/pr_counts.py --commit 0e816ab5 [--write]
"""
import csv
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "pr_counts.csv")
REPO = "Free-William/Derpybase"


def count(prs, cut):
    """prs: dicts with created_at, merged_at ('' or None if not merged) and head (ref name); cut: ISO time, UTC."""
    opened = [p for p in prs if p["created_at"] <= cut]
    merged = [p for p in opened if p.get("merged_at") and p["merged_at"] <= cut]
    return {"opened": len(opened), "merged": len(merged),
            "merged_from_box": sum(1 for p in merged if p["head"].startswith("box/"))}


def fetch():
    out = subprocess.run(["gh", "api", "--paginate", "repos/%s/pulls?state=all&per_page=100" % REPO, "--jq",
                          ".[] | {created_at, merged_at, head: .head.ref}"], capture_output=True, text=True, check=True)
    return [json.loads(l) for l in out.stdout.splitlines() if l.strip()]


def main(argv):
    commit = argv[argv.index("--commit") + 1]
    cut = subprocess.run(["git", "log", "-1", "--format=%cd", "--date=format-local:%Y-%m-%dT%H:%M:%SZ", commit],
                         capture_output=True, text=True, check=True, env=dict(os.environ, TZ="UTC")).stdout.strip()
    row = {"commit": commit[:8], "cut_utc": cut, **count(fetch(), cut)}
    print(row)
    if "--write" in argv:
        with open(OUT, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(row), lineterminator="\n")
            w.writeheader()
            w.writerow(row)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
