"""Scan the repository for private terms (rules in rows/rules.csv).

    DERPY_PRIVATE_SCREEN=/path/to/private-screen.csv python3 tools/private-screen/screen.py [--branches]

The terms come from the private file only (PS1). A hit prints path:line and the screen row's id, never the text
(PS3). With --branches, the remote branch names are scanned too (PS2).
"""
import csv
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))


def rows(name):
    with open(os.path.join(HERE, 'rows', name + '.csv'), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def private_rules(path=None):
    """[(id, compiled pattern)] from the file DERPY_PRIVATE_SCREEN names, or [] when there is none (PS4)."""
    p = path if path is not None else os.environ.get('DERPY_PRIVATE_SCREEN', '')
    if not p or not os.path.exists(p):
        return []
    with open(p, newline='', encoding='utf-8') as f:
        return [(r['id'], re.compile(r['pattern'], re.I)) for r in csv.DictReader(f) if r.get('pattern')]


def tracked(root=ROOT):
    out = subprocess.run(['git', '-C', root, 'ls-files', '-z'], capture_output=True, check=True).stdout
    return [p for p in out.decode('utf-8', 'replace').split('\0') if p]


def scan_text(text, rules):
    """[(line number, screen id)] for every line any rule matches."""
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for rid, rx in rules:
            if rx.search(line):
                hits.append((n, rid))
    return hits


def scan_tree(rules, root=ROOT, files=None, skips=None):
    skips = [s['path_prefix'] for s in (skips if skips is not None else rows('skip'))]
    hits = []
    for rel in (files if files is not None else tracked(root)):
        if any(rel.startswith(s) for s in skips):
            continue
        try:
            with open(os.path.join(root, rel), 'rb') as f:
                data = f.read()
        except OSError:
            continue
        if b'\0' in data[:8192]:
            continue  # binary
        for n, rid in scan_text(data.decode('utf-8', 'replace'), rules):
            hits.append((rel, n, rid))
        for rid, rx in rules:  # the path itself
            if rx.search(rel):
                hits.append((rel, 0, rid))
    return hits


def scan_branches(rules, root=ROOT):
    out = subprocess.run(['git', '-C', root, 'ls-remote', '--heads', 'origin'], capture_output=True, text=True).stdout
    names = [l.split('refs/heads/', 1)[1] for l in out.splitlines() if 'refs/heads/' in l]
    return [('branch #%d' % i, 0, rid) for i, b in enumerate(sorted(names)) for rid, rx in rules if rx.search(b)]


def main(argv):
    rules = private_rules()
    if not rules:
        print('private screen: no DERPY_PRIVATE_SCREEN file here, nothing to scan (PS4)')
        return 0
    hits = scan_tree(rules)
    if '--branches' in argv:
        hits += scan_branches(rules)
    for path, n, rid in hits:
        print('%s:%d: %s' % (path, n, rid))  # never the text (PS3)
    print('private screen: %d rules, %d hits' % (len(rules), len(hits)))
    return 1 if hits else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
