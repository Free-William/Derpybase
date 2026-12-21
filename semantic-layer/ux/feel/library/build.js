// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The feel library's checker and builder.
//   node build.js          check every guard (rows/guards.csv), then write fx_rows.js and CATALOG.md
//   node build.js --check  check, and fail if fx_rows.js or CATALOG.md is out of step with the rows
// A refused row names its guard (G01..G16) and says what is wrong. Nothing is written when anything is refused.
'use strict';
const fs = require('fs'), path = require('path');
const FX = require('./fx.js');
const GEO = path.join(__dirname, '..', '..', 'viz', 'geometry');
const G = require(path.join(GEO, 'rowmarks.js'));
const FEEL = path.join(__dirname, '..'), ENG = path.join(__dirname, '..', '..', 'engines', 'rows', 'effects.csv');

const readRows = dir => Object.fromEntries(FX.ROWFILES.map(f => [f, G.csv(fs.readFileSync(path.join(dir, f + '.csv'), 'utf8'))]));
const outside = () => ({
  curves: G.csv(fs.readFileSync(path.join(GEO, 'rows', 'curves.csv'), 'utf8')),
  cues: G.csv(fs.readFileSync(path.join(FEEL, 'cues.csv'), 'utf8')).map(r => r.cue),
  tricks: G.csv(fs.readFileSync(path.join(FEEL, 'tricks.csv'), 'utf8')).map(r => r.trick),
  gpu: fs.readFileSync(ENG, 'utf8').split('\n')[0].trim().split(','),
});

// curve rows -> a function and a CSS easing (cubic-bezier as written; anything else sampled into linear())
function curveFns(rows) { const o = {}; rows.forEach(r => { const fam = G.FAMILIES[r.family]; if (!fam) return;
  try { o[r.curve] = {row: r, f: fam.make(fam.params === 'formula' ? [r.p1] : [r.p1, r.p2, r.p3, r.p4].map(Number))}; } catch (e) {} }); return o; }
function cssEasing(c) { if (c.row.family === 'bezier') return `cubic-bezier(${[c.row.p1, c.row.p2, c.row.p3, c.row.p4].map(Number).join(', ')})`; if (c.row.family === 'linear') return 'linear';
  const n = 40, pts = []; for (let k = 0; k <= n; k++) pts.push(k === n ? 1 : +c.f(k / n).toFixed(4)); return `linear(${pts.join(', ')})`; }
// how long until a curve is 90% of the way (for springs, the part you feel)
function felt(c, ms) { for (let k = 0; k <= 200; k++) { const t = k / 200; let ok = true; for (let j = k; j <= 200; j++) if (Math.abs(c.f(j / 200) - 1) > .1) { ok = false; break; } if (ok) return t * ms; } return ms; }

const LIMITS = {scale: [.85, 1.25], scale_y: [0, 1.25], lift: [0, 8], tilt: [-4, 4], shake: [0, 6], slide: [0, 32], ring: [0, 40], glow: [0, .6], dim_others: [.25, 1], hold: [0, 80]};
const LIGHT = ['glow', 'lightness', 'opacity', 'ring', 'rim'];
const MEANS = ['focus', 'select', 'refuse', 'error', 'done', 'change', 'commit'];
const FREQUENT = ['hover', 'press', 'release', 'focus'];
const ASSET_OK = /^(CC0|CC BY [\d.]+|MIT|Apache-2\.0|Lottie Simple)/;

