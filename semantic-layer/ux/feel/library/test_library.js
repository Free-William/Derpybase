// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Witness checks for the feel library's rows. `node test_library.js` exits non-zero on any failure.
// Every guard in rows/guards.csv has a known-bad row here that the checker must refuse with that guard's id.
'use strict';
const path = require('path'), fs = require('fs');
const B = require(path.join(__dirname, 'build.js')), FX = require(path.join(__dirname, 'fx.js'));
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };
const R0 = B.readRows(path.join(__dirname, 'rows')), X = B.outside();
const clone = () => JSON.parse(JSON.stringify(R0));
const P = id => R0.patterns.find(p => p.pattern === id);
// change one row in a copy, and expect a refusal naming the guard
const refuses = (guard, edit) => { const R = clone(); edit(R); const e = B.check(R, X); return e.some(x => x.startsWith(guard + ' ')); };
const pat = (R, id) => R.patterns.find(p => p.pattern === id);

// ---------------------------------------------------------------- the rows as they are
const errs = B.check(R0, X);
check('every guard holds on the rows as written: ' + errs.join('; '), errs.length === 0);
check('16 guards, each with a rule and a why', R0.guards.length === 16 && R0.guards.every(g => g.rule && g.why.split(' ').length >= 6));
check('the generated bundle and catalog are current', fs.readFileSync(path.join(__dirname, 'fx_rows.js'), 'utf8') === B.bundle(R0, X) && fs.readFileSync(path.join(__dirname, 'CATALOG.md'), 'utf8') === B.catalog(R0));
['hover', 'press', 'focus', 'pulse', 'swell', 'rebound', 'translucency', 'depth'].forEach(f => check(`the ${f} family is in the library`, R0.patterns.some(p => p.family === f && p.status === 'use' || p.family === f && p.status === 'existing')));
check('every pattern names at least one source, and every source has a licence and credit', R0.patterns.every(p => p.sources.trim()) && R0.sources.every(s => s.license && s.credit));
check('refused patterns are kept as data with a reason', R0.patterns.filter(p => p.status === 'refused').length >= 3 && R0.patterns.filter(p => p.status === 'refused').every(p => p.why.length > 60));
check('Game UI Database is reference-only (its makers ask that it not feed machine learning)', R0.sources.find(s => s.source === 'guidb').use === 'reference');
check('Shadertoy is reference-only (NC-SA code cannot enter an Apache-2.0 repo)', R0.sources.find(s => s.source === 'shadertoy').use === 'reference');

// ---------------------------------------------------------------- one known-bad row per guard
check('G01 a light change that repeats faster than 3 a second is refused', refuses('G01', R => { const p = pat(R, 'change_pulse'); p.duration = 'short2'; }));
check('G01 also in Arcade: a loop at 3.5 Hz is refused', refuses('G01', R => { pat(R, 'live_beacon').repeat = 'loop@3.5'; }));
check('G02 a loop at 0.2 Hz is refused', refuses('G02', R => { pat(R, 'live_beacon').repeat = 'loop@0.2'; }));
check('G03 a loop that keeps going under Calm is refused', refuses('G03', R => { pat(R, 'live_beacon').calm = 'same'; }));
check('G04 a reduced form that moves is refused', refuses('G04', R => { pat(R, 'hover_lift').reduced = 'lift=2'; }));
check('G05 a refusal with no reduced form is refused', refuses('G05', R => { pat(R, 'refuse_nod').reduced = ''; }));
check('G06 a hover that takes 400 ms is refused', refuses('G06', R => { pat(R, 'hover_lift').duration = 'medium4'; }));
check('G06 a spring stretched to 800 ms on every press is refused at its true length', refuses('G06', R => { const p = pat(R, 'press_dot_rebound'); p.duration = 'extra_long2'; p.curve = 'rebound_desk'; }));
check('G07 a bar scaled about its centre is refused', refuses('G07', R => { pat(R, 'hover_rim').does = 'scale=1.05'; }));
check('G07 a channel an element doesn\'t take is refused', refuses('G07', R => { pat(R, 'hover_rim').applies_to = 'bar tab'; }));
check('G07 an element that both accepts and forbids a channel is refused', refuses('G07', R => { const e = R.elements.find(x => x.element === 'bar'); e.never += ' glow'; }));
check('G08 a label that may glow is refused', refuses('G08', R => { const e = R.elements.find(x => x.element === 'label'); e.never = e.never.replace('glow', '').trim(); }));
check('G08 a pattern on labels is refused', refuses('G08', R => { pat(R, 'cell_change_flash').applies_to = 'cell label'; }));
check('G09 an extreme swell is refused', refuses('G09', R => { pat(R, 'hover_swell').does = 'scale=1.4 glow=0.3'; }));
check('G09 a swell that only Arcade\'s gain takes too far is refused', refuses('G09', R => { pat(R, 'hover_swell').does = 'scale=1.2 glow=0.3'; }));
check('G10 a stagger step past 300 ms is refused', refuses('G10', R => { pat(R, 'enter_pop').stagger = '400'; }));
check('G11 a sound that is not a feel cue is refused', refuses('G11', R => { pat(R, 'press_squash').sound = 'airhorn'; }));
check('G12 a see-through surface with no solid form is refused', refuses('G12', R => { pat(R, 'glass_panel').opaque = ''; }));
check('G13 a pattern naming an unknown source is refused', refuses('G13', R => { pat(R, 'hover_lift').sources += ' dribbble'; }));
check('G13 a source with no licence is refused', refuses('G13', R => { R.sources.find(s => s.source === 'kenney').license = ''; }));
check('G14 an all-rights-reserved asset is refused', refuses('G14', R => { R.sources.find(s => s.source === 'kenney').license = 'All rights reserved'; }));
check('G14 a non-commercial asset is refused', refuses('G14', R => { R.sources.find(s => s.source === 'shadertoy').use = 'asset'; }));
check('G15 a pattern supplied by a reference-only source alone is refused', refuses('G15', R => { pat(R, 'hover_preview_ghost').sources = 'guidb'; }));
check('G16 an unknown curve is refused', refuses('G16', R => { pat(R, 'hover_lift').curve = 'wobble'; }));
check('G16 an unknown GPU column is refused', refuses('G16', R => { pat(R, 'hover_swell').gpu = 'hover_wobble'; }));
check('G16 an unknown feel trick is refused', refuses('G16', R => { pat(R, 'press_ripple').trick = 'confetti'; }));
check('G16 a duplicate pattern is refused', refuses('G16', R => { R.patterns.push(Object.assign({}, R.patterns[0])); }));

