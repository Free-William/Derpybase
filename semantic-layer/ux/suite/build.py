"""Write rows.js: every rows/*.csv and data/*.csv as one script both pages load (works from file:// too).

The pages hold no lists of their own: datasets, fields, views, menus, looks, palettes and gallery entries are rows.
    python build.py
"""
import csv
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def table(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def isnum(v):
    try:
        float(v)
        return True
    except ValueError:
        return False

def model(rows):
    """rows/kinds.csv says what each kind of object is; rows/objects.csv holds the objects of every authored kind.
    The engine reads one table per kind, so they are written out from the one list here (columns exactly as the old files had them).
    A behavior's `on` names kinds; a kind with no holder stands for every kind under it, so one cell can reach many targets."""
    kinds = {k['kind']: k for k in rows['kinds']}
    for k in kinds.values():
        if k['is'] and k['is'] not in kinds:
            raise SystemExit('kinds.csv: %s is under %s, which is no kind' % (k['kind'], k['is']))
        seen, up = [], k
        while up['is']:
            if up['kind'] in seen:
                raise SystemExit('kinds.csv: a loop through ' + k['kind'])
            seen.append(up['kind']); up = kinds[up['is']]
    def tokens(kind):   # the holder tokens a kind reaches: its own, or those of every kind under it when it has none
        if kinds[kind]['holder']:
            return [kinds[kind]['holder']]
        return [t for k in kinds.values() if k['is'] == kind for t in tokens(k['kind'])]
    out = {k['table']: [] for k in kinds.values() if k['table']}
    for o in rows.pop('objects'):
        k = kinds.get(o['obj'])
        if not k or not k['table']:
            raise SystemExit('objects.csv: %s is not a kind with a table (id %s)' % (o['obj'], o['id']))
        cols = k['cols'].split('|')
        named = {k['idcol'] or 'id': 'id', k['labelcol'] or 'label': 'label', k['parentcol']: 'parent'}
        stray = [c for c, v in o.items() if v and c not in ('obj', 'id', 'parent', 'label') and c not in cols]
        if stray:
            raise SystemExit('objects.csv: %s %s sets %s, not in its schema in kinds.csv' % (o['obj'], o['id'], ', '.join(stray)))
        out[k['table']].append({c: o[named.get(c, c)] for c in cols})
    rows.update(out)
    rows['holders'], rows['direct'], rows['selection'] = [], [], []
    for b in rows['behaviors']:
        for kind in filter(None, b.pop('on').split('|')):
            if kind not in kinds:
                raise SystemExit('behaviors.csv: %s is on %s, which is no kind' % (b['id'], kind))
            for t in tokens(kind):
                if {'behavior': b['id'], 'holder': t} not in rows['holders']:
                    rows['holders'].append({'behavior': b['id'], 'holder': t})
        if b.get('direct'):
            rows['direct'].append({'behavior': b['id'], 'why': b['direct']})
        if b.get('setreplaces'):
            rows['selection'].append({'member': b['id'], 'why': 'the set version of this behavior replaces it for a multi-selection'})
        b.pop('direct'), b.pop('setreplaces')


def main():
    rows = {}
    for p in sorted(glob.glob(os.path.join(HERE, 'rows', '*.csv'))):
        name = os.path.basename(p)[:-4].split('-')[0]   # datasets-examples.csv adds to datasets (the data thread's exporter writes those)
        rows.setdefault(name, []).extend(table(p))
    model(rows)
    out_ = {r['dataset'] for r in rows.get('withheld', [])}   # withheld.csv: sets kept out of the chooser, even after a re-export
    rows['datasets'] = [d for d in rows['datasets'] if d['id'] not in out_]
    rows['fields'] = [f for f in rows['fields'] if f['dataset'] not in out_]
    fam = {r['family']: r['views'].split('|') for r in rows['families']}
    for d in rows['datasets']:   # best_for may name views or chart families; the page sees views, best first
        seen = []
        for b in filter(None, d.get('best_for', '').split('|')):
            for v in fam.get(b, [b]):
                if v not in seen:
                    seen.append(v)
        d['best_for'] = '|'.join(seen)
    for f in rows['fields']:     # measures without an agg get one from agg_rules.csv, else sum
        if f['kind'] in ('measure', 'geo') and not f.get('agg'):
            f['agg'] = next((r['agg'] for r in rows['agg_rules'] if r['pattern'] in f['field'].lower()), 'sum')
    demote = [r['field'] for r in rows['demote']]   # demote.csv: fields that fit but should not be picked first
    rows['fields'].sort(key=lambda f: f['field'] in demote)
    fields = {}
    for f in rows['fields']:
        fields.setdefault(f['dataset'], []).append(f)
    data = {}
    for d in rows['datasets']:
        recs = table(os.path.join(HERE, 'data', os.path.basename(d['file']).replace('.csv', '') + '.csv'))
        nums = {f['field'] for f in fields.get(d['id'], []) if f['kind'] in ('measure', 'geo')}
        for f in fields.get(d['id'], []):   # a time field is numeric only if every value is a number (years, periods); dates stay text and sort as text
            if f['kind'] == 'time' and all(isnum(r[f['field']]) for r in recs):
                nums.add(f['field'])
        cols = [f['field'] for f in fields.get(d['id'], [])]   # columnar: names once, then plain lists
        num = lambda k, v: (int(float(v)) if float(v).is_integer() else float(v)) if k in nums and v != '' else v
        data[d['id']] = {'cols': cols, 'rows': [[num(k, r[k]) for k in cols] for r in recs]}
        d['n'] = len(recs)
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'feel'))
    import feel_rows   # the shared sound cues, so the suite plays feel.js's sounds under its one remembered switch
    spare = int(next((r['value'] for r in rows.get('rules', []) if r['rule'] == 'spare_fields'), 0))
    viz = {v['id']: v for v in rows['viz']}
    thin = []
    for d in rows['datasets']:   # rules.csv spare_fields: room to play beyond the best view's own slots
        best = viz.get((d['best_for'] or 'table').split('|')[0])
        need = len([s for s in best['slots'].split(';') if not s.endswith('?')]) if best else 2
        extra = len(fields.get(d['id'], [])) - need
        if extra < spare:
            thin.append('%s (%d spare)' % (d['id'], extra))
    if thin:
        raise SystemExit('Too thin to play with (rules.csv spare_fields=%d): %s' % (spare, ', '.join(thin)))
    rows['derpish'] = derpish(rows, data)
    out = 'window.FEEL_ROWS=' + json.dumps(feel_rows.tables(('themes', 'sound_packs', 'motion_sets', 'tricks', 'cues')), separators=(',', ':'), ensure_ascii=False) + ';\n'
    out += 'window.SUITE_ROWS=' + json.dumps(rows, separators=(',', ':'), ensure_ascii=False) + ';\n'
    out += 'window.SUITE_DATA=' + json.dumps(data, separators=(',', ':'), ensure_ascii=False) + ';\n'
    with open(os.path.join(HERE, 'rows.js'), 'w', encoding='utf-8') as f:
        f.write(out.replace('</', '<\\/'))
    print('rows.js', len(out), 'bytes;', {k: len(v['rows']) for k, v in data.items()})


