const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  const base = 'file://' + require('path').resolve(__dirname) + '/suite.html';
  await p.goto(base); await p.waitForTimeout(400);
  const combos = await p.evaluate(() => SUITE.R.datasets.filter(d => !d.hidden).flatMap(d => SUITE.fits(d.id).map(v => [d.id, v.id])));
  console.log('combos', combos.length);
  for (const [ds, viz] of combos) {
    for (const look of ['desk', 'arcade']) {
      await p.goto(base + `?ds=${ds}&viz=${viz}&look=${look}`); await p.waitForTimeout(250);
      const n = await p.evaluate(() => document.querySelectorAll('#view .mk').length);
      if (!n) errs.push(`no marks ${ds}/${viz}/${look}`);
      if (look === 'desk' || ['bubble','sankey','sunburst','heat'].includes(viz)) await p.screenshot({ path: (process.env.SHOTS || '/tmp') + `/${ds}-${viz}-${look}.png` });
    }
  }
  console.log(errs.length ? errs.slice(0, 20).join('\n') : 'no errors');
  await b.close();
})();