// ---------------------------------------------------------------- looks
const D = Object.fromEntries(R0.durations.map(r => [r.duration, +r.ms])), LK = Object.fromEntries(R0.looks.map(l => [l.look, l]));
const vd = FX.inLook(P('hover_swell'), LK.desk, D), va = FX.inLook(P('hover_swell'), LK.arcade, D);
check('Desk plays a pattern as written', vd.does.scale === 1.08 && vd.curve === 'rebound_desk');
check('Arcade stretches the distance from rest and swaps to its bouncier spring', Math.abs(va.does.scale - 1.12) < 1e-9 && va.curve === 'rebound_arcade');
check('a duration named after a swapped curve follows it, so the spring plays true', FX.inLook(P('select_swell'), LK.arcade, D).duration === 'rebound_arcade');
check('an entrance starts from nothing in both looks', FX.inLook(P('enter_grow'), LK.arcade, D).does.scale_y === 0);
check('the keep-one-in-focus dim is a readability level, not stretched by Arcade', FX.inLook(P('hover_dim_others'), LK.arcade, D).does.dim_others === .35);

// ---------------------------------------------------------------- the springs are the GPU's springs
const G = require(path.join(__dirname, '..', '..', 'viz', 'geometry', 'rowmarks.js'));
const eff = G.csv(fs.readFileSync(path.join(__dirname, '..', '..', 'engines', 'rows', 'effects.csv'), 'utf8'));
const C = B.curveFns(X.curves);
[['desk', 'bar', 'rebound_desk'], ['arcade', 'bubble', 'rebound_arcade']].forEach(([look, mark, curve]) => {
  const fx = eff.find(r => r.look === look && r.mark === mark), k = +fx.rebound_stiff, c = +fx.rebound_damp, T = D[curve] / 1000;
  // integrate the GPU's spring (engines.js: acc = -k(x - target) - c v) and compare with the curve row
  let x = 0, v = 0, dt = 1 / 4000, worst = 0; for (let t = 0; t <= T; t += dt) { const a = -k * (x - 1) - c * v; v += a * dt; x += v * dt; worst = Math.max(worst, Math.abs(x - C[curve].f(Math.min(1, (t + dt) / T)))); }
  check(`the ${curve} curve row follows the ${look} ${mark} GPU spring (k ${k}, damping ${c}) to within 1%: worst ${worst.toFixed(4)}`, worst < .01);
});
{ let mx = 0; for (let k = 0; k <= 200; k++) mx = Math.max(mx, C.m3_spring.f(k / 200));
  check('Material\'s spring row behaves like damping ratio 0.9: within 1% by the end and overshooting under 0.2%', Math.abs(C.m3_spring.f(1) - 1) < .01 && mx < 1.002); }

console.log(`${n} checks, ${failed.length} failed`);
process.exit(failed.length || !n ? 1 : 0);
