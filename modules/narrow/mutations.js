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
  ['keys off by one', "String(i + 1).padStart(ds.set.key_digits || 6, '0')", "String(i).padStart(ds.set.key_digits || 6, '0')"],
  ['star filter ignored', 'let ok = 1; for (const [d, v] of fs) if (ds.col[d][i] !== v) { ok = 0; break; }', 'let ok = 1;'],
  ['lift drops its key floor', 'if (inSet[v] < minKeys) return;', 'if (inSet[v] < 1) return;'],
  ['lift lists star attributes', 'if ((a.star && !opts.includeStar) || (opts.skip && opts.skip.includes(a.id))) continue;', 'if (opts.skip && opts.skip.includes(a.id)) continue;'],
  ['claims: member months count one short', 'if (monthV === undefined) t += en[i] - st[i] + 1;', 'if (monthV === undefined) t += en[i] - st[i];'],
  ['claims: payer filter ignored for members', "let ok = 1; for (const d of keyDims) if (d !== except && fl[d] !== undefined && ds.col[d][i] !== fl[d]) { ok = 0; break; }", 'let ok = 1;'],
  ['claims: setting filter ignored on claims', 'for (const d of factDims) if (d !== except && fl[d] !== undefined && F.col[d][r] !== fl[d]) return false; return true;', 'return true;'],
  ['claims: a tile takes its own filter', "if (!claimOk(okd, isKey ? null : d, r)) continue;", "if (!claimOk(okd, null, r)) continue;"],
  ['claims: ER counted as admits', 'if (F.col.setting[r] === ER) er++; else if (F.col.setting[r] === IP) ip++;', 'if (F.col.setting[r] === ER) { er++; ip++; } else if (F.col.setting[r] === IP) ip++;'],
  ['claims: month member months from the whole span', 'if (d === \'month\') { for (let i = 0; i < n; i++) if (okd[i]) for (let m = st[i]; m <= en[i]; m++) g[m].mm++; }', 'if (d === \'month\') { for (let i = 0; i < n; i++) if (okd[i]) g[st[i]].mm += en[i] - st[i] + 1; }'],
  ['claims: payer tile member months ignore the month filter', 'g[ds.col[d][i]].mm += fl.month === undefined ? en[i] - st[i] + 1 : 1; }', 'g[ds.col[d][i]].mm += en[i] - st[i] + 1; }'],
  ['claims: member key read as one byte', 'const c = new Uint16Array(m); for (let i = 0; i < m; i++) c[i] = bytes[o + 2 * i] | (bytes[o + 2 * i + 1] << 8); return c; };', 'const c = new Uint16Array(m); for (let i = 0; i < m; i++) c[i] = bytes[o + 2 * i]; return c; };'],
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
