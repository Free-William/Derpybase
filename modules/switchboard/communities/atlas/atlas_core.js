// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Pure core logic for Village Dispatch & Futures Atlas (usable in browser & Node tests):
// - Pure-JS SHA-256 (works on file:// origins where crypto.subtle is unavailable)
// - Probability Tree grouping, seal check, Summed Squared Error (Brier SSE), unknown & unreachable handling
// - Hardware Profile Coverage Simulator (voice-grid.csv + interpreting.csv rules)
// - C15 Grounded Packet Builder (separating observed/chosen from coach-only proposed archetypes)
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.COMM_ATLAS_CORE = api;
})(typeof globalThis !== 'undefined' ? globalThis : window, function () {
  'use strict';

  // ---- Pure-JS UTF-8 SHA-256 (FIPS 180-4) so file:// Studio pages verify seals without crypto.subtle ----
  const K = new Uint32Array([
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
  ]);

  function utf8Bytes(str) {
    if (typeof TextEncoder !== 'undefined') return new TextEncoder().encode(String(str));
    const out = [];
    for (let i = 0; i < str.length; i++) {
      let c = str.charCodeAt(i);
      if (c < 0x80) out.push(c);
      else if (c < 0x800) out.push(0xc0 | (c >> 6), 0x80 | (c & 0x3f));
      else if ((c & 0xfc00) === 0xd800 && i + 1 < str.length && (str.charCodeAt(i + 1) & 0xfc00) === 0xdc00) {
        c = 0x10000 + ((c & 0x3ff) << 10) + (str.charCodeAt(++i) & 0x3ff);
        out.push(0xf0 | (c >> 18), 0x80 | ((c >> 12) & 0x3f), 0x80 | ((c >> 6) & 0x3f), 0x80 | (c & 0x3f));
      } else out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 0x3f), 0x80 | (c & 0x3f));
    }
    return new Uint8Array(out);
  }

  function sha256(str) {
    const msg = utf8Bytes(str);
    const bitLen = msg.length * 8;
    const padLen = ((msg.length + 9 + 63) & ~63);
    const buf = new Uint8Array(padLen);
    buf.set(msg);
    buf[msg.length] = 0x80;
    const dv = new DataView(buf.buffer);
    dv.setUint32(padLen - 8, Math.floor(bitLen / 0x100000000), false);
    dv.setUint32(padLen - 4, bitLen >>> 0, false);

    let h0 = 0x6a09e667, h1 = 0xbb67ae85, h2 = 0x3c6ef372, h3 = 0xa54ff53a;
    let h4 = 0x510e527f, h5 = 0x9b05688c, h6 = 0x1f83d9ab, h7 = 0x5be0cd19;
    const w = new Uint32Array(64);
    const rotr = (x, n) => (x >>> n) | (x << (32 - n));

    for (let off = 0; off < padLen; off += 64) {
      for (let i = 0; i < 16; i++) w[i] = dv.getUint32(off + i * 4, false);
      for (let i = 16; i < 64; i++) {
        const s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >>> 3);
        const s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >>> 10);
        w[i] = (w[i - 16] + s0 + w[i - 7] + s1) >>> 0;
      }
      let a = h0, b = h1, c = h2, d = h3, e = h4, f = h5, g = h6, h = h7;
      for (let i = 0; i < 64; i++) {
        const S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
        const ch = (e & f) ^ (~e & g);
        const t1 = (h + S1 + ch + K[i] + w[i]) >>> 0;
        const S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
        const maj = (a & b) ^ (a & c) ^ (b & c);
        const t2 = (S0 + maj) >>> 0;
        h = g; g = f; f = e; e = (d + t1) >>> 0;
        d = c; c = b; b = a; a = (t1 + t2) >>> 0;
      }
      h0 = (h0 + a) >>> 0; h1 = (h1 + b) >>> 0; h2 = (h2 + c) >>> 0; h3 = (h3 + d) >>> 0;
      h4 = (h4 + e) >>> 0; h5 = (h5 + f) >>> 0; h6 = (h6 + g) >>> 0; h7 = (h7 + h) >>> 0;
    }
    return [h0, h1, h2, h3, h4, h5, h6, h7].map(x => x.toString(16).padStart(8, '0')).join('');
  }

  // ---- CSV serializer for round-trip export & new-row sealing ----
  function toCsv(rows, headers) {
    if (!rows.length && !headers) return '';
    const cols = headers || Object.keys(rows[0]);
    const cell = v => {
      const s = v == null ? '' : String(v);
      return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
    };
    return [cols.join(',')].concat(rows.map(r => cols.map(c => cell(r[c])).join(','))).join('\n') + '\n';
  }

  // ---- Probability Tree scoring (WD-20261210-futures) ----
  // outcomes: map { group_id: winning_forecast_id | 'unknown' | null }
  // Missing/unknown outcomes are NEVER scored as misses. Child groups whose parent resolved false are marked unreachable.
  function scoreTree(forecasts, trials, outcomes) {
    const byId = Object.fromEntries(forecasts.map(f => [f.forecast_id, f]));
    const groupsMap = new Map();
    forecasts.forEach(f => {
      if (!groupsMap.has(f.group_id)) {
        groupsMap.set(f.group_id, {
          group_id: f.group_id,
          parent_id: f.parent_id || 'ROOT',
          depth: +f.depth || 1,
          horizon: f.horizon || '',
          rows: []
        });
      }
      groupsMap.get(f.group_id).rows.push(f);
    });

    // Determine realized outcomes from trials (only explicit outcome_code === 'happened') merged with simulated overrides
    const realized = {};
    (trials || []).forEach(t => {
      if (t.outcome_code === 'happened' && t.group_id && t.forecast_id) {
        realized[t.group_id] = { winner: t.forecast_id, source: 'recorded', trial_id: t.trial_id };
      }
    });
    Object.entries(outcomes || {}).forEach(([gid, fid]) => {
      if (fid && fid !== 'unknown') {
        realized[gid] = { winner: fid, source: 'simulated' };
      } else if (fid === 'unknown') {
        delete realized[gid];
      }
    });

    const groups = [];
    let scoredCount = 0, sseTotal = 0, baselineTotal = 0, unknownCount = 0, unreachableCount = 0;

    for (const g of groupsMap.values()) {
      const probSum = g.rows.reduce((s, r) => s + (+r.probability || 0), 0);
      // Unreachable check: if parent_id is a forecast whose group resolved to a DIFFERENT winner
      let unreachable = false;
      if (g.parent_id && g.parent_id !== 'ROOT' && byId[g.parent_id]) {
        const pRow = byId[g.parent_id];
        const pRes = realized[pRow.group_id];
        if (pRes && pRes.winner !== pRow.forecast_id) unreachable = true;
      }
      const res = unreachable ? null : (realized[g.group_id] || null);
      const n = g.rows.length;
      const uniformSse = n > 0 ? (1 - 1 / n) : 0; // sum((1/n - y_i)^2) for one-hot y
      let sse = null;
      if (unreachable) {
        unreachableCount++;
      } else if (res && g.rows.some(r => r.forecast_id === res.winner)) {
        sse = g.rows.reduce((acc, r) => {
          const p = +r.probability || 0;
          const y = r.forecast_id === res.winner ? 1 : 0;
          return acc + (p - y) * (p - y);
        }, 0);
        sseTotal += sse;
        baselineTotal += uniformSse;
        scoredCount++;
      } else {
        unknownCount++;
      }
      groups.push({
        ...g,
        prob_sum: Math.round(probSum * 10000) / 10000,
        prob_valid: Math.abs(probSum - 1.0) < 1e-4,
        unreachable,
        winner: res ? res.winner : null,
        winner_source: res ? res.source : 'unknown',
        sse: sse == null ? null : Math.round(sse * 10000) / 10000,
        uniform_sse: Math.round(uniformSse * 10000) / 10000
      });
    }

    return {
      groups,
      summary: {
        total_groups: groups.length,
        total_forecasts: forecasts.length,
        scored_groups: scoredCount,
        unknown_groups: unknownCount,
        unreachable_groups: unreachableCount,
        mean_sse: scoredCount ? Math.round((sseTotal / scoredCount) * 10000) / 10000 : null,
        mean_uniform_sse: scoredCount ? Math.round((baselineTotal / scoredCount) * 10000) / 10000 : null
      }
    };
  }

  // ---- Hardware Profile Coverage Simulator (purely from voice-grid.csv + interpreting.csv + voices.csv) ----
  function simulateProfile(canonical, profileId) {
    const homes = canonical.homes || [];
    const grid = canonical.voice_grid || [];
    const interp = canonical.interpreting || [];
    const roster = canonical.roster || [];
    const selves = canonical.self || [];
    const labelTpl = (interp.find(r => r.kind === 'label') || {}).text || '{voice} (Hearth) for {home_name}';
    const footerTpl = (interp.find(r => r.kind === 'footer') || {}).text || '_Interpreted by Hearth from {home_name}\'s rows._';
    const cloudRule = (interp.find(r => r.id === 'cloud') || {}).text || 'One cloud agent interprets from home packet.';

    const hearthCell = grid.find(g => g.home === 'hearth' && g.profile === profileId) || {};
    const hearthVoice = profileId === 'small-cpu' ? 'Hettie (candidate)' : 'Tansy';

    return homes.map(h => {
      const cell = grid.find(g => g.home === h.home && g.profile === profileId) || { state: 'open' };
      const members = roster.filter(r => r.community === h.home);
      const selfRows = selves.filter(s => s.community === h.home);
      const isNative = cell.state === 'native-seen';
      const isCand = cell.state === 'candidate';
      let mode = 'native';
      let speakerLabel = '';
      let footer = '';
      if (isNative) {
        mode = 'native-seen';
        speakerLabel = `${h.home_name} native (${cell.model || 'model unrecorded'})`;
      } else if (isCand) {
        mode = 'candidate';
        speakerLabel = `${h.home_name} candidate (${cell.model || 'unverified'})`;
      } else if (profileId === 'one-cloud') {
        mode = 'cloud-interpreted';
        speakerLabel = `One cloud agent for ${h.home_name}`;
        footer = cloudRule;
      } else if (h.home === 'hearth') {
        mode = 'open-self';
        speakerLabel = `${h.home_name} open (${hearthVoice} candidate)`;
        footer = '';
      } else {
        mode = 'hearth-interpreted';
        const voice = hearthCell.state === 'native-seen' ? 'Tansy' : hearthVoice;
        speakerLabel = labelTpl.replace('{voice}', voice).replace('{home_name}', h.home_name);
        footer = footerTpl.replace(/\{home_name\}/g, h.home_name);
      }
      return {
        home: h.home,
        home_name: h.home_name,
        profile: profileId,
        raw_state: cell.state || 'open',
        mode,
        host: cell.host || '',
        model: cell.model || '',
        seen_at: cell.seen_at || '',
        evidence: cell.evidence || '',
        note: cell.note || '',
        speaker_label: speakerLabel,
        footer,
        member_count: members.length,
        self_count: selfRows.length,
        has_gap: !isNative || members.length === 0 || selfRows.length === 0
      };
    });
  }

  // ---- C15 Grounded Packet Preview (matches interpret.py packet HOME; separates coach-only proposed rows) ----
  function buildGroundedPacket(data, homeId, profileId) {
    const canon = data.canonical || {};
    const atlas = data.atlas || {};
    const home = (canon.homes || []).find(h => h.home === homeId);
    if (!home) return null;
    const members = (canon.roster || []).filter(r => r.community === homeId);
    const companions = (canon.companions || []).filter(c => c.community === homeId);
    const selfRows = (canon.self || []).filter(s => s.community === homeId);
    const workflow = (canon.workflow || []).filter(w => w.community === homeId);
    const interpRules = (canon.interpreting || []).filter(r => r.kind === 'rule');
    const allArch = (atlas.archetypes || []).filter(a => a.home === homeId);
    const promptArch = allArch.filter(a => a.status === 'observed' || a.status === 'chosen');
    const coachOnlyArch = allArch.filter(a => a.status === 'proposed');
    const sim = simulateProfile(canon, profileId || 'big').find(x => x.home === homeId);

    const lines = [
      `# Grounded Packet · ${home.home_name} (${home.home}) · profile=${profileId || 'big'}`,
      `Charter question: ${home.question}`,
      `Keeps: ${home.keeps}`,
      `Speaker route: ${sim ? sim.speaker_label : 'open'}`,
      `Members in roster.csv: ${members.length ? members.map(m => `${m.name} (${m.behind})`).join('; ') : 'NONE (0 members — do not invent members or decisions)'}`,
      `Companions: ${companions.length ? companions.map(c => `${c.name} [${c.creature}]`).join('; ') : 'NONE'}`,
      `Self rows: ${selfRows.length ? selfRows.map(s => `${s.key}: ${s.title}`).join(' | ') : 'NONE (0 Self rows recorded)'}`,
      `Observed/chosen archetypes (C15 allowed in prompt): ${promptArch.length ? promptArch.map(a => `${a.system}/${a.kind}: ${a.value} [${a.source}]`).join('; ') : 'NONE yet'}`,
      `Excluded per C15 (proposed coach-only, NOT sent to speaker): ${coachOnlyArch.length ? coachOnlyArch.map(a => `${a.system} ${a.value} (by ${a.who})`).join('; ') : 'none'}`
    ];
    if (sim && (sim.mode === 'hearth-interpreted' || sim.mode === 'cloud-interpreted')) {
      lines.push('--- Interpreting guardrails (interpreting.csv) ---');
      interpRules.forEach(r => lines.push(`- [${r.id}] ${r.text.replace(/\{home_name\}/g, home.home_name)}`));
      lines.push(`Attribution footer: ${sim.footer}`);
    }
    return {
      home,
      sim,
      members,
      companions,
      selfRows,
      workflow,
      promptArch,
      coachOnlyArch,
      text: lines.join('\n'),
      cli_preview: `python modules/switchboard/communities/interpret.py packet ${home.home}`
    };
  }

  return { sha256, toCsv, scoreTree, simulateProfile, buildGroundedPacket };
});
