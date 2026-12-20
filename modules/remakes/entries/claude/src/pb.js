/* Personal best: the diabetes care cascade. People-dots pour stage to stage (isotype + DotFlow motion), the members
   lost between stages fall into a "to reach" tray, and every group's key step is compared fairly with funnel limits.
   The cascade is built by dropping the semantic layer's count chips onto stage slots. */
(function(){
'use strict';
const D = window.DATA, R = window.ROWS, ROWS = D.rows, MEAS = Object.fromEntries(D.measures.map(m => [m.id, m]));
const opt = R.options.map(o => ({id: o.option_id, label: o.label, what: o.what_it_changes, default: o.default, credit: o.credit}));
let year = 'all', focus = null, pour = 0, hoverRow = null, hops = 0;
const kit = VK.init({title: 'The diabetes care cascade · personal best', sub: D.sub, fields: R.fields, shelves: R.shelves,
  state: Object.fromEntries(R.shelves.map(s => [s.id, s.default ? [s.default] : []])), options: opt,
  layerNote: 'Count rows from the Cedar Valley layer. Drop them on Stage 1 to 4 in the order care happens; a dimension on Compare.',
  foot: D.foot, table: () => { const c = cascade(null), g = byGroup(); return {title: 'Cascade' + (year === 'all' ? ', both years' : ', ' + year),
    cols: ['Group'].concat(c.stages.map(s => s.label)).concat(['Last step rate', 'Read']),
    rows: [['Whole plan'].concat(c.vals.map(Math.round)).concat([+(c.conv * 100).toFixed(1), ''])].concat(g.items.map(it => [it.key].concat(it.vals.map(Math.round)).concat([+(it.conv * 100).toFixed(1), it.read])))}; }});
const ctx = kit.ctx;
const f = id => (kit.state[id] || [])[0];
const stages = () => ['Stage1', 'Stage2', 'Stage3', 'Stage4'].map(f).filter(Boolean).map(id => MEAS[id]);
// controls
const ctl = VK.el('div', {class: 'vk-ctl', style: 'position:absolute;right:12px;top:6px;z-index:4;background:var(--s1);padding:4px 8px;border:1px solid var(--line);border-radius:var(--r)'});
['all', 2024, 2025].forEach(y => { const b = VK.el('button', {class: 'vk-btn', 'aria-pressed': String(year === y), onclick: () => { year = y; pour = 0; ctl.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x === b))); VK.blip(600); }}, y === 'all' ? 'Both years' : String(y)); ctl.append(b); });
kit.stage.append(ctl);
let capped = 0;
function stageVals(rs){ const st = stages(); let prev = null; const out = [];
  st.forEach(m => { let v = 0; rs.forEach(r => { let x = r[m.num]; if (m.kind.startsWith('count_capped')) { const cap = r[m.kind.split(':')[1]]; if (x > cap) { capped++; x = cap; } } v += x; });
    if (prev != null && v > prev) { v = prev; } out.push(v); prev = v; });
  return out; }
function rowsFor(key){ const u = f('Unit') || 'county_label'; return ROWS.filter(r => (year === 'all' || r.year === year) && (key == null || r[u] === key)); }
function cascade(key){ capped = 0; const st = stages(), vals = stageVals(rowsFor(key)); const n = vals.length;
  return {stages: st, vals, conv: n > 1 && vals[n - 2] ? vals[n - 1] / vals[n - 2] : 0, capped}; }
