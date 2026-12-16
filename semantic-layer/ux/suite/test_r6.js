// BEAST round 6 (real Windows Chrome + PowerPoint): overlays and crosstab options belong to each sheet; exported text neither overlaps nor leaves the picture.
// Called from test_suite.js; also runs alone: node test_r6.js
module.exports = async function (p, ok, go, settle, errs) {
  // ---- R6-01: overlays are part of a sheet; tiles, slides, the whole-dashboard image and the pptx pictures carry them
  await go('?ds=world&viz=bar');
  await p.evaluate(() => { const DO = SUITE_ACTIONS.DO; DO.labels({}); DO.refavg({}); DO.dashstart({}); });   // sheet 1: bar with labels and an average line
  await p.evaluate(() => { SUITE_ACTIONS.DO.dashnew({}); SUITE_APP.setViz('scatter', {}, true); }); await settle(400);
  await p.evaluate(() => { const DO = SUITE_ACTIONS.DO; DO.cluster({}); DO.trend({}); }); await settle(300);   // sheet 2: scatter with clusters and a trend line
  const base = await p.evaluate(() => (SUITE_DASH.sync(), SUITE_DASH.state()).sheets.map(s => s.viz + ':' + (s.ov ? s.ov.list.map(o => o.t).join('+') : '')));
  ok(base.join('|') === 'bar:labels+avg|scatter:cluster+trend', 'R6-01a each sheet stores its own overlays (' + base.join(' | ') + ')');
  const kinds = '.ovline,.ovval,.ovcent,.ovtrend';
  const tile = await p.evaluate(() => [...document.querySelectorAll('#tiles .tile svg')].map(s => s.querySelectorAll('g.ov .ovline,g.ov .ovval').length));
  ok(tile.length === 1 && tile[0] > 0, 'R6-01b the bar sheet keeps its labels and average line as a tile on screen (' + tile.join(',') + ')');
  await p.evaluate(() => SUITE_ACTIONS.DO.dashnew({})); await settle(400);   // a third sheet must not take them away
  const tile3 = await p.evaluate(() => [...document.querySelectorAll('#tiles .tile svg')].map(s => [s.querySelectorAll('g.ov .ovline').length, s.querySelectorAll('g.ov .ovval').length, s.querySelectorAll('g.ov .ovcent').length, s.querySelectorAll('g.ov .ovtrend').length].join('/')));
  ok(tile3.length === 2 && /^1\/[1-9]\d*\/0\/0$/.test(tile3[0]) && /^0\/0\/[1-9]\d*\/1$/.test(tile3[1]), 'R6-01c after a third sheet both tiles still show their overlays (line/values/centres/trend: ' + tile3.join(' ') + ')');
  const ex = await p.evaluate(async () => {
    const sl = SUITE_DASHPLUS.sheets().map(x => ({ ov: x.svg.querySelectorAll('g.ov').length, line: x.svg.querySelectorAll('.ovline').length, val: x.svg.querySelectorAll('.ovval').length, cent: x.svg.querySelectorAll('.ovcent').length, trend: x.svg.querySelectorAll('.ovtrend').length, fills: [...new Set([...SUITE_VIEWS.styled(x.svg).querySelectorAll('circle.mk,.mk')].map(n => n.style.fill))].length, centFill: (() => { const c = SUITE_VIEWS.styled(x.svg).querySelector('[style*="stroke-width:1.5"]'); return c ? c.getAttribute('style') : ''; })() }));
    const comp = SUITE_DASHPLUS.composite().text, u8 = await SUITE_DASHPLUS.pptxBytes(), files = SUITE_PPTX.unzip(u8).filter(f => /media\/image\d+\.png$/.test(f.name));
    // decode each slide picture and count the cluster colours and the dark average-line pixels (a PNG of the styled svg)
    const px = [];
    for (const f of files) { const bm = await createImageBitmap(new Blob([f.data], { type: 'image/png' })), cv = document.createElement('canvas'); cv.width = bm.width; cv.height = bm.height; const g = cv.getContext('2d'); g.drawImage(bm, 0, 0); const d = g.getImageData(0, 0, cv.width, cv.height).data; const near = (r, gg, b, R, G, B) => Math.abs(r - R) < 12 && Math.abs(gg - G) < 12 && Math.abs(b - B) < 12; let org = 0, sky = 0, pink = 0; for (let i = 0; i < d.length; i += 4) { if (near(d[i], d[i + 1], d[i + 2], 230, 159, 0)) org++; else if (near(d[i], d[i + 1], d[i + 2], 86, 180, 233)) sky++; else if (near(d[i], d[i + 1], d[i + 2], 204, 121, 167)) pink++; } px.push({ org, sky, pink, w: bm.width }); }
    return { sl, comp: { line: (comp.match(/stroke-dasharray:6(px)?[, ]+4/g) || []).length, cl: /#E69F00|rgb\(230, 159, 0\)/i.test(comp) }, px, n: files.length };
  });
  ok(ex.sl[0].ov === 1 && ex.sl[0].line === 1 && ex.sl[0].val > 0 && ex.sl[1].cent > 0 && ex.sl[1].trend === 1, 'R6-01d slideSvg of each sheet holds its overlays (' + JSON.stringify(ex.sl.map(s => [s.line, s.val, s.cent, s.trend])) + ')');
  ok(ex.comp.line >= 1 && ex.comp.cl, 'R6-01e the whole-dashboard image holds the average line and the cluster colours (' + ex.comp.line + ' dashed lines)');
  ok(ex.n === 3 && ex.px[1].org + ex.px[1].sky + ex.px[1].pink > 200, 'R6-01f the pptx slide pictures carry the clusters in colour (' + ex.px.map(x => x.org + '/' + x.sky + '/' + x.pink).join(' ') + ')');
  // undo and the address carry them
  const sv = await p.evaluate(() => { SUITE_DASH.sync(); const s = JSON.parse(JSON.stringify(SUITE_VIEWS.state())); return s.ext.dash.sheets.map(x => !!x.ov); });
  ok(sv[0] && sv[1] && !sv[2], 'R6-01g the saved state (undo, save, ?s=) holds each sheet’s overlays (' + sv.join(',') + ')');
  await p.evaluate(() => SUITE_ACTIONS.DO.dashactive({ sheet: 0 })); await settle(300);
  ok(await p.locator('#view g.ov .ovline').count() === 1 && await p.locator('#view g.ov .ovval').count() > 0, 'R6-01h switching to the bar sheet gives it back its labels and line on the main view');
  await p.evaluate(() => SUITE_ACTIONS.DO.ovtoggle({ t: 'avg' })); await settle(200);
  ok(await p.locator('#view g.ov .ovline').count() === 0 && await p.evaluate(() => SUITE_DASH.state().sheets[1].ov.list.some(o => o.t === 'cluster')), 'R6-01i turning an overlay off applies to the active sheet only');
  await p.keyboard.press('Control+z'); await settle(200);
  ok(await p.locator('#view g.ov .ovline').count() === 1, 'R6-01j undo brings the average line back');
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
