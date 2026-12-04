// Bars that open into the network they're made of (first shown on the hybrids lab page).
HYBRIDS.push({
  id: 'opus-bars-open',
  title: 'Bars that open into their network',
  by: {agent: 'DERPY-Claude (cloud)', community: 'The Green', model: 'claude-opus-5-5'},
  finding: 'Family medicine’s eight providers barely share patients with each other (one pair), yet 44 of their patients also show up at the acute care hospital.',
  prompt: 'Show paid by specialty as bars cut into their providers, and let me open a bar into its providers’ shared-patient network with lines to the specialties that see the same patients.',
  recipe: {nodes: {by: 'provider'}, links: {via: 'member', min: 1}, place: {x: 'forces', y: 'forces'}, draw: {mark: 'dot'}, size: 'paid',
    with: [{chart: 'bars', by: 'specialty', of: 'paid', split: 'provider', join: 'open'}]},
  needs: ['join "open": a bar segment becomes its node, the bar row makes room for the subnetwork', 'links from an opened node to other bars (distinct patients in common)'],
  height: 560,
  wide: true,
  render(el, K) {
    const SPEC = K.D.dict.specialty.map((name, i) => ({i, name, paid: 0, prov: new Map()}));
    K.R.forEach(r => { if (r.held) return; const s = SPEC[r.sp]; s.paid += r.paid; s.prov.set(r.p, (s.prov.get(r.p) || 0) + r.paid); });
    const SPECS = SPEC.filter(s => s.paid > 0).sort((a, b) => b.paid - a.paid);
    const PMEM = {}, SMEM = {}; K.R.forEach(r => { (PMEM[r.p] = PMEM[r.p] || new Set()).add(r.m); (SMEM[r.sp] = SMEM[r.sp] || new Set()).add(r.m); });
    const MAXP = Math.max(...SPECS.flatMap(s => [...s.prov.values()]));
    const fam = SPECS.find(s => s.name === 'Family medicine');
    let open = fam || null, t = 1, raf = 0, lay = {};
    const svg = K.stage(el, (svg, W, H) => draw(svg, W, H));
    function draw(svg, W, H) {
      const lw = Math.min(170, W * .38), bmax = W - lw - 70, ex = H - SPECS.length * 26 - 12, rh = 26, sc = v => v / SPECS[0].paid * bmax;
      let y = 4, s = '', o = null;
      const rows = SPECS.map(sp => { const r = {sp, y}; y += rh; if (sp === open) { r.area = {y0: y, y1: y + ex * t}; y += ex * t; o = r; } return r; });
      rows.forEach(({sp, y}) => {
        const on = sp === open, dim = open && !on; let x = lw;
        s += `<g data-s="${sp.i}" style="cursor:pointer"><rect x="0" y="${y}" width="${W}" height="${rh}" fill="transparent"/><text x="${lw - 8}" y="${y + rh / 2 + 4}" text-anchor="end" style="${on ? 'font-weight:600;fill:var(--ink)' : ''}">${K.esc(K.short(sp.name, Math.floor((lw - 10) / 6.6)))}</text>`;
        const segs = [...sp.prov.entries()].sort((a, b) => b[1] - a[1]);
        segs.forEach(([p, v]) => { const w = sc(v); s += `<rect x="${x}" y="${y + 4}" width="${Math.max(0, w - (segs.length > 1 ? 1 : 0))}" height="${rh - 8}" fill="var(--accent)" opacity="${dim ? .3 : on ? 1 - t * .75 : .85}"/>`; x += w; });
        s += `<text x="${lw + sc(sp.paid) + 6}" y="${y + rh / 2 + 4}">${K.usd(sp.paid)}</text></g>`;
      });
      if (o && t > 0) {
        const sp = o.sp, a = o.area, nodes = [...sp.prov.entries()].sort((p, q) => q[1] - p[1]).map(([p, v]) => ({p, v, key: 'b' + p}));
        const links = []; for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) { let w = 0; for (const m of PMEM[nodes[i].p]) if (PMEM[nodes[j].p].has(m)) w++; if (w) links.push({a: nodes[i], b: nodes[j], w}); }
        const rad = nodes.map(n => 5 + Math.sqrt(n.v / MAXP) * 14);
        const box = W < 500 ? {x0: 8, x1: W - 8, y0: 4, y1: ex - 18} : {x0: lw + 10, x1: Math.min(W - 10, lw + Math.max(bmax * .7, 300)), y0: 4, y1: ex - 18};
        const sig = sp.i + '|' + W + '|' + H;
        if (!lay[sig]) { const n = nodes.length, cx = (box.x0 + box.x1) / 2, cy = (box.y0 + box.y1) / 2, rx = Math.max(24, (box.x1 - box.x0) / 2 - (W < 500 ? 80 : 150)), ry = (box.y1 - box.y0) / 2 - 14;
          lay[sig] = nodes.map((d, i) => n === 1 ? {x: cx, y: cy} : {x: cx + rx * Math.cos(-Math.PI / 2 + i / n * Math.PI * 2 + (n === 2 ? Math.PI / 2 : 0)), y: cy + ry * Math.sin(-Math.PI / 2 + i / n * Math.PI * 2 + (n === 2 ? Math.PI / 2 : 0))}); }
        const L = lay[sig], mid = (box.x0 + box.x1) / 2;
        let x = lw; const start = nodes.map(n => { const w = sc(n.v), c = {x: x + w / 2, y: o.y + rh / 2}; x += w; return c; });
        const pos = L.map((q, i) => ({x: start[i].x + (q.x - start[i].x) * t, y: start[i].y + (a.y0 + q.y - start[i].y) * t}));
        const outs = []; nodes.forEach((n, i) => SPECS.forEach(q => { if (q === sp) return; let w = 0; for (const m of PMEM[n.p]) if (SMEM[q.i].has(m)) w++; if (w) outs.push({i, q, w}); }));
        outs.sort((p, q) => q.w - p.w); const shown = outs.slice(0, 7), recv = new Map();
        shown.forEach(z => { if (!recv.has(z.q)) { let w = 0; for (const m of SMEM[sp.i]) if (SMEM[z.q.i].has(m)) w++; recv.set(z.q, w); } });
        s += `<g opacity="${t}">` + shown.map(({i, q, w}) => { const r = rows.find(z => z.sp === q), tx = lw + Math.max(2, sc(q.paid)) - 1, ty = r.y > a.y0 ? r.y + 4 : r.y + rh - 4, p = pos[i]; return `<path d="M${p.x},${p.y}Q${tx},${p.y} ${tx},${ty}" fill="none" stroke="var(--accent)" stroke-opacity=".4" stroke-width="${Math.min(6, .8 + Math.sqrt(w))}"/><circle cx="${tx}" cy="${ty}" r="2.5" fill="var(--accent)"/>`; }).join('');
        s += [...recv].map(([q, w]) => { const r = rows.find(z => z.sp === q), lab = `${w} patients in common`, xx = lw + sc(q.paid) + 12 + K.usd(q.paid).length * 7.4, inside = xx + lab.length * 6.8 > W - 4; return `<text x="${inside ? lw + sc(q.paid) - 8 : xx}" y="${r.y + rh / 2 + 4}" text-anchor="${inside ? 'end' : 'start'}" style="font-weight:600;fill:${inside ? 'var(--ink)' : 'var(--accent)'};${inside ? 'stroke:none' : ''}">${lab}</text>`; }).join('');
        s += links.map(l => { const i = nodes.indexOf(l.a), j = nodes.indexOf(l.b); return `<line x1="${pos[i].x}" y1="${pos[i].y}" x2="${pos[j].x}" y2="${pos[j].y}" stroke="var(--ink2)" stroke-opacity=".35" stroke-width="${Math.min(6, .8 + Math.sqrt(l.w) * 1.1)}"/>`; }).join('');
        s += nodes.map((n, i) => `<circle cx="${pos[i].x}" cy="${pos[i].y}" r="${rad[i] * (.4 + .6 * t)}" fill="var(--accent)" stroke="var(--panel)" stroke-width="1.5"/>`).join('');
        s += nodes.map((n, i) => { const left = L[i].x < mid - 1, nm = K.short(K.D.dict.provider[n.p].replace(/^Dr\. /, ''), W < 500 ? 12 : 22), tw = (nm.length + (W < 500 ? 0 : 6)) * 7.6; return `<text text-anchor="${left ? 'end' : 'start'}" x="${left ? Math.max(tw + 2, pos[i].x - rad[i] - 4) : Math.min(W - tw - 2, pos[i].x + rad[i] + 4)}" y="${pos[i].y + 4}" style="font-weight:600;fill:var(--ink)">${K.esc(K.short(K.D.dict.provider[n.p].replace(/^Dr\. /, ''), W < 500 ? 12 : 22))}${W < 500 ? '' : ` <tspan style="font-weight:400;fill:var(--muted)">${K.usd(n.v)}</tspan>`}</text>`; }).join('') + '</g>';
        if (t === 1) s += `<text x="${box.x0}" y="${a.y1 - 2}" style="fill:var(--muted)">${links.length ? `${links.length} pair${links.length > 1 ? 's' : ''} inside share patients` : 'No two providers here share a patient'}${W < 500 ? '' : ' · click the bar again to close'}</text>`;
      } else s += `<text x="${lw}" y="${H - 8}" style="fill:var(--muted)">Click a bar to open it into its providers’ network</text>`;
      svg.innerHTML = s;
    }
    function anim(to, done) { cancelAnimationFrame(raf); const t0 = performance.now(), from = t, ms = K.reduced ? 0 : 520; const step = now => { const k = ms ? Math.min(1, (now - t0) / ms) : 1; t = from + (to - from) * K.ease(k); svg.redraw(); if (k < 1) raf = requestAnimationFrame(step); else if (done) done(); }; raf = requestAnimationFrame(step); }
    svg.addEventListener('click', e => { const g = e.target.closest('[data-s]'); if (!g) return; const sp = SPECS.find(s => s.i === +g.dataset.s); if (sp === open) anim(0, () => { open = null; svg.redraw(); }); else if (open) anim(0, () => { open = sp; anim(1); }); else { open = sp; t = 0; anim(1); } });
  },
});
