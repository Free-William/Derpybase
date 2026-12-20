/* V03 Gapminder world bubbles, remade: Trendalyzer play + trails, four income levels, guess-first, people as dots. */
(function(){
'use strict';
const D = window.DATA, R = window.ROWS, C = D.countries, Y = D.years;
const opt = R.options.map(o => ({id: o.option_id, label: o.label, what: o.what_it_changes, default: o.default, credit: o.credit}));
let yi = Y.indexOf(2024) >= 0 ? Y.indexOf(1960) : 0, playing = false, sel = new Set(['chn', 'ind', 'usa', 'nga']), hidden = new Set(), guess = null, score = [];
const kit = VK.init({title: 'Health and wealth of nations · remade', sub: C.length + ' countries, ' + Y[0] + '–' + Y[Y.length - 1] + '. Click bubbles to follow them; build the chart from the chips.',
  fields: R.fields.map(f => Object.assign({dataset: 'Gapminder Fast Track'}, f)), shelves: R.shelves, state: Object.fromEntries(R.shelves.map(s => [s.id, s.default ? [s.default] : []])), options: opt,
  layerNote: 'Fields come with their Gapminder source. Drop measures on X, Y and Size; a dimension on Colour.',
  foot: D.licence + ' · ' + D.source + '. ' + D.note + ' Remake by Claude for the blind remakes round.',
  table: () => ({title: 'Year ' + Y[yi], cols: ['Country', 'Region', 'Income per person', 'Life expectancy', 'Population (k)'], rows: C.map(c => [c.name, c.region, c.gdp[yi], c.lex[yi], c.pop[yi]])})});
const ctx = kit.ctx;
const GPU = VK.gpu(kit), BUF = new Float32Array(20000 * 7);
const gpuPeople = () => GPU && kit.opts['v03-gpu'] && kit.opts['v03-people'];
const REG = ['asia', 'africa', 'americas', 'europe'];
const colOf = c => { const f = (kit.state.Colour || [])[0]; if (!f) return VK.series()[0]; const v = c[f];
  const cats = f === 'region' ? REG : ['Low income', 'Lower middle income', 'Upper middle income', 'High income'];
  const i = cats.findIndex(x => x.toLowerCase() === String(v).toLowerCase()); return i === 3 || i < 0 ? VK.css('--ink2') : [VK.series()[0], VK.series()[1], VK.series()[2]][i]; };
const catOf = c => { const f = (kit.state.Colour || [])[0]; return f ? String(c[f]) : 'all'; };
// controls
const ctl = VK.el('div', {class: 'vk-ctl', style: 'position:absolute;right:12px;top:6px;z-index:4;background:var(--s1);padding:4px 8px;border:1px solid var(--line);border-radius:var(--r)'});
const play = VK.el('button', {class: 'vk-btn', 'aria-label': 'Play or pause', onclick: () => { playing = !playing; if (playing && yi >= Y.length - 1) yi = 0; play.textContent = playing ? '❚❚' : '▶'; VK.blip(playing ? 660 : 440); }}, '▶');
const slider = VK.el('input', {type: 'range', min: 0, max: Y.length - 1, value: yi, 'aria-label': 'Year'});
slider.addEventListener('input', () => { yi = +slider.value; playing = false; play.textContent = '▶'; });
const nextGuess = VK.el('button', {class: 'vk-btn', title: 'New guess', style: 'display:none', onclick: () => newGuess()}, 'New guess');
ctl.append(play, slider, nextGuess); kit.stage.append(ctl);
// scales
const M = {l: 64, r: 24, t: 70, b: 54};
const ext = {lex: [10, 90], gdp: [300, 150000], pop: [1, 1500000]};
const field = id => (kit.state[id] || [])[0];
function sx(v){ const f = field('X') || 'gdp', [a, b] = ext[f], lg = kit.opts['v03-log'] && f !== 'lex'; const t = lg ? (Math.log(Math.max(v, a)) - Math.log(a)) / (Math.log(b) - Math.log(a)) : (v - (lg ? a : 0)) / (b - 0); return M.l + Math.max(0, Math.min(1, t)) * (kit.W - M.l - M.r); }
function sy(v){ const f = field('Y') || 'lex', [a, b] = ext[f], lg = f !== 'lex' && kit.opts['v03-log']; const t = lg ? (Math.log(Math.max(v, a)) - Math.log(a)) / (Math.log(b) - Math.log(a)) : (v - (f === 'lex' ? a : 0)) / (b - (f === 'lex' ? a : 0)); return kit.H - M.b - Math.max(0, Math.min(1, t)) * (kit.H - M.t - M.b); }
const inv = (px, py) => { const fx = field('X') || 'gdp', fy = field('Y') || 'lex';
  const tx = (px - M.l) / (kit.W - M.l - M.r), ty = (kit.H - M.b - py) / (kit.H - M.t - M.b);
  const [a, b] = ext[fx], [c, d] = ext[fy];
  return [kit.opts['v03-log'] && fx !== 'lex' ? Math.exp(Math.log(a) + tx * (Math.log(b) - Math.log(a))) : (fx === 'lex' ? a : 0) + tx * (b - (fx === 'lex' ? a : 0)),
          fy !== 'lex' && kit.opts['v03-log'] ? Math.exp(Math.log(c) + ty * (Math.log(d) - Math.log(c))) : (fy === 'lex' ? c : 0) + ty * (d - (fy === 'lex' ? c : 0))]; };
const v = (c, f, i) => c[f || 'gdp'][i];
const rad = (c, i) => { const f = field('Size'); if (!f) return 5; return Math.max(2, Math.sqrt(c[f][i] / (f === 'pop' ? 1400000 : f === 'gdp' ? 150000 : 90)) * 46); };
// smooth year: tween between integer indices
let yf = yi;
// people-as-dots positions (seeded jitter)
const rnd = VK.rng(1900); const jit = C.map(() => Array.from({length: 160}, () => [rnd(), rnd()]));
function newGuess(){ const pool = C.filter(c => c.pop[yi] > 20000); guess = {c: pool[Math.floor(Math.random() * pool.length)], at: null}; kit.toast('Where is ' + guess.c.name + ' in ' + Y[yi] + '? Click your guess.'); VK.blip(520); }
function draw(){
  const W = kit.W, H = kit.H, look = kit.look(); ctx.clearRect(0, 0, W, H);
  const ink = VK.css('--ink'), ink2 = VK.css('--ink2'), line = VK.css('--line'), s2 = VK.css('--s2');
  const fx = field('X') || 'gdp', fy = field('Y') || 'lex', i0 = Math.floor(yf), i1 = Math.min(Y.length - 1, i0 + 1), t = yf - i0;
  const at = (c, f) => c[f][i0] * (1 - t) + c[f][i1] * t;
  // income levels (only when X is income)
  if (kit.opts['v03-levels'] && fx === 'gdp') { const cuts = [ext.gdp[0], 730, 2920, 11680, ext.gdp[1]];
    for (let k = 0; k < 4; k++) { const a = sx(cuts[k]), b = sx(cuts[k + 1]); ctx.fillStyle = k % 2 ? s2 : 'transparent'; ctx.fillRect(a, M.t, b - a, H - M.t - M.b);
      ctx.fillStyle = ink2; ctx.font = '600 11px system-ui'; ctx.textAlign = 'center'; ctx.fillText('Level ' + (k + 1), (a + b) / 2, M.t + 14);
      ctx.font = '10px system-ui'; ctx.fillText(['under $2 a day', '$2–8 a day', '$8–32 a day', 'over $32 a day'][k], (a + b) / 2, M.t + 27); } }
  // axes
  ctx.strokeStyle = line; ctx.fillStyle = ink2; ctx.font = '11px system-ui'; ctx.lineWidth = 1;
  const xt = fx === 'lex' ? [20, 40, 60, 80] : kit.opts['v03-log'] ? (fx === 'pop' ? [1000, 10000, 100000, 1000000] : [500, 1000, 2000, 5000, 10000, 20000, 50000, 100000]) : (fx === 'pop' ? [250000, 500000, 1000000] : [20000, 40000, 60000, 80000, 100000, 120000]);
  xt.forEach(x => { const px = sx(x); ctx.beginPath(); ctx.moveTo(px, M.t); ctx.lineTo(px, H - M.b); ctx.stroke(); ctx.textAlign = 'center'; ctx.fillText(VK.fmt(x, fx === 'gdp' ? '$' : ''), px, H - M.b + 16); });
  const yt = fy === 'lex' ? [20, 30, 40, 50, 60, 70, 80, 90] : [1000, 10000, 100000];
  yt.forEach(y => { const py = sy(y); ctx.beginPath(); ctx.moveTo(M.l, py); ctx.lineTo(W - M.r, py); ctx.stroke(); ctx.textAlign = 'right'; ctx.fillText(VK.fmt(y, fy === 'gdp' ? '$' : ''), M.l - 6, py + 4); });
  const fl = id => kit.field(id).label + ' (' + kit.field(id).unit + ')';
  ctx.fillStyle = ink; ctx.textAlign = 'center'; ctx.fillText(fl(fx) + (kit.opts['v03-log'] && fx !== 'lex' ? ', log scale' : ''), (M.l + W - M.r) / 2, H - 14);
  ctx.save(); ctx.translate(16, (M.t + H - M.b) / 2); ctx.rotate(-Math.PI / 2); ctx.fillText(fl(fy), 0, 0); ctx.restore();
  // big year
  ctx.fillStyle = ink; ctx.globalAlpha = .07; ctx.font = '700 ' + Math.round(Math.min(W, H) / 4) + 'px system-ui'; ctx.textAlign = 'center'; ctx.fillText(Y[Math.round(yf)], (M.l + W) / 2, (H + M.t) / 2 + Math.min(W, H) / 12); ctx.globalAlpha = 1;
  // ghosts of 1900
  if (kit.opts['v03-ghost']) { const gi = Y.indexOf(1900); ctx.globalAlpha = .18; C.forEach(c => { if (hidden.has(catOf(c))) return; ctx.strokeStyle = colOf(c); ctx.beginPath(); ctx.arc(sx(v(c, fx, gi)), sy(v(c, fy, gi)), 3, 0, 7); ctx.stroke(); }); ctx.globalAlpha = 1;
    ctx.fillStyle = ink2; ctx.font = '10px system-ui'; ctx.textAlign = 'left'; ctx.fillText('rings: where each country stood in 1900', M.l + 6, H - M.b - 6); }
  // trails
  if (kit.opts['v03-trails']) sel.forEach(id => { const c = C.find(q => q.id === id); if (!c) return; ctx.strokeStyle = colOf(c); ctx.lineWidth = 1.5; ctx.globalAlpha = .6; ctx.beginPath();
    for (let k = 0; k <= i0; k++) { const x = sx(v(c, fx, k)), y = sy(v(c, fy, k)); k ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.lineTo(sx(at(c, fx)), sy(at(c, fy))); ctx.stroke(); ctx.globalAlpha = 1;
    for (let k = 0; k <= i0; k += Y[k] < 1950 ? 2 : 10) { ctx.fillStyle = colOf(c); ctx.beginPath(); ctx.arc(sx(v(c, fx, k)), sy(v(c, fy, k)), 1.6, 0, 7); ctx.fill(); } });
  // marks
  const order = C.slice().sort((a, b) => at(b, 'pop') - at(a, 'pop'));
  const gp = gpuPeople(); let gn = 0; if (GPU) GPU.hide(!gp);
  order.forEach(c => { if (hidden.has(catOf(c))) return; if (guess && guess.c === c && !guess.at) return;
    const x = sx(at(c, fx)), y = sy(at(c, fy)), col = colOf(c); c._x = x; c._y = y;
    if (gp) { const n = Math.max(1, Math.round(at(c, 'pop') / 1000)), [cr, cg, cb] = VK.rgb(col); c._r = Math.sqrt(n) * 1.25;
      for (let k = 0; k < n && gn < 20000; k++) { const a = k * 2.39996, rr = Math.sqrt(k + .5) * 1.25, o = gn * 7; BUF[o] = x + Math.cos(a) * rr; BUF[o + 1] = y + Math.sin(a) * rr; BUF[o + 2] = 1.6; BUF[o + 3] = cr; BUF[o + 4] = cg; BUF[o + 5] = cb; BUF[o + 6] = .95; gn++; }
      return; }
    if (kit.opts['v03-people']) { const n = Math.max(1, Math.round(at(c, 'pop') / 10000)), spread = Math.sqrt(n) * 2.4; c._r = spread;
      ctx.fillStyle = col; for (let k = 0; k < Math.min(n, 160); k++) { const [a, b] = jit[C.indexOf(c)][k], ang = a * 6.283, rr = Math.sqrt(b) * spread; ctx.beginPath(); ctx.arc(x + Math.cos(ang) * rr, y + Math.sin(ang) * rr, 1.6, 0, 7); ctx.fill(); }
      return; }
    const r = rad(c, Math.round(yf)); c._r = r;
    ctx.fillStyle = col; ctx.globalAlpha = sel.size && !sel.has(c.id) ? .45 : .82; ctx.beginPath();
    if (look === 'a') ctx.arc(x, y, r, 0, 7); else { ctx.moveTo(x, y - r); ctx.quadraticCurveTo(x + r, y - r, x + r, y); ctx.quadraticCurveTo(x + r, y + r, x, y + r); ctx.quadraticCurveTo(x - r, y + r, x - r, y); ctx.quadraticCurveTo(x - r, y - r, x, y - r); }
    ctx.fill(); ctx.globalAlpha = 1; ctx.strokeStyle = VK.css('--s1'); ctx.lineWidth = look === 'a' ? 1 : 2; ctx.stroke(); });
  if (gp) { GPU.draw(BUF, gn, {fade: VK.reduced ? 0 : .6, glow: .25}); ctx.fillStyle = ink2; ctx.font = '11px system-ui'; ctx.textAlign = 'left'; ctx.fillText('each dot = 1 million people, drawn on the video card (' + gn.toLocaleString() + ' dots)', M.l + 6, M.t + 44); }
  else if (kit.opts['v03-people']) { ctx.fillStyle = ink2; ctx.font = '11px system-ui'; ctx.textAlign = 'left'; ctx.fillText('each dot = 10 million people (shown up to 1.6 billion per country)', M.l + 6, M.t + 44); }
  // labels for selected
  ctx.font = '600 12px system-ui'; ctx.textAlign = 'left';
  sel.forEach(id => { const c = C.find(q => q.id === id); if (!c || c._x == null || hidden.has(catOf(c))) return; ctx.fillStyle = ink; ctx.fillText(c.name, c._x + (c._r || 4) + 3, c._y - 2); });
  // guess
  if (guess && guess.at) { const c = guess.c, tx = sx(at(c, fx)), ty = sy(at(c, fy)); ctx.strokeStyle = ink; ctx.setLineDash([3, 3]); ctx.beginPath(); ctx.moveTo(guess.at[0], guess.at[1]); ctx.lineTo(tx, ty); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = ink; ctx.beginPath(); ctx.arc(guess.at[0], guess.at[1], 4, 0, 7); ctx.fill(); ctx.fillText('your guess', guess.at[0] + 6, guess.at[1] + 14); }
  if (guess && !guess.at) { ctx.fillStyle = ink; ctx.font = '600 14px system-ui'; ctx.textAlign = 'center'; ctx.fillText('Where is ' + guess.c.name + ' in ' + Y[yi] + '? Click your guess.', (M.l + W) / 2, M.t + 46); }
  nextGuess.style.display = kit.opts['v03-guess'] ? '' : 'none';
}
let last = performance.now(), acc = 0;
function tick(now){ const dt = Math.min(64, now - last); last = now;
  if (playing) { acc += dt; if (acc > (Y[yi] < 1950 ? 260 : 130)) { acc = 0; yi++; if (yi >= Y.length - 1) { yi = Y.length - 1; playing = false; play.textContent = '▶'; } slider.value = yi; } }
  yf = VK.reduced ? yi : yf + (yi - yf) * Math.min(1, dt / 120); if (Math.abs(yi - yf) < .002) yf = yi;
  draw(); requestAnimationFrame(tick); }
function hit(x, y){ let best = null, bd = 1e9; C.forEach(c => { if (c._x == null || hidden.has(catOf(c))) return; const d = Math.hypot(c._x - x, c._y - y); if (d < Math.max(8, c._r || 0) && d < bd) { bd = d; best = c; } }); return best; }
kit.canvas.addEventListener('pointermove', e => { const r = kit.canvas.getBoundingClientRect(), c = hit(e.clientX - r.left, e.clientY - r.top);
  if (!c || (guess && guess.c === c && !guess.at)) return kit.showHover(0, 0, null);
  kit.showHover(e.clientX - r.left, e.clientY - r.top, '<b>' + VK.esc(c.name) + '</b> · ' + Y[yi] + '<br><span class=k>Region:</span> ' + VK.esc(c.region) + '<br><span class=k>Income:</span> ' + VK.fmt(c.gdp[yi], '$') + ' a year (' + VK.fmt(c.gdp[yi] / 365, '$') + ' a day)<br><span class=k>Life expectancy:</span> ' + c.lex[yi] + ' years<br><span class=k>Population:</span> ' + VK.fmt(c.pop[yi] * 1000) + '<br><i>Click to follow</i>'); });
kit.canvas.addEventListener('pointerleave', () => kit.showHover(0, 0, null));
kit.canvas.addEventListener('click', e => { const r = kit.canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  if (guess && !guess.at) { guess.at = [x, y]; const [gx, gy] = inv(x, y), c = guess.c; const err = Math.abs(gy - c.lex[yi]);
    score.push(err); kit.toast(c.name + ': ' + c.lex[yi] + ' years, income ' + VK.fmt(c.gdp[yi], '$') + '. You were ' + err.toFixed(0) + ' years off.'); VK.blip(err < 5 ? 990 : 330, .15); sel.add(c.id); return; }
  const c = hit(x, y); if (!c) return; sel.has(c.id) ? sel.delete(c.id) : sel.add(c.id); VK.blip(sel.has(c.id) ? 760 : 380); });
kit.on(() => { const f = field('Colour');
  const cats = f === 'region' ? REG : f === 'income' ? ['Low income', 'Lower middle income', 'Upper middle income', 'High income'] : [];
  kit.setLegend(cats.map((k, i) => ({key: k, label: k[0].toUpperCase() + k.slice(1), color: i === 3 ? VK.css('--ink2') : VK.series()[i], off: hidden.has(k), n: C.filter(c => String(c[f]).toLowerCase() === k.toLowerCase()).length})),
    k => { hidden.has(k) ? hidden.delete(k) : hidden.add(k); kit.emit(); });
  if (kit.opts['v03-guess'] && !guess) newGuess(); if (!kit.opts['v03-guess']) guess = null; });
requestAnimationFrame(tick);
})();
