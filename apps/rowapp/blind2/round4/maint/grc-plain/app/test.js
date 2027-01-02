// Playwright end-to-end tests for Bastion GRC. Run: node test.js
const { chromium } = require('playwright');
const path = require('path');
const assert = require('assert');

const URL = 'file://' + path.join(__dirname, 'index.html');
let passed = 0, failed = 0;

async function test(name, page, fn) {
  try { await fn(page); passed++; console.log('  ok   ' + name); }
  catch (e) { failed++; console.log("  FAIL " + name + "\n       " + e.message.slice(0,300)); }
}
const TODAY_UTC = () => new Date().toISOString().slice(0,10) + 'T00:00:00Z';
const daysAgo = n => { const d = new Date(); d.setDate(d.getDate() - n); return d.toISOString().slice(0,10); };
const daysAhead = n => { const d = new Date(); d.setDate(d.getDate() + n); return d.toISOString().slice(0,10); };
const txt = (page, sel) => page.locator(sel).first().innerText();

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ acceptDownloads: true });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('dialog', d => d.accept());
  // fresh browser context: storage starts empty, so no clear/reload is needed
  await page.goto(URL);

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
    // T4: after conversion to 5x5, residual Medium risks sit at L3xI3: RSK-002, 003, 005, 007, 009
    assert.strictEqual(await txt(p, '[data-heat="residual"] [data-cell="3-3"]'), '5');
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
    await p.waitForSelector('#dlg:not([open])', { state: 'attached' });
    const res = await p.locator('#riskTable tr[data-id="RSK-011"] td').nth(5).innerText();
    assert.match(res, /Low/);
  });

  await test('data persists across reload', page, async p => {
    // localStorage writes are flushed asynchronously; give Chromium time before reloading
    await p.waitForTimeout(1500);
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
    await p.waitForSelector('#dlg:not([open])', { state: 'attached' });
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
    await p.selectOption('[name=validation]', 'Passed'); // T12: normal closure needs a passed validation test
    await p.click('#saveClose');
    assert.strictEqual(await p.locator('#issueTable tr[data-id="ISS-001"]').count(), 0);
    await p.click('nav button[data-view="dashboard"]');
    assert.strictEqual(await txt(p, '#kpi-overdue'), '1');
    assert.strictEqual(await txt(p, '#kpi-issues'), '5');
  });

  await test('policies and third parties flag overdue reviews', page, async p => {
    await p.click('nav button[data-view="policies"]');
    assert.strictEqual(await p.locator('#policyTable tbody tr').count(), 7); // POL-007 added for T9
    assert.strictEqual(await p.locator('#policyTable .overdue').count(), 1);
    await p.click('nav button[data-view="vendors"]');
    assert.strictEqual(await p.locator('#vendorTable tbody tr').count(), 5);
    assert.strictEqual(await p.locator('#vendorTable .overdue').count(), 1);
  });

  await test('T1 control CSV load: rejects, AC-01 conflict, idempotent reload, formats', page, async p => {
    const CSV = `control_id,control_name,framework_ref,owner_email,frequency,control_type,status,last_tested
AC-01,User access review,ISO27001-A.5.18,it-security@corp.example,Annual,Detective,Active,2026-03-15
AC-02,Joiner/mover/leaver process,ISO27001-A.5.16,hr-ops@corp.example,Quarterly,Preventive,Active,2026-06-30
AC-03,Privileged access approval,ISO27001-A.8.2,,Quarterly,Preventive,Active,2026-05-01
CM-01,Change approval before deployment,ISO27001-A.8.32,change-mgr@corp.example,Monthly,Preventive,Active,2026-07-31
CM-02,Emergency change retrospective review,ISO27001-A.8.32,change-mgr@corp.example,Monthly,Detective,Active,
BC-01,Backup restoration test,ISO27001-A.8.13,infra@corp.example,Semi-annual,Detective,Active,15/04/2026
BC-02,DR plan exercise,NIST-CSF-RC.RP.9,infra@corp.example,Annual,Corrective,Active,2025-11-20
FN-01,Three-way invoice match,SOX-FIN-04,ap-lead@corp.example,Monthly,Preventive,Active,2026-08-31
FN-02,Journal entry review,SOX-FIN-07,controller@corp.example,Monthly,Detective,Retired,2026-01-31
AC-02,Joiner/mover/leaver process,ISO27001-A.5.16,hr-ops@corp.example,Quarterly,Preventive,Active,2026-06-30
VM-01,Critical patch within 14 days,ISO27001-A.8.8,secops@corp.example,Continuous,Preventive,Active,2026-09-01
VM-02,Quarterly external pen test,ISO27001-A.8.8,secops@corp.example,quarterly,Detective,Active,2026-07-10
DP-01,Data retention schedule applied,GDPR-ART5-1E,dpo@corp.example,Annual,Preventive,Draft,2026-02-28`;
    await p.click('nav button[data-view="controls"]');
    const rowsBefore = await p.locator('#controlTable tbody tr').count();
    await p.fill('#importCsv', CSV);
    await p.click('#loadCsv');
    const rej = p.locator('#importResult table tbody tr');
    const rejText = await rej.allInnerTexts();
    assert.strictEqual(rejText.length, 3);
    assert.ok(rejText.some(t => /AC-03/.test(t) && /owner_email is blank/.test(t)));
    assert.ok(rejText.some(t => /BC-02/.test(t) && /not set up/.test(t)));
    assert.ok(rejText.some(t => /VM-01/.test(t) && /Continuous/.test(t)));
    const conflicts = await p.locator('.panel').first().innerText();
    assert.match(conflicts, /AC-01/); assert.match(conflicts, /Quarterly/); assert.match(conflicts, /Annual/);
    assert.strictEqual(await p.locator('#controlTable tr[data-id="AC-01"] td').nth(4).innerText(), 'Quarterly');
    assert.strictEqual(await p.locator('#controlTable tr[data-id="AC-02"]').count(), 1);
    assert.match(await p.locator('#controlTable tr[data-id="BC-01"]').innerText(), /15 April 2026/);
    assert.strictEqual(await p.locator('#controlTable tr[data-id="VM-02"] td').nth(4).innerText(), 'Quarterly');
    assert.match(await p.locator('#controlTable tr[data-id="FN-02"]').innerText(), /Retired/);
    assert.strictEqual(await p.locator('#controlTable tr[data-id="FN-02"] [data-test]').count(), 0);
    // reload same file: no new controls, no duplicate conflicts
    await p.fill('#importCsv', CSV);
    await p.click('#loadCsv');
    assert.strictEqual(await p.locator('#controlTable tbody tr').count(), rowsBefore + 8);
    assert.strictEqual(await p.locator('#controlTable tr[data-id="AC-02"]').count(), 1);
    assert.strictEqual(await p.locator('[data-keep]').count(), 1);
    // keep stored value resolves the conflict
    await p.click('[data-keep]');
    assert.strictEqual(await p.locator('#controlTable tr[data-id="AC-01"] td').nth(4).innerText(), 'Quarterly');
  });

  await test('T2 Ineffective test raises linked issue; Effective does not; correction keeps issue for review', page, async p => {
    const due = new Date(TODAY_UTC()); due.setUTCDate(due.getUTCDate()+30);
    await p.click('nav button[data-view="controls"]');
    const before = await p.locator('#issueTable').count();
    await p.click('[data-test="CTL-005"]');
    await p.selectOption('[name=eff]', 'Ineffective');
    await p.fill('[name=finding]', 'Revenue contract review skipped for 3 contracts');
    await p.click('#saveTest');
    await p.click('nav button[data-view="issues"]');
    await p.selectOption('#issueStatus', 'all');
    const row = p.locator('#issueTable tr', { hasText: 'Revenue contract review skipped' });
    assert.strictEqual(await row.count(), 1);
    const rowText = await row.innerText();
    assert.match(rowText, /Tobias Okonkwo/);
    assert.ok(rowText.includes(due.toISOString().slice(0,10)), 'due date should be 30 days out');
    // Effective test: no issue
    await p.click('nav button[data-view="controls"]');
    const issuesBefore = await p.evaluate(() => db.issues.length);
    await p.click('[data-test="CTL-006"]');
    await p.selectOption('[name=eff]', 'Effective');
    await p.click('#saveTest');
    assert.strictEqual(await p.evaluate(() => db.issues.length), issuesBefore);
    // Correct the Ineffective test on CTL-005 to Effective: issue stays open, flagged for review
    await p.click('#controlTable tr[data-id="CTL-005"]');
    assert.strictEqual(await p.locator('#dlg [data-correct]').count(), 1);
    await p.click('#dlg [data-correct]');
    await p.selectOption('[name=eff]', 'Effective');
    await p.fill('[name=reason]', 'Re-performed with full sample');
    await p.click('#dlg button[type=submit]');
    const st = await p.evaluate(() => { const i = db.issues.find(x => x.title.startsWith('Revenue contract review skipped')); return [i.status, !!i.reviewFlag, db.issues.some(x=>x.id===i.id)]; });
    assert.deepStrictEqual(st, ['Open', true, true]);
    assert.match(await p.locator('#dlg').innerText(), /corrected/);
    await p.click('#closeDlg');
  });

  await test('T3 My Overdue Issues counts my open past-due issues, incl. auto-raised ones', page, async p => {
    const yday = daysAgo(1), today = daysAgo(0);
    const mine = () => p.locator('#my-overdue-count').innerText();
    await p.click('nav button[data-view="dashboard"]');
    const base = parseInt(await mine(), 10);
    // manual issue assigned to me, due yesterday -> counted
    await p.click('nav button[data-view="issues"]');
    await p.click('#newIssue');
    await p.fill('[name=title]', 'T3 manual overdue');
    await p.fill('[name=owner]', await p.evaluate(() => db.me));
    await p.fill('[name=due]', yday);
    await p.click('#saveIssue');
    await p.click('nav button[data-view="dashboard"]');
    assert.strictEqual(parseInt(await mine(), 10), base + 1);
    // due today -> not overdue
    await p.click('nav button[data-view="issues"]');
    await p.click('#newIssue');
    await p.fill('[name=title]', 'T3 due today');
    await p.fill('[name=owner]', await p.evaluate(() => db.me));
    await p.fill('[name=due]', today);
    await p.click('#saveIssue');
    await p.click('nav button[data-view="dashboard"]');
    assert.strictEqual(parseInt(await mine(), 10), base + 1);
    // closed past-due issue -> not counted
    await p.click('nav button[data-view="issues"]');
    await p.click('#newIssue');
    await p.fill('[name=title]', 'T3 closed overdue');
    await p.fill('[name=owner]', await p.evaluate(() => db.me));
    await p.fill('[name=due]', yday);
    await p.click('#saveIssue');
    await p.click('[data-close="' + await p.evaluate(() => db.issues[db.issues.length-1].id) + '"]');
    await p.selectOption('[name=validation]', 'Passed');
    await p.click('#saveClose');
    await p.click('nav button[data-view="dashboard"]');
    assert.strictEqual(parseInt(await mine(), 10), base + 1);
    // panel matches the issues list filtered to mine + overdue
    await p.click('nav button[data-view="issues"]');
    await p.selectOption('#issueStatus', 'overdue');
    await p.click('#issueMine');
    assert.strictEqual(await p.locator('#issueTable tbody tr[data-id]').count(), base + 1);
    await p.click('nav button[data-view="dashboard"]');
    assert.strictEqual(await p.locator('#myOverdue tbody tr').count(), base + 1);
    // auto-raised issue (from an Ineffective test) owned by me and past due is counted
    await p.click('nav button[data-view="controls"]');
    await p.evaluate(() => { const c = db.controls.find(x => x.id === 'CTL-002'); c.owner = db.me; save(); });
    await p.waitForTimeout(500);
    await p.reload();
    await p.click('nav button[data-view="controls"]');
    await p.click('[data-test="CTL-002"]');
    await p.selectOption('[name=eff]', 'Ineffective');
    await p.fill('[name=finding]', 'T3 auto-raised past due');
    await p.fill('[name=date]', daysAgo(40));
    await p.click('#saveTest');
    await p.evaluate(d => { const i = db.issues.find(x => x.title === 'T3 auto-raised past due'); i.due = d; save(); }, daysAgo(2));
    await p.click('nav button[data-view="dashboard"]');
    assert.strictEqual(parseInt(await mine(), 10), base + 2);
  });

  await test('T4 5x5 scoring: new risk score and band, converted legacy risk, re-assessment flag and history', page, async p => {
    await p.click('nav button[data-view="risks"]');
    await p.click('#newRisk');
    await p.fill('[name=title]', 'T4 new 5x5 risk');
    await p.fill('[name=owner]', 'Hana Lindqvist');
    await p.click('#saveRisk');
    assert.match(await txt(p, '#formErr'), /Likelihood and impact are required/);
    await p.selectOption('[name=likelihood]', '4');
    await p.selectOption('[name=impact]', '5');
    assert.match(await txt(p, '#scoreHint'), /Inherent score 20 · Critical/);
    await p.click('#saveRisk');
    await p.waitForSelector('#dlg:not([open])', { state: 'attached' });
    const row = p.locator('#riskTable tr', { hasText: 'T4 new 5x5 risk' });
    assert.match(await row.innerText(), /20.*Critical|Critical.*20/);
    // legacy High risk converted to L4xI4 = 16, flagged, previous rating visible
    await p.click('#riskTable tr[data-id="RSK-002"]');
    const dlg = await p.locator('#dlg').innerText();
    assert.match(dlg, /L4 × I4 = 16/);
    assert.match(dlg, /Previous rating \(before 5x5\)\s*Inherent High · Residual Medium/);
    assert.match(dlg, /Needs re-assessment/);
    // band and flag filters
    await p.click('#closeDlg');
    await p.selectOption('#riskFlag', 'needs');
    assert.ok(await p.locator('#riskTable tbody tr[data-id="RSK-002"]').count() === 1);
    assert.ok(await p.locator('#riskTable tbody tr[data-id]', { hasText: 'T4 new 5x5 risk' }).count() === 0);
    await p.selectOption('#riskFlag', '');
    await p.selectOption('#riskBand', 'Critical');
    assert.ok(await p.locator('#riskTable tbody tr[data-id="RSK-001"]').count() === 1);
    assert.ok(await p.locator('#riskTable tbody tr[data-id="RSK-002"]').count() === 0);
    await p.selectOption('#riskBand', '');
    // owner saves a re-assessment: flag clears and the change is in history
    await p.click('#riskTable tr[data-id="RSK-002"]');
    await p.click('#editRisk');
    await p.selectOption('[name=likelihood]', '3');
    await p.click('#saveRisk');
    await p.waitForSelector('#dlg:not([open])', { state: 'attached' });
    assert.strictEqual(await p.locator('#riskTable tr[data-id="RSK-002"] .tag.overdue').count(), 0);
    assert.strictEqual(await p.evaluate(() => db.risks.find(r => r.id === 'RSK-002').needsReassess), false);
    await p.click('#riskTable tr[data-id="RSK-002"]');
    assert.match(await p.locator('#dlg').innerText(), /Re-assessed from L4 x I4/);
    await p.click('#closeDlg');
  });

  await test('T5 external auditor: read-only controls, no risks, internal notes hidden, access ends', page, async p => {
    await p.click('nav button[data-view="controls"]');
    await p.click('[data-test="CTL-007"]');
    await p.selectOption('[name=eff]', 'Effective');
    await p.fill('[name=notes]', 'SECRET-INTERNAL-NOTE');
    await p.check('[name=internal]');
    await p.click('#saveTest');
    await p.selectOption('#meSelect', 'External Auditor');
    assert.strictEqual(await p.locator('nav button[data-view="risks"]').isVisible(), false);
    assert.strictEqual(await p.locator('nav button[data-view="audit"]').isVisible(), false);
    assert.strictEqual(await p.locator('nav button[data-view="controls"]').isVisible(), true);
    assert.strictEqual(await p.locator('[data-test]').count(), 0);
    assert.strictEqual(await p.locator('#importCsv').count(), 0);
    await p.click('#controlTable tr[data-id="CTL-007"]');
    const d = await p.locator('#dlg').innerText();
    assert.ok(!d.includes('SECRET-INTERNAL-NOTE'), 'internal note must be hidden');
    assert.match(d, /Internal comment withheld/);
    assert.strictEqual(await p.locator('#dlg [data-correct]').count(), 0);
    await p.click('#closeDlg');
    await p.evaluate(() => riskDetail('RSK-001'));
    assert.strictEqual(await p.evaluate(() => document.querySelector('#dlg').open), false, 'risk link must be refused');
    // access end date passes: no login and no records
    await p.selectOption('#meSelect', 'Grace Whitlow');
    await p.evaluate(d => { db.users.find(u => u.role === 'external').accessEnds = d; save(); }, daysAgo(1));
    await p.selectOption('#meSelect', 'External Auditor');
    assert.match(await p.locator('#main').innerText(), /Access ended/);
    assert.strictEqual(await p.locator('#controlTable').count(), 0);
    assert.strictEqual(await p.locator('nav button:visible').count(), 0);
    // restore internal user; internal staff keep their access
    await p.evaluate(() => { db.users.find(u => u.role === 'external').accessEnds = '2027-01-31'; save(); });
    await p.selectOption('#meSelect', 'Grace Whitlow');
    assert.strictEqual(await p.locator('nav button[data-view="risks"]').isVisible(), true);
    assert.strictEqual(await p.locator('[data-test]').count() > 0, true);
  });

  await test('T6 policy exceptions: validation, two-step approval, rejection, expiry, reminder', page, async p => {
    const monthsAhead = n => { const d = new Date(); d.setUTCMonth(d.getUTCMonth() + n); return d.toISOString().slice(0,10); };
    await p.click('nav button[data-view="exceptions"]');
    await p.click('#newExc');
    await p.fill('[name=title]', 'Legacy SSO bypass for kiosk');
    await p.click('#saveExc');
    assert.match(await txt(p, '#formErr'), /justification is required/);
    await p.selectOption('[name=policy]', 'POL-002');
    await p.fill('[name=justification]', 'Kiosks cannot run the agent');
    await p.fill('[name=compensating]', 'Kiosk session recording');
    await p.fill('[name=expiry]', monthsAhead(9));
    await p.click('#saveExc');
    assert.match(await txt(p, '#formErr'), /cannot be more than 6 months/);
    await p.fill('[name=expiry]', monthsAhead(5));
    await p.click('#saveExc');
    await p.waitForSelector('#dlg:not([open])', { state: 'attached' });
    await p.selectOption('#excStatus', 'pending');
    assert.strictEqual(await p.locator('#excTable tr[data-id="EXC-001"] .tag').innerText(), 'Pending policy owner');
    // policy owner (Priya) approves; then CISO (Dana) approves
    await p.selectOption('#meSelect', 'Priya Nandakumar');
    await p.click('#excTable tr[data-id="EXC-001"]');
    await p.click('#approveExc');
    await p.click('nav button[data-view="exceptions"]');
    assert.strictEqual(await p.evaluate(() => db.exceptions.find(e => e.id === 'EXC-001').status), 'Pending CISO');
    await p.selectOption('#meSelect', 'Dana Reyes');
    await p.click('#excTable tr[data-id="EXC-001"]');
    await p.click('#approveExc');
    await p.selectOption('#excStatus', 'active');
    assert.strictEqual(await p.locator('#excTable tr[data-id="EXC-001"]').count(), 1);
    // rejection at policy owner step ends it, reason visible
    await p.selectOption('#meSelect', 'Grace Whitlow');
    await p.click('nav button[data-view="exceptions"]');
    await p.click('#newExc');
    await p.selectOption('[name=policy]', 'POL-003');
    await p.fill('[name=title]', 'Marketing export without DPIA');
    await p.fill('[name=justification]', 'Campaign deadline');
    await p.fill('[name=compensating]', 'Manual review');
    await p.fill('[name=expiry]', monthsAhead(3));
    await p.click('#saveExc');
    await p.selectOption('#meSelect', 'Elena Vasquez-Hart');
    await p.selectOption('#excStatus', 'pending');
    await p.click('#excTable tr[data-id="EXC-002"]');
    await p.click('#rejectExc');
    assert.strictEqual(await p.evaluate(() => db.exceptions.find(e => e.id === 'EXC-002').status), 'Pending policy owner');
    await p.fill('#decReason', 'No DPIA, not acceptable');
    await p.click('#rejectExc');
    await p.click('nav button[data-view="exceptions"]');
    await p.selectOption('#excStatus', 'rejected');
    await p.click('#excTable tr[data-id="EXC-002"]');
    assert.match(await p.locator('#dlg').innerText(), /No DPIA, not acceptable/);
    await p.click('#closeDlg');
    // expired approved exception leaves the active list
    await p.evaluate(d => { const e = db.exceptions.find(x => x.id === 'EXC-001'); e.expiry = d; save(); }, daysAgo(1));
    await p.click('nav button[data-view="dashboard"]');
    await p.click('nav button[data-view="exceptions"]');
    assert.strictEqual(await p.locator('#excTable tr[data-id="EXC-001"]').count(), 0);
    await p.selectOption('#excStatus', 'expired');
    assert.match(await p.locator('#excTable tr[data-id="EXC-001"]').innerText(), /Expired/);
    // approved exception expiring within 30 days gets a reminder to requester and policy owner
    await p.evaluate(d => { db.exceptions.push({id:'EXC-003', policyId:'POL-002', title:'Reminder check', justification:'x', compensating:'y', expiry:d, status:'Approved', requester:'Grace Whitlow', approvals:[], reminder:null}); save(); }, daysAhead(20));
    await p.click('nav button[data-view="dashboard"]');
    await p.click('nav button[data-view="exceptions"]');
    await p.selectOption('#excStatus', 'all');
    assert.match(await p.locator('#excTable tr[data-id="EXC-003"]').innerText(), /Reminder sent/);
    await p.click('#excTable tr[data-id="EXC-003"]');
    assert.match(await p.locator('#dlg').innerText(), /Grace Whitlow and Priya Nandakumar/);
    await p.click('#closeDlg');
  });

  await test('T7 six-month cap, Critical policies go straight to CISO, renewals follow new rule', page, async p => {
    const monthsAhead = n => { const d = new Date(); d.setUTCMonth(d.getUTCMonth() + n); return d.toISOString().slice(0,10); };
    // pre-change approved exception with 10 months left keeps its expiry
    await p.evaluate(d => { db.exceptions.push({id:'EXC-900', policyId:'POL-003', title:'Old rule exception', justification:'j', compensating:'c', expiry:d, status:'Approved', requester:'Grace Whitlow', requestedAt:'2026-03-01T00:00:00.000Z', approvals:[], reminder:null}); save(); }, monthsAhead(10));
    await p.click('nav button[data-view="exceptions"]');
    await p.selectOption('#excStatus', 'all');
    assert.match(await p.locator('#excTable tr[data-id="EXC-900"]').innerText(), /Approved/);
    // Critical policy (POL-001): no policy owner step, straight to CISO
    await p.click('#newExc');
    await p.selectOption('[name=policy]', 'POL-001');
    await p.fill('[name=title]', 'Critical policy exception');
    await p.fill('[name=justification]', 'Vendor cannot support it yet');
    await p.fill('[name=compensating]', 'Extra monitoring');
    await p.fill('[name=expiry]', monthsAhead(5));
    await p.click('#saveExc');
    await p.waitForSelector('#dlg:not([open])', { state: 'attached' });
    assert.strictEqual(await p.evaluate(() => db.exceptions.find(e => e.policyId === 'POL-001').status), 'Pending CISO');
    // the policy owner cannot approve it
    await p.selectOption('#meSelect', 'Priya Nandakumar');
    await p.click('nav button[data-view="exceptions"]');
    await p.selectOption('#excStatus', 'pending');
    await p.click('#excTable tr[data-id="EXC-901"]');
    assert.strictEqual(await p.locator('#approveExc').count(), 0);
    await p.click('#closeDlg');
    // the CISO can approve
    await p.selectOption('#meSelect', 'Dana Reyes');
    await p.click('nav button[data-view="exceptions"]');
    await p.selectOption('#excStatus', 'pending');
    await p.click('#excTable tr[data-id="EXC-901"]');
    await p.click('#approveExc');
    assert.strictEqual(await p.evaluate(() => db.exceptions.find(e => e.id === 'EXC-901').status), 'Approved');
    // renewal of the old exception: capped at 6 months and follows the new path
    await p.selectOption('#meSelect', 'Grace Whitlow');
    await p.click('nav button[data-view="exceptions"]');
    await p.selectOption('#excStatus', 'all');
    await p.click('#excTable tr[data-id="EXC-900"]');
    await p.click('#renewExc');
    await p.selectOption('[name=policy]', 'POL-003');
    await p.fill('[name=expiry]', monthsAhead(9));
    await p.click('#saveExc');
    assert.match(await txt(p, '#formErr'), /cannot be more than 6 months/);
    await p.fill('[name=expiry]', monthsAhead(6));
    await p.click('#saveExc');
    await p.waitForSelector('#dlg:not([open])', { state: 'attached' });
    const renewed = await p.evaluate(() => db.exceptions[db.exceptions.length - 1]);
    assert.strictEqual(renewed.renewalOf, 'EXC-900');
    assert.strictEqual(renewed.status, 'Pending policy owner');
    assert.strictEqual(await p.evaluate(() => db.exceptions.find(e => e.id === 'EXC-900').expiry), monthsAhead(10));
  });

  await test('T8 as-of report: owner history, last test on/before date, issues open on date, export, history frozen', page, async p => {
    await p.click('nav button[data-view="controls"]');
    await p.click('#controlTable tr[data-id="CTL-003"]');
    await p.fill('#newOwner', 'Owner Changed Today');
    await p.click('#saveOwner');
    await p.click('#closeDlg');
    await p.click('[data-test="CTL-006"]');
    await p.selectOption('[name=eff]', 'Ineffective');
    await p.fill('[name=date]', daysAgo(10));
    await p.fill('[name=finding]', 'T8 earlier failure');
    await p.click('#saveTest');
    await p.click('[data-test="CTL-006"]');
    await p.selectOption('[name=eff]', 'Effective');
    await p.click('#saveTest');
    await p.click('nav button[data-view="asof"]');
    const row = id => p.locator('#asofTable tr', { hasText: id }).first();
    await p.fill('#asOfDate', daysAgo(1));
    assert.match(await row('CTL-003').innerText(), /Elena Vasquez-Hart/);
    await p.fill('#asOfDate', daysAgo(0));
    assert.match(await row('CTL-003').innerText(), /Owner Changed Today/);
    // last test on or before a date ignores later tests
    await p.fill('#asOfDate', daysAgo(5));
    assert.match(await row('CTL-006').innerText(), new RegExp(daysAgo(10) + '[\\s\\S]*Ineffective'));
    assert.doesNotMatch(await row('CTL-006').innerText(), /\bEffective\b/, 'a later Effective test is not shown as of 5 days ago');
    // issue raised today is not open as of 5 days ago, but is open today
    assert.ok(!(await row('CTL-006').innerText()).match(/ISS-\d+/));
    await p.fill('#asOfDate', daysAgo(0));
    assert.match(await row('CTL-006').innerText(), /ISS-\d+/);
    // export
    await p.fill('#asOfDate', daysAgo(0));
    const [dl] = await Promise.all([p.waitForEvent('download'), p.click('#exportAsOf')]);
    assert.strictEqual(dl.suggestedFilename(), `controls-as-of-${daysAgo(0)}.csv`);
    // history on control record, and entries are frozen
    await p.click('nav button[data-view="controls"]');
    await p.click('#controlTable tr[data-id="CTL-003"]');
    assert.match(await p.locator('#dlg').innerText(), /owner[\s\S]*Elena Vasquez-Hart[\s\S]*Owner Changed Today/);
    await p.click('#closeDlg');
    assert.strictEqual(await p.evaluate(() => Object.isFrozen(db.history[0])), true);
  });

  await test('T9 mainframe extended exception to 31 May 2028 with board approval, marked and scheduled', page, async p => {
    const far = '2028-05-31';
    await p.click('nav button[data-view="exceptions"]');
    await p.click('#newExc');
    await p.selectOption('[name=policy]', 'POL-007');
    await p.fill('[name=title]', 'Legacy mainframe cannot encrypt at rest');
    await p.fill('[name=justification]', 'Platform cannot support encryption until decommission');
    await p.fill('[name=compensating]', 'Physical access control and quarterly review');
    await p.fill('[name=expiry]', far);
    await p.check('[name=extended]');
    await p.fill('[name=system]', 'Legacy mainframe');
    await p.fill('[name=boardDate]', '2026-11-20');
    await p.fill('[name=minutes]', 'BRC-2026-11 item 4');
    await p.click('#saveExc');
    await p.waitForSelector('#dlg:not([open])', { state: 'attached' });
    const ext = await p.evaluate(() => db.exceptions.find(e => e.extended));
    assert.strictEqual(ext.expiry, far);
    assert.strictEqual(ext.status, 'Approved');
    assert.strictEqual(ext.extended.minutesRef, 'BRC-2026-11 item 4');
    // marked in the list and on the policy record; tasks scheduled quarterly
    await p.click('nav button[data-view="exceptions"]');
    await p.selectOption('#excStatus', 'all');
    assert.match(await p.locator('#excTable tr', { hasText: 'Legacy mainframe cannot encrypt' }).innerText(), /EXTENDED/);
    assert.match(await p.locator('#extReport').innerText(), /Board Risk Committee[\s\S]*BRC-2026-11 item 4/);
    assert.ok(await p.evaluate(() => db.tasks.length) >= 6);
    await p.click('nav button[data-view="policies"]');
    assert.match(await p.locator('#policyTable tr', { hasText: 'POL-007' }).innerText(), /Extended exception/);
    // other exceptions are still capped at 6 months, and extended is only for the mainframe
    await p.click('nav button[data-view="exceptions"]');
    await p.click('#newExc');
    await p.selectOption('[name=policy]', 'POL-007');
    await p.fill('[name=title]', 'Other system extension');
    await p.fill('[name=justification]', 'x');
    await p.fill('[name=compensating]', 'y');
    await p.fill('[name=expiry]', '2027-06-30');
    await p.check('[name=extended]');
    await p.fill('[name=system]', 'Payroll');
    await p.fill('[name=boardDate]', '2026-11-20');
    await p.fill('[name=minutes]', 'x');
    await p.click('#saveExc');
    assert.match(await txt(p, '#formErr'), /only allowed for the Legacy mainframe/);
    await p.fill('[name=system]', 'Legacy mainframe');
    await p.fill('[name=expiry]', '2028-06-30');
    await p.click('#saveExc');
    assert.match(await txt(p, '#formErr'), /cannot run beyond 2028-05-31/);
    await p.click('#cancelDlg');
  });

  await test('T10 US SOX test needs reviewer sign-off; others are final at once', page, async p => {
    await p.click('nav button[data-view="controls"]');
    // scope CTL-005 as US SOX, CTL-002 as EU SOX
    await p.click('#controlTable tr[data-id="CTL-005"]');
    await p.selectOption('#scopeBu', 'US'); await p.check('#scopeSox'); await p.click('#saveScope');
    await p.click('#closeDlg');
    await p.click('#controlTable tr[data-id="CTL-002"]');
    await p.selectOption('#scopeBu', 'EU'); await p.check('#scopeSox'); await p.click('#saveScope');
    await p.click('#closeDlg');
    // tester records a US SOX test: pending, control result unchanged
    await p.selectOption('#meSelect', 'Priya Nandakumar');
    await p.click('[data-test="CTL-005"]');
    await p.selectOption('[name=eff]', 'Partially Effective');
    await p.click('#saveTest');
    assert.strictEqual(await p.evaluate(() => db.controls.find(c => c.id === 'CTL-005').effectiveness), 'Effective');
    assert.strictEqual(await p.evaluate(() => db.tests.filter(t => t.controlId === 'CTL-005').slice(-1)[0].status), 'Pending review');
    await p.click('#controlTable tr[data-id="CTL-005"]');
    assert.strictEqual(await p.locator('[data-signoff]').count(), 0, 'tester cannot sign off');
    assert.match(await p.locator('#dlg').innerText(), /Pending review/);
    await p.click('#closeDlg');
    // reviewer signs off: result changes, name and date recorded
    await p.selectOption('#meSelect', 'Sam Okafor');
    await p.click('nav button[data-view="controls"]');
    await p.click('#controlTable tr[data-id="CTL-005"]');
    await p.click('[data-signoff]');
    const signed = await p.evaluate(() => db.tests.filter(t => t.controlId === 'CTL-005').slice(-1)[0]);
    assert.strictEqual(signed.status, 'Final');
    assert.strictEqual(signed.signedOffBy, 'Sam Okafor');
    assert.ok(signed.signedOffAt);
    assert.strictEqual(await p.evaluate(() => db.controls.find(c => c.id === 'CTL-005').effectiveness), 'Partially Effective');
    await p.click('#closeDlg');
    // reject path: returned to tester with comment
    await p.selectOption('#meSelect', 'Priya Nandakumar');
    await p.click('nav button[data-view="controls"]');
    await p.click('[data-test="CTL-005"]');
    await p.selectOption('[name=eff]', 'Ineffective');
    await p.fill('[name=finding]', 'Second review case');
    await p.click('#saveTest');
    await p.selectOption('#meSelect', 'Sam Okafor');
    await p.click('nav button[data-view="controls"]');
    await p.click('#controlTable tr[data-id="CTL-005"]');
    await p.fill('#reviewComment', 'Sample size too small');
    await p.click('[data-reject]');
    await p.click('#closeDlg');
    await p.selectOption('#meSelect', 'Priya Nandakumar');
    await p.click('nav button[data-view="controls"]');
    await p.click('#controlTable tr[data-id="CTL-005"]');
    assert.match(await p.locator('#dlg').innerText(), /Returned[\s\S]*Sample size too small/);
    await p.click('#closeDlg');
    // non-SOX control (CTL-006, Global) is final immediately; EU SOX (CTL-002) too
    await p.click('[data-test="CTL-006"]');
    await p.selectOption('[name=eff]', 'Effective');
    await p.click('#saveTest');
    assert.strictEqual(await p.evaluate(() => db.tests.filter(t => t.controlId === 'CTL-006').slice(-1)[0].status), 'Final');
    await p.click('[data-test="CTL-002"]');
    await p.selectOption('[name=eff]', 'Effective');
    await p.click('#saveTest');
    assert.strictEqual(await p.evaluate(() => db.tests.filter(t => t.controlId === 'CTL-002').slice(-1)[0].status), 'Final');
    await p.selectOption('#meSelect', 'Grace Whitlow');
  });

  await test('T11 Inactive split into lifecycle and audit scope; unclear ones go to review', page, async p => {
    await p.click('nav button[data-view="controls"]');
    await p.evaluate(() => {
      const base = {type:'Corrective', frequency:'Annual', effectiveness:'Effective', lastTest:'', bu:'Global', tags:[]};
      db.controls.push(Object.assign({id:'LEG-01', name:'Legacy DR drill', owner:'Grace Whitlow', status:'Inactive', lastChangedBy:'Grace Whitlow'}, base));
      db.controls.push(Object.assign({id:'LEG-02', name:'Retired backup check', owner:'Priya Nandakumar', status:'Inactive', lastChangedBy:'Priya Nandakumar'}, base));
      db.controls.push(Object.assign({id:'LEG-03', name:'Unclear control', owner:'Hana Lindqvist', status:'Inactive', lastChangedBy:'Someone Unknown'}, base));
      migrateInactive(db); save();
    });
    await p.click('nav button[data-view="dashboard"]');
    await p.click('nav button[data-view="controls"]');
    const st = await p.evaluate(() => ['LEG-01','LEG-02','LEG-03'].map(id => { const c = db.controls.find(x => x.id === id); return [c.status, c.inScope, !!c.needsDecision]; }));
    assert.deepStrictEqual(st, [['Active', false, false], ['Retired', false, false], ['Draft', false, true]]);
    assert.strictEqual(await p.evaluate(() => db.history.filter(h => h.controlId === 'LEG-01' && h.from === 'Inactive' && h.to === 'Active').length), 1);
    // retired not offered for tests; active out-of-scope still offered
    assert.strictEqual(await p.locator('[data-test="LEG-02"]').count(), 0);
    assert.strictEqual(await p.locator('[data-test="LEG-01"]').count(), 1);
    // filters
    await p.selectOption('#lifeFilter', 'Retired');
    assert.ok(await p.locator('#controlTable tr[data-id="LEG-02"]').count() === 1);
    assert.ok(await p.locator('#controlTable tr[data-id="LEG-01"]').count() === 0);
    await p.selectOption('#lifeFilter', '');
    await p.selectOption('#scopeFilter', 'out');
    assert.ok(await p.locator('#controlTable tr[data-id="CTL-001"]').count() === 0);
    assert.ok(await p.locator('#controlTable tr[data-id="LEG-01"]').count() === 1);
    await p.selectOption('#scopeFilter', '');
    // review list: decide the unclear one
    await p.click('[data-life="LEG-03"][data-val="Active|true"]');
    assert.deepStrictEqual(await p.evaluate(() => { const c = db.controls.find(x => x.id === 'LEG-03'); return [c.status, c.inScope, !!c.needsDecision]; }), ['Active', true, false]);
    assert.strictEqual(await p.locator('[data-life]').count(), 0);
  });

  await test('T12 decommissioned closure needs evidence and compliance lead; committee accepts or reopens', page, async p => {
    await p.click('nav button[data-view="issues"]');
    await p.selectOption('#issueStatus', 'all');
    await p.click('[data-close="ISS-003"]');
    await p.selectOption('[name=validation]', 'Not recorded');
    await p.click('#saveClose');
    assert.match(await txt(p, '#formErr'), /passed validation test/);
    await p.selectOption('[name=reason]', 'decom');
    await p.click('#saveClose');
    assert.match(await txt(p, '#formErr'), /evidence must be attached/);
    await p.fill('[name=evidence]', 'Decommission certificate DC-2026-014');
    await p.click('#saveClose');
    assert.match(await txt(p, '#formErr'), /Only the compliance lead/);
    await p.click('#cancelDlg');
    await p.selectOption('#meSelect', 'Olu Adeyemi');
    await p.click('nav button[data-view="issues"]');
    await p.selectOption('#issueStatus', 'all');
    await p.click('[data-close="ISS-003"]');
    await p.selectOption('[name=reason]', 'decom');
    await p.fill('[name=evidence]', 'Decommission certificate DC-2026-014');
    await p.click('#saveClose');
    assert.deepStrictEqual(await p.evaluate(() => { const i = db.issues.find(x => x.id === 'ISS-003'); return [i.status, i.closeReason, i.approver]; }), ['Closed', 'Asset Decommissioned', 'Olu Adeyemi']);
    // committee review list shows evidence, approver and closure date
    await p.selectOption('#meSelect', 'Risk Committee Chair');
    await p.click('nav button[data-view="issues"]');
    const row = p.locator('#committeeReview tr', { hasText: 'ISS-003' });
    const txtRow = await row.innerText();
    assert.match(txtRow, /DC-2026-014/); assert.match(txtRow, /Olu Adeyemi/);
    // reopen with comment
    await p.evaluate(() => { window.prompt = () => 'Evidence does not cover the system'; });
    await p.click('[data-reopen="ISS-003"]');
    assert.deepStrictEqual(await p.evaluate(() => { const i = db.issues.find(x => x.id === 'ISS-003'); return [i.status, i.closeReason, (i.history||[]).some(h => /Evidence does not cover/.test(h.text))]; }), ['Open', null, true]);
    await p.selectOption('#meSelect', 'Grace Whitlow');
  });

  await test('T13 HR feed: hand-entered owner kept and queued; blank or agreeing rows load', page, async p => {
    await p.click('nav button[data-view="controls"]');
    await p.click('#controlTable tr[data-id="AC-02"]');
    await p.fill('#newOwner', 'Manual Owner Person');
    await p.click('#saveOwner');
    await p.click('#closeDlg');
    await p.evaluate(() => { db.controls.find(c => c.id === 'CTL-011').owner = ''; save(); });
    await p.click('nav button[data-view="dashboard"]');
    await p.click('nav button[data-view="controls"]');
    await p.fill('#hrFeed', 'control_id,owner_email\nAC-02,hr-ops@corp.example\nCTL-011,Priya Nandakumar\nCTL-006,Tobias Okonkwo');
    await p.click('#loadHr');
    assert.strictEqual(await p.evaluate(() => db.controls.find(c => c.id === 'AC-02').owner), 'Manual Owner Person');
    assert.strictEqual(await p.evaluate(() => db.controls.find(c => c.id === 'CTL-011').owner), 'Priya Nandakumar');
    const panel = await p.locator('.panel', { hasText: 'Conflicts to decide' }).innerText();
    assert.match(panel, /Manual Owner Person/); assert.match(panel, /hr-ops@corp.example/);
    assert.match(panel, /set by hand by Grace Whitlow/); assert.match(panel, /HR feed/);
    // resolving records who decided and when
    await p.locator('tr', { hasText: 'AC-02' }).locator('[data-keep]').click();
    const k = await p.evaluate(() => db.conflicts.filter(x => x.controlId === 'AC-02' && x.field === 'owner').slice(-1)[0]);
    assert.strictEqual(k.resolved.by, 'Grace Whitlow');
    assert.ok(k.resolved.at);
    assert.strictEqual(await p.evaluate(() => db.controls.find(c => c.id === 'AC-02').owner), 'Manual Owner Person');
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
