// node check.js [gallery.html] [outdir]
// Renders the gallery at 1360 and 400 px, screenshots every card, and reports errors per entry.
// Needs playwright; set CHROME to a Chrome or Chromium binary if it isn't at /usr/bin/google-chrome.
const {chromium} = require('playwright');
const fs = require('fs'), path = require('path');
const [,, page = path.join(__dirname, 'gallery.html'), out = '/tmp/hk-check'] = process.argv;
(async () => {
  fs.mkdirSync(out, {recursive: true});
  const b = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome'});
  let failed = 0;
  for (const [w, h, tag] of [[1360, 900, 'wide'], [400, 860, 'phone']]) {
    const p = await b.newPage({viewport: {width: w, height: h}}); const errs = [];
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto('file://' + path.resolve(page)); await p.waitForTimeout(1500);
    const cards = await p.$$('article.card');
    for (const c of cards) {
      const id = await c.getAttribute('id'); await c.scrollIntoViewIfNeeded(); await p.waitForTimeout(150);
      await c.screenshot({path: `${out}/${tag}-${id}.png`});
      const bad = await c.$('.err'); if (bad) errs.push(id + ': ' + (await bad.textContent()).slice(0, 300));
      const empty = await c.$eval('.draw', d => !d.querySelector('svg,canvas,div') || d.innerText === '' && !d.querySelector('svg *,canvas'));
      if (empty) errs.push(id + ': drew nothing');
    }
    const sw = await p.evaluate(() => document.documentElement.scrollWidth);
    if (sw > w) errs.push(`page is ${sw}px wide at ${w}px`);
    console.log(tag, cards.length, 'cards;', errs.length ? errs.join('\n  ') : 'no errors');
    failed += errs.length;
  }
  await b.close();
  process.exit(failed ? 1 : 0);
})();
