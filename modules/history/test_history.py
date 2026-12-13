# SPDX-License-Identifier: Apache-2.0
"""Tests for modules/history: the screen, append-only corrections, cross-family checks, speed beside rigor."""
import csv, json, os, re, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import history as h  # noqa: E402


def rows_copy():
    d = tempfile.mkdtemp()
    for f in os.listdir(h.ROWS):
        shutil.copy(os.path.join(h.ROWS, f), d)
    return d


class Screen(unittest.TestCase):
    def test_holds_what_must_not_go_public(self):
        self.assertIn('S1', h.screen(['employment history notes']))
        self.assertIn('S2', h.screen(['What the cold audit found']))
        self.assertIn('S5', h.screen([bytes.fromhex('6e656d70').decode() + ' revisited']))
        self.assertEqual(h.screen(['Agent contribution']), [])
        self.assertEqual(h.screen(['Universal Curation System and curation debt', 'medical claims feed']), [])

    def test_hex_rows_keep_private_names_out_of_the_repo(self):
        for root, _dirs, files in os.walk(HERE):
            for f in files:
                if f.endswith(('.csv', '.md', '.html', '.py')):
                    with open(os.path.join(root, f), encoding='utf-8') as fh:
                        text = fh.read().lower()
                    for word in (bytes.fromhex('6e656d70'), bytes.fromhex('6e6f6e6576696c'), bytes.fromhex('6c65617273666f6f6c')):
                        self.assertFalse(word.decode() in text, f)

    def test_held_items_carry_no_text(self):
        items = h.fold(h.rd('log'))
        held = [k for k, d in items.items() if d.get('state') == 'held']
        self.assertTrue(held)
        for k in held:
            self.assertEqual(set(items[k]['_hist']) - {'state', 'held_by'}, set(), k)

    def test_every_public_value_passes_the_screen(self):
        rules = h.rd('screen')
        for name in ('log', 'families', 'links', 'guide', 'refs', 'asks'):
            for r in h.rd(name):
                self.assertEqual(h.screen(list(r.values()), rules), [], (name, r))
        for r in h.rd('prs'):
            self.assertEqual(h.screen([r['title']], rules), [], r['pr'])


class Rules(unittest.TestCase):
    def setUp(self):
        self.d = rows_copy()

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_repo_rows_pass_every_check(self):
        self.assertEqual(h.run_checks(), [])

    def test_check_needs_another_family(self):
        with self.assertRaises(h.Refused):
            h.add_check('reg:KI-001', 'chatgpt/codex', 'openai', 'ok', 'same family', rows=self.d)
        h.add_check('reg:KI-001', 'gemini/antigravity', 'google', 'ok', 'matches Habitat post', rows=self.d)
        self.assertEqual(h.fold(h.rd('log', self.d))['reg:KI-001']['state'], 'checked')
        h.add_check('reg:KI-001', 'claude/history', 'anthropic', 'ok', 'matches', rows=self.d)
        self.assertEqual(h.fold(h.rd('log', self.d))['reg:KI-001']['state'], 'approved')
        self.assertEqual(h.run_checks(self.d), [])

    def test_a_differing_check_disputes_and_stays_visible(self):
        h.add_check('reg:KI-002', 'gemini/antigravity', 'google', 'differs', 'source says Oct 19', rows=self.d)
        d = h.fold(h.rd('log', self.d))['reg:KI-002']
        self.assertEqual(d['state'], 'disputed')
        self.assertEqual(d['title'], 'Separate the authoritative meaning from execution')

    def test_hand_promoted_state_is_caught(self):
        h.append([{'at': h.now(), 'by': 'chatgpt/astra', 'item': 'reg:KI-003', 'attr': 'state', 'value': 'approved'}],
                 self.d)
        self.assertIn('H5', [c for c, _ in h.run_checks(self.d)])

    def test_correction_appends_and_keeps_the_old_reading(self):
        before = len(h.rd('log', self.d))
        old = h.fold(h.rd('log', self.d))['reg:KI-003']['date']
        h.correct('reg:KI-003', 'a person', 'Habitat 12', '2026-10-17', 'raised a day earlier', 'trigger',
                  rows=self.d, attr='date', to='2026-10-17')
        log = h.rd('log', self.d)
        self.assertEqual(len(log), before + 2)
        d = h.fold(log)['reg:KI-003']
        self.assertEqual(d['date'], '2026-10-17')
        self.assertEqual([v for _, _, v in d['_hist']['date']], [old, '2026-10-17'])
        row = [i for i in h.idea_rows(h.fold(log)) if i['item'] == 'reg:KI-003'][0]
        self.assertIn(f"date was '{old}'", row['corrected'])
        self.assertEqual(h.run_checks(self.d), [])

    def test_correction_refuses_screened_text_and_bad_kinds(self):
        with self.assertRaises(h.Refused):
            h.correct('reg:KI-003', 'will', 'cold audit notes', '2026-12-12', 'x', 'origin', rows=self.d)
        with self.assertRaises(h.Refused):
            h.correct('reg:KI-003', 'will', 'Habitat 12', '2026-10-17', 'x', 'everything', rows=self.d)
        with self.assertRaises(h.Refused):
            h.correct('reg:EX-191', 'will', 'Habitat 12', '2026-10-17', 'x', 'origin', rows=self.d)

    def test_append_only_catches_an_edit(self):
        base = h.rd('log', self.d)
        log = list(base)
        log[5] = dict(log[5], value='rewritten')
        h.wr(os.path.join(self.d, 'log.csv'), h.LOG_HEAD, log)
        self.assertIn('H1', [c for c, _ in h.run_checks(self.d, base_log=base)])
        h.wr(os.path.join(self.d, 'log.csv'), h.LOG_HEAD, base[:-3])
        self.assertIn('H1', [c for c, _ in h.run_checks(self.d, base_log=base)])

    def test_screened_text_slipped_into_the_log_is_caught(self):
        h.append([{'at': h.now(), 'by': 'x', 'item': 'reg:KI-004', 'attr': 'result', 'value': 'see the hiring notes'}],
                 self.d)
        self.assertIn('H2', [c for c, _ in h.run_checks(self.d)])

    def test_dangling_link_is_caught(self):
        with open(os.path.join(self.d, 'links.csv'), 'a', newline='', encoding='utf-8') as f:
            csv.writer(f, lineterminator='\n').writerow(['KI-001', 'KI-999', 'Related', 'nothing'])
        self.assertIn('H6', [c for c, _ in h.run_checks(self.d)])


