# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain


class Terrain(unittest.TestCase):
    def test_brief_led_walks_log_where_they_looked(self):
        real = terrain.rd
        rows = {'briefs': [{'tree': 'groovy'}], 'looks': [{'node': 'nowhere'}]}
        terrain.rd = lambda name: rows.get(name, real(name))
        try:
            found = terrain.checks()
        finally:
            terrain.rd = real
        walked = {w['node'] for w in real('walks')}
        groovy = {r['id'] for r in real('nodes') if r['tree'] == 'groovy' and r['id'] in walked}
        self.assertEqual({n for c, n, _ in found if c == 'T6'}, groovy)   # a brief-led tree with no looks rows is flagged
        self.assertIn(('T7', 'nowhere', 'unknown node'), found)           # a look that hangs off nothing is refused

    def test_checks_clear(self):
        self.assertEqual([c for c in terrain.checks() if c[0] in ('T2', 'T4', 'T7')], [])

    def test_every_walk_names_a_node_and_a_seal_covering_it(self):
        order = [r['id'] for r in terrain.rd('nodes')]
        for w in terrain.rd('walks'):
            self.assertIn(w['node'], order)
            self.assertLess(order.index(w['node']), int(w['seal_rows']))

    def test_moves_and_personas_are_known(self):
        moves = {m['move'] for m in terrain.rd('moves')}
        people = {p['persona'] for p in terrain.rd('personas')} | {''}
        for r in terrain.rd('nodes'):
            if r['tree'] != 'meta':
                self.assertIn(r['move'], moves, r['id'])
                self.assertIn(r['persona'], people, r['id'])

    def test_children_over_p_one_are_flagged(self):
        kids = {}
        for r in terrain.rd('nodes'):
            if r['parent']:
                kids[r['parent']] = kids.get(r['parent'], 0) + float(r['p'])
        flagged = {n for c, n, _ in terrain.checks() if c == 'T5'}
        self.assertEqual(flagged, {k for k, v in kids.items() if v > 1.0001})

    def test_tampering_breaks_a_seal(self):
        path = os.path.join(terrain.ROWS, 'nodes.csv')
        orig = open(path, encoding='utf-8').read()
        try:
            open(path, 'w', encoding='utf-8').write(orig.replace('p,ask', 'p,ask', 1).replace('0.12', '0.13', 1))
            self.assertLess(terrain.sealed_rows(), len(terrain.rd('nodes')))
        finally:
            open(path, 'w', encoding='utf-8').write(orig)

    def test_view_draws_every_node(self):
        html = terrain.draw(terrain.rd('nodes'), terrain.rd('finds'), {w['node'] for w in terrain.rd('walks')})
        self.assertEqual(html.count('class="node"'), len(terrain.rd('nodes')))


if __name__ == '__main__':
    unittest.main()
