// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Loom's gate and its join, in one place. The page and the tests both use this file, and build.py runs the same
// checks.csv rows in Python before it writes the page (test_page.js checks the two agree on every known-bad row).
//
//   LoomGate.problems(T)        every problem checks.csv finds in the tables T, as {check, severity, draft, text, at}
//   LoomGate.weave(T, draft)    the cloth: warp ⋈ tie-up ⋈ treadling for one draft, as join counts per crossing
//
// A check is a row, not code: its kind (unique, ref, range, complete, float) is one of five small readers below,
// and everything else (which table, which columns, against what, how serious, what to say) comes from the row.
(function(root){
'use strict';
const int = v => (/^-?[0-9]+$/.test(String(v).trim()) ? parseInt(v, 10) : null);
const say = (msg, vals) => String(msg).replace(/\{(\w+)\}/g, (m, k) => (vals[k] != null ? vals[k] : m));
const cols = s => String(s || '').split('|').filter(Boolean);
const drafts = T => { const m = {}; (T.drafts || []).forEach(d => { m[d.draft] = d; }); return m; };

// The naive join a SQL engine would run: every warp row, every treadling row and every tie-up row that agrees on
// shaft and treadle. cnt[(pick-1)*ends + (end-1)] is how many join rows that crossing got: 0 is weft on top, 1 is warp
// on top, and more than 1 is the same crossing counted again (a fan-out, drawn as a snag).
function weave(T, draft){
  const d = drafts(T)[draft]; if (!d) return null;
  const ends = int(d.ends), picks = int(d.picks), cnt = new Uint8Array(ends * picks);
  const warp = T.warp.filter(r => r.draft === draft), weft = T.treadling.filter(r => r.draft === draft);
  const ties = {}; T.tieup.forEach(r => { if (r.draft === draft){ const k = r.shaft + '·' + r.treadle; ties[k] = (ties[k] || 0) + 1; } });
  const warpYarn = new Array(ends).fill(''), weftYarn = new Array(picks).fill(''), shaftOf = new Array(ends).fill(0), treadleOf = new Array(picks).fill(0);
  warp.forEach(w => { const e = int(w.end); if (e >= 1 && e <= ends){ warpYarn[e - 1] = w.yarn; shaftOf[e - 1] = int(w.shaft); } });
  weft.forEach(p => { const k = int(p.pick); if (k >= 1 && k <= picks){ weftYarn[k - 1] = p.yarn; treadleOf[k - 1] = int(p.treadle); } });
  let joinRows = 0;
  for (const w of warp){ const e = int(w.end); if (!(e >= 1 && e <= ends)) continue;
    for (const p of weft){ const k = int(p.pick); if (!(k >= 1 && k <= picks)) continue;
      const n = ties[w.shaft + '·' + p.treadle] || 0; if (n){ const i = (k - 1) * ends + (e - 1); cnt[i] = Math.min(255, cnt[i] + n); joinRows += n; } } }
  let lifted = 0; for (let i = 0; i < cnt.length; i++) if (cnt[i]) lifted++;
  return {draft, ends, picks, cnt, warpYarn, weftYarn, shaftOf, treadleOf, joinRows, lifted, phantom: joinRows - lifted, maxFloat: int(d.max_float)};
}

// Floats: a warp thread on top for more picks in a row than the draft allows, or a weft under no warp for too many ends.
function floats(cloth, limit){
  const out = [], {ends, picks, cnt} = cloth;
  for (let e = 0; e < ends; e++){ let run = 0; for (let k = 0; k <= picks; k++){ const up = k < picks && cnt[k * ends + e] > 0; if (up) run++; else { if (run > limit) out.push({thread: 'warp end', index: e + 1, from: k - run + 1, run}); run = 0; } } }
  for (let k = 0; k < picks; k++){ let run = 0; for (let e = 0; e <= ends; e++){ const down = e < ends && cnt[k * ends + e] === 0; if (down) run++; else { if (run > limit) out.push({thread: 'weft pick', index: k + 1, from: e - run + 1, run}); run = 0; } } }
  return out;
}

const READ = {
  unique(T, c, push){ const seen = {}, key = cols(c.columns);
    (T[c.table] || []).forEach(r => { const k = key.map(x => r[x]).join('\u0001'); if (seen[k]) push(r, {}, r.draft); seen[k] = 1; }); },
  ref(T, c, push){ const [t, col] = c.against.split('.'), ok = new Set((T[t] || []).map(r => r[col]));
    (T[c.table] || []).forEach(r => { cols(c.columns).forEach(x => { if (!ok.has(r[x])) push(r, {}, r.draft); }); }); },
  range(T, c, push){ const D = drafts(T), lim = c.against.split('.')[1];
    (T[c.table] || []).forEach(r => { const d = D[r.draft]; if (!d) return; const max = int(d[lim]);
      cols(c.columns).forEach(x => { const v = int(r[x]); if (v == null || v < 1 || v > max) push(r, {limit: max}, r.draft); }); }); },
  complete(T, c, push){ const lim = c.against.split('.')[1], col = cols(c.columns)[0];
    (T.drafts || []).forEach(d => { const have = new Set((T[c.table] || []).filter(r => r.draft === d.draft).map(r => int(r[col])));
      for (let i = 1; i <= int(d[lim]); i++) if (!have.has(i)) push({draft: d.draft, [col]: i}, {}, d.draft); }); },
  float(T, c, push){ (T.drafts || []).forEach(d => { const cl = weave(T, d.draft), lim = int(d[c.against.split('.')[1]]);
    floats(cl, lim).forEach(f => push({draft: d.draft}, {thread: f.thread + ' ' + f.index, run: f.run, limit: lim, at: f}, d.draft)); }); },
};

function problems(T){
  const out = [];
  (T.checks || []).forEach(c => { const rd = READ[c.kind];
    if (!rd){ out.push({check: c.check, severity: 'hold', draft: '', text: 'checks.csv: ' + c.check + ' has a kind, ' + c.kind + ', that Loom cannot read'}); return; }
    rd(T, c, (row, extra, draft) => out.push({check: c.check, severity: c.severity, draft: draft || '', text: say(c.message, Object.assign({}, row, extra)), at: extra.at || null, row})); });
  return out;
}

const LoomGate = {problems, weave, floats, KINDS: Object.keys(READ)};
if (typeof module === 'object' && module.exports) module.exports = LoomGate; else root.LoomGate = LoomGate;
})(typeof window !== 'undefined' ? window : this);
