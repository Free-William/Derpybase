import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import run_score as s


class Replay(unittest.TestCase):
    def test_reference(self):
        refs = s.references()
        self.assertEqual(len(refs), 197)
        for key, (program, fixtures) in refs.items():
            self.assertGreaterEqual(len(fixtures), 2, key)
            self.assertTrue(s.same(program, program, fixtures), key)

    def test_boundary(self):
        program, fixtures = s.references()['cb002', '1']
        self.assertFalse(s.same(program, ['more than', '$x', 20], fixtures))
        self.assertFalse(s.same(program, ['at least', '$x', 19], fixtures))

    def test_coverage(self):
        rows = s.replay()
        self.assertEqual(len(rows), 197 * 4)
        self.assertEqual({r['cat'] for r in rows if r['run']}, set('C04 C05 C06 C10 C11 C12 C13'.split()))
        self.assertTrue(any(r['run'] and r['run'] != r['judge'] for r in rows))
        self.assertTrue(all(not r['run'] for r in rows if r['model'] == 'control-haiku'))
