// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Rowyard's engine. It knows nothing about any level: levels, machines, the words in their sentences, the dictionary,
// the orders and the player's own layout all arrive as rows. A delivery is worked out as a dataflow over the tiles
// (the factory is a query plan you can walk around in), so the answer never depends on animation timing.
// Runs in a browser (window.RowyardCore) and in node (require).
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(); else root.RowyardCore = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const DIRS = {E: [1, 0], S: [0, 1], W: [-1, 0], N: [0, -1]}, TURN = ['E', 'S', 'W', 'N'], OPP = {E: 'W', W: 'E', N: 'S', S: 'N'};
  const key = (x, y) => x + ',' + y;

  function parseCSV(text) {
    const out = []; let row = [], cell = '', q = false;
    for (let i = 0; i < text.length; i++) { const c = text[i];
      if (q) { if (c === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += c; }
      else if (c === '"') q = true;
      else if (c === ',') { row.push(cell); cell = ''; }
      else if (c === '\n' || c === '\r') { if (c === '\r' && text[i + 1] === '\n') i++; row.push(cell); cell = ''; if (row.length > 1 || row[0] !== '') out.push(row); row = []; }
      else cell += c; }
    if (cell !== '' || row.length) { row.push(cell); out.push(row); }
    if (!out.length) return [];
    const head = out[0]; return out.slice(1).map(r => { const o = {}; head.forEach((h, i) => { o[h] = r[i] === undefined ? '' : r[i]; }); return o; });
  }
  function toCSV(cols, rows) {
    const esc = v => { v = v === undefined || v === null ? '' : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    return [cols.join(',')].concat(rows.map(r => cols.map(c => esc(r[c])).join(','))).join('\n') + '\n';
  }

  // ---- the model: every table of rows folded into one object the page and the tests read
  function sentenceParts(s) { const parts = []; let last = 0; s.replace(/\{(\w+)\}/g, (m, name, at) => { if (at > last) parts.push({text: s.slice(last, at)}); parts.push({slot: name}); last = at + m.length; return m; });
    if (last < s.length) parts.push({text: s.slice(last)}); return parts; }
  function model(R) {
    const verbs = {}; for (const v of R.verbs) { ((verbs[v.kind] = verbs[v.kind] || {})[v.slot] = verbs[v.kind][v.slot] || []).push({word: v.word, means: v.means}); }
    const machines = {}; for (const m of R.machines) { const parts = sentenceParts(m.sentence);
      machines[m.kind] = {kind: m.kind, title: m.title, glyph: m.glyph, placed: m.placed === 'yes', about: m.about, parts,
        slots: parts.filter(p => p.slot).map(p => ({name: p.slot, type: (verbs[m.kind] || {})[p.slot] ? 'word' : /^col/.test(p.slot) ? 'col' : p.slot === 'val' ? 'val' : 'text', words: ((verbs[m.kind] || {})[p.slot] || []).map(w => w.word)}))}; }
    const levels = R.levels.map(l => ({id: l.level, n: +l.n, title: l.title, brief: l.brief, hint: l.hint, w: +l.w, h: +l.h, tools: l.tools.split('|').filter(Boolean), deliveries: +l.deliveries,
      fixed: R.tiles.filter(t => t.level === l.level).map(t => ({x: +t.x, y: +t.y, kind: t.kind, dir: t.dir, name: t.name, fixed: true, set: {}})),
      sources: {}, orders: [], dict: {}})).sort((a, b) => a.n - b.n);
    const by = {}; levels.forEach(l => { by[l.id] = l; });
    for (const s of R.source_rows) { const l = by[s.level]; if (!l) continue; const t = l.sources[s.source] = l.sources[s.source] || []; let r = t.find(x => x.row === s.row);
      if (!r) t.push(r = {row: s.row, since: +s.delivery || 1, v: {}}); r.v[s.attr] = s.value; }
    for (const o of R.orders) { const l = by[o.level]; if (!l) continue; let r = l.orders.find(x => x.row === o.row && x.delivery === o.delivery);
      if (!r) l.orders.push(r = {row: o.row, delivery: o.delivery, v: {}}); r.v[o.attr] = o.value; }
    for (const d of R.dictionary) { const l = by[d.level]; if (!l) continue; if (d.value === '*') l.dict[d.attr] = '*'; else if (l.dict[d.attr] !== '*') (l.dict[d.attr] = l.dict[d.attr] || []).push(d.value); }
    const swatch = {}; for (const v of (R.values || [])) swatch[v.attr + '=' + v.value] = v.swatch;
    return {levels, by, machines, verbs, swatch};
  }
  function means(M, kind, slot, word) { const list = (M.verbs[kind] || {})[slot] || []; const hit = list.find(w => w.word === word) || list[0]; return hit ? hit.means : ''; }

  // ---- the player's build is an edit log; the layout is what the log folds to (so undo, replay and export are free)
  // The entire translation is one edit row, so a collision or undo cannot split the group.
  function moveTiles(level, tiles, fixed, sources, dx, dy) {
    if (!sources.length || !Number.isInteger(dx) || !Number.isInteger(dy) || (!dx && !dy)) return false;
    const selected = new Set(sources);
    if (selected.size !== sources.length || sources.some(k => !Object.hasOwn(tiles, k))) return false;
    const moved = sources.map(k => ({...tiles[k], x: tiles[k].x + dx, y: tiles[k].y + dy}));
    for (const t of moved) {
      const k = key(t.x, t.y);
      if (t.x < 0 || t.y < 0 || t.x >= level.w || t.y >= level.h || fixed[k] || (tiles[k] && !selected.has(k))) return false;
    }
    sources.forEach(k => delete tiles[k]);
    moved.forEach(t => { tiles[key(t.x, t.y)] = t; });
    return true;
  }
  function fold(level, log) {
    const tiles = {}, fixedSet = {}, defs = []; const fixed = {}; level.fixed.forEach(t => { fixed[key(t.x, t.y)] = t; });
    for (const e of log) { const k = key(+e.x, +e.y), inside = +e.x >= 0 && +e.y >= 0 && +e.x < level.w && +e.y < level.h;
      if (e.act === 'place') { if (inside && !fixed[k] && level.tools.indexOf(e.kind) >= 0 && DIRS[e.dir]) tiles[k] = {x: +e.x, y: +e.y, kind: e.kind, dir: e.dir, set: {}}; }
      else if (e.act === 'move') moveTiles(level, tiles, fixed, String(e.key || '').split(';'), +e.x, +e.y);
      else if (e.act === 'remove') delete tiles[k];
      else if (e.act === 'turn') { if (tiles[k] && DIRS[e.dir]) tiles[k].dir = e.dir; }
      else if (e.act === 'set') { if (tiles[k]) tiles[k].set[e.key] = e.value; else if (fixed[k]) (fixedSet[k] = fixedSet[k] || {})[e.key] = e.value; }
      else if (e.act === 'define') { if (!defs.some(d => d.attr === e.key && d.value === e.value)) defs.push({attr: e.key, value: e.value}); }
      else if (e.act === 'retire') { const i = defs.findIndex(d => d.attr === e.key && d.value === e.value); if (i >= 0) defs.splice(i, 1); } }
    return {tiles, fixedSet, defs};
  }
  function tileMap(level, state) { const map = {}; for (const t of level.fixed) map[key(t.x, t.y)] = Object.assign({}, t, {set: Object.assign({}, state.fixedSet[key(t.x, t.y)] || {})});
    for (const k in state.tiles) map[k] = state.tiles[k]; return map; }
  function dictOf(level, state) { const d = {}; for (const a in level.dict) d[a] = level.dict[a] === '*' ? '*' : level.dict[a].slice();
    for (const x of state.defs) { if (d[x.attr] === '*') continue; (d[x.attr] = d[x.attr] || []).push(x.value); } return d; }

  // ---- one delivery through the yard
  const cmp = (a, b) => { const na = Number(a), nb = Number(b); return a !== '' && b !== '' && !isNaN(na) && !isNaN(nb) ? na - nb : a < b ? -1 : a > b ? 1 : 0; };
  function evaluate(M, level, state, delivery) {
    const map = tileMap(level, state), dict = dictOf(level, state), feeders = {}, info = {}, spills = [], errors = [], held = [], unset = [];
    for (const k in map) info[k] = {tile: map[k], main: [], side: [], out: null, dropped: [], held: [], to: null, depth: 0};
    for (const k in map) { const t = map[k]; if (t.kind === 'store') continue; const d = DIRS[t.dir], tk = key(t.x + d[0], t.y + d[1]), n = map[tk];
      if (!n || n.kind === 'dock') { info[k].spill = n ? 'into a dock' : 'off the end'; continue; }
      if (n.kind !== 'store' && n.dir === OPP[t.dir]) { info[k].spill = 'head-on into the ' + M.machines[n.kind].title.toLowerCase(); continue; }
      info[k].to = tk; (feeders[tk] = feeders[tk] || []).push({from: k, role: n.kind === 'joiner' && t.dir !== n.dir ? 'side' : 'main', order: TURN.indexOf(t.dir)}); }
    for (const k in feeders) feeders[k].sort((a, b) => a.order - b.order || (a.from < b.from ? -1 : 1));
    const visiting = {};
    const need = (t, slots) => { const miss = slots.some(s => t.set[s] === undefined || t.set[s] === ''); if (miss) unset.push(key(t.x, t.y)); return !miss; };
    function out(k) { const I = info[k]; if (I.out) return I.out; if (visiting[k]) { if (errors.indexOf('The belts make a loop. Rows on it never arrive.') < 0) errors.push('The belts make a loop. Rows on it never arrive.'); return []; }
      visiting[k] = true; const t = I.tile; let depth = 0;
      for (const f of (feeders[k] || [])) { const rows = out(f.from); depth = Math.max(depth, info[f.from].depth + 1); (f.role === 'side' ? I.side : I.main).push.apply(f.role === 'side' ? I.side : I.main, rows); }
      I.depth = depth; let o = I.main; const w = (slot) => means(M, t.kind, slot, t.set[slot]);
      if (t.kind === 'dock') o = (level.sources[t.name] || []).filter(r => r.since <= delivery).map(r => ({id: t.name + ' row ' + r.row, v: Object.assign({}, r.v), src: [t.name + ' row ' + r.row]}));
      else if (t.kind === 'sieve') { if (need(t, ['col', 'val'])) { const keep = w('mode') === 'keep', eq = w('test') === 'eq'; o = [];
        for (const r of I.main) { const hit = ((r.v[t.set.col] === undefined ? '' : r.v[t.set.col]) === t.set.val) === eq; if (hit === keep) o.push(r); else I.dropped.push(r); } } }
      else if (t.kind === 'mapper') { if (need(t, ['col', 'val', 'to'])) o = I.main.map(r => r.v[t.set.col] === t.set.val ? {id: r.id, v: Object.assign({}, r.v, {[t.set.col]: t.set.to}), src: r.src, was: t.set.val} : r); }
      else if (t.kind === 'joiner') { if (need(t, ['col'])) { const c = t.set.col, first = w('emit') === 'first', blank = w('miss') === 'blank'; o = [];
        const extra = []; for (const s of I.side) for (const a in s.v) if (a !== c && extra.indexOf(a) < 0) extra.push(a);
        for (const r of I.main) { let hits = I.side.filter(s => s.v[c] !== undefined && s.v[c] === r.v[c]); if (first) hits = hits.slice(0, 1);
          if (!hits.length) { if (blank) { const v = Object.assign({}, r.v); extra.forEach(a => { if (!(a in v)) v[a] = ''; }); o.push({id: r.id, v, src: r.src}); } else I.dropped.push(r); }
          for (const s of hits) { const v = Object.assign({}, r.v); for (const a in s.v) if (!(a in v)) v[a] = s.v[a]; o.push({id: r.id + ' + ' + s.id, v, src: r.src.concat(s.src)}); } } } }
      else if (t.kind === 'picker') { if (need(t, ['col', 'col2'])) { const best = {}, max = w('pick') === 'max', order = [];
        for (const r of I.main) { const g = r.v[t.set.col] === undefined ? '' : r.v[t.set.col]; if (!(g in best)) { best[g] = r; order.push(g); } else { const d = cmp(r.v[t.set.col2] || '', best[g].v[t.set.col2] || ''); if (max ? d > 0 : d < 0) best[g] = r; } }
        o = order.map(g => best[g]); for (const r of I.main) if (o.indexOf(r) < 0) I.dropped.push(r); } }
      else if (t.kind === 'counter') { if (need(t, ['col'])) { const groups = {}, order = [];
        for (const r of I.main) { const g = r.v[t.set.col] === undefined ? '' : r.v[t.set.col]; if (!groups[g]) { groups[g] = []; order.push(g); } groups[g].push(r); }
        o = order.map(g => ({id: 'count of ' + t.set.col + ' ' + g, v: {[t.set.col]: g, count: String(groups[g].length)}, src: [].concat.apply([], groups[g].map(r => r.src))})); } }
      else if (t.kind === 'gate') { o = []; const bad = [];
        for (const r of I.main) { let why = null; for (const a in r.v) { const d = dict[a]; if (!d) { why = {attr: a, value: null, reason: 'nobody has defined the column "' + a + '"'}; break; }
            if (r.v[a] !== '' && d !== '*' && d.indexOf(r.v[a]) < 0) { why = {attr: a, value: r.v[a], reason: '"' + r.v[a] + '" is not a known ' + a}; break; } }
          if (why) bad.push(Object.assign({row: r, at: k}, why)); else o.push(r); }
        if (bad.length && w('miss') === 'refuse') { for (const r of o) bad.push({row: r, at: k, attr: null, value: null, reason: 'the whole delivery was refused'}); o = []; }
        I.held = bad; held.push.apply(held, bad); }
      else if (t.kind === 'store') o = I.main;
      I.out = o; visiting[k] = false; return o; }
    for (const k in map) out(k);
    for (const k in info) if (info[k].spill && info[k].out.length) spills.push({at: k, n: info[k].out.length, how: info[k].spill});
    const storeKey = Object.keys(map).find(k => map[k].kind === 'store');
    return {info, arrived: storeKey ? info[storeKey].out : [], held, spills, errors, unset, dict, storeKey};
  }

  // ---- does what arrived equal the order? (compared as tables: same rows, same number of each, nothing else)
  const canon = v => Object.keys(v).sort().map(a => a + '=' + v[a]).join('|');
  function wanted(level, delivery) { return level.orders.filter(o => o.delivery === '' || +o.delivery === delivery); }
  function judge(level, res, delivery) {
    const want = wanted(level, delivery), left = {}; want.forEach(o => { const c = canon(o.v); left[c] = (left[c] || 0) + 1; });
    const inOrder = {}; want.forEach(o => { inOrder[canon(o.v)] = true; });
    const rows = []; let extra = 0, copied = 0;
    for (const r of res.arrived) { const c = canon(r.v); if (left[c] > 0) { left[c]--; rows.push({v: r.v, status: 'ok', row: r}); } else if (inOrder[c]) { copied++; rows.push({v: r.v, status: 'copied', row: r}); } else { extra++; rows.push({v: r.v, status: 'extra', row: r}); } }
    let missing = 0; const seen = {}; for (const o of want) { const c = canon(o.v); seen[c] = (seen[c] || 0); if (left[c] > seen[c]) { seen[c]++; missing++; rows.push({v: o.v, status: 'missing'}); } }
    const spilled = res.spills.reduce((n, s) => n + s.n, 0);
    return {ok: !missing && !extra && !copied && !spilled && !res.errors.length, rows, missing, extra, copied, spilled, want: want.length, got: res.arrived.length, held: res.held.length};
  }
  function runAll(M, level, state) { const deliveries = []; let won = true;
    for (let d = 1; d <= level.deliveries; d++) { const res = evaluate(M, level, state, d), verdict = judge(level, res, d); deliveries.push({n: d, res, verdict}); if (!verdict.ok) won = false; }
    return {deliveries, won}; }

  // ---- "say it": words typed in plain text become a proposed setting for one machine. Nothing is applied here;
  // the page shows the proposal and the player approves it. A small model could fill the same shape.
  function propose(M, kind, text, cols, valuesOf) {
    const m = M.machines[kind], t = ' ' + String(text || '').toLowerCase().replace(/[^a-z0-9\- ]+/g, ' ').replace(/\s+/g, ' ') + ' ', set = {}; if (!m) return set;
    const at = w => t.indexOf(' ' + String(w).toLowerCase() + ' ');
    for (const s of m.slots) if (s.type === 'word') { const hit = s.words.filter(w => at(w) >= 0).sort((a, b) => b.length - a.length)[0]; if (hit) set[s.name] = hit; }
    const found = (cols || []).filter(c => at(c) >= 0).sort((a, b) => at(a) - at(b)); const colSlots = m.slots.filter(s => s.type === 'col');
    colSlots.forEach((s, i) => { if (found[i]) set[s.name] = found[i]; });
    if (m.slots.some(s => s.name === 'val')) { const pool = set.col ? (valuesOf(set.col) || []) : []; let hit = pool.filter(v => v !== '' && at(v) >= 0).sort((a, b) => at(a) - at(b))[0];
      if (!hit && !set.col) for (const c of (cols || [])) { const h = (valuesOf(c) || []).filter(v => v !== '' && at(v) >= 0)[0]; if (h) { set.col = c; hit = h; break; } }
      if (hit) set.val = hit; }
    if (m.slots.some(s => s.name === 'to')) { const mm = /\b(?:write|as|to|into)\s+([a-z0-9\-]+)\s*$/.exec(t.trim()); if (mm) set.to = mm[1]; }
    return set;
  }

  return {DIRS, TURN, OPP, key, parseCSV, toCSV, model, means, fold, moveTiles, tileMap, dictOf, evaluate, judge, wanted, runAll, propose, canon};
});
