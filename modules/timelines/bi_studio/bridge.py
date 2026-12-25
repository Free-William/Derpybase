# SPDX-License-Identifier: Apache-2.0
"""Studio's side of the BI head-to-head: a localhost bridge over one dataset folder.

studio-live asks this bridge for every tile, computed from the facts on each move.
studio-rolled loads the month-by-area aggregate once and computes tiles in the page;
it asks the bridge only for the day drill (I4), the as-of frames (I7) and the late-file
delta (I8), because the aggregate has no days, history or late rows. That fallback is
disclosed in every capture.

Usage: python bridge.py DATASET_DIR [--port 8790]
"""
import argparse
import csv
import json
import os
import shutil
import sys
import threading
import time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import duckdb

HERE = Path(__file__).resolve().parent
ROWS = HERE.parent / 'rows'
sys.path.insert(0, str(HERE.parent))
from bi_reference import GEARWELL_ASOF_DAYS


def workload(wid):
    with (ROWS / 'workloads.csv').open(newline='', encoding='utf8') as f:
        return {r['id']: r for r in csv.DictReader(f)}[wid]['duckdb_sql']


class Data:
    def __init__(self, folder):
        self.folder = Path(folder)
        bi = self.folder / 'bi'
        self.db = duckdb.connect()
        self.db.execute("SET threads=8")
        # BEAST also serves local models: cap DuckDB so a big rung spills to disk instead of paging the box.
        self.db.execute(f"SET memory_limit='{os.environ.get('DERPY_BI_MEMORY', '6GB')}'")
        if os.environ.get('DERPY_BI_TEMP'):
            self.db.execute(f"SET temp_directory='{os.environ['DERPY_BI_TEMP']}'")
        self.lock = threading.Lock()
        self.landed = False
        self.land_perf = 0.0
        self.listeners = []
        self.nyc = (bi / 'requests.parquet').exists()
        self.late_src = bi / 'late.parquet' if self.nyc else self.folder / 'late.parquet'
        self.late_landed = bi / 'late_landed.parquet'
        if self.late_landed.exists():
            self.late_landed.unlink()
        q = lambda p: str(p).replace("'", "''")
        if self.nyc:
            meta = json.loads((self.folder / 'manifest.json').read_text())
            self.held_total = sum(meta['held'].values())
            for name in ('requests', 'snapshot', 'dict_agency'):
                self.db.execute(f"CREATE VIEW {name} AS FROM '{q(bi / (name + '.parquet'))}'")
            self.base = """SELECT agency_id AS area, year(dt)*100+month(dt) AS period,
                             count(*) AS amount, sum(least(closed,observed)-opened) AS extra
                           FROM (SELECT *, DATE '1970-01-01'+opened::INT dt FROM {facts}) r
                           CROSS JOIN snapshot GROUP BY 1,2"""
            self.facts, self.facts_after = 'requests', '(FROM requests UNION ALL FROM late)'
            self.swap = 'sum(extra)'
        else:
            for name in ('claims', 'mm', 'tall'):
                self.db.execute(f"CREATE VIEW {name} AS FROM '{q(bi / (name + '.parquet'))}'")
            w1 = workload('W1').replace('FROM claims cl', 'FROM {facts} cl')
            self.base = f"SELECT * FROM ({w1}) t(period, area, amount, extra)"
            self.facts, self.facts_after = 'claims', '(FROM claims UNION ALL FROM late)'
            self.swap = 'round(sum(amount)/nullif(sum(extra),0),6)'

    def land_file(self):
        """Land late.parquet on disk and bind the late view to the landed copy."""
        q = lambda p: str(p).replace("'", "''")
        with self.lock:
            shutil.copyfile(self.late_src, self.late_landed)
            self.db.execute(f"CREATE OR REPLACE VIEW late AS FROM '{q(self.late_landed)}'")
            self.landed = True
            self.land_perf = time.perf_counter()

    def restore_file(self):
        with self.lock:
            self.landed = False
            self.land_perf = 0.0
            self.db.execute("DROP VIEW IF EXISTS late")
            if self.late_landed.exists():
                self.late_landed.unlink()

    def roll(self):
        return self.base.replace('{facts}', self.facts_after if self.landed else self.facts)

    def rows(self, sql, args=()):
        with self.lock:
            cur = self.db.cursor()
        return [list(r) for r in cur.execute(sql, args).fetchall()]

    def dashboard(self, area=None, measure='amount'):
        value = 'sum(amount)' if measure == 'amount' else self.swap
        where = f'WHERE area={int(area)}' if area is not None else ''
        r = f'WITH roll AS ({self.roll()}) '
        series = lambda key: self.rows(r + f'SELECT {key},{value} FROM roll {where} GROUP BY 1 ORDER BY 1')
        return dict(area=series('area'), trend=series('period'),
                    top=self.rows(r + f'SELECT area,{value} FROM roll {where} GROUP BY 1 ORDER BY 2 DESC NULLS LAST,1 LIMIT 10'),
                    kpi=self.rows(r + f'SELECT {value} FROM roll {where}')[0])

    def marks(self, n):
        import numpy as np
        t = self.db.execute(f"""SELECT service_day, paid_cents, category FROM '{self.folder / 'bi' / 'claims.parquet'}'
                               ORDER BY robot, service_day, paid_cents, category LIMIT {int(n)}""").fetchnumpy()
        return (t['service_day'].astype(np.float32), t['paid_cents'].astype(np.float64), t['category'].astype(np.uint8))

    def rolled(self):
        r = self.rows(f"SELECT period, area, amount, extra FROM '{self.folder / 'bi' / 'rolled.parquet'}' ORDER BY period, area")
        return r

    def drill(self, period):
        src = self.facts_after if self.landed else self.facts
        if self.nyc:
            return self.rows(f"""SELECT opened,count(*) FROM {src}
                                WHERE strftime(DATE '1970-01-01'+opened::INT,'%Y%m')::INT=? GROUP BY 1 ORDER BY 1""", [int(period)])
        return self.rows(f'SELECT service_day,sum(paid_cents) FROM {src} WHERE month=? GROUP BY 1 ORDER BY 1', [int(period)])

    def asof_days(self):
        if self.nyc:
            day = self.rows('SELECT opened FROM requests GROUP BY opened ORDER BY count(*) DESC,opened LIMIT 1')[0][0]
            return list(range(day - 4, day + 1))
        return list(GEARWELL_ASOF_DAYS)

    def asof(self, d):
        d = int(d)
        if self.nyc:
            counts = self.rows(f"""SELECT agency_id,count(*) FROM requests
                                   WHERE opened<={d} AND closed>{d} GROUP BY 1 ORDER BY 1""")
            return dict(day=d, counts=counts, held=self.held_total)
        counts = sorted(self.rows(workload('W2').replace('19523', str(d))))
        held = self.rows(f"""SELECT count(*) FROM tall WHERE attr=0 AND held=1
                              AND valid_from<={d} AND valid_to>{d}""")[0][0]
        return dict(day=d, counts=counts, held=held)

    def late_delta(self):
        """The late file's own month-by-area rows, for the rolled page to add in."""
        if self.nyc:
            sql = self.base.replace('{facts}', 'late')
        else:
            # Query only late LEFT JOIN k (never re-scan mm) and keep net-zero new (period, area) keys.
            sql = """SELECT cl.month AS period, coalesce(k.county, -1) AS area,
                            sum(cl.paid_cents) AS amount, 0 AS extra
                     FROM late cl
                     LEFT JOIN (SELECT robot, county, valid_from, valid_to FROM tall
                                WHERE attr = 0 AND approved = 1 AND held = 0 AND county >= 0) k
                       ON k.robot = cl.robot AND cl.service_day >= k.valid_from AND cl.service_day < k.valid_to
                     GROUP BY 1, 2"""
        cols = 'period, area, amount, extra'
        return self.rows(f'SELECT {cols} FROM ({sql}) ORDER BY 1,2'), self.rows('SELECT count(*) FROM late')[0][0]


