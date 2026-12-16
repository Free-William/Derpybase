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

  // gallery: outside the tool, paired looks, every view
  await p.goto(BASE + '/gallery.html'); await p.waitForTimeout(500);
  ok(await p.locator('.pair').count() >= 10, 'gallery shows each demo in two looks');
  ok(await p.locator('.every a').count() >= 30, 'gallery lists every dataset x view');
  ok(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.join(' | ') : ''));
  await b.close(); console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails);
})();
