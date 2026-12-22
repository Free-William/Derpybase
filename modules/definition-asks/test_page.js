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
for (const mod of ['playwright', 'playwright-core', '/opt/node22/lib/node_modules/playwright']) {
  try { ({chromium} = require(mod)); break; } catch (_) {}
}
if (!chromium) {
  console.log('SKIP: Playwright is not installed');
  process.exit(0);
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

    const includeBo = page.locator('.vbtn[data-entity="Bo"][data-choice="include"]');
    await includeBo.click();
    await page.mouse.move(0, 0);
    await includeBo.hover();
    const toggled = await page.locator('.rule-card.preview-keep').evaluateAll(cards => cards.map(c => c.dataset.ruleId).sort());
    ok(toggled.length === 4 && await page.locator('.flow-path.preview').count() === 4 &&
      await includeBo.getAttribute('aria-pressed') === 'true', 'hovering a pressed answer previews clearing it on cards and flow lines');
    await includeBo.click();
    ok(await page.evaluate(() => window.DEF_ASKS.resolve().compatible_rules.sort().join('|')) === toggled.join('|'),
      'clearing Bo matches the preview');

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

    // 6. Paired control vs explicit rejection on replay (preview, saved row, CSV export, and explicit reconsideration)
    await page.click('#btn-reset');
    await page.click('#btn-arrive-rev2'); // return from Rev 2 to Rev 1
    // 6a. Paired control: Bo=include, Cy=exclude -> save -> rerun at Rev 2 settles exact_visits (Ada, Bo, Fay)
    await page.click('.vbtn[data-entity="Bo"][data-choice="include"]');
    await page.click('.vbtn[data-entity="Cy"][data-choice="exclude"]');
    await page.fill('#reviewer-name', 'paired-control');
    await page.click('#btn-save-decision');
    await page.click('#decisions-tbody tr:last-child button');
    const ctrlReplay = await page.evaluate(() => ({
      res: window.DEF_ASKS.resolve(),
      banner: document.getElementById('rerun-banner').textContent,
    }));
    ok(ctrlReplay.res.status === 'settled' && ctrlReplay.res.chosen_rule_id === 'exact_visits' && ctrlReplay.res.contact_list.join('|') === 'Ada|Bo|Fay', 'paired control rerun settles exact_visits (Ada|Bo|Fay)', ctrlReplay);

    // 6b. Explicit rejection: same answers (Bo=include, Cy=exclude) + None of these fit -> save -> rerun at Rev 2 holds settlement
    await page.click('#btn-reset');
    await page.click('#btn-arrive-rev2'); // return to Rev 1
    await page.click('.vbtn[data-entity="Bo"][data-choice="include"]');
    await page.click('.vbtn[data-entity="Cy"][data-choice="exclude"]');
    await page.click('#btn-none-fit');
    await page.fill('#reviewer-name', 'paired-rejection');
    await page.click('#btn-save-decision');
    await page.click('#decisions-tbody tr:last-child button');
    const rejPreview = await page.evaluate(() => ({
      res: window.DEF_ASKS.resolve(),
      banner: document.getElementById('rerun-banner').textContent,
      statText: document.getElementById('stat-strip').textContent,
    }));
    ok(rejPreview.res.status === 'none_fit' && rejPreview.res.chosen_rule_id === '' && rejPreview.res.contact_list.length === 0, 'explicit rejection rerun holds settlement and keeps contact list pending', rejPreview);
    ok(/Explicit rejection/.test(rejPreview.banner) && /Automatic settlement is held/.test(rejPreview.banner) && !/Rerun settled/.test(rejPreview.banner), 'rerun banner states explicit rejection is preserved and settlement is held', rejPreview.banner);
    await page.click('#btn-save-decision');
    const rejSaved = await page.evaluate(() => {
      const decs = window.DEF_ASKS.state.decisions;
      const lines = window.DEF_ASKS.csv().trim().split('\n');
      return {prior: decs[decs.length - 2], rerun: decs[decs.length - 1], csvTail: lines.slice(-2)};
    });
    ok(rejSaved.rerun.supersedes === rejSaved.prior.decision_id && rejSaved.rerun.status === 'none_fit' && rejSaved.rerun.chosen_rule_id === '' && rejSaved.rerun.contact_list === '' && rejSaved.rerun.none_fit_reason === 'explicit_rejection' && rejSaved.rerun.rejected_rules.includes('exact_visits'), 'saved rerun row and CSV preserve explicit rejection and pending contacts', rejSaved);
    ok(rejSaved.csvTail[1].includes(',none_fit,,,explicit_rejection,') && !rejSaved.csvTail[1].includes('Ada|Bo|Fay'), 'exported CSV row records none_fit + explicit_rejection without Ada|Bo|Fay', rejSaved.csvTail);

    // 6c. Explicit reconsideration reinstates exact_visits cleanly
    await page.click('#decisions-tbody tr:last-child button');
    const latest = await page.evaluate(() => window.DEF_ASKS.state.replayingFrom);
    ok(latest.decision_id === rejSaved.rerun.decision_id && Number(latest.revision) === 2, 'latest rejection can be reopened', latest);
    await page.click('.btn-reconsider-rule[data-rule-id="exact_visits"]');
    const afterReconsider = await page.evaluate(() => window.DEF_ASKS.resolve());
    ok(afterReconsider.status === 'settled' && afterReconsider.chosen_rule_id === 'exact_visits' && afterReconsider.contact_list.join('|') === 'Ada|Bo|Fay', 'explicitly reconsidering exact_visits reinstates it cleanly', afterReconsider);

    // 6d. Explicit rejection when a NEW Rev 2 candidate matches (Bo=exclude, Cy=exclude + None of these fit -> exact_consecutive_days shown pending review)
    await page.click('#btn-reset');
    await page.click('#btn-arrive-rev2'); // return to Rev 1
    await page.click('.vbtn[data-entity="Bo"][data-choice="exclude"]');
    await page.click('.vbtn[data-entity="Cy"][data-choice="exclude"]');
    await page.click('#btn-none-fit');
    await page.click('#btn-save-decision');
    await page.click('#decisions-tbody tr:last-child button');
    const newCandPreview = await page.evaluate(() => ({
      res: window.DEF_ASKS.resolve(),
      banner: document.getElementById('rerun-banner').textContent,
      acceptBtns: document.querySelectorAll('.btn-accept-rule[data-rule-id="exact_consecutive_days"]').length,
    }));
    ok(newCandPreview.res.status === 'reopened' && newCandPreview.res.chosen_rule_id === '' && newCandPreview.res.contact_list.length === 0 && newCandPreview.res.compatible_rules.join(',') === 'exact_consecutive_days' && newCandPreview.acceptBtns === 1, 'new Rev 2 candidate after rejection opens pending review without auto-settling', newCandPreview);
    const acceptPending = page.locator('.btn-accept-rule[data-rule-id="exact_consecutive_days"]');
    for (let pass = 1; pass <= 2; pass++){
      await page.click('#btn-save-decision');
      await page.click('#decisions-tbody tr:last-child button');
      const pending = await page.evaluate(() => window.DEF_ASKS.resolve());
      ok(pending.status === 'reopened' && !pending.contact_list.length &&
        !pending.chosen_rule_id && !pending.legacy_review_required &&
        pending.rejected_rules.join('|') === newCandPreview.res.rejected_rules.join('|') &&
        await acceptPending.count() === 1 && await acceptPending.isVisible(),
        'pending replay ' + pass + ' preserves four rejections and offers acceptance', pending);
    }
    await page.click('.btn-accept-rule[data-rule-id="exact_consecutive_days"]');
    const newCandAccepted = await page.evaluate(() => window.DEF_ASKS.resolve());
    ok(newCandAccepted.status === 'settled' && newCandAccepted.chosen_rule_id === 'exact_consecutive_days' && newCandAccepted.rejected_rules.includes('exact_days'), 'accepting new candidate settles exact_consecutive_days while keeping Rev 1 rules rejected', newCandAccepted);

    ok(newCandAccepted.contact_list.join('|') === 'Ada|Dee' &&
      newCandAccepted.rejected_rules.join('|') === newCandPreview.res.rejected_rules.join('|'),
      'explicit acceptance agrees with CLI contacts and preserves every rejection');

    // 6e. Legacy none_fit row with ambiguous provenance (no none_fit_reason / rejected_rules) asks for review
    await page.evaluate(() => {
      window.DEF_ASKS.state.decisions.push({
        decision_id: 'dec-legacy',
        at: '2026-12-12T23:59:00Z',
        by: 'legacy',
        ask_id: 'came-twice-may',
        revision: '1',
        supersedes: '',
        answers_json: JSON.stringify({Bo: 'include', Cy: 'exclude'}),
        status: 'none_fit',
        chosen_rule_id: '',
        compatible_rules: '',
        none_fit_reason: '',
        rejected_rules: '',
        contact_list: '',
        contact_count: '',
        holdout_case: '',
        holdout_ok: '',
        reopen_witness: '',
        note: 'legacy',
        spec_sha256: '',
      });
      document.getElementById('btn-reset').click();
    });
    await page.click('#decisions-tbody tr:last-child button');
    const legacyPreview = await page.evaluate(() => ({
      res: window.DEF_ASKS.resolve(),
      banner: document.getElementById('rerun-banner').textContent,
    }));
    ok(legacyPreview.res.status === 'reopened' && legacyPreview.res.legacy_review_required === true && legacyPreview.res.chosen_rule_id === '' && legacyPreview.res.contact_list.length === 0 && /ambiguous provenance/.test(legacyPreview.banner), 'legacy none_fit row asks for review and holds automatic settlement', legacyPreview);

    await page.click('#btn-save-decision');
    await page.click('#decisions-tbody tr:last-child button');
    const stillHeld = await page.evaluate(() => window.DEF_ASKS.resolve());
    ok(stillHeld.legacy_review_required && !stillHeld.contact_list.length, 'saving and reopening legacy review keeps contacts pending', stillHeld);

    ok(await page.locator('.btn-accept-rule').count() === 0 &&
      await page.locator('.btn-reconsider-rule[data-rule-id="exact_visits"]').count() === 1,
      'legacy replay still requires reconsideration of prior matches');

    await page.click('.vbtn[data-entity="Bo"][data-choice="exclude"]');
    await page.click('#btn-save-decision');
    await page.click('#decisions-tbody tr:last-child button');
    ok(await acceptPending.count() === 1 &&
      await page.locator('.btn-reconsider-rule[data-rule-id="exact_days"]').count() === 1 &&
      !(await page.evaluate(() => window.DEF_ASKS.resolve())).contact_list.length,
      'linked legacy replays preserve the original review boundary after an answer changes');
    await acceptPending.click();
    ok((await page.evaluate(() => window.DEF_ASKS.resolve())).chosen_rule_id === 'exact_consecutive_days',
      'legacy reviewer can explicitly accept the later rule');

    // 7. Unconventional fork live check: Try F02 (Bo=Unsure, Cy=Exclude) -> adaptive pivot to Dee
    await page.click('#btn-try-pivot');
    const pivot = await page.evaluate(() => ({
      res: window.DEF_ASKS.resolve(),
      pivotText: document.getElementById('pivot-slot').textContent,
    }));
    ok(pivot.res.pivot_cases[0] === 'Dee' && /Adaptive pivot active: Dee/.test(pivot.pivotText), 'F02 activates adaptive pivot to Dee', pivot);
    await page.click('.vbtn[data-entity="Dee"][data-choice="include"]');
    const pivotSettled = await page.evaluate(() => window.DEF_ASKS.resolve());
    ok(pivotSettled.status === 'settled' && pivotSettled.chosen_rule_id === 'exact_days', 'answering pivot Dee settles exact_days without guessing on Bo', pivotSettled);

    await page.click('#btn-reset');
    const bo = '.vbtn[data-entity="Bo"][data-choice="include"]';
    await page.click(bo);
    await page.click('.vbtn[data-entity="Cy"][data-choice="exclude"]');
    await page.click('#holdout-slot button.warn');
    await page.click('#btn-save-decision');
    const mismatch = await page.evaluate(() => window.DEF_ASKS.state.decisions.at(-1));
    ok(mismatch.holdout_case === 'Dee' && mismatch.holdout_ok === 'mismatch' &&
      mismatch.status === 'none_fit' && !mismatch.contact_list, 'failed prediction keeps Dee on pending row', mismatch);
    await page.hover('.vbtn[data-entity="Bo"][data-choice="exclude"]');
    ok(await page.locator('.rule-card.preview-keep').count() > 0 &&
      await page.locator('.rule-card.preview-drop').count() > 0 &&
      await page.getAttribute('#btn-none-fit', 'aria-pressed') === 'true', 'hover previews a changed draft without committing it');
    await page.fill('#cr-label', 'Two visits, all days');
    await page.selectOption('#cr-grain', 'visits');
    await page.selectOption('#cr-wknd', '0');
    await page.click('#btn-add-custom');
    const custom = await page.evaluate(() => window.DEF_ASKS.resolve());
    ok(custom.status === 'settled' && custom.chosen_rule_id.startsWith('custom_') &&
      custom.rejected_rules.length === 4, 'only matching custom rule settles after rejection', custom);
    await page.click('#btn-save-decision');
    const revised = await page.evaluate(() => window.DEF_ASKS.state.decisions.at(-1));
    ok(!revised.holdout_ok, 'custom rule does not inherit mismatched verdict', revised);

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
