// ---- Journey Studio: patient journeys whose controls are read from the journeys layer rows. ----
(() => {
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const el = (t, c, h) => { const e = document.createElement(t); if (c) e.className = c; if (h !== undefined) e.innerHTML = h; return e; };
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t;
const ease = t => 1 - Math.pow(1 - clamp(t, 0, 1), 3);
const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const H = new URLSearchParams(location.hash.slice(1));
const body = document.body;
const hex = h => { h = h.replace('#', ''); if (h.length === 3) h = h.replace(/./g, c => c + c); const n = parseInt(h, 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };
const rgbCss = c => `rgb(${c[0] * 255 | 0},${c[1] * 255 | 0},${c[2] * 255 | 0})`;
const fmtMoney = v => v >= 1e6 ? '$' + (v / 1e6).toFixed(1) + 'M' : v >= 1e3 ? '$' + (v / 1e3).toFixed(v >= 1e4 ? 0 : 1) + 'k' : '$' + Math.round(v);
const fmtNum = v => Math.round(v).toLocaleString('en-US');

// ===== 1. The layer =====
const S = k => (L.get('setting:' + k) || {}).value;
const W0 = +S('width') || 1000, H0 = +S('height') || 560;
const layers = L.all('layer');
const fields = L.all('field').map(f => ({ ...f, name: f.id.slice(6), lays: L.layerOf(f) }));
const FIELD = Object.fromEntries(fields.map(f => [f.id, f]));
const bands = L.all('band');
const zones = L.all('zone').map((z, i) => ({ ...z, i, key: z.id.slice(5), band: L.get(z.in), stage: L.get(z.at_stage) }));
const ZI = Object.fromEntries(zones.map(z => [z.key, z.i]));
const colormodes = L.all('colormode'), sizemodes = L.all('sizemode'), focuses = L.all('focus');
const cats = L.all('cat');
const clocks = L.all('clock');
const kpis = L.all('kpi');
const ER_BAND = 'band:er', HOSP_BAND = 'band:hosp';
const GEN = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
const GEN_DARK = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'];
$('#rowcount').textContent = L.rows.toLocaleString() + ' rows · ' + fields.length + ' fields';

// ===== 2. The patients =====
const items = DATA.items.map(([id, lead, start, path, a, st, al], i) => {
  const p = path.map(([z, t]) => ({ z: ZI[z], t }));
  const it = { i, id, lead: !!lead, start, p, a, st, al };
  const zs = new Set(path.map(x => x[0]));
  it.admitted = zs.has('ward') || zs.has('icu');
  it.retT = [];                                 // times (relative) of each return to an ER door
  let seen = false;
  for (let k = 1; k < p.length; k++) {
    const z = zones[p[k].z];
    if (z.return_door && seen && !zones[p[k - 1].z].return_door) it.retT.push(p[k].t);
    if (z.band && z.band.id === ER_BAND) seen = true;
  }
  const last = path[path.length - 1][0];
  it.outcome = it.retT.length ? 'back' : (last !== 'home' && !(a.channel === 'Nursing facility' && last === 'snf')) ? 'lower'
    : a.waited_until_left != null ? 'lwbs' : it.admitted ? 'adm' : a.seen_er ? 'erhome' : 'noer';
  return it;
});
const N = items.length;
const seriesAt = (s, t, linear) => {
  if (t <= s[0][0]) return s[0][1];
  for (let k = s.length - 1; k >= 0; k--) if (s[k][0] <= t) {
    if (!linear || k === s.length - 1) return s[k][1];
    const [t0, v0] = s[k], [t1, v1] = s[k + 1]; return v0 + (v1 - v0) * (t - t0) / Math.max(1e-6, t1 - t0);
  }
  return s[0][1];
};
const zoneAt = (it, t) => { const p = it.p; let k = 0; while (k + 1 < p.length && p[k + 1].t <= t) k++; return k; };

// value of a field for a patient at clock time t (relative). Series fields (status, allowed) change with time.
function val(it, f, t) {
  if (f.name === 'status') return seriesAt(it.st, t, false);
  if (f.name === 'allowed') return seriesAt(it.al, t, true);
  return it.a[f.name];
}
// distinct values, counted once per field (for accepts + generated colours)
const distinct = {};
for (const f of fields) {
  if (f.series) { distinct[f.id] = null; continue; }
  const m = new Map(); for (const it of items) { const v = it.a[f.name]; if (v === '' || v == null) continue; m.set(v, (m.get(v) || 0) + 1); }
  distinct[f.id] = m;
}
const isNum = f => ['integer', 'decimal'].includes(f.type) || f.role === 'measure';
const nValues = f => {
  if (f.series) return f.name === 'status' ? cats.filter(c => c.in === 'colormode:status').length : Infinity;
  return distinct[f.id].size;
};

// ===== 3. Encodings: what each socket accepts is read from the rows =====
const SOCKETS = [
  { key: 'color', label: 'Colour', glyph: '◐', rel: 'colors_by' },
  { key: 'size', label: 'Size', glyph: '⬤', rel: 'sizes_by' },
  { key: 'ring', label: 'Ring', glyph: '◯', rel: 'rings_by' },
  { key: 'lanes', label: 'Lanes', glyph: '⫼', rel: null },
  { key: 'show', label: 'Show', glyph: '◉', rel: null },
];
function modeFor(f) { return colormodes.find(m => m.colors_by === f.id); }
function sizeModeFor(f) { return sizemodes.find(m => m.sizes_by === f.id); }
function accepts(sock, f) {
  if (!f) return { ok: false, why: '' };
  if (sock === 'show') return f.kind === 'focus' ? { ok: true, why: 'Shows: ' + f.label } : { ok: false, why: 'Show takes a focus row (Came back, Admitted…), not a field' };
  if (f.kind !== 'field') return { ok: false, why: f.label + ' is a focus row: drop it on Show' };
  const n = nValues(f), name = f.label;
  if (sock === 'color') {
    const m = modeFor(f);
    if (m) return { ok: true, why: 'Colour mode row ' + m.id + ' · ' + (m.ramp ? 'ramp' : cats.filter(c => c.in === m.id).length + ' value rows'), rows: true };
    if (f.series) return { ok: false, why: name + ' changes over time and has no colour mode row' };
    if (isNum(f) && f.type !== 'flag') return { ok: true, why: 'No colour rows yet: a generated light-to-dark ramp' };
    if (n > 8) return { ok: false, why: name + ' has ' + n + ' values; colour can tell about 8 apart. Try Find.' };
    return { ok: true, why: 'No colour rows yet: ' + n + ' generated colours from a validated palette' };
  }
  if (sock === 'size') {
    const m = sizeModeFor(f);
    if (m) return { ok: true, why: 'Size mode row ' + m.id, rows: true };
    if (!isNum(f) || f.type === 'flag') return { ok: false, why: 'Size needs a measure; ' + name + ' is a ' + (f.role || 'dim') };
    return { ok: true, why: 'No size rows yet: generated square-root scale' + (f.unit ? ' in ' + f.unit : '') };
  }
  if (sock === 'ring') {
    if (isNum(f) && f.type !== 'integer') return { ok: false, why: 'A ring shows a mix of values; ' + name + ' is a measure' };
    const m = modeFor(f); if (m && !m.ramp) return { ok: true, why: 'Ring by colour mode row ' + m.id, rows: true };
    if (n > 8 || f.series) return { ok: false, why: name + (f.series ? ' changes over time' : ' has ' + n + ' values') + '; a ring can show up to 8' };
    return { ok: true, why: 'Generated colours for ' + n + ' values' };
  }
  if (sock === 'lanes') {
    if (f.series) return { ok: false, why: name + ' changes over time; lanes need a fixed value per patient' };
    if (isNum(f) && f.type !== 'integer' || n > 7) return { ok: false, why: name + ' has ' + (n === Infinity ? 'too many' : n) + ' values; lanes need 7 or fewer' };
    if (n < 2) return { ok: false, why: name + ' has only one value' };
    return { ok: true, why: n + ' lanes, one per value' + (modeFor(f) ? ', ordered by its value rows' : ', biggest first') };
  }
  return { ok: false, why: '' };
}
const enc = { color: null, size: null, ring: null, lanes: null, show: 'focus:all' };
const initial = {
  color: FIELD[H.get('c') ? 'field:' + H.get('c') : (L.get('colormode:' + S('default_color')) || {}).colors_by] || FIELD['field:status'],
  size: H.get('s') === '' ? null : FIELD[H.get('s') ? 'field:' + H.get('s') : (L.get('sizemode:' + S('default_size')) || {}).sizes_by] || null,
  ring: FIELD[H.get('r') ? 'field:' + H.get('r') : (L.get(L.get('setting:zone_ring').rings_by) || {}).colors_by] || null,
  lanes: H.get('l') ? FIELD['field:' + H.get('l')] : null,
  show: H.get('f') ? 'focus:' + H.get('f') : 'focus:all',
};

// palettes per field: {key -> {col, label, hollow, ring, order}}
const dark = () => body.dataset.theme === 'dark';
function paletteFor(f) {
  if (!f) return null;
  const m = modeFor(f);
  if (m && m.ramp) {
    const stops = m.ramp.split('|').map(s => s.split(',').map(x => +x / 255));
    return { ramp: stops, max: +m.ramp_max || 1, log: true, labels: (m.ramp_labels || '').split('|'), mode: m };
  }
  if (m) {
    const map = new Map(); let o = 0;
    for (const c of cats.filter(c => c.in === m.id)) map.set(String(c.value), { col: hex(c.color), label: c.short || c.label, full: c.label, hollow: !!c.hollow, ring: !!c.ring, order: c.lane_order ? +c.lane_order : o++, weight: +(c.lane_weight || 1) });
    return { map, mode: m };
  }
  if (isNum(f) && f.type !== 'flag' && !(nValues(f) <= 6 && f.type === 'integer')) {
    let mx = 0; for (const v of distinct[f.id].keys()) mx = Math.max(mx, +v);
    return { ramp: [[.80, .89, .99], [.32, .61, .93], [.09, .34, .67], [.05, .24, .49]], max: mx || 1, log: false, labels: ['0', (f.unit === 'USD' ? fmtMoney(mx) : fmtNum(mx) + (f.unit ? ' ' + f.unit : ''))], gen: true };
  }
  const vals = [...distinct[f.id].entries()].sort((a, b) => b[1] - a[1]);
  const pal = dark() ? GEN_DARK : GEN, map = new Map();
  vals.forEach(([v, n], k) => map.set(String(v), { col: hex(k < 8 ? pal[k] : '#9a9aa3'), label: v === true ? 'yes' : v === false ? 'no' : String(v), order: k, weight: 1 }));
  return { map, gen: true };
}
function rampAt(p, v) {
  let x = p.log ? Math.log(1 + Math.max(0, v)) / Math.log(1 + p.max) : Math.max(0, v) / p.max; x = clamp(x, 0, 1) * (p.ramp.length - 1);
  const k = Math.min(p.ramp.length - 2, Math.floor(x)), u = x - k, a = p.ramp[k], b = p.ramp[k + 1];
  return [lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u)];
}
let PAL = { color: null, ring: null, lanes: null };
const NEUTRAL = () => dark() ? [.62, .62, .7] : [.45, .45, .52];
function colorOf(it, t) {
  const f = enc.color, p = PAL.color; if (!f || !p) return [NEUTRAL(), 0];
  const v = val(it, f, t);
  if (p.ramp) return [v == null ? NEUTRAL() : rampAt(p, v), 0];
  const c = p.map.get(String(v)); if (!c) return [NEUTRAL(), 0];
  return [c.col, (c.hollow ? 1 : 0) + (c.ring ? 2 : 0)];
}
let sizeMax = 1;
function sizeOf(it, t) {
  const f = enc.size; if (!f) return 1;
  let v = val(it, f, t); if (v == null || v === '') return 0.8;
  if (f.name === 'allowed' && enc._paid) v *= (it.a.ratio || 0);
  if (f.name === 'allowed' || f.name === 'allowed_total' || f.name === 'paid_total') return 0.8 + 1.55 * Math.sqrt(clamp(v / 60000, 0, 1));
  return 0.75 + 1.35 * Math.sqrt(clamp(v / sizeMax, 0, 1));
}
const FOCUS = {
  'focus:all': () => true,
  'focus:returns': it => it.retT.length > 0,
  'focus:bounce': it => it.a.ret === 'Bounced back after early step-down',
  'focus:waited': it => (it.a.door_to_provider != null && it.a.door_to_provider > it.a.target) || it.a.waited_until_left != null,
  'focus:admitted': it => it.admitted,
  'focus:skipped': it => !it.a.seen_er,
};
let findFn = null, legendPick = null, routePick = null, calm = new URLSearchParams(location.hash.slice(1)).has('calm');
const litOf = it => (FOCUS[enc.show] || FOCUS['focus:all'])(it) && (!findFn || findFn(it)) && (!legendPick || legendPick(it)) && (!routePick || routePick(it));

// ===== 4. Clocks from clock rows =====
const CK = {};
for (const c of clocks) {
  const key = c.id.slice(6), pre = +c.pre || .03, pm = +c.pre_minutes || 60;
  if (key === 'aligned') {
    const tau = +c.tau, T = DATA.horizon, kt = +c.knee_t, ku = +c.knee_u, Lk = Math.log(1 + kt / tau) / ku;
    CK[key] = { row: c, key, pre, T, knee: { t: kt, u: ku }, loop: +c.loop_seconds, hold: +c.hold_end,
      t: u => u <= 0 ? u / pre * pm : u <= ku ? tau * (Math.exp(u * Lk) - 1) : kt + (u - ku) / (1 - ku) * (T - kt),
      u: t => t <= 0 ? t / pm * pre : t <= kt ? Math.log(1 + t / tau) / Lk : ku + (t - kt) / (T - kt) * (1 - ku) };
  } else {
    const T = DATA.week.days * 1440;
    CK[key] = { row: c, key, pre, T, knee: null, loop: +c.loop_seconds, hold: +c.hold_end, t: u => u <= 0 ? u / pre * pm : u * T, u: t => t <= 0 ? t / pm * pre : t / T };
  }
  CK[key].ticks = L.all('tick').filter(k => k.in === c.id).map(k => ({ t: +k.id.split('/')[1], label: k.label, rib: !!k.on_ribbon }));
  CK[key].beats = L.all('beat').filter(b => b.in === c.id).map(b => ({ t0: +b.t0, t1: +b.t1, text: b.text, lanes: b.lanes, shows: b.shows }));
}
let clock = CK[H.get('clock') === 'wall' ? 'wall' : 'aligned'];
let U = H.has('u') ? +H.get('u') : -clock.pre, playing = !H.has('u'), holdT = 0;
const rel = (it, tc) => clock.key === 'aligned' ? tc : tc - it.start;
const visible = it => clock.key === 'wall' || !it.lead;
// wall-clock placeholders in beat rows, computed from the data
const wallFacts = (() => {
  const arr = new Array(24).fill(0), crowd = new Array(24).fill(0);
  for (const it of items) for (let k = 0; k < it.p.length; k++) {
    const z = zones[it.p[k].z]; if (z.key !== 'door') continue;
    const h = Math.floor(((it.start + it.p[k].t) % 1440 + 1440) % 1440 / 60); arr[h]++;
  }
  for (let m = 0; m < 10080; m += 30) { let n = 0; for (const it of items) { const z = zones[it.p[zoneAt(it, m - it.start)].z]; if (z.band && z.band.id === ER_BAND && m - it.start >= it.p[0].t) n++; } crowd[Math.floor(m % 1440 / 60)] += n; }
  const hh = h => (h % 12 || 12) + (h < 12 ? ' am' : ' pm'), am = a => a.indexOf(Math.max(...a)), an = a => a.indexOf(Math.min(...a));
  const cp = am(crowd);
  return { arr_peak: hh(am(arr)), crowd_peak: hh(cp), crowd_low: hh(an(crowd)), crowd_part: cp < 12 ? 'the morning' : cp < 17 ? 'the afternoon' : 'the evening' };
})();
const fillBeat = s => s.replace(/\{(\w+)\}/g, (m, k) => wallFacts[k] || m);

// ===== 5. Layout: map or lanes, positions from band/zone/stage rows =====
const wrap = $('#mapwrap');
const bg = el('canvas'); bg.id = 'bg'; Object.assign(bg.style, { position: 'absolute', inset: '0', width: '100%', height: '100%' }); wrap.prepend(bg);
const glc = $('#gl'), ov = $('#ov');
let G;
try { G = GPU.make(glc); } catch (e) { console.warn('GPU', e); G = null; }
if (!G) { const c2 = el('canvas'); c2.id = 'gl'; glc.replaceWith(c2); G = GPU.fallback(c2); }
const bx = bg.getContext('2d'), ox = ov.getContext('2d');
let VW = 1, VH = 1, DPR = 1, SC = 1, OX = 0, OY = 0;
function resize() {
  const r = wrap.getBoundingClientRect(); VW = Math.max(200, r.width); VH = Math.max(200, r.height); DPR = Math.min(2, devicePixelRatio || 1);
  for (const c of [bg, ov]) { c.width = Math.round(VW * DPR); c.height = Math.round(VH * DPR); }
  G.resize(VW, VH, DPR);
  const top = 92, bot = 22;
  SC = Math.min(VW / W0, (VH - top - bot) / H0); OX = (VW - W0 * SC) / 2; OY = top + (VH - top - bot - H0 * SC) / 2;
  drawBG(); placeSockets && positionCables();
}
const mx = x => OX + x * SC, my = y => OY + y * SC;
// lanes
let lanes = null;     // {f, list:[{key,label,y0,y1,col}], of: it -> idx}
function buildLanes() {
  const f = enc.lanes; if (!f) { lanes = null; return; }
  const p = PAL.lanes = paletteFor(f);
  let list = [...p.map.entries()].map(([k, c]) => ({ key: k, label: c.label, col: c.col, order: c.order, w: c.weight, n: distinct[f.id].get(isNaN(+k) || f.type === 'text' ? k : +k) || distinct[f.id].get(k) || 0 }));
  list = list.filter(l => l.n > 0 || p.mode);
  list.sort((a, b) => a.order - b.order);
  const top = 30, bot = H0 - 8, tw = list.reduce((s, l) => s + (p.mode ? l.w : Math.sqrt(l.n + 4)), 0);
  let y = top; for (const l of list) { const h = (bot - top) * (p.mode ? l.w : Math.sqrt(l.n + 4)) / tw; l.y0 = y; l.y1 = y + h; y += h; }
  const idx = new Map(list.map((l, k) => [l.key, k]));
  lanes = { f, list, of: it => { const k = idx.get(String(it.a[f.name])); return k === undefined ? 0 : k; } };
}
function zoneParams(z) {
  const st = lanes ? z.stage : null, src = (k, d) => L.num(z[k], st ? L.num(st[k], d) : d);
  return { ax: src('ax', 1), ay: src('ay', 1), gap: src('gap', .45), fade: src('fade', 1), shrink: src('shrink', 1), min_r: src('min_r', 0) };
}
function center(zi, lane) {
  const z = zones[zi];
  if (!lanes) return [+z.x, +z.y];
  const L0 = lanes.list[lane] || lanes.list[0], st = z.stage;
  const same = zones.filter(q => q.at_stage === z.at_stage);
  const k = same.indexOf(z), off = same.length > 1 ? (k - (same.length - 1) / 2) * 46 : 0;
  return [+st.x + off, (L0.y0 + L0.y1) / 2 + 6 + (same.length > 1 ? (k % 2 ? 8 : -8) : 0)];
}
function drawBG() {
  const c = bx; c.setTransform(DPR, 0, 0, DPR, 0, 0); c.clearRect(0, 0, VW, VH);
  const dk = dark(), rev = build.rev;
  for (let b = 0; b < bands.length; b++) {
    const B = bands[b], a = rev.band[b]; if (a <= 0) continue;
    const x0 = mx(+(lanes ? B.lane_x0 : B.x0)), x1 = mx(+(lanes ? B.lane_x1 : B.x1));
    const g = c.createLinearGradient(0, my(0), 0, my(H0));
    const tint = hex(B.fill), base = dk ? [.09, .095, .12] : hex(B.tint);
    const mix = (k) => rgbCss(base.map((v, i) => lerp(v, tint[i], k)));
    g.addColorStop(0, mix(dk ? .16 : .25)); g.addColorStop(1, mix(dk ? .07 : 0));
    const sk = body.dataset.skin;
    c.globalAlpha = a;
    if (sk === 'paper') { c.save(); c.translate((x0 + x1) / 2, VH / 2); c.rotate((b % 2 ? .006 : -.008)); c.translate(-(x0 + x1) / 2, -VH / 2); c.shadowColor = 'rgba(0,0,0,.18)'; c.shadowOffsetY = 3; c.shadowOffsetX = 2; c.shadowBlur = 0; c.fillStyle = rgbCss(tint.map(v => lerp(v, 1, .55))); c.fillRect(x0 + 2, my(-6), x1 - x0 - 4, H0 * SC + 12); c.shadowColor = 'transparent'; c.fillStyle = 'rgba(0,0,0,.05)'; c.fillRect((x0 + x1) / 2, my(-6), 1, H0 * SC + 12); c.restore(); }
    else if (sk === 'meat') { c.fillStyle = b % 2 ? 'rgba(245,232,228,.10)' : 'rgba(245,232,228,.05)'; roundRect(c, x0, my(-6), x1 - x0, H0 * SC + 12, 22); c.fill(); c.strokeStyle = 'rgba(255,220,210,.18)'; c.lineWidth = 1.5; c.setLineDash([2, 5]); c.stroke(); c.setLineDash([]); }
    else if (sk === 'pasta') { c.fillStyle = 'rgba(255,250,236,.78)'; roundRect(c, x0 + 3, my(-6), x1 - x0 - 6, H0 * SC + 12, 28); c.fill(); c.strokeStyle = rgbCss(tint); c.lineWidth = 3; c.stroke(); }
    else { c.fillStyle = g; roundRect(c, x0, my(-6) - (1 - a) * 20, x1 - x0, H0 * SC + 12, 14); c.fill(); }
    c.fillStyle = body.dataset.skin === 'meat' ? '#f6dcd4' : dk ? '#cfcde0' : '#3b3b45'; c.globalAlpha = a * (dk ? .75 : .8);
    c.font = `600 ${Math.max(10, 11.5 * Math.min(1.15, SC))}px Inter,system-ui,sans-serif`; c.textAlign = 'center';
    const lab = (x1 - x0) > 120 ? B.label : B.short;
    c.fillText(lab.toUpperCase().split('').join(String.fromCharCode(8202)), (x0 + x1) / 2, my(-6) + 16);
  }
  c.globalAlpha = 1;
  if (lanes && rev.lanes > 0) {
    c.globalAlpha = rev.lanes;
    for (const l of lanes.list) {
      const y0 = my(l.y0), y1 = my(l.y1);
      c.strokeStyle = dk ? 'rgba(255,255,255,.07)' : 'rgba(0,0,0,.07)'; c.beginPath(); c.moveTo(mx(10), y1); c.lineTo(mx(990), y1); c.stroke();
      c.font = '600 11px Inter,system-ui,sans-serif'; c.textAlign = 'left';
      const tw = c.measureText(l.label).width, ly = y0 + 15;
      c.fillStyle = dk ? 'rgba(22,23,30,.85)' : 'rgba(255,255,255,.85)'; roundRect(c, mx(14), ly - 12, tw + 24, 17, 8); c.fill();
      c.fillStyle = rgbCss(l.col); c.beginPath(); c.arc(mx(14) + 9, ly - 3.5, 4, 0, 7); c.fill();
      c.fillStyle = dk ? '#ecebf2' : '#1c1c21'; c.fillText(l.label, mx(14) + 17, ly);
    }
    c.globalAlpha = 1;
  }
}
function roundRect(c, x, y, w, h, r) { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }

// ===== 6. Dot state (springs, colour waves) =====
const D = {
  x: new Float32Array(N), y: new Float32Array(N), vx: new Float32Array(N), vy: new Float32Array(N),
  c0: new Float32Array(N * 3), c1: new Float32Array(N * 3), cs: new Float64Array(N), fl: new Uint8Array(N),
  r: new Float32Array(N), lit: new Float32Array(N), a: new Float32Array(N), zone: new Int16Array(N), lane: new Int16Array(N), entered: new Float32Array(N), placed: new Uint8Array(N),
};
for (let i = 0; i < N; i++) { D.lit[i] = 1; D.r[i] = 1; }
let waveFrom = null, waveAt = 0;   // colour waves start at the socket that changed
const BASE_R = 3.1, MAX_R = 74;
// spacing between seats; big crowds pack tighter so a crowd never outgrows its band
function crowdSp(P, n) { const sp = BASE_R * 2 * (1 + P.gap * .5) * .86 * P.shrink * build.dotScale; const R = sp * Math.sqrt(n) * .5; return R > MAX_R ? sp * Math.pow(MAX_R / R, .75) : sp; }
const dotsBuf = new Float32Array(N * G.DOT + 64 * G.DOT);
const crowd = zones.map(() => []);   // per zone: list of {i, lane}
let groups = new Map();

function step(now, dt) {
  const tc = clock.t(U);
  // where is everyone
  groups.clear();
  for (const it of items) {
    const i = it.i;
    if (!visible(it)) { D.a[i] = Math.max(0, D.a[i] - dt * 4); continue; }
    const tr = rel(it, tc);
    const k = zoneAt(it, tr), zi = it.p[k].z;
    D.zone[i] = zi; D.entered[i] = it.p[k].t;
    const ln = lanes ? lanes.of(it) : 0; D.lane[i] = ln;
    const key = zi * 16 + ln; let g = groups.get(key); if (!g) { g = []; groups.set(key, g); } g.push(i);
  }
  // seats: earliest arrivals in the middle, newcomers on the rim (sunflower packing)
  const sizeK = SC * BASE_R;
  for (const [key, g] of groups) {
    const zi = key >> 4, ln = key & 15, z = zones[zi], P = zoneParams(z);
    g.sort((a, b) => D.entered[a] - D.entered[b] || a - b);
    const [cx, cy] = center(zi, ln);
    const lh = lanes ? (lanes.list[ln].y1 - lanes.list[ln].y0) : 1e9;
    const n = g.length; let ay = P.ay, ax = P.ax;
    const sp = crowdSp(P, n);
    const R = sp * Math.sqrt(n) * 0.5 * ay; if (lanes && R * 2 > lh * .9) { const f = (lh * .45) / R; ay *= f; ax /= Math.sqrt(f); }
    for (let k = 0; k < n; k++) {
      const i = g[k], rr = sp * 0.5 * Math.sqrt(k + 0.5), th = k * 2.399963;
      const tx = mx(cx + Math.cos(th) * rr * ax), ty = my(cy + Math.sin(th) * rr * ay);
      if (!D.placed[i]) { D.x[i] = tx; D.y[i] = build.rain ? ty - VH * (0.4 + Math.random() * .6) : ty; D.placed[i] = 1; }
      // spring toward the seat
      if (RM) { D.x[i] = tx; D.y[i] = ty; }
      else {
        const K = 70, C = 2 * Math.sqrt(K) * 0.78;
        D.vx[i] += (K * (tx - D.x[i]) - C * D.vx[i]) * dt; D.vy[i] += (K * (ty - D.y[i]) - C * D.vy[i]) * dt;
        D.x[i] += D.vx[i] * dt; D.y[i] += D.vy[i] * dt;
      }
      const it = items[i];
      D.a[i] = Math.min(P.fade * build.rev.dots, D.a[i] + dt * 3);
      const rt = sizeOf(it, rel(it, tc)) * P.shrink * build.dotScale;
      D.r[i] += (rt - D.r[i]) * Math.min(1, dt * 8);
      const lt = litOf(it) ? 1 : 0; D.lit[i] += (lt - D.lit[i]) * Math.min(1, dt * (RM ? 60 : 7));
      // colour: a wave from the socket that changed it
      const [col, fl] = colorOf(it, rel(it, tc));
      const o = i * 3;
      if (col[0] !== D.c1[o] || col[1] !== D.c1[o + 1] || col[2] !== D.c1[o + 2]) {
        const cur = curColor(i, now);
        D.c0[o] = cur[0]; D.c0[o + 1] = cur[1]; D.c0[o + 2] = cur[2];
        D.c1[o] = col[0]; D.c1[o + 1] = col[1]; D.c1[o + 2] = col[2];
        let delay = 0; if (waveFrom && now - waveAt < 50 && !RM) delay = Math.hypot(D.x[i] - waveFrom[0], D.y[i] - waveFrom[1]) / 1.6;
        D.cs[i] = now + delay;
      }
      D.fl[i] = fl;
    }
  }
}
function curColor(i, now) {
  const o = i * 3, u = RM ? 1 : ease((now - D.cs[i]) / 380);
  return [lerp(D.c0[o], D.c1[o], u), lerp(D.c0[o + 1], D.c1[o + 1], u), lerp(D.c0[o + 2], D.c1[o + 2], u)];
}

// ===== 7. Flows: transitions in the recent window, drawn as pulsing ribbons tinted by who is flowing =====
let TR = null;   // sorted transitions for the current clock
function buildTransitions() {
  const rows = [];
  for (const it of items) {
    if (!visible(it)) continue;
    for (let k = 1; k < it.p.length; k++) {
      const tAbs = clock.key === 'aligned' ? it.p[k].t : it.start + it.p[k].t;
      const isRet = it.retT.includes(it.p[k].t);
      rows.push([clock.u(tAbs), it.p[k - 1].z, it.p[k].z, it.i, isRet ? 1 : 0, tAbs]);
    }
  }
  rows.sort((a, b) => a[0] - b[0]);
  TR = { u: Float64Array.from(rows, r => r[0]), a: Int16Array.from(rows, r => r[1]), b: Int16Array.from(rows, r => r[2]), i: Int32Array.from(rows, r => r[3]), ret: Uint8Array.from(rows, r => r[4]) };
}
const ribW = new Map();
const ribBuf = new Float32Array(400000);
function lowerBound(arr, v) { let lo = 0, hi = arr.length; while (lo < hi) { const m = (lo + hi) >> 1; if (arr[m] < v) lo = m + 1; else hi = m; } return lo; }
function flows(now, dt) {
  const win = clock.key === 'aligned' ? 0.03 : 0.012, u1 = U, u0 = U - win;
  const k0 = lowerBound(TR.u, u0), k1 = lowerBound(TR.u, u1);
  const acc = new Map();
  for (let k = k0; k < k1; k++) {
    const i = TR.i[k]; if (!litOf(items[i])) continue;
    const ln = lanes ? lanes.of(items[i]) : 0, key = TR.a[k] + ',' + TR.b[k] + ',' + ln + ',' + TR.ret[k];
    let e = acc.get(key); if (!e) { e = { n: 0, r: 0, g: 0, b: 0, a: TR.a[k], b2: TR.b[k], ln, ret: TR.ret[k] }; acc.set(key, e); }
    const w = 1 - (u1 - TR.u[k]) / win; e.n += w; const o = i * 3; e.r += D.c1[o] * w; e.g += D.c1[o + 1] * w; e.b += D.c1[o + 2] * w;
  }
  for (const [k, e] of acc) { const cur = ribW.get(k) || { w: 0, e }; cur.e = e; cur.t = e.n; ribW.set(k, cur); }
  for (const [k, cur] of ribW) { if (!acc.has(k)) cur.t = 0; cur.w += (cur.t - cur.w) * Math.min(1, dt * 4); if (cur.w < 0.02 && cur.t === 0) ribW.delete(k); }
}
function ribbonGeom(now) {
  let nv = 0; const RIB = G.RIB;
  const dk = dark(), hz = hover.zone;
  const push = (x, y, u, v, c, al, sp, dash) => { const o = nv * RIB; ribBuf[o] = x * DPR; ribBuf[o + 1] = y * DPR; ribBuf[o + 2] = u * DPR; ribBuf[o + 3] = v; ribBuf[o + 4] = c[0]; ribBuf[o + 5] = c[1]; ribBuf[o + 6] = c[2]; ribBuf[o + 7] = al; ribBuf[o + 8] = sp; ribBuf[o + 9] = dash; nv++; };
  const strip = (pts, wpx, c, al, sp, dash) => {
    let len = 0; const L2 = [0]; for (let k = 1; k < pts.length; k++) { len += Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]); L2.push(len); }
    for (let k = 0; k < pts.length - 1; k++) {
      if ((nv + 6) * RIB >= ribBuf.length) return;
      const p = pts[k], q = pts[k + 1], dx = q[0] - p[0], dy = q[1] - p[1], d = Math.hypot(dx, dy) || 1, nx = -dy / d * wpx, ny = dx / d * wpx;
      const a1 = [p[0] + nx, p[1] + ny], a2 = [p[0] - nx, p[1] - ny], b1 = [q[0] + nx, q[1] + ny], b2 = [q[0] - nx, q[1] - ny];
      push(a1[0], a1[1], L2[k], 1, c, al, sp, dash); push(a2[0], a2[1], L2[k], -1, c, al, sp, dash); push(b1[0], b1[1], L2[k + 1], 1, c, al, sp, dash);
      push(b1[0], b1[1], L2[k + 1], 1, c, al, sp, dash); push(a2[0], a2[1], L2[k], -1, c, al, sp, dash); push(b2[0], b2[1], L2[k + 1], -1, c, al, sp, dash);
    }
  };
  const retCol = hex(S('return_color') || '#e76f51');
  for (const [, cur] of ribW) {
    const e = cur.e; if (cur.w < 0.03 || e.a === e.b2) continue;
    const [ax, ay] = center(e.a, e.ln), [bx2, by] = center(e.b2, e.ln);
    const A = [mx(ax), my(ay)], B = [mx(bx2), my(by)];
    const back = B[0] < A[0] - 4, dxp = B[0] - A[0];
    const lift = back ? -Math.min(70, 20 + Math.abs(dxp) * 0.12) * SC : 0;
    const c1 = [A[0] + dxp * 0.45, A[1] + lift], c2 = [B[0] - dxp * 0.45, B[1] + lift];
    const pts = []; for (let s = 0; s <= 22; s++) { const t = s / 22, m = 1 - t; pts.push([m * m * m * A[0] + 3 * m * m * t * c1[0] + 3 * m * t * t * c2[0] + t * t * t * B[0], m * m * m * A[1] + 3 * m * m * t * c1[1] + 3 * m * t * t * c2[1] + t * t * t * B[1]]); }
    const wpx = Math.min(9, 1.1 + Math.sqrt(cur.w) * 1.35) * Math.max(.7, SC);
    const n = Math.max(1e-6, e.n), col = e.ret ? retCol : [e.r / n, e.g / n, e.b / n];
    let al = (dk ? .42 : .34) * Math.min(1, cur.w * 1.5) * build.rev.flows;
    if (hz != null && e.a !== hz && e.b2 !== hz) al *= .12; else if (hz != null) al = Math.min(.9, al * 2.2);
    strip(pts, wpx, col, al, e.ret ? .9 : .55, e.ret ? 1 : 0);
  }
  // the hovered patient's whole journey, as a bright pulsing thread
  const th = hover.dot != null ? hover.dot : pinned;
  if (th != null) {
    const it = items[th], ln = lanes ? lanes.of(it) : 0, pts = [];
    for (let k = 0; k < it.p.length; k++) { const [x, y] = center(it.p[k].z, ln); pts.push([mx(x), my(y)]); }
    const sm = []; for (let k = 0; k < pts.length - 1; k++) { const A = pts[k], B = pts[k + 1], dxp = B[0] - A[0], back = dxp < -4, lift = back ? -Math.min(120, Math.abs(dxp) * .35) * SC : 0; const c1 = [A[0] + dxp * .45, A[1] + lift], c2 = [B[0] - dxp * .45, B[1] + lift]; for (let s = 0; s < 16; s++) { const t = s / 16, m = 1 - t; sm.push([m * m * m * A[0] + 3 * m * m * t * c1[0] + 3 * m * t * t * c2[0] + t * t * t * B[0], m * m * m * A[1] + 3 * m * m * t * c1[1] + 3 * m * t * t * c2[1] + t * t * t * B[1]]); } }
    sm.push(pts[pts.length - 1]);
    const c = curColor(th, now);
    strip(sm, 7 * Math.max(.8, SC), c, .28, .9, 0);
    strip(sm, 2.2 * Math.max(.8, SC), dk ? [1, 1, 1] : [.1, .1, .14], .9, 1.2, 0);
  }
  return nv;
}

