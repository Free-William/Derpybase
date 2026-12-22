# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""DuckDB-native generator for gearwell-bonkers (cloud/314): exact same hash-seeded tables
(claims, mm, tall, claims_append) as make.py + gen.py, built directly in DuckDB SQL without
Python fetchnumpy() / SQLite OOM so it scales to 1,000+ (185M–1.85B+ claims).

Usage: python make_bonkers.py --scale 1000 --out /tmp/bonkers-1000 [--memory-limit 64GB]"""
import argparse
import json
import os
import time

import duckdb

MONTHS = 60
START = "2022-01-01"


def u(salt, *cols):
    return "(hash(%s, %d) %% 1000000) / 1000000.0" % (", ".join(cols), salt)


def build_bonkers(out, scale, memory_limit=None, threads=None, temp_dir=None, skip_global_sort=False):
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

    n = 5000 * scale
    con.execute(f"""
      CREATE TEMP TABLE _spans AS
      SELECT range AS robot,
        CAST(floor({u(1, 'range')} * 40) AS INT) AS m0,
        LEAST({MONTHS}, CAST(floor({u(1, 'range')} * 40) AS INT) + 6 + CAST(floor({u(2, 'range')} * 60) AS INT)) AS m1
      FROM range({n})
    """)

    # 1. mm (coded integer columns matching make.py)
    con.execute(f"""
      CREATE TABLE mm AS
      SELECT
        CAST(s.robot AS INT) AS robot,
        CAST(m AS INT) AS month,
        CAST(CAST(date_add(DATE '{START}', INTERVAL (m) MONTH) AS DATE) - DATE '1970-01-01' AS INT) AS month_day
      FROM _spans s, range(s.m0, s.m1) t(m)
      {"ORDER BY robot, month" if not skip_global_sort else ""}
    """)

    # 2. tall (coded integer columns matching make.py)
    con.execute(f"""
      CREATE TABLE tall AS
      WITH c AS (
        SELECT robot, m0, m1,
          CAST(floor({u(4, 'robot')} * 88) AS INT) AS county0,
          CAST(floor({u(5, 'robot')} * 88) AS INT) AS county1,
          CASE WHEN {u(6, 'robot')} < 0.15 THEN m0 + CAST(floor({u(7, 'robot')} * (m1 - m0)) AS INT) END AS moved
        FROM _spans
      ),
      raw_tall AS (
        SELECT robot, 0 AS attr,
          CASE WHEN {u(8, 'robot')} < 0.01 THEN -1 ELSE county0 END AS county,
          CAST(CAST(date_add(DATE '{START}', INTERVAL (m0) MONTH) AS DATE) - DATE '1970-01-01' AS INT) AS valid_from,
          CAST(CAST(date_add(DATE '{START}', INTERVAL (COALESCE(moved, m1)) MONTH) AS DATE) - DATE '1970-01-01' AS INT) AS valid_to,
          1 AS approved,
          CAST({u(8, 'robot')} < 0.01 AS INT) AS held
        FROM c
        UNION ALL
        SELECT robot, 0 AS attr,
          county1 AS county,
          CAST(CAST(date_add(DATE '{START}', INTERVAL (moved) MONTH) AS DATE) - DATE '1970-01-01' AS INT) AS valid_from,
          CAST(CAST(date_add(DATE '{START}', INTERVAL (m1) MONTH) AS DATE) - DATE '1970-01-01' AS INT) AS valid_to,
          CAST({u(9, 'robot')} >= 0.2 AS INT) AS approved,
          0 AS held
        FROM c WHERE moved IS NOT NULL
        UNION ALL
        SELECT robot, 1 AS attr,
          CAST({u(10, 'robot')} < 0.6 AS INT) AS county,
          CAST(CAST(date_add(DATE '{START}', INTERVAL (m0) MONTH) AS DATE) - DATE '1970-01-01' AS INT) AS valid_from,
          CAST(CAST(date_add(DATE '{START}', INTERVAL (m1) MONTH) AS DATE) - DATE '1970-01-01' AS INT) AS valid_to,
          1 AS approved,
          0 AS held
        FROM c
        UNION ALL
        SELECT robot, 2 AS attr,
          CAST(floor({u(11, 'robot')} * 1024) AS INT) & CAST(floor({u(12, 'robot')} * 1024) AS INT) AS county,
          CAST(CAST(date_add(DATE '{START}', INTERVAL (m0) MONTH) AS DATE) - DATE '1970-01-01' AS INT) AS valid_from,
          CAST(CAST(date_add(DATE '{START}', INTERVAL (m1) MONTH) AS DATE) - DATE '1970-01-01' AS INT) AS valid_to,
          1 AS approved,
          0 AS held
        FROM c
      )
      SELECT
        CAST(row_number() OVER () - 1 AS INT) AS rowno,
        CAST(robot AS INT) AS robot,
        CAST(attr AS INT) AS attr,
        CAST(county AS INT) AS county,
        valid_from, valid_to, approved, held
      FROM raw_tall
    """)

    # 3. claims (exact gen.py logic: for scale <= 5000 keep exact row_number() claim ID;
    #    above 5000 avoid global sort + 1e9 claim-id collision by deterministic hash on (robot, month, k))
    if not skip_global_sort:
        con.execute(f"""
          CREATE TEMP TABLE _claims0 AS
          SELECT
            row_number() OVER (ORDER BY s.robot, m_date, k) AS claim,
            CAST(s.robot AS INT) AS robot,
            CAST(m_date + CAST(floor({u(13, 's.robot', 'CAST(m_date AS VARCHAR)', 'k')} * 28) AS INT) AS DATE) AS service_day_dt,
            CAST(round(exp(4.6 + 4.2 * {u(14, 's.robot', 'CAST(m_date AS VARCHAR)', 'k')}), 2) AS DECIMAL(12,2)) AS paid,
            CAST(CASE WHEN {u(15, 's.robot', 'CAST(m_date AS VARCHAR)', 'k')} < 0.6 THEN 0
                      WHEN {u(15, 's.robot', 'CAST(m_date AS VARCHAR)', 'k')} < 0.85 THEN 1
                      WHEN {u(15, 's.robot', 'CAST(m_date AS VARCHAR)', 'k')} < 0.95 THEN 2 ELSE 3 END AS INT) AS category
          FROM (
            SELECT s.robot, CAST(date_add(DATE '{START}', INTERVAL (m) MONTH) AS DATE) AS m_date
            FROM _spans s, range(s.m0, s.m1) t(m)
          ) s, range(3) t2(k)
          WHERE {u(17, 's.robot', 'CAST(m_date AS VARCHAR)', 'k')} < 0.4
        """)
        con.execute(f"""
          CREATE TABLE claims AS
          WITH u AS (
            SELECT claim, robot, service_day_dt, CAST(round(paid * 100) AS BIGINT) AS paid_cents, category, 0 AS status FROM _claims0
            UNION ALL
            SELECT claim + 10000000000, robot, service_day_dt, -CAST(round(paid * 100) AS BIGINT), category, 1 FROM _claims0 WHERE {u(18, 'claim')} < 0.03
            UNION ALL
            SELECT claim + 20000000000, robot, service_day_dt, CAST(round(CAST(paid * 0.9 AS DECIMAL(12,2)) * 100) AS BIGINT), category, 2 FROM _claims0 WHERE {u(18, 'claim')} < 0.03
          )
          SELECT
            robot,
            CAST(service_day_dt - DATE '1970-01-01' AS INT) AS service_day,
            CAST((year(service_day_dt) - 2022) * 12 + month(service_day_dt) - 1 AS INT) AS month,
            paid_cents,
            category,
            CAST(status AS INT) AS status,
            CAST(year(service_day_dt) AS INT) AS year
          FROM u
        """)
        con.execute("DROP TABLE _claims0")
    else:
        # Streaming/unsorted generation for extreme bonkers scales (>= 5000) where global ORDER BY over 1B+ rows explodes spill
        con.execute(f"""
          CREATE TABLE claims AS
          WITH base AS (
            SELECT
              CAST(s.robot AS INT) AS robot,
              m,
              k,
              CAST(date_add(DATE '{START}', INTERVAL (m) MONTH) AS DATE) AS m_date
            FROM _spans s, range(s.m0, s.m1) t(m), range(3) t2(k)
          ),
          c0 AS (
            SELECT
              robot,
              CAST(m_date + CAST(floor({u(13, 'robot', 'CAST(m_date AS VARCHAR)', 'k')} * 28) AS INT) AS DATE) AS service_day_dt,
              CAST(round(exp(4.6 + 4.2 * {u(14, 'robot', 'CAST(m_date AS VARCHAR)', 'k')}), 2) AS DECIMAL(12,2)) AS paid,
              CAST(CASE WHEN {u(15, 'robot', 'CAST(m_date AS VARCHAR)', 'k')} < 0.6 THEN 0
                        WHEN {u(15, 'robot', 'CAST(m_date AS VARCHAR)', 'k')} < 0.85 THEN 1
                        WHEN {u(15, 'robot', 'CAST(m_date AS VARCHAR)', 'k')} < 0.95 THEN 2 ELSE 3 END AS INT) AS category,
              ({u(18, 'robot', 'm', 'k')} < 0.03) AS is_vr
            FROM base
            WHERE {u(17, 'robot', 'CAST(m_date AS VARCHAR)', 'k')} < 0.4
          )
          SELECT robot,
                 CAST(service_day_dt - DATE '1970-01-01' AS INT) AS service_day,
                 CAST((year(service_day_dt) - 2022) * 12 + month(service_day_dt) - 1 AS INT) AS month,
                 CAST(round(paid * 100) AS BIGINT) AS paid_cents,
                 category, 0::INT AS status, CAST(year(service_day_dt) AS INT) AS year
          FROM c0
          UNION ALL
          SELECT robot,
                 CAST(service_day_dt - DATE '1970-01-01' AS INT),
                 CAST((year(service_day_dt) - 2022) * 12 + month(service_day_dt) - 1 AS INT),
                 -CAST(round(paid * 100) AS BIGINT),
                 category, 1::INT, CAST(year(service_day_dt) AS INT)
          FROM c0 WHERE is_vr
          UNION ALL
          SELECT robot,
                 CAST(service_day_dt - DATE '1970-01-01' AS INT),
                 CAST((year(service_day_dt) - 2022) * 12 + month(service_day_dt) - 1 AS INT),
                 CAST(round(CAST(paid * 0.9 AS DECIMAL(12,2)) * 100) AS BIGINT),
                 category, 2::INT, CAST(year(service_day_dt) AS INT)
          FROM c0 WHERE is_vr
        """)

    con.execute("DROP TABLE _spans")

    # 4. claims_append (1% sample for W4; deterministic hash filter avoids giant reservoir memory at bonkers scale)
    if not skip_global_sort and scale <= 200:
        con.execute("CREATE TABLE claims_append AS SELECT robot, service_day, month, paid_cents + 1 AS paid_cents, category, status, year FROM claims USING SAMPLE 1 PERCENT (reservoir, 7)")
    else:
        con.execute("CREATE TABLE claims_append AS SELECT robot, service_day, month, paid_cents + 1 AS paid_cents, category, status, year FROM claims WHERE (hash(robot, service_day, paid_cents, status, 7) % 100) = 0")

    counts = {tb: con.execute(f"SELECT count(*) FROM {tb}").fetchone()[0] for tb in ('claims', 'mm', 'tall', 'claims_append')}
    con.close()
    total_s = time.perf_counter() - t0
    db_bytes = os.path.getsize(db)
    man = {
        'dataset': 'gearwell-bonkers' if scale >= 200 else 'gearwell',
        'scale': scale,
        'robots': n,
        'skip_global_sort': skip_global_sort,
        'db_bytes': db_bytes,
        'build_seconds': round(total_s, 2),
        'tables': {k: {'rows': v} for k, v in counts.items()},
    }
    with open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(man, f, indent=2)
    return man


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scale', type=int, default=1000)
    ap.add_argument('--out', required=True)
    ap.add_argument('--memory-limit', default=None)
    ap.add_argument('--threads', type=int, default=None)
    ap.add_argument('--temp-dir', default=None)
    ap.add_argument('--skip-global-sort', action='store_true')
    a = ap.parse_args()
    man = build_bonkers(a.out, a.scale, memory_limit=a.memory_limit, threads=a.threads,
                        temp_dir=a.temp_dir, skip_global_sort=a.skip_global_sort)
    print(json.dumps(man, indent=2))


if __name__ == '__main__':
    main()
