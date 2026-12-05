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
  for (const [w, h] of SIZES) {
    const p = await b.newPage({viewport: {width: w, height: h}});
    await p.goto('file://' + path.resolve(PAGE) + '#build');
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
    await p.close();
  }
  await b.close();
  fs.mkdirSync(path.dirname(OUT), {recursive: true});
  fs.writeFileSync(OUT, JSON.stringify(results, null, 1) + '\n');
  const ids = Object.keys(results.probes), passed = ids.filter(i => results.probes[i].pass).length;
  console.log(`\n${passed} of ${ids.length} probes pass at every size. Written ${path.relative(process.cwd(), OUT)}`);
})();
