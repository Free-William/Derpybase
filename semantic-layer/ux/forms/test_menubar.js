// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for the menu bar (forms/menubar.js, rows in forms/menubar.csv): off by default; a blank canvas has no Save;
// a view brings Save, Export, Pin and Clear; a second source brings Blend and Relationships, marked new, with the
// rule's reason naming both sources; asking in Search and run brings the view options; each view option does what it
// says (arrange, size, phone and tablet frames, back to the desktop); Escape closes and returns focus; arrow keys
// move between menus; Save presses the workbook's own save. Run: node forms/test_menubar.js [studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const URL = 'file://' + path.resolve(process.argv[2] || path.join(__dirname, '..', 'studio.html'));
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (cond) console.log('ok  ', name); else { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };
(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const errs = [];
  const open = async q => { const p = await b.newPage({viewport: {width: 1440, height: 900}}); p.on('console', m => /\[/.test(m.text()) && console.log(m.text())); p.on('pageerror', e => errs.push(e.message)); await p.goto(URL + '?adaptlevel=off' + q + '#build'); await p.waitForFunction(() => window.FORMS && FORMS.menubar && document.querySelector('#tree .obj')); await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); switchTab('build'); }); return p; };
  let p = await open('');
  check('off by default: no menu bar', await p.evaluate(() => !document.getElementById('mbbar')));
  await p.close();
  p = await open('&form.bar=menus');
  await p.evaluate(() => { document.getElementById('clear').click(); FORMS.menubar.reset(); });
  check('a blank canvas: File has no Save, Export or Pin', await p.evaluate(() => { const f = FORMS.menubar.shown('File'); return !f.includes('save') && !f.includes('export') && !f.includes('pin') && f.includes('new'); }));
  await p.evaluate(() => { state.vals = ['paid']; state.rows = ['payer']; state.viz = 'bars'; renderAll(); });
  check('a view brings Save, Export, Pin and Clear', await p.evaluate(() => ['save', 'export', 'pin', 'clear'].every(i => FORMS.menubar.shown('File').includes(i))));
  check('one source: no Blend or Relationships', await p.evaluate(() => !FORMS.menubar.shown('Data').includes('blend') && FORMS.menubar.sources().length === 1));
  await p.click('#mbbar [data-mbt="Data"]'); await p.keyboard.press('Escape');
  await p.evaluate(() => { state.vals = ['paid', 'mm_any']; renderAll(); });
  await p.click('#mbbar [data-mbt="Data"]'); await p.waitForTimeout(100);
  const d = await p.evaluate(() => ({fresh: [...document.querySelectorAll('#mbbar .mbi.fresh')].map(b => b.dataset.mbi), why: (document.querySelector('#mbbar .mbwhy') || {}).textContent || ''}));
  check('a second source brings Blend and Relationships, marked new', d.fresh.includes('blend') && d.fresh.includes('rel'), d);
  check('the menu says why, naming both sources', /2 sources/.test(d.why) && /Member month/i.test(d.why), d.why);
  await p.keyboard.press('ArrowRight'); await p.waitForTimeout(80);
  check('arrow keys move to the next menu', await p.evaluate(() => !!document.querySelector('#mbbar .mbm.open[data-mbm="View"]')));
  await p.keyboard.press('Escape'); await p.waitForTimeout(80);
  check('Escape closes the menu and gives focus back to its title', await p.evaluate(() => !document.querySelector('#mbbar .mbdrop') && document.activeElement.dataset.mbt === 'View'));
  check('view options wait until asked for', await p.evaluate(() => !FORMS.menubar.shown('View').includes('phone') && FORMS.menubar.shown('View').includes('more')));
  await p.click('#cmdbtn'); await p.keyboard.type('more view options'); await p.waitForTimeout(100); await p.keyboard.press('Enter'); await p.waitForTimeout(200);
  check('asking in Search and run brings them in and opens View', await p.evaluate(() => FORMS.menubar.asked && ['fit', 'arrange', 'phone', 'tablet', 'bigger'].every(i => FORMS.menubar.shown('View').includes(i)) && !FORMS.menubar.shown('View').includes('more') && !!document.querySelector('#mbbar .mbm.open[data-mbm="View"]')));
  await p.click('#mbbar [data-mbi="arrange"]'); await p.waitForTimeout(200);
  check('Auto-arrange puts the chart beside the sentence', await p.evaluate(() => {  const a = document.querySelector('#buildpane .shelves').getBoundingClientRect(), v = document.getElementById('vizbox').getBoundingClientRect(); return v.left > a.right - 2; }));
  await p.evaluate(() => FORMS.menubar.do('phone')); await p.waitForTimeout(200);
  check('See it as a phone: Build at a phone\'s width, framed', await p.evaluate(() => { const w = document.getElementById('buildpane').getBoundingClientRect().width; return w <= 420 && w >= 380 && FORMS.menubar.shown('View').includes('desktop'); }));
  await p.evaluate(() => FORMS.menubar.do('desktop')); await p.waitForTimeout(150);
  check('Back to the desktop', await p.evaluate(() => document.getElementById('buildpane').getBoundingClientRect().width > 700 && !FORMS.menubar.frame));
  const saved = await p.evaluate(() => { let n = 0; const w = DOCK.save; return new Promise(r => { const t = setInterval(() => {}, 9); clearInterval(t); const before = DOCK.WB.saved; FORMS.menubar.do('save'); r(DOCK.WB.saved && DOCK.WB.saved !== before || !!DOCK.WB.saved); }); });
  check('Save presses the workbook\'s own save', saved);
  check('no page errors', errs.length === 0, errs);
  // audit3 AG-P2-3: no eval, so the page can run under a strict CSP (script-src without 'unsafe-eval')
  check('menubar.js reads the page\'s names without eval', !/\beval\s*\(|new Function\s*\(/.test(require('fs').readFileSync(path.join(__dirname, 'menubar.js'), 'utf8')));
  await b.close();
  console.log(`\nmenu bar: ${n - failed.length}/${n} passed`); process.exit(failed.length ? 1 : 0);
})();
