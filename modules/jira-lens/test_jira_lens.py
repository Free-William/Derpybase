# SPDX-License-Identifier: Apache-2.0
"""Checks for the Jira lens: coverage of our rows, the import file's shape, round trips, and that Jira only proposes."""
import copy, csv, hashlib, io, json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jira_lens as J  # noqa: E402

L0 = J.load()
S0 = J.load_sources(L0)
try:
    ISSUES, HELD = J.project(L0, S0)
except KeyError:            # rows with a gap: Coverage.test_rows_cover_everything names it
    ISSUES, HELD = [], []


def jira_export(issues, csv_mode=True, change=None):
    """What Jira would hand back after importing our file: keys, statuses and labels, as CSV or REST JSON."""
    rows = []
    for n, x in enumerate(issues, 1):
        st = (change or {}).get(x['ref'], x['status'])
        rows.append({'key': 'DERPY-%d' % n, 'summary': x['summary'], 'status': st, 'labels': x['labels'], 'type': x['type']})
    if not csv_mode:
        cat = {r['name']: r['category'] for r in L0['jira-statuses']}
        return json.dumps({'issues': [{'key': r['key'], 'fields': {'summary': r['summary'], 'labels': r['labels'],
                                                                    'status': {'name': r['status'], 'statusCategory': {'key': cat.get(r['status'], '')}},
                                                                    'issuetype': {'name': r['type']}}} for r in rows]})
    n = max(len(r['labels']) for r in rows)
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(['Summary', 'Issue key', 'Issue Type', 'Status'] + ['Labels'] * n)
    for r in rows: w.writerow([r['summary'], r['key'], r['type'], r['status']] + r['labels'] + [''] * (n - len(r['labels'])))
    return buf.getvalue()


def back_from(text, L=L0, S=S0, suffix='.csv'):
    with tempfile.NamedTemporaryFile('w', suffix=suffix, delete=False, encoding='utf-8') as fh:
        fh.write(text); path = fh.name
    try:
        return J.back(path, L, S, '2026-12-31T23:00:00Z')
    finally:
        os.unlink(path)


def digest(p):
    with open(p, 'rb') as fh: return hashlib.sha256(fh.read()).hexdigest()


def ref(r):
    return next(x for x in ISSUES if x['ref'] == r)


class Coverage(unittest.TestCase):
    def test_rows_cover_everything(self):
        self.assertEqual(J.check(L0, S0), [])

    def test_missing_lane_row_stops_the_build(self):
        L = copy.deepcopy(L0); L['status'] = [r for r in L['status'] if r['value'] != 'blocked']
        self.assertTrue(any("'blocked'" in b for b in J.check(L, S0)))

    def test_missing_field_row_stops_the_build(self):
        L = copy.deepcopy(L0); L['fields'] = [r for r in L['fields'] if not (r['source'] == 'forks' and r['attr'] == 'depth')]
        self.assertTrue(any("'depth'" in b for b in J.check(L, S0)))

    def test_missing_tasks_field_row_stops_the_build(self):
        L = copy.deepcopy(L0); L['fields'] = [r for r in L['fields'] if not (r['source'] == 'tasks' and r['attr'] == 'wake_on')]
        self.assertTrue(any("'wake_on'" in b for b in J.check(L, S0)))

    def test_missing_verdict_row_stops_the_build(self):
        L = copy.deepcopy(L0); L['status'] = [r for r in L['status'] if r['value'] != 'saved']
        self.assertTrue(any("'saved'" in b for b in J.check(L, S0)))

    def test_bad_issue_type_refused(self):
        L = copy.deepcopy(L0); L['types'][0]['issue_type'] = 'Saga'
        self.assertTrue(any('Saga' in b for b in J.check(L, S0)))


