// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy's wild rows, checked in a real browser: the extra looks are offered with every song, every look and every
// face of the die draws the notes the song plays, the die is rolled by the browser's own random numbers (shown by
// swapping them for known ones), the face that came up is the one put on, a press lays a plank in the crossing, and
// with less motion asked for nothing tumbles or bops. Each check has a known-bad case beside it where one fits.
// Run: node modules/groovy/loft/views/test_wild.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const LOFTDIR = path.join(__dirname, '..'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'wild-test-')), PAGE = path.join(TMP, 'loft.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };

(async () => {
  const built = spawnSync('python3', [path.join(LOFTDIR, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_VIEWS: 'arrange,balls,browser,songs,wild', LOFT_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes a page with the wild rows', built.stdout + built.stderr);
  if (!fs.existsSync(PAGE)){ console.log(`${pass} passed, ${fail} failed`); process.exit(1); }
  const browser = await chromium.launch(), errs = [];
  const open = async o => { const c = await browser.newContext(o || {viewport: {width: 1280, height: 860}}), p = await c.newPage(); p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto('file://' + PAGE); await p.waitForFunction(() => window.LOFT && document.querySelector('.lf-app[data-ready]')); await p.evaluate(() => LOFT.openPanel('balls')); await p.waitForTimeout(250); return p; };
  let p = await open(); const E = (f, a) => p.evaluate(f, a);
  const AT = 20 * 16 + 5.4;   // bar 21, where everything plays
  const lines = fs.readFileSync(path.join(LOFTDIR, 'wild', 'wild.csv'), 'utf-8').trim().split('\n'), head = lines[0].split(','), rows = lines.slice(1).map(l => { const v = l.split(','), o = {}; head.forEach((k, i) => o[k] = v[i]); return o; });
  const own = require('child_process').spawnSync('python3', [path.join(LOFTDIR, 'build.py'), '--table', 'balls'], {encoding: 'utf-8'}).stdout.trim().split('\n').length - 1;

  // ---- the rows: looks join the picker, faces go on the die
  const seen = await E(() => ({btns: [...document.querySelectorAll('.bl-looks [role=radio]')].map(b => b.dataset.look), faces: LOFT.wild.faces().map(f => f.wild), go: (document.querySelector('.wd-go') || {}).textContent}));
  const wantLooks = rows.filter(r => r.kind === 'look').map(r => r.wild), wantFaces = rows.filter(r => r.kind === 'wild').sort((a, b) => a.face - b.face).map(r => r.wild);
  ok(seen.btns.length === own + wantLooks.length && wantLooks.every(l => seen.btns.indexOf(l) >= own), 'each row of kind look is one more look, after the song\'s own', seen.btns);
  ok(JSON.stringify(seen.faces) === JSON.stringify(wantFaces) && wantFaces.length >= 4 && seen.go === 'Do something wild', 'each row of kind wild is a face to roll for, and the Bubbles bar offers the roll', seen);
  ok(!seen.btns.some(b => wantFaces.includes(b)), 'a face is not offered as an everyday look', seen.btns);

  // ---- every look and every face draws the drop
  const shot = () => E(at => { LOFT.balls.draw(at); const cv = document.querySelector('.bl-cv'), d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 40) n++; return {hits: LOFT.balls.hits().length, px: n, label: cv.getAttribute('aria-label')}; }, AT);
  for (const id of wantLooks){ await E(a => LOFT.balls.pick(a, true), id); const r = await shot(); ok(r.hits > 5 && r.px > 1500 && /Bar 21 of 32/.test(r.label), 'the look "' + id + '" draws the drop and says so in words', r); }
  for (const id of wantFaces){ const row = rows.find(r => r.wild === id), cls = await E(a => { LOFT.wild.put(a); return document.body.className; }, id), r = await shot();
    ok(r.hits > 5 && r.px > 1500 && r.label.indexOf(row.title) === 0, 'the face "' + id + '" draws the drop under its own name', r);
    ok(row.skin ? cls.split(' ').includes('wild-' + row.skin) : !/wild-/.test(cls), 'the face "' + id + '" wears the skin its row names and no other', cls); }
  const off = await E(() => { LOFT.wild.off(); return {cls: document.body.className + ' ' + document.querySelector('.lf-app').className, on: LOFT.wild.on, worn: LOFT.balls.wearing(), checked: document.querySelectorAll('.bl-looks [aria-checked=true]').length}; });
  ok(!/wild-/.test(off.cls) && off.on === null && off.worn === null && off.checked === 1, 'Back to normal takes the face and its skin off again', off);

  // ---- the notes are the song's: strings draws exactly the notes of each step, the choir has a cat per track
  const str = await E(at => { LOFT.balls.pick('strings', true); const out = []; for (let s = at; s < at + 16; s++){ LOFT.balls.draw(s); out.push([LOFT.balls.drawnAt(s), LOFT.notesAt(s).length]); } return out; }, 20 * 16);
  ok(str.every(x => x[0] === x[1]) && str.some(x => x[0] > 3), 'on the strings the beads on each step of bar 21 are exactly the notes it plays', str);
  const cats = await E(at => { LOFT.balls.pick('cats', true); LOFT.balls.draw(at); return {cats: LOFT.balls.hits().filter(h => h.strip).length, tracks: LOFT.all('tracks', {}).length}; }, AT);
  ok(cats.cats === cats.tracks && cats.tracks > 3, 'the choir has one cat per track', cats);

  // ---- the die: the browser's random numbers decide, and what came up is what is put on
  const spread = await E(() => { const n = LOFT.wild.faces().length, seen = new Set(); let bad = 0; for (let i = 0; i < 400; i++){ const k = LOFT.wild.randInt(n); if (!(k >= 0 && k < n && k === Math.floor(k))) bad++; seen.add(k); } return {n, seen: seen.size, bad}; });
  ok(spread.seen === spread.n && spread.bad === 0, 'four hundred rolls stay on the die and reach every face', spread);
  const rolled = await E(async () => { const id = await LOFT.wild.roll(); return {id, on: LOFT.wild.on, worn: LOFT.balls.wearing() && LOFT.balls.wearing().wild, now: (document.querySelector('.wd-now') || {}).textContent, again: document.querySelector('.wd-go').textContent, left: !!document.querySelector('.wd-roll')}; });
  const rr = rows.find(r => r.wild === rolled.id);
  ok(rr && rolled.on === rolled.id && rolled.worn === rolled.id && rolled.now === 'Rolled ' + rr.face + ': ' + rr.title && rolled.again === 'Roll again' && !rolled.left, 'a roll puts on the face that came up and says which', rolled);
  const fixed = await E(async () => { const real = crypto.getRandomValues.bind(crypto), out = []; for (const v of [3, 0, 5]){ LOFT.wild.off(); crypto.getRandomValues = a => { a[0] = v; return a; }; const id = await LOFT.wild.roll(); out.push([v, LOFT.wild.faces().findIndex(f => f.wild === id)]); } crypto.getRandomValues = real; return out; });
  ok(fixed.every(x => x[0] === x[1]), 'with the browser\'s random numbers swapped for known ones the roll follows them, so nothing else chooses', fixed);
  const again = await E(() => { LOFT.wild.put('sea'); const at = LOFT.wild.faces().findIndex(f => f.wild === 'sea'), seen = new Set(); let same = 0; for (let i = 0; i < 300; i++){ const k = LOFT.wild.draw(); if (k === at) same++; seen.add(k); } LOFT.wild.off(); const free = new Set(); for (let i = 0; i < 300; i++) free.add(LOFT.wild.draw()); return {same, others: seen.size, free: free.size, n: LOFT.wild.faces().length}; });
  ok(again.same === 0 && again.others === again.n - 1 && again.free === again.n, 'Roll again is a roll among the other faces, and a first roll is among them all', again);
  const twice = await E(async () => { const a = LOFT.wild.roll(), b = await LOFT.wild.roll(); const first = await a; return {b, first, boxes: document.querySelectorAll('.wd-roll').length}; });
  ok(twice.b === null && twice.first && twice.boxes === 0, 'a second press while the die is rolling does not start another roll', twice);

  // ---- the crossing: a press on a gap lays a plank, and a change to the song clears the game
  const cross = await E(() => { LOFT.wild.put('crossing'); let found = null; for (let s = 0; s < 32 * 16 && !found; s += 4){ LOFT.balls.draw(s); const hs = LOFT.balls.hits(); const i = hs.findIndex(h => h.act); if (i >= 0) found = {s, i, gaps: hs.filter(h => h.act).length, x: hs[i].x, y: hs[i].y}; } return found; });
  ok(cross && cross.gaps > 0, 'somewhere in the song the crossing has a gap to press', cross);
  if (cross){ const box = await p.locator('.bl-cv').boundingBox(); await p.mouse.click(box.x + cross.x, box.y + cross.y); const after = await E(a => { LOFT.balls.draw(a.s); return {planks: LOFT.wild.planks(), gaps: LOFT.balls.hits().filter(h => h.act).length}; }, cross);
    ok(after.planks === 1 && after.gaps === cross.gaps - 1, 'a press on a gap lays a plank there and the gap is gone', after);
    const rows0 = await E(() => LOFT.all('notes', {}).length), cleared = await E(() => { LOFT.edit('a little quieter', R => { R.notes[0].velocity = String(Math.max(.05, +R.notes[0].velocity - .01)); }); return LOFT.wild.planks(); }).catch(e => 'ERR ' + e.message);
    ok(cleared === 0 && rows0 === await E(() => LOFT.all('notes', {}).length), 'a plank is never a row of the song, and a change to the song clears the planks', cleared); }

  // ---- the looks follow to another song
  const other = await E(async () => { LOFT.wild.off(); if (!LOFT.songs || !LOFT.songs.open) return null; await LOFT.songs.open('house'); LOFT.balls.pick('cats', true); LOFT.balls.draw(8 * 16); return {btns: [...document.querySelectorAll('.bl-looks [role=radio]')].map(b => b.dataset.look), look: LOFT.balls.look, go: !!document.querySelector('.wd-go')}; });
  ok(other && other.btns.includes('strings') && other.look === 'cats' && other.go, 'with another song open the extra looks and the roll are still there', other);

  // ---- less motion: the die shows its face at once and the studio does not bop
  await p.context().close(); p = await open({viewport: {width: 1280, height: 860}, reducedMotion: 'reduce'});
  const calm = await p.evaluate(async () => { const t0 = performance.now(), wait = LOFT.wild.roll(); await new Promise(r => setTimeout(r, 60)); const d = document.querySelector('.wd-die'), landed = !!document.querySelector('.wd-roll.landed'), anim = d ? getComputedStyle(d).animationName : '?'; const id = await wait, ms = performance.now() - t0;
    LOFT.wild.put('dance'); const a = document.body; a.classList.add('wild-bop'); const tf = getComputedStyle(document.querySelector('.lf-panel')).transform; a.classList.remove('wild-bop'); return {calm: LOFT.calm(), landed, anim, id, ms, tf}; });
  ok(calm.calm && calm.landed && calm.anim === 'none' && calm.id && calm.ms < 900 && calm.tf === 'none', 'with less motion asked for the die lands at once without tumbling and the panels stay put', calm);

  ok(errs.length === 0, 'no page errors', errs.slice(0, 5));
  await browser.close(); fs.rmSync(TMP, {recursive: true, force: true});
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})().catch(e => { console.error('CRASH', e); process.exit(1); });
