# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""State Medicaid at chaos scale (synthetic; docs/33-how-we-make-synthetic-data.md).

Built on the Gearwell / Cedar Valley hash-seeded design so any slice [start, stop)
reproduces identically on any machine and any thread count.

Planted Medicaid chaos busters (cloud/315):
  1. Reprocessed ER claims (category=4 in depth-2 void/replace chains)
  2. Backdated and retro-terminated coverage (overlapping spans in tall with retro=1)
  3. Void/replace chains 1..2 levels deep (plus 0.1% orphan broken chains -> HELD)
  4. Provider churn and merged NPIs (provider_xwalk)
  5. Members with two IDs (member_xwalk: 2% secondary IDs)
  6. Duplicate deliveries (delivery_seq=2 -> HELD) and late files (claims_late for M3)
  7. Dates in the wrong century (1899 / 2199 -> HELD, never silently dropped)

Usage:
  python make_medicaid.py --rows 1000000 --out /tmp/medicaid-1e6
  python make_medicaid.py --rows 1000000000 --out /tmp/medicaid-1e9 --memory-limit 64GB
"""
import argparse
import json
import os
import time

import duckdb

MONTHS = 60
START_DAY = 18262   # 2020-01-01 (days since 1970-01-01)
END_DAY = 20089     # 2025-01-01 (exclusive)
N_COUNTIES = 88
N_PROGRAMS = 5      # 0=Expansion, 1=ABD-Dual, 2=ABD-NonDual, 3=CHIP, 4=LTSS
N_PROVIDERS = 250_000


def n_members_for(rows):
    return max(10_000, min(50_000_000, rows // 100))


def u(salt, *cols):
    return f"(hash({', '.join(cols)}, {salt}) % 1000000) / 1000000.0"


def claims_slice_sql(start, stop, n_members):
    """Pure hash-seeded DuckDB SQL generating deterministic 20-row chain blocks for [start, stop).
    Every 20-row block [b, b+20) is self-contained:
      slot 0..11  (60%): standalone original claims
      slot 12..14 (15%): depth-1 void + replace chain (orig, void, repl)
      slot 15..19 (25%): depth-2 multi-level chain (orig, void1, repl1, void2, repl2; 50% ER reprocessed)
    """
    n_alt = max(1, n_members // 50)  # 2% dual-ID members
    return f"""
    WITH raw_ids AS (
      SELECT
        range AS claim_id,
        CAST(range % 20 AS INT) AS slot,
        CASE
          WHEN range % 20 < 12 THEN range
          WHEN range % 20 < 15 THEN range - (range % 20) + 12
          ELSE range - (range % 20) + 15
        END AS root_id
      FROM range({start}::BIGINT, {stop}::BIGINT)
    ),
    base AS (
      SELECT
        claim_id,
        slot,
        root_id,
        CAST(hash(root_id, 101) % {n_members} AS INT) AS canon_member,
        CAST(hash(root_id, 102) % {N_PROVIDERS} AS INT) AS raw_npi,
        CAST({START_DAY} + (hash(root_id, 103) % ({END_DAY} - {START_DAY})) AS INT) AS base_day,
        CAST(round(exp(4.8 + 4.0 * ((hash(root_id, 104) % 1000000) / 1000000.0)) * 100) AS BIGINT) AS base_paid,
        CAST(hash(root_id, 106) % 100 AS INT) AS h106,
        ((hash(claim_id, 108) % 500) = 0) AS is_bad_century,
        CAST(hash(claim_id, 110) % 2 AS INT) AS bad_century_side
      FROM raw_ids
    )
    SELECT
      claim_id,
      root_id,
      CAST(
        CASE
          WHEN slot < 12 OR slot IN (12, 15) THEN -1
          WHEN slot = 18 AND (hash(root_id, 109) % 1000) = 0 THEN root_id + 900000000000000  -- 0.1% broken void chain (disjoint > 1e14)
          ELSE claim_id - 1
        END AS BIGINT
      ) AS parent_id,
      CAST(
        CASE
          WHEN (hash(claim_id, 107) % 100) < 2 THEN {n_members} + (canon_member % {n_alt})
          ELSE canon_member
        END AS INT
      ) AS raw_member,
      raw_npi,
      CAST(
        CASE
          WHEN is_bad_century THEN
            CASE WHEN bad_century_side = 0 THEN -25932 ELSE 83640 END              -- 0.2% wrong-century (1899 / 2199)
          ELSE base_day
        END AS INT
      ) AS service_day,
      CAST(
        CASE
          WHEN is_bad_century THEN -1
          ELSE ((base_day - {START_DAY}) * {MONTHS}) // ({END_DAY} - {START_DAY})
        END AS INT
      ) AS month,
      CAST(
        CASE
          WHEN is_bad_century THEN
            CASE WHEN bad_century_side = 0 THEN 1899 ELSE 2199 END
          ELSE 2020 + (((base_day - {START_DAY}) * {MONTHS}) // ({END_DAY} - {START_DAY})) // 12
        END AS INT
      ) AS year,
      CAST(
        CASE
          WHEN slot < 12 OR slot IN (12, 15) THEN base_paid
          WHEN slot IN (13, 16) THEN -base_paid
          WHEN slot = 14 THEN CAST(round(base_paid * 0.92) AS BIGINT)
          WHEN slot = 17 THEN CAST(round(base_paid * 0.85) AS BIGINT)
          WHEN slot = 18 THEN -CAST(round(base_paid * 0.85) AS BIGINT)
          ELSE CAST(round(base_paid * 0.80) AS BIGINT)
        END AS BIGINT
      ) AS paid_cents,
      CAST(
        CASE
          WHEN slot >= 15 AND (hash(root_id, 105) % 2) = 0 THEN 4  -- reprocessed ER claim
          WHEN h106 < 52 THEN 0                                    -- professional
          WHEN h106 < 78 THEN 1                                    -- pharmacy
          WHEN h106 < 90 THEN 2                                    -- outpatient
          WHEN h106 < 96 THEN 3                                    -- inpatient
          ELSE 4                                                   -- ER
        END AS INT
      ) AS category,
      CAST(
        CASE
          WHEN slot < 12 OR slot IN (12, 15) THEN 0   -- original
          WHEN slot IN (13, 16, 18) THEN 1            -- void
          ELSE 2                                      -- replacement
        END AS INT
      ) AS status,
      CAST(
        CASE
          WHEN slot < 12 OR slot IN (12, 15) THEN 0
          WHEN slot IN (13, 14, 16, 17) THEN 1
          ELSE 2
        END AS INT
      ) AS chain_depth,
      CAST(
        CASE
          WHEN (hash(claim_id, 111) % 200) = 0 THEN 2 -- 0.5% duplicate delivery
          ELSE 1
        END AS INT
      ) AS delivery_seq
    FROM base
    """


def build_dims(con, n_members):
    """Build member_xwalk, provider_xwalk, tall (with retro/backdated spans), and mm."""
    n_alt = max(1, n_members // 50)
    # 1. Dual-ID member crosswalk (2% of members have secondary ID -> canon_member)
    con.execute(f"""
      CREATE OR REPLACE TABLE member_xwalk AS
      SELECT
        CAST({n_members} + range AS INT) AS raw_member,
        CAST(range AS INT) AS canon_member,
        CAST({START_DAY} + (hash(range, 201) % 1200) AS INT) AS merged_day
      FROM range({n_alt})
    """)
    # 2. Provider churn and merged NPIs (8% merge into acquiring NPI, 5% terminate)
    con.execute(f"""
      CREATE OR REPLACE TABLE provider_xwalk AS
      SELECT
        CAST(range AS INT) AS raw_npi,
        CAST(CASE WHEN (hash(range, 202) % 100) < 8 THEN hash(range, 203) % {N_PROVIDERS} ELSE range END AS INT) AS canon_npi,
        CAST(CASE WHEN (hash(range, 202) % 100) < 8 THEN {START_DAY} + (hash(range, 204) % 1500) ELSE -1 END AS INT) AS merge_day,
        CAST(CASE WHEN (hash(range, 202) % 100) BETWEEN 8 AND 12 THEN {START_DAY} + 180 + (hash(range, 205) % 1400) ELSE {END_DAY} END AS INT) AS active_to
      FROM range({N_PROVIDERS})
    """)
    # 3. Member enrollment spans (temp)
    con.execute(f"""
      CREATE OR REPLACE TEMP TABLE _spans AS
      SELECT
        CAST(range AS INT) AS member,
        CAST(floor({u(1, 'range')} * 36) AS INT) AS m0,
        CAST(LEAST({MONTHS}, CAST(floor({u(1, 'range')} * 36) AS INT) + 6 + CAST(floor({u(2, 'range')} * 54) AS INT)) AS INT) AS m1,
        CAST(floor({u(3, 'range')} * {N_COUNTIES}) AS INT) AS county0,
        CAST(floor({u(4, 'range')} * {N_COUNTIES}) AS INT) AS county1,
        CAST(floor({u(5, 'range')} * {N_PROGRAMS}) AS INT) AS prog0,
        CAST(floor({u(6, 'range')} * {N_PROGRAMS}) AS INT) AS prog1
      FROM range({n_members})
    """)
    # Month start day helper: linear 30.45-day month mapping matching claims.month
    m_day = lambda expr: f"CAST({START_DAY} + (({expr}) * ({END_DAY} - {START_DAY})) // {MONTHS} AS INT)"
    # 4. Tall table: attr=0 county, attr=1 program, with moves (20% proposed), 1% unmappable held,
    #    and 8% backdated/retro-terminated overlapping coverage spans (higher rowno wins)
    con.execute(f"""
      CREATE OR REPLACE TABLE tall AS
      WITH raw_tall AS (
        -- County initial span (1% unmappable held)
        SELECT member, 0 AS attr,
               CASE WHEN {u(8, 'member')} < 0.01 THEN -1 ELSE county0 END AS val,
               {m_day('m0')} AS valid_from,
               {m_day('CASE WHEN ' + u(6, 'member') + ' < 0.15 AND m1 > m0 + 2 THEN m0 + 1 + CAST(floor(' + u(7, 'member') + ' * (m1 - m0 - 1)) AS INT) ELSE m1 END')} AS valid_to,
               1 AS approved,
               CAST({u(8, 'member')} < 0.01 AS INT) AS held,
               0 AS retro,
               1 AS ord
        FROM _spans
        UNION ALL
        -- County move span (15% of members; 20% proposed)
        SELECT member, 0 AS attr,
               county1 AS val,
               {m_day('m0 + 1 + CAST(floor(' + u(7, 'member') + ' * (m1 - m0 - 1)) AS INT)')} AS valid_from,
               {m_day('m1')} AS valid_to,
               CAST({u(9, 'member')} >= 0.20 AS INT) AS approved,
               0 AS held,
               0 AS retro,
               2 AS ord
        FROM _spans
        WHERE {u(6, 'member')} < 0.15 AND m1 > m0 + 2
        UNION ALL
        -- Program initial span
        SELECT member, 1 AS attr,
               prog0 AS val,
               {m_day('m0')} AS valid_from,
               {m_day('m1')} AS valid_to,
               1 AS approved,
               0 AS held,
               0 AS retro,
               3 AS ord
        FROM _spans
        UNION ALL
        -- Backdated / retro-changed program override (8% of members, overlapping later rowno)
        SELECT member, 1 AS attr,
               prog1 AS val,
               {m_day('GREATEST(0, m0 - 2)')} AS valid_from,
               {m_day('LEAST(m1, m0 + 4)')} AS valid_to,
               1 AS approved,
               0 AS held,
               1 AS retro,
               4 AS ord
        FROM _spans
        WHERE {u(10, 'member')} < 0.08
      )
      SELECT
        CAST(row_number() OVER (ORDER BY member, attr, ord) - 1 AS BIGINT) AS rowno,
        CAST(member AS INT) AS member,
        CAST(attr AS INT) AS attr,
        CAST(val AS INT) AS val,
        CAST(valid_from AS INT) AS valid_from,
        CAST(valid_to AS INT) AS valid_to,
        CAST(approved AS INT) AS approved,
        CAST(held AS INT) AS held,
        CAST(retro AS INT) AS retro
      FROM raw_tall
    """)
    # 5. Member-months
    con.execute(f"""
      CREATE OR REPLACE TABLE mm AS
      SELECT
        s.member,
        CAST(m AS INT) AS month,
        {m_day('m')} AS month_day,
        s.prog0 AS raw_program
      FROM _spans s, range(s.m0, s.m1) t(m)
    """)
    con.execute("DROP TABLE _spans")


def build_stored(out, rows, memory_limit=None, threads=None, temp_dir=None, late_cap=10_000_000):
    os.makedirs(out, exist_ok=True)
    db = os.path.join(out, 'coded.duckdb')
    if os.path.exists(db):
        os.remove(db)
    t0 = time.perf_counter()
    con = duckdb.connect(db)
    if memory_limit:
        con.execute(f"SET memory_limit='{memory_limit}'")
    if threads:
        con.execute(f"SET threads={int(threads)}")
    if temp_dir:
        os.makedirs(temp_dir, exist_ok=True)
        con.execute(f"SET temp_directory='{temp_dir}'")
    n_members = n_members_for(rows)
    t_dims0 = time.perf_counter()
    build_dims(con, n_members)
    dims_s = time.perf_counter() - t_dims0

    t_cl0 = time.perf_counter()
    # Align rows to 20-row chain blocks
    aligned_rows = (rows // 20) * 20
    con.execute(f"CREATE TABLE claims AS {claims_slice_sql(0, aligned_rows, n_members)}")
    claims_s = time.perf_counter() - t_cl0

    # Late file for M3: 1% of rows (capped at late_cap), aligned to 20-row blocks
    late_rows = max(20, (min(late_cap, max(20, aligned_rows // 100)) // 20) * 20)
    late_start = aligned_rows + 1_000_000_000_000  # disjoint claim_id space
    t_late0 = time.perf_counter()
    con.execute(f"CREATE TABLE claims_late AS {claims_slice_sql(late_start, late_start + late_rows, n_members)}")
    late_s = time.perf_counter() - t_late0

    counts = {
        tb: con.execute(f"SELECT count(*) FROM {tb}").fetchone()[0]
        for tb in ('member_xwalk', 'provider_xwalk', 'tall', 'mm', 'claims', 'claims_late')
    }
    con.close()
    total_s = time.perf_counter() - t0
    db_bytes = os.path.getsize(db)
    man = {
        'dataset': 'medicaid-chaos',
        'mode': 'stored',
        'scale': aligned_rows,
        'n_members': n_members,
        'db_bytes': db_bytes,
        'build_seconds': round(total_s, 2),
        'dims_seconds': round(dims_s, 2),
        'claims_seconds': round(claims_s, 2),
        'late_seconds': round(late_s, 2),
        'tables': {k: {'rows': v} for k, v in counts.items()},
    }
    with open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(man, f, indent=2)
    return man


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', type=int, default=1_000_000, help='Target claim header rows (e.g. 1000000, 1000000000)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--memory-limit', default=None)
    ap.add_argument('--threads', type=int, default=None)
    ap.add_argument('--temp-dir', default=None)
    a = ap.parse_args()
    man = build_stored(a.out, a.rows, memory_limit=a.memory_limit, threads=a.threads, temp_dir=a.temp_dir)
    print(json.dumps(man, indent=2))


if __name__ == '__main__':
    main()
