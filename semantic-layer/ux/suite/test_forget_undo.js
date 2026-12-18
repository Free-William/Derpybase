// Regression checks for Forget -> Undo/Redo, confirmation, dashboard cleanup, second retained import and reload:
//   node test_forget_undo.js (needs playwright). Exit code is the number of failures.
const { chromium } = require('playwright');
const { pathToFileURL } = require('url');
const path = require('path');

const SUITE_URL = pathToFileURL(path.resolve(__dirname, 'suite.html')).href;
let fails = 0;
const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };

async function newIsolatedPage(browser) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const p = await ctx.newPage();
  await p.route(/^https?:/, r => r.abort());
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  return { ctx, p, errs };
}

(async () => {
  const browser = await chromium.launch();
  try {
    // 1. Confirm/cancel safety + active dataset Forget + second retained import + Undo/Redo + reload
    {
      const { ctx, p, errs } = await newIsolatedPage(browser);
      await p.goto(SUITE_URL + '?ds=world');
      await p.waitForSelector('#pane-fields .chip', { timeout: 8000 });
      await p.evaluate(() => {
        SUITE_OWN.adoptText('region,val\nEast,100\nWest,200', 'keep.csv');
        SUITE_OWN.adoptText('name,amount\nNorth,12\nSouth,9', 'probe.csv');
        localStorage.setItem('suite.custom.own-probe', JSON.stringify({ names: { amount: 'Amt' } }));
      });
      await p.waitForTimeout(250);

      // Open chooser and click Forget -> must ask first, not delete yet
      await p.evaluate(() => SUITE_APP.chooser(true));
      await p.locator('[data-ds="own-probe"] .ownforget').click();
      await p.waitForTimeout(150);
      ok(await p.locator('#forgetdlg[role="alertdialog"]').count() === 1, 'FG01 clicking Forget opens alertdialog confirmation');
      ok(await p.evaluate(() => !!SUITE.D['own-probe'] && JSON.parse(localStorage['suite.own']).map(x => x.id).includes('own-probe')), 'FG02 opening confirmation does not delete data');

      // Escape cancels and preserves everything
      await p.keyboard.press('Escape');
      await p.waitForTimeout(150);
      ok(await p.locator('#forgetdlg').count() === 0 && await p.evaluate(() => !!SUITE.D['own-probe']), 'FG03 Escape cancels confirmation and preserves rows');

      // Keep button cancels and preserves everything
      await p.locator('[data-ds="own-probe"] .ownforget').click();
      await p.waitForTimeout(150);
      await p.locator('#forgetdlg .owncancel').click();
      await p.waitForTimeout(150);
      ok(await p.locator('#forgetdlg').count() === 0 && await p.evaluate(() => !!SUITE.D['own-probe'] && localStorage.getItem('suite.custom.own-probe') !== null), 'FG04 Keep button cancels confirmation and preserves custom store');

      // Confirm permanent removal on active dataset
      await p.locator('[data-ds="own-probe"] .ownforget').click();
      await p.waitForTimeout(150);
      await p.locator('#forgetdlg .ownconfirm').click();
      await p.waitForTimeout(350);

      const afterActive = await p.evaluate(() => ({
        ds: SUITE_APP.st.ds,
        dsValid: !!SUITE.byId('datasets', SUITE_APP.st.ds),
        probeInD: !!SUITE.D['own-probe'],
        keepInD: Array.isArray(SUITE.D['own-keep']) ? SUITE.D['own-keep'].length : 0,
        storedIds: JSON.parse(localStorage['suite.own'] || '[]').map(x => x.id),
        customProbe: localStorage.getItem('suite.custom.own-probe'),
        toastText: document.querySelector('#toast').textContent,
        toastUndoBtns: document.querySelectorAll('#toast button').length
      }));
      ok(afterActive.dsValid && afterActive.ds !== 'own-probe' && !afterActive.probeInD && !afterActive.storedIds.includes('own-probe') && afterActive.customProbe === null, 'FG05 active Forget removes dataset, fields, rows and custom store and switches cleanly');
      ok(afterActive.keepInD === 2 && afterActive.storedIds.includes('own-keep'), 'FG06 active Forget preserves second retained import (own-keep)');
      ok(/Forgot probe/.test(afterActive.toastText) && afterActive.toastUndoBtns === 0, 'FG07 active Forget shows receipt without Undo button (' + afterActive.toastText + ')');

      // Keyboard Undo and Redo must never select own-probe or throw
      await p.keyboard.press('Escape'); // close chooser
      await p.waitForTimeout(100);
      for (let i = 0; i < 3; i++) { await p.keyboard.press('Control+z'); await p.waitForTimeout(180); }
      const afterUndo = await p.evaluate(() => ({ ds: SUITE_APP.st.ds, valid: !!SUITE.byId('datasets', SUITE_APP.st.ds), probe: !!SUITE.D['own-probe'] }));
      ok(afterUndo.valid && afterUndo.ds !== 'own-probe' && !afterUndo.probe, 'FG08 repeated Ctrl+Z after active Forget stays on valid dataset (' + afterUndo.ds + ')');
      for (let i = 0; i < 3; i++) { await p.keyboard.press('Control+y'); await p.waitForTimeout(180); }
      const afterRedo = await p.evaluate(() => ({ ds: SUITE_APP.st.ds, valid: !!SUITE.byId('datasets', SUITE_APP.st.ds), probe: !!SUITE.D['own-probe'] }));
      ok(afterRedo.valid && afterRedo.ds !== 'own-probe' && !afterRedo.probe, 'FG09 repeated Ctrl+Y (Redo) after active Forget stays on valid dataset (' + afterRedo.ds + ')');

      // Reload preserves valid state and unrelated retained rows
      await p.reload();
      await p.waitForSelector('#pane-fields .chip', { timeout: 8000 });
      await p.waitForTimeout(250);
      const afterReload = await p.evaluate(() => ({
        ds: SUITE_APP.st.ds,
        valid: !!SUITE.byId('datasets', SUITE_APP.st.ds),
        probe: !!SUITE.D['own-probe'],
        keepRows: (SUITE.D['own-keep'] || []).map(r => r.region + ':' + r.val),
        storedIds: JSON.parse(localStorage['suite.own'] || '[]').map(x => x.id)
      }));
      ok(afterReload.valid && !afterReload.probe && afterReload.keepRows.join(',') === 'East:100,West:200' && afterReload.storedIds.join(',') === 'own-keep', 'FG10 reload after active Forget keeps valid dataset and preserves unrelated own-keep rows');
      ok(errs.length === 0, 'FG11 zero pageerrors in active Forget scenario' + (errs.length ? ': ' + errs.join(' | ') : ''));
      await ctx.close();
    }

    // 2. Inactive dataset Forget + Undo/Redo + reload
    {
      const { ctx, p, errs } = await newIsolatedPage(browser);
      await p.goto(SUITE_URL + '?ds=world');
      await p.waitForSelector('#pane-fields .chip', { timeout: 8000 });
      await p.evaluate(() => {
        SUITE_OWN.adoptText('region,val\nEast,100\nWest,200', 'keep.csv');
        SUITE_OWN.adoptText('name,amount\nNorth,12\nSouth,9', 'probe.csv');
        SUITE_APP.pickDataset('world');
      });
      await p.waitForTimeout(250);
      await p.evaluate(() => SUITE_APP.chooser(true));
      await p.locator('[data-ds="own-probe"] .ownforget').click();
      await p.waitForTimeout(150);
      await p.locator('#forgetdlg .ownconfirm').click();
      await p.waitForTimeout(300);

      const afterInactive = await p.evaluate(() => ({
        ds: SUITE_APP.st.ds,
        probe: !!SUITE.D['own-probe'],
        keep: (SUITE.D['own-keep'] || []).length,
        toastText: document.querySelector('#toast').textContent,
        toastUndoBtns: document.querySelectorAll('#toast button').length
      }));
      ok(afterInactive.ds === 'world' && !afterInactive.probe && afterInactive.keep === 2 && /Forgot probe/.test(afterInactive.toastText) && afterInactive.toastUndoBtns === 0, 'FG12 inactive Forget keeps world selected, preserves own-keep, and shows receipt without Undo');

      await p.keyboard.press('Escape');
      await p.waitForTimeout(100);
      for (let i = 0; i < 3; i++) { await p.keyboard.press('Control+z'); await p.waitForTimeout(180); }
      for (let i = 0; i < 3; i++) { await p.keyboard.press('Control+y'); await p.waitForTimeout(180); }
      const afterHistory = await p.evaluate(() => ({ ds: SUITE_APP.st.ds, valid: !!SUITE.byId('datasets', SUITE_APP.st.ds), probe: !!SUITE.D['own-probe'] }));
      ok(afterHistory.valid && afterHistory.ds !== 'own-probe' && !afterHistory.probe, 'FG13 Undo/Redo after inactive Forget never restores forgotten own-probe');

      await p.reload();
      await p.waitForSelector('#pane-fields .chip', { timeout: 8000 });
      await p.waitForTimeout(250);
      const afterReload = await p.evaluate(() => ({ ds: SUITE_APP.st.ds, valid: !!SUITE.byId('datasets', SUITE_APP.st.ds), probe: !!SUITE.D['own-probe'], keep: (SUITE.D['own-keep'] || []).length }));
      ok(afterReload.valid && !afterReload.probe && afterReload.keep === 2, 'FG14 reload after inactive Forget preserves valid selection and own-keep rows');
      ok(errs.length === 0, 'FG15 zero pageerrors in inactive Forget scenario' + (errs.length ? ': ' + errs.join(' | ') : ''));
      await ctx.close();
    }

    // 3. Dashboard sheets referencing forgotten dataset + DO.ownforget + Undo/Redo + reload
    {
      const { ctx, p, errs } = await newIsolatedPage(browser);
      await p.goto(SUITE_URL + '?ds=world');
      await p.waitForSelector('#pane-fields .chip', { timeout: 8000 });
      await p.evaluate(() => {
        SUITE_OWN.adoptText('region,val\nEast,100\nWest,200', 'keep.csv');
        SUITE_ACTIONS.DO.dashstart({});
        SUITE_ACTIONS.DO.dashnew({});
        SUITE_OWN.adoptText('name,amount\nNorth,12\nSouth,9', 'probe.csv');
        SUITE_ACTIONS.DO.dashnew({});
        SUITE_APP.pickDataset('world');
        // Switch back to sheet 2 (own-probe) and invoke DO.ownforget
        SUITE_ACTIONS.DO.dashactive({ sheet: 1 });
      });
      await p.waitForTimeout(300);
      await p.evaluate(() => SUITE_ACTIONS.DO.ownforget({}));
      await p.waitForTimeout(150);
      ok(await p.locator('#forgetdlg[role="alertdialog"]').count() === 1, 'FG16 File/menu DO.ownforget also requires explicit confirmation');
      await p.locator('#forgetdlg .ownconfirm').click();
      await p.waitForTimeout(350);

      const afterDash = await p.evaluate(() => ({
        ds: SUITE_APP.st.ds,
        valid: !!SUITE.byId('datasets', SUITE_APP.st.ds),
        sheets: ((SUITE_APP.st.ext && SUITE_APP.st.ext.dash && SUITE_APP.st.ext.dash.sheets) || []).map(s => s.ds),
        dashOn: !!(SUITE_APP.st.ext && SUITE_APP.st.ext.dash && SUITE_APP.st.ext.dash.on),
        filKeys: Object.keys((SUITE_APP.st.ext && SUITE_APP.st.ext.dash && SUITE_APP.st.ext.dash.fil) || {}),
        toastUndoBtns: document.querySelectorAll('#toast button').length
      }));
      ok(afterDash.valid && afterDash.ds !== 'own-probe' && afterDash.dashOn && afterDash.sheets.join(',') === 'own-keep,world' && !afterDash.filKeys.includes('own-probe') && afterDash.toastUndoBtns === 0, 'FG17 Forget removes dead dashboard sheet and keeps surviving own-keep + world sheets (' + JSON.stringify(afterDash) + ')');

      await p.keyboard.press('Control+z'); await p.waitForTimeout(200);
      await p.keyboard.press('Control+y'); await p.waitForTimeout(200);
      const afterDashHist = await p.evaluate(() => ({
        ds: SUITE_APP.st.ds,
        valid: !!SUITE.byId('datasets', SUITE_APP.st.ds),
        sheets: ((SUITE_APP.st.ext && SUITE_APP.st.ext.dash && SUITE_APP.st.ext.dash.sheets) || []).map(s => s.ds)
      }));
      ok(afterDashHist.valid && afterDashHist.ds !== 'own-probe' && !afterDashHist.sheets.includes('own-probe'), 'FG18 Undo/Redo never resurrects forgotten dashboard sheet');

      await p.reload();
      await p.waitForSelector('#pane-fields .chip', { timeout: 8000 });
      await p.waitForTimeout(250);
      const afterDashReload = await p.evaluate(() => ({
        ds: SUITE_APP.st.ds,
        valid: !!SUITE.byId('datasets', SUITE_APP.st.ds),
        keep: (SUITE.D['own-keep'] || []).length,
        sheets: ((SUITE_APP.st.ext && SUITE_APP.st.ext.dash && SUITE_APP.st.ext.dash.sheets) || []).map(s => s.ds)
      }));
      ok(afterDashReload.valid && afterDashReload.keep === 2 && !afterDashReload.sheets.includes('own-probe'), 'FG19 reload after dashboard Forget stays healthy and preserves own-keep');
      ok(errs.length === 0, 'FG20 zero pageerrors in dashboard Forget scenario' + (errs.length ? ': ' + errs.join(' | ') : ''));
      await ctx.close();
    }

    // 4. Stale URL (?ds=own-probe) and stale saved view after Forget
    {
      const { ctx, p, errs } = await newIsolatedPage(browser);
      await p.goto(SUITE_URL + '?ds=world');
      await p.waitForSelector('#pane-fields .chip', { timeout: 8000 });
      await p.evaluate(() => {
        SUITE_OWN.adoptText('name,amount\nNorth,12\nSouth,9', 'probe.csv');
        localStorage.setItem('suite.saved', JSON.stringify([{ name: 'Stale Probe', at: '2026-12-18 00:00', s: SUITE_VIEWS.state() }]));
        SUITE_OWN.forget('own-probe');
      });
      await p.waitForTimeout(250);

      // Navigate directly to stale URL ?ds=own-probe&s=...
      await p.goto(SUITE_URL + '?ds=own-probe&s=' + encodeURIComponent(JSON.stringify({ filters: [['name', 'North']], ext: {} })));
      await p.waitForSelector('#pane-fields .chip', { timeout: 8000 });
      await p.waitForTimeout(250);
      const afterStaleUrl = await p.evaluate(() => ({
        ds: SUITE_APP.st.ds,
        valid: !!SUITE.byId('datasets', SUITE_APP.st.ds),
        filters: SUITE_APP.st.filters.length,
        marks: document.querySelectorAll('#view .mk').length
      }));
      ok(afterStaleUrl.valid && afterStaleUrl.ds !== 'own-probe' && afterStaleUrl.filters === 0 && afterStaleUrl.marks > 0, 'FG21 stale URL ?ds=own-probe boots cleanly to fallback dataset without leaking stale filters');

      // Opening a saved view whose dataset was forgotten fails gracefully with toast
      const restored = await p.evaluate(() => {
        const saved = JSON.parse(localStorage.getItem('suite.saved') || '[]');
        return SUITE_VIEWS.restore(saved[0].s);
      });
      await p.waitForTimeout(150);
      ok(restored === false && await p.evaluate(() => !!SUITE.byId('datasets', SUITE_APP.st.ds) && /no longer in this browser/.test(document.querySelector('#toast').textContent)), 'FG22 stale saved view refuses cleanly with toast instead of crashing');
      ok(errs.length === 0, 'FG23 zero pageerrors in stale URL and saved-view scenario' + (errs.length ? ': ' + errs.join(' | ') : ''));
      await ctx.close();
    }
  } finally {
    await browser.close();
  }
  console.log('\n' + (fails ? fails + ' FAILED' : 'ALL PASSED'));
  process.exit(fails);
})().catch(e => { console.error(e); process.exit(1); });
