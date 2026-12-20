// B3 ranking audit (Antigravity on DERPY): one check per finding, run against the live suite. Called from test_suite.js.
// Each sweep walks every dataset x every fitting view in one page, using the same split() the menus use.
module.exports = async function (p, ok, go, settle, errs) {
  await go('?ds=school&viz=bar&look=desk');
  await p.evaluate(() => SUITE.loadAll());
  const sweep = await p.evaluate(() => {
    const AC = SUITE_ACTIONS, A = SUITE_APP, S = SUITE, st = A.st, R = [];
    const ids = (its) => its.map(i => i.id), lab = (its) => its.map(i => i.label);
    const combos = S.R.datasets.filter(d => !d.hidden).flatMap(d => S.fits(d.id).map(v => [d.id, v.id]));
    const T = { n: combos.length, pickMark: [], editBig: [], holds: [], coutl: [], puton: [], line: [], table: [], blank: [], shelfPut: [], shelfBig: [], dup: [], dotmap: [], leaf: [], vm: [], markPat: {}, canvasPat: {}, synth: [], ordered: [] };
    combos.forEach(([ds, viz]) => {
      localStorage.clear(); st.ds = ds; st.viz = viz; st.enc = {}; st.filters = []; st.year = null; st.sort = 'big'; st.hl = null; st.mode = 'use'; A.paint();
      const k = ds + '/' + viz, mks = [...document.querySelectorAll('#view .mk')].filter(n => n.__info);
      const mk = mks.find(n => n.__info.filt && String(n.__info.filt[1]).trim() !== '') || mks[0];
      if (mk) { const its = AC.items('mark', { info: mk.__info, node: mk }, true), sp = AC.split(its, false); if (sp.big.some(i => i.id === 'pick')) T.pickMark.push(k); T.markPat[ids(sp.big).join()] = 1; }
      const cits = AC.items('canvas', {}, true), csp = AC.split(cits, false); T.canvasPat[ids(csp.big).join()] = 1;
      if (+S.byId('datasets', ds).holds > 0 && !csp.big.some(i => i.id === 'holds')) T.holds.push(k);
      if (['line', 'area', 'small'].includes(viz) && cits.some(i => i.id === 'coutliers')) T.coutl.push(k);
      if (viz === 'table' && cits.some(i => i.id === 'numbers')) T.table.push(k);
      if (viz === 'dotmap' && cits.some(i => i.id === 'swap')) T.dotmap.push(k);
      st.mode = 'edit'; const esp = AC.split(AC.items('canvas', {}, true), false); if (esp.big.length < 3) T.editBig.push(k + ':' + esp.big.length); st.mode = 'use';
      // fields on shelves: no "Put on <the slot it is already on>"
      Object.keys(st.enc).forEach(sl => String(st.enc[sl]).split(',').forEach(f => {
        if (!f || f === '-') return;
        if (AC.items('field', { field: f }).some(i => i.id === 'puton' && i.label === 'Put on ' + sl)) T.puton.push(k + ':' + f + '@' + sl);
      }));
      [...document.querySelectorAll('.shelf')].forEach(sh => {
        const sl = sh.dataset.slot, its = AC.items('shelf', { slot: sl }, true);
        if (its.some(i => i.id === 'puton' && i.label === 'Put on ' + sl)) T.shelfPut.push(k + ':' + sl);
        if (AC.split(its, false).big.filter(i => i.id === 'pick').length > 1) T.shelfBig.push(k + ':' + sl);
      });
      // blank values: no label with an empty value
      mks.slice(0, 80).forEach(n => { if (AC.items('mark', { info: n.__info, node: n }).some(i => /\s$|\s\s/.test(i.label))) T.blank.push(k); });
      // a colour-able dimension is not offered twice among the big ones
      const dim = S.fieldsOf(ds).filter(f => f.kind === 'dim')[0];
      if (dim) { const sp = AC.split(AC.items('field', { field: dim.field }, true), false); if (sp.big.filter(i => /colou?r/i.test(i.label)).length > 1) T.dup.push(k); }
      if (['line', 'area', 'small'].includes(viz) && mks.some(n => n.__info.filt && typeof n.__info.v !== 'number')) T.vm.push(k);
      if (['line', 'area'].includes(viz) && AC.WHEN.ordered({})) T.ordered.push(k);
    });
    return { n: T.n, pickMark: T.pickMark, editBig: T.editBig, holds: T.holds, coutl: T.coutl, puton: T.puton, table: T.table, blank: [...new Set(T.blank)], shelfPut: T.shelfPut, shelfBig: T.shelfBig, dup: T.dup, dotmap: T.dotmap, vm: T.vm, ordered: T.ordered, markPats: Object.keys(T.markPat).length, canvasPats: Object.keys(T.canvasPat).length };
  });
  const none = (a) => a.length === 0, show = (a) => a.length ? ': ' + a.slice(0, 3).join(' ; ') : '';
  ok(sweep.n >= 100, 'B3 sweep covers every dataset and fitting view (' + sweep.n + ')');
  ok(none(sweep.pickMark), 'B3-01 Filter <field> no longer takes a big slot on a mark' + show(sweep.pickMark));
  ok(none(sweep.editBig), 'B3-02 the Edit canvas keeps three big buttons' + show(sweep.editBig));
  ok(none(sweep.holds), 'B3-03 Held rows and why is big on the canvas of every dataset that holds rows' + show(sweep.holds));
  ok(none(sweep.coutl), 'B3-04 Light up the outliers is not offered on line, area or small multiples (no valued marks)' + show(sweep.coutl));
  ok(none(sweep.puton), 'B3-05 a field already on a shelf is not offered Put on that shelf' + show(sweep.puton));
  ok(none(sweep.table), 'B3-07 Show the numbers is not offered on the table view' + show(sweep.table));
  ok(none(sweep.blank), 'B3-08 no menu label carries an empty value ("Keep only ")' + show(sweep.blank));
  ok(none(sweep.shelfPut), 'B3-09 a shelf is not offered Put on itself' + show(sweep.shelfPut));
  ok(none(sweep.shelfBig), 'B3-14 a shelf menu is not three Filter buttons' + show(sweep.shelfBig));
  ok(none(sweep.dup), 'B3-11 Put on colour and Colour by are not both big' + show(sweep.dup));
  ok(none(sweep.dotmap), 'B3-15 Swap the axes is not offered on the dot map' + show(sweep.dotmap));
  ok(none(sweep.vm), 'B3-06a line, area and small-multiple marks carry a value and a measure' + show(sweep.vm));
  ok(none(sweep.ordered), 'B3-06b running totals and step-from-before stay off line and area (one path per series)' + show(sweep.ordered));
  ok(sweep.markPats >= 20 && sweep.canvasPats >= 12, 'B3-17 the big three adapt to the view: ' + sweep.markPats + ' mark patterns, ' + sweep.canvasPats + ' canvas patterns (the audit found 10 and 8)');

  // the line and area boosts from likely.csv now fire
  const la = await p.evaluate(() => {
    const AC = SUITE_ACTIONS, A = SUITE_APP, out = {};
    ['line', 'area'].forEach(v => {
      localStorage.clear(); A.st.ds = 'gb-attendance'; A.st.viz = v; A.st.enc = {}; A.st.filters = []; A.st.year = null; A.paint();
      const mk = [...document.querySelectorAll('#view .mk')].filter(n => n.__info && n.__info.filt && String(n.__info.filt[1]).trim() !== '')[0], its = AC.items('mark', { info: mk.__info, node: mk }, true);
      const get = id => its.filter(i => i.id === id)[0];
      out[v] = ['forecast', 'explainchg'].map(id => !!get(id) && get(id).why.some(w => /viz=line\|area/.test(w[0])));
      out[v + 'grey'] = (its.grey || []).map(g => g.id);
    });
    return out;
  });
  ok(la.line.every(Boolean) && la.area.every(Boolean) && !la.linegrey.includes('forecast'), 'B3-06 forecast and explain-the-change are enabled on a line and an area mark and their viz=line|area boost counts');
  const fc = await p.evaluate(() => {   // run them: they must not fail on a line mark
    const AC = SUITE_ACTIONS, A = SUITE_APP; localStorage.clear(); A.st.ds = 'gb-attendance'; A.st.viz = 'line'; A.st.enc = {}; A.st.filters = []; A.paint();
    const mk = [...document.querySelectorAll('#view .mk')].filter(n => n.__info && n.__info.filt && String(n.__info.filt[1]).trim() !== '')[0], its = AC.items('mark', { info: mk.__info, node: mk });
    its.filter(i => i.id === 'explainchg')[0].run(); const a = document.querySelector('#pane-detail .dcard h3').textContent;
    its.filter(i => i.id === 'forecast')[0].run(); return [a, document.querySelector('#pane-detail .dcard h3').textContent];
  });
  ok(/What moved/.test(fc[0]) && /about/.test(fc[1]), 'B3-06c explain-the-change and forecast run from a line mark: "' + fc[0] + '" / "' + fc[1] + '"');

  // blank value: a mark whose value is empty offers nothing to keep or break down
  const bl = await p.evaluate(() => { const WH = SUITE_ACTIONS.WHEN; return [WH.filt({ info: { filt: ['a', ''] } }), WH.filt({ info: { filt: ['a', '  '] } }), WH.filt({ info: { filt: ['a', 'x'] } }), WH.nextdim({ info: { filt: ['a', ''] } })]; });
  ok(bl[0] === false && bl[1] === false && bl[2] === true && bl[3] === false, 'B3-08b filt and nextdim refuse an empty value but accept a real one');

  // typo: "six weekss"
  const ty = await p.evaluate(() => {
    const AC = SUITE_ACTIONS, A = SUITE_APP; localStorage.clear(); A.st.ds = 'gb-grades'; A.st.viz = 'bar'; A.st.enc = {}; A.paint(); A.st.year = 3; A.paint();
    const lb = AC.items('canvas', {}).filter(i => i.id === 'cplay').map(i => i.label)[0];
    return [lb, AC.fill('Play through the {ts}', {})];
  });
  ok(ty[0] === 'Play through the six weeks' && !/weekss/.test(ty[1]), 'B3-12 "Play through the six weeks", not "six weekss": ' + ty[0]);
  const pl = await p.evaluate(() => { SUITE_APP.st.ds = 'world'; SUITE_APP.paint(); return SUITE_ACTIONS.fill('{ts}', {}); });
  ok(pl === 'years', 'B3-12b a singular time label is pluralised: ' + pl);

  // treemap leaves are not drillable
  await go('?ds=mammal-tree&viz=treemap&look=desk'); await settle(300);
  const lf = await p.evaluate(() => {
    const AC = SUITE_ACTIONS, mks = [...document.querySelectorAll('#view .mk')].filter(n => n.__info && n.__info.filt);
    let bad = 0, leaves = 0, branches = 0, offered = 0;
    mks.forEach(n => { const l = AC.items('mark', { info: n.__info, node: n }).map(i => i.id); if (n.__info.hier) { branches++; if (l.includes('drill')) offered++; } else { leaves++; if (l.includes('drill')) bad++; } });
    return { bad, leaves, branches, offered };
  });
  ok(lf.leaves > 0 && lf.bad === 0 && lf.offered === lf.branches, 'B3-13 Drill into is offered on branches (' + lf.offered + '/' + lf.branches + ') and never on leaves (' + lf.leaves + ')');

  // link menus lead with link actions
  let lk = [];
  for (const d of ['gb-attendance', 'gb-grades', 'co2-map', 'mammal-tree', 'cv-claims', 'ou-students']) {
    await go('?ds=' + d + '&viz=bar&look=desk'); await p.evaluate(() => { SUITE_APP.openPanel(); SUITE_APP.setTab('fields'); }); await settle(250);
    lk = lk.concat(await p.evaluate(() => {
      const AC = SUITE_ACTIONS; return [...document.querySelectorAll('#pane-source .connlist li')].map(li => { const its = AC.items('link', { data: [li.dataset.a, li.dataset.b], link: { a: li.dataset.a, b: li.dataset.b, how: 'test' } }, true); return AC.split(its, false).big.map(i => i.id).join(); });
    }));
  }
  ok(lk.length > 0 && lk.every(b => b.split(',').filter(i => /^lnk/.test(i)).length >= 2), 'B3-10 every connection menu (' + lk.length + ') has at least two connection actions among its big three: ' + lk.slice(0, 3).join(' | '));

  // the drill stack does not follow you to another dataset
  await go('?ds=mammal-tree&viz=treemap&look=desk'); await settle(300);
  const dr = await p.evaluate(async () => {
    const AC = SUITE_ACTIONS, A = SUITE_APP, mk = [...document.querySelectorAll('#view .mk')].filter(n => n.__info && n.__info.hier)[0]; if (!mk) return null;
    AC.items('mark', { info: mk.__info, node: mk }).filter(i => i.id === 'drill')[0].run(); const inside = AC.WHEN.drilled();
    A.st.ds = 'world'; A.st.viz = 'bar'; A.st.enc = {}; A.st.filters = []; await A.paint();
    return [inside, AC.WHEN.drilled(), AC.items('canvas', {}).some(i => i.id === 'up')];
  });
  ok(dr && dr[0] === true && dr[1] === false && dr[2] === false, 'B3-16 Back up a level does not leak to another dataset: ' + JSON.stringify(dr));

  // dataset-level synthetic provenance fires on a synthetic set whose fields are not flagged
  const sy = await p.evaluate(async () => { SUITE_APP.st.ds = 'gb-attendance'; SUITE_APP.st.viz = 'bar'; SUITE_APP.st.enc = {}; await SUITE_APP.paint(); return SUITE_ACTIONS.WHEN.synthetic({}); });
  ok(sy === true, 'B3-18 a synthetic dataset counts as synthetic for the provenance boost');
  ok(errs.length === 0, 'no page errors in the B3 checks' + (errs.length ? ': ' + errs.join(' | ') : '')); errs.length = 0;
};
