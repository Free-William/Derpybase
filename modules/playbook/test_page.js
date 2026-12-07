// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Playbook, checked. It builds the page (and checks that bad rows stop the build, named by the rule that caught them:
// build.py runs gate.js itself, so there is one engine), then in a real browser: every player on show is drawn from
// their frames rows on the clock on show; the two lane flags in Sunday's rows are listed and jump to their moment;
// each ready-made change is held by the rule it breaks and leaves the rows alone, or admitted and written as rows;
// Sunday's recorded rows can't be changed however small the change; with the gate off a broken change goes in and is
// listed; undo writes the opposite rows; dragging a player previews the gate's answer before it commits; the keyboard
// path does the same; the move plays and kicks only with sound on; less motion stops it playing by itself; contrast
// passes in every theme; a phone gets no sideways scroll.
// Run: node modules/playbook/test_page.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const HERE = __dirname, PAGE = path.join(HERE, 'playbook.html'), BUILD = path.join(HERE, 'build.py');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 400) : '')); } };

const built = spawnSync('python3', [BUILD], {encoding: 'utf-8'});
ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes playbook.html from the rows', built.stdout + built.stderr);
ok(/2 flag\(s\)/.test(built.stdout), 'the build counts the two flags in the rows as shipped (lanes on Sunday)', built.stdout);
const BAD = [
  ['frames', s => s.replace(/^plan,20,k10,([0-9.]+),/m, (m, x) => `plan,20,k10,${(+x + 9).toFixed(2)},`), /\[top_speed\]/, 'a player who would have to sprint 18 m/s'],
  ['frames', s => s.replace(/^plan,12,k2,([0-9.]+),([0-9.]+)$/m, 'plan,12,k2,$1,80'), /\[on_pitch\]|\[top_speed\]/, 'a player 12 m beyond the touchline'],
  ['frames', s => s.replace(/^plan,7,k8,.*\n/m, ''), /\[every_tick\]/, 'a player missing a frame'],
  ['frames', s => s.replace(/^(actual,3,)k11,/m, '$1k12,'), /\[known_player\]/, 'a frame for a player nobody has heard of'],
  ['frames', s => s.replace(/^plan,0,k1,6\.0?,/m, 'plan,0,k1,six,'), /must be numbers/, 'a position that is not a number'],
  ['clocks', s => s.replace('2026-12-06T16:10', 'Sunday'), /not a stamp/, 'a recorded_at that is not a timestamp'],
  ['teams', s => s.replace('#1d4ed8', 'blue'), /not #rrggbb/, 'a team colour that is not #rrggbb'],
];
for (const [table, edit, says, name] of BAD){
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pb-')); fs.cpSync(path.join(HERE, 'rows'), dir, {recursive: true});
  const f = path.join(dir, table + '.csv'), before = fs.readFileSync(f, 'utf-8'), after = edit(before); const out = path.join(dir, 'out.html');
  fs.writeFileSync(f, after); const r = spawnSync('python3', [BUILD], {encoding: 'utf-8', env: Object.assign({}, process.env, {PB_ROWS: dir, PB_OUT: out})});
  ok(before !== after && r.status !== 0 && !fs.existsSync(out) && says.test(r.stdout + r.stderr), 'the build refuses ' + name, [before === after, (r.stdout + r.stderr).slice(0, 300)]);
}

(async () => {
  const b = await chromium.launch(), p = await (await b.newContext({viewport: {width: 1440, height: 1000}})).newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.addInitScript(() => { window.__audio = 0; const A = window.AudioContext; window.AudioContext = function(){ window.__audio++; return new A(); }; });
  await p.goto('file://' + PAGE); await p.waitForTimeout(300);
  await p.evaluate(() => { PB.play(false); PB.S.tick = 23; PB.renderAll(); });
  // 1. drawn from the rows, on the clock on show
  const d = await p.evaluate(() => { const g = [...document.querySelectorAll('.pb-pitch g.pl')], f = PB.R.frames;
    const off = g.filter(e => { const r = f.find(x => x.clock === 'actual' && x.tick === '23' && x.player === e.dataset.p); const m = /translate\(([-0-9.]+),([-0-9.]+)\)/.exec(e.getAttribute('transform'));
      return !r || Math.abs(+m[1] - +r.x) > .01 || Math.abs(+m[2] - +r.y) > .01; }).map(e => e.dataset.p);
    return {n: g.length, want: PB.R.players.length, off, ghosts: document.querySelectorAll('.pb-pitch .ghost').length}; });
  ok(d.n === d.want && !d.off.length, 'every player stands where their Sunday frame row at this tick puts them', d);
  ok(d.ghosts === d.want, 'with both clocks on show, every player also has a chalk ring at Tuesday\'s position', d);
  await p.click('[data-view=plan]');
  const pl = await p.evaluate(() => ({chalk: document.querySelector('.pb-pitch').classList.contains('chalk'), x: document.querySelectorAll('.pb-pitch .chalkmark').length,
    k9: document.querySelector('.pb-pitch g.pl[data-p=k9]').getAttribute('transform'), row: PB.R.frames.find(x => x.clock === 'plan' && x.tick === '23' && x.player === 'k9')}));
  ok(pl.chalk && pl.x === 22 && pl.k9.includes(String(+pl.row.x)), 'Tuesday plan: a chalkboard of Xs and Os from the plan rows', pl);
  ok(await p.evaluate(() => !FEEL.sound && window.__audio === 0), 'sound is off and no audio starts on its own');
  const share = await p.evaluate(() => document.querySelector('.pb-share').textContent);
  ok(/Kestrels reach \d+% of the pitch first/.test(share), 'pitch control is shown as a share of the pitch', share);
  // 2. the flags: two lanes on Sunday, listed; a click jumps to the moment and rings the defender
  const fl = await p.evaluate(() => [...document.querySelectorAll('.pb-flags button')].map(b => b.textContent));
  ok(fl.length === 2 && fl.every(t => /^Sunday tracking: the pass/.test(t)) && /Herons 5 \(LB\)/.test(fl[0]), 'the rules notice two passes on Sunday that ran through a defender, and none on Tuesday', fl);
  const jump = await p.evaluate(() => { document.querySelector('.pb-flags button').click(); return {view: PB.S.view, tick: PB.S.tick, ring: document.querySelectorAll('.pb-pitch .blocker').length, lane: document.querySelectorAll('.pb-pitch .lane').length}; });
  ok(jump.view === 'actual' && jump.tick === 24 && jump.ring === 1 && jump.lane === 1, 'clicking a flag shows Sunday at that pass, with the lane and the defender in it marked', jump);
  // 3. ready-made changes: held by the rule they break, rows untouched; or admitted
  const want = {p2: 'top_speed', p3: 'record_is_kept', p4: 'on_pitch'};
  for (const [id, rule] of Object.entries(want)){
    const r = await p.evaluate(([id, rule]) => { const before = JSON.stringify(PB.R.frames); document.querySelector(`[data-prop=${id}]`).click(); const b = PB.S.batches[PB.S.batches.length - 1];
      const c = Playbook.check(PB.R, b.ops);
      return {st: b.status, same: JSON.stringify(PB.R.frames) === before, has: c.held.some(x => x.rule === rule), card: !document.querySelector('.pb-holdcard').hidden,
        x: document.querySelectorAll('.pb-pitch .x').length, path: document.querySelectorAll('.pb-pitch .pv.bad').length}; }, [id, rule]);
    ok(r.st === 'held' && r.same && r.has && r.card && r.path === 1 && (r.x >= 1 || rule === 'record_is_kept'), `"${id}" is held by ${rule}; the rows are unchanged; the path it would take is drawn amber`, r); }
  const r1 = await p.evaluate(() => { document.querySelector('[data-prop=p1]').click(); const b = PB.S.batches[PB.S.batches.length - 1];
    return {st: b.status, n: b.ops.length, x: PB.R.frames.find(f => f.clock === 'plan' && f.tick === '18' && f.player === 'k9').x, was: window.PB_ROWS.frames.find(f => f.clock === 'plan' && f.tick === '18' && f.player === 'k9').x,
      act: JSON.stringify(PB.R.frames.filter(f => f.clock === 'actual')) === JSON.stringify(window.PB_ROWS.frames.filter(f => f.clock === 'actual'))}; });
  ok(r1.st === 'admitted' && r1.n > 10 && Math.abs(r1.x - r1.was - 3) < .01 && r1.act, 'a change that keeps every rule is admitted as rewritten plan rows; Sunday\'s rows are untouched', r1);
  // 4. the record is kept even with a tiny change, and even with the gate off it is still written down as broken
  const r2 = await p.evaluate(() => { const ops = Playbook.brush(PB.R, 'actual', 'k5', 10, .5, 0); const c = Playbook.check(PB.R, ops); return c.held.map(x => x.rule); });
  ok(r2.length === 1 && r2[0] === 'record_is_kept', 'moving a Sunday player half a metre is held by record_is_kept', r2);
  // 5. gate off: the teleporting striker goes in and is listed
  const r3 = await p.evaluate(() => { document.querySelector('[data-gate]').click(); document.querySelector('[data-prop=p2]').click(); return {st: PB.S.batches[PB.S.batches.length - 1].status, open: document.querySelector('.pb-open').textContent}; });
  ok(r3.st === 'admitted' && /nobody runs faster than 11 m\/s/.test(r3.open), 'with the gate off a broken change goes in and the broken rule is listed', r3);
  // 6. undo twice: back to the rows as shipped
  await p.evaluate(() => { document.querySelector('[data-act=undo]').click(); document.querySelector('[data-act=undo]').click(); document.querySelector('[data-gate]').click(); });
  ok(await p.evaluate(() => JSON.stringify(PB.R.frames) === JSON.stringify(window.PB_ROWS.frames) && PB.S.batches.slice(-1)[0].undo && document.querySelector('.pb-open').hidden), 'undo appends the opposite rows, back to the rows as shipped');
  // 7. drag a player: a small drag passes, a big one is previewed as held, and nothing is written until release
  await p.click('[data-view=plan]'); await p.evaluate(() => { PB.S.tick = 20; PB.renderAll(); });
  const at = await p.evaluate(() => { const g = document.querySelector('.pb-pitch g.pl[data-p=k11]').getBoundingClientRect(); const m = document.querySelector('.pb-pitch').getScreenCTM(); return {x: g.x + g.width / 2, y: g.y + g.height / 2, px: m.a}; });
  await p.mouse.move(at.x, at.y); await p.mouse.down(); await p.mouse.move(at.x + at.px * 3, at.y, {steps: 4}); await p.waitForTimeout(60);
  const small = await p.evaluate(() => ({pv: !!PB.S.preview, bad: PB.S.preview && PB.S.preview.check.held.length, txt: document.querySelector('.pb-preview').textContent, n: PB.S.batches.length}));
  await p.mouse.move(at.x + at.px * 3, at.y - at.px * 24, {steps: 6}); await p.waitForTimeout(60);
  const big = await p.evaluate(() => ({bad: PB.S.preview && PB.S.preview.check.held.length, txt: document.querySelector('.pb-preview').textContent, amber: document.querySelectorAll('.pb-pitch .pv.bad').length, n: PB.S.batches.length}));
  await p.mouse.up(); const end = await p.evaluate(() => PB.S.batches.slice(-1)[0]);
  ok(small.pv && !small.bad && /passes every rule/.test(small.txt), 'a small drag is previewed as passing every rule', small);
  ok(big.bad > 0 && /Would be held/.test(big.txt) && big.amber === 1 && big.n === small.n, 'a big drag is previewed as held, drawn amber, and nothing is written while dragging', big);
  ok(end.status === 'held' && /Kestrels 11/.test(end.label), 'releasing the big drag proposes it, and the gate holds it', end.label);
  // 8. keyboard: pick a player, nudge twice, Propose
  await p.selectOption('[data-mplayer]', 'k8'); await p.click('[data-nudge="1,0"]'); await p.click('[data-nudge="1,0"]');
  const kb = await p.evaluate(() => document.querySelector('.pb-preview').textContent); await p.click('[data-act=propose]');
  const kb2 = await p.evaluate(() => PB.S.batches.slice(-1)[0]);
  ok(/passes every rule/.test(kb) && kb2.status === 'admitted' && /Kestrels 8 \(CM\) moved 2 m/.test(kb2.label), 'the same by keyboard: nudge, preview, then Propose writes it', [kb, kb2.label]);
  // arrow keys on the pitch itself
  await p.focus('.pb-pitch'); await p.keyboard.press('ArrowUp'); await p.keyboard.press('ArrowUp');
  ok(await p.evaluate(() => PB.S.preview && PB.S.preview.dy === -2 && PB.S.preview.player === 'k8'), 'arrow keys on the pitch nudge the chosen player');
  await p.keyboard.press('Enter'); ok(await p.evaluate(() => /moved 2 m/.test(PB.S.batches.slice(-1)[0].label)), 'Enter on the pitch proposes the nudge');
  // 9. the move plays; kicks are heard only with sound on
  await p.evaluate(() => { PB.S.view = 'actual'; PB.seek(0); PB.S.tick = 0; PB.play(true); }); await p.waitForTimeout(1600);
  const c1 = await p.evaluate(() => ({t: PB.S.tick, k: PB.stats.kicks})); ok(c1.t >= 2 && c1.k === 0, 'the move plays, and no kick sounds while sound is off', c1);
  await p.evaluate(() => { PB.play(false); FEEL.setSound(true); PB.S.tick = 0; PB.play(true); }); await p.waitForTimeout(5200);
  ok(await p.evaluate(() => PB.stats.kicks > 0), 'with sound on, each pass is a kick'); await p.evaluate(() => { PB.play(false); FEEL.setSound(false); });
  // 10. the drift panel is the distance between the two clocks' rows
  const dr = await p.evaluate(() => { PB.S.tick = 30; PB.renderAll(); const b = document.querySelector('.pb-driftlist button'); const p = b.dataset.sel;
    const a = PB.R.frames.find(f => f.clock === 'actual' && f.tick === '30' && f.player === p), q = PB.R.frames.find(f => f.clock === 'plan' && f.tick === '30' && f.player === p);
    return {shown: b.querySelector('.m').textContent, want: Math.hypot(a.x - q.x, a.y - q.y).toFixed(1) + ' m'}; });
  ok(dr.shown === dr.want, 'plan against match shows each player\'s distance between the two clocks\' rows', dr);
  // 11. download is the rows
  const dl = await p.evaluate(() => { document.querySelector('[data-act=download]').click(); return PB.lastDownload; });
  ok(/# frames\nclock,tick,player,x,y\n/.test(dl) && /# clocks\n/.test(dl) && /# rules\n/.test(dl), 'Download rows writes every table as CSV');
  // 12. contrast in every theme; phone
  const themes = await p.evaluate(() => FEEL_ROWS.themes.map(t => t.theme)), failing = [];
  for (const t of themes){ await p.evaluate(t => FEEL.setTheme(t), t); await p.waitForTimeout(250); const a = await p.evaluate(() => FEEL.audit()); if (a.length) failing.push([t, a.slice(0, 2)]); }
  ok(!failing.length, `the contrast audit passes in all ${themes.length} of Studio's themes`, failing);
  await p.setViewportSize({width: 390, height: 844}); await p.waitForTimeout(300);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'a phone gets no sideways scroll');
  // 13. less motion: the move does not play by itself
  const p2 = await (await b.newContext({viewport: {width: 1200, height: 900}, reducedMotion: 'reduce'})).newPage(); await p2.goto('file://' + PAGE); await p2.waitForTimeout(900);
  ok(await p2.evaluate(() => !PB.S.playing && PB.S.tick === 23), 'with reduced motion the move does not play by itself; it opens at the first lane flag');
  ok(!errs.length, 'no page errors', errs);
  await b.close(); console.log(`Playbook: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
