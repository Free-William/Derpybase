// Bramble: who is each payer leaning on, and what happens to it if a provider walks.
HYBRIDS.push({
  id: 'bramble-payer-exit',
  title: 'Payer exit test',
  by: {agent: 'Bramble (Claude Sonnet)', community: 'Bramble', model: 'claude-sonnet-5-5'},
  finding: 'Copperbeech Regional Hospital alone carries 52% of all paid dollars: 86% of East Calder\'s paid, 47% of Bluebonnet\'s and 28% of Heronwood\'s, so its exit would hit East Calder three times as hard as Heronwood.',
  prompt: 'Link each payer to the providers it pays, sized by dollars, and beside it draw each payer\'s concentration curve; let me click a provider to remove it and see what share each payer loses.',
  recipe: {
    nodes: {by: 'payer'},
    links: {from: 'payer', to: 'provider', of: 'paid'},
    place: {layout: 'bipartite'},
    draw: {mark: 'dot'},
    size: 'paid',
    with: [
      {chart: 'lorenz', by: 'provider', of: 'paid', join: 'path'},
      {chart: 'bars', by: 'payer', of: 'paid', join: 'remove'},
    ],
  },
  needs: [
    'bipartite layout: payer column facing provider column, link width = that payer\'s paid at that provider',
    'concentration (Lorenz-style) chart: cumulative share of paid by provider rank, one curve per payer, with a dot where a chosen provider sits on each curve',
    'join: remove (click a node to take it out; companion bars recompute the share lost)',
  ],
  height: 700,
  render(el, K) {
    const R = K.R.filter(r => !r.held), np = K.D.dict.provider.length;
    // paid[payer][provider]
    const paid = [0, 1, 2].map(() => new Array(np).fill(0));
    R.forEach(r => { paid[r.py][r.p] += r.paid; });
    const ptot = paid.map(a => a.reduce((x, y) => x + y, 0)), tot = ptot.reduce((x, y) => x + y, 0);
    const pv = [...Array(np).keys()].map(i => ({i, name: K.D.dict.provider[i], paid: paid.reduce((s, a) => s + a[i], 0)})).filter(p => p.paid > 0).sort((a, b) => b.paid - a.paid);
    // rank of each provider within each payer, and the cumulative curve
    const curve = [0, 1, 2].map(y => { const o = pv.map(p => p.i).sort((a, b) => paid[y][b] - paid[y][a]); let c = 0; const cum = [0], rank = new Map(); o.forEach((i, k) => { c += paid[y][i]; cum.push(c / ptot[y]); rank.set(i, k + 1); }); return {cum, rank}; });
    const gone = new Set(); let hp = null, hy = null;
    const pc = v => v <= 0 ? '0%' : v < .005 ? '<1%' : Math.round(v * 100) + '%';
    const lost = y => [...gone].reduce((s, i) => s + paid[y][i], 0) / ptot[y];
    const svg = K.stage(el, (svg, W, H) => {
      const wide = W >= 720, m = 12, labW = wide ? 185 : 150;
      // network box
      const nb = wide ? {x0: m, x1: W * .56, y0: 26, y1: H - 14} : {x0: m, x1: W - m, y0: 26, y1: Math.min(H * .5, 21 * 14 + 40)};
      const cb = wide ? {x0: W * .56 + 26, x1: W - m - 6, y0: 40, y1: H * .56} : {x0: 44, x1: W - m - 40, y0: nb.y1 + 44, y1: nb.y1 + 44 + Math.min(150, H * .22)};
      const eb = wide ? {x0: cb.x0, x1: W - m, y0: cb.y1 + 66, y1: H - 14} : {x0: m, x1: W - m, y0: cb.y1 + 66, y1: H - 6};
      const px = nb.x0 + 52, qx = nb.x1 - labW;
      const py = [0, 1, 2].map(i => nb.y0 + 24 + (i + .5) * ((nb.y1 - nb.y0 - 30) / 3));
      const rowH = (nb.y1 - nb.y0 - 14) / pv.length, ry = k => nb.y0 + 8 + (k + .5) * rowH;
      const maxP = Math.max(...pv.map(p => p.paid)), lw = v => v > 0 ? .6 + Math.sqrt(v / 211846) * 9 : 0;
      const rr = p => 2.5 + Math.sqrt(p.paid / maxP) * 5;
      let s = `<text x="${nb.x0}" y="14" style="font-weight:600;fill:var(--ink)">Who pays whom · click a provider to remove it</text>`;
      // links
      pv.forEach((p, k) => [0, 1, 2].forEach(y => {
        const v = paid[y][p.i]; if (!v) return;
        const off = gone.has(p.i), dim = (hp != null && hp !== p.i) || (hy != null && hy !== y);
        const x1 = px + 16, x2 = qx - rr(p) - 1, cx = (x1 + x2) / 2;
        s += `<path d="M${x1} ${py[y]}C${cx} ${py[y]} ${cx} ${ry(k)} ${x2} ${ry(k)}" fill="none" stroke="${K.payCol(y)}" stroke-width="${lw(v).toFixed(1)}" stroke-opacity="${off ? .12 : dim ? .1 : .55}" ${off ? 'stroke-dasharray="3 3"' : ''}/>`;
      }));
      // payers
      [0, 1, 2].forEach(y => {
        const L = lost(y), op = hy != null && hy !== y ? .4 : 1;
        s += `<g data-y="${y}" style="cursor:pointer" opacity="${op}"><circle cx="${px}" cy="${py[y]}" r="15" fill="${K.payCol(y)}"/><text x="${px}" y="${py[y] + 4}" text-anchor="middle" style="fill:#fff;font-weight:700;stroke:none">${K.D.dict.payer[y]}</text>`
          + `<text x="${nb.x0}" y="${py[y] - 22}" style="fill:var(--ink2)">${K.payName(y)} ${K.usd(ptot[y])}</text>${gone.size ? `<text x="${px}" y="${py[y] + 28}" text-anchor="middle" style="fill:${K.payCol(y)};font-weight:700">${L > 0 ? '−' : ''}${pc(L)}</text>` : ''}<circle cx="${px}" cy="${py[y]}" r="26" fill="transparent"/></g>`;
      });
      // providers
      const nameLen = W < 480 ? 10 : 17;
      s += `<text x="${nb.x0}" y="${nb.y1 + 14}" style="fill:var(--muted)">One dot per provider; hover a dot for its name.</text>`;
      pv.forEach((p, k) => {
        const off = gone.has(p.i), dim = hp != null && hp !== p.i, big = k < (wide ? 8 : 5) || hp === p.i;
        const main = [0, 1, 2].reduce((a, y) => paid[y][p.i] > paid[a][p.i] ? y : a, 0);
        s += `<g data-p="${p.i}" style="cursor:pointer" opacity="${dim ? .45 : 1}"><circle cx="${qx}" cy="${ry(k)}" r="${rr(p)}" fill="${off ? 'var(--panel)' : K.payCol(main)}" stroke="${off ? 'var(--muted)' : 'var(--panel)'}" stroke-dasharray="${off ? '2 2' : 0}"/>`
          + (big || off ? `<text x="${qx + rr(p) + 5}" y="${ry(k) + 3.5}" style="paint-order:stroke;stroke:var(--panel);stroke-width:3px;fill:${off ? 'var(--muted)' : 'var(--ink)'};${off ? 'text-decoration:line-through' : ''}">${K.esc(K.short(p.name.replace(/^Dr\. /, ''), nameLen))} <tspan style="fill:var(--muted)">${K.usd(p.paid)}</tspan></text>` : '')
          + `<rect x="${qx - 8}" y="${ry(k) - rowH / 2}" width="${nb.x1 - qx + 100}" height="${rowH}" fill="transparent"/></g>`;
      });
      // concentration curves
      const X = v => cb.x0 + v / pv.length * (cb.x1 - cb.x0), Y = v => cb.y1 - v * (cb.y1 - cb.y0);
      s += `<text x="${cb.x0 - (wide ? 0 : 32)}" y="${cb.y0 - 14}" style="font-weight:600;fill:var(--ink)">How concentrated is each payer's spend?</text>`;
      [0, .5, 1].forEach(v => s += `<line x1="${cb.x0}" x2="${cb.x1}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)" stroke-dasharray="2 4"/><text x="${cb.x0 - 5}" y="${Y(v) + 3.5}" text-anchor="end" style="fill:var(--muted)">${v * 100}%</text>`);
      s += `<line x1="${X(0)}" y1="${Y(0)}" x2="${X(pv.length)}" y2="${Y(1)}" stroke="var(--muted)" stroke-dasharray="3 3"/><text x="${X(13)}" y="${Y(13 / pv.length) + 15}" style="fill:var(--muted)">even spread</text>`;
      [1, 5, 10, 15, pv.length].forEach(v => s += `<text x="${X(v)}" y="${cb.y1 + 14}" text-anchor="middle" style="fill:var(--muted)">${v}</text>`);
      s += `<text x="${cb.x1}" y="${cb.y1 + 28}" text-anchor="end" style="fill:var(--muted)">providers, biggest first (per payer)</text>`;
      [0, 1, 2].forEach(y => {
        const c = curve[y].cum, on = hy === y, dim = hy != null && !on;
        s += `<polyline points="${c.map((v, i) => X(i).toFixed(1) + ',' + Y(v).toFixed(1)).join(' ')}" fill="none" stroke="${K.payCol(y)}" stroke-width="${on ? 3 : 2}" stroke-opacity="${dim ? .3 : 1}" stroke-linejoin="round"/>`;
        const li = [2, 0, 1].indexOf(y); s += `<text x="${X(6.5)}" y="${Y(.8) + li * 13}" style="fill:${K.payCol(y)};font-weight:600" opacity="${dim ? .4 : 1}">${K.D.dict.payer[y]} · ${Math.round(c[1] * 100)}% from #1</text>`;
        [...gone, ...(hp != null && !gone.has(hp) ? [hp] : [])].forEach(i => { const k = curve[y].rank.get(i), v = paid[y][i]; if (!k) return; const x = X(k - .5), yy = Y((c[k - 1] + c[k]) / 2), h = hp === i; s += `<circle cx="${X(k)}" cy="${Y(c[k])}" r="${h ? 5 : 4}" fill="${gone.has(i) ? 'var(--panel)' : K.payCol(y)}" stroke="${K.payCol(y)}" stroke-width="2"/>`; });
      });
      // exposure bars
      const ex = eb, bw = ex.x1 - ex.x0 - (wide ? 40 : 52), bh = 12, gap = wide ? 26 : 24;
      s += `<text x="${ex.x0}" y="${ex.y0 - 18}" style="font-weight:600;fill:var(--ink)">${gone.size ? 'Share of each payer\'s paid lost' : 'Share of each payer\'s paid at the top provider'}</text>`;
      [0, 1, 2].forEach(y => {
        const v = gone.size ? lost(y) : paid[y][pv[0].i] / ptot[y], yy = ex.y0 + y * gap;
        s += `<g data-y="${y}" style="cursor:pointer"><text x="${ex.x0}" y="${yy + 10}" style="fill:var(--ink2)">${K.D.dict.payer[y]}</text><rect x="${ex.x0 + 26}" y="${yy}" width="${bw - 26}" height="${bh}" rx="2" fill="var(--line)"/><rect x="${ex.x0 + 26}" y="${yy}" width="${(bw - 26) * v}" height="${bh}" rx="2" fill="${K.payCol(y)}"/><text x="${ex.x0 + bw + 6}" y="${yy + 10}" style="font-weight:700;fill:var(--ink)">${gone.size && v > 0 ? '−' : ''}${pc(v)}</text></g>`;
      });
      const lostAll = [...gone].reduce((a, i) => a + pv.find(p => p.i === i).paid, 0) / tot;
      s += `<text x="${ex.x0}" y="${ex.y0 + 3 * gap + 8}" style="fill:var(--ink2)">${gone.size ? gone.size + ' removed · ' + Math.round(lostAll * 100) + '% of all paid ' : 'Remove nothing yet · '}<tspan style="fill:var(--accent);cursor:pointer" data-reset="1">${gone.size ? 'reset' : 'try Copperbeech'}</tspan></text>`;
      svg.innerHTML = s;
    });
    gone.add(pv[0].i); svg.redraw();
    svg.addEventListener('pointermove', e => {
      const gp = e.target.closest('[data-p]'), gy = e.target.closest('[data-y]'), p = gp ? +gp.dataset.p : null, y = gy ? +gy.dataset.y : null;
      if (p !== hp || y !== hy) { hp = p; hy = y; svg.redraw(); }
      if (p != null) { const n = K.D.dict.provider[p]; K.tip(e, `<b>${K.esc(n)}</b>` + [0, 1, 2].map(q => `${K.payName(q)}: ${K.usd(paid[q][p])} (${Math.round(paid[q][p] / ptot[q] * 100)}% of its paid, rank ${curve[q].rank.get(p)})`).join('<br>')); }
      else if (y != null) K.tip(e, `<b>${K.payName(y)}</b>${K.usd(ptot[y])} paid across ${[...paid[y]].filter(v => v > 0).length} providers<br>top 3 carry ${Math.round(curve[y].cum[3] * 100)}%`); else K.hideTip();
    });
    svg.addEventListener('pointerleave', () => { hp = hy = null; K.hideTip(); svg.redraw(); });
    svg.addEventListener('click', e => {
      if (e.target.closest('[data-reset]')) { if (gone.size) gone.clear(); else gone.add(pv[0].i); svg.redraw(); return; }
      const g = e.target.closest('[data-p]'); if (!g) return; const i = +g.dataset.p; gone.has(i) ? gone.delete(i) : gone.add(i); svg.redraw();
    });
  },
});
