// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// FlowCore on the real draft store, in node (no browser). Every check has a known-bad case it must reject.
// Run: node test_core.js [path/to/store.json]
'use strict';
const path = require('path');
const C = require(process.env.FLOW_CORE || './core.js');
const M = require(process.argv[2] || path.join(__dirname, '..', 'store.json'));
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond){ failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };
const rows = M.facts.claim_event['CUT-2025-H1'];
let V0_; const live = rows.filter(r => r.status !== 'void' && r.member_key);

for (const attr of ['bill_kind', 'specialty']){
  const nodes = C.preset(attr), V = C.visits(rows, nodes, attr);
  // 1. every non-void claim with a member is in exactly one visit; voids are counted as dropped (known-bad: counting voids)
  check(`${attr}: claims kept = non-void claims`, V.claims === live.length && V.dropped.void === rows.filter(r => r.status === 'void').length, [V.claims, live.length]);
  check(`${attr}: a void claim is never a visit`, !Object.values(V.byMember).flat().some(v => v.chains.some(c => rows.find(r => r.chain === c && r.status === 'void'))));
  // 2. visits are runs: no two consecutive visits of a member share a node (known-bad: one visit per claim)
  check(`${attr}: consecutive visits differ in node`, Object.values(V.byMember).every(vs => vs.every((v, i) => !i || vs[i - 1].node !== v.node)));
  check(`${attr}: visits < claims (runs fold)`, V.nVisits < V.claims);
  // 3. weights agree across nodes and links
  for (const kind of ['members', 'visits', 'paid']){
    const G = C.graph(V, kind);
    if (kind === 'visits') check(`${attr}: node visits sum to all visits`, Object.values(G.nodes).reduce((s, x) => s + x.w, 0) === V.nVisits);
    if (kind === 'visits') check(`${attr}: link moves sum to all moves`, Object.values(G.links).reduce((s, x) => s + x.w, 0) === V.nMoves);
    if (kind === 'paid') check(`${attr}: node paid sums to all paid`, Object.values(G.nodes).reduce((s, x) => s + x.w, 0) === live.reduce((s, r) => s + r.paid, 0));
  }
  const G = C.graph(V, 'members'), first = Object.values(G.links).sort((a, b) => b.w - a.w)[0];
  // members on a move, recomputed from the claim rows by a different route (known-bad: counting moves instead)
  const byM = {}; live.slice().sort((a, b) => a.svc < b.svc ? -1 : a.svc > b.svc ? 1 : (C.RANK[C.valueOf(attr, a)] || 9) - (C.RANK[C.valueOf(attr, b)] || 9) || String(a.chain).localeCompare(String(b.chain))).forEach(r => (byM[r.member_key] = byM[r.member_key] || []).push(nodes.find(x => x.values.includes(C.valueOf(attr, r))).id));
  const who = new Set(); for (const [m, seq] of Object.entries(byM)){ const runs = seq.filter((x, i) => !i || seq[i - 1] !== x); for (let i = 1; i < runs.length; i++) if (runs[i - 1] === first.a && runs[i] === first.b) who.add(m); }
  check(`${attr}: members on the biggest move recomputed`, who.size === first.w && C.membersOn(V, first.a, first.b).size === first.w, [who.size, first]);
  check(`${attr}: membersAt matches node members`, Object.values(G.nodes).every(x => C.membersAt(V, x.id).size === x.members));
  // 4. visit order: the 1st column holds every member once
  const S = C.steps(V, 'members', 5);
  check(`${attr}: 1st column = every member`, Object.values(S.cols[0]).reduce((s, x) => s + x.w, 0) === Object.keys(V.byMember).length);
  check(`${attr}: column k+1 <= column k`, S.cols.every((c, k) => !k || Object.values(c).reduce((s, x) => s + x.w, 0) <= Object.values(S.cols[k - 1]).reduce((s, x) => s + x.w, 0)));
  check(`${attr}: step links join consecutive columns`, S.links.every(l => S.cols[l.k - 1][l.a] && S.cols[l.k][l.b]));
  check(`${attr}: members beyond the last column counted`, S.beyond === Object.values(V.byMember).filter(vs => vs.length > S.K).length);
  check(`${attr}: the last column still holds at least 3 members`, Object.values(S.cols[S.K - 1]).reduce((s, x) => s + x.w, 0) >= 3);
  check(`${attr}: same-day claims at two nodes run in care order (ED before a stay)`, Object.values(V.byMember).every(vs => vs.every((v, i) => !i || vs[i - 1].start !== v.start || (C.RANK[nodes.find(x => x.id === vs[i - 1].node).values[0]] || 9) <= (C.RANK[nodes.find(x => x.id === v.node).values[0]] || 9))));
}

