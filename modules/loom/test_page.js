// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Loom, checked. It builds the page (and checks that each kind of bad row stops the build, with build.py and gate.js
// naming the same problems), then in a real browser: the cloth is the join (counted independently here); every click
// writes rows; the gate holds a duplicate tie-up and leaves the cloth alone, and with the gate off the same row shows
// as counted-twice crossings; undo writes the opposite rows; sound stays off until turned on; less motion weaves in
// one step; text passes Studio's contrast audit in every theme; a phone gets no sideways scroll.
// Run: node modules/loom/test_page.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const HERE = __dirname, PAGE = path.join(HERE, 'loom.html'), BUILD = path.join(HERE, 'build.py'), Gate = require('./gate.js');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 400) : '')); } };

function readCsv(file){ const lines = fs.readFileSync(file, 'utf-8').trim().split('\n'), head = lines.shift().split(',');
  return lines.map(l => { const v = []; let cur = '', q = false; for (const ch of l){ if (ch === '"'){ q = !q; continue; } if (ch === ',' && !q){ v.push(cur); cur = ''; continue; } cur += ch; } v.push(cur); const o = {}; head.forEach((k, i) => { o[k] = (v[i] || '').trim(); }); return o; }); }
const TABLES = ['yarns', 'drafts', 'warp', 'tieup', 'treadling', 'checks'];
const load = dir => { const T = {}; TABLES.forEach(t => { T[t] = readCsv(path.join(dir, t + '.csv')); }); return T; };

// ---- 0. the build, and each kind of bad row: build.py refuses it, gate.js finds the same check
const built = spawnSync('python3', [BUILD], {encoding: 'utf-8'});
ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes loom.html from the rows', built.stdout + built.stderr);
ok(Gate.problems(load(path.join(HERE, 'rows'))).length === 0, 'the shipped rows pass every check in gate.js too');
const BAD = [
  ['tieup', s => s + 'twill,1,1\n', 'tie_once', 'a tie-up row twice (the fan-out)'],
  ['warp', s => s + 'twill,3,2,navy\n', 'end_once', 'an end threaded twice'],
  ['warp', s => s.replace('twill,5,1,navy', 'twill,5,9,navy'), 'shaft_range', 'an end on a shaft the draft does not have'],
  ['treadling', s => s.replace('twill,3,3,ivory', 'twill,3,3,teal'), 'pick_yarn', 'a pick in a yarn that is not in yarns.csv'],
  ['treadling', s => s.replace(/^twill,7,.*\n/m, ''), 'every_pick', 'a pick with no row'],
  ['tieup', s => s + 'twill,2,6\n', 'tie_treadle', 'a tie-up treadle past the draft\'s treadles'],
  ['warp', s => s + 'twill,49,1,navy\n', 'end_range', 'an end past the draft\'s width'],
  ['warp', s => s + 'plaid,1,1,navy\n', 'warp_draft', 'a warp row for a draft that does not exist'],
];
for (const [table, edit, check, name] of BAD){
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'loom-')); fs.cpSync(path.join(HERE, 'rows'), dir, {recursive: true});
  const f = path.join(dir, table + '.csv'); fs.writeFileSync(f, edit(fs.readFileSync(f, 'utf-8'))); const out = path.join(dir, 'out.html');
  const r = spawnSync('python3', [BUILD], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOOM_ROWS: dir, LOOM_OUT: out})});
  ok(r.status !== 0 && !fs.existsSync(out) && r.stdout.includes('[' + check + ']'), 'build.py refuses ' + name + ' and names check ' + check, r.stdout);
  const js = Gate.problems(load(dir)).filter(p => p.severity === 'hold').map(p => p.check);
  ok(js.includes(check), 'gate.js finds the same problem (' + check + ') for ' + name, js);
  const py = (r.stdout.match(/\[(\w+)\]/g) || []).map(x => x.slice(1, -1)).sort().join(','), jss = js.slice().sort().join(',');
  ok(py === jss, 'build.py and gate.js agree on every problem for ' + name, {py, js: jss});
}
// float check: a flag, not a hold, so the build still writes the page and says so
{ const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'loom-')); fs.cpSync(path.join(HERE, 'rows'), dir, {recursive: true});
  fs.appendFileSync(path.join(dir, 'tieup.csv'), 'twill,1,2\ntwill,1,3\n'); const out = path.join(dir, 'out.html');
  const r = spawnSync('python3', [BUILD], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOOM_ROWS: dir, LOOM_OUT: out})});
  const js = Gate.problems(load(dir)).filter(p => p.check === 'floats').length;
  ok(r.status === 0 && /(\d+) flag\(s\)/.exec(r.stdout) && +/(\d+) flag\(s\)/.exec(r.stdout)[1] === js && js === 12, 'a long float is flagged, not held, and both engines count the same 12 floats', [r.stdout, js]); }