// ===== 8. Render =====
const haloBuf = new Float32Array(200 * G.HALO);
const pulses = [];   // expanding rings: {x,y,t0,col}
function render(now) {
  const dk = dark();
  G.begin();
  // pools under crowds + hover glow + pulses
  let nh = 0; const HA = G.HALO;
  const addH = (x, y, rx, ry, c, a, mode, soft) => { if (nh >= 200) return; const o = nh * HA; haloBuf.set([x * DPR, y * DPR, rx * DPR, ry * DPR, c[0], c[1], c[2], a, mode, soft], o); nh++; };
  for (const [key, g] of groups) {
    const zi = key >> 4, ln = key & 15, z = zones[zi], [cx, cy] = center(zi, ln), P = zoneParams(z);
    const R = Math.max(14, crowdSp(P, g.length) * Math.sqrt(g.length) * .5 + 10) * SC;
    const tint = hex(z.band ? z.band.fill : '#cccccc');
    const hot = hover.zone === zi;
    addH(mx(cx), my(cy), R * P.ax * 1.1, R * P.ay * 1.1, tint, (dk ? .16 : .32) * build.rev.zone[zi] * (hot ? 2.2 : 1), 0, 2.2);
  }
  for (let k = pulses.length - 1; k >= 0; k--) {
    const p = pulses[k], t = (now - p.t0) / 1100; if (t >= 1) { pulses.splice(k, 1); continue; }
    const r = 30 + ease(t) * Math.max(VW, VH) * .9; addH(p.x, p.y, r, r, p.col, .3 * (1 - t), 1, Math.max(8, r * DPR / 9));
  }
  G.halos(haloBuf, nh);
  G.ribbons(ribBuf, ribbonGeom(now), calm ? 0 : now / 1000);
  // dots
  let n = 0; const DT = G.DOT, rs = SC * BASE_R;
  const order = [];
  for (let i = 0; i < N; i++) if (D.a[i] > 0.01 && D.placed[i]) order.push(i);
  order.sort((a, b) => D.lit[a] - D.lit[b]);    // lit dots on top
  const hd = hover.dot != null ? hover.dot : pinned;
  for (const i of order) {
    const o = n * DT, c = curColor(i, now), pt = (now - D.cs[i]) / 600;
    dotsBuf[o] = D.x[i] * DPR; dotsBuf[o + 1] = D.y[i] * DPR; dotsBuf[o + 2] = rs * D.r[i] * DPR * (i === hd ? 1.9 : 1); dotsBuf[o + 3] = D.fl[i];
    dotsBuf[o + 4] = c[0]; dotsBuf[o + 5] = c[1]; dotsBuf[o + 6] = c[2]; dotsBuf[o + 7] = D.a[i];
    dotsBuf[o + 8] = D.lit[i]; dotsBuf[o + 9] = i === hd ? 1 : (D.lit[i] > .5 && legendPick ? .5 : 0); dotsBuf[o + 10] = pt > 0 && pt < 1 && !RM ? pt : 0; dotsBuf[o + 11] = 0;
    n++;
  }
  G.dots(dotsBuf, n, dk || body.dataset.skin === 'meat');
  drawOverlay(now);
}
function drawOverlay(now) {
  const c = ox, dk = dark() || body.dataset.skin === 'meat'; c.setTransform(DPR, 0, 0, DPR, 0, 0); c.clearRect(0, 0, VW, VH);
  const ink = dk ? '#ecebf2' : '#1c1c21', ink2 = dk ? '#a9a8b6' : '#5d5d66';
  const counts = new Map(); for (const [key, g] of groups) counts.set(key, g.length);
  // zone labels + crowd rings (mix of the ring field)
  const rf = enc.ring, rp = PAL.ring, tc = clock.t(U);
  for (let zi = 0; zi < zones.length; zi++) {
    const z = zones[zi], a = build.rev.zone[zi]; if (a <= 0) continue;
    const lanesN = lanes ? lanes.list.length : 1;
    for (let ln = 0; ln < lanesN; ln++) {
      const g = groups.get(zi * 16 + ln), n = g ? g.length : 0;
      if (lanes && !n) continue;
      const [cx, cy] = center(zi, ln), P = zoneParams(z);
      const R = (crowdSp(P, n) * Math.sqrt(n) * .5 + 4) * SC;
      if (rf && rp && n > 2 && z.key !== 'home' && rp.map) {
        const mix = new Map(); for (const i of g) { const v = String(items[i].a[rf.name]); mix.set(v, (mix.get(v) || 0) + 1); }
        let a0 = -Math.PI / 2; c.lineWidth = 2.6; c.globalAlpha = a * .95;
        for (const [v, k] of [...mix.entries()].sort((p, q) => ((rp.map.get(p[0]) || {}).order || 0) - ((rp.map.get(q[0]) || {}).order || 0))) {
          const sw = k / n * Math.PI * 2, cc = rp.map.get(v);
          c.strokeStyle = cc ? rgbCss(cc.col) : '#999'; c.beginPath(); c.ellipse(mx(cx), my(cy), R * P.ax + 5, R * P.ay + 5, 0, a0 + .02, a0 + sw - .02); c.stroke(); a0 += sw;
        }
      }
      if (lanes) continue;
      c.globalAlpha = a; c.textAlign = 'center';
      const lbl = z.short || z.label, ly = z.label_below ? my(cy) + R * P.ay + 20 : my(cy) - R * P.ay - 10;
      c.font = `600 ${11 * Math.min(1.2, Math.max(.85, SC))}px Inter,system-ui,sans-serif`; c.fillStyle = ink;
      c.fillText(lbl, mx(cx), ly);
      c.font = `${10.5 * Math.min(1.2, Math.max(.85, SC))}px Inter,system-ui,sans-serif`; c.fillStyle = ink2;
      c.fillText(n ? fmtNum(n) : '·', mx(cx), ly + 12.5);
    }
  }
  c.globalAlpha = 1;
  if (lanes) {   // stage headers in lanes
    const seen = new Set(); c.font = '600 10.5px Inter,system-ui,sans-serif'; c.fillStyle = ink2; c.textAlign = 'center';
    for (const z of zones) { if (seen.has(z.at_stage)) continue; seen.add(z.at_stage); const st = z.stage, lb = st.short || st.label; if (z.band && (z.band.short === lb || z.band.label === lb)) continue; c.fillText(lb, mx(+st.x), my(22)); }
  }
  // timestamps along the hovered patient's thread
  const th = hover.dot != null ? hover.dot : pinned;
  if (th != null) {
    const it = items[th], ln = lanes ? lanes.of(it) : 0;
    c.font = '600 10px Inter,system-ui,sans-serif'; c.textAlign = 'left';
    it.p.forEach((p, k) => {
      if (k === 0) return; const [x, y] = center(p.z, ln), X = mx(x) + 8, Y = my(y) - 8 - (k % 2) * 12, s = fmtRel(p.t);
      const w = c.measureText(s).width + 10; c.fillStyle = dk ? 'rgba(20,21,28,.88)' : 'rgba(255,255,255,.92)'; roundRect(c, X - 5, Y - 11, w, 15, 7); c.fill();
      c.fillStyle = p.t <= rel(it, tc) ? ink : ink2; c.fillText(s, X, Y);
    });
  }
}
const fmtRel = t => t < 0 ? 'before' : t < 60 ? Math.round(t) + ' min' : t < 1440 ? (t / 60).toFixed(t < 600 ? 1 : 0) + ' h' : 'day ' + (t / 1440).toFixed(t < 14400 ? 1 : 0);

