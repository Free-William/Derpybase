// SPDX-License-Identifier: Apache-2.0
// Watch a number (dash/watch.js): right-click a mark on a dashboard tile, Watch this number, and the corner tracker
// keeps the pinned value, its cutoff and filters, and says what the same mark reads now. Each check has a known-bad twin.
// Run: node dash/test_watch.js [studio.html]
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); }
const url = 'file://' + path.resolve(__dirname, '..', process.argv[2] || 'studio.html');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };
(async () => {
  const b = await chromium.launch(), p = await (await b.newContext({viewport: {width: 1440, height: 900}})).newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(url); await p.waitForTimeout(1500);
  ok(await p.evaluate(() => document.getElementById('watchbox').hidden), 'no watches: the tracker is hidden');
  // right-click the first bar of the first tile (a PMPM bar)
  const mark = p.locator('#tiles .tile[data-ti] [data-cfk][role=graphics-symbol]').first();
  const lab = await mark.getAttribute('aria-label');
  await mark.click({button: 'right'}); await p.waitForTimeout(300);
  const items = await p.$$eval('#ctxmenu [role=menuitem]', e => e.map(x => x.textContent.trim()));
  const w = items.find(t => /Watch this number/.test(t));
  ok(w, 'right-click on a mark offers Watch this number: ' + items.join(' | '));
  ok(w && w.includes(lab.match(/:\s*([-$\d.,]+)/)[1].replace(/,$/, '')), 'the menu item names the value the mark carries: ' + w);
  ok(!items.some(t => /Watch this number \((|.*,)\)/.test(t)), 'known-bad: an empty value or a trailing comma');
  // right-click on the tile title (not a mark): no watch item
  await p.keyboard.press('Escape'); await p.locator('#tiles .tile[data-ti] h5').first().click({button: 'right'}); await p.waitForTimeout(300);
  const items2 = await p.$$eval('#ctxmenu [role=menuitem]', e => e.map(x => x.textContent.trim()));
  ok(items2.length && !items2.some(t => /Watch/.test(t)), 'on the tile title (no mark) the menu has no watch item');
  await p.keyboard.press('Escape');
  await mark.click({button: 'right'}); await p.waitForTimeout(300);
  await p.click('#ctxmenu [role=menuitem]:has-text("Watch this number")'); await p.waitForTimeout(400);
  const s1 = await p.evaluate(() => ({hidden: document.getElementById('watchbox').hidden, rows: WATCH.rows(), state: document.querySelector('#watchbox .watch-state').textContent, saved: localStorage.getItem(WATCH.KEY)}));
  ok(!s1.hidden && s1.rows.length === 1, 'the watch is in the tracker');
  ok(s1.rows[0].cutoff && /^CUT-/.test(s1.rows[0].cutoff), 'it keeps the tile cutoff: ' + s1.rows[0].cutoff);
  ok(s1.rows[0].filters === '', 'no slicer: the filters are empty');
  ok(/same now/.test(s1.state), 'with nothing changed it says same now: ' + s1.state);
  ok(s1.saved && JSON.parse(s1.saved).length === 1, 'saved in this browser');
  // a slicer on another payer: the same mark is not drawn; the tracker says so and that the filters changed, and keeps the pinned value
  const payer = s1.rows[0].what.split('·')[1].split(',')[0].trim();
  await p.click('text=+ Slicer'); await p.waitForTimeout(300); await p.keyboard.press('Enter'); await p.waitForTimeout(300);
  const other = await p.$$eval('#dslpop [role=option]', (e, py) => e.map(x => x.textContent.trim()).find(t => t !== py), payer);
  await p.locator('#dslpop [role=option]').filter({hasText: other}).first().click(); await p.keyboard.press('Escape'); await p.waitForTimeout(700);
  const s2 = await p.evaluate(() => ({state: document.querySelector('#watchbox .watch-state').textContent, val: document.querySelector('#watchbox .watch-val').textContent, rows: WATCH.rows()}));
  ok(/not drawn|now/.test(s2.state) && /filters changed/.test(s2.state), 'under another payer it says the number is not drawn and that filters changed: ' + s2.state);
  ok(s2.val === s1.rows[0].value, 'the pinned value never changes: ' + s2.val);
  ok(!/same now/.test(s2.state), 'known-bad: claims same now under a different filter');
  // reload keeps it; x removes it
  await p.reload(); await p.waitForTimeout(1500);
  ok(await p.evaluate(() => WATCH.rows().length === 1 && !document.getElementById('watchbox').hidden), 'a reload keeps the watch');
  await p.click('#watchbox .watch-x'); await p.waitForTimeout(200);
  ok(await p.evaluate(() => WATCH.rows().length === 0 && document.getElementById('watchbox').hidden), 'x removes it and the tracker hides');
  ok(errs.length === 0, 'no page errors: ' + errs.join('; '));
  await b.close();
  console.log(`${pass}/${pass + fail} watch checks passed`); process.exit(fail ? 1 : 0);
})();