class Projection(unittest.TestCase):
    def test_every_item_decision_and_road_is_an_issue(self):
        items, _ = S0['tasks_mod'].fold(S0['T'])
        st = S0['forks_mod'].fold(S0['flog'])
        refs = {x['ref'] for x in ISSUES}
        for i in items: self.assertIn('task:' + i, refs)
        for d in st['decisions'].values():
            self.assertIn('fork:' + d['id'], refs)
            for o in d['options']: self.assertIn('option:%s/%s' % (d['id'], o), refs)
        self.assertEqual(sum(1 for x in ISSUES if x['type'] == 'Sub-task'), sum(len(d['options']) for d in st['decisions'].values()))

    def test_ids_unique_and_parents_first(self):
        seen = set()
        for x in ISSUES:
            if x['parent_id']: self.assertIn(x['parent_id'], seen, x['ref'])
            self.assertNotIn(x['id'], seen); seen.add(x['id'])

    def test_roads_hang_off_their_decision(self):
        by = {x['id']: x for x in ISSUES}
        for x in ISSUES:
            if x['kind'] == 'option':
                self.assertEqual(by[x['parent_id']]['ref'], 'fork:' + x['ref'].split(':', 1)[1].split('/')[0])

    def test_sub_tasks_hang_off_tasks_only(self):
        by = {x['id']: x for x in ISSUES}
        for x in ISSUES:
            if x['type'] == 'Sub-task': self.assertEqual(by[x['parent_id']]['type'], 'Task')
            if x['type'] == 'Task' and x['parent_id']: self.assertEqual(by[x['parent_id']]['type'], 'Epic')

    def test_done_is_not_jira_done_until_checked(self):
        for x in ISSUES:
            if x['kind'] == 'item' and x['our_status'] == 'done':
                self.assertNotEqual(x['category'], 'done'); self.assertIn('awaiting-check', x['labels'])
            if x['kind'] == 'item' and x['our_status'] == 'checked':
                self.assertEqual(x['category'], 'done')

    def test_saved_roads_stay_open_in_jira(self):
        saved = [x for x in ISSUES if x['kind'] == 'option' and x['our_status'] == 'saved']
        self.assertTrue(saved)
        for x in saved: self.assertEqual(x['category'], 'new'); self.assertIn('road-saved', x['labels'])

    def test_labels_have_no_spaces_and_carry_our_id(self):
        for x in ISSUES:
            for l in x['labels']: self.assertNotRegex(l, r'\s')
            self.assertIn('derpy:' + x['ref'], x['labels'])

    def test_long_summary_cut_and_kept_whole(self):
        long = [x for x in ISSUES if any('summary cut' in l for l in x['lost'])]
        self.assertTrue(long)
        for x in long:
            self.assertLessEqual(len(x['summary']), int(L0['app_']['summary_max']))
            self.assertEqual(x['sections'][0][0], 'Full summary')

    def test_blocks_links_point_at_what_it_waits_on(self):
        items, _ = S0['tasks_mod'].fold(S0['T'])
        n = 0
        for i, it in items.items():
            for a in it['after']:
                if 'task:' + a in {x['ref'] for x in ISSUES}:
                    self.assertIn(ref('task:' + a)['id'], ref('task:' + i)['links'].get('Link: Blocks', [])); n += 1
        self.assertGreater(n, 0)

    def test_deterministic(self):
        a, _ = J.project(L0, S0); b, _ = J.project(J.load(), J.load_sources(J.load()))
        self.assertEqual(J.import_csv(a, L0), J.import_csv(b, L0))

    def test_import_csv_parses_and_parents_resolve(self):
        rows = list(csv.reader(io.StringIO(J.import_csv(ISSUES, L0))))
        head = rows[0]
        self.assertEqual(head[:4], ['Issue Id', 'Parent', 'Issue Type', 'Summary'])
        ids = set()
        for r in rows[1:]:
            self.assertEqual(len(r), len(head))
            if r[1]: self.assertIn(r[1], ids)
            ids.add(r[0])

    def test_rest_plan_waves_in_order(self):
        plan = J.rest_plan(ISSUES, L0)
        made = set()
        for wave in plan['waves']:
            for i in wave:
                if i['parent_ref']: self.assertIn(i['parent_ref'], made)
            made |= {i['ref'] for i in wave}
        for l in plan['links']: self.assertIn(l['outward_ref'], made); self.assertIn(l['inward_ref'], made)

    def test_workflow_lists_every_move(self):
        self.assertEqual(len(J.workflow_rows(S0, L0)), len(S0['T']['moves']))


