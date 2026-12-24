// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// C27 (Will's pick: mid-task continuity): pick a field, set a filter, switch forms halfway, undo once,
// then compare field selection, filter, query result, and history before and after.
// Rows first: scenarios live in continuity/cases.csv and viewports in continuity/viewports.csv.
// Extends PR #279 (Codex on BEAST) with row-driven scenarios, real UI switchers (#fmopen, #feelopen),
// symmetric non-default room transitions, all filter kinds (Keep only, Exclude, predefined, keyset),
// a U9 cross-interface edit chain, and structured live-gap probes (--strict-probes to gate on probes).
//
// Run with Node and Playwright:
//   node semantic-layer/ux/forms/test_continuity.js [path/to/studio.html] [report.json]
//   node semantic-layer/ux/forms/test_continuity.js --case C27-FORM-01 --report out.json
// Env: CHROME (Chromium executable), CONT_CASE (comma-separated case IDs or groups), CONT_FAILFAST=1.
'use strict';
const {chromium} = require('playwright');
const path = require('path'), fs = require('fs'), {pathToFileURL} = require('url');

// ------------------------------------------------------------ minimal RFC-4180 CSV reader (rows first)
function readCSV(file) {
  const text = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
  const rows = [];
  let row = [], cell = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) {
      if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; }
      else if (c === '"') q = false;
      else cell += c;
    } else if (c === '"') { q = true; }
    else if (c === ',') { row.push(cell); cell = ''; }
    else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++;
      row.push(cell); cell = '';
      if (row.some(x => x !== '')) rows.push(row);
      row = [];
    } else cell += c;
  }
  if (cell !== '' || row.length) { row.push(cell); if (row.some(x => x !== '')) rows.push(row); }
  const head = rows.shift() || [];
  return rows.map(r => Object.fromEntries(head.map((k, idx) => [k.trim(), (r[idx] || '').trim()])));
}

// ------------------------------------------------------------ CLI parsing (keeps PR #279 positional report arg)
const args = process.argv.slice(2);
let pagePath = path.resolve(__dirname, '..', 'studio.html');
let reportPath = null;
let caseFilter = process.env.CONT_CASE ? process.env.CONT_CASE.split(',').map(s => s.trim()).filter(Boolean) : [];
let strictProbes = false;
let failFast = process.env.CONT_FAILFAST === '1';
let quiet = process.env.CONT_QUIET === '1';

for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--page' && args[i + 1]) { pagePath = path.resolve(args[++i]); }
  else if (a === '--report' && args[i + 1]) { reportPath = args[++i]; }
  else if (a === '--case' && args[i + 1]) { caseFilter.push(...args[++i].split(',').map(s => s.trim()).filter(Boolean)); }
  else if (a === '--strict-probes') { strictProbes = true; }
  else if (a === '--fail-fast') { failFast = true; }
  else if (a === '--quiet') { quiet = true; }
  else if (a.endsWith('.html')) { pagePath = path.resolve(a); }
  else if (a.endsWith('.json')) { reportPath = a; }
  else if (!reportPath) { reportPath = a; }
}

const ROWS_DIR = path.join(__dirname, 'continuity');
const VIEWPORTS = readCSV(path.join(ROWS_DIR, 'viewports.csv')).map(v => ({
  id: v.id, width: parseInt(v.width, 10), height: parseInt(v.height, 10), role: v.role
}));
const VP_MAP = Object.fromEntries(VIEWPORTS.map(v => [v.id, v]));
const CASES = readCSV(path.join(ROWS_DIR, 'cases.csv'));
const baseUrl = pathToFileURL(pagePath).href;

const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
// Undo moves the history cursor back while preserving the edit on the redo stack.
const forUndoCompare = ({length, stack, ...rest}) => rest;

const snapshot = p => p.evaluate(() => ({
  sel: state.sel,
  treeSel: document.querySelector('#tree .obj.sel')?.dataset.id || null,
  rows: state.rows.slice(),
  vals: state.vals.slice(),
  filters: state.filters.slice(),
  vfil: JSON.parse(JSON.stringify(state.vfil || [])),
  keyset: JSON.parse(JSON.stringify(state.keyset || [])),
  pills: [...document.querySelectorAll('#sh-filters .dvf')].map(n => n.title),
  filterChips: [...document.querySelectorAll('#sh-filters .chip:not(.dvf)')].map(n => n.dataset.id),
  queryRows: (typeof runQuery === 'function' ? runQuery().rows.length : -1),
  position: HIST.i,
  length: HIST.stack.length,
  stack: HIST.stack.slice()
}));

