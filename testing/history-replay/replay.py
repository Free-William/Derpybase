# SPDX-License-Identifier: Apache-2.0
"""B24. Rebuild in a scratch tree. Compare keyed rows, plus both rendered views."""
import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE = Path('modules/history')
KEYS = {'ideas.csv': ('item',), 'action.csv': ('thread',), 'origins.csv': ('kind', 'ref')}
PAGES = ('HISTORY.md', 'history.html')
EXTERNAL = ['modules/forks/rows/log.csv', 'modules/process-log/rows/changes.csv',
            'modules/terrain/rows/nodes.csv', 'semantic-layer/ux/feel/feel.css',
            'semantic-layer/ux/feel/feel.js', 'semantic-layer/ux/pagekit/pagekit.py']
MARK = ' Replay witness 314159.'
GUIDE_KEY = 'Reading order'


def keyed(path):
    rows = {}
    with path.open(encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        columns = reader.fieldnames
        for row in reader:
            key = tuple(row[c] for c in KEYS[path.name])
            if not all(key) or key in rows or None in row or None in row.values():
                raise ValueError(f'Invalid key or row in {path.name} at line {reader.line_num}')
            rows[key] = row
    return columns, rows


def snapshot(folder):
    return {**{name: keyed(folder / name) for name in KEYS},
            **{name: (folder / name).read_text(encoding='utf-8') for name in PAGES}}


def delta(a, b):
    return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))


def compare(a, b):
    report = {}
    for k in delta(a, b):
        if k in KEYS:
            old, new = a[k][1], b[k][1]
            report[k] = dict(added=len(new.keys()-old.keys()), removed=len(old.keys()-new.keys()),
                             changed=sum(old[i] != new[i] for i in old.keys() & new.keys()),
                             schema=a[k][0] != b[k][0])
        else:
            report[k] = 'different'
    return report


def build(tree):
    base = tree / MODULE
    subprocess.run([sys.executable, '-X', 'utf8', str(base / 'history.py'), 'build'],
                   cwd=tree, stdout=subprocess.DEVNULL, check=True)
    folder = base / 'views'
    if {p.name for p in folder.iterdir() if p.is_file()} != set(KEYS) | set(PAGES):
        raise ValueError('Output contract changed. Review the expected files.')
    return snapshot(folder)


def change_guide(path):
    with path.open(encoding='utf-8', newline='') as f:
        data = list(csv.DictReader(f))
    match, = [r for r in data if r['key'] == GUIDE_KEY]
    original = match['text']
    match['text'] += MARK
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['key', 'text'])
        writer.writeheader()
        writer.writerows(data)
    return original


def replay(tree):
    base = tree / MODULE
    shutil.copytree(ROOT / MODULE / 'rows', base / 'rows')
    for rel in [*EXTERNAL, MODULE / 'history.py', MODULE / 'page.html']:
        target = tree / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, target)
    first = build(tree)
    # Only the test's own scratch output directory is disposable.
    with tempfile.TemporaryDirectory(dir=tree) as discard:
        (base / 'views').rename(Path(discard) / 'discarded')
    second = build(tree)
    if first != second:
        raise ValueError(f'Rebuild drift: {compare(first, second)}')
    guide = base / 'rows/guide.csv'
    old = guide.read_bytes()
    original = change_guide(guide)
    third = build(tree)
    if delta(second, third) != sorted(PAGES):
        raise ValueError(f'Unexpected propagation: {compare(second, third)}')
    for name in PAGES:
        if third[name].count(MARK) != 1 or third[name].replace(MARK, '') != second[name]:
            raise ValueError(f'Unexpected secondary edit in {name}')
    if original + MARK not in third['HISTORY.md']:
        raise ValueError('Changed text did not reach the expected guide paragraph')
    data, _ = json.JSONDecoder().raw_decode(third['history.html'].split('const D=', 1)[1])
    guide_row, = [r for r in data['guide'] if r['key'] == GUIDE_KEY]
    if guide_row['text'] != original + MARK:
        raise ValueError('The embedded guide row changed at the wrong key')
    guide.write_bytes(old)
    if build(tree) != first:
        raise ValueError('Restoring the input did not restore all five outputs')
    return dict(keys={k: len(first[k][1]) for k in KEYS}, rebuild='identical',
                change=GUIDE_KEY, affected=sorted(PAGES), restored='identical',
                checkout_drift=compare(snapshot(ROOT / MODULE / 'views'), first))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-current', action='store_true', help='also fail for stale checked-in views')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='history-replay-') as tmp:
        result = replay(Path(tmp))
    print(json.dumps(result, indent=2))
    sys.exit(int(args.check_current and bool(result['checkout_drift'])))
