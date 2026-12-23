# SPDX-License-Identifier: Apache-2.0
"""Dump exact BI tile answers and print compact receipts. No GUI times inferred."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import os

ROWS = Path(__file__).resolve().parent / 'rows'
# Five distinct calendar months ending on 2023-06-15 (19523): Feb-Jun 15, 2023.
# Gearwell tall spans change on the 1st of each month, so 14-day steps duplicated 2/5 frames.
GEARWELL_ASOF_DAYS = (19403, 19431, 19462, 19492, 19523)


def read(name):
    with (ROWS / name).open(newline='', encoding='utf8') as f:
        return {row['id']: row for row in csv.DictReader(f)}


def dashboard(db, value, where=''):
    def series(key):
        return db.execute(f"""SELECT {key}, {value} FROM roll {where}
                              GROUP BY 1 ORDER BY 1""").fetchall()
    groups = series('area')
    return dict(area=groups, trend=series('period'),
                top=db.execute(f"""SELECT area,{value} FROM roll {where}
                                   GROUP BY 1 ORDER BY 2 DESC NULLS LAST,1 LIMIT 10""").fetchall(),
                kpi=db.execute(f'SELECT {value} FROM roll {where}').fetchone())


def reference(folder, out):
    import duckdb
    work = read('workloads.csv')
    with duckdb.connect(str(folder / 'coded.duckdb'), read_only=True) as db:
        db.execute(f"SET threads={os.environ.get('DERPY_BI_THREADS', '2')}; "
                   f"SET memory_limit='{os.environ.get('DERPY_BI_MEMORY', '2000MB')}'")
        if os.environ.get('DERPY_BI_TEMP'):
            db.execute(f"SET temp_directory='{os.environ['DERPY_BI_TEMP']}'")

        def query(sql):
            return db.execute(sql).fetchall()

        nyc = ('requests',) in query('SHOW TABLES')
        if nyc:
            meta = json.loads((folder / 'manifest.json').read_text())
            scale = meta['scale']
            dataset = 'nyc-311'
            held = sum(meta['held'].values())
            base = """SELECT agency_id area_id, year(dt)*100+month(dt) AS period_id,
                        count(*),sum(least(closed,observed)-opened)
                      FROM (SELECT *, DATE '1970-01-01'+opened::INT dt FROM requests) r
                      CROSS JOIN snapshot WHERE request%100<>0 GROUP BY 1,2"""
            after = base.replace('request%100<>0', 'true')
            late = 'SELECT * FROM requests WHERE request%100=0'
            db.execute("COPY (" + late + ") TO ? (FORMAT PARQUET)", [str(out / 'late.parquet')])
            swap = 'sum(extra)'
            day = query("""SELECT opened FROM requests WHERE request%100<>0
                           GROUP BY opened ORDER BY count(*) DESC,opened LIMIT 1""")[0][0]
            days = range(day-4, day+1)
            drill = """SELECT opened,count(*) FROM requests WHERE request%100<>0
                       AND strftime(DATE '1970-01-01'+opened::INT,'%Y%m')::INT={} GROUP BY 1 ORDER BY 1"""
        else:
            dataset = 'gearwell-bonkers'
            scale = query('SELECT max(robot)+1 FROM mm')[0][0] // 5000
            base = work['W1']['duckdb_sql']
            after = base.replace('FROM claims cl', 'FROM (FROM claims UNION ALL FROM claims_append) cl')
            late = 'FROM claims_append'
            swap = 'round(sum(amount)/nullif(sum(extra),0),6)'
            days = GEARWELL_ASOF_DAYS
            drill = 'SELECT service_day,sum(paid_cents) FROM claims WHERE month={} GROUP BY 1 ORDER BY 1'

        def load(sql):
            keys = 'area,period' if nyc else 'period,area'
            db.execute(f'CREATE OR REPLACE TEMP TABLE roll({keys},amount,extra) AS {sql}')

        load(base)
        # A driver-free file route for Desktop. Keep the two facts at their native grains.
        sources = {'requests': 'SELECT * FROM requests WHERE request%100<>0',
                   'snapshot': 'FROM snapshot', 'dict_agency': 'FROM dict_agency'} if nyc else {
                       name: 'FROM ' + name for name in ('claims', 'mm', 'tall')}
        for name, sql in sources.items():
            db.execute(f"COPY ({sql}) TO ? (FORMAT PARQUET)", [str(out / (name + '.parquet'))])
        db.execute("COPY (FROM roll ORDER BY period,area) TO ? (FORMAT PARQUET)", [str(out / 'rolled.parquet')])
        value = 'sum(amount)'
        opened = dashboard(db, value)
        area = next(k for k, _ in opened['top'] if k >= 0)
        period = max(opened['trend'], key=lambda r: r[1])[0]
        chosen = dashboard(db, value, f'WHERE area={area}')
        answers = {
            'I1': opened, 'I2': dict(select_area=area, tiles=chosen),
            'I3': dict(select_area=area, highlighted=chosen, totals=opened),
            'I4': dict(period=period, days=query(drill.format(period)), back=opened['trend']),
            'I5': dashboard(db, swap),
            'I6': dict(hover_area=area, trend=chosen['trend'], kpi=chosen['kpi']),
            'I7': [],
        }
        for d in days:
            if nyc:
                counts = query(f"""SELECT agency_id,count(*) FROM requests WHERE request%100<>0
                                  AND opened<={d} AND closed>{d} GROUP BY 1 ORDER BY 1""")
            else:
                counts = sorted(query(work['W2']['duckdb_sql'].replace('19523', str(d))))
                held = query(f"""SELECT count(*) FROM tall WHERE attr=0 AND held=1
                                 AND valid_from<={d} AND valid_to>{d}""")[0][0]
            answers['I7'].append(dict(day=d, counts=counts, held=held))
        load(after)
        answers['I8'] = dict(late_rows=query(f'SELECT count(*) FROM ({late})')[0][0],
                             tiles=dashboard(db, value))
        total = query('SELECT count(*) FROM requests' if nyc else
                      'SELECT sum(paid_cents) FROM claims UNION ALL SELECT sum(paid_cents) FROM claims_append')
        assert answers['I8']['tiles']['kpi'][0] == sum(r[0] for r in total)
        assert sum(v for _, v in answers['I4']['days']) == dict(opened['trend'])[period]
        assert sum(v for _, v in opened['area']) == opened['kpi'][0]
        return dataset, scale, answers


def write(folder, out):
    import duckdb
    out.mkdir(exist_ok=True)
    dataset, scale, answers = reference(folder, out)
    writer = csv.writer(sys.stdout, lineterminator='\n')
    for move, row in read('interactions.csv').items():
        answer = answers[move]
        raw = json.dumps(answer, sort_keys=True, separators=(',', ':')).encode()
        (out / (move + '.json')).write_bytes(raw)
        writer.writerow([dataset, scale, move, row['snappy_ms'], duckdb.__version__,
                         hashlib.sha256(raw).hexdigest(), raw.decode()])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    write(args.folder, args.folder / 'bi')
