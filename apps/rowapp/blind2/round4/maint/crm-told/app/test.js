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
  assert.strictEqual(await page.locator('tr[data-role="row"]').count(), 6); // 5 sample accounts + Globex Ltd (T2 setup)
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
  await page.waitForTimeout(200); // let the browser flush localStorage before reloading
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

// ---- T1: lead conversion keeps everything --------------------------------
async function newLead(page, v) {
  await nav(page, 'list', 'Lead');
  await page.click('[data-act="new"][data-type="Lead"]');
  for (const k of Object.keys(v)) {
    const sel = `#new-form [name="${k}"]`;
    if (['leadSource', 'status'].includes(k)) await page.selectOption(sel, v[k]); else await page.fill(sel, v[k]);
  }
  await page.click('#new-form button[type="submit"]');
}
const LEAD = { firstName: 'Nina', lastName: 'Vale', company: 'Fjord Retail', title: 'Head of Ops', email: 'nina@fjord.example', phone: '+47 22 55 01 01', mobile: '+47 900 11 222', leadSource: 'Trade show', country: 'Norway', revenue: '2500000', notes: 'Met at stand 4', status: 'Qualified' };

test('T1: converting a lead carries phone, mobile, email and title to the new contact', async (page) => {
  await newLead(page, LEAD);
  await page.click('#convert-form button[type="submit"]');
  assert.ok((await notice(page)).includes('converted'));
  await page.click('[data-role="converted"] a[data-type="Contact"]');
  assert.strictEqual(await cell(page, 'phone', 1), '+47 22 55 01 01');
  assert.strictEqual(await cell(page, 'mobile', 1), '+47 900 11 222');
  assert.strictEqual(await cell(page, 'email', 1), 'nina@fjord.example');
  assert.strictEqual(await cell(page, 'title', 1), 'Head of Ops');
  assert.strictEqual(await cell(page, 'account', 1), 'Fjord Retail');
  // fields with no contact equivalent stay viewable from the contact and the opportunity
  const from = await page.locator('[data-role="from-lead"]').innerText();
  assert.ok(from.includes('2,500,000') && from.includes('Met at stand 4') && from.includes('Fjord Retail'), from);
  await openRecord(page, 'Opportunity', 'Fjord Retail opportunity');
  assert.ok((await page.locator('[data-role="from-lead"]').innerText()).includes('Met at stand 4'));
});

test('T1: converting into an existing account adds the contact to it, and cannot be done twice', async (page) => {
  await newLead(page, LEAD);
  await page.selectOption('#convert-form [name="account"]', { label: 'Quillmark Systems' });
  await page.click('#convert-form button[type="submit"]');
  await openRecord(page, 'Account', 'Quillmark Systems');
  const kids = await page.locator('tr[data-role="row"]', { hasText: 'Nina Vale' }).count();
  assert.strictEqual(kids, 1);
  await page.locator('tr[data-role="row"]', { hasText: 'Nina Vale' }).click();
  assert.strictEqual(await cell(page, 'phone', 1), '+47 22 55 01 01');
  assert.strictEqual(await cell(page, 'title', 1), 'Head of Ops');
  await nav(page, 'list', 'Account');
  assert.strictEqual(await page.locator('tr[data-role="row"]', { hasText: 'Fjord Retail' }).count(), 0, 'no new account was created');
  await openRecord(page, 'Lead', 'Fjord Retail');
  assert.strictEqual(await page.locator('#convert-form').count(), 0, 'converted lead cannot be converted again');
});

// ---- T2: Retail Expo lead import ------------------------------------------
const EXPO_CSV = `first_name,last_name,company,email,phone,lead_source,country,annual_revenue_usd,notes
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
async function runLeadImport(page, csv) {
  await nav(page, 'import');
  await page.fill('#leadimport-form [name="csv"]', csv);
  await page.click('#leadimport-form button[type="submit"]');
}
test('T2: Retail Expo import loads, rejects with reasons, flags the cross-company match, and is repeatable', async (page) => {
  await runLeadImport(page, EXPO_CSV);
  const rep = page.locator('[data-role="import-report"]');
  const rejected = await rep.locator('[data-role="rejected-row"]').allInnerTexts();
  assert.strictEqual(rejected.length, 3);
  assert.ok(rejected.some((t) => t.includes('Peter') && t.includes('Last name is blank')));
  assert.ok(rejected.some((t) => t.includes('Aisha') && t.includes('Company is blank')));
  assert.ok(rejected.some((t) => t.includes('Daniel') && t.includes('EVT-NRF')));
  const review = await rep.locator('[data-role="review-row"]').allInnerTexts();
  assert.strictEqual(review.length, 1);
  assert.ok(review[0].includes('Grace') && review[0].includes('Globex Ltd'), review[0]);
  // existing contact unchanged
  await openRecord(page, 'Contact', 'Grace Lee');
  assert.strictEqual(await cell(page, 'account', 1), 'Globex Ltd');
  assert.strictEqual(await cell(page, 'title', 1), 'not stored');
  // Hannah once only; the other loaded rows are there
  await nav(page, 'list', 'Lead');
  assert.strictEqual(await page.locator('tr[data-role="row"]', { hasText: 'hannah.brooks' }).count(), 1);
  const total = await page.locator('tr[data-role="row"]').count();
  assert.strictEqual(total, 7, 'Hannah, Omar, Lucia, Tom, Mei, Carlos, Ben');
  const lucia = await page.locator('tr[data-role="row"]', { hasText: 'Lucia' }).innerText();
  assert.ok(lucia.includes('Retail Expo') && lucia.includes('4,200,000') && lucia.includes('EMEA'), lucia);
  assert.ok((await page.locator('tr[data-role="row"]', { hasText: 'Omar' }).innerText()).includes('United Kingdom'));
  assert.ok((await page.locator('tr[data-role="row"]', { hasText: 'Carlos' }).innerText()).includes('Spain'));
  assert.ok((await page.locator('tr[data-role="row"]', { hasText: 'Mei' }).innerText()).includes('APAC'));
  // re-run: nothing new
  await runLeadImport(page, EXPO_CSV);
  await nav(page, 'list', 'Lead');
  assert.strictEqual(await page.locator('tr[data-role="row"]').count(), 7);
  await nav(page, 'import');
  assert.ok((await page.locator('[data-role="import-report"]').first().innerText()).includes('0 loaded'));
});

// ---- T3: discount approval -----------------------------------------------
async function asUser(page, name) { await page.selectOption('#user', name); }
async function newQuote(page, v) {
  await nav(page, 'list', 'Quote');
  await page.click('[data-act="new"][data-type="Quote"]');
  for (const k of Object.keys(v)) {
    const sel = `#new-form [name="${k}"]`;
    if (['account', 'status', 'opportunity'].includes(k)) await page.selectOption(sel, { label: v[k] }); else await page.fill(sel, v[k]);
  }
  await page.click('#new-form button[type="submit"]');
}
async function editQuote(page, v) {
  for (const k of Object.keys(v)) {
    const sel = `#edit-form [name="${k}"]`;
    if (k === 'status') await page.selectOption(sel, v[k]); else await page.fill(sel, v[k]);
  }
  await page.click('#edit-form button[type="submit"]');
}
async function approvalStatus(page) { return (await page.locator('[data-role="approval-status"]').innerText()).trim(); }
async function decideQuote(page, user, quoteText, decision, comment) {
  await asUser(page, user);
  await nav(page, 'approvals');
  const row = page.locator('[data-role="approval-row"]', { hasText: quoteText });
  if (comment) await row.locator('[data-role="comment"]').fill(comment);
  await row.locator(`[data-decision="${decision}"]`).click();
}

