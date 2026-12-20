/* V06 Cedar Valley population health, remade: funnel plots (Spiegelhalter) so small groups don't shout, ranked tiles
   with intervals, hypothetical outcome draws, all built from the layer's measure and dimension chips. */
(function(){
'use strict';
const D = window.DATA, R = window.ROWS, ROWS = D.rows, MEAS = Object.fromEntries(D.measures.map(m => [m.id, m]));
const opt = R.options.map(o => ({id: o.option_id, label: o.label, what: o.what_it_changes, default: o.default, credit: o.credit}));
let year = 'all', hover = null, seed = 1;
const kit = VK.init({title: 'Cedar Valley population health · remade', sub: D.sub, fields: R.fields, shelves: R.shelves,
  state: Object.fromEntries(R.shelves.map(s => [s.id, s.default ? [s.default] : []])), options: opt,
  layerNote: 'Measures are the layer\'s rate rows (numerator, denominator, scale) with their expressions; dimensions carry the layer\'s notes. Drop a rate on Measure and a dimension on Compare.',
  foot: D.foot, table: () => { const g = groups(); const m = meas(); return {title: m.label + (year === 'all' ? ', all years' : ', ' + year), cols: ['Panel', 'Group', 'Numerator', 'Denominator', 'Rate', '95% low', '95% high', 'Read'],
    rows: g.flatMap(p => p.items.map(it => [p.key, it.key, Math.round(it.num), Math.round(it.den), +it.rate.toFixed(2), +it.lo95.toFixed(2), +it.hi95.toFixed(2), it.read]))}; }});
const ctx = kit.ctx;
const f = id => (kit.state[id] || [])[0];
const meas = () => MEAS[f('Measure') || 'ed_per_1000'];
const binom = m => m.unit === '%';
// controls: year chips
const ctl = VK.el('div', {class: 'vk-ctl', style: 'position:absolute;right:12px;top:6px;z-index:4;background:var(--s1);padding:4px 8px;border:1px solid var(--line);border-radius:var(--r)'});
['all', 2024, 2025].forEach(y => { const b = VK.el('button', {class: 'vk-btn', 'aria-pressed': String(year === y), onclick: () => { year = y; ctl.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x === b))); VK.blip(600); }}, y === 'all' ? 'Both years' : String(y)); ctl.append(b); });
kit.stage.append(ctl);
function groups(){
  const m = meas(), u = f('Unit') || 'county_label', sp = f('Split');
  const rs = ROWS.filter(r => year === 'all' || r.year === year);
  const panels = {};
  rs.forEach(r => { const pk = sp ? r[sp] : 'All groups', gk = r[u]; const P = panels[pk] = panels[pk] || {}; const g = P[gk] = P[gk] || {num: 0, den: 0}; g.num += r[m.num]; g.den += r[m.den]; });
  return Object.keys(panels).sort().map(pk => { const P = panels[pk]; let N = 0, Dn = 0; Object.values(P).forEach(g => { N += g.num; Dn += g.den; });
    const p = Dn ? N / Dn : 0, sc = +m.scale;
    const items = Object.entries(P).filter(([k, g]) => g.den > 0).map(([k, g]) => { const r = g.den ? g.num / g.den : 0; const se = n => binom(m) ? Math.sqrt(p * (1 - p) / n) : Math.sqrt(p / n);
      const own = binom(m) ? Math.sqrt(Math.max(r * (1 - r), 1e-9) / g.den) : Math.sqrt(Math.max(g.num, 1)) / g.den;
      const out = r > p + 3.09 * se(g.den) ? 'high' : r < p - 3.09 * se(g.den) ? 'low' : r > p + 1.96 * se(g.den) ? 'high95' : r < p - 1.96 * se(g.den) ? 'low95' : 'in';
      return {key: k, num: g.num, den: g.den, rate: r * sc, lo95: (r - 1.96 * own) * sc, hi95: (r + 1.96 * own) * sc, out,
        read: {high: 'above 99.8% limit', low: 'below 99.8% limit', high95: 'above 95% only', low95: 'below 95% only', in: 'within expected'}[out]}; })
      .sort((a, b) => b.rate - a.rate);
    return {key: pk, p: p * sc, praw: p, items, se: n => (binom(m) ? Math.sqrt(p * (1 - p) / n) : Math.sqrt(p / n)) * sc, maxDen: Math.max(...items.map(i => i.den))}; });
}
function statusColor(out){ return out === 'high' || out === 'low' ? VK.css('--c8') : out === 'high95' || out === 'low95' ? VK.css('--c4') : VK.css('--c1'); }
const gauss = r => { let u = 0, v = 0; while (!u) u = r(); while (!v) v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
let hops = 0;
function draw(){
  const W = kit.W, H = kit.H, look = kit.look(); ctx.clearRect(0, 0, W, H);
  const ink = VK.css('--ink'), ink2 = VK.css('--ink2'), line = VK.css('--line'), s2 = VK.css('--s2'), m = meas();
  const G = groups(); const tiles = kit.opts['v06-tiles'];
  const n = G.length, cols = n <= 1 ? 1 : n <= 4 ? 2 : 3, rowsN = Math.ceil(n / cols);
  const areaW = tiles ? W * .64 : W, top = 64, cellW = areaW / cols, cellH = (H - top - 10) / rowsN;
  const rnd = VK.rng(1000 + hops);
  kit._marks = [];
  G.forEach((g, gi) => { const x0 = (gi % cols) * cellW + 52, y0 = top + Math.floor(gi / cols) * cellH + 22, w = cellW - 70, h = cellH - 60;
    const ymax = Math.max(g.p * 1.5, ...g.items.map(i => i.hi95)) * 1.08, ymin = 0, xmax = g.maxDen * 1.08;
    const X = d => x0 + d / xmax * w, Yp = r => y0 + h - (r - ymin) / (ymax - ymin) * h;
    ctx.fillStyle = look === 'b' ? s2 : 'transparent'; if (look === 'b') { ctx.beginPath(); ctx.roundRect(x0 - 46, y0 - 20, w + 60, h + 54, 14); ctx.fill(); }
    ctx.fillStyle = ink; ctx.font = '600 12px system-ui'; ctx.textAlign = 'left'; ctx.fillText(g.key, x0 - 40, y0 - 6);
    // axes
    ctx.strokeStyle = line; ctx.lineWidth = 1; ctx.fillStyle = ink2; ctx.font = '10px system-ui';
    for (let k = 0; k <= 4; k++) { const v = ymax * k / 4, y = Yp(v); ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(x0 + w, y); ctx.stroke(); ctx.textAlign = 'right'; ctx.fillText(VK.fmt(v, m.unit === '$' ? '$' : ''), x0 - 4, y + 3); }
    ctx.textAlign = 'center'; [0, .5, 1].forEach(t => ctx.fillText(VK.fmt(xmax * t / 1.08), X(xmax * t / 1.08), y0 + h + 13));
    ctx.fillText((D.colLabels[m.den] || m.den) + ' (volume)', x0 + w / 2, y0 + h + 26);
    // funnel limits
    if (kit.opts['v06-funnel']) { [[1.96, .9, [4, 3]], [3.09, .7, []]].forEach(([z, a, dash]) => { ctx.strokeStyle = ink2; ctx.globalAlpha = a; ctx.setLineDash(dash); ctx.lineWidth = 1.2;
      [1, -1].forEach(sg => { ctx.beginPath(); for (let k = 1; k <= 80; k++) { const d = xmax * k / 80, y = Yp(Math.max(0, g.p + sg * z * g.se(d))); k === 1 ? ctx.moveTo(X(d), y) : ctx.lineTo(X(d), y); } ctx.stroke(); }); });
      ctx.setLineDash([]); ctx.globalAlpha = 1;
      if (gi === 0) { ctx.fillStyle = ink2; ctx.textAlign = 'right'; ctx.fillText('dashed 95%, solid 99.8% limits', x0 + w, y0 + 10); } }
    ctx.strokeStyle = ink; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(x0, Yp(g.p)); ctx.lineTo(x0 + w, Yp(g.p)); ctx.stroke();
    ctx.fillStyle = ink; ctx.textAlign = 'left'; ctx.fillText('overall ' + VK.fmt(g.p, m.unit === '$' ? '$' : m.unit), x0 + 4, Yp(g.p) - 4);
    // dots
    g.items.forEach(it => { let r = it.rate;
      if (kit.opts['v06-hop'] && !VK.reduced) { const num = Math.max(0, it.num + gauss(rnd) * Math.sqrt(Math.max(it.num, 1))); r = num / it.den * +m.scale; }
      const x = X(it.den), y = Yp(r), rad = 4 + Math.sqrt(it.den / g.maxDen) * 5;
      ctx.fillStyle = statusColor(it.out); ctx.globalAlpha = .9; ctx.beginPath();
      if (look === 'a') ctx.arc(x, y, rad, 0, 7); else { ctx.moveTo(x, y - rad); ctx.lineTo(x + rad, y); ctx.lineTo(x, y + rad); ctx.lineTo(x - rad, y); ctx.closePath(); }
      ctx.fill(); ctx.globalAlpha = 1; ctx.strokeStyle = VK.css('--s1'); ctx.lineWidth = 2; ctx.stroke();
      if (hover && hover.it === it) { ctx.strokeStyle = ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, rad + 3, 0, 7); ctx.stroke(); }
      if (kit.opts['v06-labels'] && (it.out === 'high' || it.out === 'low')) { ctx.fillStyle = ink; ctx.font = '600 11px system-ui'; ctx.textAlign = 'left'; ctx.fillText((it.out === 'high' ? '▲ ' : '▼ ') + it.key, x + rad + 3, y + 4); ctx.font = '10px system-ui'; }
      kit._marks.push({x, y, r: rad + 4, it, g}); }); });
  // tiles: ranked with whiskers
  if (tiles) { const x0 = W * .66, w = W * .32, items = G.flatMap(g => g.items.map(it => ({it, g}))).sort((a, b) => b.it.rate - a.it.rate).slice(0, 40);
    const rh = Math.min(26, (H - top - 30) / items.length), max = Math.max(...items.map(i => i.it.hi95)) * 1.05;
    ctx.fillStyle = ink2; ctx.font = '600 11px system-ui'; ctx.textAlign = 'left'; ctx.fillText('Ranked, with 95% intervals', x0, top - 4);
    items.forEach(({it, g}, k) => { const y = top + 8 + k * rh, bx = x0 + w * .42, bw = w * .55;
      ctx.fillStyle = k % 2 ? s2 : 'transparent'; ctx.fillRect(x0, y - rh / 2, w, rh);
      ctx.fillStyle = ink; ctx.font = '11px system-ui'; ctx.textAlign = 'left'; ctx.fillText((G.length > 1 ? g.key.slice(0, 10) + ' · ' : '') + it.key, x0 + 4, y + 4, w * .4);
      ctx.strokeStyle = ink2; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(bx + bw * Math.max(0, it.lo95) / max, y); ctx.lineTo(bx + bw * it.hi95 / max, y); ctx.stroke();
      ctx.strokeStyle = ink; ctx.lineWidth = 1; ctx.setLineDash([2, 2]); ctx.beginPath(); ctx.moveTo(bx + bw * g.p / max, y - rh / 2 + 2); ctx.lineTo(bx + bw * g.p / max, y + rh / 2 - 2); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = statusColor(it.out); ctx.beginPath(); if (look === 'a') ctx.rect(bx + bw * it.rate / max - 4, y - 4, 8, 8); else ctx.arc(bx + bw * it.rate / max, y, 4.5, 0, 7); ctx.fill();
      kit._marks.push({x: bx + bw * it.rate / max, y, r: 8, it, g}); }); }
}
let last = performance.now(), acc = 0;
function tick(now){ acc += now - last; last = now; if (kit.opts['v06-hop'] && acc > 450) { acc = 0; hops++; } draw(); requestAnimationFrame(tick); }
kit.canvas.addEventListener('pointermove', e => { const r = kit.canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  const h = (kit._marks || []).find(mk => Math.hypot(mk.x - x, mk.y - y) < mk.r); hover = h || null; const m = meas();
  if (!h) return kit.showHover(0, 0, null);
  kit.showHover(x, y, '<b>' + VK.esc(h.it.key) + '</b>' + (h.g.key !== 'All groups' ? ' · ' + VK.esc(h.g.key) : '') + '<br><span class=k>' + VK.esc(m.label) + ':</span> ' + VK.fmt(h.it.rate, m.unit === '$' ? '$' : m.unit) +
    ' (95% ' + VK.fmt(h.it.lo95) + '–' + VK.fmt(h.it.hi95) + ')<br><span class=k>Overall:</span> ' + VK.fmt(h.g.p, m.unit === '$' ? '$' : m.unit) + '<br><span class=k>From:</span> ' + Math.round(h.it.num).toLocaleString() + ' / ' + Math.round(h.it.den).toLocaleString() + ' (' + VK.esc(D.colLabels[m.num] || m.num) + ' / ' + VK.esc(D.colLabels[m.den] || m.den) + ')<br><b>' + (h.it.out === 'in' ? '● ' : h.it.out.startsWith('high') ? '▲ ' : '▼ ') + h.it.read + '</b>'); });
kit.canvas.addEventListener('pointerleave', () => { hover = null; kit.showHover(0, 0, null); });
kit.on(() => kit.setLegend([{key: 'in', label: 'within expected', color: VK.css('--c1')}, {key: '95', label: 'outside 95% only', color: VK.css('--c4')}, {key: '998', label: 'outside 99.8% (labelled ▲ ▼)', color: VK.css('--c8')}], null));
requestAnimationFrame(tick);
})();
