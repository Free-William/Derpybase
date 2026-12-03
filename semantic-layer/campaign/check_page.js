// Optional parity check (needs Node and Playwright): the page's ranking must equal campaign.py's, in both lenses,
// and the scripted AI run must finish without a page error.   node check_page.js
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
(async () => {
  const store = JSON.parse(fs.readFileSync(path.join(__dirname, 'campaign_store.json'), 'utf8'));
  const b = await chromium.launch(); const p = await b.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.join(__dirname, 'studio-campaign.html'));
  const got = await p.evaluate(() => { const S = window.__studio; const r = v => S.OPTS.filter(o => o.eligible).map(o => S.rankOne(o.id, v)).sort(S.rcmp).slice(0, 8).map(x => x.option); return {player: r('tamsin'), gm: r('gm')}; });
  await p.evaluate(() => { window.__studio.AG.speed = 8; }); await p.click('#askgo');
  await p.waitForFunction(() => !window.__studio.AG.running, null, {timeout: 120000});
  let ok = errs.length === 0;
  for (const v of ['player', 'gm']) { const want = store.expected_rank[v].map(r => r.option); const same = JSON.stringify(want) === JSON.stringify(got[v]); ok = ok && same; console.log(v, same ? 'same' : 'DIFFERENT', got[v].join(', ')); }
  console.log(errs.length ? 'page errors: ' + errs.join('; ') : 'no page errors');
  await b.close(); process.exit(ok ? 0 : 1);
})();