async function openStudio(browser, vp, startStyle) {
  const p = await browser.newPage({viewport: {width: vp.width, height: vp.height}});
  const errors = [];
  p.on('pageerror', e => errors.push(e.message));
  p.setDefaultTimeout(10000);
  const query = `?adaptlevel=off${startStyle && startStyle !== 'studio' ? '&style=' + encodeURIComponent(startStyle) : ''}#build`;
  await p.goto(baseUrl + query);
  await p.waitForFunction(() => window.PICKER && window.FEEL && FEEL.styles && window.FORMS && window.DOCK);
  await p.evaluate(() => {
    document.getElementById('welcome')?.remove();
    switchTab('build');
    PICKER.all();
  });
  await p.waitForTimeout(250);
  return {p, errors};
}

async function pickField(p, fieldId) {
  await p.evaluate(id => {
    const el = document.querySelector(`#tree .obj[data-id="${id}"]`);
    if (el) el.scrollIntoView({block: 'center'});
  }, fieldId);
  await p.locator(`#tree .obj[data-id="${fieldId}"] .nm`).first().click();
  await p.waitForTimeout(150);
}

async function clickFirstChartMarkMenu(p, itemRegex) {
  const mark = await p.evaluate(() => {
    for (const m of document.querySelectorAll('#vizbox svg rect,#vizbox svg path,#vizbox svg circle')) {
      const r = m.getBoundingClientRect();
      if (r.width < 6 || r.height < 6) continue;
      m.scrollIntoView({block: 'center'});
      const a = m.getBoundingClientRect();
      if (a.width < 6 || a.height < 6) continue;
      return [a.x + Math.min(12, a.width / 2), a.y + Math.min(8, a.height / 2)];
    }
  });
  if (!mark) throw Error('No chart mark to filter');
  await p.mouse.click(...mark, {button: 'right'});
  await p.waitForSelector('#ctxmenu:not([hidden])');
  const menuForm = await p.evaluate(() => document.getElementById('ctxmenu')?.dataset.fmForm || 'list');
  await p.locator('[role=menu] [role^=menuitem]:visible').filter({hasText: itemRegex}).first().click();
  await p.waitForFunction(() => document.querySelector('#sh-filters .dvf'));
  await p.waitForTimeout(150);
  return menuForm;
}

async function applyFilter(p, kind, arg) {
  if (kind === 'keep_only') {
    const menuForm = await clickFirstChartMarkMenu(p, /keep only/i);
    return {menuForm};
  }
  if (kind === 'exclude') {
    const menuForm = await clickFirstChartMarkMenu(p, /exclude/i);
    return {menuForm};
  }
  if (kind === 'predefined') {
    await p.evaluate(id => {
      const el = document.querySelector(`#tree .obj[data-id="${id}"]`);
      if (el) el.scrollIntoView({block: 'center'});
    }, arg);
    await p.locator(`#tree .obj[data-id="${arg}"] .nm`).first().dblclick();
    await p.waitForFunction(id => state.filters.includes(id), arg);
    await p.waitForTimeout(150);
    return {};
  }
  if (kind === 'keyset') {
    const [id, val] = arg.split('=');
    await p.evaluate(([fid, v]) => {
      state.keyset = [{id: fid, op: '=', vals: [v]}];
      renderAll();
    }, [id, val]);
    await p.waitForTimeout(150);
    return {};
  }
  throw Error(`Unknown filter_kind: ${kind}`);
}

