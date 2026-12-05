// Ridgeback GRC end-to-end test. Run: node test.js (rebuilds out/app.html first).
const { execSync } = require('child_process');
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');
const HERE = __dirname;
execSync('python3 build.py', { cwd: HERE, stdio: 'inherit' });

let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('  ok   ' + m); } else { fail++; console.log('  FAIL ' + m); } };

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('dialog', d => d.accept());
  await page.goto('file://' + path.join(HERE, 'out', 'app.html'));
  await page.evaluate(() => { localStorage.clear(); });
  await page.reload();

  const st = (id, a) => page.evaluate(([id, a]) => { const e = window.grc.state().ents[id]; return e ? String(e[a] ?? '') : null; }, [id, a]);
  const me = async p => { await page.selectOption('#me', p); };
  const ws = async id => { await page.evaluate(id => window.grc.open(id), id); await page.waitForSelector('#wsin h1'); };
  const verdict = async () => (await page.textContent('#verdict')) || '';
  const move = async to => page.click(`[data-a=status][data-to="${to}"]`);
  const fill = async (attr, v) => { const el = page.locator('#f_' + attr); if (await el.evaluate(n => n.tagName) === 'SELECT') await el.selectOption(v); else await el.fill(v); };
  const save = () => page.click('[data-a=save]');
  const close = () => page.click('[data-a=close]');

  console.log('Load and computed fields');
  ok((await page.title()) === 'Ridgeback GRC', 'page title');
  ok((await page.textContent('main')).includes('Risk heat map'), 'dashboard shows the heat map');
  ok(await page.locator('.heat button').count() === 25, 'heat map is 5 x 5');
  const parity = JSON.parse(fs.readFileSync(path.join(HERE, 'out', 'computed.json')));
  const mism = await page.evaluate(par => { const S = window.grc.state(); let n = 0; for (const [id, f] of Object.entries(par)) for (const [k, v] of Object.entries(f)) if (String(S.ents[id][k]) !== String(v)) n++; return n; }, parity);
  ok(mism === 0, 'browser computed fields match the Python build (' + Object.keys(parity).length + ' records)');
  ok(await st('control:C03', 'effectiveness') === 'Ineffective', 'control with an open issue is ineffective');
  ok(await st('requirement:sox-cm1', 'coverage') === 'Deficient', 'requirement mapped to an ineffective control is deficient');
  ok(await st('requirement:cu-03', 'coverage') === 'Gap', 'requirement with no control is a gap');
  ok(await st('risk:R07', 'over_appetite') === 'over', 'R07 is over appetite');
  ok(await st('risk:R03', 'review_late') === 'late', 'R03 review is overdue');

  console.log('Seed data holds');
  await page.click('nav button[data-v=exceptions]');
  const main = await page.textContent('main');
  ok(main.includes('HOLD-UNKNOWN-CODE') && main.includes('HOLD-BLANK') && main.includes('HOLD-TRANSITION'), 'exceptions list all hold kinds');
  ok(main.includes("the reviewer can't be the tester") && main.includes("the author can't approve their own policy"), 'planted segregation-of-duties breaches were held');
  ok(await st('risk:R09', 'category') === 'Operational', 'held unknown category did not reach the store');
  ok(await st('issue:I-102', 'status') === 'Validation', 'owner self-validation was held');

  console.log('Risk assessment and acceptance (R14)');
  await me('person:priya');
  await ws('risk:R14');
  await move('Assessed');
  ok((await verdict()).includes('rate inherent likelihood'), 'assessing an unrated risk is held');
  await fill('owner', 'person:felix'); await fill('inh_likelihood', '4'); await fill('inh_impact', '4'); await save();
  ok(await st('risk:R14', 'inherent') === '16' && await st('risk:R14', 'inh_rating') === 'High', 'inherent score 16 rated High');
  await move('Assessed');
  ok(await st('risk:R14', 'status') === 'Assessed', 'now assessed');
  await fill('treatment', 'Accept'); await save();
  await move('Accepted');
  ok((await verdict()).includes('acceptance rationale'), 'acceptance needs a rationale');
  await fill('acceptance_reason', 'Second licence holder in training; exam booked for March 2027'); await save();
  await me('person:felix');
  await move('Accepted');
  ok((await verdict()).includes("owner can't accept"), 'risk owner cannot accept own risk');
  await me('person:priya');
  await move('Accepted');
  ok((await verdict()).includes('Chief risk officer'), 'high inherent risk needs the CRO');
  await me('person:nadia');
  await move('Accepted');
  ok(await st('risk:R14', 'status') === 'Accepted' && await st('risk:R14', 'accepted_by') === 'person:nadia', 'CRO accepts; accepted_by stamped');
  ok((await page.textContent('.hist')).includes('Identified'), 'history keeps archived statuses');
  await close();

  console.log('Residual rating and control reliance (R12, R06)');
  await me('person:priya');
  await ws('risk:R12');
  await fill('res_likelihood', '5'); await fill('res_impact', '5'); await save();
  await move('Monitored');
  ok((await verdict()).includes("can't be higher than inherent"), 'residual above inherent is held');
  await fill('res_likelihood', '2'); await fill('res_impact', '3'); await save();
  await move('Monitored');
  ok(await st('risk:R12', 'status') === 'Monitored', 'residual 6 within appetite: monitored');
  await close();
  await ws('risk:R06');
  await fill('res_likelihood', '2'); await fill('res_impact', '2'); await save();
  await move('Monitored');
  ok((await verdict()).includes('control is ineffective'), 'R06 cannot rely on ineffective C08');
  await close();
  await ws('issue:I-102');
  await me('person:grace');
  await move('Closed');
  ok((await verdict()).includes("validator other than the issue owner"), 'issue owner cannot close own issue');
  await me('person:jun');
  await move('Closed');
  ok((await verdict()).includes('only internal audit'), 'compliance analyst cannot validate');
  await me('person:mira');
  await move('Closed');
  ok(await st('issue:I-102', 'status') === 'Closed' && await st('issue:I-102', 'validator') === 'person:mira', 'internal auditor validates and closes');
  ok(await st('control:C08', 'effectiveness') === 'Not tested', 'C08 no longer ineffective (needs retest)');
  await close();
  await me('person:priya');
  await ws('risk:R06');
  await move('Monitored');
  ok(await st('risk:R06', 'status') === 'Monitored', 'R06 now monitored');
  await close();

  console.log('Control testing (T11 on C07)');
  await ws('test:T11');
  await fill('tester', 'person:grace'); await save();
  await move('In progress');
  ok((await verdict()).includes('independent of the control owner'), 'control owner cannot test own control');
  await fill('tester', 'person:mira'); await save();
  await move('In progress');
  ok(await st('test:T11', 'status') === 'In progress', 'independent tester starts');
  await fill('result', 'Pass'); await fill('test_date', '2026-12-03'); await fill('exceptions_found', '1'); await fill('sample_size', '10'); await save();
  await move('Completed');
  ok((await verdict()).includes("exceptions can't pass"), 'pass with exceptions is held');
  // T2: recording Fail raises the issue automatically, with the finding, the control owner and a 30-day due date
  await fill('finding', 'Breach runbook not followed in drill'); await fill('result', 'Fail'); await save();
  const iid = 'issue:I-103';
  const linkedToTest = await page.evaluate(() => (window.grc.state().incoming['test:T11|raised_by'] || []).includes('issue:I-103'));
  ok(await st(iid, 'control') === 'control:C07' && linkedToTest, 'failed test raises an issue linked to the control and test');
  ok(await st(iid, 'owner') === 'person:grace' && await st(iid, 'due') === '2027-01-02' && await st(iid, 'status') === 'Open', 'issue owned by the control owner, due 30 days after the test date');
  ok(await st(iid, 'name') === 'Breach runbook not followed in drill', 'the finding description becomes the issue title');
  await move('Completed');
  ok(await st('test:T11', 'status') === 'Completed', 'test completes once the issue exists');
  // T2: corrected to Pass keeps the issue open and flags it for compliance
  await fill('result', 'Pass'); await fill('exceptions_found', '0'); await save();
  ok(await st(iid, 'status') === 'Open' && (await st(iid, 'compliance_review') || '').startsWith('Linked test corrected'), 'corrected test keeps its issue open and flags it for compliance');

  console.log('My Overdue Issues (T3)');
  await page.evaluate(() => window.grc.setMe('person:priya'));
  await page.evaluate(() => window.grc.act([
    { entity: 'issue:I-901', attr: 'kind', value: 'issue' }, { entity: 'issue:I-901', attr: 'name', value: 'Panel check overdue' },
    { entity: 'issue:I-901', attr: 'severity', value: 'Low' }, { entity: 'issue:I-901', attr: 'owner', value: 'person:priya' },
    { entity: 'issue:I-901', attr: 'opened', value: '2026-11-01' }, { entity: 'issue:I-901', attr: 'due', value: '2026-12-03' },
    { entity: 'issue:I-901', attr: 'status', value: 'Open' },
    { entity: 'issue:I-902', attr: 'kind', value: 'issue' }, { entity: 'issue:I-902', attr: 'name', value: 'Panel check due today' },
    { entity: 'issue:I-902', attr: 'severity', value: 'Low' }, { entity: 'issue:I-902', attr: 'owner', value: 'person:priya' },
    { entity: 'issue:I-902', attr: 'opened', value: '2026-11-01' }, { entity: 'issue:I-902', attr: 'due', value: '2026-12-04' },
    { entity: 'issue:I-902', attr: 'status', value: 'Open' }], 'panel check'));
  await page.evaluate(() => document.querySelector('nav button[data-v=dashboard]').click());
  const panel = await page.evaluate(() => document.querySelector('#myoverdue').innerText);
  ok(panel.includes('Panel check overdue') && !panel.includes('Panel check due today'), 'an issue due yesterday shows in My Overdue Issues; due today does not');
  ok(await page.evaluate(() => window.grc.state().ents['issue:I-901'].late === 'late'), 'the overdue issue is marked late');
  const mine = await page.evaluate(() => Object.values(window.grc.state().ents).filter(e => e.kind === 'issue' && e.owner === 'person:priya' && e.status !== 'Closed' && e.late === 'late').length);
  ok(panel.includes(mine + ' open issue') && mine >= 1, 'panel count matches the open overdue issues owned by me (' + mine + ')');
  await me('person:mira');
  await move('Reviewed');
  ok((await verdict()).includes("can't be the tester"), 'tester cannot review own test');
  await me('person:leon');
  await move('Reviewed');
  ok((await verdict()).includes('only an audit manager'), 'internal auditor cannot sign off');
  await me('person:ruth');
  await move('Reviewed');
  ok(await st('test:T11', 'status') === 'Reviewed', 'audit manager signs off');
  ok(await st('control:C07', 'effectiveness') === 'Ineffective' && await st('requirement:dp-02', 'coverage') === 'Deficient', 'C07 ineffective; DP-02 deficient');
  ok(await st('risk:R05', 'ineffective') === '1', 'R05 shows one ineffective control');
  await close();

  console.log('Issue remediation');
  await ws(iid);
  await me('person:grace');
  await move('Remediating');
  ok((await verdict()).includes('owner, a plan and a due date'), 'remediation needs owner, plan, due');
  await fill('owner', 'person:grace'); await fill('plan', 'Retrain the response team; add drill checklist'); await fill('due', '2027-01-31'); await save();
  await move('Remediating');
  await move('Validation');
  ok((await verdict()).includes('evidence'), 'validation needs evidence');
  await close();

  console.log('Policy approval and attestation (POL-03)');
  await ws('policy:POL-03');
  await me('person:priya');
  await move('Approved');
  ok((await verdict()).includes("author can't approve"), 'author cannot approve');
  await me('person:jun');
  await move('Approved');
  ok((await verdict()).includes('Chief compliance officer'), 'analyst cannot approve');
  await me('person:owen');
  await move('Approved');
  ok((await verdict()).includes('next review date'), 'approval needs a review date');
  await fill('review_due', '2027-12-01'); await save();
  await move('Approved');
  ok(await st('policy:POL-03', 'status') === 'Approved' && await st('policy:POL-03', 'approver') === 'person:owen', 'CCO approves; approver stamped');
  await page.click('[data-a=ack]');
  ok(await st('policy:POL-03', 'acks') === '1', 'acknowledgement recorded as a link');
  ok(await page.locator('[data-a=ack]').isDisabled(), 'cannot acknowledge twice');
  await move('Draft');
  ok(await st('policy:POL-03', 'version') === '1.1' && await st('policy:POL-03', 'status') === 'Draft', 'revising bumps the version');
  await close();

  console.log('AI-drafted value');
  await me('person:nadia');
  await ws('risk:R13');
  ok((await page.textContent('#wsin')).includes('proposed by drafting-assistant'), 'drafted rationale shows as proposed');
  await page.click('[data-a=accept]');
  ok(await page.evaluate(() => window.grc.state().ents['risk:R13']._meta.acceptance_reason.approval) === 'approved', 'accepting restates it as approved');
  await close();

  console.log('New records and the gate');
  await page.click('nav button[data-v=risks]');
  await page.fill('#nr_name', 'Port strike delays inbound containers');
  await page.selectOption('#nr_cat', 'Operational');
  await page.click('#newrisk');
  ok(await st('risk:R15', 'status') === 'Identified' && await st('risk:R15', 'owner') === 'person:nadia', 'new risk created as Identified, owned by the creator');
  console.log('5x5 ratings (T4)');
  await page.evaluate(() => window.grc.act([
    { entity: 'risk:R90', attr: 'kind', value: 'risk' }, { entity: 'risk:R90', attr: 'name', value: 'Rating check' },
    { entity: 'risk:R90', attr: 'owner', value: 'person:priya' }, { entity: 'risk:R90', attr: 'inh_likelihood', value: '4' },
    { entity: 'risk:R90', attr: 'inh_impact', value: '5' }, { entity: 'risk:R90', attr: 'status', value: 'Identified' }], 'rating check'));
  ok(await page.evaluate(() => { const e = window.grc.state().ents['risk:R90']; return e.inherent === 20 && e.inh_rating === 'Critical'; }), 'L4 x I5 scores 20 and bands Critical');
  ok(await page.evaluate(() => window.grc.state().ents['risk:R90'].inh_rating === 'Critical'), 'the band is a computed field');

  console.log('Policy exceptions (T6)');
  await page.evaluate(() => document.querySelector('nav button[data-v=pexceptions]').click());
  await page.fill('#ex_name', 'Legacy reporting tool on TLS 1.0');
  await page.selectOption('#ex_pol', 'policy:POL-01');
  await page.fill('#ex_exp', '2027-06-30');
  await page.evaluate(() => document.querySelector('#newexc').click());
  const xid = await page.evaluate(() => Object.keys(window.grc.state().ents).find(k => k.startsWith('exception:')));
  ok(await st(xid, 'status') === 'Draft' && await st(xid, 'requester') === 'person:nadia', 'an exception starts as Draft, requested by the acting person');
  await move('Submitted');
  ok((await verdict()).includes('write the business justification first'), 'submitting without a justification is refused');
  await fill('justification', 'Reporting tool cannot be upgraded before the migration'); await fill('compensating', 'Reports run only from the internal VLAN'); await save();
  await fill('expiry', '2028-01-01'); await save();
  await move('Submitted');
  ok((await verdict()).includes('maximum term') && await st(xid, 'status') === 'Draft', 'an expiry beyond the maximum term is refused');
  await fill('expiry', '2027-05-31'); await save();
  await move('Submitted');
  ok(await st(xid, 'status') === 'Submitted', 'a complete exception is submitted');
  await me('person:priya');
  await move('Owner approved');
  ok((await verdict()).includes('only the policy owner'), 'someone other than the policy owner cannot give the first approval');
  await me('person:jun');
  await move('Owner approved');
  ok(await st(xid, 'status') === 'Owner approved' && await st(xid, 'owner_approver') === 'person:jun', 'the policy owner approves first');
  await move('Approved');
  ok((await verdict()).includes('only the CISO'), 'approval by the policy owner alone does not make it Approved');
  await page.evaluate(() => window.grc.act([{ entity: 'person:owen', attr: 'role', value: 'Chief information security officer' }], 'role for test'));
  await me('person:owen');
  await move('Approved');
  ok(await st(xid, 'status') === 'Approved' && await st(xid, 'ciso_approver') === 'person:owen', 'Approved only after both approvals, with the CISO recorded');
  ok(await st(xid, 'active') === 'yes', 'an approved exception with a future expiry is active');

  console.log('Exception term and Critical policies (T7)');
  await page.evaluate(() => document.querySelector('nav button[data-v=pexceptions]').click());
  await page.fill('#ex_name', 'Nine-month request');
  await page.selectOption('#ex_pol', 'policy:POL-01');
  await page.fill('#ex_exp', '2027-09-30');
  await page.evaluate(() => document.querySelector('#newexc').click());
  const x2 = await page.evaluate(() => Object.keys(window.grc.state().ents).filter(k => k.startsWith('exception:')).sort().pop());
  await fill('justification', 'Vendor patch not yet available'); await fill('compensating', 'Network isolation'); await save();
  await move('Submitted');
  ok((await verdict()).includes('maximum term') && await st(x2, 'status') === 'Draft', 'a request for 9 months after 1 July 2026 is refused');
  await fill('expiry', '2027-06-04'); await save();
  await move('Submitted');
  ok(await st(x2, 'status') === 'Submitted', 'a request for 6 months is accepted');
  await page.evaluate(() => window.grc.act([{ entity: 'policy:POL-02', attr: 'classification', value: 'Critical' }], 'classify POL-02'));
  await page.evaluate(() => document.querySelector('nav button[data-v=pexceptions]').click());
  await page.fill('#ex_name', 'Critical policy request');
  await page.selectOption('#ex_pol', 'policy:POL-02');
  await page.fill('#ex_exp', '2027-05-31');
  await page.evaluate(() => document.querySelector('#newexc').click());
  const x3 = await page.evaluate(() => Object.keys(window.grc.state().ents).filter(k => k.startsWith('exception:')).sort().pop());
  await fill('justification', 'Legacy export needs the old format'); await fill('compensating', 'Export restricted to finance'); await save();
  await move('Submitted');
  await me('person:jun');
  await move('Owner approved');
  ok((await verdict()).includes('skips this step') && await st(x3, 'status') === 'Submitted', 'for a Critical policy the policy owner cannot approve; the step is skipped');
  await move('Approved');
  ok(await st(x3, 'status') === 'Submitted', 'a Critical exception is not approved by a non-CISO');
  await me('person:owen');
  await move('Approved');
  ok(await st(x3, 'status') === 'Approved' && await st(x3, 'ciso_approver') === 'person:owen', 'a Critical policy exception goes straight to the CISO');

  console.log('Single 18-month exception for the mainframe (T9)');
  await page.evaluate(() => window.grc.act([
    { entity: 'exception:E-900', attr: 'kind', value: 'exception' }, { entity: 'exception:E-900', attr: 'name', value: 'Long request without board approval' },
    { entity: 'exception:E-900', attr: 'requester', value: 'person:priya' }, { entity: 'exception:E-900', attr: 'expiry', value: '2027-09-30' },
    { entity: 'exception:E-900', attr: 'justification', value: 'Long wait' }, { entity: 'exception:E-900', attr: 'compensating', value: 'None needed' },
    { entity: 'exception:E-900', attr: 'status', value: 'Draft' }], 'long request'));
  const refusedLong = await page.evaluate(() => window.grc.gate('exception:E-900', 'status', 'Submitted'));
  ok(JSON.stringify(refusedLong).includes('maximum term'), 'any other exception beyond the maximum term is still refused');
  await page.evaluate(() => window.grc.act([
    { entity: 'exception:EX-MF', attr: 'kind', value: 'exception' }, { entity: 'exception:EX-MF', attr: 'name', value: 'Legacy mainframe encryption at rest' },
    { entity: 'exception:EX-MF', attr: 'requester', value: 'person:nadia' }, { entity: 'exception:EX-MF', attr: 'expiry', value: '2028-05-31' },
    { entity: 'exception:EX-MF', attr: 'justification', value: 'Mainframe is scheduled for decommission in 18 months' },
    { entity: 'exception:EX-MF', attr: 'compensating', value: 'Air-gapped LPAR and quarterly checks' },
    { entity: 'exception:EX-MF', attr: 'board_ref', value: 'EX-MF' }, { entity: 'exception:EX-MF', attr: 'board_approver', value: 'Board Risk Committee' },
    { entity: 'exception:EX-MF', attr: 'board_approved_on', value: '2026-11-20' }, { entity: 'exception:EX-MF', attr: 'board_minutes', value: 'BRC minutes 20 Nov 2026, item 4' },
    { entity: 'exception:EX-MF', attr: 'conditions', value: 'Quarterly compensating-control checks' },
    { entity: 'exception:EX-MF', attr: 'status', value: 'Draft' },
    { entity: 'edge:EX-MF-against-POL-02', attr: 'from', value: 'exception:EX-MF' }, { entity: 'edge:EX-MF-against-POL-02', attr: 'kind', value: 'against' },
    { entity: 'edge:EX-MF-against-POL-02', attr: 'to', value: 'policy:POL-02' }, { entity: 'edge:EX-MF-against-POL-02', attr: 'rule', value: 'linked for the test' }], 'mainframe exception'));
  const mf = await page.evaluate(() => window.grc.gate('exception:EX-MF', 'status', 'Submitted'));
  ok(!JSON.stringify(mf).includes('maximum term'), 'the mainframe exception may run to 31 May 2028 with the board approval recorded');
  await page.evaluate(() => window.grc.open('exception:EX-MF'));
  await move('Submitted');
  await me('person:owen');
  await move('Approved');
  ok(await st('exception:EX-MF', 'status') === 'Approved' && await st('exception:EX-MF', 'extended') === 'Extended', 'the mainframe exception is approved and marked extended');
  await page.evaluate(() => document.querySelector('nav button[data-v=pexceptions]').click());
  const report = await page.evaluate(() => document.querySelector('#main').innerText);
  ok(report.includes('Extended or overridden exceptions') && report.includes('Board Risk Committee') && report.includes('Quarterly compensating-control checks'), 'the extended-exceptions report shows the approver and the conditions');

  console.log('As-of report and control history (T8)');
  await page.evaluate(() => window.grc.act([{ entity: 'control:C02', attr: 'owner', value: 'person:grace' }], 'owner change for the as-of check'));
  const changedOn = await page.evaluate(() => window.grc.state().ents['control:C02']._meta.owner.learned_at.slice(0, 10));
  const dayBefore = await page.evaluate(d => new Date(Date.parse(d) - 86400000).toISOString().slice(0, 10), changedOn);
  const asofOwner = async D => page.evaluate(d => {
    const el = document.querySelector('#asof_date'); el.value = d; el.dispatchEvent(new Event('change', { bubbles: true }));
    const row = [...document.querySelectorAll('#main tr')].find(r => r.textContent.includes('C02') && r.textContent.includes('Quarterly user access review'));
    return row ? row.textContent : '';
  }, D);
  await page.evaluate(() => document.querySelector('nav button[data-v=asof]').click());
  ok((await asofOwner(dayBefore)).includes('Tariq Benson'), 'as of the day before the owner change, C02 shows the previous owner');
  ok((await asofOwner(changedOn)).includes('Grace Holloway'), 'as of the day of the change, C02 shows the new owner');
  await page.evaluate(() => window.grc.open('control:C02'));
  const hist = await page.evaluate(() => document.querySelector('#ws').innerText);
  ok(hist.includes('History') && hist.includes('person:tariq') && hist.includes('person:grace'), 'the control history lists the owner change with old and new values');
  await page.evaluate(() => document.querySelector('#ws').dispatchEvent(new MouseEvent('click', { bubbles: true })));

  console.log('Decommissioned-asset closure and committee review (T12)');
  await page.evaluate(() => window.grc.act([
    { entity: 'issue:I-910', attr: 'kind', value: 'issue' }, { entity: 'issue:I-910', attr: 'name', value: 'Legacy FTP server finding' },
    { entity: 'issue:I-910', attr: 'severity', value: 'Low' }, { entity: 'issue:I-910', attr: 'owner', value: 'person:tariq' },
    { entity: 'issue:I-910', attr: 'opened', value: '2026-11-01' }, { entity: 'issue:I-910', attr: 'due', value: '2027-01-31' },
    { entity: 'issue:I-910', attr: 'status', value: 'Open' }], 'issue for decommission'));
  await page.evaluate(() => window.grc.open('issue:I-910'));
  await fill('close_reason', 'Asset Decommissioned'); await save();
  await me('person:priya');
  await move('Closed');
  ok((await verdict()).includes('needs evidence and approval') && await st('issue:I-910', 'status') === 'Open', 'closing as decommissioned without evidence is refused');
  await fill('decom_evidence', 'Decommission certificate DC-2026-14'); await save();
  await move('Closed');
  ok((await verdict()).includes('needs evidence and approval'), 'evidence alone is not enough; the compliance lead must approve');
  await page.evaluate(() => window.grc.act([{ entity: 'person:owen', attr: 'role', value: 'Chief compliance officer' }], 'role for test'));
  await me('person:owen');
  await move('Closed');
  ok(await st('issue:I-910', 'status') === 'Closed' && await st('issue:I-910', 'decom_approver') === 'person:owen', 'with evidence and the compliance lead approval, the issue closes as decommissioned');
  await page.evaluate(() => document.querySelector('nav button[data-v=issues]').click());
  ok((await page.evaluate(() => document.querySelector('#main').innerText)).includes('Legacy FTP server finding'), 'the closure appears in the quarterly committee list');
  await page.evaluate(() => window.grc.open('issue:I-910'));
  await fill('committee_decision', 'Reopen'); await save();
  await move('Open');
  ok((await verdict()).includes('risk committee can reopen') && await st('issue:I-910', 'status') === 'Closed', 'a reopen needs the committee comment');
  await fill('committee_comment', 'Decommission certificate does not cover the FTP host'); await save();
  await move('Open');
  ok(await st('issue:I-910', 'status') === 'Open', 'the committee reopens it, returning it to Open with its comment');
  await page.evaluate(() => document.querySelector('#ws').dispatchEvent(new MouseEvent('click', { bubbles: true })));

  console.log('Lifecycle and audit scope (T11)');
  await page.evaluate(() => window.grc.act([{ entity: 'control:C12', attr: 'audit_scope', value: 'No' }, { entity: 'control:C11', attr: 'audit_scope', value: 'Yes' }], 'set audit scope'));
  await page.evaluate(() => document.querySelector('nav button[data-v=controls]').click());
  await page.selectOption('#cscope', 'no');
  const outScope = await page.evaluate(() => [...document.querySelectorAll('#main tbody tr')].map(r => r.textContent));
  ok(outScope.length === 1 && outScope[0].includes('Monthly cold-chain'), 'the scope filter shows out-of-scope controls only');
  ok(await st('control:C12', 'status') === 'Active', 'out-of-scope does not change the lifecycle status');
  await page.selectOption('#cscope', '');
  await page.evaluate(() => window.grc.open('control:C12'));
  const offered = await page.evaluate(() => !!document.querySelector('[data-a=plantest]:not([disabled])'));
  ok(offered, 'an Active control out of audit scope is still offered for test scheduling');
  await page.evaluate(() => document.querySelector('#ws').dispatchEvent(new MouseEvent('click', { bubbles: true })));
  await page.evaluate(() => window.grc.open('control:FN-02'));
  ok(!(await page.evaluate(() => !!document.querySelector('[data-a=plantest]'))), 'a Retired control is not offered for test scheduling');
  await page.evaluate(() => document.querySelector('#ws').dispatchEvent(new MouseEvent('click', { bubbles: true })));

  console.log('SOX review in the US business unit (T10)');
  await page.evaluate(() => window.grc.act([
    { entity: 'test:T50', attr: 'kind', value: 'test' }, { entity: 'test:T50', attr: 'name', value: 'US SOX access review test' },
    { entity: 'test:T50', attr: 'period', value: 'Q4 2026' }, { entity: 'test:T50', attr: 'status', value: 'Planned' },
    { entity: 'edge:T50-tests-C01', attr: 'from', value: 'test:T50' }, { entity: 'edge:T50-tests-C01', attr: 'kind', value: 'tests' },
    { entity: 'edge:T50-tests-C01', attr: 'to', value: 'control:C01' }, { entity: 'edge:T50-tests-C01', attr: 'rule', value: 'linked for the test' }], 'plan US test'));
  const baseline = await st('control:C01', 'passed');
  await page.evaluate(() => window.grc.open('test:T50'));
  await me('person:mira');
  await move('In progress');
  await fill('result', 'Pass'); await fill('test_date', '2026-12-03'); await fill('sample_size', '10'); await fill('exceptions_found', '0'); await save();
  await move('Completed');
  ok(await st('test:T50', 'review_state') === 'Pending review', 'a US SOX test saved as Pass shows Pending review');
  ok(await st('control:C01', 'passed') === baseline, 'the control result does not change until a reviewer signs off');
  await page.evaluate(() => window.grc.act([{ entity: 'person:tariq', attr: 'role', value: 'Audit manager' }], 'role for test'));
  await me('person:mira');
  await move('Reviewed');
  ok((await verdict()).includes("can't be the tester") && await st('test:T50', 'status') === 'Completed', 'the tester cannot sign off their own test');
  await me('person:tariq');
  await move('Reviewed');
  ok((await verdict()).includes("control owner can't sign off") && await st('test:T50', 'status') === 'Completed', 'the control owner cannot sign off a SOX test of their control');
  await me('person:ruth');
  await move('Reviewed');
  ok(await st('test:T50', 'status') === 'Reviewed' && await st('test:T50', 'reviewer') === 'person:ruth' && await st('test:T50', 'reviewed_on') === '2026-12-04', 'an independent audit manager signs off, recording name and date');
  ok(await st('control:C01', 'passed') === String(Number(baseline) + 1), 'after sign-off the control result counts');
  await page.evaluate(() => document.querySelector('#ws').dispatchEvent(new MouseEvent('click', { bubbles: true })));
  await page.click('nav button[data-v=risks]');
  await page.fill('#nr_name', '');
  await page.click('#newrisk');
  ok(await st('risk:R16', 'status') === null, 'a risk without a title is held');
  ok((await page.textContent('#toast')).includes('HOLD-BLANK'), 'with the blank-name hold');
  const g1 = await page.evaluate(() => window.grc.gate('risk:R01', 'category', 'Weather'));
  ok(g1.held[0] && g1.held[0].code === 'HOLD-UNKNOWN-CODE', 'unknown code held');
  const g2 = await page.evaluate(() => window.grc.gate('risk:R01', 'mood', 'x'));
  ok(g2.refused.length === 1, 'undefined field refused');
  const g3 = await page.evaluate(() => window.grc.gate('risk:R01', 'inh_impact', 'high'));
  ok(g3.refused.length === 1, 'non-integer rating refused');
  const g4 = await page.evaluate(() => window.grc.gate('control:C01', 'status', 'Planned'));
  ok(g4.held[0] && g4.held[0].why.includes('no rule allows'), 'status jump with no rule is held');

  console.log('Lists, search and heat map');
  await page.fill('#q', 'phishing');
  ok(await page.locator('#main tbody tr').count() === 1, 'search narrows the register');
  await page.fill('#q', '');
  await page.click('[data-rv=over]');
  ok((await page.textContent('main')).includes('Misclassified goods'), 'over-appetite view');
  await page.click('nav button[data-v=dashboard]');
  await page.click('[data-heat="inherent|4|4"]');
  const heatRows = await page.locator('tbody tr').count();
  ok(heatRows >= 2 && (await page.textContent('main')).includes('Heat cell'), 'heat map cell drills into the register (' + heatRows + ' risks)');
  for (const v of ['controls', 'testing', 'issues', 'policies', 'compliance', 'rules']) { await page.click(`nav button[data-v=${v}]`); }
  ok((await page.textContent('main')).includes('Workflow rules'), 'all screens render');

  console.log('Time travel');
  await page.evaluate(() => window.grc.setTime('2026-10-01T09:00Z'));
  ok(await page.isVisible('#banner'), 'as-of banner shows');
  ok(await st('risk:R01', 'status') === 'Identified', 'R01 was not yet assessed on 1 Oct');
  ok(await st('risk:R15', 'status') === null, 'page changes are invisible before they happened');
  await ws('risk:R01');
  ok((await page.textContent('#wsin')).includes('Read-only'), 'workspace is read-only in the past');
  await close();
  await page.click('#live');
  ok(await st('risk:R01', 'status') === 'Monitored', 'back to live');

  console.log('Persistence through the gate');
  await page.reload();
  ok(await st('risk:R14', 'status') === 'Accepted' && await st('test:T11', 'status') === 'Reviewed', 'page changes replay after reload');
  ok(await st('risk:R16', 'status') === null, 'held changes stay held on replay');
  await page.click('nav button[data-v=audit]');
  ok((await page.textContent('main')).includes('page changes replayed'), 'audit trail reports the replay');
  const csv = await page.evaluate(() => window.grc.core.exportCsv());
  ok(csv.startsWith('batch,learned_at,entity,attr,value,source,origin,valid_from') && csv.split('\n').length > 30, 'page changes export as rows.csv lines');
  await page.click('#reset');
  await page.waitForLoadState('load');
  ok(await st('risk:R14', 'status') === 'Identified', 'reset returns to the built store');

  ok(errors.length === 0, 'no page errors' + (errors.length ? ': ' + errors.join(' | ') : ''));
  await browser.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
