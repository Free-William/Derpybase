// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Linkage, checked. It builds the page (bad rows stop the build, named by the check that caught them: build.py runs
// gate.js itself), then in a real browser: every machine turns all the way round and is drawn from its rows; each bar
// keeps its length at every angle (the solver is honest); a change that would lock is held and leaves the machine
// alone; with the gate off it goes in and the machine can only rock; dragging a joint previews a whole turn first;
// editing a joint's number does the same; undo writes the opposite rows; sound stays off until turned on; reduced
// motion keeps the crank still; contrast passes in every theme; a phone gets no sideways scroll.
// Run: node modules/linkage/test_page.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const HERE = __dirname, PAGE = path.join(HERE, 'linkage.html'), BUILD = path.join(HERE, 'build.py');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 400) : '')); } };

const built = spawnSync('python3', [BUILD], {encoding: 'utf-8'});
ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes linkage.html from the rows', built.stdout + built.stderr);
const BAD = [
  ['joints', s => s.replace('leg,c,33.0,0.0,crank', 'leg,c,59,0.0,crank'), /\[full_turn\]/, 'a crank so long the leg locks'],
  ['bars', s => s.replace('leg,g,h\n', ''), /\[determined\]/, 'a joint held by one bar'],
  ['bars', s => s + 'fourbar,a,zz\n', /\[known_joint\]/, 'a bar to a joint that does not exist'],
  ['cranks', s => s + 'leg,b,d,1\n', /\[one_crank\]/, 'a second crank'],
  ['joints', s => s.replace('fourbar,o2,120,0,ground', 'fourbar,o2,1x0,0,ground'), /not a number/, 'a coordinate that is not a number'],
];
for (const [table, edit, says, name] of BAD){
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'link-')); fs.cpSync(path.join(HERE, 'rows'), dir, {recursive: true});
  const f = path.join(dir, table + '.csv'), before = fs.readFileSync(f, 'utf-8'), after = edit(before), out = path.join(dir, 'out.html'); fs.writeFileSync(f, after);
  const r = spawnSync('python3', [BUILD], {encoding: 'utf-8', env: Object.assign({}, process.env, {LINK_ROWS: dir, LINK_OUT: out})});
  ok(before !== after && r.status !== 0 && !fs.existsSync(out) && says.test(r.stdout + r.stderr), 'the build refuses ' + name, (r.stdout + r.stderr).slice(0, 300)); }

