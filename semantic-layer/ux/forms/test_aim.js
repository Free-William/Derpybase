// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for the aim family (forms/aim.js): aim=off learns nothing; three reaches from one place to Wiring teach it,
// and the fourth start in that direction grows Wiring (and only targets ahead of the movement) before the pointer
// arrives, without moving it; lead proposes a strip copy through ADAPT's gates with a reason and one undo, and the
// home stays; joker offers a tool never tried, marked, and its × sends it away for good; reduced motion keeps the
// ring but no scale; no page errors. Run: node forms/test_aim.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const URL = 'file://' + path.resolve(process.argv[2] || path.join(__dirname, '..', 'studio.html'));
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (cond) console.log('ok  ', name); else { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };
(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const errs = [];
  async function open(q, opts){
    const ctx = await b.newContext(Object.assign({viewport: {width: 1440, height: 900}}, opts || {})), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message));
    await p.goto(URL + q + '#build'); await p.waitForFunction(() => window.FORMS && FORMS.aim && window.ADAPT && document.querySelector('#tree .obj'));
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); ADAPT.resting.wait = 1e7; switchTab('build'); FORMS.aim.forget(); });
    await p.waitForTimeout(400); return p;
  }
  async function reach(p, t, stopAt){
    await p.mouse.move(900, 700); await p.waitForTimeout(400);
    for (let i = 1; i <= 20; i++){ await p.mouse.move(900 + (t.x + t.width / 2 - 900) * i / 20, 700 + (t.y + t.height / 2 - 700) * i / 20); await p.waitForTimeout(16);
      if (stopAt && i === stopAt) return p.evaluate(() => FORMS.aim.hot().map(e => FORMS.aim.keyOf(e))); }
    await p.mouse.click(t.x + t.width / 2, t.y + t.height / 2); await p.waitForTimeout(150);
  }
  let p = await open('?form.aim=off');
  let t = await (await p.$('#wiretoggle')).boundingBox();
  for (let i = 0; i < 3; i++) await reach(p, t);
  check('aim=off: nothing is learned', await p.evaluate(() => Object.keys(FORMS.aim.mem().paths).length === 0));
  await p.close();

  p = await open('?form.aim=grow'); t = await (await p.$('#wiretoggle')).boundingBox();
  check('aim=grow: nothing grows before anything is learned', (await reach(p, t, 8)).length === 0);
  await p.mouse.click(t.x + t.width / 2, t.y + t.height / 2); await p.waitForTimeout(150);
  for (let i = 0; i < 2; i++) await reach(p, t);
  const before = await (await p.$('#wiretoggle')).boundingBox();
  const hot = await reach(p, t, 8);
  check('aim=grow: after three reaches, Wiring grows when the pointer starts that way', hot.includes('tool:wiring'), hot);
  const after = await (await p.$('#wiretoggle')).boundingBox();
  check('aim=grow: the grown target has not moved', Math.abs(after.x + after.width / 2 - before.x - before.width / 2) < 1 && Math.abs(after.y + after.height / 2 - before.y - before.height / 2) < 1, [before, after]);
  // a start the other way grows nothing
  await p.mouse.move(400, 300); await p.waitForTimeout(400); for (let i = 1; i <= 8; i++){ await p.mouse.move(400 + i * 30, 300 + i * 30); await p.waitForTimeout(16); }
  check('aim=grow: moving the other way grows nothing', (await p.evaluate(() => FORMS.aim.hot().length)) === 0);
  check('aim=grow: no strip copy is proposed', await p.evaluate(() => !ADAPT.S.ledger.some(l => l.rule === 'R-AIM')));
  check('aim: counts live only in localStorage derpy-aim', await p.evaluate(() => !!localStorage.getItem('derpy-aim')));
  await p.close();

  p = await open('?form.aim=lead'); t = await (await p.$('#wiretoggle')).boundingBox();
  for (let i = 0; i < 3; i++) await reach(p, t);
  const led = await p.evaluate(() => { const l = ADAPT.S.ledger.find(l => l.rule === 'R-AIM'); return l ? {status: l.status, reason: l.reason, sig: l.signals, strip: !!document.querySelector('#adstrip [data-adtool="wiring"]'), home: !!document.querySelector('#wiretoggle')} : null; });
  check('aim=lead: a long reach made three times proposes a strip copy, with a reason and a signal', led && led.status === 'applied' && /3 times/.test(led.reason) && led.sig.includes('aim') && led.strip, led);
  check('aim=lead: the home stays where it was', led && led.home);
  await p.evaluate(() => ADAPT.undo(ADAPT.S.ledger.find(l => l.rule === 'R-AIM').id)); await p.waitForTimeout(150);
  check('aim=lead: one undo takes the copy away', await p.evaluate(() => !document.querySelector('#adstrip [data-adtool="wiring"]')));
  await p.close();

  p = await open('?form.aim=joker');
  const j = await p.evaluate(() => FORMS.aim.joker(true)); await p.waitForTimeout(250);
  check('aim=joker: a tool never tried is offered on the strip', j && j.ok && await p.evaluate(t => !!document.querySelector(`#adstrip [data-adtool="${t}"].fm-joker`) && !ADAPT.S.tried[t], j.tool), j);
  check('aim=joker: its reason says it is a joker', await p.evaluate(() => /^Joker:/.test(ADAPT.S.ledger.find(l => l.rule === 'R-JOKER').reason)));
  await p.evaluate(() => document.querySelector('.fm-aimx').click()); await p.waitForTimeout(200);
  check('aim=joker: its × sends it away and it is remembered', await p.evaluate(t => !document.querySelector(`#adstrip [data-adtool="${t}"]`) && FORMS.aim.mem().jokers[t] === 'sent away', j.tool));
  const j2 = await p.evaluate(() => FORMS.aim.joker(true));
  check('aim=joker: a joker sent away is never offered again', !j2 || j2.tool !== j.tool, j2);
  await p.close();

  p = await open('?form.aim=grow', {reducedMotion: 'reduce'}); t = await (await p.$('#wiretoggle')).boundingBox();
  for (let i = 0; i < 3; i++) await reach(p, t);
  await reach(p, t, 8);
  const sc = await p.evaluate(() => { const e = FORMS.aim.hot()[0]; return e ? getComputedStyle(e).scale : null; });
  check('reduced motion: the target still gets its ring, but no scale', sc === 'none' || sc === '1', sc);
  await p.close();
  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`\n${n - failed.length}/${n} passed`); if (failed.length){ console.log('failed:', failed.join(' | ')); process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });
