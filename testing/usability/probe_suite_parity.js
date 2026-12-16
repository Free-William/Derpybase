// Runnable browser probes for all 41 rows of testing/usability/suite_parity.csv.
// Usage:
//   node testing/usability/probe_suite_parity.js          # run all 41 probes
//   node testing/usability/probe_suite_parity.js SL06     # run a single row probe
// Exit code is the number of failed probes (0 = all requested probes passed).
'use strict';
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const ROOT = path.resolve(__dirname, '..', '..');
const SUITE_URL = 'file://' + path.join(ROOT, 'semantic-layer', 'ux', 'suite', 'suite.html').replace(/\\/g, '/');

async function openSuite(page, qs) {
  await page.goto(SUITE_URL + (qs ? '?' + qs : '?ds=world&viz=bar&look=desk'));
  await page.waitForTimeout(250);
  await page.evaluate(() => { localStorage.clear(); if (window.SUITE_SEM) SUITE_SEM.reset(); });
  await page.goto(SUITE_URL + (qs ? '?' + qs : '?ds=world&viz=bar&look=desk'));
  await page.waitForTimeout(250);
}

async function drag(page, fromSel, toSel) {
  const a = await page.locator(fromSel).first().boundingBox();
  const b = await page.locator(toSel).first().boundingBox();
  await page.mouse.move(a.x + a.width / 2, a.y + a.height / 2);
  await page.mouse.down();
  await page.mouse.move(a.x + a.width / 2 + 15, a.y + a.height / 2 + 5, { steps: 3 });
  await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 8 });
  await page.mouse.up();
  await page.waitForTimeout(200);
}

