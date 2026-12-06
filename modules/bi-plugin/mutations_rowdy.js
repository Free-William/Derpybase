// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Known-bad copies of the Rowdy host glue: each one must make test_rowdy_rows.js or test_rowdy_hosts.js fail.
// `python3 build.py powerbi-rowdy && node mutations_rowdy.js` (Power BI mutations rebuild the visual, so they're slow)
'use strict';
const fs = require('fs'), path = require('path'), {spawnSync} = require('child_process');
const M = [
  ['core/rowdy_rows.js', "const scale = vmax > 1 && vmax <= 127 ? 127 : 1;", "const scale = 1;", '0-127 velocities read as 0-1'],
  ['core/rowdy_rows.js', "const cRaw = String(val(r, 'channel') == null ? '' : val(r, 'channel')).trim(), c = ch[cRaw] || ch[cRaw.toLowerCase()];", "const cRaw = String(val(r, 'channel') == null ? '' : val(r, 'channel')).trim(), c = ch[cRaw] || ch[cRaw.toLowerCase()] || ch.kick;", 'an unknown channel guessed as the kick'],
  ['core/rowdy_rows.js', "if (seen.has(key)) {", "if (false) {", 'two notes on one step both kept'],
  ['core/rowdy_rows.js', "if (!Number.isInteger(step) || step < 0)", "if (!isFinite(step) || step < 0)", 'a fractional step played'],
  ['core/rowdy_rows.js', "if (!steps) { refused.push(", "if (!steps) { (", 'a step past 32 dropped silently'],
  ['core/rowdy_rows.js', "note[k] = String(nx);", "", 'the step dials (semi, gate, chance, ratchet) dropped'],
  ['core/rowdy_rows.js', "if (!isFinite(nx) || nx < lo || nx > hi || (whole && !Number.isInteger(nx)))", "if (!isFinite(nx))", 'a dial out of range passed to the toy'],
  ['rowdy/tableau/rowdy_main.js', "roles.extras = (ms.encodings || [])", "roles.none = (ms.encodings || [])", "Tableau ignores the Extras encoding"],
  ['core/rowdy_host.js', "if (last && last.el === el && last.sig === sig", "if (false && last && last.el === el && last.sig === sig", 'every redraw restarts the toy (a resize stops the beat)'],
  ['core/rowdy_host.js', "+ '|' + r.notes.concat(r.refused).join('|')", "", 'a newly refused row never shows'],
  ['core/rowdy_host.js', "audio: canSound ? 'on-click' : null", "audio: null", 'sound never starts'],
  ['core/rowdy_host.js', "const mode = o.mode === 'pattern' ? 'pattern' : 'song'", "const mode = 'pattern'", 'the whole song never plays'],
  ['rowdy/tableau/rowdy_main.js', "['channel', 'step', 'pattern', 'pitch', 'velocity'].forEach", "['channel', 'step', 'velocity'].forEach", 'Tableau drops the Pattern and Pitch fields'],
  ['rowdy/powerbi/src/visual.ts', 'this.bpm = (play && (play.bpm as number)) || 0;', 'this.bpm = 0;', "Power BI ignores the format pane's tempo"],
];
let caught = 0;
for (const [file, from, to, what] of M) {
  const p = path.join(__dirname, file), orig = fs.readFileSync(p, 'utf8');
  if (orig.split(from).length !== 2) { console.log(`ANCHOR? ${what} (${file})`); continue; }
  fs.writeFileSync(p, orig.replace(from, to));
  let failed = false;
  try {
    if (file.endsWith('.ts')) spawnSync('python3', [path.join(__dirname, 'build.py'), 'powerbi-rowdy'], {stdio: 'ignore'});
    failed = spawnSync('node', [path.join(__dirname, 'test_rowdy_rows.js')], {stdio: 'ignore'}).status !== 0
      || spawnSync('node', [path.join(__dirname, 'test_rowdy_hosts.js')], {stdio: 'ignore', timeout: 300000}).status !== 0;
  } finally {
    fs.writeFileSync(p, orig);
    if (file.endsWith('.ts')) spawnSync('python3', [path.join(__dirname, 'build.py'), 'powerbi-rowdy'], {stdio: 'ignore'});
  }
  if (failed) caught++; else console.log(`MISSED ${what}`);
}
// the Power BI mutations rebuild from a mutated source; the copy under src/vendor is rebuilt by build.py each time
console.log(`${caught}/${M.length} rowdy mutations caught`);
process.exit(caught === M.length ? 0 : 1);