// ===== 9. KPI tiles from kpi rows =====
const kpiEls = {};
const kpiHist = {};
for (const k of kpis) {
  const key = k.id.slice(4), lay = L.layerOf(k)[0];
  const e = el('div', 'kpi' + (k.opens ? ' opens' : ''), `<div class="lay"></div><div class="n">–</div><div class="l"></div><canvas width="76" height="32"></canvas>`);
  e.querySelector('.lay').style.background = lay ? lay.color : 'transparent';
  if (k.color) e.querySelector('.n').style.color = k.color;
  e.tabIndex = k.opens ? 0 : -1;
  e.title = (k.title || '').replace('{n}', fmtNum(N)) + (lay ? '\nFrom ' + k.id + ' · ' + lay.label : '');
  if (k.opens) { const go = () => { setEnc('show', L.get(k.opens), e); }; e.onclick = go; e.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); go(); } }; }
  $('#kpis').append(e); kpiEls[key] = e; kpiHist[key] = [];
}
const kpiShown = {};
function updateKpis(dt) {
  const tc = clock.t(U); let er = 0, hosp = 0, back = 0, bounce = 0, cost = 0;
  for (const it of items) {
    if (!visible(it)) continue; const tr = rel(it, tc); if (tr < it.p[0].t - 1) continue;
    const z = zones[it.p[zoneAt(it, tr)].z];
    if (tr >= it.p[0].t && tr <= it.p[it.p.length - 1].t + 1) { if (z.band && z.band.id === ER_BAND) er++; if (z.band && z.band.id === HOSP_BAND) hosp++; }
    let r = 0; for (const t of it.retT) if (t <= tr) r++;
    if (r) { back++; if (it.a.ret === 'Bounced back after early step-down') bounce++; }
    if (clock.key === 'aligned' || tc >= 0) cost += Math.max(0, seriesAt(it.al, tr, true) - (clock.key === 'wall' ? seriesAt(it.al, -it.start, true) : 0));
  }
  const v = { er, hosp, back, bounce, cost };
  for (const k of kpis) {
    const key = k.id.slice(4), e = kpiEls[key]; if (!e) continue;
    kpiShown[key] = kpiShown[key] == null ? v[key] : lerp(kpiShown[key], v[key], Math.min(1, dt * 10));
    e.querySelector('.n').textContent = key === 'cost' ? fmtMoney(kpiShown[key]) : fmtNum(kpiShown[key]);
    e.querySelector('.l').textContent = (clock.key === 'wall' && k.label_wall) || k.label;
    e.classList.toggle('on', k.opens === enc.show);
    const h = kpiHist[key]; h.push(v[key]); if (h.length > 90) h.shift();
    const cv = e.querySelector('canvas'), c = cv.getContext('2d'); c.clearRect(0, 0, 76, 32);
    const mxv = Math.max(1, ...h), mnv = Math.min(...h); c.strokeStyle = k.color || (dark() ? '#a9a8b6' : '#8a8a93'); c.lineWidth = 2; c.beginPath();
    h.forEach((y, j) => { const X = j / 89 * 74 + 1, Y = 30 - (y - mnv) / Math.max(1e-9, mxv - mnv) * 26; j ? c.lineTo(X, Y) : c.moveTo(X, Y); }); c.stroke();
  }
}

