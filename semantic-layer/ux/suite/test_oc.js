// One-click round (BEAST live click counts vs Tableau Desktop and Power BI Desktop): OC-01 to OC-04, each counted in physical clicks.
// Called from test_suite.js; also runs alone: node test_oc.js
module.exports = async function (p, ok, go, settle, errs) {
  // physical presses on the page: a double-click is one action (two presses), a drag is one action (one press); everything else is counted here
  const downs = () => p.evaluate(() => window.__downs);
  const arm = async () => { await p.evaluate(() => { if (!window.__downs && window.__downs !== 0) { window.__downs = 0; document.addEventListener('mousedown', () => { window.__downs++; }, true); } window.__downs = 0; }); };
  await go('?ds=world&viz=bar'); const rows = await p.evaluate(() => ['renameinline', 'chipfilter', 'shelffilter', 'axisdbl', 'dsswitch'].map(id => !!SUITE.R.behaviors.some(b => b.id === id) && !!SUITE_ACTIONS.DO[SUITE.R.behaviors.filter(b => b.id === id)[0].do]));
  ok(rows.every(Boolean), 'OC-00 each of the five one-click actions is a behaviors.csv row with a handler ' + JSON.stringify(rows));

  // ---- OC-01: rename a field with one double-click on its name (Power BI: double-click)
  await go('?ds=world&viz=bar'); await arm();
  const f1 = 'population', nm = '.chip[data-field="' + f1 + '"] .nm';
  await p.locator(nm).first().dblclick(); await settle(300);
  ok(await p.evaluate(() => !!document.querySelector('#pane-fields .chip input.nmedit') && SUITE_APP.st.mode === 'edit'), 'OC-01a one double-click on the chip name turns it into a box, in a temporary Edit (1 double-click)');
  await p.keyboard.type('People'); await p.keyboard.press('Enter'); await settle(300);
  ok(await p.evaluate(f => document.querySelector('#pane-fields .chip[data-field="' + f + '"] .nm').textContent === 'People' && SUITE_APP.st.mode === 'use', f1), 'OC-01b Enter keeps the name on the chip and returns to Use');
  ok(await p.evaluate(f => SUITE_FIELDS.label(SUITE.fieldOf('world', f)) === 'People', f1), 'OC-01c the new name is the field label everywhere (shelf, tooltip, menus)');
  await p.locator(nm).first().dblclick(); await settle(250); await p.keyboard.type('Zzz'); await p.keyboard.press('Escape'); await settle(300);
  ok(await p.evaluate(f => document.querySelector('#pane-fields .chip[data-field="' + f + '"] .nm').textContent === 'People' && SUITE_APP.st.mode === 'use', f1), 'OC-01d Escape keeps the old name and returns to Use');
  await p.locator(nm).first().dblclick(); await settle(250); await p.keyboard.type('Heads'); await p.locator('#view').first().click({ position: { x: 5, y: 5 }, force: true }); await settle(350);
  ok(await p.evaluate(f => document.querySelector('#pane-fields .chip[data-field="' + f + '"] .nm').textContent === 'Heads' && SUITE_APP.st.mode === 'use', f1), 'OC-01e leaving the box keeps the name and returns to Use');
  await go('?ds=world&viz=bar');
  const before = await p.evaluate(() => JSON.stringify(SUITE_APP.st.enc));
  await p.locator('.chip[data-field="life_expectancy"] .glyph').first().dblclick(); await settle(450);
  ok(await p.evaluate(b => JSON.stringify(SUITE_APP.st.enc) !== b && !document.querySelector('input.nmedit'), before), 'OC-01f a double-click elsewhere on the chip still puts the field on its best shelf');
  await go('?ds=world&viz=bar'); await p.locator('.chip[data-field="population"]').first().focus(); await p.keyboard.press('F2'); await settle(300);
  ok(await p.evaluate(() => !!document.querySelector('#pane-fields .chip input.nmedit')), 'OC-01g F2 on a focused chip renames it in place (1 key)'); await p.keyboard.press('Escape'); await settle(300);

  // ---- OC-02: start a filter in one drag, or one click on the chip's filter icon (Tableau: one drag; Power BI: one click)
  await go('?ds=world&viz=bar'); await arm();
  ok(await p.locator('.shelf.filters[data-slot="filters"]').count() === 1, 'OC-02a every view has a Filters shelf');
  await p.locator('.chip[data-field="life_expectancy"] .chipfilt').first().click(); await settle(300);
  ok(await p.evaluate(() => !!document.querySelector('#fdlg') && /Filter/.test(document.querySelector('#fdlg').textContent)) && await downs() === 1, 'OC-02b one click on the chip filter icon opens the filter dialog (' + await downs() + ' click)');
  await p.keyboard.press('Escape'); await p.evaluate(() => { const d = document.querySelector('#fdlg'); if (d) d.remove(); }); await settle(150);
  await go('?ds=world&viz=bar'); await arm();
  const enc0 = await p.evaluate(() => JSON.stringify(SUITE_APP.st.enc));
  { const a = await p.locator('.chip[data-field="continent"], .chip[data-field="region"]').first().boundingBox(), b = await p.locator('.shelf.filters').boundingBox();
    await p.mouse.move(a.x + 30, a.y + a.height / 2); await p.mouse.down(); await p.mouse.move(a.x + 50, a.y + a.height / 2 + 6, { steps: 3 }); await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 8 }); await p.mouse.up(); await settle(300); }
  ok(await p.evaluate(() => !!document.querySelector('#fdlg')) && await downs() === 1, 'OC-02c one drag of a field onto the Filters shelf opens its filter dialog (' + await downs() + ' press, released over the shelf)');
  ok(await p.evaluate(e => JSON.stringify(SUITE_APP.st.enc) === e, enc0), 'OC-02d the drop filters, it does not move the field into the view');
  await p.evaluate(() => { const d = document.querySelector('#fdlg'); if (d) d.remove(); });

  // ---- OC-03: double-click the axis opens the format card for it (Tableau: double-click)
  await go('?ds=school&viz=line&look=desk'); await arm();
  await p.locator('#view g.ax text').first().dblclick(); await settle(450);
  ok(await p.evaluate(() => SUITE_APP.st.tab === 'format' && document.activeElement && document.activeElement.getAttribute('aria-label') === 'Axis lowest' && !document.activeElement.disabled), 'OC-03a one double-click on the axis opens Format at the axis range with the lowest box focused (1 double-click)');
  ok(await p.evaluate(() => !!document.querySelector('#pane-format select[aria-label="Number format"]:not([disabled])')), 'OC-03b the same card holds the number format');
  await p.keyboard.type('2'); await p.keyboard.press('Tab'); await settle(400);
  ok(await p.evaluate(() => { const a = (SUITE_APP.st.ext.axes || {}).line; return !!a && a.min === 2; }), 'OC-03c typing a lowest value sets the axis range');
  await settle(300);
  ok(await p.evaluate(() => SUITE_APP.st.mode === 'use'), 'OC-03d the temporary Edit ends and the person is back in Use');

  // ---- OC-04: switch the data source in one physical click (Tableau, Power BI: one pick)
  await go('?ds=world&viz=bar'); await arm(); await p.evaluate(() => { document.body.classList.add('menu-on'); });
  const bt = p.locator('#dsbtn'); await bt.hover(); await settle(200);
  ok(await p.evaluate(() => !!document.querySelector('#dslist') && document.querySelectorAll('#dslist .dsitem').length >= 6) && await downs() === 0, 'OC-04a hovering the dataset name opens a list of every dataset (0 clicks so far)');
  await p.locator('#dslist .dsitem[data-ds="school"]').click(); await settle(500);
  ok(await p.evaluate(() => SUITE_APP.st.ds === 'school' && !document.querySelector('#dslist') && !document.querySelector('#chooser:not([hidden])')) && await downs() === 1, 'OC-04b one click on a name switches the dataset: ' + await downs() + ' physical click from hover to switched');
  await go('?ds=world&viz=bar'); await arm(); await p.evaluate(() => { document.body.classList.add('menu-on'); });
  { const a = await p.locator('#dsbtn').boundingBox(); await p.mouse.move(a.x + a.width / 2, a.y + a.height / 2); await p.mouse.down(); await settle(150);
    const it = await p.locator('#dslist .dsitem[data-ds="energy"]').boundingBox(); await p.mouse.move(it.x + it.width / 2, it.y + it.height / 2, { steps: 6 }); await p.mouse.up(); await settle(500); }
  ok(await p.evaluate(() => SUITE_APP.st.ds === 'energy') && await downs() === 1, 'OC-04c press the name, slide to a dataset, let go: switched with ' + await downs() + ' press');
  await go('?ds=world&viz=bar'); await p.evaluate(() => { document.body.classList.add('menu-on'); }); await p.locator('#dsbtn').hover(); await settle(150); await p.keyboard.press('Escape'); await p.mouse.move(700, 600); await settle(500);
  ok(await p.evaluate(() => !document.querySelector('#dslist')), 'OC-04d the list goes away when the pointer leaves');
  ok(await p.evaluate(() => { const s = document.getElementById('dssel'); return !!s && s.options.length >= 6; }), 'OC-04e the native list stays in the page for assistive tech and the earlier R3-03 checks');
  ok(errs.length === 0, 'OC-05 no page errors: ' + errs.slice(0, 2).join(' | '));
};

if (require.main === module) (async () => {
  const { chromium } = require('playwright'), path = require('path'); let fails = 0;
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
  const b = await chromium.launch(), ctx = await b.newContext({ viewport: { width: 1440, height: 900 } }), p = await ctx.newPage(), errs = []; p.on('pageerror', e => errs.push(e.message));
  const SU = 'file://' + path.resolve(__dirname) + '/suite.html', settle = async (n = 200) => p.waitForTimeout(n);
  await module.exports(p, ok, async (q) => { await p.goto(SU + q); await settle(450); await p.evaluate(() => document.body.classList.remove('menu-on')); await p.mouse.move(700, 600); }, settle, errs);
  await b.close(); console.log(fails ? fails + ' FAILED' : 'ALL PASS'); process.exit(fails);
})();
