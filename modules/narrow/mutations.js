// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// node modules/narrow/mutations.js : break the engine on purpose, one way at a time; test_engine.js must catch each.
'use strict';
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const F = path.join(__dirname, 'engine.js'), SRC = fs.readFileSync(F, 'utf8');
const M = [
  ['or behaves as and', "else if (c.op === 'or') for (let i = 0; i < n; i++) cur[i] |= s[i];", "else if (c.op === 'or') for (let i = 0; i < n; i++) cur[i] &= s[i];"],
  ['and not keeps instead of removing', 'else for (let i = 0; i < n; i++) cur[i] &= s[i] ? 0 : 1;', 'else for (let i = 0; i < n; i++) cur[i] &= s[i] ? 1 : 0;'],
  ['a leading not is ignored', "if (c.op === 'not') for (let i = 0; i < n; i++) cur[i] = s[i] ? 0 : 1;", "if (false) for (let i = 0; i < n; i++) cur[i] = s[i] ? 0 : 1;"],
  ['an empty condition empties the set', "if (!c.values || !c.values.length) { steps.push({ atom: 0, run: cur ? count(cur) : n, empty: true,", "if (!c.values || !c.values.length) { cur = new Uint8Array(n); steps.push({ atom: 0, run: 0,"],
  ['held ADR counted as revenue', 'if (M.adr_cents[i] !== held) { rev += M.adr_cents[i] * M.nights[i]; revNights += M.nights[i]; }', '{ rev += M.adr_cents[i] * M.nights[i]; revNights += M.nights[i]; }'],
  ['canceled nights counted', 'if (M.is_canceled[i]) { canc++; continue; }', 'if (M.is_canceled[i]) { canc++; }'],
  ['flags read as one value', 'for (let i = 0; i < n; i++) if (c[i] & bits) out[i] = 1;', 'for (let i = 0; i < n; i++) if (c[i] === bits) out[i] = 1;'],
  ['a tile takes its own filter', "const fs = Object.entries(filters || {}).filter(([d, v]) => d !== except && v !== null && v !== undefined);", "const fs = Object.entries(filters || {}).filter(([d, v]) => v !== null && v !== undefined);"],
  ['keys off by one', "return ds.set.key_prefix + String(i + 1).padStart(6, '0');", "return ds.set.key_prefix + String(i).padStart(6, '0');"],
  ['star filter ignored', 'let ok = 1; for (const [d, v] of fs) if (ds.col[d][i] !== v) { ok = 0; break; }', 'let ok = 1;'],
  ['lift drops its key floor', 'if (inSet[v] < minKeys) return;', 'if (inSet[v] < 1) return;'],
  ['lift lists star attributes', 'if (a.star && !opts.includeStar) continue;', ''],
  ['expression drops the not', "text = (c.op === 'not' ? 'not ' : '') + a;", 'text = a;'],
  ['expression loses its brackets', "if (open) { text = '(' + text + ')'; open = false; }", ''],
  ['two-byte column read little end only', 'c[i] = bytes[o + 2 * i] | (bytes[o + 2 * i + 1] << 8); col[a.id] = c; }', 'c[i] = bytes[o + 2 * i]; col[a.id] = c; }'],
  ['tall rows skip holds', 't += v & 1; v >>= 1;', 'v >>= 1;'],
];
let caught = 0;
try {
  for (const [name, a, b] of M){
    if (!SRC.includes(a)) { console.log('MISSING ' + name); continue; }
    fs.writeFileSync(F, SRC.replace(a, b));
    let failed = false; try { execFileSync('node', [path.join(__dirname, 'test_engine.js')], { stdio: 'pipe' }); } catch (e) { failed = true; }
    console.log((failed ? 'caught  ' : 'MISSED  ') + name); if (failed) caught++;
  }
} finally { fs.writeFileSync(F, SRC); }
console.log(`${caught}/${M.length} mutations caught`);
process.exit(caught === M.length ? 0 : 1);
