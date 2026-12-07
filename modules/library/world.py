#!/usr/bin/env python3
"""Build world.html: countries as bubbles over time, from the library's "world" collection.

rows/collections.csv says which library datasets play which role (entity, label, colour, measures with their scale and
default axis); rows/presets.csv holds the starting views. Every measure is fetched through the library (sha256 pinned on
its row), cut to the years it has, rounded to what the eye can see, and packed per country. Credit and licence come from
the dataset rows. Run: python3 modules/library/world.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as L

DIGITS = {'pop': -3}          # population to the nearest thousand; everything else by size below


def rnd(v):
    a = abs(v)
    return round(v) if a >= 100 else round(v, 1) if a >= 10 else round(v, 2) if a >= 1 else round(v, 3)


def build(lib=None, coll='world'):
    lib = lib or L.Lib()
    rows = [r for r in L.rows('collections') if r['collection'] == coll]
    presets = [r for r in L.rows('presets') if r['collection'] == coll]
    ent = next(r for r in rows if r['role'] == 'entity')
    lab = next(r for r in rows if r['role'] == 'label')
    col = next(r for r in rows if r['role'] == 'colour')
    st = L.fetch(lib, ent['dataset']); L.pin(lib, st['receipt']); receipts = [st['receipt']]
    countries = [r for r in st['table'] if r.get('is--country', 'TRUE').upper() == 'TRUE']
    ids = [r[ent['column']] for r in countries]; ix = {c: i for i, c in enumerate(ids)}
    measures = []
    for m in (r for r in rows if r['role'] == 'measure'):
        s = L.fetch(lib, m['dataset']); L.pin(lib, s['receipt']); receipts.append(s['receipt'])
        geo = next(c['column'] for c in lib.cols(m['dataset'], 'geo')); yr = next(c['column'] for c in lib.cols(m['dataset'], 'year'))
        pts = [(r[geo], int(r[yr]), float(r[m['column']])) for r in s['table'] if r[geo] in ix and r[m['column']] not in ('', 'NA')]
        y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
        series = [[None] * (y1 - y0 + 1) for _ in ids]
        d = DIGITS.get(m['column'])
        for g, y, v in pts: series[ix[g]][y - y0] = round(v, d) if d is not None else rnd(v)
        ds = lib.ds(m['dataset']); unit = next((c['about'] for c in lib.cols(m['dataset'], 'measure')), '')
        measures.append({'id': m['column'], 'dataset': m['dataset'], 'title': ds['title'], 'unit': unit, 'scale': m['scale'], 'default': m['default'],
                         'from': y0, 'to': y1, 'source': ds['landing'], 'series': series})
    regions = sorted({r[col['column']] for r in countries if r[col['column']]})
    data = {'collection': coll, 'countries': [[r[ent['column']], r[lab['column']], r[col['column']]] for r in countries], 'regions': regions,
            'measures': measures, 'presets': presets, 'today': 2025,
            'library': [{k: lib.ds(d)[k] for k in ('dataset', 'title', 'licence', 'credit', 'landing', 'sha256', 'url')} for d in [ent['dataset']] + [m['dataset'] for m in measures]],
            'receipts': receipts}
    here = os.path.dirname(os.path.abspath(__file__))
    tpl = open(os.path.join(here, 'world.src.html'), encoding='utf-8').read()
    page = tpl.replace('/*DATA*/', 'window.WORLD=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';') \
              .replace('/*WORLDJS*/', open(os.path.join(here, 'world.js'), encoding='utf-8').read().replace('</script', '<\\/script'))
    open(os.path.join(here, 'world.html'), 'w', encoding='utf-8').write(page)
    return data


if __name__ == '__main__':
    d = build()
    print(f'world.html: {len(d["countries"])} countries, {len(d["measures"])} measures, {len(d["presets"])} presets, '
          f'{os.path.getsize(os.path.join(os.path.dirname(os.path.abspath(__file__)), "world.html")) // 1024} KB')
