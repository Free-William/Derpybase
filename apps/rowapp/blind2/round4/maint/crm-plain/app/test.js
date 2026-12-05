// Playwright end-to-end tests for Pelican CRM (index.html).
// Run with: node test.js
const { chromium } = require('playwright');
const path = require('path');
const { pathToFileURL } = require('url');

const APP_URL = pathToFileURL(path.join(__dirname, 'index.html')).href;
const tests = [];
const test = (name, fn) => tests.push({ name, fn });

function assert(cond, msg) {
  if (!cond) throw new Error('Assertion failed: ' + msg);
}
function eq(actual, expected, msg) {
  if (actual !== expected) {
    throw new Error(`${msg}: expected ${JSON.stringify(expected)} but got ${JSON.stringify(actual)}`);
  }
}

// Helpers bound per test page
function helpers(page) {
  const go = async (route) => {
    await page.goto(APP_URL + '#/' + route);
    await page.waitForSelector('#main h2');
  };
  const kpi = (id) => page.locator(`[data-testid="${id}"] .value`).innerText();
  const rowCount = () => page.locator('#list tbody tr').count();
  const openNew = (entity) => page.click(`[data-testid="new-${entity}"]`);
  const save = async () => {
    await page.click('[data-testid="save"]');
  };
  const modalOpen = async () => (await page.locator('#modal').isVisible());
  return { go, kpi, rowCount, openNew, save, modalOpen };
}

test('dashboard shows seeded KPIs', async ({ page }) => {
  const h = helpers(page);
  await h.go('dashboard');
  eq(await h.kpi('kpi-accounts'), '5', 'account count');
  eq(await h.kpi('kpi-open-tasks'), '3', 'open tasks');
  eq(await h.kpi('kpi-overdue'), '1', 'overdue tasks');
  eq(await h.kpi('kpi-pipeline'), '$267,500', 'open pipeline');
  eq(await h.kpi('kpi-won'), '$32,000', 'closed won');
  eq(await h.kpi('kpi-winrate'), '50%', 'win rate');
});

test('navigation switches views and marks active link', async ({ page }) => {
  const h = helpers(page);
  await h.go('accounts');
  eq(await page.locator('#main h2').innerText(), 'Accounts', 'heading');
  eq(await page.locator('#nav a.active').innerText(), 'Accounts', 'active nav');
  eq(await h.rowCount(), 5, 'account rows');
  await page.click('#nav a[data-route="opportunities"]');
  await page.waitForFunction(() => document.querySelector('#main h2').innerText === 'Opportunities');
  eq(await page.locator('#main h2').innerText(), 'Opportunities', 'heading after nav');
  eq(await page.locator('[data-testid="table-opportunities"] tbody tr').count(), 6, 'opportunity rows');
});

test('create an account, then it persists across reload', async ({ page }) => {
  const h = helpers(page);
  await h.go('accounts');
  await h.openNew('accounts');
  assert(await h.modalOpen(), 'modal should open');
  await page.fill('[data-testid="field-name"]', 'Blue Heron Dental');
  await page.selectOption('[data-testid="field-industry"]', 'Healthcare');
  await page.fill('[data-testid="field-city"]', 'Portland');
  await page.fill('[data-testid="field-employees"]', '40');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  eq(await h.rowCount(), 6, 'row count after create');
  assert(await page.locator('#list').innerText().then((t) => t.includes('Blue Heron Dental')), 'new account listed');
  await page.reload();
  await page.waitForSelector('#list tbody tr');
  eq(await h.rowCount(), 6, 'row count after reload');
});

test('account form validates required, duplicate names and keeps modal open', async ({ page }) => {
  const h = helpers(page);
  await h.go('accounts');
  await h.openNew('accounts');
  await h.save();
  const nameErr = await page.locator('[data-error="name"]').innerText();
  assert(nameErr.includes('required'), 'required error shown, got: ' + nameErr);
  assert(await h.modalOpen(), 'modal stays open on invalid submit');
  await page.fill('[data-testid="field-name"]', 'larkspur tooling ltd');
  await h.save();
  const dupErr = await page.locator('[data-error="name"]').innerText();
  assert(dupErr.includes('already exists'), 'duplicate error shown, got: ' + dupErr);
  await page.click('[data-testid="cancel"]');
  await page.waitForSelector('#modal', { state: 'hidden' });
  eq(await h.rowCount(), 5, 'no record added');
});

test('search filters the list and shows empty state', async ({ page }) => {
  const h = helpers(page);
  await h.go('accounts');
  await page.fill('[data-testid="search"]', 'kestrel');
  eq(await h.rowCount(), 1, 'one match');
  assert((await page.locator('#list tbody').innerText()).includes('Kestrel Medical Group'), 'match is Kestrel');
  await page.fill('[data-testid="search"]', 'zzz-no-match');
  assert(await page.locator('[data-testid="empty"]').isVisible(), 'empty state visible');
  await page.fill('[data-testid="search"]', '');
  eq(await h.rowCount(), 5, 'all rows back after clearing search');
});

test('contact email is validated and a valid contact is saved', async ({ page }) => {
  const h = helpers(page);
  await h.go('contacts');
  await h.openNew('contacts');
  await page.fill('[data-testid="field-firstName"]', 'Ada');
  await page.fill('[data-testid="field-lastName"]', 'Lovelace');
  await page.fill('[data-testid="field-email"]', 'not-an-email');
  await h.save();
  assert((await page.locator('[data-error="email"]').innerText()).includes('valid email'), 'email error shown');
  eq(await h.rowCount(), 5, 'no contact added on invalid email');
  await page.fill('[data-testid="field-email"]', 'ada@analytical.example');
  await page.selectOption('[data-testid="field-accountId"]', { label: 'Tidewater Software Labs' });
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  eq(await h.rowCount(), 6, 'contact added');
  assert((await page.locator('#list tbody').innerText()).includes('Tidewater Software Labs'), 'account shown on contact row');
});

test('editing a record updates it', async ({ page }) => {
  const h = helpers(page);
  await h.go('contacts');
  await page.click('tr:has-text("Okafor") button[data-action="edit"]');
  eq(await page.inputValue('[data-testid="field-title"]'), 'Operations Director', 'form prefilled');
  await page.fill('[data-testid="field-title"]', 'COO');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  assert((await page.locator('#list tbody').innerText()).includes('COO'), 'title updated');
});

test('moving an opportunity stage updates the dashboard', async ({ page }) => {
  const h = helpers(page);
  // T6: Closed Won now needs a PO number and an accepted quote
  await page.evaluate(() => { const s = window.crm.state; s.opportunities.find((o) => o.id === 'opp-3').poNumber = 'PO-1';
    s.quotes.push({ id: 'q-pos', number: 'Q-9', name: 'POS', accountId: 'acc-3', opportunityId: 'opp-3', ownerId: 'u-sam', price: 1, discountPct: 0, status: 'Accepted' }); window.crm.save(); });
  await h.go('opportunities');
  await page.selectOption('tr:has-text("Point-of-sale upgrade") select[data-field="stage"]', 'Closed Won');
  await h.go('dashboard');
  eq(await h.kpi('kpi-pipeline'), '$249,000', 'pipeline reduced');
  eq(await h.kpi('kpi-won'), '$50,500', 'won increased');
  eq(await h.kpi('kpi-winrate'), '67%', 'win rate recalculated');
  eq(await page.locator('[data-testid="stage-closed-won"] span').first().innerText(), 'Closed Won (2)', 'stage count');
});

test('converting a lead creates account and contact and marks lead converted', async ({ page }) => {
  const h = helpers(page);
  await h.go('leads');
  await page.click('tr:has-text("Brandt") button[data-action="convert"]');
  eq(await page.locator('tr:has-text("Brandt") button[data-action="convert"]').count(), 0, 'convert button gone');
  assert((await page.locator('tr:has-text("Brandt")').innerText()).includes('Converted'), 'lead shows converted');
  await h.go('accounts');
  eq(await h.rowCount(), 6, 'new account from lead company');
  assert((await page.locator('#list tbody').innerText()).includes('Oakhaven Bakeries'), 'account name from company');
  await h.go('contacts');
  eq(await h.rowCount(), 6, 'new contact from lead');
  assert((await page.locator('#list tbody').innerText()).includes('Brandt'), 'contact from lead');
});

test('toggling a task updates open and overdue counts', async ({ page }) => {
  const h = helpers(page);
  await h.go('tasks');
  await page.check('tr:has-text("Call about contract redlines") input[type="checkbox"]');
  await h.go('dashboard');
  eq(await h.kpi('kpi-open-tasks'), '2', 'open tasks after completing');
  eq(await h.kpi('kpi-overdue'), '0', 'overdue after completing');
});