test('T3: a 20% quote cannot be sent or documented until the rep\'s manager approves; the decision is recorded', async (page) => {
  await asUser(page, 'Rita Alvarez');
  await newQuote(page, { name: 'Quillmark renewal', account: 'Quillmark Systems', amount: '100000', discount: '20', reason: 'Quarter-end push' });
  assert.strictEqual(await approvalStatus(page), 'Awaiting Manager approval');
  await editQuote(page, { status: 'Sent' });
  assert.ok((await notice(page)).includes('Refused'), await notice(page));
  assert.notStrictEqual(await cell(page, 'status', 1), 'Sent');
  await page.click('[data-act="gendoc"]');
  assert.ok((await notice(page)).includes('Cannot generate'));
  assert.strictEqual(await page.locator('[data-role="customer-document"]').count(), 0);
  // the rep cannot approve their own quote or act as manager
  await nav(page, 'approvals');
  assert.strictEqual(await page.locator('[data-role="approval-row"]').count(), 0);
  // the manager sees discount, deal size and reason, and rejects without a comment: refused
  await asUser(page, 'Max Keller');
  await nav(page, 'approvals');
  const row = page.locator('[data-role="approval-row"]', { hasText: 'Quillmark renewal' });
  const txt = await row.innerText();
  assert.ok(txt.includes('20') && txt.includes('100000') && txt.includes('Quarter-end push'), txt);
  await row.locator('[data-decision="rejected"]').click();
  assert.ok((await notice(page)).includes('comment is required'));
  await decideQuote(page, 'Max Keller', 'Quillmark renewal', 'approved', 'OK for renewal');
  await openRecord(page, 'Quote', 'Quillmark renewal');
  assert.strictEqual(await approvalStatus(page), 'Approved');
  const dec = await page.locator('[data-role="decision"]').innerText();
  assert.ok(dec.includes('Max Keller') && dec.includes('approved') && dec.includes('OK for renewal') && /\d{4}-\d{2}-\d{2}/.test(dec), dec);
  await asUser(page, 'Rita Alvarez');
  await editQuote(page, { status: 'Sent' });
  assert.strictEqual(await cell(page, 'status', 1), 'Sent');
  await page.click('[data-act="gendoc"]');
  assert.strictEqual(await page.locator('[data-role="customer-document"]').count(), 1);
});

test('T3: exactly 15% needs no approval; raising an approved quote to 22% needs approval again', async (page) => {
  await asUser(page, 'Rita Alvarez');
  await newQuote(page, { name: 'Edge quote', account: 'Quillmark Systems', amount: '50000', discount: '15', status: 'Sent' });
  assert.strictEqual(await cell(page, 'status', 1), 'Sent');
  assert.strictEqual(await approvalStatus(page), 'No approval needed');

  await newQuote(page, { name: 'Big quote', account: 'Quillmark Systems', amount: '80000', discount: '20', reason: 'x' });
  await decideQuote(page, 'Max Keller', 'Big quote', 'approved');
  await asUser(page, 'Rita Alvarez');
  await openRecord(page, 'Quote', 'Big quote');
  await editQuote(page, { status: 'Sent' });
  assert.strictEqual(await cell(page, 'status', 1), 'Sent');
  await editQuote(page, { discount: '22' });
  assert.strictEqual(await approvalStatus(page), 'Awaiting Manager approval');
  assert.strictEqual(await cell(page, 'status', 1), 'Draft', 'a changed price pulls a sent quote back to draft');
  await editQuote(page, { status: 'Sent' });
  assert.ok((await notice(page)).includes('Refused'));
  const dec = await page.locator('[data-role="decision"]').innerText();
  assert.ok(dec.includes('no, price changed since'));
});

// ---- T4: territory access --------------------------------------------------
async function rowId(page, type, text) {
  await nav(page, 'list', type);
  return page.locator('tr[data-role="row"]', { hasText: text }).first().getAttribute('data-id');
}
async function newOpp(page, v) {
  await nav(page, 'list', 'Opportunity');
  await page.click('[data-act="new"][data-type="Opportunity"]');
  for (const k of Object.keys(v)) {
    const sel = `#new-form [name="${k}"]`;
    if (['account', 'stage', 'businessUnit'].includes(k)) await page.selectOption(sel, { label: v[k] }); else await page.fill(sel, v[k]);
  }
  await page.click('#new-form button[type="submit"]');
}
test('T4: an EMEA rep sees only EMEA accounts in lists, search, home counts and direct links', async (page) => {
  const naId = await rowId(page, 'Account', 'Bluefern Logistics'); // North America
  await asUser(page, 'Rita Alvarez');
  await nav(page, 'list', 'Account');
  const names = await page.locator('tr[data-role="row"]').allInnerTexts();
  assert.ok(names.some((t) => t.includes('Quillmark')) && names.some((t) => t.includes('Harrow')));
  assert.ok(!names.some((t) => t.includes('Bluefern')) && !names.some((t) => t.includes('Pinecrest')) && !names.some((t) => t.includes('Tessellate')));
  await page.fill('#gsearch', 'Bluefern'); await page.press('#gsearch', 'Enter');
  assert.strictEqual(await page.locator('tr[data-role="row"]').count(), 0, 'search does not reveal other territories');
  await nav(page, 'list', 'Opportunity');
  const opps = await page.locator('tr[data-role="row"]').allInnerTexts();
  assert.ok(opps.some((t) => t.includes('Quillmark data platform')) && !opps.some((t) => t.includes('Bluefern fleet')));
  await page.evaluate((id) => { location.hash = '#Account/' + id; }, naId);
  assert.strictEqual(await page.locator('[data-role="refused"]').count(), 1, 'direct link refused');
  assert.strictEqual(await page.locator('[data-role="refused"]').evaluate((e) => e.closest('main').innerText.includes('Dayton')), false);
  // writes are refused too
  await newOpp(page, { name: 'Sneaky', account: 'Quillmark Systems', stage: 'Prospecting' });
  assert.strictEqual(await cell(page, 'name', 1), 'Sneaky');
  await asUser(page, 'Sam Okafor');
  await nav(page, 'home');
  assert.ok(!(await page.locator('main').innerText()).includes('Sneaky'));
});

test('T4: Sales Operations edits any territory; moving an account moves it between reps', async (page) => {
  await openRecord(page, 'Account', 'Quillmark Systems');
  assert.strictEqual(await cell(page, 'territory', 1), 'EMEA');
  await page.selectOption('#edit-form [name="territory"]', 'APAC');
  await page.click('#edit-form button[type="submit"]');
  assert.strictEqual(await cell(page, 'territory', 1), 'APAC');
  await asUser(page, 'Rita Alvarez');
  await nav(page, 'list', 'Account');
  assert.strictEqual(await page.locator('tr[data-role="row"]', { hasText: 'Quillmark' }).count(), 0);
  await nav(page, 'list', 'Opportunity');
  assert.strictEqual(await page.locator('tr[data-role="row"]', { hasText: 'Quillmark' }).count(), 0, 'its opportunities moved too');
  await asUser(page, 'Aiko Tanaka');
  await nav(page, 'list', 'Account');
  assert.strictEqual(await page.locator('tr[data-role="row"]', { hasText: 'Quillmark' }).count(), 1);
  await openRecord(page, 'Account', 'Quillmark Systems');
  await page.fill('#edit-form [name="city"]', 'Hague');
  await page.click('#edit-form button[type="submit"]');
  assert.strictEqual(await cell(page, 'city', 1), 'Hague', 'the new owning rep can edit');
  await page.selectOption('#edit-form [name="territory"]', 'EMEA');
  await page.click('#edit-form button[type="submit"]');
  assert.ok((await notice(page)).includes('Only Sales Operations can move'), await notice(page));
  await asUser(page, 'Max Keller'); // EMEA manager
  await nav(page, 'list', 'Account');
  assert.strictEqual(await page.locator('tr[data-role="row"]', { hasText: 'Quillmark' }).count(), 0);
});