def serve(folder, port):
    data = Data(folder)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, body, kind='application/json'):
            raw = body if isinstance(body, bytes) else json.dumps(body, separators=(',', ':')).encode()
            self.send_response(200)
            self.send_header('Content-Type', kind)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            u = urlparse(self.path)
            a = {k: v[0] for k, v in parse_qs(u.query).items()}
            p = u.path
            try:
                if p in ('/', '/studio_bi.html'):
                    return self.send((HERE / 'studio_bi.html').read_bytes(), 'text/html; charset=utf-8')
                if p == '/load.html':
                    return self.send((HERE / 'load.html').read_bytes(), 'text/html; charset=utf-8')
                if p == '/marks':
                    # dashboard load (cloud/355): N claim marks as float32 x, float32 y, uint8 category
                    n = int(a['n'])
                    x, y, c = data.marks(n)
                    return self.send(x.tobytes() + y.tobytes() + c.tobytes(), 'application/octet-stream')
                if p == '/meta':
                    return self.send(dict(nyc=data.nyc, days=data.asof_days(), landed=data.landed))
                if p == '/live':
                    area = int(a['area']) if a.get('area') not in (None, '') else None
                    return self.send(data.dashboard(area, a.get('measure', 'amount')))
                if p == '/rolled':
                    return self.send(data.rolled())
                if p == '/drill':
                    return self.send(data.drill(a['period']))
                if p == '/asof':
                    return self.send(data.asof(a['day']))
                if p == '/wait-land':
                    # long poll: answers when a late file lands (or after 60 s)
                    ev = threading.Event()
                    data.listeners.append(ev)
                    ev.wait(60)
                    elapsed_ms = (time.perf_counter() - data.land_perf) * 1000 if data.landed else 0.0
                    return self.send(dict(landed=data.landed, elapsed_ms=elapsed_ms))
                if p == '/delta':
                    rows, n = data.late_delta()
                    return self.send(dict(rows=rows, late_rows=n))
                if p == '/late-count':
                    return self.send(dict(late_rows=data.rows('SELECT count(*) FROM late')[0][0]))
                if p == '/land':
                    data.land_file()
                    for ev in data.listeners:
                        ev.set()
                    data.listeners.clear()
                    return self.send(dict(ok=True))
                if p == '/restore':
                    data.restore_file()
                    return self.send(dict(ok=True))
                self.send_error(404)
            except Exception as e:  # the page shows it; a refused move is a result too
                self.send(dict(error=str(e)))

    class Server(ThreadingHTTPServer):
        def handle_error(self, request, client_address):
            pass   # a reloaded page drops its long poll; that is not an error

    Server(('127.0.0.1', port), H).serve_forever()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder')
    ap.add_argument('--port', type=int, default=8790)
    args = ap.parse_args()
    serve(args.folder, args.port)
