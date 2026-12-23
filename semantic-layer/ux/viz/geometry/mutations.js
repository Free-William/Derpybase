// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Mutation check for marks made of rows: each mutation breaks one rule in rowmarks.js or one row on purpose, and
// test_geometry.js must fail on it. Run: node mutations.js (exits non-zero if any survive or no longer applies).
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const {tally} = require(path.join(__dirname, '..', '..', 'mut_verdict.js'));
const JS = path.join(__dirname, 'rowmarks.js'), SRC = fs.readFileSync(JS, 'utf8');
const M = [
  // code
  ['formula reaches any name', "if (!names.includes(k.v)) throw new Error", "if (false) throw new Error"],
  ['functions table walks the prototype', "if (!Object.prototype.hasOwnProperty.call(FN, k.v)) throw", "if (!(k.v in FN)) throw"],
  ['sigmoid not rescaled', "return t => (s(t) - a) / (b - a); }}", "return t => s(t); }}"],
  ['ramp ignores clamp', "const t = cv(clamp ? Math.max(0, Math.min(1, p)) : p);", "const t = cv(p);"],
  ['unknown need accepted', "need(C.needs[n], `marks.csv ${id}: unknown need", "need(true, `marks.csv ${id}: unknown need"],
  ['unknown channel accepted', "Object.keys(b).forEach(k => need(want.includes(k),", "Object.keys(b).forEach(k => need(true,"],
  ['rows mark replaces a code mark', "need(!DV.MARKS[id] || DV.MARKS[id].rows,", "need(true,"],
  ['no-result cell drawn at its value', "if (!it.has) {   // no value", "if (false) {   // no value"],
  ['no badge for partial', "if (tr === 'badge' && !mini) partials.push(", "if (false) partials.push("],
  ['incomplete period not immature', "&& xd && !h.mature(F, xd, c.kv[xd]) ? 'immature' : s;", "&& false ? 'immature' : s;"],
  ['no-result cells get a rank', ".filter(c => c && DV.hasVal(c.st[m])).sort((a, b) => b.v[m] - a.v[m]);", ".filter(c => c).sort((a, b) => (b.v[m] || 0) - (a.v[m] || 0));"],
  ['rose radius linear', "r: has ? rmax * Math.sqrt(Math.max(0, c.v[m]) / vmax) : 0,", "r: has ? rmax * (Math.max(0, c.v[m]) / vmax) : 0,"],
  ['needs never refuse', "if (f) return fill(t.says, F, f, nd.arg); } return null; },", "} return null; },"],
  ['refused load still installs', "const res = G.load(src); if (!res.ok) return res;", "const res = G.load(src); if (!res.ok) { G.C = G.C || {}; }"],
  ['held ribbons not faded', "if (soft) st.opacity = 0.38;", ""],
  ['checks.csv not installed on code marks', "m.checkFromRows = true;", "return;"],
  ['ramps not wired live to DV._ramps', "DV._ramps = C.ramps;", "DV._ramps = null;"],
  ['sigmoid allows zero steepness', "if (!k) throw new Error('sigmoid steepness must be non-zero');", ""],
  ['bezier allows x outside 0..1', "if (a < 0 || a > 1 || c < 0 || c > 1) throw new Error('bezier x1 and x2 must lie in 0..1');", ""],
  ['duplicate ids accepted', "if (!need(k && !seen.has(k), `${file}: duplicate or empty ${key} \"${k}\"`)) return;", ""],
  ['orphan layers accepted', "(T.layers || []).forEach(l => need(markIds.has(l.mark), `layers.csv ${l.mark} #${l.n}: unknown mark \"${l.mark}\"`));", ""],
  ['malformed vars accepted', "if (i < 1) throw new Error(`\"${kv}\" is not name=formula`); const k = kv.slice(0, i).trim(); if (!/^[A-Za-z_]\\w*$/.test(k) || BAD_VARS.has(k)) throw new Error(`\"${k}\" is not a valid var name`);", "const k = kv.slice(0, i).trim();"],
  ['native label omitted for row marks', "label: r.label, note:", "note:"],
  ['radial_bar grid ignores annular transform', "const rq = rFor(vmax * q);", "const rq = rmax * Math.sqrt(q);"],
];
const ROWS_DIR = path.join(__dirname, 'rows');
const ROWM = [
  ['rose needs: additive row dropped', 'marks.csv', 'measures:1 additive not_cumulative', 'measures:1 not_cumulative'],
  ['radial_bar area formula linearized', 'marks.csv', 'sqrt(r0*r0 + (rmax*rmax - r0*r0) * (r*r) / (rmax*rmax))', 'r0 + (rmax - r0) * r / rmax'],
  ['rose wedge inset drops proportional cap', 'layers.csv', 'r1=r; a0=a0+min(0.012, (a1-a0)*0.1); a1=a1-min(0.012, (a1-a0)*0.1)', 'r1=r; a0=a0+0.012; a1=a1-0.012'],
  ['radial_bar baseline inset drops proportional cap', 'layers.csv', 'r1=r0+1.4; a0=a0+min(0.035, (a1-a0)*0.1); a1=a1-min(0.035, (a1-a0)*0.1)', 'r1=r0+1.4; a0=a0+0.035; a1=a1-0.035'],
  ['radial_bar wedge inset drops proportional cap', 'layers.csv', 'r1=r1; a0=a0+min(0.035, (a1-a0)*0.1); a1=a1-min(0.035, (a1-a0)*0.1)', 'r1=r1; a0=a0+0.035; a1=a1-0.035'],
  ['checks.csv drops area no_negative', 'checks.csv', 'no_multivalued_axis no_negative', 'no_multivalued_axis'],
  ['spring curve loses its overshoot', 'curves.csv', 'spring,bezier,0.34,1.56,0.64,1', 'spring,bezier,0.34,1,0.64,1'],
  ['heat_red ramp drifts', 'ramps.csv', 'heat_red,#fff5f0,#a50f15,ramp_55', 'heat_red,#fff5f0,#a50f15,ramp_65'],
  ['partial shown as plain', 'states.csv', 'partial,badge,', 'partial,draw,'],
];
let bad = 0; const T = tally();
const run = (env) => spawnSync(process.execPath, [path.join(__dirname, 'test_geometry.js')], {env: Object.assign({}, process.env, env), encoding: 'utf8'});
M.forEach(([name, a, b]) => {
  if (!SRC.includes(a)) { console.log('STALE', name); bad++; return; }
  const f = path.join(__dirname, `.mut-${process.pid}.js`); fs.writeFileSync(f, SRC.replace(a, b));
  const r = run({ROWMARKS_JS: f}); fs.rmSync(f);
  console.log(T.add(name, r).padEnd(9), name);
});
ROWM.forEach(([name, file, a, b]) => {
  const p = path.join(ROWS_DIR, file), orig = fs.readFileSync(p, 'utf8');
  if (!orig.includes(a)) { console.log('STALE', name); bad++; return; }
  try { fs.writeFileSync(p, orig.replace(a, b)); console.log(T.add(name, run({})).padEnd(9), name); }
  finally { fs.writeFileSync(p, orig); }
});
const total = M.length + ROWM.length;
console.log(T.line('mutations', total) + (bad ? `; ${bad} stale` : ''));
process.exit(bad || !T.ok(total) ? 1 : 0);
