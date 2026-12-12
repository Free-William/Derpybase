// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Origami: flat-fold crease patterns whose vertices, creases and checks are rows.
// Dragging an interior vertex or flipping a crease rewrites its row through gate.js (Kawasaki, Maekawa,
// Big-Little-Big crimp order, crossings and bounds) before admitting it. The right stage renders the live 3D
// rigid-folded paper from the same rows, with red tear seams if the gate is turned off and a rule breaks.
// Sound and motion use Studio's feel layer unchanged (off until turned on; FEEL.calm stops autoplay).
'use strict';
(function(){
const $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
const G = window.Origami, COLS = window.ORIGAMI_COLS, NS = 'http://www.w3.org/2000/svg';
const R = JSON.parse(JSON.stringify(window.ORIGAMI_ROWS));
const firstPat = R.patterns[R.patterns.length - 1];
const S = {
  id: firstPat.pattern, fold: +firstPat.fold_default || 0.65, dir: 1, playing: false, gate: true,
  yaw: -32, pitch: +firstPat.tilt_deg || 40,
  batches: [], n: 0, hover: null, drag: null, orbit: null, preview: null, held: null,
  model: null, folded: null, locusSegs: []
};
const O = window.ORIGAMI = {R, S, stats: {frames: 0, cycles: 0, sounds: 0}};
const say = t => { O.lastSaid = t; if (window.FEEL && FEEL.announce) FEEL.announce(t); };
const PAT = () => R.patterns.find(p => p.pattern === S.id);
const el = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag); Object.entries(attrs || {}).forEach(([k, v]) => e.setAttribute(k, v)); if (parent) parent.appendChild(e); return e; };
const hEl = (tag, attrs, text) => { const e = document.createElement(tag); Object.entries(attrs || {}).forEach(([k, v]) => e.setAttribute(k, v)); if (text != null) e.textContent = text; return e; };
const now = () => new Date().toTimeString().slice(0, 8);
const r2 = v => String(Math.round(v * 100) / 100);

