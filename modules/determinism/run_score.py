"""W02 shadow replay. JSON call trees use existing Derpish words and fixture fields."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAPS = HERE.parent / 'terrain/derpish-gaps'
RUN = GAPS / 'runs/f1/all'
sys.path.insert(0, str(HERE.parent / 'derpish'))
import derpish as d


def read(path):
    with path.open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


WORDS = {r['word']: r['op'] for r in read(HERE.parent / 'derpish/rows/words.csv')}


class Order:
    def one(self, key, x):
        return {'ascending': x, 'descending': -x}[key]


def execute(tree, row):
    if not isinstance(tree, list):
        return row[tree[1:]] if str(tree).startswith('$') else tree
    op = WORDS[tree[0]]
    if op == 'either':
        return execute(tree[2 if execute(tree[1], row) else 3], row)
    result = d.OPS[op](Order(), *(execute(a, row) for a in tree[1:]))
    if isinstance(result, d.Held):
        raise ValueError((tree, result))
    return result


def same(ref, candidate, fixtures):
    pairs = [(execute(ref, row), execute(candidate, row)) for row in fixtures]
    return bool(pairs) and all(a == b and isinstance(a, bool) == isinstance(b, bool) for a, b in pairs)


def references():
    return {(r['node'], r['e']): (json.loads(r['program']), json.loads(r['fixtures']))
            for r in read(HERE / 'rows/references.csv')}


def replay():
    refs = references()
    scope = {r['cat'] for r in read(HERE / 'rows/runcheck.csv') if r['run_checkable'] == 'yes'}
    source = {(r['model'], r['node']): r['reply'] for r in read(RUN / 'forward.csv')}
    bindings = {}
    for b in read(HERE / 'rows/bindings.csv'):
        key = b['model'], b['node'], b['e']
        if key in bindings or source[key[:2]] != b['reply']:
            raise ValueError(f'duplicate or changed candidate {key}')
        bindings[key] = json.loads(b['program'])
    out = []
    for r in read(RUN / 'results.csv'):
        if r['cat'] not in scope:
            continue
        key = r['model'], r['node'], r['e']
        ref, fixtures = refs[key[1:]]
        run = ''
        if key in bindings:
            run = 'K' if same(ref, bindings.pop(key), fixtures) else 'L'
        out.append(dict(model=key[0], node=key[1], e=key[2], cat=r['cat'], element=r['element'],
                        run=run, judge=r['observed']))
    if bindings:
        raise ValueError('unmatched bindings')
    return out


if __name__ == '__main__':
    rows = replay()
    for cat in sorted({r['cat'] for r in rows}):
        group = [r for r in rows if r['cat'] == cat]
        scored = [r for r in group if r['run']]
        bad = [r for r in scored if r['run'] != r['judge']]
        print(cat, 'agreement', len(scored)-len(bad), '/', len(scored), 'held', len(group)-len(scored))
        print('  run kept / judge lost', sum(r['run'] == 'K' for r in bad),
              'run lost / judge kept', sum(r['run'] == 'L' for r in bad))
        for r in bad:
            print(' ', *r.values())
