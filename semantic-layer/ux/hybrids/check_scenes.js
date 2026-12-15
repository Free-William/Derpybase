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
const data = JSON.parse(cp.execFileSync('python3', ['-c', `import json,sys; sys.path.insert(0,'${__dirname}'); import build; print(json.dumps({'hd': build.hybrid_data(), 'two': build.two_meanings(), 'expl': build.explain_data(), 'worlds': build.worlds_data(), 'pipe': build.pipe_data()}))`], {maxBuffer: 1 << 26}).toString());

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


console.log('5. Many worlds (docs/images/src/modules_visual.html, starters/, the stage-A claim row)');
{ const html = fs.readFileSync(path.join(ROOT, 'docs/images/src/modules_visual.html'), 'utf8');
  const lit = html.slice(html.indexOf('const M=[') + 8, html.indexOf('\n];', html.indexOf('const M=[')) + 2), M = new Function('return ' + lit)();
  const F = S.worldFacts(data.worlds), st = f => fs.readFileSync(path.join(ROOT, 'starters', f + '.md'), 'utf8'), alnum = t => t.replace(/[^A-Za-z0-9]/g, '');
  eq('six worlds, in the picture\'s order', F.worlds.map(w => w.n), M.map(m => m.n));
  eq('two rows per world, 12 rows', [F.worlds.map(w => w.rows.length), F.nRows], [[2, 2, 2, 2, 2, 2], M.reduce((a, m) => a + m.rows.length, 0)]);
  eq('the footer says "12 rows from 6 worlds" (n rows, ceil(n/2) worlds)', [F.nRows, Math.ceil(F.nRows / 2), F.nWorlds], [12, 6, 6]);
  const tally = k => M.flatMap(m => m.rows).filter(r => r[3] === k).length;
  eq('6 approved, 3 proposed, 3 held (counted from the picture\'s rows)', [F.by.approved, F.by.proposed, F.by.held], [tally('approved'), tally('proposed'), tally('held')]);
  eq('...which are', [tally('approved'), tally('proposed'), tally('held')], [6, 3, 3]);
  eq('rows, raw lines, refusals and outputs are the picture\'s own', JSON.stringify(F.worlds.map(w => [w.raw, w.rows, w.st, w.out])) === JSON.stringify(M.map(m => [m.raw, m.rows, m.st, m.out])), true);
  // each world's raw line is in its starter, letters and digits only (the picture breaks and respaces lines)
  const cc = alnum(st('cool-critters')), dk = st('deck-workbench'), cw = alnum(st('campaign-wiki')), fr = alnum(st('family-reunion')), ms = st('messy-spreadsheet');
  eq('Cool Critters: the sample line is in its starter', cc.includes(alnum(M[0].raw)), true);
  eq('Deck: Snail Rush runs 4 Thunder Snails (HB-003), Open Meadow max_copies=3', [dk.includes('"Snail Rush",HB-003,4'), dk.includes('HB-003,Thunder Snail'), dk.includes('Open Meadow,max_copies=3')], [true, true, true]);
  eq('Campaign wiki: session 2 line is in its starter', cw.includes(alnum(M[2].raw)), true);
  eq('Family reunion: Dev\'s list and Pat Lee, 555-0142, yes', [fr.includes(alnum('Uncle Dev’s list')), fr.includes(alnum('Pat Lee, 555-0142, yes'))], [true, true]);
  eq('Messy spreadsheet: the row 3 line is in its starter', ms.includes('3/4/26,Ana,bus pass,"$1,20.00",Transport'), true);
  const sample = ms.split('## A sample to start from')[1].split('```')[1].trim().split('\n');
  eq('Messy spreadsheet: 6 rows in (a header and 6 lines in the sample)', [sample.length - 1, F.sampleRows, /6 in, 6 accounted for/.test(M[4].st)], [6, 6, true]);
  eq('...and the starter says "6 rows in, and all 6 accounted for"', ms.includes('6 rows in, and all 6 accounted for'), true);
  // the statuses the picture gives are the starters' own words
  eq('refusals in the starters: stag beetle proposed, Snail Rush held, Dev\'s Pat Lee held, "$1,20.00" held, rumour', [/proposed refinement/.test(st('cool-critters')), /held with that reason/.test(dk), /Dev.s .Pat Lee.:\*\* \*\*held\*\*/.test(st('family-reunion')), /"\$1,20\.00":\*\* held/.test(ms), /rumour/.test(st('campaign-wiki'))], [true, true, true, true, true]);
  // the stage-A claim row: claim 1761 v1, OFFICE, 2024-01-21, $73.50 billed, $28.00 paid, no admit date
  const csv = fs.readFileSync(path.join(ROOT, 'data/stage-a/inputs/bb_claims_header_2024Q1.csv'), 'utf8').split('\n'), head = csv[0].split(','), row = csv[1].split(','), at = k => row[head.indexOf(k)];
  eq('claim row BBH-000001', [at('source_row_id'), at('claim_id').slice(-4), +at('version_no'), at('bill_kind'), at('statement_from'), +at('total_billed'), +at('total_paid'), at('admit_date')], ['BBH-000001', '1761', 1, 'OFFICE', '2024-01-21', 73.5, 28, '']);
  eq('the world\'s rows say claim 1761 v1, $28.00 and no admit_date value', [M[5].rows[0].slice(0, 3), M[5].rows[1].slice(0, 3), F.claim.source_row_id], [['claim 1761 v1', 'paid_total', '$28.00'], ['claim 1761 v1', 'admit_date', 'no value'], 'BBH-000001']);
  // "Eleven starters, two bigger worked examples, and invent your own": the starters folder and the picture's "Also" line
  const files = fs.readdirSync(path.join(ROOT, 'starters')).filter(f => f.endsWith('.md') && f !== 'README.md').map(f => f.slice(0, -3)), nonStarter = ['healthcare-flagship', 'invent-your-own'];
  eq('eleven starters in the folder (the flagship and invent-your-own are the other two)', [files.filter(f => !nonStarter.includes(f)).length, F.starters], [11, 11]);
  eq('five shown as starters + six in "Also" = 11', [M.filter(m => /^Starter/.test(m.k)).length, F.also.length, M.filter(m => /^Starter/.test(m.k)).length + F.also.length], [5, 6, 11]);
  const picAlso = html.match(/Also: ([^<]*?), and <b>invent your own<\/b>/)[1].split(', '), idxNames = fs.readFileSync(path.join(ROOT, 'starters/README.md'), 'utf8');
  eq('the "Also" line is the picture\'s, keeping only names in the starters/README.md index (no Campaign Studio)', [F.also, picAlso.filter(n => !idxNames.includes('[' + n + ']') && !idxNames.includes('[**' + n + '**]'))], [picAlso.filter(n => idxNames.includes('[' + n + ']')), ['Campaign Studio']]);
  eq('every name in "Also" is a link in the starters index', F.also.every(n => idxNames.includes('[' + n + ']')), true);
  eq('Campaign Studio is a worked example in docs/24 (the second bigger one)', fs.readFileSync(path.join(ROOT, 'docs/24-studio-in-depth.md'), 'utf8').includes('Campaign Studio'), true);
  const fnd = require('fs').readFileSync(path.join(__dirname, 'entries/scene-worlds.js'), 'utf8');
  eq('the card\'s finding says 12 rows, 6 approved, 3 proposed, 3 held', ['12 rows, 6 approved, 3 proposed and 3 held', '6 rows in, 6 accounted for'].every(t => fnd.includes(t)), true); }

