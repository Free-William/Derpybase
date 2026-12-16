// One object row type (fork/suite-objects): OBJ-01 to OBJ-12. Called from test_suite.js; also runs alone: node test_obj.js
const run = async function (p, ok, go, settle, errs) {
  // ---- the menus come from kinds: holders.csv is worked out, not kept
  await go('?ds=world&viz=bar');
  const h = await p.evaluate(() => {
    const k = x => x.behavior + '|' + x.holder, js = SUITE_OBJ.holders().map(k).sort(), py = SUITE.R.holders.map(k).sort();
    const kinds = {}; SUITE.R.kinds.forEach(x => { kinds[x.kind] = x; });
    const strs = new Set(); SUITE.R.kinds.forEach(x => x.holder.split('|').filter(Boolean).forEach(s => strs.add(s)));
    return { same: JSON.stringify(js) === JSON.stringify(py), n: js.length, attach: SUITE.R.attach.length, badKind: SUITE.R.attach.filter(a => !kinds[a.kind]).map(a => a.kind),
      orphan: SUITE.R.holders.filter(x => !strs.has(x.holder)).length, inh: SUITE.R.objects_meta.inherited.length };
  });
  ok(h.same && h.n === 344 && h.attach < h.n, 'OBJ-01 the menus’ 344 (behavior, holder) pairs are worked out in the page from ' + h.attach + ' attach.csv rows and kinds.csv, and match build.py’s view (' + h.inh + ' come by inheritance)');
  const neg = await p.evaluate(() => { const R = SUITE.R, n = SUITE_OBJ.derive(R.kinds, R.attach).length;
    const noTake = R.kinds.map(k => k.kind === 'mark' ? Object.assign({}, k, { takes: 'isa' }) : k), noIsa = R.kinds.map(k => k.kind === 'mark' ? Object.assign({}, k, { is_a: 'object' }) : k);
    return [n, SUITE_OBJ.derive(noTake, R.attach).length, SUITE_OBJ.derive(noIsa, R.attach).length, SUITE_OBJ.derive(R.kinds, R.attach.slice(1)).length]; });
  ok(neg[0] === 344 && neg[1] === 344 - 20 && neg[2] === 344 - 8 && neg[3] < 344, 'OBJ-01b known-bad inputs change the menus: a mark that does not take its view\u2019s loses 20 pairs, a mark that is not a value loses 8, a dropped attach row loses its pair ' + JSON.stringify(neg));
  ok(!h.badKind.length && !h.orphan, 'OBJ-02 every attachment names a kind in kinds.csv and every holder string belongs to a kind ' + JSON.stringify(h.badKind));

  // ---- the families that are only nesting come from objects.csv, and still reach the menus
  const v = await p.evaluate(() => {
    const geo = SUITE_OBJ.get('hierarchy:world.geo'), lv = SUITE_OBJ.children('hierarchy:world.geo').map(o => SUITE_OBJ.links(o.id).out[0][1]);
    const row = SUITE.R.hierarchies.filter(x => x.dataset === 'world' && x.hierarchy === 'geo')[0];
    const hitems = SUITE_ACTIONS.items('hier', { hier: row, data: [], title: 'x' }).map(i => i.id);
    return { src: geo && geo.src, lv, levels: row && row.levels, hitems, groups: SUITE.R.groups.length, bins: SUITE.R.bins.length, aliases: SUITE.R.aliases.length,
      bucket: SUITE_OBJ.ancestors('bucket:world.old_new.Old_World').map(a => a.kind).join('>') };
  });
  ok(v.src === 'objects.csv' && JSON.stringify(v.lv) === '["field:world.region","field:world.country"]' && v.levels === 'region|country' && v.hitems.indexOf('hputon') >= 0,
    'OBJ-03 a hierarchy is an object with its levels nested inside it (objects.csv); hierarchies.csv is written from them and its menu still offers Put Geography on the view');
  ok(v.groups === 4 && v.bins === 2 && v.aliases === 2 && v.bucket === 'group>field>dataset>source>model', 'OBJ-04 groups, bins and aliases are views of objects.csv too; a group’s bucket sits in group > field > dataset > source > model (' + v.bucket + ')');

  // ---- an object's behaviors: its kind's, its is-a kinds', its containers' reaching down, and what it carries
  const m = await p.evaluate(() => {
    const n = document.querySelector('#view .mk'), info = n.__info, its = SUITE_ACTIONS.items('mark', { info: info, node: n }).map(i => i.id);
    const i = [].slice.call(document.querySelectorAll('#view .mk')).indexOf(n), bs = SUITE_OBJ.behaviors('mark:current.' + i), ids = new Set(bs.map(b => b.behavior));
    const via = id => bs.filter(b => b.behavior === id).map(b => b.via);
    return { missing: its.filter(id => !ids.has(id)), keep: via('keep'), holds: via('holds'), describe: via('describe'), n: its.length };
  });
  ok(!m.missing.length && m.n > 5, 'OBJ-05 every option the mark’s menu offers (' + m.n + ') is in SUITE_OBJ.behaviors() of that mark ' + JSON.stringify(m.missing));
  ok(m.keep.some(x => /is-a value/.test(x)) && m.holds.some(x => /inside view:current/.test(x)) && m.describe.some(x => /carries field:/.test(x)),
    'OBJ-06 a mark gets Keep only because it is a value, Held rows because it sits inside the view, and Describe through the field it carries');
  const c = await p.evaluate(() => { const a = SUITE_OBJ.ancestors('calc:world.gdp_total').map(o => o.id), bs = SUITE_OBJ.behaviors('calc:world.gdp_total'); return { a, isa: bs.some(b => b.behavior === 'describe' && /is-a field/.test(b.via)), own: bs.some(b => b.behavior === 'calcedit' && /own/.test(b.via)), uses: SUITE_OBJ.links('calc:world.gdp_total').out.map(l => l[1]) }; });
  ok(c.a[0] === 'field:world.gdp_per_person' && c.a[1] === 'dataset:world' && c.isa && c.own && c.uses.indexOf('field:world.population') >= 0,
    'OBJ-07 a calc nests under the field it uses, links to every field it uses, and carries the field’s behaviors (is-a field) plus its own (Edit the formula)');

  // ---- state that is really model shows as objects: the sheet, its view, shelves, marks and added lines
  await p.evaluate(() => { SUITE_ACTIONS.items('canvas', {}).filter(i => i.id === 'cavg')[0].run(); }); await settle(200);
  const l = await p.evaluate(() => ({ sheet: (SUITE_OBJ.get('sheet:current') || {}).parent, shelves: SUITE_OBJ.children('sheet:current').filter(o => o.kind === 'shelf').length,
    ov: SUITE_OBJ.children('view:current').filter(o => o.kind === 'overlay').map(o => o.label), carries: (SUITE_OBJ.get('shelf:current.y') || { links: [] }).links.map(x => x[0] + ' ' + x[1]) }));
  ok(l.sheet === 'dataset:world' && l.shelves >= 2 && l.ov.indexOf('avg') >= 0 && l.carries.some(x => /^carries field:world\./.test(x)),
    'OBJ-08 the open sheet is an object inside its dataset, with its shelves (carrying their fields) and the added average line inside its view ' + JSON.stringify(l.ov));

  // ---- the Objects tab, the Fields pane and the Source tab draw the nesting
  await go('?ds=world&viz=bar'); await p.click('#tabs [data-t=objects]'); await settle(300);
  const t = await p.evaluate(() => ({ n: document.querySelectorAll('#pane-objects .objnode').length, tiny: document.querySelectorAll('#pane-objects .objnode svg.objtiny').length, me: !!document.querySelector('#pane-objects .objnode[data-id="dataset:world"]'),
    sheet: !!document.querySelector('#pane-objects .objnode[data-id="sheet:current"]') }));
  ok(t.n > 20 && t.tiny === t.n && t.me && t.sheet, 'OBJ-09 the Objects tab draws the tree open down to this dataset and its sheet, every object with its tiny graph (' + t.n + ' drawn)');
  await p.locator('#pane-objects .objnode[data-id="dataset:world"] .ol').click(); await settle(200);
  ok(await p.evaluate(() => { const c = document.querySelector('#pane-objects .objcard'); return !!c && /behaviors/.test(c.textContent) && /dataset → object/.test(c.textContent); }), 'OBJ-09b a click on an object shows its kind chain, links and behaviors with where each comes from');
  await p.locator('#pane-objects .objnode[data-id="dataset:world"] .otw').click(); await settle(200);
  await p.locator('#pane-objects .objnode[data-id="dataset:world"] .otw').click(); await settle(200);
  const fnode = p.locator('#pane-objects .objnode[data-id="field:world.region"]');
  if (await fnode.count()) { await fnode.first().click({ button: 'right' }); await settle(300); }
  const menu = await p.evaluate(() => { const m = document.querySelector('.ctx'); return m ? [].slice.call(m.querySelectorAll('.citem')).map(b => b.textContent).join(' | ') : ''; });
  ok(/Describe Region/.test(menu) && /Filter Region/.test(menu), 'OBJ-10 right-click on a field in the Objects tab opens that field’s own menu (Describe Region, Filter Region…), the one its chip opens');
  await p.keyboard.press('Escape'); await p.evaluate(() => SUITE_ACTIONS.close());
  const fp = await p.evaluate(() => { const c = document.querySelector('#pane-fields .chip[data-field="gdp_total"]'); return { obj: c && c.dataset.obj, inn: c && c.dataset.in, all: document.querySelectorAll('#pane-fields .chip[data-obj]').length,
    src: !!document.querySelector('#pane-source .sobjects .objnode') }; });
  ok(fp.obj === 'calc:world.gdp_total' && fp.inn === 'Income per person' && fp.all > 5 && fp.src, 'OBJ-11 Fields pane chips are objects (a calc says what it sits inside: ' + fp.inn + '), and the Source tab lists what sits inside the dataset');

  // ---- the kernel mount: one dataset comes through the kernel's gate, with the same menus
  await go('?ds=pinwheel-claims&viz=bar&enc=x=specialty;y=paid');
  const k = await p.evaluate(() => {
    const d = SUITE_OBJ.get('dataset:pinwheel-claims'), meta = SUITE.R.objects_meta.kernel, f = SUITE_OBJ.get('field:pinwheel-claims.paid'), n = document.querySelector('#view .mk');
    const mark = n ? SUITE_ACTIONS.items('mark', { info: n.__info, node: n }).map(i => i.id) : [], fld = SUITE_ACTIONS.items('field', { field: 'specialty' }).map(i => i.id), cv = SUITE_ACTIONS.items('canvas', {}).map(i => i.id);
    return { parent: d && d.parent, rev: meta && meta.revision, src: f && f.src, marks: document.querySelectorAll('#view .mk').length, mark, fld, cv, tables: SUITE_OBJ.children('source:kernel.pinwheel').filter(o => o.kind === 'table').length,
      rel: SUITE_OBJ.children('source:kernel.pinwheel').filter(o => o.kind === 'relation').length, x: SUITE_APP.st.enc.x };
  });
  ok(k.parent === 'source:kernel.pinwheel' && k.rev > 0 && k.src === 'kernel store field:paid' && k.tables === 19 && k.rel === 27,
    'OBJ-12a Pinwheel claims is mounted from the kernel: its model was admitted through the gate and generated back from the store (revision ' + k.rev + '); its source holds the kernel’s ' + k.tables + ' tables and ' + k.rel + ' relationships as objects');
  ok(k.x === 'specialty' && k.marks > 3 && ['keep', 'why', 'hdown'].every(i => k.mark.indexOf(i) >= 0) && ['describe', 'pick'].every(i => k.fld.indexOf(i) >= 0) && k.cv.indexOf('holds') >= 0,
    'OBJ-12b the kernel’s dataset draws and opens the same menus: Keep only, Why, Drill down (the kernel’s specialty > provider), Describe, Filter, Held rows');
  const before = await p.evaluate(() => SUITE_APP.st.enc.x);
  await p.evaluate(() => { const n = document.querySelector('#view .mk'); SUITE_ACTIONS.items('mark', { info: n.__info, node: n }).filter(i => i.id === 'hdown')[0].run(); }); await settle(400);
  ok(before === 'specialty' && await p.evaluate(() => SUITE_APP.st.enc.x === 'provider' && document.querySelectorAll('#view .mk').length > 0), 'OBJ-12c Drill down on a kernel mark puts Billing provider in Specialty’s place');
};
module.exports = run;
if (require.main === module) {
  (async () => {
    const { chromium } = require('playwright'), path = require('path');
    const b = await chromium.launch(), p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
    const errs = []; p.on('pageerror', e => errs.push(e.message));
    let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
    const SU = 'file://' + path.resolve(__dirname) + '/suite.html', settle = (n = 200) => p.waitForTimeout(n);
    await run(p, ok, async (q) => { await p.goto(SU + q); await settle(450); await p.evaluate(() => document.body.classList.remove('menu-on')); await p.mouse.move(700, 600); }, settle, errs);
    ok(!errs.length, 'no page errors ' + errs.slice(0, 3).join(' | '));
    await b.close(); console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails);
  })();
}