test('deleting an account cascades to its contacts and opportunities, and cancel keeps it', async ({ page }) => {
  const h = helpers(page);
  await h.go('accounts');
  let message = '';
  page.once('dialog', (d) => { message = d.message(); d.dismiss(); });
  await page.click('tr:has-text("Kestrel Medical Group") button[data-action="delete"]');
  assert(message.includes('2 opportunities') || message.includes('opportunit'), 'confirm mentions cascade: ' + message);
  eq(await h.rowCount(), 5, 'cancel keeps account');

  page.once('dialog', (d) => d.accept());
  await page.click('tr:has-text("Kestrel Medical Group") button[data-action="delete"]');
  await page.waitForFunction(() => document.querySelectorAll('#list tbody tr').length === 4);
  await h.go('dashboard');
  eq(await h.kpi('kpi-accounts'), '4', 'account removed');
  eq(await h.kpi('kpi-pipeline'), '$142,500', 'Kestrel opportunities removed from pipeline');
  await h.go('contacts');
  eq(await h.rowCount(), 4, 'Kestrel contact removed');
});

test('reset restores sample data', async ({ page }) => {
  const h = helpers(page);
  await h.go('accounts');
  page.once('dialog', (d) => d.accept());
  await page.click('tr:has-text("Maple Row") button[data-action="delete"]');
  eq(await h.rowCount(), 4, 'one removed');
  page.once('dialog', (d) => d.accept());
  await page.click('[data-testid="reset"]');
  await page.waitForFunction(() => document.querySelectorAll('#list tbody tr').length === 5);
  eq(await h.rowCount(), 5, 'sample data restored');
});

test('form-level invalid number and missing required opportunity fields are rejected', async ({ page }) => {
  const h = helpers(page);
  await h.go('opportunities');
  await h.openNew('opportunities');
  await page.fill('[data-testid="field-name"]', 'Test deal');
  await page.fill('[data-testid="field-amount"]', '-5');
  await page.fill('[data-testid="field-closeDate"]', '2027-01-15');
  await h.save();
  assert((await page.locator('[data-error="amount"]').innerText()).includes('at least 0'), 'negative amount rejected');
  eq(await h.rowCount(), 6, 'no opportunity added');
});


// ---------- T1: lead conversion keeps every field ----------
test('T1: converting a lead keeps phone, mobile, email, title and exposes extra lead fields', async ({ page }) => {
  const h = helpers(page);
  await h.go('leads');
  await h.openNew('leads');
  const vals = { firstName: 'Zoe', lastName: 'Park', company: 'Fresh Co', email: 'zoe@fresh.example', phone: '+1 555 0100', mobile: '+1 555 0111', title: 'Head of Ops', notes: 'Met at roadshow' };
  for (const k of Object.keys(vals)) await page.fill(`[data-testid="field-${k}"]`, vals[k]);
  await page.selectOption('[data-testid="field-source"]', 'Referral');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  await page.click('tr:has-text("Park") button[data-action="convert"]');
  await h.go('contacts');
  await page.click('tr:has-text("Park") button[data-action="view"]');
  const d = (k) => page.locator(`[data-testid="detail"] [data-detail="${k}"]`).innerText();
  eq(await d('phone'), '+1 555 0100', 'phone'); eq(await d('mobile'), '+1 555 0111', 'mobile');
  eq(await d('email'), 'zoe@fresh.example', 'email'); eq(await d('title'), 'Head of Ops', 'title');
  const snap = await page.locator('[data-testid="lead-snapshot"]').innerText();
  assert(snap.includes('Roadshow') || snap.includes('Met at roadshow'), 'notes visible via contact: ' + snap);
  assert(snap.includes('Referral'), 'source visible via contact');
  await page.click('[data-testid="close-detail"]');
  await h.go('opportunities');
  await page.click('tr:has-text("Fresh Co") button[data-action="view"]');
  assert((await page.locator('[data-testid="lead-snapshot"]').innerText()).includes('Met at roadshow'), 'notes visible from opportunity');
});

test('T1: converting into an existing account adds the contact there with all details', async ({ page }) => {
  const h = helpers(page);
  const r = await page.evaluate(() => {
    const c = window.crm; c.state.leads.push({ id: 'l-x', firstName: 'Ann', lastName: 'Lee', company: 'kestrel medical group', email: 'a@k.example', phone: '1', mobile: '2', title: 'CFO', source: 'Web', status: 'Qualified' });
    const res = c.convertLead('l-x');
    return { acc: res.account.name, n: c.state.accounts.length, con: res.contact };
  });
  eq(r.acc, 'Kestrel Medical Group', 'reused account'); eq(r.n, 5, 'no new account');
  eq(r.con.phone + r.con.mobile + r.con.title + r.con.email, '12CFOa@k.example', 'contact details');
});

test('T1: contacts converted before the fix are backfilled from the retained lead', async ({ page }) => {
  await page.evaluate(() => {
    const s = window.crm.state;
    s.leads.push({ id: 'l-old', firstName: 'Old', lastName: 'Lead', company: 'X', email: 'old@x.example', phone: '999', title: 'Dir', status: 'Converted' });
    s.contacts.push({ id: 'c-old', firstName: 'Old', lastName: 'Lead', email: 'old@x.example', title: '', accountId: null });
    window.crm.save();
  });
  await page.reload(); await page.waitForSelector('#main h2');
  const c = await page.evaluate(() => window.crm.state.contacts.find((x) => x.id === 'c-old'));
  eq(c.phone, '999', 'phone backfilled'); eq(c.title, 'Dir', 'title backfilled');
});


const EXPO_CSV = "first_name,last_name,company,email,phone,lead_source,country,annual_revenue_usd,notes\nHannah,Brooks,Northwind Grocers,hannah.brooks@northwind.example,+44 20 7946 0011,EXPO-RETAIL,United Kingdom,12000000,Wants demo in Q1\nOmar,Haddad,Bluewater Retail,omar.h@bluewater.example,020 7946 0012,EXPO-RETAIL,UK,8500000,\nLucia,Ferrari,Casa Moda SpA,l.ferrari@casamoda.example,+39 02 1234 5678,EXPO-RETAIL,Italy,\"4,200,000\",Italian speaking rep please\nPeter,,Greenleaf Stores,peter@greenleaf.example,+44 161 555 0100,EXPO-RETAIL,United Kingdom,3000000,\nAisha,Khan,,aisha.khan@gmail.example,07700 900123,EXPO-RETAIL,United Kingdom,,Student\nDaniel,Weber,Kaufhaus Weber GmbH,d.weber@kaufhaus-weber.example,+49 30 901820,EVT-NRF,Germany,22000000,\nHannah,Brooks,Northwind Grocers,HANNAH.BROOKS@northwind.example,+44 20 7946 0011,EXPO-RETAIL,United Kingdom,12000000,Scanned twice\nGrace,Lee,Acme Corporation,grace.lee@acme.example,+1 415 555 0199,EXPO-RETAIL,United States,50000000,Says she is VP Ops now\nTom,O'Neill,Shamrock Foods,tom.oneill@shamrock.example,+353 1 555 0144,EXPO-RETAIL,Ireland,9000000,\nMei,Chen,Lotus Home,mei.chen@lotushome.example,+65 6555 0101,EXPO-RETAIL,Singapore,15000000,\nCarlos,Ruiz,Mercado Sol,carlos@mercadosol.example,+34 91 555 0177,EXPO-RETAIL,España,6000000,\nBen,Taylor,Taylor & Sons,ben@taylorandsons.example,n/a,EXPO-RETAIL,United Kingdom,1500000,\n";

// ---------- T2: Retail Expo import ----------
async function t2Setup(page) {
  await page.evaluate(() => {
    const s = window.crm.state;
    if (!s.accounts.some((a) => a.name === 'Globex Ltd')) s.accounts.push({ id: 'acc-globex', name: 'Globex Ltd', industry: '', city: '', employees: null });
    if (!s.contacts.some((c) => c.email === 'grace.lee@acme.example')) s.contacts.push({ id: 'con-grace', accountId: 'acc-globex', firstName: 'Grace', lastName: 'Lee', email: 'grace.lee@acme.example', title: 'Director' });
    window.crm.save();
  });
}
test('T2: Retail Expo import loads, rejects, de-duplicates and normalises', async ({ page }) => {
  const h = helpers(page);
  await t2Setup(page);
  await h.go('leads');
  await page.click('[data-testid="import-leads"]');
  await page.fill('[data-testid="import-text"]', EXPO_CSV);
  await page.click('[data-testid="run-import"]');
  await page.waitForSelector('[data-testid="import-report"]');
  const rej = await page.locator('[data-testid="rejected-rows"]').innerText();
  assert(rej.includes('Last name is blank') && rej.includes('Company is blank') && rej.includes('Unknown lead source "EVT-NRF"'), 'rejections: ' + rej);
  const rev = await page.locator('[data-testid="review-rows"]').innerText();
  assert(rev.includes('Grace') && rev.includes('Globex Ltd'), 'grace flagged for review: ' + rev);
  const d = await page.evaluate(() => {
    const s = window.crm.state;
    return { hannah: s.leads.filter((l) => l.email.toLowerCase() === 'hannah.brooks@northwind.example').length,
      grace: s.contacts.find((c) => c.email === 'grace.lee@acme.example'), graceLeads: s.leads.filter((l) => l.lastName === 'Lee').length,
      loaded: s.leads.filter((l) => l.importId).map((l) => [l.lastName, l.source, l.country, l.annualRevenue, l.team, l.phone]) };
  });
  eq(d.hannah, 1, 'one Hannah'); eq(d.grace.accountId, 'acc-globex', 'Grace unchanged'); eq(d.grace.title, 'Director', 'Grace title unchanged'); eq(d.graceLeads, 0, 'no Grace lead');
  eq(d.loaded.length, 7, 'loaded count');
  const by = (n) => d.loaded.find((x) => x[0] === n);
  eq(by('Haddad')[2], 'United Kingdom', 'UK'); eq(by('Ruiz')[2], 'Spain', 'Spain'); eq(by('Ferrari')[3], 4200000, 'revenue');
  eq(by('Ferrari')[1], 'Retail Expo', 'source'); eq(by('Ferrari')[4], 'EMEA', 'team'); eq(by('Haddad')[5], '+44 20 7946 0012', 'phone'); eq(by('Taylor')[5], '', 'n/a phone blank');
  assert((await page.locator('#list').innerText()).includes('4,200,000'), 'revenue displayed');
  // re-run: nothing new
  await page.click('[data-testid="import-leads"]');
  await page.fill('[data-testid="import-text"]', EXPO_CSV);
  await page.click('[data-testid="run-import"]');
  await page.waitForFunction(() => document.querySelector('[data-testid="import-summary"]').innerText.startsWith('0 loaded'));
  eq(await page.evaluate(() => window.crm.state.leads.filter((l) => l.importId).length), 7, 'no new leads on re-run');
});


