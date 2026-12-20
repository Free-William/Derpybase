// ---- World Bench: Gapminder bubbles, every control read from field rows (role, unit, scale, additive) and value rows. ----
(() => {
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t;
const RM = matchMedia('(prefers-reduced-motion: reduce)').matches, body = document.body, H = new URLSearchParams(location.hash.slice(1));
const hex = h => { const n = parseInt(h.replace('#', ''), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };
const dark = () => body.dataset.theme === 'dark';
const YRS = GM.years, C = GM.countries;
const F = W3.fields.map(f => ({ ...f, id: 'field:' + f.id, key: f.id, kind2: f.role === 'dim' ? 'dim' : f.additive === '1' ? 'total' : 'rate' }));
const FI = Object.fromEntries(F.map(f => [f.key, f]));
const CATS = W3.cats;
const LAYC = { rate: '#2a9d8f', total: '#4b3fd1', dim: '#e76f51' };
$('#rowcount').textContent = (F.length + CATS.length) + ' rows · ' + C.length + ' countries';
$('#subtitle').textContent = `${C.length} countries, ${YRS[0]}–${YRS[YRS.length - 1]}. ${GM.licence}.`;
const fmtV = (v, f) => f.key === 'gdp' ? '$' + (v >= 1000 ? Math.round(v / 1000) + 'k' : Math.round(v)) : f.key === 'pop' ? (v >= 1e6 ? (v / 1e6).toFixed(1) + ' bn' : v >= 1000 ? Math.round(v / 1000) + ' m' : Math.round(v) + ' k') : f.key === 'lex' ? v.toFixed(1) + ' y' : String(v);

// ===== what each socket accepts: role, additive and scale come from the field rows =====
const SOCKS = [{ key: 'x', label: 'X', glyph: '↔' }, { key: 'y', label: 'Y', glyph: '↕' }, { key: 'size', label: 'Size', glyph: '⬤' }, { key: 'color', label: 'Colour', glyph: '◐' }];
function accepts(s, x) {
  if (!x) return { ok: false, why: '' };
  if (s === 'x' || s === 'y') return x.role === 'measure' ? { ok: true, why: `${x.scale} scale (from the row) · ${x.unit}` } : { ok: false, why: x.label + ' is a dim: drop it on Colour' };
  if (s === 'size') return x.role !== 'measure' ? { ok: false, why: x.label + ' is a dim' } : x.additive === '1' ? { ok: true, why: 'Area by ' + x.label + ': it adds up, so bigger means more' } : { ok: false, why: x.label + ' is per person and doesn\'t add up: a big bubble would mean nothing' };
  if (s === 'color') return x.role === 'dim' ? { ok: true, why: CATS.filter(c => c.field === x.key).length + ' value rows with colours' } : { ok: false, why: 'Colour takes a dim; ' + x.label + ' goes on X, Y or Size' };
  return { ok: false, why: '' };
}
const enc = { x: FI[H.get('x') || 'gdp'], y: FI[H.get('y') || 'lex'], size: H.get('s') === '' ? null : FI[H.get('s') || 'pop'], color: FI[H.get('k') || 'region'] };
let yearF = H.has('yr') ? +H.get('yr') : YRS[0], playing = !H.has('yr');
const yIdx = y => { let i = 0; while (i < YRS.length - 2 && YRS[i + 1] <= y) i++; return i; };
const valAt = (c, key, y) => { const i = yIdx(y), a = c[key][i], b = c[key][i + 1]; if (a == null) return b; if (b == null) return a; const t = clamp((y - YRS[i]) / (YRS[i + 1] - YRS[i]), 0, 1); return a + (b - a) * t; };
// scales: extents across every year, so the axes hold still while time plays
const ext = key => { let lo = Infinity, hi = -Infinity; for (const c of C) for (const v of c[key]) if (v != null && v > 0) { lo = Math.min(lo, v); hi = Math.max(hi, v); } return [lo, hi]; };
const EXT = Object.fromEntries(['lex', 'gdp', 'pop'].map(k => [k, ext(k)]));
const sc = { x: { lo: 0, hi: 1 }, y: { lo: 0, hi: 1 } };
function targetOf(axis) { const f = enc[axis], [lo, hi] = EXT[f.key]; return f.scale === 'log' ? [Math.log(lo * .9), Math.log(hi * 1.1)] : [Math.max(0, lo - (hi - lo) * .05), hi + (hi - lo) * .05]; }
const tr = (axis, v) => enc[axis].scale === 'log' ? Math.log(Math.max(1e-9, v)) : v;

// ===== canvas + GPU =====
const wrap = $('#mapwrap'), bg = document.createElement('canvas'); Object.assign(bg.style, { position: 'absolute', inset: 0, width: '100%', height: '100%' }); wrap.prepend(bg);
let GP; try { GP = GPU.make($('#gl')); } catch (e) { const c = document.createElement('canvas'); c.id = 'gl'; $('#gl').replaceWith(c); GP = GPU.fallback(c); }
const bx = bg.getContext('2d'), ox = $('#ov').getContext('2d');
let VW = 1, VH = 1, DPR = 1, plot = {};
function resize() { const r = wrap.getBoundingClientRect(); VW = r.width; VH = r.height; DPR = Math.min(2, devicePixelRatio || 1); for (const c of [bg, $('#ov')]) { c.width = VW * DPR; c.height = VH * DPR; } GP.resize(VW, VH, DPR); plot = { x0: 70, x1: VW - 30, y0: 150, y1: VH - 150 }; }
const X = v => plot.x0 + (tr('x', v) - sc.x.lo) / (sc.x.hi - sc.x.lo) * (plot.x1 - plot.x0);
const Y = v => plot.y1 - (tr('y', v) - sc.y.lo) / (sc.y.hi - sc.y.lo) * (plot.y1 - plot.y0);
const S = C.map(() => ({ x: 0, y: 0, vx: 0, vy: 0, r: 0, c: [.5, .5, .5], placed: false }));
const catCol = (f, v) => { const c = CATS.find(c => c.field === f.key && c.value === v); return c ? hex(dark() ? c.color_dark : c.color) : [.55, .55, .6]; };
let hover = -1, legendPick = null; const pinned = new Set((H.get('pin') || '').split(',').filter(Boolean));
let trails = false;
const smax = () => enc.size ? EXT[enc.size.key][1] : 1;
function step(now, dt) {
  const k = RM ? 1 : Math.min(1, dt * 5);
  for (const a of ['x', 'y']) { const [lo, hi] = targetOf(a); sc[a].lo += (lo - sc[a].lo) * k; sc[a].hi += (hi - sc[a].hi) * k; }
  C.forEach((c, i) => {
    const s = S[i], xv = valAt(c, enc.x.key, yearF), yv = valAt(c, enc.y.key, yearF); if (xv == null || yv == null) { s.hide = true; return; } s.hide = false;
    const tx = X(xv), ty = Y(yv);
    if (!s.placed || RM) { s.x = tx; s.y = ty; s.placed = true; } else { const K = 120, Cc = 2 * Math.sqrt(K) * .85; s.vx += (K * (tx - s.x) - Cc * s.vx) * dt; s.vy += (K * (ty - s.y) - Cc * s.vy) * dt; s.x += s.vx * dt; s.y += s.vy * dt; }
    const rt = enc.size ? 2.5 + 40 * Math.sqrt((valAt(c, enc.size.key, yearF) || 0) / smax()) : 5; s.r += (rt - s.r) * Math.min(1, dt * 8);
    const ct = enc.color ? catCol(enc.color, c[enc.color.key]) : [.45, .5, .6]; for (let j = 0; j < 3; j++) s.c[j] += (ct[j] - s.c[j]) * Math.min(1, dt * 6);
  });
}
const dotBuf = new Float32Array(C.length * GP.DOT), ribBuf = new Float32Array(200000);
function strip(pts, w, col, al, nv) {
  let len = 0; const L = [0]; for (let k = 1; k < pts.length; k++) { len += Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]); L.push(len); }
  for (let k = 0; k < pts.length - 1; k++) {
    if ((nv + 6) * GP.RIB >= ribBuf.length) break;
    const p = pts[k], q = pts[k + 1], dx = q[0] - p[0], dy = q[1] - p[1], d = Math.hypot(dx, dy) || 1, nx = -dy / d * w, ny = dx / d * w, fa = al * (.25 + .75 * k / pts.length);
    const V = [[p[0] + nx, p[1] + ny, L[k], 1], [p[0] - nx, p[1] - ny, L[k], -1], [q[0] + nx, q[1] + ny, L[k + 1], 1], [q[0] + nx, q[1] + ny, L[k + 1], 1], [p[0] - nx, p[1] - ny, L[k], -1], [q[0] - nx, q[1] - ny, L[k + 1], -1]];
    for (const v of V) { ribBuf.set([v[0] * DPR, v[1] * DPR, v[2] * DPR, v[3], ...col, fa, .4, 0], nv * GP.RIB); nv++; }
  }
  return nv;
}
const isLit = i => (hover < 0 || hover === i || pinned.has(C[i].id)) && (!legendPick || legendPick(C[i]));
function render(now) {
  const dk = dark(), c = bx; c.setTransform(DPR, 0, 0, DPR, 0, 0); c.clearRect(0, 0, VW, VH);
  // watermark year
  c.font = `700 ${Math.min(220, VW / 4.5)}px Inter,system-ui,sans-serif`; c.textAlign = 'center'; c.fillStyle = dk ? 'rgba(255,255,255,.045)' : 'rgba(0,0,0,.05)'; c.fillText(Math.floor(yearF), (plot.x0 + plot.x1) / 2, (plot.y0 + plot.y1) / 2 + 70);
  // axes and grid
  const ink2 = dk ? '#a9a8b6' : '#5d5d66'; c.font = '11px Inter,system-ui,sans-serif'; c.fillStyle = ink2;
  const ticks = a => { const f = enc[a]; if (f.scale === 'log') { const out = []; for (let e = -2; e < 8; e++) for (const m of [1, 2, 5]) { const v = m * 10 ** e, t = Math.log(v); if (t >= sc[a].lo && t <= sc[a].hi) out.push(v); } return out; } const st = (sc[a].hi - sc[a].lo) / 5, p = 10 ** Math.floor(Math.log10(st)), s2 = [1, 2, 5, 10].map(m => m * p).find(m => m >= st); const out = []; for (let v = Math.ceil(sc[a].lo / s2) * s2; v <= sc[a].hi; v += s2) out.push(v); return out; };
  c.textAlign = 'center'; for (const v of ticks('x')) { const x = X(v); c.fillStyle = dk ? 'rgba(255,255,255,.05)' : 'rgba(0,0,0,.05)'; c.fillRect(x, plot.y0, 1, plot.y1 - plot.y0); c.fillStyle = ink2; c.fillText(fmtV(v, enc.x), x, plot.y1 + 16); }
  c.textAlign = 'right'; for (const v of ticks('y')) { const y = Y(v); c.fillStyle = dk ? 'rgba(255,255,255,.05)' : 'rgba(0,0,0,.05)'; c.fillRect(plot.x0, y, plot.x1 - plot.x0, 1); c.fillStyle = ink2; c.fillText(fmtV(v, enc.y), plot.x0 - 8, y + 4); }
  c.textAlign = 'right'; c.fillText(`${enc.x.label} (${enc.x.unit}, ${enc.x.scale} scale) →`, plot.x1, plot.y1 + 34);
  c.save(); c.translate(16, (plot.y0 + plot.y1) / 2); c.rotate(-Math.PI / 2); c.fillText(`${enc.y.label} (${enc.y.unit}, ${enc.y.scale} scale) →`, 0, 0); c.restore();
  // GPU: trails, then bubbles (big ones first, so small ones stay visible on top)
  GP.begin(); let nv = 0;
  const trailFor = i => { const cc = C[i], pts = []; for (const y of YRS) { if (y > yearF) break; const xv = cc[enc.x.key][YRS.indexOf(y)], yv = cc[enc.y.key][YRS.indexOf(y)]; if (xv != null && yv != null) pts.push([X(xv), Y(yv)]); } pts.push([S[i].x, S[i].y]); return pts; };
  C.forEach((cc, i) => { if (S[i].hide) return; const on = hover === i || pinned.has(cc.id); if (on || (trails && isLit(i))) nv = strip(trailFor(i), on ? 2.6 : 1, S[i].c, on ? .85 : .25, nv); });
  GP.ribbons(ribBuf, nv, now / 1000);
  const order = C.map((_, i) => i).filter(i => !S[i].hide).sort((a, b) => S[b].r - S[a].r); let n = 0;
  for (const i of order) { const s = S[i], lit = isLit(i) ? 1 : 0; dotBuf.set([s.x * DPR, s.y * DPR, s.r * DPR, 0, ...s.c, .92, lit, hover === i || pinned.has(C[i].id) ? 1 : 0, 0, 0], n * GP.DOT); n++; }
  GP.dots(dotBuf, n, dk);
  // labels: the biggest few, plus pinned and hovered
  const o = ox; o.setTransform(DPR, 0, 0, DPR, 0, 0); o.clearRect(0, 0, VW, VH); o.font = '600 11px Inter,system-ui,sans-serif'; const placed = [];
  const want = order.slice().reverse().filter(i => hover === i || pinned.has(C[i].id) || S[i].r > 16);
  for (const i of [...want].sort((a, b) => (hover === b) - (hover === a) || pinned.has(C[b].id) - pinned.has(C[a].id))) {
    const s = S[i], t = C[i].name, w = o.measureText(t).width, lx = s.x - w / 2, ly = s.y - s.r - 5;
    if (placed.some(p => Math.abs(p[1] - ly) < 13 && lx < p[0] + p[2] && lx + w > p[0])) continue; placed.push([lx, ly, w]);
    o.globalAlpha = isLit(i) ? 1 : .3; o.fillStyle = dk ? 'rgba(16,17,22,.72)' : 'rgba(255,255,255,.8)'; o.fillRect(lx - 3, ly - 11, w + 6, 15); o.fillStyle = dk ? '#ecebf2' : '#1c1c21'; o.fillText(t, lx, ly);
  }
  o.globalAlpha = 1;
  drawYearbar();
}
// ===== year bar =====
const yb = $('#ybar'), ybx = yb.getContext('2d');
function drawYearbar() {
  const r = yb.getBoundingClientRect(), w = r.width, h = r.height; if (yb.width !== Math.round(w * DPR)) { yb.width = w * DPR; yb.height = h * DPR; }
  const c = ybx, dk = dark(); c.setTransform(DPR, 0, 0, DPR, 0, 0); c.clearRect(0, 0, w, h);
  const x0 = 8, x1 = w - 8, Xy = y => x0 + (y - YRS[0]) / (YRS[YRS.length - 1] - YRS[0]) * (x1 - x0), mid = h / 2 + 2;
  c.fillStyle = dk ? 'rgba(255,255,255,.08)' : 'rgba(0,0,0,.07)'; c.fillRect(x0, mid - 2, x1 - x0, 4);
  c.fillStyle = dk ? '#6aa2ff' : '#2f6fde'; c.fillRect(x0, mid - 2, Xy(yearF) - x0, 4);
  c.font = '10px Inter,system-ui,sans-serif'; c.textAlign = 'center'; c.fillStyle = dk ? '#a9a8b6' : '#8a8a93';
  for (let y = 1800; y <= 2024; y += 25) { c.fillRect(Xy(y), mid + 4, 1, 4); c.fillText(y, Xy(y), mid + 18); }
  c.fillStyle = dk ? '#fff' : '#1c1c21'; c.beginPath(); c.arc(Xy(yearF), mid, 6, 0, 7); c.fill();
  c.font = '600 12px Inter,system-ui,sans-serif'; c.fillText(Math.floor(yearF), clamp(Xy(yearF), x0 + 16, x1 - 16), mid - 10);
}
yb.addEventListener('pointerdown', ev => {
  const was = playing; playing = false; updPlay();
  const to = cx => { const r = yb.getBoundingClientRect(); yearF = YRS[0] + clamp((cx - r.left - 8) / (r.width - 16), 0, 1) * (YRS[YRS.length - 1] - YRS[0]); };
  to(ev.clientX); SND.tick();
  const mv = m => to(m.clientX), up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); saveHash(); };
  addEventListener('pointermove', mv); addEventListener('pointerup', up);
});
function updPlay() { $('#b-play').textContent = playing ? '❚❚' : '▶'; }
$('#b-play').onclick = () => { playing = !playing; if (yearF >= YRS[YRS.length - 1]) yearF = YRS[0]; updPlay(); SND.tick(); };

