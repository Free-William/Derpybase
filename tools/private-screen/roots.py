"""Check that a ref shares this repository's history (rows/roots.csv, rule PS6).

    python3 tools/private-screen/roots.py [REF]     exit 0 if REF (default HEAD) holds the repository's first commit, 1 if not

A branch whose history doesn't start at the commit named in rows/roots.csv came from some other copy, and is refused.
So is a branch that holds a commit listed in rows/replaced.csv: those are no longer on master.
"""
import csv
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def roots():
    with open(os.path.join(HERE, 'rows', 'roots.csv'), newline='', encoding='utf-8') as f:
        return [r['sha'] for r in csv.DictReader(f)]


def replaced():
    path = os.path.join(HERE, 'rows', 'replaced.csv')
    if not os.path.exists(path):
        return []
    with open(path, newline='', encoding='utf-8') as f:
        return [r['sha'] for r in csv.DictReader(f)]


def holds_replaced(ref='HEAD', cwd=None, shas=None):
    """True if ref's history holds any commit in rows/replaced.csv."""
    for sha in (replaced() if shas is None else shas):
        r = subprocess.run(['git', 'merge-base', '--is-ancestor', sha, ref], capture_output=True, cwd=cwd)
        if r.returncode == 0:
            return True
    return False


def ref_roots(ref='HEAD', cwd=None):
    out = subprocess.run(['git', 'rev-list', '--max-parents=0', ref], capture_output=True, text=True, cwd=cwd,
                         check=True).stdout
    return set(out.split())


def verdict(found, current):
    """'ok' if found holds every root and nothing else, else 'unrelated'."""
    return 'ok' if found and found <= set(current) else 'unrelated'


def main(argv):
    ref = argv[0] if argv else 'HEAD'
    v = verdict(ref_roots(ref), roots())
    if v == 'ok' and holds_replaced(ref):
        v = 'replaced'
    print('roots: %s %s' % (ref, {'ok': 'shares this repository\'s history',
                                  'unrelated': 'does not share this repository\'s history',
                                  'replaced': 'holds a commit that is no longer on master (rows/replaced.csv)'}[v]))
    return 0 if v == 'ok' else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
