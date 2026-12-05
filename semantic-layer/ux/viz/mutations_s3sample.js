// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Mutation check for the time-layered Sankey's sample rows: each mutation breaks one rule in a copy of studio.html and
// test_s3sample.js must fail on it. A mutation that survives means a rule has no witness.
// Run: node mutations_s3sample.js [path/to/studio.html]   (exits non-zero if any survive or a mutation no longer applies)
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['the power split loses part of each source', "v:a.quads * b.quads / P})));", "v:a.quads * b.quads / P * 0.9})));"],
  ['the sample drops fuels burned directly', "R.filter(r => r.from!=='power' && r.to!=='power').forEach(r => rows.push(", "[].forEach(r => rows.push("],
  ['the sample falls back to the 2015-2025 years', "const E = window.FLOW_SECTORS_LONG || window.FLOW_SECTORS; if (!E", "const E = window.FLOW_SECTORS; if (!E"],
  ['the Data switch is gone', "${(window.FLOW_SECTORS_LONG || window.FLOW_SECTORS) ? `<select data-s3data", "${false ? `<select data-s3data"],
  ['the switch is ignored when drawing', "if (viz==='sankey' && state.s3data==='energy'){ const E = energyS3Rows();", "if (false){ const E = energyS3Rows();"],
  ['sample nodes keep cross-filter hooks', "const h = vizSankey3D(E, 0).replace(/ data-cfd=\"[^\"]*\" data-cfv=\"[^\"]*\"/g, '')", "const h = vizSankey3D(E, 0)"],
  ['the sample reads in no unit', "v.toFixed(2)) + ' quads';", "v.toFixed(2));"],
  ['Studio\'s formats stay on quads after drawing', "} finally { [lab, colorFor, fmt] = sv; }", "} finally { }"],
  ['a pinned tile forgets the sample', "s3depth:state.s3depth, s3data:state.s3data||null}; }", "s3depth:state.s3depth}; }"],
  ['dashboard tiles show the switch', "#tiles [data-s3data]{display:none}", "#tiles [data-s3data]{}"],
  ['the AI walkthrough never shows the energy layers', "    if (!energyS3Rows()) continue;\n", "    continue;\n"],
  ['nodes lose their base-period outline', "prev: j ? NT[j-1] : null, base: j ? NT[0] : null, baseName: per[0], title:", "prev: j ? NT[j-1] : null, base: null, baseName: per[0], title:"],
  ['the outline is drawn on the base layer too', "base: j ? NT[0] : null,", "base: NT[0],"],
  ['a new AI tile keeps the sample on', "state.keyset = []; state.s3data = null; state.vz", "state.keyset = []; state.vz"],
];
const {why, tally} = require('../mut_verdict.js');
const T = tally(); let missing = 0;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 's3mut-'));
for (const [name, a, b] of M) {
  const k = src.split(a).length - 1;
  if (k !== 1) { console.log(k ? 'AMBIGUOUS anchor for mutation:' : 'MISSING anchor for mutation:', name); missing++; continue; }
  const f = path.join(dir, 'studio.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_s3sample.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r); console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('sample-rows mutations', M.length));
process.exit(T.ok(M.length) && !missing ? 0 : 1);