async function switchInterface(p, via, target) {
  if (via === 'api_style') {
    await p.evaluate(id => FEEL.setStyle(id), target);
    await p.waitForTimeout(350);
    return p.evaluate(id => ({applied: FEEL.style() === id, liveStyle: FEEL.style()}), target);
  }
  if (via === 'feel_ui' || via === 'feel_ui_direct') {
    await p.locator('#feelopen').click();
    await p.waitForSelector(`#feelmenu:not([hidden]) input[name="feelstyle"][value="${target}"]`);
    await p.locator(`#feelmenu input[name="feelstyle"][value="${target}"]`).click();
    await p.waitForTimeout(300);
    if (via === 'feel_ui') {
      await p.keyboard.press('Escape');
      await p.waitForTimeout(200);
    }
    return p.evaluate(id => ({
      applied: FEEL.style() === id,
      liveStyle: FEEL.style(),
      activeTag: document.activeElement?.tagName || null,
      activeType: document.activeElement?.type || null,
      feelMenuHidden: !!document.getElementById('feelmenu')?.hidden
    }), target);
  }
  if (via === 'form_ui' || via === 'form_ui_open' || via === 'api_form') {
    const pairs = target.split(';').map(s => s.trim()).filter(Boolean).map(s => s.split(':'));
    if (via === 'form_ui' || via === 'form_ui_open') {
      await p.locator('#fmopen').click();
      await p.waitForSelector('#fmpanel:not([hidden])');
      for (const [fam, form] of pairs) {
        const btn = p.locator(`#fmpanel [data-fmset="${fam}:${form}"]`);
        await btn.scrollIntoViewIfNeeded();
        await btn.click();
        await p.waitForTimeout(150);
      }
      if (via === 'form_ui') {
        await p.locator('#fmpanel [data-fmclose]').click();
        await p.waitForTimeout(150);
      }
      await p.waitForTimeout(200);
    } else {
      await p.evaluate(ps => { for (const [fam, form] of ps) FORMS.set(fam, form); }, pairs);
      await p.waitForTimeout(300);
    }
    return p.evaluate(ps => ({
      applied: ps.every(([fam, form]) => FORMS.get(fam) === form),
      liveForms: Object.fromEntries(ps.map(([fam]) => [fam, FORMS.get(fam)]))
    }), pairs);
  }
  throw Error(`Unknown switch_via: ${via}`);
}

async function performUndo(p, via) {
  if (via === 'ctrl_z') {
    await p.keyboard.press('Control+z');
  } else if (via === 'button') {
    await p.locator('#undo').click();
  } else if (via === 'drawer') {
    const isOpen = await p.evaluate(() => document.querySelector('#rg-drawer')?.dataset.open !== '0');
    if (!isOpen) {
      await p.locator('#rg-drawer [data-rgtab="story"]').click();
      await p.waitForTimeout(150);
    }
    const prevIdx = await p.evaluate(() => HIST.i - 1);
    await p.locator(`#rg-drawer [data-rgback="${prevIdx}"]`).click();
  } else {
    throw Error(`Unknown undo_via: ${via}`);
  }
  await p.waitForTimeout(250);
}

async function inspectHistoryDrawer(p, filterKind) {
  const hasDrawer = await p.evaluate(() => {
    const d = document.getElementById('rg-drawer');
    return !!d && !d.hidden;
  });
  if (!hasDrawer) return {present: false, distinctSteps: false, outlineShowsFilter: false};
  const alreadyOpen = await p.evaluate(() => document.querySelector('#rg-drawer')?.dataset.open !== '0');
  if (!alreadyOpen) {
    await p.locator('#rg-drawer [data-rgtab="story"]').click();
    await p.waitForTimeout(150);
  }
  const info = await p.evaluate(kind => {
    const steps = [...document.querySelectorAll('#rg-drawer [data-rgback]')].map(b => ({
      idx: +b.dataset.rgback,
      text: b.textContent.replace(/^\d+/, '').replace(/you are here$/, '').trim()
    }));
    const cur = steps.find(s => s.idx === HIST.i);
    const prev = steps.find(s => s.idx === HIST.i - 1);
    const outlineItems = [...document.querySelectorAll('#rg-outline [data-part="filters"] .rg-oi, #rg-outline [data-part="filters"] .rg-vf')].map(n => n.textContent.trim());
    const expectedCount = (state.filters || []).length + (kind === 'keep_only' || kind === 'exclude' ? (state.vfil || []).length : 0);
    return {
      present: true,
      curText: cur ? cur.text : null,
      prevText: prev ? prev.text : null,
      distinctSteps: !!(cur && prev && cur.text !== prev.text),
      outlineItems,
      outlineShowsFilter: outlineItems.length >= expectedCount && expectedCount > 0
    };
  }, filterKind);
  return info;
}

