// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Witness checks for marks made of rows (rowmarks.js + rows/). Run `node test_geometry.js`; it exits non-zero on any
// failure or if none ran. Every check that guards a rule has a known-bad case it must catch (spec 15.1).
'use strict';
const path = require('path'), fs = require('fs');
const G = require(process.env.ROWMARKS_JS || path.join(__dirname, 'rowmarks.js'));
const DV = require(path.join(__dirname, '..', 'viz.js'));
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };
const near = (a, b, e = 1e-6) => Math.abs(a - b) < e;
const ROWS = G.readDir(path.join(__dirname, 'rows'));
const withRow = (file, line) => Object.assign({}, ROWS, {[file]: ROWS[file].trimEnd() + '\n' + line + '\n'});
const refusedWith = (src, re) => { const r = G.load(src); return !r.ok && r.errors.some(e => re.test(e)); };

// ---------------------------------------------------------------- the rows load, and become engine marks
check('default rows load', G.load(ROWS).ok);
['lollipop', 'bump', 'rose'].forEach(id => check(`${id} is an engine mark made of rows`, DV.MARKS[id] && DV.MARKS[id].rows));
check('rows marks sit beside the code marks, not instead of them', DV.MARKS.bar && !DV.MARKS.bar.rows && DV.MARKS.line && !DV.MARKS.line.rows);
check('native support comes from marks.csv', DV.native('view', 'rose', 'tableau').level === 'drawn' && DV.native('view', 'lollipop', 'tableau').level === 'native');

// ---------------------------------------------------------------- curves
const sig = G.curve('sigmoid');
check('sigmoid passes through (0,0), (.5,.5) and (1,1)', near(sig(0), 0) && near(sig(.5), .5) && near(sig(1), 1));
check('sigmoid is an S: slow at the ends, fast in the middle', sig(.1) < .1 && sig(.9) > .9);
check('a sharper sigmoid is steeper in the middle', G.curve('sigmoid_sharp')(.6) > sig(.6));
const spring = G.curve('spring');
check('the spring bezier overshoots, like the CSS f-spring it copies', [...Array(50)].some((_, i) => spring(i / 50) > 1.02) && near(spring(1), 1, 1e-4) && near(spring(0), 0, 1e-4));
check('step holds, then jumps at p1', G.curve('step')(.49) === 0 && G.curve('step')(.5) === 1);
check('a formula row evaluates (wave starts and ends still)', near(G.curve('wave')(0), 0) && near(G.curve('wave')(1), 1) && G.curve('wave')(.05) < .01);
check('the raw logistic formula misses its ends, which is why the family rescales', G.curve('logistic_expr')(0) > .005 && G.curve('logistic_expr')(0) < .01);
// known-bad curve rows
check('an unknown curve family is refused at load', refusedWith(withRow('curves', 'x,fourier,1,,,,why'), /unknown family "fourier"/));
check('a curve family missing its numbers is refused', refusedWith(withRow('curves', 'x,bezier,0.1,0.2,,,why'), /bezier needs 4 number/));
check('a formula naming anything but t is refused', refusedWith(withRow('curves', 'x,expr,"t*k",,,,why'), /"k" is not a name/));

// ---------------------------------------------------------------- the formula evaluator can't reach outside
const bad = ['process.exit(1)', 'constructor', 'this', 'globalThis', 'require("fs")', 'x["constructor"]', 'eval(1)', 'Function(1)', '__proto__', 'x.y'];
bad.forEach(s => { let threw = false; try { G.compile(s, ['x']); } catch (e) { threw = true; } check(`formula refused: ${s}`, threw); });
check('allowed functions and constants work', near(G.compile('max(1, sqrt(16)) + cos(PI)', [])({}), 3));
check('ternaries and comparisons work', G.compile("v > 3 ? 'big' : 'small'", ['v'])({v: 4}) === 'big');
check('hasOwnProperty on the function table: "toString" is not callable', (() => { try { G.compile('toString(1)', []); return false; } catch (e) { return /not a function/.test(e.message); } })());

