"""What's inside the Brain Carnival and Derpish, as Studio layers drawn from the team's own rows.

    python data/examples/inside/export.py [--out semantic-layer/ux/suite] [--check]

Will (2026-12-30): every part's demo uses our own architecture and viz tools to show what's going on inside it.
So the process log, the pull-request history, the forks log, the mistake catalogue, the archetypes' catches and
the Derpish packs become datasets like any other, and Studio draws them.

Everything is rows: rows/tables.csv gives each table its title, grain and one DuckDB query over the repository's own
row files ({root} is the repository); rows/fields.csv says what every column means and where it came from;
rows/layers.csv names the two layers. This file only runs the queries and writes what the suite reads:
data/<id>.csv, rows/datasets-inside.csv, rows/fields-inside.csv, rows/grains-inside.csv, rows/layers-inside.csv and
rows/origins-inside.csv. --check rebuilds in memory and fails if a written file differs (the suite is stale) or a
query's columns don't match its field rows."""
import argparse
import csv
import io
import os
import sys

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
LICENCE, CREDIT = 'CC BY 4.0 (text) / Apache-2.0 (code)', 'Team DERPY: the repository\'s own rows'
ORIGINS = [('gearwell-pipeline', 'Gearwell spec and pipeline rows', '#5F3DC4', 'data/examples/gearwell/', 'gearwell-made'),
           ('carnival-rows', 'The team\'s own rows', '#0B7285', 'modules/process-log/|modules/history/|modules/forks/|modules/mistakes/|modules/archetypes/|modules/terrain/', 'carnival'),
           ('derpish-rows', 'Derpish packs and words', '#E67700', 'modules/derpish/', 'derpish'),
           ('dbt-side-rows', 'dbt-side rows and its twin', '#E64980', 'modules/dbt-side/', 'dbt-side')]


def rows(name):
    with open(os.path.join(HERE, 'rows', name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def text(header, data):
    b = io.StringIO()
    w = csv.writer(b, lineterminator='\n')
    w.writerow(header)
    w.writerows(data)
    return b.getvalue()


def build():
    """Every output file as {relative path: text}. Fails if a query's columns and its field rows disagree."""
    tables, fields, out = rows('tables.csv'), rows('fields.csv'), {}
    con = duckdb.connect()
    ds_rows, grains = [], []
    for t in tables:
        res = con.execute(t['sql'].replace('{root}', ROOT.replace('\\', '/')))
        cols = [d[0] for d in res.description]
        want = [f['field'] for f in fields if f['dataset'] == t['id']]
        if cols != want:
            raise SystemExit('%s: the query gives %s but rows/fields.csv lists %s' % (t['id'], cols, want))
        data = [['' if v is None else (('%g' % v) if isinstance(v, float) else v) for v in r] for r in res.fetchall()]
        if not data:
            raise SystemExit('%s: the query found no rows' % t['id'])
        out['data/%s.csv' % t['id']] = text(cols, data)
        ds_rows.append([t['id'], t['title'], t['blurb'], t['grain'], LICENCE, CREDIT,
                        'https://github.com/Free-William/Derpybase', t['best_for'], 'data/%s.csv' % t['id'], 'real', '0'])
        grains.append([t['id'], t['grain_kind'], t['grain_short']])
    out['rows/datasets-inside.csv'] = text(['id', 'title', 'blurb', 'grain', 'licence', 'credit', 'source_url', 'best_for', 'file', 'kind', 'holds'], ds_rows)
    out['rows/fields-inside.csv'] = text(['dataset', 'field', 'kind', 'label', 'unit', 'about', 'source_field', 'synthetic', 'agg'],
                                         [[f['dataset'], f['field'], f['kind'], f['label'], f['unit'], f['about'], f['source_field'], '0', f['agg']] for f in fields])
    out['rows/grains-inside.csv'] = text(['dataset', 'grain_kind', 'short'], grains)
    out['rows/layers-inside.csv'] = text(['id', 'order', 'label', 'source', 'tables', 'about'],
                                         [[l['id'], l['order'], l['label'], '', '|'.join(t['id'] for t in tables if t['layer'] == l['id']), l['about']] for l in rows('layers.csv')])
    lay = {l['id']: [t['id'] for t in tables if t['layer'] == l['id']] for l in rows('layers.csv')}
    out['rows/origins-inside.csv'] = text(['origin', 'label', 'colour', 'datasets', 'field_prefix', 'about'],
                                          [[o, lab, col, '|'.join(lay[layer]), pre, 'Rows kept in the repository and read as they are'] for o, lab, col, pre, layer in ORIGINS])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'semantic-layer', 'ux', 'suite'))
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    files, stale = build(), []
    for rel, body in files.items():
        p = os.path.join(a.out, rel)
        if a.check:
            if not os.path.exists(p) or open(p, encoding='utf-8').read() != body:
                stale.append(rel)
            continue
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(body)
    if stale:
        sys.exit('Stale: %s. Run python data/examples/inside/export.py, then the suite build.' % ', '.join(stale))
    print('%s %d files (%s)' % ('checked' if a.check else 'wrote', len(files), ', '.join(sorted(k for k in files if k.startswith('data/')))))


if __name__ == '__main__':
    main()
