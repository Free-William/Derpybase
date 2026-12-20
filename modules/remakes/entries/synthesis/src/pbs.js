// ---- Cascade Bench (Claude's round 2 personal best): the diabetes care cascade, one dot per synthetic person.
// Stages are count rows that say what they are counted within; a stage socket takes a row only if it nests in the stage before.
(() => {
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const RM = matchMedia('(prefers-reduced-motion: reduce)').matches, body = document.body, H = new URLSearchParams(location.hash.slice(1));
const hex = h => { const n = parseInt(h.replace('#', ''), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };
const dark = () => body.dataset.theme === 'dark';
const DOC33 = 'https://github.com/Free-William/Derpybase/blob/master/docs/33-how-we-make-synthetic-data.md';
// ===== rows =====
const ST = PB.stages.map(s => ({ ...s, kind2: s.kind === 'rate' ? 'rate' : 'stage' }));
const SI = Object.fromEntries(ST.map(s => [s.id, s]));
const DM = PB.dims.map(d => ({ ...d, id: 'dim:' + d.id, key: d.id, kind2: 'dim', order: d.order.split('|'), colours: d.colours.split('|'), meaning: 'Compare groups by ' + d.label.toLowerCase() + ' (' + d.order.split('|').length + ' value rows)' }));
const DI = Object.fromEntries(DM.map(d => [d.key, d]));
const COLI = { product: 1, county: 2, rural: 3, deprivation: 4, age: 5 };
const P = PB.people.map((r, i) => ({ i, year: 2024 + r[0], product: r[1], county: r[2], rural: r[3], deprivation: r[4], age: r[5], s: new Set(r[6].split('|')), hold: r[7] || '' }));
const LAYC = { stage: '#2370cd', rate: '#8a8a93', dim: '#e76f51' };
$('#rowcount').textContent = (ST.length + DM.length) + ' rows · ' + P.length + ' synthetic people';
$('#subtitle').innerHTML = `One dot per person with diabetes in the invented Cedar Valley plan, poured stage by stage. <a href="${DOC33}" target="_blank" rel="noopener">Synthetic data</a>.`;
// ===== sockets: what nests in what comes from the stage rows' "within" column =====
const SOCKS = [1, 2, 3, 4, 5].map(k => ({ key: 's' + k, label: 'Stage ' + k, glyph: String(k) })).concat([{ key: 'cmp', label: 'Compare', glyph: '◐' }]);
const enc = {};
function accepts(key, x) {
  if (!x) return { ok: false, why: '' };
  if (key === 'cmp') return x.kind2 === 'dim' ? { ok: true, why: x.order.length + ' groups, colours from dims-pb.csv' } : { ok: false, why: 'Compare takes a dim; ' + x.label + ' is a stage' };
  if (x.kind2 === 'dim') return { ok: false, why: x.label + ' is a dim: drop it on Compare' };
  if (x.kind2 === 'rate') return { ok: false, why: x.label + ' is a rate, not a count of people: stages nest counts' };
  const k = +key.slice(1);
  for (let j = 1; j <= 5; j++) if (j !== k && enc['s' + j] && enc['s' + j].id === x.id) return { ok: false, why: x.label + ' is already Stage ' + j };
  if (k === 1) return !x.within ? { ok: true, why: 'the root: everyone the cascade starts from' } : { ok: false, why: `${x.label} is counted within ${SI[x.within].label}: start from the root` };
  const prev = enc['s' + (k - 1)];
  if (!prev) return { ok: false, why: 'fill Stage ' + (k - 1) + ' first' };
  if (x.within === prev.id) return { ok: true, why: `counted within ${prev.label} (row says within=${prev.id})` };
  return { ok: false, why: `${x.label} is counted within ${x.within ? SI[x.within].label : 'nothing (it is a root)'}, not ${prev.label}` };
}
const chainIds = (H.get('s') || 'dm_all.dx.seen.a1c.ctrl').split('.').filter(id => SI[id]);
const fullChain = chainIds.slice();
enc.cmp = H.get('k') === '' ? null : DI[H.get('k') || 'product'] || null;
let year = H.get('yr') === '2024' ? 2024 : H.get('yr') === '2025' ? 2025 : 0, focus = null, hoverGroup = null, hover = -1, keyStep = 0, hop = false, hopT = 0, hopVals = null;
const chain = () => { const out = []; for (let k = 1; k <= 5; k++) { const x = enc['s' + k]; if (!x) break; out.push(x); } return out; };
function prune() { let prev = null; for (let k = 1; k <= 5; k++) { const x = enc['s' + k]; if (!x) { prev = 'gap'; continue; } if (prev === 'gap' || (k === 1 ? x.within : x.within !== (prev && prev.id))) enc['s' + k] = null; prev = enc['s' + k] || 'gap'; } }
// ===== groups =====
const gOf = p => enc.cmp ? p[enc.cmp.key] : 'All';
const groups = () => enc.cmp ? enc.cmp.order : ['All'];
const gCol = g => { if (!enc.cmp) return hex(dark() ? '#338ced' : '#257de0'); const i = enc.cmp.order.indexOf(g); return hex(enc.cmp.colours[i] || '#888888'); };
let gate = !H.has('open'), std = H.has('std');   // Gemini's P50 gate and direct age standardization
const live = p => gate ? !p.hold : true;
const people = () => P.filter(p => live(p) && (!year || p.year === year) && (!focus || gOf(p) === focus));
// ===== canvas + GPU =====
const wrap = $('#mapwrap'), bg = document.createElement('canvas'); Object.assign(bg.style, { position: 'absolute', inset: 0, width: '100%', height: '100%' }); wrap.prepend(bg);
let GP; try { GP = GPU.make($('#gl')); } catch (e) { const c = document.createElement('canvas'); c.id = 'gl'; $('#gl').replaceWith(c); GP = GPU.fallback(c); }
const bx = bg.getContext('2d'), ox = $('#ov').getContext('2d');
let VW = 1, VH = 1, DPR = 1, L = {};
function resize() { const r = wrap.getBoundingClientRect(); VW = r.width; VH = r.height; DPR = Math.min(2, devicePixelRatio || 1); for (const c of [bg, $('#ov')]) { c.width = VW * DPR; c.height = VH * DPR; } GP.resize(VW, VH, DPR); layout(); }
// ===== layout: every person gets a seat in each column they reach, and a seat in the tray under the stage they missed =====
const E = new Map();   // key "person:col" or "person:tray:col" -> sprite with spring state
let cols = [];
function layout() {
  const ch = chain(), ps = people(), n = Math.max(1, ch.length);
  const x0 = 60, x1 = VW - 30, y0 = 150, y1 = VH - 180, base = y0 + (y1 - y0) * .74, colW = (x1 - x0) / n;
  const N0 = Math.max(1, ...ch.map(s => ps.filter(p => p.s.has(s.id)).length), 1);
  const side = clamp(Math.sqrt(colW * .66 * (base - y0 - 40) / N0), 4, 13), per = Math.max(3, Math.floor(colW * .66 / side));
  L = { x0, x1, y0, y1, base, colW, side, per, N0 };
  const ord = groups(), sortP = (a, b) => (ord.indexOf(gOf(a)) - ord.indexOf(gOf(b))) || a.i - b.i;
  const want = new Map(); cols = [];
  ch.forEach((st, k) => {
    const cx = x0 + colW * (k + .5), inn = ps.filter(p => p.s.has(st.id)).sort(sortP);
    const lost = k ? cols[k - 1].inn.filter(p => !p.s.has(st.id)) : [];
    inn.forEach((p, i) => want.set(p.i + ':' + k, { p, k, x: cx - per * side / 2 + (i % per + .5) * side, y: base - (Math.floor(i / per) + .5) * side, tray: false }));
    lost.forEach((p, i) => want.set(p.i + ':t' + k, { p, k, x: cx - per * side / 2 + (i % per + .5) * side, y: base + 26 + (Math.floor(i / per) + .5) * side * .92, tray: true }));
    cols.push({ st, cx, inn, lost, top: base - Math.ceil(inn.length / per) * side });
  });
  for (const [key, w] of want) {
    let e = E.get(key);
    if (!e) { // pour: start where this person sat in the column before
      const from = w.k ? E.get(w.p.i + ':' + (w.k - 1)) : null;
      e = { x: from ? from.x : w.x, y: from ? from.y : w.y - 40, vx: 0, vy: 0, a: 0, r: 0, c: gCol(gOf(w.p)).slice(), delay: RM ? 0 : (w.k ? .05 + (w.y < L.base ? (L.base - w.y) / 900 : .25) + Math.random() * .25 : Math.random() * .35) };
      E.set(key, e);
    }
    Object.assign(e, { tx: w.x, ty: w.y, ta: 1, p: w.p, k: w.k, tray: w.tray, gone: false });
  }
  for (const [key, e] of E) if (!want.has(key)) { e.gone = true; e.ta = 0; }
}
function step(dt) {
  const K = 150, Cc = 2 * Math.sqrt(K) * .8;
  for (const [key, e] of E) {
    if (e.delay > 0) { e.delay -= dt; continue; }
    if (RM) { e.x = e.tx; e.y = e.ty; e.a = e.ta; } else { e.vx += (K * (e.tx - e.x) - Cc * e.vx) * dt; e.vy += (K * (e.ty - e.y) - Cc * e.vy) * dt; e.x += e.vx * dt; e.y += e.vy * dt; e.a += (e.ta - e.a) * Math.min(1, dt * 7); }
    const ct = gCol(gOf(e.p)); for (let j = 0; j < 3; j++) e.c[j] += (ct[j] - e.c[j]) * Math.min(1, dt * 6);
    if (e.gone && e.a < .02) E.delete(key);
  }
}
// ===== key step comparison: funnel limits around the plan rate =====
// direct age standardization (Gemini): weight each age band's rate by the whole plan's age mix at the step before;
// a band the group has nobody in borrows the plan's rate for that band, and the strip says so
function stdRate(q, ps, a, b, plan) {
  const ages = [...new Set(ps.map(p => p.age))]; let s = 0, w = 0;
  for (const ag of ages) { const W = ps.filter(p => p.age === ag && p.s.has(a.id)).length; if (!W) continue; const qa = q.filter(p => p.age === ag && p.s.has(a.id)), qd = qa.length;
    const pa = ps.filter(p => p.age === ag && p.s.has(a.id)), pr = pa.filter(p => p.s.has(b.id)).length / pa.length;
    s += W * (qd ? qa.filter(p => p.s.has(b.id)).length / qd : pr); w += W; }
  return w ? s / w : plan; }
const byAge = () => enc.cmp && enc.cmp.key === 'age';
function compare() {
  const ch = chain(); if (ch.length < 2) return null;
  const k = keyStep && keyStep < ch.length ? keyStep : ch.length - 1, a = ch[k - 1], b = ch[k];
  const ps = P.filter(p => live(p) && (!year || p.year === year)), den = ps.filter(p => p.s.has(a.id)).length, num = ps.filter(p => p.s.has(b.id)).length, rate = den ? num / den : 0;
  const rows = groups().map(g => {
    const q = ps.filter(p => gOf(p) === g), d = q.filter(p => p.s.has(a.id)).length, n = q.filter(p => p.s.has(b.id)).length, r = d ? (std && !byAge() ? stdRate(q, ps, a, b, rate) : n / d) : 0, se = Math.sqrt(rate * (1 - rate) / Math.max(1, d));
    const out = !d ? 'held' : r < rate - 3.09 * se ? 'low' : r > rate + 3.09 * se ? 'high' : r < rate - 1.96 * se ? 'low95' : r > rate + 1.96 * se ? 'high95' : 'in';
    return { g, d, n, r, lo95: rate - 1.96 * se, hi95: rate + 1.96 * se, lo99: rate - 3.09 * se, hi99: rate + 3.09 * se, out };
  });
  return { k, a, b, den, num, rate, rows };
}
const READ = { held: 'held: nobody at the step before', in: 'within what chance gives', low95: 'below (95% only)', high95: 'above (95% only)', low: 'below (99.8%)', high: 'above (99.8%)' };
function strip() {
  const c = compare(), box = $('#cmpstrip');
  if (!c) { box.innerHTML = '<div class="rh">Add a second stage to compare groups</div>'; return; }
  const bin = (n, p) => { let x = 0; for (let i = 0; i < n; i++) if (Math.random() < p) x++; return x; };
  if (hop && (!hopVals || hopT <= 0)) { hopVals = c.rows.map(r => r.d ? bin(r.d, c.rate) / r.d : 0); hopT = .8; }
  const W = 150;
  box.innerHTML = `<div class="rh">${esc(c.b.short)} of ${esc(c.a.short)} · by ${esc(enc.cmp ? enc.cmp.label : 'whole plan')}${std ? (byAge() ? ' · age-std off: comparing by age already' : ' · age-standardized') : ''} <span class="dim">· plan ${(c.rate * 100).toFixed(0)}% · band = where chance alone lands</span></div>` +
    c.rows.map((r, i) => {
      const X = v => clamp(v, 0, 1) * W, rv = hop && hopVals ? hopVals[i] : r.r, col = enc.cmp ? enc.cmp.colours[enc.cmp.order.indexOf(r.g)] : '#257de0';
      return `<div class="cr${focus === r.g ? ' on' : ''}${hoverGroup && hoverGroup !== r.g ? ' dim' : ''}" data-g="${esc(r.g)}"><span class="sw" style="background:${col}"></span><span class="gl">${esc(r.g)}</span>
      <svg width="${W}" height="16" aria-hidden="true"><rect x="${X(r.lo99)}" y="3" width="${Math.max(0, X(r.hi99) - X(r.lo99))}" height="10" rx="3" class="b99"/><rect x="${X(r.lo95)}" y="3" width="${Math.max(0, X(r.hi95) - X(r.lo95))}" height="10" rx="3" class="b95"/><line x1="${X(c.rate)}" x2="${X(c.rate)}" y1="0" y2="16" class="pl"/>${r.d ? `<circle cx="${X(rv)}" cy="8" r="${clamp(2 + Math.sqrt(r.d), 3, 7)}" fill="${col}" class="pt"/>` : ''}</svg>
      <span class="v">${r.d ? Math.round(rv * 100) + '%' : '–'}</span><span class="n">${r.n}/${r.d}</span><span class="rd ${r.out}">${hop ? 'chance draw' : READ[r.out]}</span></div>`;
    }).join('');
  box.querySelectorAll('.cr').forEach(e => {
    e.onmouseenter = () => { hoverGroup = e.dataset.g; SND.hover(); }; e.onmouseleave = () => { hoverGroup = null; };
    e.onclick = () => { focus = focus === e.dataset.g ? null : e.dataset.g; SND.pick(); layout(); strip(); saveHash(); };
  });
}
// ===== drawing =====
const dotBuf = new Float32Array(P.length * 12 * GP.DOT), ribBuf = new Float32Array(60000);
function band(pts, w, col, al, speed, dash, nv) {
  let len = 0; const Ls = [0]; for (let k = 1; k < pts.length; k++) { len += Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]); Ls.push(len); }
  for (let k = 0; k < pts.length - 1; k++) {
    if ((nv + 6) * GP.RIB >= ribBuf.length) break;
    const p = pts[k], q = pts[k + 1], dx = q[0] - p[0], dy = q[1] - p[1], d = Math.hypot(dx, dy) || 1, nx = -dy / d * w, ny = dx / d * w;
    for (const v of [[p[0] + nx, p[1] + ny, Ls[k], 1], [p[0] - nx, p[1] - ny, Ls[k], -1], [q[0] + nx, q[1] + ny, Ls[k + 1], 1], [q[0] + nx, q[1] + ny, Ls[k + 1], 1], [p[0] - nx, p[1] - ny, Ls[k], -1], [q[0] - nx, q[1] - ny, Ls[k + 1], -1]]) { ribBuf.set([v[0] * DPR, v[1] * DPR, v[2] * DPR, v[3], ...col, al, speed, dash], nv * GP.RIB); nv++; }
  }
  return nv;
}
const curve = (a, b, n = 18) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, s = t * t * (3 - 2 * t); return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * s]; });
const lit = e => (!hoverGroup || gOf(e.p) === hoverGroup) && (hover < 0 || e.p.i === hover);
function render(now) {
  const dk = dark(), ink = dk ? '#ecebf2' : '#1c1c21', ink2 = dk ? '#a9a8b6' : '#5d5d66', c = bx;
  c.setTransform(DPR, 0, 0, DPR, 0, 0); c.clearRect(0, 0, VW, VH);
  // baseline + tray shelf
  c.fillStyle = dk ? 'rgba(255,255,255,.12)' : 'rgba(0,0,0,.12)'; c.fillRect(L.x0 - 10, L.base + 2, L.x1 - L.x0 + 20, 1.5);
  c.fillStyle = dk ? 'rgba(255,255,255,.03)' : 'rgba(0,0,0,.025)'; c.fillRect(L.x0 - 10, L.base + 14, L.x1 - L.x0 + 20, L.y1 - L.base + 10);
  c.font = '600 10px Inter,system-ui,sans-serif'; c.fillStyle = ink2; c.textAlign = 'left'; c.fillText('NOT YET REACHED · the gap at each step', L.x0 - 8, L.base + 26 - 2 + L.y1 - L.base + 4);
  GP.begin(); let nv = 0; const ch = chain();
  // flows between columns: a band for those who carried on, a dashed drop for those who didn't
  cols.forEach((cl, k) => {
    if (!k) return; const pv = cols[k - 1], w = clamp(cl.inn.length / L.N0 * 26, 1.5, 26), hw = L.per * L.side / 2;
    const col = enc.cmp ? [.45, .5, .6] : hex(dk ? '#338ced' : '#257de0');
    // a crisp Sankey-like band from the top of the pile before to the top of this one, with a thin pulsing ribbon on its spine
    const ax = pv.cx + hw + 4, bx2 = cl.cx - hw - 4, at = pv.top, bt = cl.top, mid = (ax + bx2) / 2;
    c.beginPath(); c.moveTo(ax, at); c.bezierCurveTo(mid, at, mid, bt, bx2, bt); c.lineTo(bx2, L.base); c.lineTo(ax, L.base); c.closePath();
    const gr = c.createLinearGradient(ax, 0, bx2, 0), cs = `rgba(${col.map(v => Math.round(v * 255)).join(',')},`; gr.addColorStop(0, cs + (dk ? '.20)' : '.14)')); gr.addColorStop(1, cs + (dk ? '.10)' : '.07)'));
    c.fillStyle = gr; c.fill();
    nv = band(curve([ax, (at + L.base) / 2], [bx2, (bt + L.base) / 2]), 1.2, col, dk ? .7 : .55, .6, 0, nv);
    if (cl.lost.length) nv = band(curve([pv.cx + hw + 4, L.base - 6], [cl.cx - hw * .3, L.base + 22]), clamp(cl.lost.length / L.N0 * 26, 1.2, 14) / 2, hex(dk ? '#e76624' : '#f47230'), .35, .8, 1, nv);
  });
  // the hovered person's thread through every column they reached
  if (hover >= 0) { const pts = []; for (let k = 0; k < cols.length; k++) { const e = E.get(hover + ':' + k) || E.get(hover + ':t' + k); if (e) pts.push([e.x, e.y]); } if (pts.length > 1) nv = band(pts, 1.6, dk ? [1, 1, 1] : [.1, .1, .12], .9, 1.2, 0, nv); }
  GP.ribbons(ribBuf, nv, now / 1000);
  let n = 0;
  for (const e of E.values()) {
    if (e.delay > 0 || e.a < .02 || n >= P.length * 12) continue; const on = lit(e);
    dotBuf.set([e.x * DPR, e.y * DPR, (L.side * .4) * DPR, e.tray ? 1 : e.p.hold ? 2 : 0, ...(e.p.hold ? hex(dk ? '#eb6263' : '#dc3c3d') : e.c), e.a * (on ? .95 : .22), on ? 1 : 0, e.p.i === hover ? 1 : 0, 0, 0], n * GP.DOT); n++;
  }
  GP.dots(dotBuf, n, dk);
  // labels: count, share of the step before, the row behind the stage
  const o = ox; o.setTransform(DPR, 0, 0, DPR, 0, 0); o.clearRect(0, 0, VW, VH);
  const cmp = compare();
  cols.forEach((cl, k) => {
    const pv = k ? cols[k - 1].inn.length : 0, y = Math.min(cl.top, L.base - 30) - 12, key = cmp && cmp.k === k;
    o.textAlign = 'center'; o.fillStyle = ink; o.font = '700 22px Inter,system-ui,sans-serif'; o.fillText(cl.inn.length, cl.cx, y - 30);
    o.font = '600 12px Inter,system-ui,sans-serif'; o.fillText(cl.st.label, cl.cx, y - 14);
    o.font = '11px Inter,system-ui,sans-serif'; o.fillStyle = ink2; o.fillText(k ? Math.round(cl.inn.length / Math.max(1, pv) * 100) + '% of ' + cols[k - 1].st.short + (key ? '  · compared below' : '') : 'the root', cl.cx, y);
    if (key) { o.strokeStyle = dk ? 'rgba(255,255,255,.35)' : 'rgba(0,0,0,.3)'; o.setLineDash([3, 3]); o.strokeRect(cl.cx - L.colW / 2 + 6, y - 50, L.colW - 12, L.base - y + 50 + 6); o.setLineDash([]); }
    const leak = k ? cl.inn.filter(p => !p.s.has(cols[k - 1].st.id)).length : 0;
    if (leak) { o.fillStyle = dk ? '#eb6263' : '#dc3c3d'; o.font = '700 11px Inter,system-ui,sans-serif'; o.fillText(`✕ ${leak} never ${cols[k - 1].st.short.toLowerCase()}`, cl.cx, y - 54); }
    if (k && cl.lost.length) { o.fillStyle = ink2; o.font = '11px Inter,system-ui,sans-serif'; o.fillText(`${cl.lost.length} ${cols[k - 1].st.short.toLowerCase()}, not ${cl.st.short.toLowerCase()}`, cl.cx, L.base + 20); }
  });
  if (!ch.length) { o.textAlign = 'center'; o.fillStyle = ink2; o.font = '14px Inter,system-ui,sans-serif'; o.fillText('Drop a root stage on Stage 1 to start the pour', VW / 2, VH / 2); }
}
// ===== the bench =====
const items = ST.concat(DM);
const B = Bench({
  socks: SOCKS, items, enc, accepts,
  color: x => LAYC[x.kind2],
  card: x => x.kind2 === 'dim' ? { glyph: '▪', role: 'dim', meta: x.order.length + ' value rows', more: `${esc(x.meaning)}<dl><dt>row</dt><dd>dims-pb.csv · ${esc(x.key)}</dd><dt>field</dt><dd>${esc(x.field)}</dd><dt>values</dt><dd>${esc(x.order.join(', '))}</dd></dl>` }
    : { glyph: x.kind2 === 'rate' ? '÷' : 'Σ', role: x.kind2 === 'rate' ? 'rate' : 'count of people', meta: x.within ? 'within ' + SI[x.within].short : 'root', more: `${esc(x.meaning)}<dl><dt>row</dt><dd>cascade-stages.csv · ${esc(x.id)}</dd><dt>within</dt><dd>${esc(x.within || '(root)')}</dd>${x.rate ? `<dt>rate</dt><dd>${esc(x.rate)}${x.mods ? ' · ' + esc(x.mods.replace(/;/g, '; ')) : ''}</dd>` : ''}<dt>source</dt><dd>${esc(x.source)}</dd></dl>` },
  groups: [[LAYC.stage, 'Stages (counts of people)', ST.filter(s => s.kind2 === 'stage')], [LAYC.rate, 'Rates', ST.filter(s => s.kind2 === 'rate')], [LAYC.dim, 'Dims', DM]],
  sockText: (k, x) => x ? esc(k === 'cmp' ? x.label : x.short) : '<span class="gen">' + (k === 'cmp' ? 'none' : 'empty') + '</span>',
  change: (preview, key) => { prune(); if (key === 'cmp' && !preview) focus = null; layout(); legend(); lineage(); strip(); if (!preview) saveHash(); },
});
function legend() {
  const lb = B.legbar; lb.innerHTML = ''; if (!enc.cmp) return;
  enc.cmp.order.forEach((g, i) => { const n = people().filter(p => gOf(p) === g && enc.s1 && p.s.has(enc.s1.id)).length; const e = document.createElement('div'); e.className = 'leg'; e.innerHTML = `<span class="sw" style="background:${enc.cmp.colours[i]}"></span><span>${esc(g)}</span><span class="c">${n}</span>`; e.onmouseenter = () => { hoverGroup = g; SND.hover(); }; e.onmouseleave = () => hoverGroup = null; lb.append(e); });
}
function lineage() {
  const ch = chain(), ok = Object.entries(PB.checks).map(([k, v]) => k + (v ? ' ✓' : ' ✕')).join(' · ') + (gate ? '' : ' · <b>gate open: PB-B6 broken on screen</b>');
  $('#lineage').innerHTML = `<div class="rh">Where each stage comes from · the stage rows</div>
  <div class="formula">${ch.map((s, i) => `<span class="chip" style="--lay:${LAYC.stage}">${i + 1} ${esc(s.id)}</span>`).join(' ⊃ ')}${enc.cmp ? ` <span class="chip" style="--lay:${LAYC.dim}">by ${esc(enc.cmp.key)}</span>` : ''}</div>
  ${ch.map(s => `<div class="src"><b>${esc(s.short)}</b> ← ${esc(s.source)}</div>`).join('')}
  <div class="znote more">Busters (rows/busters-pb.csv): ${PB.busters.map(b => `<b>${esc(b.id)}</b> ${esc(b.scenario)}: ${esc(b.expect)}`).join(' · ')}</div>
  <div class="znote"><b>P50 gate</b> (Gemini): ${nHeld} planted bad records ${gate ? 'held out' : '<b>let in</b>'}: ${Object.entries(why).map(([k, v]) => v + ' ' + esc(k)).join(' · ')}</div>
  <div class="znote">Synthetic people on the Cedar Valley layer's counts · <a href="${DOC33}" target="_blank" rel="noopener">how we make synthetic data</a> · build checks ${ok}</div>`;
}
// hover a person
const tip = $('#tip');
wrap.addEventListener('pointermove', ev => {
  if (B.busy()) return; const r = wrap.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
  if (ev.target.closest('#cmpstrip,#lineage,#sockets,#tableview')) { if (hover >= 0) { hover = -1; tip.hidden = true; } return; }
  let best = null, bd = L.side * .7; for (const e of E.values()) { if (e.gone) continue; const d = Math.hypot(e.x - x, e.y - y); if (d < bd) { bd = d; best = e; } }
  const h = best ? best.p.i : -1; if (h !== hover) { hover = h; if (h >= 0) SND.hover(); }
  if (!best) { tip.hidden = true; return; }
  const p = best.p, ch = chain(), got = ch.filter(s => p.s.has(s.id)), miss = ch.find(s => !p.s.has(s.id));
  tip.innerHTML = `<div class="ph">Synthetic person · ${p.year}</div><div class="psub">${esc(p.product)} · ${esc(p.county)} · ${esc(p.rural)} · age ${esc(p.age)} · deprivation ${esc(p.deprivation)}</div>
  <div class="prow"><span class="ls" style="background:#2370cd"></span><span class="k">Reached</span><span class="v">${got.map(s => esc(s.short)).join(' → ')}</span></div>${miss ? `<div class="prow"><span class="ls" style="background:#f47230"></span><span class="k">Stopped before</span><span class="v">${esc(miss.short)}</span></div>` : ''}<div class="znote">Invented person, drawn from the stage rows' rates</div>`;
  tip.hidden = false; tip.style.left = clamp(x + 16, 8, VW - tip.offsetWidth - 8) + 'px'; tip.style.top = clamp(y + 14, 60, VH - tip.offsetHeight - 8) + 'px';
});
wrap.addEventListener('pointerleave', () => { hover = -1; tip.hidden = true; });
wrap.addEventListener('click', ev => { // click a column to compare that step
  if (ev.target.closest('.sock,#lineage,#cmpstrip,#fan,#tableview') || !cols.length) return; const r = wrap.getBoundingClientRect(), x = ev.clientX - r.left;
  const k = cols.findIndex(cl => Math.abs(cl.cx - x) < L.colW / 2); if (k > 0) { keyStep = k; SND.tick(); strip(); saveHash(); }
});
function table() {
  const t = $('#tableview'); if (!t.hidden) { t.hidden = true; return; }
  const ch = chain(), ps = people();
  t.innerHTML = `<div class="fh">Table view</div><div class="fs">${year || '2024 and 2025'} · people at each stage</div><table><tr><th>Group</th>${ch.map(s => `<th class="n">${esc(s.short)}</th>`).join('')}</tr>${groups().map(g => `<tr><td>${esc(g)}</td>${ch.map(s => `<td class="n">${ps.filter(p => gOf(p) === g && p.s.has(s.id)).length}</td>`).join('')}</tr>`).join('')}</table>`;
  t.hidden = false;
}
// years, pour, what-if, looks, theme, keys, hash
const yb = $('#years'); [[0, 'Both'], [2024, '2024'], [2025, '2025']].forEach(([y, l]) => { const b = document.createElement('button'); b.className = 'tb'; b.textContent = l; b.dataset.y = y; b.onclick = () => { year = y; SND.tick(); yb.querySelectorAll('button').forEach(q => q.classList.toggle('on', +q.dataset.y === year)); layout(); legend(); strip(); saveHash(); }; b.classList.toggle('on', y === year); yb.append(b); });
function pour() { E.clear(); const ids = chain().map(s => s.id); for (let k = 1; k <= 5; k++) enc['s' + k] = null; layout(); strip(); B.refresh(); ids.forEach((id, i) => setTimeout(() => { B.set('s' + (i + 1), SI[id], B.sockEls['s' + (i + 1)]); SND.snap(); }, RM ? 0 : 250 + i * 750)); }
$('#b-pour').onclick = pour;
const nHeld = P.filter(p => p.hold).length, why = {}; P.forEach(p => { if (p.hold) why[p.hold] = (why[p.hold] || 0) + 1; });
function setGate(g) { gate = g; $('#b-gate .lbl').textContent = gate ? 'Gate: shielded' : 'Gate: open'; $('#b-gate').classList.toggle('warn', !gate); SND.tick(); layout(); legend(); lineage(); strip(); saveHash(); }
$('#b-gate').onclick = () => setGate(!gate); $('#b-gate .lbl').textContent = gate ? 'Gate: shielded' : 'Gate: open'; $('#b-gate').classList.toggle('warn', !gate);
$('#b-std').onclick = () => { std = !std; $('#b-std').classList.toggle('on', std); SND.tick(); strip(); saveHash(); }; $('#b-std').classList.toggle('on', std);
$('#b-credits').onclick = () => { const t = $('#tableview'); if (!t.hidden && t.dataset.k === 'c') { t.hidden = true; return; } t.dataset.k = 'c';
  t.innerHTML = `<div class="fh">Who had each idea</div><div class="fs">Synthesis of Will's two personal-best picks: Claude's Cascade Bench and Gemini's Cedar Valley Command Atlas (round 2)</div><table><tr><th>Idea</th><th>From</th><th>Here</th></tr>${SYN.map(r => `<tr><td>${esc(r.idea)}</td><td>${esc(r.from)}</td><td>${esc(r.here)}</td></tr>`).join('')}</table>`; t.hidden = false; };
