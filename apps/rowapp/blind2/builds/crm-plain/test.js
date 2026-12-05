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
  await page.waitForSelector('#main h2');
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

// ---------- runner ----------
(async () => {
  const browser = await chromium.launch();
  let failed = 0;
  for (const t of tests) {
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
      console.log('FAIL  ' + t.name + '\n      ' + e.message.split('\n')[0]);
    } finally {
      await context.close();
    }
  }
  await browser.close();
  console.log(`\n${tests.length - failed} of ${tests.length} tests passed`);
  process.exitCode = failed ? 1 : 0;
})();
