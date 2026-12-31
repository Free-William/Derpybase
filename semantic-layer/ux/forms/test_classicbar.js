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

  // ---------- every item really acts (the 12-31 reviews: Sort and Full screen were silent no-ops)
  p = await open('classic');
  p.cerr = []; p.on('console', m => { if (m.type() === 'error') p.cerr.push(m.text()); });
  await p.evaluate(() => { state.rows = ['payer']; state.viz = 'bars'; state.vz = Object.assign({}, state.vz, {sort: ''}); renderAll(); });
  await p.waitForTimeout(300);
  const sortReady = await p.evaluate(() => { FORMS.classic.open('Format'); const b = document.querySelector('#clbar [data-cli="sort"]'); return b && b.getAttribute('aria-disabled'); });
  ok(sortReady === 'false', 'Format > Sort is ready on bars by payer', sortReady);
  await p.click('#clbar [data-cli="sort"]'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => (state.vz || {}).sort === 'desc'), 'Format > Sort sorts the chart largest first', await p.evaluate(() => state.vz));
  await p.evaluate(() => FORMS.classic.open('View')); await p.click('#clbar [data-cli="full"]'); await p.waitForTimeout(300);
  const fs = await p.evaluate(() => ({on: document.body.classList.contains('dfull'), bar: getComputedStyle(document.querySelector('#clbar')).display}));
  ok(fs.on && fs.bar === 'none', 'View > Full screen shows the chart alone, menus hidden', fs);
  await p.keyboard.press('Escape'); await p.waitForTimeout(250);
  ok(await p.evaluate(() => !document.body.classList.contains('dfull') && getComputedStyle(document.querySelector('#clbar')).display !== 'none'), 'Escape leaves full screen, menus back');
  const redo = await p.evaluate(() => { FORMS.classic.open('Edit'); const r = document.querySelector('#redo'); const b = document.querySelector('#clbar [data-cli="redo"]'); return {page: !!(r && (r.disabled || r.getAttribute('aria-disabled') === 'true')), menu: b && b.getAttribute('aria-disabled')}; });
  ok(!redo.page || redo.menu === 'true', 'Redo is greyed whenever the page has nothing to redo', redo);
  // every ready item runs without an error
  const ids = await p.evaluate(() => FORMS_ROWS.classic_menus.filter(r => !['full', 'about', 'feel', 'palette', 'source', 'newsheet'].includes(r.do)).map(r => r.item));
  for (const id of ids){
    const r = await p.evaluate(id => { switchTab('build'); FORMS.classic.open(FORMS_ROWS.classic_menus.find(x => x.item === id).menu); const b = document.querySelector(`#clbar [data-cli="${id}"]`); if (!b || b.getAttribute('aria-disabled') === 'true') return 'greyed'; b.click(); return 'ran'; }, id);
    await p.waitForTimeout(60); await p.keyboard.press('Escape');
  }
  ok(p.cerr.filter(t => /menu/.test(t)).length === 0 && p.errs.length === 0, 'every ready item runs without an error', [p.cerr, p.errs]);
  // Build-only items are greyed on other tabs, with the reason
  await p.evaluate(() => { switchTab('dash'); FORMS.classic.open('View'); }); await p.waitForTimeout(200);
  const zoom = await p.evaluate(() => { const b = document.querySelector('#clbar [data-cli="bigger"]'); return {off: b.getAttribute('aria-disabled'), why: b.title}; });
  ok(zoom.off === 'true' && /Build/.test(zoom.why), 'on the Dashboard, View > Zoom in is greyed and says it works in Build', zoom);
  // switching forms closes an open menu and keeps a phone preview
  await p.evaluate(() => { switchTab('build'); FORMS.menubar.do('phone'); FORMS.classic.open('File'); FORMS.set('bar', 'ribbon'); FORMS.set('bar', 'classic'); });
  ok(await p.evaluate(() => !document.querySelector('#clbar .clm.open') && document.body.dataset.mbframe === 'phone'), 'classic to ribbon and back: no menu left open, the phone preview kept');
  await p.evaluate(() => FORMS.menubar.do('desktop'));
  await p.close();

  // ---------- ribbon keyboard: F10 to the tabs, arrows between them, down into the buttons
  p = await open('ribbon');
  await p.keyboard.press('F10'); await p.waitForTimeout(80);
  ok(await p.evaluate(() => document.activeElement && document.activeElement.dataset.clt === 'Edit'), 'F10 puts the focus on the ribbon tab');
  await p.keyboard.press('ArrowRight'); await p.waitForTimeout(80);
  ok(await p.evaluate(() => document.activeElement.dataset.clt === 'View' && FORMS.classic.tab === 'View'), 'ArrowRight moves to View and shows it');
  await p.keyboard.press('ArrowDown'); await p.waitForTimeout(80);
  ok(await p.evaluate(() => !!(document.activeElement && document.activeElement.dataset.cli)), 'ArrowDown goes into its buttons');
  // folded, the keyboard still opens it (Codex and Antigravity on BEAST, 12-31): Enter, Space and ArrowDown
  for (const k of ['Enter', ' ', 'ArrowDown']){
    await p.evaluate(() => { FORMS.classic.paint(); }); await p.dblclick('#clbar [data-clt="View"]'); await p.waitForTimeout(120);
    ok(await p.evaluate(() => FORMS.classic.folded), `folded before ${k === ' ' ? 'Space' : k}`);
    await p.keyboard.press('F10'); await p.keyboard.press(k); await p.waitForTimeout(120);
    const st = await p.evaluate(() => ({folded: FORMS.classic.folded, panel: !!document.querySelector('#clbar .clpanel'), focus: document.activeElement && (document.activeElement.dataset.clt || document.activeElement.dataset.cli)}));
    ok(!st.folded && st.panel && !!st.focus, `${k === ' ' ? 'Space' : k} on a folded ribbon opens it and keeps the focus in it`, st);
  }
  await p.close();

  // ---------- a phone-wide window: the bar fits (wraps), nothing scrolls sideways because of it
  for (const f of ['classic', 'ribbon']){
    const q = await browser.newPage({viewport: {width: 390, height: 844}}); await q.goto('file://' + path.resolve(PAGE) + '?form.bar=' + f + '#build');
    await q.waitForFunction(() => window.FORMS && FORMS.classic); await q.waitForTimeout(300);
    const w = await q.evaluate(() => { const b = document.querySelector('#clbar'); return {bar: b.getBoundingClientRect().right, sw: b.scrollWidth, cw: b.clientWidth}; });
    ok(w.bar <= 390 && w.sw <= w.cw + 1, `${f} at 390 px: the bar fits the window`, w);
    await q.close();
  }

  // ---------- off: nothing drawn
  p = await open('off');
  ok(await p.evaluate(() => !document.querySelector('#clbar')), 'bar off draws no classic bar');
  await p.close();
  await browser.close();
  console.log(`classic menus: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
