// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Audit3 AG-P0-9b: the live /door page runs on Derpy Home's origin with the API token in it, so a hostile value in
// an event, a pass, a folder name or a pilot report must be drawn as text, never as markup. This serves the live page
// (built by door.py with live=True) and a stand-in /api/door whose every string field carries an <img onerror>.
// Run: node modules/door/test_audit3_page.js PAGE.html   (test_audit3_door.py builds the page and runs this)
'use strict';
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const fs = require('fs');
const html = fs.readFileSync(process.argv[2], 'utf8');
const X = n => `<img src=x onerror="window.__xss=(window.__xss||0)+1" data-n="${n}">`;
const st = {installed: true,
  offer: {profile: X('profile'), enabled: true, targets: [X('target')], live: []},
  passes: [{pass: X('pass'), person: X('person'), agent: X('agent'), target: X('ptarget'), steps: X('steps'), expires: '2026-12-26T10:00:00Z' + X('exp')}],
  items: {'p:1': [X('src'), X('dst'), 'move'], 'p:2': [X('src2'), X('dst2'), 'mkdir']},
  events: [
    {at: '2026-12-26T09:00:00Z' + X('at'), pass: 'p', n: '1', state: 'blocked', verb: 'move', item: X('item'), code: X('code'), agent: X('ag'), source: 'slot'},
    {at: '2026-12-26T09:00:01Z', pass: 'p', n: '2', state: 'completed', verb: 'mkdir', item: X('item2'), code: '', agent: 'odalys', source: 'slot'},
    {at: '2026-12-26T09:00:02Z', pass: 'p', n: '1', state: 'completed', verb: 'undo', item: 'x', code: '', agent: 'owner', source: 'slot'},
    {at: '2026-12-26T09:00:03Z', pass: 'pilot', n: '0', state: 'acting', verb: '', item: X('pitem'), code: '', agent: X('pag'), source: X('psrc')},
    {at: '2026-12-26T09:00:04Z', pass: X('ppass'), n: '0', state: 'requested', verb: '', item: '', code: '', agent: '', source: 'slot'}]};
(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext();
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', e => errors.push(e.message));
  await ctx.route('http://door.test/**', rt => {
    const u = rt.request().url();
    if (u.endsWith('/api/door')) return rt.fulfill({status: 200, contentType: 'application/json', body: JSON.stringify(st)});
    if (u.endsWith('/door')) return rt.fulfill({status: 200, contentType: 'text/html', body: html});
    return rt.fulfill({status: 404, body: ''});
  });
  await p.goto('http://door.test/door');
  await p.waitForTimeout(4000);
    const r = await p.evaluate(() => ({xss: window.__xss || 0, imgs: document.querySelectorAll('img').length,
    shown: document.body.textContent.includes('onerror')}));
  await browser.close();
  // The security claim: no hostile value runs or draws as markup, and they do show as text. Values that aren't a
  // known state or crew member can make a drawing step stop (a page error, printed below); that isn't markup.
  const ok = r.xss === 0 && r.imgs === 0 && r.shown;
  if (errors.length) console.log('note: page errors from made-up states: ' + errors.join(' | '));
  console.log(ok ? 'ok: hostile values drawn as text' : 'FAIL ' + JSON.stringify(r) + ' ' + errors.join(' | '));
  process.exit(ok ? 0 : 1);
})().catch(e => { console.log('FAIL', e.message); process.exit(1); });
