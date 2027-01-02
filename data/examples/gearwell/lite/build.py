"""Gearwell lite: the robot health plan's finished tables, cut small enough to explore in Studio.

    python ../fetch_metadata.py --out /tmp/meta
    python ../build.py --meta /tmp/meta --out /tmp/gw          # the 400-member sample (about 4 minutes)
    python build.py --gw /tmp/gw --out ../../../../semantic-layer/ux/suite [--parquet DIR]

Full Gearwell is the walkthrough from monthly staging files to the semantic layer. The lite cut starts where that
road ends: the 400-member sample's answer key (the truth the files were made from), shaped into a star with two
facts at their own grains, a tall side for key flags, and a network of relatives and care teams.
Everything is rows: rows/inputs.csv names the inputs, rows/steps.csv holds every DuckDB step, rows/tables.csv
says what each table is, rows/suite/*.csv are the fields, drill paths, relations and contexts the suite reads."""
import argparse
import csv
import os
import sys

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
GEARWELL = os.path.dirname(HERE)
SYNTH_PAGE = 'docs/33-how-we-make-synthetic-data.md'


def rows(name):
    with open(os.path.join(HERE, 'rows', name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write(path, header, data):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(data)


def fmt(v):
    if v is None:
        return ''
    if isinstance(v, float):
        return ('%.4g' % v) if abs(v) < 100 else ('%.2f' % v).rstrip('0').rstrip('.')
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gw', required=True, help='folder build.py wrote (the 400-member sample)')
    ap.add_argument('--out', default=os.path.join(GEARWELL, '..', '..', '..', 'semantic-layer', 'ux', 'suite'))
    ap.add_argument('--parquet')
    a = ap.parse_args()
    con = duckdb.connect()
    for i in rows('inputs.csv'):
        base = GEARWELL if i['from'] == 'spec rows' else a.gw
        con.execute('CREATE TABLE %s AS SELECT * FROM read_csv(?, all_varchar=true, header=true)' % i['table'],
                    [os.path.join(base, i['file'])])
    for s in rows('steps.csv'):
        con.execute(s['sql'])
    tables = rows('tables.csv')
    for sub in ('data', 'rows'):
        os.makedirs(os.path.join(a.out, sub), exist_ok=True)
    for t in tables:
        res = con.execute('SELECT * FROM ' + t['view'])
        head = [d[0] for d in res.description]
        data = [[fmt(v) for v in r] for r in res.fetchall()]
        write(os.path.join(a.out, 'data', t['id'] + '.csv'), head, data)
        if a.parquet:
            os.makedirs(a.parquet, exist_ok=True)
            con.execute("COPY (SELECT * FROM %s) TO '%s' (FORMAT parquet)" % (t['view'], os.path.join(a.parquet, t['id'] + '.parquet')))
        print('%-10s %6d rows %3d columns' % (t['id'], len(data), len(head)))
    rd = os.path.join(a.out, 'rows')
    credit = 'Team DERPY. Gearwell Integrated Care, an invented plan with robot members (data/examples/gearwell, seed 1217); how it is made: ' + SYNTH_PAGE
    write(os.path.join(rd, 'datasets-gearwell.csv'),
          ['id', 'title', 'blurb', 'grain', 'licence', 'credit', 'source_url', 'best_for', 'file', 'kind', 'holds'],
          [[t['id'], t['title'], t['blurb'], t['grain'], 'CC0 (invented by DERPYBase)', credit, '', t['best_for'],
            'data/%s.csv' % t['id'], 'synthetic', '0'] for t in tables])
    f = rows('suite/fields.csv')
    write(os.path.join(rd, 'fields-gearwell.csv'), ['dataset', 'field', 'kind', 'label', 'unit', 'about', 'source_field', 'synthetic', 'agg'],
          [[r['dataset'], r['field'], r['kind'], r['label'], r['unit'], r['about'], r['source_field'], '1', r['agg']] for r in f])
    # the dictionary: one term per field, its datatype and additivity from rows/suite/term_map.csv
    tm = {r['key']: r['value'] for r in rows('suite/term_map.csv')}
    grain = {t['id']: t['grain'] for t in tables}
    write(os.path.join(rd, 'terms-gearwell.csv'),
          ['dataset', 'field', 'name', 'role', 'entity', 'grain', 'additivity', 'datatype', 'unit', 'origin', 'approval', 'meaning', 'came_from'],
          [[r['dataset'], r['field'], r['label'], r['kind'], r['dataset'][3:], grain.get(r['dataset'], ''),
            tm.get('agg:' + r['agg'], '') if r['kind'] == 'measure' else '', tm.get('kind:' + r['kind'], 'text'), r['unit'],
            'invented', 'proposed', r['about'], 'data/examples/gearwell: ' + r['source_field']] for r in f])
    for name in ('drill', 'relations', 'sources', 'contexts', 'keysets', 'measures', 'notes', 'edges'):
        src = rows('suite/' + name + '.csv')
        write(os.path.join(rd, name + '-gearwell.csv'), list(src[0]), [list(r.values()) for r in src])


if __name__ == '__main__':
    sys.exit(main())
