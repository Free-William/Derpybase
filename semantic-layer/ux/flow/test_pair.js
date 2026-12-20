// SPDX-License-Identifier: Apache-2.0
// Compare preview with a fresh regrouping on unseen visit sequences.
'use strict';
const C = require('./core.js'), assert = require('node:assert/strict');
const nodes = C.preset('bill_kind').map(n => ({...n, hidden: n.id === 'obs'}));
function check(sequence, a, b){
  const rows = sequence.map((bill_kind, i) => ({bill_kind, member_key:'private', chain:i, svc:String(i)}));
  const before = C.visits(rows, nodes, 'bill_kind');
  const after = C.visits(rows, C.merge(nodes, a, b), 'bill_kind');
  const {lost, pair} = C.mergePreview(before, a, b);
  assert.equal(lost, before.nMoves - after.nMoves);
  const visits = before.byMember.private || [];
  const both = [a,b].every(id => visits.some(v => v.node === id));
  assert.equal(pair.length, both ? 2 : 0);
  if (both){
    assert.equal(pair[0].projected, pair[1].projected);
    assert.deepEqual(pair.map(v => visits[v.ordinal-1].node === a), [true,false]);
    assert.deepEqual(pair.map(v => v.original === a), [true,false]);
    assert(!JSON.stringify(pair).includes('private'));
  }
}
check(['OFFICE','OUTPT'], 'office','outpt');
assert.equal(C.mergePreview({}, 'ed','ed'), null);
// Different nodes, two emergency codes, hidden breaks and intervening visits.
const values = ['ED','ED-PROF','INPT','OBS','OFFICE'];
for (let i=0; i<625; i++) check(Array.from({length:4}, (_,k) => values[Math.floor(i/5**k)%5]), 'ed','inpt');
console.log('Pair preview matches regrouping on 625 held-out sequences.');

// Read the same draft as the browser, even in a clean checkout without store.json.
const page = require('node:fs').readFileSync(require('node:path').join(__dirname, '..', 'studio.html'), 'utf8');
const model = JSON.parse(page.split('<script id="model" type="application/json">')[1].split('</script>')[0]);
const draft = model.facts.claim_event['CUT-2025-H1'];
assert.equal(C.mergePreview({}, 'ed', 'inpt'), null);
let checked = 0, shared = 0;
for (const attr of ['bill_kind', 'specialty']){
  const preset = C.preset(attr), V = C.visits(draft, preset, attr);
  for (const a of preset) for (const b of preset){
    if (a.id === b.id) continue;
    const preview = C.mergePreview(V, a.id, b.id);
    assert.equal(preview.lost, V.nMoves - C.visits(draft, C.merge(preset, a.id, b.id), attr).nMoves);
    const visits = Object.values(V.byMember).flat();
    const positions = id => visits.filter(v => v.node === id).map(v => v.i + 1);
    const same = positions(a.id).filter(i => positions(b.id).includes(i));
    if (same.length){
      shared++;
      assert.deepEqual(preview.pair.map(v => v.ordinal), [Math.min(...same), Math.min(...same)]);
    }
    checked++;
  }
}
console.log('Draft merges checked:', checked, 'shared visit positions:', shared);
