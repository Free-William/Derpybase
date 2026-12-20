/* V01 Patient journeys, remade: dots drift between care places on a stretched clock (after FlowingData's
   "A Day in the Life"), built live from semantic-layer field chips. Data: window.DATA (synthetic). */
(function(){
'use strict';
const D = window.DATA, R = window.ROWS;
const PLACES = D.places;            // [{id,label,band}]
const BANDS = D.bands;              // ['Community','Ways in','Emergency department','Hospital','Lower care']
const P = D.items;                  // [{id, p:[[placeIdx,min]...], a:{...}, s:[[min,allowed]...], r:0|1}]
const opt = R.options.map(o => ({id: o.option_id, label: o.label, what: o.what_it_changes, default: o.default, credit: o.credit}));
const kit = VK.init({title: 'Patient journeys · remade', sub: D.sub,
  fields: R.fields, shelves: R.shelves, state: Object.fromEntries(R.shelves.map(s => [s.id, s.default ? [s.default] : []])), options: opt,
  layerNote: 'Each chip is a field row of the journeys layer, with its source. Drag one onto Colour or Lanes, a measure onto Size.',
  foot: D.foot, table: k => ({title: 'Where patients are at ' + clockLabel(T), cols: ['Care place', 'Part of care', 'Patients now', 'Allowed $ so far'],
    rows: PLACES.map((pl, i) => [pl.label, pl.band, occ[i] || 0, Math.round(dollars[i] || 0)])})});
const ctx = kit.ctx;
const GPU = VK.gpu(kit), BUF = new Float32Array(P.length * 7 * 2);
const useGpu = () => GPU && kit.opts['v01-gpu'];
// --- clock ---
const H = D.horizon, KNEE = 14400;
const toMin = u => kit.opts['v01-knee'] ? (u < .9 ? Math.expm1(u / .9 * Math.log1p(KNEE)) : KNEE + (u - .9) / .1 * (H - KNEE)) : u * H;
function clockLabel(m){ if (m < 60) return Math.round(m) + ' min'; if (m < 1440) return (m / 60).toFixed(1) + ' h'; return 'day ' + (m / 1440 + 1).toFixed(m < 14400 ? 1 : 0); }
let U = 0.18, T = toMin(U), playing = !VK.reduced, follow = null, hidden = new Set();
// --- controls (bottom of stage) ---
const ctl = VK.el('div', {class: 'vk-ctl', style: 'position:absolute;right:12px;top:6px;z-index:4;background:var(--s1);padding:4px 8px;border:1px solid var(--line);border-radius:var(--r)'});
const play = VK.el('button', {class: 'vk-btn', 'aria-label': 'Play or pause', onclick: () => { playing = !playing; play.textContent = playing ? '❚❚' : '▶'; VK.blip(playing ? 660 : 440); }}, playing ? '❚❚' : '▶');
const slider = VK.el('input', {type: 'range', min: 0, max: 1000, value: U * 1000, 'aria-label': 'Clock from first contact'});
const lab = VK.el('span', {style: 'min-width:150px;font-variant-numeric:tabular-nums'});
slider.addEventListener('input', () => { U = slider.value / 1000; playing = false; play.textContent = '▶'; });
ctl.append(play, slider, lab); kit.stage.append(ctl);
// --- helpers ---
const placeAt = (it, m) => { const p = it.p; let lo = 0; for (let i = 0; i < p.length; i++) if (p[i][1] <= m) lo = i; else break; return p[lo][0]; };
const allowedAt = (it, m) => { let v = 0; for (const [t, a] of it.s) { if (t <= m) v = a; else break; } return v; };
const val = (it, f) => it.a[f];
function cats(f){ if (!f) return ['All']; const c = {}; P.forEach(it => { const v = String(val(it, f)); c[v] = (c[v] || 0) + 1; });
  const order = (D.order[f] || Object.keys(c).sort((a, b) => c[b] - c[a])).filter(v => c[v]); return order.length > 7 ? order.slice(0, 6).concat(['Other']) : order; }
const catOf = (it, f, list) => { if (!f) return 'All'; const v = String(val(it, f)); return list.includes(v) ? v : 'Other'; };
// --- layout: places as a map (no lanes) or bands per lane ---
let centers = [], laneOf = () => 0, lanes = ['All'], colorF = null, colorCats = ['All'], sizeF = null;
function layout(){
  const W = kit.W, Hh = kit.H - (kit.opts['v01-river'] ? 86 : 0) - 110, top = 70;
  colorF = (kit.state.Colour || [])[0]; sizeF = (kit.state.Size || [])[0];
  colorCats = cats(colorF);
  const gF = (kit.state.Group || [])[0]; lanes = cats(gF);
  laneOf = it => lanes.indexOf(catOf(it, gF, lanes));
  const colW = W / BANDS.length;
  centers = [];
  if (lanes.length === 1) {
    PLACES.forEach((pl, i) => { const b = BANDS.indexOf(pl.band), sib = PLACES.filter(q => q.band === pl.band), k = sib.indexOf(pl);
      const nc = sib.length > 3 ? 2 : 1, nr = Math.ceil(sib.length / nc), cx = k % nc, cy = Math.floor(k / nc);
      const off = nc === 2 && cy % 2 ? .1 : 0;
      centers[i] = [[colW * (b + (cx + .5 + off) / nc - (nc === 2 ? .05 : 0)), top + Hh * (cy + .5) / nr]]; });
  } else {
    const lh = Hh / lanes.length;
    PLACES.forEach((pl, i) => { const b = BANDS.indexOf(pl.band); centers[i] = lanes.map((_, l) => [colW * (b + .5), top + lh * (l + .5)]); });
  }
}
// --- per-dot state ---
const rnd = VK.rng(D.seed);
const dots = P.map(it => ({it, x: kit.W / 2 || 400, y: 200, tx: 0, ty: 0, hist: [], jitter: rnd()}));
let occ = [], dollars = [];
const spiral = (k, s) => { const a = k * 2.39996, r = s * Math.sqrt(k); return [Math.cos(a) * r, Math.sin(a) * r]; };
let GAP = 4;
function targets(){
  occ = []; dollars = []; const slot = {};
  { const cnt = {}; let mx = 1; dots.forEach(d => { const k = placeAt(d.it, T) + ':' + laneOf(d.it); mx = Math.max(mx, cnt[k] = (cnt[k] || 0) + 1); });
    const room = Math.min(kit.W / BANDS.length * .26, (kit.H - 200) / (lanes.length === 1 ? 3.2 : lanes.length) * .5); GAP = Math.max(1.6, Math.min(4.2, room / Math.sqrt(mx))); }
  dots.forEach(d => { const pi = placeAt(d.it, T); d.place = pi; d.allowed = allowedAt(d.it, T); const ln = laneOf(d.it); d.lane = ln;
    const key = pi + ':' + ln; const k = slot[key] = (slot[key] || 0) + 1; occ[pi] = (occ[pi] || 0) + 1; dollars[pi] = (dollars[pi] || 0) + d.allowed;
    const c = centers[pi][lanes.length === 1 ? 0 : ln]; const gap = GAP; const o = spiral(k, gap);
    d.tx = c[0] + o[0]; d.ty = c[1] + o[1]; });
}
const maxAllowed = Math.max(...P.map(it => it.s.length ? it.s[it.s.length - 1][1] : 0));
// --- river: share per band over the clock (precomputed per option state) ---
let river = null, riverKnee = null; const RAMP = ['#9dc8f7', '#519ced', '#2370cd', '#0e3d7e'];
function buildRiver(){ const N = 160; river = []; for (let s = 0; s <= N; s++) { const m = toMin(s / N), c = BANDS.map(() => 0); P.forEach(it => c[BANDS.indexOf(PLACES[placeAt(it, m)].band)]++); river.push(c); } riverKnee = kit.opts['v01-knee']; }
// --- draw ---
function col(it){ const s = VK.series(); if (!colorF) return s[0]; const c = catOf(it, colorF, colorCats); return c === 'Other' ? VK.css('--muted') : s[colorCats.indexOf(c) % 8]; }
function draw(){
  const W = kit.W, Hh = kit.H, look = kit.look(); ctx.clearRect(0, 0, W, Hh);
  const ink = VK.css('--ink'), ink2 = VK.css('--ink2'), line = VK.css('--line'), s2 = VK.css('--s2'), coral = VK.css('--c8');
  const colW = W / BANDS.length;
  // band headers + places
  ctx.font = (look === 'a' ? '600 11px ' : '600 12px ') + 'system-ui'; ctx.textAlign = 'center';
  BANDS.forEach((b, i) => { ctx.fillStyle = i % 2 ? s2 : 'transparent'; ctx.fillRect(colW * i, 58, colW, Hh - 58 - (kit.opts['v01-river'] ? 86 : 0) - 40);
    ctx.fillStyle = ink2; ctx.fillText(look === 'a' ? b.toUpperCase() : b, colW * (i + .5), 52); });
  if (lanes.length > 1) { ctx.textAlign = 'left'; ctx.font = '11px system-ui'; const lh = (Hh - (kit.opts['v01-river'] ? 86 : 0) - 110) / lanes.length;
    lanes.forEach((l, i) => { ctx.fillStyle = ink2; ctx.fillText(l, 6, 70 + lh * i + 12); ctx.strokeStyle = line; ctx.beginPath(); ctx.moveTo(0, 70 + lh * i); ctx.lineTo(W, 70 + lh * i); ctx.stroke(); }); }
  if (lanes.length > 1) { ctx.font = '11px system-ui'; ctx.textAlign = 'center'; ctx.fillStyle = ink2;
    const lh = (Hh - (kit.opts['v01-river'] ? 86 : 0) - 110) / lanes.length;
    lanes.forEach((ln, l) => BANDS.forEach((b, bi) => { const n = dots.filter(d => d.lane === l && PLACES[d.place].band === b).length;
      if (n && kit.opts['v01-counts']) ctx.fillText(n, colW * (bi + .5), 70 + lh * (l + 1) - 6); })); }
  PLACES.forEach((pl, i) => centers[i].forEach((c, l) => {
    const n = dots.filter(d => d.place === i && (lanes.length === 1 || d.lane === l)).length;
    if (kit.opts['v01-halo'] && n) { const g = ctx.createRadialGradient(c[0], c[1], 2, c[0], c[1], 10 + Math.sqrt(n) * 6); g.addColorStop(0, VK.css('--c1') + '40'); g.addColorStop(1, 'transparent'); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(c[0], c[1], 10 + Math.sqrt(n) * 6, 0, 7); ctx.fill(); }
    if (lanes.length === 1) { ctx.fillStyle = ink; ctx.font = (look === 'a' ? '11px ' : '12px ') + 'system-ui'; ctx.textAlign = 'center';
      const r = Math.sqrt(Math.max(1, occ[i] || 0)) * GAP + 10; ctx.fillText(pl.label + (kit.opts['v01-counts'] ? ' · ' + (occ[i] || 0) : ''), c[0], c[1] - (lanes.length === 1 ? r : 0) - 4); }
  }));
  // return loops
  if (kit.opts['v01-returns']) { ctx.setLineDash([4, 4]); ctx.strokeStyle = coral; ctx.lineWidth = 1.2; ctx.globalAlpha = .5;
    const er = PLACES.findIndex(p => p.id === 'door'), home = PLACES.findIndex(p => p.id === 'home');
    if (er >= 0 && home >= 0) { const a = centers[home][0], b = centers[er][0]; ctx.beginPath(); ctx.moveTo(a[0], a[1] + 30); ctx.bezierCurveTo(a[0], Hh * .85, b[0], Hh * .85, b[0], b[1] + 30); ctx.stroke(); }
    ctx.setLineDash([]); ctx.globalAlpha = 1; }
  // dots
  const trails = kit.opts['v01-trails'] && !VK.reduced, gpu = useGpu(); let gn = 0; const dark = VK.dark();
  if (GPU) GPU.hide(!gpu);
  dots.forEach(d => { const c = colorF ? catOf(d.it, colorF, colorCats) : 'All'; d.hid = hidden.has(c);
    if (d.hid) return;
    const r = sizeF ? 1.8 + Math.sqrt((sizeF === 'allowed' ? d.allowed : (d.it.a[sizeF] || 0)) / (sizeF === 'allowed' ? maxAllowed : 240)) * 7 : Math.max(1.4, Math.min(2.6, GAP * .6));
    d.r = r; const cc = col(d.it);
    if (gpu) { const [cr, cg, cb] = VK.rgb(cc), o = gn * 7; BUF[o] = d.x; BUF[o + 1] = d.y; BUF[o + 2] = r * 2; BUF[o + 3] = cr; BUF[o + 4] = cg; BUF[o + 5] = cb; BUF[o + 6] = dark ? .9 : .95; gn++;
      if (kit.opts['v01-returns'] && d.it.r) { const [rr, rg, rb] = VK.rgb(coral), q = gn * 7; BUF[q] = d.x; BUF[q + 1] = d.y; BUF[q + 2] = r * 4; BUF[q + 3] = rr; BUF[q + 4] = rg; BUF[q + 5] = rb; BUF[q + 6] = .25 + (VK.reduced ? 0 : .15 * Math.sin(performance.now() / 300 + d.jitter * 6)); gn++; }
      return; }
    if (trails && d.hist.length > 1) { ctx.strokeStyle = cc; ctx.globalAlpha = .18; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(d.hist[0][0], d.hist[0][1]); d.hist.forEach(h => ctx.lineTo(h[0], h[1])); ctx.stroke(); ctx.globalAlpha = 1; }
    ctx.fillStyle = cc; ctx.beginPath();
    if (look === 'a') ctx.rect(d.x - r, d.y - r, r * 2, r * 2); else ctx.arc(d.x, d.y, r, 0, 7);
    ctx.fill();
    if (kit.opts['v01-returns'] && d.it.r) { ctx.strokeStyle = coral; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.arc(d.x, d.y, r + 2, 0, 7); ctx.stroke(); }
  });
  if (gpu) GPU.draw(BUF, gn, {fade: trails ? (dark ? .92 : .86) : 0, glow: dark ? .55 : .3, additive: false});
  // follow
  if (follow) { const d = follow; ctx.strokeStyle = ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(d.x, d.y, (d.r || 3) + 5 + (VK.reduced ? 0 : Math.sin(performance.now() / 200) * 1.5), 0, 7); ctx.stroke();
    ctx.globalAlpha = .55; ctx.setLineDash([2, 3]); ctx.beginPath(); d.it.p.forEach(([pi], k) => { const c = centers[pi][lanes.length === 1 ? 0 : d.lane]; k ? ctx.lineTo(c[0], c[1]) : ctx.moveTo(c[0], c[1]); }); ctx.stroke(); ctx.setLineDash([]); ctx.globalAlpha = 1; }
  // river
  if (kit.opts['v01-river']) { if (!river || riverKnee !== kit.opts['v01-knee']) buildRiver(); const y0 = Hh - 80, h = 60, x0 = 12, w = W - 24, N = river.length - 1, s = VK.series();
    let base = river.map(() => 0);
    BANDS.forEach((b, bi) => { ctx.fillStyle = bi === 0 ? VK.css('--muted') : RAMP[bi - 1]; ctx.globalAlpha = .75; ctx.beginPath();
      river.forEach((c, k) => { const x = x0 + w * k / N, y = y0 + h * (base[k] + c[bi]) / P.length; k ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
      for (let k = N; k >= 0; k--) ctx.lineTo(x0 + w * k / N, y0 + h * base[k] / P.length); ctx.closePath(); ctx.fill(); ctx.globalAlpha = 1;
      river.forEach((c, k) => base[k] += c[bi]); });
    ctx.fillStyle = ink2; ctx.font = '10px system-ui'; ctx.textAlign = 'left'; ctx.fillText('Time river: share of patients in each part of care across the clock (grey community, then light to dark blue: ways in, ER, hospital, lower care)', x0, y0 - 4);
    ctx.strokeStyle = ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x0 + w * U, y0 - 2); ctx.lineTo(x0 + w * U, y0 + h + 2); ctx.stroke(); }
  lab.textContent = clockLabel(T) + ' from first contact';
}
// --- loop ---
let last = performance.now();
function tick(now){ const dt = Math.min(64, now - last); last = now;
  if (playing) { U += dt / 1000 * .018; if (U > 1) U = 0; slider.value = U * 1000; }
  T = toMin(U); targets();
  const k = VK.reduced ? 1 : 1 - Math.pow(.001, dt / 1000 * (kit.look() === 'b' ? 1.6 : 2.4));
  dots.forEach(d => { d.x += (d.tx - d.x) * k; d.y += (d.ty - d.y) * k; if (kit.opts['v01-trails']) { d.hist.push([d.x, d.y]); if (d.hist.length > 14) d.hist.shift(); } });
  draw(); requestAnimationFrame(tick); }
// --- hover + click to follow ---
function nearest(x, y){ let best = null, bd = 144; dots.forEach(d => { if (d.hid) return; const q = (d.x - x) ** 2 + (d.y - y) ** 2; if (q < bd) { bd = q; best = d; } }); return best; }
kit.canvas.addEventListener('pointermove', e => { const r = kit.canvas.getBoundingClientRect(), d = nearest(e.clientX - r.left, e.clientY - r.top);
  if (!d) return kit.showHover(0, 0, null); const a = d.it.a, f = id => kit.field(id).label;
  kit.showHover(e.clientX - r.left, e.clientY - r.top, '<b>' + d.it.id + '</b> <span class=k>(synthetic)</span><br>' + [['channel'], ['cond'], ['age_band'], ['payer'], ['esi']].map(([k]) => '<span class=k>' + VK.esc(f(k)) + ':</span> ' + VK.esc(a[k])).join('<br>') +
    '<br><span class=k>Now:</span> ' + VK.esc(PLACES[d.place].label) + '<br><span class=k>Allowed so far:</span> ' + VK.fmt(d.allowed, '$') + '<br><i>Click to follow</i>'); });
kit.canvas.addEventListener('pointerleave', () => kit.showHover(0, 0, null));
kit.canvas.addEventListener('click', e => { const r = kit.canvas.getBoundingClientRect(); const d = nearest(e.clientX - r.left, e.clientY - r.top); follow = d === follow ? null : d; VK.blip(d ? 760 : 380);
  if (follow) kit.toast('Following ' + d.it.id + ': ' + d.it.p.map(([pi, m]) => PLACES[pi].label).join(' → ')); });
kit.on(() => { layout(); river = null; const s = VK.series();
  kit.setLegend(colorF ? colorCats.map((c, i) => ({key: c, label: c, color: c === 'Other' ? VK.css('--muted') : s[i % 8], off: hidden.has(c), n: P.filter(it => catOf(it, colorF, colorCats) === c).length})) : [],
    k => { hidden.has(k) ? hidden.delete(k) : hidden.add(k); kit.emit(); }); });
requestAnimationFrame(t => { kit.size(); layout(); targets(); dots.forEach(d => { d.x = d.tx; d.y = d.ty; }); tick(t); });
})();
