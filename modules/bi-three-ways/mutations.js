// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Known-bad copies of the page: each breaks one promise the page makes, and test_three_ways.js must catch every one.
//   node mutations.js OUT      (OUT from: python3 three_ways.py build OUT)
const fs = require('fs'), os = require('os'), path = require('path'), {execFileSync} = require('child_process');
const {run} = require('./test_three_ways.js');
const HERE = __dirname, FLOW_ROWS = path.join(HERE, '..', 'bi-plugin', 'core', 'flow_rows.js');

const M = [
  ['lane 1 claims "draws as itself" without the file holding it', 'app', `&& lv === 'native' && sheet.mark === v.engine;`, `&& lv === 'native';`],
  ['plugin state fields named with the aggregation (not found)', 'app', "o[tb ? `ATTR(${b} state)` : `${b} state`]", "o[ys[i] + ' state']"],
  ['box plot reads the summary cell instead of claim rows', 'app', `Fr.rowsOf = (m, v) => C.filter(`, `Fr.rowsOf = (m, v) => [].filter(`],
  ['flows drop month-only dates again', 'flow', "`${m[1]}-${m[2]}-${m[3] || '01'}`", "(m[3] ? `${m[1]}-${m[2]}-${m[3]}` : null)"],
  ['month-only note goes silent', 'flow', 'if (monthly) notes.push(', 'if (false) notes.push('],
  ['hybrids and flows squeezed into a narrow lane', 'app', `classList.toggle('wide', v.family !== 'chart')`, `classList.toggle('wide', false)`],
  ['gather counters stop short', 'app', `\${n ? D.gather.statements : 0}`, `\${n ? D.gather.statements - 1 : 0}`],
  ['a caption proposal shown without the old name', 'app', '${esc(nc)} <s>${esc(was)}</s>', '${esc(nc)}'],
  ['a download link to a file that is not there', 'app', 'href="downloads/${encodeURIComponent(file)}"', 'href="download/${encodeURIComponent(file)}"'],
  ['the theme rows ignored', 'app', `root.style.setProperty('--' + v, val)`, `void v`],
];

(async () => {
  const out = process.argv[2] || path.join(HERE, 'out');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'tw-mut-'));
  let caught = 0;
  for (const [name, where, from, to] of M) {
    const src = where === 'app' ? path.join(HERE, 'app.js') : FLOW_ROWS;
    const text = fs.readFileSync(src, 'utf8');
    const n = text.split(from).length - 1;
    if (n !== 1) { console.log(`STALE   ${name}: anchor found ${n} times`); continue; }
    const bad = path.join(tmp, path.basename(src));
    fs.writeFileSync(bad, text.replace(from, to));
    const html = path.join(tmp, 'page.html');
    execFileSync('python3', [path.join(HERE, 'make_page.py'), out], {env: Object.assign({}, process.env,
      {TW_DEST: html, [where === 'app' ? 'TW_SRC_APP' : 'TW_SRC_FLOWROWS']: bad})});
    const {fails} = await run(out, html);
    if (fails.length) { caught++; console.log(`caught  ${name}  (${fails[0].slice(0, 90)})`); }
    else console.log(`MISSED  ${name}`);
  }
  console.log(`${caught}/${M.length} mutations caught`);
  process.exit(caught === M.length ? 0 : 1);
})();