(async () => {
  const b = await chromium.launch(), p = await (await b.newContext({viewport: {width: 1440, height: 1000}})).newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.addInitScript(() => { window.__audio = 0; const A = window.AudioContext; window.AudioContext = function(){ window.__audio++; return new A(); }; });
  await p.goto('file://' + PAGE); await p.waitForTimeout(300); await p.evaluate(() => LINK.play(false));
  ok(await p.evaluate(() => !FEEL.sound && window.__audio === 0), 'sound is off and no audio starts on its own');
  // 1. every machine turns all the way round, its bars keep their lengths, and it is drawn from its rows
  for (const id of ['fourbar', 'lambda', 'leg']){
    const r = await p.evaluate(id => { document.querySelector(`[data-lk=${id}]`).click(); const cy = Linkage.cycle(LINK.R, id, 360); let worst = 0;
      cy.poses.forEach(P => cy.model.bars.forEach(b => { worst = Math.max(worst, Math.abs(Math.hypot(P[b.a][0] - P[b.b][0], P[b.a][1] - P[b.b][1]) - b.len)); }));
      return {n: cy.poses.length, lock: cy.lock, worst, bars: document.querySelectorAll('.lk-stage line.bar').length, want: cy.model.bars.length, joints: document.querySelectorAll('.lk-stage [data-joint]').length, wantJ: LINK.R.joints.filter(j => j.linkage === id).length, rows: document.querySelectorAll('.lk-joints tbody tr').length}; }, id);
    ok(r.n === 361 && !r.lock && r.worst < 1e-6, `${id}: turns all 360° and every bar keeps its length (worst error ${r.worst.toExponential(1)})`, r);
    ok(r.bars >= r.want && r.joints === r.wantJ && r.rows === r.wantJ, `${id}: one bar per bar row, one joint and one table row per joint row`, r); }
  // 2. held: stretching the leg's crank locks it; the machine is unchanged
  const h = await p.evaluate(() => { const before = JSON.stringify(LINK.R.joints); document.querySelector('[data-brk="0"]').click(); const b = LINK.S.batches.slice(-1)[0]; return {st: b.status, pr: b.problems[0], same: JSON.stringify(LINK.R.joints) === before, ghost: document.querySelectorAll('.lk-stage .ghost').length, card: !document.querySelector('.lk-holdcard').hidden}; });
  ok(h.st === 'held' && /locks when the crank reaches \d+°/.test(h.pr) && h.same && h.ghost > 0 && h.card, 'a crank that would lock the leg is held; the rows are unchanged and a red ghost shows where it stops', h);
  const h2 = await p.evaluate(() => { document.querySelector('[data-brk="1"]').click(); return LINK.S.batches.slice(-1)[0]; });
  ok(h2.status === 'held' && /needs exactly two/.test(h2.problems[0]), 'taking away a bar is held: a joint on one bar is not rigid', h2.problems);
  // 3. gate off: it goes in, and the machine can only rock back and forth
  await p.evaluate(() => { document.querySelector('[data-gate]').click(); document.querySelector('[data-brk="0"]').click(); LINK.play(true); }); await p.waitForTimeout(1600);
  const j = await p.evaluate(() => ({jam: LINK.S.jam, deg: LINK.S.deg, open: !document.querySelector('.lk-open').hidden}));
  ok(j.jam && j.deg < j.jam.deg && j.open, 'with the gate off the locking crank goes in, the machine rocks short of where it locks, and the broken check is listed', j);
  await p.evaluate(() => { LINK.play(false); document.querySelector('[data-act=undo]').click(); document.querySelector('[data-gate]').click(); });
  ok(await p.evaluate(() => !LINK.S.jam && JSON.stringify(LINK.R.joints) === JSON.stringify(LINK_ROWS.joints)), 'undo appends the opposite rows and the leg turns freely again');
  // 4. drag a joint: preview first, then a row
  const pt = await p.evaluate(() => { const c = document.querySelector('.lk-stage [data-joint="e"]').getBoundingClientRect(); return [c.x + c.width / 2, c.y + c.height / 2]; });
  await p.mouse.move(pt[0], pt[1]); await p.mouse.down(); await p.mouse.move(pt[0] - 6, pt[1] + 4, {steps: 4});
  const mid = await p.evaluate(() => ({pv: !!LINK.S.preview, txt: document.querySelector('.lk-preview').textContent}));
  await p.mouse.up(); const end = await p.evaluate(() => LINK.S.batches.slice(-1)[0]);
  ok(mid.pv && /turns all the way round|Would be held/.test(mid.txt), 'dragging a joint turns the crank all the way round in preview before anything is written', mid);
  ok(/Move joint e/.test(end.label) && end.ops[0].table === 'joints', 'releasing writes the joint\'s row', end.label);
  // 5. by number: the table cell does the same
  await p.fill('[data-j="g"][data-k="x"]', '-129'); await p.press('[data-j="g"][data-k="x"]', 'Enter'); await p.evaluate(() => document.querySelector('[data-j="g"][data-k="x"]').dispatchEvent(new Event('change', {bubbles: true})));
  ok(await p.evaluate(() => /Set joint g x to -129/.test(LINK.S.batches.slice(-1)[0].label)), 'typing a joint\'s x writes its row through the same gate');
  // 6. sound on: a click per turn
  await p.evaluate(() => { FEEL.setSound(true); LINK.play(true); }); await p.waitForTimeout(2600);
  ok(await p.evaluate(() => LINK.stats.turns > 0 && LINK.stats.sounds > 0), 'with sound on, each full turn clicks'); await p.evaluate(() => { LINK.play(false); FEEL.setSound(false); });
  const dl = await p.evaluate(() => { document.querySelector('[data-act=download]').click(); return LINK.lastDownload; });
  ok(/# joints\nlinkage,joint,x,y,kind\n/.test(dl), 'Download rows writes every table as CSV');
  const themes = await p.evaluate(() => FEEL_ROWS.themes.map(t => t.theme)), failing = [];
  for (const t of themes){ await p.evaluate(t => FEEL.setTheme(t), t); await p.waitForTimeout(250); const a = await p.evaluate(() => FEEL.audit()); if (a.length) failing.push([t, a.slice(0, 2)]); }
  ok(!failing.length, `the contrast audit passes in all ${themes.length} of Studio's themes`, failing);
  await p.setViewportSize({width: 390, height: 844}); await p.waitForTimeout(300);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'a phone gets no sideways scroll');
  const p2 = await (await b.newContext({viewport: {width: 1200, height: 900}, reducedMotion: 'reduce'})).newPage(); await p2.goto('file://' + PAGE); await p2.waitForTimeout(900);
  ok(await p2.evaluate(() => !LINK.S.playing), 'with reduced motion the crank does not turn by itself');
  ok(!errs.length, 'no page errors', errs);
  await b.close(); console.log(`Linkage: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
