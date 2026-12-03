// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Known-bad versions of the snap kit and its boards: break one rule at a time in a copy of the built pages and make sure
// test_kit.js notices. A mutation that survives means the tests don't really check that rule.
// Run: node mutations_kit.js [explain.html] [pipeline.html]
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), {spawnSync} = require('child_process');
const EX = process.argv[2] || path.join(__dirname, '..', 'explain.html');
const PL = process.argv[3] || path.join(__dirname, '..', 'pipeline.html');
const M = [
  // [name, which page, find, replace]
  ['the kit snaps whatever it is given (no fit check)', 'both', 'const F = spec.fit(id, P.rail, B.state);\n    if (!F.ok) return F;', 'const F = {ok: true};'],
  ['a refusal changes the board', 'both', "    $$('.skit-sentence .chip').forEach(c => c.classList.toggle('clash'", "    B.state[P.rail].push(id);\n    $$('.skit-sentence .chip').forEach(c => c.classList.toggle('clash'"],
  ['the tooth is drawn with a different shape than Studio\'s', 'both', 'const cup = x => `M${x},0 V3 Q${x},8 ${x+5},8', 'const cup = x => `M${x},0 V4 Q${x},8 ${x+5},8'],
  ['Delete does nothing', 'both', "        unsnap(id); const n = (next &&", "        const n = (next &&"],
  ['the replay drops the last piece', 'both', 'for (const [rid, id] of order){', 'for (const [rid, id] of order.slice(0, -1)){'],
  ['undo forgets', 'both', 'function undo(){ if (B.busy || !B.history.length) return; B.state = B.history.pop();', 'function undo(){ if (B.busy || !B.history.length) return; B.history.pop();'],
  ['reshape: as-of ignores re-sends (every known version believed)', 'ex', 'const believed = new Set([...known].filter(v => !(replacedBy[v] && known.has(replacedBy[v]))));', 'const believed = known;'],
  ['reshape: the as-of piece adds no Version socket', 'ex', "concat(asofOf(st) && !base[g].includes('version') ? ['version'] : [])", 'concat([])'],
  ['reshape: Paid total measured one level too coarse', 'ex', '"paid_total":["member","claim","version"]', '"paid_total":["member","claim"]'],
  ['reshape: the wide table draws only the first column', 'ex', "...cols.map(a => [k, a])]);", "...cols.slice(0, 1).map(a => [k, a])]);"],
  ['shape: lines join on the version alone (fan-out let through)', 'ex', "j_lines: {label: 'Claim lines', rail: 'join', hue: HUE.line, teeth: ['version', 'line']", "j_lines: {label: 'Claim lines', rail: 'join', hue: HUE.line, teeth: ['version']"],
  ['shape: the star total is the one big table\'s, not its own', 'ex', 'return {rows: R.length, flat, starPaid, obtPaid};', 'return {rows: R.length, flat, starPaid: obtPaid, obtPaid};'],
  ['gate: a decision releases every hold', 'ex', "(v.release && st.dec.includes('d_' + v.release))", "st.dec.length > 0"],
  ['gate: taking a decision out leaves its values in the store', 'ex', 'const back = st.store.filter(id => !passes(id, st));', 'const back = [];'],
  ['clocks: the chart reads the latest cutoff whatever is snapped', 'ex', 'K = c ? C.known[c.cutoff_id] : {}', 'K = C.known[last]'],
  ['curate: teeth ignore refused units', 'pl', "const out = newRef > 0 ? [] : CSNAP_SLOTS", "const out = CSNAP_SLOTS"],
  ['curate: pieces and cards drift apart (snaps don\'t reach CUR.on)', 'pl', "CUR.on = st.on.slice(); const last", "const last"],
  ['curate: a blocking choice slips in without a word', 'pl', "if (cost.length && !r.freed) return {ok: false", "if (false) return {ok: false"],
  ['staging: a date key takes MM/DD/YYYY with no declared format', 'pl', "if (t === 'date') return ['iso'].concat(declared && src === 'EC' ? ['mdy'] : [], blank);", "if (t === 'date') return ['iso', 'mdy'].concat(blank);"],
  ['staging: an unmapped column snaps onto nothing', 'pl', "if (!P.key) return {ok: false,", "if (false) return {ok: false,"],
  ['kit: undo works mid-replay (corrupts the board)', 'both', 'function undo(){ if (B.busy || !B.history.length) return;', 'function undo(){ if (!B.history.length) return;'],
  ['kit: a replay saves a no-op undo step', 'both', "    B.busy = false;   // the replay ends on the board it started from, so it adds no undo step", "    B.history.push(JSON.parse(JSON.stringify(B.state))); B.busy = false;"],
  ['kit: outside changes skip the undo history', 'pl', 'adopt(st){ if (B.busy) return; push(); B.state = clone(st); render(); },', 'adopt(st){ if (B.busy) return; B.state = clone(st); render(); },'],
  ['curate: cards bypass the fit check', 'pl', "if (on && CSNAP && !CUR.on.includes(a) && !CUR.playing){", "if (false){"],
  ['curate: the badge stays green for a mix never run', 'pl', "${ok !== W.length ? 'bad' : match ? 'ok' : 'unv'}", "${ok !== W.length ? 'bad' : 'ok'}"],
  ['staging: blanks fit without a declared meaning', 'pl', "blank = T.blank ? ['blank'] : [];", "blank = ['blank'];"],
  ['gate: decisions release only on a direct snap', 'ex', "if (ev && ev.type !== 'replay' && !(BOARDS.gate && BOARDS.gate.busy) && st.dec.length){", "if (ev && ev.type === 'snap' && String(ev.id).startsWith('d_')){"],
  ['reshape: member repeats reported as blanks', 'ex', "copies = filled - nUsed;", "copies = 0;"],
  ['shape: roll-up offered again', 'ex', "...(st.join.includes('j_rolled') ? [] : [", "...(false ? [] : ["],
  ['reshape: the turn jumps instead of flying', 'ex', "      c.animate([{transform:", "      0 && c.animate([{transform:"],
  ['clocks: the cutoff line ignores the keys', 'ex', "if (ev.key === 'ArrowLeft' || ev.key === 'ArrowRight'){ ev.preventDefault(); go(", "if (false){ go("],
  ['clocks: a drag always lands on the first cutoff', 'ex', "go(nearest(toX(e2)));", "go(0);"],
];
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'kitmut-'));
const ex = fs.readFileSync(EX, 'utf8'), pl = fs.readFileSync(PL, 'utf8');
let caught = 0; const survived = [], broken = [];
for (const [name, where, find, repl] of M){
  let e = ex, p = pl, hit = 0;
  if ((where === 'ex' || where === 'both') && e.includes(find)){ e = e.split(find).join(repl); hit++; }
  if ((where === 'pl' || where === 'both') && p.includes(find)){ p = p.split(find).join(repl); hit++; }
  if (!hit || (where === 'both' && hit < 2)){ broken.push(name); console.log('MUTATION DOES NOT APPLY:', name); continue; }
  const fe = path.join(tmp, 'explain.html'), fp = path.join(tmp, 'pipeline.html');
  fs.writeFileSync(fe, e); fs.writeFileSync(fp, p);
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_kit.js'), fe, fp], {encoding: 'utf8', timeout: 240000});
  if (r.status !== 0){ caught++; console.log('caught  ', name, '·', (r.stdout.match(/FAIL [^\n{]+/) || ['(error)'])[0].slice(0, 110)); }
  else { survived.push(name); console.log('SURVIVED', name); }
}
console.log(`${caught}/${M.length} mutations caught`);
process.exit(survived.length || broken.length ? 1 : 0);