function check(R, X) {
  const errs = [], E = (g, msg) => errs.push(`${g} ${msg}`);
  const idx = (rows, k) => Object.fromEntries(rows.map(r => [r[k], r]));
  const S = idx(R.sources, 'source'), CH = idx(R.channels, 'channel'), EL = idx(R.elements, 'element'), D = Object.fromEntries(R.durations.map(r => [r.duration, +r.ms]));
  const T = idx(R.triggers, 'trigger'), C = curveFns(X.curves);
  // the rows about rows
  R.sources.forEach(s => { if (!s.license || !s.credit) E('G13', `sources.csv ${s.source}: needs a licence and a credit line`);
    if (s.use === 'asset' && !ASSET_OK.test(s.license)) E('G14', `sources.csv ${s.source}: licence "${s.license}" can't ship as an asset (CC0, CC BY, MIT, Apache-2.0 or Lottie Simple)`);
    if (s.use === 'asset' && /\bNC\b|-NC|\bSA\b|-SA/.test(s.license.replace(/^Per sound: /, ''))) E('G14', `sources.csv ${s.source}: a non-commercial or share-alike licence stays reference-only`); });
  R.elements.forEach(e => { const acc = e.accepts.split(/\s+/).filter(Boolean), nev = e.never.split(/\s+/).filter(Boolean);
    acc.concat(nev).forEach(c => { if (!CH[c]) E('G16', `elements.csv ${e.element}: unknown channel "${c}"`); });
    acc.filter(c => nev.includes(c)).forEach(c => E('G07', `elements.csv ${e.element}: "${c}" is both accepted and forbidden`));
    if (e.gpu_mark && !fs.readFileSync(ENG, 'utf8').includes(`,${e.gpu_mark},`)) E('G16', `elements.csv ${e.element}: no GPU mark "${e.gpu_mark}" in engines/rows/effects.csv`); });
  const label = EL.label; if (!label) E('G08', 'elements.csv has no label row');
  else ['glow', 'blur', 'scale', 'lift', 'shake', 'opacity'].forEach(c => { if (!label.never.split(/\s+/).includes(c)) E('G08', `elements.csv label: must forbid "${c}"`); });
  R.looks.forEach(l => String(l.curves || '').split(/\s+/).filter(Boolean).forEach(s => { const [a, b] = s.split('>'); if (!C[a] || !C[b]) E('G16', `looks.csv ${l.look}: curve swap "${s}" names an unknown curve`); }));
  // the patterns
  R.patterns.forEach(p => {
    const at = `patterns.csv ${p.pattern}`, refused = p.status === 'refused';
    if (!['use', 'trial', 'existing', 'refused'].includes(p.status)) E('G16', `${at}: status "${p.status}" is not use, trial, existing or refused`);
    if (!['to', 'from', 'blip'].includes(p.shape)) E('G16', `${at}: shape "${p.shape}" is not to, from or blip`);
    if (!T[p.trigger]) E('G16', `${at}: unknown trigger "${p.trigger}"`);
    if (D[p.duration] == null) E('G16', `${at}: unknown duration "${p.duration}"`);
    if (!C[p.curve]) E('G16', `${at}: unknown curve "${p.curve}" (viz/geometry/rows/curves.csv)`);
    if (p.trick && !X.tricks.includes(p.trick)) E('G16', `${at}: unknown feel trick "${p.trick}"`);
    if (p.sound && !X.cues.includes(p.sound)) E('G11', `${at}: sound "${p.sound}" is not a cue in feel/cues.csv`);
    p.gpu.split(/\s+/).filter(Boolean).forEach(g => { if (!X.gpu.includes(g)) E('G16', `${at}: "${g}" is not a column of engines/rows/effects.csv`); });
    const srcs = p.sources.split(/\s+/).filter(Boolean); if (!srcs.length) E('G13', `${at}: names no source`);
    srcs.forEach(s => { if (!S[s]) E('G13', `${at}: source "${s}" is not in sources.csv`); });
    if (srcs.length && srcs.every(s => S[s] && S[s].use === 'reference')) E('G15', `${at}: reference-only sources can inspire but not supply a pattern alone`);
    let does, calm, red, rep;
    try { does = FX.spec(p.does); calm = p.calm === 'same' || p.calm === 'off' ? p.calm : FX.spec(p.calm); red = FX.spec(p.reduced); rep = FX.repeat(p.repeat); } catch (e) { E('G16', `${at}: ${e.message}`); return; }
    const used = Object.keys(does).concat(typeof calm === 'object' ? Object.keys(calm) : [], Object.keys(red));
    used.forEach(c => { if (!CH[c]) E('G16', `${at}: unknown channel "${c}"`); });
    const els = p.applies_to.split(/\s+/).filter(Boolean); if (!els.length) E('G16', `${at}: applies to nothing`);
    els.forEach(e => { if (!EL[e]) return E('G16', `${at}: unknown element "${e}"`); if (refused) return;
      const acc = EL[e].accepts.split(/\s+/), nev = EL[e].never.split(/\s+/);
      used.forEach(c => { if (nev.includes(c)) E('G07', `${at}: ${e} forbids "${c}"`); else if (!acc.includes(c)) E('G07', `${at}: ${e} doesn't take "${c}"`); }); });
    if (els.includes('label') && !refused) E('G08', `${at}: patterns never apply to labels`);
    Object.keys(red).forEach(c => { if (CH[c] && CH[c].moves === '1') E('G04', `${at}: reduced form moves ("${c}")`); });
    if (MEANS.includes(p.trigger) && !Object.keys(red).length && !refused) E('G05', `${at}: means something (${p.trigger}) but has no reduced form`);
    if ((does.blur || does.ghost != null || (does.glass != null && does.glass < 1)) && !p.opaque) E('G12', `${at}: blurs or ghosts with no opaque form`);
    if (rep && rep.n === Infinity && p.calm !== 'off') E('G03', `${at}: loops, so its calm must be off`);
    if (rep && rep.hz >= .15 && rep.hz <= .3 && !refused) E('G02', `${at}: loops at ${rep.hz} Hz, inside the 0.15-0.3 Hz sway band`);
    if (+p.stagger < 0 || !isFinite(+p.stagger)) E('G16', `${at}: stagger must be a number of ms`);
    if (refused) return;
    R.looks.forEach(lk => { const V = FX.inLook(p, lk, D), lt = `${at} (${lk.look})`;
      [V.does, V.calm].filter(x => x && typeof x === 'object').forEach(sp => Object.keys(sp).forEach(c => { const L = p.trigger === 'enter' && (c === 'scale' || c === 'scale_y') ? [0, 1] : LIMITS[c]; if (L && (sp[c] < L[0] || sp[c] > L[1])) E('G09', `${lt}: ${c}=${sp[c]} is outside ${L[0]}..${L[1]}`); }));
      const lightRep = Object.keys(V.does || {}).some(c => LIGHT.includes(c));
      const rate = rep.n === Infinity ? rep.hz : rep.n > 1 ? 1000 / Math.max(1, V.ms) : 0;   // one change of light per iteration
      if (lightRep && rate > 3) E('G01', `${lt}: a change of light repeats ${rate.toFixed(2)} times a second`);
      if (FREQUENT.includes(p.trigger) && C[V.curve]) { const f = felt(C[V.curve], V.ms); if (f > 250) E('G06', `${lt}: a ${p.trigger} takes ${Math.round(f)} ms to be felt (limit 250)`); }
      if (+p.stagger * 1 > 0 && +p.stagger > 300) E('G10', `${lt}: a ${p.stagger} ms stagger step`); });
  });
  const seen = new Set(); R.patterns.forEach(p => { if (seen.has(p.pattern)) E('G16', `patterns.csv ${p.pattern}: listed twice`); seen.add(p.pattern); });
  return errs;
}

