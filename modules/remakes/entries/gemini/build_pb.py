#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build Gemini's Personal Best: Cedar Valley Clinical Equity & Integrity Atlas
(Multi-Lens Care Cascade + Marimekko + Stephen Few Horizon + P50 Algorithm-Buster Audit + Full Semantic UX)."""
import csv, json, os
from shared_ui import wrap_html

def build_pb(repo_root, out_dir, ideas_by_id, options_rows, gpu_effects=None):
    suite = os.path.join(repo_root, 'semantic-layer', 'ux', 'suite')
    pop_raw = list(csv.DictReader(open(os.path.join(suite, 'data', 'cv-pop-health.csv'), encoding='utf-8')))
    cl_raw = list(csv.DictReader(open(os.path.join(suite, 'data', 'cv-claims.csv'), encoding='utf-8')))
    holds_raw = [r for r in csv.DictReader(open(os.path.join(suite, 'rows', 'holds-examples.csv'), encoding='utf-8')) if r['dataset'] == 'cv-claims']
    edges_raw = [r for r in csv.DictReader(open(os.path.join(suite, 'rows', 'edges-examples.csv'), encoding='utf-8')) if r['dataset'] in ('cv-pop-health','cv-claims')]

    pop = []
    for r in pop_raw:
        pop.append({
            'year': int(r['year']), 'product': r['product_label'], 'county': r['county_label'],
            'rural': 'Rural' if r['rural']=='1' else 'Urban', 'dep': int(r['deprivation']),
            'age': r['age_band'], 'rows': int(r['rows']), 'months': int(r['months']),
            'allowed': round(float(r['allowed']), 2), 'rx': round(float(r['rx_allowed']), 2),
            'pcp': int(r['pcp_visits']), 'ed': int(r['ed_visits']), 'admits': int(r['admits']),
            'readmits': int(r['readmits']), 'wellness': int(r['wellness_visit']),
            'diabetes': int(r['has_diabetes']), 'a1c': int(r['a1c_tests']), 'conds': int(r['conditions'])
        })

    PROD_MAP = {'COM':'Commercial', 'MA':'Medicare Advantage', 'MCD':'Medicaid', '':'Unmapped / Orphan'}
    claims = []
    for r in cl_raw:
        claims.append({
            'm': r['service_month'], 'svc': r['label'], 'ctype': r['claim_type'],
            'pos': r['pos_label'], 'prod': PROD_MAP.get(r['product'], r['product'] or 'Unmapped'),
            'rows': int(r['rows']), 'allowed': round(float(r['allowed']), 2),
            'paid': round(float(r['paid']), 2), 'member': round(float(r['member_paid']), 2),
            'los': int(r['los_days']) if (r.get('los_days') or '').strip() else 0
        })

    holds = []
    for h in holds_raw:
        val = h['value']
        # Estimate synthetic dollar impact for quarantine simulator
        impact = 0.0
        if h['code'] == 'HOLD-RANGE':
            try: impact = float(val)
            except: impact = -250.0
        elif h['code'] == 'HOLD-NO-ELIGIBILITY': impact = 1850.0
        elif h['code'] == 'HOLD-ORDER': impact = 920.0
        elif h['code'] == 'HOLD-UNKNOWN-CODE': impact = 640.0
        elif h['code'] == 'HOLD-DUPLICATE': impact = 4200.0
        holds.append({
            'key': h['key'], 'code': h['code'], 'field': h['source_field'] or h['field'],
            'value': val, 'reason': h['reason'], 'impact': round(impact, 2), 'origin': 'Cedar Valley planted'
        })

    # Add 3 Gemini synthetic P50 algorithm-buster stress scenarios (clearly tagged!)
    holds.extend([
        {'key':'GEM-BUST-001','code':'HOLD-DUP-STAY','field':'stay_id','value':'STAY-88412 (overlap 4d)','reason':'Gemini P50 stress buster: overlapping duplicate inpatient interim bill that inflates allowed & readmissions if unquarantined','impact':184200.0,'origin':'Gemini P50 stress buster'},
        {'key':'GEM-BUST-002','code':'HOLD-RETRO-CHURN','field':'coverage_gap','value':'1-day renewal gap','reason':'Gemini P50 stress buster: retroactive eligibility churn claim billed across a 1-day renewal gap','impact':46850.0,'origin':'Gemini P50 stress buster'},
        {'key':'GEM-BUST-003','code':'HOLD-ZERO-DENOM','field':'member_months','value':'months=0, allowed=$9,400','reason':'Gemini P50 stress buster: claims billed to a zero member-month cell (division-by-zero PMPM trap)','impact':9400.0,'origin':'Gemini P50 stress buster'},
    ])

    semantics = [
        {"field":"county","label":"County (7)","role":"dim","unit":"","grain":"member-year","additivity":"categorical","expr":"dim_county.county_label","sensitivity":"synthetic","source":"fact_member_year -> dim_county","meaning":"Seven invented Cedar Valley counties spanning Deprivation 1 (Willow) to 5 (Pine Hollow).","caveat":"Rural counties cluster at Deprivation 3-5."},
        {"field":"product","label":"Product (Line of Business)","role":"dim","unit":"","grain":"member-year / claim","additivity":"categorical","expr":"dim_product.product_label","sensitivity":"synthetic","source":"fact_member_year & fact_claim -> dim_product","meaning":"Commercial, Medicaid, or Medicare Advantage (plus unmapped orphan claims in cv-claims).","caveat":"Medicare Advantage runs ~3x Commercial PMPM; use Direct Age-Adjustment for apples-to-apples comparison."},
        {"field":"dep","label":"Deprivation Score (1-5)","role":"dim","unit":"score","grain":"county","additivity":"ordinal","expr":"dim_county.deprivation","sensitivity":"synthetic","source":"dim_county.deprivation","meaning":"Area deprivation gradient: 1 least deprived, 5 most deprived.","caveat":"Built-in equity signal lifting ED visits and depressing preventive care."},
        {"field":"svc","label":"Clinical Service Line","role":"dim","unit":"","grain":"claim-month","additivity":"categorical","expr":"dim_service.label","sensitivity":"synthetic","source":"fact_claim -> dim_service (13 services)","meaning":"Hospital stay, ED visit, Outpatient surgery, Primary care, Specialist, Imaging, Behavioral health, Labs, Telehealth.","caveat":"Combined with claim_type and pos_label in the Care drill hierarchy."},
        {"field":"pmpm","label":"Medical Allowed PMPM","role":"measure","unit":"USD / MM","grain":"derived ratio","additivity":"non-additive (ratio of sums)","expr":"sum(allowed) / sum(months)","sensitivity":"internal (synthetic)","source":"cedar-valley layer/fields.csv · pmpm","meaning":"Medical allowed spend per member-month; strictly denominator-honest.","caveat":"Quarantining unverified holds prevents phantom spend distortion."},
        {"field":"ed_1000","label":"ED Visits per 1,000 MY","role":"measure","unit":"per 1,000 MY","grain":"derived rate","additivity":"non-additive (ratio of sums)","expr":"sum(ed_visits) / sum(months) * 12000","sensitivity":"internal (synthetic)","source":"notes-examples.csv · ed_visits","meaning":"Annualized emergency department visits per 1,000 member-years.","caveat":"Higher in Medicaid and deprived rural counties."},
        {"field":"wellness_pct","label":"Preventive Wellness %","role":"measure","unit":"% of members","grain":"derived ratio","additivity":"non-additive","expr":"sum(wellness_visit) / sum(rows) * 100","sensitivity":"internal (synthetic)","source":"cv-pop-health.csv · wellness_visit / rows","meaning":"Share of enrolled members completing an annual preventive visit.","caveat":"Key upstream lever in the Care Equity Cascade."},
        {"field":"a1c_rate","label":"HbA1c Tests / Diabetic","role":"measure","unit":"tests / diabetic","grain":"derived ratio","additivity":"non-additive","expr":"sum(a1c_tests) / sum(has_diabetes)","sensitivity":"internal (synthetic)","source":"cv-pop-health.csv · a1c_tests / has_diabetes","meaning":"Annual glycemic monitoring tests per diabetic member.","caveat":"Inspect subgroup Raincloud to spot small-N cells."},
        {"field":"oop_pct","label":"Member Out-of-Pocket Share","role":"measure","unit":"% of allowed","grain":"claim-month","additivity":"non-additive","expr":"sum(member_paid) / sum(allowed) * 100","sensitivity":"internal (synthetic)","source":"cv-claims.csv · member_paid / allowed","meaning":"Share of allowed medical cost borne directly by the member.","caveat":"Commercial carries ~15% OOP vs ~0% Medicaid; overlaid on Marimekko tiles."},
        {"field":"quarantine","label":"DERPYBase Gate Quarantine (P50)","role":"flag","unit":"45 holds","grain":"claim / stay","additivity":"flag","expr":"gate_hold_code IS NOT NULL","sensitivity":"audit (synthetic)","source":"holds-examples.csv (42) + 3 Gemini P50 busters","meaning":"Quarantines negative originals, paid-before-service, unknown ICD-10, no-eligibility, and duplicate stays before they corrupt KPIs.","caveat":"Toggle OFF in Lens 3 to see exact dollar and PMPM distortion prevented."},
    ]

    pb_opts = []
    for r in options_rows:
        if r['piece'] == 'personal-best':
            idea = ideas_by_id.get(r['idea_id'], {})
            kind = 'look' if r['option_id'].endswith('_ux_look') else 'sound' if r['option_id'].endswith('_sound') else 'mode' if r['option_id']=='pb_lens' else 'toggle'
            pb_opts.append({
                'option_id': r['option_id'], 'label': r['label'],
                'what_it_changes': r['what_it_changes'], 'default': r['default'],
                'idea_id': r['idea_id'], 'credit': idea.get('credit', ''), 'kind': kind
            })

    payload = {
        'pop': pop, 'claims': claims, 'holds': holds, 'edges': edges_raw,
        'semantics': semantics, 'options': pb_opts,
        'gpuEffects': gpu_effects or {},
    }

    extra_css = r"""
