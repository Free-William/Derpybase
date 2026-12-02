# SPDX-License-Identifier: Apache-2.0
"""Witness checks for the patient-journeys flex (DRAFT). Run: python test_journeys.py

They check the synthetic data is reproducible and well formed, and that the viz config and the data agree.
They do not check that the picture is realistic: it is synthetic by design.
"""
import json, os, re, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, 'journeys.json')))
ZONES = set(re.findall(r"\{ id: '([a-z]+)', (?:short: '[^']*', )?label:", open(os.path.join(HERE, 'triage.js')).read()))

class Journeys(unittest.TestCase):
    def test_reproducible(self):
        """Same seed, same bytes: the committed journeys.json is what make_journeys.py writes."""
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, 'j.json')
            subprocess.run([sys.executable, os.path.join(HERE, 'make_journeys.py')], check=True, capture_output=True,
                           env={**os.environ, 'JOURNEYS_OUT': out})
            self.assertEqual(open(out, 'rb').read(), open(os.path.join(HERE, 'journeys.json'), 'rb').read())

    def test_labelled_synthetic(self):
        self.assertIs(DATA['synthetic'], True)
        self.assertTrue(all(i['id'].startswith('SYN-') for i in DATA['items']))
        self.assertTrue(any('Synthetic' in n for n in DATA['notes']))

    def test_never_reads_the_answer_key(self):
        src = open(os.path.join(HERE, 'make_journeys.py')).read()
        self.assertNotIn('planted_cases', src)
        self.assertNotIn("'planted'", src)

    def test_paths_well_formed(self):
        ids = set()
        for it in DATA['items']:
            self.assertNotIn(it['id'], ids); ids.add(it['id'])
            P = it['path']
            self.assertIn(P[0][0], ('home', 'snf')); self.assertLess(P[0][1], 0)
            for (za, ta), (zb, tb) in zip(P, P[1:]):
                self.assertLess(ta, tb, it['id']); self.assertNotEqual(za, zb, it['id'])
            self.assertTrue(all(z in ZONES for z, _ in P), it['id'])
            self.assertLessEqual(P[-1][1], DATA['horizon'])

    def test_series(self):
        for it in DATA['items']:
            al = it['s']['allowed']
            self.assertTrue(all(b[1] >= a[1] - 1e-6 and b[0] >= a[0] for a, b in zip(al, al[1:])), it['id'])
            self.assertTrue(all(s in ('ok', 'watch', 'danger') for _, s in it['s']['status']))
            self.assertAlmostEqual(it['a']['allowed_total'], round(al[-1][1]), delta=1)

    def test_flags_agree_with_paths(self):
        for it in DATA['items']:
            a, P = it['a'], it['path']
            doors = sum(1 for z, _ in P if z == 'door')
            self.assertGreaterEqual(doors, a['returns'], it['id'])          # every return comes through an ER door
            if a['ret'] == 'Bounced back after early step-down': self.assertTrue(a['early'] and a['returns'] >= 1, it['id'])
            if not a['seen_er']: self.assertEqual(doors, 0, it['id'])
            if a['door_to_provider'] is not None: self.assertGreaterEqual(a['door_to_provider'], 0)

    def test_paid_ratios_from_store(self):
        for p in ('BB', 'HW', 'EC'):
            self.assertEqual(DATA['paid_ratio_source'][p], 'store lines')
        self.assertEqual(DATA['paid_ratio']['NONE'], 0.0)

if __name__ == '__main__':
    unittest.main()
