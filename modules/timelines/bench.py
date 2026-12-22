# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Run every workload (rows/workloads.csv) on the incumbents (DuckDB, SQLite) and on every timeline try that has a
command (rows/tries.csv), on the same data from make.py. DuckDB's answer is the reference: a try that disagrees is
reported as disagreeing, never timed as a win. Appends to rows/results.csv.

A try whose needs column names hardware this machine lacks (--have gpu) is skipped and said so.

A try's command gets {data} {workload} {reps}; it prints its answer as CSV lines (integers only) on stdout and one JSON
line on stderr: {"load_ms": .., "query_ms": [..]}. load_ms is reading the shared columns into its own form (once);
query_ms is each hot rep. For W4 a rep is: take the append batch, bring the W1 answer up to date.

Usage: python bench.py --data /tmp/timelines-20 [--only W1 W3] [--tries t1951-tape ...] [--machine name] [--reps 5]"""
import argparse
import csv
import datetime
import json
import os
import platform
import sqlite3
import statistics
import subprocess
import sys
import time

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, 'rows')
FIELDS = ['at', 'machine', 'scale', 'workload', 'engine', 'threads', 'load_ms', 'best_ms', 'median_ms', 'agree', 'answer_rows', 'note']


def rows(name):
    with open(os.path.join(ROWS, name), newline='') as source:
        return list(csv.DictReader(source))


def canon(rs):
    return sorted(tuple(int(x) for x in r) for r in rs)


def duck_run(data, w, reps, threads):
    is_refresh = w['id'] in ('W4', 'M3')
    con = duckdb.connect(os.path.join(data, 'coded.duckdb'), read_only=(not is_refresh))
    con.execute(f'SET threads = {threads}')
    base_id = 'W1' if w['id'] == 'W4' else ('M1' if w['id'] == 'M3' else w['id'])
    sql = w['duckdb_sql'] or next(x for x in rows('workloads.csv') if x['id'] == base_id)['duckdb_sql']
    append_tb = 'claims_late' if w['id'] == 'M3' else 'claims_append'
    ts, ans = [], None
    for _ in range(reps):
        if is_refresh:
            con.execute('BEGIN')
            t = time.perf_counter()
            con.execute(f'INSERT INTO claims SELECT * FROM {append_tb}')
            ans = con.execute(sql).fetchall()
            ts.append((time.perf_counter() - t) * 1000)
            con.execute('ROLLBACK')
        else:
            t = time.perf_counter()
            ans = con.execute(sql).fetchall()
            ts.append((time.perf_counter() - t) * 1000)
    con.close()
    return canon(ans), 0.0, ts


def lite_run(data, w, reps):
    import numpy as np
    con = sqlite3.connect(os.path.join(data, 'coded.sqlite'))
    sql = w['sqlite_sql'] or next(x for x in rows('workloads.csv') if x['id'] == 'W1')['sqlite_sql']
    if w['id'] == 'W4':
        man = json.load(open(os.path.join(data, 'manifest.json')))
        cols = man['tables']['claims_append']['columns']
        arr = [np.fromfile(os.path.join(data, f'claims_append.{c}.{"i64" if c == "paid_cents" else "i32"}'),
                           dtype=np.int64 if c == 'paid_cents' else np.int32).tolist() for c in cols]
        con.execute(f'CREATE TEMP TABLE claims_append ({", ".join(cols)})')
        con.executemany(f'INSERT INTO claims_append VALUES ({",".join("?" * len(cols))})', zip(*arr))
    ts, ans = [], None
    for _ in range(reps):
        if w['id'] == 'W4':
            con.execute('SAVEPOINT w4')
            t = time.perf_counter()
            con.execute('INSERT INTO claims SELECT * FROM claims_append')
            ans = con.execute(sql).fetchall()
            ts.append((time.perf_counter() - t) * 1000)
            con.execute('ROLLBACK TO w4')
        else:
            t = time.perf_counter()
            ans = con.execute(sql).fetchall()
            ts.append((time.perf_counter() - t) * 1000)
    con.close()
    return canon(ans), 0.0, ts


def try_run(data, w, reps, cmd):
    full = cmd.format(data=data, workload=w['id'], reps=reps, py=sys.executable, here=HERE)
    p = subprocess.run(full, shell=True, capture_output=True, text=True, cwd=HERE, timeout=3600)
    if p.returncode != 0:
        raise RuntimeError(p.stderr[-800:])
    info = json.loads([ln for ln in p.stderr.splitlines() if ln.startswith('{')][-1])
    ans = [ln.split(',') for ln in p.stdout.splitlines() if ln.strip()]
    return canon(ans), info.get('load_ms', 0.0), info['query_ms']


def dataset_workloads(dataset_id):
    for d in rows('datasets.csv'):
        if d['id'] == dataset_id:
            return {part.strip().split()[0] for part in d['workloads'].split('|') if part.strip()}
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--dataset', default=None, help='dataset id from rows/datasets.csv (default: from manifest.json or gearwell)')
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--tries', nargs='*', help='try ids (default: every try with a command)')
    ap.add_argument('--incumbents', nargs='*', default=['duckdb', 'sqlite'])
    ap.add_argument('--machine', default=platform.node() or 'unknown')
    ap.add_argument('--reps', type=int, default=5)
    ap.add_argument('--no-save', action='store_true')
    ap.add_argument('--have', nargs='*', default=os.environ.get('TIMELINES_HAVE', '').split(),
                    help="hardware this machine offers (e.g. gpu); a try whose needs column isn't covered is skipped, not failed")
    a = ap.parse_args()
    man = json.load(open(os.path.join(a.data, 'manifest.json')))
    ds = a.dataset or man.get('dataset') or 'gearwell'
    if ds != man.get('dataset', 'gearwell'):
        ap.error('dataset does not match manifest')
    if ds == 'nyc-311':
        import bench_311
        for result in bench_311.run(a, man, rows('workloads.csv')):
            if not a.no_save:
                with open(os.path.join(ROWS, 'results.csv'), 'a', newline='') as f:
                    csv.DictWriter(f, fieldnames=FIELDS, lineterminator='\n').writerow(result)
        return
    allowed = dataset_workloads(ds)
    cores = os.cpu_count() or 1
    tries = [t for t in rows('tries.csv') if t['command'] and (a.tries is None or t['id'] in a.tries)]
    skipped = [t['id'] for t in tries if t.get('needs') and t['needs'] not in a.have]
    tries = [t for t in tries if t['id'] not in skipped]
    if skipped:
        print('skipped (needs ' + ', '.join(sorted({t['needs'] for t in rows('tries.csv') if t['id'] in skipped})) + '; pass --have): ' + ' '.join(skipped))
    out = []
    for w in rows('workloads.csv'):
        if allowed is not None and w['id'] not in allowed:
            continue
        if w['id'] == 'M4':
            continue
        if a.only and w['id'] not in a.only:
            continue
        ref = None
        runs = []
        if 'duckdb' in a.incumbents or True:  # the reference answer always comes from DuckDB
            runs += [('duckdb', 1, lambda: duck_run(a.data, w, a.reps, 1)), ('duckdb', cores, lambda: duck_run(a.data, w, a.reps, cores))]
        if 'sqlite' in a.incumbents and man['tables']['claims']['rows'] <= 4_000_000:
            runs.append(('sqlite', 1, lambda: lite_run(a.data, w, max(1, a.reps // 3))))
        for t in tries:
            if w['id'] in t['workloads'].split('|'):
                runs.append((t['id'], int(t['threads'] or 1), lambda t=t: try_run(a.data, w, a.reps, t['command'])))
        for name, th, fn in runs:
            note = ''
            try:
                ans, load, ts = fn()
            except Exception as e:  # a crash is data, not a stop
                ans, load, ts, note = None, 0.0, [float('nan')], ('error: ' + str(e).strip().splitlines()[-1])[:200]
            if ref is None and name == 'duckdb':
                ref = ans
            agree = 'yes' if ans == ref else 'no'
            r = {'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'machine': a.machine,
                 'scale': man['scale'], 'workload': w['id'], 'engine': name, 'threads': th, 'load_ms': round(load, 1),
                 'best_ms': round(min(ts), 2), 'median_ms': round(statistics.median(ts), 2), 'agree': agree,
                 'answer_rows': len(ans) if ans else 0, 'note': note}
            out.append(r)
            print(f"{w['id']:3} {name:22} t{th:<2} best {r['best_ms']:>10} ms  median {r['median_ms']:>10}  load {r['load_ms']:>8}  agree {agree} {note}", flush=True)
    if not a.no_save:
        path = os.path.join(ROWS, 'results.csv')
        new = not os.path.exists(path)
        with open(path, 'a', newline='') as f:
            wr = csv.DictWriter(f, fieldnames=FIELDS)
            if new:
                wr.writeheader()
            wr.writerows(out)


if __name__ == '__main__':
    main()
