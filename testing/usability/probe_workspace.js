// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The usability floor's automated half: it performs real authoring tasks on Studio's Build tab in a real browser,
// at three common desktop sizes, and measures what a Tableau or Power BI author would notice in the first minute.
// It never reads a screenshot to decide anything; every verdict comes from the page's own geometry and events.
//
// Each probe has an id that parity_floor.csv and heuristics.csv point to. Output: one JSON file of measurements and
// verdicts (default results/probe.json), which check_floor.py reads. Exit code is 0 whatever the verdicts, because
// the gate (check_floor.py) decides what blocks; this file only measures.
//
// Run: node testing/usability/probe_workspace.js [path/to/studio.html] [out.json]
'use strict';
const path = require('path'), fs = require('fs');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const ROOT = path.join(__dirname, '..', '..');
const PAGE = process.argv[2] || path.join(ROOT, 'semantic-layer', 'ux', 'studio.html');
// PROBE_QUERY=?adapt=focus measures the same page in another workspace (adapt/): the floor holds in every one
const QUERY = process.env.PROBE_QUERY || '';
// PROBE_ONLY=id1,id2 runs a targeted subset (used by verify_floor_faults.js to falsify individual probes quickly)
const ONLY = process.env.PROBE_ONLY ? new Set(process.env.PROBE_ONLY.split(',').map(s => s.trim()).filter(Boolean)) : null;
const want = id => !ONLY || ONLY.has(id);
const SIZE_PROBES = ['P1-canvas-at-rest','P2-dropzones-above-canvas','P3-field-pane-height','P4-field-pane-collapses','P5a-context-menu-field','P5b-context-menu-shelf-piece','P5c-context-menu-mark','P6-drag-and-see-round-trip','P7-realistic-scale','P8-field-search','P65-zero-horizontal-overflow'];
const OUT = process.argv[3] || path.join(__dirname, 'results', 'probe.json');
const SIZES = [[1280, 800], [1440, 900], [1920, 1080]];
// The floor's thresholds. Each is the competitor's resting layout, rounded in their favour. See README.md.
const T = {
  canvas_visible: 0.9,     // share of the view's area on screen at rest (Tableau and Power BI: the whole view)
  canvas_min_share: 0.4,   // the view is at least this share of the window height (a 10 px view isn't a view)
  dropzone_share: 0.2,     // share of the window height the drop targets may take above the view (Tableau: ~3 thin shelves)
  field_pane_share: 0.7,   // share of the window height the field list gets (both tools: nearly full height)
  layer_fields: 300,       // a realistic workspace: hundreds of objects ...
  layer_count: 2,          // ... from more than one semantic layer
};

// The results are bound to the exact page they measured, so check_floor.py can refuse stale ones.
const page_sha256 = require('crypto').createHash('sha256').update(fs.readFileSync(PAGE)).digest('hex');
const results = {page: path.relative(ROOT, PAGE), page_sha256, when: new Date().toISOString(), thresholds: T, sizes: {}, probes: {}};
function verdict(id, pass, detail) {
  const p = results.probes[id] || (results.probes[id] = {pass: true, detail: []});
  p.pass = p.pass && !!pass; p.detail.push(detail);
  console.log(`${pass ? 'PASS' : 'FAIL'}  ${id}  ${JSON.stringify(detail)}`);
}

