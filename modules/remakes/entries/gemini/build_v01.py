#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build Gemini's blind remake of V01: Patient journeys (DotFlow + Outflow + EventFlow + Semantic UX)."""
import csv, json, os
from shared_ui import wrap_html

def build_v01(repo_root, out_dir, ideas_by_id, options_rows, gpu_effects=None):
    jpath = os.path.join(repo_root, 'semantic-layer', 'ux', 'journeys', 'journeys.json')
    raw = json.load(open(jpath, encoding='utf-8'))
    focal = [it for it in raw['items'] if not it.get('lead')]

    # Intern repeated strings for compact lossless offline payload
    stages_order = ['walk','amb','uc','clinic','snf','door','wait','tests','treat','board','obs','ward','icu','xfer','home']
    s_idx = {s: i for i, s in enumerate(stages_order)}

    def intern_list(vals):
        uniq = sorted(set(vals))
        idx = {v: i for i, v in enumerate(uniq)}
        return uniq, idx

    channels, ch_i = intern_list(it['a']['channel'] for it in focal)
    conds, co_i = intern_list(it['a']['cond'] for it in focal)
    payers, pa_i = intern_list(it['a']['payer'] for it in focal)
    ages, ag_i = intern_list(it['a']['age_band'] for it in focal)
    outcomes, ou_i = intern_list(it['a']['outcome'] for it in focal)
    rets, re_i = intern_list(it['a']['ret'] for it in focal)
    dxs, dx_i = intern_list(it['a']['dx'] for it in focal)
    dx_descs = {it['a']['dx']: it['a']['dx_desc'] for it in focal}
    docs, dc_i = intern_list((it['a'].get('attending') or it['a'].get('ed_doc') or it['a'].get('pcp') or 'Unassigned') for it in focal)

    packed = []
    for it in focal:
        a = it['a']
        # Compact path: [stageIdx, relMinutes]
        path = [[s_idx.get(st, 14), round(t, 1)] for st, t in it['path']]
        doc = a.get('attending') or a.get('ed_doc') or a.get('pcp') or 'Unassigned'
        packed.append([
            it['id'],
            round(it['start'], 1),
            path,
            ch_i[a['channel']],
            int(a['esi']),
            co_i[a['cond']],
            pa_i[a['payer']],
            ag_i[a['age_band']],
            ou_i[a['outcome']],
            re_i[a['ret']],
            1 if a.get('early') else 0,
            a.get('door_to_provider') if a.get('door_to_provider') is not None else -1,
            round(float(a.get('allowed_total') or 0), 0),
            round(float(a.get('paid_total') or 0), 0),
            round(float(a.get('actual_days') or 0), 1),
            int(a.get('returns') or 0),
            a.get('waited_until_left') if a.get('waited_until_left') is not None else -1,
            int(a.get('hour') or 0),
            int(a.get('age') or 0),
            a.get('sex') or '',
            dx_i[a['dx']],
            dc_i[doc],
            int(a.get('target') or 60),
        ])

    # Semantic layer metadata (directly from healthcare-fields.csv + journeys schema)
    semantics = [
        {"field":"channel","label":"Entry channel","role":"dim","unit":"","grain":"patient","additivity":"categorical","expr":"fact_journey.channel","sensitivity":"synthetic","source":"semantic-layer/ux/journeys/journeys.json · a.channel","meaning":"How the patient first entered care during the intake week (Walk-in, Ambulance, Urgent care, Clinic, Nursing facility).","caveat":"Urgent care and Clinic patients may still be referred into the ER."},
        {"field":"esi","label":"ESI acuity (1-5)","role":"dim","unit":"level","grain":"patient","additivity":"ordinal","expr":"fact_journey.esi","sensitivity":"synthetic","source":"semantic-layer/ux/journeys/journeys.json · a.esi","meaning":"Emergency Severity Index triage tier: 1 = immediate life-saving, 5 = non-urgent.","caveat":"Targets: ESI 1=5m, ESI 2=10m, ESI 3=30m, ESI 4=60m, ESI 5=120m."},
        {"field":"cond","label":"Condition group","role":"dim","unit":"","grain":"patient","additivity":"categorical","expr":"dim_dx.condition_group","sensitivity":"synthetic","source":"semantic-layer/ux/journeys/journeys.json · a.cond","meaning":"Clinical grouping mapped from synthetic ICD-10 primary diagnosis.","caveat":"Synthetic distribution tuned for Pinwheel / Copperbeech care pathways."},
        {"field":"payer","label":"Payer","role":"dim","unit":"","grain":"patient","additivity":"categorical","expr":"dim_payer.code","sensitivity":"synthetic","source":"semantic-layer/ux/journeys/journeys.json · a.payer","meaning":"BB (Bluebird Commercial), HW (Harborwatch Medicare), EC (Evergreen Medicaid), NONE (Uninsured).","caveat":"Paid ratios come from Pinwheel reference rates; NONE pays 0%."},
        {"field":"age_band","label":"Age band","role":"dim","unit":"years","grain":"patient","additivity":"categorical","expr":"dim_patient.age_band","sensitivity":"synthetic","source":"semantic-layer/ux/journeys/journeys.json · a.age_band","meaning":"Patient age cohort at first contact (0, 1-17, 18-44, 45-64, 65+).","caveat":"65+ drives higher Ambulance arrival and Inpatient/SNF transfer rates."},
        {"field":"ret","label":"Return status","role":"flag","unit":"","grain":"patient","additivity":"categorical","expr":"flag_return_30d","sensitivity":"synthetic","source":"semantic-layer/ux/journeys/journeys.json · a.ret","meaning":"Whether the patient returned within 72h, bounced back after early step-down, or was readmitted within 30d.","caveat":"Highlights care-transition failures rather than routine follow-up."},
        {"field":"outcome","label":"30-day outcome","role":"dim","unit":"","grain":"patient","additivity":"categorical","expr":"fact_journey.outcome_30d","sensitivity":"synthetic","source":"semantic-layer/ux/journeys/journeys.json · a.outcome","meaning":"Disposition summarizing highest care level reached over the 30-day horizon.","caveat":"Includes Left Without Being Seen (LWBS) and inter-facility transfers."},
        {"field":"early","label":"Early step-down","role":"flag","unit":"bool","grain":"patient","additivity":"flag","expr":"actual_days < exp_days","sensitivity":"synthetic","source":"semantic-layer/ux/journeys/journeys.json · a.early","meaning":"Discharged earlier than expected inpatient length of stay (54 patients; 19 bounced back).","caveat":"Correlates strongly with 72h/30d return loops in Copperbeech."},
        {"field":"door_to_provider","label":"Door-to-provider wait","role":"measure","unit":"minutes","grain":"ER visit","additivity":"non-additive (median/mean)","expr":"median(door_to_provider)","sensitivity":"synthetic","source":"semantic-layer/ux/suite/data/journeys-steps.csv · door_to_provider","meaning":"Elapsed minutes from ER door arrival until provider evaluation begins.","caveat":"Right-skewed tail during evening surges; use median + IQR (Raincloud strip)."},
        {"field":"allowed_total","label":"Allowed dollars","role":"measure","unit":"USD","grain":"30d episode","additivity":"additive","expr":"sum(allowed_total)","sensitivity":"internal (synthetic)","source":"cedar-valley layer/fields.csv · allowed_amount","meaning":"Total 30-day medical allowed charges across ED, inpatient, and return encounters.","caveat":"Reversals net out; uninsured (NONE) still accrue billed-style allowed."},
        {"field":"paid_total","label":"Plan paid dollars","role":"measure","unit":"USD","grain":"30d episode","additivity":"additive","expr":"sum(paid_total)","sensitivity":"internal (synthetic)","source":"cedar-valley layer/fields.csv · paid_amount","meaning":"Dollars paid by the health plan over the 30-day episode.","caveat":"Paid = allowed * payer_ratio (0 for NONE)."},
        {"field":"actual_days","label":"Hospital length of stay","role":"measure","unit":"days","grain":"inpatient stay","additivity":"semi-additive","expr":"avg(actual_days) where admitted","sensitivity":"synthetic","source":"cedar-valley layer/fields.csv · stay_days","meaning":"Observed inpatient days for admitted patients (0 for outpatient/ER-only).","caveat":"Compare against expected days (exp_days) to detect early step-downs."},
        {"field":"returns","label":"Return visits (30d)","role":"measure","unit":"visits","grain":"patient","additivity":"additive","expr":"sum(returns)","sensitivity":"synthetic","source":"semantic-layer/ux/journeys/journeys.json · a.returns","meaning":"Count of unplanned return visits within 30 days of first contact (0, 1, or 2).","caveat":"Zero for patients with no bounce-back."},
        {"field":"waited_until_left","label":"LWBS wait before leaving","role":"measure","unit":"minutes","grain":"LWBS patient","additivity":"non-additive","expr":"median(waited_until_left)","sensitivity":"synthetic","source":"semantic-layer/ux/journeys/journeys.json · a.waited_until_left","meaning":"Minutes a patient waited in the ER before leaving without being seen (35 patients).","caveat":"Populated only for LWBS patients."},
    ]

    v01_opts = []
    for r in options_rows:
        if r['piece'] == 'v01-patient-journeys':
            idea = ideas_by_id.get(r['idea_id'], {})
            kind = 'look' if r['option_id'].endswith('_ux_look') else 'sound' if r['option_id'].endswith('_sound') else 'toggle'
            v01_opts.append({
                'option_id': r['option_id'], 'label': r['label'],
                'what_it_changes': r['what_it_changes'], 'default': r['default'],
                'idea_id': r['idea_id'], 'credit': idea.get('credit', ''), 'kind': kind
            })

    payload = {
        'stages': stages_order,
        'channels': channels, 'conds': conds, 'payers': payers, 'ages': ages,
        'outcomes': outcomes, 'rets': rets, 'dxs': dxs, 'dx_descs': dx_descs, 'docs': docs,
        'summary': raw['summary'],
        'patients': packed,
        'semantics': semantics,
        'options': v01_opts,
        'gpuEffects': gpu_effects or {},
    }

    extra_css = r"""
.v01-grid { flex:1; display:flex; flex-direction:column; gap:8px; min-height:0; }
.flow-stage { flex:1; position:relative; min-height:240px; overflow:hidden; }
.flow-stage canvas { position:absolute; inset:0; width:100%; height:100%; display:block; cursor:crosshair; }
.playback-bar {
  display:flex; align-items:center; gap:10px; padding:7px 12px;
  background:var(--bg-elev); border-top:1px solid var(--line); flex-shrink:0;
}
.playback-bar input[type="range"] { flex:1; accent-color:var(--acc); cursor:pointer; }
.clock-readout {
  font:700 13px/1 var(--mono); min-width:168px; color:var(--ink); font-variant-numeric:tabular-nums;
}
.sub-strips {
  display:grid; grid-template-columns:1fr 1fr; gap:8px; height:128px; flex-shrink:0;
}
.sub-strips.single { grid-template-columns:1fr; }
.sub-strips.hidden { display:none; }
.strip-card {
  background:var(--bg-elev); border:1px solid var(--line); border-radius:var(--r-md);
  padding:7px 10px; display:flex; flex-direction:column; min-height:0; position:relative;
}
.strip-head { display:flex; justify-content:space-between; align-items:center; font-size:11px; font-weight:700; color:var(--ink-2); margin-bottom:4px; }
.strip-card canvas { flex:1; width:100%; min-height:0; display:block; }
.legend-bar {
  display:flex; align-items:center; gap:10px; flex-wrap:wrap;
  padding:6px 12px; border-bottom:1px solid var(--line); background:var(--bg-soft); font-size:11.5px;
}
.leg-item { display:inline-flex; align-items:center; gap:5px; cursor:pointer; padding:2px 6px; border-radius:999px; border:1px solid transparent; }
.leg-item:hover { background:var(--bg-elev); border-color:var(--line-strong); }
.leg-item.dimmed { opacity:0.38; }
.leg-swatch { width:9px; height:9px; border-radius:50%; display:inline-block; }
.microscope {
  position:absolute; left:14px; top:48px; z-index:25; width:300px;
  background:var(--bg-elev); border:2px solid var(--acc); border-radius:var(--r-md);
  box-shadow:var(--shadow-lg); padding:10px 12px; display:none; font-size:12px;
}
.microscope.open { display:block; }
.microscope h4 { margin:0 0 6px; font-size:13px; display:flex; justify-content:space-between; align-items:center; }
.micro-kv { display:grid; grid-template-columns:96px 1fr; gap:3px 8px; font-size:11.5px; }
.micro-kv span:nth-child(odd) { color:var(--ink-muted); font-weight:600; }
.micro-steps { margin-top:8px; padding-top:6px; border-top:1px solid var(--line); display:flex; flex-wrap:wrap; gap:4px; }
.step-pill { font:600 10.5px/1.2 var(--mono); padding:2px 6px; border-radius:4px; background:var(--bg-soft); border:1px solid var(--line); }
"""

    stage_html = r"""
<div class="kpi-strip" id="kpiStrip"></div>
<div class="viz-wrap">
  <div class="v01-grid">
    <div class="viz-card">
      <div class="legend-bar" id="legendBar" aria-label="Active semantic color legend"></div>
      <div class="flow-stage" id="flowStage">
        <canvas id="flowGpuCanvas" style="z-index:1;pointer-events:none;" aria-hidden="true"></canvas>
        <canvas id="flowCanvas" style="z-index:2;" aria-label="Interactive patient journey flow visualization"></canvas>
        <div class="microscope" id="microscope" role="region" aria-label="Selected patient microscope"></div>
      </div>
      <div class="playback-bar">
        <button type="button" id="btnPlay" class="btn primary" style="min-width:74px;">Pause</button>
        <button type="button" id="btnSpeed" class="btn" title="Playback speed">1x</button>
        <input type="range" id="scrubber" min="0" max="1000" value="180" aria-label="Timeline scrubber">
        <span class="clock-readout" id="clockReadout">Day 01 · 08:00</span>
        <button type="button" id="btnAlignQuick" class="btn" title="Toggle Wall Clock vs EventFlow Anchor Alignment">Wall Clock</button>
      </div>
    </div>
    <div class="sub-strips" id="subStrips">
      <div class="strip-card" id="rainCard">
        <div class="strip-head"><span>Door-to-Provider Wait · Raincloud (Micah Allen)</span><span id="rainStats"></span></div>
        <canvas id="rainCanvas"></canvas>
      </div>
      <div class="strip-card" id="surgeCard">
        <div class="strip-head"><span>24h Arrival Surge Ribbon (FlowingData)</span><span id="surgeStats"></span></div>
        <canvas id="surgeCanvas"></canvas>
      </div>
    </div>
  </div>
</div>
"""

    hud_html = r"""
<div class="hud-bar" id="hudBar">
  <button type="button" class="hud-chip" data-hud-shelf="color"><span class="slot-k">Color</span><b id="hudColorVal">Entry channel</b></button>
  <button type="button" class="hud-chip" data-hud-shelf="size"><span class="slot-k">Size</span><b id="hudSizeVal">Uniform</b></button>
  <button type="button" class="hud-chip" data-hud-shelf="filter"><span class="slot-k">Cohort</span><b id="hudFilterVal">All (1,414)</b></button>
  <button type="button" class="hud-chip" id="hudOptBtn"><span class="slot-k">Ideas</span><b>Options</b></button>
  <button type="button" class="hud-chip" id="hudStoryBtn"><span class="slot-k">Guide</span><b>Stories</b></button>
</div>
"""

    script_body = f"const DATA = {json.dumps(payload, separators=(',',':'))};\n" + r"""
(function(){
  'use strict';
  const esc = GeminiUX.esc;
  const PAYER_NAMES = { BB:'Bluebird Commercial', HW:'Harborwatch Medicare', EC:'Evergreen Medicaid', NONE:'Uninsured' };
  const STAGE_META = {
    walk:{lbl:'Walk-in',col:0,row:0,group:'Ways in'},
    amb:{lbl:'Ambulance',col:0,row:1,group:'Ways in'},
    uc:{lbl:'Urgent care',col:0,row:2,group:'Ways in'},
    clinic:{lbl:'Clinic',col:0,row:3,group:'Ways in'},
    snf:{lbl:'Nursing fac.',col:0,row:4,group:'Ways in'},
    door:{lbl:'ER Door',col:1,row:0.5,group:'Emergency'},
    wait:{lbl:'Waiting',col:1,row:1.6,group:'Emergency',target:35},
    tests:{lbl:'Labs / Img',col:1,row:2.7,group:'Emergency'},
    treat:{lbl:'ER Treat',col:1,row:3.8,group:'Emergency'},
    board:{lbl:'Boarding',col:1,row:4.7,group:'Emergency',target:12},
    obs:{lbl:'Observation',col:2,row:0.8,group:'Hospital'},
    ward:{lbl:'Inpatient',col:2,row:2.0,group:'Hospital'},
    icu:{lbl:'ICU',col:2,row:3.3,group:'Hospital',target:6},
    xfer:{lbl:'Transfer',col:2,row:4.5,group:'Hospital'},
    home:{lbl:'Home / Done',col:3,row:2.2,group:'Outcome'}
  };
  const PAL = ['--c0','--c1','--c2','--c3','--c4','--c5','--c6','--c7'];
  const getCss = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim() || '#2563eb';
  const palette = () => PAL.map(getCss);

  // Decode packed patients into lightweight objects
  const P = DATA.patients.map((r, idx) => ({
    idx, id:r[0], start:r[1], path:r[2],
    channel:DATA.channels[r[3]], esi:'ESI '+r[4], esiNum:r[4],
    cond:DATA.conds[r[5]], payer:r[6] != null ? (PAYER_NAMES[DATA.payers[r[6]]] || DATA.payers[r[6]]) : '',
    payerCode:DATA.payers[r[6]], age_band:DATA.ages[r[7]], outcome:DATA.outcomes[r[8]],
    ret:DATA.rets[r[9]], early:r[10] ? 'Early step-down' : 'Standard stay', earlyBool:!!r[10],
    door_to_provider:r[11] >= 0 ? r[11] : null,
    allowed_total:r[12], paid_total:r[13], actual_days:r[14],
    returns:r[15], waited_until_left:r[16] >= 0 ? r[16] : null,
    hour:r[17], age:r[18], sex:r[19], dx:DATA.dxs[r[20]], dx_desc:DATA.dx_descs[DATA.dxs[r[20]]] || '',
    doc:DATA.docs[r[21]], target:r[22],
    jitterA: ((idx * 2654435761) % 1000) / 1000 * Math.PI * 2,
    jitterR: 0.25 + (((idx * 1597334677) % 1000) / 1000) * 0.72
  }));

  const COLOR_DIMS = ['channel','esi','ret','payer','cond','age_band','early','outcome'];
  const SIZE_FIELDS = ['uniform','allowed_total','door_to_provider','actual_days','returns'];
  const SIZE_LABELS = { uniform:'Uniform dot', allowed_total:'Allowed dollars', door_to_provider:'Door-to-provider wait', actual_days:'Hospital LOS days', returns:'30d return visits' };

  const st = {
    colorBy: 'channel',
    sizeBy: 'uniform',
    filterField: 'all',
    filterVal: 'ALL',
    hiddenCats: new Set(),
    playing: true,
    speed: 1,
    clockFrac: 0.16, // 0..1
    selectedId: null,
    activeStory: 's1',
    hoverPt: null,
  };

  const STORIES = [
    { id:'s1', title:'1. Full Intake Week (1,414 patients)', desc:'All five care channels streaming into Copperbeech Regional with Outflow outcome ribbons.', apply(){ st.colorBy='channel'; st.sizeBy='uniform'; st.filterField='all'; st.filterVal='ALL'; st.hiddenCats.clear(); shell.setOpt('v01_event_align', false); shell.setOpt('v01_outflow_ribbons', true); st.clockFrac=0.18; } },
    { id:'s2', title:'2. High-Acuity ER & Boarding Pressure', desc:'ESI 1-2 patients aligned to T=0 (EventFlow mode) with Mini Motorways bottleneck rings.', apply(){ st.colorBy='esi'; st.sizeBy='door_to_provider'; st.filterField='esi'; st.filterVal='ESI 1|ESI 2'; st.hiddenCats.clear(); shell.setOpt('v01_event_align', true); shell.setOpt('v01_bottleneck_rings', true); st.clockFrac=0.06; } },
    { id:'s3', title:'3. Early Step-Down Bounce-Backs', desc:'Highlights the 54 early discharges where 19 bounced back (35% return rate vs 3% baseline).', apply(){ st.colorBy='ret'; st.sizeBy='allowed_total'; st.filterField='early'; st.filterVal='Early step-down'; st.hiddenCats.clear(); shell.setOpt('v01_return_arcs', true); shell.setOpt('v01_event_align', true); st.clockFrac=0.45; } },
    { id:'s4', title:'4. Left Without Being Seen (LWBS) Tail', desc:'Isolates the 35 patients who waited past tolerance and left untreated; inspect wait tail below.', apply(){ st.colorBy='payer'; st.sizeBy='door_to_provider'; st.filterField='outcome'; st.filterVal='Left the ER without being seen'; st.hiddenCats.clear(); shell.setOpt('v01_raincloud_strip', true); shell.setOpt('v01_event_align', true); st.clockFrac=0.08; } }
  ];

  function filteredPatients(){
    return P.filter(p => {
      if (st.filterField !== 'all' && st.filterVal !== 'ALL'){
        const allowed = st.filterVal.split('|');
        if (!allowed.includes(String(p[st.filterField]))) return false;
      }
      if (st.hiddenCats.has(String(p[st.colorBy]))) return false;
      return true;
    });
  }

  function catList(dim){
    const counts = new Map();
    P.forEach(p => { const k = String(p[dim]); counts.set(k, (counts.get(k)||0)+1); });
    return Array.from(counts.entries()).sort((a,b)=>b[1]-a[1]).map(x=>x[0]);
  }

  function colorFor(val, cats){
    const cols = palette();
    if (st.colorBy === 'ret'){
      if (val === 'No return') return cols[2];
      if (val.includes('72')) return cols[1];
      if (val.includes('Bounced')) return cols[4];
      return cols[3];
    }
    const i = cats.indexOf(String(val));
    return cols[(i >= 0 ? i : 0) % cols.length];
  }

  // Stretched clock mapping: 0..1 -> minutes (-60 .. 43200) in wall clock, or (0 .. 14400) in EventFlow anchor mode
  function fracToTime(frac, aligned){
    if (aligned){
      // Nonlinear stretch: first 0..0.45 covers 0..240m (4h ER detail), 0.45..0.75 covers 4h..72h, 0.75..1 covers 72h..30d
      if (frac < 0.45) return (frac / 0.45) * 240;
      if (frac < 0.75) return 240 + ((frac - 0.45) / 0.30) * (4320 - 240);
      return 4320 + ((frac - 0.75) / 0.25) * (43200 - 4320);
    }
    // Wall clock: 0..0.7 covers the 7-day intake week (0..10080m), 0.7..1.0 covers days 8..30
    if (frac < 0.72) return (frac / 0.72) * 10080;
    return 10080 + ((frac - 0.72) / 0.28) * (43200 - 10080);
  }

  function formatClock(tMin, aligned){
    if (aligned){
      if (tMin < 120) return `T + ${Math.round(tMin)} min`;
      if (tMin < 4320) return `T + ${(tMin/60).toFixed(1)} hrs`;
      return `T + ${(tMin/1440).toFixed(1)} days`;
    }
    const day = Math.floor(tMin / 1440) + 1;
    const rem = tMin % 1440;
    const hh = String(Math.floor(rem / 60)).padStart(2, '0');
    const mm = String(Math.floor(rem % 60)).padStart(2, '0');
    return `Day ${String(day).padStart(2,'0')} · ${hh}:${mm}`;
  }

  function patientStageAt(p, tClock, aligned){
    const relT = aligned ? tClock : (tClock - p.start);
    const path = p.path;
    if (relT < path[0][1]) return { stage: null, prog: 0, from: null, to: null };
    for (let i = 0; i < path.length - 1; i++){
      const [s0, t0] = path[i], [s1, t1] = path[i+1];
      if (relT >= t0 && relT <= t1){
        const span = Math.max(0.5, t1 - t0);
        const u = Math.max(0, Math.min(1, (relT - t0) / span));
        // Ease transition during last 30% of segment or first 14 min
        const moveDur = Math.min(span * 0.45, 22);
        const moveU = relT > t1 - moveDur ? (relT - (t1 - moveDur)) / Math.max(0.5, moveDur) : 0;
        const ease = moveU * moveU * (3 - 2 * moveU);
        return { stage: DATA.stages[s0], nextStage: DATA.stages[s1], move: ease, segIdx: i };
      }
    }
    const last = DATA.stages[path[path.length - 1][0]];
    return { stage: last, nextStage: last, move: 0, segIdx: path.length - 1, done: true };
  }

  const defaultOpts = {};
  DATA.options.forEach(o => { if (o.kind === 'toggle') defaultOpts[o.option_id] = o.default === '1'; });

  const shell = GeminiUX.createShell({
    defaultOpts,
    optionsMeta: DATA.options,
    semantics: DATA.semantics,
    provenanceTitle: 'Synthetic Data & Process Honesty (P50)',
    provenanceHtml: `<p><b>100% Synthetic Data:</b> All 1,414 first-contact patients around Copperbeech Regional Hospital are synthetically simulated (seed <code>20261202</code>) with zero real PHI or stage-A records.</p>
      <p>Payer paid ratios, ICD-10 diagnosis codes, and clinical pathway timings follow the DERPYBase synthetic-data methodology (<code>docs/33-how-we-make-synthetic-data.md</code>) and Cedar Valley semantic layer definitions.</p>`,
    bindableShelves: [
      { id:'color', label:'Color By', roles:['dim','flag'] },
      { id:'size', label:'Size By', roles:['measure'] },
      { id:'filter', label:'Filter Cohort', roles:['dim','flag'] }
    ],
    onBindShelf(shelfId, field){
      if (shelfId === 'color' && COLOR_DIMS.includes(field)){ st.colorBy = field; st.hiddenCats.clear(); }
      else if (shelfId === 'size' && SIZE_FIELDS.includes(field)){ st.sizeBy = field; }
      else if (shelfId === 'filter' && COLOR_DIMS.includes(field)){
        const top = catList(field)[0];
        st.filterField = field; st.filterVal = top;
      }
      refreshAll();
    },
    renderShelves(box){
      const semBy = Object.fromEntries(DATA.semantics.map(s=>[s.field,s]));
      const curCats = st.filterField === 'all' ? [] : catList(st.filterField);
      box.innerHTML = `
        <div class="shelf" data-drop-shelf="color">
          <div class="shelf-head"><span class="shelf-lbl">Color By (Semantic Dim / Flag)</span><button type="button" class="btn ghost" style="min-height:22px;padding:1px 6px;font-size:11px;" id="inspColor">Info</button></div>
          <select id="selColor">${COLOR_DIMS.map(d=>`<option value="${d}" ${st.colorBy===d?'selected':''}>${esc(semBy[d]?.label||d)}</option>`).join('')}</select>
        </div>
        <div class="shelf" data-drop-shelf="size">
          <div class="shelf-head"><span class="shelf-lbl">Size By (Semantic Measure)</span><button type="button" class="btn ghost" style="min-height:22px;padding:1px 6px;font-size:11px;" id="inspSize">Info</button></div>
          <select id="selSize">${SIZE_FIELDS.map(d=>`<option value="${d}" ${st.sizeBy===d?'selected':''}>${esc(SIZE_LABELS[d])}</option>`).join('')}</select>
        </div>
        <div class="shelf" data-drop-shelf="filter">
          <div class="shelf-head"><span class="shelf-lbl">Cohort Filter</span></div>
          <select id="selFilterField">
            <option value="all" ${st.filterField==='all'?'selected':''}>All 1,414 patients</option>
            ${COLOR_DIMS.map(d=>`<option value="${d}" ${st.filterField===d?'selected':''}>Filter by ${esc(semBy[d]?.label||d)}</option>`).join('')}
          </select>
          ${st.filterField !== 'all' ? `<select id="selFilterVal"><option value="ALL">All values</option>${curCats.map(v=>`<option value="${esc(v)}" ${st.filterVal===v?'selected':''}>${esc(v)}</option>`).join('')}</select>` : ''}
        </div>
        <div style="font-size:11px;color:var(--ink-muted);padding:4px 2px;">Tip: Drag any field from the <b>Layer</b> tab onto a shelf, or switch to <b>HUD Radial</b> (<code>L</code>) to edit directly on the canvas. Click any moving dot to open the Patient Microscope.</div>`;
      box.querySelector('#selColor').addEventListener('change', e => { st.colorBy = e.target.value; st.hiddenCats.clear(); refreshAll(); });
      box.querySelector('#selSize').addEventListener('change', e => { st.sizeBy = e.target.value; refreshAll(); });
      box.querySelector('#selFilterField').addEventListener('change', e => {
        st.filterField = e.target.value;
        st.filterVal = st.filterField === 'all' ? 'ALL' : catList(st.filterField)[0];
        shell.renderDrawer(); refreshAll();
      });
      const fv = box.querySelector('#selFilterVal');
      if (fv) fv.addEventListener('change', e => { st.filterVal = e.target.value; refreshAll(); });
      box.querySelector('#inspColor').addEventListener('click', () => { if (semBy[st.colorBy]) shell.showSemanticModal(semBy[st.colorBy]); });
      box.querySelector('#inspSize').addEventListener('click', () => { if (semBy[st.sizeBy]) shell.showSemanticModal(semBy[st.sizeBy]); });
      box.querySelectorAll('[data-drop-shelf]').forEach(el => {
        el.addEventListener('dragover', e => { e.preventDefault(); el.classList.add('drag-over'); });
        el.addEventListener('dragleave', () => el.classList.remove('drag-over'));
        el.addEventListener('drop', e => {
          e.preventDefault(); el.classList.remove('drag-over');
          const f = e.dataTransfer.getData('text/plain');
          if (f) {
            if (el.dataset.dropShelf === 'color' && COLOR_DIMS.includes(f)) { st.colorBy = f; st.hiddenCats.clear(); }
            if (el.dataset.dropShelf === 'size' && SIZE_FIELDS.includes(f)) { st.sizeBy = f; }
            shell.renderDrawer(); refreshAll();
          }
        });
      });
    },
    renderStories(box){
      box.innerHTML = '';
      STORIES.forEach(s => {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'story-card' + (st.activeStory === s.id ? ' active' : '');
        b.innerHTML = `<b>${esc(s.title)}</b><span>${esc(s.desc)}</span>`;
        b.addEventListener('click', () => { st.activeStory = s.id; s.apply(); shell.renderDrawer(); refreshAll(); });
        box.appendChild(b);
      });
    },
    getTableData(){
      const fp = filteredPatients();
      return {
        title: `Patient Journeys · Accessible Cohort Table (${fp.length} synthetic patients)`,
        columns: [
          { key:'id', label:'Patient ID' },
          { key:'channel', label:'Entry' },
          { key:'esi', label:'ESI' },
          { key:'cond', label:'Condition' },
          { key:'dx', label:'ICD-10' },
          { key:'payer', label:'Payer' },
          { key:'door_to_provider', label:'Wait (m)', fmt:v => v == null ? '—' : v },
          { key:'allowed_total', label:'Allowed ($)', fmt:v => '$'+Math.round(v).toLocaleString() },
          { key:'ret', label:'Return Status' },
          { key:'outcome', label:'30d Outcome' },
        ],
        rows: fp
      };
    },
    onOptChange(){ syncStrips(); syncGpuControls(); refreshAll(); },
    onTheme(){ rebuildGpuStreams(filteredPatients(), catList(st.colorBy)); drawAll(); },
    onCalm(c){ if (c) { st.playing = false; syncPlayBtn(); } drawAll(); },
    onResize(){ resizeCanvases(); rebuildGpuStreams(filteredPatients(), catList(st.colorBy)); drawAll(); },
    onTogglePlay(){ st.playing = !st.playing; syncPlayBtn(); },
    onReset(){
      st.colorBy='channel'; st.sizeBy='uniform'; st.filterField='all'; st.filterVal='ALL';
      st.hiddenCats.clear(); st.selectedId=null; st.clockFrac=0.18; st.activeStory='s1';
      DATA.options.forEach(o => { if (o.kind==='toggle') shell.state.opts[o.option_id] = o.default==='1'; });
      closeMicroscope(); syncStrips(); shell.renderDrawer(); refreshAll();
    },
    onOpenDefaultRadial(){
      const btn = document.querySelector('[data-hud-shelf="color"]');
      if (btn) openShelfRadial(btn, 'color');
    }
  });

  // HUD Look B radial wiring
  function openShelfRadial(anchor, shelf){
    const semBy = Object.fromEntries(DATA.semantics.map(s=>[s.field,s]));
    if (shelf === 'color'){
      const next = COLOR_DIMS[(COLOR_DIMS.indexOf(st.colorBy) + 1) % COLOR_DIMS.length];
      shell.openRadial(anchor, 'Color Shelf', semBy[st.colorBy]?.label || st.colorBy, [
        { label: 'Next: '+(semBy[next]?.label||next), run(){ st.colorBy = next; st.hiddenCats.clear(); refreshAll(); } },
        { label: 'Inspect Source', run(){ if (semBy[st.colorBy]) shell.showSemanticModal(semBy[st.colorBy]); } },
        { label: 'Color: Return', run(){ st.colorBy = 'ret'; st.hiddenCats.clear(); refreshAll(); } },
        { label: 'Color: ESI', run(){ st.colorBy = 'esi'; st.hiddenCats.clear(); refreshAll(); } },
        { label: 'Color: Payer', run(){ st.colorBy = 'payer'; st.hiddenCats.clear(); refreshAll(); } },
        { label: 'Reset All', run(){ st.colorBy = 'channel'; st.hiddenCats.clear(); refreshAll(); } },
      ]);
    } else if (shelf === 'size'){
      const next = SIZE_FIELDS[(SIZE_FIELDS.indexOf(st.sizeBy) + 1) % SIZE_FIELDS.length];
      shell.openRadial(anchor, 'Size Shelf', SIZE_LABELS[st.sizeBy], [
        { label: 'Next: '+SIZE_LABELS[next], run(){ st.sizeBy = next; refreshAll(); } },
        { label: 'Size: Allowed $', run(){ st.sizeBy = 'allowed_total'; refreshAll(); } },
        { label: 'Size: ER Wait', run(){ st.sizeBy = 'door_to_provider'; refreshAll(); } },
        { label: 'Size: LOS Days', run(){ st.sizeBy = 'actual_days'; refreshAll(); } },
        { label: 'Uniform Dots', run(){ st.sizeBy = 'uniform'; refreshAll(); } },
        { label: 'Inspect Layer', run(){ shell.openModal('Semantic Layer Catalog', b => shell.renderSemanticsList(b)); } },
      ]);
    } else if (shelf === 'filter'){
      shell.openRadial(anchor, 'Cohort Filter', st.filterField === 'all' ? 'All 1,414' : st.filterVal, [
        { label: 'All Patients', run(){ st.filterField='all'; st.filterVal='ALL'; refreshAll(); } },
        { label: 'ESI 1-2 High', run(){ st.filterField='esi'; st.filterVal='ESI 1|ESI 2'; refreshAll(); } },
        { label: 'Early Step-down', run(){ st.filterField='early'; st.filterVal='Early step-down'; refreshAll(); } },
        { label: 'LWBS Only', run(){ st.filterField='outcome'; st.filterVal='Left the ER without being seen'; refreshAll(); } },
        { label: 'Ambulance', run(){ st.filterField='channel'; st.filterVal='Ambulance'; refreshAll(); } },
        { label: 'EventFlow T=0', run(){ shell.setOpt('v01_event_align', !shell.state.opts.v01_event_align); } },
      ]);
    }
  }
  document.querySelectorAll('[data-hud-shelf]').forEach(btn => btn.addEventListener('click', () => openShelfRadial(btn, btn.dataset.hudShelf)));
  document.getElementById('hudOptBtn').addEventListener('click', () => shell.openModal('Outside-Idea Options', box => { box.id='hudPopBody'; box.dataset.mode='options'; shell.fillOptionsList(box); }));
  document.getElementById('hudStoryBtn').addEventListener('click', () => shell.openModal('Guided Story Chapters', box => {
    box.style.display='flex'; box.style.flexDirection='column'; box.style.gap='8px';
    STORIES.forEach(s => {
      const b = document.createElement('button');
      b.type='button'; b.className='story-card'+(st.activeStory===s.id?' active':'');
      b.innerHTML=`<b>${esc(s.title)}</b><span>${esc(s.desc)}</span>`;
      b.addEventListener('click', () => { st.activeStory=s.id; s.apply(); shell.closeModal(); refreshAll(); });
      box.appendChild(b);
    });
  }));

  // Canvas & layout setup
  const flowGpuCanvas = document.getElementById('flowGpuCanvas');
  const flowCanvas = document.getElementById('flowCanvas');
  const fCtx = flowCanvas.getContext('2d');
  const rainCanvas = document.getElementById('rainCanvas');
  const rCtx = rainCanvas.getContext('2d');
  const surgeCanvas = document.getElementById('surgeCanvas');
  const sCtx = surgeCanvas.getContext('2d');

  let syncGpuControls = () => {};
  const gpu = GeminiGPU.createEngine(flowGpuCanvas, {
    pieceId: 'v01-patient-journeys',
    gpuEffects: DATA.gpuEffects,
    onTelemetryUpdate(){ syncGpuControls(); }
  });
  syncGpuControls = GeminiGPU.wireHeaderControls(shell, 'v01_gpu_flex', 'v01_gpu_arcade', gpu);

  const GPU_BUDGET = (DATA.gpuEffects && DATA.gpuEffects.desk && DATA.gpuEffects.desk.mark_budget) || 120000;
  const gP01 = new Float32Array(GPU_BUDGET * 4);
  const gP23 = new Float32Array(GPU_BUDGET * 4);
  const gCol = new Float32Array(GPU_BUDGET * 4);
  const gMeta = new Float32Array(GPU_BUDGET * 4);

  let nodePos = {};
  let dotPositions = [];

  function rebuildGpuStreams(fp, cats){
    if (!gpu.ok) return;
    const w = Math.max(120, flowCanvas.clientWidth || 800);
    const h = Math.max(120, flowCanvas.clientHeight || 400);
    if (!Object.keys(nodePos).length) computeNodes();

    // Collect weighted edges with dominant semantic cohort color
    const edges = [];
    const eMap = new Map();
    fp.forEach(p => {
      const colHex = colorFor(p[st.colorBy], cats);
      for (let i = 0; i < p.path.length - 1; i++){
        const a = DATA.stages[p.path[i][0]], b = DATA.stages[p.path[i+1][0]];
        if (a === b || (i === 0 && a === 'home')) continue;
        const na = nodePos[a], nb = nodePos[b];
        if (!na || !nb) continue;
        const isBack = nb.col < na.col;
        if (isBack && !shell.state.opts.v01_return_arcs) continue;
        const key = a + '>' + b + '|' + colHex;
        let rec = eMap.get(key);
        if (!rec){
          rec = { na, nb, isBack, col: GeminiGPU.parseColorRGB(isBack ? getCss('--danger') : colHex), cnt: 0 };
          eMap.set(key, rec);
          edges.push(rec);
        }
        rec.cnt++;
      }
    });

    const totW = edges.reduce((s, e) => s + e.cnt, 0) || 1;
    let seed = 1337;
    const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };

    let cursor = 0;
    const isDark = shell.state.theme === 'dark';
    for (let ei = 0; ei < edges.length && cursor < GPU_BUDGET; ei++){
      const e = edges[ei];
      const alloc = ei === edges.length - 1
        ? (GPU_BUDGET - cursor)
        : Math.max(12, Math.round((e.cnt / totW) * GPU_BUDGET));
      const x0 = e.na.x / w, y0 = e.na.y / h;
      const x3 = e.nb.x / w, y3 = e.nb.y / h;
      const midX = (x0 + x3) * 0.5;
      const archY = Math.max(0.06, Math.min(y0, y3) - 0.14 - Math.min(0.12, e.cnt * 0.003));
      const c1x = midX, c1y = e.isBack ? archY : y0;
      const c2x = midX, c2y = e.isBack ? archY : y3;
      const baseAlpha = isDark ? (e.isBack ? 0.52 : 0.28) : (e.isBack ? 0.44 : 0.22);

      for (let k = 0; k < alloc && cursor < GPU_BUDGET; k++, cursor++){
        const i4 = cursor * 4;
        const jy = (rnd() - 0.5) * 0.032;
        const jx = (rnd() - 0.5) * 0.014;
        gP01[i4+0] = x0 + jx; gP01[i4+1] = y0 + jy;
        gP01[i4+2] = c1x + jx; gP01[i4+3] = c1y + jy * 1.3;
        gP23[i4+0] = c2x + jx; gP23[i4+1] = c2y + jy * 1.3;
        gP23[i4+2] = x3 + jx; gP23[i4+3] = y3 + jy;
        gCol[i4+0] = e.col[0]; gCol[i4+1] = e.col[1]; gCol[i4+2] = e.col[2];
        gCol[i4+3] = baseAlpha * (0.55 + rnd() * 0.65);
        gMeta[i4+0] = rnd();
        gMeta[i4+1] = (e.isBack ? 0.55 : 0.35) + rnd() * 0.65;
        gMeta[i4+2] = e.isBack ? (2.4 + rnd() * 2.2) : (1.7 + rnd() * 1.8);
        gMeta[i4+3] = e.isBack ? 1.0 : 0.0;
      }
    }
    gpu.uploadParticles(gP01, gP23, gCol, gMeta, cursor, 0, false);
    syncGpuControls();
  }

  function resizeCanvases(){
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    for (const c of [flowCanvas, rainCanvas, surgeCanvas]){
      const r = c.parentElement.getBoundingClientRect();
      const w = Math.max(120, Math.floor(c === flowCanvas ? r.width : r.width - 20));
      const h = Math.max(60, Math.floor(c === flowCanvas ? r.height : r.height - 28));
      c.width = Math.floor(w * dpr);
      c.height = Math.floor(h * dpr);
      c.style.width = w + 'px';
      c.style.height = h + 'px';
      c.getContext('2d').setTransform(dpr, 0, 0, dpr, 0, 0);
      if (c === flowCanvas) gpu.resize(w, h);
    }
    computeNodes();
  }

  function computeNodes(){
    const w = flowCanvas.clientWidth || 800, h = flowCanvas.clientHeight || 400;
    const colsX = [w * 0.11, w * 0.37, w * 0.65, w * 0.89];
    nodePos = {};
    for (const [k, m] of Object.entries(STAGE_META)){
      const x = colsX[m.col];
      const y = 64 + (m.row / 5.0) * (h - 92);
      nodePos[k] = { x, y, ...m, key: k };
    }
  }

  function syncStrips(){
    const rOn = !!shell.state.opts.v01_raincloud_strip;
    const sOn = !!shell.state.opts.v01_surge_ribbon;
    document.getElementById('rainCard').style.display = rOn ? '' : 'none';
    document.getElementById('surgeCard').style.display = sOn ? '' : 'none';
    const wrap = document.getElementById('subStrips');
    wrap.className = 'sub-strips' + (!rOn && !sOn ? ' hidden' : (rOn !== sOn ? ' single' : ''));
    const al = !!shell.state.opts.v01_event_align;
    const btnA = document.getElementById('btnAlignQuick');
    btnA.textContent = al ? 'EventFlow T=0' : 'Wall Clock';
    btnA.classList.toggle('active', al);
    setTimeout(() => { resizeCanvases(); drawAll(); }, 20);
  }

  function syncPlayBtn(){
    const b = document.getElementById('btnPlay');
    b.textContent = st.playing ? 'Pause' : 'Play';
    b.classList.toggle('primary', st.playing);
  }

  document.getElementById('btnPlay').addEventListener('click', () => { st.playing = !st.playing; syncPlayBtn(); });
  document.getElementById('btnSpeed').addEventListener('click', e => {
    st.speed = st.speed === 1 ? 2.5 : st.speed === 2.5 ? 0.4 : 1;
    e.target.textContent = st.speed + 'x';
  });
  document.getElementById('scrubber').addEventListener('input', e => {
    st.clockFrac = +e.target.value / 1000;
    st.playing = false; syncPlayBtn();
    drawAll();
  });
  document.getElementById('btnAlignQuick').addEventListener('click', () => {
    shell.setOpt('v01_event_align', !shell.state.opts.v01_event_align);
  });

  function renderKPIs(fp){
    const waits = fp.map(p=>p.door_to_provider).filter(v=>v!=null).sort((a,b)=>a-b);
    const medWait = waits.length ? waits[Math.floor(waits.length/2)] : 0;
    const returns = fp.filter(p=>p.returns > 0).length;
    const lwbs = fp.filter(p=>p.outcome === 'Left the ER without being seen').length;
    const allowed = fp.reduce((s,p)=>s+p.allowed_total, 0);
    const earlyB = fp.filter(p=>p.earlyBool && p.returns > 0).length;
    document.getElementById('kpiStrip').innerHTML = `
      <div class="kpi"><span class="k-lbl">Active Cohort</span><span class="k-val">${fp.length.toLocaleString()}</span><span class="k-sub">of ${P.length.toLocaleString()} synthetic</span></div>
      <div class="kpi"><span class="k-lbl">Median ER Wait</span><span class="k-val">${medWait} min</span><span class="k-sub">${waits.length} ER arrivals</span></div>
      <div class="kpi ${returns/Math.max(1,fp.length)>0.06?'warn':''}"><span class="k-lbl">30d Returns</span><span class="k-val">${returns} (${(returns/Math.max(1,fp.length)*100).toFixed(1)}%)</span><span class="k-sub">${earlyB} after early step-down</span></div>
      <div class="kpi ${lwbs>0?'warn':''}"><span class="k-lbl">LWBS</span><span class="k-val">${lwbs}</span><span class="k-sub">Left without being seen</span></div>
      <div class="kpi"><span class="k-lbl">30d Allowed</span><span class="k-val">$${(allowed/1e6).toFixed(2)}M</span><span class="k-sub">$${Math.round(allowed/Math.max(1,fp.length)).toLocaleString()} / patient</span></div>`;
  }

  function renderLegend(cats){
    const bar = document.getElementById('legendBar');
    const semBy = Object.fromEntries(DATA.semantics.map(s=>[s.field,s]));
    bar.innerHTML = `<b style="font-size:11px;text-transform:uppercase;color:var(--ink-muted);margin-right:4px;">${esc(semBy[st.colorBy]?.label||st.colorBy)}:</b>`;
    cats.forEach(c => {
      const el = document.createElement('span');
      el.className = 'leg-item' + (st.hiddenCats.has(c) ? ' dimmed' : '');
      el.setAttribute('tabindex', '0');
      el.innerHTML = `<span class="leg-swatch" style="background:${colorFor(c, cats)}"></span><span>${esc(c)}</span>`;
      const toggle = () => { if (st.hiddenCats.has(c)) st.hiddenCats.delete(c); else st.hiddenCats.add(c); refreshAll(); };
      el.addEventListener('click', toggle);
      el.addEventListener('keydown', e => { if (e.key==='Enter'||e.key===' ') { e.preventDefault(); toggle(); } });
      bar.appendChild(el);
    });
    // Sync HUD chips
    document.getElementById('hudColorVal').textContent = semBy[st.colorBy]?.label || st.colorBy;
    document.getElementById('hudSizeVal').textContent = SIZE_LABELS[st.sizeBy];
    document.getElementById('hudFilterVal').textContent = st.filterField === 'all' ? `All (${filteredPatients().length})` : st.filterVal;
  }

  function openMicroscope(p){
    st.selectedId = p.id;
    const box = document.getElementById('microscope');
    box.innerHTML = `
      <h4><span>Patient ${esc(p.id)} · ${esc(p.esi)}</span><button type="button" class="btn ghost" id="closeMic" style="min-height:22px;padding:1px 6px;">✕</button></h4>
      <div class="micro-kv">
        <span>Demographics</span><span>${p.age}y ${esc(p.sex)} (${esc(p.age_band)})</span>
        <span>Diagnosis</span><span><code>${esc(p.dx)}</code> ${esc(p.cond)}</span>
        <span>Entry / Payer</span><span>${esc(p.channel)} · ${esc(p.payer)}</span>
        <span>ER Wait</span><span>${p.door_to_provider != null ? p.door_to_provider + ' min (target ' + p.target + 'm)' : 'Bypassed ER'}</span>
        <span>30d Dollars</span><span>$${p.allowed_total.toLocaleString()} allowed / $${p.paid_total.toLocaleString()} paid</span>
        <span>Clinician</span><span>${esc(p.doc)}</span>
        <span>Return</span><span style="color:${p.returns>0?'var(--danger)':'var(--ok)'};font-weight:700;">${esc(p.ret)}</span>
        <span>Outcome</span><span>${esc(p.outcome)}</span>
      </div>
      <div class="micro-steps">${p.path.map(([si, tm]) => `<span class="step-pill">${esc(STAGE_META[DATA.stages[si]]?.lbl || DATA.stages[si])} @ ${Math.round(tm)}m</span>`).join('')}</div>`;
    box.classList.add('open');
    box.querySelector('#closeMic').addEventListener('click', closeMicroscope);
    GeminiUX.Sound.chime(4);
    drawAll();
  }
  function closeMicroscope(){ st.selectedId = null; document.getElementById('microscope').classList.remove('open'); drawAll(); }

  function drawFlow(fp, cats){
    const w = flowCanvas.clientWidth, h = flowCanvas.clientHeight;
    const ctx = fCtx;
    ctx.clearRect(0, 0, w, h);
    const ink = getCss('--ink'), ink2 = getCss('--ink-muted'), line = getCss('--line'), bgSoft = getCss('--bg-soft'), bgElev = getCss('--bg-elev');
    const aligned = !!shell.state.opts.v01_event_align;
    const tClock = fracToTime(st.clockFrac, aligned);
    document.getElementById('clockReadout').textContent = formatClock(tClock, aligned);
    document.getElementById('scrubber').value = Math.round(st.clockFrac * 1000);

    // Column Headers
    const headers = ['1 · WAYS IN', '2 · EMERGENCY DEPT', '3 · HOSPITAL CARE', '4 · DISPOSITION'];
    const colsX = [w * 0.11, w * 0.37, w * 0.65, w * 0.89];
    ctx.font = '700 10.5px Inter, system-ui, sans-serif';
    ctx.fillStyle = ink2;
    ctx.textAlign = 'center';
    headers.forEach((hd, i) => ctx.fillText(hd, colsX[i], 20));

    // Compute edge flows for Outflow ribbons & Return arcs
    const edgeCounts = new Map();
    const edgeReturnCounts = new Map();
    fp.forEach(p => {
      for (let i = 0; i < p.path.length - 1; i++){
        const a = DATA.stages[p.path[i][0]], b = DATA.stages[p.path[i+1][0]];
        if (a === b || (i === 0 && a === 'home')) continue;
        const key = a + '>' + b;
        edgeCounts.set(key, (edgeCounts.get(key) || 0) + 1);
        if (p.returns > 0) edgeReturnCounts.set(key, (edgeReturnCounts.get(key) || 0) + 1);
      }
    });

    // IDEA-02: Outflow Outcome-Colored Ribbons
    if (shell.state.opts.v01_outflow_ribbons){
      const maxE = Math.max(1, ...edgeCounts.values());
      edgeCounts.forEach((cnt, key) => {
        if (cnt < 2) return;
        const [a, b] = key.split('>');
        const na = nodePos[a], nb = nodePos[b];
        if (!na || !nb) return;
        const isBack = nb.col < na.col;
        if (isBack && !shell.state.opts.v01_return_arcs) return;
        const retShare = (edgeReturnCounts.get(key) || 0) / cnt;
        ctx.beginPath();
        const midX = (na.x + nb.x) / 2;
        if (isBack){
          const arch = Math.min(na.y, nb.y) - 48 - Math.min(50, cnt * 2);
          ctx.moveTo(na.x, na.y - 12);
          ctx.quadraticCurveTo(midX, Math.max(26, arch), nb.x, nb.y - 12);
          ctx.strokeStyle = getCss('--danger');
          ctx.globalAlpha = Math.min(0.65, 0.22 + cnt / 45);
          ctx.lineWidth = Math.max(1.8, Math.sqrt(cnt) * 1.4);
          ctx.setLineDash([5, 4]);
        } else {
          ctx.moveTo(na.x, na.y);
          ctx.bezierCurveTo(midX, na.y, midX, nb.y, nb.x, nb.y);
          ctx.strokeStyle = retShare > 0.14 ? getCss('--warn') : getCss('--acc');
          ctx.globalAlpha = Math.min(0.32, 0.06 + (cnt / maxE) * 0.28);
          ctx.lineWidth = Math.max(1.5, Math.sqrt(cnt / maxE) * 20);
          ctx.setLineDash([]);
        }
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.globalAlpha = 1;
      });
    }

    // Active patient dot positions & stage census
    const census = {};
    Object.keys(nodePos).forEach(k => census[k] = 0);
    dotPositions = [];
    const selectedPt = st.selectedId ? fp.find(p => p.id === st.selectedId) : null;

    fp.forEach(p => {
      const s = patientStageAt(p, tClock, aligned);
      if (!s.stage) return;
      const na = nodePos[s.stage], nb = nodePos[s.nextStage] || na;
      if (!na) return;
      census[s.stage] = (census[s.stage] || 0) + 1;
      const rSpread = s.stage === 'home' ? 28 : 20;
      const ox = Math.cos(p.jitterA) * rSpread * p.jitterR;
      const oy = Math.sin(p.jitterA) * (rSpread * 0.65) * p.jitterR;
      let px, py;
      if (s.move > 0 && na !== nb){
        const u = s.move;
        const midX = (na.x + nb.x) / 2;
        if (nb.col < na.col){
          const arch = Math.max(26, Math.min(na.y, nb.y) - 52);
          px = (1-u)*(1-u)*na.x + 2*(1-u)*u*midX + u*u*nb.x;
          py = (1-u)*(1-u)*(na.y-12) + 2*(1-u)*u*arch + u*u*(nb.y-12);
        } else {
          // Cubic bezier interpolation
          const u1 = 1 - u;
          px = u1*u1*u1*na.x + 3*u1*u1*u*midX + 3*u1*u*u*midX + u*u*u*nb.x + ox * (1 - 4*u*(1-u));
          py = u1*u1*u1*na.y + 3*u1*u1*u*na.y + 3*u1*u*u*nb.y + u*u*u*nb.y + oy * (1 - 4*u*(1-u));
        }
      } else {
        px = na.x + ox; py = na.y + oy;
      }
      let rad = 3.0;
      if (st.sizeBy === 'allowed_total') rad = 2.2 + Math.min(5.5, Math.sqrt(p.allowed_total / 2500));
      else if (st.sizeBy === 'door_to_provider') rad = 2.2 + Math.min(5.5, Math.sqrt((p.door_to_provider || 0) / 14));
      else if (st.sizeBy === 'actual_days') rad = 2.3 + Math.min(5.5, (p.actual_days || 0) * 0.7);
      else if (st.sizeBy === 'returns') rad = 2.5 + p.returns * 2.2;
      dotPositions.push({ p, x: px, y: py, r: rad, col: colorFor(p[st.colorBy], cats) });
    });

    // Draw stage nodes & IDEA-04 Mini Motorways Bottleneck Heat Rings + GPU Thermal Field hotspots
    const pulsePhase = shell.state.calm ? 0 : (Math.sin(performance.now() / 280) * 0.5 + 0.5);
    const gpuSpots = [];
    Object.values(nodePos).forEach(n => {
      const cnt = census[n.key] || 0;
      if (shell.state.opts.v01_bottleneck_rings && n.target && cnt > n.target){
        const stress = Math.min(1, (cnt - n.target) / n.target);
        gpuSpots.push({ x: n.x / w, y: n.y / h, r: 0.14 + stress * 0.09, w: 0.55 + stress * 0.45, color: stress > 0.5 ? getCss('--danger') : getCss('--warn') });
      } else if (cnt > 18){
        gpuSpots.push({ x: n.x / w, y: n.y / h, r: 0.11, w: Math.min(0.45, cnt / 220), color: getCss('--acc') });
      }
      if (shell.state.opts.v01_bottleneck_rings && n.target && cnt > n.target){
        const stress = Math.min(1, (cnt - n.target) / n.target);
        ctx.beginPath();
        ctx.arc(n.x, n.y, 26 + pulsePhase * 8 * stress, 0, Math.PI * 2);
        ctx.strokeStyle = stress > 0.5 ? getCss('--danger') : getCss('--warn');
        ctx.globalAlpha = 0.25 + (1 - pulsePhase) * 0.35;
        ctx.lineWidth = 2.5;
        ctx.stroke();
        ctx.globalAlpha = 1;
      }
      // Node pill plate
      ctx.fillStyle = bgSoft;
      ctx.strokeStyle = line;
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.roundRect(n.x - 42, n.y - 16, 84, 32, 10);
      ctx.fill();
      ctx.stroke();
    });

    // Draw patient dots
    dotPositions.forEach(d => {
      ctx.beginPath();
      ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2);
      ctx.fillStyle = d.col;
      ctx.globalAlpha = selectedPt && selectedPt.id !== d.p.id ? 0.22 : 0.88;
      ctx.fill();
      if (d.p.returns > 0 && shell.state.opts.v01_return_arcs){
        ctx.strokeStyle = getCss('--danger');
        ctx.lineWidth = 1;
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
    });

    // Draw stage labels on top of dots (readable label hygiene!)
    Object.values(nodePos).forEach(n => {
      const cnt = census[n.key] || 0;
      const tag = `${n.lbl} (${cnt})`;
      ctx.font = '700 11px Inter, system-ui, sans-serif';
      const tw = ctx.measureText(tag).width + 12;
      ctx.fillStyle = bgElev;
      ctx.globalAlpha = 0.92;
      ctx.beginPath();
      ctx.roundRect(n.x - tw/2, n.y - 31, tw, 17, 6);
      ctx.fill();
      ctx.globalAlpha = 1;
      ctx.strokeStyle = line;
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = ink;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(tag, n.x, n.y - 22.5);
    });
    if (gpu.ok) gpu.setHotspots(gpuSpots);

    // Highlight selected patient path
    if (selectedPt){
      ctx.save();
      ctx.strokeStyle = getCss('--warn');
      ctx.lineWidth = 3;
      ctx.beginPath();
      selectedPt.path.forEach(([si], idx) => {
        const np = nodePos[DATA.stages[si]];
        if (!np) return;
        if (idx === 0) ctx.moveTo(np.x, np.y); else ctx.lineTo(np.x, np.y);
      });
      ctx.stroke();
      const cur = dotPositions.find(d => d.p.id === selectedPt.id);
      if (cur){
        ctx.beginPath(); ctx.arc(cur.x, cur.y, cur.r + 5, 0, Math.PI * 2);
        ctx.strokeStyle = getCss('--warn'); ctx.lineWidth = 2.5; ctx.stroke();
      }
      ctx.restore();
    }
  }

  // IDEA-05: Raincloud Wait-Time Strip (KDE + Jitter + Median/IQR)
  function drawRaincloud(fp){
    if (!shell.state.opts.v01_raincloud_strip) return;
    const w = rainCanvas.clientWidth, h = rainCanvas.clientHeight;
    const ctx = rCtx;
    ctx.clearRect(0, 0, w, h);
    const waits = fp.map(p => p.door_to_provider).filter(v => v != null && v >= 0).sort((a,b)=>a-b);
    if (!waits.length){ document.getElementById('rainStats').textContent = 'No ER waits in filter'; return; }
    const q25 = waits[Math.floor(waits.length * 0.25)];
    const med = waits[Math.floor(waits.length * 0.50)];
    const q75 = waits[Math.floor(waits.length * 0.75)];
    const maxV = Math.max(120, waits[Math.min(waits.length - 1, Math.floor(waits.length * 0.98))]);
    document.getElementById('rainStats').textContent = `Median ${med}m · IQR ${q25}-${q75}m · n=${waits.length}`;

    const padL = 24, padR = 14, x0 = padL, x1 = w - padR;
    const sx = v => x0 + Math.min(1, v / maxV) * (x1 - x0);
    const midY = h * 0.50;

    // KDE upper half-violin
    const bins = 48, bw = maxV / 16;
    const dens = [];
    let maxD = 0;
    for (let i = 0; i <= bins; i++){
      const xv = (i / bins) * maxV;
      let d = 0;
      for (let j = 0; j < waits.length; j += Math.max(1, Math.floor(waits.length / 260))){
        const z = (xv - waits[j]) / bw;
        d += Math.exp(-0.5 * z * z);
      }
      dens.push(d); if (d > maxD) maxD = d;
    }
    ctx.beginPath();
    ctx.moveTo(sx(0), midY);
    dens.forEach((d, i) => ctx.lineTo(sx((i / bins) * maxV), midY - (d / Math.max(1e-6, maxD)) * (midY - 8)));
    ctx.lineTo(sx(maxV), midY);
    ctx.closePath();
    ctx.fillStyle = getCss('--acc-soft');
    ctx.fill();
    ctx.strokeStyle = getCss('--acc');
    ctx.lineWidth = 1.6;
    ctx.stroke();

    // Jittered raw rain points below
    ctx.fillStyle = getCss('--acc');
    ctx.globalAlpha = 0.45;
    const step = Math.max(1, Math.floor(waits.length / 320));
    for (let i = 0; i < waits.length; i += step){
      const x = sx(waits[i]);
      const y = midY + 9 + ((i * 37) % 100) / 100 * (h - midY - 22);
      ctx.beginPath(); ctx.arc(x, y, 1.8, 0, Math.PI * 2); ctx.fill();
    }
    ctx.globalAlpha = 1;

    // IQR box & median tick
    ctx.fillStyle = getCss('--warn');
    ctx.fillRect(sx(q25), midY - 3, Math.max(2, sx(q75) - sx(q25)), 6);
    ctx.fillStyle = getCss('--ink');
    ctx.fillRect(sx(med) - 1.5, midY - 7, 3, 14);

    // Axis ticks
    ctx.fillStyle = getCss('--ink-muted');
    ctx.font = '600 10px Inter, system-ui, sans-serif';
    ctx.textAlign = 'center';
    [0, 30, 60, 120, Math.round(maxV)].forEach(v => {
      if (v <= maxV) ctx.fillText(v + 'm', sx(v), h - 3);
    });
  }

  // IDEA-01: FlowingData 24h Arrival Surge Ribbon
  function drawSurge(fp){
    if (!shell.state.opts.v01_surge_ribbon) return;
    const w = surgeCanvas.clientWidth, h = surgeCanvas.clientHeight;
    const ctx = sCtx;
    ctx.clearRect(0, 0, w, h);
    const hrs = new Array(24).fill(0);
    fp.forEach(p => { if (p.hour >= 0 && p.hour < 24) hrs[p.hour]++; });
    const maxH = Math.max(1, ...hrs);
    const peakHr = hrs.indexOf(maxH);
    document.getElementById('surgeStats').textContent = `Peak ${String(peakHr).padStart(2,'0')}:00 (${maxH} arrivals)`;

    const padL = 22, padR = 12, x0 = padL, x1 = w - padR, yBot = h - 16, yTop = 8;
    const barW = (x1 - x0) / 24;
    const aligned = !!shell.state.opts.v01_event_align;
    const curHr = aligned ? -1 : Math.floor((fracToTime(st.clockFrac, false) % 1440) / 60);

    hrs.forEach((v, hr) => {
      const bh = (v / maxH) * (yBot - yTop);
      ctx.fillStyle = hr === curHr ? getCss('--warn') : getCss('--c2');
      ctx.globalAlpha = hr === curHr ? 1 : 0.72;
      ctx.beginPath();
      ctx.roundRect(x0 + hr * barW + 1.5, yBot - bh, Math.max(2, barW - 3), bh, [3,3,0,0]);
      ctx.fill();
    });
    ctx.globalAlpha = 1;
    ctx.fillStyle = getCss('--ink-muted');
    ctx.font = '600 10px Inter, system-ui, sans-serif';
    ctx.textAlign = 'center';
    [0, 6, 12, 18, 23].forEach(hr => ctx.fillText(String(hr).padStart(2,'0') + 'h', x0 + (hr + 0.5) * barW, h - 3));
  }

  function drawAll(){
    const fp = filteredPatients();
    const cats = catList(st.colorBy);
    drawFlow(fp, cats);
    drawRaincloud(fp);
    drawSurge(fp);
  }

  function refreshAll(){
    const fp = filteredPatients();
    const cats = catList(st.colorBy);
    renderKPIs(fp);
    renderLegend(cats);
    rebuildGpuStreams(fp, cats);
    drawAll();
  }

  // Hover & click hit-testing on patient dots
  flowCanvas.addEventListener('mousemove', e => {
    const r = flowCanvas.getBoundingClientRect();
    const mx = e.clientX - r.left, my = e.clientY - r.top;
    let best = null, bestD = 144;
    for (let i = dotPositions.length - 1; i >= 0; i--){
      const d = dotPositions[i];
      const dd = (d.x - mx)*(d.x - mx) + (d.y - my)*(d.y - my);
      if (dd < bestD) { bestD = dd; best = d; }
    }
    if (best){
      const p = best.p;
      shell.showTip(e.clientX, e.clientY, `<h4>${esc(p.id)} · ${esc(p.esi)} (${esc(p.channel)})</h4>
        <div class="t-row"><span>Condition</span><b>${esc(p.cond)} (${esc(p.dx)})</b></div>
        <div class="t-row"><span>ER Wait</span><b>${p.door_to_provider != null ? p.door_to_provider+' min' : '—'}</b></div>
        <div class="t-row"><span>30d Allowed</span><b>$${p.allowed_total.toLocaleString()}</b></div>
        <div class="t-row"><span>Return</span><b>${esc(p.ret)}</b></div>
        <div style="font-size:10.5px;color:var(--acc);margin-top:4px;">Click dot to open Patient Microscope</div>`);
    } else {
      shell.hideTip();
    }
  });
  flowCanvas.addEventListener('mouseleave', () => shell.hideTip());
  flowCanvas.addEventListener('click', e => {
    const r = flowCanvas.getBoundingClientRect();
    const mx = e.clientX - r.left, my = e.clientY - r.top;
    let best = null, bestD = 169;
    for (let i = dotPositions.length - 1; i >= 0; i--){
      const d = dotPositions[i];
      const dd = (d.x - mx)*(d.x - mx) + (d.y - my)*(d.y - my);
      if (dd < bestD) { bestD = dd; best = d; }
    }
    if (best) openMicroscope(best.p);
  });

  // Animation loop (60fps GPU 120k clinical stream + 2D interactive overlay)
  let lastTs = performance.now();
  function tick(ts){
    const dt = Math.min(0.05, (ts - lastTs) / 1000);
    lastTs = ts;
    if (st.playing && !shell.state.calm){
      st.clockFrac += dt * 0.022 * st.speed;
      if (st.clockFrac >= 1) st.clockFrac = 0;
      const fp = filteredPatients();
      drawFlow(fp, catList(st.colorBy));
      drawSurge(fp);
    }
    if (gpu.ok) gpu.render(ts, shell.state.theme === 'dark', shell.state.calm);
    requestAnimationFrame(tick);
  }

  window.addEventListener('resize', () => { resizeCanvases(); rebuildGpuStreams(filteredPatients(), catList(st.colorBy)); drawAll(); });
  if (window.ResizeObserver) new ResizeObserver(() => { resizeCanvases(); rebuildGpuStreams(filteredPatients(), catList(st.colorBy)); drawAll(); }).observe(flowCanvas.parentElement);
  syncStrips();
  syncPlayBtn();
  resizeCanvases();
  syncGpuControls();
  refreshAll();
  requestAnimationFrame(tick);
})();
"""

    os.makedirs(out_dir, exist_ok=True)
    html = wrap_html(
        title="V01 · Patient Journeys (DotFlow + Outflow + EventFlow)",
        subtitle="1,414 synthetic patients · 30-day care flow & full semantic UX",
        badge_text="SYNTHETIC DATA · P50",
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
