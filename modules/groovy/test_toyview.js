// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// node modules/groovy/test_toyview.js   (after build.py) : ToyView, the portable player, in Chromium.
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); }
const PAGE = 'file://' + path.join(__dirname, 'toyview-demo.html');
let pass = 0, fail = 0;
const ok = (c, w) => { if (c) pass++; else { fail++; console.log('FAIL ' + w); } };
(async () => {
  const b = await chromium.launch();
  for (const [w, h, label, rm] of [[1280, 900, 'desktop', 'no-preference'], [390, 844, 'phone', 'no-preference'], [1280, 900, 'reduced', 'reduce']]){
    const ctx = await b.newContext({viewport: {width: w, height: h}, reducedMotion: rm}), p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
    // refuse HTML strings anywhere on the page, as the Power BI visual's lint does
    await p.addInitScript(() => { for (const k of ['innerHTML', 'outerHTML']){ const d = Object.getOwnPropertyDescriptor(Element.prototype, k); Object.defineProperty(Element.prototype, k, {get: d.get, set(v){ window.HTMLSET = (window.HTMLSET || 0) + 1; d.set.call(this, v); }}); } });
    await p.goto(PAGE); await p.waitForFunction(() => window.A && window.B);
    ok(await p.evaluate(() => !window.HTMLSET), `${label}: no HTML strings set`);
    ok(await p.evaluate(() => A.state.sound === 'none' && !window.SOUND), `${label}: no sound before a click`);
    ok(await p.evaluate(() => A.state.channels === 9 && A.state.notes === ToyView.SHIPPED.notes.length), `${label}: shipped rows drawn (9 channels)`);
    ok(await p.evaluate(() => Object.isFrozen(ToyView.SHIPPED)), `${label}: SHIPPED is read-only`);
    ok(await p.evaluate(() => document.querySelectorAll('#a .tv-cell.on').length > 10), `${label}: notes light their cells`);
    const hs = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth); ok(hs <= 1, `${label}: no sideways page scroll (${hs})`);
    ok(await p.evaluate(() => document.querySelector('#a .tv-play').classList.contains('invite')), `${label}: Play invites before first use`);
    // the first click: the bar keeps its height, so Play doesn't move under the pointer
    const y0 = await p.evaluate(() => document.querySelector('#a .tv-play').getBoundingClientRect().top);
    await p.dispatchEvent('#a .tv-play', 'pointerdown'); const y1 = await p.evaluate(() => document.querySelector('#a .tv-play').getBoundingClientRect().top);
    ok(Math.abs(y1 - y0) < 1, `${label}: Play stays put on the first pointerdown (${y0} -> ${y1})`);
    // B: Studio's toy shape, visual only
    ok(await p.evaluate(() => B.state.channels === 7 && B.state.notes === 14), `${label}: toy shape becomes 7 pad channels`);
    ok(await p.evaluate(() => /Visual only/.test(document.querySelector('#b .tv-note').textContent)), `${label}: visual-only note shown`);
    await p.evaluate(() => B.play()); await p.waitForTimeout(1600);
    const sb = await p.evaluate(() => B.state);
    ok(sb.playing && sb.fired > 4, `${label}: visual-only plays (${sb.fired} hits)`);
    ok(await p.evaluate(() => window.STEP != null), `${label}: onStep called`);
    ok(await p.evaluate(() => document.querySelectorAll('#b .tv-cell.now').length === 7), `${label}: playhead column lit`);
    if (label === 'reduced') ok(sb.balls === 0 && sb.landed === 0, `${label}: no balls with reduced motion`);
    else ok(sb.balls > 0 && sb.landed > 4, `${label}: balls flow (${sb.balls} balls, ${sb.landed} landings)`);
    await p.evaluate(() => B.setTempo(150)); ok(await p.evaluate(() => B.state.bpm === 150 && /150/.test(document.querySelector('#b .tv-dim').textContent)), `${label}: setTempo`);
    await p.evaluate(() => B.stop()); ok(await p.evaluate(() => !B.state.playing && !document.querySelector('#b .tv-cell.now')), `${label}: stop clears the playhead`);
    // A: a click inside wakes sound
    await p.click('#a .tv-play'); await p.waitForTimeout(900);
    const sa = await p.evaluate(() => A.state);
    ok(await p.evaluate(() => window.SOUND === 'running' || window.SOUND === 'suspended'), `${label}: onSound reported (${await p.evaluate(() => window.SOUND)})`);
    ok(sa.playing && sa.sound !== 'none', `${label}: sound made after the click (${sa.sound})`);
    ok(await p.evaluate(() => document.querySelector('#a .tv-play').getAttribute('aria-pressed') === 'true'), `${label}: play button pressed state`);
    await p.selectOption('#a .tv-sel', '__song'); await p.waitForTimeout(400); ok(await p.evaluate(() => A.state.mode === 'song' && A.state.playing), `${label}: song mode keeps playing`);
    // filtering while it plays: setRows keeps the clock, the step, the sound and playing
    const before = await p.evaluate(() => ({ctx: A.state.sound, fired: A.state.fired}));
    await p.evaluate(() => { window.CTX0 = null; A.setRows({notes: ToyView.SHIPPED.notes.filter(n => n.channel !== 'hat')}); });
    await p.waitForTimeout(500);
    const after = await p.evaluate(() => A.state);
    ok(after.playing && after.fired > before.fired && after.sound === before.ctx, `${label}: setRows keeps playing with the same sound (${after.sound})`);
    ok(await p.evaluate(() => !document.querySelector('#a .tv-name') || ![...document.querySelectorAll('#a .tv-cell.on')].some(c => c.style.getPropertyValue('--c') === ToyView.SHIPPED.channels.find(x => x.channel === 'hat').color)), `${label}: setRows redrew without the filtered notes`);
    ok(await p.evaluate(() => document.querySelectorAll('#a .tv-song i.now').length === 1), `${label}: song strip lights the playing section`);
    await p.evaluate(() => A.destroy()); ok(await p.evaluate(() => !document.querySelector('#a .tv')), `${label}: destroy removes it`);
    ok(!errs.length, `${label}: no errors ${errs.join(' | ')}`);
    await ctx.close();
  }
  // tiles: the grid fills a wide tile and every row fits a small one
  for (const [tw, th] of [[900, 460], [400, 300]]){
    const p = await b.newPage({viewport: {width: 1000, height: 700}}); await p.goto(PAGE); await p.waitForFunction(() => window.A);
    const r = await p.evaluate(([tw, th]) => { A.destroy(); B.destroy(); const el = document.getElementById('a'); el.style.width = tw + 'px'; el.style.height = th + 'px';
      const v = ToyView.draw(el, ToyView.SHIPPED, {audio: null}); const w = el.querySelector('.tv-wrap').getBoundingClientRect(), cells = [...el.querySelectorAll('.tv-cell')], last = cells[cells.length - 1].getBoundingClientRect();
      return {gap: w.bottom - last.bottom, clipped: last.bottom > w.bottom + 1, h: last.height}; }, [tw, th]);
    ok(!r.clipped, `${tw}x${th}: last row fits (${JSON.stringify(r)})`);
    if (tw === 900) ok(r.gap < 40, `${tw}x${th}: grid fills the tile (${Math.round(r.gap)}px left)`);
    await p.close();
  }
  await b.close();
  console.log(`toyview: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