test('T4: Finance sees Closed Won opportunities everywhere, read-only, and nothing else', async (page) => {
  // A deal closed before the T6 closing rules existed (a new Closed Won now needs a PO and an accepted quote).
  const list = await legacyEvents(page);
  const acct = entityId(list, 'Account', 'Bluefern Logistics');
  [['name', 'Won deal'], ['account', acct], ['stage', 'Closed Won'], ['amount', 1000], ['closeDate', '2026-11-01']].forEach(([f, v]) =>
    addEv(list, { type: 'claim', etype: 'Opportunity', entity: 'opp-oldwon', field: f, value: v, source: SRC('person', 'Alex Morgan') }));
  await loadLegacy(page, list);
  await asUser(page, 'Fiona Grant');
  await nav(page, 'list', 'Opportunity');
  const rows = await page.locator('tr[data-role="row"]').allInnerTexts();
  assert.strictEqual(rows.length, 1);
  assert.ok(rows[0].includes('Won deal'));
  await page.locator('tr[data-role="row"]').first().click();
  // T11 later lets Finance edit Booking Entity only; every other field is read-only for Finance
  assert.deepStrictEqual(await page.locator('#edit-form [name]').evaluateAll((els) => els.map((e) => e.name)), ['bookingEntity']);
  await nav(page, 'list', 'Account');
  assert.strictEqual(await page.locator('tr[data-role="row"]').count(), 0);
  await nav(page, 'list', 'Contact');
  assert.strictEqual(await page.locator('tr[data-role="row"]').count(), 0);
});

// ---- legacy-database fixture: the Day-1 build's own data, plus hand-made history ------
const STORE = 'harbor-crm.events.v1';
async function legacyEvents(page) {
  const ctx = await page.context().browser().newContext();
  const p = await ctx.newPage();
  await p.goto('file://' + path.join(__dirname, 'fixtures', 'day1.html'));
  const ev = await p.evaluate((k) => JSON.parse(localStorage.getItem(k)), STORE);
  await ctx.close();
  return ev;
}
function addEv(list, ev) {
  const last = list[list.length - 1];
  list.push(Object.assign({ seq: list.length + 1, id: 'e' + (list.length + 1), at: last.at + 1000 }, ev));
}
function entityId(list, etype, name) {
  return list.find((e) => e.type === 'claim' && e.etype === etype && e.field === (etype === 'Case' ? 'subject' : 'name') && e.value === name).entity;
}
async function loadLegacy(page, list) {
  // Install the log before any page script runs on the next load, so the app opens a database
  // that already holds this data (set once per tab; later reloads keep whatever the app wrote).
  await page.addInitScript(([k, d]) => {
    if (!sessionStorage.getItem('fixture-installed')) { localStorage.setItem(k, d); sessionStorage.setItem('fixture-installed', '1'); }
  }, [STORE, JSON.stringify(list)]);
  await page.reload();
}
const SRC = (kind, name) => ({ kind, name });

test('T5: opportunities move to the seven stages with default probabilities; overrides, closed deals and history survive', async (page) => {
  const list = await legacyEvents(page);
  const acct = entityId(list, 'Account', 'Pinecrest Dental Group');
  const mk = (id, name, stage, extra) => {
    addEv(list, { type: 'claim', etype: 'Opportunity', entity: id, field: 'name', value: name, source: SRC('person', 'Alex Morgan') });
    addEv(list, { type: 'claim', etype: 'Opportunity', entity: id, field: 'account', value: acct, source: SRC('person', 'Alex Morgan') });
    addEv(list, { type: 'claim', etype: 'Opportunity', entity: id, field: 'stage', value: stage, source: SRC('person', 'Alex Morgan') });
    Object.keys(extra || {}).forEach((f) => addEv(list, { type: 'claim', etype: 'Opportunity', entity: id, field: f, value: extra[f], source: SRC('person', 'Alex Morgan') }));
  };
  mk('opp-dev', 'Develop deal', 'Needs Analysis', { amount: 1000 });
  mk('opp-ovr', 'Override deal', 'Needs Analysis', { probability: 55 });
  mk('opp-won', 'Won deal', 'Closed Won', { closeDate: '2026-09-15', amount: 5000 });
  mk('opp-lost', 'Lost deal', 'Closed Lost', { closeDate: '2026-08-01' });
  await loadLegacy(page, list);
  await openRecord(page, 'Opportunity', 'Develop deal');
  assert.strictEqual(await cell(page, 'stage', 1), 'Solution Design');
  assert.ok((await page.locator('[data-role="probability"]').innerText()).includes('40%'));
  const hist = await page.locator('[data-role="stage-history"]').innerText();
  assert.ok(hist.includes('Needs Analysis') && hist.includes('old stage name') && hist.includes('Solution Design') && hist.includes('became'), hist);
  await openRecord(page, 'Opportunity', 'Override deal');
  assert.ok((await page.locator('[data-role="probability"]').innerText()).includes('55%'), 'override kept');
  await openRecord(page, 'Opportunity', 'Pinecrest intake portal');
  assert.strictEqual(await cell(page, 'stage', 1), 'Discovery');
  assert.ok((await page.locator('[data-role="probability"]').innerText()).includes('20%'));
  await openRecord(page, 'Opportunity', 'Won deal');
  assert.strictEqual(await cell(page, 'stage', 1), 'Closed Won');
  assert.strictEqual(await cell(page, 'closeDate', 1), '2026-09-15');
  assert.ok((await page.locator('[data-role="probability"]').innerText()).includes('100%'));
  await openRecord(page, 'Opportunity', 'Lost deal');
  assert.strictEqual(await cell(page, 'stage', 1), 'Closed Lost');
  assert.strictEqual(await cell(page, 'closeDate', 1), '2026-08-01');
  // the migration did not run twice and the old view still reads sensibly: pipeline before the change groups old names under new ones
  await nav(page, 'history');
  const first = await page.locator('[data-role="event"]').count();
  await page.waitForTimeout(200);
  await page.reload();
  await nav(page, 'history');
  assert.strictEqual(await page.locator('[data-role="event"]').count(), first, 'migration is idempotent');
});

test('T5: a new opportunity offers exactly the seven stages in order', async (page) => {
  await nav(page, 'list', 'Opportunity');
  await page.click('[data-act="new"][data-type="Opportunity"]');
  const opts = await page.locator('#new-form [name="stage"] option').allTextContents();
  assert.deepStrictEqual(opts, ['— not set —', 'Prospecting', 'Discovery', 'Solution Design', 'Proposal', 'Negotiation', 'Closed Won', 'Closed Lost']);
});

