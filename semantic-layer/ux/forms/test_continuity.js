// SPDX-License-Identifier: Apache-2.0
// C27: change rooms in the middle of a real correction. Run with Node and Playwright.
// CHROME optionally points to a local Chromium executable. Pass one report path for a JSON receipt.
'use strict';
const {chromium} = require('playwright');
const path = require('path'), fs = require('fs'), {pathToFileURL} = require('url');
const url = pathToFileURL(path.resolve(__dirname, '..', 'studio.html')).href + '?adaptlevel=off#build';
const sizes = [[1280, 800], [1440, 900], [1920, 1080]];
const snapshot = p => p.evaluate(() => ({
  sel: state.sel, rows: state.rows, vals: state.vals, filters: state.filters, vfil: state.vfil || [],
  pills: [...document.querySelectorAll('#sh-filters .dvf')].map(n => n.title),
  position: HIST.i, length: HIST.stack.length
}));
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
// Undo moves the history cursor but retains the edit on the redo stack.
const withoutLength = ({length, ...rest}) => rest;

async function trial(browser, width, height, style) {
  const p = await browser.newPage({viewport: {width, height}});
  const errors = [];
  p.on('pageerror', e => errors.push(e.message));
  p.setDefaultTimeout(8000);
  try {
    await p.goto(url);
    await p.waitForFunction(() => window.PICKER && window.FEEL && FEEL.styles && window.DOCK);
    await p.evaluate(() => {
      document.getElementById('welcome')?.remove();
      switchTab('build');
      PICKER.all();
    });
    await p.locator('#tree .obj[data-id="age_band"] .nm').first().click();
    const before = await snapshot(p);
    // Use the first substantial mark, as in the usability floor's Keep only command.
    const mark = await p.evaluate(() => {
      for (const m of document.querySelectorAll('#vizbox svg rect,#vizbox svg path,#vizbox svg circle')) {
        const r = m.getBoundingClientRect();
        if (r.width < 6 || r.height < 6) continue;
        m.scrollIntoView({block: 'center'});
        const a = m.getBoundingClientRect();
        return [a.x + Math.min(12, a.width / 2), a.y + Math.min(8, a.height / 2)];
      }
    });
    if (!mark) throw Error('No chart mark to filter');
    await p.mouse.click(...mark, {button: 'right'});
    await p.locator('[role=menu] [role^=menuitem]:visible').filter({hasText: /keep only/i}).first().click();
    await p.waitForFunction(() => document.querySelector('#sh-filters .dvf'));
    const edit = await snapshot(p);
    await p.evaluate(id => FEEL.setStyle(id), style);
    await p.waitForTimeout(350); // Include the layout and focus transitions.
    const switched = await snapshot(p);
    const live = await p.evaluate(() => FEEL.style());
    await p.keyboard.press('Control+z');
    await p.waitForTimeout(250);
    const undone = await snapshot(p);
    await p.keyboard.press('Control+Shift+z');
    await p.waitForTimeout(250);
    const redone = await snapshot(p);
    const checks = {
      selected: before.sel === 'age_band' && edit.sel === before.sel,
      filter: edit.pills.length > before.pills.length && edit.vfil.length > before.vfil.length &&
        edit.position === before.position + 1,
      applied: live === style,
      kept: same(switched, edit),
      undo: same(withoutLength(undone), withoutLength(before)) && undone.length === edit.length,
      redo: same(redone, edit),
      noErrors: !errors.length
    };
    return {width, height, style, checks, errors, before, edit, switched, undone, redone};
  } catch (e) {
    return {width, height, style, error: e.message, errors};
  } finally {
    await p.close();
  }
}

(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME} : {});
  try {
    const p = await b.newPage();
    await p.goto(url);
    const styles = await p.evaluate(() => FEEL_ROWS.work_styles.map(row => row.style));
    await p.close();
    if (styles.length < 2 || new Set(styles).size !== styles.length) throw Error('Missing or duplicate styles');
    const rows = (await Promise.all(sizes.map(async ([w, h]) => {
      const results = [];
      for (const style of styles) results.push(await trial(b, w, h, style));
      return results;
    }))).flat();
    if (process.argv[2]) fs.writeFileSync(process.argv[2], JSON.stringify(rows, null, 2), {flag: 'wx'});
    const bad = rows.filter(r => r.error || !Object.values(r.checks).every(Boolean));
    for (const r of bad) console.log('FAIL', r.width, r.style, r.error || r.checks, r.errors);
    console.log(rows.length - bad.length, 'of', rows.length, 'continuity trials passed');
    process.exitCode = bad.length ? 1 : 0;
  } finally {
    await b.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
