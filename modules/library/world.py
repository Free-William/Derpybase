#!/usr/bin/env python3
"""Build world.html: when each country crossed a milestone, and how far apart each region's countries are, from the
library's "world" collection.

rows/collections.csv says which library datasets play which role (entity, label, colour, measures with their scale and
default axis); rows/milestones.csv holds the thresholds
(measure, >= or <=, value, and how many years a fall back may last before it moves the crossing) and rows/presets.csv the starting views (which view, which milestone or measure, which years). Every measure is fetched through the library (sha256 pinned on
its row), cut to the years it has, rounded to what the eye can see, and packed per country. Credit and licence come from
the dataset rows. Run: python3 modules/library/world.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as L
pagekit = L.pagekit

DIGITS = {'pop': -3}          # population to the nearest thousand; everything else by size below


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("rnd()", "code/fork/modules/library/world")
def rnd(v):
    a = abs(v)
    return round(v) if a >= 100 else round(v, 1) if a >= 10 else round(v, 2) if a >= 1 else round(v, 3)


VIEWS = {'crossings': 'milestone', 'bands': 'measure'}


def check(miles, presets, measures):
    """Each milestone names a measure of the collection, an op of >= or <=, and a number; each preset names a view and a
    target of the kind that view takes. Returns the problems, empty when the rows are sound."""
    out, ids = [], {m['milestone'] for m in miles}
    for m in miles:
        if m['measure'] not in measures: out.append(f"milestone {m['milestone']}: no measure {m['measure']}")
        if m['op'] not in ('>=', '<='): out.append(f"milestone {m['milestone']}: op {m['op']!r} is not >= or <=")
        try: float(m['threshold'])
        except ValueError: out.append(f"milestone {m['milestone']}: threshold {m['threshold']!r} is not a number")
        if not m.get('forgive', '').isdigit(): out.append(f"milestone {m['milestone']}: forgive {m.get('forgive')!r} is not a whole number of years")
    for p in presets:
        kind = VIEWS.get(p['view'])
        if not kind: out.append(f"preset {p['preset']}: no view {p['view']}"); continue
        if p['target'] not in (ids if kind == 'milestone' else measures): out.append(f"preset {p['preset']}: {p['view']} needs a {kind}, not {p['target']}")
        if not (p['from'].isdigit() and p['to'].isdigit() and int(p['from']) < int(p['to'])): out.append(f"preset {p['preset']}: years {p['from']}-{p['to']}")
    return out


def build(lib=None, coll='world'):
    lib = lib or L.Lib()
    rows = [r for r in L.rows('collections') if r['collection'] == coll]
    presets = [r for r in L.rows('presets') if r['collection'] == coll]
    miles = [r for r in L.rows('milestones') if r['collection'] == coll]
    today = 2025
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
        pts = [p for p in pts if p[1] <= today]          # observed years only: neither view draws projections
        y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
        series = [[None] * (y1 - y0 + 1) for _ in ids]
        d = DIGITS.get(m['column'])
        for g, y, v in pts: series[ix[g]][y - y0] = round(v, d) if d is not None else rnd(v)
        ds = lib.ds(m['dataset']); unit = next((c['about'] for c in lib.cols(m['dataset'], 'measure')), '')
        measures.append({'id': m['column'], 'dataset': m['dataset'], 'title': ds['title'], 'unit': unit, 'scale': m['scale'], 'default': m['default'],
                         'from': y0, 'to': y1, 'source': ds['landing'], 'series': series})
    problems = check(miles, presets, {m['id'] for m in measures})
    if problems: raise SystemExit('world rows: ' + '; '.join(problems))
    regions = sorted({r[col['column']] for r in countries if r[col['column']]})
    data = {'collection': coll, 'countries': [[r[ent['column']], r[lab['column']], r[col['column']]] for r in countries], 'regions': regions,
            'measures': measures, 'milestones': miles, 'presets': presets, 'today': today,
            'library': [{k: lib.ds(d)[k] for k in ('dataset', 'title', 'licence', 'credit', 'landing', 'sha256', 'url')} for d in [ent['dataset']] + [m['dataset'] for m in measures]],
            'receipts': receipts}
    here = os.path.dirname(os.path.abspath(__file__))
    tpl = open(os.path.join(here, 'world.src.html'), encoding='utf-8').read()
    page = pagekit.fill(tpl, {'/*DATA*/': 'window.WORLD=' + pagekit.js(data, ensure_ascii=False, separators=(',', ':')) + ';',
                              '/*WORLDJS*/': pagekit.script(pagekit.read(os.path.join(here, 'world.js')))}, 'world.src.html')
    open(os.path.join(here, 'world.html'), 'w', encoding='utf-8').write(page)
    return data


if __name__ == '__main__':
    d = build()
    print(f'world.html: {len(d["countries"])} countries, {len(d["measures"])} measures, {len(d["milestones"])} milestones, {len(d["presets"])} presets, '
          f'{os.path.getsize(os.path.join(os.path.dirname(os.path.abspath(__file__)), "world.html")) // 1024} KB')
