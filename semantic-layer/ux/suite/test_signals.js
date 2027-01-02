// Run with node --test test_signals.js. Exercise the real profiler without a DOM.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const data = Array.from({length: 120}, (_, i) => ({
  school: i < 24 ? 'GBHS' : 'other', grade: '9', rows: 1, year: 2013,
  period: i < 24 ? i % 4 : 4 + i % 2, second: i < 24 ? i % 5 : 5
}));
const fields = Object.entries({school:'dim', grade:'dim', rows:'measure', year:'time',
  period:'time', second:'time'}).map(([field, kind]) => ({field, kind}));
const st = {ds:'test', filters:[['school', 'GBHS']]};
const window = {
  SUITE: {R:{}, D:{test:data}, fieldsOf:()=>fields, fieldOf:()=>null,
    times:(rows, key)=>[...new Set(rows.map(r=>r[key]))].sort()},
  SUITE_APP:{st}, SUITE_ACTIONS:{DO:{}, WHEN:{}}, SUITE_OBJ:{X:{one:()=>'student'}},
  addEventListener(){}
};
const source = fs.readFileSync(__dirname + '/narrow.js', 'utf8');
vm.runInNewContext(source.replace('keyKind: keyKind,', 'extractSelection, keyKind,'),
  {window, location:{search:''}, URLSearchParams});
const nn = window.SUITE_NARROW;
const flag = nn.extractSelection({info:{filt:['grade','9'], rows:data.slice(0,24)}});
const profile = nn.profile('test', flag);
test('zero recent share still signals a shift', () => {
  assert.ok(profile.signals.some(s=>s.signal==='time_shift' && s.lift===0));
});
test('different spans survive twin detection', () => {
  assert.equal(profile.signals.filter(s=>s.signal==='time_span').length, 2);
});
test('chained mark keeps its parent field and value', () => {
  assert.deepEqual([...flag.narrow_fields], ['grade','school']);
  assert.ok(flag.fixed_fields.includes('school'));
  assert.match(flag.expr, /school = "GBHS"/);
  assert.ok(nn.makeMart('test',flag,profile).dropped.some(r=>r.field==='school' && r.rule==='M8'));
});
test('fixed year and unit counts remain available', () => {
  const mart = nn.makeMart('test',{...flag,fixed_fields:['year']},profile);
  for (const field of ['year','rows']) assert.ok(mart.kept.some(r=>r.field===field && r.rule==='M2'));
});
