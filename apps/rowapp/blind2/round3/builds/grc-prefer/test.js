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
  await page.selectOption('#f_result', 'Fail'); await page.fill('#c_issue', 'New forms collect date of birth without purpose');
  await page.click('[data-a=complete]');
  ok(await st(tid, 'status') === 'Completed' && await st('control:C-15', 'effectiveness') === 'Ineffective', 'test completed as Fail; control rated Ineffective in the same change');
  ok(await st(tid, 'issues_raised') === 1 && await st('issue:ISS-07', 'status') === 'Open' && await st('issue:ISS-07', 'owner') === 'person:priya', 'issue ISS-07 raised to the control owner');
  ok(await st('req:PRV-2.1', 'gaps') === 1, 'requirement PRV-2.1 now shows a control gap');
  const fx = await act([{ entity: 'control:C-12', attr: 'effectiveness', value: 'Effective' }], 'rate without test');
  ok(fx.held.some(h => h.includes('after a passing test')), 'a control cannot be rated Effective without a passing test');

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
