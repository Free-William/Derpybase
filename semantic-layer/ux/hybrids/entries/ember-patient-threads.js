// Ember: a unit chart (one dot per patient, per provider) where a patient's dots are threaded together into a care team.
// The network side: an arc gutter on the right links two provider rows when they share patients (K.relate, via member).
// v2: the row key, what links rows, the minimum link weight, the column measure and the mark (dots or bars) are pieces.
HYBRIDS.push((() => {
  // rows, patients and links for a recipe; patients count held chains too, as the kit's patients measure does
  const model = (K, r) => {
    const col = K.KEYS[r.nodes.by].col, mp = new Map(), pm = new Map(), cnt = new Map(), here = new Map();
    for (const q of K.R) {
      const v = q[col];
      if (!mp.has(q.m)) { mp.set(q.m, new Set()); cnt.set(q.m, new Array(K.NP).fill(0)); }
      mp.get(q.m).add(v); cnt.get(q.m)[q.py]++;
      if (!pm.has(v)) pm.set(v, new Set()); pm.get(v).add(q.m);
      const hk = v + '|' + q.m; here.set(hk, (here.get(hk) || 0) + 1);
    }
    const G = K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW: r.links.min || 1});
    return {mp, pm, cnt, here, G};
  };
  const COLS = {
    team: {head: (K, r) => K.KEYS[r.nodes.by].many + ' seen →', bins: () => [1, 2, 3, 4, 5], lab: (K, b) => b === 1 ? 'alone' : b === 5 ? '5+' : String(b)},
    claims: {head: (K, r, narrow) => narrow ? 'claims here →' : 'claims in this row →', bins: () => [1, 2, 3, 4, 5], lab: (K, b) => b === 5 ? '5+' : String(b)},
    payer: {head: () => 'main payer →', bins: K => [...K.payers(), -1], lab: (K, b) => b < 0 ? 'held only' : K.payName(b)},
  };
  return {
    id: 'ember-patient-threads',
    title: 'Patient threads',
    by: {agent: 'Ember (Claude Sonnet)', community: 'Ember', model: 'claude-sonnet-5-5'},
    finding: 'All 94 of the 153 patients who saw only one provider belong to nine office doctors (eight family medicine, one psychiatry); not one patient of the other 12 providers (hospitals, ER, hospitalist, facilities, specialists) is theirs alone.',
    prompt: 'Give each provider a row of dots, one per patient, grouped by how many providers that patient sees, and let me pull on a patient to see their whole care team.',
    words: ['one dot per patient', 'unit chart', 'care team', 'thread', 'pull on a patient', 'sees only one', 'arcs', 'shared patients'],
    recipe: {
      nodes: {by: 'provider'},
      links: {via: 'member', min: 1},
      place: {x: 'team', y: 'provider'},
      draw: {mark: 'unit'},
      with: [{chart: 'arcs', by: 'provider', of: 'links', join: 'path'}],
    },
    slots: [
      {path: 'nodes.by', label: 'Rows', options: ['provider', 'practice', 'specialty', 'kind']},
      {path: 'links.via', label: 'Arcs link rows that share', options: ['member', 'dx', 'chapter']},
      {path: 'links.min', label: 'At least', options: [1, 2, 3, 5]},
      {path: 'place.x', label: 'Columns', options: ['team', 'claims', 'payer']},
      {path: 'draw.mark', label: 'Drawn as', options: ['unit', 'bars']},
    ],
    fits(r, K) {
      if (r.nodes.by === r.links.via) return {why: `${K.label(r.nodes.by)} can't be linked by themselves.`, fix: {path: 'links.via', value: 'member'}};
      const G = K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW: r.links.min || 1});
      if (!G.links.length) return {why: `No two ${K.label(r.nodes.by)} share at least ${r.links.min} ${K.label(r.links.via)}, so there would be no arcs to draw.`, fix: {path: 'links.min', value: 1}};
      return null;
    },
    needs: [
      'place x: team, a per-member measure (distinct row-key values seen, binned 1 to 5+) used as a column axis inside each node row; also claims (the member\'s claims in that row) and payer (main payer)',
      'colour a unit by a per-member measure: main payer by claim count; hollow when the member sees only this node',
      'an arc-gutter chart of the links beside the rows (arc width = shared values)',
      'join: path (hover a dot to thread that member through every row they appear in and light the links they make; hover a row to light its links and count shared values)',
      'draw: bars, the same columns as stacked bars by main payer instead of one dot per patient',
    ],
    height: 574,
    render(el, K, recipe) {
      const r = recipe || this.recipe, NK = K.KEYS[r.nodes.by], VK = K.KEYS[r.links.via], C = COLS[r.place.x], bars = r.draw.mark === 'bars';
      const {mp, pm, cnt, here, G} = model(K, r);
      const team = m => Math.min(5, mp.get(m).size), mainPy = m => { const c = cnt.get(m), top = Math.max(...c); return top > 0 ? c.indexOf(top) : -1; }, // -1: only held chains, no paid claim
        pcol = py => py < 0 ? 'var(--held)' : K.payCol(py);
      const colOf = r.place.x === 'team' ? (p, m) => team(m) : r.place.x === 'claims' ? (p, m) => Math.min(5, here.get(p + '|' + m)) : (p, m) => mainPy(m);
      const provs = [...pm.keys()].sort((a, b) => pm.get(b).size - pm.get(a).size || (a > b) - (a < b));
      const row = new Map(provs.map((p, i) => [p, i])), nodeOf = new Map(G.nodes.map(n => [n.id, n]));
      const rowsPts = provs.map(p => [...pm.get(p)].sort((a, b) => team(a) - team(b) || mainPy(a) - mainPy(b) || a - b));
      const binsAll = C.bins(K), cells = provs.map((p, i) => binsAll.map(b => rowsPts[i].filter(m => colOf(p, m) === b)));
      const keep = binsAll.map((b, j) => cells.some(c => c[j].length)), bins = binsAll.filter((b, j) => keep[j]);
      const cellsK = cells.map(c => c.filter((x, j) => keep[j])), binMax = bins.map((b, j) => Math.max(...cellsK.map(c => c[j].length)));
      const nm = id => NK.name(id).replace(/^Dr\. /, '');
      const solo = [...mp.values()].filter(s => s.size === 1), soloRows = new Set(solo.map(s => [...s][0])).size;
      const sole = p => [...pm.get(p)].filter(m => mp.get(m).size === 1).length;
      const cap1 = `${solo.length} of ${mp.size} patients see only one ${NK.one}; they belong to ${soloRows === provs.length ? 'all' : 'just ' + soloRows + ' of the'} ${provs.length} ${NK.many}.`;
      const cap2 = `${G.links.length} pairs of ${NK.many} share at least ${r.links.min} ${r.links.min === 1 ? VK.one : VK.many}.`;
      const wrap = (txt, w, cw = 5.9) => { const out = []; let line = ''; for (const word of txt.split(' ')) { const t = line ? line + ' ' + word : word; if (t.length * cw > w && line) { out.push(line); line = word; } else line = t; } if (line) out.push(line); return out; };
      let hover = null, pin = null;

      const svg = K.stage(el, (svg, W, H) => {
        const narrow = W < 520, lab = narrow ? 104 : 168, bot = 10;
        const capL = wrap(cap1 + ' ' + cap2, W - 16);
        const top = (narrow ? 82 : 70) + capL.length * 14, rh = (H - top - bot) / provs.length;
        const right = narrow ? 40 : 64, gapB = 8, avail = W - lab - right - gapB * bins.length - 8;
        // dot pitch: one line per row when dots stay readable and rows are thin; otherwise wrap each cell into as many lines as fit
        const sum = L => binMax.reduce((a, b) => a + Math.ceil(b / L), 0);
        const LR = bars ? 18 : 0; // bars keep room after each bar for its count
        let L = 1, sp = Math.min(8, (avail - LR * bins.length) / sum(1));
        if (!bars && (sp < 2.2 || rh >= 36)) for (let l = 2; l * 2.4 <= rh * .78; l++) { const s2 = Math.min(8, avail / sum(l), rh * .78 / l); if (s2 > sp) { sp = s2; L = l; } }
        const rad = Math.max(1.8, Math.min(3.4, sp * .42));
        const bx = [], bw = []; let x = lab; bins.forEach((b, i) => { bx.push(x); bw.push(Math.ceil(binMax[i] / L) * sp + LR); x += bw[i] + gapB; });
        const Y = p => top + (row.get(p) + .5) * rh;
        // dot positions: cell column j, k-th patient -> sub-column k / L, line k % L, lines centred on the row
        const at = new Map();
        provs.forEach((p, i) => cellsK[i].forEach((ms, j) => { const n = Math.min(L, ms.length); ms.forEach((m, k) => at.set(p + '|' + m, {x: bx[j] + (Math.floor(k / L) + .5) * sp, y: Y(p) + ((k % L) - (n - 1) / 2) * sp})); }));
        const X = (p, m) => at.get(p + '|' + m);
        // a dot focuses its patient only; a row label focuses its row
        const f = hover || pin, fm = f && f.m != null ? f.m : null, fp = fm == null && f && f.p != null ? f.p : null;
        const mem = fm != null ? mp.get(fm) : null, shareSet = fp != null ? pm.get(fp) : null;
        let s = '', ly = 16;
        s += `<text x="8" y="${ly}" style="font-weight:600;fill:var(--ink)">${bars ? 'Patients per column' : 'One dot per patient'}, in each ${K.esc(NK.one)}'s row</text>`;
        for (const t of capL) s += `<text x="8" y="${ly += 14}" style="fill:var(--ink2);font-size:10.5px">${K.esc(t)}</text>`;
        const colWord = r.place.x === 'team' ? (narrow ? `${NK.many} per patient` : `${NK.many} each patient sees`) : r.place.x === 'claims' ? (narrow ? 'claims here' : `the patient's claims in that row`) : 'main payer';
        s += `<text x="${lab - 8}" y="${top - 8}" text-anchor="end" style="fill:var(--muted);font-size:10px">${K.esc(C.head(K, r, narrow))}</text><text x="8" y="${ly += 15}" style="fill:var(--muted);font-size:10.5px">${K.esc(narrow ? `columns = ${colWord} · arcs = shared ${VK.many}` : `columns = ${colWord} · arcs = ${NK.many} sharing ${VK.many} · hover a ${bars ? 'name' : 'dot or a name'}`)}</text>`;
        const hollow = bars ? `▯ outline = sees only this ${NK.one}` : `○ hollow = sees only this ${NK.one}`;
        s += `<text x="8" y="${ly += 15}" style="fill:var(--ink2);font-size:10.5px">main payer ${K.payers().map(j => `<tspan fill="${K.payCol(j)}">●</tspan> ${K.esc(K.payName(j))}`).join(' ')}${[...cnt.values()].some(c => Math.max(...c) <= 0) ? ' <tspan fill="var(--held)">●</tspan> held only' : ''}${narrow ? '' : '  ' + K.esc(hollow)}</text>`;
        if (narrow) s += `<text x="8" y="${ly += 14}" style="fill:var(--ink2);font-size:10.5px">${K.esc(hollow)}</text>`;
        bins.forEach((b, i) => { const room = (i < bins.length - 1 ? bx[i + 1] - bx[i] : W - right - bx[i]) - 3, t = C.lab(K, b); s += `<text x="${bx[i]}" y="${top - 8}" style="fill:var(--ink2);font-size:10.5px;font-weight:600">${K.esc(t.length * 6 > room ? K.short(t, Math.max(2, Math.floor(room / 6))) : t)}</text><line x1="${bx[i]}" x2="${bx[i]}" y1="${top - 3}" y2="${H - bot}" stroke="var(--line)"/>`; });
        provs.forEach(p => {
          const y = Y(p), isF = fp === p, rel = fp != null && (isF || [...pm.get(p)].some(m => shareSet.has(m))), dim = (fp != null && !rel) || (fm != null && !mem.has(p));
          s += `<g data-p="${p}" style="cursor:pointer" opacity="${dim ? .3 : 1}"><rect x="0" y="${y - rh / 2}" width="${lab - 6}" height="${rh}" fill="${isF ? 'var(--accent-soft)' : 'transparent'}"/><text x="${lab - 8}" y="${y + 3.5}" text-anchor="end" style="fill:var(--ink);font-size:${narrow ? 10 : 11}px;font-weight:${isF ? 700 : 500}">${K.esc(K.short(nm(p), narrow ? (r.nodes.by === 'provider' ? 16 : 14) : 26))}</text></g>`;
        });
        // arc gutter: one arc per pair of rows that are linked (the links of K.relate)
        const xr = x - gapB + 6, gw = W - xr - 4, span = Math.max(1, H - top - bot - rh);
        const lOn = l => fm != null ? mem.has(l.a.id) && mem.has(l.b.id) : fp != null ? l.a.id === fp || l.b.id === fp : true;
        const arcs = [...G.links].sort((a, b) => lOn(a) - lOn(b));
        for (const l of arcs) {
          const y1 = Y(l.a.id), y2 = Y(l.b.id), b = 2 + (gw - 6) / 2 * Math.abs(y2 - y1) / span, on = lOn(l), hi = f && on;
          s += `<path d="M${xr} ${y1}Q${xr + b * 2} ${(y1 + y2) / 2} ${xr} ${y2}" fill="none" stroke="${hi ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${hi ? .85 : f ? .05 : G.links.length > 60 ? .13 : .3}" stroke-width="${(.4 + Math.sqrt(l.w) * (hi ? .55 : .3)).toFixed(2)}"/>`;
        }
        if (fp != null) provs.forEach(p => { if (p === fp) return; const w = nodeOf.get(fp).nb.get(p); if (w) s += `<text x="${W - 4}" y="${Y(p) + 3}" text-anchor="end" style="font-size:9.5px;font-weight:700;fill:var(--accent);paint-order:stroke;stroke:var(--panel);stroke-width:3px">${w}</text>`; });
        s += `<text x="${W - 4}" y="${top - 8}" text-anchor="end" style="fill:var(--muted);font-size:10px">links</text>`;
        if (bars) {
          // stacked bars: patients who see only this row first (outlined), then the rest by main payer
          const bh = Math.max(4, Math.min(12, rh * .6));
          provs.forEach((p, i) => cellsK[i].forEach((ms, j) => {
            if (!ms.length) return;
            const y = Y(p), on = fp == null || ms.some(m => shareSet.has(m)), segs = [];
            const so = ms.filter(m => mp.get(m).size === 1); if (so.length) segs.push({n: so.length, c: pcol(mainPy(so[0])), solo: 1});
            [...K.payers(), -1].forEach(py => { const n = ms.filter(m => mp.get(m).size > 1 && mainPy(m) === py).length; if (n) segs.push({n, c: pcol(py)}); });
            let x0 = bx[j];
            s += `<g data-p="${p}" data-c="${j}" style="cursor:pointer" opacity="${on ? 1 : .2}">`;
            for (const g of segs) { const w = g.n * sp; s += g.solo ? `<rect x="${x0 + .6}" y="${y - bh / 2 + .6}" width="${Math.max(.5, w - 1.2)}" height="${bh - 1.2}" fill="var(--panel)" stroke="var(--ink2)" stroke-width="1.2"/>` : `<rect x="${x0}" y="${y - bh / 2}" width="${w}" height="${bh}" fill="${g.c}"/>`; x0 += w; }
            const t = String(ms.length);
            s += `<text x="${x0 + 2}" y="${y + 3.5}" style="fill:var(--ink2);font-size:9.5px">${t}</text>`;
            s += `</g>`;
          }));
        } else {
          // thread(s)
          const thread = m => { const ps = [...mp.get(m)].sort((a, b) => row.get(a) - row.get(b)); return ps.length < 2 ? '' : 'M' + ps.map(p => X(p, m).x.toFixed(1) + ' ' + X(p, m).y.toFixed(1)).join('L'); };
          if (fm != null) s += `<path d="${thread(fm)}" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
          else if (fp != null) s += [...pm.get(fp)].filter(m => mp.get(m).size > 1).map(m => `<path d="${thread(m)}" fill="none" stroke="var(--accent)" stroke-opacity=".35" stroke-width="1.1"/>`).join('');
          // dots
          provs.forEach(p => rowsPts[row.get(p)].forEach(m => {
            const on = fm != null ? m === fm : fp != null ? shareSet.has(m) : true, {x: cx, y: cy} = X(p, m), so = mp.get(m).size === 1, c = pcol(mainPy(m));
            const big = fm != null && m === fm;
            s += `<g data-m="${m}" data-pp="${p}" opacity="${on ? 1 : .15}" style="cursor:pointer"><circle cx="${cx}" cy="${cy}" r="${big ? rad + 1.3 : rad}" fill="${so ? 'var(--panel)' : c}" stroke="${c}" stroke-width="${so ? 1.2 : big ? 1.5 : 0}"/><circle cx="${cx}" cy="${cy}" r="${Math.max(rad + 1.5, sp / 2)}" fill="transparent"/></g>`;
          }));
        }
        if (fm != null) { const ps = [...mp.get(fm)]; s += `<text x="${W - 8}" y="16" text-anchor="end" style="font-weight:600;fill:var(--accent)">${K.esc(K.KEYS.member.name(fm))}: ${ps.length} ${K.esc(ps.length > 1 ? NK.many : NK.one)}</text>`; }
        K.mount(svg, s);
      });
      const read = e => { const g = e.target.closest('[data-m],[data-p]'); if (!g) return null; const d = g.dataset, id = v => isNaN(+v) ? v : +v; return d.m != null ? {m: +d.m, p: id(d.pp)} : {p: id(d.p), c: d.c != null ? +d.c : null}; };
      svg.addEventListener('pointermove', e => {
        const h = read(e), k = h ? (h.m != null ? 'm' + h.m : 'p' + h.p) : '', cur = hover ? (hover.m != null ? 'm' + hover.m : 'p' + hover.p) : '';
        if (k !== cur) { hover = h && {m: h.m, p: h.p}; svg.redraw(); }
        if (!h) return K.hideTip();
        if (h.m != null) { const ps = [...mp.get(h.m)].sort((a, b) => row.get(a) - row.get(b)); K.tip(e, `<b>${K.esc(K.KEYS.member.name(h.m))}</b>${ps.length === 1 ? 'Sees only ' + K.esc(nm(ps[0])) : ps.length + ' ' + K.esc(NK.many) + ': ' + ps.map(p => K.esc(K.short(nm(p), 22))).join(', ')}<br>main payer ${K.esc(K.payName(mainPy(h.m)))}`); }
        else {
          const n = nodeOf.get(h.p), cell = h.c != null ? cellsK[row.get(h.p)][h.c] : null;
          K.tip(e, `<b>${K.esc(NK.name(h.p))}</b>${cell ? cell.length + ' patients in column ' + K.esc(C.lab(K, bins[h.c])) + '<br>' : ''}${pm.get(h.p).size} patients · ${sole(h.p)} alone with them · linked to ${n ? n.deg : 0} other ${K.esc(NK.many)}`);
        }
      });
      svg.addEventListener('pointerleave', () => { hover = null; K.hideTip(); svg.redraw(); });
      svg.addEventListener('click', e => { const h0 = read(e), h = h0 && {m: h0.m, p: h0.p}; pin = h && !(pin && JSON.stringify(pin) === JSON.stringify(h)) ? h : null; svg.redraw(); });
    },
  };
})());
