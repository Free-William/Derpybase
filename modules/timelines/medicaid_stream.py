# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Out-of-core (1e11) and on-the-fly (1e12) streaming DuckDB runner for medicaid-chaos (cloud/315).

Because every 20-row block in make_medicaid.claims_slice_sql(start, stop, n_members) is
self-contained and hash-seeded, any chunk aligned to 20 rows produces exact M1 (claims side)
and exact M2 (with relational parent_id check inside the slice) partial aggregates that merge
bit-for-bit identically to a monolithic stored run — without ever storing 30 TB on disk.

Usage:
  python medicaid_stream.py --rows 1000000 --chunk 200000 --workload M1 --verify-against DIR
  python medicaid_stream.py --rows 100000000000 --chunk 50000000 --workload M2 --time-budget-s 120
"""
import argparse
import ctypes
import hashlib
import json
import os
import shutil
import time

import duckdb

from make_medicaid import build_dims, claims_slice_sql, n_members_for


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
    import resource
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    return int(rss), int(rss)


def canon_hash(rows):
    rs = sorted(tuple(int(x) for x in r) for r in rows)
    h = hashlib.sha256()
    for r in rs:
        h.update((','.join(map(str, r)) + '\n').encode('ascii'))
    return len(rs), h.hexdigest()[:16], rs


def prepare_flattened_dims(con):
    con.execute("""
      CREATE OR REPLACE TEMP TABLE _kc AS
      SELECT member, val AS county, valid_from, valid_to
      FROM tall WHERE attr = 0 AND approved = 1 AND held = 0 AND val >= 0
    """)
    con.execute("""
      CREATE OR REPLACE TEMP TABLE _kp AS
      WITH kp_raw AS (
        SELECT member, val AS prog, valid_from, valid_to, rowno
        FROM tall WHERE attr = 1 AND approved = 1 AND held = 0 AND val >= 0
      ),
      kp_pts AS (
        SELECT member, valid_from AS d FROM kp_raw
        UNION
        SELECT member, valid_to AS d FROM kp_raw
      ),
      kp_segs AS (
        SELECT member, d AS seg_from, lead(d) OVER (PARTITION BY member ORDER BY d) AS seg_to
        FROM kp_pts
      )
      SELECT s.member, r.prog, s.seg_from AS valid_from, s.seg_to AS valid_to
      FROM kp_segs s
      JOIN kp_raw r ON r.member = s.member AND s.seg_from >= r.valid_from AND s.seg_from < r.valid_to
      WHERE s.seg_to IS NOT NULL AND s.seg_from < s.seg_to
      QUALIFY row_number() OVER (PARTITION BY s.member, s.seg_from ORDER BY r.valid_from DESC, r.rowno DESC) = 1
    """)


def run_stream(total_rows, chunk_rows, workload, mode='on-the-fly', threads=32, memory_limit='64GB',
               time_budget_s=180.0, temp_dir=None, n_members_override=None):
    aligned_total = (total_rows // 20) * 20
    aligned_chunk = max(20, (chunk_rows // 20) * 20)
    n_members = n_members_override or n_members_for(aligned_total)

    con = duckdb.connect()
    con.execute(f"SET threads = {threads}")
    con.execute(f"SET memory_limit = '{memory_limit}'")
    if temp_dir:
        os.makedirs(temp_dir, exist_ok=True)
        con.execute(f"SET temp_directory = '{temp_dir}'")

    t0 = time.perf_counter()
    dims_s = 0.0
    m_agg = {}
    if workload == 'M1':
        td0 = time.perf_counter()
        build_dims(con, n_members)
        prepare_flattened_dims(con)
        for mo, co, pr, mms in con.execute("""
          SELECT mm.month, coalesce(_kc.county, -1) AS county, coalesce(_kp.prog, -1) AS program, count(*) AS mms
          FROM mm
          LEFT JOIN _kc ON _kc.member = mm.member AND mm.month_day >= _kc.valid_from AND mm.month_day < _kc.valid_to
          LEFT JOIN _kp ON _kp.member = mm.member AND mm.month_day >= _kp.valid_from AND mm.month_day < _kp.valid_to
          GROUP BY ALL
        """).fetchall():
            m_agg[(int(mo), int(co), int(pr))] = int(mms)
        dims_s = time.perf_counter() - td0

    c_agg = {}
    m2_agg = {}
    rows_done = 0
    slices_done = 0
    stop_reason = 'completed'
    slice_times = []
    t_stream0 = time.perf_counter()

    cur = 0
    while cur < aligned_total:
        if slices_done > 0 and (time.perf_counter() - t_stream0) >= time_budget_s:
            stop_reason = 'time'
            break
        nxt = min(aligned_total, cur + aligned_chunk)
        ts0 = time.perf_counter()
        slice_sql = claims_slice_sql(cur, nxt, n_members)

        if mode == 'out-of-core' and temp_dir:
            # Materialize slice to Parquet on disk and read back out-of-core, then delete slice file
            pq = os.path.join(temp_dir, f'slice_{cur}_{nxt}.parquet').replace('\\', '/')
            con.execute(f"COPY ({slice_sql}) TO '{pq}' (FORMAT PARQUET, COMPRESSION ZSTD)")
            src = f"read_parquet('{pq}')"
        else:
            pq = None
            src = f"({slice_sql})"

        if workload == 'M1':
            q = f"""
            SELECT cl.month, coalesce(_kc.county, -1) AS county, coalesce(_kp.prog, -1) AS program, sum(cl.paid_cents) AS paid
            FROM {src} cl
            LEFT JOIN member_xwalk x ON cl.raw_member = x.raw_member
            LEFT JOIN _kc ON _kc.member = coalesce(x.canon_member, cl.raw_member) AND cl.service_day >= _kc.valid_from AND cl.service_day < _kc.valid_to
            LEFT JOIN _kp ON _kp.member = coalesce(x.canon_member, cl.raw_member) AND cl.service_day >= _kp.valid_from AND cl.service_day < _kp.valid_to
            WHERE cl.service_day >= 18262 AND cl.service_day < 20089
              AND cl.delivery_seq = 1
              AND (cl.parent_id < 0 OR cl.parent_id = cl.claim_id - 1)
            GROUP BY ALL
            """
            for mo, co, pr, paid in con.execute(q).fetchall():
                k = (int(mo), int(co), int(pr))
                c_agg[k] = c_agg.get(k, 0) + int(paid)
        elif workload == 'M2':
            q = f"""
            WITH s AS ({f"SELECT * FROM read_parquet('{pq}')" if pq else slice_sql}),
            checked AS (
              SELECT c.year, c.category, c.paid_cents,
                CASE
                  WHEN c.service_day < 18262 OR c.service_day >= 20089 THEN 1
                  WHEN c.delivery_seq > 1 THEN 2
                  WHEN c.parent_id >= 0 AND p.claim_id IS NULL THEN 3
                  ELSE 0
                END AS hold_code
              FROM s c
              LEFT JOIN (SELECT claim_id FROM s) p ON c.parent_id >= 0 AND p.claim_id = c.parent_id
            )
            SELECT year, category, hold_code, sum(paid_cents), count(*)
            FROM checked GROUP BY ALL
            """
            for yr, cat, hc, paid, cnt in con.execute(q).fetchall():
                k = (int(yr), int(cat), int(hc))
                prev = m2_agg.get(k)
                if prev is None:
                    m2_agg[k] = [int(paid), int(cnt)]
                else:
                    prev[0] += int(paid)
                    prev[1] += int(cnt)

        if pq and os.path.exists(pq):
            os.remove(pq)

        dt = time.perf_counter() - ts0
        slice_times.append(round(dt, 3))
        rows_done += (nxt - cur)
        slices_done += 1
        cur = nxt

    stream_s = time.perf_counter() - t_stream0
    total_s = time.perf_counter() - t0
    con.close()
    if temp_dir:
        shutil.rmtree(temp_dir, ignore_errors=True)

    if workload == 'M1':
        keys = set(c_agg.keys()) | set(m_agg.keys())
        final_rows = [(mo, co, pr, c_agg.get((mo, co, pr), 0), m_agg.get((mo, co, pr), 0)) for (mo, co, pr) in keys]
    else:
        final_rows = [(yr, cat, hc, v[0], v[1]) for (yr, cat, hc), v in m2_agg.items()]

    n_rows, h16, _ = canon_hash(final_rows)
    ws_b, commit_b = get_peak_memory_bytes()
    rps = rows_done / max(0.001, stream_s)
    proj_full_s = aligned_total / max(1.0, rps)

    return {
        'dataset': 'medicaid-chaos',
        'mode': mode,
        'workload': workload,
        'target_rows': aligned_total,
        'rows_reached': rows_done,
        'slices_done': slices_done,
        'chunk_rows': aligned_chunk,
        'n_members': n_members,
        'stop_reason': stop_reason,
        'dims_s': round(dims_s, 2),
        'stream_s': round(stream_s, 2),
        'total_s': round(total_s, 2),
        'rows_per_sec': round(rps, 1),
        'projected_full_hours': round(proj_full_s / 3600.0, 2),
        'answer_rows': n_rows,
        'answer_hash': h16,
        'peak_rss_mb': round(ws_b / 1048576.0, 1),
        'peak_commit_mb': round(commit_b / 1048576.0, 1),
        'slice_times_s': slice_times[:10],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', type=int, required=True)
    ap.add_argument('--chunk', type=int, default=50_000_000)
    ap.add_argument('--workload', choices=['M1', 'M2'], required=True)
    ap.add_argument('--mode', choices=['out-of-core', 'on-the-fly'], default='on-the-fly')
    ap.add_argument('--threads', type=int, default=32)
    ap.add_argument('--memory-limit', default='64GB')
    ap.add_argument('--time-budget-s', type=float, default=120.0)
    ap.add_argument('--temp-dir', default=None)
    ap.add_argument('--n-members', type=int, default=None)
    a = ap.parse_args()
    res = run_stream(a.rows, a.chunk, a.workload, mode=a.mode, threads=a.threads,
                     memory_limit=a.memory_limit, time_budget_s=a.time_budget_s,
                     temp_dir=a.temp_dir, n_members_override=a.n_members)
    print(json.dumps(res))


if __name__ == '__main__':
    main()
