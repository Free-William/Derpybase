// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The gate for the build-by-prompts run. A step's proposed rows (steps/NN.try.json) are applied in a real browser, on
// the empty studio plus every earlier accepted step, through the page's own LOFT.edit: the same rule rows and
// cross-row rules as an edit made by hand. Accepted: the rows are written to steps/NN.json and the studio as it now
// stands to state/*.csv. Refused: the page's sentence is printed and kept in steps/NN.json beside the try that caused
// it. Nothing is ever changed by hand after a step is accepted.
//   node modules/rowdy/loft/receipt/apply.js 3          try step 3 (reads steps/03.try.json)
//   node modules/rowdy/loft/receipt/apply.js            replay every accepted step and rewrite state/
// A try file: {"add": [{"table": "clips", "row": {...every column...}}], "set": [{"table": "params", "where":
// {"owner": "song", "param": "loop"}, "to": {"value": "1"}}], "remove": [{"table": "clips", "where": {"clip": "c3"}}]}
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); }
const HERE = __dirname, LOFT = path.dirname(HERE), STEPS = path.join(HERE, 'steps'), STATE = path.join(HERE, 'state');
const nn = n => String(n).padStart(2, '0'), stepFile = n => path.join(STEPS, nn(n) + '.json'), read = f => JSON.parse(fs.readFileSync(f, 'utf-8'));
const n = process.argv[2] ? +process.argv[2] : 0;
// run inside the page: apply one set of ops as one edit; hand back the refusal sentence or what changed
function applyOps(arg){ const L = window.LOFT, ops = arg.ops, bad = [];
  const cols = t => L.COLS[t], match = (r, w) => Object.keys(w).every(k => String(r[k]) === String(w[k]));
  for (const a of ops.add || []){ if (!cols(a.table)){ bad.push('there is no table called ' + a.table); continue; } const miss = cols(a.table).filter(c => !(c in (a.row || {}))), extra = Object.keys(a.row || {}).filter(c => !cols(a.table).includes(c));
    if (miss.length) bad.push('a new ' + a.table + ' row lacks ' + miss.join(', ')); if (extra.length) bad.push(a.table + ' has no column ' + extra.join(', ')); }
  for (const s of (ops.set || []).concat(ops.remove || [])){ if (!cols(s.table)){ bad.push('there is no table called ' + s.table); continue; } if (!L.R[s.table].some(r => match(r, s.where || {}))) bad.push('no ' + s.table + ' row matches ' + JSON.stringify(s.where)); const extra = Object.keys(s.to || {}).filter(c => !cols(s.table).includes(c)); if (extra.length) bad.push(s.table + ' has no column ' + extra.join(', ')); }
  if (bad.length) return {ok: false, why: bad.slice(0, 8)};
  const before = L.history.head, done = L.edit(arg.label, R => { (ops.remove || []).forEach(s => { R[s.table] = R[s.table].filter(r => !match(r, s.where)); }); (ops.set || []).forEach(s => R[s.table].forEach(r => { if (match(r, s.where)) for (const k in s.to) r[k] = String(s.to[k]); }));
    (ops.add || []).forEach(a => { const row = {}; cols(a.table).forEach(c => row[c] = String(a.row[c] == null ? '' : a.row[c])); R[a.table].push(row); }); });
  if (!done){ const all = L.problems((() => { const T = JSON.parse(JSON.stringify(L.R)); (ops.remove || []).forEach(s => { T[s.table] = T[s.table].filter(r => !match(r, s.where)); }); (ops.set || []).forEach(s => T[s.table].forEach(r => { if (match(r, s.where)) for (const k in s.to) r[k] = String(s.to[k]); })); (ops.add || []).forEach(a => { const row = {}; cols(a.table).forEach(c => row[c] = String(a.row[c] == null ? '' : a.row[c])); T[a.table].push(row); }); return T; })());
    return {ok: false, why: all.length ? all.slice(0, 8) : ['nothing changed: these rows are already there']}; }
  const g = L.history.groups[L.history.head - 1], by = {}; g.ops.forEach(o => { by[o.t] = (by[o.t] || 0) + 1; }); return {ok: L.history.head === before + 1, rows: by}; }
