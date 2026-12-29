"""Check that a ref shares this repository's history (rows/roots.csv, rule PS6).

    python3 tools/private-screen/roots.py [REF]     exit 0 if REF (default HEAD) holds the repository's first commit, 1 if not

A branch whose history doesn't start at the commit named in rows/roots.csv came from some other copy, and is refused.
So is a branch that holds a commit listed in rows/replaced.csv: those are no longer on master.
"""
import csv
import os
import re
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


def checked_commit(ref, cwd):
    if not ref or ref.startswith('-'):
        raise ValueError('invalid ref')
    return subprocess.run(['git', 'rev-parse', '--verify', '--end-of-options', ref + '^{commit}'],
                          cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def require_full_history(cwd):
    if subprocess.run(['git', 'rev-parse', '--is-shallow-repository'], cwd=cwd, check=True,
                      capture_output=True, text=True).stdout.strip() != 'false':
        raise ValueError('full history required')


def holds_replaced(ref='HEAD', cwd=None, shas=None):
    """Compare recorded IDs with the complete ancestry, including ref itself."""
    require_full_history(cwd)
    tip = checked_commit(ref, cwd)
    ids = set(replaced() if shas is None else shas)
    if any(not isinstance(sha, str) or not re.fullmatch(r'[0-9a-f]{40}', sha) or sha == '0' * 40 for sha in ids):
        raise ValueError('invalid replaced commit ID')
    # A clean branch can lack every replaced object. Walk its history so a broken
    # parent link still fails the check, even if the recorded object is absent.
    history = subprocess.run(['git', 'rev-list', tip, '--'], cwd=cwd, check=True,
                             capture_output=True, text=True).stdout
    return not ids.isdisjoint(history.splitlines())


def ref_roots(ref='HEAD', cwd=None):
    require_full_history(cwd)
    out = subprocess.run(['git', 'rev-list', '--max-parents=0', checked_commit(ref, cwd), '--'], capture_output=True, text=True, cwd=cwd,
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
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print('roots: cannot verify history: %s' % exc, file=sys.stderr)
        sys.exit(2)
