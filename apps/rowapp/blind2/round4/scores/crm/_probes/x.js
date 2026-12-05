const { chromium } = require('playwright');
const URL = 'file:///home/user/score4/crm/X/app/index.html';
(async () => {
  const b = await chromium.launch(); const page = await (await b.newContext()).newPage();
  page.on('pageerror', e => console.log('PAGEERR', e.message));
  page.on('dialog', d => d.accept());
  await page.goto(URL + '#/dashboard'); await page.waitForSelector('#main h2');
  const toast = async () => (await page.locator('[data-testid="toast"]').count()) ? (await page.locator('[data-testid="toast"]').innerText()) : '';
  const user = async u => page.selectOption('[data-testid="user-switch"]', u);
  const go = async r => { await page.goto(URL + '#/' + r); await page.waitForSelector('#main h2'); };
  const fill = async (v) => { for (const k of Object.keys(v)) { const sel = `#rec-form [name="${k}"]`; const tag = await page.locator(sel).evaluate(e => e.tagName);
      if (tag === 'SELECT') await page.selectOption(sel, v[k]); else if ((await page.locator(sel).getAttribute('type')) === 'checkbox') { if (v[k]) await page.check(sel); } else await page.fill(sel, v[k]); } };
  const errs = async () => (await page.locator('#rec-form [data-error]').allInnerTexts()).filter(Boolean).join(' | ');
  const S = (fn, arg) => page.evaluate(fn, arg);
  // set clock after Apr 1
  await S(() => window.crm.setClock('2027-04-10'));
  await S(() => { window.crm.state.accounts[1].territory='EMEA'; window.crm.save(); });
  const acc = await S(() => window.crm.state.accounts.map(a => [a.id, a.name, a.territory]));
  console.log('accounts', JSON.stringify(acc));
  const emea = acc.find(a => a[2] === 'EMEA');
  // Owner spoof: manager Mia creates quote owned by Rita
  await user('u-mia'); await go('quotes'); await page.click('[data-testid="new-quotes"]');
  await fill({ name: 'Spoof', accountId: emea[0], ownerId: 'u-rita', price: '50000', discountPct: '20', reason: 'x' }); await page.click('[data-testid="save"]');
  console.log('form errs', await errs());
  const q = await S(() => window.crm.state.quotes.find(q => q.name === 'Spoof'));
  console.log('spoof quote', q && q.status, q && JSON.stringify(q.approval && q.approval.steps));
  if (q) { const r = await S(id => window.crm.decide(id, 'Approved', 'mine'), q.id); console.log('Mia decides own-created quote:', JSON.stringify(r), await toast()); }
  // D6/D5: rep deletes account with open opps
  await user('u-rita'); await go('accounts');
  const before = await S(() => [window.crm.state.accounts.length, window.crm.state.opportunities.length]);
  const delBtn = page.locator('#list tbody tr', { hasText: emea[1] }).locator('[data-action="delete"]');
  console.log('rep sees delete', await delBtn.count());
  if (await delBtn.count()) { await delBtn.click(); }
  console.log('accts/opps before', before, 'after', await S(() => [window.crm.state.accounts.length, window.crm.state.opportunities.length]));
  // D6: rep edits closed won opp amount
  await user('u-sam'); 
  const cw = await S(() => window.crm.state.opportunities.filter(o => o.stage === 'Closed Won').map(o => [o.id, o.name, o.accountId, o.amount]));
  console.log('closed won', JSON.stringify(cw));
  const terr = await S(id => { const o = window.crm.state.opportunities.find(x => x.id === id); return window.crm.state.accounts.find(a => a.id === o.accountId).territory; }, cw[0][0]);
  const rep = { 'North America': 'u-nate', EMEA: 'u-rita', APAC: 'u-aiko' }[terr];
  await user(rep); await go('opportunities');
  const ed = page.locator('#list tbody tr', { hasText: cw[0][1] }).locator('[data-action="edit"]');
  console.log('rep edit btn on closed won', await ed.count());
  if (await ed.count()) { await ed.click(); await fill({ amount: '1' }); await page.click('[data-testid="save"]'); console.log('errs', await errs(), 'amount now', await S(id => window.crm.state.opportunities.find(x => x.id === id).amount, cw[0][0])); }
  // D6 duplicate contact email
  await go('contacts'); const ce = await S(() => window.crm.state.contacts.filter(c=>c.email)[0]); 
  await user('u-sam'); await go('contacts'); await page.click('[data-testid="new-contacts"]');
  await fill({ firstName: 'Dup', lastName: 'Person', email: ce.email }); await page.click('[data-testid="save"]');
  console.log('dup contact errs:', await errs(), 'count with email', await S(e => window.crm.state.contacts.filter(c => c.email === e).length, ce.email));
  // D1 convert lead dup contact: lead with email of existing contact
  await go('leads'); await page.click('[data-testid="new-leads"]');
  await fill({ firstName: 'Dup2', lastName: 'Lead', email: ce.email, company: acc[0][1], status: 'Qualified' }); await page.click('[data-testid="save"]');
  console.log('lead errs', await errs());
  const lid = await S(() => window.crm.state.leads.find(l => l.firstName === 'Dup2').id);
  const r = await S(id => { const r = window.crm.convertLead(id); return r && { acc: r.account && r.account.name, con: !!r.contact }; }, lid);
  console.log('D1 convert dup', JSON.stringify(r), 'contacts with email', await S(e => window.crm.state.contacts.filter(c => c.email === e).length, ce.email), 'accts named', await S(n => window.crm.state.accounts.filter(a=>a.name===n).length, acc[0][1]));
  // lead without company / email convert
  await page.evaluate(() => { window.crm.state.leads.push({ id: 'lead-bare', firstName: 'B', lastName: 'Bare', status: 'New' }); window.crm.save(); });
  console.log('bare convert', JSON.stringify(await S(() => { const r = window.crm.convertLead('lead-bare'); return r && !!r.contact; })));
  // D2: close won without contact (as sales ops)
  // G2: load bad data
  await page.evaluate(() => { const s = JSON.parse(localStorage.getItem('pelican-crm-v1')); s.opportunities[0].stage = 'Verbal'; s.accounts[0].industry='Tech'; localStorage.setItem('pelican-crm-v1', JSON.stringify(s)); });
  await page.reload(); await page.waitForSelector('#main h2');
  console.log('G2 after reload stage/industry', await S(() => [window.crm.state.opportunities[0].stage, window.crm.state.accounts[0].industry]));
  await b.close();
})();
