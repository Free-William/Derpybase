"""World in numbers: Gapminder Fast Track and land borders as five related tables for Studio.

    python build.py --cache /tmp/wd-cache --out ../../../semantic-layer/ux/suite
    python build.py --cache /tmp/wd-cache --parquet /tmp/wd-parquet     # also Parquet copies
    python build.py --cache /tmp/wd-cache --pin                         # record new sha256s in rows/files.csv

What goes in is rows: rows/indicators.csv picks the series (star=1 also become columns of the yearly table),
rows/files.csv names every file with its sha256, rows/tables.csv says what each table is, its grain and key.
DuckDB does the joins; every SQL step is a row in rows/steps.csv. The outputs are the suite's data files plus the
rows the suite reads (datasets-world.csv, fields-world.csv, drill-world.csv, relations-world.csv, sources-world.csv,
contexts-world.csv)."""
import argparse
import csv
import hashlib
import os
import sys
import urllib.request

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
FASTTRACK = 'https://raw.githubusercontent.com/open-numbers/ddf--gapminder--fasttrack/master/'


def rows(name):
    with open(os.path.join(HERE, 'rows', name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write(path, header, data):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(data)


def fetch(cache, src, pin):
    path = os.path.join(cache, src['id'])
    if not os.path.exists(path):
        os.makedirs(cache, exist_ok=True)
        req = urllib.request.Request(src['url'], headers={'User-Agent': 'derpybase-world-suite'})
        with urllib.request.urlopen(req, timeout=60) as r, open(path + '.part', 'wb') as f:
            f.write(r.read())
        os.replace(path + '.part', path)
    digest = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    if pin:
        src['sha256'] = digest
    elif src['sha256'] and src['sha256'] != digest:
        raise SystemExit('%s changed upstream (sha256 %s, rows say %s); rerun with --pin after a look' % (src['id'], digest, src['sha256']))
    return path


def sources(indicators):
    """rows/files.csv plus one datapoints file per picked indicator (their urls follow indicators.csv file column, from Fast Track's datapackage.json)."""
    have = {s['id']: s for s in rows('files.csv')}
    for ind in indicators:
        sid = 'dp-' + ind['concept']
        if sid not in have:
            have[sid] = {'id': sid, 'url': FASTTRACK + ind['file'],
                         'licence': 'CC-BY-4.0', 'credit': 'Based on free material from GAPMINDER.ORG, CC-BY LICENSE', 'sha256': ''}
    return have


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', default=os.path.join(HERE, '.cache'))
    ap.add_argument('--out', default=os.path.join(HERE, '..', '..', '..', 'semantic-layer', 'ux', 'suite'))
    ap.add_argument('--parquet')
    ap.add_argument('--pin', action='store_true')
    a = ap.parse_args()
    settings = {r['setting']: r['value'] for r in rows('settings.csv')}
    indicators = rows('indicators.csv')
    srcs = sources(indicators)
    paths = {sid: fetch(a.cache, s, a.pin) for sid, s in srcs.items()}
    if a.pin:
        write(os.path.join(HERE, 'rows', 'files.csv'), ['id', 'url', 'licence', 'credit', 'sha256'],
              [[s[k] for k in ('id', 'url', 'licence', 'credit', 'sha256')] for s in srcs.values()])
    con = duckdb.connect()
    for k, v in settings.items():
        con.execute('SET VARIABLE %s = ?' % k, [int(v) if v.lstrip('-').isdigit() else v])
    # every datapoints file into one tall table: (geo, year, concept, value)
    con.execute('CREATE TABLE dp (geo VARCHAR, year INTEGER, concept VARCHAR, value DOUBLE)')
    for ind in indicators:
        p = paths['dp-' + ind['concept']]
        con.execute("INSERT INTO dp SELECT #1, TRY_CAST(#2 AS INTEGER), ?, TRY_CAST(#3 AS DOUBLE) FROM read_csv(?, all_varchar=true, header=true)",
                    [ind['concept'], p])
    con.execute("CREATE TABLE ind AS SELECT * FROM read_csv(?, all_varchar=true, header=true)", [os.path.join(HERE, 'rows', 'indicators.csv')])
    con.execute("CREATE TABLE labels AS SELECT * FROM read_csv(?, all_varchar=true, header=true)", [os.path.join(HERE, 'rows', 'labels.csv')])
    con.execute("CREATE TABLE concepts AS SELECT * FROM read_csv(?, all_varchar=true, header=true)", [paths['concepts']])
    con.execute("CREATE TABLE tags AS SELECT * FROM read_csv(?, all_varchar=true, header=true)", [paths['tags']])
    con.execute("CREATE TABLE geo AS SELECT * FROM read_csv(?, all_varchar=true, header=true)", [paths['countries']])
    con.execute("CREATE TABLE ml AS SELECT * FROM read_json(?, maximum_object_size=100000000)", [paths['borders']])
    steps = rows('steps.csv')
    for s in steps:
        con.execute(s['sql'] or pivot(indicators))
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
        print('%-16s %6d rows %3d columns' % (t['id'], len(data), len(head)))
    suite_rows(con, a.out, tables, indicators)


def pivot(indicators):
    """The one step written from rows rather than stored as SQL: v_year's columns are the star=1 indicators."""
    cols = ',\n  '.join("max(value) FILTER (WHERE concept = '%s') AS %s" % (r['concept'], r['field'])
                         for r in indicators if r['star'] == '1')
    return ("CREATE VIEW v_year AS SELECT k.name AS country, o.year, (o.year // 10 * 10)::VARCHAR || 's' AS decade, c.region, c.income_group,\n  " + cols +
            "\nFROM obs o JOIN keep k ON k.geo = o.geo JOIN v_country c ON c.country = k.name GROUP BY 1, 2, 3, 4, 5 ORDER BY 1, 2")


def fmt(v):
    if v is None:
        return ''
    if isinstance(v, float):
        return ('%.4g' % v) if abs(v) < 1e4 else str(round(v))
    return v


def suite_rows(con, out, tables, indicators):
    """The rows the suite reads, written from rows/fields.csv (hand-written meanings) and the indicator picks."""
    rd = os.path.join(out, 'rows')
    write(os.path.join(rd, 'datasets-world.csv'),
          ['id', 'title', 'blurb', 'grain', 'licence', 'credit', 'source_url', 'best_for', 'file', 'kind', 'holds'],
          [[t['id'], t['title'], t['blurb'], t['grain'], t['licence'], t['credit'], t['source_url'], t['best_for'],
            'data/%s.csv' % t['id'], 'real', '0'] for t in tables])
    fields = [[f['dataset'], f['field'], f['kind'], f['label'], f['unit'], f['about'], f['source_field'], '0', f['agg']]
              for f in rows('suite/fields.csv')]
    about = dict(con.execute("SELECT concept, coalesce(description, name) FROM concepts").fetchall())
    for ind in indicators:
        if ind['star'] == '1':
            fields.append(['wd-year', ind['field'], 'measure', ind['label'], ind['unit'],
                           (about.get(ind['concept']) or ind['label']).strip(), 'fasttrack:' + ind['concept'], '0',
                           'sum' if ind['concept'] == 'pop' else 'mean'])
    write(os.path.join(rd, 'fields-world.csv'), ['dataset', 'field', 'kind', 'label', 'unit', 'about', 'source_field', 'synthetic', 'agg'], fields)
    for name in ('drill', 'relations', 'sources', 'contexts', 'keysets'):
        src = rows('suite/' + name + '.csv')
        write(os.path.join(rd, name + '-world.csv'), list(src[0]), [list(r.values()) for r in src])


if __name__ == '__main__':
    sys.exit(main())
