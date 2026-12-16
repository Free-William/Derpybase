// Run alone with node test_relatedattr.js or as part of test_suite.js.
module.exports = async function (p, ok) {
  await p.goto('file://' + require('path').resolve(__dirname, 'suite.html') + '?ds=gb-grades');
  const result = await p.evaluate(() => {
    const s = SUITE_SEM, d = 'gb-grades', r = SUITE.D[d].find(v => v.short_name === 'GBES');
    const matches = s.base('gb-attendance').filter(v => v.short_name === r.short_name);
    function probe() {
      const x = { d, lod: {} };
      const read = (field, row = r, fn = 'RELATEDATTR') => {
        const c = s.compile(fn + '("gb-attendance", "' + field + '")', d);
        if (c.err) throw Error(c.err);
        return s.ev(c.ast, row, x);
      };
      return [read('level', r, 'RELATED'), read('level'), read('category'), read('level', {short_name: 'absent'}),
        read('tardies', r, 'RELATED'), read('tardies')];
    }
    const before = localStorage.getItem('suite.ctx');
    try {
      localStorage.removeItem('suite.ctx');
      const direct = probe();
      localStorage.setItem('suite.ctx', JSON.stringify({grandbend:'gb_students'}));
      return { direct, via: probe(), count: matches.length, sum: matches.reduce((a,v) => a + v.tardies, 0) };
    } finally {
      if (before == null) localStorage.removeItem('suite.ctx');
      else localStorage.setItem('suite.ctx', before);
    }
  });
  for (const path of ['direct', 'via']) {
    const [ordinary, level, category, absent, total, differing] = result[path];
    ok(result.count > 1 && level === 'Elementary' && ordinary === null, path + ' repeated school level resolves once independently of RELATED');
    ok(category === null && absent === null && differing === null, path + ' conflicting or absent attributes stay blank');
    ok(total === result.sum && total > 0, path + ' RELATED still totals attendance once per school');
  }
};
if (require.main === module) (async () => {
  const b = await require('playwright').chromium.launch();
  try { await module.exports(await b.newPage(), require('assert').ok); }
  finally { await b.close(); }
})();