(async () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'loft-gate-')), page = path.join(tmp, 'loft.html');
  const b = spawnSync('python3', [path.join(LOFT, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_ROWS: path.join(HERE, 'empty'), LOFT_OUT: page, LOFT_NOBUILDLOG: '1'})});
  if (b.status !== 0){ console.log('The empty studio did not build:\n' + b.stdout + b.stderr); process.exit(2); }
  const browser = await chromium.launch(), p = await browser.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + page); await p.waitForFunction(() => document.querySelector('.lf-app[data-ready]'));
  const last = n ? n - 1 : fs.readdirSync(STEPS).filter(f => /^\d\d\.json$/.test(f)).length;
  for (let i = 1; i <= last; i++){ if (!fs.existsSync(stepFile(i)) || !read(stepFile(i)).ops){ console.log('Step ' + i + ' has not been accepted yet; steps run in order.'); process.exit(2); }
    const s = read(stepFile(i)), r = await p.evaluate(applyOps, {ops: s.ops, label: s.title}); if (!r.ok){ console.log('Step ' + i + ' no longer applies: ' + r.why.join('; ')); process.exit(2); } }
  let code = 0;
  if (n){ const tryFile = path.join(STEPS, nn(n) + '.try.json'); let ops; try { ops = read(tryFile); } catch (e) { console.log('Could not read ' + tryFile + ': ' + e.message); process.exit(2); }
    const rec = fs.existsSync(stepFile(n)) ? read(stepFile(n)) : {n, title: process.argv[3] || 'Step ' + n, tries: []};
    if (rec.ops){ console.log('Step ' + n + ' is already accepted. Accepted steps are not changed.'); process.exit(2); }
    const r = await p.evaluate(applyOps, {ops, label: rec.title});
    if (!r.ok){ rec.tries.push({refused: r.why, add: (ops.add || []).length, set: (ops.set || []).length, remove: (ops.remove || []).length}); fs.writeFileSync(stepFile(n), JSON.stringify(rec, null, 1) + '\n'); console.log('REFUSED (try ' + rec.tries.length + '). The studio is unchanged. The page said:'); r.why.forEach(w => console.log('  - ' + w)); code = 1; }
    else { rec.tries.push({refused: null}); rec.rows = r.rows; rec.ops = ops; fs.writeFileSync(stepFile(n), JSON.stringify(rec, null, 1) + '\n'); console.log('ACCEPTED on try ' + rec.tries.length + ': ' + Object.keys(r.rows).map(t => r.rows[t] + ' ' + t).join(', ')); fs.rmSync(tryFile); } }
  if (!code){ fs.mkdirSync(STATE, {recursive: true}); const csv = await p.evaluate(() => { const o = {}; Object.keys(LOFT.COLS).forEach(t => o[t] = LOFT.toCSV(t)); return o; }); for (const t in csv) fs.writeFileSync(path.join(STATE, t + '.csv'), csv[t]);
    const snd = await p.evaluate(async () => { const bars = LOFT.val('song', 'bars'); let played = 0; for (let a = 0; a < bars * 16; a++) played += LOFT.notesAt(a).length; if (!played) return {played, rms: 0}; const first = Math.min(bars, 1 + Math.floor((() => { for (let a = 0; a < bars * 16; a++) if (LOFT.notesAt(a).length) return a; return 0; })() / 16)); const buf = await LOFT.render({fromBar: first, toBar: first, tail: .3}), d = buf.getChannelData(0); let sq = 0, pk = 0; for (let i = 0; i < d.length; i++){ sq += d[i] * d[i]; pk = Math.max(pk, Math.abs(d[i])); } return {played, bar: first, rms: +Math.sqrt(sq / d.length).toFixed(4), peak: +pk.toFixed(3)}; });
    console.log('The studio now: ' + Object.keys(csv).map(t => (csv[t].trim().split('\n').length - 1) + ' ' + t).join(', ') + '.'); console.log('The song plays ' + snd.played + ' notes' + (snd.played ? '; bar ' + snd.bar + ' renders at rms ' + snd.rms + ', peak ' + snd.peak + (snd.rms < .001 ? ' (SILENT: notes play but nothing reaches the master)' : '') : '') + '. State written to receipt/state/.'); }
  if (errs.length) console.log('Page errors: ' + errs.slice(0, 3).join(' | '));
  await browser.close(); fs.rmSync(tmp, {recursive: true, force: true}); process.exit(code);
})().catch(e => { console.error('CRASH', e); process.exit(2); });
