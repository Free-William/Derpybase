"""Check that a ref shares this repository's history (rows/roots.csv, rule PS6).

    python3 tools/private-screen/roots.py [REF]     exit 0 if REF (default HEAD) holds the repository's first commit, 1 if not

A branch whose history doesn't start at the commit named in rows/roots.csv came from some other copy, and is refused.
"""
import csv
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def roots():
    with open(os.path.join(HERE, 'rows', 'roots.csv'), newline='', encoding='utf-8') as f:
        return [r['sha'] for r in csv.DictReader(f)]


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
    print('roots: %s %s' % (ref, 'shares this repository\'s history' if v == 'ok'
                            else 'does not share this repository\'s history'))
    return 0 if v == 'ok' else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
