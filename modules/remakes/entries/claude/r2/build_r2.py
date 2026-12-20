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


if __name__ == '__main__':
    build_v01()
    build_v06()
