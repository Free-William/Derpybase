// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// node modules/narrow/test_engine.js   (after build_data.py and check_numbers.py)
// The engine on the coded columns against the independent witness (check_numbers.py, straight from the raw CSV).
'use strict';
const fs = require('fs'), path = require('path'), zlib = require('zlib'), crypto = require('crypto');
const E = require('./engine.js');
const HERE = __dirname;
const meta = JSON.parse(fs.readFileSync(path.join(HERE, 'data', 'hotels.json'), 'utf8'));
const exp = JSON.parse(fs.readFileSync(path.join(HERE, 'data', 'expected.json'), 'utf8'));
const bytes = new Uint8Array(zlib.gunzipSync(Buffer.from(meta.blob, 'base64')));
let pass = 0, fail = 0;
function ok(cond, what){ if (cond) pass++; else { fail++; console.log('FAIL ' + what); } }

ok(crypto.createHash('sha256').update(bytes).digest('hex') === meta.set.blob_sha256, 'columns match their sha256');
ok(meta.set.raw_sha256 === exp.raw_sha256, 'data and witness read the same raw file');
const ds = E.load(meta, bytes);
ok(ds.n === 119390, 'every booking: ' + ds.n);

function conds(cs){ return cs.map(c => ({op: c.op, attr: c.attr, values: c.values.map(l => { const v = ds.attr[c.attr].values.indexOf(l); if (v < 0) throw new Error('no value ' + l + ' in ' + c.attr); return v; })})); }
function filters(fs){ const o = {}; for (const [d, l] of Object.entries(fs)) o[d] = ds.attr[d].values.indexOf(l); return o; }

for (const c of exp.cases){
  const R = E.evaluate(ds, conds(c.conds));
  const m = E.starMask(ds, R.mask, filters(c.filters));
  const size = E.count(m), K = E.kpis(ds, m), X = c.measures;
  ok(size === c.size, `${c.name}: keys ${size} vs witness ${c.size}`);
  ok(JSON.stringify(E.keysIn(m, 5)) === JSON.stringify(c.first), `${c.name}: first keys`);
  ok(K.bookings === X.bookings && K.cancellations === X.cancellations, `${c.name}: bookings and cancellations`);
  ok(K.room_nights === X.room_nights && K.guests === X.guests, `${c.name}: room nights ${K.room_nights}/${X.room_nights}, guests`);
  ok(Math.round(K.revenue * 100) === X.revenue_cents, `${c.name}: revenue ${K.revenue} vs ${X.revenue_cents / 100}`);
  ok(X.adr_nights === 0 ? K.adr === null : Math.abs(K.adr - X.revenue_cents / 100 / X.adr_nights) < 1e-9, `${c.name}: ADR`);
  ok(X.bookings === 0 ? K.lead_avg === null : Math.abs(K.lead_avg - X.lead_sum / X.bookings) < 1e-9, `${c.name}: lead time`);
  // steps are monotone for and / not, and the last step is the set
  if (R.steps.length) ok(R.steps[R.steps.length - 1].run === R.size, `${c.name}: last step is the set`);
}
// held: the same keys as holds.csv (written by another script)
const held = exp.cases.find(c => c.name === 'any held value');
ok(held.size === exp.holds_csv_keys, `held keys ${held.size} vs holds.csv ${exp.holds_csv_keys}`);
ok(E.tallRowCount(ds) === (ds.attrs.length - 1) * ds.n + exp.holds_csv_rows, 'tall rows = one per attribute per key, plus one per hold');

