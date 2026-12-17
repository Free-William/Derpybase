// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy's Balls panel, checked in a real browser on a page built with only the views it needs. The looks are
// rows; every ball is a note the song plays; a new row is a new look and a bad row is refused in words; an empty song
// says so; less motion is still; a ball leads to its row. Each check has a known-bad case beside it where one fits.
// Run: node modules/groovy/loft/views/test_balls.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const LOFTDIR = path.join(__dirname, '..'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'balls-test-')), PAGE = path.join(TMP, 'loft.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };

(async () => {
  const built = spawnSync('python3', [path.join(LOFTDIR, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_VIEWS: 'arrange,balls', LOFT_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes a page with the balls view', built.stdout + built.stderr);
  if (!fs.existsSync(PAGE)){ console.log(`${pass} passed, ${fail} failed`); process.exit(1); }
  const browser = await chromium.launch(), errs = [];
  const open = async o => { const c = await browser.newContext(o || {viewport: {width: 1280, height: 860}}), p = await c.newPage(); p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto('file://' + PAGE); await p.waitForFunction(() => window.LOFT && document.querySelector('.lf-app[data-ready]')); await p.evaluate(() => LOFT.openPanel('balls')); await p.waitForTimeout(250); return p; };
  let p = await open(); const E = (f, a) => p.evaluate(f, a);
  const DROP = 20 * 16;   // bar 21, where everything plays

  // ---- the looks are rows
  const rows = require('child_process').spawnSync('python3', [path.join(LOFTDIR, 'build.py'), '--table', 'balls'], {encoding: 'utf-8'}).stdout.trim().split('\n').slice(1).map(l => l.split(','));
  const drawn = await E(() => ({btns: [...document.querySelectorAll('.bl-looks [role=radio]')].map(b => ({id: b.dataset.look, t: b.textContent, on: b.getAttribute('aria-checked')})), about: document.querySelector('.bl-about').textContent, rows: LOFT.balls.looks().map(l => ({id: l.look, t: l.title, about: l.about}))}));
  ok(drawn.btns.length === rows.length && rows.length >= 6 && drawn.btns.every((b, i) => b.id === drawn.rows[i].id && b.t === drawn.rows[i].t), 'the picker is drawn from the balls rows, in their order', drawn.btns);
  ok(drawn.btns.filter(b => b.on === 'true').length === 1 && drawn.about === drawn.rows.find(r => r.id === drawn.btns.find(b => b.on === 'true').id).about, 'one look is on and its row says what it shows');
  ok(new Set(rows.map(r => r[2])).size >= 5, 'the looks use at least five different layouts', rows.map(r => r[2]));

  // ---- each look draws
  for (const l of drawn.rows){ const r = await E(a => { LOFT.balls.pick(a.id, true); LOFT.balls.draw(a.at); const cv = document.querySelector('.bl-cv'), d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 40) n++; return {hits: LOFT.balls.hits().length, px: n, label: cv.getAttribute('aria-label')}; }, {id: l.id, at: DROP + 9.4});
    ok(r.hits > 5 && r.px > 1500 && /Bar 21 of 32/.test(r.label) && r.label.indexOf(l.t) === 0, 'the look "' + l.t + '" draws the drop and says so in words', r); }

  // ---- a ball is a note the song plays: the count at a step is LOFT.notesAt for that step
  for (const id of ['stream', 'lanes', 'orbit']){ const r = await E(a => { LOFT.balls.pick(a.id, true); const out = []; for (let s = a.at; s < a.at + 16; s++){ LOFT.balls.draw(s); out.push([LOFT.balls.drawnAt(s), LOFT.notesAt(s).length]); } return out; }, {id, at: DROP});
    ok(r.every(x => x[0] === x[1]) && r.some(x => x[0] > 3), 'in "' + id + '" the balls on each step of bar 21 are exactly the notes it plays', r); }
  const whole = await E(() => { let balls = 0, notes = 0, ghosts = 0; for (let s = 0; s < 32 * 16; s++){ const ev = LOFT.balls.eventsAt(s); balls += ev.filter(e => !e.ghost).length; ghosts += ev.filter(e => e.ghost).length; notes += LOFT.notesAt(s).length; } return {balls, notes, ghosts}; });
  ok(whole.balls === whole.notes && whole.notes > 1000, 'over the whole song there is one ball per note played', whole);
  ok(whole.ghosts > 0, 'a note whose chance did not come up is a hollow ghost, and is never counted as played', whole);
  const muted = await E(at => { LOFT.balls.pick('lanes', true); LOFT.balls.draw(at); const before = LOFT.balls.hits().filter(h => h.e && h.e.channel === 'kick').length; LOFT.edit('Mute the kick', R => R.clips.forEach(c => { if (c.track === 'kick') c.mute = '1'; })); LOFT.balls.draw(at); const after = LOFT.balls.hits().filter(h => h.e && h.e.channel === 'kick').length, same = LOFT.balls.drawnAt(at) === LOFT.notesAt(at).length; LOFT.undo(); return {before, after, same}; }, DROP);
  ok(muted.before > 0 && muted.after === 0 && muted.same, 'muting the kick clips (a row edit) takes its balls away', muted);

  // ---- the encodings read the rows
  const enc = await E(at => { const B = LOFT.balls, y = ch => { const h = B.hits().find(h => h.e && h.e.channel === ch && h.e.t > at); return h ? h.y : null; }; B.pick('lanes', true); B.draw(at);
    const o = {lanes: B.lanesFor({lane_by: 'channel'}).length, tracks: LOFT.R.tracks.length, groups: B.lanesFor({lane_by: 'group'}).map(l => l.id), kinds: B.lanesFor({lane_by: 'kind'}).map(l => l.id), none: B.lanesFor({lane_by: 'none'}).length, kick: y('kick'), bass: y('bass'), pad: y('pad')};
    B.pick('stream', true); B.draw(at); const hs = B.hits().filter(h => h.e && h.e.channel === 'lead' && h.e.midi != null).sort((a, b) => a.e.midi - b.e.midi); o.lowY = hs.length ? hs[0].y : null; o.highY = hs.length ? hs[hs.length - 1].y : null; o.lowM = hs.length ? hs[0].e.midi : 0; o.highM = hs.length ? hs[hs.length - 1].e.midi : 0;
    const vs = B.hits().filter(h => h.e && !h.e.ghost && h.e.t > at + 2).sort((a, b) => a.e.vel - b.e.vel); o.softR = vs[0].r; o.hardR = vs[vs.length - 1].r; return o; }, DROP);
  ok(enc.lanes === enc.tracks && enc.none === 1 && enc.groups.includes('drums') && enc.kinds.includes('drum') && enc.kinds.includes('bass'), 'lanes come from the tracks, their mixer groups or their kinds', enc);
  ok(enc.kick < enc.bass && enc.bass < enc.pad, 'with a lane per channel the lanes follow the track order', enc);
  ok(enc.highM > enc.lowM && enc.highY < enc.lowY, 'with height as pitch a higher note sits higher', enc);
  ok(enc.hardR > enc.softR, 'with size as velocity a harder note is a bigger ball', enc);

  // ---- a new row is a new look; a bad row is refused in words
  const added = await E(at => { const n = document.querySelectorAll('.bl-looks [role=radio]').length; const did = LOFT.edit('A new look', R => R.balls.push({look: 'rings', title: 'Kind rings', layout: 'orbit', lane_by: 'kind', color_by: 'pitch', shape_by: 'kind', size_by: 'gate', y_by: 'pitch', trail: 'none', order: '9', about: 'A ring per kind'}));
    LOFT.balls.pick('rings', true); LOFT.balls.draw(at); return {did, n, now: document.querySelectorAll('.bl-looks [role=radio]').length, on: (document.querySelector('.bl-looks [aria-checked=true]') || {}).textContent, hits: LOFT.balls.hits().length, same: LOFT.balls.drawnAt(Math.floor(at)) === LOFT.notesAt(Math.floor(at)).length}; }, DROP + 2);
  ok(added.did && added.now === added.n + 1 && added.on === 'Kind rings' && added.hits > 5 && added.same, 'a row added to the balls table is a new look, drawn with no new code', added);
  const refuse = async (row, says, name) => { const r = await E(row => { const n = LOFT.R.balls.length, did = LOFT.edit('bad', R => R.balls.push(Object.assign({look: 'bad', title: 'Bad', layout: 'stream', lane_by: 'none', color_by: 'channel', shape_by: 'none', size_by: 'none', y_by: 'lane', trail: 'none', order: '20', about: 'x'}, row))), t = document.querySelector('.lf-toast'); return {did, same: LOFT.R.balls.length === n, toast: t && !t.hidden ? t.textContent : '', btn: !!document.querySelector('.bl-looks [data-look=bad]')}; }, row);
    ok(!r.did && r.same && !r.btn && says.test(r.toast), 'the rules refuse ' + name + ', in words, and nothing changes', r); };
  await refuse({layout: 'spiral'}, /laid out as/, 'a layout nobody knows');
  await refuse({color_by: 'mood'}, /colour shows/, 'a colour encoding that does not exist');
  await refuse({look: 'stream'}, /appears twice/, 'two looks with one id');
  await refuse({order: '0'}, /order/, 'an order below 1');

  // ---- a ball leads to its row
  const press = await E(at => { LOFT.balls.pick('lanes', true); LOFT.balls.draw(at); const h = LOFT.balls.hits().filter(h => h.e)[0]; LOFT.balls.press(0); return {ch: h.e.channel, clip: h.e.clip, sel: LOFT.sel, lens: document.querySelector('.lf-lens').textContent}; }, DROP);
  ok(press.sel.track === press.ch && press.sel.clip === press.clip && /^notes/.test(press.lens) && press.lens.includes('channel=' + press.ch) && /velocity/.test(press.lens), 'pressing a ball selects its track and clip and shows its notes row', press);
  const pt = await E(at => { LOFT.select('track', null); LOFT.balls.draw(at); const h = LOFT.balls.hits().filter(h => h.e && h.e.channel === 'bass')[0], r = document.querySelector('.bl-cv').getBoundingClientRect(); return {x: r.left + h.x, y: r.top + h.y}; }, DROP);
  await p.mouse.click(pt.x, pt.y); ok(await E(() => LOFT.sel.track === 'bass'), 'clicking a ball on the canvas does the same');
  await E(at => { LOFT.balls.draw(at); document.querySelector('.bl-cv').focus(); }, DROP); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight');
  ok(await E(() => /^notes/.test(document.querySelector('.lf-lens').textContent)), 'the arrow keys step through the balls and show each row');
  const strip = await E(at => { LOFT.balls.pick('bubbles', true); LOFT.balls.draw(at); const hs = LOFT.balls.hits(), k = hs.find(h => h.strip === 'kick'), m = hs.find(h => h.strip === 'master'); LOFT.balls.draw(0); const quiet = LOFT.balls.hits().find(h => h.strip === 'snare'); return {n: hs.length, strips: LOFT.R.strips.length, kick: k.level, master: m.level, snare0: quiet.level}; }, DROP + .2);
  ok(strip.n === strip.strips && strip.kick > .2 && strip.master > .2 && strip.snare0 < .05, 'there is a bubble per mixer strip, big when its strip sounds and small when it does not', strip);
  await E(() => LOFT.balls.draw(null));

  // ---- it moves with the song; dragging the stream scrubs
  await E(at => { LOFT.balls.pick('stream', true); LOFT.seek(at); }, DROP); await p.waitForTimeout(150);
  const box = await p.locator('.bl-cv').boundingBox(); await p.mouse.move(box.x + box.width * .6, box.y + box.height * .5); await p.mouse.down(); await p.mouse.move(box.x + box.width * .6 - 120, box.y + box.height * .5, {steps: 6}); await p.mouse.up();
  ok(await E(at => LOFT.pos() > at + 2, DROP), 'dragging the stream to the left moves the playhead later', await E(() => LOFT.pos()));
  const still = await E(async () => { const x = () => LOFT.balls.hits().filter(h => h.e).map(h => h.x.toFixed(1)).join(); const a = x(); await new Promise(r => setTimeout(r, 300)); return a === x(); });
  await E(() => LOFT.play()); await p.waitForTimeout(700);
  const moving = await E(async () => { const x = () => LOFT.balls.hits().filter(h => h.e).map(h => h.x.toFixed(1)).join(); const a = x(); await new Promise(r => setTimeout(r, 200)); const b = x(); LOFT.stop(); return a !== b; });
  ok(still && moving, 'the balls stand still when the song is stopped and travel when it plays', {still, moving});

  // ---- nothing to draw says so
  const none = await E(() => { LOFT.edit('No clips', R => { R.clips.length = 0; R.automation.length = 0; }); const e = document.querySelector('.bl-empty'), o = {text: e.textContent, shown: !e.hidden, cv: document.querySelector('.bl-cv').hidden}; LOFT.undo(); o.back = !document.querySelector('.bl-cv').hidden && document.querySelector('.bl-empty').hidden; return o; });
  ok(none.shown && none.cv && /Nothing to roll yet/.test(none.text) && none.back, 'a song with no clips shows a plain sentence, and the balls come back with the clips', none);
  const nolooks = await E(() => { LOFT.edit('No looks', R => { R.balls.length = 0; }); const e = document.querySelector('.bl-empty'), o = {text: e.textContent, shown: !e.hidden, btns: document.querySelectorAll('.bl-looks button').length}; LOFT.undo(); return o; });
  ok(nolooks.shown && nolooks.btns === 0 && /Each look is a row/.test(nolooks.text), 'with no rows in the balls table the panel says how to add a look', nolooks);

  // ---- contrast in every theme; a phone
  await E(() => { LOFT.select('track', null); LOFT.select('clip', null); });   // the arrangement's own selected-track words are not this panel's to audit
  const themes = await E(() => (window.FEEL_ROWS.themes || []).map(t => t.theme)), failing = [];
  for (const t of themes){ await E(t => FEEL.setTheme(t), t); await p.waitForTimeout(650); const a = await E(() => FEEL.audit()); if (a.length) failing.push([t, a.length, a[0]]); }
  ok(themes.length >= 10 && !failing.length, `text passes Studio's contrast audit on the balls panel in all ${themes.length} themes`, failing.slice(0, 3));
  await p.context().close(); p = await open({viewport: {width: 390, height: 800}});
  const phone = await p.evaluate(at => { const out = []; LOFT.balls.looks().forEach(l => { LOFT.balls.pick(l.look, true); LOFT.balls.draw(at); out.push([l.look, LOFT.balls.hits().length, document.documentElement.scrollWidth]); }); return out; }, DROP + 3);
  ok(phone.every(x => x[1] > 0 && x[2] <= 392), 'at phone width every look draws and nothing scrolls sideways', phone);

  // ---- less motion: nothing travels or bounces; the picture steps with the playhead
  await p.context().close(); p = await open({viewport: {width: 1280, height: 860}, reducedMotion: 'reduce'});
  const calm = await p.evaluate(at => { const B = LOFT.balls, snap = () => B.hits().filter(h => h.e).map(h => h.x.toFixed(1) + ' ' + h.y.toFixed(1) + ' ' + h.r.toFixed(1)).join(); const o = {calm: LOFT.calm(), same: [], steps: []};
    B.looks().forEach(l => { if (l.layout === 'bubbles') return; B.pick(l.look, true); B.draw(at + .1); const a = snap(); B.draw(at + .8); const b = snap(); B.draw(at + 1.1); const c = snap(); o.same.push([l.look, a === b]); o.steps.push([l.look, a !== c]); });
    B.pick('lanes', true); B.draw(at + .5); const ys = {}; B.hits().filter(h => h.e && h.e.channel === 'hat' && h.e.t > at + 1).forEach(h => ys[(h.y + h.r).toFixed(1)] = 1); o.floor = Object.keys(ys).length; return o; }, DROP);
  ok(calm.calm && calm.same.every(x => x[1]) && calm.steps.every(x => x[1]) && calm.floor === 1, 'with less motion asked for the balls hold still within a step, sit on their lane, and move on the step', calm);
  const big = await p.evaluate(() => { const st = document.querySelector('.bl-stage'), b = document.querySelector('.bl-grow'), h0 = st.getBoundingClientRect().height; b.click(); const h1 = st.getBoundingClientRect().height, on = b.getAttribute('aria-pressed'), t = b.textContent; b.click(); return {h0, h1, on, t, h2: st.getBoundingClientRect().height, off: b.getAttribute('aria-pressed')}; });
  ok(big.h1 >= 430 && big.h1 > big.h0 && big.on === 'true' && big.t === 'Smaller' && big.h2 === big.h0 && big.off === 'false', 'Bigger gives the picture more room and Smaller gives it back', big);
  ok(errs.length === 0, 'no page errors', errs.slice(0, 5));
  await browser.close(); fs.rmSync(TMP, {recursive: true, force: true});
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})().catch(e => { console.error('CRASH', e); process.exit(1); });
