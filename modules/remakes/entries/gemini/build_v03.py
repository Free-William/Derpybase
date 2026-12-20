#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build Gemini's blind remake of V03: Gapminder World Bubbles (Real CC-BY 4.0 data)."""
import csv, json, os
from shared_ui import wrap_html

def build_v03(repo_root, out_dir, ideas_by_id, options_rows, gpu_effects=None):
    wpath = os.path.join(repo_root, 'semantic-layer', 'ux', 'suite', 'data', 'world.csv')
    rows = list(csv.DictReader(open(wpath, encoding='utf-8')))

    regions = sorted(set(r['region'] for r in rows))
    r_idx = {r: i for i, r in enumerate(regions)}
    years = sorted(set(int(r['year']) for r in rows))
    y_idx = {y: i for i, y in enumerate(years)}

    # Group by country -> compact series arrays aligned to `years`
    by_country = {}
    for r in rows:
        c = r['country']
        if c not in by_country:
            by_country[c] = {
                'n': c, 'r': r_idx[r['region']],
                'lex': [None]*len(years), 'gdp': [None]*len(years),
                'pop': [None]*len(years), 'tfr': [None]*len(years), 'u5': [None]*len(years)
            }
        yi = y_idx[int(r['year'])]
        def num(k):
            v = (r.get(k) or '').strip()
            return round(float(v), 2) if v else None
        by_country[c]['lex'][yi] = num('life_expectancy')
        by_country[c]['gdp'][yi] = num('gdp_per_person')
        by_country[c]['pop'][yi] = int(float(r['population'])) if (r.get('population') or '').strip() else None
        by_country[c]['tfr'][yi] = num('babies_per_woman')
        by_country[c]['u5'][yi] = num('child_deaths_per_1000')

    countries = [by_country[k] for k in sorted(by_country)]

    semantics = [
        {"field":"gdp","label":"GDP per person (PPP)","role":"measure","unit":"USD (2021 int-$)","grain":"country-year","additivity":"non-additive (ratio)","expr":"gdp_per_person","sensitivity":"public (CC-BY 4.0)","source":"Gapminder Fast Track · gm-gdp (open-numbers)","meaning":"Inflation-adjusted GDP per person in constant 2021 international dollars (PPP).","caveat":"Spans 2+ orders of magnitude; logarithmic X scale reveals multiplicative growth cleanly."},
        {"field":"lex","label":"Life expectancy at birth","role":"measure","unit":"years","grain":"country-year","additivity":"non-additive (pop-weighted mean)","expr":"life_expectancy","sensitivity":"public (CC-BY 4.0)","source":"Gapminder Fast Track · gm-lex (open-numbers)","meaning":"Average years a newborn would live if current age-specific mortality rates held steady.","caveat":"Sharp single-decade dips reflect wars, famines, HIV/AIDS or pandemic shocks."},
        {"field":"pop","label":"Population","role":"measure","unit":"people","grain":"country-year","additivity":"additive","expr":"sum(population)","sensitivity":"public (CC-BY 4.0)","source":"Gapminder Fast Track · gm-pop (open-numbers)","meaning":"Total country population; used for bubble area and population-weighted global shares.","caveat":"Area (not radius) is proportional to population so visual weight stays honest."},
        {"field":"tfr","label":"Babies per woman (fertility)","role":"measure","unit":"babies","grain":"country-year","additivity":"non-additive (pop-weighted)","expr":"babies_per_woman","sensitivity":"public (CC-BY 4.0)","source":"Gapminder Fast Track · gm-tfr (open-numbers)","meaning":"Total fertility rate: average births per woman over her lifetime.","caveat":"Global convergence toward ~2.1 replacement level is one of the steepest shifts since 1960."},
        {"field":"u5","label":"Child deaths per 1,000 born","role":"measure","unit":"per 1,000","grain":"country-year","additivity":"non-additive (rate)","expr":"child_deaths_per_1000","sensitivity":"public (CC-BY 4.0)","source":"Gapminder Fast Track · gm-u5mr (open-numbers)","meaning":"Deaths before age 5 per 1,000 live births (under-5 mortality rate).","caveat":"Lower is better; crossing <=25 per 1,000 marks modern child-survival transition."},
        {"field":"region","label":"World region (Gapminder 4)","role":"dim","unit":"","grain":"country","additivity":"categorical","expr":"dim_country.world_4region","sensitivity":"public (CC-BY 4.0)","source":"Gapminder Fast Track · gm-countries","meaning":"Gapminder four-region partition: Africa, Americas, Asia, Europe.","caveat":"Paired with distinct outer ring patterns and direct labels so color never carries identity alone."},
        {"field":"year","label":"Year (1960-2020)","role":"time","unit":"year","grain":"5-year slice","additivity":"ordinal","expr":"year","sensitivity":"public (CC-BY 4.0)","source":"semantic-layer/ux/suite/data/world.csv","meaning":"13 five-year slices from 1960 to 2020, smoothly interpolated during playback.","caveat":"All KPI and Table values reflect the active year slice."}
    ]

    v03_opts = []
    for r in options_rows:
        if r['piece'] == 'v03-gapminder-bubbles':
            idea = ideas_by_id.get(r['idea_id'], {})
            kind = 'look' if r['option_id'].endswith('_ux_look') else 'sound' if r['option_id'].endswith('_sound') else 'toggle'
            v03_opts.append({
                'option_id': r['option_id'], 'label': r['label'],
                'what_it_changes': r['what_it_changes'], 'default': r['default'],
                'idea_id': r['idea_id'], 'credit': idea.get('credit', ''), 'kind': kind
            })

    payload = {
        'regions': regions,
        'years': years,
        'countries': countries,
        'semantics': semantics,
        'options': v03_opts,
        'gpuEffects': gpu_effects or {},
    }

    extra_css = r"""
.v03-stage-wrap { flex:1; position:relative; min-height:260px; display:flex; flex-direction:column; }
.v03-canvas-box { flex:1; position:relative; min-height:0; overflow:hidden; }
.v03-canvas-box canvas { position:absolute; inset:0; width:100%; height:100%; display:block; cursor:pointer; }
.v03-legend {
  display:flex; align-items:center; gap:10px; flex-wrap:wrap;
  padding:6px 12px; border-bottom:1px solid var(--line); background:var(--bg-soft); font-size:11.5px;
}
.reg-pill {
  display:inline-flex; align-items:center; gap:5px; padding:2px 8px; border-radius:999px;
  border:1px solid var(--line); background:var(--bg-elev); cursor:pointer; font-weight:600; font-size:11.5px;
  transition: transform 140ms var(--spring), opacity 140ms var(--ease);
}
.reg-pill:active { transform:scale(0.95); }
.reg-pill.off { opacity:0.35; }
.pin-bar {
  display:flex; align-items:center; gap:6px; margin-left:auto; flex-wrap:wrap;
}
.pin-tag {
  display:inline-flex; align-items:center; gap:4px; padding:2px 7px; border-radius:999px;
  background:var(--acc-soft); color:var(--acc); font-weight:700; font-size:11px; border:1px solid var(--acc);
  cursor:pointer;
}
.v03-playbar {
  display:flex; align-items:center; gap:10px; padding:7px 12px;
  background:var(--bg-elev); border-top:1px solid var(--line); flex-shrink:0;
}
.v03-playbar input[type="range"] { flex:1; accent-color:var(--acc); cursor:pointer; }
.yr-big { font:800 18px/1 var(--mono); min-width:56px; color:var(--ink); font-variant-numeric:tabular-nums; }
.cc-foot {
  font-size:10.5px; color:var(--ink-muted); padding:3px 12px;
  border-top:1px solid var(--line); background:var(--bg); display:flex; justify-content:space-between; flex-shrink:0;
}
"""

    stage_html = r"""
<div class="kpi-strip" id="kpiStrip"></div>
<div class="viz-wrap">
  <div class="viz-card v03-stage-wrap">
    <div class="v03-legend" id="regLegend"></div>
    <div class="v03-canvas-box">
      <canvas id="worldGpuCanvas" style="z-index:1;pointer-events:none;" aria-hidden="true"></canvas>
      <canvas id="worldCanvas" style="z-index:2;" aria-label="Interactive Gapminder world health and wealth bubble visualization"></canvas>
    </div>
    <div class="v03-playbar">
      <button type="button" id="btnPlay" class="btn primary" style="min-width:74px;">Play</button>
      <input type="range" id="yearSlider" min="1960" max="2020" step="0.25" value="2020" aria-label="Year scrubber 1960 to 2020">
      <span class="yr-big" id="yearReadout">2020</span>
      <button type="button" id="btnLogQuick" class="btn active" title="Toggle Log vs Linear X scale">Log X</button>
      <button type="button" id="btnSmQuick" class="btn" title="Toggle Small Multiples by Region">Small Multiples</button>
    </div>
    <div class="cc-foot">
      <span>Based on free material from GAPMINDER.ORG, CC-BY 4.0 LICENSE (Fast Track dataset, open-numbers/ddf--gapminder--fasttrack).</span>
      <span>Click any bubble to pin/unpin its 1960-2020 NYT connected trail.</span>
    </div>
  </div>
</div>
"""

    hud_html = r"""
<div class="hud-bar" id="hudBar">
  <button type="button" class="hud-chip" data-hud-shelf="x"><span class="slot-k">X</span><b id="hudXVal">GDP/person</b></button>
  <button type="button" class="hud-chip" data-hud-shelf="y"><span class="slot-k">Y</span><b id="hudYVal">Life exp.</b></button>
  <button type="button" class="hud-chip" data-hud-shelf="size"><span class="slot-k">Size</span><b id="hudSizeVal">Population</b></button>
  <button type="button" class="hud-chip" id="hudOptBtn"><span class="slot-k">Ideas</span><b>Options</b></button>
  <button type="button" class="hud-chip" id="hudStoryBtn"><span class="slot-k">Guide</span><b>Stories</b></button>
</div>
"""

    script_body = f"const DATA = {json.dumps(payload, separators=(',',':'))};\n" + r"""
(function(){
  'use strict';
  const esc = GeminiUX.esc;
  const getCss = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim() || '#2563eb';
  const REG_VARS = ['--c1','--c3','--c0','--c2']; // Africa, Americas, Asia, Europe
  const REG_PATTERNS = ['solid','dashed','double','dotted'];

  const METRICS = {
    gdp: { lbl:'GDP per person ($)', short:'GDP/person', min:400, max:120000, logOk:true, fmt:v=>'$'+Math.round(v).toLocaleString(), ms:{val:15000, op:'>=', lbl:'Income >= $15k'} },
    lex: { lbl:'Life expectancy (yrs)', short:'Life exp.', min:25, max:88, logOk:false, fmt:v=>v.toFixed(1)+' yrs', ms:{val:70, op:'>=', lbl:'Life exp >= 70y'} },
    tfr: { lbl:'Babies per woman', short:'Fertility', min:0.8, max:8.5, logOk:false, fmt:v=>v.toFixed(2), ms:{val:2.5, op:'<=', lbl:'Fertility <= 2.5'} },
    u5:  { lbl:'Child deaths / 1,000', short:'Child mort.', min:1, max:420, logOk:false, fmt:v=>v.toFixed(1)+'/1k', ms:{val:25, op:'<=', lbl:'Child mort <= 25/1k'} },
    pop: { lbl:'Population', short:'Population', min:1e4, max:1.5e9, logOk:true, fmt:v=>v>=1e9?(v/1e9).toFixed(2)+'B':v>=1e6?(v/1e6).toFixed(1)+'M':Math.round(v/1e3)+'k', ms:{val:5e7, op:'>=', lbl:'Pop >= 50M'} }
  };
  const METRIC_KEYS = ['gdp','lex','tfr','u5','pop'];

  const st = {
    xKey: 'gdp',
    yKey: 'lex',
    sizeKey: 'pop',
    year: 2020,
    playing: false,
    hiddenRegs: new Set(),
    pinned: new Set(['China', 'India', 'USA', 'South Korea', 'Rwanda']),
    activeStory: 's1',
    hoverCountry: null,
    lastCrossCount: 0,
  };

  const STORIES = [
    { id:'s1', title:'1. 1960–2020 Great Convergence', desc:'Full 60-year sweep with NYT trails for China, India, South Korea, USA & Rwanda plus Income Mountain.', apply(){ st.xKey='gdp'; st.yKey='lex'; st.sizeKey='pop'; st.pinned=new Set(['China','India','USA','South Korea','Rwanda']); st.hiddenRegs.clear(); shell.setOpt('v03_trails',true); shell.setOpt('v03_income_mountain',true); shell.setOpt('v03_small_multiples',false); shell.setOpt('v03_log_x',true); st.year=2020; st.playing=false; } },
    { id:'s2', title:'2. 1960 Two-World Divide (Play Forward)', desc:'Starts in 1960 when two distinct global peaks existed, then plays forward to watch the Income Mountain merge.', apply(){ st.xKey='gdp'; st.yKey='lex'; st.sizeKey='pop'; st.pinned=new Set(['China','South Korea','Brazil','Nigeria']); st.hiddenRegs.clear(); shell.setOpt('v03_income_mountain',true); shell.setOpt('v03_small_multiples',false); st.year=1960; st.playing=!shell.state.calm; syncPlayBtn(); } },
    { id:'s3', title:'3. Child Survival vs Fertility Transition', desc:'Swaps axes (OWID mode) to Fertility vs Child Mortality — shows the dramatic drop across Asia, Americas & Africa.', apply(){ st.xKey='tfr'; st.yKey='u5'; st.sizeKey='pop'; st.pinned=new Set(['Bangladesh','Ethiopia','Mexico','South Korea']); st.hiddenRegs.clear(); shell.setOpt('v03_log_x',false); shell.setOpt('v03_milestones',true); shell.setOpt('v03_small_multiples',false); st.year=2020; st.playing=false; } },
    { id:'s4', title:'4. Regional Small Multiples + Centroids', desc:'Splits into 4 synchronized regional facets with population-weighted centroids and world-median ghost reference.', apply(){ st.xKey='gdp'; st.yKey='lex'; st.sizeKey='pop'; st.hiddenRegs.clear(); shell.setOpt('v03_small_multiples',true); shell.setOpt('v03_centroids',true); shell.setOpt('v03_log_x',true); st.year=2020; st.playing=false; } }
  ];

  // Smooth linear interpolation across 5-year Gapminder slices
  function valAt(c, key, yr){
    const arr = c[key];
    const ys = DATA.years;
    if (yr <= ys[0]) return arr[0];
    if (yr >= ys[ys.length - 1]) return arr[ys.length - 1];
    const idx = Math.floor((yr - ys[0]) / 5);
    const i0 = Math.max(0, Math.min(ys.length - 2, idx));
    const i1 = i0 + 1;
    const v0 = arr[i0], v1 = arr[i1];
    if (v0 == null) return v1;
    if (v1 == null) return v0;
    const t = (yr - ys[i0]) / (ys[i1] - ys[i0]);
    return v0 + (v1 - v0) * t;
  }

  function regColor(ri){ return getCss(REG_VARS[ri % REG_VARS.length]); }

  const defaultOpts = {};
  DATA.options.forEach(o => { if (o.kind === 'toggle') defaultOpts[o.option_id] = o.default === '1'; });

  const shell = GeminiUX.createShell({
    defaultOpts,
    optionsMeta: DATA.options,
    semantics: DATA.semantics,
    provenanceTitle: 'Real Public Data · Gapminder Fast Track (CC-BY 4.0)',
    provenanceHtml: `<p><b>Real Data (CC-BY 4.0):</b> 195 countries × 13 five-year slices (1960–2020, 2,534 rows) from <code>semantic-layer/ux/suite/data/world.csv</code>.</p>
      <p><b>Licence & Attribution:</b> Based on free material from GAPMINDER.ORG, CC-BY LICENSE (Fast Track dataset, <code>open-numbers/ddf--gapminder--fasttrack</code>: <code>gm-countries</code>, <code>gm-lex</code>, <code>gm-gdp</code>, <code>gm-pop</code>, <code>gm-tfr</code>, <code>gm-u5mr</code>).</p>`,
    bindableShelves: [
      { id:'x', label:'X Axis', roles:['measure'] },
      { id:'y', label:'Y Axis', roles:['measure'] },
      { id:'size', label:'Bubble Size', roles:['measure'] }
    ],
    onBindShelf(shelfId, field){
      if (!METRICS[field]) return;
      if (shelfId === 'x') { st.xKey = field; shell.setOpt('v03_log_x', METRICS[field].logOk); }
      else if (shelfId === 'y') st.yKey = field;
      else if (shelfId === 'size') st.sizeKey = field;
      refreshAll();
    },
    renderShelves(box){
      const semBy = Object.fromEntries(DATA.semantics.map(s=>[s.field,s]));
      box.innerHTML = `
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">X Axis Indicator (OWID)</span><button type="button" class="btn ghost" style="min-height:22px;padding:1px 6px;font-size:11px;" id="inspX">Info</button></div>
          <select id="selX">${METRIC_KEYS.map(k=>`<option value="${k}" ${st.xKey===k?'selected':''}>${esc(METRICS[k].lbl)}</option>`).join('')}</select></div>
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">Y Axis Indicator</span><button type="button" class="btn ghost" style="min-height:22px;padding:1px 6px;font-size:11px;" id="inspY">Info</button></div>
          <select id="selY">${METRIC_KEYS.map(k=>`<option value="${k}" ${st.yKey===k?'selected':''}>${esc(METRICS[k].lbl)}</option>`).join('')}</select></div>
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">Bubble Area (Size)</span></div>
          <select id="selSize">${METRIC_KEYS.map(k=>`<option value="${k}" ${st.sizeKey===k?'selected':''}>${esc(METRICS[k].lbl)}</option>`).join('')}</select></div>
        <div class="shelf"><div class="shelf-head"><span class="shelf-lbl">Pin Country Trail (NYT Connected)</span></div>
          <input type="search" id="countrySearch" placeholder="Search & pin country..." style="width:100%;padding:6px 8px;border:1px solid var(--line-strong);border-radius:6px;background:var(--bg-elev);color:var(--ink);font:inherit;">
          <div id="countryHits" style="display:flex;flex-wrap:wrap;gap:4px;margin-top:4px;max-height:110px;overflow:auto;"></div>
        </div>`;
      box.querySelector('#selX').addEventListener('change', e => { st.xKey = e.target.value; shell.setOpt('v03_log_x', METRICS[st.xKey].logOk); refreshAll(); });
      box.querySelector('#selY').addEventListener('change', e => { st.yKey = e.target.value; refreshAll(); });
      box.querySelector('#selSize').addEventListener('change', e => { st.sizeKey = e.target.value; refreshAll(); });
      box.querySelector('#inspX').addEventListener('click', () => { if (semBy[st.xKey]) shell.showSemanticModal(semBy[st.xKey]); });
      box.querySelector('#inspY').addEventListener('click', () => { if (semBy[st.yKey]) shell.showSemanticModal(semBy[st.yKey]); });
      const hits = box.querySelector('#countryHits');
      const drawHits = q => {
        hits.innerHTML = '';
        const ql = (q||'').toLowerCase();
        const list = ql ? DATA.countries.filter(c=>c.n.toLowerCase().includes(ql)).slice(0, 14)
                        : DATA.countries.filter(c=>['China','India','USA','South Korea','Rwanda','Brazil','Nigeria','Japan','Sweden','Bangladesh'].includes(c.n));
        list.forEach(c => {
          const b = document.createElement('button');
          b.type='button'; b.className='btn'+(st.pinned.has(c.n)?' active':'');
          b.style.minHeight='24px'; b.style.padding='2px 7px'; b.style.fontSize='11px';
          b.textContent = (st.pinned.has(c.n)?'★ ':'') + c.n;
          b.addEventListener('click', () => { if (st.pinned.has(c.n)) st.pinned.delete(c.n); else st.pinned.add(c.n); drawHits(q); refreshAll(); });
          hits.appendChild(b);
        });
      };
      box.querySelector('#countrySearch').addEventListener('input', e => drawHits(e.target.value));
      drawHits('');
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
      const yr = Math.round(st.year);
      const rows = DATA.countries.filter(c => !st.hiddenRegs.has(c.r)).map(c => ({
        country: c.n, region: DATA.regions[c.r],
        gdp: valAt(c,'gdp',yr), lex: valAt(c,'lex',yr), pop: valAt(c,'pop',yr),
        tfr: valAt(c,'tfr',yr), u5: valAt(c,'u5',yr)
      })).filter(r => r.gdp != null || r.lex != null);
      return {
        title: `Gapminder World Indicators · Year ${yr} (${rows.length} countries)`,
        columns: [
          { key:'country', label:'Country' },
          { key:'region', label:'Region' },
          { key:'gdp', label:'GDP/person', fmt:v=>v==null?'—':'$'+Math.round(v).toLocaleString() },
          { key:'lex', label:'Life Exp.', fmt:v=>v==null?'—':v.toFixed(1)+' y' },
          { key:'pop', label:'Population', fmt:v=>v==null?'—':METRICS.pop.fmt(v) },
          { key:'tfr', label:'Fertility', fmt:v=>v==null?'—':v.toFixed(2) },
          { key:'u5', label:'Child Mort.', fmt:v=>v==null?'—':v.toFixed(1)+'/1k' },
        ],
        rows
      };
    },
    onOptChange(){ syncQuickBtns(); syncGpuControls(); drawWorld(true); },
    onTheme(){ drawWorld(false); },
    onCalm(c){ if (c) { st.playing = false; syncPlayBtn(); } drawWorld(false); },
    onResize(){ resizeCanvas(); drawWorld(false); },
    onTogglePlay(){ st.playing = !st.playing; if (st.playing && st.year >= 2020) st.year = 1960; syncPlayBtn(); },
    onReset(){
      st.xKey='gdp'; st.yKey='lex'; st.sizeKey='pop'; st.year=2020; st.playing=false;
      st.hiddenRegs.clear(); st.pinned=new Set(['China','India','USA','South Korea','Rwanda']);
      DATA.options.forEach(o=>{ if(o.kind==='toggle') shell.state.opts[o.option_id]=o.default==='1'; });
      syncPlayBtn(); syncQuickBtns(); shell.renderDrawer(); refreshAll();
    },
    onOpenDefaultRadial(){
      const btn = document.querySelector('[data-hud-shelf="x"]');
      if (btn) openShelfRadial(btn, 'x');
    }
  });

  function openShelfRadial(anchor, shelf){
    const cur = shelf === 'x' ? st.xKey : shelf === 'y' ? st.yKey : st.sizeKey;
    const next = METRIC_KEYS[(METRIC_KEYS.indexOf(cur)+1)%METRIC_KEYS.length];
    const semBy = Object.fromEntries(DATA.semantics.map(s=>[s.field,s]));
    shell.openRadial(anchor, shelf.toUpperCase()+' Axis', METRICS[cur].short, [
      { label:'Next: '+METRICS[next].short, run(){ if(shelf==='x'){st.xKey=next; shell.setOpt('v03_log_x',METRICS[next].logOk);} else if(shelf==='y') st.yKey=next; else st.sizeKey=next; refreshAll(); } },
      { label:'GDP / Person', run(){ if(shelf==='x'){st.xKey='gdp'; shell.setOpt('v03_log_x',true);} else if(shelf==='y') st.yKey='gdp'; else st.sizeKey='gdp'; refreshAll(); } },
      { label:'Life Expectancy', run(){ if(shelf==='x'){st.xKey='lex'; shell.setOpt('v03_log_x',false);} else if(shelf==='y') st.yKey='lex'; else st.sizeKey='lex'; refreshAll(); } },
      { label:'Child Mortality', run(){ if(shelf==='x'){st.xKey='u5'; shell.setOpt('v03_log_x',false);} else if(shelf==='y') st.yKey='u5'; else st.sizeKey='u5'; refreshAll(); } },
      { label:'Toggle Log X', run(){ shell.setOpt('v03_log_x', !shell.state.opts.v03_log_x); } },
      { label:'Inspect Source', run(){ if(semBy[cur]) shell.showSemanticModal(semBy[cur]); } },
    ]);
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

  const gpuCanvas = document.getElementById('worldGpuCanvas');
  const canvas = document.getElementById('worldCanvas');
  const ctx = canvas.getContext('2d');
  let hitBubbles = [];

  let syncGpuControls = () => {};
  const gpu = GeminiGPU.createEngine(gpuCanvas, {
    pieceId: 'v03-gapminder-bubbles',
    gpuEffects: DATA.gpuEffects,
    onTelemetryUpdate(){ syncGpuControls(); }
  });
  syncGpuControls = GeminiGPU.wireHeaderControls(shell, 'v03_gpu_pop_cloud', 'v03_gpu_arcade', gpu);

  const GPU_BUDGET = (DATA.gpuEffects && DATA.gpuEffects.desk && DATA.gpuEffects.desk.mark_budget) || 200000;
  const gP01 = new Float32Array(GPU_BUDGET * 4);
  const gP23 = new Float32Array(GPU_BUDGET * 4);
  const gCol = new Float32Array(GPU_BUDGET * 4);
  const gMeta = new Float32Array(GPU_BUDGET * 4);
  let prevCountryPos = new Map();
  let gpuSeedDone = false;
  const gAngle = new Float32Array(GPU_BUDGET);
  const gRadFrac = new Float32Array(GPU_BUDGET);
  const gSpeed = new Float32Array(GPU_BUDGET);
  const gSz = new Float32Array(GPU_BUDGET);
  (function initGalaxyNoise(){
    let s = 424242;
    const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    for (let i = 0; i < GPU_BUDGET; i++){
      gAngle[i] = rnd();
      gRadFrac[i] = Math.sqrt(rnd());
      gSpeed[i] = 0.25 + rnd() * 0.75;
      gSz[i] = 1.6 + rnd() * 1.9;
    }
    gpuSeedDone = true;
  })();

  function syncWorldGpu(allPts, w, h, animateMorph){
    if (!gpu.ok || !allPts.length) return;
    const totPop = allPts.reduce((s, p) => s + Math.max(2e5, p.pop), 0) || 1;
    const regRgbs = DATA.regions.map((_, ri) => GeminiGPU.parseColorRGB(regColor(ri)));
    const isDark = shell.state.theme === 'dark';
    const hasPins = st.pinned.size > 0 && shell.state.opts.v03_trails;

    let cursor = 0;
    const spots = [];
    const nextPos = new Map();

    // Sort descending by pop so top 14 populate SDF density hotspots
    const sorted = allPts.slice().sort((a,b) => b.pop - a.pop);
    for (let i = 0; i < Math.min(14, sorted.length); i++){
      const p = sorted[i];
      spots.push({
        x: p.px / w, y: p.py / h,
        r: Math.max(0.06, (p.rad * 2.2) / Math.max(w, h)),
        w: st.pinned.has(p.c.n) ? 0.75 : 0.42,
        rgb: regRgbs[p.c.r]
      });
    }
    gpu.setHotspots(spots);

    for (let ci = 0; ci < sorted.length && cursor < GPU_BUDGET; ci++){
      const p = sorted[ci];
      const alloc = ci === sorted.length - 1
        ? (GPU_BUDGET - cursor)
        : Math.max(40, Math.round((Math.max(2e5, p.pop) / totPop) * GPU_BUDGET));
      const nx = p.px / w, ny = p.py / h;
      const old = prevCountryPos.get(p.c.n) || [nx, ny];
      nextPos.set(p.c.n, [nx, ny]);
      const rx = (p.rad * 1.25) / w, ry = (p.rad * 1.25) / h;
      const rgb = regRgbs[p.c.r];
      const isPin = st.pinned.has(p.c.n);
      const alpha = isPin ? (isDark ? 0.62 : 0.48) : (hasPins ? (isDark ? 0.24 : 0.18) : (isDark ? 0.40 : 0.30));

      for (let k = 0; k < alloc && cursor < GPU_BUDGET; k++, cursor++){
        const i4 = cursor * 4;
        const rf = gRadFrac[cursor];
        gP01[i4+0] = old[0]; gP01[i4+1] = old[1];
        gP01[i4+2] = nx;     gP01[i4+3] = ny;
        gP23[i4+0] = rx * rf; gP23[i4+1] = ry * rf;
        gP23[i4+2] = 0; gP23[i4+3] = 0;
        gCol[i4+0] = rgb[0]; gCol[i4+1] = rgb[1]; gCol[i4+2] = rgb[2]; gCol[i4+3] = alpha;
        gMeta[i4+0] = gAngle[cursor];
        gMeta[i4+1] = gSpeed[cursor];
        gMeta[i4+2] = isPin ? (gSz[cursor] * 1.2) : gSz[cursor];
        gMeta[i4+3] = isPin ? 2.0 : 0.0;
      }
    }
    prevCountryPos = nextPos;
    gpu.uploadParticles(gP01, gP23, gCol, gMeta, cursor, 1, !!animateMorph);
    syncGpuControls();
  }

  function resizeCanvas(){
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const r = canvas.parentElement.getBoundingClientRect();
    const w = Math.max(240, Math.floor(r.width));
    const h = Math.max(200, Math.floor(r.height));
    canvas.width = Math.floor(w * dpr);
    canvas.height = Math.floor(h * dpr);
    canvas.style.width = w + 'px';
    canvas.style.height = h + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    gpu.resize(w, h);
  }

  function syncPlayBtn(){
    const b = document.getElementById('btnPlay');
    b.textContent = st.playing ? 'Pause' : 'Play';
    b.classList.toggle('primary', !st.playing);
  }
  function syncQuickBtns(){
    document.getElementById('btnLogQuick').classList.toggle('active', !!shell.state.opts.v03_log_x);
    document.getElementById('btnSmQuick').classList.toggle('active', !!shell.state.opts.v03_small_multiples);
  }
  document.getElementById('btnPlay').addEventListener('click', () => {
    st.playing = !st.playing;
    if (st.playing && st.year >= 2020) st.year = 1960;
    syncPlayBtn();
  });
  document.getElementById('yearSlider').addEventListener('input', e => {
    st.year = +e.target.value; st.playing = false; syncPlayBtn(); refreshAll();
  });
  document.getElementById('btnLogQuick').addEventListener('click', () => shell.setOpt('v03_log_x', !shell.state.opts.v03_log_x));
  document.getElementById('btnSmQuick').addEventListener('click', () => shell.setOpt('v03_small_multiples', !shell.state.opts.v03_small_multiples));

  function renderRegLegend(){
    const bar = document.getElementById('regLegend');
    bar.innerHTML = '';
    DATA.regions.forEach((rn, ri) => {
      const btn = document.createElement('button');
      btn.type='button'; btn.className='reg-pill'+(st.hiddenRegs.has(ri)?' off':'');
      btn.innerHTML = `<span style="width:10px;height:10px;border-radius:50%;background:${regColor(ri)};display:inline-block;"></span>${esc(rn)}`;
      btn.addEventListener('click', () => { if (st.hiddenRegs.has(ri)) st.hiddenRegs.delete(ri); else st.hiddenRegs.add(ri); refreshAll(); });
      bar.appendChild(btn);
    });
    const pinWrap = document.createElement('div');
    pinWrap.className = 'pin-bar';
    if (st.pinned.size){
      pinWrap.innerHTML = `<span style="font-size:11px;color:var(--ink-muted);font-weight:600;">Trails:</span>`;
      Array.from(st.pinned).slice(0, 6).forEach(name => {
        const t = document.createElement('button');
        t.type='button'; t.className='pin-tag'; t.textContent = name + ' ×';
        t.addEventListener('click', () => { st.pinned.delete(name); refreshAll(); });
        pinWrap.appendChild(t);
      });
    }
    bar.appendChild(pinWrap);
    document.getElementById('hudXVal').textContent = METRICS[st.xKey].short;
    document.getElementById('hudYVal').textContent = METRICS[st.yKey].short;
    document.getElementById('hudSizeVal').textContent = METRICS[st.sizeKey].short;
  }

  function renderKPIs(){
    const yr = st.year;
    let totPop = 0, wY = 0, wX = 0, pastPop = 0, pastCnt = 0, activeCnt = 0;
    const ym = METRICS[st.yKey], xm = METRICS[st.xKey];
    const ms = ym.ms;
    DATA.countries.forEach(c => {
      if (st.hiddenRegs.has(c.r)) return;
      const vx = valAt(c, st.xKey, yr), vy = valAt(c, st.yKey, yr), vp = valAt(c, 'pop', yr) || 0;
      if (vx == null || vy == null) return;
      activeCnt++; totPop += vp; wX += vx * vp; wY += vy * vp;
      const ok = ms.op === '>=' ? vy >= ms.val : vy <= ms.val;
      if (ok) { pastPop += vp; pastCnt++; }
    });
    if (st.playing && pastCnt > st.lastCrossCount && st.lastCrossCount > 0) GeminiUX.Sound.chime(pastCnt % 6, 0.015, 0.12);
    st.lastCrossCount = pastCnt;
    const share = totPop ? (pastPop / totPop * 100) : 0;
    document.getElementById('kpiStrip').innerHTML = `
      <div class="kpi"><span class="k-lbl">Year</span><span class="k-val">${Math.round(yr)}</span><span class="k-sub">${activeCnt} countries shown</span></div>
      <div class="kpi"><span class="k-lbl">World Pop-Weighted ${esc(xm.short)}</span><span class="k-val">${xm.fmt(totPop?wX/totPop:0)}</span><span class="k-sub">${shell.state.opts.v03_log_x?'Log scale':'Linear scale'}</span></div>
      <div class="kpi"><span class="k-lbl">World Pop-Weighted ${esc(ym.short)}</span><span class="k-val">${ym.fmt(totPop?wY/totPop:0)}</span><span class="k-sub">Population weighted</span></div>
      <div class="kpi ok"><span class="k-lbl">Milestone · ${esc(ms.lbl)}</span><span class="k-val">${share.toFixed(1)}% of people</span><span class="k-sub">${pastCnt} of ${activeCnt} countries</span></div>
      <div class="kpi"><span class="k-lbl">Total Population</span><span class="k-val">${METRICS.pop.fmt(totPop)}</span><span class="k-sub">${st.pinned.size} pinned trails</span></div>`;
  }

  function mapX(v, x0, x1, logX, xm){
    if (logX){
      const lo = Math.log10(Math.max(10, xm.min)), hi = Math.log10(xm.max);
      const t = (Math.log10(Math.max(10, v)) - lo) / (hi - lo);
      return x0 + Math.max(0, Math.min(1, t)) * (x1 - x0);
    }
    return x0 + Math.max(0, Math.min(1, (v - xm.min) / (xm.max - xm.min))) * (x1 - x0);
  }
  function mapY(v, y0, y1, ym){
    return y1 - Math.max(0, Math.min(1, (v - ym.min) / (ym.max - ym.min))) * (y1 - y0);
  }

  function drawPanel(bounds, regionFilter, showMargins){
    const { left, top, right, bottom, title } = bounds;
    const xm = METRICS[st.xKey], ym = METRICS[st.yKey];
    const logX = !!shell.state.opts.v03_log_x && xm.logOk;
    const ink = getCss('--ink'), ink2 = getCss('--ink-muted'), line = getCss('--line'), bgSoft = getCss('--bg-soft');

    // Reserve space for Income Mountain ridges if enabled & single-panel
    const mBot = showMargins && shell.state.opts.v03_income_mountain ? 48 : 0;
    const mRight = showMargins && shell.state.opts.v03_income_mountain ? 44 : 0;
    const x0 = left, x1 = right - mRight, y0 = top, y1 = bottom - mBot;

    // Gridlines
    ctx.strokeStyle = line; ctx.lineWidth = 1;
    const xTicks = logX ? (st.xKey === 'gdp' ? [500, 2000, 8000, 32000, 100000] : [1e5, 1e6, 1e7, 1e8, 1e9])
                        : [0, 0.25, 0.5, 0.75, 1].map(t => xm.min + t * (xm.max - xm.min));
    ctx.font = '600 10.5px Inter, system-ui, sans-serif';
    ctx.fillStyle = ink2;
    xTicks.forEach(tv => {
      const px = mapX(tv, x0, x1, logX, xm);
      ctx.beginPath(); ctx.moveTo(px, y0); ctx.lineTo(px, y1); ctx.stroke();
      ctx.textAlign = 'center';
      ctx.fillText(xm.fmt(tv), px, bottom - (mBot ? 4 : -14));
    });
    const yTicks = [0, 0.25, 0.5, 0.75, 1].map(t => ym.min + t * (ym.max - ym.min));
    yTicks.forEach(tv => {
      const py = mapY(tv, y0, y1, ym);
      ctx.beginPath(); ctx.moveTo(x0, py); ctx.lineTo(x1, py); ctx.stroke();
      ctx.textAlign = 'right';
      ctx.fillText(ym.fmt(tv), x0 - 7, py + 3);
    });

    // Watermark year or facet title
    ctx.save();
    ctx.fillStyle = ink;
    ctx.globalAlpha = regionFilter == null ? 0.065 : 0.14;
    ctx.font = regionFilter == null ? '900 96px Inter, system-ui, sans-serif' : '800 18px Inter, system-ui, sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText(title || String(Math.round(st.year)), x1 - 12, regionFilter == null ? y1 - 16 : y0 + 22);
    ctx.restore();

    // Axis labels
    if (showMargins){
      ctx.fillStyle = ink; ctx.font = '700 11.5px Inter, system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(xm.lbl + (logX ? ' (log)' : ' (linear)'), (x0 + x1) / 2, bottom + 22);
      ctx.save();
      ctx.translate(16, (y0 + y1) / 2); ctx.rotate(-Math.PI / 2);
      ctx.fillText(ym.lbl, 0, 0);
      ctx.restore();
    }

    // Milestone crossing gate (IDEA-12)
    if (shell.state.opts.v03_milestones && ym.ms){
      const my = mapY(ym.ms.val, y0, y1, ym);
      ctx.save();
      ctx.strokeStyle = getCss('--ok'); ctx.lineWidth = 1.6; ctx.setLineDash([6, 4]);
      ctx.beginPath(); ctx.moveTo(x0, my); ctx.lineTo(x1, my); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = getCss('--ok'); ctx.font = '700 10.5px Inter, system-ui, sans-serif'; ctx.textAlign = 'left';
      ctx.fillText('Milestone: ' + ym.ms.lbl, x0 + 6, my - 5);
      ctx.restore();
    }

    // Filter countries for this panel
    const pts = [];
    DATA.countries.forEach(c => {
      if (st.hiddenRegs.has(c.r)) return;
      if (regionFilter != null && c.r !== regionFilter) return;
      const vx = valAt(c, st.xKey, st.year), vy = valAt(c, st.yKey, st.year), vs = valAt(c, st.sizeKey, st.year) || 1;
      if (vx == null || vy == null) return;
      const px = mapX(vx, x0, x1, logX, xm), py = mapY(vy, y0, y1, ym);
      const rad = Math.max(3, Math.min(regionFilter == null ? 30 : 16, Math.sqrt(vs / (st.sizeKey === 'pop' ? 1.8e6 : st.sizeKey === 'gdp' ? 250 : 1.5))));
      pts.push({ c, px, py, rad, vx, vy, pop: valAt(c,'pop',st.year)||0 });
    });

    // IDEA-08: Gapminder Income-Mountain Marginal KDE Ridges
    if (showMargins && shell.state.opts.v03_income_mountain && pts.length){
      const bins = 56;
      const dx = new Array(bins).fill(0), dy = new Array(bins).fill(0);
      let maxDx = 0, maxDy = 0;
      pts.forEach(p => {
        const ux = (p.px - x0) / Math.max(1, x1 - x0);
        const uy = (p.py - y0) / Math.max(1, y1 - y0);
        const wgt = Math.max(1, p.pop);
        for (let b = 0; b < bins; b++){
          const bx = (b + 0.5) / bins;
          const kx = Math.exp(-0.5 * Math.pow((bx - ux) / 0.055, 2));
          dx[b] += wgt * kx;
          const ky = Math.exp(-0.5 * Math.pow((bx - uy) / 0.055, 2));
          dy[b] += wgt * ky;
        }
      });
      maxDx = Math.max(1, ...dx); maxDy = Math.max(1, ...dy);
      // Bottom Income Mountain
      ctx.beginPath(); ctx.moveTo(x0, y1 + mBot - 14);
      for (let b = 0; b < bins; b++){
        const px = x0 + ((b + 0.5) / bins) * (x1 - x0);
        const ph = (dx[b] / maxDx) * (mBot - 18);
        ctx.lineTo(px, y1 + mBot - 14 - ph);
      }
      ctx.lineTo(x1, y1 + mBot - 14); ctx.closePath();
      ctx.fillStyle = getCss('--acc-soft'); ctx.fill();
      ctx.strokeStyle = getCss('--acc'); ctx.lineWidth = 1.4; ctx.stroke();
      ctx.fillStyle = ink2; ctx.font = '600 9.5px Inter, system-ui, sans-serif'; ctx.textAlign = 'left';
      ctx.fillText('Pop-weighted density mountain', x0 + 4, y1 + 11);

      // Right Y-axis ridge
      ctx.beginPath(); ctx.moveTo(x1 + 4, y0);
      for (let b = 0; b < bins; b++){
        const py = y0 + ((b + 0.5) / bins) * (y1 - y0);
        const pw = (dy[b] / maxDy) * (mRight - 10);
        ctx.lineTo(x1 + 4 + pw, py);
      }
      ctx.lineTo(x1 + 4, y1); ctx.closePath();
      ctx.fillStyle = getCss('--ok-soft'); ctx.fill();
      ctx.strokeStyle = getCss('--ok'); ctx.lineWidth = 1.4; ctx.stroke();
    }

    // IDEA-11: Population-Weighted Regional Centroids & IQR Ellipses
    if (shell.state.opts.v03_centroids){
      const regsToDraw = regionFilter != null ? [regionFilter] : DATA.regions.map((_, i) => i).filter(i => !st.hiddenRegs.has(i));
      regsToDraw.forEach(ri => {
        const rp = pts.filter(p => p.c.r === ri);
        if (rp.length < 3) return;
        const totP = rp.reduce((s,p)=>s+p.pop, 0) || 1;
        const cx = rp.reduce((s,p)=>s+p.px*p.pop, 0) / totP;
        const cy = rp.reduce((s,p)=>s+p.py*p.pop, 0) / totP;
        const xs = rp.map(p=>p.px).sort((a,b)=>a-b);
        const ys = rp.map(p=>p.py).sort((a,b)=>a-b);
        const rx = Math.max(10, (xs[Math.floor(xs.length*0.75)] - xs[Math.floor(xs.length*0.25)]) / 2);
        const ry = Math.max(10, (ys[Math.floor(ys.length*0.75)] - ys[Math.floor(ys.length*0.25)]) / 2);
        ctx.save();
        ctx.strokeStyle = regColor(ri); ctx.fillStyle = regColor(ri);
        ctx.globalAlpha = 0.14;
        ctx.beginPath(); ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2); ctx.fill();
        ctx.globalAlpha = 0.7; ctx.lineWidth = 1.5; ctx.setLineDash([4,3]); ctx.stroke();
        ctx.setLineDash([]); ctx.globalAlpha = 1;
        // Diamond centroid
        ctx.beginPath(); ctx.moveTo(cx, cy - 7); ctx.lineTo(cx + 7, cy); ctx.lineTo(cx, cy + 7); ctx.lineTo(cx - 7, cy); ctx.closePath();
        ctx.fill(); ctx.strokeStyle = getCss('--bg-elev'); ctx.lineWidth = 1.5; ctx.stroke();
        ctx.restore();
      });
    }

    // IDEA-07: NYT Connected-Scatterplot Motion Trails for pinned countries
    if (shell.state.opts.v03_trails){
      pts.filter(p => st.pinned.has(p.c.n)).forEach(p => {
        const col = regColor(p.c.r);
        const trail = [];
        DATA.years.forEach((yr, yi) => {
          if (yr > st.year) return;
          const vx = p.c[st.xKey][yi], vy = p.c[st.yKey][yi];
          if (vx != null && vy != null) trail.push({ yr, x: mapX(vx, x0, x1, logX, xm), y: mapY(vy, y0, y1, ym) });
        });
        trail.push({ yr: Math.round(st.year), x: p.px, y: p.py });
        if (trail.length < 2) return;
        ctx.save();
        ctx.strokeStyle = col; ctx.lineWidth = 2.4; ctx.globalAlpha = 0.85;
        ctx.beginPath();
        trail.forEach((t, i) => i === 0 ? ctx.moveTo(t.x, t.y) : ctx.lineTo(t.x, t.y));
        ctx.stroke();
        // Decade nodes & year annotations
        ctx.fillStyle = col; ctx.font = '700 9.5px Inter, system-ui, sans-serif'; ctx.textAlign = 'center';
        trail.forEach((t, i) => {
          if (i === 0 || (t.yr % 20 === 0 && i < trail.length - 1)){
            ctx.beginPath(); ctx.arc(t.x, t.y, 2.8, 0, Math.PI * 2); ctx.fill();
            if (regionFilter == null) ctx.fillText(String(t.yr), t.x, t.y - 6);
          }
        });
        // Directional arrowhead near current bubble
        const prev = trail[trail.length - 2], cur = trail[trail.length - 1];
        const ang = Math.atan2(cur.y - prev.y, cur.x - prev.x);
        ctx.beginPath();
        ctx.moveTo(cur.x, cur.y);
        ctx.lineTo(cur.x - Math.cos(ang - 0.42) * 9, cur.y - Math.sin(ang - 0.42) * 9);
        ctx.lineTo(cur.x - Math.cos(ang + 0.42) * 9, cur.y - Math.sin(ang + 0.42) * 9);
        ctx.closePath(); ctx.fill();
        ctx.restore();
      });
    }

    // Draw bubbles largest-first so small bubbles stay clickable (translucent glass lens when GPU 200k galaxy is active)
    const gpuOn = gpu.ok && !!shell.state.opts.v03_gpu_pop_cloud;
    pts.sort((a,b) => b.rad - a.rad);
    const hasPins = st.pinned.size > 0 && shell.state.opts.v03_trails;
    pts.forEach(p => {
      const col = regColor(p.c.r);
      const isPin = st.pinned.has(p.c.n);
      ctx.beginPath(); ctx.arc(p.px, p.py, p.rad, 0, Math.PI * 2);
      ctx.fillStyle = col;
      ctx.globalAlpha = gpuOn
        ? (isPin ? 0.36 : hasPins ? 0.16 : 0.24)
        : (isPin ? 0.92 : hasPins ? 0.56 : 0.78);
      ctx.fill();
      if (gpuOn && p.rad >= 5){
        // PR 684 Fresnel upper-left specular lens crescent on glass orb
        ctx.beginPath();
        ctx.arc(p.px - p.rad * 0.24, p.py - p.rad * 0.24, Math.max(1.5, p.rad * 0.35), 0, Math.PI * 2);
        ctx.fillStyle = '#ffffff';
        ctx.globalAlpha = isPin ? 0.34 : 0.18;
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      ctx.beginPath(); ctx.arc(p.px, p.py, p.rad, 0, Math.PI * 2);
      ctx.strokeStyle = isPin ? ink : (gpuOn ? col : getCss('--bg-elev'));
      ctx.lineWidth = isPin ? 2.2 : (gpuOn ? 1.4 : 1);
      if (shell.state.opts.v03_direct_labels && !isPin && REG_PATTERNS[p.c.r] === 'dashed') ctx.setLineDash([3,2]);
      ctx.stroke();
      ctx.setLineDash([]);
      hitBubbles.push(p);
    });

    // Collision-avoided direct labels for pinned + top populous bubbles
    if (shell.state.opts.v03_direct_labels){
      const labelPts = pts.filter(p => st.pinned.has(p.c.n)).concat(pts.filter(p => !st.pinned.has(p.c.n)).slice(0, regionFilter == null ? 7 : 3));
      const placed = [];
      ctx.font = '700 11px Inter, system-ui, sans-serif';
      labelPts.forEach(p => {
        const tw = ctx.measureText(p.c.n).width + 8;
        const lx = p.px + p.rad + 4, ly = p.py;
        const box = { x1: lx, y1: ly - 7, x2: lx + tw, y2: ly + 7 };
        if (box.x2 > x1) { box.x1 = p.px - p.rad - tw - 4; box.x2 = p.px - p.rad - 4; }
        if (!st.pinned.has(p.c.n) && placed.some(b => !(box.x2 < b.x1 || box.x1 > b.x2 || box.y2 < b.y1 || box.y1 > b.y2))) return;
        placed.push(box);
        ctx.fillStyle = getCss('--bg-elev'); ctx.globalAlpha = 0.85;
        ctx.beginPath(); ctx.roundRect(box.x1 - 2, box.y1 - 1, tw, 15, 4); ctx.fill();
        ctx.globalAlpha = 1;
        ctx.fillStyle = ink; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
        ctx.fillText(p.c.n, box.x1 + 2, ly);
      });
    }
  }

  function drawWorld(animateMorph){
    const w = canvas.clientWidth, h = canvas.clientHeight;
    ctx.clearRect(0, 0, w, h);
    hitBubbles = [];
    document.getElementById('yearReadout').textContent = Math.round(st.year);
    document.getElementById('yearSlider').value = st.year;

    if (shell.state.opts.v03_small_multiples){
      const padL = 62, padT = 18, padR = 16, padB = 34, gapX = 48, gapY = 34;
      const pw = (w - padL - padR - gapX) / 2;
      const ph = (h - padT - padB - gapY) / 2;
      DATA.regions.forEach((rn, ri) => {
        const col = ri % 2, row = Math.floor(ri / 2);
        const left = padL + col * (pw + gapX);
        const top = padT + row * (ph + gapY);
        drawPanel({ left, top, right: left + pw, bottom: top + ph, title: rn }, ri, false);
      });
    } else {
      drawPanel({ left: 66, top: 18, right: w - 18, bottom: h - 36 }, null, true);
    }
    syncWorldGpu(hitBubbles, w, h, animateMorph);
  }

  function refreshAll(){
    renderRegLegend();
    renderKPIs();
    drawWorld(true);
  }

  canvas.addEventListener('mousemove', e => {
    const r = canvas.getBoundingClientRect();
    const mx = e.clientX - r.left, my = e.clientY - r.top;
    let best = null;
    for (let i = hitBubbles.length - 1; i >= 0; i--){
      const b = hitBubbles[i];
      const d = Math.hypot(b.px - mx, b.py - my);
      if (d <= Math.max(7, b.rad + 2)) { best = b; break; }
    }
    if (best){
      const c = best.c, yr = Math.round(st.year);
      shell.showTip(e.clientX, e.clientY, `<h4>${esc(c.n)} · ${esc(DATA.regions[c.r])} (${yr})</h4>
        <div class="t-row"><span>GDP/person</span><b>${METRICS.gdp.fmt(valAt(c,'gdp',yr)||0)}</b></div>
        <div class="t-row"><span>Life expectancy</span><b>${METRICS.lex.fmt(valAt(c,'lex',yr)||0)}</b></div>
        <div class="t-row"><span>Population</span><b>${METRICS.pop.fmt(valAt(c,'pop',yr)||0)}</b></div>
        <div class="t-row"><span>Fertility / Child mort.</span><b>${(valAt(c,'tfr',yr)||0).toFixed(2)} · ${(valAt(c,'u5',yr)||0).toFixed(1)}/1k</b></div>
        <div style="font-size:10.5px;color:var(--acc);margin-top:4px;">Click to ${st.pinned.has(c.n)?'unpin':'pin'} 1960-2020 connected trail</div>`);
    } else shell.hideTip();
  });
  canvas.addEventListener('mouseleave', () => shell.hideTip());
  canvas.addEventListener('click', e => {
    const r = canvas.getBoundingClientRect();
    const mx = e.clientX - r.left, my = e.clientY - r.top;
    for (let i = hitBubbles.length - 1; i >= 0; i--){
      const b = hitBubbles[i];
      if (Math.hypot(b.px - mx, b.py - my) <= Math.max(7, b.rad + 2)){
        if (st.pinned.has(b.c.n)) st.pinned.delete(b.c.n); else st.pinned.add(b.c.n);
        GeminiUX.Sound.chime(st.pinned.has(b.c.n) ? 5 : 1);
        refreshAll();
        return;
      }
    }
  });

  let lastTs = performance.now();
  function tick(ts){
    const dt = Math.min(0.05, (ts - lastTs) / 1000);
    lastTs = ts;
    if (st.playing && !shell.state.calm){
      st.year += dt * 4.5;
      if (st.year >= 2020){ st.year = 2020; st.playing = false; syncPlayBtn(); }
      renderKPIs();
      drawWorld(false);
    }
    if (gpu.ok) gpu.render(ts, shell.state.theme === 'dark', shell.state.calm);
    requestAnimationFrame(tick);
  }

  window.addEventListener('resize', () => { resizeCanvas(); drawWorld(false); });
  if (window.ResizeObserver) new ResizeObserver(() => { resizeCanvas(); drawWorld(false); }).observe(canvas.parentElement);
  syncPlayBtn();
  syncQuickBtns();
  resizeCanvas();
  syncGpuControls();
  refreshAll();
  requestAnimationFrame(tick);
})();
"""

    os.makedirs(out_dir, exist_ok=True)
    html = wrap_html(
        title="V03 · Gapminder World Health & Wealth (1960–2020)",
        subtitle="195 countries · NYT connected trails, income mountain & small multiples",
        badge_text="REAL DATA · CC-BY 4.0",
        badge_class="badge-real",
        stage_html=stage_html,
        hud_html=hud_html,
        script_body=script_body,
        extra_css=extra_css,
    )
    out_path = os.path.join(out_dir, 'index.html')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
    return out_path
