// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one piece-picker rule at a time in a copy of the built page and runs test_picker.js on it. Every mutation must
// be caught (a FAIL line and a non-zero exit, see mut_verdict.js); one that survives means the tests don't guard that rule.
// Each anchor must occur exactly once in studio.html, so a break lands where it is meant to.
// Run: node picker/mutations.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  // [name, find, replace]
  ['pieces on the shelves drop out of Build', 'const shows = id => inSet(id) || onShelf(id) || P.hold.has(id);', 'const shows = id => inSet(id) || P.hold.has(id);'],
  ['unticking a piece on the shelves is allowed', '  if (!on && onShelf(id)){\n    const msg = `Kept', '  if (false){\n    const msg = `Kept'],
  ['the choice is not saved', 'store.set(KEY, JSON.stringify(P.set === null', 'void (KEY, JSON.stringify(P.set === null'],
  ['the field tree ignores the project set', '    if (!inProject(f.id)) continue;\n', ''],
  ['the command palette ignores the project set', "FIELDS.filter(f => inProject(f.id)).forEach(f => out.push({k:'Add'", "FIELDS.forEach(f => out.push({k:'Add'"],
  ['fits next offers pieces outside the project', "FB[id] && inProject(id) && FB[id].status==='built'", "FB[id] && FB[id].status==='built'"],
  ['a held piece pulls toward pieces outside the project', 'const A = assoc(id).filter(a => inProject(a.id));', 'const A = assoc(id);'],
  ['select-all ticks only the first field of a group', 'setMany(g, i.checked, name);', 'setMany(g.slice(0, 1), i.checked, name);'],
  ['search reads names only, not meanings or caveats', 'const t = words(f); return', "const t = (f.name + ' ' + (f.caption || '')).toLowerCase(); return"],
  ['/ opens the palette while picking', "if (e.key === '/' && !typing){", 'if (false){'],
  ['Escape does not close the picker', "if (e.key === 'Escape' && !$('#cmdk.on')){", 'if (false){'],
  ['Escape closes the picker even with a search typed', 'if (state.q.trim()) return void clearQ(); close();', 'close();'],
  ['the empty search offers no way out', "${q ? '<button type=\"button\" class=\"chipbtn\" data-pkclearq>Clear the search</button>' : ''}", ''],
  ['the pick step ignores prefers-reduced-motion', "const reduced = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;\nconst ids", 'const reduced = () => false;\nconst ids'],
  ['the tick pulse plays under reduced motion', '  .pkrow.pk-pulse,.pkgrp.pk-pulse>.pkgh,.pkrow.pk-shake,.pickhead .pkcap.on{animation:none}', '  .pkrow.pk-shake{animation:none}'],
  // with the feel layer on the page FEEL.setSound remembers the mute too, so the break has to take both ways of saving it away
  ['the mute is not remembered', "  if (window.FEEL && FEEL.setSound) FEEL.setSound(on);\n  if (window.SNAP) SNAP.sound = on;\n  store.set('derpy-snap-sound', on ? 'on' : 'off');\n  const sb", "  if (window.FEEL) FEEL.sound = on;\n  if (window.SNAP) SNAP.sound = on;\n  const sb"],
  ['a sound plays without its caption', 'const cap = CAP; if (cap){', 'const cap = CAP; if (false){'],
  ['the AI build skips the pick step', 'if (ids.length) await PICKER.rehearse(ids, {wait: sleep, keep: !replay', 'if (false) await PICKER.rehearse(ids, {wait: sleep, keep: !replay'],
  ['the snap replay skips the pick step', 'if (window.PICKER) await PICKER.rehearse([...saved.vals', 'if (false) await PICKER.rehearse([...saved.vals'],
  ['the snap replay keeps the pieces it borrowed', '    window.PICKER && PICKER.release();\n    HIST.restoring = false;', '    HIST.restoring = false;'],
  ['All leaves the layer narrowed', 'function all(){ P.set = null;', 'function all(){ P.set = new Set(STARTER);'],
  ['the starter set forgets the palette presets', "(typeof PRESETS !== 'undefined' ? PRESETS : []).forEach", '[].forEach'],
  ['a broken saved value empties the project', "try { o = JSON.parse(store.get(KEY) || 'null'); } catch (e) { o = null; }", "try { o = JSON.parse(store.get(KEY) || 'null'); } catch (e) { o = {v: 1, ids: []}; }"],
  ['a part-ticked group shows as ticked', 'i.checked = on === g.length; i.indeterminate = on > 0 && on < g.length; gEl', 'i.checked = on > 0; i.indeterminate = false; gEl'],
];
const {why, tally} = require('../mut_verdict.js');
const T = tally(), broken = [];
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pickmut-'));
for (const [name, a, b] of M) {
  const hits = src.split(a).length - 1;
  if (hits !== 1) { broken.push(name); console.log(`MISSING or repeated anchor (${hits} hits) for mutation:`, name); continue; }
  const f = path.join(dir, 'studio.html'); fs.writeFileSync(f, src.replace(a, () => b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_picker.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r);
  console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, '·', why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('picker mutations', M.length));
process.exit(T.ok(M.length) && !broken.length ? 0 : 1);
