// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Adapt: Build's workspace as rows. This file only reads rows and draws them:
//   places, tools, placements, workspaces, presentations, rules  (adapt/*.csv, embedded as window.ADAPT_ROWS)
//   the parity floor                                           (testing/usability/parity_floor.csv, as window.ADAPT_FLOOR)
// and it keeps three more tables in the session: signals (what the task looks like), proposals (changes asked for,
// with the gate that passed or refused each) and the placement log (append-only: a change is a new row that names the
// row it supersedes).
//
// Three promises, each checked by adapt/test_adapt.js:
//   1. A tool's home never moves by itself. A rule or a model may only put a COPY on the one marked strip, or take its
//      own copy away. Folding homes into the Tools bar is a workspace a person chooses (or accepts on a card).
//   2. Whoever proposes (the rule engine here, or anything calling ADAPT.propose) writes rows, and the rows pass the
//      gates below or nothing changes. Refused proposals are kept, with the gate.
//   3. Every change is in the ledger with its reason and signals, and one press undoes it. Reset goes back to how
//      Studio ships.
// Runs after dock.js (it uses the page's globals: state, renderBuild, renderAll, runAgent, toast, FB, TIME_DIMS).
(function(){
'use strict';
const ROWS = window.ADAPT_ROWS, FLOOR = window.ADAPT_FLOOR || {};
if (!ROWS || typeof renderBuild !== 'function') return;
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
const body = document.body, KEY = 'derpy-adapt';
const TOOLS = Object.fromEntries(ROWS.tools.map(t => [t.tool, t])), PLACES = Object.fromEntries(ROWS.places.map(p => [p.place, p]));
const WS = Object.fromEntries(ROWS.workspaces.map(w => [w.workspace, w]));
const STRIP = ROWS.places.find(p => p.kind === 'strip'), BAR = ROWS.places.find(p => p.kind === 'popout');
// tabs.csv: the tabs that have a workspace, and where each one's strip stands. A tool, a rule or a placement with no tab is Build's.
const TABS = Object.fromEntries((ROWS.tabs || [{tab: 'build', title: 'Build'}]).map(t => [t.tab, t]));
const tabOf = r => r.tab || 'build', inTab = r => tabOf(r) === state.tab, covered = () => !!TABS[state.tab];
const CAP = +STRIP.capacity || 5, STEADY = 3;
const play = (n, el) => { try { window.FEEL && FEEL.play && FEEL.play(n, el ? {el} : undefined); } catch (e) {} };
const calm = () => !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
const say = t => { try { typeof toast === 'function' && toast(t); } catch (e) {} };

// ------------------------------------------------------------------ the session's own tables
const saved = (() => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { return {}; } })();
const q = new URLSearchParams(location.search);
const S = {
  ws: WS[q.get('adapt')] ? q.get('adapt') : WS[saved.ws] ? saved.ws : (ROWS.workspaces.find(w => +w.default) || {workspace: 'classic'}).workspace,
  level: ['off', 'suggest', 'ask'].includes(q.get('adaptlevel')) ? q.get('adaptlevel') : ['off', 'suggest', 'ask'].includes(saved.level) ? saved.level : 'suggest',
  pres: Object.assign(Object.fromEntries(ROWS.presentations.filter(p => p.default).map(p => [p.family, p.presentation])), saved.pres || {}),
  dock: !!saved.dock, open: false,
  log: [], seq: 0,          // placement rows: {id, op: put|take|reset, ws, tool, place, origin: default|you|proposed, supersedes, by}
  ledger: [], proposals: [], signals: [], uses: {}, taskUses: {}, tried: saved.tried || {}, asks: [], taskAsks: [], epoch: 0, hadView: false, revealed: {}, cardOff: {}, pending: null, from: null, fresh: {}
};
function resetTask(){ S.taskUses = {}; S.taskAsks = []; S.epoch++; }
const persist = () => { try { localStorage.setItem(KEY, JSON.stringify({ws: S.ws, level: S.level, pres: S.pres, dock: S.dock, tried: S.tried, you: S.log.filter(r => r.origin === 'you')})); } catch (e) {} };
const row = r => { r.id = r.id || 'P' + (++S.seq); S.log.push(r); return r; };
ROWS.placements.forEach((p, i) => S.log.push({id: 'D' + (i + 1), op: 'put', ws: p.workspace, tool: p.tool, place: p.place, order: +p.order || 0, origin: 'default'}));
(saved.you || []).forEach(r => { if (TOOLS[r.tool] && PLACES[r.place]) row({op: r.op, ws: r.ws || null, tool: r.tool, place: r.place, origin: 'you', supersedes: null}); });

// The live placements: rows after the last reset, in this workspace or in every one, that no later row supersedes.
// A take by you with nothing to supersede is a dismissal: it stands until something of yours replaces it.
function live(log){
  log = log || S.log;
  const from = log.map(r => r.op).lastIndexOf('reset') + 1, rows = log.slice(from).filter(r => !r.ws || r.ws === S.ws || r.origin !== 'default');
  const dead = new Set(rows.map(r => r.supersedes).filter(Boolean));
  // the latest row for a tool in a place wins over older ones for that same pair
  const last = {}; rows.forEach(r => { if (!dead.has(r.id)) last[r.tool + '@' + r.place] = r; });
  return Object.values(last);
}
const at = (tool, place, L) => (L || live()).find(r => r.tool === tool && r.place === place);
// the strip shows the copies of the surface you are on: a kit's copies stay with its workspace
const onStrip = L => (L || live()).filter(r => r.place === STRIP.place && r.op === 'put' && inTab(TOOLS[r.tool]) && (state.tab !== 'build' || (TOOLS[r.tool].kit || '') === (WS[S.ws].kit || '')));
const SURF = 'surface';   // where a kit's panels stand; a panel is placed like a tool: 'panel:<id>' put at the surface
const dismissed = (tool, L, place) => { const r = at(tool, place || STRIP.place, L); return !!r && r.op === 'take' && r.origin === 'you'; };
const shown = (panel, L) => { const r = at('panel:' + panel, SURF, L); return !!r && r.op === 'put'; };
// Is the tool's home showing? Folded = a put into the pop-out bar stands, and you have not put it back home.
function folded(tool, L){ if (TOOLS[tool].kit) return true; L = L || live(); const t = TOOLS[tool], f = at(tool, BAR.place, L), h = at(tool, t.home, L); return !!f && f.op === 'put' && !(h && h.op === 'put' && h.origin === 'you'); }
const sig = L => (L || live()).filter(r => r.op === 'put' || r.origin === 'you').map(r => [r.op, r.tool, r.place, r.origin].join(':')).sort().join(' ');

// ------------------------------------------------------------------ depth and the gates
// Actions from rest until the tool runs: at home it is where Studio ships it (the parity floor measures that), a copy
// on the strip is one press, and in the Tools bar it is two (open the bar, press the tool).
const far = tool => !!+(TOOLS[tool].far || 0);
function depth(tool, L){ const c = at(tool, STRIP.place, L); return !folded(tool, L) ? (far(tool) && !(c && c.op === 'put') ? 2 : Math.min(1, floorOf(tool))) : at(tool, STRIP.place, L) && at(tool, STRIP.place, L).op === 'put' ? 1 : 2; }
function floorOf(tool){ const f = FLOOR[TOOLS[tool].parity]; return f == null ? Infinity : f; }
// One change: {op: add|remove|fold|unfold|pin|dismiss, tool, place}. apply() appends rows to a log and returns it.
function apply(changes, who, log, by){
  const origin = who === 'you' ? 'you' : 'proposed';
  changes.forEach(c => {
    const L = live(log), cur = at(c.tool, c.place, L), t = TOOLS[c.tool];
    const add = r => log.push(Object.assign({id: 'P' + (++S.seq), ws: null, tool: c.tool, by, rule: c.rule || (c.was && c.was.rule) || null}, r));
    if (c.op === 'add') add({op: 'put', place: STRIP.place, origin: c.origin || origin, supersedes: cur ? cur.id : null});
    else if (c.op === 'pin') add({op: 'put', place: STRIP.place, origin: 'you', supersedes: cur ? cur.id : null});
    else if (c.op === 'remove' || c.op === 'dismiss'){ const s = at(c.tool, STRIP.place, L); if (c.op === 'dismiss') add({op: 'take', place: STRIP.place, origin: 'you', supersedes: s ? s.id : null}); else if (s) add({op: 'take', place: STRIP.place, origin: c.origin || origin, supersedes: s.id}); }
    else if (c.op === 'show'){ const s = at(c.tool, SURF, L); add({op: 'put', place: SURF, origin: c.origin || origin, supersedes: s ? s.id : null}); }
    else if (c.op === 'hide'){ const s = at(c.tool, SURF, L); add({op: 'take', place: SURF, origin: c.origin || origin, supersedes: s ? s.id : null}); }
    else if (c.op === 'fold'){ const h = at(c.tool, t.home, L); add({op: 'put', place: BAR.place, origin: c.origin || origin, supersedes: h && h.origin === 'you' ? h.id : null}); }
    else if (c.op === 'unfold') add({op: 'put', place: t.home, origin: 'you', supersedes: null});
    else if (c.op === 'restore'){ const s = at(c.tool, c.place, L); add({op: c.was.op, place: c.place, origin: c.was.origin, supersedes: s ? s.id : null, ws: c.was.ws || null}); }
    else if (c.op === 'clear'){ const s = at(c.tool, c.place, L); if (s) add({op: 'take', place: c.place, origin: 'proposed', supersedes: s.id}); }
  });
  return log;
}
// The inverse of a batch against the live rows it would change: what stood there comes back, or the place is cleared.
function inverse(changes, L){
  L = L || live();
  return changes.slice().reverse().flatMap(c => { const place = c.op === 'show' || c.op === 'hide' ? SURF : c.op === 'fold' ? BAR.place : c.op === 'unfold' ? TOOLS[c.tool].home : STRIP.place, was = at(c.tool, place, L); const back = was ? {op: 'restore', tool: c.tool, place, was: {op: was.op, origin: was.origin, ws: was.ws, rule: was.rule}} : {op: 'clear', tool: c.tool, place};
    // folding a tool you had put back at its home takes that row of yours away, so undoing the fold brings it back too
    const h = c.op === 'fold' && at(c.tool, TOOLS[c.tool].home, L); return h && h.origin === 'you' ? [back, {op: 'restore', tool: c.tool, place: TOOLS[c.tool].home, was: {op: h.op, origin: h.origin, ws: h.ws, rule: h.rule}}] : [back]; });
}
const GATES = {
  reach: (ch) => { const bad = ch.find(c => !TOOLS[c.tool] || !['add', 'remove', 'fold', 'unfold', 'pin', 'dismiss', 'show', 'hide'].includes(c.op) || (c.place && !PLACES[c.place]) || ((c.op === 'show' || c.op === 'hide') !== (TOOLS[c.tool].kind === 'panel'))); return bad ? `No such tool, place or change: ${bad.tool || '?'} ${bad.op || '?'}` : ''; },
  floor: (ch, who, L2) => { const bad = ch.find(c => depth(c.tool, L2) > floorOf(c.tool)); return bad ? `${TOOLS[bad.tool].title} would be ${depth(bad.tool, L2)} actions away, and the parity floor (${TOOLS[bad.tool].parity}) allows ${floorOf(bad.tool)}` : ''; },
  yours: (ch, who, L2, L) => { if (who === 'you') return ''; const bad = ch.find(c => { const s = at(c.tool, STRIP.place, L), h = at(c.tool, TOOLS[c.tool].home, L); const v = at(c.tool, SURF, L); return (c.op === 'remove' && s && s.origin === 'you') || (c.op === 'add' && dismissed(c.tool, L)) || (c.op === 'fold' && h && h.origin === 'you') || (c.op === 'hide' && v && v.op === 'put' && v.origin === 'you') || (c.op === 'show' && dismissed(c.tool, L, SURF)); }); return bad ? `${TOOLS[bad.tool].title} is where you put it, so only you move it` : ''; },
  steady: (ch, who) => who === 'you' ? '' : ch.length > STEADY ? `${ch.length} changes at once, and at most ${STEADY} are allowed` : ch.some(c => c.op === 'fold' || c.op === 'unfold') ? 'It moves a home, and a home changes only when you accept it' : '',
  room: (ch, who, L2) => onStrip(L2).length > CAP ? `The strip holds ${CAP} and this would make ${onStrip(L2).length}` : '',
  reason: (ch, who, L2, L, p) => who === 'you' ? '' : !p.reason || !(p.signals || []).length ? 'It gives no reason or no signal a person can open' : '',
  undo: (ch, who, L2, L, p, log2) => { const back = apply(inverse(ch, L), 'you', log2.slice(), 'check'); return sig(live(back)) === sig(L) ? '' : 'Undoing it would not put the workspace back as it was'; }
};
// Checks a proposal {changes, reason, signals, rule} without changing anything. Returns {ok, gate, why, gates}.
function check(p, who){
  const L = live(), out = {ok: true, gates: {}};
  let pre = GATES.reach(p.changes || []);
  if (!pre && !(p.changes || []).length) pre = 'It changes nothing';
  if (pre){ out.ok = false; out.gate = 'reach'; out.why = pre; out.gates.reach = pre; return out; }
  const log2 = apply(p.changes, who, S.log.slice(), 'check'), L2 = live(log2);
  for (const g of Object.keys(GATES)){ const why = GATES[g](p.changes, who, L2, L, p, log2); out.gates[g] = why || 'pass'; if (why && out.ok){ out.ok = false; out.gate = g; out.why = why; } }
  return out;
}
// The one way in. rows: {changes: [{op, tool}], reason, signals: [names], rule}. who: 'rule', 'you', or a proposer's name.
function propose(p, who){
  who = who || 'outside';
  if (who !== 'you' && S.level === 'off') return {ok: false, gate: 'level', why: 'Adaptation is off'};
  const res = check(p, who), id = 'A' + (S.proposals.length + 1);
  const rec = {proposal: id, who, rule: p.rule || '', reason: p.reason || '', signals: (p.signals || []).slice(), changes: (p.changes || []).map(c => ({op: c.op, tool: c.tool})), gates: res.gates, status: res.ok ? 'applied' : 'refused', gate: res.gate || '', why: res.why || ''};
  S.proposals.push(rec);
  if (!res.ok){ paintBar(); return Object.assign({proposal: id}, res); }
  const before = live(), inv = inverse(p.changes, before);
  apply(p.changes, who, S.log, id); // the rows keep the rule that asked for them, so a copy can leave when its reason does
  S.ledger.push({id, who, rule: rec.rule, reason: rec.reason, signals: rec.signals, changes: rec.changes, inverse: inv, status: 'applied'});
  rec.changes.filter(c => c.op === 'add' || c.op === 'show').forEach(c => S.fresh[c.tool] = 1);
  persist(); foldSheet(); paint(); announce(rec); changed();
  return {ok: true, proposal: id, gates: res.gates};
}
function undo(id){
  const e = S.ledger.find(x => x.id === id); if (!e || e.status !== 'applied') return false;
  apply(e.inverse, 'you', S.log, 'undo ' + id);
  // an undone add is a "no" from you: the rule won't bring that copy back in this session
  e.changes.filter(c => c.op === 'add').forEach(c => { const s = at(c.tool, STRIP.place); if (!s || s.op !== 'put') row({op: 'take', ws: null, tool: c.tool, place: STRIP.place, origin: 'you', supersedes: s ? s.id : null, by: 'undo ' + id}); });
  if (e.ws){ S.ws = e.ws.from; tuckFor(); redraw(); }
  if (typeof e.back === 'function') try { e.back(); } catch (x) {}   // an entry may carry more to put back (a start from a source: the view and the field list)
  e.changes.filter(c => c.op === 'show').forEach(c => { const s = at(c.tool, SURF); if (!s || s.op !== 'put') row({op: 'take', ws: null, tool: c.tool, place: SURF, origin: 'you', supersedes: s ? s.id : null, by: 'undo ' + id}); });
  e.status = 'undone'; persist(); foldSheet(); paint(); changed(); live$(`Undone: ${e.reason || names(e.changes)}`); play('unsnap');
  return true;
}
function reset(){
  row({op: 'reset', origin: 'you'}); S.ws = 'classic'; S.revealed = {}; S.cardOff = {}; S.pending = null; resetTask();
  S.ledger.push({id: 'R' + S.ledger.length, who: 'you', reason: 'Reset to how Studio ships', changes: [], inverse: [], status: 'reset'});
  tuckFor(); persist(); foldSheet(); paint(); redraw(); changed(); live$('The workspace is back to how Studio ships'); play('clear');
}
function setWorkspace(ws, quiet){
  if (!WS[ws] || ws === S.ws) return false;
  // a workspace is rows too: every fold it holds has to pass the floor before it is used
  const bad = ROWS.placements.filter(p => p.workspace === ws && PLACES[p.place].kind === 'popout' && floorOf(p.tool) < 2);
  if (bad.length){ S.proposals.push({proposal: 'A' + (S.proposals.length + 1), who: 'workspace', rule: ws, reason: WS[ws].title, signals: [], changes: bad.map(b => ({op: 'fold', tool: b.tool})), gates: {floor: 'refused'}, status: 'refused', gate: 'floor', why: `${TOOLS[bad[0].tool].title} can't fold: the parity floor (${TOOLS[bad[0].tool].parity}) allows ${floorOf(bad[0].tool)} action`}); paintBar(); return false; }
  const was = S.ws; S.ws = ws;
  S.ledger.push({id: 'W' + S.ledger.length, who: 'you', reason: `Workspace: ${WS[ws].title}`, changes: [], inverse: [], status: 'applied', ws: {from: was, to: ws}});
  tuckFor(); persist(); foldSheet(); paint(); redraw(); changed(); if (!quiet){ live$(`${WS[ws].title}: ${WS[ws].about}`); play('morph'); }
  resting.soon();
  return true;
}

// ------------------------------------------------------------------ the fold sheet: homes that wait in the Tools bar
const sheet = document.createElement('style'); sheet.id = 'adfold'; document.head.appendChild(sheet);
function foldSheet(){
  const L = live(), groups = {};
  ROWS.tools.forEach(t => { if (t.fold) (groups[t.fold] = groups[t.fold] || []).push(t.tool); });
  sheet.textContent = Object.entries(groups).filter(([f, ts]) => ts.every(t => folded(t, L)) && !ts.some(t => S.revealed[t])).map(([f]) => f + '{display:none!important}').join('\n');
  body.dataset.adspace = S.ws;
}
function redraw(){ try { if (state.tab === 'build'){ window.DOCK && DOCK.fit && DOCK.fit(); renderBuild(); } } catch (e) {} }
// a workspace row may ask for the Data panel to be tucked while it is on (tuck = 1); leaving it puts the panel back
function tuckFor(){ try { const want = !!+(WS[S.ws].tuck || 0); if (!window.DOCK || !DOCK.tuck) return; const is = body.classList.contains('dtuck'); if (want && !is){ S.tucked = true; DOCK.tuck(true, true); } else if (!want && S.tucked){ S.tucked = false; if (is) DOCK.tuck(false, true); } } catch (e) {} }
function changed(){ try { document.dispatchEvent(new CustomEvent('adapt:change', {detail: {workspace: S.ws, tab: S.kdock || null, strip: onStrip().map(r => r.tool), panels: live().filter(r => r.place === SURF && r.op === 'put').map(r => r.tool.slice(6))}})); } catch (e) {} }

// ------------------------------------------------------------------ signals: what the task looks like, from the page
const INTENTS = (ROWS.intents || [{intent: 'ask_share', pattern: '\\b(share|present|presentation|send|email|slide|slides|deck|meeting|demo|briefing|handout)\\b'}]).map(r => { try { return {intent: r.intent, re: new RegExp(r.pattern, 'i')}; } catch (e) { return null; } }).filter(Boolean);
const taskUses = () => { const out = {}; Object.entries(S.taskUses).forEach(([t, u]) => { const su = S.uses[t]; if (su && su.bar) out[t] = Object.assign({}, u, {bar: Math.min(u.bar || 0, su.bar)}); }); return out; };
function signals(){
  const TD = typeof TIME_DIMS !== 'undefined' ? TIME_DIMS : ['year', 'month', 'paid_month'], F = typeof FB !== 'undefined' ? FB : {};
  const nm = id => (F[id] && (F[id].caption || F[id].name)) || id;
  const time = state.rows.filter(d => TD.includes(d)), cat = state.rows.filter(d => !TD.includes(d)), ratio = state.vals.filter(v => F[v] && F[v].datatype === 'ratio');
  const Q = window.__lastQ;
  const catVals = (cat.length && Q && Array.isArray(Q.rows) && Array.isArray(Q.dims))
    ? Math.max(0, ...cat.map(d => { const i = Q.dims.indexOf(d); return i < 0 ? 0 : new Set(Q.rows.map(r => r.kv && r.kv[i]).filter(v => v != null)).size; }))
    : 0;
  const foot = $('#foot'), held = foot && /Held chains at/.test(foot.textContent) ? 1 : 0;
  const used = Object.entries(S.uses), tUsed = Object.entries(taskUses()), n = k => used.reduce((a, [, u]) => a + (u[k] || 0), 0);
  const foldable = ROWS.placements.filter(p => p.workspace === 'focus').map(p => p.tool);
  const shareRes = INTENTS.filter(x => x.intent === 'ask_share').map(x => x.re);
  const share = S.taskAsks.filter(a => shareRes.some(re => re.test(a)));
  const rows = [
    {signal: 'time', value: time.length, from: time.length ? 'on by: ' + time.map(nm).join(', ') : 'no date on by'},
    {signal: 'category', value: cat.length, from: cat.length ? 'on by: ' + cat.map(nm).join(', ') : 'no category on by'},
    {signal: 'cat_values', value: catVals, from: catVals ? catVals + ' distinct values on ' + cat.map(nm).join(', ') : 'no plotted category values'},
    {signal: 'measures', value: state.vals.length, from: 'on Show: ' + (state.vals.map(nm).join(', ') || 'nothing')},
    {signal: 'ratio', value: ratio.length, from: ratio.length ? 'on Show: ' + ratio.map(nm).join(', ') : 'no ratio on Show'},
    {signal: 'held', value: held, from: held ? 'the receipt under the view lists held chains' : 'no held chains listed'},
    {signal: 'viz', value: state.viz, from: 'the chart type'},
    {signal: 'uses', value: n('home') + n('strip') + n('bar'), from: 'tools you have run in this session'},
    {signal: 'used_from_bar', value: Math.max(0, ...tUsed.map(([, u]) => u.bar || 0)), from: tUsed.filter(([, u]) => (u.bar || 0) >= 2).map(([t]) => TOOLS[t].title).join(', ') || 'nothing run twice from the Tools bar in this task'},
    {signal: 'untouched', value: foldable.filter(t => !S.uses[t]).length, from: 'tools the Focus workspace folds that you have not run'},
    {signal: 'ask_share', value: share.length, from: share.length ? 'you asked: “' + share[share.length - 1] + '”' : 'no ask about sharing'},
    {signal: 'workspace', value: S.ws, from: 'the workspace you are in'},
    {signal: 'tab', value: state.tab, from: 'the tab you are on'},
    {signal: 'source', value: S.source || '', from: S.source ? 'the source you started from' : 'no source chosen'},
    {signal: 'always', value: 1, from: 'always true'}
  ];
  try { if (state.tab === 'flows' && window.FLOWS){ const B = FLOWS.board || {}; rows.push({signal: 'node_edits', value: (FLOWS.hist || []).length, from: 'changes you made to the flow\'s nodes'}, {signal: 'flow_links', value: (B.links || []).length, from: 'link pieces on the flow'}, {signal: 'flow_movers', value: FLOWS.movers ? 1 : 0, from: FLOWS.movers ? 'only members who moved are drawn' : 'everyone is drawn'}); }
    if (state.tab === 'dash') rows.push({signal: 'tiles', value: (state.dash || []).length, from: 'tiles on the dashboard'}, {signal: 'slicers', value: (state.slicers || []).length, from: 'slicers on the dashboard'}); } catch (e) {}
  (S.sourceKinds || []).forEach(k => rows.push({signal: k, value: 1, from: 'a kind of key the source you started from carries'}));
  const K = KITS[WS[S.ws].kit]; if (K && K.hooks.signals){ let ks = {}; try { ks = K.hooks.signals() || {}; } catch (e) {} Object.entries(ks).forEach(([k, v]) => rows.push({signal: k, value: v, from: `the ${K.rows.kit} kit`})); (K.rows.panels || []).forEach(pn => rows.push({signal: pn.panel + '_open', value: shown(pn.panel) ? 1 : 0, from: `the ${pn.title} panel`})); }
  S.signals = rows; return Object.fromEntries(rows.map(r => [r.signal, r.value]));
}
// a rule's "when": name op value, joined by &. Ops: >= <= =
function holds(when, V){ return String(when || '').split('&').map(s => s.trim()).filter(Boolean).every(c => { const m = /^(\w+)\s*(>=|<=|=)\s*(.+)$/.exec(c); if (!m) return false; const a = V[m[1]], b = isNaN(+m[3]) ? m[3] : +m[3]; return m[2] === '=' ? String(a) === String(b) : m[2] === '>=' ? +a >= +b : +a <= +b; }); }
const cites = when => String(when || '').split('&').map(c => (/^\s*(\w+)/.exec(c) || [])[1]).filter(Boolean);
const KITS = {};
const kitOf = tool => KITS[TOOLS[tool].kit], inKit = t => (t.kit || '') === (WS[S.ws].kit || '');
const listed = t => t.kind !== 'panel' && inTab(t) && (state.tab !== 'build' ? !t.kit : inKit(t) || (!t.kit && !WS[S.ws].main));
const home = tool => { const t = TOOLS[tool]; if (!inTab(t)) return null; if (t.kit) return inKit(t) && kitOf(tool) ? kitOf(tool) : null; try { return document.querySelector(t.selector); } catch (e) { return null; } };
const names = ch => ch.map(c => TOOLS[c.tool] ? TOOLS[c.tool].title : c.tool).join(', ');

// ------------------------------------------------------------------ the rule engine: rows in, one proposal out
function think(){
  if (S.level === 'off' || !covered() || resting.busy()) return null;
  const V = signals(), L = live(), strip = onStrip(L), tu = taskUses();
  const byRule = {}; ROWS.rules.forEach(r => byRule[r.rule] = r);
  // 1. copies and proposed kit panels whose reason is gone leave (never yours)
  const gone = strip.filter(r => r.origin === 'proposed' && r.rule && byRule[r.rule] && byRule[r.rule].tools !== '@used' && (!inTab(byRule[r.rule]) || !inKit(byRule[r.rule]) || !holds(byRule[r.rule].when, V)));
  const deadStrip = strip.filter(r => r.origin === 'proposed' && !gone.includes(r) && (!home(r.tool) || (r.rule && byRule[r.rule] && byRule[r.rule].tools === '@used' && ((tu[r.tool] || {}).bar || 0) < 2)));
  const gonePanels = L.filter(r => { if (r.place !== SURF || r.op !== 'put' || r.origin !== 'proposed' || !r.rule) return false; const rr = byRule[r.rule]; return !!rr && (!holds(rr.when, V) || !inTab(rr) || !inKit(rr)); });
  const goneAll = gone.concat(deadStrip).map(g => ({op: 'remove', tool: g.tool, rule: g.rule})).concat(gonePanels.map(g => ({op: 'hide', tool: g.tool, rule: g.rule})));
  if (goneAll.length){
    const rule = ROWS.rules.find(r => r.op === 'remove');
    const sigs = [...new Set(goneAll.flatMap(g => g.rule && byRule[g.rule] ? cites(byRule[g.rule].when) : ['always']))];
    const res = propose({rule: rule.rule, reason: rule.reason, signals: sigs.length ? sigs : ['always'], changes: goneAll.slice(0, STEADY).map(g => ({op: g.op, tool: g.tool}))}, 'rule');
    if (res.ok){ resting.follow(); return res; }
  }
  // 2. copies the task calls for: only tools whose home is not showing, that exist for this chart, that you have not sent away
  const blocked = (t, pl) => { const r = at(t, pl, L); return !!r && (r.op === 'put' || r.origin === 'you'); };
  const want = [];
  ROWS.rules.filter(r => r.op === 'add' && ((inTab(r) && (state.tab !== 'build' || inKit(r))) || r.tools === '@used') && holds(r.when, V)).forEach(r => {
    const tools = r.tools === '@used' ? Object.entries(tu).filter(([, u]) => (u.bar || 0) >= 2).map(([t]) => t) : r.tools.split('|');
    tools.forEach(t => { if (TOOLS[t] && TOOLS[t].kind !== 'panel' && inTab(TOOLS[t]) && (folded(t, L) || far(t)) && home(t) && !blocked(t, STRIP.place) && !want.some(w => w.tool === t)) want.push({tool: t, rule: r, op: 'add'}); });
  });
  // a kit's rule may also bring one of its panels to the surface
  ROWS.rules.filter(r => r.op === 'show' && inTab(r) && inKit(r) && holds(r.when, V)).forEach(r => r.tools.split('|').forEach(t => { const id = 'panel:' + t; if (TOOLS[id] && !blocked(id, SURF) && !want.some(w => w.tool === id)) want.push({tool: id, rule: r, op: 'show'}); }));
  want.sort((a, b) => (+b.rule.weight || 0) - (+a.rule.weight || 0));
  let room = CAP - strip.length; const take = want.filter(w => w.op === 'show' || room-- > 0).slice(0, STEADY);
  if (!take.length && room <= 0 && S.level === 'suggest'){
    const topAdd = want.find(w => w.op === 'add');
    const prop = strip.filter(r => r.origin === 'proposed').map(r => ({r, w: r.rule && byRule[r.rule] ? (+byRule[r.rule].weight || 0) : 0})).sort((a, b) => a.w - b.w);
    if (topAdd && prop.length && (+topAdd.rule.weight || 0) > prop[0].w){
      const rule = ROWS.rules.find(r => r.op === 'remove');
      const res = propose({rule: rule.rule, reason: `Making room for ${TOOLS[topAdd.tool].title} (${topAdd.rule.reason})`, signals: cites(topAdd.rule.when), changes: [{op: 'remove', tool: prop[0].r.tool}]}, 'rule');
      if (res.ok){ resting.follow(); return res; }
    }
  }
  if (take.length){
    // one proposal per rule keeps each reason true to its copies
    const rule = take[0].rule, mine = take.filter(w => w.rule === rule);
    const p = {rule: rule.rule, reason: rule.reason, signals: cites(rule.when), changes: mine.map(w => ({op: w.op, tool: w.tool, rule: rule.rule}))};
    if (S.level === 'ask'){ if (!S.pending && !S.cardOff[rule.rule]) card(p, 'rule'); return null; }
    const res = propose(p, 'rule');
    if (take.length > mine.length || want.length > mine.length) resting.follow();
    return res;
  }
  // 3. a change to homes is only ever offered on a card
  const cr = ROWS.rules.find(r => r.op === 'card' && inTab(r) && inKit(r) && holds(r.when, V));
  if (cr && !S.pending && !S.cardOff[cr.rule]) card({rule: cr.rule, reason: cr.reason, signals: cites(cr.when), workspace: 'focus'}, 'rule');
  return null;
}
// rest points: nothing is proposed under a moving hand, an open menu, typing, or the AI's own build
const resting = {
  h: 0, down: false, wait: +q.get('adaptrest') || 900, chain: 45,   // ?adaptrest=ms: how long a rest is (recorders and checks set it)
  busy: () => resting.down || (typeof AG !== 'undefined' && AG.running) || !!document.querySelector('#ctxmenu:not([hidden]), #cmdk.on, .dragging') || /^(INPUT|TEXTAREA)$/.test((document.activeElement || {}).tagName || '') && document.activeElement.type !== 'checkbox' && document.activeElement.id !== 'adq',
  soon: () => { clearTimeout(resting.h); resting.h = setTimeout(() => { if (resting.busy()) resting.soon(); else { const r = think(); if (!r && covered() && state.tab !== 'build') paintStrip(); } }, resting.wait); },
  follow: () => { if (resting.wait >= 1e5) return; clearTimeout(resting.h); resting.h = setTimeout(() => { if (resting.busy()) resting.soon(); else { const r = think(); if (!r && covered() && state.tab !== 'build') paintStrip(); } }, Math.min(resting.wait, resting.chain)); }
};
document.addEventListener('pointerdown', () => { resting.down = true; }, true);
document.addEventListener('pointerup', () => { resting.down = false; resting.soon(); }, true);
document.addEventListener('keyup', () => resting.soon(), true);

// ------------------------------------------------------------------ uses: which tools you run, and from where
function used(tool, from){ const u = S.uses[tool] = S.uses[tool] || {}; u[from] = (u[from] || 0) + 1; const tu = S.taskUses[tool] = S.taskUses[tool] || {}; tu[from] = (tu[from] || 0) + 1; S.tried[tool] = 1; persist(); }
const hit = e => { if (e.type === 'click' && e.target.closest && e.target.closest('#clear')) resetTask(); if (S.from) return; if (!e.isTrusted) return; const t = ROWS.tools.find(t => { try { return !t.kit && e.target.closest && e.target.closest(t.selector); } catch (x) { return false; } }); if (t && (e.type === 'change') === (t.kind === 'select')) used(t.tool, 'home'); };
document.addEventListener('click', hit, true); document.addEventListener('change', hit, true);
function run(tool, from, value){
  const t = TOOLS[tool], h = home(tool); if (!h){ say(`${t.title} is not offered for this view`); play('refuse'); return false; }
  S.from = from; used(tool, from);
  try {
    if (t.kit){ const f = h.hooks.run && h.hooks.run[tool]; f && f(value); }
    else if (t.kind === 'select'){ h.value = value; h.dispatchEvent(new Event('change', {bubbles: true})); }
    else if (t.kind === 'reveal'){ S.revealed[tool] = !S.revealed[tool]; foldSheet(); const d = h.closest('details'); if (d) d.open = !!S.revealed[tool]; if (S.revealed[tool]) h.scrollIntoView({block: 'nearest'}); }
    else if (t.kind === 'seg'){ const b = $$(t.selector)[value | 0]; b && b.click(); }
    else h.click();
  } finally { S.from = null; }
  play(t.kind === 'toggle' ? 'toggle' : 'tap'); paint(); resting.soon();
  return true;
}

// ------------------------------------------------------------------ drawing: copies, the strip, the Tools bar, the card
const isOn = h => !!h && (h.classList.contains('on') || h.getAttribute('aria-pressed') === 'true' || (h.tagName === 'SUMMARY' && h.parentElement.open));
function copy(tool, from){
  const t = TOOLS[tool], h = home(tool), lab = `<span class="adi" aria-hidden="true">${esc(t.icon)}</span><span class="adt">${esc(t.title)}</span>`;
  if (t.kit){
    const st = () => { try { return h && h.hooks.state && h.hooks.state[tool] ? h.hooks.state[tool]() : undefined; } catch (e) { return undefined; } };
    if (t.kind === 'view') return `<span class="adtool adview" data-adview="${tool}" title="${esc(t.about)}" aria-label="${esc(t.title)}"></span>`;
    if (t.kind === 'select'){ let o = []; try { o = h && h.hooks.options && h.hooks.options[tool] ? h.hooks.options[tool]() : []; } catch (e) {} const cur = st(); return `<label class="adtool" data-adtool="${tool}" data-adfrom="${from}" title="${esc(t.about)}">${lab}<select aria-label="${esc(t.title)}"${h ? '' : ' disabled'}>${o.map(([v, l]) => `<option value="${esc(v)}"${String(v) === String(cur) ? ' selected' : ''}>${esc(l)}</option>`).join('')}</select></label>`; }
    return `<button type="button" class="adtool" data-adtool="${tool}" data-adfrom="${from}"${t.kind === 'toggle' ? ` aria-pressed="${!!st()}"` : ''}${h ? '' : ' aria-disabled="true"'} title="${esc(t.about)}" aria-label="${esc(t.title)}">${lab}</button>`;
  }
  if (t.kind === 'select'){
    const opts = h ? [...h.options].map(o => `<option value="${esc(o.value)}"${o.selected ? ' selected' : ''}>${esc(o.textContent)}</option>`).join('') : '<option>not offered for this view</option>';
    return `<label class="adtool" data-adtool="${tool}" data-adfrom="${from}" title="${esc(t.about)}">${lab}<select aria-label="${esc(t.title)}"${h ? '' : ' disabled'}>${opts}</select></label>`;
  }
  if (t.kind === 'seg'){ const bs = $$(t.selector); return `<span class="adseg" role="group" aria-label="${esc(t.title)}">${bs.map((b, i) => `<button type="button" class="adtool${isOn(b) ? ' on' : ''}" data-adtool="${tool}" data-adfrom="${from}" data-adv="${i}" aria-pressed="${isOn(b)}" title="${esc(b.title || t.about)}">${esc(b.textContent.trim())}</button>`).join('')}</span>`; }
  const tog = t.kind === 'toggle' || t.kind === 'reveal';
  return `<button type="button" class="adtool" data-adtool="${tool}" data-adfrom="${from}"${tog ? ` aria-pressed="${t.kind === 'reveal' ? !!S.revealed[tool] : isOn(h)}"` : ''}${h ? '' : ' aria-disabled="true"'} title="${esc(h ? t.about : t.title + ' is not offered for this view')}" aria-label="${esc(t.title)}">${lab}</button>`;
}
// a tab that redraws itself whole takes the strip's host with it: put it back when that happens
const watched = new WeakSet(); function watch(el){ if (watched.has(el)) return; watched.add(el); new MutationObserver(() => { if (covered() && state.tab !== 'build' && !strip.isConnected && onStrip().length) paintStrip(); }).observe(el, {childList: true}); }
const strip = document.createElement('span'); strip.id = 'adstrip'; strip.setAttribute('role', 'toolbar'); strip.setAttribute('aria-label', STRIP.title + ': tools suggested for what you are doing');
function paintStrip(){
  const rows = onStrip(), why = t => { const e = [...S.ledger].reverse().find(l => l.status === 'applied' && l.changes.some(c => c.tool === t && c.op === 'add')); return e ? e.reason : 'You keep it here'; };
  strip.dataset.adpres = S.pres.toolbuttons; strip.classList.toggle('adempty', !rows.length);
  strip.innerHTML = rows.length ? `<span class="adlab" title="${esc(STRIP.about)}">✦ ${esc(STRIP.title)}</span>` + rows.map(r => `<span class="adcopy${r.origin === 'you' ? ' adpin' : ''}${S.fresh[r.tool] ? (calm() ? ' steady' : ' arrive') : ''}" data-adcopy="${r.tool}" title="${esc(why(r.tool))}">${copy(r.tool, 'strip')}<button type="button" class="adx" data-addismiss="${r.tool}" aria-label="Take ${esc(TOOLS[r.tool].title)} off the strip" title="Not useful here: take it off (it stays in the Tools bar)">×</button></span>`).join('') + `<button type="button" class="admore" data-adwhy title="Why these are here, and how to undo">why?</button>` : '';
  const vctl = WS[S.ws].main || state.tab !== 'build' ? null : $('#vizbox .vctl'), host = $('#adhost');
  if (rows.length && state.tab !== 'build'){ let h = host; if (!h){ h = document.createElement('div'); h.id = 'adhost'; h.className = 'adhost'; } const th = $(TABS[state.tab].host); if (th){ if (h.parentElement !== th) th.prepend(h); h.appendChild(strip); watch(th); } }
  else if (rows.length && vctl){ if (strip.parentElement !== vctl) vctl.prepend(strip); host && host.remove(); }
  else if (rows.length){ let h = host; if (!h){ h = document.createElement('div'); h.id = 'adhost'; h.className = 'adhost'; const vb = $('#vizbox'); vb && vb.parentElement.insertBefore(h, vb); } const sh = $('#admain .adshellstrip'); (WS[S.ws].main && sh ? sh : h).appendChild(strip); }
  else { strip.remove(); host && host.remove(); }
  after('strip');
  const fresh = Object.keys(S.fresh); if (fresh.length){ S.fresh = {}; setTimeout(() => $$('#adstrip .adcopy').forEach(c => c.classList.remove('arrive', 'steady')), calm() ? 2000 : 900); if (!calm()) fresh.forEach(flow); }
}
// the line that shows where a copy came from: the Tools tab (or bar) to the copy, once
function flow(tool){
  const a = (body.classList.contains('adopen') || body.classList.contains('addock') ? $('#adbar') : $('#adtab')), b = $(`#adstrip [data-adcopy="${tool}"]`); if (!a || !b) return;
  const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect(); if (!ra.width || !rb.width) return;
  let svg = $('#adline'); if (!svg){ svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); svg.id = 'adline'; svg.setAttribute('aria-hidden', 'true'); body.appendChild(svg); }
  const x1 = ra.left, y1 = ra.top + Math.min(ra.height / 2, 200), x2 = rb.left + rb.width / 2, y2 = rb.bottom;
  const p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); p.setAttribute('d', `M${x1} ${y1}C${x1 - 120} ${y1},${x2} ${y2 + 120},${x2} ${y2}`); svg.appendChild(p);
  setTimeout(() => { p.remove(); if (!svg.childNodes.length) svg.remove(); }, 1000);
}
const tab = document.createElement('button'); tab.id = 'adtab'; tab.type = 'button'; tab.setAttribute('aria-controls', 'adbar'); tab.setAttribute('aria-expanded', 'false'); tab.title = 'Tools: every Build tool and what it is for (Ctrl+.)';
tab.innerHTML = '<span aria-hidden="true">🧰</span><span class="adl">Tools</span><span class="adn" id="adn"></span>';
const bar = document.createElement('aside'); bar.id = 'adbar'; bar.setAttribute('aria-label', 'Tools');
const liveEl = document.createElement('div'); liveEl.id = 'adlive'; liveEl.setAttribute('aria-live', 'polite'); liveEl.setAttribute('role', 'status');
const cardEl = document.createElement('div'); cardEl.id = 'adcard'; cardEl.hidden = true; cardEl.setAttribute('role', 'group'); cardEl.setAttribute('aria-label', 'A suggested change to the workspace');
body.append(tab, bar, cardEl, liveEl);
function live$(t){ liveEl.textContent = ''; setTimeout(() => { liveEl.textContent = t; }, 30); S.said = t; }
function announce(rec){ const adds = rec.changes.filter(c => c.op === 'add'), rem = rec.changes.filter(c => c.op === 'remove'), sh = rec.changes.filter(c => c.op === 'show'), hd = rec.changes.filter(c => c.op === 'hide'); if (rec.who === 'you') return; const t = (sh.length ? `Opened ${names(sh)}. ` : '') + (hd.length ? `Closed ${names(hd)}. ` : '') + (adds.length ? `${STRIP.title}: added ${names(adds)}. ` : '') + (rem.length ? `Took ${names(rem)} off the strip. ` : '') + rec.reason + '.'; live$(t); if (adds.length || sh.length) play('snap', strip); else play('unsnap', strip); }
// canvas.js draws on top of the strip and the bar each time they are painted
const AFTER = []; function after(what){ AFTER.forEach(f => { try { f(what); } catch (e) {} }); }
function tablet(rows, cols){ return rows.length ? `<table><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr>${rows.map(r => `<tr>${cols.map(c => `<td>${esc(typeof r[c] === 'object' && r[c] ? JSON.stringify(r[c]) : r[c] == null ? '' : r[c])}</td>`).join('')}</tr>`).join('')}</table>` : '<p class="adabout">No rows yet.</p>'; }
function paintBar(){
  const L = live(), fold = ROWS.tools.filter(t => folded(t.tool, L)).length, changes = S.ledger.filter(l => l.status === 'applied').length;
  $('#adn').textContent = fold ? String(fold) : ''; tab.setAttribute('aria-label', `Tools. ${fold} tools wait here. ${changes} changes to the workspace`);
  tab.setAttribute('aria-expanded', String(S.open || S.dock));
  if (!(S.open || S.dock)) return;
  const qv = ((($('#adq') || {}).value) || '').trim().toLowerCase(), act = document.activeElement && document.activeElement.id === 'adq', sc = ($('#adbody') || {}).scrollTop || 0;
  const match = t => !qv || (t.title + ' ' + t.about + ' ' + t.group).toLowerCase().includes(qv);
  const groups = {}; ROWS.tools.filter(listed).filter(match).forEach(t => (groups[t.group] = groups[t.group] || []).push(t));
  const side = t => { const s = at(t.tool, STRIP.place, L), on = s && s.op === 'put', f = folded(t.tool, L); return `<span class="adside">${on && s.origin !== 'you' ? `<button type="button" class="adib" data-adpin="${t.tool}" title="Keep it on the strip" aria-label="Keep ${esc(t.title)} on the strip">📌</button>` : ''}${on ? `<button type="button" class="adib" data-addismiss="${t.tool}" title="Take it off the strip" aria-label="Take ${esc(t.title)} off the strip">×</button>` : f || far(t.tool) ? `<button type="button" class="adib" data-adadd="${t.tool}" title="Put a copy on the strip" aria-label="Put ${esc(t.title)} on the strip">＋</button>` : ''}${f && t.fold ? `<button type="button" class="adib" data-adhome="${t.tool}" title="Put it back at its home in the ${esc(PLACES[t.home].title)}" aria-label="Put ${esc(t.title)} back at its home">⌂</button>` : ''}</span>`; };
  const where = t => t.kit ? ` · from the ${t.kit} kit` : folded(t.tool, L) ? '' : far(t.tool) ? ` · far down the page, in the ${PLACES[t.home].title.toLowerCase()}` : ` · in the ${PLACES[t.home].title.toLowerCase()}`;
  const rowOf = t => `<div class="adrow${S.tried[t.tool] ? '' : ' adnew'}${home(t.tool) ? '' : ' adoff'}" data-adrow="${t.tool}">${copy(t.tool, 'bar')}${side(t)}<span class="adabout">${esc(t.about)}${where(t)}${home(t.tool) ? '' : ' · not offered for this view'}</span></div>`;
  const stripRows = onStrip(L), led = [...S.ledger].reverse();
  bar.dataset.pres = S.pres.toolsbar; bar.dataset.adpres = 'both';
  bar.innerHTML = `<div class="adh"><b id="adtitle">Tools${state.tab !== 'build' ? ' <span>' + esc(TABS[state.tab].title) + '</span>' : ''}</b>
      <button type="button" class="adib" data-adpres="toolbuttons" title="How tool buttons look: words, icons or both" aria-label="Change how tool buttons look">Aa</button>
      <button type="button" class="adib" data-addock aria-pressed="${S.dock}" title="Keep the Tools bar open beside the page" aria-label="Keep the Tools bar open">📌</button>
      <button type="button" class="adib" data-adclose title="Close (Esc)" aria-label="Close the Tools bar">✕</button></div>
    <input type="search" id="adq" placeholder="Search ${ROWS.tools.filter(listed).length} tools and what they are for…" aria-label="Search tools" value="${esc(($('#adq') || {}).value || '')}">
    <div class="adws" role="group" aria-label="Workspace">${ROWS.workspaces.map(w => `<button type="button" data-adws="${w.workspace}" aria-pressed="${S.ws === w.workspace}" title="${esc(w.about)}">${esc(w.title)}</button>`).join('')}</div>
    <div id="adbody">
      ${stripRows.length && !qv ? `<h5>✦ ${esc(STRIP.title)} <span>${stripRows.length} of ${CAP}</span></h5><div>${stripRows.map(r => { const e = led.find(l => l.status === 'applied' && l.changes.some(c => c.tool === r.tool && c.op === 'add')); return `<div class="adrow" data-adrow="${r.tool}"><span><b>${esc(TOOLS[r.tool].title)}</b></span>${side(TOOLS[r.tool])}<span class="adwhy">${esc(r.origin === 'you' ? 'You keep it here' : e ? e.reason : '')}</span></div>`; }).join('')}</div>` : ''}
      ${Object.entries(groups).map(([g, ts]) => `<h5>${esc(g)} <span>${ts.length}</span></h5><div class="adgroup">${ts.map(rowOf).join('')}</div>`).join('') || '<p class="adabout">No tool matches. Try a word for what you want to do.</p>'}
      ${(() => { const K = KITS[WS[S.ws].kit]; return K && !qv ? `<h5>Panels <span>${(K.rows.panels || []).length}</span></h5><div class="adgroup">${(K.rows.panels || []).map(pn => `<div class="adrow"><button type="button" class="adtool" data-adkpanel="${esc(pn.panel)}" aria-pressed="${shown(pn.panel, L)}">${esc(pn.title)}</button><span></span><span class="adabout">${esc(pn.about || '')}</span></div>`).join('')}</div>` : ''; })()}
      ${PANELS.length && !qv ? `<h5>Panels <span>${PANELS.length}</span></h5><div class="adgroup">${PANELS.map(p => `<div class="adrow"><button type="button" class="adtool" data-adpanel="${esc(p.panel)}" aria-pressed="${!!p.open}">${esc(p.title)}</button><span></span><span class="adabout">${esc(p.about || '')}</span></div>`).join('')}</div>` : ''}
      <details id="adledger"${S.ledOpen ? ' open' : ''}><summary>Changes to the workspace (${changes})</summary>
        ${led.map(l => `<div class="adled ${l.status}"><span><b>${esc(l.changes.length ? (l.changes[0].op === 'remove' ? 'Took off ' : l.changes[0].op === 'add' ? 'Added ' : l.changes[0].op === 'show' ? 'Opened ' : l.changes[0].op === 'hide' ? 'Closed ' : '') + names(l.changes) : l.reason)}</b></span>${l.status === 'applied' ? `<button type="button" class="adib" data-adundo="${l.id}">Undo</button>` : '<span></span>'}<span class="adwhy">${esc(l.changes.length ? l.reason : '')}${l.signals && l.signals.length ? ' · signals: ' + esc(l.signals.map(s => { const r = S.signals.find(x => x.signal === s); return r ? `${s} = ${r.value} (${r.from})` : s; }).join('; ')) : ''}${l.rule ? ' · rule ' + esc(l.rule) : ''}</span></div>`).join('') || '<p class="adabout">Nothing has changed. The workspace is as Studio ships.</p>'}
        ${S.proposals.filter(p => p.status === 'refused').slice(-5).reverse().map(p => `<div class="adled refused"><span><b>Refused: ${esc(names(p.changes) || p.reason)}</b></span><span></span><span class="adwhy">${esc(p.gate)} gate: ${esc(p.why)} · from ${esc(p.who)}</span></div>`).join('')}
        <button type="button" class="adib" data-adreset style="margin-top:8px">Reset to how Studio ships</button></details>
      <details id="adrows"${S.rowsOpen ? ' open' : ''}><summary>The rows behind this</summary>
        <h5>signals</h5>${tablet(S.signals, ['signal', 'value', 'from'])}
        <h5>placements (live)</h5>${tablet(L.filter(r => r.origin !== 'default'), ['id', 'op', 'tool', 'place', 'origin', 'supersedes', 'by'])}
        <h5>proposals</h5>${tablet(S.proposals.slice(-8), ['proposal', 'who', 'rule', 'changes', 'status', 'gate'])}
        <h5>rules</h5>${tablet(ROWS.rules, ['rule', 'when', 'op', 'tools'])}</details>
    </div>
    <div class="adfoot"><label>Adapt <select id="adlevel" aria-label="How much the workspace adapts"><option value="off"${S.level === 'off' ? ' selected' : ''}>Off</option><option value="suggest"${S.level === 'suggest' ? ' selected' : ''}>Suggest on the strip</option><option value="ask"${S.level === 'ask' ? ' selected' : ''}>Ask first</option></select></label></div>`;
  after('bar');
  $('#adbody').scrollTop = sc; if (act){ const i = $('#adq'); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }
}
function card(p, who){
  S.pending = {p, who};
  cardEl.innerHTML = `<b>${p.workspace ? `Try the ${esc(WS[p.workspace].title)} workspace?` : `Add ${esc(names(p.changes))} for this task?`}</b><span>${esc(p.reason)}.</span><div class="adbtns"><button type="button" class="go" data-adyes>${p.workspace ? 'Try it' : 'Add'}</button><button type="button" data-adno>Not now</button></div>`;
  cardEl.hidden = false; live$(cardEl.textContent.replace(/\s+/g, ' ')); play('open');
}
function answer(yes){
  const pd = S.pending; if (!pd) return; S.pending = null; cardEl.hidden = true;
  if (!yes){ S.cardOff[pd.p.rule] = 1; S.proposals.push({proposal: 'A' + (S.proposals.length + 1), who: pd.who, rule: pd.p.rule, reason: pd.p.reason, signals: pd.p.signals, changes: pd.p.changes || [], gates: {}, status: 'declined', gate: '', why: 'You said not now'}); paintBar(); return; }
  if (pd.p.workspace) setWorkspace(pd.p.workspace); else { propose(pd.p, pd.who); }
}
function open(on, focus){
  S.open = on; body.classList.toggle('adopen', on && !S.dock); body.classList.toggle('addock', S.dock);
  document.documentElement.style.setProperty('--adtop', (($('header') || {}).offsetHeight || 76) + 'px');
  paintBar(); if (on){ play('open'); if (focus !== false){ const i = $('#adq'); i && i.focus(); } } else { play('close'); if (focus !== false && !S.dock) tab.focus(); }
}
function views(){ $$('[data-adview]').forEach(el => { const k = kitOf(el.dataset.adview), f = k && k.hooks.view && k.hooks.view[el.dataset.adview]; if (f && !el.firstChild) try { f(el, TOOLS[el.dataset.adview]); } catch (e) {} }); }
function paint(){ body.classList.toggle('on-build', state.tab === 'build'); body.classList.toggle('on-adapt', covered()); if (!covered()) return; if (state.tab === 'build') surface(); paintStrip(); paintBar(); views(); }

