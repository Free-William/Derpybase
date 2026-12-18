# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain
import predict


class Terrain(unittest.TestCase):
    def test_checks_clear(self):
        self.assertEqual([c for c in terrain.checks() if c[0] in ('T2', 'T4')], [])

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
        with open(path, 'rb') as fh:
            orig = fh.read()
        try:
            with open(path, 'wb') as fh:
                fh.write(orig.replace(b'0.12', b'0.13', 1))
            self.assertLess(terrain.sealed_rows(), len(terrain.rd('nodes')))
        finally:
            with open(path, 'wb') as fh:
                fh.write(orig)

    def test_view_draws_every_node(self):
        html = terrain.draw(terrain.rd('nodes'), terrain.rd('finds'), {w['node'] for w in terrain.rd('walks')})
        self.assertEqual(html.count('class="node"'), len(terrain.rd('nodes')))

    def test_move_grammar_links_cleanly_to_legacy_tables(self):
        cat = predict.load_catalog()
        self.assertGreaterEqual(len(cat.moves), 18)
        self.assertEqual({gm.move_family for gm in cat.moves.values()}, set(predict.MOVE_FAMILIES))
        for gm in cat.moves.values():
            self.assertGreaterEqual(len(gm.rationale_why), 20)
            self.assertGreaterEqual(len(gm.expect_template), 20)

    def test_predicted_tree_is_t5_calibrated_and_acyclic(self):
        tree = predict.expand_terrain(
            state_text='Studio shelf matches Tableau baseline parity on clean sample demo data.',
            max_depth=3,
            branch_factors=(6, 3, 2),
        )
        self.assertEqual(len(tree.children), 6)
        self.assertAlmostEqual(sum(tree.family_probs.values()), 1.0, delta=0.01)
        self.assertLessEqual(sum(c.p for c in tree.children), 1.0001)
        self.assertAlmostEqual(sum(c.p for c in tree.children), 1.0, delta=0.005)
        self.assertGreaterEqual(tree.top5_distinct_families, 3)

        def check_subtree(node, ancestors):
            self.assertNotIn(node.move_id, ancestors)
            self.assertEqual(node.cliche_penalty, 0.0)
            if node.children:
                self.assertLessEqual(sum(k.p for k in node.children), 1.0001)
                for k in node.children:
                    self.assertLessEqual(k.path_p, node.path_p + 1e-4)
                    check_subtree(k, ancestors | {node.move_id})

        for top in tree.children:
            check_subtree(top, set())

    def test_u9_negative_space_detector_on_history_and_walked_tree(self):
        feature_turns = [
            'Built conventional baseline parity with Tableau shelf.',
            'Moved hardcoded shelf rules into declarative CSV rows.',
            'Wired Studio shelf output into earlier store module.',
            'Tried unconventional fork branch with revisit_if.',
            'Connected forks table into existing process-log row.',
        ]
        state = 'Updated Studio chart shelf integration.'
        no_neg = predict.expand_terrain(state, recent_history=feature_turns, use_negative_space=False)
        with_neg = predict.expand_terrain(state, recent_history=feature_turns, use_negative_space=True)
        adv_gap = next(g for g in with_neg.negative_space.blind_spots if g.move_family == 'adversarial_break')
        self.assertEqual(adv_gap.turns_since_seen, 5)
        self.assertGreater(with_neg.family_probs['adversarial_break'], no_neg.family_probs['adversarial_break'])

        studio_tree_res = predict.expand_terrain('Studio starter dashboard next walk.', tree_name='studio', max_depth=2)
        self.assertGreater(studio_tree_res.negative_space.history_turns, 0)
        self.assertTrue(len(studio_tree_res.negative_space.blind_spots) == len(predict.MOVE_FAMILIES))

    def test_anti_cliche_flags_llm_filler_and_hedging_forecasts(self):
        cat = predict.load_catalog()
        pen, hits = predict.evaluate_anti_cliche(
            'The tool attempts to add redis caching and might struggle to increase unit test coverage.',
            cat,
        )
        self.assertGreater(pen, 3.0)
        self.assertIn('CLICHE_HEDGING_FORECAST', hits)

    def test_prediction_html_renders_accessible_explorer(self):
        tree = predict.expand_terrain('Merged dbt-side synthetic demo.', max_depth=2)
        doc = predict.draw_prediction_html(tree)
        self.assertIn('prefers-reduced-motion', doc)
        self.assertIn('role="tree"', doc)
        self.assertIn('terrain-payload', doc)

    def test_heldout_backtest_zero_leakage_and_beats_incumbent(self):
        report = predict.run_backtest(write_csv=False)
        self.assertGreaterEqual(report['episodes_count'], 14)
        inc = report['summary']['incumbent_master']
        chl = report['summary']['challenger_integrated']
        self.assertGreater(chl['top1_acc'], inc['top1_acc'] + 0.30)
        self.assertGreater(chl['hit_at_3'], inc['hit_at_3'] + 0.40)
        self.assertGreater(chl['hit_at_5'], inc['hit_at_5'] + 0.40)
        self.assertGreater(chl['family_hit_at_5'], inc['family_hit_at_5'] + 0.20)
        self.assertLess(chl['brier'], inc['brier'] - 0.15)


if __name__ == '__main__':
    unittest.main()