// ------------------------------------------------------------------ rows: propose, check, admit or hold
const sameCrease = (a, b) => a.pattern === b.pattern && G.edgeKey(a.a, a.b) === G.edgeKey(b.a, b.b);
const sameRow = (t, a, b) => {
  if (t === 'vertices') return a.pattern === b.pattern && a.vertex === b.vertex;
  if (t === 'creases') return sameCrease(a, b);
  return a.pattern === b.pattern;
};
function apply(T, ops){
  const out = Object.assign({}, T);
  new Set(ops.map(o => o.table)).forEach(t => { out[t] = T[t].slice(); });
  ops.forEach(o => {
    const rows = out[o.table];
    if (o.op === 'add') rows.push(Object.assign({}, o.row));
    else if (o.op === 'remove'){ const i = rows.findIndex(r => sameRow(o.table, r, o.row)); if (i >= 0) rows.splice(i, 1); }
    else { const i = rows.findIndex(r => sameRow(o.table, r, o.old)); if (i >= 0) rows[i] = Object.assign({}, o.row); }
  });
  return out;
}
const holdsOf = T => G.problems(T).filter(p => p.severity === 'hold');
const csvLine = (t, r) => t + ',' + COLS[t].map(c => /[",\n]/.test(String(r[c])) ? '"' + String(r[c]).replace(/"/g, '""') + '"' : r[c]).join(',');
const opLines = ops => ops.flatMap(o => o.op === 'add' ? ['+ ' + csvLine(o.table, o.row)] : o.op === 'remove' ? ['− ' + csvLine(o.table, o.row)] : ['− ' + csvLine(o.table, o.old), '+ ' + csvLine(o.table, o.row)]);
const previewFoldT = () => (S.fold > 0.05 ? S.fold : 0.5);
function rigidClosure(T, id, tOverride){
  const t = tOverride != null ? tOverride : previewFoldT();
  const f = G.fold(T, id, t);
  return {fold: f, t, pct: Math.round(t * 100), tears: f.tears.length, maxSeamErr: f.maxSeamErr, closed: f.tears.length === 0};
}
function tearSummary(rc){
  return `${rc.tears} seam tear${rc.tears === 1 ? '' : 's'} (max gap ${rc.maxSeamErr.toFixed(2)} units) at ${rc.pct}%`;
}
function check(ops){
  const before = new Set(holdsOf(R).map(p => p.text)), next = apply(R, ops);
  return {next, fresh: holdsOf(next).filter(p => !before.has(p.text))};
}
function propose(ops, label, opts){
  if (!ops.length) return null;
  const {next, fresh} = check(ops), held = fresh.length && S.gate;
  const b = {
    id: ++S.n, at: now(), label, ops, status: held ? 'held' : 'admitted',
    problems: fresh.map(p => p.text), localOk: fresh.length === 0,
    rigidTears: 0, rigidSeamErr: 0, rigidFoldPct: Math.round(previewFoldT() * 100),
    undo: !!(opts && opts.undo)
  };
  S.batches.push(b);
  if (held){
    S.held = {fresh, next};
    FEEL.play('refuse'); showHold(b);
    say(`Held: ${fresh[0].text}. The pattern is unchanged.`);
  } else {
    Object.keys(next).forEach(t => { R[t] = next[t]; });
    S.held = null; hideHold(); recompute();
    const rc = rigidClosure(R, S.id);
    b.rigidTears = rc.tears; b.rigidSeamErr = rc.maxSeamErr; b.rigidFoldPct = rc.pct;
    if (!(opts && opts.quiet)) FEEL.play(fresh.length || rc.tears ? 'bonk' : 'snap');
    if (fresh.length){
      say(`Gate off, so it went in: ${fresh[0].text}. Rigid 3D preview: ${rc.tears ? tearSummary(rc) : 'closed'}.`);
    } else if (rc.tears){
      say(`${label}. Local flat-fold checks pass, but rigid 3D preview tears: ${tearSummary(rc)}.`);
    } else {
      say(`${label}. Local flat-fold checks pass; rigid 3D preview closed.`);
    }
  }
  S.preview = null; renderAll(); return b;
}
O.propose = propose;

function recompute(){
  S.model = G.model(R, S.id);
  S.folded = G.fold(R, S.id, S.fold);
  O.model = S.model; O.folded = S.folded;
}

// Parse a break scenario from rows/breaks.csv into row ops
function parseBreak(row){
  const ops = [];
  row.steps.split(';').map(s => s.trim()).filter(Boolean).forEach(step => {
    const parts = step.split(':'), op = parts[0], table = parts[1], target = parts[2], assigns = parts[3] || '';
    if (table === 'vertices'){
      const cur = R.vertices.find(r => r.pattern === row.pattern && r.vertex === target);
      if (!cur) return;
      if (op === 'remove'){ ops.push({op: 'remove', table: 'vertices', row: cur}); return; }
      const next = Object.assign({}, cur);
      assigns.split(',').filter(Boolean).forEach(kv => { const [k, v] = kv.split('='); next[k] = v; });
      ops.push({op: 'replace', table: 'vertices', old: cur, row: next});
    } else if (table === 'creases'){
      const [a, b] = target.split('|');
      const cur = R.creases.find(r => r.pattern === row.pattern && G.edgeKey(r.a, r.b) === G.edgeKey(a, b));
      if (!cur) return;
      if (op === 'remove'){ ops.push({op: 'remove', table: 'creases', row: cur}); return; }
      const next = Object.assign({}, cur);
      assigns.split(',').filter(Boolean).forEach(kv => { const [k, v] = kv.split('='); next[k] = v; });
      ops.push({op: 'replace', table: 'creases', old: cur, row: next});
    }
  });
  return ops;
}

// ------------------------------------------------------------------ 2D Crease Pattern SVG
const svgCP = $('.og-cp'), svg3D = $('.og-3d');
const PAD = 34, SZ = 360, SCALE = (SZ - PAD * 2) / 100;
const cx2 = x => PAD + x * SCALE, cy2 = y => PAD + y * SCALE;
const toSheet = (px, py) => [(px - PAD) / SCALE, (py - PAD) / SCALE];

function drawCP(){
  svgCP.setAttribute('viewBox', `0 0 ${SZ} ${SZ}`);
  svgCP.textContent = '';
  const M = S.model;
  const badVerts = new Set(holdsOf(R).filter(p => p.pattern === S.id && p.vertex).map(p => p.vertex));
  // Sheet square
  el('rect', {class: 'sheet', x: PAD, y: PAD, width: 100 * SCALE, height: 100 * SCALE, rx: 2}, svgCP);

  // Shaded alternating Kawasaki wedges on hovered/dragged interior vertex (or single interior vertex)
  const focusV = (S.drag && S.drag.vertex) || S.hover || (Object.keys(M.interior).length === 1 ? Object.keys(M.interior)[0] : null);
  const viewM = (S.preview && S.preview.next) ? G.model(S.preview.next, S.id) : M;
  if (focusV && viewM.interior[focusV]){
    const v = viewM.V[focusV], st = viewM.interior[focusV], rad = 26;
    st.creases.forEach((c, i) => {
      const a0 = c.ang, a1 = i + 1 < st.creases.length ? st.creases[i + 1].ang : st.creases[0].ang + 2 * Math.PI;
      const d = a1 - a0;
      const x0 = cx2(v.x) + rad * Math.cos(a0), y0 = cy2(v.y) + rad * Math.sin(a0);
      const x1 = cx2(v.x) + rad * Math.cos(a1), y1 = cy2(v.y) + rad * Math.sin(a1);
      const large = d > Math.PI ? 1 : 0;
      el('path', {
        class: i % 2 === 0 ? 'wedge-odd' : 'wedge-even',
        d: `M${cx2(v.x)},${cy2(v.y)} L${x0.toFixed(1)},${y0.toFixed(1)} A${rad},${rad} 0 ${large} 1 ${x1.toFixed(1)},${y1.toFixed(1)} Z`
      }, svgCP);
    });
  }

  // Green Kawasaki locus curve while dragging an interior vertex
  if (S.drag && S.locusSegs.length){
    const d = S.locusSegs.map(([p, q]) => `M${cx2(p[0]).toFixed(1)},${cy2(p[1]).toFixed(1)}L${cx2(q[0]).toFixed(1)},${cy2(q[1]).toFixed(1)}`).join('');
    el('path', {class: 'locus', d}, svgCP);
  }

  // Committed creases (click interior creases to flip M <-> V)
  M.C.forEach(c => {
    const a = M.V[c.a], b = M.V[c.b];
    el('line', {class: 'crease ' + c.fold, x1: cx2(a.x), y1: cy2(a.y), x2: cx2(b.x), y2: cy2(b.y), 'data-crease': c.key}, svgCP);
    if (c.fold !== 'B'){
      const hit = el('line', {class: 'crease hit', x1: cx2(a.x), y1: cy2(a.y), x2: cx2(b.x), y2: cy2(b.y), 'data-flip': c.key}, svgCP);
      hit.appendChild(Object.assign(document.createElementNS(NS, 'title'), {textContent: `${c.a}-${c.b} (${c.fold === 'M' ? 'Mountain' : 'Valley'}) — click to flip`}));
    }
  });

  // Preview / held ghost overlay
  const ghostSrc = S.preview ? S.preview : (S.held ? {next: S.held.next, fresh: S.held.fresh, bad: true} : null);
  if (ghostSrc && ghostSrc.next){
    const GM = G.model(ghostSrc.next, S.id);
    const bad = ghostSrc.fresh && ghostSrc.fresh.length > 0;
    if (bad){
      GM.C.forEach(c => {
        if (c.fold === 'B') return;
        const a = GM.V[c.a], b = GM.V[c.b];
        el('line', {class: 'ghost', x1: cx2(a.x), y1: cy2(a.y), x2: cx2(b.x), y2: cy2(b.y)}, svgCP);
      });
      ghostSrc.fresh.forEach(p => {
        if (p.vertex && GM.V[p.vertex]){
          const gv = GM.V[p.vertex];
          el('circle', {class: 'ghost-dot', cx: cx2(gv.x), cy: cy2(gv.y), r: 6.5}, svgCP);
        }
      });
    } else if (S.drag && S.preview && S.preview.snapped){
      const gv = GM.V[S.drag.vertex];
      if (gv){
        GM.C.forEach(c => {
          if (c.fold === 'B' || (c.a !== S.drag.vertex && c.b !== S.drag.vertex)) return;
          const a = GM.V[c.a], b = GM.V[c.b];
          el('line', {stroke: '#15803d', 'stroke-width': 2.2, 'stroke-dasharray': '4 3', x1: cx2(a.x), y1: cy2(a.y), x2: cx2(b.x), y2: cy2(b.y)}, svgCP);
        });
        el('circle', {class: 'snap-ring', cx: cx2(gv.x), cy: cy2(gv.y), r: 10}, svgCP);
      }
    }
  }

  // Vertices
  Object.values(M.V).forEach(v => {
    const isInt = v.kind === 'interior';
    const showV = (S.drag && S.drag.vertex === v.id && S.preview && !S.preview.fresh.length) ? G.model(S.preview.next, S.id).V[v.id] : v;
    const cls = 'vtx ' + v.kind + (S.drag && S.drag.vertex === v.id ? ' drag' : '') + (badVerts.has(v.id) ? ' bad' : '');
    const dot = el('circle', {class: cls, cx: cx2(showV.x), cy: cy2(showV.y), r: isInt ? 6.5 : 3.4, 'data-vertex': v.id}, svgCP);
    dot.appendChild(Object.assign(document.createElementNS(NS, 'title'), {textContent: `${v.id} (${v.kind}) at (${r2(v.x)}, ${r2(v.y)})`}));
    if (isInt || v.kind === 'edge'){
      const ox = v.x < 10 ? -18 : v.x > 90 ? 8 : 8;
      const oy = v.y < 10 ? -8 : v.y > 90 ? 15 : -8;
      const t = el('text', {class: 'lbl', x: cx2(showV.x) + ox, y: cy2(showV.y) + oy}, svgCP);
      t.textContent = v.id;
    }
  });
}

// ------------------------------------------------------------------ 3D Isometric Folded Paper SVG
function project3(p, center, yawDeg, pitchDeg){
  const x0 = p[0] - center[0], y0 = p[1] - center[1], z0 = p[2] - center[2];
  const yr = yawDeg * Math.PI / 180, pr = pitchDeg * Math.PI / 180;
  // Rotate around Z (yaw), then around X (pitch)
  const x1 = x0 * Math.cos(yr) - y0 * Math.sin(yr);
  const y1 = x0 * Math.sin(yr) + y0 * Math.cos(yr);
  const z1 = z0;
  const y2 = y1 * Math.cos(pr) - z1 * Math.sin(pr);
  const z2 = y1 * Math.sin(pr) + z1 * Math.cos(pr);
  const sc = 2.35;
  return [SZ / 2 + x1 * sc, SZ / 2 - z2 * sc, y2];
}

function shade(hexA, hexB, k){
  const p = h => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
  const a = p(hexA), b = p(hexB), t = Math.max(0, Math.min(1, k));
  return 'rgb(' + a.map((v, i) => Math.round(v + (b[i] - v) * t)).join(',') + ')';
}

function draw3D(){
  svg3D.setAttribute('viewBox', `0 0 ${SZ} ${SZ}`);
  svg3D.textContent = '';
  const F = S.folded;
  if (!F || !F.faces.length) return;
  const c = F.center, yaw = S.yaw, pitch = S.pitch;
  const light = [0.42, -0.48, 0.77];

  // Soft lower-right ground shadow (Kite house style)
  const zMin = Math.min(...F.faces.flatMap(f => f.pts3.map(p => p[2])));
  const shGroup = el('g', {class: 'shadow'}, svg3D);
  F.faces.forEach(f => {
    const pts = f.pts3.map(p => {
      const q = project3([p[0] + 6, p[1] - 6, zMin - 10], c, yaw, pitch);
      return q[0].toFixed(1) + ',' + q[1].toFixed(1);
    }).join(' ');
    el('polygon', {points: pts}, shGroup);
  });

  // Painter's algorithm sort by camera depth (projected y2; smaller y2 is further back)
  const items = F.faces.map(f => {
    const proj = f.pts3.map(p => project3(p, c, yaw, pitch));
    const avgDepth = proj.reduce((s, p) => s + p[2], 0) / proj.length;
    // Signed 2D screen area tells whether the front (+normal) or back (-normal) faces the viewer
    let a2 = 0;
    for (let i = 0; i < proj.length; i++){
      const p = proj[i], q = proj[(i + 1) % proj.length];
      a2 += p[0] * q[1] - q[0] * p[1];
    }
    const frontFacing = a2 < 0; // SVG y is down so CCW front faces have negative 2D area
    const n = f.normal;
    const dot = Math.abs(n[0] * light[0] + n[1] * light[1] + n[2] * light[2]);
    // Monument Valley / Kite paper palette: warm ivory front, cool sky-slate back
    const fill = frontFacing ? shade('#e6dcc8', '#fffdf8', 0.25 + 0.75 * dot) : shade('#a9c3dc', '#e5f0fa', 0.22 + 0.78 * dot);
    return {f, proj, depth: avgDepth - f.depth * 0.02, fill};
  }).sort((a, b) => a.depth - b.depth);

  items.forEach(it => {
    const pts = it.proj.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' ');
    el('polygon', {class: 'face', points: pts, fill: it.fill, 'data-face': it.f.id}, svg3D);
  });

  // Red tear seams if Gate is off and Kawasaki / Maekawa broke
  F.tears.forEach(tr => {
    const a1 = project3(tr.segA[0], c, yaw, pitch), a2 = project3(tr.segA[1], c, yaw, pitch);
    const b1 = project3(tr.segB[0], c, yaw, pitch), b2 = project3(tr.segB[1], c, yaw, pitch);
    el('polygon', {
      class: 'tear-fill',
      points: `${a1[0].toFixed(1)},${a1[1].toFixed(1)} ${a2[0].toFixed(1)},${a2[1].toFixed(1)} ${b2[0].toFixed(1)},${b2[1].toFixed(1)} ${b1[0].toFixed(1)},${b1[1].toFixed(1)}`
    }, svg3D);
    el('line', {class: 'tear', x1: a1[0], y1: a1[1], x2: a2[0], y2: a2[1]}, svg3D);
    el('line', {class: 'tear', x1: b1[0], y1: b1[1], x2: b2[0], y2: b2[1]}, svg3D);
  });

  const meter = $('[data-meter]');
  if (F.tears.length){
    meter.textContent = `Rigid preview: ${F.tears.length} seam tear${F.tears.length === 1 ? '' : 's'} (${F.maxSeamErr.toFixed(2)} units)`;
    meter.className = 'og-meter bad';
  } else {
    meter.textContent = `Rigid preview closed · Len ${F.maxLenErr.toExponential(0)} · Seam ${F.maxSeamErr.toExponential(0)}`;
    meter.className = 'og-meter';
  }
}

function draw(){ O.stats.frames++; drawCP(); draw3D(); }

// ------------------------------------------------------------------ render panels (DOM-safe, zero innerHTML)
function renderChips(){
  const box = $('.og-chips'); box.textContent = '';
  R.patterns.forEach(p => {
    const b = hEl('button', {type: 'button', role: 'radio', class: 'og-chip', 'data-pat': p.pattern, 'aria-checked': String(p.pattern === S.id)}, p.name);
    box.appendChild(b);
  });
  $('[data-name]').textContent = PAT().name;
  $('[data-about]').textContent = PAT().about;
}

function renderTables(){
  const tb = $('.og-verts tbody'); tb.textContent = '';
  const M = S.model;
  R.vertices.filter(v => v.pattern === S.id && v.kind === 'interior').forEach(v => {
    const st = M.interior[v.vertex];
    const tr = hEl('tr', {});
    const tdV = hEl('td', {}); tdV.appendChild(hEl('b', {}, v.vertex));
    const tdX = hEl('td', {}); tdX.appendChild(hEl('input', {type: 'number', step: '0.5', value: v.x, 'data-v': v.vertex, 'data-k': 'x', 'aria-label': `${v.vertex} x`}));
    const tdY = hEl('td', {}); tdY.appendChild(hEl('input', {type: 'number', step: '0.5', value: v.y, 'data-v': v.vertex, 'data-k': 'y', 'aria-label': `${v.vertex} y`}));
    const okStat = st && st.degree >= 4 && st.degree % 2 === 0 && st.kawasakiErr <= 0.5 && st.maekawaDiff === 2 && st.crimp;
    const summary = st ? `${st.odd.toFixed(1)}°/${st.even.toFixed(1)}° · ${st.m}M/${st.v}V` : '—';
    const tdS = hEl('td', {class: 'og-stat' + (okStat ? '' : ' bad')}, summary);
    tr.append(tdV, tdX, tdY, tdS);
    tb.appendChild(tr);
  });

  const cb = $('.og-creases'); cb.textContent = '';
  R.creases.filter(c => c.pattern === S.id && c.fold !== 'B').forEach(c => {
    const key = G.edgeKey(c.a, c.b);
    const btn = hEl('button', {type: 'button', class: 'og-ctog', 'data-flip': key, title: `Flip ${c.a}-${c.b} between Mountain and Valley`});
    btn.appendChild(document.createTextNode(`${c.a}-${c.b} `));
    btn.appendChild(hEl('span', {class: 'tag ' + c.fold}, c.fold));
    cb.appendChild(btn);
  });

  const bb = $('.og-breaks'); bb.textContent = '';
  R.breaks.filter(r => r.pattern === S.id).forEach((r, i) => {
    bb.appendChild(hEl('button', {type: 'button', 'data-brk': r.break_id, 'data-brki': String(i)}, r.label));
  });

  renderStatusBanner();
}

function renderStatusBanner(){
  const open = holdsOf(R).filter(p => p.pattern === S.id), ob = $('.og-open');
  const rc = S.folded ? {tears: S.folded.tears.length, maxSeamErr: S.folded.maxSeamErr, pct: Math.round(S.fold * 100)} : null;
  if (open.length){
    ob.hidden = false; ob.className = 'og-open'; ob.textContent = '';
    ob.appendChild(hEl('b', {}, `Local flat-fold checks broken (${open.length}, gate was off):`));
    const ul = hEl('ul', {});
    open.forEach(p => ul.appendChild(hEl('li', {}, `[${p.check}] ${p.text}`)));
    ob.appendChild(ul);
  } else if (rc && rc.tears){
    ob.hidden = false; ob.className = 'og-open warn'; ob.textContent = '';
    ob.appendChild(hEl('b', {}, 'Local flat-fold checks pass · Rigid 3D preview tears:'));
    ob.appendChild(hEl('div', {}, `${tearSummary(rc)}. Every interior vertex still satisfies local flat-fold rules, but the multi-vertex 3D sheet does not close rigidly.`));
  } else {
    ob.hidden = true; ob.className = 'og-open'; ob.textContent = '';
  }
}

function showHold(b){
  const c = $('.og-holdcard'); c.hidden = false; c.textContent = '';
  c.appendChild(hEl('h3', {}, `Held at the gate (#${b.id}): ${b.label}`));
  const ul = hEl('ul', {});
  b.problems.forEach(p => ul.appendChild(hEl('li', {}, p)));
  c.appendChild(ul);
  c.classList.remove('og-shake'); void c.offsetWidth; c.classList.add('og-shake');
}
function hideHold(){ $('.og-holdcard').hidden = true; }

function renderBatches(){
  const ol = $('.og-batches'); ol.textContent = '';
  S.batches.slice().reverse().forEach((b, idx) => {
    const li = hEl('li', {class: idx === 0 ? 'new' : ''});
    li.appendChild(document.createTextNode(`#${b.id} (${b.at}) `));
    li.appendChild(hEl('span', {class: 'st ' + (b.status === 'admitted' ? 'ok' : 'held')}, b.status));
    if (b.status === 'admitted' && b.rigidTears > 0){
      li.appendChild(hEl('span', {class: 'st warn'}, `rigid tear: ${b.rigidTears} (${b.rigidSeamErr.toFixed(2)}u)`));
    }
    li.appendChild(document.createTextNode(' ' + b.label));
    li.appendChild(hEl('code', {}, opLines(b.ops).join('\n')));
    ol.appendChild(li);
  });
}

function renderAll(){ renderChips(); renderTables(); renderBatches(); draw(); }

// ------------------------------------------------------------------ pointer interactions (drag vertex, flip crease, orbit 3D)
function svgPoint(svgEl, e){
  const rc = svgEl.getBoundingClientRect();
  return [(e.clientX - rc.left) / rc.width * SZ, (e.clientY - rc.top) / rc.height * SZ];
}

svgCP.addEventListener('pointerdown', e => {
  const vEl = e.target.closest('[data-vertex]');
  if (vEl){
    const vid = vEl.getAttribute('data-vertex');
    const row = R.vertices.find(r => r.pattern === S.id && r.vertex === vid);
    if (!row || row.kind !== 'interior') return;
    e.preventDefault();
    const was = S.playing; if (was) play(false);
    S.drag = {vertex: vid, row, was, t: 0};
    S.locusSegs = G.locus(R, S.id, vid);
    svgCP.setPointerCapture(e.pointerId);
    drawCP();
    return;
  }
  const fEl = e.target.closest('[data-flip]');
  if (fEl){ flipCrease(fEl.getAttribute('data-flip')); }
});

svgCP.addEventListener('pointermove', e => {
  if (!S.drag){
    const vEl = e.target.closest('[data-vertex]');
    const vid = vEl ? vEl.getAttribute('data-vertex') : null;
    const nextHover = vid && S.model.interior[vid] ? vid : null;
    if (nextHover !== S.hover){ S.hover = nextHover; drawCP(); }
    return;
  }
  const [px, py] = svgPoint(svgCP, e);
  let [sx, sy] = toSheet(px, py);
  sx = Math.max(4, Math.min(96, sx)); sy = Math.max(4, Math.min(96, sy));
  const snapped = !e.altKey ? G.snap(R, S.id, S.drag.vertex, sx, sy, 3.2) : null;
  if (snapped){ sx = snapped.x; sy = snapped.y; }
  const ops = [{op: 'replace', table: 'vertices', old: S.drag.row, row: Object.assign({}, S.drag.row, {x: r2(sx), y: r2(sy)})}];
  const res = check(ops);
  const rc = rigidClosure(res.next, S.id);
  S.preview = Object.assign({ops, snapped: !!snapped, rigid: rc}, res);
  const pv = $('.og-preview');
  const nextM = G.model(res.next, S.id), st = nextM.interior[S.drag.vertex];
  if (res.fresh.length){
    pv.textContent = `Would be held (local flat-fold): ${res.fresh[0].text}`;
    pv.className = 'og-preview bad';
  } else if (rc.tears){
    pv.textContent = `Local flat-fold passes${snapped ? ' (snapped to Kawasaki locus)' : ''}, but rigid 3D preview tears: ${tearSummary(rc)} — ${S.drag.vertex} at (${r2(sx)}, ${r2(sy)})`;
    pv.className = 'og-preview warn';
  } else {
    pv.textContent = `Flat-foldable & rigid preview closed${snapped ? ' (snapped to Kawasaki locus)' : ''}: ${S.drag.vertex} at (${r2(sx)}, ${r2(sy)}) — alternating sums ${st.odd.toFixed(1)}° / ${st.even.toFixed(1)}°`;
    pv.className = 'og-preview good';
  }
  const tNow = performance.now();
  if (tNow - S.drag.t > 70){ FEEL.play('tick'); S.drag.t = tNow; }
  drawCP();
});

window.addEventListener('pointerup', () => {
  if (S.orbit){ S.orbit = null; svg3D.classList.remove('drag'); }
  if (!S.drag) return;
  const d = S.drag, pv = S.preview;
  S.drag = null; S.locusSegs = [];
  if (pv && (pv.ops[0].row.x !== pv.ops[0].old.x || pv.ops[0].row.y !== pv.ops[0].old.y)){
    propose(pv.ops, `Move vertex ${d.vertex} to (${pv.ops[0].row.x}, ${pv.ops[0].row.y})`);
  }
  S.preview = null; $('.og-preview').textContent = ''; $('.og-preview').className = 'og-preview';
  renderAll();
  if (d.was) play(true);
});

svg3D.addEventListener('pointerdown', e => {
  e.preventDefault();
  S.orbit = {x: e.clientX, y: e.clientY, yaw: S.yaw, pitch: S.pitch};
  svg3D.classList.add('drag');
  svg3D.setPointerCapture(e.pointerId);
});
svg3D.addEventListener('pointermove', e => {
  if (!S.orbit) return;
  S.yaw = S.orbit.yaw + (e.clientX - S.orbit.x) * 0.65;
  S.pitch = Math.max(-85, Math.min(85, S.orbit.pitch + (e.clientY - S.orbit.y) * 0.55));
  draw3D();
});

function flipCrease(key){
  const cur = R.creases.find(r => r.pattern === S.id && G.edgeKey(r.a, r.b) === key);
  if (!cur || cur.fold === 'B') return;
  const nextFold = cur.fold === 'M' ? 'V' : 'M';
  propose([{op: 'replace', table: 'creases', old: cur, row: Object.assign({}, cur, {fold: nextFold})}],
    `Flip crease ${cur.a}-${cur.b} from ${cur.fold} to ${nextFold}`);
}

// ------------------------------------------------------------------ fold animation
let raf = 0, lastT = 0;
function setFold(val){
  S.fold = Math.max(0, Math.min(1, val));
  const pct = Math.round(S.fold * 100);
  $('[data-fold]').value = String(pct);
  $('[data-foldout]').textContent = pct + '%';
  S.folded = G.fold(R, S.id, S.fold); O.folded = S.folded;
  draw3D(); renderStatusBanner();
}
O.setFold = setFold;

function play(on){
  cancelAnimationFrame(raf); S.playing = !!on;
  const b = $('[data-act=play]');
  b.setAttribute('aria-pressed', String(S.playing));
  b.textContent = S.playing ? '■ Pause' : '▶ Fold';
  if (!S.playing) return;
  lastT = performance.now();
  const step = t => {
    const dt = Math.min(0.1, (t - lastT) / 1000); lastT = t;
    let nf = S.fold + dt * 0.42 * S.dir;
    if (nf >= 1){ nf = 1; S.dir = -1; O.stats.cycles++; if (FEEL.note('clk', {i: 2}, .4)) O.stats.sounds++; }
    else if (nf <= 0){ nf = 0; S.dir = 1; O.stats.cycles++; if (FEEL.note('clk', {i: 0}, .35)) O.stats.sounds++; }
    setFold(nf);
    raf = requestAnimationFrame(step);
  };
  raf = requestAnimationFrame(step);
}
O.play = play;

// ------------------------------------------------------------------ controls & keyboard
document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.pat){
    if (b.dataset.pat === S.id) return;
    S.id = b.dataset.pat; S.held = null; S.hover = null; hideHold();
    const p = PAT(); S.pitch = +p.tilt_deg || 40;
    recompute(); setFold(+p.fold_default || 0.65);
    FEEL.play('tab'); renderAll(); $(`[data-pat="${S.id}"]`).focus();
    say(`${p.name}: ${p.about}`);
    return;
  }
  if (b.dataset.flip){ flipCrease(b.dataset.flip); return; }
  if (b.dataset.brk){
    const row = R.breaks.find(r => r.pattern === S.id && r.break_id === b.dataset.brk);
    if (row) propose(parseBreak(row), row.label);
    return;
  }
  const a = b.dataset.act;
  if (a === 'play') play(!S.playing);
  if (a === 'undo') undo();
  if (a === 'download') download();
});

