# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The shared bench data for every timeline: Gearwell-at-scale robots (synthetic; docs/33-how-we-make-synthetic-data.md),
made by the scale kit's own generator, then coded to plain integer columns (rows/columns.csv) so any engine in any
language reads the same bytes. Writes DIR/coded.duckdb, DIR/coded.sqlite and DIR/<table>.<column>.<i32|i64> + DIR/manifest.json.

Usage: python make.py --scale 20 --out /tmp/timelines-20"""
import argparse
import csv
import json
import os
import sqlite3
import sys
import time

import duckdb
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'derpish', 'findings', 'browser', 'scale'))
import gen  # noqa: E402  (the scale kit's generator, unchanged)

CODED = {
    'claims': """SELECT CAST(robot AS INT) AS robot, CAST(service_day - DATE '1970-01-01' AS INT) AS service_day,
        CAST((year(service_day) - 2022) * 12 + month(service_day) - 1 AS INT) AS month,
        CAST(round(paid * 100) AS BIGINT) AS paid_cents,
        CAST(CASE category WHEN 'professional' THEN 0 WHEN 'pharmacy' THEN 1 WHEN 'outpatient' THEN 2 ELSE 3 END AS INT) AS category,
        CAST(CASE status WHEN 'original' THEN 0 WHEN 'void' THEN 1 ELSE 2 END AS INT) AS status,
        CAST(year(service_day) AS INT) AS year
      FROM g.claims ORDER BY claim""",
    'mm': """SELECT CAST(robot AS INT) AS robot, CAST((year(month) - 2022) * 12 + month(month) - 1 AS INT) AS month,
        CAST(month - DATE '1970-01-01' AS INT) AS month_day FROM g.mm ORDER BY robot, month""",
    'tall': """SELECT CAST(row_number() OVER () - 1 AS INT) AS rowno, CAST(entity AS INT) AS robot,
        CAST(CASE attr WHEN 'county' THEN 0 WHEN 'dual' THEN 1 ELSE 2 END AS INT) AS attr,
        CAST(CASE WHEN attr = 'county' THEN coalesce(CAST(substr(value, 2) AS INT), -1)
                  WHEN attr = 'dual' THEN CAST(value = 'full' AS INT) ELSE CAST(value AS INT) END AS INT) AS county,
        CAST(valid_from - DATE '1970-01-01' AS INT) AS valid_from, CAST(valid_to - DATE '1970-01-01' AS INT) AS valid_to,
        CAST(approval = 'approved' AS INT) AS approved, CAST(hold IS NOT NULL AS INT) AS held FROM g.tall""",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scale', type=int, default=20)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    out = a.out or '/tmp/timelines-%d' % a.scale
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    raw = os.path.join(out, 'gen.duckdb')
    for p in (raw, os.path.join(out, 'coded.duckdb'), os.path.join(out, 'coded.sqlite')):
        if os.path.exists(p):
            os.remove(p)
    g = duckdb.connect(raw)
    gen.build(g, a.scale)
    g.close()
    con = duckdb.connect(os.path.join(out, 'coded.duckdb'))
    con.execute(f"ATTACH '{raw}' AS g (READ_ONLY)")
    types = {(r['table'], r['column']): r['type'] for r in csv.DictReader(open(os.path.join(HERE, 'rows', 'columns.csv')))}
    man = {'scale': a.scale, 'tables': {}}
    lite = sqlite3.connect(os.path.join(out, 'coded.sqlite'))
    for tb, q in CODED.items():
        con.execute(f'CREATE TABLE {tb} AS {q}')
        cols = [c for (t, c) in types if t == tb]
        arrs = con.execute(f'SELECT {", ".join(cols)} FROM {tb}').fetchnumpy()
        n = len(arrs[cols[0]])
        man['tables'][tb] = {'rows': n, 'columns': cols}
        for c in cols:
            dt = np.int64 if types[(tb, c)] == 'i64' else np.int32
            np.ascontiguousarray(arrs[c], dtype=dt).tofile(os.path.join(out, f'{tb}.{c}.{types[(tb, c)]}'))
        lite.execute(f'CREATE TABLE {tb} ({", ".join(c + " INTEGER" for c in cols)})')
        lite.executemany(f'INSERT INTO {tb} VALUES ({",".join("?" * len(cols))})',
                         zip(*[arrs[c].tolist() for c in cols]))
    lite.execute('CREATE INDEX tall_key ON tall (robot, attr, valid_from)')
    lite.commit()
    lite.close()
    # W4's append: 1% of claims again (a second delivery of the same shape, one cent more), kept apart
    con.execute("CREATE TABLE claims_append AS SELECT robot, service_day, month, paid_cents + 1 AS paid_cents, category, "
                "status, year FROM claims USING SAMPLE 1 PERCENT (reservoir, 7)")
    cols = man['tables']['claims']['columns']
    arrs = con.execute(f'SELECT {", ".join(cols)} FROM claims_append').fetchnumpy()
    man['tables']['claims_append'] = {'rows': len(arrs[cols[0]]), 'columns': cols}
    for c in cols:
        dt = np.int64 if types[('claims', c)] == 'i64' else np.int32
        np.ascontiguousarray(arrs[c], dtype=dt).tofile(os.path.join(out, f'claims_append.{c}.{types[("claims", c)]}'))
    con.close()
    os.remove(raw)
    json.dump(man, open(os.path.join(out, 'manifest.json'), 'w'), indent=1)
    print(json.dumps({'out': out, 'seconds': round(time.time() - t0, 1),
                      'rows': {t: v['rows'] for t, v in man['tables'].items()}}))


if __name__ == '__main__':
    main()
