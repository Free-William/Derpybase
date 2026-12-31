// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Audit3 for store_studio_app.html, in a real browser: a column name carrying markup is drawn as text in the shelves
// (AG-P0-9c), and the hover card on a measure with hundreds of thousands of values doesn't overflow the stack
// (AG-P2-3, Math.min(...nums)). test_store_studio.py builds the page with a hostile payload and runs this.
// Run: node test_audit3_store_studio.js PAGE.html
'use strict';
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const path = require('path');
(async () => {
  const browser = await chromium.launch();
  const p = await browser.newPage();
  const errors = [];
  p.on('pageerror', e => errors.push(e.message));
  await p.goto('file://' + path.resolve(process.argv[2]));
  await p.waitForSelector('#fields .field');
  const fields = await p.$$eval('#fields .field', els => els.map(e => e.dataset.f));
  const bad = fields.filter(f => f.includes('<'));
  for (const f of bad) await p.evaluate(id => [...document.querySelectorAll('#fields .field')].find(e => e.dataset.f === id).click(), f);
  const big = fields.find(f => f === 'big_amount');
  if (big) await p.evaluate(id => [...document.querySelectorAll('#fields .field')].find(e => e.dataset.f === id).onmouseenter(), big);
  await p.waitForTimeout(300);
  const r = await p.evaluate(() => ({xss: window.__xss || 0, imgs: document.querySelectorAll('img').length,
    chips: [...document.querySelectorAll('[data-rm]')].map(b => b.dataset.rm), card: document.querySelector('#card').textContent}));
  await browser.close();
  const ok = bad.length > 0 && r.xss === 0 && r.imgs === 0 && r.chips.some(c => c.includes('<img')) && !errors.length && /from .* to /.test(r.card);
  console.log(ok ? 'ok' : 'FAIL ' + JSON.stringify({bad, r, errors}).slice(0, 800));
  process.exit(ok ? 0 : 1);
})().catch(e => { console.log('FAIL', e.message); process.exit(1); });
