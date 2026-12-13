// Library tree: lineage rows drawn four ways (tree, radial tree, icicle, sunburst). The page hands in window.LIB, built
// by library.py from the library's rows; nothing here knows about mammals or Portal: ranks, links, views and
// datasets all come from rows. TREE.mount(el, opts) returns a small API the page and the Studio kit both use.
(function(){
'use strict';
const TAU = Math.PI * 2;
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const calm = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

// ------------------------------------------------------------------ hierarchy from the compact species rows
function hierarchy(L, decisions){
  const ranks = L.ranks.concat(['species']);
  const root = {id: L.rootId || 'class:Mammalia', name: L.rootName || 'Mammalia', rank: L.rootRank || 'class', level: 0, children: [], parent: null};
  const byId = {[root.id]: root};
  const yours = {};   // taxon name -> your row(s)
  L.links.forEach(l => {
    const y = L.yours.find(r => r.name === l.name) || {};
    const chosen = decisions[l.name];
    const t = chosen !== undefined ? chosen : (l.status === 'linked' ? l.taxon : l.taxon || '');
    if (t) (yours[t] = yours[t] || []).push(Object.assign({}, y, {link: l, held: chosen === undefined && l.status !== 'linked'}));
  });
  const gIdx = L.ranks.indexOf('genus');
  L.species.forEach(row => {
    let parent = root;
    const genus = !L.leafFull && gIdx >= 0 && L.dicts.genus ? L.dicts.genus[row[gIdx]] : '';
    for (let i = 0; i < ranks.length; i++){
      const rank = ranks[i];
      const name = rank === 'species' ? (L.leafFull ? row[L.ranks.length] : genus + ' ' + row[L.ranks.length]) : L.dicts[rank][row[i]];
      if (!name) continue;
      const id = rank + ':' + name;
      let n = byId[id];
      if (!n){
        n = byId[id] = {id, name, rank, level: i + 1, children: [], parent};
        if (rank === 'species'){ n.common = row[L.ranks.length + 1]; n.sort = row[L.ranks.length + 2]; }
        parent.children.push(n);
      }
      parent = n;
    }
  });
  (function sum(n){
    if (!n.children.length){
      const y = yours[n.name] || [];
      n.species = 1; n.mine = y.length ? 1 : 0; n.cap = y.reduce((a, r) => a + (+r.captures || 0), 0); n.yours = y;
      n.held = y.some(r => r.held); n.heldHere = n.held;
    } else {
      n.children.forEach(sum);
      n.species = n.children.reduce((a, c) => a + c.species, 0);
      n.mine = n.children.reduce((a, c) => a + c.mine, 0);
      n.cap = n.children.reduce((a, c) => a + c.cap, 0);
      n.held = n.children.some(c => c.held);
    }
  })(root);
  return {root, byId, ranks: [L.rootRank || 'class'].concat(ranks)};
}

// Prune to the nodes that hold your species (scope "yours"); copies so the full tree stays whole.
function prune(n){
  if (!n.mine) return null;
  const c = Object.assign({}, n);
  c.children = n.children.map(prune).filter(Boolean);
  c.children.forEach(k => { k.parent = c; });
  return c;
}
function index(n, out){ out[n.id] = n; n.children.forEach(c => index(c, out)); return out; }
const lineageOf = n => { const a = []; for (let x = n; x; x = x.parent) a.unshift(x); return a; };

// ------------------------------------------------------------------ colour: the entity, never its rank
// Key = the first rank under the root that splits it (orders for all mammals, families for a small set). The biggest
// seven get the categorical slots in a fixed order; the rest fold into Other.
function colourKey(root, slots, rank){
  // groups at the preferred rank; if there is only one, the first rank under it that splits
  const at = (n, out) => { if (n.rank === rank) out.push(n); else n.children.forEach(c => at(c, out)); return out; };
  let kids = rank ? at(root, []) : [];
  if (kids.length < 2){ let n = kids[0] || root; while (n.children.length === 1) n = n.children[0]; kids = n.children; }
  kids = kids.slice().sort((a, b) => b.species - a.species);
  // the page's --s1..--s7 win where it sets them (light and dark steps); elsewhere the reference palette's light steps
  const FB = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2'], slot = i => `var(--s${i + 1},${FB[i]})`, other = 'var(--other,#b9b6ad)';
  const map = {}; kids.forEach((k, i) => { map[k.id] = i < slots ? slot(i) : other; });
  return {level: kids.length ? kids[0].level : 0, map, legend: kids.slice(0, slots).map((k, i) => ({name: k.name, rank: k.rank, c: slot(i)})).concat(kids.length > slots ? [{name: 'Other (' + (kids.length - slots) + ')', c: other}] : [])};
}
function colourOf(n, ck){ for (let x = n; x; x = x.parent) if (ck.map[x.id]) return ck.map[x.id]; return 'var(--neutral,#8d8a82)'; }

// ------------------------------------------------------------------ layouts
// tree / radial: a dendrogram over the visible (unfolded) nodes, columns by rank so the ranks line up.
function dendro(root, folded, nRanks){
  const leaves = [], nodes = [];
  (function walk(n){
    nodes.push(n);
    const open = n.children.length && !folded.has(n.id);
    if (open) n.children.forEach(walk); else leaves.push(n);
  })(root);
  leaves.forEach((n, i) => { n._i = i; });
  (function y(n){
    const open = n.children.length && !folded.has(n.id);
    if (open){ n.children.forEach(y); n._i = (n.children[0]._i + n.children[n.children.length - 1]._i) / 2; }
  })(root);
  return {nodes, leaves: leaves.length, nRanks};
}
// icicle / sunburst: a partition. A node's band runs from its rank to the rank of its first child, so skipped ranks
// (no suborder here) don't leave holes.
function partition(root, valueOf){
  (function v(n){ n._v = n.children.length ? n.children.reduce((a, c) => a + v(c), 0) : valueOf(n); return n._v; })(root);
  (function p(n, a0){
    n._a0 = a0; n._a1 = a0 + n._v;
    let a = a0; n.children.forEach(c => { p(c, a); a += c._v; });
    n._d0 = n.level; n._d1 = n.children.length ? Math.min.apply(null, n.children.map(c => c.level)) : n.level + 1;
  })(root, 0);
  return root._v;
}

// ------------------------------------------------------------------ sound: small, tasteful, muted with one press
const Sound = {
  on: localStorage.getItem('lib.sound') !== 'off', ctx: null,
  play(kind){
    if (!this.on) return;
    try {
      this.ctx = this.ctx || new (window.AudioContext || window.webkitAudioContext)();
      const notes = {open: [660], fold: [440], zoom: [523, 784], pick: [523, 659, 784], hover: [990], refuse: [220, 196]}[kind] || [600];
      notes.forEach((f, i) => {
        const o = this.ctx.createOscillator(), g = this.ctx.createGain(), t = this.ctx.currentTime + i * 0.06;
        o.type = kind === 'refuse' ? 'triangle' : 'sine'; o.frequency.value = f;
        g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(kind === 'hover' ? 0.012 : 0.05, t + 0.01);
        g.gain.exponentialRampToValueAtTime(0.0001, t + (kind === 'hover' ? 0.05 : 0.18));
        o.connect(g); g.connect(this.ctx.destination); o.start(t); o.stop(t + 0.2);
      });
    } catch (e) {}
  },
  toggle(){ this.on = !this.on; localStorage.setItem('lib.sound', this.on ? 'on' : 'off'); return this.on; }
};

// ------------------------------------------------------------------ the view
function mount(el, opts){
  let L = opts.data;
  const st = {view: opts.view || 'tidy', scope: opts.scope || 'yours', size: 'species', decisions: {}, focus: null, hover: null,
              folded: new Set(), zoom: null, from: null, t0: 0, raf: 0, key: null};
  let H, T, IX, CK, ready = false;
  el.classList.add('lt');
  el.innerHTML = '<svg class="lt-svg" role="img" tabindex="0"></svg><div class="lt-tip" role="status" aria-live="polite" hidden></div>';
  const svg = el.querySelector('svg'), tip = el.querySelector('.lt-tip');

  function rebuild(keepZoom){
    H = hierarchy(L, st.decisions);
    T = st.scope === 'yours' ? prune(H.root) : H.root;
    if (!T) T = H.root;
    IX = index(T, {});
    CK = colourKey(T, 7, L.colourRank || (L.settings || {}).colour_rank);
    if (!keepZoom || !IX[st.zoom]){ let z = T; if (st.scope === 'yours') while (z.children.length === 1) z = z.children[0]; st.zoom = z.id; }
    if (st.scope === 'all' && !st.foldedAll){
      // fold deep branches, open only the paths to your lit items
      const foldAt = Math.min(3, Math.max(1, H.ranks.length - 2));
      st.folded = new Set(); st.foldedAll = true;
      Object.values(IX).forEach(n => { if (n.children.length && n.level >= foldAt && !n.mine) st.folded.add(n.id); });
    }
    ready && opts.onChange && opts.onChange(api);
  }

  // positions for the current view, keyed by id: {x, y} for tree/radial, {a0,a1,d0,d1} for partitions
  function geometry(view){
    const W = el.clientWidth || 900, Hh = el.clientHeight || 600;
    const g = {W, H: Hh, pos: {}, view};
    if (view === 'tidy' || view === 'radial'){
      const D = dendro(T, st.folded, H.ranks.length);
      g.nodes = D.nodes;
      const lv = D.nodes.map(n => n.level), lo = Math.min.apply(null, lv), hi = Math.max.apply(null, lv);
      if (view === 'tidy'){
        const left = 70, right = 250, top = 44, rowH = Math.max(14, Math.min(28, (Hh - top - 20) / Math.max(1, D.leaves)));
        g.H = Math.max(Hh, top + rowH * D.leaves + 20);
        const col = l => left + (hi === lo ? 0 : (l - lo) / (hi - lo)) * (W - left - right);
        D.nodes.forEach(n => { g.pos[n.id] = {x: col(n.level), y: top + (n._i + .5) * rowH}; });
        g.cols = []; for (let l = lo; l <= hi; l++) g.cols.push({x: col(l), rank: H.ranks[l]});
      } else {
        const cx = W / 2, cy = Hh / 2, R = Math.max(80, Math.min(W, Hh) / 2 - 150);
        D.nodes.forEach(n => { const a = (n._i + .5) / D.leaves * TAU - Math.PI / 2, r = hi === lo ? 0 : (n.level - lo) / (hi - lo) * R;
          g.pos[n.id] = {x: cx + r * Math.cos(a), y: cy + r * Math.sin(a), a, r}; });
        g.cx = cx; g.cy = cy; g.R = R;
        g.rings = []; for (let l = lo; l <= hi; l++) g.rings.push({r: (l - lo) / (hi - lo || 1) * R, rank: H.ranks[l]});
      }
    } else {
      const total = partition(T, n => st.size === 'captures' ? n.cap : 1);
      const z = IX[st.zoom] || T;
      g.z = {a0: z._a0, a1: z._a1, d0: z._d0, total};
      g.nodes = Object.values(IX);
      g.maxD = Math.max.apply(null, g.nodes.map(n => n._d1));
    }
    return g;
  }

  const fit = (s, px) => { const k = Math.floor(px / 6.4); return s.length <= k ? s : k > 3 ? s.slice(0, k - 1) + '…' : ''; };
  function nodeLabel(n){ return n.rank === 'species' ? (n.common ? n.common : n.name) : n.name; }

  function drawDendro(g, from, t){
    const P = id => { const p = g.pos[id], q = from && from.pos[id];
      if (!q || t >= 1) return p;
      return {x: q.x + (p.x - q.x) * t, y: q.y + (p.y - q.y) * t}; };
    const enterFrom = n => { let a = n.parent; while (a && !(from && from.pos[a.id])) a = a.parent; return a ? from.pos[a.id] : null; };
    const at = n => { const p = P(n.id); if (from && !from.pos[n.id] && t < 1){ const e = enterFrom(n); if (e) return {x: e.x + (p.x - e.x) * t, y: e.y + (p.y - e.y) * t}; } return p; };
    const hl = new Set(st.hover ? lineageOf(IX[st.hover] || T).map(n => n.id) : []);
    const fz = new Set(st.focus ? lineageOf(IX[st.focus] || T).map(n => n.id) : []);
    let links = '', marks = '', labels = '';
    const radial = g.view === 'radial';
    g.nodes.forEach(n => {
      const p = at(n);
      if (n.parent && g.pos[n.parent.id]){
        const q = at(n.parent);
        let d;
        if (radial) d = `M${q.x},${q.y}L${p.x},${p.y}`;
        else { const mx = (q.x + p.x) / 2; d = `M${q.x},${q.y}C${mx},${q.y} ${mx},${p.y} ${p.x},${p.y}`; }
        const on = hl.has(n.id), mine = n.mine > 0;
        links += `<path class="lt-link${mine ? ' mine' : ''}${on ? ' flow' : ''}" d="${d}"/>`;
      }
      const folded = n.children.length && st.folded.has(n.id);
      const r = n.rank === 'species' ? (n.mine ? 6 : 3) : folded ? 5.5 : 4;
      const c = colourOf(n, CK);
      marks += `<g class="lt-node${n.mine ? ' mine' : ''}${n.heldHere ? ' held' : ''}${folded ? ' folded' : ''}${st.focus === n.id ? ' focus' : ''}" data-id="${esc(n.id)}" transform="translate(${p.x.toFixed(1)},${p.y.toFixed(1)})">`
        + `<circle class="lt-hit" r="11"/>`
        + (n.mine && n.rank === 'species' ? `<circle class="lt-pulse" r="${r + 4}" style="stroke:${c}"/>` : '')
        + `<circle class="lt-dot" r="${r}" style="fill:${folded || n.rank === 'species' ? c : 'var(--surface)'};stroke:${c}"/>`
        + (n.heldHere ? `<circle class="lt-heldring" r="${r + 7}"/>` : '') + `</g>`;
      const leaf = !n.children.length || folded;
      const chain = !leaf && n.children.length === 1;
      if (leaf && !radial || leaf && radial && (n.mine || g.nodes.length < 120) || st.focus === n.id || st.hover === n.id || !chain && !leaf && (fz.has(n.id) || g.nodes.length < 90)){
        let lx = 9, anchor = 'start', rot = '';
        if (radial){ const a = g.pos[n.id].a || 0, deg = a * 180 / Math.PI, flip = Math.cos(a) < 0;
          if (leaf){ rot = ` transform="rotate(${flip ? deg + 180 : deg},${p.x},${p.y})"`; anchor = flip ? 'end' : 'start'; lx = flip ? -9 : 9; } }
        else if (!leaf){ lx = -8; anchor = 'end'; }
        const extra = radial && !folded ? '' : folded ? ` <tspan class="lt-count">+${n.species.toLocaleString()}</tspan>` : n.rank === 'species' && n.mine && n.cap ? ` <tspan class="lt-count">${n.cap.toLocaleString()} ${L.leafFull ? esc(L.countLabel || 'count') : 'caught'}</tspan>` : '';
        const italic = !L.leafFull && (n.rank === 'species' && !n.common || n.rank === 'genus') ? ' it' : '';
        labels += `<text class="lt-lab${n.mine ? ' mine' : ''}${italic}" x="${(p.x + lx).toFixed(1)}" y="${(p.y + 4).toFixed(1)}" text-anchor="${anchor}"${rot}>${esc(nodeLabel(n))}${extra}</text>`;
      }
    });
    let guide = '';
    if (!radial && g.cols) guide = g.cols.map((c, i) => `<text class="lt-rank" x="${c.x}" y="${i % 2 ? 30 : 16}" text-anchor="middle">${esc(c.rank)}</text><line class="lt-col" x1="${c.x}" x2="${c.x}" y1="36" y2="${g.H - 8}"/>`).join('');
    if (radial && g.rings) guide = g.rings.map(c => `<circle class="lt-ring" cx="${g.cx}" cy="${g.cy}" r="${c.r}"/>`).join('');
    return guide + `<g>${links}</g><g>${marks}</g><g>${labels}</g>`;
  }

  function drawPartition(g, zFrom, t){
    const z = zFrom && t < 1 ? {a0: zFrom.a0 + (g.z.a0 - zFrom.a0) * t, a1: zFrom.a1 + (g.z.a1 - zFrom.a1) * t, d0: zFrom.d0 + (g.z.d0 - zFrom.d0) * t} : g.z;
    const sun = g.view === 'sunburst', W = g.W, Hh = g.H;
    // the leaf band gets 2.2 units so species names have room; every other rank gets 1
    const LEAF = sun ? 2.2 : 1.6, u = d => Math.max(0, Math.min(d, g.maxD - 1) - z.d0) + Math.max(0, d - (g.maxD - 1)) * LEAF;
    const span = z.a1 - z.a0 || 1, depths = u(g.maxD) || 1;
    const hl = new Set(st.hover ? lineageOf(IX[st.hover] || T).map(n => n.id) : []);
    const lit = st.scope === 'all';
    let out = '', labels = '';
    const R = Math.min(W, Hh) / 2 - 16, cx = W / 2, cy = Hh / 2, r0 = R * .16;
    const ring = d => r0 + u(d) / depths * (R - r0);
    g.nodes.forEach(n => {
      if (n._a1 <= z.a0 || n._a0 >= z.a1 || n._d1 <= z.d0 || !n._v) return;
      const a0 = Math.max(0, (n._a0 - z.a0) / span), a1 = Math.min(1, (n._a1 - z.a0) / span);
      const c = colourOf(n, CK), cls = `lt-cell${n.mine ? ' mine' : ''}${lit && !n.mine ? ' dim' : ''}${hl.has(n.id) ? ' on' : ''}${n.heldHere ? ' held' : ''}`;
      if (sun){
        if ((a1 - a0) * TAU * ring(n._d1) < 0.6) return;
        const A0 = a0 * TAU - Math.PI / 2, A1 = a1 * TAU - Math.PI / 2, rr0 = n.id === (IX[st.zoom] || T).id ? 0 : ring(n._d0), rr1 = n.id === (IX[st.zoom] || T).id ? r0 - 2 : ring(n._d1) - 1;
        if (rr1 <= rr0) return;
        const big = A1 - A0 > Math.PI ? 1 : 0, p = (r, a) => `${(cx + r * Math.cos(a)).toFixed(1)},${(cy + r * Math.sin(a)).toFixed(1)}`;
        const d = a1 - a0 >= .9999 ? `M${cx - rr1},${cy}a${rr1},${rr1} 0 1,0 ${2 * rr1},0a${rr1},${rr1} 0 1,0 ${-2 * rr1},0` + (rr0 ? `M${cx - rr0},${cy}a${rr0},${rr0} 0 1,1 ${2 * rr0},0a${rr0},${rr0} 0 1,1 ${-2 * rr0},0` : '')
          : `M${p(rr1, A0)}A${rr1},${rr1} 0 ${big} 1 ${p(rr1, A1)}L${p(rr0, A1)}` + (rr0 ? `A${rr0},${rr0} 0 ${big} 0 ${p(rr0, A0)}` : '') + 'Z';
        out += `<path class="${cls}" data-id="${esc(n.id)}" d="${d}" style="fill:${c}" fill-rule="evenodd"/>`;
        const mid = (A0 + A1) / 2, rm = (rr0 + rr1) / 2, arc = (A1 - A0) * rm;
        if (arc > 12 && rr1 - rr0 > 26 || n.id === (IX[st.zoom] || T).id){
          const deg = mid * 180 / Math.PI, flip = Math.cos(mid) < 0, x = cx + rm * Math.cos(mid), y = cy + rm * Math.sin(mid);
          const rot = n.id === (IX[st.zoom] || T).id ? '' : ` transform="rotate(${flip ? deg + 180 : deg},${x.toFixed(1)},${y.toFixed(1)})"`;
          labels += `<text class="lt-clab" x="${x.toFixed(1)}" y="${(y + 4).toFixed(1)}" text-anchor="middle"${rot}>${esc(fit(nodeLabel(n), n.id === (IX[st.zoom] || T).id ? 2 * r0 - 8 : rr1 - rr0 - 8))}</text>`;
        }
      } else {
        const x0 = 8 + u(n._d0) / depths * (W - 16), x1 = 8 + u(n._d1) / depths * (W - 16) - 2;
        const y0 = 34 + a0 * (Hh - 42), y1 = 34 + a1 * (Hh - 42) - 1;
        if (y1 - y0 < 0.5 || x1 <= x0) return;
        out += `<rect class="${cls}" data-id="${esc(n.id)}" x="${x0.toFixed(1)}" y="${y0.toFixed(1)}" width="${(x1 - x0).toFixed(1)}" height="${(y1 - y0).toFixed(1)}" rx="3" style="fill:${c}"/>`;
        if (y1 - y0 > 14 && x1 - x0 > 40) labels += `<text class="lt-clab" x="${(x0 + 6).toFixed(1)}" y="${(y0 + Math.min(16, (y1 - y0) / 2 + 4)).toFixed(1)}">${esc(fit(nodeLabel(n), x1 - x0 - 10))}${y1 - y0 > 30 ? `<tspan x="${(x0 + 6).toFixed(1)}" dy="14" class="lt-sub">${esc(n.rank)} · ${(st.size === 'captures' ? n.cap : n.species).toLocaleString()}</tspan>` : ''}</text>`;
      }
    });
    let head = '';
    if (!sun){ const ranksShown = []; for (let l = Math.ceil(z.d0); l < g.maxD; l++) ranksShown.push(l);
      head = ranksShown.map(l => `<text class="lt-rank" x="${(8 + (u(l) + u(l + 1)) / 2 / depths * (W - 16)).toFixed(1)}" y="22" text-anchor="middle">${esc(H.ranks[l])}</text>`).join(''); }
    return head + out + labels;
  }

  function frame(){
    const g = st.geo, from = st.from, dur = calm() ? 0 : 520;
    const t = dur ? Math.min(1, (performance.now() - st.t0) / dur) : 1, e = ease(t);
    svg.setAttribute('viewBox', `0 0 ${g.W} ${g.H}`); svg.style.height = g.H + 'px';
    const same = from && (from.view === g.view || (from.view === 'tidy' && g.view === 'radial') || (from.view === 'radial' && g.view === 'tidy'));
    if (g.view === 'tidy' || g.view === 'radial') svg.innerHTML = drawDendro(g, same ? from : null, e);
    else svg.innerHTML = drawPartition(g, same && from.z ? from.z : null, e);
    if (from && !same){ svg.style.opacity = String(Math.min(1, .15 + e)); }
    else svg.style.opacity = '1';
    svg.setAttribute('aria-label', describe());
    if (t < 1) st.raf = requestAnimationFrame(frame); else { st.from = null; st.raf = 0; }
  }
  function draw(animate){
    cancelAnimationFrame(st.raf);
    const prev = st.geo;
    st.geo = geometry(st.view);
    st.from = animate && prev ? prev : null; st.t0 = performance.now();
    frame();
  }
  function describe(){
    const v = (L.views.find(x => x.view === st.view) || {}).title || st.view;
    const u = L.leafFull ? (L.unit || 'items') : 'mammal species';
    return `${v} of ${T.species.toLocaleString()} ${u}${st.scope === 'yours' ? ' that hold your ' + T.mine + ' ' + (L.unit || 'species') : ', your ' + T.mine + ' lit'}. Focus: ${st.focus ? IX[st.focus] && IX[st.focus].name : 'none'}.`;
  }

  // ---------------------------------------------------------------- input
  const idAt = e => { const g = e.target.closest('[data-id]'); return g && g.dataset.id; };
  svg.addEventListener('pointermove', e => {
    const id = idAt(e);
    if (id !== st.hover){ st.hover = id || null; if (id) Sound.play('hover'); if (!st.raf) frame(); }
    if (id){ const n = IX[id]; tip.hidden = false; tip.innerHTML = tipHtml(n);
      const r = el.getBoundingClientRect(); let x = e.clientX - r.left + 14, y = e.clientY - r.top + 14;
      if (x + 280 > r.width) x -= 300; tip.style.transform = `translate(${x}px,${y}px)`; }
    else tip.hidden = true;
  });
  svg.addEventListener('pointerleave', () => { st.hover = null; tip.hidden = true; if (!st.raf) frame(); });
  // the hover layer redraws the marks, so a press resolves the mark under the pointer at the moment of release
  svg.addEventListener('click', e => { let id = idAt(e); if (!id){ const t = document.elementFromPoint(e.clientX, e.clientY); const g = t && t.closest && t.closest('[data-id]'); id = g && svg.contains(g) ? g.dataset.id : null; } if (id) press(id); });
  svg.addEventListener('keydown', e => {
    const vis = st.geo.nodes.filter(n => st.view === 'tidy' || st.view === 'radial' ? true : true);
    let n = IX[st.focus] || T;
    const sibs = n.parent ? n.parent.children.filter(c => IX[c.id]) : [n], i = sibs.indexOf(n);
    if (e.key === 'ArrowDown' || e.key === 'ArrowRight' && (st.view === 'sunburst')) n = sibs[Math.min(sibs.length - 1, i + 1)];
    else if (e.key === 'ArrowUp') n = sibs[Math.max(0, i - 1)];
    else if (e.key === 'ArrowLeft') n = n.parent || n;
    else if (e.key === 'ArrowRight') { if (st.folded.has(n.id)){ st.folded.delete(n.id); } n = n.children[0] || n; }
    else if (e.key === 'Enter' || e.key === ' ') { press(n.id); e.preventDefault(); return; }
    else if (e.key === 'Escape') { st.zoom = T.id; draw(true); return; }
    else return;
    e.preventDefault(); st.focus = n.id; st.hover = n.id; reveal(n.id); draw(true); opts.onFocus && opts.onFocus(n); void vis;
  });
  function tipHtml(n){
    const path = lineageOf(n).slice(1).map(x => esc(x.name)).join(' › ');
    const y = (n.yours || []).map(r => `<div class="lt-tipmine">${esc(r.code)}${r.common ? ' · ' + esc(r.common) : ''}${r.held ? ' · <b>held for you</b>' : ''}</div>`).join('');
    return `<b>${esc(n.name)}</b> <span>${esc(n.rank)}</span>${n.common ? `<div>${esc(n.common)}</div>` : ''}`
      + `<div class="lt-tipnum">${n.species.toLocaleString()} ${esc(L.unit || 'species')} · ${n.mine} of yours${n.cap ? ' · ' + n.cap.toLocaleString() + ' ' + esc(L.countLabel || 'captures') : ''}</div>`
      + `<div class="lt-tippath">${path}</div>${y}`;
  }
  function reveal(id){ let n = IX[id]; for (let x = n && n.parent; x; x = x.parent) st.folded.delete(x.id); }
  function press(id){
    const n = IX[id]; if (!n) return;
    st.focus = id;
    if (st.view === 'tidy' || st.view === 'radial'){
      if (n.children.length){ if (st.folded.has(id)){ st.folded.delete(id); Sound.play('open'); } else if (n !== T){ st.folded.add(id); Sound.play('fold'); } }
    } else { st.zoom = st.zoom === id && n.parent ? n.parent.id : id; Sound.play('zoom'); }
    draw(true); opts.onFocus && opts.onFocus(n);
  }

  // ---------------------------------------------------------------- api
  const api = {
    get state(){ return st; }, get root(){ return T; }, get index(){ return IX; }, get legend(){ return CK.legend; }, sound: Sound,
    view(v){ if (!L.views.some(x => x.view === v)) return false; st.view = v; draw(true); return true; },
    scope(s){ st.scope = s; st.foldedAll = false; if (s === 'yours') st.folded = new Set(); rebuild(false); draw(true); },
    size(s){ st.size = s; draw(true); },
    decide(name, taxon){ if (taxon === null) delete st.decisions[name]; else st.decisions[name] = taxon; rebuild(true); draw(true); Sound.play(taxon === null ? 'fold' : 'pick'); },
    find(q){
      q = String(q || '').trim().toLowerCase(); if (!q) return null;
      const all = index(H.root, {}), hits = Object.values(all).filter(n => n.name.toLowerCase() === q || (n.common || '').toLowerCase() === q);
      const n = hits[0] || Object.values(all).find(n => n.name.toLowerCase().startsWith(q) || (n.common || '').toLowerCase().includes(q));
      if (!n) { Sound.play('refuse'); return null; }
      if (!IX[n.id]){ st.scope = 'all'; st.foldedAll = false; rebuild(false); }
      reveal(n.id); st.focus = n.id; st.hover = n.id;
      if (st.view === 'icicle' || st.view === 'sunburst') st.zoom = (IX[n.id].parent || IX[n.id]).id;
      draw(true); const qp = st.geo.pos && st.geo.pos[n.id]; if (qp) el.scrollTo({top: Math.max(0, qp.y - el.clientHeight / 2), behavior: calm() ? 'auto' : 'smooth'});
      Sound.play('zoom'); opts.onFocus && opts.onFocus(IX[n.id]); return IX[n.id];
    },
    zoomTo(id){ if (IX[id]){ st.zoom = id; st.focus = id; reveal(id); draw(true); Sound.play('zoom'); } },
    load(nextData){
      L = Object.assign({}, opts.data, nextData, {views: opts.data.views, settings: opts.data.settings});
      st.decisions = {}; st.folded = new Set(); st.foldedAll = false; st.focus = null; st.hover = null; st.zoom = null;
      rebuild(false); draw(true);
    },
    foldAll(open){ st.folded = new Set(); if (!open) Object.values(IX).forEach(n => { if (n.children.length && n !== T && n.level >= 3) st.folded.add(n.id); }); draw(true); },
    rows(){ return Object.values(IX).map(n => ({id: n.id, name: n.name, rank: n.rank, parent: n.parent ? n.parent.id : '', species: n.species, yours: n.mine, captures: n.cap})); },
    lineage: id => lineageOf(IX[id] || T),
    redraw(){ draw(false); }
  };
  rebuild(false); draw(false); ready = true;
  if (window.ResizeObserver) new ResizeObserver(() => draw(false)).observe(el);
  return api;
}

window.TREE = {mount, hierarchy, prune, partition, dendro, Sound};
})();
