// T10: Public Sector: award reference instead of PO, legal approval before Proposal; commercial unchanged; switching unit mid-flight
(async () => {
  const h = await require('./h')('T10: Public Sector process');
  const { page } = h;
  await h.as('person:sam');
  const mkQuote = async (opp) => page.evaluate(opp => { const C = window.crmCore, q = 'quote:y' + Math.random().toString(36).slice(2, 6), r = (a, v) => ({ entity: q, attr: a, value: v }), m = { source: 'test', me: 'person:sam' };
    C.commit([r('kind', 'quote'), r('name', 'Q ' + q), r('quote_discount', '0'), r('amount', '1000'), r('created', '2026-12-04'), r('owner', 'person:sam'), r('status', 'Draft'), ...['from:' + q, 'kind:for', 'to:' + opp, 'rule:t'].map(x => ({ entity: 'edge:for:' + q, attr: x.split(':')[0], value: x.slice(x.indexOf(':') + 1) }))], m);
    for (const s of ['Sent', 'Accepted']) C.commit([r('status', s)], m); window.crmRefresh() }, opp);
  const step = async (id, to) => h.commit([{ entity: id, attr: 'status', value: to }], 'person:sam');
  const open = async id => { await page.keyboard.press('Escape'); await h.go('opps'); await page.locator('tr[data-open="' + id + '"]').click(); await page.waitForSelector('#ws.open') };
  // create a Public Sector opportunity through the form
  await h.go('opps');
  await page.fill('#no_name', 'Council tender'); await page.selectOption('#no_acct', 'account:globex'); await page.fill('#no_amt', '30000'); await page.selectOption('#no_bu', 'Public Sector'); await page.click('[data-act=newopp]');
  const ps = await h.idOf('Council tender');
  h.ok(await h.st(ps, 'business_unit') === 'Public Sector', 'opportunity created as Public Sector');
  await step(ps, 'Discovery'); await step(ps, 'Solution Design');
  let r = await step(ps, 'Proposal');
  h.ok(r.held.length && /legal reviewer/.test(r.held[0]) && await h.st(ps, 'status') === 'Solution Design', 'Public Sector cannot move to Proposal without legal approval: ' + r.held[0]);
  await open(ps); await page.click('#wsin [data-act=advance]');
  h.ok(/legal reviewer/.test(await h.toast()), 'the screen says why');
  h.ok(await page.locator('#wsin [data-act=legalok]').count() === 0, 'Sales Ops has no legal approve button');
  const fk = await h.commit([{ entity: ps, attr: 'legal_status', value: 'Approved' }, { entity: ps, attr: 'legal_by', value: 'person:sam' }], 'person:sam');
  h.ok(fk.refused.length === 1, 'only a legal reviewer can record the review: ' + fk.refused[0]);
  await page.keyboard.press('Escape'); await h.as('person:leon'); await h.go('opps');
  h.ok(await page.locator('tr[data-open="' + ps + '"]').count() === 1 && await page.locator('tr[data-open="opp:o1"]').count() === 0, 'the legal reviewer sees Public Sector deals only');
  await page.locator('tr[data-open="' + ps + '"]').click(); await page.fill('#lg_comment', 'tender terms fine'); await page.click('#wsin [data-act=legalok]');
  h.ok(await h.st(ps, 'legal_status') === 'Approved' && await h.st(ps, 'legal_by') === 'person:leon', 'legal approval recorded with who and when');
  await page.keyboard.press('Escape'); await h.as('person:sam');
  r = await step(ps, 'Proposal'); h.ok(!r.held.length && await h.st(ps, 'status') === 'Proposal', 'after approval the deal moves to Proposal');
  await step(ps, 'Negotiation');
  await mkQuote(ps);
  await open(ps); await page.click('#wsin [data-act=won]');
  h.ok(/contract award reference/.test(await h.toast()) && !/PO number/.test(await h.toast()), 'Public Sector asks for an award reference, not a PO: ' + await h.toast());
  await page.fill('#f_award', 'AWD-2027-114'); await page.click('#wsin [data-act=savedeal]'); await page.click('#wsin [data-act=won]');
  h.ok(await h.st(ps, 'status') === 'Closed won' && !(await h.st(ps, 'po_number')), 'a Public Sector deal closes won with an award reference and no PO');
  // commercial unchanged
  const o = 'opp:o2'; // Brightwater, commercial
  for (const s of ['Discovery', 'Solution Design']) if ((await h.st(o, 'status')) !== s && (await h.st(o, 'status')) === (s === 'Discovery' ? 'Prospecting' : 'Discovery')) await step(o, s);
  r = await step(o, 'Proposal'); h.ok(!r.held.length, 'a commercial deal moves to Proposal without legal review');
  await step(o, 'Negotiation'); await mkQuote(o);
  await open(o); await page.click('#wsin [data-act=won]');
  h.ok(/PO number/.test(await h.toast()), 'a commercial deal still needs a PO');
  // switching unit mid-flight
  const c = 'opp:o7'; // Harlow expansion EU, commercial, at Prospecting
  await step(c, 'Discovery'); await step(c, 'Solution Design'); await step(c, 'Proposal');
  const histBefore = await page.evaluate(id => window.crmCore.stateAt(null).ents[id].status, c);
  await open(c); await page.selectOption('#f_bu', 'Public Sector'); await page.click('#wsin [data-act=savedeal]');
  h.ok(await h.st(c, 'business_unit') === 'Public Sector' && await h.st(c, 'status') === 'Proposal', 'unit changed to Public Sector; the deal and its history still open');
  h.ok((await page.textContent('#wsin')).includes('status = Proposal') && (await page.textContent('#wsin')).includes('Legal review'), 'earlier history is still shown, and the legal block appears');
  await step(c, 'Negotiation'); await mkQuote(c);
  await page.fill('#f_po', 'PO-1'); await page.click('#wsin [data-act=savedeal]'); await page.click('#wsin [data-act=won]');
  h.ok(/contract award reference/.test(await h.toast()) && await h.st(c, 'status') === 'Negotiation', 'from then on the Public Sector rule applies (a PO is no longer enough)');
  await h.done();
})();
