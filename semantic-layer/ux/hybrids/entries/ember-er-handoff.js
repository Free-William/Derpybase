// Ember: after an ER visit, who saw the patient next? A patient timeline strip chart wired to a directed next-visit network.
// Each visit is attributed to its facility (the ED bill-kind claim); the same-day professional claim is drawn but not used as the source.
HYBRIDS.push({
  id: 'ember-er-handoff',
  title: 'Seen next after the ER',
  by: {agent: 'Ember (Claude Sonnet)', community: 'Ember', model: 'claude-sonnet-5-5'},
  finding: 'Of 26 patients with an ER visit, 18 had no office or outpatient visit in the next 45 days; the 8 who did were seen next by 7 different providers, and by facility, 11 of Copperbeech Regional Hospital\'s 17 ER patients and 7 of Thistledown Medical Center\'s 9 had no such visit.',
  prompt: 'For every patient with an ER visit, show their timeline with the 45 days after it, and draw who they went to next as a network, with a node for nobody.',
  recipe: {
    nodes: {by: 'provider'},
    links: {from: 'provider', to: 'provider', of: 'patients'},
    place: {x: 'forces', y: 'forces'},
    draw: {mark: 'ring'},
    size: 'patients',
    with: [{chart: 'strip', by: 'member', of: 'claims', join: 'path'}],
  },
  needs: [
    'a patient-timeline strip chart (one row per member, claims as ticks over months)',
    'an event-relative window: 0 to 45 days after each member\'s first ER claim (the format\'s window is calendar months only)',
    'a directed link that is not a member self-join: from the member\'s ER facility (the ED bill-kind claim, not the same-day professional claim) to the provider of their first office or outpatient claim in that window, weighted by patients',
    'a sink node for "no follow-up" (members with no such claim)',
    'join: path (hover a strip row to light its handoff edge, hover a node to filter the strips)',
  ],
  height: 540,
  render(el, K) {
    const WIN = 45, tOf = r => r.mo * 31 + r.day;
    const byM = new Map();
    for (const r of K.R) { if (r.held) continue; if (!byM.has(r.m)) byM.set(r.m, []); byM.get(r.m).push(r); }
    const end = Math.max(...K.R.filter(r => !r.held).map(tOf)), BK = K.D.dict.bill_kind;
    const pts = [];
    for (const [m, rs] of byM) {
      rs.sort((a, b) => tOf(a) - tOf(b));
      const e = rs.find(r => r.kg === 2); if (!e) continue;
      const eT = tOf(e), f = rs.find(r => tOf(r) > eT && tOf(r) - eT <= WIN && (r.kg === 0 || r.kg === 1));
      if (eT + WIN > end) continue; // too late to judge
      const fac = rs.find(r => tOf(r) === eT && BK[r.k] === 'ED') || e; // the facility claim, not the same-day professional one
      pts.push({m, rs, e, eT, f, fT: f ? tOf(f) : null, from: fac.p, to: f ? f.p : 'none'});
    }
    pts.sort((a, b) => (!!b.f - !!a.f) || a.from - b.from || a.eT - b.eT);
    const nF = pts.filter(p => p.f).length, nG = pts.length - nF;
    const set = new Set(pts.map(p => p.m));
    const G = K.relate(K.R.filter(r => set.has(r.m)), {node: 'provider', via: null});
    const ids = new Set(); pts.forEach(p => { ids.add(p.from); if (p.f) ids.add(p.to); });
    const nodes = G.nodes.filter(n => ids.has(n.id));
    const count = new Map(); for (const p of pts) { const k = p.from + '>' + p.to; count.set(k, (count.get(k) || 0) + 1); }
    const links = [...count].map(([k, w]) => { const [a, b] = k.split('>'); return {a: +a, b: b === 'none' ? 'none' : +b, w}; });
    const starts = new Map(); pts.forEach(p => starts.set(p.from, (starts.get(p.from) || 0) + 1));
    const nm = id => { if (id === 'none') return 'Nobody'; const n = K.D.dict.provider[id]; return /^Dr\. /.test(n) ? n.split(' ').pop() : n.split(' ')[0]; };
    let focus = null, pin = null, key = '', pos = null;
    const hit = (p, f) => !f ? true : f.t === 'pt' ? p.m === f.m : f.t === 'from' ? p.from === f.id : f.t === 'to' ? p.to === f.id : (p.from === f.a && p.to === f.b);

    const svg = K.stage(el, (svg, W, H) => {
      const wide = W >= 620, f = pin || focus;
      const S = wide ? {x0: 8, x1: Math.round(W * .52), y0: 66, y1: H - 14} : {x0: 8, x1: W - 8, y0: 64, y1: Math.round(H * .54)};
      const N = wide ? {x0: S.x1 + 28, x1: W - 12, y0: 76, y1: H - 24} : {x0: 14, x1: W - 14, y0: S.y1 + 64, y1: H - 14};
      const tx = t => S.x0 + 4 + t / end * (S.x1 - S.x0 - 12), rh = (S.y1 - S.y0 - 44) / pts.length;
      const ry = i => S.y0 + 20 + (i < nF ? 0 : 22) - (nF && nG ? 0 : 0) + i * rh;
      const nodeR = id => id === 'none' ? 9 + Math.sqrt(nG) * 2.6 : 5 + Math.sqrt(count.size && (starts.get(id) || links.filter(l => l.b === id).reduce((s, l) => s + l.w, 0))) * 3;
      const items = [...nodes.map(n => n.id), 'none'], rad = items.map(nodeR);
      const nk = [W, H].join();
      if (nk !== key) {
        key = nk;
        const nodeObjs = items.map(id => ({key: 'n' + id, id}));
        const ix = new Map(items.map((id, i) => [id, nodeObjs[i]]));
        const L = links.map(l => ({a: ix.get(l.a), b: ix.get(l.b), w: l.w}));
        const P = K.force(nodeObjs, L, {x0: N.x0 + 28, x1: N.x1 - 28, y0: N.y0 + 8, y1: N.y1 - 8}, null, rad, 400, {rep: 1.2, gx: .01, gy: .02});
        pos = new Map(items.map((id, i) => [id, P[i]]));
      }
      let s = '';
      // month axis
      const mstep = wide ? 3 : 6;
      for (let i = 0; i < K.NM; i += mstep) s += `<text x="${tx(i * 31)}" y="${S.y0 + 4}" text-anchor="${i ? 'middle' : 'start'}" style="fill:var(--muted);font-size:10px">${K.mLab(i).replace(/ 20/, " '")}</text><line x1="${tx(i * 31)}" x2="${tx(i * 31)}" y1="${S.y0 + 10}" y2="${S.y1 - 2}" stroke="var(--line)" stroke-dasharray="2 4"/>`;
      s += `<text x="${S.x0}" y="${S.y0 - 44}" style="font-weight:600;fill:var(--ink)">${pts.length} patients, one row each, from their first ER visit</text>`;
      s += `<text x="${S.x0}" y="${S.y0 - 30}" style="fill:var(--muted);font-size:10.5px">${wide || W >= 560 ? `band = the next ${WIN} days (dashed: no visit in it) · ◯ first office or outpatient visit` : `band = ${WIN} days after · ◯ next office/outpatient visit`}</text>`;
      s += `<text x="${S.x0}" y="${S.y0 - 16}" style="fill:var(--ink2);font-size:10.5px"><tspan fill="${K.KCOL[2]}">■</tspan> first ER visit  <tspan fill="${K.KCOL[2]}">●</tspan> other ER claim  <tspan fill="${K.KCOL[0]}">●</tspan> office  <tspan fill="${K.KCOL[3]}">●</tspan> inpatient</text>`;
      // group labels
      const gy = (a, b) => (ry(a) + ry(b) + rh) / 2;
      if (nF) s += `<text x="${S.x1 - 4}" y="${ry(0) - 4}" text-anchor="end" style="font-weight:600;fill:var(--ink);font-size:11px">${nF} followed up</text>`;
      if (nG) s += `<text x="${S.x1 - 4}" y="${ry(nF) - 5}" text-anchor="end" style="font-weight:600;fill:var(--ink);font-size:11px">${nG} with no follow-up</text>`;
      // rows
      pts.forEach((p, i) => {
        const y = ry(i) + rh / 2, on = hit(p, f), dim = on ? 1 : .14, h = Math.max(4, rh - 2);
        s += `<g data-pt="${i}" style="cursor:pointer" opacity="${dim}">`;
        s += `<rect x="${S.x0}" y="${ry(i)}" width="${S.x1 - S.x0}" height="${rh}" fill="transparent"/>`;
        s += `<rect x="${tx(p.eT)}" y="${y - h / 2}" width="${tx(p.eT + WIN) - tx(p.eT)}" height="${h}" rx="2" fill="${p.f ? 'var(--accent-soft)' : 'none'}" stroke="${p.f ? 'none' : 'var(--muted)'}" stroke-dasharray="${p.f ? '' : '2 2'}" stroke-opacity=".7"/>`;
        for (const r of p.rs) { const c = r.kg === 2 ? K.KCOL[2] : K.KCOL[r.kg]; if (r === p.e) continue; s += `<circle cx="${tx(tOf(r))}" cy="${y}" r="${r === p.f ? 3.4 : 2}" fill="${r === p.f ? 'var(--panel)' : c}" stroke="${r === p.f ? K.KCOL[0] : 'none'}" stroke-width="1.6"/>`; }
        s += `<rect x="${tx(p.eT) - 3.2}" y="${y - 3.2}" width="6.4" height="6.4" fill="${K.KCOL[2]}"/>`;
        s += `</g>`;
      });
      // network
      const nx = N.x0 - (wide ? 0 : 6);
      s += `<text x="${nx}" y="${N.y0 - 46}" style="font-weight:600;fill:var(--ink)">Who saw them next</text>`;
      s += `<text x="${nx}" y="${N.y0 - 32}" style="fill:var(--muted);font-size:10.5px">arrow = next visit, not a referral · width = patients</text>`;
      s += `<text x="${nx}" y="${N.y0 - 18}" style="fill:var(--ink2);font-size:10px"><tspan fill="${K.KCOL[2]}">◯</tspan> ER facility · ring: ${[0, 1, 2].map(j => `<tspan fill="${K.payCol(j)}">■</tspan> ${K.esc(K.payName(j))}`).join(' ')}</text>`;
      const ring = id => id === 'none' ? '' : '';
      for (const l of links) {
        const a = pos.get(l.a), b = pos.get(l.b), on = !f || hit({m: -1, from: l.a, to: l.b}, f.t === 'pt' ? {t: 'edge', a: pts.find(p => p.m === f.m).from, b: pts.find(p => p.m === f.m).to} : f);
        const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1, ra = nodeR(l.a), rb = nodeR(l.b);
        const x1 = a.x + dx / d * ra, y1 = a.y + dy / d * ra, x2 = b.x - dx / d * (rb + 4), y2 = b.y - dy / d * (rb + 4), gap = l.b === 'none';
        s += `<g data-e="${l.a}>${l.b}" style="cursor:pointer" opacity="${on ? 1 : .12}"><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${gap ? 'var(--muted)' : K.KCOL[0]}" stroke-opacity="${gap ? .55 : .7}" stroke-width="${1 + l.w * (gap ? .55 : 1.4)}" stroke-dasharray="${gap ? '4 3' : ''}" stroke-linecap="round"/><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="transparent" stroke-width="12"/><path d="M${x2} ${y2}l${-dx / d * 7 - dy / d * 3.5} ${-dy / d * 7 + dx / d * 3.5}l${dy / d * 7} ${-dx / d * 7}z" fill="${gap ? 'var(--muted)' : K.KCOL[0]}" opacity=".8"/></g>`;
      }
      // labels: first free spot of below, above, right, left; avoid other labels and nodes
      const boxes = items.map(id => { const p = pos.get(id), r = nodeR(id) + (starts.has(id) ? 3 : 0); return {x0: p.x - r, x1: p.x + r, y0: p.y - r, y1: p.y + r}; });
      const over = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1, placed = [], labAt = new Map();
      for (const id of [...items].sort((a, b) => starts.has(b) - starts.has(a))) {
        const p = pos.get(id), r = nodeR(id) + (starts.has(id) ? 3 : 0), w = (id === 'none' ? 6 : nm(id).length) * 6.2 + 2, me = items.indexOf(id);
        const cand = [[p.x, p.y + r + 13, 'middle'], [p.x, p.y - r - 5, 'middle'], [p.x + r + 4, p.y + 4, 'start'], [p.x - r - 4, p.y + 4, 'end'], [p.x, p.y + r + 25, 'middle'], [p.x, p.y - r - 17, 'middle']];
        const bx = ([x, y, a]) => { const x0 = a === 'middle' ? x - w / 2 : a === 'start' ? x : x - w; return {x0, x1: x0 + w, y0: y - 10, y1: y + 2}; };
        const ok = c => { const b = bx(c); return b.x0 >= 2 && b.x1 <= W - 2 && b.y0 >= N.y0 - 10 && b.y1 <= H - 2 && !placed.some(q => over(b, q)) && !boxes.some((q, i) => i !== me && over(b, q)); };
        const c = cand.find(ok) || cand[0]; placed.push(bx(c)); labAt.set(id, c);
      }
      for (const id of items) {
        const p = pos.get(id), r = nodeR(id), isE = starts.has(id), nOn = !f || pts.some(q => hit(q, f) && (q.from === id || q.to === id));
        const nobj = id === 'none' ? null : nodes.find(n => n.id === id);
        s += `<g data-n="${id}" style="cursor:pointer" opacity="${nOn ? 1 : .2}">`;
        s += id === 'none' ? `<circle cx="${p.x}" cy="${p.y}" r="${r}" fill="var(--panel)" stroke="var(--muted)" stroke-width="1.4" stroke-dasharray="3 3"/><text x="${p.x}" y="${p.y + 3.5}" text-anchor="middle" style="fill:var(--ink2);font-weight:600;font-size:11px">${nG}</text>` : K.payRing(p.x, p.y, r, nobj);
        if (isE) s += `<circle cx="${p.x}" cy="${p.y}" r="${r + 3}" fill="none" stroke="${K.KCOL[2]}" stroke-width="1.8"/>`;
        s += `<circle cx="${p.x}" cy="${p.y}" r="${r + 6}" fill="transparent"/>`;
        const lab = K.esc(nm(id)), [lx, ly, la] = labAt.get(id);
        s += `<text x="${lx}" y="${ly}" text-anchor="${la}" style="fill:var(--ink);font-size:10.5px;font-weight:${isE ? 700 : 500};paint-order:stroke;stroke:var(--panel);stroke-width:3px">${id === 'none' ? 'Nobody' : lab}</text></g>`;
      }
      svg.innerHTML = s;
    });
    const tipFor = (e, t) => {
      if (t.pt != null) { const p = pts[t.pt]; K.tip(e, `<b>${K.esc(K.KEYS.member.name(p.m))}</b>ER ${K.mLab(p.e.mo)} at ${K.esc(K.D.dict.provider[p.from])} (facility)<br>${p.f ? 'Next: ' + K.esc(K.D.dict.provider[p.to]) + ' after ' + (p.fT - p.eT) + ' days' : 'No office or outpatient visit in ' + WIN + ' days'}<br>${p.rs.length} claims in all`); }
      else if (t.e) { const [a, b] = t.e.split('>'), w = count.get(t.e); K.tip(e, `<b>${K.esc(K.D.dict.provider[a])} → ${b === 'none' ? 'nobody' : K.esc(K.D.dict.provider[b])}</b>${w} patient${w > 1 ? 's' : ''} ${b === 'none' ? 'with no office or outpatient visit in ' + WIN + ' days' : 'seen next there (a next visit, not a recorded referral)'}`); }
      else { const id = +t.n, any = t.n === 'none'; const out = pts.filter(p => p.from === id), inn = pts.filter(p => p.to === id); K.tip(e, any ? `<b>No follow-up</b>${nG} of ${pts.length} ER patients` : `<b>${K.esc(K.D.dict.provider[id])}</b>${out.length ? 'ER facility for ' + out.length + ' first visits · ' + out.filter(p => !p.f).length + ' without follow-up' : ''}${inn.length ? 'Saw ' + inn.length + ' patient' + (inn.length > 1 ? 's' : '') + ' next after the ER' : ''}`); }
    };
    const read = e => { const g = e.target.closest('[data-pt],[data-e],[data-n]'); if (!g) return null; const d = g.dataset; return d.pt != null ? {t: {pt: +d.pt}, f: {t: 'pt', m: pts[+d.pt].m}} : d.e ? {t: {e: d.e}, f: (([a, b]) => ({t: 'edge', a: +a, b: b === 'none' ? 'none' : +b}))(d.e.split('>'))} : {t: {n: d.n}, f: d.n === 'none' ? {t: 'to', id: 'none'} : (starts.has(+d.n) ? {t: 'from', id: +d.n} : {t: 'to', id: +d.n})}; };
    const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
    svg.addEventListener('pointermove', e => { const h = read(e); if (!same(h && h.f, focus)) { focus = h && h.f; svg.redraw(); } if (h) tipFor(e, h.t); else K.hideTip(); });
    svg.addEventListener('pointerleave', () => { focus = null; K.hideTip(); svg.redraw(); });
    svg.addEventListener('click', e => { const h = read(e); pin = h && !same(pin, h.f) ? h.f : null; svg.redraw(); });
  },
});