.lens-tabs {
  display:flex; align-items:center; gap:8px; flex-wrap:wrap;
  padding:8px 14px; background:var(--bg-elev); border-bottom:1px solid var(--line); flex-shrink:0;
}
.lens-pill {
  display:inline-flex; align-items:center; gap:6px; padding:6px 12px; border-radius:999px;
  border:1px solid var(--line-strong); background:var(--bg-soft); color:var(--ink);
  font:700 12px/1 var(--font); cursor:pointer;
  transition: transform 140ms var(--spring), background 140ms var(--ease), border-color 140ms var(--ease);
}
.lens-pill:active { transform:scale(0.96); }
.lens-pill.on { background:var(--acc); color:var(--acc-ink); border-color:var(--acc); box-shadow:var(--shadow-sm); }
.preview-pill {
  margin-left:auto; font:600 11.5px/1.2 var(--mono); padding:4px 10px; border-radius:var(--r-sm);
  background:var(--acc-soft); color:var(--acc); border:1px solid var(--acc); display:none;
}
.preview-pill.show { display:inline-flex; align-items:center; gap:6px; }
.atlas-body {
  flex:1; min-height:0; overflow:auto; padding:10px 14px; display:flex; flex-direction:column; gap:10px;
}
.panel-grid { display:grid; grid-template-columns:1.35fr 1fr; gap:10px; flex:1; min-height:280px; }
.panel-card {
  background:var(--bg-elev); border:1px solid var(--line); border-radius:var(--r-lg);
  padding:10px 12px; display:flex; flex-direction:column; gap:6px; min-height:0; box-shadow:var(--shadow-sm);
}
.panel-card h3 { margin:0; font-size:12.5px; font-weight:800; display:flex; justify-content:space-between; align-items:center; gap:8px; }
.panel-card h3 small { font-weight:600; color:var(--ink-muted); font-size:11px; }
.cascade-strip {
  display:grid; grid-template-columns:repeat(6, minmax(110px, 1fr)); gap:8px; flex-shrink:0;
}
.casc-step {
  background:var(--bg-elev); border:1px solid var(--line); border-radius:var(--r-md);
  padding:8px 10px; display:flex; flex-direction:column; gap:3px; position:relative;
  cursor:pointer; transition:transform 140ms var(--spring), border-color 140ms var(--ease);
}
.casc-step:hover { border-color:var(--acc); transform:translateY(-2px); }
.casc-step.active { border-color:var(--acc); background:var(--acc-soft); }
.casc-step .cs-lbl { font-size:10.5px; font-weight:700; color:var(--ink-muted); text-transform:uppercase; }
.casc-step .cs-val { font-size:18px; font-weight:900; font-variant-numeric:tabular-nums; }
.casc-step .cs-bar { height:5px; border-radius:999px; background:var(--bg-soft); overflow:hidden; margin-top:2px; }
.casc-step .cs-fill { height:100%; border-radius:999px; background:var(--acc); }
.horizon-list { display:flex; flex-direction:column; gap:6px; overflow-y:auto; flex:1; }
.h-row { display:grid; grid-template-columns:145px 1fr 68px; align-items:center; gap:8px; font-size:11.5px; }
.h-row .h-lbl { font-weight:700; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.h-row .h-val { text-align:right; font-weight:800; font-variant-numeric:tabular-nums; font-size:11px; }
.buster-banner {
  display:flex; align-items:center; gap:12px; padding:10px 14px; border-radius:var(--r-md);
  border:2px solid var(--ok); background:var(--ok-soft); flex-wrap:wrap;
}
.buster-banner.unshielded { border-color:var(--danger); background:var(--danger-soft); }
.hold-chips { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:6px; }
.gpu-telemetry-deck {
  position:relative; height:192px; flex-shrink:0;
  background:radial-gradient(ellipse at 50% 45%, #121c30 0%, #090e18 100%);
  border:1px solid #2b3a55; border-radius:var(--r-lg);
  overflow:hidden; box-shadow:var(--shadow-md);
}
.gpu-telemetry-deck.hidden-gpu { display:none; }
#pbGpuCanvas { position:absolute; inset:0; width:100%; height:100%; display:block; }
.gpu-hud-overlay {
  position:absolute; inset:0; pointer-events:none; display:flex; flex-direction:column;
  justify-content:space-between; padding:8px 12px; z-index:2;
}
.gpu-hud-top { display:flex; align-items:center; justify-content:space-between; gap:8px; }
.gpu-tag {
  font:700 10.5px/1.2 var(--mono); padding:3px 9px; border-radius:999px;
  background:rgba(12, 18, 30, 0.84);
  border:1px solid #3c4f73; color:#e2e8f0;
}
.gpu-hud-labels {
  display:flex; justify-content:space-between; align-items:center; gap:6px;
  font:700 10.5px/1.1 var(--font); color:#f1f5f9;
}
.gpu-hud-labels span {
  background:rgba(12, 18, 30, 0.86);
  padding:3px 8px; border-radius:6px; border:1px solid #334566;
}
"""

    stage_html = r"""
<div class="kpi-strip" id="kpiStrip"></div>
<div class="lens-tabs" role="tablist" aria-label="Analytical Lenses (Civ VI model)">
  <button type="button" role="tab" class="lens-pill on" data-lens="equity">1 · Care Equity Cascade</button>
  <button type="button" role="tab" class="lens-pill" data-lens="claims">2 · Claims Marimekko & Horizon</button>
  <button type="button" role="tab" class="lens-pill" data-lens="busters">3 · Lineage & P50 Buster Audit</button>
  <span class="preview-pill" id="previewPill"></span>
</div>
<div class="atlas-body" id="atlasBodyWrap">
  <div class="gpu-telemetry-deck" id="pbGpuDeck" aria-label="250,000-mark GPU Clinical Telemetry Stage">
    <canvas id="pbGpuCanvas"></canvas>
    <div class="gpu-hud-overlay">
      <div class="gpu-hud-top">
        <span class="gpu-tag" id="pbGpuTitle">GPU Telemetry · 250,000 Marks</span>
        <span class="gpu-tag" id="pbGpuStatus">WebGL2 Ready</span>
      </div>
      <div class="gpu-hud-labels" id="pbGpuLabels"></div>
    </div>
  </div>
  <div id="atlasBody" style="display:flex;flex-direction:column;gap:10px;flex:1;min-height:0;"></div>
</div>
"""

    hud_html = r"""
<div class="hud-bar" id="hudBar">
  <button type="button" class="hud-chip" data-hud-shelf="lens"><span class="slot-k">Lens</span><b id="hudLensVal">Equity Cascade</b></button>
  <button type="button" class="hud-chip" data-hud-shelf="group"><span class="slot-k">Group</span><b id="hudGroupVal">County</b></button>
  <button type="button" class="hud-chip" data-hud-shelf="measure"><span class="slot-k">Measure</span><b id="hudMeasureVal">ED / 1,000</b></button>
  <button type="button" class="hud-chip" data-hud-shelf="gate"><span class="slot-k">P50 Gate</span><b id="hudGateVal">Quarantined</b></button>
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
    ed_1000:      { lbl:'ED Visits / 1,000 MY', short:'ED / 1,000', lowerBetter:true, fmt:v=>v.toFixed(1), calc:s=>s.months?s.ed/s.months*12000:0 },
    pmpm:         { lbl:'Medical Allowed PMPM', short:'PMPM ($)', lowerBetter:true, fmt:v=>'$'+v.toFixed(0), calc:s=>s.months?s.allowed/s.months:0 },
    wellness_pct: { lbl:'Preventive Wellness %', short:'Wellness %', lowerBetter:false, fmt:v=>v.toFixed(1)+'%', calc:s=>s.rows?s.wellness/s.rows*100:0 },
    a1c_rate:     { lbl:'HbA1c Tests / Diabetic', short:'HbA1c / Diab', lowerBetter:false, fmt:v=>v.toFixed(2), calc:s=>s.diabetes?s.a1c/s.diabetes:0 },
    readmit_pct:  { lbl:'30-Day Readmit %', short:'Readmit %', lowerBetter:true, fmt:v=>v.toFixed(1)+'%', calc:s=>s.admits?s.readmits/s.admits*100:0 },
    admits_1000:  { lbl:'Admits / 1,000 MY', short:'Admits / 1k', lowerBetter:true, fmt:v=>v.toFixed(1), calc:s=>s.months?s.admits/s.months*12000:0 },
  };
  const M_KEYS = Object.keys(MEASURES);
  const GROUPS = [
    { id:'county', lbl:'County (7)' },
    { id:'product', lbl:'Product (3)' },
    { id:'rural', lbl:'Rural vs Urban' },
    { id:'dep', lbl:'Deprivation (1-5)' },
    { id:'age', lbl:'Age Band (8)' }
  ];

  const STD_AGE_W = {};
  const totMAll = DATA.pop.reduce((s,r)=>s+r.months, 0) || 1;
  AGE_ORDER.forEach(ab => { STD_AGE_W[ab] = DATA.pop.filter(r=>r.age===ab).reduce((s,r)=>s+r.months, 0) / totMAll; });

  function sumPop(list){
    const s = { rows:0, months:0, allowed:0, rx:0, pcp:0, ed:0, admits:0, readmits:0, wellness:0, diabetes:0, a1c:0, conds:0 };
    list.forEach(r => { for (const k in s) s[k] += r[k]; });
    return s;
  }
  function calcM(list, mKey, ageAdj){
    const m = MEASURES[mKey];
    if (!ageAdj || mKey === 'readmit_pct' || mKey === 'a1c_rate') return m.calc(sumPop(list));
    let num = 0, wSum = 0;
    AGE_ORDER.forEach(ab => {
      const sub = list.filter(r => r.age === ab);
      if (!sub.length) return;
      const w = STD_AGE_W[ab] || 0;
      num += m.calc(sumPop(sub)) * w; wSum += w;
    });
    return wSum > 0 ? num / wSum : m.calc(sumPop(list));
  }

  const st = {
    lens: 'equity',
    groupBy: 'county',
    measure: 'ed_1000',
    productFilter: 'ALL',
    holdFilter: 'ALL',
    activeStory: 's1',
  };

  const STORIES = [
    { id:'s1', title:'1. Deprivation Cascade & Subgroup Raincloud', desc:'Traces Cedar Valley members from enrollment to diabetes testing and ED/readmits alongside raw cell dispersion.', apply(){ st.lens='equity'; st.groupBy='county'; st.measure='ed_1000'; st.productFilter='ALL'; shell.setOpt('pb_age_adjust', false); } },
    { id:'s2', title:'2. Claims Spend Marimekko & Horizon Strips', desc:'Encodes 894 monthly claim rows across products & 13 clinical service lines with 3-band folded horizon sparklines and OOP burden.', apply(){ st.lens='claims'; st.productFilter='ALL'; shell.setOpt('pb_horizon_bands', true); shell.setOpt('pb_oop_overlay', true); } },
    { id:'s3', title:'3. Release the Algorithm Busters (P50 Stress Test)', desc:'Turns OFF the DERPYBase quarantine gate to expose +$273k phantom spend and PMPM/readmission distortion from 45 planted holds.', apply(){ st.lens='busters'; shell.setOpt('pb_quarantine_busters', false); } },
    { id:'s4', title:'4. Age-Standardized Preventive Equity Check', desc:'Turns ON Direct Age-Standardization for Wellness % to isolate socioeconomic equity gaps from Medicare Advantage age mix.', apply(){ st.lens='equity'; st.groupBy='dep'; st.measure='wellness_pct'; shell.setOpt('pb_age_adjust', true); } }
  ];

  const defaultOpts = {};
  DATA.options.forEach(o => { if (o.kind === 'toggle') defaultOpts[o.option_id] = o.default === '1'; });

  function preview(text){
    const p = document.getElementById('previewPill');
    if (!shell.state.opts.pb_hover_preview || !text){ p.classList.remove('show'); return; }
    p.textContent = 'Preview: ' + text;
    p.classList.add('show');
  }

  const shell = GeminiUX.createShell({
    defaultOpts,
    optionsMeta: DATA.options,
    semantics: DATA.semantics,
    provenanceTitle: 'Cedar Valley Synthetic Health Plan + P50 Algorithm Busters',
    provenanceHtml: `<p><b>100% Synthetic Population Health & Claims Workbench:</b> Combines <code>cv-pop-health.csv</code> (190 rows), <code>cv-claims.csv</code> (894 monthly rows), <code>holds-examples.csv</code> (42 planted Cedar Valley holds), and <b>3 Gemini P50 stress busters</b> (<code>HOLD-DUP-STAY</code>, <code>HOLD-RETRO-CHURN</code>, <code>HOLD-ZERO-DENOM</code>).</p>
      <p>Built per DERPYBase's synthetic-data stress standard (<code>docs/33-how-we-make-synthetic-data.md</code>). Toggle the Quarantine Gate in Lens 3 to inspect the exact distortion prevented.</p>`,
    bindableShelves: [
      { id:'group', label:'Group By', roles:['dim'] },
      { id:'measure', label:'Primary Measure', roles:['measure'] }
    ],
    onBindShelf(shelfId, field){
      if (shelfId === 'group' && GROUPS.some(g=>g.id===field)) st.groupBy = field;
      else if (shelfId === 'measure' && MEASURES[field]) st.measure = field;
      refreshAll();
    },
    renderShelves(box){
      const semBy = Object.fromEntries(DATA.semantics.map(s=>[s.field,s]));
      box.innerHTML = `
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">Active Analytical Lens</span></div>
          <select id="selLens">
            <option value="equity" ${st.lens==='equity'?'selected':''}>1 · Care Equity Cascade & Raincloud</option>
            <option value="claims" ${st.lens==='claims'?'selected':''}>2 · Claims Marimekko & Horizon</option>
            <option value="busters" ${st.lens==='busters'?'selected':''}>3 · Lineage & P50 Buster Audit</option>
          </select>
        </div>
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">Group By (Semantic Dimension)</span><button type="button" class="btn ghost" style="min-height:22px;padding:1px 6px;font-size:11px;" id="inspG">Info</button></div>
          <select id="selGrp">${GROUPS.map(g=>`<option value="${g.id}" ${st.groupBy===g.id?'selected':''}>${esc(g.lbl)}</option>`).join('')}</select></div>
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">Primary Measure</span><button type="button" class="btn ghost" style="min-height:22px;padding:1px 6px;font-size:11px;" id="inspM">Info</button></div>
          <select id="selMsr">${M_KEYS.map(k=>`<option value="${k}" ${st.measure===k?'selected':''}>${esc(MEASURES[k].lbl)}</option>`).join('')}</select></div>
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">Product Filter</span></div>
          <select id="selProd">
            <option value="ALL" ${st.productFilter==='ALL'?'selected':''}>All Products</option>
            <option value="Commercial" ${st.productFilter==='Commercial'?'selected':''}>Commercial</option>
            <option value="Medicaid" ${st.productFilter==='Medicaid'?'selected':''}>Medicaid</option>
            <option value="Medicare Advantage" ${st.productFilter==='Medicare Advantage'?'selected':''}>Medicare Advantage</option>
          </select>
        </div>
        <div class="shelf" style="border-color:${shell.state.opts.pb_quarantine_busters?'var(--ok)':'var(--danger)'};">
          <div class="shelf-head"><span class="shelf-lbl">P50 Algorithm-Buster Gate</span></div>
          <button type="button" id="btnGateShelf" class="btn ${shell.state.opts.pb_quarantine_busters?'primary':''}" style="width:100%;">${shell.state.opts.pb_quarantine_busters?'Quarantine ON (45 holds shielded)':'Quarantine OFF (Busters distorting KPIs!)'}</button>
        </div>`;
      box.querySelector('#selLens').addEventListener('change', e => { st.lens = e.target.value; refreshAll(); });
      box.querySelector('#selGrp').addEventListener('change', e => { st.groupBy = e.target.value; refreshAll(); });
      box.querySelector('#selMsr').addEventListener('change', e => { st.measure = e.target.value; refreshAll(); });
      box.querySelector('#selProd').addEventListener('change', e => { st.productFilter = e.target.value; refreshAll(); });
      box.querySelector('#inspG').addEventListener('click', () => { if(semBy[st.groupBy]) shell.showSemanticModal(semBy[st.groupBy]); });
      box.querySelector('#inspM').addEventListener('click', () => { if(semBy[st.measure]) shell.showSemanticModal(semBy[st.measure]); });
      const bg = box.querySelector('#btnGateShelf');
      bg.addEventListener('mouseenter', () => {
        const net = DATA.holds.reduce((s,h)=>s+h.impact, 0);
        preview(shell.state.opts.pb_quarantine_busters ? `Turning gate OFF adds $${Math.round(net).toLocaleString()} phantom spend & 1 zero-denom trap` : `Turning gate ON shields $${Math.round(net).toLocaleString()} & restores clean PMPM`);
      });
      bg.addEventListener('mouseleave', () => preview(''));
      bg.addEventListener('click', () => { shell.setOpt('pb_quarantine_busters', !shell.state.opts.pb_quarantine_busters); shell.renderDrawer(); });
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
      if (st.lens === 'busters'){
        return {
          title: `DERPYBase Algorithm-Buster Hold Ledger (${DATA.holds.length} holds)`,
          columns: [
            { key:'key', label:'Record Key' }, { key:'code', label:'Hold Rule' },
            { key:'origin', label:'Source' }, { key:'field', label:'Field' },
            { key:'value', label:'Bad Value' },
            { key:'impact', label:'Est. $ Impact', fmt:v=>(v>=0?'+$':'-$')+Math.abs(v).toLocaleString() },
            { key:'reason', label:'Reason' }
          ],
          rows: DATA.holds
        };
      }
      if (st.lens === 'claims'){
        const fc = DATA.claims.filter(c => st.productFilter==='ALL' || c.prod===st.productFilter);
        return {
          title: `Cedar Valley Claims by Month & Service (${fc.length} rows)`,
          columns: [
            { key:'m', label:'Month' }, { key:'prod', label:'Product' }, { key:'svc', label:'Service' },
            { key:'pos', label:'Place' }, { key:'rows', label:'Lines' },
            { key:'allowed', label:'Allowed', fmt:v=>'$'+Math.round(v).toLocaleString() },
            { key:'paid', label:'Plan Paid', fmt:v=>'$'+Math.round(v).toLocaleString() },
            { key:'member', label:'Member OOP', fmt:v=>'$'+Math.round(v).toLocaleString() }
          ],
          rows: fc
        };
      }
      const fp = DATA.pop.filter(r => st.productFilter==='ALL' || r.product===st.productFilter);
      const adj = !!shell.state.opts.pb_age_adjust;
      const keys = Array.from(new Set(fp.map(r=>r[st.groupBy]))).sort();
      return {
        title: `Cedar Valley Equity Atlas by ${st.groupBy} (${adj?'Age-Adjusted':'Crude'})`,
        columns: [
          { key:'g', label:'Group' }, { key:'months', label:'Member-Mo', fmt:v=>v.toLocaleString() },
          { key:'pmpm', label:'PMPM', fmt:v=>'$'+v.toFixed(0) },
          { key:'ed', label:'ED / 1k', fmt:v=>v.toFixed(1) },
          { key:'well', label:'Wellness %', fmt:v=>v.toFixed(1)+'%' },
          { key:'a1c', label:'HbA1c/Diab', fmt:v=>v.toFixed(2) },
          { key:'readm', label:'Readmit %', fmt:v=>v.toFixed(1)+'%' }
        ],
        rows: keys.map(k => {
          const sub = fp.filter(r=>r[st.groupBy]===k);
          return { g:String(k), months:sumPop(sub).months, pmpm:calcM(sub,'pmpm',adj), ed:calcM(sub,'ed_1000',adj), well:calcM(sub,'wellness_pct',adj), a1c:calcM(sub,'a1c_rate',false), readm:calcM(sub,'readmit_pct',false) };
        })
      };
    },
    onOptChange(){ syncGpuControls(); refreshAll(); },
    onTheme(){ refreshAll(); },
    onCalm(){ refreshAll(); },
    onResize(){ resizePbGpu(); refreshAll(); },
    onReset(){
      st.lens='equity'; st.groupBy='county'; st.measure='ed_1000'; st.productFilter='ALL'; st.holdFilter='ALL';
      DATA.options.forEach(o=>{ if(o.kind==='toggle') shell.state.opts[o.option_id]=o.default==='1'; });
      shell.renderDrawer(); refreshAll();
    },
    onOpenDefaultRadial(){
      const btn = document.querySelector('[data-hud-shelf="lens"]');
      if (btn) openShelfRadial(btn, 'lens');
    }
  });

  function openShelfRadial(anchor, shelf){
    if (shelf === 'lens'){
      shell.openRadial(anchor, 'Atlas Lens', st.lens, [
        { label:'1 · Equity', run(){ st.lens='equity'; refreshAll(); } },
        { label:'2 · Claims', run(){ st.lens='claims'; refreshAll(); } },
        { label:'3 · Busters', run(){ st.lens='busters'; refreshAll(); } },
        { label:'Age-Adjust', run(){ shell.setOpt('pb_age_adjust', !shell.state.opts.pb_age_adjust); } },
        { label:'Horizon Bands', run(){ shell.setOpt('pb_horizon_bands', !shell.state.opts.pb_horizon_bands); } },
        { label:'Toggle Gate', run(){ shell.setOpt('pb_quarantine_busters', !shell.state.opts.pb_quarantine_busters); } },
      ]);
    } else if (shelf === 'group'){
      shell.openRadial(anchor, 'Group By', st.groupBy, [
        { label:'County (7)', run(){ st.groupBy='county'; refreshAll(); } },
        { label:'Product (3)', run(){ st.groupBy='product'; refreshAll(); } },
        { label:'Deprivation', run(){ st.groupBy='dep'; refreshAll(); } },
        { label:'Rural / Urban', run(){ st.groupBy='rural'; refreshAll(); } },
        { label:'Age Band', run(){ st.groupBy='age'; refreshAll(); } },
        { label:'All Products', run(){ st.productFilter='ALL'; refreshAll(); } },
      ]);
    } else if (shelf === 'measure'){
      const next = M_KEYS[(M_KEYS.indexOf(st.measure)+1)%M_KEYS.length];
      shell.openRadial(anchor, 'Measure', MEASURES[st.measure].short, [
        { label:'Next: '+MEASURES[next].short, run(){ st.measure=next; refreshAll(); } },
        { label:'ED / 1,000', run(){ st.measure='ed_1000'; refreshAll(); } },
        { label:'Allowed PMPM', run(){ st.measure='pmpm'; refreshAll(); } },
        { label:'Wellness %', run(){ st.measure='wellness_pct'; refreshAll(); } },
        { label:'HbA1c / Diab', run(){ st.measure='a1c_rate'; refreshAll(); } },
        { label:'Readmit %', run(){ st.measure='readmit_pct'; refreshAll(); } },
      ]);
    } else if (shelf === 'gate'){
      shell.openRadial(anchor, 'P50 Gate', shell.state.opts.pb_quarantine_busters?'Shielded':'Unshielded', [
        { label:'Quarantine ON', run(){ shell.setOpt('pb_quarantine_busters', true); } },
        { label:'Quarantine OFF', run(){ shell.setOpt('pb_quarantine_busters', false); } },
        { label:'Open Audit Lens', run(){ st.lens='busters'; refreshAll(); } },
        { label:'Inspect Holds', run(){ st.lens='busters'; shell.openTableModal(); } },
        { label:'Inspect Layer', run(){ shell.openModal('Semantic Layer', b => shell.renderSemanticsList(b)); } },
        { label:'Reset Atlas', run(){ shell.state.opts.pb_quarantine_busters=true; refreshAll(); } },
      ]);
    }
  }
  document.querySelectorAll('[data-hud-shelf]').forEach(btn => btn.addEventListener('click', () => openShelfRadial(btn, btn.dataset.hudShelf)));
  document.getElementById('hudOptBtn').addEventListener('click', () => shell.openModal('Outside-Idea Options', box => { box.id='hudPopBody'; box.dataset.mode='options'; shell.fillOptionsList(box); }));

  document.querySelectorAll('[data-lens]').forEach(b => b.addEventListener('click', () => {
    st.lens = b.dataset.lens; GeminiUX.Sound.chime(4); shell.renderDrawer(); refreshAll();
  }));

  function renderKPIs(){
    const fp = DATA.pop.filter(r => st.productFilter==='ALL' || r.product===st.productFilter);
    const fc = DATA.claims.filter(c => st.productFilter==='ALL' || c.prod===st.productFilter);
    const s = sumPop(fp);
    const adj = !!shell.state.opts.pb_age_adjust;
    const shielded = !!shell.state.opts.pb_quarantine_busters;
    const holdNet = DATA.holds.reduce((a,h)=>a+h.impact, 0);
    const rawAllowed = s.allowed + (shielded ? 0 : holdNet);
    const pmpm = s.months ? rawAllowed / s.months : 0;
    const claimsTot = fc.reduce((a,c)=>a+c.allowed, 0);
    const oopTot = fc.reduce((a,c)=>a+c.member, 0);
    const oopPct = claimsTot ? oopTot / claimsTot * 100 : 0;
    document.getElementById('kpiStrip').innerHTML = `
      <div class="kpi"><span class="k-lbl">Pop Health Denominator</span><span class="k-val">${s.months.toLocaleString()} MM</span><span class="k-sub">${s.rows.toLocaleString()} member-yrs · ${st.productFilter}</span></div>
      <div class="kpi ${shielded?'':'warn'}"><span class="k-lbl">${adj?'Age-Adj ':'Crude '}Allowed PMPM</span><span class="k-val">$${(adj && shielded ? calcM(fp,'pmpm',true) : pmpm).toFixed(0)}</span><span class="k-sub">${shielded?'45 holds quarantined':'UNSHIELDED +$'+Math.round(holdNet).toLocaleString()}</span></div>
      <div class="kpi"><span class="k-lbl">ED / 1,000 MY</span><span class="k-val">${calcM(fp,'ed_1000',adj).toFixed(1)}</span><span class="k-sub">${s.ed.toLocaleString()} visits · ${calcM(fp,'readmit_pct',false).toFixed(1)}% readmit</span></div>
      <div class="kpi"><span class="k-lbl">24-Mo Claims Allowed</span><span class="k-val">$${(claimsTot/1e6).toFixed(2)}M</span><span class="k-sub">Member OOP share: ${oopPct.toFixed(1)}%</span></div>
      <div class="kpi ${shielded?'ok':'warn'}"><span class="k-lbl">P50 Integrity Gate</span><span class="k-val">${shielded?'SHIELDED':'EXPOSED'}</span><span class="k-sub">${DATA.holds.length} holds (42 CV + 3 Gemini)</span></div>`;

    document.getElementById('hudLensVal').textContent = st.lens==='equity'?'Equity Cascade':st.lens==='claims'?'Claims Marimekko':'P50 Buster Audit';
    document.getElementById('hudGroupVal').textContent = GROUPS.find(g=>g.id===st.groupBy)?.lbl || st.groupBy;
    document.getElementById('hudMeasureVal').textContent = MEASURES[st.measure].short;
    document.getElementById('hudGateVal').textContent = shielded ? 'Quarantined' : 'UNSHIELDED!';
  }

  function renderEquityLens(body){
    const fp = DATA.pop.filter(r => st.productFilter==='ALL' || r.product===st.productFilter);
    const s = sumPop(fp);
    const adj = !!shell.state.opts.pb_age_adjust;
    const m = MEASURES[st.measure];
    const ink = getCss('--ink'), ink2 = getCss('--ink-muted'), line = getCss('--line');
    const c0 = getCss('--c0'), c1 = getCss('--c1'), ok = getCss('--ok'), danger = getCss('--danger');

    // Top: Interactive 6-step Clinical Care Cascade
    const steps = [
      { id:'enr', lbl:'1 · Enrolled MY', val:s.rows.toLocaleString(), pct:100, sub:s.months.toLocaleString()+' member-mo', col:'var(--c0)', bind:'pmpm' },
      { id:'cond', lbl:'2 · Chronic Conds', val:s.conds.toLocaleString(), pct:Math.min(100, s.conds/Math.max(1,s.rows)*100), sub:(s.conds/Math.max(1,s.rows)).toFixed(2)+' / member', col:'var(--c3)', bind:'admits_1000' },
      { id:'diab', lbl:'3 · Diabetes Cohort', val:s.diabetes.toLocaleString(), pct:Math.min(100, s.diabetes/Math.max(1,s.rows)*100*4), sub:(s.diabetes/Math.max(1,s.rows)*100).toFixed(1)+'% prevalence', col:'var(--c5)', bind:'a1c_rate' },
      { id:'well', lbl:'4 · Wellness Visits', val:s.wellness.toLocaleString(), pct:s.wellness/Math.max(1,s.rows)*100, sub:(s.wellness/Math.max(1,s.rows)*100).toFixed(1)+'% screened', col:'var(--ok)', bind:'wellness_pct' },
      { id:'ed', lbl:'5 · ED Visits', val:s.ed.toLocaleString(), pct:Math.min(100, (s.ed/Math.max(1,s.months)*12000)/600*100), sub:(s.ed/Math.max(1,s.months)*12000).toFixed(1)+' / 1,000 MY', col:'var(--c1)', bind:'ed_1000' },
      { id:'rdm', lbl:'6 · 30d Readmits', val:s.readmits.toLocaleString(), pct:Math.min(100, s.readmits/Math.max(1,s.admits)*100*3), sub:(s.readmits/Math.max(1,s.admits)*100).toFixed(1)+'% of '+s.admits+' stays', col:'var(--danger)', bind:'readmit_pct' }
    ];

    // Equity Dumbbell (2024 vs 2025) by selected semantic group
    const keys = Array.from(new Set(fp.map(r=>r[st.groupBy]))).sort((a,b) => st.groupBy==='age'?AGE_ORDER.indexOf(a)-AGE_ORDER.indexOf(b):String(a).localeCompare(String(b)));
    const items = keys.map(k => {
      const s24 = fp.filter(r => r[st.groupBy]===k && r.year===2024);
      const s25 = fp.filter(r => r[st.groupBy]===k && r.year===2025);
      return { k:String(k), v24:s24.length?calcM(s24,st.measure,adj):null, v25:s25.length?calcM(s25,st.measure,adj):null, mm:sumPop(fp.filter(r=>r[st.groupBy]===k)).months };
    }).sort((a,b)=>(b.v25??b.v24??0)-(a.v25??a.v24??0));
    const vals = items.flatMap(i=>[i.v24,i.v25]).filter(v=>v!=null);
    const maxV = Math.max(1, ...vals) * 1.15;
    const dW = 540, dH = Math.max(250, 52 + items.length * 36), padL = 132, padR = 72;
    const sx = v => padL + (v / maxV) * (dW - padL - padR);
    let dSvg = `<svg viewBox="0 0 ${dW} ${dH}" style="width:100%;height:100%;min-height:240px;">
      <circle cx="${padL}" cy="14" r="5" fill="${c0}"/><text x="${padL+9}" y="18" fill="${ink}" font-size="11" font-weight="700">2024</text>
      <circle cx="${padL+70}" cy="14" r="5" fill="${c1}"/><text x="${padL+79}" y="18" fill="${ink}" font-size="11" font-weight="700">2025</text>`;
    items.forEach((it, idx) => {
      const y = 38 + idx * 36 + 14;
      dSvg += `<line x1="${padL}" y1="${y}" x2="${dW-padR}" y2="${y}" stroke="${line}" stroke-opacity="0.45"/>
        <text x="${padL-8}" y="${y+4}" text-anchor="end" fill="${ink}" font-size="11.5" font-weight="700">${esc(it.k)}</text>`;
      if (it.v24 != null && it.v25 != null){
        const diff = it.v25 - it.v24;
        const col = (m.lowerBetter ? diff > 0 : diff < 0) ? danger : ok;
        dSvg += `<line x1="${sx(it.v24)}" y1="${y}" x2="${sx(it.v25)}" y2="${y}" stroke="${col}" stroke-width="3"/>
          <text x="${dW-padR+6}" y="${y+4}" fill="${col}" font-size="11" font-weight="800">${diff>=0?'+':''}${esc(m.fmt(diff))}</text>`;
      }
      if (it.v24 != null) dSvg += `<circle cx="${sx(it.v24)}" cy="${y}" r="5.5" fill="${c0}"/>`;
      if (it.v25 != null) dSvg += `<circle cx="${sx(it.v25)}" cy="${y}" r="5.5" fill="${c1}"/>`;
    });
    dSvg += `</svg>`;

    // Subgroup Raincloud (IDEA-05) showing raw cell dispersion across the 190 cells
    const cellVals = fp.map((r, i) => ({ v: m.calc(r), r, j: ((i*37)%100)/100 })).filter(x => Number.isFinite(x.v) && x.v >= 0).sort((a,b)=>a.v-b.v);
    const cMax = Math.max(1, cellVals[Math.min(cellVals.length-1, Math.floor(cellVals.length*0.97))]?.v || 1) * 1.1;
    const med = cellVals[Math.floor(cellVals.length*0.5)]?.v || 0;
    const rW = 400, rH = 250, rX0 = 24, rX1 = rW - 18, rMid = 115;
    const rx = v => rX0 + Math.min(1, v / cMax) * (rX1 - rX0);
    const bins = 36, bw = cMax / 12, dens = []; let maxD = 0;
    for (let b = 0; b <= bins; b++){
      const xv = (b/bins)*cMax; let d = 0;
      cellVals.forEach(c => { const z = (xv - c.v)/bw; d += Math.exp(-0.5*z*z); });
      dens.push(d); if (d > maxD) maxD = d;
    }
    const ptsPath = `M ${rx(0)} ${rMid} ` + dens.map((d,b)=>`L ${rx((b/bins)*cMax).toFixed(1)} ${(rMid - (d/Math.max(1e-6,maxD))*88).toFixed(1)}`).join(' ') + ` L ${rx(cMax)} ${rMid} Z`;
    let rSvg = `<svg viewBox="0 0 ${rW} ${rH}" style="width:100%;height:100%;min-height:220px;">
      <path d="${ptsPath}" fill="var(--acc-soft)" stroke="${c0}" stroke-width="1.8"/>
      <line x1="${rx(med)}" y1="24" x2="${rx(med)}" y2="${rH-26}" stroke="${danger}" stroke-width="2" stroke-dasharray="4 3"/>
      <text x="${rx(med)+5}" y="34" fill="${danger}" font-size="11" font-weight="800">Cell median ${esc(m.fmt(med))}</text>`;
    cellVals.forEach(c => {
      const y = rMid + 12 + c.j * 76;
      const col = c.r.rural === 'Rural' ? c1 : c0;
      rSvg += `<circle cx="${rx(c.v).toFixed(1)}" cy="${y.toFixed(1)}" r="3.1" fill="${col}" fill-opacity="0.62"><title>${esc(c.r.county)} · ${esc(c.r.product)} · ${esc(c.r.age)} (${c.r.year}): ${esc(m.fmt(c.v))}</title></circle>`;
    });
    rSvg += `<text x="${rX0}" y="${rH-8}" fill="${ink2}" font-size="10.5">0</text>
      <text x="${rX1}" y="${rH-8}" text-anchor="end" fill="${ink2}" font-size="10.5">${esc(m.fmt(cMax))}</text>
      <circle cx="${rX0+6}" cy="${rH-24}" r="3.5" fill="${c0}"/><text x="${rX0+14}" y="${rH-20}" fill="${ink2}" font-size="10.5">Urban cells</text>
      <circle cx="${rX0+96}" cy="${rH-24}" r="3.5" fill="${c1}"/><text x="${rX0+104}" y="${rH-20}" fill="${ink2}" font-size="10.5">Rural cells (${cellVals.length} total)</text>
    </svg>`;

    body.innerHTML = `
      <div class="cascade-strip">${steps.map(x => `<div class="casc-step ${st.measure===x.bind?'active':''}" data-bind-m="${x.bind}">
        <span class="cs-lbl">${esc(x.lbl)}</span>
        <span class="cs-val">${esc(x.val)}</span>
        <span style="font-size:11px;color:var(--ink-2);">${esc(x.sub)}</span>
        <div class="cs-bar"><div class="cs-fill" style="width:${Math.max(4,x.pct).toFixed(1)}%;background:${x.col};"></div></div>
      </div>`).join('')}</div>
      <div class="panel-grid" style="${shell.state.opts.pb_raincloud_dist?'':'grid-template-columns:1fr;'}">
        <div class="panel-card">
          <h3><span>Equity Dumbbell · ${esc(m.lbl)}${adj?' (Age-Adjusted)':''}</span><small>Grouped by ${esc(st.groupBy)} · Click cascade cards above to swap measure</small></h3>
          ${dSvg}
        </div>
        ${shell.state.opts.pb_raincloud_dist ? `<div class="panel-card">
          <h3><span>Raw Subgroup Cell Raincloud (Micah Allen)</span><small>Exposes Rural/Age dispersion hidden behind averages</small></h3>
          ${rSvg}
        </div>` : ''}
      </div>`;

    body.querySelectorAll('[data-bind-m]').forEach(el => {
      el.addEventListener('mouseenter', () => preview(`Switch Equity Measure to ${MEASURES[el.dataset.bindM].lbl}`));
      el.addEventListener('mouseleave', () => preview(''));
      el.addEventListener('click', () => { st.measure = el.dataset.bindM; GeminiUX.Sound.chime(3); shell.renderDrawer(); refreshAll(); });
    });
  }

  function renderClaimsLens(body){
    const fc = DATA.claims.filter(c => st.productFilter==='ALL' || c.prod===st.productFilter);
    const ink = getCss('--ink'), ink2 = getCss('--ink-muted'), line = getCss('--line');
    const prods = ['Medicare Advantage','Commercial','Medicaid'].filter(p => fc.some(c=>c.prod===p));
    const svcsAll = Array.from(new Set(fc.map(c=>c.svc)));
    const svcTotals = svcsAll.map(sv => ({ sv, tot: fc.filter(c=>c.svc===sv).reduce((a,c)=>a+c.allowed,0) })).sort((a,b)=>b.tot-a.tot);
    const topSvcs = svcTotals.slice(0, 7).map(x=>x.sv);
    const svcCol = sv => getCss('--c' + (Math.max(0, topSvcs.indexOf(sv)) % 8));

    // IDEA-17: 2D Proportional Marimekko (width = product allowed share, height = service mix)
    const totAllowed = fc.reduce((a,c)=>a+c.allowed, 0) || 1;
    const mW = 540, mH = 320, padT = 30, padB = 34, padL = 12, padR = 12;
    const usableW = mW - padL - padR - (prods.length - 1) * 6;
    const usableH = mH - padT - padB;
    let curX = padL;
    let mSvg = `<svg viewBox="0 0 ${mW} ${mH}" style="width:100%;height:100%;min-height:280px;" role="img" aria-label="Claims Cost Marimekko">`;
    prods.forEach(pr => {
      const pRows = fc.filter(c => c.prod === pr);
      const pTot = pRows.reduce((a,c)=>a+c.allowed, 0);
      const pOop = pRows.reduce((a,c)=>a+c.member, 0);
      const colW = Math.max(48, (pTot / totAllowed) * usableW);
      mSvg += `<text x="${curX + colW/2}" y="14" text-anchor="middle" fill="${ink}" font-size="11.5" font-weight="800">${esc(pr.replace('Medicare Advantage','Medicare Adv.'))}</text>
        <text x="${curX + colW/2}" y="26" text-anchor="middle" fill="${ink2}" font-size="10">$${(pTot/1e6).toFixed(2)}M (${(pTot/totAllowed*100).toFixed(0)}%)</text>`;
      let curY = padT;
      const buckets = topSvcs.map(sv => {
        const sr = pRows.filter(c=>c.svc===sv);
        return { sv, val: sr.reduce((a,c)=>a+c.allowed,0), oop: sr.reduce((a,c)=>a+c.member,0) };
      });
      const otherVal = pTot - buckets.reduce((a,b)=>a+b.val,0);
      if (otherVal > 1) buckets.push({ sv:'Other services', val:otherVal, oop:0 });
      buckets.forEach((b, bi) => {
        const bh = (b.val / Math.max(1, pTot)) * usableH;
        if (bh < 1) return;
        const fill = bi < topSvcs.length ? svcCol(b.sv) : getCss('--ink-muted');
        const oopShare = b.val ? (b.oop / b.val * 100) : 0;
        mSvg += `<rect x="${curX}" y="${curY}" width="${colW}" height="${Math.max(1, bh - 1.5)}" rx="3" fill="${fill}" fill-opacity="0.86">
          <title>${esc(pr)} · ${esc(b.sv)}: $${Math.round(b.val).toLocaleString()} (${(b.val/pTot*100).toFixed(1)}% of ${esc(pr)}, Member OOP ${oopShare.toFixed(1)}%)</title>
        </rect>`;
        if (bh > 22 && colW > 68){
          const lbl = b.sv.replace('Emergency department visit','ED Visit').replace('Behavioral health visit','Behav. Health').replace('Primary care visit','Primary Care').replace('Outpatient surgery','Outpt Surgery').replace('Specialist visit','Specialist');
          mSvg += `<text x="${curX+6}" y="${curY+14}" fill="#ffffff" font-size="10.5" font-weight="700">${esc(lbl)}${shell.state.opts.pb_oop_overlay && oopShare > 0.5 ? ` · OOP ${oopShare.toFixed(0)}%` : ''}</text>`;
        }
        curY += bh;
      });
      if (shell.state.opts.pb_oop_overlay){
        mSvg += `<text x="${curX + colW/2}" y="${mH-10}" text-anchor="middle" fill="${ink}" font-size="10.5" font-weight="700">OOP ${(pOop/Math.max(1,pTot)*100).toFixed(1)}%</text>`;
      }
      curX += colW + 6;
    });
    mSvg += `</svg>`;

    // IDEA-18: Stephen Few 3-Band Folded Horizon Sparklines (24 months)
    const months = Array.from(new Set(fc.map(c=>c.m))).sort();
    const isHorizon = !!shell.state.opts.pb_horizon_bands;
    const hRowsHtml = svcTotals.slice(0, 8).map(x => {
      const series = months.map(mo => fc.filter(c=>c.svc===x.sv && c.m===mo).reduce((a,c)=>a+c.allowed,0));
      const maxS = Math.max(1, ...series);
      const sw = 260, sh = 28;
      let svg = `<svg viewBox="0 0 ${sw} ${sh}" style="width:100%;height:28px;display:block;border-radius:4px;background:var(--bg-soft);">`;
      if (isHorizon){
        // 3 folded bands: 0..33%, 33..66%, 66..100% layered with rising opacity
        const bandCols = ['rgba(29,95,214,0.28)','rgba(29,95,214,0.56)','rgba(29,95,214,0.92)'];
        [0,1,2].forEach(b => {
          const lo = b / 3, hi = (b + 1) / 3;
          const pts = series.map((v, i) => {
            const norm = v / maxS;
            const bv = Math.max(0, Math.min(1, (norm - lo) / (hi - lo)));
            return `${(i/(Math.max(1,series.length-1))*sw).toFixed(1)},${(sh - bv * sh).toFixed(1)}`;
          }).join(' ');
          svg += `<polygon points="0,${sh} ${pts} ${sw},${sh}" fill="${bandCols[b]}"/>`;
        });
      } else {
        const pts = series.map((v, i) => `${(i/(Math.max(1,series.length-1))*sw).toFixed(1)},${(sh - (v/maxS)*(sh-4) - 2).toFixed(1)}`).join(' ');
        svg += `<polyline points="${pts}" fill="none" stroke="${getCss('--acc')}" stroke-width="1.8"/>`;
      }
      svg += `</svg>`;
      return `<div class="h-row"><span class="h-lbl" title="${esc(x.sv)}">${esc(x.sv)}</span>${svg}<span class="h-val">$${(x.tot/1e3).toFixed(0)}k</span></div>`;
    }).join('');

    const svcLeg = `<div style="display:flex;flex-wrap:wrap;gap:6px 10px;font-size:11px;padding-top:4px;border-top:1px solid var(--line);">
      ${topSvcs.map(sv=>`<span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:9px;height:9px;border-radius:2px;background:${svcCol(sv)};display:inline-block;"></span>${esc(sv)}</span>`).join('')}
      <span style="display:inline-flex;align-items:center;gap:4px;"><span style="width:9px;height:9px;border-radius:2px;background:var(--ink-muted);display:inline-block;"></span>Other services</span>
    </div>`;

    body.innerHTML = `<div class="panel-grid">
      <div class="panel-card">
        <h3><span>Proportional Claims Cost Marimekko (Datawrapper)</span><small>Width = Product Spend Share · Height = Service Mix · 2024-2025</small></h3>
        ${mSvg}
        ${svcLeg}
      </div>
      <div class="panel-card">
        <h3><span>${isHorizon?'3-Band Folded Horizon Strips (Stephen Few)':'Standard 24-Month Sparklines'}</span><small>2024-01 → 2025-12 by Service Line</small></h3>
        <div class="horizon-list">${hRowsHtml}</div>
      </div>
    </div>`;
  }

  function renderBustersLens(body){
    const shielded = !!shell.state.opts.pb_quarantine_busters;
    const netImpact = DATA.holds.reduce((a,h)=>a+h.impact, 0);
    const byCode = {};
    DATA.holds.forEach(h => { byCode[h.code] = (byCode[h.code] || 0) + 1; });
    const filteredHolds = st.holdFilter === 'ALL' ? DATA.holds : DATA.holds.filter(h => h.code === st.holdFilter);
    const ink = getCss('--ink'), c0 = getCss('--c0'), c2 = getCss('--c2'), warn = getCss('--warn');

    // Semantic Star-Schema Lineage SVG
    const linSvg = `<svg viewBox="0 0 540 160" style="width:100%;height:155px;display:block;">
      <defs><marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="${c0}"/></marker></defs>
      <line x1="150" y1="45" x2="215" y2="45" stroke="${c0}" stroke-width="2" marker-end="url(#arr)"/>
      <line x1="150" y1="55" x2="215" y2="115" stroke="${c0}" stroke-width="2" marker-end="url(#arr)"/>
      <line x1="395" y1="45" x2="335" y2="45" stroke="${c2}" stroke-width="2" marker-end="url(#arr)"/>
      <line x1="395" y1="115" x2="335" y2="115" stroke="${warn}" stroke-width="2" stroke-dasharray="4 3" marker-end="url(#arr)"/>
      <rect x="14" y="24" width="136" height="44" rx="8" fill="var(--acc-soft)" stroke="${c0}" stroke-width="1.6"/>
      <text x="82" y="43" text-anchor="middle" fill="${ink}" font-size="11.5" font-weight="800">fact_member_year</text>
      <text x="82" y="58" text-anchor="middle" fill="var(--ink-2)" font-size="9.5">190 rows · MM denom</text>
      <rect x="218" y="24" width="114" height="44" rx="8" fill="var(--ok-soft)" stroke="${c2}" stroke-width="1.6"/>
      <text x="275" y="43" text-anchor="middle" fill="${ink}" font-size="11.5" font-weight="800">dim_product</text>
      <text x="275" y="58" text-anchor="middle" fill="var(--ink-2)" font-size="9.5">COM / MA / MCD</text>
      <rect x="218" y="94" width="114" height="44" rx="8" fill="var(--ok-soft)" stroke="${c2}" stroke-width="1.6"/>
      <text x="275" y="113" text-anchor="middle" fill="${ink}" font-size="11.5" font-weight="800">dim_county</text>
      <text x="275" y="128" text-anchor="middle" fill="var(--ink-2)" font-size="9.5">7 counties · Dep 1-5</text>
      <rect x="398" y="24" width="128" height="44" rx="8" fill="var(--acc-soft)" stroke="${c0}" stroke-width="1.6"/>
      <text x="462" y="43" text-anchor="middle" fill="${ink}" font-size="11.5" font-weight="800">fact_claim</text>
      <text x="462" y="58" text-anchor="middle" fill="var(--ink-2)" font-size="9.5">894 monthly rows</text>
      <rect x="398" y="94" width="128" height="44" rx="8" fill="${shielded?'var(--ok-soft)':'var(--danger-soft)'}" stroke="${shielded?'var(--ok)':'var(--danger)'}" stroke-width="2"/>
      <text x="462" y="113" text-anchor="middle" fill="${ink}" font-size="11.5" font-weight="800">DERPYBase Gate</text>
      <text x="462" y="128" text-anchor="middle" fill="var(--ink-2)" font-size="9.5">${DATA.holds.length} holds (${shielded?'SHIELDED':'BYPASSED!'})</text>
    </svg>`;

    body.innerHTML = `
      <div class="buster-banner ${shielded?'':'unshielded'}">
        <div style="flex:1;min-width:240px;">
          <b style="font-size:13.5px;">${shielded ? 'DERPYBase Quarantine Gate ACTIVE — 45 Algorithm Busters Held Safely' : 'WARNING: Quarantine Gate OFF — 45 Algorithm Busters Corrupting Live Metrics!'}</b>
          <div style="font-size:12px;color:var(--ink-2);margin-top:2px;">
            Net synthetic dollar distortion: <b>${netImpact>=0?'+$':'-$'}${Math.abs(Math.round(netImpact)).toLocaleString()}</b> across 42 Cedar Valley planted holds + 3 Gemini P50 stress busters (<code>HOLD-DUP-STAY</code>, <code>HOLD-RETRO-CHURN</code>, <code>HOLD-ZERO-DENOM</code>).
          </div>
        </div>
        <button type="button" id="btnToggleGateMain" class="btn primary">${shielded ? 'Simulate Unshielded Load (Turn Gate OFF)' : 'Restore DERPYBase Gate (Quarantine ON)'}</button>
      </div>
      <div class="panel-card">
        <h3><span>Semantic Star-Schema & Hold Gate Lineage</span><small>From edges-examples.csv + holds-examples.csv (P50)</small></h3>
        ${linSvg}
      </div>
      <div class="panel-card" style="flex:1;">
        <h3><span>Algorithm-Buster Hold Ledger (${filteredHolds.length} shown)</span><small>Click a hold family chip to filter</small></h3>
        <div class="hold-chips">
          <button type="button" class="btn ${st.holdFilter==='ALL'?'active':''}" data-hf="ALL" style="min-height:26px;font-size:11px;">All (${DATA.holds.length})</button>
          ${Object.entries(byCode).map(([k,v])=>`<button type="button" class="btn ${st.holdFilter===k?'active':''}" data-hf="${esc(k)}" style="min-height:26px;font-size:11px;">${esc(k)} (${v})</button>`).join('')}
        </div>
        <div class="dt-wrap" style="max-height:240px;">
          <table class="dt"><thead><tr><th>Key</th><th>Hold Rule</th><th>Origin</th><th>Bad Value</th><th>Est. $ Impact</th><th>Reason</th></tr></thead>
          <tbody>${filteredHolds.map(h=>`<tr><td><code>${esc(h.key)}</code></td><td><b>${esc(h.code)}</b></td><td>${esc(h.origin)}</td><td><code>${esc(h.value)}</code></td><td style="color:${h.impact<0?'var(--warn)':'var(--danger)'};font-weight:700;">${h.impact>=0?'+$':'-$'}${Math.abs(h.impact).toLocaleString()}</td><td>${esc(h.reason)}</td></tr>`).join('')}</tbody></table>
        </div>
      </div>`;

    body.querySelector('#btnToggleGateMain').addEventListener('click', () => {
      shell.setOpt('pb_quarantine_busters', !shell.state.opts.pb_quarantine_busters);
      shell.renderDrawer();
    });
    body.querySelectorAll('[data-hf]').forEach(b => b.addEventListener('click', () => {
      st.holdFilter = b.dataset.hf; refreshAll();
    }));
  }

  // 250,000-Mark WebGL2 Clinical Telemetry & P50 Quarantine Force-Field Engine
  const pbGpuDeck = document.getElementById('pbGpuDeck');
  const pbGpuCanvas = document.getElementById('pbGpuCanvas');
  let syncGpuControls = () => {};
  const gpu = GeminiGPU.createEngine(pbGpuCanvas, {
    pieceId: 'personal-best',
    gpuEffects: DATA.gpuEffects,
    onTelemetryUpdate(){ syncGpuControls(); updateGpuBadge(); }
  });
  syncGpuControls = GeminiGPU.wireHeaderControls(shell, 'pb_gpu_telemetry', 'pb_gpu_arcade', gpu);

  const GPU_BUDGET = (DATA.gpuEffects && DATA.gpuEffects.desk && DATA.gpuEffects.desk.mark_budget) || 250000;
  const gP01 = new Float32Array(GPU_BUDGET * 4);
  const gP23 = new Float32Array(GPU_BUDGET * 4);
  const gCol = new Float32Array(GPU_BUDGET * 4);
  const gMeta = new Float32Array(GPU_BUDGET * 4);
  const gR0 = new Float32Array(GPU_BUDGET);
  const gR1 = new Float32Array(GPU_BUDGET);
  const gR2 = new Float32Array(GPU_BUDGET);
  (function initPbNoise(){
    let s = 20261220;
    const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    for (let i = 0; i < GPU_BUDGET; i++){
      gR0[i] = rnd(); gR1[i] = rnd(); gR2[i] = rnd();
    }
  })();

  function resizePbGpu(){
    if (!gpu.ok) return;
    const r = pbGpuDeck.getBoundingClientRect();
    gpu.resize(Math.max(300, r.width), Math.max(120, r.height));
  }

  function updateGpuBadge(){
    const on = !!shell.state.opts.pb_gpu_telemetry && gpu.ok;
    pbGpuDeck.classList.toggle('hidden-gpu', !on);
    const el = document.getElementById('pbGpuStatus');
    if (el){
      const t = gpu.telemetry;
      const hw = t.webgpuAvailable ? 'WebGPU + WebGL2' : t.backend;
      el.textContent = `${hw} · ${(t.markCount/1000).toFixed(0)}k marks · ${t.look === 'arcade' ? 'Arcade Neon' : 'Desk Glass'}`;
    }
  }

  function rebuildPbGpu(){
    updateGpuBadge();
    if (!gpu.ok || !shell.state.opts.pb_gpu_telemetry) return;
    const titleEl = document.getElementById('pbGpuTitle');
    const lblEl = document.getElementById('pbGpuLabels');
    // Vivid calibrated telemetry palette for the obsidian GPU oscilloscope deck
    const c0 = [0.35, 0.65, 1.00];   // Sapphire
    const c1 = [1.00, 0.56, 0.22];   // Amber-orange
    const c2 = [0.16, 0.86, 0.74];   // Emerald-teal
    const c3 = [0.74, 0.50, 1.00];   // Violet
    const c5 = [1.00, 0.78, 0.24];   // Gold OOP
    const danger = [1.00, 0.34, 0.38]; // Crimson buster

    if (st.lens === 'equity'){
      // Lens 1: 250k-particle 6-Stage Care Equity Cascade Flow
      const fp = DATA.pop.filter(r => st.productFilter==='ALL' || r.product===st.productFilter);
      const s = sumPop(fp);
      const adj = !!shell.state.opts.pb_age_adjust;
      titleEl.textContent = `GPU Care Equity Cascade · 250,000 Member-Month Streams (${adj ? 'Age-Adjusted' : 'Crude'} · ${st.productFilter})`;
      lblEl.innerHTML = '<span>1 · Enrolled</span><span>2 · Chronic</span><span>3 · Diabetes</span><span>4 · Wellness</span><span>5 · ED Visits</span><span>6 · 30d Readmits</span>';
      const stageX = [0.05, 0.23, 0.41, 0.59, 0.77, 0.95];
      const stageHalf = [0.27, 0.23, 0.16, 0.20, 0.14, 0.08];
      const stageCols = [c0, c3, c5, c2, c1, danger];
      const weights = [s.rows, s.conds, Math.max(100, s.diabetes * 3), s.wellness, Math.max(100, s.ed * 2), Math.max(80, s.readmits * 8)];
      const totW = weights.reduce((a,b)=>a+b, 0) || 1;
      let cursor = 0;
      for (let seg = 0; seg < 5 && cursor < GPU_BUDGET; seg++){
        const alloc = seg === 4 ? (GPU_BUDGET - cursor) : Math.max(18000, Math.round((weights[seg] / totW) * GPU_BUDGET));
        const x0 = stageX[seg], x3 = stageX[seg + 1];
        const h0 = stageHalf[seg] * (adj ? 0.88 : 1.0), h3 = stageHalf[seg + 1] * (adj ? 0.88 : 1.0);
        const col = stageCols[seg + 1];
        for (let k = 0; k < alloc && cursor < GPU_BUDGET; k++, cursor++){
          const i4 = cursor * 4;
          const u = gR1[cursor] * 2.0 - 1.0;
          const y0 = 0.50 + u * h0;
          const y3 = 0.50 + u * h3;
          const mx = (x0 + x3) * 0.5;
          gP01[i4+0] = x0; gP01[i4+1] = y0; gP01[i4+2] = mx; gP01[i4+3] = y0;
          gP23[i4+0] = mx; gP23[i4+1] = y3; gP23[i4+2] = x3; gP23[i4+3] = y3;
          gCol[i4+0] = col[0]; gCol[i4+1] = col[1]; gCol[i4+2] = col[2]; gCol[i4+3] = 0.26 * (0.55 + gR2[cursor] * 0.65);
          gMeta[i4+0] = gR0[cursor]; gMeta[i4+1] = 0.30 + gR2[cursor] * 0.65; gMeta[i4+2] = 1.65 + gR1[cursor] * 1.4; gMeta[i4+3] = seg >= 3 ? 1.0 : 0.0;
        }
      }
      gpu.setBarrier(0.0, true);
      gpu.setHotspots(stageX.map((x, i) => ({ x, y: 0.50, r: 0.13, w: i === 4 ? 0.62 : 0.42, rgb: stageCols[i] })));
      gpu.uploadParticles(gP01, gP23, gCol, gMeta, cursor, 0, false);
    } else if (st.lens === 'claims'){
      // Lens 2: 250k-mark Claims Spend & Out-of-Pocket Density Galaxy
      const fc = DATA.claims.filter(c => st.productFilter==='ALL' || c.prod===st.productFilter);
      const oopOn = !!shell.state.opts.pb_oop_overlay;
      titleEl.textContent = `GPU Claims Density Galaxy · 250,000 Dollar-Weighted Claims (${fc.length} service-month cells${oopOn ? ' · Gold OOP Ring' : ''})`;
      lblEl.innerHTML = '<span>Medicare Advantage ($6.42M)</span><span>Commercial ($5.47M · 12.1% OOP)</span><span>Medicaid ($1.78M)</span><span>24-Month Spend Galaxy</span>';
      const prods = ['Medicare Advantage','Commercial','Medicaid'];
      const prodX = { 'Medicare Advantage': 0.22, 'Commercial': 0.54, 'Medicaid': 0.83 };
      const prodCol = { 'Medicare Advantage': c0, 'Commercial': c3, 'Medicaid': c2 };
      const totA = fc.reduce((a,c)=>a+c.allowed, 0) || 1;
      let cursor = 0;
      const byP = prods.map(pr => {
        const sub = fc.filter(c=>c.prod===pr);
        const allow = sub.reduce((a,c)=>a+c.allowed,0);
        const oop = sub.reduce((a,c)=>a+c.member,0);
        return { pr, allow, oopShare: allow ? oop / allow : 0 };
      }).filter(x => x.allow > 0);
      for (let pi = 0; pi < byP.length && cursor < GPU_BUDGET; pi++){
        const bp = byP[pi];
        const alloc = pi === byP.length - 1 ? (GPU_BUDGET - cursor) : Math.max(18000, Math.round((bp.allow / totA) * GPU_BUDGET));
        const cx = prodX[bp.pr] || 0.5;
        const baseCol = prodCol[bp.pr] || c0;
        for (let k = 0; k < alloc && cursor < GPU_BUDGET; k++, cursor++){
          const i4 = cursor * 4;
          const isOop = oopOn && gR2[cursor] < bp.oopShare * 1.6;
          const col = isOop ? c5 : baseCol;
          const ringR = isOop ? (0.76 + gR1[cursor] * 0.28) : (0.12 + Math.sqrt(gR1[cursor]) * 0.82);
          const rx = 0.115 * ringR, ry = 0.30 * ringR;
          gP01[i4+0] = cx; gP01[i4+1] = 0.50; gP01[i4+2] = cx; gP01[i4+3] = 0.50;
          gP23[i4+0] = rx; gP23[i4+1] = ry; gP23[i4+2] = 0; gP23[i4+3] = 0;
          gCol[i4+0] = col[0]; gCol[i4+1] = col[1]; gCol[i4+2] = col[2]; gCol[i4+3] = isOop ? 0.45 : 0.24;
          gMeta[i4+0] = gR0[cursor]; gMeta[i4+1] = 0.25 + gR2[cursor] * 0.55; gMeta[i4+2] = isOop ? 2.3 : (1.5 + gR1[cursor] * 1.3); gMeta[i4+3] = isOop ? 2.0 : 0.0;
        }
      }
      gpu.setBarrier(0.0, true);
      gpu.setHotspots(byP.map(bp => ({ x: prodX[bp.pr] || 0.5, y: 0.50, r: 0.17, w: 0.58, rgb: prodCol[bp.pr] || c0 })));
      gpu.uploadParticles(gP01, gP23, gCol, gMeta, cursor, 1, true);
    } else {
      // Lens 3: 250k-mark Interactive P50 Quarantine Force-Field Barrier Simulator!
      const shielded = !!shell.state.opts.pb_quarantine_busters;
      titleEl.textContent = shielded
        ? 'GPU P50 Quarantine Barrier · SHIELDED (250k Claims · 45 Busters Deflected)'
        : 'GPU P50 Quarantine Barrier · BREACHED! (45 Algorithm Busters Flooding KPI Pool)';
      lblEl.innerHTML = shielded
        ? '<span>Incoming Claims Stream</span><span>Quarantine Trap (45 Holds Held)</span><span style="border-color:#2dd4bf;color:#2dd4bf;">DERPYBase Gate ACTIVE</span><span>Clean Semantic KPIs</span>'
        : '<span>Incoming Claims Stream</span><span style="border-color:#f87171;color:#f87171;">GATE BYPASSED!</span><span style="border-color:#f87171;color:#f87171;">+$271,626 Phantom Spend Breach</span>';
      const bx = 0.62;
      const busterCount = Math.round(GPU_BUDGET * 0.24);
      for (let i = 0; i < GPU_BUDGET; i++){
        const i4 = i * 4;
        const isBuster = i < busterCount;
        const y0 = 0.16 + gR1[i] * 0.68;
        const y3 = isBuster ? (0.18 + gR2[i] * 0.64) : (0.24 + gR1[i] * 0.52);
        const col = isBuster ? danger : (gR2[i] > 0.45 ? c0 : c2);
        gP01[i4+0] = 0.03; gP01[i4+1] = y0;
        gP01[i4+2] = 0.34; gP01[i4+3] = y0 + (gR2[i] - 0.5) * 0.14;
        gP23[i4+0] = 0.74; gP23[i4+1] = y3;
        gP23[i4+2] = 0.97; gP23[i4+3] = y3;
        gCol[i4+0] = col[0]; gCol[i4+1] = col[1]; gCol[i4+2] = col[2];
        gCol[i4+3] = isBuster ? 0.55 : 0.24;
        gMeta[i4+0] = gR0[i];
        gMeta[i4+1] = isBuster ? (0.48 + gR2[i] * 0.45) : (0.28 + gR2[i] * 0.42);
        gMeta[i4+2] = isBuster ? (2.1 + gR1[i] * 1.5) : (1.4 + gR1[i] * 1.2);
        gMeta[i4+3] = isBuster ? 1.0 : 0.0;
      }
      gpu.setBarrier(bx, shielded);
      gpu.setHotspots(shielded
        ? [{ x: 0.48, y: 0.50, r: 0.18, w: 0.54, rgb: c5 }, { x: 0.84, y: 0.50, r: 0.20, w: 0.48, rgb: c2 }]
        : [{ x: 0.64, y: 0.50, r: 0.22, w: 0.78, rgb: danger }, { x: 0.85, y: 0.50, r: 0.24, w: 0.72, rgb: danger }]);
      gpu.uploadParticles(gP01, gP23, gCol, gMeta, GPU_BUDGET, 2, false);
    }
    syncGpuControls();
  }

  function refreshAll(){
    document.querySelectorAll('[data-lens]').forEach(b => b.classList.toggle('on', b.dataset.lens === st.lens));
    renderKPIs();
    const body = document.getElementById('atlasBody');
    if (st.lens === 'equity') renderEquityLens(body);
    else if (st.lens === 'claims') renderClaimsLens(body);
    else renderBustersLens(body);
    rebuildPbGpu();
  }

  function tick(ts){
    // Obsidian GPU telemetry deck always renders with crisp dark-backdrop shader blending
    if (gpu.ok && shell.state.opts.pb_gpu_telemetry) gpu.render(ts, true, shell.state.calm);
    requestAnimationFrame(tick);
  }

  window.addEventListener('resize', () => { resizePbGpu(); refreshAll(); });
  if (window.ResizeObserver) new ResizeObserver(() => resizePbGpu()).observe(pbGpuDeck);
  resizePbGpu();
  syncGpuControls();
  refreshAll();
  requestAnimationFrame(tick);
})();
"""

    os.makedirs(out_dir, exist_ok=True)
    html = wrap_html(
        title="Personal Best · Cedar Valley Clinical Equity & Integrity Atlas",
        subtitle="Original healthcare workbench · Care Cascade, Marimekko, Horizon & P50 Buster Audit",
        badge_text="SYNTHETIC + P50 BUSTERS",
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