// ---------------------------------------------------------------- ramps equal the engine's hard-coded ones
const at = [0, .05, .1, .25, .33, .5, .66, .75, .9, 1];
check('heat_red row == viz.js heatRed', at.every(p => G.ramp('heat_red')(p) === DV._h.heatRed(p)));
check('heat_blue row == viz.js heatBlue', at.every(p => G.ramp('heat_blue')(p) === DV._h.heatBlue(p)));
check('seq_violet row == DV.seq, clamp included', [...at, -.2, 1.3].every(p => G.ramp('seq_violet')(p) === DV.seq(p)));
check('a ramp with a bad stop is refused', refusedWith(withRow('ramps', 'x,#fff,#000000,linear,0,why'), /#rrggbb/));

// ---------------------------------------------------------------- load refuses rows that name what doesn't exist
check('unknown need', refusedWith(withRow('marks', 'zz,Z,G,xy,,measures:1 telepathy,1,tooltip,drawn,drawn,,,why') + '', /unknown need "telepathy"/) ||
  refusedWith(Object.assign(withRow('marks', 'zz,Z,G,xy,,measures:1 telepathy,1,tooltip,drawn,drawn,,,why'), {layers: ROWS.layers + 'zz,1,circle,cell,mark,,"cx=x; cy=y; r=3",fill=color,w\n'}), /unknown need "telepathy"/));
const zz = (marks, layers) => Object.assign({}, ROWS, {marks: ROWS.marks + marks + '\n', layers: ROWS.layers + layers + '\n'});
const okLayer = 'zz,1,circle,cell,mark,,"cx=x; cy=y; r=3",fill=color,w';
check('unknown layout', refusedWith(zz('zz,Z,G,spiral,,measures:1,1,tooltip,drawn,drawn,,,why', okLayer), /unknown layout "spiral"/));
check('unknown interaction', refusedWith(zz('zz,Z,G,xy,,measures:1,1,mindread,drawn,drawn,,,why', okLayer), /unknown interaction "mindread"/));
check('unknown primitive', refusedWith(zz('zz,Z,G,xy,,measures:1,1,tooltip,drawn,drawn,,,why', 'zz,1,star,cell,mark,,"cx=x",fill=color,w'), /unknown primitive "star"/));
check('a channel the primitive does not have', refusedWith(zz('zz,Z,G,xy,,measures:1,1,tooltip,drawn,drawn,,,why', 'zz,1,circle,cell,mark,,"cx=x; cy=y; r=3; depth=4",fill=color,w'), /no channel "depth"/));
check('a pair-only name in a cell layer', refusedWith(zz('zz,Z,G,xy,,measures:1,1,tooltip,drawn,drawn,,,why', 'zz,1,circle,cell,mark,,"cx=xa; cy=y; r=3",fill=color,w'), /"xa" is not a name/));
check('a polar name in a cartesian layout', refusedWith(zz('zz,Z,G,xy,,measures:1,1,tooltip,drawn,drawn,,,why', 'zz,1,circle,cell,mark,,"cx=cx; cy=y; r=3",fill=color,w'), /"cx" is not a name/));
check('a mark with no mark layer', refusedWith(zz('zz,Z,G,xy,,measures:1,1,tooltip,drawn,drawn,,,why', 'zz,1,circle,cell,deco,,"cx=x; cy=y; r=3",fill=color,w'), /exactly one layer must be the mark/));
check('a rows mark may not replace a code mark', refusedWith(zz('bar,Z,G,xy,,measures:1,1,tooltip,drawn,drawn,,,why', 'bar,1,circle,cell,mark,,"cx=x; cy=y; r=3",fill=color,w'), /already has a mark of that name written in code/));
check('an unknown state treatment', refusedWith(withRow('states', 'weird,sparkle,why'), /unknown treatment "sparkle"/));
check('an unknown need test', refusedWith(withRow('needs', 'x,vibes,"says",why'), /unknown test "vibes"/));
check('a refused load installs nothing', (() => { try { const before = Object.keys(DV.MARKS).length; G.install(zz('zz,Z,G,spiral,,measures:1,1,tooltip,drawn,drawn,,,why', okLayer)); return Object.keys(DV.MARKS).length === before && !DV.MARKS.zz; } catch (e) { return false; } })());

// ---------------------------------------------------------------- the frame: seasons x crops, every state
const seasons = ['Spring', 'Summer', 'Fall'];
function frame(o = {}) {
  const kg = {Peas: [38, 14, 9], Kale: [22, 31, 34], Beans: [6, 44, null]};
  const cells = []; Object.keys(kg).forEach(c => seasons.forEach((s, i) => { const v = kg[c][i]; const cell = {k: c + s, kv: {season: s, crop: c}, v: {kg: v, kpp: v == null ? null : v / 3}};
    if (c === 'Kale' && s === 'Summer') { cell.st = {kg: 'partial', kpp: 'partial'}; cell.held = {kg: 2}; } cells.push(cell); }));
  return DV.frame(Object.assign({fields: {season: {name: 'Season', kind: 'dim', time: 'valid', order: seasons}, crop: {name: 'Crop', kind: 'dim'},
    kg: {name: 'Harvest', kind: 'measure', additive: true, fmt: v => v + ' kg'}, kpp: {name: 'Kg per plot', kind: 'measure', ratio: true, additive: false}},
    dims: ['season', 'crop'], meas: ['kg', 'kpp'], cells, maturity: (d, v) => d === 'season' && v === 'Fall' ? 'incomplete' : null}, o));
}
const one = (season = 'Summer', o = {}) => { const F = frame(); return DV.frame(Object.assign({}, F, {dims: ['crop'], cells: F.cells.filter(c => c.kv.season === season).map(c => ({k: c.k, kv: {crop: c.kv.crop}, rowCount: 1, v: c.v, st: c.st, held: c.held}))}, o)); };
// ---------------------------------------------------------------- bump: draws from rows, keeps every state cue
const b = DV.render(frame(), {mark: 'bump', x: 'season', color: 'crop', y: ['kg']}, {width: 700});
check('bump draws', !b.refused && /<svg/.test(b.html));
check('one mark per cell with a value, plus one ring for the cell without', b.marks.length === 9);
check('every mark has a role and a label (screen readers)', (b.html.match(/role="graphics-symbol"/g) || []).length === 9);
check('ranks are in the tooltips', b.marks.some(m => m.lines.some(l => /^rank #1 of 3 at Spring$/.test(l))));
check('Spring: Peas leads', b.marks.find(m => m.k === 'PeasSpring').lines.includes('rank #1 of 3 at Spring'));
check('no result is a hollow ring, never a rank', /class="dv-none"/.test(b.html) && !b.marks.find(m => m.k === 'BeansFall').lines.some(l => /rank #/.test(l)));
check('a cell with no result holds no rank (the others are ranked among themselves)', b.rowItems.find(x => x.c.k === 'BeansFall').vars.rank === '' && b.marks.find(m => m.k === 'PeasFall').lines.includes('rank #2 of 2 at Fall'));
check('partial gets the ⏸ badge', /class="dv-badge"/.test(b.html) && b.marks.find(m => m.k === 'KaleSummer').lines.some(l => /partial/.test(l)));
check('an incomplete period is hatched and says so', /class="dv-inc"/.test(b.html) && b.marks.find(m => m.k === 'PeasFall').lines.some(l => /still filling/.test(l)));
check('ribbons come from the curve row (paths with sampled points)', (b.html.match(/class="dv-rm-ribbon/g) || []).length === 5);
check('ribbons touching a held or immature cell are faded', /fill-opacity="0\.38"/.test(b.html));
check('drill keys are the cell keys', b.marks.every(m => m.k));

// ---------------------------------------------------------------- refusals come from needs.csv, through the engine
const why = (F, S) => (DV.render(F, S, {}).refused || '');
check('bump refuses one series', /needs at least 2 series/.test(why(one(), {mark: 'bump', x: 'crop', y: ['kg']})) || /needs exactly 2 dimensions/.test(why(one(), {mark: 'bump', x: 'crop', y: ['kg']})));
check('bump refuses an unordered axis, with the dimension named', /^Bump \(ranks\): Crop has no order/.test(why(frame(), {mark: 'bump', x: 'crop', color: 'season', y: ['kg']})));
check('rose refuses a ratio, by meaning', /^Rose: Kg per plot is a ratio of sums/.test(why(one(), {mark: 'rose', y: ['kpp']})));
check('rose refuses negative values', /can't be negative/.test(why(DV.frame(Object.assign({}, one(), {cells: one().cells.map((c, i) => Object.assign({}, c, {v: {kg: i ? 5 : -2}, st: {}}))})), {mark: 'rose', y: ['kg']})));
check('rose refuses a running total', /already a running total/.test(why(one('Summer', {fields: Object.assign({}, frame().fields, {kg: {name: 'Harvest', kind: 'measure', additive: true, cumulative: true}})}), {mark: 'rose', y: ['kg']})));
check('rose refuses a multi-valued dimension', /multi-valued/.test(why(one('Summer', {fields: Object.assign({}, frame().fields, {crop: {name: 'Crop', kind: 'dim', multivalued: true}})}), {mark: 'rose', y: ['kg']})));
check('lollipop refuses two dimensions, in singular/plural English', /^Lollipop: needs exactly 1 dimension\.$/.test(why(frame(), {mark: 'lollipop', y: ['kg']})));
check('the engine still refuses a restricted dimension for a rows mark', /restricted/.test(why(one('Summer', {fields: Object.assign({}, frame().fields, {crop: {name: 'Crop', kind: 'dim', restricted: true, suppress: true}})}), {mark: 'lollipop', y: ['kg']})));
check('a native target refuses a drawn-only rows mark', /isn't built into Tableau/.test(DV.render(one(), {mark: 'rose', y: ['kg']}, {target: 'tableau'}).refused || ''));
check('the picker offers rows marks with their reasons', (() => { const o = DV.options(one(), {y: ['kpp']}); const r = o.find(x => x.id === 'rose'); return r && !r.ok && /ratio of sums/.test(r.why) && o.find(x => x.id === 'lollipop').ok; })());

// ---------------------------------------------------------------- lollipop and rose draw; drag data is attached
const l = DV.render(one(), {mark: 'lollipop', y: ['kg']}, {width: 400});
check('lollipop draws a stick and a head per value', (l.html.match(/<line [^>]*data-rm-layer="1"/g) || []).length === 3 && (l.html.match(/<circle[^>]*class="dv-rm /g) || []).length === 3);
check('lollipop heads carry drag data (drag_value row) on a linear layout', l.marks.every(m => m.rowEdit && m.rowEdit.scale && m.rowEdit.scale.hi > m.rowEdit.scale.lo));
const mixed = one();
mixed.cells[0].n.kg = 2;
delete mixed.cells[1].rowCount;
const heads = DV.render(mixed, {mark: 'lollipop', y: ['kg']}, {}).marks;
check('aggregate and unknown row counts block drag while a single row remains editable',
  heads.length === 3 && heads.filter(m => m.rowEdit).length === 1 && heads.some(m => m.rowEdit?.cell === mixed.cells[2]));
check('render keeps the per-cell vars for live re-evaluation', l.rowItems && l.rowItems.length === 3 && l.rowItems[0].vars.y0 != null);
const r = DV.render(one('Spring'), {mark: 'rose', y: ['kg']}, {width: 400, height: 320});
check('rose draws an arc per value', (r.html.match(/<path[^>]*class="dv-rm dv-rm-rose"/g) || []).length === 3);
check('rose radius is a square-root scale (area carries value)', (() => { const it = r.rowItems; const a = it.find(x => x.c.v.kg === 38), b2 = it.find(x => x.c.v.kg === 6); return near(a.vars.r / b2.vars.r, Math.sqrt(38 / 6), 1e-9); })());
check('mini mode draws no text layers', !/dv-t" style="font-size:10.5px/.test(DV.render(one(), {mark: 'rose', y: ['kg']}, {mini: true, width: 80}).html));

// ---------------------------------------------------------------- the bundle is in step with the rows
const bundle = fs.readFileSync(path.join(__dirname, 'rows.bundle.js'), 'utf8');
check('rows.bundle.js matches rows/*.csv (run `node rowmarks.js --bundle`)', bundle.includes(JSON.stringify(ROWS, null, 1)));

// ---------------------------------------------------------------- fork data: can needs rows carry an existing code mark's check?
// Treemap's code check as needs rows. Same pass or refuse on every case; the words may differ (kept as data, not a gate).
const tmNeeds = 'measures:1 additive not_cumulative dims_range:1-2 no_multivalued no_negative'.split(' ').map(s => { const [k, a] = s.split(':'); return {k, a}; });
const needRows = Object.fromEntries(G.csv(ROWS.needs).map(r => [r.need, r]));
const tmRows = (F, R) => { for (const x of tmNeeds) { const f = G.TESTS[needRows[x.k].test](F, R, x.a); if (f) return x.k; } return null; };
const cases = [[frame(), {y: ['kg']}], [frame(), {y: ['kpp']}], [one(), {y: ['kg']}], [one(), {y: ['kg', 'kpp']}],
  [one('Summer', {fields: Object.assign({}, frame().fields, {kg: {name: 'H', kind: 'measure', additive: true, cumulative: true}})}), {y: ['kg']}],
  [one('Summer', {fields: Object.assign({}, frame().fields, {crop: {name: 'C', kind: 'dim', multivalued: true}})}), {y: ['kg']}],
  [DV.frame(Object.assign({}, one(), {cells: one().cells.map((c, i) => Object.assign({}, c, {v: {kg: i ? 5 : -2}, st: {}}))})), {y: ['kg']}]];
check('treemap as needs rows agrees with its code check on every case', cases.every(([F, S]) => { const R = DV.resolve(F, Object.assign({mark: 'treemap'}, S)); return !!DV.MARKS.treemap.check(F, R) === !!tmRows(F, R); }));

// C37. Check the browser slot and the actual Studio picker registration without Node's module loader.
const page = fs.readFileSync(path.join(__dirname, '../../studio.html'), 'utf8');
const browser = {console}; browser.window = browser;
const vm = require('vm');
const slot = page.indexOf('window.DVGEO_ROWS =');
const engine = page.slice(page.lastIndexOf('<script>', slot) + 8, page.indexOf('</script>', slot));
const picker = page.slice(page.indexOf('const VIZ_DV ='), page.indexOf('const ROW_GRAIN ='));
vm.runInNewContext(engine + '\n' + picker + '\nwindow.picker = {VIZ_ORDER,VIZ_DV,VIZ_META};', browser);
const studio = browser.DViz;
for (const id of ['lollipop','rose','bump','dotcompare','tickplot','rankgrid']) {
  const p = browser.picker;
  check(id + ' registered once in Studio', p.VIZ_ORDER.filter(x => x === id).length === 1 &&
    p.VIZ_DV[id] === id && p.VIZ_META[id][0] === DV.MARKS[id].label);
}
for (const mark of ['dotcompare','tickplot']) {
  const F = one('Fall');
  F.cells[0].v.kg = -5; F.cells[1].v.kg = 0;
  const r = studio.render(F, {mark, y:['kg']}, {width:400});
  const values = r.rowItems.filter(i => i.has).map(i => i.vars);
  const a = values.find(v => v.v === -5), z = values.find(v => v.v === 0);
  check(mark + ' separates negative, zero and missing', a.y > z.y && z.y === z.y0 &&
    (r.html.match(/class="dv-none"/g)||[]).length === 1 && r.marks.length === 3);
  const shapes = r.html.match(new RegExp('<' + (mark === 'tickplot' ? 'rect' : 'circle') + '[^>]*class="dv-rm dv-rm-' + mark + '[^>]*>', 'g')) || [];
  check(mark + ' centres both symbols on the value', shapes.length === 2 && shapes.every((s,i) =>
    near(+s.match(/ (?:cy|y)="([^"]+)"/)[1] + (mark === 'tickplot' ? 2 : 0), values[i].y, .06)));
}
const grid = studio.render(frame(), {mark:'rankgrid', x:'season', color:'crop', y:['kg']}, {width:700});
check('rank grid preserves ranks and missing cells without connectors', grid.marks.length === 9 &&
  grid.marks.find(m => m.k === 'PeasFall').lines.includes('rank #2 of 2 at Fall') &&
  !grid.html.includes('dv-rm-ribbon') && grid.html.includes('dv-none') &&
  (grid.html.match(/<rect [^>]*class="dv-rm dv-rm-rankgrid/g)||[]).length === 8);
check('rank grid refuses unordered categories', !!studio.render(frame(), {mark:'rankgrid', x:'crop', color:'season', y:['kg']}, {}).refused);
if (process.env.C37_BASE) {
  const base = {console}; base.window = base;
  vm.runInNewContext(engine.replace(bundle.trim(), fs.readFileSync(process.env.C37_BASE,'utf8').trim()),base);
  if (base.DViz.MARKS.rankgrid) throw Error('baseline not replaced');
  const data = one(), opts = {mark:'lollipop',y:['kg']}, ctx = {width:400};
  const measure = dv => {
    const t = performance.now();
    for (let j=0;j<500;j++) dv.render(data,opts,ctx);
    return (performance.now()-t)*2;
  };
  const times=[[],[]];
  for (let k=0;k<16;k++) for (const i of [k%2,1-k%2]) {
    const elapsed = measure(i ? studio : base.DViz);
    if(k>=3) times[i].push(elapsed);
  }
  console.log('Median microseconds per lollipop, baseline and current',times.map(t=>t.sort((a,b)=>a-b)[6]));
}


console.log(`${n} checks, ${failed.length} failed`);
process.exit(failed.length || !n ? 1 : 0);
