# SPDX-License-Identifier: Apache-2.0
"""Dashboard load on this machine's GPU (cloud/355): 4, 8 and 16 linked sheets, and 1M+ marks.

Drives load.html in a real browser with real input, five runs per move from a fresh page, and
checks every answer against DuckDB computed here, independently of the page:
  sheets: each sheet's series from the month-by-area aggregate (amount, or the swap measure)
  marks:  how many marks of each category the first N claims hold, and the hovered mark's values
Writes one capture per (load, engine, move) in the shape bi_score.py reads; scale is named the
way DERPY's rows name it (200-sheets8, marks-1000000).
Usage: python load_drive.py DATASET_DIR OUT_DIR [--sheets 4,8,16] [--marks 1000000,2000000]
"""
import argparse
import datetime
import json
import subprocess
import sys
import time
from pathlib import Path

import duckdb
from playwright.sync_api import sync_playwright

from drive import GPU_ARGS, call, wait_for

HERE = Path(__file__).resolve().parent
TIMEOUT_S = 300


class Expect:
    def __init__(self, folder):
        self.bi = Path(folder) / 'bi'
        self.db = duckdb.connect()
        self.nyc = (self.bi / 'requests.parquet').exists()

    def series(self, tile, measure, area=None):
        key = 'area' if tile == 'area' else 'period'
        if measure == 'amount':
            v = 'sum(amount)'
        else:
            v = 'sum(extra)' if self.nyc else 'round(sum(amount) / nullif(sum(extra), 0), 6)'
        w = f'WHERE area = {int(area)}' if area is not None else ''
        rows = self.db.execute(f"SELECT {key}, {v} FROM '{self.bi / 'rolled.parquet'}' {w} GROUP BY 1 ORDER BY 1").fetchall()
        return [[int(k), (int(x) if float(x).is_integer() else float(x)) if x is not None else None] for k, x in rows]

    def sheets(self, n, measure='amount', area=None, hi=None):
        out = []
        for i in range(n):
            tile = 'trend' if i % 2 else 'area'
            swap = (i >> 1) % 2 == 1
            m = 'amount' if (measure == 'amount') != swap else 'swap'
            a = hi if (hi is not None and tile == 'trend') else area
            out.append(dict(tile=tile, measure=m, series=self.series(tile, m, a)))
        return out

    def marks(self, n):
        q = f"""SELECT service_day, paid_cents, category FROM '{self.bi / 'claims.parquet'}'
                ORDER BY robot, service_day, paid_cents, category LIMIT {int(n)}"""
        counts = dict(self.db.execute(f'SELECT category, count(*) FROM ({q}) GROUP BY 1').fetchall())
        return [int(counts.get(c, 0)) for c in range(4)], q

    def mark(self, q, i):
        d, p, c = self.db.execute(f'SELECT * FROM ({q}) LIMIT 1 OFFSET {int(i)}').fetchone()
        return dict(day=float(d), paid_cents=int(p), category=int(c))

    def hover_target(self, q, target_idx):
        """Compute the expected 512x256 log-Y cell owner independently in DuckDB (never from the page)."""
        import math
        rows = self.db.execute(q).fetchall()
        xs = [float(r[0]) for r in rows]
        ys = [float(r[1]) for r in rows]
        ls = [math.copysign(math.log1p(abs(v)), v) if v != 0 else 0.0 for v in ys]
        x0, x1 = min(xs), max(xs) + 1.0
        l0, l1 = min(ls), max(ls) + 1e-6
        def cell(i):
            px = ((xs[i] - x0) / (x1 - x0)) * 0.95 + 0.025
            py = ((ls[i] - l0) / (l1 - l0)) * 0.95 + 0.025
            gx, gy = int(math.floor(px * 512)), int(math.floor(py * 256))
            return -1 if gx < 0 or gy < 0 or gx >= 512 or gy >= 256 else gy * 512 + gx
        want_cell = cell(target_idx)
        owner = target_idx
        for i in range(len(rows) - 1, -1, -1):
            if cell(i) == want_cell:
                owner = i
                break
        return owner, dict(day=float(rows[owner][0]), paid_cents=int(rows[owner][1]), category=int(rows[owner][2]))


def fresh(page, port, query):
    page.goto(f'http://127.0.0.1:{port}/load.html?{query}')
    wait_for(page, "window.H && (H.errors.length || (H.log.length && H.log[0].move==='I1'))", TIMEOUT_S)
    if page.evaluate('H.errors.length'):
        raise RuntimeError(page.evaluate('H.errors[0]'))
    page.mouse.move(2, 2)