class Views(unittest.TestCase):
    def test_page_embeds_the_same_tickets_and_no_raw_close_tag(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ['JIRA_LENS_VIEWS'] = d
            try:
                J.build(views=d)
            finally:
                os.environ.pop('JIRA_LENS_VIEWS', None)
            with open(os.path.join(J.HERE, 'index.html'), encoding='utf-8') as fh: page = fh.read()
            blob = page.split('const D = ', 1)[1].split(';\nconst $', 1)[0]
            self.assertNotIn('</script', blob.lower())
            data = json.loads(blob)
            self.assertIn('window.FEEL', page)
            self.assertEqual(len(data['issues']), len(ISSUES))
            with open(os.path.join(d, 'summary.json'), encoding='utf-8') as fh: sm = json.load(fh)
            self.assertEqual(sm['issues'], len(ISSUES))
            self.assertIn('modules/forks/rows/log.csv', sm['built_from'])


class Back(unittest.TestCase):
    def test_round_trip_csv_is_quiet(self):
        props, drift = back_from(jira_export(ISSUES))
        self.assertEqual((props, drift), ([], []))

    def test_round_trip_rest_json_is_quiet(self):
        props, drift = back_from(jira_export(ISSUES, csv_mode=False), suffix='.json')
        self.assertEqual((props, drift), ([], []))

    def test_jira_done_comes_back_as_a_proposal_the_gate_decides(self):
        items, _ = S0['tasks_mod'].fold(S0['T'])
        iid = next(i for i, it in items.items() if it.get('status') == 'running' and it.get('owner'))
        L = copy.deepcopy(L0)        # import as someone who isn't the owner: Jira can't vouch for the owner
        L['app_']['importer'] = next(p['who'] for p in S0['T']['people'] if p['who'] != items[iid]['owner'] and p['kind'] != 'human')
        props, drift = back_from(jira_export(ISSUES, change={'task:' + iid: 'Done'}), L=L)
        self.assertEqual([p[2] for p in props], [iid] * len(props))
        self.assertEqual(props[-1][3:], ['status', 'done'])
        T = dict(S0['T'], log=S0['T']['log'] + [dict(zip(['at', 'by', 'item', 'attr', 'value'], p)) for p in props])
        self.assertEqual(S0['tasks_mod'].check(T), [])
        _, held = S0['tasks_mod'].fold(T)
        self.assertTrue(any(h['item'] == iid and h['attr'] == 'status' for h in held), 'not the owner: our gate holds it')

    def test_new_jira_ticket_becomes_a_new_item_the_gate_accepts(self):
        extra = 'Summary,Issue key,Issue Type,Status,Labels\nFix the lobby printer,OPS-7,Task,In Progress,goal-team\n'
        props, drift = back_from(extra)
        self.assertEqual(drift[0]['what'], 'new')
        T = dict(S0['T'], log=S0['T']['log'] + [dict(zip(['at', 'by', 'item', 'attr', 'value'], p)) for p in props])
        self.assertEqual(S0['tasks_mod'].check(T), [])
        items, held = S0['tasks_mod'].fold(T)
        self.assertEqual(items['jira-ops-7']['status'], 'open'); self.assertEqual(items['jira-ops-7']['area'], 'team')
        self.assertFalse([h for h in held if h['item'] == 'jira-ops-7'])

    def test_jira_done_carries_the_result_our_gate_needs(self):
        items, _ = S0['tasks_mod'].fold(S0['T'])
        iid = next(i for i, it in items.items() if it.get('status') == 'running' and it.get('owner') and not it.get('result'))
        L = copy.deepcopy(L0); L['app_']['importer'] = items[iid]['owner']
        props, _ = back_from(jira_export(ISSUES, change={'task:' + iid: 'Done'}), L=L)
        self.assertIn('result', [p[3] for p in props])
        T = dict(S0['T'], log=S0['T']['log'] + [dict(zip(['at', 'by', 'item', 'attr', 'value'], p)) for p in props])
        items2, held = S0['tasks_mod'].fold(T)
        self.assertFalse([h for h in held if h['item'] == iid]); self.assertEqual(items2[iid]['status'], 'done')

    def test_same_key_twice_makes_two_items(self):
        props, _ = back_from('Summary,Issue key,Status\nA,OPS-7,To Do\nB,OPS-7,To Do\n')
        self.assertEqual(sorted({p[2] for p in props}), ['jira-ops-7', 'jira-ops-7-2'])

    def test_road_changed_in_jira_is_drift_only(self):
        o = next(x for x in ISSUES if x['kind'] == 'option' and x['category'] == 'new')
        props, drift = back_from(jira_export(ISSUES, change={o['ref']: 'Done'}))
        self.assertEqual(props, [])
        self.assertEqual([d['ref'] for d in drift], [o['ref']])

    def test_unknown_status_name_is_named_not_guessed(self):
        x = next(x for x in ISSUES if x['kind'] == 'item')
        props, drift = back_from(jira_export(ISSUES, change={x['ref']: 'Waiting for QA'}))
        self.assertEqual(props, []); self.assertIn('jira-statuses.csv', drift[0]['what_happens'])

    def test_back_never_writes_our_logs(self):
        paths = [os.path.join(J.REPO, 'modules', m, 'rows', 'log.csv') for m in ('tasks', 'forks')]
        before = [digest(p) for p in paths]
        back_from(jira_export(ISSUES, change={ISSUES[-1]['ref']: 'Done'}))
        self.assertEqual(before, [digest(p) for p in paths])


if __name__ == '__main__':
    unittest.main(verbosity=1)
