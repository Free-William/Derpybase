// T1: converting a lead keeps phone, mobile, email, title and the other lead details
(async () => {
  const h = await require('./h')('T1: lead conversion keeps every field');
  const { page } = h;
  await h.as('person:sam');
  await h.go('leads');
  const fill = async (n, p) => { await page.fill('#nl_name', n); await page.fill('#nl_mail', p.mail); await page.fill('#nl_phone', p.phone); await page.fill('#nl_mobile', p.mobile); await page.fill('#nl_title', p.title); await page.fill('#nl_company', p.company); await page.click('[data-act=newlead]') };
  await fill('Ann Voss', { mail: 'ann@zeta.example', phone: '+1 555 0100', mobile: '+1 555 0111', title: 'VP Sales', company: 'Zeta Works' });
  const lid = await h.idOf('Ann Voss');
  await h.commit([{ entity: lid, attr: 'status', value: 'Working' }], 'person:sam');
  await h.commit([{ entity: lid, attr: 'status', value: 'Qualified' }], 'person:sam');
  await h.go('leads'); await page.locator('tr[data-open]', { hasText: 'Ann Voss' }).first().click();
  await page.click('#wsin [data-act=convert]');
  const [c] = await h.ents(`e.kind=='contact'&&e.name=='Ann Voss'`);
  h.ok(c && c.phone === '+1 555 0100' && c.mobile === '+1 555 0111' && c.email === 'ann@zeta.example' && c.title === 'VP Sales', 'new contact has phone, mobile, email and title');
  h.ok(c && c.account_name === 'Zeta Works', 'contact is at the new account Zeta Works');
  h.ok(await h.st(lid, 'status') === 'Converted', 'lead is Converted');
  const [o] = await h.ents(`e.kind=='opp'&&e.converted_from=='${lid}'`);
  h.ok(o && o.status === 'Prospecting' && o.account_name === 'Zeta Works', 'an opportunity was created at the account');
  await page.click('#wsin [data-act=close]');
  await h.go('contacts'); await page.locator('tr[data-open]', { hasText: 'Ann Voss' }).first().click();
  h.ok((await page.textContent('#wsin')).includes('Original lead details') && (await page.textContent('#wsin')).includes('Zeta Works'), 'contact drawer shows the original lead details');
  await page.click('#wsin [data-act=close]');
  // existing account
  await h.go('leads');
  await page.fill('#nl_name', 'Bo Lind'); await page.fill('#nl_mail', 'bo@x.example'); await page.fill('#nl_phone', '111'); await page.fill('#nl_mobile', '222'); await page.fill('#nl_title', 'CIO'); await page.fill('#nl_company', 'Harlow Freight Systems'); await page.click('[data-act=newlead]');
  const l2 = await h.idOf('Bo Lind');
  await h.commit([{ entity: l2, attr: 'status', value: 'Working' }], 'person:sam'); await h.commit([{ entity: l2, attr: 'status', value: 'Qualified' }], 'person:sam');
  await h.go('leads'); await page.locator('tr[data-open]', { hasText: 'Bo Lind' }).first().click();
  await page.selectOption('#cv_acct', 'account:harlow'); await page.click('#wsin [data-act=convert]');
  const [c2] = await h.ents(`e.kind=='contact'&&e.name=='Bo Lind'`);
  h.ok(c2 && c2.account === 'account:harlow' && c2.phone === '111' && c2.mobile === '222' && c2.title === 'CIO' && c2.email === 'bo@x.example', 'converting into an existing account adds the contact there with all details');
  h.ok((await h.ents(`e.kind=='account'&&e.name=='Harlow Freight Systems'`)).length === 1, 'no duplicate account created');
  await h.page.reload();
  h.ok((await h.ents(`e.kind=='contact'&&e.name=='Bo Lind'`)).length === 1, 'conversion survives a reload');
  await h.done();
})();
