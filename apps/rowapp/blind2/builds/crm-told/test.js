// Playwright tests for Harbor CRM (index.html). Run: node test.js
const { chromium } = require('playwright');
const assert = require('assert');
const path = require('path');

const URL = 'file://' + path.join(__dirname, 'index.html');
const tests = [];
function test(name, fn) { tests.push({ name, fn }); }

async function nav(page, view, type) {
  await page.click(`[data-act="nav"][data-view="${view}"]` + (type ? `[data-type="${type}"]` : ''));
}
async function openRecord(page, type, text) {
  await nav(page, 'list', type);
  await page.locator('tr[data-role="row"]', { hasText: text }).first().click();
}
async function cell(page, field, index) {
  return (await page.locator(`tr[data-field="${field}"] td`).nth(index).innerText()).trim();
}
async function notice(page) {
  return (await page.locator('[data-role="notice"]').innerText()).trim();
}

test('seed data loads with held values and one conflict', async (page) => {
  await nav(page, 'list', 'Account');
  assert.strictEqual(await page.locator('tr[data-role="row"]').count(), 5);
  await nav(page, 'review');
  assert.strictEqual(await page.locator('[data-role="conflict"]').count(), 1);
  assert.strictEqual(await page.locator('[data-role="held"]').count(), 3);
});

test('conflict keeps the current value; the arriving value waits for a person', async (page) => {
  await openRecord(page, 'Account', 'Bluefern Logistics');
  assert.strictEqual(await cell(page, 'industry', 1), 'Software');
  const card = page.locator('[data-role="conflict"]');
  const text = await card.innerText();
  assert.ok(text.includes('Retail') && text.includes('automation: enrichment-bot'), 'conflict card shows both values');
  await card.locator('[data-choose="incoming"]').click();
  assert.strictEqual(await cell(page, 'industry', 1), 'Retail');
  const came = await cell(page, 'industry', 2);
  assert.ok(came.includes('person: Alex Morgan') && came.includes('via automation: enrichment-bot'), 'resolved value records who decided and the origin');
});

test('a later automation value that differs is held as a conflict, not stored', async (page) => {
  await nav(page, 'import');
  await page.selectOption('#feed-form [name="kind"]', 'automation');
  await page.fill('#feed-form [name="sourceName"]', 'enrichment-bot');
  await page.selectOption('#feed-form [name="type"]', 'Account');
  await page.fill('#feed-form [name="key"]', 'Pinecrest Dental Group');
  await page.fill('#feed-form [name="field"]', 'industry');
  await page.fill('#feed-form [name="value"]', 'Finance');
  await page.click('#feed-form button[type="submit"]');
  await nav(page, 'review');
  const row = page.locator('[data-role="conflict"]', { hasText: 'Pinecrest Dental Group' });
  assert.strictEqual(await row.count(), 1);
  await openRecord(page, 'Account', 'Pinecrest Dental Group');
  assert.strictEqual(await cell(page, 'industry', 1), 'Healthcare');
});

test('values outside a declared list are held with a reason and not stored', async (page) => {
  await openRecord(page, 'Opportunity', 'POS rollout');
  assert.strictEqual(await cell(page, 'stage', 1), 'not stored');
  assert.strictEqual(await cell(page, 'amount', 1), '64000');
  await nav(page, 'review');
  const held = page.locator('[data-role="held"]', { hasText: 'Closed-Won' });
  assert.ok((await held.innerText()).includes('not in the declared Stage list'));

  // Imported data goes through the same check.
  await nav(page, 'import');
  await page.selectOption('#import-form [name="type"]', 'Account');
  await page.fill('#import-form [name="csv"]', 'name,currency,industry\nKestrel Foods,JPY,Retail');
  await page.click('#import-form button[type="submit"]');
  await openRecord(page, 'Account', 'Kestrel Foods');
  assert.strictEqual(await cell(page, 'currency', 1), 'not stored');
  assert.strictEqual(await cell(page, 'industry', 1), 'Retail');
  await nav(page, 'review');
  assert.ok((await page.locator('[data-role="held"]', { hasText: 'JPY' }).innerText()).includes('not in the declared Currency code list'));
});

