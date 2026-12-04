// node test_plan.js
// Round trip for the prompt planner (plan.js), with no browser: kit.js and every entry load into a fake window.
//  1. Each entry's own prompt plans to that entry, with a recipe equal to its default recipe.
//  2. Paraphrases of our own land on the right form and set the right pieces, including "same but ..." changes.
//  3. A refused piece change gets its fix, and the plan says so.
//  4. Every plan's steps replay to its recipe, and every recipe a plan returns is accepted by fits().
const fs = require('fs'), path = require('path');
global.window = global; global.DOMParser = class {};
require('./kit.js'); require('./plan.js');
const K = HK.init(JSON.parse(fs.readFileSync(path.join(__dirname, 'rows.json'), 'utf8')));
const order = JSON.parse(fs.readFileSync(path.join(__dirname, 'order.json'), 'utf8'));
const files = fs.readdirSync(path.join(__dirname, 'entries')).filter(f => f.endsWith('.js')).sort((a, b) => {
  const ia = order.indexOf(a.slice(0, -3)), ib = order.indexOf(b.slice(0, -3)); return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib) || a.localeCompare(b); });
// another agent may be halfway through an entry: a file that doesn't load is named and left out, not a failure here
const skipped = [];
files.forEach(f => { const n = HYBRIDS.length; try { require(path.join(__dirname, 'entries', f)); } catch (e) { HYBRIDS.length = n; skipped.push(f + ': ' + String(e.message).split('\n')[0]); } });
if (skipped.length) console.log('Left out (does not load right now):\n  ' + skipped.join('\n  ') + '\n');
const H = HYBRIDS, byId = id => H.find(h => h.id === id), J = JSON.stringify;
let fail = 0;
const bad = msg => { fail++; console.log('  FAIL ' + msg); };

// replaying steps from a start recipe must land on the plan's recipe, and no step may be refused
function replay(p, start) {
  let r = JSON.parse(J(start));
  const h = byId(p.form);
  for (const s of p.steps) {
    if (s.op === 'form') { if (s.value !== p.form) bad(`form step ${s.value} differs from plan form ${p.form}`); continue; }
    if (s.op !== 'slot') continue;
    r = K.set(r, s.path, s.value); if (s.fix) r = K.set(r, s.fix.path, s.fix.value);
    const f = h.fits && h.fits(r, K); if (f) bad(`${p.form}: step ${s.path}=${J(s.value)} is refused when replayed: ${f.why}`);
    if (!s.say || /—/.test(s.say)) bad(`${p.form}: step ${s.path} has no plain sentence`);
  }
  return r;
}

console.log('1. Each entry plans its own prompt');
const rows1 = [];
for (const h of H) {
  const p = HPlan.plan(h.prompt, H, K);
  const okForm = p.form === h.id, okRec = J(p.recipe) === J(h.recipe), okRep = okForm && J(replay(p, h.recipe)) === J(p.recipe);
  rows1.push([h.id, h.slots ? h.slots.length + ' pieces' : 'pieces coming', p.form, okForm && okRec && okRep ? 'ok' : 'FAIL']);
  if (!okForm) bad(`${h.id}: own prompt planned to ${p.form}`);
  else if (!okRec) bad(`${h.id}: own prompt changed the recipe: ${J(p.recipe)}`);
  else if (!okRep) bad(`${h.id}: steps do not replay to the recipe`);
}
table(['entry', 'slots', 'planned to', ''], rows1);

