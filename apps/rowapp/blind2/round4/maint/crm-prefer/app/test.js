// Playwright checks for Derpy CRM: dashboard, holds from the gate, pipeline rules, approvals, leads, activities,
// time travel, persistence, and Python-vs-browser agreement on computed fields.
// Run: node test.js   (it rebuilds out/app.html first; needs no network and no npm install)
const { chromium } = require('playwright');
const path = require('path');
const { execFileSync } = require('child_process');
execFileSync('python3', [path.join(__dirname, 'build.py')], { stdio: 'inherit' });
const URL = 'file://' + path.join(__dirname, 'out', 'app.html');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('  ok   ' + m) } else { fail++; console.log('  FAIL ' + m) } };

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 950 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) });
  await page.goto(URL);
  await page.selectOption('#me', 'person:sam');   // T4: territory access applies to reps; the original checks run as Sales Ops, who sees everything

  const st = (id, a) => page.evaluate(([id, a]) => (window.crmState().ents[id] || {})[a], [id, a]);
  const idOf = n => page.evaluate(n => { const e = Object.values(window.crmState().ents).find(x => x.name === n || x.subject === n); return e ? e.id : null }, n);
  const toast = () => page.textContent('#toast');
  const go = v => page.click(`nav button[data-v=${v}]`);
  const openRow = async (text) => { await page.locator('tr[data-open]', { hasText: text }).first().click(); await page.waitForSelector('#ws.open'); };
  const drawerAct = a => page.click(`#wsin [data-act=${a}]`);
  const closeDrawer = () => page.click('#wsin [data-act=close]');
  const asPerson = async p => { await page.selectOption('#me', p); };

  console.log('Dashboard and navigation');
  ok((await page.title()) === 'Derpy CRM', 'title comes from app.csv');
  const main = await page.textContent('main');
  ok(main.includes('$412,000') && main.includes('Open pipeline'), 'open pipeline is $412,000 over six open deals');
  ok(main.includes('$390,000'), 'closed won is $390,000 (Oriel line sensors, approved by a sales manager)');
  ok((await page.textContent('nav button[data-v=holds] .cnt')) === '6', 'six holds are counted in the nav');
  for (const v of ['opps', 'accounts', 'leads', 'activities', 'holds', 'audit', 'rules', 'dashboard']) {
    await go(v);
    ok((await page.locator('main h1').count()) === 1, `screen ${v} renders`);
  }

  console.log('Python and browser agree on computed fields');
  const py = require('./out/computed.json');
  const diffs = await page.evaluate(py => { const S = window.crmState(); const out = []; let n = 0;
    for (const [id, f] of Object.entries(py)) for (const [k, v] of Object.entries(f)) { n++; const b = S.ents[id] && S.ents[id][k];
      const same = (typeof v === 'number' || typeof b === 'number') ? Math.abs(Number(v) - Number(b)) < 1e-6 : String(v) === String(b);
      if (!same) out.push(id + '.' + k + ' py=' + v + ' js=' + b) } return { n, out } }, py);
  ok(diffs.out.length === 0 && diffs.n >= 140, `browser and Python agree on all ${diffs.n} computed values` + (diffs.out.length ? ': ' + diffs.out.slice(0, 5).join('; ') : ''));

  console.log('Gate holds from the sample data');
  await go('holds');
  const holdText = await page.textContent('main');
  ok(holdText.includes("'Hospitality' is outside the declared domain"), 'an unknown industry code is held, with its reason');
  ok(holdText.includes('a qualified lead needs an email address'), 'a lead qualified without an email is held, with the rule message');
  ok(holdText.includes('sources disagree in one batch about account:pinecrest.annual_revenue'), 'two sources disagreeing on Pinecrest revenue are both held');
  ok(holdText.includes('no rule allows status from') , 'an out-of-order stage jump is held');
  ok(await st('account:pinecrest', 'annual_revenue') === '26000000', 'the held revenue conflict did not overwrite the stored value');

  console.log('Opportunities and saved views');
  await go('opps');
  ok(await page.locator('tr[data-open]').count() === 8, 'all eight opportunities listed');
  await page.click('[data-rv="opp:overdue"]');
  ok(await page.locator('tr[data-open]').count() === 1 && (await page.textContent('main')).includes('Pinecrest analytics add-on'), 'saved view "Past close date" finds the one overdue deal');
  await page.click('[data-rv="opp:opps"]');
  await page.fill('#q', 'bramble');
  ok(await page.locator('tr[data-open]').count() === 1, 'search narrows to Bramble');
  await page.fill('#q', '');

  console.log('Stage rules and guards');
  await asPerson('person:sam');
  await go('opps');
  await openRow('Brightwater scheduling pilot');
  await drawerAct('advance');
  ok(await st(await idOf('Brightwater scheduling pilot'), 'status') === 'Discovery', 'Brightwater advances from Prospecting to Discovery');
  await closeDrawer();
  await openRow('Harlow fleet telematics');
  ok(await page.locator('#wsin [data-act=won]').count() === 0, 'Closed won is not offered from Needs analysis (only from Negotiation)');
  ok(await st(await idOf('Harlow fleet telematics'), 'status') === 'Proposal', 'Harlow fleet telematics is at Proposal (no jump to won)');
  await closeDrawer();
  await openRow('Brightwater scheduling pilot');
  await drawerAct('lost');
  ok((await toast()).includes('a lost deal needs a loss reason'), 'losing a deal without a reason is held by the guard');
  ok(await st(await idOf('Brightwater scheduling pilot'), 'status') === 'Discovery', 'held loss did not move the deal');
  await page.selectOption('#losscat', 'Timing');   // T6: the reason now comes from a set list
  await page.fill('#lossr', 'Budget moved to next year');
  await drawerAct('lost');
  ok(await st(await idOf('Brightwater scheduling pilot'), 'status') === 'Closed lost', 'with a reason, the deal closes as lost');
  await closeDrawer();

  console.log('Approval for a large deal (segregation of duties)');
  const h7 = await idOf('Harlow expansion EU');
  await openRow('Harlow expansion EU');
  for (let i = 0; i < 4; i++) await drawerAct('advance');
  ok(await st(h7, 'status') === 'Negotiation', 'Harlow expansion EU reaches Negotiation in four steps');
  // T6: a won deal also needs a customer PO and an accepted quote; supply them so this block still tests the approval limit
  await page.evaluate(() => { const C = window.crmCore, q = 'quote:t1', r = (a, v) => ({ entity: q, attr: a, value: v });
    C.commit([r('kind', 'quote'), r('name', 'Harlow EU quote'), r('quote_discount', '0'), r('amount', '95000'), r('created', '2026-12-04'), r('owner', 'person:sam'), r('status', 'Draft'),
      { entity: 'edge:for:' + q, attr: 'from', value: q }, { entity: 'edge:for:' + q, attr: 'kind', value: 'for' }, { entity: 'edge:for:' + q, attr: 'to', value: 'opp:o7' }, { entity: 'edge:for:' + q, attr: 'rule', value: 'test' }], { source: 'test', me: 'person:sam' });
    C.commit([r('status', 'Sent')], { source: 'test', me: 'person:sam' }); C.commit([r('status', 'Accepted')], { source: 'test', me: 'person:sam' }); window.crmRefresh() });
  await page.fill('#f_po', 'PO-7001');
  await drawerAct('savedeal');
  await drawerAct('won');
  ok((await toast()).includes("sales manager's approval"), 'closing a $95,000 deal without a manager is held: ' + (await toast()));
  await page.selectOption('#f_appr', 'person:mina');
  await drawerAct('savedeal');
  await drawerAct('won');
  ok((await toast()).includes("sales manager's approval"), 'an account executive cannot be the approver for a $95,000 deal');
  await page.selectOption('#f_appr', 'person:jun');
  await drawerAct('savedeal');
  await drawerAct('won');
  ok(await st(h7, 'status') === 'Closed won' && await st(h7, 'approver') === 'person:jun', 'the sales manager approves and the deal closes as won');
  await closeDrawer();
  await asPerson('person:sam');

  console.log('Creating records and logging activities');
  await go('opps');
  await page.fill('#no_name', 'Kestrel test deal');
  await page.selectOption('#no_acct', 'account:harlow');
  await page.fill('#no_amt', '60000');
  await page.click('[data-act=newopp]');
  const newId = await idOf('Kestrel test deal');
  ok(newId && await st(newId, 'status') === 'Prospecting' && await st(newId, 'owner') === 'person:sam', 'new opportunity starts at Prospecting, owned by the acting person');
  ok((await page.textContent('main')).includes('Kestrel test deal'), 'new opportunity appears in the list');
  await openRow('Kestrel test deal');
  await page.fill('#a_subj', 'Intro call with Dana');
  await drawerAct('logact');
  ok((await page.textContent('#wsin')).includes('Intro call with Dana'), 'logged activity appears on the opportunity');
  await closeDrawer();
  await go('activities');
  await openRow('Intro call with Dana');
  await drawerAct('done');
  const actId = await idOf('Intro call with Dana');
  ok(await st(actId, 'status') === 'Done', 'an activity can be marked done');
  await closeDrawer();

  console.log('Leads');
  await go('leads');
  await page.fill('#nl_name', 'Persist Test (Invented Labs)');
  await page.selectOption('#nl_src', 'Web');
  await page.click('[data-act=newlead]');
  const leadId = await idOf('Persist Test (Invented Labs)');
  ok(leadId && await st(leadId, 'status') === 'New', 'new lead starts as New');
  await openRow('Quarry Lane Labs');
  await drawerAct('leadnext');
  ok(await st(await idOf('Owen Tate (Quarry Lane Labs)'), 'status') === 'Qualified', 'Quarry Lane Labs goes from Working to Qualified');
  await closeDrawer();
  await openRow('Mei Lin (Cobalt Dental)');
  await drawerAct('leadnext');
  ok((await toast()).includes('a qualified lead needs an email address'), 'Cobalt Dental is held going to Qualified with no email: ' + (await toast()));
  ok(await st(await idOf('Mei Lin (Cobalt Dental)'), 'status') === 'Working', 'the held qualification left Cobalt Dental at Working');
  await closeDrawer();

  console.log('Time travel');
  await page.evaluate(() => window.crmSetTime('2026-12-02T10:00Z'));
  ok((await page.textContent('#banner')).includes('2026-12-02 10:00') && await page.locator('#banner.on').count() === 1, 'banner shows the belief time');
  ok(await st(await idOf('Oriel line sensors'), 'status') === 'Needs analysis', 'as believed on Dec 2, Oriel line sensors was at Needs analysis');
  await go('opps');
  await openRow('Oriel line sensors');
  ok((await page.textContent('#wsin')).includes('Read-only') && await page.locator('#wsin [data-act=advance]:not(:disabled),#wsin [data-act=won]:not(:disabled)').count() === 0, 'the past view of a deal is read-only: no enabled stage buttons');
  await closeDrawer();
  await page.evaluate(() => window.crmSetTime(null));
  ok(await st(await idOf('Oriel line sensors'), 'status') === 'Closed won', 'back to Live: Oriel line sensors is Closed won');
  ok(await page.locator('#banner.on').count() === 0, 'the banner goes away in Live');

  console.log('Persistence');
  await page.reload();
  ok(await idOf('Persist Test (Invented Labs)') !== null, 'a lead created in the page is still there after a reload');
  ok(await idOf('Kestrel test deal') !== null, 'an opportunity created in the page is still there after a reload');
  ok(await st(await idOf('Harlow expansion EU'), 'status') === 'Closed won', 'the approved deal is still Closed won after a reload');

  ok(errors.length === 0, 'no page errors: ' + errors.slice(0, 3).join(' | '));
  console.log(`\n${pass} passed, ${fail} failed`);
  await browser.close();
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1) });
