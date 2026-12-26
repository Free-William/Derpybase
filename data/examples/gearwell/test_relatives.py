import csv
import random
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import relatives


class Kin(unittest.TestCase):
    def test_stream(self):
        ids = ['GW%06d' % n for n in range(1, 31)]
        state = random.getstate()
        def make(keys, seed=1217):
            with tempfile.TemporaryDirectory() as d:
                relatives.write(d, keys, set(ids[:10]), seed, '2022-01', '2026-11')
                def read(name):
                    with (Path(d) / 'relationships' / (name + '.csv')).open(newline='') as f:
                        return list(csv.DictReader(f))
                return read('households'), read('relatives')
        homes, links = make(ids)
        self.assertEqual((homes, links), make(ids[::-1]))
        self.assertNotEqual((homes, links), make(ids, 42))
        self.assertEqual(random.getstate(), state)
        for sample, full in zip(make(ids[:10]), (homes, links)):
            self.assertEqual(sample, full[:len(sample)])
        alias = {r['person_id']: r['member_id'] for r in homes}
        self.assertEqual(set(alias.values()), set(ids))
        self.assertEqual(len(alias), len(ids))
        pairs = [(r['member_id'], alias[r['relative_id']]) for r in links]
        self.assertTrue(any(a != b and (b, a) not in pairs for a, b in pairs))
        self.assertEqual(sum(a == b for a, b in pairs), 1)
        self.assertTrue(any(r['valid_to'] and r['valid_to'] < '2026-11-01' for r in links))
        self.assertTrue(all(r['relative_id'] not in ids for r in links))
