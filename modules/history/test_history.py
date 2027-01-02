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
        self.assertIn('S1', h.screen(['salary bands by region']))
        self.assertIn('S2', h.screen(['What the cold audit found']))
        self.assertIn('S5', h.screen(['write to someone@example.org']))
        self.assertEqual(h.screen(['Agent contribution']), [])
        self.assertEqual(h.screen(['Universal Curation System and curation debt', 'medical claims feed']), [])

    def test_private_terms_come_from_outside_the_repo(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, 'private-screen.csv')
        with open(p, 'w', newline='', encoding='utf-8') as f:
            f.write('id,pattern,reason\nP1,\\bzzquux\\b,kept private\n')
        old = os.environ.get('DERPY_PRIVATE_SCREEN')
        os.environ['DERPY_PRIVATE_SCREEN'] = p
        try:
            self.assertIn('P1', h.screen(['the zzquux plan']))
        finally:
            if old is None:
                os.environ.pop('DERPY_PRIVATE_SCREEN')
            else:
                os.environ['DERPY_PRIVATE_SCREEN'] = old
        self.assertNotIn('P1', h.screen(['the zzquux plan']))

    def test_private_terms_never_appear_in_the_module(self):
        """Runs where DERPY_PRIVATE_SCREEN is set (a team box): no private term is written in these files."""
        priv = h.private_screen()
        if not priv:
            self.skipTest('DERPY_PRIVATE_SCREEN not set')
        rxs = [re.compile(r['pattern'], re.I) for r in priv]
        for root, _dirs, files in os.walk(HERE):
            for f in files:
                if f.endswith(('.csv', '.md', '.html', '.py')):
                    with open(os.path.join(root, f), encoding='utf-8') as fh:
                        text = fh.read()
                    self.assertFalse(any(rx.search(text) for rx in rxs), f)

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

    def test_an_edits_row_is_the_only_way_to_drop_or_reword(self):
        base = h.rd('log', self.d)
        gone, edit = base[0]['item'], (base[5]['item'], base[5]['attr'])
        log = [dict(r, value='neutral') if (r['item'], r['attr']) == edit else r for r in base if r['item'] != gone]
        h.wr(os.path.join(self.d, 'log.csv'), h.LOG_HEAD, log)
        h.wr(os.path.join(self.d, 'edits.csv'), ['item', 'attr', 'at'],
             [{'item': gone, 'attr': '*', 'at': 'x'}, {'item': edit[0], 'attr': edit[1], 'at': 'x'}])
        self.assertNotIn('H1', [c for c, _ in h.run_checks(self.d, base_log=base)])
        os.remove(os.path.join(self.d, 'edits.csv'))
        self.assertIn('H1', [c for c, _ in h.run_checks(self.d, base_log=base)])

    def test_screened_text_slipped_into_the_log_is_caught(self):
        h.append([{'at': h.now(), 'by': 'x', 'item': 'reg:KI-004', 'attr': 'result', 'value': 'see the salary table'}],
                 self.d)
        self.assertIn('H2', [c for c, _ in h.run_checks(self.d)])

    def test_dangling_link_is_caught(self):
        with open(os.path.join(self.d, 'links.csv'), 'a', newline='', encoding='utf-8') as f:
            csv.writer(f, lineterminator='\n').writerow(['KI-001', 'KI-999', 'Related', 'nothing'])
        self.assertIn('H6', [c for c, _ in h.run_checks(self.d)])


