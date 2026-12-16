// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy's cross-filter (views/cross.js), in a real browser on a page built with the arrangement, mixer and routing
// views: "show what plays with" a track lights exactly the tracks that share a bar with it and dims the rest in every
// panel its rows name, edits nothing, survives the panels redrawing, follows a clip edit, and goes away with Esc or ×.
// Each check has a known-bad case beside it where one fits.
// Run: node modules/groovy/loft/views/test_cross.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const LOFTDIR = path.join(__dirname, '..'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'cross-test-')), PAGE = path.join(TMP, 'loft.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };

(async () => {
  const built = spawnSync('python3', [path.join(LOFTDIR, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_VIEWS: 'arrange,mixer,routing,cross', LOFT_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes a page with the arrangement, mixer, routing and cross-filter', built.stdout + built.stderr);
  if (!fs.existsSync(PAGE)){ console.log(`${pass} passed, ${fail} failed`); process.exit(1); }
  const browser = await chromium.launch(), errs = [];
  const p = await browser.newPage({viewport: {width: 1440, height: 900}}); p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + PAGE); await p.waitForFunction(() => window.LOFT && document.querySelector('.lf-app[data-ready]')); await p.evaluate(() => localStorage.clear()); await p.reload();
  await p.waitForFunction(() => window.LOFT && document.querySelector('.lf-app[data-ready]') && document.querySelector('.ar-head[data-track]'));
  const E = (f, a) => p.evaluate(f, a);
  const settle = () => p.waitForTimeout(120);

  // the shipped song is dense: every track shares some bar with every other, so whole-song the filter lights every
  // track (a finding, not a bug). Leave one track only its first clip, the intro, so lit and dim both mean something.
  const fix = await E(() => { const live = LOFT.R.clips.filter(c => c.mute !== '1'), span = c => Array.from({length: +c.bars}, (_, k) => +c.bar + k);
    let best = null; for (const c of live){ const bars = new Set(span(c)), w = new Set(live.filter(o => span(o).some(b => bars.has(b))).map(o => o.track)); if (!best || w.size < best.n) best = {clip: c.clip, track: c.track, n: w.size}; }
    LOFT.edit('leave ' + best.track + ' only ' + best.clip, R => R.clips.forEach(c => { if (c.track === best.track && c.clip !== best.clip) c.mute = '1'; })); return best; });
  // the answer, worked out here from the clips rows alone (not from cross.js)
  const truth = await E(() => { const live = LOFT.R.clips.filter(c => c.mute !== '1'), span = c => Array.from({length: +c.bars}, (_, k) => +c.bar + k);
    const of = t => { const bars = new Set(); live.filter(c => c.track === t).forEach(c => span(c).forEach(b => bars.add(b))); const w = new Set(); if (bars.size){ w.add(t); live.forEach(c => { if (span(c).some(b => bars.has(b))) w.add(c.track); }); } return {bars: [...bars].sort((a, b) => a - b), with: [...w].sort()}; };
    const all = LOFT.R.tracks.map(t => t.track), every = {}; all.forEach(t => { every[t] = of(t); });
    return {all, every}; });
  truth.pick = fix.track;
  const T = truth.pick, want = truth.every[T];
  ok(want.with.length > 1 && want.with.length < truth.all.length, 'the test track shares bars with some tracks and not others, so lit and dim both mean something', {T, want, n: truth.all.length});
  const about = await E(t => { const a = LOFT.cross.about(t); return {bars: [...a.bars].sort((x, y) => x - y), with: [...a.with].sort()}; }, T);
  ok(JSON.stringify(about) === JSON.stringify(want), 'what plays with a track is every track with an unmuted clip in one of its bars', {about, want});

  const head0 = await E(() => LOFT.history.head);
  // the way in: the track head's own right-click menu
  await p.click(`.ar-head[data-track="${T}"]`, {button: 'right'}); await settle();
  const item = await E(() => [...document.querySelectorAll('.lf-menu button')].map(b => b.textContent));
  ok(item.some(t => /^Show what plays with /.test(t)), 'the track menu offers "Show what plays with" the track', item);
  await p.click('.lf-menu button:has-text("Show what plays with")'); await settle();
  const heads = () => E(() => [...document.querySelectorAll('.ar-head[data-track]:not(.ar-autohead)')].map(el => ({t: el.dataset.track, dim: el.classList.contains('lf-cf-dim'), src: el.classList.contains('lf-cf-src')})));
  let H = await heads();
  ok(await E(() => LOFT.cross.track) === T && H.length === truth.all.length && H.every(x => x.dim === !want.with.includes(x.t)), 'the heads of exactly the tracks that never play with it dim', {H, want});
  ok(H.filter(x => x.src).map(x => x.t).join() === T, 'only the picked track wears the source ring', H);
  const clips = await E(() => [...document.querySelectorAll('.ar-clip[data-clip]')].map(el => { const c = LOFT.find('clips', {clip: el.dataset.clip}); return {track: c.track, bar: +c.bar, bars: +c.bars, mute: c.mute, dim: el.classList.contains('lf-cf-dim')}; }));
  const clipBad = clips.filter(c => { const lit = c.mute !== '1' && want.with.includes(c.track) && Array.from({length: c.bars}, (_, k) => c.bar + k).some(b => want.bars.includes(b)); return c.dim === lit; });
  ok(clips.length > 5 && !clipBad.length && clips.some(c => c.dim) && clips.some(c => !c.dim), 'a clip stays lit only when its track plays with the picked one and it covers one of those bars', clipBad.slice(0, 4));
  ok(await E(() => /Showing what plays with/.test((document.querySelector('.lf-cfchip') || {}).textContent || '')), 'a chip in the transport says what is showing');
  ok(await E(() => LOFT.history.head) === head0, 'showing it edits nothing: the history does not move');

  // the other panels: mixer strips (channel strips only) and routing boxes, by the same rows
  await E(() => LOFT.openPanel('mixer')); await settle();
  const strips = await E(() => [...document.querySelectorAll('.mx-strip')].map(el => ({s: el.dataset.strip, kind: el.dataset.kind, dim: el.classList.contains('lf-cf-dim')})));
  ok(strips.filter(s => s.kind === 'channel' && truth.all.includes(s.s)).every(s => s.dim === !want.with.includes(s.s)) && strips.some(s => s.dim), 'the mixer dims the same channel strips', strips);
  ok(strips.filter(s => s.kind !== 'channel').length > 0 && strips.filter(s => s.kind !== 'channel').every(s => !s.dim), 'buses, sends and the master never dim', strips.filter(s => s.kind !== 'channel'));
  await E(() => LOFT.openPanel('routing')); await settle();
  const nodes = await E(() => [...document.querySelectorAll('.rt-node[data-node]')].map(el => ({n: el.dataset.node, dim: el.classList.contains('lf-cf-dim')})));
  ok(nodes.length && nodes.every(x => x.dim === (truth.all.includes(x.n) && !want.with.includes(x.n))), 'the routing boxes dim the same tracks and nothing else', nodes);

  // a redraw (picking a clip repaints the arrangement) keeps the view
  const other = await E(t => LOFT.R.clips.find(c => c.track !== t).clip, T);
  await E(c => LOFT.select('clip', c), other); await p.waitForTimeout(200);
  H = await heads(); ok(H.every(x => x.dim === !want.with.includes(x.t)), 'after the panels redraw, the same heads are still dim', H);

  // an edit follows: mute one partner's clips in the shared bars and it drops out (then undo)
  const partner = want.with.find(t => t !== T);
  await E(t => LOFT.edit('mute ' + t, R => R.clips.forEach(c => { if (c.track === t) c.mute = '1'; })), partner); await p.waitForTimeout(200);
  ok(await E(t => !LOFT.cross.with.includes(t), partner) && (await heads()).find(x => x.t === partner).dim, 'muting every clip of a partner track takes it out of the lit set', {partner});
  await E(() => LOFT.undo()); await p.waitForTimeout(200);
  ok(await E(t => LOFT.cross.with.includes(t), partner), 'undo brings it back');

  // ways out: Esc, and the chip's ×; and X toggles on the picked track
  await p.keyboard.press('Escape'); await settle();
  ok(await E(() => LOFT.cross.track === null && !document.querySelector('.lf-cf-dim, .lf-cf-src, .lf-cfchip')), 'Esc shows everything again and leaves no dim, ring or chip');
  await E(t => { LOFT.select('track', t); document.body.focus(); }, T); await p.keyboard.press('x'); await settle();
  ok(await E(() => LOFT.cross.track) === T, 'X shows what plays with the picked track');
  await p.click('.lf-cfchip button'); await settle();
  ok(await E(() => LOFT.cross.track === null && !document.querySelector('.lf-cf-dim')), 'the chip\'s × shows everything again');

  // known-bad: a track that plays in no bar is refused, in words, and nothing dims
  await E(t => LOFT.edit('mute all ' + t, R => R.clips.forEach(c => { if (c.track === t) c.mute = '1'; })), T); await settle();
  const r = await E(t => ({ok: LOFT.cross.on(t), track: LOFT.cross.track, dim: document.querySelectorAll('.lf-cf-dim').length, toast: (document.querySelector('.lf-toast') || {}).textContent || ''}), T);
  ok(r.ok === false && r.track === null && r.dim === 0 && /plays in no bar/.test(r.toast), 'a track with every clip muted is refused in words and nothing dims', r);
  await E(() => LOFT.undo());
  // known-bad: a name that is not a track
  ok(await E(() => LOFT.cross.on('nope') === false && LOFT.cross.track === null), 'a name that is not a track is refused');

  ok(!errs.length, 'no page errors', errs);
  console.log(`${pass} passed, ${fail} failed`);
  await browser.close(); fs.rmSync(TMP, {recursive: true, force: true});
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error('CRASH', e); process.exit(1); });
