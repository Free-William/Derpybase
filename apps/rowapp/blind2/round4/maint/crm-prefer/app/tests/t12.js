// T12: CRO quarter-end fast-track on the last two business days; Finance review within 10 business days; report
(async () => {
  const h = await require('./h')('T12: quarter-end fast-track');
  const { page } = h;
  const setToday = d => page.evaluate(d => window.crmSetToday(d), d);
  const win = d => page.evaluate(d => window.crmFastWindow(d), d);
  h.ok(await win('2027-06-29') && await win('2027-06-30') && !(await win('2027-06-28')) && !(await win('2027-07-01')), 'window = last two business days (Jun 29, 30 2027)');
  h.ok(await win('2027-03-30') && await win('2027-03-31') && !(await win('2027-03-29')), 'Mar 30, 31 2027');
  h.ok(await win('2026-12-30') && await win('2026-12-31'), 'Dec 30, 31 2026');
  h.ok(await win('2026-09-29') && await win('2026-09-30') && !(await win('2026-09-28')), 'Sep 29, 30 2026 (Tue, Wed)');
  h.ok(await win('2027-12-30') && await win('2027-12-31') === true && !(await win('2027-12-29')), 'Dec 2027: Thu 30 and Fri 31');
  h.ok(await win('2028-03-30') && await win('2028-03-31') && !(await win('2028-03-29')), 'Mar 2028: Thu 30, Fri 31');
  h.ok(await win('2027-09-29') && await win('2027-09-30') && !(await win('2027-09-28')), 'Sep 2027: Wed, Thu');
  h.ok(await win('2028-06-29') && await win('2028-06-30'), 'Jun 2028: Thu, Fri');
  h.ok(await win('2029-03-29') && await win('2029-03-30') && !(await win('2029-03-31')), 'Mar 2029: quarter-end Saturday, so Thu 29 and Fri 30');
  const mk = async (disc, who, date) => { await page.keyboard.press('Escape'); await setToday(date); await h.as(who); await h.go('opps'); await page.locator('tr[data-open="opp:o2"]').click(); await page.fill('#q_disc', String(disc)); await page.fill('#q_reason', 'qe'); await page.click('[data-act=newquote]'); await page.click('#wsin [data-act=close]'); const qs = await h.ents(`e.kind=='quote'&&e.quote_discount=='${disc}'&&e.owner=='${who}'`); const id = qs[qs.length - 1].id; await h.commit([{ entity: id, attr: 'status', value: 'Awaiting approval' }], who); return id };
  const open = async (id, who) => { await page.keyboard.press('Escape'); await h.as(who); await h.go('quotes'); await page.locator('tr[data-open="' + id + '"]').click(); await page.waitForSelector('#ws.open') };
  // ordinary day: the CRO does not skip anything
  const qA = await mk(30, 'person:mina', '2027-06-28');
  await open(qA, 'person:cathy');
  h.ok(await page.locator('#wsin [data-act=qfast]').count() === 0 && await page.locator('#wsin [data-act=qapprove]').count() === 0, 'on an ordinary day the CRO has no approve button');
  const bad = await h.commit([{ entity: qA, attr: 'fast_track', value: 'Quarter-end fast-track' }, { entity: qA, attr: 'fast_by', value: 'person:cathy' }, { entity: qA, attr: 'mgr_status', value: 'Approved' }, { entity: qA, attr: 'mgr_by', value: 'person:cathy' }, { entity: qA, attr: 'status', value: 'Approved' }], 'person:cathy');
  h.ok(bad.refused.length === 1 && await h.st(qA, 'status') === 'Awaiting approval', 'and forcing it through another way is refused: ' + bad.refused[0]);
  // window day
  const q = await mk(30, 'person:mina', '2027-06-29');
  h.ok(await h.st(q, 'level') === 2, '30% needs manager and VP');
  await open(q, 'person:jun'); h.ok(await page.locator('#wsin [data-act=qfast]').count() === 0, 'a manager cannot fast-track');
  await open(q, 'person:cathy'); await page.fill('#q_comment', 'travelling managers'); await page.click('#wsin [data-act=qfast]');
  h.ok(await h.st(q, 'status') === 'Approved' && await h.st(q, 'approval_ok') === 'yes', 'the CRO approves a 30% quote in one step');
  const t = await page.textContent('#wsin');
  h.ok(t.includes('Quarter-end fast-track') && t.includes('Catherine Moyo') && /\d\d:\d\dZ/.test(t), 'the quote says Quarter-end fast-track with the CRO name and time');
  await open(q, 'person:mina'); await page.click('#wsin [data-act=qsend]'); h.ok(await h.st(q, 'status') === 'Sent', 'and it can be sent');
  // finance review
  await setToday('2027-07-05'); await page.keyboard.press('Escape'); await h.as('person:fiona'); await h.go('fasttrack');
  let lt = await page.textContent('#fast_list');
  h.ok(lt.includes('2027-Q2') && lt.includes('2027-07-14') && lt.includes('30%'), 'it is on the Finance review list, due 2027-07-14 (10 business days after 30 June)');
  await page.fill('#fr_c_' + q.replace(':', '\\:'), 'looks fine').catch(async () => { await page.locator('input[id^="fr_c_"]').first().fill('looks fine') });
  await page.locator('[data-act=frok]').first().click();
  h.ok(await h.st(q, 'fin_review_status') === 'Accepted' && await h.st(q, 'fin_review_by') === 'person:fiona', 'Finance records Accepted with a comment');
  const rr = await h.commit([{ entity: q, attr: 'fin_review_status', value: 'Queried' }, { entity: q, attr: 'fin_review_by', value: 'person:mina' }], 'person:mina');
  h.ok(rr.refused.length === 1, 'only Finance can record the review');
  // second one queried, then report
  const q2 = await mk(26, 'person:mina', '2027-06-30');
  await open(q2, 'person:cathy'); await page.click('#wsin [data-act=qfast]');
  await page.keyboard.press('Escape'); await h.as('person:fiona'); await h.go('fasttrack');
  await page.locator('[data-act=frq]').first().click();
  h.ok((await h.toast()).includes('Say what'), 'a query needs a comment');
  await page.locator('input[id^="fr_c_"]').first().fill('why 26%?'); await page.locator('[data-act=frq]').first().click();
  h.ok(await h.st(q2, 'fin_review_status') === 'Queried', 'Queried recorded');
  const rep = await page.textContent('main');
  h.ok(rep.includes('2027-Q2') && rep.includes('26%') && rep.includes('30%') && rep.includes('Accepted') && rep.includes('Queried') && rep.includes('2027-06-29') && rep.includes('2027-06-30'), 'the report lists each quote with discount, amount, CRO date and Finance outcome per quarter');
  await h.done();
})();
