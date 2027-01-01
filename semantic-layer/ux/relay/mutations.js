// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one relay rule at a time in a copy of the built page and runs relay/test_relay.js on it. Every mutation
// must be caught (a FAIL line and a non-zero exit, see mut_verdict.js). Each anchor must occur exactly once.
// Run: node relay/mutations.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawn} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['a paste that is not a plan builds anyway', "if (v && v.ok) return finish(String(text));", "return finish(String(text));"],
  ['a paste into the page\'s own boxes is taken', "if (!mine && t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;", ""],
  ['the question is not copied', "copying = copy(cur.text);", "copying = Promise.resolve(false);"],
  ['the AI is not opened', "if (url) window.open(url, '_blank', 'noopener');\n  const copied", "void url;\n  const copied"],
  ['every question is typed into the link, however long', "if (raw.length <= max && enc.length <= max) return prefill.replace('{q}', () => enc);", "return prefill.replace('{q}', () => enc);"],
  ['the offer shows on any site', "return R.where.some(w => w.offer === 'yes' && host === String(w.host || '').toLowerCase());", "return true;"],
  ['the close button builds the rules plan', "if (e && e.stopped) return {aborted: true};", ""],
  ['a person carrying it gets a model\'s clock', "if (byId(c.provider).api === 'relay' && window.RELAY) limit = RELAY.limit('studio-ask');", ""],
  ['the relay answer skips the gates', "const ms = Math.round(performance.now() - t0), {plan, held} = check(parse(reply));", "const ms = Math.round(performance.now() - t0), {plan, held} = (o => ({plan: Object.assign({refusals: [], moved: []}, o), held: []}))(parse(reply));"],
  ['the log does not name the site', "if (s) c = Object.assign({}, c, {model: s.name});", "void s;"],
  ['the card covers the middle of the board', ".relay-card{top:72px;right:14px;", ".relay-card{top:72px;left:14px;"],
  ['pasting the outgoing prompt back builds the example tile', "if (isSelfPaste(raw, cur.text)) return showBad(MSG('self_paste', cur.site, \"That's the question you copied for your AI, not its answer.\"));", ""],
  ['non-https site URL is accepted by linkFor', "const safeHttps = u => /^https:\\/\\/[^\\s]+$/i.test(String(u || '').trim()) ? String(u).trim() : '';", "const safeHttps = u => String(u || '').trim();"],
  ['inherited Object.prototype key bypasses reach gate', "return Object.prototype.hasOwnProperty.call(m, id) ? m[id] : undefined;", "return m[id];"],
  ['literal <think> inside JSON strings is stripped', "const noThink = stripThinkOutsideStrings(full);", "const noThink = full.replace(/<think\\b[^>]*>[\\s\\S]*?<\\/think>/gi, '');"],
  ['discarded <think> draft is accepted when no final plan follows', "  return tryBody(noThink);\n}", "  return tryBody(noThink) || (noThink !== full ? tryBody(full) : null);\n}"],
  ['nested <think> block leaks outer draft', "if (!mo[0].endsWith('/>')) thinkDepth++;", "if (false) thinkDepth++;"],
  ['unclosed <think> block leaks truncated draft', "if (!mo[0].endsWith('/>')) thinkDepth = 1;", "if (src.slice(THINK_OPEN.lastIndex).toLowerCase().includes('</think')) thinkDepth = 1;"],
  ['inline code </think> inside thought leaks draft', "const ic = findInlineCodeEnd(src, i, lineEnd, failedTicks);", "const ic = {end: -1, runEnd: i + 1};"],
  ['JSON string <think> inside thought swallows final plan', "if (thinkJsonDepth > 0 && (ch === '\"' || ch === '\\u201c')){", "if (false && (ch === '\"' || ch === '\\u201c')){"],
  ['orphan closing </think> outside strings leaks draft', "if (THINK_CLOSE.exec(src)) return '';", "if (false && THINK_CLOSE.exec(src)) return '';"],
  ['empty plan without refusals closes relay early', "if (o.tiles.length > 0 || hasRef) return {ok: true};", "return {ok: true};"],
  ['smart quotes fail to parse', "if (/[\\u201c\\u201d]/.test(raw)){", "if (false){"],
  ['second ask leaks ghost relay dialog', "if (cur) finish(null, 'replaced by a new question');", "if (cur) cur.reject(Object.assign(new Error('replaced by a new question'), {stopped: true}));"],
  ['baton clipboard-denied leaves paste box hidden', "if (box && box.classList.contains('relay-hidden')){", "if (false){"],
];
const {why, tally} = require('../mut_verdict.js');
const T = tally(), broken = [];
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'relaymut-'));
const run = f => new Promise(res => { const c = spawn(process.execPath, [path.join(__dirname, 'test_relay.js'), f]);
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
  console.log(T.line('relay mutations', M.length));
  process.exit(T.ok(M.length) && !broken.length ? 0 : 1);
})();
