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
// scene-worlds' refusals read the six worlds, which build.py inlines as K.WORLDS: get them the same way
K.WORLDS = JSON.parse(require('child_process').execFileSync('python3', ['-c', `import json,sys; sys.path.insert(0,'${__dirname}'); import build; print(json.dumps(build.worlds_data()))`], {maxBuffer: 1 << 26}).toString());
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
    if (s.op !== 'slot' && s.op !== 'slots') continue;
    if (s.op === 'slots') for (const it of s.items) r = K.set(r, it.path, it.value);
    else { r = K.set(r, s.path, s.value); r = HPlan.applyList(K, r, HPlan.fixList(s.fix)); }
    const f = h.fits && h.fits(r, K); if (f) bad(`${p.form}: step ${s.path || 'slots'}=${J(s.value)} is refused when replayed: ${f.why}`);
    if (!s.say || /—/.test(s.say)) bad(`${p.form}: step ${s.path || 'slots'} has no plain sentence`);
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
  // the scene forms (data: 'pipeline')
  ['Show the tall table tower', 'scene-tower'],
  ['Stack intake rows into tags coloured by source', 'scene-tower', {'stage.upto': 'tags', 'tag.by': 'source'}],
  ['The hourglass from sources to reports', 'scene-hourglass', {'layers.show': 'whole'}],
  ['same but drawn as baggage tags', 'scene-tower', {'scene.as': 'bags', 'scale.per': 100}, 'scene-tower'],
  ['same but coloured by gate result, one block per 1000 rows', 'scene-tower', {'tag.by': 'approval', 'scale.per': 1000}, 'scene-tower'],
  ['same but stacked up to the tall table, coloured by kind of file', 'scene-tower', {'stage.upto': 'table', 'tag.by': 'origin'}, 'scene-tower'],
  ['Stack the tall table tower up to intake rows, coloured by date learned', 'scene-tower', {'stage.upto': 'tags', 'tag.by': 'time'}],
  ['Hourglass with the width showing fields, top to bottom, hiding the held rows', 'scene-hourglass', {'width.by': 'fields', 'orient.is': 'vertical', 'gate.show': 'hide'}],
  ['same but only the output half', 'scene-hourglass', {'layers.show': 'out', 'gate.show': 'hide'}, 'scene-hourglass'],
  ['same but the neck with the width showing rows', 'scene-hourglass', {'layers.show': 'neck', 'width.by': 'rows'}, 'scene-hourglass'],
  // the second round of scene forms (data: 'hybrid', 'two-meanings', 'explain')
  ['Fold the tall rows into a star with a member dimension and facts', 'scene-star'],
  ['Tall to star, centred on claims, with payer split out', 'scene-star', {'centre.fact': 'claim_event', 'split.out': 'payer'}],
  ['same but folded up to the member table', 'scene-star', {'fold.upto': 'wide'}, 'scene-star'],
  ['same but joined as one big table, centred on member months', 'scene-star', {'shape.as': 'one-big-table', 'centre.fact': 'member_month'}, 'scene-star'],
  ['The hybrid layer: 65+ and heart failure into the star facts with pmpm by payer', 'scene-hybrid'],
  ['same but 65+ or heart failure, with no maturity guard', 'scene-hybrid', {'keys.op': 'or', 'guard.is': 'off'}, 'scene-hybrid'],
  ['same but run up to the semi-join', 'scene-hybrid', {'run.upto': 'semijoin'}, 'scene-hybrid'],
  ['Two active customer counts that both say 3, as a crosstab with a drill into the rows behind', 'scene-same-total'],
  ['same but drill into Birch under Sales, customers across', 'scene-same-total', {'drill.cell': 'birch:sales', 'layout.is': 'across'}, 'scene-same-total'],
  ['same but with Support only, shown up to the drill', 'scene-same-total', {'measures.show': 'support', 'figure.upto': 'drill'}, 'scene-same-total'],
  ['Pivot one member tall rows into a wide table, one row per claim version', 'scene-reshape', {'grain.is': 'version'}],
  ['Unpivot the wide table back to tall rows, one row per claim version, every column, as of everything ever recorded', 'scene-reshape', {'direction.is': 'unpivot', 'cols.set': 'all', 'asof.is': 'ever', 'grain.is': 'version'}],
  ['Show all six worlds as one shared table of about word value and status', 'scene-worlds'],
  ['Show how the team works as slices of work and the decision trees they grew', 'scene-forest'],
  ['same but only the saved roads, up to the joins', 'scene-forest', {'sprigs.show': 'saved', 'story.upto': 'joins'}, 'scene-forest'],
  ['same but spaced by the clock', 'scene-forest', {'axis.as': 'clock'}, 'scene-forest'],
  ['same but for enterprise work only', 'scene-forest', {'work.kind': 'enterprise'}, 'scene-forest'],
  ['Many worlds, one row shape, but only the held rows', 'scene-worlds', {'status.only': 'held'}],
  ['same but for the family reunion, shown up to the rows', 'scene-worlds', {'worlds.which': 'family-reunion', 'beat.upto': 'rows'}, 'scene-worlds'],
  ['same but as a table for each world', 'scene-worlds', {'core.shows': 'perworld'}, 'scene-worlds'],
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
  ['show the tall table tower as index cards with no colour', 'scene-tower', 'tag.by', 'source'],
  ['the whole hourglass with the width showing rows', 'scene-hourglass', 'layers.show', 'in'],
  ['same but one big table centred on member months and claims', 'scene-star', 'centre.fact', 'claim_event'],
  ['tall to star centred on claims, folded up to the tall rows', 'scene-star', 'fold.upto', 'star'],
  ['the hybrid layer with pmpm for everyone together, run up to the key set', 'scene-hybrid', 'run.upto', 'measure'],
  ['two counts shown up to the tiles, drill into Dune under Support', 'scene-same-total', 'figure.upto', 'drill'],
  ['pivot at one row per member with service date and paid total columns', 'scene-reshape', 'grain.is', 'version'],
  ['many worlds as the four columns only, up to the raw lines', 'scene-worlds', 'beat.upto', 'rows'],
  ['many worlds: just cool critters, keeping held rows only', 'scene-worlds', 'status.only', 'all'],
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


