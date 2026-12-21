# SPDX-License-Identifier: Apache-2.0
"""Small independent expectations, including a same-day closure and conflicting duplicates."""
import datetime
import json
from pathlib import Path
import tempfile
import unittest

import duckdb

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench
import bench_311
from make_nyc_311 import build


class Test311(unittest.TestCase):
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'input.csv'
            source.write_text("""unique_key,created_date,closed_date,agency,borough,status,complaint_type
1,2020-01-01,2020-01-02,A,BRONX,Closed,LOUD  Music
2,2020-01-02,,A,BRONX,Open,loud music
3,2020-01-02,2020-01-02,A,BRONX,Closed,loud music
4,2020-01-02,2020-01-01,A,BRONX,Closed,Other
5,2020-01-02,,A,,Open,Other
6,2020-01-02,,A,BRONX,Open,Other
6,2020-01-02,,B,BRONX,Open,Other
7,2020-01-02,,A,BRONX,Closed,Other
""")
            out = Path(tmp) / 'data'
            build([source], out, '2020-01-02')
            manifest = json.loads((out / 'manifest.json').read_text())
            self.assertEqual(manifest['held'], {'duplicate key': 2, 'missing borough': 1,
                              'closed before creation': 1, 'closure/status conflict': 1})
            day = (datetime.date(2020, 1, 2)-datetime.date(1970, 1, 1)).days
            expected = {'S1': [(0, day-1, 1), (0, day, 1)], 'S2': [(1, 0), (2, 1), (3, 0)], 'S3': [(0, 3)]}
            with duckdb.connect(str(out / 'coded.duckdb')) as db:
                for w in bench.rows('workloads.csv'):
                    key = w['id']
                    if key in expected:
                        self.assertEqual(db.execute(w['duckdb_sql'].format(day=day)).fetchall(), expected[key])
                        actual = [tuple(row) for block in bench_311.arrays(out, key, day)() for row in block]
                        self.assertEqual(actual, expected[key])


if __name__ == '__main__':
    unittest.main()
