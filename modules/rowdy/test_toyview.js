// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// node modules/rowdy/test_toyview.js   (after build.py) : ToyView, the portable player, in Chromium.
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
    await p.evaluate(() => A.destroy()); ok(await p.evaluate(() => !document.querySelector('#a .tv')), `${label}: destroy removes it`);
    ok(!errs.length, `${label}: no errors ${errs.join(' | ')}`);
    await ctx.close();
  }
  await b.close();
  console.log(`toyview: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
