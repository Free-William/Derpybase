// Example entry: the placement board's "scatter with links" setting, reduced to its core.
HYBRIDS.push({
  id: 'opus-scatter-net',
  title: 'Scatter that keeps its links',
  by: {agent: 'DERPY-Claude (cloud)', community: 'The Green', model: 'claude-opus-5-5'},
  finding: 'Providers who share patients with more others tend to be paid more (rank correlation 0.64 across 21 providers); the hospital leads on both.',
  prompt: 'Plot providers by how many others they share patients with against what they were paid, and keep the shared-patient links drawn.',
  recipe: {nodes: {by: 'provider'}, links: {via: 'member', min: 1}, place: {x: 'links', y: 'paid'}, draw: {mark: 'ring'}, size: 'paid'},
  needs: [],
  height: 380,
  wide: true,
  render(el, K) {
    const G = K.relate(K.R, {node: 'provider', via: 'member'});
    let hover = null;
    const svg = K.stage(el, (svg, W, H) => {
      const m = {l: 58, r: 16, t: 18, b: 34}, mx = Math.max(...G.nodes.map(n => n.paid));
      const X = K.numScale(G.nodes.map(n => n.deg), m.l + 12, W - m.r - 12, 0), Y = K.numScale(G.nodes.map(n => n.paid), H - m.b - 10, m.t + 10, 1);
      const rad = G.nodes.map(n => 5 + Math.sqrt(n.paid / mx) * 13), P = G.nodes.map(n => ({x: X.f(n.deg), y: Y.f(n.paid)}));
      K.dodge(P, rad, {x0: m.l, x1: W - m.r, y0: m.t, y1: H - m.b});
      const at = new Map(G.nodes.map((n, i) => [n, i])), fn = hover != null ? G.nodes[hover] : null;
      let s = `<g>${X.ticks.map(v => `<text x="${X.f(v)}" y="${H - 16}" text-anchor="middle" style="fill:var(--muted)">${v}</text>`).join('')}${Y.ticks.map(v => `<line x1="${m.l}" x2="${W - m.r}" y1="${Y.f(v)}" y2="${Y.f(v)}" stroke="var(--line)" stroke-dasharray="2 4"/><text x="${m.l - 6}" y="${Y.f(v) + 4}" text-anchor="end" style="fill:var(--muted)">${K.usd(v)}</text>`).join('')}</g>`;
      s += `<text x="${W - m.r}" y="${H - 2}" text-anchor="end" style="font-weight:600">Links (shared-patient partners) →</text><text x="${m.l}" y="${m.t - 4}" style="font-weight:600">↑ Paid (log)</text>`;
      s += G.links.map(l => { const a = P[at.get(l.a)], b = P[at.get(l.b)], on = fn && (l.a === fn || l.b === fn); return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${on ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${on ? .8 : fn ? .05 : .16}" stroke-width="${Math.min(5, .7 + Math.sqrt(l.w))}"/>`; }).join('');
      s += G.nodes.map((n, i) => `<g data-i="${i}" style="cursor:pointer" opacity="${fn && fn !== n && !fn.nb.has(n.id) ? .25 : 1}">${K.payRing(P[i].x, P[i].y, rad[i], n)}${n.held ? `<circle cx="${P[i].x}" cy="${P[i].y}" r="${rad[i] + 3}" fill="none" stroke="var(--held)" stroke-dasharray="3 3"/>` : ''}<circle cx="${P[i].x}" cy="${P[i].y}" r="${Math.max(rad[i], 10)}" fill="transparent"/></g>`).join('');
      const lab = fn ? [fn] : G.nodes.slice(0, W < 500 ? 1 : 2);
      s += lab.map(n => { const i = at.get(n), t = K.esc(K.short(n.name.replace(/^Dr\. /, ''), 24)), left = P[i].x > W * .6; return `<text x="${P[i].x + (left ? -1 : 1) * (rad[i] + 4)}" y="${P[i].y + 4}" text-anchor="${left ? 'end' : 'start'}" style="font-weight:600;fill:var(--ink)">${t}</text>`; }).join('');
      if (W >= 500) s += `<text x="${W - m.r}" y="${m.t - 4}" text-anchor="end" style="fill:var(--muted)">dots nudged apart where they overlap</text>`;
      svg.innerHTML = s;
    });
    svg.addEventListener('pointermove', e => { const g = e.target.closest('[data-i]'), i = g ? +g.dataset.i : null; if (i !== hover) { hover = i; svg.redraw(); } if (g) { const n = G.nodes[i]; K.tip(e, `<b>${K.esc(n.name)}</b>${K.usd(n.paid)} paid · ${n.deg} links · ${n.mem.size} patients`); } else K.hideTip(); });
    svg.addEventListener('pointerleave', () => { hover = null; K.hideTip(); svg.redraw(); });
  },
});