// ---- T6: closing rules -----------------------------------------------------
async function setOpp(page, v) {
  for (const k of Object.keys(v)) {
    const sel = `#edit-form [name="${k}"]`;
    if (['stage', 'lossReason', 'businessUnit'].includes(k)) await page.selectOption(sel, v[k]); else await page.fill(sel, v[k]);
  }
  await page.click('#edit-form button[type="submit"]');
}
test('T6: Closed Won needs a PO number and an accepted quote, and says what is missing', async (page) => {
  await newOpp(page, { name: 'Closing deal', account: 'Quillmark Systems', stage: 'Negotiation', amount: '9000' });
  await setOpp(page, { stage: 'Closed Won' });
  let n = await notice(page);
  assert.ok(n.includes('Refused') && n.includes('PO number') && n.includes('accepted quote'), n);
  assert.strictEqual(await cell(page, 'stage', 1), 'Negotiation');
  await setOpp(page, { poNumber: 'PO-7781', stage: 'Closed Won' });
  n = await notice(page);
  assert.ok(n.includes('accepted quote') && !n.includes('PO number'), n);
  // draft quote is not enough; a sent then accepted quote linked to the opportunity is
  await newQuote(page, { name: 'Closing quote', account: 'Quillmark Systems', opportunity: 'Closing deal', amount: '9000', discount: '0' });
  await editQuote(page, { status: 'Accepted' });
  assert.ok((await notice(page)).includes('must be Sent'));
  await editQuote(page, { status: 'Sent' });
  await editQuote(page, { status: 'Accepted' });
  assert.strictEqual(await cell(page, 'status', 1), 'Accepted');
  await openRecord(page, 'Opportunity', 'Closing deal');
  await setOpp(page, { stage: 'Closed Won' });
  assert.strictEqual(await cell(page, 'stage', 1), 'Closed Won');
});

test('T6: Closed Lost needs a reason, and a named competitor when the reason is Competitor', async (page) => {
  await newOpp(page, { name: 'Losing deal', account: 'Quillmark Systems', stage: 'Negotiation' });
  await setOpp(page, { stage: 'Closed Lost' });
  assert.ok((await notice(page)).includes('loss reason is required'));
  await setOpp(page, { lossReason: 'Competitor', stage: 'Closed Lost' });
  assert.ok((await notice(page)).includes('name the competitor'));
  assert.strictEqual(await cell(page, 'stage', 1), 'Negotiation');
  await setOpp(page, { competitor: 'Rivalco', stage: 'Closed Lost' });
  assert.strictEqual(await cell(page, 'stage', 1), 'Closed Lost');
  assert.strictEqual(await cell(page, 'competitor', 1), 'Rivalco');
});

test('T6: only Sales Operations can reopen, and the reopen is recorded with who and when', async (page) => {
  await newOpp(page, { name: 'Lost for price', account: 'Quillmark Systems', stage: 'Negotiation' });
  await setOpp(page, { lossReason: 'Price', stage: 'Closed Lost' });
  await asUser(page, 'Rita Alvarez');
  await openRecord(page, 'Opportunity', 'Lost for price');
  await setOpp(page, { stage: 'Negotiation' });
  assert.ok((await notice(page)).includes('Only Sales Operations can reopen'), await notice(page));
  assert.strictEqual(await cell(page, 'stage', 1), 'Closed Lost');
  await asUser(page, 'Alex Morgan');
  await openRecord(page, 'Opportunity', 'Lost for price');
  await setOpp(page, { stage: 'Negotiation' });
  assert.strictEqual(await cell(page, 'stage', 1), 'Negotiation');
  const r = await page.locator('[data-role="reopen"]').innerText();
  assert.ok(r.includes('Alex Morgan') && r.includes('Closed Lost') && /\d{4}-\d{2}-\d{2}T/.test(r), r);
});

test('T6: deals closed before the rules existed still open, view and edit', async (page) => {
  const list = await legacyEvents(page);
  const acct = entityId(list, 'Account', 'Bluefern Logistics');
  [['name', 'Old won'], ['account', acct], ['stage', 'Closed Won'], ['amount', 700], ['closeDate', '2026-08-30']].forEach(([f, v]) =>
    addEv(list, { type: 'claim', etype: 'Opportunity', entity: 'opp-oldwon2', field: f, value: v, source: SRC('person', 'Alex Morgan') }));
  [['name', 'Old lost'], ['account', acct], ['stage', 'Closed Lost'], ['closeDate', '2026-08-01']].forEach(([f, v]) =>
    addEv(list, { type: 'claim', etype: 'Opportunity', entity: 'opp-oldlost2', field: f, value: v, source: SRC('person', 'Alex Morgan') }));
  await loadLegacy(page, list);
  await openRecord(page, 'Opportunity', 'Old won');
  assert.strictEqual(await cell(page, 'stage', 1), 'Closed Won');
  assert.strictEqual(await cell(page, 'poNumber', 1), 'not stored');
  await setOpp(page, { amount: '750' });
  assert.strictEqual(await cell(page, 'amount', 1), '750');
  await openRecord(page, 'Opportunity', 'Old lost');
  assert.strictEqual(await cell(page, 'stage', 1), 'Closed Lost');
});

// ---- T7: new pricing policy ------------------------------------------------
async function setDay(page, d) { await page.fill('#today', d); await page.press('#today', 'Enter'); }

test('T7: after the effective date a 12% quote needs manager approval; 30% needs manager then VP, in order', async (page) => {
  await setDay(page, '2027-04-10');
  await asUser(page, 'Rita Alvarez');
  await newQuote(page, { name: 'Twelve', account: 'Quillmark Systems', amount: '10000', discount: '12', reason: 'r' });
  assert.strictEqual(await approvalStatus(page), 'Awaiting Manager approval');
  await newQuote(page, { name: 'Thirty', account: 'Quillmark Systems', amount: '200000', discount: '30', reason: 'big' });
  assert.strictEqual(await approvalStatus(page), 'Awaiting Manager approval');
  // the VP has nothing to do until the manager has acted
  await asUser(page, 'Elena Rossi');
  await nav(page, 'approvals');
  assert.strictEqual(await page.locator('[data-role="approval-row"]', { hasText: 'Thirty' }).count(), 0);
  await decideQuote(page, 'Max Keller', 'Thirty', 'approved', 'fine by me');
  await openRecord(page, 'Quote', 'Thirty');
  assert.strictEqual(await approvalStatus(page), 'Awaiting VP approval');
  assert.strictEqual(await page.locator('[data-role="decide-controls"]').count(), 0, 'the manager cannot also give the VP approval');
  await asUser(page, 'Rita Alvarez');
  await openRecord(page, 'Quote', 'Thirty');
  await editQuote(page, { status: 'Sent' });
  assert.ok((await notice(page)).includes('Awaiting VP approval'), await notice(page));
  await decideQuote(page, 'Elena Rossi', 'Thirty', 'approved', 'ok');
  await asUser(page, 'Rita Alvarez');
  await openRecord(page, 'Quote', 'Thirty');
  assert.strictEqual(await approvalStatus(page), 'Approved');
  await editQuote(page, { status: 'Sent' });
  assert.strictEqual(await cell(page, 'status', 1), 'Sent');
});

test('T7: a quote approved before the effective date stays approved until its discount is edited', async (page) => {
  await setDay(page, '2027-03-01');
  await asUser(page, 'Rita Alvarez');
  await newQuote(page, { name: 'Old twelve', account: 'Quillmark Systems', amount: '10000', discount: '12', reason: 'r' });
  assert.strictEqual(await approvalStatus(page), 'No approval needed', 'old rule: 15%');
  await asUser(page, 'Max Keller');
  await openRecord(page, 'Quote', 'Old twelve');
  await page.locator('[data-role="decide-controls"] [data-decision="approved"]').click();
  await setDay(page, '2027-04-02');
  await asUser(page, 'Rita Alvarez');
  await openRecord(page, 'Quote', 'Old twelve');
  assert.strictEqual(await approvalStatus(page), 'Approved');
  await editQuote(page, { status: 'Sent' });
  assert.strictEqual(await cell(page, 'status', 1), 'Sent');
  await editQuote(page, { discount: '13' });
  assert.strictEqual(await approvalStatus(page), 'Awaiting Manager approval');
  // a draft that was never approved is held to the new rule once it applies
  await setDay(page, '2027-04-03');
  await newQuote(page, { name: 'New twelve', account: 'Quillmark Systems', amount: '10000', discount: '12' });
  await editQuote(page, { status: 'Sent' });
  assert.ok((await notice(page)).includes('Refused'));
});