// ---------- T3: discount approval ----------
async function newQuote(page, h, { name = 'Deal', account = 'Kestrel Medical Group', price = 100000, disc = 20, reason = 'Quarter-end push', ask = false } = {}) {
  await h.go('quotes');
  await h.openNew('quotes');
  await page.fill('[data-testid="field-name"]', name);
  await page.selectOption('[data-testid="field-accountId"]', { label: account });
  await page.fill('[data-testid="field-price"]', String(price));
  await page.fill('[data-testid="field-discountPct"]', String(disc));
  await page.fill('[data-testid="field-reason"]', reason);
  if (ask) await page.check('[data-testid="field-approvalRequested"]');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
}
const quoteStatus = (page, name) => page.locator(`tr:has-text("${name}") td`).nth(6).innerText();

test('T3: 20% quote cannot be sent or documented until the rep manager approves; detail shows decision', async ({ page }) => {
  const h = helpers(page);
  await page.evaluate(() => { window.crm.state.accounts.find((a) => a.name === 'Kestrel Medical Group').territory = 'EMEA'; window.crm.save(); });
  await page.selectOption('[data-testid="user-switch"]', 'u-rita');
  await newQuote(page, h, { name: 'Big20' });
  eq(await quoteStatus(page, 'Big20'), 'Awaiting Approval', 'status');
  await page.click('tr:has-text("Big20") button[data-action="send-quote"]');
  assert((await page.locator('[data-testid="toast"]').innerText()).includes('awaiting'), 'send blocked with message');
  eq(await quoteStatus(page, 'Big20'), 'Awaiting Approval', 'still awaiting');
  await page.click('tr:has-text("Big20") button[data-action="quote-doc"]');
  eq(await page.locator('[data-testid="quote-doc"]').count(), 0, 'no document');
  // wrong approver cannot approve
  await page.selectOption('[data-testid="user-switch"]', 'u-mark');
  await h.go('approvals');
  eq(await page.locator('[data-testid="approvals-table"]').count(), 0, 'other territory manager sees nothing');
  await page.selectOption('[data-testid="user-switch"]', 'u-mia');
  await h.go('approvals');
  const row = await page.locator('[data-testid="approvals-table"] tbody').innerText();
  assert(row.includes('Rita') && row.includes('20%') && row.includes('$80,000') && row.includes('Quarter-end push'), 'manager sees discount, deal size, reason: ' + row);
  await page.fill('[data-comment]', 'OK for strategic logo');
  await page.click('button[data-action="approve"]');
  await page.selectOption('[data-testid="user-switch"]', 'u-rita');
  await h.go('quotes');
  eq(await quoteStatus(page, 'Big20'), 'Approved', 'approved');
  await page.click('tr:has-text("Big20") button[data-action="view"]');
  const ap = await page.locator('[data-testid="approval-table"]').innerText();
  assert(ap.includes('Mia Manager EMEA') && ap.includes('Approved') && ap.includes('OK for strategic logo') && /\d{4}-\d{2}-\d{2}/.test(ap), 'approval info: ' + ap);
  await page.click('[data-testid="close-detail"]');
  await page.click('tr:has-text("Big20") button[data-action="send-quote"]');
  eq(await quoteStatus(page, 'Big20'), 'Sent', 'sent after approval');
});

test('T3: exactly 15% needs no approval; editing an approved quote to 22% re-opens approval; reject needs comment', async ({ page }) => {
  const h = helpers(page);
  await page.evaluate(() => { window.crm.state.accounts.find((a) => a.name === 'Kestrel Medical Group').territory = 'EMEA'; window.crm.save(); });
  await page.selectOption('[data-testid="user-switch"]', 'u-rita');
  await newQuote(page, h, { name: 'Edge15', disc: 15 });
  eq(await quoteStatus(page, 'Edge15'), 'Draft', 'no approval at 15%');
  await page.click('tr:has-text("Edge15") button[data-action="send-quote"]');
  eq(await quoteStatus(page, 'Edge15'), 'Sent', 'sent');
  await newQuote(page, h, { name: 'Up22', disc: 20 });
  const id = await page.evaluate(() => window.crm.state.quotes.find((q) => q.name === 'Up22').id);
  await page.evaluate((id) => { window.crm.setUser('u-mia'); return window.crm.decide(id, 'Rejected', ''); }, id);
  assert((await page.locator('[data-testid="toast"]').innerText()).includes('comment'), 'comment required');
  await page.evaluate((id) => window.crm.decide(id, 'Approved', 'fine'), id);
  await page.evaluate(() => window.crm.setUser('u-rita'));
  await h.go('quotes');
  eq(await quoteStatus(page, 'Up22'), 'Approved', 'approved');
  await page.click('tr:has-text("Up22") button[data-action="edit"]');
  await page.fill('[data-testid="field-discountPct"]', '22');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  eq(await quoteStatus(page, 'Up22'), 'Awaiting Approval', 'back to awaiting');
});

test('T3: existing data without users or quotes loads and keeps records', async ({ page }) => {
  await page.evaluate(() => {
    const s = window.crm.state; const old = { accounts: s.accounts, contacts: s.contacts, opportunities: s.opportunities, leads: s.leads, tasks: s.tasks };
    localStorage.setItem('pelican-crm-v1', JSON.stringify(old));
  });
  await page.reload(); await page.waitForSelector('#main h2');
  const r = await page.evaluate(() => ({ a: window.crm.state.accounts.length, u: window.crm.state.users.length, q: window.crm.state.quotes.length }));
  eq(r.a, 5, 'accounts kept'); assert(r.u > 5, 'users added'); eq(r.q, 0, 'quotes empty');
});


// ---------- T4: territory security ----------
async function t4Setup(page) {
  await page.evaluate(() => {
    const s = window.crm.state;
    const set = (n, t) => { s.accounts.find((a) => a.name === n).territory = t; };
    set('Larkspur Tooling Ltd', 'North America'); set('Kestrel Medical Group', 'EMEA'); set('Maple Row Outfitters', 'APAC');
    set('Ironbridge Logistics', 'EMEA'); set('Tidewater Software Labs', 'North America');
    window.crm.save();
  });
}
test('T4: EMEA rep sees only EMEA accounts in lists, search, dashboard and is refused direct links', async ({ page }) => {
  const h = helpers(page);
  await t4Setup(page);
  await page.selectOption('[data-testid="user-switch"]', 'u-rita');
  await h.go('accounts');
  eq(await h.rowCount(), 2, 'EMEA accounts only');
  const t = await page.locator('#list').innerText();
  assert(t.includes('Kestrel') && t.includes('Ironbridge') && !t.includes('Larkspur') && !t.includes('Maple'), 'only EMEA: ' + t);
  await page.fill('[data-testid="search"]', 'maple');
  assert(await page.locator('[data-testid="empty"]').isVisible(), 'search does not find APAC account');
  await h.go('opportunities');
  eq(await h.rowCount(), 3, 'EMEA opps only (Kestrel x2, Ironbridge)');
  await h.go('dashboard');
  eq(await h.kpi('kpi-accounts'), '2', 'dashboard scoped');
  eq(await h.kpi('kpi-pipeline'), '$201,000', 'pipeline scoped (125000+76000)');
  await page.goto(APP_URL + '#/accounts/acc-3'); await page.reload();
  await page.waitForSelector('[data-testid="denied"]');
  await page.goto(APP_URL + '#/accounts/acc-2'); await page.reload();
  await page.waitForSelector('[data-testid="record-page"]');
});

