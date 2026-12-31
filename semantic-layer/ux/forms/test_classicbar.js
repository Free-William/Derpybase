// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Classic menus and the ribbon (family "bar", forms classic and ribbon; rows forms/classic_menus.csv): the familiar
// corporate menu bar Enterprise opens with. Every menu and item is a row and stays where it is: an item that can't act
// yet is greyed with the reason, never hidden. The ribbon draws the same rows as tabs and groups. Both reach the page's
// own controls, sit above every tab, leave the chart its room, and work from the keyboard.
// Run: node forms/test_classicbar.js
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = path.join(__dirname, '..', 'studio.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 400) : '')); } };
(async () => {
  const opts = process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {};
  const browser = await chromium.launch(opts);
  const open = async (form, tab) => { const p = await browser.newPage({viewport: {width: 1440, height: 900}}); p.errs = []; p.on('pageerror', e => p.errs.push(e.message));
    await p.goto('file://' + path.resolve(PAGE) + '?form.bar=' + form + '#' + (tab || 'build')); await p.waitForFunction(() => window.FORMS && FORMS.classic); await p.waitForTimeout(400); return p; };
  const rowsOf = p => p.evaluate(() => FORMS_ROWS.classic_menus);

  // ---------- classic
  let p = await open('classic');
  const rows = await rowsOf(p);
  const menus = [...new Set(rows.map(r => r.menu))];
  ok(menus.join(',') === 'File,Edit,View,Insert,Format,Data,Window,Help', 'the classic menus, in the usual order', menus);
  const can = await p.evaluate(() => Object.keys(FORMS.classic.actions()));
  for (const r of rows) ok(can.includes(r.do) || /^tab:/.test(r.do), `${r.menu} > ${r.label}: its action exists`, r.do);
  const whens = await p.evaluate(() => FORMS_ROWS.menubar_when.map(w => w.when));
  for (const r of rows) ok(whens.includes(r.needs), `${r.menu} > ${r.label}: needs a known rule`, r.needs);
  ok(await p.evaluate(() => !!document.querySelector('#clbar[role=menubar]')), 'a menu bar is drawn');
  ok(await p.evaluate(() => !document.querySelector('#mbbar')), 'Studio\'s own changing menu bar is not drawn as well');
  const titles = await p.evaluate(() => [...document.querySelectorAll('#clbar [data-clt]')].map(b => b.textContent.trim()));
  ok(titles.join(',') === menus.join(','), 'its titles are the rows', titles);
  // a blank canvas (Studio opens with a demo view, so empty the shelves first): File holds every row, the ones that
  // need a view greyed with why
  await p.evaluate(() => { state.vals = []; state.rows = []; renderAll(); FORMS.classic.open('File'); });
  const file = await p.evaluate(() => [...document.querySelectorAll('#clbar .clm.open [data-cli]')].map(b => ({i: b.dataset.cli, off: b.getAttribute('aria-disabled') === 'true', why: b.title})));
  ok(file.length === rows.filter(r => r.menu === 'File').length, 'File shows every one of its rows, blank canvas or not', file);
  const save = file.find(x => x.i === 'save');
  ok(save && save.off && /canvas/i.test(save.why), 'Save is greyed on a blank canvas, and says why', save);
  ok(file.find(x => x.i === 'new') && !file.find(x => x.i === 'new').off, 'New sheet is ready');
  // pressing a greyed item does nothing; a ready one acts
  // aria-disabled: Playwright won't press it unless told
  await p.click('#clbar [data-cli="save"]', {force: true}); await p.waitForTimeout(150);
  ok(await p.evaluate(() => !!document.querySelector('#clbar .clm.open')), 'a greyed item keeps its menu open');
  // put a measure on the canvas: Save turns ready in the same place
  await p.evaluate(() => { state.vals = ['paid']; renderAll(); });
  await p.evaluate(() => FORMS.classic.open('File'));
  const save2 = await p.evaluate(() => { const b = document.querySelector('#clbar .clm.open [data-cli="save"]'); return b && b.getAttribute('aria-disabled'); });
  ok(save2 === 'false', 'with a view on the canvas, Save is ready, in the same place', save2);
  // keyboard: F10 opens the first menu, arrows move, Escape closes
  await p.evaluate(() => FORMS.classic.open(''));
  await p.keyboard.press('F10'); await p.waitForTimeout(80);
  ok(await p.evaluate(() => (document.querySelector('#clbar .clm.open') || {}).dataset?.clm === 'File'), 'F10 opens File');
  await p.keyboard.press('ArrowRight'); await p.waitForTimeout(80);
  ok(await p.evaluate(() => document.querySelector('#clbar .clm.open').dataset.clm === 'Edit'), 'ArrowRight moves to Edit');
  await p.keyboard.press('Escape'); await p.waitForTimeout(80);
  ok(await p.evaluate(() => !document.querySelector('#clbar .clm.open')), 'Escape closes the menu');
  // Window > Dashboard switches tab; the bar stays above every tab
  await p.evaluate(() => FORMS.classic.open('Window')); await p.click('#clbar [data-cli="w-dash"]'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => state.tab === 'dash' && !!document.querySelector('#clbar')), 'Window > Dashboard opens the dashboard, menu bar still there');
  const h = await p.evaluate(() => document.querySelector('#clbar').getBoundingClientRect().height);
  ok(h > 0 && h <= 34, 'the classic bar is one slim line', h);
  ok(p.errs.length === 0, 'classic: no page errors', p.errs);
  await p.close();

  // ---------- ribbon: the same rows as tabs and groups
  p = await open('ribbon');
  ok(await p.evaluate(() => !!document.querySelector('#clbar.ribbon')), 'the ribbon is drawn');
  const tabs = await p.evaluate(() => [...document.querySelectorAll('#clbar [data-clt]')].map(b => b.textContent.trim()));
  ok(tabs.join(',') === menus.join(','), 'its tabs are the same menus', tabs);
  const shown = await p.evaluate(() => ({tab: document.querySelector('#clbar [data-clt][aria-selected=true]').dataset.clt,
    groups: [...document.querySelectorAll('#clbar .clgroup')].map(g => g.dataset.clg), n: document.querySelectorAll('#clbar .clpanel [data-cli]').length}));
  ok(shown.tab === 'Edit' && shown.groups.length >= 1 && shown.n === rows.filter(r => r.menu === 'Edit').length, 'the ribbon opens on Edit with its groups', shown);
  const rh = await p.evaluate(() => document.querySelector('#clbar').getBoundingClientRect().height);
  ok(rh > 34 && rh <= 110, 'the ribbon stays under 110 px', rh);
  await p.dblclick('#clbar [data-clt="Edit"]'); await p.waitForTimeout(120);
  const rc = await p.evaluate(() => document.querySelector('#clbar').getBoundingClientRect().height);
  ok(rc <= 34, 'double-clicking a tab folds the ribbon to one line, as Office does', rc);
  await p.click('#clbar [data-clt="Data"]'); await p.waitForTimeout(120);
  const d = await p.evaluate(() => ({n: document.querySelectorAll('#clbar .clpanel [data-cli]').length, blend: (document.querySelector('#clbar .clpanel [data-cli="blend"]') || {}).title}));
  ok(d.n === rows.filter(r => r.menu === 'Data').length && /two sources/i.test(d.blend || ''), 'Data shows every item; Blend greyed says it needs two sources', d);
  for (const t of ['build', 'dash']){ await p.evaluate(t => switchTab(t), t); await p.waitForTimeout(300);
    const a = await p.evaluate(() => window.FEEL && FEEL.audit ? FEEL.audit() : []); ok(a.length === 0, `ribbon: no contrast failures on ${t}`, a.slice(0, 3)); }
  ok(p.errs.length === 0, 'ribbon: no page errors', p.errs);
  await p.close();

  // ---------- off: nothing drawn
  p = await open('off');
  ok(await p.evaluate(() => !document.querySelector('#clbar')), 'bar off draws no classic bar');
  await p.close();
  await browser.close();
  console.log(`classic menus: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