// ---- the join, counted here without gate.js
const T = load(path.join(HERE, 'rows'));
function joinCount(T, draft){ let n = 0; for (const w of T.warp) if (w.draft === draft) for (const p of T.treadling) if (p.draft === draft) for (const t of T.tieup) if (t.draft === draft && t.shaft === w.shaft && t.treadle === p.treadle) n++; return n; }

(async () => {
  const b = await chromium.launch(), ctx = await b.newContext({viewport: {width: 1360, height: 900}}), p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.addInitScript(() => { window.__audio = 0; const A = window.AudioContext; window.AudioContext = function(){ window.__audio++; return new A(); }; });
  await p.goto('file://' + PAGE); await p.waitForTimeout(400);
  // 1. drawn from the rows
  for (const d of T.drafts){ await p.evaluate(id => { LOOM.S.draft = id; LOOM.weave(false); }, d.draft);
    const got = await p.evaluate(() => ({j: LOOM.cloth.joinRows, l: LOOM.cloth.lifted, txt: document.querySelector('.lm-join').textContent}));
    ok(got.j === joinCount(T, d.draft) && got.l === got.j, `${d.draft}: the cloth is the join (${got.j} rows, counted independently)`, got);
    ok(got.txt.includes(got.j.toLocaleString()), `${d.draft}: the join panel shows that count`); }
  ok((await p.$$('[data-draft]')).length === T.drafts.length && (await p.$$('[data-yarn]')).length === T.yarns.length, 'one chip per draft row and per yarn row');
  // 2. sound off, no audio context until turned on
  ok(await p.evaluate(() => !FEEL.sound && window.__audio === 0), 'sound is off and no audio starts on its own');
  // 3. a click on the threading writes one replace batch
  await p.evaluate(() => { LOOM.S.draft = 'twill'; LOOM.weave(false); });
  const r1 = await p.evaluate(() => { const b = LOOM.act({zone: 'thread', x: 4, y: 2}); return {st: b.status, ops: b.ops, w: LOOM.R.warp.find(r => r.draft === 'twill' && r.end === '5').shaft, n: LOOM.R.warp.filter(r => r.draft === 'twill').length}; });
  ok(r1.st === 'admitted' && r1.w === '3' && r1.n === 48 && r1.ops[0].op === 'replace', 'rethreading end 5 replaces its one warp row (still 48 rows)', r1);
  // 4. clicking the cloth flips the tie-up that decides that crossing, and the cloth changes in many places
  const r2 = await p.evaluate(() => { const before = LOOM.cloth.lifted, b = LOOM.act({zone: 'cloth', x: 0, y: 0}); return {before, after: LOOM.cloth.lifted, op: b.ops[0], changed: LOOM.S.flash.changed.length}; });
  ok(r2.op.table === 'tieup' && r2.changed > 1 && r2.before !== r2.after, 'a click on the cloth writes one tie-up row and changes every crossing it decides', r2);
  // 5. the gate holds a duplicate tie-up; the cloth is unchanged
  const r3 = await p.evaluate(() => { const before = LOOM.cloth.joinRows, n = LOOM.R.tieup.length; document.querySelector('[data-break=dup]').click(); const b = LOOM.S.batches[LOOM.S.batches.length - 1];
    return {st: b.status, pr: b.problems, same: LOOM.cloth.joinRows === before && LOOM.R.tieup.length === n, card: !document.querySelector('.lm-holdcard').hidden}; });
  ok(r3.st === 'held' && r3.same && r3.card && /twice/.test(r3.pr[0]), 'with the gate on, a tie-up row added twice is held and the cloth is unchanged', r3);
  for (const id of ['shaft', 'yarn']){ const st = await p.evaluate(id => { document.querySelector(`[data-break=${id}]`).click(); return LOOM.S.batches[LOOM.S.batches.length - 1].status; }, id); ok(st === 'held', `the gate holds "${id}"`); }
  // 6. gate off: the same row goes in, and its crossings are counted twice
  const r4 = await p.evaluate(() => { document.querySelector('[data-gate]').click(); document.querySelector('[data-break=dup]').click(); return {ph: LOOM.cloth.phantom, open: !document.querySelector('.lm-open').hidden, txt: document.querySelector('.lm-join').textContent}; });
  ok(r4.ph > 0 && r4.open && /counted twice/.test(r4.txt), 'with the gate off, the duplicate goes in and the join counts crossings twice (snags)', r4);
  // 7. undo writes the opposite rows and the snags go
  const r5 = await p.evaluate(() => { document.querySelector('[data-act=undo]').click(); const b = LOOM.S.batches[LOOM.S.batches.length - 1]; return {ph: LOOM.cloth.phantom, op: b.ops[0].op, undo: b.undo}; });
  ok(r5.ph === 0 && r5.op === 'remove' && r5.undo, 'undo appends a batch of the opposite rows and the cloth is whole again', r5);
  // 8. a long float is flagged on the cloth
  const r6 = await p.evaluate(() => { document.querySelector('[data-break=float]').click(); return LOOM.floats.length; });
  ok(r6 > 0, 'tying a long float marks it on the cloth', r6);
  // 9. keyboard: arrows cross zones, Space acts
  await p.focus('#lm-draft'); await p.evaluate(() => { LOOM.S.cur = {zone: 'cloth', x: 0, y: 0}; });
  await p.keyboard.press('ArrowUp'); const z1 = await p.evaluate(() => LOOM.S.cur.zone); await p.keyboard.press('ArrowRight');
  for (let i = 0; i < 50; i++) await p.keyboard.press('ArrowRight'); const z2 = await p.evaluate(() => LOOM.S.cur.zone);
  const nb = await p.evaluate(() => LOOM.S.batches.length); await p.keyboard.press('Space'); const nb2 = await p.evaluate(() => LOOM.S.batches.length);
  ok(z1 === 'thread' && z2 === 'tie' && nb2 === nb + 1, 'arrow keys move from the cloth up to the threading and across to the tie-up; Space writes a row', [z1, z2, nb, nb2]);
  ok((await p.textContent('#lm-cellsay')).length > 10, 'the cell under the keyboard cursor is described in words');
  // 10. weaving: picks appear over time, and less motion weaves in one step
  await p.evaluate(() => LOOM.weave(true)); await p.waitForTimeout(250); const mid = await p.evaluate(() => LOOM.S.shown);
  ok(mid >= 0 && mid < 48, 'Weave reveals the cloth pick by pick', mid);
  await p.evaluate(() => LOOM.weave(false)); await p.evaluate(() => FEEL.setLess(true)); await p.evaluate(() => LOOM.weave(true));
  ok(await p.evaluate(() => LOOM.S.shown >= 48 && !LOOM.S.weaving), 'with less motion, Weave draws the whole cloth at once');
  await p.evaluate(() => FEEL.setLess(false));
  // 11. download is the rows
  const dl = await p.evaluate(() => { document.querySelector('[data-act=download]').click(); return LOOM.lastDownload; });
  ok(/# tieup\ndraft,shaft,treadle\n/.test(dl) && dl.split('\n').length > 800, 'Download rows writes every table as CSV');
  // 12. sound on: cues play through feel.js
  await p.evaluate(() => FEEL.setSound(true)); const s0 = await p.evaluate(() => FEEL.log.length); await p.evaluate(() => LOOM.act({zone: 'tie', x: 0, y: 0}));
  ok(await p.evaluate(s0 => FEEL.log.length > s0, s0), 'with sound on, a change plays one of Studio\'s cues');
  await p.evaluate(() => FEEL.setSound(false));
  // 13. contrast in every theme
  const themes = await p.evaluate(() => FEEL_ROWS.themes.map(t => t.theme)), failing = [];
  for (const t of themes){ await p.evaluate(t => FEEL.setTheme(t), t); await p.waitForTimeout(250); const a = await p.evaluate(() => FEEL.audit()); if (a.length) failing.push([t, a.slice(0, 2)]); }
  ok(!failing.length, `the contrast audit passes in all ${themes.length} of Studio's themes`, failing);
  // 14. phone
  await p.setViewportSize({width: 390, height: 844}); await p.waitForTimeout(300);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'a phone gets no sideways scroll');
  ok(!errs.length, 'no page errors', errs);
  await b.close();
  console.log(`Loom: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