// ------------------------------------------------------------------ panels a kit brings (ADAPT.addPanel): rows + a mount
const PANELS = [];
function addPanel(r, mount){ if (!r || !r.panel || typeof mount !== 'function') return false; if (PANELS.some(p => p.panel === r.panel)) return false; PANELS.push(Object.assign({area: 'dock', order: PANELS.length + 1}, r, {mount, open: false})); PANELS.sort((a, b) => (+a.order || 0) - (+b.order || 0)); paintBar(); return true; }
function showPanel(name, on){
  const p = PANELS.find(x => x.panel === name); if (!p) return false; p.open = on == null ? !p.open : !!on;
  let d = $('#addock'); if (!d){ d = document.createElement('div'); d.id = 'addock'; const vb = $('#buildpane'); vb && vb.appendChild(d); }
  const openP = PANELS.filter(x => x.open); if (p.open) S.panel = name; else if (S.panel === name) S.panel = (openP[0] || {}).panel;
  d.innerHTML = openP.length ? `<div class="adtabs" role="tablist">${openP.map(x => `<button type="button" role="tab" data-adshow="${esc(x.panel)}" aria-selected="${x.panel === S.panel}">${esc(x.title)}</button>`).join('')}</div><div class="adpanel" role="tabpanel"></div>` : '';
  const cur = PANELS.find(x => x.panel === S.panel && x.open); if (cur){ const el = d.querySelector('.adpanel'); if (!cur.el){ cur.el = document.createElement('div'); cur.mount(cur.el, cur); } el.appendChild(cur.el); }
  paintBar(); return true;
}

