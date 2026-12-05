// SPDX-License-Identifier: Apache-2.0
// Mutations of plan/routes.js: each puts one fault in the router and runs test_routes.js against it (the page loads the real
// studio.html, then the mutated source replaces PLANROUTES). A mutation is CAUGHT only when a check fails (exit code 1 with a
// FAIL line). A crash (exit 2), a timeout or a run that still passes is not a catch, and the run fails if any mutation lives.
// Run: NODE_PATH=$(npm root -g) node plan/mutations.js [studio.html]
const fs = require('fs'), path = require('path'), os = require('os');
const {spawnSync} = require('child_process');
const src = fs.readFileSync(path.join(__dirname, 'routes.js'), 'utf8');
const page = process.argv[2] || 'studio.html';
const MUT = [
  ['map is tried before heat, so "heat map" is a map', "else if (has(q, TRIG.heat)) run = heat;\n    else if (has(q, TRIG.hist)) run = spread('hist');\n    else if (has(q, TRIG.box)) run = spread('box');\n    else if (has(q, TRIG.map)) run = map;", "else if (has(q, TRIG.map)) run = map;\n    else if (has(q, TRIG.heat)) run = heat;\n    else if (has(q, TRIG.hist)) run = spread('hist');\n    else if (has(q, TRIG.box)) run = spread('box');"],
  ['"distribution of" is a box, not a histogram', "hist: /\\b(histograms?|distributions? of)\\b/", "hist: /\\b(histograms?)\\b/"],
  ['a hybrid is named by its score alone, with no cue word', "if (!named && !has(q, HYBRID_CUE)) return null;", ""],
  ['the scripted dashboards\' words no longer keep their plans', "if (!H || has(q, NOT_HYBRID)) return null;", "if (!H) return null;"],
  ['an unmatched word no longer sends the ask back to agentPlan', "const clean = F => !F.stray.length && ", "const clean = F => "],
  ['a time grain no longer sends the ask back to agentPlan', "&& !(F.W.time || []).length", ""],
  ['the engine\'s refusal is ignored, so a ratio box plot is built', "const why = ctx.check(tile);\n    if (why) return", "const why = null;\n    if (why) return"],
  ['the map tile is drawn as bars, outside the suppression rule', "rows: ['zip3'], vals: B.meas, viz: 'map'", "rows: ['zip3'], vals: B.meas, viz: 'bars'"],
  ['dimensions come out in the resolver\'s order, not the order written', ".sort((a, b) => a.i - b.i)", ""],
  ['a scorecard is one card', "maxMeas: 4}", "maxMeas: 1}"],
  ['a named dimension that a measure does not reach is no longer refused', "if (!ctx.dimOK(d, m)) return", "if (false) return"],
  ['the map note about small cells is dropped', "'ZIP3 is restricted: an area with fewer than 11 members is suppressed (hatched, never zero), and the map hides more areas, smallest first, until no total gives one back. No area can be drilled.'", "'A map.'"],
];
let caught = 0, lived = [];
const {verdict} = require('../mut_verdict.js');
for (const [name, from, to] of MUT) {
  if (!src.includes(from)) { console.log('BAD MUTATION (text not found):', name); process.exit(2); }
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'routes-mut-')), 'routes.js');
  fs.writeFileSync(f, src.replace(from, to));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_routes.js'), page], {env: Object.assign({}, process.env, {ROUTES_SRC: f}), encoding: 'utf8', timeout: 240000});
  const out = (r.stdout || '') + (r.stderr || '');
  const failed = verdict(r) === 'caught';   // the shared rule (../mut_verdict.js): non-zero exit AND a FAIL line
  const how = failed ? 'caught by: ' + (out.split('\n').find(l => l.startsWith('FAIL')) || '').slice(5, 110) : r.status === 0 ? 'LIVED (every check passed)' : `not counted (exit ${r.status}${r.signal ? ', ' + r.signal : ''}: a crash or timeout is not a catch)`;
  console.log(`${failed ? 'caught' : 'LIVED '}  ${name}\n         ${how}`);
  if (failed) caught++; else lived.push(name);
}
console.log(`${caught}/${MUT.length} mutations caught by a failing check`);
process.exit(lived.length ? 1 : 0);
