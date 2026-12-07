// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Rowyard's engine, checked in plain node against the rows. Every level's recorded answer (solutions.csv, an edit log
// like the player's own) must win; an empty yard must lose; and each lesson has a known-wrong build that must lose in
// the way the level says it will.
// Run: node modules/rowyard/test_core.js
'use strict';
const fs = require('fs'), path = require('path'), C = require('./core.js');
const ROWS = {}; for (const f of fs.readdirSync(path.join(__dirname, 'rows'))) if (/\.csv$/.test(f)) ROWS[f.replace('.csv', '')] = C.parseCSV(fs.readFileSync(path.join(__dirname, 'rows', f), 'utf-8'));
const M = C.model(ROWS);
let pass = 0, fail = 0; const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 400) : '')); } };
const sol = id => ROWS.solutions.filter(s => s.level === id).sort((a, b) => a.n - b.n);
const run = (id, log) => C.runAll(M, M.by[id], C.fold(M.by[id], log));
const swap = (log, pred, change) => log.map(e => pred(e) ? Object.assign({}, e, change) : e);

ok(M.levels.length === 8, 'eight levels load from the rows', M.levels.length);
for (const L of M.levels) {
  const good = run(L.id, sol(L.id));
  ok(good.won, L.id + ': the recorded answer wins every delivery', good.deliveries.map(d => d.verdict));
  ok(good.deliveries.length === L.deliveries, L.id + ': one verdict per delivery');
  const empty = run(L.id, []);
  ok(!empty.won && empty.deliveries[0].verdict.missing === empty.deliveries[0].verdict.want, L.id + ': an empty yard delivers nothing and loses');
  const used = sol(L.id).filter(e => e.act === 'place').map(e => e.kind);
  ok(used.every(k => L.tools.indexOf(k) >= 0), L.id + ': the answer uses only tools the level offers', used);
  for (const d of good.deliveries) ok(d.res.spills.length === 0 && d.res.unset.length === 0, L.id + ': the answer spills nothing and leaves no sentence unfinished');
}

// ---- each lesson's known-wrong build
let r = run('first', sol('first').slice(0, 3)); ok(!r.won && r.deliveries[0].verdict.spilled === 3, 'first: a belt that stops short spills all three rows', r.deliveries[0].verdict);
r = run('sieve', sol('sieve').filter(e => e.act !== 'set')); ok(!r.won && r.deliveries[0].res.unset.length === 1 && r.deliveries[0].verdict.extra === 2, 'sieve: an unfinished sentence passes everything, so two grey kites are extra', r.deliveries[0].verdict);
r = run('sieve', swap(sol('sieve'), e => e.key === 'mode', {value: 'keep'})); ok(!r.won && r.deliveries[0].verdict.missing === 3 && r.deliveries[0].verdict.extra === 2, 'sieve: changing drop to keep flips the machine', r.deliveries[0].verdict);
r = run('define', sol('define').filter(e => e.act !== 'define')); ok(!r.won && r.deliveries[0].verdict.held === 1 && r.deliveries[0].verdict.missing === 1 && /paused/.test(r.deliveries[0].res.held[0].reason), 'define: without the definition the gate holds the paused job and says why', r.deliveries[0].res.held.map(h => h.reason));
r = run('define', sol('define').filter(e => e.act !== 'define').concat([{act: 'set', x: 5, y: 1, key: 'miss', value: 'refuse the whole delivery'}])); ok(!r.won && r.deliveries[0].verdict.held === 4 && r.deliveries[0].verdict.got === 0, 'define: a gate told to refuse the whole delivery admits nothing (all or nothing)', r.deliveries[0].verdict);
r = run('define', sol('define').concat([{act: 'retire', key: 'status', value: 'paused'}])); ok(!r.won, 'define: retiring the definition brings the hold back');
r = run('staging', sol('staging').filter(e => e.kind !== 'mapper' && e.act !== 'set').concat([{act: 'place', x: 3, y: 1, kind: 'belt', dir: 'E'}])); ok(!r.won && r.deliveries[0].verdict.held === 1, 'staging: with no mapper the typo is held at the gate');
r = run('staging', sol('staging').filter(e => e.kind !== 'mapper' && e.act !== 'set').concat([{act: 'place', x: 3, y: 1, kind: 'belt', dir: 'E'}, {act: 'define', key: 'colour', value: 'bleu'}])); ok(!r.won && r.deliveries[0].verdict.extra === 1 && r.deliveries[0].verdict.missing === 1, 'staging: defining the typo lets it in, and the order still fails', r.deliveries[0].verdict);
r = run('twelve', sol('twelve')); ok(r.deliveries[0].res.info['3,2'].main.length === 3 && r.deliveries[0].res.info['3,2'].out.length === 12, 'twelve: the joiner takes 3 in and sends 12 out (made here 9)');
ok(new Set(r.deliveries[0].res.arrived.map(x => C.canon(x.v))).size === 12 && r.deliveries[0].res.arrived[0].src.length === 2, 'twelve: no two of the twelve are alike, and each names both source rows');
r = run('twelve', sol('twelve').concat([{act: 'set', x: 3, y: 2, key: 'emit', value: 'only the first match'}])); ok(!r.won && r.deliveries[0].verdict.got === 3 && r.deliveries[0].verdict.missing === 9, 'twelve: only the first match makes 3, not 12', r.deliveries[0].verdict);
r = run('blanks', swap(sol('blanks'), e => e.key === 'miss', {value: 'drop the row'})); ok(!r.won && r.deliveries[0].verdict.missing === 1 && r.deliveries[0].res.info['3,2'].dropped.length === 1, 'blanks: with the default word the tagless kite is dropped', r.deliveries[0].verdict);
const noPicker = sol('mind').filter(e => !(e.x === '4' && e.y === '2')).concat([{act: 'place', x: 4, y: 2, kind: 'belt', dir: 'S'}]);
r = run('mind', noPicker); ok(r.deliveries[0].verdict.ok && !r.deliveries[1].verdict.ok && r.deliveries[1].verdict.extra === 1, 'mind: a plain join passes delivery 1, then makes one row too many when the second tag arrives', r.deliveries[1].verdict);
r = run('mind', noPicker.concat([{act: 'set', x: 4, y: 3, key: 'emit', value: 'only the first match'}])); ok(r.deliveries[0].verdict.ok && !r.deliveries[1].verdict.ok && r.deliveries[1].verdict.missing === 1 && r.deliveries[1].verdict.extra === 1, 'mind: first match is not latest: the old tag goes out', r.deliveries[1].verdict);
r = run('mind', swap(sol('mind'), e => e.key === 'pick', {value: 'earliest'})); ok(!r.won, 'mind: picking the earliest tag loses delivery 2');
r = run('count', sol('count').filter(e => !(e.x === '3' && e.y === '1')).concat([{act: 'place', x: 3, y: 1, kind: 'belt', dir: 'E'}])); ok(!r.won && r.deliveries[0].verdict.extra === 1, 'count: without the sieve a grey row is counted too', r.deliveries[0].verdict);

