// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one workbook-save rule at a time in a copy of the built page and runs test_save.js on it. Every mutation must
// be caught (a FAIL line and a non-zero exit, see mut_verdict.js). Each anchor must occur exactly once in studio.html.
// Run: node dock/save_mutations.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawn} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  // [name, find, replace]
  ['the store swallows write errors again', "return !readBack || localStorage.getItem(k) === v; } catch (e) { return false; }", "return !readBack || localStorage.getItem(k) === v; } catch (e) { return true; }"],
  ['a write is trusted without reading it back', "return !readBack || localStorage.getItem(k) === v;", "return true;"],
  ['a failed save plays the pin', '"cue": "refuse", "live": "assertive"', '"cue": "pin", "live": "assertive"'],
  ['a failed save forgets the last confirmed time', '"retry": "1", "keep_confirmed": "1"', '"retry": "1", "keep_confirmed": "0"'],
  ['a failed save offers no Retry', '"live": "assertive", "retry": "1"', '"live": "assertive", "retry": "0"'],
  ['the saved time reads in UTC', "time: two(d.getHours()) + ':' + two(d.getMinutes())", "time: two(d.getUTCHours()) + ':' + two(d.getUTCMinutes())"],
  ['yesterday reads as today', "dayKey(d) === dayKey(y) ? 'when_yesterday'", "false ? 'when_yesterday'"],
  ['a damaged time is shown anyway', "if (isNaN(d.getTime())) return '';", ''],
  ['a renamed sheet is not named as unsaved', "d !== JSON.stringify({name: s.name, spec: s.spec})", "d !== JSON.stringify({name: d && JSON.parse(d).name, spec: s.spec})"],
  ['the status line is rebuilt on every repaint', "  paintStatus();\n}\nstrip.addEventListener", "  const ns = status.cloneNode(true); status.replaceWith(ns); paintStatus();\n}\nstrip.addEventListener"],
  ['Retry leaves focus on a hidden button', "if (back){ const t2 = tabs.querySelector('.dsheet.on'); t2 && t2.focus({preventScroll: true}); }", ''],
  ['Ctrl+S rebuilds the tabs and drops focus', "  const back = document.activeElement === retry && ok;", "  tabs.innerHTML = tabs.innerHTML; const back = document.activeElement === retry && ok;"],
];
const {why, tally} = require('../mut_verdict.js');
const T = tally(), broken = [];
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'savemut-'));
const run = (f) => new Promise(res => { const c = spawn(process.execPath, [path.join(__dirname, 'test_save.js'), f]);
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
  await Promise.all([0, 1, 2].map(async () => { while (k < jobs.length){ const j = k++; res[j] = await run(jobs[j][1]); } }));
  jobs.forEach(([name], j) => { const r = res[j], v = T.add(name, r); console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, '·', why(r)); });
  fs.rmSync(dir, {recursive: true, force: true});
  console.log(T.line('save mutations', M.length));
  process.exit(T.ok(M.length) && !broken.length ? 0 : 1);
})();
