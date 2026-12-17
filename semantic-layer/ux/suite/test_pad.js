// PAD-01..PAD-20: the suite with a game controller (pad.js; the button map, hints and tunings are padbinding:, padaction:,
// padcontext:, padhint: and padtune: objects in rows/objects.csv). No real controller is needed: navigator.getGamepads
// is replaced by a fake whose buttons and axes the checks set, in a page of its own.
// Called from test_suite.js; also runs alone: node test_pad.js
const path = require('path');
const FAKE = () => {
  window.__pad = { connected: true, mapping: 'standard', id: 'test pad', index: 0, timestamp: 0, axes: [0, 0, 0, 0], buttons: Array.from({ length: 17 }, () => ({ pressed: false, value: 0 })) };
  window.__padOn = false;
  navigator.getGamepads = () => window.__padOn ? [window.__pad] : [null, null, null, null];
};
const A = 0, B = 1, X = 2, Y = 3, LB = 4, RB = 5, LT = 6, RT = 7, VIEW = 8, START = 9, DOWN = 13, RIGHT = 15;

module.exports = async function (p0, ok, go0, settle0, errs0) {
  const SU = 'file://' + path.resolve(__dirname) + '/suite.html';
  const browser = p0.context().browser(), errs = [];
  async function page(q, opts) {
    const ctx = await browser.newContext(Object.assign({ viewport: { width: 1280, height: 720 } }, opts || {})), p = await ctx.newPage();
    await p.addInitScript(FAKE); p.on('pageerror', e => errs.push(e.message));
    await p.goto(SU + q); await p.waitForTimeout(500); await p.evaluate(() => document.body.classList.remove('menu-on'));
    return p;
  }
  const W = (p, n) => p.waitForTimeout(n || 120);
  const set = (p, i, v) => p.evaluate(([i, v]) => { __pad.buttons[i] = { pressed: !!v, value: v ? 1 : 0 }; }, [i, v]);
  const tap = async (p, i) => { await set(p, i, 1); await W(p, 70); await set(p, i, 0); await W(p, 110); };
  const axes = (p, a) => p.evaluate(a => { __pad.axes = a; }, a);
  const connect = async p => { await p.evaluate(() => { __padOn = true; dispatchEvent(new Event('gamepadconnected')); }); await W(p, 250); };
  const ptr = p => p.evaluate(() => SUITE_PAD.pointer());
  const centre = async (p, sel) => { const b = await p.locator(sel).first().boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  async function steer(p, to, stick) {   /* lean the left stick toward a point until the pointer is there, as a person would */
    for (let k = 0; k < 300; k++) {
      const q = await ptr(p), dx = to[0] - q.x, dy = to[1] - q.y, d = Math.hypot(dx, dy); if (d < 6) break;
      const m = Math.max(.3, Math.min(1, d / 160)); await axes(p, [dx / d * m, dy / d * m, 0, 0]); await W(p, 25);
    }
    await axes(p, [0, 0, 0, 0]); await W(p, 60);
  }
  const wedgeLean = (p, act) => p.evaluate(a => { const b = [...document.querySelectorAll('.ctx.radial .citem')].find(x => x.dataset.act === a || x.textContent.indexOf(a) === 0); if (!b) return null; const dx = parseFloat(b.style.getPropertyValue('--dx')), dy = parseFloat(b.style.getPropertyValue('--dy')), m = Math.hypot(dx, dy); return [dx / m, dy / m, (b.querySelector('.cl') || b).textContent]; }, act);

  // ---- 1. rows, and nothing without a controller
  let p = await page('?ds=world&viz=bar&look=desk');
  const rows = await p.evaluate(() => { const P = SUITE_PAD, X = SUITE_OBJ.X, by = n => P.bindings.find(b => b.name === n);
    return { n: P.bindings.length, acts: P.bindings.every(b => X.by['padaction:' + b.act]), a: by('A').act + by('A').index, lb: by('LB').act, lt: by('LT').act, y: X.one('padaction:' + by('Y').act, 'runs'),
      ctx: P.contexts.length, hints: P.contexts.every(c => c.hints.length && c.hints.every(h => by(h.b))), tunes: SUITE_OBJ.of('padtune').length,
      drawn: !!document.querySelector('#padpad,#padptr'), running: P.running() }; });
  ok(rows.n === 17 && rows.acts && rows.a === 'use0' && rows.lb === 'voice' && rows.lt === 'voice' && rows.y === 'behavior:mode2' && rows.ctx >= 8 && rows.hints && rows.tunes >= 10,
    'PAD-01 the button map is ' + rows.n + ' padbinding objects, each firing a padaction object (A is button 0 and uses, LB and LT go to the voice module, Y runs the suite behaviour mode2); ' + rows.ctx + ' situations with their hints and ' + rows.tunes + ' tunings are objects too');
  ok(!rows.drawn && !rows.running, 'PAD-02 with no controller nothing is drawn and no loop runs');

  // ---- 2. connect: the drawing, the hints, the pointer
  await connect(p);
  const on = await p.evaluate(() => ({ run: SUITE_PAD.running(), pad: !!document.querySelector('#padpad svg') && getComputedStyle(document.getElementById('padpad')).display !== 'none', hints: document.querySelectorAll('#padhints .ph').length, ptr: getComputedStyle(document.getElementById('padptr')).display !== 'none', logo: document.querySelectorAll('#padpad image,#padpad img').length, clicks: ['padpad', 'padhints', 'padptr'].every(i => getComputedStyle(document.getElementById(i)).pointerEvents === 'none') }));
  ok(on.run && on.pad && on.hints >= 3 && on.ptr && on.logo === 0 && on.clicks, 'PAD-03 connecting shows the drawn controller (our own SVG, no images), ' + on.hints + ' hints and the pointer; none of them takes clicks');

  // ---- 3. the pointer: dead zone, movement, acceleration
  await p.evaluate(() => SUITE_PAD.moveTo(400, 400));
  await axes(p, [0.1, 0.05, 0, 0]); await W(p, 300); let q = await ptr(p);
  ok(q.x === 400 && q.y === 400, 'PAD-04 a lean inside the dead zone does not move the pointer');
  await axes(p, [1, 0, 0, 0]); await W(p, 250); const q1 = await ptr(p); await W(p, 250); const q2 = await ptr(p); await axes(p, [0, 0, 0, 0]); await W(p, 60);
  ok(q1.x > 430 && (q2.x - q1.x) > (q1.x - 400) * 1.15, 'PAD-05 the left stick moves the pointer, faster the longer it is leaned (' + Math.round(q1.x - 400) + ' px, then ' + Math.round(q2.x - q1.x) + ' px)');
  await axes(p, [0, -1, 0, 0]); await W(p, 200); await axes(p, [0, 0, 0, 0]); q = await ptr(p);
  ok(q.y < 400, 'PAD-06 and it moves up too');

  // ---- 4. A drags a field onto a shelf: tap to pick up, stick to carry, A to drop
  await p.evaluate(() => { SUITE_APP.setTab('fields'); SUITE_APP.openPanel(); });
  await steer(p, await centre(p, '#pane-fields .chip[data-field="babies_per_woman"]'));
  const ctxField = await p.evaluate(() => SUITE_PAD.context());
  await tap(p, A); const carrying = await p.evaluate(() => SUITE_PAD.carrying() && !!document.querySelector('.ghost'));
  await steer(p, await centre(p, '.shelf[data-slot="y"]')); const ctxCarry = await p.evaluate(() => SUITE_PAD.context());
  await tap(p, A); await W(p, 200);
  const dropped = await p.evaluate(() => ({ y: SUITE_APP.st.enc.y, carry: SUITE_PAD.carrying(), ghost: !!document.querySelector('.ghost') }));
  ok(ctxField === 'field' && carrying && ctxCarry === 'carry' && dropped.y === 'babies_per_woman' && !dropped.carry && !dropped.ghost,
    'PAD-07 over a field the hints say Pick up; A picks it up (the ghost shows, the hints say Drop here), the stick carries it to Rows and A drops it: the view now shows Babies per woman');
  // a held drag drops on letting go; B puts a carried field back
  await steer(p, await centre(p, '#pane-fields .chip[data-field="life_expectancy"]')); await set(p, A, 1); await W(p, 120);
  await steer(p, await centre(p, '.shelf[data-slot="y"]')); await set(p, A, 0); await W(p, 200);
  ok(await p.evaluate(() => SUITE_APP.st.enc.y === 'life_expectancy' && !SUITE_PAD.carrying()), 'PAD-08 holding A while steering and letting go drops too (a held drag)');
  await steer(p, await centre(p, '#pane-fields .chip[data-field="babies_per_woman"]')); await tap(p, A); await tap(p, X); await tap(p, Y); await W(p, 150);
  const busy = await p.evaluate(() => SUITE_PAD.carrying() && !document.querySelector('.ctx') && SUITE_APP.st.mode === 'use');
  await tap(p, B); await W(p, 150);
  ok(busy && await p.evaluate(() => SUITE_APP.st.enc.y === 'life_expectancy' && !SUITE_PAD.carrying() && !document.querySelector('.ghost')), 'PAD-09 while a field is in hand X and Y are refused (no ring opens, the mode stays), and B puts it back: nothing changes');

  // ---- 5. the drawing lights what is pressed
  await set(p, A, 1); await W(p, 80);
  const lit = await p.evaluate(() => ({ a: document.querySelector('#padpad [data-i="0"]').classList.contains('on'), b: document.querySelector('#padpad [data-i="1"]').classList.contains('on') }));
  await set(p, A, 0); await W(p, 400); const unlit = await p.evaluate(() => !document.querySelector('#padpad [data-i="0"]').classList.contains('on'));
  await axes(p, [0, 0, 1, 0]); await W(p, 60); const lean = await p.evaluate(() => ({ g: document.querySelector('#padpad .stick[data-s="2"]').classList.contains('lean'), t: document.querySelector('#padpad .stick[data-s="2"] .knob').style.transform })); await axes(p, [0, 0, 0, 0]); await W(p, 60);
  await p.evaluate(() => { __pad.buttons[7] = { pressed: false, value: 0.5 }; }); await W(p, 60); const trig = await p.evaluate(() => document.querySelector('#padpad [data-f="7"]').style.transform); await p.evaluate(() => { __pad.buttons[7] = { pressed: false, value: 0 }; });
  ok(lit.a && !lit.b && unlit && lean.g && /translate\(9/.test(lean.t) && /0\.5/.test(trig), 'PAD-10 the drawing lights A while it is held (and not B), lets it go after press_ms, leans the right stick\'s knob, and fills a trigger as far as it is pulled (' + trig + ')');
  // (A was tapped on an empty spot: make sure nothing is held)
  await tap(p, B);

  // ---- 6. X opens the ranked list as a ring, even in Desk; the right stick picks, A runs; B closes
  const look = await p.evaluate(() => SUITE_APP.st.look);
  await steer(p, await centre(p, '#view .mk >> nth=1'));
  const f0 = await p.evaluate(() => SUITE_APP.st.filters.length);
  await tap(p, X); await W(p, 300);
  const rg = await p.evaluate(() => ({ radial: !!document.querySelector('.ctx.radial'), list: !!document.querySelector('.ctx.list'), ctx: SUITE_PAD.context(), n: document.querySelectorAll('.ctx.radial .citem').length }));
  ok(look === 'desk' && rg.radial && !rg.list && rg.ctx === 'ring' && rg.n >= 4, 'PAD-11 X on a mark opens its ranked behaviour list as a ring of ' + rg.n + ' wedges, even in the Desk look; the hints switch to the ring');
  const kl = await wedgeLean(p, 'keep');
  await axes(p, [0, 0, kl[0], kl[1]]); await W(p, 120);
  const armed = await p.evaluate(() => { const a = document.querySelector('.ctx.radial .padpick'); return a && a.dataset.act; });
  await tap(p, A); await axes(p, [0, 0, 0, 0]); await W(p, 300);
  const f1 = await p.evaluate(() => ({ n: SUITE_APP.st.filters.length, ring: !!document.querySelector('.ctx.radial') }));
  ok(armed === 'keep' && f1.n === f0 + 1 && !f1.ring, 'PAD-12 the right stick picks the "' + kl[2] + '" wedge and A runs it: the view keeps only that bar (' + f0 + ' → ' + f1.n + ' filters) and the ring closes');
  await tap(p, VIEW); await W(p, 200);
  ok(await p.evaluate(() => SUITE_APP.st.filters.length) === f0, 'PAD-13 View/Back undoes it');
  await steer(p, await centre(p, '#view .mk >> nth=1')); await tap(p, X); await W(p, 300);
  const kl2 = await wedgeLean(p, 'keep'); await axes(p, [0, 0, kl2[0], kl2[1]]); await W(p, 120); await axes(p, [0, 0, 0, 0]); await W(p, 300);
  ok(await p.evaluate(() => SUITE_APP.st.filters.length) === f0 + 1, 'PAD-14 letting the right stick go runs the picked wedge too');
  await tap(p, VIEW); await W(p, 150);
  await tap(p, X); await W(p, 250); const opened = await p.evaluate(() => !!document.querySelector('.ctx.radial')); await tap(p, B); await W(p, 200);
  ok(opened && await p.evaluate(() => !document.querySelector('.ctx')), 'PAD-15 B closes the ring');

  // ---- 7. Y, RB, RT, Start, D-pad
  const m0 = await p.evaluate(() => SUITE_APP.st.mode); await tap(p, Y); const m1 = await p.evaluate(() => SUITE_APP.st.mode); await tap(p, Y); const m2 = await p.evaluate(() => SUITE_APP.st.mode);
  ok(m0 === 'use' && m1 === 'edit' && m2 === 'use', 'PAD-16 Y switches Use → Edit → Use (through the mode behaviour)');
  await p.evaluate(() => { SUITE_ACTIONS.DO.dashnew({}); }); await W(p, 300);
  const s0 = await p.evaluate(() => SUITE_DASH.state().active); await tap(p, RB); await W(p, 250); const s1 = await p.evaluate(() => SUITE_DASH.state().active);
  const t0 = await p.evaluate(() => SUITE_APP.st.tab); await tap(p, RT); const t1 = await p.evaluate(() => SUITE_APP.st.tab);
  ok(s0 === 1 && s1 === 0 && t0 !== t1, 'PAD-17 RB moves to the next sheet (' + s0 + ' → ' + s1 + '), RT to the next panel tab (' + t0 + ' → ' + t1 + ')');
  const objects = await p.evaluateHandle(() => SUITE_OBJVIEW.open('dataset:world'));
  await tap(p, START);
  ok(await p.evaluate(() => !!document.querySelector('#objdlg[aria-modal=true]') && !document.querySelector('.padtop')),
    'PAD-18a Start leaves Objects open without a global menu over it (AG-19)');
  await objects.evaluate(view => view.close());
  await objects.dispose();
  await tap(p, START); await W(p, 300);
  const top = await p.evaluate(() => [...document.querySelectorAll('.padtop .citem')].map(b => b.textContent));
  const dl = await wedgeLean(p, 'Data'); await axes(p, [0, 0, dl[0], dl[1]]); await W(p, 120); await axes(p, [0, 0, 0, 0]); await W(p, 300);
  const sub = await p.evaluate(() => [...document.querySelectorAll('.padtop .citem')].map(b => b.textContent));
  const cl = await wedgeLean(p, 'Choose a dataset'); await axes(p, [0, 0, cl[0], cl[1]]); await W(p, 120); await tap(p, A); await axes(p, [0, 0, 0, 0]); await W(p, 400);
  const chooser = await p.evaluate(() => !document.getElementById('chooser').hidden && SUITE_PAD.context());
  ok(top.length >= 6 && top.some(t => /^Data/.test(t)) && sub.some(t => /Choose a dataset/.test(t)) && chooser === 'chooser', 'PAD-18 Start opens the top menu as a ring (' + top.length + ' menus); Data opens into its items; Choose a dataset opens the chooser');
  await tap(p, RIGHT); await tap(p, DOWN); const fc = await p.evaluate(() => { const a = document.activeElement, r = a.getBoundingClientRect(), q = SUITE_PAD.pointer(); return { inC: !!a.closest('#chooser'), card: a.classList.contains('dscard'), near: Math.hypot(r.left + r.width / 2 - q.x, r.top + r.height / 2 - q.y) < 4, ds: a.dataset.ds || '' }; });
  await tap(p, A); await W(p, 500); const ds = await p.evaluate(() => ({ ds: SUITE_APP.st.ds, open: !document.getElementById('chooser').hidden }));
  ok(fc.inC && fc.near && !ds.open && (!fc.ds || ds.ds === fc.ds), 'PAD-19 inside the chooser the D-pad steps between its cards (the pointer glides to each) and A picks one (' + ds.ds + ')');

  // ---- 8. LB and LT go to the voice module, and do nothing else
  // Only the default context advertises LB. The chooser can leave the pointer over a mark.
  await p.evaluate(() => SUITE_PAD.moveTo(8, innerHeight - 8));
  await p.waitForFunction(() => SUITE_PAD.context() === 'default');
  await p.evaluate(() => { window.VOICE = { calls: [], padButton(n, d) { this.calls.push(n + (d ? '+' : '-')); } }; });
  const before = await p.evaluate(() => JSON.stringify([SUITE_APP.st.mode, SUITE_APP.st.tab, SUITE_APP.st.enc, !!document.querySelector('.ctx')]));
  await tap(p, LB); await tap(p, LT); await W(p, 200);
  const vc = await p.evaluate(() => ({ calls: VOICE.calls.join(' '), lit: document.querySelector('#padpad [data-i="4"]') !== null, hint: [...document.querySelectorAll('#padhints .ph')].some(h => h.dataset.b === 'LB') }));
  const after = await p.evaluate(() => JSON.stringify([SUITE_APP.st.mode, SUITE_APP.st.tab, SUITE_APP.st.enc, !!document.querySelector('.ctx')]));
  ok(vc.calls === 'LB+ LB- LT+ LT-' && before === after && vc.hint, 'PAD-20 with window.VOICE on the page, LB and LT go to VOICE.padButton (' + vc.calls + ') and change nothing else; the hints show the voice button');

  await set(p, LB, 1); await set(p, LT, 1);
  await p.waitForFunction(() => VOICE.calls.length === 6);
  await p.evaluate(() => { __padOn = false; dispatchEvent(new Event('gamepaddisconnected')); });
  await p.waitForFunction(() => !document.body.classList.contains('pad-on'));
  const unplug = await p.evaluate(() => VOICE.calls.slice(4).join(' '));
  ok(unplug === 'LB+ LT+ LB- LT-', 'PAD-25 unplug releases held voice inputs exactly once (' + unplug + ')');
  await set(p, LB, 0); await set(p, LT, 0); await connect(p);

  // ---- 9. the mouse takes over; contrast; the Arcade look
  await p.mouse.move(600, 300); await p.mouse.move(640, 330); await W(p, 80);
  ok(await p.evaluate(() => !document.body.classList.contains('pad-using') && getComputedStyle(document.getElementById('padptr')).display === 'none' && !SUITE_PAD.rings()), 'PAD-21 a real mouse that moves hands the page back: the pad pointer hides and menus are lists again');
  const contrast = async pg => pg.evaluate(() => {
    const rgb = s => { const m = s.match(/[\d.]+/g).map(Number); return m; }, lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
    const ratio = (a, b) => { const x = lum(rgb(a)), y = lum(rgb(b)); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
    const g = document.querySelector('#padhints .pg'), cs = getComputedStyle(g), ph = document.querySelector('#padhints .ph'), bg = getComputedStyle(document.body).backgroundColor;
    return Math.min(ratio(cs.color, cs.backgroundColor), ratio(getComputedStyle(ph).color, bg));
  });
  const cd = await contrast(p);
  const pa = await page('?ds=world&viz=bar&look=arcade', { reducedMotion: 'reduce' }); await connect(pa);
  await pa.evaluate(() => SUITE_PAD.moveTo(300, 300)); await tap(pa, DOWN); await W(pa, 80);
  const calm = await pa.evaluate(() => ({ dur: document.getElementById('padfocus').style.transitionDuration, ring: document.getElementById('padfocus').classList.contains('on') }));
  const ca = await contrast(pa);
  ok(cd >= 4.5 && ca >= 4.5, 'PAD-22 the hint glyphs and words keep a contrast of at least 4.5:1 in both looks (Desk ' + cd.toFixed(1) + ', Arcade ' + ca.toFixed(1) + ')');
  ok(calm.ring && calm.dur === '0ms', 'PAD-23 with reduced motion the focus ring and pointer jump instead of gliding');
  await pa.context().close(); await p.context().close();
  ok(errs.length === 0, 'PAD-24 no page errors in the controller checks' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
};

if (require.main === module) (async () => {
  const { chromium } = require('playwright'); let fails = 0;
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
  const b = await chromium.launch(), ctx = await b.newContext(), p = await ctx.newPage();
  await module.exports(p, ok, null, null, []);
  await b.close(); console.log(fails ? fails + ' FAILED' : 'ALL PASS'); process.exit(fails);
})();
