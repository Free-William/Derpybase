// Run with node dash/test_watch_identity.js from ux.
const {chromium} = require('playwright'), assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage();
    await p.goto(require('url').pathToFileURL(require('path').resolve(__dirname, '../studio.html')).href);
    await p.waitForSelector('#tiles [data-cfk]');
    const ids = await p.evaluate(() => { DOCK.save(); return state.dash.map(t => t.id); });
    await p.reload(); await p.waitForSelector('#tiles [data-cfk]');
    assert.deepEqual(await p.evaluate(() => state.dash.map(t => t.id)), ids);
    const checks = await p.evaluate(() => {
      const host = document.querySelector('#tiles'), checks = {};
      state.dash = ['plan','region'].map((dim,id) => ({id, rows:[dim], vals:['paid'], title:'Paid'}));
      host.innerHTML = [99,10].map((n,i) => `<div class="tile" data-ti="${i}"><h5>Paid</h5><button data-cfk="East" aria-label="East: $${n}"></button></div>`).join('');
      const marks = host.querySelectorAll('button'), status = () => document.querySelector('.watch-state').textContent;
      WATCH.add(marks[1]);
      checks.duplicateTitle = status().includes('same now');
      WATCH.add(marks[1]); checks.repeat = WATCH.rows().length === 1;
      WATCH.add(marks[0]); checks.differentDimension = WATCH.rows().length === 2;
      state.dash[1].rows = ['plan']; WATCH.paint(); checks.replacedDimension = !status().includes('now');
      state.dash[1].rows = ['region']; state.dash[1].vals = ['cost']; WATCH.paint(); checks.replacedMeasure = !status().includes('now');
      state.dash[1].vals = ['paid']; host.querySelectorAll('h5').forEach(n => n.textContent='Renamed');
      WATCH.paint(); checks.rename = status().includes('same now');
      marks[1].setAttribute('aria-label','East: $11'); WATCH.paint();
      checks.update = status().includes('$11') && WATCH.rows()[0].value === '$10';
      const before = state.dashboardId; state.dashboardId = 'other'; WATCH.paint();
      checks.otherDashboard = !status().includes('now'); state.dashboardId = before;
      state.dash[1].filters = ['inpatient']; WATCH.paint();
      checks.tileFilter = !status().includes('now'); state.dash[1].filters = [];
      state.dash[1].id = 'replaced';
      marks[1].dataset.cfk = 'West'; marks[1].setAttribute('aria-label', 'West: $10');
      WATCH.paint();
      document.querySelector('[data-wbind]').click();
      WATCH.add(marks[1]);
      checks.crossMarkSameValue = document.querySelector('.watch-what').textContent.includes('Pinned East')
        && status().includes('Connected to West: $10') && !status().includes('same now');
      marks[1].setAttribute('aria-label', 'West: $99'); WATCH.paint();
      checks.crossMarkDiffValue = status().includes('Connected to West: $99') && WATCH.rows()[0].value === '$10';
      marks[1].setAttribute('aria-label', 'Variance: -$45.00');
      checks.negativeCurrency = WATCH.read(marks[1]).value === '-$45.00';
      // Fresh single watch: region East $10 -> replace with plan East $10, then persist across reload
      for (const w of WATCH.rows()) WATCH.remove(w.id);
      state.dash = [{id:'orig', rows:['region'], vals:['paid'], title:'Paid'}];
      host.innerHTML = `<div class="tile" data-ti="0"><h5>Paid</h5><button data-cfk="East" aria-label="East: $10"></button></div>`;
      WATCH.add(host.querySelector('button'));
      state.dash = [{id:'rep-plan', rows:['plan'], vals:['paid'], title:'Paid'}];
      host.innerHTML = `<div class="tile" data-ti="0"><h5>Paid</h5><button data-cfk="East" aria-label="East: $10"></button></div>`;
      WATCH.paint();
      document.querySelector('[data-wbind]').click();
      WATCH.add(host.querySelector('button'));
      checks.crossDimensionSameCaption = document.querySelector('.watch-what').textContent.includes('Pinned East (region)')
        && status().includes('Connected to East (plan): $10') && !status().includes('same now') && !!document.querySelector('[data-wbind]');
      return checks;
    });
    console.log(checks); assert.ok(Object.values(checks).every(Boolean));
    // Reload and verify cross-dimension pin persists, then return to region East and verify restored comparability
    await p.reload(); await p.waitForSelector('#tiles [data-cfk]');
    const afterReload = await p.evaluate(() => {
      const host = document.querySelector('#tiles'), status = () => document.querySelector('.watch-state').textContent;
      state.dash = [{id:'rep-plan', rows:['plan'], vals:['paid'], title:'Paid'}];
      host.innerHTML = `<div class="tile" data-ti="0"><h5>Paid</h5><button data-cfk="East" aria-label="East: $10"></button></div>`;
      WATCH.paint();
      const keptAfterReload = document.querySelector('.watch-what').textContent.includes('Pinned East (region)')
        && status().includes('Connected to East (plan): $10') && !status().includes('same now') && !!document.querySelector('[data-wbind]');
      state.dash = [{id:'rep-region', rows:['region'], vals:['paid'], title:'Paid'}];
      host.innerHTML = `<div class="tile" data-ti="0"><h5>Paid</h5><button data-cfk="East" aria-label="East: $10"></button></div>`;
      WATCH.paint();
      document.querySelector('[data-wbind]').click();
      WATCH.add(host.querySelector('button'));
      const returnedOriginal = document.querySelector('.watch-what').textContent.trim() === 'East'
        && status().includes('same now') && !document.querySelector('[data-wbind]');
      // Older row with target and no recoverable origin -> unverified connection after reload
      localStorage.setItem(WATCH.KEY, JSON.stringify([{id:'unv', binding:WATCH.rows()[0].binding, tile:'Paid', value:'$10', what:'East', target:'East', key:'East', filters:'', at:'then', cutoff:'CUT-old'}]));
      return {keptAfterReload, returnedOriginal};
    });
    assert.ok(afterReload.keptAfterReload && afterReload.returnedOriginal);
    await p.reload(); await p.waitForSelector('#tiles [data-cfk]');
    const unvOk = await p.evaluate(() => {
      const host = document.querySelector('#tiles');
      state.dash = [{id:'rep-region', rows:['region'], vals:['paid'], title:'Paid'}];
      host.innerHTML = `<div class="tile" data-ti="0"><h5>Paid</h5><button data-cfk="East" aria-label="East: $10"></button></div>`;
      WATCH.paint();
      const st = document.querySelector('.watch-state').textContent;
      const ok = st.includes('Unverified connection to East: $10') && !st.includes('same now')
        && st.includes('pinned filter scope unknown') && !!document.querySelector('[data-wbind]');
      localStorage.setItem(WATCH.KEY, JSON.stringify([{id:'old', tile:'Paid', value:'$10', what:'East', key:'East', filters:'', at:'then', cutoff:'CUT-old'}]));
      return ok;
    });
    assert.ok(unvOk);
    await p.reload(); await p.waitForSelector('#tiles [data-cfk]');
    await p.click('[data-wbind]',{timeout:3000});
    const row = await p.evaluate(() => { WATCH.add(document.querySelector('#tiles [data-cfk]')); return WATCH.rows()[0]; });
    assert.ok(row.binding && row.value === '$10' && row.at === 'then' && row.cutoff === 'CUT-old');
    // B17 r17: per-tile applied cross-filter scope + separate slicer tracking + reload persistence
    await p.reload(); await p.waitForSelector('#tiles [data-cfk]');
    const scopeChecks = await p.evaluate(() => {
      for (const w of WATCH.rows()) WATCH.remove(w.id);
      const spec = state.dash.find(t => DASH.reach(t, 'payer').ok && DASH.factsOf(t).every(f => ['claim_event','member_month','claim_held'].includes(f)));
      if (!spec) throw new Error('Need payer-reachable member fact tile');
      state.slicers = []; state.dash = [spec, {...spec, id:'B'}, {...spec, id:'C'}];
      const host = document.querySelector('#tiles'), st = () => document.querySelector('.watch-state').textContent;
      host.innerHTML = state.dash.map((_,i) => `<div class="tile" data-ti="${i}"><h5>Paid</h5><button data-cfk="East" aria-label="East: $10"></button></div>`).join('');
      const mark = host.querySelector('button');
      state.dashFocus = {src: spec.id, picks: [{payer: 'P1'}]};
      WATCH.add(mark);
      state.dashFocus = {src: 'B', picks: [{payer: 'P1'}]}; WATCH.paint();
      const rowsEnter = !!document.querySelector('#watchbox .watch-drift') && st().includes('Payer filter now applies');
      state.dashFocus = {src: 'C', picks: [{payer: 'P1'}]}; WATCH.paint();
      const stillEnter = !!document.querySelector('#watchbox .watch-drift');
      state.dashFocus = {src: spec.id, picks: [{payer: 'P1'}]}; WATCH.paint();
      const backClean = !document.querySelector('#watchbox .watch-drift');
      state.slicers = [{dim: 'payer', values: ['P1']}]; WATCH.paint();
      const slicerAdded = !!document.querySelector('#watchbox .watch-drift') && st().includes('Payer slicer now applies');
      state.slicers = [];
      for (const w of WATCH.rows()) WATCH.remove(w.id);
      state.dashFocus = {kind: 'members', src: 'B', attr: 'payer', values: ['P1'], value: 'P1', label: 'Cohort'};
      WATCH.add(mark);
      state.dashFocus = {kind: 'members', src: 'B', attr: 'payer', values: ['P1'], value: 'P1', label: 'New name'}; WATCH.paint();
      const renameClean = !document.querySelector('#watchbox .watch-drift');
      state.dashFocus = {kind: 'members', src: 'B', attr: 'payer', values: ['P2'], value: 'P2', label: 'Cohort'}; WATCH.paint();
      const sameLabelDrift = !!document.querySelector('#watchbox .watch-drift') && st().includes('Payer member filter changed');
      return {rowsEnter, stillEnter, backClean, slicerAdded, renameClean, sameLabelDrift};
    });
    console.log(scopeChecks); assert.ok(Object.values(scopeChecks).every(Boolean));
  } finally { await browser.close(); }
})();
