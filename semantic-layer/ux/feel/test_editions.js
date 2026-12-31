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
  ok(await p.evaluate(() => localStorage.edition === 'enterprise'), 'Enterprise keeps its settings in its own scope');
  ok(await p.evaluate(() => !!document.querySelector('#clbar')), 'Enterprise shows its menu bar');
  for (const t of ['dash', 'build', 'flows']){ await p.evaluate(t => switchTab(t), t); await p.waitForTimeout(300);
    const a = await p.evaluate(() => FEEL.audit()); ok(a.length === 0, `Enterprise: no contrast failures on ${t}`, a.slice(0, 3)); }
  ok(p.errs.length === 0, 'Enterprise: no page errors', p.errs);
  await p.close();

  // Enterprise never changes plain Studio (the reviews of 12-31): open it, then plain Studio opens as it ships
  p = await open();
  const after = await state(p);
  ok(after.theme === plain.theme && after.forms.bar === 'off' && after.level === 'suggest' && !after.saved, 'plain Studio after an Enterprise visit opens as it ships', after);
  // a style chosen inside Enterprise is kept for Enterprise, and plain Studio never sees it
  await p.evaluate(() => FEEL.setStyle('cockpit')); await p.close();
  p = await open('?edition=enterprise');
  ok((await state(p)).style === 'enterprise', 'a style chosen in plain Studio does not reach Enterprise');
  await p.evaluate(() => FEEL.setStyle('deepfocus')); await p.close();
  p = await open('?edition=enterprise');
  const mine = await state(p);
  ok(mine.style === 'deepfocus' && mine.edition === 'enterprise', 'a style chosen inside Enterprise is kept there', mine);
  await p.close();
  p = await open();
  ok((await state(p)).style === 'cockpit', 'and plain Studio keeps its own', await state(p));
  // an edition named with percent-encoding (?edition=%65nterprise) is still Enterprise, and still kept apart (Codex, 12-31)
  p = await open('?edition=%65nterprise');
  ok((await state(p)).edition === 'enterprise' && await p.evaluate(() => localStorage.edition === 'enterprise'), 'an encoded edition name opens Enterprise in its own scope');
  await p.close();
  p = await open('?%65dition=enterprise');
  ok(await p.evaluate(() => localStorage.edition === 'enterprise'), 'an encoded parameter name is scoped too');
  await p.close();
  p = await open();
  ok((await state(p)).style === 'cockpit', 'plain Studio is untouched by encoded edition visits', await state(p));
  await p.close();
  p = await open('?%73tyle=bonkers');
  ok(await p.evaluate(() => localStorage.visit === true), 'an encoded ?style= visit saves nothing'); await p.close();
  p = await open();
  // a level picked after the style stays on the next visit
  await p.evaluate(() => { ADAPT.level('off'); }); await p.close();
  p = await open();
  ok((await state(p)).level === 'off', 'an Adapt level you pick stays (the style does not reset it each visit)');
  await p.close();
  // switching from Enterprise to any other style puts its bar and Adapt level back
  const ctx2 = await browser.newContext({viewport: {width: 1440, height: 900}});
  for (const s of (await (async () => { const q = await ctx2.newPage(); await q.goto('file://' + path.resolve(PAGE)); await q.waitForFunction(() => window.FEEL && FEEL.styles);
    const r = await q.evaluate(() => FEEL_ROWS.work_styles.filter(s => s.style !== 'enterprise')); await q.close(); return r; })())){
    const q = await ctx2.newPage(); await q.goto('file://' + path.resolve(PAGE) + '?edition=enterprise#build'); await q.waitForFunction(() => window.FEEL && FEEL.styles && window.FORMS && window.ADAPT);
    await q.waitForTimeout(200);
    const g = await q.evaluate(id => { FEEL.setStyle(id); return {bar: FORMS.get('bar'), level: ADAPT.level(), style: FEEL.style()}; }, s.style);
    ok(g.bar === s.bar && g.level === s.adapt && g.style === s.style, `Enterprise to ${s.style}: bar ${s.bar}, Adapt ${s.adapt}`, g);
    await q.evaluate(() => localStorage.clear()); await q.close();
  }
  await ctx2.close();

  await browser.close();
  console.log(`editions: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
function FEEL_ROWS_has(list, v){ return list.includes(v); }
