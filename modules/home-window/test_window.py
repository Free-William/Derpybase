#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Derpy Home's rows: every check passes on the real rows, and each check refuses one known-bad row."""
import copy, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

D = build.load()


def bad(fn):
    d = copy.deepcopy(D)
    fn(d)
    return {c for c, _ in build.check(d)}


class Rows(unittest.TestCase):
    def test_real_rows_pass(self):
        self.assertEqual(build.check(D), [])

    def test_generated_file_is_current(self):
        with open(build.OUT, encoding='utf-8') as f:
            self.assertEqual(f.read(), build.render(D), 'run python modules/home-window/build.py')

    def test_carnival_page_is_really_read(self):
        parts = [m['thing'] for m in D['members'] if m['page'] == 'mind-palace']
        self.assertGreaterEqual(len(parts), 27)
        self.assertTrue({'forks', 'switchboard', 'door', 'deadends'} <= set(parts))

    def test_gate_is_the_tasks_gate(self):
        self.assertEqual(build.bundle(D)['moves'], build.read(os.path.join(build.ROOT, build.REPO['moves'])))

    def test_backstage_is_real_rows(self):
        ev, counts = build.backstage(D)
        self.assertEqual(counts['rule'], len(D['changes']))
        self.assertTrue(all(e['src'] in build.REPO.values() for e in ev))

    # one known-bad row per check
    def test_C01_part_without_a_ride(self):
        self.assertIn('C01', bad(lambda d: d.update(rides=[r for r in d['rides'] if r['part'] != 'forks'])))
        self.assertIn('C01', bad(lambda d: d.update(rides=[r for r in d['rides'] if r['part'] != 'section:green-statement'])))

    def test_C02_promise_without_a_place(self):
        self.assertIn('C02', bad(lambda d: d.update(promises=[p for p in d['promises'] if p['promise'] != 'W3'])))

    def test_C03_ride_living_nowhere(self):
        def f(d): d['rides'][0]['lives'] = 'tab:nowhere'
        self.assertIn('C03', bad(f))
        def g(d): d['rides'][2]['command'] = 'python modules/nope/nope.py'
        self.assertIn('C03', bad(g))

    def test_C04_starting_big(self):
        def f(d):
            for t in d['tabs']:
                t['opens_at'] = 'tent'
        self.assertIn('C04', bad(f))
        def g(d): d['growth'][2]['lots'] = '4'
        self.assertIn('C04', bad(g))

    def test_C05_door_without_asking(self):
        def f(d): next(v for v in d['verbs'] if v['verb'] == 'door')['tier'] = 'do'
        self.assertIn('C05', bad(f))
        def g(d): d['verbs'] = [v for v in d['verbs'] if 'ride' not in v['applies_to'].split()][:]
        self.assertIn('C05', bad(g))

    def test_C06_work_in_a_lane_that_does_not_exist(self):
        def f(d): d['work'][0]['status'] = 'flying'
        self.assertIn('C06', bad(f))
        def g(d): d['work'][1]['owner'] = 'ghost'
        self.assertIn('C06', bad(g))

    def test_C07_invented_row_not_saying_so(self):
        def f(d): d['usage'][5]['synthetic'] = ''
        self.assertIn('C07', bad(f))
        self.assertIn('C07', bad(lambda d: d.update(busters=[])))

    def test_C08_effect_the_feel_library_lacks(self):
        def f(d): d['cues'][0]['fx'] = 'explode'
        self.assertIn('C08', bad(f))
        def g(d):
            d['looks'][1].update({k: d['looks'][0][k] for k in ('stage', 'rail', 'menu', 'corners')})
        self.assertIn('C08', bad(g))

    def test_C09_unreadable_text(self):
        def f(d): d['looks'][1]['mute'] = '#c9c4b8'
        self.assertIn('C09', bad(f))


if __name__ == '__main__':
    unittest.main()
