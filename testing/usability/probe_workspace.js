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
  dropzone_share: 0.2,     // share of the window height the drop targets may take above the view (Tableau: ~3 thin shelves)
  field_pane_share: 0.7,   // share of the window height the field list gets (both tools: nearly full height)
  layer_fields: 300,       // a realistic workspace: hundreds of objects ...
  layer_count: 2,          // ... from more than one semantic layer
};

const results = {page: path.relative(ROOT, PAGE), when: new Date().toISOString(), thresholds: T, sizes: {}, probes: {}};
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
      const r = id => { const e = document.getElementById(id); if (!e || !e.offsetParent) return null; const b = e.getBoundingClientRect(); return {x: b.x, y: b.y, w: b.width, h: b.height}; };
      const shelves = ['sh-vals', 'sh-rows', 'sh-filters', 'sh-viz', 'sh-with', 'snapplate', 'snapas', 'snapwith'].map(r).filter(Boolean);
      const canvas = r('vizbox'), tree = r('tree');
      const vh = innerHeight;
      const vis = canvas ? Math.max(0, Math.min(canvas.y + canvas.h, vh) - Math.max(canvas.y, 0)) * 1 / canvas.h : 0;
      const zTop = Math.min(...shelves.map(s => s.y)), zBot = Math.max(...shelves.map(s => s.y + s.h));
      const rows = [...document.querySelectorAll('#tree [draggable=true]')];
      // The picker header reads "Project pieces: N of M" over the whole layer, and "whole layer" when there is one.
      const head = (document.getElementById('pickhead') || {}).textContent || '';
      const m = head.match(/(\d+)\s+of\s+(\d+)/);
      const layerWords = head.match(/(\d+)\s+(?:semantic\s+)?layers/i);
      return {vh, canvas, tree, vis, zTop, zBot, zoneH: zBot - zTop, rowH: rows[0] ? rows[0].getBoundingClientRect().height : 0,
              treeRowsVisible: tree && rows[0] ? Math.floor(tree.h / rows[0].getBoundingClientRect().height) : 0,
              fields: m ? +m[2] : rows.length, layers: layerWords ? +layerWords[1] : (head ? 1 : 0)};
    });
    results.sizes[size] = geo;

    verdict('P1-canvas-at-rest', geo.vis >= T.canvas_visible,
      {size, canvas_visible: +geo.vis.toFixed(2), canvas_top: Math.round(geo.canvas ? geo.canvas.y : -1), window_h: h});
    verdict('P2-dropzones-above-canvas', geo.canvas && geo.zBot <= geo.canvas.y + 1 && geo.zoneH / h <= T.dropzone_share,
      {size, dropzone_height: Math.round(geo.zoneH), share: +(geo.zoneH / h).toFixed(2), above_canvas: !!geo.canvas && geo.zBot <= geo.canvas.y + 1});
    verdict('P3-field-pane-height', geo.tree && geo.tree.h / h >= T.field_pane_share,
      {size, field_list_height: Math.round(geo.tree ? geo.tree.h : 0), share: +((geo.tree ? geo.tree.h : 0) / h).toFixed(2), rows_visible: geo.treeRowsVisible});

    // P4: the field pane can be collapsed or popped out, and the canvas gains the room.
    const pane = await p.evaluate(() => {
      const re = /(hide|collapse|show|toggle|pop|dock|undock|minimi[sz]e).*(field|data|pane|panel|dictionary|sidebar)|(field|data|pane|panel|dictionary|sidebar).*(hide|collapse|toggle|pop|dock|minimi[sz]e)/i;
      const btn = [...document.querySelectorAll('button,[role=button]')].find(x => x.offsetParent && re.test([x.title, x.getAttribute('aria-label'), x.textContent].join(' ')) && !/picture|wiring|source/i.test(x.textContent));
      return btn ? (btn.id || btn.textContent.trim().slice(0, 30)) : null;
    });
    let gained = 0;
    if (pane) {
      const before = geo.canvas ? geo.canvas.w : 0;
      await p.evaluate(label => { const b = [...document.querySelectorAll('button,[role=button]')].find(x => (x.id || x.textContent.trim().slice(0, 30)) === label); b.click(); }, pane);
      await p.waitForTimeout(400);
      gained = await p.evaluate(b0 => { const e = document.getElementById('vizbox'); return e ? e.getBoundingClientRect().width - b0 : 0; }, before);
      await p.evaluate(label => { const b = [...document.querySelectorAll('button,[role=button]')].find(x => (x.id || x.textContent.trim().slice(0, 30)) === label); if (b) b.click(); }, pane);
    }
    verdict('P4-field-pane-collapses', !!pane && gained > 100, {size, control: pane, canvas_width_gained: Math.round(gained)});

    // P5: right-click opens a real menu on a field, on a piece on a shelf, and on the chart.
    for (const [what, sel] of [['field', '#tree [draggable=true]'], ['shelf piece', '#sh-rows [draggable=true], #sh-vals [draggable=true]'], ['chart', '#vizbox svg, #vizbox canvas']]) {
      const el = await p.$(sel);
      if (!el) { verdict('P5-context-menus', false, {size, on: what, found: false}); continue; }
      // A real context menu appears at the pointer, wasn't there before, and has at least three commands.
      // (Studio already shows a menu-shaped block elsewhere on the page; position keeps it from counting.)
      const box = await el.boundingBox();
      const at = {x: box.x + Math.min(20, box.width / 2), y: box.y + Math.min(10, box.height / 2)};
      const menus = () => p.evaluate(() => [...document.querySelectorAll('[role=menu]')]
        .filter(e => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden')
        .map(e => { const r = e.getBoundingClientRect(); return {x: r.x, y: r.y, w: r.width, h: r.height,
          items: e.querySelectorAll('[role=menuitem],[role=menuitemcheckbox],[role=menuitemradio]').length}; }));
      const before = await menus();
      await p.mouse.click(at.x, at.y, {button: 'right'});
      await p.waitForTimeout(250);
      const after = await menus();
      const same = (m, n) => Math.abs(m.x - n.x) < 2 && Math.abs(m.y - n.y) < 2;
      const fresh = after.filter(m => !before.some(n => same(m, n)));
      const near = fresh.filter(m => at.x >= m.x - 60 && at.x <= m.x + m.w + 60 && at.y >= m.y - 60 && at.y <= m.y + m.h + 60);
      const best = near.sort((m, n) => n.items - m.items)[0];
      verdict('P5-context-menus', !!best && best.items >= 3, {size, on: what, menu_at_pointer: !!best, items: best ? best.items : 0});
      await p.keyboard.press('Escape');
    }

    // P6: the round trip a Tableau author does all day: scroll the field list to its last field, drag it to Rows,
    // and look at the result. Count every scroll of anything other than the field list that the task forces.
    const trip = await p.evaluate(() => {
      const t = document.getElementById('tree'); t.scrollTop = t.scrollHeight;
      const rows = [...t.querySelectorAll('[draggable=true]')]; const last = rows[rows.length - 1];
      const shelf = document.getElementById('sh-rows');
      const inView = e => { const b = e.getBoundingClientRect(); return b.top >= 0 && b.bottom <= innerHeight; };
      const name = e => e.textContent.split('\n').map(x => x.trim()).filter(x => x.length > 1)[0] || null;
      return {lastField: last ? name(last) : null, lastInView: last ? inView(last) : false, shelfInView: shelf ? inView(shelf) : false};
    });
    const lastLoc = p.locator('#tree [draggable=true]').last();
    await lastLoc.dragTo(p.locator('#sh-rows'), {force: true, timeout: 3000}).catch(() => {});
    await p.waitForTimeout(500);
    const after = await p.evaluate(() => { const c = document.getElementById('vizbox'); if (!c) return {canvasInView: false}; const b = c.getBoundingClientRect(); return {canvasTopInView: b.top >= 0 && b.top < innerHeight, canvasFullyInView: b.top >= 0 && b.bottom <= innerHeight}; });
    const forced = (trip.lastInView ? 0 : 1) + (trip.shelfInView ? 0 : 1) + (after.canvasFullyInView ? 0 : 1);
    verdict('P6-drag-and-see-round-trip', forced === 0, {size, ...trip, ...after, forced_scrolls: forced});

    // P7: the layer under test is realistic. A floor checked on 38 fields says nothing about 300.
    verdict('P7-realistic-scale', geo.fields >= T.layer_fields && geo.layers >= T.layer_count,
      {size, fields_in_layer: geo.fields, semantic_layers: geo.layers, need: `${T.layer_fields}+ fields from ${T.layer_count}+ layers`});

    // P8: find any field by typing, from the keyboard, without the mouse (both tools have a field search box).
    const search = await p.evaluate(() => {
      const box = [...document.querySelectorAll('input[type=search],input')].find(i => i.offsetParent && /search fields/i.test(i.placeholder || ''));
      return box ? {found: true, placeholder: box.placeholder} : {found: false};
    });
    verdict('P8-field-search', search.found, {size, ...search});
    await p.close();
  }
  await b.close();
  fs.mkdirSync(path.dirname(OUT), {recursive: true});
  fs.writeFileSync(OUT, JSON.stringify(results, null, 1) + '\n');
  const ids = Object.keys(results.probes), passed = ids.filter(i => results.probes[i].pass).length;
  console.log(`\n${passed} of ${ids.length} probes pass at every size. Written ${path.relative(process.cwd(), OUT)}`);
})();
