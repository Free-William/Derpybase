// Rivet: knock a provider out of the network and watch the monthly chart lose its share.
HYBRIDS.push({
  id: 'rivet-knockout',
  title: 'Knock a provider out',
  by: {agent: 'Rivet (Claude Haiku)', community: 'Rivet', model: 'claude-haiku-5-5'},
  finding: 'Knocking out Copperbeech Regional Hospital takes 52% of paid with it, yet none of its 34 patients is left without another provider.',
  prompt: 'Draw the providers as a network of shared patients sized by paid, with monthly paid under it, and let me knock a provider out to see what the chart loses.',
  recipe: {
    nodes: {by: 'provider'},
    links: {via: 'member', min: 1},
    place: {x: 'forces', y: 'forces'},
    draw: {mark: 'ring'},
    size: 'paid',
    with: [{chart: 'bars', by: 'month', of: 'paid', join: 'remove'}],
  },
  needs: [
    'knock-out toggle: a click removes a node from every other view and recomputes them',
    'stacked bars by payer with the removed share drawn as a dashed ghost',
    'stranded count: patients whose every provider is knocked out',
  ],
  height: 520,
  render(el, K) {
    const NM = K.NM, G = K.relate(K.R, {node: 'provider', via: 'member'});
    const hub = G.nodes.reduce((a, b) => (b.deg > a.deg || (b.deg === a.deg && b.paid > a.paid)) ? b : a);
    const maxPaid = Math.max(...G.nodes.map(n => n.paid));
    const idx = new Map(G.nodes.map((n, i) => [n, i]));
    const TOTAL = K.R.reduce((a, r) => a + (r.held ? 0 : r.paid), 0);
    const allMon = new Array(NM).fill(0);
    for (const r of K.R) if (!r.held) allMon[r.mo] += r.paid;
    const memProv = new Map();
    for (const r of K.R) { let s = memProv.get(r.m); if (!s) memProv.set(r.m, s = new Set()); s.add(r.p); }
    const NP = memProv.size;
    const S = new Set();
    let last = null, hover = null, cache = null;

    // what is left once the knocked-out providers are removed
    const state = () => {
      const mon = new Array(NM).fill(0), py = Array.from({length: NM}, () => [0, 0, 0]);
      let paid = 0;
      for (const r of K.R) { if (r.held || S.has(r.p)) continue; paid += r.paid; mon[r.mo] += r.paid; py[r.mo][r.py] += r.paid; }
      let stranded = 0, touched = 0;
      for (const s of memProv.values()) { const out = [...s].filter(p => S.has(p)).length; if (out) touched++; if (out === s.size) stranded++; }
      return {paid, mon, py, stranded, touched};
    };

    const layout = (W, H) => {
      const key = W + 'x' + H; if (cache && cache.key === key) return cache;
      const box = {x0: 16, x1: W - 16, y0: 104, y1: Math.round(H * .6) - 30};
      const rad = G.nodes.map(n => 5 + Math.sqrt(n.paid / maxPaid) * 15);
      const P = K.force(G.nodes, G.links, box, null, rad, 320, {rep: .45});
      K.dodge(P, rad, box);
      return cache = {key, rad, P};
    };

    const svg = K.stage(el, (svg, W, H) => {
      const {rad, P} = layout(W, H), st = state(), netB = Math.round(H * .6), m = {l: 44, r: 14};
      const leg = [0, 1, 2].map(p => ({t: K.payName(p), p})).concat([{t: 'Removed', k: 'rm'}, {t: 'Has held chains', k: 'held'}]);
      let lx = m.l, ly = netB + 26, rows = 1;
      leg.forEach(it => { const w = 22 + it.t.length * 6.3 + 12; if (lx + w > W - m.r && lx > m.l) { lx = m.l; ly += 16; rows++; } it.x = lx; it.y = ly; lx += w; });
      const base = H - 22, barTop = netB + 34 + rows * 16, bw = (W - m.l - m.r) / NM;
      const Y = K.numScale(allMon, base, barTop + 14, 0);
      const fn = hover != null ? G.nodes[hover] : null, pct = TOTAL ? (TOTAL - st.paid) / TOTAL * 100 : 0;
      const hubOut = S.has(hub.id);
      let s = '';

      // controls (44 px high touch targets) and the readout
      s += `<g data-btn="hub" role="button" style="cursor:pointer"><rect x="0" y="0" width="176" height="44" rx="22" fill="${hubOut ? 'var(--accent-soft)' : 'var(--panel)'}" stroke="var(--accent)"/><text x="88" y="27" text-anchor="middle" style="font-size:14px;font-weight:600;fill:var(--accent);stroke:none">${hubOut ? 'Bring the hub back' : 'Knock out the hub'}</text></g>`;
      s += S.size
        ? `<g data-btn="reset" role="button" style="cursor:pointer"><rect x="186" y="0" width="96" height="44" rx="22" fill="var(--panel)" stroke="var(--line)"/><text x="234" y="27" text-anchor="middle" style="font-size:14px;font-weight:600;fill:var(--ink2);stroke:none">Reset</text></g>`
        : `<rect x="186" y="0" width="96" height="44" rx="22" fill="none" stroke="var(--line)" stroke-dasharray="3 3"/><text x="234" y="27" text-anchor="middle" style="font-size:14px;fill:var(--muted);stroke:none">Reset</text>`;
      s += `<text x="0" y="66" style="font-size:14px;font-weight:600;fill:var(--ink)">${S.size ? `Paid kept ${K.usd(st.paid)} of ${K.usd(TOTAL)}, ${pct.toFixed(0)}% gone` : `Paid ${K.usd(TOTAL)} across ${G.nodes.length} providers`}</text>`;
      s += `<text x="0" y="86" style="fill:var(--ink2)">${S.size ? `${st.stranded} of ${NP} patients left with no provider, ${st.touched} touched` : 'Click a provider to knock it out.'}</text>`;

      // network: shared-patient links, then the provider rings
      s += G.links.map(l => {
        const a = P[idx.get(l.a)], b = P[idx.get(l.b)], on = fn && (l.a === fn || l.b === fn), gone = S.has(l.a.id) || S.has(l.b.id);
        const op = on ? .8 : gone ? .05 : fn ? .06 : .18;
        return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${on ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${op}" stroke-width="${Math.min(4, .7 + Math.sqrt(l.w) * .6)}"/>`;
      }).join('');
      s += G.nodes.map((n, i) => {
        const x = P[i].x, y = P[i].y, r = rad[i], out = S.has(n.id);
        const body = out
          ? `<circle cx="${x}" cy="${y}" r="${r}" fill="var(--panel)" stroke="var(--muted)" stroke-dasharray="3 3"/><path d="M${x - 4} ${y - 4}L${x + 4} ${y + 4}M${x + 4} ${y - 4}L${x - 4} ${y + 4}" stroke="var(--muted)" stroke-width="1.5"/>`
          : K.payRing(x, y, r, n) + (n.held ? `<circle cx="${x}" cy="${y}" r="${r + 3}" fill="none" stroke="var(--held)" stroke-dasharray="3 3"/>` : '');
        const pulse = last === n.id ? `<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="var(--accent)" stroke-width="2"><animate attributeName="r" from="${r}" to="${r + 22}" dur=".55s" fill="freeze"/><animate attributeName="opacity" from=".9" to="0" dur=".55s" fill="freeze"/></circle>` : '';
        return `<g data-i="${i}" style="cursor:pointer" opacity="${fn && fn !== n && !fn.nb.has(n.id) ? .3 : 1}">${body}${pulse}<circle cx="${x}" cy="${y}" r="${Math.max(r, 22)}" fill="transparent"/></g>`;
      }).join('');
      const lab = G.nodes.filter(n => n === hub || S.has(n.id) || n === fn);
      s += lab.map(n => {
        const i = idx.get(n), x = P[i].x, y = P[i].y, left = x > W * .6, out = S.has(n.id);
        const t = K.esc(K.short(n.name.replace(/^Dr\. /, ''), 22)) + (out ? ' (out)' : '');
        return `<text x="${x + (left ? -1 : 1) * (rad[i] + 5)}" y="${y + 4}" text-anchor="${left ? 'end' : 'start'}" style="font-weight:600;fill:${out ? 'var(--muted)' : 'var(--ink)'}">${t}</text>`;
      }).join('');

      // monthly paid: kept stacked by payer, the removed share as a dashed ghost on top
      s += `<text x="${m.l}" y="${netB + 16}" style="font-weight:600;fill:var(--ink)">Paid by month</text>`;
      leg.forEach(it => {
        s += it.k === 'held' ? `<circle cx="${it.x + 5}" cy="${it.y + 5}" r="5" fill="none" stroke="var(--held)" stroke-dasharray="3 2"/>`
          : it.k === 'rm' ? `<rect x="${it.x}" y="${it.y}" width="10" height="10" rx="2" fill="none" stroke="var(--muted)" stroke-dasharray="2 2"/>`
          : `<rect x="${it.x}" y="${it.y}" width="10" height="10" rx="2" fill="${K.payCol(it.p)}"/>`;
        s += `<text x="${it.x + 14}" y="${it.y + 9}">${it.t}</text>`;
      });
      s += Y.ticks.map(v => `<line x1="${m.l}" x2="${W - m.r}" y1="${Y.f(v)}" y2="${Y.f(v)}" stroke="var(--line)" stroke-dasharray="2 4"/><text x="${m.l - 6}" y="${Y.f(v) + 4}" text-anchor="end">${K.usd(v)}</text>`).join('');
      for (let i = 0; i < NM; i++) {
        const x = m.l + i * bw + bw * .18, w = bw * .64;
        let yb = base;
        for (let p = 0; p < 3; p++) { const v = st.py[i][p]; if (!v) continue; const h = base - Y.f(v); yb -= h; s += `<rect x="${x}" y="${yb}" width="${w}" height="${h}" fill="${K.payCol(p)}"/>`; }
        if (allMon[i] - st.mon[i] > 0) s += `<rect x="${x}" y="${Y.f(allMon[i])}" width="${w}" height="${yb - Y.f(allMon[i])}" fill="none" stroke="var(--muted)" stroke-dasharray="2 2"/>`;
        s += `<rect data-m="${i}" x="${m.l + i * bw}" y="${barTop}" width="${bw}" height="${base - barTop + 22}" fill="transparent"/>`;
        if (i % (bw * 3 < 56 ? 6 : 3) === 0) s += `<text x="${x}" y="${H - 6}">${K.mLab(i).replace(' 20', " '")}</text>`;
      }
      const pk = allMon.indexOf(Math.max(...allMon));
      s += `<text x="${m.l + pk * bw + bw / 2}" y="${Y.f(allMon[pk]) - 5}" text-anchor="middle" style="fill:var(--ink)">${K.usd(allMon[pk])}</text>`;
      svg.innerHTML = s;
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
      const g = e.target.closest('[data-i]'), bar = e.target.closest('[data-m]'), i = g ? +g.dataset.i : null;
      if (i !== hover) { hover = i; svg.redraw(); }
      if (g) {
        const n = G.nodes[i], out = S.has(n.id);
        K.tip(e, `<b>${K.esc(n.name)}</b>${K.usd(n.paid)} paid · ${n.deg} links · ${n.mem.size} patients${n.held ? ` · ${n.held} held, not paid` : ''}${out ? '<br>Knocked out' : ''}`);
      } else if (bar) {
        const j = +bar.dataset.m, st = state();
        K.tip(e, `<b>${K.mLab(j)}</b>${K.usd(st.mon[j])} kept of ${K.usd(allMon[j])}`);
      } else K.hideTip();
    });
    svg.addEventListener('pointerleave', () => { hover = null; K.hideTip(); svg.redraw(); });
  },
});
