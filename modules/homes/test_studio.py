"""Tests for the homes-and-agents view's rows (python -m pytest test_studio.py, or python test_studio.py)."""
import copy, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio as S


class Homes(unittest.TestCase):
    def setUp(self):
        self.c, self.s = S.load()

    def test_shipped_rows_pass(self):
        errs, _ = S.checks(self.c, self.s)
        self.assertEqual(errs, [])

    def test_routes_match_pr194_grid(self):
        g = S.route_grid(self.c, self.s)
        self.assertEqual(len(g), 28)
        self.assertEqual(sum(x['route'] == 'native' for x in g), 5)
        self.assertEqual(sum(x['route'] in ('hearth', 'cloud', 'candidate') for x in g), 16)
        self.assertEqual(sum(x['route'] == 'gap' for x in g), 7)
        self.assertTrue(all(x['route'] == 'gap' for x in g if x['profile'] == 'small-cpu' and x['state'] == 'open'))

    def test_hearth_interprets_where_hearth_speaks(self):
        g = {(x['home'], x['profile']): x['route'] for x in S.route_grid(self.c, self.s)}
        self.assertEqual(g[('mend', 'big')], 'hearth')
        self.assertEqual(g[('kite', 'gpu-desktop')], 'hearth')
        self.assertEqual(g[('lantern', 'one-cloud')], 'cloud')

    def test_route_order_is_a_row(self):
        s = copy.deepcopy(self.s)
        for r in s['routes']:
            if r['route'] == 'cloud': r['order'] = '0'
        g = {(x['home'], x['profile']): x['route'] for x in S.route_grid(self.c, s)}
        self.assertEqual(g[('hearth', 'one-cloud')], 'cloud')

    def test_editing_a_sealed_forecast_is_caught(self):
        p = os.path.join(S.ROWS, 'futures.csv'); orig = open(p, 'rb').read()
        try:
            open(p, 'wb').write(orig.replace(b',0.40\n', b',0.41\n', 1))
            errs, _ = S.checks(*S.load())
            self.assertTrue(any(e.startswith('S1') for e in errs))
        finally:
            open(p, 'wb').write(orig)

    def test_branches_must_add_to_one(self):
        s = copy.deepcopy(self.s); s['futures'][1]['p'] = '0.9'
        self.assertTrue(any(e.startswith('S2') for e in S.checks(self.c, s)[0]))

    def test_outcome_must_follow_its_seal_and_be_a_branch(self):
        s = copy.deepcopy(self.s)
        s['outcomes'] = [{'forecast': 'my:q1', 'outcome': 'my:q1/ring', 'observed_at': '2026-12-11T17:00:00Z', 'by': 'x', 'evidence': '', 'note': ''}]
        self.assertTrue(any(e.startswith('S5') for e in S.checks(self.c, s)[0]))
        s['outcomes'][0].update(observed_at='2026-12-12T00:00:00Z', outcome='my:q2/game')
        self.assertTrue(any(e.startswith('S4') for e in S.checks(self.c, s)[0]))

    def test_score_is_summed_squared_error(self):
        s = copy.deepcopy(self.s)
        s['outcomes'] = [{'forecast': 'my:q3', 'outcome': 'my:q3/2', 'observed_at': '2026-12-14T00:00:00Z', 'by': 'x', 'evidence': '', 'note': ''}]
        self.assertAlmostEqual(S.score(s)['my:q3']['error'], 0.2 ** 2 + 0.35 ** 2 + 0.55 ** 2, places=4)
        s['outcomes'][0]['outcome'] = 'unknown'
        self.assertEqual(S.score(s), {})

    def test_kit_rule_needs_its_tools(self):
        s = copy.deepcopy(self.s)
        for r in s['kit']:
            if r['row'] == 'rule': r['tools'] += '|hv-nope'
        self.assertTrue(any(e.startswith('S7') for e in S.checks(self.c, s)[0]))

    def test_every_home_has_a_colour(self):
        c = copy.deepcopy(self.c); c['palette'] = [p for p in c['palette'] if p['community'] != 'mend']
        self.assertTrue(any('mend' in e for e in S.checks(c, self.s)[0]))

    def test_atlas_seal_and_branches_are_checked(self):
        real = S.atlas_sealed
        try:
            S.atlas_sealed = lambda name: False
            self.assertTrue(any(e.startswith("S9 Antigravity's sealed") for e in S.checks(self.c, self.s)[0]))
        finally:
            S.atlas_sealed = real
        s = copy.deepcopy(self.s); s['atlas']['build_forecasts'][0]['probability'] = '0.99'
        self.assertTrue(any(e.startswith('S9 the branches') for e in S.checks(self.c, s)[0]))

    def test_bridges_and_emblems_name_real_homes(self):
        s = copy.deepcopy(self.s); s['atlas']['bridges'][0]['to_home'] = 'atlantis'
        self.assertTrue(any(e.startswith('S10 bridge') for e in S.checks(self.c, s)[0]))
        s = copy.deepcopy(self.s); s['emblems'] = [e for e in s['emblems'] if e['home'] != 'kite']
        self.assertTrue(any('kite has no emblem' in e for e in S.checks(self.c, s)[0]))

    def test_homes_json_is_current(self):
        import json
        d = json.load(open(os.path.join(S.HERE, 'homes.json'), encoding='utf-8'))
        self.assertEqual(d, json.loads(json.dumps(S.data(self.c, self.s), ensure_ascii=False)))


if __name__ == '__main__':
    unittest.main()
