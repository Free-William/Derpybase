// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Known-bad copies of the writers and the page. Each one must make a test fail: test_twin.js for the write-backs,
// test_your_layer.js (with check_saved.py) for everything else. Run after the tests pass:
//   node mutations.js OUT
const fs = require('fs'), path = require('path'), os = require('os'), {spawnSync} = require('child_process');
const OUT = path.resolve(process.argv[2] || 'out'), HERE = __dirname;
const M = [
  ['writers', 'a description loses its bold "Caveat:" run', "HEADS = ['How to use', 'Caveat',", "HEADS = ['How to use',", 'twin'],
  ['writers', 'fields in a folder keep the old order', "fo[2].filter(x => x[1] === 'field').sort((a, b) => key(a) - key(b))", "fo[2].filter(x => x[1] === 'field')", 'twin'],
  ['writers', 'a duplicate caption is written', "if (cap in caps) {", "if (false) {", 'twin'],
  ['writers', 'Desktop would put sum back on refresh', "'= User')", "'= Automatic')", 'twin'],
  ['writers', 'a hide on a field a sheet uses is written', "w.hidden === true && !byname[n].hidden && used.has(n)", "false", 'twin'],
  ['writers', 'the dashboard leaves out its last sheet', "dash.sheets.forEach((name, i) => {", "dash.sheets.slice(0, -1).forEach((name, i) => {", 'page'],
  ['writers', 'unchosen worksheets stay in the workbook', "if (!keep.has(w.getAttribute('name'))) wss.removeChild(w);", "void w;", 'page'],
  ['writers', 'sheet zones overlap', "const x2 = P + Math.round((sx + sw) * W)", "const x2 = P + Math.round((sx + sw * 1.4) * W)", 'page'],
  ['writers', 'every visual stays on the Power BI page', "if (!keep.has(vid)) return;", "if (!keep.has(vid)) { out[k] = v; return; }", 'page'],
  ['writers', 'the zip says the wrong checksum', "h.setUint32(14, crc, true);", "h.setUint32(14, crc ^ 1, true);", 'page'],
  ['writers', 'the dashboard page does not open first', "pages.activePageName = page;", "", 'page'],
  ['app', '"take all" brings the hides along', "p.attr !== 'hidden' && p.attr !== 'suggested_name');\n    const g", "p.attr !== 'suggested_name');\n    const g", 'page'],
  ['app', 'tiles ignore the new captions', "return label('tableau', byS.tableau['field:' + n]); }", "return byS.tableau['field:' + n].team.caption || n; }", 'page'],
  ['app', 'Ctrl+Z does nothing', "$(e.shiftKey ? '#redo' : '#undo').click();", "void 0;", 'page'],
  ['app', 'the data source is saved without your changes', "return {name: T.file, data: r.text || T.tds,", "return {name: T.file, data: T.tds,", 'page'],
  ['app', 'Power BI saves the team model with the rows-inside partitions', "const base = Object.assign({}, PB.files, PB.demo);", "const base = Object.assign({}, PB.files);", 'page'],
  ['app', 'renames are written into Power BI names', "} else push([{subject: s, attr: 'suggested_name', value: v, origin: 'person'}]", "} else push([{subject: s, attr: 'description', value: v, origin: 'person'}]", 'page'],
  ['writers', 'Windows line ends are lost on save', "out[k] = (bom ? '\\ufeff' : '') + (nl === '\\n' ? out[k] : out[k].split('\\n').join(nl));", "out[k] = (bom ? '\\ufeff' : '') + out[k];", 'twin'],
  ['app', 'a bundle take overwrites your own edits', "r.attr === p.attr && r.origin === 'person');", "r.attr === p.attr && false);", 'page'],
  ['app', 'a drop from outside lands as a sheet', "if (!TILES.some(t => t.id === tid)) return;", "", 'page'],
  ['app', 'a measure gets a default total', ".filter(a => a !== 'summarize' || !String(s || $('#e-field').value).startsWith('measure:'))", "", 'page'],
  ['app', 'the workbook keeping a hidden field goes unsaid', "if (r.attr !== 'suggested_name' && !st.refused.has(k)) st.refusedWb.set(k, r.why);", "void k;", 'page'],
  ['app', 'the menu runs off the bottom', "Math.max(8, Math.min(innerHeight - mh - 8, y + mh > innerHeight - 8 ? y - mh : y))", "y", 'page'],
  ['writers', 'the dashboard carries the bare tab-order attribute 2026.3 refuses', "    db.setAttribute('name', title);", "    db.setAttribute('enable-sort-zone-taborder', 'true'); db.setAttribute('name', title);", 'page'],
];
const NODE_PATH = process.env.NODE_PATH;
const PY = process.env.YL_PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
// C118-F06c: fail fast if Playwright or Python is missing, instead of counting a runner crash as "caught"
try { require('playwright'); } catch (e) { console.error('ERROR: playwright is not loadable (set NODE_PATH): ' + e.message); process.exit(2); }
if (spawnSync(PY, ['--version'], {encoding: 'utf8'}).status !== 0) { console.error('ERROR: Python not runnable via ' + PY); process.exit(2); }
// Judged by mut_verdict.js: a FAIL line and a non-zero exit is a catch; a crash or a timeout is not. Both suites run
// first on the unmutated files through the same path and must pass, or nothing is judged (audit 3, Antigravity
// P1-15c: any non-zero exit used to count as caught).
const {verdict, why, baseline} = require(path.join(HERE, '..', '..', 'semantic-layer', 'ux', 'mut_verdict.js'));
let caught = 0;
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'yl-mut-'));
const runCase = (which, text, test, i) => {
  const bad = path.join(tmp, `${which}-${i}.js`);
  fs.writeFileSync(bad, text);
  const env = Object.assign({}, process.env, {NODE_PATH});
  let r;
  if (test === 'twin') {
    // the twin test loads writers.js from its own folder: run it against a copy of the folder with the broken file
    const dir = path.join(tmp, 'm' + i); fs.mkdirSync(dir);
    ['twin.py', 'your_layer.py', 'tiles.csv', 'layouts.csv', 'beyond.csv', 'become.csv', 'quick_paths.csv', 'test_twin.js'].forEach(f => {
      if (fs.existsSync(path.join(HERE, f))) fs.copyFileSync(path.join(HERE, f), path.join(dir, f));
    });
    fs.copyFileSync(bad, path.join(dir, 'writers.js'));
    // your_layer.py finds the other modules from its own place: point it home
    const yl = fs.readFileSync(path.join(dir, 'your_layer.py'), 'utf8').replace('HERE = os.path.dirname(os.path.abspath(__file__))', `HERE = ${JSON.stringify(HERE)}`);
    fs.writeFileSync(path.join(dir, 'your_layer.py'), yl);
    r = spawnSync('node', [path.join(dir, 'test_twin.js'), OUT, '8'], {env, encoding: 'utf8', timeout: 300000});
  } else {
    const dest = path.join(OUT, `mut_${i}.html`);
    const e2 = Object.assign({}, env, {YL_DEST: dest, ['YL_SRC_' + which.toUpperCase()]: bad});
    const mk = spawnSync(PY, [path.join(HERE, 'make_page.py'), OUT], {env: e2, encoding: 'utf8'});
    if (mk.status !== 0 || !fs.existsSync(dest)) return {status: 2, stderr: "ERROR make_page.py failed " + (mk.stderr || mk.stdout || "")};
    r = spawnSync('node', [path.join(HERE, 'test_your_layer.js'), OUT], {env: Object.assign({}, env, {YL_PAGE: `mut_${i}.html`}), encoding: 'utf8', timeout: 300000});
    if (fs.existsSync(dest)) fs.unlinkSync(dest);
  }
  return r;
};
for (const [which, test] of [['writers', 'twin'], ['app', 'page']]) {
  const no = baseline(runCase(which, fs.readFileSync(path.join(HERE, which + '.js'), 'utf8'), test, 'base-' + test));
  if (no) { console.log(`BASELINE ${test}: ${no}`); process.exit(2); }
}
M.forEach(([which, what, from, to, test], i) => {
  const src = fs.readFileSync(path.join(HERE, which + '.js'), 'utf8');
  const n = src.split(from).length - 1;
  if (n !== 1) { console.log(`STALE  ${i + 1}. ${what}: the text to break appears ${n} times`); return; }
  const r = runCase(which, src.replace(from, to), test, i), v = verdict(r);
  if (v === 'caught') caught++;
  console.log(`${v === 'caught' ? 'caught' : v === 'survived' ? 'MISSED' : v.toUpperCase()} ${i + 1}. ${what}  <- ${why(r)}`);
});
console.log(`\n${caught} of ${M.length} known-bad copies caught`);
process.exit(caught === M.length ? 0 : 1);
