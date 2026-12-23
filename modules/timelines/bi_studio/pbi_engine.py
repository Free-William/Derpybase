# SPDX-License-Identifier: Apache-2.0
"""pbi-import-engine: Power BI Desktop's own engine, driven without clicks.

Writes the dataset's .pbip (pbi_model.py), opens it in Power BI Desktop by file, finds the
local engine's port, times full refreshes (the import) over XMLA, then replays I1-I8 as DAX
five times each. Engine time without render. Appends JSON lines in hyper_moves.py's shape.
Usage: python pbi_engine.py DATASET_DIR WORK_DIR OUT_JSONL [--refresh-reps 5]
"""
import argparse
import json
import shutil
import statistics
import subprocess
import time
from pathlib import Path

import duckdb

import pbi_model

HERE = Path(__file__).resolve().parent
PBI = Path(r'C:\Program Files\Microsoft Power BI Desktop\bin')
WORKSPACES = Path.home() / 'AppData' / 'Local' / 'Microsoft' / 'Power BI Desktop' / 'AnalysisServicesWorkspaces'
LIMIT_MS = 30_000          # a move over 30 s is a breaking point
REFRESH_LIMIT_MS = 2 * 3600_000


class Engine:
    def __init__(self, port):
        self.p = subprocess.Popen(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                                   str(HERE / 'pbi_server.ps1'), '-Port', str(port)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf8', bufsize=1)
        self.catalog = self.ask('catalog', '')['rows'][0][0]

    def ask(self, kind, q):
        self.p.stdin.write(json.dumps(dict(kind=kind, q=q)) + '\n')
        self.p.stdin.flush()
        r = json.loads(self.p.stdout.readline())
        if 'error' in r:
            raise RuntimeError(r['error'][:400])
        return r

    def dax(self, q):
        return [[int(v) if isinstance(v, float) and v.is_integer() and abs(v) < 2**53 and not isinstance(v, bool) else v
                 for v in row] for row in self.ask('dax', q)['rows']]

    def refresh(self, table=None):
        obj = {'database': self.catalog}
        if table:
            obj['table'] = table
        t0 = time.perf_counter()
        self.ask('tmsl', json.dumps({'refresh': {'type': 'full', 'objects': [obj]}}))
        return (time.perf_counter() - t0) * 1000

    def close(self):
        self.p.stdin.close()
        self.p.wait(10)


class Moves:
    def __init__(self, e, nyc, held_total):
        self.e, self.nyc, self.held = e, nyc, held_total

    def dashboard(self, area=None, measure='amt', first=None):
        flt = f"TREATAS({{{int(area)}}}, 'area'[area]), " if area is not None else ''
        kf = f", 'area'[area] = {int(area)}" if area is not None else ''
        kpi = self.e.dax(f'EVALUATE ROW("v", CALCULATE([{measure}]{kf}))')[0]
        if first is not None:
            first.append(time.perf_counter())
        return dict(
            kpi=kpi,
            area=self.e.dax(f"EVALUATE SUMMARIZECOLUMNS('area'[area], {flt}\"v\", [{measure}]) ORDER BY 'area'[area]"),
            trend=self.e.dax(f"EVALUATE SUMMARIZECOLUMNS('period'[period], {flt}\"v\", [{measure}]) ORDER BY 'period'[period]"),
            top=self.e.dax(f"EVALUATE TOPN(10, SUMMARIZECOLUMNS('area'[area], {flt}\"v\", [{measure}]), [v], DESC, 'area'[area], ASC) "
                           f"ORDER BY [v] DESC, 'area'[area] ASC"))

    def days(self):
        if self.nyc:
            d = self.e.dax('EVALUATE TOPN(1, SUMMARIZECOLUMNS(requests[opened], "n", COUNTROWS(requests)), [n], DESC, requests[opened], ASC)')[0][0]
            return list(range(d - 4, d + 1))
        return list(range(19523 - 4 * 14, 19524, 14))

    def drill(self, p):
        if self.nyc:
            return self.e.dax(f'EVALUATE SUMMARIZECOLUMNS(requests[opened], TREATAS({{{p}}}, requests[period]), "v", COUNTROWS(requests)) ORDER BY requests[opened]')
        return self.e.dax(f'EVALUATE SUMMARIZECOLUMNS(claims[service_day], TREATAS({{{p}}}, claims[month]), "v", SUM(claims[paid_cents])) ORDER BY claims[service_day]')

    def asof(self, d):
        if self.nyc:
            return dict(day=d, held=self.held, counts=self.e.dax(
                f'EVALUATE SUMMARIZECOLUMNS(requests[agency_id], FILTER(ALL(requests[opened]), requests[opened] <= {d}), '
                f'FILTER(ALL(requests[closed]), requests[closed] > {d}), "n", COUNTROWS(requests)) ORDER BY requests[agency_id]'))
        counts = sorted(self.e.dax(f'''EVALUATE
VAR t = FILTER(tall, tall[attr] = 0 && tall[held] = 0 && tall[valid_from] <= {d} && {d} < tall[valid_to])
VAR g = GROUPBY(t, tall[robot], "mk", MAXX(CURRENTGROUP(), tall[approved] * 1000000000000000 + tall[valid_from] * 100000000 + tall[rowno]))
VAR x = ADDCOLUMNS(g, "county", LOOKUPVALUE(tall[county], tall[rowno], MOD([mk], 100000000)), "approved", INT([mk] / 1000000000000000))
RETURN GROUPBY(x, [county], [approved], "n", SUMX(CURRENTGROUP(), 1))'''))
        held = self.e.dax(f'EVALUATE ROW("h", COUNTROWS(FILTER(tall, tall[attr] = 0 && tall[held] = 1 && tall[valid_from] <= {d} && tall[valid_to] > {d})))')[0][0]
        return dict(day=d, counts=counts, held=held)

    def run(self, move, opened, land):
        t0 = time.perf_counter()
        area = next(k for k, _ in opened['top'] if k >= 0)
        if move == 'I1':
            first = []
            t = self.dashboard(first=first)
            return (time.perf_counter() - t0) * 1000, t, (first[0] - t0) * 1000
        if move == 'I2':
            a = dict(select_area=area, tiles=self.dashboard(area))
        elif move == 'I3':
            a = dict(select_area=area, highlighted=self.dashboard(area), totals=opened)
        elif move == 'I4':
            p = max(opened['trend'], key=lambda r: r[1])[0]
            days = self.drill(p)
            return (time.perf_counter() - t0) * 1000, dict(period=p, days=days, back=opened['trend']), None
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
            t0 = land()                       # the late file lands: copy, then refresh its table
            self.e.refresh('late')
            t = self.dashboard()
            late = self.e.dax('EVALUATE ROW("n", COUNTROWS(late))')[0][0]
            a = dict(late_rows=late, tiles=t)
        return (time.perf_counter() - t0) * 1000, a, None


def open_desktop(pbip):
    before = {p.name for p in WORKSPACES.glob('*')} if WORKSPACES.exists() else set()
    proc = subprocess.Popen([str(PBI / 'PBIDesktop.exe'), str(pbip)])
    for _ in range(600):
        time.sleep(1)
        for ws in WORKSPACES.glob('*'):
            if ws.name in before:
                continue
            for pf in ws.rglob('msmdsrv.port.txt'):
                txt = pf.read_bytes().decode('utf-16-le', errors='ignore') + pf.read_bytes().decode('latin1')
                port = ''.join(ch for ch in txt if ch.isdigit())[:5]
                if port:
                    return proc, int(port)
    raise RuntimeError('Power BI Desktop did not start its engine within 10 minutes')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder', type=Path)
    ap.add_argument('work', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--refresh-reps', type=int, default=5)
    a = ap.parse_args()
    pbip, late_current, nyc = pbi_model.write(a.folder, a.work)
    real_late = a.folder / 'bi' / 'late.parquet' if nyc else a.folder / 'late.parquet'
    empty = a.work / 'late_empty.parquet'
    duckdb.execute(f"COPY (SELECT * FROM '{real_late}' LIMIT 0) TO '{empty}' (FORMAT PARQUET)")
    shutil.copyfile(empty, late_current)
    held = sum(json.loads((a.folder / 'manifest.json').read_text())['held'].values()) if nyc else None
    proc, port = open_desktop(pbip)
    log = a.out.open('a', encoding='utf8')
    name = a.folder.name
    try:
        time.sleep(5)
        e = None
        for _ in range(60):
            try:
                e = Engine(port)
                break
            except Exception:
                time.sleep(2)
        refreshes, err = [], ''
        for _ in range(a.refresh_reps):
            try:
                ms = e.refresh()
            except Exception as x:
                err = str(x)[:300]
                break
            refreshes.append(ms)
            print(name, 'refresh', round(ms), flush=True)
            if ms > REFRESH_LIMIT_MS:
                err = 'refresh over 2 h'
                break
        rows = {} if err else {t: e.dax(f'EVALUATE ROW("n", COUNTROWS({t}))')[0][0]
                               for t in (('requests', 'late') if nyc else ('claims', 'mm', 'tall', 'k', 'late'))}
        log.write(json.dumps(dict(dataset=name, kind='refresh', runs_ms=refreshes, error=err, tables=rows)) + '\n')
        log.flush()
        if err:
            return
        m = Moves(e, nyc, held)
        opened = m.dashboard()

        def land():
            shutil.copyfile(real_late, late_current)
            return time.perf_counter()

        for move in ('I1', 'I2', 'I3', 'I4', 'I5', 'I6', 'I7', 'I8'):
            runs, err = [], ''
            for _ in range(5):
                try:
                    ms, ans, first = m.run(move, opened, land)
                except Exception as x:
                    err = str(x)[:300]
                    break
                finally:
                    if move == 'I8':
                        shutil.copyfile(empty, late_current)
                        e.refresh('late')      # back to the opening state, untimed
                runs.append(dict(ms=ms, answer=ans, **({'first_ms': first} if first is not None else {})))
                if ms > LIMIT_MS * 10:
                    err = 'over 300 s; stopped repeating'
                    break
            log.write(json.dumps(dict(dataset=name, kind='move', move=move, runs=runs, error=err)) + '\n')
            log.flush()
            print(name, move, [round(r['ms'], 1) for r in runs], err, flush=True)
        e.close()
    finally:
        log.close()
        proc.kill()


if __name__ == '__main__':
    main()