document.addEventListener('change', e => {
  const t = e.target;
  if (t.matches('[data-v]')){
    const row = R.vertices.find(r => r.pattern === S.id && r.vertex === t.dataset.v);
    if (!row || !isFinite(+t.value)) return;
    propose([{op: 'replace', table: 'vertices', old: row, row: Object.assign({}, row, {[t.dataset.k]: r2(+t.value)})}],
      `Set vertex ${row.vertex} ${t.dataset.k} to ${r2(+t.value)}`);
  }
  if (t.matches('[data-gate]')){
    S.gate = t.checked;
    FEEL.play('toggle', {on: S.gate});
    $('.og-gate b').textContent = S.gate ? 'Gate on' : 'Gate off';
    say(S.gate ? 'Gate on.' : 'Gate off: broken crease patterns will go in and show tears.');
    renderAll();
  }
});

$('[data-fold]').addEventListener('input', e => { if (S.playing) play(false); setFold(+e.target.value / 100); });

document.addEventListener('keydown', e => {
  const g = e.target.closest && e.target.closest('[role=radiogroup]');
  if (g && ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)){
    e.preventDefault();
    const bs = $$('[role=radio]', g), i = bs.indexOf(e.target);
    bs[(i + (e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : -1) + bs.length) % bs.length].click();
  }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !e.shiftKey){ e.preventDefault(); undo(); }
});

