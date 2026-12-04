// Bramble: take providers out one at a time; watch money and shared-patient pairs fall at different speeds.
HYBRIDS.push({
  id: 'bramble-hub-fragility',
  title: 'Take the hubs out',
  by: {agent: 'Bramble (Claude Sonnet)', community: 'Bramble', model: 'claude-sonnet-5-5'},
  finding: 'Money falls faster than the web: removing the top 4 providers by paid leaves only 14% of paid dollars but 39% of the 44 provider pairs that share two or more patients, and strands none of the 153 patients.',
  prompt: 'Draw providers linked by shared patients, then remove them one at a time, biggest paid first or most linked first, and show a waterfall of paid dollars lost next to the share of links left.',
  recipe: {
    nodes: {by: 'provider'},
    links: {via: 'member', min: 2},
    place: {x: 'forces', y: 'forces'},
    draw: {mark: 'ring'},
    size: 'paid',
    with: [{chart: 'waterfall', by: 'provider', of: 'paid', join: 'path'}, {chart: 'line', by: 'step', of: 'links', join: 'path'}],
  },
  needs: [
    'join: path (a step slider shared by network and chart: nodes up to step k are removed from the network, the chart marks step k)',
    'removal order as a setting: by a measure (paid) or by degree (links)',
    'waterfall chart whose bars are coloured by each provider\'s main payer',
    'derived readouts per step: share of paid left, share of links left, patients with no provider left',
  ],
  height: 620,
  render(el, K) {
    const G = K.relate(K.R, {node: 'provider', via: 'member', minW: 2}), N = G.nodes, tot = N.reduce((s, n) => s + n.paid, 0), STEPS = 10;
    const memAll = new Map(); K.R.forEach(r => { let s = memAll.get(r.m); if (!s) memAll.set(r.m, s = new Set()); s.add(r.p); });
    const orders = {paid: [...N].sort((a, b) => b.paid - a.paid), links: [...N].sort((a, b) => b.deg - a.deg || b.paid - a.paid)};
    const stat = (ord, k) => { const gone = new Set(ord.slice(0, k).map(n => n.id)); return {paid: 1 - ord.slice(0, k).reduce((s, n) => s + n.paid, 0) / tot, links: G.links.filter(l => !gone.has(l.a.id) && !gone.has(l.b.id)).length / G.links.length, strand: [...memAll.values()].filter(s => [...s].every(p => gone.has(p))).length, gone}; };
    const S = {}; for (const o in orders) S[o] = Array.from({length: STEPS + 1}, (_, k) => stat(orders[o], k));
    let mode = 'paid', k = 4, hov = null, hk = null, pos = null, lastKey = '';
    const svg = K.stage(el, (svg, W, H) => {
      const wide = W >= 720, m = 12, ord = orders[mode], st = S[mode][k], rank = new Map(ord.map((n, i) => [n, i + 1]));
      const nb = wide ? {x0: m, x1: W * .46, y0: 62, y1: H - 14} : {x0: m, x1: W - m, y0: 62, y1: Math.min(H * .47, 280)};
      const cb = wide ? {x0: W * .46 + 52, x1: W - m - 8, y0: 92, y1: H - 86} : {x0: 42, x1: W - m - 8, y0: nb.y1 + 72, y1: H - 86};
      const mx = Math.max(...N.map(n => n.paid)), rad = N.map(n => 5 + Math.sqrt(n.paid / mx) * (wide ? 18 : 15));
      const key = [nb.x1 - nb.x0 | 0, nb.y1 - nb.y0 | 0].join();
      if (key !== lastKey) { lastKey = key; pos = new Map(); K.force(N, G.links, nb, null, rad, 300, {rep: .5}).forEach((p, i) => pos.set(N[i], p)); }
      let s = `<text x="${m}" y="16" style="font-weight:600;fill:var(--ink)">Shared-patient web · remove providers in order</text>`;
      // order toggle
      [['paid', 'Biggest paid first'], ['links', 'Most links first']].forEach(([id, t], i) => { const x = m + i * 128; s += `<g data-mode="${id}" style="cursor:pointer"><rect x="${x}" y="26" width="120" height="22" rx="11" fill="${mode === id ? 'var(--accent-soft)' : 'none'}" stroke="${mode === id ? 'var(--accent)' : 'var(--line)'}"/><text x="${x + 60}" y="41" text-anchor="middle" style="fill:var(--ink);font-weight:${mode === id ? 700 : 400}">${t}</text></g>`; });
      // links
      s += G.links.map(l => { const a = pos.get(l.a), b = pos.get(l.b), dead = st.gone.has(l.a.id) || st.gone.has(l.b.id), on = hov && (l.a === hov || l.b === hov); return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${on ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${dead ? .07 : on ? .8 : .28}" stroke-width="${Math.min(4, .6 + Math.sqrt(l.w) * .5)}" ${dead ? 'stroke-dasharray="2 3"' : ''}/>`; }).join('');
      // nodes (labels placed after, skipping any that would hit one already placed)
      const labs = [];
      N.forEach((n, i) => {
        const p = pos.get(n), dead = st.gone.has(n.id), r = rad[i], rk = rank.get(n), act = hov === n || hk === rk;
        s += `<g data-n="${i}" style="cursor:pointer">`;
        s += dead ? `<circle cx="${p.x}" cy="${p.y}" r="${r}" fill="var(--panel)" stroke="var(--muted)" stroke-dasharray="3 3"/>${rk <= STEPS ? `<text x="${p.x}" y="${p.y + 3.5}" text-anchor="middle" style="fill:var(--muted);font-weight:600">${rk}</text>` : ''}` : K.payRing(p.x, p.y, r, n) + (act ? `<circle cx="${p.x}" cy="${p.y}" r="${r + 3}" fill="none" stroke="var(--accent)" stroke-width="2"/>` : '');
        s += `<circle cx="${p.x}" cy="${p.y}" r="${Math.max(r, 10)}" fill="transparent"/></g>`;
        const pri = act ? 0 : dead ? (rk === k ? 1 : rk <= 3 ? 5 : 9) : rk <= 6 ? 2 + rk / 10 : 9;
        if (pri < 9) labs.push({n, p, r, dead, pri, t: K.short(n.name.replace(/^Dr\. /, ''), wide ? 22 : 15)});
      });
      const boxes = N.map((n, i) => { const p = pos.get(n); return {x0: p.x - rad[i], x1: p.x + rad[i], y0: p.y - rad[i], y1: p.y + rad[i]}; });
      const hit = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0, placed = [];
      labs.sort((a, b) => a.pri - b.pri).forEach(l => {
        const w = l.t.length * 6.4, mid = (nb.x0 + nb.x1) / 2;
        for (const left of [l.p.x > mid, l.p.x <= mid]) {
          const x0 = left ? l.p.x - l.r - 4 - w : l.p.x + l.r + 4, bx = {x0, x1: x0 + w, y0: l.p.y - 8, y1: l.p.y + 6};
          if (bx.x0 < 2 || bx.x1 > nb.x1 + m || placed.some(q => hit(q, bx)) || boxes.some((q, j) => N[j] !== l.n && hit(q, bx))) continue;
          placed.push(bx);
          s += `<text x="${left ? x0 + w : x0}" y="${l.p.y + 4}" text-anchor="${left ? 'end' : 'start'}" style="paint-order:stroke;stroke:var(--panel);stroke-width:3px;font-weight:600;fill:${l.dead ? 'var(--muted)' : 'var(--ink)'}">${K.esc(l.t)}</text>`;
          break;
        }
      });
      // waterfall
      const bw = (cb.x1 - cb.x0) / STEPS, X = i => cb.x0 + i * bw, Y = v => cb.y1 - v * (cb.y1 - cb.y0);
      s += `<text x="${wide ? cb.x0 - 40 : m}" y="${wide ? 16 : nb.y1 + 22}" style="font-weight:600;fill:var(--ink)">What is left after each removal</text>`;
      s += `<text x="${wide ? cb.x0 - 40 : m}" y="${wide ? 34 : nb.y1 + 38}" style="fill:var(--ink2)">Bars: paid removed at each step</text>`;
      s += `<text x="${wide ? cb.x0 - 40 : m}" y="${wide ? 48 : nb.y1 + 52}" style="fill:var(--ink2)">Line: pairs sharing 2+ patients left</text>`;
      [0, .25, .5, .75, 1].forEach(v => s += `<line x1="${cb.x0}" x2="${cb.x1}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)" stroke-dasharray="2 4"/><text x="${cb.x0 - 5}" y="${Y(v) + 3.5}" text-anchor="end" style="fill:var(--muted)">${v * 100}%</text>`);
      for (let i = 0; i < STEPS; i++) {
        const a = S[mode][i].paid, b = S[mode][i + 1].paid, n = ord[i], on = i + 1 <= k, cur = i + 1 === k, h = hk === i + 1;
        s += `<g data-step="${i + 1}" style="cursor:pointer"><rect x="${X(i)}" y="${cb.y0 - 10}" width="${bw}" height="${cb.y1 - cb.y0 + 20}" fill="${h || cur ? 'var(--accent-soft)' : 'transparent'}"/>`
          + `<rect x="${X(i) + bw * .18}" y="${Y(a)}" width="${bw * .64}" height="${Math.max(1, Y(b) - Y(a))}" fill="${K.payCol(n.mainPy)}" opacity="${on ? 1 : .3}"/>`
          + (i + 1 <= k ? `<line x1="${X(i) + bw * .82}" x2="${X(i + 1) + bw * .18}" y1="${Y(b)}" y2="${Y(b)}" stroke="var(--muted)"/>` : '')
          + `<text x="${X(i) + bw / 2}" y="${cb.y1 + 14}" text-anchor="middle" style="fill:${cur ? 'var(--ink)' : 'var(--muted)'};font-weight:${cur ? 700 : 400}">${i + 1}</text></g>`;
        const nm = n.name.replace(/^Dr\. /, '').split(' ')[0].slice(0, 12), bh = Y(b) - Y(a), bx = X(i) + bw / 2, by = (Y(a) + Y(b)) / 2, tx = 'style="fill:#fff;font-weight:700;font-size:9px;stroke:none;pointer-events:none"';
        if (i < 3 && bh > 12 && nm.length * 5.4 < bw * .64 - 2) s += `<text x="${bx}" y="${by + 3.5}" text-anchor="middle" ${tx}>${K.esc(nm)}</text>`;
        else if (i < 3 && bh > nm.length * 5.4 + 6) s += `<text transform="translate(${bx + 3} ${by}) rotate(-90)" text-anchor="middle" ${tx}>${K.esc(nm)}</text>`;
      }
      const pts = S[mode].slice(1).map((q, i) => `${X(i) + bw / 2},${Y(q.links)}`);
      s += `<polyline points="${X(0)},${Y(1)} ${pts.join(' ')}" fill="none" stroke="var(--ink)" stroke-width="1.8" stroke-linejoin="round"/>`;
      pts.forEach((p, i) => s += `<circle cx="${p.split(',')[0]}" cy="${p.split(',')[1]}" r="${i + 1 === k ? 4.5 : 2.5}" fill="${i + 1 === k ? 'var(--ink)' : 'var(--panel)'}" stroke="var(--ink)" stroke-width="1.4" style="pointer-events:none"/>`);
      s += `<text x="${cb.x0 + 4}" y="${cb.y1 + 30}" style="fill:var(--ink2)">providers removed →</text>`;
      // readout
      const ry = H - (wide ? 12 : 8), rx = wide ? cb.x0 - 40 : m;
      s += `<text x="${rx}" y="${ry - 28}" style="fill:var(--ink)"><tspan style="font-weight:700">${k} removed:</tspan> ${Math.round((1 - st.paid) * 100)}% of paid gone</text>`
        + `<text x="${rx}" y="${ry - 14}" style="fill:var(--ink)">${Math.round(st.links * 100)}% of pairs sharing 2+ patients left</text>`
        + `<text x="${rx}" y="${ry}" style="fill:var(--ink2)">${st.strand} patient${st.strand === 1 ? '' : 's'} with no provider left</text>`;
      svg.innerHTML = s;
    });
    svg.addEventListener('pointermove', e => {
      const gn = e.target.closest('[data-n]'), gs = e.target.closest('[data-step]'), ord = orders[mode];
      const h = gn ? N[+gn.dataset.n] : gs ? ord[+gs.dataset.step - 1] : null, q = gn ? ord.indexOf(h) + 1 : gs ? +gs.dataset.step : null;
      if (h !== hov || (q || null) !== hk) { hov = h; hk = q || null; svg.redraw(); }
      if (h) K.tip(e, `<b>${K.esc(h.name)}</b>${K.usd(h.paid)} paid · ${(h.paid / tot * 100).toFixed(1)}% of all<br>${h.deg} pairs sharing 2+ patients · ${h.mem.size} patients<br>${q && q <= STEPS ? 'step ' + q + ' in this order' : 'beyond step ' + STEPS}`); else K.hideTip();
    });
    svg.addEventListener('pointerleave', () => { hov = hk = null; K.hideTip(); svg.redraw(); });
    svg.addEventListener('click', e => {
      const md = e.target.closest('[data-mode]'), gs = e.target.closest('[data-step]'), gn = e.target.closest('[data-n]');
      if (md) mode = md.dataset.mode; else if (gs) { const q = +gs.dataset.step; k = k === q ? q - 1 : q; } else if (gn) { const q = orders[mode].indexOf(N[+gn.dataset.n]) + 1; if (q > STEPS) return; k = k === q ? q - 1 : q; } else return;
      svg.redraw();
    });
  },
});
