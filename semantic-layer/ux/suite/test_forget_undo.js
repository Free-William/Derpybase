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
      await p.waitForTimeout(100);
      await p.locator('#forgetdlg .ownconfirm').click();
      // Immediate check (before async fallback chunk finishes): stale Undo button must be gone right away
      const immediateActive = await p.evaluate(() => ({
        toastText: document.querySelector('#toast').textContent,
        toastUndoBtns: document.querySelectorAll('#toast button').length
      }));
      await p.waitForFunction(() => !!SUITE.byId('datasets', SUITE_APP.st.ds) && SUITE_APP.st.ds !== 'own-probe' && SUITE.ready([SUITE_APP.st.ds]) && /Forgot probe/.test(document.querySelector('#toast').textContent), { timeout: 8000 });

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
      ok(/Forgot probe/.test(immediateActive.toastText) && immediateActive.toastUndoBtns === 0 && /Forgot probe/.test(afterActive.toastText) && afterActive.toastUndoBtns === 0, 'FG07 active Forget clears stale Undo immediately and shows receipt without Undo button (' + afterActive.toastText + ')');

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

    // 5. Two-tab isolation: Forget in Tab A must not erase Tab B's keep, Tab B import must not resurrect probe, fresh-tab row verification, same-name reimport
    {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const errs = [];
      const openTab = async () => {
        const page = await ctx.newPage();
        await page.route(/^https?:/, r => r.abort());
        page.on('pageerror', e => errs.push(e.message));
        await page.goto(SUITE_URL + '?ds=world');
        await page.waitForSelector('#pane-fields .chip', { timeout: 8000 });
        return page;
      };
      const checkFreshTab = async () => {
        const fresh = await openTab();
        const snap = await fresh.evaluate(() => {
          const stored = JSON.parse(localStorage.getItem('suite.own') || '[]');
          const rowsOf = (id) => (SUITE.D[id] || []).map(r => r.region + ':' + r.val).join(',');
          return {
            storedIds: stored.map(x => x.id),
            probeRows: rowsOf('own-probe'),
            keepRows: rowsOf('own-keep'),
            thirdRows: rowsOf('own-third'),
            probeLoaded: !!SUITE.D['own-probe']
          };
        });
        await fresh.close();
        return snap;
      };

      const tabA = await openTab();
      await tabA.evaluate(() => SUITE_OWN.adoptText('region,val\nEast,100\nWest,200', 'probe.csv'));
      const afterStep1 = await checkFreshTab();
      ok(afterStep1.storedIds.join(',') === 'own-probe' && afterStep1.probeRows === 'East:100,West:200', 'FG24 multi-tab step 1: fresh tab sees own-probe rows (' + JSON.stringify(afterStep1) + ')');

      const tabB = await openTab();
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nNorth,10\nSouth,20', 'keep.csv'));
      const afterStep2 = await checkFreshTab();
      ok(afterStep2.storedIds.join(',') === 'own-keep,own-probe' && afterStep2.keepRows === 'North:10,South:20' && afterStep2.probeRows === 'East:100,West:200', 'FG25 multi-tab step 2: fresh tab sees both own-keep and own-probe rows (' + JSON.stringify(afterStep2) + ')');

      // In Tab A, forget probe via real chooser + confirmation controls
      await tabA.evaluate(() => SUITE_APP.chooser(true));
      await tabA.locator('[data-ds="own-probe"] .ownforget').click();
      await tabA.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      await tabA.locator('#forgetdlg .ownconfirm').click();
      await tabA.waitForFunction(() => /Forgot probe/.test(document.querySelector('#toast').textContent) && document.querySelectorAll('#toast button').length === 0, { timeout: 5000 });

      const afterStep3 = await checkFreshTab();
      ok(afterStep3.storedIds.join(',') === 'own-keep' && !afterStep3.probeLoaded && afterStep3.keepRows === 'North:10,South:20', 'FG26 multi-tab step 3: Forget in Tab A preserves Tab B own-keep and removes own-probe in fresh tab (' + JSON.stringify(afterStep3) + ')');

      // Tab B must invalidate stale own-probe (via storage event or sync)
      await tabB.waitForTimeout(150);
      const tabBAfterForget = await tabB.evaluate(() => ({
        probeInD: !!SUITE.D['own-probe'],
        probeInDatasets: !!SUITE.byId('datasets', 'own-probe'),
        keepInD: (SUITE.D['own-keep'] || []).length
      }));
      ok(!tabBAfterForget.probeInD && !tabBAfterForget.probeInDatasets && tabBAfterForget.keepInD === 2, 'FG27 Tab B invalidates stale forgotten own-probe while keeping own-keep (' + JSON.stringify(tabBAfterForget) + ')');

      // In Tab B, import third.csv -> must NEVER resurrect own-probe
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nAlpha,1\nBeta,2', 'third.csv'));
      const afterStep4 = await checkFreshTab();
      ok(afterStep4.storedIds.join(',') === 'own-third,own-keep' && !afterStep4.probeLoaded && afterStep4.thirdRows === 'Alpha:1,Beta:2' && afterStep4.keepRows === 'North:10,South:20', 'FG28 multi-tab step 4: importing third.csv in Tab B never resurrects own-probe (' + JSON.stringify(afterStep4) + ')');

      // Deliberate same-name reimport of probe.csv with NEW rows after deletion
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nFreshA,777\nFreshB,888', 'probe.csv'));
      const afterReimport = await checkFreshTab();
      ok(afterReimport.storedIds.join(',') === 'own-probe,own-third,own-keep' && afterReimport.probeRows === 'FreshA:777,FreshB:888' && afterReimport.keepRows === 'North:10,South:20' && afterReimport.thirdRows === 'Alpha:1,Beta:2', 'FG29 deliberate same-name reimport after deletion persists new rows without resurrecting old ones (' + JSON.stringify(afterReimport) + ')');

      // Active-in-Tab-B invalidation: Tab B currently viewing own-probe, Tab A forgets own-probe -> Tab B switches off cleanly & Ctrl+Z is safe
      await tabA.evaluate(() => { SUITE_OWN.sync({ quiet: true }); SUITE_OWN.forget('own-probe', { msg: 'Forgot probe — removed from this browser' }); });
      await tabB.waitForFunction(() => SUITE_APP.st.ds !== 'own-probe' && !SUITE.D['own-probe'] && !!SUITE.byId('datasets', SUITE_APP.st.ds), { timeout: 5000 });
      await tabB.keyboard.press('Control+z');
      await tabB.waitForTimeout(150);
      const tabBActiveInvalidated = await tabB.evaluate(() => ({
        ds: SUITE_APP.st.ds,
        valid: !!SUITE.byId('datasets', SUITE_APP.st.ds),
        probeInD: !!SUITE.D['own-probe'],
        storedIds: JSON.parse(localStorage.getItem('suite.own') || '[]').map(x => x.id)
      }));
      ok(tabBActiveInvalidated.valid && tabBActiveInvalidated.ds !== 'own-probe' && !tabBActiveInvalidated.probeInD && !tabBActiveInvalidated.storedIds.includes('own-probe'), 'FG30a forgetting active own-probe in Tab A invalidates Tab B active view cleanly and keeps Ctrl+Z safe (' + JSON.stringify(tabBActiveInvalidated) + ')');

      // No-args SUITE_OWN.keep() in Tab B must never rewrite stale datasets back into localStorage
      await tabB.evaluate(() => SUITE_OWN.keep());
      const afterNoArgKeep = await checkFreshTab();
      ok(afterNoArgKeep.storedIds.join(',') === 'own-third,own-keep' && !afterNoArgKeep.probeLoaded, 'FG30b no-arg SUITE_OWN.keep() never resurrects forgotten datasets (' + JSON.stringify(afterNoArgKeep) + ')');
      ok(errs.length === 0, 'FG30 zero pageerrors in multi-tab scenario' + (errs.length ? ': ' + errs.join(' | ') : ''));
      await ctx.close();
    }

    // 6. Write-failure guard: if browser storage refuses the write, Forget must NOT show permanent-removal receipt
    {
      const { ctx, p, errs } = await newIsolatedPage(browser);
      await p.goto(SUITE_URL + '?ds=world');
      await p.waitForSelector('#pane-fields .chip', { timeout: 8000 });
      await p.evaluate(() => SUITE_OWN.adoptText('name,amount\nNorth,12\nSouth,9', 'probe.csv'));
      await p.evaluate(() => {
        const orig = Storage.prototype.setItem;
        window.__restoreSetItem = () => { Storage.prototype.setItem = orig; };
        Storage.prototype.setItem = function (k, v) {
          if (k === 'suite.own') throw new DOMException('Simulated storage block', 'QuotaExceededError');
          return orig.call(this, k, v);
        };
      });
      await p.evaluate(() => SUITE_APP.chooser(true));
      await p.locator('[data-ds="own-probe"] .ownforget').click();
      await p.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      await p.locator('#forgetdlg .ownconfirm').click();
      await p.waitForTimeout(100);
      const afterBlock = await p.evaluate(() => {
        window.__restoreSetItem();
        return {
          probeStillInStorage: JSON.parse(localStorage.getItem('suite.own') || '[]').some(x => x.id === 'own-probe'),
          probeStillInD: !!SUITE.D['own-probe'],
          toastText: document.querySelector('#toast').textContent,
          toastUndoBtns: document.querySelectorAll('#toast button').length
        };
      });
      ok(afterBlock.probeStillInStorage && afterBlock.probeStillInD && /Could not remove/.test(afterBlock.toastText) && !/removed from this browser/.test(afterBlock.toastText) && afterBlock.toastUndoBtns === 0, 'FG31 storage write failure blocks permanent-removal receipt and keeps memory aligned with storage (' + JSON.stringify(afterBlock) + ')');
      ok(errs.length === 0, 'FG32 zero pageerrors in write-failure scenario' + (errs.length ? ': ' + errs.join(' | ') : ''));
      await ctx.close();
    }

    // 7. Modal focus trap on #forgetdlg (Tab + Shift+Tab + inert background + Escape return + post-confirm surviving focus)
    {
      const { ctx, p, errs } = await newIsolatedPage(browser);
      await p.goto(SUITE_URL + '?ds=world');
      await p.waitForSelector('#pane-fields .chip', { timeout: 8000 });
      await p.evaluate(() => {
        SUITE_OWN.adoptText('region,val\nEast,100\nWest,200', 'keep.csv');
        SUITE_OWN.adoptText('name,amount\nNorth,12\nSouth,9', 'probe.csv');
      });
      await p.evaluate(() => SUITE_APP.chooser(true));
      await p.locator('[data-ds="own-probe"] .ownforget').click();
      await p.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });

      const modalInit = await p.evaluate(() => ({
        inDialog: !!document.getElementById('forgetdlg').contains(document.activeElement),
        activeClass: document.activeElement.className,
        menubarInert: !!document.getElementById('menubar').inert,
        chooserInert: !!document.getElementById('chooser').inert
      }));
      const fwd = [];
      for (let i = 0; i < 6; i++) {
        await p.keyboard.press('Tab');
        fwd.push(await p.evaluate(() => ({
          inDialog: !!document.getElementById('forgetdlg').contains(document.activeElement),
          cls: document.activeElement.className,
          tag: document.activeElement.tagName
        })));
      }
      const bwd = [];
      for (let i = 0; i < 4; i++) {
        await p.keyboard.press('Shift+Tab');
        bwd.push(await p.evaluate(() => ({
          inDialog: !!document.getElementById('forgetdlg').contains(document.activeElement),
          cls: document.activeElement.className,
          tag: document.activeElement.tagName
        })));
      }
      ok(modalInit.inDialog && /owncancel/.test(modalInit.activeClass) && modalInit.menubarInert && modalInit.chooserInert && fwd.every(x => x.inDialog) && bwd.every(x => x.inDialog) && new Set(fwd.map(x => x.cls)).size === 3 && new Set(bwd.map(x => x.cls)).size === 3, 'FG33 #forgetdlg makes background inert and traps Tab & Shift+Tab across all 3 dialog controls without escaping (' + JSON.stringify({ modalInit, fwd: fwd.map(x => x.cls), bwd: bwd.map(x => x.cls) }) + ')');

      // Escape returns focus to trigger and restores inertness
      await p.keyboard.press('Escape');
      const afterEsc = await p.evaluate(() => ({
        dlgCount: document.querySelectorAll('#forgetdlg').length,
        chooserOpen: !document.getElementById('chooser').hidden,
        menubarInert: !!document.getElementById('menubar').inert,
        focusedTrigger: !!(document.activeElement && document.activeElement.classList.contains('ownforget') && document.activeElement.closest('[data-ds="own-probe"]'))
      }));
      ok(afterEsc.dlgCount === 0 && afterEsc.chooserOpen && !afterEsc.menubarInert && afterEsc.focusedTrigger, 'FG34 Escape closes #forgetdlg, restores background interactivity and returns focus to trigger (' + JSON.stringify(afterEsc) + ')');

      // Confirm from chooser moves focus to a surviving chooser control (not BODY)
      await p.keyboard.press('Enter'); // re-open #forgetdlg from focused .ownforget trigger
      await p.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      await p.keyboard.press('Tab'); // Keep -> Forget permanently
      await p.keyboard.press('Enter');
      const afterChooserConfirm = await p.evaluate(() => ({
        tag: document.activeElement.tagName,
        connected: document.activeElement.isConnected,
        inChooser: !!document.getElementById('chooser').contains(document.activeElement),
        menubarInert: !!document.getElementById('menubar').inert
      }));
      ok(afterChooserConfirm.tag !== 'BODY' && afterChooserConfirm.connected && afterChooserConfirm.inChooser && !afterChooserConfirm.menubarInert, 'FG35 confirming from chooser moves focus to a surviving chooser control (' + JSON.stringify(afterChooserConfirm) + ')');

      // Confirm from DO.ownforget (chooser closed) moves focus to a surviving app control (not BODY)
      await p.evaluate(() => { SUITE_APP.chooser(false); SUITE_APP.pickDataset('own-keep'); SUITE_ACTIONS.DO.ownforget({}); });
      await p.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      await p.locator('#forgetdlg .ownconfirm').click();
      const afterMenuConfirm = await p.evaluate(() => ({
        tag: document.activeElement.tagName,
        id: document.activeElement.id,
        connected: document.activeElement.isConnected,
        menubarInert: !!document.getElementById('menubar').inert
      }));
      ok(afterMenuConfirm.tag !== 'BODY' && afterMenuConfirm.connected && !afterMenuConfirm.menubarInert, 'FG36 confirming from DO.ownforget moves focus to a surviving control (' + JSON.stringify(afterMenuConfirm) + ')');
      await p.waitForTimeout(1000);
      const afterMenuConfirmSettled = await p.evaluate(() => ({
        tag: document.activeElement.tagName,
        id: document.activeElement.id,
        connected: document.activeElement.isConnected,
        loading: document.body.classList.contains('loading'),
        menubarInert: !!document.getElementById('menubar').inert
      }));
      ok(afterMenuConfirmSettled.tag !== 'BODY' && afterMenuConfirmSettled.connected && !afterMenuConfirmSettled.loading && !afterMenuConfirmSettled.menubarInert, 'FG36b confirming from DO.ownforget keeps focus on a surviving control after async fallback view finishes rendering (' + JSON.stringify(afterMenuConfirmSettled) + ')');
      ok(errs.length === 0, 'FG37 zero pageerrors in modal focus-trap scenario' + (errs.length ? ': ' + errs.join(' | ') : ''));
      await ctx.close();
    }

    // 8. Delayed fallback chunk load: stale Undo button must clear immediately while chunk is still loading
    {
      const { ctx, p, errs } = await newIsolatedPage(browser);
      await p.goto(SUITE_URL + '?ds=world');
      await p.waitForSelector('#pane-fields .chip', { timeout: 8000 });
      await p.evaluate(() => {
        SUITE_OWN.adoptText('name,amount\nNorth,12\nSouth,9', 'probe.csv');
        // Artificially delay SUITE.load by 550ms to simulate slow chunk load of fallback dataset
        const origLoad = SUITE.load;
        SUITE.load = function (ids, opts) {
          return new Promise(resolve => setTimeout(() => resolve(origLoad(ids, opts)), 550));
        };
      });
      await p.evaluate(() => SUITE_APP.chooser(true));
      await p.locator('[data-ds="own-probe"] .ownforget').click();
      await p.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      await p.locator('#forgetdlg .ownconfirm').click();
      // Sample while the 550ms fallback chunk load is STILL pending!
      await p.waitForTimeout(80);
      const midLoad = await p.evaluate(() => ({
        loading: document.body.classList.contains('loading'),
        toastText: document.querySelector('#toast').textContent,
        toastUndoBtns: document.querySelectorAll('#toast button').length
      }));
      await p.waitForFunction(() => !document.body.classList.contains('loading') && !!SUITE.byId('datasets', SUITE_APP.st.ds) && SUITE_APP.st.ds !== 'own-probe' && document.querySelectorAll('#view .mk').length > 0, { timeout: 8000 });
      const postLoad = await p.evaluate(() => ({
        ds: SUITE_APP.st.ds,
        toastText: document.querySelector('#toast').textContent,
        toastUndoBtns: document.querySelectorAll('#toast button').length,
        activeTag: document.activeElement ? document.activeElement.tagName : '',
        activeConnected: !!(document.activeElement && document.activeElement.isConnected)
      }));
      ok(midLoad.loading && /Forgot probe/.test(midLoad.toastText) && midLoad.toastUndoBtns === 0 && /Forgot probe/.test(postLoad.toastText) && postLoad.toastUndoBtns === 0 && postLoad.activeTag !== 'BODY' && postLoad.activeConnected, 'FG38 delayed fallback chunk clears stale Undo immediately during load, keeps permanent-removal receipt after load, and preserves focus (' + JSON.stringify({ midLoad, postLoad }) + ')');
      ok(errs.length === 0, 'FG39 zero pageerrors in delayed-chunk scenario' + (errs.length ? ': ' + errs.join(' | ') : ''));
      await ctx.close();
    }

    // 9. Stale Forget confirmation vs cross-tab replacement (Codex repro, no-event race, equal-sized, legacy no-rev, session-only, schema change)
    {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const errs = [];
      const openTab = async () => {
        const page = await ctx.newPage();
        await page.route(/^https?:/, r => r.abort());
        page.on('pageerror', e => errs.push(e.message));
        await page.goto(SUITE_URL + '?ds=world');
        await page.waitForSelector('#pane-fields .chip', { timeout: 8000 });
        return page;
      };
      const freshSnap = async () => {
        const fresh = await openTab();
        const snap = await fresh.evaluate(() => ({
          ids: JSON.parse(localStorage.getItem('suite.own') || '[]').map(x => x.id),
          rows: SUITE.D['own-probe'] || null
        }));
        await fresh.close();
        return snap;
      };

      // FG40: Exact Codex two-tab replacement while 2-row #forgetdlg is open (storage event invalidates dialog + refreshes Tab A & semantic cache)
      const tabA = await openTab();
      await tabA.evaluate(() => SUITE_OWN.adoptText('region,val\nEast,100\nWest,200', 'probe.csv'));
      const tabB = await openTab();
      await tabA.evaluate(() => SUITE_APP.chooser(true));
      await tabA.locator('[data-ds="own-probe"] .ownforget').click();
      await tabA.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nNorth,9\nSouth,8\nCentral,7', 'probe.csv'));
      await tabA.waitForFunction(() => document.querySelectorAll('#forgetdlg').length === 0 && (SUITE.D['own-probe'] || []).length === 3, { timeout: 5000 });
      const tabAAfterReplace = await tabA.evaluate(() => ({
        dlgCount: document.querySelectorAll('#forgetdlg').length,
        rows: (SUITE.D['own-probe'] || []).map(r => r.region + ':' + r.val).join(','),
        toast: document.querySelector('#toast').textContent,
        toastUndoBtns: document.querySelectorAll('#toast button').length,
        menubarInert: !!document.getElementById('menubar').inert
      }));
      const fresh40 = await freshSnap();
      ok(tabAAfterReplace.dlgCount === 0 && !tabAAfterReplace.menubarInert && tabAAfterReplace.rows === 'North:9,South:8,Central:7' && /replaced in another tab/.test(tabAAfterReplace.toast) && tabAAfterReplace.toastUndoBtns === 0 && fresh40.ids.join(',') === 'own-probe' && (fresh40.rows || []).map(r => r.region + ':' + r.val).join(',') === 'North:9,South:8,Central:7', 'FG40 cross-tab replacement invalidates stale #forgetdlg, refreshes Tab A rows and preserves 3-row replacement in fresh tab (' + JSON.stringify({ tabAAfterReplace, fresh40 }) + ')');

      // FG41: Race / no-storage-event path: Tab A clicks Forget permanently BEFORE storage event or sync runs
      await tabA.evaluate(() => SUITE_APP.chooser(true));
      await tabA.locator('[data-ds="own-probe"] .ownforget').click();
      await tabA.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      // Mutate localStorage directly in Tab A (same window does NOT receive a storage event) to simulate clicking confirm before cross-tab sync arrives
      await tabA.evaluate(() => {
        const list = JSON.parse(localStorage.getItem('suite.own') || '[]');
        list[0].rev = 'other-tab:99:' + Date.now();
        list[0].rows = [['Alpha', 11], ['Beta', 22], ['Gamma', 33], ['Delta', 44]];
        localStorage.setItem('suite.own', JSON.stringify(list));
      });
      await tabA.locator('#forgetdlg .ownconfirm').click();
      await tabA.waitForTimeout(150);
      const tabAAfterStaleClick = await tabA.evaluate(() => ({
        dlgCount: document.querySelectorAll('#forgetdlg').length,
        rows: (SUITE.D['own-probe'] || []).map(r => r.region + ':' + r.val).join(','),
        toast: document.querySelector('#toast').textContent,
        toastUndoBtns: document.querySelectorAll('#toast button').length,
        focusedTag: document.activeElement ? document.activeElement.tagName : ''
      }));
      const fresh41 = await freshSnap();
      ok(tabAAfterStaleClick.dlgCount === 0 && tabAAfterStaleClick.rows === 'Alpha:11,Beta:22,Gamma:33,Delta:44' && /kept the newer version/.test(tabAAfterStaleClick.toast) && !/removed from this browser/.test(tabAAfterStaleClick.toast) && tabAAfterStaleClick.toastUndoBtns === 0 && tabAAfterStaleClick.focusedTag !== 'BODY' && fresh41.ids.join(',') === 'own-probe' && (fresh41.rows || []).length === 4, 'FG41 clicking Forget permanently on stale confirmation before sync refuses deletion, preserves replacement and syncs Tab A (' + JSON.stringify({ tabAAfterStaleClick, fresh41 }) + ')');

      // FG42: Fresh second confirmation against updated 4-row version removes cleanly
      await tabA.locator('[data-ds="own-probe"] .ownforget').click();
      await tabA.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      const freshDesc = await tabA.locator('#forgetdlg-desc').innerText();
      await tabA.locator('#forgetdlg .ownconfirm').click();
      await tabA.waitForFunction(() => /Forgot probe/.test(document.querySelector('#toast').textContent), { timeout: 5000 });
      const fresh42 = await freshSnap();
      ok(/4 rows/.test(freshDesc) && fresh42.ids.length === 0 && fresh42.rows === null, 'FG42 fresh confirmation shows updated 4 rows and removes cleanly (' + JSON.stringify({ freshDesc, fresh42 }) + ')');

      // FG43: Equal-sized replacement (2 rows -> 2 different rows): both cross-tab sync AND no-event stale-confirm guard
      await tabA.evaluate(() => SUITE_OWN.adoptText('region,val\nEast,100\nWest,200', 'probe.csv'));
      await tabA.evaluate(() => SUITE_APP.chooser(true));
      await tabA.locator('[data-ds="own-probe"] .ownforget').click();
      await tabA.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nNorth,9\nSouth,8', 'probe.csv'));
      await tabA.waitForFunction(() => document.querySelectorAll('#forgetdlg').length === 0 && (SUITE.D['own-probe'] || []).map(r => r.region).join(',') === 'North,South', { timeout: 5000 });
      // Also test no-event equal-sized replacement on direct stale confirm
      await tabA.locator('[data-ds="own-probe"] .ownforget').click();
      await tabA.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      await tabA.evaluate(() => {
        const list = JSON.parse(localStorage.getItem('suite.own') || '[]');
        list[0].rev = 'other-tab:100:' + Date.now();
        list[0].rows = [['Up', 1], ['Down', 2]];
        localStorage.setItem('suite.own', JSON.stringify(list));
      });
      await tabA.locator('#forgetdlg .ownconfirm').click();
      await tabA.waitForTimeout(150);
      const fresh43 = await freshSnap();
      ok(fresh43.ids.join(',') === 'own-probe' && (fresh43.rows || []).map(r => r.region + ':' + r.val).join(',') === 'Up:1,Down:2', 'FG43 equal-sized replacements (2 rows -> 2 rows) invalidate stale dialog and refuse stale deletion (' + JSON.stringify(fresh43) + ')');

      // FG44: Legacy stored entry (no .rev field) with equal size & identical first/last rows (only middle row changed)
      await tabA.evaluate(() => {
        const list = JSON.parse(localStorage.getItem('suite.own') || '[]');
        delete list[0].rev;
        list[0].rows = [['First', 1], ['MiddleOld', 2], ['Last', 3]];
        localStorage.setItem('suite.own', JSON.stringify(list));
        SUITE_OWN.sync({ quiet: true });
        SUITE_APP.chooser(true);
      });
      await tabA.locator('[data-ds="own-probe"] .ownforget').click();
      await tabA.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      await tabA.evaluate(() => {
        const list = JSON.parse(localStorage.getItem('suite.own') || '[]');
        delete list[0].rev;
        list[0].rows = [['First', 1], ['MiddleNew', 999], ['Last', 3]];
        localStorage.setItem('suite.own', JSON.stringify(list));
      });
      await tabA.locator('#forgetdlg .ownconfirm').click();
      await tabA.waitForTimeout(150);
      const fresh44 = await freshSnap();
      ok(fresh44.ids.join(',') === 'own-probe' && (fresh44.rows || []).map(r => r.region + ':' + r.val).join(',') === 'First:1,MiddleNew:999,Last:3', 'FG44 legacy entry without .rev detects equal-sized middle-row replacement and preserves it (' + JSON.stringify(fresh44) + ')');

      // FG45: Session-only (unpersisted) dataset in Tab A vs persisted same-name replacement in storage
      await tabA.evaluate(() => {
        localStorage.setItem('suite.own', '[]');
        SUITE_OWN.sync({ quiet: true });
        const orig = Storage.prototype.setItem;
        Storage.prototype.setItem = function (k, v) {
          if (k === 'suite.own') throw new DOMException('Simulated block on import', 'QuotaExceededError');
          return orig.call(this, k, v);
        };
        try { SUITE_OWN.adoptText('region,val\nTempA,1\nTempB,2', 'probe.csv'); } finally { Storage.prototype.setItem = orig; }
        SUITE_APP.chooser(true);
      });
      await tabA.locator('[data-ds="own-probe"] .ownforget').click();
      await tabA.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      await tabA.evaluate(() => {
        localStorage.setItem('suite.own', JSON.stringify([{
          id: 'own-probe', title: 'probe', rev: 'other-tab:persisted:' + Date.now(),
          fields: [
            { field: 'region', kind: 'dim', label: 'Region', unit: '', about: 'from your file', source_field: 'region', synthetic: '0', agg: '', scale: '' },
            { field: 'val', kind: 'measure', label: 'Val', unit: '', about: 'from your file', source_field: 'val', synthetic: '0', agg: 'sum', scale: '' }
          ],
          cols: ['region', 'val'],
          rows: [['Saved1', 50], ['Saved2', 60], ['Saved3', 70]]
        }]));
      });
      await tabA.locator('#forgetdlg .ownconfirm').click();
      await tabA.waitForTimeout(150);
      const fresh45 = await freshSnap();
      ok(fresh45.ids.join(',') === 'own-probe' && (fresh45.rows || []).map(r => r.region + ':' + r.val).join(',') === 'Saved1:50,Saved2:60,Saved3:70', 'FG45 unpersisted session-only Forget confirmation refuses to delete newly persisted same-ID replacement (' + JSON.stringify(fresh45) + ')');

      // FG46: Cross-tab replacement with completely different schema (columns) while active in Tab A repaints cleanly
      await tabA.evaluate(() => { SUITE_APP.chooser(false); SUITE_APP.pickDataset('own-probe'); });
      await tabA.waitForTimeout(150);
      await tabB.evaluate(() => SUITE_OWN.adoptText('city,sales\nBoston,40\nDenver,55\nSeattle,70', 'probe.csv'));
      await tabA.waitForFunction(() => (SUITE.D['own-probe'] || []).length === 3 && 'city' in (SUITE.D['own-probe'][0] || {}), { timeout: 5000 });
      const afterSchemaChange = await tabA.evaluate(() => ({
        ds: SUITE_APP.st.ds,
        fields: SUITE.fieldsOf('own-probe').map(f => f.field).join(','),
        marks: document.querySelectorAll('#view .mk').length
      }));
      ok(afterSchemaChange.ds === 'own-probe' && afterSchemaChange.fields === 'city,sales' && afterSchemaChange.marks > 0, 'FG46 cross-tab replacement with new columns repaints active view cleanly (' + JSON.stringify(afterSchemaChange) + ')');

      // FG47: Active lock contention in mutateStore must NOT proceed unlocked (both forget and adoptText/keep)
      await tabA.evaluate(() => {
        localStorage.setItem('suite.own.lock', JSON.stringify({ owner: 'busy-other-tab', token: 'busy:1', ts: Date.now() }));
      });
      const contentionForget = await tabA.evaluate(() => {
        const res = SUITE_OWN.forget('own-probe', { msg: 'Forgot probe — removed from this browser' });
        return {
          ret: res,
          storedIds: JSON.parse(localStorage.getItem('suite.own') || '[]').map(x => x.id),
          lockOwner: JSON.parse(localStorage.getItem('suite.own.lock') || 'null')?.owner,
          probeInD: !!SUITE.D['own-probe'],
          toast: document.querySelector('#toast').textContent,
          toastUndoBtns: document.querySelectorAll('#toast button').length
        };
      });
      // Refresh active lock timestamp before testing upsert contention
      await tabA.evaluate(() => {
        localStorage.setItem('suite.own.lock', JSON.stringify({ owner: 'busy-other-tab', token: 'busy:2', ts: Date.now() }));
      });
      const contentionUpsert = await tabA.evaluate(() => {
        SUITE_OWN.adoptText('k,v\nX,1\nY,2', 'contended.csv');
        return {
          storedIds: JSON.parse(localStorage.getItem('suite.own') || '[]').map(x => x.id),
          lockOwner: JSON.parse(localStorage.getItem('suite.own.lock') || 'null')?.owner,
          toast: document.querySelector('#toast').textContent
        };
      });
      ok(contentionForget.ret === false && contentionForget.storedIds.join(',') === 'own-probe' && contentionForget.lockOwner === 'busy-other-tab' && contentionForget.probeInD && /another tab is updating/.test(contentionForget.toast) && !/removed from this browser/.test(contentionForget.toast) && contentionForget.toastUndoBtns === 0 && contentionUpsert.storedIds.join(',') === 'own-probe' && contentionUpsert.lockOwner === 'busy-other-tab' && /Another tab was updating/.test(contentionUpsert.toast), 'FG47 active lock contention refuses unlocked writes on both forget and upsert and leaves lock/storage intact (' + JSON.stringify({ contentionForget, contentionUpsert }) + ')');

      // FG48: Expired/stale lock (> 1500ms old) is recovered cleanly and released after mutation
      const staleLockRecovery = await tabA.evaluate(() => {
        localStorage.setItem('suite.own.lock', JSON.stringify({ owner: 'crashed-tab', token: 'dead:1', ts: Date.now() - 5000 }));
        const res = SUITE_OWN.forget('own-probe', { msg: 'Forgot probe — removed from this browser' });
        return {
          ret: res,
          storedIds: JSON.parse(localStorage.getItem('suite.own') || '[]').map(x => x.id),
          lockAfter: localStorage.getItem('suite.own.lock')
        };
      });
      ok(staleLockRecovery.ret === true && staleLockRecovery.storedIds.length === 0 && staleLockRecovery.lockAfter === null, 'FG48 expired stale lock (> 1500ms) is taken over cleanly and released (' + JSON.stringify(staleLockRecovery) + ')');
      ok(errs.length === 0, 'FG49 zero pageerrors in stale-confirmation, revision-guard and lock-contention scenarios' + (errs.length ? ': ' + errs.join(' | ') : ''));
      await ctx.close();
    }

    // 10. Session-only isolation across unrelated syncs/imports, session-only Forget safety, and explicit same-ID conflict resolution
    {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const errs = [];
      const openTab = async () => {
        const page = await ctx.newPage();
        await page.route(/^https?:/, r => r.abort());
        page.on('pageerror', e => errs.push(e.message));
        await page.goto(SUITE_URL + '?ds=world');
        await page.waitForSelector('#pane-fields .chip', { timeout: 8000 });
        return page;
      };
      const freshSnap = async () => {
        const fresh = await openTab();
        const snap = await fresh.evaluate(() => ({
          ids: JSON.parse(localStorage.getItem('suite.own') || '[]').map(x => x.id),
          probe: SUITE.D['own-probe'] || null
        }));
        await fresh.close();
        return snap;
      };

      const tabA = await openTab();
      await tabA.evaluate(() => SUITE_OWN.adoptText('region,val\nEast,100\nWest,200', 'probe.csv'));
      const tabB = await openTab();

      // FG50: Busy lock -> session-only reimport -> unrelated cross-tab import, quiet sync, and unrelated local import
      await tabA.evaluate(() => {
        localStorage.setItem('suite.own.lock', JSON.stringify({ owner: 'other', token: 'other:1', ts: Date.now() }));
        SUITE_OWN.adoptText('region,val\nNorth,9\nSouth,8\nCentral,7', 'probe.csv');
        localStorage.removeItem('suite.own.lock');
      });
      await tabB.evaluate(() => SUITE_OWN.adoptText('fruit,qty\nApple,2\nPear,3', 'fruit.csv'));
      await tabA.waitForFunction(() => !!SUITE.D['own-fruit'], { timeout: 5000 });
      const afterUnrelatedBusy = await tabA.evaluate(() => {
        const afterCrossTab = (SUITE.D['own-probe'] || []).map(r => r.region);
        SUITE_OWN.sync({ quiet: true });
        const afterQuietSync = (SUITE.D['own-probe'] || []).map(r => r.region);
        SUITE_OWN.adoptText('veg,qty\nCarrot,4\nPea,5', 'veggie.csv');
        const afterLocalImport = (SUITE.D['own-probe'] || []).map(r => r.region);
        const savedProbe = (JSON.parse(localStorage.getItem('suite.own') || '[]').find(x => x.id === 'own-probe') || {}).rows || [];
        return { afterCrossTab, afterQuietSync, afterLocalImport, savedProbe: savedProbe.map(r => r[0]) };
      });
      ok(afterUnrelatedBusy.afterCrossTab.join(',') === 'North,South,Central' && afterUnrelatedBusy.afterQuietSync.join(',') === 'North,South,Central' && afterUnrelatedBusy.afterLocalImport.join(',') === 'North,South,Central' && afterUnrelatedBusy.savedProbe.join(',') === 'East,West', 'FG50 busy-lock session-only copy survives unrelated cross-tab import, quiet sync and unrelated local import without silent rollback or silent retry (' + JSON.stringify(afterUnrelatedBusy) + ')');

      // FG51: Session-only Forget prompt preserves older saved copy in storage and reveals it explicitly
      await tabA.evaluate(() => SUITE_APP.chooser(true));
      await tabA.locator('[data-ds="own-probe"] .ownforget').click();
      await tabA.waitForSelector('#forgetdlg[role="alertdialog"]', { timeout: 5000 });
      const fg51Desc = await tabA.locator('#forgetdlg-desc').innerText();
      await tabA.locator('#forgetdlg .ownconfirm').click();
      await tabA.waitForTimeout(150);
      const afterSessionForget = await tabA.evaluate(() => ({
        liveProbe: (SUITE.D['own-probe'] || []).map(r => r.region),
        savedProbe: ((JSON.parse(localStorage.getItem('suite.own') || '[]').find(x => x.id === 'own-probe') || {}).rows || []).map(r => r[0]),
        toast: document.querySelector('#toast').textContent,
        toastBtns: document.querySelectorAll('#toast button').length
      }));
      const fresh51 = await freshSnap();
      ok(/3 rows/.test(fg51Desc) && afterSessionForget.liveProbe.join(',') === 'East,West' && afterSessionForget.savedProbe.join(',') === 'East,West' && /saved copy/.test(afterSessionForget.toast) && afterSessionForget.toastBtns === 0 && (fresh51.probe || []).map(r => r.region).join(',') === 'East,West', 'FG51 confirming Forget on a session-only copy preserves the older saved copy in storage (' + JSON.stringify({ fg51Desc, afterSessionForget, fresh51 }) + ')');

      // FG52: Failed storage write -> session-only copy survives unrelated cross-tab import, quiet sync and local import
      await tabA.evaluate(() => {
        const orig = Storage.prototype.setItem;
        Storage.prototype.setItem = function (k, v) {
          if (k === 'suite.own') throw new DOMException('Simulated write fail', 'QuotaExceededError');
          return orig.call(this, k, v);
        };
        try { SUITE_OWN.adoptText('region,val\nSession1,11\nSession2,22\nSession3,33', 'probe.csv'); } finally { Storage.prototype.setItem = orig; }
      });
      await tabB.evaluate(() => SUITE_OWN.adoptText('grain,qty\nOats,6\nRye,7', 'grain.csv'));
      await tabA.waitForFunction(() => !!SUITE.D['own-grain'], { timeout: 5000 });
      const afterWriteFailUnrelated = await tabA.evaluate(() => {
        const afterCrossTab = (SUITE.D['own-probe'] || []).map(r => r.region);
        SUITE_OWN.sync({ quiet: true });
        const afterQuietSync = (SUITE.D['own-probe'] || []).map(r => r.region);
        SUITE_OWN.adoptText('herb,qty\nMint,1\nBasil,2', 'herb.csv');
        const afterLocalImport = (SUITE.D['own-probe'] || []).map(r => r.region);
        const savedProbe = ((JSON.parse(localStorage.getItem('suite.own') || '[]').find(x => x.id === 'own-probe') || {}).rows || []).map(r => r[0]);
        return { afterCrossTab, afterQuietSync, afterLocalImport, savedProbe };
      });
      ok(afterWriteFailUnrelated.afterCrossTab.join(',') === 'Session1,Session2,Session3' && afterWriteFailUnrelated.afterQuietSync.join(',') === 'Session1,Session2,Session3' && afterWriteFailUnrelated.afterLocalImport.join(',') === 'Session1,Session2,Session3' && afterWriteFailUnrelated.savedProbe.join(',') === 'East,West', 'FG52 write-failure session-only copy survives unrelated cross-tab import, quiet sync and unrelated local import without rollback or retry (' + JSON.stringify(afterWriteFailUnrelated) + ')');

      // FG53: True same-ID change in Tab B while Tab A holds session-only copy -> explicit conflict toast, no silent overwrite, explicit Load saved copy button works
      await tabA.evaluate(() => { SUITE_APP.chooser(false); SUITE_APP.pickDataset('own-probe'); });
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nAlpha,1\nBeta,2\nGamma,3\nDelta,4', 'probe.csv'));
      await tabA.waitForFunction(() => !!SUITE_OWN.conflicts()['own-probe'], { timeout: 5000 });
      const onConflict = await tabA.evaluate(() => ({
        liveProbe: (SUITE.D['own-probe'] || []).map(r => r.region),
        conflictRows: SUITE_OWN.conflicts()['own-probe']?.rows || 0,
        toast: document.querySelector('#toast').textContent,
        actionBtn: document.querySelector('#toast button.toastact')?.textContent || ''
      }));
      await tabA.locator('#toast button.toastact').click();
      await tabA.waitForFunction(() => (SUITE.D['own-probe'] || []).length === 4 && !SUITE_OWN.conflicts()['own-probe'], { timeout: 5000 });
      const afterLoadSaved = await tabA.evaluate(() => ({
        liveProbe: (SUITE.D['own-probe'] || []).map(r => r.region),
        conflicts: Object.keys(SUITE_OWN.conflicts()),
        toast: document.querySelector('#toast').textContent
      }));
      ok(onConflict.liveProbe.join(',') === 'Session1,Session2,Session3' && onConflict.conflictRows === 4 && /kept your session copy/.test(onConflict.toast) && onConflict.actionBtn === 'Load saved copy' && afterLoadSaved.liveProbe.join(',') === 'Alpha,Beta,Gamma,Delta' && afterLoadSaved.conflicts.length === 0 && /Loaded saved copy/.test(afterLoadSaved.toast), 'FG53 true same-ID change makes conflict explicit before replacing session data, and Load saved copy replaces explicitly (' + JSON.stringify({ onConflict, afterLoadSaved }) + ')');

      // FG54: Busy-lock session-only copy + true same-ID schema change -> chooser .ownusesaved resolves conflict cleanly
      await tabA.evaluate(() => {
        localStorage.setItem('suite.own.lock', JSON.stringify({ owner: 'other', token: 'other:2', ts: Date.now() }));
        SUITE_OWN.adoptText('region,val\nLocalX,10\nLocalY,20', 'probe.csv');
        localStorage.removeItem('suite.own.lock');
      });
      await tabB.evaluate(() => SUITE_OWN.adoptText('city,sales\nAustin,50\nPortland,65\nMiami,80', 'probe.csv'));
      await tabA.waitForFunction(() => !!SUITE_OWN.conflicts()['own-probe'], { timeout: 5000 });
      await tabA.evaluate(() => SUITE_APP.chooser(true));
      const chooserConflict = await tabA.evaluate(() => ({
        liveProbe: (SUITE.D['own-probe'] || []).map(r => r.region),
        btnText: document.querySelector('[data-ds="own-probe"] .ownusesaved')?.textContent || ''
      }));
      await tabA.locator('[data-ds="own-probe"] .ownusesaved').click();
      await tabA.waitForFunction(() => (SUITE.D['own-probe'] || []).length === 3 && 'city' in (SUITE.D['own-probe'][0] || {}) && !SUITE_OWN.conflicts()['own-probe'], { timeout: 5000 });
      const afterChooserUseSaved = await tabA.evaluate(() => ({
        fields: SUITE.fieldsOf('own-probe').map(f => f.field).join(','),
        cities: (SUITE.D['own-probe'] || []).map(r => r.city).join(','),
        btnCount: document.querySelectorAll('[data-ds="own-probe"] .ownusesaved').length
      }));
      ok(chooserConflict.liveProbe.join(',') === 'LocalX,LocalY' && /Load saved copy \(3 rows\)/.test(chooserConflict.btnText) && afterChooserUseSaved.fields === 'city,sales' && afterChooserUseSaved.cities === 'Austin,Portland,Miami' && afterChooserUseSaved.btnCount === 0, 'FG54 chooser Load saved copy button resolves same-ID session conflict with schema change cleanly (' + JSON.stringify({ chooserConflict, afterChooserUseSaved }) + ')');

      // FG55: Session-only copy survives when another tab deletes the older saved copy, and later same-ID save still raises explicit conflict
      await tabA.evaluate(() => {
        SUITE_APP.chooser(false);
        localStorage.setItem('suite.own.lock', JSON.stringify({ owner: 'other', token: 'other:3', ts: Date.now() }));
        SUITE_OWN.adoptText('region,val\nKeepMe1,7\nKeepMe2,8', 'probe.csv');
        localStorage.removeItem('suite.own.lock');
      });
      await tabB.evaluate(() => SUITE_OWN.forget('own-probe'));
      await tabA.waitForTimeout(200);
      const afterRemoteDelete = await tabA.evaluate(() => ({
        liveProbe: (SUITE.D['own-probe'] || []).map(r => r.region),
        storedIds: JSON.parse(localStorage.getItem('suite.own') || '[]').map(x => x.id)
      }));
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nFresh1,99\nFresh2,88', 'probe.csv'));
      await tabA.waitForFunction(() => !!SUITE_OWN.conflicts()['own-probe'], { timeout: 5000 });
      const afterRemoteReadd = await tabA.evaluate(() => ({
        liveProbe: (SUITE.D['own-probe'] || []).map(r => r.region),
        conflictRows: SUITE_OWN.conflicts()['own-probe']?.rows || 0
      }));
      ok(afterRemoteDelete.liveProbe.join(',') === 'KeepMe1,KeepMe2' && afterRemoteDelete.storedIds.indexOf('own-probe') < 0 && afterRemoteReadd.liveProbe.join(',') === 'KeepMe1,KeepMe2' && afterRemoteReadd.conflictRows === 2, 'FG55 session-only copy survives remote removal of older saved copy and detects subsequent same-ID save as explicit conflict (' + JSON.stringify({ afterRemoteDelete, afterRemoteReadd }) + ')');

      // FG56: Conflict in open chooser -> remote Forget clears .ownusesaved in place (no grid rebuild), preserves focus on the card (not BODY or .ownforget), and replaces matching conflict toast
      await tabA.evaluate(() => {
        SUITE_APP.chooser(false);
        SUITE_OWN.adoptText('region,val\nEast,100\nWest,200', 'probe.csv');
      });
      await tabA.evaluate(() => {
        localStorage.setItem('suite.own.lock', JSON.stringify({ owner: 'other', token: 'other:4', ts: Date.now() }));
        SUITE_OWN.adoptText('region,val\nNorth,9\nSouth,8\nCentral,7', 'probe.csv');
        localStorage.removeItem('suite.own.lock');
      });
      await tabB.evaluate(() => SUITE_OWN.adoptText('fruit,qty\nApple,2\nPear,3', 'fruit.csv'));
      await tabA.waitForFunction(() => !!SUITE.D['own-fruit'], { timeout: 5000 });
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nLake,3\nHill,4', 'probe.csv'));
      await tabA.waitForFunction(() => !!SUITE_OWN.conflicts()['own-probe'], { timeout: 5000 });
      await tabA.evaluate(() => {
        SUITE_APP.chooser(true);
        const card = document.querySelector('#dsgrid .dscard[data-ds="own-probe"]');
        window.__probeCardBefore = card;
        card.querySelector('.ownusesaved').focus();
      });
      const beforeConflictForget = await tabA.evaluate(() => ({
        btnText: document.querySelector('[data-ds="own-probe"] .ownusesaved')?.textContent || '',
        toastTag: document.querySelector('#toast')?.dataset.tag || '',
        toastAct: document.querySelector('#toast button.toastact')?.textContent || '',
        activeClass: document.activeElement?.className || ''
      }));
      await tabB.evaluate(() => SUITE_OWN.forget('own-probe'));
      await tabA.waitForFunction(() => !SUITE_OWN.conflicts()['own-probe'] && !document.querySelector('[data-ds="own-probe"] .ownusesaved'), { timeout: 5000 });
      await tabA.evaluate(() => SUITE_OWN.sync({ quiet: true }));
      const afterConflictForget = await tabA.evaluate(() => {
        const card = document.querySelector('#dsgrid .dscard[data-ds="own-probe"]');
        return {
          live: (SUITE.D['own-probe'] || []).map(r => r.region),
          savedHasProbe: JSON.parse(localStorage.getItem('suite.own') || '[]').some(x => x.id === 'own-probe'),
          conflicts: Object.keys(SUITE_OWN.conflicts()),
          btnCount: document.querySelectorAll('[data-ds="own-probe"] .ownusesaved').length,
          sameCardNode: !!card && card === window.__probeCardBefore,
          activeTag: document.activeElement?.tagName || '',
          activeDs: document.activeElement?.dataset?.ds || '',
          activeIsForget: !!document.activeElement?.classList?.contains('ownforget'),
          toastText: document.querySelector('#toast')?.textContent || '',
          toastActCount: document.querySelectorAll('#toast button.toastact').length,
          toastTag: document.querySelector('#toast')?.dataset.tag || ''
        };
      });
      ok(
        /Load saved copy \(2 rows\)/.test(beforeConflictForget.btnText) &&
        beforeConflictForget.toastTag === 'own-conflict:own-probe' &&
        beforeConflictForget.toastAct === 'Load saved copy' &&
        beforeConflictForget.activeClass === 'ownusesaved' &&
        afterConflictForget.live.join(',') === 'North,South,Central' &&
        !afterConflictForget.savedHasProbe &&
        afterConflictForget.conflicts.length === 0 &&
        afterConflictForget.btnCount === 0 &&
        afterConflictForget.sameCardNode &&
        afterConflictForget.activeTag === 'BUTTON' &&
        afterConflictForget.activeDs === 'own-probe' &&
        !afterConflictForget.activeIsForget &&
        afterConflictForget.toastActCount === 0 &&
        afterConflictForget.toastTag === '' &&
        /Saved copy of probe was removed in another tab/.test(afterConflictForget.toastText),
        'FG56 remote Forget of conflicting saved copy removes .ownusesaved in place (no grid rebuild), moves focus safely to card, and replaces matching conflict toast (' + JSON.stringify({ beforeConflictForget, afterConflictForget }) + ')'
      );

      // FG57: Unrelated chooser focus + second dataset's conflict button & toast remain untouched when only own-probe's saved copy is forgotten
      await tabB.evaluate(() => {
        SUITE_OWN.adoptText('region,val\nA1,1\nA2,2', 'probe.csv');
        SUITE_OWN.adoptText('item,qty\nOne,10\nTwo,20', 'other.csv');
      });
      await tabA.waitForFunction(() => !!SUITE_OWN.conflicts()['own-probe'] && !!SUITE.D['own-other'], { timeout: 5000 });
      await tabA.evaluate(() => {
        localStorage.setItem('suite.own.lock', JSON.stringify({ owner: 'other', token: 'other:5', ts: Date.now() }));
        SUITE_OWN.adoptText('item,qty\nLocal1,1\nLocal2,2\nLocal3,3', 'other.csv');
        localStorage.removeItem('suite.own.lock');
      });
      await tabB.evaluate(() => SUITE_OWN.adoptText('item,qty\nRemote1,9\nRemote2,8', 'other.csv'));
      await tabA.waitForFunction(() => !!SUITE_OWN.conflicts()['own-other'], { timeout: 5000 });
      await tabA.evaluate(() => {
        SUITE_APP.chooser(true);
        const worldCard = document.querySelector('#dsgrid .dscard[data-ds="world"]');
        window.__worldCardBefore = worldCard;
        worldCard.focus();
      });
      await tabB.evaluate(() => SUITE_OWN.forget('own-probe'));
      await tabA.waitForFunction(() => !SUITE_OWN.conflicts()['own-probe'] && !document.querySelector('[data-ds="own-probe"] .ownusesaved'), { timeout: 5000 });
      const afterPartialForget = await tabA.evaluate(() => ({
        probeBtn: document.querySelectorAll('[data-ds="own-probe"] .ownusesaved').length,
        otherBtn: document.querySelector('[data-ds="own-other"] .ownusesaved')?.textContent || '',
        sameWorldNode: document.querySelector('#dsgrid .dscard[data-ds="world"]') === window.__worldCardBefore,
        activeDs: document.activeElement?.dataset?.ds || '',
        toastTag: document.querySelector('#toast')?.dataset.tag || '',
        toastAct: document.querySelector('#toast button.toastact')?.textContent || ''
      }));
      ok(
        afterPartialForget.probeBtn === 0 &&
        /Load saved copy \(2 rows\)/.test(afterPartialForget.otherBtn) &&
        afterPartialForget.sameWorldNode &&
        afterPartialForget.activeDs === 'world' &&
        afterPartialForget.toastTag === 'own-conflict:own-other' &&
        afterPartialForget.toastAct === 'Load saved copy',
        'FG57 clearing one conflict leaves unrelated chooser focus, other conflict button, and other conflict toast untouched (' + JSON.stringify(afterPartialForget) + ')'
      );

      // FG58: Closed chooser with keyboard focus on #toast button.toastact -> remote Forget removes obsolete toast button and moves focus to a surviving control (not BODY)
      await tabA.evaluate(() => {
        SUITE_APP.chooser(false);
        const act = document.querySelector('#toast button.toastact');
        if (act) act.focus();
      });
      const toastFocusedBefore = await tabA.evaluate(() => document.activeElement?.className || '');
      await tabB.evaluate(() => SUITE_OWN.forget('own-other'));
      await tabA.waitForFunction(() => !SUITE_OWN.conflicts()['own-other'] && document.querySelectorAll('#toast button.toastact').length === 0, { timeout: 5000 });
      const afterToastForget = await tabA.evaluate(() => ({
        activeTag: document.activeElement?.tagName || '',
        activeId: document.activeElement?.id || '',
        toastText: document.querySelector('#toast')?.textContent || '',
        toastActCount: document.querySelectorAll('#toast button.toastact').length
      }));
      ok(
        toastFocusedBefore === 'toastact' &&
        afterToastForget.toastActCount === 0 &&
        afterToastForget.activeTag !== 'BODY' &&
        afterToastForget.activeId === 'dsbtn' &&
        /Saved copy of other was removed in another tab/.test(afterToastForget.toastText),
        'FG58 remote Forget while focused on conflict toast action removes button and moves focus to surviving control (' + JSON.stringify({ toastFocusedBefore, afterToastForget }) + ')'
      );

      // FG59: Quiet-sync path without storage event removes stale chooser button and dismisses matching conflict toast cleanly
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nQuiet1,1\nQuiet2,2', 'probe.csv'));
      await tabA.waitForFunction(() => !!SUITE_OWN.conflicts()['own-probe'], { timeout: 5000 });
      await tabA.evaluate(() => SUITE_APP.chooser(true));
      const quietSyncRes = await tabA.evaluate(() => {
        const list = JSON.parse(localStorage.getItem('suite.own') || '[]').filter(x => x.id !== 'own-probe');
        localStorage.setItem('suite.own', JSON.stringify(list));
        const changed = SUITE_OWN.sync({ quiet: true });
        const t = document.getElementById('toast');
        return {
          changed,
          btnCount: document.querySelectorAll('[data-ds="own-probe"] .ownusesaved').length,
          conflicts: Object.keys(SUITE_OWN.conflicts()),
          toastIn: t.classList.contains('in'),
          toastInert: !!t.inert,
          toastTag: t.dataset.tag || '',
          toastRev: t.dataset.rev || '',
          toastActCount: t.querySelectorAll('button').length
        };
      });
      ok(
        quietSyncRes.changed === true &&
        quietSyncRes.btnCount === 0 &&
        quietSyncRes.conflicts.length === 0 &&
        !quietSyncRes.toastIn &&
        quietSyncRes.toastInert &&
        quietSyncRes.toastTag === '' &&
        quietSyncRes.toastRev === '' &&
        quietSyncRes.toastActCount === 0,
        'FG59 quiet sync clears stale chooser button and dismisses matching conflict toast cleanly (' + JSON.stringify(quietSyncRes) + ')'
      );

      // FG60: Expired conflict toast becomes inert/unfocusable; Tab skips expired Load saved copy and Enter preserves all 3 unsaved session rows
      await tabA.evaluate(() => SUITE_APP.chooser(false));
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nLake,3\nHill,4', 'probe.csv'));
      await tabA.waitForFunction(() => !!SUITE_OWN.conflicts()['own-probe'] && !!document.querySelector('#toast.in button.toastact'), { timeout: 5000 });
      await tabA.bringToFront();
      await tabA.waitForFunction(() => !document.querySelector('#toast').classList.contains('in'), { timeout: 12000 });
      await tabA.waitForTimeout(500);
      const afterExpireState = await tabA.evaluate(() => {
        const t = document.getElementById('toast');
        const btn = t.querySelector('.toastact');
        const focusable = [...document.querySelectorAll('button,input,select,textarea,a[href],[tabindex]')].filter(n => n.tabIndex >= 0 && !n.disabled && !n.closest('[inert]') && n.getClientRects().length && getComputedStyle(n).visibility === 'visible');
        const btnInTabOrder = !!btn && focusable.includes(btn);
        const lastBeforeToast = focusable.filter(n => !t.contains(n)).pop();
        if (lastBeforeToast) lastBeforeToast.focus();
        return {
          toastInert: !!t.inert,
          toastVis: getComputedStyle(t).visibility,
          toastPE: getComputedStyle(t).pointerEvents,
          btnDisabled: btn ? !!btn.disabled : null,
          btnTabIndex: btn ? btn.tabIndex : null,
          btnInTabOrder,
          focusedLast: !!lastBeforeToast && document.activeElement === lastBeforeToast
        };
      });
      await tabA.keyboard.press('Tab');
      const afterExpireTab = await tabA.evaluate(() => ({
        inToast: document.getElementById('toast').contains(document.activeElement),
        activeClass: document.activeElement?.className || '',
        activeTag: document.activeElement?.tagName || ''
      }));
      await tabA.keyboard.press('Enter');
      await tabA.waitForTimeout(150);
      const afterExpireEnter = await tabA.evaluate(() => ({
        live: (SUITE.D['own-probe'] || []).map(r => r.region),
        hasConflict: !!SUITE_OWN.conflicts()['own-probe']
      }));
      ok(
        afterExpireState.toastInert &&
        afterExpireState.toastVis === 'hidden' &&
        afterExpireState.toastPE === 'none' &&
        afterExpireState.btnDisabled === true &&
        afterExpireState.btnTabIndex === -1 &&
        !afterExpireState.btnInTabOrder &&
        afterExpireState.focusedLast &&
        !afterExpireTab.inToast &&
        afterExpireTab.activeClass !== 'toastact' &&
        afterExpireEnter.live.join(',') === 'North,South,Central' &&
        afterExpireEnter.hasConflict,
        'FG60 expired conflict toast is inert/unfocusable; Tab skips it and Enter preserves all 3 session rows (' + JSON.stringify({ afterExpireState, afterExpireTab, afterExpireEnter }) + ')'
      );

      // FG61: Expiry while focus is inside #toast restores focus to the prior control (not BODY or offscreen button) and Enter preserves session rows
      await tabA.evaluate(() => {
        const dsbtn = document.getElementById('dsbtn');
        if (dsbtn) dsbtn.focus();
        SUITE_APP.toast('Short conflict action probe', {
          noUndo: true,
          ms: 250,
          tag: 'own-conflict:own-probe',
          rev: SUITE_OWN.conflicts()['own-probe']?.rev || '',
          action: { label: 'Load saved copy', onClick: function () { SUITE_OWN.useSaved('own-probe'); } }
        });
        const ab = document.querySelector('#toast button.toastact');
        if (ab) ab.focus();
      });
      const beforeHeldExpire = await tabA.evaluate(() => ({
        activeClass: document.activeElement?.className || '',
        toastInert: !!document.getElementById('toast').inert
      }));
      await tabA.waitForFunction(() => !document.querySelector('#toast').classList.contains('in'), { timeout: 3000 });
      await tabA.waitForTimeout(300);
      const afterHeldExpire = await tabA.evaluate(() => ({
        toastInert: !!document.getElementById('toast').inert,
        inToast: document.getElementById('toast').contains(document.activeElement),
        activeId: document.activeElement?.id || '',
        activeTag: document.activeElement?.tagName || '',
        live: (SUITE.D['own-probe'] || []).map(r => r.region)
      }));
      ok(
        beforeHeldExpire.activeClass === 'toastact' &&
        !beforeHeldExpire.toastInert &&
        afterHeldExpire.toastInert &&
        !afterHeldExpire.inToast &&
        afterHeldExpire.activeId === 'dsbtn' &&
        afterHeldExpire.activeTag !== 'BODY' &&
        afterHeldExpire.live.join(',') === 'North,South,Central',
        'FG61 toast expiry while focused on action button makes toast inert and restores focus to prior control (' + JSON.stringify({ beforeHeldExpire, afterHeldExpire }) + ')'
      );

      // FG62: Revision-scoped dismissal ignores mismatched rev & unrelated notifications stay intact when another conflict clears
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nRevA1,1\nRevA2,2', 'probe.csv'));
      await tabA.waitForFunction(() => !!document.querySelector('#toast.in button.toastact') && !!SUITE_OWN.conflicts()['own-probe'], { timeout: 5000 });
      const rev1 = await tabA.evaluate(() => SUITE_OWN.conflicts()['own-probe'].rev);
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nCreek,5\nRidge,6', 'probe.csv'));
      await tabA.waitForFunction((r1) => {
        const cf = SUITE_OWN.conflicts()['own-probe'];
        return cf && cf.rev !== r1 && document.getElementById('toast').dataset.rev === cf.rev;
      }, rev1, { timeout: 5000 });
      const revGuard = await tabA.evaluate((r1) => {
        const r2 = SUITE_OWN.conflicts()['own-probe'].rev;
        const wrongDismissed = SUITE_APP.dismissToast('own-conflict:own-probe', r1);
        const t = document.getElementById('toast');
        return {
          r1, r2, wrongDismissed,
          stillIn: t.classList.contains('in'),
          stillInert: !!t.inert,
          curRev: t.dataset.rev,
          hasBtn: !!t.querySelector('button.toastact:not([disabled])')
        };
      }, rev1);
      // Now verify fresh visible notification after prior expiry still loads via keyboard Enter
      await tabA.evaluate(() => {
        const ab = document.querySelector('#toast button.toastact');
        if (ab) ab.focus();
      });
      await tabA.keyboard.press('Enter');
      await tabA.waitForFunction(() => (SUITE.D['own-probe'] || []).map(r => r.region).join(',') === 'Creek,Ridge' && !SUITE_OWN.conflicts()['own-probe'], { timeout: 5000 });
      const afterFreshEnter = await tabA.evaluate(() => ({
        live: (SUITE.D['own-probe'] || []).map(r => r.region),
        activeTag: document.activeElement?.tagName || '',
        inToast: document.getElementById('toast').contains(document.activeElement),
        toastText: document.getElementById('toast').textContent
      }));
      ok(
        revGuard.r1 !== revGuard.r2 &&
        revGuard.wrongDismissed === false &&
        revGuard.stillIn &&
        !revGuard.stillInert &&
        revGuard.curRev === revGuard.r2 &&
        revGuard.hasBtn &&
        afterFreshEnter.live.join(',') === 'Creek,Ridge' &&
        afterFreshEnter.activeTag !== 'BODY' &&
        !afterFreshEnter.inToast &&
        /Loaded saved copy of probe \(2 rows\)/.test(afterFreshEnter.toastText),
        'FG62 revision-scoped dismissal rejects stale rev, and re-enabled visible toast action loads fresh saved copy on Enter (' + JSON.stringify({ revGuard, afterFreshEnter }) + ')'
      );

      // FG63: Clearing a conflict leaves an unrelated normal notification (e.g. non-conflict toast) completely intact
      await tabA.evaluate(() => {
        localStorage.setItem('suite.own.lock', JSON.stringify({ owner: 'other', token: 'other:6', ts: Date.now() }));
        SUITE_OWN.adoptText('region,val\nStay1,1\nStay2,2\nStay3,3', 'probe.csv');
        localStorage.removeItem('suite.own.lock');
      });
      await tabB.evaluate(() => SUITE_OWN.adoptText('region,val\nDrop1,9\nDrop2,8', 'probe.csv'));
      await tabA.waitForFunction(() => !!SUITE_OWN.conflicts()['own-probe'], { timeout: 5000 });
      await tabA.evaluate(() => {
        SUITE_APP.chooser(true);
        SUITE_APP.toast('Unrelated note kept visible', { noUndo: true, ms: 8000 });
      });
      await tabB.evaluate(() => SUITE_OWN.forget('own-probe'));
      await tabA.waitForFunction(() => !SUITE_OWN.conflicts()['own-probe'] && !document.querySelector('[data-ds="own-probe"] .ownusesaved'), { timeout: 5000 });
      const unrelatedToastRes = await tabA.evaluate(() => {
        const t = document.getElementById('toast');
        return {
          live: (SUITE.D['own-probe'] || []).map(r => r.region),
          btnCount: document.querySelectorAll('[data-ds="own-probe"] .ownusesaved').length,
          toastIn: t.classList.contains('in'),
          toastInert: !!t.inert,
          toastText: t.textContent
        };
      });
      ok(
        unrelatedToastRes.live.join(',') === 'Stay1,Stay2,Stay3' &&
        unrelatedToastRes.btnCount === 0 &&
        unrelatedToastRes.toastIn &&
        !unrelatedToastRes.toastInert &&
        unrelatedToastRes.toastText === 'Unrelated note kept visible',
        'FG63 clearing a conflict removes stale chooser action while leaving an unrelated notification intact (' + JSON.stringify(unrelatedToastRes) + ')'
      );

      ok(errs.length === 0, 'FG64 zero pageerrors in session-isolation, conflict, and toast-expiry scenarios' + (errs.length ? ': ' + errs.join(' | ') : ''));
      await ctx.close();
    }
  } finally {
    await browser.close();
  }
  console.log('\n' + (fails ? fails + ' FAILED' : 'ALL PASSED'));
  process.exit(fails);
})().catch(e => { console.error(e); process.exit(1); });
