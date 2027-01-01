"""Every lint row catches its planted break and passes the clean flow, on both engines; the drift
check catches a changed drawing; pointers that go nowhere are refused; the shipped rows are clean."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flows  # noqa: E402

ENGINES = ['sqlite']
try:
    import duckdb  # noqa: F401
    ENGINES.append('duckdb')
except ImportError:
    pass


def step(s, kind='act', doer='agent', freedom='fixed', level='checked', by='rule:P09'):
    return {'flow': 'T', 'step': s, 'kind': kind, 'label': s, 'doer': doer, 'freedom': freedom,
            'level': level, 'enforced_by': by, 'evidence': ''}


def edge(a, b, cond=''):
    return {'flow': 'T', 'src': a, 'dst': b, 'cond': cond}


def io(s, d, thing):
    return {'flow': 'T', 'step': s, 'dir': d, 'thing': thing}


def clean():
    return {
        'flows': [{'flow': 'T', 'title': 't', 'source': 'x', 'source_kind': 'rows',
                   'why': 'a clean flow for planted breaks in tests'}],
        'steps': [step('a', 'start'), step('b'), step('c', 'decide', freedom='judgment', level='ask',
                                                       by='ask:someone'),
                  step('d', 'end'), step('e', 'end')],
        'edges': [edge('a', 'b'), edge('b', 'c'), edge('c', 'd', 'yes'), edge('c', 'e', 'no')],
        'io': [io('a', 'write', 'x'), io('b', 'read', 'x'), io('b', 'write', 'y'),
               io('c', 'read', 'y'), io('d', 'write', 'out:z')],
    }


def plant(lint):
    d = clean()
    if lint == 'L01':
        d['edges'] = [e for e in d['edges'] if e['src'] != 'b']
    elif lint == 'L02':
        d['edges'] = [e for e in d['edges'] if e['dst'] != 'b']
    elif lint == 'L03':
        d['edges'][3]['cond'] = ''
    elif lint == 'L04':
        d['edges'].append(edge('b', 'e', 'maybe'))
    elif lint == 'L05':
        d['steps'].append(step('f'))
        d['steps'].append(step('g'))
        d['edges'] += [edge('a', 'f'), edge('f', 'g'), edge('g', 'f')]
    elif lint == 'L06':
        d['steps'][1]['level'] = 'reminder'
    elif lint == 'L07':
        d['steps'][2]['doer'] = ''
    elif lint == 'L08':
        d['steps'][1]['freedom'] = 'any_way'
        d['io'] = [i for i in d['io'] if not (i['step'] == 'b' and i['dir'] == 'write')]
    elif lint == 'L09':
        d['io'].append(io('c', 'read', 'ghost'))
    elif lint == 'L10':
        d['io'].append(io('b', 'write', 'seal'))
    elif lint == 'L11':
        d['steps'][1]['doer'] = ''
    return d


class ReviewLedger(unittest.TestCase):
    def test_only_superseded_scope_expires(self):
        old = dict(item='PR', scope='code', reader='a', state='approved',
                   head='12345678', reviewed_head='12345678', next_owner='b')
        stale = dict(old, scope='docs', head='abcdef12')
        results = flows.review_outcomes([old, stale])
        self.assertEqual([r['effective'] for r in results], ['approved', 'stale'])
        self.assertEqual(results[1]['next_owner'], 'b')
        with self.assertRaises(ValueError):
            flows.review_outcomes([dict(old, reviewed_head='')])

    def test_only_assessed_readers_count(self):
        rows = [dict(item='C1', scope='repro', reader=s, state=s, head='12345678',
                     reviewed_head='' if s in ('pending', 'unassessed') else '12345678',
                     next_owner='coordinator')
                for s in ('pending', 'unassessed', 'contrary', 'reproduced')]
        results = flows.review_outcomes(rows)
        self.assertEqual([r['effective'] for r in results], [r['state'] for r in rows])
        self.assertEqual([r['assessed'] for r in results], [False, False, True, True])
        for bad in (dict(rows[0], next_owner=''), dict(rows[1], state='unknown')):
            with self.assertRaises(ValueError):
                flows.review_outcomes([bad])
        with self.assertRaises(ValueError):
            flows.review_outcomes(rows + rows)

class Lints(unittest.TestCase):
    def test_clean_flow_passes(self):
        for eng in ENGINES:
            found, _ = flows.run_lints(clean(), eng)
            self.assertEqual(found, [], eng)
            self.assertEqual(flows.validate(clean()), [])

    def test_every_lint_catches_its_plant(self):
        ids = [l['id'] for l in flows.read('lints')]
        self.assertGreaterEqual(len(ids), 11)
        for lid in ids:
            for eng in ENGINES:
                found, _ = flows.run_lints(plant(lid), eng)
                self.assertIn(lid, {h['lint'] for h in found}, '%s on %s' % (lid, eng))

    def test_engines_agree_on_shipped_rows(self):
        if len(ENGINES) < 2:
            self.skipTest('duckdb not installed')
        data = flows.load()
        a, _ = flows.run_lints(data, 'sqlite')
        b, _ = flows.run_lints(data, 'duckdb')
        self.assertEqual(a, b)


class Checks(unittest.TestCase):
    def test_validate_refuses_bad_values(self):
        d = clean()
        d['steps'][1]['freedom'] = 'whatever'
        d['steps'][2]['enforced_by'] = ''
        d['edges'].append(edge('a', 'nowhere'))
        errs = flows.validate(d)
        self.assertTrue(any('freedom' in e for e in errs))
        self.assertTrue(any('needs an enforced_by' in e for e in errs))
        self.assertTrue(any('unknown dst' in e for e in errs))

    def test_pointers(self):
        pb = {'P09'}
        ci = ['run: python modules/deadends/deadends.py check', 'working-directory: kernel\n run: python mutations.py']
        self.assertEqual(flows.resolve('rule:P09', pb, ci), (True, 'playbook rule'))
        self.assertFalse(flows.resolve('rule:P999', pb, ci)[0])
        self.assertFalse(flows.resolve('file:no/such/file.csv', pb, ci)[0])
        self.assertFalse(flows.resolve('rows:modules/process-log/rows/gates.csv#G99', pb, ci)[0])
        self.assertEqual(flows.resolve('run:python modules/deadends/deadends.py reopen', pb, ci)[1], 'runs in CI')
        self.assertEqual(flows.resolve('run:python kernel/mutations.py', pb, ci)[1], 'runs in CI')
        self.assertEqual(flows.resolve('run:python modules/process-log/process.py check', pb, [])[1], 'by hand only')
        self.assertFalse(flows.resolve('wish:anything', pb, ci)[0])

    def test_drift_catches_a_changed_drawing(self):
        block = 'flowchart LR\n    A[Start] --> B{Ok?}\n    B -->|yes| C[Done]\n'
        nodes, edges = flows.parse_mermaid(block)
        self.assertEqual(nodes['B'], ('decide', 'Ok?'))
        self.assertIn(('B', 'C', 'yes'), edges)
        self.assertEqual(flows.norm('a<br/>b'), 'a // b')

    def test_shipped_rows_are_clean(self):
        self.assertEqual(flows.check(flows.load()), [])

    def test_shipped_drawings_match(self):
        data = flows.load()
        self.assertEqual(flows.drift(data), [])
        broken = copy.deepcopy(data)
        for s in broken['steps']:
            if s['flow'] == 'F2' and s['step'] == 'E':
                s['label'] = 'Quietly dropped'
        self.assertTrue(any('F2 E' in p for p in flows.drift(broken)))

    def test_takes_agreement_counts_only_overlapping_findings(self):
        ours = [{'source': 's', 'finding': '1', 'class': 'knew_missed'},
                {'source': 's', 'finding': '2', 'class': 'didnt_know'}]
        takes = [{'source': 's', 'finding': '1', 'family': 'x', 'class': 'knew_missed'},
                 {'source': 's', 'finding': '2', 'family': 'x', 'class': 'knew_missed'},
                 {'source': 's', 'finding': '3', 'family': 'x', 'class': 'didnt_know'},
                 {'source': 't', 'finding': '1', 'family': 'x', 'class': 'didnt_know'}]
        rows = flows.takes_table(ours, takes)
        self.assertIn('| x | s | 3 | 2 | 1 | 0 | 0 | 0 | 1 of 2 |', rows)
        self.assertIn('| x | t | 1 | 0 | 1 | 0 | 0 | 0 |  |', rows)





class History(unittest.TestCase):
    def test_missing_stop_and_duplicate_witness(self):
        row = dict(at='d', family='f', model='m', run='r', branch='task:a', cause='safety-stop')
        saved = dict(date='d', family='f', model='m', setting='r', task_kind='task:a')
        self.assertTrue(flows.missing_stops([row], []))
        self.assertFalse(flows.missing_stops([row], [saved]))
        self.assertTrue(flows.missing_stops([row, row], [saved]))
        self.assertTrue(flows.missing_stops([row], [dict(saved, setting='other')]))

    def test_kept_finding_reaches_report(self):
        from unittest.mock import patch
        original = flows.read
        def read(name, *args):
            if name == 'kept-findings':
                return [dict(finding='demo-42', reason='already covered', evidence='fixture.md')]
            return original(name, *args)
        with patch.object(flows, 'read', read):
            report = flows.build_views(flows.load())[1]
        self.assertIn('demo-42', report)
        self.assertIn('already covered', report)


if __name__ == '__main__':
    unittest.main()
