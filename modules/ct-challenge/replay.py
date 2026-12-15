"""Run from a clone containing both pinned refs. No inference or downloads."""
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

os.chdir(Path(__file__).resolve().parent)
language = 'c54c1f1de6f7380b5432f23766e6884185d2a111'
carry = '8c82d7cff179e06729ffde4a0186c33242173cd0'
root = 'modules/derpy-language/'
trial = 'modules/carry/trials/t5/'


def git(*args):
    return subprocess.check_output(['git', *args]).decode()


def table(text):
    return list(csv.DictReader(text.splitlines()))


def save(name, rows):
    with open(name, 'w', newline='', encoding='utf8') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerows(rows)


def endpoints(pair):
    return pair['input'], pair['output']


def audit():
    slices = root + 'views/slices/'
    summary = [['scope', 'test', 'train', 'inverse', 'inverse_only_removed',
                'endpoint_removed', 'inverse_after', 'plan_test']]
    distinct, exposed = set(), set()
    manifest = [['file', 'line', 'action']]
    for item in table(git('show', language + ':' + slices + 'slices.csv')):
        name = item['file']
        pairs = list(map(json.loads, git('show', language + ':' + slices + name).splitlines()))
        test = [p for p in pairs if p['split'] == 'test']
        train = [p for p in pairs if p['split'] == 'train']
        assert len(test) + len(train) == len(pairs)
        reverse = {endpoints(p)[::-1] for p in test}
        blocked = {x for pair in reverse for x in pair}
        kept = []
        for line, p in enumerate(pairs, 1):
            if p['split'] == 'train':
                if blocked.intersection(endpoints(p)):
                    manifest.append([name, line, 'quarantine'])
                else:
                    kept.append(p)

        def hits(pool):
            available = set(map(endpoints, pool))
            return sum(endpoints(p)[::-1] in available for p in test)

        available = set(map(endpoints, train))
        distinct.update(map(endpoints, test))
        exposed.update(endpoints(p) for p in test if endpoints(p)[::-1] in available)
        assert not hits(kept)
        summary.append([item['scope'], len(test), len(train), hits(train),
                        sum(endpoints(p) in reverse for p in train), len(train)-len(kept),
                        hits(kept), sum(p['task'] == 'plan' for p in test)])
    save('audit.csv', summary)
    save('exclude.csv', manifest)
    print("Distinct exposed / test", len(exposed), len(distinct))
    print('Row totals', list(map(sum, zip(*(row[1:] for row in summary[1:])))))


def replay():
    def read(name):
        return git('show', carry + ':' + trial + name)

    for line in read('sealed.sha256').splitlines():
        digest, name = line.split()
        assert hashlib.sha256(read(name).encode()).hexdigest() == digest
    grades = table(read('landed.csv'))
    cases = []
    for block in read('replies/all.md').strip().split('\n\n')[1:]:
        header, text = block.split('\n', 1)
        form, model = header.rstrip(':').split(' / claude-')
        marks = [int(g['landed']) for g in grades if (g['form'], g['receiver']) == (form, model)]
        assert len(marks) == 4
        cases.append((header, int(all(marks)), text))
    assert len(cases) == 4
    cases.extend((r['id'], int(r['expected']), r['text']) for r in table(Path('probes.csv').read_text()))
    rules = table(Path('evidence.csv').read_text())
    results = [['case', 'expected', 'kept', 'evidence', 'review_reason']]
    for name, expected, text in cases:
        baseline = int(not unsure.kept(answer, text))
        failures = [r['field'] for r in rules if bool(re.search(r['pattern'], text, re.I)) == (r['field']=='veto')]
        results.append([name, expected, baseline, int(not failures), '|'.join(failures)])
    save('replay.csv', results)


if __name__ == '__main__':
    audit()
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        for path in git('ls-tree', '-r', '--full-tree', '--name-only', language, '--', root).splitlines():
            if path.startswith(root + 'rows/') or path.endswith('.py'):
                dest = Path(tmp, path[len(root):])
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(git('show', language + ':' + path))
        sys.path.insert(0, tmp)
        import unsure
        answer = unsure.returns_twin()
        replay()
