// T7: from 2027-04-01 quotes above 10% need the manager and above 25% also a Regional VP; earlier approvals stay valid until edited
(async () => {
  const h = await require('./h')('T7: new discount policy');
  const { page } = h;
  const setToday = d => page.evaluate(d => window.crmSetToday(d), d);
  const newQuote = async (disc, who) => {
    await h.as(who); await h.go('opps'); await page.locator('tr[data-open]', { hasText: 'Brightwater scheduling pilot' }).first().click();
    await page.fill('#q_disc', String(disc)); await page.fill('#q_reason', 'policy test'); await page.click('[data-act=newquote]');
    await page.click('#wsin [data-act=close]');
    const qs = await h.ents(`e.kind=='quote'&&e.quote_discount=='${disc}'&&e.owner=='${who}'`); return qs[qs.length - 1].id;
  };
  const openQ = async (id, who) => { await h.as(who); await h.go('quotes'); await page.locator('tr[data-open="' + id + '"]').click(); await page.waitForSelector('#ws.open'); };
  const closeQ = () => page.click('#wsin [data-act=close]');
  const approve = async (id, who, c) => { await openQ(id, who); await page.fill('#q_comment', c || 'ok'); await page.click('#wsin [data-act=qapprove]'); await closeQ(); };
  const trySend = async (id, who) => { await openQ(id, who); await page.click('#wsin [data-act=qsend]'); await closeQ(); return h.st(id, 'status'); };

  // before the effective date the old rule (15%) still applies
  const qOld = await newQuote(12, 'person:mina');
  h.ok(await h.st(qOld, 'level') === 0, 'before 1 April: 12% needs no approval (old 15% rule)');
  await h.as('person:sam'); // ops sees all
  await setToday('2027-04-02');
  const q12 = await newQuote(12, 'person:mina');
  h.ok(await h.st(q12, 'level') === 1 && await trySend(q12, 'person:mina') === 'Draft', 'after the effective date a 12% quote needs manager approval and cannot be sent');
  await openQ(q12, 'person:mina'); await page.click('#wsin [data-act=qsubmit]'); await closeQ();
  await approve(q12, 'person:jun');
  h.ok(await h.st(q12, 'status') === 'Approved' && await trySend(q12, 'person:mina') === 'Sent', 'after the manager approves, the 12% quote can be sent');
  // 30%: manager then VP, in that order
  const q30 = await newQuote(30, 'person:mina');
  h.ok(await h.st(q30, 'level') === 2, '30% needs two levels');
  await openQ(q30, 'person:mina'); await page.click('#wsin [data-act=qsubmit]'); await closeQ();
  await openQ(q30, 'person:vera');
  h.ok(await page.locator('#wsin [data-act=qapprove]').count() === 0, 'the Regional VP cannot approve before the manager');
  await closeQ();
  await approve(q30, 'person:jun');
  h.ok(await h.st(q30, 'status') === 'Awaiting approval' && await h.st(q30, 'mgr_status') === 'Approved' && await trySend(q30, 'person:mina') === 'Awaiting approval', 'after the manager the quote still awaits the VP and cannot be sent');
  await openQ(q30, 'person:jun'); h.ok(await page.locator('#wsin [data-act=qapprove]').count() === 0, 'the manager cannot also do the VP step'); await closeQ();
  await approve(q30, 'person:vera');
  h.ok(await h.st(q30, 'status') === 'Approved' && await h.st(q30, 'vp_by') === 'person:vera' && await trySend(q30, 'person:mina') === 'Sent', 'after the VP, the 30% quote is approved and can be sent');
  // grandfathering: approved before the date stays approved; edited, it needs the new rule
  await setToday('2027-03-20');
  const qg = await newQuote(12, 'person:mina');
  await openQ(qg, 'person:mina'); await page.click('#wsin [data-act=qsubmit]'); await closeQ();
  await approve(qg, 'person:jun');
  await setToday('2027-04-05');
  h.ok(await h.st(qg, 'status') === 'Approved' && await h.st(qg, 'level') === 1 && await h.st(qg, 'approval_ok') === 'yes', 'a 12% quote approved before the date stays approved');
  await openQ(qg, 'person:mina'); await page.fill('#q_disc', '13'); await page.click('#wsin [data-act=qsave]');
  h.ok(await h.st(qg, 'status') === 'Awaiting approval' && await h.st(qg, 'approval_ok') === 'no', 'editing the discount sends it back for approval under the new rule');
  await closeQ();
  const qg2 = await newQuote(12, 'person:mina'); // approved-before then sent unchanged
  await setToday('2027-03-21'); const qg3 = await newQuote(12, 'person:mina');
  await openQ(qg3, 'person:mina'); await page.click('#wsin [data-act=qsubmit]'); await closeQ(); await approve(qg3, 'person:jun');
  await setToday('2027-04-06'); h.ok(await trySend(qg3, 'person:mina') === 'Sent', 'the grandfathered quote can be sent after the date');
  // a manager's own quote goes to their manager
  const qm = await newQuote(20, 'person:jun');
  await openQ(qm, 'person:jun'); await page.click('#wsin [data-act=qsubmit]');
  h.ok(await page.locator('#wsin [data-act=qapprove]').count() === 0 && (await page.textContent('#wsin')).includes('Waiting for Vera Lindqvist'), 'a manager cannot approve their own 20% quote; it waits for their manager'); await closeQ();
  const rr = await h.commit([{ entity: qm, attr: 'mgr_status', value: 'Approved' }, { entity: qm, attr: 'mgr_by', value: 'person:jun' }, { entity: qm, attr: 'status', value: 'Approved' }], 'person:jun');
  h.ok(rr.held.length > 0 || rr.refused.length > 0, 'and the rules refuse a self-approval made another way: ' + (rr.held[0] || rr.refused[0]));
  await approve(qm, 'person:vera');
  h.ok(await h.st(qm, 'status') === 'Approved' && await h.st(qm, 'mgr_by') === 'person:vera', 'the manager above approves it');
  await h.done();
})();