async function runSingleCase(browser, row, vp, resolvedTarget) {
  const {p, errors} = await openStudio(browser, vp, row.start_style);
  try {
    await pickField(p, row.pick_field);
    const before = await snapshot(p);
    await applyFilter(p, row.filter_kind, row.filter_arg);
    const edit = await snapshot(p);
    const sw = await switchInterface(p, row.switch_via, resolvedTarget);
    const switched = await snapshot(p);
    let drawerInfo = null;
    if (row.check_history_drawer === '1') {
      drawerInfo = await inspectHistoryDrawer(p, row.filter_kind);
    }
    await performUndo(p, row.undo_via);
    const undone = await snapshot(p);
    await p.keyboard.press('Control+Shift+z');
    await p.waitForTimeout(250);
    const redone = await snapshot(p);

    const filterChanged =
      row.filter_kind === 'keep_only' ? (edit.pills.length > before.pills.length && edit.vfil.length > before.vfil.length && edit.vfil.some(v => v.keep === true)) :
      row.filter_kind === 'exclude' ? (edit.pills.length > before.pills.length && edit.vfil.length > before.vfil.length && edit.vfil.some(v => v.keep === false)) :
      row.filter_kind === 'predefined' ? (edit.filters.includes(row.filter_arg) && !before.filters.includes(row.filter_arg) && edit.filterChips.includes(row.filter_arg)) :
      row.filter_kind === 'keyset' ? (edit.keyset.length > before.keyset.length) : false;

    const checks = {
      selected: before.sel === row.pick_field && before.treeSel === row.pick_field && edit.sel === row.pick_field && edit.treeSel === row.pick_field,
      filter: filterChanged && edit.position === before.position + 1,
      applied: !!sw.applied,
      kept: same(switched, edit),
      undo: same(forUndoCompare(undone), forUndoCompare(before)) && undone.length === edit.length,
      redo: same(redone, edit),
      noErrors: !errors.length
    };
    if (row.check_history_drawer === '1') {
      checks.historyVisible = !!(drawerInfo && drawerInfo.present && drawerInfo.distinctSteps && drawerInfo.outlineShowsFilter);
    }
    return {
      id: row.id, group: row.group, mode: row.mode,
      width: vp.width, height: vp.height, viewport: vp.id,
      start_style: row.start_style, target: resolvedTarget,
      filter_kind: row.filter_kind, switch_via: row.switch_via, undo_via: row.undo_via,
      checks, switchInfo: sw, drawerInfo, errors, before, edit, switched, undone, redone
    };
  } catch (e) {
    return {
      id: row.id, group: row.group, mode: row.mode,
      width: vp.width, height: vp.height, viewport: vp.id,
      start_style: row.start_style, target: resolvedTarget,
      error: e.message, errors
    };
  } finally {
    await p.close();
  }
}

// U9 unconventional cross-interface edit chain: edit 1 in studio -> switch to storyteller -> edit 2 via arc fan menu ->
// switch to cockpit -> undo 1 -> switch to bonkers -> undo 2 -> redo x2.
async function runEditChain(browser, row, vp) {
  const {p, errors} = await openStudio(browser, vp, row.start_style);
  const [room1, room2, room3] = row.switch_target.split('>');
  try {
    await pickField(p, row.pick_field);
    const before0 = await snapshot(p);
    await applyFilter(p, 'predefined', row.filter_arg);
    const edit1 = await snapshot(p);

    const sw1 = await switchInterface(p, 'api_style', room1);
    const afterSw1 = await snapshot(p);

    // Edit 2 inside storyteller using its arc fan-of-cards menu
    const {menuForm} = await applyFilter(p, 'keep_only', '');
    const edit2 = await snapshot(p);

    const sw2 = await switchInterface(p, 'api_style', room2);
    const afterSw2 = await snapshot(p);

    await performUndo(p, 'ctrl_z');
    const undone1 = await snapshot(p);

    const sw3 = await switchInterface(p, 'api_style', room3);
    const afterSw3 = await snapshot(p);

    await performUndo(p, 'ctrl_z');
    const undone2 = await snapshot(p);

    await p.keyboard.press('Control+Shift+z');
    await p.waitForTimeout(220);
    await p.keyboard.press('Control+Shift+z');
    await p.waitForTimeout(250);
    const redone2 = await snapshot(p);

    const checks = {
      selected: before0.sel === row.pick_field && edit1.sel === row.pick_field && edit2.sel === row.pick_field && undone2.sel === row.pick_field && redone2.sel === row.pick_field,
      edit1Predef: edit1.filters.includes(row.filter_arg) && edit1.position === before0.position + 1,
      sw1Kept: sw1.applied && same(afterSw1, edit1),
      edit2ArcMenu: menuForm === 'arc' && edit2.vfil.length > edit1.vfil.length && edit2.filters.includes(row.filter_arg) && edit2.position === edit1.position + 1,
      sw2Kept: sw2.applied && same(afterSw2, edit2),
      undo1InCockpit: same(forUndoCompare(undone1), forUndoCompare(edit1)) && undone1.length === edit2.length,
      sw3Kept: sw3.applied && same(afterSw3, undone1),
      undo2InBonkers: same(forUndoCompare(undone2), forUndoCompare(before0)) && undone2.length === edit2.length,
      redo2InBonkers: same(redone2, edit2),
      noErrors: !errors.length
    };
    return {
      id: row.id, group: row.group, mode: row.mode,
      width: vp.width, height: vp.height, viewport: vp.id,
      start_style: row.start_style, target: row.switch_target,
      menuForm, checks, errors
    };
  } catch (e) {
    return {
      id: row.id, group: row.group, mode: row.mode,
      width: vp.width, height: vp.height, viewport: vp.id,
      start_style: row.start_style, target: row.switch_target,
      error: e.message, errors
    };
  } finally {
    await p.close();
  }
}

