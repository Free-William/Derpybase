// ---- Measure Bench: Cedar Valley rates in a funnel plot, every control read from the layer rows. ----
(() => {
const $ = s => document.querySelector(s);
const el = (t, c, h) => { const e = document.createElement(t); if (c) e.className = c; if (h !== undefined) e.innerHTML = h; return e; };
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t, ease = t => 1 - Math.pow(1 - clamp(t, 0, 1), 3);
const RM = matchMedia('(prefers-reduced-motion: reduce)').matches, body = document.body, H = new URLSearchParams(location.hash.slice(1));
const hex = h => { const n = parseInt(h.replace('#', ''), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };
const rgbCss = c => `rgb(${c[0] * 255 | 0},${c[1] * 255 | 0},${c[2] * 255 | 0})`;
const dark = () => body.dataset.theme === 'dark';
const GEN = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'], GEN_D = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'];
const fmt = (v, u) => u === '$' ? '$' + (v >= 1000 ? (v / 1000).toFixed(1) + 'k' : v.toFixed(v < 10 ? 2 : 0)) : u === '%' ? v.toFixed(1) + '%' : v >= 100 ? Math.round(v).toLocaleString('en-US') : v.toFixed(v < 10 ? 2 : 1);

// ===== the layer rows =====
const DS = 'cv-pop-health';
const F = CV.fields.filter(f => f.dataset === DS).map(f => ({ ...f, id: 'field:' + f.field, kind2: f.kind === 'measure' ? 'total' : 'dim' }));
const FI = Object.fromEntries(F.map(f => [f.field, f]));
const LM = Object.fromEntries(CV.measures.filter(m => m.dataset === DS).map(m => [m.name, m]));
const R = CV.rates.map(r => ({ ...r, id: 'rate:' + r.id, kind2: r.kind === 'rate' ? 'rate' : 'count', lm: LM[r.layer_measure] })).filter(r => r.kind2 === 'rate');
const NOTES = CV.notes.filter(n => n.dataset === DS);
const notesFor = f => NOTES.filter(n => n.target === f);
const rows = CV.data.map(r => { const o = { ...r }; for (const f of F) if (f.kind === 'measure') o[f.field] = +r[f.field] || 0; return o; });
const LAYC = { rate: '#2a9d8f', total: '#4b3fd1', dim: '#e76f51' };
$('#rowcount').textContent = (F.length + R.length + NOTES.length) + ' rows';
$('#subtitle').textContent = `${rows.length} rows of an invented health plan (synthetic). Drop a rate, a dim to compare, and see who sits outside the funnel.`;
const distinct = f => [...new Set(rows.map(r => r[f]))].sort((a, b) => isNaN(+a) ? String(a).localeCompare(b) : a - b);

// ===== sockets and what they accept (read from kinds, units and the measure rows) =====
const SOCK = [
  { key: 'measure', label: 'Rate', glyph: '÷' }, { key: 'compare', label: 'Compare', glyph: '⋮' },
  { key: 'color', label: 'Colour', glyph: '◐' }, { key: 'size', label: 'Size', glyph: '⬤' }, { key: 'filter', label: 'Year', glyph: '◷' }, { key: 'x', label: 'Across', glyph: '↔' }];
function accepts(s, x) {
  if (!x) return { ok: false, why: '' };
  if (s === 'measure') {
    if (x.kind2 === 'rate') return { ok: true, why: `${x.num} ÷ ${x.den} × ${(+x.scale).toLocaleString()} (${x.unit})` };
    if (x.kind2 === 'total') { const alt = R.filter(r => r.num === x.field).map(r => r.label); return { ok: false, why: `${x.label} is a total and grows with group size.${alt.length ? ' Try ' + alt.join(' or ') + '.' : ''}` }; }
    return { ok: false, why: x.label + ' is a dim: drop it on Compare' };
  }
  if (s === 'compare' || s === 'color') {
    if (x.kind2 !== 'dim') return { ok: false, why: x.label + ' is a ' + (x.kind2 === 'rate' ? 'rate: drop it on Rate' : 'total: drop it on Size') };
    if (x.kind === 'time' && s === 'compare') return { ok: true, why: 'Compare years' };
    const n = distinct(x.field).length; if (s === 'color' && n > 8) return { ok: false, why: n + ' values; colour can tell about 8 apart' };
    return { ok: true, why: n + ' groups' + (s === 'color' ? ', generated colours (no colour rows yet)' : '') };
  }
  if (s === 'size') return x.kind2 === 'total' ? { ok: true, why: 'Dot area by the group total of ' + x.label + (x.unit ? ' (' + x.unit + ')' : '') } : { ok: false, why: 'Size takes a total; ' + x.label + ' is a ' + x.kind2 };
  if (s === 'x') { if (x.kind2 === 'rate') return { ok: true, why: `scatter across: ${x.num} ÷ ${x.den} (${x.unit})` }; return { ok: false, why: x.kind2 === 'total' ? x.label + ' is a total and grows with group size; Across takes a rate' : x.label + ' is a dim: drop it on Compare' }; }
  if (s === 'filter') return x.kind === 'time' ? { ok: true, why: 'Pick a year' } : { ok: false, why: 'The Year socket takes a time field' };
  return { ok: false, why: '' };
}
const ALL = [...R, ...F];
const BY = Object.fromEntries(ALL.map(x => [x.id, x]));
const enc = { measure: BY['rate:' + (H.get('m') || 'ed_per_1000')], compare: BY['field:' + (H.get('c') || 'county_label')], color: H.get('k') ? BY['field:' + H.get('k')] : BY['field:product_label'], size: BY['field:' + (H.get('s') || 'months')], filter: BY['field:year'], x: BY['rate:' + (H.get('x') || 'pmpm')] };
// Synthesis: three views of the same groups (Gemini's 3-view morph), the funnel stays the default (Claude)
let view = ['funnel', 'scatter', 'matrix'].includes(H.get('v')) ? H.get('v') : 'funnel', calm = H.has('calm');
let year = H.get('y') || 'all';

// ===== groups, rates and funnel limits =====
let G = [], P = 0, PX = 0, model = null;
function compute() {
  const m = enc.measure, cf = enc.compare.field, kf = enc.color ? enc.color.field : null, sf = enc.size ? enc.size.field : null;
  const rs = rows.filter(r => year === 'all' || r.year === year);
  const map = new Map();
  for (const r of rs) {
    const key = r[cf] + (kf && kf !== cf ? ' · ' + r[kf] : '');
    let g = map.get(key); if (!g) { g = { key, a: r[cf], b: kf ? r[kf] : null, num: 0, den: 0, size: 0, n: 0, rows: [] }; map.set(key, g); }
    if (enc.x) { g.xn = (g.xn || 0) + r[enc.x.num]; g.xd = (g.xd || 0) + r[enc.x.den]; }
    g.num += r[m.num]; g.den += r[m.den]; g.size += sf ? r[sf] : 0; g.n++; g.rows.push(r);
  }
  const sc = +m.scale, pct = m.unit === '%', money = m.unit === '$';
  const tn = rs.reduce((s, r) => s + r[m.num], 0), td = rs.reduce((s, r) => s + r[m.den], 0);
  P = tn / Math.max(1e-9, td);
  // dollars are not counts: spread comes from the rows themselves (weighted), so those limits are approximate
  let sd = 0, md = td / Math.max(1, rs.length);
  if (money) { let s = 0; for (const r of rs) if (r[m.den] > 0) s += r[m.den] * (r[m.num] / r[m.den] - P) ** 2; sd = Math.sqrt(s / td); }
  const se = den => money ? sd / Math.sqrt(Math.max(1e-9, den / md)) : pct ? Math.sqrt(P * (1 - P) / Math.max(1e-9, den)) : Math.sqrt(P / Math.max(1e-9, den));
  G = [...map.values()].filter(g => g.den > 0).map(g => { const r = g.num / g.den, z = (r - P) / Math.max(1e-12, se(g.den)); return { ...g, rate: r * sc, z, se: se(g.den) * sc, xr: enc.x && g.xd ? g.xn / g.xd * +enc.x.scale : 0 }; });
  PX = enc.x ? rs.reduce((s, r) => s + r[enc.x.num], 0) / Math.max(1e-9, rs.reduce((s, r) => s + r[enc.x.den], 0)) * +enc.x.scale : 0;
  model = { m, sc, se: d => se(d) * sc, P: P * sc, money, lim: money ? 'approximate limits from the spread of the rows (dollars are not counts)' : pct ? 'binomial limits' : 'Poisson limits' };
  return G;
}

// ===== canvas + GPU =====
const wrap = $('#mapwrap'), bg = el('canvas'); Object.assign(bg.style, { position: 'absolute', inset: 0, width: '100%', height: '100%' }); wrap.prepend(bg);
let GP; try { GP = GPU.make($('#gl')); } catch (e) { const c = el('canvas'); c.id = 'gl'; $('#gl').replaceWith(c); GP = GPU.fallback(c); }
const bx = bg.getContext('2d'), ox = $('#ov').getContext('2d');
let VW = 1, VH = 1, DPR = 1, plot = { x0: 0, x1: 1, y0: 0, y1: 1 };
function resize() {
  const r = wrap.getBoundingClientRect(); VW = r.width; VH = r.height; DPR = Math.min(2, devicePixelRatio || 1);
  for (const c of [bg, $('#ov')]) { c.width = VW * DPR; c.height = VH * DPR; } GP.resize(VW, VH, DPR);
  plot = { x0: 76, x1: VW - 40, y0: 150, y1: VH - 200 };
}
// scales tween so a measure change glides
const sx = { lo: 1, hi: 10, tlo: 1, thi: 10 }, sy = { lo: 0, hi: 1, tlo: 0, thi: 1 };
function targetScales() {
  const ds = G.map(g => g.den); let lo = Math.min(...ds) * .7, hi = Math.max(...ds) * 1.4;
  sx.tlo = Math.log(lo); sx.thi = Math.log(hi);
  const ys = G.map(g => g.rate).concat([model.P + 3.2 * model.se(lo), Math.max(0, model.P - 3.2 * model.se(lo))]);
  let a = Math.min(...ys), b = Math.max(...ys); const pad = (b - a) * .08 || 1; sy.tlo = Math.max(0, a - pad); sy.thi = b + pad;
  if (view !== 'funnel') { const yv = G.map(g => g.rate); a = Math.min(...yv); b = Math.max(...yv); const pd = (b - a) * .1 || 1; sy.tlo = Math.max(0, a - pd); sy.thi = b + pd; }
  const xv = G.map(g => g.xr); const xa = Math.min(...xv), xb = Math.max(...xv), xp = (xb - xa) * .1 || 1; sxl.tlo = Math.max(0, xa - xp); sxl.thi = xb + xp;
}
const sxl = { lo: 0, hi: 1, tlo: 0, thi: 1 };
const XL = v => plot.x0 + (v - sxl.lo) / (sxl.hi - sxl.lo || 1) * (plot.x1 - plot.x0);
// matrix cells: Compare across, Colour down (Gemini's care-gap matrix)
function cells() { const cs = distinct(enc.compare.field).map(String), rs = enc.color && enc.color !== enc.compare ? distinct(enc.color.field).map(String) : ['All'];
  const top = plot.y0 + 30, left = plot.x0 + 110, cw = (plot.x1 - left) / cs.length, rh = Math.min(90, (plot.y1 - top) / rs.length);
  return { cs, rs, top, left, cw, rh, at: g => [left + cw * (cs.indexOf(String(g.a)) + .5), top + rh * (Math.max(0, rs.indexOf(String(g.b == null ? 'All' : g.b))) + .5)] }; }
const cellDot = (cl, g) => { const [x, y] = cl.at(g); return [x, y - 7]; };
function posOf(g, cl) { if (view === 'scatter') return [XL(g.xr), Y(dice && g.draw != null ? g.draw : g.rate)]; if (view === 'matrix') return cellDot(cl, g); return [X(g.den), Y(dice && g.draw != null ? g.draw : g.rate)]; }
const X = d => plot.x0 + (Math.log(Math.max(1e-9, d)) - sx.lo) / (sx.hi - sx.lo) * (plot.x1 - plot.x0);
const Y = v => plot.y1 - (v - sy.lo) / (sy.hi - sy.lo || 1) * (plot.y1 - plot.y0);
// dot state keyed by group key so survivors glide and newcomers grow in
const DOT = new Map();
let palette = new Map();
function setPalette() {
  palette = new Map(); if (!enc.color) return; const vs = distinct(enc.color.field), p = dark() ? GEN_D : GEN;
  vs.forEach((v, k) => palette.set(String(v), hex(p[k % 8])));
}
let dice = false, diceT = 0;
function gauss() { return Math.sqrt(-2 * Math.log(Math.random() + 1e-9)) * Math.cos(6.283 * Math.random()); }
function step(now, dt) {
  const k = RM ? 1 : Math.min(1, dt * 5); sxl.lo += (sxl.tlo - sxl.lo) * k; sxl.hi += (sxl.thi - sxl.hi) * k; sx.lo += (sx.tlo - sx.lo) * k; sx.hi += (sx.thi - sx.hi) * k; sy.lo += (sy.tlo - sy.lo) * k; sy.hi += (sy.thi - sy.hi) * k;
  if (dice && now - diceT > 650) { diceT = now; for (const g of G) g.draw = g.rate + gauss() * g.se; SND.tick(); }
  const smax = Math.max(1, ...G.map(g => g.size)), live = new Set(), cl = view === 'matrix' ? cells() : null;
  for (const g of G) {
    live.add(g.key); let d = DOT.get(g.key);
    const [tx, ty] = posOf(g, cl);
    if (!d) { d = { x: tx, y: plot.y1 + 30, vx: 0, vy: 0, r: 0, a: 0, c: [.5, .5, .55] }; DOT.set(g.key, d); }
    if (RM) { d.x = tx; d.y = ty; } else { const K = 90, C = 2 * Math.sqrt(K) * .7; d.vx += (K * (tx - d.x) - C * d.vx) * dt; d.vy += (K * (ty - d.y) - C * d.vy) * dt; d.x += d.vx * dt; d.y += d.vy * dt; }
    const rt = (enc.size ? 5 + 17 * Math.sqrt(g.size / smax) : 8) * (view === 'matrix' ? Math.min(1, cl.rh / 60) : 1); d.r += (rt - d.r) * Math.min(1, dt * 7); d.a += (1 - d.a) * Math.min(1, dt * 5);
    const ct = view === 'matrix' ? hex(dark() ? '#c9c9d2' : '#5d5d66') : enc.color ? (palette.get(String(g.b)) || [.5, .5, .55]) : Math.abs(g.z) > 3.09 ? hex(dark() ? '#eb6263' : '#dc3c3d') : Math.abs(g.z) > 1.96 ? hex('#f18a59') : hex(dark() ? '#7e7f8c' : '#8a8a93');
    for (let i = 0; i < 3; i++) d.c[i] += (ct[i] - d.c[i]) * Math.min(1, dt * 6);
    d.g = g;
  }
  for (const [key, d] of DOT) if (!live.has(key)) { d.a -= dt * 4; if (d.a <= 0) DOT.delete(key); }
}
function drawOther(c, dk) {
  const ink = dk ? '#ecebf2' : '#1c1c21', ink2 = dk ? '#a9a8b6' : '#5d5d66', m = model.m; c.font = '11px Inter,system-ui,sans-serif';
  if (view === 'scatter') {
    c.fillStyle = ink2; c.textAlign = 'right';
    for (let i = 0; i <= 4; i++) { const v = sy.lo + (sy.hi - sy.lo) * i / 4, y = Y(v); c.fillText(fmt(v, m.unit), plot.x0 - 8, y + 4); c.fillStyle = dk ? 'rgba(255,255,255,.05)' : 'rgba(0,0,0,.05)'; c.fillRect(plot.x0, y, plot.x1 - plot.x0, 1); c.fillStyle = ink2; }
    c.textAlign = 'center'; for (let i = 0; i <= 4; i++) { const v = sxl.lo + (sxl.hi - sxl.lo) * i / 4, x = XL(v); c.fillText(fmt(v, enc.x.unit), x, plot.y1 + 18); c.fillStyle = dk ? 'rgba(255,255,255,.05)' : 'rgba(0,0,0,.05)'; c.fillRect(x, plot.y0, 1, plot.y1 - plot.y0); c.fillStyle = ink2; }
    c.setLineDash([4, 4]); c.strokeStyle = dk ? 'rgba(152,135,239,.7)' : 'rgba(106,76,226,.6)'; c.beginPath(); c.moveTo(XL(PX), plot.y0); c.lineTo(XL(PX), plot.y1); c.moveTo(plot.x0, Y(model.P)); c.lineTo(plot.x1, Y(model.P)); c.stroke(); c.setLineDash([]);
    c.textAlign = 'right'; c.fillText(`${enc.x.label} (${enc.x.unit}) →`, plot.x1, plot.y1 + 36);
    c.save(); c.translate(18, (plot.y0 + plot.y1) / 2); c.rotate(-Math.PI / 2); c.textAlign = 'center'; c.fillText(m.label + (m.unit ? ' (' + m.unit + ')' : ''), 0, 0); c.restore();
    c.textAlign = 'left'; c.fillText(`dashed lines: all groups (weighted by the denominators, never an average of rates) · ${enc.x.label} ${fmt(PX, enc.x.unit)}, ${m.label} ${fmt(model.P, m.unit)}`, plot.x0, plot.y0 - 16);
  } else {
    const cl = cells(); c.textAlign = 'center';
    for (const g of G) { const [x, y] = cl.at(g), z = g.z, a = Math.min(.5, Math.abs(z) / 6), col = z > 0 ? (m.better === 'high' ? '0,138,23' : '220,60,61') : (m.better === 'high' ? '220,60,61' : '0,138,23');
      c.fillStyle = m.better ? `rgba(${col},${a})` : `rgba(128,128,140,${a})`; c.beginPath(); c.roundRect(x - cl.cw / 2 + 2, y - cl.rh / 2 + 2, cl.cw - 4, cl.rh - 4, 6); c.fill();
      c.fillStyle = ink; c.font = '600 11px Inter,system-ui,sans-serif'; c.fillText(fmt(g.rate, m.unit), x, y + cl.rh / 2 - 8); c.font = '11px Inter,system-ui,sans-serif'; }
    c.fillStyle = ink2; cl.cs.forEach((v, i) => { const x = cl.left + cl.cw * (i + .5); c.save(); c.translate(x, cl.top - 8); if (cl.cw < 90) c.rotate(-.35); c.fillText(v.replace(' County', ''), 0, 0); c.restore(); });
    c.textAlign = 'right'; cl.rs.forEach((v, i) => c.fillText(v, cl.left - 10, cl.top + cl.rh * (i + .5) + 4));
    c.textAlign = 'left'; c.fillText(`${m.label} by ${enc.compare.label}${cl.rs.length > 1 ? ' and ' + enc.color.label : ''} · cell shade = how far from all groups in standard errors${m.better ? ' (green better, red worse)' : ''}`, plot.x0, plot.y0 - 16);
  }
}
const dotBuf = new Float32Array(400 * GP.DOT), haloBuf = new Float32Array(400 * GP.HALO);
let hover = null;
function render(now) {
  // funnel areas (canvas 2D, under the GPU layer)
  const c = bx, dk = dark(); c.setTransform(DPR, 0, 0, DPR, 0, 0); c.clearRect(0, 0, VW, VH);
  if (view !== 'funnel') { drawOther(c, dk); } else {
  const N = 80, dl = Math.exp(sx.lo), dh = Math.exp(sx.hi), xs = [...Array(N + 1)].map((_, i) => Math.exp(sx.lo + (sx.hi - sx.lo) * i / N));
  const band = (z, fill) => { c.beginPath(); xs.forEach((d, i) => { const y = Y(model.P + z * model.se(d)); i ? c.lineTo(X(d), y) : c.moveTo(X(d), y); }); for (let i = N; i >= 0; i--) c.lineTo(X(xs[i]), Y(Math.max(0, model.P - z * model.se(xs[i])))); c.closePath(); c.fillStyle = fill; c.fill(); };
  c.save(); c.beginPath(); c.rect(plot.x0, plot.y0 - 10, plot.x1 - plot.x0, plot.y1 - plot.y0 + 10); c.clip();
  band(3.09, dk ? 'rgba(106,162,255,.07)' : 'rgba(47,111,222,.06)'); band(1.96, dk ? 'rgba(106,162,255,.10)' : 'rgba(47,111,222,.08)');
  c.strokeStyle = dk ? 'rgba(236,235,242,.55)' : 'rgba(28,28,33,.5)'; c.lineWidth = 1.2; c.beginPath(); c.moveTo(plot.x0, Y(model.P)); c.lineTo(plot.x1, Y(model.P)); c.stroke();
  for (const [z, dash] of [[1.96, [4, 4]], [3.09, []]]) for (const s of [1, -1]) { c.setLineDash(dash); c.strokeStyle = dk ? 'rgba(106,162,255,.55)' : 'rgba(47,111,222,.5)'; c.beginPath(); xs.forEach((d, i) => { const y = Y(Math.max(0, model.P + s * z * model.se(d))); i ? c.lineTo(X(d), y) : c.moveTo(X(d), y); }); c.stroke(); }
  c.setLineDash([]); c.restore();
  // axes
  const ink2 = dk ? '#a9a8b6' : '#5d5d66'; c.fillStyle = ink2; c.font = '11px Inter,system-ui,sans-serif';
  c.textAlign = 'right'; for (let i = 0; i <= 4; i++) { const v = sy.lo + (sy.hi - sy.lo) * i / 4, y = Y(v); c.fillText(fmt(v, model.m.unit), plot.x0 - 8, y + 4); c.fillStyle = dk ? 'rgba(255,255,255,.05)' : 'rgba(0,0,0,.05)'; c.fillRect(plot.x0, y, plot.x1 - plot.x0, 1); c.fillStyle = ink2; }
  c.textAlign = 'center'; for (let e = Math.ceil(Math.log10(dl)); e <= Math.floor(Math.log10(dh)); e++) for (const m of [1, 3]) { const d = m * 10 ** e; if (d < dl || d > dh) continue; c.fillText(d >= 1000 ? (d / 1000) + 'k' : d, X(d), plot.y1 + 18); }
  const den = FI[model.m.den]; c.textAlign = 'right'; c.fillText(`${den ? den.label : model.m.den} (group size, log scale) →`, plot.x1, plot.y1 + 36); c.textAlign = 'center';
  c.save(); c.translate(18, (plot.y0 + plot.y1) / 2); c.rotate(-Math.PI / 2); c.fillText(model.m.label + (model.m.unit ? ' (' + model.m.unit + ')' : ''), 0, 0); c.restore();
  c.textAlign = 'left'; c.fillText(`centre line: all groups, ${fmt(model.P, model.m.unit)} · dashed 95%, solid 99.8% · ${model.lim}`, plot.x0, plot.y0 - 16);
  }
  // GPU: glow for groups outside the limits, then the dots
  GP.begin(); let nh = 0, n = 0;
  for (const [, d] of DOT) {
    const g = d.g, out = Math.abs(g.z) > 3.09, warn = Math.abs(g.z) > 1.96;
    if ((out || warn || hover === g.key) && nh < 400 && !(calm && hover !== g.key)) { haloBuf.set([d.x * DPR, d.y * DPR, d.r * 2.4 * DPR, d.r * 2.4 * DPR, ...d.c, (out ? .55 : .3) * d.a * (hover && hover !== g.key ? .3 : 1), 0, 2.5], nh * GP.HALO); nh++; }
  }
  GP.halos(haloBuf, nh);
  const order = [...DOT.values()].sort((a, b) => b.r - a.r);
  for (const d of order) {
    const g = d.g, pulse = Math.abs(g.z) > 3.09 && !RM && !calm ? (now / 1400 + d.x * .01) % 1 : 0;
    dotBuf.set([d.x * DPR, d.y * DPR, d.r * DPR, 0, ...d.c, d.a, hover && hover !== g.key ? .35 : 1, hover === g.key ? 1 : 0, pulse, 0], n * GP.DOT); n++;
  }
  GP.dots(dotBuf, n, dk);
  // labels for the groups that matter
  const o = ox; o.setTransform(DPR, 0, 0, DPR, 0, 0); o.clearRect(0, 0, VW, VH);
  o.font = '600 11px Inter,system-ui,sans-serif'; o.textAlign = 'left';
  const placed = [];
  for (const d of order.slice().sort((a, b) => Math.abs(b.g.z) - Math.abs(a.g.z))) {
    const g = d.g; if (view === 'matrix' || (Math.abs(g.z) < 1.96 && hover !== g.key && G.length > (view === 'scatter' ? 24 : 12))) continue;
    const t = String(g.key), w = o.measureText(t).width; let lx = d.x + d.r + 6, ly = d.y + 4;
    if (lx + w > VW - 8) lx = d.x - d.r - 6 - w;
    if (placed.some(p => Math.abs(p[1] - ly) < 13 && lx < p[0] + p[2] && lx + w > p[0])) continue; placed.push([lx, ly, w]);
    o.globalAlpha = d.a * (hover && hover !== g.key ? .35 : 1); o.fillStyle = dk ? 'rgba(16,17,22,.7)' : 'rgba(255,255,255,.75)'; o.fillRect(lx - 3, ly - 11, w + 6, 15);
    o.fillStyle = dk ? '#ecebf2' : '#1c1c21'; o.fillText(t, lx, ly);
  }
  o.globalAlpha = 1;
}

// ===== KPI tiles =====
const kp = $('#kpis');
function kpis() {
  const out = G.filter(g => Math.abs(g.z) > 3.09), warn = G.filter(g => Math.abs(g.z) > 1.96 && Math.abs(g.z) <= 3.09);
  const my = rows.filter(r => year === 'all' || r.year === year).reduce((s, r) => s + (+r.rows || 0), 0);
  kp.innerHTML = [[fmt(model.P, model.m.unit), model.m.label + ', all', '#2a9d8f'], [G.length, 'groups', ''], [warn.length, 'outside 95%', '#f18a59'], [out.length, 'outside 99.8%', '#dc3c3d'], [my.toLocaleString(), 'member-years', '#4b3fd1']]
    .map(([n, l, c]) => `<div class="kpi"><div class="lay" style="background:${c || 'transparent'}"></div><div class="n" style="color:${c && c !== '#4b3fd1' && c !== '#2a9d8f' ? c : 'inherit'}">${n}</div><div class="l">${esc(l)}</div></div>`).join('');
}

// ===== sockets, deck, drag, fan (same grammar as Journey Studio) =====
const sockEls = {};
for (const s of SOCK) {
  const e = el('div', 'sock', `<div class="well">${s.glyph}</div><div class="what"><span class="enc">${s.label}</span><span class="fld"></span></div><span class="x" title="Clear">✕</span><div class="stripe"></div>`);
  e.tabIndex = 0; e.dataset.sock = s.key; $('#sockets').append(e); sockEls[s.key] = e;
  e.onclick = ev => { if (ev.target.classList.contains('x')) { if (s.key !== 'measure' && s.key !== 'compare' && s.key !== 'x') { set(s.key, null, e); } return; } openFan(s.key); };
  e.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); openFan(s.key); } };
}
const legbar = el('div', 'legbar'); $('#sockets').append(legbar);
function refresh() {
  for (const s of SOCK) {
    const e = sockEls[s.key], x = enc[s.key];
    e.querySelector('.fld').innerHTML = x ? esc(x.label) + (s.key === 'filter' ? ` <span class="gen">${year === 'all' ? 'both years' : year}</span>` : '') : '<span class="gen">none</span>';
    e.querySelector('.stripe').style.background = x ? LAYC[x.kind2] : 'transparent'; e.classList.toggle('empty', !x);
  }
  legbar.innerHTML = '';
  if (enc.filter) for (const y of ['all', ...distinct('year')]) { const b = el('button', 'leg' + (year === y ? ' on' : ''), `<span>${y === 'all' ? 'Both years' : y}</span>`); b.onclick = () => { year = y; update(sockEls.filter); }; legbar.append(b); }
  if (enc.color) for (const [v, c] of palette) { const b = el('div', 'leg', `<span class="sw" style="background:${rgbCss(c)}"></span><span>${esc(v)}</span>`); legbar.append(b); }
  else legbar.append(el('div', 'leg', `<span class="sw" style="background:#dc3c3d"></span>outside 99.8% <span class="sw" style="background:#f18a59;margin-left:6px"></span>outside 95% <span class="sw" style="background:#8a8a93;margin-left:6px"></span>inside`));
  for (const [id, c] of Object.entries(cards)) { const used = SOCK.filter(s => enc[s.key] && enc[s.key].id === id).map(s => s.label); c.classList.toggle('bound', used.length > 0); c.querySelector('.used').textContent = used.length ? ' → ' + used.join(', ') : ''; }
  lineage();
}
function set(key, x, fromEl) { enc[key] = x; if (key === 'filter' && !x) year = 'all'; if (fromEl && x) fly(x, fromEl); update(fromEl); }
// Gemini's flying definition capsule: the formula travels from its card to the socket it fills
function fly(x, to) { if (RM) return; const from = cards[x.id]; if (!from) return; const a = from.getBoundingClientRect(), b = to.getBoundingClientRect();
  const cap = el('div', 'capsule', esc(x.label) + (x.num ? ` = ${esc(x.num)} ÷ ${esc(x.den)}` : '')); cap.style.setProperty('--lay', LAYC[x.kind2]); document.body.append(cap);
  cap.animate([{ transform: `translate(${a.left}px,${a.top}px) scale(1)`, opacity: .95 }, { transform: `translate(${(a.left + b.left) / 2}px,${Math.min(a.top, b.top) - 60}px) scale(.9)`, opacity: 1, offset: .5 }, { transform: `translate(${b.left}px,${b.top}px) scale(.6)`, opacity: 0 }], { duration: 650, easing: 'cubic-bezier(.3,.7,.2,1)' }).onfinish = () => cap.remove(); }
