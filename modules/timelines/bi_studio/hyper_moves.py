# SPDX-License-Identifier: Apache-2.0
"""tableau-hyper-engine: replay moves I1-I8 as SQL in Tableau's Hyper engine over an extract.

Engine time only, no render: Tableau Desktop's own clicks need screen control on BEAST.
Builds the extract from the same Parquet files (that build is its own row), then runs each
move's tile queries five times, recomputing the month-by-area roll from the facts every time
the way a live dashboard over an extract would. Answers come from Hyper's result rows and are
compared with the DuckDB reference by bi_score-style equality.
With --rolled (tableau-hyper-agg-engine) the extract also stores the month-by-area roll, the way an
aggregated extract would: I1-I3, I5 and I6 read it, I4 and I7 still need detail (as studio-rolled does),
and I8 appends the late file's roll the way an incremental extract refresh would.
Usage: python hyper_moves.py DATASET_DIR OUT_JSONL [--keep] [--rolled]
"""
import decimal
import json
import statistics
import sys
import time
from pathlib import Path

from tableauhyperapi import HyperProcess, Connection, Telemetry, CreateMode, __version__ as HV

TIMEOUT_S = 30 * 60
GEARWELL_ASOF_DAYS = (19403, 19431, 19462, 19492, 19523)


def num(v):
    if isinstance(v, decimal.Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    return v


class Moves:
    def __init__(self, c, nyc, held_total=None, rolled=False):
        self.c, self.nyc, self.held_total, self.landed, self.rolled = c, nyc, held_total, False, rolled
        if nyc:
            self.base = """SELECT agency_id AS area, EXTRACT(YEAR FROM dt)*100+EXTRACT(MONTH FROM dt) AS period,
                             count(*) AS amount, sum(least(closed,observed)-opened) AS extra
                           FROM (SELECT r.*, DATE '1970-01-01' + CAST(opened AS INT) AS dt FROM {facts} r) r
                           CROSS JOIN snapshot GROUP BY 1,2"""
            self.facts, self.after = 'requests', '(SELECT * FROM requests UNION ALL SELECT * FROM late)'
            self.swap = 'sum(extra)'
        else:
            self.base = """WITH k AS (SELECT robot, county, valid_from, valid_to FROM tall
                             WHERE attr = 0 AND approved = 1 AND held = 0 AND county >= 0),
                           c AS (SELECT cl.month, coalesce(k.county, -1) AS county, sum(cl.paid_cents) AS paid
                             FROM {facts} cl LEFT JOIN k ON k.robot = cl.robot
                             AND cl.service_day >= k.valid_from AND cl.service_day < k.valid_to GROUP BY 1,2),
                           m AS (SELECT mm.month, coalesce(k.county, -1) AS county, count(*) AS mms
                             FROM mm LEFT JOIN k ON k.robot = mm.robot
                             AND mm.month_day >= k.valid_from AND mm.month_day < k.valid_to GROUP BY 1,2)
                         SELECT coalesce(c.month, m.month) AS period, coalesce(c.county, m.county) AS area,
                           coalesce(paid, 0) AS amount, coalesce(mms, 0) AS extra
                         FROM c FULL JOIN m ON c.month = m.month AND c.county = m.county"""
            self.facts, self.after = 'claims', '(SELECT * FROM claims UNION ALL SELECT * FROM late)'
            self.swap = 'ROUND(CAST(sum(amount) AS DOUBLE PRECISION)/nullif(sum(extra),0), 6)'

    def q(self, sql):
        return [[num(v) for v in r] for r in self.c.execute_list_query(sql)]

    def delta(self):
        if self.nyc:
            return self.base.replace('{facts}', 'late')
        return """SELECT cl.month AS period, coalesce(k.county, -1) AS area, sum(cl.paid_cents) AS amount, 0 AS extra
                  FROM late cl LEFT JOIN (SELECT robot, county, valid_from, valid_to FROM tall
                    WHERE attr = 0 AND approved = 1 AND held = 0 AND county >= 0) k ON k.robot = cl.robot
                  AND cl.service_day >= k.valid_from AND cl.service_day < k.valid_to GROUP BY 1,2"""

    def roll(self):
        if self.rolled:
            return 'SELECT * FROM rolled_after' if self.landed else 'SELECT period, area, amount, extra FROM rolled'
        return self.base.replace('{facts}', self.after if self.landed else self.facts)

    def dashboard(self, area=None, measure='amount', first=None):
        v = 'sum(amount)' if measure == 'amount' else self.swap
        w = f'WHERE area={int(area)}' if area is not None else ''
        r = f'WITH roll AS ({self.roll()}) '
        kpi = self.q(r + f'SELECT {v} FROM roll {w}')[0]
        if first is not None:
            first.append(time.perf_counter())
        return dict(kpi=kpi,
                    area=self.q(r + f'SELECT area,{v} FROM roll {w} GROUP BY 1 ORDER BY 1'),
                    trend=self.q(r + f'SELECT period,{v} FROM roll {w} GROUP BY 1 ORDER BY 1'),
                    top=self.q(r + f'SELECT area,{v} FROM roll {w} GROUP BY 1 ORDER BY 2 DESC NULLS LAST,1 LIMIT 10'))

    def days(self):
        if self.nyc:
            d = self.q('SELECT opened FROM requests GROUP BY opened ORDER BY count(*) DESC,opened LIMIT 1')[0][0]
            return list(range(d - 4, d + 1))
        return list(GEARWELL_ASOF_DAYS)

    def asof(self, d):
        if self.nyc:
            return dict(day=d, counts=self.q(f"""SELECT agency_id,count(*) FROM requests
                                                 WHERE opened<={d} AND closed>{d} GROUP BY 1 ORDER BY 1"""),
                        held=self.held_total)
        counts = sorted(self.q(f"""WITH c AS (SELECT robot, county, approved, row_number() OVER (PARTITION BY robot
                                     ORDER BY approved DESC, valid_from DESC, rowno DESC) AS r FROM tall
                                     WHERE attr = 0 AND held = 0 AND valid_from <= {d} AND {d} < valid_to)
                                   SELECT county, approved, count(*) FROM c WHERE r = 1 GROUP BY 1,2"""))
        held = self.q(f"""SELECT count(*) FROM tall WHERE attr=0 AND held=1
                          AND valid_from<={d} AND valid_to>{d}""")[0][0]
        return dict(day=d, counts=counts, held=held)

    def drill(self, p):
        if self.nyc:
            return self.q(f"""SELECT opened,count(*) FROM requests
                              WHERE EXTRACT(YEAR FROM DATE '1970-01-01' + CAST(opened AS INT))*100
                                  + EXTRACT(MONTH FROM DATE '1970-01-01' + CAST(opened AS INT)) = {p}
                              GROUP BY 1 ORDER BY 1""")
        return self.q(f'SELECT service_day,sum(paid_cents) FROM claims WHERE month={p} GROUP BY 1 ORDER BY 1')

    def run(self, move, opened):
        """One run of a move from the opening state: (ms, answer[, first_ms])."""
        t0 = time.perf_counter()
        area = next(k for k, _ in opened['top'] if k >= 0)
        if move == 'I1':
            first = []
            t = self.dashboard(first=first)
            t1 = time.perf_counter()
            return (t1 - t0) * 1000, t, (first[0] - t0) * 1000
        if move == 'I2':
            a = dict(select_area=area, tiles=self.dashboard(area))
        elif move == 'I3':
            a = dict(select_area=area, highlighted=self.dashboard(area), totals=opened)
        elif move == 'I4':
            p = max(opened['trend'], key=lambda r: r[1])[0]
            days = self.drill(p)
            ms = (time.perf_counter() - t0) * 1000
            return ms, dict(period=p, days=days, back=opened['trend']), None
        elif move == 'I5':
            a = self.dashboard(measure='swap')
        elif move == 'I6':
            t = self.dashboard(area)
            a = dict(hover_area=area, trend=t['trend'], kpi=t['kpi'])
        elif move == 'I7':
            frames, lat = [], []
            for d in self.days():
                f0 = time.perf_counter()
                frames.append(self.asof(d))
                lat.append((time.perf_counter() - f0) * 1000)
            return statistics.median(lat), frames, None
        elif move == 'I8':
            if self.rolled:
                self.c.execute_command(f'CREATE TEMPORARY TABLE rolled_after AS SELECT period, area, amount, extra FROM rolled '
                                       f'UNION ALL SELECT period, area, amount, extra FROM ({self.delta()}) d')
            self.landed = True
            try:
                t = self.dashboard()
                late = self.q('SELECT count(*) FROM late')[0][0]
            finally:
                self.landed = False
                if self.rolled:
                    self.c.execute_command('DROP TABLE rolled_after')
            a = dict(late_rows=late, tiles=t)
        return (time.perf_counter() - t0) * 1000, a, None


def main():
    folder, out = Path(sys.argv[1]), Path(sys.argv[2])
    rolled = '--rolled' in sys.argv
    bi = folder / 'bi'
    nyc = (bi / 'requests.parquet').exists()
    tables = {n: bi / f'{n}.parquet' for n in (('requests', 'snapshot', 'dict_agency') if nyc else ('claims', 'mm', 'tall'))}
    tables['late'] = bi / 'late.parquet' if nyc else folder / 'late.parquet'
    held = sum(json.loads((folder / 'manifest.json').read_text())['held'].values()) if nyc else None
    hyper_file = Path('/tmp') / f'{folder.name}.hyper'
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp:
        t0 = time.perf_counter()
        with Connection(hp.endpoint, str(hyper_file), CreateMode.CREATE_AND_REPLACE) as c:
            for n, p in tables.items():
                c.execute_command(f'CREATE TABLE "{n}" AS SELECT * FROM external(\'{p}\')')
            if rolled:
                c.execute_command(f'CREATE TABLE rolled AS {Moves(c, nyc).roll()}')
        build_ms = (time.perf_counter() - t0) * 1000
        with Connection(hp.endpoint, str(hyper_file)) as c, out.open('a', encoding='utf8') as f:
            m = Moves(c, nyc, held, rolled)
            opened = m.dashboard()
            f.write(json.dumps(dict(dataset=folder.name, kind='build', build_ms=build_ms, rolled=rolled, hyperapi=HV,
                                    hyper_bytes=hyper_file.stat().st_size)) + '\n')
            for move in ('I1', 'I2', 'I3', 'I4', 'I5', 'I6', 'I7', 'I8'):
                runs, err = [], ''
                for _ in range(5):
                    try:
                        ms, ans, first = m.run(move, opened)
                    except Exception as e:
                        err = str(e)[:300]
                        break
                    runs.append(dict(ms=ms, answer=ans, **({'first_ms': first} if first is not None else {})))
                    if ms > 300_000:
                        err = 'over 300 s; stopped repeating'
                        break
                f.write(json.dumps(dict(dataset=folder.name, kind='move', move=move, runs=runs, error=err,
                                        hyperapi=HV)) + '\n')
                f.flush()
                print(folder.name, move, [round(r['ms'], 1) for r in runs], err, flush=True)
    if '--keep' not in sys.argv:
        hyper_file.unlink()


if __name__ == '__main__':
    main()
