// Reference entry for the v2 contract: every slot is read from the recipe, so a piece change redraws it.
HYBRIDS.push({
  id: 'opus-scatter-net',
  title: 'Scatter that keeps its links',
  by: {agent: 'DERPY-Claude (cloud)', community: 'The Green', model: 'claude-opus-5-5'},
  finding: 'Providers who share patients with more others tend to be paid more (rank correlation 0.64 across 21 providers); the hospital leads on both.',
  prompt: 'Plot doctors by how many others they have shared patients with against how much they were paid, and keep the links between them drawn.',
  words: ['scatter', 'plot', 'against', 'axis', 'axes', 'keep the links', 'correlation'],
  recipe: {nodes: {by: 'provider'}, links: {via: 'member', min: 1}, place: {x: 'links', y: 'paid'}, draw: {mark: 'ring'}, size: 'paid'},
  slots: [
    {path: 'nodes.by', label: 'Nodes', options: ['provider', 'practice', 'specialty', 'dx', 'chapter']},
    {path: 'links.via', label: 'Linked by', options: ['member', 'dx', 'provider', 'payer']},
    {path: 'links.min', label: 'At least', options: [1, 2, 3, 5]},
    {path: 'place.x', label: 'Across', options: ['links', 'paid', 'patients', 'claims', 'avg']},
    {path: 'place.y', label: 'Up', options: ['paid', 'patients', 'claims', 'avg', 'links']},
    {path: 'draw.mark', label: 'Drawn as', options: ['ring', 'dot']},
  ],
  fits(r, K) {
    if (r.nodes.by === r.links.via) return {why: `${K.label(r.nodes.by)} can't be linked by themselves.`, fix: {path: 'links.via', value: 'member'}};
    if (r.place.x === r.place.y) return {why: 'Across and up are the same measure, so every dot sits on one diagonal.', fix: {path: 'place.y', value: r.place.x === 'paid' ? 'links' : 'paid'}};
    const graph = (x, v, m) => K.relate(K.R, {node: x.nodes.by, via: v, minW: m}), min = r.links.min || 1;
    if (!graph(r, r.links.via, min).links.length) {
      const N = K.KEYS[r.nodes.by], V = K.KEYS[r.links.via], why = min > 1 ? `No two ${N.many} share ${min} or more ${V.many}, so the scatter would have no links to keep.` : `No two ${N.many} share a ${V.one} (each ${V.one} belongs to only one ${N.one}), so the scatter would have no links to keep.`;
      const tries = [[['links.via', 'member']], [['links.via', 'member'], ['links.min', 1]], [['links.min', 1]]].filter(t => t.some(([p, v]) => K.get(r, p) !== v));
      const apply = t => t.reduce((q, [p, v]) => K.set(q, p, v), r), ok = tries.find(t => { const q = apply(t); return graph(q, q.links.via, q.links.min || 1).links.length; }) || tries[0];
      return ok.length === 1 ? {why, fix: {path: ok[0][0], value: ok[0][1]}} : {why, label: 'Link by shared patients instead', fix: {set: ok.map(([path, value]) => ({path, value}))}};
    }
    return null;
  },
  needs: [],
  height: 400,
  wide: true,
  render(el, K, recipe) {
    const r = recipe || this.recipe, MX = K.MEAS[r.place.x], MY = K.MEAS[r.place.y], N = K.KEYS[r.nodes.by];
    const G = K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW: r.links.min || 1});
    const rk = v => { const o = v.map((x, i) => [x, i]).sort((a, b) => a[0] - b[0]), out = new Array(v.length); let i = 0; while (i < o.length) { let j = i; while (j + 1 < o.length && o[j + 1][0] === o[i][0]) j++; for (let k = i; k <= j; k++) out[o[k][1]] = (i + j) / 2; i = j + 1; } return out; };
    const rho = (() => { const a = rk(G.nodes.map(MX.f)), b = rk(G.nodes.map(MY.f)), n = a.length, m = (n - 1) / 2; let p = 0, x = 0, y = 0; for (let i = 0; i < n; i++) { p += (a[i] - m) * (b[i] - m); x += (a[i] - m) ** 2; y += (b[i] - m) ** 2; } return x && y ? p / Math.sqrt(x * y) : null; })();
    const big = G.nodes.length > 25;
    let hover = null;
    const svg = K.stage(el, (svg, W, H) => {
      const m = {l: 58, r: 16, t: 40, b: 34}, mx = Math.max(1, ...G.nodes.map(n => n.paid));
      const X = K.numScale(G.nodes.map(MX.f), m.l + 12, W - m.r - 12, MX.log), Y = K.numScale(G.nodes.map(MY.f), H - m.b - 10, m.t + 10, MY.log);
      const rad = G.nodes.map(n => (big ? 3 : 5) + Math.sqrt(n.paid / mx) * (big ? 9 : 13)), P = G.nodes.map(n => ({x: X.f(MX.f(n)), y: Y.f(MY.f(n))}));
      K.dodge(P, rad, {x0: m.l, x1: W - m.r, y0: m.t, y1: H - m.b});
      const at = new Map(G.nodes.map((n, i) => [n, i])), fn = hover != null ? G.nodes[hover] : null;
      let s = `<text x="${m.l}" y="14" style="fill:var(--ink);font-weight:600">${G.nodes.length} ${K.esc(N.many)}, ${G.links.length} links · rank correlation ${rho == null ? 'n/a' : rho.toFixed(2)}</text>`;
      s += `<g>${(W < 500 ? X.ticks.filter((v, i) => i % 2 === 0) : X.ticks).map(v => `<text x="${X.f(v)}" y="${H - 16}" text-anchor="middle" style="fill:var(--muted)">${MX.fmt(v)}</text>`).join('')}${Y.ticks.map(v => `<line x1="${m.l}" x2="${W - m.r}" y1="${Y.f(v)}" y2="${Y.f(v)}" stroke="var(--line)" stroke-dasharray="2 4"/><text x="${m.l - 6}" y="${Y.f(v) + 4}" text-anchor="end" style="fill:var(--muted)">${MY.fmt(v)}</text>`).join('')}</g>`;
      s += `<text x="${W - m.r}" y="${H - 2}" text-anchor="end" style="font-weight:600">${K.esc(MX.label)}${MX.log ? ' (log)' : ''} →</text><text x="${m.l}" y="${m.t - 8}" style="font-weight:600">↑ ${K.esc(MY.label)}${MY.log ? ' (log)' : ''}</text>`;
      if (W >= 500) s += `<text x="${W - m.r}" y="${m.t - 8}" text-anchor="end" style="fill:var(--muted)">dots nudged apart where they overlap</text>`;
      s += G.links.map(l => { const a = P[at.get(l.a)], b = P[at.get(l.b)], on = fn && (l.a === fn || l.b === fn); return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${on ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${on ? .8 : fn ? .04 : G.links.length > 200 ? .06 : .16}" stroke-width="${Math.min(5, .7 + Math.sqrt(l.w))}"/>`; }).join('');
      s += G.nodes.map((n, i) => `<g data-i="${i}" style="cursor:pointer" opacity="${fn && fn !== n && !fn.nb.has(n.id) ? .25 : 1}">${r.draw.mark === 'dot' ? `<circle cx="${P[i].x}" cy="${P[i].y}" r="${rad[i]}" fill="${K.payCol(n.mainPy)}" stroke="var(--panel)"/>` : K.payRing(P[i].x, P[i].y, rad[i], n)}${n.held ? `<circle cx="${P[i].x}" cy="${P[i].y}" r="${rad[i] + 3}" fill="none" stroke="var(--held)" stroke-dasharray="3 3"/>` : ''}<circle cx="${P[i].x}" cy="${P[i].y}" r="${Math.max(rad[i], 10)}" fill="transparent"/></g>`).join('');
      // labels: the biggest few (or the hovered one). Each takes the first free spot (right, left, above, below);
      // one that would sit on another label or on a dot is dropped, and fewer are tried when the chart is narrow.
      const cand = fn ? [fn] : G.nodes.slice(0, W < 500 ? 1 : 2), boxes = [], dots = G.nodes.map((n, i) => ({x0: P[i].x - rad[i] - (n.held ? 4 : 1), x1: P[i].x + rad[i] + (n.held ? 4 : 1), y0: P[i].y - rad[i] - (n.held ? 4 : 1), y1: P[i].y + rad[i] + (n.held ? 4 : 1)}));
      const hit = (a, c) => a.x0 < c.x1 && c.x0 < a.x1 && a.y0 < c.y1 && c.y0 < a.y1;
      s += cand.map(n => {
        const i = at.get(n), t = K.short(n.name.replace(/^Dr\. /, ''), W < 500 ? 16 : 24), w = t.length * 6.9 + 2, rr = rad[i] + 4, p = P[i];
        const spots = [['start', p.x + rr, p.y + 4], ['end', p.x - rr, p.y + 4], ['middle', p.x, p.y - rr - 3], ['middle', p.x, p.y + rr + 11]];
        const box = ([a, x, y]) => { const x0 = a === 'middle' ? x - w / 2 : a === 'start' ? x : x - w; return {x0, x1: x0 + w, y0: y - 12, y1: y + 4}; };
        const free = sp => { const q = box(sp); return q.x0 >= 2 && q.x1 <= W - 2 && q.y0 >= m.t - 4 && q.y1 <= H - m.b + 4 && !boxes.some(o => hit(q, o)) && !dots.some((o, j) => j !== i && hit(q, o)); };
        const sp = spots.find(free) || (fn ? spots[0] : null); if (!sp) return '';
        boxes.push(box(sp));
        return `<text x="${sp[1]}" y="${sp[2]}" text-anchor="${sp[0]}" style="font-weight:600;fill:var(--ink);paint-order:stroke;stroke:var(--panel);stroke-width:3px">${K.esc(t)}</text>`;
      }).join('');
      K.mount(svg, s);
    });
    svg.addEventListener('pointermove', e => { const g = e.target.closest('[data-i]'), i = g ? +g.dataset.i : null; if (i !== hover) { hover = i; svg.redraw(); } if (g) { const n = G.nodes[i]; K.tip(e, `<b>${K.esc(n.name)}</b>${K.usd(n.paid)} paid · ${n.deg} links · ${n.mem.size} patients`); } else K.hideTip(); });
    svg.addEventListener('pointerleave', () => { hover = null; K.hideTip(); svg.redraw(); });
  },
});
