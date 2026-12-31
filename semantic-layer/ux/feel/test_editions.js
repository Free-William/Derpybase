// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Editions (feel/editions.csv): an edition is a row naming the work style it opens with. Enterprise opens as a familiar
// corporate BI tool (Will, 2026-12-30): the Desk layout, a menu bar, nothing that moves or grows by itself, and Adapt
// asking first. Studio opens as it always has. A style the person chose themselves still wins over an edition.
// Run: node feel/test_editions.js
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = path.join(__dirname, '..', 'studio.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 400) : '')); } };
(async () => {
  const opts = process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {};
  const browser = await chromium.launch(opts);
  const ctx = await browser.newContext({viewport: {width: 1440, height: 900}});
  const open = async (q, ready) => { const p = await ctx.newPage(); p.errs = []; p.on('pageerror', e => p.errs.push(e.message));
    await p.goto('file://' + path.resolve(PAGE) + (q || '') + '#build'); await p.waitForFunction(() => window.FEEL && FEEL.styles && window.FORMS && window.ADAPT);
    await p.waitForTimeout(400); return p; };
  const state = p => p.evaluate(() => ({style: FEEL.style(), edition: FEEL.edition && FEEL.edition(), theme: FEEL.theme, level: ADAPT.level(),
    ws: ADAPT.S.ws, forms: FORMS.all(), saved: localStorage.getItem('derpy-style')}));

  let p = await open();
  const rows = await p.evaluate(() => FEEL_ROWS.editions || []);
  const by = Object.fromEntries(rows.map(r => [r.edition, r]));
  ok(by.studio && by.enterprise, 'Studio and Enterprise are edition rows', rows);
  ok(by.enterprise && FEEL_ROWS_has(await p.evaluate(() => FEEL_ROWS.work_styles.map(s => s.style)), by.enterprise.style),
     'the Enterprise edition names a work style that is a row', by.enterprise);
  const plain = await state(p);
  ok(plain.forms.bar === 'off' && plain.level === 'suggest', 'Studio with no edition opens as it ships', plain);
  await p.close();

  p = await open('?edition=enterprise');
  const ent = await state(p);
  ok(ent.edition === 'enterprise', 'the page knows it is Enterprise', ent.edition);
  ok(ent.style === 'enterprise' && ent.theme === 'boardroom' && ent.ws === 'classic', 'Enterprise opens in its work style', ent);
  const want = {shell: 'desk', menu: 'list', bar: 'classic', lean: 'off', aim: 'off', rig: 'none', hover: 'tip', deck: 'home'};
  for (const [f, v] of Object.entries(want)) ok(ent.forms[f] === v, `Enterprise: ${f} is ${v}`, ent.forms[f]);
  ok(ent.level === 'ask', 'Enterprise: Adapt asks first', ent.level);
  ok(!ent.saved, 'an edition from the URL saves nothing', ent.saved);
  ok(await p.evaluate(() => !!document.querySelector('#clbar')), 'Enterprise shows its menu bar');
  for (const t of ['dash', 'build', 'flows']){ await p.evaluate(t => switchTab(t), t); await p.waitForTimeout(300);
    const a = await p.evaluate(() => FEEL.audit()); ok(a.length === 0, `Enterprise: no contrast failures on ${t}`, a.slice(0, 3)); }
  ok(p.errs.length === 0, 'Enterprise: no page errors', p.errs);
  await p.close();

  // yours wins: a style the person chose is kept over an edition's default
  p = await open();
  await p.evaluate(() => FEEL.setStyle('cockpit'));
  await p.close();
  p = await open('?edition=enterprise');
  const mine = await state(p);
  ok(mine.style === 'cockpit' && mine.edition === 'enterprise', 'a style you chose wins over the edition', mine);
  await p.close();

  await browser.close();
  console.log(`editions: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
function FEEL_ROWS_has(list, v){ return list.includes(v); }
