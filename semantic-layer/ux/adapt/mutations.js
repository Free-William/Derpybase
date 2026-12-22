// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one adapt rule at a time in a copy of the built page and runs test_adapt.js on it. Every mutation must be
// caught (a FAIL line and a non-zero exit, see mut_verdict.js); one that survives means the checks don't guard that
// rule. Each anchor must occur exactly once in studio.html.
// Run: node adapt/mutations.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawn} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['the floor gate lets anything fold', "const bad = ch.find(c => depth(c.tool, L2) > floorOf(c.tool));", "const bad = null;"],
  ['a workspace is not checked against the floor', "PLACES[p.place].kind === 'popout' && floorOf(p.tool) < 2);", "PLACES[p.place].kind === 'popout' && false);"],
  ['a rule may move a home', "ch.some(c => c.op === 'fold' || c.op === 'unfold') ? 'It moves a home", "false ? 'It moves a home"],
  ['any number of changes at once', "ch.length > STEADY ? `${ch.length} changes at once", "false ? `${ch.length} changes at once"],
  ['a proposal needs no reason', "!p.reason || !(p.signals || []).length ? 'It gives no reason", "false ? 'It gives no reason"],
  ['the strip has no limit', "onStrip(L2).length > CAP ? `The strip holds", "false ? `The strip holds"],
  ['a copy you keep can be taken away', "(c.op === 'remove' && s && s.origin === 'you') ||", "false ||"],
  ['a copy you sent away comes back', "(c.op === 'add' && dismissed(c.tool, L)) ||", "false ||"],
  ['a refused proposal is applied anyway', "  if (!res.ok){ paintBar(); return Object.assign({proposal: id}, res); }", ""],
  ['undo does nothing', "  apply(e.inverse, 'you', S.log, 'undo ' + id);", ""],
  ['copies are made for tools already in view', "inTab(TOOLS[t]) && (folded(t, L) || far(t)) && home(t) &&", "inTab(TOOLS[t]) && home(t) &&"],
  ['a copy stays when its reason is gone', "(!inTab(byRule[r.rule]) || !inKit(byRule[r.rule]) || !holds(byRule[r.rule].when, V)));", "false);"],
  ['proposals arrive under a moving hand', "busy: () => resting.down ||", "busy: () => false ||"],
  ['off still adapts', "if (who !== 'you' && S.level === 'off') return {ok: false, gate: 'level', why: 'Adaptation is off'};", ""],
  ['ask first does not ask', "if (S.level === 'ask'){ if (!S.pending && !S.cardOff[rule.rule]) card(p, 'rule'); return null; }", ""],
  ['a copy does not reach its home', "    else h.click();\n  } finally", "    else void 0;\n  } finally"],
  ['folded homes still show', ".map(([f]) => f + '{display:none!important}')", ".map(([f]) => f + '{}')"],
  ['nothing is announced', "function live$(t){ liveEl.textContent = ''; setTimeout(() => { liveEl.textContent = t; }, 30); S.said = t; }", "function live$(t){ }"],
  ['reduced motion still pulses', "S.fresh[r.tool] ? (calm() ? ' steady' : ' arrive') : ''", "S.fresh[r.tool] ? ' arrive' : ''"],
  ['Esc leaves the bar open', "if (e.key === 'Escape' && S.open && !S.dock &&", "if (e.key === 'never' && S.open && !S.dock &&"],
  ['your placements are forgotten on reload', "you: S.log.filter(r => r.origin === 'you')}));", "you: []}));"],
  ['a kit panel is drawn again each time the surface changes', "let s = K.els[pn.panel]; if (!s){", "let s = null; if (!s){"],
  ['a kit\'s copies follow you to other workspaces', "&& (state.tab !== 'build' || (TOOLS[r.tool].kit || '') === (WS[S.ws].kit || '')));", ");"],
  ['a panel you closed is opened again', "|| (c.op === 'show' && dismissed(c.tool, L, SURF)); });", "; });"],
  ['a stale kit panel stays open when its signal drops', "const rr = byRule[r.rule]; return !!rr && (!holds(rr.when, V) || !inTab(rr) || !inKit(rr)); });", "const rr = byRule[r.rule]; return false; });"],
  ['post-gone adaptation stalls without chaining', "changes: goneAll.slice(0, STEADY).map(g => ({op: g.op, tool: g.tool}))}, 'rule');\n    if (res.ok){ resting.follow(); return res; }", "changes: goneAll.slice(0, STEADY).map(g => ({op: g.op, tool: g.tool}))}, 'rule');\n    if (res.ok){ return res; }"],
  ['Clear does not reset task-epoch uses and asks', "function resetTask(){ S.taskUses = {}; S.taskAsks = []; S.epoch++; }", "function resetTask(){ S.epoch++; }"],
  ['a strip copy stays when its home control disappears', "(!home(r.tool) || (r.rule && byRule[r.rule] && byRule[r.rule].tools === '@used' && ((tu[r.tool] || {}).bar || 0) < 2))", "((r.rule && byRule[r.rule] && byRule[r.rule].tools === '@used' && ((tu[r.tool] || {}).bar || 0) < 2))"],
  ['higher-weight rule cannot evict lower-weight proposed copy when strip is full', "if (topAdd && prop.length && (+topAdd.rule.weight || 0) > prop[0].w){", "if (false && topAdd && prop.length && (+topAdd.rule.weight || 0) > prop[0].w){"],
  ['a proposed copy retired by R-GONE can never return on A-B-A task switch', "const blocked = (t, pl) => { const r = at(t, pl, L); return !!r && (r.op === 'put' || r.origin === 'you'); };", "const blocked = (t, pl) => !!at(t, pl, L);"],
];
const {why, tally} = require('../mut_verdict.js');
const T = tally(), broken = [];
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'adaptmut-'));
const run = f => new Promise(res => { const c = spawn(process.execPath, [path.join(__dirname, 'test_adapt.js'), f], {env: Object.assign({}, process.env, {ADAPT_FAILFAST: '1'})});
  let stdout = '', stderr = '', done = false; c.stdout.on('data', d => stdout += d); c.stderr.on('data', d => stderr += d);
  const t = setTimeout(() => { if (!done){ done = true; c.kill('SIGKILL'); res({status: null, stdout, stderr, error: {code: 'ETIMEDOUT'}}); } }, 300000);
  c.on('close', code => { if (!done){ done = true; clearTimeout(t); res({status: code, stdout, stderr}); } }); });
const jobs = [];
M.forEach(([name, a, b], i) => {
  const hits = src.split(a).length - 1;
  if (hits !== 1) { broken.push(name); console.log(`MISSING or repeated anchor (${hits} hits) for mutation:`, name); return; }
  const f = path.join(dir, `studio-${i}.html`); fs.writeFileSync(f, src.replace(a, () => b)); jobs.push([name, f]);
});
(async () => {
  let k = 0; const res = new Array(jobs.length);
  await Promise.all([0, 1, 2, 3].map(async () => { while (k < jobs.length){ const j = k++; res[j] = await run(jobs[j][1]); } }));
  jobs.forEach(([name], j) => { const r = res[j], v = T.add(name, r); console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, '·', why(r)); });
  fs.rmSync(dir, {recursive: true, force: true});
  console.log(T.line('adapt mutations', M.length));
  process.exit(T.ok(M.length) && !broken.length ? 0 : 1);
})();
