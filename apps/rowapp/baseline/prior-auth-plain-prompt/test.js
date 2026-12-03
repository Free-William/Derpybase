// Headless smoke test: node test.js
const { chromium } = require('playwright');
const path = require('path');
const url = 'file://' + path.join(__dirname, 'index.html');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(String(e)));
  page.on('dialog', d => d.accept());
  const ok = (cond, msg) => { console.log((cond ? 'PASS ' : 'FAIL ') + msg); if (!cond) process.exitCode = 1; };

  await page.goto(url);
  ok(await page.locator('#qTable tbody tr.q').count() > 0, 'My Queue has rows: ' + await page.locator('#qTable tbody tr.q').count());
  await page.click('[data-tab=open]');
  const openN = await page.locator('#qTable tbody tr.q').count();
  ok(openN >= 30, 'All Open rows: ' + openN);
  await page.fill('#qSearch', 'Quenby');
  ok(await page.locator('#qTable tbody tr.q').count() >= 1, 'search finds showcase member');
  await page.fill('#qSearch', '');
  await page.screenshot({ path: path.join(__dirname, 'shot-queue.png') });

  // Showcase case: MRI, RN user, criteria missing conservative weeks
  await page.click('[data-tab=mine]');
  await page.locator('tr.q', { hasText: 'Quenby' }).first().click();
  await page.waitForSelector('text=Criteria review');
  ok(await page.locator('text=Criteria review').count() === 1, 'case detail opened');
  ok(await page.locator('.flag', { hasText: 'Possible duplicate' }).count() === 1, 'duplicate flag shown');
  ok(await page.locator('.banner.b-bad').count() === 1, 'recommendation: criteria not met');
  // RN cannot deny
  ok(await page.locator('select[data-lf=decision] option[value=Denied], select[data-lf=decision] option:text("Denied")').first().isDisabled(), 'Denied option disabled for RN');
  // update conservative therapy weeks -> meets criteria
  await page.fill('input[data-fact=consWeeks]', '8');
  await page.locator('input[data-fact=consWeeks]').dispatchEvent('change');
  ok(await page.locator('.banner.b-ok').count() === 1, 'after fact edit, recommendation flips to approve');
  await page.screenshot({ path: path.join(__dirname, 'shot-case.png'), fullPage: true });
  await page.click('[data-act=applyRec]');
  await page.click('[data-act=finalize]');
  ok(await page.locator('#letterBody', { hasText: 'Approval of Prior Authorization' }).count() === 1, 'approval letter generated');
  await page.click('[data-close]');
  ok(await page.locator('.pill.p-Approved').first().isVisible(), 'status Approved');

  // RN routes a not-met case to MD
  await page.goto(url + '#/queue');
  await page.click('[data-tab=open]');
  await page.selectOption('[data-qf=status]', 'MD Review');
  const mdRow = page.locator('tr.q', { hasText: 'sleeve gastrectomy' }).first();
  await mdRow.click();
  await page.waitForURL(/#\/case\//);
  // switch to MD (Dr. Castamar u3)
  await page.selectOption('#userSel', 'u3');
  await page.waitForSelector('[data-act=p2p]');
  ok(await page.locator('[data-act=p2p]').count() === 1, 'MD sees P2P button');
  await page.click('[data-act=p2p]');
  await page.click('#p2pSave');
  ok(await page.locator('.banner.b-md', { hasText: 'Peer-to-peer scheduled' }).count() === 1, 'P2P scheduled');
  await page.click('[data-act=p2pDone]');
  await page.check('[name=p2po][value=uphold]');
  await page.fill('#p2pNote', 'Discussed diet program; no additional months documented.');
  await page.click('#p2pOk');
  // try finalize w/o reason -> validation
  await page.selectOption('select[data-lf=decision]', 'Denied');
  await page.click('[data-act=finalize]');
  ok(await page.locator('.modal', { hasText: 'Cannot finalize' }).count() === 1, 'validation blocks denial without reason/rationale');
  await page.click('[data-close]');
  await page.selectOption('select[data-lf=reason]', 'MN01');
  await page.click('[data-act=fillRationale]');
  await page.click('[data-act=finalize]');
  ok(await page.locator('#letterBody', { hasText: 'Notice of Denial' }).count() === 1, 'denial letter generated');
  ok(await page.locator('#letterBody', { hasText: 'appeal' }).count() === 1, 'letter contains appeal rights');
  await page.screenshot({ path: path.join(__dirname, 'shot-letter.png') });
  await page.click('[data-close]');
  // open appeal; Dr. Castamar must be excluded
  await page.click('[data-act=appeal]');
  await page.waitForSelector('.pill:has-text("Appeal of")');
  ok(await page.locator('.flag.red', { hasText: 'cannot review this appeal' }).count() === 1, 'original reviewer excluded from appeal');
  ok(await page.locator('[data-act=claim]').count() === 0, 'claim button hidden for excluded reviewer');

  // RFI flow on pended case with RN Bramwell
  await page.selectOption('#userSel', 'u2');
  await page.goto(url + '#/queue');
  await page.click('[data-tab=pended]');
  await page.selectOption('[data-qf=status]', '');
  await page.locator('tr.q', { hasText: 'Zorvitamab' }).first().click();
  await page.waitForURL(/#\/case\//);
  await page.click('[data-act=rfiResp]');
  await page.click('#simResp');
  await page.click('#saveResp');
  ok(await page.locator('.pill.p-InReview').count() >= 1, 'RFI response returns case to In Review');
  ok(await page.locator('.flag', { hasText: 'exceeds policy limit' }).count() === 1, 'unit cap flag shown');
  await page.click('[data-act=applyRec]');
  ok(await page.locator('input[data-lf=approvedUnits]').inputValue() === '6', 'partial approval to unit cap suggested');
  await page.click('[data-act=finalize]');
  ok(await page.locator('#letterBody', { hasText: 'Partial Approval' }).count() === 1, 'partial approval letter');
  await page.click('[data-close]');

  // Intake: auto-approval
  await page.goto(url + '#/intake'); await page.waitForSelector('#inSubmit');
  await page.fill('#inMember', await page.evaluate(() => S.members[5].id));
  await page.selectOption('#inCode', 'XS-E601');
  await page.selectOption('#inProv', 'PRV-3307719');
  await page.fill('input[data-ifact=ahi]', '25');
  await page.fill('input[data-ifact=studyMonths]', '2');
  await page.locator('input[data-ifact=studyMonths]').dispatchEvent('change');
  ok(await page.locator('#preview', { hasText: 'eligible for auto-approval' }).count() === 1, 'intake pre-review predicts auto-approval');
  await page.click('#inSubmit');
  await page.waitForURL(/#\/case\//);
  ok(await page.locator('.pill.p-Approved').first().isVisible(), 'intake request auto-approved');

  // Intake: missing info -> manual
  await page.goto(url + '#/intake'); await page.waitForSelector('#inSubmit');
  await page.fill('#inMember', await page.evaluate(() => S.members[6].id));
  await page.selectOption('#inCode', 'XS-4380');
  await page.click('#inSubmit');
  await page.waitForSelector('.audit:has-text("missing information")', { timeout: 5000 }).catch(() => {});
  ok(await page.locator('.audit', { hasText: 'missing information' }).count() === 1, 'incomplete intake routed to manual review');

  // Bulk assign
  await page.goto(url + '#/queue');
  await page.click('[data-tab=unassigned]');
  const before = await page.locator('#qTable tbody tr.q').count();
  await page.locator('[data-sel]').first().check();
  await page.click('#bulkMine');
  ok(await page.locator('#qTable tbody tr.q').count() === before - 1, 'bulk assign removes from Unassigned');
  // keyboard
  await page.keyboard.press('j'); await page.keyboard.press('Enter');
  ok(page.url().includes('#/case/'), 'keyboard navigation opens case');

  // Dashboard + policies
  await page.goto(url + '#/dashboard');
  ok(await page.locator('svg').count() >= 3, 'dashboard charts render');
  await page.screenshot({ path: path.join(__dirname, 'shot-dashboard.png'), fullPage: true });
  await page.goto(url + '#/policies');
  ok(await page.locator('.panel').count() === 9, 'policy library lists 9 policies');

  // persistence
  await page.reload();
  ok(await page.evaluate(() => S.cases.some(c => c.type === 'Appeal')), 'state persisted across reload');

  ok(errors.length === 0, 'no console errors' + (errors.length ? ': ' + errors.join(' | ') : ''));
  await browser.close();
})();
