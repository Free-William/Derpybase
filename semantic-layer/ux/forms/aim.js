// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Aim (family "aim"): Studio learns where you head and meets you there.
//   off    nothing is learned or changed (as Studio ships);
//   grow   each time you reach for a control, where you started and which way you first moved are counted with what
//          you finally pressed. Next time you start from there in that direction, the one or two things you usually
//          press grow a bigger hot area and a soft ring before you arrive. Nothing moves; only the target gets easier;
//   lead   grow, and once you have reached a long way for the same tool from the same part of the page several times,
//          a copy of it is proposed for the adaptive strip near the chart, through the same gates every proposal
//          passes (ADAPT.propose: room, steady, reason, one undo). Its home never moves;
//   joker  lead, and now and then one tool you have never tried is offered on the strip with a joker mark and the
//          reason it might help. One press on its × sends it away, and it is never offered again.
// The counts stay on this device (localStorage derpy-aim). The numbers that tune it are rows (forms/tokens.csv).
// Research it leans on: expanding targets (McGuffin and Balakrishnan 2002) and endpoint prediction from the first
// part of a movement (Lank, Cheng and Ruiz 2007); a prediction only ever enlarges a target, it never moves one.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const KEY = 'derpy-aim', CELL = 200, SECT = 8;
const TARGETS = 'button, select, [role=tab], .chip[data-id], [data-v], #tree .obj[data-id], summary';
const num = (n, d) => { const v = parseFloat(F.token('aim', n, d)); return isFinite(v) ? v : d; };
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
const cue = n => { try { window.FEEL && FEEL.play && FEEL.play(n); } catch (e) {} };
let mem = (() => { try { return Object.assign({paths: {}, far: {}, picks: 0, jokers: {}}, JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) { return {paths: {}, far: {}, picks: 0, jokers: {}}; } })();
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(mem)); } catch (e) {} };
const on = () => F.get('aim') !== 'off';
// a control's key: the same control gets the same key across redraws
function keyOf(el){
  if (!el || !el.closest) return '';
  const t = el.closest(TARGETS); if (!t || t.closest('.fm-lean, #fmpanel, .fm-aimx')) return '';
  const d = t.dataset;
  if (d.adtool) return 'tool:' + d.adtool;
  if (window.ADAPT) for (const [id, row] of Object.entries(ADAPT.TOOLS)) { try { if (row.selector && t.matches(row.selector)) return 'tool:' + id; } catch (e) {} }
  if (t.id) return '#' + t.id;
  if (d.v) return 'v:' + d.v;
  if (d.id) return (t.closest('#tree') ? 'field:' : 'piece:') + d.id;
  const txt = (t.getAttribute('aria-label') || t.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 32);
  return txt ? 'text:' + txt : '';
}
const cellOf = (x, y) => Math.floor(x / CELL) + ',' + Math.floor(y / CELL);
const sectOf = (dx, dy) => Math.round(((Math.atan2(dy, dx) + Math.PI * 2) % (Math.PI * 2)) / (Math.PI * 2 / SECT)) % SECT;

// ------------------------------------------------------------ one reach: rest, first movement, the press at its end
let g = null, still = 0, last = {x: 0, y: 0, t: 0}, hot = [];
function cool(){ hot.forEach(e => { e.classList.remove('fm-aimhot'); e.style.removeProperty('--fm-aim-pad'); }); hot = []; }
function predict(){
  if (!g || g.dir == null) return [];
  const here = mem.paths[g.cell + '|' + g.dir] || {}, any = mem.paths['*|' + g.dir] || {};
  const score = {}; for (const [k, n] of Object.entries(here)) score[k] = (score[k] || 0) + n; for (const [k, n] of Object.entries(any)) score[k] = (score[k] || 0) + n * .35;
  return Object.entries(score).filter(([, s]) => s >= num('min', 2)).sort((a, b) => b[1] - a[1]).slice(0, num('top', 2)).map(([k]) => k);
}
function heat(){
  cool(); if (!g || F.get('aim') === 'off') return;
  const want = predict(); if (!want.length) return;
  const all = document.querySelectorAll(TARGETS), ang = Math.atan2(g.dy, g.dx), cone = num('cone', 40) * Math.PI / 180;
  for (const el of all){
    if (!el.offsetParent && el.tagName !== 'SUMMARY') continue;
    const k = keyOf(el); if (!want.includes(k)) continue;
    const r = el.getBoundingClientRect(); if (!r.width) continue;
    // only a target that lies ahead of the movement grows
    const a = Math.atan2(r.top + r.height / 2 - g.y, r.left + r.width / 2 - g.x), off = Math.abs(((a - ang + Math.PI * 3) % (Math.PI * 2)) - Math.PI);
    if (off > cone) continue;
    el.classList.add('fm-aimhot'); el.style.setProperty('--fm-aim-pad', F.token('aim', 'pad', '14px')); hot.push(el);
  }
  if (hot.length) cue('tick');
}
document.addEventListener('pointermove', e => {
  if (e.pointerType === 'touch' || !on()) return;
  const now = performance.now();
  if (now - last.t > num('rest', 260) || !g){ g = {x: e.clientX, y: e.clientY, t: now, cell: cellOf(e.clientX, e.clientY), dir: null, dx: 0, dy: 0}; cool(); }
  last = {x: e.clientX, y: e.clientY, t: now};
  if (g.dir == null && now - g.t >= num('arm', 90)){
    const dx = e.clientX - g.x, dy = e.clientY - g.y;
    if (Math.hypot(dx, dy) >= 24){ g.dx = dx; g.dy = dy; g.dir = sectOf(dx, dy); heat(); }
  }
}, {passive: true});
document.addEventListener('click', e => {
  if (!on() || !e.isTrusted && !e.detail) return;
  const k = keyOf(e.target); cool(); if (!k || !g || g.dir == null){ g = null; return; }
  const p = mem.paths, a = g.cell + '|' + g.dir, b = '*|' + g.dir;
  p[a] = p[a] || {}; p[a][k] = Math.min(50, (p[a][k] || 0) + 1); p[b] = p[b] || {}; p[b][k] = Math.min(50, (p[b][k] || 0) + 1);
  const dist = Math.hypot(e.clientX - g.x, e.clientY - g.y);
  if (k.startsWith('tool:') && dist >= num('far', 420)){ const f = mem.far[g.cell] = mem.far[g.cell] || {}; f[k] = (f[k] || 0) + 1; }
  mem.picks++; keep(); g = null;
  lead(k); joker();
}, true);
document.addEventListener('keydown', () => cool(), true);

