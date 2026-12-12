// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for Move (forms/move.js): panels that can be picked up, carried and snapped into zones.
//  - what moves, where to, and every number are rows; as shipped nothing on the page is marked;
//  - Arrange from the header and from the keyboard; a grip on every panel that is on the page;
//  - a real pointer drag shows a copy of the panel, lights the zone and previews the landing; letting go snaps with a
//    short eased settle; outside every zone it goes back with a still "no" (nothing shakes);
//  - floating panels snap to the page's edge and to each other within the snap distance, sit on the grid otherwise,
//    and are put back inside the window on resize;
//  - keyboard: arrow keys carry a panel between zones and say the zone in an aria-live region, Enter drops, Escape
//    cancels; a controller's buttons (forms/pad.js) do the same;
//  - Undo (the button and Ctrl+Z) puts the last move back and leaves the page's own undo alone; Reset layout puts every
//    box back within 1 px of where it shipped;
//  - nothing lost: a field dragged from a moved Data panel lands on the sentence, right-click menus open, the adaptive
//    strip works; nothing overlaps or scrolls sideways at 1280, 1440 and 1920;
//  - the layout is kept across a reload; ?move=off ignores it and changes nothing; reduced motion moves at once;
//    dark themes keep their contrast; no page errors.
// Run: node forms/test_move.js [path/to/studio.html]     (shots go to /tmp/move-shots/)
'use strict';
const path = require('path'), fs = require('fs');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const URL = 'file://' + path.resolve(PAGE);
const SHOTS = '/tmp/move-shots'; fs.mkdirSync(SHOTS, {recursive: true});
const QUIET = !!process.env.MOVE_QUIET;
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 600) : ''); if (process.env.MOVE_FAILFAST) process.exit(1); } else if (!QUIET) console.log('ok  ', name); };

// boxes the page ships with: every one must be back within 1 px after Reset layout
const BOXES = ['header', '.pane.left', '.pane.center', '#buildpane>.bar', '#buildpane>.shelves', '#keyset', '#vizbar', '#vizbox', '#dsheets', '#foot', '#adtab', '#mvopen', '#tree'];

