// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one start-from-a-source rule at a time in a copy of the built page and runs test_source.js on it. Every mutation must be
// caught (a FAIL line and a non-zero exit). Each anchor must occur exactly once in studio.html.
// Run: node adapt/mutations_source.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const ONLY = process.env.ONLY ? process.env.ONLY.split('|') : null;
// The print dialog also traps Shift+Tab. Match only the source dialog.
const sourceButtons = "const f = [...dlg.querySelectorAll('button')]; if (!f.length) return; const i = f.indexOf(document.activeElement); ";
const M = [
  ['a start draws by a person key', "!!DIM[id] && FB[id] && FB[id].datatype !== 'key' && FB[id].sensitivity !== 'restricted';", "!!DIM[id] && !!FB[id];"],
  ['a table nothing can draw starts anyway', "if (!s.extra && !s.first){ try { toast(s.why); } catch (e) {} sound('refuse'); A.say(`Not started. ${s.why}`); return {ok: false, why: s.why}; }", "if (!s.first){ S.source = id; return {ok: true}; }"],
  ['offers ignore what fits', "const ds = s.dims.filter(d => !state.rows.includes(d) && ok(d, state.vals.filter(isM)))", "const ds = s.dims.filter(d => ok(d, state.vals.filter(isM)))"],
  ['more than the row allows is offered', "  return out.slice(0, cap);", "  return ds.concat(ms).concat(ms);"],
  ['undo forgets the view', 'Object.assign(state, before.view);', ''],
  ['undo keeps the source', 'S.source = before.source;', ''],
  ['undo loses key kinds', 'S.sourceKinds = before.kinds;', 'S.sourceKinds = [];'],
  ['undo leaves the wrong lens lit', 'syncLens(); renderAll();', 'renderAll();'],
  ['the start leaves the workspace alone', "const from = S.ws, to = !s.extra && STEP.workspace && S.ws === 'classic' ? STEP.workspace : S.ws;", "const from = S.ws, to = S.ws;"],
  ['the field list is not regrouped', "  if (STEP.fields) state.lens = STEP.fields;", ""],
  ['Tab leaves the dialog', sourceButtons + "if (e.shiftKey && i <= 0){ e.preventDefault(); f[f.length - 1].focus(); }", sourceButtons + "if (false){ }"],
  ['Esc does not return focus', "body.classList.remove('adsrcon'); if (opener && opener.isConnected) opener.focus(); }", "body.classList.remove('adsrcon'); }"],
  ['key kinds are not signals', "(S.sourceKinds || []).forEach(k => rows.push({signal: k, value: 1,", "[].forEach(k => rows.push({signal: k, value: 1,"],
  ['a second source with the same id is taken', "|| EXTRA.some(y => y.source === x.source)) return false;", ") return false;"]
];
// Judged by ../mut_verdict.js: a FAIL line and a non-zero exit is a catch; a crash or a timeout is not. The
// unmutated page runs first and must pass, or nothing is judged (audit 3, Antigravity P1-15c).
const {verdict, why, baseline} = require('../mut_verdict.js');
const runOn = f => spawnSync(process.execPath, [path.join(__dirname, 'test_source.js'), f], {encoding: 'utf8', env: process.env, timeout: 240000});
{
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'adc-')), f = path.join(dir, 'studio.html'); fs.writeFileSync(f, src);
  const no = baseline(runOn(f)); fs.rmSync(dir, {recursive: true, force: true});
  if (no){ console.log('BASELINE', no); process.exit(2); }
}
let bad = 0;
for (const [name, a, b] of M){
  if (ONLY && !ONLY.includes(name)) continue;
  const k = src.split(a).length - 1; if (k !== 1){ console.log(`ANCHOR ${k}x: ${name}`); bad++; continue; }
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'adc-')), f = path.join(dir, 'studio.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = runOn(f), v = verdict(r);
  console.log(v === 'caught' ? 'caught  ' : v === 'survived' ? 'SURVIVED' : v.toUpperCase().padEnd(8), name, v === 'caught' ? '' : why(r));
  if (v !== 'caught') bad++;
  fs.rmSync(dir, {recursive: true, force: true});
}
const ran = M.filter(m => !ONLY || ONLY.includes(m[0])).length;
console.log(`${ran - bad} of ${ran} mutations caught`);
process.exit(bad ? 1 : 0);
