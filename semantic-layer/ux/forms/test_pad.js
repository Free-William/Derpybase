// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for Pad (forms/pad.js): Studio with a game controller and with the same actions from the keyboard.
// A real pad is not needed: navigator.getGamepads is replaced by a fake whose buttons and axes the test sets.
//  - with no pad nothing is drawn and no loop runs; connecting one shows the legend and starts the loop;
//  - the D-pad and the stick move focus in all four directions, the ring follows, held directions repeat, the dead zone holds;
//  - A adds a field, X opens the menu, A picks, B closes; bumpers switch tabs, triggers jump regions, Start opens the
//    Form chooser, Select the palette, Y the Tools bar; text fields are never a trap;
//  - a ring (radial) menu is steered by the stick's angle (menu.js lays the ring out);
//  - the keyboard twin (Alt+Shift+...) does the same; the legend changes with context; the mouse hides ring and legend;
//    reduced motion makes the ring jump; no page errors.
// Run: node forms/test_pad.js [path/to/studio.html]     (shots go to /tmp/pad-shots/)
'use strict';
const path = require('path'), fs = require('fs');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const URL = 'file://' + path.resolve(PAGE);
const SHOTS = '/tmp/pad-shots'; fs.mkdirSync(SHOTS, {recursive: true});
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 500) : ''); } };

// the fake pad: 17 buttons, 4 axes, switched on and off by __padOn
const FAKE = () => {
  window.__pad = {connected: true, mapping: 'standard', id: 'test pad', index: 0, timestamp: 0, axes: [0, 0, 0, 0], buttons: Array.from({length: 17}, () => ({pressed: false, value: 0}))};
  window.__padOn = false;
  navigator.getGamepads = () => window.__padOn ? [window.__pad] : [null, null, null, null];
  window.__moves = 0; document.addEventListener('focusin', () => { window.__moves++; });
};

