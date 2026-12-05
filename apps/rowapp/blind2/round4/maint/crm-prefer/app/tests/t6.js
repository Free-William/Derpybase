// T6: Closed won needs PO + accepted quote; Closed lost needs a listed reason (+competitor); only Sales Ops reopens
(async () => {
  const h = await require('./h')('T6: closing rules');
  const { page } = h;
  const mkQuote = async (opp, status) => page.evaluate(([opp, status]) => { const C = window.crmCore, q = 'quote:x' + Math.random().toString(36).slice(2, 6), r = (a, v) => ({ entity: q, attr: a, value: v }), m = { source: 'test', me: 'person:sam' };
    C.commit([r('kind', 'quote'), r('name', 'Q ' + q), r('quote_discount', '0'), r('amount', '1000'), r('created', '2026-12-04'), r('owner', 'person:sam'), r('status', 'Draft'), ...['from:' + q, 'kind:for', 'to:' + opp, 'rule:t'].map(x => ({ entity: 'edge:for:' + q, attr: x.split(':')[0], value: x.slice(x.indexOf(':') + 1) }))], m);
    for (const s of ['Sent', 'Accepted'].slice(0, status == 'Accepted' ? 2 : status == 'Sent' ? 1 : 0)) C.commit([r('status', s)], m); window.crmRefresh(); return q }, [opp, status]);
  const toNegotiation = async id => { for (const s of ['Discovery', 'Solution Design', 'Proposal', 'Negotiation']) { if ((await h.st(id, 'status')) !== s) await h.commit([{ entity: id, attr: 'status', value: s }], 'person:sam') } };
  await h.as('person:sam');
  const o = 'opp:o6'; // Vantage partner bundle, NA; no amount
  await h.commit([{ entity: o, attr: 'amount', value: '5000' }], 'person:sam');
  await toNegotiation(o);
  const open = async id => { await page.keyboard.press('Escape'); await h.go('opps'); await page.locator('tr[data-open="' + id + '"]').click(); await page.waitForSelector('#ws.open') };
  await open(o);
  await page.click('#wsin [data-act=won]');
  h.ok(/PO number/.test(await h.toast()) && /accepted quote/.test(await h.toast()) && await h.st(o, 'status') === 'Negotiation', 'no PO and no quote: refused, message names both: ' + await h.toast());
  await page.fill('#f_po', 'PO-9'); await page.click('#wsin [data-act=savedeal]');
  await page.click('#wsin [data-act=won]');
  h.ok(/accepted quote/.test(await h.toast()) && !/PO number/.test(await h.toast()), 'PO but no accepted quote: refused naming the quote');
  await mkQuote(o, 'Sent');
  await page.click('#wsin [data-act=won]');
  h.ok(await h.st(o, 'status') === 'Negotiation', 'a quote that is only Sent is not enough');
  await mkQuote(o, 'Accepted');
  await page.click('#wsin [data-act=won]');
  h.ok(await h.st(o, 'status') === 'Closed won', 'with PO and accepted quote the deal closes');
  // the gate itself also refuses (not just the screen)
  const o2 = 'opp:o7'; await toNegotiation(o2);
  await h.commit([{ entity: o2, attr: 'approver', value: 'person:jun' }], 'person:sam');
  const r = await h.commit([{ entity: o2, attr: 'status', value: 'Closed won' }], 'person:sam');
  h.ok(r.held.length && /PO number/.test(r.held[0]), 'direct change is held by the rule too: ' + r.held[0]);
  // lost
  const o4 = 'opp:o4'; await h.commit([{ entity: o4, attr: 'status', value: 'Discovery' }], 'person:sam');
  let r2 = await h.commit([{ entity: o4, attr: 'status', value: 'Closed lost' }], 'person:sam');
  h.ok(r2.held.length && /loss reason/.test(r2.held[0]), 'lost with no reason is refused');
  r2 = await h.commit([{ entity: o4, attr: 'loss_category', value: 'Competitor' }, { entity: o4, attr: 'status', value: 'Closed lost' }], 'person:sam');
  h.ok(r2.held.length && /name the competitor/.test(r2.held[0]), 'Competitor with no competitor named is refused');
  r2 = await h.commit([{ entity: o4, attr: 'loss_category', value: 'Rumour' }], 'person:sam');
  h.ok(r2.held.length && /outside the declared domain/.test(r2.held[0]), 'a reason outside the list is refused');
  await open(o4); await page.selectOption('#losscat', 'Competitor'); await page.fill('#losscomp', 'Rivalco'); await page.click('#wsin [data-act=lost]');
  h.ok(await h.st(o4, 'status') === 'Closed lost' && await h.st(o4, 'competitor') === 'Rivalco', 'Competitor with a name closes the deal as lost');
  // reopen
  await page.click('#wsin [data-act=close]'); await h.as('person:mina');
  const rr = await h.commit([{ entity: o4, attr: 'status', value: 'Discovery' }], 'person:mina');
  h.ok(rr.refused.length || rr.held.length, 'a rep cannot reopen a closed opportunity (territory or rule): ' + (rr.refused[0] || rr.held[0]));
  await h.as('person:priya');
  const rp = await h.commit([{ entity: o4, attr: 'status', value: 'Discovery' }], 'person:priya');
  h.ok(rp.held.length && /only Sales Operations/.test(rp.held[0]) && await h.st(o4, 'status') === 'Closed lost', 'an APAC rep in the right territory is still held: ' + rp.held[0]);
  await h.as('person:sam'); await open(o4); await page.click('#wsin [data-act=reopen]');
  h.ok(await h.st(o4, 'status') === 'Discovery' && await h.st(o4, 'reopened_by') === 'person:sam' && !!await h.st(o4, 'reopened_on'), 'Sales Ops reopens; who and when are recorded');
  h.ok((await page.textContent('#wsin')).includes('Sam Ortega'), 'reopen shown on the deal');
  await page.click('#wsin [data-act=close]');
  // legacy closed deals open fine
  await open('opp:o3');
  h.ok((await page.textContent('#wsin')).includes('not categorised') && (await page.textContent('#wsin')).includes('Budget frozen until FY27'), 'a deal closed before the change opens and shows its old reason');
  await h.done();
})();
