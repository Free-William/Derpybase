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
    // facts at another grain than the key (claims for members): a key column (row -> key index) and coded columns
    const facts = {};
    for (const f of meta.facts || []) {
      const rd = (o, w, m) => { if (w === 1) return bytes.subarray(o, o + m); const c = new Uint16Array(m); for (let i = 0; i < m; i++) c[i] = bytes[o + 2 * i] | (bytes[o + 2 * i + 1] << 8); return c; };
      const fc = {}, fmeta = {}; for (const c of f.cols) { fc[c.id] = rd(c.offset, c.width, f.rows); fmeta[c.id] = c; }
      facts[f.id] = { id: f.id, n: f.rows, key: rd(f.key.offset, f.key.width, f.rows), col: fc, meta: fmeta };
    }
    return { meta, n, col, mcol, attr, set: meta.set, attrs: meta.attrs, facts };
  }

  function keyOf(ds, i) { return ds.set.key_prefix + String(i + 1).padStart(ds.set.key_digits || 6, '0'); }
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
      if ((a.star && !opts.includeStar) || (opts.skip && opts.skip.includes(a.id))) continue;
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

  // ---- the claims star: members are the keys, claims the fact, member months from each key's coverage span.
  // Star dims: month, setting, specialty (claim columns), payer and age band (member dimension, read through the key).
  // Every rate is per member month (PMPM), so the set and everyone compare directly with no scaling.
  const CLAIM_DIMS = ['month', 'setting', 'specialty', 'payer', 'age_band'];
  function claimsDashboard(ds, keys, filters) {
    const F = ds.facts.claim, K = F.key, n = ds.n, months = ds.set.months.length;
    const st = ds.mcol.start, en = ds.mcol.end, fl = filters || {};
    const keyDims = ['payer', 'age_band'], factDims = ['month', 'setting', 'specialty'];
    // which keys pass the member-dimension filters (except one dim, for that dim's own tile)
    const keyOk = except => {
      const out = new Uint8Array(n);
      for (let i = 0; i < n; i++) {
        if (keys && !keys[i]) continue;
        let ok = 1; for (const d of keyDims) if (d !== except && fl[d] !== undefined && ds.col[d][i] !== fl[d]) { ok = 0; break; }
        out[i] = ok;
      }
      return out;
    };
    const mmOf = (ok, monthV) => { let t = 0; for (let i = 0; i < n; i++) if (ok[i]) { if (monthV === undefined) t += en[i] - st[i] + 1; else if (st[i] <= monthV && monthV <= en[i]) t++; } return t; };
    const membersOf = (ok, monthV) => { let t = 0; for (let i = 0; i < n; i++) if (ok[i] && (monthV === undefined || (st[i] <= monthV && monthV <= en[i]))) t++; return t; };
    const claimOk = (ok, except, r) => { if (!ok[K[r]]) return false; for (const d of factDims) if (d !== except && fl[d] !== undefined && F.col[d][r] !== fl[d]) return false; return true; };
    // KPIs
    const ok = keyOk(null), setting = F.meta.setting.values, ER = setting.indexOf('ER'), IP = setting.indexOf('Inpatient');
    let paid = 0, claims = 0, er = 0, ip = 0; const claimants = new Uint8Array(n);
    for (let r = 0; r < F.n; r++) { if (!claimOk(ok, null, r)) continue; claims++; paid += F.col.paid[r]; claimants[K[r]] = 1; if (F.col.setting[r] === ER) er++; else if (F.col.setting[r] === IP) ip++; }
    const mm = mmOf(ok, fl.month), members = membersOf(ok, fl.month);
    const kpi = { members, member_months: mm, claims, paid, claimants: count(claimants), pmpm: mm ? paid / mm : null,
      er_per_1000: mm ? er * 12000 / mm : null, ip_per_1000: mm ? ip * 12000 / mm : null };
    // groups: paid, claims and member months per value, so each bar is a PMPM
    const groups = {};
    for (const d of CLAIM_DIMS) {
      const isKey = keyDims.includes(d), okd = isKey ? keyOk(d) : ok, vals = isKey ? ds.attr[d].values : F.meta[d].values;
      const g = vals.map((label, v) => ({ v, label, paid: 0, claims: 0, mm: 0 }));
      for (let r = 0; r < F.n; r++) { if (!claimOk(okd, isKey ? null : d, r)) continue; const v = isKey ? ds.col[d][K[r]] : F.col[d][r]; g[v].paid += F.col.paid[r]; g[v].claims++; }
      if (d === 'month') { for (let i = 0; i < n; i++) if (okd[i]) for (let m = st[i]; m <= en[i]; m++) g[m].mm++; }
      else if (isKey) { for (let i = 0; i < n; i++) if (okd[i] && (fl.month === undefined || (st[i] <= fl.month && fl.month <= en[i]))) g[ds.col[d][i]].mm += fl.month === undefined ? en[i] - st[i] + 1 : 1; }
      else g.forEach(x => x.mm = mm);   // a setting or specialty doesn't change who is covered: its PMPM is over every member month
      g.forEach(x => x.pmpm = x.mm ? x.paid / x.mm : null);
      groups[d] = g;
    }
    return { kpi, groups };
  }
  function claimRows(ds, keys, filters, limit) {   // claims of keys in the set under the star filters, first ones
    const F = ds.facts.claim, out = [], fl = filters || {};
    for (let r = 0; r < F.n && out.length < (limit || 60); r++) {
      const k = F.key[r]; if (keys && !keys[k]) continue;
      if (['payer', 'age_band'].some(d => fl[d] !== undefined && ds.col[d][k] !== fl[d])) continue;
      if (['month', 'setting', 'specialty'].some(d => fl[d] !== undefined && F.col[d][r] !== fl[d])) continue;
      out.push(r);
    }
    return out;
  }

  return { load, keyOf, claimsDashboard, claimRows, CLAIM_DIMS, tallRowCount, atom, count, evaluate, valueCounts, exprText, atomText, starMask, kpis, groupBy,
    dashboard, lift, rowsOf, keysIn, keysCSV, STAR_DIMS };
});