const PROBES = {
  // ---- SEMANTIC LAYER (SL01 - SL20) ----
  async SL01(p) {
    await openSuite(p, 'ds=gb-students&viz=bar&look=desk');
    await p.click('#btn-model'); await p.waitForTimeout(150);
    const tbls = await p.locator('.model-svg .model-tbl').count();
    const edges = await p.locator('.model-svg .join-edge').count();
    await p.locator('[data-ctx="gb_merged_ctx"]').click(); await p.waitForTimeout(250);
    const loaded = await p.evaluate(() => SUITE_APP.st.ds === 'univ_grand-bend' && document.querySelectorAll('#view .mk').length >= 2);
    return { ok: tbls >= 3 && edges >= 2 && loaded, detail: `${tbls} tables, ${edges} joins in universe; merged universe rendered (${loaded})` };
  },
  async SL02(p) {
    await openSuite(p, 'ds=gb-students&viz=bar&look=desk');
    await p.click('#btn-model'); await p.waitForTimeout(150);
    await p.selectOption('[data-card-for="j_gb_stu_grd"]', '1-n'); await p.waitForTimeout(150);
    const edited = await p.evaluate(() => SUITE_SEM.getJoins('grand-bend').find(j => j.id === 'j_gb_stu_grd').cardinality === '1-n');
    await p.click('[data-detect-for="j_gb_stu_grd"]'); await p.waitForTimeout(150);
    const detected = await p.evaluate(() => SUITE_SEM.getJoins('grand-bend').find(j => j.id === 'j_gb_stu_grd').cardinality === 'n-n');
    return { ok: edited && detected, detail: `edited to 1-n (${edited}), auto-detected n-n from rows (${detected})` };
  },
  async SL03(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    const folderCount = await p.locator('#pane-fields .fgroup.collapsible').count();
    const firstGrp = p.locator('#pane-fields .fgroup.collapsible').first();
    const beforeVis = await p.locator('#pane-fields .chip:not([hidden])').count();
    await firstGrp.click(); await p.waitForTimeout(150);
    const afterCollapse = await p.locator('#pane-fields .chip:not([hidden])').count();
    await firstGrp.click(); await p.waitForTimeout(150);
    await p.click('#btn-groupby'); await p.waitForTimeout(150);
    const kindMode = await p.evaluate(() => SUITE_SEM.st().groupBy === 'kind');
    return { ok: folderCount >= 3 && afterCollapse < beforeVis && kindMode, detail: `${folderCount} semantic folders, collapse reduced visible chips ${beforeVis}->${afterCollapse}, kind toggle=${kindMode}` };
  },
  async SL04(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    const dims = await p.locator('#pane-fields .chip[data-role="dim"]').count();
    const meas = await p.locator('#pane-fields .chip[data-role="measure"]').count();
    const dets = await p.locator('#pane-fields .chip[data-role="detail"]').count();
    // Convert region -> detail attribute of country and verify badge updates
    await p.locator('.chip[data-field="decade"]').click({ button: 'right' }); await p.waitForTimeout(120);
    await p.evaluate(() => SUITE_WORK.openFieldTypeModal('income_band')); await p.waitForTimeout(120);
    await p.selectOption('#ft-role', 'dim'); await p.click('#ft-save'); await p.waitForTimeout(150);
    const changed = await p.evaluate(() => SUITE_SEM.effectiveRole('world', SUITE.fieldOf('world', 'income_band')) === 'dim');
    return { ok: dims > 0 && meas > 0 && dets > 0 && changed, detail: `dims=${dims}, meas=${meas}, detail(ATTR)=${dets}, type-change=${changed}` };
  },
  async SL05(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_WORK.openHierarchyModal(['region', 'country'])); await p.waitForTimeout(120);
    await p.fill('#hier-name', 'Geo Path'); await p.click('#hier-save'); await p.waitForTimeout(150);
    const hasHier = await p.locator('.hier-item', { hasText: 'Geo Path' }).count() === 1;
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'life_expectancy' }, true)); await p.waitForTimeout(200);
    await p.locator('.shelf[data-slot="x"] .hdrill-btn', { hasText: '+' }).click(); await p.waitForTimeout(200);
    const drilled = await p.evaluate(() => SUITE_APP.st.enc.x === 'country');
    await p.locator('.shelf[data-slot="x"] .hdrill-btn', { hasText: '−' }).click(); await p.waitForTimeout(200);
    const drilledUp = await p.evaluate(() => SUITE_APP.st.enc.x === 'region');
    return { ok: hasHier && drilled && drilledUp, detail: `created hierarchy=${hasHier}, +/- shelf drill=${drilled}/${drilledUp}` };
  },
  async SL06(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.click('#btn-new-calc'); await p.waitForTimeout(150);
    await p.fill('#calc-name', 'Double Life');
    await p.fill('#calc-formula', 'ROUND([life_expectancy] * 2, 1)'); await p.waitForTimeout(100);
    const validMsg = await p.locator('#calc-status.ok').textContent();
    await p.click('#calc-save'); await p.waitForTimeout(200);
    const hasChip = await p.locator('.chip[data-field="calc_double_life"]').count() === 1;
    const valOk = await p.evaluate(() => { const r = SUITE.D.world[0]; return Math.abs(r.calc_double_life - Math.round(r.life_expectancy * 20) / 10) < 0.01; });
    return { ok: /Valid/.test(validMsg || '') && hasChip && valOk, detail: `validated="${validMsg}", chip=${hasChip}, computed=${valOk}` };
  },
  async SL07(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.click('#btn-new-calc'); await p.waitForTimeout(150);
    await p.fill('#calc-name', 'Gap vs Region');
    await p.fill('#calc-formula', '[life_expectancy] - {FIXED [region] : AVG([life_expectancy])}'); await p.waitForTimeout(100);
    await p.click('#calc-save'); await p.waitForTimeout(200);
    // Also test Business Objects IN() syntax
    await p.click('#btn-new-calc'); await p.waitForTimeout(120);
    await p.fill('#calc-name', 'BO Region Avg');
    await p.fill('#calc-formula', 'AVG([life_expectancy]) IN ([region])'); await p.waitForTimeout(100);
    await p.click('#calc-save'); await p.waitForTimeout(200);
    const okLod = await p.evaluate(() => {
      const rs = SUITE.D.world.filter(r => r.region === 'Europe');
      const avgEu = rs.reduce((s, r) => s + r.life_expectancy, 0) / rs.length;
      const gapOk = Math.abs(rs[0].calc_gap_vs_region - (rs[0].life_expectancy - avgEu)) < 0.01;
      const boOk = Math.abs(rs[0].calc_bo_region_avg - avgEu) < 0.01;
      return gapOk && boOk;
    });
    return { ok: okLod, detail: `Tableau FIXED LOD and BO IN() context match exact regional mean (${okLod})` };
  },
  async SL08(p) {
    await openSuite(p, 'ds=gb-grades&viz=bar&look=desk');
    await p.click('#btn-model'); await p.waitForTimeout(150);
    const warnTxt = await p.locator('.trap-warn').textContent();
    await p.locator('[data-ctx="gb_merged_ctx"]').click(); await p.waitForTimeout(250);
    // Verify safe merged aggregation did NOT multiply attendance days by grade rows (sum of days must equal raw gb-attendance sum!)
    const noFanOut = await p.evaluate(() => {
      const rawDays = SUITE_SEM.baseData('gb-attendance').reduce((s, r) => s + (Number(r.days) || 0), 0);
      const mergedDays = SUITE.D['univ_grand-bend'].reduce((s, r) => s + (Number(r.b_days) || 0), 0);
      return Math.abs(rawDays - mergedDays) < 0.01 && SUITE.D['univ_grand-bend'].length <= 5;
    });
    return { ok: /LOOP|CHASM/.test(warnTxt || '') && noFanOut, detail: `trap warning="${warnTxt}", chasm-safe totals=${noFanOut}` };
  },
  async SL09(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'gdp_per_person' }, true)); await p.waitForTimeout(200);
    await p.evaluate(() => SUITE_WORK.openDefaultAggModal('gdp_per_person')); await p.waitForTimeout(120);
    await p.selectOption('#def-agg', 'median');
    await p.selectOption('#def-fmt', 'currency2');
    await p.click('#def-save'); await p.waitForTimeout(200);
    const check = await p.evaluate(() => {
      const f = SUITE.fieldOf('world', 'gdp_per_person');
      const axisText = [].slice.call(document.querySelectorAll('#view .ax text')).map(t => t.textContent).join(' ');
      return f.agg === 'median' && /\$[0-9,]+\.\d{2}/.test(axisText);
    });
    return { ok: check, detail: `median agg + currency2 format rendered on axis (${check})` };
  },
  async SL10(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    const aboutText = await p.locator('.chip[data-field="life_expectancy"] .about').textContent();
    return { ok: /Expected years/.test(aboutText || '') && /lex/.test(aboutText || ''), detail: `chip metadata: "${aboutText}"` };
  },
  async SL11(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'life_expectancy' }, true)); await p.waitForTimeout(200);
    await p.evaluate(() => SUITE_WORK.openAliasModal('region')); await p.waitForTimeout(120);
    await p.fill('input[data-alias-val="Europe"]', 'EU Region');
    await p.click('#alias-save'); await p.waitForTimeout(200);
    const shown = await p.evaluate(() => document.getElementById('view').textContent.includes('EU Region') && SUITE.D.world.some(r => r.region === 'Europe'));
    return { ok: shown, detail: `alias "EU Region" displayed while raw value preserved (${shown})` };
  },
  async SL12(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_WORK.openGroupModal('region', ['Europe', 'Americas'])); await p.waitForTimeout(120);
    await p.fill('#grp-name', 'West vs Rest');
    await p.fill('#grp-bucket', 'Western');
    await p.fill('#grp-other', 'Other Regions');
    await p.click('#grp-save'); await p.waitForTimeout(200);
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'grp_west_vs_rest', y: 'population', color: '-' }, true)); await p.waitForTimeout(200);
    const okG = await p.evaluate(() => document.querySelectorAll('#view rect.mk').length === 2 && document.getElementById('view').textContent.includes('Western'));
    return { ok: okG, detail: `grouped 4 regions into 2 bars ("Western", "Other Regions") (${okG})` };
  },
  async SL13(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => {
      SUITE_SEM.addSet('world', { baseField: 'region', label: 'Set A', mode: 'list', values: ['Europe', 'Asia'] });
      SUITE_SEM.addSet('world', { baseField: 'region', label: 'Set B', mode: 'list', values: ['Asia', 'Africa'] });
      SUITE_SEM.addSet('world', { baseField: 'region', label: 'A intersect B', mode: 'combined', op: 'INTERSECT', left: 'set_set_a', right: 'set_set_b' });
      SUITE_APP.setViz('bar', { x: 'set_a_intersect_b', y: 'population', color: '-' }, true);
    }); await p.waitForTimeout(200);
    const okS = await p.evaluate(() => {
      const inRows = SUITE.D.world.filter(r => r.set_a_intersect_b === 'In');
      return inRows.length > 0 && inRows.every(r => r.region === 'Asia') && document.querySelectorAll('#view rect.mk').length === 2;
    });
    return { ok: okS, detail: `In/Out set & INTERSECT combined set resolve strictly to Asia (${okS})` };
  },
  async SL14(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_WORK.openBinsModal('life_expectancy')); await p.waitForTimeout(120);
    await p.fill('#bin-size', '10'); await p.click('#bin-save'); await p.waitForTimeout(200);
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'bin_life_expectancy_bin', y: 'population' }, true)); await p.waitForTimeout(200);
    const bars = await p.locator('#view rect.mk').count();
    return { ok: bars >= 3 && bars <= 12, detail: `life_expectancy bins of size 10 rendered ${bars} histogram bars` };
  },
  async SL15(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_WORK.openParamModal()); await p.waitForTimeout(120);
    await p.fill('#param-name', 'TargetAge'); await p.fill('#param-val', '70'); await p.click('#param-save'); await p.waitForTimeout(150);
    await p.evaluate(() => {
      SUITE_SEM.addCalc('world', { label: 'Above Target', formula: "IF([life_expectancy] >= [TargetAge], 'Above', 'Below')", kind: 'dim' });
      SUITE_APP.setViz('bar', { x: 'calc_above_target', y: 'population' }, true);
    }); await p.waitForTimeout(200);
    const before = await p.evaluate(() => SUITE.D.world.filter(r => r.calc_above_target === 'Above').length);
    await p.evaluate(() => { const rng = document.querySelector('.param-ctrl input[type="range"]'); rng.value = '80'; rng.dispatchEvent(new Event('input')); }); await p.waitForTimeout(200);
    const after = await p.evaluate(() => SUITE.D.world.filter(r => r.calc_above_target === 'Above').length);
    return { ok: before > after && after > 0, detail: `parameter slider moved 70->80 changed Above-Target rows ${before}->${after}` };
  },
  async SL16(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    const beforeRows = await p.evaluate(() => SUITE_APP.last().rows.length);
    await p.locator('.pf-chip[data-pf="pf_world_high_inc"]').click(); await p.waitForTimeout(200);
    const afterRows = await p.evaluate(() => SUITE_APP.last().rows.length);
    const allHigh = await p.evaluate(() => SUITE_APP.last().rows.every(r => r.gdp_per_person >= 20000));
    return { ok: afterRows > 0 && afterRows < beforeRows && allHigh, detail: `predefined filter High income narrowed ${beforeRows}->${afterRows} rows (all >=20k: ${allHigh})` };
  },
  async SL17(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_WORK.openFilterDialog('country')); await p.waitForTimeout(150);
    const totalVals = await p.locator('.lov-list input[type="checkbox"]').count();
    await p.fill('#flt-lov-search', 'Jap'); await p.waitForTimeout(120);
    const narrowed = await p.locator('.lov-list input[type="checkbox"]').count();
    // Test wildcard tab too
    await p.locator('.wtab', { hasText: 'Wildcard' }).click(); await p.waitForTimeout(100);
    await p.selectOption('#flt-wc-op', 'starts'); await p.fill('#flt-wc-text', 'Can'); await p.click('#flt-apply'); await p.waitForTimeout(200);
    const filteredOk = await p.evaluate(() => SUITE_APP.last().rows.length > 0 && SUITE_APP.last().rows.every(r => /^Can/i.test(r.country)));
    return { ok: totalVals > 100 && narrowed >= 1 && narrowed <= 5 && filteredOk, detail: `LOV showed all ${totalVals} countries (>60), search "Jap"->${narrowed}, wildcard "Can" filtered=${filteredOk}` };
  },
  async SL18(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    const allRegions = await p.evaluate(() => new Set(SUITE_APP.last().rows.map(r => r.region)).size);
    await p.evaluate(() => SUITE_WORK.openRLSModal()); await p.waitForTimeout(120);
    await p.locator('.rls-card[data-rls="region_americas"]').click(); await p.waitForTimeout(200);
    const rlsCheck = await p.evaluate(() => {
      const rs = SUITE_APP.last().rows;
      const onlyAm = rs.length > 0 && rs.every(r => r.region === 'Americas');
      const hiddenFert = !document.querySelector('.chip[data-field="babies_per_woman"]');
      const pill = !!document.querySelector('.rls-pill');
      return onlyAm && hiddenFert && pill;
    });
    return { ok: allRegions === 4 && rlsCheck, detail: `4 regions -> RLS Americas only + restricted babies_per_woman hidden (${rlsCheck})` };
  },
  async SL19(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => {
      SUITE_APP.setViz('bar', { x: 'region', y: 'life_expectancy' }, true);
      SUITE_SEM.addCalc('world', { label: 'MyCalc', formula: '[life_expectancy] + 1', kind: 'measure' });
    }); await p.waitForTimeout(200);
    await p.evaluate(() => SUITE_WORK.openReplaceRefModal('life_expectancy')); await p.waitForTimeout(120);
    await p.selectOption('#repref-target', 'gdp_per_person'); await p.click('#repref-save'); await p.waitForTimeout(200);
    const okR = await p.evaluate(() => {
      const shelfSwapped = SUITE_APP.st.enc.y === 'gdp_per_person';
      const calcSwapped = SUITE_SEM.st().calcs.world[0].formula === '[gdp_per_person] + 1';
      return shelfSwapped && calcSwapped && document.querySelectorAll('#view rect.mk').length === 4;
    });
    return { ok: okR, detail: `Replace References updated shelf & calc formula without breaking view (${okR})` };
  },
  async SL20(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.click('#btn-model'); await p.waitForTimeout(120);
    await p.locator('.wtab', { hasText: 'Blending' }).click(); await p.waitForTimeout(120);
    await p.selectOption('#blend-sec', 'co2-map'); await p.waitForTimeout(80);
    await p.selectOption('#blend-pk', 'country'); await p.selectOption('#blend-sk', 'name');
    await p.selectOption('#blend-measure', 'co2');
    await p.click('#blend-apply'); await p.waitForTimeout(250);
    const blended = await p.evaluate(() => {
      const f = SUITE.fieldOf('world', 'blend_co2_map_co2');
      const nonZero = SUITE.D.world.filter(r => r.blend_co2_map_co2 > 0).length;
      return !!f && nonZero > 50 && document.querySelectorAll('.src-switch button').length >= 2;
    });
    return { ok: blended, detail: `blended co2-map.co2 into world via country=name (${blended})` };
  },

  // ---- OBJECT SELECTION (OS01 - OS07) ----
  async OS01(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    const before = await p.locator('#pane-fields .chip').count();
    await p.fill('#field-search', 'life'); await p.waitForTimeout(150);
    const after = await p.locator('#pane-fields .chip').count();
    return { ok: before >= 8 && after === 1, detail: `field search "life" narrowed ${before} -> ${after} chip` };
  },
  async OS02(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.locator('.chip[data-field="region"]').click({ modifiers: ['Control'] }); await p.waitForTimeout(100);
    await p.locator('.chip[data-field="life_expectancy"]').click({ modifiers: ['Control'] }); await p.waitForTimeout(100);
    const selCnt = await p.locator('#pane-fields .chip.sel').count();
    const barVis = await p.locator('#field-sel-bar').isVisible();
    await p.locator('#field-sel-bar button', { hasText: 'Add to View' }).click(); await p.waitForTimeout(200);
    const applied = await p.evaluate(() => SUITE_APP.st.enc.x === 'region' && SUITE_APP.st.enc.y === 'life_expectancy');
    return { ok: selCnt === 2 && barVis && applied, detail: `Ctrl-selected ${selCnt} fields, acted together (${applied})` };
  },
  async OS03(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'population', color: '-' }, true)); await p.waitForTimeout(200);
    await p.locator('#view rect.mk').nth(0).click({ modifiers: ['Control'], force: true }); await p.waitForTimeout(100);
    await p.locator('#view rect.mk').nth(1).click({ modifiers: ['Control'], force: true }); await p.waitForTimeout(100);
    const cnt = await p.locator('#view .mk.msel').count();
    await p.locator('#mark-sel-bar button', { hasText: 'Keep Only' }).click(); await p.waitForTimeout(200);
    const kept = await p.locator('#view rect.mk').count();
    // Also test marquee drag-rectangle selection on scatter
    await openSuite(p, 'ds=world&viz=scatter&look=desk');
    const vb = await p.locator('#view').boundingBox();
    await p.mouse.move(vb.x + 80, vb.y + 40);
    await p.mouse.down();
    await p.mouse.move(vb.x + vb.width - 60, vb.y + vb.height - 60, { steps: 6 });
    await p.mouse.up(); await p.waitForTimeout(150);
    const marqCnt = await p.locator('#view .mk.msel').count();
    return { ok: cnt === 2 && kept === 2 && marqCnt >= 5, detail: `Ctrl-selected ${cnt} bars -> Keep Only left ${kept}; marquee drag selected ${marqCnt} scatter dots` };
  },
  async OS04(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.click('#btn-query-panel'); await p.waitForTimeout(150);
    await p.selectOption('#qp-flt-field', 'region');
    await p.selectOption('#qp-flt-op', 'exact');
    await p.fill('#qp-flt-val', 'Europe');
    await p.click('#qp-add-flt'); await p.waitForTimeout(100);
    await p.selectOption('#qp-scope', '2');
    await p.click('#qp-run'); await p.waitForTimeout(200);
    const okQ = await p.evaluate(() => SUITE_APP.last().rows.length > 0 && SUITE_APP.last().rows.every(r => r.region === 'Europe') && SUITE_SEM.st().querySpecs.world.scopeDepth === 2);
    return { ok: okQ, detail: `Query Panel ran with filter region=Europe and scope=2 (${okQ})` };
  },
  async OS05(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.locator('.chip[data-field="gdp_per_person"]').click({ modifiers: ['Control'] }); await p.waitForTimeout(80);
    await p.locator('.chip[data-field="life_expectancy"]').click({ modifiers: ['Control'] }); await p.waitForTimeout(80);
    await p.click('#tabs button[data-t="views"]'); await p.waitForTimeout(150);
    const banner = await p.locator('#showme-banner').isVisible();
    const recScatter = await p.locator('.vcard[data-viz="scatter"].sm-rec').count() === 1;
    await p.locator('.vcard[data-viz="scatter"]').click(); await p.waitForTimeout(200);
    const built = await p.evaluate(() => SUITE_APP.st.viz === 'scatter' && SUITE_APP.st.enc.x === 'gdp_per_person' && SUITE_APP.st.enc.y === 'life_expectancy');
    return { ok: banner && recScatter && built, detail: `Show Me highlighted scatter for 2 measures and built exact view (${built})` };
  },
  async OS06(p) {
    await openSuite(p, 'ds=world&viz=table&look=desk');
    await p.locator('.chip[data-field="gdp_per_person"]').click({ modifiers: ['Control'] }); await p.waitForTimeout(80);
    await p.locator('.chip[data-field="life_expectancy"]').click({ modifiers: ['Control'] }); await p.waitForTimeout(80);
    await drag(p, '.chip[data-field="gdp_per_person"]', '#view');
    const multiDropped = await p.evaluate(() => SUITE_APP.st.viz === 'scatter' && SUITE_APP.st.enc.x === 'gdp_per_person' && SUITE_APP.st.enc.y === 'life_expectancy');
    return { ok: multiDropped, detail: `dragged 2 selected fields at once onto stage -> scatter (${multiDropped})` };
  },
  async OS07(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'population' }, true)); await p.waitForTimeout(150);
    await p.locator('#pane-fields .chip').first().focus();
    await p.keyboard.press('ArrowDown');
    const movedChip = await p.evaluate(() => document.activeElement.classList.contains('chip'));
    await p.locator('#view .mk').first().focus();
    const firstLabel = await p.evaluate(() => document.activeElement.getAttribute('aria-label'));
    await p.keyboard.press('ArrowRight');
    const secondLabel = await p.evaluate(() => document.activeElement.getAttribute('aria-label'));
    await p.keyboard.press('f'); await p.waitForTimeout(80);
    const searchFocused = await p.evaluate(() => document.activeElement.id === 'field-search');
    return { ok: movedChip && firstLabel !== secondLabel && searchFocused, detail: `keyboard chip nav=${movedChip}, mark ArrowRight="${firstLabel}"->"${secondLabel}", F->search=${searchFocused}` };
  },

  // ---- VIEWS (VW01 - VW14) ----
  async VW01(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await drag(p, '.chip[data-field="region"]', '#filters-shelf');
    const dlgOpen = await p.locator('#work-modal[data-modal="filter"]').isVisible();
    await p.locator('.wtab', { hasText: 'Condition' }).click(); await p.waitForTimeout(100);
    await p.selectOption('#flt-cond-m', 'life_expectancy');
    await p.selectOption('#flt-cond-agg', 'mean');
    await p.selectOption('#flt-cond-op', '>=');
    await p.fill('#flt-cond-val', '70');
    await p.click('#flt-apply'); await p.waitForTimeout(200);
    const pillOnShelf = await p.locator('#filters-shelf .pill.kind-filter').count() >= 1;
    const narrowed = await p.locator('#view rect.mk').count() < 4;
    return { ok: dlgOpen && pillOnShelf && narrowed, detail: `drag to Filters shelf opened 4-tab dialog, condition pill added, bars narrowed (${narrowed})` };
  },
  async VW02(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'country', y: 'population' }, true)); await p.waitForTimeout(150);
    await p.evaluate(() => SUITE_WORK.toggleQuickFilter('region')); await p.waitForTimeout(150);
    const qfVis = await p.locator('.qf-ctrl[data-qf="region"]').isVisible();
    await p.selectOption('.qf-ctrl[data-qf="region"] select', 'Europe'); await p.waitForTimeout(200);
    const onlyEu = await p.evaluate(() => SUITE_APP.last().rows.length > 0 && SUITE_APP.last().rows.every(r => r.region === 'Europe'));
    return { ok: qfVis && onlyEu, detail: `quick filter control on stage filtered to Europe (${onlyEu})` };
  },
  async VW03(p) {
    await openSuite(p, 'ds=world&viz=bubble&look=desk');
    const hasScrub = await p.locator('#scrub').isVisible();
    const hasPages = await p.locator('#pages-shelf .pill').count() === 1;
    const yrBefore = await p.locator('#yrl').textContent();
    await p.evaluate(() => { const r = document.getElementById('yr'); r.value = '0'; r.dispatchEvent(new Event('input')); }); await p.waitForTimeout(150);
    const yrAfter = await p.locator('#yrl').textContent();
    return { ok: hasScrub && hasPages && yrBefore !== yrAfter, detail: `Pages shelf + scrubber stepped ${yrBefore} -> ${yrAfter}` };
  },
  async VW04(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'population' }, true)); await p.waitForTimeout(150);
    await p.evaluate(() => SUITE_WORK.openTableCalcModal()); await p.waitForTimeout(120);
    await p.locator('[data-tcalc="pct_total"]').click(); await p.waitForTimeout(200);
    const pctOk = await p.evaluate(() => {
      const vals = [].slice.call(document.querySelectorAll('#view rect.mk')).map(n => n.__info.v);
      const sum = vals.reduce((a, b) => a + b, 0);
      return Math.abs(sum - 100) < 0.2 && !!document.querySelector('.tc-badge');
    });
    return { ok: pctOk, detail: `in-place Percent of Total table calc sums to 100% with Δ badge (${pctOk})` };
  },
  async VW05(p) {
    await openSuite(p, 'ds=world&viz=scatter&look=desk');
    await p.evaluate(() => { SUITE_ACTIONS.DO.refavg({}); SUITE_ACTIONS.DO.trend({}); SUITE_ACTIONS.DO.cluster({}); }); await p.waitForTimeout(200);
    const ovOk = await p.evaluate(() => document.querySelectorAll('#view .ovline').length === 1 && document.querySelectorAll('#view .ovtrend').length === 1 && document.querySelectorAll('#view .ovcent').length === 3);
    return { ok: ovOk, detail: `average line + trend line + 3 clusters rendered on view (${ovOk})` };
  },
  async VW06(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'population' }, true)); await p.waitForTimeout(150);
    const firstByPop = await p.evaluate(() => document.querySelector('#view rect.mk').__info.filt[1]);
    await p.evaluate(() => SUITE_WORK.openSortFieldModal()); await p.waitForTimeout(120);
    await p.selectOption('#sort-field', 'life_expectancy');
    await p.selectOption('#sort-dir', 'desc');
    await p.click('#sort-save'); await p.waitForTimeout(200);
    const firstByLife = await p.evaluate(() => document.querySelector('#view rect.mk').__info.filt[1]);
    return { ok: firstByPop === 'Asia' && firstByLife === 'Europe', detail: `sort by population -> ${firstByPop}; sort by life_expectancy -> ${firstByLife}` };
  },
  async VW07(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'gdp_per_person' }, true)); await p.waitForTimeout(150);
    await p.evaluate(() => SUITE_WORK.openFormatModal()); await p.waitForTimeout(120);
    await p.selectOption('#fmt-num', 'currency');
    await p.fill('#fmt-ytitle', 'GDP ($)');
    await p.selectOption('#fmt-palette', 'okabe');
    await p.click('#fmt-save'); await p.waitForTimeout(200);
    const okF = await p.evaluate(() => {
      const txt = document.getElementById('view').textContent;
      const fill = document.querySelector('#view rect.mk').getAttribute('fill');
      return txt.includes('GDP ($)') && /\$[0-9,]+/.test(txt) && fill === '#E69F00';
    });
    return { ok: okF, detail: `custom currency format, Y title "GDP ($)", and Okabe-Ito palette applied (${okF})` };
  },
  async VW08(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'population' }, true)); await p.waitForTimeout(150);
    await p.evaluate(() => SUITE_WORK.openTooltipModal()); await p.waitForTimeout(120);
    await p.fill('#tip-tpl', 'CUSTOM-TIP <mark> | <value> | <rank>');
    await p.click('#tip-save'); await p.waitForTimeout(150);
    await p.locator('#view rect.mk').first().hover({ force: true }); await p.waitForTimeout(150);
    const tipText = await p.locator('#tip').innerText();
    return { ok: /CUSTOM-TIP Asia/.test(tipText) && /1 of 4/.test(tipText), detail: `custom tooltip rendered: "${tipText.trim()}"` };
  },
  async VW09(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_APP.setViz('bar', { x: 'region', y: 'population' }, true)); await p.waitForTimeout(150);
    await p.click('#btn-add-sheet'); await p.waitForTimeout(200);
    const tabCnt = await p.locator('#sheetbar .stab:not(.add)').count();
    await p.click('#btn-add-dash'); await p.waitForTimeout(300);
    const tiles = await p.locator('.dash-tile').count();
    // Click a mark in Tile 1 to cross-filter Tile 2
    const t2Before = await p.locator('.dash-tile').nth(1).locator('.mk').count();
    await p.locator('.dash-tile').first().locator('.mk').first().click({ force: true }); await p.waitForTimeout(200);
    const cfBadge = await p.locator('.dash-cf').isVisible();
    const t2After = await p.locator('.dash-tile').nth(1).locator('.mk').count();
    return { ok: tabCnt >= 2 && tiles >= 2 && cfBadge && t2After <= t2Before, detail: `${tabCnt} sheets, ${tiles} dashboard tiles, cross-filter badge=${cfBadge} (tile 2 marks ${t2Before}->${t2After})` };
  },
  async VW10(p) {
    await openSuite(p, 'ds=tree&viz=sunburst&look=desk');
    await p.locator('#view path.mk').first().dispatchEvent('click'); await p.waitForTimeout(150);
    await p.locator('.ctx .citem', { hasText: 'Drill into' }).click(); await p.waitForTimeout(200);
    const crumbVis = await p.locator('#drillbar .crumb-b').count() >= 2;
    await p.locator('#drillbar .crumb-b', { hasText: 'All' }).click(); await p.waitForTimeout(200);
    const backOk = await p.evaluate(() => SUITE_APP.st.filters.length === 0);
    return { ok: crumbVis && backOk, detail: `drill breadcrumb appeared (${crumbVis}) and clicking All returned to root (${backOk})` };
  },
  async VW11(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.evaluate(() => SUITE_WORK.openFilterDialog('country')); await p.waitForTimeout(120);
    await p.locator('.wtab', { hasText: 'Top' }).click(); await p.waitForTimeout(100);
    await p.fill('#flt-top-n', '2');
    await p.selectOption('#flt-top-m', 'population');
    await p.selectOption('#flt-top-part', 'region');
    await p.click('#flt-apply'); await p.waitForTimeout(200);
    const perGroupOk = await p.evaluate(() => {
      const rs = SUITE_APP.last().rows;
      const byReg = {}; rs.forEach(r => { byReg[r.region] = byReg[r.region] || new Set(); byReg[r.region].add(r.country); });
      const regs = Object.keys(byReg);
      return regs.length === 4 && regs.every(g => byReg[g].size === 2);
    });
    return { ok: perGroupOk, detail: `Top 2 countries per region across all 4 regions (${perGroupOk})` };
  },
  async VW12(p) {
    await openSuite(p, 'ds=world&viz=table&look=desk');
    await p.evaluate(() => SUITE_WORK.openTableBreaksModal()); await p.waitForTimeout(120);
    await p.selectOption('#brk-field', 'region');
    await p.click('#brk-save'); await p.waitForTimeout(200);
    const secCnt = await p.locator('#view .tbl-sec').count();
    const subCnt = await p.locator('#view .tbl-sub').count();
    const grandCnt = await p.locator('#view .tbl-grand').count();
    return { ok: secCnt >= 2 && subCnt >= 2 && grandCnt === 1, detail: `table rendered ${secCnt} section breaks, ${subCnt} subtotals, ${grandCnt} grand total` };
  },
  async VW13(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    await p.click('#btn-add-sheet'); await p.waitForTimeout(150);
    await p.evaluate(() => SUITE_WORK.openSaveModal()); await p.waitForTimeout(150);
    const shareUrl = await p.locator('#wb-url').inputValue();
    await p.click('#wb-save'); await p.waitForTimeout(100);
    // Open share URL in a fresh page to prove full workbook restore
    const p2 = await p.context().newPage();
    await p2.goto(shareUrl); await p2.waitForTimeout(350);
    const restoredTabs = await p2.locator('#sheetbar .stab:not(.add)').count();
    await p2.close();
    return { ok: shareUrl.includes('#wb=') && restoredTabs >= 2, detail: `saved workbook + share URL reopened ${restoredTabs} sheets cleanly` };
  },
  async VW14(p) {
    await openSuite(p, 'ds=world&viz=bar&look=desk');
    const sizes = {};
    for (const kind of ['csv', 'svg', 'png', 'pdf', 'pptx']) {
      const res = await p.evaluate(k => SUITE_WORK.runExport(k).then(x => ({ size: x.size, type: x.type, filename: x.filename })), kind);
      sizes[kind] = res.size;
    }
    // Check magic bytes of PDF and PPTX (ZIP)
    const magicOk = await p.evaluate(async () => {
      const pdfR = await SUITE_WORK.runExport('pdf');
      const pdfHead = new TextDecoder().decode(new Uint8Array(await pdfR.blob.slice(0, 8).arrayBuffer()));
      const pptR = await SUITE_WORK.runExport('pptx');
      const zipHead = new Uint8Array(await pptR.blob.slice(0, 4).arrayBuffer());
      return pdfHead.startsWith('%PDF-1.4') && zipHead[0] === 0x50 && zipHead[1] === 0x4B;
    });
    const allPos = Object.values(sizes).every(v => v > 100);
    return { ok: allPos && magicOk, detail: `sizes=${JSON.stringify(sizes)}, valid PDF & PPTX magic=${magicOk}` };
  }
};