console.log('6. The reviewer\'s fixes (the tower and hourglass reports, the drill note, the reshape repeats, the star owner, the blocks, the fixes)');
{ const F = S.facts(data.pipe), py = (code) => JSON.parse(cp.execFileSync('python3', ['-c', `import json,sys; sys.path.insert(0,'${UX}'); ${code}`], {maxBuffer: 1 << 26}).toString());
  // item 1: the report reads "21,893 approved · 4 proposed rows left out" (tall_table_app.html line 229: APP.approved, APP.proposed), counts taken from tall_table.html's data
  const tt = fs.readFileSync(path.join(UX, 'tall_table.html'), 'utf8'), ap = JSON.parse(tt.match(/"approvals":(\{[^}]*\})/)[1]);
  eq('1. approvals in the build are the bridge\'s (tall_table.html)', F.approvals, ap);
  eq('1. approved + proposed are every row of the store', F.approvals.approved + F.approvals.proposed, F.tall);
  eq('1. the report line', S.approvedLine(F), '21,893 approved · 4 proposed rows left out');
  const app = fs.readFileSync(path.join(UX, 'tall_table_app.html'), 'utf8'); eq('1. the original prints it the same way', app.includes("`${fmt(APP.approved || 0)} approved · ${APP.proposed || 0} proposed rows left out`"), true);
  // item 2: the architecture page pairs rows_in with fact_rows, and its gate box says "N held (gate + intake)"
  const A = py("import architecture_bridge as ab; d = ab.build(); print(json.dumps({k: d[k] for k in ('rows_in', 'fact_rows', 'dictionary_rows', 'store_rows', 'holds_gate', 'holds_intake')}))");
  eq('2. 2,204 file rows pair with 21,712 facts admitted (not the 22,388 intake rows)', [F.filesRows, F.factRows], [A.rows_in, A.fact_rows]);
  eq('2. ...which are 2,204 and 21,712', [A.rows_in, A.fact_rows], [2204, 21712]);
  eq('2. facts + dictionary rows are the store\'s rows', [F.factRows + F.dictRows, F.tall, A.dictionary_rows], [A.store_rows, A.store_rows, F.dictRows]);
  eq('2. the intake count (22,388) is not the facts: it holds the dictionary rows and the refused file twice', [F.intake, F.intake - F.factRows > F.dictRows], [22388, true]);
  const arch = fs.readFileSync(path.join(UX, 'architecture_app.html'), 'utf8'); eq('2. the original gate box reads "n held (gate + intake)"', arch.includes('held (${D.holds_gate} gate + ${D.holds_intake} intake)'), true);
  eq('2. the gate box line', [S.heldSplit(F), S.heldLine(F)], [`${A.holds_gate} gate + ${A.holds_intake} intake`, `${A.holds_gate + A.holds_intake} held (${A.holds_gate} gate + ${A.holds_intake} intake)`]);
  eq('2. 10 gate + 3 intake', S.heldSplit(F), '10 gate + 3 intake');
  // item 3: "X counts for A but not for B", for every drilled cell, from the markdown's own lists
  const T = S.twoFacts(data.two), cl = (n, k) => S.sameClause(T.customers.find(c => c.short === n), k);
  eq('3. Birch under Sales', cl('Birch', 'sales'), 'Birch counts for Support but not for Sales');
  eq('3. Birch under Support', cl('Birch', 'support'), 'Birch counts for Support but not for Sales');
  eq('3. Cobalt under Sales', cl('Cobalt', 'sales'), 'Cobalt counts for Sales but not for Support');
  eq('3. Cobalt under Support', cl('Cobalt', 'support'), 'Cobalt counts for Sales but not for Support');
  eq('3. Aster, Dune and Elm agree under both, so there is no clause', ['Aster', 'Dune', 'Elm'].flatMap(n => ['sales', 'support'].map(k => cl(n, k))), Array(6).fill(null));
  // item 6: repeats are cells beyond the first that a tall row fills
  const C = {member: ['payer', 'sex', 'dob', 'zip'], all: ['payer', 'sex', 'dob', 'zip', 'svc_from', 'bill_kind', 'billing_name', 'billed_total', 'paid_total', 'paid_date']};
  const R6 = data.expl.reshape, rf = (g, cols, d) => S.reshapeFacts(R6, g, cols, d);
  eq('6. one row per claim, member columns, as of 2025-04-05: 6 repeats', rf('claim', C.member, '2025-04-05').copies, 6);
  eq('6. one row per version, every column, ever: 15 repeats', rf('version', C.all, null).copies, 15);
  // the same counts worked out here from the rows: a member row fills every claim's cell, a claim's own payer row fills one
  { const rows = R6.rows, mem = a => rows.filter(r => r.entity === R6.member && r.attr === a).length;
    const claims3 = S.reshapeFacts(R6, 'claim', C.member, '2025-04-05').rows.length;
    eq('6. a member fact (sex, dob, zip) is one tall row filling one cell on each of the 3 claims: 2 repeats each = 6', [['sex', 'dob', 'zip'].map(mem), claims3, ['sex', 'dob', 'zip'].length * (claims3 - 1)], [[1, 1, 1], 3, 6]);
    const nVer = R6.versions.length; eq('6. version/every column/ever: 6 versions; sex, dob, zip, 3 member rows x 5 repeats = 15', [nVer, 3 * (nVer - 1)], [6, 15]); }
  // item 4: Paid belongs to Finance in Studio's LAYER_IDS; the star reads the owner from a copy of that list
  const st = fs.readFileSync(path.join(UX, 'studio.html'), 'utf8'), lid = new Function('return ' + st.slice(st.indexOf('const LAYER_IDS = ') + 18, st.indexOf('};', st.indexOf('const LAYER_IDS = ')) + 1))();
  const starSrc = fs.readFileSync(path.join(__dirname, 'entries/scene-star.js'), 'utf8'), mine = new Function('return ' + starSrc.slice(starSrc.indexOf('const LAYER_IDS = ') + 18, starSrc.indexOf('};', starSrc.indexOf('const LAYER_IDS = ')) + 1))();
  eq('4. Studio puts paid in the Finance layer', [lid.fin.includes('paid'), lid.care.includes('paid')], [true, false]);
  eq('4. the star\'s copy of the list is Studio\'s (every id it lists is in the same layer there)', Object.keys(mine).every(k => mine[k].every(id => lid[k].includes(id))), true);
  eq('4. the star no longer says Paid is the Care layer\'s', [/owned by the Care layer/.test(starSrc), /owned by the \$\{OWNER\.paid\}/.test(starSrc)], [false, true]);
  // item 5: a block never spans two categories, so every kind in the key shows
  { const bad = []; for (const tag of S.TAGS) for (const table of [false, true]) for (const per of [100, 1000]) { const R = S.runs(F, tag, table), cells = S.cells(R, per);
      const seen = new Set(cells.map(c => c.k)), rowsIn = cells.reduce((a, c) => a + c.n, 0), perKind = {}; cells.forEach(c => { perKind[c.k] = (perKind[c.k] || 0) + c.n; });
      if (R.key.some(e => !seen.has(e.k)) || rowsIn !== R.total || cells.some(c => c.n > per) || R.key.some(e => perKind[e.k] !== e.n)) bad.push([tag, table, per]); }
    eq('5. at 100 and 1000 per block, every kind in the key has a block and the blocks add to every row (all tags, both stages)', bad, []);
    const R = S.runs(F, 'approval', false), c1 = S.cells(R, 100), kinds = k => c1.filter(c => c.k === k).length;
    eq('5. by gate result at 100 per block: held, repeats and refused each show (10, 40, 441 rows)', [kinds('held') >= 1, kinds('unchanged') >= 1, kinds('refused') >= 1, R.key.map(e => [e.k, e.n])], [true, true, true, [['admitted', 21897], ['unchanged', 40], ['held', 10], ['refused', 441]]]);
    eq('5. the key says the block count differs from N/100', /never mixes two kinds of row/.test(S.cellNote(R, 100, S.runs(F, 'approval', true))), true); }
  // items 7 and 8: refusals whose fix fits (the hybrid jumps to the furthest step; same-total fixes both pieces at once), and a Sales-only crosstab is not refused over the hidden default cell
  global.HYBRIDS.length = 0; require('./entries/scene-hybrid.js'); require('./entries/scene-same-total.js');
  const hy = HYBRIDS.find(h => h.id === 'scene-hybrid'), sm = HYBRIDS.find(h => h.id === 'scene-same-total'), apply = (r, f) => (f.fix.set || [f.fix]).reduce((a, z) => HK.set(a, z.path, z.value), r);
  const mk = (h, spec) => { let r = h.recipe; h.slots.forEach((sl, i) => { r = HK.set(r, sl.path, spec.split('|')[i]); }); return r; };
  for (const [h, spec] of [[hy, 'members|or|on|all'], [hy, 'members|or|off|payer'], [hy, 'atoms|and|off|all'], [sm, 'tiles|sales|down|aster:support']]) { const r = mk(h, spec), f = h.fits(r, HK); eq(`7. ${spec} is refused, and its fix fits`, [!!f, f && !h.fits(apply(r, f), HK)], [true, true]); }
  eq('7. hybrid members|or|on|all: one jump, to the measure', apply(mk(hy, 'members|or|on|all'), hy.fits(mk(hy, 'members|or|on|all'), HK)).run.upto, 'measure');
  eq('7. hybrid members|or|off|payer: one jump, to the guard (the furthest step any piece needs is the guard)', apply(mk(hy, 'members|or|off|payer'), hy.fits(mk(hy, 'members|or|off|payer'), HK)).run.upto, 'guard');
  eq('8. a Sales-only crosstab with the default drill cell fits', sm.fits(mk(sm, 'crosstab|sales|down|cobalt:support'), HK), null);
  eq('8. ...but at the drill stage the hidden cell is still refused', !!sm.fits(mk(sm, 'drill|sales|down|cobalt:support'), HK), true); }