test('every value shows its source and when it was learned', async (page) => {
  await openRecord(page, 'Account', 'Pinecrest Dental Group');
  const from = await cell(page, 'industry', 2);
  assert.ok(from.includes('import: sample CRM export (2026-11)'), 'source shown: ' + from);
  const learned = await cell(page, 'industry', 3);
  assert.match(learned, /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/);
});

test('new records persist across reload with the person as source', async (page) => {
  await nav(page, 'list', 'Account');
  await page.click('[data-act="new"][data-type="Account"]');
  await page.fill('#new-form [name="name"]', 'Kestrel Foods');
  await page.selectOption('#new-form [name="industry"]', 'Retail');
  await page.fill('#new-form [name="city"]', 'Lisbon');
  await page.click('#new-form button[type="submit"]');
  assert.strictEqual(await cell(page, 'city', 1), 'Lisbon');
  assert.strictEqual(await cell(page, 'city', 2), 'person: Alex Morgan');
  await page.reload();
  await nav(page, 'list', 'Account');
  assert.strictEqual(await page.locator('tr[data-role="row"]', { hasText: 'Kestrel Foods' }).count(), 1);
});

test('time travel shows an earlier moment and blocks writes', async (page) => {
  await nav(page, 'list', 'Account');
  await page.click('[data-act="new"][data-type="Account"]');
  await page.fill('#new-form [name="name"]', 'Kestrel Foods');
  await page.fill('#new-form [name="city"]', 'Lisbon');
  await page.click('#new-form button[type="submit"]');

  await nav(page, 'history');
  const t0 = await page.locator('[data-role="event"]').first().getAttribute('data-at');

  await openRecord(page, 'Account', 'Kestrel Foods');
  await page.fill('#edit-form [name="city"]', 'Porto');
  await page.click('#edit-form button[type="submit"]');
  assert.strictEqual(await cell(page, 'city', 1), 'Porto');

  await nav(page, 'history');
  await page.click(`[data-role="event"][data-at="${t0}"] [data-act="asof"]`);
  assert.ok(await page.locator('[data-role="asof-banner"]').count() === 1, 'read-only banner shown');
  await nav(page, 'list', 'Account');
  await page.locator('tr[data-role="row"]', { hasText: 'Kestrel Foods' }).click();
  assert.strictEqual(await cell(page, 'city', 1), 'Lisbon');

  await page.fill('#edit-form [name="city"]', 'Faro');
  await page.click('#edit-form button[type="submit"]');
  assert.ok((await notice(page)).includes('Read-only'), 'writes are refused while viewing the past');
  assert.strictEqual(await cell(page, 'city', 1), 'Lisbon');

  await page.click('[data-act="asof-now"]');
  assert.strictEqual(await cell(page, 'city', 1), 'Porto');
});

test('a value changed after sign-off stays visible beside what was signed', async (page) => {
  await nav(page, 'list', 'Account');
  await page.click('[data-act="new"][data-type="Account"]');
  await page.fill('#new-form [name="name"]', 'Kestrel Foods');
  await page.fill('#new-form [name="city"]', 'Lisbon');
  await page.click('#new-form button[type="submit"]');

  await page.click('[data-act="signoff"]');
  await page.fill('#edit-form [name="city"]', 'Porto');
  await page.click('#edit-form button[type="submit"]');

  const row = page.locator('[data-role="signoff-row"][data-field="city"]');
  const text = await row.innerText();
  assert.ok(text.includes('Lisbon'), 'signed value still shown');
  assert.ok(text.includes('Porto'), 'current value shown');
  assert.ok(text.includes('changed after sign-off'), 'change flagged');
});

(async () => {
  const browser = await chromium.launch();
  let failed = 0;
  for (const t of tests) {
    const ctx = await browser.newContext();
    const page = await ctx.newPage();
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    try {
      await page.goto(URL);
      await t.fn(page);
      assert.deepStrictEqual(errors, [], 'page errors');
      console.log('PASS  ' + t.name);
    } catch (e) {
      failed++;
      console.log('FAIL  ' + t.name + '\n      ' + String(e.message).split('\n').slice(0, 3).join('\n      '));
    } finally {
      await ctx.close();
    }
  }
  await browser.close();
  console.log(`\n${tests.length - failed}/${tests.length} passed`);
  process.exitCode = failed ? 1 : 0;
})();
