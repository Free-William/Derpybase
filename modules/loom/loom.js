// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Loom: a weaving draft whose cloth is a join. The page holds the rows (window.LOOM_ROWS); every click proposes a
// batch of rows, LoomGate checks the batch with checks.csv, and the cloth is redrawn from warp ⋈ tie-up ⋈ treadling.
// Nothing is kept anywhere else: the draft, the bolt and the counts are all read from the same tables.
// Sound is Studio's own (feel.js, off until the person turns it on); less motion (FEEL.calm) weaves in one step.
'use strict';
(function(){
const $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
const G = window.LoomGate, COLS = window.LOOM_COLS;
const R = JSON.parse(JSON.stringify(window.LOOM_ROWS));
const S = {draft: R.drafts[0].draft, yarn: R.yarns[0].yarn, gate: true, batches: [], shown: Infinity, weaving: false, hover: null, cur: {zone: 'cloth', x: 0, y: 0}, flash: null, n: 0};
const L = window.LOOM = {R, S, stats: {redraws: 0, sounds: 0, anims: 0}};
const say = t => { L.lastSaid = t; if (FEEL.announce) FEEL.announce(t); };
const int = v => parseInt(v, 10);
const D = () => R.drafts.find(d => d.draft === S.draft);
const YARN = id => R.yarns.find(y => y.yarn === id);
const hexOf = id => (YARN(id) || {hex: '#ff00ff'}).hex;
const now = () => { const d = new Date(); return d.toTimeString().slice(0, 8); };

// ------------------------------------------------------------------ rows: propose, check, admit or hold
const keyOf = {warp: ['draft', 'end'], treadling: ['draft', 'pick'], tieup: ['draft', 'shaft', 'treadle']};
const same = (t, a, b) => keyOf[t].every(k => String(a[k]) === String(b[k]));
function apply(T, ops){
  const out = Object.assign({}, T), touched = new Set(ops.map(o => o.table));
  touched.forEach(t => { out[t] = T[t].slice(); });
  for (const o of ops){
    const rows = out[o.table];
    if (o.op === 'add') rows.push(Object.assign({}, o.row));
    else if (o.op === 'remove'){ const i = rows.findIndex(r => COLS[o.table].every(c => String(r[c]) === String(o.row[c]))); if (i >= 0) rows.splice(i, 1); }
    else if (o.op === 'replace'){ const i = rows.findIndex(r => same(o.table, r, o.old)); if (i >= 0) rows[i] = Object.assign({}, o.row); else rows.push(Object.assign({}, o.row)); }
  }
  return out;
}
const holdsOf = T => G.problems(T).filter(p => p.severity === 'hold');
const csvLine = (t, r) => t + ',' + COLS[t].map(c => /[",\n]/.test(String(r[c])) ? '"' + String(r[c]).replace(/"/g, '""') + '"' : r[c]).join(',');
function opLines(ops){ return ops.flatMap(o => o.op === 'add' ? ['+ ' + csvLine(o.table, o.row)] : o.op === 'remove' ? ['− ' + csvLine(o.table, o.row)] : ['− ' + csvLine(o.table, o.old), '+ ' + csvLine(o.table, o.row)]); }

function propose(ops, label, opts){
  ops = ops.filter(Boolean); if (!ops.length) return null;
  const before = new Set(holdsOf(R).map(p => p.text)), next = apply(R, ops), fresh = holdsOf(next).filter(p => !before.has(p.text));
  const b = {id: ++S.n, at: now(), label, ops, status: fresh.length && S.gate ? 'held' : 'admitted', problems: fresh.map(p => p.text), undo: !!(opts && opts.undo)};
  S.batches.push(b);
  if (b.status === 'held'){
    FEEL.play('refuse'); L.stats.sounds++;
    S.flash = {cells: cellsOf(ops), kind: 'held', t: performance.now()};
    showHold(b); say(`Held: ${fresh[0].text}${fresh.length > 1 ? ` (and ${fresh.length - 1} more)` : ''}. The cloth is unchanged.`);
  } else {
    const was = G.weave(R, S.draft);
    COLS.yarns && Object.keys(next).forEach(t => { R[t] = next[t]; });
    hideHold();
    const after = G.weave(R, S.draft), changed = [];
    if (was && after && was.ends === after.ends) for (let i = 0; i < after.cnt.length; i++) if (was.cnt[i] !== after.cnt[i] || was.warpYarn[i % after.ends] !== after.warpYarn[i % after.ends] || was.weftYarn[Math.floor(i / after.ends)] !== after.weftYarn[Math.floor(i / after.ends)]) changed.push(i);
    S.flash = {cells: cellsOf(ops), changed, kind: fresh.length ? 'bad' : 'ok', t: performance.now()};
    if (!(opts && opts.quiet)){ FEEL.play(fresh.length ? 'bonk' : (changed.length > 20 ? 'wave' : 'snap')); L.stats.sounds++; }
    say(fresh.length ? `Gate off, so it went in: ${fresh[0].text}.` : `${label}. ${changed.length} crossing${changed.length === 1 ? '' : 's'} of the cloth changed.`);
  }
  renderAll(); pulse();
  return b;
}
function cellsOf(ops){ return ops.map(o => o.row); }

// ------------------------------------------------------------------ geometry of the draft canvas
const cv = $('#lm-draft'), ctx = cv.getContext('2d'), bolt = $('.lm-bolt'), bctx = bolt.getContext('2d');
let GEO = null;
function geometry(){
  const d = D(), ends = int(d.ends), picks = int(d.picks), sh = int(d.shafts), tr = int(d.treadles);
  const wrap = $('.lm-canvaswrap'), avail = Math.max(260, wrap.clientWidth - 4);
  const gap = 8, c = Math.max(5, Math.min(14, Math.floor((avail - gap * 2 - 2) / (ends + tr + 1))));
  const thY = c + 4, clY = thY + sh * c + gap, rX = ends * c + gap, wsX = rX + tr * c + gap;
  const W = wsX + c + 1, H = clY + picks * c + 1;
  return {d, ends, picks, sh, tr, c, gap, thY, clY, rX, wsX, W, H};
}
// zones: warp strip (y = -1), threading, tie-up, cloth, treadling, weft strip
function hit(px, py){
  const g = GEO, c = g.c; if (!g) return null;
  const col = Math.floor(px / c), inL = px >= 0 && px < g.ends * c, inR = px >= g.rX && px < g.rX + g.tr * c, inW = px >= g.wsX && px < g.wsX + c;
  if (py >= 0 && py < c && inL) return {zone: 'wstrip', x: col, y: 0};
  if (py >= g.thY && py < g.thY + g.sh * c){ const s = g.sh - 1 - Math.floor((py - g.thY) / c);
    if (inL) return {zone: 'thread', x: col, y: s}; if (inR) return {zone: 'tie', x: Math.floor((px - g.rX) / c), y: s}; }
  if (py >= g.clY && py < g.clY + g.picks * c){ const k = Math.floor((py - g.clY) / c);
    if (inL) return {zone: 'cloth', x: col, y: k}; if (inR) return {zone: 'tread', x: Math.floor((px - g.rX) / c), y: k}; if (inW) return {zone: 'pstrip', x: 0, y: k}; }
  return null;
}
function rectOf(h){
  const g = GEO, c = g.c;
  switch (h.zone){
    case 'wstrip': return [h.x * c, 0, c, c];
    case 'thread': return [h.x * c, g.thY + (g.sh - 1 - h.y) * c, c, c];
    case 'tie': return [g.rX + h.x * c, g.thY + (g.sh - 1 - h.y) * c, c, c];
    case 'cloth': return [h.x * c, g.clY + h.y * c, c, c];
    case 'tread': return [g.rX + h.x * c, g.clY + h.y * c, c, c];
    case 'pstrip': return [g.wsX, g.clY + h.y * c, c, c];
  }
  return [0, 0, 0, 0];
}

// ------------------------------------------------------------------ thread sprites: a lit thread, per colour and size
const SPR = new Map();
function shade(hex, f){ const n = parseInt(hex.slice(1), 16), ch = [n >> 16, (n >> 8) & 255, n & 255].map(v => Math.max(0, Math.min(255, Math.round(f > 0 ? v + (255 - v) * f : v * (1 + f))))); return `rgb(${ch.join(',')})`; }
function sprite(hex, up, c){
  const k = hex + up + c; if (SPR.has(k)) return SPR.get(k);
  const s = document.createElement('canvas'); s.width = s.height = Math.max(1, c); const x = s.getContext('2d');
  const inset = Math.max(1, Math.round(c * .12));
  const gr = up ? x.createLinearGradient(inset, 0, c - inset, 0) : x.createLinearGradient(0, inset, 0, c - inset);
  gr.addColorStop(0, shade(hex, -.35)); gr.addColorStop(.45, shade(hex, .22)); gr.addColorStop(1, shade(hex, -.4));
  x.fillStyle = gr;
  if (up) x.fillRect(inset, 0, c - inset * 2, c); else x.fillRect(0, inset, c, c - inset * 2);
  // the thread dips under its neighbours at each end
  const g2 = up ? x.createLinearGradient(0, 0, 0, c) : x.createLinearGradient(0, 0, c, 0);
  g2.addColorStop(0, 'rgba(0,0,0,.28)'); g2.addColorStop(.18, 'rgba(0,0,0,0)'); g2.addColorStop(.82, 'rgba(0,0,0,0)'); g2.addColorStop(1, 'rgba(0,0,0,.28)');
  x.fillStyle = g2; if (up) x.fillRect(inset, 0, c - inset * 2, c); else x.fillRect(0, inset, c, c - inset * 2);
  SPR.set(k, s); return s;
}
function crossing(x2, X, Y, c, n, wy, py){
  const wh = hexOf(wy), ph = hexOf(py);
  if (c < 6){ x2.fillStyle = n ? shade(wh, .05) : shade(ph, -.05); x2.fillRect(X, Y, c, c); x2.fillStyle = 'rgba(0,0,0,.22)'; if (n) x2.fillRect(X + c - 1, Y, 1, c); else x2.fillRect(X, Y + c - 1, c, 1); return; }
  x2.fillStyle = shade(n ? ph : wh, -.55); x2.fillRect(X, Y, c, c);
  if (n){ x2.drawImage(sprite(ph, false, c), X, Y); x2.drawImage(sprite(wh, true, c), X, Y); }
  else { x2.drawImage(sprite(wh, true, c), X, Y); x2.drawImage(sprite(ph, false, c), X, Y); }
}
function snag(x2, X, Y, c, wy, n){
  // the same crossing in the join twice: the warp is pulled up out of the cloth into a loose loop
  x2.save(); const h = c * (1 + Math.min(3, n - 1) * .35), wy2 = hexOf(wy);
  x2.lineCap = 'round'; x2.lineWidth = Math.max(1.5, c * .34);
  x2.strokeStyle = 'rgba(0,0,0,.35)'; x2.beginPath(); x2.moveTo(X + c * .3 + 1, Y + c * .8 + 1); x2.bezierCurveTo(X - c * .2 + 1, Y - h + 1, X + c * 1.2 + 1, Y - h + 1, X + c * .7 + 1, Y + c * .8 + 1); x2.stroke();
  x2.strokeStyle = shade(wy2, .3); x2.beginPath(); x2.moveTo(X + c * .3, Y + c * .8); x2.bezierCurveTo(X - c * .2, Y - h, X + c * 1.2, Y - h, X + c * .7, Y + c * .8); x2.stroke();
  x2.fillStyle = '#d0342c'; x2.beginPath(); x2.arc(X + c / 2, Y + c * .8, Math.max(1.2, c * .14), 0, Math.PI * 2); x2.fill();
  x2.restore();
}
// ------------------------------------------------------------------ draw the draft
function drawDraft(){
  GEO = geometry(); const g = GEO, c = g.c, dpr = window.devicePixelRatio || 1, cloth = G.weave(R, S.draft); L.cloth = cloth; L.stats.redraws++;
  cv.width = Math.round(g.W * dpr); cv.height = Math.round(g.H * dpr); cv.style.width = g.W + 'px'; cv.style.height = g.H + 'px';
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, g.W, g.H);
  const css = getComputedStyle(document.body), ink = css.getPropertyValue('--f-ink').trim() || '#1c1c21', line = css.getPropertyValue('--f-line').trim() || '#e4e2dc', panel = css.getPropertyValue('--f-panel').trim() || '#fff';
  const grid = (x0, y0, w, h) => { ctx.fillStyle = panel; ctx.fillRect(x0, y0, w * c, h * c); ctx.strokeStyle = line; ctx.lineWidth = 1; ctx.beginPath();
    for (let i = 0; i <= w; i++){ ctx.moveTo(x0 + i * c + .5, y0); ctx.lineTo(x0 + i * c + .5, y0 + h * c); }
    for (let j = 0; j <= h; j++){ ctx.moveTo(x0, y0 + j * c + .5); ctx.lineTo(x0 + w * c, y0 + j * c + .5); } ctx.stroke(); };
  // warp yarn strip and weft yarn strip
  cloth.warpYarn.forEach((y, e) => { ctx.fillStyle = y ? hexOf(y) : 'transparent'; ctx.fillRect(e * c, 0, c, c); });
  cloth.weftYarn.forEach((y, k) => { ctx.fillStyle = y ? hexOf(y) : 'transparent'; ctx.fillRect(g.wsX, g.clY + k * c, c, c); });
  // threading
  grid(0, g.thY, g.ends, g.sh); ctx.fillStyle = ink;
  const warpRows = R.warp.filter(r => r.draft === S.draft), tread = R.treadling.filter(r => r.draft === S.draft), ties = R.tieup.filter(r => r.draft === S.draft);
  const dot = (X, Y, n) => { const p = Math.max(1, c * .16); ctx.fillRect(X + p, Y + p, c - p * 2, c - p * 2); if (n > 1){ ctx.save(); ctx.strokeStyle = '#d0342c'; ctx.lineWidth = 2; ctx.strokeRect(X + 1, Y + 1, c - 2, c - 2); ctx.restore(); } };
  const tally = (rows, kf) => { const m = {}; rows.forEach(r => { const k = kf(r); m[k] = (m[k] || 0) + 1; }); return m; };
  const wt = tally(warpRows, r => r.end + '/' + r.shaft); Object.entries(wt).forEach(([k, n]) => { const [e, s] = k.split('/').map(Number); if (e >= 1 && e <= g.ends && s >= 1 && s <= g.sh) dot((e - 1) * c, g.thY + (g.sh - s) * c, n); });
  grid(g.rX, g.thY, g.tr, g.sh); ctx.fillStyle = ink;
  const tt = tally(ties, r => r.shaft + '/' + r.treadle); Object.entries(tt).forEach(([k, n]) => { const [s, t] = k.split('/').map(Number); if (s >= 1 && s <= g.sh && t >= 1 && t <= g.tr) dot(g.rX + (t - 1) * c, g.thY + (g.sh - s) * c, n); });
  grid(g.rX, g.clY, g.tr, g.picks); ctx.fillStyle = ink;
  const pt = tally(tread, r => r.pick + '/' + r.treadle); Object.entries(pt).forEach(([k, n]) => { const [p, t] = k.split('/').map(Number); if (p >= 1 && p <= g.picks && t >= 1 && t <= g.tr) dot(g.rX + (t - 1) * c, g.clY + (p - 1) * c, n); });
  // the cloth, up to the picks woven so far
  const shown = Math.min(g.picks, S.shown);
  ctx.fillStyle = shade(css.getPropertyValue('--f-bg').trim() || '#f6f5f2', -.04); ctx.fillRect(0, g.clY, g.ends * c, g.picks * c);
  for (let k = 0; k < shown; k++) for (let e = 0; e < g.ends; e++) crossing(ctx, e * c, g.clY + k * c, c, cloth.cnt[k * g.ends + e], cloth.warpYarn[e], cloth.weftYarn[k]);
  // unwoven warp: bare threads hanging down from the fell
  for (let e = 0; e < g.ends && shown < g.picks; e++){ ctx.drawImage(sprite(hexOf(cloth.warpYarn[e]), true, c), e * c, g.clY + shown * c, c, (g.picks - shown) * c); }
  for (let k = 0; k < shown; k++) for (let e = 0; e < g.ends; e++){ const n = cloth.cnt[k * g.ends + e]; if (n > 1) snag(ctx, e * c, g.clY + k * c, c, cloth.warpYarn[e], n); }
  // flagged floats: a dotted line along the run
  const fl = G.floats(cloth, cloth.maxFloat); L.floats = fl;
  ctx.save(); ctx.strokeStyle = '#d0342c'; ctx.setLineDash([3, 3]); ctx.lineWidth = 1.5;
  fl.forEach(f => { if (f.thread === 'warp end'){ const y0 = f.from - 1; if (y0 >= shown) return; ctx.strokeRect((f.index - 1) * c + 1, g.clY + y0 * c + 1, c - 2, Math.min(f.run, shown - y0) * c - 2); }
    else if (f.index <= shown) ctx.strokeRect((f.from - 1) * c + 1, g.clY + (f.index - 1) * c + 1, f.run * c - 2, c - 2); });
  ctx.restore();
  // the fell line and the shuttle, while weaving
  if (S.weaving && shown < g.picks){ ctx.fillStyle = 'rgba(255,255,255,.75)'; ctx.fillRect(0, g.clY + shown * c - 1, g.ends * c, 2); }
  if (S.shuttle){ const sx = S.shuttle.x * g.ends * c, sy = g.clY + S.shuttle.k * c + c / 2; ctx.save(); ctx.fillStyle = '#7a4a24'; ctx.strokeStyle = '#3a220f'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.ellipse(sx, sy, c * 2.2, c * .55, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.fillStyle = hexOf(cloth.weftYarn[S.shuttle.k]); ctx.fillRect(sx - c * .8, sy - c * .2, c * 1.6, c * .4); ctx.restore(); }
  // hover: the column, the row and the tie-up cell that decide the crossing
  const h = S.hover || (document.activeElement === cv ? S.cur : null);
  if (h){ const [x, y, w, hh] = rectOf(h); ctx.save(); ctx.strokeStyle = css.getPropertyValue('--f-accent').trim() || '#4b3fd1'; ctx.lineWidth = 2; ctx.strokeRect(x + 1, y + 1, w - 2, hh - 2);
    if (h.zone === 'cloth'){ const s = cloth.shaftOf[h.x], t = cloth.treadleOf[h.y]; ctx.globalAlpha = .18; ctx.fillStyle = ctx.strokeStyle;
      ctx.fillRect(h.x * c, g.thY, c, g.sh * c); ctx.fillRect(g.rX, g.clY + h.y * c, g.tr * c, c); ctx.globalAlpha = 1;
      if (s && t) ctx.strokeRect(g.rX + (t - 1) * c + 1, g.thY + (g.sh - s) * c + 1, c - 2, c - 2); }
    ctx.restore(); }
  // a held batch: its cells in amber for a moment
  if (S.flash && performance.now() - S.flash.t < 1400){ const a = 1 - (performance.now() - S.flash.t) / 1400; ctx.save();
    if (S.flash.kind === 'held'){ ctx.strokeStyle = `rgba(201,138,0,${a})`; ctx.lineWidth = 3; S.flash.cells.forEach(r => { const z = r.end ? {zone: 'thread', x: int(r.end) - 1, y: int(r.shaft) - 1} : r.pick ? {zone: 'tread', x: int(r.treadle) - 1, y: int(r.pick) - 1} : {zone: 'tie', x: int(r.treadle) - 1, y: int(r.shaft) - 1}; const [x, y, w, hh] = rectOf(z); ctx.strokeRect(x - 1, y - 1, w + 2, hh + 2); }); }
    else if (S.flash.changed && !FEEL.calm()){ ctx.fillStyle = `rgba(255,255,255,${a * .55})`; S.flash.changed.forEach(i => { const e = i % g.ends, k = Math.floor(i / g.ends); if (k < shown) ctx.fillRect(e * c, g.clY + k * c, c, c); }); }
    ctx.restore(); }
  // labels
  ctx.fillStyle = css.getPropertyValue('--f-muted').trim() || '#6b6b74'; ctx.font = '10px Inter,system-ui,sans-serif'; ctx.textBaseline = 'top';
}
function drawBolt(){
  const cl = L.cloth || G.weave(R, S.draft), dpr = window.devicePixelRatio || 1, size = Math.round(bolt.clientWidth || 360);
  bolt.width = Math.round(size * dpr); bolt.height = Math.round(size * dpr); bctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const reps = Math.max(1, Math.min(3, Math.floor(size / (cl.ends * 7)))), c = Math.max(2, Math.floor(size / (cl.ends * reps))), off = (size - c * cl.ends * reps) / 2;
  bctx.fillStyle = '#1b1b20'; bctx.fillRect(0, 0, size, size);
  const shown = Math.min(cl.picks, S.shown);
  for (let ry = 0; ry < reps; ry++) for (let k = 0; k < cl.picks; k++){ const Y = off + (ry * cl.picks + k) * c; if (k >= shown) continue;
    for (let rx = 0; rx < reps; rx++) for (let e = 0; e < cl.ends; e++){ const X = off + (rx * cl.ends + e) * c, n = cl.cnt[k * cl.ends + e]; crossing(bctx, X, Y, c, n, cl.warpYarn[e], cl.weftYarn[k]); if (n > 1) snag(bctx, X, Y, c, cl.warpYarn[e], n); } }
  // soft light across the cloth
  const gl = bctx.createLinearGradient(0, 0, size, size); gl.addColorStop(0, 'rgba(255,255,255,.10)'); gl.addColorStop(.5, 'rgba(255,255,255,0)'); gl.addColorStop(1, 'rgba(0,0,0,.18)'); bctx.fillStyle = gl; bctx.fillRect(0, 0, size, size);
}
function renderJoin(){
  const cl = L.cloth, d = D(), nW = R.warp.filter(r => r.draft === d.draft).length, nT = R.tieup.filter(r => r.draft === d.draft).length, nP = R.treadling.filter(r => r.draft === d.draft).length;
  const f = L.floats || [];
  $('.lm-join').innerHTML = `<div class="eq"><span class="t">warp <b>${nW}</b></span>⋈<span class="t">tie-up <b>${nT}</b></span>⋈<span class="t">treadling <b>${nP}</b></span>=<span><b>${cl.joinRows.toLocaleString()}</b> join rows · <b>${cl.lifted.toLocaleString()}</b> of ${(cl.ends * cl.picks).toLocaleString()} crossings with the warp on top</span>
    ${cl.phantom ? `<span class="bad">${cl.phantom} counted twice</span>` : '<span class="good">no crossing counted twice</span>'}${f.length ? ` <span class="bad">${f.length} long float${f.length === 1 ? '' : 's'}</span>` : ''}</div>
    <code>SELECT end, pick, COUNT(*) AS lifts
  FROM warp JOIN tieup USING (draft, shaft)
            JOIN treadling USING (draft, treadle)
 WHERE draft = '${d.draft}' GROUP BY end, pick;</code>`;
}

// ------------------------------------------------------------------ pickers, the break-it buttons, the hold card, the ledger
function swatchCanvas(draft){ const s = document.createElement('canvas'); s.width = s.height = 52; const x = s.getContext('2d'), cl = G.weave(R, draft), c = 3;
  for (let k = 0; k < 18; k++) for (let e = 0; e < 18; e++) crossing(x, e * c, k * c, c, cl.cnt[(k % cl.picks) * cl.ends + (e % cl.ends)], cl.warpYarn[e % cl.ends], cl.weftYarn[k % cl.picks]); s.setAttribute('aria-hidden', 'true'); return s; }
function renderPickers(){
  const dw = $('.lm-drafts'); dw.textContent = '';
  R.drafts.forEach(d => { const b = document.createElement('button'); b.type = 'button'; b.className = 'lm-chip'; b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', d.draft === S.draft); b.dataset.draft = d.draft; b.title = d.about; b.tabIndex = d.draft === S.draft ? 0 : -1;
    b.append(swatchCanvas(d.draft), document.createTextNode(d.name)); dw.append(b); });
  const yw = $('.lm-yarns'); yw.textContent = '';
  R.yarns.forEach(y => { const b = document.createElement('button'); b.type = 'button'; b.className = 'lm-yarn'; b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', y.yarn === S.yarn); b.dataset.yarn = y.yarn; b.tabIndex = y.yarn === S.yarn ? 0 : -1;
    const i = document.createElement('i'); i.style.setProperty('--c', y.hex); b.append(i, document.createTextNode(y.name)); yw.append(b); });
  $('[data-about]').textContent = D().about;
}
const BREAKS = [
  {id: 'dup', label: 'Add a tie-up row twice', ops: () => { const t = R.tieup.find(r => r.draft === S.draft); return [{op: 'add', table: 'tieup', row: Object.assign({}, t)}]; }},
  {id: 'shaft', label: 'Thread an end on a shaft that isn’t there', ops: () => { const w = R.warp.find(r => r.draft === S.draft && r.end === '5') || R.warp.find(r => r.draft === S.draft); return [{op: 'replace', table: 'warp', old: w, row: Object.assign({}, w, {shaft: String(int(D().shafts) + 1)})}]; }},
  {id: 'yarn', label: 'Weave a pick with a yarn nobody has', ops: () => { const p = R.treadling.find(r => r.draft === S.draft && r.pick === '3'); return [{op: 'replace', table: 'treadling', old: p, row: Object.assign({}, p, {yarn: 'teal'})}]; }},
  {id: 'float', label: 'Tie a long float', ops: () => { const sh = int(D().shafts), tr = int(D().treadles), have = new Set(R.tieup.filter(r => r.draft === S.draft && r.shaft === '1').map(r => r.treadle)), ops = [];
    for (let t = 1; t <= Math.min(tr, 8); t++) if (!have.has(String(t))) ops.push({op: 'add', table: 'tieup', row: {draft: S.draft, shaft: '1', treadle: String(t)}}); return sh ? ops : []; }},
];
function renderBreaks(){ const w = $('.lm-breaks'); w.textContent = ''; BREAKS.forEach(b => { const x = document.createElement('button'); x.type = 'button'; x.dataset.break = b.id; x.textContent = b.label; w.append(x); }); }
function showHold(b){ const h = $('.lm-holdcard'); h.hidden = false; h.innerHTML = '';
  const t = document.createElement('h3'); t.textContent = `Held by the gate: ${b.label}`; const ul = document.createElement('ul');
  b.problems.slice(0, 6).forEach(p => { const li = document.createElement('li'); li.textContent = p; ul.append(li); });
  const n = document.createElement('p'); n.style.margin = '6px 0 0'; n.textContent = 'The cloth is unchanged. Turn the gate off to see what these rows would do to it.';
  h.append(t, ul, n); h.classList.remove('lm-shake'); void h.offsetWidth; if (!FEEL.calm()) h.classList.add('lm-shake'); }
function hideHold(){ $('.lm-holdcard').hidden = true; }
function renderOpen(){ const o = $('.lm-open'), open = holdsOf(R); o.hidden = !open.length; if (!open.length) return; o.innerHTML = '';
  const p = document.createElement('b'); p.textContent = `${open.length} check${open.length === 1 ? '' : 's'} broken in the rows right now (the gate was off):`; const ul = document.createElement('ul');
  open.slice(0, 5).forEach(x => { const li = document.createElement('li'); li.textContent = x.text; ul.append(li); }); o.append(p, ul); }
function renderLedger(){ const ol = $('.lm-batches'); ol.textContent = '';
  S.batches.slice().reverse().slice(0, 60).forEach((b, i) => { const li = document.createElement('li'); if (i === 0 && performance.now() - (b.shownAt || (b.shownAt = performance.now())) < 400) li.className = 'new';
    const st = document.createElement('span'); st.className = 'st ' + (b.status === 'held' ? 'held' : 'ok'); st.textContent = b.status;
    li.append(document.createTextNode(`#${b.id} · ${b.at}`), st, document.createTextNode(b.label));
    const code = document.createElement('code'); code.textContent = opLines(b.ops).slice(0, 8).join('\n') + (opLines(b.ops).length > 8 ? `\n… ${opLines(b.ops).length - 8} more` : '') + (b.problems.length ? '\n! ' + b.problems[0] : '');
    li.append(code); ol.append(li); });
  if (!S.batches.length){ const li = document.createElement('li'); li.textContent = 'Nothing yet: the cloth is the rows as shipped.'; ol.append(li); } }
function renderAll(){ drawDraft(); drawBolt(); renderJoin(); renderOpen(); renderLedger(); }
let pulseRaf = 0; function pulse(){ if (FEEL.calm()) return; cancelAnimationFrame(pulseRaf); const t0 = performance.now(); const step = () => { drawDraft(); if (performance.now() - t0 < 1450) pulseRaf = requestAnimationFrame(step); }; pulseRaf = requestAnimationFrame(step); L.stats.anims++; }

// ------------------------------------------------------------------ what a cell is, and what clicking it writes
function describe(h){
  const cl = L.cloth, g = GEO; if (!h || !cl) return '';
  const yn = id => (YARN(id) || {name: id || 'no yarn'}).name;
  switch (h.zone){
    case 'cloth': { const e = h.x + 1, k = h.y + 1, s = cl.shaftOf[h.x], t = cl.treadleOf[h.y], n = cl.cnt[h.y * g.ends + h.x];
      return `End ${e} (shaft ${s}, ${yn(cl.warpYarn[h.x])}) × pick ${k} (treadle ${t}, ${yn(cl.weftYarn[h.y])}): ` + (n > 1 ? `tie-up ${s}·${t} is in the rows ${n} times, so the join counts this crossing ${n} times.` : n ? `tie-up ${s}·${t} is tied, so the warp is on top.` : `tie-up ${s}·${t} is not tied, so the weft is on top.`) + ' Click to flip that tie-up.'; }
    case 'thread': return `Threading: end ${h.x + 1} ${cl.shaftOf[h.x] === h.y + 1 ? 'is' : 'could go'} on shaft ${h.y + 1}.`;
    case 'tie': { const on = R.tieup.some(r => r.draft === S.draft && int(r.shaft) === h.y + 1 && int(r.treadle) === h.x + 1); return `Tie-up: treadle ${h.x + 1} ${on ? 'lifts' : 'does not lift'} shaft ${h.y + 1}.`; }
    case 'tread': return `Treadling: pick ${h.y + 1} ${cl.treadleOf[h.y] === h.x + 1 ? 'presses' : 'could press'} treadle ${h.x + 1}.`;
    case 'wstrip': return `Warp end ${h.x + 1} is ${yn(cl.warpYarn[h.x])}. Click to paint it ${yn(S.yarn)}.`;
    case 'pstrip': return `Pick ${h.y + 1} is ${yn(cl.weftYarn[h.y])}. Click to paint it ${yn(S.yarn)}.`;
  }
  return '';
}
function opFor(h, tieTo){
  const d = S.draft;
  if (h.zone === 'thread'){ const w = R.warp.find(r => r.draft === d && int(r.end) === h.x + 1); if (!w || int(w.shaft) === h.y + 1) return null; return {op: 'replace', table: 'warp', old: w, row: Object.assign({}, w, {shaft: String(h.y + 1)})}; }
  if (h.zone === 'tread'){ const p = R.treadling.find(r => r.draft === d && int(r.pick) === h.y + 1); if (!p || int(p.treadle) === h.x + 1) return null; return {op: 'replace', table: 'treadling', old: p, row: Object.assign({}, p, {treadle: String(h.x + 1)})}; }
  if (h.zone === 'tie' || h.zone === 'cloth'){
    const s = h.zone === 'tie' ? h.y + 1 : L.cloth.shaftOf[h.x], t = h.zone === 'tie' ? h.x + 1 : L.cloth.treadleOf[h.y]; if (!s || !t) return null;
    const row = {draft: d, shaft: String(s), treadle: String(t)}, on = R.tieup.some(r => r.draft === d && r.shaft === row.shaft && r.treadle === row.treadle);
    const want = tieTo == null ? !on : tieTo; if (want === on) return null; return {op: want ? 'add' : 'remove', table: 'tieup', row}; }
  if (h.zone === 'wstrip'){ const w = R.warp.find(r => r.draft === d && int(r.end) === h.x + 1); if (!w || w.yarn === S.yarn) return null; return {op: 'replace', table: 'warp', old: w, row: Object.assign({}, w, {yarn: S.yarn})}; }
  if (h.zone === 'pstrip'){ const p = R.treadling.find(r => r.draft === d && int(r.pick) === h.y + 1); if (!p || p.yarn === S.yarn) return null; return {op: 'replace', table: 'treadling', old: p, row: Object.assign({}, p, {yarn: S.yarn})}; }
  return null;
}
const LABEL = {thread: 'Rethread', tread: 'Retreadle', tie: 'Tie-up', cloth: 'Flip a tie-up from the cloth', wstrip: 'Paint the warp', pstrip: 'Paint the weft'};
function act(h){ const o = opFor(h); if (!o) { FEEL.play('tick'); return null; } return propose([o], LABEL[h.zone] + ': ' + opLines([o]).filter(l => l[0] === '+').map(l => l.slice(2)).join('; ').replace(/^(\w+),/, '$1 ')); }
L.act = act; L.propose = propose; L.hit = hit; L.rectOf = rectOf; L.describe = describe; L.geo = () => GEO;

// ------------------------------------------------------------------ pointer: hover, click, drag-paint
const tip = $('.lm-tip'); let drag = null;
function local(e){ const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }
cv.addEventListener('pointermove', e => { const [x, y] = local(e), h = hit(x, y);
  const was = S.hover; S.hover = h; if (!h){ tip.hidden = true; } else { tip.hidden = false; tip.textContent = describe(h); const wr = $('.lm-canvaswrap').getBoundingClientRect(), cr = cv.getBoundingClientRect();
    tip.style.left = Math.min(wr.width - 310, Math.max(0, cr.left - wr.left + x + 14 + $('.lm-canvaswrap').scrollLeft)) + 'px'; tip.style.top = (cr.top - wr.top + y + 16) + 'px'; }
  if (drag && h && h.zone === drag.zone && !drag.seen.has(h.x + ',' + h.y)){ drag.seen.add(h.x + ',' + h.y); const o = opFor(h, drag.tieTo); if (o){ drag.ops.push(o); R_preview(o); } }
  if (!was || !h || was.zone !== h.zone || was.x !== h.x || was.y !== h.y) drawDraft(); });
cv.addEventListener('pointerleave', () => { S.hover = null; tip.hidden = true; drawDraft(); });
function R_preview(o){ FEEL.play('tick'); }
cv.addEventListener('pointerdown', e => { const [x, y] = local(e), h = hit(x, y); if (!h) return; cv.setPointerCapture && cv.setPointerCapture(e.pointerId); S.cur = h;
  const first = opFor(h); if (!first) { FEEL.play('tick'); return; }
  drag = {zone: h.zone, ops: [first], seen: new Set([h.x + ',' + h.y]), tieTo: first.table === 'tieup' ? first.op === 'add' : null};
  if (h.zone === 'cloth') { propose([first], LABEL.cloth + ': ' + (first.op === 'add' ? 'tie ' : 'untie ') + first.row.shaft + '·' + first.row.treadle); drag = null; } });
window.addEventListener('pointerup', () => { if (!drag) return; const d = drag; drag = null; const n = d.ops.length;
  propose(d.ops, n === 1 ? LABEL[d.zone] + ': ' + opLines(d.ops).filter(l => l[0] === '+' ).map(l => l.slice(2)).join('; ') || LABEL[d.zone] : `${LABEL[d.zone]}: ${n} rows in one stroke`); });

// ------------------------------------------------------------------ keyboard: arrows move across all six zones, Space acts
cv.addEventListener('keydown', e => {
  const g = GEO, c = S.cur, dims = {wstrip: [g.ends, 1], thread: [g.ends, g.sh], tie: [g.tr, g.sh], cloth: [g.ends, g.picks], tread: [g.tr, g.picks], pstrip: [1, g.picks]};
  if (['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)){ e.preventDefault();
    let {zone, x, y} = c; const [w, h] = dims[zone];
    // shafts count up the screen, picks count down it
    const up = e.key === 'ArrowUp', down = e.key === 'ArrowDown';
    if (e.key === 'ArrowLeft'){ if (x > 0) x--; else if (zone === 'tie'){ zone = 'thread'; x = g.ends - 1; } else if (zone === 'tread'){ zone = 'cloth'; x = g.ends - 1; } else if (zone === 'pstrip'){ zone = 'tread'; x = g.tr - 1; } }
    if (e.key === 'ArrowRight'){ if (x < w - 1) x++; else if (zone === 'thread'){ zone = 'tie'; x = 0; } else if (zone === 'cloth'){ zone = 'tread'; x = 0; } else if (zone === 'tread'){ zone = 'pstrip'; x = 0; } }
    if (zone === 'thread' || zone === 'tie'){ if (up){ if (y < h - 1) y++; else if (zone === 'thread'){ zone = 'wstrip'; y = 0; } } if (down){ if (y > 0) y--; else { zone = zone === 'thread' ? 'cloth' : 'tread'; y = 0; } } }
    else if (zone === 'wstrip'){ if (down){ zone = 'thread'; y = g.sh - 1; } }
    else { if (down && y < h - 1) y++; if (up){ if (y > 0) y--; else if (zone !== 'pstrip'){ zone = zone === 'cloth' ? 'thread' : 'tie'; y = g.sh - 1; } } }
    const [W2, H2] = dims[zone]; S.cur = {zone, x: Math.max(0, Math.min(W2 - 1, x)), y: Math.max(0, Math.min(H2 - 1, y))}; FEEL.play('tick'); $('#lm-cellsay').textContent = describe(S.cur); drawDraft(); return; }
  if (e.key === ' ' || e.key === 'Enter'){ e.preventDefault(); act(S.cur); $('#lm-cellsay').textContent = describe(S.cur); }
});
cv.addEventListener('focus', () => { $('#lm-cellsay').textContent = describe(S.cur); drawDraft(); });
cv.addEventListener('blur', () => drawDraft());

// ------------------------------------------------------------------ weaving: pick by pick, with the shuttle
let wT = 0;
function weave(on){
  clearTimeout(wT); cancelAnimationFrame(wT);
  if (!on){ S.weaving = false; S.shuttle = null; S.shown = Infinity; $('[data-act=weave]').setAttribute('aria-pressed', 'false'); $('[data-act=weave]').textContent = '▶ Weave'; renderAll(); return; }
  const picks = int(D().picks);
  if (FEEL.calm()){ S.shown = picks; say(`Woven: ${picks} picks.`); renderAll(); return; }
  S.weaving = true; S.shown = 0; $('[data-act=weave]').setAttribute('aria-pressed', 'true'); $('[data-act=weave]').textContent = '■ Stop';
  let k = 0, t0 = performance.now();
  const per = () => 1000 / +$('[data-speed]').value;
  const frame = () => { const t = performance.now(), f = (t - t0) / per();
    if (f >= 1){ k++; S.shown = k; t0 = t; if (FEEL.sound){ FEEL.note('swish', {i: k % 2 ? 2 : 4}, .5); if (k % 4 === 0) FEEL.note('clack', {}, .35); L.stats.sounds++; } }
    if (k >= picks){ S.shuttle = null; weave(false); FEEL.play('done'); say(`Woven: ${picks} picks.`); return; }
    S.shuttle = {k, x: k % 2 ? 1 - Math.min(1, f) : Math.min(1, f)}; drawDraft(); if (f >= 1 || k % 2 === 0) drawBolt(); wT = requestAnimationFrame(frame); };
  FEEL.play('start'); wT = requestAnimationFrame(frame);
}
L.weave = weave;

// ------------------------------------------------------------------ the rest of the controls
document.addEventListener('click', e => {
  const t = e.target.closest('button,[data-gate]'); if (!t) return;
  if (t.dataset.draft){ if (t.dataset.draft === S.draft) return; S.draft = t.dataset.draft; S.cur = {zone: 'cloth', x: 0, y: 0}; FEEL.play('tab'); renderPickers(); $(`[data-draft="${S.draft}"]`).focus(); weave(true); if (FEEL.calm()) renderAll(); say(`${D().name}: ${D().about}.`); return; }
  if (t.dataset.yarn){ S.yarn = t.dataset.yarn; FEEL.play('tap'); renderPickers(); $(`[data-yarn="${S.yarn}"]`).focus(); say(`Painting with ${YARN(S.yarn).name}. Click a coloured strip beside the draft.`); return; }
  if (t.dataset.break){ const b = BREAKS.find(x => x.id === t.dataset.break); propose(b.ops(), b.label); return; }
  const a = t.dataset.act;
  if (a === 'weave') weave(!S.weaving);
  if (a === 'undo') undo();
  if (a === 'download') download();
});
document.addEventListener('change', e => { if (e.target.matches('[data-gate]')){ S.gate = e.target.checked; FEEL.play('toggle', {on: S.gate}); $('.lm-gate b').textContent = S.gate ? 'Gate on' : 'Gate off';
  say(S.gate ? 'Gate on: a change that breaks a check is held.' : 'Gate off: every change goes straight into the cloth, broken or not.'); renderAll(); } });
$('[data-speed]').addEventListener('input', e => { $('[data-speedout]').textContent = e.target.value + '/s'; FEEL.play('tick'); });
// arrow keys inside the two radio groups
document.addEventListener('keydown', e => { const g = e.target.closest && e.target.closest('[role=radiogroup]'); if (g && ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)){ e.preventDefault(); const bs = $$('[role=radio]', g), i = bs.indexOf(e.target), n = bs[(i + (e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : -1) + bs.length) % bs.length]; n.click(); }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !e.shiftKey){ e.preventDefault(); undo(); } });
function undo(){ const b = S.batches.slice().reverse().find(x => x.status === 'admitted' && !x.undone); if (!b){ FEEL.play('bonk'); say('Nothing to undo.'); return; }
  const inv = b.ops.slice().reverse().map(o => o.op === 'add' ? {op: 'remove', table: o.table, row: o.row} : o.op === 'remove' ? {op: 'add', table: o.table, row: o.row} : {op: 'replace', table: o.table, old: o.row, row: o.old});
  const gate = S.gate; S.gate = false; const u = propose(inv, `Undo #${b.id} (the opposite rows)`, {undo: true, quiet: true}); S.gate = gate; b.undone = true; if (u) u.undone = true; FEEL.play('unsnap'); }
function download(){
  const lines = [];
  Object.keys(COLS).forEach(t => { lines.push('# ' + t, COLS[t].join(',')); R[t].forEach(r => lines.push(csvLine(t, r).slice(t.length + 1))); lines.push(''); });
  const blob = new Blob([lines.join('\n')], {type: 'text/csv'}), a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'loom-rows.csv'; document.body.append(a); a.click(); a.remove(); FEEL.play('done'); say('Downloaded every table as CSV rows.'); L.lastDownload = lines.join('\n');
}
window.addEventListener('resize', () => { clearTimeout(L.rz); L.rz = setTimeout(renderAll, 120); });

renderPickers(); renderBreaks(); renderAll();
// first open: the loom weaves the first draft once (unless less motion is on)
if (!FEEL.calm()) setTimeout(() => weave(true), 350);
})();