console.log('7. Slices and their trees (modules/forks/rows/log.csv and semantic-layer/ux/rows/process, read here with a plain CSV split)');
{ global.HYBRIDS.length = 0; require('./entries/scene-forest.js');
  const fo = HYBRIDS.find(h => h.id === 'scene-forest'), P = JSON.parse(cp.execFileSync('python3', ['-c', `import json,sys; sys.path.insert(0,'${__dirname}'); import build; print(json.dumps(build.process_data()))`], {maxBuffer: 1 << 26}).toString());
  const F = fo.facts(P);
  // the log, parsed without build.py: a quoted field may hold commas, never a newline
  const cells = l => { const out = []; let cur = '', q = false; for (let i = 0; i < l.length; i++) { const c = l[i]; if (q) { if (c === '"' && l[i + 1] === '"') { cur += '"'; i++; } else if (c === '"') q = false; else cur += c; } else if (c === '"') q = true; else if (c === ',') { out.push(cur); cur = ''; } else cur += c; } out.push(cur); return out; };
  const rows = fs.readFileSync(path.join(ROOT, 'modules/forks/rows/log.csv'), 'utf8').trim().split('\n').slice(1).map(cells).filter(r => r[2].startsWith('fork:'));
  const lanes = cells.length && fs.readFileSync(path.join(UX, 'rows/process/slices.csv'), 'utf8').trim().split('\n').slice(1).map(cells).map(r => r[0]);
  const decs = new Set(rows.filter(r => lanes.includes(r[1])).map(r => r[2].split('/')[0])), last = {};
  rows.filter(r => r[2].includes('/') && r[3] === 'verdict' && decs.has(r[2].split('/')[0])).forEach(r => { last[r[2]] = r[4]; });
  const opts = new Set(rows.filter(r => r[2].includes('/') && decs.has(r[2].split('/')[0])).map(r => r[2]));
  const count = v => [...opts].filter(o => (last[o] || 'open') === v).length;
  eq('every slice row names a writer in the log, and every writer has a slice row', [lanes.every(l => rows.some(r => r[1] === l)), F.lanes.length], [true, lanes.length]);
  eq('decisions and options', [F.decs.length, F.opts], [decs.size, opts.size]);
  eq('taken, saved, kept as data, dropped, still open', [F.chosen, F.saved, F.data, F.dropped, F.open], [count('chosen'), count('saved'), count('data'), count('dropped'), count('open')]);
  eq('every wait quotes its option\'s revisit_if exactly', F.waits.map(w => w.quoted), P.waits.map(() => true));
  eq('the waits are ready: each named slice merged after the road was saved', F.waits.map(w => w.ready), P.waits.map(() => true));
  eq('four decisions changed road; three by our human\'s pick', [F.backs.length, F.backs.filter(d => d.back.by === 'person').length], [4, 3]);
  const A = P.ahead;
  eq('lookahead: the studio and groovy trees, with walked nodes and late finds', [A.trees.map(x => x.tree), A.trees.every(x => x.nodes.some(n => n.walked) && x.late > 0)], [['groovy', 'studio'], true]);
  eq('lookahead: every link quotes a find exactly and names a slice', A.links.map(l => !!l.found && lanes.includes(l.lane)), A.links.map(() => true));
  { const kinds = fs.readFileSync(path.join(UX, 'rows/process/kinds.csv'), 'utf8').trim().split('\n').slice(1).map(cells);
    eq('kinds: every slice has exactly one kind, and every kind row names a slice or a lookahead tree', [lanes.every(l => kinds.filter(k => k[0] === l).length === 1), kinds.every(k => lanes.includes(k[0]) || /^terrain:(groovy|studio)$/.test(k[0]))], [true, true]); }
  eq('the finding states these counts', [`${F.decs.length} decision trees`, `${F.opts} options`, `${F.chosen} taken`, `${F.saved} saved`, `${F.data} kept as data`, `${F.dropped} dropped`].every(t => fo.finding.includes(t)), true); }

console.log(fail ? `\n${fail} of ${n} checks failed` : `\nall ${n} scene checks match the originals`);
process.exit(fail ? 1 : 0);
