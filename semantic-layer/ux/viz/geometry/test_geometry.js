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
const ROW_MARKS = ['lollipop', 'dot_plot', 'tick_strip', 'bump', 'slope', 'step_ribbon', 'rank_grid', 'rose', 'radial_bar'];
ROW_MARKS.forEach(id => check(`${id} is an engine mark made of rows`, DV.MARKS[id] && DV.MARKS[id].rows));
check('rows marks sit beside the code marks, not instead of them', DV.MARKS.bar && !DV.MARKS.bar.rows && DV.MARKS.line && !DV.MARKS.line.rows);
check('native support comes from marks.csv and carries plain-words labels',
  DV.native('view', 'rose', 'tableau').level === 'drawn' && DV.native('view', 'lollipop', 'tableau').level === 'native' &&
  ROW_MARKS.every(id => DV.NATIVE.view[id] && DV.NATIVE.view[id].label === DV.MARKS[id].label && DV.NATIVE_LABELS[id] === DV.MARKS[id].label));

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
check('sigmoid steepness 0 is refused (avoids 0/0)', refusedWith(withRow('curves', 'x,sigmoid,0,,,,why'), /non-zero/));
check('bezier x1/x2 outside 0..1 is refused', refusedWith(withRow('curves', 'x,bezier,-0.1,0,0.5,1,why'), /0\.\.1/) && refusedWith(withRow('curves', 'x,bezier,0.2,0,1.2,1,why'), /0\.\.1/));
check('a formula naming anything but t is refused', refusedWith(withRow('curves', 'x,expr,"t*k",,,,why'), /"k" is not a name/));

// ---------------------------------------------------------------- the formula evaluator can't reach outside
const bad = ['process.exit(1)', 'constructor', 'this', 'globalThis', 'require("fs")', 'x["constructor"]', 'eval(1)', 'Function(1)', '__proto__', 'x.y'];
bad.forEach(s => { let threw = false; try { G.compile(s, ['x']); } catch (e) { threw = true; } check(`formula refused: ${s}`, threw); });
check('allowed functions and constants work', near(G.compile('max(1, sqrt(16)) + cos(PI)', [])({}), 3));
check('ternaries and comparisons work', G.compile("v > 3 ? 'big' : 'small'", ['v'])({v: 4}) === 'big');
check('hasOwnProperty on the function table: "toString" is not callable', (() => { try { G.compile('toString(1)', []); return false; } catch (e) { return /not a function/.test(e.message); } })());

// ---------------------------------------------------------------- ramps equal the engine's hard-coded ones and wire live into viz.js
const at = [0, .05, .1, .25, .33, .5, .66, .75, .9, 1];
check('heat_red row == viz.js code heatRed', at.every(p => G.ramp('heat_red')(p) === DV._h.codeRamps.heat_red(p)));
check('heat_blue row == viz.js code heatBlue', at.every(p => G.ramp('heat_blue')(p) === DV._h.codeRamps.heat_blue(p)));
check('seq_violet row == viz.js code seqP, clamp included', [...at, -.2, 1.3].every(p => G.ramp('seq_violet')(p) === DV._h.codeRamps.seq_violet(p)));
check('ramps are wired live into DV._ramps and DV.seq', (() => {
  if (!DV._ramps || DV.seq !== G.ramp('seq_violet')) return false;
  const saved = DV._ramps.heat_red;
  try { DV._ramps.heat_red = () => 'rgb(1,2,3)'; return DV._h.heatRed(0.5) === 'rgb(1,2,3)'; }
  finally { DV._ramps.heat_red = saved; }
})());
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
check('duplicate mark id is refused', refusedWith(withRow('marks', 'lollipop,L2,Compare,xy,,measures:1 dims:1,1,tooltip,drawn,drawn,,,why'), /duplicate/));
check('orphan layer naming unknown mark is refused', refusedWith(withRow('layers', 'ghost_mark,1,circle,cell,mark,,"cx=x; cy=y; r=3",fill=color,w'), /unknown mark "ghost_mark"/));
check('malformed vars without = or prototype var name is refused',
  refusedWith(zz('zz,Z,G,xy,badvar,measures:1,1,tooltip,drawn,drawn,,,why', okLayer), /not name=formula/) &&
  refusedWith(zz('zz,Z,G,xy,__proto__=1,measures:1,1,tooltip,drawn,drawn,,,why', okLayer), /not a valid var name/));