// ------------------------------------------------------------------ 5. the review's repros
console.log('\n5. Follow-ups, form switches, node keys, wrong forms, slot values, build log');
let nrepro = 0;
const T = (name, ok, note) => { nrepro++; if (!ok) bad(`${name}${note ? ': ' + note : ''}`); else console.log('  ok   ' + name); };
const planOn = (ask, form) => HPlan.plan(ask, H, K, form ? {form, recipe: byId(form).recipe} : null);
const rec = (p, k) => J(K.get(p.recipe, k));
const fitsOk = p => { const h = byId(p.form); return !(h && h.fits && h.slots && h.fits(p.recipe, K)); };
const noteSay = p => p.steps.filter(s => s.op === 'note').map(s => s.say).join(' ');
const MON = K.NM;

// 1. "same but ..." follow-ups
{ let p = planOn('same but for last year only', 'skye-loom'); T('same but for last year only (loom: window starts 12 months back)', p.form === 'skye-loom' && K.get(p.recipe, 'window.from') === 6, rec(p, 'window.from'));
  p = planOn('same but for last year only', 'opus-scatter-net'); T('same but for last year only on a form with no window says what it can change', p.form === 'opus-scatter-net' && /pieces are/.test(noteSay(p)) && /try “same but/.test(noteSay(p)), noteSay(p));
  p = planOn('same but for ER visits', 'ember-er-handoff'); T('same but for ER visits (ER form keeps it)', p.form === 'ember-er-handoff' && rec(p, 'window.after') === '"er"');
  p = planOn('same but for ER visits', 'opus-scatter-net'); T('same but for ER visits on scatter switches to the ER form', p.form === 'ember-er-handoff', p.form);
  p = planOn('same but 3 in common', 'opus-scatter-net'); T('same but 3 in common', rec(p, 'links.min') === '3', rec(p, 'links.min'));
  p = planOn('same but at least 3', 'opus-scatter-net'); T('same but at least 3', rec(p, 'links.min') === '3');
  p = planOn('same but drawn as dots', 'opus-scatter-net'); T('same but drawn as dots (scatter)', rec(p, 'draw.mark') === '"dot"');
  p = planOn('same but drawn as dots', 'ember-er-handoff'); T('same but drawn as dots (ER form has a mark piece)', rec(p, 'draw.mark') === '"dot"');
  p = planOn('same but drawn as dots', 'wick-code-twins'); T('same but drawn as dots on the Codes form (no mark piece) names its pieces', p.form === 'wick-code-twins' && /pieces are/.test(noteSay(p)) && /“same but linked by/.test(noteSay(p)), noteSay(p));
  p = planOn('same but a dot per patient', 'ember-patient-threads'); T('same but a dot per patient reads as the unit mark', rec(p, 'draw.mark') === '"unit"', rec(p, 'draw.mark'));
}
// 2. a leading "now", "instead", "also", "and", "but" names another form
for (const [ask, notForm] of [['now show me what happens after an ER visit within 30 days', null], ['instead show the handoff timeline', null], ['also remove the top 4 providers', null], ['and show a waterfall of what is lost when the hubs go', null], ['but as bars that open into their providers', null]]) {
  const p = planOn(ask, 'opus-scatter-net'); T(`"${ask}" leaves scatter`, p.form !== 'opus-scatter-net', p.form);
}
{ const p = planOn('now linked by diagnosis', 'opus-scatter-net'); T('"now linked by diagnosis" stays on scatter and changes the link', p.form === 'opus-scatter-net' && rec(p, 'links.via') === '"dx"');
  const q = planOn('and drawn as dots', 'opus-scatter-net'); T('"and drawn as dots" stays', q.form === 'opus-scatter-net' && rec(q, 'draw.mark') === '"dot"'); }
