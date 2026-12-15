// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Redo sweep (Studio / Part 3) tests: row-driven PICKER_ROWS (cues/tags/ranking CSVs),
// 360-field 3-layer usability-floor ranking, <mark> highlights, 1-click bulk tick, and Home/End/PageUp/PageDown keys.
'use strict';
const path = require('path'), fs = require('fs');
const {chromium} = require('playwright');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const URL = 'file://' + path.resolve(PAGE) + '?workspace=small#build';
const CHROME = process.env.CHROME_PATH || (fs.existsSync('C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe')
  ? 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe' : undefined);

let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };

(async () => {
  const b = await chromium.launch(CHROME ? {executablePath: CHROME} : {});
  const ctx = await b.newContext({viewport: {width: 1440, height: 1000}});
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto(URL);
  await p.waitForFunction(() => window.PICKER && window.PICKER_ROWS);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });

  // 1. Row tables embedded cleanly from picker/*.csv
  const rowsCheck = await p.evaluate(() => ({
    cues: (window.PICKER_ROWS.cues || []).length,
    tags: (window.PICKER_ROWS.tags || []).length,
    ranking: (window.PICKER_ROWS.ranking || []).length,
  }));
  check('PICKER_ROWS loaded from cues.csv, tags.csv, ranking.csv', rowsCheck.cues >= 6 && rowsCheck.tags >= 5 && rowsCheck.ranking >= 7, rowsCheck);

  // 2. 360-field, 3-layer usability-floor stress test: exact match ranks first (index 0, 0 scrolls) + highlight marks + 1-click bulk tick
  const scale = await p.evaluate(() => {
    const layers = ['Claims', 'Clinical', 'Pharmacy'];
    for (let i = 0; i < 322; i++) {
      const id = 'syn_f_' + i;
      const lyr = layers[i % 3];
      const isTarget = i === 310;
      const f = {
        id,
        name: isTarget ? 'Revenue' : (i < 40 ? 'Total metric note about revenue ' + i : 'Metric ' + i),
        caption: isTarget ? 'Revenue' : (i < 40 ? 'Field ' + i + ' (alpha)' : 'Metric ' + i),
        meaning: i < 40 ? 'Includes revenue adjustment context for billing' : 'Synthetic measure ' + i,
        role: i % 3 === 0 ? 'measure' : (i % 3 === 1 ? 'dimension' : 'filter'),
        entity: 'tbl_' + (i % 15),
        status: 'built',
        approval: 'approved',
        folder: lyr + ' / Group ' + (i % 12),
      };
      FIELDS.push(f);
      FB[id] = f;
    }
    PICKER.starter();
    PICKER.open(true);
    const q = document.getElementById('q');
    const queries = ['r', 're', 'rev', 'reve', 'reven', 'revenu', 'revenue'];
    const t0 = performance.now();
    for (const s of queries) {
      state.q = q.value = s;
      renderTree();
    }
    const elapsed = performance.now() - t0;
    const rows = [...document.querySelectorAll('#tree .pkrow')].map(r => r.dataset.id);
    const rank = rows.indexOf('syn_f_310');
    const firstMark = document.querySelector('#tree .pkrow[data-id="syn_f_310"] mark.pkhi');
    const stat = (document.getElementById('pkstat') || {}).textContent || '';
    const tickBtn = document.querySelector('#pickhead [data-pktickmatches]');
    const tickText = tickBtn ? tickBtn.textContent : '';
    return {
      totalFields: FIELDS.length,
      keystrokeMs: +elapsed.toFixed(2),
      matchCount: rows.length,
      exactMatchIndex: rank,
      firstMarkText: firstMark ? firstMark.textContent : '',
      stat,
      tickText,
    };
  });
  console.log('FORK 360-field picker:', JSON.stringify(scale));
  check('360-field workload loaded', scale.totalFields === 360, scale);
  check('exact match "Revenue" ranks at index 0 (0 scrolls, vs index 40 on master)', scale.exactMatchIndex === 0, scale);
  check('matched token highlighted with <mark class="pkhi">', scale.firstMarkText.toLowerCase() === 'revenue', scale);
  check('live match counter pill shows match count', scale.stat === '41 matches', scale);
  check('1-click bulk tick button appears for unticked matches', /^Tick \d+$/.test(scale.tickText), scale);

  // 3. 1-click bulk tick ticks all 41 matches in ONE action
  await p.click('#pickhead [data-pktickmatches]');
  const afterBulk = await p.evaluate(() => ({
    allTicked: [...document.querySelectorAll('#tree .pkrow')].every(r => PICKER.shows(r.dataset.id)),
    tickBtnGone: !document.querySelector('#pickhead [data-pktickmatches]'),
    msg: PICKER.last,
  }));
  check('1-click Tick button ticks all 41 matches in 1 action', afterBulk.allTicked && afterBulk.tickBtnGone, afterBulk);

  // 4. Keyboard navigation: Home, End, PageDown, PageUp
  await p.evaluate(() => { document.querySelector('#tree .pkrow input').focus(); });
  await p.keyboard.press('End');
  const atEnd = await p.evaluate(() => {
    const boxes = [...document.querySelectorAll('#tree .pkrow input, #tree .pkgh input')].filter(x => x.offsetParent);
    return document.activeElement === boxes[boxes.length - 1];
  });
  check('End key jumps focus to last visible checkbox', atEnd);
  await p.keyboard.press('Home');
  const atHome = await p.evaluate(() => {
    const boxes = [...document.querySelectorAll('#tree .pkrow input, #tree .pkgh input')].filter(x => x.offsetParent);
    return document.activeElement === boxes[0];
  });
  check('Home key jumps focus to first visible checkbox', atHome);
  await p.keyboard.press('PageDown');
  const atPgDn = await p.evaluate(() => {
    const boxes = [...document.querySelectorAll('#tree .pkrow input, #tree .pkgh input')].filter(x => x.offsetParent);
    return boxes.indexOf(document.activeElement);
  });
  check('PageDown advances focus by 8 items', atPgDn === 8, atPgDn);
  await p.keyboard.press('PageUp');
  const atPgUp = await p.evaluate(() => {
    const boxes = [...document.querySelectorAll('#tree .pkrow input, #tree .pkgh input')].filter(x => x.offsetParent);
    return boxes.indexOf(document.activeElement);
  });
  check('PageUp returns focus to index 0', atPgUp === 0, atPgUp);

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} picker redo checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.log('ERROR', e && e.stack || e); process.exit(2); });