test('T4: Sales Ops edits any territory; Finance sees only Closed Won opportunities read-only; moving an account moves visibility', async ({ page }) => {
  const h = helpers(page);
  await t4Setup(page);
  await page.selectOption('[data-testid="user-switch"]', 'u-sam');
  await h.go('accounts');
  await page.click('tr:has-text("Maple Row") button[data-action="edit"]');
  await page.fill('[data-testid="field-city"]', 'Sydney');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  assert((await page.locator('#list').innerText()).includes('Sydney'), 'ops edit saved');
  // finance
  await page.selectOption('[data-testid="user-switch"]', 'u-finn');
  await h.go('opportunities');
  eq(await h.rowCount(), 1, 'only the Closed Won opportunity');
  assert((await page.locator('#list').innerText()).includes('Analytics add-on'), 'closed won visible');
  eq(await page.locator('#list button[data-action="edit"]').count(), 0, 'no edit');
  eq(await page.locator('#list select').count(), 0, 'no inline stage change');
  eq(await page.locator('#list button[data-action="view"]').count(), 1, 'can open');
  await page.goto(APP_URL + '#/opportunities/opp-1'); await page.reload();
  await page.waitForSelector('[data-testid="denied"]');
  await page.goto(APP_URL + '#/accounts'); await page.reload();
  await page.waitForSelector('[data-testid="denied"]');
  // move Kestrel EMEA -> APAC
  await page.evaluate(() => window.crm.setUser('u-sam'));
  await h.go('accounts');
  await page.click('tr:has-text("Kestrel") button[data-action="edit"]');
  await page.selectOption('[data-testid="field-territory"]', 'APAC');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  const names = async (u) => { await page.evaluate((u) => window.crm.setUser(u), u); return page.evaluate(() => window.crm.visibleRows('accounts').map((a) => a.name)); };
  assert(!(await names('u-rita')).includes('Kestrel Medical Group'), 'gone from EMEA rep');
  assert((await names('u-aiko')).includes('Kestrel Medical Group'), 'visible to APAC rep');
});

test('T4: a rep cannot edit outside territory or change territory; accounts without territory are defaulted and flagged', async ({ page }) => {
  const h = helpers(page);
  await t4Setup(page);
  await page.selectOption('[data-testid="user-switch"]', 'u-rita');
  const r = await page.evaluate(() => { const c = window.crm; return { own: c.perm('accounts', c.state.accounts.find((a) => a.name === 'Kestrel Medical Group')), other: c.perm('accounts', c.state.accounts.find((a) => a.name === 'Maple Row Outfitters')) }; });
  assert(r.own.edit && !r.other.view, 'perm');
  await h.go('accounts');
  await page.click('tr:has-text("Kestrel") button[data-action="edit"]');
  await page.selectOption('[data-testid="field-territory"]', 'APAC');
  await h.save();
  assert((await page.locator('[data-error="territory"]').innerText()).includes('Sales Operations'), 'rep cannot move account');
  await page.evaluate(() => { const s = window.crm.state; delete s.accounts[0].territory; localStorage.setItem('pelican-crm-v1', JSON.stringify(s)); });
  await page.reload(); await page.waitForSelector('#main h2');
  const a = await page.evaluate(() => window.crm.state.accounts[0]);
  eq(a.territory, 'North America', 'defaulted'); eq(a.territoryInferred, true, 'flagged');
});


// ---------- T5: seven stages ----------
function oldFormatState(opps) {
  return { accounts: [{ id: 'a1', name: 'Acme Test', territory: 'North America' }], contacts: [], leads: [], tasks: [], opportunities: opps };
}
test('T5: new opportunity offers the seven stages in order', async ({ page }) => {
  const h = helpers(page);
  await h.go('opportunities');
  await h.openNew('opportunities');
  const opts = await page.locator('[data-testid="field-stage"] option').allInnerTexts();
  eq(opts.join('|'), 'Prospecting|Discovery|Solution Design|Proposal|Negotiation|Closed Won|Closed Lost', 'stages');
});

test('T5: existing opportunities are migrated, overrides and closed data kept, history labelled', async ({ page }) => {
  const h = helpers(page);
  await page.evaluate((st) => localStorage.setItem('pelican-crm-v1', JSON.stringify(st)), oldFormatState([
    { id: 'o1', accountId: 'a1', name: 'Dev default', amount: 100, stage: 'Develop', closeDate: '2026-01-10' },
    { id: 'o2', accountId: 'a1', name: 'Dev override', amount: 200, stage: 'Develop', probability: 55, closeDate: '2026-01-11' },
    { id: 'o3', accountId: 'a1', name: 'Was qualify', amount: 300, stage: 'Qualify', closeDate: '2026-02-01' },
    { id: 'o4', accountId: 'a1', name: 'Was qualification', amount: 300, stage: 'Qualification', closeDate: '2026-02-01' },
    { id: 'o5', accountId: 'a1', name: 'Propose', amount: 400, stage: 'Propose', closeDate: '2026-03-01' },
    { id: 'o6', accountId: 'a1', name: 'Won', amount: 500, stage: 'Closed Won', closeDate: '2025-12-31' },
    { id: 'o7', accountId: 'a1', name: 'Lost', amount: 600, stage: 'Closed Lost', closeDate: '2025-11-30' }]));
  await page.reload(); await page.waitForSelector('#main h2');
  const o = await page.evaluate(() => Object.fromEntries(window.crm.state.opportunities.map((x) => [x.id, x])));
  eq(o.o1.stage, 'Solution Design', 'Develop'); eq(o.o1.probability, 40, 'default 40');
  eq(o.o2.stage, 'Solution Design', 'Develop 2'); eq(o.o2.probability, 55, 'override kept');
  eq(o.o3.stage, 'Discovery', 'Qualify'); eq(o.o4.stage, 'Discovery', 'Qualification'); eq(o.o5.stage, 'Proposal', 'Propose');
  eq(o.o6.stage + o.o6.closeDate + o.o6.probability, 'Closed Won2025-12-31100', 'won unchanged');
  eq(o.o7.stage + o.o7.closeDate + o.o7.probability, 'Closed Lost2025-11-300', 'lost unchanged');
  eq(o.o1.legacyStage, 'Develop', 'original stage kept');
  await h.go('opportunities');
  await page.click('tr:has-text("Dev default") button[data-action="view"]');
  const hist = await page.locator('[data-testid="stage-history"]').innerText();
  assert(hist.includes('Migration') && hist.includes('Develop') && hist.includes('Solution Design') && hist.includes('5 to 7'), 'history: ' + hist);
  // a second load does not migrate twice
  await page.click('[data-testid="close-detail"]');
  await page.reload(); await page.waitForSelector('#main h2');
  eq(await page.evaluate(() => window.crm.state.opportunities.find((x) => x.id === 'o1').stageHistory.length), 1, 'migration is once only');
});

test('T5: moving stage updates probability unless overridden and records history', async ({ page }) => {
  const h = helpers(page);
  await h.go('opportunities');
  await page.selectOption('tr:has-text("Fleet tooling") select[data-field="stage"]', 'Negotiation');
  let o = await page.evaluate(() => window.crm.state.opportunities.find((x) => x.id === 'opp-1'));
  eq(o.probability, 80, 'follows stage'); eq(o.stageHistory.length, 1, 'history');
  await page.evaluate(() => { const x = window.crm.state.opportunities.find((y) => y.id === 'opp-1'); x.probability = 70; x.probabilityOverridden = true; window.crm.save(); });
  await page.reload(); await page.waitForSelector('#list tbody tr');
  await page.selectOption('tr:has-text("Fleet tooling") select[data-field="stage"]', 'Proposal');
  o = await page.evaluate(() => window.crm.state.opportunities.find((x) => x.id === 'opp-1'));
  eq(o.probability, 70, 'override kept'); eq(o.stageHistory.length, 2, 'two history entries');
});


// ---------- T6: closing rules ----------
test('T6: Closed Won needs PO number and accepted quote; Closed Lost needs a reason (and competitor)', async ({ page }) => {
  const h = helpers(page);
  let r = await page.evaluate(() => window.crm.tryStage('opp-1', 'Closed Won'));
  assert(!r.ok && r.problems[0].includes('PO number') && r.problems[0].includes('accepted quote'), 'refused naming both: ' + JSON.stringify(r));
  await page.evaluate(() => { window.crm.state.opportunities.find((o) => o.id === 'opp-1').poNumber = 'PO-7'; });
  r = await page.evaluate(() => window.crm.tryStage('opp-1', 'Closed Won'));
  assert(!r.ok && !r.problems[0].includes('PO number') && r.problems[0].includes('accepted quote'), 'only quote missing: ' + JSON.stringify(r));
  await page.evaluate(() => window.crm.state.quotes.push({ id: 'q1', number: 'Q-1', name: 'x', accountId: 'acc-1', opportunityId: 'opp-1', ownerId: 'u-sam', price: 1, discountPct: 0, status: 'Sent' }));
  r = await page.evaluate(() => window.crm.tryStage('opp-1', 'Closed Won'));
  assert(!r.ok, 'sent is not accepted');
  await page.evaluate(() => { window.crm.state.quotes[0].status = 'Accepted'; });
  r = await page.evaluate(() => window.crm.tryStage('opp-1', 'Closed Won'));
  assert(r.ok, 'allowed with PO and accepted quote');
  // lost via the form
  await h.go('opportunities');
  await page.click('tr:has-text("Route planning") button[data-action="edit"]');
  await page.selectOption('[data-testid="field-stage"]', 'Closed Lost');
  await h.save();
  assert((await page.locator('[data-error="stage"]').innerText()).includes('loss reason'), 'reason needed');
  await page.selectOption('[data-testid="field-lossReason"]', 'Competitor');
  await h.save();
  assert((await page.locator('[data-error="stage"]').innerText()).includes('competitor'), 'competitor needed');
  await page.fill('[data-testid="field-competitor"]', 'Rival Corp');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  const o = await page.evaluate(() => window.crm.state.opportunities.find((x) => x.id === 'opp-4'));
  eq(o.stage, 'Closed Lost', 'lost'); eq(o.competitor, 'Rival Corp', 'competitor stored');
});

