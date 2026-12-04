// Skye: a radial bar chart whose bars are also the nodes of a chord network.
// Bars grow outward (paid, stacked by payer); chords run inward (patients shared between chapters).
// Focus a chapter and every other bar refills with the dollars its shared patients brought there.
HYBRIDS.push({
  id: 'skye-corona',
  title: 'Corona of diagnoses',
  by: {agent: 'Skye (Claude Opus)', community: 'Skye', model: 'claude-opus-5-5'},
  finding: 'Circulatory, Injury and Cancer carry most of the money, but the hub is Checkups ($23k): it shares patients with 10 of the other 14 chapters (paid claims only; 11 if held ones count), while Cancer’s $141k rests on one patient.',
  prompt: 'Draw diagnosis chapters around a circle as payer-stacked bars of paid, with chords inside for patients they share; when I pick one, fill the other bars with what its patients cost there.',
  recipe: {
    nodes: {by: 'chapter'},
    links: {via: 'member', min: 1, filter: 'paid only'},
    place: {layout: 'radial', angle: 'paid', radius: 'fixed'},
    draw: {mark: 'radial-bar', stack: 'payer', of: 'paid'},
    size: 'patients',
    with: [{chart: 'bars', by: 'chapter', of: 'paid', join: 'filter', where: 'patients shared with focus'}],
  },
  needs: ['links: filter (paid claims only)', 'place: radial (angle slot per node, fixed radius)', 'mark: radial-bar (node drawn as an outward stacked bar)', 'links drawn as chords through the centre', 'join: filter by the focused node’s patients, drawn as an overlay on each bar'],
  height: 520,
  render(el, K) {
    const G = K.relate(K.R, {node: 'chapter', via: 'member', filter: r => !r.held}), N = G.nodes, n = N.length;
    const at = new Map(N.map((d, i) => [d.id, i]));
    // paid in each chapter by the patients of each other chapter
    const share = new Map();
    for (const a of N) { const v = new Array(n).fill(0); for (const r of K.R) if (!r.held && a.mem.has(r.m)) v[at.get(r.ch)] += r.paid; share.set(a.id, v); }
    const mx = Math.max(...N.map(d => d.paid)), totPat = new Set(K.R.filter(r => !r.held).map(r => r.m)).size,
      pl = (v, one, many) => v + ' ' + (v === 1 ? one : many);
    let hover = null, pin = null;
    const arc = (cx, cy, r0, r1, a0, a1) => {
      const p = (r, a) => (cx + r * Math.cos(a)).toFixed(1) + ' ' + (cy + r * Math.sin(a)).toFixed(1), L = a1 - a0 > Math.PI ? 1 : 0;
      return `M${p(r0, a0)}L${p(r1, a0)}A${r1} ${r1} 0 ${L} 1 ${p(r1, a1)}L${p(r0, a1)}A${r0} ${r0} 0 ${L} 0 ${p(r0, a0)}Z`;
    };
    const svg = K.stage(el, (svg, W, H) => {
      const narrow = W < 520, cx = W / 2, cy = H / 2 + 8, lab = narrow ? 64 : 116;
      const R1 = Math.min(W / 2, H / 2 - 12) - lab, R0 = R1 * .52, Rl = R1 + 6;
      const slot = Math.PI * 2 / n, ang = i => -Math.PI / 2 + (i + .5) * slot, len = v => v / mx * (R1 - R0);
      const fi = pin ?? hover, F = fi != null ? N[fi] : null, sh = F ? share.get(F.id) : null;
      let s = '';
      // faint guide rings at quarter steps of the biggest bar
      for (const q of [.25, .5, .75, 1]) s += `<circle cx="${cx}" cy="${cy}" r="${(R0 + q * (R1 - R0)).toFixed(1)}" fill="none" stroke="var(--line)" stroke-dasharray="${q === 1 ? '' : '2 4'}"/>`;
      s += `<circle cx="${cx}" cy="${cy}" r="${R0}" fill="none" stroke="var(--line)"/>`;
      const qv = mx / 2; s += `<text x="${cx - 3}" y="${(cy - R0 - len(qv) + 4).toFixed(1)}" text-anchor="end" style="fill:var(--muted);font-size:10px">${K.usd(qv)}</text>`;
      // chords
      const rc = R0 - 7, pt = (i, r) => [cx + r * Math.cos(ang(i)), cy + r * Math.sin(ang(i))];
      const lk = G.links.slice().sort((a, b) => a.w - b.w);
      s += lk.map(l => {
        const i = at.get(l.a.id), j = at.get(l.b.id), [x1, y1] = pt(i, rc), [x2, y2] = pt(j, rc), on = F && (l.a === F || l.b === F);
        const pull = .28 * (1 - Math.abs(Math.cos((ang(i) - ang(j)) / 2)) * .9), qx = cx + ((x1 + x2) / 2 - cx) * pull, qy = cy + ((y1 + y2) / 2 - cy) * pull;
        return `<path d="M${x1.toFixed(1)} ${y1.toFixed(1)}Q${qx.toFixed(1)} ${qy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}" fill="none" stroke="${on ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${on ? .85 : F ? .05 : .2}" stroke-width="${(.6 + Math.sqrt(l.w) * (narrow ? .55 : .75)).toFixed(2)}" stroke-linecap="round"/>`;
      }).join('');
      // bars (payer-stacked) and base nodes
      s += N.map((d, i) => {
        const a = ang(i), w = slot * .34, a0 = a - w, a1 = a + w, dim = F && F !== d && !F.nb.has(d.id);
        let r = R0, g = '';
        if (d.paid) for (const p of [0, 1, 2]) { if (!d.py[p]) continue; const r2 = r + Math.max(len(d.py[p]), .8); g += `<path d="${arc(cx, cy, r, r2, a0, a1)}" fill="${K.payCol(p)}" opacity="${F && F !== d ? .75 : 1}"/>`; r = r2; }
        if (sh && F !== d && sh[i] > 0) { const r2 = R0 + Math.max(len(sh[i]), 1.5); g += `<path d="${arc(cx, cy, R0, r2, a - w * .45, a + w * .45)}" fill="var(--accent)"/>`; }
        const [bx, by] = pt(i, rc), nr = 1.6 + Math.sqrt(d.mem.size) * (narrow ? .38 : .5);
        g += `<circle cx="${bx.toFixed(1)}" cy="${by.toFixed(1)}" r="${nr.toFixed(1)}" fill="${F === d ? 'var(--accent)' : 'var(--panel)'}" stroke="${F === d || (F && !dim) ? 'var(--accent)' : 'var(--ink2)'}" stroke-width="1.2"/>`;
        // label: radial, reading outward, flipped on the left half
        const deg = a * 180 / Math.PI, left = Math.cos(a) < -1e-6, [lx, ly] = pt(i, Rl), name = K.esc(K.short(d.id, narrow ? 9 : F ? 11 : 13));
        const val = F && !narrow ? (F === d ? K.usd(d.paid) : sh[i] > 0 ? K.usd(sh[i]) : '') : '';
        g += `<text transform="translate(${lx.toFixed(1)} ${ly.toFixed(1)}) rotate(${(left ? deg + 180 : deg).toFixed(1)})" text-anchor="${left ? 'end' : 'start'}" dy="4" style="font-size:${narrow ? 10.5 : 11.5}px;${F === d ? 'font-weight:700;fill:var(--ink)' : ''}" opacity="${dim ? .35 : 1}">${left && val ? `<tspan style="fill:var(--muted)">${val} </tspan>` : ''}${name}${!left && val ? `<tspan style="fill:var(--muted)"> ${val}</tspan>` : ''}</text>`;
        // hit area: the whole wedge from centre to label ring
        g += `<path d="${arc(cx, cy, R0 * .55, Rl + 4, a - slot / 2, a + slot / 2)}" fill="transparent"/>`;
        return `<g data-i="${i}" style="cursor:pointer" opacity="${dim ? .6 : 1}">${g}</g>`;
      }).join('');
      // centre caption
      const c1 = F ? K.esc(K.short(F.id, 14)) : `${n} chapters`, c2 = F ? `${pl(F.mem.size, 'patient', 'patients')} · ${pl(F.deg, 'chord', 'chords')}` : `${pl(totPat, 'patient', 'patients')}`;
      s += `<g pointer-events="none"><text x="${cx}" y="${cy - 6}" text-anchor="middle" style="font-weight:700;fill:var(--ink);font-size:${narrow ? 12 : 13}px">${c1}</text><text x="${cx}" y="${cy + 9}" text-anchor="middle" style="font-size:${narrow ? 10 : 11}px">${c2}</text></g>`;
      // legend
      const lg = [0, 1, 2].map(p => [K.payCol(p), K.payName(p)]).concat(F ? [['var(--accent)', (narrow ? 'its patients' : 'from ' + K.short(F.id, 12) + ' patients')]] : []);
      let lx = 10; s += lg.map(([c, t]) => { const x = lx; lx += 24 + t.length * 6.4; return `<rect x="${x}" y="9" width="9" height="9" rx="2" fill="${c}"/><text x="${x + 13}" y="17" style="font-size:11px">${K.esc(t)}</text>`; }).join('');
      s += `<text x="${W - 10}" y="${H - 8}" text-anchor="end" style="font-size:10.5px;fill:var(--muted)">${F ? (pin != null ? 'click again to release' : 'click to pin') : 'chords = shared patients'} · bar = paid · dot = patients</text>`;
      svg.innerHTML = s;
    });
    const tipFor = (e, i) => {
      const d = N[i], fi = pin ?? hover, F = fi != null && N[fi] !== d ? N[fi] : null;
      const pays = [0, 1, 2].filter(p => d.py[p]).map(p => `${K.esc(K.payName(p))} ${K.usd(d.py[p])}`).join(' · ');
      const extra = F ? `<br>${pl(F.nb.get(d.id) || 0, 'patient', 'patients')} shared with ${K.esc(F.id)}, who cost ${K.usd(share.get(F.id)[i])} here` : '';
      K.tip(e, `<b>${K.esc(d.id)}</b>${K.usd(d.paid)} paid · ${pl(d.mem.size, 'patient', 'patients')}${d.held ? ` · ${d.held} held` : ''}<br>${pays || 'no paid claims'}<br>shares patients with ${pl(d.deg, 'chapter', 'chapters')}${extra}`);
    };
    svg.addEventListener('pointermove', e => { const g = e.target.closest('[data-i]'), i = g ? +g.dataset.i : null; if (i !== hover) { hover = i; if (pin == null) svg.redraw(); } if (g) tipFor(e, i); else K.hideTip(); });
    svg.addEventListener('pointerleave', () => { hover = null; K.hideTip(); svg.redraw(); });
    svg.addEventListener('click', e => { const g = e.target.closest('[data-i]'), i = g ? +g.dataset.i : null; pin = i === pin ? null : i; svg.redraw(); });
  },
});