function byGroup(){ const u = f('Unit') || 'county_label'; const keys = [...new Set(ROWS.map(r => r[u]))].sort();
  const all = cascade(null), n = all.vals.length, p = all.conv;
  const items = keys.map(k => { const c = cascade(k), den = n > 1 ? c.vals[n - 2] : 0, num = n > 1 ? c.vals[n - 1] : 0, r = den ? num / den : 0;
    const se = Math.sqrt(Math.max(p * (1 - p), 1e-9) / Math.max(den, 1)), own = Math.sqrt(Math.max(r * (1 - r), 1e-9) / Math.max(den, 1));
    const out = !den ? 'held' : r > p + 3.09 * se ? 'high' : r < p - 3.09 * se ? 'low' : r > p + 1.96 * se ? 'high95' : r < p - 1.96 * se ? 'low95' : 'in';
    return {key: k, vals: c.vals, den, num, conv: r, lo: Math.max(0, r - 1.96 * own), hi: Math.min(1, r + 1.96 * own), out,
      read: {held: 'held: no one at the step before', high: 'better than expected (99.8%)', low: 'worse than expected (99.8%)', high95: 'better (95% only)', low95: 'worse (95% only)', in: 'within expected'}[out]}; })
    .filter(it => it.den > 0 || it.out === 'held').sort((a, b) => a.conv - b.conv);
  return {p, items, n}; }