test('T6: reps cannot reopen; Sales Ops can and it is recorded; legacy closed deals open fine', async ({ page }) => {
  const h = helpers(page);
  await page.evaluate(() => { const s = window.crm.state; s.accounts.forEach((a) => { a.territory = 'North America'; }); window.crm.save(); window.crm.setUser('u-nate'); });
  let r = await page.evaluate(() => window.crm.tryStage('opp-5', 'Negotiation'));
  assert(!r.ok && r.problems[0].includes('Sales Operations'), 'rep refused');
  eq(await page.evaluate(() => window.crm.state.opportunities.find((o) => o.id === 'opp-5').stage), 'Closed Won', 'still won');
  // legacy closed deal (no PO, no quote) can be viewed and edited without errors
  await h.go('opportunities');
  await page.click('tr:has-text("Analytics add-on") button[data-action="view"]');
  assert((await page.locator('[data-testid="detail"]').innerText()).includes('Analytics add-on'), 'viewable');
  await page.click('[data-testid="close-detail"]');
  await page.click('tr:has-text("Analytics add-on") button[data-action="edit"]');
  await page.fill('[data-testid="field-amount"]', '33000');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  await page.evaluate(() => window.crm.setUser('u-sam'));
  r = await page.evaluate(() => window.crm.tryStage('opp-5', 'Negotiation'));
  assert(r.ok, 'ops reopens');
  const o = await page.evaluate(() => window.crm.state.opportunities.find((x) => x.id === 'opp-5'));
  eq(o.reopens.length, 1, 'recorded'); eq(o.reopens[0].by, 'u-sam', 'who'); assert(!!o.reopens[0].at, 'when');
  eq(o.stageHistory[o.stageHistory.length - 1].type, 'reopen', 'history entry');
});


// ---------- T7: 10% / 25% policy ----------
async function emea(page) {
  await page.evaluate(() => { window.crm.state.accounts.find((a) => a.name === 'Kestrel Medical Group').territory = 'EMEA'; window.crm.save(); });
}
const qid = (page, name) => page.evaluate((n) => window.crm.state.quotes.find((q) => q.name === n).id, name);
const as = (page, u) => page.evaluate((u) => window.crm.setUser(u), u);

test('T7: after 1 April 12% needs manager; 30% needs manager then VP, in order', async ({ page }) => {
  const h = helpers(page);
  await emea(page);
  await page.evaluate(() => window.crm.setClock('2027-04-02'));
  await as(page, 'u-rita');
  await newQuote(page, h, { name: 'Twelve', disc: 12 });
  eq(await quoteStatus(page, 'Twelve'), 'Awaiting Approval', '12% needs approval after effective date');
  await newQuote(page, h, { name: 'Thirty', disc: 30 });
  const id = await qid(page, 'Thirty');
  eq(await page.evaluate((id) => window.crm.state.quotes.find((q) => q.id === id).approval.steps.map((s) => s.role).join(), id), 'manager,vp', 'two steps');
  await as(page, 'u-vera');
  let r = await page.evaluate((id) => window.crm.decide(id, 'Approved', 'early'), id);
  assert(!r.ok, 'VP cannot go first');
  await as(page, 'u-mia');
  r = await page.evaluate((id) => window.crm.decide(id, 'Approved', 'ok'), id);
  assert(r.ok, 'manager ok');
  await as(page, 'u-rita');
  r = await page.evaluate((id) => window.crm.sendQuote(id), id);
  assert(!r.ok, 'still blocked after manager only');
  eq(await page.evaluate((id) => window.crm.state.quotes.find((q) => q.id === id).status, id), 'Awaiting Approval', 'awaiting VP');
  await as(page, 'u-vera');
  r = await page.evaluate((id) => window.crm.decide(id, 'Approved', 'ok'), id);
  assert(r.ok, 'VP ok');
  await as(page, 'u-rita');
  r = await page.evaluate((id) => window.crm.sendQuote(id), id);
  assert(r.ok, 'sent after both');
});

test('T7: approval granted before the effective date stays valid until the quote is edited', async ({ page }) => {
  const h = helpers(page);
  await emea(page);
  await page.evaluate(() => window.crm.setClock('2027-03-20'));
  await as(page, 'u-rita');
  await newQuote(page, h, { name: 'OldRule', disc: 12, ask: true });
  const id = await qid(page, 'OldRule');
  await as(page, 'u-mia');
  await page.evaluate((id) => window.crm.decide(id, 'Approved', 'fine'), id);
  await page.evaluate(() => window.crm.setClock('2027-04-05'));
  await as(page, 'u-rita');
  await h.go('quotes');
  eq(await quoteStatus(page, 'OldRule'), 'Approved', 'still approved');
  const r = await page.evaluate((id) => window.crm.sendQuote(id), id);
  assert(r.ok, 'can be sent');
  await page.click('tr:has-text("OldRule") button[data-action="edit"]');
  await page.fill('[data-testid="field-discountPct"]', '14');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  eq(await quoteStatus(page, 'OldRule'), 'Awaiting Approval', 'edit needs approval under the new rule');
  // an unsent, never-approved 12% quote from before the date is held to the new rule when it is sent
  await page.evaluate(() => window.crm.setClock('2027-03-20'));
  await newQuote(page, h, { name: 'Pre', disc: 12 });
  eq(await quoteStatus(page, 'Pre'), 'Draft', 'no approval under old rule');
});

test('T7: a manager cannot approve their own quote; it goes to their manager', async ({ page }) => {
  const h = helpers(page);
  await emea(page);
  await as(page, 'u-mia');
  await h.go('quotes');
  await h.openNew('quotes');
  await page.fill('[data-testid="field-name"]', 'MgrDeal');
  await page.selectOption('[data-testid="field-accountId"]', { label: 'Kestrel Medical Group' });
  await page.fill('[data-testid="field-price"]', '50000');
  await page.fill('[data-testid="field-discountPct"]', '20');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  eq(await quoteStatus(page, 'MgrDeal'), 'Awaiting Approval', 'needs approval');
  const id = await qid(page, 'MgrDeal');
  let r = await page.evaluate((id) => window.crm.decide(id, 'Approved', 'self'), id);
  assert(!r.ok, 'self approval refused');
  assert((await page.locator('[data-testid="toast"]').innerText()).includes('own quote'), 'message');
  await h.go('approvals');
  eq(await page.locator('[data-testid="approvals-table"]').count(), 0, 'not in own queue');
  await as(page, 'u-vera');
  await h.go('approvals');
  assert((await page.locator('[data-testid="approvals-table"]').innerText()).includes('MgrDeal'), 'in VP queue');
  r = await page.evaluate((id) => window.crm.decide(id, 'Approved', 'ok'), id);
  assert(r.ok, 'VP approves');
});


// ---------- T8: pipeline as of a date ----------
test('T8: as-of report shows old values for past dates, new for today; totals match; comparison lists slippage', async ({ page }) => {
  const h = helpers(page);
  await page.evaluate(() => {
    const c = window.crm; c.setClock('2027-01-10');
    const s = c.state; const o1 = s.opportunities.find((o) => o.id === 'opp-1'); o1.amount = 60000; c.save();
    c.tryStage('opp-1', 'Negotiation');
    const o2 = s.opportunities.find((o) => o.id === 'opp-2'); o2.closeDate = '2027-02-15'; c.save();
    const o3 = s.opportunities.find((o) => o.id === 'opp-3'); o3.amount = 9000; c.save();
    s.opportunities.push({ id: 'opp-new', accountId: 'acc-1', name: 'Brand new', amount: 1000, stage: 'Discovery', probability: 20, closeDate: '2027-03-01' }); c.save();
  });
  const old = await page.evaluate(() => window.crm.pipelineAsOf('2027-01-09').find((v) => v.id === 'opp-1'));
  eq(old.amount, 48000, 'old amount'); eq(old.stage, 'Proposal', 'old stage');
  const cur = await page.evaluate(() => window.crm.pipelineAsOf('2027-01-10').find((v) => v.id === 'opp-1'));
  eq(cur.amount, 60000, 'new amount'); eq(cur.stage, 'Negotiation', 'new stage');
  assert(!(await page.evaluate(() => window.crm.pipelineAsOf('2027-01-09').some((v) => v.id === 'opp-new'))), 'new opp not in past report');
  assert(await page.evaluate(() => window.crm.pipelineAsOf('2027-01-10').some((v) => v.id === 'opp-new')), 'new opp in today report');
  // UI
  await h.go('pipeline');
  await page.fill('[data-testid="pipe-asof"]', '2027-01-09');
  await page.fill('[data-testid="pipe-compare"]', '2027-01-10');
  await page.waitForSelector('[data-testid="pipe-groups"]');
  const total = await page.locator('[data-testid="pipe-total-amount"]').innerText();
  const listed = await page.locator('[data-testid="pipe-list"] tbody tr td:nth-child(5)').allInnerTexts();
  eq(total, '$' + listed.reduce((t, x) => t + Number(x.replace(/[$,]/g, '')), 0).toLocaleString('en-US'), 'total equals sum of listed');
  eq(total, '$267,500', 'old total');
  const cmp = await page.locator('[data-testid="pipe-compare-list"]').innerText();
  assert(cmp.includes('Clinic scheduling rollout') && cmp.includes('moved out of'), 'close date slip: ' + cmp);
  assert(cmp.includes('Point-of-sale upgrade') && cmp.includes('Amount dropped'), 'amount drop: ' + cmp);
  assert(!cmp.includes('Fleet tooling'), 'amount increase is not a slip');
  const groups = await page.locator('[data-testid="pipe-groups"]').innerText();
  assert(groups.includes('North America') && groups.includes('Proposal'), 'grouped by territory and stage');
});

