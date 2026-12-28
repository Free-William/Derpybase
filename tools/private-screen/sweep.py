"""List every branch that does not share this repository's history (rule PS7), so the branch-sweep workflow can delete it.

    python3 tools/private-screen/sweep.py [PREFIX]

Reads every ref under PREFIX (default refs/remotes/origin/) and prints one branch name per line for each ref that
roots.py refuses, leaving out rows/protect.csv. The workflow runs from master on a
schedule, so it never depends on what the pushed branch's own tree holds.
"""
import csv
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roots  # noqa: E402


def protected():
    with open(os.path.join(HERE, 'rows', 'protect.csv'), newline='', encoding='utf-8') as f:
        return {r['branch'] for r in csv.DictReader(f)}


def refs(prefix, cwd=None):
    out = subprocess.run(['git', 'for-each-ref', '--format=%(refname)', prefix], capture_output=True, text=True,
                         cwd=cwd, check=True).stdout
    return [r for r in out.split() if not r.endswith('/HEAD')]


def failing(prefix='refs/remotes/origin/', cwd=None, shas=None):
    """Every branch (outside rows/protect.csv) that doesn't share the history or holds a replaced commit."""
    current, keep = roots.roots(), protected()
    out = []
    for ref in refs(prefix, cwd):
        name = ref[len(prefix):]
        if name in keep:
            continue
        if roots.verdict(roots.ref_roots(ref, cwd), current) != 'ok' or roots.holds_replaced(ref, cwd, shas):
            out.append(name)
    return out


def to_delete(prefix='refs/remotes/origin/', cwd=None, open_prs=(), shas=None):
    """(delete, report): failing branches with no open pull request are deleted; those with one are only reported,
    so a person's open work is never closed by the sweep."""
    bad = failing(prefix, cwd, shas)
    return [b for b in bad if b not in open_prs], [b for b in bad if b in open_prs]


if __name__ == '__main__':
    # usage: sweep.py [OPEN_PR_BRANCHES_FILE]  -> "delete <branch>" and "report <branch>" lines
    open_prs = set()
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        open_prs = set(open(sys.argv[1], encoding='utf-8').read().split())
    gone, kept = to_delete(open_prs=open_prs)
    print('\n'.join(['delete ' + b for b in gone] + ['report ' + b for b in kept]))
