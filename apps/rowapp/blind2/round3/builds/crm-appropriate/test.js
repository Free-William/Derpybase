// Playwright tests for Harbor CRM. Run: node test.js   (starts its own server on a scratch store)
// Covers: the API and the DERPYBase gate (refusals, holds, approvals, persistence) and the browser screens.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const os = require('os');
const fs = require('fs');

const HERE = __dirname;
const STORE = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'crm-test-')), 'test.sqlite');
const PORT = 18000 + Math.floor(Math.random() * 1000);
const BASE = 'http://127.0.0.1:' + PORT;
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('  ok   ' + m); } else { fail++; console.log('  FAIL ' + m); } };

let server = null;
function startServer() {
  return new Promise((resolve, reject) => {
    server = spawn('python3', [path.join(HERE, 'server.py'), '--port', String(PORT), '--store', STORE], { stdio: ['ignore', 'pipe', 'pipe'] });
    let err = '';
    server.stderr.on('data', d => { err += d; });
    const started = Date.now();
    const poll = async () => {
      try { const r = await fetch(BASE + '/api/summary'); if (r.ok) return resolve(); } catch (e) { /* not up yet */ }
      if (Date.now() - started > 15000) return reject(new Error('server did not start: ' + err));
      setTimeout(poll, 150);
    };
    poll();
  });
}
function stopServer() { return new Promise(res => { if (!server) return res(); server.on('exit', res); server.kill(); }); }

