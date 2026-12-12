// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Breaks one feel rule at a time in a copy of the built page and runs test_feel.js on it. Every mutation must be
// caught (the test must fail). A crash or a timeout is not a catch: only failed checks count.
// Run: node mutations.js [path/to/studio.html]
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['sound is on by default', "sound: store.get('derpy-sound') === 'on'", "sound: store.get('derpy-sound') !== 'off'"],
  ['sound plays while muted', "if (!FEEL.sound) return false;\n  const c = cueOf(", "const c = cueOf("],
  ['the wave pulses a tile the filter can’t reach', "const refused = filterChanged && !P.src && !!(why.dim ? (P.notOn || []).some(x => x.dim === why.dim) : P.cfNot);", "const refused = false;"],
  ['the source tile is counted as hit', "const changed = !refused && !P.src && before[i].body !== after[i].body;", "const changed = !refused && before[i].body !== after[i].body;"],
  ['a refusal makes no sound', "if (filterChanged) FEEL.play('bonk', {delay: land / 1000, el: w.el}); return; }", "return; }"],
  ['less motion still draws wave lines', "const end = filterChanged && o && FEEL.on('wave_lines', w.el) ? edgePoint(w.r, o.x, o.y) : null;", "const end = filterChanged && o ? edgePoint(w.r, o.x, o.y) : null;"],
  ['less motion still streams', "if (!FEEL.on('flow_streams', svg)) return 0;", ""],
  ['less motion is not passed on to the other modules', "if (!FEEL.less || !/prefers-reduced-motion:\\s*reduce/.test(String(q))) return r;", "return r;"],
  ['a stream runs against its band', "const m = P.map((p, i) => [(p[0] + Q[i][0]) / 2, (p[1] + Q[i][1]) / 2]),", "const m = P.map((p, i) => [(p[0] + Q[i][0]) / 2, (p[1] + Q[i][1]) / 2]).reverse(),"],
  ['a tile’s own theme leaks to the dashboard', "const host = el => el && el.closest ? el.closest('[data-feel]') : null;", "const host = el => document.querySelector('[data-feel]');"],
  ['a menu choice is not remembered', "FEEL.theme = id; FEEL.pack = null; FEEL.tricks = {}; save(); clearFx();", "FEEL.theme = id; FEEL.pack = null; FEEL.tricks = {}; clearFx();"],
  ['the Quiet theme makes sound', "{g: r.g * lv})} : null; }", "{g: r.g * lv})} : {v: name, m: {k: 1, g: 1, d: 1, wave: ''}}; }"],
  ['the soundtrack drops delayed cues', "const e = {t: (lastAt - FEEL.t0) / 1000 + at, name,", "if (at) return true; const e = {t: (lastAt - FEEL.t0) / 1000 + at, name,"],
  ['captions need the sound on', "if (!late) caption(name); else", "if (!late){ if (FEEL.sound) caption(name); } else"],
  ['every series plays on one instrument', "v: SV.length ? SV[j % SV.length] : null", "v: SV.length ? SV[0] : null"],
  ['series take the colour order, not the legend order', "for (const l of leg) if (by.has(l.col)", "for (const l of leg.slice().reverse()) if (by.has(l.col)"],
  ['each series in turn interleaves the series', "if (o.each && multi) ser.forEach", "if (o.each && multi && false) ser.forEach"],
  ['"Hear this chart" leaves sound switched on', "FEEL.hearing = false; FEEL.sound = was; return marks.length;", "FEEL.hearing = false; return marks.length;"],
  ['the wave marks the page’s own elements with classes', "const a = anim(el, frames, Object.assign({delay: delay || 0, fill: 'none'}, o));", "el.classList.add(name); const a = anim(el, frames, Object.assign({delay: delay || 0, fill: 'none'}, o));"],
  ['unticking a trick does nothing', "if (!own(el) && trick in FEEL.tricks) return !!FEEL.tricks[trick];", ""],
  ['the default plays a note per tile again', "if (filterChanged && FEEL.on('tile_notes', w.el)) FEEL.play('note',", "if (filterChanged) FEEL.play('note',"],
  ['presses and menus make sound by default', "if (UI_CUE[name] && !(p && p.force) && !FEEL.on('ui_sounds', p && p.el)) return false;", ""],
  ['a muted player still sounds', "if (r.step !== step || T.mute[r.player]) return; const p = PAD[r.pad]; FEEL.note(", "if (r.step !== step) return; const p = PAD[r.pad]; FEEL.note("],
  ['a player can be at two pads at one step', "T.rows[T.pattern] = rows().filter(r => !(r.player === p.player && r.step === step));", "T.rows[T.pattern] = rows().filter(r => !(r.pad === pad && r.step === step));"],
  ['the flow forgets the move back to the start of the bar', "const a = vs[vs.length - 1].node, b = vs[0].node; if (a === b) continue;", "const a = vs[vs.length - 1].node, b = vs[0].node; if (a !== 0) continue;"],
  ['the level slider does nothing', "FEEL.note(p.voice, {f: p.hz}, r.velocity * T.level[r.player], inMs / 1000);", "FEEL.note(p.voice, {f: p.hz}, r.velocity, inMs / 1000);"],
  ['dots travel with less motion on', "if (FEEL.calm()) f = Math.floor(f);", ""],
  ['the toy makes the header inert too', "!keep.includes(el) && !/^feel/.test(el.id)", "!/^feel/.test(el.id)"],
  ['the fun themes are always spread open', "FEEL.funOpen || T.kind === 'fun' ? ' open' : ''", "' open'"],
  ['the toy plays the wrong tempo', "const stepMs = () => 60000 / T.bpm / 4;", "const stepMs = () => 60000 / T.bpm / 3;"],
  ['the soft filter is bypassed', "lp.frequency.value = MUTE_HZ;", "lp.frequency.value = 20000;"],
  ['the default volume is loud', "isNaN(+v) ? .12 : Math.max", "isNaN(+v) ? .5 : Math.max"],
  ['varied colours override a theme’s own', "const variedNow = () => FEEL.varied && !THEME[FEEL.theme].look;", "const variedNow = () => FEEL.varied;"],
  ['every chart gets the same colour', "SURF['tile:' + (i % TILE_LOOKS)]", "SURF['tile:0']"],
  ['8-bit uses the mallets', '"sound_pack": "mouth"', '"sound_pack": "mallets"'],
];
const only = process.argv[3]; let caught = 0, n = 0; const out = [];
for (const [name, a, b] of M){
  if (only && !name.includes(only)) continue; n++;
  if (src.split(a).length !== 2){ out.push(`NOT APPLIED (text found ${src.split(a).length - 1} times): ${name}`); continue; }
  const tmp = path.join(os.tmpdir(), `feel-mut-${process.pid}-${n}.html`); fs.writeFileSync(tmp, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_feel.js'), tmp], {encoding: 'utf8', timeout: 300000, env: Object.assign({}, process.env, {FEEL_QUICK: '1'})}); fs.unlinkSync(tmp);
  const failed = /FAIL /.test(r.stdout || '') && /feel checks passed/.test(r.stdout || '');
  if (failed) caught++; out.push(`${failed ? 'caught  ' : r.status === 0 ? 'SURVIVED' : 'NO VERDICT (crash or timeout)'}: ${name}`);
}
console.log(out.join('\n')); console.log(`${caught}/${n} mutations caught`);
process.exit(caught === n ? 0 : 1);
