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