(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const errs = [];
  async function open(opts) {
    const ctx = await b.newContext(Object.assign({viewport: {width: 1440, height: 900}}, opts || {})), p = await ctx.newPage();
    await p.addInitScript(FAKE);
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(URL + '#build'); await p.waitForFunction(() => window.FORMS && FORMS.pad && window.DOCK && window.ADAPT);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); ADAPT.resting.wait = 1e7; switchTab('build'); });
    await p.waitForTimeout(300);
    await p.evaluate(() => { window.__spec = JSON.stringify([state.rows, state.vals, state.filters, state.viz]); });
    return p;
  }
  const frames = (p, k) => p.evaluate(k => new Promise(r => { let i = 0; const f = () => ++i >= k ? r() : requestAnimationFrame(f); requestAnimationFrame(f); }), k || 3);
  const set = (p, i, v) => p.evaluate(([i, v]) => { __pad.buttons[i] = {pressed: !!v, value: v ? 1 : 0}; }, [i, v]);
  const tap = async (p, i) => { await set(p, i, true); await frames(p, 4); await set(p, i, false); await frames(p, 4); await p.waitForTimeout(60); };
  const axes = (p, a) => p.evaluate(a => { __pad.axes = a; }, a);
  const connect = async p => { await p.evaluate(() => { __padOn = true; dispatchEvent(new Event('gamepadconnected')); }); await frames(p, 3); await p.waitForTimeout(250); };
  const A = 0, B = 1, X = 2, Y = 3, LB = 4, RB = 5, LT = 6, RT = 7, SEL = 8, START = 9, UP = 12, DOWN = 13, LEFT = 14, RIGHT = 15;
  const active = p => p.evaluate(() => { const a = document.activeElement; return a && a !== document.body ? {tag: a.tagName, id: a.id, did: a.dataset.id || '', cls: a.className.toString().slice(0, 40), inTree: !!a.closest('#tree'), inLeft: !!a.closest('aside.pane.left'), inMenu: !!a.closest('#ctxmenu'), rect: (r => ({x: r.left, y: r.top, w: r.width, h: r.height}))(a.getBoundingClientRect())} : null; });
  const shown = (p, sel) => p.evaluate(s => { const e = document.querySelector(s); if (!e || e.hidden) return false; const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 0 && r.height > 0 && c.visibility !== 'hidden' && c.display !== 'none' && +c.opacity > 0.01; }, sel);
  const legend = p => p.evaluate(() => { const h = document.getElementById('fmhints'); return h && !h.hidden ? h.textContent : null; });
  const sentence = p => p.evaluate(() => JSON.stringify([state.rows, state.vals, state.filters]));
  const said = p => p.evaluate(() => (document.getElementById('feellive') || {}).textContent || '');
  const focusField = (p, which) => p.evaluate(w => { const o = [...document.querySelectorAll('#tree .obj[data-id]')].filter(e => e.offsetParent); const e = o[w || 0]; e.focus(); return e.dataset.id; }, which);

  // ---------------------------------------------------------------- 1. without a pad
  let p = await open();
  check('with no pad there is no ring and no legend on the page', !(await shown(p, '#fmring')) && !(await shown(p, '#fmhints')));
  check('with no pad no polling loop is running', await p.evaluate(() => FORMS.pad.running() === false));
  check('with no pad the page carries none of the pad classes', await p.evaluate(() => !/fm-ring-on|fm-using|fm-hints-on/.test(document.body.className)));
  check('the public API is there: dir, act, region, using, hints, map', await p.evaluate(() => ['dir', 'act', 'region', 'using', 'hints'].every(k => typeof FORMS.pad[k] === 'function') && Array.isArray(FORMS.pad.map)));
  check('the button map is rows from pad_map.csv: A is button 0 and confirms, B is button 1 and goes back', await p.evaluate(() => { const m = FORMS.pad.map, g = a => m.find(r => r.action === a); return g('confirm').index === '0' && g('back').index === '1' && g('context').index === '2' && g('tools').index === '3' && g('tab_prev').index === '4' && g('tab_next').index === '5' && g('region_prev').index === '6' && g('region_next').index === '7' && g('palette').index === '8' && g('chooser').index === '9'; }));
  check('every row in the map names an action the module can run', await p.evaluate(() => FORMS.pad.map.every(r => ['move', 'scroll', 'confirm', 'back', 'context', 'tools', 'tab_prev', 'tab_next', 'region_prev', 'region_next', 'palette', 'chooser', 'hints'].includes(r.action))));
  check('regions are rows too: on Build the page offers Fields, Sentence and the Chart', await p.evaluate(() => { const r = FORMS.pad.regions(); return ['fields', 'sentence', 'chart', 'charttypes', 'tabs'].every(x => r.includes(x)); }));

  // ---------------------------------------------------------------- 2. connect a pad
  await connect(p);
  check('connecting a pad starts the loop and says the pad is in use', await p.evaluate(() => FORMS.pad.running() && FORMS.pad.using() === 'pad'));
  check('connecting a pad shows the button-hint legend at the bottom edge', await shown(p, '#fmhints') && await p.evaluate(() => { const r = document.getElementById('fmhints').getBoundingClientRect(); return r.bottom > innerHeight - 40 && r.top > innerHeight - 120; }));
  check('the legend draws its glyphs in CSS: lettered circles, with no images', await p.evaluate(() => { const h = document.getElementById('fmhints'); return h.querySelectorAll('.fmg').length >= 3 && !h.querySelector('img,svg'); }));
  check('the legend does not eat clicks and does not sit on the chart controls', await p.evaluate(() => { const h = document.getElementById('fmhints'), r = h.getBoundingClientRect(), v = document.getElementById('vizbar').getBoundingClientRect(); return getComputedStyle(h).pointerEvents === 'none' && !(r.top < v.bottom && r.bottom > v.top && v.width > 0); }));

  // ---------------------------------------------------------------- 3. spatial moves with the D-pad
  await p.evaluate(() => document.activeElement.blur());
  await tap(p, DOWN);
  let a0 = await active(p);
  check('with nothing focused a direction starts at the first item of the current region', !!a0 && a0.tag !== 'BODY', a0);
  await focusField(p, 3); await frames(p, 3);
  a0 = await active(p); await tap(p, DOWN); let a1 = await active(p);
  check('D-pad down moves focus to the field below', a1 && a1.rect.y > a0.rect.y && a1.inTree, [a0, a1]);
  await tap(p, UP); let a2 = await active(p);
  check('D-pad up moves back to the field above', a2 && a2.did === a0.did, [a0, a2]);
  await tap(p, RIGHT); a1 = await active(p);
  check('D-pad right leaves the field list for the sentence or the toolbar', a1 && !a1.inLeft && a1.rect.x > a0.rect.x, a1);
  await tap(p, LEFT); a2 = await active(p);
  check('D-pad left comes back toward the field list', a2 && a2.rect.x < a1.rect.x, [a1, a2]);
  const ringBox = () => p.evaluate(() => { const r = document.getElementById('fmring'), a = document.activeElement.getBoundingClientRect(), g = r.getBoundingClientRect(); return {on: r.classList.contains('on'), dl: Math.abs(g.left - (a.left - 3)), dt: Math.abs(g.top - (a.top - 3)), dw: Math.abs(g.width - (a.width + 6)), dh: Math.abs(g.height - (a.height + 6))}; });
  await p.waitForTimeout(250);
  let rb = await ringBox();
  check('the ring is sized to the focused target (target plus 3px of air) and follows it', rb.on && rb.dl <= 1.5 && rb.dt <= 1.5 && rb.dw <= 1.5 && rb.dh <= 1.5, rb);
  await focusField(p, 2); await p.waitForTimeout(250);
  await set(p, DOWN, true); await frames(p, 2);
  const glide = await p.evaluate(() => { const r = document.getElementById('fmring'); return {t: getComputedStyle(r).transitionDuration, mid: r.getBoundingClientRect().top}; });
  await set(p, DOWN, false); await p.waitForTimeout(300);
  check('the ring glides: its transition is about 120 ms, eased', /0\.12s/.test(glide.t), glide);
  check('the ring is high contrast: a gold border with a dark and a white rim', await p.evaluate(() => { const c = getComputedStyle(document.getElementById('fmring')); return c.borderTopWidth === '3px' && /rgb\(11, 11, 20\)/.test(c.boxShadow) && /255, 255, 255/.test(c.boxShadow); }));
  await p.screenshot({path: SHOTS + '/pad-field-legend.png'});
  check('on a field the legend says A adds and X opens the menu', /Add/.test(await legend(p)) && /Menu/.test(await legend(p)), await legend(p));

  // ---------------------------------------------------------------- 4. A adds a field to the sentence
  await p.evaluate(() => { document.querySelector('#clear').click(); });
  await p.waitForTimeout(200);
  const fid = await p.evaluate(() => { const o = [...document.querySelectorAll('#tree .obj[data-id]')].find(e => e.offsetParent && /^D/.test(e.textContent.trim()) === true) || document.querySelector('#tree .obj[data-id]'); o.focus(); return o.dataset.id; });
  const s0 = await sentence(p); await tap(p, A); await p.waitForTimeout(300);
  const s1 = await sentence(p);
  check('A on a focused field adds it to the sentence (state.rows / vals)', s1 !== s0 && s1.includes(fid), [fid, s0, s1]);
  check('after the sentence redraws, focus is not lost: it is back on a real element', !!(await active(p)));

  // ---------------------------------------------------------------- 5. X opens the menu, A picks, B closes
  await focusField(p, 1); await frames(p, 3);
  await tap(p, X); await p.waitForTimeout(200);
  check('X opens the right-click menu on the focused field, with focus inside it', await shown(p, '#ctxmenu') && (await active(p)).inMenu);
  check('while the menu is open the legend says A chooses and B closes', /Choose/.test(await legend(p)) && /Close/.test(await legend(p)), await legend(p));
  await p.screenshot({path: SHOTS + '/pad-menu-legend.png'});
  const m0 = (await active(p)).rect.y; await tap(p, DOWN);
  const m1 = await active(p);
  check('D-pad down moves between menu items', m1.inMenu && m1.rect.y > m0, [m0, m1]);
  await tap(p, UP);
  await tap(p, B); await p.waitForTimeout(150);
  check('B closes the menu and gives focus back to the field', !(await shown(p, '#ctxmenu')) && !!(await active(p)) && (await active(p)).inTree);
  await focusField(p, 1); await tap(p, X); await p.waitForTimeout(200);
  const picked = await p.evaluate(() => { const it = [...document.querySelectorAll('#ctxmenu [role^=menuitem]')].find(e => e.getAttribute('aria-disabled') !== 'true'); window.__picked = 0; document.getElementById('ctxmenu').addEventListener('click', () => { window.__picked++; }, true); it.focus(); return it.textContent.trim().slice(0, 30); });
  await tap(p, A); await p.waitForTimeout(200);
  check('A picks the focused menu item: the item is clicked and the menu closes', (await p.evaluate(() => __picked)) >= 1 && !(await shown(p, '#ctxmenu')), picked);

  // ---------------------------------------------------------------- 6. bumpers, triggers, start, select, Y
  await focusField(p, 1);
  await tap(p, RB); await p.waitForTimeout(300);
  check('RB switches to the next tab', await p.evaluate(() => state.tab) === 'map');
  await tap(p, LB); await p.waitForTimeout(300);
  check('LB switches back to the previous tab', await p.evaluate(() => state.tab) === 'build');
  check('after a tab switch focus is on something in the new tab, never lost', !!(await active(p)));
  await p.evaluate(() => { const s = JSON.parse(__spec); state.rows = s[0]; state.vals = s[1]; state.filters = s[2]; state.viz = s[3]; renderAll(); });
  await p.waitForTimeout(400); await focusField(p, 0);
  const regs = [];
  for (let i = 0; i < 4; i++) { await tap(p, RT); regs.push(await p.evaluate(() => { const a = document.activeElement; return a.closest('aside.pane.left') ? 'fields' : a.closest('#buildpane .bar') ? 'actions' : a.closest('.shelves') ? 'sentence' : a.closest('#vizbar') ? 'charttypes' : a.closest('#vizbox') ? 'chart' : 'other'; })); }
  check('RT jumps to the next region each press: actions, sentence, chart types, chart', regs.join() === 'actions,sentence,charttypes,chart', regs);
  check('a region change is announced', /Chart\./.test(await said(p)), await said(p));
  await tap(p, LT); const back1 = await p.evaluate(() => !!document.activeElement.closest('#vizbar'));
  check('LT jumps to the previous region', back1);
  await tap(p, START); await p.waitForTimeout(150);
  check('Start opens the Form chooser, with focus inside', await shown(p, '#fmpanel') && await p.evaluate(() => document.getElementById('fmpanel').contains(document.activeElement)));
  check('with the chooser open the legend says so (A Choose, B Close)', /Choose/.test(await legend(p)) && /Close/.test(await legend(p)));
  await tap(p, RIGHT); await tap(p, A);
  check('the chooser is steered with the D-pad and A, and it changes a form', await p.evaluate(() => document.activeElement.getAttribute('aria-checked') === 'true'));
  await tap(p, B); await p.waitForTimeout(150);
  check('B closes the Form chooser', !(await shown(p, '#fmpanel')));
  await p.evaluate(() => FORMS.reset());
  await tap(p, SEL); await p.waitForTimeout(150);
  check('Select opens the command palette', await shown(p, '#cmdk') && await p.evaluate(() => document.activeElement.id === 'cmdq'));
  await tap(p, B); await p.waitForTimeout(150);
  check('B closes the command palette', !(await shown(p, '#cmdk')));
  await focusField(p, 1);
  await tap(p, Y); await p.waitForTimeout(500);
  check('Y opens the Tools bar and steps into it', await shown(p, '#adbar') && await p.evaluate(() => document.getElementById('adbar').contains(document.activeElement)), await active(p));
  await p.screenshot({path: SHOTS + '/pad-tools.png'});
  await tap(p, B); await p.waitForTimeout(400);
  check('B closes the Tools bar', !(await shown(p, '#adbar')));

  // ---------------------------------------------------------------- 7. stick, dead zone, repeat
  await focusField(p, 0); await p.waitForTimeout(100);
  let mv0 = await p.evaluate(() => __moves);
  await axes(p, [0, 0.2, 0, 0]); await p.waitForTimeout(700);
  check('a stick leaning inside the dead zone (0.2) moves nothing, however long it is held', await p.evaluate(() => __moves) === mv0);
  await axes(p, [0, 0, 0, 0]); await p.waitForTimeout(100);
  const y0 = (await active(p)).rect.y;
  await axes(p, [0, 0.9, 0, 0]); await p.waitForTimeout(120); await axes(p, [0, 0, 0, 0]); await p.waitForTimeout(150);
  check('a stick pushed past the dead zone moves focus one step down on the edge', (await active(p)).rect.y > y0 && await p.evaluate(() => __moves) === mv0 + 1, await p.evaluate(() => __moves));
  for (let i = 0; i < 2; i++) { await axes(p, [0.9, 0, 0, 0]); await p.waitForTimeout(100); await axes(p, [0, 0, 0, 0]); await p.waitForTimeout(100); }
  check('the stick reaches sideways too (a field\'s own toggle first, then out of the field list)', !(await active(p)).inLeft);
  await focusField(p, 0); await p.waitForTimeout(100); mv0 = await p.evaluate(() => __moves);
  await set(p, DOWN, true); await p.waitForTimeout(230);
  const early = await p.evaluate(() => __moves) - mv0;
  await p.waitForTimeout(1100);
  const late = await p.evaluate(() => __moves) - mv0;
  await set(p, DOWN, false); await p.waitForTimeout(100);
  check('a held direction moves once at first, with no repeat before the initial delay', early === 1, early);
  check('then it repeats while held (more than 4 steps in about 1.3 s)', late >= 5, late);
  const settled = await p.evaluate(() => __moves); await p.waitForTimeout(400);
  check('and stops repeating the moment it is released', await p.evaluate(() => __moves) === settled);

  // ---------------------------------------------------------------- 8. text fields, edges and dead ends
  await p.evaluate(() => { const q = document.getElementById('q'); q.focus(); q.value = 'paid'; q.setSelectionRange(4, 4); });
  await tap(p, LEFT);
  check('in a text field D-pad left moves the caret rather than the focus', await p.evaluate(() => document.activeElement.id === 'q' && document.activeElement.selectionStart === 3));
  check('in a text field the legend says B leaves it', /Done typing/.test(await legend(p)), await legend(p));
  await tap(p, B);
  check('B leaves the text field and focus lands on something else', await p.evaluate(() => document.activeElement.id !== 'q' && document.activeElement !== document.body));
  await p.evaluate(() => { document.getElementById('q').value = ''; document.getElementById('q').dispatchEvent(new Event('input', {bubbles: true})); document.getElementById('q').focus(); });
  await tap(p, DOWN);
  check('D-pad down leaves a text field: the pad never traps you in it', await p.evaluate(() => document.activeElement.id !== 'q'));
  await p.evaluate(() => document.activeElement.blur()); await frames(p, 2);
  await tap(p, RT);
  check('with focus lost entirely a region jump still lands somewhere', !!(await active(p)));
  await p.evaluate(() => document.activeElement.blur()); await frames(p, 2); await tap(p, LEFT);
  check('with focus lost entirely a direction recovers too', !!(await active(p)));
  await p.evaluate(() => document.getElementById('deskbtn').focus()); await tap(p, UP); await p.waitForTimeout(120);
  const ed = await active(p);
  check('a move with nothing that way keeps focus where it is and says so', !!ed && /Nothing further up/.test(await said(p)), await said(p));
  await tap(p, B);
  check('B with nothing to close still goes somewhere or says why', !!(await said(p)));

  // ---------------------------------------------------------------- 9. the mouse takes over, and a button wakes the pad
  await p.evaluate(() => { const o = document.querySelector('#tree .obj[data-id]'); o.focus(); }); await frames(p, 2);
  check('the ring is up while the pad is in use', await shown(p, '#fmring') && await shown(p, '#fmhints'));
  await p.mouse.move(200, 300); await p.mouse.move(420, 380); await p.waitForTimeout(150);
  check('moving the mouse hides the ring and the legend', !(await shown(p, '#fmring')) && !(await shown(p, '#fmhints')) && await p.evaluate(() => FORMS.pad.using() === 'mouse'));
  check('the browser outline is back for the mouse (no ring, no suppressed outline)', await p.evaluate(() => !document.body.classList.contains('fm-ring-on')));
  const before = await active(p); await tap(p, DOWN);
  const after = await active(p);
  check('the first press after the mouse only wakes the ring on the same target; the next one moves', await shown(p, '#fmring') && after && before && after.did === before.did, [before, after]);
  await tap(p, DOWN); check('and then it moves as usual', (await active(p)).did !== before.did);
  await p.evaluate(() => { __padOn = false; dispatchEvent(new Event('gamepaddisconnected')); }); await p.waitForTimeout(250);
  check('unplugging stops the loop and clears the ring and legend', await p.evaluate(() => !FORMS.pad.running()) && !(await shown(p, '#fmhints')) && !(await shown(p, '#fmring')));
  await p.context().close();

  // ---------------------------------------------------------------- 10. a ring menu, steered by angle (menu.js lays the ring out; the items here are stand-ins)
  p = await open(); await connect(p);
  const fix = await p.evaluate(() => {
    FORMS.set('menu', 'radial');   // menu.js dresses whatever is in #ctxmenu as a ring, so these are its own slots and angles
    const m = document.getElementById('ctxmenu'); m.hidden = false; m.innerHTML = ''; window.__hit = -1;
    for (let i = 0; i < 8; i++) { const e = document.createElement('button'); e.setAttribute('role', 'menuitem'); e.tabIndex = -1; e.setAttribute('data-fm-slot', i); e.setAttribute('data-fm-angle', i * 45); e.textContent = 'slot ' + i; e.style.cssText = 'position:fixed;left:' + (500 + 90 * Math.sin(i * Math.PI / 4)) + 'px;top:' + (400 - 90 * Math.cos(i * Math.PI / 4)) + 'px;width:60px;height:30px'; e.addEventListener('click', () => { window.__hit = i; }); m.appendChild(e); }
    m.style.cssText = 'position:fixed;left:0;top:0;width:900px;height:700px'; return m.children.length;
  });
  const slot = () => p.evaluate(() => document.activeElement.getAttribute('data-fm-slot'));
  await axes(p, [0, -0.9, 0, 0]); await p.waitForTimeout(150);
  check('radial: stick up picks the item at 0 degrees', await slot() === '0', await slot());
  await axes(p, [0.7, -0.7, 0, 0]); await p.waitForTimeout(150);
  check('radial: stick up-right picks the item at 45 degrees', await slot() === '1', await slot());
  await axes(p, [0, 0.9, 0, 0]); await p.waitForTimeout(150);
  check('radial: stick down picks the item at 180 degrees', await slot() === '4', await slot());
  await axes(p, [-0.9, 0.2, 0, 0]); await p.waitForTimeout(150);
  check('radial: stick left (a little down) picks the item at 270 degrees, the nearest angle', await slot() === '6', await slot());
  await axes(p, [0.1, 0.1, 0, 0]); await p.waitForTimeout(150);
  check('radial: a stick inside the dead zone changes nothing', await slot() === '6');
  await axes(p, [0, 0, 0, 0]); await tap(p, A);
  check('radial: A activates the focused ring item', await p.evaluate(() => __hit) === 6, await p.evaluate(() => __hit));
  await tap(p, UP);
  check('radial: the D-pad picks by direction too', await slot() === '0', await slot());
  await p.evaluate(() => { FORMS.set('menu', 'list'); const m = document.getElementById('ctxmenu'); m.hidden = true; m.innerHTML = ''; m.style.cssText = ''; });
  await p.context().close();

  // ---------------------------------------------------------------- 11. the keyboard twin: same actions, no pad
  p = await open();
  const key = async k => { await p.keyboard.press('Alt+Shift+' + k); await p.waitForTimeout(160); };
  await key('ArrowDown');
  check('keyboard: Alt+Shift+Arrow moves focus into the page with no pad connected, and the ring shows', !!(await active(p)) && await shown(p, '#fmring') && await p.evaluate(() => !FORMS.pad.running() && FORMS.pad.using() === 'key'));
  check('keyboard: with no pad the legend stays hidden until asked for', !(await shown(p, '#fmhints')));
  await key('KeyH');
  check('keyboard: Alt+Shift+H shows the button hints, with key names instead of glyphs', await shown(p, '#fmhints') && await p.evaluate(() => !!document.querySelector('#fmhints kbd')));
  await key('KeyH');
  check('keyboard: Alt+Shift+H again hides them', !(await shown(p, '#fmhints')));
  await key('ArrowRight'); const k1 = await active(p); await key('ArrowLeft'); const k2 = await active(p);
  check('keyboard: Alt+Shift+Left and Right move sideways and back', k1.rect.x !== k2.rect.x);
  await p.evaluate(() => document.querySelector('#clear').click()); await focusField(p, 4); await frames(p, 2);
  const ks0 = await sentence(p); await key('Enter'); await p.waitForTimeout(200);
  check('keyboard: Alt+Shift+Enter chooses (adds the focused field)', (await sentence(p)) !== ks0);
  await focusField(p, 1); await key('KeyM');
  check('keyboard: Alt+Shift+M opens the menu of the focused field', await shown(p, '#ctxmenu'));
  await key('Backspace');
  check('keyboard: Alt+Shift+Backspace closes it', !(await shown(p, '#ctxmenu')));
  await key('PageDown');
  check('keyboard: Alt+Shift+PageDown goes to the next tab', await p.evaluate(() => state.tab) === 'map');
  await key('PageUp');
  check('keyboard: Alt+Shift+PageUp goes back', await p.evaluate(() => state.tab) === 'build');
  await focusField(p, 0); await key('BracketRight');
  check('keyboard: Alt+Shift+] jumps to the next region', await p.evaluate(() => !document.activeElement.closest('aside.pane.left')));
  await key('BracketLeft');
  check('keyboard: Alt+Shift+[ jumps back to the fields', await p.evaluate(() => !!document.activeElement.closest('aside.pane.left')));
  await key('KeyF'); check('keyboard: Alt+Shift+F opens the Form chooser', await shown(p, '#fmpanel'));
  await key('Backspace'); check('keyboard: Alt+Shift+Backspace closes it too', !(await shown(p, '#fmpanel')));
  await p.keyboard.press('Control+k'); await p.waitForTimeout(150);
  check('keyboard: Ctrl+K opens the palette (the existing shortcut, left alone)', await shown(p, '#cmdk'));
  await p.keyboard.press('Escape');
  await focusField(p, 0); await p.keyboard.press('Alt+ArrowRight');
  check('Alt+Arrow alone is left to snap.js (it does not move focus spatially)', await p.evaluate(() => !!document.activeElement.closest('aside.pane.left')));
  check('every pad key combo in the map is unique and carries Alt+Shift', await p.evaluate(() => { const k = FORMS.pad.map.map(r => r.keys).filter(Boolean); return new Set(k).size === k.length && k.every(x => /^Alt\+Shift\+/.test(x)); }));
  await p.context().close();

  // ---------------------------------------------------------------- 12. reduced motion
  p = await open({reducedMotion: 'reduce'}); await connect(p);
  await focusField(p, 1); await frames(p, 2); await focusField(p, 4); await frames(p, 2);
  check('reduced motion: the ring jumps (no transition) and does not breathe', await p.evaluate(() => { const r = document.getElementById('fmring'), c = getComputedStyle(r); return r.dataset.still === '1' && (c.transitionDuration === '0s' || c.transitionProperty === 'none') && c.animationName === 'none'; }));
  check('reduced motion: the ring is already on its target the moment focus lands', await p.evaluate(() => { const r = document.getElementById('fmring').getBoundingClientRect(), a = document.activeElement.getBoundingClientRect(); return Math.abs(r.top - (a.top - 3)) <= 1.5; }));
  await p.evaluate(() => FEEL.setLess(true)); await p.context().close();
  p = await open(); await connect(p); await p.evaluate(() => FEEL.setLess(true)); await focusField(p, 2); await frames(p, 2); await focusField(p, 6); await frames(p, 2);
  check('the page\'s own "Less motion" setting also makes the ring jump', await p.evaluate(() => document.getElementById('fmring').dataset.still === '1'));
  await p.context().close();

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length} of ${n} checks pass`);
  process.exit(failed.length ? 1 : 0);
})();
