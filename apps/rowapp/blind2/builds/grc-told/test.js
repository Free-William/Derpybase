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

  await t('no page errors', async () => { assert.deepStrictEqual(errors, []); });

  await browser.close();
  console.log(`\n${passed} passed, ${failed} failed`);
  process.exit(failed ? 1 : 0);
})();