def nth(page, move):
    wait_for(page, f"H.log.some(x=>x.move==='{move}') || H.errors.length", TIMEOUT_S)
    return page.evaluate(f"H.log.filter(x=>x.move==='{move}').pop()")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--sheets', default='4,8,16')
    ap.add_argument('--marks', default='1000000,2000000')
    ap.add_argument('--engines', default='studio-rolled,studio-live')
    ap.add_argument('--scale', default='200')
    ap.add_argument('--port', type=int, default=8791)
    ap.add_argument('--channel', default='msedge')
    ap.add_argument('--share', action='store_true', help='live sheets share identical queries (scale gets -shared)')
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    ex = Expect(a.folder)
    bridge = subprocess.Popen([sys.executable, str(HERE / 'bridge.py'), str(a.folder), '--port', str(a.port)])
    try:
        for _ in range(60):
            try:
                call(a.port, '/meta'); break
            except Exception:
                time.sleep(0.5)
        with sync_playwright() as p:
            browser = p.chromium.launch(channel=a.channel, headless=False, args=GPU_ARGS)
            page = browser.new_page(viewport={'width': 1380, 'height': 860})
            jobs = [('sheets', int(n), e) for n in filter(None, a.sheets.split(',')) for e in a.engines.split(',')]
            jobs += [('marks', int(n), 'studio-rolled') for n in filter(None, a.marks.split(','))]
            for kind, n, engine in jobs:
                query = f"sheets={n}&engine={engine.split('-')[1]}" if kind == 'sheets' else f'marks={n}'
                if a.share and kind == 'sheets':
                    query += '&share=1'
                fresh(page, a.port, query)
                adapter = page.evaluate('H.adapter')
                scale = (f'{a.scale}-sheets{n}' + ('-shared' if a.share else '')) if kind == 'sheets' else f'marks-{n}'
                moves = ('I1', 'I2', 'I3', 'I5') if kind == 'sheets' else ('I1', 'I2', 'I3', 'I5', 'I6')
                if kind == 'marks':
                    counts, q = ex.marks(n)
                for move in moves:
                    cap = dict(at=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), machine='beast',
                               dataset='gearwell-bonkers', scale=scale, move=move, engine=engine, load=kind, size=n,
                               source=f'studio load page log: input event to second animation frame after draw, '
                                      f'{a.channel} on {adapter.get("renderer", "?")} webgpu={adapter.get("webgpu")}',
                               adapter=adapter, runs=[], errors=[], expected=None)
                    for rep in range(5):
                        try:
                            fresh(page, a.port, query)
                            if kind == 'sheets':
                                area = page.evaluate('H.pickArea()')
                                if move == 'I1':
                                    want = ex.sheets(n)
                                elif move == 'I2':
                                    page.mouse.click(*page.evaluate(f'H.filterButton({area})'))
                                    want = dict(area=area, sheets=ex.sheets(n, area=area))
                                elif move == 'I3':
                                    page.mouse.click(*page.evaluate(f'H.barIn0({area})'))
                                    want = dict(hi=area, sheets=ex.sheets(n, hi=area))
                                elif move == 'I5':
                                    page.mouse.click(*page.evaluate("H.center('swap')"))
                                    want = dict(measure='swap', sheets=ex.sheets(n, measure='swap'))
                            else:
                                if move == 'I1':
                                    want = dict(marks=n, plotted=n, truncated=False, counts=counts)
                                elif move == 'I2':
                                    page.mouse.click(*page.evaluate('H.filterCat(1)'))
                                    want = dict(category=1, shown=counts[1], plotted=n)
                                elif move == 'I3':
                                    page.mouse.click(*page.evaluate('H.highlightCat(2)'))
                                    want = dict(highlight=2, highlighted=counts[2], plotted=n)
                                elif move == 'I5':
                                    page.mouse.click(*page.evaluate("H.center('swap')"))
                                    want = dict(linear=1, plotted=n)
                                elif move == 'I6':
                                    i, expected_mark = ex.hover_target(q, n // 2)
                                    page.mouse.move(*page.evaluate(f'H.markAt({i})'))
                                    want = dict(index=i, **expected_mark)
                            r = nth(page, move)
                            run = dict(ms=r['ms'], answer=r['answer'], agree=r['answer'] == want)
                            if move == 'I1':
                                run['first_ms'] = r['ms']
                                if kind == 'marks':
                                    run['lit_pixels'] = page.evaluate("H.log[0].lit_pixels")
                            cap['runs'].append(run)
                            cap['expected'] = want
                        except Exception as e:
                            cap['errors'].append(f'rep {rep + 1}: {str(e)[:300]}')
                            break
                    (a.out / f'load-{scale}-{engine}-{move}.json').write_text(json.dumps(cap), encoding='utf8')
                    print(scale, engine, move, [round(r['ms'], 1) for r in cap['runs']],
                          'agree' if cap['runs'] and all(r['agree'] for r in cap['runs']) else 'DISAGREE', cap['errors'][:1], flush=True)
            browser.close()
    finally:
        bridge.terminate()


if __name__ == '__main__':
    main()
