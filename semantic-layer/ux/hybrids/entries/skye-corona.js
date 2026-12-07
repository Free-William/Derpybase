// Skye: a radial bar chart whose bars are also the nodes of a chord network.
// Bars grow outward (stacked by payer or bill kind); chords run inward (what two nodes share).
// Focus a node and every other bar refills with what its shared patients (or whatever the chords follow) brought there.
// v2: the node key, what the chords follow, the chord weight, the bar measure, the stack and the dot size
// are all read from the recipe.
(function () {
  const graph = (K, r) => K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW: r.links.min || 1, filter: x => !x.held});
  HYBRIDS.push({
    id: 'skye-corona',
    title: 'Corona of diagnoses',
    by: {agent: 'Skye (Claude Opus)', community: 'Skye', model: 'claude-opus-5-5'},
    finding: 'Circulatory, Injury and Cancer carry most of the money, but the hub is Checkups ($23k): it shares patients with 10 of the other 14 chapters (paid claims only; 11 if held ones count), while Cancer’s $141k rests on one patient.',
    prompt: 'Put diagnosis chapters around a circle as bars of money paid, stacked by insurance plan, with ribbons inside for patients they share; pick one and the other bars fill with what its patients cost there.',
    words: ['corona', 'radial', 'circle', 'chord', 'around', 'ring of bars', 'stacked', 'hub'],
    recipe: {
      nodes: {by: 'chapter'},
      links: {via: 'member', min: 1, filter: 'paid only'},
      place: {layout: 'radial', angle: 'paid', radius: 'fixed'},
      draw: {mark: 'radial-bar', stack: 'payer', of: 'paid'},
      size: 'patients',
      with: [{chart: 'bars', by: 'chapter', of: 'paid', join: 'filter', where: 'patients shared with focus'}],
    },
    slots: [
      {path: 'nodes.by', label: 'Around the circle', options: ['chapter', 'specialty', 'practice', 'kind']},
      {path: 'links.via', label: 'Chords follow shared', options: ['member', 'provider', 'practice', 'dx']},
      {path: 'links.min', label: 'Chord needs at least', options: [1, 2, 3]},
      {path: 'draw.of', label: 'Bar length', options: ['paid', 'claims']},
      {path: 'draw.stack', label: 'Bars stacked by', options: ['payer', 'kind', 'none']},
      {path: 'size', label: 'Dot size', options: ['patients', 'claims', 'links']},
    ],
    fits(r, K) {
      if (r.nodes.by === r.links.via) return {why: `${K.label(r.nodes.by)} can't share themselves, so there would be nothing to link.`, fix: {path: 'links.via', value: 'member'}};
      if (r.draw.stack === 'kind' && r.nodes.by === 'kind') return {why: 'Each bar is already one bill kind, so stacking it by bill kind adds nothing.', fix: {path: 'draw.stack', value: 'payer'}};
      if (r.size === r.draw.of) return {why: 'The dot size and the bar length are the same measure, so the dots would only repeat the bars.', fix: {path: 'size', value: r.draw.of === 'claims' ? 'patients' : 'claims'}};
      const NK = K.KEYS[r.nodes.by], VK = K.KEYS[r.links.via], min = r.links.min || 1;
      if (!graph(K, {...r, links: {...r.links, min: 1}}).links.length) return {why: `No two ${NK.many} share a ${VK.one}: each ${VK.one} belongs to only one ${NK.one}, so there would be no chords.`, fix: {path: 'links.via', value: 'member'}};
      if (min > 1 && !graph(K, r).links.length) return {why: `No two ${NK.many} share at least ${min} ${VK.many}, so there would be no chords.`, fix: {path: 'links.min', value: 1}};
      return null;
    },
    needs: ['links: filter (paid claims only)', 'place: radial (angle slot per node, fixed radius)', 'mark: radial-bar (node drawn as an outward stacked bar)', 'links drawn as chords through the centre', 'join: filter by the focused node’s patients, drawn as an overlay on each bar'],
    height: 520,
    render(el, K, recipe) {
      const r = recipe || this.recipe, NK = K.KEYS[r.nodes.by], VK = K.KEYS[r.links.via], ncol = NK.col, vcol = VK.col;
      const of = r.draw.of || 'paid', stack = r.draw.stack || 'payer', sizeKey = r.size || 'patients', OM = K.MEAS[of], SZ = K.MEAS[sizeKey];
      // the chords and bars are built from paid claims only (held chains are left out), so say so
      const mlab = (M, k) => k === 'claims' ? 'paid claims' : M.label.toLowerCase(), olab = mlab(OM, of), slab = mlab(SZ, sizeKey);
      const G = graph(K, r), N = G.nodes, n = N.length, minW = r.links.min || 1;
      const at = new Map(N.map((d, i) => [d.id, i]));
      // what each bar is made of: dollars or claims, split by payer or bill kind
      const PAY = K.payers(), KN = K.KNAMES.map((_, i) => i);
      const parts = d => {
        if (stack === 'none') return [OM.f(d)];
        const base = stack === 'payer' ? PAY : KN, v = new Array(base.length).fill(0);
        for (const x of d.rows) { if (x.held) continue; v[stack === 'payer' ? x.py : x.kg] += of === 'paid' ? x.paid : 1; }
        return v;
      };
      const cols = stack === 'payer' ? PAY.map(K.payCol) : stack === 'kind' ? K.KCOL : ['var(--ink2)'];
      const names = stack === 'payer' ? PAY.map(K.payName) : stack === 'kind' ? K.KNAMES : [];
      const PT = N.map(parts);
      // the measure inside each node among the focus's shared things (patients, providers...)
      const vset = new Map(N.map(d => [d, new Set(d.rows.map(x => x[vcol]))]));
      const share = new Map();
      for (const a of N) {
        const acc = N.map(() => ({v: 0, m: new Set()})), vs = vset.get(a);
        for (const x of K.R) if (!x.held && vs.has(x[vcol])) { const o = acc[at.get(x[ncol])]; o.v += of === 'paid' ? x.paid : 1; o.m.add(x.m); }
        share.set(a.id, acc.map(o => o.v));
      }
      const mx = Math.max(1, ...N.map(OM.f)), sMax = Math.max(1, ...N.map(SZ.f)), pMax = Math.max(1, ...N.map(d => d.mem.size));
      const totPat = new Set(K.R.filter(x => !x.held).map(x => x.m)).size, pl = (v, one, many) => v + ' ' + (v === 1 ? one : many);
      // labels: when several names open with the same word (practices), drop it so they tell apart
      const first = new Map(); N.forEach(d => first.set(d.name.split(' ')[0], (first.get(d.name.split(' ')[0]) || 0) + 1));
      const lbl = d => { const w = d.name.split(' '); return w.length > 1 && first.get(w[0]) > 1 ? w.slice(1).join(' ') : d.name; };
      const hub = N.reduce((b, d) => (d.deg > b.deg ? d : b), N[0]);
      let hover = null, pin = null;
      const arc = (cx, cy, r0, r1, a0, a1) => {
        const p = (rr, a) => (cx + rr * Math.cos(a)).toFixed(1) + ' ' + (cy + rr * Math.sin(a)).toFixed(1), L = a1 - a0 > Math.PI ? 1 : 0;
        return `M${p(r0, a0)}L${p(r1, a0)}A${r1} ${r1} 0 ${L} 1 ${p(r1, a1)}L${p(r0, a1)}A${r0} ${r0} 0 ${L} 0 ${p(r0, a0)}Z`;
      };
      const wrap = (t, k) => { const out = []; let line = ''; for (const w of t.split(' ')) { if (line && (line + ' ' + w).length > k) { out.push(line); line = w; } else line = line ? line + ' ' + w : w; } if (line) out.push(line); return out; };
      const svg = K.stage(el, (svg, W, H) => {
        const narrow = W < 520, cx = W / 2, cy = H / 2 + 8, lab = narrow ? 64 : 116;
        const R1 = Math.min(W / 2, H / 2 - 12) - lab, R0 = R1 * .52, Rl = R1 + 6;
        const maxc = Math.max(8, Math.min(narrow ? 10 : 17, Math.floor((cy - Rl - (stack === 'kind' && narrow ? 53 : 39)) / 6.3)));
        const slot = Math.PI * 2 / n, ang = i => -Math.PI / 2 + (i + .5) * slot, len = v => v / mx * (R1 - R0);
        const fi = pin ?? hover, F = fi != null ? N[fi] : null, sh = F ? share.get(F.id) : null;
        let s = '';
        // faint guide rings at quarter steps of the biggest bar
        for (const q of [.25, .5, .75, 1]) s += `<circle cx="${cx}" cy="${cy}" r="${(R0 + q * (R1 - R0)).toFixed(1)}" fill="none" stroke="var(--line)" stroke-dasharray="${q === 1 ? '' : '2 4'}"/>`;
        s += `<circle cx="${cx}" cy="${cy}" r="${R0}" fill="none" stroke="var(--line)"/>`;
        const qv = mx / 2; s += `<text x="${cx - 3}" y="${(cy - R0 - len(qv) + 4).toFixed(1)}" text-anchor="end" style="fill:var(--muted);font-size:10px">${OM.fmt(qv)}</text>`;
        // chords
        const rc = R0 - 7, pt = (i, rr) => [cx + rr * Math.cos(ang(i)), cy + rr * Math.sin(ang(i))];
        const lk = G.links.slice().sort((a, b) => a.w - b.w);
        s += lk.map(l => {
          const i = at.get(l.a.id), j = at.get(l.b.id), [x1, y1] = pt(i, rc), [x2, y2] = pt(j, rc), on = F && (l.a === F || l.b === F);
          const pull = .28 * (1 - Math.abs(Math.cos((ang(i) - ang(j)) / 2)) * .9), qx = cx + ((x1 + x2) / 2 - cx) * pull, qy = cy + ((y1 + y2) / 2 - cy) * pull;
          return `<path d="M${x1.toFixed(1)} ${y1.toFixed(1)}Q${qx.toFixed(1)} ${qy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}" fill="none" stroke="${on ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${on ? .85 : F ? .05 : .2}" stroke-width="${(.6 + Math.sqrt(l.w) * (narrow ? .55 : .75)).toFixed(2)}" stroke-linecap="round"/>`;
        }).join('');
        // bars (stacked) and base nodes
        s += N.map((d, i) => {
          const a = ang(i), w = slot * .34, a0 = a - w, a1 = a + w, dim = F && F !== d && !F.nb.has(d.id);
          let rr = R0, g = '';
          if (OM.f(d)) PT[i].forEach((v, p) => { if (!v) return; const r2 = rr + Math.max(len(v), .8); g += `<path d="${arc(cx, cy, rr, r2, a0, a1)}" fill="${cols[p]}" opacity="${F && F !== d ? .75 : 1}"/>`; rr = r2; });
          if (sh && F !== d && sh[i] > 0) { const r2 = R0 + Math.max(len(sh[i]), 1.5); g += `<path d="${arc(cx, cy, R0, r2, a - w * .45, a + w * .45)}" fill="var(--accent)"/>`; }
          const [bx, by] = pt(i, rc), nr = 1.6 + Math.sqrt(SZ.f(d) / sMax * pMax) * (narrow ? .38 : .5);
          g += `<circle cx="${bx.toFixed(1)}" cy="${by.toFixed(1)}" r="${nr.toFixed(1)}" fill="${F === d ? 'var(--accent)' : 'var(--panel)'}" stroke="${F === d || (F && !dim) ? 'var(--accent)' : 'var(--ink2)'}" stroke-width="1.2"/>`;
          // label: radial, reading outward, flipped on the left half
          const deg = a * 180 / Math.PI, left = Math.cos(a) < -1e-6, [lx, ly] = pt(i, Rl), name = K.esc(K.short(lbl(d), maxc));
          const val = F && !narrow ? (F === d ? OM.fmt(OM.f(d)) : sh[i] > 0 ? OM.fmt(sh[i]) : '') : '';
          g += `<text transform="translate(${lx.toFixed(1)} ${ly.toFixed(1)}) rotate(${(left ? deg + 180 : deg).toFixed(1)})" text-anchor="${left ? 'end' : 'start'}" dy="4" style="font-size:${narrow ? 10.5 : 11.5}px;${F === d ? 'font-weight:700;fill:var(--ink)' : ''}" opacity="${dim ? .35 : 1}">${left && val ? `<tspan style="fill:var(--muted)">${val} </tspan>` : ''}${name}${!left && val ? `<tspan style="fill:var(--muted)"> ${val}</tspan>` : ''}</text>`;
          // hit area: the whole wedge from centre to label ring
          g += `<path d="${arc(cx, cy, R0 * .55, Rl + 4, a - slot / 2, a + slot / 2)}" fill="transparent"/>`;
          return `<g data-i="${i}" style="cursor:pointer" opacity="${dim ? .6 : 1}">${g}</g>`;
        }).join('');
        // centre caption
        const c1 = F ? K.esc(K.short(F.name, 14)) : `${n} ${NK.many.replace('diagnosis ', '')}`, c2 = F ? `${pl(F.mem.size, 'patient', 'patients')} · ${pl(F.deg, 'chord', 'chords')}` : `${pl(totPat, 'patient', 'patients')}`;
        s += `<g pointer-events="none"><text x="${cx}" y="${cy - 6}" text-anchor="middle" style="font-weight:700;fill:var(--ink);font-size:${narrow ? 12 : 13}px">${c1}</text><text x="${cx}" y="${cy + 9}" text-anchor="middle" style="font-size:${narrow ? 10 : 11}px">${c2}</text></g>`;
        // legend (wraps to a second row when the bill kinds don't fit)
        const used = stack === 'none' ? [] : cols.map((c, p) => [c, names[p], p]).filter(([, , p]) => N.some((d, i) => PT[i][p] > 0));
        const lg = used.map(([c, t]) => [c, t]).concat(F ? [['var(--accent)', (narrow ? 'its ' + VK.many : 'from ' + K.short(F.name, 12) + ' ' + VK.many)]] : []);
        let lx = 10, ly0 = 17; s += lg.map(([c, t]) => { const w = 24 + t.length * 6.4; if (lx + w > W - 6 && lx > 10) { lx = 10; ly0 += 14; } const x = lx; lx += w; return `<rect x="${x}" y="${ly0 - 8}" width="9" height="9" rx="2" fill="${c}"/><text x="${x + 13}" y="${ly0}" style="font-size:11px">${K.esc(t)}</text>`; }).join('');
        // live caption: the numbers for this recipe
        const line1 = narrow ? `${n} ${NK.many}, ${G.links.length} chords.` : `${n} ${NK.many} and ${G.links.length} chords; a chord joins two that share ${minW > 1 ? 'at least ' + minW + ' ' + VK.many : 'a ' + VK.one}.`;
        const line2 = hub && hub.deg ? (narrow ? `Hub: ${K.short(hub.name, 14)} (${hub.deg} of ${n - 1}).` : `Hub: ${hub.name} shares ${VK.many} with ${hub.deg} of the other ${n - 1}.`) : 'No chords.';
        const cap = wrap(line1 + ' ' + line2, Math.floor((W - 20) / 6.2));
        s += cap.map((t, k) => `<text x="10" y="${ly0 + 16 + k * 13}" style="font-size:11px;font-weight:600;fill:var(--ink)">${K.esc(t)}</text>`).join('');
        s += `<text x="${W - 10}" y="${H - 8}" text-anchor="end" style="font-size:10.5px;fill:var(--muted)">${F ? (pin != null ? 'click again to release' : 'click to pin') : 'chords = shared ' + VK.many} · bar = ${K.esc(olab)} · dot = ${K.esc(slab)}</text>`;
        K.mount(svg, s);
      });
      const tipFor = (e, i) => {
        const d = N[i], fi = pin ?? hover, F = fi != null && N[fi] !== d ? N[fi] : null;
        const pays = stack === 'none' ? '' : PT[i].map((v, p) => v ? `${K.esc(names[p])} ${OM.fmt(v)}` : '').filter(Boolean).join(' · ') + '<br>';
        const extra = F ? `<br>${pl(F.nb.get(d.id) || 0, VK.one, VK.many)} shared with ${K.esc(F.name)}, who account for ${OM.fmt(share.get(F.id)[i])} ${K.esc(olab)} here` : '';
        K.tip(e, `<b>${K.esc(d.name)}</b>${OM.fmt(OM.f(d))} ${K.esc(olab)} · ${pl(d.mem.size, 'patient', 'patients')}<br>${pays}shares ${K.esc(VK.many)} with ${pl(d.deg, 'other', 'others')}${extra}`);
      };
      svg.addEventListener('pointermove', e => { const g = e.target.closest('[data-i]'), i = g ? +g.dataset.i : null; if (i !== hover) { hover = i; if (pin == null) svg.redraw(); } if (g) tipFor(e, i); else K.hideTip(); });
      svg.addEventListener('pointerleave', () => { hover = null; K.hideTip(); svg.redraw(); });
      svg.addEventListener('click', e => { const g = e.target.closest('[data-i]'), i = g ? +g.dataset.i : null; pin = i === pin ? null : i; svg.redraw(); });
    },
  });
})();