class Leaks(unittest.TestCase):
    """H9: leaks the C32 audit found, each planted again and caught."""
    def setUp(self):
        self.d = rows_copy()

    def tearDown(self):
        shutil.rmtree(self.d)

    def add(self, name, row):
        with open(os.path.join(self.d, name + '.csv'), 'a', newline='', encoding='utf-8') as f:
            csv.writer(f, lineterminator='\n').writerow(row)

    def h9(self):
        return [w for c, w in h.run_checks(self.d) if c == 'H9']

    def test_a_name_in_any_column_of_any_file_is_caught(self):
        self.add('refs', ['2026-12-01', 'KI-001', 'x', 'Claude', 'borrowed'])  # a column H8 never listed
        self.assertTrue(any('refs.csv' in w for w in self.h9()))

    def test_a_screened_branch_is_caught(self):
        rows = h.rd('prs', self.d)
        rows[0]['branch'] = 'fix-cold-audit-findings'
        h.wr(os.path.join(self.d, 'prs.csv'), h.PR_HEAD, rows)
        self.assertTrue(any('prs.csv' in w and 'S2' in w for w in self.h9()))

    def test_a_held_record_is_caught_wherever_it_appears(self):
        held = next(k.split(':', 1)[1] for k, d in h.fold(h.rd('log', self.d)).items() if d.get('state') == 'held')
        self.add('links', [held, 'KI-001', 'Related', 'a held record must not show up here'])
        self.assertTrue(any(held in w for w in self.h9()))

    def test_provenance_columns_are_the_only_exemptions(self):
        self.assertEqual({(r['file'], r['column']) for r in h.rd('public')} - {('names.csv', '*'), ('screen.csv', '*')},
                         {('log.csv', 'by'), ('sources.csv', 'proposer'), ('sources.csv', 'family')})

    def test_branches_lose_the_segments_that_say_who(self):
        self.assertEqual(h.clean_branch('claude/history'), 'history')
        self.assertEqual(h.clean_branch('box/codex-beast/c30-dates'), 'c30-dates')
        self.assertEqual(h.clean_branch('fix-cold-audit-findings'), '(held)')

    def test_origins_carry_no_by_field(self):
        self.assertTrue(all(set(o) == {'at', 'kind', 'ref', 'title'} for o in h.origin_rows()))

    def test_held_records_leave_register_tables(self):
        t = [{'from': 'KI-030', 'to': 'KI-031'}, {'from': 'KI-1', 'to': 'KI-2'}, {'rank': '1', 'records': 'KI-030, KI-5'},
             {'item': 'KI-030', 'idea': 'x'}]
        self.assertEqual(h.drop_held(t, {'reg:KI-030'}), [{'from': 'KI-1', 'to': 'KI-2'}, {'rank': '1', 'records': 'KI-5'}])

    def test_corrections_and_notes_refuse_names(self):
        with self.assertRaises(h.Refused):
            h.correct('reg:KI-001', 'x', 'Will', '2026-12-01', 'Claude proposed it', 'origin', rows=self.d)
        with self.assertRaises(h.Refused):
            h.add_check('reg:KI-001', 'x', 'google', 'ok', 'Gemini says fine', rows=self.d)
        with self.assertRaises(h.Refused):
            h.add_check('reg:KI-001', 'x', '  ', 'ok', 'fine', rows=self.d)

    def test_family_names_compare_without_case_or_spaces(self):
        with self.assertRaises(h.Refused):
            h.add_check('reg:KI-001', 'x', ' OpenAI ', 'ok', 'fine', rows=self.d)

    def test_exempt_columns_skip_only_tool_names(self):
        self.add('log', ['2026-12-21T00:00:00Z', 'Will', 'reg:KI-001', 'note', 'x'])  # a person in a provenance column
        self.assertTrue(any('log.csv' in w and 'N1' in w for w in self.h9()))

    def test_held_ids_are_caught_in_any_case(self):
        held = next(k.split(':', 1)[1] for k, d in h.fold(h.rd('log', self.d)).items() if d.get('state') == 'held')
        self.add('links', ['KI-001', 'KI-002', 'Related', 'see ' + held.lower() + 'b'])
        self.assertTrue(any(held in w for w in self.h9()))

    def test_headers_and_nested_json_are_scanned(self):
        rows = h.rd('example', self.d)
        h.wr(os.path.join(self.d, 'example.csv'), list(rows[0]) + ['Claude'], rows)
        self.assertTrue(any('header' in w for w in self.h9()))
        v = json.dumps({'by': 'x', 'family': 'google', 'verdict': 'ok', 'note': {'deep': ['the salary table']}})
        self.add('log', ['2026-12-21T00:00:00Z', 'x', 'reg:KI-001', 'check', v])
        self.assertTrue(any('value.deep' in w and 'S1' in w for w in self.h9()))

    def test_a_leaking_build_writes_no_view(self):
        out = tempfile.mkdtemp()
        try:
            with open(os.path.join(self.d, 'guide.csv'), 'a', newline='', encoding='utf-8') as f:
                csv.writer(f, lineterminator='\n').writerow(['Note', 'Claude wrote this'])
            orig = h.run_checks
            h.run_checks = lambda rows=None, base_log=None: []  # get past the row checks to the view scan
            try:
                with self.assertRaises(h.Refused):
                    h.build(rows=self.d, views=out)
            finally:
                h.run_checks = orig
            self.assertEqual(os.listdir(out), [])
        finally:
            shutil.rmtree(out)

    def test_shipped_views_and_readme_are_clean(self):
        rules, names = h.rd('screen'), h.rd('names')
        held = {k.split(':', 1)[1] for k, d in h.fold(h.rd('log')).items() if d.get('state') == 'held'}
        for f in ('views/HISTORY.md', 'views/ideas.csv', 'views/action.csv', 'views/origins.csv', 'README.md'):
            with open(os.path.join(HERE, f), encoding='utf-8') as fh:
                self.assertEqual(h.leaks_in(f, fh.read().split('\n'), rules, names, held), [], f)

    def test_fork_verdicts_count_once_per_option(self):
        log = [{'item': 'option:a/1', 'attr': 'verdict', 'value': 'saved'},
               {'item': 'option:a/1', 'attr': 'verdict', 'value': 'chosen'}]
        self.assertEqual(h.latest_verdicts(log), {'option:a/1': 'chosen'})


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
            held = {k.split(':', 1)[1] for k, d in h.fold(h.rd('log')).items() if d.get('state') == 'held'}
            self.assertEqual(h.leaks_in('page data', list(h.strings(data)), h.rd('screen'), h.rd('names'), held), [])
        finally:
            shutil.rmtree(out)