function undo(){
  const b = S.batches.slice().reverse().find(x => x.status === 'admitted' && !x.undone);
  if (!b){ FEEL.play('bonk'); say('Nothing to undo.'); return; }
  const inv = b.ops.slice().reverse().map(o => o.op === 'add' ? {op: 'remove', table: o.table, row: o.row} : o.op === 'remove' ? {op: 'add', table: o.table, row: o.row} : {op: 'replace', table: o.table, old: o.row, row: o.old});
  const g = S.gate; S.gate = false;
  const u = propose(inv, `Undo #${b.id} (the opposite rows)`, {undo: true, quiet: true});
  S.gate = g; b.undone = true; if (u) u.undone = true;
  FEEL.play('unsnap');
}

function download(){
  const lines = [];
  Object.keys(COLS).forEach(t => {
    lines.push('# ' + t, COLS[t].join(','));
    R[t].forEach(r => lines.push(csvLine(t, r).slice(t.length + 1)));
    lines.push('');
  });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([lines.join('\n')], {type: 'text/csv'}));
  a.download = 'origami-rows.csv'; document.body.append(a); a.click(); a.remove();
  FEEL.play('done'); say('Downloaded every table as CSV rows.'); O.lastDownload = lines.join('\n');
}

recompute(); setFold(S.fold); renderAll();
if (!FEEL.calm()) setTimeout(() => play(true), 450);
})();