// ------------------------------------------------------------------ kits: a module's rows turn Build into its own workspace
// ADAPT.kit(rows, hooks). rows: {kit, workspaces, panels, tools, placements, rules}; hooks: {mount, run, state, options,
// view, signals}. Everything a kit shows is a row here: its panels (the Loft's panels.csv shape), its tools (run by a
// hook, drawn as a button, a select or a small visualization), where they sit, and the rules that bring them forward.
function kit(rows, hooks){
  if (!rows || !rows.kit || KITS[rows.kit]) return false;
  hooks = hooks || {}; KITS[rows.kit] = {rows, hooks};
  (rows.workspaces || []).forEach(w => { if (!WS[w.workspace]){ const r = Object.assign({}, w, {kit: rows.kit}); ROWS.workspaces.push(r); WS[r.workspace] = r; } });
  (rows.tools || []).forEach(t => { if (!TOOLS[t.tool]){ const r = Object.assign({icon: '◆', kind: 'action', group: rows.kit, about: '', home: BAR.place}, t, {kit: rows.kit, selector: '', fold: '', parity: ''}); ROWS.tools.push(r); TOOLS[r.tool] = r; } });
  if (!PLACES[SURF]){ const pl = {place: SURF, title: 'Surface', area: 'main', order: 9, kind: 'surface', about: 'Where a kit\'s panels stand in place of the BI view'}; ROWS.places.push(pl); PLACES[SURF] = pl; }
  (rows.panels || []).forEach((pn, i) => { const id = 'panel:' + pn.panel; if (TOOLS[id]) return; const r = {tool: id, title: pn.title, icon: '▣', kind: 'panel', home: SURF, selector: '', fold: '', parity: '', group: rows.kit, about: pn.about || '', kit: rows.kit}; TOOLS[id] = r; ROWS.tools.push(r); if (+pn.shown) S.log.unshift({id: 'K' + rows.kit + 'p' + (i + 1), op: 'put', ws: null, tool: id, place: SURF, origin: 'default'}); });
  (rows.rules || []).forEach(r => ROWS.rules.push(Object.assign({op: 'add', place: STRIP.place, weight: 1}, r, {kit: rows.kit})));
  (rows.placements || []).forEach((p, i) => { if (TOOLS[p.tool] && PLACES[p.place]){ ROWS.placements.push(p); S.log.unshift({id: 'K' + rows.kit + (i + 1), op: 'put', ws: p.workspace, tool: p.tool, place: p.place, order: +p.order || 0, origin: 'default'}); } });
  paint(); return true;
}
// The surface: a workspace whose row names a main panel shows the kit's panels in place of the BI view. Left panels
// stand in a column, the main one beside them, dock panels as tabs below: the Loft's three areas.
function surface(){
  const w = WS[S.ws], K = w && KITS[w.kit], on = !!(K && w.main); body.classList.toggle('adkit', on);
  let m = $('#admain');
  if (!on){ if (m) m.remove(); S.surf = null; return; }
  const L = live(), P = (K.rows.panels || []).filter(pn => shown(pn.panel, L)).sort((a, b) => (+a.order || 0) - (+b.order || 0)), of = a => P.filter(pn => (pn.area || 'dock') === a);
  const key = S.ws + '|' + P.map(pn => pn.panel).join(',');
  if (S.surf === key && m) return;
  if (!m){ m = document.createElement('div'); m.id = 'admain'; $('#buildpane').prepend(m); }
  S.surf = key; K.els = K.els || {};
  // each panel is drawn once and then only moved, so what it holds is kept while the surface changes round it
  const el = pn => { let s = K.els[pn.panel]; if (!s){ s = K.els[pn.panel] = document.createElement('section'); s.className = 'adkp'; s.dataset.adkp = pn.panel; s.setAttribute('aria-label', pn.title); s.innerHTML = `<h6>${esc(pn.title)}</h6><div class="adkb"></div>`; const f = K.hooks.mount && K.hooks.mount[pn.panel]; if (f) try { f(s.querySelector('.adkb'), pn); } catch (e) { s.querySelector('.adkb').textContent = 'This panel could not be drawn: ' + e.message; } } s.classList.toggle('arrive', !!S.fresh['panel:' + pn.panel] && !calm()); delete S.fresh['panel:' + pn.panel]; return s; };
  const main = P.find(pn => pn.panel === w.main) || of('main')[0], left = of('left'), docks = of('dock'); const fr = docks.filter(d => S.fresh['panel:' + d.panel]).pop(); S.kdock = fr ? fr.panel : docks.some(d => d.panel === S.kdock) ? S.kdock : (docks[docks.length - 1] || {}).panel;   // a panel that just arrived comes to the front
  const keepStrip = strip.parentElement && strip.parentElement.closest('#admain') ? strip : null; if (keepStrip) strip.remove();
  m.innerHTML = `<div class="adshellstrip"></div>${P.length ? '' : `<p class="adempty-surface">${esc(w.title)}: nothing is open yet. Its panels are rows, and they arrive as the work calls for them.</p>`}<div class="adshell${left.length ? ' hasleft' : ''}">${left.length ? '<div class="adleft"></div>' : ''}</div>${docks.length ? `<div class="adkdock"><div class="adtabs" role="tablist">${docks.map(pn => `<button type="button" role="tab" data-adkdock="${esc(pn.panel)}" aria-selected="${pn.panel === S.kdock}" title="${esc(pn.about || '')}">${esc(pn.title)}</button>`).join('')}</div></div>` : ''}`;
  if (keepStrip) m.querySelector('.adshellstrip').appendChild(strip);
  left.forEach(pn => m.querySelector('.adleft').appendChild(el(pn)));
  if (main){ const s = el(main); s.classList.add('admainp'); m.querySelector('.adshell').appendChild(s); }
  docks.forEach(pn => { const s = el(pn); s.hidden = pn.panel !== S.kdock; m.querySelector('.adkdock').appendChild(s); });
  onShown(K);
}
// hooks.shown[panel](el, row): called each time a panel comes into view with real size (first show, or its dock tab)
function onShown(K){ if (!K || !K.hooks.shown || !K.els) return; Object.entries(K.els).forEach(([id, s]) => { const f = K.hooks.shown[id]; if (f && s.isConnected && !s.hidden) try { f(s.querySelector('.adkb'), (K.rows.panels || []).find(pn => pn.panel === id)); } catch (e) {} }); }
const place = id => { for (const k of Object.values(KITS)) if (k.els && k.els[id]) return k.els[id].querySelector('.adkb'); return id === 'strip' ? strip : null; };

