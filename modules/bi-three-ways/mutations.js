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
  ['held claims dropped instead of marked partial', 'app', 'if (r.held) { o.held++; return; }', 'if (r.held) { return; }'],
  ['Power BI loses the colour encoding (one line, not one per payer)', 'py', 'extra = {"Series": [(_pbi_dim(ir, s["color"]), True)]} if isd("color") else {}', 'extra = {}'],
  ['the workbook renames the team\'s calculations', 'py', 'twb, calcs = keep_calc_names(twb, dest, iir)', 'calcs = keep_calc_names(twb, dest, iir)[1]'],
  ['the workbook addresses tables by the team\'s Postgres names', 'py', '"tableau_table": "[%s#csv]" % rel, "file": rel + ".csv"}', '"tableau_table": "[heronwood].[%s]" % rel}'],
  ['the caption counts held rows as settled', 'app', '`${NF.format(C.length - h)} settled', '`${NF.format(C.length)} settled'],
  ['the theme rows ignored', 'app', `root.style.setProperty('--' + v, val)`, `void v`],
];

(async () => {
  const out = process.argv[2] || path.join(HERE, 'out');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'tw-mut-'));
  let caught = 0;
  for (const [name, where, from, to] of M) {
    const src = where === 'app' ? path.join(HERE, 'app.js') : where === 'py' ? path.join(HERE, 'three_ways.py') : FLOW_ROWS;
    const text = fs.readFileSync(src, 'utf8');
    const n = text.split(from).length - 1;
    if (n !== 1) { console.log(`STALE   ${name}: anchor found ${n} times`); continue; }
    let fails, dir = out;
    const html = path.join(tmp, 'page.html');
    if (where === 'py') {
      // the builder finds its neighbours from its own path, so it is broken in place for one build and put back
      dir = path.join(tmp, 'out');
      try { fs.writeFileSync(src, text.replace(from, to)); execFileSync('python3', [src, 'build', dir], {stdio: 'ignore'}); }
      finally { fs.writeFileSync(src, text); }
      execFileSync('python3', [path.join(HERE, 'make_page.py'), dir], {env: Object.assign({}, process.env, {TW_DEST: html})});
    } else {
      const bad = path.join(tmp, path.basename(src));
      fs.writeFileSync(bad, text.replace(from, to));
      execFileSync('python3', [path.join(HERE, 'make_page.py'), out], {env: Object.assign({}, process.env,
        {TW_DEST: html, [where === 'app' ? 'TW_SRC_APP' : 'TW_SRC_FLOWROWS']: bad})});
    }
    ({fails} = await run(dir, html));
    if (fails.length) { caught++; console.log(`caught  ${name}  (${fails[0].slice(0, 90)})`); }
    else console.log(`MISSED  ${name}`);
  }
  console.log(`${caught}/${M.length} mutations caught`);
  process.exit(caught === M.length ? 0 : 1);
})();
