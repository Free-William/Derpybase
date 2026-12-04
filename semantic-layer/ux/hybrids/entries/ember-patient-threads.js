// Ember: a unit chart (one dot per patient, per provider) where a patient's dots are threaded together into a care team.
// The network side: an arc gutter on the right links two provider rows when they share patients (K.relate, via member).
HYBRIDS.push({
  id: 'ember-patient-threads',
  title: 'Patient threads',
  by: {agent: 'Ember (Claude Sonnet)', community: 'Ember', model: 'claude-sonnet-5-5'},
  finding: 'All 94 of the 153 patients who saw only one provider belong to nine office doctors (eight family medicine, one psychiatry); not one patient of the other 12 providers (hospitals, ER, hospitalist, facilities, specialists) is theirs alone.',
  prompt: 'Give each provider a row of dots, one per patient, grouped by how many providers that patient sees, and let me pull on a patient to see their whole care team.',
  recipe: {
    nodes: {by: 'provider'},
    links: {via: 'member', min: 1},
    place: {x: 'team', y: 'provider'},
    draw: {mark: 'unit'},
    with: [{chart: 'arcs', by: 'provider', of: 'links', join: 'path'}],
  },
  needs: [
    'place x: team, a per-member measure (distinct providers seen, binned 1 to 5+) used as a column axis inside each node row',
    'colour a unit by a per-member measure: main payer by claim count; hollow when the member sees only this node',
    'an arc-gutter chart of the links beside the rows (arc width = shared patients)',
    'join: path (hover a dot to thread that member through every row they appear in and light the links they make; hover a row to light its links and count shared patients)',
  ],
  height: 560,
  render(el, K) {
    const mp = new Map(), pm = new Map(), cnt = new Map();
    for (const r of K.R) {
      if (!mp.has(r.m)) { mp.set(r.m, new Set()); cnt.set(r.m, [0, 0, 0]); }
      mp.get(r.m).add(r.p); cnt.get(r.m)[r.py]++;
      if (!pm.has(r.p)) pm.set(r.p, new Set()); pm.get(r.p).add(r.m);
    }
    const team = m => Math.min(5, mp.get(m).size), mainPy = m => { const c = cnt.get(m); return c.indexOf(Math.max(...c)); };
    const provs = [...pm.keys()].sort((a, b) => pm.get(b).size - pm.get(a).size || a - b);
    const row = new Map(provs.map((p, i) => [p, i]));
    const G = K.relate(K.R, {node: 'provider', via: 'member'}), nodeOf = new Map(G.nodes.map(n => [n.id, n]));
    const rowsPts = provs.map(p => [...pm.get(p)].sort((a, b) => team(a) - team(b) || mainPy(a) - mainPy(b) || a - b));
    const bins = [1, 2, 3, 4, 5], binMax = bins.map(b => Math.max(...rowsPts.map(a => a.filter(m => team(m) === b).length)));
    const nm = id => K.D.dict.provider[id].replace(/^Dr\. /, '');
    const sole = p => [...pm.get(p)].filter(m => mp.get(m).size === 1).length;
    let hover = null, pin = null;

    const svg = K.stage(el, (svg, W, H) => {
      const narrow = W < 520, lab = narrow ? 104 : 168, top = narrow ? 82 : 70, bot = 10, rh = (H - top - bot) / provs.length;
      const right = narrow ? 40 : 64, gapB = 8, avail = W - lab - right - gapB * 4 - 8;
      const sp = Math.min(8, avail / binMax.reduce((a, b) => a + b, 0)), r = Math.max(1.8, Math.min(3.4, sp * .42));
      const bx = []; let x = lab; bins.forEach((b, i) => { bx.push(x); x += binMax[i] * sp + gapB; });
      const X = (p, m) => { const a = rowsPts[row.get(p)], b = team(m), i = a.filter(q => team(q) === b && q < m || team(q) === b && q === m).findIndex(q => q === m); return bx[b - 1] + (a.filter(q => team(q) === b).indexOf(m) + .5) * sp; };
      const Y = p => top + (row.get(p) + .5) * rh;
      // a dot focuses its patient only; a row label focuses its provider
      const f = hover || pin, fm = f && f.m != null ? f.m : null, fp = fm == null && f && f.p != null ? f.p : null;
      const mem = fm != null ? mp.get(fm) : null, shareSet = fp != null ? pm.get(fp) : null;
      let s = '';
      s += `<text x="8" y="16" style="font-weight:600;fill:var(--ink)">One dot per patient, in each provider's row</text>`;
      s += `<text x="${lab - 8}" y="${top - 8}" text-anchor="end" style="fill:var(--muted);font-size:10px">providers seen →</text><text x="8" y="31" style="fill:var(--muted);font-size:10.5px">${narrow ? 'columns = providers per patient · arcs = shared patients' : 'columns = providers each patient sees · arcs = providers sharing patients · hover a dot or a name'}</text>`;
      s += `<text x="8" y="46" style="fill:var(--ink2);font-size:10.5px">main payer ${[0, 1, 2].map(j => `<tspan fill="${K.payCol(j)}">●</tspan> ${K.esc(K.payName(j))}`).join(' ')}${narrow ? '' : '  ○ hollow = sees only this provider'}</text>`;
      if (narrow) s += `<text x="8" y="60" style="fill:var(--ink2);font-size:10.5px">○ hollow = sees only this provider</text>`;
      bins.forEach((b, i) => { s += `<text x="${bx[i]}" y="${top - 8}" style="fill:var(--ink2);font-size:10.5px;font-weight:600">${b === 1 ? 'alone' : b === 5 ? '5+' : b}</text><line x1="${bx[i]}" x2="${bx[i]}" y1="${top - 3}" y2="${H - bot}" stroke="var(--line)"/>`; });
      provs.forEach((p, i) => {
        const y = Y(p), isF = fp === p, rel = fp != null && (isF || [...pm.get(p)].some(m => shareSet.has(m))), dim = (fp != null && !rel) || (fm != null && !mem.has(p));
        s += `<g data-p="${p}" style="cursor:pointer" opacity="${dim ? .3 : 1}"><rect x="0" y="${y - rh / 2}" width="${lab - 6}" height="${rh}" fill="${isF ? 'var(--accent-soft)' : 'transparent'}"/><text x="${lab - 8}" y="${y + 3.5}" text-anchor="end" style="fill:var(--ink);font-size:${narrow ? 10 : 11}px;font-weight:${isF ? 700 : 500}">${K.esc(K.short(nm(p), narrow ? 16 : 26))}</text></g>`;
      });
      // arc gutter: one arc per pair of providers sharing patients (the links of K.relate)
      const xr = x - gapB + 6, gw = W - xr - 4;
      const lOn = l => fm != null ? mem.has(l.a.id) && mem.has(l.b.id) : fp != null ? l.a.id === fp || l.b.id === fp : true;
      const arcs = [...G.links].sort((a, b) => lOn(a) - lOn(b));
      for (const l of arcs) {
        const y1 = Y(l.a.id), y2 = Y(l.b.id), b = 2 + (gw - 6) / 2 * Math.abs(y2 - y1) / (H - top - bot - rh), on = lOn(l), hi = f && on;
        s += `<path d="M${xr} ${y1}Q${xr + b * 2} ${(y1 + y2) / 2} ${xr} ${y2}" fill="none" stroke="${hi ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${hi ? .85 : f ? .05 : .13}" stroke-width="${(.4 + Math.sqrt(l.w) * (hi ? .55 : .3)).toFixed(2)}"/>`;
      }
      if (fp != null) provs.forEach(p => { if (p === fp) return; const w = nodeOf.get(fp).nb.get(p); if (w) s += `<text x="${W - 4}" y="${Y(p) + 3}" text-anchor="end" style="font-size:9.5px;font-weight:700;fill:var(--accent);paint-order:stroke;stroke:var(--panel);stroke-width:3px">${w}</text>`; });
      s += `<text x="${W - 4}" y="${top - 8}" text-anchor="end" style="fill:var(--muted);font-size:10px">links</text>`;
      // thread(s)
      const thread = m => { const ps = [...mp.get(m)].sort((a, b) => row.get(a) - row.get(b)); return ps.length < 2 ? '' : 'M' + ps.map(p => X(p, m).toFixed(1) + ' ' + Y(p).toFixed(1)).join('L'); };
      if (fm != null) s += `<path d="${thread(fm)}" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
      else if (fp != null) s += [...pm.get(fp)].filter(m => mp.get(m).size > 1).map(m => `<path d="${thread(m)}" fill="none" stroke="var(--accent)" stroke-opacity=".35" stroke-width="1.1"/>`).join('');
      // dots
      provs.forEach(p => rowsPts[row.get(p)].forEach(m => {
        const on = fm != null ? m === fm : fp != null ? shareSet.has(m) : true, cx = X(p, m), cy = Y(p), solo = mp.get(m).size === 1, c = K.payCol(mainPy(m));
        const big = fm != null && m === fm;
        s += `<g data-m="${m}" data-pp="${p}" opacity="${on ? 1 : .15}" style="cursor:pointer"><circle cx="${cx}" cy="${cy}" r="${big ? r + 1.3 : r}" fill="${solo ? 'var(--panel)' : c}" stroke="${c}" stroke-width="${solo ? 1.2 : big ? 1.5 : 0}"/><circle cx="${cx}" cy="${cy}" r="${Math.max(r + 1.5, sp / 2)}" fill="transparent"/></g>`;
      }));
      if (fm != null) { const ps = [...mp.get(fm)]; s += `<text x="${W - 8}" y="16" text-anchor="end" style="font-weight:600;fill:var(--accent)">${K.esc(K.KEYS.member.name(fm))}: ${ps.length} provider${ps.length > 1 ? 's' : ''}</text>`; }
      svg.innerHTML = s;
    });
    const read = e => { const g = e.target.closest('[data-m],[data-p]'); if (!g) return null; return g.dataset.m != null ? {m: +g.dataset.m, p: +g.dataset.pp} : {p: +g.dataset.p}; };
    svg.addEventListener('pointermove', e => {
      const h = read(e), k = h ? (h.m != null ? 'm' + h.m : 'p' + h.p) : '', cur = hover ? (hover.m != null ? 'm' + hover.m : 'p' + hover.p) : '';
      if (k !== cur) { hover = h; svg.redraw(); }
      if (!h) return K.hideTip();
      if (h.m != null) { const ps = [...mp.get(h.m)].sort((a, b) => row.get(a) - row.get(b)); K.tip(e, `<b>${K.esc(K.KEYS.member.name(h.m))}</b>${ps.length === 1 ? 'Sees only ' + K.esc(nm(ps[0])) : ps.length + ' providers: ' + ps.map(p => K.esc(K.short(nm(p), 22))).join(', ')}<br>main payer ${K.esc(K.payName(mainPy(h.m)))}`); }
      else { const n = nodeOf.get(h.p); K.tip(e, `<b>${K.esc(n.name)}</b>${n.mem.size} patients · ${sole(h.p)} alone with them · ${n.deg} providers shared with`); }
    });
    svg.addEventListener('pointerleave', () => { hover = null; K.hideTip(); svg.redraw(); });
    svg.addEventListener('click', e => { const h = read(e); pin = h && !(pin && JSON.stringify(pin) === JSON.stringify(h)) ? h : null; svg.redraw(); });
  },
});