// 5. the grammar: each recipe draws its own mode, and the mode table is the one the docs state
const B = (o) => Object.assign({nodes: [], links: [], weight: [], order: [], follow: []}, o);
check('empty board draws nothing', C.mode(B({})) === 'empty');
check('nodes = map', C.mode(B({nodes: ['n_setting']})) === 'map');
check('nodes + weight = bubbles', C.mode(B({nodes: ['n_setting'], weight: ['w_paid']})) === 'bubbles');
check('nodes + links = network', C.mode(B({nodes: ['n_setting'], links: ['l_next']})) === 'network');
check('nodes + links + weight = sankey', C.mode(B({nodes: ['n_setting'], links: ['l_next'], weight: ['w_members']})) === 'sankey');
check('+ order = alluvial', C.mode(B({nodes: ['n_setting'], links: ['l_next'], weight: ['w_members'], order: ['o_visit']})) === 'alluvial');
check('+ member = dots', C.mode(B({nodes: ['n_setting'], follow: ['f_member']})) === 'dots');
check('links without nodes draw nothing', C.mode(B({links: ['l_next'], weight: ['w_members']})) === 'empty');
check('every recipe draws its mode', C.MODES.every(m => C.mode(B(C.recipe(m, B({nodes: ['n_specialty'], weight: ['w_paid']})))) === m));
check('a recipe keeps the chosen nodes and weight', C.recipe('sankey', B({nodes: ['n_specialty'], weight: ['w_paid']})).weight[0] === 'w_paid' && C.recipe('map', B({nodes: ['n_specialty']})).nodes[0] === 'n_specialty');

// 6. node edits
const base = C.preset('bill_kind');
const merged = C.merge(base, 'ed', 'inpt');
check('merge: one node fewer, values joined', merged.length === base.length - 1 && merged.find(x => x.id === 'inpt').values.join() === 'INPT,INPT-PROF,ED,ED-PROF');
const Vm = C.visits(rows, merged, 'bill_kind'), V0 = C.visits(rows, base, 'bill_kind');
const ms = C.merge(base, 'snf', 'inpt'), Vs = C.visits(rows, ms, 'bill_kind'), Gs = C.graph(Vs, 'members'), G0 = C.graph(V0, 'visits');
check('merge: moves between the merged nodes fold away', !Gs.links['inpt>snf'] && !Gs.links['snf>inpt'] && V0.nMoves - Vs.nMoves >= G0.links['inpt>snf'].w, [Vs.nMoves, V0.nMoves]);
check('merge: no claim is lost', Vm.claims === V0.claims);
const sp = C.split(merged, 'inpt', 'bill_kind');
check('split: every value gets its own node', sp.length === merged.length + 3 && ['INPT', 'INPT-PROF', 'ED', 'ED-PROF'].every(v => sp.filter(x => x.values.includes(v)).length === 1));
const mv = C.moveValue(base, 'OBS', 'ed');
check('move value: OBS joins Emergency, empty node removed', mv.find(x => x.id === 'ed').values.includes('OBS') && !mv.find(x => x.id === 'obs'));
const own = C.moveValue(base, 'ED-PROF', '*own*');
check('move value to its own node', own.length === base.length + 1 && own.find(x => x.values.length === 1 && x.values[0] === 'ED-PROF'));
const hid = base.map(x => x.id === 'office' ? Object.assign({}, x, {hidden: true}) : x), Vh = C.visits(rows, hid, 'bill_kind');
check('hidden node: its claims are dropped and counted', Vh.dropped.hidden === live.filter(r => r.bill_kind === 'OFFICE').length && Vh.claims === live.length - Vh.dropped.hidden);
const hi = base.map(x => x.id === 'inpt' ? Object.assign({}, x, {hidden: true}) : x), Vi = C.visits(rows, hi, 'bill_kind'), Gi = C.graph(Vi, 'members'), Gb = C.graph(V0_ = C.visits(rows, base, 'bill_kind'), 'members');
check('hidden node: no move is invented across it (office>snf only as often as it really happened)', (Gi.links['office>snf'] || {members: 0}).members === (Gb.links['office>snf'] || {members: 0}).members, [Gi.links['office>snf'], Gb.links['office>snf']]);
const csv = C.toCSV(base, 'bill_kind').trim().split('\n');
check('CSV: one row per source value', csv.length === 1 + base.reduce((s, x) => s + x.values.length, 0) && csv[0] === 'source_field,source_value,node,x,y,hidden');

