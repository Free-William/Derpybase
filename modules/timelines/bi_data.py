# SPDX-License-Identifier: Apache-2.0
"""Build only the DuckDB leg of make.py, without materializing Python arrays."""
import argparse
from pathlib import Path

import duckdb
import make


def build(out, scale):
    out.mkdir(parents=True, exist_ok=False)
    with duckdb.connect(str(out / 'coded.duckdb')) as db:
        db.execute("SET threads=2; SET memory_limit='2100MB'")
        db.execute("CREATE SCHEMA g; USE g")
        # Stop at claims. The remaining sources do not feed any CODED projection.
        for sql in make.gen.statements(str(scale * 5000)):
            db.execute(sql)
            if sql == 'DROP TABLE claims0':
                break
        db.execute("USE main")
        for name, query in make.CODED.items():
            db.execute(f'CREATE TABLE {name} AS {query}')
            print(scale, name, db.execute(f'SELECT count(*) FROM {name}').fetchone()[0], flush=True)
        db.execute("DROP SCHEMA g CASCADE; SET threads=1")
        db.execute("""CREATE TABLE claims_append AS SELECT robot, service_day, month,
            paid_cents + 1 AS paid_cents, category, status, year
            FROM claims USING SAMPLE 1 PERCENT (reservoir, 7)""")
        db.execute("COPY claims_append TO ? (FORMAT PARQUET)", [str(out / 'late.parquet')])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('scale', type=int, choices=[1, 20, 100, 200])
    args = parser.parse_args()
    build(args.out, args.scale)
