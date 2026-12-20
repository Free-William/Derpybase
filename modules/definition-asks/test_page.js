// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Real-browser verification of modules/definition-asks/index.html (B20: The definition asks).
// Run: node modules/definition-asks/test_page.js
'use strict';
const path = require('path');
const fs = require('fs');
const {spawnSync} = require('child_process');

let chromium;
try {
  ({chromium} = require('playwright'));
} catch (e) {
  try {
    ({chromium} = require('/opt/node22/lib/node_modules/playwright'));
  } catch (e2) {
    console.log('SKIP: Playwright is not installed');
    process.exit(0);
  }
}

const HERE = __dirname;
const PAGE = path.join(HERE, 'index.html');
const BUILD = path.join(HERE, 'asks.py');

let pass = 0;
let fail = 0;
function ok(cond, name, detail){
  if (cond){ pass++; }
  else {
    fail++;
    console.log('FAIL: ' + name + (detail !== undefined ? ' -> ' + JSON.stringify(detail).slice(0, 400) : ''));
  }
}

function findChrome(){
  for (const p of [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  ]){
    if (p && fs.existsSync(p)) return p;
  }
  return undefined;
}

(async () => {
  const py = process.platform === 'win32' ? 'python' : 'python3';
  const b = spawnSync(py, [BUILD, 'build'], {encoding: 'utf-8'});
  ok(b.status === 0 && fs.existsSync(PAGE), 'asks.py build succeeds and writes index.html', b.stdout + b.stderr);

  const exe = findChrome();
  const browser = await chromium.launch(exe ? {executablePath: exe, headless: true} : {headless: true});
  try {
    const context = await browser.newContext({viewport: {width: 1280, height: 860}});
    const page = await context.newPage();
    const errs = [];
    page.on('pageerror', e => errs.push(String(e)));
    page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });

    await page.goto('file:///' + PAGE.replace(/\\/g, '/'), {waitUntil: 'load'});

    // 1. Strict neutrality on load: no preferred rule, no pre-pressed verdict buttons, swap alert visible
    const init = await page.evaluate(() => ({
      pressedVerdicts: document.querySelectorAll('.vbtn[aria-pressed="true"]').length,
      neutralBadge: document.getElementById('neutral-badge').textContent,
      compatBadge: document.getElementById('compat-badge').textContent,
      swapAlert: document.getElementById('swap-alert').textContent,
      preferred: window.DEF_ASKS.currentAnalysis().preferred_rule,
      soundText: document.getElementById('btn-sound').textContent,
      soundOn: window.FEEL.sound,
    }));
    ok(init.pressedVerdicts === 0, 'initial bench has zero pre-selected answers', init);
    ok(init.preferred === null, 'initial analysis has preferred_rule === null', init);
    ok(/No preferred answer/.test(init.neutralBadge), 'neutral badge displayed on load', init);
    ok(/4 of 4 compatible/.test(init.compatBadge), 'all 4 candidate rules start compatible', init);
    ok(/Count 2 == 2/.test(init.swapAlert), 'equal-total swap alert visible on load', init);
    ok(init.soundOn === false && /Sound off/.test(init.soundText), 'sound starts off by default', init);

    // 2. Hover telegraphs flow lines and preview states before click
    await page.hover('.vbtn[data-entity="Bo"][data-choice="exclude"]');
    const hoverState = await page.evaluate(() => ({
      keep: document.querySelectorAll('.rule-card.preview-keep').length,
      drop: document.querySelectorAll('.rule-card.preview-drop').length,
      previewFlows: document.querySelectorAll('.flow-path.preview').length,
    }));
    ok(hoverState.keep === 2 && hoverState.drop === 2 && hoverState.previewFlows > 0, 'hover telegraphs 2 kept vs 2 dropped rules + flow lines', hoverState);

    // 3. Answer Bo=Exclude, Cy=Exclude -> settles exact_days, reveals Dee hold-out check
    await page.click('.vbtn[data-entity="Bo"][data-choice="exclude"]');
    await page.click('.vbtn[data-entity="Cy"][data-choice="exclude"]');
    const settled = await page.evaluate(() => ({
      res: window.DEF_ASKS.resolve(),
      holdoutText: document.getElementById('holdout-slot').textContent,
    }));
    ok(settled.res.status === 'settled' && settled.res.chosen_rule_id === 'exact_days', 'Bo=exclude & Cy=exclude settles exact_days', settled);
    ok(/Hold-out sanity check: Dee/.test(settled.holdoutText) && /INCLUDE Dee/.test(settled.holdoutText), 'Dee hold-out check appears with INCLUDE prediction', settled);

    // 4. Confirm holdout and save decision row -> appends dec-005
    await page.click('#holdout-slot button');
    await page.fill('#reviewer-name', 'playwright-reviewer');
    await page.click('#btn-save-decision');
    const saved = await page.evaluate(() => ({
      rows: document.querySelectorAll('#decisions-tbody tr').length,
      csv: window.DEF_ASKS.csv(),
    }));
    ok(saved.rows === 5, 'saving decision appends row dec-005 to trail', saved.rows);
    ok(saved.csv.includes('dec-005') && saved.csv.includes('playwright-reviewer') && saved.csv.includes('exact_days'), 'exported CSV contains dec-005 with reviewer and exact_days', saved.csv.slice(-260));

    // 5. Rerun dec-001 at Rev 2 -> preserves Bo & Cy, reopens with witness Fay, answering Fay settles exact_consecutive_days
    await page.click('#decisions-tbody tr:first-child button');
    const reopened = await page.evaluate(() => ({
      rev: window.DEF_ASKS.state.rev,
      res: window.DEF_ASKS.resolve(),
      banner: document.getElementById('rerun-banner').textContent,
    }));
    ok(reopened.rev === 2 && reopened.res.status === 'open', 'rerun dec-001 at Rev 2 reopens the split', reopened);
    ok(reopened.res.compatible_rules.join(',') === 'exact_consecutive_days,exact_days', 'only exact_consecutive_days and exact_days survive replay', reopened);
    ok(reopened.res.next_separating_cases[0] === 'Fay', 'Fay surfaced as minimal new witness', reopened);
    ok(/Bo=exclude, Cy=exclude/.test(reopened.banner), 'rerun banner confirms Bo & Cy answers preserved', reopened.banner);

    await page.click('.vbtn[data-entity="Fay"][data-choice="exclude"]');
    await page.click('#btn-save-decision');
    const rerunSaved = await page.evaluate(() => ({
      diffText: document.getElementById('rerun-diff-slot').textContent,
      lastRow: window.DEF_ASKS.state.decisions[window.DEF_ASKS.state.decisions.length - 1],
    }));
    ok(rerunSaved.lastRow.chosen_rule_id === 'exact_consecutive_days' && rerunSaved.lastRow.supersedes === 'dec-001', 'rerun decision saved superseding dec-001 with exact_consecutive_days', rerunSaved.lastRow);
    ok(/Rerun receipt: dec-001/.test(rerunSaved.diffText), 'before/after rerun diff card shown', rerunSaved.diffText);

    // Same answers as exact_visits, with an explicit rejection.
    await page.click('#ask-tab-list button:first-child');
    await page.click('.vbtn[data-entity="Bo"][data-choice="include"]');
    await page.click('.vbtn[data-entity="Cy"][data-choice="exclude"]');
    await page.click('#btn-none-fit');
    await page.click('#btn-save-decision');
    await page.click('#decisions-tbody tr:last-child button');
    const banner = await page.textContent('#rerun-banner');
    ok(banner.includes('Contact list pending') && banner.includes('Exactly two visits'), 'rejected match shown only for review', banner);
    await page.click('#btn-save-decision');
    const held = await page.evaluate(() => ({
      row: window.DEF_ASKS.state.decisions.at(-1), csv: window.DEF_ASKS.csv().trim().split('\n').at(-1)
    }));
    ok(held.row.status === 'none_fit' && held.row.supersedes === 'dec-007' &&
      !held.row.chosen_rule_id && !held.row.contact_list && !held.row.contact_count &&
      held.csv.includes('none_fit') && !held.csv.includes('exact_visits'), 'CSV preserves rejection and lineage', held);
    await page.click('#decisions-tbody tr:last-child button');
    await page.getByRole('button', {name: 'Reconsider interpretations'}).click();
    await page.click('#btn-save-decision');
    const restored = await page.evaluate(() => window.DEF_ASKS.state.decisions.at(-1));
    ok(restored.chosen_rule_id === 'exact_visits' && restored.supersedes === 'dec-008' &&
      restored.contact_list === 'Ada|Bo|Fay', 'explicit reconsideration can settle a saved hold', restored);

    // 6. Unconventional fork live check: Try F02 (Bo=Unsure, Cy=Exclude) -> adaptive pivot to Dee
    await page.click('#btn-try-pivot');
    const pivot = await page.evaluate(() => ({
      res: window.DEF_ASKS.resolve(),
      pivotText: document.getElementById('pivot-slot').textContent,
    }));
    ok(pivot.res.pivot_cases[0] === 'Dee' && /Adaptive pivot active: Dee/.test(pivot.pivotText), 'F02 activates adaptive pivot to Dee', pivot);
    await page.click('.vbtn[data-entity="Dee"][data-choice="include"]');
    const pivotSettled = await page.evaluate(() => window.DEF_ASKS.resolve());
    ok(pivotSettled.status === 'settled' && pivotSettled.chosen_rule_id === 'exact_days', 'answering pivot Dee settles exact_days without guessing on Bo', pivotSettled);

    // 7. Add custom declarative interpretation live and verify immediate rerun
    await page.evaluate(() => { document.getElementById('custom-rule-details').open = true; });
    await page.click('#btn-add-custom');
    const customState = await page.evaluate(() => ({
      ruleCount: window.DEF_ASKS.currentAnalysis().rules.length,
    }));
    ok(customState.ruleCount === 5, 'custom declarative interpretation added live (4 -> 5 rules)', customState);

    // 8. Transfer test EX-133 tab
    await page.click('#ask-tab-list button:nth-child(2)');
    const transfer = await page.evaluate(() => ({
      title: document.getElementById('page-title').textContent,
      swap: document.getElementById('swap-alert').textContent,
    }));
    ok(/Plan Gold/.test(transfer.title) && /Count 3 == 3/.test(transfer.swap) && /p18/.test(transfer.swap) && /p40/.test(transfer.swap), 'EX-133 transfer tab shows 3==3 swap p18 <-> p40', transfer);

    // 9. Sound mute persistence, keyboard M toggle, Less motion toggle
    await page.keyboard.press('m');
    const afterM = await page.evaluate(() => ({
      sound: window.FEEL.sound,
      stored: localStorage.getItem('derpy-sound'),
    }));
    ok(afterM.sound === true && afterM.stored === 'on', 'pressing M turns sound on and persists in localStorage', afterM);
    await page.click('#btn-motion');
    const motion = await page.evaluate(() => ({
      calm: document.body.classList.contains('feel-calm'),
      stored: localStorage.getItem('derpy-motion'),
    }));
    ok(motion.calm === true && motion.stored === 'less', 'Less motion button toggles body.feel-calm and persists', motion);

    // 10. Mobile viewport zero horizontal overflow
    await page.setViewportSize({width: 375, height: 812});
    const mobile = await page.evaluate(() => ({
      scrollW: document.documentElement.scrollWidth,
      clientW: document.documentElement.clientWidth,
    }));
    ok(mobile.scrollW <= mobile.clientW + 1, 'no horizontal overflow at 375px mobile width', mobile);

    ok(errs.length === 0, 'zero browser console or runtime errors', errs);
  } finally {
    await browser.close();
  }

  console.log(`test_page.js: ${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})();
