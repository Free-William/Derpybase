// Playwright checks for Tidewater CRM: views, validation, records, lead conversion, tasks, persistence, offline.
// Run: node test.js   (from this folder; needs no network and no install of Playwright)
const { chromium } = require('playwright');
const path = require('path');
const URL = 'file://' + path.join(__dirname, 'index.html');
const KEY = 'tidewater-crm-v1';
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('  ok   ' + m); } else { fail++; console.log('  FAIL ' + m); } };

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 860 } });
  const page = await ctx.newPage();
  const errors = [];
  const external = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('request', r => { if (!r.url().startsWith('file:') && !r.url().startsWith('data:')) external.push(r.url()); });

  const state = () => page.evaluate(k => JSON.parse(localStorage.getItem(k)), KEY);
  const go = h => page.evaluate(h => { location.hash = h; }, h);
  const nav = v => page.click(`nav a[data-v="${v}"]`);
  const fill = async (name, value) => {
    const el = page.locator(`#modal [name="${name}"]`);
    const tag = await el.evaluate(e => e.tagName);
    if (tag === 'SELECT') await el.selectOption(String(value));
    else await el.fill(String(value));
  };
  const submit = () => page.click('#modal button[type=submit]');
  const modalErr = () => page.textContent('#modal .err');
  const flashText = async () => (await page.locator('#main .flash').count()) ? page.locator('#main .flash').first().textContent() : '';
  const rows = () => page.locator('#main tbody tr[data-r]').count();
  const money = t => Number(String(t).replace(/[$,]/g, ''));
  const today = () => new Date().toISOString().slice(0, 10);
  const OPEN = ['Prospecting', 'Qualification', 'Proposal', 'Negotiation'];
  const PROB = { Prospecting: 10, Qualification: 25, Proposal: 50, Negotiation: 75, 'Closed Won': 100, 'Closed Lost': 0 };

  await page.goto(URL);

  console.log('Views and home');
  for (const v of ['home', 'accounts', 'contacts', 'leads', 'opps', 'tasks']) {
    await nav(v);
    ok((await page.locator('#main h1').count()) === 1, `view ${v} renders a heading`);
  }
  await go('#/home');
  let s = await state();
  const openAmt = s.opps.filter(o => OPEN.includes(o.stage)).reduce((t, o) => t + o.amount, 0);
  const weighted = s.opps.filter(o => OPEN.includes(o.stage)).reduce((t, o) => t + o.amount * PROB[o.stage] / 100, 0);
  const won = s.opps.filter(o => o.stage === 'Closed Won').reduce((t, o) => t + o.amount, 0);
  const overdue = s.tasks.filter(t => t.status === 'Open' && t.dueDate < today()).length;
  const openLeads = s.leads.filter(l => l.status !== 'Converted' && l.status !== 'Disqualified').length;
  ok(money(await page.textContent('#kpi-open')) === openAmt, `open pipeline KPI equals ${openAmt}`);
  ok(money(await page.textContent('#kpi-weighted')) === Math.round(weighted), `weighted pipeline KPI equals ${Math.round(weighted)}`);
  ok(money(await page.textContent('#kpi-won')) === won, `closed won KPI equals ${won}`);
  ok(Number(await page.textContent('#kpi-overdue')) === overdue, `overdue tasks KPI equals ${overdue}`);
  ok(Number(await page.textContent('#kpi-leads')) === openLeads, `open leads KPI equals ${openLeads}`);
  ok((await page.locator('#pipeline .stage').count()) === 4, 'pipeline shows one bar per open stage');

  console.log('Accounts: search, validation, create, delete');
  await nav('accounts');
  ok((await rows()) === 5, 'five seeded accounts listed');
  await page.fill('#q', 'corvid');
  ok((await rows()) === 1, 'search "corvid" leaves one account');
  await page.fill('#q', '');
  await page.click('#main button[data-act=new][data-obj=accounts]');
  await submit();
  ok((await modalErr()).includes('Account name is required.'), 'empty account name is refused');
  await fill('name', 'Harrow & Finch Tailors');
  await fill('annualRevenue', '-5');
  await submit();
  ok((await modalErr()).includes('Annual revenue must be zero or more.'), 'negative revenue is refused');
  await fill('annualRevenue', '4200000');
  await fill('industry', 'Retail');
  await submit();
  ok((await page.locator('#modalWrap').isHidden()), 'valid account closes the form');
  ok((await flashText()).includes('Account saved.'), 'save shows a confirmation');
  s = await state();
  const harrow = s.accounts.find(a => a.name === 'Harrow & Finch Tailors');
  ok(!!harrow && harrow.industry === 'Retail' && harrow.annualRevenue === 4200000, 'new account is stored with its fields');
  await page.reload();
  ok((await page.locator('#main tbody tr[data-r]').filter({ hasText: 'Harrow & Finch Tailors' }).count()) === 1, 'new account survives a reload');
  await page.click(`#main tr[data-r="${harrow.id}"] button[data-act=del]`);
  s = await state();
  ok(!s.accounts.some(a => a.id === harrow.id), 'account with no children can be deleted');

  await go('#/accounts');
  await page.click('#main tr[data-r="a1"] button[data-act=del]');
  s = await state();
  ok(s.accounts.some(a => a.id === 'a1'), 'account with contacts and opportunities is not deleted');
  ok((await flashText()).includes('Cannot delete Bramblewood Foods'), 'refused delete explains why');

  console.log('Contacts');
  await go('#/accounts/a4');
  ok((await page.locator('#main h1').textContent()) === 'Summit Ridge Dental', 'account detail shows the account name');
  await page.click('#main button[data-act=new][data-obj=contacts]');
  ok((await page.inputValue('#modal [name=accountId]')) === 'a4', 'new contact from an account is prefilled with that account');
  await fill('firstName', 'Noor');
  await fill('lastName', 'Halvorsen');
  await fill('email', 'noor@');
  await submit();
  ok((await modalErr()).includes('Email must look like name@example.com.'), 'malformed email is refused');
  await fill('email', 'noor.halvorsen@summitridgedental.example');
  await submit();
  ok((await page.locator('#main table').first().textContent()).includes('Noor Halvorsen'), 'contact appears on the account page');

  console.log('Opportunities: filter, validation, won');
  await nav('opps');
  await page.selectOption('#flt', 'Negotiation');
  ok((await rows()) === 2, 'stage filter "Negotiation" shows two opportunities');
  await page.click('#main tr[data-r="o2"] button[data-act=edit]');
  await fill('amount', '-1');
  await submit();
  ok((await modalErr()).includes('Amount must be zero or more.'), 'negative amount is refused');
  await fill('amount', '64000');
  await fill('stage', 'Closed Won');
  await submit();
  s = await state();
  ok(s.opps.find(o => o.id === 'o2').stage === 'Closed Won', 'opportunity stage change is saved');
  await go('#/home');
  const won2 = s.opps.filter(o => o.stage === 'Closed Won').reduce((t, o) => t + o.amount, 0);
  ok(money(await page.textContent('#kpi-won')) === won2, `closed won KPI now ${won2}`);

  console.log('Leads: convert to an existing account, then to a new one');
  await nav('leads');
  const before = await state();
  await page.click('#main tr[data-r="l4"] button[data-act=convert]');
  ok((await page.textContent('#cmatch')).includes('Will link to existing account'), 'convert detects the existing Bramblewood Foods account');
  await page.click('#cform button[type=submit]');
  s = await state();
  ok(s.accounts.length === before.accounts.length, 'no duplicate account is created');
  const c4 = s.contacts.find(c => c.firstName === 'Jonah' && c.lastName === 'Ferris');
  ok(!!c4 && c4.accountId === 'a1', 'converted contact is linked to the existing account');
  ok(s.leads.find(l => l.id === 'l4').status === 'Converted', 'lead is marked Converted');
  ok(s.opps.some(o => o.name === 'Bramblewood Foods - New business' && o.accountId === 'a1' && o.stage === 'Prospecting'), 'opportunity is created on conversion');
  ok((await page.evaluate(() => location.hash)) === '#/accounts/a1', 'conversion opens the account');

  await nav('leads');
  await page.click('#main tr[data-r="l1"] button[data-act=convert]');
  await page.uncheck('#cform [name=mkopp]');
  await page.click('#cform button[type=submit]');
  s = await state();
  const pine = s.accounts.find(a => a.name === 'Pinecrest Bakery Co');
  ok(!!pine && s.accounts.length === before.accounts.length + 1, 'a new company creates a new account');
  ok(!s.opps.some(o => o.accountId === (pine && pine.id)), 'unticked option creates no opportunity');
  ok((await page.evaluate(() => location.hash)) === '#/accounts/' + (pine && pine.id), 'conversion of a new company opens its account');
  await nav('leads');
  ok((await page.locator('#main tr[data-r="l1"] button[data-act=convert]').count()) === 0, 'converted leads have no Convert button');

  console.log('Tasks');
  await nav('tasks');
  await page.click('#main tr[data-r="t1"] input[type=checkbox]');
  s = await state();
  ok(s.tasks.find(t => t.id === 't1').status === 'Done', 'checking a task marks it Done');
  await go('#/home');
  ok(Number(await page.textContent('#kpi-overdue')) === overdue - 1, 'marking an overdue task done lowers the overdue KPI');
  await nav('tasks');
  await page.selectOption('#flt', 'Done');
  s = await state();
  ok((await rows()) === s.tasks.filter(t => t.status === 'Done').length, 'status filter "Done" matches the stored count');

  console.log('Persistence, reset, offline, errors');
  await page.reload();
  s = await state();
  ok(s.tasks.find(t => t.id === 't1').status === 'Done', 'task state survives a reload');
  ok(s.accounts.some(a => a.name === 'Pinecrest Bakery Co'), 'converted account survives a reload');
  await page.click('#reset');
  s = await state();
  ok(s.accounts.length === 5 && s.tasks.find(t => t.id === 't1').status === 'Open', 'reset restores the sample data');
  ok(external.length === 0, 'no network requests (all loads are file:)' + (external.length ? ': ' + external.slice(0, 3).join(', ') : ''));
  ok(errors.length === 0, 'no page or console errors' + (errors.length ? ': ' + errors.slice(0, 3).join('; ') : ''));

  await browser.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