class Views(unittest.TestCase):
    def test_speed_always_sits_beside_rigor(self):
        for a in h.action_rows():
            self.assertTrue(a['rigor'], a['thread'])
            if a['hours_to_first_pr'] != '':
                self.assertGreaterEqual(a['hours_to_first_pr'], 0)

    def test_cited_reads_counts_from_a_pr_body(self):
        self.assertEqual(h.cited('112 tests and 75/75 deliberate breaks caught; 1,240 checks'), (1240, 75, 75))
        self.assertEqual(h.cited('nothing here'), (0, 0, 0))

    def test_public_rows_say_what_not_who(self):
        names = h.rd('names')
        for i in h.idea_rows(h.fold(h.rd('log'))):
            self.assertEqual(h.named([i['title'], i['trigger'], i['result']], names), [], i['item'])
            self.assertNotIn('origin', i)
        self.assertEqual(h.named(['Will asked for it'], names), ['N1'])
        self.assertEqual(h.named(['Hearth home speaks', 'tests ran'], names), [])
        self.assertTrue(any(r['attr'] == 'withheld' for r in h.rd('log')))

    def test_who_came_twice_rules_match_their_rows(self):
        by = {}
        for v in h.rd('visits'):
            by.setdefault(v['guest'], []).append(v['visit'])
        want = {'R1': ['Ada', 'Bo'], 'R2': ['Ada', 'Bo', 'Cy', 'Dee'], 'R3': ['Ada', 'Dee'], 'R4': ['Ada', 'Cy', 'Dee']}
        for r in h.rd('rules'):
            n = lambda g: len(by[g]) if r['count'] == 'visits' else len({s[:10] for s in by[g]})
            got = sorted(g for g in by if (n(g) == int(r['n']) if r['op'] == 'exactly' else n(g) >= int(r['n'])))
            self.assertEqual(got, want[r['rule']], r['label'])
        two = [r for r in h.rd('rules') if r['rule'] in ('R1', 'R3')]
        self.assertEqual(len(two), 2)  # same total (2), different people: the whole point

    def test_build_writes_views_with_the_data_inlined(self):
        out = tempfile.mkdtemp()
        try:
            h.build(views=out)
            with open(os.path.join(out, 'history.html'), encoding='utf-8') as fh:
                page = fh.read()
            self.assertNotIn('/*DATA*/null', page)
            data = json.loads(re.search(r'const D=(\{.*?\});\n', page, re.S).group(1).replace('<\\/', '</'))
            self.assertEqual(len(data['ideas']), len(h.idea_rows(h.fold(h.rd('log')))))
            self.assertTrue(all(a['rigor'] for a in data['actions']))
        finally:
            shutil.rmtree(out)



class RecoverTest(unittest.TestCase):
    def test_every_net_counts_from_its_rows(self):
        vs = h.recover_rows()
        self.assertEqual(len(vs), 7)
        counted = [v for v in vs if v['n'] != '']
        self.assertTrue(all(isinstance(v['n'], int) and v['n'] > 0 for v in counted))
        self.assertTrue(any('revert pull requests' in v['evidence'] for v in vs))
        self.assertFalse(h.screen([' '.join(v['net'] + v['undoes'] + v['evidence'] for v in vs)], h.rd('screen')))

if __name__ == '__main__':
    unittest.main(verbosity=1)