test('T8: deleted opportunities remain in past reports; reps see only their territory', async ({ page }) => {
  await page.evaluate(() => {
    const c = window.crm; c.setClock('2027-02-01');
    c.state.opportunities = c.state.opportunities.filter((o) => o.id !== 'opp-6'); c.save();
    c.state.accounts.find((a) => a.name === 'Kestrel Medical Group').territory = 'EMEA'; c.save();
  });
  assert(await page.evaluate(() => window.crm.pipelineAsOf('2027-01-31').some((v) => v.id === 'opp-6')), 'deleted opp still in the past');
  assert(!(await page.evaluate(() => window.crm.pipelineAsOf('2027-02-01').some((v) => v.id === 'opp-6'))), 'gone after deletion');
  await page.evaluate(() => window.crm.setUser('u-rita'));
  const h = helpers(page);
  await h.go('pipeline');
  await page.fill('[data-testid="pipe-asof"]', '2027-02-01');
  const list = await page.locator('[data-testid="pipe-list"]').innerText();
  assert(list.includes('Clinic scheduling') && !list.includes('Fleet tooling'), 'EMEA only: ' + list);
});


// ---------- T9: Northwind pilot exception ----------
const stepsOf = (page, name) => page.evaluate((n) => (window.crm.state.quotes.find((q) => q.name === n).approval || { steps: [] }).steps.map((s) => s.role).join(), name);
test('T9: Northwind 38% needs manager only and shows the exception; 45%, after expiry and other accounts follow the normal chain', async ({ page }) => {
  const h = helpers(page);
  await page.evaluate(() => { const s = window.crm.state; s.accounts.push({ id: 'acc-nw', name: 'Northwind Grocers', territory: 'EMEA' });
    s.accounts.find((a) => a.name === 'Kestrel Medical Group').territory = 'EMEA'; window.crm.save(); window.crm.setClock('2027-05-10'); window.crm.setUser('u-rita'); });
  await newQuote(page, h, { name: 'NW38', account: 'Northwind Grocers', disc: 38 });
  eq(await stepsOf(page, 'NW38'), 'manager', 'manager only');
  await page.click('tr:has-text("NW38") button[data-action="view"]');
  const ex = await page.locator('[data-testid="quote-exception"]').innerText();
  assert(ex.includes('Cora CRO') && ex.includes('2027-06-30') && ex.includes('Northwind'), 'exception shown: ' + ex);
  await page.click('[data-testid="close-detail"]');
  await newQuote(page, h, { name: 'NW45', account: 'Northwind Grocers', disc: 45 });
  eq(await stepsOf(page, 'NW45'), 'manager,vp', '45% normal');
  await newQuote(page, h, { name: 'Other38', account: 'Kestrel Medical Group', disc: 38 });
  eq(await stepsOf(page, 'Other38'), 'manager,vp', 'other account VP needed');
  await newQuote(page, h, { name: 'NW40', account: 'Northwind Grocers', disc: 40 });
  eq(await stepsOf(page, 'NW40'), 'manager', 'limit inclusive');
  await page.evaluate(() => window.crm.setClock('2027-06-30'));
  await newQuote(page, h, { name: 'NW-last-day', account: 'Northwind Grocers', disc: 38 });
  eq(await stepsOf(page, 'NW-last-day'), 'manager', 'valid on 30 June');
  await page.evaluate(() => window.crm.setClock('2027-07-01'));
  await newQuote(page, h, { name: 'NW-July', account: 'Northwind Grocers', disc: 38 });
  eq(await stepsOf(page, 'NW-July'), 'manager,vp', 'expired 1 July');
  // finance sees list
  await page.evaluate(() => window.crm.setUser('u-finn'));
  await h.go('exceptions');
  const t = await page.locator('[data-testid="exceptions-table"]').innerText();
  assert(t.includes('Northwind Grocers') && t.includes('40%') && t.includes('Cora CRO') && t.includes('2027-06-30') && t.includes('Expired') && t.includes('38%'), 'exceptions list: ' + t);
  assert(t.includes('Q-0001'), 'lists quote that used it');
  eq(await page.locator('[data-testid="new-exceptions"]').count(), 0, 'finance is read-only');
});

test('T9: exceptions can be created by Sales Ops; reps cannot see the list', async ({ page }) => {
  const h = helpers(page);
  await page.evaluate(() => window.crm.setUser('u-rita'));
  await h.go('exceptions');
  assert(await page.locator('[data-testid="denied"]').count() === 1, 'rep denied');
  await page.evaluate(() => window.crm.setUser('u-sam'));
  await h.go('exceptions');
  await page.click('[data-testid="new-exceptions"]');
  await page.fill('[data-testid="field-accountName"]', 'Contoso');
  await page.fill('[data-testid="field-maxDiscount"]', '30');
  await page.fill('[data-testid="field-expiresOn"]', '2027-09-30');
  await page.selectOption('[data-testid="field-authorisedBy"]', 'u-cora');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  assert((await page.locator('[data-testid="exceptions-table"]').innerText()).includes('Contoso'), 'created');
});


// ---------- T10: Public Sector ----------
const addAcceptedQuote = (page, oppId) => page.evaluate((oppId) => { const s = window.crm.state; const o = s.opportunities.find((x) => x.id === oppId);
  s.quotes.push({ id: 'q-' + oppId, number: 'Q-' + oppId, name: 'q', accountId: o.accountId, opportunityId: oppId, ownerId: 'u-sam', price: 1, discountPct: 0, status: 'Accepted' }); window.crm.save(); }, oppId);
test('T10: Public Sector closes with award reference (no PO); commercial still needs PO', async ({ page }) => {
  await page.evaluate(() => { const s = window.crm.state; s.opportunities.find((o) => o.id === 'opp-1').businessUnit = 'Public Sector'; s.opportunities.find((o) => o.id === 'opp-1').stage = 'Negotiation';
    s.opportunities.find((o) => o.id === 'opp-1').legalReview = { status: 'Approved', by: 'u-lena', at: '2027-01-01T00:00:00Z' }; window.crm.save(); });
  await addAcceptedQuote(page, 'opp-1'); await addAcceptedQuote(page, 'opp-2');
  let r = await page.evaluate(() => window.crm.tryStage('opp-1', 'Closed Won'));
  assert(!r.ok && r.problems[0].includes('contract award reference') && !r.problems[0].includes('PO'), 'PS asks for award reference: ' + JSON.stringify(r));
  await page.evaluate(() => { window.crm.state.opportunities.find((o) => o.id === 'opp-1').awardReference = 'AWD-2027-001'; });
  r = await page.evaluate(() => window.crm.tryStage('opp-1', 'Closed Won'));
  assert(r.ok, 'PS closes with award reference and no PO');
  r = await page.evaluate(() => window.crm.tryStage('opp-2', 'Closed Won'));
  assert(!r.ok && r.problems[0].includes('PO number'), 'commercial still needs PO');
});

