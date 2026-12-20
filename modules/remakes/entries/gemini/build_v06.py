#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build Gemini's blind remake of V06: Cedar Valley Population Health Dashboard (Full Semantic Layer + Viz-Making UX)."""
import csv, json, os
from shared_ui import wrap_html

def build_v06(repo_root, out_dir, ideas_by_id, options_rows, gpu_effects=None):
    dpath = os.path.join(repo_root, 'semantic-layer', 'ux', 'suite', 'data', 'cv-pop-health.csv')
    raw_rows = list(csv.DictReader(open(dpath, encoding='utf-8')))

    rows = []
    for r in raw_rows:
        rows.append({
            'year': int(r['year']),
            'product_label': r['product_label'],
            'county_label': r['county_label'],
            'rural': 'Rural' if r['rural'] == '1' else 'Urban',
            'rural_num': int(r['rural']),
            'deprivation': int(r['deprivation']),
            'dep_band': 'Dep ' + r['deprivation'] + (' (Least)' if r['deprivation']=='1' else ' (Most)' if r['deprivation']=='5' else ''),
            'age_band': r['age_band'],
            'rows': int(r['rows']),
            'months': int(r['months']),
            'allowed': round(float(r['allowed']), 2),
            'rx_allowed': round(float(r['rx_allowed']), 2),
            'pcp_visits': int(r['pcp_visits']),
            'ed_visits': int(r['ed_visits']),
            'admits': int(r['admits']),
            'readmits': int(r['readmits']),
            'wellness_visit': int(r['wellness_visit']),
            'has_diabetes': int(r['has_diabetes']),
            'a1c_tests': int(r['a1c_tests']),
            'conditions': int(r['conditions']),
        })

    # Pull actual semantic metadata & notes from semantic-layer/ux/suite/rows/
    notes_p = os.path.join(repo_root, 'semantic-layer', 'ux', 'suite', 'rows', 'notes-examples.csv')
    cv_notes = [r for r in csv.DictReader(open(notes_p, encoding='utf-8')) if r['dataset'] == 'cv-pop-health']
    note_by_target = {}
    for n in cv_notes:
        note_by_target.setdefault(n['target'], []).append(f"[{n['kind']}] {n['text']}")

    semantics = [
        {"field":"county_label","label":"County","role":"dim","unit":"","grain":"member-year","additivity":"categorical","expr":"dim_county.county_label","sensitivity":"synthetic","source":"semantic-layer/ux/suite/rows/edges-examples.csv · fact_member_year -> dim_county","meaning":"Seven invented Cedar Valley counties spanning Deprivation 1 (Willow) to 5 (Pine Hollow).","caveat":" ".join(note_by_target.get('county_label', [])) or "Joined on member's county at year end."},
        {"field":"product_label","label":"Product (Line of Business)","role":"dim","unit":"","grain":"member-year","additivity":"categorical","expr":"dim_product.product_label","sensitivity":"synthetic","source":"semantic-layer/ux/suite/rows/edges-examples.csv · fact_member_year -> dim_product","meaning":"Commercial, Medicaid, or Medicare Advantage coverage line.","caveat":" ".join(note_by_target.get('allowed', [])) or "Medicare Advantage runs ~3x Commercial; compare within product or age-adjust."},
        {"field":"rural","label":"Rural vs. Urban","role":"dim","unit":"","grain":"county","additivity":"categorical","expr":"dim_county.rural","sensitivity":"synthetic","source":"data/examples/cedar-valley/spec · dim_county.rural","meaning":"Rural counties: Sage Flats (Dep 3), Juniper (Dep 4), Pine Hollow (Dep 5). Urban: Willow, Cedar, Ash, Riverbend.","caveat":"Rural counties overlap strongly with higher deprivation scores."},
        {"field":"deprivation","label":"Deprivation Score (1-5)","role":"dim","unit":"score","grain":"county","additivity":"ordinal","expr":"dim_county.deprivation","sensitivity":"synthetic","source":"semantic-layer/ux/suite/rows/fields-examples.csv · cv-pop-health.deprivation","meaning":"Area socioeconomic deprivation index from 1 (least deprived) to 5 (most deprived).","caveat":" ".join(note_by_target.get('deprivation', [])) or "Built-in equity story: higher deprivation lifts ED use and lowers preventive testing."},
        {"field":"age_band","label":"Age Band","role":"dim","unit":"years","grain":"member-year","additivity":"ordinal","expr":"fact_eligibility.age_band (last enrolled month)","sensitivity":"synthetic","source":"semantic-layer/ux/suite/rows/fields-examples.csv · cv-pop-health.age_band","meaning":"Eight clinical age strata (0-4 through 85+), used as the standardization basis for Direct Age-Adjustment.","caveat":" ".join(note_by_target.get('age_band', [])) or "Age band in the member's last enrolled month of the year."},
        {"field":"year","label":"Calendar Year","role":"time","unit":"year","grain":"year","additivity":"ordinal","expr":"fact_eligibility.year","sensitivity":"synthetic","source":"semantic-layer/ux/suite/rows/fields-examples.csv · cv-pop-health.year","meaning":"Plan year (2024 or 2025) for year-over-year slopegraph comparison.","caveat":"Always check member-month denominator changes between years."},
        {"field":"pmpm","label":"Medical Allowed PMPM","role":"measure","unit":"USD / member-mo","grain":"derived ratio","additivity":"non-additive (ratio of sums)","expr":"sum(allowed) / sum(months)","sensitivity":"internal (synthetic)","source":"data/examples/cedar-valley/layer/fields.csv · pmpm","meaning":"Medical allowed dollars per member per month (computed strictly from summed numerator & denominator).","caveat":" ".join(note_by_target.get('allowed', []))},
        {"field":"rx_pmpm","label":"Pharmacy Allowed PMPM","role":"measure","unit":"USD / member-mo","grain":"derived ratio","additivity":"non-additive (ratio of sums)","expr":"sum(rx_allowed) / sum(months)","sensitivity":"internal (synthetic)","source":"semantic-layer/ux/suite/data/cv-pop-health.csv · rx_allowed / months","meaning":"Outpatient pharmacy allowed spend per member per month.","caveat":"Specialty drug tiers drive steep age-band gradients."},
        {"field":"ed_1000","label":"ED Visits per 1,000 MY","role":"measure","unit":"per 1,000 MY","grain":"derived rate","additivity":"non-additive (ratio of sums)","expr":"sum(ed_visits) / sum(months) * 12000","sensitivity":"internal (synthetic)","source":"semantic-layer/ux/suite/rows/notes-examples.csv · ed_visits","meaning":"Annualized Emergency Department visits per 1,000 member-years.","caveat":" ".join(note_by_target.get('ed_visits', []))},
        {"field":"admits_1000","label":"Hospital Admits per 1,000 MY","role":"measure","unit":"per 1,000 MY","grain":"derived rate","additivity":"non-additive (ratio of sums)","expr":"sum(admits) / sum(months) * 12000","sensitivity":"internal (synthetic)","source":"semantic-layer/ux/suite/data/cv-pop-health.csv · admits / months","meaning":"Annualized inpatient admissions per 1,000 member-years.","caveat":"Sensitive to 65+ Medicare Advantage age structure; try Direct Age-Adjustment."},
        {"field":"pcp_1000","label":"PCP Visits per 1,000 MY","role":"measure","unit":"per 1,000 MY","grain":"derived rate","additivity":"non-additive (ratio of sums)","expr":"sum(pcp_visits) / sum(months) * 12000","sensitivity":"internal (synthetic)","source":"semantic-layer/ux/suite/data/cv-pop-health.csv · pcp_visits / months","meaning":"Annualized primary care office visits per 1,000 member-years.","caveat":"Compare alongside ED/1,000 to spot primary-care access gaps."},
        {"field":"readmit_pct","label":"30-Day Readmission Rate","role":"measure","unit":"% of admits","grain":"derived ratio","additivity":"non-additive (ratio of sums)","expr":"sum(readmits) / sum(admits) * 100","sensitivity":"internal (synthetic)","source":"semantic-layer/ux/suite/rows/notes-examples.csv · readmits","meaning":"Share of hospital stays followed by another admission within 30 days.","caveat":" ".join(note_by_target.get('readmits', []))},
        {"field":"wellness_pct","label":"Annual Wellness Visit Rate","role":"measure","unit":"% of members","grain":"derived ratio","additivity":"non-additive (ratio of sums)","expr":"sum(wellness_visit) / sum(rows) * 100","sensitivity":"internal (synthetic)","source":"semantic-layer/ux/suite/data/cv-pop-health.csv · wellness_visit / rows","meaning":"Percentage of enrolled members completing at least one preventive wellness visit.","caveat":"Higher is better; drops steadily with area deprivation."},
        {"field":"a1c_rate","label":"HbA1c Tests per Diabetic Member","role":"measure","unit":"tests / diabetic","grain":"derived ratio","additivity":"non-additive (ratio of sums)","expr":"sum(a1c_tests) / sum(has_diabetes)","sensitivity":"internal (synthetic)","source":"semantic-layer/ux/suite/data/cv-pop-health.csv · a1c_tests / has_diabetes","meaning":"Average annual HbA1c lab tests completed per diabetic member (clinical monitoring intensity).","caveat":"Small-N cells (<5 diabetic members) should be read alongside denominator size."},
        {"field":"months","label":"Member-Months (Denominator)","role":"measure","unit":"member-months","grain":"member-year","additivity":"additive","expr":"sum(months)","sensitivity":"internal (synthetic)","source":"semantic-layer/ux/suite/rows/measures-examples.csv · member_months","meaning":"Total months of plan eligibility — the mandatory denominator of every PMPM and per-1,000 rate.","caveat":" ".join(note_by_target.get('months', []))},
    ]

    v06_opts = []
    for r in options_rows:
        if r['piece'] == 'v06-cedar-valley-pop-health':
            idea = ideas_by_id.get(r['idea_id'], {})
            kind = 'look' if r['option_id'].endswith('_ux_look') else 'sound' if r['option_id'].endswith('_sound') else 'mode' if r['option_id']=='v06_chart_mode' else 'toggle'
            v06_opts.append({
                'option_id': r['option_id'], 'label': r['label'],
                'what_it_changes': r['what_it_changes'], 'default': r['default'],
                'idea_id': r['idea_id'], 'credit': idea.get('credit', ''), 'kind': kind
            })

    payload = {
        'rows': rows,
        'semantics': semantics,
        'options': v06_opts,
        'gpuEffects': gpu_effects or {},
    }

    extra_css = r"""
.lens-bar {
  display:flex; align-items:center; gap:8px; flex-wrap:wrap;
  padding:7px 12px; border-bottom:1px solid var(--line); background:var(--bg-soft);
}
.ft-note { margin-left:auto; font-size:11.5px; color:var(--ink-2); }
.ft-note b { color:var(--acc); }
.v06-gpu-stage { position:relative; flex:1; min-height:260px; display:flex; flex-direction:column; overflow:hidden; }
#v06GpuCanvas { position:absolute; inset:0; width:100%; height:100%; z-index:1; pointer-events:none; opacity:0.88; }
.svg-stage { flex:1; min-height:260px; position:relative; overflow:auto; padding:10px 14px; z-index:2; background:transparent; }
.svg-stage svg { width:100%; height:100%; min-height:320px; display:block; }
.county-grid {
  display:grid; grid-template-columns:repeat(3, minmax(150px, 1fr)); gap:12px;
  max-width:780px; margin:16px auto;
}
.ctile {
  border:2px solid var(--line); border-radius:var(--r-lg); padding:14px;
  background:var(--bg-elev); display:flex; flex-direction:column; gap:6px;
  cursor:pointer; transition:transform 160ms var(--spring), box-shadow 160ms var(--ease);
}
.ctile:hover { transform:translateY(-3px); box-shadow:var(--shadow-md); }
.ctile .ct-top { display:flex; justify-content:space-between; align-items:center; gap:6px; }
.ctile .ct-name { font-weight:800; font-size:14px; }
.ctile .ct-val { font-size:22px; font-weight:900; font-variant-numeric:tabular-nums; }
.ctile .ct-badges { display:flex; gap:5px; flex-wrap:wrap; font-size:10.5px; font-weight:700; }
.ct-pill { padding:2px 6px; border-radius:4px; background:var(--bg-soft); border:1px solid var(--line); color:var(--ink-2); }
"""

    stage_html = r"""
<div class="kpi-strip" id="kpiStrip"></div>
<div class="viz-wrap">
  <div class="guard-banner" id="guardBanner">
    <span><b>Semantic Case-Mix Guardrail:</b> <span id="guardText"></span></span>
    <button type="button" id="btnQuickAge" class="btn primary" style="margin-left:auto;">Enable Direct Age-Adjustment</button>
  </div>
  <div class="viz-card">
    <div class="lens-bar">
      <div class="seg" role="group" aria-label="FT Visual Vocabulary Chart Modes">
        <button type="button" data-mode="dumbbell" class="on">Equity Dumbbell</button>
        <button type="button" data-mode="slope">2024→2025 Slope</button>
        <button type="button" data-mode="quadrant">Cost vs Quality</button>
        <button type="button" data-mode="bars">Ranked Bars</button>
        <button type="button" data-mode="map">County Tile Map</button>
      </div>
      <span class="ft-note" id="ftNote"></span>
    </div>
    <div class="v06-gpu-stage" id="v06GpuWrap">
      <canvas id="v06GpuCanvas" aria-hidden="true"></canvas>
      <div class="svg-stage" id="vizStage"></div>
    </div>
  </div>
</div>
"""

    hud_html = r"""
<div class="hud-bar" id="hudBar">
  <button type="button" class="hud-chip" data-hud-shelf="group"><span class="slot-k">Group</span><b id="hudGroupVal">County</b></button>
  <button type="button" class="hud-chip" data-hud-shelf="measure"><span class="slot-k">Measure</span><b id="hudMeasureVal">ED / 1,000</b></button>
  <button type="button" class="hud-chip" data-hud-shelf="split"><span class="slot-k">Compare</span><b id="hudSplitVal">2024 vs 2025</b></button>
  <button type="button" class="hud-chip" data-hud-shelf="product"><span class="slot-k">Product</span><b id="hudProdVal">All</b></button>
  <button type="button" class="hud-chip" id="hudOptBtn"><span class="slot-k">Ideas</span><b>Options</b></button>
</div>
"""

    script_body = f"const DATA = {json.dumps(payload, separators=(',',':'))};\n" + r"""
(function(){
  'use strict';
  const esc = GeminiUX.esc;
  const getCss = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim() || '#2563eb';
  const AGE_ORDER = ['0-4','5-17','18-34','35-49','50-64','65-74','75-84','85+'];

  const MEASURES = {
    ed_1000:     { lbl:'ED Visits / 1,000 MY', short:'ED / 1,000', unit:'/1k', lowerBetter:true, fmt:v=>v.toFixed(1), calc:s=>s.months?s.ed_visits/s.months*12000:0 },
    pmpm:        { lbl:'Medical Allowed PMPM', short:'PMPM ($)', unit:'$', lowerBetter:true, fmt:v=>'$'+v.toFixed(0), calc:s=>s.months?s.allowed/s.months:0 },
    rx_pmpm:     { lbl:'Pharmacy Allowed PMPM', short:'Rx PMPM', unit:'$', lowerBetter:true, fmt:v=>'$'+v.toFixed(0), calc:s=>s.months?s.rx_allowed/s.months:0 },
    admits_1000: { lbl:'Hospital Admits / 1,000 MY', short:'Admits / 1k', unit:'/1k', lowerBetter:true, fmt:v=>v.toFixed(1), calc:s=>s.months?s.admits/s.months*12000:0 },
    pcp_1000:    { lbl:'PCP Visits / 1,000 MY', short:'PCP / 1k', unit:'/1k', lowerBetter:false, fmt:v=>v.toFixed(0), calc:s=>s.months?s.pcp_visits/s.months*12000:0 },
    readmit_pct: { lbl:'30-Day Readmission Rate', short:'Readmit %', unit:'%', lowerBetter:true, fmt:v=>v.toFixed(1)+'%', calc:s=>s.admits?s.readmits/s.admits*100:0 },
    wellness_pct:{ lbl:'Annual Wellness Visit %', short:'Wellness %', unit:'%', lowerBetter:false, fmt:v=>v.toFixed(1)+'%', calc:s=>s.rows?s.wellness_visit/s.rows*100:0 },
    a1c_rate:    { lbl:'HbA1c Tests / Diabetic', short:'HbA1c / Diab', unit:'tests', lowerBetter:false, fmt:v=>v.toFixed(2), calc:s=>s.has_diabetes?s.a1c_tests/s.has_diabetes:0 }
  };
  const M_KEYS = Object.keys(MEASURES);
  const GROUPS = [
    { id:'county_label', lbl:'County (7)' },
    { id:'product_label', lbl:'Product (3)' },
    { id:'dep_band', lbl:'Deprivation (1-5)' },
    { id:'rural', lbl:'Rural vs Urban' },
    { id:'age_band', lbl:'Age Band (8)' }
  ];
  const SPLITS = [
    { id:'year', lbl:'2024 vs 2025', a:r=>r.year===2024, b:r=>r.year===2025, aLbl:'2024', bLbl:'2025' },
    { id:'rural', lbl:'Urban vs Rural', a:r=>r.rural==='Urban', b:r=>r.rural==='Rural', aLbl:'Urban', bLbl:'Rural' },
    { id:'dep', lbl:'Least (1-2) vs Most Deprived (4-5)', a:r=>r.deprivation<=2, b:r=>r.deprivation>=4, aLbl:'Dep 1-2', bLbl:'Dep 4-5' }
  ];
  const FT_NOTES = {
    dumbbell: '<b>FT Vocabulary · Deviation / Equity Gap:</b> Datawrapper dumbbell arrow connects two groups directly without grouped-bar clutter.',
    slope: '<b>FT Vocabulary · Change Over Time:</b> Tufte slopegraph compares 2024 vs 2025 value and rank simultaneously.',
    quadrant: '<b>FT Vocabulary · Correlation:</b> Plots Allowed PMPM against selected clinical measure, sized by member-months.',
    bars: '<b>FT Vocabulary · Ranking:</b> Ordered magnitude bars paired with explicit denominator badges.',
    map: '<b>FT Vocabulary · Spatial Tile Grid:</b> Equal-footing Cedar Valley county cartogram with Rural & Deprivation icons.'
  };

  // Standard population age-band weights (overall Cedar Valley member-months)
  const STD_AGE_W = {};
  const totMAll = DATA.rows.reduce((s,r)=>s+r.months, 0) || 1;
  AGE_ORDER.forEach(ab => {
    STD_AGE_W[ab] = DATA.rows.filter(r=>r.age_band===ab).reduce((s,r)=>s+r.months, 0) / totMAll;
  });

  function sumRows(list){
    const s = { rows:0, months:0, allowed:0, rx_allowed:0, pcp_visits:0, ed_visits:0, admits:0, readmits:0, wellness_visit:0, has_diabetes:0, a1c_tests:0, conditions:0 };
    list.forEach(r => { for (const k in s) s[k] += r[k]; });
    return s;
  }

  function computeMetric(list, mKey, ageAdjust){
    const m = MEASURES[mKey];
    if (!ageAdjust || mKey === 'readmit_pct' || mKey === 'a1c_rate') return m.calc(sumRows(list));
    // Direct age-standardization over age bands present in `list`
    let num = 0, wSum = 0;
    AGE_ORDER.forEach(ab => {
      const sub = list.filter(r => r.age_band === ab);
      if (!sub.length) return;
      const w = STD_AGE_W[ab] || 0;
      num += m.calc(sumRows(sub)) * w;
      wSum += w;
    });
    return wSum > 0 ? num / wSum : m.calc(sumRows(list));
  }

  const st = {
    mode: 'dumbbell',
    groupBy: 'county_label',
    measure: 'ed_1000',
    splitBy: 'year',
    productFilter: 'ALL',
    yearFilter: 'ALL',
    activeStory: 's1',
  };

  const STORIES = [
    { id:'s1', title:'1. The Deprivation Equity Gap (ED/1,000)', desc:'Compares 2024→2025 ED utilization across all 7 counties from Willow (Dep 1) to Pine Hollow (Dep 5).', apply(){ st.mode='dumbbell'; st.groupBy='county_label'; st.measure='ed_1000'; st.splitBy='year'; st.productFilter='ALL'; st.yearFilter='ALL'; shell.setOpt('v06_age_adjust', false); } },
    { id:'s2', title:'2. Unmasking Age Confounding (MA vs Commercial)', desc:'Turns ON Direct Age-Standardization to show how much of the Medicare Advantage cost gap is age mix vs true utilization.', apply(){ st.mode='bars'; st.groupBy='product_label'; st.measure='pmpm'; st.productFilter='ALL'; st.yearFilter='2025'; shell.setOpt('v06_age_adjust', true); } },
    { id:'s3', title:'3. Rural vs Urban Disparities by Product', desc:'Dumbbell equity arrows contrasting Rural vs Urban outcomes within Commercial, Medicaid & MA.', apply(){ st.mode='dumbbell'; st.groupBy='product_label'; st.measure='wellness_pct'; st.splitBy='rural'; st.productFilter='ALL'; st.yearFilter='ALL'; } },
    { id:'s4', title:'4. County Spatial Tile-Grid Atlas', desc:'Spatial tile map of all 7 Cedar Valley counties sized by member-months with rural/deprivation badges.', apply(){ st.mode='map'; st.groupBy='county_label'; st.measure='ed_1000'; st.productFilter='ALL'; st.yearFilter='2025'; } }
  ];

  function filteredRows(){
    return DATA.rows.filter(r => {
      if (st.productFilter !== 'ALL' && r.product_label !== st.productFilter) return false;
      if (st.yearFilter !== 'ALL' && String(r.year) !== String(st.yearFilter)) return false;
      return true;
    });
  }

  const defaultOpts = {};
  DATA.options.forEach(o => { if (o.kind === 'toggle') defaultOpts[o.option_id] = o.default === '1'; });

  const shell = GeminiUX.createShell({
    defaultOpts,
    optionsMeta: DATA.options,
    semantics: DATA.semantics,
    provenanceTitle: 'Cedar Valley Synthetic Health Plan (P50)',
    provenanceHtml: `<p><b>100% Synthetic Plan Data:</b> Cedar Valley (190 aggregated rows across 2024–2025, 7 counties, 3 products, 8 age bands) is invented by Team DERPY from rows in <code>data/examples/cedar-valley/spec</code> (<code>docs/33-how-we-make-synthetic-data.md</code>).</p>
      <p><b>Denominator Integrity:</b> Every PMPM, per-1,000, readmission %, and HbA1c rate is recomputed strictly from summed numerators and member-month / admit / diabetic denominators — never by averaging pre-computed rates.</p>`,
    bindableShelves: [
      { id:'group', label:'Group By', roles:['dim'] },
      { id:'measure', label:'Primary Measure', roles:['measure'] }
    ],
    onBindShelf(shelfId, field){
      if (shelfId === 'group' && GROUPS.some(g=>g.id===field || (field==='deprivation' && g.id==='dep_band'))){
        st.groupBy = field === 'deprivation' ? 'dep_band' : field;
      } else if (shelfId === 'measure' && MEASURES[field]){
        st.measure = field;
      }
      refreshAll();
    },
    renderShelves(box){
      const semBy = Object.fromEntries(DATA.semantics.map(s=>[s.field,s]));
      box.innerHTML = `
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">Group By (Dimension)</span><button type="button" class="btn ghost" style="min-height:22px;padding:1px 6px;font-size:11px;" id="inspGrp">Info</button></div>
          <select id="selGrp">${GROUPS.map(g=>`<option value="${g.id}" ${st.groupBy===g.id?'selected':''}>${esc(g.lbl)}</option>`).join('')}</select></div>
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">Primary Measure (Denominator-Safe)</span><button type="button" class="btn ghost" style="min-height:22px;padding:1px 6px;font-size:11px;" id="inspMsr">Info</button></div>
          <select id="selMsr">${M_KEYS.map(k=>`<option value="${k}" ${st.measure===k?'selected':''}>${esc(MEASURES[k].lbl)}</option>`).join('')}</select></div>
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">Dumbbell Compare Split</span></div>
          <select id="selSplit">${SPLITS.map(s=>`<option value="${s.id}" ${st.splitBy===s.id?'selected':''}>${esc(s.lbl)}</option>`).join('')}</select></div>
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">Filters (Product & Year)</span></div>
          <select id="selProd">
            <option value="ALL" ${st.productFilter==='ALL'?'selected':''}>All Products</option>
            <option value="Commercial" ${st.productFilter==='Commercial'?'selected':''}>Commercial</option>
            <option value="Medicaid" ${st.productFilter==='Medicaid'?'selected':''}>Medicaid</option>
            <option value="Medicare Advantage" ${st.productFilter==='Medicare Advantage'?'selected':''}>Medicare Advantage</option>
          </select>
          <select id="selYr">
            <option value="ALL" ${st.yearFilter==='ALL'?'selected':''}>2024 + 2025 Combined</option>
            <option value="2024" ${st.yearFilter==='2024'?'selected':''}>2024 Only</option>
            <option value="2025" ${st.yearFilter==='2025'?'selected':''}>2025 Only</option>
          </select>
        </div>`;
      box.querySelector('#selGrp').addEventListener('change', e => { st.groupBy = e.target.value; refreshAll(); });
      box.querySelector('#selMsr').addEventListener('change', e => { st.measure = e.target.value; refreshAll(); });
      box.querySelector('#selSplit').addEventListener('change', e => { st.splitBy = e.target.value; refreshAll(); });
      box.querySelector('#selProd').addEventListener('change', e => { st.productFilter = e.target.value; refreshAll(); });
      box.querySelector('#selYr').addEventListener('change', e => { st.yearFilter = e.target.value; refreshAll(); });
      box.querySelector('#inspGrp').addEventListener('click', () => { const k = st.groupBy==='dep_band'?'deprivation':st.groupBy; if(semBy[k]) shell.showSemanticModal(semBy[k]); });
      box.querySelector('#inspMsr').addEventListener('click', () => { if(semBy[st.measure]) shell.showSemanticModal(semBy[st.measure]); });
    },
    renderStories(box){
      box.innerHTML = '';
      STORIES.forEach(s => {
        const b = document.createElement('button');
        b.type='button'; b.className='story-card'+(st.activeStory===s.id?' active':'');
        b.innerHTML=`<b>${esc(s.title)}</b><span>${esc(s.desc)}</span>`;
        b.addEventListener('click', () => { st.activeStory=s.id; s.apply(); shell.renderDrawer(); refreshAll(); });
        box.appendChild(b);
      });
    },
    getTableData(){
      const fr = filteredRows();
      const adj = !!shell.state.opts.v06_age_adjust;
      const keys = Array.from(new Set(fr.map(r => r[st.groupBy]))).sort();
      const rows = keys.map(k => {
        const sub = fr.filter(r => r[st.groupBy] === k);
        const s = sumRows(sub);
        return {
          group: k, months: s.months, members: s.rows,
          pmpm: computeMetric(sub, 'pmpm', adj),
          ed_1000: computeMetric(sub, 'ed_1000', adj),
          admits_1000: computeMetric(sub, 'admits_1000', adj),
          readmit_pct: computeMetric(sub, 'readmit_pct', false),
          wellness_pct: computeMetric(sub, 'wellness_pct', adj),
          a1c_rate: computeMetric(sub, 'a1c_rate', false)
        };
      });
      return {
        title: `Cedar Valley Summary by ${st.groupBy} (${adj ? 'Age-Adjusted' : 'Crude'})`,
        columns: [
          { key:'group', label:'Group' },
          { key:'months', label:'Member-Mo', fmt:v=>v.toLocaleString() },
          { key:'pmpm', label:'PMPM', fmt:v=>'$'+v.toFixed(0) },
          { key:'ed_1000', label:'ED / 1k', fmt:v=>v.toFixed(1) },
          { key:'admits_1000', label:'Admits / 1k', fmt:v=>v.toFixed(1) },
          { key:'readmit_pct', label:'Readmit %', fmt:v=>v.toFixed(1)+'%' },
          { key:'wellness_pct', label:'Wellness %', fmt:v=>v.toFixed(1)+'%' },
          { key:'a1c_rate', label:'HbA1c/Diab', fmt:v=>v.toFixed(2) },
        ],
        rows
      };
    },
    onOptChange(){ syncGpuControls(); refreshAll(); },
    onTheme(){ refreshAll(); },
    onCalm(){ refreshAll(); },
    onResize(){ resizeGpu(); refreshAll(); },
    onReset(){
      st.mode='dumbbell'; st.groupBy='county_label'; st.measure='ed_1000'; st.splitBy='year';
      st.productFilter='ALL'; st.yearFilter='ALL';
      DATA.options.forEach(o=>{ if(o.kind==='toggle') shell.state.opts[o.option_id]=o.default==='1'; });
      shell.renderDrawer(); refreshAll();
    },
    onOpenDefaultRadial(){
      const btn = document.querySelector('[data-hud-shelf="measure"]');
      if (btn) openShelfRadial(btn, 'measure');
    }
  });

  function openShelfRadial(anchor, shelf){
    const semBy = Object.fromEntries(DATA.semantics.map(s=>[s.field,s]));
    if (shelf === 'measure'){
      const next = M_KEYS[(M_KEYS.indexOf(st.measure)+1)%M_KEYS.length];
      shell.openRadial(anchor, 'Measure', MEASURES[st.measure].short, [
        { label:'Next: '+MEASURES[next].short, run(){ st.measure=next; refreshAll(); } },
        { label:'ED / 1,000', run(){ st.measure='ed_1000'; refreshAll(); } },
        { label:'Allowed PMPM', run(){ st.measure='pmpm'; refreshAll(); } },
        { label:'Wellness %', run(){ st.measure='wellness_pct'; refreshAll(); } },
        { label:'Age-Adjust', run(){ shell.setOpt('v06_age_adjust', !shell.state.opts.v06_age_adjust); } },
        { label:'Inspect Source', run(){ if(semBy[st.measure]) shell.showSemanticModal(semBy[st.measure]); } }
      ]);
    } else if (shelf === 'group'){
      shell.openRadial(anchor, 'Group By', st.groupBy, [
        { label:'County (7)', run(){ st.groupBy='county_label'; refreshAll(); } },
        { label:'Product (3)', run(){ st.groupBy='product_label'; refreshAll(); } },
        { label:'Deprivation', run(){ st.groupBy='dep_band'; refreshAll(); } },
        { label:'Rural / Urban', run(){ st.groupBy='rural'; refreshAll(); } },
        { label:'Age Band', run(){ st.groupBy='age_band'; refreshAll(); } },
        { label:'Tile Map', run(){ st.mode='map'; refreshAll(); } }
      ]);
    } else if (shelf === 'split'){
      shell.openRadial(anchor, 'Compare', st.splitBy, [
        { label:'2024 vs 2025', run(){ st.splitBy='year'; st.mode='dumbbell'; refreshAll(); } },
        { label:'Urban vs Rural', run(){ st.splitBy='rural'; st.mode='dumbbell'; refreshAll(); } },
        { label:'Dep 1-2 vs 4-5', run(){ st.splitBy='dep'; st.mode='dumbbell'; refreshAll(); } },
        { label:'Slopegraph', run(){ st.mode='slope'; refreshAll(); } },
        { label:'Quadrant', run(){ st.mode='quadrant'; refreshAll(); } },
        { label:'Ranked Bars', run(){ st.mode='bars'; refreshAll(); } }
      ]);
    } else if (shelf === 'product'){
      shell.openRadial(anchor, 'Product Filter', st.productFilter, [
        { label:'All Products', run(){ st.productFilter='ALL'; refreshAll(); } },
        { label:'Commercial', run(){ st.productFilter='Commercial'; refreshAll(); } },
        { label:'Medicaid', run(){ st.productFilter='Medicaid'; refreshAll(); } },
        { label:'Medicare Adv.', run(){ st.productFilter='Medicare Advantage'; refreshAll(); } },
        { label:'2025 Only', run(){ st.yearFilter='2025'; refreshAll(); } },
        { label:'All Years', run(){ st.yearFilter='ALL'; refreshAll(); } }
      ]);
    }
  }
  document.querySelectorAll('[data-hud-shelf]').forEach(btn => btn.addEventListener('click', () => openShelfRadial(btn, btn.dataset.hudShelf)));
  document.getElementById('hudOptBtn').addEventListener('click', () => shell.openModal('Outside-Idea Options', box => { box.id='hudPopBody'; box.dataset.mode='options'; shell.fillOptionsList(box); }));

  document.querySelectorAll('[data-mode]').forEach(b => b.addEventListener('click', () => {
    st.mode = b.dataset.mode; GeminiUX.Sound.chime(3); refreshAll();
  }));
  document.getElementById('btnQuickAge').addEventListener('click', () => shell.setOpt('v06_age_adjust', !shell.state.opts.v06_age_adjust));

  function renderKPIs(fr){
    const adj = !!shell.state.opts.v06_age_adjust;
    const s = sumRows(fr);
    const pmpm = computeMetric(fr, 'pmpm', adj);
    const ed = computeMetric(fr, 'ed_1000', adj);
    const readm = computeMetric(fr, 'readmit_pct', false);
    const well = computeMetric(fr, 'wellness_pct', adj);
    const a1c = computeMetric(fr, 'a1c_rate', false);
    document.getElementById('kpiStrip').innerHTML = `
      <div class="kpi"><span class="k-lbl">Member-Months</span><span class="k-val">${s.months.toLocaleString()}</span><span class="k-sub">${s.rows.toLocaleString()} member-years</span></div>
      <div class="kpi"><span class="k-lbl">${adj?'Age-Adj ':'Crude '}Allowed PMPM</span><span class="k-val">$${pmpm.toFixed(0)}</span><span class="k-sub">Rx $${computeMetric(fr,'rx_pmpm',adj).toFixed(0)} PMPM</span></div>
      <div class="kpi warn"><span class="k-lbl">${adj?'Age-Adj ':'Crude '}ED / 1,000</span><span class="k-val">${ed.toFixed(1)}</span><span class="k-sub">${s.ed_visits.toLocaleString()} total visits</span></div>
      <div class="kpi"><span class="k-lbl">30d Readmit %</span><span class="k-val">${readm.toFixed(1)}%</span><span class="k-sub">${s.readmits} of ${s.admits} stays</span></div>
      <div class="kpi ok"><span class="k-lbl">Wellness & HbA1c</span><span class="k-val">${well.toFixed(1)}%</span><span class="k-sub">${a1c.toFixed(2)} HbA1c tests / diabetic</span></div>`;

    const gb = document.getElementById('guardBanner');
    gb.style.display = shell.state.opts.v06_case_mix_guard ? 'flex' : 'none';
    const bBtn = document.getElementById('btnQuickAge');
    if (adj){
      document.getElementById('guardText').textContent = 'Direct Age-Standardization is ACTIVE (weighted to overall Cedar Valley age structure). Compare rates cleanly across products & counties.';
      bBtn.textContent = 'Switch to Crude Rates'; bBtn.classList.remove('primary');
    } else {
      document.getElementById('guardText').textContent = 'Medicare Advantage runs ~3x Commercial PMPM due to 65+ age mix (notes-examples.csv). Compare within a product or enable Direct Age-Adjustment.';
      bBtn.textContent = 'Enable Direct Age-Adjustment'; bBtn.classList.add('primary');
    }
  }

  // 120,000-Mark WebGL2 Member-Month Cohort Field (PR 684 Desk Bevel / Arcade Prism)
  const v06GpuWrap = document.getElementById('v06GpuWrap');
  const v06GpuCanvas = document.getElementById('v06GpuCanvas');
  let syncGpuControls = () => {};
  const gpu = GeminiGPU.createEngine(v06GpuCanvas, {
    pieceId: 'v06-cedar-valley-pop-health',
    gpuEffects: DATA.gpuEffects,
    onTelemetryUpdate(){ syncGpuControls(); }
  });
  syncGpuControls = GeminiGPU.wireHeaderControls(shell, 'v06_gpu_member_field', 'v06_gpu_arcade', gpu);

  const GPU_BUDGET = (DATA.gpuEffects && DATA.gpuEffects.desk && DATA.gpuEffects.desk.mark_budget) || 120000;
  const gP01 = new Float32Array(GPU_BUDGET * 4);
  const gP23 = new Float32Array(GPU_BUDGET * 4);
  const gCol = new Float32Array(GPU_BUDGET * 4);
  const gMeta = new Float32Array(GPU_BUDGET * 4);
  const gPrevX = new Float32Array(GPU_BUDGET);
  const gPrevY = new Float32Array(GPU_BUDGET);
  const gAng = new Float32Array(GPU_BUDGET);
  const gRad = new Float32Array(GPU_BUDGET);
  const gSpd = new Float32Array(GPU_BUDGET);
  const gSz = new Float32Array(GPU_BUDGET);
  let hasPrev = false;
  (function initNoise(){
    let s = 9001;
    const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    for (let i = 0; i < GPU_BUDGET; i++){
      gAng[i] = rnd();
      gRad[i] = Math.sqrt(rnd());
      gSpd[i] = 0.20 + rnd() * 0.65;
      gSz[i] = 1.55 + rnd() * 1.65;
      gPrevX[i] = 0.5; gPrevY[i] = 0.5;
    }
  })();

  function resizeGpu(){
    if (!gpu.ok) return;
    const r = v06GpuWrap.getBoundingClientRect();
    gpu.resize(Math.max(240, r.width), Math.max(240, r.height));
  }

  function syncCohortGpu(clusters, spots){
    if (!gpu.ok || !clusters.length) return;
    const totW = clusters.reduce((s, c) => s + Math.max(10, c.weight || 100), 0) || 1;
    const isDark = shell.state.theme === 'dark';
    let cursor = 0;
    for (let ci = 0; ci < clusters.length && cursor < GPU_BUDGET; ci++){
      const c = clusters[ci];
      const alloc = ci === clusters.length - 1
        ? (GPU_BUDGET - cursor)
        : Math.max(80, Math.round((Math.max(10, c.weight || 100) / totW) * GPU_BUDGET));
      const rgb = GeminiGPU.parseColorRGB(c.color);
      const rx = c.rx || 0.045, ry = c.ry || 0.025;
      const alpha = isDark ? 0.16 : 0.14;
      for (let k = 0; k < alloc && cursor < GPU_BUDGET; k++, cursor++){
        const i4 = cursor * 4;
        const tx = Math.max(0.02, Math.min(0.98, c.x + (c.spreadX ? ((gAng[cursor] - 0.5) * c.spreadX) : 0)));
        const ty = Math.max(0.04, Math.min(0.96, c.y));
        const ox = hasPrev ? gPrevX[cursor] : tx;
        const oy = hasPrev ? gPrevY[cursor] : ty;
        gPrevX[cursor] = tx; gPrevY[cursor] = ty;
        gP01[i4+0] = ox; gP01[i4+1] = oy;
        gP01[i4+2] = tx; gP01[i4+3] = ty;
        gP23[i4+0] = rx * gRad[cursor]; gP23[i4+1] = ry * gRad[cursor];
        gP23[i4+2] = 0; gP23[i4+3] = 0;
        gCol[i4+0] = rgb[0]; gCol[i4+1] = rgb[1]; gCol[i4+2] = rgb[2]; gCol[i4+3] = alpha;
        gMeta[i4+0] = gAng[cursor];
        gMeta[i4+1] = gSpd[cursor];
        gMeta[i4+2] = gSz[cursor];
        gMeta[i4+3] = c.kind || 0.0;
      }
    }
    hasPrev = true;
    gpu.setHotspots(spots || []);
    gpu.uploadParticles(gP01, gP23, gCol, gMeta, cursor, 1, true);
    syncGpuControls();
  }

  function renderViz(fr){
    const stage = document.getElementById('vizStage');
    const m = MEASURES[st.measure];
    const adj = !!shell.state.opts.v06_age_adjust;
    const sized = !!shell.state.opts.v06_denom_sizing;
    document.querySelectorAll('[data-mode]').forEach(b => b.classList.toggle('on', b.dataset.mode === st.mode));
    document.getElementById('ftNote').innerHTML = FT_NOTES[st.mode] || '';
    document.getElementById('hudGroupVal').textContent = GROUPS.find(g=>g.id===st.groupBy)?.lbl || st.groupBy;
    document.getElementById('hudMeasureVal').textContent = m.short + (adj?' (Adj)':'');
    document.getElementById('hudSplitVal').textContent = SPLITS.find(s=>s.id===st.splitBy)?.lbl || st.splitBy;
    document.getElementById('hudProdVal').textContent = st.productFilter;

    // Special Mode: County Spatial Tile-Grid Cartogram (IDEA-16)
    if (st.mode === 'map'){
      const counties = ['Willow County','Cedar County','Ash County','Riverbend County','Sage Flats County','Juniper County','Pine Hollow County'];
      const items = counties.map(cn => {
        const sub = fr.filter(r => r.county_label === cn);
        const s = sumRows(sub);
        const val = computeMetric(sub, st.measure, adj);
        const meta = sub[0] || { rural:'Urban', deprivation:3 };
        return { cn, val, months: s.months, rural: meta.rural, dep: meta.deprivation, sub };
      });
      const vals = items.map(i=>i.val), minV = Math.min(...vals), maxV = Math.max(...vals);
      stage.innerHTML = `<div style="text-align:center;font-size:12px;color:var(--ink-2);margin-bottom:6px;"><b>Cedar Valley 7-County Spatial Tile Grid</b> · Colored by ${esc(m.lbl)}${adj?' (Age-Adjusted)':''} · Ordered Least -> Most Deprived</div>
        <div class="county-grid">${items.map(it => {
          const t = maxV > minV ? (it.val - minV) / (maxV - minV) : 0.5;
          const badness = m.lowerBetter ? t : (1 - t);
          const border = badness > 0.66 ? 'var(--danger)' : badness > 0.33 ? 'var(--warn)' : 'var(--ok)';
          const bg = badness > 0.66 ? 'var(--danger-soft)' : badness > 0.33 ? 'var(--warn-soft)' : 'var(--ok-soft)';
          return `<div class="ctile" style="border-color:${border};background:${bg};" data-ct="${esc(it.cn)}">
            <div class="ct-top"><span class="ct-name">${esc(it.cn.replace(' County',''))}</span><span class="ct-pill">Dep ${it.dep}/5</span></div>
            <div class="ct-val">${esc(m.fmt(it.val))}</div>
            <div class="ct-badges">
              <span class="ct-pill">${it.rural==='Rural'?'▲ Rural':'● Urban'}</span>
              <span class="ct-pill">${it.months.toLocaleString()} MM</span>
            </div>
          </div>`;
        }).join('')}</div>`;
      const mapClusters = items.map((it, idx) => {
        const col = idx % 3, row = Math.floor(idx / 3);
        const t = maxV > minV ? (it.val - minV) / (maxV - minV) : 0.5;
        const bad = m.lowerBetter ? t : (1 - t);
        const cHex = bad > 0.66 ? getCss('--danger') : bad > 0.33 ? getCss('--warn') : getCss('--ok');
        return { x: 0.22 + col * 0.28, y: 0.22 + row * 0.28, rx: 0.11, ry: 0.09, weight: it.months, color: cHex };
      });
      syncCohortGpu(mapClusters, mapClusters.map(c => ({ x: c.x, y: c.y, r: 0.15, w: 0.42, color: c.color })));
      return;
    }

    const keys = Array.from(new Set(fr.map(r => r[st.groupBy]))).sort((a,b) => {
      if (st.groupBy === 'age_band') return AGE_ORDER.indexOf(a) - AGE_ORDER.indexOf(b);
      return String(a).localeCompare(String(b));
    });
    const W = Math.max(660, stage.clientWidth - 28), H = Math.max(330, stage.clientHeight - 24);
    const ink = getCss('--ink'), ink2 = getCss('--ink-muted'), line = getCss('--line');
    const c0 = getCss('--c0'), c1 = getCss('--c1'), ok = getCss('--ok'), danger = getCss('--danger');

    // Mode 1: Datawrapper Equity Dumbbell / Arrow Plot (IDEA-13)
    if (st.mode === 'dumbbell'){
      const sp = SPLITS.find(s => s.id === st.splitBy) || SPLITS[0];
      const baseRows = st.splitBy === 'year' ? DATA.rows.filter(r => st.productFilter==='ALL' || r.product_label===st.productFilter) : fr;
      const items = keys.map(k => {
        const sub = baseRows.filter(r => r[st.groupBy] === k);
        const subA = sub.filter(sp.a), subB = sub.filter(sp.b);
        return {
          k, a: subA.length ? computeMetric(subA, st.measure, adj) : null,
          b: subB.length ? computeMetric(subB, st.measure, adj) : null,
          mA: sumRows(subA).months, mB: sumRows(subB).months
        };
      }).filter(it => it.a != null || it.b != null);
      items.sort((x,y) => (y.b ?? y.a ?? 0) - (x.b ?? x.a ?? 0));

      const allV = items.flatMap(i => [i.a, i.b]).filter(v => v != null);
      const minV = Math.min(0, ...allV), maxV = Math.max(1, ...allV) * 1.14;
      const padL = 148, padR = 114, padT = 38, padB = 34;
      const sx = v => padL + ((v - minV) / (maxV - minV)) * (W - padL - padR);
      const rowH = Math.max(32, Math.min(54, (H - padT - padB) / Math.max(1, items.length)));
      const svgH = Math.max(H, padT + padB + items.length * rowH);

      let svg = `<svg viewBox="0 0 ${W} ${svgH}" role="img" aria-label="Equity dumbbell chart">`;
      // Legend header
      svg += `<g font-family="Inter,system-ui,sans-serif" font-size="11.5" font-weight="700">
        <circle cx="${padL}" cy="16" r="5.5" fill="${c0}"/><text x="${padL+11}" y="20" fill="${ink}">${esc(sp.aLbl)}</text>
        <circle cx="${padL+105}" cy="16" r="5.5" fill="${c1}"/><text x="${padL+116}" y="20" fill="${ink}">${esc(sp.bLbl)}</text>
        <text x="${W-12}" y="20" text-anchor="end" fill="${ink2}">Delta (${esc(sp.bLbl)} vs ${esc(sp.aLbl)})</text>
      </g>`;
      // Grid ticks
      for (let i = 0; i <= 4; i++){
        const tv = minV + (i/4)*(maxV - minV), x = sx(tv);
        svg += `<line x1="${x}" y1="${padT-6}" x2="${x}" y2="${svgH-padB}" stroke="${line}" stroke-dasharray="3 3"/>
          <text x="${x}" y="${svgH-10}" text-anchor="middle" fill="${ink2}" font-size="10.5" font-weight="600">${esc(m.fmt(tv))}</text>`;
      }
      items.forEach((it, idx) => {
        const y = padT + idx * rowH + rowH / 2;
        const rA = sized ? Math.max(4.5, Math.min(11, Math.sqrt(it.mA / 280))) : 6.5;
        const rB = sized ? Math.max(4.5, Math.min(11, Math.sqrt(it.mB / 280))) : 6.5;
        svg += `<line x1="${padL}" y1="${y}" x2="${W-padR}" y2="${y}" stroke="${line}" stroke-opacity="0.45"/>`;
        svg += `<text x="${padL-10}" y="${y+4}" text-anchor="end" fill="${ink}" font-size="12" font-weight="700">${esc(it.k)}</text>`;
        if (it.a != null && it.b != null){
          const xa = sx(it.a), xb = sx(it.b);
          const diff = it.b - it.a;
          const worse = m.lowerBetter ? diff > 0 : diff < 0;
          const barCol = worse ? danger : ok;
          svg += `<line x1="${xa}" y1="${y}" x2="${xb}" y2="${y}" stroke="${barCol}" stroke-width="3.2" stroke-linecap="round"/>`;
          if (shell.state.opts.v06_equity_arrows && Math.abs(xb - xa) > 12){
            const dir = xb > xa ? 1 : -1;
            const ax = xb - dir * (rB + 2);
            svg += `<polygon points="${ax},${y} ${ax-dir*7},${y-4.5} ${ax-dir*7},${y+4.5}" fill="${barCol}"/>`;
          }
          svg += `<text x="${W-padR+8}" y="${y+4}" fill="${barCol}" font-size="11.5" font-weight="800">${diff>=0?'+':''}${esc(m.fmt(diff))}</text>`;
        }
        if (it.a != null) svg += `<circle cx="${sx(it.a)}" cy="${y}" r="${rA}" fill="${c0}" stroke="var(--bg-elev)" stroke-width="1.5"><title>${esc(it.k)} · ${esc(sp.aLbl)}: ${esc(m.fmt(it.a))} (${it.mA.toLocaleString()} MM)</title></circle>`;
        if (it.b != null) svg += `<circle cx="${sx(it.b)}" cy="${y}" r="${rB}" fill="${c1}" stroke="var(--bg-elev)" stroke-width="1.5"><title>${esc(it.k)} · ${esc(sp.bLbl)}: ${esc(m.fmt(it.b))} (${it.mB.toLocaleString()} MM)</title></circle>`;
      });
      svg += `</svg>`;
      stage.innerHTML = svg;
      const dbClusters = [];
      const dbSpots = [];
      items.forEach((it, idx) => {
        const yn = (padT + idx * rowH + rowH / 2) / svgH;
        if (it.a != null) {
          const xa = sx(it.a) / W;
          dbClusters.push({ x: xa, y: yn, rx: 0.036, ry: 0.024, weight: Math.max(100, it.mA), color: c0 });
        }
        if (it.b != null) {
          const xb = sx(it.b) / W;
          dbClusters.push({ x: xb, y: yn, rx: 0.038, ry: 0.024, weight: Math.max(100, it.mB), color: c1 });
          if (idx < 8) dbSpots.push({ x: xb, y: yn, r: 0.11, w: 0.32, color: c1 });
        }
      });
      syncCohortGpu(dbClusters, dbSpots);
      return;
    }

    // Mode 2: Tufte 2024 -> 2025 Slopegraph (IDEA-14)
    if (st.mode === 'slope'){
      const baseRows = DATA.rows.filter(r => st.productFilter==='ALL' || r.product_label===st.productFilter);
      const items = keys.map((k, idx) => {
        const s24 = baseRows.filter(r => r[st.groupBy]===k && r.year===2024);
        const s25 = baseRows.filter(r => r[st.groupBy]===k && r.year===2025);
        return { k, v24: computeMetric(s24, st.measure, adj), v25: computeMetric(s25, st.measure, adj), idx };
      });
      const vals = items.flatMap(i=>[i.v24, i.v25]);
      const minV = Math.min(...vals) * 0.9, maxV = Math.max(...vals) * 1.08;
      const x24 = W * 0.30, x25 = W * 0.70, padT = 40, padB = 28;
      const sy = v => H - padB - ((v - minV) / Math.max(1e-6, maxV - minV)) * (H - padT - padB);
      let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="2024 to 2025 slopegraph">
        <line x1="${x24}" y1="${padT-8}" x2="${x24}" y2="${H-padB}" stroke="${line}" stroke-width="1.5"/>
        <line x1="${x25}" y1="${padT-8}" x2="${x25}" y2="${H-padB}" stroke="${line}" stroke-width="1.5"/>
        <text x="${x24}" y="22" text-anchor="middle" fill="${ink}" font-size="13" font-weight="800">2024</text>
        <text x="${x25}" y="22" text-anchor="middle" fill="${ink}" font-size="13" font-weight="800">2025</text>`;
      items.forEach(it => {
        const y1 = sy(it.v24), y2 = sy(it.v25), diff = it.v25 - it.v24;
        const worse = m.lowerBetter ? diff > 0 : diff < 0;
        const col = worse ? danger : ok;
        svg += `<line x1="${x24}" y1="${y1}" x2="${x25}" y2="${y2}" stroke="${col}" stroke-width="2.6" stroke-opacity="0.82"/>
          <circle cx="${x24}" cy="${y1}" r="5" fill="${col}"/><circle cx="${x25}" cy="${y2}" r="5" fill="${col}"/>
          <text x="${x24-10}" y="${y1+4}" text-anchor="end" fill="${ink}" font-size="11.5" font-weight="700">${esc(it.k)} · ${esc(m.fmt(it.v24))}</text>
          <text x="${x25+10}" y="${y2+4}" text-anchor="start" fill="${col}" font-size="11.5" font-weight="700">${esc(m.fmt(it.v25))} (${diff>=0?'+':''}${esc(m.fmt(diff))})</text>`;
      });
      svg += `</svg>`;
      stage.innerHTML = svg;
      const slClusters = [];
      items.forEach(it => {
        const y1 = sy(it.v24) / H, y2 = sy(it.v25) / H, diff = it.v25 - it.v24;
        const col = (m.lowerBetter ? diff > 0 : diff < 0) ? danger : ok;
        slClusters.push({ x: (x24 + x25) * 0.5 / W, y: (y1 + y2) * 0.5, rx: 0.19, ry: Math.max(0.02, Math.abs(y2 - y1) * 0.5), weight: 1000, color: col });
      });
      syncCohortGpu(slClusters, slClusters.slice(0, 8).map(c => ({ x: c.x, y: c.y, r: 0.14, w: 0.30, color: c.color })));
      return;
    }

    // Mode 3: Cost vs Quality Quadrant Scatter
    if (st.mode === 'quadrant'){
      const yKey = st.measure === 'pmpm' ? 'ed_1000' : st.measure;
      const ym = MEASURES[yKey];
      const items = keys.map((k, idx) => {
        const sub = fr.filter(r => r[st.groupBy] === k);
        return { k, x: computeMetric(sub, 'pmpm', adj), y: computeMetric(sub, yKey, adj), mm: sumRows(sub).months, idx };
      });
      const xs = items.map(i=>i.x), ys = items.map(i=>i.y);
      const xMin = Math.min(...xs)*0.85, xMax = Math.max(...xs)*1.12;
      const yMin = Math.min(...ys)*0.85, yMax = Math.max(...ys)*1.12;
      const medX = computeMetric(fr, 'pmpm', adj), medY = computeMetric(fr, yKey, adj);
      const padL = 68, padR = 32, padT = 28, padB = 42;
      const sx = v => padL + ((v - xMin) / Math.max(1e-6, xMax - xMin)) * (W - padL - padR);
      const sy = v => H - padB - ((v - yMin) / Math.max(1e-6, yMax - yMin)) * (H - padT - padB);
      let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Cost vs Quality quadrant scatter">
        <line x1="${sx(medX)}" y1="${padT}" x2="${sx(medX)}" y2="${H-padB}" stroke="${ink2}" stroke-dasharray="5 4"/>
        <line x1="${padL}" y1="${sy(medY)}" x2="${W-padR}" y2="${sy(medY)}" stroke="${ink2}" stroke-dasharray="5 4"/>
        <text x="${(padL+W-padR)/2}" y="${H-10}" text-anchor="middle" fill="${ink}" font-size="11.5" font-weight="700">Medical Allowed PMPM (${adj?'Age-Adjusted':'Crude'})</text>
        <text x="16" y="${(padT+H-padB)/2}" transform="rotate(-90 16 ${(padT+H-padB)/2})" text-anchor="middle" fill="${ink}" font-size="11.5" font-weight="700">${esc(ym.lbl)}</text>`;
      items.forEach(it => {
        const cx = sx(it.x), cy = sy(it.y);
        const r = sized ? Math.max(7, Math.min(24, Math.sqrt(it.mm / 90))) : 10;
        const col = getCss('--c' + (it.idx % 7));
        svg += `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${col}" fill-opacity="0.78" stroke="${ink}" stroke-width="1.5">
            <title>${esc(it.k)}: PMPM $${it.x.toFixed(0)}, ${esc(ym.short)} ${esc(ym.fmt(it.y))}, ${it.mm.toLocaleString()} MM</title>
          </circle>
          <text x="${cx}" y="${cy - r - 5}" text-anchor="middle" fill="${ink}" font-size="11" font-weight="700">${esc(it.k.replace(' County',''))}</text>`;
      });
      svg += `</svg>`;
      stage.innerHTML = svg;
      const qClusters = items.map(it => ({
        x: sx(it.x) / W, y: sy(it.y) / H,
        rx: Math.max(0.03, Math.sqrt(it.mm / 90) / W * 1.8),
        ry: Math.max(0.04, Math.sqrt(it.mm / 90) / H * 1.8),
        weight: it.mm, color: getCss('--c' + (it.idx % 7))
      }));
      syncCohortGpu(qClusters, qClusters.slice(0, 10).map(c => ({ x: c.x, y: c.y, r: 0.13, w: 0.38, color: c.color })));
      return;
    }

    // Mode 4: Ranked Bars with Member-Month Denominator Badges
    const items = keys.map((k, idx) => {
      const sub = fr.filter(r => r[st.groupBy] === k);
      return { k, v: computeMetric(sub, st.measure, adj), mm: sumRows(sub).months, idx };
    }).sort((a,b) => b.v - a.v);
    const maxV = Math.max(1, ...items.map(i=>i.v)) * 1.16;
    const padL = 148, padR = 128, padT = 24, padB = 28;
    const rowH = Math.max(30, Math.min(48, (H - padT - padB) / Math.max(1, items.length)));
    const svgH = Math.max(H, padT + padB + items.length * rowH);
    const sx = v => padL + (v / maxV) * (W - padL - padR);
    let svg = `<svg viewBox="0 0 ${W} ${svgH}" role="img" aria-label="Ranked bars">`;
    items.forEach((it, i) => {
      const y = padT + i * rowH + 6, bh = rowH - 14;
      const bw = Math.max(2, sx(it.v) - padL);
      const col = getCss('--c' + (i % 7));
      svg += `<text x="${padL-10}" y="${y+bh/2+4}" text-anchor="end" fill="${ink}" font-size="12" font-weight="700">${esc(it.k)}</text>
        <rect x="${padL}" y="${y}" width="${bw}" height="${bh}" rx="5" fill="${col}" fill-opacity="0.88"/>
        <text x="${padL+bw+8}" y="${y+bh/2+4}" fill="${ink}" font-size="12" font-weight="800">${esc(m.fmt(it.v))} <tspan fill="${ink2}" font-size="10.5" font-weight="600">(${it.mm.toLocaleString()} MM)</tspan></text>`;
    });
    svg += `</svg>`;
    stage.innerHTML = svg;
    const bClusters = items.map((it, i) => {
      const yn = (padT + i * rowH + rowH / 2) / svgH;
      const xStart = padL / W, xEnd = sx(it.v) / W;
      return { x: (xStart + xEnd) * 0.5, y: yn, spreadX: Math.max(0.04, xEnd - xStart), rx: 0.02, ry: 0.018, weight: it.mm, color: getCss('--c' + (i % 7)) };
    });
    syncCohortGpu(bClusters, bClusters.slice(0, 8).map(c => ({ x: c.x, y: c.y, r: 0.12, w: 0.30, color: c.color })));
  }

  function refreshAll(){
    const fr = filteredRows();
    renderKPIs(fr);
    renderViz(fr);
  }

  function tick(ts){
    if (gpu.ok) gpu.render(ts, shell.state.theme === 'dark', shell.state.calm);
    requestAnimationFrame(tick);
  }

  window.addEventListener('resize', () => { resizeGpu(); refreshAll(); });
  if (window.ResizeObserver) new ResizeObserver(() => { resizeGpu(); refreshAll(); }).observe(v06GpuWrap);
  resizeGpu();
  syncGpuControls();
  refreshAll();
  requestAnimationFrame(tick);
})();
"""

    os.makedirs(out_dir, exist_ok=True)
    html = wrap_html(
        title="V06 · Cedar Valley Population Health Workbench",
        subtitle="Full semantic layer · Equity dumbbells, slopegraph, age-adjustment & tile map",
        badge_text="SYNTHETIC PLAN · P50",
        badge_class="badge-syn",
        stage_html=stage_html,
        hud_html=hud_html,
        script_body=script_body,
        extra_css=extra_css,
    )
    out_path = os.path.join(out_dir, 'index.html')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
    return out_path