const gauss = r => { let u = 0, v = 0; while (!u) u = r(); while (!v) v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
function statusColor(out){ return out === 'low' || out === 'high' ? VK.css('--c8') : out === 'low95' || out === 'high95' ? VK.css('--c4') : out === 'held' ? VK.css('--muted') : VK.css('--c1'); }
// dots for the pour
const rnd = VK.rng(42);
let dots = [], sig = '';
function layoutDots(c, x0, y0, w, h){
  const n = c.vals.length; if (!n) { dots = []; return; }
  // stage 1 is usually far bigger: draw it as a scaled bar, pour from stage 2 on in people dots
  const base = n > 1 ? 1 : 0, top = c.vals[base] || 1, per = Math.max(1, Math.ceil(top / 420)); const colW = w / n;
  const cnt = c.vals.map(v => Math.round(v / per));
  const key = cnt.join(',') + '|' + Math.round(w) + 'x' + Math.round(h); if (key === sig) return; sig = key;
  const old = dots; dots = [];
  const side = Math.max(4, Math.min(9, Math.sqrt(colW * h * .5 / Math.max(1, cnt[base])))), cols = Math.max(4, Math.floor(colW * .62 / side));
  for (let i = 0; i < cnt[base]; i++) { let last = base; for (let s = base + 1; s < n; s++) if (i < cnt[s]) last = s;
    const lostAt = last + 1 < n ? last + 1 : -1;
    const slot = s => { const cx = x0 + colW * (s + .5), k = i, row = Math.floor(k / cols), col = k % cols; return [cx - cols * side / 2 + col * side + side / 2, y0 + h - 30 - row * side - side / 2]; };
    const home = slot(last); const tray = lostAt > 0 ? [x0 + colW * (lostAt + .5) - cols * side / 2 + ((i - cnt[lostAt]) % cols) * side + side / 2, y0 + h + 12 + Math.floor((i - cnt[lostAt]) / cols) * side * .7] : null;
    const o = old[i]; dots.push({x: o ? o.x : slot(base)[0], y: o ? o.y : slot(base)[1], path: [base, last], stops: Array.from({length: last - base + 1}, (_, k) => slot(base + k)), tray, lostAt, side, d: rnd() * .25});
  }
  dots.per = per; dots.side = side; dots.cols = cols;
  pour = 0;
}
function draw(){
  const W = kit.W, H = kit.H, look = kit.look(); ctx.clearRect(0, 0, W, H);
  const ink = VK.css('--ink'), ink2 = VK.css('--ink2'), line = VK.css('--line'), s2 = VK.css('--s2'), c1 = VK.css('--c1'), muted = VK.css('--muted');
  const c = cascade(focus), n = c.vals.length, x0 = 16, y0 = 92, w = W * .5 - 30, h = H - y0 - 130;
  ctx.fillStyle = ink; ctx.font = '600 14px system-ui'; ctx.textAlign = 'left';
  ctx.fillText(focus ? 'Cascade: ' + focus : 'Cascade: the whole plan', x0, y0 - 40);
  if (n < 2) { ctx.fillStyle = ink2; ctx.font = '13px system-ui'; ctx.fillText('Drop at least two count chips on the stage slots to build a cascade.', x0, y0); return; }
  layoutDots(c, x0, y0, w, h);
  const colW = w / n;
  c.stages.forEach((st, s) => { const cx = x0 + colW * (s + .5);
    ctx.fillStyle = s % 2 ? s2 : 'transparent'; ctx.fillRect(x0 + colW * s, y0 - 26, colW, h + 26);
    ctx.fillStyle = ink; ctx.font = '600 12px system-ui'; ctx.textAlign = 'center'; ctx.fillText(st.label.replace(/ \(.*\)/, ''), cx, y0 - 12, colW - 6);
    ctx.font = '700 18px system-ui'; ctx.fillText(Math.round(c.vals[s]).toLocaleString(), cx, y0 + 10);
    if (s > 0) { ctx.font = '11px system-ui'; ctx.fillStyle = ink2; ctx.fillText(Math.round(c.vals[s] / c.vals[s - 1] * 100) + '% of the stage before', cx, y0 + 26, colW - 6); } });
  // stage 1 as a ghost column: its height says how many times bigger it is than stage 2
  if (n > 1 && c.vals[1]) { const ratio = c.vals[0] / c.vals[1], gh = h - 70; ctx.fillStyle = VK.css('--s3'); ctx.fillRect(x0 + colW * .3, y0 + 40, colW * .4, gh);
    const sh = gh / ratio; ctx.fillStyle = c1; ctx.fillRect(x0 + colW * .3, y0 + 40 + gh - sh, colW * .4, sh);
    ctx.fillStyle = ink2; ctx.font = '11px system-ui'; ctx.textAlign = 'center'; ctx.fillText('blue = the ' + Math.round(100 / ratio) + '% who go on', x0 + colW * .5, y0 + 34 + gh - sh, colW - 8); }
  const t = VK.reduced ? 2.2 : pour;
  dots.forEach((d, i) => { const k = Math.max(0, Math.min(1, (t - d.d) / .75)), e = VK.ease(k); let tx, ty;
    if (d.stops.length > 1) { const seg = e * (d.stops.length - 1), a = Math.floor(Math.min(seg, d.stops.length - 1.0001)), f2 = seg - a; const A = d.stops[a], B = d.stops[Math.min(a + 1, d.stops.length - 1)]; tx = A[0] + (B[0] - A[0]) * f2; ty = A[1] + (B[1] - A[1]) * f2 - Math.sin(f2 * Math.PI) * 30; }
    else { tx = d.stops[0][0]; ty = d.stops[0][1]; }
    if (kit.opts['pb-gap'] && d.tray && e >= 1) { const k2 = Math.max(0, Math.min(1, (t - 1) * 1.6)); tx += (d.tray[0] - tx) * VK.ease(k2); ty += (d.tray[1] - ty) * VK.ease(k2); d.lost = k2 > .99; }
    d.x = tx; d.y = ty;
    ctx.fillStyle = d.lost ? VK.css('--c2') : c1; const r = d.side * .38;
    if (!kit.opts['pb-people']) return;
    ctx.beginPath(); if (look === 'a') ctx.rect(d.x - r, d.y - r, r * 2, r * 2); else { ctx.arc(d.x, d.y - r * .55, r * .55, 0, 7); ctx.moveTo(d.x - r * .8, d.y + r); ctx.quadraticCurveTo(d.x, d.y - r * .3, d.x + r * .8, d.y + r); } ctx.fill(); });
  if (!kit.opts['pb-people']) c.vals.forEach((v, s) => { const bh = (h - 50) * v / c.vals[0]; ctx.fillStyle = c1; ctx.fillRect(x0 + colW * (s + .2), y0 + h - 30 - bh, colW * .6, bh); });
  // stage 1 note (dots start at stage 2's scale)
  ctx.fillStyle = ink2; ctx.font = '11px system-ui'; ctx.textAlign = 'left';
  ctx.fillText('Each figure = ' + (dots.per || 1) + ' member' + ((dots.per || 1) > 1 ? 's' : '') + '. Figures start at ' + c.stages[1].label.toLowerCase() + ' (' + Math.round(c.vals[0]).toLocaleString() + ' ' + c.stages[0].label.toLowerCase() + ' would not fit).', x0, y0 + h - 8, w);
  if (kit.opts['pb-gap'] && t > 1) { const lost = c.vals[1] - c.vals[n - 1]; ctx.fillStyle = VK.css('--c2'); ctx.font = '600 12px system-ui'; ctx.fillText('▼ ' + Math.round(lost).toLocaleString() + ' members to reach (orange): they fell out between ' + c.stages[1].label.toLowerCase() + ' and ' + c.stages[n - 1].label.toLowerCase(), x0, H - 14, w); }
  if (c.capped) { ctx.fillStyle = ink2; ctx.font = '10px system-ui'; ctx.fillText('Capped at the stage before in ' + c.capped + ' row(s): this cut counts events, not people (held for exact counts).', x0, y0 + h + 4 + (kit.opts['pb-gap'] ? 46 : 0), w); }
  // right: every group's last step, fairly
  const G = byGroup(), rx = W * .53, rw = W * .45, top = 104, rh = Math.min(44, (H - top - 40) / Math.max(1, G.items.length));
  const lastL = c.stages[n - 1].label.replace(/ \(.*\)/, ''), prevL = c.stages[n - 2].label.replace(/ \(.*\)/, '');
  ctx.fillStyle = ink; ctx.font = '600 13px system-ui'; ctx.textAlign = 'left'; ctx.fillText('Last step by ' + (kit.field(f('Unit') || 'county_label') || {label: 'group'}).label.toLowerCase() + ': ' + lastL + ' ÷ ' + prevL, rx, top - 18);
  ctx.font = '11px system-ui'; ctx.fillStyle = ink2; ctx.fillText('dot = rate, bar = 95% interval, dotted = whole plan ' + Math.round(G.p * 100) + '%' + (kit.opts['pb-funnel'] ? ', colour = outside the plan\'s funnel limits for its size' : ''), rx, top - 4, rw);
  const r2 = VK.rng(500 + hops); kit._rows = [];
  G.items.forEach((it, k) => { const y = top + 14 + k * rh, bx = rx + rw * .44, bw = rw * .5;
    ctx.fillStyle = it.key === focus ? VK.css('--s3') : hoverRow === it ? s2 : k % 2 ? s2 : 'transparent'; if (look === 'b') { ctx.beginPath(); ctx.roundRect(rx, y - rh / 2 + 2, rw, rh - 4, 10); ctx.fill(); } else ctx.fillRect(rx, y - rh / 2, rw, rh);
    ctx.fillStyle = ink; ctx.font = (it.key === focus ? '600 ' : '') + '12px system-ui'; ctx.textAlign = 'left'; ctx.fillText(it.key, rx + 6, y + 4, rw * .22);
    // mini cascade
    const mx = rx + rw * .24, mw = rw * .17; it.vals.slice(1).forEach((v, s) => { const bh = (rh - 12) * v / Math.max(1, it.vals[1]); ctx.fillStyle = s === it.vals.length - 2 ? c1 : muted; ctx.fillRect(mx + s * mw / (it.vals.length - 1), y + rh / 2 - 6 - bh, mw / (it.vals.length - 1) - 2, bh); });
    // rate with interval
    let r = it.conv; if (kit.opts['pb-hop'] && !VK.reduced && it.den) r = Math.max(0, Math.min(1, r + gauss(r2) * Math.sqrt(Math.max(r * (1 - r), 1e-9) / it.den)));
    ctx.strokeStyle = ink2; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(bx + bw * it.lo, y); ctx.lineTo(bx + bw * it.hi, y); ctx.stroke();
    ctx.setLineDash([2, 2]); ctx.strokeStyle = ink; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(bx + bw * G.p, y - rh / 2 + 3); ctx.lineTo(bx + bw * G.p, y + rh / 2 - 3); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = kit.opts['pb-funnel'] ? statusColor(it.out) : c1; ctx.beginPath(); ctx.arc(bx + bw * r, y, 5, 0, 7); ctx.fill();
    ctx.fillStyle = ink2; ctx.textAlign = 'right'; ctx.font = '11px system-ui'; ctx.fillText(it.den ? Math.round(it.conv * 100) + '%' : 'held', rx + rw - 4, y + 4);
    if (kit.opts['pb-funnel'] && (it.out === 'low' || it.out === 'high')) { ctx.fillStyle = ink; ctx.textAlign = 'left'; ctx.fillText(it.out === 'low' ? '▼' : '▲', bx + bw * r + 8, y + 4); }
    kit._rows.push({y0: y - rh / 2, y1: y + rh / 2, x0: rx, x1: rx + rw, it}); });
  // axis for rates
  const bx = rx + rw * .44, bw = rw * .5, ya = top + 14 + G.items.length * rh - rh / 2 + 12; ctx.fillStyle = ink2; ctx.textAlign = 'center'; ctx.font = '10px system-ui';
  [0, .25, .5, .75, 1].forEach(v => ctx.fillText(v * 100 + '%', bx + bw * v, ya));
}
let last = performance.now(), acc = 0;
function tick(now){ const dt = Math.min(64, now - last); last = now; pour = Math.min(2.2, pour + dt / 1000 * .45); acc += dt; if (kit.opts['pb-hop'] && acc > 500) { acc = 0; hops++; } draw(); requestAnimationFrame(tick); }
kit.canvas.addEventListener('pointermove', e => { const r = kit.canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  const h = (kit._rows || []).find(q => x >= q.x0 && x <= q.x1 && y >= q.y0 && y <= q.y1); hoverRow = h ? h.it : null; kit.canvas.style.cursor = h ? 'pointer' : '';
  if (!h) return kit.showHover(0, 0, null); const it = h.it, st = stages();
  kit.showHover(x, y, '<b>' + VK.esc(it.key) + '</b><br>' + st.map((m, s) => '<span class=k>' + VK.esc(m.label) + ':</span> ' + Math.round(it.vals[s]).toLocaleString()).join('<br>') +
    '<br><span class=k>Last step:</span> ' + (it.den ? (it.conv * 100).toFixed(1) + '% (95% ' + (it.lo * 100).toFixed(0) + '–' + (it.hi * 100).toFixed(0) + '%)' : 'held') + '<br><b>' + VK.esc(it.read) + '</b><br><i>Click to pour this group</i>'); });
kit.canvas.addEventListener('pointerleave', () => { hoverRow = null; kit.showHover(0, 0, null); });
kit.canvas.addEventListener('click', e => { const r = kit.canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  const h = (kit._rows || []).find(q => x >= q.x0 && x <= q.x1 && y >= q.y0 && y <= q.y1); if (!h) return; focus = focus === h.it.key ? null : h.it.key; sig = ''; VK.blip(focus ? 760 : 420); kit.toast(focus ? 'Pouring ' + focus + ' only' : 'Whole plan'); });
kit.on(() => { sig = ''; kit.setLegend(kit.opts['pb-funnel'] ? [{key: 'in', label: 'within expected', color: VK.css('--c1')}, {key: '95', label: 'outside 95% only', color: VK.css('--c4')}, {key: '998', label: 'outside 99.8% (▲ ▼)', color: VK.css('--c8')}] : [], null); });
requestAnimationFrame(tick);
})();
