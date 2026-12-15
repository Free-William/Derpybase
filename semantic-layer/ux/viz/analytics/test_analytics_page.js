// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The analytics pane in Studio itself, in a real browser: the chips come from the rows, a press draws the trend,
// forecast, anomalies or clusters on the real draft store, a native target hides what that tool can't draw, and
// nothing throws. Needs Playwright (Chromium). Run: node test_analytics_page.js [path/to/studio.html] [shots-dir]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', '..', 'studio.html'), SHOTS = process.argv[3] || '';
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 300) : ''); } };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1440, height: 1000}});
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.resolve(PAGE) + '#build'); await p.waitForFunction(() => window.DViz && typeof renderBuild === 'function');
  check('the rows installed in the page', await p.evaluate(() => !!(DViz.analytics && DViz.analytics.order.length === 8 && !DViz.analytics.errors)));
  const go = (q, viz, vz = {}) => p.evaluate(([q, viz, vz]) => { Object.assign(state, q, {viz}); state.vz = Object.assign({calc: '', ref: [], target: '', layout: 'color', topN: 0, sort: '', scale: 'shared', ana: []}, vz); renderBuild(); }, [q, viz, vz]);
  const chips = () => p.$$eval('#vizbox [data-vzana]', es => es.map(e => e.dataset.vzana));
  const press = async id => { await p.click(`#vizbox [data-vzana="${id}"]`); await p.waitForTimeout(150); };
  const monthly = {rows: ['month'], vals: ['paid'], filters: []};
  await go(monthly, 'line');
  const cs = await chips();
  check('line: the chips are the rows for a line (four trends, forecast, anomalies)', ['trend_linear', 'trend_exp', 'trend_log', 'trend_poly2', 'trend_power', 'forecast', 'anomaly'].every(id => cs.includes(id)) && !cs.includes('cluster'), cs);
  await press('trend_linear');
  check('press Trend: a trend line is drawn', await p.$$eval('#vizbox .dv-trend', es => es.length) === 1);
  check('press Trend: the chip says it is on', await p.$eval('#vizbox [data-vzana="trend_linear"]', e => e.getAttribute('aria-pressed')) === 'true');
  check('the trend tip gives R² and p', /R² [\d.]+; p/.test(await p.$eval('#vizbox .dv-trend title', e => e.textContent)));
  await press('forecast');
  check('press Forecast: a band and future points are drawn', await p.$$eval('#vizbox .dv-fcband', es => es.length) === 1 && await p.$$eval('#vizbox .dv-fcpt', es => es.length) >= 3);
  if (SHOTS) await p.locator('#vizbox').screenshot({path: path.join(SHOTS, 'analytics-forecast.png')});
  await press('anomaly');
  check('press Anomalies: draws or says nothing is unusual, without error', errs.length === 0, errs);
  await go(monthly, 'line', {tool: 'powerbi'});
  const pbi = await chips();
  check('Power BI native: the exponential trend chip is hidden', !pbi.includes('trend_exp') && pbi.includes('trend_linear'), pbi);
  await go(monthly, 'line', {tool: 'tableau'});
  check('Tableau native: the anomaly chip is hidden', !(await chips()).includes('anomaly'));
  await go({rows: ['provider'], vals: ['paid', 'claim_events'], filters: []}, 'scatter');
  check('scatter: only the Clusters chip', JSON.stringify(await chips()) === '["cluster"]', await chips());
  await press('cluster');
  check('press Clusters: centres and a legend', await p.$$eval('#vizbox .dv-centre', es => es.length) >= 2 && /clusters by k-means/.test(await p.$eval('#vizbox', e => e.textContent)));
  if (SHOTS) await p.locator('#vizbox').screenshot({path: path.join(SHOTS, 'analytics-clusters.png')});
  await go({rows: ['bill_kind'], vals: ['paid'], filters: []}, 'bars');
  check('bars on an unordered dimension: the trend chip refuses in words, not silently', await (async () => { await press('trend_linear'); return /needs an ordered axis/.test(await p.$eval('#vizbox', e => e.textContent)); })());
  await go({rows: ['payer', 'month'], vals: ['paid', 'pmpm'], filters: []}, 'crosstab', {xtCols: 'payer'});
  check('crosstab: the format chips are the rows', JSON.stringify(await p.$$eval('#vizbox [data-vzfmt]', es => es.map(e => e.dataset.vzfmt))) === '["bars","icons","above","below"]');
  await p.click('#vizbox [data-vzfmt="bars"]'); await p.waitForTimeout(120);
  check('press Data bars: bars in the cells', await p.$$eval('#vizbox .dv-xbar', es => es.length) > 4);
  await p.click('#vizbox [data-vzfmt="above"]'); await p.waitForTimeout(120);
  check('press Above: the value box takes focus', await p.evaluate(() => document.activeElement && document.activeElement.dataset.vz === 'fmtv_above'));
  await p.fill('#vizbox [data-vz="fmtv_above"]', '30000'); await p.dispatchEvent('#vizbox [data-vz="fmtv_above"]', 'change'); await p.waitForTimeout(150);
  const shaded = await p.$$eval('#vizbox td[style*="#d6f2e3"]', es => es.map(e => e.textContent));
  check('type 30000: only paid amounts above $30,000 are shaded', shaded.length > 0 && shaded.every(t => +t.replace(/[^\d.]/g, '') > 30000), shaded);
  await p.click('#vizbox [data-vzfmt="icons"]'); await p.waitForTimeout(120);
  check('press Icons: icons in the cells', await p.$$eval('#vizbox .dv-xicon', es => es.length) > 4);
  if (SHOTS) await p.locator('#vizbox').screenshot({path: path.join(SHOTS, 'format-crosstab.png')});
  await go({rows: ['payer', 'month'], vals: ['paid'], filters: []}, 'crosstab', {tool: 'tableau'});
  check('Tableau native: no format chips (Tableau builds these from extra sheets)', (await p.$$eval('#vizbox [data-vzfmt]', es => es.length)) === 0);
  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} analytics page checks pass`);
  process.exit(failed.length || !n ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
