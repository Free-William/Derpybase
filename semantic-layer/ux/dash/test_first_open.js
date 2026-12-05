// SPDX-License-Identifier: Apache-2.0
// The first screen: a first visit with no tab in the link opens on the starter dashboard, with a drawn chart above the
// fold at 1280x800 and 1440x900; a returning visitor (tip dismissed) or a #build link opens Build, as before.
// Each check has its known-bad twin. Run: node dash/test_first_open.js [studio.html]
const path = require('path');
const {chromium} = require('playwright');
const url = 'file://' + path.resolve(__dirname, '..', process.argv[2] || 'studio.html');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };
(async () => {
  const b = await chromium.launch();
  for (const [W, H] of [[1280, 800], [1440, 900]]) {
    const ctx = await b.newContext({viewport: {width: W, height: H}}), p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(e.message));
    await p.goto(url); await p.waitForTimeout(1500);
    const s = await p.evaluate(() => {
      const on = document.querySelector('#tabs button.on').dataset.tab;
      const charts = [...document.querySelectorAll('#tiles svg')].filter(x => x.getBoundingClientRect().width > 100);
      const top = charts.length ? Math.min(...charts.map(x => x.getBoundingClientRect().top)) : 1e9;
      return {on, top, n: charts.length, badge: document.querySelector('header .draft').textContent};
    });
    ok(s.on === 'dash', `${W}x${H}: first visit opens the dashboard (got ${s.on})`);
    ok(s.on !== 'build', `${W}x${H}: known-bad, first visit on Build`);
    ok(s.n >= 2 && s.top < H - 120, `${W}x${H}: a drawn chart starts above the fold (top ${Math.round(s.top)})`);
    ok(!(s.top >= H), `${W}x${H}: known-bad, every chart below the fold`);
    ok(s.badge === 'Invented data', `${W}x${H}: header states the data is invented (got ${s.badge})`);
    ok(errs.length === 0, `${W}x${H}: no page errors (${errs.join('; ')})`);
    // returning visitor: tip dismissed -> Build, as before
    await p.evaluate(() => localStorage.setItem('derpy-studio-welcome', 'seen')); await p.goto(url); await p.waitForTimeout(1000);
    const on2 = await p.evaluate(() => document.querySelector('#tabs button.on').dataset.tab);
    ok(on2 === 'build', `${W}x${H}: a returning visitor opens Build (got ${on2})`);
    ok(on2 !== 'dash', `${W}x${H}: known-bad, returning visitor forced onto the dashboard`);
    await ctx.close();
  }
  // a #build link on a first visit keeps Build
  const ctx = await b.newContext({viewport: {width: 1280, height: 800}}), p = await ctx.newPage();
  await p.goto(url + '#build'); await p.waitForTimeout(1000);
  const on3 = await p.evaluate(() => document.querySelector('#tabs button.on').dataset.tab);
  ok(on3 === 'build', `#build link opens Build on a first visit (got ${on3})`);
  await b.close();
  console.log(`${pass}/${pass + fail} first-open checks passed`); process.exit(fail ? 1 : 0);
})();