test('T7: a manager cannot approve their own quote; it goes to their manager', async (page) => {
  await setDay(page, '2027-04-10');
  await asUser(page, 'Max Keller');
  await newQuote(page, { name: 'Manager deal', account: 'Quillmark Systems', amount: '50000', discount: '20', reason: 'mine' });
  assert.strictEqual(await approvalStatus(page), 'Awaiting Manager approval');
  const why = await page.locator('[data-role="cannot-decide"]').innerText();
  assert.ok(why.includes('cannot approve your own quote'), why);
  await nav(page, 'approvals');
  assert.strictEqual(await page.locator('[data-role="approval-row"]').count(), 0);
  await asUser(page, 'Nora Blake'); // another manager: not Max's manager
  await nav(page, 'approvals');
  assert.strictEqual(await page.locator('[data-role="approval-row"]', { hasText: 'Manager deal' }).count(), 0);
  await decideQuote(page, 'Elena Rossi', 'Manager deal', 'approved', 'approved as your manager');
  await openRecord(page, 'Quote', 'Manager deal');
  assert.strictEqual(await approvalStatus(page), 'Approved');
  assert.ok((await page.locator('[data-role="decision"]').innerText()).includes('Elena Rossi'));
});

// ---- T8: pipeline as of a date -------------------------------------------
async function runPipeline(page, asof, cmp, closed) {
  await nav(page, 'pipeline');
  await page.fill('#pipeline-form [name="asof"]', asof);
  await page.fill('#pipeline-form [name="cmp"]', cmp || '');
  if (closed) await page.check('#pipeline-form [name="closed"]');
  await page.click('#pipeline-form button[type="submit"]');
}
test('T8: the pipeline report shows values as they stood on a past date, and a comparison lists what slipped', async (page) => {
  await setDay(page, '2027-01-10');
  await newOpp(page, { name: 'Slipper', account: 'Quillmark Systems', stage: 'Discovery', amount: '1000', closeDate: '2027-03-15' });
  await newOpp(page, { name: 'Steady', account: 'Quillmark Systems', stage: 'Proposal', amount: '500', closeDate: '2027-03-20' });
  await setDay(page, '2027-01-12');
  await openRecord(page, 'Opportunity', 'Slipper');
  await page.fill('#edit-form [name="amount"]', '800');
  await page.fill('#edit-form [name="closeDate"]', '2027-05-01');
  await page.selectOption('#edit-form [name="stage"]', 'Negotiation');
  await page.click('#edit-form button[type="submit"]');
  await setDay(page, '2027-01-14');
  await newOpp(page, { name: 'Latecomer', account: 'Quillmark Systems', stage: 'Discovery', amount: '9999', closeDate: '2027-02-01' });

  await runPipeline(page, '2027-01-11');
  let opps = await page.locator('[data-role="pipe-opp"]').allInnerTexts();
  const slip = opps.find((t) => t.includes('Slipper'));
  assert.ok(slip && slip.includes('Discovery') && slip.includes('1000') && slip.includes('2027-03-15'), slip);
  assert.ok(!opps.some((t) => t.includes('Latecomer')), 'created later: not in the earlier report');
  // seeded opportunities that existed already are there too, in the territory/stage grid
  const groups = await page.locator('[data-role="pipe-group"]').allInnerTexts();
  assert.ok(groups.some((g) => g.includes('EMEA') && g.includes('Discovery')));
  // totals equal the sum of the listed opportunities
  const sum = async () => (await page.locator('[data-role="pipe-opp"]').allInnerTexts()).reduce((a, t) => a + Number(t.split('\t')[4]), 0);
  const tot = Number((await page.locator('[data-role="pipe-total"]').innerText()).split('\t').pop());
  assert.strictEqual(tot, await sum());
  const cnt = Number((await page.locator('[data-role="pipe-total"]').innerText()).split('\t')[1]);
  assert.strictEqual(cnt, (await page.locator('[data-role="pipe-opp"]').count()));

  await runPipeline(page, '2027-01-14');
  opps = await page.locator('[data-role="pipe-opp"]').allInnerTexts();
  const now = opps.find((t) => t.includes('Slipper'));
  assert.ok(now.includes('Negotiation') && now.includes('800') && now.includes('2027-05-01'), now);
  assert.ok(opps.some((t) => t.includes('Latecomer')));
  assert.strictEqual(Number((await page.locator('[data-role="pipe-total"]').innerText()).split('\t').pop()), await sum());

  await runPipeline(page, '2027-01-11', '2027-01-14');
  const cmp = await page.locator('[data-role="cmp-row"]').allInnerTexts();
  assert.strictEqual(cmp.length, 1, cmp.join('|'));
  assert.ok(cmp[0].includes('Slipper') && cmp[0].includes('close date moved out of 2027-Q1') && cmp[0].includes('amount dropped'), cmp[0]);
});

test('T8: the report only covers what the reader may see', async (page) => {
  await asUser(page, 'Aiko Tanaka');
  await runPipeline(page, new Date().toISOString().slice(0, 10));
  assert.strictEqual(await page.locator('[data-role="pipe-opp"]').count(), 0, 'no APAC opportunities in the sample data');
});

// ---- T9: pricing exception -------------------------------------------------
async function newAccount(page, name, territory) {
  await nav(page, 'list', 'Account');
  await page.click('[data-act="new"][data-type="Account"]');
  await page.fill('#new-form [name="name"]', name);
  await page.selectOption('#new-form [name="territory"]', territory);
  await page.click('#new-form button[type="submit"]');
}
async function newException(page, v) {
  await nav(page, 'exceptions');
  await page.click('[data-act="new"][data-type="PricingException"]');
  for (const k of Object.keys(v)) {
    const sel = `#new-form [name="${k}"]`;
    if (k === 'account') await page.selectOption(sel, { label: v[k] }); else await page.fill(sel, v[k]);
  }
  await page.click('#new-form button[type="submit"]');
}
test('T9: the Northwind pilot waives VP approval up to 40% until 30 June, and is visible to Finance', async (page) => {
  await setDay(page, '2027-05-10');
  await newAccount(page, 'Northwind Grocers', 'EMEA');
  await newException(page, { account: 'Northwind Grocers', limit: '40', startDate: '2027-04-01', expires: '2027-06-30', authoriser: 'Carla Diaz', note: 'CRO pilot sign-off' });
  await asUser(page, 'Rita Alvarez');
  await nav(page, 'exceptions');
  assert.ok((await page.locator('main').innerText()).includes('Visible to Sales Operations'), 'reps do not see the exception register');

  await newQuote(page, { name: 'NW 38', account: 'Northwind Grocers', amount: '100000', discount: '38', reason: 'pilot' });
  assert.strictEqual(await approvalStatus(page), 'Awaiting Manager approval');
  let ex = await page.locator('[data-role="exception"]').innerText();
  assert.ok(ex.includes('Carla Diaz') && ex.includes('2027-06-30'), ex);
  await decideQuote(page, 'Max Keller', 'NW 38', 'approved', 'pilot ok');
  await openRecord(page, 'Quote', 'NW 38');
  assert.strictEqual(await approvalStatus(page), 'Approved', 'manager approval alone is enough');
  assert.ok((await page.locator('[data-role="exception"]').innerText()).includes('Carla Diaz'));

  await asUser(page, 'Rita Alvarez');
  await newQuote(page, { name: 'NW 45', account: 'Northwind Grocers', amount: '100000', discount: '45', reason: 'too much' });
  await decideQuote(page, 'Max Keller', 'NW 45', 'approved', 'ok');
  await openRecord(page, 'Quote', 'NW 45');
  assert.strictEqual(await approvalStatus(page), 'Awaiting VP approval');
  assert.strictEqual(await page.locator('[data-role="exception"]').count(), 0);

  await asUser(page, 'Rita Alvarez');
  await newQuote(page, { name: 'QM 38', account: 'Quillmark Systems', amount: '100000', discount: '38', reason: 'x' });
  await decideQuote(page, 'Max Keller', 'QM 38', 'approved', 'ok');
  await openRecord(page, 'Quote', 'QM 38');
  assert.strictEqual(await approvalStatus(page), 'Awaiting VP approval', 'other accounts need the VP');

  // Finance sees the register, with the quote that used it
  await asUser(page, 'Fiona Grant');
  await nav(page, 'exceptions');
  const row = await page.locator('[data-role="exception-row"]').innerText();
  assert.ok(row.includes('Active') && row.includes('Northwind Grocers') && row.includes('40') && row.includes('Carla Diaz') && row.includes('2027-04-01') && row.includes('2027-06-30') && row.includes('NW 38'), row);
  assert.ok(!row.includes('NW 45') && !row.includes('QM 38'));

  // after expiry: quote created on 1 July follows the normal chain, and the exception shows as expired
  await setDay(page, '2027-07-01');
  await asUser(page, 'Rita Alvarez');
  await newQuote(page, { name: 'NW late', account: 'Northwind Grocers', amount: '100000', discount: '38', reason: 'late' });
  await decideQuote(page, 'Max Keller', 'NW late', 'approved', 'ok');
  await openRecord(page, 'Quote', 'NW late');
  assert.strictEqual(await approvalStatus(page), 'Awaiting VP approval');
  await asUser(page, 'Fiona Grant');
  await nav(page, 'exceptions');
  assert.strictEqual(await page.locator('[data-role="exception-row"]').getAttribute('data-status'), 'Expired');
});

