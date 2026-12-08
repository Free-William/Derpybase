// Bramble: who is each payer leaning on, and what happens to it if a provider walks.
HYBRIDS.push({
  id: 'bramble-payer-exit',
  title: 'Payer exit test',
  by: {agent: 'Bramble (Claude Sonnet)', community: 'Bramble', model: 'claude-sonnet-5-5'},
  finding: 'Copperbeech Regional Hospital alone carries 52% of all paid dollars: 86% of East Calder\'s paid, 47% of Bluebonnet\'s and 28% of Heronwood\'s, so its exit would hit East Calder three times as hard as Heronwood.',
  prompt: 'Connect each insurance plan to the doctors it pays, sized by dollars, and next to it show how much each plan leans on its top doctors. Let me click a doctor to take them away and see what share each plan loses.',
  words: ['who pays whom', 'exit', 'walks away', 'share lost', 'concentration', 'lorenz', 'depends on', 'leaning on'],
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
    remove: {upto: 1},
    window: {by: 'month', from: 0, to: 17},
  },
  slots: [
    {path: 'links.from', label: 'Split by', options: ['payer', 'kind']},
    {path: 'links.to', label: 'Paid to', options: ['provider', 'practice', 'specialty', 'payer']},
    {path: 'links.of', label: 'Measured by', options: ['paid', 'claims']},
    {path: 'remove.upto', label: 'Take out first', options: [0, 1, 2, 3]},
    {path: 'window.from', label: 'Months', options: [0, 6, 12]},
    {path: 'draw.mark', label: 'Drawn as', options: ['dot', 'ring']},
  ],
  fits(r, K) {
    const from = r.links.from, to = r.links.to;
    if (from === to) return {why: `${K.label(from)[0].toUpperCase() + K.label(from).slice(1)} can't be linked to themselves.`, fix: {path: 'links.to', value: 'provider'}};
    if (r.window && r.window.from > K.NM - 1) return {why: 'That window starts after the last month in these rows.', fix: {path: 'window.from', value: 0}};
    const lo = r.window ? r.window.from : 0, hi = r.window ? Math.min(r.window.to, K.NM - 1) : K.NM - 1;
    // the right-hand nodes that actually received something: paid dollars above zero, or claims (render drops the rest)
    const sum = new Map(); K.R.forEach(x => { if (x.mo >= lo && x.mo <= hi && (r.links.of !== 'paid' || !x.held)) { const id = x[K.KEYS[to].col]; sum.set(id, (sum.get(id) || 0) + (r.links.of === 'paid' ? x.paid : 1)); } });
    const right = [...sum.values()].filter(v => v > 0).length;
    const take = (r.remove && r.remove.upto) || 0;
    if (!right) return {why: `No ${K.KEYS[to].many} were paid any dollars in this window, so there is nothing to draw.`, fix: lo > 0 ? {path: 'window.from', value: 0} : {path: 'links.of', value: 'claims'}};
    if (take >= right) return {why: `Taking out ${take} of the ${right} ${right === 1 ? K.KEYS[to].one : K.KEYS[to].many} leaves nothing to compare.`, fix: {path: 'remove.upto', value: Math.min(1, right - 1)}};
    return null;
  },
  needs: [
    'bipartite layout: payer column facing provider column, link width = that payer\'s paid at that provider',
    'concentration (Lorenz-style) chart: cumulative share of paid by provider rank, one curve per payer, with a dot where a chosen provider sits on each curve',
    'join: remove (click a node to take it out; companion bars recompute the share lost)',
    'remove.upto: how many of the biggest right-hand nodes start out removed',
  ],
  height: 700,
  render(el, K, recipe) {
    const r = recipe || this.recipe, of = r.links.of || 'paid', isPaid = of === 'paid';
    const AK = r.links.from || r.nodes.by, BK = r.links.to, A = K.KEYS[AK], B = K.KEYS[BK];
    const lo = r.window ? r.window.from : 0, hi = r.window ? Math.min(r.window.to, K.NM - 1) : K.NM - 1, win = lo > 0 || hi < K.NM - 1;
    const R = K.R.filter(x => x.mo >= lo && x.mo <= hi && (!isPaid || !x.held)), val = x => isPaid ? x.paid : 1;
    const fmt = isPaid ? K.usd : v => K.int(v) + ' claims', word = isPaid ? 'paid' : 'claims';
    const cap = s => s[0].toUpperCase() + s.slice(1);
    // left side: a few categories (payers or bill kinds); right side: the nodes that can be taken out
    const aTot = new Map(); R.forEach(x => aTot.set(x[A.col], (aTot.get(x[A.col]) || 0) + val(x)));
    const L = [...aTot.keys()].filter(a => aTot.get(a) > 0).sort((a, b) => (a > b) - (a < b)), NL = L.length, LI = new Map(L.map((a, j) => [a, j]));
    const bIds = [...new Set(R.map(x => x[B.col]))], BI = new Map(bIds.map((b, i) => [b, i])), nb0 = bIds.length;
    const paid = L.map(() => new Array(nb0).fill(0));
    R.forEach(x => { const j = LI.get(x[A.col]); if (j != null) paid[j][BI.get(x[B.col])] += val(x); });
    const ptot = paid.map(a => a.reduce((x, y) => x + y, 0)), tot = ptot.reduce((x, y) => x + y, 0);
    const col = j => AK === 'payer' ? K.payCol(L[j]) : AK === 'kind' ? K.KCOL[L[j]] : K.CAT[j % K.CAT.length];
    const aName = j => A.name(L[j]), code = j => AK === 'payer' ? String(K.D.dict.payer[L[j]]) : '';
    const tag = (j, n) => AK === 'payer' ? code(j) : K.short(aName(j), n);
    const bName = i => B.name(bIds[i]).replace(/^Dr\. /, '');
    const pv = bIds.map((_, i) => ({i, name: B.name(bIds[i]), paid: paid.reduce((s, a) => s + a[i], 0)})).filter(p => p.paid > 0).sort((a, b) => b.paid - a.paid), NB = pv.length;
    const curve = L.map((_, y) => { const o = pv.map(p => p.i).sort((a, b) => paid[y][b] - paid[y][a]); let c = 0; const cum = [0], rank = new Map(); o.forEach((i, k) => { c += paid[y][i]; cum.push(c / ptot[y]); rank.set(i, k + 1); }); return {cum, rank}; });
    const lmax = Math.max(1e-9, ...paid.map(a => Math.max(...a)));
    if (!NB) { K.mount(el, `<p style="padding:16px;color:var(--muted)">No ${K.esc(B.many)} were paid in this window.</p>`); return; }
    const take = Math.min((r.remove && r.remove.upto) || 0, NB - 1);
    const gone = new Set(pv.slice(0, take).map(p => p.i)); let hp = null, hy = null;
    const pc = v => v <= 0 ? '0%' : v < .005 ? '<1%' : Math.round(v * 100) + '%';
    const lost = y => [...gone].reduce((s, i) => s + paid[y][i], 0) / ptot[y];
    const ring = r.draw.mark === 'ring';
    const svg = K.stage(el, (svg, W, H) => {
      const wide = W >= 720, m = 12, labW = wide ? 185 : 150, many = NL > 3;
      const gap = many ? 18 : wide ? 26 : 24, bh = many ? 10 : 12, barsH = NL * gap + 22, bl = AK === 'payer' ? 26 : (W < 480 ? 84 : 104);
      // network box, concentration box, exposure box
      const nb = wide ? {x0: m, x1: W * .56, y0: 26, y1: H - 14} : {x0: m, x1: W - m, y0: 26, y1: Math.min(H * .5, Math.max(NB * 14 + 40, NL * (many ? 46 : 76) + 40))};
      const room = H - 6 - barsH - 66 - (nb.y1 + 44), cbH = room > 200 ? Math.min(220, room) : Math.min(150, H * .22, room);
      const cb = wide ? {x0: W * .56 + 26, x1: W - m - 6, y0: 40, y1: Math.min(H * .56, H - 14 - barsH - 66)} : {x0: 44, x1: W - m - 40, y0: nb.y1 + 44, y1: nb.y1 + 44 + cbH};
      const eb = wide ? {x0: cb.x0, x1: W - m, y0: cb.y1 + 66, y1: H - 14} : {x0: m, x1: W - m, y0: cb.y1 + 66, y1: H - 6};
      const px = nb.x0 + 52, qx = nb.x1 - labW, pr = many ? 11 : 15;
      const py = L.map((_, i) => nb.y0 + 24 + (i + .5) * ((nb.y1 - nb.y0 - 30) / NL));
      const rowH = (nb.y1 - nb.y0 - 14) / NB, ry = k => nb.y0 + 8 + (k + .5) * rowH;
      const maxP = Math.max(...pv.map(p => p.paid)), lw = v => v > 0 ? .6 + Math.sqrt(v / lmax) * 9 : 0;
      const rr = p => ring ? Math.min(rowH / 2 - .5, 3.5 + Math.sqrt(p.paid / maxP) * 6) : 2.5 + Math.sqrt(p.paid / maxP) * 5;
      const head = AK === 'payer' ? 'Who pays whom' : `${cap(A.many)} by ${B.one}`;
      let s = `<text x="${nb.x0}" y="14" style="font-weight:600;fill:var(--ink)">${K.esc(head)} · click a ${K.esc(B.one)} to remove it</text>`;
      // links
      pv.forEach((p, k) => L.forEach((_, y) => {
        const v = paid[y][p.i]; if (!v) return;
        const off = gone.has(p.i), dim = (hp != null && hp !== p.i) || (hy != null && hy !== y);
        const x1 = px + pr + 1, x2 = qx - rr(p) - 1, cx = (x1 + x2) / 2;
        s += `<path d="M${x1} ${py[y]}C${cx} ${py[y]} ${cx} ${ry(k)} ${x2} ${ry(k)}" fill="none" stroke="${col(y)}" stroke-width="${lw(v).toFixed(1)}" stroke-opacity="${off ? .12 : dim ? .1 : .55}" ${off ? 'stroke-dasharray="3 3"' : ''}/>`;
      }));
      // left-hand nodes: each one labelled directly, with its share lost
      L.forEach((_, y) => {
        const Ls = lost(y), op = hy != null && hy !== y ? .4 : 1, lost$ = gone.size ? `${Ls > 0 ? '−' : ''}${pc(Ls)}` : '';
        const nm = K.esc(K.short(aName(y), W < 480 ? 13 : 18)) + ' ' + fmt(ptot[y]);
        s += `<g data-y="${y}" style="cursor:pointer" opacity="${op}"><circle cx="${px}" cy="${py[y]}" r="${pr}" fill="${col(y)}"/>`
          + (code(y) ? `<text x="${px}" y="${py[y] + 4}" text-anchor="middle" style="fill:#fff;font-weight:700;stroke:none">${K.esc(code(y))}</text>` : '')
          + (many ? `<text x="${nb.x0}" y="${py[y] - pr - 5}" style="paint-order:stroke;stroke:var(--panel);stroke-width:3px;fill:var(--ink2)">${nm}${lost$ ? ` <tspan style="fill:${col(y)};font-weight:700">${lost$}</tspan>` : ''}</text>`
            : `<text x="${nb.x0}" y="${py[y] - 22}" style="paint-order:stroke;stroke:var(--panel);stroke-width:3px;fill:var(--ink2)">${nm}</text>${lost$ ? `<text x="${px}" y="${py[y] + 28}" text-anchor="middle" style="fill:${col(y)};font-weight:700">${lost$}</text>` : ''}`)
          + `<circle cx="${px}" cy="${py[y]}" r="${pr + 11}" fill="transparent"/></g>`;
      });
      // right-hand nodes
      const nameLen = W < 480 ? 10 : wide ? 17 : 15, range = K.mLab(lo) + ' to ' + K.mLab(hi);
      s += `<text x="${nb.x0}" y="${nb.y1 + 14}" style="fill:var(--muted)">${NB} ${K.esc(NB === 1 ? B.one : B.many)}, ${fmt(tot)}${isPaid ? ' paid' : ''}${win ? ', ' + range : ''}.${win && W < 480 ? '' : ' Hover a dot for its name.'}</text>`;
      pv.forEach((p, k) => {
        const off = gone.has(p.i), dim = hp != null && hp !== p.i, big = NB <= 8 || k < (wide ? 8 : 5) || hp === p.i;
        const main = L.reduce((a, _, y) => paid[y][p.i] > paid[a][p.i] ? y : a, 0), cx = qx, cy = ry(k), rad = rr(p);
        const mark = off ? `<circle cx="${cx}" cy="${cy}" r="${rad}" fill="var(--panel)" stroke="var(--muted)" stroke-dasharray="2 2"/>`
          : ring ? K.donut(cx, cy, rad, paid.map(a => a[p.i]), L.map((_, y) => col(y))) : `<circle cx="${cx}" cy="${cy}" r="${rad}" fill="${col(main)}" stroke="var(--panel)"/>`;
        s += `<g data-p="${p.i}" style="cursor:pointer" opacity="${dim ? .45 : 1}">${mark}`
          + (big || off ? `<text x="${qx + rad + 5}" y="${cy + 3.5}" style="paint-order:stroke;stroke:var(--panel);stroke-width:3px;fill:${off ? 'var(--muted)' : 'var(--ink)'};${off ? 'text-decoration:line-through' : ''}">${K.esc(K.short(bName(p.i), nameLen))} <tspan style="fill:var(--muted)">${isPaid ? K.usd(p.paid) : K.int(p.paid)}</tspan></text>` : '')
          + `<rect x="${qx - 8}" y="${cy - rowH / 2}" width="${nb.x1 - qx + 100}" height="${rowH}" fill="transparent"/></g>`;
      });
      // concentration curves
      const X = v => cb.x0 + v / NB * (cb.x1 - cb.x0), Y = v => cb.y1 - v * (cb.y1 - cb.y0);
      s += `<text x="${cb.x0 - (wide ? 0 : 32)}" y="${cb.y0 - 14}" style="font-weight:600;fill:var(--ink)">How concentrated is each ${K.esc(A.one)}'s ${isPaid ? 'spend' : 'claim count'}?</text>`;
      [0, .5, 1].forEach(v => s += `<line x1="${cb.x0}" x2="${cb.x1}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)" stroke-dasharray="2 4"/><text x="${cb.x0 - 5}" y="${Y(v) + 3.5}" text-anchor="end" style="fill:var(--muted)">${v * 100}%</text>`);
      // curve labels: under the curves at top left when they clear every curve, else stacked under the even-spread line at bottom right
      const byTop = L.map((_, y) => y).sort((a, b) => curve[b].cum[1] - curve[a].cum[1]), lx = Math.max(cb.x0 + 34, X(NB * .31)), lh = many ? 12 : 13;
      const cy = (y, x) => { const t = Math.max(0, Math.min(NB, (x - cb.x0) / (cb.x1 - cb.x0) * NB)), i = Math.min(NB - 1, Math.floor(t)), c = curve[y].cum; return Y(c[i] + (c[i + 1] - c[i]) * (t - i)); };
      const labT = y => K.esc(tag(y, many ? 16 : 11)) + ' · ' + Math.round(curve[y].cum[1] * 100) + '%' + (many ? '' : ' from #1');
      const span = Math.max(...L.map((_, y) => labT(y).length)) * 6.2, topOk = L.every((_, y) => { for (let x = lx; x <= lx + span; x += 4) if (cy(y, x) > Y(.8) - 11) return false; return true; });
      const diag = x => Y((x - cb.x0) / (cb.x1 - cb.x0));
      if (topOk) { const ev = Math.round(NB * .62); s += `<line x1="${X(0)}" y1="${Y(0)}" x2="${X(NB)}" y2="${Y(1)}" stroke="var(--muted)" stroke-dasharray="3 3"/><text x="${X(ev)}" y="${Y(ev / NB) + 15}" style="fill:var(--muted)">even spread</text>`; }
      else { const ang = Math.atan2(Y(1) - Y(0), X(NB) - X(0)) * 180 / Math.PI, ex = X(NB * .2); s += `<line x1="${X(0)}" y1="${Y(0)}" x2="${X(NB)}" y2="${Y(1)}" stroke="var(--muted)" stroke-dasharray="3 3"/><text transform="translate(${ex + 3} ${diag(ex) + 11}) rotate(${ang.toFixed(1)})" style="fill:var(--muted)">even spread</text>`; }
      if (many) { const top = topOk ? Y(.8) - lh : Y(0) - 5 - NL * lh; s += `<text x="${topOk ? lx : cb.x1}" y="${top}" text-anchor="${topOk ? 'start' : 'end'}" style="paint-order:stroke;stroke:var(--panel);stroke-width:3px;fill:var(--muted)">Share at the top ${K.esc(B.one)}</text>`; }
      const labAt = y => { const li = byTop.indexOf(y); return topOk ? {x: lx, y: Y(.8) + li * lh, a: 'start'} : {x: cb.x1, y: Y(0) - 5 - (NL - 1 - li) * lh, a: 'end'}; };
      const st = [1, 2, 5, 10].find(q => NB / q <= 5) || 10, tk = [1];
      for (let v = st; v < NB; v += st) if (v > 1 && NB - v >= st * .5) tk.push(v);
      if (NB > 1) tk.push(NB);
      tk.forEach(v => s += `<text x="${X(v)}" y="${cb.y1 + 14}" text-anchor="middle" style="fill:var(--muted)">${v}</text>`);
      s += `<text x="${cb.x1}" y="${cb.y1 + 28}" text-anchor="end" style="fill:var(--muted)">${K.esc(B.many)}, biggest first (per ${K.esc(A.one)})</text>`;
      L.forEach((_, y) => {
        const c = curve[y].cum, on = hy === y, dim = hy != null && !on;
        s += `<polyline points="${c.map((v, i) => X(i).toFixed(1) + ',' + Y(v).toFixed(1)).join(' ')}" fill="none" stroke="${col(y)}" stroke-width="${on ? 3 : 2}" stroke-opacity="${dim ? .3 : 1}" stroke-linejoin="round"/>`;
        const la = labAt(y);
        s += `<text x="${la.x}" y="${la.y}" text-anchor="${la.a}" style="paint-order:stroke;stroke:var(--panel);stroke-width:3px;fill:${col(y)};font-weight:600" opacity="${dim ? .4 : 1}">${labT(y)}</text>`;
        [...gone, ...(hp != null && !gone.has(hp) ? [hp] : [])].forEach(i => { const k = curve[y].rank.get(i); if (!k || !paid[y][i]) return; const h = hp === i; s += `<circle cx="${X(k)}" cy="${Y(c[k])}" r="${h ? 5 : 4}" fill="${gone.has(i) ? 'var(--panel)' : col(y)}" stroke="${col(y)}" stroke-width="2"/>`; });
      });
      // exposure bars
      const ex = eb, bw = ex.x1 - ex.x0 - (wide ? 40 : 52);
      s += `<text x="${ex.x0}" y="${ex.y0 - 18}" style="font-weight:600;fill:var(--ink)">${gone.size ? `Share of each ${K.esc(A.one)}'s ${word} lost` : `Share of each ${K.esc(A.one)}'s ${word} at the top ${K.esc(B.one)}`}</text>`;
      L.forEach((_, y) => {
        const v = gone.size ? lost(y) : pv.length ? paid[y][pv[0].i] / ptot[y] : 0, yy = ex.y0 + y * gap;
        s += `<g data-y="${y}" style="cursor:pointer"><text x="${ex.x0}" y="${yy + bh - 2}" style="fill:var(--ink2)">${K.esc(tag(y, W < 480 ? 13 : 17))}</text><rect x="${ex.x0 + bl}" y="${yy}" width="${bw - bl}" height="${bh}" rx="2" fill="var(--line)"/><rect x="${ex.x0 + bl}" y="${yy}" width="${(bw - bl) * v}" height="${bh}" rx="2" fill="${col(y)}"/><text x="${ex.x0 + bw + 6}" y="${yy + bh - 2}" style="font-weight:700;fill:var(--ink)">${gone.size && v > 0 ? '−' : ''}${pc(v)}</text></g>`;
      });
      const lostAll = [...gone].reduce((a, i) => a + pv.find(p => p.i === i).paid, 0) / tot;
      s += `<text x="${ex.x0}" y="${ex.y0 + NL * gap + 8}" style="fill:var(--ink2)">${gone.size ? gone.size + ' removed · ' + Math.round(lostAll * 100) + '% of all ' + word + ' ' : 'Remove nothing yet · '}<tspan style="fill:var(--accent);cursor:pointer" data-reset="1">${gone.size ? 'reset' : 'try ' + K.esc(K.short(bName(pv[0].i).split(' ')[0], 14))}</tspan></text>`;
      K.mount(svg, s);
    });
    svg.addEventListener('pointermove', e => {
      const gp = e.target.closest('[data-p]'), gy = e.target.closest('[data-y]'), p = gp ? +gp.dataset.p : null, y = gy ? +gy.dataset.y : null;
      if (p !== hp || y !== hy) { hp = p; hy = y; svg.redraw(); }
      if (p != null) K.tip(e, `<b>${K.esc(B.name(bIds[p]))}</b>` + L.map((_, q) => `${K.esc(aName(q))}: ${fmt(paid[q][p])} (${Math.round(paid[q][p] / ptot[q] * 100)}% of its ${word}${curve[q].rank.has(p) && paid[q][p] ? ', rank ' + curve[q].rank.get(p) : ''})`).join('<br>'));
      else if (y != null) K.tip(e, `<b>${K.esc(aName(y))}</b>${fmt(ptot[y])}${isPaid ? ' paid' : ''} across ${paid[y].filter(v => v > 0).length} ${K.esc(B.many)}<br>top 3 carry ${Math.round(curve[y].cum[Math.min(3, NB)] * 100)}%`); else K.hideTip();
    });
    svg.addEventListener('pointerleave', () => { hp = hy = null; K.hideTip(); svg.redraw(); });
    svg.addEventListener('click', e => {
      if (e.target.closest('[data-reset]')) { if (gone.size) gone.clear(); else if (pv.length) gone.add(pv[0].i); svg.redraw(); return; }
      const g = e.target.closest('[data-p]'); if (!g) return; const i = +g.dataset.p; gone.has(i) ? gone.delete(i) : gone.add(i); svg.redraw();
    });
  },
});