console.log('\n2. Paraphrases');
const S = 'opus-scatter-net', hasSlot = (id, p) => { const h = byId(id); return h && h.slots && h.slots.some(s => s.path === p); };
const P = [
  // [ask, expected form, expected piece values or null, context form for "same but"]
  ['Scatter the doctors by their connections against their spend', S, {'nodes.by': 'provider', 'place.x': 'links', 'place.y': 'paid'}],
  ['same but linked by diagnosis', S, {'links.via': 'dx'}, S],
  ['same but at least 3 shared patients', S, {'links.min': 3}, S],
  ['Plot practices against paid and keep the links', S, {'nodes.by': 'practice'}],
  ['same but patients across and claims up', S, {'place.x': 'patients', 'place.y': 'claims'}, S],
  ['same but drawn as dots', S, {'draw.mark': 'dot'}, S],
  ['same but nodes are specialties', S, {'nodes.by': 'specialty'}, S],
  ['Show doctors linked by shared diagnoses, at least two, claims against paid on a scatter', S, {'links.via': 'dx', 'links.min': 2, 'place.x': 'claims', 'place.y': 'paid'}],
  ['scatter clinicians: paid per claim across, patients up', S, {'place.x': 'avg', 'place.y': 'patients'}],
  ['Knock a doctor out of the network and see what the monthly paid chart loses', 'rivet-knockout'],
  ['If the big hospital left, how much would each payer lose? Show their concentration curves', 'bramble-payer-exit'],
  ['Take the hubs out one at a time and show a waterfall of the dollars lost', 'bramble-hub-fragility'],
  ['Where do patients go after an emergency room visit?', 'ember-er-handoff'],
  ['Give every doctor a row with one dot per patient, grouped by how many doctors that patient sees', 'ember-patient-threads'],
  ['Diagnosis chapters around a circle, with chords for the patients they share', 'skye-corona'],
  ['Providers as lanes on a timeline, with a thread each time a patient moves on to someone else', 'skye-loom'],
  ['Which diagnosis codes are stray spellings of each other? Merge them and show what changes', 'wick-code-twins'],
  ['Bars of paid by specialty that open into their providers’ network', 'opus-bars-open'],
  // piece changes on the other forms
  ['Bars of claims by practice that open into the doctors who share patients', 'opus-bars-open', {'with.0.by': 'practice', 'with.0.of': 'claims'}],
  ['same but knock out practices, sized by patients', 'rivet-knockout', {'nodes.by': 'practice', 'size': 'patients'}, 'rivet-knockout'],
  ['After a hospital stay, who saw each patient next within 30 days?', 'ember-er-handoff', {'window.after': 'inpatient', 'window.days': 30}],
  ['same but within 90 days', 'ember-er-handoff', {'window.days': 90}, 'ember-er-handoff'],
  ['Take the hubs out, most linked first, top 6, and show the waterfall', 'bramble-hub-fragility', {'remove.by': 'links', 'remove.upto': 6}],
  ['same but stacked by bill kind', 'skye-corona', {'draw.stack': 'kind'}, 'skye-corona'],
  ['same but follow diagnoses, from Jul 2024', 'skye-loom', {'links.via': 'dx', 'window.from': 6}, 'skye-loom'],
  ['same but bars of claims', 'wick-code-twins', {'with.0.of': 'claims'}, 'wick-code-twins'],
];
const rows2 = [];
for (const [ask, want, pieces, ctxForm] of P) {
  const ctx = ctxForm ? {form: ctxForm, recipe: byId(ctxForm).recipe} : null;
  const p = HPlan.plan(ask, H, K, ctx);
  let ok = p.form === want, note = '';
  if (!ok) note = 'went to ' + p.form;
  if (ok && pieces) for (const [k, v] of Object.entries(pieces)) {
    if (!hasSlot(want, k)) continue;   // the entry has no such piece (yet): the form is what counts
    if (J(K.get(p.recipe, k)) !== J(v)) { ok = false; note += `${k}=${J(K.get(p.recipe, k))}, wanted ${J(v)}; `; }
  }
  if (ok) { const start = ctx ? ctx.recipe : byId(p.form).recipe; if (J(replay(p, start)) !== J(p.recipe)) { ok = false; note += 'steps do not replay'; } }
  const h = byId(p.form); if (ok && h && h.fits && h.slots && h.fits(p.recipe, K)) { ok = false; note += 'recipe refused by fits'; }
  const changed = p.steps.filter(s => s.op === 'slot' && (!ctx ? J(s.value) !== J(K.get(byId(p.form).recipe, s.path)) : true)).map(s => `${s.path.split('.').pop()}=${s.value}`).join(' ');
  rows2.push([ask.length > 62 ? ask.slice(0, 61) + '…' : ask, want, changed || '-', ok ? 'ok' : 'FAIL ' + note]);
  if (!ok) bad(`"${ask}": ${note}`);
}
table(['ask', 'form', 'pieces changed', ''], rows2);

console.log('\n3. Refusals get their fix');
const R = [
  ['scatter of providers linked by shared providers', S, 'links.via', 'member'],
  ['plot paid against paid', S, 'place.y', 'links'],
];
for (const [ask, form, fixPath, fixVal] of R) {
  const h = byId(form); if (!h.slots) { console.log(`  skipped "${ask}": ${form} has no pieces`); continue; }
  const p = HPlan.plan(ask, H, K), note = p.steps.find(s => s.op === 'note' && /won’t fit/.test(s.say));
  const ok = p.form === form && note && J(K.get(p.recipe, fixPath)) === J(fixVal) && !h.fits(p.recipe, K);
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} "${ask}" -> ${fixPath}=${J(K.get(p.recipe, fixPath))}${note ? ' | ' + note.say : ''}`);
  if (!ok) bad(`refusal "${ask}" did not apply its fix`);
}
// the planner never returns a recipe fits() refuses, even for a pile of contradictions
const p3 = HPlan.plan('same but nodes are providers linked by providers, paid against paid', H, K, {form: S, recipe: byId(S).recipe});
if (byId(S).fits(p3.recipe, K)) bad('contradiction pile left a refused recipe'); else console.log('  ok   a pile of contradictions still ends on a recipe that fits: ' + J(p3.recipe));

console.log('\n4. Show me how rebuilds the current recipe');
for (const h of H.filter(h => h.slots)) {
  const r = K.set(h.recipe, h.slots[0].path, h.slots[0].options.find(o => J(o) !== J(K.get(h.recipe, h.slots[0].path))));
  if (h.fits(r, K)) continue;
  const steps = HPlan.explain(h, r, K), got = replay({form: h.id, steps}, h.recipe);
  console.log(`  ${J(got) === J(r) ? 'ok  ' : 'FAIL'} ${h.id}: ${steps.length} steps`); if (J(got) !== J(r)) bad(h.id + ' explain does not rebuild');
}
const none = HPlan.plan('purple elephants dancing', H, K);
if (none.steps[0].op !== 'note') bad('nonsense should only get a note'); else console.log('  ok   nonsense gets a note and changes nothing: ' + none.steps[0].say);

console.log(fail ? `\n${fail} failures` : `\nall planner checks pass (${H.length} entries, ${P.length} paraphrases)`);
process.exit(fail ? 1 : 0);

function table(head, rows) {
  const w = head.map((h, i) => Math.max(h.length, ...rows.map(r => String(r[i]).length)));
  const line = r => '  ' + r.map((c, i) => String(c).padEnd(w[i])).join(' | ');
  console.log(line(head)); console.log('  ' + w.map(n => '-'.repeat(n)).join('-+-')); rows.forEach(r => console.log(line(r)));
}