def derpish(rows, data):
    """The suite's right-click answers said in Derpish (modules/derpish, pack studio-suite): a tiny agent (Pip, the
    little voice) reads each program, asks the big one about words it hasn't been taught, and the big one answers in
    the core voice. Each program is also run on a real dataset here and checked against a plain count, so the words
    are the program, not a description of it."""
    sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'modules', 'derpish'))
    import derpish as L
    P = L.Language(packs=['studio-suite'])
    bad = [c for c, ok, _ in L.check(P) if not ok]
    if bad:
        raise SystemExit('Derpish pack studio-suite fails checks %s' % bad)
    pip = {'studio/suite/answers'}   # what Pip has been taught: the answers, not yet how a row is read
    progs = {}
    for a in rows['behaviors']:
        n = a.get('derpish')
        if not n or n in progs:
            continue
        said = L.skin(P, 'pip', L.render_steps(P, n, 'studio/suite/answers', 'little', knows=pip))
        asks = [w for w in ('is the picked one', 'is not the picked one', 'next level of') if any('*%s*' % w in l and 'Big one' in l for l in said)]
        progs[n] = {'pip': said, 'big': L.render_steps(P, n, 'studio/suite/answers'), 'asks': asks,
                    'taught': L.skin(P, 'pip', L.render_steps(P, n, 'studio/suite/answers', 'little', knows=pip | {'studio/suite'})),
                    'about': P.program(n, 'studio/suite/answers')['about']}
    helpers = {w: {'big': L.render_steps(P, w, 'studio/suite'), 'pip': L.skin(P, 'pip', L.render_steps(P, w, 'studio/suite', 'little'))}
               for w in ('is the picked one', 'is not the picked one', 'next level of')}
    # run each program on a real dataset and check it against a plain count
    import collections
    did = 'world' if 'world' in data else rows['datasets'][0]['id']
    d = data[did]
    recs = [dict(zip(d['cols'], r)) for r in d['rows']]
    fs = [f for f in rows['fields'] if f['dataset'] == did and f['kind'] in ('dim', 'level')]
    f, n_ = fs[0]['field'], fs[1]['field']
    v = collections.Counter(r[f] for r in recs if r[f] != '').most_common(1)[0][0]
    for k, val in (('picked field', f), ('picked value', v), ('next field', n_)):
        P.context[('studio/suite', k)]['value'] = val
    want = sum(1 for r in recs if r[f] == v)
    got = L.run(P, 'how many are like it', 'studio/suite/answers', {'rows': recs})
    kept = L.run(P, 'keep only', 'studio/suite/answers', {'rows': recs})
    piles = L.run(P, 'look one level down', 'studio/suite/answers', {'rows': recs})
    if got != {'picked': want, 'all': len(recs)} or len(kept) != want or sum(piles.values()) != want:
        raise SystemExit('Derpish answers disagree with a plain count: %r vs %d' % (got, want))
    return {'programs': progs, 'helpers': helpers, 'checked': '%s, %s = %s: %d of %d rows, said and run the same' % (did, f, v, want, len(recs))}


if __name__ == '__main__':
    main()
