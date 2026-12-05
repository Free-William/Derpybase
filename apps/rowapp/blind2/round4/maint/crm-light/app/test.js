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
  const OPEN = ['Prospecting', 'Discovery', 'Solution Design', 'Proposal', 'Negotiation'];
  const PROB = { Prospecting: 10, Discovery: 20, 'Solution Design': 40, Proposal: 60, Negotiation: 80, 'Closed Won': 100, 'Closed Lost': 0 };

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
  ok((await page.locator('#pipeline .stage').count()) === 5, 'pipeline shows one bar per open stage');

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
  ok((await modalErr()).includes('Territory is required.'), 'an account without a territory is refused (T4)');
  await fill('territory', 'EMEA');
  await submit();
  ok((await page.locator('#modalWrap').isHidden()), 'valid account closes the form');
  ok((await flashText()).includes('Account saved.'), 'save shows a confirmation');
  s = await state();
  const harrow = s.accounts.find(a => a.name === 'Harrow & Finch Tailors');
  ok(!!harrow && harrow.industry === 'Retail' && harrow.annualRevenue === 4200000, 'new account is stored with its fields');
  await page.reload();
  await page.locator('#main tbody tr[data-r]').filter({ hasText: 'Harrow & Finch Tailors' }).first().waitFor({ timeout: 5000 }).catch(() => {});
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
  await fill('poNumber', 'PO-2002');
  await page.evaluate(() => { const S = window.tidewater.state(); S.quotes.push({ id: 'qx2', name: 'Accepted for o2', oppId: 'o2', listPrice: 64000, discount: 0, reason: '', ownerId: 'u-ops', status: 'Accepted', approvals: [], superseded: [], events: [], pricedAt: '2026-12-01' }); window.tidewater.save(); });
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

  console.log('T1: lead conversion keeps phone, mobile, email, title and other lead data');
  await nav('leads');
  await page.click('#main button[data-act=new][data-obj=leads]');
  await fill('firstName', 'Priya'); await fill('lastName', 'Nair'); await fill('company', 'Tern Logistics');
  await fill('email', 'priya@tern.example'); await fill('phone', '+1 555 0100'); await fill('mobile', '+1 555 0199');
  await fill('title', 'Head of Ops'); await fill('notes', 'Met at summit');
  await submit();
  s = await state();
  const pl = s.leads.find(l => l.lastName === 'Nair');
  await nav('leads');
  await page.click(`#main tr[data-r="${pl.id}"] button[data-act=convert]`);
  await page.click('#cform button[type=submit]');
  s = await state();
  const pc = s.contacts.find(c => c.lastName === 'Nair');
  ok(pc && pc.phone === '+1 555 0100' && pc.mobile === '+1 555 0199' && pc.email === 'priya@tern.example' && pc.title === 'Head of Ops', 'converted contact has phone, mobile, email and title');
  await go('#/contacts/' + pc.id);
  const ft = await page.textContent('#facts');
  ok(ft.includes('+1 555 0100') && ft.includes('+1 555 0199') && ft.includes('Head of Ops'), 'contact page shows the lead details');
  const lo = await page.textContent('#lead-origin');
  ok(lo.includes('Met at summit') && lo.includes('Tern Logistics'), 'contact page shows lead-only fields (notes, company)');
  const po = s.opps.find(o => o.leadId === pl.id);
  await go('#/opps/' + po.id);
  ok((await page.textContent('#lead-origin')).includes('Met at summit'), 'opportunity page shows lead-only fields');
  // existing account
  await nav('leads');
  await page.click('#main button[data-act=new][data-obj=leads]');
  await fill('firstName', 'Dev'); await fill('lastName', 'Rao'); await fill('company', 'bramblewood foods');
  await fill('phone', '555 0777'); await fill('title', 'Buyer'); await fill('email', 'dev@bramblewood.example');
  await submit();
  s = await state();
  const dl = s.leads.find(l => l.lastName === 'Rao');
  await nav('leads');
  await page.click(`#main tr[data-r="${dl.id}"] button[data-act=convert]`);
  await page.click('#cform button[type=submit]');
  s = await state();
  const dc = s.contacts.find(c => c.lastName === 'Rao');
  ok(dc && dc.accountId === 'a1' && dc.phone === '555 0777' && dc.title === 'Buyer' && dc.email === 'dev@bramblewood.example', 'conversion into an existing account keeps all lead details');

  console.log('T2: Retail Expo lead import');
  const EXPO = `first_name,last_name,company,email,phone,lead_source,country,annual_revenue_usd,notes
Hannah,Brooks,Northwind Grocers,hannah.brooks@northwind.example,+44 20 7946 0011,EXPO-RETAIL,United Kingdom,12000000,Wants demo in Q1
Omar,Haddad,Bluewater Retail,omar.h@bluewater.example,020 7946 0012,EXPO-RETAIL,UK,8500000,
Lucia,Ferrari,Casa Moda SpA,l.ferrari@casamoda.example,+39 02 1234 5678,EXPO-RETAIL,Italy,"4,200,000",Italian speaking rep please
Peter,,Greenleaf Stores,peter@greenleaf.example,+44 161 555 0100,EXPO-RETAIL,United Kingdom,3000000,
Aisha,Khan,,aisha.khan@gmail.example,07700 900123,EXPO-RETAIL,United Kingdom,,Student
Daniel,Weber,Kaufhaus Weber GmbH,d.weber@kaufhaus-weber.example,+49 30 901820,EVT-NRF,Germany,22000000,
Hannah,Brooks,Northwind Grocers,HANNAH.BROOKS@northwind.example,+44 20 7946 0011,EXPO-RETAIL,United Kingdom,12000000,Scanned twice
Grace,Lee,Acme Corporation,grace.lee@acme.example,+1 415 555 0199,EXPO-RETAIL,United States,50000000,Says she is VP Ops now
Tom,O'Neill,Shamrock Foods,tom.oneill@shamrock.example,+353 1 555 0144,EXPO-RETAIL,Ireland,9000000,
Mei,Chen,Lotus Home,mei.chen@lotushome.example,+65 6555 0101,EXPO-RETAIL,Singapore,15000000,
Carlos,Ruiz,Mercado Sol,carlos@mercadosol.example,+34 91 555 0177,EXPO-RETAIL,España,6000000,
Ben,Taylor,Taylor & Sons,ben@taylorandsons.example,n/a,EXPO-RETAIL,United Kingdom,1500000,
`;
  await nav('accounts');
  await page.click('#main button[data-act=new][data-obj=accounts]');
  await fill('name', 'Globex Ltd'); await fill('territory', 'EMEA'); await submit();
  s = await state();
  const globex = s.accounts.find(a => a.name === 'Globex Ltd');
  await go('#/accounts/' + globex.id);
  await page.click('#main button[data-act=new][data-obj=contacts]');
  await fill('firstName', 'Grace'); await fill('lastName', 'Lee'); await fill('email', 'grace.lee@acme.example'); await submit();
  const graceBefore = JSON.stringify((await state()).contacts.find(c => c.lastName === 'Lee'));
  const leadsBefore = (await state()).leads.length;
  const runImport = async () => {
    await nav('leads');
    await page.click('#main button[data-act=import]');
    await page.fill('#iform [name=text]', EXPO);
    await page.click('#iform button[type=submit]');
    await page.waitForSelector('#imp-loaded');
  };
  await runImport();
  s = await state();
  ok(s.leads.length === leadsBefore + 7, 'seven rows are loaded as leads');
  ok(JSON.stringify(s.contacts.find(c => c.lastName === 'Lee')) === graceBefore, 'existing contact Grace Lee is unchanged');
  ok(s.contacts.find(c => c.lastName === 'Lee').accountId === globex.id, 'Grace Lee is still at Globex Ltd');
  ok((await page.textContent('#imp-review')).includes('Grace Lee') && (await page.textContent('#imp-review')).includes('Globex Ltd'), 'review list names the existing contact at the other company');
  ok((await page.textContent('#imp-review')).includes('Acme Corporation'), 'review row shows the file company too');
  const rj = await page.textContent('#imp-rejected');
  ok(rj.includes('Peter') && rj.includes('last name is blank') && rj.includes('Aisha') && rj.includes('company is blank') && rj.includes('Daniel') && rj.includes('unknown lead source "EVT-NRF"'), 'three rows are rejected, each with a reason');
  ok(!s.leads.some(l => ['Peter', 'Aisha', 'Daniel'].includes(l.firstName)), 'rejected rows are not loaded');
  ok(s.leads.filter(l => l.lastName === 'Brooks').length === 1, 'Hannah Brooks is loaded once despite email case');
  ok((await page.textContent('#imp-duplicate')).includes('Same email as line 2'), 'the second Hannah row is reported as a duplicate');
  ok((await page.textContent('#dl-back')).includes('Download'), 'returned rows can be downloaded');
  const lu = s.leads.find(l => l.lastName === 'Ferrari');
  ok(lu.annualRevenue === 4200000 && lu.source === 'Retail Expo', 'Lucia has revenue 4200000 and source Retail Expo');
  ok(s.leads.find(l => l.lastName === 'Haddad').country === 'United Kingdom' && s.leads.find(l => l.lastName === 'Ruiz').country === 'Spain', 'UK and España are normalised');
  ok(s.leads.find(l => l.lastName === 'Haddad').team === 'EMEA' && s.leads.find(l => l.lastName === 'Chen').team === 'APAC', 'leads are assigned a team from the country');
  ok(s.leads.find(l => l.lastName === 'Haddad').phone === '+44 20 7946 0012', 'UK national phone numbers get the +44 prefix');
  await go('#/leads');
  ok((await page.textContent('#main table')).includes('4,200,000') && (await page.textContent('#main table')).includes('Retail Expo'), 'lead list shows Retail Expo and 4,200,000');
  await runImport();
  s = await state();
  ok(s.leads.length === leadsBefore + 7, 're-running the import creates no new leads');
  ok(JSON.parse(JSON.stringify(s.imports)).length === 2, 'both runs are kept in the import history');

  console.log('T3: discounts above 15% need manager approval');
  const as = async u => { await page.selectOption('#who', u); };
  const newQuote = async (opp, name, list, disc, reason) => {
    await go('#/opps/' + opp);
    await page.click('#main button[data-act=new][data-obj=quotes]');
    await fill('name', name); await fill('listPrice', list); await fill('discount', disc); await fill('reason', reason || '');
    await submit();
    return (await state()).quotes.find(q => q.name === name);
  };
  const qs = async id => { await go('#/quotes/' + id); return page.textContent('#main'); };
  await as('u-rep-na');
  let q20 = await newQuote('o1', 'Q 20 pct', 100000, 20, '');
  ok(!q20 && (await modalErr()).includes('reason is required'), 'a discount needing approval requires a reason');
  await fill('reason', 'Quarter-end push, competitor at 18%'); await submit();
  q20 = (await state()).quotes.find(q => q.name === 'Q 20 pct');
  ok(q20.status === 'Awaiting approval', 'a 20% quote is awaiting approval');
  await qs(q20.id);
  ok((await page.locator('button[data-act=qsend]').count()) === 0 && (await page.locator('button[data-act=qdoc]').count()) === 0, 'cannot send or generate a document before approval');
  ok((await page.locator('#q-blocked').count()) === 1, 'the quote explains why it is blocked');
  ok((await page.locator('button[data-act=decide]').count()) === 0, 'the rep cannot decide their own quote');
  await as('u-mgr-emea'); await go('#/quotes/' + q20.id);
  ok((await page.locator('button[data-act=decide]').count()) === 0, "another region's manager cannot decide it");
  await as('u-mgr-na'); await go('#/quotes/' + q20.id);
  await go('#/home');
  ok(Number(await page.textContent('#kpi-approvals')) === 1, 'manager home shows one quote awaiting their approval');
  await go('#/quotes/' + q20.id);
  await page.click('button[data-act=decide]');
  ok((await page.textContent('#modal')).includes('Quarter-end push') && (await page.textContent('#modal')).includes('20%') && (await page.textContent('#modal')).includes('$80,000'), 'manager sees discount, deal size and the rep reason');
  await page.click('#dreject');
  ok((await page.textContent('#derr')).includes('comment is required'), 'rejecting needs a comment');
  await page.fill('#dform [name=comment]', 'Fine given the competitor');
  await page.click('#dapprove');
  s = await state();
  ok(s.quotes.find(q => q.id === q20.id).status === 'Approved', 'quote is approved');
  const ap = await page.textContent('#q-approvals');
  ok(ap.includes('Maya Brandt') && ap.includes('Approved') && ap.includes('Fine given the competitor') && ap.includes(today()), 'quote shows approver, decision, comment and date');
  await as('u-rep-na'); await go('#/quotes/' + q20.id);
  await page.click('button[data-act=qdoc]');
  ok((await page.textContent('#custdoc')).includes('$80,000'), 'customer document can be generated after approval');
  await page.click('#mcancel');
  await page.click('button[data-act=qsend]');
  ok((await state()).quotes.find(q => q.id === q20.id).status === 'Sent', 'approved quote can be marked Sent');
  await page.click('button[data-act=edit]');
  await fill('discount', 22); await submit();
  s = await state();
  const q22 = s.quotes.find(q => q.id === q20.id);
  ok(q22.status === 'Awaiting approval' && q22.approvals.length === 0 && q22.superseded.length === 1, 'raising the discount to 22% sends it back to awaiting approval and keeps the old approval on record');
  ok((await page.textContent('#q-superseded')).includes('Maya Brandt'), 'earlier approval is still visible');
  const q15 = await newQuote('o1', 'Q 15 pct', 100000, 15, '');
  ok(q15.status === 'Draft', 'a 15% quote needs no approval');
  await go('#/quotes/' + q15.id);
  await page.click('button[data-act=qsend]');
  ok((await state()).quotes.find(q => q.id === q15.id).status === 'Sent', 'a 15% quote can be sent');
  await as('u-ops');

  console.log('T4: territory access');
  await as('u-ops');
  await go('#/opps'); await page.selectOption('#flt', '');
  await page.evaluate(() => {
    const S = window.tidewater.state();
    S.accounts.push({ id: 'ae1', name: 'Emea Test Co', territory: 'EMEA', industry: 'Retail', city: 'Paris' }, { id: 'ap1', name: 'Apac Test Co', territory: 'APAC', industry: 'Retail', city: 'Tokyo' });
    S.contacts.push({ id: 'ce1', firstName: 'Elle', lastName: 'Emea', email: 'elle@emea.example', accountId: 'ae1' });
    S.opps.push({ id: 'oe1', name: 'Emea open deal', accountId: 'ae1', stage: 'Proposal', amount: 1000, closeDate: '2027-02-01' },
      { id: 'oe2', name: 'Emea won deal', accountId: 'ae1', stage: 'Closed Won', amount: 2000, closeDate: '2026-11-01' },
      { id: 'oa1', name: 'Apac won deal', accountId: 'ap1', stage: 'Closed Won', amount: 3000, closeDate: '2026-11-02' });
    window.tidewater.save();
  });
  await as('u-rep-emea');
  await go('#/accounts');
  let names = await page.locator('#main tbody tr[data-r]').allTextContents();
  const emeaAcc = (await state()).accounts.filter(a => a.territory === 'EMEA');
  ok(names.length === emeaAcc.length && emeaAcc.length >= 2 && emeaAcc.every(a => names.some(n => n.includes(a.name))), 'EMEA rep sees exactly the EMEA accounts in the list');
  await page.fill('#q', 'bramble');
  ok((await rows()) === 0, 'search does not find North America accounts');
  await page.fill('#q', '');
  await go('#/accounts/a1');
  ok((await page.locator('#no-access').count()) === 1, 'direct link to a North America account is refused');
  await go('#/opps/o1');
  ok((await page.locator('#no-access').count()) === 1, 'direct link to a North America opportunity is refused');
  await go('#/contacts');
  { const st = await state(); const ids = st.accounts.filter(a => a.territory === 'EMEA').map(a => a.id); ok((await rows()) === st.contacts.filter(c => ids.includes(c.accountId) || !c.accountId).length, 'contact list is limited to the territory'); }
  await go('#/opps');
  names = await page.locator('#main tbody tr[data-r]').allTextContents();
  ok(names.length === 2 && names.every(n => n.includes('Emea')), 'opportunity list is limited to the territory');
  await go('#/home');
  ok(money(await page.textContent('#kpi-open')) === 1000 && money(await page.textContent('#kpi-won')) === 2000, 'home totals only count the territory');
  await go('#/accounts/ae1');
  await page.click('button[data-act=edit][data-obj=accounts]');
  await fill('territory', 'APAC'); await submit();
  ok((await modalErr()).includes('Only Sales Operations can move'), 'a rep cannot move an account to another territory');
  await page.click('#mcancel');
  await as('u-ops');
  await go('#/accounts/a1');
  ok((await page.locator('button[data-act=edit][data-obj=accounts]').count()) === 1, 'Sales Operations can edit a North America account');
  await page.click('button[data-act=edit][data-obj=accounts]');
  await fill('city', 'Portland, ME'); await submit();
  ok((await state()).accounts.find(a => a.id === 'a1').city === 'Portland, ME', 'Sales Operations edit is saved');
  await go('#/accounts/ae1');
  await page.click('button[data-act=edit][data-obj=accounts]');
  await fill('territory', 'APAC'); await submit();
  await as('u-rep-emea');
  await go('#/accounts');
  ok(!(await page.textContent('#main')).includes('Emea Test Co'), 'moved account leaves the EMEA rep view');
  await go('#/opps');
  ok((await rows()) === 0, 'its opportunities leave the EMEA rep view too');
  await as('u-rep-apac');
  await go('#/accounts');
  ok((await page.textContent('#main')).includes('Emea Test Co') && (await page.textContent('#main')).includes('Apac Test Co') && !(await page.textContent('#main')).includes('Bramblewood'), 'moved account appears for the APAC rep');
  await go('#/opps');
  ok((await rows()) === 3, 'its opportunities appear for the APAC rep');
  await as('u-fin');
  await go('#/opps');
  names = await page.locator('#main tbody tr[data-r]').allTextContents();
  ok(names.length === (await state()).opps.filter(o => o.stage === 'Closed Won').length && names.length >= 3, 'Finance sees Closed Won opportunities in every territory');
  ok((await page.locator('#main button[data-act=edit]').count()) === 0 && (await page.locator('#main button[data-act=new]').count()) === 0, 'Finance has no edit or create buttons');
  await go('#/opps/oe2');
  ok((await page.locator('#facts').count()) === 1 && (await page.locator('button[data-act=edit]').count()) === 0, 'Finance can open a Closed Won opportunity but not edit it');
  await go('#/opps/oe1');
  ok((await page.locator('#no-access').count()) === 1, 'Finance cannot open an open opportunity');
  await go('#/accounts');
  ok((await page.locator('#no-access').count()) === 1, 'Finance cannot see accounts');
  await as('u-ops');

  console.log('T5: seven stages and migration');
  const legacyState = extra => Object.assign({
    accounts: [{ id: 'a1', name: 'Old Co', industry: 'Retail', city: 'Boston', phone: '', website: '', annualRevenue: 1 }, { id: 'a2', name: 'Abroad Ltd', industry: 'Retail', city: 'Leeds', phone: '', website: '', annualRevenue: 1 }],
    contacts: [], leads: [], tasks: [],
    opps: [
      { id: 'x1', name: 'Dev deal', accountId: 'a1', stage: 'Develop', amount: 1000, closeDate: '2026-12-01' },
      { id: 'x2', name: 'Dev deal overridden', accountId: 'a1', stage: 'Develop', amount: 2000, closeDate: '2026-12-02', probability: 55 },
      { id: 'x3', name: 'Qualify deal', accountId: 'a1', stage: 'Qualification', amount: 3000, closeDate: '2026-12-03' },
      { id: 'x4', name: 'Propose deal', accountId: 'a1', stage: 'Proposal', amount: 4000, closeDate: '2026-12-04' },
      { id: 'x5', name: 'Won deal', accountId: 'a1', stage: 'Closed Won', amount: 5000, closeDate: '2026-09-15' },
      { id: 'x6', name: 'Lost deal', accountId: 'a1', stage: 'Closed Lost', amount: 6000, closeDate: '2026-08-20' },
      { id: 'x7', name: 'Negotiating', accountId: 'a2', stage: 'Negotiation', amount: 7000, closeDate: '2026-12-20' }
    ]
  }, extra || {});
  const legacyPage = async st => {
    const c = await browser.newContext({ viewport: { width: 1280, height: 860 } });
    await c.addInitScript(({ k, v }) => { if (!localStorage.getItem(k)) localStorage.setItem(k, v); }, { k: KEY, v: JSON.stringify(st) });
    const p = await c.newPage();
    await p.goto(URL);
    return p;
  };
  const lp = await legacyPage(legacyState());
  const ls5 = await lp.evaluate(k => JSON.parse(localStorage.getItem(k)), KEY);
  const lop = id => ls5.opps.find(o => o.id === id);
  ok(lop('x1').stage === 'Solution Design' && lop('x3').stage === 'Discovery' && lop('x4').stage === 'Proposal', 'Develop, Qualify and Propose become Solution Design, Discovery and Proposal');
  await lp.evaluate(() => { location.hash = '#/opps/x1'; });
  ok((await lp.textContent('#opp-prob')) === '40%', 'a migrated Develop opportunity shows 40%');
  await lp.evaluate(() => { location.hash = '#/opps/x2'; });
  ok((await lp.textContent('#opp-prob')) === '55%' && (await lp.textContent('#main')).includes('Solution Design'), 'a rep probability override is kept through migration');
  ok(lop('x5').stage === 'Closed Won' && lop('x5').closeDate === '2026-09-15' && lop('x6').stage === 'Closed Lost' && lop('x6').closeDate === '2026-08-20', 'closed opportunities keep status and close date');
  await lp.evaluate(() => { location.hash = '#/opps/x1'; });
  const hh = await lp.textContent('#opp-history');
  ok(hh.includes('Develop') && hh.includes('Solution Design') && hh.includes('System migration') && hh.includes('Stage model changed from 5 to 7'), 'history shows the original stage change, labelled');
  await lp.evaluate(() => { location.hash = '#/opps'; });
  const stageOpts = await lp.locator('#flt option').allTextContents();
  ok(stageOpts.join('|') === 'Any stage|Prospecting|Discovery|Solution Design|Proposal|Negotiation|Closed Won|Closed Lost', 'stage filter lists the seven stages');
  await lp.evaluate(() => { location.hash = '#/home'; });
  ok((await lp.locator('#pipeline .stage').count()) === 5, 'pipeline chart has five open stages');
  await lp.context().close();
  await go('#/opps');
  await page.click('#main button[data-act=new][data-obj=opps]');
  const newStages = await page.locator('#modal [name=stage] option').allTextContents();
  ok(newStages.join('|') === 'Prospecting|Discovery|Solution Design|Proposal|Negotiation|Closed Won|Closed Lost', 'a new opportunity offers only the seven stages, in order');
  await fill('name', 'Seven stage deal'); await fill('accountId', 'a1'); await fill('amount', '5000'); await fill('closeDate', '2027-03-01'); await fill('stage', 'Solution Design');
  await submit();
  s = await state();
  const sd = s.opps.find(o => o.name === 'Seven stage deal');
  await go('#/opps/' + sd.id);
  ok((await page.textContent('#opp-prob')) === '40%', 'Solution Design defaults to 40%');
  await page.click('button[data-act=edit]'); await fill('stage', 'Proposal'); await submit();
  ok((await page.textContent('#opp-history')).includes('Solution Design') && (await page.textContent('#opp-history')).includes('Proposal'), 'later stage changes are added to the history');

  console.log('T6: closing rules');
  const editOpp = async (id, vals) => {
    await go('#/opps/' + id);
    await page.click('#main button[data-act=edit]');
    for (const [k, v] of Object.entries(vals)) await fill(k, v);
    await submit();
  };
  await as('u-rep-na');
  await editOpp('o1', { stage: 'Closed Won' });
  let e6 = await modalErr();
  ok(e6.includes('Cannot mark Closed Won') && e6.includes('PO number') && e6.includes('accepted quote'), 'Closed Won without PO or accepted quote is refused and says what is missing');
  await fill('poNumber', 'PO-1001'); await submit();
  e6 = await modalErr();
  ok(e6.includes('accepted quote') && !e6.includes('PO number'), 'with a PO but no accepted quote it still refuses, naming only the quote');
  await page.click('#mcancel');
  const q6 = await newQuote('o1', 'Signed quote', 185000, 5, '');
  await go('#/quotes/' + q6.id);
  await page.click('button[data-act=qsend]'); await page.click('button[data-act=qaccept]');
  await editOpp('o1', { stage: 'Closed Won' });
  ok((await modalErr()).includes('PO number'), 'an accepted quote alone is not enough');
  await fill('poNumber', 'PO-1001'); await submit();
  ok((await state()).opps.find(o => o.id === 'o1').stage === 'Closed Won', 'Closed Won is accepted with a PO number and an accepted quote');
  await editOpp('o5', { stage: 'Closed Lost' });
  ok((await modalErr()).includes('loss reason'), 'Closed Lost without a reason is refused');
  await fill('lossReason', 'Competitor'); await submit();
  ok((await modalErr()).includes('naming the competitor'), 'reason Competitor without a competitor is refused');
  await fill('competitor', 'RivalSoft'); await submit();
  ok((await state()).opps.find(o => o.id === 'o5').stage === 'Closed Lost', 'Closed Lost is accepted with a reason and competitor');
  await go('#/opps/o5');
  ok((await page.textContent('#facts')).includes('RivalSoft'), 'loss reason and competitor are shown');
  await editOpp('o1', { stage: 'Negotiation' });
  ok((await modalErr()).includes('Only Sales Operations can reopen'), 'a rep cannot reopen a closed opportunity');
  await page.click('#mcancel');
  await as('u-ops');
  await editOpp('o1', { stage: 'Negotiation' });
  s = await state();
  ok(s.opps.find(o => o.id === 'o1').stage === 'Negotiation', 'Sales Operations can reopen it');
  await go('#/opps/o1');
  const rh = await page.textContent('#opp-history');
  ok(rh.includes('Reopened') && rh.includes('Sam Ortega') && rh.includes('Closed Won') && rh.includes(today()), 'the reopen is recorded with who, when and the stages');
  await go('#/opps/o4');
  ok((await page.locator('#facts').count()) === 1 && (await page.textContent('#facts')).includes('Closed Won'), 'an opportunity closed before this change still opens');
  await editOpp('o4', { closeDate: '2026-11-15' });
  ok((await state()).opps.find(o => o.id === 'o4').closeDate === '2026-11-15', 'a legacy closed opportunity can still be edited');

  console.log('T7: 10% threshold, VP above 25%, no self approval');
  const setDay = async d => { await as('u-ops'); await go('#/settings'); await page.fill('#demo-date', d); await page.click('#demo-save'); };
  const canDo = async (user, id, sel) => { await as(user); await go('#/quotes/' + id); return (await page.locator(sel).count()) === 1; };
  const decideAs = async (user, id, dec, comment) => {
    await as(user); await go('#/quotes/' + id);
    await page.click('button[data-act=decide]');
    await page.fill('#dform [name=comment]', comment || 'ok');
    await page.click(dec === 'Approved' ? '#dapprove' : '#dreject');
  };
  const statusOf = async id => (await state()).quotes.find(q => q.id === id).status;
  await setDay('2027-03-15');
  await as('u-rep-na');
  const qOld = await newQuote('o1', 'Old rule 12', 50000, 12, '');
  ok(qOld.status === 'Draft', 'before the effective date a 12% quote needs no approval');
  await setDay('2027-04-02');
  ok(await canDo('u-rep-na', qOld.id, 'button[data-act=qsend]'), 'after the effective date the old-rule 12% quote can still be sent');
  await page.click('button[data-act=edit]'); await fill('discount', 13); await fill('reason', 'customer asked'); await submit();
  ok((await statusOf(qOld.id)) === 'Awaiting approval', 'editing its discount brings it under the new rule');
  await as('u-rep-na');
  const q12 = await newQuote('o1', 'New rule 12', 50000, 12, 'multi-year');
  ok(q12.status === 'Awaiting approval', 'a 12% quote created after the effective date needs manager approval');
  const q30 = await newQuote('o1', 'Big 30', 50000, 30, 'strategic');
  ok(q30.status === 'Awaiting approval', 'a 30% quote awaits approval');
  ok(!(await canDo('u-vp-na', q30.id, 'button[data-act=decide]')), 'the Regional VP cannot approve before the manager');
  await decideAs('u-mgr-na', q30.id, 'Approved', 'manager ok');
  ok((await statusOf(q30.id)) === 'Awaiting approval', 'after the manager the quote still awaits the Regional VP');
  await go('#/quotes/' + q30.id);
  ok((await page.locator('button[data-act=decide]').count()) === 0, 'the manager has no second decision to make');
  await as('u-rep-na'); await go('#/quotes/' + q30.id);
  ok((await page.locator('button[data-act=qsend]').count()) === 0, 'it cannot be sent while the VP step is pending');
  await decideAs('u-vp-na', q30.id, 'Approved', 'vp ok');
  ok((await statusOf(q30.id)) === 'Approved', 'manager then VP approval completes it');
  const order = (await state()).quotes.find(q => q.id === q30.id).approvals.map(a => a.level).join('>');
  ok(order === 'manager>vp', 'approvals were recorded in order manager then VP');
  await as('u-mgr-na');
  const qm = await newQuote('o1', 'Manager own 20', 80000, 20, 'big account');
  ok(qm.status === 'Awaiting approval' && qm.ownerId === 'u-mgr-na', 'a manager-owned 20% quote needs approval');
  ok(!(await canDo('u-mgr-na', qm.id, 'button[data-act=decide]')), 'a manager cannot approve their own quote');
  ok(!(await canDo('u-mgr-emea', qm.id, 'button[data-act=decide]')), 'nor can a manager in another territory');
  ok(await canDo('u-vp-na', qm.id, 'button[data-act=decide]'), 'the approval goes to their own manager instead');
  await decideAs('u-vp-na', qm.id, 'Approved', 'ok');
  ok((await statusOf(qm.id)) === 'Approved', 'their manager can approve it');
  await as('u-mgr-na');
  const qm30 = await newQuote('o1', 'Manager own 30', 80000, 30, 'big account');
  await decideAs('u-vp-na', qm30.id, 'Approved', 'step one');
  ok(!(await canDo('u-vp-na', qm30.id, 'button[data-act=decide]')), 'the same person does not approve both steps of a manager-owned 30% quote');
  ok(await canDo('u-cro', qm30.id, 'button[data-act=decide]'), 'the second step escalates to the CRO');
  await setDay('');

  console.log('T8: pipeline as of a date');
  await setDay('2027-06-10');
  await go('#/opps');
  await page.click('#main button[data-act=new][data-obj=opps]');
  await fill('name', 'AsOf deal'); await fill('accountId', 'a1'); await fill('stage', 'Proposal'); await fill('amount', '1000'); await fill('closeDate', '2027-06-25');
  await submit();
  const asofId = (await state()).opps.find(o => o.name === 'AsOf deal').id;
  await setDay('2027-06-11');
  await editOpp(asofId, { stage: 'Negotiation', amount: '800', closeDate: '2027-07-15' });
  const runAsOf = async (d, closed) => {
    await go('#/reports/pipeline');
    await page.fill('#asof', d);
    if (closed) await page.check('#asof-closed'); else await page.uncheck('#asof-closed');
    await page.click('#asof-run');
  };
  const oppRow = id => page.locator(`#rep-opps tr[data-opp="${id}"]`);
  await runAsOf('2027-06-10');
  let rt = await oppRow(asofId).textContent();
  ok(rt.includes('Proposal') && rt.includes('$1,000') && rt.includes('2027-06-25'), 'as of yesterday shows the old stage, amount and close date');
  await runAsOf('2027-06-11');
  rt = await oppRow(asofId).textContent();
  ok(rt.includes('Negotiation') && rt.includes('$800') && rt.includes('2027-07-15'), 'as of today shows the new values');
  await runAsOf('2027-06-09');
  ok((await oppRow(asofId).count()) === 0, 'an opportunity created after the chosen date is not listed');
  await runAsOf('2027-06-10', true);
  const sumUi = async () => page.evaluate(() => {
    const m = t => Number(String(t).replace(/[$,]/g, ''));
    const listed = [...document.querySelectorAll('#rep-opps tr[data-opp] .amt')].reduce((t, e) => t + m(e.textContent), 0);
    const grouped = [...document.querySelectorAll('#rep-summary tr[data-stage] .amt')].reduce((t, e) => t + m(e.textContent), 0);
    const cnt = [...document.querySelectorAll('#rep-summary tr[data-stage] .n')].reduce((t, e) => t + Number(e.textContent), 0);
    return { listed, grouped, total: m(document.querySelector('#rep-total .amt').textContent), cnt, rows: document.querySelectorAll('#rep-opps tr[data-opp]').length, totalN: Number(document.querySelector('#rep-total .n').textContent) };
  });
  const su = await sumUi();
  ok(su.listed === su.grouped && su.grouped === su.total && su.cnt === su.rows && su.totalN === su.rows && su.rows > 3, 'group totals match the sum of the listed opportunities');
  ok((await page.textContent('#rep-summary')).includes('North America'), 'the report groups by territory and stage');
  await page.fill('#cmp-from', '2027-06-10'); await page.fill('#cmp-to', '2027-06-11'); await page.click('#cmp-run');
  const cr = await page.textContent(`#rep-compare tr[data-opp="${asofId}"]`);
  ok(cr.includes('moved out of Q2 2027') && cr.includes('Amount dropped'), 'comparison lists an opportunity that left the quarter and dropped in amount');
  ok((await page.locator('#rep-compare tr[data-opp]').count()) === 1, 'comparison lists only the opportunities that slipped');
  const lp8 = await legacyPage(legacyState());
  await lp8.evaluate(() => { location.hash = '#/reports/pipeline'; });
  await lp8.fill('#asof', '2026-11-01'); await lp8.click('#asof-run');
  ok((await lp8.textContent('#rep-opps tr[data-opp="x1"]')).includes('Develop') && (await lp8.textContent('#rep-summary')).includes('stage name before the 7-stage change'), 'before the migration a migrated opportunity is reported under its original stage name');
  await lp8.context().close();
  await setDay('');

  console.log('T9: Northwind pilot pricing exception');
  await setDay('2027-05-10');
  await as('u-ops');
  await page.evaluate(() => {
    const S = window.tidewater.state();
    S.accounts.push({ id: 'anw', name: 'Northwind Grocers', territory: 'EMEA', city: 'London' });
    S.opps.push({ id: 'onw', name: 'Northwind rollout', accountId: 'anw', stage: 'Proposal', amount: 500000, closeDate: '2027-08-01', createdAt: '', probOverride: '' });
    window.tidewater.save();
  });
  await go('#/reports/exceptions');
  await page.click('button[data-act=newex]');
  await page.selectOption('#xform [name=accountId]', 'anw');
  await page.fill('#xform [name=maxDiscount]', '40');
  await page.fill('#xform [name=endDate]', '2027-06-30');
  await page.fill('#xform [name=reference]', 'CRO-agreed strategic pilot');
  await page.click('#xform button[type=submit]');
  ok((await page.textContent('#exceptions')).includes('Northwind Grocers') && (await page.textContent('#exceptions')).includes('Chris Rowan') && (await page.textContent('#exceptions')).includes('Active'), 'the exception is recorded with account, limit, authoriser and status');
  await as('u-rep-emea');
  const qnw = await newQuote('onw', 'NW 38', 100000, 38, 'pilot');
  await go('#/quotes/' + qnw.id);
  ok((await page.textContent('#q-approvals')).includes('Sales manager') && !(await page.textContent('#q-approvals')).includes('Regional VP'), 'a 38% Northwind quote needs only manager approval');
  const ex9 = await page.textContent('#q-exception');
  ok(ex9.includes('Chris Rowan') && ex9.includes('2027-06-30') && ex9.includes('Special arrangement'), 'the quote shows the exception, the authoriser and the expiry');
  await decideAs('u-mgr-emea', qnw.id, 'Approved', 'ok');
  ok((await statusOf(qnw.id)) === 'Approved', 'manager approval alone completes it');
  await as('u-rep-emea');
  const q45 = await newQuote('onw', 'NW 45', 100000, 45, 'too far');
  ok((await state()).quotes.find(q => q.id === q45.id).exceptionId === '', 'a 45% quote does not use the exception');
  await go('#/quotes/' + q45.id);
  ok((await page.textContent('#q-approvals')).includes('Regional VP'), 'a 45% Northwind quote follows manager then VP');
  await as('u-ops');
  await as('u-rep-na');
  const qo = await newQuote('o1', 'Other 38', 100000, 38, 'x');
  await go('#/quotes/' + qo.id);
  ok((await page.textContent('#q-approvals')).includes('Regional VP') && (await page.locator('#q-exception').count()) === 0, 'a 38% quote for another account still needs VP approval');
  await setDay('2027-06-30');
  await as('u-rep-emea');
  const q630 = await newQuote('onw', 'NW 30 June', 100000, 38, 'last day');
  ok((await state()).quotes.find(q => q.id === q630.id).exceptionId !== '', 'the exception still applies on its last day');
  await setDay('2027-07-01');
  await as('u-rep-emea');
  const q71 = await newQuote('onw', 'NW 1 July', 100000, 38, 'too late');
  await go('#/quotes/' + q71.id);
  ok((await page.textContent('#q-approvals')).includes('Regional VP') && (await state()).quotes.find(q => q.id === q71.id).exceptionId === '', 'a quote priced after the expiry follows the normal rules');
  ok((await statusOf(qnw.id)) === 'Approved', 'a quote approved under the exception stays approved after it expires');
  await as('u-fin');
  await go('#/reports/exceptions');
  const exRow = await page.textContent('#exceptions');
  ok(exRow.includes('Expired') && exRow.includes('NW 38') && exRow.includes('NW 30 June') && !exRow.includes('NW 45') && !exRow.includes('NW 1 July') && exRow.includes('2027-05-10 to 2027-06-30'), 'Finance sees the exception list with expired status and the quotes that used it');
  await as('u-ops');
  await setDay('');

  console.log('T10: Public Sector closing process');
  await as('u-ops');
  await go('#/opps');
  await page.click('#main button[data-act=new][data-obj=opps]');
  await fill('name', 'Council portal'); await fill('accountId', 'a1'); await fill('stage', 'Discovery'); await fill('amount', '90000'); await fill('closeDate', '2027-09-01'); await fill('businessUnit', 'Public Sector');
  await submit();
  const ps = (await state()).opps.find(o => o.name === 'Council portal');
  await editOpp(ps.id, { stage: 'Proposal' });
  ok((await modalErr()).includes('legal review'), 'a Public Sector opportunity cannot move to Proposal without legal approval');
  await page.click('#mcancel');
  await editOpp('o3', { stage: 'Proposal' });
  ok((await state()).opps.find(o => o.id === 'o3').stage === 'Proposal', 'a commercial opportunity can move to Proposal without legal review');
  await as('u-rep-na'); await go('#/opps/' + ps.id);
  ok((await page.locator('button[data-act=legal]').count()) === 0, 'a rep cannot record a legal review');
  await as('u-legal'); await go('#/opps/' + ps.id);
  ok((await page.locator('button[data-act=edit]').count()) === 0, 'the legal reviewer sees the Public Sector opportunity read only');
  await page.click('button[data-act=legal]');
  await page.click('#lform button[type=submit]');
  ok((await page.textContent('#lerr')).includes('comment is required'), 'a legal review needs a comment');
  await page.fill('#lform [name=comment]', 'Tender terms reviewed, acceptable');
  await page.click('#lform button[type=submit]');
  ok((await page.textContent('#legal-status')).includes('Approved by Lena Hartmann'), 'the legal approval is recorded with who and when');
  await go('#/opps/o1');
  ok((await page.locator('#no-access').count()) === 1, 'the legal reviewer cannot see commercial opportunities');
  await as('u-ops');
  await editOpp(ps.id, { stage: 'Proposal' });
  ok((await state()).opps.find(o => o.id === ps.id).stage === 'Proposal', 'after legal approval the opportunity moves to Proposal');
  await editOpp(ps.id, { stage: 'Closed Won' });
  ok((await modalErr()).includes('contract award reference') && !(await modalErr()).includes('PO number'), 'Public Sector Closed Won asks for an award reference, not a PO number');
  await fill('awardReference', 'CAR-2027-0042'); await submit();
  ok((await modalErr()).includes('accepted quote'), 'the accepted quote is still required');
  await page.click('#mcancel');
  await page.evaluate(id => { const S = window.tidewater.state(); S.quotes.push({ id: 'qps', name: 'Council quote', oppId: id, listPrice: 90000, discount: 0, reason: '', ownerId: 'u-ops', status: 'Accepted', approvals: [], superseded: [], events: [], pricedAt: '2026-12-01' }); window.tidewater.save(); }, ps.id);
  await editOpp(ps.id, { stage: 'Closed Won', awardReference: 'CAR-2027-0042' });
  ok((await state()).opps.find(o => o.id === ps.id).stage === 'Closed Won', 'Public Sector opportunity closes won with an award reference and no PO number');
  // commercial still needs a PO
  await editOpp('o7', { stage: 'Closed Won' });
  ok((await modalErr()).includes('PO number'), 'a commercial opportunity still requires a PO number');
  await page.click('#mcancel');
  // switching business unit mid-flight
  await go('#/opps/o7');
  await editOpp('o7', { businessUnit: 'Public Sector' });
  ok((await state()).opps.find(o => o.id === 'o7').businessUnit === 'Public Sector', 'business unit can be changed to Public Sector');
  await go('#/opps/o7');
  ok((await page.textContent('#opp-history')).includes('Business unit') && (await page.textContent('#opp-history')).includes('Public Sector'), 'earlier history is still visible and the switch is recorded');
  await editOpp('o7', { stage: 'Closed Won', awardReference: 'CAR-1' });
  ok((await modalErr()).includes('legal review'), 'Public Sector rules apply from the switch (legal review needed)');
  await page.click('#mcancel');

  console.log('T11: Sales Territory and Booking Entity');
  await as('u-ops');
  await page.evaluate(() => {
    const S = window.tidewater.state();
    S.accounts.push({ id: 'ae11', name: 'Cross Border Ltd', territory: 'EMEA', city: 'Dublin' });
    S.opps.push({ id: 'cw1', name: 'Cross border won', accountId: 'ae11', stage: 'Closed Won', amount: 70000, closeDate: '2026-11-20', createdAt: '', probOverride: '', businessUnit: 'Commercial' });
    window.tidewater.save();
  });
  await go('#/opps/cw1');
  ok((await page.textContent('#opp-territory')) === 'EMEA' && (await page.textContent('#opp-booking')) === 'Not set', 'opportunity shows Sales Territory from the account and an empty Booking Entity');
  ok((await page.locator('button[data-act=booking]').count()) === 0, 'Sales Operations cannot edit the booking entity');
  await as('u-rep-emea'); await go('#/opps/cw1');
  ok((await page.locator('button[data-act=booking]').count()) === 0 && (await page.locator('#modal [name=bookingEntity]').count()) === 0, 'a rep cannot edit the booking entity');
  await page.click('#main button[data-act=edit]');
  ok((await page.locator('#modal [name=bookingEntity]').count()) === 0 && (await page.locator('#modal [name=salesTerritory]').count()) === 0, 'the opportunity form has neither field');
  await page.click('#mcancel');
  await as('u-fin'); await go('#/opps/cw1');
  await page.click('button[data-act=booking]');
  await page.selectOption('#bform [name=be]', 'United States');
  await page.click('#bform button[type=submit]');
  ok((await page.textContent('#opp-booking')) === 'United States' && (await page.textContent('#opp-territory')) === 'EMEA', 'Finance sets the Booking Entity and the Sales Territory is unchanged');
  ok((await page.textContent('#opp-history')).includes('Booking entity') && (await page.textContent('#opp-history')).includes('Fran Whitfield'), 'the booking entity change is in the history with who');
  await go('#/reports/commission');
  ok((await page.textContent('#grp-summary tr[data-group="EMEA"]')).includes('$70,000'), 'the commission report groups the deal under EMEA');
  await go('#/reports/revenue');
  ok((await page.textContent('#grp-summary tr[data-group="United States"]')).includes('$70,000') && (await page.locator('#grp-summary tr[data-group="EMEA"]').count()) === 0, 'the revenue report groups the same deal under United States');
  await as('u-ops');
  // moving the account changes the territory the deal reports under
  await go('#/accounts/ae11'); await page.click('button[data-act=edit][data-obj=accounts]'); await fill('territory', 'APAC'); await submit();
  await go('#/opps/cw1');
  ok((await page.textContent('#opp-territory')) === 'APAC', 'Sales Territory follows the account when it moves');
  // legacy data with the shared Region field
  const hist = (id, v, by, at) => ({ id: 'lh' + id + v, objType: 'opps', objId: id, at, by, field: 'region', old: '', new: v });
  const lp11 = await legacyPage(legacyState({
    accounts: [{ id: 'a1', name: 'Old Co', industry: 'Retail', city: 'Boston', phone: '', website: '', annualRevenue: 1 }],
    opps: [
      { id: 'r1', name: 'Finance country', accountId: 'a1', stage: 'Proposal', amount: 100, closeDate: '2027-01-01', region: 'Germany' },
      { id: 'r2', name: 'Ops territory', accountId: 'a1', stage: 'Proposal', amount: 200, closeDate: '2027-01-01', region: 'EMEA' },
      { id: 'r3', name: 'Finance wrote territory', accountId: 'a1', stage: 'Proposal', amount: 300, closeDate: '2027-01-01', region: 'EMEA' },
      { id: 'r4', name: 'Unknown value', accountId: 'a1', stage: 'Proposal', amount: 400, closeDate: '2027-01-01', region: 'Atlantis' },
      { id: 'r5', name: 'No history', accountId: 'a1', stage: 'Proposal', amount: 500, closeDate: '2027-01-01', region: 'UK' },
      { id: 'r6', name: 'No region', accountId: 'a1', stage: 'Proposal', amount: 600, closeDate: '2027-01-01' }
    ],
    history: [hist('r1', 'Germany', 'Fran Whitfield', '2026-10-01T10:00:00.000Z'), hist('r2', 'EMEA', 'Sam Ortega', '2026-10-02T10:00:00.000Z'), hist('r3', 'EMEA', 'Fran Whitfield', '2026-10-03T10:00:00.000Z'), hist('r4', 'Atlantis', 'Sam Ortega', '2026-10-04T10:00:00.000Z')]
  }));
  const ls11 = await lp11.evaluate(k => JSON.parse(localStorage.getItem(k)), KEY);
  const ro = id => ls11.opps.find(o => o.id === id);
  ok(ro('r1').bookingEntity === 'Germany' && !ro('r1').regionReview, 'a Region last set by Finance becomes the Booking Entity');
  ok(ro('r2').salesTerritory === 'EMEA' && !ro('r2').regionReview, 'a Region last set by Sales Ops becomes the Sales Territory');
  ok(ro('r1').legacyRegion === 'Germany' && ro('r2').legacyRegion === 'EMEA' && ls11.history.filter(h => h.field === 'region').length === 4, 'the original Region value and its history are kept');
  ok(['r3', 'r4', 'r5'].every(id => ro(id).regionReview && ro(id).regionReview.status === 'open') && !ro('r6').regionReview, 'values that cannot be assigned with confidence are flagged for review');
  await lp11.evaluate(() => { location.hash = '#/opps/r1'; });
  ok((await lp11.textContent('#opp-history')).includes('Region (retired)') && (await lp11.textContent('#opp-history')).includes('Fran Whitfield') && (await lp11.textContent('#opp-region')) === 'Germany', 'the opportunity page shows the old Region history and value');
  await lp11.evaluate(() => { location.hash = '#/reports/region-review'; });
  ok((await lp11.locator('#region-review tr[data-opp]').count()) === 3, 'the review list shows the three unclear opportunities');
  await lp11.selectOption('#who', 'u-fin');
  ok((await lp11.locator('#region-review tr[data-opp]').count()) === 3, 'Finance sees the review list too');
  await lp11.click('#region-review tr[data-opp="r5"] button[data-act=rr-booking]');
  ok((await lp11.locator('#region-review tr[data-opp]').count()) === 2, 'resolving an item removes it from the list');
  const ls11b = await lp11.evaluate(k => JSON.parse(localStorage.getItem(k)), KEY);
  ok(ls11b.opps.find(o => o.id === 'r5').bookingEntity === 'United Kingdom' && ls11b.opps.find(o => o.id === 'r5').regionReview.resolvedBy === 'Fran Whitfield', 'the resolution is recorded with who decided');
  await lp11.context().close();

  console.log('T12: quarter-end fast-track');
  await setDay('2027-06-15');
  await as('u-rep-na');
  const f1 = await newQuote('o1', 'Fast one 30', 200000, 30, 'quarter-end deal');
  const f2 = await newQuote('o1', 'Fast two 30', 100000, 30, 'another');
  ok(f1.status === 'Awaiting approval', 'a 30% quote awaits the manager and VP');
  await setDay('2027-06-28');
  await as('u-cro'); await go('#/quotes/' + f1.id);
  ok((await page.locator('button[data-act=decide]').count()) === 0, 'on an ordinary day the CRO has no approval action');
  const refused = await page.evaluate(id => window.tidewater.decide(id, 'Approved', 'x'), f1.id) + ' | ' + await page.evaluate(id => window.tidewater.fastApprove(id), f1.id);
  ok(refused.includes('cannot decide') && refused.includes('only available') && (await statusOf(f1.id)) === 'Awaiting approval' && (await state()).quotes.find(q => q.id === f1.id).approvals.length === 0, 'on an ordinary day the CRO cannot skip the manager and VP steps');
  await setDay('2027-06-29');
  await as('u-cro'); await go('#/quotes/' + f1.id);
  await page.click('button[data-act=decide]');
  await page.click('#dfast');
  ok((await statusOf(f1.id)) === 'Approved', 'on the second-to-last business day the CRO approves a 30% quote in one step');
  const ftTxt = await page.textContent('#q-fasttrack');
  ok(ftTxt.includes('Quarter-end fast-track') && ftTxt.includes('Chris Rowan') && /\d\d:\d\d UTC/.test(ftTxt), 'the quote says Quarter-end fast-track with the CRO name and time');
  await setDay('2027-06-30');
  await as('u-cro'); await go('#/quotes/' + f2.id);
  await page.click('button[data-act=decide]'); await page.click('#dfast');
  ok((await statusOf(f2.id)) === 'Approved', 'the last business day also works');
  await as('u-rep-na'); await go('#/quotes/' + f1.id);
  await page.click('button[data-act=edit]'); await fill('discount', 32); await submit();
  ok((await statusOf(f1.id)) === 'Awaiting approval' && !(await state()).quotes.find(q => q.id === f1.id).fastTrackId, 'editing a fast-tracked quote sends it back through the normal chain');
  await go('#/quotes/' + f1.id);
  ok((await page.locator('#q-fasttrack').count()) === 0, 'the fast-track label is removed with the approval');
  await setDay('2027-07-05');
  await as('u-fin'); await go('#/reports/fasttrack');
  ok((await page.textContent('#ft-pending')) === '2', 'Finance sees two fast-tracked quotes awaiting review');
  let ftRow = await page.textContent('.ft-table[data-quarter="Q2 2027"] tr:nth-of-type(2)');
  ok((await page.textContent('.ft-table[data-quarter="Q2 2027"]')).includes('2027-07-14') && (await page.textContent('.ft-table[data-quarter="Q2 2027"]')).includes('30%') && (await page.textContent('.ft-table[data-quarter="Q2 2027"]')).includes('$140,000'), 'each appears with a due date of 10 business days after quarter-end, its discount and amount');
  const ftId1 = (await state()).fastTracks[0].id, ftId2 = (await state()).fastTracks[1].id;
  await page.click(`tr[data-ft="${ftId1}"] button[data-act=ftreview]`);
  await page.selectOption('#fform [name=outcome]', 'Queried');
  await page.click('#fform button[type=submit]');
  ok((await page.textContent('#ferr2')).includes('comment is required'), 'a Queried outcome needs a comment');
  await page.fill('#fform [name=comment]', 'Why 30%?');
  await page.click('#fform button[type=submit]');
  await page.click(`tr[data-ft="${ftId2}"] button[data-act=ftreview]`);
  await page.click('#fform button[type=submit]');
  const ftAfter = (await state()).fastTracks;
  ok(ftAfter[0].status === 'Queried' && ftAfter[0].reviewBy === 'Fran Whitfield' && ftAfter[1].status === 'Accepted', 'Finance records Accepted or Queried with a comment');
  const rep12 = await page.textContent('.ft-table[data-quarter="Q2 2027"]');
  ok(rep12.includes('Queried') && rep12.includes('Why 30%?') && rep12.includes('Accepted') && rep12.includes('2027-06-29') && rep12.includes('2027-06-30'), 'the report shows discount, amount, CRO approval date and review outcome per quarter');
  await as('u-rep-na'); await go('#/reports/fasttrack');
  ok((await page.locator('#no-access').count()) === 1, 'reps cannot open the Finance review list');
  // window arithmetic
  const win = await page.evaluate(() => ['2026-12-29', '2026-12-30', '2026-12-31', '2029-06-27', '2029-06-28', '2029-06-29', '2029-06-30'].map(d => window.tidewater.inFastWindow(d)).join(','));
  ok(win === 'false,true,true,false,true,true,false', 'fast-track window is the last two business days (weekend quarter-end handled)');
  ok((await page.evaluate(() => window.tidewater.addBusinessDays('2026-12-31', 10))) === '2027-01-14', 'ten business days after 31 Dec 2026 is 14 Jan 2027');
  await setDay('');
  await as('u-ops');

  console.log('T13: enrichment feed does not overwrite rep corrections');
  const ENR = `email,first_name,last_name,title,phone,mobile
GRACE.LEE@acme.example,Grace,Lee,Director of Ops,+1 415 555 0199,
mira.solano@bramblewood.example,Mira,Solano,procurement lead,555-0102,
felix.ng@corvidfreight.example,Felix,Ng,IT Director,555-0188,
devon.okafor@larkvale.example,Devon,Okafor,CEO,,
nobody@nowhere.example,No,Body,Boss,,
`;
  const grace = (await state()).contacts.find(c => c.lastName === 'Lee');
  await as('u-rep-emea'); await go('#/contacts/' + grace.id);
  await page.click('button[data-act=edit]'); await fill('title', 'VP Ops'); await submit();
  ok((await state()).contacts.find(c => c.id === grace.id).title === 'VP Ops', 'rep sets the title by hand');
  const loadEnrich = async () => {
    await as('u-ops'); await go('#/contacts');
    await page.click('button[data-act=enrich]');
    await page.fill('#eform [name=text]', ENR);
    await page.click('#eform button[type=submit]');
    await page.waitForSelector('#enrich-rows');
  };
  await loadEnrich();
  s = await state();
  const g13 = s.contacts.find(c => c.id === grace.id);
  ok(g13.title === 'VP Ops', "the rep's title stays after the feed disagrees");
  ok(g13.phone === '+1 415 555 0199' && g13.source.phone.source === 'enrichment feed', 'a field nobody entered is filled from the feed');
  const cf = s.conflicts.find(c => c.contactId === grace.id && c.field === 'title');
  ok(cf && cf.status === 'open' && cf.storedValue === 'VP Ops' && cf.feedValue === 'Director of Ops', 'the disagreement is stored as open with both values');
  await go('#/conflicts');
  const crow = await page.textContent(`#conflicts tr[data-cf="${cf.id}"]`);
  ok(crow.includes('VP Ops') && crow.includes('manual, Ruth Adeyemi') && crow.includes('Director of Ops') && crow.includes('enrichment file pasted text'), 'the list shows both values and where each came from');
  ok((await state()).contacts.find(c => c.lastName === 'Solano').title === 'Procurement Lead', 'a row that agrees changes nothing');
  ok((await state()).contacts.find(c => c.lastName === 'Ng').phone === '555-0188', 'a row filling an empty field loads normally');
  await go('#/enrichment/' + (await state()).enrichRuns[0].id);
  const er = await page.textContent('#enrich-rows');
  ok(er.includes('unmatched') && er.includes('unchanged') && er.includes('conflict') && er.includes('loaded'), 'the file report shows what happened to each row');
  await go('#/conflicts');
  await page.click(`#conflicts tr[data-cf="${cf.id}"] button[data-act=cf-feed]`);
  s = await state();
  const cf2 = s.conflicts.find(c => c.id === cf.id);
  ok(s.contacts.find(c => c.id === grace.id).title === 'Director of Ops' && cf2.status === 'resolved' && cf2.resolvedBy === 'Sam Ortega' && cf2.resolvedAt && cf2.choice === 'feed', 'choosing the feed value updates the contact and records who and when');
  const dev = s.conflicts.find(c => c.field === 'title' && c.feedValue === 'CEO');
  await page.click(`#conflicts tr[data-cf="${dev.id}"] button[data-act=cf-keep]`);
  s = await state();
  ok(s.contacts.find(c => c.lastName === 'Okafor').title === 'Managing Partner' && s.conflicts.find(c => c.id === dev.id).choice === 'keep' && s.conflicts.find(c => c.id === dev.id).resolvedBy === 'Sam Ortega', 'keeping the current value is recorded too');
  await go('#/contacts/' + grace.id);
  ok((await page.textContent('#contact-history')).includes('Feed value chosen by Sam Ortega') && (await page.textContent('#provenance')).includes('decision'), 'the contact history shows the decision');
  const nConf = (await state()).conflicts.length;
  await loadEnrich();
  s = await state();
  ok(s.conflicts.length === nConf && s.conflicts.every(c => c.status === 'resolved'), 'loading the same file again raises no new conflicts');
  await as('u-ops');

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
