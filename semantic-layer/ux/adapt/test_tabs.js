// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for the adaptive workspace on the tabs beyond Build (adapt/tabs.csv): Flows and the Dashboard.
//  - the Tools tab shows on Build, Dashboard and Flows and nowhere else, and lists only that tab's tools;
//  - Flows: a tool whose home is far down the page counts as two actions there; the rules bring a copy to a strip above
//    the flow when the task calls for it; the copy works; it is swapped when the reason changes; the strip survives
//    Flows redrawing itself; Build's copies and Flows' copies never mix;
//  - Dashboard: the bar lists its tools and runs them; nothing is copied because nothing there is out of reach;
//  - the map, the cards and X-ray work on Flows too; no page errors.
// Run: node adapt/test_tabs.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const URL = 'file://' + path.resolve(PAGE);
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 500) : ''); } };

(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const errs = [];
  const ctx = await b.newContext({viewport: {width: 1440, height: 900}}), p = await ctx.newPage();
  p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto(URL + '#build'); await p.waitForFunction(() => window.DOCK && window.ADAPT && ADAPT.canvas && window.FLOWS);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); ADAPT.resting.wait = 1e7; switchTab('build'); });
  const vis = s => p.evaluate(s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }, s);
  const think = async () => { const r = await p.evaluate(() => { const r = ADAPT.think(); return r && {ok: r.ok}; }); await p.waitForTimeout(80); return r; };
  const go = async t => { await p.evaluate(t => switchTab(t), t); await p.waitForTimeout(500); };

  // ---- 1. which tabs
  const shown = {}; for (const t of ['build', 'map', 'dash', 'flows', 'hybrids']){ await go(t); shown[t] = await vis('#adtab'); }
  check('the Tools tab shows on Build, Dashboard and Flows and on no other tab', shown.build && shown.dash && shown.flows && !shown.map && !shown.hybrids, shown);

  // ---- 2. Flows
  await go('flows');
  check('on Flows nothing is copied until the workspace has thought', (await p.evaluate(() => ADAPT.onStrip())).length === 0);
  await p.keyboard.press('Control+.'); await p.waitForTimeout(150);
  const listed = await p.evaluate(() => [...document.querySelectorAll('#adbar .adgroup .adrow[data-adrow]')].map(r => r.dataset.adrow));
  check('the Tools bar on Flows lists the Flows tools and none of Build\'s', listed.length === 8 && listed.includes('flmovers') && listed.includes('flreset') && !listed.includes('undo') && !listed.includes('calc'), listed);
  check('the bar says which tab it is for, and the workspace switch (Build\'s folds) is not offered', /Flows/.test(await p.evaluate(() => document.getElementById('adtitle').textContent)) && !(await vis('#adbar .adws')));
  check('a tool far down the page says so and counts as two actions at its home', await p.evaluate(() => /far down the page/.test(document.querySelector('#adbar [data-adrow="flreset"] .adabout').textContent) && ADAPT.depth('flreset') === 2 && ADAPT.depth('flpin') === 1));
  check('the far tool really is below the fold at rest', await p.evaluate(() => document.querySelector('#v-flows [data-flreset]').getBoundingClientRect().top > innerHeight));
  await p.keyboard.press('Escape'); await p.waitForTimeout(80);
  let r = await think();
  check('Flows already shows its own "only members who moved" switch in view, so no rule copies it', !r && (await p.evaluate(() => ADAPT.onStrip())).length === 0 && await vis('#v-flows .fl-note [data-flmovers="1"]'));
  await p.keyboard.press('Control+.'); await p.waitForTimeout(120);
  await p.click('#adbar [data-adtool="flmovers"]'); await p.waitForTimeout(400);
  check('a far tool runs from the bar in two actions: only members who moved are drawn', await p.evaluate(() => !!FLOWS.movers));
  await p.click('#adbar [data-adtool="fleveryone"]'); await p.waitForTimeout(400);
  check('and Everyone puts them back', await p.evaluate(() => !FLOWS.movers));
  await p.keyboard.press('Escape'); await p.waitForTimeout(80);
  // a node edit
  await p.evaluate(() => { const el = document.querySelector('#v-flows input.fl-name'); el.scrollIntoView(); el.focus(); el.value = el.value + ' visits'; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); el.blur(); window.scrollTo(0, 0); document.querySelectorAll('.main, .view.on').forEach(e => { e.scrollTop = 0; }); }); await p.waitForTimeout(400);
  const edits = await p.evaluate(() => FLOWS.hist.length);
  if (edits){ await think(); await think(); await think();
    const s2 = await p.evaluate(() => ADAPT.onStrip());
    check('after a node edit, Reset nodes and Node rows come up to the strip', s2.includes('flreset') && s2.includes('flcsv'), s2);
    // found while re-recording Flows: by the time a node is edited the page is scrolled down to the picture
    const far = await p.evaluate(() => { const v = document.querySelector('#v-flows'); v.scrollTop = 900; const r = document.querySelector('#adstrip').getBoundingClientRect(), vr = v.getBoundingClientRect(); const top = document.elementFromPoint(r.left + 12, r.top + r.height / 2); const o = {scrolled: v.scrollTop, top: r.top, viewTop: vr.top, h: r.height, onTop: !!(top && top.closest('#adstrip'))}; v.scrollTop = 0; return o; });
    check('scrolled far down Flows, the strip stays in sight at the top of the view and nothing covers it', far.scrolled >= 800 && far.h > 0 && far.top >= far.viewTop - 1 && far.top < far.viewTop + 60 && far.onTop, far);
    check('the strip stands above the flow, with its reason announced', await p.evaluate(() => { const st = document.getElementById('adstrip'); return !!st.closest('#flowsmount') && st.getBoundingClientRect().top < 300 && st.getBoundingClientRect().width > 0 && /bottom of the page/.test(ADAPT.S.said) && ADAPT.depth('flreset') === 1; }));
    await p.click('#adstrip [data-adtool="flreset"]'); await p.waitForTimeout(400);
    check('Reset nodes on the strip resets them', await p.evaluate(() => !/ visits$/.test(document.querySelector('#v-flows input.fl-name').value)));
  } else check('renaming a node is a node edit the signal can see', false, 'FLOWS.hist stayed empty');
  // tabs keep their own copies
  await go('build');
  check('Flows copies do not follow to Build', !(await p.evaluate(() => ADAPT.onStrip())).some(t => /^fl/.test(t)) && !(await p.evaluate(() => !!document.querySelector('#buildpane [data-adcopy^="fl"]'))));
  await p.evaluate(() => { ADAPT.setWorkspace('focus'); state.rows = ['month']; renderBuild(); ADAPT.think(); }); await p.waitForTimeout(150);
  check('Build has its own copies', (await p.evaluate(() => ADAPT.onStrip())).includes('calc'));
  await go('flows');
  check('and Build rules do not run on Flows', !(await p.evaluate(() => { ADAPT.think(); return ADAPT.onStrip(); })).includes('calc'));
  // canvas pieces on Flows
  await p.keyboard.press('Control+.'); await p.click('#adbar [data-adzoom="map"]'); await p.waitForTimeout(120);
  check('the map on Flows draws the eight Flows tools', await p.evaluate(() => document.querySelectorAll('#admap .admark').length) === 8);
  const v = await p.evaluate(() => ADAPT.canvas.verdict('flcsv', 'bar'));
  check('a far tool cannot fold, and the map says it can have a copy instead', v.ok === false && /copy on the strip/.test(v.text), v);
  await p.focus('#admap [data-admark="flhow"]'); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(120);
  check('moving a far tool to the strip on the map works', (await p.evaluate(() => ADAPT.onStrip())).includes('flhow'));
  await p.evaluate(() => ADAPT.canvas.peek('flhow', document.querySelector('#admap [data-admark="flhow"]'), true)); await p.waitForTimeout(60);
  check('its card says where its home is', /far down the page/.test(await p.evaluate(() => document.querySelector('#adpeek .adpk').textContent)));
  await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); await p.waitForTimeout(80);
  await p.evaluate(() => ADAPT.canvas.xray(true, true)); await p.waitForTimeout(60);
  check('X-ray on Flows labels the copy and the home in view', await p.evaluate(() => document.querySelectorAll('#adxray .adxb.copy').length >= 1 && document.querySelectorAll('#adxray .adxb.home').length >= 1), await p.evaluate(() => document.getElementById('adxray').innerHTML.length));
  await p.evaluate(() => ADAPT.canvas.xray(false));

  // ---- 3. Dashboard
  await go('dash');
  await p.keyboard.press('Control+.'); await p.click('#adbar [data-adzoom="guide"]'); await p.waitForTimeout(150);
  const dl = await p.evaluate(() => [...document.querySelectorAll('#adbar .adgroup .adrow[data-adrow]')].map(r => r.dataset.adrow));
  check('the Tools bar on the Dashboard lists its three tools', dl.sort().join() === 'dbuild,dlayers,dslicer', dl);
  await p.click('#adbar [data-adtool="dslicer"]'); await p.waitForTimeout(300);
  check('a Dashboard tool runs from the bar', await vis('.dsl-list, [data-dslpick]'));
  await p.keyboard.press('Escape'); await p.waitForTimeout(100);
  await think();
  check('nothing is copied on the Dashboard: none of its tools is out of reach', (await p.evaluate(() => ADAPT.onStrip())).length === 0);

  check('no page errors', errs.length === 0, errs.slice(0, 4));
  await b.close();
  console.log(`${n - failed.length} of ${n} checks pass`);
  process.exit(failed.length ? 1 : 0);
})();
