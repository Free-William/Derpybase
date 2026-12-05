// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Witness checks for core/recipe_rows.js, in node with no host: host rows at claim grain -> the hybrid kit's rows.
// Each rule has a known-bad case. `node test_recipe_rows.js`; mutations_recipes.js breaks the rules on purpose.
'use strict';
const path = require('path');
const R = require(process.env.RECIPE_JS || path.join(__dirname, 'core', 'recipe_rows.js'));
const D = require('../../semantic-layer/ux/hybrids/rows.json');
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };
const named = D.rows.map((a, i) => ({'SUM(Paid)': a[7], 'Member key': D.dict.member_key[a[3]], 'Service date': new Date(`${D.months[a[5]]}-${String(a[6]).padStart(2, '0')}T00:00:00Z`),
  Provider: D.dict.provider[a[0]], Practice: D.dict.practice[a[1]], Specialty: D.dict.specialty[a[2]], Payer: D.dict.payer[a[4]], Dx: D.dict.dx[a[8]],
  'Dx description': D.dxdesc[a[8]], 'Bill kind': D.dict.bill_kind[a[9]], 'ATTR(Held)': a[10] ? 'true' : 'false', 'Claim id': 'C' + i}));

{
  const roles = R.match(Object.keys(named[0]));
  check('names match roles, through aggregate wrappers', roles.paid === 'SUM(Paid)' && roles.held === 'ATTR(Held)' && roles.member === 'Member key' && roles.claim === 'Claim id');
  const o = R.toKitData(named, roles);
  check('the gallery rows round-trip exactly (rows, dicts, months, descriptions)', !o.refused && JSON.stringify(o.data.rows) === JSON.stringify(D.rows)
    && JSON.stringify(o.data.dict) === JSON.stringify(D.dict) && JSON.stringify(o.data.months) === JSON.stringify(D.months) && JSON.stringify(o.data.dxdesc) === JSON.stringify(D.dxdesc));
  check('no notes when the view carries every role', o.notes.length === 0);
  check('a well the host settles wins over a name match', R.match(['Member key', 'Patient'], {member: 'Patient'}).member === 'Patient');
}
{
  const o = R.toKitData([{a: 1}], R.match(['a']));
  check('no member, date or paid: refused with what to add', o.data === null && /Put member, service date, paid/.test(o.refused));
}
{
  const rows = [{Member: 'm1', Date: '2024-01', Paid: 5, Payer: 'A'}, {Member: 'm2', Date: '2024-03', Paid: 7, Payer: 'B'}];
  const o = R.toKitData(rows, R.match(Object.keys(rows[0])));
  check('months fill the gaps between first and last (one column per month)', o.data.months.join() === '2024-01,2024-02,2024-03');
  check('month-only dates sit on the 1st, and a note says so', o.data.rows[0][6] === 1 && o.notes.some(t => /months only/.test(t)));
  check('absent roles are named and drawn as one "(not given)" group', o.notes.some(t => /Not on the view: provider, practice, specialty, dx, bill kind/.test(t)) && o.data.dict.provider[0] === '(not given)');
  check('no claim id: a note says claims may have merged', o.notes.some(t => /No claim id/.test(t)));
}
{
  const rows = ['A', 'B', 'C', 'D'].map((p, i) => ({Member: 'm' + i, Date: '2024-01-02', Paid: 1, Payer: p}));
  check('a fourth payer is refused with the reason', /4 payers/.test(R.toKitData(rows, R.match(Object.keys(rows[0]))).refused || ''));
}
{
  const rows = [{Member: 'm', Date: '2015-01-01', Paid: 1}, {Member: 'm', Date: '2024-01-01', Paid: 1}];
  check('a span too long for one column per month is refused', /months/.test(R.toKitData(rows, R.match(['Member', 'Date', 'Paid'])).refused || ''));
}
{
  const rows = [{Member: 'm', Date: null, Paid: 1}, {Member: 'm', Date: '2024-01-05', Paid: '  '}, {Member: 'n', Date: '2024-01-06', Paid: 3, Held: 'partial'}];
  const o = R.toKitData(rows, R.match(['Member', 'Date', 'Paid', 'Held']));
  check('undated rows are left out and counted', o.data.rows.length === 2 && o.notes.some(t => /1 row\(s\) have no service date/.test(t)));
  check('a blank paid counts as $0 and is reported, never a guess', o.data.rows[0][7] === 0 && o.notes.some(t => /no paid amount/.test(t)));
  check('held words: partial or true is held', o.data.rows[1][10] === 1 && o.data.rows[0][10] === 0);
}
{
  const K = {D: {dict: {payer: ['BB', 'Acme']}}, PCOL: {BB: '#0072B2'}, PNAME: {BB: 'Bluebonnet'}, CAT: ['#1', '#2', '#3']};
  R.palette(K);
  check('an unknown payer gets a palette colour and its own name; known ones keep theirs', K.PCOL.Acme === '#3' && K.PNAME.Acme === 'Acme' && K.PCOL.BB === '#0072B2');
}
console.log(`${n - failed.length}/${n} recipe-row checks passed`);
process.exit(failed.length || !n ? 1 : 0);
