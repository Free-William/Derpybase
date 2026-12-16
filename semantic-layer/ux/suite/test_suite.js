// Browser checks for the suite and gallery: node test_suite.js (needs playwright). Exit code is the number of failures.
const { chromium } = require('playwright');
const path = require('path');
const BASE = 'file://' + path.resolve(__dirname);
let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };

async function drag(p, from, to) {
  const a = await p.locator(from).first().boundingBox(), b = await p.locator(to).first().boundingBox();
  await p.mouse.move(a.x + a.width / 2, a.y + a.height / 2); await p.mouse.down();
  await p.mouse.move(a.x + a.width / 2 + 20, a.y + a.height / 2 + 5, { steps: 3 });
  await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 8 }); await p.mouse.up(); await p.waitForTimeout(150);
}

(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } }); const p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(BASE + '/suite.html?ds=school&viz=line&look=desk'); await p.waitForTimeout(300);

  // the view has the room; the menu starts showing, then hides itself to a lip
  ok(await p.locator('#view .mk').count() > 0, 'line view draws marks');
  await p.waitForTimeout(2600); await p.mouse.move(700, 500); await p.waitForTimeout(1200);
  ok(!(await p.evaluate(() => document.body.classList.contains('menu-on'))), 'top menu hides itself when not pinned');
  await p.mouse.move(700, 3); await p.waitForTimeout(100);
  ok(await p.evaluate(() => document.body.classList.contains('menu-on')), 'top edge brings the menu back');
  const sw = await p.evaluate(() => document.getElementById('stage').getBoundingClientRect().width);
  ok(sw / 1440 > 0.75, 'the view keeps most of the width with the panel open (' + Math.round(sw) + ' px)');

  // drag a field onto a shelf
  await drag(p, '.chip[data-field="attendance_pct"]', '.shelf[data-slot="y"]');
  ok(await p.evaluate(() => SUITE_APP.st.enc.y === 'attendance_pct'), 'drag a measure onto Rows sets it');
  // wrong kind is refused with a reason
  await drag(p, '.chip[data-field="subject"]', '.shelf[data-slot="y"]');
  ok(await p.evaluate(() => SUITE_APP.st.enc.y === 'attendance_pct' && /takes/.test(document.getElementById('toast').textContent)), 'a dimension dropped on Rows is refused with a reason');
  // drag a pill off a shelf to the panel to remove it
  await drag(p, '.shelf[data-slot="color"] .pill', '#panel');
  ok(await p.evaluate(() => SUITE_APP.st.enc.color === '-' && document.querySelectorAll('#view path.mk').length === 1), 'dragging a pill back to the panel removes it');
  // undo brings it back
  await p.keyboard.press('Control+z'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => SUITE_APP.st.enc.color === 'school'), 'Ctrl+Z puts it back');
  // drag a view card from the Views tab onto the stage
  await p.click('#tabs button[data-t="views"]'); await p.waitForTimeout(150);
  await drag(p, '.vcard[data-viz="heat"]', '#view');
  ok(await p.evaluate(() => SUITE_APP.st.viz === 'heat'), 'drag a view card onto the stage switches the view');

  // dataset chooser by key, every fitting view arrives with it
  await p.click('#view', { position: { x: 5, y: 5 } }); await p.keyboard.press('Escape'); await p.keyboard.press('d'); await p.waitForTimeout(200);
  ok(await p.locator('#chooser:not([hidden]) .dscard').count() >= 5, 'D opens the chooser with every dataset');
  await p.locator('.dscard', { hasText: 'World health' }).click(); await p.waitForTimeout(300);
  ok(await p.evaluate(() => SUITE_APP.st.ds === 'world' && SUITE_APP.st.viz === 'bubble'), 'picking a dataset opens its best view');
  ok(await p.locator('.vcard').count() >= 7, 'the Views tab lists every fitting view for it');
  ok(!(await p.locator('#scrub').isHidden()), 'a bubble view gets the year scrubber');

  // mark menu: list in Desk; keep only filters
  await p.locator('#view circle.mk').first().click({ force: true }); await p.waitForTimeout(150);
  ok(await p.locator('.ctx.list').count() === 1, 'Desk opens a list menu on a mark');
  ok(await p.locator('.ctx .citem.big').count() === 3 && await p.locator('.ctx .cmore').count() === 1, 'ranked: three big likely options, the unlikely ones folded under More');
  const ranked = await p.locator('.ctx .citem').evaluateAll(bs => bs.filter(b => b.offsetParent).length);
  await p.locator('.ctx .cfoot button', { hasText: 'Everything' }).click(); await p.waitForTimeout(150);
  const flat = await p.locator('.ctx .citem').count();
  ok(flat > ranked && await p.locator('.ctx .citem.big').count() === 0, 'Everything shows every option flat, like other tools (' + flat + ' vs ' + ranked + ' showing when ranked)');
  await p.locator('.ctx .cfoot button', { hasText: 'Ranked' }).click(); await p.waitForTimeout(150);
  await p.locator('.ctx .cwhy').click(); await p.waitForTimeout(150);
  ok(await p.locator('.dwhy tr').count() > 10 && /likely\.csv/.test(await p.locator('.dwhy').innerText()), 'Why this order? lists every option with its score and the rows behind it');
  await p.locator('#view circle.mk').first().click({ force: true }); await p.waitForTimeout(150);
  await p.locator('.ctx .citem', { hasText: 'Keep only' }).click(); await p.waitForTimeout(200);
  ok(await p.evaluate(() => SUITE_APP.st.filters.length === 1), 'Keep only adds a filter chip');
  ok(await p.locator('.derpish .dsay.tiny').count() >= 2 && await p.locator('.derpish .dsay.bigone').count() >= 1 && /\[here: region\]/.test(await p.locator('.derpish').innerText()), 'Pip says Keep only in Derpish, asks the big one, and the picked field is filled in');
  ok(await p.evaluate(() => { const u = JSON.parse(localStorage.getItem('suite.used')); return u.keep === 1; }), 'the pick is remembered as a habit');
  // Arcade: radial ring
  await p.evaluate(() => SUITE_APP.setLook('arcade')); await p.waitForTimeout(300);
  await p.locator('#view circle.mk').first().click({ force: true }); await p.waitForTimeout(400);
  ok(await p.locator('.ctx.radial').count() === 1, 'Arcade opens a radial ring menu');
  await p.keyboard.press('Escape');

  // panel pops in to a rail, the view gets the room
  await p.keyboard.press('\\'); await p.waitForTimeout(450);
  const sw2 = await p.evaluate(() => document.getElementById('stage').getBoundingClientRect().width);
  ok(sw2 > sw + 150, 'backslash folds the panel to a rail and widens the view');

  // the anchor: Ctrl+0 returns to the plain look, panel open, menu pinned
  await p.keyboard.press('Control+0'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => document.body.dataset.look === 'desk' && document.body.dataset.panel === 'open' && document.body.dataset.pin === '1'), 'Ctrl+0 resets look, panel and menu');

  // reduced motion
  const p2 = await (await b.newContext({ reducedMotion: 'reduce' })).newPage(); await p2.goto(BASE + '/suite.html'); await p2.waitForTimeout(200);
  ok(await p2.evaluate(() => document.body.dataset.calm === '1'), 'system reduced-motion turns motion off');


  // ---- right-click menus from rows/actions.csv, answers chained in the Detail tab ----
  await p.goto(BASE + '/suite.html?ds=world&viz=bubble&look=desk'); await p.waitForTimeout(400);
  await p.locator('#view circle.mk').nth(5).click({ button: 'right', force: true }); await p.waitForTimeout(200);
  const groups = await p.locator('.ctx .cgroup').allTextContents();
  ok(['Filter', 'Compare', 'Explain', 'Keep'].every(g => groups.includes(g)), 'mark menu is grouped: ' + groups.join(', '));
  ok(await p.locator('.ctx .citem').count() >= 12, 'mark menu offers a dozen or more actions (' + await p.locator('.ctx .citem').count() + ')');
  await p.locator('.ctx .citem', { hasText: 'Why this number?' }).click(); await p.waitForTimeout(200);
  ok(await p.locator('#pane-detail:not([hidden]) .dsteps li').count() >= 3, 'Why opens a step-by-step card in the Detail tab');
  await p.locator('.dchip', { hasText: 'Where it comes from' }).click(); await p.waitForTimeout(150);
  ok(await p.locator('.dflow li').count() >= 5, 'the card chains into lineage (source, dataset, fields, view, mark)');
  await p.locator('#view circle.mk').nth(5).click({ button: 'right', force: true }); await p.waitForTimeout(150);
  await p.locator('.ctx .citem', { hasText: 'Change since' }).click(); await p.waitForTimeout(150);
  ok(await p.locator('.dcompare .dbarrow').count() === 2, 'Change since the last year compares two periods');
  await p.locator('#view circle.mk').nth(5).click({ button: 'right', force: true }); await p.waitForTimeout(150);
  await p.locator('.ctx .citem', { hasText: 'Find the 5' }).click(); await p.waitForTimeout(200);
  ok(await p.locator('#view .mk.lit2').count() >= 6, 'Find the 5 most like this lights six marks');
  await p.locator('#view').click({ button: 'right', position: { x: 30, y: 30 } }); await p.waitForTimeout(150);
  ok(await p.locator('.ctx .citem', { hasText: 'Stop highlighting' }).count() === 1, 'canvas menu knows something is lit');
  await p.keyboard.press('Escape');
  // field menu: describe, filter by ticking
  await p.click('#tabs button[data-t="fields"]'); await p.waitForTimeout(100);
  await p.locator('.chip[data-field="region"]').click({ button: 'right' }); await p.waitForTimeout(150);
  await p.locator('.ctx .citem', { hasText: 'Filter Region' }).click(); await p.waitForTimeout(150);
  await p.locator('.dpick input').first().uncheck(); await p.locator('.dchip', { hasText: 'Keep the ticked' }).click(); await p.waitForTimeout(200);
  ok(await p.evaluate(() => SUITE_APP.st.filters.some(f => f[0] === 'in' && f[2].length === 3)), 'Filter Region… keeps the ticked values');
  await p.click('#tabs button[data-t="fields"]'); await p.waitForTimeout(100);
  await p.locator('.chip[data-field="life_expectancy"]').click({ button: 'right' }); await p.waitForTimeout(150);
  await p.locator('.ctx .citem', { hasText: 'Describe' }).click(); await p.waitForTimeout(150);
  ok(/Median/.test(await p.locator('#pane-detail').textContent()), 'Describe shows range, median and source');
  // drill into a branch of the tree, then back up
  await p.goto(BASE + '/suite.html?ds=tree&viz=sunburst&look=desk'); await p.waitForTimeout(400);
  await p.locator('#view path.mk').first().dispatchEvent('click'); await p.waitForTimeout(150);
  await p.locator('.ctx .citem', { hasText: 'Drill into' }).click(); await p.waitForTimeout(250);
  ok(await p.evaluate(() => SUITE_APP.st.filters.length === 1), 'Drill into a branch');
  await p.locator('#view path.mk').first().dispatchEvent('click'); await p.waitForTimeout(150);
  await p.locator('.ctx .citem', { hasText: 'Back up a level' }).click(); await p.waitForTimeout(250);
  ok(await p.evaluate(() => SUITE_APP.st.filters.length === 0), 'Back up a level');
  // break down a bar by the next field
  await p.goto(BASE + '/suite.html?ds=school&viz=heat&look=desk'); await p.waitForTimeout(400);
  await p.locator('#view rect.mk').first().click({ force: true }); await p.waitForTimeout(150);
  const bd = p.locator('.ctx .citem', { hasText: 'Break' }); ok(await bd.count() === 1, 'Break down by the next field is offered');
  await bd.click(); await p.waitForTimeout(250);
  ok(await p.evaluate(() => SUITE_APP.st.viz === 'bar' && SUITE_APP.st.filters.length === 1), 'Break down filters and splits by the next field');
  // Arcade: a ring of groups opening into a ring of actions
  await p.evaluate(() => SUITE_APP.setLook('arcade')); await p.waitForTimeout(300);
  await p.locator('#view rect.mk').first().click({ force: true }); await p.waitForTimeout(400);
  ok(await p.locator('.ctx.radial .cgroupb').count() >= 4, 'Arcade shows a ring of groups');
  await p.locator('.ctx.radial .cgroupb', { hasText: 'Explain' }).click(); await p.waitForTimeout(400);
  ok(await p.locator('.ctx.radial .cback').count() === 1 && await p.locator('.ctx.radial .citem:not(.cback)').count() >= 1, 'a group opens into its own ring with a way back');
  await p.keyboard.press('Escape');

  // fields that describe themselves; nubs; hover; overlays
  await p.evaluate(() => { SUITE_APP.setLook('desk'); SUITE_APP.pickDataset && SUITE_APP.pickDataset('world'); }); await p.waitForTimeout(400);
  await p.evaluate(() => SUITE_APP.setTab('fields'));
  ok(await p.locator('#pane-fields .chip .mini').count() === await p.locator('#pane-fields .chip').count(), 'every field chip carries its own little graph');
  ok(await p.locator('#pane-fields .chip .nub').count() > 3 && await p.locator('.shelf .socks .nub').count() >= 2, 'chips carry nubs and shelves show the sockets they take');
  await p.evaluate(() => SUITE_APP.setViz('bar', {}, true)); await p.waitForTimeout(300);
  await p.locator('#view rect.mk').first().hover({ force: true }); await p.waitForTimeout(150);
  ok(/Rank 1 of/.test(await p.locator('#tip').innerText()) && /likely:/.test(await p.locator('#tip').innerText()), 'the hover card gives rank, meaning, source and the likeliest next step');
  await p.evaluate(() => SUITE_ACTIONS.DO.refavg({})); await p.waitForTimeout(100);
  ok(await p.locator('#view .ov .ovline').count() === 1, 'an average line can be added to a bar view');
  await p.evaluate(() => SUITE_ACTIONS.DO.sortname()); await p.waitForTimeout(200);
  ok(await p.evaluate(() => SUITE_APP.st.sort === 'name'), 'bars can be sorted by name');
  // edit mode: its own menus; renames, keys
  await p.keyboard.press('e'); await p.waitForTimeout(200);
  ok(await p.evaluate(() => SUITE_APP.st.mode === 'edit' && document.body.dataset.mode === 'edit'), 'E switches to edit mode');
  await p.evaluate(() => { SUITE_APP.openPanel(); SUITE_APP.setTab('fields'); }); await p.waitForTimeout(300);
  const ch = p.locator('#pane-fields .chip').first(), fname = await ch.getAttribute('data-field');
  await ch.click({ button: 'right' }); await p.waitForTimeout(150);
  ok(await p.locator('.ctx .citem', { hasText: 'Rename' }).count() === 1 && await p.locator('.ctx .citem', { hasText: 'Keep only' }).count() === 0, 'edit mode has its own field menu');
  await p.locator('.ctx .citem', { hasText: 'Give' }).click(); await p.waitForTimeout(100);
  await p.locator('.dkeycap').press('k'); await p.waitForTimeout(200);
  await p.locator('.ctx').count();
  await p.evaluate(() => SUITE_APP.setTab('fields')); await p.waitForTimeout(100);
  await ch.click({ button: 'right' }); await p.waitForTimeout(150);
  await p.locator('.ctx .citem', { hasText: 'Rename' }).click(); await p.waitForTimeout(100);
  await p.locator('.dinput').fill('My own name'); await p.locator('.dinput').press('Enter'); await p.waitForTimeout(200);
  await p.evaluate(() => SUITE_APP.setTab('fields'));
  ok(await p.locator('#pane-fields .chip .nm', { hasText: 'My own name' }).count() === 1, 'a field can be renamed in edit mode');
  await p.evaluate(() => document.activeElement.blur()); await p.keyboard.press('e'); await p.waitForTimeout(200);
  ok(await p.evaluate(() => SUITE_APP.st.mode === 'use'), 'E goes back to use mode');
  await p.evaluate(() => SUITE_APP.setViz('table', {}, true)); await p.waitForTimeout(200);
  await p.keyboard.press('k'); await p.waitForTimeout(250);
  ok(await p.evaluate(f => JSON.stringify(SUITE_APP.st.enc).includes(f), fname), 'the key given in edit mode puts its field on the view in use mode');
  // the universal list: functions bring their variables, groups bring group behaviors, / shows the same list
  await p.evaluate(() => SUITE_APP.setViz('scatter', {}, true)); await p.waitForTimeout(300);
  await p.evaluate(() => SUITE_ACTIONS.DO.cluster({})); await p.waitForTimeout(100);
  await p.locator('#view').click({ button: 'right', position: { x: 30, y: 30 } }); await p.waitForTimeout(150);
  await p.locator('.ctx .citem', { hasText: 'One more cluster (4)' }).click(); await p.waitForTimeout(150);
  ok(await p.locator('#view .ov .ovcent').count() === 4, 'a function on the view brings its own variable: one more cluster');
  await p.evaluate(() => { const C = SUITE_FIELDS.custom(); const fs = SUITE.fieldsOf('world').filter(f => f.kind === 'measure').slice(0, 3).map(f => f.field); fs.forEach(f => C.folders[f] = 'Vitals'); SUITE_FIELDS.save(C); SUITE_APP.setMode('edit'); SUITE_APP.setTab('fields'); }); await p.waitForTimeout(200);
  await p.locator('#pane-fields .chip.kind-measure').first().click({ button: 'right' }); await p.waitForTimeout(150);
  await p.locator('.ctx .citem', { hasText: 'Make Vitals a keyboard' }).click(); await p.waitForTimeout(200);
  ok(await p.evaluate(() => Object.keys(SUITE_FIELDS.custom().keys).filter(k => /^[1-3]$/.test(k)).length === 3), 'a group brings group behaviors: its fields become keys 1 to 3, like a keyboard');
  await p.evaluate(() => SUITE_APP.setMode('use')); await p.waitForTimeout(150);
  await p.evaluate(() => { document.activeElement.blur(); SUITE_ACTIONS.point('canvas', {}); }); await p.keyboard.press('/'); await p.waitForTimeout(150);
  ok(await p.locator('#palette .citem').count() > 10 && await p.locator('#palette .citem.grey').count() > 0, 'the / palette shows the same universal list, with what does not apply greyed and why');
  await p.keyboard.press('Escape');
  // one kind of thing: a menu drawn by the chart engine, menu headers drawn by the Fields pane's renderer, connections as objects
  await p.evaluate(() => SUITE_APP.setViz('bar', {}, true)); await p.waitForTimeout(250);
  await p.locator('#view rect.mk').first().click({ force: true }); await p.waitForTimeout(150);
  ok(await p.locator('.ctx .cheads .chip .mini').count() >= 2, 'a mark menu shows its fields with the same chips as the Fields pane, little graphs included');
  await p.locator('.ctx .cfoot button', { hasText: 'As a chart' }).click(); await p.waitForTimeout(250);
  ok(await p.locator('.ctx.chart svg .mk.citem').count() > 8, 'the same menu drawn as a treemap by the view engine, one box per option');
  await p.locator('.ctx.chart svg .mk.citem', { hasText: 'Keep only' }).first().dispatchEvent('click'); await p.waitForTimeout(250);
  ok(await p.evaluate(() => SUITE_APP.st.filters.length >= 1), 'picking a box in the chart menu runs the option');
  await p.evaluate(() => { localStorage.setItem('suite.menuview', JSON.stringify('ranked')); SUITE_APP.setTab('source'); SUITE_APP.openPanel(); }); await p.waitForTimeout(200);
  ok(await p.locator('#pane-source .conn svg .mk').count() >= 2 && /Region → Country/.test(await p.locator('#pane-source .connlist').innerText()), 'the Source tab draws how fields connect, found in the rows (Region → Country), with the view engine');
  await p.locator('#pane-source .connlist li').first().click({ button: 'right' }); await p.waitForTimeout(150);
  ok(await p.locator('.ctx .citem', { hasText: 'Show this connection as a flow' }).count() === 1 && await p.locator('.ctx .cheads .chip').count() === 2, 'a connection is an object too: its own menu, plus both fields');
  await p.keyboard.press('Escape');
  await p.evaluate(() => localStorage.clear());

  {
  // ---- the semantic layer (semantic.js and its rows): probes SL01 to SL20 of testing/usability/suite_parity.csv ----
  const SU = BASE + '/suite.html';
  const go = async (q) => { await p.goto(SU + '?' + q); await p.waitForTimeout(350); };
  const pick = async (sel, text) => { const tab = /chip|srel|sparam/.test(sel) ? (/srelitem/.test(sel) ? 'source' : 'fields') : null; if (tab) { await p.evaluate(t => { SUITE_APP.setTab(t); SUITE_APP.openPanel(); }, tab); await p.waitForTimeout(80); } await p.locator(sel).first().dispatchEvent('contextmenu'); await p.waitForTimeout(150); await p.locator('.ctx .citem', { hasText: text }).first().click(); await p.waitForTimeout(250); };
  await go('ds=world&viz=bar&look=desk'); await p.evaluate(() => { localStorage.clear(); localStorage.setItem('suite.menuview', JSON.stringify('all')); });
  // SL01, SL02, SL08: a source of several tables and their relationships; cardinality seen, declared and checked; no fan-out
  await go('ds=gb-students&viz=bar&look=desk'); await p.evaluate(() => { SUITE_APP.setTab('source'); SUITE_APP.openPanel(); }); await p.waitForTimeout(150);
  ok(await p.locator('#pane-source .smodel .stable').count() === 3 && await p.locator('#pane-source .smodel .srelline').count() === 3 && /Grand Bend district/.test(await p.locator('#pane-source .smodel h4').innerText()), 'SL01 the Source tab shows the source with its three tables and the relationships between them');
  await pick('#pane-source .srelitem', 'matches');
  ok(/many to many/.test(await p.locator('#pane-detail .dkv').innerText()) && /Keys on both sides/.test(await p.locator('#pane-detail').innerText()), 'SL02 a relationship says its keys, its declared cardinality and the one found in the rows');
  await p.evaluate(() => SUITE_APP.setMode('edit')); await p.evaluate(() => { SUITE_APP.setTab('source'); }); await p.waitForTimeout(150);
  await pick('#pane-source .srelitem', 'Set how'); await p.locator('#pane-detail .dview', { hasText: 'one to many' }).click(); await p.waitForTimeout(250);
  ok(await p.evaluate(() => SUITE_SEM.model('relations').some(r => r.cardinality === 'one to many')) && await p.locator('#pane-detail .swarn').count() === 1, 'SL02 cardinality can be declared in Edit mode, and the suite says when the rows disagree');
  await p.evaluate(() => { SUITE_APP.setMode('use'); SUITE_APP.setTab('source'); }); await p.waitForTimeout(150);
  await pick('#pane-source .srelitem', 'plain join');
  ok(await p.evaluate(() => { const c = document.querySelector('#pane-detail .dcard'); return +c.dataset.times > 2 && +c.dataset.naive > +c.dataset.right; }) && /counted about/.test(await p.locator('#pane-detail .sfan').innerText()), 'SL08 a plain join would count rows many times (fan/chasm trap); the relationship adds each table up to the keys first');
  // SL03, SL04, SL10: folders from rows, object types, synonyms and search, certification and lineage
  await go('ds=world&viz=bar&look=desk'); await p.evaluate(() => SUITE_APP.setTab('fields'));
  ok(await p.evaluate(() => { const g = [...document.querySelectorAll('#pane-fields .fgroup')].find(x => x.textContent === '▹ Health'); const fs = []; let n = g && g.nextElementSibling; while (n && n.classList.contains('chip')) { fs.push(n.dataset.field); n = n.nextElementSibling; } return fs.includes('life_expectancy') && fs.includes('life_vs_region'); }), 'SL03 the model\'s folders (field rows and calculation rows) group the Fields pane');
  ok(await p.locator('.chip[data-field="income_band"] .sbadge.otype').count() === 1 && /detail of Country/i.test(await p.locator('.chip[data-field="income_band"] .sbadge.otype').getAttribute('title')) && await p.evaluate(() => SUITE.fieldOf('world', 'population').otype === 'measure' && SUITE.fieldOf('world', 'region').otype === 'dimension'), 'SL04 every object is a dimension, a detail of another dimension, or a measure');
  await p.fill('#pane-fields .fsearch', 'lifespan'); await p.waitForTimeout(100);
  ok(await p.evaluate(() => { const v = [...document.querySelectorAll('#pane-fields .chip')].filter(c => !c.hidden).map(c => c.dataset.field); return v.includes('life_expectancy') && v.length <= 2; }) && /also called lifespan/.test(await p.locator('.chip[data-field="life_expectancy"] .about').textContent()), 'SL10 the Fields search finds a field by a synonym, and the hover says what it means and what else it is called');
  await p.fill('#pane-fields .fsearch', ''); await p.waitForTimeout(80);
  await pick('.chip[data-field="life_vs_region"]', 'Trace');
  ok(/certified by Gapminder/.test(await p.locator('#pane-detail .strace').innerText()) && /Life expectancy/.test(await p.locator('#pane-detail .strace').innerText()) && await p.locator('.chip[data-field="life_expectancy"] .sbadge.cert').count() === 1, 'SL10 lineage traces a calculation back to its certified source fields');
  // SL09: default number format and default aggregation per measure
  ok(/yrs$/.test(await p.locator('#view .ax text').first().textContent()) && /yrs/.test(await p.evaluate(() => document.querySelector('#view .mk').__info.say)), 'SL09 a measure\'s default number format reads on the axis and the marks (years)');
  await p.evaluate(() => SUITE_APP.setMode('edit')); await p.evaluate(() => SUITE_APP.setTab('fields')); await p.waitForTimeout(100);
  await pick('.chip[data-field="life_expectancy"]', 'Default aggregation'); await p.locator('#pane-detail .dview[data-agg="max"]').click(); await p.waitForTimeout(250);
  ok(await p.evaluate(() => { const m = document.querySelector('#view rect.mk'), i = m.__info, rs = SUITE.D.world.filter(r => r.region === i.filt[1] && r.year === SUITE_APP.last().year); return i.v === Math.max(...rs.map(r => r.life_expectancy)); }), 'SL09 a measure\'s default aggregation can be changed in Edit mode (Maximum) and every view uses it');
  await pick('.chip[data-field="gdp_per_person"]', 'Default number format'); await p.locator('#pane-detail .dview[data-fmt="usdshort"]').click(); await p.waitForTimeout(200);
  ok(await p.evaluate(() => SUITE.fieldOf('world', 'gdp_per_person').format === 'usdshort' && JSON.parse(localStorage.getItem('suite.custom.world')).sem.field_meta.length >= 1), 'SL09 a default number format is picked from rows and saved in the same row shape');
  // SL06, SL07: the formula editor, levels of detail
  await p.evaluate(() => SUITE_ACTIONS.DO.newcalc({})); await p.waitForTimeout(150);
  const ta = p.locator('#pane-detail .sfx'); await ta.fill(''); await ta.type('[income per'); await p.waitForTimeout(150);
  ok(await p.locator('#pane-detail .sacit', { hasText: 'Income per person' }).count() >= 1, 'SL06 the formula editor suggests fields as you type');
  await ta.press('Enter'); await ta.type(' / 1000'); await p.waitForTimeout(300);
  ok(/^\[Income per person\] \/ 1000$/.test(await ta.inputValue()) && await p.locator('#pane-detail .sstat.good .slv.lv-row').count() === 1 && await p.locator('#pane-detail .sprev .mini').count() === 1, 'SL06 a picked field goes in, and the live preview shows the level (row) and the values as a little graph');
  await ta.fill('SUM([gdp_per_person]) + [population]'); await p.waitForTimeout(250);
  const mixErr = await p.locator('#pane-detail .sstat.bad').innerText();
  await ta.fill('[Regoin]'); await p.waitForTimeout(250);
  const typo = await p.locator('#pane-detail .sstat.bad').innerText();
  ok(/mixes a total/.test(mixErr) && /Did you mean \[Region\]/.test(typo) && await p.locator('#pane-detail .ssnip mark').count() === 1, 'SL06 errors are in plain words with where they are (mixing totals with rows; a misspelt field)');
  await ta.fill('IF [life_expectancy] >= 75 THEN "long" ELSEIF [life_expectancy] >= 60 THEN "middle" ELSE "short" END'); await p.waitForTimeout(250);
  const ifOk = await p.locator('#pane-detail .sstat.good').count();
  await ta.fill('SUM([population]) / 1000000'); await p.waitForTimeout(250);
  const aggOk = await p.locator('#pane-detail .slv.lv-agg').count();
  await ta.fill('[Income per person] / 1000'); await p.locator('#pane-detail input.dinput').first().fill('Income in thousands'); await p.waitForTimeout(200);
  await p.locator('#pane-detail .dchip', { hasText: 'Save and put' }).click(); await p.waitForTimeout(350);
  ok(ifOk === 1 && aggOk === 1 && await p.evaluate(() => Object.values(SUITE_APP.st.enc).includes('income_in_thousands')) && await p.locator('.chip[data-field="income_in_thousands"] .sbadge.sem').count() === 1 && await p.locator('.chip[data-field="income_in_thousands"] .mini').count() === 1, 'SL06 IF/ELSEIF and aggregate formulas check; a saved calculation is a field with its own little graph, on the view');
  ok(await p.evaluate(() => { const d = SUITE.D['world'] && 0; const cx = SUITE_SEM.compile('DATEDIFF("day", "2021-08-23", DATEADD("month", 1, "2021-08-23"))', 'world'); const v = SUITE_SEM.ev(cx.ast, {}, {}); const w = SUITE_SEM.compile('DATENAME("weekday", "2021-08-23") + " " + STR(DATEPART("quarter", "2021-08-23"))', 'world'); return v === 31 && SUITE_SEM.ev(w.ast, {}, {}) === 'Monday 3'; }), 'SL06 date functions: DATEADD, DATEDIFF, DATENAME, DATEPART');
  ok(await p.evaluate(() => { const rs = SUITE.D.world, r = rs.find(x => x.country === 'Japan' && x.year === 2000), peers = rs.filter(x => x.region === r.region && x.year === 2000), avg = peers.reduce((a, x) => a + x.life_expectancy, 0) / peers.length; return Math.abs(r.life_vs_region - (r.life_expectancy - avg)) < 1e-9; }), 'SL07 a FIXED level of detail: each country against its region-year average, whatever the view shows');
  await p.evaluate(() => { SUITE_APP.setMode('use'); SUITE_APP.setViz('bar', { x: 'region', y: 'pop_share', color: '-' }, true); }); await p.waitForTimeout(300);
  ok(await p.evaluate(() => { const v = [...document.querySelectorAll('#view rect.mk')].map(n => n.__info.v); return v.length === 4 && Math.abs(v.reduce((a, b) => a + b, 0) - 1) < 1e-6 && /%$/.test(document.querySelector('#view rect.mk').__info.say); }), 'SL07 an aggregate over a FIXED total: each region\'s share of the world adds to 100% per year');
  await p.evaluate(() => { SUITE_SEM.put('calcs', [{ dataset: 'world', id: 'excl', label: 'All regions', kind: 'measure', expr: '{ EXCLUDE [region] : SUM([population]) }', agg: 'mean' }, ]); SUITE_SEM.put('calcs', [{ dataset: 'world', id: 'incl', label: 'Per country', kind: 'measure', expr: '{ INCLUDE [country] : SUM([population]) }', agg: 'mean' }]); SUITE_APP.paint(); }); await p.waitForTimeout(300);
  ok(await p.evaluate(() => { const rs = SUITE.D.world, tot = rs.reduce((a, r) => a + r.population, 0), jp = rs.filter(r => r.country === 'Japan').reduce((a, r) => a + r.population, 0), r = rs.find(x => x.country === 'Japan'); return r.excl === tot && r.incl === jp; }), 'SL07 INCLUDE and EXCLUDE work from the dimensions on the view');
  // SL05: hierarchies, drill down and up on any view, and built in Edit mode
  await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'life_expectancy' }, true)); await p.waitForTimeout(250);
  await pick('#view rect.mk', 'Drill down to Country');
  const down = await p.evaluate(() => SUITE_APP.st.enc.x === 'country' && SUITE_APP.st.filters.length === 1);
  await pick('#view rect.mk', 'Drill up to Region');
  ok(down && await p.evaluate(() => SUITE_APP.st.enc.x === 'region' && SUITE_APP.st.filters.length === 0), 'SL05 drill down a hierarchy from a bar, and back up');
  await p.evaluate(() => SUITE_APP.setViz('line', { color: 'region' }, true)); await p.waitForTimeout(250);
  await pick('#view path.mk', 'Drill down to Country');
  const lineDown = await p.evaluate(() => SUITE_APP.st.enc.color === 'country');
  await p.evaluate(() => { SUITE_APP.st.filters = []; SUITE_APP.setViz('heat', { y: 'region' }, true); }); await p.waitForTimeout(250);
  await pick('.shelf[data-slot="y"]', 'Drill down to Country');
  ok(lineDown && await p.evaluate(() => SUITE_APP.st.enc.y === 'country'), 'SL05 the same drill works on lines (a mark) and on a heat grid (its shelf)');
  await p.evaluate(() => SUITE_APP.setMode('edit')); await p.evaluate(() => SUITE_APP.setTab('fields')); await p.waitForTimeout(100);
  await pick('.chip[data-field="income_band"]', 'Start a hierarchy'); await p.locator('#pane-detail .sticks label', { hasText: 'Life expectancy (bins' }).locator('input').check(); await p.locator('#pane-detail .dchip', { hasText: 'Save' }).click(); await p.waitForTimeout(250);
  ok(await p.evaluate(() => SUITE_SEM.hiers().some(h => h.levels.join() === 'income_band,life_bins')) && await p.locator('#pane-fields .fgroup.shier', { hasText: 'Income band hierarchy' }).count() === 1, 'SL05 a hierarchy is built in Edit mode and shows in the Fields pane as an object with its own menu');
  // SL11, SL12, SL14: aliases, groups (from marks too), bins
  ok(await p.evaluate(() => SUITE_APP.setMode('use') || true) && await p.evaluate(() => { SUITE_APP.pickDataset('school'); return SUITE.D.school.some(r => r.term === 'Autumn term') && !SUITE.D.school.some(r => r.term === 'Fall'); }), 'SL11 aliases from rows rename values on every view (Fall reads Autumn term)');
  await p.evaluate(() => SUITE_APP.pickDataset('world')); await p.waitForTimeout(300);
  await p.evaluate(() => { SUITE_APP.setMode('edit'); SUITE_ACTIONS.DO.alias({ field: 'region' }); }); await p.waitForTimeout(150);
  await p.locator('#pane-detail input.dinput[data-v="Asia"]').fill('Asia and the Pacific'); await p.locator('#pane-detail .dchip', { hasText: 'Save' }).click(); await p.waitForTimeout(250);
  await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'population' }, true)); await p.waitForTimeout(250);
  ok(await p.evaluate(() => [...document.querySelectorAll('#view rect.mk')].some(n => /^Asia and the Pacific/.test(n.__info.say))), 'SL11 an alias made in Edit mode shows on the marks');
  await p.evaluate(() => { SUITE_APP.setMode('use'); SUITE_ACTIONS.DO.highlight({ info: { filt: ['region', 'Africa'] } }); }); await p.waitForTimeout(150);
  await p.evaluate(() => { const C = SUITE_FIELDS.custom(); delete C.sem.aliases; SUITE_FIELDS.save(C); SUITE_APP.setMode('edit'); }); await p.waitForTimeout(200);
  await p.evaluate(() => SUITE_ACTIONS.DO.highlight({ info: { filt: ['region', 'Africa'] } })); await p.waitForTimeout(100);
  await p.locator('#view').click({ button: 'right', position: { x: 30, y: 30 } }); await p.waitForTimeout(150); await p.locator('.ctx .citem', { hasText: 'Group marks' }).click(); await p.waitForTimeout(200);
  const preTicked = await p.evaluate(() => [...document.querySelectorAll('#pane-detail .sticks input:checked')].map(i => i.value));
  await p.locator('#pane-detail .sticks label', { hasText: 'Europe' }).locator('input').check(); await p.locator('#pane-detail input.dinput').nth(2).fill('Africa and Europe'); await p.locator('#pane-detail input.dinput').nth(1).fill('Elsewhere');
  await p.locator('#pane-detail .dchip', { hasText: 'Add the ticked' }).click(); await p.locator('#pane-detail .dchip', { hasText: 'Save' }).click(); await p.waitForTimeout(300);
  ok(preTicked.join() === 'Africa' && await p.evaluate(() => { const f = SUITE.fieldsOf('world').find(x => x.sem === 'group' && /Region \(group\)/.test(x.label)); return f && SUITE.D.world.every(r => r[f.field] === (['Africa', 'Europe'].includes(r.region) ? 'Africa and Europe' : 'Elsewhere')); }) && await p.locator('#pane-fields .chip.kind-dim .sbadge.s-group').count() >= 2, 'SL12 a group made from the lit marks (plus a ticked value) is a new dimension with its own chip');
  await pick('.chip[data-field="gdp_per_person"]', 'Bins of'); await p.locator('#pane-detail input.dinput').nth(1).fill('5000'); await p.locator('#pane-detail .dchip', { hasText: 'Save' }).click(); await p.waitForTimeout(300);
  ok(await p.evaluate(() => { const f = SUITE.fieldsOf('world').find(x => x.sem === 'bin' && /Income per person \(bins/.test(x.label)); return f && SUITE.D.world.some(r => r[f.field] === '0 to 5,000'); }) && await p.locator('.chip[data-field="life_bins"] .mini').count() === 1, 'SL14 bins of a measure from rows and made in Edit mode, each with its own little graph');
  // SL13, SL15, SL16: sets flipped in Use mode, combined sets, parameters driving sets, calcs and a prompt filter; model filters
  await p.evaluate(() => { SUITE_APP.setMode('use'); SUITE_APP.setViz('bar', { x: 'country', y: 'population' }, true); }); await p.waitForTimeout(300);
  const outName = await p.evaluate(() => { const n = SUITE_SEM.nodeOf('top_pop'); return [...document.querySelectorAll('#view rect.mk')].map(m => m.__info.filt[1]).find(v => !n.members[v]); });
  await p.locator('#view rect.mk').nth(await p.evaluate(v => [...document.querySelectorAll('#view rect.mk')].findIndex(m => m.__info.filt[1] === v), outName)).click({ button: 'right', force: true }); await p.waitForTimeout(150);
  await p.locator('.ctx .citem', { hasText: 'to Most populous' }).first().click(); await p.waitForTimeout(250);
  ok(await p.evaluate(v => { const n = SUITE_SEM.nodeOf('top_pop'); return Object.keys(n.members).length === 11 && n.members[v] && SUITE.D.world.filter(r => r.country === v).every(r => r.top_pop === 'In'); }, outName), 'SL13 a value flips into a set from its mark in Use mode, and the set field follows');
  ok(await p.evaluate(() => { const a = SUITE_SEM.nodeOf('top_pop').members, b = SUITE_SEM.nodeOf('long_lived').members, c = SUITE_SEM.nodeOf('big_and_long').members; return Object.keys(c).length > 0 && Object.keys(c).every(k => a[k] && b[k]) && Object.keys(a).filter(k => b[k]).length === Object.keys(c).length; }), 'SL13 a combined set is exactly the countries in both sets');
  await p.evaluate(() => SUITE_APP.setTab('fields'));
  await p.locator('.sparam[data-param="top_n"] input[type=range]').evaluate(r => { r.value = 5; r.dispatchEvent(new Event('change')); }); await p.waitForTimeout(300);
  const below = await p.evaluate(() => SUITE.D.world.filter(r => r.life_side === 'Below the line').length);
  await p.locator('.sparam[data-param="life_line"] input[type=range]').evaluate(r => { r.value = 60; r.dispatchEvent(new Event('change')); }); await p.waitForTimeout(300);
  ok(await p.evaluate(() => Object.keys(SUITE_SEM.nodeOf('top_pop').members).length === 6) && await p.evaluate(b => SUITE.D.world.filter(r => r.life_side === 'Below the line').length < b, below), 'SL15 parameter controls drive a set\'s Top N and a calculation\'s line');
  await p.locator('.sparam[data-param="region_pick"] select').selectOption('Africa'); await p.waitForTimeout(250);
  await p.locator('.smf[data-mf="onlyregion"]').click(); await p.waitForTimeout(300);
  ok(await p.evaluate(() => SUITE.D.world.length > 0 && SUITE.D.world.every(r => r.region === 'Africa')) && await p.locator('#filters .smfchip').count() === 1, 'SL15 a prompt: a list parameter (its values from the field) answers a predefined filter');
  await p.locator('#filters .smfchip').click(); await p.waitForTimeout(250);
  await p.locator('.smf[data-mf="since1990"]').click(); await p.waitForTimeout(250);
  const since = await p.evaluate(() => Math.min(...SUITE.D.world.map(r => r.year)) === 1990 && SUITE_SEM.last().X.rows.length === SUITE_SEM.base().length);
  await p.locator('.smf[data-mf="since1990"]').click(); await p.locator('.smf[data-mf="million"]').click(); await p.waitForTimeout(300);
  const ctxOk = await p.evaluate(() => SUITE.D.world.every(r => r.population >= 1e6) && SUITE_SEM.last().X.rows.length < SUITE_SEM.base().length);
  await p.locator('.smf[data-mf="million"]').click(); await p.waitForTimeout(200);
  await go('ds=co2-sources&viz=bar&look=desk');
  ok(since && ctxOk && await p.evaluate(() => SUITE.D['co2-sources'].every(r => r.region !== '') && SUITE_SEM.base().some(r => r.region === '')), 'SL16 predefined conditions switch on and off after sets and FIXED; context filters come before them; a data source filter is always on');
  // SL17: lists of values with search, wildcards and cascading
  await go('ds=world&viz=bar&look=desk');
  await p.evaluate(() => SUITE_ACTIONS.DO.lov({ field: 'country' })); await p.waitForTimeout(150);
  const allV = await p.locator('#pane-detail .sticks label').count();
  await p.fill('#pane-detail input.dinput', '*land'); await p.waitForTimeout(100);
  const shown = await p.evaluate(() => [...document.querySelectorAll('#pane-detail .sticks label')].filter(l => !l.hidden).map(l => l.querySelector('input').value));
  await p.locator('#pane-detail .dchip', { hasText: 'Tick only the matches' }).click(); await p.locator('#pane-detail .dchip', { hasText: 'Keep the ticked' }).click(); await p.waitForTimeout(250);
  const kept = await p.evaluate(() => SUITE_APP.st.filters.find(f => f[0] === 'in' && f[1] === 'country'));
  await p.evaluate(() => { SUITE_APP.st.filters = [['region', 'Europe']]; SUITE_ACTIONS.DO.lov({ field: 'country' }); }); await p.waitForTimeout(150);
  ok(allV > 150 && shown.length >= 3 && shown.every(v => /land$/.test(v)) && kept && kept[2].length === shown.length && await p.locator('#pane-detail .sticks label').count() < 60 && /cascades/.test(await p.locator('#pane-detail .dsub').innerText()), 'SL17 a list of values: every value, wildcard search, and it cascades from the other filters');
  // SL18: row-level security, previewed as a role, from rows
  await p.evaluate(() => { SUITE_APP.st.filters = []; SUITE_APP.paint(); }); await p.waitForTimeout(200);
  await p.locator('#view').click({ button: 'right', position: { x: 30, y: 30 } }); await p.waitForTimeout(150); await p.locator('.ctx .citem', { hasText: 'View as a role' }).click(); await p.waitForTimeout(150);
  await p.locator('#pane-detail .srole[data-role="europe"]').click(); await p.waitForTimeout(300);
  const eu = await p.evaluate(() => SUITE.D.world.length > 0 && SUITE.D.world.every(r => r.region === 'Europe')) && await p.locator('#filters .srolechip').count() === 1;
  await p.evaluate(() => SUITE_APP.pickDataset('gb-students')); await p.waitForTimeout(300);
  ok(eu && await p.evaluate(() => SUITE.D['gb-students'].length === SUITE_SEM.base('gb-students').length) && await p.evaluate(() => { SUITE_SEM.st.role = 'elementary'; SUITE_APP.paint(); return SUITE.D['gb-students'].every(r => r.level === 'Elementary' && r.internet_at_home === ''); }) && await p.locator('.chip[data-field="internet_at_home"] .sbadge.lock').count() === 1, 'SL18 view as a role: rows filtered and fields restricted, from rows/security.csv');
  await p.evaluate(() => SUITE_SEM.DO.viewasoff()); await p.waitForTimeout(200);
  // SL19: replace references everywhere
  await go('ds=world&viz=bar&look=desk&enc=x%3Dregion%3By%3Dlife_expectancy');
  await p.evaluate(() => { SUITE_SEM.put('calcs', [{ dataset: 'world', id: 'twice', label: 'Twice the life', kind: 'measure', expr: '[Life expectancy] * 2', agg: 'mean' }]); SUITE_APP.setMode('edit'); SUITE_APP.setTab('fields'); }); await p.waitForTimeout(250);
  await pick('.chip[data-field="life_expectancy"]', 'Replace'); await p.locator('#pane-detail .dview[data-field="babies_per_woman"]').click(); await p.waitForTimeout(300);
  ok(await p.evaluate(() => SUITE_SEM.model('calcs').find(c => c.id === 'twice').expr === '[Babies per woman] * 2' && SUITE_APP.st.enc.y === 'babies_per_woman' && SUITE_SEM.model('sets').find(s => s.id === 'long_lived').condition.includes('Babies')), 'SL19 replace references moves every formula, set and shelf to the other field');
  await p.evaluate(() => { localStorage.clear(); localStorage.setItem('suite.menuview', JSON.stringify('all')); SUITE_APP.setMode('use'); }); await go('ds=world&viz=bar&look=desk');
  // SL20: several tables in one workspace, blended on the relationship's keys
  ok(await p.evaluate(() => { const r = SUITE.D.world.find(x => x.country === 'Japan' && x.year === 2000), c = SUITE_SEM.base('co2-map').find(x => x.name === 'Japan' && x.year === 2000); return c && r.co2_pp === c.co2_per_capita; }) && await p.locator('.chip[data-field="co2_pp"] .mini').count() === 1, 'SL20 a field blended from a related table (RELATED) matches that table\'s own value, with its own little graph');
  await p.locator('#pane-fields details.srel').first().evaluate(d => d.open = true);
  await pick('#pane-fields .srelf[data-field="co2"]', 'Bring');
  ok(await p.evaluate(() => { const f = SUITE.fieldsOf('world').find(x => /RELATED\("co2-map", "co2"\)/.test(x.expr || '')); return f && Object.values(SUITE_APP.st.enc).includes(f.field) && document.querySelectorAll('#view .mk').length > 0; }), 'SL20 a related table\'s fields sit in the Fields pane and come across onto the view');
  // both looks, and reduced motion, for the new pieces
  await go('ds=world&viz=bar&look=arcade'); await p.evaluate(() => SUITE_ACTIONS.DO.newcalc({})); await p.waitForTimeout(150);
  ok(await p.locator('#pane-detail .scalc .sfx').count() === 1 && await p.locator('#pane-fields .sparam').count() === 3, 'the formula editor and parameter controls work in the Arcade look too');
  await p.evaluate(() => localStorage.clear());

  }
  {

  // ====== object selection and views (OS01-OS07, VW01-VW14) ======
  const W = BASE + '/suite.html';
  const settle = async (n = 200) => p.waitForTimeout(n);
  const go = async (q) => { await p.goto(W + q); await settle(450); };
  await p.evaluate(() => localStorage.clear());

  // OS01: one search box over fields, values, views, datasets and actions
  await go('?ds=world&viz=bar');
  await p.keyboard.press('Control+k'); await settle(100);
  ok(await p.evaluate(() => document.activeElement.id === 'sinput'), 'OS01 Ctrl+K puts the cursor in the search box');
  await p.keyboard.type('asia'); await settle(150);
  ok(await p.locator('#sres .sres[data-g="Values"]').count() >= 1 && /Asia/.test(await p.locator('#sres').innerText()), 'OS01 search finds a value (Asia) as you type');
  await p.fill('#sinput', 'life'); await settle(150);
  ok(await p.locator('#sres .sres[data-g="Fields"] .chip .mini').count() >= 1, 'OS01 search finds a field, drawn as its chip with its little graph');
  await p.fill('#sinput', 'percent'); await settle(150);
  ok(await p.locator('#sres .sres[data-g="Actions"]').count() >= 1, 'OS01 search also finds actions');
  await p.fill('#sinput', 'asia'); await settle(150);
  await p.locator('#sres .sres[data-g="Values"]').first().click(); await settle(200);
  ok(await p.locator('.ctx .citem[data-act="keep"]').count() === 1, 'OS01 a found value is an object: it opens the same ranked menu (Keep only)');
  await p.keyboard.press('Escape');

  // OS02 + OS05 + OS06: select fields with Ctrl/Shift, act on them together, Show Me, drag them all
  await go('?ds=world&viz=bar'); await p.evaluate(() => SUITE_APP.setTab('fields'));
  await p.locator('#pane-fields .chip:not(.srelf)[data-field="life_expectancy"]').click({ modifiers: ['Control'] });
  await p.locator('#pane-fields .chip:not(.srelf)[data-field="gdp_per_person"]').click({ modifiers: ['Control'] }); await settle(100);
  ok(await p.locator('#pane-fields .chip.fsel').count() === 2 && await p.locator('.fselbar .sact').count() >= 3, 'OS02 Ctrl-click selects several fields and offers the actions that fit them');
  await p.locator('#pane-fields .chip:not(.srelf)[data-field="population"]').click({ modifiers: ['Shift'] }); await settle(100);
  ok(await p.locator('#pane-fields .chip.fsel').count() >= 3, 'OS02 Shift-click extends the selection over a range');
  await p.locator('#pane-fields .chip.fsel').first().click({ button: 'right' }); await settle(150);
  ok(await p.locator('.ctx .citem', { hasText: 'selected as' }).count() === 1 && await p.locator('.ctx .citem', { hasText: 'Put all' }).count() === 1 && await p.locator('.ctx .cheads .chip').count() >= 2, 'OS02 a multi-selection of fields is an object: its menu lists the set actions and shows every member');
  await p.keyboard.press('Escape');
  await p.evaluate(() => SUITE_SELECT.clear());
  await p.locator('#pane-fields .chip:not(.srelf)[data-field="life_expectancy"]').click({ modifiers: ['Control'] });
  await p.locator('#pane-fields .chip:not(.srelf)[data-field="gdp_per_person"]').click({ modifiers: ['Control'] }); await settle(100);
  await p.click('#tabs button[data-t="views"]'); await settle(150);
  ok(await p.locator('.vcard.showme').count() >= 1 && await p.locator('.vcard.noshow').count() >= 1 && /Show Me/.test(await p.locator('#pane-views .hint').innerText()), 'OS05 Show Me: the Views tab lifts the views that fit every selected field and fades the rest');
  await p.evaluate(() => SUITE_ACTIONS.DO.showme(SUITE_SELECT.fieldCtx())); await settle(200);
  ok(await p.locator('.showme-grid .dview svg .mk').count() > 5, 'OS05 Show Me opens a pop-out with every fitting view drawn from the selected fields');
  await p.locator('.showme-grid .dview').first().click(); await settle(250);
  ok(await p.evaluate(() => { const v = Object.values(SUITE_APP.st.enc).join(','); return v.includes('life_expectancy') && v.includes('gdp_per_person'); }), 'OS05 picking one applies it with both fields placed');
  await p.evaluate(() => { SUITE_APP.setViz('scatter', {}, true); SUITE_SELECT.clear(); SUITE_APP.setTab('fields'); }); await settle(250);
  await p.locator('#pane-fields .chip:not(.srelf)[data-field="babies_per_woman"]').click({ modifiers: ['Control'] });
  await p.locator('#pane-fields .chip:not(.srelf)[data-field="child_deaths_per_1000"]').click({ modifiers: ['Control'] }); await settle(100);
  const before = await p.evaluate(() => JSON.stringify(SUITE_APP.st.enc));
  await drag(p, '#pane-fields .chip:not(.srelf)[data-field="babies_per_woman"]', '#view'); await settle(300);
  ok(await p.evaluate((b) => JSON.stringify(SUITE_APP.st.enc) !== b && SUITE_SELECT.fields().length === 0, before), 'OS06 dragging one of several selected fields onto the view places them all');

  // OS03: marks by Ctrl-click, rectangle, lasso; then Keep only / Leave out / Group / Details
  await go('?ds=world&viz=bar'); await settle(200);
  const bars = p.locator('#view rect.mk');
  await bars.nth(0).click({ modifiers: ['Control'], force: true }); await bars.nth(1).click({ modifiers: ['Control'], force: true }); await settle(100);
  ok(await p.locator('#view .mk.sel').count() === 2 && await p.locator('#seltools .sact').count() >= 3, 'OS03 Ctrl-click selects marks; the click bar offers the selection actions');
  await bars.nth(0).click({ button: 'right', force: true }); await settle(150);
  await p.locator('.ctx .cmore').click().catch(() => { }); await settle(100);
  const selItems = await p.locator('.ctx .citem').allTextContents();
  ok(selItems.some(t => /Keep only the 2 selected/.test(t)) && selItems.some(t => /Leave out the 2 selected/.test(t)) && selItems.some(t => /Group the 2 selected/.test(t)) && selItems.some(t => /Show details of the 2 selected/.test(t)), 'OS03 right-click on a selected mark opens the selection menu: Keep only / Leave out / Group / Show details');
  ok(selItems.some(t => /Why this number/.test(t)) && !selItems.some(t => /^Keep only [A-Z]/.test(t.trim())), 'OS03 the selection menu merges its primary member’s list and drops the single-mark versions the set replaces');
  await p.locator('.ctx .citem', { hasText: 'Keep only the 2' }).first().click(); await settle(250);
  ok(await p.evaluate(() => SUITE_APP.st.filters.some(f => f[0] === 'in' && f[2].length === 2)) && await p.locator('#view rect.mk').count() === 2, 'OS03 Keep only the selection filters every view to those marks');
  await p.evaluate(() => { SUITE_APP.st.filters = []; SUITE_APP.paint(); }); await settle(250);
  await p.evaluate(() => SUITE_SELECT.setMarks([...document.querySelectorAll('#view rect.mk')].slice(0, 2).map(n => n.__info), false)); await settle(100);
  await p.evaluate(() => SUITE_ACTIONS.DO.selleave(SUITE_SELECT.ctx())); await settle(250);
  ok(await p.evaluate(() => SUITE_APP.st.filters.some(f => f[0] === 'nin')) && await p.locator('#view rect.mk').count() === 2, 'OS03 Leave out drops the selected marks');
  await p.evaluate(() => { SUITE_APP.st.filters = []; SUITE_APP.paint(); }); await settle(250);
  await p.evaluate(() => SUITE_SELECT.setMarks([...document.querySelectorAll('#view rect.mk')].slice(0, 2).map(n => n.__info), false));
  await p.evaluate(() => SUITE_ACTIONS.DO.selgroup(SUITE_SELECT.ctx())); await settle(150);
  await p.locator('.dinput').fill('Pair'); await p.locator('.dchip', { hasText: 'Save' }).click(); await settle(250);
  ok(await p.evaluate(() => SUITE_APP.st.filters.some(f => f[0] === 'grp' && f[2] === 'Pair')) && /Pair/.test(await p.locator('#view').innerHTML()) && await p.locator('#view rect.mk').count() === 3, 'OS03 Group makes the selected marks one value in the view (a real transform)');
  await p.evaluate(() => { SUITE_APP.st.filters = []; SUITE_APP.paint(); }); await settle(250);
  await p.evaluate(() => SUITE_SELECT.setMarks([...document.querySelectorAll('#view rect.mk')].slice(0, 2).map(n => n.__info), false));
  await p.evaluate(() => SUITE_ACTIONS.DO.seldetails(SUITE_SELECT.ctx())); await settle(200);
  ok(await p.locator('#vdlg .dtable tr').count() > 5 && /rows/.test(await p.locator('#vdlg .dsub').innerText()), 'OS03 Show details lists the rows behind the selection in a table with the count');
  await p.keyboard.press('Escape'); await settle(100);
  await go('?ds=world&viz=scatter'); await settle(300);
  const sb = await p.locator('#view').boundingBox();
  await p.mouse.move(sb.x + sb.width * .1, sb.y + sb.height * .05); await p.mouse.down(); await p.mouse.move(sb.x + sb.width * .6, sb.y + sb.height * .5, { steps: 6 }); await p.mouse.up(); await settle(150);
  const nRect = await p.locator('#view .mk.sel').count();
  ok(nRect >= 2, 'OS03 dragging a rectangle on empty space selects the marks inside (' + nRect + ')');
  await p.evaluate(() => SUITE_SELECT.clear()); await p.locator('#seltools .stool').nth(1).click();
  const pts = [[.1, .1], [.7, .1], [.7, .7], [.1, .7]];
  await p.mouse.move(sb.x + sb.width * pts[0][0], sb.y + sb.height * pts[0][1]); await p.mouse.down();
  for (const q of pts.slice(1).concat([pts[0]])) await p.mouse.move(sb.x + sb.width * q[0], sb.y + sb.height * q[1], { steps: 4 });
  await p.mouse.up(); await settle(150);
  ok(await p.locator('#view .mk.sel').count() >= 2, 'OS03 the lasso tool selects the marks inside the loop');
  await p.keyboard.press('Escape'); await settle(100);
  ok(await p.locator('#view .mk.sel').count() === 0, 'OS03 Esc clears the selection');
  await p.locator('#seltools .stool').nth(0).click();

  // OS07: keyboard path
  await go('?ds=world&viz=bar'); await settle(200);
  await p.locator('#view rect.mk').nth(0).focus(); await p.keyboard.press('Space'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('Space'); await settle(100);
  ok(await p.locator('#view .mk.sel').count() === 2, 'OS07 Space selects the focused mark and arrows move to the next, with no mouse');
  await p.keyboard.press('Enter'); await settle(200);
  ok(await p.locator('.ctx .citem', { hasText: 'selected' }).count() >= 2, 'OS07 Enter opens the same menu for the focused mark (the selection’s)');
  await p.keyboard.press('Escape'); await p.evaluate(() => { document.activeElement.blur(); SUITE_SELECT.clear(); });
  await p.keyboard.press('?'); await settle(200);
  ok(await p.locator('#pane-detail .dtable tr').count() >= 10 && /Ctrl\+K/.test(await p.locator('#pane-detail').innerText()), 'OS07 ? lists every key, from rows/keys.csv');
  await p.evaluate(() => { SUITE_APP.push(); SUITE_APP.st.filters.push(['region', 'Asia']); SUITE_APP.paint(); }); await settle(200);
  await p.locator('#filters .fcard').first().focus(); await p.keyboard.press('Enter'); await settle(150);
  ok(await p.locator('.ctx .citem', { hasText: 'Take this filter off' }).count() === 1, 'OS07 a filter card takes focus and Enter opens its menu');
  await p.keyboard.press('Escape');

  // VW01: filter cards with graphs and the filter dialog (General, Condition, Top)
  await go('?ds=world&viz=bar'); await p.evaluate(() => SUITE_APP.setTab('fields'));
  await p.locator('.chip[data-field="region"]').click({ button: 'right' }); await settle(150);
  await p.locator('.ctx .cmore').click().catch(() => { });
  await p.locator('.ctx .citem', { hasText: 'filter dialog' }).click(); await settle(200);
  ok(await p.locator('#fdlg .dtab').count() === 3 && await p.locator('#fdlg .qlist input').count() >= 4, 'VW01 the filter dialog has General, Condition and Top tabs');
  await p.locator('#fdlg .qlist input').first().uncheck(); await settle(100);
  ok(/rows/.test(await p.locator('#fdlg .dprev').innerText()), 'VW01 the dialog shows how many rows are left as you choose');
  await p.locator('#fdlg .dtab', { hasText: 'Top' }).click(); await p.locator('#fdlg input[type=number]').fill('2'); await settle(100);
  await p.locator('#fdlg .dchip.on').click(); await settle(300);
  ok(await p.evaluate(() => SUITE_APP.st.filters.some(f => f[0] === 'topn' && f[2] === 2)) && await p.locator('#view rect.mk').count() === 2, 'VW01 the Top tab keeps the top 2 values by a measure');
  ok(await p.locator('#filters .fcard .vgraph rect.on').count() >= 1 && /Top 2/.test(await p.locator('#filters .fcard').first().innerText()), 'VW01 the filter card above the view carries a tiny graph of its values with the kept ones lit');
  await p.locator('#filters .fcard').first().click(); await settle(150);
  await p.locator('.ctx .citem', { hasText: 'Edit this filter' }).click(); await settle(200);
  await p.locator('#fdlg .dtab', { hasText: 'Condition' }).click(); await settle(100);
  await p.locator('#fdlg input[type=number]').fill('1000'); await p.locator('#fdlg select').nth(1).selectOption('>='); await settle(100);
  await p.locator('#fdlg .dchip.on').click(); await settle(300);
  ok(await p.evaluate(() => SUITE_APP.st.filters.some(f => f[0] === 'cond')), 'VW01 the Condition tab keeps values whose total passes a test');
  await p.locator('#filters .fcard .fx').first().click(); await settle(200);
  await p.evaluate(() => SUITE_ACTIONS.DO.fdialog({ field: 'region' })); await settle(150);
  await p.locator('#fdlg select').first().selectOption('out'); await p.locator('#fdlg .qlist input').first().check(); await p.locator('#fdlg .qlist input').nth(1).uncheck(); await p.locator('#fdlg .dchip.on').click(); await settle(300);
  ok(await p.evaluate(() => SUITE_APP.st.filters.some(f => f[0] === 'nin')), 'VW01 General can include or exclude the ticked values');
  await p.evaluate(() => { SUITE_APP.st.filters = []; SUITE_APP.paint(); });

  // VW02 + VW11: quick filters beside the view (list, range, date, wildcard, top N), each with a graph
  await go('?ds=world&viz=bar');
  await p.evaluate(() => { SUITE_FILTERS.addQuick('region', 'list'); SUITE_FILTERS.addQuick('life_expectancy', 'range'); SUITE_FILTERS.addQuick('year', 'date'); SUITE_FILTERS.addQuick('country', 'wild'); SUITE_FILTERS.addQuick('country', 'topn'); }); await settle(300);
  ok(await p.locator('#qfs .qcard').count() === 5 && await p.locator('#qfs .qcard .qgraph .vgraph').count() === 5 && await p.locator('#qfs .qcard .chip .mini').count() === 5, 'VW02 five quick filters stand beside the view, each with the field chip and a graph of its values');
  const sbx = await p.locator('#qfs').boundingBox(), vbx = await p.locator('#view').boundingBox();
  ok(sbx.x + sbx.width <= vbx.x + 2 && vbx.width > 500, 'VW02 they sit beside the view and it keeps the room (' + Math.round(vbx.width) + ' px)');
  const nAll = await p.locator('#view rect.mk').count();
  await p.locator('#qfs .q-list input[type=checkbox]').first().uncheck(); await settle(250);
  ok(await p.locator('#view rect.mk').count() === nAll - 1 && await p.locator('#qfs .q-list .vgraph rect.off').count() >= 1, 'VW02 unticking a value in the list filters the view and dims it in the graph');
  await p.locator('#qfs .q-list button', { hasText: 'All' }).click(); await settle(250);
  await p.fill('#qfs .q-wild input', 'Chi*'); await p.keyboard.press('Enter'); await settle(300);
  ok(await p.evaluate(() => SUITE_APP.st.filters.some(f => f[0] === 'wild' && f[2] === 'Chi*')), 'VW02 a wildcard quick filter (Chi*) sets a wildcard filter');
  await p.fill('#qfs .q-wild input', ''); await p.keyboard.press('Enter'); await settle(200);
  await p.evaluate(() => SUITE_APP.setViz('line', {}, true)); await settle(300);
  await p.locator('#qfs .q-range input[type=range]').first().evaluate(i => { i.value = (+i.min + +i.max) / 2; i.dispatchEvent(new Event('input', { bubbles: true })); i.dispatchEvent(new Event('change', { bubbles: true })); }); await settle(300);
  ok(await p.evaluate(() => SUITE_APP.st.filters.some(f => f[0] === 'range' && f[1] === 'life_expectancy')), 'VW02 the range slider sets a range filter');
  await p.locator('#qfs .q-date select').first().selectOption({ index: 5 }); await settle(300);
  ok(await p.evaluate(() => SUITE_APP.st.filters.some(f => f[0] === 'range' && f[1] === 'year')), 'VW02 the date range sets a range on the time field');
  await p.locator('#qfs .q-topn input[type=number]').fill('3'); await p.locator('#qfs .q-topn input[type=number]').press('Tab'); await settle(300);
  ok(await p.evaluate(() => SUITE_APP.st.filters.some(f => f[0] === 'topn' && f[2] === 3)), 'VW11 Top N as a quick filter keeps the 3 biggest (' + await p.locator('#view path.mk').count() + ' lines)');
  await p.evaluate(() => { SUITE_APP.st.ext.qf = []; SUITE_APP.st.filters = []; SUITE_APP.paint(); }); await settle(250);
  ok(await p.locator('#qfs').isHidden(), 'VW02 with no quick filters the view takes the whole width again');

  // VW04: table calculations change the values the view draws
  await go('?ds=world&viz=bar'); const plain = await p.evaluate(() => SUITE_ACTIONS.marks().map(n => n.__info.v));
  await p.locator('#view').click({ button: 'right', position: { x: 12, y: 12 } }); await settle(150);
  await p.locator('.ctx .cmore').click().catch(() => { }); await p.locator('.ctx .citem', { hasText: 'percent of the total' }).first().click(); await settle(300);
  const pct = await p.evaluate(() => SUITE_ACTIONS.marks().map(n => n.__info.v));
  ok(Math.abs(pct.reduce((a, b) => a + b, 0) - 100) < 1e-6 && /%/.test(await p.locator('#view').innerHTML()) && pct[0] !== plain[0], 'VW04 percent of total rewrites the marks (they add to 100) and the axis says so');
  const calcs = {};
  for (const c of ['running', 'rank', 'diff', 'mavg']) { await p.evaluate((c) => { SUITE_ACTIONS.DO.calcset({ bid: 'tc_' + c }); }, c); await settle(250); calcs[c] = await p.evaluate(() => SUITE_ACTIONS.marks().map(n => n.__info.v)); }
  ok(Math.abs(Math.max(...calcs.running) - plain.reduce((a, b) => a + b, 0)) < 1e-3 && Math.min(...calcs.rank) === 1 && calcs.mavg.length === plain.length, 'VW04 running total ends at the sum, rank starts at 1, moving average keeps every mark');
  await p.evaluate(() => SUITE_ACTIONS.DO.calcset({ bid: 'tc_diff' })); await settle(250);
  ok(await p.evaluate(() => SUITE_ACTIONS.marks().some(n => n.__info.v === 0)), 'VW04 difference puts 0 on the first mark');
  await p.evaluate(() => SUITE_ACTIONS.DO.calcoff()); await settle(250);
  ok(JSON.stringify(await p.evaluate(() => SUITE_ACTIONS.marks().map(n => n.__info.v))) === JSON.stringify(plain), 'VW04 taking the calculation off restores the plain values');
  await p.evaluate(() => { SUITE_APP.setViz('line', {}, true); SUITE_ACTIONS.DO.calcset({ bid: 'tc_pct' }); }); await settle(300);
  ok(/%/.test(await p.locator('#view .ax').first().innerHTML()), 'VW04 the calculation runs on lines too');
  await p.evaluate(() => SUITE_ACTIONS.DO.calcoff());

  // VW07 + VW08: formats, axis range, colour legend and tooltip text, authored in Edit mode
  await go('?ds=world&viz=bar&mode=edit'); await p.evaluate(() => { SUITE_APP.setTab('format'); SUITE_APP.openPanel(); }); await settle(250);
  ok(await p.locator('#pane-format select').first().isEnabled() && await p.locator('#pane-format .fsec').count() === 4, 'VW07 the Format tab has numbers, axis range, colour legend and tooltip, enabled in Edit mode');
  await p.locator('#pane-format select').first().selectOption('usd'); await settle(300);
  ok(/\$/.test(await p.locator('#view .ax').first().innerHTML()), 'VW07 a currency number format reaches the axis');
  await p.locator('#pane-format input[aria-label="Axis highest"]').fill('100'); await p.locator('#pane-format input[aria-label="Axis highest"]').press('Tab'); await settle(300);
  ok(await p.evaluate(() => SUITE_APP.st.ext.axes.bar.max === 100), 'VW07 the axis range is set from the Format tab');
  const h1 = await p.evaluate(() => +document.querySelector('#view rect.mk').getAttribute('height'));
  await p.locator('#pane-format input[aria-label="Axis highest"]').fill('200'); await p.locator('#pane-format input[aria-label="Axis highest"]').press('Tab'); await settle(300);
  ok(await p.evaluate(() => +document.querySelector('#view rect.mk').getAttribute('height')) < h1, 'VW07 widening the axis range shrinks the bars');
  await p.evaluate(() => SUITE_APP.setViz('line', {}, true)); await settle(300); await p.evaluate(() => SUITE_APP.setTab('format'));
  await p.locator('#pane-format select').nth(1).selectOption('warm'); await settle(300);
  const warm = await p.evaluate(() => document.querySelector('#view path.mk').getAttribute('stroke'));
  ok(/^#7f0000/i.test(warm), 'VW07 a colour scheme recolours the view');
  await p.locator('#pane-format .legedit input').first().evaluate(i => { i.value = '#112233'; i.dispatchEvent(new Event('change', { bubbles: true })); }); await settle(300);
  ok(await p.evaluate(() => document.querySelector('#view path.mk').getAttribute('stroke')) === '#112233', 'VW07 the colour legend edits one value’s colour');
  await p.evaluate(() => SUITE_APP.setViz('bar', {}, true)); await settle(250); await p.evaluate(() => SUITE_APP.setTab('format'));
  await p.locator('#pane-format textarea').fill('<name>: <value> · rank <rank> · <Region>'); await p.locator('#pane-format textarea').press('Tab'); await settle(300);
  await p.evaluate(() => SUITE_APP.setMode('use')); await settle(250);
  await p.locator('#view rect.mk').first().hover({ force: true }); await settle(200);
  ok(/rank 1/.test(await p.locator('#tip').innerText()) && !/<value>/.test(await p.locator('#tip').innerText()), 'VW08 the tooltip says what the person wrote, with the fields filled in');
  await p.evaluate(() => { SUITE_APP.setMode('edit'); }); await settle(200);
  await p.evaluate(() => SUITE_ACTIONS.DO.fmtreset()); await settle(200);
  await go('?ds=world&viz=bar'); await p.evaluate(() => SUITE_APP.setTab('format')); await settle(150);
  ok(await p.locator('#pane-format select').first().isDisabled(), 'VW07 in Use mode the Format tab only reads: formatting is authored in Edit');

  // VW12 + combined chart: crosstab with subtotals, grand totals and sections; dual axis
  await go('?ds=world&viz=crosstab&enc=rows=region,income_band;y=life_expectancy;cols=decade'); await settle(250);
  ok(await p.locator('#view .v-crosstab rect.mk').count() > 10, 'VW12 a crosstab draws a cell for every row and column');
  await p.evaluate(() => { SUITE_ACTIONS.DO.xtsub(); SUITE_ACTIONS.DO.xtgrand(); }); await settle(250);
  const xt = await p.locator('#view').textContent();
  ok(/Subtotal/.test(xt) && /Grand total/.test(xt), 'VW12 subtotals and a grand total are rows of the crosstab');
  await p.evaluate(() => SUITE_ACTIONS.DO.xtsec()); await settle(250);
  ok(await p.locator('#view .xtsec').count() >= 2 && await p.locator('#view .xtbreak').count() >= 1, 'VW12 sections break the crosstab by its first field, with a break line between them');
  const gt = await p.evaluate(() => { const g = [...document.querySelectorAll('#view .mk')].filter(n => n.__info.xt === 'grand'); return [g.length, g.length ? g[g.length - 1].__info.v : 0]; });
  ok(gt[0] >= 1 && gt[1] > 0, 'VW12 the grand total is a mark with its own number');
  await go('?ds=world&viz=combo'); await settle(250);
  ok(await p.locator('#view rect.mk').count() > 2 && await p.locator('#view circle.mk').count() > 2 && await p.locator('#view .axr2').count() >= 3, 'VW12 a combined chart draws bars on one axis and a line on a second axis at the right');
  await p.evaluate(() => SUITE_ACTIONS.DO.dualsync()); await settle(250);
  ok(await p.evaluate(() => SUITE_APP.st.ext.dual.sync === true), 'VW12 the two axes can be synchronised');

  // VW13: undo, redo, URL, last state, named saves
  await go('?ds=world&viz=bar');
  await p.evaluate(() => { SUITE_APP.push(); SUITE_APP.st.filters.push(['in', 'region', ['Asia', 'Europe']]); SUITE_APP.paint(); }); await settle(250);
  ok(await p.locator('#view rect.mk').count() === 2, 'VW13 a filter reduces the view');
  await p.keyboard.press('Control+z'); await settle(200);
  ok(await p.locator('#view rect.mk').count() === 4, 'VW13 Ctrl+Z undoes it');
  await p.keyboard.press('Control+y'); await settle(200);
  ok(await p.locator('#view rect.mk').count() === 2, 'VW13 Ctrl+Y redoes it');
  const href = await p.evaluate(() => location.href);
  ok(/[?&]s=/.test(href), 'VW13 the address now holds the filters and settings (?s=)');
  await p.goto(href); await settle(450);
  ok(await p.locator('#view rect.mk').count() === 2 && await p.evaluate(() => SUITE_APP.st.filters.length === 1), 'VW13 opening that address restores the same view');
  await p.goto(W); await settle(450);
  ok(await p.evaluate(() => SUITE_APP.st.filters.length === 1 && SUITE_APP.st.ds === 'world'), 'VW13 opening the tool with no address returns to where you left off in this browser');
  await p.evaluate(() => SUITE_ACTIONS.DO.savedlg()); await settle(150); await p.locator('.dinput').fill('Two regions'); await p.locator('.dchip', { hasText: 'Save' }).click(); await settle(150);
  await p.evaluate(() => { SUITE_APP.st.filters = []; SUITE_APP.paint(); }); await settle(200);
  await p.evaluate(() => SUITE_ACTIONS.DO.opendlg()); await settle(150); await p.locator('.saved .dchip', { hasText: 'Open' }).first().click(); await settle(300);
  ok(await p.locator('#view rect.mk').count() === 2, 'VW13 a named view is saved and opened again from File');
  ok(await p.locator('#menubar .mgroup', { hasText: 'File' }).count() === 1, 'VW13 the File menu holds save, open and share');

  // VW14: export CSV, SVG, PNG, PDF; view underlying rows
  await go('?ds=world&viz=bar');
  const pngOk = await p.evaluate(async () => { const b = await SUITE_VIEWS.pngBlob(); return [b.type, b.size]; });
  ok(pngOk[0] === 'image/png' && pngOk[1] > 3000, 'VW14 PNG export draws the view to a picture (' + pngOk[1] + ' bytes)');
  const svgT = await p.evaluate(() => SUITE_VIEWS.svgText());
  ok(/fill:/.test(svgT) && /<rect/.test(svgT) && !/class=/.test(svgT), 'VW14 SVG export carries its styles inline, so it looks right anywhere');
  const [dl] = await Promise.all([p.waitForEvent('download'), p.evaluate(() => SUITE_ACTIONS.DO.csvmarks())]);
  ok(/numbers\.csv$/.test(dl.suggestedFilename()), 'VW14 the numbers as shown download as CSV');
  await p.evaluate(() => { window.__printed = 0; window.print = () => { window.__printed++; }; SUITE_ACTIONS.DO.pdf(); }); await settle(400);
  ok(await p.evaluate(() => window.__printed === 1), 'VW14 PDF opens the browser’s print');
  await p.emulateMedia({ media: 'print' }); await settle(100);
  ok(await p.evaluate(() => getComputedStyle(document.getElementById('panel')).display === 'none' && getComputedStyle(document.getElementById('shelves')).display === 'none' && getComputedStyle(document.getElementById('view')).display !== 'none'), 'VW14 the print sheet hides the panel, menu and shelves and keeps the view');
  await p.emulateMedia({ media: 'screen' });
  await p.evaluate(() => SUITE_ACTIONS.DO.viewdata()); await settle(200);
  ok(await p.locator('#vdlg .dtable tr').count() > 20 && /Download all/.test(await p.locator('#vdlg .dfoot').innerText()), 'VW09 view underlying rows: every row behind the view, sortable, with a download');
  await p.locator('#vdlg .dtable th').nth(1).click(); await settle(100); await p.keyboard.press('Escape');

  // OS04: the query panel
  await go('?ds=world&viz=bar'); await p.click('#tabs button[data-t="query"]'); await settle(200);
  await p.evaluate(() => SUITE_APP.setTab('fields')); await settle(100);
  { const a = await p.locator('#pane-fields .chip:not(.srelf)[data-field="region"]').boundingBox(); await p.mouse.move(a.x + 30, a.y + 10); await p.mouse.down(); await p.mouse.move(a.x + 50, a.y + 20, { steps: 3 }); const q = await p.locator('#qdock').boundingBox(); await p.mouse.move(q.x + q.width / 2, q.y + q.height / 2, { steps: 8 }); await p.mouse.up(); await settle(150); } await p.click('#tabs button[data-t="query"]'); await settle(200);
  ok(await p.locator('#pane-query .qzone .qobj').count() === 1, 'OS04 dragging a field onto Result objects adds it to the query');
  await p.evaluate(() => SUITE_VIEWS.queryAdd(['population', 'life_expectancy'])); await settle(250);
  ok(await p.locator('#pane-query .qzone .qobj .chip .mini').count() === 3, 'OS04 result objects are chips with their little graphs');
  await p.locator('#pane-query select[aria-label="Add a query filter"]').selectOption('region'); await settle(200);
  await p.locator('#fdlg .qlist input').first().uncheck(); await p.locator('#fdlg .dchip.on').click(); await settle(250);
  ok(await p.locator('#pane-query .fcard .vgraph').count() === 1 && await p.evaluate(() => SUITE_APP.st.filters.length === 0), 'OS04 a query filter is a card with a graph, kept apart until the query runs');
  const cnt = (await p.locator('#pane-query .qcounts b').allTextContents()).map(t => parseInt(t.replace(/,/g, '')));
  ok(cnt.length === 3 && cnt[0] > cnt[1] && cnt[2] > 0, 'OS04 row counts: universe, after query filters, result rows (' + cnt.join(' / ') + ')');
  await p.locator('#pane-query select[aria-label="Add to the scope"]').selectOption({ index: 1 }); await settle(200);
  ok(await p.locator('#pane-query .scopechip').count() === 1, 'OS04 scope of analysis holds dimensions kept ready for drilling');
  await p.locator('#pane-query .qobj').first().click({ button: 'right' }); await settle(150);
  ok(await p.locator('.ctx .citem', { hasText: 'scope of analysis' }).count() === 1, 'OS04 a query object is an object with its own menu');
  await p.keyboard.press('Escape');
  await p.locator('.qrunb').click(); await settle(400);
  ok(await p.evaluate(() => SUITE_APP.st.viz === 'combo' && SUITE_APP.st.filters.some(f => f[0] === 'nin' || f[0] === 'in') && /Query run/.test(document.getElementById('toast').textContent)), 'OS04 Run fills the view (two measures: a combined chart) and applies the query filters');
  await p.evaluate(() => { SUITE_ACTIONS.DO.qdrop({ field: 'population' }); SUITE_ACTIONS.DO.qadd({ field: 'decade' }); SUITE_ACTIONS.DO.qrun({}); }); await settle(400);
  ok(await p.evaluate(() => SUITE_APP.st.viz === 'crosstab' && SUITE_APP.st.ext.xt.grand === 1) && /Grand total/.test(await p.locator('#view').textContent()), 'OS04 with one measure Run gives a crosstab with grand totals');

  // VW09: dashboards with actions between sheets
  await go('?ds=world&viz=bar');
  await p.evaluate(() => { SUITE_ACTIONS.DO.dashstart(); SUITE_ACTIONS.DO.dashnew(); SUITE_APP.setViz('table', {}, true); }); await settle(400);
  ok(await p.locator('#tiles.dash .tile').count() === 1 && await p.locator('#dashbar').count() === 1, 'VW09 a dashboard shows two sheets side by side with the active one editable');
  await p.locator('.tile .mk').first().click({ force: true }); await settle(300);
  ok(await p.evaluate(() => SUITE_APP.st.ext.dash.sel && SUITE_APP.st.ext.dash.sel.vals.length === 1) && await p.locator('#view .mk').count() === 1, 'VW09 clicking a mark on one sheet filters the other sheet');
  await p.evaluate(() => SUITE_ACTIONS.DO.dashact({ bid: 'dashact_hl' })); await settle(300);
  ok(await p.locator('#tiles .mk.dashlit').count() >= 1 && await p.locator('#view .mk').count() > 1, 'VW09 the highlight action lights the match and keeps the rest');
  await p.locator('.tile .mk').first().click({ button: 'right', force: true }); await settle(150);
  ok(await p.locator('.ctx .citem[data-act="keep"]').count() === 1, 'VW09 right-click on any sheet gives the same universal menu');
  await p.keyboard.press('Escape');
  await p.evaluate(() => SUITE_ACTIONS.DO.dashclose()); await settle(300);
  ok(await p.locator('.tile').count() === 0, 'VW09 closing the dashboard goes back to one view');

  // both looks and reduced motion keep working
  await go('?ds=world&viz=bar'); await p.evaluate(() => SUITE_APP.setLook('arcade')); await settle(300);
  await p.evaluate(() => { SUITE_FILTERS.addQuick('region', 'list'); }); await settle(300);
  await p.locator('#view rect.mk').nth(0).click({ modifiers: ['Control'], force: true }); await p.locator('#view rect.mk').nth(1).click({ modifiers: ['Control'], force: true });
  await p.locator('#view rect.mk').nth(0).click({ button: 'right', force: true }); await settle(450);
  ok(await p.locator('.ctx.radial').count() === 1 && await p.locator('#qfs .qcard').count() === 1 && await p.locator('#view .mk.sel').count() === 2, 'Arcade: the selection opens the radial ring; quick filters and selection draw too');
  await p.keyboard.press('Escape'); await p.evaluate(() => { SUITE_APP.setLook('desk'); SUITE_SELECT.clear(); });
  ok(errs.length === 0, 'no page errors in the object-selection and views checks' + (errs.length ? ': ' + errs.join(' | ') : ''));
  errs.length = 0;

  }
  // gallery: outside the tool, paired looks, every view
  await p.goto(BASE + '/gallery.html'); await p.waitForTimeout(500);
  ok(await p.locator('.pair').count() >= 10, 'gallery shows each demo in two looks');
  ok(await p.locator('.every a').count() >= 30, 'gallery lists every dataset x view');
  ok(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.join(' | ') : ''));
  { // BEAST GUI test 12-16: dropping a level onto the tree's levels shelf must not wipe the other levels
    await p.goto(BASE + '/suite.html?ds=mammal-tree&viz=treemap'); await p.waitForTimeout(400);
    await p.evaluate(() => { SUITE_APP.openPanel(); SUITE_APP.setTab('fields'); }); await p.waitForTimeout(150);
    const a = await p.locator('#pane-fields .chip:not(.srelf)[data-field="order"]').first().boundingBox(), c = await p.locator('.shelf[data-slot="levels"]').boundingBox();
    await p.mouse.move(a.x + 10, a.y + 8); await p.mouse.down(); await p.mouse.move(a.x + 40, a.y + 30, { steps: 5 }); await p.mouse.move(c.x + c.width / 2, c.y + c.height / 2, { steps: 8 }); await p.mouse.up(); await p.waitForTimeout(300);
    ok((await p.evaluate(() => SUITE_APP.st.enc.levels)).split(',').length === 4, 'a level dropped on the levels shelf joins the list instead of replacing it');
  }
  await b.close(); console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails);
})();