// 7. time: where a member is
const [m, vs] = Object.entries(V0.byMember).find(([, v]) => v.length >= 3);
check('before the first claim: not drawn', C.whereAt(vs, C.t(vs[0].start) - C.DAY, 6) === null);
check('on a visit start: at that node', (C.whereAt(vs, C.t(vs[1].start), 6) || {}).at === vs[1].node);
const mid = C.t(vs[1].start) - 1000;
const w = C.whereAt(vs, mid, 6);
check('just before the next visit: travelling to it', w && w.to === vs[1].node && w.from === vs[0].node && w.u > .9, w);
check('after the last claim: stays where last seen', (C.whereAt(vs, C.t(vs[vs.length - 1].end) + 90 * C.DAY, 6) || {}).at === vs[vs.length - 1].node);
check(`span covers every visit (${m})`, (() => { const s = C.span(V0); return Object.values(V0.byMember).flat().every(v => v.start >= s.lo && v.end <= s.hi); })());

// ---------------------------------------------------------------- hybrids
{
  const nodes = C.preset('bill_kind'), V = C.visits(rows, nodes, 'bill_kind'), B = C.breakdown(V), G = C.graph(V, 'paid');
  // a node drawn as a chart sums to the node's paid (known-bad: giving a whole visit to its first claim's payer)
  check('hybrid: payer split sums to each node’s paid', Object.keys(G.nodes).every(id => Object.values(B[id]).reduce((s, c) => s + c.paid, 0) === G.nodes[id].paid));
  const byStore = {}; live.forEach(r => { const id = nodes.find(n => n.values.includes(r.bill_kind)).id; byStore[id + '|' + r.payer] = (byStore[id + '|' + r.payer] || 0) + r.paid; });
  check('hybrid: each bar equals the store’s paid for that node and payer', Object.entries(byStore).every(([k, v]) => { const [id, p] = k.split('|'); return B[id][p] && B[id][p].paid === v; }), byStore);
  check('hybrid: bar members are distinct members at that node with that payer', Object.keys(B).every(id => Object.entries(B[id]).every(([p, c]) => c.members === new Set(live.filter(r => nodes.find(n => n.values.includes(r.bill_kind)).id === id && r.payer === p).map(r => r.member_key)).size)));
  const order = C.stripOrder(V, nodes), y = {}; nodes.forEach(n => y[n.id] = n.y);
  check('strip: one row per member, no repeats', order.length === Object.keys(V.byMember).length && new Set(order).size === order.length);
  check('strip: rows grouped by first node, top to bottom as on the map', order.every((m, i) => !i || y[V.byMember[order[i - 1]][0].node] <= y[V.byMember[m][0].node]));
  check('hybridOK: charts fit places, not flow bars or dots', C.hybridOK('payer', 'network') && C.hybridOK('payer', 'bubbles') && !C.hybridOK('payer', 'sankey') && !C.hybridOK('payer', 'alluvial') && !C.hybridOK('payer', 'dots'));
  check('hybridOK: the strip goes with the dots only', C.hybridOK('strip', 'dots') && !C.hybridOK('strip', 'network'));
  check('recipe keeps a hybrid that fits and drops one that doesn’t', (C.recipe('bubbles', {nodes: ['n_setting'], as: ['g_payer']}).as || [])[0] === 'g_payer' && !C.recipe('sankey', {nodes: ['n_setting'], as: ['g_payer']}).as);
  check('hybrid(board) is null when the hybrid doesn’t fit the mode', C.hybrid({nodes: ['n_setting'], links: ['l_next'], weight: ['w_paid'], as: ['g_payer']}) === null && C.hybrid({nodes: ['n_setting'], links: ['l_next'], as: ['g_payer']}) === 'payer');
}

