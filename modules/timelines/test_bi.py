# SPDX-License-Identifier: Apache-2.0
import csv
import hashlib
from pathlib import Path
import tempfile
import unittest

import duckdb

import bi_reference as ref
from bi_score import score
from make_nyc_311 import build


class BI(unittest.TestCase):
    def test_budgets(self):
        moves = ref.read('interactions.csv')
        self.assertEqual([int(r['snappy_ms']) for r in moves.values()],
                         [1000, 300, 150, 500, 500, 100, 50, 2000])
        self.assertTrue(all(None not in r for r in moves.values()))

    def test_recorded(self):
        with (ref.ROWS / 'bi_reference.csv').open(newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 32)
        self.assertEqual({(row['scale'], row['move']) for row in rows},
                         {(str(s), m) for s in (20, 100, 200, 2000000)
                          for m in ref.read('interactions.csv')})
        for row in rows:
            self.assertEqual(hashlib.sha256(row["answer_json"].encode()).hexdigest(), row["sha256"])
            self.assertEqual(row['snappy_ms'], ref.read('interactions.csv')[row['move']]['snappy_ms'])

    def test_score(self):
        runs = [dict(ms=t, first_ms=5, answer=[42]) for t in (1900, 800, 900, 950, 1100)]
        capture = dict(at='2026-12-22T00:00Z', machine='fixture', scale=1,
                       engine='studio-live', source='fixture', dataset='gearwell-bonkers',
                       move='I1', runs=runs)
        self.assertEqual(score(capture, [42])[7:10], [800, 950, 'yes'])
        runs[4]['answer'] = [41]
        row = score(capture, [42])
        self.assertEqual(row[9], 'no')
        self.assertIn('mismatch_runs=5', row[-1])
        runs[0]['first_ms'] = 2000
        with self.assertRaises(ValueError):
            score(capture, [42])
        runs.pop()
        with self.assertRaises(ValueError):
            score(capture, [42])

    def test_gearwell(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with duckdb.connect(str(folder / 'coded.duckdb')) as db:
                db.execute("""CREATE TABLE claims AS SELECT 1 robot, 19522 service_day,
                    17 AS month, 125 paid_cents;
                    CREATE TABLE claims_append AS SELECT 1 robot, 19522 service_day,
                    17 AS month, -25 paid_cents;
                    CREATE TABLE mm AS SELECT 1 robot, 17 AS month, 19509 month_day;
                    CREATE TABLE tall AS SELECT * FROM (VALUES
                        (0,1,0,3,19500,19524,1,0), (1,1,0,4,19522,19524,0,0),
                        (2,2,0,-1,19523,19524,1,1))
                        t(rowno,robot,attr,county,valid_from,valid_to,approved,held)""")
            _, _, a = ref.reference(folder, folder)
            self.assertEqual(a['I1']['area'], [(3, 125)])
            self.assertEqual(a['I5']['kpi'], (125,))
            self.assertEqual(a['I7'][-1], dict(day=19523, counts=[(3, 1, 1)], held=1))
            self.assertEqual(a['I8']['tiles']['kpi'], (100,))

    def test_311(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'snapshot'
            raw = Path(tmp) / 'raw.csv'
            raw.write_text('unique_key,created_date,closed_date,agency,borough,status,complaint_type\n'
                           '1,2020-01-01,2020-01-02,A,BRONX,Closed,Noise\n'
                           '2,2020-01-02,,A,BRONX,Open,Noise\n'
                           '3,2020-01-02,,A,,Open,Noise\n'
                           '100,2020-01-01,,B,BRONX,Open,Noise\n')
            build([raw], folder, '2020-01-03')
            _, _, a = ref.reference(folder, folder)
            self.assertEqual(a['I1']['kpi'], (2,))
            self.assertEqual(a['I5']['kpi'], (2,))
            self.assertEqual(a['I7'][-1]['counts'], [(0, 1)])
            self.assertEqual(a['I7'][-1]['held'], 1)
            self.assertEqual(a['I8']['tiles']['kpi'], (3,))


if __name__ == '__main__':
    unittest.main()