class FetchTest(unittest.TestCase):
    """The refresh is incremental and keeps the other series: a closed pull request keeps its row, an open one
    is asked about again, and the first series is never touched by a refresh of the second."""
    def setUp(self):
        self.d = tempfile.mkdtemp()
        for f in os.listdir(h.ROWS):
            if f.endswith('.csv'):
                shutil.copy(os.path.join(h.ROWS, f), self.d)
        h.wr(os.path.join(self.d, 'prs.csv'), h.PR_HEAD, [
            {'series': '1', 'pr': 7, 'title': 'old', 'opened': '2026-12-01T00:00:00Z', 'merged': '', 'closed': ''},
            {'series': '2', 'pr': 1, 'title': 'kept', 'opened': '2026-12-28T02:00:00Z', 'merged': '2026-12-28T03:00:00Z',
             'closed': '2026-12-28T03:00:00Z', 'ci_passed': 9}])

    def tearDown(self):
        shutil.rmtree(self.d)

    def pr(self, n, closed=None, merged=None):
        return {'number': n, 'title': 'pr %d' % n, 'body': '', 'created_at': '2026-12-29T00:00:00Z', 'closed_at': closed,
                'merged_at': merged, 'head': {'ref': 'claude/x', 'sha': 'abc'}}

    def test_incremental_and_series_safe(self):
        asked = []
        got = [self.pr(1, '2026-12-28T03:00:00Z', '2026-12-28T03:00:00Z'), self.pr(2)]
        h.fetch(self.d, lister=lambda repo: got, ci=lambda sha: (3, 0), reviews=lambda n: asked.append(n) or (1, 0))
        rows = {(r['series'], r['pr']): r for r in h.rd('prs', self.d)}
        self.assertEqual(asked, [2])                      # the closed, unchanged one isn't asked about again
        self.assertEqual(rows[('2', '1')]['ci_passed'], '9')
        self.assertEqual(rows[('2', '2')]['ci_passed'], '3')
        self.assertEqual(rows[('1', '7')]['title'], 'old')  # the first series is untouched
        self.assertEqual(h.pr_label(rows[('1', '7')]), 'old-7')
        self.assertEqual(h.pr_ref(rows[('2', '2')]), 'pr:2')
        self.assertGreaterEqual(h.as_of(self.d), '2026-12-29T00:00:00Z')


