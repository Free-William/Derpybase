"""List every branch built on the retired history (rule PS7), so the branch-sweep workflow can delete it.

    python3 tools/private-screen/sweep.py [PREFIX]

Reads every ref under PREFIX (default refs/remotes/origin/) and prints one branch name per line for each ref that
roots.py refuses ('retired' or 'unrelated'), leaving out rows/protect.csv. The workflow runs from master on a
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


def to_delete(prefix='refs/remotes/origin/', cwd=None):
    current, retired, keep = roots.roots('current'), roots.roots('retired'), protected()
    out = []
    for ref in refs(prefix, cwd):
        name = ref[len(prefix):]
        if name in keep:
            continue
        if roots.verdict(roots.ref_roots(ref, cwd), current, retired) != 'ok':
            out.append(name)
    return out


if __name__ == '__main__':
    print('\n'.join(to_delete(*sys.argv[1:2])))