// ---- the engine's own rules
const L1 = M.by.first;
let st = C.fold(L1, [{act: 'place', x: 0, y: 1, kind: 'belt', dir: 'E'}, {act: 'place', x: 9, y: 9, kind: 'belt', dir: 'E'}, {act: 'place', x: 1, y: 1, kind: 'joiner', dir: 'E'}, {act: 'place', x: 2, y: 1, kind: 'belt', dir: 'Q'}]);
ok(Object.keys(st.tiles).length === 0, 'fold refuses a tile on a fixed square, outside the yard, of a kind the level does not offer, or with no direction', st.tiles);
r = run('first', [{act: 'place', x: 1, y: 1, kind: 'belt', dir: 'E'}, {act: 'place', x: 2, y: 1, kind: 'belt', dir: 'S'}, {act: 'place', x: 2, y: 2, kind: 'belt', dir: 'W'}, {act: 'place', x: 1, y: 2, kind: 'belt', dir: 'N'}]);
ok(!r.won && r.deliveries[0].res.errors.length === 1 && /loop/.test(r.deliveries[0].res.errors[0]), 'a belt loop is named, not run forever', r.deliveries[0].res.errors);
r = run('first', swap(sol('first'), e => e.x === '4', {dir: 'W'})); ok(!r.won && r.deliveries[0].verdict.spilled > 0, 'two belts facing each other spill');
const log = sol('twelve'); ok(JSON.stringify(C.fold(M.by.twelve, log)) === JSON.stringify(C.fold(M.by.twelve, C.parseCSV(C.toCSV(['act', 'x', 'y', 'kind', 'dir', 'key', 'value'], log)))), 'a build exported as CSV rows and read back folds to the same yard');
ok(C.parseCSV('a,b\n"x, ""y""",2\n')[0].a === 'x, "y"', 'CSV quotes round-trip');
const vals = c => ({colour: ['red', 'grey', 'blue'], kite: ['Wren']}[c] || []);
let p = C.propose(M, 'sieve', 'please drop the rows where colour is grey', ['kite', 'colour'], vals); ok(p.mode === 'drop' && p.col === 'colour' && p.val === 'grey' && p.test === 'is', 'say it: "drop the rows where colour is grey" fills the sieve', p);
p = C.propose(M, 'sieve', 'keep anything that is not grey', ['kite', 'colour'], vals); ok(p.mode === 'keep' && p.test === 'is not' && p.col === 'colour' && p.val === 'grey', 'say it: finds the column from the value and prefers the longer word', p);
p = C.propose(M, 'joiner', 'match on kite and keep it with blanks', ['kite', 'tag'], vals); ok(p.col === 'kite' && p.miss === 'keep it with blanks' && p.emit === undefined, 'say it: leaves alone the words it did not hear', p);
p = C.propose(M, 'mapper', 'colour bleu should be written as blue', ['colour'], c => ['bleu', 'red']); ok(p.col === 'colour' && p.val === 'bleu' && p.to === 'blue', 'say it: the mapper hears what to write', p);
p = C.propose(M, 'picker', 'per kite keep the latest by issued', ['kite', 'tag', 'issued'], vals); ok(p.col === 'kite' && p.col2 === 'issued' && p.pick === 'latest', 'say it: two columns in the order they were said', p);

console.log(pass + ' checks passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);
