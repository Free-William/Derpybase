const { chromium } = require('playwright');
const URL = 'file:///home/user/score4/crm/V/app/index.html';
(async () => {
  const b = await chromium.launch(); const page = await (await b.newContext()).newPage();
  await page.goto(URL);
  const nav = async (view, type) => page.click(`[data-act="nav"][data-view="${view}"]` + (type ? `[data-type="${type}"]` : ''));
  const notice = async () => (await page.locator('[data-role="notice"]').count()) ? (await page.locator('[data-role="notice"]').innerText()).trim() : '';
  const cell = async (f, i) => (await page.locator(`tr[data-field="${f}"] td`).nth(i).innerText()).trim();
  const asUser = async n => page.selectOption('#user', n);
  const openRec = async (type, text) => { await nav('list', type); await page.locator('tr[data-role="row"]', { hasText: text }).first().click(); };
  const newRec = async (type, v) => { await nav('list', type); await page.click(`[data-act="new"][data-type="${type}"]`);
    for (const k of Object.keys(v)) { const sel = `#new-form [name="${k}"]`; const tag = await page.locator(sel).evaluate(e => e.tagName);
      if (tag === 'SELECT') { try { await page.selectOption(sel, { label: v[k] }, {timeout:1000}); } catch (e) { await page.selectOption(sel, v[k]); } } else await page.fill(sel, v[k]); }
    await page.click('#new-form button[type="submit"]'); return notice(); };
  await page.fill('#today','2027-04-10'); await page.press('#today','Enter');
  await asUser('Max Keller');
  console.log(await newRec('Quote', { name: 'Spoof', account: 'Quillmark Systems', amount: '50000', discount: '20', reason: 'x', owner: 'Rita Alvarez' }));
  await nav('approvals'); const row = page.locator('[data-role="approval-row"]', { hasText: 'Spoof' });
  console.log('rows for Max', await row.count());
  if (await row.count()) { await row.locator('[data-decision="approved"]').click(); console.log(await notice()); await openRec('Quote','Spoof'); console.log(await page.locator('[data-role="approval-status"]').innerText()); }
  // T4: EMEA rep reports view
  await asUser('Rita Alvarez'); await nav('reports'); const t = await page.locator('main').innerText(); console.log('rep reports mentions Bluefern?', t.includes('Bluefern'), 'Pinecrest?', t.includes('Pinecrest'));
  // T8 pipeline as rep
  await b.close();
})();
