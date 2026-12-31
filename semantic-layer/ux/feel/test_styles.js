// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Work styles (feel/styles.js + feel/work_styles.csv): each row's theme, workspace and presentations exist, opening a
// style applies all four parts, every style passes the contrast audit on Dashboard, Build and Flows, a style is not
// saved when it comes from the URL, and choosing another theme makes the style "your own". Run: node feel/test_styles.js
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = path.join(__dirname, '..', 'studio.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 400) : '')); } };
(async () => {
  const opts = process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {};
  const browser = await chromium.launch(opts);
  const ctx = await browser.newContext({viewport: {width: 1440, height: 900}});   // one device: what a visit saves, the next one reads
  const open = async q => { const p = await ctx.newPage(); p.errs = []; p.on('pageerror', e => p.errs.push(e.message));
    await p.goto('file://' + path.resolve(PAGE) + (q || '') + '#dash'); await p.waitForFunction(() => window.FEEL && FEEL.styles); await p.waitForTimeout(400); return p; };
  let p = await open();
  const R = await p.evaluate(() => ({styles: FEEL_ROWS.work_styles, themes: FEEL_ROWS.themes.map(t => t.theme), ws: ADAPT.ROWS.workspaces.map(w => w.workspace),
    pres: ADAPT.ROWS.presentations.map(r => r.family + ':' + r.presentation)}));
  ok(R.styles.length >= 8, 'eight or more work styles', R.styles.length);
  for (const s of R.styles){
    ok(R.themes.includes(s.theme), `${s.style}: its theme is a row`, s.theme);
    ok(R.ws.includes(s.workspace), `${s.style}: its workspace is an Adapt row`, s.workspace);
    ok(R.pres.includes('toolbuttons:' + s.toolbuttons) && R.pres.includes('toolsbar:' + s.toolsbar), `${s.style}: its presentations are Adapt rows`, s);
    ok(['compact', 'regular', 'roomy'].includes(s.density), `${s.style}: a known density`, s.density);
  }
  await p.click('#feelopen'); await p.waitForTimeout(200);
  ok(await p.evaluate(n => document.querySelectorAll('#feelmenu input[name=feelstyle]').length === n, R.styles.length), 'the Feel menu leads with every work style');
  await p.close();
  for (const s of R.styles){
    p = await open('?style=' + s.style);
    const got = await p.evaluate(() => ({style: FEEL.style(), theme: FEEL.theme, ws: ADAPT.S.ws, pres: ADAPT.S.pres, dens: document.body.dataset.density, saved: localStorage.getItem('derpy-style')}));
    ok(got.style === s.style && got.theme === s.theme && got.ws === s.workspace && got.pres.toolbuttons === s.toolbuttons && got.pres.toolsbar === s.toolsbar && got.dens === s.density, `${s.style}: opening it applies theme, workspace, presentations and density`, got);
    ok(!got.saved, `${s.style}: a style from the URL is not saved`, got.saved);
    ok(await p.evaluate(() => localStorage.visit === true), `${s.style}: a URL style's visit writes nothing to the device`);
    for (const t of ['dash', 'build', 'flows']){ await p.evaluate(t => switchTab(t), t); await p.waitForTimeout(300);
      const a = await p.evaluate(() => FEEL.audit()); ok(a.length === 0, `${s.style}: no contrast failures on ${t}`, a.slice(0, 3)); }
    ok(p.errs.length === 0, `${s.style}: no page errors`, p.errs);
    await p.close();
  }
  // after every URL style above, plain Studio still opens as it ships (nothing the visits did was kept)
  p = await open();
  const fresh = await p.evaluate(() => ({theme: FEEL.theme, bar: FORMS.get('bar'), level: ADAPT.level(), style: FEEL.style()}));
  ok(fresh.theme === 'studio' && fresh.bar === 'off' && fresh.level === 'suggest' && fresh.style === null, 'URL styles leave plain Studio as it ships', fresh);
  await p.evaluate(() => FEEL.setStyle('cockpit'));
  ok(await p.evaluate(() => localStorage.getItem('derpy-style') === 'cockpit' && FEEL.style() === 'cockpit'), 'a style chosen in the page is saved');
  await p.evaluate(() => FEEL.setTheme('paper'));
  ok(await p.evaluate(() => FEEL.style() === null), 'another theme makes the style your own');
  await browser.close();
  console.log(`work styles: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
