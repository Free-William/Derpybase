// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Marks made of rows (DRAFT, fork claude/geometry-rows). The chart engine's marks used to be a closed list written
// in code, each drawing its own geometry. Here a mark is rows (see geometry/README.md):
//   marks.csv        the mark: label, layout, the semantic needs it checks, its score, interactions, native support
//   layers.csv       what it draws: a primitive per cell, per series or per neighbouring pair, channels as formulas
//   needs.csv        each need's test and the refusal it says, in words
//   checks.csv       code marks' semantic checks expressed as the same needs rows
//   curves.csv       parametric curves (sigmoid, bezier, power, step... or any formula in t)
//   ramps.csv        colour ramps: two stops and a curve
//   primitives.csv   shape primitives: rect, circle, line, text, ribbon, arc
//   layouts.csv      coordinate frames: xy, rank, radial
//   states.csv       how each cell state is shown (badge, hatch, ring, skip)
//   interactions.csv interaction modules a mark attaches by name
// What stays code: the curve families, the primitive writers, the layouts' scales, the need tests, and a small safe
// formula evaluator (no eval, no globals: only the names a layer may use). Every formula is compiled when the rows
// load, and a row naming anything unknown is refused then, not when a chart is drawn.
//
// Runs in node (module.exports, reads the CSVs) and in the browser after viz.js (reads window.DVGEO_ROWS, written by
// `node rowmarks.js --bundle`).
(function (root) {
  'use strict';
  const DV = root.DViz || (typeof module !== 'undefined' && typeof require === 'function' ? require(process.env.VIZ_JS || require('path').join(__dirname, '..', 'viz.js')) : null);
  if (!DV) throw new Error('rowmarks.js needs viz.js loaded first');
  const G = {};
  const H = () => DV._h;

  // ------------------------------------------------------------------ CSV (quoted fields, doubled quotes)
  G.csv = function (text) {
    const out = []; let row = [], f = '', q = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; continue; }
      if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; } else if (c === '\n' || c === '\r') { if (c === '\r' && text[i + 1] === '\n') i++; row.push(f); f = ''; if (row.length > 1 || row[0] !== '') out.push(row); row = []; } else f += c;
    }
    if (f !== '' || row.length) { row.push(f); out.push(row); }
    const head = out.shift() || [];
    return out.map(r => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ''])));
  };

  // ------------------------------------------------------------------ a safe formula evaluator
  // numbers, 'strings', names, + - * / %, comparisons, && || !, a ? b : c, and calls to the functions below.
  // compile(src, names) refuses any name not in `names` or FN, so a row can't reach anything else.
  const FN = {min: Math.min, max: Math.max, abs: Math.abs, sqrt: Math.sqrt, pow: Math.pow, exp: Math.exp, log: Math.log,
    sin: Math.sin, cos: Math.cos, atan2: Math.atan2, floor: Math.floor, round: Math.round, clamp: (v, a, b) => Math.max(a, Math.min(b, v))};
  const CONST = {PI: Math.PI};
  function lex(s) {
    const t = []; let i = 0;
    while (i < s.length) {
      const c = s[i];
      if (/\s/.test(c)) { i++; continue; }
      let m;
      if ((m = /^(\d+\.?\d*|\.\d+)(e[+-]?\d+)?/i.exec(s.slice(i)))) { t.push({k: 'n', v: +m[0]}); i += m[0].length; continue; }
      if ((m = /^[A-Za-z_]\w*/.exec(s.slice(i)))) { t.push({k: 'id', v: m[0]}); i += m[0].length; continue; }
      if (c === "'") { const j = s.indexOf("'", i + 1); if (j < 0) throw new Error(`unclosed quote in "${s}"`); t.push({k: 's', v: s.slice(i + 1, j)}); i = j + 1; continue; }
      if ((m = /^(<=|>=|==|!=|&&|\|\||[-+*/%()<>!?:,])/.exec(s.slice(i)))) { t.push({k: 'op', v: m[0]}); i += m[0].length; continue; }
      throw new Error(`can't read "${c}" in "${s}"`);
    }
    return t;
  }
  G.compile = function (src, names) {
    src = String(src).trim();
    if (/^#[0-9a-f]{3,8}$/i.test(src)) { const lit = src; return Object.assign(() => lit, {src, uses: []}); }   // a colour literal
    const t = lex(src); let p = 0; const uses = new Set();
    const peek = v => t[p] && t[p].k === 'op' && t[p].v === v, eat = v => { if (!peek(v)) throw new Error(`expected "${v}" in "${src}"`); p++; };
    const bin = (next, ops) => () => { let a = next(); while (t[p] && t[p].k === 'op' && ops.includes(t[p].v)) { const o = t[p++].v, b = next(), l = a;
      a = {'+': e => l(e) + b(e), '-': e => l(e) - b(e), '*': e => l(e) * b(e), '/': e => l(e) / b(e), '%': e => l(e) % b(e), '<': e => l(e) < b(e), '>': e => l(e) > b(e), '<=': e => l(e) <= b(e), '>=': e => l(e) >= b(e), '==': e => l(e) === b(e), '!=': e => l(e) !== b(e), '&&': e => l(e) && b(e), '||': e => l(e) || b(e)}[o]; } return a; };
    const primary = () => {
      const k = t[p]; if (!k) throw new Error(`"${src}" ends too soon`);
      if (k.k === 'n' || k.k === 's') { p++; const v = k.v; return () => v; }
      if (k.k === 'op' && k.v === '(') { p++; const e = ternary(); eat(')'); return e; }
      if (k.k === 'op' && (k.v === '-' || k.v === '!')) { p++; const e = primary(); return k.v === '-' ? x => -e(x) : x => !e(x); }
      if (k.k === 'id') {
        p++;
        if (peek('(')) { p++; if (!Object.prototype.hasOwnProperty.call(FN, k.v)) throw new Error(`"${k.v}" is not a function a row may call (${Object.keys(FN).join(', ')})`);
          const args = []; if (!peek(')')) { args.push(ternary()); while (peek(',')) { p++; args.push(ternary()); } } eat(')'); const f = FN[k.v]; return e => f(...args.map(a => a(e))); }
        if (Object.prototype.hasOwnProperty.call(CONST, k.v)) { const v = CONST[k.v]; return () => v; }
        if (!names.includes(k.v)) throw new Error(`"${k.v}" is not a name this row can use (${names.join(', ')})`);
        uses.add(k.v); const n = k.v; return e => e[n];
      }
      throw new Error(`unexpected "${k.v}" in "${src}"`);
    };
    const mul = bin(primary, ['*', '/', '%']), add = bin(mul, ['+', '-']), cmp = bin(add, ['<', '>', '<=', '>=', '==', '!=']), and = bin(cmp, ['&&']), or = bin(and, ['||']);
    function ternary() { const c = or(); if (peek('?')) { p++; const a = ternary(); eat(':'); const b = ternary(); return e => c(e) ? a(e) : b(e); } return c; }
    const f = ternary(); if (p !== t.length) throw new Error(`unexpected "${t[p].v}" in "${src}"`);
    return Object.assign(f, {src, uses: [...uses]});
  };
  // "a=1; b=x+2" -> {a: fn, b: fn}
  const binds = (s, names, what) => { const o = {}; String(s || '').split(';').map(x => x.trim()).filter(Boolean).forEach(kv => { const i = kv.indexOf('='); if (i < 1) throw new Error(`${what}: "${kv}" is not name=formula`); o[kv.slice(0, i).trim()] = G.compile(kv.slice(i + 1), names); }); return o; };

  // ------------------------------------------------------------------ curve families: f(t) for t in 0..1
  function bezier(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx, cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const X = s => ((ax * s + bx) * s + cx) * s, Y = s => ((ay * s + by) * s + cy) * s, dX = s => (3 * ax * s + 2 * bx) * s + cx;
    return t => { let s = t; for (let i = 0; i < 8; i++) { const e = X(s) - t, d = dX(s); if (Math.abs(e) < 1e-7 || Math.abs(d) < 1e-7) break; s -= e / d; }
      if (s < 0 || s > 1 || Math.abs(X(s) - t) > 1e-5) { let lo = 0, hi = 1; s = t; for (let i = 0; i < 40; i++) { if (X(s) < t) lo = s; else hi = s; s = (lo + hi) / 2; } } return Y(s); };
  }
  G.FAMILIES = {
    linear: {params: 0, make: () => t => t},
    step: {params: 1, make: ([a]) => t => t < a ? 0 : 1},
    smoothstep: {params: 0, make: () => t => t * t * (3 - 2 * t)},
    sigmoid: {params: 1, make: ([k]) => { if (!k) throw new Error('sigmoid steepness must be non-zero'); const s = x => 1 / (1 + Math.exp(-k * (x - .5))), a = s(0), b = s(1); return t => (s(t) - a) / (b - a); }},
    bezier: {params: 4, make: ([a, b, c, d]) => { if (a < 0 || a > 1 || c < 0 || c > 1) throw new Error('bezier x1 and x2 must lie in 0..1'); return bezier(a, b, c, d); }},
    power: {params: 1, make: ([p]) => t => Math.pow(Math.max(0, t), p)},
    expr: {params: 'formula', make: ([f]) => { const c = G.compile(f, ['t']); return t => c({t}); }},
  };

  // ------------------------------------------------------------------ need tests (the refusal words are rows)
  const valuesOf = (F, d) => DV.valuesOf(F, d);
  G.TESTS = {
    measures_eq: (F, R, n) => R.y.length === +n ? null : {},
    measures_min: (F, R, n) => R.y.length >= +n ? null : {},
    dims_eq: (F, R, n) => F.dims.length === +n ? null : {},
    dims_between: (F, R, n) => { const [a, b] = String(n).split('-').map(Number); return F.dims.length >= a && F.dims.length <= b ? null : {}; },
    x_single: (F, R) => R.x && !Array.isArray(R.x) ? null : {},
    x_any: (F, R) => R.x && (!Array.isArray(R.x) || R.x.length) ? null : {},
    no_extra: (F, R) => !R.extra.length ? null : {d: R.extra.map(d => H().nameOf(F, d)).join(', '), dRaw: true},
    no_split: (F, R) => !(R.color || R.extra.length || R.facet) ? null : {d: R.color || R.extra[0] || R.facet, x: R.x && !Array.isArray(R.x) ? R.x : null},
    x_ordered: (F, R) => R.x && !Array.isArray(R.x) && (H().isTime(F, R.x) || H().fld(F, R.x).order) ? null : {d: R.x && !Array.isArray(R.x) ? R.x : null},
    x_time: (F, R) => R.x && !Array.isArray(R.x) && H().isTime(F, R.x) ? null : {d: Array.isArray(R.x) ? R.x[0] : R.x},
    additive: (F, R) => { const m = R.y.find(m => !H().additive(F, m)); return m ? {m} : null; },
    not_cumulative: (F, R) => { const m = R.y.find(m => H().fld(F, m).cumulative); return m ? {m} : null; },
    no_negative: (F, R) => H().negIn(F, R.y) ? {} : null,
    no_multivalued: (F, R) => { const d = F.dims.find(d => H().fld(F, d).multivalued); return d ? {d} : null; },
    no_multivalued_axis: (F, R) => { const d = H().multiIn(F, R); return d ? {d} : null; },
    dims_none_or_time: F => F.dims.length === 0 || (F.dims.length === 1 && H().isTime(F, F.dims[0])) ? null : {},
    series_min: (F, R, n) => R.color && valuesOf(F, R.color).length >= +n ? null : {},
    row_level: F => F.rowsOf ? null : {},
    not_ratio: (F, R) => { const m = R.y.find(m => H().fld(F, m).ratio); return m ? {m} : null; },
  };

  // ------------------------------------------------------------------ layouts: the names each layer may use
  const NAMES = {
    common: ['v', 'i', 'j', 'n', 'label', 'series', 'color', 'xcolor', 'state', 'W', 'H', 'X0', 'X1', 'Y0', 'Y1'],
    cart: ['x', 'y', 'y0', 'bw', 'step', 'rank', 'nseries'],
    polar: ['cx', 'cy', 'r', 'rmax', 'a0', 'a1', 'am'],
    pair: ['xa', 'ya', 'xb', 'yb', 'va', 'vb', 'ranka', 'rankb'],
  };
  const namesFor = (layout, each, markVars) => [...NAMES.common, ...(layout.polar ? NAMES.polar : NAMES.cart), ...(each === 'pair' && !layout.polar ? NAMES.pair : []), ...markVars];

  // ------------------------------------------------------------------ primitives: channels in, SVG out
  const r1 = x => Math.round(x * 10) / 10;
  function sample(curve, x0, y0, x1, y1, n = 24) { const pts = []; for (let k = 0; k <= n; k++) { const t = k / n; pts.push([x0 + (x1 - x0) * t, y0 + (y1 - y0) * curve(t), t]); } return pts; }
  const styleAttr = st => Object.entries(st).map(([k, v]) => ` ${k === 'opacity' ? 'fill-opacity' : k}="${DV.esc(v)}"`).join('');
  G.PRIM = {
    rect: (c, st, a) => `<rect x="${r1(c.x)}" y="${r1(c.y)}" width="${r1(Math.max(0, c.w))}" height="${r1(Math.max(0, c.h))}" rx="${r1(c.rx || 0)}"${styleAttr(st)}${a}/>`,
    circle: (c, st, a) => `<circle cx="${r1(c.cx)}" cy="${r1(c.cy)}" r="${r1(Math.max(0, c.r))}"${styleAttr(st)}${a}/>`,
    line: (c, st, a) => `<line x1="${r1(c.x1)}" y1="${r1(c.y1)}" x2="${r1(c.x2)}" y2="${r1(c.y2)}" stroke-width="${c.width || 1.5}" stroke-linecap="round"${styleAttr(st)}${a}/>`,
    text: (c, st, a) => `<text x="${r1(c.x)}" y="${r1(c.y)}" text-anchor="${DV.esc(c.anchor || 'start')}" class="dv-t" style="font-size:${c.size || 11}px;fill:${DV.esc(st.fill || '#45454d')};font-weight:600"${a}>${DV.esc(c.s)}</text>`,
    ribbon: (c, st, a, curve) => { const pts = sample(curve, c.x0, c.y0, c.x1, c.y1), w = t => (c.w0 + (c.w1 - c.w0) * t) / 2;
      // offset along the normal, so a steep stretch keeps its thickness
      const nrm = pts.map((p, k) => { const q = pts[Math.max(0, k - 1)], r = pts[Math.min(pts.length - 1, k + 1)], dx = r[0] - q[0], dy = r[1] - q[1], l = Math.hypot(dx, dy) || 1; return [-dy / l, dx / l]; });
      const up = pts.map(([x, y, t], k) => `${r1(x + nrm[k][0] * w(t))},${r1(y + nrm[k][1] * w(t))}`), dn = pts.map(([x, y, t], k) => `${r1(x - nrm[k][0] * w(t))},${r1(y - nrm[k][1] * w(t))}`).reverse();
      return `<path d="M${up.join('L')}L${dn.join('L')}Z"${styleAttr(st)}${a}/>`; },
    arc: (c, st, a) => { const P = (r, ang) => [c.cx + r * Math.sin(ang), c.cy - r * Math.cos(ang)], big = c.a1 - c.a0 > Math.PI ? 1 : 0;
      const [ax, ay] = P(c.r1, c.a0), [bx, by] = P(c.r1, c.a1), [cx2, cy2] = P(c.r0, c.a1), [dx, dy] = P(c.r0, c.a0);
      return `<path d="M${r1(ax)},${r1(ay)}A${r1(c.r1)},${r1(c.r1)} 0 ${big} 1 ${r1(bx)},${r1(by)}L${r1(cx2)},${r1(cy2)}A${r1(c.r0)},${r1(c.r0)} 0 ${big} 0 ${r1(dx)},${r1(dy)}Z"${styleAttr(st)}${a}/>`; },
  };
  // where a badge or a hollow ring goes for each primitive
  const ANCHOR = {rect: c => [c.x + c.w / 2, c.y - 7], circle: c => [c.cx, c.cy - c.r - 7], line: c => [c.x2, c.y2 - 9], text: c => [c.x, c.y - 12], ribbon: c => [c.x1, c.y1 - 9], arc: c => { const am = (c.a0 + c.a1) / 2, rr = Math.max(c.r0 + 6, c.r1 - 10); return [c.cx + rr * Math.sin(am), c.cy - rr * Math.cos(am)]; }};
  const TREATMENTS = ['draw', 'badge', 'hatch', 'ring', 'skip'];
  const ATTACH = ['wire', 'css', 'rowdrag'];

  // ------------------------------------------------------------------ load: rows -> compiled marks (or a list of refusals)
  const BAD_VARS = new Set(['__proto__', 'constructor', 'prototype']);
  G.load = function (src) {
    const T = {}; Object.keys(src).forEach(k => { T[k] = typeof src[k] === 'string' ? G.csv(src[k]) : src[k]; });
    const errs = [], need = (cond, msg) => { if (!cond) errs.push(msg); return cond; };
    const uniq = (rows, key, file) => { const seen = new Set(); (rows || []).forEach(r => { const k = r[key]; if (!need(k && !seen.has(k), `${file}: duplicate or empty ${key} "${k}"`)) return; seen.add(k); }); };
    const by = (rows, key) => Object.fromEntries((rows || []).map(r => [r[key], r]));
    uniq(T.curves, 'curve', 'curves.csv'); uniq(T.ramps, 'ramp', 'ramps.csv'); uniq(T.needs, 'need', 'needs.csv');
    uniq(T.states, 'state', 'states.csv'); uniq(T.primitives, 'primitive', 'primitives.csv'); uniq(T.interactions, 'interaction', 'interactions.csv');
    uniq(T.layouts, 'layout', 'layouts.csv'); uniq(T.marks, 'mark', 'marks.csv'); uniq(T.checks, 'mark', 'checks.csv');
    const C = {curves: {}, ramps: {}, needs: by(T.needs, 'need'), layouts: {}, states: by(T.states, 'state'), prims: by(T.primitives, 'primitive'), inter: by(T.interactions, 'interaction'), marks: {}, checks: {}};
    (T.curves || []).forEach(r => { const fam = G.FAMILIES[r.family]; if (!need(fam, `curves.csv ${r.curve}: unknown family "${r.family}" (${Object.keys(G.FAMILIES).join(', ')})`)) return;
      const ps = [r.p1, r.p2, r.p3, r.p4];
      if (fam.params !== 'formula' && !need(ps.slice(0, fam.params).every(x => x !== '' && isFinite(+x)), `curves.csv ${r.curve}: ${r.family} needs ${fam.params} number(s)`)) return;
      try { C.curves[r.curve] = fam.make(fam.params === 'formula' ? [r.p1] : ps.map(Number)); } catch (e) { errs.push(`curves.csv ${r.curve}: ${e.message}`); } });
    (T.ramps || []).forEach(r => { const hex = h => /^#[0-9a-f]{6}$/i.test(h) && [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
      const a = hex(r.from), b = hex(r.to), cv = C.curves[r.curve];
      if (!need(a && b, `ramps.csv ${r.ramp}: stops must be #rrggbb`) || !need(cv, `ramps.csv ${r.ramp}: unknown curve "${r.curve}"`)) return;
      const clamp = r.clamp === '1';
      C.ramps[r.ramp] = p => { const t = cv(clamp ? Math.max(0, Math.min(1, p)) : p); return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t)).join(',')})`; }; });
    (T.needs || []).forEach(r => need(G.TESTS[r.test], `needs.csv ${r.need}: unknown test "${r.test}"`));
    (T.states || []).forEach(r => need(TREATMENTS.includes(r.treatment), `states.csv ${r.state}: unknown treatment "${r.treatment}" (${TREATMENTS.join(', ')})`));
    (T.primitives || []).forEach(r => need(G.PRIM[r.primitive], `primitives.csv ${r.primitive}: no writer for it in rowmarks.js`));
    (T.interactions || []).forEach(r => need(ATTACH.includes(r.attaches), `interactions.csv ${r.interaction}: unknown attachment "${r.attaches}"`));
    (T.layouts || []).forEach(r => { if (need(['band', 'point'].includes(r.x) && ['linear', 'rank', 'sqrt'].includes(r.y), `layouts.csv ${r.layout}: x must be band|point and y linear|rank|sqrt`))
      C.layouts[r.layout] = {id: r.layout, x: r.x, y: r.y, polar: r.polar === '1', zero: r.zero === '1', height: +r.height || 0}; });
    const markIds = new Set((T.marks || []).map(r => r.mark));
    (T.layers || []).forEach(l => need(markIds.has(l.mark), `layers.csv ${l.mark} #${l.n}: unknown mark "${l.mark}"`));
    (T.marks || []).forEach(r => {
      const id = r.mark, L = C.layouts[r.layout];
      if (!need(/^[a-z][a-z0-9_]*$/.test(id), `marks.csv "${id}": ids are lower_snake`)) return;
      if (!need(L, `marks.csv ${id}: unknown layout "${r.layout}"`)) return;
      if (!need(!DV.MARKS[id] || DV.MARKS[id].rows, `marks.csv ${id}: the engine already has a mark of that name written in code`)) return;
      const needs = String(r.needs || '').split(/\s+/).filter(Boolean).map(s => { const [n, arg] = s.split(':'); need(C.needs[n], `marks.csv ${id}: unknown need "${n}"`); return {n, arg}; });
      const inter = String(r.interactions || '').split(/\s+/).filter(Boolean); inter.forEach(x => need(C.inter[x], `marks.csv ${id}: unknown interaction "${x}"`));
      const mvNames = [];
      let vars = {}; try { const base = namesFor(L, 'cell', []); String(r.vars || '').split(';').map(x => x.trim()).filter(Boolean).forEach(kv => { const i = kv.indexOf('='); if (i < 1) throw new Error(`"${kv}" is not name=formula`); const k = kv.slice(0, i).trim(); if (!/^[A-Za-z_]\w*$/.test(k) || BAD_VARS.has(k)) throw new Error(`"${k}" is not a valid var name`); if (mvNames.includes(k)) throw new Error(`duplicate var "${k}"`); vars[k] = G.compile(kv.slice(i + 1), base.concat(mvNames)); mvNames.push(k); }); } catch (e) { errs.push(`marks.csv ${id} vars: ${e.message}`); }
      const layers = (T.layers || []).filter(l => l.mark === id).sort((a, b) => +a.n - +b.n).map(l => {
        const where = `layers.csv ${id} #${l.n}`;
        need(C.prims[l.primitive] && G.PRIM[l.primitive], `${where}: unknown primitive "${l.primitive}"`);
        need(['cell', 'pair'].includes(l.each), `${where}: each must be cell or pair`);
        need(['mark', 'deco'].includes(l.role), `${where}: role must be mark or deco`);
        if (l.curve) need(C.curves[l.curve], `${where}: unknown curve "${l.curve}"`);
        const names = namesFor(L, l.each, mvNames);
        let b = {}, s = {}; try { b = binds(l.bind, names, where); s = binds(l.style, names, where); } catch (e) { errs.push(`${where}: ${e.message}`); }
        const want = (C.prims[l.primitive] ? C.prims[l.primitive].channels : '').split(/\s+/).filter(Boolean);
        Object.keys(b).forEach(k => need(want.includes(k), `${where}: ${l.primitive} has no channel "${k}" (${want.join(', ')})`));
        return {n: +l.n, prim: l.primitive, each: l.each, role: l.role, curveId: l.curve || 'linear', bind: b, style: s, bindEntries: Object.entries(b), styleEntries: Object.entries(s)};
      });
      need(layers.length, `marks.csv ${id}: no layers in layers.csv`);
      need(layers.filter(l => l.role === 'mark').length === 1 && layers.find(l => l.role === 'mark').each === 'cell', `marks.csv ${id}: exactly one layer must be the mark (role mark, each cell): it carries the tooltip, focus and state cues`);
      C.marks[id] = {row: r, layout: L, needs, interactions: inter, vars, varNames: mvNames, layers, score: +r.score || 0};
    });
    (T.checks || []).forEach(r => {
      const id = r.mark;
      if (!need(DV.MARKS[id] && !DV.MARKS[id].rows, `checks.csv ${id}: unknown or non-code mark "${id}"`)) return;
      const needs = String(r.needs || '').split(/\s+/).filter(Boolean).map(s => { const [n, arg] = s.split(':'); need(C.needs[n], `checks.csv ${id}: unknown need "${n}"`); return {n, arg}; });
      need(needs.length, `checks.csv ${id}: needs list is empty`);
      C.checks[id] = {mark: id, needs, why: r.why || ''};
    });
    if (errs.length) return {ok: false, errors: errs};
    return {ok: true, compiled: C};
  };

  // ------------------------------------------------------------------ install: compiled rows -> engine marks
  G.install = function (src) {
    const res = G.load(src); if (!res.ok) return res;
    const C = res.compiled; G.C = C;
    G.curve = id => C.curves[id]; G.ramp = id => C.ramps[id];
    DV._ramps = C.ramps;
    if (C.ramps.seq_violet) DV.seq = C.ramps.seq_violet;
    Object.values(C.checks).forEach(def => {
      const m = DV.MARKS[def.mark];
      if (!m._codeCheck) m._codeCheck = m.check;
      m.checkFromRows = true;
      m.checkNeeds = def.needs;
      m.check = function (F, R) { for (const nd of def.needs) { const t = C.needs[nd.n], f = G.TESTS[t.test](F, R, nd.arg); if (f) return fill(t.says, F, f, nd.arg); } return null; };
    });
    Object.values(C.marks).forEach(def => {
      const r = def.row;
      DV.MARKS[r.mark] = {id: r.mark, label: r.label, group: r.group, rows: Object.assign(def, {height: def.layout.height}),
        check(F, R) { for (const nd of def.needs) { const t = C.needs[nd.n], f = G.TESTS[t.test](F, R, nd.arg); if (f) return fill(t.says, F, f, nd.arg); } return null; },
        score() { return def.score; }};
      DV.NATIVE.view[r.mark] = {tableau: r.tableau || 'drawn', powerbi: r.powerbi || 'drawn', needs: ['rows'], label: r.label, note: {tableau: r.note_tableau || '', powerbi: r.note_powerbi || ''}};
      if (DV.NATIVE_LABELS) DV.NATIVE_LABELS[r.mark] = r.label;
    });
    return {ok: true, marks: Object.keys(C.marks), checks: Object.keys(C.checks)};
  };
  const fill = (says, F, f, n) => says.replace(/\{s\}/g, +n === 1 ? '' : 's').replace(/\{n\}/g, n ?? '').replace(/\{m\}/g, f.m ? H().nameOf(F, f.m) : 'This measure').replace(/\{d\}/g, f.d ? (f.dRaw ? f.d : H().nameOf(F, f.d)) : 'This dimension').replace(/\{x\}/g, f.x ? H().nameOf(F, f.x).toLowerCase() : 'step');

  // ------------------------------------------------------------------ draw a rows mark (called by DV.render)
  DV.rowPanel = function (F, R, box, ctx, mark) {
    const h = H(), def = mark.rows, L = def.layout, C = G.C, mini = ctx.mini;
    const m = R.y[0], xd = Array.isArray(R.x) ? R.x[R.x.length - 1] : R.x, colorD = R.color && R.color !== xd ? R.color : null;
    const xs = xd ? DV.valuesOf(F, xd) : [null], series = colorD ? DV.valuesOf(F, colorD) : [null];
    const cellMap = new Map();
    for (let ci = 0; ci < F.cells.length; ci++) {
      const c = F.cells[ci], xk = xd == null ? null : c.kv[xd], sk = colorD == null ? null : c.kv[colorD];
      let sub = cellMap.get(xk); if (!sub) { sub = new Map(); cellMap.set(xk, sub); }
      if (!sub.has(sk)) sub.set(sk, c);
    }
    const cellAt = (xv, s) => { const sub = cellMap.get(xd == null ? null : xv); return sub ? sub.get(s == null ? null : s) : undefined; };
    const stOf = c => { const s = c.st[m]; return (s === 'ok' || s === 'zero') && xd && !h.mature(F, xd, c.kv[xd]) ? 'immature' : s; };
    const treat = s => (C.states[s] || {treatment: 'draw'}).treatment;
    const col = (s, j) => s == null ? ctx.color(null, m, 0) : ctx.color(colorD, s, j);
    let g = '', note = '', over = '';
    const env = {W: box.w, H: box.h, n: xs.length, nseries: series.length};
    const items = [];  // one per cell: its vars
    const rankCount = new Array(xs.length).fill(0);
    if (!L.polar) {
      const Lm = mini ? 2 : (L.y === 'rank' ? 40 : 62), Rm = mini ? 2 : (L.y === 'rank' && colorD ? 160 : 14), Tp = mini ? 4 : 16, Bm = mini ? 4 : 38;
      const X0 = box.x + Lm, X1 = box.x + box.w - Rm, Y0 = box.y + Tp, Y1 = box.y + box.h - Bm, bw = (X1 - X0) / Math.max(1, xs.length);
      Object.assign(env, {X0, X1, Y0, Y1, bw, step: bw});
      const xc = i => X0 + bw * (i + .5);
      let y, y0 = Y1, ticks = [];
      if (L.y === 'linear') {
        let lo = L.zero ? 0 : Infinity, hi = L.zero ? 0 : -Infinity, anyVal = false;
        for (let ci = 0; ci < F.cells.length; ci++) { const c = F.cells[ci]; if (DV.hasVal(c.st[m])) { const v = c.v[m]; if (v < lo) lo = v; if (v > hi) hi = v; anyVal = true; } }
        if (!anyVal) { lo = 0; hi = 1; } else if (lo === hi) { const pad = Math.abs(lo) * 0.1 || 1; lo = L.zero ? Math.min(0, lo) : lo - pad; hi = hi + pad; }
        if (R.domain && R.domain.y) { [lo, hi] = R.domain.y; ticks = h.niceTicks(lo, hi, mini ? 2 : 5).filter(t => t >= lo && t <= hi); }
        else { ticks = h.niceTicks(lo, hi, mini ? 2 : 5); lo = ticks[0]; hi = ticks[ticks.length - 1]; }
        y = h.lin(lo, hi, Y1, Y0); y0 = y(Math.max(lo, Math.min(hi, 0))); env.scale = {lo, hi, p0: Y1, p1: Y0};
        if (!mini) ticks.forEach(t => { g += `<line x1="${X0}" x2="${X1}" y1="${r1(y(t))}" y2="${r1(y(t))}" class="${t === 0 ? 'dv-zero' : 'dv-grid'}"/>` + h.T(X0 - 6, y(t) + 3.5, h.axOf(F, m, t), {a: 'end', c: 'dv-t dv-ax'}); });
      }
      // ranks within each x: largest first; cells with no value get no rank
      const rankOf = new Map();
      xs.forEach((xv, i) => { const here = series.map(s => cellAt(xv, s)).filter(c => c && DV.hasVal(c.st[m])).sort((a, b) => b.v[m] - a.v[m]); rankCount[i] = here.length; here.forEach((c, k) => rankOf.set(c, k + 1)); });
      if (L.y === 'rank') { const nr = Math.max(1, series.length); y = r => nr === 1 ? (Y0 + Y1) / 2 : Y0 + (Y1 - Y0) * (r - 1) / (nr - 1);
        if (!mini) for (let r = 1; r <= nr; r++) g += h.T(X0 - 14, y(r) + 3.5, '#' + r, {a: 'end', c: 'dv-t dv-ax'}); }
      if (!mini) xs.forEach((xv, i) => { g += h.T(xc(i), Y1 + 24, h.clip(ctx.lab(xd, xv), Math.max(4, Math.floor(bw / 6.2))), {a: 'middle', c: 'dv-t dv-ax'});
        if (!h.mature(F, xd, xv)) g += `<rect x="${r1(X0 + bw * i)}" y="${Y0 - 8}" width="${r1(bw)}" height="${r1(Y1 - Y0 + 16)}" fill="url(#h${ctx.uid})" opacity=".4" class="dv-inc"/>`; });
      xs.forEach((xv, i) => series.forEach((s, j) => { const c = cellAt(xv, s); if (!c) return;
        const has = DV.hasVal(c.st[m]), rank = rankOf.get(c);
        items.push({c, s, j, i, xv, has, vars: Object.assign({}, env, {x: xc(i), y: !has ? null : L.y === 'rank' ? y(rank) : y(c.v[m]), y0, v: has ? c.v[m] : null, i, j, rank: rank || '', label: ctx.lab(xd, xv), series: s == null ? '' : ctx.lab(colorD, s), color: col(s, j), xcolor: ctx.color(xd, xv, i), state: stOf(c)}),
          yOf: v => L.y === 'rank' ? null : y(v)}); }));
      env.strip = Y1 + (mini ? 0 : 7);
      // end labels for ranked series
      if (L.y === 'rank' && colorD && !mini) { const ends = series.map((s, j) => { const last = items.filter(it => it.s === s && it.has).pop(); return last && {s, j, y: last.vars.y, early: last.i < xs.length - 1}; }).filter(Boolean).sort((a, b) => a.y - b.y);
        for (let k = 1; k < ends.length; k++) if (ends[k].y - ends[k - 1].y < 13) ends[k].y = ends[k - 1].y + 13;
        ends.forEach(e => { g += h.T(X1 + 18, e.y + 3.5, h.clip(ctx.lab(colorD, e.s), 16) + (e.early ? ' (no result yet)' : ''), {c: 'dv-t dv-end', fill: col(e.s, e.j)}); }); }
    } else {
      const cx = box.x + box.w / 2, cy = box.y + box.h / 2, rmax = Math.max(10, Math.min(box.w, box.h) / 2 - (mini ? 4 : 34));
      let vmax = 1e-9;
      for (let ci = 0; ci < F.cells.length; ci++) { const c = F.cells[ci]; if (DV.hasVal(c.st[m]) && c.v[m] > vmax) vmax = c.v[m]; }
      const n = Math.max(1, xs.length), da = 2 * Math.PI / n;
      Object.assign(env, {cx, cy, rmax, X0: box.x, X1: box.x + box.w, Y0: box.y, Y1: box.y + box.h});
      const rFor = val => {
        const base = rmax * Math.sqrt(Math.max(0, val) / vmax);
        if (!def.vars.r1) return base;
        const sv = Object.assign({}, env, {v: val, r: base});
        for (let k = 0; k < def.varNames.length; k++) { const vn = def.varNames[k]; sv[vn] = def.vars[vn](sv); }
        return sv.r1;
      };
      if (!mini) [.25, .5, 1].forEach(q => {
        const rq = rFor(vmax * q);
        g += `<circle cx="${r1(cx)}" cy="${r1(cy)}" r="${r1(rq)}" class="dv-grid" fill="none"/>`;
        over += `<circle cx="${r1(cx)}" cy="${r1(cy)}" r="${r1(rq)}" fill="none" stroke="#fff" stroke-opacity=".55" stroke-dasharray="2 3" pointer-events="none"/>` + h.T(cx + 3, cy - rq - 3, h.axOf(F, m, vmax * q), {c: 'dv-t dv-ax dv-halo'});
      });
      note = mini ? '' : (def.vars.r0 ? 'Annular area scale: a bar\'s ring area, not its length, carries its value.' : 'Radius on a square-root scale: a wedge\'s area, not its length, carries its value.');
      xs.forEach((xv, i) => series.forEach((s, j) => { const c = cellAt(xv, s); if (!c) return; const has = DV.hasVal(c.st[m]);
        items.push({c, s, j, i, xv, has, vars: Object.assign({}, env, {v: has ? c.v[m] : null, i, j, r: has ? rmax * Math.sqrt(Math.max(0, c.v[m]) / vmax) : 0, a0: i * da, a1: (i + 1) * da, am: (i + .5) * da, label: ctx.lab(xd, xv), series: s == null ? '' : ctx.lab(colorD, s), color: col(s, j), xcolor: ctx.color(xd, xv, i), state: stOf(c)}),
          rOf: rFor}); }));
      env.strip = null;
    }
    const varNames = def.varNames;
    if (varNames.length) items.forEach(it => { for (let k = 0; k < varNames.length; k++) { const vn = varNames[k]; it.vars[vn] = def.vars[vn](it.vars); } });
    const label = it => [xd ? ctx.lab(xd, it.xv) : null, it.s != null ? ctx.lab(colorD, it.s) : null].filter(Boolean).join(' · ') || h.nameOf(F, m);
    const partials = [];
    const editable = def.interactions.includes('drag_value') && L.y === 'linear' && !h.fld(F, m).derived && !h.fld(F, m).rank;
    let bySeries = null;
    def.layers.forEach(ly => {
      const curve = C.curves[ly.curveId] || (t => t);
      if (ly.each === 'pair') {
        if (!bySeries) {
          bySeries = new Map();
          items.forEach(it => { if (!it.has) return; let a = bySeries.get(it.s); if (!a) { a = []; bySeries.set(it.s, a); } a.push(it); });
          bySeries.forEach(a => a.sort((x, y) => x.i - y.i));
        }
        series.forEach((s, j) => { const its = bySeries.get(s) || [];
          for (let k = 1; k < its.length; k++) { const a = its[k - 1], b = its[k], soft = [a, b].some(x => ['badge', 'hatch'].includes(treat(x.vars.state)));
            const v = Object.assign({}, a.vars, {xa: a.vars.x, ya: a.vars.y, xb: b.vars.x, yb: b.vars.y, va: a.vars.v, vb: b.vars.v, ranka: a.vars.rank, rankb: b.vars.rank});
            for (let vi = 0; vi < varNames.length; vi++) { const n = varNames[vi]; v[n] = a.vars[n]; }
            const ch = ev(ly.bindEntries, v), st = ev(ly.styleEntries, v); if (soft) st.opacity = 0.38;
            g += G.PRIM[ly.prim](ch, st, ` data-series="${DV.esc(s ?? '')}" class="dv-rm-${ly.prim}${ctx.anim ? ' dv-in' : ''}"${ctx.anim ? ` style="--d:${Math.round(b.i * ctx.stagger + j * 40)}ms"` : ''} pointer-events="none"`, curve); } });
        return;
      }
      items.forEach((it, idx) => {
        if (mini && ly.prim === 'text') return;
        const tr = treat(it.vars.state);
        if (tr === 'skip') return;
        if (!it.has) {   // no value: one hollow ring, drawn by the mark layer, never a shape at zero
          if (ly.role !== 'mark' || tr !== 'ring' || mini) return;
          const [rx, ry] = L.polar ? [it.vars.cx + Math.sin(it.vars.am) * 14, it.vars.cy - Math.cos(it.vars.am) * 14] : [it.vars.x + (series.length > 1 ? (it.j - (series.length - 1) / 2) * Math.min(9, env.bw / series.length) : 0), env.strip];
          g += `<circle cx="${r1(rx)}" cy="${r1(ry)}" r="3.4" class="dv-none" stroke="${it.vars.color}"${h.markAttrs(ctx, Object.assign(tip(it), {cls: 'dv-none-m', delay: it.i * ctx.stagger}))}/>`;
          return;
        }
        const ch = ev(ly.bindEntries, it.vars), st = ev(ly.styleEntries, it.vars);
        if (tr === 'hatch' && ly.role === 'mark') st.opacity = 0.5;
        if (ly.role === 'mark') {
          const tp = Object.assign(tip(it), {cls: 'dv-rm dv-rm-' + mark.id, delay: it.i * ctx.stagger + it.j * 30, rowEdit: editable ? {cell: it.c, m, scale: env.scale, idx} : null});
          g += G.PRIM[ly.prim](ch, st, h.markAttrs(ctx, tp) + ` data-series="${DV.esc(it.s ?? '')}" data-band="${it.i}"`, curve);
          if (tr === 'hatch') g += G.PRIM[ly.prim](ch, {fill: `url(#d${ctx.uid})`}, ' pointer-events="none"', curve);
          if (tr === 'badge' && !mini) partials.push(ANCHOR[ly.prim](ch));
        } else g += G.PRIM[ly.prim](ch, st, ` pointer-events="none" data-rm-cell="${idx}" data-rm-layer="${ly.n}"${ctx.anim ? ` class="dv-in" style="--d:${Math.round(it.i * ctx.stagger + it.j * 30)}ms"` : ''}`, curve);
      });
    });
    g += over; partials.forEach(([x, y]) => { g += h.badge(x, y); });
    if (def.interactions.includes('lift') && !mini) g = `<g class="dv-rm-lift">${g}</g>`;
    return {svg: g, series, colorD, note, items, env};

    function ev(entries, vars) { const o = {}; for (let k = 0; k < entries.length; k++) { const pair = entries[k]; o[pair[0]] = pair[1](vars); } return o; }
    function tip(it) {
      const has = it.has, st = it.c.st[m];
      return {lines: [label(it), `${h.nameOf(F, m)}: ${has ? h.fmtOf(F, m, it.c.v[m]) : DV.STATES[st]}`, L.y === 'rank' && has ? `rank #${it.vars.rank} of ${rankCount[it.i]} at ${ctx.lab(xd, it.xv)}` : '', ...h.stateLine(F, m, it.c), it.vars.state === 'immature' && st !== 'immature' ? 'still filling at this cutoff (R-LAG-90)' : ''].filter(Boolean),
        k: it.c.k, m, cf: ctx.cf(it.c, colorD || xd), series: it.s, band: it.i};
    }
  };

  // ------------------------------------------------------------------ drag_value: work a rows mark's value directly
  // Same contract as DV.editable: nothing is written here; o.onLive(e) as it moves, o.onCommit(e) on release (return
  // false to refuse: the mark goes back). Shift+Up/Down on the focused mark (Page Up/Down for ten steps).
  // The layers that use v are re-evaluated from the rows, so a stick and its head move together.
  G.drag = function (el, res, o = {}) {
    if (typeof document === 'undefined' || !el || !res || !res.marks) return null;
    const svg = el.querySelector('svg.dv-svg'); if (!svg) return null;
    const mark = DV.MARKS[res.resolved.mark], def = mark && mark.rows; if (!def) return null;
    const live = el.querySelector('.dv-live'), F = res.frame;
    const info = t => { const mk = t && res.marks[+t.dataset.dv]; return mk && mk.rowEdit ? mk : null; };
    el.querySelectorAll('[data-dv]').forEach(t => { if (info(t)) t.classList.add('dv-can', 'dv-can-bar'); });
    const redraw = (t, mk, v) => {   // re-run every cell layer of this mark for one cell, with the new value
      const E = mk.rowEdit, s = E.scale, y = s.p0 + (s.p1 - s.p0) * (Math.max(s.lo, Math.min(s.hi, v)) - s.lo) / ((s.hi - s.lo) || 1);
      const base = res.rowItems ? res.rowItems[E.idx] : null; if (!base) return;
      const vars = Object.assign({}, base.vars, {v, y}); Object.keys(def.vars).forEach(k => { vars[k] = def.vars[k](vars); });
      def.layers.filter(l => l.each === 'cell').forEach(l => { const ch = {}; Object.keys(l.bind).forEach(k => { ch[k] = l.bind[k](vars); });
        const tmp = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); tmp.innerHTML = G.PRIM[l.prim](ch, {}, '', t => t); const fresh = tmp.firstElementChild;
        const target = l.role === 'mark' ? t : svg.querySelector(`[data-rm-cell="${E.idx}"][data-rm-layer="${l.n}"]`);
        if (target && fresh) [...fresh.attributes].forEach(a => { if (!/^(class|style|fill|stroke|fill-opacity)$/.test(a.name)) target.setAttribute(a.name, a.value); }); });
    };
    const evt = (mk, v) => ({type: 'rowmark', part: 'value', key: mk.rowEdit.cell.k, kv: mk.rowEdit.cell.kv, values: {[mk.rowEdit.m]: v}, from: {[mk.rowEdit.m]: mk.rowEdit.cell.v[mk.rowEdit.m]}});
    const say = (mk, v) => { if (live) live.textContent = `${H().nameOf(F, mk.rowEdit.m)} ${H().fmtOf(F, mk.rowEdit.m, v)}`; };
    const clampV = (E, v) => { const lo = o.min != null ? o.min : E.scale.lo, hi = o.max != null ? o.max : E.scale.hi, st = o.step || 0; v = Math.max(lo, Math.min(hi, v)); return +(st ? Math.round(v / st) * st : v).toFixed(6); };
    const pt = e => { const M = svg.getScreenCTM(); const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; return M ? p.matrixTransform(M.inverse()) : p; };
    const commit = (t, mk, v) => { const e = evt(mk, v); if (o.onCommit && o.onCommit(e) === false) { redraw(t, mk, mk.rowEdit.cell.v[mk.rowEdit.m]); t.classList.add('dv-refused'); setTimeout(() => t.classList.remove('dv-refused'), 400); } };
    let d = null;
    el.addEventListener('pointerdown', e => { const t = e.target.closest('[data-dv]'), mk = info(t); if (!mk || e.button > 0) return; d = {t, mk, y: pt(e).y, v0: mk.rowEdit.cell.v[mk.rowEdit.m], v: null}; try { t.setPointerCapture(e.pointerId); } catch (x) {} t.classList.add('dv-dragging'); el.classList.add('dv-working'); e.preventDefault(); });
    el.addEventListener('pointermove', e => { if (!d) return; const E = d.mk.rowEdit, per = (E.scale.hi - E.scale.lo) / ((E.scale.p1 - E.scale.p0) || 1), v = clampV(E, d.v0 + (pt(e).y - d.y) * per); if (v === d.v) return; d.v = v; el.dataset.dvMoved = '1'; redraw(d.t, d.mk, v); say(d.mk, v); if (o.onLive) o.onLive(evt(d.mk, v)); });
    const end = ok => { if (!d) return; const {t, mk, v} = d; d = null; t.classList.remove('dv-dragging'); el.classList.remove('dv-working'); if (v == null) return; if (ok) commit(t, mk, v); else redraw(t, mk, mk.rowEdit.cell.v[mk.rowEdit.m]); };
    el.addEventListener('pointerup', () => end(true)); el.addEventListener('pointercancel', () => end(false));
    el.addEventListener('click', e => { if (el.dataset.dvMoved) { delete el.dataset.dvMoved; e.stopImmediatePropagation(); e.preventDefault(); } }, true);
    svg.addEventListener('keydown', e => { if (!e.shiftKey || !/^(ArrowUp|ArrowDown|PageUp|PageDown)$/.test(e.key)) return; const t = el.querySelector('.dv-focus[data-dv]'), mk = info(t); if (!mk) return;
      const E = mk.rowEdit, st = o.step || (E.scale.hi - E.scale.lo) / 100, k = {ArrowUp: 1, ArrowDown: -1, PageUp: 10, PageDown: -10}[e.key], v = clampV(E, E.cell.v[E.m] + k * st);
      e.preventDefault(); e.stopImmediatePropagation(); redraw(t, mk, v); say(mk, v); if (o.onLive) o.onLive(evt(mk, v)); commit(t, mk, v); }, true);
    return {redraw};
  };
  // ------------------------------------------------------------------ the default rows
  G.FILES = ['curves', 'ramps', 'primitives', 'states', 'needs', 'checks', 'layouts', 'interactions', 'marks', 'layers'];
  G.readDir = function (dir) { const fs = require('fs'), path = require('path'); const o = {}; G.FILES.forEach(f => { const p = path.join(dir, f + '.csv'); if (fs.existsSync(p)) o[f] = fs.readFileSync(p, 'utf8'); }); return o; };
  DV.rowmarks = G;
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = G;
    const dir = require('path').join(__dirname, 'rows');
    const res = G.install(G.readDir(dir)); if (!res.ok) throw new Error('geometry rows refused:\n' + res.errors.join('\n'));
    if (require.main === module && process.argv[2] === '--bundle') {
      const src = G.readDir(dir), out = require('path').join(__dirname, 'rows.bundle.js');
      require('fs').writeFileSync(out, `// GENERATED by \`node rowmarks.js --bundle\` from geometry/rows/*.csv. Change the rows, not this file.\nwindow.DVGEO_ROWS = ${JSON.stringify(src, null, 1)};\n`);
      console.log('wrote', out);
    }
  } else if (root.DVGEO_ROWS) {
    const res = G.install(root.DVGEO_ROWS); if (!res.ok) { G.errors = res.errors; console.error('geometry rows refused:\n' + res.errors.join('\n')); }
  }
})(typeof window !== 'undefined' ? window : globalThis);