(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const errs = [];
  async function open(opts, query, ctx0) {
    const ctx = ctx0 || await b.newContext(Object.assign({viewport: {width: 1440, height: 900}}, opts || {})), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message + ' @ ' + String(e.stack).split('\n').slice(1, 3).join(' | ').replace(/file:\S+studio\.html/g, ''))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(URL + (query || '') + '#build'); await p.waitForFunction(() => window.FORMS && FORMS.move && window.DOCK && window.ADAPT);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); ADAPT.resting.wait = 1e7; switchTab('build'); });
    await p.waitForTimeout(300);
    return p;
  }
  const shot = (p, name) => p.screenshot({path: path.join(SHOTS, name + '.png')});
  const settle = p => p.waitForTimeout(700);   // past the settle and the pulse
  const boxes = p => p.evaluate(sels => Object.fromEntries(sels.map(s => { const e = document.querySelector(s); if (!e) return [s, null]; const r = e.getBoundingClientRect(); return [s, [r.left, r.top, r.width, r.height]]; })), BOXES);
  const same = (a, c) => BOXES.filter(s => (a[s] === null) !== (c[s] === null) || (a[s] && a[s].some((v, i) => Math.abs(v - c[s][i]) > 1)));
  const rectOf = (p, sel) => p.evaluate(s => { const e = document.querySelector(s); if (!e || !e.getClientRects().length) return null; const r = e.getBoundingClientRect(); return {x: r.left, y: r.top, w: r.width, h: r.height, r: r.right, b: r.bottom}; }, sel);
  const where = (p, id) => p.evaluate(id => FORMS.move.where(id), id);
  const zoneOf = async (p, id) => (await where(p, id)).zone;
  const place = (p, id, z, pos) => p.evaluate(([id, z, pos]) => FORMS.move.place(id, z, pos), [id, z, pos]);
  const said = async p => { await p.waitForTimeout(90); return p.evaluate(() => document.getElementById('mvlive').textContent); };
  const target = (p, id, zone) => p.evaluate(([id, zone]) => { const t = FORMS.move.targets(id).find(t => t.zone === zone); return t && {r: t.r, c: t.c, land: t.land}; }, [id, zone]);
  const mid = r => ({x: r.x + r.w / 2, y: r.y + r.h / 2});
  // a real pointer drag of a panel by its outline in Arrange; stops before letting go when hold is set
  async function pickUp(p, id) {
    const f = await rectOf(p, `[data-mvframe="${id}"]`), at = {x: f.x + Math.min(f.w / 2, 200), y: f.y + Math.min(f.h / 2, 60)};
    await p.mouse.move(at.x, at.y); await p.mouse.down(); await p.mouse.move(at.x + 12, at.y + 9, {steps: 3}); return at;
  }
  async function dragTo(p, id, to, hold) {
    await pickUp(p, id); await p.mouse.move(to.x, to.y, {steps: 12}); await p.waitForTimeout(60);
    if (!hold) { await p.mouse.up(); }
  }
  // which boxes overlap, which are cut by the window, and whether the page scrolls sideways
  const layoutFaults = p => p.evaluate(() => {
    const out = [], vis = e => e && e.getClientRects().length > 0, R = e => { const r = e.getBoundingClientRect(); return {x: r.left, y: r.top, r: r.right, b: r.bottom}; };
    const pane = document.querySelector('.pane.center'), pr = pane.getBoundingClientRect(), cs = getComputedStyle(pane);
    // the room the page itself has left: the centre pane inside its padding
    const room = {x: pr.left + parseFloat(cs.paddingLeft), y: pr.top, r: pr.left + pane.clientLeft + pane.clientWidth - parseFloat(cs.paddingRight), b: pr.bottom};
    const items = [['header', R(document.querySelector('header'))], ['page', room]];
    for (const [n, s] of [['data', '.pane.left'], ['wiki', '.pane.right'], ['toolbar', '#adbar']]) { const e = document.querySelector(s); if (vis(e)) items.push([n, R(e)]); }
    document.querySelectorAll('#buildpane>[data-mvz]').forEach(e => { if (vis(e) && e.dataset.mvz !== 'float') items.push(['docked ' + (e.id || e.className.split(' ')[0]), R(e)]); });
    for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) { const a = items[i][1], c = items[j][1]; if (Math.min(a.r, c.r) - Math.max(a.x, c.x) > 1 && Math.min(a.b, c.b) - Math.max(a.y, c.y) > 1) out.push(items[i][0] + ' overlaps ' + items[j][0]); }
    for (const [n, a] of items) if (a.x < -1 || a.r > innerWidth + 1 || a.y < -1 || a.b > innerHeight + 1) out.push(n + ' is cut by the window');
    document.querySelectorAll('#buildpane>[data-mvz="float"]').forEach(e => { const a = R(e); if (!vis(e)) return; if (a.x < 0 || a.r > innerWidth || a.y < 0 || a.b > innerHeight) out.push('a floating panel is off screen'); if (a.x < pr.left - 1 || a.r > pr.right + 1 || a.y < pr.top - 1) out.push('a floating panel is off the Build page (over the header or an edge panel)'); });
    if (room.r - room.x < 440) out.push('the page is left only ' + Math.round(room.r - room.x) + ' px');
    if (document.documentElement.scrollWidth > innerWidth || document.body.scrollWidth > innerWidth) out.push('the page scrolls sideways');
    const vb = document.querySelector('#vizbox'); if (vis(vb)) { const v = R(vb); if (v.x < room.x - 1 || v.r > room.r + 1) out.push('the chart is wider than the room it has'); }
    return out;
  });
  const marks = p => p.evaluate(() => ({mvz: document.querySelectorAll('[data-mvz],[data-mvflow]').length, on: document.body.classList.contains('mvon'), attrs: Object.keys(document.body.dataset).filter(k => /^mv/.test(k)), vars: ['--mvt', '--mvb', '--mvl', '--mvr'].filter(k => document.body.style.getPropertyValue(k)), saved: localStorage.getItem('derpy-move')}));

  // ================================================================ 1. the rows and the page as shipped
  let p = await open();
  const R = await p.evaluate(() => ({mov: FORMS_ROWS.movables, zones: FORMS_ROWS.zones, tun: Object.fromEntries(FORMS_ROWS.move_tunings.map(r => [r.name, r.value])), api: Object.keys(FORMS.move), list: FORMS.move.list()}));
  const T = k => +R.tun[k];
  check('movables.csv names the Data panel, the sentence, the chart types, the Tools bar, the detail pane and the result table', ['data', 'sentence', 'charttype', 'toolbar', 'wiki', 'result'].every(id => R.mov.some(m => m.id === id)), R.mov.map(m => m.id));
  check('every movable row names an element, a title and a home that is a zone that accepts it', R.mov.every(m => m.selector && m.title && R.zones.some(z => z.zone === m.home && z.accepts.split(' ').includes(m.id))));
  check('zones.csv has left, right, top, bottom, float and beside the chart, each saying which panels it accepts', ['left', 'right', 'top', 'bottom', 'float', 'beside-left', 'beside-right'].every(z => R.zones.some(r => r.zone === z && r.accepts.trim())), R.zones.map(z => z.zone));
  check('every panel a zone accepts is a row of movables.csv', R.zones.every(z => z.accepts.split(/\s+/).filter(Boolean).every(id => R.mov.some(m => m.id === id))));
  check('the numbers are rows: snap distance, grid step, ghost opacity, settle time', ['snap', 'grid', 'ghost_opacity', 'settle_ms', 'ghost_ms', 'margin'].every(k => R.tun[k] !== undefined && !isNaN(+R.tun[k])), R.tun);
  check('FORMS.move has place, where, reset, arrange, list (and undo)', ['place', 'where', 'reset', 'arrange', 'list', 'undo'].every(k => R.api.includes(k)), R.api);
  check('list() gives every row with its zone; as shipped every panel is home', R.list.length === R.mov.length && R.list.every(x => x.zone === x.home));
  let m0 = await marks(p);
  check('as shipped nothing on the page is marked and nothing is saved', m0.mvz === 0 && !m0.on && m0.attrs.length === 0 && m0.vars.length === 0 && m0.saved === null, m0);
  const base = await boxes(p);
  check('the boxes the test compares are all on the page', BOXES.every(s => base[s] && base[s][2] > 0), base);
  check('as shipped: nothing overlaps, nothing is cut, no sideways scroll', (await layoutFaults(p)).length === 0, await layoutFaults(p));

  // ================================================================ 2. Arrange: from the header, from the keyboard
  check('the header has an Arrange button that says how to reach it by key', await p.evaluate(() => { const o = document.getElementById('mvopen'); return !!o && !!o.closest('header') && o.getClientRects().length > 0 && o.getAttribute('aria-pressed') === 'false' && /Alt\+M/.test(o.title) && o.getBoundingClientRect().right <= innerWidth; }));
  check('outside Arrange no grip is drawn', await p.evaluate(() => document.querySelectorAll('.mvgrip').length === 0 && document.getElementById('mvlayer').hidden));
  await p.click('#mvopen'); await p.waitForTimeout(250);
  const grips = await p.evaluate(() => [...document.querySelectorAll('.mvframe:not([hidden]) .mvgrip')].map(g => ({id: g.dataset.mvgrip, label: g.getAttribute('aria-label'), w: g.getBoundingClientRect().width, h: g.getBoundingClientRect().height})));
  check('Arrange (header button): a grip on every panel that is on the page', await p.evaluate(() => document.body.classList.contains('mvarrange') && document.getElementById('mvopen').getAttribute('aria-pressed') === 'true') && ['data', 'bar', 'sentence', 'charttype', 'sheets'].every(id => grips.some(g => g.id === id)), grips.map(g => g.id));
  check('each grip is a button with a name that says what it moves and where it is, at least 24 px tall', grips.every(g => /^Move .+, now: /.test(g.label) && g.h >= 24 && g.w >= 24), grips);
  check('each outline sits on its panel', await p.evaluate(() => [...document.querySelectorAll('.mvframe:not([hidden])')].every(f => { const m = FORMS.move.ROWS.movables.find(m => m.id === f.dataset.mvframe), e = document.querySelector(m.selector).getBoundingClientRect(), r = f.getBoundingClientRect(); return Math.abs(r.left - e.left) < 2 && Math.abs(r.width - e.width) < 2 && r.top >= e.top - 2; })));
  await shot(p, '01-arrange');
  // game feel: the grip answers a hover and a press
  const g0 = await rectOf(p, '[data-mvgrip="charttype"]');
  await p.mouse.move(g0.x + g0.w / 2, g0.y + g0.h / 2); await p.waitForTimeout(220);
  const hov = await p.evaluate(() => { const g = document.querySelector('[data-mvgrip="charttype"]'), f = g.closest('.mvframe'); return {t: getComputedStyle(g).transform, fb: getComputedStyle(f).borderTopStyle, cur: getComputedStyle(g).cursor}; });
  check('hover: the grip lifts and its outline turns solid', hov.t !== 'none' && hov.fb === 'solid' && hov.cur === 'grab', hov);
  await p.mouse.down(); await p.waitForTimeout(200);
  const prs = await p.evaluate(() => getComputedStyle(document.querySelector('[data-mvgrip="charttype"]')).transform);
  await p.mouse.up(); await p.waitForTimeout(100);
  check('press: the grip dips (a different transform from hover)', prs !== 'none' && prs !== hov.t, [hov.t, prs]);
  check('a click on a panel in Arrange moves nothing and focuses its grip', (await zoneOf(p, 'charttype')) === 'flow' && await p.evaluate(() => document.activeElement.dataset.mvgrip === 'charttype'));
  await p.mouse.move(700, 500);
  await p.click('[data-mvdone]'); await p.waitForTimeout(100);
  check('Done leaves Arrange and takes the grips away', await p.evaluate(() => !document.body.classList.contains('mvarrange') && document.querySelectorAll('.mvgrip').length === 0));
  await p.keyboard.press('Alt+m'); await p.waitForTimeout(200);
  check('Alt+M turns Arrange on and puts focus on a grip', await p.evaluate(() => document.body.classList.contains('mvarrange') && !!document.activeElement.dataset.mvgrip));
  check('turning Arrange on is said in the aria-live region', /Arrange on: \d+ panels can move/.test(await said(p)) && await p.evaluate(() => { const l = document.getElementById('mvlive'); return l.getAttribute('aria-live') === 'polite'; }), await said(p));
  await p.keyboard.press('Escape'); await p.waitForTimeout(100);
  check('Escape on a resting grip leaves Arrange', await p.evaluate(() => !document.body.classList.contains('mvarrange')));

  // ================================================================ 3. a real drag: ghost, lit zone, preview, eased settle
  await p.keyboard.press('Alt+m'); await p.waitForTimeout(200);
  let t = await target(p, 'sentence', 'top');
  const histBefore = await p.evaluate(() => HIST.i);
  await dragTo(p, 'sentence', {x: t.r.x + t.r.w * .7, y: t.r.y + 20}, true);
  let mid1 = await p.evaluate(() => { const g = document.querySelector('.mvghost'), l = document.querySelector('.mvland'), z = document.querySelector('.mvt.mvon'), src = document.querySelector('#buildpane>.shelves');
    return {ghost: !!g && g.getBoundingClientRect().width > 40, op: g && +getComputedStyle(g).opacity, clone: !!g && !!g.querySelector('.mvgclip > *'), dupIds: [...document.querySelectorAll('.mvghost [id]')].length, tr: g && getComputedStyle(g).transitionDuration, name: g && g.textContent,
      lit: z && z.dataset.mvt, pulse: z && getComputedStyle(z).animationName, zones: [...document.querySelectorAll('.mvt')].map(e => e.dataset.mvt), land: l && {zone: l.dataset.mvland, w: l.getBoundingClientRect().width, h: l.getBoundingClientRect().height, y: l.getBoundingClientRect().top, text: l.textContent},
      dim: +getComputedStyle(src).opacity, dragging: document.body.classList.contains('mvdragging'), carrying: FORMS.move.carrying, paneTop: document.querySelector('.main').getBoundingClientRect().top}; });
  check('drag: a ghost of the panel follows the pointer (a copy of it, with no second set of ids)', mid1.ghost && mid1.clone && mid1.dupIds === 0 && /Sentence/.test(mid1.name) && mid1.dragging && mid1.carrying === 'sentence', mid1);
  check('drag: the ghost has the opacity and the easing its rows give', Math.abs(mid1.op - T('ghost_opacity')) < .02 && mid1.tr.split(',')[0].trim() === (T('ghost_ms') / 1000) + 's', [mid1.op, mid1.tr]);
  check('drag: the zone it would snap to is lit and pulses, the others stay shown', mid1.lit === 'top' && mid1.pulse === 'mvzone' && ['top', 'bottom', 'beside-left', 'beside-right'].every(z => mid1.zones.includes(z)), mid1);
  check('drag: a preview shows the box the panel would take there', !!mid1.land && mid1.land.zone === 'top' && mid1.land.w > 400 && mid1.land.h > 20 && Math.abs(mid1.land.y - mid1.paneTop) < 2 && /Sentence lands here/.test(mid1.land.text), mid1.land);
  check('drag: the panel left behind is dimmed, not gone', mid1.dim < .5 && mid1.dim > 0, mid1.dim);
  await shot(p, '02-drag-top');
  await p.mouse.up(); await p.waitForTimeout(40);
  const anim = await p.evaluate(() => { const e = document.querySelector('#buildpane>.shelves'), a = e.getAnimations().find(a => a.effect && a.effect.getKeyframes().some(k => k.transform && k.transform !== 'none')); return a ? {ms: a.effect.getTiming().duration, ease: a.effect.getTiming().easing, shake: a.effect.getKeyframes().length > 2} : null; });
  check('release: the panel settles with a short eased move of the length its row gives', !!anim && anim.ms === T('settle_ms') && /cubic-bezier/.test(anim.ease) && !anim.shake, anim);
  await settle(p);
  const top1 = await p.evaluate(() => { const e = document.querySelector('#buildpane>.shelves').getBoundingClientRect(), m = document.querySelector('.main').getBoundingClientRect(), c = document.querySelector('.pane.center').getBoundingClientRect(); return {y: e.top, mainTop: m.top, b: e.bottom, paneTop: c.top, x: e.left, cx: c.left, w: e.width, cw: c.width}; });
  check('release: the sentence is in the top dock, across the top of the page', (await zoneOf(p, 'sentence')) === 'top' && Math.abs(top1.y - top1.mainTop) < 2 && Math.abs(top1.x - top1.cx) < 2 && top1.w > top1.cw - 30, top1);
  check('the page gives up the room: it starts where the dock ends', Math.abs(top1.paneTop - top1.b) < 2, top1);
  check('the move is said in the aria-live region', /Sentence: Top dock/.test(await said(p)), await said(p));
  check('the move is saved in localStorage "derpy-move" as rows', await p.evaluate(() => { const s = JSON.parse(localStorage.getItem('derpy-move')); return s && s.rows.length === 1 && s.rows[0].id === 'sentence' && s.rows[0].zone === 'top'; }));
  check('the panel was not taken out of the page: same parent, same place among its siblings', await p.evaluate(() => { const e = document.querySelector('.shelves'); return e.parentElement.id === 'buildpane' && e.previousElementSibling.classList.contains('bar') && e.nextElementSibling.id === 'keyset'; }));
  check('after the drag nothing is left behind (no ghost, no zones, no dimming)', await p.evaluate(() => !document.querySelector('.mvghost') && !document.querySelector('.mvt') && !document.querySelector('.mvsource') && !document.body.classList.contains('mvdragging')));
  check('a move is not a change to the sentence: the page\'s own undo history is untouched', (await p.evaluate(() => HIST.i)) === histBefore);
  check('after the drag: nothing overlaps, nothing is cut', (await layoutFaults(p)).length === 0, await layoutFaults(p));
  await shot(p, '03-sentence-top');

  // beside the chart, and the bottom dock
  t = await target(p, 'charttype', 'beside-right');
  await dragTo(p, 'charttype', mid(t.r)); await settle(p);
  const side = await p.evaluate(() => { const e = document.querySelector('#vizbar').getBoundingClientRect(), v = document.querySelector('#vizbox').getBoundingClientRect(), c = document.querySelector('.pane.center').getBoundingClientRect(); return {x: e.left, r: e.right, vr: v.right, cr: c.right, w: e.width, h: e.height, wraps: document.querySelector('#vizbar').dataset.mvflow}; });
  check('drag to beside the chart: the chart types stand in a column on the chart\'s right', (await zoneOf(p, 'charttype')) === 'beside-right' && side.x >= side.vr - 1 && side.r <= side.cr + 1 && side.wraps === 'column' && side.h > side.w * .6, side);
  t = await target(p, 'bar', 'bottom');
  await dragTo(p, 'bar', {x: t.c.x + t.c.w / 2, y: t.c.y + t.c.h / 2}); await settle(p);
  check('drag to a compass key: the build bar docks at the bottom', (await zoneOf(p, 'bar')) === 'bottom' && await p.evaluate(() => { const e = document.querySelector('#buildpane>.bar').getBoundingClientRect(); return Math.abs(e.bottom - Math.min(innerHeight, document.querySelector('.main').getBoundingClientRect().bottom)) < 2; }));
  check('three panels docked: nothing overlaps, nothing is cut', (await layoutFaults(p)).length === 0, await layoutFaults(p));
  await shot(p, '04-three-docked');

  // ================================================================ 4. nothing lost: the controls of moved panels work
  t = await target(p, 'data', 'right');
  await dragTo(p, 'data', mid(t.r)); await settle(p);
  const dr = await p.evaluate(() => { const e = document.querySelector('.pane.left').getBoundingClientRect(), c = document.querySelector('.pane.center').getBoundingClientRect(); return {r: e.right, x: e.left, w: e.width, cx: c.left, cr: c.right, iw: innerWidth}; });
  check('drag the Data panel to the right edge: it stands at the right at its own width, the page at the left', (await zoneOf(p, 'data')) === 'right' && Math.abs(dr.r - dr.iw) < 2 && dr.cx < 2 && dr.cr <= dr.x + 1 && Math.abs(dr.w - base['.pane.left'][2]) < 1 && dr.cr - dr.cx > 600, dr);
  await p.click('[data-mvdone]'); await p.waitForTimeout(150);
  const dim = await p.evaluate(() => { const o = [...document.querySelectorAll('#tree .obj[data-id]')].find(o => FB[o.dataset.id].role === 'dimension' && !state.rows.includes(o.dataset.id) && !state.vals.includes(o.dataset.id) && !state.filters.includes(o.dataset.id)); o.scrollIntoView({block: 'center'}); return o.dataset.id; });
  await p.dragAndDrop(`#tree .obj[data-id="${dim}"]`, '#sh-rows'); await p.waitForTimeout(400);
  check('a field dragged from the moved Data panel onto the moved sentence lands on it', await p.evaluate(id => state.rows.includes(id) && !!document.querySelector(`#sh-rows .chip[data-id="${id}"]`), dim), dim);
  check('the sentence is still in its dock after the page redrew', (await zoneOf(p, 'sentence')) === 'top' && await p.evaluate(() => document.querySelector('#buildpane>.shelves').dataset.mvz === 'top'));
  await p.click(`#sh-rows .chip[data-id="${dim}"]`, {button: 'right'}); await p.waitForTimeout(150);
  check('right-click on a piece in the moved sentence opens its menu, on screen', await p.evaluate(() => { const m = document.getElementById('ctxmenu'); if (!m || m.hidden) return false; const r = m.getBoundingClientRect(); return m.querySelectorAll('[role^=menuitem]').length > 1 && r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight; }));
  await p.click('#ctxmenu [role=menuitem]:has-text("Take off by")'); await p.waitForTimeout(250);
  check('the menu\'s choice works (the piece comes off)', await p.evaluate(id => !state.rows.includes(id), dim));
  await p.click(`#tree .obj[data-id="${dim}"]`, {button: 'right'}); await p.waitForTimeout(150);
  check('right-click on a field in the moved Data panel opens its menu, on screen', await p.evaluate(() => { const m = document.getElementById('ctxmenu'); if (!m || m.hidden) return false; const r = m.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; }));
  await p.keyboard.press('Escape'); await p.waitForTimeout(80);
  await p.click('#vizbar [data-viz="line"]'); await p.waitForTimeout(250);
  check('a chart type picked from the moved chart-type column draws that chart', await p.evaluate(() => state.viz === 'line'));
  await p.click('#vizbar [data-viz="bars"]'); await p.waitForTimeout(250);
  const wire0 = await p.evaluate(() => String(state.wiring));
  await p.click('#buildpane>.bar #wiretoggle'); await p.waitForTimeout(150);
  check('a button in the moved build bar works', (await p.evaluate(() => String(state.wiring))) !== wire0);
  await p.click('#buildpane>.bar #wiretoggle'); await p.waitForTimeout(100);
  check('with the Data panel moved: nothing overlaps, nothing is cut', (await layoutFaults(p)).length === 0, await layoutFaults(p));
  await shot(p, '05-moved-working');

  // ================================================================ 5. Undo, and Reset layout
  await p.click('#mvopen'); await p.waitForTimeout(200);
  check('the Undo button is ready after a move', await p.evaluate(() => !document.querySelector('#mvhud [data-mvundo]').disabled && FORMS.move.undoable >= 4));
  await p.click('#mvhud [data-mvundo]'); await settle(p);
  check('one press of Undo puts the last move back (the Data panel is at the left again)', (await zoneOf(p, 'data')) === 'left' && Math.abs((await rectOf(p, '.pane.left')).x) < 2 && /Undone: Data panel is back at left edge/.test(await said(p)), await said(p));
  const hist1 = await p.evaluate(() => HIST.i);
  await p.keyboard.press('Control+z'); await settle(p);
  check('Ctrl+Z in Arrange undoes the move before that (the build bar is home again)', (await zoneOf(p, 'bar')) === 'flow' && (await zoneOf(p, 'charttype')) === 'beside-right');
  check('Ctrl+Z in Arrange did not reach the page\'s own undo', (await p.evaluate(() => HIST.i)) === hist1 && !(await p.evaluate(() => document.getElementById('toast').classList.contains('on') && /Undone|Redone/.test(document.getElementById('toast').textContent))));
  // open the detail pane and move it, pin the Tools bar and move it: then Reset must still put every box back
  await p.click('[data-mvdone]');
  await p.click('#drawerbtn'); await p.waitForTimeout(200);
  await p.click('#adtab'); await p.waitForTimeout(150); await p.click('[data-addock]'); await p.waitForTimeout(250);
  await p.click('#mvopen'); await p.waitForTimeout(250);
  check('the detail pane and the pinned Tools bar get grips once they are on the page', await p.evaluate(() => ['wiki', 'toolbar'].every(id => { const f = document.querySelector(`[data-mvframe="${id}"]`); return f && !f.hidden; })));
  t = await target(p, 'wiki', 'left');
  await dragTo(p, 'wiki', mid(t.r)); await settle(p);
  t = await target(p, 'toolbar', 'left');
  await dragTo(p, 'toolbar', mid(t.r)); await settle(p);
  const edges = await p.evaluate(() => { const R = s => { const r = document.querySelector(s).getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; }; return {tool: R('#adbar'), wiki: R('.pane.right'), data: R('.pane.left'), page: R('.pane.center'), iw: innerWidth}; });
  check('drag the Tools bar and the detail pane to the left edge: Tools, detail, Data, page, in that order', (await zoneOf(p, 'toolbar')) === 'left' && (await zoneOf(p, 'wiki')) === 'left' && edges.tool[0] === 0 && edges.tool[1] <= edges.wiki[0] + 1 && edges.wiki[1] <= edges.data[0] + 1 && edges.data[1] <= edges.page[0] + 1 && edges.page[1] <= edges.iw, edges);
  // (Tools bar 320 + detail pane 390 + Data panel 310 leave the page 420 px at 1440, at the left exactly as they do at the right as shipped)
  check('everything at the left: nothing overlaps, nothing is cut', (await layoutFaults(p)).filter(f => !/left only/.test(f)).length === 0, await layoutFaults(p));
  await shot(p, '06-edges-left');
  check('with three edge panels open the page is too narrow for a column beside the chart: its panel is shown at home, the row is kept', (await zoneOf(p, 'charttype')) === 'beside-right' && await p.evaluate(() => !document.querySelector('#vizbar').dataset.mvz && document.querySelector('#buildpane>.shelves').dataset.mvz === 'top'));
  await p.evaluate(() => openDrawer(false)); await p.waitForTimeout(400);
  check('and when there is room again (the detail pane closed) the column is back', await p.evaluate(() => document.querySelector('#vizbar').dataset.mvz === 'beside-right') && (await layoutFaults(p)).length === 0, await layoutFaults(p));
  await p.evaluate(() => openDrawer(true)); await p.waitForTimeout(300);
  await p.evaluate(() => { document.querySelector('.pane.right .wclose, .pane.right [data-close], #wiki .x') ; });
  await p.click('#mvhud [data-mvreset]'); await settle(p);
  check('Reset layout: every row is home again', await p.evaluate(() => FORMS.move.list().every(x => x.zone === x.home)) && /Layout reset/.test(await said(p)));
  // put the page's own switches back as they shipped, then compare the boxes
  await p.click('[data-mvdone]'); await p.evaluate(() => { openDrawer(false); document.querySelector('[data-adclose]').click(); document.querySelector('.pane.center').scrollTop = 0; }); await p.waitForTimeout(500);
  const after = await boxes(p);
  check('Reset layout: every box is back within 1 px of where it shipped', same(base, after).length === 0, same(base, after).map(s => [s, base[s], after[s]]));
  m0 = await marks(p);
  check('Reset layout: every mark this module made is off the page, and nothing stays saved', m0.mvz === 0 && !m0.on && m0.attrs.length === 0 && m0.vars.length === 0 && m0.saved === null, m0);
  await p.click('#mvopen'); await p.waitForTimeout(150); await p.click('#mvhud [data-mvundo]'); await settle(p);
  check('Reset itself is one move: Undo brings the arrangement back', (await zoneOf(p, 'sentence')) === 'top' && (await zoneOf(p, 'charttype')) === 'beside-right' && (await zoneOf(p, 'toolbar')) === 'left');
  await p.evaluate(() => FORMS.move.reset()); await settle(p);
  check('FORMS.move.reset() does the same', await p.evaluate(() => FORMS.move.list().every(x => x.zone === x.home)) && (await marks(p)).mvz === 0);

  // ================================================================ 6. outside every zone: back it goes, with a still "no"
  const hdr = await rectOf(p, 'header');
  const refused0 = await p.evaluate(() => FORMS.move.refused);
  await dragTo(p, 'sentence', {x: hdr.x + hdr.w * .4, y: hdr.y + 12}, true);
  const over = await p.evaluate(() => { const g = document.querySelector('.mvghost'); const r = g.getBoundingClientRect(); return {no: g.classList.contains('mvno'), text: g.textContent, land: !!document.querySelector('.mvland'), lit: !!document.querySelector('.mvt.mvon'), inWin: r.top >= 0 && r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight}; });
  check('held outside every zone: the ghost says it is not a place, and no zone or preview is lit', over.no && /Not a place/.test(over.text) && !over.land && !over.lit, over);
  check('at the window\'s edge the ghost stays inside the window, so what it says can be read', over.inWin, over);
  await shot(p, '07-outside-zone');
  await p.mouse.up(); await p.waitForTimeout(60);
  const no = await p.evaluate(() => { const e = document.querySelector('#buildpane>.shelves'), cs = getComputedStyle(e); const kf = [...document.styleSheets].flatMap(s => { try { return [...s.cssRules]; } catch (x) { return []; } }).find(r => r.type === CSSRule.KEYFRAMES_RULE && r.name === 'mvnope');
    return {cls: e.classList.contains('mvnope'), anim: cs.animationName, kf: kf ? kf.cssText : '', moving: e.getAnimations().some(a => a.effect.getKeyframes().some(k => (k.transform && k.transform !== 'none') || k.translate || k.left)), x: e.getBoundingClientRect().left}; });
  check('dropped outside every zone: it stays where it was', (await zoneOf(p, 'sentence')) === 'flow' && (await p.evaluate(() => FORMS.move.refused)) === refused0 + 1);
  check('the "no" cue is a red outline that fades, and nothing shakes (no transform in it)', no.cls && no.anim === 'mvnope' && /outline/.test(no.kf) && !/transform|translate|left|margin/.test(no.kf) && !no.moving, no);
  check('the refusal is said, with where it can go', /Sentence stays where it was: that is not a place for it\. It can go to .*top dock/.test(await said(p)), await said(p));
  await p.waitForTimeout(500);
  const xs = []; for (let i = 0; i < 4; i++) { xs.push((await rectOf(p, '#buildpane>.shelves')).x); await p.waitForTimeout(40); }
  check('after the "no" the panel is exactly where it shipped', same(base, await boxes(p)).filter(s => s !== '#mvopen').length === 0 && new Set(xs).size === 1, same(base, await boxes(p)));
  const dataHome = await rectOf(p, '.pane.left');
  await dragTo(p, 'data', {x: 700, y: 240}); await p.waitForTimeout(300);
  check('the Data panel dropped in the middle of the page (not an edge) goes back too', (await zoneOf(p, 'data')) === 'left' && Math.abs((await rectOf(p, '.pane.left')).x - dataHome.x) < 1 && (await p.evaluate(() => FORMS.move.refused)) === refused0 + 2);
  check('a refused drop is not a move: there is nothing new to undo', await p.evaluate(() => FORMS.move.list().every(x => x.zone === x.home)));
  check('place() refuses a zone that does not accept the panel', await p.evaluate(() => { const a = FORMS.move.place('data', 'float'), c = FORMS.move.place('sheets', 'beside-left'), d = FORMS.move.place('nope', 'top'); return !a.ok && !c.ok && !d.ok && !!a.why && FORMS.move.where('data').zone === 'left'; }));
  await p.waitForTimeout(600);

  // ================================================================ 7. floating: snap to edges and to each other, the grid, on screen
  const fr = await p.evaluate(() => { const c = document.querySelector('.pane.center').getBoundingClientRect(), m = document.querySelector('.main').getBoundingClientRect(); return {x0: c.left, x1: c.left + document.querySelector('.pane.center').clientWidth, y0: m.top, y1: Math.min(m.bottom, innerHeight)}; });
  await pickUp(p, 'charttype'); await p.mouse.move(fr.x0 + 420, fr.y0 + 330, {steps: 8}); await p.waitForTimeout(80);
  let L = await rectOf(p, '.mvland');
  check('held over the page, away from every dock: a floating preview shows where it would land', !!L && await p.evaluate(() => document.querySelector('.mvland').dataset.mvland === 'float' && /Float here/.test(document.querySelector('.mvghost').textContent)), L);
  check('held over no dock the ghost tilts a little (full motion)', await p.evaluate(() => /rotate/.test(document.querySelector('.mvghost').style.transform)));
  check('away from any edge the floating place sits on the grid', L && L.x % T('grid') === 0 && L.y % T('grid') === 0, L);
  await p.mouse.up(); await settle(p);
  let fl = await rectOf(p, '#vizbar');
  check('let go: the chart types float exactly where the preview was', (await zoneOf(p, 'charttype')) === 'float' && Math.abs(fl.x - L.x) < 1 && Math.abs(fl.y - L.y) < 1 && await p.evaluate(() => getComputedStyle(document.querySelector('#vizbar')).position === 'fixed'), [fl, L]);
  check('a floating panel takes no room from the page', await p.evaluate(() => !document.body.style.getPropertyValue('--mvt') && !document.body.style.getPropertyValue('--mvr')));
  // snap to the page's left edge: aim a few pixels (less than the snap distance) off it
  const edgeX = fr.x0 + T('margin');
  await pickUp(p, 'charttype'); await p.mouse.move(fr.x0 + 300, fr.y0 + 400, {steps: 6}); await p.waitForTimeout(60);
  let pt = {x: fr.x0 + 300, y: fr.y0 + 400}; L = await rectOf(p, '.mvland');
  // the preview follows the pointer one to one, so shifting the pointer shifts the preview by the same amount
  const aim = async (dx, dy) => { pt = {x: pt.x + dx, y: pt.y + dy}; await p.mouse.move(pt.x, pt.y, {steps: 4}); await p.waitForTimeout(60); return rectOf(p, '.mvland'); };
  const raw = await p.evaluate(() => { const g = document.querySelector('.mvghost').getBoundingClientRect(); return {x: g.left}; });
  L = await aim(edgeX + (T('snap') - 4) - L.x - (L.x - Math.round(L.x)), 0);
  check('within the snap distance of the page\'s edge the preview snaps to the edge', L && Math.abs(L.x - edgeX) < .01 && await p.evaluate(() => /snapped/.test(document.querySelector('.mvghost').textContent)), [L, edgeX, raw]);
  L = await aim(T('snap') + 14, 0);
  check('further than the snap distance it lets go of the edge', L && L.x > edgeX + T('snap') && L.x % T('grid') === 0, [L, edgeX]);
  await aim(-(T('snap') + 14), 0); L = await rectOf(p, '.mvland');
  await p.mouse.up(); await settle(p);
  fl = await rectOf(p, '#vizbar');
  check('let go near the edge: the floating panel is snapped to it', Math.abs(fl.x - edgeX) < 1 && (await where(p, 'charttype')).x === edgeX, [fl, edgeX]);
  // snap to each other: the build bar floats, then is carried to just right of the chart types
  await place(p, 'charttype', 'float', {x: fr.x0 + 80, y: fr.y0 + 240}); await settle(p);
  fl = await rectOf(p, '#vizbar');
  await pickUp(p, 'bar'); pt = {x: fr.x0 + 500, y: fr.y0 + 300}; await p.mouse.move(pt.x, pt.y, {steps: 6}); await p.waitForTimeout(60); L = await rectOf(p, '.mvland');
  const wantY = fl.b + T('gap');
  L = await aim(fl.x + 5 - L.x, wantY + 6 - L.y);
  check('carried within the snap distance of another floating panel it snaps under it and in line with it', L && Math.abs(L.x - fl.x) < 1 && Math.abs(L.y - wantY) < 1 && L.y % T('grid') !== 0, [L, wantY, fl]);
  await shot(p, '08-float-snap');
  await p.mouse.up(); await settle(p);
  const fb = await rectOf(p, '#buildpane>.bar');
  check('let go: the two floating panels sit one under the other with the gap between them, not overlapping', (await zoneOf(p, 'bar')) === 'float' && Math.abs(fb.x - fl.x) < 1 && Math.abs(fb.y - wantY) < 1 && fb.y >= fl.b, [fb, fl]);
  check('FORMS.move.snapFloat is the same rule (edge, neighbour, grid)', await p.evaluate(([s, g, m]) => { const a = FORMS.move.snapFloat('sentence', m + s - 1, 403, 300, 100), c = FORMS.move.snapFloat('sentence', 643, 403, 300, 100); return a.x === m && a.snapped && c.x % g === 0 && c.y % g === 0 && !c.snapped; }, [T('snap'), T('grid'), Math.round(fr.x0) + T('margin')]));
  // resize: floating panels are put back inside the window
  await place(p, 'charttype', 'float', {x: 1200, y: 780}); await settle(p);
  await p.setViewportSize({width: 1100, height: 700}); await p.waitForTimeout(400);
  const off = await p.evaluate(() => [...document.querySelectorAll('#buildpane>[data-mvz="float"]')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }));
  check('after the window shrinks every floating panel is still wholly on screen', off.length === 2 && off.every(r => r[0] >= 0 && r[1] >= 0 && r[2] <= 1100 && r[3] <= 700), off);
  await shot(p, '09-float-resized');
  await p.setViewportSize({width: 1440, height: 900}); await p.waitForTimeout(300);
  await p.evaluate(() => FORMS.move.reset()); await settle(p);

  // ================================================================ 8. keyboard only
  await p.evaluate(() => FORMS.move.arrange(false)); await p.mouse.move(5, 5);
  await p.keyboard.press('Alt+m'); await p.waitForTimeout(200);
  check('keyboard: Alt+M lands on the first grip (the Data panel)', await p.evaluate(() => document.activeElement.dataset.mvgrip === 'data'));
  await p.keyboard.press('ArrowRight');
  let heard = await said(p);
  check('ArrowRight carries the Data panel toward the right edge: the zone is said, lit and previewed, nothing has moved yet', /Over: Right edge/.test(heard) && (await zoneOf(p, 'data')) === 'left' && await p.evaluate(() => FORMS.move.carrying === 'data' && document.querySelector('.mvt.mvon').dataset.mvt === 'right' && !!document.querySelector('.mvland') && !!document.querySelector('.mvc.mvon')), heard);
  await shot(p, '10-keyboard-carry');
  await p.keyboard.press('Enter'); await settle(p);
  heard = await said(p);
  check('Enter drops it: the Data panel is at the right edge, and that is said', (await zoneOf(p, 'data')) === 'right' && Math.abs((await rectOf(p, '.pane.left')).r - 1440) < 2 && /Data panel: Right edge/.test(heard), heard);
  check('focus stays on the grip after the drop', await p.evaluate(() => document.activeElement.dataset.mvgrip === 'data'));
  await p.keyboard.press('ArrowRight');
  check('an arrow with no zone that way moves nothing and says so', /no zone further right/.test(await said(p)) && await p.evaluate(() => FORMS.move.carrying === null));
  // Tab to the sentence's grip
  for (let i = 0; i < 12 && await p.evaluate(() => document.activeElement.dataset.mvgrip !== 'sentence'); i++) await p.keyboard.press('Tab');
  check('Tab reaches the sentence\'s grip', await p.evaluate(() => document.activeElement.dataset.mvgrip === 'sentence'));
  await p.keyboard.press('ArrowUp'); heard = await said(p);
  check('ArrowUp: over the top dock', /Over: Top dock/.test(heard) && await p.evaluate(() => FORMS.move.carrying === 'sentence'), heard);
  await p.keyboard.press('ArrowRight'); heard = await said(p);
  check('ArrowRight from there: over beside the chart (right)', /Over: Beside the chart \(right\)/.test(heard), heard);
  await p.keyboard.press('Escape'); heard = await said(p);
  check('Escape cancels: the sentence has not moved, Arrange is still on, and that is said', (await zoneOf(p, 'sentence')) === 'flow' && /Cancelled: Sentence stays in its place/.test(heard) && await p.evaluate(() => document.body.classList.contains('mvarrange') && FORMS.move.carrying === null && !document.querySelector('.mvt')), heard);
  await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter'); await settle(p);
  check('ArrowDown then Enter: the sentence docks at the bottom', (await zoneOf(p, 'sentence')) === 'bottom' && /Sentence: Bottom dock/.test(await said(p)));
  await p.keyboard.press('f'); await settle(p);
  check('F floats the panel, over the page', (await zoneOf(p, 'sentence')) === 'float' && await p.evaluate(() => { const r = document.querySelector('#buildpane>.shelves').getBoundingClientRect(); return r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight; }));
  const f0 = await where(p, 'sentence');
  await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowUp'); await p.waitForTimeout(150);
  const f1 = await where(p, 'sentence');
  check('arrows nudge a floating panel by the step its row gives, and say where it is', f1.x === f0.x + 2 * T('nudge') && f1.y === f0.y - T('nudge') && /Sentence floating at \d+, \d+/.test(await said(p)), [f0, f1]);
  await p.keyboard.press('Control+z'); await p.waitForTimeout(300);
  const f2 = await where(p, 'sentence');
  check('a run of nudges is one move: one Ctrl+Z puts the panel back where it floated first', f2.zone === 'float' && f2.x === f0.x && f2.y === f0.y, [f0, f2]);
  await p.keyboard.press('Home'); await settle(p);
  check('Home sends the panel home', (await zoneOf(p, 'sentence')) === 'flow');
  check('keyboard moves: nothing overlaps, nothing is cut', (await layoutFaults(p)).length === 0, await layoutFaults(p));
  // focus leaving a carried panel's grip puts it down
  await p.keyboard.press('ArrowUp'); await p.keyboard.press('Tab'); await p.waitForTimeout(120);
  check('Tab away while carrying puts the panel down where it was', await p.evaluate(() => FORMS.move.carrying === null) && (await zoneOf(p, 'sentence')) === 'flow');

  // ---- a controller: the same through forms/pad.js (its own actions, as its buttons call them)
  await p.focus('[data-mvgrip="charttype"]');
  check('pad: Arrange is a region of the controller (its rows are in move_pad.csv)', await p.evaluate(() => FORMS.pad.regions().includes('arrange') && FORMS_ROWS.move_pad.length >= 2));
  await p.evaluate(() => FORMS.pad.act('confirm', null, 'pad')); await p.waitForTimeout(120);
  check('pad: A on a grip picks the panel up', await p.evaluate(() => FORMS.move.carrying === 'charttype' && FORMS.pad.regions().includes('arrange-carry')));
  await p.evaluate(() => FORMS.pad.dir(0, -1)); heard = await said(p);
  check('pad: the D-pad chooses the zone (up: the top dock), said aloud', /Over: Top dock/.test(heard) && await p.evaluate(() => document.activeElement.dataset.mvgrip === 'charttype'), heard);
  await p.evaluate(() => FORMS.pad.act('back', null, 'pad')); await p.waitForTimeout(120);
  check('pad: B cancels', await p.evaluate(() => FORMS.move.carrying === null) && (await zoneOf(p, 'charttype')) === 'flow' && await p.evaluate(() => document.body.classList.contains('mvarrange')));
  await p.evaluate(() => { FORMS.pad.act('confirm', null, 'pad'); FORMS.pad.dir(0, -1); FORMS.pad.act('confirm', null, 'pad'); }); await settle(p);
  check('pad: A, up, A docks the chart types at the top', (await zoneOf(p, 'charttype')) === 'top');
  await p.evaluate(() => FORMS.pad.dir(0, 1)); await p.waitForTimeout(120);
  check('pad: with nothing carried the D-pad moves focus between grips and the bar, never to what lies under them, and moves no panel', (await zoneOf(p, 'charttype')) === 'top' && await p.evaluate(() => document.getElementById('mvlayer').contains(document.activeElement) && document.activeElement.dataset.mvgrip !== 'charttype' && FORMS.move.carrying === null), await p.evaluate(() => document.activeElement.outerHTML.slice(0, 120)));
  await p.evaluate(() => FORMS.pad.using('mouse'));
  await p.evaluate(() => FORMS.move.arrange(false));

  // ================================================================ 9. Ctrl+Z outside Arrange; other tabs
  await p.evaluate(() => { document.getElementById('mvpill').hidden = true; });
  const chip = await p.evaluate(() => state.rows[state.rows.length - 1]);
  await p.click(`#sh-rows .chip[data-id="${chip}"]`, {button: 'right'}); await p.click('#ctxmenu [role=menuitem]:has-text("Take off by")'); await p.waitForTimeout(250);
  const h0 = await p.evaluate(() => HIST.i);
  await p.evaluate(() => document.activeElement && document.activeElement.blur());
  await p.keyboard.press('Control+z'); await p.waitForTimeout(300);
  check('outside Arrange Ctrl+Z is the page\'s own undo: the piece comes back and no panel moves', (await p.evaluate(() => HIST.i)) === h0 - 1 && await p.evaluate(id => state.rows.includes(id), chip) && (await zoneOf(p, 'charttype')) === 'top' && (await zoneOf(p, 'data')) === 'right');
  await place(p, 'bar', 'bottom'); await p.waitForTimeout(200);
  check('a move outside Arrange leaves an Undo button up, saying what moved', await p.evaluate(() => { const l = document.getElementById('mvpill'); return !l.hidden && /Build bar: Bottom dock/.test(l.textContent) && !!l.querySelector('[data-mvundo]'); }));
  await p.click('#mvpill [data-mvundo]'); await settle(p);
  check('that Undo button puts the move back with one press, and goes away', (await zoneOf(p, 'bar')) === 'flow' && await p.evaluate(() => document.getElementById('mvpill').hidden));
  await p.evaluate(() => switchTab('dash')); await p.waitForTimeout(300);
  const offTab = await p.evaluate(() => ({mvz: document.querySelectorAll('[data-mvz]').length, attrs: Object.keys(document.body.dataset).filter(k => /^mv/.test(k)), b: document.body.classList.contains('mvb'), on: document.body.classList.contains('mvon'), btn: getComputedStyle(document.getElementById('mvopen')).visibility, mt: getComputedStyle(document.querySelector('.pane.center')).marginTop}));
  check('on another tab the page is as it ships: no panel is placed, no room is taken, no Arrange button', offTab.mvz === 0 && offTab.attrs.length === 0 && !offTab.b && !offTab.on && offTab.btn === 'hidden' && offTab.mt === '0px', offTab);
  await p.keyboard.press('Alt+m'); await p.waitForTimeout(150);
  check('Arrange does not turn on away from Build', await p.evaluate(() => !document.body.classList.contains('mvarrange')));
  await p.evaluate(() => switchTab('build')); await p.waitForTimeout(400);
  check('back on Build the arrangement is as it was left', await p.evaluate(() => document.querySelector('#vizbar').dataset.mvz === 'top' && document.body.dataset.mvdata === 'right'));

  // ================================================================ 10. kept across a reload; ?move=off
  await place(p, 'sentence', 'float', {x: 480, y: 320}); await place(p, 'sheets', 'bottom'); await settle(p);
  const kept = await p.evaluate(() => JSON.stringify(FORMS.move.list().map(x => [x.id, x.zone, x.pos, x.x, x.y])));
  const keptBoxes = await boxes(p);
  const ctx = p.context();
  await p.close(); p = await open(null, '', ctx);
  check('after a reload every panel is where it was left', (await p.evaluate(() => JSON.stringify(FORMS.move.list().map(x => [x.id, x.zone, x.pos, x.x, x.y])))) === kept, kept);
  const keptAfter = await boxes(p);
  check('after a reload the boxes are where they were (within 1 px)', same(keptBoxes, keptAfter).length === 0, same(keptBoxes, keptAfter).map(s => [s, keptBoxes[s], keptAfter[s]]));
  check('after a reload: nothing overlaps, nothing is cut', (await layoutFaults(p)).length === 0, await layoutFaults(p));
  await shot(p, '11-after-reload');
  const savedRows = await p.evaluate(() => localStorage.getItem('derpy-move'));
  await p.close(); p = await open(null, '?move=off', ctx);
  const offm = await marks(p);
  check('?move=off: every panel is home and the page is unmarked, though rows are saved', await p.evaluate(() => FORMS.move.OFF && FORMS.move.list().every(x => x.zone === x.home)) && offm.mvz === 0 && !offm.on && offm.attrs.length === 0 && offm.vars.length === 0 && offm.saved === savedRows && !!savedRows, offm);
  check('?move=off: the boxes are where they shipped', same(base, await boxes(p)).filter(s => s !== '#mvopen').length === 0, same(base, await boxes(p)));
  await p.keyboard.press('Alt+m'); await p.waitForTimeout(150);
  check('?move=off: no Arrange button, no key, no grips; place() and arrange() refuse', await p.evaluate(() => !document.getElementById('mvopen') && !document.body.classList.contains('mvarrange') && FORMS.move.arrange(true) === false && FORMS.move.place('sentence', 'top').ok === false && FORMS.move.where('sentence').zone === 'flow' && document.querySelectorAll('[data-mvz]').length === 0));
  check('?move=off: the saved rows are left exactly as they were', (await p.evaluate(() => localStorage.getItem('derpy-move'))) === savedRows);
  await p.close(); p = await open(null, '', ctx);
  await p.evaluate(() => { localStorage.setItem('derpy-move', JSON.stringify({v: 1, rows: [{id: 'data', zone: 'float'}, {id: 'ghost', zone: 'top'}, {id: 'sheets', zone: 'beside-left'}, {id: 'bar', zone: 'top', pos: 0}]})); });
  await p.close(); p = await open(null, '', ctx);
  check('a saved row for a panel or zone the rows do not allow is dropped, the rest are kept', await p.evaluate(() => FORMS.move.where('data').zone === 'left' && FORMS.move.where('sheets').zone === 'flow' && FORMS.move.where('bar').zone === 'top'));
  await p.evaluate(() => { localStorage.setItem('derpy-move', '{not json'); }); await p.close(); p = await open(null, '', ctx);
  check('a saved value that is not rows is ignored', await p.evaluate(() => FORMS.move.list().every(x => x.zone === x.home)));
  await ctx.close();

  // ================================================================ 11. 1280, 1440 and 1920: no overlap, no clipping, no sideways scroll
  for (const [w, h] of [[1280, 800], [1440, 900], [1920, 1080]]) {
    p = await open({viewport: {width: w, height: h}});
    check(`${w}x${h} as shipped: the Arrange button is on screen and nothing overlaps`, (await layoutFaults(p)).length === 0 && await p.evaluate(() => { const r = document.getElementById('mvopen').getBoundingClientRect(); return r.width > 0 && r.left >= 0 && r.right <= innerWidth && r.bottom <= document.querySelector('header').getBoundingClientRect().bottom + 1; }), await layoutFaults(p));
    const hh = (await rectOf(p, 'header')).h;
    await p.evaluate(() => FORMS.move.arrange(true)); await p.waitForTimeout(200);
    check(`${w}x${h} Arrange: every grip and the bar are on screen`, await p.evaluate(() => [...document.querySelectorAll('.mvframe:not([hidden]) .mvgrip'), document.getElementById('mvhud')].every(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight; })));
    await p.evaluate(() => FORMS.move.arrange(false));
    // A: docks all round and the Data panel at the right
    const A = await p.evaluate(() => ['data:right', 'sentence:top', 'charttype:beside-right', 'bar:bottom', 'sheets:bottom'].map(s => FORMS.move.place(...s.split(':')).ok)); await settle(p);
    check(`${w}x${h} docks all round: placed, nothing overlaps, nothing is cut, no sideways scroll`, A.every(Boolean) && (await layoutFaults(p)).length === 0, [A, await layoutFaults(p)]);
    check(`${w}x${h} docks all round: the header keeps its height`, Math.abs((await rectOf(p, 'header')).h - hh) < 1);
    const clipped = await p.evaluate(() => [...document.querySelectorAll('#buildpane>[data-mvz]')].filter(e => { const o = getComputedStyle(e); return (e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1) && !/auto|scroll/.test(o.overflowY); }).map(e => [e.id || e.className, e.scrollHeight, e.clientHeight, getComputedStyle(e).overflowY]));
    const whole = await p.evaluate(() => { const e = document.querySelector('#buildpane>.shelves'); return [e.scrollHeight, e.clientHeight]; });
    check(`${w}x${h} docks all round: the sentence is shown whole in its dock (all three rows, nothing spilling under it)`, whole[0] <= whole[1] + 1 && whole[1] > 120, whole);
    check(`${w}x${h} docks all round: no docked panel spills out of its box (each shows all it holds or scrolls inside itself)`, clipped.length === 0, clipped);
    await shot(p, `12-${w}-docks`);
    // B: both columns beside the chart, a table as the view, the result table docked
    await p.evaluate(() => FORMS.move.reset()); await p.click('#vizbar [data-viz="table"]'); await p.waitForTimeout(300);
    check(`${w}x${h} the result table is a panel once the view is a table`, await p.evaluate(() => FORMS.move.list().find(x => x.id === 'result').present));
    const B = await p.evaluate(() => ['charttype:beside-left', 'bar:beside-right', 'result:bottom'].map(s => FORMS.move.place(...s.split(':')))); await settle(p);
    check(`${w}x${h} columns both sides and the result table below: nothing overlaps, nothing is cut`, B.every(r => r.ok) && (await layoutFaults(p)).length === 0 && await p.evaluate(() => { const r = document.querySelector('#reswrap').getBoundingClientRect(); return r.height > 40 && Math.abs(r.bottom - Math.min(innerHeight, document.querySelector('.main').getBoundingClientRect().bottom)) < 2 && document.querySelectorAll('#res tr').length > 2; }), [B, await layoutFaults(p)]);
    await shot(p, `13-${w}-columns-table`);
    await p.evaluate(() => FORMS.move.reset()); await p.click('#vizbar [data-viz="bars"]'); await p.waitForTimeout(200);
    // C: the detail pane open and at the left, the Tools bar pinned and at the left, panels floating
    await p.click('#drawerbtn'); await p.click('#adtab'); await p.waitForTimeout(150); await p.click('[data-addock]'); await p.waitForTimeout(250);
    const C = await p.evaluate(() => [FORMS.move.place('wiki', 'left'), FORMS.move.place('toolbar', 'left'), FORMS.move.place('sentence', 'float', {x: 5000, y: 5000}), FORMS.move.place('charttype', 'float', {x: -500, y: -500})].map(r => r.ok)); await settle(p);
    const faults = await layoutFaults(p);
    // under 1260 px the page's own rule floats the detail pane over the page: that overlap is the page's, by design; and the
    // room the three edge panels leave the page is the same at the left as it ships at the right
    const mine = faults.filter(f => !(w < 1260 && /^page overlaps wiki$/.test(f)) && !/^the page is left only/.test(f));
    check(`${w}x${h} detail pane and Tools bar at the left, two panels floating: nothing overlaps, nothing is cut or off screen`, C.every(Boolean) && mine.length === 0, [C, faults]);
    await shot(p, `14-${w}-edges-floats`);
    await p.context().close();
  }
  // a window too narrow for a column beside the chart refuses it, and says why
  p = await open({viewport: {width: 1100, height: 760}});
  const narrow = await p.evaluate(() => { const a = FORMS.move.place('charttype', 'beside-left'), c = FORMS.move.place('bar', 'beside-right'); return [a.ok, c.ok, c.why]; }); await settle(p);
  check('a second column that would leave the chart too little room is refused, with the reason', narrow[0] === true && narrow[1] === false && /No room/.test(narrow[2]) && (await layoutFaults(p)).filter(f => !/left only/.test(f)).length === 0, [narrow, await layoutFaults(p)]);
  await p.setViewportSize({width: 900, height: 700}); await p.waitForTimeout(400);
  check('below the narrowest width every panel is shown at home (the rows are kept)', await p.evaluate(() => document.querySelectorAll('[data-mvz]').length === 0 && FORMS.move.where('charttype').zone === 'beside-left') && (await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth)));
  await p.context().close();

  // ================================================================ 12. reduced motion: at once, with steady outlines
  p = await open({reducedMotion: 'reduce'});
  await p.evaluate(() => FORMS.move.arrange(true)); await p.waitForTimeout(200);
  t = await target(p, 'sentence', 'bottom');
  await dragTo(p, 'sentence', {x: 800, y: 330}, true);
  check('reduced motion: held over no dock the ghost does not tilt', await p.evaluate(() => !!document.querySelector('.mvland.mvfloat') && !/rotate/.test(document.querySelector('.mvghost').style.transform)));
  await p.mouse.move(mid(t.r).x, mid(t.r).y, {steps: 8}); await p.waitForTimeout(60);
  const rm1 = await p.evaluate(() => { const g = document.querySelector('.mvghost'), z = document.querySelector('.mvt.mvon'), l = document.querySelector('.mvland'); return {tr: getComputedStyle(g).transitionDuration, rot: /rotate/.test(g.style.transform), zone: z && getComputedStyle(z).animationName, land: l && getComputedStyle(l).animationName, calm: document.body.classList.contains('mvcalm')}; });
  check('reduced motion: the ghost follows without easing or tilt, the zone and preview do not pulse', /^0s/.test(rm1.tr) && !rm1.rot && rm1.zone === 'none' && rm1.land === 'none' && rm1.calm, rm1);
  await p.mouse.up();
  const rm2 = await p.evaluate(() => { const e = document.querySelector('#buildpane>.shelves'), r = e.getBoundingClientRect(); return {anims: e.getAnimations().length, steady: e.classList.contains('mvsteady'), pulse: e.classList.contains('mvpulse'), b: r.bottom, want: Math.min(innerHeight, document.querySelector('.main').getBoundingClientRect().bottom), zone: FORMS.move.where('sentence').zone}; });
  check('reduced motion: the move is instant (no animation at all) and marked by a steady outline', rm2.zone === 'bottom' && rm2.anims === 0 && rm2.steady && !rm2.pulse && Math.abs(rm2.b - rm2.want) < 2, rm2);
  const hd = await rectOf(p, 'header');
  await dragTo(p, 'sentence', {x: hd.x + 300, y: hd.y + 10}); await p.waitForTimeout(40);
  const rm3 = await p.evaluate(() => { const e = document.querySelector('#buildpane>.shelves'); return {refused: e.classList.contains('mvrefused'), nope: e.classList.contains('mvnope'), anims: e.getAnimations().length, ghost: !!document.querySelector('.mvghost'), zone: FORMS.move.where('sentence').zone}; });
  check('reduced motion: the "no" is a steady red outline, the ghost is gone at once', rm3.refused && !rm3.nope && rm3.anims === 0 && !rm3.ghost && rm3.zone === 'bottom', rm3);
  await p.evaluate(() => FORMS.move.reset());
  check('reduced motion: Reset is instant too', await p.evaluate(() => document.querySelector('#buildpane>.shelves').getAnimations().length === 0 && document.querySelectorAll('[data-mvz]').length === 0));
  await p.context().close();
  // the page's own Less motion switch counts as reduced motion
  p = await open(); await p.evaluate(() => FEEL.setLess(true)); await place(p, 'sentence', 'top'); await p.waitForTimeout(30);
  check('the page\'s own "Less motion" switch makes moves instant as well', await p.evaluate(() => { const e = document.querySelector('#buildpane>.shelves'); return e.getAnimations().length === 0 && e.classList.contains('mvsteady'); }));
  await p.evaluate(() => { FEEL.setLess(false); FORMS.move.reset(); });

  // ================================================================ 13. dark themes keep their contrast
  const lum = c => { const v = c.map(x => { x /= 255; return x <= .03928 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4); }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
  const ratio = (a, c) => { const l1 = lum(a), l2 = lum(c); return (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05); };
  const themes = await p.evaluate(() => FEEL_ROWS.themes.map(t => t.theme));
  const weak = [];
  for (const th of themes) {
    await p.evaluate(th => { FEEL.setTheme(th); if (FEEL.toy && FEEL.toy.open && FEEL.toyClose) FEEL.toyClose(); FORMS.move.arrange(true); }, th); await p.waitForTimeout(120);   // the Music toy theme opens its toy over the page: closed here, the theme's colours stay
    t = await target(p, 'sentence', 'top'); await dragTo(p, 'sentence', {x: t.r.x + t.r.w * .7, y: t.r.y + 20}, true);
    const cols = await p.evaluate(() => {
      const cv = document.createElement('canvas'); cv.width = cv.height = 1; const cx = cv.getContext('2d', {willReadFrequently: true});
      const rgb = c => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
      const bgOf = e => { for (let x = e; x; x = x.parentElement) { const c = rgb(getComputedStyle(x).backgroundColor); if (c[3] > .95) return c; } return [255, 255, 255, 1]; };
      const pair = s => { const e = document.querySelector(s); return e ? [rgb(getComputedStyle(e).color), bgOf(e)] : null; };
      return {grip: pair('.mvgrip'), zone: pair('.mvt .mvtl'), zoneOn: pair('.mvt.mvon .mvtl'), land: pair('.mvll'), key: pair('.mvc:not(.mvon)'), hud: pair('#mvhud .mvbtn'), ghost: pair('.mvghead')};
    });
    await p.mouse.up(); await p.waitForTimeout(40);
    for (const k of Object.keys(cols)) { if (!cols[k]) { weak.push(th + ' ' + k + ' missing'); continue; } const r = ratio(cols[k][0], cols[k][1]); if (r < 4.5) weak.push(`${th} ${k} ${r.toFixed(2)}`); }
    if (th === 'night' || th === 'terminal') { await p.evaluate(() => FORMS.move.arrange(true)); t = await target(p, 'sentence', 'beside-right'); await dragTo(p, 'sentence', mid(t.r), true); await shot(p, '15-theme-' + th); await p.mouse.up(); }
    await p.evaluate(() => { FORMS.move.reset(); FORMS.move.arrange(false); }); await p.waitForTimeout(60);
  }
  if (weak.length) console.log('     weak:', weak.join(' | '));
  check(`in every theme (${themes.length}, the dark ones included) the grip, zone labels, compass keys, preview label, ghost title and bar buttons keep 4.5:1`, weak.length === 0, weak.length);
  await p.context().close();

  // ================================================================ 14. the adaptive strip with the layout moved
  p = await open();
  await p.evaluate(() => { ['data:right', 'sentence:top', 'charttype:beside-right'].forEach(s => FORMS.move.place(...s.split(':'))); }); await settle(p);
  const zonesBefore = await p.evaluate(() => JSON.stringify(FORMS.move.list().map(x => [x.zone, x.pos])));
  await p.evaluate(() => ADAPT.workspace('focus')); await p.waitForTimeout(300);
  const th = await p.evaluate(() => { ADAPT.S.uses = {}; const r = ADAPT.think(); return r && r.ok; }); await p.waitForTimeout(200);
  const strip = await p.evaluate(() => { const s = document.getElementById('adstrip'); if (!s) return null; const r = s.getBoundingClientRect(); return {n: s.querySelectorAll('.adcopy').length, w: r.width, x: r.left, r: r.right, iw: innerWidth}; });
  check('the adaptive strip arrives with the layout moved, on screen', th && strip && strip.n > 0 && strip.w > 0 && strip.x >= 0 && strip.r <= strip.iw, strip);
  await p.selectOption('#adstrip [data-adcopy="calc"] select', 'pop'); await p.waitForTimeout(150);
  check('a copy on the strip still reaches its home (Calculation)', await p.evaluate(() => state.vz.calc === 'pop' && document.querySelector('#adstrip [data-adcopy="calc"] select').value === 'pop'), await p.evaluate(() => state.vz));
  check('the adaptive module moved no panel: every zone is as the person left it', (await p.evaluate(() => JSON.stringify(FORMS.move.list().map(x => [x.zone, x.pos])))) === zonesBefore && await p.evaluate(() => document.querySelector('#buildpane>.shelves').dataset.mvz === 'top' && document.body.dataset.mvdata === 'right'));
  check('with the strip on and the layout moved: nothing overlaps, nothing is cut', (await layoutFaults(p)).length === 0, await layoutFaults(p));
  await shot(p, '16-strip-moved');
  await p.context().close();

  check('no page errors', errs.length === 0, errs);
  // ---- the Stage layout keeps its panels behind edge tabs: nothing is carried there, and saved moves wait at home
  { const c = await b.newContext({viewport: {width: 1440, height: 900}}); const q = await c.newPage(); const er = []; q.on('pageerror', e => er.push(e.message));
    await q.goto(URL + '#build'); await q.waitForFunction(() => window.FORMS && FORMS.move); await q.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
    await q.evaluate(() => FORMS.move.place('sentence', 'bottom')); await q.waitForTimeout(400);
    await q.evaluate(() => FORMS.set('shell', 'stage')); await q.waitForTimeout(500);
    const st = await q.evaluate(() => ({arr: FORMS.move.arrange(true), frames: document.querySelectorAll('.mvframe').length, pane: document.getElementById('buildpane').getBoundingClientRect().width, box: document.getElementById('vizbox').getBoundingClientRect().width, kept: FORMS.move.where('sentence')}));
    check('stage: Arrange is refused with a reason, and no outlines are drawn', st.arr === false && st.frames === 0, st);
    check('stage: the chart keeps the page (a saved move does not squeeze it)', st.pane > 1200 && st.box > 1150, st);   // beside the rail of names (232 px)
    await q.evaluate(() => FORMS.set('shell', 'desk')); await q.waitForTimeout(500);
    check('stage: back on desk the saved move is where it was left', await q.evaluate(() => { const w = FORMS.move.where('sentence'); return (w && (w.zone || w)) === 'bottom' || JSON.stringify(w).includes('bottom'); }), st.kept);
    check('stage: no page errors', er.length === 0, er.slice(0, 2)); await c.close(); }
  await b.close();
    console.log(`${n - failed.length} of ${n} checks pass`);
  process.exit(failed.length ? 1 : 0);
})();