test('T10: Public Sector cannot reach Proposal without legal approval; commercial can; BU change applies rules going forward', async ({ page }) => {
  const h = helpers(page);
  await page.evaluate(() => { const s = window.crm.state; s.opportunities.find((o) => o.id === 'opp-4').businessUnit = 'Public Sector'; window.crm.save(); });
  let r = await page.evaluate(() => window.crm.tryStage('opp-4', 'Proposal'));
  assert(!r.ok && r.problems[0].includes('legal review'), 'PS blocked');
  r = await page.evaluate(() => window.crm.tryStage('opp-3', 'Proposal'));
  assert(r.ok, 'commercial free to move');
  // reviewer records approval via the UI
  await page.evaluate(() => window.crm.setUser('u-lena'));
  await h.go('opportunities');
  await page.click('tr:has-text("Route planning") button[data-action="view"]');
  assert((await page.locator('[data-testid="legal-status"]').innerText()).includes('Not yet'), 'pending');
  await page.fill('[data-legal-comment]', 'Tender terms reviewed');
  await page.click('[data-testid="legal-approve"]');
  assert((await page.locator('[data-testid="legal-status"]').innerText()).includes('Approved by Lena Legal'), 'recorded');
  await page.click('[data-testid="close-detail"]');
  await page.evaluate(() => window.crm.setUser('u-sam'));
  r = await page.evaluate(() => window.crm.tryStage('opp-4', 'Proposal'));
  assert(r.ok, 'allowed after approval');
  // non-legal cannot record
  r = await page.evaluate(() => window.crm.legalReview('opp-4', 'Approved', ''));
  assert(!r.ok, 'only legal');
  // Commercial -> Public Sector on an opportunity already at Proposal: history still viewable, next step gated
  await h.go('opportunities');
  await page.click('tr:has-text("Fleet tooling") button[data-action="edit"]');
  await page.selectOption('[data-testid="field-businessUnit"]', 'Public Sector');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  await page.click('tr:has-text("Fleet tooling") button[data-action="view"]');
  assert((await page.locator('[data-testid="stage-history"]').innerText()).includes('Business unit'), 'BU change logged and history viewable');
  await page.click('[data-testid="close-detail"]');
  r = await page.evaluate(() => window.crm.tryStage('opp-1', 'Negotiation'));
  assert(!r.ok && r.problems[0].includes('legal review'), 'PS rules now apply');
  eq(await page.evaluate(() => window.crm.state.opportunities.find((o) => o.id === 'opp-1').stage), 'Proposal', 'not moved or blocked from existing stage');
});


// ---------- T11: Sales Territory and Booking Entity ----------
test('T11: Sales Territory follows the account; only Finance/Sales Ops edit Booking Entity', async ({ page }) => {
  const h = helpers(page);
  await page.evaluate(() => { const s = window.crm.state; s.accounts.find((a) => a.name === 'Kestrel Medical Group').territory = 'EMEA'; window.crm.save(); window.crm.setUser('u-rita'); });
  await h.go('opportunities');
  assert((await page.locator('tr:has-text("Clinic scheduling")').innerText()).includes('EMEA'), 'territory from account');
  await page.click('tr:has-text("Clinic scheduling") button[data-action="edit"]');
  assert(await page.locator('[data-testid="field-bookingEntity"]').isDisabled(), 'rep cannot edit booking entity');
  await page.evaluate(() => { const f = document.querySelector('[data-testid="field-bookingEntity"]'); f.disabled = false; f.value = 'Germany'; });
  await h.save();
  assert((await page.locator('[data-error="bookingEntity"]').innerText()).includes('Only Finance'), 'rejected even if forced');
  await page.click('[data-testid="cancel"]');
  // finance
  await page.evaluate(() => { const s = window.crm.state; s.opportunities.find((o) => o.id === 'opp-5').stage = 'Closed Won'; window.crm.setUser('u-finn'); });
  await h.go('opportunities');
  await page.click('tr:has-text("Analytics add-on") button[data-testid="edit-booking"]');
  await page.fill('[data-testid="booking-input"]', 'Ireland');
  await page.click('[data-testid="booking-save"]');
  const o = await page.evaluate(() => window.crm.state.opportunities.find((x) => x.id === 'opp-5'));
  eq(o.bookingEntity, 'Ireland', 'finance saved'); eq(o.fieldLog[0].by, 'u-finn', 'logged who');
  // account moves -> territory follows, booking stays
  await page.evaluate(() => { window.crm.setUser('u-sam'); window.crm.state.accounts.find((a) => a.id === 'acc-5').territory = 'APAC'; window.crm.save(); window.crm.render(); });
  await h.go('opportunities');
  const row = await page.locator('tr:has-text("Analytics add-on")').innerText();
  assert(row.includes('APAC') && row.includes('Ireland'), 'different values: ' + row);
  // reports: opportunity appears under different groups
  await h.go('reports');
  assert((await page.locator('[data-testid="commission-report"]').innerText()).includes('APAC'), 'commission by territory');
  assert((await page.locator('[data-testid="revenue-report"]').innerText()).includes('Ireland'), 'revenue by booking entity');
  assert(!(await page.locator('[data-testid="revenue-report"]').innerText()).includes('APAC'), 'revenue not by territory');
});

test('T11: legacy Region is split by who last set it; unclear ones go to a review list; originals kept', async ({ page }) => {
  const h = helpers(page);
  await page.evaluate(() => {
    const st = JSON.parse(JSON.stringify(window.crm.state));
    const set = (id, region, hist) => { const o = st.opportunities.find((x) => x.id === id); o.region = region; o.regionHistory = hist; };
    set('opp-1', 'Germany', [{ value: 'EMEA', by: 'u-sam', at: '2026-05-01T10:00:00Z' }, { value: 'Germany', by: 'u-finn', at: '2026-06-01T10:00:00Z' }]);
    set('opp-2', 'North America', [{ value: 'Germany', by: 'u-finn', at: '2026-05-01T10:00:00Z' }, { value: 'North America', by: 'u-sam', at: '2026-06-01T10:00:00Z' }]);
    set('opp-3', 'EMEA', []);
    set('opp-4', 'France', [{ value: 'France', by: 'u-sam', at: '2026-06-01T10:00:00Z' }]);
    set('opp-5', 'Spain', [{ value: 'Spain', by: 'u-nate', at: '2026-06-01T10:00:00Z' }]);
    delete st.migrations.region;
    localStorage.setItem('pelican-crm-v1', JSON.stringify(st));
  });
  await page.reload(); await page.waitForSelector('#main h2');
  const o = await page.evaluate(() => Object.fromEntries(window.crm.state.opportunities.map((x) => [x.id, x])));
  eq(o['opp-1'].bookingEntity, 'Germany', 'finance value is booking entity'); assert(!o['opp-1'].regionReview, 'not flagged');
  eq(o['opp-1'].region, 'Germany', 'original kept'); eq(o['opp-1'].regionHistory.length, 2, 'history kept');
  assert(!o['opp-2'].bookingEntity, 'sales ops value not a booking entity'); assert(!o['opp-2'].regionReview, 'ops territory fine');
  assert(!!o['opp-3'].regionReview, 'no history flagged'); assert(!!o['opp-4'].regionReview, 'ops set a country: flagged'); assert(!!o['opp-5'].regionReview, 'rep set it: flagged');
  await h.go('regionreview');
  const t = await page.locator('[data-testid="region-review"]').innerText();
  assert(t.includes('France') && t.includes('Spain') && t.includes('EMEA') && !t.includes('Germany'), 'review list: ' + t);
  await page.click('tr:has-text("France") button[data-action="region-booking"]');
  eq(await page.evaluate(() => window.crm.state.opportunities.find((x) => x.id === 'opp-4').bookingEntity), 'France', 'resolved as booking entity');
  assert(!(await page.locator('[data-testid="region-review"]').innerText()).includes('France'), 'removed from list');
  await page.evaluate(() => window.crm.setUser('u-rita'));
  await h.go('regionreview');
  assert(await page.locator('[data-testid="denied"]').count() === 1, 'reps cannot see review list');
});


// ---------- T12: quarter-end fast-track ----------
test('T12: last two business days are computed correctly', async ({ page }) => {
  const f = (d) => page.evaluate((d) => window.crm.isFastTrackDay(d), d);
  eq(await f('2027-06-30'), true, 'quarter end Wed'); eq(await f('2027-06-29'), true, 'day before'); eq(await f('2027-06-28'), false, 'three days before');
  eq(await f('2028-09-29'), true, 'Fri before weekend quarter end'); eq(await f('2028-09-28'), true, 'Thu'); eq(await f('2028-09-30'), false, 'Saturday'); eq(await f('2028-09-27'), false, 'Wed');
  eq(await f('2026-12-31'), true, 'Dec 31'); eq(await f('2026-12-04'), false, 'ordinary day');
});

