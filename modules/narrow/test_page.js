// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// node modules/narrow/test_page.js   (after build.py) : the workbook in Chromium, driven like a person would.
'use strict';
const path = require('path');
const { chromium } = require('playwright');
const PAGE = 'file://' + path.join(__dirname, 'narrow.html');
let pass = 0, fail = 0;
function ok(c, w){ if (c) pass++; else { fail++; console.log('FAIL ' + w); } }

(async () => {
  const b = await chromium.launch();
  for (const [w, h, label] of [[1440, 950, 'desktop'], [1100, 900, 'laptop'], [390, 844, 'phone']]){
    const p = await b.newPage({ viewport: { width: w, height: h } });
    const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
    await p.goto(PAGE); await p.waitForSelector('html[data-ready="1"]', { timeout: 30000 });
    const hs = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    ok(hs <= 1, `${label}: no sideways scroll (${hs}px)`);
    ok(await p.evaluate(() => !NARROW.feel.sound), `${label}: sound off by default`);
    if (label !== 'desktop'){ ok(!errs.length, `${label}: no errors ${errs.join(' | ')}`); await p.close(); continue; }

    ok((await p.getAttribute('#kcount', 'data-v')) === '119390', 'starts with every booking');
    // add a condition through the menu, pick a value
    await p.click('#addbtn'); ok(await p.isVisible('#addpop'), 'condition menu opens');
    ok(await p.locator('#addpop .grp').first().textContent().then(t => /tall side/.test(t)), 'tall-only attributes listed first');
    await p.click('#addpop [data-add="deposit_type"]');
    ok(await p.locator('.cond').count() === 1, 'condition added');
    const chip = p.locator('.cond .chip', { hasText: 'Non Refund' });
    ok(/14,587/.test(await chip.textContent()), 'chip shows its count before you press it');
    await chip.click(); await p.waitForTimeout(600);
    ok((await p.getAttribute('#kcount', 'data-v')) === '14587', 'key set narrows to 14,587');
    ok(/deposit_type = 'Non Refund'/.test(await p.textContent('#exprtext')), 'expression follows');
    ok(/99\.4%/.test(await p.textContent('#kpis')), 'star tiles read only the key set (99.4% canceled)');
    // a second condition counts within the set so far
    await p.click('#addbtn'); await p.click('#addpop [data-add="hotel"]');
    const city = p.locator('.cond').nth(1).locator('.chip', { hasText: 'City hotel' });
    ok(/12,868/.test(await city.textContent()), 'second step counts inside the first');
    await city.click(); await p.waitForTimeout(300);
    ok((await p.getAttribute('#kcount', 'data-v')) === '12868', 'and narrows again');
    // or / and not
    await p.locator('.cond').nth(1).locator('[data-op="not"]').click(); await p.waitForTimeout(300);
    ok((await p.getAttribute('#kcount', 'data-v')) === String(14587 - 12868), 'and not removes them');
    // undo / redo
    await p.keyboard.press('Control+z'); await p.waitForTimeout(200);
    ok((await p.getAttribute('#kcount', 'data-v')) === '12868', 'Ctrl+Z undoes');
    await p.keyboard.press('Control+Shift+z'); await p.waitForTimeout(200);
    ok((await p.getAttribute('#kcount', 'data-v')) === String(14587 - 12868), 'Ctrl+Shift+Z redoes');
    await p.keyboard.press('Control+z');
    // star cross-filter does not change the key set
    const before = await p.getAttribute('#kcount', 'data-v');
    await p.locator('#c_market_segment g.m').nth(1).click(); await p.waitForTimeout(300);
    ok(await p.locator('.fchip').count() === 1, 'star filter chip appears');
    ok((await p.getAttribute('#kcount', 'data-v')) === before, 'star filter leaves the key set alone');
    await p.locator('.fchip button').click(); ok(await p.locator('.fchip').count() === 0, 'star filter removed');
    // keyboard on a bar
    await p.locator('#c_hotel g.m').first().focus(); await p.keyboard.press('Enter'); await p.waitForTimeout(200);
    ok(await p.locator('.fchip').count() === 1, 'Enter on a focused bar filters');
    await p.waitForTimeout(50); ok(await p.evaluate(() => document.activeElement.matches('#c_hotel g.m')), 'focus stays on the bar after it filters');
    await p.click('#clearf');
    // what the tall side knows -> + narrow adds a condition
    const n0 = await p.locator('.cond').count();
    ok(await p.locator('#c_lift [data-back]').count() > 0, 'tall-side suggestions listed');
    await p.locator('#c_lift [data-back]').first().click(); await p.waitForTimeout(300);
    ok(await p.locator('.cond').count() === n0 + 1, '+ narrow adds the suggestion as a condition');
    // table view
    await p.click('[data-table="market_segment"]'); ok(await p.locator('#c_market_segment table').count() === 1, 'chart switches to a table');
    // drawer
    await p.locator('#c_list tr[data-key]').first().click(); await p.waitForTimeout(350);
    ok(await p.evaluate(() => document.querySelector('#drawer').classList.contains('open')), 'a booking opens its tall rows');
    ok(await p.locator('#dbody tr').count() >= 26, 'one row per attribute');
    await p.keyboard.press('Escape'); ok(await p.evaluate(() => !document.querySelector('#drawer').classList.contains('open')), 'Escape closes it');
    // link round trip
    const url = p.url(); ok(/#w=/.test(url), 'state is in the link');
    const p2 = await b.newPage({ viewport: { width: 1440, height: 950 } }); await p2.goto(url); await p2.waitForSelector('html[data-ready="1"]');
    ok((await p2.getAttribute('#kcount', 'data-v')) === (await p.getAttribute('#kcount', 'data-v')), 'the link reopens the same key set'); await p2.close();
    // the families story's expression has its brackets (it runs left to right)
    await p.evaluate(() => NARROW.play(NARROW.stories().find(s => s.id === 'families'))); await p.waitForTimeout(2600);
    ok((await p.textContent('#exprtext')).includes('(children = 1+ or babies = 1+) and parking'), 'expression brackets an or before an and');
    // a value search belongs to its condition: remove the condition, the next one starts clean
    await p.click('#reset'); await p.click('#addbtn'); await p.click('#addpop [data-add="agent"]');
    await p.fill('.cond [data-search]', 'zzzz'); await p.click('.cond [data-rm]');
    await p.click('#addbtn'); await p.click('#addpop [data-add="agent"]');
    ok(await p.locator('.cond .chip[data-v]').count() > 0, 'a new condition does not inherit an old search');
    await p.click('#reset');
    // every story plays and its sentence matches the tiles
    for (const st of await p.evaluate(() => NARROW.stories().map(s => s.id))){
      await p.evaluate(id => NARROW.play(NARROW.stories().find(s => s.id === id)), st); await p.waitForTimeout(2600);
      const t = await p.textContent('#storytext'), k = await p.getAttribute('#kcount', 'data-v');
      ok(t.replace(/,/g, '').includes(k + ' bookings'), `story ${st}: sentence names the set (${k})`);
    }
    // sound: captions with sound off, then sound on logs cues
    await p.click('#captions'); await p.locator('.chip').first().click(); await p.waitForTimeout(100);
    ok(await p.evaluate(() => document.querySelector('#cap').classList.contains('on')), 'captions show with sound off');
    await p.click('#sound'); ok(await p.evaluate(() => NARROW.feel.sound && !!NARROW.feel.ac), 'sound on starts the audio context');
    // less motion, dark theme
    await p.click('#calm'); ok(await p.evaluate(() => document.documentElement.classList.contains('calm')), 'less motion switch');
    await p.click('#theme'); ok(await p.evaluate(() => document.documentElement.dataset.theme === 'dark'), 'dark theme');
    ok(!errs.length, `desktop: no errors ${errs.join(' | ')}`);
    await p.close();
  }
  // the claims data set: members as keys, claims as the fact
  {
    const p = await b.newPage({ viewport: { width: 1440, height: 950 } });
    const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
    await p.goto(PAGE); await p.waitForSelector('html[data-ready="1"]');
    await p.click('#addbtn'); await p.click('#addpop [data-add="deposit_type"]'); await p.locator('.cond .chip', { hasText: 'Non Refund' }).click();
    await p.click('[data-ds="claims"]'); await p.waitForFunction(() => window.DS && DS.set.id === 'claims');
    ok((await p.getAttribute('#kcount', 'data-v')) === '12000', 'claims: starts with every member');
    ok(/12\.\d%|96\.5%/.test(await p.textContent('#kpis')) && /\$231\.20/.test(await p.textContent('#kpis')), 'claims: everyone PMPM $231.20');
    ok(await p.locator('#c_setting g.m').count() === 8 && await p.locator('#c_payer g.m').count() === 3, 'claims: setting and payer tiles');
    await p.click('#addbtn');
    ok(await p.locator('#addpop [data-add="sdoh"]').count() === 1 && await p.locator('#addpop [data-add="deposit_type"]').count() === 0, 'claims: its own attributes in the menu');
    await p.click('#addpop [data-add="sdoh"]'); await p.locator('.cond .chip', { hasText: 'Transportation barrier' }).click(); await p.waitForTimeout(300);
    const n = +(await p.getAttribute('#kcount', 'data-v')); ok(n > 0 && n < 12000, 'claims: a social-needs field narrows the members (' + n + ')');
    const er = await p.evaluate(() => { const K = NARROW.E.claimsDashboard(DS, NARROW.R().mask, {}).kpi, A = NARROW.E.claimsDashboard(DS, null, {}).kpi; return [K.er_per_1000, A.er_per_1000]; });
    ok(er[0] > er[1] * 1.3, 'claims: the planted ER effect shows (' + er.map(x => x.toFixed(0)).join(' vs ') + ')');
    // a star filter on a claim column leaves the members alone
    await p.locator('#c_setting g.m', { hasText: 'ER' }).click(); await p.waitForTimeout(200);
    ok((await p.getAttribute('#kcount', 'data-v')) === String(n) && /Care setting = ER/.test(await p.textContent('#fbar')), 'claims: ER filter on the star, key set unchanged');
    ok(await p.locator('#c_list tr[data-key]').count() > 0 && (await p.locator('#c_list tbody td:nth-child(4)').allTextContents()).every(t => t === 'ER'), 'claims: the claim list follows the star filter');
    await p.locator('#c_list tr[data-key]').first().click(); await p.waitForTimeout(350);
    ok(/M\d{5}: \d+ tall rows/.test(await p.textContent('#dtitle')), 'claims: a claim opens its member’s tall rows'); await p.keyboard.press('Escape');
    // switching back keeps each data set's own work
    await p.click('[data-ds="hotels"]'); await p.waitForFunction(() => DS.set.id === 'hotels');
    ok((await p.getAttribute('#kcount', 'data-v')) === '14587', 'back to hotels: its key set is where it was');
    await p.click('[data-ds="claims"]'); await p.waitForFunction(() => DS.set.id === 'claims');
    ok((await p.getAttribute('#kcount', 'data-v')) === String(n), 'and claims keeps its own');
    // the link carries the data set
    const p2 = await b.newPage(); await p2.goto(p.url()); await p2.waitForSelector('html[data-ready="1"]');
    ok(await p2.evaluate(() => DS.set.id) === 'claims' && (await p2.getAttribute('#kcount', 'data-v')) === String(n), 'the link reopens the claims key set'); await p2.close();
    for (const st of await p.evaluate(() => NARROW.stories().map(s => s.id))){
      await p.evaluate(id => NARROW.play(NARROW.stories().find(s => s.id === id)), st); await p.waitForTimeout(2600);
      const t = await p.textContent('#storytext'), k = await p.getAttribute('#kcount', 'data-v');
      ok(t.replace(/,/g, '').includes(k + ' members') && /Synthetic data/.test(t), `claims story ${st}: sentence names the set and says synthetic`);
    }
    ok(!/prior auth/i.test(await p.content()), 'no prior authorization anywhere on the page');
    await p.hover('#pix', { position: { x: 20, y: 10 } }); await p.waitForTimeout(100); ok(/M\d{5}/.test(await p.textContent('#tip')), 'claims: hovering a pixel names the member');
    ok(!errs.length, 'claims: no errors ' + errs.join(' | '));
    await p.close();
  }
  // a broken or hostile link still opens the page
  for (const bad of [{conds: [{op: 'x', attr: 'agent', values: 'x'}], filters: {bogus: 1, agent: 3}}, {conds: [{op: 'and', attr: 'hotel', values: [999, -1, 1]}], filters: {hotel: 7}}]){
    const q = await b.newPage(); const h = Buffer.from(JSON.stringify(bad)).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    await q.goto(PAGE + '#w=' + h); await q.waitForSelector('html[data-ready="1"]', { timeout: 30000 }).catch(() => {});
    ok(await q.evaluate(() => document.documentElement.dataset.ready === '1' && Object.keys(NARROW.S.filters).length === 0), 'a bad link opens cleanly, with only valid parts: ' + JSON.stringify(bad).slice(0, 60));
    await q.close();
  }
  // reduced motion from the OS is respected on first open
  const ctx = await b.newContext({ reducedMotion: 'reduce' }); const p = await ctx.newPage();
  await p.goto(PAGE); await p.waitForSelector('html[data-ready="1"]');
  ok(await p.evaluate(() => document.documentElement.classList.contains('calm')), 'prefers-reduced-motion starts calm');
  await b.close();
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