function update(fromEl) { compute(); setPalette(); targetScales(); refresh(); kpis(); saveHash(); if (fromEl) { const e = fromEl; e.classList.remove('snap'); void e.offsetWidth; e.classList.add('snap'); } }
// the deck
const cards = {};
function cardFor(x) {
  const e = el('div', 'card'); e.tabIndex = 0; e.style.setProperty('--lay', LAYC[x.kind2]); cards[x.id] = e;
  const role = x.kind2 === 'rate' ? 'rate · ' + x.unit : x.kind2 === 'total' ? 'total' + (x.unit ? ' · ' + x.unit : '') : x.kind;
  const meta = x.kind2 === 'rate' ? `${x.num} ÷ ${x.den} × ${(+x.scale).toLocaleString()}` : (x.source_field || '');
  const ns = x.kind2 === 'rate' ? notesFor(x.num) : notesFor(x.field);
  const dl = x.kind2 === 'rate' ? `<dl><dt>row</dt><dd>${esc(x.id)}</dd><dt>numerator</dt><dd>${esc(x.num)} · ${esc((FI[x.num] || {}).source_field || '')}</dd><dt>denominator</dt><dd>${esc(x.den)}</dd>${x.lm ? `<dt>layer measure</dt><dd>${esc(x.lm.name)}: ${esc(x.lm.expr)}${x.lm.per ? ' per ' + esc(x.lm.per) : ''}</dd>` : ''}<dt>better</dt><dd>${esc(x.better || 'neither')}</dd></dl>`
    : `<dl><dt>row</dt><dd>${esc(x.id)}</dd><dt>source</dt><dd>${esc(x.source_field || '')}</dd>${x.agg ? `<dt>adds up by</dt><dd>${esc(x.agg)}</dd>` : ''}</dl>`;
  e.innerHTML = `<span class="g">${x.kind2 === 'rate' ? '÷' : x.kind2 === 'total' ? 'Σ' : '▪'}</span><span class="nm">${esc(x.label)}<span class="used"></span></span><span class="role">${esc(role)}</span><span class="meta">${esc(meta)}</span><div class="more">${esc(x.meaning || x.about || '')}${ns.map(n => `<div class="znote"><b>${esc(n.kind.replace('_', ' '))}:</b> ${esc(n.text)}</div>`).join('')}${dl}</div>`;
  bindDrag(e, x); return e;
}
function renderDeck(q) {
  const box = $('#cards'); box.innerHTML = ''; q = (q || '').toLowerCase();
  const m = x => !q || (x.label + ' ' + (x.meaning || x.about || '') + ' ' + x.id).toLowerCase().includes(q);
  for (const [k, lab, list] of [['rate', 'Rates (measure rows)', R], ['dim', 'Dims', F.filter(f => f.kind2 === 'dim')], ['total', 'Totals', F.filter(f => f.kind2 === 'total')]]) {
    const l = list.filter(m); if (!l.length) continue;
    box.append(el('div', 'grp', `<span class="dot" style="background:${LAYC[k]}"></span>${lab} <span class="dim">${l.length}</span>`)); for (const x of l) box.append(cardFor(x));
  }
  refresh();
}
$('#deckfind').oninput = e => renderDeck(e.target.value);
$('#deckpin').onclick = () => { $('#stage').classList.toggle('folded'); setTimeout(resize, 470); };
const ghost = $('#ghost'), why = $('#dropwhy'), svg = $('#cables'); let drag = null;
function bindDrag(e, x) {
  e.addEventListener('pointerdown', ev => {
    if (ev.button !== 0) return; ev.preventDefault(); e.focus({ preventScroll: true }); const s0 = [ev.clientX, ev.clientY]; let on = false;
    const mv = m => { if (!on && Math.hypot(m.clientX - s0[0], m.clientY - s0[1]) > 5) { on = true; start(e, x); } if (on) move(m); };
    const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); if (on) end(); else { e.classList.toggle('open'); SND.tick(); } };
    addEventListener('pointermove', mv); addEventListener('pointerup', up);
  });
  e.addEventListener('keydown', ev => { const k = +ev.key; if (k >= 1 && k <= 5) { const s = SOCK[k - 1], r = accepts(s.key, x); if (r.ok) { set(s.key, x, sockEls[s.key]); SND.snap(); } else { SND.no(); flashWhy(sockEls[s.key], r.why); } } if (ev.key === 'Enter') e.classList.toggle('open'); });
  e.title = 'Drag onto a socket, or press 1–5 (Rate, Compare, Colour, Size, Year)';
}
function start(card, x) {
  SND.pick(); card.classList.add('dragging'); ghost.style.setProperty('--lay', LAYC[x.kind2]);
  ghost.innerHTML = `<span>${esc(x.label)}</span><span class="role">${esc(x.kind2)}</span>`; ghost.hidden = false;
  drag = { card, x, prev: { ...enc }, hot: null, gx: 0, gy: 0, mx: 0, my: 0, vx: 0 };
  for (const s of SOCK) { const r = accepts(s.key, x); sockEls[s.key].classList.toggle('yes', r.ok); sockEls[s.key].classList.toggle('no', !r.ok); }
}
function move(ev) {
  drag.vx = ev.clientX - drag.mx; drag.mx = ev.clientX; drag.my = ev.clientY; if (!drag.gx) { drag.gx = ev.clientX; drag.gy = ev.clientY; }
  let best = null, bd = 90; for (const s of SOCK) { const r = sockEls[s.key].getBoundingClientRect(), d = Math.hypot(ev.clientX - r.left - r.width / 2, ev.clientY - r.top - r.height / 2) - r.width / 2 + 20; if (d < bd) { bd = d; best = s.key; } }
  if (best !== drag.hot) {
    if (drag.hot) { sockEls[drag.hot].classList.remove('hot'); Object.assign(enc, drag.prev); update(); }
    drag.hot = best; why.hidden = !best;
    if (best) { const r = accepts(best, drag.x); sockEls[best].classList.add('hot'); why.textContent = (r.ok ? '✓ ' : '✕ ') + r.why; if (r.ok) { SND.yes(); enc[best] = drag.x; update(); } else SND.no(); }
  }
  why.style.left = ev.clientX + 16 + 'px'; why.style.top = ev.clientY + 18 + 'px';
}
function end() {
  const { card, x, hot } = drag; card.classList.remove('dragging'); why.hidden = true; for (const s of SOCK) sockEls[s.key].classList.remove('yes', 'no', 'hot');
  if (hot && accepts(hot, x).ok) { set(hot, x, sockEls[hot]); SND.snap(); } else { Object.assign(enc, drag.prev); update(); }
  ghost.hidden = true; svg.innerHTML = ''; drag = null;
}
function animGhost(dt) {
  if (!drag || !drag.gx) return; const k = RM ? 1 : Math.min(1, dt * 18);
  let tx = drag.mx + 12, ty = drag.my + 10; if (drag.hot && accepts(drag.hot, drag.x).ok) { const r = sockEls[drag.hot].getBoundingClientRect(); tx = lerp(tx, r.left + 10, .45); ty = lerp(ty, r.top + 6, .45); }
  drag.gx += (tx - drag.gx) * k; drag.gy += (ty - drag.gy) * k; drag.vx *= .85;
  ghost.style.transform = `translate(${drag.gx}px,${drag.gy}px) rotate(${clamp(drag.vx * .9, -14, 14)}deg)`;
  const r = drag.card.getBoundingClientRect(), a = [r.left, r.top + r.height / 2], b = [drag.gx, drag.gy + 14], dx = Math.abs(b[0] - a[0]) * .5, col = LAYC[drag.x.kind2];
  const d = `M${a[0]},${a[1]} C${a[0] - dx},${a[1]} ${b[0]},${b[1] + 80} ${b[0]},${b[1]}`;
  svg.innerHTML = `<path class="glow" d="${d}" stroke="${col}"/><path class="core" d="${d}" stroke="${col}"/>`;
}
function flashWhy(s, t) { const r = s.getBoundingClientRect(); why.textContent = '✕ ' + t; why.hidden = false; why.style.left = r.left + 'px'; why.style.top = r.bottom + 8 + 'px'; setTimeout(() => why.hidden = true, 2200); }
// the fan
let fan = null;
function openFan(key) {
  closeFan(); const box = $('#fan'), sr = sockEls[key].getBoundingClientRect(), wr = wrap.getBoundingClientRect();
  const fits = ALL.filter(x => accepts(key, x).ok), nope = ALL.filter(x => !accepts(key, x).ok);
  box.hidden = false; box.innerHTML = ''; const cx = sr.left + sr.width / 2 - wr.left, cy = sr.bottom - wr.top + 12;
  const sc = el('div', 'scrim'); sc.style.setProperty('--fx', cx + 'px'); sc.style.setProperty('--fy', cy + 'px'); box.append(sc); sc.onclick = () => closeFan(true);
  const n = fits.length, spread = Math.min(56, 6 + n * 3.4), half = Math.sin(Math.max(1, spread) / 2 * Math.PI / 180), Rr = Math.min(1500, Math.max(300, Math.min(VW - 320, n * 78) / (2 * half))), ax = clamp(cx, 130 + half * Rr, VW - 130 - half * Rr) || VW / 2;
  fan = { key, prev: { ...enc }, prevYear: year, cards: [] };
  fits.forEach((x, k) => {
    const ang = n === 1 ? 0 : (k / (n - 1) - .5) * spread, rad = ang * Math.PI / 180, px = ax + Math.sin(rad) * Rr - 75, py = cy + 46 + (1 - Math.cos(rad)) * Rr;
    const c = el('div', 'fc' + (enc[key] && enc[key].id === x.id ? ' cur' : ''), `<div class="rl">${esc(x.kind2)}${x.unit ? ' · ' + esc(x.unit) : ''}</div><div class="nm">${esc(x.label)}</div><div class="ab">${esc(x.meaning || x.about || '')}<br><span class="dim">${esc(accepts(key, x).why)}</span></div>`);
    c.style.setProperty('--lay', LAYC[x.kind2]); c.style.left = px + 'px'; c.style.top = py + 'px';
    const rest = `rotate(${ang}deg)`; c.style.transform = RM ? rest : `translate(${cx - px - 75}px,${cy - py}px) scale(.3)`; c.style.opacity = RM ? 1 : 0;
    setTimeout(() => { c.style.transform = rest; c.style.opacity = 1; }, RM ? 0 : 20 + k * 22);
    c.onmouseenter = () => { c.style.transform = 'translateY(-34px) scale(1.12)'; SND.hover(); enc[key] = x; update(); };
    c.onmouseleave = () => { c.style.transform = rest; };
    c.onclick = ev => { ev.stopPropagation(); fan.commit = true; set(key, x, sockEls[key]); SND.snap(); closeFan(); };
    fan.cards.push(c); box.append(c);
  });
  const hint = el('div', 'fanhint', `${n} fit ${SOCK.find(s => s.key === key).label}${nope.length ? ` · ${nope.length} don't, e.g. ${esc(nope.slice(0, 2).map(x => x.label + ': ' + accepts(key, x).why).join(' · '))}` : ''} · hover to preview, click to keep, Esc to cancel`);
  hint.style.left = Math.max(8, cx - 40) + 'px'; hint.style.top = cy - 2 + 'px'; box.append(hint); SND.pick();
}
function closeFan(cancel) {
  const box = $('#fan'); if (fan && !fan.commit) { Object.assign(enc, fan.prev); year = fan.prevYear; update(); }
  fan = null; box.hidden = true; box.innerHTML = '';
}
// lineage: how the rate on screen is made, from the rows
function lineage() {
  const m = enc.measure, nf = FI[m.num], df = FI[m.den], cf = enc.compare;
  const chip = (f, fb) => `<span class="chip" style="--lay:${LAYC.total}" title="${esc(f ? f.source_field : fb)}">Σ ${esc(f ? f.field : fb)}</span>`;
  const notes = [...notesFor(m.num), ...notesFor(cf.field)].slice(0, 3);
  $('#lineage').innerHTML = `<div class="rh">How this rate is made · from the rows</div>
  <div class="formula"><b>${esc(m.label)}</b> = ${chip(nf, m.num)} ÷ ${chip(df, m.den)}${+m.scale !== 1 ? ' × ' + (+m.scale).toLocaleString() : ''} <span class="dim">per</span> <span class="chip" style="--lay:${LAYC.dim}">${esc(cf.label)}</span>${enc.color && enc.color !== cf ? ` <span class="dim">×</span> <span class="chip" style="--lay:${LAYC.dim}">${esc(enc.color.label)}</span>` : ''}</div>
  ${m.lm ? `<div class="src">layer measure <b>${esc(m.lm.name)}</b>: ${esc(m.lm.table)} · ${esc(m.lm.expr)}${m.lm.per ? ' per ' + esc(m.lm.per) : ''}${m.lm.scale ? ' × ' + esc(m.lm.scale) : ''}</div>` : ''}
  ${nf ? `<div class="src">${esc(m.num)} ← ${esc(nf.source_field)}</div>` : ''}
  ${notes.map((n, i) => `<div class="znote${i ? ' more' : ''}"><b>${esc(n.kind.replace('_', ' '))}</b> (${esc(n.target)}): ${esc(n.text)}</div>`).join('')}
  <div class="znote dim">Synthetic data · <a href="https://github.com/Free-William/Derpybase/blob/master/docs/33-how-we-make-synthetic-data.md" target="_blank" rel="noopener">how we make synthetic data</a></div>`;
}
// hover
const tip = $('#tip');
wrap.addEventListener('pointermove', ev => {
  if (drag || fan) return; const r = wrap.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
  let best = null, bd = 1e9; for (const [k, d] of DOT) { const dd = Math.hypot(d.x - x, d.y - y) - d.r; if (dd < 8 && dd < bd) { bd = dd; best = k; } }
  if (best !== hover) { hover = best; if (best) SND.hover(); }
  if (!best) { tip.hidden = true; return; }
  const g = DOT.get(best).g, m = model.m, lo = g.rate - 1.96 * g.se, hi = g.rate + 1.96 * g.se;
  const verdict = Math.abs(g.z) > 3.09 ? (g.z > 0 ? 'above' : 'below') + ' the 99.8% limit' : Math.abs(g.z) > 1.96 ? (g.z > 0 ? 'above' : 'below') + ' the 95% limit' : 'inside the limits: ordinary variation';
  const good = m.better && Math.abs(g.z) > 1.96 ? ((g.z > 0) === (m.better === 'high') ? ' (better)' : ' (worse)') : '';
  tip.innerHTML = `<div class="ph">${esc(g.key)}</div><div class="psub">${esc(verdict + good)} · z ${g.z.toFixed(1)}</div>
  <div class="prow"><span class="ls" style="background:${LAYC.rate}"></span><span class="k">${esc(m.label)}</span><span class="v">${fmt(g.rate, m.unit)} <span class="dim">(${fmt(Math.max(0, lo), m.unit)}–${fmt(hi, m.unit)})</span></span></div>
  <div class="prow"><span class="ls" style="background:${LAYC.total}"></span><span class="k">${esc((FI[m.num] || {}).label || m.num)}</span><span class="v">${Math.round(g.num).toLocaleString()}</span></div>
  <div class="prow"><span class="ls" style="background:${LAYC.total}"></span><span class="k">${esc((FI[m.den] || {}).label || m.den)}</span><span class="v">${Math.round(g.den).toLocaleString()}</span></div>
  ${enc.size ? `<div class="prow"><span class="ls" style="background:${LAYC.total}"></span><span class="k">${esc(enc.size.label)} (size)</span><span class="v">${Math.round(g.size).toLocaleString()}</span></div>` : ''}
  <div class="znote">${g.n} source rows · all groups ${fmt(model.P, m.unit)}</div>`;
  tip.hidden = false; tip.style.left = clamp(x + 16, 8, VW - tip.offsetWidth - 8) + 'px'; tip.style.top = clamp(y + 14, 60, VH - tip.offsetHeight - 8) + 'px';
});
wrap.addEventListener('pointerleave', () => { hover = null; tip.hidden = true; });
// table view
function table() {
  const t = $('#tableview'); if (!t.hidden) { t.hidden = true; return; }
  const m = model.m; t.innerHTML = `<div class="fh">Table view</div><div class="fs">${esc(m.label)} by ${esc(enc.compare.label)}${enc.color ? ' and ' + esc(enc.color.label) : ''}</div><table><tr><th>Group</th><th class="n">Rate</th><th class="n">${esc(m.num)}</th><th class="n">${esc(m.den)}</th><th class="n">z</th></tr>${G.slice().sort((a, b) => b.z - a.z).map(g => `<tr><td>${esc(g.key)}</td><td class="n">${fmt(g.rate, m.unit)}</td><td class="n">${Math.round(g.num).toLocaleString()}</td><td class="n">${Math.round(g.den).toLocaleString()}</td><td class="n">${g.z.toFixed(1)}</td></tr>`).join('')}</table>`;
  t.hidden = false;
}
// looks, theme, keys, hash
function setLook(l) { body.dataset.look = l; $('#b-look .lbl').textContent = l === 'a' ? 'Look A · Deck' : 'Look B · Fan'; closeFan(); setTimeout(resize, 480); saveHash(); }
$('#b-look').onclick = () => setLook(body.dataset.look === 'a' ? 'b' : 'a');
$('#b-theme').onclick = () => { body.dataset.theme = dark() ? 'light' : 'dark'; try { localStorage.setItem('js-r2-theme', body.dataset.theme); } catch (e) { } setPalette(); refresh(); saveHash(); };
$('#b-sound').onclick = () => $('#b-sound').classList.toggle('on', SND.toggle()); $('#b-sound').classList.toggle('on', SND.on);
$('#b-dice').onclick = () => { dice = !dice; $('#b-dice').classList.toggle('on', dice); if (!dice) for (const g of G) g.draw = null; };
$('#b-table').onclick = table;
const vseg = $('#views'); [['funnel', 'Funnel', 'Claude'], ['scatter', 'Scatter', 'Gemini'], ['matrix', 'Matrix', 'Gemini']].forEach(([v, l, who]) => { const b = el('button', 'tb' + (view === v ? ' on' : ''), l); b.title = l + ' view (idea: ' + who + ') · V cycles'; b.onclick = () => setView(v); vseg.append(b); });
function setView(v) { view = v; vseg.querySelectorAll('button').forEach((b, i) => b.classList.toggle('on', ['funnel', 'scatter', 'matrix'][i] === v)); sockEls.x.classList.toggle('off', v !== 'scatter'); targetScales(); SND.tick(); saveHash(); }
sockEls.x.classList.toggle('off', view !== 'scatter');
$('#b-calm').onclick = () => { calm = !calm; $('#b-calm').classList.toggle('on', calm); SND.tick(); saveHash(); }; $('#b-calm').classList.toggle('on', calm);
$('#b-credits').onclick = () => { const t = $('#tableview'); if (!t.hidden && t.dataset.k === 'c') { t.hidden = true; return; } t.dataset.k = 'c';
  t.innerHTML = `<div class="fh">Who had each idea</div><div class="fs">Synthesis of Will's two V06 picks: Claude's Measure Bench and Gemini's Cedar Valley workbench (round 2)</div><table><tr><th>Idea</th><th>From</th><th>Here</th></tr>${SYN.map(r => `<tr><td>${esc(r.idea)}</td><td>${esc(r.from)}</td><td>${esc(r.here)}</td></tr>`).join('')}</table>`; t.hidden = false; };
addEventListener('keydown', ev => {
  if (ev.target.closest('input')) return; const k = ev.key.toLowerCase();
  if (k === 'escape') closeFan(true); else if (k === 'l') $('#b-look').click(); else if (k === 'd') $('#b-theme').click(); else if (k === 'm') $('#b-sound').click(); else if (k === 't') table(); else if (k === 'h') $('#b-dice').click(); else if (k === '[') $('#deckpin').click(); else if (k === 'v') setView(view === 'funnel' ? 'scatter' : view === 'scatter' ? 'matrix' : 'funnel'); else if (k === 'c') $('#b-calm').click();
});
let ht = 0;
function saveHash() { clearTimeout(ht); ht = setTimeout(() => { const h = new URLSearchParams(); if (body.dataset.look !== 'a') h.set('look', 'b'); h.set('m', enc.measure.id.slice(5)); h.set('c', enc.compare.field); if (enc.color) h.set('k', enc.color.field); if (enc.size) h.set('s', enc.size.field); if (year !== 'all') h.set('y', year); if (view !== 'funnel') h.set('v', view); if (enc.x) h.set('x', enc.x.id.slice(5)); if (calm) h.set('calm', ''); if (dark()) h.set('theme', 'dark'); try { history.replaceState(null, '', '#' + h); } catch (e) { } }, 300); }
let theme = H.get('theme'); if (!theme) try { theme = localStorage.getItem('js-r2-theme'); } catch (e) { }
body.dataset.theme = theme === 'dark' ? 'dark' : 'light'; body.dataset.look = H.get('look') === 'b' ? 'b' : 'a'; $('#b-look .lbl').textContent = body.dataset.look === 'a' ? 'Look A · Deck' : 'Look B · Fan';
resize(); addEventListener('resize', resize); compute(); setPalette(); targetScales(); sx.lo = sx.tlo; sx.hi = sx.thi; sy.lo = sy.tlo; sy.hi = sy.thi; renderDeck(); kpis();
let last = performance.now(), frames = 0;
function frame(now) { const dt = Math.min(.05, (now - last) / 1000); last = now; frames++; step(now, dt); render(now); animGhost(dt); requestAnimationFrame(frame); }
window.__bench = { view: () => view, setView, enc, set: (k, id) => set(k, BY[id], sockEls[k]), openFan, frames: () => frames, gpu: GP.kind };
requestAnimationFrame(frame);
})();
