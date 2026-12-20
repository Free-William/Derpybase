#!/usr/bin/env python3
"""Build Claude's round 2 pieces: self-contained pages made from layer rows + data + src/*.

V01 Journey Studio reads semantic-layer/ux/journeys/rows/objects.csv (the journeys layer, 1295 rows) and
journeys.json (synthetic patients). The rows go into the page as rows; the page builds its controls from them.

    python3 build_r2.py            # writes v01-journey-studio/index.html
"""
import csv, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[4]
JOURNEYS = REPO / 'semantic-layer' / 'ux' / 'journeys'


def read(p):
    return (HERE / p).read_text(encoding='utf-8')


def layer_rows():
    with open(JOURNEYS / 'rows' / 'objects.csv', newline='', encoding='utf-8') as f:
        return [[r['entity'], r['attr'], r['value']] for r in csv.DictReader(f)]


def items():
    d = json.loads((JOURNEYS / 'journeys.json').read_text(encoding='utf-8'))
    keep = {k: d[k] for k in ('title', 'subtitle', 'seed', 'horizon', 'week', 'targets', 'notes', 'paid_ratio')}
    out = []
    for it in d['items']:
        out.append([it['id'], 1 if it.get('lead') else 0, round(it['start'], 1),
                    [[z, round(t, 1)] for z, t in it['path']], it['a'],
                    it['s']['status'], [[round(t, 1), round(v)] for t, v in it['s']['allowed']]])
    keep['items'] = out
    return keep


