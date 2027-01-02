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

  // ---- H-08: keyboard focus containment, shortcut gating, visible scroll, return, card memory, and Quest node retention (B41 K2+K5)
  const waitGone = () => p.waitForFunction(() => !document.querySelector('#home') && !document.querySelector('.home-shield'), null, { timeout: 1500 }).then(() => true, () => false);
  const focusCheck = () => p.evaluate(() => {
    const e = SUITE_HOME.state().el, f = document.activeElement;
    const r = f ? f.getBoundingClientRect() : { top: -1, bottom: -1, left: -1, right: -1, width: 0, height: 0 };
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    const inView = r.width > 0 && r.height > 0 && r.top >= 0 && r.bottom <= window.innerHeight && r.left >= 0 && r.right <= window.innerWidth;
    const hitEl = (cx >= 0 && cy >= 0 && cx <= window.innerWidth && cy <= window.innerHeight) ? document.elementFromPoint(cx, cy) : null;
    const hit = !!(hitEl && f && (f === hitEl || f.contains(hitEl)));
    const list = e ? [...e.querySelectorAll('button:not([disabled])')].filter(n => n.getClientRects().length > 0) : [];
    return {
      open: !!e, inside: !!(e && f && e.contains(f)), id: f && f.dataset ? f.dataset.id : '',
      isFirst: !!(list.length && f === list[0]), isLast: !!(list.length && f === list[list.length - 1]),
      onTake: !!(f && f.classList && f.classList.contains('hmtake') && f.classList.contains('on')),
      launcher: !!(f && f.classList && f.classList.contains('hmhome')),
      inView, hit, scroll: e ? Math.round(e.scrollTop) : 0,
      stageInert: !!document.getElementById('stage').inert, panelInert: !!document.getElementById('panel').inert,
      modal: e ? e.getAttribute('aria-modal') : null
    };
  });

  await go('?ds=world&viz=bar&look=desk&home=0&hometake=board'); await settle(600);
  await p.evaluate(() => { localStorage.removeItem('suite.home.lastCard'); });
  await p.locator('#vhead .hmhome').focus();
  await p.keyboard.press('Enter'); await settle(250);
  const kOpen = await focusCheck();
  await p.keyboard.press('Enter'); await settle(200);
  const kStay = await p.evaluate(() => { const e = SUITE_HOME.state().el; return !!e && e.contains(document.activeElement); });
  ok(kOpen.open && kOpen.inside && kOpen.onTake && kOpen.inView && kOpen.hit && kOpen.modal === 'true' && kOpen.stageInert && kOpen.panelInert && kStay, 'H-08a Board opens modal on selected take with inert background and ignores double-Enter close');

  await p.keyboard.press('Shift+Tab'); await settle(150);
  const kWrapR = await focusCheck();
  await p.keyboard.press('Tab'); await settle(150);
  const kWrapF = await focusCheck();
  ok(kWrapR.isLast && kWrapR.id === 'classic' && kWrapR.scroll > 0 && kWrapR.inView && kWrapR.hit && kWrapF.isFirst && kWrapF.onTake && kWrapF.inView && kWrapF.hit, 'H-08b Board wraps Shift+Tab and Tab inside the dialog with visible, hit-testable focus in both directions');

  await p.keyboard.press('Escape');
  const kEscImm = await focusCheck();
  const kEscGone = await waitGone();
  const kEscPost = await focusCheck();
  await go('?home=1&hometake=board'); await settle(600);
  const kUrlOpen = await p.evaluate(() => { const e = SUITE_HOME.state().el; return !!e && e.contains(document.activeElement); });
  await p.keyboard.press('Escape');
  const kUrlImm = await focusCheck();
  const kUrlGone = await waitGone();
  const kUrlPost = await focusCheck();
  ok(!kEscImm.open && kEscImm.launcher && !kEscImm.stageInert && !kEscImm.panelInert && kEscGone && kEscPost.launcher && kEscPost.hit && !kEscPost.stageInert && kUrlOpen && !kUrlImm.open && kUrlImm.launcher && !kUrlImm.stageInert && !kUrlImm.panelInert && kUrlGone && kUrlPost.launcher && kUrlPost.hit && !kUrlPost.stageInert, 'H-08c Escape clears inert and restores ⌂ keyboard focus immediately, then detaches #home + shield with hit-testable ⌂ (launcher + direct URL)');

  await p.evaluate(() => { localStorage.removeItem('suite.home.lastCard'); });
  await p.locator('#vhead .hmhome').focus();
  await p.keyboard.press('Enter'); await settle(200);
  await p.keyboard.press('Shift+Tab'); await settle(150);
  await p.keyboard.press('Escape'); await waitGone();
  await p.keyboard.press('Enter'); await settle(200);
  const kMem = await focusCheck();
  await p.keyboard.press('Escape'); await waitGone();
  await p.evaluate(() => { localStorage.setItem('suite.home.lastCard', JSON.stringify('missing-door-id')); });
  await p.keyboard.press('Enter'); await settle(200);
  const kFallback = await focusCheck();
  await p.keyboard.press('Escape'); await waitGone();
  await p.evaluate(() => { localStorage.removeItem('suite.home.lastCard'); });
  ok(kMem.id === 'classic' && kMem.scroll > 0 && kMem.inView && kMem.hit && kFallback.onTake && kFallback.inView && kFallback.hit, 'H-08d Board recalls offscreen last card visibly with hit-testable focus and falls back cleanly when absent');

  await go('?ds=world&viz=bar&look=desk&home=0&hometake=quest'); await settle(600);
  await p.locator('#vhead .hmhome').focus();
  await p.keyboard.press('Enter'); await settle(250);
  const q0 = await p.evaluate(() => { window.__b41H = document.activeElement; return { heading: document.activeElement.classList.contains('hmsech'), exp: document.activeElement.getAttribute('aria-expanded'), stageInert: !!document.getElementById('stage').inert, modal: document.querySelector('#home').getAttribute('aria-modal') }; });
  await p.keyboard.press('Enter'); await settle(150);
  const q1 = await p.evaluate(() => ({ same: document.activeElement === window.__b41H, exp: document.activeElement.getAttribute('aria-expanded') }));
  await p.locator('#home .hmtake[data-take="board"]').focus();
  await p.keyboard.press('Enter'); await settle(200);
  const q2b = await p.evaluate(() => ({ onBoard: document.activeElement.dataset.take === 'board' && document.activeElement.classList.contains('on'), stageInert: !!document.getElementById('stage').inert }));
  await p.keyboard.press('Escape');
  const qEscImm = await focusCheck();
  const qEscGone = await waitGone();
  ok(q0.heading && q0.exp === 'true' && !q0.stageInert && q0.modal !== 'true' && q1.same && q1.exp === 'false' && q2b.onBoard && q2b.stageInert && !qEscImm.open && qEscGone && qEscImm.launcher && !qEscImm.stageInert, 'H-08e Quest keeps workspace live and preserves heading node across toggles, take switch preserves focus, Esc returns to ⌂');

  await p.locator('#vhead .hmhome').focus();
  await p.keyboard.press('Enter'); await p.waitForTimeout(15);
  await p.keyboard.press('Escape'); await p.waitForTimeout(15);
  await p.keyboard.press('Enter'); await p.waitForTimeout(30);
  const kRapidMid = await p.evaluate(() => ({ count: document.querySelectorAll('#home').length, inside: !!(SUITE_HOME.state().el && SUITE_HOME.state().el.contains(document.activeElement)) }));
  await settle(250);
  const kRapid = await p.evaluate(() => ({ count: document.querySelectorAll('#home').length, inside: document.querySelector('#home').contains(document.activeElement) }));
  await p.keyboard.press('Escape');
  const kRapidImm = await focusCheck();
  const kRapidGone = await waitGone();
  ok(kRapidMid.count === 1 && kRapidMid.inside && kRapid.count === 1 && kRapid.inside && !kRapidImm.open && kRapidGone && !kRapidImm.stageInert && kRapidImm.launcher, 'H-08f rapid Enter/Escape/Enter leaves a single dialog and clean focus/inert state');

  // ---- H-08g: Board gates Studio shortcuts while open; shortcuts resume after Escape; do:own hands off; Quest stays live
  await go('?ds=world&viz=bar&look=desk&home=0&hometake=board'); await settle(600);
  await p.evaluate(() => { localStorage.removeItem('suite.home.lastCard'); document.body.classList.remove('menu-on'); });
  await p.locator('#vhead .hmhome').focus();
  await p.keyboard.press('Enter'); await settle(200);
  const g0 = await p.evaluate(() => ({ dlgs: document.querySelectorAll('[role="dialog"], .palette, #owndlg, .dcard, #chooser:not([hidden])').length }));
  let gatedOk = true;
  for (const key of ['/', 'Control+o', 'e', 'Control+k', 'Control+s', '?', 'd', 'Alt']) {
    await p.keyboard.press(key); await settle(120);
    const st = await p.evaluate(() => ({
      open: !!SUITE_HOME.state().el,
      inside: !!(SUITE_HOME.state().el && SUITE_HOME.state().el.contains(document.activeElement)),
      mode: SUITE_APP.st.mode,
      dlgs: document.querySelectorAll('[role="dialog"], .palette, #owndlg, .dcard, #chooser:not([hidden])').length,
      toast: document.getElementById('toast').classList.contains('in'),
      menu: document.body.classList.contains('menu-on')
    }));
    if (!st.open || !st.inside || st.mode !== 'use' || st.dlgs !== g0.dlgs || st.toast || st.menu) gatedOk = false;
  }
  await p.keyboard.press('Escape'); await waitGone();
  await p.keyboard.press('e'); await settle(120);
  const postE = await p.evaluate(() => SUITE_APP.st.mode);
  await p.keyboard.press('e'); await settle(120);
  await p.keyboard.press('/'); await settle(150);
  const postPal = await p.evaluate(() => !!document.querySelector('.palette'));
  await p.keyboard.press('Escape'); await settle(120);
  await p.keyboard.press('Control+o'); await settle(150);
  const postOwn = await p.evaluate(() => !!document.querySelector('#owndlg'));
  await p.keyboard.press('Escape'); await settle(120);
  await p.locator('#vhead .hmhome').focus();
  await p.keyboard.press('Enter'); await settle(180);
  await p.locator('#home .hmcard[data-id="own"]').focus();
  await p.keyboard.press('Enter'); await settle(180);
  const doOwn = await p.evaluate(() => ({ home: !!SUITE_HOME.state().el, owndlg: !!document.querySelector('#owndlg'), file: !!(document.activeElement && document.activeElement.classList.contains('ownfile')), stageInert: !!document.getElementById('stage').inert }));
  await p.keyboard.press('Escape'); await settle(120);
  await go('?ds=world&viz=bar&look=desk&home=0&hometake=quest'); await settle(600);
  await p.locator('#vhead .hmhome').focus();
  await p.keyboard.press('Enter'); await settle(180);
  await p.keyboard.press('e'); await settle(120);
  const qLive = await p.evaluate(() => ({ open: !!SUITE_HOME.state().el, mode: SUITE_APP.st.mode, stageInert: !!document.getElementById('stage').inert }));
  await p.keyboard.press('e'); await settle(100);
  await p.keyboard.press('Escape'); await waitGone();
  ok(gatedOk && postE === 'edit' && postPal && postOwn && !doOwn.home && doOwn.owndlg && doOwn.file && !doOwn.stageInert && qLive.open && qLive.mode === 'edit' && !qLive.stageInert, 'H-08g Board gates Studio shortcuts, restores them after Escape, preserves do:own handoff, and keeps Quest live');

  // ---- H-08h: fading Home shields covered Studio controls from click-through until removal, and reopen clears shield immediately
  await go('?ds=world&viz=bar&look=desk&home=0&hometake=board'); await settle(600);
  await p.evaluate(() => { localStorage.removeItem('suite.home.lastCard'); });
  let shieldOk = true;
  for (const take of ['board', 'quest']) {
    await p.locator('#vhead .hmhome').focus();
    await p.evaluate(t => SUITE_HOME.open(t), take); await settle(300);
    const mid = await p.evaluate(t => {
      const btn = document.querySelector('.dshead'), r = btn.getBoundingClientRect();
      const x = Math.round(r.x + r.width / 2), y = Math.round(r.y + r.height / 2);
      const beforeHome = !!document.elementFromPoint(x, y)?.closest('#home');
      document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }));
      const afterEl = document.elementFromPoint(x, y);
      const hitShield = !!(afterEl && afterEl.classList && afterEl.classList.contains('home-shield'));
      const hitDs = !!(afterEl && (afterEl === btn || btn.contains(afterEl)));
      if (afterEl) {
        afterEl.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true, clientX: x, clientY: y }));
        afterEl.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, clientX: x, clientY: y }));
      }
      const hm = document.querySelector('#vhead .hmhome'), hr = hm.getBoundingClientRect();
      const hmHit = document.elementFromPoint(Math.round(hr.x + hr.width / 2), Math.round(hr.y + hr.height / 2));
      return {
        beforeHome, hitShield, hitDs,
        open: !!SUITE_HOME.state().el,
        chooser: !!document.querySelector('#chooser:not([hidden])'),
        stageInert: !!document.getElementById('stage').inert,
        focusHm: !!(document.activeElement && document.activeElement.classList.contains('hmhome')),
        questHmFree: t === 'quest' ? !!(hmHit && (hmHit === hm || hm.contains(hmHit))) : true
      };
    }, take);
    const gone = await waitGone();
    const post = await p.evaluate(() => {
      const btn = document.querySelector('.dshead'), r = btn.getBoundingClientRect();
      const hit = document.elementFromPoint(Math.round(r.x + r.width / 2), Math.round(r.y + r.height / 2));
      return {
        dsHit: !!(hit && (hit === btn || btn.contains(hit))),
        shields: document.querySelectorAll('.home-shield').length,
        homes: document.querySelectorAll('#home').length
      };
    });
    let chooserWorks = false;
    if (mid.chooser) {
      await p.keyboard.press('Escape'); await settle(150);
    } else if (post.dsHit) {
      await p.click('.dshead'); await settle(150);
      chooserWorks = await p.evaluate(() => !!document.querySelector('#chooser:not([hidden])') && !!document.getElementById('stage').inert);
      await p.keyboard.press('Escape'); await settle(150);
    }
    if (!mid.beforeHome || !mid.hitShield || mid.hitDs || mid.open || mid.chooser || mid.stageInert || !mid.focusHm || !mid.questHmFree || !gone || !post.dsHit || post.shields !== 0 || post.homes !== 0 || !chooserWorks) shieldOk = false;
  }
  await p.locator('#vhead .hmhome').focus();
  await p.evaluate(() => SUITE_HOME.open('board')); await settle(180);
  const reopenClear = await p.evaluate(() => {
    document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }));
    const hadShield = document.querySelectorAll('.home-shield').length === 1;
    SUITE_HOME.open('board');
    const cleared = document.querySelectorAll('.home-shield').length === 0 && document.querySelectorAll('#home').length === 1;
    const onBtn = document.querySelector('#home .hmtake.on'), r = onBtn.getBoundingClientRect();
    const hit = document.elementFromPoint(Math.round(r.x + r.width / 2), Math.round(r.y + r.height / 2));
    return { hadShield, cleared, onHit: !!(hit && (hit === onBtn || onBtn.contains(hit))) };
  });
  await p.keyboard.press('Escape'); await waitGone();
  ok(shieldOk && reopenClear.hadShield && reopenClear.cleared && reopenClear.onHit, 'H-08h fading Home shields covered Studio controls from click-through until removal, keeps Quest launcher free, and clears shield on reopen');

  // ---- H-08i: non-modal Quest defers Escape to Studio editors/search/dialogs and never steals focus from active Studio controls on close
  await go('?ds=world&viz=bar&look=desk&home=0&hometake=quest'); await settle(600);
  await p.evaluate(() => { SUITE_APP.openPanel(); SUITE_APP.setTab('fields'); }); await settle(150);
  await p.locator('#vhead .hmhome').focus();
  await p.evaluate(() => SUITE_HOME.open('quest')); await settle(200);
  const fMeta = await p.evaluate(() => { const c = document.querySelector('#pane-fields .chip[data-field]'); return { field: c.dataset.field, orig: c.querySelector('.nm').textContent.trim() }; });
  await p.locator(`#pane-fields .chip[data-field="${fMeta.field}"]`).focus();
  await p.keyboard.press('F2'); await settle(120);
  await p.keyboard.type('CANCEL_ME');
  await p.keyboard.press('Escape'); await settle(180);
  const renEsc = await p.evaluate(f => ({
    label: document.querySelector(`#pane-fields .chip[data-field="${f}"] .nm`).textContent.trim(),
    custom: SUITE_FIELDS.custom().names[f] || '',
    inputGone: !document.querySelector('#pane-fields input.nmedit'),
    homeOpen: !!SUITE_HOME.state().el
  }), fMeta.field);
  await p.keyboard.press('Control+k'); await settle(100);
  await p.keyboard.type('pop'); await settle(150);
  await p.keyboard.press('Escape'); await settle(150);
  const srchIn = await p.evaluate(() => ({ val: document.getElementById('sinput').value, hidden: document.getElementById('sres').hidden, homeOpen: !!SUITE_HOME.state().el }));
  await p.keyboard.press('Control+k'); await settle(100);
  await p.keyboard.type('pop'); await settle(150);
  await p.keyboard.press('ArrowDown'); await settle(100);
  await p.keyboard.press('Escape'); await settle(150);
  const srchRes = await p.evaluate(() => ({ val: document.getElementById('sinput').value, hidden: document.getElementById('sres').hidden, homeOpen: !!SUITE_HOME.state().el, activeId: document.activeElement && document.activeElement.id }));
  await p.locator(`#pane-fields .chip[data-field="${fMeta.field}"]`).focus();
  await p.keyboard.press('F2'); await settle(120);
  await p.keyboard.type('NO_BLUR_COMMIT');
  await p.evaluate(() => SUITE_HOME.close({ restore: true })); await waitGone();
  const noBlur = await p.evaluate(f => ({
    homeOpen: !!SUITE_HOME.state().el,
    stillEditing: !!(document.activeElement && document.activeElement.classList.contains('nmedit')),
    custom: SUITE_FIELDS.custom().names[f] || ''
  }), fMeta.field);
  await p.keyboard.press('Escape'); await settle(150);
  const afterProgEsc = await p.evaluate(f => ({ label: document.querySelector(`#pane-fields .chip[data-field="${f}"] .nm`).textContent.trim(), custom: SUITE_FIELDS.custom().names[f] || '' }), fMeta.field);
  await go('?ds=gw-member&trace=GW006210&home=0&hometake=quest');
  await p.waitForFunction(() => !!document.querySelector('#trace button'), null, { timeout: 10000 });
  await p.evaluate(() => { SUITE_HOME.open('quest'); }); await settle(200);
  await p.evaluate(() => { document.querySelector('#trace button').focus(); }); await settle(100);
  await p.keyboard.press('Escape'); await settle(260);
  const trEsc = await p.evaluate(() => ({ traceOpen: !!SUITE_TRACE.state().el, homeOpen: !!SUITE_HOME.state().el }));
  let qEndGone = false, qEndFocus = false;
  if (trEsc.homeOpen) {
    await p.locator('#home .hmsech').first().focus();
    await p.keyboard.press('Escape'); qEndGone = await waitGone();
    qEndFocus = await p.evaluate(() => !!(document.activeElement && document.activeElement.classList.contains('hmhome')));
  }
  ok(renEsc.inputGone && renEsc.label === fMeta.orig && !renEsc.custom && renEsc.homeOpen && srchIn.val === '' && srchIn.hidden && srchIn.homeOpen && srchRes.val === '' && srchRes.hidden && srchRes.homeOpen && srchRes.activeId === 'sinput' && !noBlur.homeOpen && noBlur.stillEditing && !noBlur.custom && afterProgEsc.label === fMeta.orig && !afterProgEsc.custom && !trEsc.traceOpen && trEsc.homeOpen && qEndGone && qEndFocus, 'H-08i Quest defers Escape to F2 rename, search input/results, and Trace dialog, and never steals focus from active Studio editors on close');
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
