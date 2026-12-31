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
      localStorage.setItem(WATCH.KEY,JSON.stringify([{id:'old',tile:'Paid',value:'$10',what:'East',key:'East',filters:'',at:'then',cutoff:'CUT-old'}]));
      return checks;
    });
    console.log(checks); assert.ok(Object.values(checks).every(Boolean));
    await p.reload(); await p.waitForSelector('#tiles [data-cfk]');
    await p.click('[data-wbind]',{timeout:3000});
    const row = await p.evaluate(() => { WATCH.add(document.querySelector('#tiles [data-cfk]')); return WATCH.rows()[0]; });
    assert.ok(row.binding && row.value === '$10' && row.at === 'then' && row.cutoff === 'CUT-old');
  } finally { await browser.close(); }
})();
