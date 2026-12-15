// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Mutation check for the analytics pane: each mutation breaks one rule in analytics.js (or its hooks in viz.js) on
// purpose, and test_analytics.js must fail on it. Run: node mutations.js (exits non-zero if any survive or no longer
// applies).
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const {tally, why} = require(path.join(__dirname, '..', '..', 'mut_verdict.js'));
const ANA = path.join(__dirname, 'analytics.js'), VIZ = path.join(__dirname, '..', 'viz.js');
const M = [
  ['ana', 'incomplete periods fitted', "if (c && c.ok && !c.inc) pts.push", "if (c && c.ok) pts.push"],
  ['ana', 'no-result fitted as zero', "if (c && c.ok && !c.inc) pts.push({i, v: c.v})", "if (c && !c.inc) pts.push({i, v: c.v || 0})"],
  ['ana', 'minimum points ignored', "if (pts.length < M.min) return say('few'", "if (pts.length < 2) return say('few'"],
  ['ana', 'exponential takes negatives', "const bad = pts.find(q => !(q.v > 0)); if (bad)", "const bad = null; if (bad)"],
  ['ana', 'forecast on any axis', "if (M.x_needs === 'time' && !H.isTime(p.F, p.xd)) return", "if (false) return"],
  ['ana', 'forecast smooths over gaps', "if (run[q].i !== run[q - 1].i + 1) return say('few'", "if (false) return say('few'"],
  ['ana', 'band never widens', "for (let jj = 1; jj < k; jj++) vsum +=", "for (let jj = 1; jj < 1; jj++) vsum +="],
  ['ana', 'band uses 1 sigma', "const h = holt(ys, M.params.step), z = zOf(M.params.level)", "const h = holt(ys, M.params.step), z = 1"],
  ['ana', 'forecast starts from the incomplete period', "const after = p.xkeys.length - 1 - last, hor", "const after = 0, hor"],
  ['ana', 'anomaly threshold ignored', "if (Math.abs(dev) > M.params.k) at.push", "if (Math.abs(dev) > 1) at.push"],
  ['ana', 'least squares slope wrong', "return a.map((r, i) => r[n] / r[i]);", "return a.map((r, i) => r[n]);"],
  ['ana', 'p-value one-sided', "p = se > 0 ? 2 * (1 - tCdf(", "p = se > 0 ? (1 - tCdf("],
  ['ana', 'silhouette ignored (always two)', "if (!best || sil > best.sil + 1e-9) best", "if (!best) best"],
  ['ana', 'clusters not named by position', "const ord = best.C.map((c, j) => j).sort((a, b) => best.C[a][0] - best.C[b][0] || best.C[a][1] - best.C[b][1])", "const ord = best.C.map((c, j) => j)"],
  ['ana', 'cluster minimum ignored', "if (ok.length < M.min) return {refused", "if (ok.length < 2) return {refused"],
  ['ana', 'bad rows load', "if (METHODS[r.method] !== r.kind) return errors.push", "if (false) return errors.push"],
  ['ana', 'missing words load', "if (!words[k]) errors.push(`words: ${k} is missing`)", "if (false) errors.push('')"],
  ['ana', 'no target-setting features', "DV.NATIVE.feature['ana_' + id] = {", "DV.NATIVE.feature['x_' + id] = {"],
  ['ana', 'power trend ignores the log of position', "if (M.method === 'ols_log_x' || M.method === 'ols_log_xy') xs = xs.map(Math.log);", "if (M.method === 'ols_log_x') xs = xs.map(Math.log);"],
  ['ana', 'totals formatted', "if (!ok || !leaf || !rules || !rules.length) return null;", "if (!ok || !rules || !rules.length) return null;"],
  ['ana', 'no-value cells formatted as zero', "if (!ok || !leaf || !rules", "if (!leaf || !rules"],
  ['ana', 'icons ignore the cuts', "while (k < f.params.cuts.length && p >= f.params.cuts[k]) k++;", "k = 1;"],
  ['ana', 'a blank rule value shades everything', "r.value != null && r.value !== '' && isFinite(+r.value) &&", ""],
  ['ana', 'bars scaled to the range, not from zero', "const top = Math.max(Math.abs(lo), Math.abs(hi)) || 1;", "const top = (hi - lo) || 1;"],
  ['ana', 'falling icon cuts load', "c > 0 && c < 1 && (!i || c > cuts[i - 1])", "c > 0 && c < 1"],
  ['ana', 'a rule shades every measure', "(r.m == null || r.m === m) && ", ""],
  ['viz', 'formats never reach the crosstab', "const cf = fmtR.length ? DV.analytics.formatCell(", "const cf = false ? DV.analytics.formatCell("],
  ['viz', 'native check skips analytics', "const id = DV.analytics && DV.analytics.methods[r.type] ? 'ana_' + r.type : 'ref_' + r.type;", "const id = 'ref_avg';"],
  ['viz', 'refusals not said', "...[...new Set(ctx.anaNotes || [])]].filter(Boolean)", "].filter(Boolean)"],
  ['viz', 'forecast squeezed into the data', "xkeys.length + (ana ? ana.extra : 0)", "xkeys.length"],
  ['viz', 'cluster centres not drawn', "clu.centres.forEach((ce, j) => { const cx", "[].forEach((ce, j) => { const cx"],
];
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ana-mut-'));
fs.symlinkSync(path.join(__dirname, 'rows'), path.join(tmp, 'rows'));
let bad = 0; const T = tally();
const base = spawnSync(process.execPath, [path.join(__dirname, 'test_analytics.js')], {encoding: 'utf8'});
if (base.status !== 0) { console.log('the unbroken engine fails its own checks:\n' + base.stdout); process.exit(1); }
M.forEach(([which, name, from, to]) => {
  const file = which === 'ana' ? ANA : VIZ, src = fs.readFileSync(file, 'utf8');
  if (src.split(from).length !== 2) { console.log('NO LONGER APPLIES', name); bad++; return; }
  const out = path.join(tmp, which === 'ana' ? 'analytics.js' : 'viz.js');
  fs.writeFileSync(out, src.replace(from, to));
  const env = Object.assign({}, process.env, which === 'ana' ? {ANA_JS: out, VIZ_JS: VIZ} : {VIZ_JS: out, ANA_JS: ANA});
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_analytics.js')], {encoding: 'utf8', env});
  const v = T.add(name, r);
  console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, v === 'caught' ? '' : '(' + why(r) + ')');
  if (v !== 'caught') bad++;
  fs.unlinkSync(out);
});
console.log(T.line('mutations', M.length));
process.exit(bad ? 1 : 0);
