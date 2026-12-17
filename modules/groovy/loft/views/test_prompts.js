// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy built by talking (receipt/talk), checked in a real browser: the Prompts panel shows the asks as they were
// written down; replaying them from the empty studio lands each as one edit and ends at exactly the rows the run left
// (receipt/state); Undo walks the prompts back; proposed rows that break a rule are refused in words and change
// nothing; the built song sounds; less motion gets no typing.
// Run: node modules/groovy/loft/views/test_prompts.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const LOFTDIR = path.join(__dirname, '..'), RC = path.join(LOFTDIR, 'receipt', 'talk'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'prompts-test-')), PAGE = path.join(TMP, 'loft.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };

(async () => {
  const built = spawnSync('python3', [path.join(LOFTDIR, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes the page with the run inside', built.stdout + built.stderr);
  if (!fs.existsSync(PAGE)){ console.log(`${pass} passed, ${fail} failed`); process.exit(1); }
  const words = fs.readFileSync(path.join(RC, 'prompts.md'), 'utf-8').replace(/\s+/g, ' ');
  const browser = await chromium.launch(), errs = [];
  const open = async o => { const c = await browser.newContext(o || {viewport: {width: 1440, height: 900}}), p = await c.newPage(); p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto('file://' + PAGE); await p.waitForFunction(() => window.LOFT && document.querySelector('.lf-app[data-ready]')); return p; };
  let p = await open(); const E = (f, a) => p.evaluate(f, a);
  const count = () => E(() => { const o = {}; Object.keys(LOFT.COLS).forEach(t => o[t] = LOFT.R[t].length); return o; });
  const shipped = await count();

  // ---- the panel shows the prompts as written
  await E(() => LOFT.openPanel('prompts'));
  const cards = await E(() => [...document.querySelectorAll('.pb-list li:not(.pb-kitcard)')].map(li => ({n: li.dataset.step, title: li.querySelector('h3').textContent, words: li.querySelector('.pb-words').textContent, rows: li.querySelector('.pb-rows').textContent})));
  ok(cards.length === 17 && cards.every((c, i) => +c.n === i + 1), 'the Prompts panel lists the seventeen asks in order', cards.map(c => c.n));
  ok(cards.every(c => words.includes(c.words)), 'each card shows its prompt word for word as receipt/talk/prompts.md has it', cards.filter(c => !words.includes(c.words)).map(c => c.n));
  ok(cards.every(c => /accepted on try \d/.test(c.rows) && /^\+ \d+ /.test(c.rows)), 'each card says what rows landed and on which try', cards.map(c => c.rows));
  ok(await E(() => /not/.test(document.querySelector('.pb-intro .lf-hint').textContent) && /does not call a model/.test(document.querySelector('.pb-intro').textContent)), 'the panel says what the replay is not');
  const disk = fs.readdirSync(path.join(RC, 'steps')).filter(f => /^\d\d\.json$/.test(f)).map(f => JSON.parse(fs.readFileSync(path.join(RC, 'steps', f), 'utf-8')));
  ok(disk.length === 17 && disk.every(d => d.ops && d.tries.length && d.tries[d.tries.length - 1].refused === null) && !fs.readdirSync(path.join(RC, 'steps')).some(f => /try/.test(f)), 'every step on disk was accepted, with its tries kept and no try left over');

  // ---- the start is a plain studio: nothing about music, and the shell says so because the panels are rows
  ok(await E(() => LOFT.build.run({fast: true, to: -1})), 'the replay can stop at the plain studio');
  const bare = await E(() => ({rows: Object.keys(LOFT.COLS).filter(t => LOFT.R[t].length), tabs: [...document.querySelectorAll('.lf-tabs [role=tab]')].map(b => b.textContent), main: [...document.querySelectorAll('.lf-main [data-panel]')].map(s => s.dataset.panel), left: document.querySelectorAll('.lf-left [data-panel]').length,
    transport: getComputedStyle(document.querySelector('.lf-transport')).display, logo: document.querySelector('header .logo').textContent, bad: LOFT.problems(LOFT.R).length, at: LOFT.build.at}));
  ok(bare.rows.join() === 'panels' && bare.tabs.join() === 'Prompts' && bare.main.join() === 'rows' && bare.left === 0 && bare.transport === 'none' && /plain studio/.test(bare.logo) && !/Groovy/.test(bare.logo) && bare.bad === 0 && bare.at === 0, 'the plain studio has two panels, no other row, no transport and no music panel', bare);
  ok(await E(() => LOFT.build.run({fast: true, to: 0})), 'the kit lands on the plain studio');
  const kit = await E(() => ({tabs: [...document.querySelectorAll('.lf-tabs [role=tab]')].map(b => b.textContent), main: [...document.querySelectorAll('.lf-main [data-panel]')].map(s => s.dataset.panel), left: document.querySelectorAll('.lf-left [data-panel]').length, transport: getComputedStyle(document.querySelector('.lf-transport')).display, logo: document.querySelector('header .logo').textContent, head: LOFT.history.head, label: LOFT.history.groups[0].label}));
  const emptyDir = path.join(RC, 'empty'), kitRows = await count(), lines = t => fs.existsSync(path.join(emptyDir, t + '.csv')) ? fs.readFileSync(path.join(emptyDir, t + '.csv'), 'utf-8').trim().split('\n').length - 1 : null;
  ok(kit.tabs.join() === 'Rows,Prompts' && kit.main.join() === '' && kit.left === 0 && kit.transport !== 'none' && /Groovy/.test(kit.logo) && kit.head === 1 && kit.label === 'The music kit', 'the kit is one edit: the sounds and the transport arrive, and no music panel does, because nobody has asked for one', kit);
  ok(['tracks', 'clips', 'routes', 'inserts', 'instruments', 'automation', 'strips', 'rules', 'controls', 'panels'].every(t => kitRows[t] === lines(t)) && kitRows.sounds === shipped.sounds, 'after the kit the studio is exactly the empty studio the prompts were run on', kitRows);

  // ---- one prompt from the empty studio
  ok(await E(() => LOFT.build.run({fast: true, to: 1})), 'replaying up to prompt 1 runs');
  const one = await count();
  ok(one.strips === 10 && one.routes === 9 && one.tracks === 9 && one.clips === 0 && one.instruments === 0 && one.panels === 3 && one.sounds === shipped.sounds && one.rules === shipped.rules, 'after ask 1 there is somewhere to lay loops out (an Arrange panel, a track and a strip per sound) and no clips, mixer panel or instrument yet', one);
  ok(await E(() => LOFT.history.head === 2 && LOFT.history.groups[1].label === 'Ask 1: A workstation' && !!document.querySelector('.lf-main #lf-arrange')), 'the ask is one edit, named for the ask, and the panel it asked for is drawn');
  ok(await E(() => document.querySelectorAll('.pb-done').length === 2 && document.querySelector('.pb-next').dataset.step === '2'), 'the list marks what has landed and what is next');

  // ---- all of them: exactly the rows the run left
  ok(await E(() => LOFT.build.run({fast: true})), 'replaying every ask runs');
  const csv = await E(() => { const o = {}; Object.keys(LOFT.COLS).forEach(t => o[t] = LOFT.toCSV(t)); return o; });
  const differ = Object.keys(csv).filter(t => fs.readFileSync(path.join(RC, 'state', t + '.csv'), 'utf-8') !== csv[t]);
  ok(!differ.length, 'the replay ends at exactly the rows the run left in receipt/state', differ);
  ok(await E(() => LOFT.history.head === 18 && LOFT.history.groups.slice(1).every((g, i) => g.label.indexOf('Ask ' + (i + 1) + ':') === 0)), 'the kit and seventeen asks are eighteen edits');
  ok(await E(() => LOFT.problems(LOFT.R).length === 0), 'the built studio breaks no rule');
  const snd = await E(async () => { let n = 0; for (let a = 0; a < 32 * 16; a++) n += LOFT.notesAt(a).length; const b = await LOFT.render({fromBar: 21, toBar: 21, tail: .3}), d = b.getChannelData(0); let s = 0, pk = 0; for (let i = 0; i < d.length; i++){ s += d[i] * d[i]; pk = Math.max(pk, Math.abs(d[i])); } return {n, rms: Math.sqrt(s / d.length), pk}; });
  ok(snd.n > 900 && snd.rms > .02 && snd.pk < 1, 'the song the prompts built plays notes and renders real, unclipped sound', snd);
  const tabs = await E(async () => { const bad = []; for (const t of ['browser', 'arrange', 'mixer', 'instrument', 'insight', 'balls', 'rows', 'prompts']){ LOFT.openPanel(t); await new Promise(r => setTimeout(r, 250)); if (!document.getElementById('lf-' + t).textContent.trim()) bad.push(t); } return bad; });
  ok(!tabs.length, 'every panel that was asked for draws the built studio', tabs);
  const lay = await E(() => ({main: [...document.querySelectorAll('.lf-main [data-panel]')].map(s => s.dataset.panel), tabs: [...document.querySelectorAll('.lf-tabs [role=tab]')].map(b => b.dataset.tab), routing: !!LOFT.find('panels', {panel: 'routing'}), left: [...document.querySelectorAll('.lf-left [data-panel]')].map(s => s.dataset.panel), mains: LOFT.all('panels', {area: 'main'}).length}));
  ok(lay.mains === 5 && lay.main.join() === 'arrange' && ['mixer', 'instrument', 'insight', 'balls'].every(t => lay.tabs.includes(t)) && !lay.routing && lay.left.join() === 'browser', 'five answers put their panel in the main area: the first by order keeps it and the others tab below; the routing panel the person sent back is gone and the browser they asked for is at the left', lay);

  // ---- proposed rows are held to the rules: refused in words, nothing changes (the known-bad cases)
  const refuse = async (ops, says, name) => { const before = JSON.stringify(await count()), r = await E(o => LOFT.propose(o, 'bad'), ops), after = JSON.stringify(await count()); ok(!r.ok && says.test(r.why.join(' ')) && before === after && await E(() => LOFT.history.head === 18), 'an answer may not ' + name + ': refused in words, nothing changes', r); };
  await refuse({add: [{table: 'routes', row: {from: 'kick', to: 'nowhere', kind: 'send', amount: '0.2'}}]}, /nowhere/, 'route to a strip that is not there');
  await refuse({add: [{table: 'clips', row: {clip: 'zz', track: 'kick', pattern: 'groove', bar: '9', bars: '4', mute: '0'}}]}, /overlap/i, 'lay a clip over another');
  await refuse({add: [{table: 'clips', row: {clip: 'zz', track: 'kick'}}]}, /lacks pattern/, 'leave columns out');
  await refuse({add: [{table: 'plugins', row: {id: 'x'}}]}, /no table called plugins/, 'invent a table');
  await refuse({set: [{table: 'strips', where: {strip: 'kick'}, to: {level: '3'}}]}, /level/, 'turn a level past its range');
  await refuse({remove: [{table: 'strips', where: {strip: 'master'}}]}, /master/, 'remove the master');
  await refuse({set: [{table: 'strips', where: {strip: 'cowbell'}, to: {level: '.5'}}]}, /no strips row matches/, 'change a row that is not there');

  // ---- Undo walks the prompts back to the empty studio; the shipped song comes back
  // ---- by hand: each move shows as the row it changes, while it is made and once it is an edit
  await E(() => LOFT.build.handsOn());
  const lvl = await E(() => LOFT.find('strips', {strip: 'kick'}).level), was = lvl.replace('.', '\\.');
  const live = await E(() => { LOFT.begin(); LOFT.find('strips', {strip: 'kick'}).level = '0.4'; LOFT.live(['strips']); const b = document.querySelector('.pb-bar'), o = {text: b.querySelector('.pb-land').textContent, live: b.classList.contains('pb-live'), head: LOFT.history.head}; LOFT.commit('Kick level 0.4'); o.after = b.querySelector('.pb-land').textContent; o.live2 = b.classList.contains('pb-live'); o.head2 = LOFT.history.head; return o; });
  ok(new RegExp('strips · .*kick.*: level ' + was + ' → 0\\.4').test(live.text) && live.live && live.head === 18, 'while a fader moves the bar shows the row and column it is changing', live);
  ok(new RegExp('Kick level 0\\.4 {2}= {2}strips · .*level ' + was + ' → 0\\.4').test(live.after) && !live.live2 && live.head2 === 19, 'when it is let go the bar shows the one edit it became', live);
  const refusedHand = await E(() => { LOFT.edit('bad', R => { R.strips.find(s => s.strip === 'kick').level = '7'; }); return document.querySelector('.pb-land').textContent; });
  ok(/^Refused, nothing changed: .*level/.test(refusedHand), 'a move the rules refuse says so in the bar', refusedHand);
  ok(await E(l => { LOFT.undo(); return /^Undone\. Kick level 0\.4/.test(document.querySelector('.pb-land').textContent) && LOFT.find('strips', {strip: 'kick'}).level === l; }, lvl), 'Undo is shown too, and the row is back');

  const undone = await E(() => { for (let i = 0; i < 18; i++) LOFT.undo(); const o = {}; Object.keys(LOFT.COLS).forEach(t => o[t] = LOFT.R[t].length); o.tabs = document.querySelectorAll('.lf-tabs [role=tab]').length; return o; });
  ok(undone.strips === 0 && undone.clips === 0 && undone.sounds === 0 && undone.panels === 2 && undone.tabs === 1, 'eighteen Undos walk back to the plain studio, panels and all', undone);
  await E(() => { LOFT.openPanel('prompts'); document.querySelector('[data-run="back"]').click(); });
  ok(JSON.stringify(await count()) === JSON.stringify(shipped) && await E(() => LOFT.build.at === -1 && !document.querySelector('.pb-done') && document.querySelectorAll('.lf-tabs [role=tab]').length === LOFT.R.panels.filter(p => p.area === 'dock').length), 'Back to the shipped song brings the first song back');

  // ---- one ask at a time, and asking out of turn: the gate decides what fits
  await E(() => { LOFT.build.run({step: true, fast: true}); }); await p.waitForFunction(() => LOFT.build.at === 1 && !document.querySelector('.pb-more').hidden, null, {timeout: 15000});
  ok(await E(() => LOFT.build.busy && LOFT.build.hands && /Your move/.test(document.querySelector('.pb-n').textContent) && LOFT.R.strips.length === 1), 'one ask at a time: after the kit it waits for the person');
  const early = await E(() => { const ok = LOFT.build.landNow(7), t = document.querySelector('.lf-toast').textContent; return {ok, t, strips: LOFT.R.strips.length, at: LOFT.build.at}; });
  ok(!early.ok && /did not land/.test(early.t) && early.strips === 1 && early.at === 1, 'a softer piano asked for before there is a piano is refused, in words, and nothing lands', early);
  const bubbles = await E(() => { const ok = LOFT.build.landNow(17); return {ok, main: [...document.querySelectorAll('.lf-main [data-panel]')].map(s => s.dataset.panel), drawn: !!document.querySelector('#lf-balls .bl-body'), at: LOFT.build.at}; });
  ok(bubbles.ok && bubbles.main.join() === 'balls' && bubbles.drawn && bubbles.at === 2, 'the bubbles ask can come early: its row lands and the panel it names appears, in the main area since nothing else is there', bubbles);
  await E(() => { LOFT.edit('Master level 0.7', R => { R.strips.find(s => s.strip === 'master').level = '0.7'; }); document.querySelector('.pb-more').click(); }); await p.waitForFunction(() => LOFT.build.at === 3 && !document.querySelector('.pb-more').hidden, null, {timeout: 15000});
  ok(await E(() => LOFT.R.strips.length === 10 && LOFT.find('strips', {strip: 'master'}).level === '0.7' && LOFT.history.groups.map(g => g.label).join('|') === 'The music kit|Ask 17: Bubbles|Master level 0.7|Ask 1: A workstation'), 'Next lands the next ask on top of what the person did by hand');
  await E(() => { document.querySelector('.pb-head button:not(.pb-more):not(.pb-play)').click(); }); await p.waitForFunction(() => !LOFT.build.busy, null, {timeout: 15000});
  ok(await E(() => LOFT.build.run({fast: true})) && await E(() => LOFT.build.at === 18), 'a full replay still lands everything after that');

  // ---- the typed replay: the prompt arrives before its rows; Stop stops; less motion gets no typing
  await E(() => { LOFT.build.run({to: 2}); }); await p.waitForFunction(() => LOFT.build.at === 1, null, {timeout: 15000}); await p.waitForTimeout(3400);
  const mid = await E(() => ({text: document.querySelector('.pb-text').textContent, full: LOFT.build.steps[0].prompt, strips: LOFT.R.strips.length, busy: LOFT.build.busy, shown: !document.querySelector('.pb-bar').hidden}));
  ok(mid.shown && mid.busy && mid.text.length > 10 && mid.text.length < mid.full.length && mid.full.indexOf(mid.text) === 0 && mid.strips === 1, 'the prompt is typed first, and its rows have not landed yet', mid);
  await p.waitForFunction(() => LOFT.R.strips.length === 10, null, {timeout: 15000});
  ok(await E(() => /^\+ \d+ .*best guess: let me know if you had something else in mind/.test(document.querySelector('.pb-land').textContent) && !!document.querySelector('.lf-main #lf-arrange')), 'when the rows land the bar says how many, offers them as a best guess, and the panel that was asked for is shown');
  await E(() => document.querySelector('.pb-head button:not(.pb-more)').click()); await p.waitForFunction(() => !LOFT.build.busy, null, {timeout: 15000});
  ok(await E(() => LOFT.build.at === 2 && LOFT.R.clips.length === 0 && /Stopped after 1 ask/.test(document.querySelector('.pb-n').textContent)), 'Stop stops the replay where it is');
  await p.context().close(); p = await open({viewport: {width: 1440, height: 900}, reducedMotion: 'reduce'});
  const t0 = Date.now(); await p.evaluate(() => LOFT.build.run()); const took = Date.now() - t0;
  ok(took < 4000 && await p.evaluate(() => LOFT.build.at === 18 && LOFT.calm() && !document.querySelector('.pb-bar').hidden && LOFT.build.hands), 'with less motion asked for the prompts land without typing or waits, and it is yours by hand', took);
  await p.goto('file://' + PAGE + '?start=plain'); await p.waitForFunction(() => window.LOFT && document.querySelector('.lf-app[data-ready]') && LOFT.build.at === 0);
  ok(await p.evaluate(() => document.querySelector('.lf-app').classList.contains('lf-plain') && document.querySelectorAll('.lf-tabs [role=tab]').length === 1), 'loft.html?start=plain opens on the plain studio');
  ok(errs.length === 0, 'no page errors', errs.slice(0, 5));
  await browser.close(); fs.rmSync(TMP, {recursive: true, force: true});
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})().catch(e => { console.error('CRASH', e); process.exit(1); });