// ---------------------------------------------------------------- recipes: a flow in the gallery's shared format
{
  const set = (o, path, v) => { const c = JSON.parse(JSON.stringify(o)), ks = path.split('.'); let t = c; ks.slice(0, -1).forEach(k => t = t[k] = t[k] || {}); t[ks[ks.length - 1]] = v; return c; };
  const boards = [];
  for (const nodes of [['n_setting'], ['n_specialty']]) for (const links of [[], ['l_next']]) for (const weight of [[], ['w_members'], ['w_visits'], ['w_paid']]) for (const extra of [{}, {order: ['o_visit']}, {follow: ['f_member']}, {follow: ['f_member', 'f_date']}, {as: ['g_payer']}, {follow: ['f_member', 'f_date'], as: ['g_strip']}]){
    const b = Object.assign({nodes, links, weight}, extra); if (b.order && !links.length) continue; if (b.follow) b.weight = []; boards.push(b); }
  const sig = b => [C.mode(b), C.hybrid(b), C.fields(b).attr, C.mode(b) === 'dots' ? C.fields(b).date : null, ['bubbles', 'sankey', 'alluvial'].includes(C.mode(b)) ? C.fields(b).weight || 'members' : null].join('|');
  const bad = boards.filter(b => { const back = C.fromRecipe(C.toRecipe(b)); return !back.board || sig(back.board) !== sig(b); });
  check(`recipe: toRecipe then fromRecipe draws the same flow (${boards.length} boards)`, !bad.length, bad.slice(0, 3));
  // known-bad: a recipe the grammar can't draw is refused with a reason and a fix that makes it fit
  const refused = [{nodes: {by: 'provider'}}, {nodes: {by: 'kind'}, draw: {mark: 'band'}}, {nodes: {by: 'kind'}, order: 'visit'}, {nodes: {by: 'kind'}, links: {via: 'member', seq: 'next'}, draw: {mark: 'band'}, with: [{chart: 'bars', by: 'payer', of: 'paid', join: 'inside'}]},
    {nodes: {by: 'kind'}, links: {via: 'member', seq: 'next'}, with: [{chart: 'strip', join: 'path'}]}, {nodes: {by: 'kind'}, links: {via: 'provider'}}, {nodes: {by: 'kind'}, size: 'links'}];
  const outs = refused.map(r => { const a = C.fromRecipe(r); return {r, a, fixed: a.fix ? C.fromRecipe(set(r, a.fix.path, a.fix.value)) : null}; });
  check('recipe: every unfit recipe is refused with a plain reason', outs.every(o => !o.a.board && o.a.why && o.a.why.length > 20), outs.map(o => o.a));
  check('recipe: each refusal’s fix makes the recipe fit (or names the next fix)', outs.every(o => o.fixed && (o.fixed.board || (o.fixed.fix && C.fromRecipe(set(set(o.r, o.a.fix.path, o.a.fix.value), o.fixed.fix.path, o.fixed.fix.value)).board))), outs.map(o => [o.a.fix, o.fixed]));
  check('recipe: a Sankey of charts is fixed into a network of charts', (() => { const o = outs[3]; return o.fixed && o.fixed.board && C.mode(o.fixed.board) === 'network' && C.hybrid(o.fixed.board) === 'payer'; })());
}