// ===== the bench (deck, sockets, fan) =====
const B = Bench({
  socks: SOCKS, items: F, enc, accepts, fixed: ['x', 'y'],
  color: x => LAYC[x.kind2],
  card: x => ({ glyph: x.role === 'dim' ? '▪' : x.kind2 === 'total' ? 'Σ' : '÷', role: x.role === 'dim' ? 'dim' : (x.additive === '1' ? 'total' : 'per person') + ' · ' + x.unit,
    meta: x.role === 'dim' ? CATS.filter(c => c.field === x.key).length + ' value rows' : x.scale + ' scale · ' + x.grain,
    more: `${esc(x.meaning)}<dl><dt>row</dt><dd>${esc(x.id)}</dd><dt>source</dt><dd>${esc(x.source)}</dd><dt>grain</dt><dd>${esc(x.grain)}</dd>${x.scale ? `<dt>scale</dt><dd>${esc(x.scale)}</dd><dt>adds up</dt><dd>${x.additive === '1' ? 'yes' : 'no'}</dd>` : ''}<dt>licence</dt><dd>CC-BY Gapminder</dd></dl>` }),
  groups: [[LAYC.rate, 'Per-person measures', F.filter(f => f.kind2 === 'rate')], [LAYC.total, 'Totals', F.filter(f => f.kind2 === 'total')], [LAYC.dim, 'Dims', F.filter(f => f.kind2 === 'dim')]],
  change: () => { legend(); lineage(); saveHash(); },
});
function legend() {
  const lb = B.legbar; lb.innerHTML = ''; if (!enc.color) return;
  for (const c of CATS.filter(c => c.field === enc.color.key).sort((a, b) => a.order - b.order)) {
    const n = C.filter(x => x[enc.color.key] === c.value).length, e = document.createElement('div'); e.className = 'leg';
    e.innerHTML = `<span class="sw" style="background:${dark() ? c.color_dark : c.color}"></span><span>${esc(c.label)}</span><span class="c">${n}</span>`;
    e.onmouseenter = () => { legendPick = x => x[enc.color.key] === c.value; SND.hover(); }; e.onmouseleave = () => legendPick = null; lb.append(e);
  }
}
function lineage() {
  const row = f => f ? `<div class="src"><b>${esc(f.label)}</b> ← ${esc(f.source)} · ${esc(f.unit || '')} · ${f.scale ? esc(f.scale) + ' scale' : ''}</div>` : '';
  $('#lineage').innerHTML = `<div class="rh">Where each encoding comes from · the field rows</div>
  <div class="formula"><span class="chip" style="--lay:${LAYC[enc.x.kind2]}">X ${esc(enc.x.key)}</span> <span class="chip" style="--lay:${LAYC[enc.y.kind2]}">Y ${esc(enc.y.key)}</span> ${enc.size ? `<span class="chip" style="--lay:${LAYC.total}">size ${esc(enc.size.key)}</span>` : ''} ${enc.color ? `<span class="chip" style="--lay:${LAYC.dim}">colour ${esc(enc.color.key)}</span>` : ''}</div>
  ${row(enc.x)}${row(enc.y)}${row(enc.size)}<div class="znote more">${esc(GM.note)}</div><div class="znote">${esc(GM.licence)} · ${esc(GM.source)}</div>`;
}
// hover + pin
const tip = $('#tip');
wrap.addEventListener('pointermove', ev => {
  if (B.busy()) return; const r = wrap.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
  let best = -1, bd = 1e9; C.forEach((c, i) => { if (S[i].hide) return; const d = Math.hypot(S[i].x - x, S[i].y - y) - S[i].r; if (d < 6 && d < bd) { bd = d; best = i; } });
  if (best !== hover) { hover = best; if (best >= 0) SND.hover(); }
  if (best < 0) { tip.hidden = true; return; }
  const c = C[best], row = f => f ? `<div class="prow"><span class="ls" style="background:${LAYC[f.kind2]}"></span><span class="k">${esc(f.label)}</span><span class="v">${f.role === 'dim' ? esc((CATS.find(q => q.field === f.key && q.value === c[f.key]) || {}).label || c[f.key]) : fmtV(valAt(c, f.key, yearF), f)}</span></div>` : '';
  tip.innerHTML = `<div class="ph">${esc(c.name)}</div><div class="psub">${Math.floor(yearF)} · click to pin a trail</div>${row(enc.x)}${row(enc.y)}${row(enc.size)}${row(enc.color)}<div class="znote">${esc(GM.licence)}</div>`;
  tip.hidden = false; tip.style.left = clamp(x + 16, 8, VW - tip.offsetWidth - 8) + 'px'; tip.style.top = clamp(y + 14, 60, VH - tip.offsetHeight - 8) + 'px';
});
wrap.addEventListener('pointerleave', () => { hover = -1; tip.hidden = true; });
wrap.addEventListener('click', ev => { if (ev.target.closest('.sock,#lineage,#yearbar,#fan,#tableview')) return; if (hover >= 0) { const id = C[hover].id; pinned.has(id) ? pinned.delete(id) : pinned.add(id); SND.pick(); saveHash(); } });
function table() {
  const t = $('#tableview'); if (!t.hidden) { t.hidden = true; return; }
  const rows = C.map(c => ({ c, x: valAt(c, enc.x.key, yearF), y: valAt(c, enc.y.key, yearF), s: enc.size ? valAt(c, enc.size.key, yearF) : null })).filter(r => r.x != null).sort((a, b) => (b.s || 0) - (a.s || 0)).slice(0, 40);
  t.innerHTML = `<div class="fh">Table view · ${Math.floor(yearF)}</div><div class="fs">Top 40 by ${esc(enc.size ? enc.size.label : 'name')}</div><table><tr><th>Country</th><th class="n">${esc(enc.x.label)}</th><th class="n">${esc(enc.y.label)}</th>${enc.size ? `<th class="n">${esc(enc.size.label)}</th>` : ''}</tr>${rows.map(r => `<tr><td>${esc(r.c.name)}</td><td class="n">${fmtV(r.x, enc.x)}</td><td class="n">${fmtV(r.y, enc.y)}</td>${enc.size ? `<td class="n">${fmtV(r.s, enc.size)}</td>` : ''}</tr>`).join('')}</table>`;
  t.hidden = false;
}
// looks, theme, keys, hash
function setLook(l) { body.dataset.look = l; $('#b-look .lbl').textContent = l === 'a' ? 'Look A · Deck' : 'Look B · Fan'; B.closeFan(); setTimeout(resize, 480); saveHash(); }
$('#b-look').onclick = () => setLook(body.dataset.look === 'a' ? 'b' : 'a');
$('#b-theme').onclick = () => { body.dataset.theme = dark() ? 'light' : 'dark'; try { localStorage.setItem('js-r2-theme', body.dataset.theme); } catch (e) { } legend(); saveHash(); };
$('#b-sound').onclick = () => $('#b-sound').classList.toggle('on', SND.toggle()); $('#b-sound').classList.toggle('on', SND.on);
$('#b-trails').onclick = () => { trails = !trails; $('#b-trails').classList.toggle('on', trails); };
$('#b-table').onclick = table;
addEventListener('keydown', ev => {
  if (ev.target.closest('input') || B.busy()) return; const k = ev.key.toLowerCase();
  if (k === ' ') { ev.preventDefault(); $('#b-play').click(); } else if (k === 'l') $('#b-look').click(); else if (k === 'd') $('#b-theme').click(); else if (k === 'm') $('#b-sound').click(); else if (k === 't') table(); else if (k === 'w') $('#b-trails').click(); else if (k === '[') $('#deckpin').click();
  else if (k === 'arrowright' || k === 'arrowleft') { yearF = clamp(yearF + (k === 'arrowright' ? 1 : -1), YRS[0], YRS[YRS.length - 1]); }
});
let ht = 0;
function saveHash() { clearTimeout(ht); ht = setTimeout(() => { const h = new URLSearchParams(); if (body.dataset.look !== 'a') h.set('look', 'b'); h.set('x', enc.x.key); h.set('y', enc.y.key); h.set('s', enc.size ? enc.size.key : ''); if (enc.color) h.set('k', enc.color.key); if (!playing) h.set('yr', Math.floor(yearF)); if (pinned.size) h.set('pin', [...pinned].join(',')); if (dark()) h.set('theme', 'dark'); try { history.replaceState(null, '', '#' + h); } catch (e) { } }, 300); }
let theme = H.get('theme'); if (!theme) try { theme = localStorage.getItem('js-r2-theme'); } catch (e) { }
body.dataset.theme = theme === 'dark' ? 'dark' : 'light'; body.dataset.look = H.get('look') === 'b' ? 'b' : 'a'; $('#b-look .lbl').textContent = body.dataset.look === 'a' ? 'Look A · Deck' : 'Look B · Fan';
resize(); addEventListener('resize', resize); for (const a of ['x', 'y']) { const [lo, hi] = targetOf(a); sc[a].lo = lo; sc[a].hi = hi; }
B.renderDeck(); legend(); lineage(); updPlay();
let last = performance.now(), frames = 0;
function frame(now) {
  const dt = Math.min(.05, (now - last) / 1000); last = now; frames++;
  if (playing) { yearF += dt * (yearF < 1950 ? 6 : 2.2); if (yearF >= YRS[YRS.length - 1]) { yearF = YRS[YRS.length - 1]; playing = false; updPlay(); saveHash(); } }
  step(now, dt); render(now); B.animGhost(dt); requestAnimationFrame(frame);
}
window.__world = { enc, set: (k, key) => B.set(k, FI[key], B.sockEls[k]), frames: () => frames, gpu: GP.kind };
requestAnimationFrame(frame);
})();