(async () => {
  const b = await chromium.launch();
  if (!ONLY || SIZE_PROBES.some(id => ONLY.has(id))) for (const [w, h] of SIZES) {
    const p = await b.newPage({viewport: {width: w, height: h}});
    await p.goto('file://' + path.resolve(PAGE) + QUERY + '#build');
    await p.waitForTimeout(2000);
    // A first-time user sees the welcome line; dismissing it is what any user does, so we do it too.
    await p.evaluate(() => { const g = [...document.querySelectorAll('#welcome button')].find(x => /got it/i.test(x.textContent)); if (g) g.click(); });
    await p.evaluate(() => { if (window.PICKER && PICKER.all) PICKER.all(); });
    await p.waitForTimeout(400);
    const size = `${w}x${h}`;

    const geo = await p.evaluate(() => {
      // Visible means it has layout boxes (offsetParent is null for position:fixed, so it isn't used).
      const r = id => { const e = document.getElementById(id); if (!e || !e.getClientRects().length) return null; const b = e.getBoundingClientRect(); return {x: b.x, y: b.y, w: b.width, h: b.height}; };
      const shelves = ['sh-vals', 'sh-rows', 'sh-filters', 'sh-viz', 'sh-with', 'snapplate', 'snapas', 'snapwith'].map(r).filter(Boolean);
      const core = ['sh-vals', 'sh-rows'].every(id => r(id));
      const canvas = r('vizbox'), tree = r('tree');
      const vh = innerHeight, onScreen = b => b ? Math.max(0, Math.min(b.y + b.h, vh) - Math.max(b.y, 0)) : 0;
      const zTop = shelves.length ? Math.min(...shelves.map(s => s.y)) : 0, zBot = shelves.length ? Math.max(...shelves.map(s => s.y + s.h)) : 0;
      // Count the real field rows (also the ones scrolled out of view), never a number the page prints.
      const rows = [...new Set(document.querySelectorAll('#tree [draggable=true], #tree .obj'))];
      const name = e => e.textContent.split('\n').map(x => x.trim()).filter(x => x.length > 1)[0] || '';
      const fields = new Set(rows.map(name).filter(Boolean)).size;
      const layers = new Set(rows.map(e => { const l = e.closest('[data-layer]'); return l ? l.getAttribute('data-layer') : 'one'; })).size;
      const rowH = rows[0] ? rows[0].getBoundingClientRect().height : 0;
      return {vh, canvas, tree, core, shelves: shelves.length, vis: canvas && canvas.h ? onScreen(canvas) / canvas.h : 0,
              canvasShare: canvas ? canvas.h / vh : 0, treeShown: onScreen(tree), zTop, zBot, zoneH: zBot - zTop, rowH,
              treeRowsVisible: rowH ? Math.floor(onScreen(tree) / rowH) : 0, fields, layers: rows.length ? layers : 0};
    });
    results.sizes[size] = geo;

    verdict('P1-canvas-at-rest', geo.vis >= T.canvas_visible && geo.canvasShare >= T.canvas_min_share,
      {size, canvas_visible: +geo.vis.toFixed(2), canvas_top: Math.round(geo.canvas ? geo.canvas.y : -1), canvas_height_share: +geo.canvasShare.toFixed(2), window_h: h});
    verdict('P2-dropzones-above-canvas', geo.core && geo.shelves > 0 && geo.zoneH > 0 && !!geo.canvas && geo.zBot <= geo.canvas.y + 1 && geo.zoneH / h <= T.dropzone_share,
      {size, rows_and_values_zones_found: geo.core, dropzone_height: Math.round(geo.zoneH), share: +(geo.zoneH / h).toFixed(2), above_canvas: !!geo.canvas && geo.zBot <= geo.canvas.y + 1});
    verdict('P3-field-pane-height', geo.treeShown / h >= T.field_pane_share,
      {size, field_list_on_screen: Math.round(geo.treeShown), share: +(geo.treeShown / h).toFixed(2), rows_visible: geo.treeRowsVisible});

    // P4: a control collapses (or tucks) the field pane, the pane really goes, the view gains the room, and a second
    // press brings the pane back. The control is held as a handle, so a label that flips (Hide/Show) can't lose it.
    const btn = await p.evaluateHandle(() => {
      const re = /(hide|collapse|tuck|toggle|pop|dock|minimi[sz]e).*(field|data|pane|panel|dictionary|sidebar)|(field|data|pane|panel|dictionary|sidebar).*(hide|collapse|tuck|toggle|pop|dock|minimi[sz]e)/i;
      return [...document.querySelectorAll('button,[role=button]')].find(x => x.getClientRects().length && re.test([x.title, x.getAttribute('aria-label'), x.textContent].join(' ')) && !/picture|wiring|source/i.test(x.textContent)) || null;
    });
    const has = await btn.evaluate(b => !!b);
    const paneState = () => p.evaluate(() => { const t = document.getElementById('tree'), c = document.getElementById('vizbox');
      const tb = t && t.getClientRects().length ? t.getBoundingClientRect() : null;
      // Shown means a point of the list is really on top at its centre (clipped, covered or zero-width means gone).
      let shown = false;
      if (tb && tb.width > 0 && tb.height > 0) { const x = Math.min(Math.max(tb.x + tb.width / 2, 0), innerWidth - 1), y = Math.min(Math.max(tb.y + 30, 0), innerHeight - 1);
        const hit = document.elementFromPoint(x, y); shown = !!hit && t.contains(hit); }
      return {treeW: shown ? tb.width : 0, canvasW: c ? c.getBoundingClientRect().width : 0}; });
    let col = null;
    if (has) {
      const s0 = await paneState();
      await btn.evaluate(b => b.click()); await p.waitForTimeout(450);
      const s1 = await paneState();
      await btn.evaluate(b => b.click()); await p.waitForTimeout(450);
      const s2 = await paneState();
      col = {pane_hidden: s1.treeW < 40, canvas_width_gained: Math.round(s1.canvasW - s0.canvasW), pane_back: s2.treeW >= 0.8 * s0.treeW && s0.treeW > 0};
    }
    verdict('P4-field-pane-collapses', !!col && col.pane_hidden && col.canvas_width_gained > 100 && col.pane_back,
      {size, control: has ? await btn.evaluate(b => b.getAttribute('aria-label') || b.title || b.textContent.trim().slice(0, 30)) : null, ...(col || {})});

    // P5a-c: right-click opens a real menu at the pointer (not there before, 3+ commands), on a field, on a piece on a
    // drop zone, and on a mark in the chart; choosing a command closes it. ARIA roles are required on purpose: a menu
    // a screen reader can't name doesn't meet the floor.
    const menus = () => p.evaluate(() => [...document.querySelectorAll('[role=menu]')]
      .filter(e => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden')
      .map(e => { const r = e.getBoundingClientRect(); return {x: r.x, y: r.y, w: r.width, h: r.height,
        items: e.querySelectorAll('[role=menuitem],[role=menuitemcheckbox],[role=menuitemradio]').length}; }));
    const targets = [
      ['P5a-context-menu-field', 'field', '#tree [draggable=true], #tree .obj'],
      ['P5b-context-menu-shelf-piece', 'shelf piece', '#sh-rows [draggable=true], #sh-vals [draggable=true], #sh-rows .chip, #sh-vals .chip'],
      ['P5c-context-menu-mark', 'chart mark', '#vizbox svg rect, #vizbox svg path, #vizbox svg circle'],
    ];
    for (const [id, what, sel] of targets) {
      // A mark is a shape with real area, not an icon or a hairline.
      const el = await p.evaluateHandle(s => [...document.querySelectorAll(s)].find(e => { const b = e.getBoundingClientRect(); return e.getClientRects().length && b.width >= 6 && b.height >= 6 && b.width * b.height < 0.5 * innerWidth * innerHeight; }) || null, sel);
      if (!(await el.evaluate(e => !!e))) { verdict(id, false, {size, on: what, found: false}); continue; }
      await el.evaluate(e => e.scrollIntoView({block: 'center'})); await p.waitForTimeout(150);
      const box = await el.evaluate(e => { const b = e.getBoundingClientRect(); return {x: b.x, y: b.y, w: b.width, h: b.height}; });
      const at = {x: box.x + Math.min(20, box.w / 2), y: box.y + Math.min(10, box.h / 2)};
      const before = await menus();
      await p.mouse.click(at.x, at.y, {button: 'right'});
      await p.waitForTimeout(250);
      const after = await menus();
      const same = (m, n) => Math.abs(m.x - n.x) < 2 && Math.abs(m.y - n.y) < 2;
      const near = after.filter(m => !before.some(n => same(m, n)))
        .filter(m => at.x >= m.x - 60 && at.x <= m.x + m.w + 60 && at.y >= m.y - 60 && at.y <= m.y + m.h + 60)
        .sort((m, n) => n.items - m.items);
      const best = near[0];
      let closes = false;
      if (best) {
        await p.evaluate(b => { const m = [...document.querySelectorAll('[role=menu]')].find(e => { const r = e.getBoundingClientRect(); return Math.abs(r.x - b.x) < 2 && Math.abs(r.y - b.y) < 2; });
          const it = m && [...m.querySelectorAll('[role=menuitem]')].find(i => !/remove|delete|clear|hide/i.test(i.textContent)); if (it) it.click(); }, best);
        await p.waitForTimeout(250);
        closes = !(await menus()).some(m => same(m, best));
      }
      verdict(id, !!best && best.items >= 3 && closes, {size, on: what, menu_at_pointer: !!best, items: best ? best.items : 0, closes_on_command: closes});
      await p.keyboard.press('Escape');
      await p.evaluate(() => scrollTo(0, 0)); await p.evaluate(() => document.querySelectorAll('*').forEach(e => { if (e.scrollTop && e.id !== 'tree') e.scrollTop = 0; }));
    }

    // P6: the round trip a Tableau author does all day: scroll the field list to its last field, drag it to Rows,
    // and look at the result. The drop must do something (a piece lands or a refusal says why), and no scrolling of
    // anything but the field list may be forced.
    const trip = await p.evaluate(() => {
      const t = document.getElementById('tree'); if (t) t.scrollTop = t.scrollHeight;
      const rows = t ? [...t.querySelectorAll('[draggable=true]')] : []; const last = rows[rows.length - 1];
      const shelf = document.getElementById('sh-rows');
      const inView = e => { const b = e.getBoundingClientRect(); return b.top >= 0 && b.bottom <= innerHeight; };
      const name = e => e.textContent.split('\n').map(x => x.trim()).filter(x => x.length > 1)[0] || null;
      return {lastField: last ? name(last) : null, lastInView: last ? inView(last) : false, shelfInView: shelf ? inView(shelf) : false};
    });
    // The drop answered if the page changed what it says: a piece landed, a refusal explained itself, the chart redrew.
    const sig = () => p.evaluate(() => { const s = document.getElementById('sh-rows');
      return {pieces: s ? s.querySelectorAll('[draggable=true], .chip').length : 0, notes: document.body.innerText.length + ':' + document.body.innerText.slice(-4000)}; });
    const s0 = await sig();
    let dragErr = null;
    await p.locator('#tree [draggable=true]').last().dragTo(p.locator('#sh-rows'), {force: true, timeout: 3000}).catch(e => { dragErr = String(e).split('\n')[0]; });
    await p.waitForTimeout(500);
    const s1 = await sig();
    const answered = s1.pieces !== s0.pieces || s1.notes !== s0.notes;
    const after = await p.evaluate(() => { const c = document.getElementById('vizbox'); if (!c) return {canvasFullyInView: false}; const b = c.getBoundingClientRect(); return {canvasFullyInView: b.top >= 0 && b.bottom <= innerHeight}; });
    const forced = (trip.lastInView ? 0 : 1) + (trip.shelfInView ? 0 : 1) + (after.canvasFullyInView ? 0 : 1);
    verdict('P6-drag-and-see-round-trip', forced === 0 && answered && !dragErr, {size, ...trip, ...after, drop_answered: answered, drag_error: dragErr, forced_scrolls: forced});

    // P7: the layer under test is realistic. A floor checked on 38 fields says nothing about 300.
    verdict('P7-realistic-scale', geo.fields >= T.layer_fields && geo.layers >= T.layer_count,
      {size, fields_counted_in_tree: geo.fields, semantic_layers: geo.layers, need: `${T.layer_fields}+ fields from ${T.layer_count}+ layers`});

    // P8: typing in the field search narrows the list (both tools have a field search box that filters as you type).
    const search = await p.evaluate(async () => {
      const box = [...document.querySelectorAll('input')].find(i => i.getClientRects().length && /search/i.test((i.placeholder || '') + (i.getAttribute('aria-label') || '')) && i.closest('#side, .pane, aside, nav, [id*=side], [class*=side], [class*=pane]') !== null)
        || [...document.querySelectorAll('input')].find(i => i.getClientRects().length && /search fields/i.test(i.placeholder || ''));
      if (!box) return {found: false};
      const shown = () => [...document.querySelectorAll('#tree [draggable=true], #tree .obj')].filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden').length;
      const rows = [...document.querySelectorAll('#tree [draggable=true], #tree .obj')];
      const pick = rows[Math.floor(rows.length / 2)]; const word = pick ? pick.textContent.split('\n').map(x => x.trim()).filter(x => x.length > 3)[0] : '';
      const n0 = shown();
      box.focus(); box.value = word; box.dispatchEvent(new Event('input', {bubbles: true})); box.dispatchEvent(new KeyboardEvent('keyup', {bubbles: true}));
      await new Promise(r => setTimeout(r, 400));
      const n1 = shown();
      box.value = ''; box.dispatchEvent(new Event('input', {bubbles: true}));
      return {found: true, query: word, rows_before: n0, rows_after: n1};
    });
    verdict('P8-field-search', search.found && search.rows_after > 0 && search.rows_after < search.rows_before, {size, ...search});
    // P65: zero horizontal document overflow at realistic scale (300+ fields, shelves populated) across every desktop size.
    const ov = await p.evaluate(() => ({scroll_width: document.documentElement.scrollWidth, inner_width: window.innerWidth, overflow_px: document.documentElement.scrollWidth - window.innerWidth}));
    verdict('P65-zero-horizontal-overflow', ov.overflow_px <= 1, {size, ...ov});
    await p.close();
  }

  // ---- Task probes (P9 on): one authoring command each, at 1440x900, on a fresh page. Each one performs the
  // command the way an author would (keyboard, right-click menu, or one visible control) and checks its effect,
  // so the row's depth is the number of actions the probe actually took. Missing hooks fail; nothing is skipped.
  // These are Studio's own commands, so the generic fixture doesn't carry them; master before the dock work is
  // their known-bad twin (it must fail them).
  const fresh = async () => {
    const p = await b.newPage({viewport: {width: 1440, height: 900}});
    await p.goto('file://' + path.resolve(PAGE) + QUERY + '#build'); await p.waitForTimeout(1800);
    await p.evaluate(() => { const g = [...document.querySelectorAll('#welcome button')].find(x => /got it/i.test(x.textContent)); if (g) g.click(); if (window.PICKER && PICKER.all) PICKER.all(); });
    await p.waitForTimeout(300); return p;
  };
  const vis = 'e => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== "hidden" && getComputedStyle(e).display !== "none"';
  // Right-click an element, then choose the menu item whose text matches; returns whether both steps happened.
  const menuCmd = async (p, sel, itemRe, pick) => {
    const h = await p.evaluateHandle(([s, f, pk]) => { const all = [...document.querySelectorAll(s)].filter(eval(f)); return (pk === 'last' ? all[all.length - 1] : all.find(e => { const b = e.getBoundingClientRect(); return b.width >= 6 && b.height >= 6; })) || null; }, [sel, vis, pick || 'first']);
    if (!(await h.evaluate(e => !!e))) return {target: false};
    await h.evaluate(e => e.scrollIntoView({block: 'center'})); await p.waitForTimeout(120);
    const bx = await h.evaluate(e => { const b = e.getBoundingClientRect(); return {x: b.x + Math.min(12, b.width / 2), y: b.y + Math.min(8, b.height / 2)}; });
    await p.mouse.click(bx.x, bx.y, {button: 'right'}); await p.waitForTimeout(200);
    const item = await p.evaluateHandle(([re, f]) => { const r = new RegExp(re, 'i');
      return [...document.querySelectorAll('[role=menu] [role^=menuitem]:not([aria-disabled=true])')].filter(eval(f)).find(i => r.test(i.textContent)) || null; }, [itemRe.source, vis]);   // a disabled item (the format already in use) is not a command
    if (!(await item.evaluate(e => !!e))) { await p.keyboard.press('Escape'); return {target: true, item: false}; }
    const label = await item.evaluate(e => e.textContent.trim().slice(0, 40));
    await item.evaluate(e => e.click()); await p.waitForTimeout(300);
    return {target: true, item: label};
  };
  const task = async (id, depth, fn) => {
    if (!want(id)) return;
    const p = await fresh(); let out;
    try { out = await fn(p); } catch (e) { out = {pass: false, error: String(e).split('\n')[0]}; }
    verdict(id, out.pass, {size: '1440x900', actions: depth, ...out}); await p.close();
  };
  const sh = p => p.evaluate(() => [...document.querySelectorAll('#sh-vals, #sh-rows, #sh-filters')].map(s => [...s.querySelectorAll('.chip,[draggable=true]')].map(c => c.getAttribute('data-id') || c.textContent.trim()).join(',')).join('|'));
  const vizSig = p => p.evaluate(() => { const v = document.getElementById('vizbox'); return v ? v.innerHTML.length + ':' + v.innerHTML.slice(0, 3000) : ''; });
  // Double-click fields not yet on the board (skipping locked ones) until one lands; a refusal is a fair answer for
  // a field that doesn't fit, so up to five are tried.
  const dblAdd = async p => {
    const a = await sh(p);
    const ids = await p.evaluate(() => { const on = new Set([...document.querySelectorAll('#sh-vals .chip, #sh-rows .chip, #sh-filters .chip')].map(c => c.getAttribute('data-id')));
      return [...document.querySelectorAll('#tree .obj[data-id]')].filter(o => !on.has(o.getAttribute('data-id')) && !/🔒/.test(o.textContent) && !o.classList.contains('dhid')).slice(0, 5).map(o => o.getAttribute('data-id')); });
    for (const id of ids) { await p.dblclick(`#tree .obj[data-id="${id}"]`).catch(() => {}); await p.waitForTimeout(350); if ((await sh(p)) !== a) return {before: a, field: id, tried: ids.indexOf(id) + 1}; }
    return {before: a, field: null, tried: ids.length};
  };

  await task('P9-rename-f2', 1, async p => {
    const id = await p.evaluate(() => { const o = document.querySelector('#tree .obj[data-id]'); if (!o) return null; o.setAttribute('tabindex', o.getAttribute('tabindex') || '0'); o.focus(); return o.getAttribute('data-id'); });
    if (!id) return {pass: false, field: null};
    await p.keyboard.press('F2'); await p.waitForTimeout(200);
    const inp = await p.$('input.dren'); if (!inp) return {pass: false, editor: false};
    await inp.fill('Probe renamed'); await p.keyboard.press('Enter'); await p.waitForTimeout(250);
    const nm = await p.evaluate(i => { const o = document.querySelector(`#tree .obj[data-id="${i}"]`); const n = o && o.querySelector('.nm'); return n ? n.textContent.trim() : null; }, id);
    return {pass: nm === 'Probe renamed', editor: true, name_after: nm};
  });
  await task('P10-hide-field', 2, async p => {
    const id = await p.evaluate(() => { const o = [...document.querySelectorAll('#tree .obj[data-id]')].pop(); return o && o.getAttribute('data-id'); });
    const m = await menuCmd(p, `#tree .obj[data-id="${id}"]`, /^\s*hide\b/);
    const st = await p.evaluate(([i, f]) => { const o = document.querySelector(`#tree .obj[data-id="${i}"]`); return {hidden: !!o && (o.classList.contains('dhid') || !eval(f)(o)), count: (document.querySelector('#dbar .dhidn') || {}).textContent || ''}; }, [id, vis]);
    return {pass: !!m.item && st.hidden && /1/.test(st.count), ...m, ...st};
  });
  await task('P11-new-calc-from-field', 2, async p => {
    const name = await p.evaluate(() => { const o = document.querySelector('#tree .obj[data-id] .nm'); return o && o.textContent.trim(); });
    const m = await menuCmd(p, '#tree .obj[data-id]', /new calc/);
    const expr = await p.evaluate(() => { const e = document.getElementById('expr'); return e ? (e.value || e.textContent) : null; });
    return {pass: !!m.item && !!expr && !!name && expr.includes('[' + name + ']'), ...m, expr: expr && expr.slice(0, 60)};
  });
  // One click on a layer chip (Studio moved from a select to visible chips so this is one action, as in Tableau).
  await task('P12-switch-layer', 1, async p => {
    const shown = () => p.evaluate(f => [...document.querySelectorAll('#tree .obj')].filter(eval(f)).map(o => o.getAttribute('data-id')).join(','), vis);
    const chips = await p.$$('#dlayer [data-dlayer]'); if (chips.length < 3) return {pass: false, switcher: false, chips: chips.length};
    const a = await shown(); await chips[chips.length - 1].click(); await p.waitForTimeout(300); const b2 = await shown();
    return {pass: b2 !== a && b2.length > 0, switcher: true, chips: chips.length, changed: b2 !== a};
  });
  await task('P13-swap', 1, async p => {
    const a = await sh(p); const btn = await p.$('#vizbox [data-dswap]'); if (!btn) return {pass: false, control: false};
    await btn.click(); await p.waitForTimeout(300); const b2 = await sh(p);
    await btn.click(); await p.waitForTimeout(300); const c = await sh(p);
    return {pass: b2 !== a && c === a, changed: b2 !== a, back: c === a};
  });
  await task('P14-tooltip-editor', 1, async p => {
    const btn = await p.$('#vizbox [data-dtipbtn]'); if (!btn) return {pass: false, control: false};
    await btn.click(); await p.waitForTimeout(250);
    const d = await p.evaluate(f => { const e = document.getElementById('dtip'); return {dialog: !!e && e.getAttribute('role') === 'dialog' && eval(f)(e)}; }, vis);
    return {pass: d.dialog, ...d};
  });
  await task('P15-new-sheet', 1, async p => {
    const n0 = await p.evaluate(() => document.querySelectorAll('#dsheets [role=tab]').length);
    const btn = await p.$('#dsheets [data-dnewsheet]'); if (!btn) return {pass: false, control: false};
    await btn.click(); await p.waitForTimeout(300);
    const n1 = await p.evaluate(() => document.querySelectorAll('#dsheets [role=tab]').length);
    return {pass: n1 === n0 + 1, tabs_before: n0, tabs_after: n1};
  });
  await task('P16-duplicate-sheet', 2, async p => {
    const n0 = await p.evaluate(() => document.querySelectorAll('#dsheets [role=tab]').length);
    const m = await menuCmd(p, '#dsheets [role=tab]', /duplicate/);
    const n1 = await p.evaluate(() => document.querySelectorAll('#dsheets [role=tab]').length);
    return {pass: !!m.item && n1 === n0 + 1, ...m, tabs_before: n0, tabs_after: n1};
  });
  await task('P17-save-ctrl-s', 1, async p => {
    await p.evaluate(() => localStorage.removeItem('derpy-dock-workbook'));
    const before = await sh(p);
    await p.click('#vizbox', {position: {x: 5, y: 5}}).catch(() => {});
    await p.keyboard.press('Control+s'); await p.waitForTimeout(300);
    const saved = await p.evaluate(() => !!localStorage.getItem('derpy-dock-workbook'));
    await p.reload(); await p.waitForTimeout(1800);
    const after = await sh(p);
    return {pass: saved && after === before, saved, board_back_after_reload: after === before};
  });
  await task('P18-keep-only-from-mark', 2, async p => {
    const m = await menuCmd(p, '#vizbox svg rect, #vizbox svg path, #vizbox svg circle', /keep only/);
    const n = await p.evaluate(() => document.querySelectorAll('#sh-filters .chip.dvf').length);
    return {pass: !!m.item && n > 0, ...m, filter_pills: n};
  });
  await task('P19-aggregation', 2, async p => {
    const m = await menuCmd(p, '#sh-vals .chip', /average/);
    const n = await p.evaluate(() => document.querySelectorAll('#sh-vals .chip .dagg, #sh-vals .dagg').length);
    return {pass: !!m.item && n > 0, ...m, badges: n};
  });
  await task('P20-filter-control', 2, async p => {
    const m = await menuCmd(p, '#sh-rows .chip, #sh-filters .chip', /filter control/);
    const n = await p.evaluate(() => document.querySelectorAll('#vizbox .dvslicers [data-dvsl]').length);
    return {pass: !!m.item && n > 0, ...m, controls: n};
  });
  await task('P21-group-values', 2, async p => {
    // a dimension: grouping is for a field with values (Tableau offers Create > Group on dimensions)
    const m = await menuCmd(p, '#tree .obj[data-id]:has(.role.r-dimension)', /group values/);
    const ok = await p.evaluate(f => [...document.querySelectorAll('[role=menu] input, .ctxmenu .dmin, .ctxmenu input')].some(eval(f)), vis);
    return {pass: !!m.item && ok, ...m, editor_open: ok};
  });
  await task('P22-move-to-folder', 2, async p => {
    const m = await menuCmd(p, '#tree .obj[data-id]', /folder/);
    const ok = await p.evaluate(f => [...document.querySelectorAll('[role=menu] input, .ctxmenu .dmin, .ctxmenu input')].some(eval(f)), vis);
    return {pass: !!m.item && ok, ...m, editor_open: ok};
  });
  await task('P23-full-screen', 1, async p => {
    const btn = await p.$('#vizbox [data-dfull]'); if (!btn) return {pass: false, control: false};
    const w0 = await p.evaluate(() => document.getElementById('vizbox').getBoundingClientRect().width);
    await btn.click(); await p.waitForTimeout(300);
    const s = await p.evaluate(() => ({on: document.body.classList.contains('dfull'), w: document.getElementById('vizbox').getBoundingClientRect().width}));
    await p.keyboard.press('Escape'); await p.waitForTimeout(250);
    const off = await p.evaluate(() => !document.body.classList.contains('dfull'));
    return {pass: s.on && s.w > w0 + 100 && off, full: s.on, width_gained: Math.round(s.w - w0), esc_exits: off};
  });
  await task('P24-undo-keyboard', 1, async p => {
    const d = await dblAdd(p); if (!d.field) return {pass: false, could_change_board: false};
    await p.keyboard.press('Control+z'); await p.waitForTimeout(300);
    const undone = (await sh(p)) === d.before;
    return {pass: undone, change: 'double-click ' + d.field, undone};
  });
  await task('P25-double-click-adds', 1, async p => {
    const d = await dblAdd(p);
    return {pass: !!d.field, field: d.field, fields_tried: d.tried};
  });
  await task('P26-change-chart-type', 1, async p => {
    const a = await vizSig(p);
    const ok = await p.evaluate(() => { const bs = [...document.querySelectorAll('#vizbar button')].filter(b => b.getClientRects().length && !b.disabled && b.getAttribute('aria-pressed') !== 'true' && /^\s*(table|line|area|heatmap|scatter)\b/i.test(b.textContent) && !/native/i.test(b.textContent));
      if (!bs.length) return false; bs[0].click(); return bs[0].textContent.trim().slice(0, 20); });
    await p.waitForTimeout(400);
    return {pass: !!ok && (await vizSig(p)) !== a, clicked: ok};
  });
  await task('P27-tile-cross-filter', 1, async p => {
    await p.evaluate(() => { if (typeof switchTab === 'function') switchTab('dash'); }); await p.waitForTimeout(600);
    const mark = await p.$('#tiles .tile [data-dv]'); if (!mark) return {pass: false, mark: false};
    await mark.click({force: true}); await p.waitForTimeout(300);
    const f = await p.evaluate(() => typeof state !== 'undefined' && !!state.dashFocus);
    return {pass: f, focus_set: f};
  });

  // ---- P28 on: probes for the rows that were only claimed, so the gate can go clean. Same rules: one command
  // each, performed as an author would, its effect checked, its action count reported.
  const vizChanged = async (p, act) => { const a = await vizSig(p); await act(); await p.waitForTimeout(450); return (await vizSig(p)) !== a; };
  const clickSel = async (p, sel) => { const e = await p.$(sel); if (!e) return false; await e.scrollIntoViewIfNeeded().catch(() => {}); await e.click(); return true; };
  await task('P28-data-table', 1, async p => {
    const t0 = await p.evaluate(() => document.querySelectorAll('#vizbox table').length);
    const ok = await clickSel(p, '#vizbox [data-vztable]'); await p.waitForTimeout(400);
    const t1 = await p.evaluate(() => document.querySelectorAll('#vizbox table').length);
    return {pass: ok && t1 > t0, control: ok, tables_before: t0, tables_after: t1};
  });
  await task('P29-data-labels', 1, async p => { let ok = false; const ch = await vizChanged(p, async () => { ok = await clickSel(p, '#vizbox [data-vzlabels]'); }); return {pass: ok && ch, control: ok, view_changed: ch}; });
  await task('P30-reference-line', 1, async p => { let ok = false; const ch = await vizChanged(p, async () => { ok = await clickSel(p, '#vizbox [data-vzref]'); }); return {pass: ok && ch, control: ok, view_changed: ch}; });
  // A list (select) is two actions: open it, pick.
  const pickOption = async (p, optRe) => p.evaluate(re => { const r = new RegExp(re, 'i');
    const s = [...document.querySelectorAll('#vizbox select, #vizbar select')].find(x => x.getClientRects().length && [...x.options].some(o => r.test(o.text)));
    if (!s) return null; const o = [...s.options].find(o => r.test(o.text)); s.value = o.value; s.dispatchEvent(new Event('change', {bubbles: true})); return o.text.trim(); }, optRe.source);
  await task('P31-quick-table-calc', 2, async p => { let o = null; const ch = await vizChanged(p, async () => { o = await pickOption(p, /% of total/); }); return {pass: !!o && ch, picked: o, view_changed: ch}; });
  await task('P32-colour-by-second-dimension', 1, async p => {
    // Rows starts with two dimensions in the example; colour must already be the encoding of the second, with a legend.
    const r = await p.evaluate(() => ({dims: document.querySelectorAll('#sh-rows .chip').length, legend: document.querySelectorAll('#vizbox [data-dv-series], #vizbox .legend, #vizbox [class*=legend]').length}));
    return {pass: r.dims >= 2 && r.legend > 0, ...r};
  });
  await task('P33-export', 2, async p => {
    const dl = p.waitForEvent('download', {timeout: 4000}).catch(() => null);
    const open = await clickSel(p, '#vizbox summary[aria-label*="Download"], #vizbox details.vexp > summary'); await p.waitForTimeout(200);
    const ok = open && await clickSel(p, '#vizbox [data-vzexp]'); const d = await dl;
    return {pass: ok && !!d, control: ok, file: d ? d.suggestedFilename() : null};
  });
  await task('P34-hover-values', 0, async p => {
    // A mark is a shape that carries data (data-dv), not a pattern swatch; first such one in the view.
    const m = (await p.$('#vizbox svg [data-dv]')) || (await p.$('#vizbox svg rect[height]:not([fill-opacity=".0"])')); if (!m) return {pass: false, mark: false};
    await m.scrollIntoViewIfNeeded(); const t0 = await p.evaluate(() => document.body.innerText.length);
    const bx = await m.boundingBox(); await p.mouse.move(bx.x + bx.width / 2, bx.y + bx.height / 2); await p.waitForTimeout(450);
    const r = await p.evaluate(() => ({tip: [...document.querySelectorAll('[role=tooltip], [class*=tip], [class*=hovercard]')].some(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden' && getComputedStyle(e).opacity !== '0' && /\d/.test(e.textContent))}));
    return {pass: r.tip, ...r};
  });
  await task('P35-drill-plus', 1, async p => {
    const a = await sh(p); const ok = await p.evaluate(() => { const b = [...document.querySelectorAll('#sh-rows [data-drill]')].find(x => x.getClientRects().length && !x.classList.contains('locked')); if (b) b.click(); return !!b; });
    await p.waitForTimeout(400); const b2 = await sh(p);
    return {pass: ok && b2 !== a, control: ok, board_changed: b2 !== a};
  });
  await task('P36-reorder-pieces', 1, async p => {
    const ids = await p.evaluate(() => [...document.querySelectorAll('#sh-rows .chip[data-id]')].map(c => c.getAttribute('data-id')));
    if (ids.length < 2) return {pass: false, pieces: ids.length};
    await p.dragAndDrop(`#sh-rows .chip[data-id="${ids[1]}"]`, `#sh-rows .chip[data-id="${ids[0]}"]`, {targetPosition: {x: 4, y: 10}}); await p.waitForTimeout(400);
    const after = await p.evaluate(() => [...document.querySelectorAll('#sh-rows .chip[data-id]')].map(c => c.getAttribute('data-id')));
    return {pass: after[0] === ids[1], before: ids.join(','), after: after.join(',')};
  });
  await task('P37-dimension-measure-cues', 0, async p => {
    const r = await p.evaluate(() => { const objs = [...document.querySelectorAll('#tree .obj[data-id]')]; const chips = [...document.querySelectorAll('#sh-vals .chip, #sh-rows .chip')];
      const cue = e => !!e.querySelector('.role[class*="r-"]'); return {fields: objs.length, fields_with_cue: objs.filter(cue).length, pieces: chips.length, pieces_with_cue: chips.filter(cue).length}; });
    return {pass: r.fields > 0 && r.fields_with_cue === r.fields && r.pieces > 0 && r.pieces_with_cue === r.pieces, ...r};
  });
  await task('P38-nested-folders', 0, async p => {
    const r = await p.evaluate(() => { const fs = [...document.querySelectorAll('#tree .folder')]; const deep = fs.filter(f => f.parentElement && f.parentElement.closest('#tree .folder')).length;
      const h = fs[0] && fs[0].querySelector('.fh'); const was = fs[0] && fs[0].classList.contains('closed'); if (h) h.click(); const now = fs[0] && document.querySelector(`#tree .folder[data-key="${fs[0].getAttribute('data-key')}"]`);
      return {folders: fs.length, nested: deep, toggles: !!now && now.classList.contains('closed') !== was}; });
    return {pass: r.folders > 0 && r.nested > 0 && r.toggles, ...r};
  });
  await task('P39-sort', 2, async p => {
    // Setup (not counted): a view Studio can sort. It keeps time in time order, as both tools do by default.
    await p.evaluate(() => { const x = document.querySelector('#sh-rows .chip[data-id="month"] .x'); if (x) x.click(); }); await p.waitForTimeout(400);
    let o = null; const ch = await vizChanged(p, async () => { o = await pickOption(p, /largest first/); }); return {pass: !!o && ch, picked: o, view_changed: ch}; });
  // ---- P44 on: the dashboard off the screen (present/present.js). Present, make one chart big, export, print.
  const toDash = async p => { await p.evaluate(() => { if (typeof switchTab === 'function') switchTab('dash'); }); await p.waitForTimeout(600); };
  await task('P44-present-dashboard', 1, async p => {
    await toDash(p); const ok = await clickSel(p, '#v-dash .pr-go'); await p.waitForTimeout(500);
    const r = await p.evaluate(() => { const o = document.getElementById('present'), t = o && o.querySelector('.pr-title'); return {shown: !!o && !o.hidden && o.getBoundingClientRect().width >= innerWidth - 2, title: t ? t.textContent : '', first: (state.dash[0] || {}).title, sentence: !!(o && o.querySelector('.pr-sent').textContent.length > 10)}; });
    return {pass: ok && r.shown && r.title === r.first && r.sentence, control: ok, ...r};
  });
  await task('P45-make-one-chart-big', 1, async p => {
    await toDash(p); const ok = await clickSel(p, '#tiles .tile [data-prbig]'); await p.waitForTimeout(500);
    const r = await p.evaluate(() => { const c = document.querySelector('#present:not([hidden]) .pr-chart'); const w = c ? c.getBoundingClientRect().width : 0; return {chart_w: Math.round(w), frac: +(w / innerWidth).toFixed(2), mode: window.PRESENT && PRESENT.state.mode}; });
    return {pass: ok && r.frac >= .7 && r.mode === 'spotlight', control: ok, ...r};
  });
  const exportProbe = (id, re) => async p => {
    await toDash(p); const dl = p.waitForEvent('download', {timeout: 60000}).catch(() => null);
    const open = await clickSel(p, '#v-dash .pr-head [data-prdo="menu"]'); await p.waitForTimeout(200);
    const ok = open && await clickSel(p, `#v-dash .pr-head [data-prexp="${id}"]`); const d = await dl;
    const name = d ? d.suggestedFilename() : null;
    return {pass: !!ok && !!name && re.test(name), control: open, item: ok, file: name};
  };
  await task('P46-export-slides', 2, exportProbe('pptx', /\.pptx$/));
  await task('P47-export-pdf', 2, exportProbe('pdf', /\.pdf$/));
  await task('P48-export-images', 2, exportProbe('png', /\.zip$/));
  await task('P49-print-dashboard', 1, async p => {
    await toDash(p); await p.evaluate(() => { window.__pages = -1; window.print = () => { dispatchEvent(new Event('beforeprint')); window.__pages = document.querySelectorAll('#prprint .prp').length; dispatchEvent(new Event('afterprint')); }; });
    await p.keyboard.press('Control+p'); await p.waitForTimeout(400);
    const r = await p.evaluate(() => ({pages: window.__pages, tiles: state.dash.length}));
    return {pass: r.pages > 0 && r.pages === r.tiles, ...r};
  });
  // ---- P50 on: the dashboard arranged and read by keyboard (dash/arrange.js)
  await task('P50-move-tile', 1, async p => {
    await toDash(p); const t0 = await p.evaluate(() => state.dash.map(t => t.title)); if (t0.length < 2) return {pass: false, tiles: t0.length};
    const a = await p.evaluate(() => { const r = document.querySelector('#tiles .tile[data-ti="0"] > h5').getBoundingClientRect(); return {x: r.left + 30, y: r.top + r.height / 2}; });
    const z = await p.evaluate(() => { const r = document.querySelector('#tiles .tile[data-ti="1"]').getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2}; });
    await p.mouse.move(a.x, a.y); await p.mouse.down(); for (let k = 1; k <= 8; k++) await p.mouse.move(a.x + (z.x - a.x) * k / 8, a.y + (z.y - a.y) * k / 8);
    await p.mouse.up(); await p.waitForTimeout(400);
    const t1 = await p.evaluate(() => state.dash.map(t => t.title)), dom = await p.evaluate(() => [...document.querySelectorAll('#tiles .tile[data-ti] > h5')].map(h => h.textContent));
    return {pass: t1[1] === t0[0] && JSON.stringify(dom) === JSON.stringify(t1), before: t0.slice(0, 2).join(' | '), after: t1.slice(0, 2).join(' | ')};
  });
  await task('P51-chart-marks-by-keyboard', 1, async p => {
    // Tab reaches a chart's marks as ONE stop, arrows move real focus between marks, Enter cross-filters like a click
    await toDash(p); const bi = await p.evaluate(() => state.dash.findIndex(t => t.viz === 'bars')); if (bi < 0) return {pass: false, bars_tile: false};
    await p.focus(`#tiles .tile[data-ti="${bi}"] .rchip`).catch(() => {});
    let tabs = 0, on = false; while (tabs < 12 && !on){ await p.keyboard.press('Tab'); tabs++; on = await p.evaluate(i => { const a = document.activeElement; return !!a && !!a.closest(`#tiles .tile[data-ti="${i}"]`) && a.matches('[data-cfd]'); }, bi); }
    const a = await p.evaluate(() => document.activeElement.getAttribute('aria-label'));
    await p.keyboard.press('ArrowRight'); const b2 = await p.evaluate(() => ({lab: document.activeElement.getAttribute('aria-label'), mark: document.activeElement.matches('[data-cfd]')}));
    await p.keyboard.press('Enter'); await p.waitForTimeout(200);
    const r = await p.evaluate(() => ({filtered: !!state.dashFocus, stops: [...document.querySelectorAll('#tiles [data-cfd][tabindex="0"], #tiles svg.dv-svg[tabindex="0"]')].length, tiles: state.dash.length}));
    return {pass: on && b2.mark && b2.lab !== a && r.filtered && r.stops <= r.tiles, tabs_from_receipt: tabs, ...r};
  });
  await task('P43-sort-one-click', 1, async p => {
    // Tableau sorts with one press of the sort icon on the axis or toolbar; Studio needs the same: [data-dsort].
    await p.evaluate(() => { const x = document.querySelector('#sh-rows .chip[data-id="month"] .x'); if (x) x.click(); }); await p.waitForTimeout(400);
    let ok = false; const ch = await vizChanged(p, async () => { ok = await clickSel(p, '#vizbox [data-dsort]'); });
    return {pass: ok && ch, control: ok, view_changed: ch};
  });
  await task('P40-format-numbers', 2, async p => {
    // the effect: the chart's numbers are drawn in the new format, so the drawn view changes
    let m = {}; const ch = await vizChanged(p, async () => { m = await menuCmd(p, '#vizbox svg rect, #vizbox svg path', /format .* as/); });
    return {pass: !!m.item && ch, view_changed: ch, ...m};
  });
  await task('P41-make-parameter', 1, async p => {
    const a = await p.evaluate(() => document.querySelectorAll('#sh-with .chip, #snapwith .chip, #sh-with [data-param], #snapwith [data-param]').length);
    const ok = await p.evaluate(() => { const b = [...document.querySelectorAll('#snapwith .snapnext button, #sh-with .snapnext button')].find(x => x.getClientRects().length); if (b) b.click(); return !!b; });
    await p.waitForTimeout(400);
    const n = await p.evaluate(() => document.querySelectorAll('#sh-with .chip, #snapwith .chip, #sh-with [data-param], #snapwith [data-param]').length);
    return {pass: ok && n > a, control: ok, params_before: a, params_after: n};
  });
  await task('P42-new-calc-button', 1, async p => {
    const ok = await clickSel(p, '#dbar [data-dcalc]'); await p.waitForTimeout(500);
    const r = await p.evaluate(() => { const e = document.getElementById('expr'); return {editor: !!e && e.getClientRects().length > 0}; });
    return {pass: ok && r.editor, control: ok, ...r};
  });
  // ---- P52 on (C22): 13 additional task probes (+ P65 above = 14 new Tableau/Power BI floor checks).
  await task('P52-remove-piece-keyboard', 1, async p => {
    await menuCmd(p, '#vizbox svg rect, #vizbox svg path', /keep only/);
    const vf0 = await p.evaluate(() => document.querySelectorAll('#sh-filters .chip.dvf').length);
    if (vf0 > 0){ await p.focus('#sh-filters .chip.dvf'); await p.keyboard.press('Delete'); await p.waitForTimeout(250); }
    const vf1 = await p.evaluate(() => document.querySelectorAll('#sh-filters .chip.dvf').length);
    const r0 = await p.evaluate(() => document.querySelectorAll('#sh-rows .chip[data-id]').length);
    if (r0 > 0){ await p.focus('#sh-rows .chip[data-id]'); await p.keyboard.press('Delete'); await p.waitForTimeout(250); }
    const r1 = await p.evaluate(() => document.querySelectorAll('#sh-rows .chip[data-id]').length);
    return {pass: vf0 > 0 && vf1 === vf0 - 1 && r0 > 0 && r1 === r0 - 1, vf0, vf1, r0, r1};
  });
  await task('P53-redo-keyboard', 1, async p => {
    const s0 = await sh(p);
    const d1 = await dblAdd(p); const s1 = await sh(p);
    const d2 = await dblAdd(p);
    await p.keyboard.press('Control+z'); await p.waitForTimeout(250); const u1 = await sh(p);
    await p.keyboard.press('Control+z'); await p.waitForTimeout(250); const u2 = await sh(p);
    await p.keyboard.press('Control+y'); await p.waitForTimeout(250); const r1 = await sh(p);
    return {pass: !!d1.field && !!d2.field && u1 === s1 && u2 === s0 && r1 === s1, d1: d1.field, d2: d2.field, u1_ok: u1 === s1, u2_ok: u2 === s0, r1_ok: r1 === s1};
  });
  await task('P54-clear-sheet', 1, async p => {
    if (!(await p.$('#clear'))) return {pass: false, control: false};
    await menuCmd(p, '#sh-vals .chip', /average/);
    await menuCmd(p, '#sh-rows .chip', /filter control/);
    const before = await sh(p);
    await p.click('#clear'); await p.waitForTimeout(300);
    const st = await p.evaluate(() => ({
      chips: document.querySelectorAll('#sh-vals .chip, #sh-rows .chip, #sh-filters .chip').length,
      slicers: (state.vslicers || []).length,
      aggs: Object.keys(state.agg || {}).length,
      keyset: (state.keyset || []).length,
    }));
    await p.keyboard.press('Control+z'); await p.waitForTimeout(300);
    const restored = (await sh(p)) === before;
    return {pass: st.chips === 0 && st.slicers === 0 && st.aggs === 0 && st.keyset === 0 && restored, ...st, restored};
  });
  await task('P55-resize-field-pane', 1, async p => {
    if (!(await p.$('.dgrip')) || !(await p.$('.pane.left'))) return {pass: false, control: false};
    const w0 = await p.evaluate(() => document.querySelector('.pane.left').getBoundingClientRect().width);
    await p.focus('.dgrip'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(250);
    const w1 = await p.evaluate(() => document.querySelector('.pane.left').getBoundingClientRect().width);
    await p.reload(); await p.waitForTimeout(1600);
    const w2 = await p.evaluate(() => document.querySelector('.pane.left').getBoundingClientRect().width);
    return {pass: w1 >= w0 + 40 && Math.abs(w2 - w1) <= 2, w0: Math.round(w0), w1: Math.round(w1), w2: Math.round(w2)};
  });
  await task('P56-fold-all-folders', 1, async p => {
    if (!(await p.$('#dbar [data-dfold="0"]'))) return {pass: false, control: false};
    const visN = () => p.evaluate(() => [...document.querySelectorAll('#tree .obj')].filter(e => e.getClientRects().length).length);
    const n0 = await visN();
    await p.click('#dbar [data-dfold="0"]'); await p.waitForTimeout(250); const n1 = await visN();
    await p.click('#dbar [data-dfold="1"]'); await p.waitForTimeout(250); const n2 = await visN();
    return {pass: n0 >= 300 && n1 === 0 && n2 === n0, n0, n1, n2};
  });
  await task('P57-clear-search', 1, async p => {
    if (!(await p.$('#q'))) return {pass: false, control: false};
    const visN = () => p.evaluate(() => [...document.querySelectorAll('#tree .obj')].filter(e => e.getClientRects().length).length);
    const n0 = await visN(), s0 = await sh(p);
    await p.fill('#q', 'Gap closure rate'); await p.waitForTimeout(250); const n1 = await visN();
    await p.focus('#q'); await p.keyboard.press('Escape'); await p.waitForTimeout(250);
    const n2 = await visN(), qv = await p.evaluate(() => ({val: document.getElementById('q').value, sq: state.q})), s1 = await sh(p);
    return {pass: n1 > 0 && n1 < n0 && n2 === n0 && qv.val === '' && qv.sq === '' && s1 === s0, n0, n1, n2, ...qv};
  });
  await task('P58-keyboard-field-add', 1, async p => {
    if (!(await p.$('#q')) || !(await p.$('#tree .obj[data-id]'))) return {pass: false, control: false};
    const s0 = await sh(p);
    await p.focus('#q'); await p.keyboard.press('ArrowDown'); await p.waitForTimeout(150);
    const f1 = await p.evaluate(() => document.activeElement && document.activeElement.getAttribute('data-id'));
    await p.keyboard.press('ArrowDown'); await p.waitForTimeout(150);
    const f2 = await p.evaluate(() => document.activeElement && document.activeElement.getAttribute('data-id'));
    let added = false, tried = 0;
    for (let k = 0; k < 8; k++){
      const info = await p.evaluate(() => { const a = document.activeElement; if (!a || !a.matches('#tree .obj[data-id]')) return null; const id = a.getAttribute('data-id');
        const on = [...document.querySelectorAll('#sh-vals .chip, #sh-rows .chip, #sh-filters .chip')].some(c => c.getAttribute('data-id') === id); return {id, on, locked: /🔒/.test(a.textContent)}; });
      if (info && !info.on && !info.locked){ await p.keyboard.press('Enter'); await p.waitForTimeout(350); tried++; if ((await sh(p)) !== s0){ added = true; break; } }
      await p.keyboard.press('ArrowDown'); await p.waitForTimeout(100);
    }
    return {pass: !!f1 && !!f2 && f1 !== f2 && added, f1, f2, added, tried};
  });
  await task('P59-context-menu-keyboard', 2, async p => {
    const fbox = await p.evaluate(() => { const o = document.querySelector('#tree .obj[data-id]'); if (!o) return null; o.focus(); const r = o.getBoundingClientRect(); return {x: r.left, y: r.bottom}; });
    if (!fbox) return {pass: false, field: false};
    await p.keyboard.press('Shift+F10'); await p.waitForTimeout(250);
    const m = await p.evaluate(() => { const e = document.getElementById('ctxmenu'); if (!e || e.hidden) return {open: false}; const r = e.getBoundingClientRect(); return {open: true, x: Math.round(r.left), y: Math.round(r.top), items: e.querySelectorAll('[role^=menuitem]').length}; });
    let closed = false;
    if (m.open){ await p.keyboard.press('Enter'); await p.waitForTimeout(250); closed = await p.evaluate(() => document.getElementById('ctxmenu').hidden); }
    return {pass: m.open && m.items >= 3 && Math.abs(m.y - fbox.y) < 120 && closed, ...m, closed};
  });
  await task('P60-exclude-mark', 2, async p => {
    const m0 = await p.evaluate(() => document.querySelectorAll('#vizbox svg [data-dv]').length);
    if (!m0) return {pass: false, marks: 0};
    const m = await menuCmd(p, '#vizbox svg [data-dv]', /^exclude\b/i);
    const m1 = await p.evaluate(() => document.querySelectorAll('#vizbox svg [data-dv]').length);
    const pill = await p.evaluate(() => { const c = document.querySelector('#sh-filters .chip.dvf'); return c ? c.textContent.trim() : null; });
    return {pass: !!m.item && m1 < m0 && !!pill && pill.includes('⊘'), ...m, m0, m1, pill};
  });
  await task('P61-top-n-filter', 2, async p => {
    const hasState = await p.evaluate(() => typeof state !== 'undefined' && typeof renderAll === 'function');
    if (!hasState) return {pass: false, studio: false};
    await p.evaluate(() => { state.rows = ['specialty']; state.vals = ['paid']; state.viz = 'bars'; state.vz.topN = 0; renderAll(); }); await p.waitForTimeout(400);
    const m0 = await p.evaluate(() => document.querySelectorAll('#vizbox svg [data-dv]').length);
    const picked = await p.evaluate(() => { const s = document.querySelector('#vizbox select[data-vz="topN"]'); if (!s) return null; s.value = '5'; s.dispatchEvent(new Event('change', {bubbles: true})); return s.value; });
    await p.waitForTimeout(400);
    const m1 = await p.evaluate(() => document.querySelectorAll('#vizbox svg [data-dv]').length);
    const note = await p.evaluate(() => !!(window.__lastViz && window.__lastViz.topNote) || document.querySelector('#vizbox').textContent.includes('Other'));
    return {pass: m0 > 6 && picked === '5' && m1 > 0 && m1 <= 6 && m1 < m0 && note, m0, picked, m1, note};
  });
  await task('P62-filter-value-search', 2, async p => {
    const m = await menuCmd(p, '#sh-rows .chip', /filter: choose values/i);
    const before = await p.evaluate(() => ({box: !!document.querySelector('#ctxmenu input[data-dvsearch]'), opts: document.querySelectorAll('#ctxmenu [role=menuitemcheckbox]').length, first: (document.querySelector('#ctxmenu [role=menuitemcheckbox]') || {}).textContent || ''}));
    if (!before.box || before.opts < 2) return {pass: false, ...m, ...before};
    const q = before.first.trim().slice(0, 4);
    await p.fill('#ctxmenu input[data-dvsearch]', q); await p.waitForTimeout(250);
    const after = await p.evaluate(() => document.querySelectorAll('#ctxmenu [role=menuitemcheckbox]').length);
    await p.click('#ctxmenu [role=menuitemcheckbox]'); await p.waitForTimeout(150);
    await p.evaluate(() => { const b = [...document.querySelectorAll('#ctxmenu [role=menuitem]')].find(x => /keep only the ticked/i.test(x.textContent)); if (b) b.click(); });
    await p.waitForTimeout(250);
    const pills = await p.evaluate(() => document.querySelectorAll('#sh-filters .chip.dvf').length);
    return {pass: !!m.item && before.box && after > 0 && after < before.opts && pills > 0, ...m, opts_before: before.opts, opts_after: after, query: q, pills};
  });
  await task('P63-rename-and-delete-sheet', 2, async p => {
    if (!(await p.$('#dsheets [data-dnewsheet]'))) return {pass: false, control: false};
    await p.click('#dsheets [data-dnewsheet]'); await p.waitForTimeout(250);
    const n1 = await p.evaluate(() => document.querySelectorAll('#dsheets [role=tab]').length);
    const m1 = await menuCmd(p, '#dsheets [role=tab][aria-selected="true"]', /rename/i);
    const inp = await p.$('#ctxmenu .dmin');
    if (inp){ await inp.fill('Exec Summary'); await p.keyboard.press('Enter'); await p.waitForTimeout(250); }
    const renamed = await p.evaluate(() => [...document.querySelectorAll('#dsheets [role=tab]')].some(t => t.textContent.trim() === 'Exec Summary'));
    const m2 = await menuCmd(p, '#dsheets [role=tab][aria-selected="true"]', /delete the sheet/i);
    const n2 = await p.evaluate(() => document.querySelectorAll('#dsheets [role=tab]').length);
    return {pass: !!m1.item && renamed && !!m2.item && n2 === n1 - 1, n1, renamed, n2};
  });
  await task('P64-clear-cross-filter', 1, async p => {
    await toDash(p);
    const mark = await p.$('#tiles .tile [data-dv]'); if (!mark) return {pass: false, mark: false};
    await mark.click({force: true}); await p.waitForTimeout(250);
    const f1 = await p.evaluate(() => !!state.dashFocus);
    await p.keyboard.press('Escape'); await p.waitForTimeout(250);
    const escCleared = await p.evaluate(() => !state.dashFocus);
    if (escCleared){ await (await p.$('#tiles .tile [data-dv]')).click({force: true}); await p.waitForTimeout(250); }
    const btn = await p.$('#dashfocus [data-cfclear]');
    if (btn){ await btn.click(); await p.waitForTimeout(250); }
    const btnCleared = await p.evaluate(() => !state.dashFocus);
    return {pass: f1 && escCleared && !!btn && btnCleared, f1, esc_cleared: escCleared, btn_cleared: btnCleared};
  });
  await b.close();
  fs.mkdirSync(path.dirname(OUT), {recursive: true});
  fs.writeFileSync(OUT, JSON.stringify(results, null, 1) + '\n');
  const ids = Object.keys(results.probes), passed = ids.filter(i => results.probes[i].pass).length;
  console.log(`\n${passed} of ${ids.length} probes pass at every size. Written ${path.relative(process.cwd(), OUT)}`);
})();
