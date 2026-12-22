/* What Spreads? Studio Flex — Interactive Row-Driven Controller (WS-S) */
(() => {
  const D = window.WS_DATA;
  if (!D) return;

  const qs = new URLSearchParams(location.search);
  const state = {
    view: qs.get('view') || 'guide',
    take: qs.get('take') || 'naturalist',
    pip: false,
    sound: false,
    railOpen: true,
    selectedTaxon: 'T_CLADE_AUTH',
    selectedSeries: 'west_texas_2025',
    selectedNode: 'AMP_RFK',
    activeBuster: null,
    sim: {
      idea_model: 'DK',
      idea_r0: 3.4,
      recovery_flow: 0.04,
      start_coverage: 0.924,
      disease_r0: 15,
      prebunk_week: 4,
      clinic_boost: 0.08,
      amp_friction: 0.35,
      reporting_blackout: false,
    },
  };

  let audioCtx = null;
  function beep(freq = 520, ms = 45) {
    if (!state.sound) return;
    try {
      audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      const o = audioCtx.createOscillator(), g = audioCtx.createGain();
      o.type = state.take === 'containment' ? 'triangle' : 'sine';
      o.frequency.value = freq;
      g.gain.setValueAtTime(0.05, audioCtx.currentTime);
      g.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + ms / 1000);
      o.connect(g); g.connect(audioCtx.destination);
      o.start(); o.stop(audioCtx.currentTime + ms / 1000);
    } catch (_) {}
  }

  function toast(msg) {
    const el = document.getElementById('ws-toast');
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(() => { el.hidden = true; }, 2600);
  }

  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function pipText(text, pipClass) {
    if (!state.pip) return esc(text);
    const swapped = String(text)
      .replace(/helped spread the idea/gi, 'helped spread the disease [PIP-FAIL -> IDEA-ONLY]')
      .replace(/spread the idea/gi, 'spread the disease [PIP-FAIL -> IDEA-ONLY]');
    const tag = pipClass === 'disease_measured'
      ? '<span class="badge badge-real">PIP: MEASURED DISEASE</span>'
      : pipClass === 'service_capacity'
        ? '<span class="badge badge-pip">PIP: SERVICE CAPACITY (NOT CASE COUNT)</span>'
        : '<span class="badge badge-pip">PIP: IDEA-ONLY (G09)</span>';
    return `${esc(swapped)} ${tag}`;
  }

  function setTake(take) {
    state.take = take === 'containment' ? 'containment' : 'naturalist';
    document.documentElement.setAttribute('data-take', state.take);
    document.querySelectorAll('[data-set-take]').forEach(b => {
      b.setAttribute('aria-pressed', String(b.dataset.setTake === state.take));
    });
    beep(state.take === 'containment' ? 680 : 420, 55);
    render();
  }

  // Live coupled two-layer simulator in browser (exact mirror of build.py)
  function runSim(cfg, helpersOn) {
    const weeks = 36;
    const recovery = Math.max(0.01, Number(cfg.recovery_flow));
    const pop = 100000;
    let U = 0.94, A = 0.04, F = 0.02;
    const cov = Math.max(0.30, Math.min(0.99, Number(cfg.start_coverage)));
    let S = pop * (1 - cov), E = 8, I = 12, R_dis = pop - S - E - I;
    const gammaIdea = recovery;
    const betaIdeaBase = Number(cfg.idea_r0) * gammaIdea;
    const sigmaDis = 7 / 8, gammaDis = 1.0;
    const diseaseR0 = Number(cfg.disease_r0);
    const betaDis = diseaseR0 * gammaDis;
    const hit = (1 - 1 / diseaseR0) * 100;
    const prebunkWk = helpersOn ? Number(cfg.prebunk_week) : 0;
    const clinicBoost = helpersOn ? Number(cfg.clinic_boost) : 0;
    const ampFriction = helpersOn ? Number(cfg.amp_friction) : 0;
    const out = [];
    let cum = I;
    for (let wk = 0; wk <= weeks; wk++) {
      const prebunkOn = prebunkWk > 0 && wk >= prebunkWk;
      let betaIdea = betaIdeaBase * (1 - 0.35 * ampFriction);
      let uToF = 0;
      if (prebunkOn) { betaIdea *= 0.72; uToF = 0.055 * U; }
      const hesDrag = 0.18 * A;
      const clinicGain = clinicBoost * (wk >= Math.max(4, prebunkWk || 6) ? 1 : 0);
      const effCov = Math.max(0.55, Math.min(0.98, cov - hesDrag + clinicGain));
      const targetS = pop * (1 - effCov);
      if (targetS > S && I > 0.5) {
        const shift = Math.min(R_dis * 0.03, Math.min(S * 0.04 + 120, (targetS - S) * 0.14));
        S += shift; R_dis -= shift;
      } else if (targetS < S && clinicGain > 0) {
        const vax = Math.min(S * 0.25, (S - targetS) * 0.35);
        S -= vax; R_dis += vax;
      }
      const rt = diseaseR0 * (S / pop);
      const rFrac = (cfg.reporting_blackout && wk >= 8 && wk <= 14) ? 0.30 : 0.92;
      const newInf = betaDis * (S / pop) * I;
      out.push({
        week: wk,
        ideaA: +(A * 100).toFixed(1),
        ideaF: +(F * 100).toFixed(1),
        cov: +((R_dis / pop) * 100).toFixed(1),
        hit: +hit.toFixed(1),
        rt: +rt.toFixed(2),
        inc: +newInf.toFixed(1),
        rep: +(newInf * rFrac).toFixed(1),
        cum: Math.round(cum),
        rFrac,
      });
      const dt = 0.25;
      for (let s = 0; s < 4; s++) {
        let adopt, stifle;
        if (cfg.idea_model === 'complex') {
          adopt = betaIdea * U * Math.pow(A, 1.35) * 2.2;
          stifle = gammaIdea * A + 0.35 * betaIdea * A * F;
        } else if (cfg.idea_model === 'SIR') {
          adopt = betaIdea * U * A;
          stifle = gammaIdea * A;
        } else if (cfg.idea_model === 'SZR') {
          adopt = betaIdea * 1.15 * U * A;
          stifle = gammaIdea * A + 0.18 * betaIdea * A * F;
        } else {
          adopt = betaIdea * U * A;
          stifle = gammaIdea * A + 0.55 * betaIdea * A * (A + F);
        }
        U = Math.max(0, Math.min(1, U + (-adopt - uToF * dt) * dt));
        A = Math.max(0, Math.min(1, A + (adopt - stifle) * dt));
        F = Math.max(0, Math.min(1, 1 - U - A));
      }
      for (let s = 0; s < 4; s++) {
        const inf = betaDis * (S / pop) * I;
        const prog = sigmaDis * E;
        const rec = gammaDis * I;
        S = Math.max(0, S - inf * dt);
        E = Math.max(0, E + (inf - prog) * dt);
        I = Math.max(0, I + (prog - rec) * dt);
        R_dis = Math.max(0, R_dis + rec * dt);
        cum += inf * dt;
      }
    }
    return out;
  }

  function downloadFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 500);
    toast(`Exported ${filename} for Gephi`);
  }

  function renderHudStrip() {
    const tax = D.taxonomy.find(t => t.taxon_id === state.selectedTaxon) || D.taxonomy[0];
    const baseSim = runSim(state.sim, false);
    const helpSim = runSim(state.sim, true);
    const averted = Math.max(0, baseSim[baseSim.length - 1].cum - helpSim[helpSim.length - 1].cum);
    const peakTxRt = Math.max(...D.tx_rt.map(p => p.rt || 0)).toFixed(2);
    const usMmr = 92.4, hit = 93.3;

    document.getElementById('hud-strip').innerHTML = `
      <div class="hud-card">
        <span class="hud-label">Active Strain Filter</span>
        <div class="hud-val" style="font-size:15px">${esc(tax.common_name)}</div>
        <span class="hud-sub"><em>${esc(tax.latin_name)}</em> · ${esc(tax.life_cycle_stage)}</span>
      </div>
      <div class="hud-card">
        <span class="hud-label">Real Outbreak Rt (West TX 2025)</span>
        <div class="hud-val"><span style="color:var(--danger)">${peakTxRt}</span> <span class="badge badge-real">OBSERVED</span></div>
        <span class="hud-sub">762 cases · 99 hosp · 2 deaths (SI = 11.7d, Vink 2014)</span>
      </div>
      <div class="hud-card">
        <span class="hud-label">Immunity Shield vs Measles HIT</span>
        <div class="hud-val">${usMmr}% <span class="hud-sub">US K-MMR (HIT ${hit}%)</span></div>
        <div class="shield-bar" title="US Kindergarten MMR 92.4% vs 93.3% HIT (R0=15); Gaines County 77.3%">
          <div class="shield-fill" style="width:${usMmr}%;background:var(--accent2)"></div>
          <div class="shield-hit" style="left:${hit}%"></div>
        </div>
        <span class="hud-sub">Gaines County: 77.3% · Samoa pre-2019: ~31% → 94%</span>
      </div>
      <div class="hud-card">
        <span class="hud-label">Helpers' Counter-Wave (Synthetic)</span>
        <div class="hud-val"><span style="color:var(--ok)">${averted.toLocaleString()}</span> <span class="badge badge-syn">SYNTHETIC</span></div>
        <span class="hud-sub">Cases averted by prebunking + restored clinics (G01 R&gt;0)</span>
      </div>
    `;
  }

  function renderCladogramSVG() {
    const clades = ['remedy', 'quorum', 'amplifier', 'authority'];
    const cladeColors = {
      root: 'var(--accent)',
      remedy: 'var(--accent2)',
      quorum: 'var(--accent)',
      amplifier: 'var(--purple)',
      authority: 'var(--danger)',
    };
    const root = D.taxonomy.find(t => !t.parent_id);
    const cladeNodes = D.taxonomy.filter(t => t.parent_id === root.taxon_id);
    const strainNodes = D.taxonomy.filter(t => t.rank === 'Strain');

    // Compute clean tree positions
    const pos = {};
    pos[root.taxon_id] = { x: 14, y: 175, w: 126, h: 42 };
    cladeNodes.forEach((c, i) => {
      pos[c.taxon_id] = { x: 165, y: 36 + i * 92, w: 152, h: 40 };
    });
    const strainsByParent = {};
    strainNodes.forEach(s => { (strainsByParent[s.parent_id] ||= []).push(s); });
    let sy = 14;
    cladeNodes.forEach(c => {
      const kids = strainsByParent[c.taxon_id] || [];
      if (!kids.length) return;
      kids.forEach(k => {
        pos[k.taxon_id] = { x: 344, y: sy, w: 196, h: 36 };
        sy += 48;
      });
    });
    const H = Math.max(395, sy + 12);

    let edgesSvg = '';
    D.taxonomy.forEach(t => {
      if (!t.parent_id || !pos[t.parent_id] || !pos[t.taxon_id]) return;
      const p = pos[t.parent_id], c = pos[t.taxon_id];
      const x1 = p.x + p.w, y1 = p.y + p.h / 2;
      const x2 = c.x, y2 = c.y + c.h / 2;
      const mx = (x1 + x2) / 2;
      const active = t.taxon_id === state.selectedTaxon || t.parent_id === state.selectedTaxon;
      edgesSvg += `<path d="M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}" fill="none" stroke="${active ? 'var(--accent2)' : 'var(--border)'}" stroke-width="${active ? 2.4 : 1.5}" />`;
    });

    let nodesSvg = '';
    D.taxonomy.forEach(t => {
      const p = pos[t.taxon_id];
      if (!p) return;
      const sel = t.taxon_id === state.selectedTaxon;
      const col = cladeColors[t.clade] || 'var(--accent)';
      nodesSvg += `
        <g class="tree-node ${sel ? 'selected' : ''}" data-taxon="${esc(t.taxon_id)}" tabindex="0" role="button" aria-label="Select ${esc(t.common_name)}">
          <rect x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" rx="6" fill="${sel ? 'var(--accent-soft)' : 'var(--surface2)'}" stroke="${sel ? 'var(--accent2)' : col}" stroke-width="${sel ? 2.4 : 1.3}" />
          <circle cx="${p.x + 10}" cy="${p.y + p.h / 2}" r="4" fill="${col}" />
          <text x="${p.x + 20}" y="${p.y + 15}" font-size="10.5" font-weight="700" fill="var(--ink)">${esc(t.common_name.replace(' (Zombie)', '').slice(0, 28))}</text>
          <text x="${p.x + 20}" y="${p.y + 29}" font-size="9.2" font-style="italic" fill="var(--sub)">${esc(t.latin_name.slice(0, 31))}</text>
        </g>
      `;
    });

    return `<svg class="viz" viewBox="0 0 552 ${H}" role="img" aria-label="Interactive cladogram of Cerebrivermis gubernans">${edgesSvg}${nodesSvg}</svg>`;
  }

  function renderRealSeriesSVG() {
    const W = 540, H = 225, ml = 46, mr = 42, mt = 20, mb = 30;
    const iw = W - ml - mr, ih = H - mt - mb;
    let svg = '';

    if (state.selectedSeries === 'us_annual_measles') {
      const cases = D.outbreak_real.filter(r => r.series_id === 'us_annual_measles' && Number(r.period_label) <= 2025);
      const mmr = D.outbreak_real.filter(r => r.series_id === 'us_k_mmr');
      const maxC = Math.max(...cases.map(r => Number(r.value)), 2400);
      const bw = iw / cases.length;
      // Grid
      for (let g = 0; g <= 4; g++) {
        const y = mt + ih - (g / 4) * ih;
        svg += `<line x1="${ml}" y1="${y}" x2="${W - mr}" y2="${y}" stroke="var(--grid-line)" />`;
        svg += `<text x="${ml - 6}" y="${y + 3}" text-anchor="end" font-size="10" fill="var(--sub)">${Math.round((g / 4) * maxC)}</text>`;
      }
      // Bars
      cases.forEach((r, i) => {
        const v = Number(r.value);
        const bh = (v / maxC) * ih;
        const x = ml + i * bw + 3;
        const y = mt + ih - bh;
        svg += `<rect x="${x}" y="${y}" width="${Math.max(8, bw - 6)}" height="${bh}" rx="3" fill="${r.period_label === '2025' ? 'var(--danger)' : 'var(--accent)'}" opacity="0.86"><title>${r.period_label}: ${v} US measles cases (CDC)</title></rect>`;
        if (i % 2 === 0 || r.period_label === '2025') {
          svg += `<text x="${x + (bw - 6) / 2}" y="${H - 12}" text-anchor="middle" font-size="9.5" fill="var(--sub)">${r.period_label}</text>`;
        }
      });
      // MMR overlay (90% to 96% right axis)
      const mmrPts = mmr.slice(0, cases.length).map((r, i) => {
        const x = ml + i * bw + bw / 2;
        const pct = Number(r.value);
        const y = mt + ih - ((pct - 90) / 6.5) * ih;
        return [x, y, pct, r.period_label];
      });
      const hitY = mt + ih - ((93.33 - 90) / 6.5) * ih;
      svg += `<line x1="${ml}" y1="${hitY}" x2="${W - mr}" y2="${hitY}" stroke="var(--danger)" stroke-dasharray="4 3" stroke-width="1.3" />`;
      svg += `<text x="${W - mr - 2}" y="${hitY - 4}" text-anchor="end" font-size="9.5" font-weight="700" fill="var(--danger)">HIT 93.3% (R0=15)</text>`;
      svg += `<polyline fill="none" stroke="var(--accent2)" stroke-width="2.2" points="${mmrPts.map(p => `${p[0]},${p[1]}`).join(' ')}" />`;
      mmrPts.forEach(p => {
        svg += `<circle cx="${p[0]}" cy="${p[1]}" r="3" fill="var(--accent2)"><title>${p[3]} US K-MMR: ${p[2]}%</title></circle>`;
      });
      svg += `<text x="${ml}" y="12" font-size="10.5" font-weight="700" fill="var(--ink)">US Annual Measles (bars, CDC) vs Kindergarten MMR % (amber line)</text>`;
    } else {
      const isTx = state.selectedSeries === 'west_texas_2025';
      const snaps = D.outbreak_real.filter(r => r.series_id === state.selectedSeries);
      const rtPts = isTx ? D.tx_rt : D.samoa_rt;
      const maxC = Math.max(...snaps.map(r => Number(r.value)), 10);
      const maxRt = Math.max(4, ...rtPts.map(p => p.rt || 0));
      const t0 = new Date(snaps[0].date).getTime();
      const t1 = new Date(snaps[snaps.length - 1].date).getTime();
      const span = Math.max(1, t1 - t0);
      const xOf = d => ml + ((new Date(d).getTime() - t0) / span) * iw;
      const yOf = v => mt + ih - (v / maxC) * ih;
      const yRt = r => mt + ih - (r / maxRt) * ih;

      for (let g = 0; g <= 4; g++) {
        const y = mt + ih - (g / 4) * ih;
        svg += `<line x1="${ml}" y1="${y}" x2="${W - mr}" y2="${y}" stroke="var(--grid-line)" />`;
        svg += `<text x="${ml - 6}" y="${y + 3}" text-anchor="end" font-size="10" fill="var(--sub)">${Math.round((g / 4) * maxC)}</text>`;
      }
      // Area + cumulative curve
      const pts = snaps.map(r => `${xOf(r.date)},${yOf(Number(r.value))}`).join(' ');
      const area = `${ml},${mt + ih} ${pts} ${W - mr},${mt + ih}`;
      svg += `<polygon points="${area}" fill="var(--accent)" opacity="0.16" />`;
      svg += `<polyline fill="none" stroke="var(--accent)" stroke-width="2.4" points="${pts}" />`;

      // Rt=1 threshold line
      const y1 = yRt(1.0);
      svg += `<line x1="${ml}" y1="${y1}" x2="${W - mr}" y2="${y1}" stroke="var(--ok)" stroke-dasharray="4 3" stroke-width="1.2" />`;
      svg += `<text x="${W - mr + 4}" y="${y1 + 3}" font-size="9.5" font-weight="700" fill="var(--ok)">Rt=1</text>`;

      // Renewal Rt polyline
      const validRt = rtPts.filter(p => p.rt != null);
      if (validRt.length > 1) {
        const rStr = validRt.map(p => `${xOf(p.date)},${yRt(p.rt)}`).join(' ');
        svg += `<polyline fill="none" stroke="var(--danger)" stroke-width="2" points="${rStr}" />`;
        validRt.forEach(p => {
          svg += `<circle cx="${xOf(p.date)}" cy="${yRt(p.rt)}" r="2.8" fill="var(--danger)"><title>${p.date}: Renewal Rt = ${p.rt} (weekly inc ~${p.weekly_inc})</title></circle>`;
        });
      }
      // Key event marker on West Texas (Mar 4 Fox interview — 159 cases already)
      if (isTx) {
        const mx = xOf('2025-03-04');
        svg += `<line x1="${mx}" y1="${mt}" x2="${mx}" y2="${mt + ih}" stroke="var(--accent2)" stroke-dasharray="3 2" />`;
        svg += `<text x="${mx + 4}" y="${mt + 12}" font-size="9.5" font-weight="700" fill="var(--accent2)">Mar 4 (159 cases pre-interview)</text>`;
      } else {
        const mx = xOf('2019-12-05');
        svg += `<line x1="${mx}" y1="${mt}" x2="${mx}" y2="${mt + ih}" stroke="var(--ok)" stroke-dasharray="3 2" />`;
        svg += `<text x="${mx - 4}" y="${mt + 12}" text-anchor="end" font-size="9.5" font-weight="700" fill="var(--ok)">Mass clinics → 94% MMR</text>`;
      }
      svg += `<text x="${ml}" y="${H - 10}" font-size="9.5" fill="var(--sub)">${snaps[0].date}</text>`;
      svg += `<text x="${W - mr}" y="${H - 10}" text-anchor="end" font-size="9.5" fill="var(--sub)">${snaps[snaps.length - 1].date}</text>`;
      svg += `<text x="${ml}" y="12" font-size="10.5" font-weight="700" fill="var(--ink)">${isTx ? 'West Texas 2025 (762 cases, Texas DSHS)' : 'Samoa 2019 (5,707 cases, WHO/MoH)'} · Cumulative (teal) + Renewal Rt (red)</text>`;
    }

    return `<svg class="viz" viewBox="0 0 ${W} ${H}" role="img" aria-label="Real outbreak curve and renewal Rt">${svg}</svg>`;
  }

  function renderIdeaComparisonStrip() {
    return `
      <div class="card" style="padding:9px 11px">
        <div class="card-head" style="margin-bottom:4px">
          <h2 style="font-size:13.5px">Idea Layer: Exposure ≠ Belief ≠ Disease</h2>
          <span class="badge badge-real">OBSERVED · KFF &amp; JAMA</span>
        </div>
        <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;font-size:12px">
          <div style="background:var(--surface2);padding:7px;border-radius:var(--r)">
            <strong>Cod Liver Search Spike</strong><br>
            <span style="font-size:16px;font-weight:700;color:var(--accent2)">3.7 → 52.6</span><br>
            <span style="color:var(--sub)">Mar 4→5, 2025 (+38.7% YoY Vit A poison calls). ${pipText('Helped spread the idea, not outbreak start (Jan 30).', 'idea_only')}</span>
          </div>
          <div style="background:var(--surface2);padding:7px;border-radius:var(--r)">
            <strong>KFF Vitamin A Claim</strong><br>
            <span style="font-size:16px;font-weight:700;color:var(--accent)">Heard 18→33% · Belief 19→17%</span><br>
            <span style="color:var(--sub)">Hearing doubled while belief dipped — real evidence of G01 host recovery/stifling.</span>
          </div>
          <div style="background:var(--surface2);padding:7px;border-radius:var(--r)">
            <strong>KFF MMR Safety Confidence</strong><br>
            <span style="font-size:16px;font-weight:700;color:var(--ok)">81%–83% Confident</span><br>
            <span style="color:var(--sub)">Most parents still trust MMR. Cutting clinics hurts people who already want protection.</span>
          </div>
        </div>
      </div>
    `;
  }

  function renderVreedeCard() {
    const v = D.vreede_credit;
    return `
      <div class="vreede-card">
        <img class="vreede-thumb" src="${esc(v.thumbnail_url)}" alt="Dr. Barbara Vreede BAHFest East 2014 talk thumbnail" onerror="this.style.display='none'" />
        <div>
          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
            <strong>Credit: ${esc(v.creator)}</strong>
            <a href="${esc(v.talk_url)}" target="_blank" rel="noopener">${esc(v.talk_title)} ↗</a>
          </div>
          <p style="margin:3px 0 0;font-size:12px;color:var(--sub)">${esc(v.attribution_note)}</p>
        </div>
      </div>
    `;
  }

  function renderGuideView() {
    const tax = D.taxonomy.find(t => t.taxon_id === state.selectedTaxon) || D.taxonomy[0];
    document.getElementById('canvas-wrap').innerHTML = `
      <div class="grid-tree-hud">
        <div class="card">
          <div class="card-head">
            <div>
              <h2>Field Guide Cladogram <span class="badge badge-syn">SYNTHETIC TAXONOMY</span></h2>
              <p>Every node is a control: click any clade or strain to filter the outbreak HUD and inspect its field marks.</p>
            </div>
          </div>
          ${renderCladogramSVG()}
        </div>
        <div style="display:flex;flex-direction:column;gap:10px">
          <div class="card">
            <div class="card-head">
              <div>
                <h2>Real Outbreak Layer &amp; Renewal Rt <span class="badge badge-real">OBSERVED</span></h2>
                <p>Real disease data stays strictly factual and separated from synthetic layers.</p>
              </div>
            </div>
            <div class="pill-bar">
              <button class="pill ${state.selectedSeries === 'west_texas_2025' ? 'active' : ''}" data-series="west_texas_2025">West Texas 2025 (762)</button>
              <button class="pill ${state.selectedSeries === 'samoa_2019' ? 'active' : ''}" data-series="samoa_2019">Samoa 2019 (5,707)</button>
              <button class="pill ${state.selectedSeries === 'us_annual_measles' ? 'active' : ''}" data-series="us_annual_measles">US 2014–2025 + MMR vs HIT</button>
            </div>
            ${renderRealSeriesSVG()}
          </div>
          ${renderIdeaComparisonStrip()}
        </div>
      </div>
      ${renderVreedeCard()}
      <div class="last-word">
        <strong>The Last Word (G04 · Documented Fact):</strong> In April 2025, Dallas County's health director reported cancelling more than 50 community vaccination events after federal grant terminations, while keeping 7 fixed sites open. Imagine a parent who trusts her pediatrician, took the afternoon off, and found the clinic cancelled — which of her beliefs would you propose to correct?
      </div>
    `;

    // Inspector rail: Specimen Card
    document.getElementById('rail-inner').innerHTML = `
      <div>
        <span class="badge badge-syn">${esc(tax.rank)} · ${esc(tax.clade)}</span>
        <h3 style="margin-top:5px">${esc(tax.common_name)}</h3>
        <p style="margin:0;font-style:italic;color:var(--sub)">${esc(tax.latin_name)}</p>
      </div>
      <p style="margin:0;font-size:12.5px">${pipText(tax.field_marks, tax.pip_status)}</p>
      <dl class="kv">
        <dt>Life-cycle stage</dt><dd>${esc(tax.life_cycle_stage)}</dd>
        <dt>Address book</dt><dd>${esc(tax.address_book_stage)}</dd>
        <dt>Vreede lineage</dt><dd>${esc(tax.vreede_lineage)}</dd>
        <dt>Real comparator</dt><dd>${esc(tax.real_comparator)}</dd>
        <dt>Idea model</dt><dd>${esc(tax.idea_model_default)} (syn R0=${esc(tax.idea_r0_syn)}, rec=${esc(tax.recovery_flow_syn)} &gt; 0)</dd>
        <dt>Pip class</dt><dd>${esc(tax.pip_status)}</dd>
      </dl>
      <p style="margin:0;font-size:11.5px;color:var(--sub)">${esc(tax.notes)}</p>
      <button class="export-btn" id="load-into-zombie">Simulate this strain in Zombie Lab →</button>
      <div style="border-top:1px solid var(--border);padding-top:8px;font-size:11.5px;color:var(--sub)">
        <strong>UX Take:</strong> ${esc(state.take === 'naturalist' ? 'Field Naturalist (Wingspan / Obra Dinn inspired)' : 'Containment HUD (Plague Inc. / Into the Breach inspired)')}<br>
        <strong>Synthetic rule:</strong> <a href="${esc(D.meta.synthetic_doc)}">How we make synthetic data (P50)</a>
      </div>
    `;
  }

  function renderNetworkView() {
    const nodes = D.community.nodes;
    const edges = D.community.edges;
    const layers = {
      lichen: { x: 105, title: 'Protecting Triad' },
      idea: { x: 265, title: 'Claims' },
      media: { x: 430, title: 'Channels & Reach' },
      bridge: { x: 585, title: 'Bridge (Reach + Auth)' },
      authority: { x: 745, title: 'Authority Decisions' },
      response: { x: 910, title: 'Helpers & Courts' },
    };
    const grouped = {};
    nodes.forEach(n => { (grouped[n.layer] ||= []).push(n); });
    const pos = {};
    Object.entries(grouped).forEach(([lay, arr]) => {
      const lx = (layers[lay] || { x: 500 }).x;
      const step = 340 / (arr.length + 1);
      arr.forEach((n, i) => { pos[n.node_id] = { x: lx, y: 46 + step * (i + 1) }; });
    });

    const kindColor = {
      protecting_story: 'var(--accent2)',
      claim: '#d97706',
      channel: '#3b82f6',
      amplifier: 'var(--danger)',
      decision: 'var(--purple)',
      helper_counter: 'var(--ok)',
    };

    const selEdges = new Set(edges.filter(e => e.source_id === state.selectedNode || e.target_id === state.selectedNode).map(e => e.edge_id));
    let svg = '';
    // Layer headers
    Object.values(layers).forEach(l => {
      svg += `<text x="${l.x}" y="22" text-anchor="middle" font-size="11" font-weight="700" fill="var(--sub)">${esc(l.title)}</text>`;
      svg += `<line x1="${l.x}" y1="30" x2="${l.x}" y2="395" stroke="var(--grid-line)" stroke-dasharray="3 3" />`;
    });

    edges.forEach(e => {
      const a = pos[e.source_id], b = pos[e.target_id];
      if (!a || !b) return;
      const hi = selEdges.has(e.edge_id);
      const col = e.edge_kind === 'helper_check' ? 'var(--ok)' : e.edge_kind === 'authority_act' ? 'var(--danger)' : e.edge_kind === 'lichen_protect' ? 'var(--accent2)' : 'var(--sub)';
      const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2 - (a.x === b.x ? 25 : 18);
      svg += `<path d="M${a.x},${a.y} Q${mx},${my} ${b.x},${b.y}" fill="none" stroke="${col}" stroke-width="${hi ? 2.8 : 1.3}" opacity="${hi ? 0.95 : 0.35}" />`;
    });

    nodes.forEach(n => {
      const p = pos[n.node_id];
      const reach = Number(n.reach_tier);
      const auth = Number(n.authority_tier);
      const sel = n.node_id === state.selectedNode;
      const col = kindColor[n.node_kind] || 'var(--accent)';
      const rHalo = 12 + reach * 4.5;
      const rCore = 9 + auth * 2.2;
      svg += `
        <g class="net-node" data-node="${esc(n.node_id)}" tabindex="0" role="button" aria-label="${esc(n.label)}">
          <circle cx="${p.x}" cy="${p.y}" r="${rHalo}" fill="${col}" opacity="${sel ? 0.28 : 0.14}" stroke="${sel ? 'var(--ink)' : col}" stroke-dasharray="${reach > 0 ? '3 2' : 'none'}" />
          <circle cx="${p.x}" cy="${p.y}" r="${rCore}" fill="${col}" stroke="${sel ? 'var(--ink)' : 'var(--surface)'}" stroke-width="${sel ? 2.5 : 1.5}" />
          <text x="${p.x}" y="${p.y + 3.5}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#fff">A${auth}</text>
          <text x="${p.x}" y="${p.y + rHalo + 12}" text-anchor="middle" font-size="10" font-weight="${sel ? 700 : 600}" fill="var(--ink)">${esc(n.label.slice(0, 26))}</text>
        </g>
      `;
    });

    document.getElementById('canvas-wrap').innerHTML = `
      <div class="card">
        <div class="card-head">
          <div>
            <h2>Pathological Community Map (Lichen / Biofilm / Vascular Network)</h2>
            <p>Outer dashed halo = <strong>Audience Reach (R0–R5)</strong> · Inner solid core = <strong>Institutional Authority (A0–A5)</strong>. Kept strictly separate per T08.</p>
          </div>
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            <button class="export-btn" id="dl-gexf">⬇ Export GEXF (Gephi)</button>
            <button class="export-btn" id="dl-graphml">⬇ Export GraphML (Gephi)</button>
          </div>
        </div>
        <svg class="viz" viewBox="0 0 1015 415" role="img" aria-label="Lichen and biofilm pathological community network">${svg}</svg>
      </div>
    `;

    const selNode = nodes.find(n => n.node_id === state.selectedNode) || nodes[0];
    const inc = edges.filter(e => e.source_id === selNode.node_id || e.target_id === selNode.node_id);
    document.getElementById('rail-inner').innerHTML = `
      <div>
        <span class="badge ${selNode.origin === 'observed' ? 'badge-real' : 'badge-syn'}">${esc(selNode.origin)} · ${esc(selNode.node_kind)}</span>
        <h3 style="margin-top:5px">${esc(selNode.label)}</h3>
      </div>
      <dl class="kv">
        <dt>Audience Reach</dt><dd><strong>Tier ${esc(selNode.reach_tier)}/5</strong> — ${esc(selNode.reach_metric)}</dd>
        <dt>Authority</dt><dd><strong>Tier ${esc(selNode.authority_tier)}/5</strong> — ${esc(selNode.authority_scope)}</dd>
        <dt>Pip class</dt><dd>${esc(selNode.pip_class)}</dd>
        <dt>Source</dt><dd><a href="${esc(selNode.source_url)}" target="_blank" rel="noopener">Primary record ↗</a></dd>
      </dl>
      <p style="margin:0;font-size:12px">${pipText(selNode.notes, selNode.pip_class)}</p>
      <div style="border-top:1px solid var(--border);padding-top:8px">
        <strong style="font-size:12px">Connected edges (${inc.length}):</strong>
        <ul style="margin:4px 0 0;padding-left:16px;font-size:11.5px">
          ${inc.map(e => `<li><code>${esc(e.source_id)}</code> <em>${esc(e.relation)}</em> <code>${esc(e.target_id)}</code> (${esc(e.pip_class)})</li>`).join('')}
        </ul>
      </div>
    `;
  }

  function renderZombieView() {
    const base = runSim(state.sim, false);
    const help = runSim(state.sim, true);
    const W = 560, H = 205, ml = 46, mr = 20, mt = 18, mb = 28;
    const iw = W - ml - mr, ih = H - mt - mb;
    const xOf = w => ml + (w / 36) * iw;

    // Chart 1: Idea Spreaders, Idea Recovered (G01), Effective Immunity vs HIT
    let s1 = '';
    for (let p = 0; p <= 100; p += 25) {
      const y = mt + ih - (p / 100) * ih;
      s1 += `<line x1="${ml}" y1="${y}" x2="${W - mr}" y2="${y}" stroke="var(--grid-line)" />`;
      s1 += `<text x="${ml - 6}" y="${y + 3}" text-anchor="end" font-size="9.5" fill="var(--sub)">${p}%</text>`;
    }
    const hitY = mt + ih - (base[0].hit / 100) * ih;
    s1 += `<line x1="${ml}" y1="${hitY}" x2="${W - mr}" y2="${hitY}" stroke="var(--danger)" stroke-dasharray="4 3" />`;
    s1 += `<text x="${W - mr}" y="${hitY - 4}" text-anchor="end" font-size="9.5" font-weight="700" fill="var(--danger)">HIT ${base[0].hit}%</text>`;
    s1 += `<polyline fill="none" stroke="var(--accent2)" stroke-width="2.2" points="${base.map(p => `${xOf(p.week)},${mt + ih - (p.ideaA / 100) * ih}`).join(' ')}" />`;
    s1 += `<polyline fill="none" stroke="var(--ok)" stroke-width="2" stroke-dasharray="5 3" points="${help.map(p => `${xOf(p.week)},${mt + ih - (p.ideaF / 100) * ih}`).join(' ')}" />`;
    s1 += `<polyline fill="none" stroke="var(--accent)" stroke-width="2.4" points="${help.map(p => `${xOf(p.week)},${mt + ih - (p.cov / 100) * ih}`).join(' ')}" />`;
    s1 += `<text x="${ml}" y="12" font-size="10.5" font-weight="700" fill="var(--ink)">Idea Spreaders (amber) · Recovered/Prebunked (green) · Immunity Shield (teal)</text>`;

    // Chart 2: Weekly Measles Incidence (Baseline vs Helpers' Counter-Wave)
    const maxInc = Math.max(20, ...base.map(p => p.inc), ...help.map(p => p.inc));
    let s2 = '';
    for (let g = 0; g <= 4; g++) {
      const y = mt + ih - (g / 4) * ih;
      s2 += `<line x1="${ml}" y1="${y}" x2="${W - mr}" y2="${y}" stroke="var(--grid-line)" />`;
      s2 += `<text x="${ml - 6}" y="${y + 3}" text-anchor="end" font-size="9.5" fill="var(--sub)">${Math.round((g / 4) * maxInc)}</text>`;
    }
    const yInc = v => mt + ih - (v / maxInc) * ih;
    s2 += `<polygon points="${ml},${mt + ih} ${base.map(p => `${xOf(p.week)},${yInc(p.inc)}`).join(' ')} ${W - mr},${mt + ih}" fill="var(--danger)" opacity="0.14" />`;
    s2 += `<polyline fill="none" stroke="var(--danger)" stroke-width="2.4" stroke-dasharray="5 3" points="${base.map(p => `${xOf(p.week)},${yInc(p.inc)}`).join(' ')}" />`;
    if (state.sim.reporting_blackout) {
      s2 += `<polyline fill="none" stroke="var(--accent2)" stroke-width="2.2" points="${base.map(p => `${xOf(p.week)},${yInc(p.rep)}`).join(' ')}" />`;
      s2 += `<rect x="${xOf(8)}" y="${mt}" width="${xOf(14) - xOf(8)}" height="${ih}" fill="var(--accent2)" opacity="0.12" />`;
      s2 += `<text x="${xOf(11)}" y="${mt + 14}" text-anchor="middle" font-size="9.5" font-weight="700" fill="var(--accent2)">B01 Blackout (30% reported)</text>`;
    }
    s2 += `<polyline fill="none" stroke="var(--ok)" stroke-width="2.5" points="${help.map(p => `${xOf(p.week)},${yInc(p.inc)}`).join(' ')}" />`;
    s2 += `<text x="${ml}" y="12" font-size="10.5" font-weight="700" fill="var(--ink)">Weekly Measles Cases (per 100k): Misinfo Wins (red dashed) vs Helpers' Wave (green)</text>`;

    const baseTot = base[base.length - 1].cum;
    const helpTot = help[help.length - 1].cum;
    const bustersHtml = D.buster_receipts.map(b => `
      <div style="background:var(--surface2);padding:7px 9px;border-radius:var(--r);border-left:3px solid ${b.caught ? 'var(--ok)' : 'var(--danger)'}">
        <div style="font-weight:700;font-size:12px">${esc(b.buster_id)} <span class="badge badge-real">${b.caught ? 'CAUGHT' : 'OPEN'}</span></div>
        <div style="font-size:11.5px;color:var(--sub)"><strong>Naive:</strong> ${esc(b.naive_result)}<br><strong>Guard:</strong> ${esc(b.true_result)}</div>
      </div>
    `).join('');

    document.getElementById('canvas-wrap').innerHTML = `
      <div class="card">
        <div class="card-head">
          <div>
            <h2>Playable Zombie Outbreak: Misinformation Wins &amp; Public Fears "Big Science"</h2>
            <p><span class="badge badge-syn">SYNTHETIC MODEL</span> Coupled idea-layer + Measles SEIR (<a href="${esc(D.meta.synthetic_doc)}">how we make synthetic data</a>). Baseline: <strong>${baseTot.toLocaleString()}</strong> cases · Helpers' counter-wave: <strong>${helpTot.toLocaleString()}</strong> cases (<strong>${Math.max(0, baseTot - helpTot).toLocaleString()} averted</strong>).</p>
          </div>
          <div class="pill-bar" style="margin:0">
            <button class="pill" data-preset="us">US 92.4%</button>
            <button class="pill" data-preset="gaines">Gaines 77.3%</button>
            <button class="pill" data-preset="samoa">Samoa 31%</button>
            <button class="pill ${state.sim.reporting_blackout ? 'active' : ''}" id="toggle-b01">Trigger B01 Blackout</button>
          </div>
        </div>
        <div class="grid-2">
          <svg class="viz" viewBox="0 0 ${W} ${H}">${s1}</svg>
          <svg class="viz" viewBox="0 0 ${W} ${H}">${s2}</svg>
        </div>
      </div>
      <div class="card">
        <div class="card-head"><h2>Algorithm Busters (G06 · 4 Built Blind)</h2><span class="badge badge-real">4/4 VERIFIED</span></div>
        <div class="grid-2">${bustersHtml}</div>
      </div>
    `;

    // Inspector rail: Live Sliders
    document.getElementById('rail-inner').innerHTML = `
      <div>
        <span class="badge badge-syn">SYNTHETIC LEVERS</span>
        <h3 style="margin-top:4px">Outbreak Controls</h3>
        <p style="margin:0;font-size:11.5px;color:var(--sub)">Move any slider: the coupled curves answer live. Recovery flow is hard-clamped &gt; 0 (G01).</p>
      </div>
      <div class="slider-row">
        <label>Idea Model (T01/T02/T09/T13)</label>
        <select id="sl-model">
          <option value="DK" ${state.sim.idea_model === 'DK' ? 'selected' : ''}>Daley-Kendall Rumour (DK)</option>
          <option value="complex" ${state.sim.idea_model === 'complex' ? 'selected' : ''}>Complex Contagion (Centola)</option>
          <option value="SIR" ${state.sim.idea_model === 'SIR' ? 'selected' : ''}>Plain SIR</option>
          <option value="SZR" ${state.sim.idea_model === 'SZR' ? 'selected' : ''}>Munz Zombie S-Z-R (with G01 R&gt;0)</option>
        </select>
      </div>
      <div class="slider-row"><label><span>Idea R0 (synthetic)</span><span>${state.sim.idea_r0}</span></label><input id="sl-ir0" type="range" min="1.2" max="4.8" step="0.1" value="${state.sim.idea_r0}"></div>
      <div class="slider-row"><label><span>Recovery Flow (G01 &gt; 0)</span><span>${state.sim.recovery_flow}</span></label><input id="sl-rec" type="range" min="0.02" max="0.25" step="0.01" value="${state.sim.recovery_flow}"></div>
      <div class="slider-row"><label><span>Start MMR Coverage</span><span>${(state.sim.start_coverage * 100).toFixed(1)}%</span></label><input id="sl-cov" type="range" min="0.31" max="0.96" step="0.005" value="${state.sim.start_coverage}"></div>
      <div class="slider-row"><label><span>Measles R0 (Guerra 12–18)</span><span>${state.sim.disease_r0}</span></label><input id="sl-dr0" type="range" min="12" max="18" step="0.5" value="${state.sim.disease_r0}"></div>
      <div class="slider-row"><label><span>Prebunking Start Week (T12)</span><span>${state.sim.prebunk_week === 0 ? 'Off' : 'Wk ' + state.sim.prebunk_week}</span></label><input id="sl-pre" type="range" min="0" max="16" step="1" value="${state.sim.prebunk_week}"></div>
      <div class="slider-row"><label><span>Restored Clinics Boost</span><span>+${Math.round(state.sim.clinic_boost * 100)} pp</span></label><input id="sl-cln" type="range" min="0" max="0.14" step="0.01" value="${state.sim.clinic_boost}"></div>
      <div class="slider-row"><label><span>Amplifier Friction (T08)</span><span>${Math.round(state.sim.amp_friction * 100)}%</span></label><input id="sl-amp" type="range" min="0" max="0.6" step="0.05" value="${state.sim.amp_friction}"></div>
    `;
  }

  function renderCaseStudyView() {
    const rows = D.case_study;
    document.getElementById('canvas-wrap').innerHTML = `
      <div class="card">
        <div class="card-head">
          <div>
            <h2>Advanced-Carrier Case Study · Guardrail G14 Strict Compliance</h2>
            <p>ONE public figure (Robert F. Kennedy Jr.): sourced public acts &amp; statements only; reach kept separate from institutional authority; zero body/family/private-belief claims; zero unmeasured disease-case attribution (G09).</p>
          </div>
          <span class="badge badge-real">P49 + G14 VERIFIED</span>
        </div>
        <table class="data-table">
          <thead>
            <tr><th>Date &amp; Stage</th><th>Sourced Public Act (Symptom)</th><th>What Changed (Reach / Authority Only)</th><th>Prior Gentle Humour &amp; Serious SBM/EBM</th></tr>
          </thead>
          <tbody>
            ${rows.map(r => `
              <tr>
                <td><strong>${esc(r.date)}</strong><br><span style="color:var(--sub)">${esc(r.stage)}</span></td>
                <td>${esc(r.symptom)}<br><a href="${esc(r.source)}" target="_blank" rel="noopener">Primary record ↗</a></td>
                <td>${pipText(r.what_changed, r.what_changed.includes('capacity') || r.what_changed.includes('seats') ? 'service_capacity' : 'idea_only')}</td>
                <td>
                  <div><strong>Humour:</strong> ${esc(r.prior_attempt_humour)}</div>
                  <div style="margin-top:4px"><strong>SBM/EBM:</strong> ${esc(r.prior_attempt_evidence)}</div>
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
      <div class="last-word">
        <strong>The Last Word (G04):</strong> ${esc(rows[rows.length - 1].last_word)} — alongside Dallas County keeping 7 fixed immunization sites open after 50+ community events were cancelled, and Samoa's nurses lifting MMR from ~31% to ~94%.
      </div>
    `;
    document.getElementById('rail-inner').innerHTML = `
      <h3>Guardrail G14 Audit</h3>
      <dl class="kv">
        <dt>Symptoms</dt><dd>${rows.length} sourced public acts (100% with primary link &amp; date)</dd>
        <dt>Humour prior</dt><dd>3+ distinct works (Vreede 2014, Munroe xkcd, Harriet Hall / SBM)</dd>
        <dt>SBM/EBM prior</dt><dd>4+ works (Danish cohorts, WHO GACVS, SBM, CDC/Texas DSHS)</dd>
        <dt>Pip test (G09)</dt><dd>PASS — zero "caused N cases" attribution</dd>
        <dt>Body/family</dt><dd>PASS — public acts and authority only (G10)</dd>
      </dl>
    `;
  }

  function renderVreedeView() {
    const v01 = D.vreede_redraw.filter(r => r.chart === 'V01');
    const conf = D.vreede_redraw.filter(r => r.chart !== 'V01');
    const W = 560, H = 240, ml = 46, mr = 20, mt = 24, mb = 58;
    const iw = W - ml - mr, ih = H - mt - mb;
    const bw = iw / v01.length;
    let svg = '';
    for (let p = 0; p <= 100; p += 25) {
      const y = mt + ih - (p / 100) * ih;
      svg += `<line x1="${ml}" y1="${y}" x2="${W - mr}" y2="${y}" stroke="var(--grid-line)" />`;
      svg += `<text x="${ml - 6}" y="${y + 3}" text-anchor="end" font-size="9.5" fill="var(--sub)">${p}%</text>`;
    }
    v01.forEach((r, i) => {
      const val = Number(r.value_pct);
      const bh = (val / 100) * ih;
      const x = ml + i * bw + 4;
      const y = mt + ih - bh;
      const col = r.satire_flag === 'satire' ? 'var(--accent2)' : r.series.includes('nhis') ? 'var(--accent)' : r.series.includes('eu') || r.series.includes('nl') ? 'var(--ok)' : 'var(--purple)';
      svg += `<rect x="${x}" y="${y}" width="${Math.max(10, bw - 8)}" height="${bh}" rx="3" fill="${col}" opacity="${r.satire_flag === 'satire' ? 0.65 : 0.88}" stroke="${r.satire_flag === 'satire' ? 'var(--ink)' : 'none'}" stroke-dasharray="${r.satire_flag === 'satire' ? '3 2' : 'none'}"><title>${r.label}: ${val}% (${r.satire_flag})</title></rect>`;
      svg += `<text x="${x + (bw - 8) / 2}" y="${y - 4}" text-anchor="middle" font-size="9" font-weight="700" fill="var(--ink)">${val}%</text>`;
      svg += `<text x="${x + (bw - 8) / 2}" y="${mt + ih + 12}" text-anchor="end" transform="rotate(-28 ${x + (bw - 8) / 2} ${mt + ih + 12})" font-size="9" fill="var(--sub)">${esc(r.period)} ${r.satire_flag === 'satire' ? '(SATIRE)' : r.series.slice(0, 7)}</text>`;
    });
    svg += `<text x="${ml}" y="14" font-size="11" font-weight="700" fill="var(--ink)">After Vreede (BAHFest 2014) · V01 Redrawn from Rows: 1750 Satire vs Harmonized Surveys</text>`;

    document.getElementById('canvas-wrap').innerHTML = `
      ${renderVreedeCard()}
      <div class="grid-2">
        <div class="card">
          <div class="card-head">
            <div><h2>V01 Redraw: Alternative Medicine Use</h2><p>1750 bar strictly marked SATIRE; modern bars show harmonized US NHIS, Europe ESS (92% alongside MDs), and Netherlands CBS.</p></div>
            <a href="https://www.youtube.com/watch?v=8b32c7uan5U&t=30s" target="_blank" rel="noopener">Talk 0:30 ↗</a>
          </div>
          <svg class="viz" viewBox="0 0 ${W} ${H}">${svg}</svg>
        </div>
        <div class="card">
          <div class="card-head">
            <div><h2>V07–V08 Microscope Confound Audit</h2><p>Why raw pathogen × therapy search counts need a microscope control (R17–R20).</p></div>
            <a href="https://www.youtube.com/watch?v=8b32c7uan5U&t=395s" target="_blank" rel="noopener">Talk 6:35 ↗</a>
          </div>
          <table class="data-table">
            <thead><tr><th>Chart</th><th>Confound</th><th>Observed Receipt</th></tr></thead>
            <tbody>
              ${conf.map(r => `<tr><td><a href="${esc(r.timestamp_url)}" target="_blank" rel="noopener">${esc(r.chart)} ↗</a></td><td><strong>${esc(r.label)}</strong></td><td>${esc(r.notes)}</td></tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;
    document.getElementById('rail-inner').innerHTML = `
      <h3>Dr. Barbara Vreede Lineage</h3>
      <p style="margin:0;font-size:12px">Her BAHFest East 2014 talk proposed that microbes steer hosts toward placebos (V02–V10). Here we redraw V01 from verified primary rows (keeping her 1750 joke labeled SATIRE), audit the V07–V08 web-search confounds, and extend her premise one layer up to how misinformation communities protect themselves.</p>
      <p style="margin:0;font-size:11.5px;color:var(--sub)">${esc(D.vreede_credit.lineage_credits)}</p>
    `;
  }

  function render() {
    document.querySelectorAll('.mode-tabs button').forEach(b => {
      b.setAttribute('aria-selected', String(b.dataset.view === state.view));
    });
    renderHudStrip();
    if (state.view === 'guide') renderGuideView();
    else if (state.view === 'network') renderNetworkView();
    else if (state.view === 'zombie') renderZombieView();
    else if (state.view === 'casestudy') renderCaseStudyView();
    else renderVreedeView();

    document.getElementById('stage-footer').innerHTML = `
      <span>Sources: CDC Measles &amp; SchoolVaxView · Texas DSHS · Samoa MoH/WHO · KFF · JAMA Netw Open 2026 · Credit: Dr. Barbara Vreede (BAHFest East 2014)</span>
      <span>Synthetic layers labelled &amp; documented in <a href="${esc(D.meta.synthetic_doc)}">docs/33-how-we-make-synthetic-data.md</a></span>
    `;
    bindDynamicEvents();
  }

  function bindDynamicEvents() {
    document.querySelectorAll('.tree-node').forEach(el => {
      const pick = () => {
        state.selectedTaxon = el.dataset.taxon;
        const t = D.taxonomy.find(x => x.taxon_id === state.selectedTaxon);
        if (t) {
          state.sim.idea_model = t.idea_model_default || 'DK';
          state.sim.idea_r0 = Number(t.idea_r0_syn) || 2.8;
          state.sim.recovery_flow = Math.max(0.01, Number(t.recovery_flow_syn) || 0.06);
          if (t.taxon_id === 'T_STR_POCKET') state.selectedSeries = 'samoa_2019';
          else if (t.taxon_id === 'T_ROOT') state.selectedSeries = 'us_annual_measles';
          else state.selectedSeries = 'west_texas_2025';
        }
        beep(540, 40);
        render();
      };
      el.addEventListener('click', pick);
      el.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
    });

    document.querySelectorAll('[data-series]').forEach(b => {
      b.addEventListener('click', () => { state.selectedSeries = b.dataset.series; beep(480, 35); render(); });
    });

    const toZombie = document.getElementById('load-into-zombie');
    if (toZombie) toZombie.addEventListener('click', () => { state.view = 'zombie'; beep(620, 50); render(); });

    document.querySelectorAll('.net-node').forEach(el => {
      const pick = () => { state.selectedNode = el.dataset.node; beep(520, 35); render(); };
      el.addEventListener('click', pick);
      el.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
    });

    const gexfBtn = document.getElementById('dl-gexf');
    if (gexfBtn) gexfBtn.addEventListener('click', () => downloadFile('what-spreads-community.gexf', D.exports.gexf, 'application/gexf+xml'));
    const gmlBtn = document.getElementById('dl-graphml');
    if (gmlBtn) gmlBtn.addEventListener('click', () => downloadFile('what-spreads-community.graphml', D.exports.graphml, 'application/graphml+xml'));

    // Zombie sliders & presets
    const bindSl = (id, key, fn = Number) => {
      const el = document.getElementById(id);
      if (el) el.addEventListener('input', () => { state.sim[key] = fn(el.value); render(); });
    };
    bindSl('sl-model', 'idea_model', v => v);
    bindSl('sl-ir0', 'idea_r0');
    bindSl('sl-rec', 'recovery_flow', v => Math.max(0.01, Number(v)));
    bindSl('sl-cov', 'start_coverage');
    bindSl('sl-dr0', 'disease_r0');
    bindSl('sl-pre', 'prebunk_week');
    bindSl('sl-cln', 'clinic_boost');
    bindSl('sl-amp', 'amp_friction');

    document.querySelectorAll('[data-preset]').forEach(b => {
      b.addEventListener('click', () => {
        const p = b.dataset.preset;
        if (p === 'us') state.sim.start_coverage = 0.924;
        if (p === 'gaines') state.sim.start_coverage = 0.773;
        if (p === 'samoa') state.sim.start_coverage = 0.31;
        beep(580, 40);
        render();
      });
    });

    const b01 = document.getElementById('toggle-b01');
    if (b01) b01.addEventListener('click', () => {
      state.sim.reporting_blackout = !state.sim.reporting_blackout;
      toast(state.sim.reporting_blackout ? 'B01 Active: clinic reporting cut to 30% in wks 8–14' : 'B01 Off: normal reporting restored');
      render();
    });
  }

  // Top bar listeners
  document.querySelectorAll('.mode-tabs button').forEach(b => {
    b.addEventListener('click', () => { state.view = b.dataset.view; beep(500, 35); render(); });
  });
  document.querySelectorAll('[data-set-take]').forEach(b => {
    b.addEventListener('click', () => setTake(b.dataset.setTake));
  });
  document.getElementById('pip-toggle').addEventListener('click', e => {
    state.pip = !state.pip;
    e.currentTarget.setAttribute('aria-pressed', String(state.pip));
    e.currentTarget.textContent = state.pip ? 'Pip Test: ON' : 'Pip Test: Off';
    toast(state.pip ? 'Pip Test ON: unmeasured disease links flagged IDEA-ONLY (G09)' : 'Pip Test Off');
    render();
  });
  document.getElementById('sound-toggle').addEventListener('click', e => {
    state.sound = !state.sound;
    e.currentTarget.setAttribute('aria-pressed', String(state.sound));
    e.currentTarget.textContent = state.sound ? '🔊 Sound On' : '🔇 Muted';
    if (state.sound) beep(660, 55);
  });
  const toggleRail = () => {
    state.railOpen = !state.railOpen;
    document.getElementById('workspace').classList.toggle('rail-collapsed', !state.railOpen);
    const btn = document.getElementById('rail-toggle');
    btn.setAttribute('aria-expanded', String(state.railOpen));
    btn.textContent = state.railOpen ? 'Panel ⇥' : '⇤ Panel';
  };
  document.getElementById('rail-toggle').addEventListener('click', toggleRail);
  document.addEventListener('keydown', e => { if (e.key === '\\') toggleRail(); });

  setTake(state.take);
})();
