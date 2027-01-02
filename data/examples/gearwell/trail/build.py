"""Gearwell trail: where every robot's data came from, rewound from Studio's member row to the file and line.

    python ../fetch_metadata.py --out /tmp/meta
    python ../build.py --meta /tmp/meta --out /tmp/gw                                   # the 400-robot sample
    python ../pipeline/run.py --staging /tmp/gw/staging --answer /tmp/gw/answer_key --meta /tmp/meta --work /tmp/gwp
    python build.py --gw /tmp/gw --work /tmp/gwp [--out ../../../../semantic-layer/ux/suite]

Everything is rows: rows/inputs.csv names each input (pipeline work.db, the kernel store, the answer key, spec rows,
Studio's member table), rows/steps.csv holds every DuckDB step (a step with for_each runs once per row of that file,
its {slots} filled from the row), rows/tables.csv says what each output is, rows/suite/*.csv are what the suite reads.
This file only interprets them."""
import argparse
import csv
import os
import sqlite3
import sys
import tempfile

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
GEARWELL = os.path.dirname(HERE)
SUITE = os.path.join(GEARWELL, '..', '..', '..', 'semantic-layer', 'ux', 'suite')


def rows(name):
    with open(os.path.join(HERE, 'rows', name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write(path, header, data):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(data)


def load(con, table, path, tmp):
    con.execute('CREATE TABLE %s AS SELECT * FROM read_csv(?, all_varchar=true, header=true)' % table, [path])


def load_sqlite(con, table, db, src, tmp):
    # DuckDB's sqlite extension needs a download; a plain CSV hop keeps this offline and exact (all text).
    c = sqlite3.connect(db)
    cur = c.execute('SELECT * FROM "%s"' % src)
    path = os.path.join(tmp, table + '.csv')
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow([d[0] for d in cur.description])
        w.writerows(cur)
    c.close()
    load(con, table, path, tmp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gw', required=True, help='folder ../build.py wrote (the 400-robot sample)')
    ap.add_argument('--work', required=True, help='folder ../pipeline/run.py wrote (work.db, store.db)')
    ap.add_argument('--out', default=SUITE)
    a = ap.parse_args()
    con = duckdb.connect()
    base = {'answer': a.gw, 'spec': GEARWELL, 'lite': a.out}
    with tempfile.TemporaryDirectory() as tmp:
        for i in rows('inputs.csv'):
            if i['from'] in ('work', 'store'):
                load_sqlite(con, i['table'], os.path.join(a.work, i['from'] + '.db'), i['source'], tmp)
            else:
                load(con, i['table'], os.path.join(base[i['from']], i['source']), tmp)
        for name in ('watch_attrs', 'member_feeds', 'claim_feeds'):
            load(con, name, os.path.join(HERE, 'rows', name + '.csv'), tmp)
    for s in rows('steps.csv'):
        for slot in (rows(s['for_each'] + '.csv') if s['for_each'] else [{}]):
            con.execute(s['sql'].format(**slot) if slot else s['sql'])
    for sub in ('data', 'rows'):
        os.makedirs(os.path.join(a.out, sub), exist_ok=True)
    tables = rows('tables.csv')
    for t in tables:
        res = con.execute('SELECT * FROM ' + t['view'])
        head = [d[0] for d in res.description]
        data = [['' if v is None else v for v in r] for r in res.fetchall()]
        write(os.path.join(a.out, 'data', t['id'] + '.csv'), head, data)
        print('%-12s %7d rows %3d columns' % (t['id'], len(data), len(head)))
    for (stage, n) in con.execute('SELECT stage, count(*) FROM ev GROUP BY 1 ORDER BY 2 DESC').fetchall():
        print('  %-9s %6d' % (stage, n))
    print('unplaced events (no robot):', con.execute('SELECT count(*) FROM ev e LEFT JOIN ids i ON i.mid = e.mid WHERE i.mid IS NULL').fetchone()[0])
    rd = os.path.join(a.out, 'rows')
    credit = ('Team DERPY. Gearwell Integrated Care, an invented plan with robot members (data/examples/gearwell, seed 1217), '
              'run through the 60-drop pipeline (data/examples/gearwell/pipeline); how it is made: docs/33-how-we-make-synthetic-data.md')
    write(os.path.join(rd, 'datasets-trail.csv'),
          ['id', 'title', 'blurb', 'grain', 'licence', 'credit', 'source_url', 'best_for', 'file', 'kind', 'holds'],
          [[t['id'], t['title'], t['blurb'], t['grain'], 'CC0 (invented by DERPYBase)', credit, '', t['best_for'],
            'data/%s.csv' % t['id'], 'synthetic', '0'] for t in tables])
    f = rows('suite/fields.csv')
    write(os.path.join(rd, 'fields-trail.csv'), ['dataset', 'field', 'kind', 'label', 'unit', 'about', 'source_field', 'synthetic', 'agg'],
          [[r['dataset'], r['field'], r['kind'], r['label'], r['unit'], r['about'], r['source_field'], '1', r['agg']] for r in f])
    for x in rows('exports.csv'):   # rows/exports.csv: extra views written as suite rows files
        res = con.execute('SELECT * FROM ' + x['view'])
        write(os.path.join(rd, x['file']), [d[0] for d in res.description], [['' if v is None else v for v in r] for r in res.fetchall()])
    for name in ('relations', 'stages'):
        src = rows('suite/' + name + '.csv')
        write(os.path.join(rd, ('trace-' + name if name == 'stages' else name + '-trail') + '.csv'), list(src[0]), [list(r.values()) for r in src])


if __name__ == '__main__':
    sys.exit(main())
