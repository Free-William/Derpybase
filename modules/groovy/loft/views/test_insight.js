// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy Loft's Song charts, checked in a real browser on a page built with only that view: the two charts a person can
// work. They are Studio's chart engine (semantic-layer/ux/viz) with its span mark, fixed axis, DViz.editable and
// DViz.mount; the Loft only writes the rows. Each check has a known-bad case beside it where one fits.
// Run: node modules/groovy/loft/views/test_insight.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const LOFTDIR = path.join(__dirname, '..'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'insight-test-')), PAGE = path.join(TMP, 'loft.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };

(async () => {
  const built = spawnSync('python3', [path.join(LOFTDIR, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_VIEWS: 'insight', LOFT_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes a page with the Song charts view', built.stdout + built.stderr);
  if (!fs.existsSync(PAGE)){ console.log(`${pass} passed, ${fail} failed`); process.exit(1); }
  const browser = await chromium.launch(), errs = [];
  const p = await browser.newPage({viewport: {width: 1440, height: 1000}}); p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  const ready = () => p.waitForFunction(() => window.LOFT && document.querySelector('.lf-app[data-ready]'));
  await p.goto('file://' + PAGE); await ready(); await p.evaluate(() => { localStorage.clear(); }); await p.reload(); await ready();
  const E = (f, a) => p.evaluate(f, a), w = ms => p.waitForTimeout(ms);
  await E(() => { document.querySelector('.lf-app').style.setProperty('--dock-h', '660px'); LOFT.openPanel('insight'); }); await w(700);
  const head = () => E(() => LOFT.history.head), clip = id => E(id => Object.assign({}, LOFT.find('clips', {clip: id})), id);
  const toast = () => E(() => { const t = document.querySelector('.lf-toast'); return t && !t.hidden ? t.textContent : ''; });
  // a span by its track and pattern names: where it is on the screen, and which clips row it is
  const span = (track, pattern) => E(([track, pattern]) => { const t = [...document.querySelectorAll('[data-hand=clips] .dv-span')].find(x => { const a = x.getAttribute('aria-label'); return a.indexOf(track + ' · ') === 0 && a.indexOf(' · ' + pattern + ',') > 0; }); if (!t) return null; const r = t.getBoundingClientRect(); return {x: r.left, y: r.top, w: r.width, h: r.height, id: /· (\S+) ·/.exec(t.getAttribute('aria-label'))[1]}; }, [track, pattern]);
  const drag = async (x, y, dx, dy, mid) => { await p.mouse.move(x, y); await p.mouse.down(); await p.mouse.move(x + dx / 2, y + dy / 2, {steps: 4}); await p.mouse.move(x + dx, y + dy, {steps: 4}); const m = mid ? await mid() : null; await p.mouse.up(); await w(120); return m; };

  // ---- the clips chart is Studio's span mark, one span per clips row
  const drawn = await E(() => ({spans: document.querySelectorAll('[data-hand=clips] .dv-span').length, clips: LOFT.R.clips.length, svg: !!document.querySelector('[data-hand=clips] svg.dv-svg'), mark: Object.keys(DViz.MARKS).includes('span'), lanes: [...document.querySelectorAll('[data-hand=clips] .dv-ax')].map(t => t.textContent).filter(t => !/^\d+$/.test(t)).length, tracks: LOFT.R.tracks.length}));
  ok(drawn.svg && drawn.mark && drawn.spans === drawn.clips && drawn.clips > 20 && drawn.lanes === drawn.tracks, 'the clips chart draws one span per clips row, on one lane per track, with the engine\'s span mark', drawn);
  const lift = await span('Open hat', 'Lift'), kick = await span('Kick', 'Lift'), before = await clip(lift.id), per = lift.w / +before.bars;
  ok(Math.abs(kick.w - lift.w) < 1 && Math.abs(kick.x - lift.x) < 1 && +before.bar === 13 && +before.bars === 4, 'two clips with the same bars are drawn at the same place and width', {lift, kick, before});

  // ---- drag a span: the row follows while it moves, and it is one edit when let go
  const h0 = await head(), hostBefore = await E(() => { window.__host = document.querySelector('[data-hand=clips]'); window.__mount = window.__host.querySelector('.dv-mount'); return true; });
  const mid = await drag(lift.x + lift.w / 2, lift.y + lift.h / 2, -4 * per, 0, async () => ({row: await clip(lift.id), head: await head(), changing: await E(() => LOFT.changing().map(o => o.t + ':' + o.k))}));
  const after = await clip(lift.id), g = await E(() => LOFT.history.groups[LOFT.history.head - 1]);
  ok(+mid.row.bar === 9 && mid.head === h0 && mid.changing.length === 1 && /^clips:/.test(mid.changing[0]), 'while a span is dragged its clips row is already changing, and nothing is in the history yet', mid);
  ok(+after.bar === 9 && +after.bars === 4 && await head() === h0 + 1 && g.ops.length === 1 && g.ops[0].t === 'clips' && /^Move Lift on Open hat to bars 9 to 12$/.test(g.label), 'letting go makes it one edit of one clips row', {after, g});
  const moved = await span('Open hat', 'Lift');
  ok(Math.abs(moved.x - (lift.x - 4 * per)) < 2 && await E(() => document.querySelector('[data-hand=clips]') === window.__host && document.querySelector('[data-hand=clips] .dv-mount') !== window.__mount && window.__host.isConnected), 'the chart is redrawn in the same container: the container node stays, the drawing inside is swapped', moved);
  await E(() => LOFT.undo()); await w(400);
  ok(+(await clip(lift.id)).bar === 13 && Math.abs((await span('Open hat', 'Lift')).x - lift.x) < 2, 'Undo puts the row back and the span follows');

  // ---- stretch by an end
  const l2 = await span('Open hat', 'Lift'); await drag(l2.x + l2.w - 2, l2.y + l2.h / 2, 2 * per, 0);
  const st = await clip(lift.id);
  ok(+st.bar === 13 && +st.bars === 6 && /^Stretch Lift on Open hat to bars 13 to 18$/.test(await E(() => LOFT.history.groups[LOFT.history.head - 1].label)), 'dragging a span\'s end stretches the clip and leaves its start alone', st);
  await E(() => LOFT.undo()); await w(400);

  // ---- known-bad: a drop the rules refuse goes back, says why, and changes nothing
  const k0 = await span('Kick', 'Lift'), kb = await clip(k0.id), h1 = await head();
  await drag(k0.x + k0.w / 2, k0.y + k0.h / 2, -4 * per, 0); await w(450);
  const ka = await clip(k0.id), k1 = await span('Kick', 'Lift'), said = await toast();
  ok(ka.bar === kb.bar && ka.bars === kb.bars && await head() === h1 && /overlap/i.test(said) && Math.abs(k1.x - k0.x) < 2, 'a span dropped on another clip is refused in the store\'s words, the row is unchanged and the span goes back', {ka, said, k1, k0});
  // ---- known-bad: a span can't be dragged off the song
  const first = await span('Kick', 'Intro'), fb = await clip(first.id); await drag(first.x + first.w / 2, first.y + first.h / 2, -6 * per, 0);
  ok((await clip(first.id)).bar === fb.bar && await head() === h1, 'a span at bar 1 can\'t be dragged before the song starts', await clip(first.id));
  // ---- Escape gives a drag up
  const l3 = await span('Open hat', 'Lift'); await p.mouse.move(l3.x + l3.w / 2, l3.y + l3.h / 2); await p.mouse.down(); await p.mouse.move(l3.x + l3.w / 2 - 3 * per, l3.y + l3.h / 2, {steps: 4});
  await E(() => document.querySelector('[data-hand=clips] svg').dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}))); await p.mouse.up(); await w(300);
  ok(+(await clip(lift.id)).bar === 13 && await head() === h1 && Math.abs((await span('Open hat', 'Lift')).x - l3.x) < 2, 'Escape during a drag puts the clip back and makes no edit');
  // ---- a press that is not a drag does nothing to the rows
  const l4 = await span('Open hat', 'Lift'); await p.mouse.click(l4.x + l4.w / 2, l4.y + l4.h / 2); await w(150);
  ok(await head() === h1 && +(await clip(lift.id)).bar === 13, 'pressing a span without moving it edits nothing');

  // ---- the chart follows the rows when something else changes them
  await E(id => LOFT.edit('From elsewhere', R => { R.clips.find(c => c.clip === id).bar = '9'; }), lift.id); await w(500);
  ok(Math.abs((await span('Open hat', 'Lift')).x - (lift.x - 4 * per)) < 2, 'an edit made elsewhere moves the span');
  await E(() => LOFT.undo()); await w(400);

  // ---- strip levels: Studio's bar mark, worked by its top, on a fixed 0 to 1 axis
  const bar = name => E(name => { const t = [...document.querySelectorAll('[data-hand=levels] .dv-bar')].find(x => x.getAttribute('aria-label').indexOf(name + ',') === 0); const r = t.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top, h: r.height}; }, name);
  await E(() => document.querySelector('[data-hand=levels]').scrollIntoView({block: 'center'})); await w(200);
  const lv = () => E(() => LOFT.find('strips', {strip: 'kick'}).level), kb0 = await bar('Kick'), lv0 = +(await lv()), h2 = await head();
  ok(await E(() => document.querySelectorAll('[data-hand=levels] .dv-bar').length === LOFT.R.strips.length) && Math.abs(kb0.h / (await bar('Master')).h - lv0 / +(await E(() => LOFT.find('strips', {kind: 'master'}).level))) < .04, 'the levels chart draws one bar per strips row, as tall as its level', kb0);
  const full = kb0.h / lv0, lmid = await drag(kb0.x, kb0.y + 1, 0, .3 * full, async () => ({lv: +(await lv()), head: await head()}));
  const lv1 = +(await lv()), lg = await E(() => LOFT.history.groups[LOFT.history.head - 1]);
  ok(Math.abs(lmid.lv - (lv0 - .3)) < .03 && lmid.head === h2, 'while a bar is pulled the strip\'s level is already changing', lmid);
  ok(Math.abs(lv1 - (lv0 - .3)) < .03 && await head() === h2 + 1 && lg.ops.length === 1 && lg.ops[0].t === 'strips' && /^Kick level 0\.\d+$/.test(lg.label) && Math.round(lv1 * 100) === lv1 * 100 || Math.abs(lv1 * 100 - Math.round(lv1 * 100)) < 1e-6, 'letting go makes one edit of strips.level, snapped to hundredths', {lv1, lg});
  const kb1 = await bar('Kick'); ok(Math.abs(kb1.h - lv1 * full) < 3, 'the axis stays fixed, so the bar is as tall as its new level', {kb1, full});
  await drag(kb1.x, kb1.y + 1, 0, -2 * full); ok(+(await lv()) === 1, 'a bar can\'t be pulled past the top of its range', await lv());
  // ---- with the keyboard: pick a bar, Shift + Down changes it by one step, and focus stays on it after the redraw
  await E(() => document.querySelector('[data-hand=levels] svg').focus()); await p.keyboard.press('Home'); const h3 = await head(), m0 = +(await E(() => LOFT.R.strips.slice().sort((a, b) => a.order - b.order)[0].level));
  await p.keyboard.press('Shift+ArrowDown'); await w(200);
  const kbd = await E(() => ({lv: +LOFT.R.strips.slice().sort((a, b) => a.order - b.order)[0].level, focus: [...document.querySelectorAll('[data-hand=levels] [data-dv]')].indexOf(document.querySelector('[data-hand=levels] .dv-focus')), active: document.activeElement === document.querySelector('[data-hand=levels] svg')}));
  ok(Math.abs(kbd.lv - (m0 - .01)) < 1e-9 && await head() === h3 + 1 && kbd.focus === 0 && kbd.active, 'Shift + Down on a picked bar lowers its level by one step, as one edit, and the bar keeps focus', kbd);
  await p.keyboard.press('ArrowDown'); ok(await head() === h3 + 1, 'a plain arrow only moves to the next mark');

  // ---- known-bad for the engine pieces themselves, on the page
  const eng = await E(() => { const el = document.createElement('div'); document.body.appendChild(el); const F = DViz.fromRows([{lane: 'a', from: 1}], {dims: ['lane'], meas: ['from']});
    const H = DViz.mount(el, F, {mark: 'span', x: 'lane', y: ['from']}), said = el.textContent, svg = !!el.querySelector('svg');
    const F2 = DViz.fromRows([{lane: 'a', from: 1, to: 3}], {dims: ['lane'], meas: ['from', 'to']}); H.update(F2, {mark: 'span', x: 'lane', y: ['from', 'to']}); const now = el.querySelectorAll('.dv-span').length, can = el.querySelectorAll('.dv-can').length; el.remove(); return {said, svg, now, can}; });
  ok(/two measures: where each span starts and where it ends/.test(eng.said) && !eng.svg && eng.now === 1 && eng.can === 0, 'a mounted chart the engine refuses says why in words, draws when the rows allow it, and is not workable unless asked', eng);
  ok(errs.length === 0, 'no page errors', errs.slice(0, 5));
  await browser.close(); fs.rmSync(TMP, {recursive: true, force: true});
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})().catch(e => { console.error('CRASH', e); process.exit(1); });
