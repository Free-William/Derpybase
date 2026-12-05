// Playwright checks for Bastion GRC: views, Python/browser parity, the gate's holds, workflows with segregation of
// duties, history, time travel and persistence. Run: node test.js (rebuilds the page first).
const { chromium } = require('playwright');
const path = require('path');
const { execFileSync } = require('child_process');
execFileSync('python3', [path.join(__dirname, 'build.py')], { stdio: 'inherit' });
const URL = 'file://' + path.join(__dirname, 'out', 'grc.html');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('  ok   ' + m) } else { fail++; console.log('  FAIL ' + m) } };

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 950 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) });
  page.on('dialog', d => d.accept());
  await page.goto(URL);
  const st = (id, a) => page.evaluate(([id, a]) => (window.rowappState().ents[id] || {})[a], [id, a]);
  const me = async p => { await page.selectOption('#me', p); };
  const go = async v => { await page.click(`nav button[data-v=${v}]`); };
  const open = async (view, id) => { await page.click('#ws.open .x').catch(() => {}); await go(view); await page.click(`tr[data-r="${id}"]`); await page.waitForSelector('#ws.open'); };
  const verdict = () => page.textContent('#verdict');
  const holdCount = () => page.evaluate(() => Number(document.querySelector('nav button[data-v=holds] .cnt').textContent));
  const act = (rows, label) => page.evaluate(([rows, label]) => { const r = window.bastion.act(rows, label); return { held: r.held.map(h => h.code + ': ' + h.why), refused: r.refused } }, [rows, label]);

  console.log('Views');
  ok((await page.title()) === 'Bastion GRC', 'title comes from app.csv');
  const dash = await page.textContent('main');
  ok(dash.includes('Risks above appetite') && dash.includes('Requirements covered'), 'dashboard KPIs render');
  ok(await page.locator('#heat .c').count() === 25, 'a 5x5 heat map is drawn');
  await page.click('[data-heat="4-4"]');
  ok((await page.textContent('main')).includes('Payment fraud via account takeover'), 'clicking a heat map cell lists its risk (R-015 at 4x4)');
  await page.click('[data-hm=inherent]');
  ok((await page.locator('#heat .c').allTextContents()).map(Number).reduce((a, b) => a + b, 0) === 15, "inherent heat map places the 15 rated risks");
  for (const v of ['risks', 'controls', 'issues', 'policies', 'compliance', 'holds', 'audit', 'rules', 'dashboard']) {
    await go(v);
    ok((await page.locator('main h1').count()) === 1, `view ${v} renders`);
  }
  const py = require('./out/computed.json');
  const diffs = await page.evaluate(py => { const S = window.rowappState(); const out = []; let n = 0;
    for (const [id, f] of Object.entries(py)) for (const [k, v] of Object.entries(f)) { n++; const b = S.ents[id] && S.ents[id][k];
      const same = (typeof v === 'number' || typeof b === 'number') ? Math.abs(Number(v) - Number(b)) < 1e-6 : String(v) === String(b);
      if (!same) out.push(id + '.' + k + ' py=' + v + ' js=' + b) } return { n, out } }, py);
  ok(diffs.out.length === 0 && diffs.n > 250, `browser and Python kernel agree on all ${diffs.n} computed values` + (diffs.out.length ? ': ' + diffs.out.slice(0, 5).join('; ') : ''));

  console.log('Build-time gate holds (planted bad changes in the sample data)');
  ok(await holdCount() === 8, '8 planted changes held at build: ' + await holdCount());
  await go('holds');
  ok(await page.locator('#htable tbody tr').count() === 18, 'holds list shows 18 rows including the parts that wait with them');
  const ht = await page.textContent('#htable');
  for (const s of ["a control owner can't test their own control", 'needs the Chief risk officer', "'Severe' is outside the declared domain",
    "no rule allows status from 'Identified' to 'Mitigated'", 'only be rated Effective after a passing test', "validator can't be the issue owner",
    "can't approve your own exception", "blank with no declared meaning for 'category'"])
    ok(ht.includes(s), 'held: ' + s);
  ok(await st('issue:ISS-06', 'severity') === 'Medium', 'the held severity never reached the store');

  console.log('Risk register, saved views, search');
  await go('risks');
  ok(await page.locator('#rtable tbody tr').count() === 16, 'all 16 risks listed');
  await page.click('[data-rv=above]');
  ok(await page.locator('#rtable tbody tr').count() === 1, 'saved view "Above appetite" (a views.csv filter) shows 1');
  await page.click('[data-rv=all]');
  await page.fill('#q', 'vendor');
  ok(await page.locator('#rtable tbody tr').count() === 1, 'search narrows to the vendor risk');
  await page.fill('#q', '');
  await page.click('#rtable th[data-sort=residual]'); await page.click('#rtable th[data-sort=residual]');
  ok((await page.textContent('#rtable tbody tr:first-child')).includes('R-015'), 'sorting by residual descending puts R-015 first');

  console.log('Risk treatment: mitigation and acceptance guards');
  await me('person:owen');
  await open('risks', 'risk:R-002');
  await page.click('[data-a="st:Mitigated"]');
  ok((await verdict()).includes('ineffective control is relied on') && await st('risk:R-002', 'status') === 'Treatment', 'R-002 cannot be marked mitigated while C-03 is ineffective');
  await open('risks', 'risk:R-015');
  await page.fill('#f_acceptance_reason', 'Fraud losses within 2026 budget; step-up fix due January.');
  await page.click('[data-a=save]');
  ok((await verdict()).includes('Saved') && (await st('risk:R-015', 'acceptance_reason')).startsWith('Fraud'), 'acceptance rationale saved');
  await page.click('[data-a=accept]');
  ok((await verdict()).includes('needs the Chief risk officer') && await st('risk:R-015', 'status') === 'Treatment', 'a risk manager cannot accept residual 16 (CRO limit 15)');
  await me('person:helena');
  await page.click('[data-a=accept]');
  ok(await st('risk:R-015', 'status') === 'Accepted' && await st('risk:R-015', 'approver') === 'person:helena', 'the CRO accepts it');
  await page.click('[data-a="st:Closed"]');
  ok((await verdict()).includes("close the risk's open issues first"), 'an accepted risk with an open issue cannot be closed');

  console.log('Logging and assessing a new risk');
  await page.click('#ws.open .x');
  await go('risks'); await page.click('#newrisk');
  await page.fill('#n_name', 'Model drift in automated credit scoring');
  await page.click('#n_save');
  ok(!(await page.evaluate(() => Object.keys(window.rowappState().ents).includes('risk:R-018'))), 'a risk with no category is held (blank has no meaning)');
  await page.selectOption('#n_cat', 'Operational');
  await page.click('#n_save');
  await page.waitForSelector('#ws.open');
  const newId = await page.evaluate(() => Object.keys(window.rowappState().ents).filter(k => k.startsWith('risk:')).sort().pop());
  ok(await st(newId, 'status') === 'Identified' && await st(newId, 'category') === 'Operational', `new risk ${newId} logged as Identified`);
  await page.click('[data-a="st:Assessed"]');
  ok((await verdict()).includes('rate inherent likelihood and impact first'), 'cannot assess without ratings');
  await page.selectOption('#f_likelihood', '3'); await page.selectOption('#f_impact', '4'); await page.click('[data-a=save]');
  await page.click('[data-a="st:Assessed"]');
  ok(await st(newId, 'status') === 'Assessed' && await st(newId, 'inherent') === 12, 'rated 3x4 = 12 and assessed');
  await page.selectOption('#f_likelihood', '4'); await page.selectOption('#f_impact', '5'); await page.click('[data-a=save]');
  ok(await st(newId, 'inherent') === 20 && await st(newId, 'inherent_rating') === 'Critical', '4 x 5 = 20 shows band Critical (5x5 bands: Low 1-4, Medium 5-9, High 10-16, Critical 20-25)');
  ok(await page.evaluate(() => { const E = Object.values(window.rowappState().ents).filter(e => e.kind === 'risk' && e.inherent !== ''); return E.every(e => e.inherent_rating === (e.inherent >= 20 ? 'Critical' : e.inherent >= 10 ? 'High' : e.inherent >= 5 ? 'Medium' : 'Low')) }), 'every risk is banded Low 1-4, Medium 5-9, High 10-16, Critical 20-25');

  console.log('Control testing with segregation of duties; a failed test raises an issue');
  await open('controls', 'control:C-15');
  await page.selectOption('#plan_tester', 'person:priya');
  await page.click('[data-a=plantest]');
  const tid = await page.evaluate(() => Object.keys(window.rowappState().ents).filter(k => k.startsWith('test:')).sort().pop());
  ok(await st(tid, 'status') === 'Planned' && await st(tid, 'control') === 'control:C-15', `test ${tid} planned against C-15`);
  await page.click(`#wsin .rel[data-r="${tid}"]`);
  await page.click('[data-a="st:In progress"]');
  ok((await verdict()).includes("a control owner can't test their own control"), "Priya can't test her own control");
  await page.selectOption('#f_tester', 'person:lena'); await page.click('[data-a=save]');
  await page.click('[data-a="st:In progress"]');
  ok(await st(tid, 'status') === 'In progress', 'Lena (internal audit) starts fieldwork');
  const direct = await act([{ entity: tid, attr: 'result', value: 'Fail' }, { entity: tid, attr: 'sample_size', value: '10' }, { entity: tid, attr: 'exceptions_found', value: '4' }, { entity: tid, attr: 'status', value: 'Completed' }], 'complete without issue');
  ok(direct.held.some(h => h.includes("a test that didn't pass must raise an issue")), 'the gate refuses a failed test with no issue, even through the API');
  await page.fill('#f_sample_size', '25'); await page.fill('#f_exceptions_found', '2'); await page.selectOption('#f_result', 'Pass');
  await page.click('[data-a=complete]');
  ok((await verdict()).includes("can't be a clean pass"), 'a test with exceptions cannot be a clean pass');
  await page.selectOption('#f_result', 'Fail'); await page.fill('#c_issue', 'New forms collect date of birth without purpose'); await page.fill('#c_finding', 'Date of birth is collected on forms with no stated purpose');
  await page.click('[data-a=complete]');
  ok(await st(tid, 'status') === 'Completed' && await st('control:C-15', 'effectiveness') === 'Ineffective', 'test completed as Fail; control rated Ineffective in the same change');
  ok(await st(tid, 'issues_raised') === 1 && await st('issue:ISS-07', 'status') === 'Open' && await st('issue:ISS-07', 'owner') === 'person:priya', 'issue ISS-07 raised to the control owner');
  ok(await st('req:PRV-2.1', 'gaps') === 1, 'requirement PRV-2.1 now shows a control gap');
  const fx = await act([{ entity: 'control:C-12', attr: 'effectiveness', value: 'Effective' }], 'rate without test');
  ok(fx.held.some(h => h.includes('after a passing test')), 'a control cannot be rated Effective without a passing test');

  console.log('Ineffective test raises a linked issue (T2)');
  ok(await st('issue:ISS-07', 'due') === '2027-01-03', 'the auto-raised issue is due 30 days after the test date (2026-12-04)');
  ok(await st('issue:ISS-07', 'description') === 'Date of birth is collected on forms with no stated purpose', 'the finding description is stored on the issue');
  await open('controls', 'control:C-15');
  ok((await page.textContent('#ws')).includes('Issues from its tests') && (await page.textContent('#ws')).includes('ISS-07'), 'the control record lists the issue raised from its test');
  await page.click(`#wsin .rel[data-r="${tid}"]`);
  await page.click('[data-a="st:In progress"]');
  await page.fill('#f_sample_size', '25'); await page.fill('#f_exceptions_found', '0'); await page.selectOption('#f_result', 'Pass');
  await page.click('[data-a=complete]');
  ok(await st(tid, 'result') === 'Pass' && await st('control:C-15', 'effectiveness') === 'Effective', 'the test is changed to Pass (Effective)');
  ok(await st('issue:ISS-07', 'status') === 'Open' && await st('issue:ISS-07', 'compliance_review') !== '', 'the issue stays open and is flagged for compliance review');
  ok((await st('issue:ISS-07', 'compliance_review')).includes('close or keep'), 'the flag says compliance should close or keep it');

  console.log('Issue remediation and independent validation');
  await me('person:sofia');
  await open('issues', 'issue:ISS-02');
  await page.click('[data-a=validate]');
  ok((await verdict()).includes("validator can't be the issue owner") && await st('issue:ISS-02', 'status') === 'Pending validation', 'the owner cannot validate her own fix');
  await me('person:priya');
  await page.click('[data-a=validate]');
  ok((await verdict()).includes('only internal audit or the CRO'), 'compliance cannot validate closure either');
  await me('person:gideon');
  await page.click('[data-a=validate]');
  ok(await st('issue:ISS-02', 'status') === 'Closed' && await st('issue:ISS-02', 'validator') === 'person:gideon', 'internal audit validates and closes it');
  await open('issues', 'issue:ISS-07');
  await page.click('[data-a="st:Remediation"]');
  ok((await verdict()).includes('agree an owner and an action plan first'), 'remediation needs an action plan');
  await page.fill('#f_action_plan', 'Remove DOB field from three web forms.'); await page.fill('#f_due', '2027-01-15'); await page.click('[data-a=save]');
  await page.click('[data-a="st:Remediation"]');
  ok(await st('issue:ISS-07', 'status') === 'Remediation', 'with a plan and a due date it moves to remediation');
  const bad = await act([{ entity: 'issue:ISS-07', attr: 'severity', value: 'Severe' }], 'bad code');
  ok(bad.held.some(h => h.startsWith('HOLD-UNKNOWN-CODE')), 'an unknown severity code is held');
  const ref = await act([{ entity: 'risk:R-012', attr: 'likelihood', value: 'high' }], 'bad type');
  ok(ref.refused.length === 1 && ref.refused[0].includes('not a valid integer'), 'a non-integer likelihood is refused');
  const unk = await act([{ entity: 'risk:R-012', attr: 'color', value: 'red' }], 'unknown attr');
  ok(unk.refused.length === 1 && unk.refused[0].includes('no dictionary entry'), 'a field outside the dictionary is refused');

  console.log('Exception expiry (T6, part)');
  const far = await act([{ entity: 'waiver:EX-04', attr: 'expires', value: '2028-01-31' }, { entity: 'waiver:EX-04', attr: 'approver', value: 'person:priya' }, { entity: 'waiver:EX-04', attr: 'status', value: 'Approved' }], 'approve with a term over 12 months');
  ok(far.held.some(h => h.includes('within the maximum term')) || far.refused.some(h => String(h).includes('maximum term')), 'an exception ending more than 12 months out is refused on approval');
  await act([{ entity: 'waiver:EX-04', attr: 'expires', value: '2027-01-31' }], 'restore EX-04 expiry');
  const past = await act([{ entity: 'waiver:EX-03', attr: 'expires', value: '2026-11-30' }], 'EX-03 has passed its expiry');
  ok(await st('waiver:EX-03', 'shown_status') === 'Expired' && await st('waiver:EX-03', 'status') === 'Approved', 'an exception past its expiry shows as Expired (its record keeps Approved)');
  ok(await st('policy:POL-04', 'active_waivers') === 0, 'an expired exception is no longer counted as active');
  await act([{ entity: 'waiver:EX-03', attr: 'expires', value: '2026-12-20' }], 'restore EX-03 expiry');

  console.log('Critical policy exceptions need the CISO; 6-month term (T7, part)');
  await act([{ entity: 'policy:POL-04', attr: 'criticality', value: 'Critical' }], 'classify POL-04 as Critical');
  const eid = 'edge:waiver:EX-T7:against:policy:POL-04';
  await act([{ entity: 'waiver:EX-T7', attr: 'kind', value: 'waiver' }, { entity: 'waiver:EX-T7', attr: 'ref', value: 'EX-T7' }, { entity: 'waiver:EX-T7', attr: 'name', value: 'Test exception' },
    { entity: 'waiver:EX-T7', attr: 'justification', value: 'Business need' }, { entity: 'waiver:EX-T7', attr: 'compensating', value: 'Monitoring' }, { entity: 'waiver:EX-T7', attr: 'expires', value: '2027-03-31' },
    { entity: 'waiver:EX-T7', attr: 'requested_by', value: 'person:theo' }, { entity: 'waiver:EX-T7', attr: 'status', value: 'Requested' },
    { entity: eid, attr: 'from', value: 'waiver:EX-T7' }, { entity: eid, attr: 'kind', value: 'against' }, { entity: eid, attr: 'to', value: 'policy:POL-04' }, { entity: eid, attr: 'rule', value: 'test' }], 'new exception against a Critical policy');
  const pr = await act([{ entity: 'waiver:EX-T7', attr: 'approver', value: 'person:priya' }, { entity: 'waiver:EX-T7', attr: 'status', value: 'Approved' }], 'compliance approves a Critical exception');
  ok(pr.held.some(h => h.includes('CISO')) && await st('waiver:EX-T7', 'status') === 'Requested', 'a compliance officer cannot approve an exception to a Critical policy');
  await act([{ entity: 'waiver:EX-T7', attr: 'expires', value: '2027-09-04' }], 'a 9-month term');
  const nine = await act([{ entity: 'waiver:EX-T7', attr: 'approver', value: 'person:helena' }, { entity: 'waiver:EX-T7', attr: 'status', value: 'Approved' }], 'CISO approves a 9-month term');
  ok(nine.held.some(h => h.includes('maximum term')) && await st('waiver:EX-T7', 'status') === 'Requested', 'a 9-month exception is refused (maximum is 6 months)');
  await act([{ entity: 'waiver:EX-T7', attr: 'expires', value: '2027-03-31' }], 'a 4-month term');
  await act([{ entity: 'waiver:EX-T7', attr: 'approver', value: 'person:helena' }, { entity: 'waiver:EX-T7', attr: 'status', value: 'Approved' }], 'CISO approves');
  ok(await st('waiver:EX-T7', 'status') === 'Approved', 'the Chief risk officer (acting as CISO) approves the Critical exception directly');
  await act([{ entity: 'policy:POL-04', attr: 'criticality', value: 'Medium' }], 'reset POL-04 classification');

  console.log('Policy exceptions');
  await me('person:theo');
  await open('policies', 'waiver:EX-04');
  await page.click('[data-a=approve]');
  ok((await verdict()).includes("can't approve your own exception"), 'the requester cannot approve his own exception');
  await me('person:priya');
  await page.click('[data-a=approve]');
  ok(await st('waiver:EX-04', 'status') === 'Approved', 'compliance approves it');
  ok(await st('policy:POL-03', 'active_waivers') === 1, 'POL-03 counts one active exception');
  await open('policies', 'policy:POL-03');
  await page.click('[data-a="st:Retired"]');
  ok((await verdict()).includes("end the policy's active exceptions first"), 'a policy with an active exception cannot be retired');

  console.log('Proposed values, comments, history');
  await open('risks', 'risk:R-009');
  ok((await page.textContent('#wsin')).includes('scoring assistant'), 'the assistant suggestion shows as proposed');
  await page.click('[data-a=acceptp][data-attr=res_likelihood]');
  ok(await page.evaluate(() => window.rowappState().ents['risk:R-009']._meta.res_likelihood.approval) === 'approved', 'accepting a suggestion stores it as approved');
  await page.fill('#cbody', 'Suitability sampling starts in January.'); await page.click('[data-a=comment]');
  ok((await page.textContent('#wsin')).includes('Suitability sampling starts in January.'), 'comment posted');
  ok(await page.locator('#wsin .hist .old').count() >= 1, 'history shows archived (replaced) values');
  await page.click('#ws.open .x');
  await go('audit');
  await page.fill('#aq', 'R-015');
  ok((await page.textContent('#atable')).includes('Bastion page (Helena Marsh)'), 'audit trail records who made page changes');

  console.log('Control library load (T1, loader only)');
  const { execFileSync: run } = require('child_process');
  const loadCtl = (ex) => JSON.parse(run('python3', [path.join(__dirname, 'load_controls.py'), path.join(__dirname, 'pack', 'control_library.csv'), ex], { encoding: 'utf8' }));
  const exFile = path.join(__dirname, 'out', 'existing_controls.json');
  require('fs').writeFileSync(exFile, JSON.stringify({ 'AC-01': { frequency: 'Quarterly', owner: 'it-security@corp.example' } }));
  const L1 = loadCtl(exFile);
  const rej = Object.fromEntries(L1.rejected.map(r => [r.control_id, r.reason]));
  ok(Object.keys(rej).sort().join() === 'AC-03,BC-02,VM-01', 'AC-03, BC-02 and VM-01 are rejected');
  ok(/owner_email is blank/.test(rej['AC-03']) && /NIST-CSF-RC.RP.9/.test(rej['BC-02']) && /Continuous/.test(rej['VM-01']), 'each rejected row has a plain reason');
  ok(L1.conflicts.length === 1 && L1.conflicts[0].control_id === 'AC-01' && L1.conflicts[0].fields.frequency.tool === 'Quarterly' && L1.conflicts[0].fields.frequency.file === 'Annual', 'AC-01 is a conflict (Quarterly vs Annual) and is not overwritten');
  ok(L1.created.filter(c => c.ref === 'AC-02').length === 1 && L1.duplicates.includes('AC-02'), 'AC-02 is created once although the file lists it twice');
  const bc = L1.created.find(c => c.ref === 'BC-01'), vm = L1.created.find(c => c.ref === 'VM-02'), fn = L1.created.find(c => c.ref === 'FN-02');
  ok(bc.last_tested === '2026-04-15', 'BC-01 last tested 15/04/2026 reads as 15 April 2026');
  ok(vm.frequency === 'Quarterly', 'VM-02 frequency quarterly reads as Quarterly');
  ok(fn.status === 'Retired', 'FN-02 is loaded as Retired');
  const state = {}; for (const c of L1.created) state[c.ref] = { frequency: c.frequency, owner: c.owner };
  state['AC-01'] = { frequency: 'Quarterly', owner: 'it-security@corp.example' };
  require('fs').writeFileSync(exFile, JSON.stringify(state));
  const L2 = loadCtl(exFile);
  ok(L2.created.length === 0, 'loading the same file again creates no new controls');

  console.log('My overdue issues (T3)');
  await me('person:owen');
  await page.click('#ws.open .x').catch(() => {});
  const mkIssue = (id, ref, due) => act([{ entity: id, attr: 'kind', value: 'issue' }, { entity: id, attr: 'ref', value: ref }, { entity: id, attr: 'name', value: 'Ticket three ' + ref },
    { entity: id, attr: 'severity', value: 'High' }, { entity: id, attr: 'owner', value: 'person:owen' }, { entity: id, attr: 'due', value: due }, { entity: id, attr: 'status', value: 'Open' }], 'issue ' + ref);
  await mkIssue('issue:ISS-T3A', 'ISS-T3A', '2026-11-30');
  await mkIssue('issue:ISS-T3B', 'ISS-T3B', '2026-12-04');
  await go('dashboard');
  const panel = await page.locator('.card', { hasText: 'My overdue issues' }).textContent();
  ok(panel.includes('Ticket three ISS-T3A'), 'an overdue issue I own (due yesterday) appears in My overdue issues');
  ok(!panel.includes('Ticket three ISS-T3B'), 'an issue due today is not shown as overdue');
  const expected = await page.evaluate(() => Object.values(window.rowappState().ents).filter(e => e.kind === 'issue' && e.owner === 'person:owen' && e.overdue).length);
  const listed = await page.locator('.card', { hasText: 'My overdue issues' }).locator('li[data-r]').count();
  ok(listed === expected && expected >= 1, `panel count (${listed}) matches overdue open issues I own (${expected})`);

  console.log('Control report as of a date (T8, part)');
  const oldOwner = await st('control:C-01', 'owner');
  const newOwner = oldOwner === 'person:helena' ? 'person:maya' : 'person:helena';
  await act([{ entity: 'control:C-01', attr: 'owner', value: newOwner }], 'change C-01 owner today');
  await go('controls');
  const nameOf = async id => st(id, 'name');
  await page.fill('#rpt_date', '2026-12-03'); await page.click('#rpt_run');
  ok(await page.textContent('#rpt tr[data-c="control:C-01"] .own') === await nameOf(oldOwner), 'the report as of yesterday shows the previous owner');
  await page.fill('#rpt_date', '2026-12-04'); await page.click('#rpt_run');
  ok(await page.textContent('#rpt tr[data-c="control:C-01"] .own') === await nameOf(newOwner), 'the report as of today shows the new owner');
  ok((await page.locator('#rpt tbody tr').count()) === await page.evaluate(() => Object.values(window.rowappState().ents).filter(e => e.kind === 'control').length), 'the report has a row for every control');
  const [dl] = await Promise.all([page.waitForEvent('download'), page.click('#rpt_csv')]);
  ok(dl.suggestedFilename() === 'controls-as-of-2026-12-04.csv', 'the report exports as CSV');
  await page.click('#live2').catch(() => page.click('#live'));

  console.log('Extended exception for the legacy mainframe (T9, part)');
  const eidMF = 'edge:waiver:EX-MF:against:policy:POL-02';
  const mf = [{ entity: 'waiver:EX-MF', attr: 'kind', value: 'waiver' }, { entity: 'waiver:EX-MF', attr: 'ref', value: 'EX-MF' }, { entity: 'waiver:EX-MF', attr: 'name', value: 'Legacy mainframe encryption at rest' },
    { entity: 'waiver:EX-MF', attr: 'justification', value: 'Mainframe cannot meet encryption at rest until decommission' }, { entity: 'waiver:EX-MF', attr: 'compensating', value: 'Quarterly compensating-control checks' },
    { entity: 'waiver:EX-MF', attr: 'requested_by', value: 'person:theo' }, { entity: 'waiver:EX-MF', attr: 'status', value: 'Requested' }, { entity: 'waiver:EX-MF', attr: 'exception_type', value: 'Extended' },
    { entity: 'waiver:EX-MF', attr: 'expires', value: '2028-05-31' },
    { entity: eidMF, attr: 'from', value: 'waiver:EX-MF' }, { entity: eidMF, attr: 'kind', value: 'against' }, { entity: eidMF, attr: 'to', value: 'policy:POL-02' }, { entity: eidMF, attr: 'rule', value: 'mainframe' }];
  await act(mf, 'request the mainframe exception');
  const noBoard = await act([{ entity: 'waiver:EX-MF', attr: 'approver', value: 'person:helena' }, { entity: 'waiver:EX-MF', attr: 'status', value: 'Approved' }], 'extended exception without Board approval');
  ok(noBoard.held.some(h => h.includes('maximum term')) && await st('waiver:EX-MF', 'status') === 'Requested', 'an extended exception needs Board Risk Committee approval on record');
  await act([{ entity: 'waiver:EX-MF', attr: 'board_approval', value: 'Board Risk Committee approved 20 Nov 2026; minutes BRC-2026-11 item 4' }], 'record Board approval');
  await act([{ entity: 'waiver:EX-MF', attr: 'approver', value: 'person:helena' }, { entity: 'waiver:EX-MF', attr: 'status', value: 'Approved' }], 'approve mainframe exception');
  ok(await st('waiver:EX-MF', 'status') === 'Approved' && await st('waiver:EX-MF', 'expires') === '2028-05-31', 'the mainframe exception is saved with expiry 31 May 2028');
  ok(await st('waiver:EX-MF', 'extended_flag') === 'EXTENDED' && (await st('waiver:EX-MF', 'board_approval')).includes('BRC-2026-11'), 'it is marked extended, with the Board approval and minutes reference');
  await act([{ entity: 'waiver:EX-T9', attr: 'kind', value: 'waiver' }, { entity: 'waiver:EX-T9', attr: 'name', value: 'Long standard exception' }, { entity: 'waiver:EX-T9', attr: 'justification', value: 'x' }, { entity: 'waiver:EX-T9', attr: 'compensating', value: 'y' },
    { entity: 'waiver:EX-T9', attr: 'requested_by', value: 'person:theo' }, { entity: 'waiver:EX-T9', attr: 'status', value: 'Requested' }, { entity: 'waiver:EX-T9', attr: 'expires', value: '2028-05-31' }], 'request a standard exception over 6 months');
  const std = await act([{ entity: 'waiver:EX-T9', attr: 'approver', value: 'person:helena' }, { entity: 'waiver:EX-T9', attr: 'status', value: 'Approved' }], 'approve a standard exception over 6 months');
  ok(std.held.some(h => h.includes('maximum term')) && await st('waiver:EX-T9', 'status') !== 'Approved', 'any other exception with an expiry more than 6 months away is still refused');

  console.log('Audit scope separate from lifecycle (T11, part)');
  await act([{ entity: 'control:C-02', attr: 'in_audit_scope', value: 'No' }], 'C-02 out of audit scope this year');
  ok(await st('control:C-02', 'in_audit_scope') === 'No' && await st('control:C-02', 'status') === 'Active', 'audit scope is recorded separately; C-02 stays Active');
  await go('controls');
  await page.click('tr[data-r="control:C-02"]'); await page.waitForSelector('#ws.open');
  ok(await page.locator('[data-a=plantest]').count() === 1, 'an Active control out of audit scope is still offered for test scheduling');
  await page.click('#ws.open .x');
  await act([{ entity: 'control:C-02', attr: 'in_audit_scope', value: 'Yes' }], 'restore C-02 scope');

  console.log('Close as Asset Decommissioned with review (T12)');
  await act([{ entity: 'issue:ISS-T12', attr: 'kind', value: 'issue' }, { entity: 'issue:ISS-T12', attr: 'ref', value: 'ISS-T12' }, { entity: 'issue:ISS-T12', attr: 'name', value: 'Old mainframe backup job' },
    { entity: 'issue:ISS-T12', attr: 'severity', value: 'Medium' }, { entity: 'issue:ISS-T12', attr: 'owner', value: 'person:owen' }, { entity: 'issue:ISS-T12', attr: 'due', value: '2027-02-01' }, { entity: 'issue:ISS-T12', attr: 'status', value: 'Open' }], 'create issue on a switched-off system');
  const noEv = await act([{ entity: 'issue:ISS-T12', attr: 'closure_reason', value: 'Asset Decommissioned' }, { entity: 'issue:ISS-T12', attr: 'approver', value: 'person:priya' }, { entity: 'issue:ISS-T12', attr: 'status', value: 'Closed' }], 'close without evidence');
  ok(noEv.held.some(h => h.includes('decommission evidence')) && await st('issue:ISS-T12', 'status') === 'Open', 'closing as Asset Decommissioned is refused without evidence');
  await act([{ entity: 'issue:ISS-T12', attr: 'closure_evidence', value: 'Decommission certificate DC-2026-14' }], 'attach evidence');
  const notLead = await act([{ entity: 'issue:ISS-T12', attr: 'closure_reason', value: 'Asset Decommissioned' }, { entity: 'issue:ISS-T12', attr: 'approver', value: 'person:owen' }, { entity: 'issue:ISS-T12', attr: 'status', value: 'Closed' }], 'close approved by a risk manager');
  ok(notLead.held.some(h => h.includes('compliance lead')) && await st('issue:ISS-T12', 'status') === 'Open', 'the approver must be the compliance lead');
  const ok1 = await act([{ entity: 'issue:ISS-T12', attr: 'closure_reason', value: 'Asset Decommissioned' }, { entity: 'issue:ISS-T12', attr: 'approver', value: 'person:priya' }, { entity: 'issue:ISS-T12', attr: 'status', value: 'Closed' }], 'close with evidence and compliance approval');
  ok(await st('issue:ISS-T12', 'status') === 'Closed' && await st('issue:ISS-T12', 'closure_reason') === 'Asset Decommissioned', 'with evidence and compliance approval it closes without a validation test');
  await go('issues');
  ok((await page.locator('#cmtable').textContent()).includes('ISS-T12'), 'the closure is listed for the quarterly committee review');
  await page.selectOption('#cm_dec', 'Reopen'); await page.fill('#cm_comment', 'Committee wants the backup job evidence re-checked');
  await page.click('button[data-cm="issue:ISS-T12"]');
  ok(await st('issue:ISS-T12', 'status') === 'Open' && (await st('issue:ISS-T12', 'committee_comment')).includes('re-checked'), 'the committee can reopen it; it returns to Open with its comment');

  console.log('Persistence and time travel');
  const holdsBefore = await holdCount();
  await page.reload();
  ok(await st('risk:R-015', 'status') === 'Accepted' && await st('issue:ISS-02', 'status') === 'Closed' && await st(tid, 'status') === 'Completed', 'page changes survive a reload (replayed through the gate)');
  ok(await holdCount() === holdsBefore, 'holds made on the page survive a reload too: ' + holdsBefore);
  await page.evaluate(() => window.bastion.setTime('2026-10-01T09:00Z'));
  ok(await st('risk:R-001', 'status') === 'Identified' && await st('risk:R-001', 'likelihood') === undefined, 'on 1 Oct 2026 R-001 was only identified');
  ok((await page.textContent('#banner')).includes('2026-10-01'), 'banner says we are viewing the past');
  await open('risks', 'risk:R-001');
  ok(await page.locator('#wsin [data-a="st:Assessed"]').count() === 0 && (await page.textContent('#wsin')).includes('Read-only'), 'no workflow buttons in the past');
  await page.click('#ws.open .x');
  await page.click('#live');
  ok(await st('risk:R-001', 'status') === 'Mitigated', 'back to live');
  await go('audit'); await page.click('#reset');
  await page.waitForLoadState('load');
  ok(await st('risk:R-015', 'status') === 'Treatment' && await holdCount() === 8, 'reset discards page changes');

  await page.setViewportSize({ width: 420, height: 900 });
  await go('dashboard');
  ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), 'no horizontal overflow on a phone-width screen');
  ok(errors.length === 0, 'no console errors' + (errors.length ? ': ' + errors.join(' | ') : ''));
  await browser.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1) });
