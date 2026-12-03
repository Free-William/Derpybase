const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ acceptDownloads: true, viewport: {width: 1440, height: 900} });
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + e.message));
  const dialogs = [];
  page.on('dialog', async d => { dialogs.push(d.message()); await d.accept(d.type() === 'prompt' ? (d.defaultValue() || 'Test reason') : undefined); });
  await page.goto('file://' + path.resolve('index.html'));
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) process.exitCode = 1; };
  const ev = (f, a) => page.evaluate(f, a);
  ok(await page.locator('.kpi').count() === 6, 'dashboard KPIs render');
  await page.screenshot({path: 'shot_dashboard.png', fullPage: true});

  // matching
  await page.click('nav button[data-view=matching]');
  const before = await ev(() => S.matches.length);
  await page.click('#autoMatchBtn');
  const after = await ev(() => ({n: S.matches.length, rules: S.matches.map(m => m.rule)}));
  ok(after.n > before, `auto-match added ${after.n - before} groups`);
  ok(after.rules.includes('Many-to-one (batch deposit)'), 'many-to-one lockbox matched');
  const unm = await ev(() => ({b: S.bank.filter(b => !b.match).map(b => b.desc), g: S.glt.filter(g => !g.match).map(g => g.desc)}));
  console.log('  unmatched after auto:', JSON.stringify(unm));
  // manual match the wire
  const gid = await ev(() => S.glt.find(g => g.ref === 'WIRE-8812').id), bid = await ev(() => S.bank.find(b => b.amount === -15025).id);
  await page.check(`input[data-id="${gid}"]`); await page.check(`input[data-id="${bid}"]`);
  ok(await page.isEnabled('#manualMatchBtn'), 'manual match enabled for $25 variance');
  await page.click('#manualMatchBtn');
  ok(await ev(() => S.matches.some(m => m.variance === 25)), 'variance match recorded');
  await page.screenshot({path: 'shot_matching.png', fullPage: true});

  // recon 1010
  await ev(() => go('recons', 'US01-1010'));
  await page.click('#pullBtn');
  const u = await ev(() => unexplained(acct('US01-1010')));
  ok(u === 0, 'cash recon ties to zero unexplained after generating items: ' + u);
  ok(await page.isDisabled('#submitBtn'), 'submit blocked while adjustments lack JEs');
  // create JEs for each adjustment item
  for (let k = 0; k < 6; k++) {
    await ev(() => go('recons', 'US01-1010'));
    const btn = page.locator('#itemsTbl button:has-text("Create JE")');
    if (!(await btn.count())) break;
    await btn.first().click();
    await page.click('#jeSubmit');
  }
  ok(await ev(() => S.jes.filter(j => j.source === 'Recon US01-1010' && j.status === 'Pending Approval').length) === 4, '4 JEs submitted for cash adjustments');
  await page.selectOption('#userSel', 'skim');
  const glBefore = await ev(() => acct('US01-1010').gl);
  for (const id of await ev(() => S.jes.filter(j => j.status === 'Pending Approval' && j.source === 'Recon US01-1010').map(j => j.id))) {
    await ev(id => { ui.jeSel = id; go('jes'); }, id);
    await page.click('#jeApprove');
  }
  const after2 = await ev(() => ({gl: acct('US01-1010').gl, u: unexplained(acct('US01-1010')), adj: acct('US01-1010').items.filter(i => i.type === 'Adjustment').length, fees: acct('US01-6200').gl}));
  ok(after2.adj === 0 && after2.u === 0, `JEs posted: GL ${glBefore} -> ${after2.gl}, adjustments cleared, unexplained ${after2.u}, bank fees GL ${after2.fees}`);
  await page.screenshot({path: 'shot_je.png', fullPage: true});
  const mm = await ev(() => ({ub: S.bank.filter(b => !b.match).length, ug: S.glt.filter(g => !g.match).length, v: S.matches.filter(m => m.variance).length}));
  ok(mm.ub === 0 && mm.ug === 3 && mm.v === 0, 'posted JEs auto-matched to bank lines; only 3 timing GL items open: ' + JSON.stringify(mm));
  // submit as preparer
  await page.selectOption('#userSel', 'mchen');
  await ev(() => go('recons', 'US01-1010'));
  ok(await page.isEnabled('#submitBtn'), 'submit enabled once tied');
  await page.click('#submitBtn');
  ok(await ev(() => acct('US01-1010').status) === 'Prepared', 'cash recon prepared');
  ok(await page.locator('#approveBtn').count() === 0, 'preparer has no approve button');
  await page.selectOption('#userSel', 'dpatel');
  await ev(() => go('recons', 'US01-1010'));
  await page.click('#approveBtn');
  ok(await ev(() => acct('US01-1010').status) === 'Approved', 'reviewer approved cash recon');
  await page.screenshot({path: 'shot_recon.png', fullPage: true});

  // attachment flow on an item-less account + reject flow
  await page.selectOption('#userSel', 'mchen');
  await ev(() => go('recons', 'US01-1210'));
  ok(await page.isDisabled('#submitBtn'), '1210 submit blocked without attachment');
  await page.setInputFiles('#fileInp', {name: 'EO_reserve_Nov26.xlsx', mimeType: 'application/octet-stream', buffer: Buffer.from('x'.repeat(2048))});
  ok(await page.isEnabled('#submitBtn'), '1210 submit enabled after attachment');
  await page.click('#submitBtn');
  await page.selectOption('#userSel', 'dpatel');
  await ev(() => go('recons', 'US01-1210'));
  await page.click('#rejectBtn');
  ok(await ev(() => acct('US01-1210').status) === 'Rejected', 'reject with reason works');

  // add an item to suspense and check threshold logic
  await page.selectOption('#userSel', 'mchen');
  await ev(() => go('recons', 'US01-2600'));
  await page.click('#addItemBtn');
  ok(await ev(() => unexplained(acct('US01-2600'))) === 0, 'new item defaults to unexplained amount');

  // auto cert
  await page.click('nav button[data-view=recons]');
  await page.click('#autoCertBtn');
  const ac = await ev(() => recons().filter(a => a.status === 'Auto-Certified').map(a => a.id));
  ok(ac.length >= 2, 'auto-certified: ' + ac.join(','));
  await page.screenshot({path: 'shot_recons.png', fullPage: true});

  // tasks: T05 submit by mchen
  await page.click('nav button[data-view=tasks]');
  const t05 = await ev(() => { const t = S.tasks.find(t => t.id === 'T05'); return t.links.map(id => acct(id).status); });
  console.log('  T05 links', t05);
  // flux
  await page.click('nav button[data-view=flux]');
  const fl = page.locator('input[data-flux]').first();
  const fid = await fl.getAttribute('data-flux');
  await fl.fill('Driven by seasonal Q4 billings'); await fl.dispatchEvent('change');
  ok(await ev(id => acct(id).flux, fid) === 'Driven by seasonal Q4 billings', 'flux explanation saved for ' + fid);
  // export
  await page.click('nav button[data-view=recons]');
  const [dl] = await Promise.all([page.waitForEvent('download'), page.click('text=Export CSV')]);
  ok((await ev(() => window.__lastCSV)).split('\n').length === 31, 'recon CSV export rows');
  // persistence
  await page.reload();
  ok(await ev(() => acct('US01-1010').status) === 'Approved', 'state persists across reload');
  await page.click('nav button[data-view=audit]');
  console.log('  audit events', await page.locator('#auditTbl tr').count() - 1);
  await page.click('nav button[data-view=dashboard]');
  await page.screenshot({path: 'shot_dashboard2.png', fullPage: true});
  console.log('dialogs:', dialogs.length);
  ok(errors.length === 0, 'no console errors ' + JSON.stringify(errors));
  await browser.close();
})();