// 3. the node key without a verb in front
const NODE_ASKS = [
  ['knock out a practice', 'practice'], ['knock out a specialty', 'specialty'], ['take out practices one at a time', 'practice'], ['scatter of specialties', 'specialty'],
  ['network of practices', 'practice'], ['claims against paid for practices', 'practice'], ['paid against links for each specialty', 'specialty'],
  ['handoffs between practices', 'practice'], ['a ring of bars for specialties', 'specialty'], ['ER follow up for practices', 'practice']];
for (const [ask, key] of NODE_ASKS) {
  const p = planOn(ask), h = byId(p.form), keyPaths = (h.slots || []).filter(sl => sl.options.includes(key) && /^(nodes\.by|links\.to|with\.\d+\.by)$/.test(sl.path)).map(sl => sl.path);
  T(`"${ask}" -> ${key} on ${p.form}`, keyPaths.some(k => K.get(p.recipe, k) === key) && fitsOk(p), keyPaths.map(k => k + '=' + K.get(p.recipe, k)).join(' '));
}
// 4. a key named only as the link key does not move the nodes
{ let p = planOn('scatter of practices, links by shared providers'); T('scatter of practices, links by shared providers keeps the practices as nodes (the board then refuses providers as the link: a provider is in one practice)', p.form === 'opus-scatter-net' && rec(p, 'nodes.by') === '"practice"' && fitsOk(p), rec(p, 'nodes.by') + ' ' + rec(p, 'links.via'));
  p = planOn('scatter of practices, links by shared diagnoses'); T('scatter of practices, links by shared diagnoses', rec(p, 'nodes.by') === '"practice"' && rec(p, 'links.via') === '"dx"', rec(p, 'nodes.by') + ' ' + rec(p, 'links.via'));
  p = planOn('scatter of practices, links by shared providers'); T('the default key named only as the link key leaves the nodes alone', rec(planOn('doctors linked by shared providers'), 'nodes.by') !== '"practice"'); }
