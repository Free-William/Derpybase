// SPDX-License-Identifier: Apache-2.0
// Browser checks for the built journeys.html (node test_journeys_page.js; needs Playwright with Chromium).
// The page reads its config from the objects the kernel admitted; the Objects button opens the suite's objects view,
// hosted; reduced motion starts paused; the bar's button is readable; the viz stays on screen, also on a phone.
// Exit code is the number of failures.
const { chromium } = require('playwright');
const path = require('path');
const U = 'file://' + path.resolve(__dirname, 'journeys.html');

(async () => {
  let fails = 0;
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } }), p = await ctx.newPage(), errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto(U + '?paused'); await p.waitForTimeout(500);

  // JP-01: the page's zones, ways in, colour values and KPI words are the objects' (one source)
  const cf = await p.evaluate(() => {
    const X = SUITE_OBJ.X, c = FLOW.cfg, of = k => X.order.filter(e => e.startsWith(k + ':'));
    return { zones: c.zones.map(z => 'zone:' + z.id + '=' + z.label).join(), objZones: of('zone').map(e => e + '=' + X.one(e, 'label')).join(),
      ways: c.zoneRing.cats.map(x => x.v + x.col).join(), objWays: of('cat').filter(e => e.startsWith('cat:channel/')).map(e => X.one(e, 'value') + X.one(e, 'color')).join(),
      modes: c.colorModes.map(m => m.id).join(), objModes: of('colormode').map(e => e.slice(10)).join(),
      kpi: [...document.querySelectorAll('.dfv-kpi, [class*=kpi]')].map(e => e.textContent).join(' '), rc: SUITE_OBJ.receipt };
  });
  ok(cf.zones === cf.objZones && cf.ways === cf.objWays && cf.modes === cf.objModes,
    'JP-01 the zones (' + cf.zones.split(',').length + '), the ways in and their colours, and the colour modes are drawn from the objects');
  ok(/admitted, 0 held/.test(cf.rc.dictionary) && /admitted, 0 held/.test(cf.rc.objects) && cf.rc.readback === 'equal' && cf.rc.gate.length === 0,
    'JP-02 the page carries the kernel receipt: dictionary ' + cf.rc.dictionary + '; objects ' + cf.rc.objects + '; read back ' + cf.rc.readback);

  // JP-03: the Objects button opens the suite's objects view, hosted, on the viz's own objects; Esc closes it
  await p.click('#objs'); await p.waitForTimeout(300);
  const ov = await p.evaluate(() => {
    const d = document.getElementById('objdlg'); if (!d) return null;
    const kinds = [...d.querySelectorAll('.okind')].map(k => k.textContent.trim());
    return { hosted: d.classList.contains('hosted'), sub: d.querySelector('.osub').textContent, kinds, at: (d.querySelector('.odetail') || {}).dataset?.e,
      conns: [...d.querySelectorAll('.odetail .oconnb')].map(x => x.dataset.conn), bg: getComputedStyle(d.querySelector('.dbox')).backgroundColor };
  });
  ok(ov && ov.hosted && /338|\d+ objects/.test(ov.sub) && ov.kinds.some(k => /Zone/.test(k)) && ov.kinds.some(k => /Field/.test(k)) && ov.at === 'zone:door' && ov.conns.length > 0,
    'JP-03 Objects opens the suite\'s objects view, hosted (' + (ov && ov.sub.trim().slice(0, 60)) + '), on zone:door with its connections ' + (ov && ov.conns.join(', ')));
  // walk a backward name: a band contains its zones; a stage has stage_zones
  const walk = await p.evaluate(() => ({ band: SUITE_OBJ.X.follow('band:er', 'contains'), stage: SUITE_OBJ.X.follow('stage:ward', 'stage_zones'), way: SUITE_OBJ.X.follow('zone:amb', 'ways_in') }));
  ok(walk.band.includes('zone:door') && walk.stage.join() === 'zone:icu,zone:ward' && walk.way.length === 2,
    'JP-04 connections walk both ways: band:er contains ' + walk.band.length + ' zones, stage:ward has ' + walk.stage.join(' and ') + ', zone:amb is where ' + walk.way.join(' and ') + ' enter');
  await p.keyboard.press('Escape'); await p.waitForTimeout(100);
  ok(await p.evaluate(() => !document.getElementById('objdlg')), 'JP-05 Esc closes the objects view');

  // JP-06: the viz is on screen and drawn; the Objects button's words are readable (contrast at least 4.5)
  const vis = await p.evaluate(() => {
    const cv = document.querySelector('#flow canvas'), r = cv.getBoundingClientRect(), btn = document.getElementById('objs'), cs = getComputedStyle(btn);
    const rgb = s => s.match(/\d+/g).slice(0, 3).map(Number), L = c => { const [r, g, b] = c.map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
    const a = L(rgb(cs.color)), bb = L(rgb(cs.backgroundColor));
    return { w: r.width, h: r.height, top: r.top, contrast: (Math.max(a, bb) + .05) / (Math.min(a, bb) + .05) };
  });
  ok(vis.w > 600 && vis.h > 300 && vis.top < 400 && vis.contrast >= 4.5, 'JP-06 the map is on screen (' + Math.round(vis.w) + 'x' + Math.round(vis.h) + ' at ' + Math.round(vis.top) + 'px) and the Objects button reads at ' + vis.contrast.toFixed(1) + ':1');
  ok(errs.length === 0, 'JP-07 no page errors' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));

  // JP-08: reduced motion: the loop starts paused, and the objects view's buttons drop their transition
  const rm = await b.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' }), q = await rm.newPage(), e2 = [];
  q.on('pageerror', e => e2.push(e.message));
  await q.goto(U); await q.waitForTimeout(400);
  const r2 = await q.evaluate(() => { const u0 = FLOW.state.u; return new Promise(res => setTimeout(() => { SUITE_OBJVIEW.open('zone:wait'); const c = document.querySelector('#objdlg .oconnb');
    res({ playing: FLOW.state.playing, still: FLOW.state.u === u0, tr: c ? getComputedStyle(c).transitionDuration : '0s' }); }, 400)); });
  ok(!r2.playing && r2.still && /^0s/.test(r2.tr) && e2.length === 0, 'JP-08 with reduced motion the loop starts paused and stays still, and the objects view does not animate');

  // JP-09: on a phone the map turns and stays on screen; the Objects button still fits
  const ph = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }), m = await ph.newPage(), e3 = [];
  m.on('pageerror', e => e3.push(e.message));
  await m.goto(U + '?paused'); await m.waitForTimeout(500);
  const r3 = await m.evaluate(() => { const cv = document.querySelector('#flow canvas').getBoundingClientRect(), bt = document.getElementById('objs').getBoundingClientRect();
    return { w: cv.width, h: cv.height, layout: FLOW.layout(), btnIn: bt.right <= innerWidth + 1 && bt.width > 30 }; });
  ok(r3.w > 300 && r3.h > 400 && r3.btnIn && e3.length === 0, 'JP-09 on a phone the map is ' + Math.round(r3.w) + 'x' + Math.round(r3.h) + ' (layout ' + r3.layout + ') and the Objects button fits');

  // JP-10: the journeys as a dataset in the Studio suite: its best views draw with no page errors, and it says it is synthetic
  const SU = 'file://' + path.resolve(__dirname, '..', 'suite', 'suite.html');
  const sp = await ctx.newPage(), e4 = [];
  sp.on('pageerror', e => e4.push(e.message));
  await sp.goto(SU + '?ds=journeys-steps'); await sp.waitForTimeout(700);
  const views = await sp.evaluate(() => SUITE.fits('journeys-steps').map(v => v.id));
  const drawn = [];
  for (const v of views.slice(0, 5)) {
    await sp.goto(SU + '?ds=journeys-steps&viz=' + v); await sp.waitForTimeout(500);
    drawn.push([v, await sp.evaluate(() => document.querySelectorAll('#view .mk').length)]);
  }
  const meta = await sp.evaluate(() => { const d = SUITE.R.datasets.find(x => x.id === 'journeys-steps'), f = SUITE.R.fields.filter(x => x.dataset === 'journeys-steps');
    return { kind: d.kind, n: d.n, title: d.title, fields: f.length, synth: f.every(x => String(x.synthetic) === '1'), rows: SUITE_DATA['journeys-steps'].rows.length }; });
  ok(e4.length === 0 && drawn.length >= 3 && drawn.every(([, n]) => n > 0) && meta.kind === 'synthetic' && meta.synth && meta.rows > 5000,
    'JP-10 the suite loads journeys-steps (' + meta.rows + ' steps, ' + meta.fields + ' fields, all synthetic, kind ' + meta.kind + '); its first views draw: ' + drawn.map(([v, n]) => v + ' ' + n).join(', ') + (e4.length ? ' errors: ' + e4.slice(0, 2).join(' | ') : ''));

  await b.close();
  console.log(fails ? fails + ' FAILED' : 'ALL PASS');
  process.exit(fails);
})();
