// Level two: the menus every object gets, as a snapshot, so a change to how items() reads behaviours can be checked
// against what the page offered before. node menus_snapshot.js out.json [--full]   (writes a digest per menu, or every item)
// Also used by test_objs.js (OBJS2-02) through module.exports.collect(page, settle).
const path = require('path'), fs = require('fs');
const SU = 'file://' + path.resolve(__dirname, '..', '..', 'semantic-layer', 'ux', 'suite') + '/suite.html';
async function collect(p, settle) {
  const out = {};
  await p.goto(SU); await settle(300);
  const kept = await p.evaluate(() => { const o = JSON.stringify(Object.assign({}, localStorage)); localStorage.clear(); return o; });   /* a fresh browser: no habits, no own fields */
  const combos = await (async () => { await p.goto(SU); await settle(400); return p.evaluate(() => SUITE.R.datasets.filter(d => !d.hidden).flatMap(d => SUITE.fits(d.id).slice(0, 2).map(v => [d.id, v.id]))); })();
  for (const [ds, viz] of combos) {
    await p.goto(SU + `?ds=${ds}&viz=${viz}`); await settle(350);
    Object.assign(out, await p.evaluate(k => {
      const AC = SUITE_ACTIONS, st = SUITE_APP.st, o = {};
      const snap = its => its.map(i => [i.id, i.label, i.group, i.score, i.order].join('|')).concat((its.grey || []).map(i => ['grey', i.id, i.label, i.grey].join('|')));
      const take = (name, on, c) => { try { o[k + '|' + st.mode + '|' + name] = snap(AC.items(on, c, true)); } catch (e) { o[k + '|' + st.mode + '|' + name] = ['ERR ' + e.message]; } };
      const marks = [...document.querySelectorAll('#view .mk')].filter(n => n.__info).slice(0, 3);
      for (const mode of ['use', 'edit']) {
        st.mode = mode;
        take('canvas', 'canvas', {});
        SUITE.fieldsOf(st.ds).forEach(f => take('field:' + f.field, 'field', { field: f.field }));
        Object.keys(st.enc).forEach(s => take('shelf:' + s, 'shelf', { slot: s }));
        if (mode === 'use') marks.forEach((n, i) => take('mark:' + i, 'mark', { info: n.__info, node: n }));
        ['File', 'Data', 'View'].forEach(m => take('menu:' + m, 'menu', { menu: m }));
      }
      st.mode = 'use'; return o;
    }, ds + '/' + viz));
  }
  // a live function on the view brings its own behaviours
  await p.goto(SU + '?ds=world&viz=scatter'); await settle(350);
  Object.assign(out, await p.evaluate(() => { const AC = SUITE_ACTIONS; AC.DO.refavg && AC.DO.refavg({}); const snap = its => its.map(i => [i.id, i.label, i.group, i.score, i.order].join('|')).concat((its.grey || []).map(i => ['grey', i.id, i.label, i.grey].join('|')));
    const mk = [...document.querySelectorAll('#view .mk')].filter(n => n.__info)[0]; return { 'fn|canvas': snap(AC.items('canvas', {}, true)), 'fn|mark': mk ? snap(AC.items('mark', { info: mk.__info, node: mk }, true)) : [] }; }));
  await p.evaluate(k => { localStorage.clear(); Object.entries(JSON.parse(k)).forEach(([a, b]) => localStorage.setItem(a, b)); }, kept);
  return out;
}
const digest = o => Object.fromEntries(Object.keys(o).sort().map(k => [k, require('crypto').createHash('sha1').update(JSON.stringify(o[k])).digest('hex').slice(0, 12)]));
module.exports = { collect, digest };
if (require.main === module) (async () => {
  const { chromium } = require('playwright'); const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const o = await collect(p, n => p.waitForTimeout(n)); fs.writeFileSync(process.argv[2], JSON.stringify(process.argv[3] === '--full' ? o : digest(o), null, 0));
  console.log(Object.keys(o).length + ' menus, ' + Object.values(o).reduce((s, x) => s + x.length, 0) + ' items'); await b.close();
})();
