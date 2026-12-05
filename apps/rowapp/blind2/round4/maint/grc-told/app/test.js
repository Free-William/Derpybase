const { chromium } = require('playwright');
const path = require('path');
const assert = require('assert');

const URL = 'file://' + path.join(__dirname, 'index.html');
let passed = 0, failed = 0;
async function t(name, fn) {
  try { await fn(); passed++; console.log('PASS ' + name); }
  catch (e) { failed++; console.log('FAIL ' + name + '\n  ' + (e && e.stack || e)); }
}
const fieldRow = (page, f) => page.locator(`#detail tr[data-field="${f}"]`);
const fieldVal = async (page, f) => (await fieldRow(page, f).locator('.v').innerText()).trim();

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(URL);
  await page.evaluate(() => window.grc.reset());

  const tab = n => page.click(`nav button[data-tab="${n}"]`);
  const open = async (entity, id) => { await tab(entity); await page.click(`tr[data-open="${id}"]`); };

  await t('dashboard renders seeded data', async () => {
    assert.strictEqual(await page.textContent('#kpi-risks'), '6');
    assert.strictEqual(await page.textContent('#kpi-conflicts'), '1');
    assert.strictEqual(await page.textContent('#kpi-held'), '3');
    assert.strictEqual(await page.textContent('#kpi-drift'), '1');
  });

  await t('seeded values outside declared lists are held with a reason, not stored', async () => {
    await open('risk', 'RSK-006');
    assert.strictEqual(await fieldVal(page, 'category'), 'no accepted value');
    assert.strictEqual(await fieldVal(page, 'status'), 'no accepted value');
    assert.match(await fieldRow(page, 'category').innerText(), /Held value "Cyber".*not in the declared list/);
    await tab('review');
    const held = page.locator('[data-held]');
    const txt = await page.locator('#main').innerText();
    assert.match(txt, /RSK-006 · category = "Cyber"/);
    assert.match(txt, /RSK-006 · status = "Pending review"/);
    assert.match(txt, /CTL-005 · code = "ISO27001-A.5.99"/);
    assert.strictEqual(await held.count(), 3);
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.risk['RSK-006'].f.category, undefined);
  });

  await t('every stored value records source and time learned', async () => {
    const S = await page.evaluate(() => window.grc.fold());
    for (const e of Object.keys(S.rec)) for (const id in S.rec[e]) for (const f in S.rec[e][id].f) {
      const v = S.rec[e][id].f[f];
      assert.ok(v.src && v.src.kind && v.src.name, `${id}.${f} has source`);
      assert.ok(['person', 'import', 'automation'].includes(v.src.kind));
      assert.ok(typeof v.at === 'number' && v.at > 0, `${id}.${f} has time`);
    }
    await open('control', 'CTL-003');
    assert.match(await fieldRow(page, 'effectiveness').innerText(), /from automation: ControlMonitor nightly job · learned \d{4}-\d{2}-\d{2}/);
    await open('risk', 'RSK-002');
    assert.match(await fieldRow(page, 'owner').innerText(), /from import: Seed: 2026 risk workshop register/);
  });

  await t('seeded disagreement between sources is held as a conflict; current value stays', async () => {
    await open('risk', 'RSK-004');
    assert.strictEqual(await fieldVal(page, 'owner'), 'Henrik Solberg');
    assert.match(await fieldRow(page, 'owner').innerText(), /Conflict awaiting review: "Henrik Solberg".*vs "Grete Lindqvist" \(Seed: Org directory feed\)/);
  });

  await t('imported conflicting value does not silently win; invalid import value is held', async () => {
    await tab('import');
    await page.selectOption('#imp-entity', 'risk');
    await page.fill('#imp-src', 'Import: quarterly RCSA workbook');
    await page.fill('#imp-text', 'id,status,owner\nRSK-002,Treating,Ines Okafor\nRSK-005,Parked,Oluwaseun Brandt');
    await page.click('#imp-go');
    const msg = await page.textContent('#flash');
    assert.match(msg, /1 conflict/); assert.match(msg, /1 held/); assert.match(msg, /2 corroborated/);
    await open('risk', 'RSK-002');
    assert.strictEqual(await fieldVal(page, 'owner'), 'Mireille Achterberg');
    await open('risk', 'RSK-005');
    assert.strictEqual(await fieldVal(page, 'status'), 'Accepted');
    assert.match(await fieldRow(page, 'status').innerText(), /Held value "Parked" from Import: quarterly RCSA workbook/);
  });

  await t('a person resolves the conflict and the choice is recorded', async () => {
    await page.selectOption('#user', { index: 0 });
    await tab('review');
    const card = page.locator('[data-conflict]', { hasText: 'RSK-002' });
    await card.locator('tr', { hasText: 'Ines Okafor' }).locator('button').click();
    await open('risk', 'RSK-002');
    assert.strictEqual(await fieldVal(page, 'owner'), 'Ines Okafor');
    assert.match(await fieldRow(page, 'owner').innerText(), /from import: Import: quarterly RCSA workbook .* chosen in conflict review by Priya Nandakumar/);
  });

  await t('held value can be corrected to an allowed value by a person', async () => {
    await tab('review');
    const card = page.locator('[data-held]', { hasText: 'Parked' });
    await card.locator('select').selectOption('Treating');
    await card.locator('button.act').click();
    await open('risk', 'RSK-005');
    assert.strictEqual(await fieldVal(page, 'status'), 'Treating');
    assert.match(await fieldRow(page, 'status').innerText(), /Corrected held value "Parked"/);
  });

  await t('automation that disagrees with a person is held; automation may update its own value', async () => {
    await tab('control');
    await page.click('#run-bot');
    assert.match(await page.textContent('#flash'), /conflict, corroborated/);
    await open('control', 'CTL-004');
    assert.strictEqual(await fieldVal(page, 'effectiveness'), 'Effective');
    assert.match(await fieldRow(page, 'effectiveness').innerText(), /Conflict awaiting review/);
    await open('control', 'CTL-003'); // seeded: bot updated its own value
    assert.strictEqual(await fieldVal(page, 'effectiveness'), 'Partially Effective');
  });

  await t('stale edit by a person (someone changed it meanwhile) is held as a conflict', async () => {
    await open('finding', 'FND-002');
    // While the form is open, another source changes the value.
    await page.evaluate(() => window.grc.cmdImport('finding', 'Import: audit tracker', 'id,severity\nFND-002,High'));
    // That import itself disagreed with the person-entered value -> conflict. Resolve it via API for the setup.
    const cid = await page.evaluate(() => window.grc.fold().conflicts.find(c => c.rec === 'FND-002' && c.status === 'open').id);
    await page.evaluate((cid) => { document.querySelector('nav button[data-tab="review"]').click(); }, cid);
    await page.locator(`[data-conflict="${cid}"] tr`, { hasText: 'High' }).locator('button').click();
    // Now open the form, then have someone else edit it before saving.
    await open('finding', 'FND-002');
    await page.evaluate(() => window.grc.cmdEdit('finding', 'FND-002', 'severity', 'Critical'));
    await fieldRow(page, 'severity').locator('select').selectOption('Low');
    await fieldRow(page, 'severity').locator('button').click();
    assert.match(await page.textContent('#flash'), /held as a conflict/);
    assert.strictEqual(await fieldVal(page, 'severity'), 'Critical');
  });

  await t('a fresh person edit applies and keeps earlier value in history', async () => {
    await open('finding', 'FND-001');
    await fieldRow(page, 'due').locator('input').fill('2027-01-15');
    await fieldRow(page, 'due').locator('button').click();
    assert.strictEqual(await fieldVal(page, 'due'), '2027-01-15');
    assert.match(await fieldRow(page, 'due').innerText(), /1 earlier value/);
  });

  await t('value changed after sign-off stays visible beside the signed value', async () => {
    await open('risk', 'RSK-001'); // seeded sign-off, then import changed likelihood 3 -> 4
    assert.strictEqual(await fieldVal(page, 'likelihood'), '4');
    assert.match(await fieldRow(page, 'likelihood').innerText(), /Signed-off value: 3 .*→ current: 4/);
    assert.match(await page.textContent('#drift-badge'), /1 field/);
    // New sign-off, then change
    await open('risk', 'RSK-003');
    await page.fill('#so-note', 'Approved at risk committee');
    await page.click('#signoff');
    assert.strictEqual(await page.locator('[data-drift]').count(), 0);
    await fieldRow(page, 'impact').locator('select').selectOption('3');
    await fieldRow(page, 'impact').locator('button').click();
    assert.match(await fieldRow(page, 'impact').innerText(), /Signed-off value: 5 .*→ current: 3/);
    await tab('risk');
    assert.match(await page.locator('tr[data-open="RSK-003"]').innerText(), /changed since sign-off/);
  });

  await t('view as of an earlier moment shows earlier values and is read only', async () => {
    const log = await page.evaluate(() => window.grc.log());
    const signoff = log.find(e => e.type === 'signoff' && e.rec === 'RSK-001');
    const d = new Date(signoff.at); const p = n => String(n).padStart(2, '0');
    const local = `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
    await page.fill('#asof', local);
    await page.dispatchEvent('#asof', 'change');
    assert.ok(await page.isVisible('#asof-banner'));
    await open('risk', 'RSK-001');
    assert.strictEqual(await fieldVal(page, 'likelihood'), '3');
    assert.strictEqual(await page.locator('form.edit').count(), 0);
    await open('risk', 'RSK-002');
    assert.strictEqual(await fieldVal(page, 'owner'), 'Mireille Achterberg');
    await tab('review');
    assert.strictEqual(await page.locator('button[data-resolve]').count(), 0);
    await page.click('#live');
    await open('risk', 'RSK-002');
    assert.strictEqual(await fieldVal(page, 'owner'), 'Ines Okafor');
  });

  await t('creating a record through the UI stores provenance for each value', async () => {
    await tab('control');
    await page.fill('#create input[name="title"]', 'Change approval in deployment pipeline');
    await page.selectOption('#create select[name="code"]', 'SOX-ITGC-04');
    await page.fill('#create input[name="owner"]', 'Grete Lindqvist');
    await page.click('#create button[type="submit"]');
    assert.match(await page.textContent('#detail-title'), /CTL-006/);
    assert.match(await fieldRow(page, 'code').innerText(), /from person: Priya Nandakumar/);
  });

  await t('state persists across reload', async () => {
    await page.reload();
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.risk['RSK-002'].f.owner.value, 'Ines Okafor');
    assert.ok(S.rec.control['CTL-006']);
  });

  // ---- T1: control library load -------------------------------------------
  const LIB_CSV = [
    'control_id,control_name,framework_ref,owner_email,frequency,control_type,status,last_tested',
    'AC-01,User access review,ISO27001-A.5.18,it-security@corp.example,Annual,Detective,Active,2026-03-15',
    'AC-02,Joiner/mover/leaver process,ISO27001-A.5.16,hr-ops@corp.example,Quarterly,Preventive,Active,2026-06-30',
    'AC-03,Privileged access approval,ISO27001-A.8.2,,Quarterly,Preventive,Active,2026-05-01',
    'CM-01,Change approval before deployment,ISO27001-A.8.32,change-mgr@corp.example,Monthly,Preventive,Active,2026-07-31',
    'CM-02,Emergency change retrospective review,ISO27001-A.8.32,change-mgr@corp.example,Monthly,Detective,Active,',
    'BC-01,Backup restoration test,ISO27001-A.8.13,infra@corp.example,Semi-annual,Detective,Active,15/04/2026',
    'BC-02,DR plan exercise,NIST-CSF-RC.RP.9,infra@corp.example,Annual,Corrective,Active,2025-11-20',
    'FN-01,Three-way invoice match,SOX-FIN-04,ap-lead@corp.example,Monthly,Preventive,Active,2026-08-31',
    'FN-02,Journal entry review,SOX-FIN-07,controller@corp.example,Monthly,Detective,Retired,2026-01-31',
    'AC-02,Joiner/mover/leaver process,ISO27001-A.5.16,hr-ops@corp.example,Quarterly,Preventive,Active,2026-06-30',
    'VM-01,Critical patch within 14 days,ISO27001-A.8.8,secops@corp.example,Continuous,Preventive,Active,2026-09-01',
    'VM-02,Quarterly external pen test,ISO27001-A.8.8,secops@corp.example,quarterly,Detective,Active,2026-07-10',
    'DP-01,Data retention schedule applied,GDPR-ART5-1E,dpo@corp.example,Annual,Preventive,Draft,2026-02-28'
  ].join('\n');
  const loadLib = async () => { await tab('import'); await page.evaluate((csv) => {
    document.getElementById('lib-text').value = csv;
    document.getElementById('lib-go').click();
  }, LIB_CSV); };
  const ctlCount = () => page.evaluate(() => Object.keys(window.grc.fold().rec.control).length);

  await t('T1 setup: AC-01 created by hand with frequency Quarterly if missing', async () => {
    await page.evaluate(() => { if (!window.grc.fold().rec.control['AC-01']) window.grc.cmdEdit('control', 'AC-01', 'frequency', 'Quarterly'); });
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.control['AC-01'].f.frequency.value, 'Quarterly');
  });

  await t('T1 load: bad rows are rejected with reasons and not stored; AC-01 conflict is listed', async () => {
    await loadLib();
    const lib = await page.evaluate(() => window.grc.fold().libloads.slice(-1)[0]);
    const byRec = Object.fromEntries(lib.rejected.map(r => [r.rec, r.reason]));
    assert.match(byRec['AC-03'], /owner_email is blank/);
    assert.match(byRec['BC-02'], /NIST-CSF-RC\.RP\.9.*not set up/);
    assert.match(byRec['VM-01'], /frequency "Continuous"/);
    assert.strictEqual(lib.rejected.length, 3);
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.control['AC-03'], undefined);
    assert.strictEqual(S.rec.control['BC-02'], undefined);
    assert.strictEqual(S.rec.control['VM-01'], undefined);
    assert.strictEqual(S.rec.control['AC-01'].f.frequency.value, 'Quarterly');
    const c = lib.conflicts.find(x => x.rec === 'AC-01' && x.field === 'frequency');
    assert.ok(c, 'AC-01 frequency conflict listed');
    assert.strictEqual(c.current, 'Quarterly'); assert.strictEqual(c.incoming, 'Annual');
    assert.match(await page.textContent('#lib-result'), /AC-01/);
  });

  await t('T1 load: BC-01 date, VM-02 frequency, FN-02 retired, AC-02 created once', async () => {
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.control['BC-01'].f.last_tested.value, '2026-04-15');
    await open('control', 'BC-01');
    assert.match(await fieldRow(page, 'last_tested').innerText(), /15 April 2026/);
    assert.strictEqual(S.rec.control['VM-02'].f.frequency.value, 'Quarterly');
    assert.strictEqual(S.rec.control['FN-02'].f.status.value, 'Retired');
    assert.strictEqual(S.rec.control['AC-02'].f.owner.value, 'hr-ops@corp.example');
    assert.strictEqual(S.rec.control['DP-01'].f.status.value, 'Draft'); // T11 renamed Design to Draft
  });

  await t('T1 load: loading the same file again creates no new controls', async () => {
    const before = await ctlCount();
    await loadLib();
    assert.strictEqual(await ctlCount(), before);
    const lib = await page.evaluate(() => window.grc.fold().libloads.slice(-1)[0]);
    assert.strictEqual(lib.conflicts.filter(x => x.rec === 'AC-01').length, 1);
  });

  // ---- T2: Ineffective test raises an issue --------------------------------
  const issuesFor = (tid) => page.evaluate((tid) => Object.values(window.grc.fold().rec.issue).filter(i => i.f.test && i.f.test.value === tid).map(i => ({ id: i.id, status: i.f.status.value, owner: i.f.owner.value, due: i.f.due.value, control: i.f.control.value, review: i.f.review.value })), tid);
  const createTest = async (result, finding) => {
    await tab('test');
    await page.fill('#create input[name="control"]', 'CTL-001');
    await page.selectOption('#create select[name="result"]', result);
    await page.fill('#create input[name="date"]', '2026-12-04');
    await page.fill('#create input[name="tester"]', 'Priya Nandakumar');
    await page.fill('#create input[name="finding"]', finding);
    await page.click('#create button[type="submit"]');
    return (await page.textContent('#detail-title')).match(/TST-\d{3}/)[0];
  };

  await t('T2: Ineffective test with a finding raises an issue for the control owner, due 30 days out', async () => {
    const tid = await createTest('Ineffective', 'Two leavers still had admin rights');
    const iss = await issuesFor(tid);
    assert.strictEqual(iss.length, 1);
    assert.strictEqual(iss[0].control, 'CTL-001');
    assert.strictEqual(iss[0].owner, 'Tomasz Weller');
    assert.strictEqual(iss[0].due, '2027-01-03');
    assert.strictEqual(iss[0].status, 'Open');
    const S = await page.evaluate(() => window.grc.fold());
    assert.match(S.rec.issue[iss[0].id].f.title.value, /Two leavers still had admin rights/);
    assert.strictEqual(S.rec.test[tid].f.finding.value, 'Two leavers still had admin rights');
  });

  await t('T2: Effective test raises no issue', async () => {
    const before = await page.evaluate(() => Object.keys(window.grc.fold().rec.issue).length);
    const tid = await createTest('Effective', '');
    assert.strictEqual((await issuesFor(tid)).length, 0);
    assert.strictEqual(await page.evaluate(() => Object.keys(window.grc.fold().rec.issue).length), before);
  });

  await t('T2: Ineffective test corrected to Effective keeps its issue open and flags it for compliance', async () => {
    const tid = await createTest('Ineffective', 'Access review evidence missing');
    const [iss] = await issuesFor(tid);
    await tab('test');
    await page.click(`tr[data-open="${tid}"]`);
    await fieldRow(page, 'result').locator('select').selectOption('Effective');
    await fieldRow(page, 'result').locator('button').click();
    const [after] = await issuesFor(tid);
    assert.ok(after, 'issue not deleted');
    assert.strictEqual(after.id, iss.id);
    assert.strictEqual(after.status, 'Open');
    assert.strictEqual(after.review, 'For compliance review');
  });

  await t('T2: control record shows its test history and the issues raised from each test', async () => {
    await open('control', 'CTL-001');
    const txt = await page.locator('#main').innerText();
    assert.match(txt, /Test history/);
    assert.match(txt, /TST-\d{3}/);
    assert.match(txt, /ISS-\d{3} \(Open, for compliance review, assigned to Tomasz Weller/);
  });

  // ---- T3: My Overdue Issues panel -----------------------------------------
  const isoDays = (n) => page.evaluate((n) => { const d = new Date(); d.setDate(d.getDate() + n); const p = x => String(x).padStart(2, '0'); return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()); }, n);
  const createIssue = async ({ title, owner, due, status }) => {
    await tab('issue');
    await page.fill('#create input[name="title"]', title);
    await page.fill('#create input[name="control"]', 'CTL-002');
    await page.fill('#create input[name="owner"]', owner);
    await page.fill('#create input[name="due"]', due);
    await page.selectOption('#create select[name="status"]', status);
    await page.click('#create button[type="submit"]');
    return (await page.textContent('#detail-title')).match(/ISS-\d{3}/)[0];
  };
  const panelCount = async () => { await tab('dashboard'); return Number(await page.textContent('#kpi-my-overdue')); };

  await t('T3: manually created issue assigned to me with a past due date appears in My Overdue Issues', async () => {
    await page.selectOption('#user', { index: 0 }); // Priya Nandakumar
    const past = await isoDays(-5), today = await isoDays(0), yest = await isoDays(-1);
    const before = await panelCount();
    const id = await createIssue({ title: 'Manual overdue', owner: 'Priya Nandakumar', due: past, status: 'Open' });
    assert.strictEqual(await panelCount(), before + 1);
    assert.match(await page.textContent('#my-overdue'), new RegExp(id));
    // due today: not overdue; due yesterday: overdue; closed past due: not shown
    await createIssue({ title: 'Due today', owner: 'Priya Nandakumar', due: today, status: 'Open' });
    assert.strictEqual(await panelCount(), before + 1);
    await createIssue({ title: 'Due yesterday', owner: 'Priya Nandakumar', due: yest, status: 'Open' });
    assert.strictEqual(await panelCount(), before + 2);
    // closed through the Close action (T12): a new issue cannot be created already closed
    await createIssue({ title: 'Closed late', owner: 'Priya Nandakumar', due: past, status: 'Open' });
    await page.selectOption('#close-validation', 'Passed'); await page.click('#iss-close');
    assert.strictEqual(await panelCount(), before + 2);
  });

  await t('T3: auto-raised issue from a failed test shows in My Overdue Issues for its owner', async () => {
    await page.selectOption('#user', { index: 1 }); // Tomasz Weller, owner of CTL-001
    const before = await panelCount();
    await tab('test');
    await page.fill('#create input[name="control"]', 'CTL-001');
    await page.selectOption('#create select[name="result"]', 'Ineffective');
    await page.fill('#create input[name="date"]', await isoDays(-40));
    await page.fill('#create input[name="tester"]', 'Priya Nandakumar');
    await page.fill('#create input[name="finding"]', 'Late test');
    await page.click('#create button[type="submit"]');
    assert.strictEqual(await panelCount(), before + 1); // due 30 days after a test 40 days ago
    await page.selectOption('#user', { index: 0 });
  });

  await t('T3: panel count matches the overdue open issues shown when filtering the issues list', async () => {
    await page.selectOption('#user', { index: 0 });
    const n = await panelCount();
    await tab('issue');
    await page.selectOption('#iss-filter', 'mine');
    assert.strictEqual(await page.locator('tr[data-open]').count(), n);
    await page.selectOption('#iss-filter', 'overdue');
    const all = await page.locator('tr[data-open]').count();
    assert.ok(all >= n);
    await page.selectOption('#iss-filter', 'all');
  });

  // ---- T4: 5x5 likelihood x impact ----------------------------------------
  const fillRisk = async ({ title, L, I }) => {
    await tab('risk');
    await page.fill('#create input[name="title"]', title);
    if (L) await page.selectOption('#create select[name="likelihood"]', L); else await page.selectOption('#create select[name="likelihood"]', '');
    if (I) await page.selectOption('#create select[name="impact"]', I); else await page.selectOption('#create select[name="impact"]', '');
    await page.fill('#create input[name="owner"]', 'Priya Nandakumar');
    await page.fill('#create input[name="treatment"]', 'Test treatment');
    await page.click('#create button[type="submit"]');
  };
  const riskCount = () => page.evaluate(() => Object.keys(window.grc.fold().rec.risk).length);

  await t('T4: new risk with likelihood 4 and impact 5 scores 20 and is Critical', async () => {
    await fillRisk({ title: 'Five by four', L: '4', I: '5' });
    assert.match(await page.locator('#main').innerText(), /Score: 20 .*Band: Critical/);
  });

  await t('T4: a new risk without both likelihood and impact is refused', async () => {
    const before = await riskCount();
    await fillRisk({ title: 'Missing impact', L: '3', I: '' });
    assert.match(await page.textContent('#flash'), /Likelihood and impact are both required/);
    assert.strictEqual(await riskCount(), before);
  });

  await t('T4: risk register can be filtered by band and by Needs re-assessment', async () => {
    await page.evaluate(() => window.grc.cmdImport('risk', 'Legacy rating conversion', 'id,title,category,status,likelihood,impact,owner,assessment\nRSK-901,Converted High risk,Technology,Assessed,4,4,Priya Nandakumar,Needs re-assessment'));
    await tab('risk');
    await page.selectOption('#risk-filter', 'Critical');
    const crit = await page.locator('tr[data-open]').allInnerTexts();
    assert.ok(crit.some(x => /Five by four/.test(x) || /Critical/.test(x)));
    assert.ok(crit.every(x => /Critical/.test(x)), 'only Critical rows');
    await page.selectOption('#risk-filter', 'reassess');
    const flagged = await page.locator('tr[data-open]').allInnerTexts();
    assert.ok(flagged.length >= 1 && flagged.every(x => /RSK-9\d\d/.test(x)), 'only converted risks');
    await page.selectOption('#risk-filter', 'all');
  });

  await t('T4: a converted risk needs re-assessment; a person saving likelihood clears the flag and history keeps the old value', async () => {
    await tab('risk');
    await page.click('tr[data-open="RSK-901"]');
    assert.match(await page.locator('#main').innerText(), /Score: 16 .*Band: High/);
    assert.strictEqual(await fieldVal(page, 'assessment'), 'Needs re-assessment');
    await fieldRow(page, 'likelihood').locator('select').selectOption('3');
    await fieldRow(page, 'likelihood').locator('button').click();
    assert.strictEqual(await fieldVal(page, 'assessment'), 'Assessed');
    assert.match(await fieldRow(page, 'likelihood').innerText(), /1 earlier value/);
    assert.match(await page.locator('#main').innerText(), /Score: 12 .*Band: High/);
  });

  // ---- T6: policy exceptions with expiry and two-step approval ------------
  await page.evaluate(() => window.grc.cmdImport('policy', 'Policy register', 'id,title,owner,classification\nPOL-001,Encryption at rest,Tomasz Weller,Standard\nPOL-002,Privileged access,Tomasz Weller,Critical'));
  const excCount = () => page.evaluate(() => Object.keys(window.grc.fold().rec.exception).length);
  const fillExc = async ({ justification, compensating, expiry, policy = 'POL-001' }) => {
    await tab('exception');
    await page.fill('#create input[name="title"]', 'Legacy exception');
    await page.fill('#create input[name="policy"]', policy);
    await page.fill('#create input[name="justification"]', justification);
    await page.fill('#create input[name="compensating"]', compensating);
    await page.fill('#create input[name="expiry"]', expiry);
    await page.click('#create button[type="submit"]');
  };
  const approveAs = async (idx, action) => {
    await page.selectOption('#user', { index: idx });
    await page.click(action === 'approve' ? '#exc-approve' : '#exc-reject');
  };

  await t('T6: exception without a justification is refused', async () => {
    const before = await excCount();
    await fillExc({ justification: '', compensating: 'MFA on console', expiry: await isoDays(90) });
    assert.match(await page.textContent('#flash'), /business justification is required/);
    assert.strictEqual(await excCount(), before);
  });

  await t('T6: expiry more than 12 months away is refused', async () => {
    const before = await excCount();
    await fillExc({ justification: 'Vendor upgrade pending', compensating: 'MFA on console', expiry: await isoDays(400) });
    assert.match(await page.textContent('#flash'), /at most 6 months away/); // was 12 before T7's 1 July cap
    assert.strictEqual(await excCount(), before);
  });

  let exc1;
  await t('T6: exception goes to the policy owner, then the CISO, and is Approved only after both', async () => {
    await fillExc({ justification: 'Vendor upgrade pending', compensating: 'MFA on console', expiry: await isoDays(150) });
    exc1 = (await page.textContent('#detail-title')).match(/EXC-\d{3}/)[0];
    assert.match(await page.locator('#main').innerText(), /Awaiting policy owner/);
    await approveAs(0, 'approve'); // Priya is not the policy owner
    assert.match(await page.textContent('#flash'), /Only the policy owner/);
    await approveAs(1, 'approve'); // Tomasz, policy owner
    assert.match(await page.locator('#main').innerText(), /Awaiting CISO/);
    await approveAs(1, 'approve'); // not the CISO
    assert.match(await page.textContent('#flash'), /Only the CISO/);
    await approveAs(4, 'approve'); // Sofia, CISO
    assert.match(await page.locator('#main').innerText(), /Status: Approved/);
  });

  await t('T6: rejection at the owner step ends the exception and shows the reason', async () => {
    await fillExc({ justification: 'Short-term outage', compensating: 'Manual review', expiry: await isoDays(60) });
    const id = (await page.textContent('#detail-title')).match(/EXC-\d{3}/)[0];
    await page.selectOption('#user', { index: 1 });
    await page.click('#exc-reject');
    assert.match(await page.textContent('#flash'), /reason is required/);
    await page.fill('#exc-note', 'Compensating control not evidenced');
    await page.click('#exc-reject');
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.exception[id].f.stage.value, 'Rejected');
    assert.strictEqual(S.rec.exception[id].f.decision_note.value, 'Compensating control not evidenced');
    await page.selectOption('#user', { index: 4 });
    assert.match(await page.locator('#main').innerText(), /Compensating control not evidenced/);
    assert.strictEqual(await page.locator('#exc-approve').count(), 0);
  });

  await t('T6: an exception past its expiry shows as Expired and leaves the active list', async () => {
    const past = await isoDays(-1);
    await page.evaluate((past) => window.grc.cmdImport('exception', 'Legacy register', 'id,title,policy,justification,compensating,expiry,requester,stage\nEXC-900,Old exception,POL-001,Old reason,Old control,' + past + ',Priya Nandakumar,Approved'), past);
    await tab('exception');
    await page.selectOption('#exc-filter', 'expired');
    assert.match(await page.locator('#main').innerText(), /EXC-900[\s\S]*Expired/);
    await page.selectOption('#exc-filter', 'active');
    assert.strictEqual(await page.locator('tr[data-open="EXC-900"]').count(), 0);
    await page.selectOption('#exc-filter', 'all');
  });

  await t('T6: an exception expiring within 30 days shows that a reminder was sent', async () => {
    await fillExc({ justification: 'Interim fix', compensating: 'Daily log review', expiry: await isoDays(20) });
    const id = (await page.textContent('#detail-title')).match(/EXC-\d{3}/)[0];
    await page.selectOption('#user', { index: 1 }); await page.click('#exc-approve');
    await page.selectOption('#user', { index: 4 }); await page.click('#exc-approve');
    await page.reload(); // reminder job runs on load
    await tab('exception');
    await page.click(`tr[data-open="${id}"]`);
    assert.ok(await page.locator('#reminder-note').count() === 1, 'reminder shown');
    assert.match(await page.textContent('#reminder-note'), /reminder sent/);
  });

  // ---- T7: 6-month cap and CISO-only for Critical policies -----------------
  const isoMonths = (n) => page.evaluate((n) => { const d = new Date(); d.setMonth(d.getMonth() + n); const p = x => String(x).padStart(2, '0'); return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()); }, n);
  await page.evaluate(() => window.grc.cmdImport('policy', 'Policy register', 'id,title,owner,classification\nPOL-002,Privileged access,Tomasz Weller,Critical'));
  // Exception approved under the old rule, before 1 July, with 10 months left: keeps its expiry.
  const exp10 = await isoMonths(10);
  await page.evaluate((exp10) => window.grc.cmdImport('exception', 'Pre-July register', 'id,title,policy,justification,compensating,expiry,requester,stage\nEXC-950,Old rule exception,POL-001,Legacy,Legacy control,' + exp10 + ',Priya Nandakumar,Approved'), exp10);

  await t('T7: exception requested after 1 July with a 9-month expiry is refused; 6 months is accepted', async () => {
    const before = await excCount();
    await fillExc({ justification: 'Vendor upgrade', compensating: 'MFA', expiry: await isoMonths(9) });
    assert.match(await page.textContent('#flash'), /at most 6 months away/);
    assert.strictEqual(await excCount(), before);
    await fillExc({ justification: 'Vendor upgrade', compensating: 'MFA', expiry: await isoMonths(6) });
    assert.match(await page.locator('#main').innerText(), /Awaiting policy owner/);
  });

  await t('T7: exception against a Critical policy goes straight to the CISO; no one else can approve it', async () => {
    await fillExc({ justification: 'Privileged jump host', compensating: 'Session recording', expiry: await isoMonths(3), policy: 'POL-002' });
    assert.match(await page.locator('#main').innerText(), /Awaiting CISO/);
    await approveAs(1, 'approve'); // policy owner Tomasz
    assert.match(await page.textContent('#flash'), /Only the CISO/);
    await approveAs(0, 'approve'); // Priya
    assert.match(await page.textContent('#flash'), /Only the CISO/);
    await approveAs(4, 'approve'); // Sofia, CISO
    assert.match(await page.locator('#main').innerText(), /Status: Approved/);
  });

  await t('T7: non-critical policy still needs policy owner, then CISO', async () => {
    await fillExc({ justification: 'Interim', compensating: 'Review', expiry: await isoMonths(2), policy: 'POL-001' });
    assert.match(await page.locator('#main').innerText(), /Awaiting policy owner/);
  });

  await t('T7: an exception approved before 1 July keeps its expiry date', async () => {
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.exception['EXC-950'].f.expiry.value, exp10);
    assert.strictEqual(await page.evaluate(() => window.grc.fold().rec.exception['EXC-950'].f.stage.value), 'Approved');
  });

  await t('T7: renewing it caps the new expiry at 6 months and follows the new approval path', async () => {
    await tab('exception');
    await page.click('tr[data-open="EXC-950"]');
    await page.fill('#renew-date', await isoMonths(10));
    await page.click('#exc-renew');
    assert.match(await page.textContent('#flash'), /at most 6 months away/);
    await page.fill('#renew-date', await isoMonths(5));
    await page.click('#exc-renew');
    const id = (await page.textContent('#detail-title')).match(/EXC-\d{3}/)[0];
    assert.notStrictEqual(id, 'EXC-950');
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.exception[id].f.renews.value, 'EXC-950');
    assert.strictEqual(S.rec.exception[id].f.stage.value, 'Awaiting policy owner');
  });

  // ---- T8: control state as of a date, history and export -------------------
  const d10 = await isoDays(-10), d2 = await isoDays(-2), d5 = await isoDays(-5), yest = await isoDays(-1);
  await page.evaluate(([a, b]) => window.grc.cmdImport('test', 'Test log', 'id,control,result,date,tester,finding\nTST-901,CTL-002,Effective,' + a + ',Tester A,\nTST-902,CTL-002,Ineffective,' + b + ',Tester B,Late finding'), [d10, d2]);
  const reportAt = async (d) => { await tab('report'); await page.fill('#rep-date', d); await page.dispatchEvent('#rep-date', 'change'); return page.locator('#report').innerText(); };
  const rowFor = (txt, id) => txt.split('\n').find(l => l.startsWith(id + '\t') || l.startsWith(id + ' ')) || '';

  await t('T8: last test on or before the chosen date is shown; later tests are ignored', async () => {
    const txtNow = await reportAt(await isoDays(0));
    assert.match(rowFor(txtNow.replace(/\t/g, ' '), 'CTL-002'), /Ineffective \(/);
    const txtPast = await reportAt(d5);
    assert.match(rowFor(txtPast.replace(/\t/g, ' '), 'CTL-002'), new RegExp('Effective \\(' + d10));
    assert.doesNotMatch(rowFor(txtPast.replace(/\t/g, ' '), 'CTL-002'), /Ineffective/);
  });

  await t('T8: owner changed today: yesterday shows the previous owner, today shows the new one', async () => {
    await tab('control'); // acting user, set the owner by hand
    await page.evaluate(() => window.grc.cmdEdit('control', 'CTL-002', 'owner', 'Ama Oduya (Compliance Lead)'));
    const yesterday = await reportAt(yest);
    assert.match(yesterday, /CTL-002.*Tomasz Weller/);
    const today = await reportAt(await isoDays(0));
    assert.match(today, /CTL-002.*Ama Oduya/);
  });

  await t('T8: an issue opened after the chosen date is not counted as open at that date', async () => {
    await page.evaluate(() => window.grc.cmdImport('issue', 'Issue register', 'id,title,status,control,owner,due\nISS-950,Gap found today,Open,CTL-002,Ama Oduya,' + '2027-02-01'));
    const yesterdayTxt = await reportAt(yest);
    assert.doesNotMatch(rowFor(yesterdayTxt.replace(/\t/g, ' '), 'CTL-002'), /ISS-950/);
    const todayTxt = await reportAt(await isoDays(0));
    assert.match(rowFor(todayTxt.replace(/\t/g, ' '), 'CTL-002'), /ISS-950/);
  });

  await t('T8: control record shows every change with field, old and new value, user and time', async () => {
    await tab('control');
    await page.click('tr[data-open="CTL-002"]');
    const rowsTxt = await page.locator('#ctl-history').innerText();
    assert.match(rowsTxt, /owner\tTomasz Weller\tAma Oduya \(Compliance Lead\)\t[^\t]+\t\d{4}-\d{2}-\d{2} \d{2}:\d{2}/);
    assert.strictEqual(await page.locator('#ctl-history input, #ctl-history select, #ctl-history button').count(), 0);
  });

  await t('T8: the as-of report exports as CSV', async () => {
    await reportAt(await isoDays(0));
    const [dl] = await Promise.all([page.waitForEvent('download'), page.click('#rep-export')]);
    const fs = require('fs'); const out = path.join(__dirname, 'report-export-test.csv');
    await dl.saveAs(out);
    const csv = fs.readFileSync(out, 'utf8'); fs.unlinkSync(out);
    assert.match(csv, /"CTL-002"/); assert.match(csv, /Ama Oduya/);
  });

  // ---- T9: board-approved 18-month mainframe exception ----------------------
  await page.evaluate(() => window.grc.cmdImport('policy', 'Policy register', 'id,title,owner,classification\nPOL-003,Encryption at rest,Tomasz Weller,Critical'));
  const approvedOn = await isoDays(-30);
  let extId;
  await t('T9: a 6-month cap still refuses another long exception, even with board fields', async () => {
    await tab('exception');
    await page.fill('#create input[name="title"]', 'Other long exception');
    await page.fill('#create input[name="policy"]', 'POL-001');
    await page.fill('#create input[name="justification"]', 'Vendor');
    await page.fill('#create input[name="compensating"]', 'MFA');
    await page.fill('#create input[name="expiry"]', await isoMonths(9));
    await page.click('#create button[type="submit"]');
    assert.match(await page.textContent('#flash'), /at most 6 months away/);
  });

  await t('T9: the mainframe exception saves to 31 May 2028 with board approval, date and minutes', async () => {
    await tab('exception');
    await page.fill('#create input[name="title"]', 'Legacy mainframe encryption');
    await page.fill('#create input[name="policy"]', 'POL-003');
    await page.fill('#create input[name="justification"]', 'Platform cannot support encryption at rest; decommission in 18 months');
    await page.fill('#create input[name="compensating"]', 'Network isolation and quarterly checks');
    await page.fill('#create input[name="expiry"]', '2028-05-31');
    await page.fill('#create input[name="asset"]', 'Legacy mainframe');
    await page.fill('#create input[name="board_approval"]', 'Board Risk Committee');
    await page.fill('#create input[name="board_approved_on"]', approvedOn);
    await page.fill('#create input[name="board_minutes"]', 'BRC minutes item 4, 2026');
    await page.fill('#create input[name="conditions"]', 'Quarterly compensating-control checks');
    await page.click('#create button[type="submit"]');
    const id = (await page.textContent('#detail-title')).match(/EXC-\d{3}/)[0]; extId = id;
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.exception[id].f.expiry.value, '2028-05-31');
    assert.strictEqual(S.rec.exception[id].f.board_minutes.value, 'BRC minutes item 4, 2026');
    assert.match(await page.locator('#main').innerText(), /EXTENDED EXCEPTION/);
    assert.match(await page.locator('#main').innerText(), /Awaiting CISO/);
    await page.selectOption('#user', { index: 4 }); await page.click('#exc-approve');
    assert.match(await page.locator('#main').innerText(), /Status: Approved/);
  });

  await t('T9: the extension is marked in the exceptions list and on the policy record, and its checks are scheduled', async () => {
    await tab('exception');
    const row = await page.locator(`tr[data-open="${extId}"]`).innerText();
    assert.match(row, /EXTENDED/);
    await tab('policy');
    await page.click('tr[data-open="POL-003"]');
    assert.match(await page.locator('#main').innerText(), /Exceptions against this policy[\s\S]*EXTENDED/);
    await tab('exception');
    await page.click(`tr[data-open="${extId}"]`);
    const txt = await page.locator('#main').innerText();
    assert.match(txt, /Quarterly compensating-control check due/);
  });

  await t('T9: an extended or overridden report lists this exception with its approver and conditions', async () => {
    await tab('exception');
    await page.selectOption('#exc-filter', 'extended');
    const rows = await page.locator('tr[data-open]').count();
    assert.strictEqual(rows, 1);
    await page.click(`tr[data-open="${extId}"]`);
    const txt = await page.locator('#main').innerText();
    assert.match(txt, /approved by Board Risk Committee/);
    assert.match(txt, /Conditions: Quarterly compensating-control checks/);
  });

  // ---- T10: SOX controls in the US need an independent reviewer ------------
  await page.evaluate(() => window.grc.cmdEdit('control', 'CTL-001', 'bu', 'US'));
  const createTestOn = async (ctl, result, tester) => {
    await tab('test');
    await page.fill('#create input[name="control"]', ctl);
    await page.selectOption('#create select[name="result"]', result);
    await page.fill('#create input[name="date"]', await isoDays(0));
    await page.fill('#create input[name="tester"]', tester);
    await page.click('#create button[type="submit"]');
    return (await page.textContent('#detail-title')).match(/TST-\d{3}/)[0];
  };
  const testStatus = (tid) => page.evaluate((tid) => window.grc.fold().rec.test[tid].f.status.value, tid);
  const latest = () => page.evaluate(async () => document.getElementById('latest-result') && document.getElementById('latest-result').textContent);

  await open('control', 'CTL-001');
  const latestBeforeText = await latest();
  let usTest;
  await t('T10: a US SOX test saved as Effective is Pending review and does not change the latest result', async () => {
    await page.selectOption('#user', { index: 0 }); // Priya, the tester
    usTest = await createTestOn('CTL-001', 'Effective', 'Priya Nandakumar');
    assert.strictEqual(await testStatus(usTest), 'Pending review');
    assert.strictEqual(await page.evaluate(() => Object.values(window.grc.fold().rec.test).filter(x => x.f.control && x.f.control.value === 'CTL-001' && x.f.status && x.f.status.value === 'Pending review').length), 1);
    await open('control', 'CTL-001');
    assert.strictEqual(await latest(), latestBeforeText);
  });

  await t('T10: the tester and the control owner cannot sign off; a reviewer can, and the sign-off records name and date', async () => {
    await tab('test'); await page.click(`tr[data-open="${usTest}"]`);
    await page.fill('#rev-comment', '');
    await page.selectOption('#user', { index: 0 }); await page.click('#rev-approve');
    assert.match(await page.textContent('#flash'), /tester cannot/);
    await page.selectOption('#user', { index: 1 }); await page.click('#rev-approve');
    assert.match(await page.textContent('#flash'), /control owner cannot/);
    await page.selectOption('#user', { index: 2 }); await page.click('#rev-approve');
    assert.strictEqual(await testStatus(usTest), 'Final');
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.test[usTest].f.reviewer.value, 'Ama Oduya (Compliance Lead)');
    assert.match(S.rec.test[usTest].f.reviewed_on.value, /^\d{4}-\d{2}-\d{2}$/);
    await open('control', 'CTL-001');
    assert.strictEqual(await latest(), 'Effective');
  });

  await t('T10: a reviewer can return a test to the tester with a comment', async () => {
    const tid = await createTestOn('CTL-001', 'Ineffective', 'Priya Nandakumar');
    await tab('test'); await page.click(`tr[data-open="${tid}"]`);
    await page.selectOption('#user', { index: 2 });
    await page.click('#rev-reject');
    assert.match(await page.textContent('#flash'), /comment is required/);
    await page.fill('#rev-comment', 'Evidence attached does not cover the period');
    await page.click('#rev-reject');
    assert.strictEqual(await testStatus(tid), 'Returned to tester');
    assert.match(await page.locator('#main').innerText(), /Evidence attached does not cover the period/);
    // the tester corrects the result: back to review
    await page.selectOption('#user', { index: 0 });
    await fieldRow(page, 'result').locator('select').selectOption('Effective');
    await fieldRow(page, 'result').locator('button').click();
    assert.strictEqual(await testStatus(tid), 'Pending review');
  });

  await t('T10: non-SOX controls and SOX controls outside the US are final on save', async () => {
    assert.strictEqual(await testStatus(await createTestOn('CTL-004', 'Effective', 'Priya Nandakumar')), 'Final');
    assert.strictEqual(await testStatus(await createTestOn('CTL-006', 'Effective', 'Priya Nandakumar')), 'Final');
  });

  // ---- T11: lifecycle status separate from audit scope -----------------------
  await t('T11: existing controls show lifecycle status; old Operating and Design values map to Active and Draft', async () => {
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.control['CTL-001'].f.status.value, 'Active');
    assert.strictEqual(S.rec.control['CTL-005'].f.status.value, 'Draft');
  });

  await page.evaluate(() => {
    window.grc.cmdImport('control', 'Internal Audit scope review', 'id,status\nCTL-901,Inactive');
    window.grc.cmdImport('control', 'Compliance team retirement list', 'id,status\nCTL-902,Inactive');
    window.grc.cmdImport('control', 'Shared spreadsheet', 'id,status\nCTL-903,Inactive');
  });

  await t('T11: Inactive set by internal audit becomes Active and out of audit scope, history keeps the original', async () => {
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.control['CTL-901'].f.status.value, 'Active');
    assert.strictEqual(S.rec.control['CTL-901'].f.audit_scope.value, 'Out of scope');
    await open('control', 'CTL-901');
    assert.match(await page.locator('#main').innerText(), /Inactive \(stored as Active\)/);
  });

  await t('T11: Inactive set by compliance becomes Retired; unclear Inactive goes to the review queue', async () => {
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.control['CTL-902'].f.status.value, 'Retired');
    assert.ok(S.quarantine.some(q => q.status === 'held' && q.ev.rec === 'CTL-903' && q.ev.field === 'status' && q.ev.value === 'Inactive'), 'held for a person');
    assert.strictEqual(S.rec.control['CTL-903'] && S.rec.control['CTL-903'].f.status, undefined);
    await tab('review');
    assert.match(await page.locator('#main').innerText(), /CTL-903 · status = "Inactive"/);
  });

  await t('T11: lifecycle and audit scope can both be filtered in the controls list', async () => {
    await tab('control');
    await page.selectOption('#ctl-scope-filter', 'Out of scope');
    const scoped = await page.locator('tr[data-open]').allInnerTexts();
    assert.ok(scoped.some(x => /CTL-901/.test(x)));
    assert.ok(!scoped.some(x => /CTL-902/.test(x)));
    await page.selectOption('#ctl-scope-filter', 'all');
    await page.selectOption('#ctl-status-filter', 'Retired');
    const retired = await page.locator('tr[data-open]').allInnerTexts();
    assert.ok(retired.some(x => /CTL-902/.test(x)));
    assert.ok(!retired.some(x => /CTL-901/.test(x)));
    await page.selectOption('#ctl-status-filter', 'all');
  });

  // ---- T12: close as Asset Decommissioned, with evidence and committee review ----
  await page.evaluate(() => window.grc.cmdImport('issue', 'Issue register', 'id,title,status,control,owner,due\nISS-960,Old payroll server finding,Open,CTL-005,Mireille Achterberg,2027-01-01\nISS-961,Patch gap,Open,CTL-005,Mireille Achterberg,2027-01-01\nISS-962,Retired fileshare finding,Open,CTL-005,Mireille Achterberg,2027-01-01'));
  const openIssue = async (id) => { await tab('issue'); await page.selectOption('#iss-filter', 'all'); await page.click(`tr[data-open="${id}"]`); };
  const issStatus = (id) => page.evaluate((id) => window.grc.fold().rec.issue[id].f.status.value, id);

  await t('T12: closing as Asset Decommissioned without evidence is refused', async () => {
    await page.selectOption('#user', { index: 2 });
    await openIssue('ISS-960');
    await page.selectOption('#close-status', 'Closed – Asset Decommissioned');
    await page.click('#iss-close');
    assert.match(await page.textContent('#flash'), /evidence must be attached/);
    assert.strictEqual(await issStatus('ISS-960'), 'Open');
  });

  await t('T12: closing as Asset Decommissioned needs the compliance lead to approve', async () => {
    await page.selectOption('#user', { index: 0 });
    await openIssue('ISS-960');
    await page.selectOption('#close-status', 'Closed – Asset Decommissioned');
    await page.fill('#close-evidence', 'DECOM-2026-014 signed decommission certificate');
    await page.click('#iss-close');
    assert.match(await page.textContent('#flash'), /compliance lead must approve/);
  });

  await t('T12: compliance lead closes as Asset Decommissioned with evidence; it is listed for the committee', async () => {
    await page.selectOption('#user', { index: 2 });
    await openIssue('ISS-960');
    await page.selectOption('#close-status', 'Closed – Asset Decommissioned');
    await page.fill('#close-evidence', 'DECOM-2026-014 signed decommission certificate');
    await page.click('#iss-close');
    assert.strictEqual(await issStatus('ISS-960'), 'Closed – Asset Decommissioned');
    await tab('issue');
    await page.selectOption('#iss-filter', 'committee');
    assert.match(await page.locator('#main').innerText(), /ISS-960/);
    await openIssue('ISS-960');
    const txt = await page.locator('#main').innerText();
    assert.match(txt, /DECOM-2026-014/); assert.match(txt, /Ama Oduya/);
    assert.match(txt, /Closed on/);
  });

  await t('T12: normal closure still needs a passed validation test', async () => {
    await openIssue('ISS-961');
    await page.selectOption('#close-status', 'Closed');
    await page.click('#iss-close');
    assert.match(await page.textContent('#flash'), /passed validation test/);
    await page.selectOption('#close-validation', 'Passed');
    await page.click('#iss-close');
    assert.strictEqual(await issStatus('ISS-961'), 'Closed');
  });

  await t('T12: a decommission closure cannot be forced through the generic status edit', async () => {
    await openIssue('ISS-962');
    await fieldRow(page, 'status').locator('select').selectOption('Closed');
    await fieldRow(page, 'status').locator('button').click();
    assert.match(await page.textContent('#flash'), /Use Close on the issue/);
    assert.strictEqual(await issStatus('ISS-962'), 'Open');
  });

  await t('T12: committee reopen needs a comment and returns the issue to Open with the comment in its history', async () => {
    await page.selectOption('#user', { index: 0 });
    await openIssue('ISS-960');
    await page.click('#com-reopen');
    assert.match(await page.textContent('#flash'), /comment is required/);
    await page.fill('#com-comment', 'Certificate does not cover the database host');
    await page.click('#com-reopen');
    assert.strictEqual(await issStatus('ISS-960'), 'Open');
    assert.match(await page.locator('#main').innerText(), /Certificate does not cover the database host/);
    assert.match(await fieldRow(page, 'committee_decision').innerText(), /Reopened/);
  });

  await t('T12: committee can accept a decommission closure, which leaves the review list', async () => {
    await page.selectOption('#user', { index: 2 });
    await openIssue('ISS-962');
    await page.selectOption('#close-status', 'Closed – Asset Decommissioned');
    await page.fill('#close-evidence', 'DECOM-2026-020');
    await page.click('#iss-close');
    await page.selectOption('#user', { index: 3 }); // Lucas, committee
    await openIssue('ISS-962');
    await page.click('#com-accept');
    assert.match(await page.textContent('#flash'), /Accepted/);
    await tab('issue');
    await page.selectOption('#iss-filter', 'committee');
    assert.strictEqual(await page.locator('tr[data-open="ISS-962"]').count(), 0);
    await page.selectOption('#iss-filter', 'all');
  });

  // ---- T13: HR feed does not undo a hand-entered owner ----------------------
  await t('T13: a hand-entered owner stays when the HR feed disagrees; both values and sources are listed for a person', async () => {
    await page.selectOption('#user', { index: 0 });
    await open('control', 'CTL-004');
    await fieldRow(page, 'owner').locator('input[name="v"]').fill('Ama Oduya (Compliance Lead)');
    await fieldRow(page, 'owner').locator('button').click();
    await page.evaluate(() => window.grc.cmdImport('control', 'Org directory feed', 'id,owner\nCTL-004,Grete Lindqvist'));
    await open('control', 'CTL-004');
    assert.strictEqual(await fieldVal(page, 'owner'), 'Ama Oduya (Compliance Lead)');
    await tab('review');
    const card = page.locator('[data-conflict]', { hasText: 'CTL-004 · Owner' });
    const txt = await card.innerText();
    assert.match(txt, /Ama Oduya \(Compliance Lead\)/); assert.match(txt, /Grete Lindqvist/);
    assert.match(txt, /person: Priya Nandakumar/); assert.match(txt, /import: Org directory feed/);
  });

  await t('T13: resolving the disagreement records who decided and when, and the control shows the chosen owner', async () => {
    await tab('review');
    await page.locator('[data-conflict]', { hasText: 'CTL-004 · Owner' }).locator('tr', { hasText: 'Org directory feed' }).locator('button').click();
    await open('control', 'CTL-004');
    assert.strictEqual(await fieldVal(page, 'owner'), 'Grete Lindqvist');
    assert.match(await fieldRow(page, 'owner').innerText(), /chosen in conflict review by Priya Nandakumar/);
  });

  await t('T13: a feed row that agrees with the stored owner, or fills an empty field, loads normally', async () => {
    const r = await page.evaluate(() => { const before = window.grc.fold(); window.grc.cmdImport('control', 'Org directory feed', 'id,owner,bu\nCTL-002,Ama Oduya (Compliance Lead),EU'); return null; });
    const S = await page.evaluate(() => window.grc.fold());
    assert.strictEqual(S.rec.control['CTL-002'].f.owner.value, 'Ama Oduya (Compliance Lead)');
    assert.strictEqual(S.rec.control['CTL-002'].f.bu.value, 'EU');
    assert.ok(!S.conflicts.some(c => c.status === 'open' && c.rec === 'CTL-002' && c.field === 'owner'), 'no conflict for agreeing value');
  });

  await t('no page errors', async () => { assert.deepStrictEqual(errors, []); });

  await browser.close();
  console.log(`\n${passed} passed, ${failed} failed`);
  process.exit(failed ? 1 : 0);
})();
