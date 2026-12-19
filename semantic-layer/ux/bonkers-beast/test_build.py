import csv
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from build import build


class Replay(unittest.TestCase):
    def test_raw(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            build(out, 17, True)
            expected = Counter()
            with (out/'claims.csv').open() as f:
                claims = csv.DictReader(f)
                for a in claims:
                    b = next(claims)
                    self.assertEqual(a['robot_id'], b['robot_id'])
                    self.assertLess(a['date'], b['date'])
                    expected[b['date'][:4], b['date'] >= '2015-10-01', a['setting'],
                             b['setting'], b['diagnosis'], b['procedure']] += 1
            actual = Counter()
            with (out/'rolls.csv').open() as f:
                for year, era, a, b, d, p, n in list(csv.reader(f))[1:]:
                    actual[year, era >= '2015-10-01', a, b, d, p] += int(n)
            self.assertEqual(actual, expected)
            self.assertEqual(len({k[0] for k in actual}), 60)
            self.assertEqual({k[1] for k in actual if k[0]=='2015'}, {False, True})


if __name__ == '__main__':
    unittest.main()