// ------------------------------------------------------------------ events
document.addEventListener('click', e => {
  if (S.from) return;   // the press a copy passes on to its home is not a press on the page
  const T = s => e.target.closest && e.target.closest(s); let b;
  if (T('#adtab')) return open(true);
  if ((b = T('[data-adtool]')) && b.tagName !== 'LABEL' && !T('select')){ if (b.getAttribute('aria-disabled') === 'true'){ say(b.title); play('refuse'); return; } return void run(b.dataset.adtool, b.dataset.adfrom, b.dataset.adv); }
  if ((b = T('[data-addismiss]'))){ propose({changes: [{op: 'dismiss', tool: b.dataset.addismiss}]}, 'you'); live$(`${TOOLS[b.dataset.addismiss].title} is off the strip and stays in the Tools bar`); play('unsnap'); return; }
  if ((b = T('[data-adpin]'))){ propose({changes: [{op: 'pin', tool: b.dataset.adpin}]}, 'you'); live$(`${TOOLS[b.dataset.adpin].title} stays on the strip`); return; }
  if ((b = T('[data-adadd]'))){ const r = propose({changes: [{op: 'pin', tool: b.dataset.adadd}]}, 'you'); if (!r.ok) say(r.why); return; }
  if ((b = T('[data-adhome]'))){ propose({changes: [{op: 'unfold', tool: b.dataset.adhome}]}, 'you'); redraw(); live$(`${TOOLS[b.dataset.adhome].title} is back at its home`); return; }
  if ((b = T('[data-adundo]'))) return void undo(b.dataset.adundo);
  if (T('[data-adreset]')) return reset();
  if ((b = T('[data-adws]'))) return void setWorkspace(b.dataset.adws);
  if ((b = T('#adbar .adh button[data-adpres]'))){ const fam = b.dataset.adpres, list = ROWS.presentations.filter(p => p.family === fam).map(p => p.presentation); S.pres[fam] = list[(list.indexOf(S.pres[fam]) + 1) % list.length]; persist(); paint(); live$(`${fam === 'toolsbar' ? 'Tools bar' : 'Tool buttons'}: ${ROWS.presentations.find(p => p.family === fam && p.presentation === S.pres[fam]).title}`); play('toggle'); return; }
  if (T('[data-addock]')){ S.dock = !S.dock; persist(); open(S.dock || S.open, false); redraw(); return; }
  if (T('[data-adclose]')){ S.dock = false; persist(); open(false); redraw(); return; }
  if (T('[data-adwhy]')){ S.ledOpen = true; open(true, false); const d = $('#adledger'); d && d.scrollIntoView({block: 'nearest'}); const s = d && d.querySelector('summary'); s && s.focus(); return; }
  if (T('[data-adyes]')) return answer(true);
  if (T('[data-adno]')) return answer(false);
  if ((b = T('[data-adpanel]'))) return void showPanel(b.dataset.adpanel);
  if ((b = T('[data-adkpanel]'))){ const id = 'panel:' + b.dataset.adkpanel; propose({changes: [{op: shown(b.dataset.adkpanel) ? 'hide' : 'show', tool: id}]}, 'you'); return; }
  if ((b = T('[data-adkdock]'))){ S.kdock = b.dataset.adkdock; $$('#admain .adkdock [data-adkp]').forEach(x => { x.hidden = x.dataset.adkp !== S.kdock; }); $$('#admain [data-adkdock]').forEach(x => x.setAttribute('aria-selected', String(x.dataset.adkdock === S.kdock))); play('tab'); onShown(KITS[WS[S.ws].kit]); changed(); resting.soon(); return; }
  if ((b = T('[data-adshow]'))){ S.panel = b.dataset.adshow; return void showPanel(S.panel, true); }
  if (S.open && !S.dock && !T('#adbar') && !T('#adcard') && !T('#adpeek')) open(false, false);
});
document.addEventListener('change', e => {
  const l = e.target.closest && e.target.closest('label[data-adtool]'); if (l) return void run(l.dataset.adtool, l.dataset.adfrom, e.target.value);
  if (e.target.id === 'adlevel'){ S.level = e.target.value; persist(); live$(`Adapt: ${e.target.selectedOptions[0].textContent}`); if (S.level !== 'off') resting.soon(); }
});
document.addEventListener('toggle', e => { if (e.target.id === 'adledger') S.ledOpen = e.target.open; if (e.target.id === 'adrows') S.rowsOpen = e.target.open; }, true);
document.addEventListener('input', e => { if (e.target.id === 'adq') paintBar(); });
document.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key === '.' && covered()){ e.preventDefault(); open(!(S.open || S.dock) || S.dock, true); return; }
  if (e.key === 'Escape' && S.open && !S.dock && !$('#cmdk.on') && !document.querySelector('#ctxmenu:not([hidden])')){ e.preventDefault(); open(false); return; }
  if (e.key === 'Escape' && S.pending && cardEl.contains(document.activeElement)){ e.preventDefault(); answer(false); return; }
  if ((e.key === 'Delete' || e.key === 'Backspace') && e.target.closest && e.target.closest('#adstrip .adcopy') && e.target.tagName !== 'SELECT'){ const c = e.target.closest('.adcopy'), isC = x => x && x.dataset && x.dataset.adcopy, nx = isC(c.nextElementSibling) ? c.nextElementSibling : isC(c.previousElementSibling) ? c.previousElementSibling : null; e.preventDefault(); propose({changes: [{op: 'dismiss', tool: c.dataset.adcopy}]}, 'you'); live$(`${TOOLS[c.dataset.adcopy].title} is off the strip and stays in the Tools bar`); const f = nx && nx.dataset && nx.dataset.adcopy && $(`#adstrip [data-adcopy="${nx.dataset.adcopy}"] select, #adstrip [data-adcopy="${nx.dataset.adcopy}"] button.adtool`); (f || tab).focus(); }
});

