// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for the shell forms (forms/shell.js, forms/shell.css): Build as desk, stage, ledger, guide and cockpit.
//  - each form puts its name on <body>, and the chart is on screen at the size the form promises:
//    stage's chart is taller than desk's; at rest the Data panel is a rail of names and the sentence two lines, both live,
//    and each opens to full size from a tab on its edge;
//    ledger shows the table of numbers, filled, beside the chart while the chart type is bars;
//    guide shows four numbered steps down the side with their texts from rows, the next one to do marked;
//    cockpit shows the Data panel, the chart, the table, the field pages and the Tools bar together;
//  - in every form each drop zone still takes a field (a double-click and a real drag), a right-click on a field still
//    opens the menu, the Tools tab still opens the Tools bar, and nothing has left its parent;
//  - stage's tabs open on hover, on a press and when focus moves in, close again, and Esc gives focus back;
//  - going back to desk puts the page back exactly (boxes within 1 px, the same classes on <body>);
//  - no sideways page scrollbar at 1280, 1440 and 1920; no motion when reduced motion is asked for; no page errors.
// Run: node forms/test_shell.js [path/to/studio.html]     (shots go to shell-shots under the OS temp directory)
'use strict';
const path = require('path'), fs = require('fs');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const URL = require('url').pathToFileURL(path.resolve(PAGE)).href;
const SHOTS = path.join(require('os').tmpdir(), 'shell-shots'); fs.mkdirSync(SHOTS, {recursive: true});
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (cond) console.log('ok  ', name); else { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 600) : ''); } };
const FORMS = ['desk', 'stage', 'ledger', 'guide', 'cockpit'];

