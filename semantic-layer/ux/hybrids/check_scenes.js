// node check_scenes.js
// Checks that the second round of scene forms (scene-star, scene-hybrid, scene-same-total, scene-reshape) show the same counts as the
// visuals they rebuild. Every expected number is read here from the repo's own files by code that shares nothing with build.py or the
// forms (the starter's markdown, the clips' data file, explain.html's data, the figure script, the docs' stated numbers), and compared with
// what the forms' own fact functions return from the data build.py inlines.
const fs = require('fs'), path = require('path'), cp = require('child_process');
global.window = global; global.DOMParser = class {};
const ROOT = path.resolve(__dirname, '../../..'), UX = path.resolve(__dirname, '..');
require('./kit.js'); require('./entries/_scene-kit.js');
const S = HK.scene; let fail = 0, n = 0;
const eq = (what, got, want) => { n++; if (JSON.stringify(got) !== JSON.stringify(want)) { fail++; console.log(`  FAIL ${what}: got ${JSON.stringify(got)}, wanted ${JSON.stringify(want)}`); } else console.log(`  ok   ${what}: ${JSON.stringify(got)}`); };
// what build.py inlines
const data = JSON.parse(cp.execFileSync('python3', ['-c', `import json,sys; sys.path.insert(0,'${__dirname}'); import build; print(json.dumps({'hd': build.hybrid_data(), 'two': build.two_meanings(), 'expl': build.explain_data()}))`], {maxBuffer: 1 << 26}).toString());

console.log('1. Tall to star (record/hybrid.html, docs/24: five members, 20 tall rows)');
{ const src = fs.readFileSync(path.join(UX, 'record/hybrid-data.js'), 'utf8'), HD = JSON.parse(src.slice(src.indexOf('{'), src.lastIndexOf('}') + 1));
  const F = S.starFacts(data.hd);
  eq('tall rows', F.nTall, 20); eq('members', F.members.length, 5); eq('tall rows per member', F.members.map(m => Object.keys(m.val).length), [4, 4, 4, 4, 4]);
  // the clip's own per-member numbers (sampleFacts) against what the forms add up from the fact arrays
  eq('months, claims and paid per member', F.members.map(m => [m.k, m.months, m.claims, m.paid]), HD.sampleFacts.map(f => [f.k, f.months, f.claims, f.paid]));
  eq('the clip shows $41,621 for P025', S.usdc(F.members[0].paid), '$41,621');
  eq('totals', [F.months, F.claims, F.paid], [HD.sampleFacts.reduce((a, f) => a + f.months, 0), HD.sampleFacts.reduce((a, f) => a + f.claims, 0), HD.sampleFacts.reduce((a, f) => a + f.paid, 0)]);
  eq('finding: 90 months, 32 claims, $65,229', [F.months, F.claims, S.usdc(F.paid)], [90, 32, '$65,229']);
  eq('one big table of both: pairs', F.pairs, F.members.reduce((a, m) => a + m.months * m.claims, 0)); }

console.log('2. Hybrid layer (docs/24: 160 members, 52, 14, 8, 146 of 2,646, 61 of 727, $985 and $1,081)');
{ const HD = data.hd, L = S.layerFacts(HD, 'and', true), usd = S.usdc;
  eq('members', HD.members.length, 160); eq('65+', HD.A.keys.length, 52); eq('heart failure', HD.B.keys.length, 14); eq('AND', L.keys.length, 8);
  eq('semi-join rows', [L.keepM.length, HD.mm.length, L.keepC.length, HD.ce.length], [146, 2646, 61, 727]);
  eq('immature months', HD.incMonths, ['2025-04', '2025-05', '2025-06']);
  eq('PMPM Bluebonnet and Heronwood', [usd(L.by.BB.paid / L.by.BB.mm), usd(L.by.HW.paid / L.by.HW.mm)], ['$985', '$1,081']);
  eq('member months BB, HW, EC', [L.by.BB.mm, L.by.HW.mm, L.by.EC.mm], [18, 104, 0]);
  const g = S.layerFacts(HD, 'and', false); eq('Heronwood over all 18 months (docs/24: $881)', usd(g.by.HW.paid / g.by.HW.mm), '$881');
  const A = new Set(HD.A.keys), B = new Set(HD.B.keys);
  eq('OR, A AND NOT B', [S.layerFacts(HD, 'or', true).keys.length, S.layerFacts(HD, 'a_not_b', true).keys.length], [[...A, ...B].filter((k, i, a) => a.indexOf(k) === i).length, [...A].filter(k => !B.has(k)).length]);
  const docs = fs.readFileSync(path.join(ROOT, 'docs/24-studio-in-depth.md'), 'utf8');
  for (const s of ['160 members', '52 aged 65+', '14 with heart failure', '146 of 2,646', '61 claim events', '$985', '$1,081', '$881']) eq(`docs/24 says "${s}"`, docs.includes(s), true); }