// grammar
const nr = conds([{op: 'and', attr: 'deposit_type', values: ['Non Refund']}, {op: 'or', attr: 'parking', values: ['1', '2+']}, {op: 'not', attr: 'country', values: ['(not recorded)']}]);
ok(E.exprText(ds, nr) === "(deposit_type = 'Non Refund' or parking in (1|2+)) and not country = '(not recorded)'", 'expression text: ' + E.exprText(ds, nr));
const fam = conds([{op: 'and', attr: 'children', values: ['1+']}, {op: 'or', attr: 'babies', values: ['1+']}, {op: 'and', attr: 'parking', values: ['1', '2+']}]);
ok(E.exprText(ds, fam) === "(children = 1+ or babies = 1+) and parking in (1|2+)", 'an and after an or brackets what came before');
const aob = conds([{op: 'and', attr: 'hotel', values: ['City hotel']}, {op: 'and', attr: 'parking', values: ['1']}, {op: 'or', attr: 'babies', values: ['1+']}]);
ok(E.exprText(ds, aob) === "hotel = 'City hotel' and parking = 1 or babies = 1+", 'an or after ands needs no brackets');
const two = conds([{op: 'and', attr: 'hotel', values: ['City hotel']}, {op: 'or', attr: 'parking', values: ['1']}, {op: 'not', attr: 'babies', values: ['1+']}, {op: 'or', attr: 'meal', values: ['FB']}, {op: 'and', attr: 'adults', values: ['2']}]);
ok(E.exprText(ds, two) === "((hotel = 'City hotel' or parking = 1) and not babies = 1+ or meal = FB) and adults = 2", 'nested brackets: ' + E.exprText(ds, two));
// the bracketed text means what was evaluated: a tiny evaluator for the grammar (and over or, not, brackets) on atoms
function parseEval(text, atoms){
  const toks = text.match(/\(|\)|\band\b|\bor\b|\bnot\b|@\d+/g); let k = 0;
  const peek = () => toks[k], take = () => toks[k++];
  function prim(){ const t = take(); if (t === '(') { const v = orx(); take(); return v; } if (t === 'not') { const v = prim(); return v.map(x => 1 - x); } return atoms[+t.slice(1)]; }
  function andx(){ let v = prim(); while (peek() === 'and'){ take(); let neg = false; if (peek() === 'not'){ take(); neg = true; } const w = prim(); v = v.map((x, i) => x & (neg ? 1 - w[i] : w[i])); } return v; }
  function orx(){ let v = andx(); while (peek() === 'or'){ take(); const w = andx(); v = v.map((x, i) => x | w[i]); } return v; }
  return orx();
}
for (const cs of [nr, fam, aob, two]){
  let i = 0; const atoms = cs.map(c => Array.from(E.atom(ds, c.attr, c.values)));
  const text = E.exprText(ds, cs).replace(/not (?=\S+ (=|in)|held)/g, 'not ').replace(/(held\([^)]*\)|[a-z_]+ (?:=|in) (?:\([^)]*\)|'[^']*'|[^\s()]+))/g, () => '@' + (i++));
  const got = parseEval(text, atoms), want = E.evaluate(ds, cs).mask;
  ok(got.every((x, j) => x === want[j]), 'the expression, read with and over or, gives the evaluated keys: ' + text);
}
ok(E.exprText(ds, []) === 'every booking', 'no condition reads every booking');
ok(E.exprText(ds, conds([{op: 'not', attr: 'held', values: ['No guests']}])) === "not held('No guests')", 'held atom text');
// an empty condition is ignored, not an empty set
const R0 = E.evaluate(ds, [{op: 'and', attr: 'deposit_type', values: []}]);
ok(R0.size === ds.n, 'a condition with no values chosen leaves the set alone');
// value counts sum to the base for code attributes
const vc = E.valueCounts(ds, 'deposit_type', null); ok(vc.reduce((a, b) => a + b, 0) === ds.n, 'value counts sum to every key');
// every value of every coded attribute is used at least once (a value list built from the data has no ghosts),
// and the counts add up: catches a bad decode of a two-byte column (agency, company)
for (const a of ds.attrs) if (a.kind === 'code'){ const c = E.valueCounts(ds, a.id, null); ok(c.every(x => x > 0) && c.reduce((x, y) => x + y, 0) === ds.n, 'values of ' + a.id + ' all used, sum to every key'); }
ok(ds.attr.agent.width === 2 && ds.attr.company.width === 2, 'agency and company need two bytes');
// lift: shares are what they say
const nrR = E.evaluate(ds, conds([{op: 'and', attr: 'deposit_type', values: ['Non Refund']}]));
const L = E.lift(ds, nrR.mask, {limit: 50});
ok(L.length > 0 && L.every(r => !ds.attr[r.attr].star), 'lift lists tall-only attributes');
const one = L[0], inSet = E.valueCounts(ds, one.attr, nrR.mask)[one.v], all = E.valueCounts(ds, one.attr, null)[one.v];
ok(Math.abs(one.share - inSet / nrR.size) < 1e-12 && Math.abs(one.base - all / ds.n) < 1e-12, 'lift share and base');
ok(L.every(r => r.keys >= 30 && r.lift >= 1.25), 'lift respects its floors');
// rows of one key: one per attribute, flags expand
const rows = E.rowsOf(ds, 0); ok(rows.filter(r => r.attr !== 'held').length === ds.attrs.length - 1, 'one tall row per attribute');
ok(E.keyOf(ds, 0) === 'B000001' && E.keyOf(ds, 119389) === 'B119390', 'keys match data/examples');
// keys CSV
const csv = E.keysCSV(ds, nrR.mask);
ok(csv.split('\n').length === nrR.size + 2 && csv.startsWith('booking_id\nB'), 'keys CSV: a plain header, then one key per line');
const kept = E.evaluate(ds, fam, {keep: true}); ok(kept.steps.every(s => E.count(s.mask) === s.run), 'kept step masks match their counts');
// dashboard groups add up to the set
const D = E.dashboard(ds, nrR.mask, {});
for (const d of E.STAR_DIMS) ok(D.groups[d].reduce((a, r) => a + r.bookings, 0) === nrR.size, 'group ' + d + ' adds up to the set');
// a star filter narrows every tile but its own
const hc = ds.attr.hotel.values.indexOf('City hotel'), D2 = E.dashboard(ds, nrR.mask, {hotel: hc});
ok(D2.groups.hotel.reduce((a, r) => a + r.bookings, 0) === nrR.size, 'the hotel tile ignores its own filter');
ok(D2.groups.market_segment.reduce((a, r) => a + r.bookings, 0) === D2.kpi.bookings, 'other tiles take it');
console.log(`${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