// ===== 10. Sockets, deck, fan, recipe =====
const sockEls = {};
let placeSockets = null;
function socketHTML(s) {
  const e = el('div', 'sock empty'); e.dataset.sock = s.key; e.tabIndex = 0;
  e.innerHTML = `<div class="well">${s.glyph}</div><div class="what"><span class="enc">${s.label}</span><span class="fld">—</span></div><span class="x" title="Clear">✕</span><div class="stripe"></div><div class="legend"></div>`;
  e.setAttribute('role', 'button'); e.setAttribute('aria-label', s.label + ' socket');
  return e;
}
for (const s of SOCKETS) { const e = socketHTML(s); $('#sockets').append(e); sockEls[s.key] = e; }
const legBar = el('div', 'legbar'); $('#sockets').append(legBar); sockEls.color.legend = legBar;
placeSockets = () => { };
function refreshSocket(key) {
  const e = sockEls[key], f = key === 'show' ? L.get(enc.show) : enc[key];
  const fl = e.querySelector('.fld'), st = e.querySelector('.stripe');
  const empty = !f || (key === 'show' && enc.show === 'focus:all');
  e.classList.toggle('empty', empty);
  if (!f) { fl.innerHTML = key === 'lanes' ? 'Map <span class="gen">drop a field for lanes</span>' : 'none'; st.style.background = 'transparent'; }
  else {
    const gen = key !== 'show' && key !== 'lanes' && !(key === 'color' ? modeFor(f) : key === 'size' ? sizeModeFor(f) : modeFor(f));
    fl.innerHTML = esc(f.label) + (gen ? '<span class="gen">generated</span>' : '') + (key === 'size' && enc._paid ? '<span class="gen">× paid ratio</span>' : '');
    const lay = f.kind === 'field' ? f.lays[0] : null; st.style.background = lay ? lay.color : 'var(--ink3)';
  }
  if (key === 'color') drawLegend();
}
function drawLegend() {
  const lg = sockEls.color.legend, p = PAL.color, f = enc.color; lg.innerHTML = '';
  if (!f || !p) { lg.innerHTML = '<div class="leg">All the same colour</div>'; return; }
  if (p.ramp) {
    const g = p.ramp.map((c, k) => rgbCss(c) + ' ' + (k / (p.ramp.length - 1) * 100) + '%').join(',');
    lg.innerHTML = `<span class="note">${esc(f.label)}</span><span class="note">${esc(p.labels[0] || '')}</span><div class="ramp" style="background:linear-gradient(90deg,${g})"></div><span class="note">${esc(p.labels[1] || '')}</span>${p.gen ? '<span class="note">generated: no colour rows for this field yet</span>' : ''}`;
  } else {
    const tc = clock.t(U), cnt = new Map();
    for (const it of items) { if (!visible(it)) continue; const v = String(val(it, f, rel(it, tc))); cnt.set(v, (cnt.get(v) || 0) + 1); }
    for (const [k, c] of [...p.map.entries()].sort((a, b) => a[1].order - b[1].order).slice(0, 9)) {
      const r = el('div', 'leg', `<span class="sw${c.hollow ? ' hollow' : ''}" style="background:${rgbCss(c.col)};border-color:${rgbCss(c.col)}"></span><span title="${esc(c.full || c.label)}">${esc(c.label.length > 34 ? c.label.split(':')[0] : c.label)}</span><span class="c" data-v="${esc(k)}">${fmtNum(cnt.get(k) || 0)}</span>`);
      r.onmouseenter = () => { legendPick = it => String(val(it, f, rel(it, clock.t(U)))) === k; SND.hover(); };
      r.onmouseleave = () => { legendPick = null; };
      lg.append(r);
    }
    if (p.gen) lg.append(el('span', 'note', 'generated colours: no colour rows for this field yet'));
  }
}
let legT = 0;
function liveLegend(now) {
  if (now - legT < 400) return; legT = now; const p = PAL.color, f = enc.color; if (!f || !p || p.ramp) return;
  const tc = clock.t(U), cnt = new Map();
  for (const it of items) { if (!visible(it)) continue; const v = String(val(it, f, rel(it, tc))); cnt.set(v, (cnt.get(v) || 0) + 1); }
  for (const c of sockEls.color.legend.querySelectorAll('.c')) c.textContent = fmtNum(cnt.get(c.dataset.v) || 0);
}
function setEnc(key, f, fromEl, preview) {
  if (key === 'show') { enc.show = f ? f.id : 'focus:all'; }
  else if (key === 'size') { enc._paid = !!(f && f._paid); enc.size = f ? FIELD[f.id] : null; if (enc.size && !sizeModeFor(enc.size)) { let m = 0; for (const v of distinct[enc.size.id].keys()) m = Math.max(m, +v); sizeMax = m || 1; } }
  else enc[key] = f;
  if (key === 'color') PAL.color = paletteFor(enc.color);
  if (key === 'ring') PAL.ring = paletteFor(enc.ring);
  if (key === 'lanes') { buildLanes(); drawBG(); ribW.clear(); }
  if (fromEl) { const r = fromEl.getBoundingClientRect(), w = wrap.getBoundingClientRect(); waveFrom = [r.left + r.width / 2 - w.left, r.top + r.height / 2 - w.top]; waveAt = performance.now(); if (!preview && !RM) pulses.push({ x: waveFrom[0], y: waveFrom[1], t0: waveAt, col: key === 'color' && PAL.color && PAL.color.map ? [...PAL.color.map.values()][0].col : hex('#2f6fde') }); }
  refreshSocket(key);
  if (!preview) { renderRecipe(key); markBound(); saveHash(); }
}
// the deck: one card per field row, grouped by layer; focus rows too
const deckCards = {};
let showRare = false;
function cardFor(f) {
  const lay = f.kind === 'field' ? f.lays[0] : null;
  const e = el('div', 'card'); e.tabIndex = 0; e.dataset.id = f.id;
  e.style.setProperty('--lay', lay ? lay.color : 'var(--ink3)');
  const role = f.kind === 'focus' ? 'show' : f.role + (f.unit ? ' · ' + f.unit : '');
  const meta = f.kind === 'focus' ? (f.why || 'Everyone stays lit') : [f.type, f.derived ? 'derived: ' + f.derived : null, f.series ? 'changes over time' : null].filter(Boolean).join(' · ');
  const dl = f.kind === 'field' ? `<dl><dt>row</dt><dd>${esc(f.id)}</dd><dt>layer</dt><dd>${f.lays.map(l => esc(l.label)).join(' + ')}</dd><dt>source</dt><dd>${esc(f.source || '')}</dd>${f.derived ? `<dt>derived</dt><dd>${esc(f.derived)}</dd>` : ''}${f.unit ? `<dt>unit</dt><dd>${esc(f.unit)}</dd>` : ''}<dt>values</dt><dd>${f.series ? 'a time series' : fmtNum(nValues(f)) + ' distinct'}</dd>${modeFor(f) ? `<dt>colour rows</dt><dd>${esc(modeFor(f).id)}</dd>` : ''}</dl>` : `<dl><dt>row</dt><dd>${esc(f.id)}</dd></dl>`;
  e.innerHTML = `<span class="g">${L.glyph(f.kind)}</span><span class="nm">${esc(f.label)}<span class="used"></span></span><span class="role">${esc(role)}</span><span class="meta">${esc(meta)}</span><div class="more">${esc(f.about || f.why || '')}${dl}</div>`;
  e.title = 'Drag onto a socket on the map, or press 1–5 (Colour, Size, Ring, Lanes, Show)';
  deckCards[f.id] = e; bindDrag(e, f);
  return e;
}
function renderDeck(filter) {
  const box = $('#cards'); box.innerHTML = ''; const q = (filter || '').toLowerCase();
  const match = f => !q || (f.label + ' ' + (f.about || '') + ' ' + f.id).toLowerCase().includes(q);
  for (const lay of layers) {
    const fs = fields.filter(f => f.lays[0] && f.lays[0].id === lay.id && match(f));
    const common = fs.filter(f => !f.rare), rare = fs.filter(f => f.rare);
    const h = el('div', 'grp', `<span class="dot" style="background:${lay.color}"></span>${esc(lay.label)} <span class="dim">${fs.length}</span>`);
    box.append(h);
    for (const f of common) box.append(cardFor(f));
    if (rare.length) {
      if (showRare || q) for (const f of rare) box.append(cardFor(f));
      else { const b = el('button', 'more', `+ ${rare.length} more (rare) fields`); b.onclick = () => { showRare = true; renderDeck($('#deckfind').value); }; const g = el('div', 'grp'); g.append(b); box.append(g); }
    }
  }
  const fo = focuses.filter(match);
  if (fo.length) { box.append(el('div', 'grp', `<span class="glyph">◉</span> Show (focus rows)`)); for (const f of fo) box.append(cardFor(f)); }
  markBound();
}
function markBound() {
  for (const [id, e] of Object.entries(deckCards)) {
    const used = SOCKETS.filter(s => s.key === 'show' ? enc.show === id && id !== 'focus:all' : enc[s.key] && enc[s.key].id === id).map(s => s.label);
    e.classList.toggle('bound', used.length > 0); const u = e.querySelector('.used'); if (u) u.textContent = used.length ? ' → ' + used.join(', ') : '';
  }
}
$('#deckfind').oninput = ev => renderDeck(ev.target.value);
$('#deckpin').onclick = () => { $('#stage').classList.toggle('folded'); setTimeout(resize, 470); };

