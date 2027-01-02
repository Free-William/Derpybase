// T4: territory access. EMEA rep, Sales Ops, Finance, moving an account between territories
(async () => {
  const h = await require('./h')('T4: territory access');
  const { page } = h;
  const names = async () => (await page.evaluate(() => window.crmKind('account').map(a => a.name)));
  await h.as('person:mina'); // EMEA rep
  await h.go('accounts');
  let n = await names();
  h.ok(n.includes('Brightwater Clinics') && n.includes('Oriel Forge Manufacturing'), 'EMEA rep sees EMEA accounts');
  h.ok(!n.includes('Harlow Freight Systems') && !n.includes('Bramble & Co. Retail'), 'EMEA rep does not see North America or APAC accounts');
  h.ok(!(await page.textContent('main')).includes('Harlow Freight'), 'not in the accounts list');
  await page.fill('#q', 'harlow');
  h.ok(await page.locator('tr[data-open]').count() === 0, 'search does not find a North America account');
  await page.fill('#q', '');
  await h.go('dashboard');
  h.ok(!(await page.textContent('main')).includes('Harlow'), 'dashboard and reports exclude other territories');
  await page.evaluate(() => { location.hash = '#rec/account:harlow' });
  await page.waitForTimeout(100);
  h.ok(await page.locator('#ws.open').count() === 0 && (await h.toast()).includes('not available'), 'direct link to a North America account is refused');
  const r = await h.commit([{ entity: 'account:harlow', attr: 'industry', value: 'Retail' }], 'person:mina');
  h.ok(r.refused.length === 1 && /territory/.test(r.refused[0]), 'an EMEA rep cannot edit a North America account: ' + r.refused);
  h.ok((await page.evaluate(() => window.crmKind('contact').filter(c => c.account == 'account:harlow').length + window.crmKind('opp').filter(o => o.account_name == 'Harlow Freight Systems').length)) === 0, 'contacts and opportunities of other territories are hidden too');
  // Sales Ops
  await h.as('person:sam'); await h.go('accounts');
  h.ok((await names()).length >= 7, 'Sales Ops sees all accounts');
  await page.locator('tr[data-open]', { hasText: 'Harlow Freight' }).first().click();
  await page.selectOption('#f_terr', 'APAC'); await page.click('#wsin [data-act=saveacct]');
  h.ok(await h.st('account:harlow', 'region') === 'APAC', 'Sales Ops edits an account in any territory');
  await page.click('#wsin [data-act=close]');
  await h.as('person:priya'); n = await names();
  h.ok(n.includes('Harlow Freight Systems'), 'moved account appears for the APAC rep');
  await h.as('person:mina'); n = await names();
  h.ok(n.includes('Brightwater Clinics'), 'the EMEA rep still sees Brightwater before it moves');
  // move Brightwater EMEA -> APAC
  await h.as('person:sam'); await h.commit([{ entity: 'account:brightwater', attr: 'region', value: 'APAC' }], 'person:sam');
  await h.as('person:mina'); h.ok(!(await names()).includes('Brightwater Clinics'), 'account moved from EMEA to APAC leaves the EMEA rep view');
  await h.as('person:priya'); h.ok((await names()).includes('Brightwater Clinics'), 'and appears for the APAC rep');
  // Finance
  await h.as('person:fiona');
  h.ok((await names()).length === 0, 'Finance sees no accounts');
  await h.go('opps');
  const rows = await page.locator('tr[data-open]').count();
  const shown = await page.evaluate(() => [...document.querySelectorAll('tr[data-open]')].map(r => r.textContent).join('|'));
  h.ok(rows === 1 && shown.includes('Oriel line sensors'), 'Finance sees only the Closed won opportunity: ' + rows);
  await page.locator('tr[data-open]').first().click();
  h.ok(await page.locator('#ws.open').count() === 1, 'Finance can open the Closed Won opportunity');
  const fr = await h.commit([{ entity: 'opp:o5', attr: 'next_step', value: 'x' }], 'person:fiona');
  h.ok(fr.refused.length === 1 && /read-only/.test(fr.refused[0]), 'Finance cannot edit it: ' + fr.refused);
  await page.evaluate(() => { location.hash = '#rec/opp:o1' }); await page.waitForTimeout(100);
  h.ok((await h.toast()).includes('not available'), 'an open opportunity is not available to Finance');
  await h.done();
})();