check('polar pair layer cannot use cartesian xa', refusedWith(zz('zz,Z,G,radial,,measures:1,1,tooltip,drawn,drawn,,,why',
  'zz,1,line,pair,deco,,"x1=xa; y1=ya; x2=xb; y2=yb",stroke=color,w\nzz,2,arc,cell,mark,,"cx=cx; cy=cy; r0=4; r1=r; a0=a0; a1=a1",fill=xcolor,w'), /"xa" is not a name/));
check('checks.csv refuses unknown mark, unknown need, or empty needs',
  refusedWith(withRow('checks', 'no_such_mark,measures:1,why'), /unknown or non-code mark/) &&
  refusedWith(withRow('checks', 'map,measures:1 telepathy,why'), /unknown need "telepathy"/) &&
  refusedWith(withRow('checks', 'map,,why'), /needs list is empty/));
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

// ---------------------------------------------------------------- six new zero-code row marks
const dp = DV.render(one(), {mark: 'dot_plot', y: ['kg']}, {width: 400});
check('dot_plot draws guide + circle marks and attaches drag_value', !dp.refused && (dp.html.match(/<circle[^>]*class="dv-rm dv-rm-dot_plot"/g) || []).length === 3 && dp.marks.every(m => m.rowEdit));
const highSpread = DV.frame({fields: {cat: {name: 'Cat', kind: 'dim'}, v: {name: 'V', kind: 'measure', additive: true}}, dims: ['cat'], meas: ['v'],
  cells: [{k: 'a', kv: {cat: 'A'}, v: {v: 100}, rowCount: 1}, {k: 'b', kv: {cat: 'B'}, v: {v: 112}, rowCount: 1}, {k: 'c', kv: {cat: 'C'}, v: {v: 120}, rowCount: 1}]});
check('dot_plot xy_free fits the data range without forcing zero', DV.render(highSpread, {mark: 'dot_plot', y: ['v']}, {width: 400}).marks[0].rowEdit.scale.lo > 50);
const flatF = DV.frame({fields: {cat: {name: 'Cat', kind: 'dim'}, v: {name: 'V', kind: 'measure', additive: true}}, dims: ['cat'], meas: ['v'],
  cells: [{k: 'a', kv: {cat: 'A'}, v: {v: 42}, rowCount: 1}, {k: 'b', kv: {cat: 'B'}, v: {v: 42}, rowCount: 1}]});
const emptyF = DV.frame({fields: {cat: {name: 'Cat', kind: 'dim'}, v: {name: 'V', kind: 'measure', additive: true}}, dims: ['cat'], meas: ['v'],
  cells: [{k: 'a', kv: {cat: 'A'}, v: {v: null}}, {k: 'b', kv: {cat: 'B'}, v: {v: null}}]});
check('xy_free handles constant and all-missing frames with no NaN or Infinity',
  !/NaN|Infinity/.test(DV.render(flatF, {mark: 'dot_plot', y: ['v']}, {width: 400}).html) &&
  !/NaN|Infinity/.test(DV.render(emptyF, {mark: 'dot_plot', y: ['v']}, {width: 400}).html));

