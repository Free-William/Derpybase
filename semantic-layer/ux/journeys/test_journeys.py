# SPDX-License-Identifier: Apache-2.0
"""Witness checks for the patient-journeys flex (DRAFT). Run: python test_journeys.py

They check the synthetic data is reproducible and well formed, and that the viz config and the data agree.
They do not check that the picture is realistic: it is synthetic by design.
"""
import json, os, re, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, 'journeys.json')))
ZONES = set(re.findall(r"\{ id: '([a-z]+)', (?:short: '[^']*', )?label:", open(os.path.join(HERE, 'triage.js')).read()))

def DotAt(series, t):
    """Linear interpolation, as dotflow.js linAt does."""
    if t <= series[0][0]: return series[0][1]
    for (ta, va), (tb, vb) in zip(series, series[1:]):
        if tb >= t: return va + (vb - va) * (t - ta) / max(1e-9, tb - ta)
    return series[-1][1]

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
        """Only data/stage-a/inputs/ is opened (a source check: every open() goes through rows() or INPUTS)."""
        src = open(os.path.join(HERE, 'make_journeys.py')).read()
        self.assertNotIn('planted_cases', src)
        self.assertEqual(re.findall(r"os\.path\.join\(HERE, '\.\.', '\.\.', '\.\.', 'data', '([^']+)', '([^']+)'\)", src), [('stage-a', 'inputs')])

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
            self.assertTrue(all(s in ('ok', 'watch', 'early', 'danger') for _, s in it['s']['status']))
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
            self.assertTrue(DATA['paid_ratio_source'][p].startswith('store lines (median of '))
        self.assertEqual(DATA['paid_ratio']['NONE'], 0.0)
        # EC writes some charge codes without leading zeros (761 for 00761): they must count too
        import csv, glob, statistics
        rs = []
        for f in glob.glob(os.path.join(HERE, '..', '..', '..', 'data', 'stage-a', 'inputs', 'ec_claims_lines_*.csv')):
            for r in csv.DictReader(open(f)):
                code = r['code'].strip().lstrip('0')
                try: al, pd = float(r['allowed'].replace('$', '').replace(',', '')), float(r['paid'].replace('$', '').replace(',', ''))
                except ValueError: continue
                if code in ('761', '712', '745', '730') and al > 0 and pd >= 0: rs.append(pd / al)
        self.assertGreater(len(rs), 4)
        self.assertEqual(DATA['paid_ratio']['EC'], round(statistics.median(rs), 3))

    def test_returns_match_return_doors(self):
        for it in DATA['items']:
            left, n = False, 0
            for k, (z, t) in enumerate(it['path']):
                if k and t >= 0 and z in ('home', 'snf'): left = True
                elif left and z == 'door': n += 1
            self.assertEqual(n, it['a']['returns'], it['id'])

    def test_early_by_the_numbers_shown(self):
        for it in DATA['items']:
            a = it['a']
            if a['early']: self.assertLess(a['actual_days'], 0.68 * a['exp_days'], it['id'])

    def test_left_unseen_not_billed(self):
        for it in DATA['items']:
            # only an earlier urgent-care or clinic visit (at most $260) can be billed: the ER visit itself is not
            if it['a']['outcome'].startswith('Left'): self.assertLessEqual(it['a']['allowed_total'], 260, it['id'])

    def test_nothing_accrues_before_first_contact(self):
        for it in DATA['items']:
            self.assertEqual(DotAt(it['s']['allowed'], 0), 0, it['id'])

    def test_viz_numbers_match_summary(self):
        """Run triage.js under node: its KPIs at day 30 and its compare table agree with the generator's summary."""
        import shutil
        if not shutil.which('node'): self.skipTest('node not installed')
        js = r'''
          global.window = global; require(process.argv[1] + '/dotflow.js'); require(process.argv[1] + '/triage.js');
          const d = require(process.argv[1] + '/journeys.json'), c = TriageJourneys.config(d), api = {items: d.items, state: {focus: 'all'}};
          const k = c.kpis(api, d.horizon); c.sidePanel(api);
          console.log(JSON.stringify({back: k[2].v, bounce: k[3].v, table: api._chStats.map(r => [r.ch, r.n])}));'''
        out = json.loads(subprocess.run(['node', '-e', js, HERE], check=True, capture_output=True, text=True).stdout)
        S = DATA['summary']
        self.assertEqual(out['back'], S['readmit'] + S['r72'])
        self.assertEqual(out['bounce'], S['bounce_early'])
        self.assertEqual({ch: n for ch, n in out['table']}, {ch: v['n'] for ch, v in S['by_channel'].items()})

    def _node(self, body):
        import shutil
        if not shutil.which('node'): self.skipTest('node not installed')
        js = r"""global.window = global; require(process.argv[1] + '/dotflow.js'); require(process.argv[1] + '/triage.js');
          const d = require(process.argv[1] + '/journeys.json'), c = TriageJourneys.config(d), api = {items: d.items, state: {focus: 'all'}, clock: DotFlow.Clock(c.clock)};
          """ + body
        return json.loads(subprocess.run(['node', '-e', js, HERE], check=True, capture_output=True, text=True).stdout)

    def test_clock_knee_is_continuous_and_invertible(self):
        """The squeezed clock: log to day 10 at 90% of the loop, linear after; t(u(x)) == x everywhere, no jump at the knee."""
        out = self._node(r"""const k = api.clock, ts = [-30, 0, 1, 59, 600, 14399, 14400, 14401, 30000, 43200], e = 1e-6;
          console.log(JSON.stringify({rt: ts.map(t => Math.abs(k.t(k.u(t)) - t)), uk: k.u(14400), u1: k.u(43200), gap: Math.abs(k.t(0.9 + e) - k.t(0.9 - e))}));""")
        self.assertTrue(all(x < 1e-6 * 43200 for x in out['rt']), out['rt'])
        self.assertAlmostEqual(out['uk'], 0.9, places=9)
        self.assertAlmostEqual(out['u1'], 1.0, places=9)
        self.assertLess(out['gap'], 1.0)

    def test_every_layout_places_every_step(self):
        """Lanes and the portrait map give every step of every path a zone, and a lane is the way the patient first came in."""
        out = self._node(r"""const lanes = c.layouts[0], ids = new Set(lanes.zones.map(z => z.id)), pids = new Set(c.narrow.zones.map(z => z.id));
          let miss = 0, wrongLane = 0, pmiss = 0;
          d.items.forEach(it => it.path.forEach(p => { const z = lanes.zoneOf(it, p[0]); if (!ids.has(z)) miss++; if (!z.endsWith('|' + it.a.channel)) wrongLane++; if (!pids.has(p[0])) pmiss++; }));
          console.log(JSON.stringify({miss, wrongLane, pmiss, lanes: lanes.lanes.map(l => l.ch).sort()}));""")
        self.assertEqual((out['miss'], out['wrongLane'], out['pmiss']), (0, 0, 0))
        self.assertEqual(out['lanes'], sorted(DATA['summary']['by_channel']))

    def test_finale_adds_up(self):
        """The day-30 card: each way in's outcome bar counts everyone who came in that way, and 'came back' equals the KPI."""
        out = self._node(r"""const h = c.finale(api), rows = [...h.matchAll(/<tr><td[\s\S]*?<\/tr>/g)].map(m => m[0]);
          const sums = rows.map(r => [...r.matchAll(/: (\d+) of (\d+)"/g)].reduce((a, m) => [a[0] + +m[1], +m[2]], [0, 0]));
          const back = rows.map(r => { const m = /Came back to the ER: (\d+) of/.exec(r); return m ? +m[1] : 0; }).reduce((a, b) => a + b, 0);
          console.log(JSON.stringify({sums, back, nback: d.items.filter(it => it.a.returns > 0).length}));""")
        self.assertEqual(len(out['sums']), 5)
        for got, n in out['sums']: self.assertEqual(got, n)
        self.assertEqual(out['back'], out['nback'])

    def test_search_finds_by_code_and_clinician(self):
        """Find matches the id, the diagnosis code and a clinician's name, case-insensitively."""
        out = self._node(r"""const it = d.items.find(i => i.a.attending), q = s => d.items.filter(i => c.search(i, s.toLowerCase())).length;
          console.log(JSON.stringify({id: q(it.id), dx: q(it.a.dx), att: q(it.a.attending.toUpperCase()), none: q('zzzz-nothing')}));""")
        self.assertEqual(out['id'], 1)
        self.assertGreaterEqual(out['dx'], 1)
        self.assertGreaterEqual(out['att'], 1)
        self.assertEqual(out['none'], 0)

if __name__ == '__main__':
    unittest.main()
