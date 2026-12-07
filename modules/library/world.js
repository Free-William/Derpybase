// Two views of the world collection. window.WORLD is built by world.py from the library's rows; nothing here names an
// indicator: measures, milestones (thresholds), presets, regions and credit all come from the data.
//   CROSSINGS.mount(el, W, opts): when each country crossed a milestone and stayed across, one dot per country in its
//     region's lane, a pile of those not there yet, and the share of the world's people living past the line.
//   BANDS.mount(el, W, opts): how far apart each region's countries are on one measure, year by year: the middle half,
//     the middle 80%, the median, the world median for reference, and any followed country's own line.
// Both take opts.follow (a Set shared with the page), opts.onChange(api), opts.onFollow(id) and return an api.
(function(){
'use strict';
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const calm = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
const FB = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2'];
const slot = i => `var(--s${i + 1},${FB[i % FB.length]})`;
const fmt = v => v == null ? '–' : Math.abs(v) >= 1e9 ? (v / 1e9).toFixed(2) + ' bn' : Math.abs(v) >= 1e6 ? (v / 1e6).toFixed(1) + ' m' : Math.abs(v) >= 1e4 ? Math.round(v / 1e3) + 'k' : Math.abs(v) >= 100 ? Math.round(v).toLocaleString() : Math.abs(v) >= 10 ? v.toFixed(1) : v.toFixed(2);
const fu = (v, m) => v == null ? '–' : m.unit === '$' ? '$' + fmt(v) : fmt(v) + (m.unit ? ' ' + m.unit : '');
const cap = s => String(s || '').replace(/^./, c => c.toUpperCase());
const NOTES = [523.25, 587.33, 659.25, 783.99, 880, 1046.5];      // a major pentatonic: crossings ring as a chord, never a clash

const Sound = {
  on: (() => { try { return localStorage.getItem('world.sound') !== 'off'; } catch (e) { return true; } })(), ctx: null, last: 0,
  play(f, len, vol){ if (!this.on) return; try { this.ctx = this.ctx || new (window.AudioContext || window.webkitAudioContext)(); const o = this.ctx.createOscillator(), g = this.ctx.createGain(), t = this.ctx.currentTime;
    o.type = 'triangle'; o.frequency.value = f; g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol || 0.03, t + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t + (len || 0.12));
    o.connect(g); g.connect(this.ctx.destination); o.start(t); o.stop(t + (len || 0.12) + 0.02); } catch (e) {} },
  pluck(i){ const now = performance.now(); if (now - this.last < 70) return; this.last = now; this.play(NOTES[i % NOTES.length], 0.16, 0.014); },
  toggle(){ this.on = !this.on; try { localStorage.setItem('world.sound', this.on ? 'on' : 'off'); } catch (e) {} return this.on; }
};

// what both views share: measures by id, countries, region colours, a value lookup, and a crossing finder
function base(W){
  const M = Object.fromEntries(W.measures.map(m => [m.id, m]));
  const C = W.countries.map(([id, name, region], i) => ({id, name, region, i}));
  const byId = Object.fromEntries(C.map(c => [c.id, c]));
  const RI = Object.fromEntries(W.regions.map((r, i) => [r, i]));
  const colour = r => slot(RI[r] || 0);
  const val = (mid, c, y) => { const m = M[mid]; if (!m || !c) return null; const k = Math.round(y) - m.from; return k < 0 || k >= m.series[c.i].length ? null : m.series[c.i][k]; };
  // A country "crossed" in the first year from which it stays across the line. A short fall back (at most the milestone's
  // forgive years, then across again: a pandemic year, a bad harvest) is kept as a dip and doesn't move the year; a longer
  // one (a war, an epidemic) does, and is kept as a slip with the year it was first reached. Null held = not across now.
  function crossing(ms, c){
    const m = M[ms.measure], t = +ms.threshold, meets = ms.op === '>=' ? v => v >= t : v => v <= t, s = m.series[c.i], forgive = +ms.forgive || 0;
    let first = null, held = null, slips = 0, last = null, atStart = false, seen = false, downSince = null, lastUp = null; const dips = [];
    for (let k = 0; k < s.length; k++){ const v = s[k]; if (v == null) continue; const y = m.from + k, ok = meets(v);
      if (!seen){ seen = true; atStart = ok; }
      if (ok){
        if (first == null){ first = y; held = y; }
        else if (downSince != null){ if (y - downSince <= forgive) dips.push(downSince); else { slips++; held = y; } }
        downSince = null; lastUp = y;
      } else if (first != null && downSince == null) downSince = y;
      last = {y, v}; }
    if (!seen) return null;
    if (downSince != null) held = null;
    return {first, held, slips, dips, last, atStart: atStart && held === first, gap: last ? Math.abs(last.v - t) : null};
  }
  return {M, C, byId, colour, val, crossing, RI};
}

function tipAt(el, tip, e){ const r = el.getBoundingClientRect(); let x = e.clientX - r.left + 14; if (x + 270 > r.width) x -= 290; let y = e.clientY - r.top + 14; if (y + 120 > r.height) y -= 130; tip.style.transform = `translate(${x}px,${y}px)`; }

// ---------------------------------------------------------------- crossings
function crossings(el, W, opts){
  opts = opts || {};
  const B = base(W), {M, C, byId, colour, crossing} = B;
  const MS = Object.fromEntries((W.milestones || []).map(m => [m.milestone, m]));
  const st = {milestone: (W.milestones[0] || {}).milestone, year: W.today, from: 1800, to: W.today, playing: false, hover: null, raf: 0, lastTick: 0, follow: opts.follow || new Set()};
  const X = {};                                    // per milestone: crossing of every country, cached
  el.classList.add('wx');
  el.innerHTML = '<svg class="wx-svg" role="img" tabindex="0"></svg><div class="wx-tip" hidden></div>';
  const svg = el.querySelector('svg'), tip = el.querySelector('.wx-tip'); let ready = false, pos = {};

  const all = id => X[id] || (X[id] = Object.fromEntries(C.map(c => [c.id, crossing(MS[id], c)])));
  function share(id, y){                          // share of people (in countries with a population that year) living past the line
    const xs = all(id); let num = 0, den = 0;
    C.forEach(c => { const p = B.val('pop', c, y), x = xs[c.id]; if (p == null || !x) return; den += p; if (x.held != null && x.held <= y) num += p; });
    return den ? num / den : null;
  }
  function domain(){
    const xs = all(st.milestone), m = M[MS[st.milestone].measure]; let lo = Infinity;
    Object.values(xs).forEach(x => { if (x && x.held != null && !x.atStart) lo = Math.min(lo, x.held); });
    const from = Math.max(st.from, m.from);
    return [isFinite(lo) ? Math.max(from, Math.floor((lo - 4) / 10) * 10) : from, st.to];
  }

  function draw(){
    const ms = MS[st.milestone]; if (!ms) return;
    const xs = all(st.milestone), Wd = el.clientWidth || 900, H = el.clientHeight || 560;
    const L = 96, R = Math.max(150, Math.min(220, Wd * 0.17)), T = 14, top = Math.round(H * 0.24), gapY = 34, axisB = 28;
    const [x0, x1] = domain(), sx = y => L + (y - x0) / (x1 - x0 || 1) * (Wd - L - R - 16);
    const laneTop = T + top + gapY, lanes = W.regions, lh = (H - laneTop - axisB) / lanes.length;
    const r = Math.max(2.6, Math.min(5, lh / 16)), d = 2 * r + 1.1;
    const y = Math.min(st.year, x1);
    let g = '';
    // share of people: whole curve faint, solid up to the year
    const sy = v => T + top - v * top; let pathAll = '', pathNow = '', area = '';
    for (let k = x0; k <= x1; k++){ const v = share(st.milestone, k); if (v == null) continue; const px = sx(k).toFixed(1), py = sy(v).toFixed(1);
      pathAll += (pathAll ? 'L' : 'M') + px + ',' + py; if (k <= y){ pathNow += (pathNow ? 'L' : 'M') + px + ',' + py; area += (area ? 'L' : `M${px},${sy(0)}L`) + px + ',' + py; } }
    [0, 0.5, 1].forEach(v => { g += `<line class="wx-grid" x1="${L}" x2="${Wd - R - 16}" y1="${sy(v)}" y2="${sy(v)}"/><text class="wx-tick" x="${L - 8}" y="${sy(v) + 4}" text-anchor="end">${v * 100}%</text>`; });
    if (area) g += `<path class="wx-area" d="${area}L${sx(Math.floor(y)).toFixed(1)},${sy(0)}Z"/>`;
    g += `<path class="wx-share-all" d="${pathAll}"/><path class="wx-share" d="${pathNow}"/>`;
    const sNow = share(st.milestone, Math.floor(y));
    g += `<text class="wx-head" x="${L}" y="${T + 2}" dy=".8em">Share of the world's people living past the line</text>`;
    if (sNow != null){ const sxN = sx(Math.floor(y)), right = sxN < Wd - R - 140;
      g += `<circle class="wx-sharedot" cx="${sxN}" cy="${sy(sNow)}" r="4"/><text class="wx-sharelab" x="${sxN + (right ? 8 : -8)}" y="${Math.max(T + 30, sy(sNow) - 6)}" text-anchor="${right ? 'start' : 'end'}">${Math.round(sNow * 100)}% of people</text>`; }
    // year axis and the sweep
    for (let k = Math.ceil(x0 / 10) * 10; k <= x1; k += (x1 - x0 > 120 ? 20 : 10)) g += `<line class="wx-grid" x1="${sx(k)}" x2="${sx(k)}" y1="${laneTop - 6}" y2="${H - axisB}"/><text class="wx-tick" x="${sx(k)}" y="${H - axisB + 16}" text-anchor="middle">${k}</text>`;
    g += `<line class="wx-sweep" x1="${sx(y)}" x2="${sx(y)}" y1="${T + 22}" y2="${H - axisB}"/><text class="wx-year" x="${sx(y) - 6}" y="${laneTop - 12}" text-anchor="end">${Math.floor(y)}</text>`;
    const pileX = Wd - R + 4;
    g += `<text class="wx-head" x="${pileX}" y="${laneTop - 12}">Not there by ${Math.floor(y)}</text><line class="wx-pileline" x1="${pileX - 10}" x2="${pileX - 10}" y1="${laneTop - 6}" y2="${H - axisB}"/>`;
    // lanes: a swarm of crossed countries by year, a pile of the rest nearest-first
    pos = {}; let crossed = 0, counted = 0;
    lanes.forEach((reg, li) => {
      const cy = laneTop + lh * (li + 0.5), band = lh / 2 - r - 1;
      g += `<text class="wx-lane" x="${L - 10}" y="${cy + 4}" text-anchor="end">${esc(cap(reg))}</text>`;
      if (li) g += `<line class="wx-lanesep" x1="${8}" x2="${Wd - 8}" y1="${laneTop + lh * li}" y2="${laneTop + lh * li}"/>`;
      const mine = C.filter(c => c.region === reg && xs[c.id]);
      const done = mine.filter(c => xs[c.id].held != null && xs[c.id].held <= y).sort((a, b) => xs[a.id].held - xs[b.id].held || a.name.localeCompare(b.name));
      const wait = mine.filter(c => !(xs[c.id].held != null && xs[c.id].held <= y));
      const now = c => { const v = B.val(ms.measure, c, Math.floor(y)); return v == null ? Infinity : Math.abs(v - +ms.threshold); };
      wait.sort((a, b) => now(a) - now(b) || a.name.localeCompare(b.name));
      counted += mine.length; crossed += done.length;
      const placed = [];
      done.forEach(c => { const px = sx(Math.max(x0, xs[c.id].held)); let off = 0;
        for (let k = 0; k < 400; k++){ const o = (k % 2 ? 1 : -1) * Math.ceil(k / 2) * d * 0.5; if (Math.abs(o) > band){ off = (k % 2 ? 1 : -1) * band; break; }
          if (!placed.some(p => Math.abs(p.x - px) < d && Math.abs(p.y - o) < d)){ off = o; break; } }
        placed.push({x: px, y: off}); pos[c.id] = {x: px, y: cy + off}; });
      const cols = Math.max(1, Math.floor((R - 14) / d)), rows = Math.ceil(wait.length / cols), top0 = cy - Math.min(band, (rows - 1) * d / 2);
      const dy = rows > 1 ? Math.min(d, 2 * band / (rows - 1)) : d;
      wait.forEach((c, i) => { pos[c.id] = {x: pileX + (i % cols) * d + r, y: top0 + Math.floor(i / cols) * dy, wait: true}; });
      mine.forEach(c => { const p = pos[c.id], f = st.follow.has(c.id), h = st.hover === c.id, x = xs[c.id];
        g += `<circle class="wx-d${p.wait ? ' wait' : ''}${f ? ' follow' : ''}${h ? ' hov' : ''}${x.slips && !p.wait ? ' slipped' : ''}" data-id="${esc(c.id)}" cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${(f || h ? r + 1.5 : r).toFixed(1)}" style="fill:${p.wait ? 'var(--surface,#fff)' : colour(reg)};stroke:${colour(reg)}"/>`; });
    });
    C.filter(c => (st.follow.has(c.id) || st.hover === c.id) && pos[c.id]).forEach(c => { const p = pos[c.id], x = xs[c.id], lab = esc(c.name) + (x.held != null && x.held <= y ? ' ' + x.held : '');
      const right = p.x < Wd - R - 120; g += `<text class="wx-lab" x="${(p.x + (right ? r + 5 : -r - 5)).toFixed(1)}" y="${(p.y - r - 3).toFixed(1)}" text-anchor="${right ? 'start' : 'end'}">${lab}</text>`; });
    g += `<text class="wx-count" x="${Wd - 8}" y="${T + 2}" dy=".8em" text-anchor="end">${crossed} of ${counted} countries</text>`;
    svg.setAttribute('viewBox', `0 0 ${Wd} ${H}`); svg.innerHTML = g; st.crossed = crossed; st.counted = counted; st.share = sNow;
    svg.setAttribute('aria-label', `${ms.title}: by ${Math.floor(y)}, ${crossed} of ${counted} countries had crossed, home to ${sNow == null ? 'an unknown share' : Math.round(sNow * 100) + '%'} of the world's people.`);
    ready && opts.onChange && opts.onChange(api);
  }

  function step(t){
    if (!st.playing) return;
    const [x0, x1] = domain(), dt = st.lastTick ? (t - st.lastTick) / 1000 : 0; st.lastTick = t;
    const before = Math.floor(st.year); st.year = Math.min(x1, st.year + dt * Math.max(6, (x1 - x0) / 9));
    const xs = all(st.milestone);
    for (let k = before + 1; k <= Math.floor(st.year); k++){ const c = C.find(c => xs[c.id] && xs[c.id].held === k); if (c) Sound.pluck(B.RI[c.region] + (k % 3)); }
    draw();
    if (st.year >= x1){ st.playing = false; Sound.play(1046.5, 0.25, 0.02); opts.onPlay && opts.onPlay(false); return; }
    st.raf = requestAnimationFrame(step);
  }
  const api = {
    get state(){ return st; }, sound: Sound, colour, countries: C, milestones: W.milestones,
    milestone(id, from, to){ if (!MS[id]) return false; st.milestone = id; if (from) st.from = +from; if (to) st.to = Math.min(+to, W.today); st.year = st.to; api.play(false); draw(); Sound.play(659.25, 0.1); return true; },
    year(y){ const [x0, x1] = domain(); st.year = Math.max(x0, Math.min(x1, +y)); draw(); },
    domain,
    play(on){
      if (on === undefined) on = !st.playing; const [x0, x1] = domain();
      if (on && st.year >= x1) st.year = x0;
      if (on && calm()){ st.playing = false; st.year = Math.min(x1, (Math.floor(st.year / 10) + 1) * 10); draw(); opts.onPlay && opts.onPlay(false); return; }
      st.playing = on; st.lastTick = 0; cancelAnimationFrame(st.raf); if (on){ Sound.play(523.25, 0.1); st.raf = requestAnimationFrame(step); } opts.onPlay && opts.onPlay(on);
    },
    crossing: (id, mid) => all(mid || st.milestone)[id],
    share: (y, mid) => share(mid || st.milestone, y),
    where: id => pos[id],
    redraw: draw
  };
  svg.addEventListener('pointermove', e => {
    const t = e.target.closest('[data-id]'), id = t && t.dataset.id;
    if (id !== st.hover){ st.hover = id || null; if (!st.playing) draw(); }
    if (id){ const c = byId[id], x = all(st.milestone)[id], ms = MS[st.milestone], m = M[ms.measure], y = Math.floor(st.year);
      const on = x.held != null && x.held <= y;
      tip.hidden = false;
      tip.innerHTML = `<b>${esc(c.name)}</b> <span>${esc(cap(c.region))}</span>` +
        (on ? `<div>Across since <b>${x.held}</b>${x.atStart ? ' (already across when the record starts)' : ''}</div>` : `<div>Not there by ${y}: <b>${esc(fu(B.val(ms.measure, c, y), m))}</b> (the line is ${esc(ms.op)} ${esc(ms.threshold)})</div>`) +
        (x.slips && on ? `<div>First reached it in ${x.first}, fell back for longer ${x.slips === 1 ? 'once' : x.slips + ' times'}</div>` : '') +
        (x.dips.length && on ? `<div>Dipped below briefly in ${x.dips.join(', ')}</div>` : '') +
        (!on && x.held != null ? `<div class="wx-tiphint">crosses in ${x.held}</div>` : '') +
        `<div class="wx-tiphint">${st.follow.has(id) ? 'Press to stop following' : 'Press to follow in both views'}</div>`;
      tipAt(el, tip, e); }
    else tip.hidden = true;
  });
  svg.addEventListener('pointerleave', () => { st.hover = null; tip.hidden = true; if (!st.playing) draw(); });
  svg.addEventListener('click', e => { let t = e.target.closest('[data-id]'); if (!t){ const h = document.elementFromPoint(e.clientX, e.clientY); t = h && h.closest && h.closest('[data-id]'); } if (t && opts.onFollow) opts.onFollow(t.dataset.id); });
  svg.addEventListener('keydown', e => { if (e.key === 'ArrowRight'){ api.year(st.year + 1); e.preventDefault(); } if (e.key === 'ArrowLeft'){ api.year(st.year - 1); e.preventDefault(); } });
  if (window.ResizeObserver) new ResizeObserver(() => draw()).observe(el);
  draw(); ready = true;
  return api;
}

// ---------------------------------------------------------------- bands
function quant(a, q){ const p = (a.length - 1) * q, i = Math.floor(p), f = p - i; return a[i + 1] == null ? a[i] : a[i] + (a[i + 1] - a[i]) * f; }
function bands(el, W, opts){
  opts = opts || {};
  const B = base(W), {M, C, byId, colour} = B;
  const def = W.measures.find(m => m.default === 'y') || W.measures[0];
  const st = {measure: def.id, from: def.from, to: W.today, follow: opts.follow || new Set(), at: null};
  const cache = {};
  el.classList.add('wx');
  el.innerHTML = '<svg class="wx-svg" role="img"></svg><div class="wx-tip" hidden></div>';
  const svg = el.querySelector('svg'), tip = el.querySelector('.wx-tip'); let ready = false, frames = [];

  // spread of one region's countries in one year; region null = every country. Fewer than 3 countries: no band.
  function stats(mid, reg, y){
    const key = mid + '|' + reg; const S = cache[key] || (cache[key] = {}); if (y in S) return S[y];
    const a = []; C.forEach(c => { if (reg && c.region !== reg) return; const v = B.val(mid, c, y); if (v != null && (M[mid].scale !== 'log' || v > 0)) a.push(v); });
    a.sort((p, q) => p - q);
    return S[y] = a.length < 3 ? null : {n: a.length, p10: quant(a, 0.1), p25: quant(a, 0.25), p50: quant(a, 0.5), p75: quant(a, 0.75), p90: quant(a, 0.9)};
  }
  function ticks(lo, hi, log){
    if (log){ const out = []; for (let e = Math.floor(Math.log10(lo)); e <= Math.ceil(Math.log10(hi)); e++) [1, 2, 5].forEach(k => { const v = k * Math.pow(10, e); if (v >= lo && v <= hi) out.push(v); }); return out.length > 6 ? out.filter(v => String(v)[0] === '1') : out; }
    const raw = (hi - lo) / 5, p = Math.pow(10, Math.floor(Math.log10(raw))), stp = [1, 2, 2.5, 5, 10].map(k => k * p).find(k => k >= raw), out = [];
    for (let v = Math.ceil(lo / stp) * stp; v <= hi; v += stp) out.push(+v.toFixed(6)); return out;
  }

  function draw(){
    const m = M[st.measure]; if (!m) return;
    const Wd = el.clientWidth || 900, H = el.clientHeight || 560, regs = W.regions, cols = Wd >= 860 ? regs.length : 2, rowsN = Math.ceil(regs.length / cols);
    const L = 54, gapX = 18, T = 12, head = 26, axisB = 26, gapY = 14;
    const pw = (Wd - L - 10 - gapX * (cols - 1)) / cols, ph = (H - T - gapY * (rowsN - 1)) / rowsN - head - axisB;
    const from = Math.max(st.from, m.from), to = Math.min(st.to, m.to), log = m.scale === 'log';
    let lo = Infinity, hi = -Infinity;
    for (let y = from; y <= to; y++) regs.forEach(r => { const s = stats(st.measure, r, y); if (s){ lo = Math.min(lo, s.p10); hi = Math.max(hi, s.p90); } });
    st.follow.forEach(id => { const c = byId[id]; if (c) for (let y = from; y <= to; y++){ const v = B.val(st.measure, c, y); if (v != null && (!log || v > 0)){ lo = Math.min(lo, v); hi = Math.max(hi, v); } } });
    if (!isFinite(lo)){ lo = 0; hi = 1; }
    if (!log){ lo = Math.min(0, lo); hi *= 1.04; }
    const fy = log ? v => (Math.log10(v) - Math.log10(lo)) / (Math.log10(hi) - Math.log10(lo) || 1) : v => (v - lo) / (hi - lo || 1);
    const yT = ticks(lo, hi, log), span = to - from, xstep = span > 150 ? 50 : span > 60 ? 25 : 10;
    let g = ''; frames = [];
    regs.forEach((reg, i) => {
      const ox = L + (i % cols) * (pw + gapX), oy = T + Math.floor(i / cols) * (ph + head + axisB + gapY) + head;
      const sx = y => ox + (y - from) / (span || 1) * pw, sy = v => oy + ph - fy(log ? Math.max(v, lo) : v) * ph;
      frames.push({reg, ox, oy, from, to, pw, ph});
      g += `<rect class="wx-frame" x="${ox}" y="${oy}" width="${pw}" height="${ph}"/>`;
      g += `<circle cx="${ox + 6}" cy="${oy - 13}" r="5" style="fill:${colour(reg)}"/><text class="wx-lane" x="${ox + 16}" y="${oy - 9}">${esc(cap(reg))}</text>`;
      yT.forEach(v => { g += `<line class="wx-grid" x1="${ox}" x2="${ox + pw}" y1="${sy(v)}" y2="${sy(v)}"/>`; if (i % cols === 0) g += `<text class="wx-tick" x="${ox - 6}" y="${sy(v) + 4}" text-anchor="end">${Math.abs(v) >= 1e4 ? fmt(v) : (+v.toPrecision(3)).toLocaleString()}</text>`; });
      for (let y = Math.ceil(from / xstep) * xstep; y <= to; y += xstep) if (sx(y) > ox + 12 || i % cols === 0) if (sx(y) < ox + pw - 16) g += `<text class="wx-tick" x="${sx(y)}" y="${oy + ph + 15}" text-anchor="middle">${y}</text>`;
      // bands as polygons that break where a year has too few countries
      const run = (a, b, cls) => { let up = [], dn = [], out = ''; const flush = () => { if (up.length > 1) out += `<path class="${cls}" d="M${up.join('L')}L${dn.reverse().join('L')}Z" style="fill:${colour(reg)}"/>`; up = []; dn = []; };
        for (let y = from; y <= to; y++){ const s = stats(st.measure, reg, y); if (!s){ flush(); continue; } up.push(sx(y).toFixed(1) + ',' + sy(s[b]).toFixed(1)); dn.push(sx(y).toFixed(1) + ',' + sy(s[a]).toFixed(1)); } flush(); return out; };
      g += run('p10', 'p90', 'wx-b80') + run('p25', 'p75', 'wx-b50');
      const line = (fn, cls, style) => { let d = '', pen = false; for (let y = from; y <= to; y++){ const v = fn(y); if (v == null || (log && v <= 0)){ pen = false; continue; } d += (pen ? 'L' : 'M') + sx(y).toFixed(1) + ',' + sy(v).toFixed(1); pen = true; } return d ? `<path class="${cls}" d="${d}"${style ? ` style="${style}"` : ''}/>` : ''; };
      g += line(y => { const s = stats(st.measure, null, y); return s && s.p50; }, 'wx-world');
      g += line(y => { const s = stats(st.measure, reg, y); return s && s.p50; }, 'wx-med', `stroke:${colour(reg)}`);
      C.filter(c => c.region === reg && st.follow.has(c.id)).forEach(c => {
        g += line(y => B.val(st.measure, c, y), 'wx-own');
        let ly = to; while (ly > from && B.val(st.measure, c, ly) == null) ly--; const lv = B.val(st.measure, c, ly);
        if (lv != null) g += `<text class="wx-lab" x="${sx(ly) - 4}" y="${sy(lv) - 6}" text-anchor="end">${esc(c.name)}</text>`; });
      if (st.at != null && st.at >= from && st.at <= to){ const s = stats(st.measure, reg, st.at);
        g += `<line class="wx-sweep" x1="${sx(st.at)}" x2="${sx(st.at)}" y1="${oy}" y2="${oy + ph}"/>`;
        if (s) g += `<circle class="wx-meddot" cx="${sx(st.at)}" cy="${sy(s.p50)}" r="3.5" style="fill:${colour(reg)}"/>`; }
    });
    svg.setAttribute('viewBox', `0 0 ${Wd} ${H}`); svg.innerHTML = g;
    const ms = regs.map(r => stats(st.measure, r, to)).filter(Boolean).map(s => s.p50);
    st.gap = ms.length ? [Math.min(...ms), Math.max(...ms)] : null; st.lo = lo; st.hi = hi;
    svg.setAttribute('aria-label', `${m.title} across each region's countries, ${from} to ${to}: bands show the middle half and the middle 80%, the line the median.` + (st.gap ? ` In ${to} region medians run from ${fmt(st.gap[0])} to ${fmt(st.gap[1])}.` : ''));
    ready && opts.onChange && opts.onChange(api);
  }
  const api = {
    get state(){ return st; }, sound: Sound, colour, countries: C,
    measure(id, from, to){ if (!M[id]) return false; st.measure = id; st.from = from ? +from : M[id].from; st.to = to ? Math.min(+to, W.today) : W.today; draw(); Sound.play(587.33, 0.1); return true; },
    stats: (reg, y, mid) => stats(mid || st.measure, reg, y),
    redraw: draw
  };
  svg.addEventListener('pointermove', e => {
    const r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal, px = (e.clientX - r.left) * vb.width / r.width, py = (e.clientY - r.top) * vb.height / r.height;
    const f = frames.find(f => px >= f.ox && px <= f.ox + f.pw && py >= f.oy - 20 && py <= f.oy + f.ph);
    if (!f){ if (st.at != null){ st.at = null; draw(); } tip.hidden = true; return; }
    const y = Math.round(f.from + (px - f.ox) / f.pw * (f.to - f.from)); if (y !== st.at){ st.at = y; draw(); }
    const s = stats(st.measure, f.reg, y), w = stats(st.measure, null, y), m = M[st.measure], F = v => esc(fu(v, m));
    const own = C.filter(c => c.region === f.reg && st.follow.has(c.id)).map(c => `<div>${esc(c.name)}: <b>${F(B.val(st.measure, c, y))}</b></div>`).join('');
    tip.hidden = false;
    tip.innerHTML = `<b>${esc(cap(f.reg))}, ${y}</b>` + (s ? `<div>Median <b>${F(s.p50)}</b> across ${s.n} countries</div><div>Middle half ${fmt(s.p25)}–${fmt(s.p75)}</div><div>Middle 80% ${fmt(s.p10)}–${fmt(s.p90)}</div>` : '<div>Too few countries recorded</div>') +
      (w ? `<div><span>World median</span> ${F(w.p50)}</div>` : '') + own;
    tipAt(el, tip, e);
  });
  svg.addEventListener('pointerleave', () => { st.at = null; tip.hidden = true; draw(); });
  if (window.ResizeObserver) new ResizeObserver(() => draw()).observe(el);
  draw(); ready = true;
  return api;
}

// each followed country's year for every milestone: the card under both views
function card(W, ids){
  const B = base(W);
  return ids.map(id => B.byId[id]).filter(Boolean).map(c => ({id: c.id, name: c.name, region: c.region, cells: (W.milestones || []).map(ms => ({milestone: ms.milestone, title: ms.title, x: B.crossing(ms, c)}))}));
}
window.CROSSINGS = {mount: crossings};
window.BANDS = {mount: bands};
window.WORLDVIEWS = {card, base, Sound};
})();