// ------------------------------------------------------------ lead: a copy waits on the strip
function lead(k){
  if (!['lead', 'joker'].includes(F.get('aim')) || !window.ADAPT || !k.startsWith('tool:')) return null;
  const tool = k.slice(5); if (!ADAPT.TOOLS[tool]) return null;
  for (const [cell, f] of Object.entries(mem.far)){
    const n = f[k] || 0, tot = Object.values(f).reduce((a, b) => a + b, 0);
    if (n >= num('after', 3) && n / tot >= num('share', .6) && !(mem.led || {})[tool]){
      const r = ADAPT.propose({rule: 'R-AIM', reason: `You have reached a long way for ${ADAPT.TOOLS[tool].title} ${n} times, so a copy waits on the strip near the chart. Its home has not moved.`, signals: ['aim'], changes: [{op: 'add', tool}]}, 'aim');
      if (r && r.ok){ mem.led = mem.led || {}; mem.led[tool] = Date.now(); keep(); cue('pin'); }
      return r;
    }
  }
  return null;
}
// ------------------------------------------------------------ joker: something new, now and then, clearly marked
function joker(force){
  if (F.get('aim') !== 'joker' || !window.ADAPT) return null;
  if (!force && mem.picks % Math.max(3, num('every', 12))) return null;
  const tried = (ADAPT.S && ADAPT.S.tried) || {};
  const pool = Object.keys(ADAPT.TOOLS).filter(t => !tried[t] && !mem.jokers[t] && ADAPT.home && ADAPT.home(t) && !(ADAPT.TOOLS[t].tab && ADAPT.TOOLS[t].tab !== (typeof state !== 'undefined' && state.tab)));
  if (!pool.length) return null;
  const tool = pool[Math.floor(Math.random() * pool.length)], t = ADAPT.TOOLS[tool];
  const r = ADAPT.propose({rule: 'R-JOKER', reason: `Joker: you have not tried ${t.title} yet. ${t.about}.`, signals: ['aim'], changes: [{op: 'add', tool}]}, 'aim');
  if (r && r.ok){ mem.jokers[tool] = 'offered'; keep(); mark(); cue('wave'); }
  return Object.assign({tool}, r || {});
}
function mark(){
  for (const [tool, st] of Object.entries(mem.jokers)){
    const c = document.querySelector(`#adstrip [data-adtool="${tool}"]`); if (!c || st !== 'offered') continue;
    c.classList.add('fm-joker'); c.setAttribute('aria-description', 'Joker: offered because you have not tried it. Press its × to send it away.');
    if (!c.nextElementSibling || !c.nextElementSibling.classList.contains('fm-aimx')){
      const x = document.createElement('button'); x.type = 'button'; x.className = 'fm-aimx'; x.textContent = '×'; x.setAttribute('aria-label', 'Send the joker away: ' + ADAPT.TOOLS[tool].title); x.dataset.joker = tool; c.after(x);
    }
  }
}
document.addEventListener('click', e => {
  const x = e.target.closest && e.target.closest('.fm-aimx'); if (!x) return; e.preventDefault(); e.stopPropagation();
  const tool = x.dataset.joker; mem.jokers[tool] = 'sent away'; keep();
  const led = (ADAPT.S.ledger || []).slice().reverse().find(l => l.rule === 'R-JOKER' && l.status === 'applied' && l.changes.some(c => c.tool === tool));
  if (led) ADAPT.undo(led.id); x.remove(); cue('clear');
}, true);
if (window.ADAPT && ADAPT.after) ADAPT.after(mark);
F.on(f => { if (f === 'aim') cool(); });
F.aim = {keyOf, predict, heat, lead, joker, mem: () => JSON.parse(JSON.stringify(mem)), forget: () => { mem = {paths: {}, far: {}, picks: 0, jokers: {}}; keep(); cool(); }, hot: () => hot.slice()};
})();
