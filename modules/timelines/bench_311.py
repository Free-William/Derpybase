# SPDX-License-Identifier: Apache-2.0
"""Isolate each engine's peak RSS. Compare ordered integer results in bounded chunks."""
import datetime
import hashlib
import json
from pathlib import Path
import sqlite3
import statistics
import subprocess
import sys
import time

import duckdb
import numpy as np


def arrays(path, workload, day):
    def col(name, table='requests'):
        kind = 'i64' if name == 'request' else 'i32'
        return np.fromfile(path / f'{table}.{name}.{kind}', dtype='<i8' if kind == 'i64' else '<i4')

    if workload == 'S1':
        agency, opened, closed = map(col, ('agency_id', 'opened', 'closed'))

        def query():
            if not len(opened):
                return
            start = int(opened.min())
            width = day-start+2
            offset = agency.astype('int64')*width-start
            size = (int(agency.max())+1)*width
            delta = np.bincount(offset+opened, minlength=size)-np.bincount(offset+closed, minlength=size)
            for i, group in enumerate(delta.reshape(-1, width)):
                yield np.column_stack((np.full(width-1, i), np.arange(start, day+1), group[:-1].cumsum()))
    elif workload == 'S2':
        keys, status = col('request'), col('status_id')

        def query():
            order = keys.argsort()
            for i in range(0, len(order), 65536):
                idx = order[i:i+65536]
                yield np.column_stack((keys[idx], status[idx]))
    else:
        raw, mapping = col('complaint_type_id'), col('clean_id', 'mapping')

        def query():
            counts = np.bincount(mapping[raw])
            yield np.column_stack((np.arange(len(counts)), counts))
    return query


def worker(path, engine, w, day, reps):
    start = time.perf_counter()
    if engine == 't1962-array':
        query = arrays(path, w['id'], day)
    else:
        if engine == 'duckdb':
            con = duckdb.connect(str(path / 'coded.duckdb'), read_only=True)
            con.execute("SET threads=1; SET memory_limit='1200MB'")
        else:
            con = sqlite3.connect(path / 'coded.sqlite')
        sql = w[engine+'_sql'].format(day=day)

        def query():
            cursor = con.execute(sql)
            while chunk := cursor.fetchmany(65536):
                yield chunk
    load = time.perf_counter()-start
    times = []
    answer = None
    for _ in range(reps):
        start = time.perf_counter()
        digest = hashlib.sha256()
        count = 0
        for chunk in query():
            digest.update(np.asarray(chunk, dtype='<i8').tobytes())
            count += len(chunk)
        times.append(1000*(time.perf_counter()-start))
        current = [count, digest.hexdigest()]
        if answer is not None and answer != current:
            raise ValueError('unstable answer')
        answer = current
    if sys.platform == 'win32':
        import ctypes
        fields = (ctypes.c_size_t * 10)()
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        if not ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(fields), ctypes.sizeof(fields)):
            raise OSError('GetProcessMemoryInfo')
        peak = fields[1] if ctypes.sizeof(ctypes.c_size_t) == 8 else fields[2]
    else:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024)
    print(json.dumps([answer, times, load*1000, peak]))


def run(args, manifest, workload_rows):
    day = (datetime.date.fromisoformat(manifest['observed'])-datetime.date(1970, 1, 1)).days
    for w in workload_rows:
        if not w['id'].startswith('S') or (args.only and w['id'] not in args.only):
            continue
        reference = None
        for name in ('duckdb', 'sqlite', 't1962-array'):
            if name == 'sqlite' and name not in args.incumbents:
                continue
            if name == 't1962-array' and args.tries is not None and name not in args.tries:
                continue
            cmd = [sys.executable, __file__, str(Path(args.data).resolve()), name, json.dumps(w), str(day), str(args.reps)]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode:
                raise RuntimeError(f'{name} exit {proc.returncode} {proc.stderr[-500:]}')
            answer, times, load, peak = json.loads(proc.stdout)
            if name == 'duckdb':
                reference = answer
            row = dict(at=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
                       machine=args.machine, scale=manifest['scale'], workload=w['id'], engine=name, threads=1,
                       load_ms=round(load, 2), best_ms=round(min(times), 2), median_ms=round(statistics.median(times), 2),
                       agree='yes' if answer == reference else 'no', answer_rows=answer[0],
                       note=f"nyc-311 observed={manifest['observed']} peak_bytes={peak} reps={args.reps} sha256={answer[1]}")
            print(row, flush=True)
            yield row


if __name__ == '__main__':
    worker(Path(sys.argv[1]), sys.argv[2], json.loads(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
