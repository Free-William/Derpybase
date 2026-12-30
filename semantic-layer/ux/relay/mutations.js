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
  ['every question is typed into the link, however long', "if (site.prefill_url && text.length <= +site.prefill_max)", "if (site.prefill_url)"],
  ['the offer shows on any site', "return R.where.some(w => w.offer === 'yes' && (loc.hostname || '') === w.host);", "return true;"],
  ['the close button builds the rules plan', "if (e && e.stopped) return {aborted: true};", ""],
  ['a person carrying it gets a model\'s clock', "if (byId(c.provider).api === 'relay' && window.RELAY) limit = RELAY.limit('studio-ask');", ""],
  ['the relay answer skips the gates', "const ms = Math.round(performance.now() - t0), {plan, held} = check(parse(reply));", "const ms = Math.round(performance.now() - t0), {plan, held} = (o => ({plan: Object.assign({refusals: [], moved: []}, o), held: []}))(parse(reply));"],
  ['the log does not name the site', "if (s) c = Object.assign({}, c, {model: s.name});", "void s;"],
  ['the card covers the middle of the board', ".relay-card{top:72px;right:14px;", ".relay-card{top:72px;left:14px;"],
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
