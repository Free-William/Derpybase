"""C46 Round 3 regression tests (zero-browser CI lane): row-declared aggregation additivity,
objects.js Index.names/follow parity, and security.js prototype-key fail-closed guard."""
import csv
import json
import os
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


class TestC46Round3(unittest.TestCase):
    def test_aggregations_row_additivity_matches_objects_and_rows_js(self):
        with open(os.path.join(HERE, 'rows', 'aggregations.csv'), newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        by_id = {r['id']: r for r in rows}
        self.assertEqual(set(by_id), {'sum', 'mean', 'median', 'min', 'max', 'count', 'countd'})
        for aid in ('sum', 'count'):
            self.assertEqual(by_id[aid].get('additive'), '1', f'{aid} must declare additive=1')
        for aid in ('mean', 'median', 'min', 'max', 'countd'):
            self.assertEqual(by_id[aid].get('additive'), '0', f'{aid} must declare additive=0')

        # Verify rows.js + objects.js project the exact same additive column via spinoff:aggregations
        script = r"""
const fs = require('fs'), vm = require('vm'), path = require('path');
const dir = process.argv[1];
const sandbox = { window: {}, Date, Object, Array, Map, Set, RegExp, Error, String, Number, Math, JSON };
sandbox.window = sandbox;
vm.runInNewContext(fs.readFileSync(path.join(dir, 'rows.js'), 'utf8'), sandbox);
vm.runInNewContext(fs.readFileSync(path.join(dir, 'objects.js'), 'utf8'), sandbox);
const aggs = sandbox.SUITE_ROWS.aggregations;
const out = {};
aggs.forEach(r => { out[r.id] = r.additive; });
console.log(JSON.stringify(out));
"""
        proc = subprocess.run(['node', '-e', script, HERE], capture_output=True, text=True, check=True)
        projected = json.loads(proc.stdout)
        self.assertEqual(projected, {k: v['additive'] for k, v in by_id.items()})

    def test_objects_names_matches_follow_and_gate_handles_proto_keys(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), path = require('path');
const dir = process.argv[1];
const sandbox = { window: {}, Date, Object, Array, Map, Set, RegExp, Error, String, Number, Math, JSON };
sandbox.window = sandbox;
vm.runInNewContext(fs.readFileSync(path.join(dir, 'rows.js'), 'utf8'), sandbox);
vm.runInNewContext(fs.readFileSync(path.join(dir, 'objects.js'), 'utf8'), sandbox);
const O = sandbox.SUITE_OBJ;
const I = O.Index([
  ['kind:thing', 'label', 'Thing', 'supplied'],
  ['rel:r1', 'meaning', 'r1', 'supplied'], ['rel:r1', 'inverse', 'back', 'supplied'],
  ['rel:r2', 'meaning', 'r2', 'supplied'], ['rel:r2', 'inverse', 'back', 'supplied'],
  ['thing:a', 'r1', 'thing:b', 'supplied'],
  ['thing:a', 'r2', 'thing:b', 'supplied'],
  ['thing:c', 'r1', 'thing:b', 'supplied'],
]);
const names = I.names('thing:b');
const follow = I.follow('thing:b', 'back');
const hasProto = Object.getPrototypeOf(names) !== null;
console.log(JSON.stringify({ namesBack: names.back, followLen: follow.length, follow, hasProto }));
"""
        proc = subprocess.run(['node', '-e', script, HERE], capture_output=True, text=True, check=True)
        got = json.loads(proc.stdout)
        self.assertEqual(got['namesBack'], got['followLen'])
        self.assertEqual(got['follow'], ['thing:a', 'thing:c'])
        self.assertFalse(got['hasProto'])

    def test_security_attrs_fail_closed_on_prototype_keys(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), path = require('path');
const dir = process.argv[1];
const sandbox = {
  window: {}, localStorage: { getItem: () => 'kofi', setItem: () => {}, removeItem: () => {} },
  location: { reload: () => {} },
  Date, Object, Array, Map, Set, RegExp, Error, String, Number, Math, JSON
};
sandbox.window = sandbox;
sandbox.SUITE_ROWS = {
  users: [{ user: 'kofi', name: 'Kofi', role: 'regional', attrs: 'region=Africa' }],
  security: [
    { role: 'regional', dataset: 'badproto', label: 'BadProto', rule: '[region] = USER("toString")', hide: '' },
    { role: 'regional', dataset: 'goodrule', label: 'GoodRule', rule: '[region] = USER("region")', hide: '' }
  ],
  datasets: [{ id: 'badproto', n: 2 }, { id: 'goodrule', n: 2 }],
  fields: []
};
sandbox.SUITE_DATA = {
  badproto: { cols: ['region', 'v'], rows: [['Africa', 1], ['Europe', 2]] },
  goodrule: { cols: ['region', 'v'], rows: [['Africa', 1], ['Europe', 2]] }
};
vm.runInNewContext(fs.readFileSync(path.join(dir, 'security.js'), 'utf8'), sandbox);
const sec = sandbox.SUITE_SECURITY;
console.log(JSON.stringify({
  attrRegion: sec.attr('region'),
  attrToString: sec.attr('toString') === undefined ? null : typeof sec.attr('toString'),
  attrConstructor: sec.attr('constructor') === undefined ? null : typeof sec.attr('constructor'),
  badprotoRows: sandbox.SUITE_DATA.badproto.rows.length,
  goodruleRows: sandbox.SUITE_DATA.goodrule.rows.length,
  errors: sec.report.errors
}));
"""
        proc = subprocess.run(['node', '-e', script, HERE], capture_output=True, text=True, check=True)
        got = json.loads(proc.stdout)
        self.assertEqual(got['attrRegion'], 'Africa')
        self.assertIsNone(got['attrToString'])
        self.assertIsNone(got['attrConstructor'])
        self.assertEqual(got['badprotoRows'], 0, 'USER("toString") must fail closed with 0 rows')
        self.assertEqual(got['goodruleRows'], 1, 'USER("region") must keep Africa row')
        self.assertTrue(any('badproto' in e for e in got['errors']))


if __name__ == '__main__':
    unittest.main()
