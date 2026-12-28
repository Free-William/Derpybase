// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, the core: a music studio whose song, mixer, instruments and panels are rows. This file holds what rows
// can't be: the store (every edit is a diff of rows, so undo, redo and the edit log are free), the rule interpreter
// (rules.csv), the sound engine (a Web Audio graph built from strips, routes and inserts rows; Groovy's own voices for
// its channels and a sampler for instrument channels) and the pieces every panel shares (controls drawn from control
// rows, the context menu, the row lens, the chart wrapper around Studio's chart engine). Panels register themselves
// with LOFT.view(id, draw) and never touch the audio graph: they edit rows and the engine follows.
'use strict';
(function(){
const FEEL = window.FEEL, VX = window.GROOVY_VOICES, COLS = window.LOFT_COLS, SHIPPED = window.LOFT_ROWS;
if (!FEEL || !VX || !COLS || !SHIPPED) return;
const LOFT = window.LOFT = {};
const clone = o => JSON.parse(JSON.stringify(o));
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const KEYSTORE = 'groovy-loft-1';

// ------------------------------------------------------------------ small things
// h('div.a.b', {attrs}, kids...): the only way the studio makes elements (no HTML strings, except Studio's charts).
function h(sel, attrs){
  const m = sel.split('.'), svg = /^(svg|g|path|rect|circle|line|text|polyline|polygon|title|defs|linearGradient|stop)$/.test(m[0]);
  const el = svg ? document.createElementNS('http://www.w3.org/2000/svg', m[0]) : document.createElement(m[0] || 'div');
  if (m.length > 1) el.setAttribute('class', m.slice(1).join(' '));
  let start = 1;
  if (attrs && typeof attrs === 'object' && !(attrs instanceof Node) && !Array.isArray(attrs)){ start = 2;
    for (const k in attrs){ const v = attrs[k]; if (v == null || v === false) continue;
      if (k === 'text') el.textContent = v; else if (k.slice(0, 2) === 'on' && typeof v === 'function') el.addEventListener(k.slice(2), v);
      else if (k === 'style' && typeof v === 'object'){ for (const p in v){ if (p.slice(0, 2) === '--') el.style.setProperty(p, v[p]); else el.style[p] = v[p]; } } else el.setAttribute(k, v === true ? '' : v); } }
  for (let i = start; i < arguments.length; i++){ const add = k => { if (k == null || k === false) return; if (Array.isArray(k)) k.forEach(add); else el.appendChild(k instanceof Node ? k : document.createTextNode(String(k))); }; add(arguments[i]); }
  return el;
}
const NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'], SEMI = {C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11};
function midi(n){ const m = /^([A-G])(#|b)?(-?\d)$/.exec(n || ''); return m ? 12 * (+m[3] + 1) + SEMI[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) : null; }
const nameOf = m => NAMES[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1);
const hzOf = m => 440 * Math.pow(2, (m - 69) / 12);
const say = t => FEEL.announce && FEEL.announce(t);
const calm = () => FEEL.calm();
// one seeded draw in 0..1 for a place in the song, so chance and humanize fall the same way every time
function draw(){ let x = 2166136261; const s = [].join.call(arguments, '|'); for (let i = 0; i < s.length; i++){ x ^= s.charCodeAt(i); x = Math.imul(x, 16777619); } x ^= x >>> 15; x = Math.imul(x, 2246822519); x ^= x >>> 13; return ((x >>> 0) % 100000) / 100000; }

// ------------------------------------------------------------------ events
const LS = {};
// a listener added while a panel is being drawn belongs to that panel, and is not called while the panel is out of the
// shell (its panels row is gone): a view never has to draw a studio it is not part of
let OWNER = null; const OWN = new WeakMap(), SHOWN = new Set();
const on = (e, f) => { (LS[e] = LS[e] || []).push(f); if (OWNER) OWN.set(f, OWNER); return f; };
function emit(e, d){ (LS[e] || []).slice().forEach(f => { const o = OWN.get(f); if (o && !SHOWN.has(o)) return; try { f(d); } catch (err) { console.error('LOFT ' + e, err); } }); }

// ------------------------------------------------------------------ the rows, and the rules they are held to
let R = clone(SHIPPED);
const RULES = () => R.rules || SHIPPED.rules;
const KEYS = {}; SHIPPED.rules.forEach(r => { if (r.rule === 'key') KEYS[r.table] = r.col.split('|'); });
const keyOf = (t, r) => KEYS[t].map(c => r[c]).join('|');
const find = (t, where) => R[t].find(r => { for (const k in where) if (String(r[k]) !== String(where[k])) return false; return true; });
const all = (t, where) => R[t].filter(r => { for (const k in where) if (String(r[k]) !== String(where[k])) return false; return true; });
// Every problem in a set of tables, as sentences. The same rule rows are read by build.py for the shipped rows.
function problems(T){
  const bad = [], num = v => v !== '' && v != null && !isNaN(+v);
  for (const t in COLS) if (!Array.isArray(T[t])) bad.push(t + ': the table is missing');
  if (bad.length) return bad;
  for (const u of T.rules){ const rows = T[u.table]; if (!rows) continue;
    if (u.rule === 'key'){ const seen = new Set(), cs = u.col.split('|'); rows.forEach((r, i) => { const k = cs.map(c => r[c]).join('|'); if (seen.has(k)) bad.push(`${u.table} row ${i + 2}: ${cs.join(' + ')} ${k} appears twice`); seen.add(k); }); }
    else if (u.rule === 'ref'){ const [t2, c2] = u.arg.split('.'), has = new Set(T[t2].map(r => String(r[c2]))); rows.forEach((r, i) => { if (!has.has(String(r[u.col]))) bad.push(`${u.table} row ${i + 2}: ${u.says} ("${r[u.col]}" is not in ${t2})`); }); }
    else if (u.rule === 'range'){ const [lo, hi, whole] = u.arg.split('|'); rows.forEach((r, i) => { const v = r[u.col]; if (!num(v) || +v < +lo || +v > +hi || (whole && +v !== Math.round(+v))) bad.push(`${u.table} row ${i + 2}: ${u.says} (it is "${v}")`); }); }
    else if (u.rule === 'in'){ const ok = u.arg.split('|'); rows.forEach((r, i) => { if (!ok.includes(String(r[u.col]))) bad.push(`${u.table} row ${i + 2}: ${u.says} (it is "${r[u.col]}")`); }); }
  }
  if (bad.length) return bad;
  // the few rules that need more than one row to state
  const pat = {}, ch = {}; T.patterns.forEach(p => pat[p.pattern] = p); T.channels.forEach(c => ch[c.channel] = c);
  const inst = new Set(T.instruments.map(i => i.channel)), snd = new Set(T.sounds.map(s => s.sound));
  T.channels.forEach(c => { if (!inst.has(c.channel) && !snd.has(c.sound)) bad.push(`channel ${c.channel}: it needs a sound from sounds or an instrument row that plays it`); });
  T.notes.forEach((r, i) => { const p = pat[r.pattern], c = ch[r.channel], w = `notes row ${i + 2}`;
    if (!/^\d+$/.test(String(r.step)) || +r.step >= +p.steps) bad.push(`${w}: step ${r.step} is outside pattern ${r.pattern}`);
    if (c.kind === 'drum'){ if (r.pitch) bad.push(`${w}: ${c.channel} is a drum, so its notes have no pitch`); }
    else { const m = midi(r.pitch); if (m == null || m < midi(c.low) || m > midi(c.high)) bad.push(`${w}: pitch "${r.pitch}" is not between ${c.low} and ${c.high}`); } });
  const ctl = {}; T.controls.forEach(c => ctl[c.panel + '|' + c.param] = c);
  const ownerPanel = o => o === 'song' ? 'song' : o.indexOf('#') > 0 ? 'unit:' + ((T.inserts.find(x => x.strip + '#' + x.slot === o) || {}).unit || '?') : T.instruments.some(x => x.instrument === o) ? 'sampler' : null;
  T.params.forEach((r, i) => { const p = ownerPanel(r.owner); if (!p){ bad.push(`params row ${i + 2}: nothing called "${r.owner}" owns a dial`); return; }
    const c = ctl[p + '|' + r.param]; if (c && (!num(r.value) || +r.value < +c.lo - 1e-9 || +r.value > +c.hi + 1e-9)) bad.push(`params row ${i + 2}: ${r.owner} ${c.label.toLowerCase()} must be between ${c.lo} and ${c.hi} (it is "${r.value}")`); });
  T.inserts.forEach(x => T.controls.filter(c => c.panel === 'unit:' + x.unit).forEach(c => { if (!T.params.some(p => p.owner === x.strip + '#' + x.slot && p.param === c.param)) bad.push(`insert ${x.strip}#${x.slot}: its ${x.unit} has no params row for ${c.param}`); }));
  const kind = {}; T.strips.forEach(s => kind[s.strip] = s.kind);
  if ((T.strips.length || T.channels.length) && T.strips.filter(s => s.kind === 'master').length !== 1) bad.push('strips: there must be exactly one master');
  T.strips.forEach(s => { const mains = T.routes.filter(r => r.from === s.strip && r.kind === 'main'); if (s.kind === 'master'){ if (T.routes.some(r => r.from === s.strip)) bad.push('routes: the master is the end; nothing leaves it'); } else if (mains.length !== 1) bad.push(`routes: ${s.strip} needs exactly one main route (it has ${mains.length})`); });
  T.routes.forEach(r => { if (r.kind === 'send' && kind[r.to] !== 'send') bad.push(`routes: a send from ${r.from} must go to a send strip, and ${r.to} is a ${kind[r.to]}`); if (kind[r.to] === 'channel') bad.push(`routes: ${r.from} can't play into ${r.to}; channels take notes, not other strips`); });
  { const out = {}; T.routes.forEach(r => (out[r.from] = out[r.from] || []).push(r.to)); const state = {};
    const walk = n => { if (state[n] === 1) return true; if (state[n] === 2) return false; state[n] = 1; const loop = (out[n] || []).some(walk); state[n] = 2; return loop; };
    if (T.strips.some(s => walk(s.strip))) bad.push('routes: the sound would go round in a circle; a strip can\'t feed itself, even through others'); }
  T.tracks.forEach(t => { if (!T.strips.some(s => s.strip === t.track)) bad.push(`track ${t.track} has no mixer strip`); });
  const byTrack = {}; T.clips.forEach(c => (byTrack[c.track] = byTrack[c.track] || []).push(c));
  for (const t in byTrack){ const cs = byTrack[t].slice().sort((a, b) => a.bar - b.bar); for (let i = 1; i < cs.length; i++) if (+cs[i].bar < +cs[i - 1].bar + +cs[i - 1].bars) bad.push(`clips ${cs[i - 1].clip} and ${cs[i].clip} overlap on ${t}; a track plays one clip at a time`); }
  T.zones.forEach(z => { const lo = midi(z.low), hi = midi(z.high); if (lo == null || hi == null || lo > hi) bad.push(`zone ${z.instrument} ${z.zone}: low and high must be notes with low at or below high`); if (+z.start >= +z.end) bad.push(`zone ${z.instrument} ${z.zone}: it must start before it ends`); });
  T.instruments.forEach(x => { if (!T.zones.some(z => z.instrument === x.instrument)) bad.push(`instrument ${x.instrument}: it has no zones, so no key plays anything`);
    const lack = T.controls.filter(c => c.panel === 'sampler' && !T.params.some(p => p.owner === x.instrument && p.param === c.param)).map(c => c.param); if (lack.length) bad.push(`instrument ${x.instrument}: it needs a params row for every sampler dial; missing ${lack.join(', ')}`); });
  [['channels', 'channel'], ['patterns', 'pattern'], ['strips', 'strip']].forEach(([t, k]) => T[t].forEach(r => { if (!/^#[0-9a-f]{6}$/i.test(r.color)) bad.push(`${t} ${r[k]}: colour "${r.color}" is not #rrggbb`); }));
  T.automation.forEach((a, i) => { const o = a.owner, ok = o.slice(0, 6) === 'strip:' ? T.strips.some(s => s.strip === o.slice(6)) && ['level', 'pan', 'low', 'mid', 'high'].includes(a.param) : T.params.some(p => p.owner === o && p.param === a.param); if (!ok) bad.push(`automation row ${i + 2}: nothing called "${o}" has a dial called "${a.param}" (use strip:<strip> for level, pan, low, mid, high, or <strip>#<slot> for an effect's dial)`); });
  T.samples.forEach(s => { if (midi(s.root) == null) bad.push(`sample ${s.sample}: root must be a note like C4`); if (!T.partials.some(p => p.sample === s.sample)) bad.push(`sample ${s.sample}: it has no partials, so it is silence`); });
  return bad;
}

// ------------------------------------------------------------------ edits: a diff of rows, timed and named
// begin() remembers the rows; commit(label) writes down what changed since as ops {t, k, b, a}. A drag calls begin on
// pointer-down, changes rows as it moves (live()) and commits once on pointer-up, so one gesture is one undo.
const H = {groups: [], head: 0};
let pending = null;
function diff(A, B){ const ops = [];
  for (const t in COLS){ if (!KEYS[t]) continue; const a = {}, b = {}; A[t].forEach(r => a[keyOf(t, r)] = r); B[t].forEach(r => b[keyOf(t, r)] = r);
    for (const k in a){ if (!b[k]) ops.push({t, k, b: clone(a[k]), a: null}); else if (JSON.stringify(a[k]) !== JSON.stringify(b[k])) ops.push({t, k, b: clone(a[k]), a: clone(b[k])}); }
    for (const k in b) if (!a[k]) ops.push({t, k, b: null, a: clone(b[k])}); }
  return ops; }
function applyOps(ops, back){ const seq = back ? ops.slice().reverse() : ops;
  seq.forEach(o => { const from = back ? o.a : o.b, to = back ? o.b : o.a, rows = R[o.t], i = rows.findIndex(r => keyOf(o.t, r) === o.k || (from && keyOf(o.t, r) === keyOf(o.t, from)));
    if (!to){ if (i >= 0) rows.splice(i, 1); } else if (i >= 0) rows[i] = clone(to); else rows.push(clone(to)); }); }
// A single write ties each history to its own starting song.
let base = SHIPPED;
function save(){
  try { localStorage.setItem(KEYSTORE, JSON.stringify({base: base === SHIPPED ? undefined : base, groups: H.groups, head: H.head})); }
  catch (e){
    try { localStorage.removeItem(KEYSTORE); } catch (ignored) {}
    setTimeout(() => toast('Could not save this song. Export your rows before closing.'), 0);
  }
}
// A pointer handler still owns its temporary rows until release. Keep those rows
// alive for its remaining move/up callbacks. A standalone begin can be rolled back.
const pointers = new Set();
document.addEventListener('pointerdown', e => pointers.add(e.pointerId), true);
for (const type of ['pointerup','pointercancel']) document.addEventListener(type, e => pointers.delete(e.pointerId), true);
function ready(){
  if (!pending) return true;
  if (pointers.size){ toast('Finish dragging first'); return false; }
  R = JSON.parse(pending); pending = null;
  engine.apply(); emit('change', {tables:new Set(Object.keys(COLS))});
  return true;
}
const keys = (rows,t) => rows.map(r => keyOf(t,r));
const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
// Only tables with changed order need an index. Old histories had no index.
function positions(before){
  const order = [];
  for (const t in KEYS){
    const b = keys(before[t],t), a = keys(R[t],t);
    if (!same(b,a)) order.push({t,b,a});
  }
  return order;
}
function replay(g, back){
  applyOps(g.ops, back);
  for (const index of g.order || []){
    const t = index.t, rows = new Map(R[t].map(r => [keyOf(t,r),r]));
    const wanted = back ? index.b : index.a;
    if (wanted.length !== rows.size || new Set(wanted).size !== rows.size || wanted.some(k => !rows.has(k))) throw Error('Invalid row order');
    R[t] = wanted.map(k => rows.get(k));
  }
}
function begin(){ if (!pending) pending = JSON.stringify(R); }
function live(tables){ engine.apply(); emit('live', {tables: tables || null}); }
function commit(label){ if (!pending) return false; const before = JSON.parse(pending); pending = null;
  const ops = diff(before, R); if (!ops.length) return false;
  const bad = problems(R);
  if (bad.length){ R = before; engine.apply(); emit('change', {tables: new Set(Object.keys(COLS)), refused: bad[0]}); toast('Not done: ' + bad[0]); FEEL.play('refuse'); return false; }
  H.groups.length = H.head; H.groups.push({time: new Date().toISOString(), label, ops: clone(ops), order: positions(before)}); H.head = H.groups.length; save();
  engine.apply(); emit('change', {tables: new Set(ops.map(o => o.t)), label}); return true; }
function edit(label, fn){ if (!ready()) return false; begin(); try { fn(R); } catch (e) { R = JSON.parse(pending); pending = null; throw e; } return commit(label); }
function undo(){ if (!ready()) return; if (!H.head) return toast('Nothing to undo'); const g = H.groups[--H.head]; replay(g, true); save(); engine.apply(); emit('change', {tables: new Set(g.ops.map(o => o.t)), label: 'Undo: ' + g.label}); toast('Undid: ' + g.label); }
function redo(){ if (!ready()) return; if (H.head >= H.groups.length) return toast('Nothing to redo'); const g = H.groups[H.head++]; replay(g, false); save(); engine.apply(); emit('change', {tables: new Set(g.ops.map(o => o.t)), label: 'Redo: ' + g.label}); toast('Redid: ' + g.label); }
// rows proposed from outside (a prompt's answer, a file): {add: [{table, row}], set: [{table, where, to}], remove: [{table, where}]}.
// They land as ONE edit, held to the same rules as an edit made by hand, or not at all; the answer is {ok, rows: {table: n}} or {ok: false, why: [sentences]}.
function propose(ops, label){ if (!ready()) return {ok:false, why:['Finish dragging first']}; const bad = [], match = (r, w) => Object.keys(w || {}).every(k => String(r[k]) === String(w[k]));
  for (const a of ops.add || []){ if (!COLS[a.table]){ bad.push('there is no table called ' + a.table); continue; } const miss = COLS[a.table].filter(c => !(c in (a.row || {}))), extra = Object.keys(a.row || {}).filter(c => !COLS[a.table].includes(c));
    if (miss.length) bad.push('a new ' + a.table + ' row lacks ' + miss.join(', ')); if (extra.length) bad.push(a.table + ' has no column ' + extra.join(', ')); }
  for (const x of (ops.set || []).concat(ops.remove || [])){ if (!COLS[x.table]){ bad.push('there is no table called ' + x.table); continue; } if (!R[x.table].some(r => match(r, x.where))) bad.push('no ' + x.table + ' row matches ' + JSON.stringify(x.where)); const extra = Object.keys(x.to || {}).filter(c => !COLS[x.table].includes(c)); if (extra.length) bad.push(x.table + ' has no column ' + extra.join(', ')); }
  if (bad.length) return {ok: false, why: bad.slice(0, 8)};
  const put = T => { (ops.remove || []).forEach(x => { T[x.table] = T[x.table].filter(r => !match(r, x.where)); }); (ops.set || []).forEach(x => T[x.table].forEach(r => { if (match(r, x.where)) for (const k in x.to) r[k] = String(x.to[k]); }));
    (ops.add || []).forEach(a => { const row = {}; COLS[a.table].forEach(c => row[c] = String(a.row[c] == null ? '' : a.row[c])); T[a.table].push(row); }); return T; };
  const before = H.head; if (!edit(label, put) || H.head !== before + 1){ const all = problems(put(clone(R))); return {ok: false, why: all.length ? all.slice(0, 8) : ['nothing changed: these rows are already there']}; }
  const by = {}; H.groups[H.head - 1].ops.forEach(o => { by[o.t] = (by[o.t] || 0) + 1; }); return {ok: true, rows: by}; }
function reset(){ if (!ready()) return; base = SHIPPED; R = clone(base); H.groups = []; H.head = 0; save(); engine.apply(); emit('change', {tables: new Set(Object.keys(COLS)), label: 'Back to the shipped song'}); }
// replace every table at once (the build-by-prompts replay starts from an empty studio); history starts again
function validRow(t,row){
  return row && typeof row === 'object' && !Array.isArray(row) &&
    Object.keys(row).length === COLS[t].length && COLS[t].every(c => typeof row[c] === 'string' || Number.isFinite(row[c]));
}
function validate(tables){
  for (const t in COLS) if (!Array.isArray(tables[t]) || !tables[t].every(r => validRow(t,r))) throw Error('Invalid rows in ' + t);
  // The prompts studio starts with exactly two panels and no rules until its kit lands.
  if (!same(tables.rules, SHIPPED.rules) && !(window.LOFT_BUILD && same(tables, window.LOFT_BUILD.bare))) throw Error('Unexpected studio rules');
  const bad = problems(tables);
  if (bad.length) throw Error(bad[0]);
}
function load(tables, label){
  if (!ready()) return false;
  try { const next = clone(tables); validate(next); base = next; }
  catch (e){ toast('Not loaded: ' + e.message); return false; }
  R = clone(base); H.groups = []; H.head = 0; save(); AUTO = {}; engine.apply();
  emit('change', {tables: new Set(Object.keys(COLS)), label: label || 'Loaded'}); return true;
}
function checkGroup(g){
  if (g.order !== undefined && !Array.isArray(g.order)) throw Error('Invalid row order');
  if (!Array.isArray(g.ops) || !g.ops.length || typeof g.label !== 'string' || typeof g.time !== 'string') throw Error('Invalid group');
  const seen = new Set();
  for (const {t,k,b,a} of g.ops){
    const id = JSON.stringify([t,k]);
    if (typeof t !== 'string' || !Object.hasOwn(KEYS,t) || seen.has(id) || same(b,a)) throw Error('Invalid edit');
    seen.add(id);
    for (const row of [b,a]) if (row !== null && (!validRow(t,row) || keyOf(t,row) !== k)) throw Error('Invalid key');
    if (!same(R[t].find(r => keyOf(t,r) === k) || null,b)) throw Error('Different starting row');
  }
  const ordered = new Set();
  for (const index of g.order || []){
    const t = index.t;
    if (typeof t !== 'string' || !Object.hasOwn(KEYS,t) || ordered.has(t) || !same(keys(R[t],t),index.b) || !Array.isArray(index.a)) throw Error('Different starting order');
    ordered.add(t);
  }
  replay(g,false); validate(R);
}
function restore(){
  let raw;
  try { raw = localStorage.getItem(KEYSTORE); } catch (e){ return; }
  if (raw == null) return;
  const keep = R;
  try {
    const s = JSON.parse(raw);
    if (!s || !Array.isArray(s.groups) || !Number.isInteger(s.head) || s.head < 0 || s.head > s.groups.length) throw Error('Invalid history position');
    const start = Object.hasOwn(s,'base') ? s.base : SHIPPED;
    validate(start); R = clone(start);
    // Check the redo tail too, before exposing any of the recovered groups.
    let current = s.head === 0 ? clone(R) : null;
    s.groups.forEach((g,i) => { checkGroup(g); if (i+1 === s.head) current = clone(R); });
    R = current; base = start; H.groups = s.groups; H.head = s.head;
  } catch (e){
    R = keep;
    try { localStorage.setItem(KEYSTORE + '-refused',raw); localStorage.removeItem(KEYSTORE); } catch (ignored) {}
    toast('Saved history could not be restored: ' + e.message);
  }
}

// a dial's value: 'strip:ID' owners live in the strips table (wide), everything else in params (tall)
function where(owner, param){ if (owner.slice(0, 6) === 'route:'){ const [from, to] = owner.slice(6).split('>'); return {table: 'routes', row: find('routes', {from, to}), col: param, key: 'from=' + from + ' · to=' + to}; }
  return owner.slice(0, 6) === 'strip:' ? {table: 'strips', row: find('strips', {strip: owner.slice(6)}), col: param, key: 'strip=' + owner.slice(6)} : {table: 'params', row: find('params', {owner, param}), col: 'value', key: 'owner=' + owner + ' · param=' + param}; }
function val(owner, param){ const w = where(owner, param); return w.row ? +w.row[w.col] : NaN; }
function setVal(owner, param, v){ const w = where(owner, param); if (w.row) w.row[w.col] = String(v); else if (w.table === 'params') R.params.push({owner, param, value: String(v)}); }
const shippedVal = (owner, param) => { if (owner.slice(0, 6) === 'route:'){ const [from, to] = owner.slice(6).split('>'), r = SHIPPED.routes.find(x => x.from === from && x.to === to); return r ? +r[param] : null; } const t = owner.slice(0, 6) === 'strip:' ? SHIPPED.strips.find(s => s.strip === owner.slice(6)) : SHIPPED.params.find(p => p.owner === owner && p.param === param); return t ? +(owner.slice(0, 6) === 'strip:' ? t[param] : t.value) : null; };

// ------------------------------------------------------------------ the sound engine
const vol = () => FEEL.volume * 2.2; // the same loudness as Studio's cues
const stepDur = () => 60 / val('song', 'bpm') / 4;
const DK = 4, DCURVE = (() => { const n = 2048, c = new Float32Array(n); for (let i = 0; i < n; i++) c[i] = Math.tanh((i / (n - 1) * 2 - 1) * DK); return c; })();
const drivePre = d => (1 + d * 30) / DK, drivePost = d => 1 / Math.sqrt(1 + d * 30);
function impulse(C, sec){ const n = Math.max(1, Math.floor(C.sampleRate * sec)), b = C.createBuffer(2, n, C.sampleRate); let s = 9137;
  for (let c = 0; c < 2; c++){ const d = b.getChannelData(c); for (let i = 0; i < n; i++){ s = (s * 16807) % 2147483647; d[i] = (s / 1073741823.5 - 1) * Math.pow(1 - i / n, 3.2) * .5; } } return b; }
const FTYPE = ['lowpass', 'highpass', 'bandpass'], LWAVE = ['sine', 'triangle', 'square', 'sawtooth'];
// What each insert unit is made of. `ap` names the dials that are plain audio parameters (so automation can ride them
// sample-accurately); `set` does the rest. The dials themselves are control rows (panel "unit:<kind>").
const UNITS = {
  drive(C){ const pre = C.createGain(), sh = C.createWaveShaper(), post = C.createGain(), lp = C.createBiquadFilter(); sh.curve = DCURVE; sh.oversample = '2x'; lp.type = 'lowpass'; lp.Q.value = .5; pre.connect(sh); sh.connect(post); post.connect(lp);
    return {in: pre, out: lp, ap: {tone: lp.frequency}, set(v){ pre.gain.value = drivePre(v.amount); post.gain.value = drivePost(v.amount); }}; },
  filter(C){ const f = C.createBiquadFilter(); return {in: f, out: f, ap: {cutoff: f.frequency, res: f.Q}, set(v){ f.type = FTYPE[Math.round(v.type)] || 'lowpass'; }}; },
  chorus(C){ const inp = C.createGain(), out = C.createGain(), d = C.createDelay(.1), wet = C.createGain(), osc = C.createOscillator(), og = C.createGain(); d.delayTime.value = .018; inp.connect(out); inp.connect(d); d.connect(wet); wet.connect(out); osc.connect(og); og.connect(d.delayTime); osc.start();
    return {in: inp, out, ap: {rate: osc.frequency, mix: wet.gain}, set(v){ og.gain.value = v.depth * .007; }}; },
  delay(C){ const inp = C.createGain(), out = C.createGain(), dry = C.createGain(), d = C.createDelay(4), lp = C.createBiquadFilter(), fb = C.createGain(), wet = C.createGain(); lp.type = 'lowpass'; inp.connect(dry); dry.connect(out); inp.connect(d); d.connect(lp); lp.connect(fb); fb.connect(d); lp.connect(wet); wet.connect(out);
    return {in: inp, out, ap: {feedback: fb.gain, tone: lp.frequency, mix: wet.gain}, set(v){ d.delayTime.value = Math.min(3.9, v.steps * stepDur()); dry.gain.value = v.mix >= 1 ? 0 : 1; }}; },
  reverb(C){ const inp = C.createGain(), out = C.createGain(), dry = C.createGain(), cv = C.createConvolver(), wet = C.createGain(); let len = 0; inp.connect(dry); dry.connect(out); inp.connect(cv); cv.connect(wet); wet.connect(out);
    return {in: inp, out, ap: {mix: wet.gain}, set(v){ if (Math.abs(v.seconds - len) > .01){ cv.buffer = impulse(C, v.seconds); len = v.seconds; } dry.gain.value = v.mix >= 1 ? 0 : 1; }}; },
  limit(C){ const c = C.createDynamicsCompressor(); c.ratio.value = 12; c.knee.value = 6; c.attack.value = .003; return {in: c, out: c, ap: {threshold: c.threshold, release: c.release}, set(){}, reduction: () => c.reduction}; },
};
const anySolo = () => R.strips.some(s => s.kind === 'channel' && s.solo === '1');
const audible = s => s.mute !== '1' && !(s.kind === 'channel' && anySolo() && s.solo !== '1');
const shape = () => JSON.stringify([R.strips.map(s => s.strip), R.routes.map(r => [r.from, r.to]), R.inserts.map(i => [i.strip, i.slot, i.unit, i.on])]);
function graph(C, offline){
  const G = {C, offline: !!offline, s: {}, ap: {}, units: {}, routes: {}, live: {}, buf: {}, shape: shape()};
  G.out = C.createGain(); G.an = C.createAnalyser(); G.an.fftSize = 2048; G.guard = C.createWaveShaper(); G.guard.curve = GUARD; G.half = C.createGain(); G.half.gain.value = .5; G.out.connect(G.half); G.half.connect(G.guard); G.guard.connect(G.an); G.an.connect(C.destination);
  const bq = (type, f) => { const b = C.createBiquadFilter(); b.type = type; b.frequency.value = f; return b; };
  R.strips.forEach(row => { const id = row.strip, s = {inp: C.createGain(), low: bq('lowshelf', 200), mid: bq('peaking', 1000), high: bq('highshelf', 5000), lvl: C.createGain(), gate: C.createGain(), pan: C.createStereoPanner(), an: C.createAnalyser()};
    s.an.fftSize = 512; s.mid.Q.value = .8; s.inp.connect(s.low); s.low.connect(s.mid); s.mid.connect(s.high); let tail = s.high;
    all('inserts', {strip: id}).sort((a, b) => a.slot - b.slot).forEach(x => { if (x.on !== '1' || !UNITS[x.unit]) return; const u = UNITS[x.unit](C), key = id + '#' + x.slot; tail.connect(u.in); tail = u.out; G.units[key] = u; for (const p in u.ap) G.ap[key + '|' + p] = u.ap[p]; });
    tail.connect(s.lvl); s.lvl.connect(s.gate); s.gate.connect(s.pan); s.pan.connect(s.an);
    G.ap['strip:' + id + '|level'] = s.lvl.gain; G.ap['strip:' + id + '|pan'] = s.pan.pan; G.ap['strip:' + id + '|low'] = s.low.gain; G.ap['strip:' + id + '|mid'] = s.mid.gain; G.ap['strip:' + id + '|high'] = s.high.gain;
    if (row.kind === 'master') s.pan.connect(G.out); G.s[id] = s; });
  R.routes.forEach(r => { const g = C.createGain(); G.s[r.from].pan.connect(g); g.connect(G.s[r.to].inp); G.routes[r.from + '>' + r.to] = g; });
  apply(G, true); return G;
}
// the rows, pushed into the graph. AUTO holds the dials automation is riding right now (key -> value).
let AUTO = {};
const pv = (owner, param) => { const k = owner + '|' + param; return k in AUTO ? AUTO[k] : val(owner, param); };
function apply(G, now){ if (!G) return; const t = G.C.currentTime, set = (p, v) => { if (!isFinite(v)) return; if (now || G.offline) p.value = v; else p.setTargetAtTime(v, t, .012); };
  for (const k in G.ap){ const [owner, param] = k.split('|'); set(G.ap[k], pv(owner, param)); }
  for (const key in G.units){ const v = {}; all('params', {owner: key}).forEach(p => v[p.param] = pv(key, p.param)); G.units[key].set(v); }
  R.strips.forEach(s => { if (G.s[s.strip]) set(G.s[s.strip].gate.gain, audible(s) ? 1 : 0); });
  R.routes.forEach(r => { const g = G.routes[r.from + '>' + r.to]; if (g) set(g.gain, +r.amount); });
  set(G.out.gain, val('song', 'volume') * vol()); }
// automation: a dial's points, read at a bar (fractions allowed), straight lines between them
function autoAt(bar){ const by = {}, out = {}; R.automation.forEach(a => (by[a.owner + '|' + a.param] = by[a.owner + '|' + a.param] || []).push(a));
  for (const k in by){ const ps = by[k].slice().sort((a, b) => a.bar - b.bar); let v = +ps[0].value;
    for (let i = 0; i < ps.length; i++){ if (+ps[i].bar <= bar){ v = +ps[i].value; const n = ps[i + 1]; if (n && +n.bar > bar) v += (+n.value - v) * (bar - ps[i].bar) / (n.bar - ps[i].bar); } }
    out[k] = v; }
  return out; }

// ---- samples: a recipe of partials, rendered once into a wave (also what the instrument panel draws)
const WAVES = {}, WSR = 44100;
function wave(id){ const s = find('samples', {sample: id}); if (!s) return null; const sig = JSON.stringify([s, all('partials', {sample: id})]);
  if (WAVES[id] && WAVES[id].sig === sig) return WAVES[id].data;
  const n = Math.floor(+s.seconds * WSR), d = new Float32Array(n), f0 = hzOf(midi(s.root)); let seed = 4219;
  all('partials', {sample: id}).forEach(p => { const f = f0 * +p.ratio, amp = +p.amp, dec = +p.decay, att = +p.attack, w = 2 * Math.PI * f / WSR;
    if (f >= WSR / 2) return;
    if (p.kind === 'sine'){ for (let i = 0; i < n; i++){ const t = i / WSR; d[i] += amp * Math.sin(w * i) * (1 - Math.exp(-t / att)) * Math.exp(-t / dec); } }
    else { // a band of noise around f: white noise through a two-pole resonator
      const q = 9, al = Math.sin(w) / (2 * q), b0 = al, a0 = 1 + al, a1 = -2 * Math.cos(w), a2 = 1 - al; let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
      for (let i = 0; i < n; i++){ seed = (seed * 16807) % 2147483647; const x = seed / 1073741823.5 - 1, y = (b0 * x - b0 * x2 - a1 * y1 - a2 * y2) / a0; x2 = x1; x1 = x; y2 = y1; y1 = y; const t = i / WSR; d[i] += amp * 3 * y * (1 - Math.exp(-t / att)) * Math.exp(-t / dec); } } });
  let peak = 0; for (let i = 0; i < n; i++) peak = Math.max(peak, Math.abs(d[i])); const k = peak ? .9 / peak : 1, fade = Math.min(n, Math.floor(WSR * .03));
  for (let i = 0; i < n; i++) d[i] *= k * (i > n - fade ? (n - i) / fade : 1);
  WAVES[id] = {sig, data: d}; return d; }
function bufferOf(G, id){ const d = wave(id); if (!d) return null; const c = G.buf[id]; if (c && c.data === d) return c.buf; const b = G.C.createBuffer(1, d.length, WSR); b.getChannelData(0).set(d); G.buf[id] = {data: d, buf: b}; return b; }
// an envelope on an audio parameter: from base, up by depth over the attack, settling at sustain, home after the hold
function env(p, base, depth, a, d, s, r, t, hold){ a = Math.max(.001, a); d = Math.max(.005, d); r = Math.max(.005, r); const off = t + Math.max(hold, a), tc = d / 3;
  p.setValueAtTime(base, t); p.linearRampToValueAtTime(base + depth, t + a); p.setTargetAtTime(base + depth * s, t + a, tc);
  p.setValueAtTime(base + depth * (s + (1 - s) * Math.exp(-(off - t - a) / tc)), off); p.setTargetAtTime(base, off, r / 3); return off + r * 1.6; }
// one note of a sampler instrument: every zone that covers the key plays its sample, through drive, filter and loudness
function sampler(G, inst, m, vel, when, hold){
  const C = G.C, P = k => pv(inst.instrument, k), st = G.s[inst.channel]; if (!st) return false;
  const zones = all('zones', {instrument: inst.instrument}).filter(z => midi(z.low) <= m && m <= midi(z.high)); if (!zones.length) return false;
  const t = Math.max(C.currentTime, when), mix = C.createGain(), flt = C.createBiquadFilter(), amp = C.createGain(), trem = C.createGain();
  flt.type = FTYPE[Math.round(P('f_type'))] || 'lowpass'; flt.frequency.value = clamp(P('cutoff') * Math.pow(2, P('f_key') * (m - 60) / 12), 30, 18000); flt.Q.value = P('res');
  let head = mix; const dr = P('drive'); if (dr > 0){ const pre = C.createGain(), sh = C.createWaveShaper(), post = C.createGain(); sh.curve = DCURVE; pre.gain.value = drivePre(dr); post.gain.value = drivePost(dr); mix.connect(pre); pre.connect(sh); sh.connect(post); head = post; }
  head.connect(flt); flt.connect(amp); amp.connect(trem); trem.connect(st.inp);
  const fv = 1 - P('f_vel') + P('f_vel') * vel, av = 1 - P('a_vel') + P('a_vel') * vel;
  env(flt.detune, 0, P('f_env') * 1200 * fv, P('f_a'), P('f_d'), P('f_s'), P('f_r'), t, hold);
  const end = env(amp.gain, 0, P('gain') * av, P('a_a'), P('a_d'), P('a_s'), P('a_r'), t, hold);
  const lfo = C.createOscillator(), lg = C.createGain(); lfo.type = LWAVE[Math.round(P('l_wave'))] || 'sine'; lfo.frequency.value = P('l_rate'); lfo.connect(lg);
  lg.gain.setValueAtTime(0, t); lg.gain.setValueAtTime(0, t + P('l_delay')); lg.gain.linearRampToValueAtTime(1, t + P('l_delay') + .15);
  const toF = C.createGain(), toA = C.createGain(); toF.gain.value = P('f_lfo') * 1200; lg.connect(toF); toF.connect(flt.detune);
  toA.gain.value = P('a_lfo') / 2; trem.gain.value = 1 - P('a_lfo') / 2; lg.connect(toA); toA.connect(trem.gain); lfo.start(t); lfo.stop(end);
  zones.forEach(z => { const smp = find('samples', {sample: z.sample}), buf = bufferOf(G, z.sample); if (!buf) return; const src = C.createBufferSource(), zg = C.createGain(); src.buffer = buf; zg.gain.value = +z.gain;
    src.playbackRate.value = Math.pow(2, (m - midi(smp.root) + P('transpose')) / 12 + P('tune') / 1200);
    if (src.detune){ env(src.detune, 0, P('p_env') * 100, P('p_a'), P('p_d'), P('p_s'), P('p_r'), t, hold); const toP = C.createGain(); toP.gain.value = P('p_lfo') * 100; lg.connect(toP); toP.connect(src.detune); }
    src.connect(zg); zg.connect(mix); const a = +z.start * buf.duration, b = +z.end * buf.duration; src.start(t, a, Math.max(.01, b - a)); src.stop(end); });
  if (!G.offline){ const pool = G.live[inst.instrument] = (G.live[inst.instrument] || []).filter(v => v.end > C.currentTime); pool.push({amp, end});
    while (pool.length > Math.max(1, Math.round(P('voices')))){ const old = pool.shift(); try { old.amp.gain.cancelScheduledValues(t); old.amp.gain.setTargetAtTime(0, t, .012); } catch (e) {} }
    setTimeout(() => { try { trem.disconnect(); } catch (e) {} }, (end - C.currentTime + .5) * 1000); }
  return true;
}
// one note of a Groovy channel: feel.js's own voice, with the channel's newest tones row (as in Groovy)
const FVOICE = {kick: 1, snare: 1, clap: 1, hat: 1, ohat: 1, shake: 1, pluck: 1, chime: 1}, VROOT = {};
const tone = id => all('tones', {channel: id}).sort((a, b) => b.rev - a.rev)[0] || {};
function groovyVoice(G, c, m, vel, when, hold, semi){
  const s = find('sounds', {sound: c.sound}), st = G.s[c.channel]; if (!s || !st || !VX.voices[s.voice]) return false;
  const T = tone(c.channel), C = G.C, t = Math.max(C.currentTime, when), drum = c.kind === 'drum';
  let k = Math.pow(2, (+s.transpose || 0) / 12); const p = {}, f = (drum ? +s.hz : hzOf(m != null ? m : midi(c.root))) * Math.pow(2, ((+T.tune || 0) + (semi || 0)) / 12);
  if (FVOICE[s.voice]) p.f = f; else { p.i = 0; k *= f / (VROOT[s.voice] || 523.25); }
  let out = st.inp;
  if (!drum){ const e = C.createGain(), at = Math.max(.001, +T.attack || .005), rel = +T.release || .3, end = t + Math.max(at, hold);
    e.gain.setValueAtTime(0, t); e.gain.linearRampToValueAtTime(1, t + at); e.gain.setValueAtTime(1, end); e.gain.linearRampToValueAtTime(0, end + rel); e.connect(st.inp); out = e;
    if (!G.offline) setTimeout(() => { try { e.disconnect(); } catch (err) {} }, (end + rel - C.currentTime + 4) * 1000); }
  VX.mod({k, g: vel * (s.gain === '' ? 1 : +s.gain), d: (s.decay === '' ? 1 : +s.decay) * (+T.decay || 1), wave: s.wave || ''});
  try { VX.voices[s.voice](C, out, t, p); } finally { VX.mod({k: 1, g: 1, d: 1, wave: ''}); }
  return true;
}
function playNote(G, channel, m, vel, when, hold, semi){ const inst = find('instruments', {channel}), c = find('channels', {channel}); if (!c) return false;
  return inst ? sampler(G, inst, (m != null ? m : midi(c.root)) + (semi || 0), vel, when, hold) : groovyVoice(G, c, m, vel, when, hold, semi); }

// ---- what the song plays at a step (a pure reading of the rows, so tests can ask without sound)
// abs counts sixteenths from the start of bar 1. A clip plays its pattern from the clip's start, round and round.
function notesAt(abs){ const bar = Math.floor(abs / 16) + 1, sd = stepDur(), hum = val('song', 'humanize'), seed = val('song', 'seed'), sw = (val('song', 'swing') / 50 - 1) * sd, out = [];
  R.clips.forEach(cl => { if (cl.mute === '1' || bar < +cl.bar || bar >= +cl.bar + +cl.bars) return; const tr = find('tracks', {track: cl.track}), pat = find('patterns', {pattern: cl.pattern}), c = tr && find('channels', {channel: tr.track}); if (!pat || !c) return;
    const step = (abs - (cl.bar - 1) * 16) % +pat.steps;
    R.notes.forEach(n => { if (n.pattern !== cl.pattern || n.channel !== c.channel || +n.step !== step) return;
      if (+n.chance < 1 && draw(seed, 'c', abs, c.channel, n.pitch) >= +n.chance) return;
      const rat = Math.round(+n.ratchet) || 1, h1 = draw(seed, 't', abs, c.channel, n.pitch) * 2 - 1, h2 = draw(seed, 'v', abs, c.channel, n.pitch) * 2 - 1;
      for (let k = 0; k < rat; k++) out.push({channel: c.channel, clip: cl.clip, midi: c.kind === 'drum' ? null : midi(n.pitch), pitch: n.pitch, semi: +n.semi || 0,
        vel: clamp(+n.velocity * (1 + h2 * .2 * hum) * (k ? .8 : 1), .02, 1), at: (step % 2 && c.swing !== '0' ? sw : 0) + Math.max(0, h1 * .02 * hum) + k * sd / rat, hold: +n.gate * sd / rat}); }); });
  return out; }
const songRange = () => +val('song', 'loop') ? [(val('song', 'loop_from') - 1) * 16, val('song', 'loop_to') * 16] : [0, val('song', 'bars') * 16];

// ---- the live engine and the clock
let A = null; const T = {on: false, abs: 0, next: 0, timer: 0, cursor: 0, q: []};
function audio(){ if (!FEEL.sound) return null;
  if (A && A.shape !== shape()){ try { A.out.disconnect(); A.an.disconnect(); } catch (e) {} const C = A.C; A = graph(C); }
  if (!A){ try { A = graph(new (window.AudioContext || window.webkitAudioContext)()); } catch (e) { return null; } }
  if (A.C.state === 'suspended') A.C.resume(); return A; }
const clock = () => A && FEEL.sound ? A.C.currentTime : performance.now() / 1000;
function fire(abs, t){ const G = audio(); AUTO = autoAt(abs / 16 + 1);
  if (G){ const at = Math.max(G.C.currentTime, t); for (const k in AUTO) if (G.ap[k]) G.ap[k].setTargetAtTime(AUTO[k], at, .01); for (const key in G.units){ if (Object.keys(AUTO).some(k => k.indexOf(key + '|') === 0)){ const v = {}; all('params', {owner: key}).forEach(p => v[p.param] = pv(key, p.param)); G.units[key].set(v); } }
    notesAt(abs).forEach(n => playNote(G, n.channel, n.midi, n.vel, t + n.at, n.hold, n.semi)); }
  T.q.push({abs, t}); if (T.q.length > 64) T.q.shift(); }
function tick(){ const now = clock(); if (T.next < now - .5) T.next = now + .02;
  while (T.next < now + .12){ fire(T.abs, T.next); const hits = notesAt(T.abs), abs = T.abs, wait = Math.max(0, (T.next - now) * 1000);
    setTimeout(() => { if (T.on) emit('step', {abs, hits}); }, wait);
    T.next += stepDur(); T.abs++; const [a, b] = songRange(); if (T.abs >= b || T.abs < a) T.abs = a; } }
function play(from){ if (T.on) return; audio(); const [a, b] = songRange(); T.abs = from != null ? from : T.cursor; if (T.abs < a || T.abs >= b) T.abs = a; T.q = []; T.next = clock() + .06; T.on = true; T.timer = setInterval(tick, 25); tick(); emit('play'); say('Playing from bar ' + (Math.floor(T.abs / 16) + 1)); }
function stop(){ if (!T.on) return; clearInterval(T.timer); T.on = false; T.cursor = Math.floor(pos() / 16) * 16; AUTO = {}; apply(A); emit('stop'); say('Stopped at bar ' + (T.cursor / 16 + 1)); }
function pos(){ if (!T.on) return T.cursor; const now = clock(); let cur = null; for (const e of T.q) if (e.t <= now) cur = e; if (!cur) return T.q.length ? T.q[0].abs : T.cursor; return cur.abs + clamp((now - cur.t) / stepDur(), 0, 1); }
function seek(abs){ const was = T.on; if (was){ clearInterval(T.timer); T.on = false; } T.cursor = Math.max(0, Math.round(abs)); if (was){ T.on = false; play(T.cursor); } emit('seek', {abs: T.cursor}); }
function audition(channel, m, vel, dur){ const G = audio(); if (!G) return false; return playNote(G, channel, m, vel == null ? .8 : vel, G.C.currentTime + .005, dur || .4, 0); }
const MBUF = new Float32Array(512);
function meter(strip){ if (!A || !FEEL.sound) return null; const an = strip === '*' ? A.an : (A.s[strip] || {}).an; if (!an) return null; const buf = strip === '*' ? new Float32Array(an.fftSize) : MBUF; an.getFloatTimeDomainData(buf);
  let pk = 0, sq = 0; for (let i = 0; i < buf.length; i++){ const v = Math.abs(buf[i]); if (v > pk) pk = v; sq += v * v; } return {peak: pk, rms: Math.sqrt(sq / buf.length)}; }
function spectrum(){ if (!A || !FEEL.sound) return null; const d = new Uint8Array(A.an.frequencyBinCount); A.an.getByteFrequencyData(d); return {data: d, hzPerBin: A.C.sampleRate / A.an.fftSize}; }
// The song (or some bars of it, or one track of it) rendered offline through the same rows. Resolves to an AudioBuffer.
// A long render is done four bars at a time and laid end to end, each piece with its tail (echoes, the room) added
// into the next: one long offline pass gets slower and slower as its notes pile up, and pieces also give progress.
// the output guard: the song's volume dial goes above 1 to lift a quiet mix, so the very end of the chain is a soft
// ceiling. Below 0.8 it changes nothing; above, the signal bends toward 1 and never passes it. A shaper reads its input
// between -1 and 1, so the signal is halved on the way in and the curve is drawn for twice that range.
const GUARD = (() => { const N = 4097, c = new Float32Array(N), K = .8; for (let i = 0; i < N; i++){ const x = (i / (N - 1)) * 4 - 2, a = Math.abs(x); c[i] = Math.sign(x) * (a <= K ? a : K + (1 - K) * Math.tanh((a - K) / (1 - K))); } return c; })();
function renderPiece(from, to, tail, o){ const sd = stepDur(), sr = o.rate || 44100;
  const C = new OfflineAudioContext(2, Math.ceil(((to - from) * sd + tail) * sr), sr), keep = AUTO; AUTO = autoAt(from / 16 + 1); const G = graph(C, true); G.out.gain.value = o.gain == null ? .8 * (val('song', 'volume') || .85) / .85 : o.gain;   // a render follows the song's volume dial; the shipped song's .85 renders as it always did
  if (o.only) R.strips.forEach(s => { if (s.kind === 'channel' && s.strip !== o.only) G.s[s.strip].gate.gain.value = 0; });
  for (let abs = from; abs < to; abs++){ const t = (abs - from) * sd, au = autoAt(abs / 16 + 1); for (const k in au) if (G.ap[k]) G.ap[k].setValueAtTime(au[k], t);
    notesAt(abs).forEach(n => { if (!o.only || n.channel === o.only) playNote(G, n.channel, n.midi, n.vel, t + n.at, n.hold, n.semi); }); }
  AUTO = keep; return C.startRendering(); }
async function render(o){ o = o || {}; const from = ((o.fromBar || 1) - 1) * 16, to = (o.toBar || val('song', 'bars')) * 16, sd = stepDur(), sr = o.rate || 44100, tail = o.tail == null ? 2 : o.tail, PIECE = 64;
  if (to - from <= PIECE) return renderPiece(from, to, tail, o);
  const total = Math.ceil(((to - from) * sd + tail) * sr), L = new Float32Array(total), Rr = new Float32Array(total);
  for (let a = from; a < to; a += PIECE){ const b = Math.min(to, a + PIECE), buf = await renderPiece(a, b, Math.max(tail, 3), o), at = Math.round((a - from) * sd * sr), l = buf.getChannelData(0), r = buf.getChannelData(1), n = Math.min(l.length, total - at);
    for (let i = 0; i < n; i++){ L[at + i] += l[i]; Rr[at + i] += r[i]; } if (o.progress) o.progress((b - from) / (to - from), {fromBar: a / 16 + 1, toBar: b / 16, L, R: Rr, rate: sr}); }
  const out = new AudioBuffer({length: total, numberOfChannels: 2, sampleRate: sr}); out.getChannelData(0).set(L); out.getChannelData(1).set(Rr); return out; }
const engine = {apply: () => { if (A && A.shape !== shape() && FEEL.sound) audio(); else apply(A); }, units: UNITS};

// ------------------------------------------------------------------ files: every table as CSV, and the song as WAV
const q = v => /[",\n]/.test(v) ? '"' + String(v).replace(/"/g, '""') + '"' : String(v);
const toCSV = t => [COLS[t].join(',')].concat(R[t].map(r => COLS[t].map(c => q(r[c] == null ? '' : r[c])).join(','))).join('\n') + '\n';
const editsCSV = (all = false) => (all ? 'state,' : '') + 'n,time,label,table,key,column,before,after\n' + H.groups.slice(0, all ? H.groups.length : H.head).map((g, i) => g.ops.map(o => { const cols = o.a && o.b ? COLS[o.t].filter(c => o.a[c] !== o.b[c]) : ['(row)'];
  return cols.map(c => [...(all ? [i < H.head ? 'applied' : 'redo'] : []), i + 1, g.time, g.label, o.t, o.k, c, o.b ? (c === '(row)' ? 'present' : o.b[c]) : '', o.a ? (c === '(row)' ? 'present' : o.a[c]) : ''].map(q).join(',')).join('\n'); }).join('\n')).filter(Boolean).join('\n') + '\n';
function download(name, data, type){ const a = h('a', {href: URL.createObjectURL(new Blob([data], {type})), download: name}); document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); }
function wavOf(buf){ const n = buf.length, L = buf.getChannelData(0), Rr = buf.numberOfChannels > 1 ? buf.getChannelData(1) : L, dv = new DataView(new ArrayBuffer(44 + n * 4)); let pk = 0; for (let i = 0; i < n; i++) pk = Math.max(pk, Math.abs(L[i]), Math.abs(Rr[i])); const k = pk > .89 ? .89 / pk : 1;
  const w = (o, s) => { for (let i = 0; i < s.length; i++) dv.setUint8(o + i, s.charCodeAt(i)); };
  w(0, 'RIFF'); dv.setUint32(4, 36 + n * 4, true); w(8, 'WAVEfmt '); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 2, true); dv.setUint32(24, buf.sampleRate, true); dv.setUint32(28, buf.sampleRate * 4, true); dv.setUint16(32, 4, true); dv.setUint16(34, 16, true); w(36, 'data'); dv.setUint32(40, n * 4, true);
  for (let i = 0; i < n; i++){ dv.setInt16(44 + i * 4, clamp(L[i] * k, -1, 1) * 32767, true); dv.setInt16(46 + i * 4, clamp(Rr[i] * k, -1, 1) * 32767, true); } return dv.buffer; }

// ------------------------------------------------------------------ shared pieces: toast, lens, menu, controls, charts
let toastT = 0;
function toast(t){ const el = document.querySelector('.lf-toast'); if (!el) return; el.textContent = t; el.hidden = false; clearTimeout(toastT); toastT = setTimeout(() => { el.hidden = true; }, 3200); say(t); }
// The row lens: whatever you point at, focus or drag, the footer shows the row behind it, as it changes.
function lens(o){ const el = document.querySelector('.lf-lens'); if (!el) return; while (el.firstChild) el.removeChild(el.firstChild);
  if (!o){ el.appendChild(h('span.lf-lens-idle', {text: 'Point at anything to see the row behind it'})); return; }
  el.appendChild(h('b', {text: o.table})); el.appendChild(h('span', {text: o.key})); if (o.col) el.appendChild(h('span.lf-lens-v', {}, h('i', {text: o.col + ' = '}), String(o.value))); if (o.note) el.appendChild(h('span.lf-lens-n', {text: o.note})); }
// the context menu: {head, items: [{t, run, off, why, tick, hint} | '-']}; arrows, Enter, Esc; focus goes back where it was
function menu(x, y, spec){ closeMenu(); const back = document.activeElement, m = h('div.lf-menu', {role: 'menu', 'aria-label': spec.head || 'Menu'});
  if (spec.head) m.appendChild(h('div.lf-menu-h', {text: spec.head}));
  spec.items.forEach(it => { if (it === '-'){ m.appendChild(h('hr')); return; } if (!it) return;
    m.appendChild(h('button', {type: 'button', role: it.tick != null ? 'menuitemcheckbox' : 'menuitem', 'aria-checked': it.tick != null ? String(!!it.tick) : null, tabindex: -1, 'aria-disabled': it.off ? 'true' : null, title: it.off ? it.why : null,
      onclick: () => { if (it.off){ toast(it.why || 'Not available here'); return; } closeMenu(); it.run(); }}, h('span', {text: (it.tick ? '✓ ' : '') + it.t}), it.hint ? h('small', {text: it.hint}) : null)); });
  document.body.appendChild(m); const r = m.getBoundingClientRect(); m.style.left = clamp(x, 4, innerWidth - r.width - 4) + 'px'; m.style.top = clamp(y, 4, innerHeight - r.height - 4) + 'px';
  const items = () => [...m.querySelectorAll('button')]; (items()[0] || m).focus(); FEEL.play('open');
  m.addEventListener('keydown', e => { const its = items(), i = its.indexOf(document.activeElement);
    if (e.key === 'ArrowDown'){ e.preventDefault(); its[(i + 1) % its.length].focus(); } else if (e.key === 'ArrowUp'){ e.preventDefault(); its[(i - 1 + its.length) % its.length].focus(); }
    else if (e.key === 'Home'){ e.preventDefault(); its[0].focus(); } else if (e.key === 'End'){ e.preventDefault(); its[its.length - 1].focus(); }
    else if (e.key === 'Escape' || e.key === 'Tab'){ e.preventDefault(); closeMenu(); } e.stopPropagation(); });
  m._back = back; setTimeout(() => document.addEventListener('pointerdown', outside, true), 0); return m; }
function outside(e){ const m = document.querySelector('.lf-menu'); if (m && !m.contains(e.target)) closeMenu(); }
function closeMenu(){ const m = document.querySelector('.lf-menu'); if (!m) return; document.removeEventListener('pointerdown', outside, true); m.remove(); if (m._back && m._back.isConnected) m._back.focus(); }
// right-click, the menu key and Shift+F10 all open the same menu for an element
function menuOn(el, make){ el.addEventListener('contextmenu', e => { const spec = make(e); if (!spec) return; e.preventDefault(); e.stopPropagation(); menu(e.clientX, e.clientY, spec); });
  el.addEventListener('keydown', e => { if (e.key === 'ContextMenu' || (e.key === 'F10' && e.shiftKey)){ const spec = make(e); if (!spec) return; e.preventDefault(); e.stopPropagation(); const r = (e.target.closest('[tabindex]') || el).getBoundingClientRect(); menu(r.left + 8, r.bottom - 4, spec); } }); }

// ---- controls: a control row picks a shared block (semantic-layer/ux/blocks: dial, slider, select, number) and this
// binds it to the dial's value. The block does the drawing, dragging and keys; the studio says where the value lives.
const LIVE = [], BK = window.BLOCKS;
const fmtVal = (c, v) => BK.fmt(c, v), toNorm = (c, v) => BK.toNorm(c, v), fromNorm = (c, n) => BK.fromNorm(c, n);
function control(c, owner, opts){ opts = opts || {};
  const name = (opts.who ? opts.who + ' ' : '') + c.label.toLowerCase(), get = () => val(owner, c.param), w = () => where(owner, c.param);
  const show = () => lens({table: w().table, key: w().key, col: w().col, value: fmtVal(c, get()), note: (AUTO[owner + '|' + c.param] != null ? 'automation is riding this' : '')});
  const el = BK.make(Object.assign({}, c, {name, prefix: 'lf'}), {get, set: v => setVal(owner, c.param, v), begin, live: () => live([w().table]), commit, cancel: () => { pending = null; }, reset: () => shippedVal(owner, c.param), show, cue: n => FEEL.play(n)});
  el.dataset.owner = owner; el.dataset.param = c.param; LIVE.push({el, paint: el.bkPaint}); return el; }
// every control row of a panel (and section) for one owner, in order
function controls(panel, section, owner, opts){ return R.controls.filter(c => c.panel === panel && (section == null || c.section === section)).sort((a, b) => a.order - b.order).map(c => control(c, owner, opts)); }
function repaintControls(){ for (let i = LIVE.length - 1; i >= 0; i--){ if (!LIVE[i].el.isConnected) LIVE.splice(i, 1); else LIVE[i].paint(); } }
on('change', repaintControls); on('live', repaintControls);

// ---- charts: Studio's chart engine (DViz) on plain rows. A refusal is shown in words and kept (LOFT.refusals) as a
// finding. This is the stress test: the studio asks the engine for what a music studio needs and writes down each "no".
const refusals = [];
function chart(el, rows, frame, spec, ctx){ const DV = window.DViz; while (el.firstChild) el.removeChild(el.firstChild);
  const no = why => { refusals.push({mark: spec.mark, why, at: new Date().toISOString()}); el.appendChild(h('p.lf-refused', {}, h('b', {text: 'The chart engine said no: '}), why)); emit('refused', {mark: spec.mark, why}); return {refused: why}; };
  if (!DV) return no('Studio\'s chart engine is not on this page');
  let res; try { const F = DV.fromRows(rows, frame); res = DV.render(F, spec, Object.assign({width: el.clientWidth || 640, height: 240, anim: !calm()}, ctx || {})); } catch (e) { return no('it threw: ' + e.message); }
  if (res.refused) return no(res.refused);
  const doc = new DOMParser().parseFromString('<div>' + res.html + '</div>', 'text/html'); // the engine hands back markup; parse it, don't innerHTML it
  [...doc.body.firstChild.childNodes].forEach(n => el.appendChild(document.importNode(n, true)));
  try { DV.wire(el, res, (ctx && ctx.wire) || {}); } catch (e) {} return res; }

// what is selected, shared by every view: {track, clip, strip, instrument, pattern, sample}. select() tells the others.
const sel = {track: null, clip: null, strip: null, instrument: null, pattern: null, sample: null};
function select(kind, id){ if (sel[kind] === id) return; sel[kind] = id; if (kind === 'track' && id){ sel.strip = id; const i = find('instruments', {channel: id}); if (i) sel.instrument = i.instrument; } emit('select', {kind, id}); }

// ------------------------------------------------------------------ the page: panels are rows; views register a draw
const VIEWS = {}, DRAWN = {};
function view(id, draw){ VIEWS[id] = draw; if (document.readyState !== 'loading' && document.querySelector('.lf-app[data-ready]')) openPanel(id, true); }
const panelEl = id => document.querySelector('#lf-' + id + ' .lf-panel-b');
function drawPanel(id){ const body = panelEl(id), f = VIEWS[id]; if (!body || body.closest('[hidden]')) return; if (!f){ if (!body.firstChild) body.appendChild(h('p.lf-hint', {text: 'This panel is not built yet.'})); return; }
  if (!DRAWN[id]){ while (body.firstChild) body.removeChild(body.firstChild); OWNER = id; try { DRAWN[id] = f(body) || {}; } finally { OWNER = null; } } }
let dockTab = null;
// the main area holds one panel, the first by order. Any other panel whose row says main is tabbed below with the dock's
const AT = {}, spot = p => AT[p.panel] || p.area;
function openPanel(id, quiet){ const p = find('panels', {panel: id}); if (!p) return;
  if (spot(p) === 'dock' && !HOST[id]){ dockTab = id; document.querySelectorAll('.lf-dock [data-panel]').forEach(s => { s.hidden = s.dataset.panel !== id; }); document.querySelectorAll('.lf-tabs [role=tab]').forEach(b => { const onb = b.dataset.tab === id; b.setAttribute('aria-selected', String(onb)); b.tabIndex = onb ? 0 : -1; }); try { localStorage.setItem(KEYSTORE + '-tab', id); } catch (e) {} if (!quiet) FEEL.play('tab'); }
  drawPanel(id); if (DRAWN[id] && DRAWN[id].show) DRAWN[id].show(); emit('panel', {panel: id}); }
function badge(p){ const ts = p.tables ? p.tables.split('|') : []; if (!ts.length) return null; const b = h('button.lf-badge', {type: 'button', title: 'Drawn from ' + ts.join(', ') + '. Press to see those rows', onclick: () => { openPanel('rows'); emit('showtable', {table: ts[0]}); }});
  const paint = () => { b.textContent = ts.reduce((n, t) => n + (R[t] || []).length, 0) + ' rows'; }; paint(); on('change', paint); return b; }
// the shell is drawn from the panels rows, and again whenever they change: a panel is a row, so a studio with no music
// panels is a plain workspace, and adding the rows adds the panels. A section is made once and kept, so a view draws once.
const SECS = {}, HOST = {}; let panelSig = null;   // HOST: panel id -> an element of another page that holds that panel (see mount)
function layout(){ const app = document.querySelector('.lf-app'), areas = {left: app.querySelector('.lf-left'), main: app.querySelector('.lf-main'), dock: app.querySelector('.lf-dock')}, tabs = app.querySelector('.lf-tabs');
  const plain = !R.sounds.length, logo = app.querySelector('header .logo'); app.classList.toggle('lf-plain', plain); if (logo && logo.dataset.plain !== String(plain)){ logo.dataset.plain = String(plain); logo.firstChild.nodeValue = plain ? 'A plain studio ' : 'Groovy '; logo.querySelector('small').textContent = plain ? 'a workspace made of rows' : 'a music studio made of rows'; }
  const hosted = app.classList.contains('lf-hosted'), ps = R.panels.filter(p => areas[p.area] && (!hosted || HOST[p.panel])).sort((a, b) => a.order - b.order), sig = ps.map(p => [p.panel, p.area, p.order, p.title, p.key].join(':')).join('|') + (hosted ? '|' + Object.keys(HOST).join() : ''); if (sig === panelSig) return; panelSig = sig;
  { const first = ps.find(p => p.area === 'main'); Object.keys(AT).forEach(k => delete AT[k]); ps.forEach(p => { if (p.area === 'main' && p !== first) AT[p.panel] = 'dock'; }); }
  Object.keys(SECS).forEach(id => { if (SECS[id].parentNode && SECS[id].parentNode.classList.contains('lf-host')) SECS[id].remove(); });
  [areas.left, areas.main, areas.dock, tabs].forEach(el => { while (el.firstChild) el.removeChild(el.firstChild); });
  const back = ps.some(p => DRAWN[p.panel] && !SHOWN.has(p.panel)); SHOWN.clear(); ps.forEach(p => SHOWN.add(p.panel));
  ps.forEach(p => { const sec = SECS[p.panel] || (SECS[p.panel] = h('section.lf-panel', {'data-panel': p.panel, 'aria-label': p.title, id: 'lf-' + p.panel}, h('div.lf-panel-h', {}, h('h2', {text: p.title}), h('span.lf-panel-about', {text: p.about}), badge(p)), h('div.lf-panel-b')));
    if (HOST[p.panel]){ sec.removeAttribute('role'); sec.hidden = false; HOST[p.panel].classList.add('lf-host'); HOST[p.panel].appendChild(sec); return; }
    if (spot(p) === 'dock'){ sec.setAttribute('role', 'tabpanel'); sec.hidden = true; tabs.appendChild(h('button', {type: 'button', role: 'tab', 'data-tab': p.panel, 'aria-controls': 'lf-' + p.panel, 'aria-selected': 'false', tabindex: -1, title: p.about + ' (Alt+' + p.key.toUpperCase() + ')', onclick: () => openPanel(p.panel)}, p.title)); }
    else { sec.removeAttribute('role'); sec.hidden = false; }
    areas[spot(p)].appendChild(sec); });
  app.classList.toggle('lf-nodock', !ps.some(p => spot(p) === 'dock'));
  ps.forEach(p => { if (spot(p) !== 'dock' || HOST[p.panel]) openPanel(p.panel, true); });
  const dock = ps.filter(p => spot(p) === 'dock' && !HOST[p.panel]); if (dock.length) openPanel(dock.some(p => p.panel === dockTab) ? dockTab : dock[0].panel, true);
  if (back) emit('change', {tables: new Set(Object.keys(COLS)), label: 'The panels changed'});   // a panel that was out comes back to a studio it has not seen
  emit('resize'); }
// another page can hold the panels: mount(id, el) puts that panel (or 'transport') in el, and unmount takes it out.
// In a hosted page (.lf-app.lf-hosted) only mounted panels are drawn; the host decides which, and when.
function mount(id, el){ if (id === 'transport'){ const tp = document.querySelector('.lf-transport'); if (tp && el){ el.classList.add('lf-host-bar'); el.appendChild(tp); } return; } HOST[id] = el; if (document.querySelector('.lf-app[data-ready]')) layout(); }
function unmount(id){ delete HOST[id]; if (document.querySelector('.lf-app[data-ready]')) layout(); }
function boot(){ const app = document.querySelector('.lf-app'); if (!app) return; restore();
  const areas = {left: app.querySelector('.lf-left'), main: app.querySelector('.lf-main'), dock: app.querySelector('.lf-dock')}, tabs = app.querySelector('.lf-tabs');
  tabs.addEventListener('keydown', e => { const bs = [...tabs.querySelectorAll('[role=tab]')], i = bs.indexOf(document.activeElement); if (i < 0) return; const j = e.key === 'ArrowRight' ? (i + 1) % bs.length : e.key === 'ArrowLeft' ? (i - 1 + bs.length) % bs.length : e.key === 'Home' ? 0 : e.key === 'End' ? bs.length - 1 : -1; if (j >= 0){ e.preventDefault(); bs[j].focus(); bs[j].click(); } });
  // transport: Play, position, the song's dials (control rows of panel "song"), undo, redo, files
  const tp = app.querySelector('.lf-transport'), playB = h('button.lf-play', {type: 'button', 'aria-pressed': 'false', title: 'Play or stop (Space)', onclick: () => (T.on ? stop() : play())}, '▶ Play'), posEl = h('span.lf-pos', {'aria-live': 'off'});
  tp.appendChild(playB); tp.appendChild(h('button', {type: 'button', title: 'Back to bar 1 (Home)', 'aria-label': 'Back to the start', onclick: () => seek(0)}, '⏮')); tp.appendChild(posEl);
  const loopB = h('button.lf-loop', {type: 'button', 'aria-pressed': 'false', title: 'Loop the bars marked on the ruler (L)', onclick: () => edit(+val('song', 'loop') ? 'Loop off' : 'Loop on', () => setVal('song', 'loop', +val('song', 'loop') ? 0 : 1))}, '⟲ Loop'); tp.appendChild(loopB);
  controls('song', null, 'song', {who: 'Song'}).forEach(c => tp.appendChild(c));
  tp.appendChild(h('button', {type: 'button', title: 'Undo (Ctrl+Z)', 'aria-label': 'Undo', onclick: undo}, '↶')); tp.appendChild(h('button', {type: 'button', title: 'Redo (Ctrl+Shift+Z)', 'aria-label': 'Redo', onclick: redo}, '↷'));
  tp.appendChild(h('button', {type: 'button', 'aria-haspopup': 'menu', title: 'Save the rows or the sound', onclick: e => { const r = e.currentTarget.getBoundingClientRect(); menu(r.left, r.bottom + 4, {head: 'Files', items: [
    {t: 'Every table as CSV', hint: Object.keys(COLS).length + ' tables in one file', run: () => download('groovy-studio-rows.csv', Object.keys(COLS).map(t => '# ' + t + '\n' + toCSV(t)).join('\n'), 'text/csv')},
    {t: 'My edits as CSV', hint: H.head + ' so far', off: !H.head, why: 'You have not changed anything yet', run: () => download('groovy-studio-edits.csv', editsCSV(), 'text/csv')},
    {t: 'History including redo as CSV', hint: H.groups.length - H.head + ' to redo', off: !H.groups.length, why: 'No history yet', run: () => download('groovy-studio-history.csv', editsCSV(true), 'text/csv')},
    {t: 'The song as WAV', hint: 'rendered from the rows', run: () => { toast('Rendering the song…'); const p = render().then(b => { download('groovy-studio.wav', wavOf(b), 'audio/wav'); toast('Saved the song as a WAV file'); FEEL.play('done'); }); if (FEEL.track) FEEL.track(p); }},
    '-', {t: 'Back to the shipped song', off: !H.groups.length, why: 'It is the shipped song already', run: () => { reset(); toast('Back to the shipped song'); }}]}); }}, 'Files ▾'));
  const quiet = app.querySelector('.lf-quiet'), paintT = () => { playB.setAttribute('aria-pressed', String(T.on)); playB.textContent = T.on ? '■ Stop' : '▶ Play'; loopB.setAttribute('aria-pressed', String(!!+val('song', 'loop'))); if (quiet) quiet.hidden = FEEL.sound; };
  on('play', paintT); on('stop', paintT); on('change', paintT);
  if (quiet) quiet.querySelector('button').addEventListener('click', () => { FEEL.setSound(true); paintT(); });
  let lastSound = FEEL.sound;
  const frame = () => { const p = pos(), bar = Math.floor(p / 16) + 1, beat = Math.floor(p % 16 / 4) + 1; posEl.textContent = 'Bar ' + bar + ' · beat ' + beat + ' of ' + val('song', 'bars') + ' bars';
    if (FEEL.sound !== lastSound){ lastSound = FEEL.sound; paintT(); if (T.on){ const at = Math.floor(p); clearInterval(T.timer); T.on = false; play(at); } }
    emit('frame', {pos: p, on: T.on}); requestAnimationFrame(frame); }; requestAnimationFrame(frame);
  on('step', d => { if (d.abs % 4 === 0 && !calm()){ playB.classList.remove('lf-beat'); void playB.offsetWidth; playB.classList.add('lf-beat'); } });
  document.addEventListener('keydown', e => { if (app.classList.contains('lf-hosted') && !(e.target.closest && e.target.closest('.lf-panel, .lf-transport, .pb-bar'))) return; const tag = (e.target.tagName || '').toLowerCase(), typing = tag === 'input' || tag === 'select' || tag === 'textarea';
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z'){ e.preventDefault(); e.shiftKey ? redo() : undo(); return; } if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y'){ e.preventDefault(); redo(); return; }
    if (e.altKey && !e.ctrlKey){ const p = R.panels.find(x => x.key === e.key.toLowerCase()); if (p){ e.preventDefault(); openPanel(p.panel); const s = document.getElementById('lf-' + p.panel); if (s){ s.tabIndex = -1; s.focus(); } return; } }
    if (typing || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === ' ' && tag !== 'button' && e.target.getAttribute('role') !== 'tab'){ e.preventDefault(); T.on ? stop() : play(); } else if (e.key === 'l' || e.key === 'L') loopB.click(); else if (e.key === '?'){ const d = document.querySelector('.lf-keys'); if (d && d.showModal) d.showModal(); } });
  const kd = document.querySelector('.lf-keys'); if (kd) kd.querySelector('[data-close]').addEventListener('click', () => kd.close());
  const hb = app.querySelector('[data-act=keys]'); if (hb) hb.addEventListener('click', () => kd.showModal());
  // the dock's height: a grip between the arrangement and the dock (drag, or arrows on the grip)
  const grip = app.querySelector('.lf-grip'), setH = v => { const px = clamp(v, 160, innerHeight - 220); app.style.setProperty('--dock-h', px + 'px'); grip.setAttribute('aria-valuenow', Math.round(px)); try { localStorage.setItem(KEYSTORE + '-dock', String(px)); } catch (e) {} emit('resize'); };
  if (grip){ let gy = null; grip.addEventListener('pointerdown', e => { gy = {y: e.clientY, h: app.querySelector('.lf-dockwrap').getBoundingClientRect().height}; grip.setPointerCapture(e.pointerId); }); grip.addEventListener('pointermove', e => { if (gy) setH(gy.h + gy.y - e.clientY); }); grip.addEventListener('pointerup', () => { gy = null; });
    grip.addEventListener('keydown', e => { const hh = app.querySelector('.lf-dockwrap').getBoundingClientRect().height; if (e.key === 'ArrowUp'){ e.preventDefault(); setH(hh + 24); } else if (e.key === 'ArrowDown'){ e.preventDefault(); setH(hh - 24); } });
    grip.addEventListener('dblclick', () => { app.style.removeProperty('--dock-h'); emit('resize'); }); const sv = +localStorage.getItem(KEYSTORE + '-dock'); if (sv) setH(sv); }
  const lb = app.querySelector('[data-act=browser]'); if (lb) lb.addEventListener('click', () => { const off = app.classList.toggle('lf-noleft'); lb.setAttribute('aria-pressed', String(!off)); emit('resize'); });
  window.addEventListener('resize', () => emit('resize'));
  lens(null); app.setAttribute('data-ready', ''); paintT();
  try { dockTab = localStorage.getItem(KEYSTORE + '-tab'); } catch (e) {}
  (LS.change = LS.change || []).unshift(layout); layout();   // first in line, so a view hears a change only once the shell says it is in
  emit('ready');
}

// ---- two panels the core draws itself: every table as it stands, and the findings
view('rows', body => { let cur = 'clips';
  const pick = h('select', {'aria-label': 'Table', onchange: () => { cur = pick.value; paint(); }}), info = h('span.lf-hint'), wrap = h('div.lf-tablewrap'), hist = h('div.lf-hist');
  body.appendChild(h('div.lf-bar', {}, h('label', {}, 'Table ', pick), info)); body.appendChild(h('div.lf-rows2', {}, wrap, hist));
  function paint(){ if (!R[cur].length && !R.sounds.length) cur = 'panels'; while (pick.firstChild) pick.removeChild(pick.firstChild); Object.keys(COLS).forEach(t => pick.appendChild(h('option', {value: t, text: t + ' (' + R[t].length + ')'}))); pick.value = cur;
    const changed = new Set(H.groups.slice(0, H.head).flatMap(g => g.ops.filter(o => o.t === cur).map(o => o.k))), rows = R[cur], cap = 400;
    info.textContent = rows.length + ' rows, ' + COLS[cur].length + ' columns' + (changed.size ? ', ' + changed.size + ' changed by you (marked)' : '') + (rows.length > cap ? '. Showing the first ' + cap : '');
    while (wrap.firstChild) wrap.removeChild(wrap.firstChild);
    wrap.appendChild(h('table.lf-table', {}, h('thead', {}, h('tr', {}, COLS[cur].map(c => h('th', {scope: 'col', text: c})))), h('tbody', {}, rows.slice(0, cap).map(r => h('tr', {class: KEYS[cur] && changed.has(keyOf(cur, r)) ? 'lf-changed' : null}, COLS[cur].map(c => h('td', {text: r[c]})))))));
    while (hist.firstChild) hist.removeChild(hist.firstChild); hist.appendChild(h('h3', {text: 'Your edits (' + H.head + ')'}));
    if (!H.head) hist.appendChild(h('p.lf-hint', {text: 'Nothing yet. Every change you make lands here as rows, and Undo walks them back.'}));
    hist.appendChild(h('ol', {}, H.groups.slice(0, H.head).reverse().slice(0, 60).map(g => h('li', {}, h('b', {text: g.label}), h('small', {text: ' ' + g.ops.length + (g.ops.length === 1 ? ' row in ' : ' rows in ') + [...new Set(g.ops.map(o => o.t))].join(', ')}))))); }
  paint(); on('change', paint); on('showtable', d => { if (COLS[d.table]){ cur = d.table; paint(); } }); return {}; });
view('findings', body => { const sev = {gap: 'Missing', break: 'Broke', rough: 'Rough', held: 'Held up', closed: 'Closed since'};
  body.appendChild(h('p.lf-hint', {text: 'Building a music studio from rows asks things of DERPYBase that dashboards never did. Each row here is one ask, what we got, and what the studio does instead. Findings are data: findings.csv.'}));
  const live = h('div.lf-livefind'); body.appendChild(live);
  body.appendChild(h('div.lf-tablewrap', {}, h('table.lf-table.lf-find', {}, h('thead', {}, h('tr', {}, ['', 'Piece', 'We asked for', 'What we got', 'What the studio does instead'].map(c => h('th', {scope: 'col', text: c})))),
    h('tbody', {}, R.findings.map(f => h('tr', {'data-sev': f.severity}, h('td', {}, h('span.lf-sev', {text: sev[f.severity] || f.severity})), h('td', {text: f.piece}), h('td', {text: f.asked}), h('td', {text: f.got}), h('td', {text: f.workaround})))))));
  const paint = () => { while (live.firstChild) live.removeChild(live.firstChild); if (!refusals.length) return; const seen = new Map(); refusals.forEach(r => seen.set(r.mark + '|' + r.why, r));
    live.appendChild(h('h3', {text: 'Said no on this page, just now (' + seen.size + ')'})); live.appendChild(h('ul', {}, [...seen.values()].map(r => h('li', {}, h('b', {text: r.mark + ': '}), r.why)))); };
  paint(); on('refused', paint); return {show: paint}; });

Object.assign(LOFT, {h, on, emit, midi, nameOf, hzOf, clamp, say, calm, draw, COLS, KEYS, SHIPPED, find, all, keyOf, problems, begin, live, commit, edit, undo, redo, reset, load, history: H,
  val, setVal, where, stepDur, notesAt, autoAt, songRange, play, stop, pos, seek, audition, meter, spectrum, render, wave, WSR, wavOf, download, toCSV, editsCSV, engine, toNorm, fromNorm, dragging: null,
  sel, select, mount, unmount, propose, changing: () => (pending ? diff(JSON.parse(pending), R) : []), toast, lens, menu, menuOn, closeMenu, control, controls, fmtVal, chart, refusals, view, openPanel, panelEl});
// live values (the rows object is replaced when an edit is refused, so these must be read through, never copied)
Object.defineProperties(LOFT, {R: {get: () => R, enumerable: true}, playing: {get: () => T.on, enumerable: true}, graph: {get: () => A, enumerable: true}, auto: {get: () => AUTO, enumerable: true}});
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
