// C46 Round 3 regression checks (real headless Chrome): prototype-key safety (F01), non-additive/signed bar layout (F02),
// blank/null/div-zero/cache truthfulness in filters & semantic layer (F03), bar/table sort & table-calc ordering (F04),
// formula & chart edge cases (F05), and objects.js/security.js invariants (F06).
// Runs standalone: node test_c46_r3.js
const path = require('path');

module.exports = async function (p, ok, go, settle, errs) {
  await go('?ds=world&viz=bar&look=desk');

  // ---- F01: Prototype-key safety across suite.js, filters.js, charts.js, views.js, owndata.js, semantic.js, security.js
  {
    const r = await p.evaluate(() => {
      const protoRows = [
        { cat: 'constructor', grp: 'constructor', val: 10, val2: 5 },
        { cat: 'toString', grp: 'toString', val: 2, val2: 1 },
        { cat: 'alpha', grp: 'alpha', val: 50, val2: 25 },
        { cat: 'beta', grp: 'alpha', val: 30, val2: 15 },
      ];
      const gr = SUITE.kit.groupRows(protoRows, ['cat'], 'val');
      const uq = SUITE.kit.uniq(['constructor', 'toString', 'alpha', 'constructor']);
      SUITE.adopt('_c46_proto', 'Proto', [
        { field: 'cat', kind: 'dim', label: 'Cat' },
        { field: 'grp', kind: 'dim', label: 'Grp' },
        { field: 'l1', kind: 'level', label: 'L1' },
        { field: 'l2', kind: 'level', label: 'L2' },
        { field: 'val', kind: 'measure', label: 'Val', agg: 'sum' },
        { field: 'val2', kind: 'measure', label: 'Val2', agg: 'sum' },
      ], protoRows.map((x, idx) => Object.assign({ l1: x.grp, l2: x.cat + '_' + idx }, x)));
      const prevDs = SUITE_APP.st.ds;
      SUITE_APP.st.ds = '_c46_proto';
      const top1 = SUITE_FILTERS.apply(protoRows, [['topn', 'cat', 1, 'val', 'top']]).map(x => x.cat);
      const key1 = SUITE_FILTERS.apply(protoRows, [['key', 'cat', 'f1', ['alpha'], 'F1']]).map(x => x.cat);
      const topPer = SUITE_FILTERS.apply(protoRows, [['topn', 'cat', 1, 'val', 'top', 'grp']]).map(x => x.cat).sort();
      const sXt = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sXt, '_c46_proto', 'crosstab', { rows: 'grp,cat', y: 'val' }, { W: 800, H: 400 });
      const sTm = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sTm, '_c46_proto', 'treemap', { levels: 'l1,l2', y: 'val' }, { W: 800, H: 400 });
      const sCb = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sCb, '_c46_proto', 'combo', { x: 'cat', y: 'val', y2: 'val2' }, { W: 800, H: 400 });
      SUITE_APP.st.ext.query = { objs: ['cat', 'val'], scope: [], filters: [], ran: 0 };
      const qr = SUITE_VIEWS.queryResult();
      delete SUITE_APP.st.ext.query;
      const ownId = SUITE_OWN.adoptText('cat,grp,val\nconstructor,constructor,10\ntoString,toString,2\nalpha,alpha,50\nbeta,alpha,30', 'c46_proto_csv');
      const ownRows = ownId ? SUITE.D[ownId].length : 0;
      SUITE_APP.st.ds = prevDs;
      SUITE_APP.paint();
      return {
        grLen: gr.length,
        uq,
        top1,
        key1,
        topPer,
        xtMarks: sXt.querySelectorAll('.mk').length,
        tmMarks: sTm.querySelectorAll('.mk').length,
        cbMarks: sCb.querySelectorAll('.mk').length,
        qrRows: qr.rows.length,
        ownId: !!ownId,
        ownRows
      };
    });
    ok(r.grLen === 4 && r.uq.length === 3 && r.uq.includes('constructor') && r.uq.includes('toString'), 'C46-F01a groupRows and uniq preserve prototype-key values (' + JSON.stringify(r.uq) + ')');
    ok(r.top1.join() === 'alpha' && r.key1.join() === 'alpha' && r.topPer.join() === 'alpha,constructor,toString', 'C46-F01b topn, key flag, and topn-per-group handle constructor/toString without leaks or crashes (' + JSON.stringify([r.top1, r.key1, r.topPer]) + ')');
    ok(r.xtMarks >= 4 && r.tmMarks >= 4 && r.cbMarks >= 8 && r.qrRows === 4 && r.ownId && r.ownRows === 4, 'C46-F01c crosstab, treemap, combo, queryResult and owndata open and render prototype-key rows (' + JSON.stringify(r) + ')');
  }

  // ---- F02: Bar chart non-additive aggregations & signed sums
  {
    const r = await p.evaluate(() => {
      // Non-additive median, max, countd, and aggregate calc on world
      SUITE_SEM.put('calcs', [{ dataset: 'world', id: 'c46_gpp', label: 'GDP/person', kind: 'measure', expr: 'SUM([gdp_total]) / SUM([population])' }]);
      SUITE_SEM.prepare({ ds: 'world', viz: 'bar', enc: { x: 'region', y: 'life_expectancy', color: 'income_band' }, ext: {} });
      const checkBar = (yField, aggOverride) => {
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        SUITE.render(svg, 'world', 'bar', { x: 'region', y: yField, color: 'income_band' }, { W: 800, H: 500, agg: aggOverride || {} });
        const rects = [...svg.querySelectorAll('rect.mk')].map(n => ({ say: n.__info.say, x: +n.getAttribute('x'), y: +n.getAttribute('y') }));
        const africa = rects.filter(x => x.say.startsWith('Africa,'));
        return { minY: Math.min(...rects.map(x => x.y)), africaUniqueX: new Set(africa.map(x => x.x.toFixed(1))).size, africaCount: africa.length };
      };
      const med = checkBar('life_expectancy', { life_expectancy: 'median' });
      const mx = checkBar('life_expectancy', { life_expectancy: 'max' });
      const cd = checkBar('life_expectancy', { life_expectancy: 'countd' });
      const calc = checkBar('c46_gpp', {});
      const sumControl = checkBar('population', { population: 'sum' });
      SUITE_SEM.drop('calcs', 'c46_gpp');
      // Signed sum
      SUITE.adopt('_c46_signed', 'Signed', [
        { field: 'reg', kind: 'dim', label: 'Reg' },
        { field: 'seg', kind: 'dim', label: 'Seg' },
        { field: 'amt', kind: 'measure', label: 'Amt', agg: 'sum' }
      ], [
        { reg: 'East', seg: 'Gain', amt: 100 },
        { reg: 'East', seg: 'Loss', amt: -90 },
        { reg: 'West', seg: 'Gain', amt: 20 }
      ]);
      const svgS = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(svgS, '_c46_signed', 'bar', { x: 'reg', y: 'amt', color: 'seg' }, { W: 800, H: 500 });
      const sRects = [...svgS.querySelectorAll('rect.mk')].map(n => ({ say: n.__info.say, y: +n.getAttribute('y'), b: +n.getAttribute('y') + +n.getAttribute('height') }));
      const eg = sRects.find(x => x.say.startsWith('East, Gain'));
      const el = sRects.find(x => x.say.startsWith('East, Loss'));
      const overlap = eg && el ? Math.min(eg.b, el.b) - Math.max(eg.y, el.y) : 999;
      return {
        med, mx, cd, calc, sumControl,
        signedMinY: Math.min(...sRects.map(x => x.y)),
        signedMaxB: Math.max(...sRects.map(x => x.b)),
        signedOverlap: +overlap.toFixed(2)
      };
    });
    ok(r.med.minY >= 55 && r.med.africaUniqueX === r.med.africaCount && r.mx.minY >= 55 && r.mx.africaUniqueX === r.mx.africaCount && r.cd.minY >= 55 && r.calc.minY >= 55 && r.calc.africaUniqueX === r.calc.africaCount,
      'C46-F02a non-additive aggregations (median/max/countd/calc:*) render grouped inside plot bounds (' + JSON.stringify({ med: r.med, mx: r.mx, calc: r.calc }) + ')');
    ok(r.sumControl.minY >= 55 && r.sumControl.africaUniqueX === 1, 'C46-F02b additive sum control still stacks segments inside plot bounds (' + JSON.stringify(r.sumControl) + ')');
    ok(r.signedMinY >= 55 && r.signedMaxB <= 461 && r.signedOverlap <= 0.1, 'C46-F02c signed additive stack separates positive/negative segments without overlap or off-canvas overflow (' + JSON.stringify({ minY: r.signedMinY, maxB: r.signedMaxB, overlap: r.signedOverlap }) + ')');
  }

  // ---- F03: Missing/blank/null/div-zero/cache truthfulness
  {
    const r = await p.evaluate(() => {
      const prevDs = SUITE_APP.st.ds;
      SUITE.adopt('_c46_b0', 'B0', [{ field: 'cat', kind: 'dim', label: 'Cat' }, { field: 'score', kind: 'measure', label: 'Score', agg: 'mean' }], [{ cat: 'A', score: '' }, { cat: 'B', score: 50 }, { cat: 'C', score: 100 }]);
      SUITE_APP.st.ds = '_c46_b0';
      const t0 = SUITE_FILTERS.card(['range', 'score', 50, 80], 0).querySelector('svg title').textContent;
      SUITE.adopt('_c46_u1', 'U1', [{ field: 'cat', kind: 'dim', label: 'Cat' }, { field: 'score', kind: 'measure', label: 'Score', agg: 'mean' }], [{ cat: 'B', score: 50 }, { cat: 'A', score: undefined }, { cat: 'C', score: 100 }]);
      SUITE_APP.st.ds = '_c46_u1';
      const t1 = SUITE_FILTERS.card(['range', 'score', 50, 80], 0).querySelector('svg title').textContent;
      // Empty groups in topn & cond (both mean and sum)
      SUITE.adopt('_c46_eg', 'EG', [{ field: 'cat', kind: 'dim', label: 'Cat' }, { field: 'score', kind: 'measure', label: 'Score', agg: 'sum' }], [{ cat: 'Missing', score: '' }, { cat: 'Low', score: 10 }, { cat: 'Mid', score: 20 }]);
      SUITE_APP.st.ds = '_c46_eg';
      const bot1 = SUITE_FILTERS.apply(SUITE.D._c46_eg, [['topn', 'cat', 1, 'score', 'bottom']]).map(x => x.cat);
      const condLe5 = SUITE_FILTERS.apply(SUITE.D._c46_eg, [['cond', 'cat', 'score', '<=', 5]]).map(x => x.cat);
      const condEq0 = SUITE_FILTERS.apply(SUITE.D._c46_eg, [['cond', 'cat', 'score', '=', 0]]).map(x => x.cat);
      const rngNum = SUITE_FILTERS.apply([{ cat: 'Blank', score: '' }, { cat: 'Null', score: null }, { cat: 'Zero', score: 0 }, { cat: 'Five', score: 5 }, { cat: 'Str5', score: '5' }], [['range', 'score', -10, 10]]).map(x => x.cat);
      const rngLex = SUITE_FILTERS.apply([{ cat: 'Str50', score: '50' }, { cat: 'Num5', score: 5 }], [['range', 'score', 1, 9]]).map(x => x.cat);
      // Negative top 1
      SUITE.adopt('_c46_en', 'EN', [{ field: 'cat', kind: 'dim', label: 'Cat' }, { field: 'score', kind: 'measure', label: 'Score', agg: 'mean' }], [{ cat: 'Missing', score: '' }, { cat: 'NegSmall', score: -5 }, { cat: 'NegBig', score: -50 }]);
      SUITE_APP.st.ds = '_c46_en';
      const top1Neg = SUITE_FILTERS.apply(SUITE.D._c46_en, [['topn', 'cat', 1, 'score', 'top']]).map(x => x.cat);
      // Stale cache after own dataset reload
      const cid = SUITE_OWN.adoptText('cat,val\nA,10\nB,20', 'c46_cache');
      SUITE_APP.st.ds = cid;
      const cacheT1 = SUITE_FILTERS.card(['range', 'val', 10, 15], 0).querySelector('svg title').textContent;
      SUITE_OWN.adoptText('cat,val\nA,100\nB,500', 'c46_cache');
      SUITE_APP.st.ds = cid;
      const cacheVals2 = SUITE.D[cid].map(x => x.val).sort((a, b) => a - b);
      const cacheT2 = SUITE_FILTERS.card(['range', 'val', 100, 300], 0).querySelector('svg title').textContent;
      // Aggregate calc div-by-zero empty flag
      SUITE_APP.st.ds = 'world';
      SUITE_SEM.put('calcs', [{ dataset: 'world', id: 'c46_divz', label: 'DivZero', kind: 'measure', expr: 'SUM([gdp_total]) / SUM(IF [region] = "Africa" THEN 0 ELSE [population] END)' }]);
      SUITE_SEM.prepare({ ds: 'world', viz: 'line', enc: { x: 'year', y: 'c46_divz', color: 'region' }, ext: {} });
      const f = SUITE.fieldOf('world', 'c46_divz');
      const divz = SUITE.kit.agg(SUITE.D.world.filter(x => x.year === 2020), ['region'], 'c46_divz', f.agg);
      const africaDivz = divz.find(g => g.key[0] === 'Africa');
      const europeDivz = divz.find(g => g.key[0] === 'Europe');
      SUITE_SEM.drop('calcs', 'c46_divz');
      // fields.js mini on all-null measure
      SUITE.adopt('_c46_allnull', 'AllNull', [{ field: 'cat', kind: 'dim', label: 'Cat' }, { field: 'm', kind: 'measure', label: 'M', agg: 'sum' }], [{ cat: 'A', m: '' }, { cat: 'B', m: '' }]);
      const miniTip = SUITE_FIELDS.mini(SUITE.fieldOf('_c46_allnull', 'm')).dataset.tip;
      SUITE_APP.st.ds = prevDs;
      SUITE_APP.paint();
      return { t0, t1, bot1, condLe5, condEq0, rngNum, rngLex, top1Neg, cacheT1, cacheT2, cacheVals2, africaEmpty: africaDivz && africaDivz.empty, europeEmpty: europeDivz && europeDivz.empty, miniTip };
    });
    ok(/50 to 100/.test(r.t0) && /50 to 100/.test(r.t1), 'C46-F03a filters.js valuesOf handles row-0 blank and undefined without crashing or pulling lo to 0 (' + r.t0 + ' | ' + r.t1 + ')');
    ok(r.bot1.join() === 'Low' && r.condLe5.length === 0 && r.condEq0.length === 0 && r.top1Neg.join() === 'NegSmall' && r.rngNum.join() === 'Zero,Five' && r.rngLex.join() === 'Num5',
      'C46-F03b topn, cond, and numeric range exclude all-blank/null/string groups (' + JSON.stringify({ bot1: r.bot1, condLe5: r.condLe5, condEq0: r.condEq0, top1Neg: r.top1Neg, rngNum: r.rngNum, rngLex: r.rngLex }) + ')');
    ok(/10 to 20/.test(r.cacheT1) && /100 to 500/.test(r.cacheT2) && r.cacheVals2.join() === '100,500', 'C46-F03c reloading an own dataset refreshes semantic BASE/LAST and filters.js valuesOf (' + r.cacheT1 + ' -> ' + r.cacheT2 + ')');
    ok(r.africaEmpty === true && r.europeEmpty === false && r.miniTip === 'No numeric values', 'C46-F03d aggregate calc div-by-zero marks group empty and fields.js mini handles all-blank measure cleanly');
  }

  // ---- F04: draw.bar & draw.table sort-before-slice, text-time sort, and full-population table calc
  {
    const r = await p.evaluate(() => {
      SUITE.adopt('_c46_tt', 'TT', [{ field: 'mo', kind: 'time', label: 'Month' }, { field: 'sales', kind: 'measure', label: 'Sales', agg: 'sum' }], [{ mo: '2025-03', sales: 30 }, { mo: '2025-01', sales: 10 }, { mo: '2025-02', sales: 20 }]);
      const sTt = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sTt, '_c46_tt', 'bar', { x: 'mo', y: 'sales' }, { W: 800, H: 400 });
      const ttOrder = [...sTt.querySelectorAll('rect.mk')].map(n => n.__info.filt[1]);

      const rows40 = [];
      for (let i = 1; i <= 40; i++) rows40.push({ dim: (i <= 10 ? 'A' : 'Z') + String(i).padStart(2, '0'), val: i * 10, alt: 1000 - i * 10 });
      SUITE.adopt('_c46_b40', 'B40', [{ field: 'dim', kind: 'dim', label: 'Dim' }, { field: 'val', kind: 'measure', label: 'Val', agg: 'sum' }, { field: 'alt', kind: 'measure', label: 'Alt', agg: 'mean' }], rows40);

      const sName = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sName, '_c46_b40', 'bar', { x: 'dim', y: 'val' }, { W: 800, H: 400, sort: 'name' });
      const nameFirst5 = [...sName.querySelectorAll('rect.mk')].map(n => n.__info.filt[1]).slice(0, 5);

      const sBy = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sBy, '_c46_b40', 'bar', { x: 'dim', y: 'val' }, { W: 800, H: 400, sort: 'by:alt:desc' });
      const byFirst5 = [...sBy.querySelectorAll('rect.mk')].map(n => n.__info.filt[1]).slice(0, 5);

      const prevDs = SUITE_APP.st.ds, prevViz = SUITE_APP.st.viz;
      SUITE_APP.st.ds = '_c46_b40'; SUITE_APP.st.viz = 'bar'; SUITE_APP.st.ext.calc = 'pct';
      const sPct = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sPct, '_c46_b40', 'bar', { x: 'dim', y: 'val' }, { W: 800, H: 400, view: SUITE_VIEWS.opts() });
      const pctBars = [...sPct.querySelectorAll('rect.mk')].map(n => n.__info.v);
      SUITE_APP.st.viz = 'table';
      const sTabPct = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sTabPct, '_c46_b40', 'table', { x: 'dim', y: 'val' }, { W: 800, H: 400, view: SUITE_VIEWS.opts() });
      const tabTop1 = sTabPct.querySelector('rect.mk').__info.v;
      delete SUITE_APP.st.ext.calc; SUITE_APP.st.ds = prevDs; SUITE_APP.st.viz = prevViz;
      return {
        ttOrder,
        nameFirst5,
        byFirst5,
        barTop1: +pctBars[0].toFixed(2),
        barSum30: +pctBars.reduce((a, b) => a + b, 0).toFixed(2),
        tabTop1: +tabTop1.toFixed(2)
      };
    });
    ok(r.ttOrder.join() === '2025-01,2025-02,2025-03', 'C46-F04a bar sorts text time axis chronologically (' + r.ttOrder.join(', ') + ')');
    ok(r.nameFirst5.join() === 'A01,A02,A03,A04,A05' && r.byFirst5.join() === 'A01,A02,A03,A04,A05', 'C46-F04b bar sorts by name and by another field across all categories before slicing to 30 (' + r.nameFirst5.join(',') + ')');
    ok(Math.abs(r.barTop1 - 4.88) < 0.02 && Math.abs(r.barSum30 - 93.29) < 0.05 && Math.abs(r.tabTop1 - 4.88) < 0.02, 'C46-F04c bar and table Percent of Total divide by full population before slicing (' + JSON.stringify({ barTop1: r.barTop1, barSum30: r.barSum30, tabTop1: r.tabTop1 }) + ')');
  }

  // ---- F05: Formula functions & chart edge cases
  {
    const r = await p.evaluate(() => {
      SUITE_APP.st.ds = 'world';
      const tests = [
        ['c46_r0', 'RIGHT("hello", 0)'],
        ['c46_lneg', 'LEFT("hello", -1)'],
        ['c46_rneg', 'RIGHT("hello", -1)'],
        ['c46_mid0', 'MID("hello", 0, 2)'],
        ['c46_r2', 'RIGHT("hello", 2)'],
        ['c46_l2', 'LEFT("hello", 2)'],
        ['c46_m23', 'MID("hello", 2, 3)'],
        ['c46_cws', '"2024" + " "'],
        ['c46_add', '10 + 5']
      ];
      tests.forEach(([id, expr]) => SUITE_SEM.put('calcs', [{ dataset: 'world', id, label: id, kind: 'auto', expr }]));
      SUITE_SEM.prepare({ ds: 'world', viz: 'bar', enc: { x: 'region', y: 'population' }, ext: {} });
      const row0 = SUITE.D.world[0], got = {};
      tests.forEach(([id]) => { got[id] = row0[id]; SUITE_SEM.drop('calcs', id); });
      SUITE_SEM.prepare({ ds: 'world', viz: 'bar', enc: { x: 'region', y: 'population' }, ext: {} });

      // Treemap zero total & mixed negative -> no NaN attributes, skips non-positive tiles
      SUITE.adopt('_c46_zero', 'Zero', [{ field: 'l1', kind: 'level', label: 'L1' }, { field: 'v', kind: 'measure', label: 'V', agg: 'sum' }], [{ l1: 'A', v: 0 }, { l1: 'B', v: 0 }]);
      const sTm = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sTm, '_c46_zero', 'treemap', { levels: 'l1', y: 'v' }, { W: 800, H: 400 });
      const tmHasNaN = /NaN/.test(sTm.innerHTML);
      SUITE.adopt('_c46_tmmix', 'TmMix', [{ field: 'l1', kind: 'level', label: 'L1' }, { field: 'v', kind: 'measure', label: 'V', agg: 'sum' }], [{ l1: 'Pos', v: 10 }, { l1: 'Neg', v: -5 }]);
      const sTmMix = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sTmMix, '_c46_tmmix', 'treemap', { levels: 'l1', y: 'v' }, { W: 800, H: 400 });
      const tmMixMarks = sTmMix.querySelectorAll('rect.mk').length;

      // Table negative value -> non-negative rect width
      SUITE.adopt('_c46_neg', 'Neg', [{ field: 'cat', kind: 'dim', label: 'Cat' }, { field: 'v', kind: 'measure', label: 'V', agg: 'sum' }], [{ cat: 'Loss', v: -40 }, { cat: 'Gain', v: 80 }]);
      const sTb = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sTb, '_c46_neg', 'table', { x: 'cat', y: 'v' }, { W: 800, H: 400 });
      const tbWidths = [...sTb.querySelectorAll('rect.mk')].map(n => +n.getAttribute('width'));

      // Area empty time -> safe message, 0 path marks, no NaN
      SUITE.adopt('_c46_nt', 'NT', [{ field: 'yr', kind: 'time', label: 'Yr' }, { field: 'cat', kind: 'dim', label: 'Cat' }, { field: 'v', kind: 'measure', label: 'V', agg: 'sum' }], [{ yr: '', cat: 'A', v: 10 }]);
      const sAr = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sAr, '_c46_nt', 'area', { x: 'yr', y: 'v', color: 'cat' }, { W: 800, H: 400 });
      const arHasNaN = /NaN|Infinity/.test(sAr.innerHTML);
      const arPaths = sAr.querySelectorAll('path.mk').length;
      const arMsg = /No values/.test(sAr.textContent);

      // Combo skips empty m2 point & respects sort
      SUITE.adopt('_c46_cb', 'CB', [{ field: 'cat', kind: 'dim', label: 'Cat' }, { field: 'm1', kind: 'measure', label: 'M1', agg: 'sum' }, { field: 'm2', kind: 'measure', label: 'M2', agg: 'mean' }], [{ cat: 'Z', m1: 10, m2: 5 }, { cat: 'A', m1: 20, m2: '' }, { cat: 'M', m1: 30, m2: 15 }]);
      const sCb = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      SUITE.render(sCb, '_c46_cb', 'combo', { x: 'cat', y: 'm1', y2: 'm2' }, { W: 800, H: 400, sort: 'name' });
      const cbOrder = [...sCb.querySelectorAll('rect.mk')].map(n => n.__info.filt[1]);
      const cbDots = [...sCb.querySelectorAll('circle.mk')].map(n => n.__info.filt[1]);

      return { got, tmHasNaN, tmMixMarks, tbWidths, arHasNaN, arPaths, arMsg, cbOrder, cbDots };
    });
    ok(r.got.c46_r0 === '' && r.got.c46_lneg === '' && r.got.c46_rneg === '' && r.got.c46_mid0 === 'he' && r.got.c46_r2 === 'lo' && r.got.c46_l2 === 'he' && r.got.c46_m23 === 'ell' && r.got.c46_cws === '2024 ' && r.got.c46_add === 15,
      'C46-F05a RIGHT/LEFT/MID boundary args and whitespace string concatenation return exact values (' + JSON.stringify(r.got) + ')');
    ok(!r.tmHasNaN && r.tmMixMarks === 1 && r.tbWidths.every(w => w >= 0) && !r.arHasNaN && r.arPaths === 0 && r.arMsg && r.cbOrder.join() === 'A,M,Z' && r.cbDots.join() === 'M,Z',
      'C46-F05b treemap zero/mixed, table negative width, area empty time, and combo sort/empty-m2 render cleanly (' + JSON.stringify({ tmHasNaN: r.tmHasNaN, tmMixMarks: r.tmMixMarks, tbWidths: r.tbWidths, arHasNaN: r.arHasNaN, arPaths: r.arPaths, arMsg: r.arMsg, cbOrder: r.cbOrder, cbDots: r.cbDots }) + ')');
  }

  // ---- F06: objects.js Index.names vs follow & security.js prototype attrs
  {
    const r = await p.evaluate(() => {
      const O = SUITE_OBJ;
      const I = O.Index([
        ['kind:thing', 'label', 'Thing', 'supplied'],
        ['rel:r1', 'meaning', 'r1', 'supplied'], ['rel:r1', 'inverse', 'back', 'supplied'],
        ['rel:r2', 'meaning', 'r2', 'supplied'], ['rel:r2', 'inverse', 'back', 'supplied'],
        ['thing:a', 'r1', 'thing:b', 'supplied'],
        ['thing:a', 'r2', 'thing:b', 'supplied'],
      ]);
      const names = I.names('thing:b'), follow = I.follow('thing:b', 'back');
      return {
        namesBack: names.back,
        followLen: follow.length,
        attrToString: SUITE_SECURITY.attr('toString') === undefined,
        attrConstructor: SUITE_SECURITY.attr('constructor') === undefined
      };
    });
    ok(r.namesBack === r.followLen && r.followLen === 1 && r.attrToString && r.attrConstructor,
      'C46-F06 objects.js Index.names matches follow length and security.js hides Object.prototype keys (' + JSON.stringify(r) + ')');
  }

  // ---- R4 review fixes: R1 (empty aggregate rank parity + genuine zero), R2/C1 (null color category no double-count),
  //      R3 (combo calc units scoped to calculated primary marks; secondary retains its own units on right axis & tooltips),
  //      R4 (combo reuses bar field sort before calc/slicing)
  {
    const r = await p.evaluate(() => {
      const S = SUITE, A = SUITE_APP.st, prevDs = A.ds, prevViz = A.viz, prevCalc = A.ext.calc, prevTip = A.ext.tip ? Object.assign({}, A.ext.tip) : null;
      const show = (id, rows, color, calc, viz = 'bar') => {
        S.adopt(id, id, [{ field: 'x', kind: 'dim', label: 'X' }, { field: 'g', kind: 'dim', label: 'G' }, { field: 'v', kind: 'measure', label: 'V', agg: 'sum' }], rows);
        A.ds = id; A.viz = viz; A.ext.calc = calc;
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        S.render(svg, id, viz, { x: 'x', y: 'v', ...(color ? { color: 'g' } : {}) }, { W: 800, H: 400, ...(calc ? { view: SUITE_VIEWS.opts() } : {}) });
        return [...svg.querySelectorAll('rect.mk')].map(n => ({
          k: n.__info.filt[1], v: n.__info.v, n: n.__info.rows.length, y: +(+n.getAttribute('y')).toFixed(2), say: n.__info.say
        }));
      };
      // R1: empty aggregate excluded from rank in bar, table, and combo; genuine zero preserved
      const blanks = [{ x: 'A', v: null, w: 999 }, { x: 'B', v: -5, w: 500 }, { x: 'C', v: 10, w: 250 }];
      const withZero = [{ x: 'A', v: null }, { x: 'Z', v: 0 }, { x: 'B', v: -5 }, { x: 'C', v: 10 }];
      const r1Bar = show('_c46_r1b', blanks, false, 'rank', 'bar');
      const r1Tbl = show('_c46_r1t', blanks, false, 'rank', 'table');
      const r1BarZ = show('_c46_r1bz', withZero, false, 'rank', 'bar');
      const r1TblZ = show('_c46_r1tz', withZero, false, 'rank', 'table');
      S.adopt('_c46_r1c', 'R1C', [{ field: 'x', kind: 'dim', label: 'X' }, { field: 'v', kind: 'measure', label: 'V', agg: 'sum' }, { field: 'w', kind: 'measure', label: 'W', agg: 'sum' }], blanks);
      A.ds = '_c46_r1c'; A.viz = 'combo'; A.ext.calc = 'rank';
      const sR1Cb = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      S.render(sR1Cb, '_c46_r1c', 'combo', { x: 'x', y: 'v', y2: 'w' }, { W: 800, H: 400, view: SUITE_VIEWS.opts() });
      const r1Cb = [...sR1Cb.querySelectorAll('rect.mk')].map(n => n.__info.filt[1] + '=' + n.__info.v);

      // R2 + C1 control: null color category must not absorb other color rows; matches Blue/Red control geometry
      const r2Null = show('_c46_r2n', [{ x: 'A', g: null, v: 5 }, { x: 'A', g: 'Red', v: 7 }], true, null, 'bar');
      const c1Ctrl = show('_c46_c1c', [{ x: 'A', g: 'Blue', v: 5 }, { x: 'A', g: 'Red', v: 7 }], true, null, 'bar');
      // Crosstab null column category must not double-count rows either
      S.adopt('_c46_r2xt', 'R2XT', [{ field: 'x', kind: 'dim', label: 'X' }, { field: 'g', kind: 'dim', label: 'G' }, { field: 'v', kind: 'measure', label: 'V', agg: 'sum' }], [{ x: 'A', g: null, v: 5 }, { x: 'A', g: 'Red', v: 7 }]);
      const sXtNull = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      S.render(sXtNull, '_c46_r2xt', 'crosstab', { rows: 'x', cols: 'g', y: 'v' }, { W: 800, H: 400 });
      const xtNullVals = [...sXtNull.querySelectorAll('rect.mk')].map(n => n.__info.v).sort((a, b) => a - b);

      // R3 + R4: combo pct on v with sort by:w:desc; secondary w keeps raw units on right axis & tooltips (and custom tooltip)
      S.adopt('_c46_r34', 'R34', [
        { field: 'x', kind: 'dim', label: 'X' },
        { field: 'v', kind: 'measure', label: 'v', agg: 'sum' },
        { field: 'w', kind: 'measure', label: 'w', agg: 'sum' }
      ], [{ x: 'A', v: 3, w: 250 }, { x: 'B', v: 1, w: 500 }]);
      A.ds = '_c46_r34'; A.viz = 'combo'; A.ext.calc = 'pct';
      const sCb = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      S.render(sCb, '_c46_r34', 'combo', { x: 'x', y: 'v', y2: 'w' }, { W: 800, H: 400, sort: 'by:w:desc', view: SUITE_VIEWS.opts() });
      const cbBars = [...sCb.querySelectorAll('rect.mk')].map(n => ({ k: n.__info.filt[1], say: n.__info.say }));
      const cbDots = [...sCb.querySelectorAll('circle.mk')].map(n => ({ k: n.__info.filt[1], say: n.__info.say, info: n.__info }));
      const cbRightTicks = [...sCb.querySelectorAll('.axr2')].map(n => n.textContent);
      const cbLeftTicks = [...sCb.querySelectorAll('.ax:not(.axr) text')].map(n => n.textContent);
      A.ext.tip = Object.assign({}, A.ext.tip || {}, { combo: '<name>: <value> | <w>' });
      const tipBar = SUITE_VIEWS.tipText(sCb.querySelector('rect.mk').__info);
      const tipDot = SUITE_VIEWS.tipText(cbDots[0].info);

      // R4 >24 categories: combo sorts by w descending across full population before slicing to 24
      const rows30 = [];
      for (let i = 1; i <= 30; i++) rows30.push({ x: 'K' + String(i).padStart(2, '0'), v: i, w: 1000 - i * 10 });
      S.adopt('_c46_r4_30', 'R430', [
        { field: 'x', kind: 'dim', label: 'X' },
        { field: 'v', kind: 'measure', label: 'v', agg: 'sum' },
        { field: 'w', kind: 'measure', label: 'w', agg: 'sum' }
      ], rows30);
      A.ds = '_c46_r4_30'; A.viz = 'combo'; delete A.ext.calc;
      const sCb30 = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      S.render(sCb30, '_c46_r4_30', 'combo', { x: 'x', y: 'v', y2: 'w' }, { W: 800, H: 400, sort: 'by:w:desc', view: SUITE_VIEWS.opts() });
      const cb30First3 = [...sCb30.querySelectorAll('rect.mk')].slice(0, 3).map(n => n.__info.filt[1]);

      if (prevCalc === undefined) delete A.ext.calc; else A.ext.calc = prevCalc;
      if (prevTip) A.ext.tip = prevTip; else delete A.ext.tip;
      A.ds = prevDs; A.viz = prevViz;
      SUITE_VIEWS.opts();
      SUITE_APP.paint();
      return {
        r1Bar: r1Bar.map(x => x.k + '=' + x.v),
        r1Tbl: r1Tbl.map(x => x.k + '=' + x.v),
        r1Cb,
        r1BarZ: r1BarZ.map(x => x.k + '=' + x.v),
        r1TblZ: r1TblZ.map(x => x.k + '=' + x.v),
        r2Null: r2Null.map(x => [x.v, x.n, x.y]),
        c1Ctrl: c1Ctrl.map(x => [x.v, x.n, x.y]),
        xtNullVals,
        cbBars,
        cbDots: cbDots.map(x => ({ k: x.k, say: x.say })),
        cbRightTicks,
        cbLeftHasPct: cbLeftTicks.some(t => /%/.test(t)),
        tipBar,
        tipDot,
        cb30First3
      };
    });
    ok(r.r1Bar.join() === 'C=1,B=2' && r.r1Tbl.join() === 'C=1,B=2' && r.r1Cb.join() === 'C=1,B=2' && r.r1BarZ.join() === 'C=1,Z=2,B=3' && r.r1TblZ.join() === 'C=1,Z=2,B=3',
      'C46-R1 bar, table, and combo exclude empty aggregates from rank and agree while preserving genuine zero (' + JSON.stringify({ bar: r.r1Bar, tbl: r.r1Tbl, cb: r.r1Cb, barZ: r.r1BarZ, tblZ: r.r1TblZ }) + ')');
    ok(JSON.stringify(r.r2Null) === JSON.stringify(r.c1Ctrl) && r.r2Null.length === 2 && r.r2Null[0][0] === 5 && r.r2Null[1][0] === 7 && r.r2Null[1][2] === 56 && r.xtNullVals.join() === '5,7',
      'C46-R2 null color category contributes each row once and matches Blue/Red C1 control (and crosstab null column) (' + JSON.stringify({ null: r.r2Null, ctrl: r.c1Ctrl, xt: r.xtNullVals }) + ')');
    ok(r.cbLeftHasPct && r.cbRightTicks.every(t => !/%/.test(t)) && r.cbRightTicks.includes('500') && r.cbBars[0].say === 'B: 25.0% v, 500 w' && r.cbBars[1].say === 'A: 75.0% v, 250 w' && r.cbDots[0].say === 'B: 500 w' && r.cbDots[1].say === 'A: 250 w' && !/500\.0%/.test(r.tipBar) && /500/.test(r.tipBar) && !/%/.test(r.tipDot) && /500/.test(r.tipDot),
      'C46-R3 combo pct scopes % to calculated primary marks while secondary w retains raw units on right axis and tooltips (' + JSON.stringify({ bars: r.cbBars, dots: r.cbDots, right: r.cbRightTicks, tipBar: r.tipBar, tipDot: r.tipDot }) + ')');
    ok(r.cbBars.map(x => x.k).join() === 'B,A' && r.cbDots.map(x => x.k).join() === 'B,A' && r.cb30First3.join() === 'K01,K02,K03',
      'C46-R4 combo applies by:<field>:desc sort across full population before calc and slicing (' + JSON.stringify({ order: r.cbBars.map(x => x.k), first3: r.cb30First3 }) + ')');
  }

  ok(errs.length === 0, 'C46-ERR no page errors' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
};

if (require.main === module) {
  const { chromium } = require('playwright');
  let fails = 0;
  (async () => {
    const b = await chromium.launch();
    const p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
    const errs = [];
    p.on('pageerror', e => errs.push(e.message));
    const SU = 'file://' + path.resolve(__dirname) + '/suite.html';
    const settle = n => p.waitForTimeout(n || 200);
    const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
    await module.exports(p, ok, async q => { await p.goto(SU + q); await settle(450); await p.evaluate(() => document.body.classList.remove('menu-on')); await p.mouse.move(700, 600); }, settle, errs);
    await b.close();
    console.log(fails ? fails + ' FAILED' : 'ALL PASS');
    process.exit(fails);
  })();
}
