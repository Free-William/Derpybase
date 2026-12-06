// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Narrow, then explore: the engine. Pure functions, no DOM, the same file in the page and in Node.
//
//   tall side   every attribute of every key as (key, attribute, value); an attribute -> value -> keys index
//   key set     a Boolean expression over atoms ("attr in (v|w)"), evaluated step by step, with the count after each
//   star side   the measures and star dimensions, read only for keys in the set (a semi-join on the key)
//
// A key set is a Uint8Array mask over the keys (1 = in). Conditions: {op:'and'|'or'|'not', attr, values:[index...]}.
// The first condition's op is 'and' (start from its keys) or 'not' (start from every key not in it).
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.NarrowEngine = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  function load(meta, bytes) {
    const n = meta.set.rows, col = {}, mcol = {};
    for (const a of meta.attrs) {
      const o = a.offset;
      if (a.width === 1) col[a.id] = bytes.subarray(o, o + n);
      else { const c = new Uint16Array(n); for (let i = 0; i < n; i++) c[i] = bytes[o + 2 * i] | (bytes[o + 2 * i + 1] << 8); col[a.id] = c; }
    }
    for (const m of meta.measures) {
      const o = m.offset;
      if (m.width === 1) mcol[m.id] = bytes.subarray(o, o + n);
      else { const c = new Uint16Array(n); for (let i = 0; i < n; i++) c[i] = bytes[o + 2 * i] | (bytes[o + 2 * i + 1] << 8); mcol[m.id] = c; }
    }
    const attr = {}; meta.attrs.forEach(a => attr[a.id] = a);
    return { meta, n, col, mcol, attr, set: meta.set, attrs: meta.attrs };
  }

  function keyOf(ds, i) { return ds.set.key_prefix + String(i + 1).padStart(6, '0'); }
  function tallRowCount(ds) {
    let t = 0;
    for (const a of ds.attrs) {
      if (a.kind !== 'flags') { t += ds.n; continue; }
      const c = ds.col[a.id]; for (let i = 0; i < ds.n; i++) { let v = c[i]; while (v) { t += v & 1; v >>= 1; } }
    }
    return t;
  }

  // atom: keys whose value of attr is any of values
  function atom(ds, attrId, values) {
    const a = ds.attr[attrId]; if (!a) throw new Error('unknown attribute ' + attrId);
    const c = ds.col[attrId], n = ds.n, out = new Uint8Array(n);
    if (a.kind === 'flags') {
      let bits = 0; for (const v of values) bits |= 1 << v;
      for (let i = 0; i < n; i++) if (c[i] & bits) out[i] = 1;
    } else {
      const want = new Uint8Array(a.values.length); for (const v of values) want[v] = 1;
      for (let i = 0; i < n; i++) if (want[c[i]]) out[i] = 1;
    }
    return out;
  }

  function count(mask) { let t = 0; for (let i = 0; i < mask.length; i++) t += mask[i]; return t; }

  // evaluate the conditions in order; steps[i] = {atom: keys the atom matches, run: keys after this step}
  function evaluate(ds, conds, opts) {
    const keep = opts && opts.keep;
    const n = ds.n, steps = [];
    let cur = null;
    for (const c of conds) {
      if (!c.values || !c.values.length) { steps.push({ atom: 0, run: cur ? count(cur) : n, empty: true, mask: keep ? (cur ? cur.slice() : null) : undefined }); continue; }
      const s = atom(ds, c.attr, c.values);
      if (cur === null) {
        cur = new Uint8Array(n);
        if (c.op === 'not') for (let i = 0; i < n; i++) cur[i] = s[i] ? 0 : 1;
        else cur.set(s);
      } else if (c.op === 'and') for (let i = 0; i < n; i++) cur[i] &= s[i];
      else if (c.op === 'or') for (let i = 0; i < n; i++) cur[i] |= s[i];
      else for (let i = 0; i < n; i++) cur[i] &= s[i] ? 0 : 1;
      steps.push({ atom: count(s), run: count(cur), mask: keep ? cur.slice() : undefined });
    }
    if (cur === null) { cur = new Uint8Array(n).fill(1); }
    return { mask: cur, size: count(cur), steps };
  }

  // value counts of one attribute inside a mask (for the chips: "how many keys would this value give here")
  function valueCounts(ds, attrId, mask) {
    const a = ds.attr[attrId], c = ds.col[attrId], k = a.values.length, out = new Array(k).fill(0), n = ds.n;
    if (a.kind === 'flags') { for (let i = 0; i < n; i++) if (!mask || mask[i]) { let v = c[i], b = 0; while (v) { if (v & 1) out[b]++; v >>= 1; b++; } } }
    else for (let i = 0; i < n; i++) if (!mask || mask[i]) out[c[i]]++;
    return out;
  }

  // ---- the key_filter text grammar (doc 12, section 18), so the expression can be read and pasted
  function quote(v) { return /^[\w.+-]+$/.test(v) ? v : "'" + v.replace(/'/g, "''") + "'"; }
  function atomText(ds, c) {
    const a = ds.attr[c.attr], vs = c.values.map(v => quote(a.values[v]));
    if (a.kind === 'flags') return vs.length === 1 ? `held(${vs[0]})` : '(' + vs.map(v => `held(${v})`).join(' or ') + ')';
    return vs.length === 1 ? `${c.attr} = ${vs[0]}` : `${c.attr} in (${vs.join('|')})`;
  }
  // The conditions run strictly left to right. In key_filter's grammar (kernel/semantic_layer.py) `and` binds tighter
  // than `or`, so an and / and not that follows an or wraps everything before it in parentheses:
  // A or B and C (run left to right) is written (A or B) and C. A and B or C needs none.
  function exprText(ds, conds) {
    const live = conds.filter(c => c.values && c.values.length);
    if (!live.length) return 'every ' + ds.set.entity;
    let text = '', open = false;
    live.forEach((c, i) => {
      const a = atomText(ds, c);
      if (i === 0) { text = (c.op === 'not' ? 'not ' : '') + a; return; }
      if (c.op === 'or') { text += ' or ' + a; open = true; return; }
      if (open) { text = '(' + text + ')'; open = false; }
      text += (c.op === 'and' ? ' and ' : ' and not ') + a;
    });
    return text;
  }

  // ---- the star side: measures for keys in the set, with star-dimension filters (cross-filter)
  const STAR_DIMS = ['hotel', 'arrival_month', 'market_segment', 'country', 'canceled'];
  function starMask(ds, keys, filters, except) {
    const n = ds.n, out = new Uint8Array(n);
    const fs = Object.entries(filters || {}).filter(([d, v]) => d !== except && v !== null && v !== undefined);
    for (let i = 0; i < n; i++) {
      if (keys && !keys[i]) continue;
      let ok = 1; for (const [d, v] of fs) if (ds.col[d][i] !== v) { ok = 0; break; }
      out[i] = ok;
    }
    return out;
  }
  function kpis(ds, m) {
    const M = ds.mcol, held = ds.set.held_adr;
    let b = 0, canc = 0, nights = 0, rev = 0, revNights = 0, lead = 0, guests = 0;
    for (let i = 0; i < ds.n; i++) {
      if (!m[i]) continue;
      b++; lead += M.lead[i];
      if (M.is_canceled[i]) { canc++; continue; }
      nights += M.nights[i]; guests += M.guests[i];
      if (M.adr_cents[i] !== held) { rev += M.adr_cents[i] * M.nights[i]; revNights += M.nights[i]; }
    }
    return { bookings: b, cancellations: canc, cancel_rate: b ? canc / b : null, room_nights: nights,
      revenue: rev / 100, adr: revNights ? rev / 100 / revNights : null, lead_avg: b ? lead / b : null, guests };
  }
  // group a star dimension: [{v, label, bookings, canceled, room_nights, revenue}]
  function groupBy(ds, dim, m) {
    const a = ds.attr[dim], c = ds.col[dim], M = ds.mcol, held = ds.set.held_adr;
    const g = a.values.map((label, v) => ({ v, label, bookings: 0, canceled: 0, room_nights: 0, revenue: 0 }));
    for (let i = 0; i < ds.n; i++) {
      if (!m[i]) continue;
      const r = g[c[i]]; r.bookings++;
      if (M.is_canceled[i]) r.canceled++;
      else { r.room_nights += M.nights[i]; if (M.adr_cents[i] !== held) r.revenue += M.adr_cents[i] * M.nights[i] / 100; }
    }
    return g;
  }
  function dashboard(ds, keys, filters) {
    const all = starMask(ds, keys, filters);
    const out = { kpi: kpis(ds, all), groups: {} };
    for (const d of STAR_DIMS) out.groups[d] = groupBy(ds, d, starMask(ds, keys, filters, d));
    return out;
  }

  // ---- what the tall side knows: tall-only values over-represented in the set, against everyone
  function lift(ds, mask, opts) {
    opts = opts || {};
    const size = count(mask), n = ds.n, minKeys = opts.minKeys || 30, out = [];
    if (!size || size === n) return out;
    for (const a of ds.attrs) {
      if (a.star && !opts.includeStar) continue;
      const inSet = valueCounts(ds, a.id, mask), all = valueCounts(ds, a.id, null);
      a.values.forEach((label, v) => {
        if (inSet[v] < minKeys) return;
        const p = inSet[v] / size, q = all[v] / n;
        if (q <= 0 || p >= 0.999) return;
        out.push({ attr: a.id, v, label, share: p, base: q, lift: p / q, keys: inSet[v] });
      });
    }
    out.sort((x, y) => (y.lift - x.lift) || (y.keys - x.keys));
    // one per attribute first, so the list isn't six bands of one field
    const seen = {}, first = [], rest = [];
    for (const r of out) { if (r.lift < (opts.minLift || 1.25)) continue; (seen[r.attr] ? rest : first).push(r); seen[r.attr] = 1; }
    return first.concat(rest).slice(0, opts.limit || 10);
  }

  // ---- one key's tall rows
  function rowsOf(ds, i) {
    const out = [];
    for (const a of ds.attrs) {
      const c = ds.col[a.id][i];
      if (a.kind === 'flags') { a.values.forEach((label, b) => { if (c & (1 << b)) out.push({ attr: a.id, label: a.label, value: label, star: a.star, source: a.source, held: true }); }); }
      else out.push({ attr: a.id, label: a.label, value: a.values[c], star: a.star, source: a.source, held: /^\(held/.test(a.values[c]) });
    }
    return out;
  }
  function keysIn(mask, limit) { const out = []; for (let i = 0; i < mask.length && out.length < (limit || Infinity); i++) if (mask[i]) out.push(i); return out; }
  // a plain one-column CSV, so Power BI and Tableau read the header right; the expression travels in the snippets
  function keysCSV(ds, mask) {
    const lines = [ds.set.entity + '_id'];
    for (let i = 0; i < mask.length; i++) if (mask[i]) lines.push(keyOf(ds, i));
    return lines.join('\n') + '\n';
  }

  return { load, keyOf, tallRowCount, atom, count, evaluate, valueCounts, exprText, atomText, starMask, kpis, groupBy,
    dashboard, lift, rowsOf, keysIn, keysCSV, STAR_DIMS };
});
