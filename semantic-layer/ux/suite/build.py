"""Write rows.js: unified rows/objects.csv (+ rows/holds-examples.csv) and data/*.csv as one script both pages load.

Every suite object (dataset, field, calc, bin, group, set, param, hierarchy, relation, context, filter, role, user,
viz, family, look, palette, format, agg, nub, menu, quickbar, quickfilter, tablecalc, key, function, gallery, rule,
behavior, need) lives in rows/objects.csv as one recursive shape.
    python build.py
"""
import collections
import csv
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


def parse_obj(r):
    o = {'id': r['id'], 'kind': r['kind']}
    for k in ('parent', 'label', 'about'):
        if r.get(k):
            o[k] = r[k]
    if r.get('props'):
        o['props'] = json.loads(r['props'])
    if r.get('links'):
        o['links'] = [x for x in r['links'].split('|') if x]
    return o


def of_kind(objs, kind):
    return [o for o in objs if o['kind'] == kind]


def main():
    objs = [parse_obj(r) for r in table(os.path.join(HERE, 'rows', 'objects.csv'))]
    holds_path = os.path.join(HERE, 'rows', 'holds-examples.csv')
    holds = table(holds_path) if os.path.exists(holds_path) else []

    withheld = {o['id'] for o in of_kind(objs, 'dataset') if o.get('props', {}).get('withheld')}
    objs = [o for o in objs if not (o['kind'] == 'dataset' and o['id'] in withheld)
            and not (o['kind'] == 'field' and o.get('parent') in withheld)]

    fam = {o['id']: [x.split(':', 1)[1] for x in o.get('links', []) if x.startswith('view:')] for o in of_kind(objs, 'family')}
    for d in of_kind(objs, 'dataset'):
        p, seen = d.setdefault('props', {}), []
        for b in filter(None, p.get('best_for', '').split('|')):
            for v in fam.get(b, [b]):
                if v not in seen:
                    seen.append(v)
        p['best_for'] = '|'.join(seen)

    agg_rules = [(o['id'], o.get('parent', 'sum')) for o in of_kind(objs, 'agg_rule')]
    for f in of_kind(objs, 'field'):
        p = f.setdefault('props', {})
        if p.get('fkind') in ('measure', 'geo') and not p.get('agg'):
            p['agg'] = next((agg for pat, agg in agg_rules if pat in f['id'].lower()), 'sum')

    demote = {o['id'] for o in of_kind(objs, 'demote')}
    fidx = [i for i, o in enumerate(objs) if o['kind'] == 'field']
    for i, f in zip(fidx, sorted((objs[i] for i in fidx), key=lambda f: f['id'] in demote)):
        objs[i] = f

    fields_by_ds, data = {}, {}
    for f in of_kind(objs, 'field'):
        fields_by_ds.setdefault(f.get('parent', ''), []).append(f)
    for d in of_kind(objs, 'dataset'):
        p = d.setdefault('props', {})
        recs = table(os.path.join(HERE, 'data', os.path.basename(p['file']).replace('.csv', '') + '.csv'))
        dfs = fields_by_ds.get(d['id'], [])
        nums = {f['id'] for f in dfs if f.get('props', {}).get('fkind') in ('measure', 'geo')}
        for f in dfs:
            if f.get('props', {}).get('fkind') == 'time' and all(isnum(r[f['id']]) for r in recs):
                nums.add(f['id'])
        cols = [f['id'] for f in dfs]
        num = lambda k, v: (int(float(v)) if float(v).is_integer() else float(v)) if k in nums and v != '' else v
        data[d['id']] = {'cols': cols, 'rows': [[num(k, r[k]) for k in cols] for r in recs]}
        p['n'] = len(recs)

    spare = int(next((o.get('label', '0') for o in of_kind(objs, 'rule') if o['id'] == 'spare_fields'), 0))
    viz = {o['id']: o for o in of_kind(objs, 'viz')}
    thin = []
    for d in of_kind(objs, 'dataset'):
        best = viz.get((d.get('props', {}).get('best_for') or 'table').split('|')[0])
        need = len([s for s in best['props']['slots'].split(';') if not s.endswith('?')]) if best else 2
        extra = len(fields_by_ds.get(d['id'], [])) - need
        if extra < spare:
            thin.append('%s (%d spare)' % (d['id'], extra))
    if thin:
        raise SystemExit('Too thin to play with (rules spare_fields=%d): %s' % (spare, ', '.join(thin)))

    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'feel'))
    import feel_rows
    bundle = {'objects': objs, 'holds': holds, 'derpish': derpish(objs, data)}
    out = 'window.FEEL_ROWS=' + json.dumps(feel_rows.tables(('themes', 'sound_packs', 'motion_sets', 'tricks', 'cues')), separators=(',', ':'), ensure_ascii=False) + ';\n'
    out += 'window.SUITE_OBJECTS=' + json.dumps(bundle, separators=(',', ':'), ensure_ascii=False) + ';\n'
    out += 'window.SUITE_DATA=' + json.dumps(data, separators=(',', ':'), ensure_ascii=False) + ';\n'
    with open(os.path.join(HERE, 'rows.js'), 'w', encoding='utf-8') as f:
        f.write(out.replace('</', '<\\/'))
    print('rows.js', len(out), 'bytes;', len(objs), 'objects;', {k: len(v['rows']) for k, v in data.items()})


def derpish(objs, data):
    """The suite's right-click answers said in Derpish (modules/derpish, pack studio-suite), checked on real rows."""
    sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'modules', 'derpish'))
    import derpish as L
    P = L.Language(packs=['studio-suite'])
    bad = [c for c, ok, _ in L.check(P) if not ok]
    if bad:
        raise SystemExit('Derpish pack studio-suite fails checks %s' % bad)
    pip, progs = {'studio/suite/answers'}, {}
    for a in of_kind(objs, 'behavior'):
        n = a.get('props', {}).get('derpish')
        if not n or n in progs:
            continue
        said = L.skin(P, 'pip', L.render_steps(P, n, 'studio/suite/answers', 'little', knows=pip))
        asks = [w for w in ('is the picked one', 'is not the picked one', 'next level of') if any('*%s*' % w in l and 'Big one' in l for l in said)]
        progs[n] = {'pip': said, 'big': L.render_steps(P, n, 'studio/suite/answers'), 'asks': asks,
                    'taught': L.skin(P, 'pip', L.render_steps(P, n, 'studio/suite/answers', 'little', knows=pip | {'studio/suite'})),
                    'about': P.program(n, 'studio/suite/answers')['about']}
    helpers = {w: {'big': L.render_steps(P, w, 'studio/suite'), 'pip': L.skin(P, 'pip', L.render_steps(P, w, 'studio/suite', 'little'))}
               for w in ('is the picked one', 'is not the picked one', 'next level of')}
    did = 'world' if 'world' in data else of_kind(objs, 'dataset')[0]['id']
    d = data[did]
    recs = [dict(zip(d['cols'], r)) for r in d['rows']]
    fs = [f for f in of_kind(objs, 'field') if f.get('parent') == did and f.get('props', {}).get('fkind') in ('dim', 'level')]
    f, n_ = fs[0]['id'], fs[1]['id']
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