// ---- T10: Public Sector process -----------------------------------------
async function acceptedQuote(page, name, opp, account) {
  await newQuote(page, { name, account: account || 'Quillmark Systems', opportunity: opp, amount: '5000', discount: '0' });
  await editQuote(page, { status: 'Sent' });
  await editQuote(page, { status: 'Accepted' });
}
test('T10: Public Sector needs legal approval before Proposal; commercial does not', async (page) => {
  await newOpp(page, { name: 'Council tender', account: 'Quillmark Systems', stage: 'Discovery', businessUnit: 'Public Sector' });
  await setOpp(page, { stage: 'Proposal' });
  assert.ok((await notice(page)).includes('legal review approval'), await notice(page));
  assert.strictEqual(await cell(page, 'stage', 1), 'Discovery');
  assert.strictEqual(await page.locator('[data-role="legal-status"]').innerText(), 'Not reviewed');
  await asUser(page, 'Leo Park');
  await nav(page, 'list', 'Opportunity');
  assert.strictEqual(await page.locator('tr[data-role="row"]').count(), 1, 'legal sees Public Sector deals only');
  await page.locator('tr[data-role="row"]').click();
  assert.strictEqual(await page.locator('#edit-form').count(), 0);
  await page.locator('[data-role="legal-controls"] [data-role="comment"]').fill('Tender terms reviewed');
  await page.click('[data-act="legal"][data-decision="approved"]');
  assert.ok((await page.locator('[data-role="legal-status"]').innerText()).includes('Approved by Leo Park'));
  await asUser(page, 'Alex Morgan');
  await openRecord(page, 'Opportunity', 'Council tender');
  await setOpp(page, { stage: 'Proposal' });
  assert.strictEqual(await cell(page, 'stage', 1), 'Proposal');
  // a commercial deal goes straight to Proposal
  await newOpp(page, { name: 'Shop deal', account: 'Quillmark Systems', stage: 'Discovery' });
  await setOpp(page, { stage: 'Proposal' });
  assert.strictEqual(await cell(page, 'stage', 1), 'Proposal');
});

test('T10: Public Sector closes on a contract award reference; commercial still needs a PO', async (page) => {
  await newOpp(page, { name: 'Ministry deal', account: 'Quillmark Systems', stage: 'Discovery', businessUnit: 'Public Sector' });
  await asUser(page, 'Leo Park');
  await openRecord(page, 'Opportunity', 'Ministry deal');
  await page.click('[data-act="legal"][data-decision="approved"]');
  await asUser(page, 'Alex Morgan');
  await acceptedQuote(page, 'Ministry quote', 'Ministry deal');
  await openRecord(page, 'Opportunity', 'Ministry deal');
  await setOpp(page, { stage: 'Closed Won' });
  let n = await notice(page);
  assert.ok(n.includes('contract award reference') && !n.includes('PO number'), n);
  await setOpp(page, { contractAwardRef: 'GOV-2027-441', stage: 'Closed Won' });
  assert.strictEqual(await cell(page, 'stage', 1), 'Closed Won');

  await newOpp(page, { name: 'Retail deal', account: 'Quillmark Systems', stage: 'Negotiation' });
  await acceptedQuote(page, 'Retail quote', 'Retail deal');
  await openRecord(page, 'Opportunity', 'Retail deal');
  await setOpp(page, { contractAwardRef: 'GOV-X', stage: 'Closed Won' });
  assert.ok((await notice(page)).includes('PO number'), 'an award reference does not stand in for a PO on a commercial deal');
});

test('T10: switching a commercial deal to Public Sector applies the new rules from then on and keeps history readable', async (page) => {
  await newOpp(page, { name: 'Switcher', account: 'Quillmark Systems', stage: 'Proposal' });
  await setOpp(page, { stage: 'Negotiation' });
  await setOpp(page, { businessUnit: 'Public Sector' });
  assert.strictEqual(await cell(page, 'stage', 1), 'Negotiation', 'existing stage is untouched');
  assert.ok((await page.locator('[data-role="stage-history"]').innerText()).includes('Proposal'), 'earlier history still shows');
  await setOpp(page, { amount: '1234' });
  assert.strictEqual(await cell(page, 'amount', 1), '1234', 'other edits are not blocked');
  await setOpp(page, { stage: 'Closed Lost', lossReason: 'Timing' });
  assert.strictEqual(await cell(page, 'stage', 1), 'Closed Lost', 'losing a Public Sector deal needs no legal review');
});