const api = async (method, url, body) => {
  const r = await fetch(BASE + url, { method, headers: { 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
  return { status: r.status, data: await r.json() };
};
const recordsByName = async () => {
  const recs = (await api('GET', '/api/records')).data;
  return Object.fromEntries(recs.map(r => [r.name || r.subject, r]));
};

(async () => {
  await startServer();
  console.log('API and gate');
  const s0 = (await api('GET', '/api/summary')).data;
  ok(s0.accounts === 6 && s0.contacts === 8, 'sample data loads through the gate: 6 accounts, 8 contacts');
  ok(s0.open_count === 5 && s0.won_total === 58000, 'pipeline totals: 5 open deals, $58,000 won');
  ok(s0.proposed === 1, 'one assistant-drafted close date waits for approval');
  ok(s0.by_stage.length === 6, 'every stage is reported');

  const oppsBefore = (await api('GET', '/api/records')).data.filter(r => r.kind === 'opportunity').length;
  const bad = await api('POST', '/api/records', { kind: 'opportunity', fields: { name: 'Bad amount', stage: 'Prospecting', amount: 'abc' } });
  ok(bad.status === 422 && /not a valid decimal/.test(bad.data.reasons.join(' ')), 'a wrong-type amount is refused with the kernel reason');
  const oppsAfter = (await api('GET', '/api/records')).data.filter(r => r.kind === 'opportunity').length;
  ok(oppsAfter === oppsBefore, 'the refused opportunity left nothing behind');

  const badStage = await api('POST', '/api/records', { kind: 'opportunity', fields: { name: 'Off-list stage', stage: 'Dreaming', amount: '1000' } });
  ok(badStage.status === 200 && badStage.data.held === 1 && badStage.data.holds[0].code === 'HOLD-UNKNOWN-CODE',
    'a stage outside its list is held (HOLD-UNKNOWN-CODE) while the rest of the record is saved');
  const held = (await recordsByName())['Off-list stage'];
  ok(held && held.name === 'Off-list stage' && !('stage' in held), 'the held record exists without the held stage');

  const badDate = await api('POST', '/api/records/' + (await recordsByName())['Fleet routing pilot'].id, { fields: { close_date: '2027-02-31' } });
  ok(badDate.status === 422, 'an impossible date (31 February) is refused');

  const blankOk = await api('POST', '/api/records', { kind: 'activity', fields: { subject: 'Blank due date ok', activity_type: 'Task', due_date: '', done: 'No' } });
  ok(blankOk.status === 200 && blankOk.data.held === 0, 'a blank with a declared meaning (no due date) is admitted, not held');

  const blankNoMeaning = await api('POST', '/api/records', { kind: 'opportunity', fields: { name: 'No stage at all', stage: '', amount: '5' } });
  ok(blankNoMeaning.data.holds && blankNoMeaning.data.holds[0].code === 'HOLD-BLANK', 'a blank stage with no declared meaning is held (HOLD-BLANK)');

  const holdsNow = (await api('GET', '/api/holds')).data;
  ok(holdsNow.length >= 2, 'holds are listed for the data-quality screen: ' + holdsNow.length);

  const drafted = (await recordsByName())['Patient portal rollout'];
  ok(drafted.proposed.includes('close_date'), 'the drafted close date is marked proposed on its record');
  const draftHistory = (await api('GET', '/api/record/' + drafted.id)).data.history;
  ok(draftHistory.some(h => h.attr === 'close_date' && h.origin === 'inferred' && h.approval === 'proposed'),
    'its history keeps the inferred row as proposed, with its origin');

  console.log('Browser screens');
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  // A 422 is the gate refusing a deliberate bad value; the browser logs it as a failed resource. Not a page error.
  page.on('console', m => { if (m.type() === 'error' && !/status of 422/.test(m.text())) errors.push(m.text()); });
  await page.goto(BASE + '/#/dashboard');
  await page.waitForSelector('.kpis .kpi');
  ok((await page.title()) === 'Harbor CRM', 'page title is Harbor CRM');
  ok((await page.textContent('.kpis')).includes('Open pipeline'), 'dashboard shows the open pipeline tile');
  ok(await page.locator('.bars .row').count() === 6, 'dashboard draws one bar per stage');
  ok(await page.locator('.banner').count() === 1, 'dashboard banner points to the proposed field');

  await page.click('nav a[data-v=accounts]');
  await page.waitForSelector('table');
  ok((await page.locator('table tr').count()) >= 7, 'accounts list shows the sample accounts');
  await page.fill('input[data-search]', 'brightwater');
  await page.waitForTimeout(300);
  ok((await page.locator('table tr').count()) === 2, 'search narrows the accounts list to one match');
  await page.click('tr.click');
  await page.waitForSelector('dl.facts');
  ok((await page.textContent('h1')).includes('Brightwater Freight'), 'account page opens from the list');
  ok((await page.textContent('main')).includes('Elena Vasquez'), 'account page lists its contacts');

  await page.click('button:has-text("Add contact")');
  await page.waitForSelector('#dlg[open]');
  await page.fill('#dlg input[name=name]', 'Test Contact Person');
  await page.fill('#dlg input[name=title]', 'Buyer');
  await page.fill('#dlg input[name=email]', 'test.person@example.test');
  await page.click('#dlgForm button[type=submit]');
  await page.waitForSelector('text=Test Contact Person');
  ok((await page.textContent('main')).includes('Test Contact Person'), 'a new contact is saved and shown on the account');
  const contact = (await recordsByName())['Test Contact Person'];
  ok(contact && contact.account && contact.kind === 'contact', 'the contact is linked to the account through the gate');

  await page.click('nav a[data-v=opportunities]');
  await page.waitForSelector('.board .col');
  ok((await page.locator('.board .col').count()) === 6, 'pipeline board has one column per stage');
  const moveSel = page.locator('.deal', { hasText: 'Fleet routing pilot' }).locator('select');
  await moveSel.selectOption('Proposal');
  await page.waitForTimeout(400);
  const fleet = (await recordsByName())['Fleet routing pilot'];
  ok(fleet.stage === 'Proposal', 'moving a deal on the board changes its stage through the gate');

  await page.click('button:has-text("New opportunity")');
  await page.waitForSelector('#dlg[open]');
  await page.fill('#dlg input[name=name]', 'Typo amount deal');
  await page.selectOption('#dlg select[name=account]', { index: 1 });
  await page.fill('#dlg input[name=amount]', 'twelve');
  await page.click('#dlgForm button[type=submit]');
  await page.waitForTimeout(300);
  ok((await page.textContent('#dlgErr')).includes('not a valid decimal'), 'a wrong-type amount shows the kernel reason in the form');
  await page.fill('#dlg input[name=amount]', '18500');
  await page.click('#dlgForm button[type=submit]');
  await page.waitForSelector('text=Typo amount deal');
  ok((await recordsByName())['Typo amount deal'].amount === '18500', 'the corrected deal is saved');

  await page.click('nav a[data-v=activities]');
  await page.waitForSelector('table');
  const row = page.locator('tr', { hasText: 'Send revised pilot pricing' }).locator('input[type=checkbox]');
  await row.check();
  await page.waitForTimeout(400);
  ok((await recordsByName())['Send revised pilot pricing'].done === 'Yes', 'ticking an activity marks it done');

  await page.click('nav a[data-v=data]');
  await page.waitForSelector('h1:has-text("Data quality")');
  ok((await page.textContent('main')).includes('HOLD-UNKNOWN-CODE'), 'data-quality screen lists the held values');
  const approveBtn = page.locator('button:has-text("Approve")').first();
  await approveBtn.click();
  await page.waitForTimeout(400);
  const after = (await recordsByName())['Patient portal rollout'];
  ok(after.proposed.length === 0, 'approving the drafted field clears its proposed state');
  ok(after.close_date === '2027-02-26', 'the approved close date is kept');
  const again = await api('POST', '/api/approve/' + after.id, {});
  ok(again.status === 422, 'approving again is refused: nothing is proposed');

  await page.click('nav a[data-v=dashboard]');
  await page.waitForSelector('.kpis');
  ok(!(await page.locator('.banner').count()), 'the dashboard banner clears after approval');

  ok(errors.length === 0, 'no page errors or console errors' + (errors.length ? ': ' + errors.join(' | ') : ''));
  await browser.close();

  console.log('Persistence');
  const before = (await api('GET', '/api/summary')).data;
  await stopServer();
  await startServer();
  const reopened = (await api('GET', '/api/summary')).data;
  ok(reopened.accounts === before.accounts && reopened.open_pipeline === before.open_pipeline && reopened.overdue === before.overdue,
    'a restarted server reads the same store file');
  const rec = (await recordsByName())['Test Contact Person'];
  ok(!!rec, 'a contact added in the browser survives a restart');
  ok(((await api('GET', '/api/audit')).data || []).some(r => r.source.includes('Sales user')), 'audit records who entered each change');

  await stopServer();
  fs.rmSync(path.dirname(STORE), { recursive: true, force: true });
  console.log('\n' + pass + ' passed, ' + fail + ' failed');
  process.exit(fail ? 1 : 0);
})().catch(async e => { console.error(e); await stopServer(); process.exit(1); });
