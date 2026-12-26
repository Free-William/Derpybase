# SPDX-License-Identifier: Apache-2.0
"""Encode NYC Open Data projected CSV snapshots into the timelines format."""
import argparse
import json
import sqlite3
import time
from pathlib import Path

import duckdb
import numpy as np


def build(files, out, day):
    out.mkdir(parents=True, exist_ok=False)
    db = duckdb.connect(str(out / 'coded.duckdb'))
    db.execute("SET threads=2; SET memory_limit='1200MB'")
    db.execute("CREATE TABLE snapshot AS SELECT ?::DATE - DATE '1970-01-01' AS observed", [day])
    db.execute("""CREATE TABLE raw AS SELECT *, try_cast(unique_key AS BIGINT) AS request,
        try_cast(created_date AS TIMESTAMP) AS start_ts, try_cast(closed_date AS TIMESTAMP) AS end_ts
        FROM read_csv(?, header=true, all_varchar=true, filename=true)""", [list(map(str, files))])
    db.execute("""CREATE TABLE duplicates AS SELECT request FROM raw GROUP BY request HAVING count(*)>1""")
    db.execute("""CREATE TABLE checked AS SELECT r.*, CASE
        WHEN request IS NULL OR NOT regexp_full_match(unique_key,'[0-9]+') THEN 'bad key'
        WHEN d.request IS NOT NULL THEN 'duplicate key'
        WHEN start_ts IS NULL OR start_ts::DATE < DATE '2010-01-01'
          OR start_ts::DATE > DATE '1970-01-01'+observed::INT THEN 'bad creation'
        WHEN closed_date IS NOT NULL AND end_ts IS NULL THEN 'bad closure'
        WHEN end_ts < start_ts THEN 'closed before creation'
        WHEN end_ts::DATE > DATE '1970-01-01'+observed::INT THEN 'future closure'
        WHEN coalesce(trim(agency),'')='' THEN 'missing agency'
        WHEN upper(coalesce(trim(borough),'')) IN ('','UNSPECIFIED') THEN 'missing borough'
        WHEN coalesce(trim(status),'')='' THEN 'missing status'
        WHEN (upper(trim(status))='CLOSED') <> (end_ts IS NOT NULL) THEN 'closure/status conflict'
        WHEN coalesce(trim(complaint_type),'')='' THEN 'missing complaint'
        END AS reason FROM raw r LEFT JOIN duplicates d USING(request) CROSS JOIN snapshot""")
    db.execute("COPY (SELECT * FROM checked WHERE reason IS NOT NULL) TO '{dest}' (FORMAT PARQUET)".format(dest=str(out / 'held.parquet').replace("'", "''")))
    held = dict(db.execute("SELECT reason,count(*) FROM checked WHERE reason IS NOT NULL GROUP BY reason").fetchall())
    db.execute("CREATE VIEW valid AS SELECT * FROM checked WHERE reason IS NULL")
    for name in ('agency', 'status', 'complaint_type'):
        db.execute(f"""CREATE TABLE dict_{name} AS SELECT {name},
            (row_number() OVER (ORDER BY {name})-1)::INT AS {name}_id
            FROM (SELECT DISTINCT {name} FROM valid)""")
    db.execute(r"""CREATE TABLE mapping AS SELECT complaint_type_id,
        (dense_rank() OVER (ORDER BY lower(regexp_replace(trim(complaint_type),'\s+',' ','g')))-1)::INT AS clean_id
        FROM dict_complaint_type ORDER BY complaint_type_id""")
    db.execute("""CREATE TABLE requests AS SELECT request, start_ts::DATE-DATE '1970-01-01' AS opened,
        coalesce(end_ts::DATE-DATE '1970-01-01', observed+1) AS closed,
        agency_id,status_id,complaint_type_id FROM valid JOIN dict_agency USING(agency)
        JOIN dict_status USING(status) JOIN dict_complaint_type USING(complaint_type) CROSS JOIN snapshot""")
    total = db.execute("SELECT count(*) FROM raw").fetchone()[0]
    for table in ('valid', 'checked', 'raw', 'duplicates'):
        db.execute('DROP ' + ('VIEW' if table == 'valid' else 'TABLE') + ' ' + table)
    meta = dict(dataset='nyc-311', scale=total, observed=day, held=held, tables={})
    lite = sqlite3.connect(out / 'coded.sqlite')
    for table in ('snapshot', 'requests', 'mapping'):
        cur = db.execute('SELECT * FROM ' + table)
        cols = [c[0] for c in cur.description]
        lite.execute(f"CREATE TABLE {table} ({','.join(c+' INTEGER' for c in cols)})")
        count = 0
        while batch := cur.fetchmany(65536):
            count += len(batch)
            lite.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for c in cols)})", batch)
            for name, values in zip(cols, zip(*batch)):
                kind = 'i64' if name == 'request' else 'i32'
                with (out / f'{table}.{name}.{kind}').open('ab') as dst:
                    np.asarray(values, dtype='int64' if kind == 'i64' else 'int32').tofile(dst)
        meta['tables'][table] = dict(rows=count, columns=cols)
    lite.commit()
    lite.close()
    db.close()
    assert total == sum(held.values()) + meta['tables']['requests']['rows']
    (out / 'manifest.json').write_text(json.dumps(meta, indent=2))
    print(meta)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--observed', required=True)
    parser.add_argument('files', nargs='+', type=Path)
    args = parser.parse_args()
    start = time.perf_counter()
    build(args.files, args.out, args.observed)
    print('seconds', time.perf_counter()-start)
