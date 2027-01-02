// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Known-bad copies of the Groovy host glue: each one must make test_groovy_rows.js or test_groovy_hosts.js fail.
// `python3 build.py powerbi-groovy && node mutations_groovy.js` (Power BI mutations rebuild the visual, so they're slow)
'use strict';
const fs = require('fs'), path = require('path'), {spawnSync} = require('child_process');
const M = [
  ['core/groovy_rows.js', "const scale = vmax > 1 && vmax <= 127 && vels.every(v => Number.isInteger(v)) ? 127 : 1;", "const scale = 1;", '0-127 velocities read as 0-1'],
  ['core/groovy_rows.js', "&& vels.every(v => Number.isInteger(v)) ? 127", "? 127", 'one velocity of 1.5 makes the whole song near-silent'],
  ['core/groovy_rows.js', "const num = v => (blank(v) || typeof v === 'boolean') ? NaN :", "const num = v => false ? NaN :", 'a blank step plays at step 0'],
  ['core/groovy_rows.js', "bars: '1'", "repeats: '1'", "the host-only song written with the wrong column"],
  ['core/groovy_rows.js', "const cRaw = String(val(r, 'channel') == null ? '' : val(r, 'channel')).trim(), c = ch[cRaw] || ch[cRaw.toLowerCase()];", "const cRaw = String(val(r, 'channel') == null ? '' : val(r, 'channel')).trim(), c = ch[cRaw] || ch[cRaw.toLowerCase()] || ch.kick;", 'an unknown channel guessed as the kick'],
  ['core/groovy_rows.js', "if (seen.has(key)) {", "if (false) {", 'two notes on one step both kept'],
  ['core/groovy_rows.js', "if (!Number.isInteger(step) || step < 0)", "if (!isFinite(step) || step < 0)", 'a fractional step played'],
  ['core/groovy_rows.js', "if (!steps) { refused.push(", "if (!steps) { (", 'a step past 32 dropped silently'],
  ['core/groovy_rows.js', "note[k] = String(nx);", "", 'the step dials (semi, gate, chance, ratchet) dropped'],
  ['core/groovy_rows.js', "if (!isFinite(nx) || nx < lo || nx > hi || (whole && !Number.isInteger(nx)))", "if (!isFinite(nx))", 'a dial out of range passed to the toy'],
  ['groovy/tableau/groovy_main.js', "else roles.extras.push(c);", "", "Tableau drops the step dials in Details"],
  ['core/groovy_host.js', "if (st.out && st.sig === sig", "if (false && st.out && st.sig === sig", 'every redraw restarts the toy (a resize stops the beat)'],
  ['core/groovy_host.js', "const sig = notesSig + '|' + said.join('|')", "const sig = notesSig + '|'", 'a newly refused row never shows'],
  ['core/groovy_host.js', "audio: engine(st)", "audio: null", 'sound never starts'],
  ['core/groovy_host.js', "const mode = o.mode === 'pattern' || !r.tables || r.tables.song.length < 2 ? 'pattern' : 'song'", "const mode = 'pattern'", 'the whole song never plays'],
  ['core/groovy_host.js', "|| !r.tables || r.tables.song.length < 2 ?", "|| !r.tables ?", 'one pattern left in song mode (blank picker)'],
  ['core/groovy_host.js', "if (wasPlaying && toy.play) toy.play();", "", 'changing Play mode while it plays stops the beat'],
  ['core/groovy_host.js', "if (old && r.tables && typeof old.setRows === 'function' && st.mode === mode)", "if (false)", 'a filter while it plays needs a second click for sound'],
  ['core/groovy_host.js', "Math.min(240, Math.max(40, Math.round(+b)))", "Math.round(+b)", 'any tempo accepted'],
  ['groovy/powerbi/src/visual.ts', 'GroovyHost.dispose(this.root);', 'GroovyHost.dispose(document.createElement("div"));', 'a removed visual keeps playing'],
  ['groovy/powerbi/src/visual.ts', 'if (src) src.textContent =', 'this.root.textContent = ""; if (src) src.textContent =', 'loading more rows wipes the playing toy'],
  ['groovy/tableau/groovy_main.js', "if ((k === 'pattern' || k === 'pitch') && !roles[k]) roles[k] = c; else", "", 'Tableau reads Pattern and Pitch in Details as dials'],
  ['groovy/tableau/derpy-groovy.trex', '<encoding id="details">', '<encoding id="pitch"><display-name>Pitch</display-name><role-spec><role-type>discrete-dimension</role-type></role-spec><fields max-count="1"/></encoding>\n    <encoding id="details">', 'a fifth encoding (Tableau 2026.3 refuses the manifest)'],
  ['core/groovy_rows.js', "pats.sort((a, b) => rank(a) - rank(b) ||", "pats.sort((a, b) => 0 ||", "the toy rests on whichever pattern the host sorted first"],
  ['groovy/tableau/groovy_main.js', "optional: 'Velocity and Details are optional;", "nothing: 'Velocity and Details are optional;", "Tableau's empty state names wells it doesn't have"],
  ['core/groovy_host.css', '.rh-said { flex: 0 0 auto; }', '.rh-said { min-width: 0; }', 'the "rows not played" note cut off in a narrow tile'],
  ['groovy/powerbi/src/visual.ts', 'value: PLAY_ITEMS.find(i => i.value === this.mode) || PLAY_ITEMS[0],', 'value: this.mode as any,', "the format pane's Play box shows blank"],
  ['groovy/powerbi/src/visual.ts', 'this.bpm = (play && (play.bpm as number)) || 0;', 'this.bpm = 0;', "Power BI ignores the format pane's tempo"],
];
const {verdict, why, baseline} = require(path.join(__dirname, '..', '..', 'semantic-layer', 'ux', 'mut_verdict.js'));
const suites = ['test_groovy_rows.js', 'test_groovy_hosts.js'];
const run = suite => spawnSync('node', [path.join(__dirname, suite)], {encoding: 'utf8', timeout: 300000});
for (const suite of suites) {
  const no = baseline(run(suite));
  if (no) { console.log('BASELINE', suite, no); process.exit(2); }
}
let caught = 0;
const ONLY = process.env.ONLY ? new RegExp(process.env.ONLY) : null;   // ONLY='regex' reruns just the matching mutations
for (const [file, from, to, what] of M.filter(m => !ONLY || ONLY.test(m[3]))) {
  const p = path.join(__dirname, file), orig = fs.readFileSync(p, 'utf8');
  if (orig.split(from).length !== 2) { console.log(`ANCHOR? ${what} (${file})`); continue; }
  fs.writeFileSync(p, orig.replace(from, to));
  let failed = false;
  try {
    // a mutation that doesn't build would leave the clean visual in dist and pass for the wrong reason
    if ((file.endsWith('.ts') || file.startsWith('core/')) && spawnSync('python3', [path.join(__dirname, 'build.py'), 'powerbi-groovy'], {stdio: 'ignore'}).status !== 0) { console.log(`BUILD FAILED ${what}`); continue; }
    for (const suite of suites) {
      const r = run(suite), v = verdict(r);
      if (v === 'caught') { failed = true; break; }
      if (v !== 'survived') { console.log(v, suite, why(r)); break; }
    }
  } finally {
    fs.writeFileSync(p, orig);
    if (file.endsWith('.ts') || file.startsWith('core/')) spawnSync('python3', [path.join(__dirname, 'build.py'), 'powerbi-groovy'], {stdio: 'ignore'});
  }
  if (failed) caught++; else console.log(`MISSED ${what}`);
}
// core/ and Power BI mutations rebuild the visual from the mutated source (build.py copies core/ into src/vendor), and
// rebuild it clean afterwards; the Tableau dist is rebuilt by test_groovy_hosts.js itself
const n = M.filter(m => !ONLY || ONLY.test(m[3])).length;
console.log(`${caught}/${n} groovy mutations caught`);
process.exit(caught === n ? 0 : 1);