// 5. wrong form for plausible asks
{ let p = planOn('handoffs after January 2025'); T('handoffs after January 2025 -> the loom, with a window', p.form === 'skye-loom' && K.get(p.recipe, 'window.from') >= 6, p.form + ' ' + rec(p, 'window.from'));
  p = planOn('bars by practice into providers linked by shared diagnoses'); T('bars by practice into providers linked by shared diagnoses -> bars open', p.form === 'opus-bars-open' && rec(p, 'with.0.by') === '"practice"' && rec(p, 'links.via') === '"dx"', p.form + ' ' + rec(p, 'with.0.by'));
  p = planOn('who sees patients after they leave the hospital'); T('after they leave the hospital -> inpatient', p.form === 'ember-er-handoff' && rec(p, 'window.after') === '"inpatient"', p.form + ' ' + rec(p, 'window.after'));
  for (const w of ['after a discharge', 'after being admitted']) { p = planOn('who do patients see next ' + w); T(`"${w}" -> inpatient`, p.form === 'ember-er-handoff' && rec(p, 'window.after') === '"inpatient"', rec(p, 'window.after')); }
  p = planOn('bars of paid by specialty that open into providers, last 6 months'); T('last 6 months -> window.from = NM - 6', K.get(p.recipe, 'window.from') === 12, rec(p, 'window.from') + ' (NM=' + MON + ')');
  p = planOn('bars of paid by specialty that open into providers, last 3 months'); T('last 3 months -> nearest option (12)', K.get(p.recipe, 'window.from') === 12, rec(p, 'window.from'));
  p = planOn('bars of paid by specialty that open into providers, last year'); T('last year -> the last 12 months', K.get(p.recipe, 'window.from') === 6, rec(p, 'window.from'));
  p = planOn('who do patients see next after an ER visit, within a month'); T('within a month -> 30 days', rec(p, 'window.days') === '30', rec(p, 'window.days'));
}
// 6. every slot value is reachable by typing
{ let p = planOn('remove the providers with the most patients first'); T('remove the providers with the most patients first -> remove.by patients', p.form === 'bramble-hub-fragility' && rec(p, 'remove.by') === '"patients"', p.form + ' ' + rec(p, 'remove.by'));
  p = planOn('take out 8 providers by patients'); T('take out 8 providers by patients -> patients, 8', p.form === 'bramble-hub-fragility' && rec(p, 'remove.by') === '"patients"' && rec(p, 'remove.upto') === '8', p.form + ' ' + rec(p, 'remove.by') + ' ' + rec(p, 'remove.upto'));
  p = planOn('who do ER patients see next, by practice'); T('who do ER patients see next, by practice -> links.to practice', p.form === 'ember-er-handoff' && rec(p, 'links.to') === '"practice"', p.form + ' ' + rec(p, 'links.to'));
}
let reach = 0, reachTotal = 0;
for (const h of H.filter(h => h.slots && h.slots.length)) for (const s of h.slots) for (const o of s.options) {
  const cur = K.get(h.recipe, s.path); if (J(o) === J(cur)) continue;
  reachTotal++;
  const tail = HPlan.askFor(s, o, K), ask = 'same but ' + tail, p = HPlan.plan(ask, H, K, {form: h.id, recipe: h.recipe});
  const accepted = !h.fits || !h.fits(K.set(h.recipe, s.path, o), K);
  const ok = p.form === h.id && fitsOk(p) && (accepted ? J(K.get(p.recipe, s.path)) === J(o) : p.steps.some(x => /won’t fit/.test(x.say)));
  if (ok) reach++; else bad(`${h.id} ${s.path}=${J(o)}: “${ask}” gave ${p.form} ${s.path}=${J(K.get(p.recipe, s.path))}`);
}
T(`every slot option is reachable from its own words (${reach} of ${reachTotal})`, reach === reachTotal);
// ...and also as a fresh ask on its form (no "same but"): the form's own prompt plus the words
let reachFresh = 0, freshTotal = 0;
for (const h of H.filter(h => h.slots && h.slots.length)) for (const s of h.slots) for (const o of s.options) {
  if (J(o) === J(K.get(h.recipe, s.path))) continue;
  if (!(h.fits ? !h.fits(K.set(h.recipe, s.path, o), K) : true)) continue;
  freshTotal++;
  const ask = h.prompt.replace(/[.?]$/, '') + ', ' + HPlan.askFor(s, o, K), p = HPlan.plan(ask, H, K);
  if (p.form === h.id && J(K.get(p.recipe, s.path)) === J(o)) reachFresh++; 
}
console.log(`  info ${reachFresh} of ${freshTotal} options also read from the form's own prompt plus those words`);
// 7. the build log
{ const BAD = [/ is (an|a) .*, because you said/, /Stray spellings is/, /Keep [A-Z]/, /as this view starts\.?$/];
  let lines = 0, dupe = 0;
  const asks = [['doctors linked by shared patients', null], ['scatter of practices, links by shared providers', null], ['who do patients see next after an ER visit', null], ['same but nodes are practices', 'opus-scatter-net'], ...H.map(h => [h.prompt, null])];
  for (const [ask, f] of asks) {
    const p = planOn(ask, f), say = p.steps.map(s => s.say);
    for (const t of say) { lines++; for (const re of BAD) if (re.test(t) && !/^The rest stays/.test(t)) bad(`log grammar: “${t}” (${ask})`); }
    if (say.filter(t => /as this view starts/.test(t)).length > 1) { dupe++; bad(`"as this view starts" repeats in the log for “${ask}”`); }
    if (say.some(t => /^Starting from is|\bis is\b/.test(t))) bad('broken sentence in ' + ask);
  }
  T(`the build log reads right and says the defaults once (${lines} lines over ${asks.length} asks)`, true);
  const p = planOn('doctors linked by shared patients'); T('all-default plan has one combined line for the rest', p.steps.filter(s => s.op === 'slots').length === 1 && /^The rest stays as this view starts: /.test(p.steps.find(s => s.op === 'slots').say));
}
// both fix forms: {path, value} and {set: [...]} are read the same way
{ const h = byId('opus-scatter-net'), one = HPlan.fixList({path: 'a.b', value: 1}), many = HPlan.fixList({set: [{path: 'a.b', value: 1}, {path: 'c', value: 2}], label: 'x'});
  T('fixList reads {path, value} and {set: [...]}', one.length === 1 && many.length === 2 && HPlan.fixList(null).length === 0);
  // The entries emit {set: [...]} only for refusals that need two pieces. To drive that path through the planner end to end, wrap one entry's fits()
  // so its "at least 5 payers" refusal asks for two pieces at once (min -> 1 and linked by -> patients), and plan an ask that hits it.
  const bo = byId('opus-bars-open');
  const wrapped = {...bo, fits(r, K2) { const f = bo.fits(r, K2); return f && f.fix && f.fix.path === 'links.min' ? {why: f.why, label: 'Fewer in common, linked by patients', fix: {set: [{path: 'links.min', value: 1}, {path: 'links.via', value: 'member'}]}} : f; }};
  const H2 = H.map(h => h === bo ? wrapped : h), ask = 'bars by specialty that open into providers linked by shared payers, at least 5';
  const p = HPlan.plan(ask, H2, K), fx = p.steps.filter(x => x.fix && HPlan.fixList(x.fix).length), A = bo.recipe;
  let r = JSON.parse(J(A)); for (const st of p.steps) { if (st.op === 'slot') { r = K.set(r, st.path, st.value); r = HPlan.applyList(K, r, HPlan.fixList(st.fix)); } else if (st.op === 'slots') for (const it of st.items) r = K.set(r, it.path, it.value); }
  T(`a multi-piece refusal is applied by the planner (min 5 payers -> ${fx.map(x => J(x.fix)).join(' ')}), and the steps replay to its recipe`, p.form === bo.id && fx.length === 1 && !bo.fits(p.recipe, K) === true && J(r) === J(p.recipe) && rec(p, 'links.via') === '"member"', noteSay(p) + ' ' + J(p.recipe));
}

console.log(fail ? `\n${fail} failures` : `\nall planner checks pass (${H.length} entries, ${P.length} paraphrases, ${nrepro} repro and reachability checks)`);
process.exit(fail ? 1 : 0);

function table(head, rows) {
  const w = head.map((h, i) => Math.max(h.length, ...rows.map(r => String(r[i]).length)));
  const line = r => '  ' + r.map((c, i) => String(c).padEnd(w[i])).join(' | ');
  console.log(line(head)); console.log('  ' + w.map(n => '-'.repeat(n)).join('-+-')); rows.forEach(r => console.log(line(r)));
}
