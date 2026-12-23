# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from bi_studio_score import observed


class Capture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'test.json'
        self.refs = {('sample', '20', 'I7'): {'answer_json': '[]', 'sha256': hashlib.sha256(b'[]').hexdigest()}}
        self.capture = dict(at='2026-12-22T18:45Z', dataset='sample', scale=20, engine='studio-rolled',
                            machine='beast', move='I7', source='test', adapter=dict(webgl2=True, software=False,
                            renderer='NVIDIA RTX 5060'), runs=[dict(ms=3, frames_ms=[1, 2, 3, 4, 5], answer=[])
                                                              for _ in range(5)])

    def result_row(self):
        self.path.write_text(json.dumps(self.capture))
        return observed(self.path, self.refs)

    def test_agreement(self):
        row = self.result_row()
        self.assertEqual(row[8:10], [3, 'yes'])
        self.assertIn('fallback=detail', row[-1])
        self.capture['runs'][2]['answer'] = [42]
        self.assertIn('mismatch_runs=3', self.result_row()[-1])

    def test_incomplete(self):
        self.capture.update(errors=['timed out'], runs=[])
        self.assertEqual(self.result_row()[5:11], [''] * 6)

    def test_invalid(self):
        self.capture['runs'][0]['ms'] = 4
        with self.assertRaisesRegex(ValueError, 'slider'):
            self.result_row()
        self.capture['adapter']['software'] = True
        with self.assertRaisesRegex(ValueError, 'WebGL2'):
            self.result_row()
        next(iter(self.refs.values()))['answer_json'] = '[1]'
        with self.assertRaisesRegex(ValueError, 'digest'):
            self.result_row()

class UiRows(unittest.TestCase):
    def test_unusable_rules(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent / 'bi_studio'))
        import ui_rows
        doc = {'moves': {'I2': {'median_ms': 400, 'best_ms': 300, 'agree': True, 'runs': [{'agree': True}]},
                         'I7': {'median_ms': 600, 'best_ms': 500, 'agree': True, 'runs': [{'agree': True, 'steps': []}]},
                         'I8': {'median_ms': 49000, 'best_ms': 48000, 'agree': True, 'runs': [{'agree': True}]},
                         'I6': {'median_ms': None, 'best_ms': None, 'agree': False, 'runs': [{'agree': False}]}}}
        got = {r[3]: r for r in ui_rows.rows('pbi', 20, doc, 'now')}
        self.assertIn('usable', got['I2'][11])
        self.assertNotIn('UNUSABLE', got['I2'][11])
        self.assertIn('over 10x the 50 ms budget', got['I7'][11])
        self.assertIn('over 30 s', got['I8'][11])
        self.assertEqual(got['I6'][9], 'no')
        self.assertIn('no run showed the answer', got['I6'][11])