// ---- drag a card onto a socket (look A) ----
const ghost = $('#ghost'), why = $('#dropwhy');
let drag = null;
function bindDrag(e, f) {
  e.addEventListener('pointerdown', ev => {
    if (ev.button !== 0) return; ev.preventDefault(); e.focus({ preventScroll: true }); const sx = ev.clientX, sy = ev.clientY; let started = false;
    const move = m => {
      if (!started && Math.hypot(m.clientX - sx, m.clientY - sy) > 5) { started = true; startDrag(e, f, m); }
      if (started) moveDrag(m);
    };
    const up = m => { removeEventListener('pointermove', move); removeEventListener('pointerup', up); if (started) endDrag(m); else { e.classList.toggle('open'); SND.tick(); } };
    addEventListener('pointermove', move); addEventListener('pointerup', up);
  });
  e.addEventListener('keydown', ev => {
    const k = +ev.key; if (k >= 1 && k <= 5) { const s = SOCKETS[k - 1], r = accepts(s.key, f); if (r.ok) { commitDrop(s.key, f); } else { SND.no(); flashWhy(sockEls[s.key], r.why); } }
    if (ev.key === 'Enter') e.classList.toggle('open');
  });
  e.addEventListener('mouseenter', () => cableHover(f));
  e.addEventListener('mouseleave', () => cableHover(null));
}
function startDrag(card, f, ev) {
  SND.pick(); card.classList.add('dragging');
  const lay = f.kind === 'field' ? f.lays[0] : null;
  ghost.style.setProperty('--lay', lay ? lay.color : '#888');
  ghost.innerHTML = `<span>${L.glyph(f.kind)}</span><span>${esc(f.label)}</span><span class="role">${esc(f.kind === 'focus' ? 'show' : f.role)}</span>`;
  ghost.hidden = false;
  drag = { card, f, x: ev.clientX, y: ev.clientY, gx: ev.clientX, gy: ev.clientY, vx: 0, hot: null, prev: { ...enc } };
  for (const s of SOCKETS) { const r = accepts(s.key, f); sockEls[s.key].classList.toggle('yes', r.ok); sockEls[s.key].classList.toggle('no', !r.ok); }
}
function moveDrag(ev) {
  drag.vx = ev.clientX - drag.x; drag.x = ev.clientX; drag.y = ev.clientY;
  let best = null, bd = 90;
  for (const s of SOCKETS) { const r = sockEls[s.key].getBoundingClientRect(), d = Math.hypot(ev.clientX - (r.left + r.width / 2), ev.clientY - (r.top + r.height / 2)) - r.width / 2 + 20; if (d < bd) { bd = d; best = s.key; } }
  if (best !== drag.hot) {
    if (drag.hot) { sockEls[drag.hot].classList.remove('hot'); restorePreview(); }
    drag.hot = best; why.hidden = true;
    if (best) {
      const r = accepts(best, drag.f); sockEls[best].classList.add('hot');
      why.textContent = (r.ok ? '✓ ' : '✕ ') + r.why; why.hidden = false;
      if (r.ok) { SND.yes(); previewEnc(best, drag.f); } else SND.no();
    }
  }
  if (!why.hidden) { why.style.left = ev.clientX + 16 + 'px'; why.style.top = ev.clientY + 18 + 'px'; }
}
function previewEnc(key, f) { setEnc(key, f, sockEls[key], true); }
function restorePreview() { if (!drag) return; const p = drag.prev; for (const k of ['color', 'size', 'ring', 'lanes']) if (enc[k] !== p[k]) { enc._paid = p._paid; setEnc(k, p[k], null, true); } if (enc.show !== p.show) setEnc('show', L.get(p.show), null, true); }
function endDrag() {
  const { card, f, hot } = drag; card.classList.remove('dragging'); why.hidden = true;
  for (const s of SOCKETS) sockEls[s.key].classList.remove('yes', 'no', 'hot');
  if (hot && accepts(hot, f).ok) { const r = sockEls[hot].getBoundingClientRect(); drag.gx = r.left + 10; drag.gy = r.top + 8; commitDrop(hot, f); setTimeout(() => ghost.hidden = true, 160); }
  else { restorePreview(); const r = card.getBoundingClientRect(); drag.flyBack = [r.left, r.top]; setTimeout(() => ghost.hidden = true, 320); }
  const d = drag; setTimeout(() => { if (drag === d) drag = null; }, 330); drag.done = true;
}
function animGhost(dt) {
  if (!drag || ghost.hidden) return;
  const tx = drag.done ? (drag.flyBack ? drag.flyBack[0] : drag.gx) : drag.hot && accepts(drag.hot, drag.f).ok ? lerp(drag.x, sockCenter(drag.hot)[0], .45) : drag.x + 12;
  const ty = drag.done ? (drag.flyBack ? drag.flyBack[1] : drag.gy) : drag.hot && accepts(drag.hot, drag.f).ok ? lerp(drag.y, sockCenter(drag.hot)[1], .45) : drag.y + 10;
  const k = RM ? 1 : Math.min(1, dt * 18); drag.gx += (tx - drag.gx) * k; drag.gy += (ty - drag.gy) * k;
  const tilt = clamp(drag.vx * 0.9, -14, 14); drag.vx *= 0.85;
  ghost.style.transform = `translate(${drag.gx}px,${drag.gy}px) rotate(${tilt}deg) scale(${drag.hot ? 1.06 : 1})`;
  // cable from the card's home in the deck to the ghost
  const r = drag.card.getBoundingClientRect();
  setCables([{ a: [r.left, r.top + r.height / 2], b: [drag.gx, drag.gy + 14], col: getComputedStyle(ghost).getPropertyValue('--lay') || '#888', live: true }]);
}
const sockCenter = k => { const r = sockEls[k].getBoundingClientRect(); return [r.left + r.width / 2 - 40, r.top + r.height / 2 - 14]; };
function commitDrop(key, f) {
  setEnc(key, f, sockEls[key]); SND.snap();
  const e = sockEls[key]; e.classList.remove('snap'); void e.offsetWidth; e.classList.add('snap');
  const card = deckCards[f.id]; if (card && body.dataset.look === 'a') { const cr = card.getBoundingClientRect(), sr = e.getBoundingClientRect(); flashCable([cr.left, cr.top + cr.height / 2], [sr.left + sr.width / 2, sr.bottom], f); }
}
function flashWhy(sock, text) { const r = sock.getBoundingClientRect(); why.textContent = '✕ ' + text; why.hidden = false; why.style.left = r.left + 'px'; why.style.top = r.bottom + 8 + 'px'; setTimeout(() => why.hidden = true, 2200); }
// ---- cables ----
const svg = $('#cables');
let cableTimer = 0, cableState = [];
function setCables(list) {
  cableState = list;
  svg.innerHTML = list.map(c => {
    const [ax, ay] = c.a, [bx2, by] = c.b, dx = Math.abs(bx2 - ax) * .5;
    const d = `M${ax},${ay} C${ax - dx},${ay} ${bx2},${by + Math.min(160, Math.abs(by - ay) + 60)} ${bx2},${by}`;
    return `<path class="glow" d="${d}" stroke="${c.col}"/><path class="core${c.live ? '' : ' solid'}" d="${d}" stroke="${c.col}"/>` +
      `<circle cx="${ax}" cy="${ay}" r="3.5" fill="${c.col}"/><circle cx="${bx2}" cy="${by}" r="4" fill="${c.col}"/>`;
  }).join('');
}
function flashCable(a, b, f) { const lay = f.kind === 'field' ? f.lays[0] : null; setCables([{ a, b, col: lay ? lay.color : '#888' }]); clearTimeout(cableTimer); cableTimer = setTimeout(() => setCables([]), 1600); }
function cableHover(f) {
  if (drag || body.dataset.look !== 'a') return; clearTimeout(cableTimer);
  if (!f) { setCables([]); return; }
  const card = deckCards[f.id]; if (!card) return; const cr = card.getBoundingClientRect(), list = [];
  for (const s of SOCKETS) { const b = s.key === 'show' ? enc.show === f.id : enc[s.key] && enc[s.key].id === f.id; if (!b) continue; const sr = sockEls[s.key].getBoundingClientRect(); list.push({ a: [cr.left, cr.top + cr.height / 2], b: [sr.left + sr.width / 2, sr.bottom], col: (f.lays && f.lays[0] || {}).color || '#888' }); }
  setCables(list);
}
function positionCables() { if (!drag) setCables([]); }
for (const s of SOCKETS) {
  const e = sockEls[s.key];
  e.addEventListener('mouseenter', () => { SND.hover(); const f = s.key === 'show' ? L.get(enc.show) : enc[s.key]; if (f && body.dataset.look === 'a') { const card = deckCards[f.id]; if (card) { card.scrollIntoView({ block: 'nearest', behavior: RM ? 'auto' : 'smooth' }); setTimeout(() => cableHover(f), RM ? 0 : 250); } } });
  e.addEventListener('mouseleave', () => cableHover(null));
  e.querySelector('.x').addEventListener('click', ev => { ev.stopPropagation(); setEnc(s.key, s.key === 'show' ? null : null, e); SND.tick(); });
  e.addEventListener('click', ev => { if (ev.target.closest('.legend')) return; if (body.dataset.look === 'b') openFan(s.key); else { const f = s.key === 'show' ? L.get(enc.show) : enc[s.key]; if (f && deckCards[f.id]) { const c = deckCards[f.id]; c.classList.remove('focusc'); void c.offsetWidth; c.classList.add('focusc'); c.classList.add('open'); } else openFan(s.key); } });
  e.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); openFan(s.key); } });
}

// ---- the fan (look B): click a socket, the fields it accepts fan out as cards ----
let fan = null;
function openFan(key) {
  closeFan(true);
  const box = $('#fan'), sr = sockEls[key].getBoundingClientRect(), wr = wrap.getBoundingClientRect();
  const pool = key === 'show' ? focuses : fields.filter(f => !f.rare || accepts(key, f).ok);
  const fits = [], nope = [];
  for (const f of pool) (accepts(key, f).ok ? fits : nope).push(f);
  if (key === 'size') { const al = FIELD['field:allowed']; const paid = { ...al, label: 'Expected paid so far', _paid: true, id: 'field:allowed' }; fits.splice(fits.indexOf(al) + 1, 0, paid); }
  box.hidden = false; box.innerHTML = '';
  const cx = sr.left + sr.width / 2 - wr.left, cy = sr.bottom - wr.top + 12;
  const sc = el('div', 'scrim'); sc.style.setProperty('--fx', cx + 'px'); sc.style.setProperty('--fy', cy + 'px'); box.append(sc);
  const n = fits.length, spread = Math.min(56, 6 + n * 3.4), half = Math.sin(Math.max(1, spread) / 2 * Math.PI / 180);
  const R = Math.min(1500, Math.max(300, Math.min(VW - 320, n * 78) / (2 * half)));
  const ax = clamp(cx, 130 + half * R, VW - 130 - half * R) || VW / 2;
  fan = { key, prev: { ...enc }, cards: [], kb: -1 };
  fits.forEach((f, k) => {
    const ang = n === 1 ? 0 : (k / (n - 1) - .5) * spread, rad = ang * Math.PI / 180;
    const x = ax + Math.sin(rad) * R - 75, y = cy + 46 + (1 - Math.cos(rad)) * R;
    const lay = f.kind === 'field' ? f.lays[0] : null;
    const c = el('div', 'fc', `<div class="rl">${L.glyph(f.kind)} ${esc(f.kind === 'focus' ? 'show' : (lay ? lay.label : '') + ' · ' + f.role + (f.unit ? ' · ' + f.unit : ''))}</div><div class="nm">${esc(f.label)}</div><div class="ab">${esc(f.about || f.why || '')}<br><span class="dim">${esc(accepts(key, f).why)}</span><br><span class="dim">${esc(f.source || f.id)}</span></div>`);
    c.style.setProperty('--lay', lay ? lay.color : 'var(--ink3)');
    const cur = key === 'show' ? enc.show === f.id : enc[key] && enc[key].id === f.id && !!enc._paid === !!f._paid; if (cur) c.classList.add('cur');
    c.style.left = x + 'px'; c.style.top = y + 'px';
    const rest = `rotate(${ang}deg)`, up = `translateY(-34px) scale(1.12) rotate(0deg)`;
    c.style.transform = RM ? rest : `translate(${cx - x - 75}px,${cy - y}px) scale(.3) rotate(0deg)`; c.style.opacity = RM ? 1 : 0;
    setTimeout(() => { c.style.transform = rest; c.style.opacity = 1; }, RM ? 0 : 20 + k * 18);
    c.onmouseenter = () => { c.style.transform = up; SND.hover(); setEnc(key, f, c, true); };
    c.onmouseleave = () => { c.style.transform = rest; };
    c.onclick = ev => { ev.stopPropagation(); fan.commit = true; setEnc(key, f, sockEls[key]); SND.snap(); closeFan(); };
    fan.cards.push({ c, f, rest, up });
    box.append(c);
  });
  const hint = el('div', 'fanhint', `${fits.length} fit ${SOCKETS.find(s => s.key === key).label}` + (nope.length ? ` · ${nope.length} don't (${esc(nope.slice(0, 3).map(f => f.label + ': ' + accepts(key, f).why.split(';').pop().trim()).join(' · '))}${nope.length > 3 ? '…' : ''})` : '') + ' · hover to preview, click to keep, Esc to cancel');
  hint.style.left = Math.max(8, cx - 40) + 'px'; hint.style.top = cy - 2 + 'px'; box.append(hint);
  sc.onclick = () => closeFan();
  SND.pick();
}
function closeFan(silent) {
  if (!fan) { $('#fan').hidden = true; return; }
  const f = fan; fan = null;
  if (!f.commit) { const p = f.prev; for (const k of ['color', 'size', 'ring', 'lanes']) if (enc[k] !== p[k] || (k === 'size' && enc._paid !== p._paid)) { enc._paid = p._paid; setEnc(k, p[k], null, true); refreshSocket(k); } if (enc.show !== p.show) setEnc('show', L.get(p.show), null, true); }
  const box = $('#fan');
  if (RM || silent) { box.hidden = true; box.innerHTML = ''; return; }
  for (const { c } of f.cards) { c.style.opacity = 0; c.style.transform += ' translateY(30px)'; }
  setTimeout(() => { if (!fan) { box.hidden = true; box.innerHTML = ''; } }, 260);
}