(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME} : {});
  try {
    const p = await b.newPage();
    await p.goto(baseUrl + '?adaptlevel=off#build');
    await p.waitForFunction(() => window.FEEL_ROWS && Array.isArray(FEEL_ROWS.work_styles));
    const styles = await p.evaluate(() => FEEL_ROWS.work_styles.map(r => r.style));
    await p.close();
    if (styles.length < 2 || new Set(styles).size !== styles.length) throw Error('Missing or duplicate styles');

    const selectedCases = CASES.filter(c =>
      !caseFilter.length || caseFilter.includes(c.id) || caseFilter.includes(c.group) || caseFilter.includes(c.mode)
    );
    if (!selectedCases.length) throw Error(`No cases matched filter: ${caseFilter.join(',')}`);

    // Expand each CSV case row into concrete (row, viewport, target) jobs
    const jobs = [];
    for (const row of selectedCases) {
      const vps = row.viewports === 'all' ? VIEWPORTS : row.viewports.split(';').map(id => VP_MAP[id]).filter(Boolean);
      const targets = row.switch_target === '*all_styles*' ? styles : [row.switch_target];
      for (const vp of vps) for (const target of targets) jobs.push({row, vp, target});
    }

    const results = [];
    const workers = Math.min(3, jobs.length);
    let cursor = 0, stopped = false;

    await Promise.all(Array.from({length: workers}, async () => {
      while (!stopped) {
        const idx = cursor++;
        if (idx >= jobs.length) break;
        const {row, vp, target} = jobs[idx];
        const res = row.filter_kind === 'dual_chain'
          ? await runEditChain(b, row, vp)
          : await runSingleCase(b, row, vp, target);
        results[idx] = res;
        const ok = !res.error && Object.values(res.checks).every(Boolean);
        const isGate = res.mode !== 'probe' || strictProbes;
        if (!ok && isGate) {
          console.log('FAIL', res.id, `${res.width}x${res.height}`, res.target, res.error || res.checks, res.errors);
          if (failFast) stopped = true;
        } else if (!ok && !quiet) {
          console.log('PROBE_GAP', res.id, `${res.width}x${res.height}`, res.target, res.error || res.checks);
        } else if (!quiet) {
          console.log('ok  ', res.id, `${res.width}x${res.height}`, res.target);
        }
      }
    }));

    const ran = results.filter(Boolean);
    const gates = ran.filter(r => r.mode !== 'probe' || strictProbes);
    const probes = ran.filter(r => r.mode === 'probe' && !strictProbes);
    const badGates = gates.filter(r => r.error || !Object.values(r.checks).every(Boolean));
    const probeGaps = probes.filter(r => r.error || !Object.values(r.checks).every(Boolean));

    if (reportPath) {
      const summary = {
        page: pagePath,
        total: ran.length,
        gate_passed: gates.length - badGates.length,
        gate_total: gates.length,
        probe_gaps: probeGaps.length,
        probe_total: probes.length,
        strict_probes: strictProbes,
        results: ran
      };
      fs.writeFileSync(reportPath, JSON.stringify(summary, null, 2), {flag: 'wx'});
    }

    console.log(`${gates.length - badGates.length} of ${gates.length} continuity gate trials passed`
      + (probes.length ? ` (${probeGaps.length} of ${probes.length} live-gap probes reproduced)` : ''));
    process.exitCode = badGates.length ? 1 : 0;
  } finally {
    await b.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
