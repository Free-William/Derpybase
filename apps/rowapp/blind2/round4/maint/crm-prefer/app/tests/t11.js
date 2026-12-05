// T11: Sales Territory (from the account) and Booking Entity (Finance); old Region values sorted by who set them; two reports
(async () => {
  const h = await require('./h')('T11: territory vs booking entity');
  const { page } = h;
  const setRegion = (id, v, by) => page.evaluate(([id, v, by]) => { const r = window.crmCore.commit([{ entity: id, attr: 'opp_region', value: v }], { source: by, origin: 'supplied', me: 'person:sam', label: 'legacy' }); window.crmRefresh(); return r.held.length }, [id, v, by]);
  await h.as('person:sam');
  await setRegion('opp:o5', 'Germany', 'Derpy CRM page (Fiona Lane)');
  await setRegion('opp:o1', 'North America', 'Derpy CRM page (Sam Ortega)');
  await setRegion('opp:o7', 'EMEA', 'Derpy CRM page (Sam Ortega)');
  await setRegion('opp:o8', 'France', 'Derpy CRM page (Mina Okafor)');
  await setRegion('opp:o2', 'APAC', 'CRM export');
  const info = id => page.evaluate(id => window.crmRegionInfo(id), id);
  let i5 = await info('opp:o5');
  h.ok(i5.booking === 'Germany' && i5.treated === 'booking entity' && !i5.review && i5.territory === 'EMEA', 'a Region last set by Finance shows as Booking Entity (and Sales Territory comes from the account)');
  const i1 = await info('opp:o1');
  h.ok(i1.treated === 'sales territory' && i1.territory === 'North America' && !i1.booking && !i1.review, 'a Region last set by Sales Ops shows as Sales Territory');
  h.ok(i5.legacy === 'Germany' && i5.history.length === 1 && i5.history[0].source.includes('Fiona Lane'), 'the original value and who set it are kept');
  await h.go('regionreview');
  const rv = await page.textContent('#review_list');
  h.ok(rv.includes('Harlow expansion EU') && rv.includes('account is in North America') && rv.includes('Pinecrest analytics add-on') && rv.includes('Bramble') === false && rv.includes('Brightwater scheduling pilot'), 'unclear values are on the review list with a reason');
  h.ok(!rv.includes('Oriel line sensors') && !rv.includes('Harlow fleet telematics'), 'confident ones are not on it');
  // history stays: change who set it later
  await setRegion('opp:o5', 'Ireland', 'Derpy CRM page (Fiona Lane)');
  i5 = await info('opp:o5'); h.ok(i5.history.length === 2 && i5.booking === 'Ireland', 'a later Finance edit supersedes but the history stays (2 entries)');
  // Finance edits Booking Entity; reps cannot
  await h.as('person:fiona'); await h.go('opps');
  await page.locator('tr[data-open="opp:o5"]').click();
  await page.fill('#f_book', 'Netherlands'); await page.click('#wsin [data-act=savebooking]');
  h.ok(await h.st('opp:o5', 'booking_entity') === 'Netherlands', 'Finance can edit Booking Entity on a deal');
  await page.keyboard.press('Escape');
  await h.as('person:mina');
  const rr = await h.commit([{ entity: 'opp:o2', attr: 'booking_entity', value: 'Spain' }], 'person:mina');
  h.ok(rr.refused.length === 1 && /Finance/.test(rr.refused[0]), 'a rep cannot change Booking Entity: ' + rr.refused[0]);
  await h.go('opps'); await page.locator('tr[data-open="opp:o2"]').click();
  h.ok(await page.locator('#f_book:disabled').count() === 1, 'and the field is disabled for them'); await page.keyboard.press('Escape');
  // sales territory follows the account
  await h.as('person:sam'); await h.commit([{ entity: 'account:oriel', attr: 'region', value: 'APAC' }], 'person:sam');
  h.ok(await h.st('opp:o5', 'sales_territory') === 'APAC', 'Sales Territory follows the account when it moves');
  // reports
  await h.go('regions');
  const com = await page.textContent('#commission'), rev = await page.textContent('#revenue');
  h.ok(com.includes('APAC') && rev.includes('Netherlands') && !rev.includes('APAC'), 'the commission report groups by Sales Territory, the revenue report by Booking Entity: the same deal sits under APAC and Netherlands');
  await h.done();
})();