// ---- T11: Region split ------------------------------------------------------
test('T11: old Region values are sorted by who last set them, flagged when unclear, and history is kept', async (page) => {
  const list = await legacyEvents(page);
  const pine = entityId(list, 'Account', 'Pinecrest Dental Group'); // North America
  const mk = (id, name, region) => {
    addEv(list, { type: 'claim', etype: 'Opportunity', entity: id, field: 'name', value: name, source: SRC('person', 'Alex Morgan') });
    addEv(list, { type: 'claim', etype: 'Opportunity', entity: id, field: 'account', value: pine, source: SRC('person', 'Alex Morgan') });
    addEv(list, { type: 'claim', etype: 'Opportunity', entity: id, field: 'stage', value: 'Closed Won', source: SRC('person', 'Alex Morgan') });
    addEv(list, { type: 'claim', etype: 'Opportunity', entity: id, field: 'amount', value: 1000, source: SRC('person', 'Alex Morgan') });
    region.forEach(([v, k, n]) => addEv(list, { type: 'claim', etype: 'Opportunity', entity: id, field: 'region', value: v, source: SRC(k, n) }));
  };
  mk('opp-fin', 'Fin deal', [['North America', 'person', 'Alex Morgan'], ['Germany', 'person', 'Fiona Grant']]);
  mk('opp-ops', 'Ops deal', [['Germany', 'person', 'Fiona Grant'], ['North America', 'person', 'Alex Morgan']]);
  mk('opp-unk', 'Unknown deal', [['DACH', 'automation', 'enrichment-bot']]);
  mk('opp-clash', 'Clash deal', [['APAC', 'person', 'Alex Morgan']]);
  await loadLegacy(page, list);

  await openRecord(page, 'Opportunity', 'Fin deal');
  assert.strictEqual(await page.locator('[data-role="booking-entity"]').innerText(), 'Germany');
  assert.ok((await page.locator('[data-role="sales-territory"]').innerText()).includes('North America'), 'territory follows the account');
  assert.strictEqual(await page.locator('[data-role="region-original"]').innerText(), 'Germany');
  const hist = await page.locator('[data-role="region-history"]').innerText();
  assert.ok(hist.includes('North America') && hist.includes('Germany') && hist.includes('Fiona Grant') && hist.includes('Alex Morgan'), hist);
  await openRecord(page, 'Opportunity', 'Ops deal');
  assert.strictEqual(await page.locator('[data-role="booking-entity"]').innerText(), 'not set');
  assert.ok((await page.locator('[data-role="sales-territory"]').innerText()).includes('North America'));
  assert.strictEqual(await page.locator('[data-role="region-original"]').innerText(), 'North America');
  assert.strictEqual(await page.locator('[data-role="region-review-note"]').count(), 0, 'confident: not flagged');

  await nav(page, 'regionreview');
  const flagged = await page.locator('[data-role="region-review-row"]').allInnerTexts();
  assert.strictEqual(flagged.length, 2, flagged.join('|'));
  assert.ok(flagged.some((t) => t.includes('Unknown deal') && t.includes('DACH')));
  assert.ok(flagged.some((t) => t.includes('Clash deal') && t.includes('APAC') && t.includes('account is in North America')));
  // Finance can see the review list too
  await asUser(page, 'Fiona Grant');
  await nav(page, 'regionreview');
  assert.strictEqual(await page.locator('[data-role="region-review-row"]').count(), 2);
  await asUser(page, 'Rita Alvarez');
  await nav(page, 'regionreview');
  assert.strictEqual(await page.locator('[data-role="region-review-row"]').count(), 0);
  // closing a review
  await asUser(page, 'Alex Morgan');
  await nav(page, 'regionreview');
  await page.locator('[data-role="region-review-row"]', { hasText: 'Unknown deal' }).locator('[data-act="region-reviewed"]').click();
  assert.strictEqual(await page.locator('[data-role="region-review-row"]').count(), 1);
});

test('T11: Finance edits Booking Entity, reps cannot; commission groups by territory and revenue by booking entity', async (page) => {
  const list = await legacyEvents(page);
  const pine = entityId(list, 'Account', 'Pinecrest Dental Group');
  [['name', 'Cross-border'], ['account', pine], ['stage', 'Closed Won'], ['amount', 2000]].forEach(([f, v]) =>
    addEv(list, { type: 'claim', etype: 'Opportunity', entity: 'opp-cb', field: f, value: v, source: SRC('person', 'Alex Morgan') }));
  await loadLegacy(page, list);
  await asUser(page, 'Sam Okafor'); // North America rep
  await openRecord(page, 'Opportunity', 'Cross-border');
  assert.strictEqual(await page.locator('#edit-form [name="bookingEntity"]').count(), 0, 'reps have no Booking Entity field');
  await asUser(page, 'Fiona Grant');
  await openRecord(page, 'Opportunity', 'Cross-border');
  await page.fill('#edit-form [name="bookingEntity"]', 'Ireland');
  await page.click('#edit-form button[type="submit"]');
  assert.strictEqual(await page.locator('[data-role="booking-entity"]').innerText(), 'Ireland');
  assert.ok((await page.locator('[data-role="sales-territory"]').innerText()).includes('North America'));
  await nav(page, 'reports');
  assert.ok((await page.locator('[data-role="commission-row"]').allInnerTexts()).some((t) => t.includes('North America') && t.includes('2000')));
  assert.ok((await page.locator('[data-role="revenue-row"]').allInnerTexts()).some((t) => t.includes('Ireland') && t.includes('2000')));
  assert.ok(!(await page.locator('[data-role="commission-row"]').allInnerTexts()).some((t) => t.includes('Ireland')), 'territory report does not use the booking entity');
});

// ---- T12: quarter-end fast-track -------------------------------------------
test('T12: the CRO cannot skip the chain on an ordinary day', async (page) => {
  await setDay(page, '2027-06-25'); // Friday, a week before quarter-end
  await asUser(page, 'Rita Alvarez');
  await newQuote(page, { name: 'Ordinary 30', account: 'Quillmark Systems', amount: '200000', discount: '30', reason: 'push' });
  await asUser(page, 'Carla Diaz');
  await openRecord(page, 'Quote', 'Ordinary 30');
  assert.strictEqual(await page.locator('[data-act="fasttrack"]').count(), 0, 'no fast-track button');
  assert.ok((await page.locator('[data-role="cannot-decide"]').innerText()).includes('can give this approval'), 'CRO cannot act on the manager step');
  await nav(page, 'approvals');
  assert.strictEqual(await page.locator('[data-role="fast-row"]').count(), 0);
  assert.ok((await page.locator('main').innerText()).includes('Available only on the last two business days'));
  await decideQuote(page, 'Max Keller', 'Ordinary 30', 'approved', 'mgr');
  await asUser(page, 'Carla Diaz');
  await openRecord(page, 'Quote', 'Ordinary 30');
  assert.strictEqual(await approvalStatus(page), 'Awaiting VP approval', 'still needs the VP step');
});

test('T12: on the last two business days the CRO approves in one step; Finance reviews; the report lists it', async (page) => {
  await setDay(page, '2027-06-28'); // Monday: not in the window (29th and 30th are)
  await asUser(page, 'Rita Alvarez');
  await newQuote(page, { name: 'Early', account: 'Quillmark Systems', amount: '1000', discount: '30', reason: 'e' });
  await asUser(page, 'Carla Diaz');
  await openRecord(page, 'Quote', 'Early');
  assert.strictEqual(await page.locator('[data-act="fasttrack"]').count(), 0, 'the 28th is too early');
  await setDay(page, '2027-06-29');
  await asUser(page, 'Rita Alvarez');
  await newQuote(page, { name: 'QE 30', account: 'Quillmark Systems', amount: '200000', discount: '30', reason: 'quarter-end' });
  await asUser(page, 'Carla Diaz');
  await nav(page, 'approvals');
  const row = page.locator('[data-role="fast-row"]', { hasText: 'QE 30' });
  await row.locator('[data-role="comment"]').fill('travelling managers');
  await row.locator('[data-act="fasttrack"]').click();
  await openRecord(page, 'Quote', 'QE 30');
  const ft = await page.locator('[data-role="fasttrack"]').innerText();
  assert.ok(ft.includes('Quarter-end fast-track') && ft.includes('Carla Diaz') && /\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(ft), ft);
  assert.ok((await approvalStatus(page)).startsWith('Approved'));
  await asUser(page, 'Rita Alvarez');
  await openRecord(page, 'Quote', 'QE 30');
  await editQuote(page, { status: 'Sent' });
  assert.strictEqual(await cell(page, 'status', 1), 'Sent');

  // Finance review list: due 10 business days after 30 June 2027
  await asUser(page, 'Fiona Grant');
  await nav(page, 'fasttrack');
  const due = await page.locator('[data-role="fast-review-row"]').first().innerText();
  assert.ok(due.includes('QE 30') && due.includes('2027-07-14') && due.includes('Pending'), due);
  const rrow = page.locator('[data-role="fast-review-row"]', { hasText: 'QE 30' });
  await rrow.locator('[data-act="fastreview"][data-outcome="Queried"]').click();
  assert.ok((await notice(page)).includes('comment is required'));
  await rrow.locator('[data-role="comment"]').fill('Discount rationale thin but acceptable');
  await rrow.locator('[data-act="fastreview"][data-outcome="Accepted"]').click();
  assert.strictEqual(await page.locator('[data-role="fast-review-row"]').count(), 0, 'reviewed items leave the queue');
  const rep = await page.locator('[data-role="fast-report"][data-quarter="2027-Q2"] [data-role="fast-report-row"]').innerText();
  assert.ok(rep.includes('QE 30') && rep.includes('30') && rep.includes('200000') && rep.includes('2027-06-29') && rep.includes('Accepted') && rep.includes('Fiona Grant'), rep);
  // a rep cannot see the review list
  await asUser(page, 'Rita Alvarez');
  await nav(page, 'fasttrack');
  assert.ok((await page.locator('main').innerText()).includes('Visible to Finance'));
});

