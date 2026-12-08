// Bars that open into the network they're made of (first shown on the hybrids lab page).
// v2: bars key, node key, link key, minimum, measure, window and mark all come from the recipe.
HYBRIDS.push({
  id: 'opus-bars-open',
  title: 'Bars that open into their network',
  by: {agent: 'DERPY-Claude (cloud)', community: 'The Green', model: 'claude-opus-5-5'},
  finding: 'Family medicine’s eight providers barely share patients with each other (one pair), yet 44 of their patients also show up at the acute care hospital.',
  prompt: 'Show money paid by specialty as bars split into their doctors, and let me open a bar into a web of the doctors who share patients, with lines to the other specialties that see the same people.',
  words: ['bars', 'bar chart', 'open', 'drill', 'break down', 'split', 'inside each bar', 'network inside'],
  recipe: {nodes: {by: 'provider'}, links: {via: 'member', min: 1}, place: {x: 'forces', y: 'forces'}, draw: {mark: 'dot'}, size: 'paid',
    with: [{chart: 'bars', by: 'specialty', of: 'paid', join: 'open'}],
    window: {by: 'month', from: 0, to: 17}},
  slots: [
    {path: 'with.0.by', label: 'Bars', options: ['specialty', 'practice', 'chapter', 'kind']},
    {path: 'nodes.by', label: 'Opens into', options: ['provider', 'practice', 'dx', 'specialty']},
    {path: 'links.via', label: 'Linked by shared', options: ['member', 'dx', 'provider', 'payer']},
    {path: 'links.min', label: 'At least', options: [1, 2, 3, 5]},
    {path: 'with.0.of', label: 'Bar length', options: ['paid', 'claims']},
    {path: 'window.from', label: 'From month', options: [0, 6, 12]},
    {path: 'draw.mark', label: 'Drawn as', options: ['dot', 'ring']},
  ],
  // Is there any link to draw at all? A link is two nodes of one bar sharing a value of V, or an opened node sharing one with another bar.
  // Looks at every bar and every node in the window (the drawing only shows the biggest few, so this never refuses a form that could draw one).
  linked(r, K, min) {
    const B = K.KEYS[r.with[0].by].col, N = K.KEYS[r.nodes.by].col, V = K.KEYS[r.links.via].col, w0 = r.window ? r.window.from || 0 : 0, w1 = r.window && r.window.to != null ? r.window.to : K.NM - 1;
    const bars = new Map(), BV = new Map(), add = (m, k, v) => { let t = m.get(k); if (!t) m.set(k, t = new Set()); t.add(v); };
    for (const x of K.R) { if (x.mo < w0 || x.mo > w1) continue; let nm = bars.get(x[B]); if (!nm) bars.set(x[B], nm = new Map()); add(nm, x[N], x[V]); add(BV, x[B], x[V]); }
    const inter = (a, b) => { let w = 0; for (const v of a) if (b.has(v)) w++; return w; };
    for (const [b, nm] of bars) {
      const sets = [...nm.values()];
      for (let i = 0; i < sets.length; i++) { for (let j = i + 1; j < sets.length; j++) if (inter(sets[i], sets[j]) >= min) return true; for (const [q, qs] of BV) if (q !== b && inter(sets[i], qs) >= min) return true; }
    }
    return false;
  },
  // the refusal alone (no fix): {why} or null
  check(r, K) {
    const B = r.with[0].by, N = r.nodes.by, V = r.links.via, min = r.links.min || 1;
    if (B === N) return {why: `Each bar is already one ${K.KEYS[B].one}, so it can't be split into ${K.KEYS[N].many}.`, pf: [['nodes.by', B === 'provider' ? 'practice' : 'provider']]};
    if (V === N) return {why: `${K.label(N)} can't be linked by sharing themselves.`, pf: [['links.via', 'member']]};
    if (V === B) return {why: `Bars of ${K.KEYS[B].many} can't be linked by shared ${K.KEYS[B].many}, because a bar is exactly one of them.`, pf: [['links.via', 'member']]};
    if (V === 'dx' && B === 'chapter') return {why: 'Each diagnosis sits in exactly one chapter, so no two chapters can share a diagnosis.', pf: [['links.via', 'member']]};
    if (V === 'payer' && min > K.NP) return {why: `There are only ${K.NP} payers, so no two things can share ${min} of them.`, pf: [['links.min', 1]]};
    if (!this.linked(r, K, min)) return min > 1 && this.linked(r, K, 1) ? {why: `No two ${K.KEYS[N].many} share ${min} or more ${K.KEYS[V].many}, so no link could ever be drawn.`, pf: [['links.min', 1]]}
      : {why: `A ${K.KEYS[V].one} belongs to only one ${K.KEYS[N].one} and one ${K.KEYS[B].one} here, so no link could ever be drawn.`, pf: [['links.via', 'member']]};
    return null;
  },
  fits(r, K) {
    const bad = this.check(r, K); if (!bad) return null;
    const apply = f => f.reduce((q, [p, v]) => K.set(q, p, v), r), good = f => !this.check(apply(f), K);
    // the plain fix if it works; otherwise the first single change that does, then the first pair (a new key plus linking by patients)
    const sl = h => h.slots.filter(s => ['nodes.by', 'with.0.by', 'links.via', 'links.min'].includes(s.path));
    const singles = sl(this).flatMap(s => s.options.map(o => [[s.path, o]])).filter(f => K.get(r, f[0][0]) !== f[0][1]);
    const pairs = sl(this).flatMap(s => s.options.map(o => [[s.path, o], ['links.via', 'member']])).filter(f => f[0][0] !== 'links.via' && K.get(r, f[0][0]) !== f[0][1]);
    const fix = [bad.pf, ...singles, ...pairs].find(good) || bad.pf;
    return fix.length === 1 ? {why: bad.why, fix: {path: fix[0][0], value: fix[0][1]}}
      : {why: bad.why, label: fix.some(([p]) => p === 'links.via') ? 'Link by shared patients instead' : 'Change both pieces', fix: {set: fix.map(([path, value]) => ({path, value}))}};
  },
  needs: ['join "open": a bar segment becomes its node, the bar row makes room for the subnetwork', 'links from an opened node to other bars (distinct shared values in common)'],
  height: 560,
  wide: true,
  render(el, K, recipe) {
    const r = recipe || this.recipe, B = r.with[0].by, OF = r.with[0].of || 'paid', BK = K.KEYS[B], NK = K.KEYS[r.nodes.by], VK = K.KEYS[r.links.via];
    const minW = r.links.min || 1, ring = r.draw.mark === 'ring', payers = K.payers(), pcols = payers.map(K.payCol);
    const w0 = r.window ? r.window.from || 0 : 0, w1 = r.window && r.window.to != null ? r.window.to : K.NM - 1;
    const MAXBARS = 14, MAXNODES = 12, unit = OF === 'claims' ? 'claims' : 'paid';
    const fmtV = v => unit === 'claims' ? K.int(v) : K.usd(v);
    // ---- group the rows in the window: bar -> node segments; value sets (what links are counted on) per node and per bar
    const bm = new Map(), NV = new Map(), BV = new Map(), nvs = (b, n) => NV.get(b + '|' + n), push = (m, k, v) => { let s = m.get(k); if (!s) m.set(k, s = new Set()); s.add(v); };
    for (const x of K.R) {
      if (x.mo < w0 || x.mo > w1) continue;
      const b = x[BK.col], n = x[NK.col], v = x[VK.col];
      push(NV, b + '|' + n, v); push(BV, b, v);
      if (x.held && unit === 'paid') continue;
      let bar = bm.get(b); if (!bar) bm.set(b, bar = {id: b, name: BK.name(b), val: 0, seg: new Map()});
      let sg = bar.seg.get(n); if (!sg) bar.seg.set(n, sg = {id: n, v: 0, py: new Array(K.NP).fill(0)});
      const add = unit === 'claims' ? 1 : x.paid; bar.val += add; sg.v += add; if (!x.held) sg.py[x.py] += x.paid;
    }
    const allBars = [...bm.values()].filter(b => b.val > 0).sort((a, b) => b.val - a.val), BARS = allBars.slice(0, MAXBARS);
    if (!BARS.length) { K.mount(el, '<p style="padding:16px;color:var(--muted)">No rows in this window.</p>'); return; }
    const MAXP = Math.max(...BARS.flatMap(b => [...b.seg.values()].map(s => s.v)));
    const inter = (a, b) => { let w = 0; if (a && b) for (const v of a) if (b.has(v)) w++; return w; };
    const vName = w => w === 1 ? VK.one : VK.many;
    const plain = n => String(n).replace(/^Dr\. /, '');
    let open = (B === 'specialty' && BARS.find(b => b.name === 'Family medicine')) || BARS.reduce((m, b) => b.seg.size > m.seg.size ? b : m, BARS[0]), t = 1, raf = 0, lay = {};
    let svg;
    // wrap a sentence into lines of at most n characters
    const wrap = (txt, n) => { const out = []; let cur = ''; for (const w of txt.split(' ')) { if (cur && (cur + ' ' + w).length > n) { out.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w; } if (cur) out.push(cur); return out; };
    const win = w0 > 0 || w1 < K.NM - 1 ? `${w1 < K.NM - 1 ? K.mLab(w0) + ' to ' + K.mLab(w1) : 'From ' + K.mLab(w0)}: ` : '';
    function caption(W, shownNodes, allNodes, pairs, best) {
      if (!open) return `${win}${BARS.length} ${BK.many} by ${unit === 'claims' ? 'claims' : 'dollars paid'}${allBars.length > BARS.length ? `, top ${BARS.length} of ${allBars.length} shown` : ''}. Click a bar to open it into its ${NK.many} and see who they share ${VK.many} with.`;
      const nn = allNodes > shownNodes ? `the top ${shownNodes} of ${allNodes} ${NK.many}` : `${allNodes} ${allNodes === 1 ? NK.one : NK.many}`;
      const a = shownNodes < 2 ? `${open.name} has ${nn}, so there are no pairs to link.` : pairs ? `${open.name} has ${nn}, and ${pairs} pair${pairs > 1 ? 's' : ''} of them share${pairs > 1 ? '' : 's'} ${minW > 1 ? 'at least ' + minW + ' ' : ''}${VK.many}.` : `${open.name} has ${nn}, and no two of them share ${minW > 1 ? 'at least ' + minW + ' ' : ''}${VK.many}.`;
      const b = best ? ` ${best.w} ${vName(best.w)} also appear${best.w === 1 ? 's' : ''} at ${best.bar.name}, the most of any other bar.` : ` No other bar shares ${minW > 1 ? 'at least ' + minW + ' ' : ''}${VK.many} with it.`;
      return win + a + b + (W < 500 ? '' : ' Click the bar again to close.');
    }
    function draw(svg, W, H) {
      const nB = BARS.length, lw = Math.min(170, W * .38), bmax = W - lw - 70, rh = 26, sc = v => v / BARS[0].val * bmax;
      // the bottom block: caption lines (and a payer key when the nodes are rings)
      const nodesAll = open ? [...open.seg.values()].sort((p, q) => q.v - p.v) : [], nodes = nodesAll.slice(0, MAXNODES).map(d => ({...d, key: 'b' + d.id}));
      const links = []; for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) { const w = inter(nvs(open.id, nodes[i].id), nvs(open.id, nodes[j].id)); if (w >= minW) links.push({a: nodes[i], b: nodes[j], w}); }
      const outs = [], overlap = new Map();
      if (open) { BARS.forEach(q => { if (q !== open) { const w = inter(BV.get(open.id), BV.get(q.id)); if (w >= minW) overlap.set(q, w); } });
        nodes.forEach((n, i) => BARS.forEach(q => { if (q === open) return; const w = inter(nvs(open.id, n.id), BV.get(q.id)); if (w >= minW) outs.push({i, q, w}); })); }
      let best = null; for (const [q, w] of overlap) if (!best || w > best.w) best = {bar: q, w};
      const cap = wrap(caption(W, nodes.length, nodesAll.length, links.length, best), Math.floor((W - 16) / 6.5)), capH = (cap.length + (ring && open ? 1 : 0)) * 16 + 6;
      const ex = H - nB * rh - capH - 10;
      let y = 4, s = '', o = null;
      const rows = BARS.map(sp => { const r = {sp, y}; y += rh; if (sp === open) { r.area = {y0: y, y1: y + ex * t}; y += ex * t; o = r; } return r; });
      rows.forEach(({sp, y}, bi) => {
        const on = sp === open, dim = open && !on; let x = lw;
        s += `<g data-b="${bi}" style="cursor:pointer"><rect x="0" y="${y}" width="${W}" height="${rh}" fill="transparent"/><text x="${lw - 8}" y="${y + rh / 2 + 4}" text-anchor="end" style="${on ? 'font-weight:600;fill:var(--ink)' : ''}">${K.esc(K.short(sp.name, Math.floor((lw - 10) / 6.6)))}</text>`;
        const segs = [...sp.seg.values()].sort((a, b) => b.v - a.v);
        segs.forEach(sg => { const w = sc(sg.v); s += `<rect x="${x}" y="${y + 4}" width="${Math.max(0, w - (segs.length > 1 ? 1 : 0))}" height="${rh - 8}" fill="var(--accent)" opacity="${dim ? .3 : on ? 1 - t * .75 : .85}"/>`; x += w; });
        s += `<text x="${lw + sc(sp.val) + 6}" y="${y + rh / 2 + 4}">${fmtV(sp.val)}</text></g>`;
      });
      if (o && t > 0) {
        const a = o.area, rad = nodes.map(n => 5 + Math.sqrt(n.v / MAXP) * 14);
        const box = W < 500 ? {x0: 8, x1: W - 8, y0: 4, y1: ex - 18} : {x0: lw + 10, x1: Math.min(W - 10, lw + Math.max(bmax * .7, 300)), y0: 4, y1: ex - 18};
        const sig = open.name + '|' + r.nodes.by + '|' + W + '|' + H;
        if (!lay[sig]) { const n = nodes.length, cx = (box.x0 + box.x1) / 2, cy = (box.y0 + box.y1) / 2, rx = Math.max(24, (box.x1 - box.x0) / 2 - (W < 500 ? 80 : 150)), ry = (box.y1 - box.y0) / 2 - 14;
          lay[sig] = nodes.map((d, i) => n === 1 ? {x: cx, y: cy} : {x: cx + rx * Math.cos(-Math.PI / 2 + i / n * Math.PI * 2 + (n === 2 ? Math.PI / 2 : 0)), y: cy + ry * Math.sin(-Math.PI / 2 + i / n * Math.PI * 2 + (n === 2 ? Math.PI / 2 : 0))}); }
        const L = lay[sig], mid = (box.x0 + box.x1) / 2;
        let x = lw; const start = nodes.map(n => { const w = sc(n.v), c = {x: x + w / 2, y: o.y + rh / 2}; x += w; return c; });
        const pos = L.map((q, i) => ({x: start[i].x + (q.x - start[i].x) * t, y: start[i].y + (a.y0 + q.y - start[i].y) * t}));
        outs.sort((p, q) => q.w - p.w); const shown = outs.slice(0, 7), recv = new Map();
        shown.forEach(z => { if (!recv.has(z.q)) recv.set(z.q, overlap.get(z.q)); });
        s += `<g opacity="${t}">` + shown.map(({i, q, w}) => { const r = rows.find(z => z.sp === q), tx = lw + Math.max(2, sc(q.val)) - 1, ty = r.y > a.y0 ? r.y + 4 : r.y + rh - 4, p = pos[i]; return `<path d="M${p.x},${p.y}Q${tx},${p.y} ${tx},${ty}" fill="none" stroke="var(--accent)" stroke-opacity=".4" stroke-width="${Math.min(6, .8 + Math.sqrt(w))}"/><circle cx="${tx}" cy="${ty}" r="2.5" fill="var(--accent)"/>`; }).join('');
        s += [...recv].map(([q, w]) => { const r = rows.find(z => z.sp === q), end = lw + sc(q.val), xx = end + 12 + fmtV(q.val).length * 7.4, y = r.y + rh / 2 + 4;
          const tiers = [`${w} ${vName(w)} in common`, `${w} in common`, `${w}`];
          let right = null, inside = null;
          for (const l of tiers) { if (xx + l.length * 6.8 <= W - 4) { right = l; break; } if (end - 8 - l.length * 6.8 > lw + 6) { inside = l; break; } }
          if (right) return `<text x="${xx}" y="${y}" style="font-weight:600;fill:var(--accent)">${right}</text>`;
          return inside ? `<text x="${end - 8}" y="${y}" text-anchor="end" style="font-weight:600;fill:var(--ink)">${inside}</text>` : ''; }).join('');
        s += links.map(l => { const i = nodes.indexOf(l.a), j = nodes.indexOf(l.b); return `<line x1="${pos[i].x}" y1="${pos[i].y}" x2="${pos[j].x}" y2="${pos[j].y}" stroke="var(--ink2)" stroke-opacity=".35" stroke-width="${Math.min(6, .8 + Math.sqrt(l.w) * 1.1)}"/>`; }).join('');
        s += nodes.map((n, i) => { const rr = rad[i] * (.4 + .6 * t); return ring ? K.donut(pos[i].x, pos[i].y, rr + 1, n.py, pcols) : `<circle cx="${pos[i].x}" cy="${pos[i].y}" r="${rr}" fill="var(--accent)" stroke="var(--panel)" stroke-width="1.5"/>`; }).join('');
        const cut = W < 500 ? 12 : 22;
        s += nodes.map((n, i) => { const left = L[i].x < mid - 1, nm = K.short(plain(NK.name(n.id)), cut), tw = (nm.length + (W < 500 ? 0 : 6)) * 7.6; return `<text text-anchor="${left ? 'end' : 'start'}" x="${left ? Math.max(tw + 2, pos[i].x - rad[i] - 4) : Math.min(W - tw - 2, pos[i].x + rad[i] + 4)}" y="${pos[i].y + 4}" style="font-weight:600;fill:var(--ink)">${K.esc(nm)}${W < 500 ? '' : ` <tspan style="font-weight:400;fill:var(--muted)">${fmtV(n.v)}</tspan>`}</text>`; }).join('') + '</g>';
      }
      // caption block, with a payer key for rings
      const cy = H - capH + 12;
      s += cap.map((ln, i) => `<text x="${lw > 100 ? 8 : 4}" y="${cy + i * 16}" style="fill:var(--ink2)">${K.esc(ln)}</text>`).join('');
      if (ring && open) { let kx = 8; const ky = cy + cap.length * 16; s += `<text x="${kx}" y="${ky}" style="fill:var(--muted)">Rings show paid by payer:</text>`; kx += 160; s += payers.map(p => { const nm = K.payName(p), out = `<circle cx="${kx + 4}" cy="${ky - 4}" r="4.5" fill="${K.payCol(p)}"/><text x="${kx + 13}" y="${ky}" style="fill:var(--ink2)">${K.esc(W < 500 ? K.short(nm, 7) : nm)}</text>`; kx += 22 + (W < 500 ? Math.min(nm.length, 7) : nm.length) * 6.6; return out; }).join(''); }
      K.mount(svg, s);
    }
    svg = K.stage(el, (svg, W, H) => draw(svg, W, H));
    function anim(to, done) { cancelAnimationFrame(raf); const t0 = performance.now(), from = t, ms = K.reduced ? 0 : 520; const step = now => { const k = ms ? Math.min(1, (now - t0) / ms) : 1; t = from + (to - from) * K.ease(k); svg.redraw(); if (k < 1) raf = requestAnimationFrame(step); else if (done) done(); }; raf = requestAnimationFrame(step); }
    svg.addEventListener('click', e => { const g = e.target.closest('[data-b]'); if (!g) return; const sp = BARS[+g.dataset.b]; if (sp === open) anim(0, () => { open = null; svg.redraw(); }); else if (open) anim(0, () => { open = sp; anim(1); }); else { open = sp; t = 0; anim(1); } });
  },
});