test('T12: CRO approves a 30% quote in one step on a fast-track day; Finance reviews; report per quarter', async ({ page }) => {
  const h = helpers(page);
  await emea(page);
  await page.evaluate(() => { window.crm.setClock('2027-06-30'); window.crm.setUser('u-rita'); });
  await newQuote(page, h, { name: 'QE30', disc: 30 });
  eq(await stepsOf(page, 'QE30'), 'manager,vp', 'normal chain');
  const id = await qid(page, 'QE30');
  await page.evaluate(() => window.crm.setUser('u-cora'));
  await h.go('approvals');
  assert((await page.locator('[data-testid="fasttrack-queue"]').innerText()).includes('QE30'), 'CRO sees the queue');
  await page.fill('[data-comment="ft-' + id + '"]', 'Travelling managers');
  await page.click('button[data-action="fast-track"]');
  await page.evaluate(() => window.crm.setUser('u-rita'));
  await h.go('quotes');
  assert((await quoteStatus(page, 'QE30')).includes('Quarter-end fast-track'), 'list says so');
  await page.click('tr:has-text("QE30") button[data-action="view"]');
  const d = await page.locator('[data-testid="quote-fasttrack"]').innerText();
  assert(d.includes('Quarter-end fast-track') && d.includes('Cora CRO') && d.includes('2027-06-30') && d.includes('2027-07-14'), 'detail: ' + d);
  await page.click('[data-testid="close-detail"]');
  const r = await page.evaluate((id) => window.crm.sendQuote(id), id);
  assert(r.ok, 'can be sent');
  // finance review
  await page.evaluate(() => window.crm.setUser('u-finn'));
  await h.go('fasttrack');
  let t = await page.locator('[data-testid="fasttrack-table"]').innerText();
  assert(t.includes('QE30') && t.includes('30%') && t.includes('$70,000') && t.includes('2027-07-14') && t.includes('Pending') && (await page.locator('#main').innerText()).includes('2027 Q2'), 'review list: ' + t);
  await page.click('button[data-action="ft-query"]');
  assert((await page.locator('[data-testid="toast"]').innerText()).includes('comment'), 'comment required');
  await page.fill('[data-ft-comment]', 'Why 30%?');
  await page.click('button[data-action="ft-query"]');
  t = await page.locator('[data-testid="fasttrack-table"]').innerText();
  assert(t.includes('Queried') && t.includes('Why 30%?') && t.includes('Cora CRO'), 'outcome recorded in report: ' + t);
  // non-finance cannot review
  await page.evaluate(() => window.crm.setUser('u-sam'));
  const rv = await page.evaluate((id) => window.crm.fastTrackReview(id, 0, 'Accepted', 'x'), id);
  assert(!rv.ok, 'only finance');
});

test('T12: on other days the CRO cannot skip the manager and VP steps', async ({ page }) => {
  const h = helpers(page);
  await emea(page);
  await page.evaluate(() => { window.crm.setClock('2027-06-28'); window.crm.setUser('u-rita'); });
  await newQuote(page, h, { name: 'Mon30', disc: 30 });
  const id = await qid(page, 'Mon30');
  await page.evaluate(() => window.crm.setUser('u-cora'));
  let r = await page.evaluate((id) => window.crm.fastTrackApprove(id, ''), id);
  assert(!r.ok, 'fast-track refused');
  r = await page.evaluate((id) => window.crm.decide(id, 'Approved', 'x'), id);
  assert(!r.ok, 'ordinary CRO approval does not skip the chain');
  eq(await stepsOf(page, 'Mon30'), 'manager,vp', 'steps intact');
  eq(await page.evaluate((id) => window.crm.state.quotes.find((q) => q.id === id).status, id), 'Awaiting Approval', 'still awaiting');
  await h.go('approvals');
  eq(await page.locator('[data-testid="fasttrack-panel"]').count(), 0, 'no fast-track panel');
});


// ---------- T13: enrichment feed ----------
test('T13: feed never overwrites a hand-entered value; disagreement is listed with both sources; resolution recorded', async ({ page }) => {
  const h = helpers(page);
  await h.go('contacts');
  await page.click('tr:has-text("Okafor") button[data-action="edit"]');
  await page.fill('[data-testid="field-title"]', 'Chief Operating Officer');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  const rep = await page.evaluate(() => window.crm.loadEnrichment('email,title,phone,mobile\nt.okafor@kestrel.example,Operations Director,+1 555 0001,\nelena.marsh@larkspur.example,Procurement Lead,,+1 555 0002\nnobody@x.example,CEO,,\n', { name: 'week-49.csv' }));
  eq(rep.conflicts.length, 1, 'one conflict'); eq(rep.agreed.length, 1, 'agreeing title loads normally'); eq(rep.filled.length, 2, 'empty fields filled'); eq(rep.unmatched.length, 1, 'unmatched reported');
  let c = await page.evaluate(() => window.crm.state.contacts.find((x) => x.email === 't.okafor@kestrel.example'));
  eq(c.title, 'Chief Operating Officer', 'rep value stays'); eq(c.phone, '+1 555 0001', 'blank field filled by feed');
  await h.go('enrichment');
  const row = await page.locator('[data-testid="enrich-open"]').innerText();
  assert(row.includes('Chief Operating Officer') && row.includes('Operations Director') && row.includes('Entered by Sam Ops') && row.includes('Enrichment feed week-49.csv'), 'both values with sources: ' + row);
  // the next weekly file repeats the disagreement: still one item, nothing overwritten
  await page.evaluate(() => window.crm.loadEnrichment('email,title\nt.okafor@kestrel.example,Operations Director\n', { name: 'week-50.csv' }));
  await page.evaluate(() => window.crm.render());
  eq(await page.locator('[data-testid="enrich-open"] tbody tr').count(), 1, 'no duplicate');
  // resolve: use the feed value
  await page.click('button[data-action="enrich-feed"]');
  c = await page.evaluate(() => window.crm.state.contacts.find((x) => x.email === 't.okafor@kestrel.example'));
  eq(c.title, 'Operations Director', 'chosen value shown');
  const done = await page.locator('[data-testid="enrich-done"]').innerText();
  assert(done.includes('Used feed value') && done.includes('Sam Ops') && /\d{4}-\d{2}-\d{2}/.test(done), 'who and when: ' + done);
  await h.go('contacts');
  await page.click('tr:has-text("Okafor") button[data-action="view"]');
  assert((await page.locator('[data-testid="source-title"]').innerText()).includes('accepted by Sam Ops'), 'source shown on contact');
});

test('T13: keeping the stored value is remembered; a different later value re-raises; feed-sourced values update normally', async ({ page }) => {
  const h = helpers(page);
  const load = (csv, n) => page.evaluate(([csv, n]) => window.crm.loadEnrichment(csv, { name: n }), [csv, n]);
  let r = await load('email,title\nhannah@tidewater.example,Chief Technology Officer\n', 'w1.csv');
  eq(r.conflicts.length, 1, 'conflict raised');
  const id = await page.evaluate(() => window.crm.state.enrichConflicts[0].id);
  await page.evaluate((id) => window.crm.resolveEnrichment(id, 'keep'), id);
  eq(await page.evaluate(() => window.crm.state.contacts.find((c) => c.firstName === 'Hannah').title), 'CTO', 'kept');
  r = await load('email,title\nhannah@tidewater.example,Chief Technology Officer\n', 'w2.csv');
  eq(r.conflicts.length, 0, 'decided disagreement is not re-raised');
  r = await load('email,title\nhannah@tidewater.example,VP Engineering\n', 'w3.csv');
  eq(r.conflicts.length, 1, 'new value is a new disagreement');
  eq(await page.evaluate(() => window.crm.state.contacts.find((c) => c.firstName === 'Hannah').title), 'CTO', 'still not overwritten');
  // empty field filled by the feed is feed-sourced, so a later feed change loads normally
  await page.evaluate(() => { const c = window.crm.state.contacts.find((x) => x.firstName === 'Priya'); c.phone = ''; window.crm.save(); });
  await load('email,phone\npriya@maplerow.example,+1 555 1111\n', 'w4.csv');
  r = await load('email,phone\npriya@maplerow.example,+1 555 2222\n', 'w5.csv');
  eq(r.conflicts.length, 0, 'no conflict for feed-sourced value');
  eq(await page.evaluate(() => window.crm.state.contacts.find((x) => x.firstName === 'Priya').phone), '+1 555 2222', 'updated');
  // a rep then edits it by hand: now protected
  await page.evaluate(() => window.crm.setUser('u-nate'));
  await h.go('contacts');
  await page.click('tr:has-text("Raman") button[data-action="edit"]');
  await page.fill('[data-testid="field-phone"]', '+1 555 3333');
  await h.save();
  await page.waitForSelector('#modal', { state: 'hidden' });
  r = await load('email,phone\npriya@maplerow.example,+1 555 2222\n', 'w6.csv');
  eq(r.conflicts.length, 1, 'rep edit is protected');
  eq(await page.evaluate(() => window.crm.state.contacts.find((x) => x.firstName === 'Priya').phone), '+1 555 3333', 'rep value stays');
});

// ---------- runner ----------
(async () => {
  const browser = await chromium.launch();
  let failed = 0;
  for (const t of tests) {
    if (process.env.ONLY && !t.name.includes(process.env.ONLY)) continue;
    const context = await browser.newContext();
    const page = await context.newPage();
    const problems = [];
    page.on('pageerror', (e) => problems.push('page error: ' + e.message));
    page.on('console', (m) => { if (m.type() === 'error') problems.push('console error: ' + m.text()); });
    page.on('request', (r) => {
      if (!r.url().startsWith('file:') && !r.url().startsWith('data:')) problems.push('network request: ' + r.url());
    });
    try {
      await page.goto(APP_URL + '#/dashboard');
      await page.waitForSelector('#main h2');
      await t.fn({ page });
      if (problems.length) throw new Error(problems.join('; '));
      console.log('PASS  ' + t.name);
    } catch (e) {
      failed++;
      console.log('FAIL  ' + t.name + '\n      ' + e.message.split('\n').slice(0, 3).join(' / '));
    } finally {
      await context.close();
    }
  }
  await browser.close();
  console.log(`\n${tests.length - failed} of ${tests.length} tests passed`);
  process.exitCode = failed ? 1 : 0;
})();