// ---- the recipe strip: the picture as rows ----
function recipeRows() {
  return SOCKETS.map(s => {
    const f = s.key === 'show' ? L.get(enc.show) : enc[s.key];
    if (!f) return [s.key, '', '', s.key === 'lanes' ? 'map layout from band/zone rows' : 'none'];
    if (f.kind === 'focus') return [s.key, f.id, '', 'focus row'];
    const how = s.key === 'color' ? (modeFor(f) ? modeFor(f).id : 'generated palette') : s.key === 'size' ? (enc._paid ? 'sizemode:paid (× paid ratio)' : sizeModeFor(f) ? sizeModeFor(f).id : 'generated sqrt scale') : s.key === 'ring' ? (modeFor(f) ? modeFor(f).id : 'generated palette') : 'stage rows + ' + (modeFor(f) ? modeFor(f).id : 'value counts');
    return [s.key, f.id, f.lays.map(l => l.id).join('+'), how];
  });
}
function renderRecipe(flash) {
  const r = $('#recipe'); const rows = recipeRows();
  r.innerHTML = `<div class="rline">${rows.filter(x => x[1]).map(([k, f]) => `<span class="k">${k}</span>=<b>${esc(f.replace(/^\w+:/, ''))}</b>`).join(' · ')}</div><div class="rh">Recipe · this picture as rows <button id="copyrec" title="Copy as CSV">Copy CSV</button><button id="foldrec" title="Keep it open">${r.classList.contains('pin') ? 'Unpin' : 'Pin'}</button></div><table>${rows.map(([k, f, l, h]) => `<tr data-k="${k}"${k === flash ? ' class="flash"' : ''}><td class="k">${k}</td><td class="f">${esc(f || '·')}</td><td class="k">${esc(l)}</td><td class="k">${esc(h)}</td></tr>`).join('')}</table>`;
  r.querySelectorAll('td.f').forEach(td => td.onclick = () => { const k = td.parentNode.dataset.k; sockEls[k].click(); });
  $('#copyrec').onclick = () => { const csv = 'encoding,field,layer,how\n' + rows.map(x => x.map(v => /[,"]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v).join(',')).join('\n'); try { navigator.clipboard.writeText(csv); $('#copyrec').textContent = 'Copied'; } catch (e) { $('#copyrec').textContent = 'Copy blocked'; } setTimeout(() => { const b = $('#copyrec'); if (b) b.textContent = 'Copy CSV'; }, 1400); };
  $('#foldrec').onclick = () => { r.classList.toggle('pin'); r.classList.toggle('open', r.classList.contains('pin')); renderRecipe(); };
  if (flash && !build.on) { r.classList.add('open'); clearTimeout(r._t); r._t = setTimeout(() => { if (!r.classList.contains('pin')) r.classList.remove('open'); }, 1800); }
}

// ===== 11. Hover: patients and crowds =====
const hover = { dot: null, zone: null };
let pinned = null;
const tip = $('#tip'), pcard = $('#pcard');
wrap.addEventListener('pointermove', ev => {
  if (drag || fan) return;
  const r = wrap.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
  let best = null, bd = 9 + SC * 2;
  for (let i = 0; i < N; i++) { if (D.a[i] < .05 || D.lit[i] < .5) continue; const d = Math.hypot(D.x[i] - x, D.y[i] - y); if (d < bd) { bd = d; best = i; } }
  if (best != null && zones[D.zone[best]].key === 'home') best = null;
  let zh = null;
  if (best == null) for (const [key, g] of groups) {
    const zi = key >> 4, ln = key & 15, [cx, cy] = center(zi, ln), P = zoneParams(zones[zi]);
    const R = (crowdSp(P, g.length) * Math.sqrt(g.length) * .5 + 14) * SC;
    if (((x - mx(cx)) / (R * P.ax)) ** 2 + ((y - my(cy)) / (R * P.ay)) ** 2 < 1) { zh = zi; break; }
  }
  if (best !== hover.dot) { hover.dot = best; if (best != null) SND.hover(); }
  hover.zone = zh;
  if (best != null) showPatient(best, tip, x, y);
  else if (zh != null) showZone(zh, x, y);
  else tip.hidden = true;
  wrap.style.cursor = best != null ? 'pointer' : 'default';
});
wrap.addEventListener('pointerleave', () => { hover.dot = null; hover.zone = null; tip.hidden = true; });
wrap.addEventListener('click', ev => {
  if (ev.target.closest('.sock,#recipe,#pcard,#finale,#tableview,#fan')) return;
  if (hover.dot != null) { pinned = hover.dot; const r = wrap.getBoundingClientRect(); showPatient(pinned, pcard, ev.clientX - r.left, ev.clientY - r.top, true); tip.hidden = true; SND.pick(); }
  else if (pinned != null) { pinned = null; pcard.hidden = true; }
});
function place(box, x, y) { box.hidden = false; const bw = box.offsetWidth, bh = box.offsetHeight; box.style.left = clamp(x + 16, 8, VW - bw - 8) + 'px'; box.style.top = clamp(y + 14, 60, VH - bh - 8) + 'px'; }
function showPatient(i, box, x, y, pin) {
  const it = items[i], tc = clock.t(U), tr = rel(it, tc);
  const rowsC = L.all('cardrow').filter(c => c.id.startsWith('cardrow:patient/') && c.shows_field);
  const fv = (f) => {
    const v = val(it, f, tr); if (v == null || v === '') return null;
    if (f.name === 'status') { const c = cats.find(c => c.in === 'colormode:status' && c.value === v); return c ? c.label : v; }
    if (f.name === 'dx') return it.a.dx + ' · ' + it.a.dx_desc;
    if (f.name === 'attending') return [it.a.ed_doc, it.a.pcp, it.a.attending].filter(Boolean).join(', ');
    if (f.unit === 'USD') return fmtMoney(v);
    if (f.unit) return v + ' ' + f.unit;
    if (f.name === 'payer') { const c = cats.find(c => c.in === 'colormode:payer' && c.value === v); return c ? c.label : v; }
    return String(v);
  };
  let html = `<div class="ph"><span style="color:${rgbCss(curColor(i, performance.now()))}">●</span> ${esc(it.id)}${pin ? '<button class="x" aria-label="Close">✕</button>' : ''}</div><div class="psub">${esc(it.a.age + ' · ' + it.a.sex + ' · ' + it.a.cond)} · now ${esc(zones[it.p[zoneAt(it, tr)].z].label)} · ${esc(fmtRel(tr))} in</div>`;
  for (const c of rowsC) {
    const f = FIELD[c.shows_field]; if (!f) continue; const v = fv(f); if (v == null) continue;
    const lay = L.layerOf(c)[0];
    html += `<div class="prow"><span class="ls" style="background:${lay ? lay.color : 'transparent'}"></span><span class="k">${esc(c.label)}</span><span class="v">${esc(v)}</span></div>`;
  }
  html += `<div class="znote">Card rows: cardrow:patient/* · synthetic patient · <a href="https://github.com/Free-William/Derpybase/blob/master/docs/33-how-we-make-synthetic-data.md" target="_blank" rel="noopener">how we make synthetic data</a></div>`;
  box.innerHTML = html; place(box, x, y);
  const xb = box.querySelector('.x'); if (xb) xb.onclick = () => { pinned = null; pcard.hidden = true; };
}
function showZone(zi, x, y) {
  const z = zones[zi], tc = clock.t(U), mix = new Map(); let n = 0, dwell = [];
  for (const [key, g] of groups) if ((key >> 4) === zi) for (const i of g) {
    n++; const it = items[i], v = String(enc.color ? val(it, enc.color, rel(it, tc)) : ''); mix.set(v, (mix.get(v) || 0) + 1); dwell.push(rel(it, tc) - D.entered[i]);
  }
  dwell.sort((a, b) => a - b); const med = dwell.length ? dwell[dwell.length >> 1] : 0;
  let conic = '', a0 = 0; const p = PAL.color;
  for (const [v, k] of mix) { const c = p && p.map && p.map.get(v); const col = c ? rgbCss(c.col) : '#999'; const a1 = a0 + k / Math.max(1, n) * 360; conic += `${col} ${a0}deg ${a1}deg,`; a0 = a1; }
  tip.innerHTML = `<div class="ph">${L.glyph('zone')} ${esc(z.label)} <span class="dim" style="font-weight:400;font-size:11px">${esc(z.band ? z.band.label : '')}</span></div>
  <div class="zstats"><div><b>${fmtNum(n)}</b>here now</div><div><b>${esc(fmtRel(med).replace('before', '–'))}</b>median time here</div>${n && p && p.map ? `<div style="width:34px;height:34px;border-radius:50%;background:conic-gradient(${conic.slice(0, -1)});-webkit-mask:radial-gradient(circle,transparent 9px,#000 10px);mask:radial-gradient(circle,transparent 9px,#000 10px)" title="Mix by ${esc(enc.color.label)}"></div>` : ''}</div>
  <div class="znote">${esc(z.note || '')}</div><div class="znote dim">${esc(z.id)} · only flows in and out of here stay lit</div>`;
  place(tip, x, y);
}

// ===== 12. Clock bar =====
const rib = $('#ribbon'), rc = rib.getContext('2d');
const census = {};
function buildCensus() {
  const n = 160, arr = new Float32Array(n);
  for (let k = 0; k < n; k++) { const u = k / (n - 1), tc = clock.t(u); let c = 0; for (const it of items) { if (!visible(it)) continue; const tr = rel(it, tc); if (tr < it.p[0].t) continue; const z = zones[it.p[zoneAt(it, tr)].z]; if (z.band && z.band.id === ER_BAND) c++; } arr[k] = c; }
  census[clock.key] = arr;
}
function drawRibbon() {
  const r = rib.getBoundingClientRect(), w = r.width, h = r.height, d = DPR;
  if (rib.width !== Math.round(w * d)) { rib.width = Math.round(w * d); rib.height = Math.round(h * d); }
  const c = rc; c.setTransform(d, 0, 0, d, 0, 0); c.clearRect(0, 0, w, h); drawRiver();
  const dk = dark(), x0 = 6, x1 = w - 6, X = u => x0 + clamp((u + clock.pre) / (1 + clock.pre), 0, 1) * (x1 - x0);
  const top = 6, bot = h - 14;
  const cs = census[clock.key];
  if (cs) { const mxv = Math.max(...cs); c.beginPath(); c.moveTo(X(0), bot); cs.forEach((v, k) => c.lineTo(X(k / (cs.length - 1)), bot - v / mxv * (bot - top - 4))); c.lineTo(X(1), bot); c.closePath(); c.fillStyle = dk ? 'rgba(240,138,110,.16)' : 'rgba(231,111,81,.14)'; c.fill(); }
  c.fillStyle = dk ? 'rgba(255,255,255,.06)' : 'rgba(0,0,0,.05)'; roundRect(c, x0, bot - 3, x1 - x0, 6, 3); c.fill();
  const g = c.createLinearGradient(x0, 0, X(U), 0); g.addColorStop(0, dk ? '#6aa2ff' : '#2f6fde'); g.addColorStop(1, dk ? '#a98fff' : '#6a4ce2');
  c.fillStyle = g; roundRect(c, x0, bot - 3, Math.max(6, X(U) - x0), 6, 3); c.fill();
  for (const b of clock.beats) { const xb = X(clock.u(b.t0)); c.fillStyle = dk ? 'rgba(255,255,255,.18)' : 'rgba(0,0,0,.14)'; c.fillRect(xb, bot - 6, 1, 3); }
  c.font = '10px Inter,system-ui,sans-serif'; c.textAlign = 'center';
  for (const t of clock.ticks) { const xt = X(clock.u(t.t)); c.fillStyle = dk ? '#7b7a88' : '#8a8a93'; c.fillRect(xt, bot + 3, 1, 3); if (t.rib || w > 700) c.fillText(t.label, xt, h - 1); }
  if (clock.key === 'wall') { c.textAlign = 'center'; for (let dd = 0; dd < 7; dd++) { c.fillStyle = dk ? '#7b7a88' : '#8a8a93'; c.fillText(DATA.week.names[dd], X((dd + .5) / 7), h - 1); c.fillRect(X(dd / 7), bot + 3, 1, 4); } }
  if (clock.knee) { const kx = X(clock.knee.u); c.strokeStyle = dk ? 'rgba(255,255,255,.35)' : 'rgba(28,28,33,.35)'; c.setLineDash([2, 2]); c.beginPath(); c.moveTo(kx, top); c.lineTo(kx, bot); c.stroke(); c.setLineDash([]); if (w > 420) { c.textAlign = 'right'; c.fillStyle = dk ? '#a9a8b6' : '#55555e'; c.fillText(clock.row.knee_label || '', kx - 4, top + 8); } }
  const ux = X(U); c.fillStyle = dk ? '#fff' : '#1c1c21'; c.beginPath(); c.arc(ux, bot, 6, 0, 7); c.fill(); c.fillStyle = dk ? '#1c1d26' : '#fff'; c.beginPath(); c.arc(ux, bot, 2.5, 0, 7); c.fill();
}
let scrub = null;
$('#ribbonwrap').addEventListener('pointerdown', ev => {
  const r = rib.getBoundingClientRect(); const toU = cx => (clamp((cx - r.left - 6) / (r.width - 12), 0, 1)) * (1 + clock.pre) - clock.pre;
  scrub = { last: ev.clientX, v: 0, was: playing }; playing = false; U = toU(ev.clientX); SND.tick();
  const mv = m => { const nu = toU(m.clientX); scrub.v = (nu - U) * 60; U = nu; };
  const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); scrub.coast = true; setTimeout(() => { if (scrub && scrub.was) playing = true; scrub = null; updPlay(); saveHash(); }, RM ? 0 : 500); };
  addEventListener('pointermove', mv); addEventListener('pointerup', up);
});
function updPlay() { $('#b-play').textContent = playing ? '❚❚' : '▶'; $('#b-play').setAttribute('aria-label', playing ? 'Pause' : 'Play'); }
$('#b-play').onclick = () => { playing = !playing; if (U >= 1) U = -clock.pre; updPlay(); SND.tick(); };
const cp = $('#clockpick'); cp.innerHTML = '<span class="pill"></span>';
for (const c of clocks) { const b = el('button', '', esc(c.label)); b.dataset.k = c.id.slice(6); b.title = c.why || ''; b.setAttribute('role', 'radio'); b.onclick = () => setClock(b.dataset.k); cp.append(b); }
function movePill() { const b = cp.querySelector(`button[data-k="${clock.key}"]`), p = cp.querySelector('.pill'); if (!b) return; p.style.left = b.offsetLeft + 'px'; p.style.width = b.offsetWidth + 'px'; cp.querySelectorAll('button').forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-checked', x === b); }); }
function setClock(k) {
  if (clock.key === k) return; clock = CK[k]; U = -clock.pre; buildTransitions(); ribW.clear(); if (!census[k]) buildCensus();
  for (let i = 0; i < N; i++) if (!D.placed[i]) continue; else if (!visible(items[i])) D.a[i] = 0;
  movePill(); toast(clock.row.toast); saveHash(); SND.tick(); $('#finale').hidden = true;
}
function toast(s) { showTicker([{ r: '', a: s }], 2600); }
function clockText(tc) {
  if (clock.key === 'wall') { if (tc < 0) return 'Sun 23:' + String(60 + Math.round(tc)).padStart(2, '0'); const d = Math.floor(tc / 1440), m = tc % 1440; return DATA.week.names[Math.min(6, d)] + ' ' + String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(Math.floor(m % 60)).padStart(2, '0'); }
  return tc < 0 ? 'before' : fmtRel(tc);
}
let beatShown = '', beatFocus = null;
function updateBeat() {
  const tc = clock.t(U), b = clock.beats.find(b => tc >= b.t0 && tc < b.t1);
  const txt = b ? fillBeat(lanes && b.lanes ? b.lanes : b.text) : '';
  if (txt !== beatShown) { beatShown = txt; $('#beat').innerHTML = txt ? `<span>${esc(txt)}</span>` : ''; }
  // a caption that talks about a focus lights it while it plays (unless the person picked one)
  const want = b && b.shows && playing && !userShow ? b.shows : null;
  if (want !== beatFocus) { beatFocus = want; if (!userShow) setEnc('show', want ? L.get(want) : null, sockEls.show, true); }
}
let userShow = false;

// ===== 13. Day 30 card (outcome rows) and table view =====
function showFinale() {
  const f = $('#finale'); if (!f.hidden) return;
  const outs = L.all('outcome'), chans = cats.filter(c => c.in === 'colormode:channel');
  const T = L.get('text:finale_title'), Sb = L.get('text:finale_sub'), No = L.get('text:finale_note');
  let html = `<div class="fh">${esc(T ? T.text : 'Day 30')}</div><div class="fs">${esc(Sb ? Sb.text : '')}</div>`;
  for (const ch of chans) {
    const its = items.filter(it => !it.lead && it.a.channel === ch.value), n = its.length; if (!n) continue;
    html += `<div class="frow"><span>${esc(ch.finale_label || ch.short || ch.label)}</span><div class="fbar">${outs.map(o => { const k = its.filter(it => it.outcome === o.id.slice(8)).length; return k ? `<span title="${esc(o.label)}: ${k}" style="flex-grow:${k};background:${o.color}"></span>` : ''; }).join('')}</div><span class="dim">${n}</span></div>`;
  }
  html += `<div class="fleg">${outs.map(o => `<span><i style="background:${o.color}"></i>${esc(o.label)}</span>`).join('')}</div><div class="fnote">${esc(No ? No.text : '')} From outcome:* rows.</div>`;
  f.innerHTML = html; f.hidden = false;
}
function showTable() {
  const t = $('#tableview'); if (!t.hidden) { t.hidden = true; $('#b-table').classList.remove('on'); return; }
  const tc = clock.t(U), f = enc.color; const p = PAL.color;
  let html = `<div class="fh">Table view</div><div class="fs">Everyone in view at ${esc(clockText(tc))}, by place${f ? ' and ' + esc(f.label) : ''}</div><table><tr><th>Place</th><th>Band</th><th class="n">Now</th>${f && p && p.map ? [...p.map.values()].slice(0, 6).map(c => `<th class="n">${esc(c.label)}</th>`).join('') : ''}</tr>`;
  for (let zi = 0; zi < zones.length; zi++) {
    const z = zones[zi]; let n = 0; const cnt = new Map();
    for (const [key, g] of groups) if ((key >> 4) === zi) for (const i of g) { n++; if (f) { const v = String(val(items[i], f, rel(items[i], tc))); cnt.set(v, (cnt.get(v) || 0) + 1); } }
    html += `<tr><td>${esc(z.label)}</td><td>${esc(z.band ? z.band.short : '')}</td><td class="n">${fmtNum(n)}</td>${f && p && p.map ? [...p.map.keys()].slice(0, 6).map(k => `<td class="n">${fmtNum(cnt.get(k) || 0)}</td>`).join('') : ''}</tr>`;
  }
  t.innerHTML = html + '</table>'; t.hidden = false; $('#b-table').classList.add('on');
}

// ===== 14. Find (field-aware: payer:EC, esi:1, or any text) =====
const fh = L.get('text:search_hint'); $('#find').placeholder = (fh ? fh.text : 'Find') + '  esi:1';
$('#find').addEventListener('input', ev => {
  const q = ev.target.value.trim().toLowerCase();
  if (!q) { findFn = null; return; }
  const m = q.match(/^([\w ]+?)\s*[:=]\s*(.+)$/);
  if (m) {
    const f = fields.find(f => f.name.toLowerCase() === m[1] || f.label.toLowerCase() === m[1]);
    if (f) { findFn = it => String(it.a[f.name] ?? '').toLowerCase() === m[2] || String(it.a[f.name] ?? '').toLowerCase().includes(m[2]); return; }
  }
  findFn = it => it.id.toLowerCase().includes(q) || [it.a.dx, it.a.dx_desc, it.a.payer, it.a.cond, it.a.channel, it.a.ed_doc, it.a.attending, it.a.pcp, it.a.snf_name].some(v => v && String(v).toLowerCase().includes(q));
});

// ===== 15. Assemble: watch the picture build itself from rows =====
const build = { rev: { band: bands.map(() => 1), zone: zones.map(() => 1), dots: 1, flows: 1, lanes: 1 }, dotScale: 1, rain: false, on: false };
const tick = $('#ticker');
function showTicker(lines, ms) {
  tick.innerHTML = lines.map(l => `<div class="tl">${l.r ? `<span class="r">${esc(l.r)}</span> ` : ''}<span class="a">${esc(l.a)}</span></div>`).join('') + (build.on ? '<div class="skip">click or press any key to skip</div>' : '');
  clearTimeout(tick._t); if (ms) tick._t = setTimeout(() => tick.innerHTML = '', ms);
}
let buildSteps = [];
function assemble() {
  if (RM) return finishBuild();
  closeFan(true); build.on = true; build.rain = true; userShow = false;
  build.rev.band = bands.map(() => 0); build.rev.zone = zones.map(() => 0); build.rev.dots = 0; build.rev.flows = 0;
  for (let i = 0; i < N; i++) { D.placed[i] = 0; D.a[i] = 0; }
  for (const k of ['color', 'size', 'ring', 'lanes']) enc[k] = null; enc.show = 'focus:all'; PAL = { color: null, ring: null, lanes: null }; lanes = null;
  SOCKETS.forEach(s => refreshSocket(s.key)); renderRecipe(); markBound();
  $('#sockets').style.opacity = 0; $('#recipe').style.opacity = 0;
  U = -clock.pre; playing = false; updPlay();
  const t0 = performance.now(), steps = [];
  const at = (ms, fn) => steps.push({ t: t0 + ms, fn });
  at(0, () => showTicker([{ r: 'objects.csv', a: L.rows.toLocaleString() + ' rows · ' + L.all('kind').length + ' kinds · ' + fields.length + ' fields · 2 layers' }]));
  bands.forEach((b, k) => at(500 + k * 260, () => { build.rev.bandT = build.rev.bandT || []; build.rev.bandT[k] = performance.now(); showTicker([{ r: b.id, a: `x0=${b.x0} x1=${b.x1} tint=${b.tint}  →  draws “${b.label}”` }]); SND.tick(); }));
  zones.forEach((z, k) => at(1900 + k * 110, () => { build.rev.zoneT = build.rev.zoneT || []; build.rev.zoneT[k] = performance.now(); if (k % 3 === 0) { showTicker([{ r: z.id, a: `in=${z.in} x=${z.x} y=${z.y}  →  “${z.label}”` }]); SND.tick(); } }));
  at(3700, () => { build.rev.dotsT = performance.now(); showTicker([{ r: 'journeys.json', a: fmtNum(items.filter(visible).length) + ' synthetic patients, each with a path of zone rows' }]); });
  const bind = (ms, key, f, line) => at(ms, () => { $('#sockets').style.opacity = 1; setEnc(key, f, sockEls[key]); SND.snap(); const e = sockEls[key]; e.classList.remove('snap'); void e.offsetWidth; e.classList.add('snap'); showTicker([{ r: line[0], a: line[1] }]); });
  bind(5000, 'color', initial.color, [(modeFor(initial.color) || {}).id || initial.color.id, `colors_by=${initial.color.id}  →  Colour socket (${cats.filter(c => c.in === (modeFor(initial.color) || {}).id).length} value rows)`]);
  if (initial.size) bind(5900, 'size', initial.size, [(sizeModeFor(initial.size) || {}).id || initial.size.id, `sizes_by=${initial.size.id}  →  Size socket`]);
  if (initial.ring) bind(6700, 'ring', initial.ring, ['setting:zone_ring', `rings_by=${L.get('setting:zone_ring').rings_by}  →  Ring socket`]);
  at(7500, () => { build.rev.flowsT = performance.now(); $('#recipe').style.opacity = 1; renderRecipe(); showTicker([{ r: 'clock:' + clock.key, a: (clock.row.why || '') + '  →  press play, or drag a field onto a socket' }]); });
  if (initial.lanes) bind(7600, 'lanes', initial.lanes, [initial.lanes.id, 'Lanes socket']);
  if (initial.show !== 'focus:all') bind(7700, 'show', L.get(initial.show), [initial.show, 'Show socket']);
  at(8300, () => finishBuild(true));
  buildSteps = steps;
}
function runBuild(now) {
  if (!build.on) return;
  while (buildSteps.length && buildSteps[0].t <= now) buildSteps.shift().fn();
  const rv = build.rev;
  if (rv.bandT) rv.band = bands.map((b, k) => rv.bandT[k] ? ease((now - rv.bandT[k]) / 500) : 0);
  if (rv.zoneT) rv.zone = zones.map((z, k) => rv.zoneT[k] ? ease((now - rv.zoneT[k]) / 400) : 0);
  if (rv.dotsT) rv.dots = ease((now - rv.dotsT) / 900);
  if (rv.flowsT) rv.flows = ease((now - rv.flowsT) / 700);
  drawBG();
}
function finishBuild(natural) {
  build.on = false; build.rain = false; buildSteps = [];
  build.rev = { band: bands.map(() => 1), zone: zones.map(() => 1), dots: 1, flows: 1, lanes: 1 };
  $('#sockets').style.opacity = 1; $('#recipe').style.opacity = 1;
  for (const k of ['color', 'size', 'ring', 'lanes']) if ((enc[k] || null) !== (initial[k] || null)) { if (k === 'size') enc._paid = false; setEnc(k, initial[k], null, true); }
  if (enc.show !== initial.show) setEnc('show', L.get(initial.show), null, true);
  SOCKETS.forEach(s => refreshSocket(s.key)); renderRecipe(); markBound(); drawBG();
  if (natural) { playing = !H.has('u'); updPlay(); setTimeout(() => { if (!build.on) tick.innerHTML = ''; }, 2600); } else { tick.innerHTML = ''; if (!H.has('u')) { playing = true; updPlay(); } }
}
addEventListener('keydown', ev => { if (build.on && !ev.ctrlKey && !ev.metaKey) { finishBuild(); ev.preventDefault(); } }, true);
addEventListener('pointerdown', ev => { if (build.on && !ev.target.closest('#b-build')) finishBuild(); }, true);

// ===== 16. Looks, theme, keys, hash =====
function setLook(l) {
  body.dataset.look = l; $('#b-look .lbl').textContent = l === 'a' ? 'Look A · Deck' : 'Look B · Fan'; closeFan(true); setCables([]);
  setTimeout(resize, 480); saveHash();
}
$('#b-look').onclick = () => { setLook(body.dataset.look === 'a' ? 'b' : 'a'); SND.tick(); };
$('#b-theme').onclick = () => { body.dataset.theme = dark() ? 'light' : 'dark'; try { localStorage.setItem('js-r2-theme', body.dataset.theme); } catch (e) { } PAL.color = paletteFor(enc.color); PAL.ring = paletteFor(enc.ring); if (enc.lanes) buildLanes(); drawBG(); refreshSocket('color'); saveHash(); SND.tick(); };
$('#b-sound').onclick = () => { $('#b-sound').classList.toggle('on', SND.toggle()); };
$('#b-sound').classList.toggle('on', SND.on);
$('#b-build').onclick = ev => { ev.stopPropagation(); assemble(); };
$('#b-table').onclick = showTable;
addEventListener('keydown', ev => {
  if (ev.target.closest('input')) { if (ev.key === 'Escape') ev.target.blur(); return; }
  const k = ev.key;
  if (k === 'Escape') { closeFan(); pinned = null; pcard.hidden = true; $('#finale').hidden = true; }
  else if (k === ' ') { ev.preventDefault(); $('#b-play').click(); }
  else if (k === 'l' || k === 'L') $('#b-look').click();
  else if (k === 'd' || k === 'D') $('#b-theme').click();
  else if (k === 'm' || k === 'M') $('#b-sound').click();
  else if (k === 't' || k === 'T') showTable();
  else if (k === 'r' || k === 'R') assemble();
  else if (k === 'k' || k === 'K') $('#b-skin').click();
  else if (k === '[') $('#deckpin').click();
  else if (k === '/') { ev.preventDefault(); $('#find').focus(); }
  else if (fan && (k === 'ArrowLeft' || k === 'ArrowRight' || k === 'Enter')) {
    ev.preventDefault();
    if (k === 'Enter' && fan.kb >= 0) { fan.cards[fan.kb].c.click(); return; }
    fan.cards.forEach(x => { x.c.classList.remove('kb'); x.c.style.transform = x.rest; });
    fan.kb = clamp(fan.kb + (k === 'ArrowLeft' ? -1 : 1), 0, fan.cards.length - 1); const x = fan.cards[fan.kb]; x.c.classList.add('kb'); x.c.style.transform = x.up; setEnc(fan.key, x.f, x.c, true);
  }
  else if (k === 'ArrowRight' || k === 'ArrowLeft') { U = clamp(U + (k === 'ArrowRight' ? .01 : -.01), -clock.pre, 1); }
});
// once a person picks Show, captions stop switching it
const _setEnc = setEnc;
setEnc = function (key, f, fromEl, preview) { if (key === 'show' && !preview && !build.on) userShow = !!(f && f.id !== 'focus:all'); return _setEnc(key, f, fromEl, preview); };
let hashT = 0;
function saveHash() {
  clearTimeout(hashT); hashT = setTimeout(() => {
    const h = new URLSearchParams();
    if (body.dataset.look !== 'a') h.set('look', body.dataset.look);
    if (enc.color) h.set('c', enc.color.name); h.set('s', enc.size ? enc.size.name : ''); if (enc.ring) h.set('r', enc.ring.name);
    if (enc.lanes) h.set('l', enc.lanes.name); if (enc.show !== 'focus:all') h.set('f', enc.show.slice(6));
    if (clock.key !== 'aligned') h.set('clock', clock.key); if (body.dataset.bg && body.dataset.bg !== 'studio') h.set('skin', body.dataset.bg); if (dark()) h.set('theme', 'dark');
    if (!playing) h.set('u', U.toFixed(4));
    try { history.replaceState(null, '', '#' + h.toString()); } catch (e) { }
  }, 300);
}

// ===== skins: Meat, Pasta, Papercraft (Will 07:16Z) =====
// Synthesis: Will found the round 2 skins same-y except Gemini's bacon, so the skins are Studio and Bacon (Gemini's shader behind Claude's meat marks)
const SKINS = ['studio', 'bacon'], SKIN_LABEL = { studio: 'Studio', bacon: 'Bacon' }; let baconOK = false; try { baconOK = Bacon.init($('#mapwrap')); } catch (e) { baconOK = false; }
function setSkin(k) { body.dataset.skin = k === 'bacon' ? 'meat' : k; body.dataset.bg = k; Bacon.set(k === 'bacon' && baconOK); build.dotScale = k === 'bacon' ? 1.5 : 1; G.setSkin(k === 'bacon' ? 1 : 0); $('#b-skin .lbl').textContent = SKIN_LABEL[k]; drawBG(); saveHash(); }
$('#b-skin').onclick = () => { setSkin(SKINS[(SKINS.indexOf(body.dataset.bg || 'studio') + 1) % SKINS.length]); SND.snap(); };
// ===== 17. Go =====
let theme = H.get('theme'); if (!theme) try { theme = localStorage.getItem('js-r2-theme'); } catch (e) { }
if (!theme && matchMedia('(prefers-color-scheme: dark)').matches) theme = 'dark';
body.dataset.theme = theme === 'dark' ? 'dark' : 'light';
body.dataset.look = H.get('look') === 'b' ? 'b' : 'a';
$('#b-look .lbl').textContent = body.dataset.look === 'a' ? 'Look A · Deck' : 'Look B · Fan';
$('#subtitle').textContent = `${fmtNum(DATA.items.filter(x => !x[1]).length)} synthetic patients from one week, followed 30 days. Every control is read from layer rows.`;
setSkin(SKINS.includes(H.get('skin')) ? H.get('skin') : 'studio'); renderDeck(); buildTransitions(); buildCensus(); movePill(); updPlay();
resize(); addEventListener('resize', resize);
let last = performance.now(), frames = 0;
const skipBuild = H.has('nobuild') || H.has('u') || RM;
if (skipBuild) { finishBuild(); playing = !H.has('u'); updPlay(); } else assemble();
// ===== Synthesis: route ledger (ChatGPT/Codex), calm (Gemini), time river (Claude round 1), credits =====
const OUTS = L.all('outcome'), CHANS = cats.filter(c => c.in === 'colormode:channel');
function routes() {
  const box = $("#routes"), w = 380, h = 250, n = items.filter(it => !it.lead), tot = n.length, gap = 6;
  const L0 = CHANS.map(c => ({ id: c.value || c.label, label: c.short || c.label, col: c.color, n: n.filter(it => it.a.channel === (c.value || c.label)).length })).filter(x => x.n);
  const R0 = OUTS.map(o => ({ id: o.id.slice(8), label: o.label, col: o.color, n: n.filter(it => it.outcome === o.id.slice(8)).length })).filter(x => x.n);
  const sc = (h - gap * (Math.max(L0.length, R0.length) - 1)) / tot; let y = 0; L0.forEach(a => { a.y = y; a.yy = y; y += a.n * sc + gap; }); y = 0; R0.forEach(b => { b.y = y; b.yy = y; y += b.n * sc + gap; });
  const xl = 104, xr = w - 140; let paths = '';
  for (const a of L0) for (const b of R0) { const k = n.filter(it => it.a.channel === a.id && it.outcome === b.id).length; if (!k) continue; const t = k * sc, y0 = a.yy + t / 2, y1 = b.yy + t / 2; a.yy += t; b.yy += t;
    paths += `<path d="M${xl},${y0} C${(xl + xr) / 2},${y0} ${(xl + xr) / 2},${y1} ${xr},${y1}" stroke="${a.col}" stroke-width="${Math.max(1, t)}" data-a="${esc(a.id)}" data-b="${esc(b.id)}" data-k="${k}"><title>${esc(a.label)} → ${esc(b.label)}: ${k}</title></path>`; }
  box.querySelector('svg').innerHTML = paths + L0.map(a => `<rect x="${xl - 6}" y="${a.y}" width="6" height="${Math.max(1, a.n * sc)}" fill="${a.col}"/><text x="${xl - 10}" y="${a.y + a.n * sc / 2 + 4}" text-anchor="end">${esc(a.label)} ${a.n}</text>`).join('') +
    R0.map(b => `<rect x="${xr}" y="${b.y}" width="6" height="${Math.max(1, b.n * sc)}" fill="${b.col}"/><text x="${xr + 10}" y="${b.y + b.n * sc / 2 + 4}">${esc(b.label.length > 18 ? b.label.slice(0, 17) + '…' : b.label)} ${b.n}</text>`).join('');
  box.querySelectorAll('path').forEach(pth => {
    const pick = it => it.a.channel === pth.dataset.a && it.outcome === pth.dataset.b;
    pth.onmouseenter = () => { if (!box.dataset.pin) routePick = pick; SND.hover(); box.querySelector('.rnote').textContent = `${pth.dataset.k} patients: ${pth.dataset.a} → ${pth.querySelector('title').textContent.split('→ ')[1].split(':')[0]} · lit on the map`; };
    pth.onmouseleave = () => { if (!box.dataset.pin) routePick = null; };
    pth.onclick = () => { if (box.dataset.pin === pth.dataset.a + '|' + pth.dataset.b) { delete box.dataset.pin; routePick = null; box.querySelectorAll('path').forEach(q => q.classList.remove('on')); } else { box.dataset.pin = pth.dataset.a + '|' + pth.dataset.b; routePick = pick; box.querySelectorAll('path').forEach(q => q.classList.toggle('on', q === pth)); } SND.pick(); };
  });
}
$('#b-routes').onclick = () => { const b = $('#routes'); b.hidden = !b.hidden; $('#b-routes').classList.toggle('on', !b.hidden); if (!b.hidden) routes(); else { routePick = null; delete b.dataset.pin; } SND.tick(); };
$('#b-calm').onclick = () => { calm = !calm; $('#b-calm').classList.toggle('on', calm); SND.tick(); }; $('#b-calm').classList.toggle('on', calm);
$('#b-credits').onclick = () => { const t = $('#credits'); t.hidden = !t.hidden; if (!t.hidden) t.innerHTML = `<div class="fh">Who had each idea</div><div class="fs">Synthesis of Will's V01 picks: Claude round 1, and round 2 from Claude, ChatGPT/Codex and Gemini</div><table><tr><th>Idea</th><th>From</th><th>Here</th></tr>${SYN.map(r => `<tr><td>${esc(r.idea)}</td><td>${esc(r.from)}</td><td>${esc(r.here)}</td></tr>`).join('')}</table>`; };
// time river (Claude round 1): share of patients in each band across the clock, drawn behind the scrubber
const BANDS = L.all('band'); let river = null;
function buildRiver() { const n = 120, out = BANDS.map(() => new Float32Array(n)); for (let k = 0; k < n; k++) { const tc = clock.t(k / (n - 1)); for (const it of items) { if (!visible(it)) continue; const tr = rel(it, tc); if (tr < it.p[0].t) continue; const z = zones[it.p[zoneAt(it, tr)].z]; const bi = z.band ? BANDS.indexOf(z.band) : -1; if (bi >= 0) out[bi][k]++; } } river = { key: clock.key, out }; }
function drawRiver() {
  if (!$('#b-river').classList.contains('on')) return; if (!river || river.key !== clock.key) buildRiver();
  const r = rib.getBoundingClientRect(), w = r.width, h = r.height, c = rc, x0 = 6, x1 = w - 6, top = 2, bot = h - 14, n = river.out[0].length;
  c.save(); c.setTransform(DPR, 0, 0, DPR, 0, 0); c.globalAlpha = dark() ? .28 : .22; const X = k => x0 + clamp(((k / (n - 1)) + clock.pre) / (1 + clock.pre), 0, 1) * (x1 - x0);
  const sum = Array.from({ length: n }, (_, k) => river.out.reduce((s, a) => s + a[k], 0) || 1); let base = new Float32Array(n);
  river.out.forEach((a, bi) => { c.beginPath(); for (let k = 0; k < n; k++) c.lineTo(X(k), bot - (base[k] + a[k]) / sum[k] * (bot - top)); for (let k = n - 1; k >= 0; k--) c.lineTo(X(k), bot - base[k] / sum[k] * (bot - top)); c.closePath(); c.fillStyle = BANDS[bi].color || ['#2a9d8f', '#e76f51', '#4b3fd1', '#f2a600', '#8a8a93'][bi % 5]; c.fill(); for (let k = 0; k < n; k++) base[k] += a[k]; });
  c.restore();
}
$('#b-river').onclick = () => { $('#b-river').classList.toggle('on'); SND.tick(); };
function frame(now) {
  Bacon.draw(calm || RM);
  const dt = Math.min(1 / 20, (now - last) / 1000); last = now; frames++;
  runBuild(now);
  if (playing && !build.on) {
    if (U >= 1) { holdT += dt; if (clock.key === 'aligned') showFinale(); if (holdT > (clock.hold || .1) * clock.loop) { holdT = 0; U = -clock.pre; $('#finale').hidden = true; } }
    else U = Math.min(1, U + dt / clock.loop);
  } else if (scrub && scrub.coast && !RM) { U = clamp(U + scrub.v * dt, -clock.pre, 1); scrub.v *= Math.pow(.02, dt); }
  if (U < .99 && !$('#finale').hidden && playing) $('#finale').hidden = true;
  step(now, dt); flows(now, dt); render(now);
  if (frames % 3 === 0) updateKpis(dt * 3);
  liveLegend(now); updateBeat(); drawRibbon(); animGhost(dt);
  const tc = clock.t(U); $('#bigclock').textContent = clockText(tc); $('#clockwhy').textContent = (clock.key === 'aligned' ? 'since first contact · ' : '') + (clock.row.why || '');
  requestAnimationFrame(frame);
}
window.__studio = { enc, setEnc: (k, id) => setEnc(k, k === 'show' ? L.get(id) : FIELD[id], sockEls[k]), openFan, items, L, gpu: G.kind, get U() { return U; }, set U(v) { U = v; }, finishBuild, frames: () => frames };
requestAnimationFrame(frame);
})();
