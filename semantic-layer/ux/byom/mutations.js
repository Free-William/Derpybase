// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one bring-your-own-AI rule at a time in a copy of the built page and runs test_byom.js on it. Every mutation
// must be caught (a FAIL line and a non-zero exit, see mut_verdict.js). Each anchor must occur exactly once.
// Run: node byom/mutations.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawn} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['the reach gate lets an invented field through', "if (!f) hold('reach', `${name}: “${id}”`);", "if (!f) ok.push(id);"],
  ['the role gate lets a field sit on any shelf', "else if (!r.allowed.split('|').includes(f.role)) hold('role'", "else if (false) hold('role'"],
  ['the built gate lets an unbuilt measure through', "else if (f.role === 'measure' && !okMeasure(f)) hold('built'", "else if (false) hold('built'"],
  ['the choice gate takes any chart', "if (r.allowed.split('|').includes(w)){ out[r.key] = w;", "if (true){ out[r.key] = w;"],
  ['the size gate takes any number of fields', "if (lim && (ids.length < lim[0] || ids.length > lim[1])) hold", "if (false) hold"],
  ['the reason gate takes a tile with no why', "if (r.required === 'yes') hold(r.type === 'fields' ? 'size' : 'reason'", "if (false) hold(r.type === 'fields' ? 'size' : 'reason'"],
  ['the pairs gate ignores the dictionary', "hold('pairs', `", "void ('pairs', `"],
  ['a held tile is built anyway', "if (held.length === before) plan.tiles.push(", "plan.tiles.push("],
  ['unbuilt measures are offered to the model', "(f.role !== 'measure' || okMeasure(f)) && (!window.PICKER", "(true) && (!window.PICKER"],
  ['the whole layer is sent, not the project set', " && (!window.PICKER || PICKER.shows(f.id)));", ");"],
  ['the key is always remembered', "(c.remember ? localStorage : sessionStorage).setItem(KS, c.key)", "localStorage.setItem(KS, c.key)"],
  ['the Anthropic browser header is missing', "'anthropic-dangerous-direct-browser-access': 'true'", "'x-none': 'true'"],
  ['no small-model fallback before the rules', "for (const f of PROV.filter(x => x.kind === 'builtin'", "for (const f of [].filter(x => x.kind === 'builtin'"],
  ['Esc does not stop a slow model', "if (ctl){ ctl.abort('user'); fx('close'); }", "if (false){ }"],
  ['a replay calls the model', "if (replay || ctl ||", "if (ctl ||"],
  ['the rules planner is not put back', "finally { window.agentPlan = rules; }", "finally { }"],
  ['misplaced fields are held, not moved', "if (home){ lists[k] = lists[k].filter", "if (false){ lists[k] = lists[k].filter"],
  ['an uninstalled model name gives up at once', "const pick = closest(c.model, await installed(c, ac.signal));", "const pick = null;"],
  ['embedding models are offered as chat models', "const chatty = id => !NOT_CHAT.some(", "const chatty = id => true || !NOT_CHAT.some("],
  ['the fallback inherits the spent clock', "timer = setTimeout(() => ac.abort('time'), limit);", "timer = setTimeout(() => (ac.abort('time'), ctl.abort('time')), limit);"],
  ['Esc does not reach a fallback attempt', "if (ctl.signal.aborted) user(); else ctl.signal.addEventListener('abort', user);", "void 0;"],
  ['a refusal is dropped', "plan.refusals = obj.refusals.slice(", "plan.refusals = [].slice("],
  ['prose around the JSON breaks the read', "const s = String(text).replace(/```(?:json)?/gi, ''), a = s.indexOf('{'), b = s.lastIndexOf('}');", "try { return JSON.parse(String(text)); } catch (e) { return null; } const s = '', a = -1, b = -1;"],
  ['reduced motion still animates', "@media (prefers-reduced-motion: reduce){.byom-pop,#askbtn.byom-busy{animation:none}", "@media (max-width: 1px){.byom-pop,#askbtn.byom-busy{animation:none}"],
  ['the log still says the rules planned it', "${replay ? '' : esc(plan.planner ||", "${replay ? '' : esc(null ||"],
  ['shelf aliases from contract.csv are ignored', "for (const al of (r.aliases || '').split('|').filter(Boolean))", "for (const al of [])"],
  ['empty silent plan is accepted instead of falling back', "if (obj.tiles.length === 0 && !plan.refusals.length){ hold('shape', 'An empty plan with no refusals'); return {plan: null, held}; }", ""],
  ['empty local model skips /models lookup', "if (!c.model && (p.kind === 'local' || p.kind === 'builtin')){", "if (false && !c.model && (p.kind === 'local' || p.kind === 'builtin')){"],
  ['prose braces break JSON plan recovery', "if (direct) return direct;", "return direct;"],
  ['plain chart synonyms are held, not read', "al = CHOICE_ALIAS.find(x => x.key === r.key && x.said === said)", "al = null"],
  ['a title may promise what the tile does not show', "const m = new RegExp(c.pattern, 'i').exec(out.title || ''); if (!m) continue;", "continue;"],
  ['a title that contradicts its settings passes', "else if (String(out[c.key]) !== String(typed)) hold('claims'", "else if (false) hold('claims'"],
  ['a downloading in-tab model holds up the ask', "if (!wait) throw new Error(`it's still downloading", "if (false) throw new Error(`it's still downloading"],
  ['no WebGPU check before fetching the in-tab model', "if (!GPU.has()) throw new Error(", "if (false) throw new Error("],
  ['the in-tab model thinks out loud', "extra_body: {enable_thinking: false}", "extra_body: {}"],
  // audit3 (2026-12-26): thinking off and a cap on every call, a cut-off said as one, thinking never read as the plan
  ['llama.cpp and the Space are not told to stop thinking', "chat_template_kwargs: b => { b.chat_template_kwargs = {enable_thinking: false}; }", "chat_template_kwargs: b => {}"],
  ['Ollama is not told to stop thinking', "reasoning_effort: b => { b.reasoning_effort = 'none'; }", "reasoning_effort: b => {}"],
  ['no output cap is sent', "body[p.cap_param || 'max_tokens'] = cap;", ""],
  ['an o-series model is sent a temperature', "if (!(p.no_temperature && new RegExp(p.no_temperature, 'i').test(c.model || ''))) body.temperature = 0;", "body.temperature = 0;"],
  ['a cut-off with nothing to show reads as no text', "if (meta.cut && !stripThink(t || '').trim()) throw", "if (false) throw"],
  ['a cut-off plan reads as unreadable', "why: meta.cut ? `", "why: false ? `"],
  ['thinking is read as the plan', "function parse(text){\n  text = stripThink(text);", "function parse(text){\n"],
  ['an unclosed think block is read as the answer', "const open = s.search(/<think>/i); if (open >= 0) s = s.slice(0, open);", ""],
  ['Esc does not stop the model in the tab', "signal.addEventListener('abort', halt, {once: true});", "void 0;"],
  ['a title claim skips the size limit', "if (row.type === 'number' && lim && !(typed >= lim[0] && typed <= lim[1])){ hold('size'", "if (false){ hold('size'"],
  ['no adapter check before fetching the in-tab model', "if (!ok) throw new Error(\"This browser has WebGPU but gave no graphics adapter", "if (false) throw new Error(\"This browser has WebGPU but gave no graphics adapter"],
  ['the browser kind claims something is sent', "${p.kind === 'browser' ? `<p class=\"sent\"><b>Nothing leaves the page:</b>", "${false ? `<p class=\"sent\"><b>Nothing leaves the page:</b>"],
];
const {why, tally} = require('../mut_verdict.js');
const T = tally(), broken = [];
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'byommut-'));
const run = f => new Promise(res => { const c = spawn(process.execPath, [path.join(__dirname, 'test_byom.js'), f]);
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
  console.log(T.line('byom mutations', M.length));
  process.exit(T.ok(M.length) && !broken.length ? 0 : 1);
})();
