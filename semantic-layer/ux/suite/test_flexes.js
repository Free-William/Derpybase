// Studio leads with its flexes (Will, 2027-01-01): the panel on the left like Tableau (rows/rules.csv panel_side,
// Look › Panel on the right), the trace opening on something stronger than bars (rows/traceopen.csv: pull back, summary),
// and whether the semantic layers that are on connect (rows/bridges.csv; takes in rows/layertakes.csv: map, list).
// Called from test_suite.js; also alone: node test_flexes.js
module.exports = async function (p, ok, go, settle, errs) {
  await go('?ds=wd-year'); await p.evaluate(() => { ['suite.side', 'suite.trace.open', 'suite.layers.take'].forEach(k => localStorage.removeItem(k)); }); await go('?ds=wd-year'); await settle(900);
  // ---- F-01: the panel sits on the left and the view has the rest; the menu swaps it and remembers
  const s0 = await p.evaluate(() => { const pr = document.querySelector('#panel').getBoundingClientRect(), v = document.querySelector('#stage').getBoundingClientRect(); return { side: document.body.dataset.side, pl: Math.round(pr.left), gap: Math.round(v.left - pr.right) }; });
  ok(s0.side === 'left' && s0.pl === 0 && Math.abs(s0.gap) <= 2, 'F-01a the panel opens on the left, the view right beside it (' + JSON.stringify(s0) + ')');
  ok(await p.evaluate(() => { const L = document.querySelector('#pane-fields .layers'), f = document.querySelector('#pane-fields'); return !!L && L.getBoundingClientRect().top - f.getBoundingClientRect().top < 160; }), 'F-01b the semantic layers sit near the top of the left panel');
  await p.evaluate(() => { const it = [...document.querySelectorAll('#menubar .mitem')].find(b => /Panel on the right/.test(b.textContent)); it.click(); }); await settle(500);
  const s1 = await p.evaluate(() => ({ side: document.body.dataset.side, pr: Math.round(innerWidth - document.querySelector('#panel').getBoundingClientRect().right), stored: localStorage.getItem('suite.side') }));
  ok(s1.side === 'right' && s1.pr === 0 && s1.stored === 'right', 'F-01c Look › Panel on the right moves it and remembers (' + JSON.stringify(s1) + ')');
  await go('?ds=wd-year&side=left'); await settle(400);
  ok(await p.evaluate(() => document.body.dataset.side === 'left'), 'F-01d &side=left on the address wins over the remembered side');
  await p.evaluate(() => localStorage.removeItem('suite.side'));

  // ---- F-02: the trace opens by pulling back from the robot to every robot, the tape beside the view, not over the panel
  await go('?ds=gw-member&trace=GW006210'); await settle(3500);
  const t0 = await p.evaluate(() => { const tr = document.querySelector('#trace').getBoundingClientRect(), pn = document.querySelector('#panel').getBoundingClientRect(), v = document.querySelector('#view').getBoundingClientRect();
    return { ds: SUITE_APP.st.ds, viz: SUITE_APP.st.viz, ring: !!document.querySelector('#view .trfocus circle'), label: (document.querySelector('#view .trfocus text') || {}).textContent || '', overPanel: tr.left < pn.right, overView: tr.left < v.right - 2, vb: document.querySelector('#view').getAttribute('viewBox') }; });
  ok(t0.ds === 'gw-suspects' && t0.viz === 'scatter', 'F-02a the view behind the tape is every robot by what happened on their road (' + t0.ds + ', ' + t0.viz + ')');
  ok(t0.ring && /Rivet Copperfield.*#\d+ of \d+/.test(t0.label), 'F-02b the traced robot is ringed and ranked (' + t0.label + ')');
  ok(!t0.overPanel && !t0.overView, 'F-02c the tape covers neither the panel nor the view');
  ok(/^0 0 /.test(t0.vb), 'F-02d the camera ends on the whole view (' + t0.vb + ')');
  // the camera starts close: sample the viewBox right after the pull back begins
  await go('?ds=gw-member&trace=GW006210&open=pullback'); 
  const zoomed = await p.evaluate(() => new Promise(res => { let seen = false; const t = setInterval(() => { const v = document.querySelector('#view'), vb = v && v.getAttribute('viewBox'); if (vb && v.classList.contains('camera')) { const w = +vb.split(' ')[2]; seen = seen || w < 400; } }, 30); setTimeout(() => { clearInterval(t); res(seen); }, 5000); }));
  ok(zoomed, 'F-02e the camera starts close on the robot and pulls back');
  // ---- F-03: the other opening is a summary dashboard of just this robot, the tape kept open
  await p.evaluate(() => { [...document.querySelectorAll('#trace .tropenb')].find(b => /Summary/.test(b.textContent)).click(); }); await settle(3000);
  const t1 = await p.evaluate(() => ({ dash: !!(SUITE_APP.st.ext.dash && SUITE_APP.st.ext.dash.on), sheets: (SUITE_APP.st.ext.dash || { sheets: [] }).sheets.length, tape: !!document.querySelector('#trace'), stored: localStorage.getItem('suite.trace.open') }));
  ok(t1.dash && t1.sheets >= 4 && t1.tape && /summary/.test(t1.stored), 'F-03 Summary opens a dashboard of just this robot with the tape still open (' + JSON.stringify(t1) + ')');
  await p.evaluate(() => localStorage.removeItem('suite.trace.open'));
  await go('?ds=gw-member&trace=GW006210&open=none'); await settle(2500);
  ok(await p.evaluate(() => SUITE_APP.st.ds === 'gw-member' && !!document.querySelector('#trace')), 'F-03b &open=none keeps the view as it was');

  // ---- F-06: the pane can be moved, shrunk to a tab and closed, and the view takes the room back each time
  await p.evaluate(() => { ['suite.trace.dock', 'suite.trace.pos'].forEach(k => localStorage.removeItem(k)); });
  await go('?ds=gw-member&trace=GW006210&open=none'); await settle(2500);
  const hb = await p.locator('#trace .trhead .trtitle').boundingBox();
  await p.mouse.move(hb.x + 40, hb.y + 10); await p.mouse.down(); await p.mouse.move(hb.x - 300, hb.y + 200, { steps: 10 }); await p.mouse.up(); await settle(900);
  const fl = await p.evaluate(() => { const t = document.querySelector('#trace'), r = t.getBoundingClientRect(); return { float: t.classList.contains('dock-float'), x: Math.round(r.left), bottom: Math.round(r.bottom), stage: Math.round(document.querySelector('#stage').getBoundingClientRect().right), stored: localStorage.getItem('suite.trace.dock'), resize: getComputedStyle(t).resize }; });
  ok(fl.float && fl.stage === 1440 && /float/.test(fl.stored) && fl.resize === 'both' && fl.bottom <= 900, 'F-06a dragging the header pops the pane out where it is dropped, resizable, inside the window; the view gets its full width (' + JSON.stringify(fl) + ')');
  await p.click('#trace .trshrink'); await settle(600);
  const mn = await p.evaluate(() => { const t = document.querySelector('#trace'); return { min: t.classList.contains('dock-min'), w: Math.round(t.getBoundingClientRect().width), name: (t.querySelector('.trminname') || {}).textContent, stage: Math.round(document.querySelector('#stage').getBoundingClientRect().right) }; });
  ok(mn.min && mn.w <= 48 && /Rivet/.test(mn.name) && mn.stage >= 1380, 'F-06b Shrink leaves a slim tab with the robot\'s name and gives the view the room (' + JSON.stringify(mn) + ')');
  await p.click('#trace .trmintab'); await settle(600);
  ok(await p.evaluate(() => document.querySelector('#trace').classList.contains('dock-side')), 'F-06c pressing the tab docks the pane again');
  await p.click('#trace .trx'); await settle(500);
  ok(await p.evaluate(() => !document.querySelector('#trace') && Math.round(document.querySelector('#stage').getBoundingClientRect().right) === 1440), 'F-06d × closes it and the view takes the whole width');
  await p.evaluate(() => { ['suite.trace.dock', 'suite.trace.pos'].forEach(k => localStorage.removeItem(k)); });

  // ---- F-04: which layers connect: a hub per shared field, a broken ring round a layer alone, badges on the chips
  await go('?ds=wd-year&layers=gearwell,co2,groovy'); await settle(1500);
  const m = await p.evaluate(() => ({ hubs: document.querySelectorAll('.lymap .lyhub').length, hubText: (document.querySelector('.lymap .lyelab') || {}).textContent || '', lines: document.querySelectorAll('.lymap path.lyline').length, lone: [...document.querySelectorAll('.lymap .lynode.lone .lynlab')].map(t => t.textContent), yes: document.querySelectorAll('.lychip.on .lylink.yes').length, no: document.querySelectorAll('.lychip.on .lylink.no').length, could: [...document.querySelectorAll('.lychip:not(.on) .lylink.could')].map(i => i.parentNode.querySelector('span').textContent) }));
  ok(m.hubs === 1 && /calendar/.test(m.hubText) && m.lines === 3, 'F-04a the map draws the calendar-year hub joining three layers (' + JSON.stringify(m) + ')');
  ok(m.lone.length === 1 && /Groovy/.test(m.lone[0]) && m.no === 1 && m.yes === 3, 'F-04b Groovy, which shares nothing, stands alone with a broken ring and a ⊘ badge');
  ok(m.could.some(x => /Cedar Valley/.test(x)), 'F-04c a layer that is off but would link says so on its chip (' + m.could.join(', ') + ')');
  await p.evaluate(() => { [...document.querySelectorAll('.lytake')].find(b => /List/.test(b.textContent)).click(); }); await settle(300);
  ok(await p.evaluate(() => !document.querySelector('.lymap') && [...document.querySelectorAll('.lymeet:not(.sr) .lybridge')].some(s => /stands alone|shares no field/.test(s.textContent)) && [...document.querySelectorAll('.lymeet .lybridge')].some(s => /meet on calendar year/.test(s.textContent))), 'F-04d the List take says the same in words');
  await p.evaluate(() => localStorage.removeItem('suite.layers.take'));
  // ---- F-05: reduced motion: no flow animation, no camera
  await p.emulateMedia({ reducedMotion: 'reduce' }); await go('?ds=wd-year&layers=gearwell'); await settle(800);
  ok(await p.evaluate(() => { const f = document.querySelector('.lymap .lyflow'); return !f || getComputedStyle(f).animationName === 'none'; }), 'F-05 reduced motion: the flow lines hold still');
  await p.emulateMedia({ reducedMotion: 'no-preference' });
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
