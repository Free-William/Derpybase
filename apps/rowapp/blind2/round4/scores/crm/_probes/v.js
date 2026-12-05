const { chromium } = require('playwright');
const URL = 'file:///home/user/score4/crm/V/app/index.html';
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext(); const page = await ctx.newPage();
  page.on('pageerror', e => console.log('PAGEERR', e.message));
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
  const edit = async v => { for (const k of Object.keys(v)) { const sel = `#edit-form [name="${k}"]`; const tag = await page.locator(sel).evaluate(e => e.tagName);
      if (tag === 'SELECT') await page.selectOption(sel, v[k]); else await page.fill(sel, v[k]); }
    await page.click('#edit-form button[type="submit"]'); return notice(); };
  const count = async (type, text) => { await nav('list', type); return page.locator('tr[data-role="row"]', { hasText: text }).count(); };
  // D6: duplicate account
  console.log('accounts named Quillmark before', await count('Account', 'Quillmark Systems'));
  console.log('D6 dup account create:', await newRec('Account', { name: 'Quillmark Systems', territory: 'EMEA' }));
  console.log('accounts named Quillmark after', await count('Account', 'Quillmark Systems'));
  // contact dup email
  await nav('list','Contact'); const emails = await page.locator('tr[data-role="row"]').allInnerTexts(); console.log('contacts sample', emails.slice(0,2));
  // D1: convert lead with same company as existing account, choose default (new)
  console.log('lead create:', await newRec('Lead', { lastName: 'Dup', company: 'Harrow & Finch', email: 'dup@x.example' }));
  const before = await count('Account', 'Harrow');
  await openRec('Lead', 'Dup'); await page.click('#convert-form button[type="submit"]'); console.log('D1 convert:', await notice());
  console.log('Harrow accounts before/after', before, await count('Account', 'Harrow'));
  // lead with only last name convert
  await newRec('Lead', { lastName: 'Bare' }); await openRec('Lead','Bare'); await page.click('#convert-form button[type="submit"]'); console.log('D1 bare convert:', await notice());
  // T3 bypass: create quote 20% with status Sent at creation, as rep
  await asUser('Rita Alvarez');
  console.log('T3 create sent 20%:', await newRec('Quote', { name: 'Bypass', account: 'Quillmark Systems', amount: '1000', discount: '20', status: 'Sent' }));
  console.log('status', await cell('status', 1));
  // D2: close won w/o amount/closeDate but with PO + accepted quote (as SalesOps)
  await asUser('Alex Morgan');
  await newRec('Opportunity', { name: 'NoAmt', account: 'Quillmark Systems', stage: 'Negotiation', poNumber: 'PO1' });
  await newRec('Quote', { name: 'NoAmtQ', account: 'Quillmark Systems', opportunity: 'NoAmt', amount: '100', discount: '0' });
  await edit({ status: 'Sent' }); await edit({ status: 'Accepted' }); console.log('quote status', await cell('status',1));
  await openRec('Opportunity', 'NoAmt'); console.log('D2 close won no amount/date/contact:', await edit({ stage: 'Closed Won' })); console.log('stage', await cell('stage',1));
  // D4: accepted quote edit discount
  await openRec('Quote','NoAmtQ'); console.log('D4 edit accepted:', await edit({ discount: '5' }));
  // D4: rejected quote -> sent/accepted
  await asUser('Rita Alvarez');
  await newRec('Quote', { name: 'Zrejq', account: 'Quillmark Systems', amount: '1000', discount: '20', reason: 'r' });
  await asUser('Max Keller'); await nav('approvals'); const row = page.locator('[data-role="approval-row"]', { hasText: 'Zrejq' }); await row.locator('[data-role="comment"]').fill('no'); await row.locator('[data-decision="rejected"]').click();
  await asUser('Rita Alvarez'); await openRec('Quote','Zrejq'); console.log('D4 send rejected:', await edit({ status: 'Sent' }));
  // D6: rep edits closed-won opp amount
  await openRec('Opportunity','NoAmt'); console.log('D6 rep edit closed won amount:', await edit({ amount: '999' })); console.log('amount', await cell('amount',1));
  // D5: rep edits quote owner / other territory?
  await openRec('Quote','Zrejq'); const hasOwner = await page.locator('#edit-form [name="owner"]').count(); console.log('owner field editable by rep', hasOwner);
  if (hasOwner) { console.log('D5 owner change:', await edit({ owner: 'Sam Okafor' })); console.log('owner', await cell('owner',1)); }
  // delete buttons?
  console.log('delete buttons anywhere', await page.locator('text=/Delete/i').count());
  // G3/G4 check: as-of
  await nav('history'); console.log('history events', await page.locator('[data-role="event"]').count());
  await b.close();
})();
