// Countries as bubbles over time. window.WORLD is built by world.py from the library's rows; nothing here names an
// indicator: axes, scales, presets, regions and credit all come from the data. BUBBLES.mount(el, W, opts) -> api.
(function(){
'use strict';
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const calm = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
const FB = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2'];
const slot = i => `var(--s${i + 1},${FB[i % FB.length]})`;
const tk = v => Math.abs(v) >= 1e4 ? fmt(v) : (+v.toFixed(3)).toLocaleString();
const fmt = v => v == null ? '–' : Math.abs(v) >= 1e9 ? (v / 1e9).toFixed(2) + ' bn' : Math.abs(v) >= 1e6 ? (v / 1e6).toFixed(1) + ' m' : Math.abs(v) >= 1e4 ? Math.round(v / 1e3) + 'k' : Math.abs(v) >= 100 ? Math.round(v).toLocaleString() : Math.abs(v) >= 10 ? v.toFixed(1) : v.toFixed(2);

const Sound = {
  on: (() => { try { return localStorage.getItem('world.sound') !== 'off'; } catch (e) { return true; } })(), ctx: null,
  play(f, len, vol){ if (!this.on) return; try { this.ctx = this.ctx || new (window.AudioContext || window.webkitAudioContext)(); const o = this.ctx.createOscillator(), g = this.ctx.createGain(), t = this.ctx.currentTime;
    o.type = 'sine'; o.frequency.value = f; g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol || 0.035, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + (len || 0.12));
    o.connect(g); g.connect(this.ctx.destination); o.start(t); o.stop(t + (len || 0.12) + 0.02); } catch (e) {} },
  toggle(){ this.on = !this.on; try { localStorage.setItem('world.sound', this.on ? 'on' : 'off'); } catch (e) {} return this.on; }
};

function mount(el, W, opts){
  opts = opts || {};
  const M = Object.fromEntries(W.measures.map(m => [m.id, m]));
  const C = W.countries.map(([id, name, region], i) => ({id, name, region, i}));
  const byId = Object.fromEntries(C.map(c => [c.id, c]));
  const regionColour = Object.fromEntries(W.regions.map((r, i) => [r, slot(i)]));
  const first = W.presets[0] || {};
  const st = {x: first.x || W.measures.find(m => m.default === 'x').id, y: first.y || W.measures.find(m => m.default === 'y').id, size: first.size || 'pop',
    year: +first.from || 1800, from: +first.from || 1800, to: +first.to || W.today, playing: false, follow: new Set((first.follow || '').split('|').filter(Boolean)),
    hover: null, regions: new Set(W.regions), lastTick: 0, raf: 0, preset: first.preset || ''};
  el.classList.add('wb');
  el.innerHTML = '<svg class="wb-svg" role="img"></svg><div class="wb-tip" hidden></div>';
  const svg = el.querySelector('svg'), tip = el.querySelector('.wb-tip'); let ready = false;

  // value of a measure for a country at a (fractional) year: linear between known years, null outside the series
  function val(mid, c, y){
    const m = M[mid]; if (!m) return null; const s = m.series[c.i]; const t = y - m.from; if (t < 0 || t > m.to - m.from) return null;
    const a = Math.floor(t), b = Math.min(a + 1, s.length - 1), f = t - a, va = s[a], vb = s[b];
    if (va == null) return f > 0.5 ? vb : null; if (vb == null) return va; return va + (vb - va) * f;
  }
  // domains from the whole series in the view's years, so axes don't jump while it plays
  function domain(mid){
    const m = M[mid]; let lo = Infinity, hi = -Infinity; const y0 = Math.max(m.from, st.from) - m.from, y1 = Math.min(m.to, st.to) - m.from;
    m.series.forEach(s => { for (let k = Math.max(0, y0); k <= y1 && k < s.length; k++){ const v = s[k]; if (v != null && (m.scale !== 'log' || v > 0)){ if (v < lo) lo = v; if (v > hi) hi = v; } } });
    if (!isFinite(lo)) { lo = 0; hi = 1; }
    if (m.scale === 'log') return [lo, hi];
    return [Math.min(0, lo), hi * 1.04];
  }
  function scale(mid, r0, r1){
    const m = M[mid], [d0, d1] = domain(mid);
    if (m.scale === 'log'){ const a = Math.log10(d0), b = Math.log10(d1); return Object.assign(v => r0 + (Math.log10(Math.max(v, d0)) - a) / (b - a || 1) * (r1 - r0), {d: [d0, d1], log: true}); }
    return Object.assign(v => r0 + (v - d0) / (d1 - d0 || 1) * (r1 - r0), {d: [d0, d1], log: false});
  }
  function ticks(s){
    const [d0, d1] = s.d;
    if (s.log){ const out = []; for (let e = Math.floor(Math.log10(d0)); e <= Math.ceil(Math.log10(d1)); e++) [1, 2, 5].forEach(k => { const v = k * Math.pow(10, e); if (v >= d0 && v <= d1) out.push(v); }); return out.length > 9 ? out.filter(v => String(v)[0] === '1') : out; }
    const raw = (d1 - d0) / 6, p = Math.pow(10, Math.floor(Math.log10(raw))), step = [1, 2, 2.5, 5, 10].map(k => k * p).find(k => k >= raw);
    const out = []; for (let v = Math.ceil(d0 / step) * step; v <= d1; v += step) out.push(+v.toFixed(6)); return out;
  }

  function draw(){
    const W2 = el.clientWidth || 900, H = el.clientHeight || 560, L = 62, R = 18, T = 18, B = 46;
    const sx = scale(st.x, L, W2 - R), sy = scale(st.y, H - B, T), sz = M[st.size] ? scale(st.size, 0, 1) : null;
    const [z0, z1] = sz ? sz.d : [0, 1], rmax = Math.max(18, Math.min(W2, H) / 14);
    const rad = v => v == null ? 4 : 2.5 + Math.sqrt(Math.max(0, v - Math.min(0, z0)) / (z1 - Math.min(0, z0) || 1)) * rmax;
    const y = st.year, proj = y > W.today;
    let g = '';
    g += `<text class="wb-year" x="${W2 / 2}" y="${H / 2 + 60}" text-anchor="middle">${Math.floor(y)}</text>`;
    if (proj) g += `<text class="wb-proj" x="${W2 / 2}" y="${H / 2 + 96}" text-anchor="middle">projected</text>`;
    ticks(sx).forEach(v => { const x = sx(v); g += `<line class="wb-grid" x1="${x}" x2="${x}" y1="${T}" y2="${H - B}"/><text class="wb-tick" x="${x}" y="${H - B + 16}" text-anchor="middle">${tk(v)}</text>`; });
    ticks(sy).forEach(v => { const yy = sy(v); g += `<line class="wb-grid" x1="${L}" x2="${W2 - R}" y1="${yy}" y2="${yy}"/><text class="wb-tick" x="${L - 6}" y="${yy + 4}" text-anchor="end">${tk(v)}</text>`; });
    g += `<text class="wb-axis" x="${W2 - R}" y="${H - 8}" text-anchor="end">${esc(M[st.x].title)}${M[st.x].scale === 'log' ? ' (log)' : ''} →</text>`;
    g += `<text class="wb-axis" x="${L}" y="${T - 4}" >↑ ${esc(M[st.y].title)}${M[st.y].scale === 'log' ? ' (log)' : ''}</text>`;
    // trails for followed countries: every year so far
    st.follow.forEach(id => { const c = byId[id]; if (!c || !st.regions.has(c.region)) return; let d = '';
      for (let k = st.from; k <= y; k++){ const vx = val(st.x, c, k), vy = val(st.y, c, k); if (vx == null || vy == null || (M[st.x].scale === 'log' && vx <= 0) || (M[st.y].scale === 'log' && vy <= 0)) continue; d += (d ? 'L' : 'M') + sx(vx).toFixed(1) + ',' + sy(vy).toFixed(1); }
      if (d) g += `<path class="wb-trail" d="${d}" style="stroke:${regionColour[c.region]}"/>`; });
    // bubbles, biggest first so small ones stay on top
    const pts = [];
    C.forEach(c => { const vx = val(st.x, c, y), vy = val(st.y, c, y); if (vx == null || vy == null) return; if (M[st.x].scale === 'log' && vx <= 0 || M[st.y].scale === 'log' && vy <= 0) return;
      pts.push({c, x: sx(vx), yy: sy(vy), r: rad(sz ? val(st.size, c, y) : null), vx, vy}); });
    pts.sort((a, b) => b.r - a.r);
    pts.forEach(p => { const on = st.regions.has(p.c.region), f = st.follow.has(p.c.id), h = st.hover === p.c.id;
      g += `<circle class="wb-b${on ? '' : ' off'}${f ? ' follow' : ''}${h ? ' hov' : ''}${proj ? ' proj' : ''}" data-id="${esc(p.c.id)}" cx="${p.x.toFixed(1)}" cy="${p.yy.toFixed(1)}" r="${p.r.toFixed(1)}" style="fill:${regionColour[p.c.region] || 'var(--other,#b9b6ad)'}"/>`; });
    pts.filter(p => (st.follow.has(p.c.id) || st.hover === p.c.id) && st.regions.has(p.c.region)).forEach(p => {
      g += `<text class="wb-lab" x="${(p.x + p.r + 4).toFixed(1)}" y="${(p.yy + 4).toFixed(1)}">${esc(p.c.name)}</text>`; });
    svg.setAttribute('viewBox', `0 0 ${W2} ${H}`); svg.innerHTML = g; st.shown = pts.length;
    svg.setAttribute('aria-label', `${M[st.y].title} against ${M[st.x].title}, bubble size ${M[st.size] ? M[st.size].title : 'none'}, ${Math.floor(y)}: ${pts.length} countries`);
    ready && opts.onDraw && opts.onDraw(api);
  }

  function step(t){
    if (!st.playing) return;
    const dt = st.lastTick ? (t - st.lastTick) / 1000 : 0; st.lastTick = t;
    const before = Math.floor(st.year);
    st.year = Math.min(st.to, st.year + dt * (st.speed || 6));
    if (Math.floor(st.year) !== before && Math.floor(st.year) % 10 === 0) Sound.play(440 + (Math.floor(st.year) % 100) * 2, 0.08, 0.02);
    draw();
    if (st.year >= st.to){ st.playing = false; Sound.play(660, 0.2); opts.onPlay && opts.onPlay(false); return; }
    st.raf = requestAnimationFrame(step);
  }
  const api = {
    get state(){ return st; }, sound: Sound, measures: W.measures, regions: W.regions, colour: r => regionColour[r], countries: C,
    set(k, v){ st[k] = v; if (k === 'x' || k === 'y'){ const a = M[st.x], b = M[st.y]; st.from = Math.max(a.from, b.from, st.from); st.to = Math.min(a.to, b.to); st.year = Math.min(Math.max(st.year, st.from), st.to); } draw(); },
    year(y){ st.year = Math.max(st.from, Math.min(st.to, +y)); draw(); },
    play(on){
      if (on === undefined) on = !st.playing;
      if (on && st.year >= st.to) st.year = st.from;
      if (on && calm()){ st.playing = false; const next = Math.min(st.to, (Math.floor(st.year / 10) + 1) * 10); st.year = next; draw(); opts.onPlay && opts.onPlay(false); return; }
      st.playing = on; st.lastTick = 0; cancelAnimationFrame(st.raf); if (on){ Sound.play(523, 0.12); st.raf = requestAnimationFrame(step); } opts.onPlay && opts.onPlay(on);
    },
    preset(id){
      const p = W.presets.find(x => x.preset === id); if (!p) return false;
      st.preset = id; st.x = p.x; st.y = p.y; st.size = p.size; st.from = +p.from; st.to = Math.min(+p.to, M[p.x].to, M[p.y].to); st.year = st.from; st.follow = new Set(p.follow.split('|').filter(Boolean));
      st.playing = false; cancelAnimationFrame(st.raf); draw(); Sound.play(587, 0.1); return true;
    },
    projections(on){ st.to = on ? Math.min(M[st.x].to, M[st.y].to, M[st.size] ? M[st.size].to : 9999) : Math.min(st.to, W.today); if (st.year > st.to) st.year = st.to; draw(); return st.to; },
    region(r){ if (st.regions.has(r) && st.regions.size > 1) st.regions.delete(r); else st.regions.add(r); draw(); },
    follow(id){ if (!byId[id]) return false; if (st.follow.has(id)) st.follow.delete(id); else st.follow.add(id); draw(); Sound.play(st.follow.has(id) ? 784 : 392, 0.1); return true; },
    find(q){ q = String(q || '').trim().toLowerCase(); const c = C.find(c => c.name.toLowerCase() === q) || C.find(c => c.name.toLowerCase().startsWith(q)) || C.find(c => c.id === q); if (!c) return null; st.follow.add(c.id); st.regions.add(c.region); draw(); return c; },
    value: (mid, id, y) => val(mid, byId[id], y),
    redraw: draw
  };
  svg.addEventListener('pointermove', e => {
    const g = e.target.closest('[data-id]'), id = g && g.dataset.id;
    if (id !== st.hover){ st.hover = id || null; if (!st.playing) draw(); }
    if (id){ const c = byId[id], y = st.year; tip.hidden = false;
      tip.innerHTML = `<b>${esc(c.name)}</b> <span>${esc(c.region)}</span><div>${Math.floor(y)}${y > W.today ? ' · projected' : ''}</div>` + [st.x, st.y, st.size].filter((m, i, a) => M[m] && a.indexOf(m) === i).map(m => `<div>${esc(M[m].title)}: <b>${fmt(val(m, c, y))}</b> ${esc(M[m].unit)}</div>`).join('') + `<div class="wb-tiphint">Press to ${st.follow.has(id) ? 'stop following' : 'follow its trail'}</div>`;
      const r = el.getBoundingClientRect(); let x = e.clientX - r.left + 14; if (x + 260 > r.width) x -= 280; tip.style.transform = `translate(${x}px,${e.clientY - r.top + 14}px)`; }
    else tip.hidden = true;
  });
  svg.addEventListener('pointerleave', () => { st.hover = null; tip.hidden = true; if (!st.playing) draw(); });
  svg.addEventListener('click', e => { let g = e.target.closest('[data-id]'); if (!g){ const t = document.elementFromPoint(e.clientX, e.clientY); g = t && t.closest && t.closest('[data-id]'); } if (g) api.follow(g.dataset.id); });
  if (window.ResizeObserver) new ResizeObserver(() => draw()).observe(el);
  draw(); ready = true;
  return api;
}
window.BUBBLES = {mount, Sound};
})();
