// Run with node test_saved_revision.js. Same-tab writes let us control storage event ordering.
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await page.route(/^https?:/, r => r.abort());
    await page.goto(pathToFileURL(__dirname + '/suite.html').href + '?ds=world', { timeout: 90000 });
    await page.waitForSelector('#pane-fields .chip');
    for (const mode of ['toast', 'chooser', 'quiet']) {
      const result = await page.evaluate(mode => {
        const id = 'own-probe';
        SUITE_OWN.adoptText('region,val\nLake,1\nHill,2', 'probe.csv');
        localStorage.setItem('suite.own.lock', JSON.stringify({ owner: 'other', token: 'other:1', ts: Date.now() }));
        SUITE_OWN.adoptText('region,val\nNorth,9\nSouth,8\nCentral,7', 'probe.csv');
        localStorage.removeItem('suite.own.lock');
        const list = JSON.parse(localStorage.getItem('suite.own'));
        const saved = list.find(x => x.id === id);
        saved.rev = mode + '-first';
        localStorage.setItem('suite.own', JSON.stringify(list));
        SUITE_OWN.sync();
        SUITE_APP.chooser(mode !== 'toast');
        const toast = document.getElementById('toast');
        const cardAction = () => document.querySelector('[data-ds="own-probe"] .ownusesaved');
        const action = mode === 'chooser' ? cardAction() : toast.querySelector('.toastact');
        action.focus();
        saved.rev = mode + '-second';
        saved.rows[0][saved.cols.indexOf('region')] = 'Grove';
        if (mode !== 'chooser') saved.rows.push(['River', 4], ['Sky', 5]);
        localStorage.setItem('suite.own', JSON.stringify(list));
        if (mode === 'quiet') SUITE_OWN.sync({ quiet: true });
        else action.click();
        const kept = SUITE.D[id].map(r => r.region);
        const fresh = SUITE_OWN.conflicts()[id]?.rev;
        const retired = !action.isConnected && (mode === 'quiet' ? !toast.querySelector('.toastact') : toast.dataset.rev === saved.rev);
        if (mode === 'quiet') {
          localStorage.setItem('suite.own', JSON.stringify(list.filter(x => x.id !== id)));
          SUITE_OWN.sync();
        } else {
          (mode === 'chooser' ? cardAction() : toast.querySelector('.toastact'))?.click();
        }
        return { kept, fresh, retired, live: SUITE.D[id].map(r => r.region),
          cleared: !SUITE_OWN.conflicts()[id] && !cardAction() && !toast.querySelector('.toastact') };
      }, mode);
      const session = ['North', 'South', 'Central'];
      assert.deepEqual(result, { kept: session, fresh: mode + '-second', retired: true,
        live: mode === 'quiet' ? session : mode === 'chooser' ? ['Grove', 'Hill'] : ['Grove', 'Hill', 'River', 'Sky'],
        cleared: true });
      console.log('PASS', mode);
    }
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
