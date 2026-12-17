// One object concept (objects-spec fork): OBJS-01 to OBJS-14. The suite's per-feature row files are gone; every table
// the code reads is drawn from objects of one row shape that passed the kernel's gate, behaviours come with kinds,
// a person's own model rows and the page's state are object rows too, and the objects view draws each one's graph.
// Called from test_suite.js; also runs alone: node test_objs.js
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
module.exports = async function (p, ok, go, settle, errs) {
  const before = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', '..', 'proposals', 'objects-spec', 'before_tables.json'), 'utf8'));
  await go('?ds=world&viz=bar');

  ok(await p.evaluate(() => SUITE.hooks.aggs.countd([1, '1', 1, null].map(v => ({ v })), 'v') === 2),
    'COUNTD keeps numbers distinct from text and skips nulls');

  const intake = await p.evaluate(() => {
    const { SP, X, Index, resolver, gate } = SUITE_OBJ, res = resolver(X);
    const groups = SP.groups.project(X).slice(0, 2), label = groups[1].label;
    groups[0].label = '';
    const back = SP.groups.project(Index(SP.groups.transpose(groups, 'supplied', res), X));
    groups[0].label = 'different';
    const errors = gate(SP.groups.transpose(groups, 'supplied', res));
    const clear = { dataset: 'world', field: 'region' };
    const meta = SP.field_meta.project(Index(SP.field_meta.transpose([clear], 'supplied', res), X));
    return [back.length === 2 && back.every(r => r.label === label && r.field === groups[1].field),
      errors.some(e => e.includes('two values for label')), meta.length === 1 && meta[0].field === clear.field && !meta[0].type];
  });
  ok(intake.every(Boolean), 'AG-13 late parent facts, conflicting labels and explicit metadata clears ' + intake);

  // OBJS-01: every table the code read from a per-feature file at master c7252f3 is drawn back from the objects
  const LATER = ['groovy-song', 'journeys-steps'];   /* datasets added after master by other modules' intake recipes (recipe:datasets-groovy, recipe:datasets-journeys) */
  const cmp = await p.evaluate(([B, LATER]) => {
    const R = SUITE.R, SP = SUITE_OBJ.SP, unordered = { field_meta: 1, direct: 1, selection: 1, holders: 1 }, out = { diff: [], tables: 0, rows: 0, known: [] };
    for (const t of Object.keys(B).filter(t => t !== 'holders' && t !== 'drill')) {   /* level two: no holder table at all (OBJS-05 checks what it said); drill pairs are hierarchies (OBJS2-03) */
      const a = B[t], b = R[t]; out.tables++; if (!b) { out.diff.push(t + ' missing'); continue; }
      const keys = [...new Set(a.flatMap(r => Object.keys(r)))].filter(k => k !== 'null');
      const norm = rows => rows.map(r => JSON.stringify(keys.map(k => [k, r[k] == null ? '' : String(r[k])])));
      // left out: what the page adds at run time (semantic.js's derived fields, the connections dataset fields.js adopts)
      // and the two behaviours and one menu item this fork adds on purpose (Every object; a field as an object)
      // and the datasets other modules hand the suite after master through their own intake recipes (Groovy's song, the patient journeys)
      const added = r => LATER.includes(t === 'datasets' ? r.id : r.dataset) || r.sem || r.dataset === '_links' || r.id === '_links' || (t === 'hierarchies' && SUITE_OBJ.originOf(SUITE_OBJ.X.by[r._e][0]).origin === 'inherited') || /^(objects|objof)$/.test(r.id || r.behavior || (t === 'menu' ? r.do : '') || '');
      let x = norm(a), y = norm(b.filter(r => !added(r)));
      if (unordered[t]) { x.sort(); y.sort(); }
      else if (SP[t] && SP[t].each) { const by = (rows, k) => { const g = {}, o = []; rows.forEach((r, i) => { const q = JSON.parse(r)[0][1]; if (!g[q]) { g[q] = []; o.push(q); } g[q].push(r); }); return o.flatMap(q => g[q]); }; x = by(x); y = by(y); }
      out.rows += x.length;
      if (x.length !== y.length) { out.diff.push(t + ' ' + x.length + ' vs ' + y.length); continue; }
      x.forEach((r, i) => { if (r !== y[i]) (t === 'behaviors' && /dsswitch/.test(r) ? out.known : out.diff).push(t + '#' + i); });
    }
    return out;
  }, [before, LATER]);
  ok(cmp.diff.length === 0 && cmp.tables === 48 && cmp.known.length === 1, 'OBJS-01 all ' + cmp.tables + ' tables (besides holders and drill) the code read at master (' + cmp.rows + ' rows) are drawn back from the objects, equal row for row (leaving out the two behaviours and the menu item this fork adds, and the drill paths level two takes in as hierarchies); the one difference is the dsswitch about, which the old file cut at an unquoted comma' + (cmp.diff.length ? ': ' + cmp.diff.slice(0, 6).join(', ') : ''));

  // OBJS-02: the objects passed the gate and the kernel, and every attribute has a dictionary entry
  const rc = await p.evaluate(() => { const X = SUITE_OBJ.X, rc = SUITE_OBJ.receipt, terms = new Set(X.order.filter(e => e.startsWith('term:')).map(e => e.slice(5)));
    const seed = ['meaning', 'type', 'unit', 'allowed', 'blank_meaning', 'owner', 'grain', 'period_anchor'];
    const no = [...new Set(X.rows.filter(r => !terms.has(r[1]) && !(r[1] in X.rel) && !(r[0].startsWith('term:') && seed.includes(r[1]))).map(r => r[1]))];
    const kinds = new Set(X.order.filter(e => e.startsWith('kind:'))), nokind = X.order.filter(e => !kinds.has(SUITE_OBJ.kindOf(e)));
    return { rc, no, nokind, rows: X.rows.length, objects: X.order.length }; });
  ok(rc.rc.gate.length === 0 && /admitted, 0 held/.test(rc.rc.dictionary) && /admitted, 0 held/.test(rc.rc.objects) && rc.rc.readback === 'equal' && rc.no.length === 0 && rc.nokind.length === 0,
    'OBJS-02 ' + rc.objects + ' objects in ' + rc.rows + ' rows of one shape passed the gate (C3, C5) and the kernel (' + rc.rc.dictionary + '; ' + rc.rc.objects + '), read back equal; every attribute has a term or rel and every object a declared kind' + (rc.no.length ? ' missing: ' + rc.no.join(',') : ''));

  // OBJS-03: the gate is a check that can fail: each known-bad input is refused (spec 13.3)
  let st = ''; try { st = execFileSync('python3', [path.join(__dirname, 'objects_lib.py'), '--selftest'], { encoding: 'utf8' }); } catch (e) { st = 'FAILED ' + (e.stdout || '') + e.message; }
  ok(/^PASS the clean base/m.test(st) && (st.match(/^PASS refuses/mg) || []).length === 20 && !/FAIL/.test(st), 'OBJS-03 the objects gate refuses all 19 known-bad inputs (no term, undeclared kind, dangling relationship, isa cycle, two containers, containment loop, an origin outside the spec, two values for a one-value word, an empty name, a repeated fact, two types on one word, a wrong-kind target, a bare id, a non-kind using isa, rel missing meaning, rel missing inverse, duplicate rel row, user edge: namespace collision, dangling field: under default args) and passes the clean base');

  // OBJS-04: the per-feature files are gone; rows/ keeps objects.csv, vocabularies kept wide on purpose and the data thread's exports
  const gone = ['calcs', 'hierarchies', 'groups', 'sets', 'bins', 'params', 'aliases', 'field_meta', 'model_filters', 'sources', 'relations', 'contexts', 'security', 'users', 'behaviors', 'holders', 'selection', 'direct', 'needs', 'likely', 'quickbar', 'keys', 'quickfilters', 'tablecalcs', 'datasets', 'fields', 'viz'];
  const left = gone.filter(f => fs.existsSync(path.join(__dirname, 'rows', f + '.csv')));
  const recipes = await p.evaluate(() => SUITE_OBJ.X.order.filter(e => e.startsWith('recipe:')).map(e => [e, SUITE_OBJ.X.one(e, 'kept_as')]));
  ok(left.length === 0 && fs.existsSync(path.join(__dirname, 'rows', 'objects.csv')) && recipes.filter(r => r[1] === 'convert').length === 27,
    'OBJS-04 the ' + gone.length + ' per-feature files are converted into rows/objects.csv and deleted; ' + recipes.filter(r => r[1] === 'wide').length + ' vocabularies stay wide on purpose and ' + recipes.filter(r => r[1] === 'intake').length + ' exports are intake, each read through a spin-off backwards' + (left.length ? ' still there: ' + left : ''));

  // OBJS-05: behaviours come with kinds: what holders.csv listed one pair at a time, each kind now has through on rows and isa, with no holder table
  const hb = await p.evaluate(B => { const O = SUITE_OBJ, onRows = O.X.rows.filter(r => r[1] === 'on' && r[0].startsWith('behavior:')).length;
    /* the old menus gave an object of each kind the behaviours of these holder tokens */
    const TOK = { 'kind:field': ['data'], 'kind:folder': ['group'], 'kind:fn': ['fn:*'], 'kind:setmark': ['sem:setmark'] };
    ['calc', 'set', 'bin', 'group'].forEach(t => { TOK['kind:' + t] = ['data', 'data:' + t]; }); ['smooth', 'cluster'].forEach(t => { TOK['kind:' + t] = ['fn:*', 'fn:' + t]; });
    Object.keys(O.surface).forEach(s => { TOK[O.surface[s]] = ['shape:' + s]; });
    const diff = [], pairs = Object.keys(TOK).map(k => { const want = new Set(B.holders.filter(h => TOK[k].includes(h.holder.trim())).map(h => h.behavior));
      const got = new Set(O.behaviors(k).map(x => x.behavior.slice(9)).filter(b => !/^(objects|objof)$/.test(b)));
      if (want.size !== got.size || [...want].some(b => !got.has(b))) diff.push(k + ' ' + [...want].filter(b => !got.has(b)).concat([...got].filter(b => !want.has(b)).map(b => '+' + b)).slice(0, 4).join(','));
      return got.size; }).reduce((s, n) => s + n, 0);
    return { diff, kinds: Object.keys(TOK).length, onRows, pairs, holder: O.X.rows.filter(r => r[1] === 'holder').length, R: 'holders' in SUITE.R }; }, before);
  ok(hb.diff.length === 0 && hb.holder === 0 && !hb.R && hb.onRows < hb.pairs, 'OBJS-05 every one of ' + hb.kinds + ' kinds the menus open has exactly the behaviours holders.csv gave it, from ' + hb.onRows + ' on rows through isa (' + hb.pairs + ' kind-behaviour pairs); no holder table or holder token is left' + (hb.diff.length ? ': ' + hb.diff.join(' | ') : ''));

  // OBJS-06: a calculation has its own kind's behaviours and inherits every behaviour of its parents; a new one on a parent reaches every child
  const inh = await p.evaluate(() => { const O = SUITE_OBJ, bs = O.behaviors('calc:world/gdp_total'), field = O.X.order.filter(b => b.startsWith('behavior:') && O.X.all(b, 'on').includes('kind:field'));
    const below = O.of('kind').filter(k => O.ancestors(k).includes('kind:derived')).sort();
    return { own: bs.filter(b => b.origin === 'supplied' && b.from === 'kind:calc').length, inh: bs.filter(b => b.origin === 'inherited').length, allField: field.every(b => bs.some(x => x.behavior === b && x.origin === 'inherited' && x.from === 'kind:field')), toks: below }; });
  ok(inh.own > 0 && inh.allField && inh.toks.join() === 'kind:bin,kind:calc,kind:group,kind:set', 'OBJS-06 a calculation has ' + inh.own + ' behaviours from its own kind and inherits ' + inh.inh + ' (every one on kind:field, marked inherited); one on row on kind:derived reaches ' + inh.toks.join(', ') + ' at once');

  // OBJS-07: what a person makes is kept as object rows (the spin-off read backwards), and drawn back the same way
  const pm = await p.evaluate(() => { const S = SUITE_SEM; localStorage.removeItem('suite.custom.world'); SUITE_FIELDS.save && 0;
    S.put('calcs', [{ dataset: 'world', id: 'twice_pop', label: 'Twice the people', kind: 'measure', expr: '[population] * 2', format: '', agg: 'sum', folder: '', about: 'Mine' }]);
    S.put('groups', [{ dataset: 'world', id: 'halves', label: 'Halves', field: 'region', group: 'East', values: 'Asia|Europe', other: '' }, { dataset: 'world', id: 'halves', label: 'Halves', field: 'region', group: 'West', values: 'Americas', other: '' }]);
    const C = JSON.parse(localStorage.getItem('suite.custom.world')), calc = C.sem.calcs, grp = C.sem.groups;
    const shape = calc.every(r => Array.isArray(r) && r.length === 4) && calc.some(r => r[0] === 'calc:world/twice_pop' && r[1] === 'in' && r[2] === 'dataset:world');
    const nest = grp.some(r => r[0] === 'bucket:world/halves/East' && r[1] === 'in' && r[2] === 'group:world/halves') && grp.some(r => r[0] === 'group:world/halves' && r[1] === 'reads' && r[2] === 'field:world/region');
    const back = S.model('calcs').some(r => r.id === 'twice_pop' && r.expr === '[population] * 2') && S.model('groups').filter(r => r.id === 'halves').length === 2;
    S.drop('calcs', 'twice_pop'); S.drop('groups', 'halves');
    const gone = !S.model('calcs').some(r => r.id === 'twice_pop') && JSON.parse(localStorage.getItem('suite.custom.world')).sem.groups.length === 0;
    const C2 = JSON.parse(localStorage.getItem('suite.custom.world')); C2.sem.aliases = [{ dataset: 'world', field: 'region', value: 'Asia', alias: 'The East' }]; localStorage.setItem('suite.custom.world', JSON.stringify(C2));
    const old = S.model('aliases', 'world').some(r => r.value === 'Asia' && r.alias === 'The East'); localStorage.removeItem('suite.custom.world');
    return { shape, nest, back, gone, old }; });
  ok(pm.shape && pm.nest && pm.back && pm.gone && pm.old, 'OBJS-07 a person\'s calculation and groups are stored as object rows (the group holds its buckets, reads its field), drawn back by the same spin-off, deleted whole, and a wide row saved before this fork is still read ' + JSON.stringify(pm));

  // OBJS-08: the page's state is objects too: sheets on a dashboard, lines on the view, the board; rows and back, nothing lost
  await go('?ds=world&viz=bar'); await p.evaluate(() => { SUITE_ACTIONS.DO.refavg && SUITE_ACTIONS.DO.refavg({}); }); await settle(200);
  await p.evaluate(() => { SUITE_ACTIONS.DO.dashnew && SUITE_ACTIONS.DO.dashnew({}); }); await settle(300);
  const ps = await p.evaluate(() => { const st = SUITE_APP.st, rows = SUITE_OBJ.ofState(st), back = SUITE_OBJ.toState(rows);
    const want = JSON.parse(JSON.stringify({ ds: st.ds, viz: st.viz, enc: st.enc, filters: st.filters, year: st.year, sort: st.sort, ext: st.ext }));
    const I = SUITE_OBJ.Index(rows, SUITE_OBJ.X), sheets = I.order.filter(e => e.startsWith('sheet:')), dash = I.order.filter(e => e.startsWith('dashboard:'));
    return { same: JSON.stringify(back) === JSON.stringify(want), rows: rows.length, sheets: sheets.length, dash: dash.length, nested: sheets.every(s => SUITE_OBJ.chain(s, I).includes(dash[0])), uses: rows.filter(r => r[1] === 'uses_field').length }; });
  ok(ps.same && ps.sheets >= 2 && ps.dash === 1 && ps.nested && ps.uses > 0, 'OBJS-08 the page state becomes ' + ps.rows + ' object rows (a dashboard holding ' + ps.sheets + ' sheets, each pointing at the fields on its shelves) and comes back from them exactly');

  // OBJS-09: the objects view: every object with its own little graph, kinds nested by isa, the nesting doll on a group's bucket
  await go('?ds=world&viz=bar'); await p.evaluate(() => document.body.classList.add('menu-on'));
  await p.locator('#menubar .mbtn', { hasText: 'Data' }).click(); await settle(150);
  await p.locator('#menubar .mitem', { hasText: 'Every object' }).click(); await settle(400);
  const ov = await p.evaluate(() => ({ cards: document.querySelectorAll('#objdlg .ocard').length, svgs: document.querySelectorAll('#objdlg .ocard svg.otiny').length,
    nested: (() => { const k = [...document.querySelectorAll('#objdlg .okind')].map(b => [b.dataset.kind, parseInt(b.style.paddingLeft)]); const f = k.find(x => x[0] === 'kind:field'), d = k.find(x => x[0] === 'kind:derived'), c = k.find(x => x[0] === 'kind:calc'); return f && d && c && f[1] < d[1] && d[1] < c[1]; })() }));
  await p.evaluate(() => SUITE_OBJVIEW.open('bucket:world/old_new/Old World')); await settle(300);
  const doll = await p.evaluate(() => ({ rings: document.querySelectorAll('#objdlg .odetail svg .oring').length, chain: document.querySelector('#objdlg .onest').textContent }));
  ok(ov.cards >= 60 && ov.svgs === ov.cards && ov.nested && doll.rings === 2 && /World health and wealth › Old and New World › Old World/.test(doll.chain),
    'OBJS-09 Data › Every object shows ' + ov.cards + ' objects each with its own little graph, kinds nested by isa (field ⊃ derived ⊃ calc), and a bucket drawn as a doll in two rings: ' + doll.chain);

  // OBJS-10: the little graph is read from rows: lines out are the object's relationship rows, rings its containers, inferred lines dashed
  await p.evaluate(() => SUITE_OBJVIEW.open('calc:world/life_vs_region')); await settle(300);
  const tg = await p.evaluate(() => { const X = SUITE_OBJ.X, e = 'calc:world/life_vs_region', rel = X.by[e].filter(r => (r[1] in X.rel) && r[1] !== 'in');
    const sv = document.querySelector('#objdlg .odetail svg'); return { want: rel.length, dots: sv.querySelectorAll('circle.onb[data-go]').length - sv.querySelectorAll('circle.odown').length - X.refsIn(e).filter(x => x[1] !== 'in').length,
      dashed: sv.querySelectorAll('line[stroke-dasharray="3 2"]').length, inferred: rel.filter(r => SUITE_OBJ.originOf(r).origin === 'inferred').length, rings: sv.querySelectorAll('.oring').length }; });
  ok(tg.want > 0 && tg.dots === tg.want && tg.dashed === tg.inferred && tg.rings === 1, 'OBJS-10 a calculation\'s graph draws its ' + tg.want + ' relationship rows as lines out (' + tg.dashed + ' dashed: inferred from its formula) and its one container as a ring');

  // OBJS-11: what the build works out keeps its origin: mentions are inferred and stay proposed; inherited aggregations and counts say so
  const og = await p.evaluate(() => { const X = SUITE_OBJ.X, o = r => SUITE_OBJ.originOf(r);
    return { mentions: X.rows.filter(r => r[1] === 'mentions'), agg: X.rows.filter(r => r[1] === 'agg' && o(r).origin === 'inherited').length, n: X.rows.filter(r => r[1] === 'n').every(r => o(r).origin === 'observed') }; });
  ok(og.mentions.length > 0 && og.mentions.every(r => r[3] === 'np') && og.agg > 0 && og.n, 'OBJS-11 the build\'s own work keeps its origin: ' + og.mentions.length + ' formula mentions are inferred and proposed, ' + og.agg + ' aggregations inherited from agg_rules, row counts observed');

  // OBJS-12: one meaning, one key (C8): the old files used kind, type, group, title and name for different things; objects use one attribute per meaning
  const c8 = await p.evaluate(() => { const X = SUITE_OBJ.X, used = new Set(X.rows.map(r => r[1])), terms = X.order.filter(e => e.startsWith('term:')).length;
    return { kindAttr: X.rows.filter(r => r[1] === 'kind').length, renamed: ['role', 'provenance', 'control', 'calc_kind', 'datatype', 'object_type', 'listed_under'].every(a => used.has(a)), terms }; });
  ok(c8.kindAttr === 0 && c8.renamed, 'OBJS-12 no object uses an attribute called kind: the six meanings the old files gave it are role, provenance, control and calc_kind (with datatype and object_type for type, listed_under for group), each with its own term (' + c8.terms + ' terms)');

  // OBJS-13: the menus offer the objects as behaviour rows: the canvas has it on its own kind, a calculation inherits it from kind:field
  await go('?ds=world&viz=bar');
  const mn = await p.evaluate(() => ({ canvas: SUITE_ACTIONS.items('canvas', {}).some(i => i.id === 'objects'), calc: SUITE_ACTIONS.items('field', { field: 'gdp_total' }).some(i => i.id === 'objof') }));
  ok(mn.canvas && mn.calc, 'OBJS-13 the canvas\'s list offers Every object (on kind:canvas) and a calculation\'s list offers it as an object (on kind:field, inherited)');
  // ---- level two: the engine reads objects directly ----
  const SRC = f => fs.readFileSync(path.join(__dirname, f), 'utf8'), MS = require(path.join(__dirname, '..', '..', '..', 'proposals', 'objects-spec', 'menus_snapshot.js'));
  // OBJS2-01: the menus read behaviour objects and kinds, not projected tables
  const menuReads = ['actions.js', 'quick.js', 'select.js'].map(f => [f, (SRC(f).match(/\bR\.(behaviors|holders|likely|needs|direct|selection)\b/g) || [])]).filter(x => x[1].length);
  await go('?ds=world&viz=bar');
  const drawn = await p.evaluate(() => { const AC = SUITE_ACTIONS, mk = document.querySelector('#view .mk'); AC.items('canvas', {}, true); AC.items('field', { field: 'region' }, true); if (mk) AC.items('mark', { info: mk.__info, node: mk }, true); return Object.keys(SUITE_OBJ.drawn); });
  const ownBid = await p.evaluate(() => SUITE_ACTIONS.items('canvas', {}).concat(SUITE_ACTIONS.items('field', { field: 'population' })).every(i => i.c.bid === i.id));   /* each item's context is its own: running it knows which behaviour it is */
  const notDrawn = ['behaviors', 'likely', 'needs', 'direct', 'selection'].filter(t => !drawn.includes(t));
  ok(menuReads.length === 0 && notDrawn.length === 5 && ownBid, 'OBJS2-01 the menus (actions.js items, quick.js, select.js) read behaviour objects through their kinds: no R.behaviors, R.holders, R.likely, R.needs, R.direct or R.selection read is left, and opening menus draws none of those tables (' + drawn.length + ' tables drawn: ' + drawn.join(', ') + ')' + (menuReads.length ? ' still: ' + JSON.stringify(menuReads) : ''));
  // OBJS2-02: every menu of a sample of objects is the same as before the change, item for item (label, group, score, order, greyed with its reason)
  const want = JSON.parse(SRC(path.join('..', '..', '..', 'proposals', 'objects-spec', 'menus_before.json'))), got = MS.digest(await MS.collect(p, settle));
  Object.keys(got).filter(k => LATER.includes(k.split('/')[0])).forEach(k => delete got[k]);   /* the sample was taken before those datasets existed */
  /* step 2 took the exporter's drill pairs in as hierarchies: only those datasets' menus may change, and there they gain the hierarchy behaviours */
  const DRILL = fs.readFileSync(path.join(__dirname, 'rows', 'drill-examples.csv'), 'utf8').trim().split('\n').slice(1).map(l => l.split(',')[0]);
  const mdiff = Object.keys(want).filter(k => want[k] !== got[k]), stray = mdiff.filter(k => !DRILL.includes(k.split('/')[0]));
  ok(stray.length === 0 && Object.keys(got).length === Object.keys(want).length, 'OBJS2-02 ' + (Object.keys(want).length - mdiff.length) + ' of ' + Object.keys(want).length + ' menus of the sample (every field, shelf, canvas and top menu in Use and Edit, marks, a live function, on 2 views of each dataset) are the same as before level two, item for item; the ' + mdiff.length + ' others are on the datasets whose drill paths are now hierarchies' + (stray.length ? ': ' + stray.slice(0, 5).join(', ') : ''));
  // OBJS2-03: a drill path is a hierarchy object: no drill table is read or regenerated, and the drill datasets get the hierarchy behaviours
  await go('?ds=tree-of-life&viz=treemap');
  const dh = await p.evaluate(() => ({ h: SUITE_SEM.hiers('tree-of-life').map(h => h.levels.join('>')), down: (() => { SUITE_APP.st.mode = 'edit'; const ids = SUITE_ACTIONS.items('field', { field: 'kingdom' }).map(i => i.id); SUITE_APP.st.mode = 'use'; return ids; })(),
    pane: [...document.querySelectorAll('#pane-fields .fgroup')].map(g => g.textContent), links: SUITE_FIELDS.links('tree-of-life').filter(l => /^hierarchy:/.test(l.how)).length }));
  const drillReads = ['actions.js', 'fields.js', 'semantic.js'].filter(f => /\bR\.drill\b/.test(SRC(f)));
  ok(drillReads.length === 0 && dh.h.includes('domain>kingdom>phylum>class>order') && dh.links === 4 && dh.down.includes('hierout'), 'OBJS2-03 the exporter\'s drill pairs are taken in as hierarchy objects (' + dh.h.join(', ') + '): breakdown, the connections (' + dh.links + ' links) and the hierarchy behaviours read them; nothing reads or rebuilds a drill table' + (drillReads.length ? ' still: ' + drillReads : ''));

  // OBJS2-04: "what uses it?" and "replace it everywhere" are one walk over every model object's field-naming columns (relationship columns, and formulas by their term)
  await go('?ds=world&viz=bar');
  const rw = await p.evaluate(() => { const S = SUITE_SEM, u = f => S.usesOf(f).map(x => x[0] + ':' + x[1]);
    const before = { region: u('region'), top: u('top_pop'), country: u('country') };
    S.replaceRefs('region', 'income_band');
    const moved = { hier: S.hiers().find(h => h.id === 'geo').levels.join('>'), group: S.model('groups').filter(g => g.id === 'old_new').every(g => g.field === 'income_band'), lov: S.model('params').filter(p => p.lov).map(p => p.lov) };
    localStorage.removeItem('suite.custom.world'); return { before, moved }; });
  const perKind = /model\('(calcs|sets|bins|groups|hierarchies|model_filters)'\)\.forEach/.test(SRC('semantic.js').slice(SRC('semantic.js').indexOf('function usesOf'), SRC('semantic.js').indexOf('var DO = {')));
  ok(!perKind && rw.before.region.some(x => /^Groups:/.test(x)) && rw.before.region.some(x => /^Parameter:/.test(x)) && rw.before.top.some(x => /^Set:/.test(x)) && rw.before.country.some(x => /^Field:/.test(x)) && rw.moved.hier === 'income_band>country' && rw.moved.group && rw.moved.lov.includes('income_band'),
    'OBJS2-04 what uses a field and replace-everywhere walk every model object\'s relationship and formula columns (no per-kind loop): region is used by ' + rw.before.region.join(', ') + '; replacing it moves the hierarchy (' + rw.moved.hier + '), the group and the parameter\'s list too');

  // Formula uses follow resolved references, including edits that supersede the shipped graph.
  await go('?ds=world');
  const refs = await p.evaluate(() => {
    const S = SUITE_SEM, F = SUITE_FIELDS, custom = F.custom();
    custom.names.gdp_per_person = 'Income today'; F.save(custom);
    const expr = 'IF [ Income today ] > [Income per person] THEN "[region]" ELSE "[country]" END // [year]';
    S.put('calcs', [{ dataset: 'world', id: 'use_probe', label: 'Probe', kind: 'dim', expr }]);
    const hits = f => S.usesOf(f).filter(x => x[2] === 'use_probe').length;
    const counts = ['gdp_per_person', 'region', 'country', 'year'].map(hits);
    S.replaceRefs('region', 'income_band');
    const unchanged = S.model('calcs').find(c => c.id === 'use_probe').expr === expr;
    S.replaceRefs('gdp_per_person', 'population');
    const moved = S.model('calcs').find(c => c.id === 'use_probe').expr;
    localStorage.clear();
    return { counts, unchanged, moved };
  });
  ok(refs.counts.join() === '1,0,0,0' && refs.unchanged && refs.moved.startsWith('IF [Population] > [Population] THEN'),
    'USES-01 renamed and original labels resolve once, literal and commented brackets stay untouched ' + JSON.stringify(refs));
  await go('?ds=co2-map');
  const related = await p.evaluate(() => {
    const read = () => SUITE_SEM.usesOf('co2_per_capita').filter(x => x[2] === 'co2_pp').length;
    const links = SUITE_OBJ.follow('field:co2-map/co2_per_capita', 'mentioned_by');
    const before = read();
    localStorage.setItem('suite.custom.world', JSON.stringify({ sem: { gone: ['calcs:co2_pp'] } }));
    const after = read(); localStorage.clear();
    return { links, before, after };
  });
  ok(related.links.includes('calc:world/co2_pp') && related.before === 1 && related.after === 0,
    'USES-02 RELATED links across datasets and respects a saved deletion ' + JSON.stringify(related));

  // OBJS3-01: every relationship names its backward reading as a row, and follow() agrees both ways on every row
  await go('?ds=world&viz=bar');
  const fw = await p.evaluate(() => { const X = SUITE_OBJ.X, rels = X.order.filter(e => e.startsWith('rel:')), noInv = rels.filter(e => !X.one(e, 'inverse'));
    let pairs = 0, bad = [];
    X.rows.forEach(r => { if (!(r[1] in X.rel) || !X.by[r[2]]) return; pairs++; const n = X.one('rel:' + r[1], 'inverse');
      if (X.follow(r[0], r[1]).indexOf(r[2]) < 0 || X.follow(r[2], n).indexOf(r[0]) < 0) bad.push(r.slice(0, 3).join(' ')); });
    const w = SUITE_OBJ.obj('dataset:world'), f = w.follow('contains').find(o => o.kind === 'kind:field' && o.follow('read_by').length);
    return { rels: rels.length, noInv, pairs, bad: bad.slice(0, 3), nbad: bad.length, walk: f ? [w.id, f.id, f.follow('read_by')[0].id] : null }; });
  ok(fw.noInv.length === 0 && fw.nbad === 0 && fw.pairs > 500 && fw.walk,
    'OBJS3-01 all ' + fw.rels + ' relationships have a backward name as a row, and follow() agrees both ways on ' + fw.pairs + ' connections; a walk: ' + (fw.walk || []).join(' → ') + (fw.nbad ? '; disagree: ' + fw.bad.join(' | ') : ''));

  // OBJS3-02: the engine reads through follow(): a dataset's fields are what it contains, a kind's behaviours are its 'behaviors'
  const en = await p.evaluate(() => { const R = SUITE.R, O = SUITE_OBJ, dss = [...new Set(R.fields.map(f => f.dataset))];
    const same = dss.every(d => SUITE.fieldsOf(d).map(f => f.field).join() === R.fields.filter(f => f.dataset === d).map(f => f.field).join());
    return { same, n: dss.length, beh: O.behaviors('kind:mark').length, direct: O.X.follow('kind:mark', 'behaviors').length }; });
  ok(en.same && en.beh > en.direct && en.direct > 0 && /follow\('dataset:'/.test(SRC('suite.js')) && /follow\(kk, 'behaviors'\)/.test(SRC('objects.js')),
    'OBJS3-02 fields of all ' + en.n + ' datasets come from follow(contains), and a mark\'s ' + en.beh + ' behaviours from follow(behaviors) up its kind chain (' + en.direct + ' its own)');

  // OBJS3-03: the objects view lists every connection by name, both ways; opening one walks to its objects, and the trail leads back
  const ow = await p.evaluate(async () => { const v = SUITE_OBJVIEW.open('dataset:world'), d = document.querySelector('#objdlg .odetail');
    const names = [...d.querySelectorAll('.oconnb')].map(b => b.dataset.conn); const b = d.querySelector('.oconnb[data-conn="contains"]'); b.click();
    const first = d.querySelector('.oconnlist a'); const t = first && first.title; first && first.click();
    const trail = [...document.querySelectorAll('#objdlg .otrail .ogo')].map(a => a.title); const back = document.querySelector('#objdlg .otrail a:not(.here)'); back && back.click();
    const at = document.querySelector('#objdlg .odetail').dataset.e; v.close(); return { names, t, trail, at, tip: b.title }; });
  ok(ow.names.includes('contains') && ow.t && ow.trail.join() === "dataset:world," + ow.t && ow.at === "dataset:world" && /read backwards/.test(ow.tip),
    'OBJS3-03 the objects view shows ' + ow.names.length + ' named connections of a dataset (' + ow.names.join(', ') + '); opening contains walks to ' + ow.t + ' and the trail walks back');

  // OBJS4-01: a person's own rows cross the gate before they are kept: a level that names no field, or a relationship to a
  // dataset that does not exist, is refused in words and nothing is saved; a good edit is kept
  await go('?ds=world'); await p.evaluate(() => localStorage.clear());
  const pg = await p.evaluate(() => { const R = SUITE.R, h = R.hierarchies[0], rel = R.relations[0], before = JSON.stringify(SUITE_FIELDS.custom().sem || {});
    const lvl = SUITE_SEM.put('hierarchies', [Object.assign({}, h, { hierarchy: 'hx', levels: 'month|no_such_field' })]), w1 = (window.SUITE_SEM_REFUSED || [])[0];
    const dsr = SUITE_SEM.put('relations', [Object.assign({}, rel, { id: 'rx', right: 'nowhere' })]), w2 = (window.SUITE_SEM_REFUSED || [])[0];
    const same = JSON.stringify(SUITE_FIELDS.custom().sem || {}) === before, good = SUITE_SEM.put('hierarchies', [Object.assign({}, h, { hierarchy: 'hy' })]);
    const kinds = SUITE_OBJ.gate([['spaceship:1', 'label', 'x', 'supplied'], ['calc:world/x', 'flavour', 'spicy', 'supplied']]);
    return { lvl, dsr, w1, w2, same, good, kinds }; });
  ok(pg.lvl === false && pg.dsr === false && /no_such_field/.test(pg.w1) && /dataset:nowhere/.test(pg.w2) && pg.same && pg.good === true && pg.kinds.length === 2,
    'OBJS4-01 a person\'s rows cross the gate: a level naming no field and a relationship to no dataset are refused in words and nothing is saved; a good edit is kept; an undeclared kind and an unknown attribute are refused ' + JSON.stringify(pg));
  await p.evaluate(() => localStorage.clear());

  // OBJS4-02 (break-it round, 12-17): a damaged browser store never stops the page; saved edit rows that fail the gate are set aside
  { const before = errs.length, bad = [];
    for (const [k, v] of [['suite.custom.world', JSON.stringify({ sem: { calcs: [['calc:world/evil', 'reads', 'field:world/nope', 'supplied'], ['spaceship:1', 'flavour', 'x', 'zz'], [null, null]], hierarchies: 'notarray', gone: 5 } })],
      ['suite.custom.world', '{not json'], ['suite.custom.world', JSON.stringify({ names: [], hidden: 'x', keys: 5, top: {}, folders: null })], ['suite.own', '"str"'], ['suite.own', '12'], ['suite.saved', '[1,2]'], ['suite.undo', '{"a":{"b":5}}']]) {
      await p.evaluate(([k, v]) => { localStorage.clear(); localStorage.setItem(k, v); }, [k, v]); const n = errs.length; await go('?ds=world'); if (errs.length > n) bad.push(k + ' ' + v.slice(0, 20) + ': ' + errs[n]); }
    const aside = await p.evaluate(() => { localStorage.setItem('suite.custom.world', JSON.stringify({ sem: { calcs: [['calc:world/evil', 'reads', 'field:world/nope', 'supplied']] } })); window.SUITE_SEM_SETASIDE = 0; SUITE_SEM.model('calcs'); return window.SUITE_SEM_SETASIDE; });
    errs.length = before; await p.evaluate(() => localStorage.clear());
    ok(!bad.length && aside === 1, 'OBJS4-02 a damaged browser store never stops the page, and a saved row that fails the gate is set aside (' + aside + ')' + (bad.length ? ': ' + bad.join(' | ') : '')); }

  // OBJS6-01..05 (12-17 break-it round on 8251b8a: Antigravity AG2-01..06/11, Codex DERPY's two gate gaps, Codex BEAST B157-01)
  { await go('?ds=world&viz=bar'); await p.evaluate(() => localStorage.clear());
    const g = await p.evaluate(() => { const G = (rows, have) => { try { return SUITE_OBJ.gate(rows, have); } catch (e) { return 'THREW ' + e.message; } };
      return {
        loop: G([['calc:x', 'in', 'calc:x']]), loop2: G([['calc:world/a', 'in', 'calc:world/b', 'supplied'], ['calc:world/b', 'in', 'calc:world/a', 'supplied']]),
        two: G([['calc:x', 'in', 'dataset:world'], ['calc:x', 'in', 'dataset:tree']]), empty: G([['calc:x', 'in', '']]), noname: G([['calc:', 'label', 'Empty', 'supplied']]),
        isa: G([['kind:calc', 'isa', 'dataset:world', 'supplied']]), origin: G([['calc:world/x', 'label', 'X', 'banana']]), haveConflict: G([['calc:world/x', 'label', 'Second', 'supplied']], [['calc:world/x', 'label', 'First', 'supplied']]),
        obj: G([['calc:world/x', 'label', { nested: 1 }, 'supplied']]), nul: G([null]), num: G([[123, 'label', 'Num', 'supplied']]),
        clean: G([['calc:world/x', 'in', 'dataset:world', 'supplied'], ['calc:world/x', 'label', 'X', 'supplied'], ['calc:world/x', 'expr', '1', 'supplied']]),
        override: G([['dataset:world', 'label', 'My world', 'supplied']]) }; });
    const refused = ['loop', 'loop2', 'two', 'empty', 'noname', 'isa', 'origin', 'haveConflict', 'obj', 'nul', 'num'].filter(k => Array.isArray(g[k]) && g[k].length);
    ok(refused.length === 11 && Array.isArray(g.clean) && !g.clean.length && !g.override.length,
      'OBJS6-01 the browser gate refuses a containment loop (self and two-way), two containers, an empty target, an empty name, an isa to a non-kind, an origin outside the spec, a second label against kept rows, a non-text value and malformed rows, in words, never throwing; a clean calc and an override of a shipped label pass ' + JSON.stringify(g).slice(0, 600));
    const rb = await p.evaluate(() => { const out = {}, run = (k, sem) => { localStorage.setItem('suite.custom.world', JSON.stringify({ sem })); window.SUITE_SEM_SETASIDE = 0; const m = SUITE_SEM.model('calcs', 'world'); out[k] = { aside: window.SUITE_SEM_SETASIDE, ids: m.filter(c => !SUITE.R.calcs.some(s => s._e === c._e)).map(c => c.id), kept: (JSON.parse(localStorage.getItem('suite.custom.world')).sem.calcs || []).length }; };
      run('twoLabels', { calcs: [['calc:world/c1', 'in', 'dataset:world', 'supplied'], ['calc:world/c1', 'label', 'Label One', 'supplied'], ['calc:world/c1', 'label', 'Label Two', 'supplied'], ['calc:world/c1', 'expr', '1', 'supplied'], ['calc:world/ok', 'in', 'dataset:world', 'supplied'], ['calc:world/ok', 'label', 'OK', 'supplied'], ['calc:world/ok', 'expr', '2', 'supplied']] });
      run('poisoned', { calcs: [['spaceship:1', 'label', 'Alien', 'supplied'], ['calc:world/ghost1', 'in', 'spaceship:1', 'supplied'], ['calc:world/ghost1', 'label', 'Ghost', 'supplied'], ['calc:world/ghost1', 'expr', '1', 'supplied']] });
      run('leadingNull', { calcs: [null, ['spaceship:1', 'flavour', 'spicy', 'supplied'], ['calc:world/evil1', 'in', 'dataset:world', 'supplied'], ['calc:world/evil1', 'reads', 'field:world/does_not_exist', 'supplied'], ['calc:world/evil1', 'label', 'Evil', 'supplied'], ['calc:world/evil1', 'expr', '1', 'supplied']] });
      run('objValue', { calcs: [['calc:world/objval', 'in', 'dataset:world', 'supplied'], ['calc:world/objval', 'label', { nested: 1 }, 'supplied'], ['calc:world/objval', 'expr', { bad: 2 }, 'supplied']] });
      localStorage.setItem('suite.custom.world', JSON.stringify({ sem: { hierarchies: [{ dataset: 'world', hierarchy: 'hx_evil', label: 'Evil Hier', levels: 'region|no_such_field_xyz' }] } })); window.SUITE_SEM_SETASIDE = 0;
      out.wide = { aside: window.SUITE_SEM_SETASIDE, has: SUITE_SEM.model('hierarchies', 'world').some(h => h.hierarchy === 'hx_evil') }; out.wide.aside = window.SUITE_SEM_SETASIDE;
      localStorage.clear(); return out; });
    ok(rb.twoLabels.ids.join() === 'ok' && rb.twoLabels.aside === 4 && !rb.poisoned.ids.length && rb.poisoned.aside === 4 && !rb.leadingNull.ids.length && !rb.objValue.ids.length && !rb.wide.has && rb.wide.aside > 0,
      'OBJS6-02 saved rows are read back by whole objects: two labels set the object aside (the good one stays), a calc inside a set-aside object goes too, a leading null, a non-text value and an older wide row naming no field are all gated ' + JSON.stringify(rb));
    const n0 = errs.length;
    await p.evaluate(() => { localStorage.clear(); localStorage.setItem('suite.ctx', 'null'); }); await go('?ds=gb-students&viz=bar');
    const ctxErrs = errs.slice(n0); errs.length = n0;
    const qs = await p.evaluate(() => { const out = []; for (const v of ['{}', '"str"', '[null]']) { localStorage.setItem('suite.saved', v); try { SUITE_ACTIONS.DO.qsave(); const a = JSON.parse(localStorage.getItem('suite.saved')); out.push(Array.isArray(a) && a.length === 1 ? 'ok' : 'kept ' + JSON.stringify(a)); } catch (e) { out.push('threw ' + e.message); } } localStorage.clear(); return out; });
    ok(!ctxErrs.length && qs.every(x => x === 'ok'), 'OBJS6-03 a damaged context store (null) boots a multi-table source cleanly, and quick-save over a damaged saved list keeps the view (' + qs.join(', ') + ')' + (ctxErrs.length ? ': ' + ctxErrs[0] : ''));
    await go('?ds=world&viz=bar');
    const ov = await p.evaluate(() => { localStorage.setItem('suite.custom.world', JSON.stringify({ sem: { calcs: [['spaceship:evil', 'flavour', 'spicy', 'supplied'], ['calc:world/evil_ov', 'reads', 'field:world/nope', 'supplied'], ['calc:world/good_one', 'in', 'dataset:world', 'supplied'], ['calc:world/good_one', 'label', 'Good One', 'supplied'], ['calc:world/good_one', 'expr', '1', 'supplied'], null], groups: [['group:world/g_after', 'in', 'dataset:world', 'supplied'], ['group:world/g_after', 'label', 'Group After', 'supplied']] } }));
      const C = SUITE_FIELDS.custom(); delete C.sem; const I = SUITE_OBJVIEW.index(); const r = { evil: !!I.by['spaceship:evil'] || !!I.by['calc:world/evil_ov'], good: !!I.by['calc:world/good_one'], after: !!I.by['group:world/g_after'] }; localStorage.clear(); return r; });
    ok(!ov.evil && ov.good && ov.after, 'OBJS6-04 the Objects view reads a person\'s rows through the same gate: set-aside rows never show, and one bad row does not hide the next table ' + JSON.stringify(ov));
    const vx = await p.evaluate(() => { const b = SUITE_VOICE.best('every'), k = SUITE_VOICE.best('every key'); return { one: b && b.label, two: k && k.label }; });
    ok(!vx.one && /every key/i.test(vx.two || ''), 'OBJS6-05 voice: one word that is half of a two-word menu item runs nothing; both words still run it ' + JSON.stringify(vx));
    const g2 = await p.evaluate(() => { const G = SUITE_OBJ.gate; return [
      G([['kind:a', 'isa', 'kind:kind'], ['kind:a', 'isa', 'kind:b'], ['kind:b', 'isa', 'kind:kind'], ['kind:b', 'isa', 'kind:a']]), G([['kind:x', 'isa', 'kind:field'], ['kind:x', 'isa', 'kind:x']]),
      G([['calc:world/a', 'in', 'constructor']]), G([['calc:world/a', 'label', 'X', 'toString']]), G([['calc:world/a', 'label', 'X', 'supplied'], ['calc:world/a', 'label', 'X', 'supplied']])].map(r => r.length); });
    ok(g2.every(n => n > 0), 'OBJS6-07 (second break round on PR 426: Codex BEAST B158-01..03, Codex DERPY 1-4) the browser gate finds a cycle through a second parent, refuses "constructor" as a target and "toString" as an origin, and refuses the same fact twice ' + JSON.stringify(g2));
    const g3 = await p.evaluate(() => { const G = SUITE_OBJ.gate, n = r => (Array.isArray(r) ? r.length : 'THREW');
      const loops = [G([['field:world/country', 'label', 'Nation', 'supplied'], ['dataset:world', 'in', 'field:world/country', 'supplied']]), G([['kind:derived', 'label', 'D', 'supplied'], ['kind:field', 'isa', 'kind:calc', 'supplied']]),
        G([['calc:world/x', 'isa', 'kind:calc', 'supplied']]), G([['calc:world/c', 'in', 'calc:world/a', 'supplied']], [['calc:world/a', 'in', 'calc:world/b', 'supplied'], ['calc:world/b', 'in', 'calc:world/a', 'supplied']]),
        G([['calc:world/x', 'reads', 'field:world/region', 'supplied']], [['calc:world/x', 'reads', 'field:world/region', 'supplied']]), G([['calc:world/x', 'label', 'x', { toString: 0 }]])].map(n);
      const seed = n(G([['term:label', 'type', 'text', 'supplied']]));
      const out = { loops, seed };
      localStorage.setItem('suite.custom.world', JSON.stringify({ sem: { __checked: true, calcs: [['calc:world/x', 'label', 'x', 'bogus'], ['calc:world/x', 'in', 'dataset:world', 'supplied'], ['calc:world/x', 'expr', '1', 'supplied']] } }));
      window.SUITE_SEM_SETASIDE = 0; out.flag = { shown: SUITE_SEM.model('calcs', 'world').some(r => r.id === 'x'), aside: window.SUITE_SEM_SETASIDE };
      localStorage.clear();
      const S = SUITE_SEM; S.put('calcs', [{ dataset: 'world', id: 'my_calc', label: 'My Calc', kind: 'measure', expr: '[population] * 2', format: '', agg: 'sum', folder: '', about: 'Mine' }]);
      out.bin = S.put('bins', [{ dataset: 'world', id: 'my_bin', label: 'My Bin', field: 'my_calc', size: '1000', about: '' }]);
      out.meta = S.put('field_meta', [{ dataset: 'world', field: 'my_calc', type: '', detail_of: '', format: '', agg: '', folder: '', synonyms: '', certified: '1', owner: '', about: '' }]); const I = SUITE_OBJVIEW.index(); out.phantom = !!I.by['field:world/my_calc'];
      try { out.empty = S.put('calcs', []); } catch (e) { out.empty = 'threw'; }
      localStorage.clear(); return out; });
    ok(g3.loops.every(x => x > 0) && g3.seed === 0 && !g3.flag.shown && g3.flag.aside > 0 && g3.bin === true && !g3.phantom && g3.empty === false,
      'OBJS6-08 (third break round on PR 433: Antigravity AG3-01..04/06, Codex BEAST B159-01/02, Codex DERPY 1-3) shipped parents stay in the loop check, isa only from kinds, a loop above a new row and a repeated kept fact are refused, a non-text origin is a reason not a crash, a term may carry the kernel\'s own words, a saved __checked flag no longer skips the gate, and a bin and a meaning on the person\'s own calc land on it with no phantom field ' + JSON.stringify(g3));
    // OBJS6-09 (Antigravity AG3-05): relationships a person makes are visible, editable, droppable and lazy-loaded from both partner tables
    await go('?ds=world&viz=bar&mode=edit');
    await p.evaluate(() => {
      localStorage.clear();
      SUITE_SEM.put('relations', [{ id: 'world_school', left: 'world', right: 'school', keys: 'country=school', cardinality: 'many to many', about: 'Made in Edit mode' }]);
    });
    await go('?ds=school&viz=bar&mode=edit');
    const ag305 = await p.evaluate(() => {
      const hasModel = SUITE_SEM.model('relations', 'school').some(r => r.id === 'world_school');
      const hasObj = !!SUITE_OBJVIEW.index().by['relation:world_school'];
      const hasLine = !!document.querySelector('#pane-source .srelline[data-rel="world_school"]');
      const hasItem = !!document.querySelector('#pane-source .srelitem[data-rel="world_school"]');
      const hasRelSec = !!document.querySelector('#pane-fields details.srel');
      const loaded = SUITE.lazyStats().loaded;
      const preloadedWorld = loaded.includes('school') && loaded.includes('world') && !loaded.includes('tree');
      const comp = SUITE_SEM.compile('RELATED("world", "population")', 'school');
      const dashTarget = SUITE_DASH.targetField('world', 'country', 'school') === 'school' && SUITE_DASH.targetField('school', 'school', 'world') === 'country';
      SUITE_SEM.put('relations', [{ id: 'world_school', left: 'world', right: 'school', keys: 'country=school', cardinality: 'one to many', about: 'Updated from school' }]);
      const cardOnWorld = (SUITE_SEM.model('relations', 'world').find(r => r.id === 'world_school') || {}).cardinality;
      SUITE_SEM.drop('relations', 'world_school');
      const goneOnWorld = !SUITE_SEM.model('relations', 'world').some(r => r.id === 'world_school');
      const goneOnSchool = !SUITE_SEM.model('relations', 'school').some(r => r.id === 'world_school');
      // legacy per-dataset relation in suite.custom.world is also visible from school and droppable from school
      localStorage.clear();
      localStorage.setItem('suite.custom.world', JSON.stringify({ sem: { relations: [['relation:leg_ws', 'left', 'dataset:world', 'supplied'], ['relation:leg_ws', 'right', 'dataset:school', 'supplied'], ['relation:leg_ws', 'keys', 'country=school', 'supplied'], ['relation:leg_ws', 'cardinality', 'many to many', 'supplied']] } }));
      const legacySeen = SUITE_SEM.model('relations', 'school').some(r => r.id === 'leg_ws');
      SUITE_SEM.drop('relations', 'leg_ws');
      const legacyDropped = !SUITE_SEM.model('relations', 'world').some(r => r.id === 'leg_ws') && !SUITE_SEM.model('relations', 'school').some(r => r.id === 'leg_ws');
      // damaged suite.relations sets aside invalid rows without throwing
      localStorage.clear();
      localStorage.setItem('suite.relations', JSON.stringify({ relations: [['relation:bad_rel', 'left', 'dataset:world', 'supplied'], ['relation:bad_rel', 'right', 'dataset:nowhere', 'supplied']] }));
      window.SUITE_SEM_SETASIDE = 0;
      const badFiltered = !SUITE_SEM.model('relations', 'school').some(r => r.id === 'bad_rel') && window.SUITE_SEM_SETASIDE > 0;
      localStorage.clear();
      return { hasModel, hasObj, hasLine, hasItem, hasRelSec, preloadedWorld, compOk: !comp.err, dashTarget, cardOnWorld, goneOnWorld, goneOnSchool, legacySeen, legacyDropped, badFiltered };
    });
    ok(ag305.hasModel && ag305.hasObj && ag305.hasLine && ag305.hasItem && ag305.hasRelSec && ag305.preloadedWorld && ag305.compOk && ag305.dashTarget && ag305.cardOnWorld === 'one to many' && ag305.goneOnWorld && ag305.goneOnSchool && ag305.legacySeen && ag305.legacyDropped && ag305.badFiltered,
      'OBJS6-09 (Antigravity AG3-05) custom relationships show, edit, drop, lazy-load, cross-filter and compile from both partner tables, including legacy per-dataset saves and gated damaged stores ' + JSON.stringify(ag305));
    await go('?ds=journeys-steps&viz=sankey');
    const sk = await p.evaluate(() => ({ nan: [...document.querySelectorAll('#view *')].filter(e => [...e.attributes].some(a => /NaN/.test(a.value))).length, bands: document.querySelectorAll('#view .flowband').length }));
    ok(sk.nan === 0 && sk.bands > 0, 'OBJS6-06 a sankey whose from and to loop back (journeys stage to way in) draws ' + sk.bands + ' bands with no NaN geometry (Antigravity AG-06; was 72 NaN attributes)');
    await p.evaluate(() => localStorage.clear()); }

  // OBJS5-01..04 (objects-lazy): rows.js is slim; dataset rows and holds lazy-load from observed data_chunk / holds_chunk rows
  { const rowsBytes = fs.statSync(path.join(__dirname, 'rows.js')).size;
    await go('?ds=school&viz=bar');
    const lz1 = await p.evaluate(() => { const X = SUITE_OBJ.X, dss = SUITE.R.datasets.filter(d => !d.own && d.id[0] !== '_');
      const chunks = dss.map(d => ({ id: d.id, chunk: X.one('dataset:' + d.id, 'data_chunk'), bytes: +X.one('dataset:' + d.id, 'data_bytes'), holds: X.one('dataset:' + d.id, 'holds_chunk') }));
      return { chunks, stats: SUITE.lazyStats(), holdsNow: (SUITE.R.holds || []).length, marks: document.querySelectorAll('#view .mk').length }; });
    const missingFiles = lz1.chunks.filter(c => !c.chunk || !fs.existsSync(path.join(__dirname, c.chunk)) || (c.holds && !fs.existsSync(path.join(__dirname, c.holds))));
    ok(rowsBytes < 700000 && missingFiles.length === 0 && lz1.chunks.every(c => c.bytes > 0),
      'OBJS5-01 rows.js is slim (' + rowsBytes.toLocaleString() + ' bytes, down from ~4 MB) and all ' + lz1.chunks.length + ' datasets declare observed data_chunk/data_bytes files on disk');
    ok(lz1.stats.loaded.join() === 'school' && lz1.holdsNow === 0 && lz1.marks > 0 && lz1.stats.loadedBytes < 40000,
      'OBJS5-02 opening school loads only school (' + lz1.stats.loadedBytes.toLocaleString() + ' of ' + lz1.stats.totalBytes.toLocaleString() + ' bytes, 0 holds loaded) and draws ' + lz1.marks + ' marks');
    await go('?ds=world&viz=bar');
    const lzW = await p.evaluate(() => SUITE.lazyStats());
    ok(lzW.loaded.length === 3 && ['world', 'co2-map', 'co2-sources'].every(x => lzW.loaded.includes(x)),
      'OBJS5-02b opening world loads its related source cluster (' + lzW.loaded.join(', ') + ') and leaves the other ' + (lzW.total - lzW.loaded.length) + ' datasets unloaded');
    await p.evaluate(async () => { await SUITE_APP.pickDataset('ou-weekly'); }); await settle(250);
    const beforeHolds = await p.evaluate(() => (SUITE.R.holds || []).filter(x => x.dataset === 'ou-weekly').length);
    await p.evaluate(() => SUITE_ACTIONS.DO.holds({})); await settle(350);
    const afterHolds = await p.evaluate(() => ({ n: (SUITE.R.holds || []).filter(x => x.dataset === 'ou-weekly').length, li: document.querySelectorAll('#pane-detail .dlist li').length }));
    ok(beforeHolds === 0 && afterHolds.n > 1000 && afterHolds.li === afterHolds.n,
      'OBJS5-03 switching to ou-weekly lazy-loads its rows on demand, and Held rows and why lazy-loads its ' + afterHolds.n + ' held-row reasons only when opened');
    // security rules enforce on lazy-loaded chunks the instant they arrive
    await p.evaluate(() => { localStorage.clear(); localStorage.setItem('suite.user', 'kofi'); });
    await go('?ds=school&viz=bar');
    const secLazy = await p.evaluate(async () => { const pre = !!SUITE.D.world; await SUITE_APP.pickDataset('world'); return { pre, n: SUITE.D.world.length, raw: SUITE_DATA.world.rows.length, allAf: SUITE.D.world.every(r => r.region === 'Africa') }; });
    await p.evaluate(() => localStorage.clear());
    ok(!secLazy.pre && secLazy.n === 702 && secLazy.raw === 702 && secLazy.allAf,
      'OBJS5-04 lazy-loaded chunks cross SUITE_SECURITY.apply before entering SUITE_DATA or SUITE.D (Kofi switching from school to world gets 702 Africa rows only)');
  }

  // AG-11: spinoff:drill projects adjacent (from_field, to_field) pairs matching before_tables.json['drill'] and round-trips cleanly
  { const dr = await p.evaluate(B => {
      const O = SUITE_OBJ, sp = O.SP.drill, wide1 = sp.project(O.X);
      const inh = wide1.filter(r => O.originOf(O.X.by[r._e][0]).origin === 'inherited').map(({ dataset, hierarchy, from_field, to_field }) => ({ dataset, hierarchy, from_field, to_field }));
      const tall = sp.transpose(wide1, 'supplied', O.resolver(O.X));
      const wide2 = sp.project(O.Index(tall, O.X));
      const clean = rows => rows.map(({ dataset, hierarchy, from_field, to_field }) => ({ dataset, hierarchy, from_field, to_field }));
      const gate = O.gate(tall);
      return { n1: wide1.length, n2: wide2.length, same: JSON.stringify(clean(wide1)) === JSON.stringify(clean(wide2)),
        matchesBefore: JSON.stringify(inh) === JSON.stringify(B.drill), gate,
        noPipe: wide1.every(r => !r.from_field.includes('|') && !r.to_field.includes('|') && r.from_field !== r.to_field) };
    }, before);
    ok(dr.same && dr.matchesBefore && dr.noPipe && dr.gate.length === 0 && dr.n1 === 28,
      'OBJS6-07 spinoff:drill draws ' + dr.n1 + ' adjacent (from_field, to_field) pairs, matches before_tables drill row for row, passes gate, and round-trips idempotently (AG-11) ' + JSON.stringify(dr));
  }

  ok(errs.length === 0, 'OBJS-14 no page errors in the object checks' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : '')); errs.length = 0;
};

if (require.main === module) (async () => {
  const { chromium } = require('playwright'); let fails = 0;
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
  const b = await chromium.launch(), ctx = await b.newContext({ viewport: { width: 1440, height: 900 } }), p = await ctx.newPage(), errs = []; p.on('pageerror', e => errs.push(e.message));
  const SU = 'file://' + path.resolve(__dirname) + '/suite.html', settle = async (n = 200) => p.waitForTimeout(n);
  await module.exports(p, ok, async (q) => { await p.goto(SU + q); await settle(450); await p.evaluate(() => document.body.classList.remove('menu-on')); await p.mouse.move(700, 600); }, settle, errs);
  await b.close(); console.log(fails ? fails + ' FAILED' : 'ALL PASS'); process.exit(fails);
})();
