// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Railway, checked. It builds the page (and checks that bad rows stop the build, named by the rule that caught them:
// build.py runs gate.js itself, so there is one engine), then in a real browser: every train is drawn from its stops
// rows; each ready-made change is held by the rule it breaks and leaves the timetable alone, or admitted and written
// as rows; with the gate off a broken change goes in and is listed; undo writes the opposite rows; dragging a line
// previews the gate's answer before it commits; the keyboard path does the same; the clock moves the trains and
// chimes only with sound on; less motion stops the clock running by itself; contrast passes in every theme; a phone
// gets no sideways scroll.
// Run: node modules/railway/test_page.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const HERE = __dirname, PAGE = path.join(HERE, 'railway.html'), BUILD = path.join(HERE, 'build.py');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 400) : '')); } };

const built = spawnSync('python3', [BUILD], {encoding: 'utf-8'});
ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes railway.html from the rows', built.stdout + built.stderr);
const BAD = [
  ['stops', s => s.replace('X1,2,wren,06:12,06:12,0', 'X1,2,wren,06:08,06:08,0'), /\[speed_limit\]/, 'a run faster than the service may go'],
  ['stops', s => s.replace('X1,3,kettle', 'X1,3,mallow'), /\[on_the_line\]/, 'a train jumping between stations that are not neighbours'],
  ['stops', s => s.replace('X1,1,ashby', 'X1,1,atlantis'), /\[known_station\]/, 'a stop at a station that does not exist'],
  ['stops', s => s.replace('X1,1,ashby,06:05,06:05', 'X1,1,ashby,06:05,06:01'), /\[in_order\]/, 'a train leaving before it arrives'],
  ['stops', s => s.replace('X1,1,ashby,06:05', 'X1,1,ashby,6:5'), /not a time/, 'a time that is not HH:MM'],
  ['segments', s => s.replace('kettle,mallow,1', 'kettle,mallow,3'), /tracks must be 1 or 2/, 'three tracks'],
  ['trains', s => s.replace('X1,Express 1,express', 'X1,Express 1,bullet'), /\[known_service\]/, 'a train of a service that does not exist'],
];
for (const [table, edit, says, name] of BAD){
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'rail-')); fs.cpSync(path.join(HERE, 'rows'), dir, {recursive: true});
  const f = path.join(dir, table + '.csv'), before = fs.readFileSync(f, 'utf-8'), after = edit(before); const out = path.join(dir, 'out.html');
  fs.writeFileSync(f, after); const r = spawnSync('python3', [BUILD], {encoding: 'utf-8', env: Object.assign({}, process.env, {RAIL_ROWS: dir, RAIL_OUT: out})});
  ok(before !== after && r.status !== 0 && !fs.existsSync(out) && says.test(r.stdout + r.stderr), 'the build refuses ' + name, (r.stdout + r.stderr).slice(0, 300));
}