$('#b-hop').onclick = () => { hop = !hop; hopVals = null; $('#b-hop').classList.toggle('on', hop); SND.tick(); strip(); };
function setLook(l) { body.dataset.look = l; $('#b-look .lbl').textContent = l === 'a' ? 'Look A · Deck' : 'Look B · Fan'; B.closeFan(); setTimeout(resize, 480); saveHash(); }
$('#b-look').onclick = () => setLook(body.dataset.look === 'a' ? 'b' : 'a');
$('#b-theme').onclick = () => { body.dataset.theme = dark() ? 'light' : 'dark'; try { localStorage.setItem('js-r2-theme', body.dataset.theme); } catch (e) { } legend(); strip(); saveHash(); };
$('#b-sound').onclick = () => $('#b-sound').classList.toggle('on', SND.toggle()); $('#b-sound').classList.toggle('on', SND.on);
$('#b-table').onclick = table;
addEventListener('keydown', ev => {
  if (ev.target.closest('input') || B.busy()) return; const k = ev.key.toLowerCase();
  if (k === 'l') $('#b-look').click(); else if (k === 'd') $('#b-theme').click(); else if (k === 'm') $('#b-sound').click(); else if (k === 't') table(); else if (k === 'p') pour(); else if (k === 'h') $('#b-hop').click(); else if (k === 'g') $('#b-gate').click(); else if (k === 'a') $('#b-std').click(); else if (k === '[') $('#deckpin').click();
});
let ht = 0;
function saveHash() { clearTimeout(ht); ht = setTimeout(() => { const h = new URLSearchParams(); if (body.dataset.look !== 'a') h.set('look', 'b'); h.set('s', chain().map(s => s.id).join('.')); h.set('k', enc.cmp ? enc.cmp.key : ''); if (year) h.set('yr', year); if (focus) h.set('focus', focus); if (keyStep) h.set('step', keyStep); if (!gate) h.set('open', ''); if (std) h.set('std', ''); if (dark()) h.set('theme', 'dark'); if (H.has('nobuild')) h.set('nobuild', ''); try { history.replaceState(null, '', '#' + h); } catch (e) { } }, 300); }
let theme = H.get('theme'); if (!theme) try { theme = localStorage.getItem('js-r2-theme'); } catch (e) { }
body.dataset.theme = theme === 'dark' ? 'dark' : 'light'; body.dataset.look = H.get('look') === 'b' ? 'b' : 'a'; $('#b-look .lbl').textContent = body.dataset.look === 'a' ? 'Look A · Deck' : 'Look B · Fan';
keyStep = +H.get('step') || 0; if (H.get('focus')) focus = H.get('focus');
resize(); addEventListener('resize', resize); B.renderDeck(); legend(); lineage(); strip();
if (H.has('nobuild') || RM) { fullChain.forEach((id, i) => enc['s' + (i + 1)] = SI[id]); prune(); layout(); legend(); lineage(); strip(); B.refresh(); }
else { fullChain.forEach((id, i) => setTimeout(() => { B.set('s' + (i + 1), SI[id], B.sockEls['s' + (i + 1)]); SND.snap(); }, 300 + i * 750)); }
let last = performance.now(), frames = 0;
function frame(now) {
  const dt = Math.min(.05, (now - last) / 1000); last = now; frames++;
  if (hop) { hopT -= dt; if (hopT <= 0) strip(); }
  step(dt); render(now); B.animGhost(dt); requestAnimationFrame(frame);
}
window.__pb = { setGate, gate: () => gate, enc, accepts, SI, DI, set: (k, id) => B.set(k, SI[id] || DI[id], B.sockEls[k]), frames: () => frames, gpu: GP.kind, compare };
requestAnimationFrame(frame);
})();
