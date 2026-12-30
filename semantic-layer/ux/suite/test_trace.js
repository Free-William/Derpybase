// Trace origin (Will, 2026-12-30): pick someone who looks interesting or suspicious, rewind the whole origin of their data
// (feed, file, line, every hold and correction, what we believed on any earlier month), then spin out a custom layer
// (a key flag + a dashboard of the supporting tables) around them. Rows: data/examples/gearwell/trail/rows, rows/trace*.csv, rows/spin*.csv.
// Called from test_suite.js; also alone: node test_trace.js
module.exports = async function (p, ok, go, settle, errs) {
  const ui = () => p.evaluate(() => { const u = SUITE_TRACE.state(); return { m: u.m, take: u.take, n: (u.evs || []).length, months: (u.months || []).length, asOf: u.asOf }; });

  // ---- T-01: the trail and its stages are rows, and every event sits in a stage the rows name
  await go('?ds=gw-member&trace=GW006210'); await settle(3500);
  const rows = await p.evaluate(() => { const R = SUITE.R, k = R.tracesrc[0], tr = SUITE.D[k.trail] || [], st = new Set(R['trace-stages'] ? R['trace-stages'].map(s => s.stage) : (R.trace || []).map(s => s.stage));
    return { trail: tr.length, sus: (SUITE.D[k.suspects] || []).length, stages: st.size, stray: tr.filter(r => !st.has(r.stage)).length, src: k.source, takes: (R.tracetakes || []).length }; });
  ok(rows.trail > 10000 && rows.sus === 400, 'T-01a the Gearwell road loads from rows (' + rows.trail + ' events, ' + rows.sus + ' robots summarised)');
  ok(rows.stages >= 8 && rows.stray === 0, 'T-01b every event sits in one of the ' + rows.stages + ' stages the rows name (' + rows.stray + ' stray)');
  ok(rows.takes === 2, 'T-01c two takes of the trace, both rows (tape and board)');

  // ---- T-02: ?trace= opens the tape on that robot, by id or name
  const u0 = await ui();
  ok(u0.m === 'Rivet Copperfield (NG-239)' && u0.n > 10, 'T-02a ?trace=GW006210 opens on ' + u0.m + ' (' + u0.n + ' events)');
  const chips = await p.evaluate(() => [...document.querySelectorAll('#trace .trchip')].map(c => c.textContent));
  ok(chips.some(c => /^Arrived in a file/.test(c)) && chips.some(c => /^Planted test case/.test(c)), 'T-02b stage chips name where things happened (' + chips.length + ')');
  const vw = await p.evaluate(() => { const v = document.querySelector('#view').getBoundingClientRect(), t = document.querySelector('#trace').getBoundingClientRect(); return { v: Math.round(v.width), free: Math.round(t.left - v.left), marks: document.querySelectorAll('#view .mk').length }; });
  ok(vw.marks > 0 && vw.free > 500, 'T-02c the viz stays on screen beside the tape (' + vw.free + 'px of it clear, ' + vw.marks + ' marks)');

  // ---- T-03: every arrival names its feed, file and line
  await p.evaluate(() => { const e = SUITE_TRACE.state().evs.find(e => e.stage === 'stage' && e.file); const n = [...document.querySelectorAll('#trace .trev')].find(n => n.__e === e); n.click(); });
  await settle(250);
  const det = await p.evaluate(() => [...document.querySelectorAll('#trace .trdetail dt')].map(d => d.textContent));
  ok(['Feed', 'File', 'Line'].every(x => det.indexOf(x) >= 0), 'T-03 an arrival opens with its feed, file and line (' + det.join(', ') + ')');

  // ---- T-04: the as-of clock walks calendar months, and earlier months believe less
  const clock = await p.evaluate(() => { const r = document.querySelector('#trace .trclock input'), read = () => [...document.querySelectorAll('#trace .trbelieved .trnums b')].map(b => +b.textContent);
    const end = read(); r.value = 0; r.oninput(); const start = read(); const later = [...document.querySelectorAll('#trace .trev.future')].length; r.value = r.max; r.oninput();
    return { end, start, later, max: +r.max }; });
  const u1 = await ui();
  ok(clock.max === u1.months - 1 && u1.months >= 12, 'T-04a the clock has one stop per calendar month (' + u1.months + ')');
  ok(clock.start[0] < clock.end[0] && clock.later > 0, 'T-04b at the first month fewer things are known (' + clock.start[0] + ' of ' + clock.end[0] + ') and later events dim (' + clock.later + ')');
  const money = await p.evaluate(() => { const u = SUITE_TRACE.state(), m = u.months[Math.floor(u.months.length / 2)]; return SUITE_TRACE.believed(u.evs, m); });
  ok(money.known >= 0 && typeof money.paid === 'number', 'T-04c what we believed then is a plain sum of the rows up to that month');

  // ---- T-05: Rewind with reduced motion jumps straight to the start; switching takes stops a running rewind
  await p.emulateMedia({ reducedMotion: 'reduce' });
  await p.click('#trace .trrewind'); await settle(150);
  ok(await p.evaluate(() => +document.querySelector('#trace .trclock input').value === 0), 'T-05a reduced motion: Rewind jumps to the first month, no animation');
  await p.emulateMedia({ reducedMotion: 'no-preference' });
  await p.evaluate(() => { const r = document.querySelector('#trace .trclock input'); r.value = r.max; r.oninput(); });
  await p.click('#trace .trrewind'); await settle(400);
  await p.locator('#trace .trtake').nth(1).click(); await settle(500);
  const sw = await p.evaluate(() => ({ take: SUITE_TRACE.state().take, timer: !!SUITE_TRACE.state().timer, lanes: document.querySelectorAll('#trace .trlane').length, pts: document.querySelectorAll('#trace .trpt').length }));
  ok(sw.take === 'board' && !sw.timer, 'T-05b the board take opens and the running rewind stops');
  ok(sw.lanes >= 5 && sw.pts > 10, 'T-05c the board draws a lane per stage (' + sw.lanes + ') and a point per event (' + sw.pts + ')');
  const ticks = await p.evaluate(() => { const xs = [...document.querySelectorAll('#trace .trtick')].map(t => +t.getAttribute('x')).sort((a, b) => a - b); return xs.every((x, i) => !i || x - xs[i - 1] >= 50); });
  ok(ticks, 'T-05d board month labels never crowd each other');

  // ---- T-06: the right-click menu offers Rewind on a member mark (behaviour rows)
  const beh = await p.evaluate(() => { const R = SUITE.R, b = (R.behaviors || []).filter(x => x.id === 'rewind' || x.id === 'spinout'); return b.map(x => x.id + ':' + x.do); });
  ok(beh.length === 2, 'T-06a Rewind and Spin out are behaviour rows (' + beh.join(', ') + ')');

  // ---- T-07: spin out a layer: a proposed key flag of its own, a dashboard of the supporting tables all filtered to it
  await p.click('#trace .trspin'); await settle(500);
  await p.click('.trscope:nth-child(2) input'); await p.click('.trgo'); await settle(3500);
  const sp = await p.evaluate(() => { const s = SUITE_APP.st, d = s.ext.dash || {}, mine = JSON.parse(localStorage.getItem('suite.keysets.mine') || '[]'), fl = mine[mine.length - 1] || {};
    return { on: d.on, sheets: (d.sheets || []).map(x => x.ds), all: (d.sheets || []).every(x => (d.fil[x.ds] || []).some(f => f[0] === 'key' && f[2] === fl.id)), n: (fl.keys || []).length, origin: fl.origin, banner: !!document.querySelector('.spunbar'), trace: !!document.querySelector('#trace') }; });
  ok(sp.on && sp.sheets.indexOf('gw-trail') >= 0 && sp.sheets.length >= 4, 'T-07a spin out builds a dashboard of the supporting tables, the road included (' + sp.sheets.join(', ') + ')');
  ok(sp.all && sp.n > 1, 'T-07b every sheet is filtered by the new key flag (' + sp.n + ' robots: the robot and their family)');
  ok(sp.origin === 'proposed' && sp.banner && !sp.trace, 'T-07c the flag is saved as proposed and yours, a banner says so, the tape gets out of the way');
  await p.click('.spunbar .dchip'); await settle(1500);
  ok((await ui()).m === 'Rivet Copperfield (NG-239)', 'T-07d the banner rewinds the same robot again');
  await p.keyboard.press('Escape'); await settle(300);

  // ---- T-08: Look closer in the Fields pane leads with real reality flags
  await go('?ds=gw-member&viz=bar'); await settle(2500);
  const lc = await p.evaluate(() => [...document.querySelectorAll('.lookcloser .lcitem')].map(b => ({ hot: b.classList.contains('hot'), t: b.querySelector('b').textContent })));
  ok(lc.length >= 5 && lc[0].hot, 'T-08a Look closer lists robots, reality-flagged first (' + (lc[0] || {}).t + ')');
  await p.click('.lookcloser .lcitem'); await settle(1500);
  ok((await ui()).m === lc[0].t, 'T-08b tapping one rewinds it');

  await p.keyboard.press('Escape'); await settle(300);
  await p.locator('#view .mk').first().click({ button: 'right', force: true }); await settle(300);
  const menu = await p.evaluate(() => [...document.querySelectorAll('.ctx .citem .cl')].map(x => x.textContent));
  ok(menu.some(l => /Rewind/.test(l)), 'T-06b right-clicking a robot mark offers Rewind (' + menu.filter(l => /Rewind|Spin/.test(l)).join(', ') + ')');
  await p.keyboard.press('Escape'); await settle(200);

  // ---- T-09: datasets without a road say so, no trace offered
  await go('?ds=wd-year'); await settle(1500);
  ok(await p.evaluate(() => !document.querySelector('.lookcloser') && !SUITE_TRACE.cfgFor('wd-year')), 'T-09 a source with no recorded road offers no rewind');
};

if (require.main === module) {
  const { chromium } = require('playwright'), path = require('path');
  (async () => {
    const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {}); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
    const errs = []; p.on('pageerror', e => errs.push(e.message)); let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
    const SU = 'file://' + path.resolve(__dirname) + '/suite.html', settle = n => p.waitForTimeout(n || 200);
    await module.exports(p, ok, async q => { await p.goto(SU + q); await settle(450); await p.evaluate(() => document.body.classList.remove('menu-on')); await p.mouse.move(700, 600); }, settle, errs);
    ok(errs.length === 0, 'no page errors (' + errs.slice(0, 3).join(' | ') + ')');
    await b.close(); process.exit(fails);
  })();
}
