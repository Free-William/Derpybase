# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Isolated-process DuckDB ceiling measurement worker (cloud/317).

Runs a single workload (W1-W4 or M1-M3) in a fresh Python process so OS peak working set
(PeakWorkingSetSize / PeakPagefileUsage on Windows, ru_maxrss on Unix) and temp_directory
spill bytes are measured cleanly without cross-run contamination.

Usage:
  python ceiling_bench.py --data DIR --workload W1 --threads 32 --reps 3 --memory-limit 64GB --temp-dir SPILL
"""
import argparse
import csv
import ctypes
import hashlib
import json
import os
import shutil
import statistics
import sys
import threading
import time

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, 'rows')


def get_peak_memory_bytes():
    if os.name == 'nt':
        class PMC(ctypes.Structure):
            _fields_ = [
                ('cb', ctypes.c_ulong), ('PageFaultCount', ctypes.c_ulong),
                ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t),
            ]
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        psapi = ctypes.windll.psapi
        psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(PMC), ctypes.c_ulong]
        psapi.GetProcessMemoryInfo.restype = ctypes.c_int
        p = PMC()
        p.cb = ctypes.sizeof(PMC)
        psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(p), p.cb)
        return int(p.PeakWorkingSetSize), int(p.PeakPagefileUsage)
    else:
        import resource
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        return int(rss), int(rss)


def dir_bytes(path):
    total = 0
    if not os.path.exists(path):
        return 0
    for root, _, files in os.walk(path):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    return total


def load_sql(workload_id):
    ws = {r['id']: r for r in csv.DictReader(open(os.path.join(ROWS, 'workloads.csv'), newline=''))}
    base_id = 'W1' if workload_id == 'W4' else ('M1' if workload_id == 'M3' else workload_id)
    return ws[base_id]['duckdb_sql']


def canon_hash(ans):
    rows = sorted(tuple(int(x) for x in r) for r in ans)
    h = hashlib.sha256()
    for r in rows:
        h.update((','.join(map(str, r)) + '\n').encode('ascii'))
    return len(rows), h.hexdigest()[:16], rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--workload', required=True)
    ap.add_argument('--threads', type=int, default=32)
    ap.add_argument('--reps', type=int, default=3)
    ap.add_argument('--memory-limit', default='64GB')
    ap.add_argument('--temp-dir', required=True)
    ap.add_argument('--timeout-s', type=float, default=600.0)
    a = ap.parse_args()

    os.makedirs(a.temp_dir, exist_ok=True)
    # Clean spill dir before run
    for fn in os.listdir(a.temp_dir):
        p = os.path.join(a.temp_dir, fn)
        try:
            if os.path.isdir(p):
                shutil.rmtree(p, ignore_errors=True)
            else:
                os.remove(p)
        except OSError:
            pass

    stop_ev = threading.Event()
    peak_spill = [0]

    def monitor():
        while not stop_ev.is_set():
            b = dir_bytes(a.temp_dir)
            if b > peak_spill[0]:
                peak_spill[0] = b
            stop_ev.wait(0.05)

    mon = threading.Thread(target=monitor, daemon=True)
    mon.start()

    is_refresh = a.workload in ('W4', 'M3')
    sql = load_sql(a.workload)
    db_path = os.path.join(a.data, 'coded.duckdb')
    out = {
        'workload': a.workload,
        'threads': a.threads,
        'memory_limit': a.memory_limit,
        'status': 'ok',
        'error': '',
        'times_ms': [],
        'answer_rows': 0,
        'answer_hash': '',
        'audit': {},
    }
    try:
        con = duckdb.connect(db_path, read_only=(not is_refresh))
        con.execute(f"SET threads = {a.threads}")
        if a.memory_limit:
            con.execute(f"SET memory_limit = '{a.memory_limit}'")
        con.execute(f"SET temp_directory = '{a.temp_dir}'")

        append_tb = 'claims_late' if a.workload == 'M3' else 'claims_append'
        ans = None
        for i in range(a.reps):
            if is_refresh:
                con.execute('BEGIN')
                t0 = time.perf_counter()
                con.execute(f'INSERT INTO claims SELECT * FROM {append_tb}')
                ans = con.execute(sql).fetchall()
                dt_ms = (time.perf_counter() - t0) * 1000.0
                con.execute('ROLLBACK')
            else:
                t0 = time.perf_counter()
                ans = con.execute(sql).fetchall()
                dt_ms = (time.perf_counter() - t0) * 1000.0
            out['times_ms'].append(round(dt_ms, 2))
            # Check DuckDB internal temp storage too
            try:
                tmp_b = sum(r[0] for r in con.execute("SELECT temporary_storage_bytes FROM duckdb_memory()").fetchall())
                if tmp_b > peak_spill[0]:
                    peak_spill[0] = tmp_b
            except Exception:
                pass
            if sum(out['times_ms']) / 1000.0 > a.timeout_s:
                break

        n_rows, h16, rows = canon_hash(ans)
        out['answer_rows'] = n_rows
        out['answer_hash'] = h16
        # Domain audit checks (exact totals / held accounting)
        if a.workload in ('W1', 'W4'):
            out['audit'] = {
                'total_paid_cents': sum(r[2] for r in rows),
                'total_mms': sum(r[3] for r in rows),
            }
        elif a.workload == 'W2':
            out['audit'] = {'total_robots': sum(r[2] for r in rows)}
        elif a.workload == 'W3':
            out['audit'] = {'total_paid_cents': sum(r[2] for r in rows), 'total_claims': sum(r[3] for r in rows)}
        elif a.workload in ('M1', 'M3'):
            out['audit'] = {
                'total_paid_cents': sum(r[3] for r in rows),
                'total_mms': sum(r[4] for r in rows),
            }
        elif a.workload == 'M2':
            by_hold = {}
            for r in rows:
                by_hold[r[2]] = by_hold.get(r[2], 0) + r[4]
            out['audit'] = {
                'total_rows_accounted': sum(r[4] for r in rows),
                'admitted_rows': by_hold.get(0, 0),
                'held_wrong_century': by_hold.get(1, 0),
                'held_duplicate': by_hold.get(2, 0),
                'held_broken_chain': by_hold.get(3, 0),
                'admitted_net_paid_cents': sum(r[3] for r in rows if r[2] == 0),
            }
        con.close()
    except Exception as e:
        out['status'] = 'error'
        msg = str(e).strip().replace('\n', ' ')[:300]
        out['error'] = msg
        low = msg.lower()
        if 'out of memory' in low or 'memory limit' in low:
            out['stop_reason'] = 'memory'
        elif 'disk' in low or 'no space' in low or 'io error' in low:
            out['stop_reason'] = 'disk'
        else:
            out['stop_reason'] = 'error'
    finally:
        stop_ev.set()
        mon.join(timeout=1.0)
        b_end = dir_bytes(a.temp_dir)
        if b_end > peak_spill[0]:
            peak_spill[0] = b_end
        ws_b, commit_b = get_peak_memory_bytes()
        out['peak_rss_mb'] = round(ws_b / 1048576.0, 1)
        out['peak_commit_mb'] = round(commit_b / 1048576.0, 1)
        out['peak_spill_mb'] = round(peak_spill[0] / 1048576.0, 1)
        if out['times_ms']:
            out['best_ms'] = round(min(out['times_ms']), 2)
            out['median_ms'] = round(statistics.median(out['times_ms']), 2)
        # Cleanup spill dir
        shutil.rmtree(a.temp_dir, ignore_errors=True)

    print(json.dumps(out))


if __name__ == '__main__':
    main()
