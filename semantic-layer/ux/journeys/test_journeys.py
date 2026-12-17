# SPDX-License-Identifier: Apache-2.0
"""Witness checks for the patient-journeys flex. Run: python test_journeys.py

They check the synthetic data is reproducible and well formed, and that the viz config and the data agree.
They do not check that the picture is realistic: it is synthetic by design.
"""
import json, os, re, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, 'journeys.json')))
sys.path.insert(0, HERE)
import build_journeys as BJ  # noqa: E402
ZONES = {e[5:] for e in BJ.objects_of().order if e.startswith('zone:')}   # the map's zones are objects now
PRELUDE = None

def prelude():
    """A script that sets window.SUITE_OBJECTS to the objects as the kernel admitted them and loads the suite's objects.js,
    so triage.js can read its config under node as it does in the page (written once per run)."""
    global PRELUDE
    if PRELUDE is None:
        objs, bad = BJ.admit()
        assert not bad, bad
        fd, PRELUDE = tempfile.mkstemp(suffix='.js')
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(BJ.objects_js(objs))
    return PRELUDE

from to_suite import lin_at as DotAt  # noqa: E402  (linear interpolation, as dotflow.js linAt does: one copy)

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
          global.window = global; require(process.argv[2]); require(process.argv[1] + '/dotflow.js'); require(process.argv[1] + '/triage.js');
          const d = require(process.argv[1] + '/journeys.json'), c = TriageJourneys.config(d), api = {items: d.items.filter(i => c.inMode(i, 'aligned')), state: {focus: 'all'}};
          const k = c.kpis(api, d.horizon); c.sidePanel(api);
          console.log(JSON.stringify({back: k[2].v, bounce: k[3].v, table: api._chStats.map(r => [r.ch, r.n])}));'''
        out = json.loads(subprocess.run(['node', '-e', js, HERE, prelude()], check=True, capture_output=True, text=True).stdout)
        S = DATA['summary']
        self.assertEqual(out['back'], S['readmit'] + S['r72'])
        self.assertEqual(out['bounce'], S['bounce_early'])
        self.assertEqual({ch: n for ch, n in out['table']}, {ch: v['n'] for ch, v in S['by_channel'].items()})

    def _node(self, body):
        import shutil
        if not shutil.which('node'): self.skipTest('node not installed')
        js = r"""global.window = global; require(process.argv[2]); require(process.argv[1] + '/dotflow.js'); require(process.argv[1] + '/triage.js');
          const d = require(process.argv[1] + '/journeys.json'), c = TriageJourneys.config(d), api = {items: d.items.filter(i => c.inMode(i, 'aligned')), state: {focus: 'all'}, clock: DotFlow.Clock(c.clock)};
          """ + body
        return json.loads(subprocess.run(['node', '-e', js, HERE, prelude()], check=True, capture_output=True, text=True).stdout)

    def test_clock_knee_is_continuous_and_invertible(self):
        """The squeezed clock: log to day 10 at 90% of the loop, linear after; t(u(x)) == x everywhere, no jump at the knee."""
        out = self._node(r"""const k = api.clock, ts = [-30, 0, 1, 59, 600, 14399, 14400, 14401, 30000, 43200], e = 1e-6;
          console.log(JSON.stringify({rt: ts.map(t => Math.abs(k.t(k.u(t)) - t)), uk: k.u(14400), u1: k.u(43200), gap: Math.abs(k.t(0.9 + e) - k.t(0.9 - e))}));""")
        self.assertTrue(all(x < 1e-6 * 43200 for x in out['rt']), out['rt'])
        self.assertAlmostEqual(out['uk'], 0.9, places=9)
        self.assertAlmostEqual(out['u1'], 1.0, places=9)
        self.assertLess(out['gap'], 1.0)

    def test_every_layout_places_every_step(self):
        """Lanes give every step of every path a zone that exists (a stage with no column would throw or miss), one lane per way in."""
        out = self._node(r"""const lanes = c.layouts[0], ids = new Set(lanes.zones.map(z => z.id));
          let miss = 0; d.items.forEach(it => it.path.forEach(p => { let z; try { z = lanes.zoneOf(it, p[0]); } catch (e) { z = null; } if (!ids.has(z)) miss++; }));
          console.log(JSON.stringify({miss, lanes: lanes.lanes.map(l => l.ch).sort()}));""")
        self.assertEqual(out['miss'], 0)
        self.assertEqual(out['lanes'], sorted(DATA['summary']['by_channel']))

    def test_finale_outcomes_are_true(self):
        """Each day-30 outcome holds for every patient it covers: 'Admitted, then home' ended where they live after a ward or
        ICU stay and no step-down to a nursing facility; a nursing-facility resident who went back to their own facility is never 'Nursing facility ... or still in';
        'Left the ER unseen' left unseen; 'Not sent to the ER' never reached the ER; 'Came back' came back."""
        out = self._node(r"""const bad = [], n = {};
          api.items.forEach(it => {
            const e = TriageJourneys.endOf(it), P = it.path, home = P[0][0], last = P[P.length - 1][0], z = P.slice(1).map(p => p[0]);
            n[e] = (n[e] || 0) + 1;
            const ok = { back: it.a.returns > 0,
              adm: it.a.returns === 0 && last === home && (z.includes('ward') || z.includes('icu')) && !z.includes('xfer') && (home === 'snf' || !z.includes('snf')),
              lower: it.a.returns === 0 && (last !== home || z.includes('xfer') || (home !== 'snf' && z.includes('snf'))),
              erhome: it.a.returns === 0 && it.a.seen_er && last === home && !z.includes('ward') && !z.includes('icu') && !it.a.outcome.startsWith('Left'),
              lwbs: it.a.outcome.startsWith('Left') && last === home, noer: !it.a.seen_er && last === home }[e];
            if (!ok) bad.push([it.id, e]);
            if (home === 'snf' && last === 'snf' && !z.includes('xfer') && e === 'lower') bad.push([it.id, 'resident-home-as-lower']);
          });
          const h = c.finale(api), rows = [...h.matchAll(/<tr><td[\s\S]*?<\/tr>/g)].map(m => m[0]);
          const sums = rows.map(r => [...r.matchAll(/: (\d+) of (\d+)"/g)].reduce((a, m) => [a[0] + +m[1], +m[2]], [0, 0]));
          console.log(JSON.stringify({bad: bad.slice(0, 5), nbad: bad.length, n, sums, back: c.kpis(api, d.horizon)[2].v}));""")
        self.assertEqual(out['nbad'], 0, out['bad'])
        self.assertEqual(len(out['sums']), 5)
        for got, total in out['sums']: self.assertEqual(got, total)
        self.assertEqual(out['n'].get('back', 0), out['back'])   # the card's 'came back' equals the KPI at day 30

    def test_ag20_master_parity(self):
        """AG-20 parity: Day-30 finale keeps 'Nursing facility' full (while sidePanel/lanes abbreviate),
        colorModes/zoneRing cats omit unused short, and swim-lane Ward/ICU notes put Ward before ICU."""
        out = self._node(r"""const wardNotes = c.layouts[0].zones.filter(z => z.base === 'ward').map(z => z.note);
          const chCats = c.colorModes.find(m => m.id === 'channel').cats;
          const costRamp = c.colorModes.find(m => m.id === 'allowed').ramp;
          console.log(JSON.stringify({
            finale: c.finale(api), side: c.sidePanel(api), wardNotes,
            chShort: chCats.some(x => 'short' in x), ringShort: c.zoneRing.cats.some(x => 'short' in x),
            laneShorts: c.layouts[0].lanes.map(l => [l.ch, l.short]), costRamp
          }));""")
        self.assertIn('>Nursing facility <span', out['finale'])
        self.assertNotIn('Nursing fac.', out['finale'])
        self.assertIn('>Clinic <span', out['finale'])
        self.assertIn('Nursing fac.<', out['side'])
        self.assertIn('Clinic<', out['side'])
        self.assertFalse(out['chShort'])
        self.assertFalse(out['ringShort'])
        self.assertEqual(dict(out['laneShorts'])['Nursing facility'], 'Nursing fac.')
        self.assertEqual(dict(out['laneShorts'])['Clinic appointment'], 'Clinic')
        self.assertEqual(len(out['wardNotes']), 5)
        for note in out['wardNotes']:
            self.assertEqual(note, 'An inpatient bed. Its expected length of stay depends on the condition. Intensive care. Priced at twice the general inpatient day: a synthetic uplift.')
        self.assertEqual(out['costRamp'], ['rgb(236,235,255)', 'rgb(140,128,235)', 'rgb(75,63,209)', 'rgb(29,22,96)'])

    def test_search_finds_by_code_and_clinician(self):
        """Find (given the lowercased query, as the engine passes it) matches the id, also typed without zeros or prefix, the
        diagnosis code and a clinician's name."""
        out = self._node(r"""const it = d.items.find(i => i.a.attending), q = s => d.items.filter(i => c.search(i, s.toLowerCase())).length;
          const num = String(+it.id.replace(/\D/g, ''));
          console.log(JSON.stringify({id: q(it.id), short: q(num), syn: q('syn' + num), dx: q(it.a.dx), att: q(it.a.attending.toUpperCase()), none: q('zzzz-nothing')}));""")
        self.assertEqual((out['id'], out['short'], out['syn']), (1, 1, 1))
        self.assertGreaterEqual(out['dx'], 1)
        self.assertGreaterEqual(out['att'], 1)
        self.assertEqual(out['none'], 0)

    def test_calendar_week(self):
        """The week: the week's patients start Monday 00:00 to Sunday 24:00 and the lead-in week's in the 7 days before; weekday
        and hour agree with start; clinics see no one at the weekend. On the calendar clock, the ER census, the KPI at
        mid-week and the end card's heat strips equal a recount done here in Python from absolute times."""
        W, names = 7 * 1440, DATA['week']['names']
        for it in DATA['items']:
            lo, hi = (-W, 0) if it['lead'] else (0, W)
            self.assertTrue(lo <= it['start'] < hi, it['id'])
            self.assertEqual(it['a']['weekday'], names[int(it['start'] // 1440) % 7], it['id'])
            self.assertEqual(it['a']['hour'], int(it['start'] % 1440 // 60), it['id'])
            if it['a']['channel'] == 'Clinic appointment': self.assertLess(it['start'] % W, 5 * 1440, it['id'])
        ER = {'door', 'wait', 'treat', 'tests', 'board'}
        def where(it, T):   # absolute wall time T -> zone, independent of the engine's segAt
            z = it['path'][0][0]
            for zz, t in it['path']:
                if t <= T - it['start']: z = zz   # the same arithmetic as the page, so a step exactly on the sample time agrees
            return z
        Tm = 3 * 1440 + 14 * 60 + 30          # Thursday 14:30
        er_mid = sum(where(it, Tm) in ER for it in DATA['items'])
        arr = [[0] * 24 for _ in range(7)]; crowd = [[0] * 24 for _ in range(7)]
        for it in DATA['items']:
            for z, t in it['path']:
                T = it['start'] + t
                if z == 'door' and 0 <= T < W: arr[int(T // 1440)][int(T % 1440 // 60)] += 1
            for dd in range(7):
                for h in range(24):
                    T = dd * 1440 + h * 60 + 30
                    if T >= it['start'] and where(it, T) in ER: crowd[dd][h] += 1
        out = self._node(r"""const all = d.items, wapi = {...api, items: all.filter(i => c.inMode(i, 'wall')), tOf: (it, T) => T - it.start, state: {clockMode: 'wall'}};
          const g = TriageJourneys.weekGrids(wapi.items), k = c.kpis(wapi, %d);
          console.log(JSON.stringify({n: wapi.items.length, er: k[0].v, label: k[0].label, arr: g.arr, crowd: g.crowd, beats: c.wall.beats.map(b => b.text)}));""" % Tm)
        self.assertEqual(out['n'], len(DATA['items']))
        self.assertEqual(out['er'], er_mid)
        self.assertEqual(out['label'], 'in the ER now')
        self.assertEqual(out['arr'], arr)
        self.assertEqual(out['crowd'], crowd)
        # the computed caption names the average day's busiest ER hour
        avg = [sum(crowd[dd][h] for dd in range(7)) for h in range(24)]
        self.assertIn('%02d:00' % avg.index(max(avg)), out['beats'][2])

class Objects(unittest.TestCase):
    """The config is objects (rows/objects.csv), through the suite's gate and the kernel, or the build writes nothing."""

    def _rows(self, d, edit=None, intake=None):
        import shutil
        for f in os.listdir(os.path.join(HERE, 'rows')): shutil.copy(os.path.join(HERE, 'rows', f), d)
        if edit:
            p = os.path.join(d, 'objects.csv'); s = open(p, encoding='utf-8').read()
            open(p, 'w', encoding='utf-8').write(edit(s))
        for name, text in (intake or {}).items():
            with open(os.path.join(d, name), 'a', encoding='utf-8') as f: f.write(text)

    def _build(self, d):
        out = os.path.join(d, 'out.html')
        r = subprocess.run([sys.executable, os.path.join(HERE, 'build_journeys.py')], capture_output=True, text=True, env={**os.environ, 'JOURNEYS_ROWS': d, 'JOURNEYS_OUT': out})
        return r, out

    def test_receipt_all_admitted(self):
        """Every object admitted by the gate and the kernel, none held, read back equal; every relationship names its backward reading."""
        objs, bad = BJ.admit()
        self.assertEqual(bad, [])
        rc = objs['receipt']
        self.assertRegex(rc['dictionary'], r'^\d+ admitted, 0 held$'); self.assertRegex(rc['objects'], r'^\d+ admitted, 0 held$')
        self.assertEqual(rc['readback'], 'equal')
        O = BJ.objects_of()
        rels = [e for e in O.order if e.startswith('rel:')]
        self.assertTrue(rels and all(O.one(e, 'inverse') for e in rels), [e for e in rels if not O.one(e, 'inverse')])
        self.assertTrue(all(O.one(k, 'isa') for k in O.order if k.startswith('kind:') and k[5:] not in ('kind', 'term', 'rel', 'spinoff', 'recipe', 'pack', 'mappart', 'recordpart', 'encpart', 'storypart')))

    def test_bad_row_writes_nothing(self):
        """A row whose attribute has no dictionary entry, or that points at an object that does not exist, stops the build: nothing is written."""
        drop = lambda pre: (lambda s: '\n'.join(l for l in s.split('\n') if not l.startswith(pre)))
        for name, edit in (('no term', lambda s: s + 'zone:door,colour_hint,red,\n'), ('dangling', lambda s: s.replace('zone:wait,in,band:er,', 'zone:wait,in,band:nowhere,')),
                           ('a zone the paths visit is gone', drop('zone:tests,')), ('a way in with no value object', drop('cat:channel/clinic,')),
                           ('an acuity with no value object', drop('cat:esi/5,')),
                           ('a zone in a zone where a band goes (Codex BEAST B157-04)', lambda s: s.replace('zone:home,in,band:community', 'zone:home,in,zone:amb'))):
            with tempfile.TemporaryDirectory() as d:
                self._rows(d, edit)
                r, out = self._build(d)
                self.assertEqual(r.returncode, 1, name); self.assertIn('nothing was written', r.stdout, name)
                self.assertFalse(os.path.exists(out), name)

    def test_config_is_read_from_the_objects(self):
        """Change one zone's label and one way in's colour in the rows: the built config says the new words and colour. And
        triage.js holds none of the old config literals."""
        src = open(os.path.join(HERE, 'triage.js'), encoding='utf-8').read()
        for lit in ('Waiting room', 'Door and triage', '#3a8fd6', '#1f9d55', 'Compare the ways in', 'Early step-downs came back', 'Admissions board, then go up', 'Lower care and elsewhere'):
            self.assertNotIn(lit, src, lit)
        with tempfile.TemporaryDirectory() as d:
            self._rows(d, lambda s: s.replace('zone:wait,label,Waiting room,', 'zone:wait,label,Waiting area,').replace('cat:channel/walk-in,color,#3a8fd6,', 'cat:channel/walk-in,color,#123456,'))
            r, out = self._build(d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            objs, _ = BJ.admit(d)
            pre = os.path.join(d, 'pre.js'); open(pre, 'w', encoding='utf-8').write(BJ.objects_js(objs))
            js = r"""global.window = global; require(process.argv[2]); require(process.argv[1] + '/dotflow.js'); require(process.argv[1] + '/triage.js');
              const c = TriageJourneys.config(require(process.argv[1] + '/journeys.json'));
              console.log(JSON.stringify({wait: c.zones.find(z => z.id === 'wait').label, walk: c.zoneRing.cats.find(x => x.v === 'Walk-in').col}));"""
            got = json.loads(subprocess.run(['node', '-e', js, HERE, pre], check=True, capture_output=True, text=True).stdout)
            self.assertEqual(got, {'wait': 'Waiting area', 'walk': '#123456'})

    def test_healthcare_intake(self):
        """The healthcare semantic layer's rows drop in beside objects.csv: a field row through the fields spin-off and tall rows
        as they are, both through the same gate (a field in a layer that does not exist is refused)."""
        good = {'healthcare-fields.csv': 'a1c,HbA1c,Glycated haemoglobin (a biomarker gathered for some patients),care,decimal,measure,,%,,,1,synthetic\n',
                'healthcare-objects.csv': 'field:retro_elig,label,Retroactive eligibility period,\nfield:retro_elig,in_layer,layer:fin,\nfield:retro_elig,flag,1,\n'}
        with tempfile.TemporaryDirectory() as d:
            self._rows(d, intake=good)
            objs, bad = BJ.admit(d)
            self.assertEqual(bad, [])
            ents = {r[0] for r in objs['rows']}
            self.assertIn('field:a1c', ents); self.assertIn('field:retro_elig', ents)
            self.assertIn(['field:a1c', 'rare', '1', 'ia'], objs['rows'])   # taken in through the recipe: inherited
        with tempfile.TemporaryDirectory() as d:
            self._rows(d, intake={'healthcare-fields.csv': 'egfr,eGFR,Kidney function,renal,decimal,measure,,,,,1,synthetic\n'})
            objs, bad = BJ.admit(d)
            self.assertIsNone(objs); self.assertTrue(any('layer:renal' in b for b in bad), bad)

    def test_no_restricted_field_in_the_intake(self):
        """PHQ-9, HIV viral load, CD4 and BRCA are restricted in the Cedar Valley layer: the intake never carries them, and the check fails a hand edit that adds one."""
        import from_layer as FL
        self.assertEqual(FL.check(), [])
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'h.csv')
            with open(p, 'w', encoding='utf-8') as f:
                f.write(','.join(FL.COLS) + '\nhiv_viral_load,HIV viral load,x,care,decimal,measure,,,,,1,x\n')
            self.assertTrue(FL.check(p))
            for name in ('PHQ9_score', 'BRCA_result', 'HIV_Viral_Load', 'CD4_count'):   # Antigravity AG2-09: letter case never hides one
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(','.join(FL.COLS) + '\n' + name + ',x,x,care,decimal,measure,,,,,1,x\n')
                self.assertTrue(FL.check(p), name)

    def test_studio_bundle_carries_its_objects(self):
        """Studio's embed.py takes bundle(): the config piece brings the admitted objects and objects.js with it, so the tab works on its own."""
        eng, cfg, data = BJ.bundle()
        with tempfile.TemporaryDirectory() as d:
            for n, t in (('e.js', eng), ('c.js', cfg)): open(os.path.join(d, n), 'w', encoding='utf-8').write(t)
            js = r"""global.window = global; require(process.argv[1] + '/e.js'); require(process.argv[1] + '/c.js');
              const c = TriageJourneys.config(require(process.argv[2])); console.log(JSON.stringify({z: c.zones.length, m: c.colorModes.length, rc: SUITE_OBJ.receipt.readback}));"""
            got = json.loads(subprocess.run(['node', '-e', js, d, os.path.join(HERE, 'journeys.json')], check=True, capture_output=True, text=True).stdout)
        self.assertEqual(got, {'z': 15, 'm': 8, 'rc': 'equal'})

    def test_suite_dataset(self):
        """to_suite.py: the suite's committed journeys files are what it writes now (labelled synthetic), its day-30 outcome
        agrees with triage.js's endOf for every patient, and every step's allowed adds up to the patient's allowed by day 30
        less what accrued at home (nothing does)."""
        import csv, io, contextlib, shutil
        import to_suite as TS
        S = os.path.join(HERE, '..', 'suite')
        names = [os.path.join(S, 'data', 'journeys-steps.csv'), os.path.join(S, 'rows', 'datasets-journeys.csv'), os.path.join(S, 'rows', 'fields-journeys.csv')]
        before = [open(n, 'rb').read() for n in names]
        with contextlib.redirect_stdout(io.StringIO()): TS.main()
        self.assertEqual([open(n, 'rb').read() for n in names], before)
        ds = list(csv.DictReader(open(names[1], encoding='utf-8')))[0]
        self.assertEqual(ds['kind'], 'synthetic'); self.assertIn('SYNTHETIC', ds['blurb'])
        self.assertTrue(all(f['synthetic'] == '1' for f in csv.DictReader(open(names[2], encoding='utf-8'))))
        rows = list(csv.DictReader(open(names[0], encoding='utf-8')))
        tot = {}
        d2p = {}
        for r in rows:
            tot[r['patient']] = tot.get(r['patient'], 0) + float(r['allowed'])
            if r['door_to_provider'] != '':
                self.assertEqual(r['stage'], 'Door and triage', r['patient'])
                self.assertNotIn(r['patient'], d2p, r['patient'])
                d2p[r['patient']] = float(r['door_to_provider'])
        for it in DATA['items']:
            if not it['lead']: self.assertAlmostEqual(tot.get(it['id'], 0), it['a']['allowed_total'], delta=1.5, msg=it['id'])
        want_d2p = {it['id']: float(it['a']['door_to_provider']) for it in DATA['items'] if not it['lead'] and it['a']['door_to_provider'] is not None}
        self.assertEqual(d2p, want_d2p)
        out = self._node_end()
        self.assertEqual(out, {it['id']: TS.end_of(it) for it in DATA['items'] if not it['lead']})

    def _node_end(self):
        js = r"""global.window = global; require(process.argv[2]); require(process.argv[1] + '/dotflow.js'); require(process.argv[1] + '/triage.js');
          const d = require(process.argv[1] + '/journeys.json'); console.log(JSON.stringify(Object.fromEntries(d.items.filter(i => !i.lead).map(i => [i.id, TriageJourneys.endOf(i)]))));"""
        return json.loads(subprocess.run(['node', '-e', js, HERE, prelude()], check=True, capture_output=True, text=True).stdout)

if __name__ == '__main__':
    unittest.main()
