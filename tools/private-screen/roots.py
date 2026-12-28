"""Refuse a branch built on the history from before the 2026-12-28 cleanup (rows/roots.csv, rule PS6).

    python3 tools/private-screen/roots.py [REF]     exit 0 if REF (default HEAD) sits on the current history, 1 if not

A ref whose history holds a 'retired' root carries the old, unfiltered history. A ref that holds no 'current'
root is refused too, so an unrelated history can't slip in either.
"""
import csv
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def roots(kind):
    with open(os.path.join(HERE, 'rows', 'roots.csv'), newline='', encoding='utf-8') as f:
        return [r['sha'] for r in csv.DictReader(f) if r['kind'] == kind]


def ref_roots(ref='HEAD', cwd=None):
    out = subprocess.run(['git', 'rev-list', '--max-parents=0', ref], capture_output=True, text=True, cwd=cwd,
                         check=True).stdout
    return set(out.split())


def verdict(found, current, retired):
    """'retired' if any retired root is in found, 'unrelated' if no current root is, else 'ok'."""
    if found & set(retired):
        return 'retired'
    if not found & set(current):
        return 'unrelated'
    return 'ok'


def main(argv):
    ref = argv[0] if argv else 'HEAD'
    v = verdict(ref_roots(ref), roots('current'), roots('retired'))
    print('roots: %s is %s' % (ref, {'ok': 'on the current history',
                                      'retired': 'built on the retired history from before the cleanup',
                                      'unrelated': 'not built on this repository\'s history'}[v]))
    return 0 if v == 'ok' else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
