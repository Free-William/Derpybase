// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The Flows tab on a 400 px phone: text wraps to the screen, nothing sticks out past the edge unless it sits inside its
// own sideways scroller, the drawings keep a readable size (they scroll sideways instead of shrinking), and the energy
// board's lede follows the board (years, or the plant with its loop). Real browser, phone viewport, touch.
// Run: node flow/test_mobile.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 300) : ''); } };
const safe = async (f, d) => { try { return await f(); } catch (e) { console.log('ERROR', e.message.split('\n')[0]); return d; } };

// elements in `root` whose right edge passes the screen, not counting those inside an element that clips or scrolls sideways
const OVER = root => [...document.querySelectorAll(root + ' *')].filter(e => {
  const r = e.getBoundingClientRect(); if (!r.width || !e.offsetParent && getComputedStyle(e).position !== 'fixed') return false;
  for (let a = e.parentElement; a && a !== document.body; a = a.parentElement) if (/auto|scroll|hidden/.test(getComputedStyle(a).overflowX)) return false;
  return r.right > innerWidth + 1;
}).slice(0, 6).map(e => e.tagName + '.' + (typeof e.className === 'string' ? e.className.split(' ')[0] : '') + ':' + Math.round(e.getBoundingClientRect().right));

(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 400, height: 820}, isMobile: true, hasTouch: true});
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.resolve(PAGE)); await p.waitForTimeout(1500);
  const sa = p.locator('button', {hasText: 'Show it anyway'}); if (await sa.count()) { await sa.first().click(); await p.waitForTimeout(500); }
  await p.evaluate(() => switchTab('flows')); await p.waitForTimeout(1200);

  // 1. the care-flow board (opens on the Sankey)
  const care = await safe(() => p.evaluate(OVER => {
    const lede = document.querySelector('.fl-top .fl-lede'), cv = document.querySelector('.fl-canvas'), svg = cv && cv.querySelector('.fl-svg');
    const labs = svg ? [...svg.querySelectorAll('text')].filter(t => t.getBoundingClientRect().width > 0 && t.textContent.trim().length > 2) : [];
    const fs = labs.map(t => t.getBoundingClientRect().height).sort((a, b) => a - b);
    return {lede: lede ? Math.round(lede.getBoundingClientRect().width) : 0, over: eval(OVER)('.fl-wrap'), svgW: svg ? Math.round(svg.getBoundingClientRect().width) : 0,
      scrolls: cv ? /auto|scroll/.test(getComputedStyle(cv).overflowX) && cv.scrollWidth > cv.clientWidth + 20 : false, medLabel: fs.length ? fs[Math.floor(fs.length / 2)] : 0};
  }, OVER.toString()), {});
  check('care board: the lede gets the full width, not a column beside the title', care.lede >= 320, care);
  check('care board: nothing sticks out past the screen', care.over && care.over.length === 0, care.over);
  check('care board: the drawing keeps a readable size and scrolls sideways', care.svgW >= 600 && care.scrolls, care);
  check('care board: Sankey labels read at phone size (median at least 9 px tall)', care.medLabel >= 9, care.medLabel);
  const fold = await safe(() => p.evaluate(() => {
    const cv = document.querySelector('.fl-canvas'), chip = cv ? getComputedStyle(cv, '::before').content : '';
    const btns = [...document.querySelectorAll('.fl-wrap button')].filter(x => x.offsetParent && x.getBoundingClientRect().width > 0);
    return {top: cv ? Math.round(cv.getBoundingClientRect().top + scrollY) : 9999, chip, small: btns.filter(x => x.getBoundingClientRect().height < 39.5).slice(0, 5).map(x => x.textContent.trim().slice(0, 20) + ':' + Math.round(x.getBoundingClientRect().height))};
  }), {});
  check('care board: the chart starts high on the first phone screen, at least 200 px of it showing (views sit in one swipe strip)', fold.top < 620, fold);
  check('care board: the chart says it swipes sideways', /swipe/.test(fold.chip || ''), fold.chip);
  check('care board: every button is at least 40 px tall to tap', fold.small && fold.small.length === 0, fold.small);

  // 2. the layered energy board
  await safe(() => p.locator('button', {hasText: 'Layered energy flows'}).first().click()); await p.waitForTimeout(2200);
  const lay = await safe(() => p.evaluate(OVER => {
    const st = document.querySelector('.fl-layers .lx-stage'), svg = st && st.querySelector('.lx-svg'), main = document.querySelector('.fl-layers .fl-lmain');
    return {over: eval(OVER)('.fl-layers'), main: main ? Math.round(main.getBoundingClientRect().width) : 0, svgW: svg ? Math.round(svg.getBoundingClientRect().width) : 0,
      scrolls: st ? /auto|scroll/.test(getComputedStyle(st).overflowX) && st.scrollWidth > st.clientWidth + 20 : false, lede: (document.querySelector('.fl-layers .fl-lede') || {}).textContent || ''};
  }, OVER.toString()), {});
  check('energy board: the board fits the screen (no column wider than the phone)', lay.main > 0 && lay.main <= 400, lay);
  check('energy board: nothing sticks out past the screen', lay.over && lay.over.length === 0, lay.over);
  check('energy board: the layered drawing keeps a readable size and scrolls sideways', lay.svgW >= 640 && lay.scrolls, lay);
  check('energy board: the lede describes the layered years', /^One Sankey per year/.test(lay.lede.trim()), lay.lede.slice(0, 60));
  const deck = await safe(async () => {
    for (let k = 0; k < 12; k++) { await p.locator('.fl-layers [data-lx="next"]').first().click(); await p.waitForTimeout(120); }
    await p.waitForTimeout(900);
    return p.evaluate(() => { const dk = document.querySelector('.fl-layers .lx-deck'), oc = dk.querySelector('.lx-card.on'), r = oc.getBoundingClientRect(), d = dk.getBoundingClientRect();
      return {year: oc.dataset.year, scrolls: dk.scrollWidth > dk.clientWidth + 1, inView: r.left >= d.left - 1 && r.right <= d.right + 1, chip: getComputedStyle(document.querySelector('.fl-layers .lx-stage'), '::before').content}; });
  }, {});
  check('energy board: stepping to the last year keeps its card in view in the scrolling deck', deck.scrolls && deck.inView && deck.year === '2025', deck);
  check('energy board: the layered chart says it swipes sideways', /swipe/.test(deck.chip || ''), deck.chip);

  // 3. the plant with its loop, then back
  await safe(() => p.locator('[data-lpre="plant"]').first().click()); await p.waitForTimeout(2200);
  const pl = await safe(() => p.evaluate(OVER => {
    const st = document.querySelector('.fl-layers .lp-stage'), svg = st && st.querySelector('.lp-svg');
    return {over: eval(OVER)('.fl-layers'), svgW: svg ? Math.round(svg.getBoundingClientRect().width) : 0, scrolls: st ? /auto|scroll/.test(getComputedStyle(st).overflowX) && st.scrollWidth > st.clientWidth + 20 : false,
      lede: (document.querySelector('.fl-layers .fl-lede') || {}).textContent || ''};
  }, OVER.toString()), {});
  check('plant board: nothing sticks out past the screen', pl.over && pl.over.length === 0, pl.over);
  check('plant board: the loop drawing keeps a readable size and scrolls sideways', pl.svgW >= 720 && pl.scrolls, pl);
  check('plant board: the lede describes the plant and its loop, not the years', /^One plant/.test(pl.lede.trim()) && /Loops back/.test(pl.lede), pl.lede.slice(0, 60));
  await safe(() => p.locator('[data-lpre="energy"]').first().click()); await p.waitForTimeout(1500);
  const back = await safe(() => p.evaluate(() => (document.querySelector('.fl-layers .fl-lede') || {}).textContent || ''), '');
  check('back to the years: the layered lede returns', /^One Sankey per year/.test(back.trim()), back.slice(0, 60));

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} phone checks passed`);
  process.exit(failed.length ? 1 : 0);
})();
