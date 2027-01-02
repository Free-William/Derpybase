// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one canvas rule at a time in a copy of the built page and runs test_canvas.js on it. Every mutation must be
// caught (a FAIL line and a non-zero exit). Each anchor must occur exactly once in studio.html.
// Run: node adapt/mutations_canvas.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const ONLY = process.env.ONLY ? process.env.ONLY.split('|') : null;
const M = [
  ['a refused move is made anyway', "if (!v.ok){ tell(v.text); sound('refuse'); A.say(`Not moved. ${v.text}`); return v; }", ""],
  ['a move skips the gates', "const res = A.check({changes: ch, reason: 'You moved it on the map', signals: []}, 'you'), n = A.onStrip().length;", "const res = {ok: true}, n = A.onStrip().length;"],
  ['tools that share a fold move alone', "const mates = t => t.fold ? ROWS.tools.filter(x => x.fold === t.fold) : [t];", "const mates = t => [t];"],
  ['a tool with no fold can be sent to the bar', "if (to === 'bar' && !f && !t.fold) return", "if (false) return"],
  ['the ghost is the change', "(f.adds || []).forEach(t => { if (strip && strip.isConnected &&", "(f.adds || []).forEach(t => { A.propose({changes: [{op: 'pin', tool: t}]}, 'you'); if (strip && strip.isConnected &&"],
  ['no ghost on buttons', "if (!b || drag) return; const f = foresee(b); if (!f) return;", "return;"],
  ['a drag is also a press', "if (dragged){ dragged = false; return; }", ""],
  ['cards never lock', "if (!lock) lockT = setTimeout(() => { if (PK && !PK.locked){ PK.locked = true; drawPeek(); } }, 700);", ""],
  ['Esc closes every card at once', "if (e.key === 'Escape' && PK){ e.preventDefault(); e.stopPropagation(); closePeek(false); return; }", "if (e.key === 'Escape' && PK){ e.preventDefault(); e.stopPropagation(); closePeek(true); return; }"],
  ['chips ignore peeks.csv', "kids = parent => PEEKS.filter(p => (p.parent || '') === (parent || ''));", "kids = parent => PEEKS;"],
  ['gates fire with reduced motion', "<ol class=\"adgates${still() ? '' : ' adfire'}\">", "<ol class=\"adgates adfire\">"],
  ['X-ray takes presses', "xEl.setAttribute('aria-hidden', 'true'); body.appendChild(xEl);", "xEl.style.pointerEvents = 'auto'; xEl.setAttribute('aria-hidden', 'true'); body.appendChild(xEl);"],
  ['X-ray is silent', "if (announce) A.say(X.on ?", "if (false) A.say(X.on ?"],
  ['bare Alt triggers X-ray', "const matchXrayKey = e => !e.repeat && e.altKey === XKEY.alt && e.ctrlKey === XKEY.ctrl && e.shiftKey === XKEY.shift && e.metaKey === XKEY.meta && ((e.key || '').toLowerCase() === XKEY.key || (XKEY.code && e.code === XKEY.code));", "const matchXrayKey = e => !e.repeat && e.key === 'Alt';"],
  ['X-ray shortcut ignores xray.csv', "const row = ROWS.xray.find(b => b.on === 'key');", "const row = {text: 'Ctrl+Shift+Z'};"],
  ['X-ray shortcut hijacks text inputs', "if (body.classList.contains('on-adapt') && !typingIn(e.target) && matchXrayKey(e))", "if (body.classList.contains('on-adapt') && matchXrayKey(e))"],
  ['X-ray shortcut does not prevent default', "if (body.classList.contains('on-adapt') && !typingIn(e.target) && matchXrayKey(e)){ e.preventDefault(); xray(!X.on, true); sound('toggle'); return; }", "if (body.classList.contains('on-adapt') && !typingIn(e.target) && matchXrayKey(e)){ xray(!X.on, true); sound('toggle'); return; }"],
  ['the wheel zooms the wrong way', "zoom(e.deltaY < 0 ? 1 : -1);", "zoom(e.deltaY < 0 ? -1 : 1);"],
  ['marks do not show use', "style=\"--adu:${Math.min(6, n)}\"", "style=\"--adu:0\""],
  ['undoing a fold forgets the home you set', "return h && h.origin === 'you' ? [back, {op: 'restore', tool: c.tool, place: TOOLS[c.tool].home,", "return false ? [back, {op: 'restore', tool: c.tool, place: TOOLS[c.tool].home,"]
];
// Judged by ../mut_verdict.js: a FAIL line and a non-zero exit is a catch; a crash or a timeout is not. The
// unmutated page runs first and must pass, or nothing is judged (audit 3, Antigravity P1-15c).
const {verdict, why, baseline} = require('../mut_verdict.js');
const runOn = f => spawnSync(process.execPath, [path.join(__dirname, 'test_canvas.js'), f], {encoding: 'utf8', env: process.env, timeout: 240000});
{
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'adc-')), f = path.join(dir, 'studio.html'); fs.writeFileSync(f, src);
  const no = baseline(runOn(f)); fs.rmSync(dir, {recursive: true, force: true});
  if (no){ console.log('BASELINE', no); process.exit(2); }
}
let bad = 0;
for (const [name, a, b] of M){
  if (ONLY && !ONLY.includes(name)) continue;
  const k = src.split(a).length - 1; if (k !== 1){ console.log(`ANCHOR ${k}x: ${name}`); bad++; continue; }
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'adc-')), f = path.join(dir, 'studio.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = runOn(f), v = verdict(r);
  console.log(v === 'caught' ? 'caught  ' : v === 'survived' ? 'SURVIVED' : v.toUpperCase().padEnd(8), name, v === 'caught' ? '' : why(r));
  if (v !== 'caught') bad++;
  fs.rmSync(dir, {recursive: true, force: true});
}
const ran = M.filter(m => !ONLY || ONLY.includes(m[0])).length;
console.log(`${ran - bad} of ${ran} mutations caught`);
process.exit(bad ? 1 : 0);