// ------------------------------------------------------------------ hooks into the page
document.addEventListener('adapt:source', () => { resetTask(); resting.soon(); });
const baseBuild = renderBuild; renderBuild = function(){ const r = baseBuild.apply(this, arguments); try { const empty = !state.rows.length && !state.vals.length; if (empty && S.hadView) resetTask(); if (!empty) S.hadView = true; paint(); resting.soon(); } catch (e) {} return r; };
const baseAll = renderAll; renderAll = function(){ const r = baseAll.apply(this, arguments); try { body.classList.toggle('on-build', state.tab === 'build'); body.classList.toggle('on-adapt', covered()); if (state.tab !== 'build'){ cardEl.hidden = true; if (covered()){ paint(); resting.soon(); } } else if (S.pending) cardEl.hidden = false; } catch (e) {} return r; };
if (typeof runAgent === 'function'){ const baseAgent = runAgent; runAgent = function(ask, replay){ if (ask && !replay){ S.asks.push(String(ask)); S.taskAsks.push(String(ask)); resting.soon(); } return baseAgent.apply(this, arguments); }; }

// for recorders and checks: put asks and uses in as if they had happened, so a take is the same every time
function seed(o){ (o && o.asks || []).forEach(a => { S.asks.push(String(a)); S.taskAsks.push(String(a)); }); Object.entries(o && o.uses || {}).forEach(([t, u]) => { if (TOOLS[t]){ S.uses[t] = Object.assign(S.uses[t] || {}, u); S.taskUses[t] = Object.assign(S.taskUses[t] || {}, u); S.tried[t] = 1; } }); resting.soon(); return signals(); }
function setPres(fam, v){ const r = ROWS.presentations.find(p => p.family === fam && p.presentation === v); if (!r) return false; S.pres[fam] = v; persist(); paint(); live$(`${fam === 'toolsbar' ? 'Tools bar' : 'Tool buttons'}: ${r.title}`); return true; }
window.ADAPT = {TABS, listed, far, after: f => { AFTER.push(f); }, pres: setPres, at, home, copy, names, say: live$, paint, kit, place, shown, seed, resetTask, workspace: ws => ws ? setWorkspace(ws) : S.ws, rest: () => resting.soon(), S, ROWS, TOOLS, live, depth, floorOf, folded, check, propose, undo, reset, think, signals, setWorkspace, open, run, addPanel, showPanel, resting,
  onStrip: () => onStrip().map(r => r.tool), sig: () => sig(live()), level: v => { if (v){ S.level = v; persist(); } return S.level; }};
foldSheet(); body.classList.toggle('addock', S.dock); if (S.dock) S.open = true;
try { paint(); if (S.ws !== 'classic') redraw(); resting.soon(); } catch (e) {}
})();
