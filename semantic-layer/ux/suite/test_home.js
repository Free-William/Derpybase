// Studio home (Will 12-30: "start at a page that gives us access to everything"; Studio's menus hide, the UX navigates).
// Rows: rows/homesections.csv, rows/homecards.csv, rows/hometakes.csv; layers come from rows/layers*.csv.
// Called from test_suite.js; also alone: node test_home.js
module.exports = async function (p, ok, go, settle, errs) {
  // ---- H-01: a bare address opens the home; an address with a view of its own does not
  await go(''); await p.evaluate(() => { localStorage.removeItem('suite.home.take'); }); await go(''); await settle(1500);
  const h0 = await p.evaluate(() => ({ open: !!document.querySelector('#home'), take: SUITE_HOME.state().take, secs: [...document.querySelectorAll('#home .hmsec')].map(s => s.dataset.sec), cards: document.querySelectorAll('#home .hmcard').length, view: document.querySelectorAll('#view .mk, #view path').length > 0 }));
  ok(h0.open && h0.take === 'board', 'H-01a a bare address opens Studio home as a start page');
  ok(['closer', 'layers', 'inside', 'tools', 'elsewhere'].every(s => h0.secs.indexOf(s) >= 0), 'H-01b it has every section the rows name (' + h0.secs.join(', ') + ')');
  ok(h0.view, 'H-01c the view is painted underneath, ready the moment home closes');
  await go('?ds=wd-year'); await settle(800);
  ok(await p.evaluate(() => !document.querySelector('#home') && !!document.querySelector('#vhead .hmhome')), 'H-01d an address with a dataset opens that view, with ⌂ beside the title');

  // ---- H-02: every layer has a door, and every door points somewhere real
  await go('?home=1'); await settle(1200);
  const doors = await p.evaluate(() => {
    const L = SUITE_LAYERS.all().map(l => l.id), cs = SUITE_HOME.sections().map(s => SUITE_HOME.cards(s.id)).flat();
    const ids = cs.filter(c => /^layer-/.test(c.id) || /layers=/.test(c.go)).map(c => (/layers=([^&]+)/.exec(c.go) || [])[1]).map(decodeURIComponent);
    const bad = cs.filter(c => { const g = String(c.go); if (g.startsWith('do:')) return !(g === 'do:close' || g === 'do:own' || SUITE_ACTIONS.DO[g.slice(3)]); if (g.startsWith('link:')) return false; const q = new URLSearchParams(g.slice(1)), ds = q.get('ds'); return ds && !SUITE.byId('datasets', ds) || (!ds && !q.get('spinout')); }).map(c => c.id);
    return { missing: L.filter(l => ids.join(',').split(',').indexOf(l) < 0), bad, n: cs.length };
  });
  ok(doors.missing.length === 0, 'H-02a every semantic layer has a door (' + doors.missing.join(', ') + ' missing)');
  ok(doors.bad.length === 0 && doors.n > 20, 'H-02b all ' + doors.n + ' doors open a real dataset, action or page (' + doors.bad.join(', ') + ' broken)');
  const tabs = await p.evaluate(() => { const c = document.querySelector('#home .hmcard[data-id="layer-gearwell"]'); return c ? [...c.querySelectorAll('.hmtab')].map(t => [getComputedStyle(t).borderTopColor, !!t.querySelector('u')]) : []; });
  ok(tabs.length >= 5 && tabs.every(t => t[1]) && tabs.every(t => t[0] !== 'rgba(0, 0, 0, 0)'), 'H-02c a layer door shows its tables with source on top and grain below (' + tabs.length + ')');

  // ---- H-03: the quest log take keeps the view visible beside it and folds sections
  await p.click('#home .hmtake:nth-child(2)'); await settle(500);
  const q = await p.evaluate(() => { const r = document.querySelector('#home').getBoundingClientRect(), v = document.querySelector('#view').getBoundingClientRect(); return { take: SUITE_HOME.state().take, w: Math.round(r.width), free: Math.round(r.left - v.left), shown: document.querySelectorAll('#home .hmcard').length, open: SUITE_HOME.state().open }; });
  ok(q.take === 'quest' && q.w <= 420 && q.free > 700, 'H-03a quest log is a narrow log on the right (' + q.w + 'px) with ' + q.free + 'px of view beside it');
  ok(q.open === 'closer' && q.shown === 3, 'H-03b it opens on Look closer, the other sections folded (' + q.shown + ' doors shown)');
  await p.click('#home .hmsec[data-sec="inside"] .hmsech'); await settle(300);
  ok(await p.evaluate(() => SUITE_HOME.state().open === 'inside' && document.querySelectorAll('#home .hmcard').length >= 5), 'H-03c a section header unfolds that section');

  // ---- H-04: Esc closes, ⌂ brings it back, the take is remembered
  await p.keyboard.press('Escape'); await settle(300);
  ok(await p.evaluate(() => !document.querySelector('#home')), 'H-04a Esc closes home');
  await p.click('#vhead .hmhome'); await settle(400);
  ok(await p.evaluate(() => !!document.querySelector('#home.take-quest')), 'H-04b ⌂ reopens it in the take last chosen');
  await p.keyboard.press('Escape'); await settle(200);

  // ---- H-05: a door goes where it says: Rewind a suspicious robot opens the trace
  await go('?home=1&hometake=board'); await settle(1200);
  await Promise.all([p.waitForNavigation(), p.click('#home .hmcard[data-id="rewind"]')]); await settle(3500);
  ok(await p.evaluate(() => !document.querySelector('#home') && SUITE_TRACE.state().m === 'Rivet Copperfield (NG-239)'), 'H-05 the Rewind door opens the trace on that robot, no home in the way');

  // ---- H-06: the session's Derpish collects every step said, copyable as text
  await go('?ds=wd-year&viz=bar'); await settle(1200);
  const derp = await p.evaluate(async () => { const P = SUITE.R.derpish && Object.keys(SUITE.R.derpish.programs || {}); return P ? P.slice(0, 2) : []; });
  if (derp.length) {
    for (let i = 0; i < 1; i++) { await p.locator('#view .mk').first().click({ button: 'right', force: true }); await settle(250); const it = p.locator('.ctx .citem', { hasText: 'Keep only' }).first(); if (await it.count()) await it.click(); else await p.keyboard.press('Escape'); await settle(400); }
    const ss = await p.evaluate(() => ({ n: SUITE_ACTIONS.session().length, ui: (document.querySelector('.dsession summary') || {}).textContent || '' }));
    ok(ss.n >= 1 && /session in Derpish/.test(ss.ui), 'H-06 the session in Derpish keeps every step said (' + ss.ui + ')');
  } else ok(false, 'H-06 Derpish programs are in the rows');

  // ---- H-07: reduced motion: no entrance animation on doors
  await p.emulateMedia({ reducedMotion: 'reduce' }); await go('?home=1'); await settle(800);
  ok(await p.evaluate(() => getComputedStyle(document.querySelector('#home .hmcard')).animationName === 'none'), 'H-07 reduced motion: doors appear without animating');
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
