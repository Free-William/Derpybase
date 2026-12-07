// DERPYBase hybrid kit: shared helpers for network + chart hybrids drawn from rows.
// Every entry in entries/ gets this object as K. Library-free; runs in any browser.
// The shared step is K.relate(): nodes are a group-by on one key, links a self-join on another key.
(function (root) {
  const K = {};
  K.init = function (data) {
    const D = K.D = data;
    K.months = D.months; K.NM = D.months.length; K.NP = D.dict.payer.length;
    // real calendar days: the first day of each month as days since the first month began (no month * 31 shortcuts)
    const d0 = Date.UTC(+D.months[0].slice(0, 4), +D.months[0].slice(5, 7) - 1, 1);
    K.mStart = D.months.map(ym => Math.round((Date.UTC(+ym.slice(0, 4), +ym.slice(5, 7) - 1, 1) - d0) / 864e5));
    K.kindG = D.dict.bill_kind.map(n => own(KGRP, n) ? KGRP[n] : 5);
    K.R = D.rows.map((a, i) => ({i, p:a[0], pr:a[1], sp:a[2], m:a[3], py:a[4], mo:a[5], day:a[6], paid:a[7], dx:a[8], k:a[9], held:a[10]}));
    K.R.forEach(r => { r.kg = K.kindG[r.k]; r.ch = chapter(D.dict.dx[r.dx]); });
    K.chapters = [...new Set(K.R.map(r => r.ch))];
    return K;
  };
  const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  K.dayOf = r => K.mStart[r.mo] + r.day - 1; // a row's day, counted from the first day of the first month
  K.mLab = i => { const [y, m] = K.months[i].split('-'); return MON[m - 1] + ' ' + y; };
  K.esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  K.short = (s, n) => s.length > n ? s.slice(0, n - 1).trim() + '…' : s;
  K.usd = v => { const a = Math.abs(v), s = v < 0 ? '−' : ''; return s + (a >= 1e6 ? '$' + (a / 1e6).toFixed(1) + 'M' : a >= 1e4 ? '$' + Math.round(a / 1e3) + 'k' : a >= 1e3 ? '$' + (a / 1e3).toFixed(1) + 'k' : '$' + Math.round(a)); };
  K.int = v => Math.round(v).toLocaleString('en-US');
  K.PCOL = {BB:'#0072B2', HW:'#009E73', EC:'#D08C00'};
  K.PNAME = {BB:'Bluebonnet', HW:'Heronwood', EC:'East Calder'};
  K.payCol = i => i < 0 ? 'var(--muted)' : own(K.PCOL, K.D.dict.payer[i]) ? K.PCOL[K.D.dict.payer[i]] : K.CAT[i % K.CAT.length];
  K.payName = i => i < 0 ? 'none (held only)' : own(K.PNAME, K.D.dict.payer[i]) ? K.PNAME[K.D.dict.payer[i]] : String(K.D.dict.payer[i]);
  K.payers = () => K.D.dict.payer.map((_, i) => i);
  // Mount SVG or HTML markup through DOMParser, never by assigning markup to an element (Power BI certification lint rejects that).
  K.mount = (el, markup) => {
    const svg = el.namespaceURI === 'http://www.w3.org/2000/svg';
    const doc = new DOMParser().parseFromString(svg ? `<svg xmlns="http://www.w3.org/2000/svg">${markup}</svg>` : `<!DOCTYPE html><body>${markup}`, svg ? 'image/svg+xml' : 'text/html');
    const src = svg ? doc.documentElement : doc.body;
    el.replaceChildren(...[...src.childNodes].map(n => document.importNode(n, true)));
    return el;
  };
  // Build the rows.json shape from plain objects keyed by role (for hosts such as Tableau or Power BI).
  // {provider, practice, specialty, member, payer, service_date, paid, dx, dxdesc, bill_kind, held}; missing -> '(not given)'.
  K.fromRows = function (objs) {
    const NG = '(not given)', dict = {}, idx = {}, cols = ['provider','practice','specialty','member_key','payer','dx','bill_kind'];
    cols.forEach(c => { dict[c] = []; idx[c] = new Map(); });
    const id = (c, v) => { v = v == null || v === '' ? NG : String(v); let i = idx[c].get(v); if (i == null) { i = dict[c].length; dict[c].push(v); idx[c].set(v, i); } return i; };
    // Dates: Y-M-D (1 or 2 digit parts) and M/D/YYYY are read as written, with no time zone shift. A Date object or another
    // string form is read in local time. Anything that still fails gives null and the row is dropped (counted in K.D.dropped).
    const ymd = (y, m, d) => { y = +y; m = +m; d = +d; const t = new Date(y, m - 1, d); return m >= 1 && m <= 12 && d >= 1 && t.getFullYear() === y && t.getMonth() === m - 1 && t.getDate() === d ? y + '-' + String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0') : null; };
    const iso = v => {
      if (v == null || v === '') return null;
      if (v instanceof Date || typeof v === 'number') { const d = new Date(v); return isNaN(d) ? null : ymd(d.getFullYear(), d.getMonth() + 1, d.getDate()); }
      const t = String(v).trim(); let m;
      if ((m = /^(\d{4})-(\d{1,2})-(\d{1,2})(?:$|[T\s])/.exec(t))) return ymd(m[1], m[2], m[3]);
      if ((m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})(?:$|\s)/.exec(t))) return ymd(m[3], m[1], m[2]);
      const d = new Date(t); return isNaN(d) ? null : ymd(d.getFullYear(), d.getMonth() + 1, d.getDate());
    };
    const num = v => { if (typeof v === 'number') return isFinite(v) ? v : 0; let t = String(v == null ? '' : v).trim(); const neg = /^\(.*\)$/.test(t) || /^[-\u2212]/.test(t.replace(/^[($\s]+/, '')); t = t.replace(/[^0-9.]/g, ''); const x = parseFloat(t); return isNaN(x) ? 0 : neg ? -x : x; };
    const heldOf = v => typeof v === 'number' ? v !== 0 : typeof v === 'boolean' ? v : /^(1|true|yes|y)$/i.test(String(v == null ? '' : v).trim());
    const all = objs.map(o => ({o, ds: iso(o.service_date)})), good = all.filter(a => a.ds), badDate = all.length - good.length;
    const ok = good.map(a => a.ds).sort();
    const months = [];
    if (ok.length) { let [y, m] = ok[0].slice(0, 7).split('-').map(Number); const end = ok[ok.length - 1].slice(0, 7);
      for (;;) { const k = y + '-' + String(m).padStart(2, '0'); months.push(k); if (k >= end) break; if (++m > 12) { m = 1; y++; } } }
    const mIdx = new Map(months.map((k, i) => [k, i]));
    const dxdesc = [];
    const rows = good.map(({o, ds}) => {
      const dx = id('dx', o.dx); if (dxdesc[dx] == null) dxdesc[dx] = o.dxdesc ? String(o.dxdesc) : '';
      return [id('provider', o.provider), id('practice', o.practice), id('specialty', o.specialty), id('member_key', o.member), id('payer', o.payer),
        mIdx.get(ds.slice(0, 7)), +ds.slice(8, 10), num(o.paid), dx, id('bill_kind', o.bill_kind), heldOf(o.held) ? 1 : 0];
    });
    return K.init({months: months.length ? months : ['1970-01'], dict, dxdesc, rows, dropped: {badDate}});
  };
  const KGRP = {OFFICE:0, OUTPT:1, ED:2, 'ED-PROF':2, INPT:3, 'INPT-PROF':3, SNF:4, 'SNF-PROF':4};
  K.kindG = [];
  K.KNAMES = ['Office','Outpatient','ER','Inpatient','Nursing facility','Other'];
  K.KCOL = ['#4b3fd1','#56B4E9','#D55E00','#6b4e9b','#8f8f9c','#c3c3cc'];
  K.CAT = ['#4b3fd1','#56B4E9','#E69F00','#009E73','#CC79A7','#0072B2','#D55E00','#8f8f9c','#6b4e9b','#2f8f5b','#b4372b','#F0E442'];
  const CH = {E:'Endocrine', F:'Mental health', I:'Circulatory', N:'Kidney', Z:'Checkups', H:'Ear and eye', J:'Respiratory', K:'Digestive', M:'Musculoskeletal', R:'Symptoms', O:'Pregnancy', P:'Newborn', S:'Injury', G:'Nervous system', L:'Skin', C:'Cancer', D:'Blood'};
  // A code that does not start with a letter (a number, or the '(not given)' placeholder) is chapter 'Other'.
  const chapter = code => { const c = String(code == null ? '' : code).trim().charAt(0).toUpperCase(); return /^[A-Z]$/.test(c) ? (own(CH, c) ? CH[c] : c) : 'Other'; };
  K.reduced = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---- keys a node or a link can be built on. name(id) gives a label.
  K.KEYS = {
    provider: {col:'p', one:'provider', many:'providers', name:id => K.D.dict.provider[id]},
    practice: {col:'pr', one:'practice', many:'practices', name:id => K.D.dict.practice[id]},
    specialty: {col:'sp', one:'specialty', many:'specialties', name:id => K.D.dict.specialty[id]},
    dx: {col:'dx', one:'diagnosis', many:'diagnoses', name:id => K.D.dict.dx[id] + ' ' + K.short(K.D.dxdesc[id], 40)},
    chapter: {col:'ch', one:'diagnosis chapter', many:'diagnosis chapters', name:id => id},
    payer: {col:'py', one:'payer', many:'payers', name:id => K.payName(id)},
    member: {col:'m', one:'patient', many:'patients', name:id => 'Patient ' + K.D.dict.member_key[id]},
    month: {col:'mo', one:'month', many:'months', name:id => K.mLab(id)},
    kind: {col:'kg', one:'bill kind', many:'bill kinds', name:id => K.KNAMES[id]},
  };

  // ---- the shared step. spec: {node, via, minW, from, to, filter(r)}
  // node: a KEYS name. via: a KEYS name or null (no links). Links count distinct shared via-values.
  // Held chains count toward claims, patients and links but never toward paid.
  K.relate = function (rows, s) {
    const N = K.KEYS[s.node], col = N.col, V = s.via ? K.KEYS[s.via].col : null;
    const from = s.from ?? 0, to = s.to ?? K.NM - 1, nodes = new Map(), byVia = new Map();
    for (const r of rows) {
      if (r.mo < from || r.mo > to || (s.filter && !s.filter(r))) continue;
      const id = r[col]; let n = nodes.get(id);
      if (!n) { n = {id, key:s.node + ':' + id, name:N.name(id), cl:0, held:0, paid:0, mem:new Set(), rows:[], py:new Array(K.NP).fill(0), kind:[0, 0, 0, 0, 0, 0], mon:new Array(K.NM).fill(0), deg:0, nb:new Map()}; nodes.set(id, n); }
      n.rows.push(r); n.mem.add(r.m);
      if (r.held) n.held++; else { n.cl++; n.paid += r.paid; n.py[r.py] += r.paid; n.kind[r.kg] += r.paid; n.mon[r.mo] += r.paid; }
      if (V) { const v = r[V]; let set = byVia.get(v); if (!set) byVia.set(v, set = new Set()); set.add(id); }
    }
    const L = new Map();
    for (const set of byVia.values()) { const a = [...set].sort((x, y) => (x > y) - (x < y)); for (let i = 0; i < a.length; i++) for (let j = i + 1; j < a.length; j++) { const k = JSON.stringify([a[i], a[j]]); L.set(k, (L.get(k) || 0) + 1); } }
    const links = [];
    for (const [k, w] of L) { if (w < (s.minW || 1)) continue; const [a, b] = JSON.parse(k); const A = nodes.get(a), B = nodes.get(b); links.push({a:A, b:B, w}); A.deg++; B.deg++; A.nb.set(b, w); B.nb.set(a, w); }
    for (const n of nodes.values()) n.mainPy = n.paid > 0 ? n.py.indexOf(Math.max(...n.py)) : -1; // -1: only held chains
    return {nodes:[...nodes.values()].sort((a, b) => b.paid - a.paid), links, spec:s};
  };

  // ---- recipes: read and change a slot by its path ('nodes.by', 'place.x', 'with.0.by')
  K.get = (o, path) => path.split('.').reduce((v, k) => v == null ? v : v[k], o);
  K.set = (o, path, val) => { const c = JSON.parse(JSON.stringify(o)), ks = path.split('.'); let t = c; ks.slice(0, -1).forEach((k, i) => { if (t[k] == null) t[k] = /^\d+$/.test(ks[i + 1]) ? [] : {}; t = t[k]; }); t[ks[ks.length - 1]] = val; return c; };
  // measures a recipe can name, read off a relate() node
  K.MEAS = {
    paid: {label:'Paid', f:n => n.paid, fmt:v => K.usd(v), log:1},
    patients: {label:'Patients', f:n => n.mem.size, fmt:v => K.int(v), log:1},
    claims: {label:'Claims', f:n => n.cl + n.held, fmt:v => K.int(v), log:1},
    avg: {label:'Paid per claim', f:n => n.cl ? n.paid / n.cl : 0, fmt:v => K.usd(v), log:1},
    links: {label:'Links', f:n => n.deg, fmt:v => K.int(v), log:0},
    held: {label:'Held chains', f:n => n.held, fmt:v => K.int(v), log:0},
  };
  K.label = v => (K.KEYS[v] && K.KEYS[v].many) || (K.MEAS[v] && K.MEAS[v].label) || String(v);

  // ---- layout and drawing helpers
  K.seeded = s => () => (s = s * 16807 % 2147483647) / 2147483647;
  // force(nodes, links, box{x0,x1,y0,y1}, prev Map(key->{x,y}) or null, radii[], iters, {rep, gx, gy}) -> [{x,y}]
  K.force = function (nodes, links, box, prev, rad, iters = 260, o = {}) {
    const REP = o.rep ?? .32, GX = o.gx ?? .03, GY = o.gy ?? .05, rnd = K.seeded(7), n = nodes.length, cx = (box.x0 + box.x1) / 2, cy = (box.y0 + box.y1) / 2;
    const P = nodes.map(d => { const q = prev && prev.get(d.key); return q ? {x:q.x, y:q.y} : {x:cx + (rnd() - .5) * (box.x1 - box.x0) * .6, y:cy + (rnd() - .5) * (box.y1 - box.y0) * .6}; });
    const ix = new Map(nodes.map((d, i) => [d, i])), k = Math.sqrt((box.x1 - box.x0) * (box.y1 - box.y0) / Math.max(n, 1)) * .55;
    for (let it = 0; it < iters; it++) {
      const t = 1 - it / iters, F = P.map(() => ({x:0, y:0}));
      for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) { const dx = P[i].x - P[j].x, dy = P[i].y - P[j].y, d = Math.sqrt(dx * dx + dy * dy + .01), min = rad[i] + rad[j] + 8, f = k * k / d * REP + (d < min ? (min - d) * 3 : 0); F[i].x += dx / d * f; F[i].y += dy / d * f; F[j].x -= dx / d * f; F[j].y -= dy / d * f; }
      for (const l of links) { const i = ix.get(l.a), j = ix.get(l.b); if (i == null || j == null) continue; const dx = P[j].x - P[i].x, dy = P[j].y - P[i].y, d = Math.sqrt(dx * dx + dy * dy) + .01, f = d * d / k * .05 * Math.min(2, .6 + Math.sqrt(l.w || 1) * .3); F[i].x += dx / d * f; F[i].y += dy / d * f; F[j].x -= dx / d * f; F[j].y -= dy / d * f; }
      for (let i = 0; i < n; i++) { F[i].x += (cx - P[i].x) * GX; F[i].y += (cy - P[i].y) * GY; const m = Math.hypot(F[i].x, F[i].y), cap = 2 + 18 * t; if (m > cap) { F[i].x *= cap / m; F[i].y *= cap / m; } P[i].x = Math.min(box.x1 - rad[i], Math.max(box.x0 + rad[i], P[i].x + F[i].x)); P[i].y = Math.min(box.y1 - rad[i], Math.max(box.y0 + rad[i], P[i].y + F[i].y)); }
    }
    return P;
  };
  // dodge(P, radii, box, lock 'x'|'y'|null): push overlapping circles apart (lock 'x' keeps x fixed)
  K.dodge = function (P, rad, box, lock, it = 80) {
    for (let k = 0; k < it; k++) for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) {
      let dx = P[j].x - P[i].x, dy = P[j].y - P[i].y, d = Math.hypot(dx, dy); const min = rad[i] + rad[j] + 2; if (d >= min) continue;
      if (d < .01) { dx = (j % 2 ? 1 : -1) * .5; dy = (i % 2 ? .5 : -.5); d = Math.hypot(dx, dy); }
      const push = (min - d) / 2;
      if (lock === 'x') { const s = Math.sign(dy) || (j % 2 ? 1 : -1); P[i].y -= s * push; P[j].y += s * push; }
      else if (lock === 'y') { const s = Math.sign(dx) || (j % 2 ? 1 : -1); P[i].x -= s * push; P[j].x += s * push; }
      else { P[i].x -= dx / d * push; P[i].y -= dy / d * push; P[j].x += dx / d * push; P[j].y += dy / d * push; }
    }
    P.forEach((p, i) => { p.x = Math.min(box.x1 - rad[i], Math.max(box.x0 + rad[i], p.x)); p.y = Math.min(box.y1 - rad[i], Math.max(box.y0 + rad[i], p.y)); });
  };
  // numScale(values, a, b, log) -> {f, ticks}; band(cats, a, b) -> {f, bw, cats}
  K.numScale = function (vals, a, b, log) {
    if (log) { const pos = vals.filter(v => v > 0), lo = pos.length ? Math.min(...pos) : 1, hi = Math.max(...vals, lo * 10), L0 = Math.floor(Math.log10(lo)), L1 = Math.max(L0 + 1, Math.ceil(Math.log10(hi))); const ticks = []; for (let e = L0; e <= L1; e++) for (const m of [1, 3]) { const v = m * 10 ** e; if (v <= 10 ** L1) ticks.push(v); } return {f:v => a + (Math.log10(Math.max(v, 10 ** L0)) - L0) / (L1 - L0) * (b - a), ticks, log:1}; }
    const hi = Math.max(1e-9, ...vals), mag = 10 ** Math.floor(Math.log10(hi)), step = [1, 2, 2.5, 5, 10].map(x => x * mag / 2).find(st => hi / st <= 6) || mag, top = Math.ceil(hi / step) * step, ticks = [];
    for (let v = 0; v <= top + 1e-9; v += step) ticks.push(+v.toFixed(10));
    return {f:v => a + v / top * (b - a), ticks};
  };
  K.band = (cats, a, b) => { const bw = (b - a) / cats.length, ix = new Map(cats.map((c, i) => [c, i])); return {f:c => a + (ix.get(c) + .5) * bw, bw, cats}; };
  K.ease = t => t < .5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
  // tween(curMap, targetMap, ms, frame): animate {x,y} per key, calls frame() each step
  K.tween = function (cur, target, ms, frame) {
    const from = new Map(); for (const [k, v] of target) from.set(k, cur.get(k) || v);
    if (cur._raf) cancelAnimationFrame(cur._raf);
    if (K.reduced || ms <= 0) { for (const [k, v] of target) cur.set(k, {...v}); frame(); return; }
    const t0 = performance.now(), step = now => { const t = Math.min(1, (now - t0) / ms), e = K.ease(t); for (const [k, v] of target) { const a = from.get(k); cur.set(k, {x:a.x + (v.x - a.x) * e, y:a.y + (v.y - a.y) * e}); } frame(); if (t < 1) cur._raf = requestAnimationFrame(step); };
    cur._raf = requestAnimationFrame(step);
  };
  // donut(x, y, r, parts[], colours[]) -> SVG string (inner radius r/2)
  K.donut = function (x, y, r, parts, cols) {
    const tot = parts.reduce((a, b) => a + b, 0); if (!tot) return `<circle cx="${x}" cy="${y}" r="${r}" fill="var(--panel)" stroke="var(--muted)"/>`;
    const ri = r * .5; let a0 = -Math.PI / 2, s = '';
    parts.forEach((v, i) => { if (!v) return; const a1 = a0 + v / tot * Math.PI * 2; if (v === tot) { s += `<circle cx="${x}" cy="${y}" r="${(r + ri) / 2}" fill="none" stroke="${cols[i]}" stroke-width="${r - ri}"/>`; return; }
      const L = a1 - a0 > Math.PI ? 1 : 0, p = (rr, a) => (x + rr * Math.cos(a)).toFixed(1) + ' ' + (y + rr * Math.sin(a)).toFixed(1);
      s += `<path d="M${p(r, a0)}A${r} ${r} 0 ${L} 1 ${p(r, a1)}L${p(ri, a1)}A${ri} ${ri} 0 ${L} 0 ${p(ri, a0)}Z" fill="${cols[i]}" stroke="var(--panel)" stroke-width=".8"/>`; a0 = a1; });
    return s;
  };
  K.payRing = (x, y, r, n) => K.donut(x, y, r, n.py, K.payers().map(K.payCol));
  K.spark = (x, y, w, h, vals, stroke = 'var(--ink2)') => { const mx = Math.max(1e-9, ...vals); return `<polyline points="${vals.map((v, i) => (x + i / (vals.length - 1) * w).toFixed(1) + ',' + (y + h - v / mx * h).toFixed(1)).join(' ')}" fill="none" stroke="${stroke}" stroke-width="1.3" stroke-linejoin="round"/>`; };
  // stage(el, draw): makes an <svg> filling el, calls draw(svg, W, H) now and on resize. Returns the svg.
  K.stage = function (el, draw) {
    el.style.position = 'relative'; const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('style', 'position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;user-select:none'); el.appendChild(svg);
    let lw = 0; const go = () => { const W = svg.clientWidth, H = svg.clientHeight; if (W && (W !== lw)) { lw = W; draw(svg, W, H); } };
    const ro = new ResizeObserver(go); ro.observe(el); go(); svg.redraw = () => draw(svg, svg.clientWidth, svg.clientHeight); return svg;
  };
  // tooltip shared by every entry
  let tip = null;
  K.tip = function (e, html) { if (!tip) { tip = document.createElement('div'); tip.className = 'hk-tip'; document.body.appendChild(tip); } K.mount(tip, html); tip.style.display = 'block'; const w = tip.offsetWidth, h = tip.offsetHeight; let x = e.clientX + 14, y = e.clientY + 14; if (x + w > innerWidth - 8) x = e.clientX - w - 14; if (y + h > innerHeight - 8) y = e.clientY - h - 14; tip.style.left = Math.max(8, x) + 'px'; tip.style.top = Math.max(8, y) + 'px'; };
  K.hideTip = () => { if (tip) tip.style.display = 'none'; };
  root.HK = K; root.HYBRIDS = root.HYBRIDS || [];
})(typeof window !== 'undefined' ? window : globalThis);