function bundle(R, X) {
  const C = curveFns(X.curves), used = new Set(R.patterns.map(p => p.curve));
  R.looks.forEach(l => String(l.curves || '').split(/\s+/).filter(Boolean).forEach(s => s.split('>').forEach(c => used.add(c))));
  const curves = {}; [...used].sort().forEach(c => { if (C[c]) curves[c] = cssEasing(C[c]); });
  const lib = Object.assign({}, R, {curves});
  return `// GENERATED by \`node build.js\` from feel/library/rows/*.csv and viz/geometry/rows/curves.csv. Change the rows, not this file.\nwindow.FX_LIB = ${JSON.stringify(lib, null, 1)};\n`;
}

function catalog(R) {
  const S = Object.fromEntries(R.sources.map(s => [s.source, s]));
  const credit = p => p.sources.split(/\s+/).filter(Boolean).map(s => S[s] ? (S[s].url ? `[${S[s].name}](${S[s].url})` : S[s].name) : s).join(', ');
  const fams = [...new Set(R.patterns.map(p => p.family))];
  let md = '# Feel library catalog\n\nGENERATED by `node build.js` from `rows/patterns.csv` and `rows/sources.csv`. Change the rows, not this file.\n\n';
  md += `${R.patterns.length} patterns: ${['use', 'existing', 'trial', 'refused'].map(s => `${R.patterns.filter(p => p.status === s).length} ${s}`).join(', ')}. Every one is credited, and every source carries its licence (see [sources](#sources)).\n\n`;
  fams.forEach(f => { md += `## ${f[0].toUpperCase() + f.slice(1)}\n\n| Pattern | Status | On | When | Does | Reduced motion | Credit |\n|---|---|---|---|---|---|---|\n`;
    R.patterns.filter(p => p.family === f).forEach(p => { md += `| **${p.label}** \`${p.pattern}\` | ${p.status} | ${p.applies_to} | ${p.trigger} | \`${p.does}\` over ${p.duration} on \`${p.curve}\`${p.repeat !== 'once' ? `, ${p.repeat}` : ''} | ${p.reduced ? `\`${p.reduced}\`` : 'nothing'} | ${credit(p)} |\n`; });
    md += '\n'; });
  md += '## Sources\n\n| Source | Licence | Used as | Credit |\n|---|---|---|---|\n';
  R.sources.forEach(s => { md += `| ${s.url ? `[${s.name}](${s.url})` : s.name} | ${s.license} | ${s.use} | ${s.credit} |\n`; });
  return md;
}

if (require.main === module) {
  const R = readRows(path.join(__dirname, 'rows')), X = outside(), errs = check(R, X);
  if (errs.length) { console.error(errs.join('\n')); console.error(`\n${errs.length} refused; nothing written.`); process.exit(1); }
  const out = {'fx_rows.js': bundle(R, X), 'CATALOG.md': catalog(R)};
  if (process.argv.includes('--check')) {
    const stale = Object.keys(out).filter(f => { try { return fs.readFileSync(path.join(__dirname, f), 'utf8') !== out[f]; } catch (e) { return true; } });
    if (stale.length) { console.error(`out of step with the rows: ${stale.join(', ')} (run node build.js)`); process.exit(1); }
    console.log(`feel library: ${R.patterns.length} patterns, ${R.sources.length} sources, every guard holds; generated files current`);
  } else { Object.keys(out).forEach(f => fs.writeFileSync(path.join(__dirname, f), out[f])); console.log(`feel library: ${R.patterns.length} patterns, ${R.sources.length} sources, every guard holds; wrote ${Object.keys(out).join(', ')}`); }
}
module.exports = {readRows, outside, check, bundle, catalog, curveFns, felt};
