// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Mutation check for the built page's planner and exports: each mutation breaks one rule in a copy of studio.html and
// test_studio_page.js must fail on it. A mutation that survives means a rule has no witness.
// Run: node mutations_page.js [path/to/studio.html]   (exits non-zero if any survive or a mutation no longer applies)
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), {spawnSync} = require('child_process');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const src = fs.readFileSync(PAGE, 'utf8');
const M = [
  ['the AI box drops a year silently', "q = q.replace(/ ((?:19|20)\\d{2})(?= )/g, (x, y) => { years.push(y); return ' ·'; });", "q = q.replace(/ ((?:19|20)\\d{2})(?= )/g, ' ·');"],
  ['the AI box ignores predefined filters named by their members', "const MP = agMemberPhrases(); MP.filt.forEach(x => phrases.push(x));", "const MP = agMemberPhrases();"],
  ['the AI box reads "top 5" and does nothing', "  t.topN = W.top.n;\n}", "}"],
  ['the AI box swallows a scripted-only word', "W.intent.forEach(w => notes.push(", "[].forEach(w => notes.push("],
  ['the step log calls every bar chart stacked', "  if (t.rows.length < 2) return 'bars';", "  return 'stacked bars';"],
  ['the page exports money in cents', "fmt: v => fmt(m, v), exp: expOf(m),", "fmt: v => fmt(m, v), exp: undefined,"],
  ['every tile says fallback for result states again', "rows.push(['Result states', 'native', Q.held.length ? 'fallback' : 'native',", "rows.push(['Result states', 'fallback', 'fallback',"],
  ['the tile receipt calls a cross-fact ratio native in Tableau', "else if (nf > 1) rows.push([nm, 'native', 'blocked',", "else if (nf > 1) rows.push([nm, 'native', 'native',"],
  // the practitioner's launch review (2026-12-04)
  ['the table total of the contribution measure reads the split denominator', "B = m.allDen ? (Q.allDen||{}).__tot : RS(Q, b).__tot;", "B = RS(Q, b).__tot;"],
  ['members with no claims read "no eligible result" again', "if (m.ratio){ const [A, B] = ratioAB(Q, id, k); if (!B) return null; return (m.k * (A || 0)) / B; }", "if (m.ratio){ const [A, B] = ratioAB(Q, id, k); if (A==null || !B) return null; return (m.k * A) / B; }"],
  ['the CSV calls all-period PMPM complete', "if (state.filters.includes('f_mature')) return 'yes';", "return own;"],
  ['the "needs Month" warning fires on a valid period PMPM', "const periodOK = (a, p) => p.to==='month' && MEAS[a] && MEAS[a].ratio;", "const periodOK = () => false;"],
  ['Tableau native offers PMPM charts', "if (ok && tool==='tableau' && tableauCrossFact(Q)){", "if (false){"],
  ['the AI box drops Specialty instead of using the contribution measure', "if (alt && !meas.includes(alt) && dimOK(d, alt)){", "if (false){"],
  ['the BI tab says four visuals and CSV again', "a report with ${n('visuals', 'visual', 'visuals')} on ${n('pages', 'page', 'pages')}", "a report page with four visuals"],
  ['the BI tab hides which export Desktop opened', "${esc(BIX.opened || 'Not yet opened in Power BI or Tableau Desktop.')}", "This export's two fixes aren't re-opened yet."],
  // the field-page drawer squeezed the wide tabs into the 310 px folder slot (2026-12-05)
  ['a wide tab lands in the folder column when the drawer opens', "body.wide.drawer .main{grid-template-columns:minmax(0,1fr) 390px}", "body.wide.drawer .main{}"],
  ['the five BI steps stay in one row of 150 px cards beside the drawer', "@container (max-width:1080px){.trip .flow{grid-template-columns:repeat(3,minmax(0,1fr))}", "@container (max-width:10px){.trip .flow{grid-template-columns:repeat(3,minmax(0,1fr))}"],
  ['the three eras stay side by side beside the drawer', "@container (max-width:860px){.trio{grid-template-columns:1fr}}", "@container (max-width:10px){.trio{grid-template-columns:1fr}}"],
  ['under 1260 px the drawer shrinks the page instead of floating over it', "body.drawer .main{grid-template-columns:var(--dockcol,310px) minmax(0,1fr) 0}", "body.drawer .main{}"],
];
const {verdict, why, tally} = require('../mut_verdict.js');
const T = tally(); let missing = 0;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pagemut-'));
for (const [name, a, b] of M) {
  if (!src.includes(a)) { console.log('MISSING anchor for mutation:', name); missing++; continue; }
  const f = path.join(dir, 'studio.html'); fs.writeFileSync(f, src.replace(a, b));
  const r = spawnSync(process.execPath, [path.join(__dirname, 'test_studio_page.js'), f], {encoding: 'utf8', timeout: 300000});
  const v = T.add(name, r); console.log(v === 'caught' ? 'caught  ' : v.toUpperCase().padEnd(8), name, why(r));
}
fs.rmSync(dir, {recursive: true, force: true});
console.log(T.line('page mutations', M.length));
process.exit(T.ok(M.length) && !missing ? 0 : 1);
