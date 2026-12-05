// T9: Northwind Grocers pilot: up to 40% needs only the manager until 30 June; otherwise the normal chain
(async () => {
  const h = await require('./h')('T9: pricing exception');
  const { page } = h;
  const setToday = d => page.evaluate(d => window.crmSetToday(d), d);
  await h.as('person:sam');
  // opportunity at Northwind (EMEA, owned by Mina) and one at Brightwater
  const mkOpp = async (id, name, acct) => h.commit([{ entity: id, attr: 'kind', value: 'opp' }, { entity: id, attr: 'name', value: name }, { entity: id, attr: 'status', value: 'Prospecting' }, { entity: id, attr: 'amount', value: '200000' }, { entity: id, attr: 'close_date', value: '2027-06-01' }, { entity: id, attr: 'owner', value: 'person:mina' }, ...['from:' + id, 'kind:at', 'to:' + acct, 'rule:t'].map(x => ({ entity: 'edge:at:' + id, attr: x.split(':')[0], value: x.slice(x.indexOf(':') + 1) }))], 'person:sam');
  await mkOpp('opp:nw', 'Northwind pilot', 'account:northwind'); await mkOpp('opp:bw', 'Brightwater big', 'account:brightwater');
  // only ops/CRO can record one
  await setToday('2027-05-10');
  await h.as('person:mina'); await h.go('exceptions');
  const bad = await h.commit([{ entity: 'exception:x', attr: 'kind', value: 'exception' }, { entity: 'exception:x', attr: 'exc_account', value: 'account:northwind' }, { entity: 'exception:x', attr: 'exc_limit', value: '40' }], 'person:mina');
  h.ok(bad.refused.length === 1 && /Sales Operations or the CRO/.test(bad.refused[0]), 'a rep cannot record a pricing exception');
  await h.as('person:sam'); await h.go('exceptions');
  await page.selectOption('#ex_acct', 'account:northwind'); await page.fill('#ex_limit', '40'); await page.selectOption('#ex_by', 'person:cathy'); await page.fill('#ex_until', '2027-06-30'); await page.fill('#ex_note', 'CRO-agreed pilot'); await page.click('[data-act=newexception]');
  const [ex] = await h.ents(`e.kind=='exception'`);
  h.ok(ex && ex.account_name === 'Northwind Grocers' && ex.state === 'active', 'exception recorded and active');
  const mkQuote = async (opp, disc, who) => { await h.as(who); await h.go('opps'); await page.locator('tr[data-open="' + opp + '"]').click(); await page.fill('#q_disc', String(disc)); await page.click('[data-act=newquote]'); await page.click('#wsin [data-act=close]'); const qs = await h.ents(`e.kind=='quote'&&e.quote_discount=='${disc}'&&e.opp=='${opp}'`); return qs[qs.length - 1].id };
  const q38 = await mkQuote('opp:nw', 38, 'person:mina');
  h.ok(await h.st(q38, 'level') === 1 && await h.st(q38, 'exc_ok') === 'yes', 'Northwind at 38% needs only manager approval');
  await h.go('quotes'); await page.locator('tr[data-open="' + q38 + '"]').click();
  const t = await page.textContent('#wsin');
  h.ok(t.includes('Special arrangement') && t.includes('Catherine Moyo') && t.includes('2027-06-30'), 'the quote shows the exception, who authorised it and when it expires');
  await page.click('#wsin [data-act=qsubmit]'); await page.click('#wsin [data-act=close]');
  await h.as('person:jun'); await h.go('quotes'); await page.locator('tr[data-open="' + q38 + '"]').click(); await page.click('#wsin [data-act=qapprove]');
  h.ok(await h.st(q38, 'status') === 'Approved', 'the manager alone approves it'); await page.click('#wsin [data-act=close]');
  await h.as('person:mina'); await h.go('quotes'); await page.locator('tr[data-open="' + q38 + '"]').click(); await page.click('#wsin [data-act=qsend]');
  h.ok(await h.st(q38, 'status') === 'Sent', 'and it can be sent'); await page.click('#wsin [data-act=close]');
  const q45 = await mkQuote('opp:nw', 45, 'person:mina');
  h.ok(await h.st(q45, 'level') === 2 && await h.st(q45, 'exc_ok') === 'no', 'Northwind at 45% follows manager then VP');
  const qo = await mkQuote('opp:bw', 38, 'person:mina');
  h.ok(await h.st(qo, 'level') === 2 && !(await h.st(qo, 'exception')), 'a 38% quote for another account still needs the VP');
  // a rep cannot attach an exception to someone else's account by direct change
  const forged = await h.commit([{ entity: qo, attr: 'exception', value: ex.id }, { entity: qo, attr: 'exception_limit', value: '40' }, { entity: qo, attr: 'exception_until', value: '2027-06-30' }], 'person:mina');
  h.ok(forged.refused.length === 1, 'an exception cannot be attached to another account\'s quote: ' + forged.refused);
  await setToday('2027-07-02');
  const qlate = await mkQuote('opp:nw', 38, 'person:mina');
  h.ok(await h.st(qlate, 'level') === 2 && !(await h.st(qlate, 'exception')), 'a Northwind quote created after 30 June follows the normal chain');
  h.ok(await h.st(q38, 'level') === 1, 'while the quote created under the exception keeps its terms');
  // list
  await h.as('person:fiona'); await h.go('exceptions');
  const lt = await page.textContent('main');
  h.ok(lt.includes('Northwind Grocers') && lt.includes('40%') && lt.includes('Catherine Moyo') && lt.includes('2027-06-30') && lt.includes('expired'), 'Finance sees the list: account, limit, authoriser, dates, state (now expired)');
  h.ok(lt.includes('38%') || lt.includes('(38%)'), 'and the quotes that used it');
  await h.done();
})();