class RecoverTest(unittest.TestCase):
    def test_every_net_counts_from_its_rows(self):
        vs = h.recover_rows()
        self.assertEqual(len(vs), 7)
        counted = [v for v in vs if v['n'] != '']
        self.assertTrue(all(isinstance(v['n'], int) and v['n'] > 0 for v in counted))
        self.assertTrue(any('revert pull requests' in v['evidence'] for v in vs))
        self.assertFalse(h.screen([' '.join(v['net'] + v['undoes'] + v['evidence'] for v in vs)], h.rd('screen')))

class Audit3Workflow(unittest.TestCase):
    """audit3 AG-P0-12d: every file build() reads outside modules/history is in history.yml's path filters (both
    triggers), and the freshness step diffs every view it writes."""

    def setUp(self):
        here = os.path.dirname(os.path.abspath(__file__))
        self.repo = os.path.dirname(os.path.dirname(here))
        with open(os.path.join(here, 'history.py'), encoding='utf-8') as f:
            src = f.read()
        build = src[src.index('\ndef build('):]
        build = build[:build.index('\ndef ', 1)]
        # the inputs: REPO-relative paths in the module, plus the feel files build() reads and its logs: rows
        self.inputs = set()
        for m in re.finditer(r"os\.path\.join\(REPO, ((?:'[^']*'(?:, )?)+)\)", src):
            self.inputs.add('/'.join(re.findall(r"'([^']*)'", m.group(1))))
        self.inputs -= {'modules/switchboard', 'semantic-layer/ux/feel'}   # the bus reader is gather's; feel: files below
        self.inputs |= {'semantic-layer/ux/feel/' + n for n in re.findall(r"read\('([^']+)'\)", build)}
        with open(os.path.join(self.repo, '.github', 'workflows', 'history.yml'), encoding='utf-8') as f:
            self.wf = f.read()

    def covered(self, path, filters):
        return any(path == f or (f.endswith('/**') and (path + '/').startswith(f[:-2])) for f in filters)

    def test_path_filters_cover_every_input(self):
        self.assertIn('semantic-layer/ux/feel/feel.css', self.inputs)
        for trigger in ('pull_request', 'push'):
            m = re.search(trigger + r':\n(?:    .*\n)*?    paths: \[([^\]]*)\]', self.wf)
            filters = re.findall(r'"([^"]+)"', m.group(1))
            missing = sorted(p for p in self.inputs if not self.covered(p, filters))
            self.assertEqual(missing, [], trigger)

    def test_freshness_diffs_every_view(self):
        self.assertIn('git diff --exit-code -- modules/history/views/\n', self.wf + '\n')


class Audit3GhFailures(unittest.TestCase):
    """audit3 AG-P1-15f: a failed gh api call must stop the fetch, never be written as 0 CI checks or 0 reviews."""

    def test_failed_calls_raise(self):
        import subprocess
        from unittest.mock import patch
        # Exercise subprocess.run's actual check=True handling without a shell or network.
        run = subprocess.run

        def offline(argv, **options):
            self.assertEqual(argv[:2], ['gh', 'api'])
            return run([sys.executable, '-c', 'raise SystemExit(1)'], **options)

        with patch.object(h.subprocess, 'run', offline):
            for fn, arg in ((h.ci_of, '0' * 40), (h.reviews_of, 1)):
                with self.subTest(fn=fn.__name__), self.assertRaises(subprocess.CalledProcessError):
                    fn(arg)

    def test_page_links_only_pr_numbers(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'page.html'), encoding='utf-8') as f:
            page = f.read()
        line = next(l for l in page.splitlines() if 'Public receipts' in l)
        self.assertIn("/^pr:\\d+$/.test(r)", line)      # anything else is shown as escaped text, never as a link
        self.assertNotRegex(line, r"\$\{r\.slice\(3\)\}(?!.*esc)")

if __name__ == '__main__':
    unittest.main(verbosity=1)