console.log('3. Same total (docs/images/same-total.svg, starters/two-meanings.md)');
{ const md = fs.readFileSync(path.join(ROOT, 'starters/two-meanings.md'), 'utf8'), csv = md.split('customer,last_order,contract_end\n')[1].split('```')[0].trim().split('\n').map(l => l.split(','));
  const F = S.twoFacts(data.two), names = m => F.customers.filter(c => c[m]).map(c => c.name.split(' ')[0]);
  eq('five customers', F.customers.map(c => c.name), csv.map(r => r[0]));
  eq('Sales count and names (md: Aster, Cobalt, Elm)', [F.total.sales, names('sales')], [3, ['Aster', 'Cobalt', 'Elm']]);
  eq('Support count and names (md: Aster, Birch, Elm)', [F.total.support, names('support')], [3, ['Aster', 'Birch', 'Elm']]);
  eq('differ', F.differ, ['Birch & Co', 'Cobalt Studio']);
  eq('report date, sales window start', [F.report, F.sales.from], ['2026-06-30', '2026-04-01']);
  eq('R8, R9, R2 are Cobalt\'s last_order, contract_end and the support rule', [F.customers[2].rows.last_order, F.customers[2].rows.contract_end, F.support.id], ['R8', 'R9', 'R2']);
  eq('store rows R1 to R14', F.store.length, 14);
  const svg = fs.readFileSync(path.join(ROOT, 'docs/images/same-total.svg'), 'utf8'), fig = fs.readFileSync(path.join(ROOT, 'docs/images/src/make_front_figures.py'), 'utf8');
  for (const s of ['Totals:  Sales 3  ·  Support 3.   Rows R4–R13', 'which would make Support 4', 'blank = none (R2)', 'ordered 12 Jun', 'runs to Dec', 'last order 3 Feb', 'ended 31 Mar', 'Ordering', 'Contracted']) eq(`figure says "${s}"`, (svg + fig).includes(s.replace(/&/g, '&amp;')), true);
  const bl = F.customers.filter(c => c.blank).length; eq('without R2 a blank would count, so Support would be', F.total.support + bl, 4); }

console.log('4. Pivot and unpivot (explain_app.html: 12 tall rows for BBM001112-01, 6 used, 3 rows x 2 columns)');
{ const html = fs.readFileSync(path.join(UX, 'explain.html'), 'utf8'), D = JSON.parse(html.slice(html.indexOf('const D = ') + 10, html.indexOf('};\n', html.indexOf('const D = ')) + 1));
  eq('same member and rows as explain.html', [data.expl.reshape.member_id, data.expl.reshape.rows.length], [D.reshape.member_id, D.reshape.rows.length]);
  const rows = D.reshape.rows.filter(r => ['svc_from', 'paid_total'].includes(r.attr));
  eq('12 tall rows for service date and paid total', rows.length, 12);
  // as of 2025-04-05 the believed version of each claim, computed again here
  const rep = {}; D.reshape.replaces.forEach(([a, b]) => { rep[b] = a; });
  const known = new Set(D.reshape.versions.filter(v => D.reshape.rows.some(r => r.entity === v && r.learned_at.slice(0, 10) <= '2025-04-05')));
  const believed = D.reshape.versions.filter(v => known.has(v) && !(rep[v] && known.has(rep[v])));
  eq('3 claims believed, one row each, 6 cells', [believed.length, believed.length * 2], [3, 6]);
  eq('tall rows used', rows.filter(r => believed.includes(r.entity)).length, 6);
  eq('paid total teeth (changes with the claim version)', D.reshape.teeth.paid_total, ['member', 'claim', 'version']); }

console.log(fail ? `\n${fail} of ${n} checks failed` : `\nall ${n} scene checks match the originals`);
process.exit(fail ? 1 : 0);
