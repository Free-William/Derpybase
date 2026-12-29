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
    if not p:
        return []
    with open(p, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f, strict=True)
        fields = reader.fieldnames or []
        if not {'id', 'pattern'} <= set(fields) or len(set(fields)) != len(fields):
            raise ValueError('invalid rule columns')
        rules = []
        for r in reader:
            if None in r or not (r['id'] or '').strip() or not (r['pattern'] or '').strip():
                raise ValueError('invalid rule row')
            rules.append((r['id'], re.compile(r['pattern'], re.I)))
        if not rules:
            raise ValueError('empty screen')
        return rules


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
    for i, rel in enumerate(files if files is not None else tracked(root)):
        if any(rel.startswith(s) for s in skips):
            continue
        ids = [rid for rid, rx in rules if rx.search(rel)]
        label = 'path #%d (redacted)' % i if ids else rel
        hits.extend((label, 0, rid) for rid in ids)
        try:
            with open(os.path.join(root, rel), 'rb') as f:
                data = f.read()
        except OSError:
            if ids:
                continue  # the path hit already fails the run
            raise
        if data.startswith((b'\xff\xfe', b'\xfe\xff')):
            text = data.decode('utf-16', 'replace')
        elif b'\0' in data:
            if rel.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.zip', '.bin', '.pdf')):
                continue
            text = data.replace(b'\0', b'').decode('utf-8', 'replace')
        else:
            text = data.decode('utf-8', 'replace')
        hits.extend((label, n, rid) for n, rid in scan_text(text, rules))
    return hits


def scan_branches(rules, root=ROOT):
    out = subprocess.run(['git', '-C', root, 'ls-remote', '--heads', 'origin'], capture_output=True, text=True, check=True).stdout
    names = [l.split('refs/heads/', 1)[1] for l in out.splitlines() if 'refs/heads/' in l]
    return [('branch #%d' % i, 0, rid) for i, b in enumerate(sorted(names)) for rid, rx in rules if rx.search(b)]


def main(argv):
    try:
        return run(argv)
    except (OSError, ValueError, OverflowError, re.error, csv.Error, subprocess.CalledProcessError):
        print('private screen: configuration or scan failed', file=sys.stderr)
        return 2


def run(argv):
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
