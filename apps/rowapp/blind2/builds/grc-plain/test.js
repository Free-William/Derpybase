// Playwright end-to-end tests for Bastion GRC. Run: node test.js
const { chromium } = require('playwright');
const path = require('path');
const assert = require('assert');

const URL = 'file://' + path.join(__dirname, 'index.html');
let passed = 0, failed = 0;

async function test(name, page, fn) {
  try { await fn(page); passed++; console.log('  ok   ' + name); }
  catch (e) { failed++; console.log('  FAIL ' + name + '\n       ' + e.message.split('\n')[0]); }
}
const txt = (page, sel) => page.locator(sel).first().innerText();

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ acceptDownloads: true });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('dialog', d => d.accept());
  await page.goto(URL);
  await page.evaluate(() => localStorage.clear());
  await page.reload();

  await test('dashboard KPIs reflect seed data', page, async p => {
    assert.strictEqual(await txt(p, '#kpi-open-risks'), '9');
    assert.strictEqual(await txt(p, '#kpi-high-risks'), '1');
    assert.strictEqual(await txt(p, '#kpi-issues'), '5');
    assert.strictEqual(await txt(p, '#kpi-overdue'), '2');
    assert.strictEqual(await txt(p, '#kpi-controls'), '4');
    assert.strictEqual(await txt(p, '#kpi-compliance'), '57%');
  });

  await test('heat maps render 25 cells each with correct counts', page, async p => {
    assert.strictEqual(await p.locator('[data-heat="inherent"] .cell').count(), 25);
    assert.strictEqual(await p.locator('[data-heat="residual"] .cell').count(), 25);
    // RSK-001 inherent L4 x I5
    assert.strictEqual(await txt(p, '[data-heat="inherent"] [data-cell="4-5"]'), '1');
    // RSK-002, RSK-009 residual... L2xI3: RSK-002, RSK-005 -> 2
    assert.strictEqual(await txt(p, '[data-heat="residual"] [data-cell="2-3"]'), '2');
  });

  await test('clicking heat map cell drills into filtered risk register', page, async p => {
    await p.click('[data-heat="inherent"] [data-cell="4-5"]');
    await p.waitForSelector('#riskTable');
    assert.strictEqual(await p.locator('#riskTable tbody tr[data-id]').count(), 1);
    assert.strictEqual(await p.locator('#riskTable tbody tr[data-id]').getAttribute('data-id'), 'RSK-001');
    await p.click('#clearCell');
    assert.strictEqual(await p.locator('#riskTable tbody tr[data-id]').count(), 10);
  });

  await test('risk register search, category filter and sorting', page, async p => {
    await p.fill('#riskSearch', 'phishing');
    assert.strictEqual(await p.locator('#riskTable tbody tr[data-id]').count(), 1);
    await p.fill('#riskSearch', '');
    await p.selectOption('#riskCat', 'Cyber');
    assert.strictEqual(await p.locator('#riskTable tbody tr[data-id]').count(), 3);
    assert.match(await txt(p, '#riskCount'), /3 of 10/);
    await p.selectOption('#riskCat', '');
    // default sort is inherent desc: RSK-007 (20) and RSK-001 (20) on top
    const firstScore = await p.locator('#riskTable tbody tr').first().locator('td').nth(4).innerText();
    assert.match(firstScore, /20/);
    await p.click('#riskTable th[data-sort="id"]');
    assert.strictEqual(await p.locator('#riskTable tbody tr').first().getAttribute('data-id'), 'RSK-001');
    await p.click('#riskTable th[data-sort="id"]');
    assert.strictEqual(await p.locator('#riskTable tbody tr').first().getAttribute('data-id'), 'RSK-010');
  });

  await test('new risk form validates input', page, async p => {
    await p.click('#newRisk');
    await p.click('#saveRisk');
    assert.match(await txt(p, '#formErr'), /Title is required/);
    await p.fill('[name=title]', 'AI model leaks customer PII');
    await p.fill('[name=owner]', 'Hana Lindqvist');
    await p.selectOption('[name=likelihood]', '2');
    await p.selectOption('[name=impact]', '2');
    await p.selectOption('[name=residualL]', '3');
    await p.selectOption('[name=residualI]', '3');
    await p.click('#saveRisk');
    assert.match(await txt(p, '#formErr'), /cannot exceed inherent/);
  });

  await test('create risk with linked controls', page, async p => {
    await p.selectOption('[name=category]', 'Privacy');
    await p.selectOption('[name=likelihood]', '5');
    await p.selectOption('[name=impact]', '4');
    await p.selectOption('[name=controls]', ['CTL-003', 'CTL-008']);
    await p.click('#saveRisk');
    await p.waitForSelector('#dlg:not([open])', { state: 'attached' });
    const row = p.locator('#riskTable tr[data-id="RSK-011"]');
    assert.strictEqual(await row.count(), 1);
    assert.match(await row.innerText(), /AI model leaks customer PII/);
    assert.match(await row.innerText(), /Critical/);
  });

  await test('risk detail shows controls and edit updates residual rating', page, async p => {
    await p.click('#riskTable tr[data-id="RSK-011"]');
    const dlg = p.locator('#dlg');
    assert.match(await dlg.innerText(), /CTL-003/);
    assert.match(await dlg.innerText(), /Annual privacy awareness training/);
    await p.click('#editRisk');
    await p.selectOption('[name=residualL]', '1');
    await p.selectOption('[name=residualI]', '2');
    await p.click('#saveRisk');
    const res = await p.locator('#riskTable tr[data-id="RSK-011"] td').nth(5).innerText();
    assert.match(res, /Low/);
  });

  await test('data persists across reload', page, async p => {
    await p.reload();
    await p.click('nav button[data-view="risks"]');
    assert.strictEqual(await p.locator('#riskTable tr[data-id="RSK-011"]').count(), 1);
    await p.click('nav button[data-view="dashboard"]');
    assert.strictEqual(await txt(p, '#kpi-open-risks'), '10');
  });

  await test('delete risk', page, async p => {
    await p.click('nav button[data-view="risks"]');
    await p.click('#riskTable tr[data-id="RSK-011"]');
    await p.click('#delRisk');
    assert.strictEqual(await p.locator('#riskTable tr[data-id="RSK-011"]').count(), 0);
  });

  await test('CSV export downloads risk register', page, async p => {
    const [dl] = await Promise.all([p.waitForEvent('download'), p.click('#exportRisks')]);
    assert.strictEqual(dl.suggestedFilename(), 'risk-register.csv');
    const fs = require('fs');
    const content = fs.readFileSync(await dl.path(), 'utf8');
    assert.match(content.split('\n')[0], /^id,title,category/);
    assert.strictEqual(content.trim().split('\n').length, 11);
  });

  await test('compliance view shows framework scores and statuses', page, async p => {
    await p.click('nav button[data-view="compliance"]');
    assert.strictEqual(await txt(p, '[data-fw="ISO27001"] .fw-score'), '63%');
    assert.strictEqual(await txt(p, '[data-fw="SOX"] .fw-score'), '70%');
    assert.strictEqual(await txt(p, '[data-fw="GDPR"] .fw-score'), '38%');
    assert.strictEqual(await p.locator('[data-fw="GDPR"] [data-req-status]:text-is("Gap")').count(), 1);
  });

  await test('control test result recalculates compliance', page, async p => {
    await p.click('nav button[data-view="controls"]');
    await p.click('[data-test="CTL-004"]');
    await p.selectOption('[name=eff]', 'Effective');
    await p.fill('[name=notes]', 'Sample of 25 servers fully patched');
    await p.click('#saveTest');
    assert.match(await p.locator('#controlTable tr[data-id="CTL-004"]').innerText(), /Effective/);
    await p.click('nav button[data-view="compliance"]');
    assert.strictEqual(await txt(p, '[data-fw="ISO27001"] .fw-score'), '75%');
    await p.click('nav button[data-view="dashboard"]');
    assert.strictEqual(await txt(p, '#kpi-controls'), '3');
  });

  await test('issues: overdue filter, create and close', page, async p => {
    await p.click('nav button[data-view="issues"]');
    assert.strictEqual(await p.locator('#issueTable tbody tr[data-id]').count(), 5);
    await p.selectOption('#issueStatus', 'overdue');
    assert.strictEqual(await p.locator('#issueTable tbody tr[data-id]').count(), 2);
    await p.selectOption('#issueStatus', 'active');
    await p.click('#newIssue');
    await p.click('#saveIssue');
    assert.match(await txt(p, '#formErr'), /required/);
    await p.fill('[name=title]', 'Vendor SOC 2 report expired');
    await p.fill('[name=owner]', 'Marcus Feldhaus');
    await p.selectOption('[name=risk]', 'RSK-002');
    await p.click('#saveIssue');
    assert.strictEqual(await p.locator('#issueTable tr[data-id="ISS-007"]').count(), 1);
    await p.click('[data-close="ISS-001"]');
    assert.strictEqual(await p.locator('#issueTable tr[data-id="ISS-001"]').count(), 0);
    await p.click('nav button[data-view="dashboard"]');
    assert.strictEqual(await txt(p, '#kpi-overdue'), '1');
    assert.strictEqual(await txt(p, '#kpi-issues'), '5');
  });

  await test('policies and third parties flag overdue reviews', page, async p => {
    await p.click('nav button[data-view="policies"]');
    assert.strictEqual(await p.locator('#policyTable tbody tr').count(), 6);
    assert.strictEqual(await p.locator('#policyTable .overdue').count(), 1);
    await p.click('nav button[data-view="vendors"]');
    assert.strictEqual(await p.locator('#vendorTable tbody tr').count(), 5);
    assert.strictEqual(await p.locator('#vendorTable .overdue').count(), 1);
  });

  await test('audit trail records actions and reset restores seed', page, async p => {
    await p.click('nav button[data-view="audit"]');
    const log = await txt(p, '#auditLog');
    for (const s of ['Created risk RSK-011', 'Deleted risk RSK-011', 'Control CTL-004 tested', 'Raised issue ISS-007', 'Closed issue ISS-001'])
      assert.ok(log.includes(s), 'missing audit entry: ' + s);
    await p.click('#resetData');
    await p.click('nav button[data-view="dashboard"]');
    assert.strictEqual(await txt(p, '#kpi-compliance'), '57%');
  });

  await test('no JavaScript errors', page, async () => {
    assert.deepStrictEqual(errors, []);
  });

  await browser.close();
  console.log(`\n${passed} passed, ${failed} failed`);
  process.exit(failed ? 1 : 0);
})();