(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const errs = [];
  async function open(form, opts) {
    const ctx = await b.newContext(Object.assign({viewport: {width: 1440, height: 900}}, opts || {})), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(form + ': ' + e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(form + ': ' + m.text()); });
    await p.goto(URL + (form ? '?form.shell=' + form : '') + '#build'); await p.waitForFunction(() => window.FORMS && FORMS.shell && window.DOCK && window.ADAPT);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); ADAPT.resting.wait = 1e7; switchTab('build'); });
    await p.waitForTimeout(450);
    return p;
  }
  const settle = (p, ms) => p.evaluate(ms => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, ms)))), ms || 260);
  const box = (p, sel) => p.evaluate(s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return {x: r.left, y: r.top, w: r.width, h: r.height, r: r.right, b: r.bottom}; }, sel);
  // on screen: has a size, is not transparent or hidden, takes the pointer, and lies inside the window
  const shown = (p, sel) => p.evaluate(s => { const e = document.querySelector(s); if (!e || e.hidden) return false; const r = e.getBoundingClientRect(); let o = 1, pe = true; for (let x = e; x && x !== document.documentElement; x = x.parentElement){ const c = getComputedStyle(x); if (c.display === 'none' || c.visibility === 'hidden') return false; o *= +c.opacity; if (c.pointerEvents === 'none') pe = false; } return r.width > 2 && r.height > 2 && o > .9 && pe && r.right > 1 && r.bottom > 1 && r.left < innerWidth - 1 && r.top < innerHeight - 1; }, sel);
  const inside = (a, c, t) => a && c && a.x >= c.x - (t || 1) && a.y >= c.y - (t || 1) && a.r <= c.r + (t || 1) && a.b <= c.b + (t || 1);
  const apart = (a, c) => a && c && (a.r <= c.x + 1 || c.r <= a.x + 1 || a.b <= c.y + 1 || c.b <= a.y + 1);
  const sentence = p => p.evaluate(() => ({rows: state.rows.slice(), vals: state.vals.slice(), filters: state.filters.slice(), viz: state.viz}));
  const noSideScroll = p => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth && document.body.scrollWidth <= innerWidth);
  const parents = p => p.evaluate(() => ['.bar', '.shelves', '#keyset', '#lane', '#warns', '#vizbar', '#vizbox', '#reswrap', '#foot'].every(s => { const e = document.querySelector('#buildpane>' + s); return !!e; }) && document.querySelector('.main>aside.pane.left') && document.querySelector('.main>section.pane.center>#v-build>#buildpane') && document.querySelector('.main>aside.pane.right>#wiki') && ['rows', 'vals', 'filters'].every(k => document.querySelector(`#buildpane>.shelves>.shelf[data-shelf="${k}"]>#sh-${k}`)) ? true : false);
  const order = p => p.evaluate(() => [...document.getElementById('buildpane').children].map(e => e.id || e.className.split(' ')[0]).join(','));
  const field = id => `#tree .obj[data-id="${id}"]`;
  const firstShown = (p, id) => p.evaluate(id => { const o = [...document.querySelectorAll(`#tree .obj[data-id="${id}"]`)].find(e => e.offsetParent); if (!o) return false; o.scrollIntoView({block: 'center'}); o.setAttribute('data-shl-test', id); return true; }, id);
  // the way in to the Data panel and the sentence: nothing to do in most forms, a press on its tab in stage
  const reach = async (p, form, edge) => { if (form !== 'stage') return; if (!(await p.evaluate(k => FORMS.shell.edges[k].pin, edge))){ await p.click('#shl-h-' + edge); await settle(p, 320); } };
  const putAway = async (p, form) => { if (form !== 'stage') return; await p.evaluate(() => { FORMS.shell.show('data', false); FORMS.shell.show('top', false); }); await p.mouse.move(720, 640); await settle(p, 320); };

  // ---------------------------------------------------------------- 0. desk is what Studio ships
  let p = await open('');
  const deskBox = {vizbox: await box(p, '#vizbox'), shelves: await box(p, '#buildpane>.shelves'), left: await box(p, '.pane.left'), bar: await box(p, '#buildpane>.bar'), vizbar: await box(p, '#vizbar')};
  const deskCls = await p.evaluate(() => [...document.body.classList].filter(c => !/^shl-|^feel/.test(c)).sort().join(' '));
  const deskOrder = await order(p);
  check('with no form asked for the shell is desk, and <body> says so', await p.evaluate(() => FORMS.get('shell') === 'desk' && document.body.getAttribute('data-fm-shell') === 'desk'));
  check('desk: none of the shell\'s own marks are on the page (no tab shown, no step numbers, no open edge)', await p.evaluate(() => [...document.querySelectorAll('.shl-h')].every(h => getComputedStyle(h).display === 'none') && !document.querySelector('[data-shl-n],[data-shl-cur],[data-shl-say]') && !/shl-/.test(document.body.className)));
  check('desk: the result table is hidden while the chart type is bars, as Studio ships', await p.evaluate(() => state.viz === 'bars' && getComputedStyle(document.getElementById('reswrap')).display === 'none'));
  check('desk: #buildpane is not a grid (no shell rule reaches it)', await p.evaluate(() => getComputedStyle(document.getElementById('buildpane')).display === 'block'));
  check('the edges and the steps are rows: two stage edges, five guide steps of which four are numbered', await p.evaluate(() => { const R = FORMS.ROWS; return R.shell_edges.filter(e => e.form === 'stage').length === 2 && R.shell_steps.filter(s => s.form === 'guide').length === 5 && R.shell_steps.filter(s => s.n).map(s => s.n).join('') === '1234'; }));
  await p.screenshot({path: path.join(SHOTS, 'test-desk.png')});
  await p.context().close();

  // ---------------------------------------------------------------- 1. each form, opened by URL at 1440x900
  const size = {desk: deskBox.vizbox};
  for (const form of FORMS.slice(1)){
    p = await open(form);
    check(`${form}: <body> carries data-fm-shell="${form}"`, await p.evaluate(f => document.body.getAttribute('data-fm-shell') === f && FORMS.get('shell') === f, form));
    const vb = await box(p, '#vizbox'), pane = await box(p, '.pane.center'); size[form] = vb;
    check(`${form}: the chart is on screen, inside the page, with a picture in it`, await shown(p, '#vizbox') && await shown(p, '#vizbox .vchart') && inside(vb, pane, 2) && vb.w > 300 && vb.h > 250, {vb, pane});
    check(`${form}: nothing has left its parent, and #buildpane's children are in the order desk has them`, await parents(p) && (await order(p)) === deskOrder, await order(p));
    check(`${form}: no sideways page scrollbar at 1440`, await noSideScroll(p));

    if (form === 'stage'){
      const open1 = k => p.evaluate(k => document.body.classList.contains('shl-' + k), k);
      const rail = await p.evaluate(() => parseFloat(FORMS.token('shell', 'rail', '232')));
      check('stage: the chart is taller than desk\'s (at least 1.15 times) and wider', vb.h >= deskBox.vizbox.h * 1.15 && vb.w > deskBox.vizbox.w + 60, {stage: vb, desk: deskBox.vizbox});
      check('stage: the picture itself is drawn bigger than on desk, not only its box', (await box(p, '#vizbox .vchart')).h > 300, await box(p, '#vizbox .vchart'));
      check('stage: a tab on the left edge and one on the top edge are always there and say what they hold', await shown(p, '#shl-h-data') && await shown(p, '#shl-h-top') && await p.evaluate(() => { const d = document.getElementById('shl-h-data'), t = document.getElementById('shl-h-top'), dr = d.getBoundingClientRect(), tr = t.getBoundingClientRect(), m = document.querySelector('.main').getBoundingClientRect(); return dr.left <= m.left + parseFloat(FORMS.token('shell', 'rail', '232')) + 1 && tr.top <= m.top + 1 && /Data/.test(d.textContent) && /Sentence/.test(t.textContent) && /Data panel/.test(d.getAttribute('aria-label')) && d.tagName === 'BUTTON' && t.tagName === 'BUTTON' && d.getAttribute('aria-expanded') === 'false'; }));
      check('stage: the top tab also reads the sentence as it stands', await p.evaluate(() => document.querySelector('#shl-h-top .shl-s').textContent === chartTitle() && chartTitle().length > 8));
      check('stage: the tabs do not sit on the chart\'s own controls', await p.evaluate(() => { const hit = (a, b) => !(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top); const c = [...document.querySelectorAll('#vizbox .vctl button, #vizbox .vctl select')].map(e => e.getBoundingClientRect()).filter(r => r.width); return [...document.querySelectorAll('.shl-h')].every(h => c.every(r => !hit(h.getBoundingClientRect(), r))); }));
      // nothing is hidden at rest: this is what the usability floor measures (testing/usability/probe_workspace.js P2 to P5)
      const L0 = await box(p, '.pane.left'), T0 = await box(p, '#tree'), S0 = await box(p, '#buildpane>.shelves');
      check('stage at rest: the Data panel is on screen as a rail of the width its row gives', await shown(p, '.pane.left') && await shown(p, '#tree') && Math.abs(L0.w - rail) <= 1 && L0.x === 0, {L0, rail});
      check('stage at rest: the field list keeps at least 70% of the window height', T0.h / 900 >= .7 || (Math.min(T0.b, 900) - T0.y) / 900 >= .7, T0);
      check('stage at rest: the sentence is on screen as two lines above the chart, with the toolbar and the chart types', await shown(p, '#buildpane>.shelves') && await shown(p, '#buildpane>.bar') && await shown(p, '#vizbar') && S0.h <= 84 && S0.b <= vb.y + 1, {S0, vb});
      check('stage at rest: every drop zone is inside that line (none runs down behind the chart)', await p.evaluate(() => { const v = document.getElementById('vizbox').getBoundingClientRect(); return ['sh-vals', 'sh-rows', 'sh-filters', 'snapas', 'snapplate'].every(id => { const e = document.getElementById(id); if (!e || !e.getClientRects().length) return true; return e.getBoundingClientRect().bottom <= v.top + 1; }); }));
      const far = await p.evaluate(() => { const c = [...document.querySelectorAll('#sh-vals .chip')].pop(); if (!c) return null; const sc = document.getElementById('sh-vals'); sc.scrollLeft = sc.scrollWidth; const r = c.getBoundingClientRect(), box = sc.getBoundingClientRect(); return {x: Math.max(r.left, box.left) + 20, y: r.top + r.height / 2, inBox: r.left >= box.left - 1 && r.right <= box.right + 1 || r.width > box.width}; });
      await p.mouse.click(far.x, far.y, {button: 'right'}); await settle(p, 300);
      check('stage at rest: the last piece of a long row scrolls into its line and its right-click menu opens there', await p.evaluate(() => { const m = document.getElementById('ctxmenu'); return !m.hidden && m.querySelectorAll('[role^=menuitem]').length >= 3; }) && !(await open1('top')), far);
      await p.keyboard.press('Escape'); await settle(p, 150);
      const f0 = await p.evaluate(() => { const o = [...document.querySelectorAll('#tree .obj[data-id]')].find(e => e.offsetParent); const r = o.getBoundingClientRect(); return {x: r.left + 60, y: r.top + r.height / 2}; });
      await p.mouse.click(f0.x, f0.y, {button: 'right'}); await settle(p, 300);
      check('stage at rest: a right-click on a field in the rail opens its menu, and the rail stays as it is', await p.evaluate(() => !document.getElementById('ctxmenu').hidden) && !(await open1('data')) && Math.abs((await box(p, '.pane.left')).w - rail) <= 1);
      await p.keyboard.press('Escape'); await p.evaluate(() => { document.activeElement.blur(); document.getElementById('sh-vals').scrollLeft = 0; }); await p.mouse.move(720, 640); await settle(p, 400);
      // Aim at the chips, not the seam between rows. A short line used to pass without scrolling
      // sideways and could scroll the entire workspace before the next test. Force real overflow.
      const wheel = await p.evaluate(() => {
        const sc = document.getElementById('sh-vals'), saved = sc.getAttribute('style');
        const chip = sc.querySelector('.chip');
        sc.style.setProperty('max-width', Math.max(40, Math.floor(chip.getBoundingClientRect().width / 2)) + 'px', 'important');
        sc.scrollLeft = 0;
        const r = sc.getBoundingClientRect();
        return {saved, x: r.left + r.width / 2, y: r.top + r.height / 2, overflow: sc.scrollWidth - sc.clientWidth};
      });
      const beforeWheel = await box(p, '#vizbox');
      await p.mouse.move(wheel.x, wheel.y); await p.mouse.wheel(0, 240); await settle(p, 200);
      const moved = await p.evaluate(() => document.getElementById('sh-vals').scrollLeft);
      const afterWheel = await box(p, '#vizbox');
      check('stage at rest: the wheel scrolls an overflowing chip line sideways without moving the chart',
        wheel.overflow > 1 && moved > 0 && Math.abs(afterWheel.y - beforeWheel.y) < 1, {wheel, moved, beforeWheel, afterWheel});
      await p.evaluate(saved => {
        const sc = document.getElementById('sh-vals');
        sc.scrollLeft = 0;
        if (saved === null) sc.removeAttribute('style'); else sc.setAttribute('style', saved);
      }, wheel.saved);
      await p.mouse.move(720, 640); await settle(p, 300);
      const beforeHover = await box(p, '#vizbox');
      // hover
      await p.hover('#shl-h-top'); await settle(p, 320);
      const S1 = await box(p, '#buildpane>.shelves');
      check('stage: hovering the top tab opens the sentence to its full rows', await open1('top') && S1.h > S0.h + 40, {S0, S1});
      const afterHover = await box(p, '#vizbox');
      check('stage: the open sentence lies over what is under it, and the chart has not moved or shrunk', S1.b > S0.y + S0.h + 40 && Math.abs(afterHover.h - beforeHover.h) < 1 && Math.abs(afterHover.y - beforeHover.y) < 1, {S1, beforeHover, afterHover});
      await p.screenshot({path: path.join(SHOTS, 'test-stage-sentence.png')});
      await p.mouse.move(S1.x + 300, S1.y + 60); await p.waitForTimeout(700);
      check('stage: it stays open while the pointer is on it', await open1('top'));
      await p.mouse.move(720, 760); await p.waitForTimeout(900);
      check('stage: it goes back to its two lines once the pointer has left for the chart', !(await open1('top')) && (await box(p, '#buildpane>.shelves')).h <= 84 && await p.evaluate(() => document.getElementById('shl-h-top').getAttribute('aria-expanded') === 'false'));
      await p.hover('#shl-h-data'); await settle(p, 320);
      check('stage: hovering the left tab widens the Data panel to its full width over the chart, which does not move', await open1('data') && (await box(p, '.pane.left')).w >= 300 && Math.abs((await box(p, '#vizbox')).x - vb.x) < 1, await box(p, '.pane.left'));
      await p.mouse.move(900, 700); await p.waitForTimeout(900);
      check('stage: and it narrows back to the rail when the pointer leaves', !(await open1('data')) && Math.abs((await box(p, '.pane.left')).w - rail) <= 1, await p.evaluate(() => ({menu: !document.getElementById('ctxmenu').hidden, act: document.activeElement.tagName + '#' + document.activeElement.id + '.' + String(document.activeElement.className).slice(0, 30), fv: (() => { try { return document.activeElement.matches(':focus-visible'); } catch (e) { return null; } })(), e: Object.entries(FORMS.shell.edges).map(([k, v]) => [k, v.open, v.pin])})));
      // a press keeps
      await p.click('#shl-h-top'); await p.mouse.move(720, 760); await p.waitForTimeout(800);
      check('stage: a press on a tab keeps it open after the pointer leaves, and the tab says it is pressed', await open1('top') && await p.evaluate(() => document.getElementById('shl-h-top').getAttribute('aria-pressed') === 'true'));
      await p.click('#shl-h-top'); await p.mouse.move(720, 760); await settle(p, 320);
      check('stage: a second press puts it back to its two lines', !(await open1('top')) && await p.evaluate(() => document.getElementById('shl-h-top').getAttribute('aria-pressed') === 'false'));
      // keyboard
      await p.keyboard.press('Shift'); await p.focus('#shl-h-data');
      check('stage: a tab shows focus (an outline)', await p.evaluate(() => { const c = getComputedStyle(document.getElementById('shl-h-data')); return document.activeElement.id === 'shl-h-data' && c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) >= 2; }));
      await p.keyboard.press('Enter'); await settle(p, 320);
      check('stage: Enter on the left tab widens the Data panel and puts focus in its search box', await open1('data') && await p.evaluate(() => document.activeElement.id === 'q'));
      await p.keyboard.press('Escape'); await settle(p, 320);
      check('stage: Esc narrows it and gives focus back to the tab', !(await open1('data')) && await p.evaluate(() => document.activeElement.id === 'shl-h-data'));
      // tucking is dock.js's own in every layout: the rail goes, the chart gains its room, and it comes back
      const w0 = (await box(p, '#vizbox')).w;
      await p.keyboard.press('Control+b'); await settle(p, 400);
      const w1 = (await box(p, '#vizbox')).w;
      check('stage: Ctrl+B tucks the Data panel as on desk and the chart gains the room', await p.evaluate(() => DOCK.tucked) === true && w1 > w0 + 100, {w0, w1});
      await p.click('#shl-h-data'); await settle(p, 400);
      check('stage: a press on the Data tab brings a tucked panel back as the rail', await p.evaluate(() => DOCK.tucked) === false && Math.abs((await box(p, '.pane.left')).w - rail) <= 1 && Math.abs((await box(p, '#vizbox')).w - w0) <= 1);
      await p.click('#dtuckbtn'); await settle(p, 400);
      check('stage: the panel\'s own Hide button tucks it too, and a second Ctrl+B brings it back', await p.evaluate(() => DOCK.tucked) === true);
      await p.keyboard.press('Control+b'); await settle(p, 400);
      check('stage: back from tucked, the page is as it was at rest', await p.evaluate(() => DOCK.tucked) === false && Math.abs((await box(p, '#vizbox')).w - w0) <= 1 && Math.abs((await box(p, '#vizbox')).h - vb.h) <= 1);
      await p.evaluate(() => document.activeElement.blur()); await putAway(p, form);
    }

    if (form === 'ledger'){
      const rw = await box(p, '#reswrap');
      check('ledger: the table of numbers is on screen while the chart type is bars', (await sentence(p)).viz === 'bars' && await shown(p, '#reswrap') && await shown(p, '#res'));
      check('ledger: the table is filled by the page\'s own renderer (a head, more than three rows, a total)', await p.evaluate(() => { const t = document.getElementById('res'); return t.querySelectorAll('thead th').length === state.rows.length + state.vals.length && t.querySelectorAll('tbody tr').length > 3 && !!t.querySelector('tr.tot') && !!t.querySelector('td.n[data-m]'); }));
      check('ledger: the table leads: it is left of the chart, wider than it, the same height, and they do not overlap', rw.r <= vb.x + 1 && rw.w > vb.w && Math.abs(rw.h - vb.h) <= 2 && Math.abs(rw.y - vb.y) <= 2 && apart(rw, vb), {rw, vb});
      check('ledger: the table ends at the bottom of the page, like the chart, and scrolls inside its own box', inside(rw, pane, 2) && await p.evaluate(() => { const r = document.getElementById('reswrap'); return r.scrollHeight > r.clientHeight; }));
      check('ledger: rows are compact (under 26 px) and carry a row number', await p.evaluate(() => { const tr = document.querySelector('#res tbody tr'); return tr.getBoundingClientRect().height < 26 && /counter\(shlrow\)/.test(getComputedStyle(tr.querySelector('td'), '::before').content); }));
      const desk0 = deskBox.vizbox.h;
      check('ledger: the chart keeps most of desk\'s height', vb.h >= desk0 * .8, {ledger: vb.h, desk: desk0});
      await p.click('#res td.n[data-m]'); await settle(p, 400);
      check('ledger: a click on a number still drills (the field pages open)', await p.evaluate(() => document.body.classList.contains('drawer')));
      await p.evaluate(() => openDrawer(false)); await settle(p, 400);
      await p.click('#vizbar [data-viz="table"]'); await settle(p, 400);
      check('ledger: with the chart type set to Table the table takes the full width', await p.evaluate(() => state.viz === 'table') && (await box(p, '#reswrap')).w > pane.w * .9 && !(await shown(p, '#vizbox')));
      await p.click('#vizbar [data-viz="bars"]'); await settle(p, 400);
      check('ledger: and back to bars puts the chart beside it again', await shown(p, '#vizbox') && (await box(p, '#reswrap')).r <= (await box(p, '#vizbox')).x + 1);
    }

    if (form === 'guide'){
      const steps = await p.evaluate(() => [...document.querySelectorAll('#buildpane>.shelves>[data-shl-n]')].map(e => { const r = e.getBoundingClientRect(), h = e.querySelector('h4'); return {n: e.getAttribute('data-shl-n'), badge: getComputedStyle(e, '::before').content, say: h.getAttribute('data-shl-say'), said: getComputedStyle(h, '::after').content, hint: getComputedStyle(h, '::before').content, kw: (h.querySelector('.kw') || h).textContent.trim(), y: r.top, x: r.left, w: r.width, h: r.height, shelf: e.dataset.shelf || e.id, cur: e.hasAttribute('data-shl-cur')}; }).sort((a, c) => a.y - c.y));
      check('guide: four numbered steps, 1 to 4 from the top down', steps.length === 4 && steps.map(s => s.n).join('') === '1234' && steps.every((s, i) => s.badge === `"${i + 1}"`), steps);
      check('guide: they are the drop zones themselves, in the order Show, by, only, as', steps.map(s => s.shelf).join() === 'vals,rows,filters,viz' && steps.map(s => s.kw).join() === 'Show,by,only,as', steps.map(s => [s.shelf, s.kw]));
      const want = await p.evaluate(() => ['vals', 'rows', 'filters'].map(k => FORMS.token('shell', 'step-' + k)).concat(FORMS.ROWS.shell_steps.find(s => s.step === 'as').say));
      check('guide: each step says what it is for, in the words of the rows (tokens.csv step-* and shell_steps.csv)', want.every(Boolean) && steps.every((s, i) => s.say === want[i] && s.said === JSON.stringify(want[i])) && steps.every(s => s.hint.length > 12), {want, got: steps.map(s => s.said)});
      check('guide: the steps run down the side (one column, each under the last) and the chart is beside them', steps.every((s, i) => !i || (s.y >= steps[i - 1].y + steps[i - 1].h - 1 && Math.abs(s.x - steps[0].x) < 1)) && vb.x >= steps[0].x + steps[0].w, {vb});
      check('guide: with every step filled, the last one (the picture) is marked as where you are', steps.filter(s => s.cur).length === 1 && steps[3].cur);
      await p.click('#clear'); await settle(p, 400);
      const cur = () => p.evaluate(() => [...document.querySelectorAll('#buildpane>.shelves>[data-shl-cur]')].map(e => e.getAttribute('data-shl-n')).join());
      check('guide: with the sentence empty, step 1 is the one marked', (await cur()) === '1' && await p.evaluate(() => { const e = document.querySelector('#buildpane>.shelves>[data-shl-cur]'), c = getComputedStyle(e, '::before'), o = getComputedStyle(document.querySelector('#buildpane>.shelves>[data-shl-n="3"]'), '::before'); return c.backgroundColor !== o.backgroundColor && c.backgroundColor !== 'rgba(0, 0, 0, 0)'; }), await cur());
      await firstShown(p, 'paid'); await p.dblclick('[data-shl-test="paid"]'); await settle(p, 400);
      check('guide: after a measure is added, step 2 is marked and step 1 is shown as done', (await cur()) === '2' && await p.evaluate(() => document.querySelector('#buildpane>.shelves>[data-shl-n="1"]').hasAttribute('data-shl-done')), await cur());
    }

    if (form === 'cockpit'){
      const L = await box(p, '.pane.left'), R = await box(p, '.pane.right'), T = await box(p, '#reswrap'), A = await box(p, '#adbar');
      check('cockpit: Data panel, chart, table, field pages and Tools bar are all on screen together', await shown(p, '.pane.left') && await shown(p, '#tree') && await shown(p, '#vizbox .vchart') && await shown(p, '#reswrap') && await shown(p, '#wiki') && await shown(p, '#adbar'), {L, R, T, A});
      check('cockpit: the table is filled while the chart type is bars and runs along the foot of the chart', (await sentence(p)).viz === 'bars' && await p.evaluate(() => document.querySelectorAll('#res tbody tr').length > 3) && T.b <= vb.b + 1 && T.b >= vb.b - 4 && T.y > vb.y + vb.h * .4 && T.w >= vb.w - 4, {T, vb});
      check('cockpit: the chart\'s picture starts above the table, not behind it', (await box(p, '#vizbox .vchart')).y < T.y - 40);
      check('cockpit: the field pages and the Tools bar share the right-hand column without overlapping, and neither covers the chart', apart(R, A) && apart(R, vb) && apart(A, vb) && apart(L, vb) && Math.abs(R.x - A.x) <= 1 && R.r <= 1441 && A.b <= 901, {R, A, vb});
      check('cockpit: the Tools bar lists the tools (more than twenty, each a button that runs it)', await p.evaluate(() => document.querySelectorAll('#adbar [data-adtool]').length) > 20);
      check('cockpit: "only" has its own row and does not run under "as"', await p.evaluate(() => { const f = document.querySelector('.shelf[data-shelf="filters"]'), a = document.querySelector('#snapas'); if (!f || !a || !a.offsetParent) return true; const x = f.getBoundingClientRect(), y = a.getBoundingClientRect(); return x.bottom <= y.top + 1 || y.bottom <= x.top + 1 || x.right <= y.left + 1 || y.right <= x.left + 1; }));
      await p.click('#adbar [data-adtool="clear"]'); await settle(p, 400);
      check('cockpit: a tool run from the list works (Clear empties the sentence)', await p.evaluate(() => !state.rows.length && !state.vals.length));
      await p.evaluate(() => { restore(-1); renderAll(); }); await settle(p, 400);
      await p.click('#drawerx'); await settle(p, 400);
      check('cockpit: closing the field pages still works, and the Tools bar takes the column', !(await shown(p, '#wiki')) && (await box(p, '#adbar')).h > A.h + 100 && await noSideScroll(p));
      await p.evaluate(() => openDrawer(true)); await settle(p, 400);
    }

    // ---- the chart's own bar: data labels and a download, both one press from where they are on desk
    for (let i = 0; i < 4 && !(await p.evaluate(() => !!document.querySelector('#vizbox .vchart svg') && state.rows.length > 0)); i++){ await p.evaluate(() => document.getElementById('undo').click()); await settle(p, 300); }   // guide's own checks emptied the sentence: Undo brings the chart back
    await p.click('#vizbox [data-vzlabels]'); await settle(p, 400);
    check(`${form}: Data labels on the chart's bar is taken and the chart is drawn again (nothing throws)`, await p.evaluate(() => state.vz.labels === true && !!document.querySelector('#vizbox .vchart svg') && document.querySelector('#vizbox [data-vzlabels]').getAttribute('aria-pressed') === 'true'));
    await p.click('#vizbox [data-vzlabels]'); await settle(p, 400);
    const dl = p.waitForEvent('download', {timeout: 5000}).catch(() => null);
    await p.click('#vizbox details.vexp > summary'); await p.waitForTimeout(200);
    const item = await box(p, '#vizbox [data-vzexp]');
    await p.click('#vizbox [data-vzexp]', {timeout: 5000}).catch(() => {}); const file = await dl;
    check(`${form}: Download opens its menu inside the page and hands over a file`, !!file && item && item.x >= 0 && item.r <= 1440 && item.b <= 900, {item, file: file && file.suggestedFilename()});
    await p.evaluate(() => document.querySelectorAll('#vizbox details[open]').forEach(d => { d.open = false; })); await settle(p, 200);

    // ---- every drop zone takes a field: empty the sentence through the page's own Clear, then add one of each kind
    await reach(p, form, 'top'); await p.click('#clear'); await settle(p, 400);
    check(`${form}: Clear, at its home in the toolbar, empties the sentence`, await p.evaluate(() => !state.rows.length && !state.vals.length && !state.filters.length));
    await reach(p, form, 'data');
    for (const id of ['paid', 'payer', 'f_mature']){ await firstShown(p, id); await p.dblclick(`[data-shl-test="${id}"]`); await settle(p, 300); }
    const st = await sentence(p);
    check(`${form}: a double-click on a measure, a dimension and a condition puts each on its own drop zone`, st.vals.includes('paid') && st.rows.includes('payer') && st.filters.includes('f_mature'), st);
    await reach(p, form, 'top');
    check(`${form}: and each piece is on screen in its zone`, await shown(p, '#sh-vals .chip[data-id="paid"]') && await shown(p, '#sh-rows .chip[data-id="payer"]') && await shown(p, '#sh-filters .chip[data-id="f_mature"]'));
    await p.click('#vizbar [data-viz="bars"]'); await settle(p, 400);
    check(`${form}: the chart types are at hand and Bars draws the new sentence as a chart`, (await sentence(p)).viz === 'bars' && await p.evaluate(() => !!document.querySelector('#vizbox .vchart svg')));
    // a real drag from the Data panel onto the by zone
    if (form === 'stage') await p.evaluate(() => FORMS.shell.show('top', false));
    await firstShown(p, 'month'); await settle(p, 200);
    const src = await box(p, '[data-shl-test="month"]');
    await p.mouse.move(src.x + 60, src.y + src.h / 2); await p.mouse.down(); await p.mouse.move(src.x + 90, src.y + src.h / 2 + 6, {steps: 4}); await settle(p, 350);
    if (form === 'stage') check('stage: a drag from the rail leaves the page as it is (the zones in the two lines are where it lands)', !(await p.evaluate(() => document.body.classList.contains('shl-top'))) && (await box(p, '#buildpane>.shelves')).h <= 84);
    const dst = await box(p, '#sh-rows');
    await p.mouse.move(dst.x + dst.w - 30, dst.y + dst.h / 2, {steps: 12}); await p.waitForTimeout(120); await p.mouse.up(); await settle(p, 450);
    check(`${form}: a field dragged from the Data panel onto "by" lands there`, (await sentence(p)).rows.includes('month'), await sentence(p));
    if (form === 'stage'){
      await putAway(p, form);
      const ids = await p.evaluate(() => [...document.querySelectorAll('#sh-rows .chip[data-id]')].map(c => c.getAttribute('data-id')));
      if (ids.length >= 2){
        const fits = await p.evaluate(ids => { const s = document.getElementById('sh-rows').getBoundingClientRect(); return ids.slice(0, 2).every(i => { const r = document.querySelector(`#sh-rows .chip[data-id="${i}"]`).getBoundingClientRect(); return r.left >= s.left - 1 && r.right <= s.right + 1; }); }, ids);
        if (fits) await p.dragAndDrop(`#sh-rows .chip[data-id="${ids[1]}"]`, `#sh-rows .chip[data-id="${ids[0]}"]`, {targetPosition: {x: 4, y: 10}, timeout: 8000}).catch(e => console.log('  drag error', e.message.slice(0, 300)));
        else {   // the second piece is out of sight in its line: wheel to it, pick it up, carry it to the line's start (the line moves along), drop on the first
          const L = await box(p, '#sh-rows'); await p.mouse.move(L.x + L.w / 2, L.y + L.h / 2);
          for (let i = 0; i < 12; i++){ await p.mouse.wheel(0, 120); await p.waitForTimeout(40); if (await p.evaluate(i => { const s = document.getElementById('sh-rows').getBoundingClientRect(), r = document.querySelector(`#sh-rows .chip[data-id="${i}"]`).getBoundingClientRect(); return r.left >= s.left && r.left + 30 <= s.right; }, ids[1])) break; }
          const c1 = await box(p, `#sh-rows .chip[data-id="${ids[1]}"]`); await p.mouse.move(c1.x + 14, c1.y + c1.h / 2); await p.mouse.down(); await p.mouse.move(c1.x + 8, c1.y + c1.h / 2, {steps: 3});
          for (let i = 0; i < 80; i++){ await p.mouse.move(L.x + 8 + (i % 2), L.y + L.h / 2); await p.waitForTimeout(20); if (await p.evaluate(() => document.getElementById('sh-rows').scrollLeft) === 0) break; }
          check('stage at rest: a piece carried to the start of its line moves the line along to what was out of sight', await p.evaluate(() => document.getElementById('sh-rows').scrollLeft) === 0);
          const c0 = await box(p, `#sh-rows .chip[data-id="${ids[0]}"]`); await p.mouse.move(c0.x + 4, c0.y + 10, {steps: 4}); await p.waitForTimeout(80); await p.mouse.up(); }
        await settle(p, 400);
        check('stage at rest: a piece dragged onto its neighbour in its line changes their order', await p.evaluate(() => document.querySelector('#sh-rows .chip[data-id]').getAttribute('data-id')) === ids[1], ids); }
      await putAway(p, form);
    }
    check(`${form}: the chart is drawn again from the new sentence, on screen`, (await sentence(p)).viz === 'bars' && await shown(p, '#vizbox .vchart') && inside(await box(p, '#vizbox'), await box(p, '.pane.center'), 2), await sentence(p));
    if (form === 'stage') check('stage: one measure by payer and month is drawn to fill the stage (the picture is at least 60% of the box\'s height)', (await box(p, '#vizbox .vchart')).h >= .6 * (await box(p, '#vizbox')).h, {chart: await box(p, '#vizbox .vchart'), box: await box(p, '#vizbox')});
    await p.screenshot({path: path.join(SHOTS, `test-${form}-built.png`)});

    // ---- right-click
    await reach(p, form, 'data'); await firstShown(p, 'payer');
    await p.click('[data-shl-test="payer"]', {button: 'right'}); await p.waitForTimeout(200);
    const menu = await p.evaluate(() => { const m = document.getElementById('ctxmenu'), r = m.getBoundingClientRect(); return {open: !m.hidden, items: m.querySelectorAll('[role^=menuitem]').length, on: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight}; });
    check(`${form}: a right-click on a field opens its menu, on screen, with its items`, menu.open && menu.items >= 3 && menu.on, menu);
    await p.keyboard.press('Escape'); await p.waitForTimeout(200);
    check(`${form}: Esc closes the menu${form === 'stage' ? ' and leaves the pressed Data tab open' : ''}`, await p.evaluate(() => document.getElementById('ctxmenu').hidden) && (form !== 'stage' || await shown(p, '.pane.left')));
    await reach(p, form, 'top');
    await p.click('#sh-rows .chip[data-id="payer"]', {button: 'right'}); await p.waitForTimeout(200);
    check(`${form}: a right-click on a piece in a drop zone opens its menu too`, await p.evaluate(() => !document.getElementById('ctxmenu').hidden));
    await p.keyboard.press('Escape'); await p.waitForTimeout(150);
    await putAway(p, form);

    // ---- the adaptive workspace
    if (form !== 'cockpit'){
      await p.click('#adtab'); await p.waitForTimeout(250);
      check(`${form}: the Tools tab on the right edge still opens the Tools bar`, await shown(p, '#adbar') && await p.evaluate(() => document.querySelectorAll('#adbar [data-adtool]').length > 20));
      await p.keyboard.press('Escape'); await p.waitForTimeout(200); await p.evaluate(() => ADAPT.open(false, false));
    }
    const pinned = await p.evaluate(() => ADAPT.propose({changes: [{op: 'pin', tool: 'clear'}]}, 'you').ok); await settle(p, 300);
    check(`${form}: the strip of copies still takes a tool and shows it on the chart's bar`, pinned && await shown(p, '#adstrip [data-adcopy="clear"] .adtool') && inside(await box(p, '#adstrip'), await box(p, '#vizbox'), 2));
    await p.click('#adstrip [data-adcopy="clear"] .adtool'); await settle(p, 400);
    check(`${form}: and the copy works (Clear from the strip empties the sentence)`, await p.evaluate(() => !state.rows.length && !state.vals.length && !state.filters.length));
    await p.context().close();
  }
  check('measured chart heights at 1440x900: stage over desk, guide over desk', size.stage.h > size.desk.h && size.guide.h > size.desk.h, Object.fromEntries(Object.entries(size).map(([k, v]) => [k, Math.round(v.w) + 'x' + Math.round(v.h)])));
  console.log('     chart box (#vizbox) at 1440x900: ' + Object.entries(size).map(([k, v]) => `${k} ${Math.round(v.w)}x${Math.round(v.h)}`).join(', '));

  // ---------------------------------------------------------------- 2. switching in the page, and back to desk
  p = await open('');
  const snap = async () => ({vizbox: await box(p, '#vizbox'), shelves: await box(p, '#buildpane>.shelves'), left: await box(p, '.pane.left'), bar: await box(p, '#buildpane>.bar'), vizbar: await box(p, '#vizbar')});
  const same = (a, c) => Object.keys(a).every(k => a[k] && c[k] && ['x', 'y', 'w', 'h'].every(d => Math.abs(a[k][d] - c[k][d]) <= 1));
  const cls = () => p.evaluate(() => [...document.body.classList].filter(c => !/^feel/.test(c)).sort().join(' '));
  const d0 = await snap(), c0 = await cls(), spec0 = JSON.stringify(await sentence(p));
  for (const form of FORMS.slice(1)){
    await p.evaluate(f => FORMS.set('shell', f), form); await settle(p, 500);
    const there = await snap();
    check(`switching in the page to ${form} changes the layout`, await p.evaluate(f => document.body.getAttribute('data-fm-shell') === f, form) && !same(d0, there));
    if (form === 'cockpit') check('cockpit, switched to in the page, opens the field pages and docks the Tools bar', await p.evaluate(() => document.body.classList.contains('drawer') && document.body.classList.contains('addock')));
    if (form === 'stage'){ await p.click('#shl-h-data'); await p.click('#shl-h-top'); await settle(p, 300); }
    await p.evaluate(() => FORMS.set('shell', 'desk')); await settle(p, 500);
    const back = await snap();
    check(`back to desk from ${form}: #vizbox, the drop zones, the Data panel, the toolbar and the view bar are where they were (within 1 px)`, same(d0, back), {d0, back});
    check(`back to desk from ${form}: <body> has the classes it had, and the shell left no marks`, (await cls()) === c0 && await p.evaluate(() => !document.querySelector('[data-shl-n],[data-shl-cur],[data-shl-say],[data-shl-done]') && [...document.querySelectorAll('.shl-h')].every(h => getComputedStyle(h).display === 'none') && getComputedStyle(document.getElementById('reswrap')).display === 'none'), {was: c0, now: await cls()});
  }
  check('going round every form changed nothing in the sentence', JSON.stringify(await sentence(p)) === spec0);
  // a round trip without stopping at desk
  for (const form of ['stage', 'ledger', 'guide', 'cockpit', 'guide', 'stage']){ await p.evaluate(f => FORMS.set('shell', f), form); await settle(p, 250); }
  await p.evaluate(() => FORMS.set('shell', 'desk')); await settle(p, 500);
  check('form to form to form and then desk: desk is still exactly desk', same(d0, await snap()) && (await cls()) === c0, {now: await cls()});
  // a form belongs to Build: another tab keeps its own layout, and coming back keeps the form
  await p.evaluate(() => FORMS.set('shell', 'cockpit')); await settle(p, 400);
  await p.evaluate(() => switchTab('dash')); await settle(p, 500);
  check('cockpit and then the Dashboard tab: the field pages and the Tools bar it opened are put back for the other tab', await p.evaluate(() => !document.body.classList.contains('drawer') && !document.body.classList.contains('addock')));
  await p.evaluate(() => FORMS.set('shell', 'stage')); await settle(p, 300);
  check('stage does not reach another tab: no tabs on the edges of the Dashboard', await p.evaluate(() => [...document.querySelectorAll('.shl-h')].every(h => getComputedStyle(h).display === 'none')));
  await p.evaluate(() => switchTab('build')); await settle(p, 500);
  check('and back on Build the form is still stage', await shown(p, '#shl-h-data') && (await box(p, '#vizbox')).h > d0.vizbox.h * 1.1);
  await p.evaluate(() => FORMS.set('shell', 'desk')); await settle(p, 500);
  check('desk after all of that: still exactly desk', same(d0, await snap()) && (await cls()) === c0);
  // the chooser offers the five
  await p.click('#fmopen'); await p.waitForTimeout(150);
  check('the Form chooser lists the five shells and picking one there switches the page', await p.evaluate(() => FORMS.of('shell').map(r => r.form).join() === 'desk,stage,ledger,guide,cockpit' && document.querySelectorAll('#fmpanel [data-fmset^="shell:"]').length === 5));
  await p.click('#fmpanel [data-fmset="shell:guide"]'); await settle(p, 400);
  check('picked in the chooser: guide', await p.evaluate(() => document.body.getAttribute('data-fm-shell') === 'guide' && document.querySelectorAll('#buildpane>.shelves>[data-shl-n]').length === 4));
  await p.context().close();

  // ---------------------------------------------------------------- 3. other window sizes
  for (const [w, h] of [[1280, 800], [1920, 1080]]){
    const d = await open('', {viewport: {width: w, height: h}}); const dv = await box(d, '#vizbox'); await d.context().close();
    for (const form of FORMS.slice(1)){
      p = await open(form, {viewport: {width: w, height: h}});
      const vb = await box(p, '#vizbox'), pane = await box(p, '.pane.center');
      check(`${form} at ${w}x${h}: no sideways page scrollbar`, await noSideScroll(p));
      check(`${form} at ${w}x${h}: the chart is on screen and inside the page`, await shown(p, '#vizbox .vchart') && inside(vb, pane, 2) && vb.h > 220 && vb.w > 300, {vb, pane});
      if (form === 'stage') check(`stage at ${w}x${h}: the chart is at least 1.1 times desk's height`, vb.h >= dv.h * 1.1, {stage: vb.h, desk: dv.h});
      if (form === 'ledger') check(`ledger at ${w}x${h}: table and chart side by side, neither clipped by the page`, await shown(p, '#reswrap') && apart(await box(p, '#reswrap'), vb) && inside(await box(p, '#reswrap'), pane, 2));
      if (form === 'guide') check(`guide at ${w}x${h}: four steps, the chart beside them`, await p.evaluate(() => document.querySelectorAll('#buildpane>.shelves>[data-shl-n]').length === 4) && vb.x > (await box(p, '#buildpane>.shelves')).r);
      if (form === 'cockpit'){
        const wide = w >= 1400, pic = await box(p, '#vizbox .vchart'), tb = await box(p, '#reswrap');
        if (wide) check(`cockpit at ${w}x${h}: Data panel, chart, table, field pages and Tools bar all on screen, none over the chart`, await shown(p, '#tree') && await shown(p, '#reswrap') && await shown(p, '#wiki') && await shown(p, '#adbar') && apart(await box(p, '.pane.right'), vb) && apart(await box(p, '#adbar'), vb) && apart(await box(p, '.pane.right'), await box(p, '#adbar')));
        else check(`cockpit at ${w}x${h}: too narrow for the side lists, so Data panel, chart and table show and the lists wait one press away`, await shown(p, '#tree') && await shown(p, '#reswrap') && await p.evaluate(() => !document.body.classList.contains('addock') && !document.body.classList.contains('drawer')) && vb.w >= 800, vb);
        check(`cockpit at ${w}x${h}: at least 150 px of the picture shows above the table`, tb.y - pic.y >= 150, {pic, tb});
        check(`cockpit at ${w}x${h}: no toolbar control is cut off`, await p.evaluate(() => { const b = document.querySelector('#buildpane>.bar'), r = b.getBoundingClientRect(); return [...b.children].every(c => { const q = c.getBoundingClientRect(); return !q.width || (q.right <= r.right + 1 && q.left >= r.left - 1); }); }));
      }
      await p.screenshot({path: path.join(SHOTS, `test-${form}-${w}.png`)});
      await p.context().close();
    }
  }

  // ---------------------------------------------------------------- 4. reduced motion, and a dark theme
  p = await open('stage', {reducedMotion: 'reduce'});
  check('reduced motion: the tabs, the Data panel and the sentence do not animate or slide', await p.evaluate(() => { const z = s => { const c = getComputedStyle(document.querySelector(s)); return (c.transitionDuration.split(',').every(d => parseFloat(d) === 0) || c.transitionProperty === 'none') && (c.animationName === 'none' || parseFloat(c.animationDuration) === 0); }; return ['#shl-h-data', '#shl-h-top', '.pane.left', '#buildpane', '#buildpane>.shelves', '#buildpane>.bar', '#vizbar'].every(z); }));
  await p.click('#shl-h-data');
  check('reduced motion: a pressed tab\'s panel is in place at once', await p.evaluate(() => Math.abs(document.querySelector('.pane.left').getBoundingClientRect().left) < 1));
  await p.evaluate(() => FORMS.set('shell', 'guide'));
  check('reduced motion: switching form does not fade', await p.evaluate(() => { const c = getComputedStyle(document.getElementById('buildpane')); return c.animationName === 'none' && +c.opacity === 1; }));
  await p.context().close();
  p = await open('stage'); await p.evaluate(() => FEEL.setLess(true)); await settle(p, 200);
  check('Studio\'s own "Less motion" does the same', await p.evaluate(() => ['#shl-h-data', '.pane.left', '#buildpane>.shelves'].every(s => { const c = getComputedStyle(document.querySelector(s)); return c.transitionDuration.split(',').every(d => parseFloat(d) === 0) || c.transitionProperty === 'none'; })));
  await p.evaluate(() => FEEL.setLess(false)); await p.context().close();
  p = await open('stage'); await p.evaluate(() => FEEL.setTheme('night')); await settle(p, 300);
  await p.click('#shl-h-top'); await p.hover('#shl-h-data'); await settle(p, 350);
  const lum = c => { const m = c.match(/[\d.]+/g).map(Number).slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * m[0] + .7152 * m[1] + .0722 * m[2]; };
  const ratio = (a, c) => { const x = lum(a), y = lum(c); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const tabs = await p.evaluate(() => ['shl-h-data', 'shl-h-top'].map(id => { const c = getComputedStyle(document.getElementById(id)); return [c.color, c.backgroundColor]; }));
  check('a dark theme (Night shift): the tabs keep their contrast, at rest and pressed (4.5:1 or more)', tabs.every(([f, g]) => ratio(f, g) >= 4.5), tabs.map(([f, g]) => [f, g, ratio(f, g).toFixed(1)]));
  await p.screenshot({path: path.join(SHOTS, 'test-stage-night.png')});
  await p.evaluate(() => FORMS.set('shell', 'guide')); await settle(p, 400);
  const badge = await p.evaluate(() => [...document.querySelectorAll('#buildpane>.shelves>[data-shl-n]')].map(e => { const c = getComputedStyle(e, '::before'), bg = c.backgroundColor === 'rgba(0, 0, 0, 0)' ? getComputedStyle(document.querySelector('#buildpane>.shelves')).backgroundColor : c.backgroundColor; return [c.color, bg]; }));
  check('a dark theme: the step numbers keep their contrast (3:1 or more, they are large and bold)', badge.length === 4 && badge.every(([f, g]) => ratio(f, g) >= 3), badge.map(([f, g]) => [f, g, ratio(f, g).toFixed(1)]));
  await p.screenshot({path: path.join(SHOTS, 'test-guide-night.png')});
  await p.evaluate(() => FEEL.setTheme('studio')); await p.context().close();

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length} of ${n} checks pass`);
  process.exit(failed.length ? 1 : 0);
})();
