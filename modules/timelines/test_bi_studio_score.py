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
        self.capture['runs'][0]['ms'] = 3
        for bad_adapter in (
            dict(webgl2=True, software=True, renderer='NVIDIA RTX 5060'),
            dict(webgl2=True, renderer='SwiftShader'),
            dict(webgl2=True, renderer='NVIDIA RTX 5060'),
            dict(software=False, renderer='NVIDIA RTX 5060'),
            dict(webgl2=1, software=0, renderer='NVIDIA RTX 5060'),
            dict(webgl2=True, software=False, renderer='SwiftShader'),
            dict(webgl2=True, software=False, renderer='ANGLE (Microsoft, Microsoft Basic Render Driver, D3D11)'),
            dict(webgl2=True, software=False, renderer='llvmpipe (LLVM 15.0.7, 256 bits)'),
        ):
            self.capture['adapter'] = bad_adapter
            with self.assertRaisesRegex(ValueError, 'WebGL2'):
                self.result_row()
        self.capture['adapter'] = dict(webgl2=True, software=False, renderer='NVIDIA RTX 5060')
        next(iter(self.refs.values()))['answer_json'] = '[1]'
        with self.assertRaisesRegex(ValueError, 'digest'):
            self.result_row()

class UiRows(unittest.TestCase):
    def test_unusable_rules(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent / 'bi_studio'))
        import ui_rows
        doc = {'moves': {'I2': {'median_ms': 400, 'best_ms': 300, 'agree': True,
                                'runs': [{'ms': t, 'agree': True} for t in (300, 350, 400, 450, 500)]},
                         'I7': {'median_ms': 600, 'best_ms': 500, 'agree': True,
                                'runs': [{'ms': t, 'agree': True, 'steps': []} for t in (500, 550, 600, 650, 700)]},
                         'I8': {'median_ms': 49000, 'best_ms': 48000, 'agree': True,
                                'runs': [{'ms': t, 'agree': True} for t in (48000, 48500, 49000, 49500, 50000)]},
                         'I6': {'median_ms': None, 'best_ms': None, 'agree': False,
                                'runs': [{'ms': None, 'agree': False}] * 5}}}
        got = {r[3]: r for r in ui_rows.rows('pbi', 20, doc, 'now')}
        self.assertIn('usable', got['I2'][11])
        self.assertNotIn('UNUSABLE', got['I2'][11])
        self.assertIn('over 10x the 50 ms budget', got['I7'][11])
        self.assertIn('over 30 s', got['I8'][11])
        self.assertEqual(got['I6'][9], 'no')
        self.assertIn('no run showed the answer', got['I6'][11])
        # Incomplete (<5) runs must be rejected as agree=no and UNUSABLE.
        short = {'moves': {'I2': {'median_ms': 100, 'best_ms': 100, 'agree': True,
                                  'runs': [{'ms': 100, 'agree': True}]}}}
        short_row = ui_rows.rows('pbi', 20, short, 'now')[0]
        self.assertEqual(short_row[9], 'no')
        self.assertIn('incomplete reps (1/5)', short_row[11])