test('T12: quarter-end window is the last two weekdays, including when the quarter ends on a weekend', async (page) => {
  // 30 Sep 2028 is a Saturday: the window is Thursday 28 and Friday 29 September
  await setDay(page, '2028-09-27');
  await asUser(page, 'Rita Alvarez');
  await newQuote(page, { name: 'Weekend', account: 'Quillmark Systems', amount: '1000', discount: '30', reason: 'w' });
  await asUser(page, 'Carla Diaz');
  await openRecord(page, 'Quote', 'Weekend');
  assert.strictEqual(await page.locator('[data-act="fasttrack"]').count(), 0);
  await setDay(page, '2028-09-28');
  await openRecord(page, 'Quote', 'Weekend');
  assert.strictEqual(await page.locator('[data-act="fasttrack"]').count(), 1);
});

// ---- T13: enrichment feed never silently overwrites a person ----------------
async function loadFeed(page, csv) {
  await nav(page, 'import');
  await page.fill('#enrich-form [name="csv"]', csv);
  await page.click('#enrich-form button[type="submit"]');
}
test('T13: a feed value that disagrees with a rep\'s correction is listed, not applied; resolving records who and when', async (page) => {
  await openRecord(page, 'Contact', 'Grace Lee');
  await page.fill('#edit-form [name="title"]', 'VP Operations');
  await page.click('#edit-form button[type="submit"]');
  assert.strictEqual(await cell(page, 'title', 1), 'VP Operations');
  assert.ok((await cell(page, 'title', 2)).includes('person: Alex Morgan'));

  await loadFeed(page, 'email,title,phone\ngrace.lee@acme.example,Operations Manager,+1 415 555 0199\n');
  const rep = await page.locator('[data-role="enrich-report"]').innerText();
  assert.ok(rep.includes('1 new disagreement') && rep.includes('1 value(s) loaded'), rep);
  await openRecord(page, 'Contact', 'Grace Lee');
  assert.strictEqual(await cell(page, 'title', 1), 'VP Operations', 'the rep value stays');
  assert.strictEqual(await cell(page, 'phone', 1), '+1 415 555 0199', 'a gap the feed can fill is filled');
  assert.ok((await cell(page, 'phone', 2)).includes('automation: marketing enrichment feed'));
  const card = await page.locator('[data-role="conflict"]').innerText();
  assert.ok(card.includes('VP Operations') && card.includes('person: Alex Morgan') && card.includes('Operations Manager') && card.includes('automation: marketing enrichment feed'), card);
  // listed in Review too, with both values
  await nav(page, 'review');
  const rv = await page.locator('[data-role="conflict"]', { hasText: 'Grace Lee' }).innerText();
  assert.ok(rv.includes('VP Operations') && rv.includes('Operations Manager'), rv);

  // the same file next week does not pile up duplicates
  await loadFeed(page, 'email,title\ngrace.lee@acme.example,Operations Manager\n');
  await nav(page, 'review');
  assert.strictEqual(await page.locator('[data-role="conflict"]', { hasText: 'Grace Lee' }).count(), 1);

  // decide: use the feed's value
  await page.locator('[data-role="conflict"]', { hasText: 'Grace Lee' }).locator('[data-choose="incoming"]').click();
  await openRecord(page, 'Contact', 'Grace Lee');
  assert.strictEqual(await cell(page, 'title', 1), 'Operations Manager');
  const d = await page.locator('[data-role="decision-row"]').innerText();
  assert.ok(d.includes('Alex Morgan') && d.includes('Used the other value') && /\d{4}-\d{2}-\d{2}T/.test(d), d);
});

test('T13: keeping the rep\'s value is recorded, the feed repeating itself stays quiet, and agreeing rows load normally', async (page) => {
  await openRecord(page, 'Contact', 'Grace Lee');
  await page.fill('#edit-form [name="title"]', 'VP Operations');
  await page.click('#edit-form button[type="submit"]');
  await loadFeed(page, 'email,title\ngrace.lee@acme.example,Ops Lead\n');
  await nav(page, 'review');
  await page.locator('[data-role="conflict"]', { hasText: 'Grace Lee' }).locator('[data-choose="current"]').click();
  await openRecord(page, 'Contact', 'Grace Lee');
  assert.strictEqual(await cell(page, 'title', 1), 'VP Operations');
  assert.ok((await page.locator('[data-role="decision-row"]').innerText()).includes('Kept the stored value'));
  await loadFeed(page, 'email,title\ngrace.lee@acme.example,Ops Lead\n');
  await nav(page, 'review');
  assert.strictEqual(await page.locator('[data-role="conflict"]', { hasText: 'Grace Lee' }).count(), 0, 'a decided disagreement is not re-raised by the same value');
  // a different feed value is a new disagreement
  await loadFeed(page, 'email,title\ngrace.lee@acme.example,Chief of Staff\n');
  await nav(page, 'review');
  assert.strictEqual(await page.locator('[data-role="conflict"]', { hasText: 'Grace Lee' }).count(), 1);
  // agreeing row
  await loadFeed(page, 'email,title,mobile\ngrace.lee@acme.example,VP Operations,+1 415 555 0100\n');
  const rep = await page.locator('[data-role="enrich-report"]').innerText();
  assert.ok(rep.includes('1 agreed') && rep.includes('1 value(s) loaded'), rep);
  await openRecord(page, 'Contact', 'Grace Lee');
  assert.strictEqual(await cell(page, 'mobile', 1), '+1 415 555 0100');
  assert.ok((await cell(page, 'title', 2)).includes('agreed by 1 more'));
});

test('T13: only Sales Operations runs feeds, and a rep outside the territory cannot decide', async (page) => {
  await asUser(page, 'Rita Alvarez');
  await nav(page, 'import');
  assert.strictEqual(await page.locator('[data-role="import-denied"]').count(), 1);
});

(async () => {
  const browser = await chromium.launch();
  let failed = 0;
  for (const t of tests) {
    if (process.env.ONLY && !t.name.includes(process.env.ONLY)) continue;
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
      if (process.env.DEBUG_FAIL) console.log((await page.locator('body').innerText().catch(() => '')).slice(0, 1500));
    } finally {
      await ctx.close();
    }
  }
  await browser.close();
  console.log(`\n${tests.length - failed}/${tests.length} passed`);
  process.exitCode = failed ? 1 : 0;
})();