def build_v01():
    rows = layer_rows()
    data = items()
    js = '\n'.join(read('src/' + n) for n in ('rows.js', 'gl.js', 'sound.js', 'v01.js'))
    html = read('src/v01.html')
    html = html.replace('/*CSS*/', read('src/studio.css'))
    html = html.replace('/*ROWS*/', 'const LAYER_ROWS=' + json.dumps(rows, separators=(',', ':'), ensure_ascii=False) + ';')
    html = html.replace('/*DATA*/', 'const DATA=' + json.dumps(data, separators=(',', ':'), ensure_ascii=False) + ';')
    html = html.replace('/*JS*/', js)
    out = HERE / 'v01-journey-studio' / 'index.html'
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding='utf-8')
    print(out.relative_to(HERE), len(html) // 1024, 'KB,', len(rows), 'layer rows,', len(data['items']), 'patients')


def csv_rows(p):
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def build_v06():
    suite = REPO / 'semantic-layer' / 'ux' / 'suite'
    cv = {
        'fields': csv_rows(suite / 'rows' / 'fields-examples.csv'),
        'measures': csv_rows(suite / 'rows' / 'measures-examples.csv'),
        'notes': csv_rows(suite / 'rows' / 'notes-examples.csv'),
        'rates': csv_rows(HERE.parent / 'rows' / 'measures-cv.csv'),
        'data': csv_rows(suite / 'data' / 'cv-pop-health.csv'),
    }
    cv = {k: [r for r in v if r.get('dataset', 'cv-pop-health') == 'cv-pop-health'] for k, v in cv.items()}
    js = '\n'.join(read('src/' + n) for n in ('gl.js', 'sound.js', 'v06.js'))
    html = read('src/v06.html').replace('/*CSS*/', read('src/studio.css') + read('src/bench.css'))
    html = html.replace('/*ROWS*/', 'const CV=' + json.dumps(cv, separators=(',', ':'), ensure_ascii=False) + ';').replace('/*JS*/', js)
    out = HERE / 'v06-measure-bench' / 'index.html'
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding='utf-8')
    print(out.relative_to(HERE), len(html) // 1024, 'KB,', sum(len(v) for k, v in cv.items() if k != 'data'), 'layer rows,', len(cv['data']), 'data rows')


def build_v03():
    gm = json.loads((HERE.parent / 'data' / 'gapminder.json').read_text(encoding='utf-8'))
    w3 = {'fields': csv_rows(HERE / 'rows' / 'fields-v03.csv'), 'cats': csv_rows(HERE / 'rows' / 'cats-v03.csv')}
    js = '\n'.join(read('src/' + n) for n in ('gl.js', 'sound.js', 'bench.js', 'v03.js'))
    html = read('src/v03.html').replace('/*CSS*/', read('src/studio.css') + read('src/bench.css'))
    html = html.replace('/*ROWS*/', 'const W3=' + json.dumps(w3, separators=(',', ':'), ensure_ascii=False) + ';const GM=' + json.dumps(gm, separators=(',', ':'), ensure_ascii=False) + ';').replace('/*JS*/', js)
    out = HERE / 'v03-world-bench' / 'index.html'
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding='utf-8')
    print(out.relative_to(HERE), len(html) // 1024, 'KB')


def pb_people():
    """Synthetic people for the care cascade, one per Cedar Valley member-year with diabetes, plus undiagnosed people.
    Each stage's rate and modifiers come from rows/cascade-stages.csv; a person can only reach a stage if they reached its `within`."""
    import random
    rnd = random.Random(20261220)
    stages = [r for r in csv_rows(HERE / 'rows' / 'cascade-stages.csv') if r['kind'] == 'count']
    cv = csv_rows(REPO / 'semantic-layer' / 'ux' / 'suite' / 'data' / 'cv-pop-health.csv')
    people = []
    for r in cv:
        g = {'year': int(r['year']), 'product_label': r['product_label'], 'county_label': r['county_label'],
             'rural': 'Rural' if r['rural'] == '1' else 'Urban', 'deprivation': r['deprivation'], 'age_band': r['age_band']}
        ndx = int(float(r['has_diabetes']))
        nun = sum(1 for _ in range(ndx) if rnd.random() < 0.30)
        for k in range(ndx + nun):
            reached = {'dm_all'} | ({'dx'} if k < ndx else set())
            for st in stages:
                if not st['within'] or st['id'] in reached or st['within'] not in reached or not st['rate']:
                    continue
                p = float(st['rate'])
                for m in filter(None, st['mods'].split(';')):
                    kv, d = m.rsplit(':', 1)
                    fk, fv = kv.split('=', 1)
                    gv = {'product': g['product_label'], 'rural': '1' if g['rural'] == 'Rural' else '0', 'deprivation': g['deprivation'], 'age_band': g['age_band']}[fk]
                    if gv == fv:
                        p += float(d)
                if rnd.random() < p:
                    reached.add(st['id'])
            people.append({**g, 's': [st['id'] for st in stages if st['id'] in reached]})
    # busters checked at build
    groups = {}
    for q in people:
        for f in ('product_label', 'county_label', 'rural', 'deprivation', 'age_band'):
            groups.setdefault((f, q[f], q['year']), []).append(q)
    within = {st['id']: st['within'] for st in stages}
    b6 = all(sum(within[s] in q['s'] for q in qs) >= sum(s in q['s'] for q in qs) for qs in groups.values() for s in within if within[s])
    b3 = all('dx' in q['s'] or q['s'] == ['dm_all'] for q in people)
    assert b6 and b3, 'buster PB-B3/PB-B6 failed'
    return people, {'PB-B3': b3, 'PB-B6': b6}


def build_pb():
    people, checks = pb_people()
    pb = {'stages': csv_rows(HERE / 'rows' / 'cascade-stages.csv'), 'dims': csv_rows(HERE / 'rows' / 'dims-pb.csv'),
          'busters': csv_rows(HERE / 'rows' / 'busters-pb.csv'), 'checks': checks,
          'people': [[q['year'] - 2024, q['product_label'], q['county_label'], q['rural'], q['deprivation'], q['age_band'], '|'.join(q['s'])] for q in people]}
    js = '\n'.join(read('src/' + n) for n in ('gl.js', 'sound.js', 'bench.js', 'pb.js'))
    html = read('src/pb.html').replace('/*CSS*/', read('src/studio.css') + read('src/bench.css'))
    html = html.replace('/*ROWS*/', 'const PB=' + json.dumps(pb, separators=(',', ':'), ensure_ascii=False) + ';').replace('/*JS*/', js)
    out = HERE / 'pb-care-cascade' / 'index.html'
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding='utf-8')
    print(out.relative_to(HERE), len(html) // 1024, 'KB,', len(people), 'synthetic people, busters', checks)


if __name__ == '__main__':
    build_v01()
    build_v06()
    build_v03()
    build_pb()
