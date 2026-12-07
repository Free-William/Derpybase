// Rivet: knock a provider out of the network and watch the monthly chart lose its share.
// v2: the node key, the link key, the minimum weight, the node size and the chart below are all pieces.
HYBRIDS.push({
  id: 'rivet-knockout',
  title: 'Knock a provider out',
  by: {agent: 'Rivet (Claude Haiku)', community: 'Rivet', model: 'claude-haiku-5-5'},
  finding: 'Knocking out Copperbeech Regional Hospital takes 52% of paid with it, yet none of its 34 patients is left without another provider.',
  prompt: 'Draw the doctors as a web of shared patients sized by money paid, with the monthly total underneath, and let me knock one out to see what the chart loses.',
  words: ['knock out', 'knock', 'remove', 'what if', 'without', 'lose', 'stranded', 'hub'],
  recipe: {
    nodes: {by: 'provider'},
    links: {via: 'member', min: 1},
    place: {x: 'forces', y: 'forces'},
    draw: {mark: 'ring'},
    size: 'paid',
    with: [{chart: 'bars', by: 'month', of: 'paid', join: 'remove'}],
  },
  slots: [
    {path: 'nodes.by', label: 'Knock out a', options: ['provider', 'practice', 'specialty', 'chapter']},
    {path: 'links.via', label: 'Linked by', options: ['member', 'dx', 'provider', 'practice']},
    {path: 'links.min', label: 'At least', options: [1, 2, 3]},
    {path: 'size', label: 'Sized by', options: ['paid', 'patients', 'claims']},
    {path: 'with.0.by', label: 'Chart by', options: ['month', 'kind', 'chapter', 'specialty']},
    {path: 'with.0.of', label: 'Chart shows', options: ['paid', 'claims']},
  ],
  fits(r, K) {
    const N = K.KEYS[r.nodes.by], V = K.KEYS[r.links.via];
    if (r.nodes.by === r.links.via) return {why: `${K.label(r.nodes.by)} can't be linked by themselves.`, fix: {path: 'links.via', value: 'member'}};
    const G = K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW: r.links.min || 1});
    if (!G.links.length) {
      const why = `No two ${N.many} share a ${V.one} at this setting, so there is nothing to connect.`;
      return r.links.via !== 'member' ? {why, fix: {path: 'links.via', value: 'member'}} : {why, fix: {path: 'links.min', value: 1}};
    }
    return null;
  },
  needs: [
    'knock-out toggle: a click removes a node from every other view and recomputes them',
    'stacked bars by payer with the removed share drawn as a dashed ghost',
    'stranded count: patients whose every provider is knocked out',
  ],
  height: 560,
  render(el, K, recipe) {
    const r = recipe || this.recipe, NM = K.NM, N = K.KEYS[r.nodes.by], ncol = N.col;
    const SZ = K.MEAS[r.size || 'paid'], bar = r.with[0], BK = K.KEYS[bar.by], bcol = BK.col, byMonth = bar.by === 'month';
    const countBars = bar.of === 'claims', fmtV = countBars ? K.int : K.usd, ofLab = countBars ? 'Paid claims' : 'Paid';
    const PY = K.payers(), G = K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW: r.links.min || 1});
    const hub = G.nodes.reduce((a, b) => (b.deg > a.deg || (b.deg === a.deg && b.paid > a.paid)) ? b : a);
    const sizeOf = G.nodes.map(SZ.f), maxSize = Math.max(...sizeOf) || 1;
    const idx = new Map(G.nodes.map((n, i) => [n, i]));
    const unit = r => countBars ? 1 : r.paid;

    // chart categories: every month in order, or the biggest few groups by paid plus one "Other" bucket
    let cats = [], catOf = null, catName = null;
    if (byMonth) { cats = K.months.map((_, i) => i); catOf = row => row.mo; catName = i => K.mLab(i); }
    else {
      const tot = new Map();
      for (const row of K.R) if (!row.held) tot.set(row[bcol], (tot.get(row[bcol]) || 0) + row.paid);
      const ord = [...tot.keys()].sort((a, b) => tot.get(b) - tot.get(a)), keep = new Set(ord.slice(0, 7));
      cats = ord.slice(0, 7); if (ord.length > 7) cats.push(-1);
      catOf = row => keep.has(row[bcol]) ? row[bcol] : -1;
      catName = c => c === -1 ? 'Other' : BK.name(c);
    }
    const ci = new Map(cats.map((c, i) => [c, i])), NC = cats.length;
    const allCat = new Array(NC).fill(0);
    for (const row of K.R) if (!row.held) allCat[ci.get(catOf(row))] += unit(row);
    const TOTAL = K.R.reduce((a, row) => a + (row.held ? 0 : row.paid), 0);

    const memNodes = new Map();
    for (const row of K.R) { let s = memNodes.get(row.m); if (!s) memNodes.set(row.m, s = new Set()); s.add(row[ncol]); }
    const NPAT = memNodes.size;
    const S = new Set();
    let last = null, hover = null, cache = null;

    // what is left once the knocked-out nodes are removed
    const stateOf = out => {
      const cat = new Array(NC).fill(0), py = Array.from({length: NC}, () => new Array(K.NP).fill(0));
      let paid = 0;
      for (const row of K.R) { if (row.held || out.has(row[ncol])) continue; paid += row.paid; const c = ci.get(catOf(row)); cat[c] += unit(row); py[c][row.py] += unit(row); }
      let stranded = 0, touched = 0;
      for (const s of memNodes.values()) { const n = [...s].filter(p => out.has(p)).length; if (n) touched++; if (n === s.size) stranded++; }
      return {paid, cat, py, stranded, touched};
    };
    const hubSt = stateOf(new Set([hub.id])), hubPct = TOTAL ? (TOTAL - hubSt.paid) / TOTAL * 100 : 0;
    const hubLine = `The hub, ${K.short(hub.name.replace(/^Dr\. /, ''), 34)}, holds ${hubPct.toFixed(0)}% of paid. Knocked out, it leaves ${hubSt.stranded} of its ${hubSt.touched} patients with no ${N.one}.`;
    const wrap = (t, n) => { const out = []; let cur = ''; for (const w of t.split(' ')) { if (cur && (cur + ' ' + w).length > n) { out.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w; } if (cur) out.push(cur); return out; };
    const head = W => wrap(hubLine, Math.max(24, Math.floor((W - 4) / 6.6)));

    const layout = (W, H) => {
      const key = W + 'x' + H; if (cache && cache.key === key) return cache;
      const box = {x0: 16, x1: W - 16, y0: 104 + 14 * head(W).length, y1: Math.round(H * .6) - 30};
      const rad = sizeOf.map(v => 5 + Math.sqrt(v / maxSize) * 15);
      const P = K.force(G.nodes, G.links, box, null, rad, 320, {rep: .45});
      K.dodge(P, rad, box);
      return cache = {key, rad, P};
    };

    const svg = K.stage(el, (svg, W, H) => {
      const {rad, P} = layout(W, H), st = stateOf(S), netB = Math.round(H * .6), m = {l: 44, r: 14};
      const leg = PY.map(p => ({t: K.payName(p), p})).concat([{t: 'Removed', k: 'rm'}, {t: 'Has held chains', k: 'held'}]);
      let lx = m.l, ly = netB + 26, rows = 1;
      leg.forEach(it => { const w = 22 + it.t.length * 6.3 + 12; if (lx + w > W - m.r && lx > m.l) { lx = m.l; ly += 16; rows++; } it.x = lx; it.y = ly; lx += w; });
      const rot = !byMonth && (W - m.l - m.r) / NC < 84, base = H - (rot ? 66 : 22), barTop = netB + 34 + rows * 16, bw = (W - m.l - m.r) / NC;
      const Y = K.numScale(allCat, base, barTop + 14, 0);
      const fn = hover != null ? G.nodes[hover] : null, pct = TOTAL ? (TOTAL - st.paid) / TOTAL * 100 : 0;
      const hubOut = S.has(hub.id);
      let s = '';

      // controls (44 px high touch targets) and the readout
      s += `<g data-btn="hub" role="button" style="cursor:pointer"><rect x="0" y="0" width="176" height="44" rx="22" fill="${hubOut ? 'var(--accent-soft)' : 'var(--panel)'}" stroke="var(--accent)"/><text x="88" y="27" text-anchor="middle" style="font-size:14px;font-weight:600;fill:var(--accent);stroke:none">${hubOut ? 'Bring the hub back' : 'Knock out the hub'}</text></g>`;
      s += S.size
        ? `<g data-btn="reset" role="button" style="cursor:pointer"><rect x="186" y="0" width="96" height="44" rx="22" fill="var(--panel)" stroke="var(--line)"/><text x="234" y="27" text-anchor="middle" style="font-size:14px;font-weight:600;fill:var(--ink2);stroke:none">Reset</text></g>`
        : `<rect x="186" y="0" width="96" height="44" rx="22" fill="none" stroke="var(--line)" stroke-dasharray="3 3"/><text x="234" y="27" text-anchor="middle" style="font-size:14px;fill:var(--muted);stroke:none">Reset</text>`;
      s += `<text x="0" y="66" style="font-size:14px;font-weight:600;fill:var(--ink)">${S.size ? `Paid kept ${K.usd(st.paid)} of ${K.usd(TOTAL)}, ${pct.toFixed(0)}% gone` : `Paid ${K.usd(TOTAL)} across ${G.nodes.length} ${K.esc(N.many)}, ${G.links.length} links`}</text>`;
      s += `<text x="0" y="86" style="fill:var(--ink2)">${S.size ? `${st.stranded} of ${NPAT} patients left with no ${K.esc(N.one)}, ${st.touched} touched` : `Click a ${K.esc(N.one)} to knock it out.`}</text>`;
      head(W).forEach((t, i) => { s += `<text x="0" y="${100 + i * 14}" style="fill:var(--ink2)">${K.esc(t)}</text>`; });

      // network: shared links, then the rings
      s += G.links.map(l => {
        const a = P[idx.get(l.a)], b = P[idx.get(l.b)], on = fn && (l.a === fn || l.b === fn), gone = S.has(l.a.id) || S.has(l.b.id);
        const op = on ? .8 : gone ? .05 : fn ? .06 : .18;
        return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${on ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${op}" stroke-width="${Math.min(4, .7 + Math.sqrt(l.w) * .6)}"/>`;
      }).join('');
      s += G.nodes.map((n, i) => {
        const x = P[i].x, y = P[i].y, rr = rad[i], out = S.has(n.id);
        const body = out
          ? `<circle cx="${x}" cy="${y}" r="${rr}" fill="var(--panel)" stroke="var(--muted)" stroke-dasharray="3 3"/><path d="M${x - 4} ${y - 4}L${x + 4} ${y + 4}M${x + 4} ${y - 4}L${x - 4} ${y + 4}" stroke="var(--muted)" stroke-width="1.5"/>`
          : K.payRing(x, y, rr, n) + (n.held ? `<circle cx="${x}" cy="${y}" r="${rr + 3}" fill="none" stroke="var(--held)" stroke-dasharray="3 3"/>` : '');
        const pulse = last === n.id ? `<circle cx="${x}" cy="${y}" r="${rr}" fill="none" stroke="var(--accent)" stroke-width="2"><animate attributeName="r" from="${rr}" to="${rr + 22}" dur=".55s" fill="freeze"/><animate attributeName="opacity" from=".9" to="0" dur=".55s" fill="freeze"/></circle>` : '';
        return `<g data-i="${i}" style="cursor:pointer" opacity="${fn && fn !== n && !fn.nb.has(n.id) ? .3 : 1}">${body}${pulse}<circle cx="${x}" cy="${y}" r="${Math.max(rr, 22)}" fill="transparent"/></g>`;
      }).join('');
      const lab = G.nodes.filter(n => n === hub || S.has(n.id) || n === fn);
      s += lab.map(n => {
        const i = idx.get(n), x = P[i].x, y = P[i].y, left = x > W * .6, out = S.has(n.id);
        const t = K.esc(K.short(n.name.replace(/^Dr\. /, ''), 22)) + (out ? ' (out)' : '');
        return `<text x="${x + (left ? -1 : 1) * (rad[i] + 5)}" y="${y + 4}" text-anchor="${left ? 'end' : 'start'}" style="font-weight:600;fill:${out ? 'var(--muted)' : 'var(--ink)'}">${t}</text>`;
      }).join('');

      // the chart: kept share stacked by payer, the removed share as a dashed ghost on top
      s += `<text x="${m.l}" y="${netB + 16}" style="font-weight:600;fill:var(--ink)">${ofLab} by ${K.esc(BK.one)}</text>`;
      leg.forEach(it => {
        s += it.k === 'held' ? `<circle cx="${it.x + 5}" cy="${it.y + 5}" r="5" fill="none" stroke="var(--held)" stroke-dasharray="3 2"/>`
          : it.k === 'rm' ? `<rect x="${it.x}" y="${it.y}" width="10" height="10" rx="2" fill="none" stroke="var(--muted)" stroke-dasharray="2 2"/>`
          : `<rect x="${it.x}" y="${it.y}" width="10" height="10" rx="2" fill="${K.payCol(it.p)}"/>`;
        s += `<text x="${it.x + 14}" y="${it.y + 9}">${K.esc(it.t)}</text>`;
      });
      s += Y.ticks.map(v => `<line x1="${m.l}" x2="${W - m.r}" y1="${Y.f(v)}" y2="${Y.f(v)}" stroke="var(--line)" stroke-dasharray="2 4"/><text x="${m.l - 6}" y="${Y.f(v) + 4}" text-anchor="end">${fmtV(v)}</text>`).join('');
      for (let i = 0; i < NC; i++) {
        const pad = byMonth ? .18 : .22, x = m.l + i * bw + bw * pad, w = bw * (1 - 2 * pad);
        let yb = base;
        for (const p of PY) { const v = st.py[i][p]; if (!v) continue; const h = base - Y.f(v); yb -= h; s += `<rect x="${x}" y="${yb}" width="${w}" height="${h}" fill="${K.payCol(p)}"/>`; }
        if (allCat[i] - st.cat[i] > 0) s += `<rect x="${x}" y="${Y.f(allCat[i])}" width="${w}" height="${yb - Y.f(allCat[i])}" fill="none" stroke="var(--muted)" stroke-dasharray="2 2"/>`;
        s += `<rect data-m="${i}" x="${m.l + i * bw}" y="${barTop}" width="${bw}" height="${base - barTop + (rot ? 60 : 22)}" fill="transparent"/>`;
        if (byMonth) { if (i % (bw * 3 < 56 ? 6 : 3) === 0) s += `<text x="${x}" y="${H - 6}">${K.mLab(i).replace(' 20', " '")}</text>`; }
        else if (rot) s += `<text transform="translate(${x + w / 2 + 4} ${base + 12}) rotate(-35)" text-anchor="end">${K.esc(K.short(catName(cats[i]), 16))}</text>`;
        else s += `<text x="${x + w / 2}" y="${H - 6}" text-anchor="middle">${K.esc(K.short(catName(cats[i]), Math.floor(bw / 6.2)))}</text>`;
      }
      const pk = allCat.indexOf(Math.max(...allCat));
      s += `<text x="${m.l + pk * bw + bw / 2}" y="${Y.f(allCat[pk]) - 5}" text-anchor="middle" style="fill:var(--ink)">${fmtV(allCat[pk])}</text>`;
      K.mount(svg, s);
    });

    svg.addEventListener('click', e => {
      const b = e.target.closest('[data-btn]');
      if (b) {
        if (b.dataset.btn === 'hub') { if (S.has(hub.id)) S.delete(hub.id); else { S.add(hub.id); last = hub.id; } }
        else { S.clear(); last = null; }
      } else {
        const g = e.target.closest('[data-i]');
        if (!g) return;
        const n = G.nodes[+g.dataset.i];
        if (S.has(n.id)) S.delete(n.id); else { S.add(n.id); last = n.id; }
      }
      svg.redraw();
      if (last) setTimeout(() => { last = null; }, 600);
    });
    svg.addEventListener('pointermove', e => {
      const g = e.target.closest('[data-i]'), br = e.target.closest('[data-m]'), i = g ? +g.dataset.i : null;
      if (i !== hover) { hover = i; svg.redraw(); }
      if (g) {
        const n = G.nodes[i], out = S.has(n.id);
        K.tip(e, `<b>${K.esc(n.name)}</b>${K.usd(n.paid)} paid · ${n.deg} links · ${n.mem.size} patients${n.held ? ` · ${n.held} held, not paid` : ''}${out ? '<br>Knocked out' : ''}`);
      } else if (br) {
        const j = +br.dataset.m, st = stateOf(S);
        K.tip(e, `<b>${K.esc(catName(cats[j]))}</b>${fmtV(st.cat[j])} kept of ${fmtV(allCat[j])}`);
      } else K.hideTip();
    });
    svg.addEventListener('pointerleave', () => { hover = null; K.hideTip(); svg.redraw(); });
  },
});