const ts = DV.render(one(), {mark: 'tick_strip', y: ['kg']}, {width: 400});
check('tick_strip draws rect marks with drag_value and uses hollow ring for no-result',
  !ts.refused && (ts.html.match(/<rect[^>]*class="dv-rm dv-rm-tick_strip"/g) || []).length === 3 &&
  /class="dv-none"/.test(DV.render(one('Fall'), {mark: 'tick_strip', y: ['kg']}, {width: 400}).html) &&
  !/<rect[^>]*class="dv-none-m/.test(DV.render(one('Fall'), {mark: 'tick_strip', y: ['kg']}, {width: 400}).html));

const sl = DV.render(frame(), {mark: 'slope', x: 'season', color: 'crop', y: ['kg']}, {width: 600});
check('slope draws smoothstep ribbons + marks and refuses unordered x',
  !sl.refused && (sl.html.match(/class="dv-rm-ribbon/g) || []).length === 5 && sl.marks.length === 9 &&
  /has no order/.test(why(frame(), {mark: 'slope', x: 'crop', color: 'season', y: ['kg']})));

const st1 = DV.render(DV.frame(Object.assign({}, frame(), {dims: ['season'], cells: frame().cells.filter(c => c.kv.crop === 'Peas').map(c => ({k: c.k, kv: {season: c.kv.season}, v: c.v, rowCount: 1}))})), {mark: 'step_ribbon', x: 'season', y: ['kg']}, {width: 500});
const st2 = DV.render(frame(), {mark: 'step_ribbon', x: 'season', color: 'crop', y: ['kg']}, {width: 600});
check('step_ribbon draws step ribbons on both 1-dim and 2-dim ordered frames',
  !st1.refused && (st1.html.match(/class="dv-rm-ribbon/g) || []).length === 2 &&
  !st2.refused && (st2.html.match(/class="dv-rm-ribbon/g) || []).length === 5 &&
  /has no order/.test(why(one(), {mark: 'step_ribbon', x: 'crop', y: ['kg']})));

const rg = DV.render(frame(), {mark: 'rank_grid', x: 'season', color: 'crop', y: ['kg']}, {width: 600});
check('rank_grid draws rank tiles + text, keeps hollow ring for no-result and refuses 1 series',
  !rg.refused && (rg.html.match(/<rect[^>]*class="dv-rm dv-rm-rank_grid"/g) || []).length === 8 &&
  /class="dv-none"/.test(rg.html) && /needs/.test(why(one(), {mark: 'rank_grid', x: 'crop', y: ['kg']})));

const rb = DV.render(one('Spring'), {mark: 'radial_bar', y: ['kg']}, {width: 400, height: 320});
check('radial_bar draws annular sectors and refuses ratios and negatives',
  !rb.refused && (rb.html.match(/<path[^>]*class="dv-rm dv-rm-radial_bar"/g) || []).length === 3 &&
  /ratio of sums/.test(why(one(), {mark: 'radial_bar', y: ['kpp']})) &&
  /can't be negative/.test(why(DV.frame(Object.assign({}, one(), {cells: one().cells.map((c, i) => Object.assign({}, c, {v: {kg: i ? 5 : -2}, st: {}}))})), {mark: 'radial_bar', y: ['kg']})));
check('radial_bar outer radius preserves exact annular area proportionality (r1^2 - r0^2 ~ v)', (() => {
  const it = rb.rowItems, a = it.find(x => x.c.v.kg === 38), b2 = it.find(x => x.c.v.kg === 6);
  const areaA = a.vars.r1 * a.vars.r1 - a.vars.r0 * a.vars.r0, areaB = b2.vars.r1 * b2.vars.r1 - b2.vars.r0 * b2.vars.r0;
  return near(areaA / areaB, 38 / 6, 1e-9);
})());
const zeroF = DV.frame({fields: {cat: {name: 'Cat', kind: 'dim'}, v: {name: 'V', kind: 'measure', additive: true}}, dims: ['cat'], meas: ['v'],
  cells: [{k: 'a', kv: {cat: 'A'}, v: {v: 20}, rowCount: 1}, {k: 'b', kv: {cat: 'B'}, v: {v: 0}, rowCount: 1}]});
check('radial_bar draws confirmed zero as a visible hairline (r1 > r0)', (() => {
  const zr = DV.render(zeroF, {mark: 'radial_bar', y: ['v']}, {width: 360, height: 320});
  const z = zr.rowItems.find(x => x.c.v.v === 0);
  return z && z.vars.r1 > z.vars.r0;
})());
const gridF = DV.frame({fields: {cat: {name: 'Cat', kind: 'dim'}, v: {name: 'V', kind: 'measure', additive: true}}, dims: ['cat'], meas: ['v'],
  cells: [{k: 'a', kv: {cat: 'A'}, v: {v: 5}, rowCount: 1}, {k: 'b', kv: {cat: 'B'}, v: {v: 10}, rowCount: 1}, {k: 'c', kv: {cat: 'C'}, v: {v: 20}, rowCount: 1}]});
check('radial_bar grid circles and labels match 25%, 50% and 100% bar radii (annular transform)', (() => {
  const res = DV.render(gridF, {mark: 'radial_bar', y: ['v']}, {width: 360, height: 320});
  const grids = [...res.html.matchAll(/<circle[^>]*r="([0-9.]+)" class="dv-grid"/g)].map(m => +m[1]);
  const labs = [...res.html.matchAll(/<text[^>]*y="([0-9.]+)"[^>]*class="dv-t dv-ax dv-halo">([^<]+)<\/text>/g)].map(m => ({y: +m[1], t: m[2]}));
  const byV = v => res.rowItems.find(x => x.c.v.v === v);
  const cy = byV(20).vars.cy;
  return grids.length === 3 && labs.length === 3 &&
    near(grids[0], byV(5).vars.r1, 0.15) && near(grids[1], byV(10).vars.r1, 0.15) && near(grids[2], byV(20).vars.r1, 0.15) &&
    near(labs[0].y, cy - byV(5).vars.r1 - 3, 0.15) && near(labs[1].y, cy - byV(10).vars.r1 - 3, 0.15) && near(labs[2].y, cy - byV(20).vars.r1 - 3, 0.15);
})());
check('rose keeps zero inner radius and matches 25%, 50% and 100% labelled rings', (() => {
  const res = DV.render(gridF, {mark: 'rose', y: ['v']}, {width: 360, height: 320});
  const grids = [...res.html.matchAll(/<circle[^>]*r="([0-9.]+)" class="dv-grid"/g)].map(m => +m[1]);
  const byV = v => res.rowItems.find(x => x.c.v.v === v);
  return grids.length === 3 && !byV(20).vars.r0 &&
    near(grids[0], byV(5).vars.r, 0.15) && near(grids[1], byV(10).vars.r, 0.15) && near(grids[2], byV(20).vars.r, 0.15);
})());

// ---------------------------------------------------------------- high-density polar wedge orientation (no reversal/collapse)
const densePolarFrame = count => DV.frame({
  fields: {cat: {name: 'Cat', kind: 'dim'}, v: {name: 'V', kind: 'measure', additive: true}},
  dims: ['cat'], meas: ['v'],
  cells: Array.from({length: count}, (_, i) => ({k: 'c' + i, kv: {cat: 'c' + i}, v: {v: 1}, rowCount: 1})),
});
const countBadArcs = (paths, cx, cy) => paths.filter(p => {
  const m = p.match(/d="M([\d.-]+),([\d.-]+)A[^ ]+ 0 ([01]) 1 ([\d.-]+),([\d.-]+)/);
  if (!m) return true;
  const [, x, y, big, X, Y] = m.map(Number);
  return big === 0 ? (x - cx) * (Y - cy) - (y - cy) * (X - cx) <= 0 : (x === X && y === Y);
}).length;
['radial_bar', 'rose'].forEach(mark => {
  const counts = [1, 12, 89, 90, 261, 262, 300];
  check(`${mark} keeps strictly forward non-collapsed wedges across 1..300 categories`, counts.every(cnt => {
    const res = DV.render(densePolarFrame(cnt), {mark, y: ['v']}, {width: 800, height: 640});
    if (res.refused) return false;
    const {cx, cy} = res.rowItems[0].vars;
    const allPaths = res.html.match(/<path [^>]+>/g) || [];
    const marks = allPaths.filter(p => p.includes(`class="dv-rm dv-rm-${mark}"`));
    if (marks.length !== cnt || countBadArcs(marks, cx, cy) !== 0) return false;
    if (mark === 'radial_bar') {
      const base = allPaths.filter(p => p.includes('data-rm-layer="1"'));
      if (base.length !== cnt || countBadArcs(base, cx, cy) !== 0) return false;
    }
    return true;
  }));
});

// ---------------------------------------------------------------- the bundle is in step with the rows
const bundle = fs.readFileSync(path.join(__dirname, 'rows.bundle.js'), 'utf8');
check('rows.bundle.js matches rows/*.csv (run `node rowmarks.js --bundle`)', bundle.includes(JSON.stringify(ROWS, null, 1)));

// ---------------------------------------------------------------- ported check()s: all 12 code marks driven by checks.csv
const PORTED = ['bar', 'line', 'area', 'combo', 'point', 'heat', 'kpi', 'box', 'hist', 'treemap', 'waterfall', 'waffle'];
check('all 12 code marks run their check() from checks.csv',
  PORTED.every(id => DV.MARKS[id] && DV.MARKS[id].checkFromRows && typeof DV.MARKS[id]._codeCheck === 'function'));

const baseF = frame();
const withRows = (F, fn = () => [1, 2, 3]) => DV.frame(Object.assign({}, F, {rowsOf: fn}));
const f3 = DV.frame({
  fields: {
    season: {name: 'Season', kind: 'dim', time: 'valid', order: seasons},
    crop: {name: 'Crop', kind: 'dim'},
    plot: {name: 'Plot', kind: 'dim'},
    kg: {name: 'Harvest', kind: 'measure', additive: true},
    kpp: {name: 'Kg per plot', kind: 'measure', ratio: true, additive: false},
  },
  dims: ['season', 'crop', 'plot'], meas: ['kg', 'kpp'],
  cells: [{k: '1', kv: {season: 'Spring', crop: 'Peas', plot: 'North'}, v: {kg: 10, kpp: 3}}],
});
const f0 = DV.frame({fields: {kg: {name: 'Harvest', kind: 'measure', additive: true}}, dims: [], meas: ['kg'], cells: [{k: 'all', kv: {}, v: {kg: 10}}]});
const fNoMeas = DV.frame({fields: {crop: {name: 'Crop', kind: 'dim'}}, dims: ['crop'], meas: [], cells: [{k: '1', kv: {crop: 'Peas'}, v: {}}]});
const fTime1 = DV.frame(Object.assign({}, baseF, {dims: ['season'], cells: baseF.cells.filter(c => c.kv.crop === 'Peas').map(c => ({k: c.k, kv: {season: c.kv.season}, v: c.v}))}));
const fCum = one('Summer', {fields: Object.assign({}, baseF.fields, {kg: {name: 'H', kind: 'measure', additive: true, cumulative: true}})});
const fMulti = one('Summer', {fields: Object.assign({}, baseF.fields, {crop: {name: 'C', kind: 'dim', multivalued: true}})});
const fMulti2 = DV.frame(Object.assign({}, baseF, {fields: Object.assign({}, baseF.fields, {crop: {name: 'C', kind: 'dim', multivalued: true}})}));
const fNeg = DV.frame(Object.assign({}, one(), {cells: one().cells.map((c, i) => Object.assign({}, c, {v: {kg: i ? 5 : -2}, st: {}}))}));
const fNeg2 = DV.frame(Object.assign({}, baseF, {cells: baseF.cells.map((c, i) => Object.assign({}, c, {v: {kg: i ? 5 : -2, kpp: 1}, st: {}}))}));
const parityCases = [
  ['2d time+cat, 1 additive', baseF, {y: ['kg']}],
  ['2d time+cat, 1 ratio', baseF, {y: ['kpp']}],
  ['2d time+cat, 2 measures', baseF, {y: ['kg', 'kpp']}],
  ['2d unordered x', baseF, {x: 'crop', color: 'season', y: ['kg']}],
  ['1d unordered, 1 additive', one(), {y: ['kg']}],
  ['1d unordered, 1 ratio', one(), {y: ['kpp']}],
  ['1d unordered, 2 measures', one(), {y: ['kg', 'kpp']}],
  ['1d time, 1 additive', fTime1, {y: ['kg']}],
  ['1d time, 2 measures', fTime1, {y: ['kg', 'kpp']}],
  ['1d cumulative', fCum, {y: ['kg']}],
  ['1d multivalued', fMulti, {y: ['kg']}],
  ['2d multivalued', fMulti2, {y: ['kg']}],
  ['1d negative', fNeg, {y: ['kg']}],
  ['2d time negative', fNeg2, {y: ['kg']}],
  ['3d unnested', f3, {y: ['kg']}],
  ['3d nested x', f3, {x: ['crop', 'season'], color: 'plot', y: ['kg']}],
  ['3d faceted', f3, {x: 'season', color: 'crop', facet: 'plot', y: ['kg']}],
  ['0d 1 measure', f0, {y: ['kg']}],
  ['1d 0 measures', fNoMeas, {y: []}],
  ['1d row-level additive', withRows(one()), {y: ['kg']}],
  ['1d row-level ratio', withRows(one()), {y: ['kpp']}],
  ['2d row-level additive', withRows(baseF), {y: ['kg']}],
  ['0d row-level additive', withRows(f0), {y: ['kg']}],
];
PORTED.forEach(id => {
  const mismatches = [];
  parityCases.forEach(([cname, F, S]) => {
    const R = DV.resolve(F, Object.assign({mark: id}, S));
    const got = !!DV.MARKS[id].check(F, R), want = !!DV.MARKS[id]._codeCheck(F, R);
    if (got !== want) mismatches.push(`${cname}: rows=${got} code=${want}`);
  });
  check(`ported check() for ${id} matches code across all ${parityCases.length} cases`, mismatches.length === 0);
  if (mismatches.length) console.log('  mismatches for', id, mismatches);
});

// ---------------------------------------------------------------- Studio loading wiring check
const slots = fs.readFileSync(path.join(__dirname, '..', '..', 'studio_slots.csv'), 'utf8');
const appHtml = fs.readFileSync(path.join(__dirname, '..', '..', 'app.html'), 'utf8');
check('Studio studio_slots.csv loads rows.bundle.js and rowmarks.js after viz.js',
  /viz\/viz\.js\|viz\/geometry\/rows\.bundle\.js\|viz\/geometry\/rowmarks\.js/.test(slots));
check('Studio app.html dynamically registers row marks from DViz.MARKS',
  /DViz\.MARKS.*m\.rows/.test(appHtml));

console.log(`${n} checks, ${failed.length} failed`);
process.exit(failed.length || !n ? 1 : 0);
