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

// ---------------------------------------------------------------- the synthetic claims set: members as keys
{
  const cm = JSON.parse(fs.readFileSync(path.join(HERE, 'data', 'claims.json'), 'utf8'));
  const cx = JSON.parse(fs.readFileSync(path.join(HERE, 'data', 'expected_claims.json'), 'utf8'));
  const cb = new Uint8Array(zlib.gunzipSync(Buffer.from(cm.blob, 'base64')));
  ok(crypto.createHash('sha256').update(cb).digest('hex') === cm.set.blob_sha256, 'claims columns match their sha256');
  const cd = E.load(cm, cb);
  ok(cd.n === cx.members && cd.facts.claim.n === cx.claims, `claims set: ${cd.n} members, ${cd.facts.claim.n} claims`);
  ok(E.keyOf(cd, 0) === 'M00001', 'member keys');
  const cc = cs => cs.map(c => ({op: c.op, attr: c.attr, values: c.values.map(l => { const v = cd.attr[c.attr].values.indexOf(l); if (v < 0) throw new Error(l); return v; })}));
  const cf = f => { const o = {}; for (const [d, l] of Object.entries(f)) { const vals = cd.attr[d] ? cd.attr[d].values : cd.facts.claim.meta[d].values; o[d] = vals.indexOf(l); } return o; };
  for (const c of cx.cases){
    const R = E.evaluate(cd, cc(c.conds)), D = E.claimsDashboard(cd, R.mask, cf(c.filters)), K = D.kpi, X = c.measures;
    ok(R.size === c.size, `${c.name}: members in the set ${R.size} vs ${c.size}`);
    ok(JSON.stringify(E.keysIn(R.mask, 5)) === JSON.stringify(c.first), `${c.name}: first keys`);
    ok(K.members === X.members && K.member_months === X.member_months, `${c.name}: members ${K.members}/${X.members}, member months ${K.member_months}/${X.member_months}`);
    ok(K.claims === X.claims && K.paid === X.paid && K.claimants === X.claimants, `${c.name}: claims ${K.claims}/${X.claims}, paid ${K.paid}/${X.paid}`);
    ok(X.member_months ? Math.abs(K.pmpm - X.paid / X.member_months) < 1e-9 && Math.abs(K.er_per_1000 - X.er * 12000 / X.member_months) < 1e-9 && Math.abs(K.ip_per_1000 - X.ip * 12000 / X.member_months) < 1e-9 : K.pmpm === null, `${c.name}: PMPM and per-1,000 rates`);
    // every tile's groups against the witness: paid, claims and member months per value
    for (const d of E.CLAIM_DIMS){ const W = c.groups[d], vals = cd.attr[d] ? cd.attr[d].values : cd.facts.claim.meta[d].values;
      ok(D.groups[d].every(r => { const w = W[r.label] || {paid: 0, claims: 0, mm: 0}; return r.paid === w.paid && r.claims === w.claims && r.mm === (d === 'setting' || d === 'specialty' ? (W[r.label] ? w.mm : (Object.values(W)[0] || r).mm) : w.mm); }), `${c.name}: ${d} tile matches the witness per value`); }
    // groups add up: paid over a dim's values = paid with that dim's own filter dropped; never more than everyone
    for (const d of E.CLAIM_DIMS) { const g = D.groups[d], fl = cf(c.filters); delete fl[d]; const K2 = E.claimsDashboard(cd, R.mask, fl).kpi; ok(g.reduce((a, r) => a + r.paid, 0) === K2.paid, `${c.name}: ${d} groups add up to the paid without its own filter`); }
  }
  // the month tile's member months add up to the set's member months
  const all = E.claimsDashboard(cd, null, {}); ok(all.groups.month.reduce((a, r) => a + r.mm, 0) === all.kpi.member_months, 'month member months add up');
  ok(all.groups.month.every(r => r.mm === E.claimsDashboard(cd, null, {month: r.v}).kpi.member_months), 'each month\'s member months = the member months with that month filtered');
  ok(cx.cases.find(c => c.filters.month).measures.member_months > 0, 'the witness has a month-filtered case');
  ok(all.groups.payer.reduce((a, r) => a + r.mm, 0) === all.kpi.member_months, 'payer member months add up');
  ok(all.groups.setting.every(r => r.mm === all.kpi.member_months), 'a setting\'s PMPM is over every member month');
  // planted effect is findable, and lift works on members
  const hi = cc([{op: 'and', attr: 'risk_band', values: ['high', 'very high']}]);
  const enr = E.claimsDashboard(cd, E.evaluate(cd, [...hi, ...cc([{op: 'and', attr: 'care_mgmt', values: ['enrolled']}])]).mask, {}).kpi;
  const not = E.claimsDashboard(cd, E.evaluate(cd, [...hi, ...cc([{op: 'not', attr: 'care_mgmt', values: ['enrolled']}])]).mask, {}).kpi;
  ok(enr.er_per_1000 < not.er_per_1000, `planted: care management lowers ER use among high-risk members (${enr.er_per_1000.toFixed(0)} vs ${not.er_per_1000.toFixed(0)})`);
  const Lc = E.lift(cd, E.evaluate(cd, cc([{op: 'and', attr: 'er_band', values: ['2-3', '4+']}])).mask, {limit: 20});
  ok(Lc.length && Lc.every(r => !cd.attr[r.attr].star), 'claims lift lists tall-only member attributes');
  ok(E.claimRows(cd, null, cf({setting: 'Inpatient'}), 5).every(r => cd.facts.claim.col.setting[r] === cd.facts.claim.meta.setting.values.indexOf('Inpatient')), 'claim rows follow the star filters');
}
console.log(`${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
