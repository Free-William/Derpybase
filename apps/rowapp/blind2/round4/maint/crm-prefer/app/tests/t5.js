// T5: seven-stage process; legacy deals migrate, history is labelled, closed deals untouched, saved page data replays
(async () => {
  const h = await require('./h')('T5: seven stages');
  const { page } = h;
  await h.as('person:sam');
  await h.go('opps');
  const opts = await page.$$eval('#no_stage option', o => o.map(x => x.textContent));
  h.ok(JSON.stringify(opts) === JSON.stringify(['Prospecting', 'Discovery', 'Solution Design', 'Proposal', 'Negotiation', 'Closed won', 'Closed lost']), 'new opportunity offers the seven stages in order: ' + opts.join(','));
  const o8 = await h.idOf('Pinecrest analytics add-on'); // was at "Needs analysis" (the old Develop)
  h.ok(await h.st(o8, 'status') === 'Solution Design' && await h.st(o8, 'probability') === 40, 'a deal at the old Develop-type stage is now Solution Design at 40%');
  const o5 = await h.idOf('Oriel line sensors'), o3 = await h.idOf('Pinecrest seats renewal');
  h.ok(await h.st(o5, 'status') === 'Closed won' && await h.st(o5, 'close_date') === '2027-02-26' && await h.st(o3, 'status') === 'Closed lost', 'closed deals keep their status and close dates');
  h.ok(await h.st(await h.idOf('Harlow fleet telematics'), 'status') === 'Proposal', 'Proposal is unchanged');
  await h.go('opps'); await page.locator('tr[data-open]', { hasText: 'Pinecrest analytics add-on' }).first().click();
  const t = await page.textContent('#wsin');
  h.ok(/status = Qualification[^=]*retired stage; now called Discovery/.test(t) && /status = Needs analysis[^=]*retired stage; now called Solution Design/.test(t) && t.includes('new 7-stage process'), 'history keeps the original stage changes, labelled');
  // override kept
  await page.fill('#f_prob', '55'); await page.click('#wsin [data-act=savedeal]');
  h.ok(await h.st(o8, 'probability') === 55, 'a hand-set probability overrides the stage default');
  await page.click('#wsin [data-act=advance]');
  h.ok(await h.st(o8, 'status') === 'Proposal' && await h.st(o8, 'probability') === 55, 'the override survives a stage change');
  // dashboard totals consistent in the past view too
  const sumStages = async () => page.evaluate(() => [...document.querySelectorAll('main .card')].find(c => c.textContent.startsWith('Pipeline by stage')).querySelectorAll('tbody tr').length);
  await page.click('#wsin [data-act=close]'); await h.go('dashboard');
  h.ok(await sumStages() === 7, 'dashboard groups by the seven stages');
  await page.evaluate(() => window.crmSetTime('2026-12-02T10:00Z'));
  const past = await page.textContent('main');
  h.ok(past.includes('Solution Design') && /Pipeline by stage/.test(past), 'last quarter-style (past) view still groups legacy stages under the new names');
  await page.evaluate(() => window.crmSetTime(null));
  // replay: an old saved log with legacy stage names still lands
  await page.evaluate(() => { localStorage.setItem('derpy-crm-v1', JSON.stringify([{ rows: [{ entity: 'opp:o2', attr: 'status', value: 'Qualification' }], source: 'old page', origin: 'supplied', at: '2026-12-04T11:00Z', me: 'person:sam', label: 'old' }, { rows: [{ entity: 'opp:o2', attr: 'status', value: 'Needs analysis' }], source: 'old page', origin: 'supplied', at: '2026-12-04T11:05Z', me: 'person:sam', label: 'old' }])) });
  await page.reload();
  h.ok(await h.st('opp:o2', 'status') === 'Solution Design', 'saved actions that used the old stage names replay as the new stages');
  await h.done();
})();
