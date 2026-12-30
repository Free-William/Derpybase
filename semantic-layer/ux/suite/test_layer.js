// The complete semantic layer on two rich sources (world data from Gapminder Fast Track + mledoze borders; Gearwell lite, synthetic):
// the network view, key flags (tall beside the star), the colour rule, the source band + grain tab + rich tooltip on objects.
// Called from test_suite.js; also alone: node test_layer.js
module.exports = async function (p, ok, go, settle, errs) {
  const st = () => p.evaluate(() => ({ ds: SUITE_APP.st.ds, viz: SUITE_APP.st.viz, enc: SUITE_APP.st.enc, filters: (SUITE_APP.st.filters || []).map(f => [f[0], f[1], f[2], Array.isArray(f[3]) ? f[3].length : f[3]]) }));
  const kept = () => p.evaluate(() => { const s = SUITE_APP.st, rows = window.SUITE.D[s.ds] || []; return [SUITE_FILTERS.apply(rows, (s.filters || []).filter(f => f.length !== 2)).length, rows.length]; });

  // ---- L-01: Studio opens on real data with depth (rows/rules.csv start_dataset)
  await go(''); await p.evaluate(() => { localStorage.clear(); sessionStorage.clear(); }); await go(''); await settle(1200);   /* a fresh visitor: nothing remembered */
  const s0 = await st(); ok(s0.ds === 'wd-year', 'L-01a Studio opens on the world year star (' + s0.ds + ')');
  const ticks = await p.evaluate(() => [...document.querySelectorAll('#view text')].map(t => t.textContent).filter(t => /^1,?9[6-9]\d$/.test(t)));
  ok(ticks.length > 0 && ticks.every(t => t.indexOf(',') < 0), 'L-01b years read as years on the time line (' + ticks.slice(0, 3).join(' ') + ')');

  // ---- L-02: the network view draws a link per pair (pairs listed both ways become one line) and colours by region
  await go('?ds=wd-borders&viz=network&enc=' + encodeURIComponent('from=country;to=neighbour;size=borders;color=region')); await settle(2500);
  const net = await p.evaluate(() => ({ links: document.querySelectorAll('#view .netlink').length, nodes: document.querySelectorAll('#view circle').length, legend: [...document.querySelectorAll('#view .lg text, #view text')].map(t => t.textContent).filter(t => /^(Asia|Europe|Africa|Americas)$/.test(t)).length }));
  ok(net.links > 250 && net.links <= 305, 'L-02a 610 border rows (each listed both ways) draw as about 305 links (' + net.links + ')');
  ok(net.nodes > 140 && net.nodes <= 184, 'L-02b every bordering country is a node (about 160 of 184 have a land border) (' + net.nodes + ')');
  ok(net.legend >= 4, 'L-02c the four regions are named');

  // ---- L-03: a key flag from the tall facts filters the year star by country (semi-join on the key)
  await go('?ds=wd-year&viz=line&flag=wd-women-top'); await settle(2500);
  const s3 = await st(), k3 = await kept();
  ok(s3.filters.some(f => f[0] === 'key' && f[2] === 'wd-women-top' && f[3] > 20 && f[3] < 60), 'L-03a ?flag= applies the key flag (' + JSON.stringify(s3.filters) + ')');
  ok(k3[0] > 0 && k3[0] < k3[1] / 2, 'L-03b the flag keeps only the flagged countries\' years (' + k3[0] + ' of ' + k3[1] + ')');
  ok(await p.locator('#pane-fields .kscard.on').count() === 1, 'L-03c the flag card shows as on');
  await p.locator('#pane-fields .kscard.on').click(); await settle(400);
  ok((await st()).filters.length === 0, 'L-03d pressing the card again takes the flag off');

  // ---- L-04: a flag reaches a table only through its key (gw-relative-hosp on months, from family rows)
  await go('?ds=gw-month&flag=gw-relative-hosp'); await settle(3000);
  const k4 = await kept(); ok(k4[0] > 0 && k4[0] < k4[1], 'L-04a a relative-in-hospital flag from family rows filters member months (' + k4[0] + ' of ' + k4[1] + ')');
  const c4 = (await st()).enc.color; ok(c4 !== 'member', 'L-04b an optional colour shelf never fills with 400 robots (rows/rules.csv colour_auto_max; got ' + c4 + ')');
  const sub = await p.evaluate(() => { const a = document.querySelector('#sub .synlink'); return { txt: document.querySelector('#sub').textContent, href: a && a.href }; });
  ok(/docs\/33-how-we-make-synthetic-data\.md$/.test(sub.href || '') && (sub.txt.match(/synthetic/gi) || []).length <= 2, 'L-04c synthetic data names itself once and links to how we make it');

  // ---- L-05: every object shows its source on top and its grain at the bottom, and a rich tooltip on hover
  await go('?ds=wd-year'); await settle(1500);
  const chips = await p.evaluate(() => [...document.querySelectorAll('#pane-fields .chip')].map(c => ({ band: !!c.querySelector('.srcband'), bg: (c.querySelector('.srcband') || {}).style ? c.querySelector('.srcband').style.background : '', grain: !!c.querySelector('.nub.grain') })));
  ok(chips.length > 10 && chips.every(c => c.band), 'L-05a every field has a source band on top (' + chips.length + ')');
  ok(chips.filter(c => c.bg).length > 10, 'L-05b the band carries the source colour from rows/origins.csv');
  ok(chips.filter(c => c.grain).length > 10, 'L-05c fields carry the grain tab at the bottom');
  await p.locator('#pane-fields .chip', { hasText: 'Women in parliament' }).first().hover(); await settle(800);
  const tip = await p.evaluate(() => { const t = document.querySelector('.ftip'); return t && { src: t.querySelector('.ftchip') && t.querySelector('.ftchip').textContent, svg: !!t.querySelector('svg.big'), from: (t.querySelector('.ftfrom') || {}).textContent, grain: (t.querySelector('.ftgr') || {}).textContent }; });
  ok(tip && /Gapminder/.test(tip.src) && tip.svg && /fasttrack/.test(tip.from) && /country/.test(tip.grain), 'L-05d the tooltip names source, lineage and grain, with a bigger graph (' + JSON.stringify(tip) + ')');
  await p.mouse.move(600, 500); await settle(200); ok(await p.locator('.ftip').count() === 0, 'L-05e the tooltip leaves with the pointer');
  await go('?ds=gw-month'); await settle(1500);
  ok(await p.evaluate(() => [...document.querySelectorAll('#pane-fields .chip .srcband')].every(b => b.classList.contains('synth'))), 'L-05f synthetic fields show a hatched band, not a badge on each');

  // ---- L-06: several semantic layers at once (rows/layers.csv), where they meet (rows/bridges.csv), side by side as one dashboard
  await go('?ds=wd-year&layers=gearwell'); await settle(2500);
  const ly = await p.evaluate(() => ({ chips: document.querySelectorAll('.lychip').length, on: [...document.querySelectorAll('.lychip.on')].map(c => c.textContent), tables: document.querySelectorAll('.lylayer .lytable').length, meet: [...document.querySelectorAll('.lybridge')].map(x => x.textContent), n: SUITE.R.layers.length }));
  ok(ly.chips === ly.n && ly.on.length === 2, 'L-06a every layer has a chip; ?layers= turns Gearwell on beside World (' + ly.on.join(' + ') + ')');
  ok(ly.tables === 7, 'L-06b the other layer shows its seven tables with their grain (' + ly.tables + ')');
  ok(ly.meet.length === 1 && /calendar year/.test(ly.meet[0]), 'L-06c the bridge row names where the layers meet (' + ly.meet.join('; ') + ')');
  await p.locator('.lyside').click(); await settle(3500);
  const dsh = await p.evaluate(() => { const d = SUITE_APP.st.ext.dash; return { on: d.on, ds: d.sheets.map(s => s.ds), layers: SUITE_APP.st.ext.layers }; });
  ok(dsh.on && dsh.ds.join() === 'wd-year,gw-year', 'L-06d Side by side opens one sheet per layer, each on its table that carries the bridge (' + dsh.ds.join(', ') + ')');
  ok(await p.evaluate(() => SUITE_DASH.targetField('wd-year', 'year', 'gw-year') === 'year'), 'L-06e a year picked on the World sheet reaches the Gearwell sheet');
  await p.locator('.lylayer .lytable', { hasText: 'hospital stays' }).click(); await settle(2500);
  const s6 = await st(); ok(s6.ds === 'gw-stays' && (await p.evaluate(() => SUITE_LAYERS.active())).join() === 'gearwell,world', 'L-06f a table of another layer opens with one press and both layers stay on');
  await p.locator('.lychip', { hasText: 'World in numbers' }).click(); await settle(800);
  ok((await p.evaluate(() => SUITE_LAYERS.active())).join() === 'gearwell', 'L-06g pressing a layer chip turns it off again');
  await go('?ds=wd-year&layers=gearwell&side=1'); await settle(3500);   // the entry page's "Two layers meet" link, after another visit
  const sd = await p.evaluate(() => { const d = SUITE_APP.st.ext.dash || {}; return { on: d.on, ds: (d.sheets || []).map(s => s.ds) }; });
  ok(sd.on && sd.ds.join() === 'wd-year,gw-year', 'L-06h a link with &side=1 opens the layers side by side, even after the address was rewritten (' + sd.ds.join(', ') + ')');
};
if (require.main === module) {
  const { chromium } = require('playwright'), path = require('path'); let fails = 0;
  (async () => {
    const b = await chromium.launch(), p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage(), errs = [];
    p.on('pageerror', e => errs.push(e.message)); const SU = 'file://' + path.resolve(__dirname) + '/suite.html', settle = n => p.waitForTimeout(n || 200);
    const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
    await module.exports(p, ok, async q => { await p.goto(SU + q); await settle(450); await p.evaluate(() => document.body.classList.remove('menu-on')); await p.mouse.move(700, 600); }, settle, errs);
    ok(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.join(' | ') : '')); await b.close(); process.exit(fails);
  })();
}