// ---------------------------------------------------------------- journeys: a clock, colour, size, KPIs and a finale on the nodes
{
  const fs = require('fs'), data = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'journeys', 'journeys.json'), 'utf8'));
  const J = C.JOURNEY, tz = C.preset('triage');
  // the triage preset is the scenario's own zones: every zone a patient's path visits is a node row, and each node row is visited by someone
  const used = new Set(); data.items.forEach(it => it.path.forEach(p => used.add(p[0])));
  check('triage preset: node rows = the zones the journeys data visits', tz.length === used.size && tz.every(z => used.has(z.id) && z.values[0] === z.id && z.x > 0 && z.x < 1 && z.y > 0 && z.y < 1), [tz.map(z => z.id), [...used]]);
  check('triage preset: not a care-setting node set (no claim value maps into it)', !rows.some(r => tz.some(z => z.values.includes(r.bill_kind))));
  const B = o => Object.assign({nodes: [], links: [], weight: [], order: [], follow: [], as: [], clock: [], colour: [], sizeby: [], show: []}, o);
  check('a clock on nodes draws journeys', C.mode(B({nodes: ['n_setting'], clock: ['c_aligned']})) === 'journeys' && C.mode(B({nodes: ['n_specialty'], clock: ['c_week']})) === 'journeys');
  check('triage zones alone draw journeys, on the first-contact clock', C.mode(B({nodes: ['n_triage']})) === 'journeys' && C.fields(B({nodes: ['n_triage']})).clock === 'aligned');
  check('a clock without nodes draws nothing; colour without a clock does not make journeys', C.mode(B({clock: ['c_week']})) === 'empty' && C.mode(B({nodes: ['n_setting'], colour: ['k_payer']})) === 'map');
  check('fields reads every journey piece', (f => f.clock === 'week' && f.colour === 'esi' && f.sizeby === 'cost' && f.kpis && f.finale)(C.fields(B({nodes: ['n_triage'], clock: ['c_week'], colour: ['k_esi'], sizeby: ['s_cost'], show: ['p_kpis', 'x_finale']}))));
  check('journeys is a mode button, and its recipe draws journeys on either source', C.MODES.includes('journeys') && ['n_setting', 'n_specialty', 'n_triage'].every(n => C.mode(B(C.recipe('journeys', B({nodes: [n]})))) === 'journeys'));
  check('the journeys recipe keeps a colour the source carries and swaps one it lacks', C.recipe('journeys', B({nodes: ['n_triage'], clock: ['c_week'], colour: ['k_esi']})).colour[0] === 'k_esi' && C.recipe('journeys', B({nodes: ['n_setting'], clock: ['c_week'], colour: ['k_esi']})).colour[0] === 'k_payer' && C.recipe('journeys', B({nodes: ['n_setting'], clock: ['c_week']})).clock[0] === 'c_week');
  check('any other mode’s recipe leaves the triage zones for the care settings (they only draw journeys)', C.MODES.filter(m => m !== 'journeys').every(m => C.recipe(m, B({nodes: ['n_triage']})).nodes[0] === 'n_setting'));
  // recipes: every journeys board the sources can draw round-trips through toRecipe and fromRecipe
  const jb = [];
  for (const nodes of ['n_setting', 'n_specialty', 'n_triage']) for (const clock of ['c_aligned', 'c_week']) {
    const S = J.SUPPORT[C.journeySource({nodes: [nodes]})];
    for (const colour of S.colour) for (const size of S.size) for (const show of [[], ['p_kpis'], ['x_finale'], ['p_kpis', 'x_finale']])
      jb.push(B({nodes: [nodes], clock: [clock], colour: [Object.keys(J.colour).find(k => J.colour[k] === colour)], sizeby: [Object.keys(J.size).find(k => J.size[k] === size)], show})); }
  const bad = jb.filter(b => { const back = C.fromRecipe(C.toRecipe(b)); return !back.board || JSON.stringify(['nodes', 'clock', 'colour', 'sizeby', 'show'].map(r => back.board[r])) !== JSON.stringify(['nodes', 'clock', 'colour', 'sizeby', 'show'].map(r => b[r])); });
  check(`journeys recipe: toRecipe then fromRecipe gives the same board (${jb.length} boards)`, !bad.length && jb.length > 100, bad.slice(0, 2));
  check('journeys recipe uses the new words', (r => r.draw.mark === 'journey' && r.window.by === 'week' && r.encode.color === 'esi' && r.nodes.by === 'triage' && r.with.length === 2)(C.toRecipe(B({nodes: ['n_triage'], clock: ['c_week'], colour: ['k_esi'], sizeby: ['s_cost'], show: ['p_kpis', 'x_finale']}))) && C.RECIPE_NEEDS.some(x => /journey/.test(x)));
  // known-bad: what a source can't draw is refused with a reason and a fix that makes it fit
  const set2 = (o, p, v) => { const c = JSON.parse(JSON.stringify(o)), ks = p.split('.'); let t = c; ks.slice(0, -1).forEach(k => t = t[k] = t[k] || {}); t[ks[ks.length - 1]] = v; return c; };
  const J0 = {nodes: {by: 'kind'}, draw: {mark: 'journey'}, window: {by: 'week'}, encode: {color: 'payer', size: 'cost'}};
  const unfit = [set2(J0, 'encode.color', 'esi'), set2(J0, 'nodes.by', 'triage') && set2(set2(J0, 'nodes.by', 'triage'), 'encode.size', 'visits'), set2(J0, 'encode.color', 'tint'), set2(J0, 'window.by', 'hour'), set2(J0, 'links', {via: 'member', seq: 'next'}),
    set2(J0, 'order', 'visit'), set2(J0, 'size', 'paid'), set2(J0, 'with', [{chart: 'bars'}]), {nodes: {by: 'triage'}, draw: {mark: 'dot'}}, set2(J0, 'nodes.by', 'provider')];
  const outs = unfit.map(r => { const a = C.fromRecipe(r); return {r, a, fixed: a.fix ? C.fromRecipe(set2(r, a.fix.path, a.fix.value)) : null}; });
  check('journeys recipe: every unfit recipe is refused with a plain reason', outs.every(o => !o.a.board && o.a.why && o.a.why.length > 20), outs.map(o => o.a));
  check('journeys recipe: each refusal’s fix makes it fit', outs.every(o => o.fixed && o.fixed.board && C.mode(o.fixed.board) === 'journeys'), outs.filter(o => !(o.fixed && o.fixed.board)).map(o => [o.a, o.fixed]));
  // the words: an ask becomes a recipe the grammar accepts
  const ask = 'patients moving through ER triage over a week, coloured by acuity', rr = C.recipeFromWords(ask), fr = C.fromRecipe(rr);
  check('wordsFor lists the journeys words, and only the modes’ own', C.wordsFor('journeys').some(w => w.path === 'encode.color' && w.value === 'esi') && !C.wordsFor('sankey').some(w => w.path.startsWith('encode')) && C.wordsFor().length > C.wordsFor('journeys').length && C.wordsFor('journeys').every(w => w.modes.includes('journeys')));
  check('"patients moving through ER triage over a week, coloured by acuity" becomes a triage journeys recipe', rr && rr.nodes.by === 'triage' && rr.draw.mark === 'journey' && rr.window.by === 'week' && rr.encode.color === 'esi' && fr.board && C.mode(fr.board) === 'journeys' && fr.board.clock[0] === 'c_week' && fr.board.colour[0] === 'k_esi', [rr, fr]);
  const rr2 = C.recipeFromWords('journeys through care settings coloured by payer, with a heat strip'), fr2 = C.fromRecipe(rr2);
  check('the same words on claims give a claims journeys recipe', fr2.board && fr2.board.nodes[0] === 'n_setting' && fr2.board.colour[0] === 'k_payer' && fr2.board.show.includes('x_finale'), [rr2, fr2]);
  check('known-bad: an ask with no colour word sets no colour', !('encode' in C.recipeFromWords('patients moving through ER triage over a week')));
  check('the other modes’ asks are untouched', (r => r && r.size === 'paid' && !r.encode && !r.draw)(C.recipeFromWords('care settings by paid')));
  // claims as journey items: the same visits, as paths
  for (const attr of ['bill_kind', 'specialty']){
    const nodes = C.preset(attr), V = C.visits(rows, nodes, attr), JI = C.journeyItems(V), sp = C.span(V);
    check(`${attr} journeys: one item per member, a path entry per visit (after "unseen")`, JI.items.length === Object.keys(V.byMember).length && JI.items.every(it => it.path[0][0] === 'unseen' && it.path.length === V.byMember[it.id].length + 1 && it.path.slice(1).every((p, i) => p[0] === V.byMember[it.id][i].node)));
    check(`${attr} journeys: path times are minutes since the member’s first visit, in order`, JI.items.every(it => it.path[1][1] === 0 && it.path.every((p, i) => !i || p[1] >= it.path[i - 1][1])));
    check(`${attr} journeys: paid so far ends at the members’ paid, and sums to the store’s`, JI.items.every(it => Math.abs(it.s.allowed[it.s.allowed.length - 1][1] - V.byMember[it.id].reduce((s, v) => s + v.paid, 0) / 100) < 1e-6) && Math.abs(JI.items.reduce((s, it) => s + it.a.paid_total, 0) - live.reduce((s, r) => s + r.paid, 0) / 100) < 1e-6);
    check(`${attr} journeys: paid and visits never go backwards in time or in amount`, JI.items.every(it => ['allowed', 'visits'].every(k => it.s[k].every((p, i) => !i || (p[0] >= it.s[k][i - 1][0] && p[1] >= it.s[k][i - 1][1])))));
    check(`${attr} journeys: the calendar start puts every member on their first claim’s date; the horizons cover everything`, JI.items.every(it => Math.round(sp.t0 / 60000 + it.start) * 60000 === C.t(V.byMember[it.id][0].start)) && JI.items.every(it => it.path[it.path.length - 1][1] < JI.horizon && it.start + it.path[it.path.length - 1][1] < JI.wallHorizon));
  }
  check('journeys: nothing in view is an empty result, not a zero', (e => e.items.length === 0 && e.span === null)(C.journeyItems(C.visits([], C.preset('bill_kind'), 'bill_kind'))));
}

console.log(`${n - failed.length}/${n} checks passed`);
process.exit(failed.length ? 1 : 0);
