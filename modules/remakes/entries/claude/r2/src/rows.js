'use strict';
// ---- The layer as objects. Every control on the page is read from these rows. ----
const L = (() => {
  const obj = new Map();            // id -> {id, kind, attrs...}; attrs that repeat become arrays
  const order = [];
  for (const [e, a, v] of LAYER_ROWS) {
    let o = obj.get(e);
    if (!o) { o = { id: e, kind: e.split(':')[0], _rows: [] }; obj.set(e, o); order.push(e); }
    o._rows.push([a, v]);
    if (a in o) { if (!Array.isArray(o[a])) o[a] = [o[a]]; o[a].push(v); } else o[a] = v;
  }
  const num = (v, d) => (v === undefined || v === '' ? d : +v);
  const all = k => order.filter(id => id.startsWith(k + ':')).map(id => obj.get(id));
  const many = v => (v === undefined ? [] : Array.isArray(v) ? v : [v]);
  const get = id => obj.get(id);
  // inverse relations, named by rel: rows (colors_by -> color_modes, ...)
  const inv = {};
  for (const r of all('rel')) if (r.inverse) inv[r.id.slice(4)] = r.inverse;
  for (const o of obj.values()) for (const [a, v] of o._rows) {
    if (!inv[a] || !obj.has(v)) continue;
    const t = obj.get(v); (t['~' + inv[a]] = t['~' + inv[a]] || []).push(o.id);
  }
  const layerOf = o => many(o.in_layer).map(get).filter(Boolean);
  const glyph = kind => (get('kind:' + kind) || {}).glyph || '•';
  return { obj, get, all, many, num, layerOf, glyph, rows: LAYER_ROWS.length };
})();