(async () => {
  const req = process.argv.slice(2).map(s => s.toUpperCase());
  const ids = req.length ? req : Object.keys(PROBES);
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const pageErrs = [];
  page.on('pageerror', e => pageErrs.push(e.message));

  let pass = 0, fail = 0;
  const results = {};
  for (const id of ids) {
    if (!PROBES[id]) { console.log(`FAIL ${id} unknown probe id`); fail++; continue; }
    const errStart = pageErrs.length;
    try {
      const r = await PROBES[id](page);
      const newErrs = pageErrs.slice(errStart);
      const ok = !!(r && r.ok) && newErrs.length === 0;
      results[id] = { pass: ok, detail: r.detail, errors: newErrs };
      console.log(`${ok ? 'PASS' : 'FAIL'} ${id}: ${r.detail}${newErrs.length ? ' [PAGEERROR: ' + newErrs.join('; ') + ']' : ''}`);
      if (ok) pass++; else fail++;
    } catch (e) {
      results[id] = { pass: false, detail: e.message };
      console.log(`FAIL ${id}: ${e.message}`);
      fail++;
    }
  }
  await browser.close();
  console.log(`\nRESULT: ${pass}/${ids.length} passed (${fail} failed, ${pageErrs.length} page errors)`);
  if (!req.length) {
    const outPath = path.join(__dirname, 'results', 'suite_parity_results.json');
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, JSON.stringify({ runAt: new Date().toISOString(), pass, total: ids.length, results }, null, 2));
  }
  process.exit(fail);
})();
