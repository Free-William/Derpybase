// One object model: kinds.csv + objects.csv, four nested layers per object, the Objects tab, menu offers from the model.
// Called from test_suite.js; also alone: node test_objp.js
module.exports = async function (p, ok, go, settle, errs) {
  const TOP = "window.__top = oid => [...document.querySelectorAll('#pane-objects [data-oid=\"' + oid + '\"]')].filter(n => !n.closest('.olink'))[0];";
  const tab = async () => { await p.evaluate(() => { SUITE_APP.openPanel(); SUITE_APP.setTab('objects'); }); await settle(150); };
  await go('?ds=world&viz=bar'); await tab();

  const m = await p.evaluate(() => {
    const R = SUITE_ROWS, K = {}; R.kinds.forEach(k => K[k.kind] = k);
    const root = k => { let n = 0; while (K[k] && K[k].is && n++ < 20) k = K[k].is; return k; };
    const tok = new Set(R.kinds.map(k => k.holder).filter(Boolean));
    return { rootOk: R.kinds.every(k => root(k.kind) === 'object'), holdersKnown: R.holders.every(h => tok.has(h.holder)), behOn: R.behaviors.every(b => b.on === undefined), n: R.kinds.length };
  });
  ok(m.rootOk && m.n > 30, 'OBJP-01 every kind sits under the one root kind "object" (' + m.n + ' kinds)');
  ok(m.holdersKnown && m.behOn, 'OBJP-02 every menu offer is a holder a kind declares, and behaviors carry no leftover columns');

  const lift = await p.evaluate(() => {
    const M = SUITE_OBJ.model(), R = SUITE_ROWS, c = k => M.list.filter(o => o.kind === k).length;
    return { calc: c('calc'), calcRows: R.calcs.filter(r => r.dataset === 'world').length, hier: c('hier'), hierRows: R.hierarchies.filter(r => r.dataset === 'world').length,
      param: c('param'), paramRows: R.params.filter(r => r.dataset === 'world').length, menu: c('menu'), item: c('menuitem'), items: R.menu.length, shelf: c('shelf'), mark: c('mark'), canvas: c('canvas'), field: c('field') };
  });
  ok(lift.calc === lift.calcRows && lift.hier === lift.hierRows && lift.param === lift.paramRows && lift.item === lift.items,
    'OBJP-03 every authored row of the dataset is one object of its kind (calc ' + lift.calc + ', hier ' + lift.hier + ', param ' + lift.param + ', menu items ' + lift.item + ')');
  ok(lift.shelf >= 2 && lift.mark >= 3 && lift.canvas === 1 && lift.field > 5, 'OBJP-04 the view, its shelves and its marks are objects too (' + lift.shelf + ' shelves, ' + lift.mark + ' marks)');

  const four = await p.evaluate(() => {
    const M = SUITE_OBJ.model(), kinds = {}, bad = [];
    M.list.forEach(o => { if (!kinds[o.kind]) kinds[o.kind] = o; });
    Object.keys(kinds).forEach(k => { const o = kinds[k]; if (!Array.isArray(SUITE_OBJ.links(o)) || !SUITE_OBJ.dataOf(o).cols || !Array.isArray(SUITE_OBJ.actionsOf(o.kind)) || !SUITE_OBJ.inherit(o.kind, 'ui')) bad.push(k); });
    return { n: Object.keys(kinds).length, bad };
  });
  ok(four.n >= 14 && !four.bad.length, 'OBJP-05 every kind present answers all four layers: use, connections, data, actions (' + four.n + ' kinds' + (four.bad.length ? ', missing ' + four.bad : '') + ')');

  const inh = await p.evaluate(() => { const a = SUITE_OBJ.actionsOf('calc').map(b => b.id), f = SUITE_OBJ.actionsOf('field').map(b => b.id); return { sub: f.every(x => a.indexOf(x) >= 0), own: a.indexOf('calcedit') >= 0, notField: f.indexOf('calcedit') < 0, chain: SUITE_OBJ.chain('calc').join('>') }; });
  ok(inh.sub && inh.own && inh.notField && inh.chain === 'calc>derived>field>object', 'OBJP-06 a calculation inherits a field\'s actions and adds its own (' + inh.chain + ')');

  const offer = await p.evaluate(() => {
    const on = { mark: {}, field: { field: 'population' }, shelf: { slot: 'y' }, canvas: {}, menu: { menu: 'Data' } };
    const r = {}; Object.keys(on).forEach(k => { try { r[k] = SUITE_ACTIONS.items(k, on[k]).some(i => i.id === 'objtree'); } catch (e) { r[k] = String(e); } });
    r.rows = SUITE_ROWS.holders.filter(h => h.behavior === 'objtree').length; r.cells = SUITE_ROWS.behaviors.length;
    return r;
  });
  await go('?ds=world&viz=bar');
  const mk = await p.evaluate(() => { const n = document.querySelector('#view .mk'); return n && n.__info ? SUITE_ACTIONS.items('mark', { info: n.__info }).some(i => i.id === 'objtree') : false; });
  ok(offer.field === true && offer.shelf === true && offer.canvas === true && offer.menu === true && mk && offer.rows >= 10,
    'OBJP-07 one behavior row on three kinds is offered on marks, fields, shelves, the view and menus (' + offer.rows + ' targets from one row)');

  await go('?ds=world&viz=bar');
  await p.evaluate(() => SUITE_ACTIONS.DO.objtree({ field: 'population', _on: 'field' })); await settle(250);
  const rev = await p.evaluate(() => ({ tab: SUITE_APP.st.tab, row: !!document.querySelector('#pane-objects [data-oid="field:world/population"].ofocus'), layers: document.querySelectorAll('#pane-objects [data-oid="field:world/population"] > .olayers > .olayer').length }));
  ok(rev.tab === 'objects' && rev.row && rev.layers === 4, 'OBJP-08 "Show it in the Objects tree" opens the tab on that object with its four layers (' + rev.layers + ')');

  const mini = await p.evaluate(() => { const hs = [...document.querySelectorAll('#pane-objects .orow:not(.okind-row):not(.ogroup) > .ohead')]; return { n: hs.length, with: hs.filter(b => b.querySelector('svg.omini, svg.mini')).length }; });
  ok(mini.n > 5 && mini.n === mini.with, 'OBJP-09 every object row carries its own little chart (' + mini.with + '/' + mini.n + ')');

  await p.evaluate(TOP); await p.evaluate(() => SUITE_OBJ.reveal('calc:world/gdp_total', 'links')); await settle(200);
  const nest = await p.evaluate(() => { const li = __top('calc:world/gdp_total'); return { n: li.querySelectorAll('.olinks > .olink .orow').length, reads: [...li.querySelectorAll('.orel')].map(x => x.textContent) }; });
  await p.evaluate(() => __top('calc:world/gdp_total').querySelector('.olinks .orow .ohead').click()); await settle(200);
  const deeper = await p.evaluate(() => __top('calc:world/gdp_total').querySelectorAll('.olinks .olayers').length);
  ok(nest.n >= 2 && nest.reads.indexOf('reads') >= 0 && deeper >= 1, 'OBJP-10 a connection is itself an object that opens into its own four layers (' + nest.n + ' links, nesting ' + deeper + ')');

  await go('?ds=gb-students&viz=bar');
  const rel = await p.evaluate(() => { const M = SUITE_OBJ.model(), r = M.list.filter(o => o.kind === 'relation'), l = r[0] ? SUITE_OBJ.links(r[0]).map(x => x.rel) : []; return { n: r.length, l }; });
  ok(rel.n >= 1 && rel.l.indexOf('left') >= 0 && rel.l.indexOf('right') >= 0, 'OBJP-11 a relationship connects to both its tables through the same reference columns (' + rel.l.join(',') + ')');

  await go('?ds=world&viz=bar'); await tab();
  await p.evaluate(() => SUITE_OBJ.reveal('field:world/population')); await settle(200);
  await p.locator('#pane-objects [data-oid="field:world/population"] > .ohead').click({ button: 'right' }); await settle(250);
  ok(await p.locator('.ctx .citem[data-act="objtree"]').count() > 0 || await p.locator('.ctx .citem[data-act="describe"]').count() > 0, 'OBJP-12 right-clicking an object in the tree opens its ordinary menu');
  await p.keyboard.press('Escape');

  const kinds = await p.evaluate(() => { SUITE_APP.setTab('objects'); SUITE_OBJ.paint(); return document.querySelectorAll('#pane-objects .okinds .okind-row').length; });
  await p.locator('#pane-objects .okinds > .okind-row > .ohead').click(); await settle(150);
  const kt = await p.evaluate(() => document.querySelectorAll('#pane-objects .okinds .okind-row').length);
  ok(kinds === 1 && kt >= 3, 'OBJP-13 the kind tree opens from the root down (' + kt + ' kinds under it)');

  const edit = await p.evaluate(() => {
    try {
      SUITE_SEM.put('calcs', [{ dataset: 'world', id: 'objp_x', label: 'OBJP x', kind: 'measure', expr: '[population] * 2', format: '', agg: 'sum', folder: '', about: '' }], 'objp_x');
      SUITE_APP.st.tab = 'objects'; SUITE_APP.st.viz = SUITE_APP.st.viz; return true;
    } catch (e) { return String(e); }
  });
  await go('?ds=world&viz=bar');
  const mine = await p.evaluate(() => { const o = SUITE_OBJ.model().by['calc:world/objp_x']; const r = o ? SUITE_OBJ.links(o).filter(l => l.rel === 'reads').length : -1; try { SUITE_SEM.drop('calcs', 'objp_x'); } catch (e) { } return r; });
  ok(edit === true && mine >= 1, 'OBJP-14 a calculation made in Edit joins the tree with its connections (reads ' + mine + ')');

  ok(errs.length === 0, 'OBJP-15 no page errors in the Objects checks' + (errs.length ? ': ' + errs.join(' | ') : '')); errs.length = 0;
};
