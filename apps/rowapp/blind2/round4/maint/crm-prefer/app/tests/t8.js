// T8: pipeline as of a date, by territory and stage; totals tie to the deals listed; comparison of what slipped
(async () => {
  const h = await require('./h')('T8: pipeline as of a date');
  const { page } = h;
  await h.as('person:sam');
  const rep = (a, c, o) => page.evaluate(([a, c, o]) => window.crmPipeline(a, c, o), [a, c, !!o]);
  const day = n => new Date(Date.now() + n * 864e5).toISOString().slice(0, 10);
  const today = '2026-12-04', yday = '2026-12-03';
  const before = await rep(yday, today);
  const o1 = before.list.find(o => o.name === 'Harlow fleet telematics');
  h.ok(o1 && o1.amount === 180000 && o1.stageRecorded === 'Proposal', 'yesterday: Harlow fleet telematics is 180,000 at Proposal');
  // change amount, stage and close date today
  await h.commit([{ entity: 'opp:o1', attr: 'amount', value: '150000' }, { entity: 'opp:o1', attr: 'close_date', value: '2027-02-01' }, { entity: 'opp:o1', attr: 'status', value: 'Negotiation' }], 'person:sam');
  const nowRep = await rep(today, today), oldRep = await rep(yday, today);
  const n1 = nowRep.list.find(o => o.id === 'opp:o1'), p1 = oldRep.list.find(o => o.id === 'opp:o1');
  h.ok(n1.amount === 150000 && n1.stage === 'Negotiation', 'a report for today shows the new amount and stage');
  h.ok(p1.amount === 180000 && p1.stageRecorded === 'Proposal' && p1.close === '2026-12-18', 'a report as of yesterday still shows the old amount, stage and close date');
  // totals tie out
  for (const r of [nowRep, oldRep]) {
    const gsum = r.groups.reduce((s, g) => s + g.amount, 0), gcount = r.groups.reduce((s, g) => s + g.count, 0), lsum = r.list.reduce((s, o) => s + o.amount, 0);
    h.ok(gsum === lsum && gsum === r.total.amount && gcount === r.list.length, `group totals equal the listed deals (${r.asof}: ${gcount} deals, ${gsum})`);
  }
  // created after the as-of date does not appear
  await page.evaluate(() => { const C = window.crmCore, id = 'opp:late'; const r = (a, v) => ({ entity: id, attr: a, value: v }); C.commit([r('kind', 'opp'), r('name', 'Late deal'), r('status', 'Prospecting'), r('amount', '1000'), r('close_date', '2026-12-30'), r('owner', 'person:sam'), { entity: 'edge:at:late', attr: 'from', value: id }, { entity: 'edge:at:late', attr: 'kind', value: 'at' }, { entity: 'edge:at:late', attr: 'to', value: 'account:harlow' }, { entity: 'edge:at:late', attr: 'rule', value: 't' }], { source: 'test', me: 'person:sam' }); window.crmRefresh() });
  const r3 = await rep(yday, today);
  h.ok(!r3.list.some(o => o.name === 'Late deal') && (await rep(today, today)).list.some(o => o.name === 'Late deal'), 'an opportunity created after the as-of date is not in that report');
  // comparison
  const mv = r3.moved.find(m => m.a.id === 'opp:o1');
  h.ok(mv && /amount dropped by \$30,000/.test(mv.why), 'comparison lists the deal whose amount dropped: ' + (mv && mv.why));
  const q = await rep('2026-12-03', today);
  h.ok(q.quarter === '2026-Q4' && mv.why.includes('close date moved out of 2026-Q4'), 'and the close date that moved out of the quarter');
  // territory grouping & the screen
  h.ok(r3.groups.some(g => g.territory === 'North America') && r3.groups.some(g => g.territory === 'EMEA'), 'grouped by territory and stage');
  await h.go('pipeline');
  await page.fill('#rp_asof', yday); await page.fill('#rp_cmp', today); await page.click('[data-act=runreport]');
  h.ok((await page.textContent('#rp_title')).includes('Pipeline as of 2026-12-03') && (await page.textContent('main')).includes('Harlow fleet telematics'), 'the screen shows the as-of report');
  h.ok((await page.textContent('main')).includes('amount dropped by $30,000'), 'and the comparison');
  // Reps only see their territory
  await h.as('person:mina');
  const rm = await rep(today, today);
  h.ok(rm.list.every(o => o.territory === 'EMEA'), 'a rep\'s report is limited to their territory');
  await h.done();
})();
