"""Write rows.js: the object stream and imported CSV feeds and data/*.csv as one script both pages load (works from file:// too).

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


def objects():
    """Project one ordered object stream plus upstream exports into row views."""
    rows = {}
    with open(os.path.join(HERE, 'rows', 'objects.jsonl'), encoding='utf-8') as f:
        for line in f:
            kind, values = json.loads(line)
            rows.setdefault(kind, []).append(values)
    schema = {r['id']: r for r in rows['schema']}
    if len(schema) != len(rows['schema']):
        raise ValueError('duplicate object schema')
    feeds = {}
    for path in sorted(glob.glob(os.path.join(HERE, 'rows', '*-*.csv'))):
        kind = os.path.basename(path).split('-')[0]
        feeds.setdefault(kind, []).extend(table(path))
    for kind, imported in feeds.items():
        rows[kind] = imported + rows.get(kind, [])
    for kind, records in rows.items():
        if kind not in schema:
            raise ValueError((kind, 'undeclared kind'))
        columns = set(schema[kind]['columns'])
        for record in records:
            if record.keys() - columns:
                raise ValueError((kind, record.keys() - columns))
    for kind, spec in schema.items():
        if set(spec['key'].split()) - set(spec['columns']):
            raise ValueError((kind, 'unknown edit key'))
        for role, (target, local, *foreign) in spec['links'].items():
            if (target not in schema or len(foreign) > 2 or
                    (len(foreign) == 2 and foreign[1] not in ('list', 'slots', 'array')) or
                    set(local.split()) - set(spec['columns']) or
                    (foreign and (len(local.split()) != len(foreign[0].split()) or
                                  set(foreign[0].split()) - set(schema[target]['columns'])))):
                raise ValueError((kind, role, 'invalid connection'))
    return rows


def main():
    rows = objects()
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
