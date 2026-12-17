// Judged round (three judges from other model families scored eb0c88f against testing/usability/suite_parity.csv in real
// browsers). One check per finding, named JD-<parity id>-<n>; each would have failed on eb0c88f.
// Called from test_suite.js; also runs alone: node test_jd.js
module.exports = async function (p, ok, go, settle, errs) {
  const drag = async (from, to) => {
    await p.locator(from).first().scrollIntoViewIfNeeded(); const a = await p.locator(from).first().boundingBox(), b = await p.locator(to).first().boundingBox();
    await p.mouse.move(a.x + a.width / 2, a.y + a.height / 2); await p.mouse.down(); await p.mouse.move(a.x + a.width / 2 + 20, a.y + a.height / 2 + 5, { steps: 3 });
    await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 8 }); await p.mouse.up(); await settle(300);
  };
  const onView = fs => p.evaluate(fs => { const e = SUITE_APP.last().enc; return fs.filter(f => Object.values(e).some(v => String(v).split(',').includes(f))); }, fs);
  const pick = async fs => { for (const f of fs) { await p.locator(`.chip[data-field="${f}"]`).first().scrollIntoViewIfNeeded(); await p.locator(`.chip[data-field="${f}"]`).first().click({ modifiers: ['Control'] }); } };

  // ---- OS06: several selected fields dragged at once all land, or the message says which did not
  await go('?ds=world&viz=scatter'); await pick(['babies_per_woman', 'child_deaths_per_1000']); await drag('.chip[data-field="child_deaths_per_1000"]', '#view');
  ok((await onView(['babies_per_woman', 'child_deaths_per_1000'])).length === 2 && /2 of 2/.test(await p.locator('#toast').textContent()), 'JD-OS06-1 two measures dragged onto a scatter: both are on the view and the message counts the finished view (one used to replace the other)');
  await go('?ds=world&viz=scatter'); await pick(['babies_per_woman', 'child_deaths_per_1000']); await drag('.chip[data-field="child_deaths_per_1000"]', '.shelf[data-slot="y"]');
  ok(await p.evaluate(() => SUITE_APP.last().enc.y === 'child_deaths_per_1000') && (await onView(['babies_per_woman'])).length === 1, 'JD-OS06-2 dropped on a shelf: the dragged field takes that shelf and the other still lands');
  await go('?ds=world&viz=bar'); await pick(['country', 'gdp_per_person', 'life_expectancy']); await drag('.chip[data-field="life_expectancy"]', '#view');
  ok((await onView(['country', 'gdp_per_person', 'life_expectancy'])).length === 3, 'JD-OS06-3 three fields onto a one-measure bar: the suite switches to a view that takes all three (' + await p.evaluate(() => SUITE_APP.st.viz) + ')');
  await go('?ds=world&viz=bar');
  const r4 = await p.evaluate(() => { const fs = SUITE.fieldsOf('world').filter(f => f.kind === 'measure').slice(0, 9).map(f => f.field); const ss = SUITE_ACTIONS.DO; ss.fsput({ fields: fs }); const e = SUITE_APP.last().enc, on = fs.filter(f => Object.values(e).some(v => String(v).split(',').includes(f))); return { n: fs.length, on: on.length, t: document.getElementById('toast').textContent }; });
  ok(r4.on < r4.n && new RegExp('^' + r4.on + ' of ' + r4.n).test(r4.t) && /Not placed/.test(r4.t), 'JD-OS06-4 more fields than any view takes: the message counts what is really on the view and names the rest (' + r4.t.slice(0, 80) + ')');

  // ---- VW10: drill keeps a trail you can click back along, and never stacks the same filter twice
  await go('?ds=tree&viz=sunburst');
  const d1 = await p.evaluate(() => { const n = [...document.querySelectorAll('#view .mk')].find(n => n.__info && n.__info.hier && n.__info.filt); SUITE_ACTIONS.DO.drill({ info: n.__info }); const again = [...document.querySelectorAll('#view .mk')].find(m => m.__info && m.__info.filt && m.__info.filt[1] === n.__info.filt[1]);
    const offered = again ? SUITE_ACTIONS.WHEN.hier({ info: again.__info }) : false; if (again) SUITE_ACTIONS.DO.drill({ info: again.__info }); return { v: n.__info.filt[1], n: SUITE_APP.st.filters.length, offered }; });
  ok(d1.n === 1 && !d1.offered, 'JD-VW10-1 drilling into ' + d1.v + ' twice keeps one filter, and the menu stops offering the branch you are inside');
  ok(await p.locator('#drilltrail .dcrumb').count() === 2 && (await p.locator('#drilltrail').textContent()).includes(d1.v), 'JD-VW10-2 the crumb shows the trail: All › ' + d1.v);
  const d2 = await p.evaluate(() => { const n = [...document.querySelectorAll('#view .mk')].find(n => n.__info && n.__info.hier && n.__info.filt && !SUITE_APP.st.filters.some(f => f[1] === n.__info.filt[1])); if (n) SUITE_ACTIONS.DO.drill({ info: n.__info }); return n ? n.__info.filt[1] : null; });
  ok(!d2 || await p.locator('#drilltrail .dcrumb').count() === 3, 'JD-VW10-3 a second level adds a step (' + d2 + ')');
  await p.locator('#drilltrail button.dcrumb').first().click(); await settle(250);
  ok(await p.evaluate(() => SUITE_APP.st.filters.length === 0 && !(SUITE_APP.st.ext.drill || []).length) && await p.locator('#drilltrail').count() === 0, 'JD-VW10-4 All in the trail goes straight back to the top');
  await p.keyboard.press('Control+z'); await settle(250);
  ok(await p.evaluate(() => (SUITE_APP.st.ext.drill || []).length >= 1) && await p.locator('#drilltrail').count() === 1, 'JD-VW10-5 undo brings the drill and its trail back (the trail is part of the saved state)');

  // ---- VW06: sort by any field, either direction, and name both ways
  await go('?ds=world&viz=bar');
  const bars = () => p.evaluate(() => [...new Set([...document.querySelectorAll('#view .mk')].map(n => n.__info.filt[1]))]);
  await p.evaluate(() => SUITE_ACTIONS.DO.sortby({})); await settle();
  ok(await p.locator('.dcard .sortf option').count() > 5, 'JD-VW06-1 Sort by a field… lists the value, the name and every other field');
  await p.selectOption('.dcard .sortf', 'population'); await p.click('.dcard .sortdesc'); await settle(250);
  const exp = await p.evaluate(() => { const t = {}; SUITE.D.world.filter(r => r.year === SUITE_APP.last().year).forEach(r => t[r.region] = (t[r.region] || 0) + r.population); return Object.keys(t).sort((a, b) => t[b] - t[a]); });
  ok(JSON.stringify(await bars()) === JSON.stringify(exp), 'JD-VW06-2 bars of life expectancy sorted by population, descending: ' + (await bars()).join(', '));
  await p.evaluate(() => SUITE_ACTIONS.DO.sortby({})); await p.selectOption('.dcard .sortf', 'population'); await p.click('.dcard .sortasc'); await settle(250);
  ok(JSON.stringify(await bars()) === JSON.stringify(exp.slice().reverse()), 'JD-VW06-3 the same field ascending turns the order round');
  await p.evaluate(() => { SUITE_ACTIONS.DO.sortnamedesc(); }); await settle();
  const zn = await bars(); ok(JSON.stringify(zn) === JSON.stringify(zn.slice().sort().reverse()), 'JD-VW06-4 name Z to A exists (' + zn.join(', ') + ')');
  ok(await p.evaluate(() => { const o = []; for (let i = 0; i < 4; i++) { SUITE_ACTIONS.DO.sortcycle(); o.push(SUITE_APP.st.sort); } return new Set(o).size === 4 && o.includes('namedesc'); }), 'JD-VW06-5 the Sort button cycles four orders, Z to A among them');
  await go('?ds=world&viz=bar&look=desk');
  await p.locator('.chip[data-field="population"]').first().scrollIntoViewIfNeeded(); await p.locator('.chip[data-field="population"]').first().click({ button: 'right' }); await settle();
  ok(await p.locator('.ctx .citem', { hasText: 'Sort the bars by' }).count() >= 1, 'JD-VW06-6 a field menu offers Sort the bars by that field (two clicks from the chip)');
  await p.keyboard.press('Escape');
  await p.evaluate(() => { SUITE.R.datasets; SUITE_APP.st.sort = 'small'; SUITE_APP.paint(); }); await go('?ds=world&viz=bar');
  ok(await p.evaluate(() => { SUITE_APP.st.enc = { x: 'country', y: 'population' }; SUITE_APP.st.sort = 'small'; SUITE_APP.paint(); const shown = [...new Set([...document.querySelectorAll('#view .mk')].map(n => n.__info.v))]; const all = {}; SUITE.D.world.filter(r => r.year === SUITE_APP.last().year).forEach(r => all[r.country] = r.population); const min = Math.min(...Object.values(all)); return Math.abs(shown[0] - min) < 1e-6; }), 'JD-VW06-7 smallest first shows the truly smallest bars (it used to reverse the 30 biggest)');

  // ---- VW11: Top N per group
  await go('?ds=world&viz=bar');
  const t1 = await p.evaluate(() => { SUITE_APP.st.filters.push(['topn', 'country', 1, 'population', 'top', 'region']); SUITE_APP.paint(); return [...new Set(SUITE_APP.last().rows.map(r => r.country))].sort(); });
  ok(t1.length === 4 && t1.includes('China') && t1.includes('USA'), 'JD-VW11-1 Top 1 country by population in each region keeps one per region (' + t1.join(', ') + '), not China alone');
  ok(/in each Region/.test(await p.locator('#filters').textContent()), 'JD-VW11-2 the filter card says "in each Region"');
  await go('?ds=world&viz=bar'); await p.evaluate(() => SUITE_FILTERS.dialog('country')); await settle();
  await p.locator('#fdlg .dtab', { hasText: 'Top' }).click(); await settle();
  await p.locator('#fdlg input[type=number]').fill('2'); await p.selectOption('#fdlg .tper', 'region'); await settle();
  ok(/in each Region/.test(await p.locator('#fdlg .dprev').textContent()) && /8 Country values/.test(await p.locator('#fdlg .dprev').textContent()), 'JD-VW11-3 the Top tab ranks in each group, and the preview counts values as well as rows (' + await p.locator('#fdlg .dprev').textContent() + ')');
  await p.locator('#fdlg .dchip.on').click(); await settle(250);
  ok(await p.evaluate(() => new Set(SUITE_APP.last().rows.map(r => r.country)).size === 8), 'JD-VW11-4 OK applies it: two countries in each of four regions');

  await go('?ds=world&viz=bar');
  const xt = await p.evaluate(() => { SUITE_APP.st.viz = 'crosstab'; SUITE_APP.st.enc = { rows: 'region,country', y: 'population', cols: '-' }; SUITE_APP.st.ext.xt = { sub: 1 }; SUITE_APP.paint(); const w = SUITE_ACTIONS.WHEN; const offered = w.xtrankoff({}) && w.xtnest({});
    SUITE_ACTIONS.DO.xtrank(); SUITE_APP.st.ext.xt.topk = 1; SUITE_APP.paint(); return { offered, t: [...document.querySelectorAll('#view text')].map(t => t.textContent) }; });
  ok(xt.offered && xt.t.filter(t => /^#1 /.test(t)).length === 4 && xt.t.some(t => /^#1 +China/.test(t)) && xt.t.some(t => /more in Asia/.test(t)), 'JD-VW11-5 crosstab Region › Country: rank within each region and keep the top 1 in each (China #1 in Asia; the hidden rows are named)');
  const sub = await p.evaluate(() => { const t = [...document.querySelectorAll('#view text')].map(t => t.textContent), i = t.indexOf('Subtotal Asia'); return t[i + 1]; });
  const wantSub = await p.evaluate(() => { const y = SUITE_APP.last().year; return SUITE.fmt(SUITE.D.world.filter(r => r.region === 'Asia' && (y == null || r.year === y)).reduce((a, r) => a + r.population, 0)); });
  ok(sub === wantSub, 'JD-VW11-6 the subtotal still counts the rows the top N hides (' + sub + ' = ' + wantSub + ', the per-section limit from Codex on BEAST)');
  // ---- VW03: a Pages shelf for any non-measure field, with play
  await go('?ds=world&viz=bar');
  ok(await p.locator('.shelf[data-slot="pages"]').count() === 1, 'JD-VW03-1 every view has a Pages shelf');
  await drag('.chip[data-field="income_band"]', '.shelf[data-slot="pages"]');
  ok(await p.evaluate(() => SUITE_APP.st.ext.pages && SUITE_APP.st.ext.pages.f === 'income_band' && new Set(SUITE_APP.last().rows.map(r => r.income_band)).size === 1) && /1 of 4/.test(await p.locator('#yrl').textContent()), 'JD-VW03-2 Income band on Pages: the view shows one band, the scrubber says 1 of 4');
  await p.click('#play'); await settle(1700); await p.click('#play');
  ok(await p.evaluate(() => SUITE_APP.st.ext.pages.i > 0), 'JD-VW03-3 play steps through the pages');
  await drag('.shelf[data-slot="pages"] .pill', '#panel');
  ok(await p.evaluate(() => !SUITE_APP.st.ext.pages && new Set(SUITE_APP.last().rows.map(r => r.income_band)).size === 4), 'JD-VW03-4 dragging it off shows every band again');
  ok(await p.evaluate(() => SUITE.R.behaviors.some(b => b.id === 'pageby') && SUITE.R.behaviors.some(b => b.id === 'pagesoff')), 'JD-VW03-5 paging is a behaviors.csv row (Page through {f}, Stop paging), so it is in the ranked menus and the palette');

  // ---- OS07: every object with a menu is reachable by Tab, its menu opens from the keys, and marks can be box- or lasso-picked without a pointer
  await go('?ds=world&viz=bar&look=desk');
  await p.evaluate(() => { SUITE_APP.st.filters.push(['!', 'region', 'Asia']); SUITE_FILTERS.addQuick('region', 'list'); });
  await settle(300); await p.evaluate(() => document.activeElement && document.activeElement.blur());
  const reached = await (async () => { const seen = {}; const cats = { chip: '.chip', shelf: '.shelf', pill: '.pill', mark: '#view .mk', fcard: '.fcard', qcard: '.qcard', view: '#view', param: '.sparam', mfilter: '.smf', vcard: '.vcard, #tabs button' };
    for (let i = 0; i < 700 && Object.keys(seen).length < Object.keys(cats).length; i++) { await p.keyboard.press('Tab'); const k = await p.evaluate(c => { const a = document.activeElement; if (!a || !a.matches) return null; for (const [n, s] of Object.entries(c)) if (a.matches(s)) return n; return null; }, cats); if (k) seen[k] = 1; }
    return Object.keys(cats).filter(k => !seen[k]); })();
  ok(reached.length === 0, 'JD-OS07-1 Tab alone reaches every kind of object: chips, shelves, pills, marks, filter cards, quick filters, the view, parameters, model filters, tabs' + (reached.length ? ' (missed ' + reached.join(', ') + ')' : ''));
  const kinds = [['#view', 'the view'], ['.shelf[data-slot="y"]', 'a shelf'], ['.shelf .pill', 'a pill'], ['#view .mk', 'a mark'], ['#pane-fields .chip[data-field]', 'a field chip'], ['.fcard', 'a filter card'], ['.qcard', 'a quick filter'], ['.sparam', 'a parameter'], ['.smf', 'a model filter']];
  const miss = [];
  for (const [sel, nm] of kinds) {
    await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); await settle(80);
    if (!(await p.locator(sel).count())) { miss.push(nm + ' (none)'); continue; }
    await p.evaluate(sel => { const n = document.querySelector(sel); n.scrollIntoView({ block: 'center' }); n.focus(); }, sel); await p.keyboard.press('Shift+F10'); await settle(150);
    if (!(await p.locator('.ctx').count())) miss.push(nm);
  }
  ok(miss.length === 0, 'JD-OS07-2 Shift+F10 opens the menu of every kind of object' + (miss.length ? ' (no menu: ' + miss.join(', ') + ')' : ''));
  await p.keyboard.press('Escape'); await go('?ds=tree&viz=sunburst');
  await p.evaluate(() => { SUITE_APP.st.ds = 'gb-students'; SUITE_APP.st.viz = 'bar'; SUITE_APP.st.enc = {}; SUITE_APP.paint(); SUITE_APP.setTab('source'); }); await settle(300);
  if (await p.locator('.srelline').count()) { await p.locator('.srelline').first().focus(); await p.keyboard.press('Enter'); await settle(150); }
  ok(await p.locator('.ctx').count() > 0, 'JD-OS07-3 a relationship line in the Source tab opens its menu from the keys (Enter)');
  await p.keyboard.press('Escape');
  await go('?ds=world&viz=scatter'); await p.locator('#view .mk').first().focus(); await p.keyboard.press('b'); await settle();
  ok(await p.locator('#view .kbox').count() === 1, 'JD-OS07-4 B on the view draws a selection box you steer with the keys');
  for (let i = 0; i < 12; i++) await p.keyboard.press('ArrowRight'); for (let i = 0; i < 12; i++) await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter'); await settle();
  const nb = await p.evaluate(() => document.querySelectorAll('#view .mk.sel').length);
  ok(nb > 1 && /from the keys \(box\)/.test(await p.locator('#toast').textContent()), 'JD-OS07-5 Enter picks the marks inside the box (' + nb + ')');
  await p.keyboard.press('Escape'); await settle(100);
  await p.locator('#view .mk').first().focus(); await p.keyboard.press('b'); for (let i = 0; i < 8; i++) await p.keyboard.press('ArrowRight'); await p.keyboard.press(' ');
  for (let i = 0; i < 8; i++) await p.keyboard.press('ArrowDown'); await p.keyboard.press(' '); for (let i = 0; i < 8; i++) await p.keyboard.press('ArrowLeft'); await p.keyboard.press('Enter'); await settle();
  ok(/from the keys \(lasso\)/.test(await p.locator('#toast').textContent()) || /No marks inside/.test(await p.locator('#toast').textContent()), 'JD-OS07-6 Space drops corner points: the keys draw a lasso too');
  ok(await p.evaluate(() => SUITE.R.keys.some(k => /Shift\+F10/.test(k.key)) && SUITE.R.keys.some(k => k.do === 'kbox') && SUITE.R.behaviors.some(b => b.id === 'kbox')), 'JD-OS07-7 the keys are rows (keys.csv) and the box is a behavior row, so ? lists them');

  // ---- SL02: the join keys are editable, checked against the rows before saving; a new relationship can be made
  await go('?ds=gb-attendance&viz=bar'); await p.evaluate(() => { localStorage.removeItem('suite.ctx'); });
  await p.evaluate(() => { const rel = SUITE_SEM.model('relations').find(r => r.id === 'att_students'); SUITE_ACTIONS.DO.relkeys({ rel }); }); await settle();
  ok(await p.locator('.skeyrow').count() === 1 && /keys on both sides/.test(await p.locator('.skeyinfo').textContent()), 'JD-SL02-1 Change the keys: a pair of field pickers, with how many keys find a partner (' + (await p.locator('.skeyinfo').textContent()).slice(0, 60) + ')');
  await p.selectOption('.skeyrow .skl', 'level'); await p.selectOption('.skeyrow .skr', 'level'); await settle();
  const k2 = await p.locator('.skeyinfo').textContent();
  await p.click('.skeysave'); await settle(300);
  ok(await p.evaluate(() => SUITE_SEM.model('relations').find(r => r.id === 'att_students').keys === 'level=level'), 'JD-SL02-2 saving the new keys changes the relationship (now on level: ' + k2.slice(0, 50) + ')');
  ok(await p.evaluate(() => SUITE.R.behaviors.some(b => b.id === 'relkeys') && SUITE.R.behaviors.some(b => b.id === 'relnew')), 'JD-SL02-3 Change the keys and New relationship are behavior rows (Edit mode, on a relationship and the canvas)');
  await p.evaluate(() => { localStorage.clear(); }); await go('?ds=gb-attendance&viz=bar');

  // ---- SL08: a loop is named, a query around it is counted, and a context picks the way
  await go('?ds=gb-attendance&viz=bar'); await p.evaluate(() => { localStorage.removeItem('suite.ctx'); SUITE_APP.setTab('source'); }); await settle(300);
  const lt = await p.locator('.sloop').innerText().catch(() => '');
  ok(/A loop/.test(lt) && /2,416,086 rows/.test(lt), 'JD-SL08-1 the Source tab names the loop and what one query joining around it would do (2,416,086 rows from 722 + 126 + 233)');
  ok(await p.locator('.sloop .sctxb').count() === 3, 'JD-SL08-2 contexts from rows/contexts.csv are offered, with no context as the third choice');
  await p.locator('.sloop .sctxb[data-ctx="gb_students"]').click(); await settle(300); await p.evaluate(() => SUITE_APP.setTab('source')); await settle(200);
  ok(await p.evaluate(() => JSON.parse(localStorage.getItem('suite.ctx') || '{}').grandbend === 'gb_students') && await p.locator('.smap .srelline.off[data-rel="att_grades"]').count() === 1, 'JD-SL08-3 picking Through the students keeps it and draws the relationship it leaves out dashed');
  const via = await p.evaluate(() => { SUITE_SEM.put('calcs', [{ dataset: 'gb-attendance', id: 'jd_rel', label: 'Grade (related)', kind: 'measure', expr: 'RELATED("gb-grades", "numeric_grade")', agg: 'mean' }]); SUITE_APP.paint();
    const r = SUITE.D['gb-attendance'][0], g = SUITE.D['gb-grades'].filter(x => x.short_name === r.short_name).map(x => x.numeric_grade), m = g.reduce((a, b) => a + b, 0) / g.length; return { v: r.jd_rel, m }; });
  ok(via.v != null && Math.abs(via.v - via.m) < 1e-9, 'JD-SL08-4 in that context RELATED reaches grades in two steps through the students, each table added up first: the school mean ' + (via.v || 0).toFixed(2) + ', counted once');
  const ref = await p.evaluate(() => { SUITE_SEM.put('relations', [{ id: 'jd_extra', left: 'gb-attendance', right: 'gb-grades', keys: 'level=level', cardinality: 'many to many', about: '' }]); localStorage.removeItem('suite.ctx'); const k = SUITE_SEM.compile('RELATED("gb-grades", "numeric_grade")', 'gb-attendance'); return k.err || ''; });
  ok(/ways/.test(ref) && /context/.test(ref), 'JD-SL08-5 two equal ways and no context: the formula is refused and the contexts are named (' + ref.slice(0, 70) + ')');
  ok(await p.evaluate(() => SUITE.R.behaviors.some(b => b.id === 'relctx') && SUITE.R.contexts.length >= 2), 'JD-SL08-6 contexts are rows and Contexts for the loop… is a behavior row');
  await p.evaluate(() => { localStorage.clear(); });

  // AG3-05: open the partner cold so already-loaded data cannot mask a missing preload.
  await go('?ds=world&viz=bar');
  await p.evaluate(() => SUITE_SEM.put('relations', [{ id: 'world_school', left: 'world', right: 'school', keys: 'country=district', cardinality: 'many to many', about: '' }]));
  ok(await p.evaluate(() => SUITE_SEM.model('relations', 'school').some(r => r.id === 'world_school') && SUITE.relatedOf('school').includes('world')), 'AG3-05 explicit partner lookup and preload');
  await go('?ds=school&viz=bar');
  const linkCount = () => p.evaluate(() => SUITE_SEM.model('relations').filter(r => r.id === 'world_school').length);
  ok(await linkCount() === 1 && await p.evaluate(() => SUITE.isLoaded('world')), 'AG3-05 partner opens with one relationship and its data');
  ok(await p.evaluate(() => {
    const rel = SUITE_SEM.model('relations').find(r => r.id === 'world_school');
    return rel && SUITE_SEM.put('relations', [{ ...rel, cardinality: 'many to one' }]) &&
      SUITE_FIELDS.custom('world').sem.relations.some(r => r[1] === 'cardinality' && r[2] === 'many to one') &&
      !SUITE_FIELDS.custom('school').sem?.relations?.length;
  }), 'AG3-05 an edit from the partner updates the original without copying it');
  await settle();
  await p.evaluate(() => SUITE_SEM.drop('relations', 'world_school'));
  ok(await linkCount() === 0 && !await p.evaluate(() => SUITE.relatedOf('world').includes('school')), 'AG3-05 partner deletion removes the original');
  await p.keyboard.press('Control+z'); await settle();
  ok(await linkCount() === 1, 'AG3-05 undo from the partner restores the relationship');
  await p.keyboard.press('Control+y'); await settle();
  ok(await linkCount() === 0, 'AG3-05 redo removes it again');
  await p.evaluate(() => localStorage.clear());

  // ---- SL18: sign in as a person; their rows only, everywhere, kept across reloads
  await go('?ds=world&viz=bar'); await p.evaluate(() => SUITE_ACTIONS.DO.signinas()); await settle();
  ok(await p.locator('.suser').count() >= 5, 'JD-SL18-1 Sign in as… lists the people in rows/users.csv');
  await p.locator('.suser[data-user="kofi"]').click(); await p.waitForLoadState(); await settle(900);
  ok(await p.evaluate(() => SUITE.D.world.length === 702 && SUITE.D.world.every(r => r.region === 'Africa') && SUITE_DATA.world.rows.length === 702), 'JD-SL18-2 Kofi (region from his user row, USER("region")) gets Africa only, and the page no longer holds the other rows (SUITE_DATA has 702)');
  ok(/Signed in as Kofi/.test(await p.locator('#filters').textContent()), 'JD-SL18-3 who you are signed in as stays above the view');
  await p.reload(); await settle(800);
  ok(await p.evaluate(() => SUITE_SECURITY.me().user === 'kofi' && SUITE.D.world.length === 702), 'JD-SL18-4 it persists: a reload is still Kofi');
  await p.keyboard.press('Control+k'); await p.keyboard.type('Germany'); await settle(300);
  ok(await p.locator('#sres .sres', { hasText: 'Germany' }).count() === 0, 'JD-SL18-5 search finds no value he may not see (Germany)');
  await p.keyboard.press('Escape');
  await p.evaluate(() => SUITE_FILTERS.addQuick('region', 'list')); await settle(300);
  ok(await p.evaluate(() => [...document.querySelectorAll('.qcard label')].map(l => l.textContent).every(t => !/Europe|Asia|Americas/.test(t))), 'JD-SL18-6 a quick filter lists only his region');
  const [dl] = await Promise.all([p.waitForEvent('download', { timeout: 5000 }), p.evaluate(() => SUITE_APP.act('csv'))]).catch(() => [null]);
  let csvOk = false; if (dl) { const fs = require('fs'), t = fs.readFileSync(await dl.path(), 'utf8').trim().split('\n'); csvOk = t.length - 1 <= 702 && !/Europe/.test(t.join('\n')); }
  ok(csvOk, 'JD-SL18-7 the CSV export holds his rows only');
  await p.evaluate(() => { SUITE_APP.setTab('query'); }); await settle(300);
  ok(await p.evaluate(() => SUITE_VIEWS.queryResult().source === 702), 'JD-SL18-8 the query panel counts 702 rows in the universe, not 2,534');
  await p.evaluate(() => { localStorage.setItem('suite.user', 'lee'); }); await p.goto(p.url().split('?')[0] + '?ds=gb-students&viz=bar'); await settle(800);
  ok(await p.evaluate(() => SUITE.D['gb-students'].every(r => r.level === 'Elementary') && !SUITE.fieldsOf('gb-students').some(f => f.field === 'internet_at_home') && !('internet_at_home' in SUITE.D['gb-students'][0])), 'JD-SL18-9 Lee: elementary rows only, and the restricted fields are gone from the fields and the rows');
  const views = await p.evaluate(() => SUITE.fits('gb-students').map(v => v.id)); let drew = 0;
  for (const v of views) { await p.evaluate(v => { SUITE_APP.st.viz = v; SUITE_APP.st.enc = {}; SUITE_APP.paint(); }, v); if (await p.evaluate(() => document.querySelectorAll('#view .mk').length) > 0) drew++; }
  ok(drew === views.length, 'JD-SL18-10 every fitting view still draws for Lee (' + drew + ' of ' + views.length + ')');
  await p.evaluate(() => SUITE_ACTIONS.DO.signout()); await p.waitForLoadState(); await settle(800);
  ok(await p.evaluate(async () => { await SUITE.load('world'); return SUITE_SECURITY.me().user === 'owner' && SUITE.D.world.length === 2534; }), 'JD-SL18-11 signing out is the owner with every row again');
  await p.evaluate(() => localStorage.clear());

  // ---- OS04: query a file before it loads: header only, then just the rows that pass
  const fsx = require('fs'), os = require('os'), pth = require('path'), big = pth.join(os.tmpdir(), 'jd-os04.csv');
  { let t = 'id,region,"city, name",sales,year\n'; for (let i = 0; i < 60000; i++) t += i + ',' + ['North', 'South', 'East', 'West'][i % 4] + ',"C' + (i % 50) + ', x",' + ((i * 7919) % 1000 + 1) + ',' + (2000 + i % 20) + '\n'; fsx.writeFileSync(big, t); }
  await go('?ds=world&viz=bar'); await p.evaluate(() => SUITE_APP.setTab('query')); await settle(200);
  ok(await p.locator('#pane-query .qfileb').count() === 1 && !/before any data loads/.test(await p.locator('#pane-query').textContent()), 'JD-OS04-1 the Query tab no longer claims the bundled rows are not loaded, and offers Query a file before it loads');
  await p.locator('#pane-query .qfileb').click(); await settle(200);
  await p.evaluate(() => { window.__reads = []; const o = Blob.prototype.slice, t = Blob.prototype.text; Blob.prototype.text = function () { window.__reads.push(this.size); return t.call(this); }; });
  await p.setInputFiles('.qfin', big); await settle(500);
  const rd = await p.evaluate(() => window.__reads);
  ok(rd.length === 1 && rd[0] <= 65536 && /Nothing is loaded yet/.test(await p.locator('.qfinfo').textContent()), 'JD-OS04-2 picking the file reads only its first ' + rd[0] + ' bytes (of ' + fsx.statSync(big).size + ')');
  await p.locator('.qfcols input[value="region"]').check(); await p.locator('.qfcols input[value="sales"]').check();
  await p.click('.qfadd'); await p.selectOption('.qfc', 'region'); await p.fill('.qfv', 'North');
  await p.click('.qfadd'); await p.locator('.qfc').nth(1).selectOption('sales'); await p.locator('.qfo').nth(1).selectOption('>='); await p.locator('.qfv').nth(1).fill('900');
  await p.click('.qfrun'); await settle(2500);
  const want = (() => { let n = 0; for (let i = 0; i < 60000; i++) if (i % 4 === 0 && ((i * 7919) % 1000 + 1) >= 900) n++; return n; })();
  const got = await p.evaluate(() => ({ ds: SUITE_APP.st.ds, n: SUITE.D[SUITE_APP.st.ds].length, cols: Object.keys(SUITE.D[SUITE_APP.st.ds][0]), reg: [...new Set(SUITE.D[SUITE_APP.st.ds].map(r => r.region))] }));
  ok(got.n === want && got.reg.join() === 'North' && !got.cols.includes('year') && !got.cols.includes('id'), 'JD-OS04-3 Run streams the file and keeps only what passes: ' + got.n + ' of 60,000 rows, columns ' + got.cols.join(', '));
  ok(/never entered the suite/.test(await p.locator('#toast').textContent()), 'JD-OS04-4 the message says how much never entered the suite');
  await p.evaluate(() => localStorage.clear()); fsx.unlinkSync(big);

  // ---- OS01 (common finding: search showed non-matches): the Fields pane's find box narrows everything in the pane, Ctrl+K reads synonyms
  await go('?ds=world&viz=bar');
  const vis = () => p.evaluate(() => [...document.querySelectorAll('#pane-fields .chip, #pane-fields .sparam, #pane-fields .smf')].filter(n => n.offsetParent && !n.closest('[hidden]')).map(n => (n.dataset.field || n.dataset.param || n.dataset.mf)));
  await p.locator('#pane-fields .fsearch').fill('zzzq'); await settle(250);
  const v0 = await vis(); ok(v0.length === 0 && await p.locator('#pane-fields .fnone:not([hidden])').count() === 1, 'JD-OS01-1 a find with no match shows nothing but the no-match line (it used to leave parameters, model filters and related tables showing: ' + v0.join(', ') + ')');
  await p.locator('#pane-fields .fsearch').fill('coal'); await settle(250);
  const v1 = await vis(); ok(v1.length === 1 && /coal/.test(v1[0]), 'JD-OS01-2 "coal" shows the one related field that matches, its table opened (' + v1.join(', ') + ')');
  await p.locator('#pane-fields .fsearch').fill('top n'); await settle(250);
  const v2 = await vis(); ok(v2.length >= 1 && v2.every(x => /top/i.test(x)), 'JD-OS01-3 a parameter is found by its name and the rest are hidden (' + v2.join(', ') + ')');
  await p.locator('#pane-fields .fsearch').fill(''); await settle(150);
  await p.keyboard.press('Control+k'); await p.keyboard.type('lifespan'); await settle(300);
  ok(await p.locator('#sres .sres[data-field="life_expectancy"]').count() === 1, 'JD-OS01-4 Ctrl+K finds a field by its synonym, as the find box does (lifespan → Life expectancy)');
  await p.keyboard.press('Escape');
};
if (require.main === module) {
  const { chromium } = require('playwright'), path = require('path'); let fails = 0;
  (async () => {
    const b = await chromium.launch(), p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage(), errs = [];
    p.on('pageerror', e => errs.push(e.message)); const SU = 'file://' + path.resolve(__dirname) + '/suite.html', settle = n => p.waitForTimeout(n || 200);
    const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
    await module.exports(p, ok, async q => { await p.goto(SU + q); await settle(450); await p.evaluate(() => document.body.classList.remove('menu-on')); await p.mouse.move(700, 600); }, settle, errs);
    ok(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.join(' | ') : '')); await b.close(); process.exit(fails);
  })();
}