(async () => {
  const b = await chromium.launch(), p = await (await b.newContext({viewport: {width: 1440, height: 1000}})).newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.addInitScript(() => { window.__audio = 0; const A = window.AudioContext; window.AudioContext = function(){ window.__audio++; return new A(); }; });
  await p.goto('file://' + PAGE); await p.waitForTimeout(300); await p.evaluate(() => RAIL.play(false));
  // 1. drawn from the rows
  const d = await p.evaluate(() => ({lines: document.querySelectorAll('.rl-marey polyline.train').length, trains: RAIL.R.trains.length, pts: [...document.querySelectorAll('.rl-marey g.t')].map(g => [g.dataset.train, g.querySelector('.train').getAttribute('points').split(' ').length]),
    want: RAIL.R.trains.map(t => [t.train, RAIL.R.stops.filter(s => s.train === t.train).reduce((n, s) => n + (s.arrive === s.depart ? 1 : 2), 0)])}));
  ok(d.lines === d.trains && JSON.stringify(d.pts) === JSON.stringify(d.want), 'one line per train, one point per arrival and departure in stops.csv', d);
  ok(await p.evaluate(() => document.querySelectorAll('.rl-marey .single').length === RAIL.R.segments.filter(s => s.tracks === '1').length), 'one hatched band per single-track segment');
  ok(await p.evaluate(() => !FEEL.sound && window.__audio === 0), 'sound is off and no audio starts on its own');
  // 2. the ready-made changes: four held by the rule they break, one admitted
  const want = {p1: 'head_on', p2: 'platforms', p3: 'no_overtaking', p4: 'speed_limit'};
  for (const [id, rule] of Object.entries(want)){
    const r = await p.evaluate(([id, rule]) => { const before = JSON.stringify(RAIL.R.stops); document.querySelector(`[data-prop=${id}]`).click(); const b = RAIL.S.batches[RAIL.S.batches.length - 1];
      const rules = RailGate.problems(Object.assign({}, RAIL.R, {stops: RAIL.R.stops.map(s => { const o = b.ops.find(x => x.old.train === s.train && x.old.seq === s.seq); return o ? o.row : s; })})).map(x => x.rule);
      return {st: b.status, same: JSON.stringify(RAIL.R.stops) === before, has: rules.includes(rule), card: !document.querySelector('.rl-holdcard').hidden, x: document.querySelectorAll('.rl-marey .x').length}; }, [id, rule]);
    ok(r.st === 'held' && r.same && r.has && r.card && r.x >= 2, `"${id}" is held by ${rule}; the timetable is unchanged; a ✕ marks the place`, r); }
  const r5 = await p.evaluate(() => { document.querySelector('[data-prop=p5]').click(); const b = RAIL.S.batches[RAIL.S.batches.length - 1]; return {st: b.status, dep: RAIL.R.stops.find(s => s.train === 'X1' && s.seq === '2').depart, n: b.ops.length, was: document.querySelectorAll('.rl-marey .was').length}; });
  ok(r5.st === 'admitted' && r5.dep === '06:15' && r5.n === 7 && r5.was === 1, 'a change that keeps every rule is admitted as 7 rewritten stop rows, with the old line kept faintly beside it', r5);
  // 3. gate off: the head-on goes in, and is listed
  const r6 = await p.evaluate(() => { document.querySelector('[data-gate]').click(); document.querySelector('[data-prop=p1]').click(); return {st: RAIL.S.batches[RAIL.S.batches.length - 1].status, open: document.querySelector('.rl-open').textContent}; });
  ok(r6.st === 'admitted' && /would/.test(r6.open), 'with the gate off a broken change goes in and the broken rule is listed', r6);
  // 4. undo twice: back to the rows as shipped
  const shipped = await p.evaluate(() => JSON.stringify(window.RAIL_ROWS.stops));
  await p.evaluate(() => { document.querySelector('[data-act=undo]').click(); document.querySelector('[data-act=undo]').click(); document.querySelector('[data-gate]').click(); });
  ok(await p.evaluate(s => JSON.stringify(RAIL.R.stops) === s && RAIL.S.batches.slice(-1)[0].undo, shipped), 'undo appends the opposite rows, back to the timetable as shipped');
  // 5. drag a line: preview while dragging, propose on release
  const pt = await p.evaluate(() => { const s = RAIL.R.stops.find(x => x.train === 'X2' && x.seq === '1'); const svg = document.querySelector('.rl-marey'), m = svg.getScreenCTM();
    const vb = (x, y) => { const q = svg.createSVGPoint(); q.x = x; q.y = y; const r = q.matrixTransform(m); return [r.x, r.y]; };
    const T0 = Math.min(...RAIL.R.stops.flatMap(x => [RailGate.mins(x.arrive)])) ; return {g: vb(150 + (RailGate.mins(s.depart) - Math.floor(T0 / 30) * 30) / (Math.ceil(Math.max(...RAIL.R.stops.map(x => RailGate.mins(x.arrive))) / 30) * 30 - Math.floor(T0 / 30) * 30) * (1000 - 150 - 18), 24 + 70 / 70 * (470 - 24 - 30)), px: m.a}; });
  await p.mouse.move(pt.g[0], pt.g[1] - 1); await p.mouse.down(); await p.mouse.move(pt.g[0] + pt.px * 12, pt.g[1] - 1, {steps: 6}); await p.waitForTimeout(100);
  const mid = await p.evaluate(() => ({pv: !!RAIL.S.preview, m: RAIL.S.preview && RAIL.S.preview.m, ghost: document.querySelectorAll('.rl-marey .ghost').length, txt: document.querySelector('.rl-preview').textContent}));
  await p.mouse.up(); const end = await p.evaluate(() => RAIL.S.batches.slice(-1)[0]);
  ok(mid.pv && mid.m > 0 && mid.ghost >= 1 && /Would be held|passes/.test(mid.txt), 'dragging a line shows the gate\'s answer before anything is written', mid);
  ok(end && /held|sooner/.test(end.label) && end.ops[0].old.train === 'X2', 'releasing the drag proposes the change as rows', end && end.label);
  // 6. keyboard path: pick a train and a station, + three times, Propose
  await p.selectOption('[data-dtrain]', 'X1'); await p.selectOption('[data-dstop]', '2');
  for (let i = 0; i < 3; i++) await p.click('[data-dmin="1"]');
  const kb = await p.evaluate(() => document.querySelector('.rl-preview').textContent); await p.click('[data-act=propose]');
  const kb2 = await p.evaluate(() => RAIL.S.batches.slice(-1)[0]);
  ok(/passes every rule/.test(kb) && kb2.status === 'admitted' && /Express 1 held 3 min at Wren Hollow/.test(kb2.label), 'the same change by keyboard: preview, then Propose writes it', [kb, kb2.label]);
  // 7. the clock moves trains, and chimes only with sound on
  await p.evaluate(() => { RAIL.S.t = 395; RAIL.play(true); }); await p.waitForTimeout(700); const c1 = await p.evaluate(() => ({t: RAIL.S.t, ch: RAIL.stats.chimes, trains: document.querySelectorAll('.rl-map .tr').length}));
  ok(c1.t > 395 && c1.trains > 0 && c1.ch === 0, 'the clock runs, the line shows trains, and no chime plays while sound is off', c1);
  await p.evaluate(() => { RAIL.play(false); FEEL.setSound(true); RAIL.S.t = 395; RAIL.play(true); }); await p.waitForTimeout(1500);
  ok(await p.evaluate(() => RAIL.stats.chimes > 0), 'with sound on, departures chime'); await p.evaluate(() => { RAIL.play(false); FEEL.setSound(false); });
  // 8. download is the rows
  const dl = await p.evaluate(() => { document.querySelector('[data-act=download]').click(); return RAIL.lastDownload; });
  ok(/# stops\ntrain,seq,station,arrive,depart,stops\n/.test(dl) && /# rules\n/.test(dl), 'Download rows writes every table as CSV');
  // 9. contrast in every theme; phone
  const themes = await p.evaluate(() => FEEL_ROWS.themes.map(t => t.theme)), failing = [];
  for (const t of themes){ await p.evaluate(t => FEEL.setTheme(t), t); await p.waitForTimeout(250); const a = await p.evaluate(() => FEEL.audit()); if (a.length) failing.push([t, a.slice(0, 2)]); }
  ok(!failing.length, `the contrast audit passes in all ${themes.length} of Studio's themes`, failing);
  await p.setViewportSize({width: 390, height: 844}); await p.waitForTimeout(300);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'a phone gets no sideways scroll');
  // 10. less motion: the clock does not start by itself
  const p2 = await (await b.newContext({viewport: {width: 1200, height: 900}, reducedMotion: 'reduce'})).newPage(); await p2.goto('file://' + PAGE); await p2.waitForTimeout(900);
  ok(await p2.evaluate(() => !RAIL.S.playing && RAIL.stats.frames === 0), 'with reduced motion the morning does not run by itself');
  ok(!errs.length, 'no page errors', errs);
  await b.close(); console.log(`Railway: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
