// Ember: after an ER visit, who saw the patient next? A patient timeline strip chart wired to a directed next-visit network.
// Each visit is attributed to its facility (the ED bill-kind claim); the same-day professional claim is drawn but not used as the source.
// v2: the starting event (ER, hospital stay, nursing stay), the window in days, the key of the "seen next" nodes and the mark are pieces.
HYBRIDS.push((() => {
  // starting events: bill-kind group, the facility bill kind, and words for captions
  const EVENTS = {
    er: {kg: 2, bk: 'ED', art: 'an', one: 'ER visit', claim: 'ER', fac: 'ER facility'},
    inpatient: {kg: 3, bk: 'INPT', art: 'a', one: 'hospital stay', claim: 'hospital', fac: 'hospital'},
    nursing: {kg: 4, bk: 'SNF', art: 'a', one: 'nursing facility stay', claim: 'nursing facility', fac: 'nursing facility'},
  };
  const tOf = r => r.mo * 31 + r.day;
  // one entry per patient with the starting event: their claims, the event, the first office or outpatient claim in the window
  const handoffs = (K, r) => {
    const EV = EVENTS[r.window.after], WIN = r.window.days, BK = K.D.dict.bill_kind;
    const FC = K.KEYS[r.links.from].col, TC = K.KEYS[r.links.to].col;
    const byM = new Map();
    for (const q of K.R) { if (q.held) continue; if (!byM.has(q.m)) byM.set(q.m, []); byM.get(q.m).push(q); }
    const end = Math.max(...K.R.filter(q => !q.held).map(tOf)), pts = [];
    let late = 0;
    for (const [m, rs] of byM) {
      rs.sort((a, b) => tOf(a) - tOf(b));
      const e = rs.find(q => q.kg === EV.kg); if (!e) continue;
      const eT = tOf(e), f = rs.find(q => tOf(q) > eT && tOf(q) - eT <= WIN && (q.kg === 0 || q.kg === 1));
      if (eT + WIN > end) { late++; continue; } // too late to judge
      const fac = rs.find(q => tOf(q) === eT && BK[q.k] === EV.bk) || e; // the facility claim, not the same-day professional one
      pts.push({m, rs, e, eT, f, fT: f ? tOf(f) : null, from: r.links.from + ':' + fac[FC], to: f ? r.links.to + ':' + f[TC] : 'none'});
    }
    return {pts, late, end, EV, WIN};
  };
  return {
    id: 'ember-er-handoff',
    title: 'Seen next after the ER',
    by: {agent: 'Ember (Claude Sonnet)', community: 'Ember', model: 'claude-sonnet-5-5'},
    finding: 'Of 26 patients with an ER visit, 18 had no office or outpatient visit in the next 45 days; the 8 who did were seen next by 7 different providers, and by facility, 11 of Copperbeech Regional Hospital\'s 17 ER patients and 7 of Thistledown Medical Center\'s 9 had no such visit.',
    prompt: 'For everyone who went to the emergency room, show the 45 days after the visit and who they saw next as a network, with a spot for people who saw nobody.',
    words: ['seen next', 'follow-up', 'after the ER', 'handoff', 'timeline', 'who went where next', 'no follow-up', 'within days'],
    recipe: {
      nodes: {by: 'provider'},
      links: {from: 'provider', to: 'provider', of: 'patients'},
      place: {x: 'forces', y: 'forces'},
      draw: {mark: 'ring'},
      size: 'patients',
      with: [{chart: 'strip', by: 'member', of: 'claims', join: 'path'}],
      window: {after: 'er', days: 45},
    },
    slots: [
      {path: 'window.after', label: 'Starting from', options: ['er', 'inpatient', 'nursing']},
      {path: 'window.days', label: 'Within (days)', options: [14, 30, 45, 90]},
      {path: 'links.to', label: 'Seen next by', options: ['provider', 'practice', 'specialty']},
      {path: 'draw.mark', label: 'Drawn as', options: ['ring', 'dot']},
    ],
    fits(r, K) {
      const H = handoffs(K, r);
      const n = H.pts.length;
      if (n < 5) return {why: n === 0 ? `No patient had ${H.EV.art} ${H.EV.one} early enough to watch for ${H.WIN} days.` : `Only ${n} ${n === 1 ? 'patient' : 'patients'} had ${H.EV.art} ${H.EV.one} early enough to watch for ${H.WIN} days, which is too few to read anything into.`, fix: r.window.after === 'er' ? {path: 'window.days', value: 14} : {path: 'window.after', value: 'er'}};
      // Nobody was seen in an office or outpatient within the window: every arrow would go to Nobody, so refuse it.
      if (!H.pts.some(p => p.f)) {
        const days = [90, 45, 30, 14].find(d => d !== r.window.days && handoffs(K, K.set(r, 'window.days', d)).pts.some(p => p.f));
        const why = `None of the ${n} patients with ${H.EV.art} ${H.EV.one} had an office or outpatient visit within ${H.WIN} days, so every arrow would go to Nobody.`;
        return days ? {why, fix: {path: 'window.days', value: days}} : {why, fix: {path: 'window.after', value: 'er'}};
      }
      return null;
    },
    needs: [
      'a patient-timeline strip chart (one row per member, claims as ticks over months)',
      'an event-relative window: 0 to N days after each member\'s first claim of a bill-kind group (window.after, window.days; the format\'s window is calendar months only)',
      'a directed link that is not a member self-join: from the member\'s facility for that event (the facility bill-kind claim, not the same-day professional claim) to the node of their first office or outpatient claim in that window, weighted by patients',
      'a sink node for "no follow-up" (members with no such claim)',
      'join: path (hover a strip row to light its handoff edge, hover a node to filter the strips)',
    ],
    height: 554,
    render(el, K, recipe) {
      const r = recipe || this.recipe, {pts, late, end, EV, WIN} = handoffs(K, r), dot = r.draw.mark === 'dot';
      const TK = K.KEYS[r.links.to];
      pts.sort((a, b) => (!!b.f - !!a.f) || a.from.localeCompare(b.from, 'en', {numeric: true}) || a.eT - b.eT);
      const nF = pts.filter(p => p.f).length, nG = pts.length - nF;
      const set = new Set(pts.map(p => p.m)), sub = K.R.filter(q => set.has(q.m));
      const byKey = new Map();
      for (const k of new Set([r.links.from, r.links.to])) for (const n of K.relate(sub, {node: k, via: null}).nodes) byKey.set(n.key, n);
      const ids = []; pts.forEach(p => { if (!ids.includes(p.from)) ids.push(p.from); });
      pts.forEach(p => { if (p.f && !ids.includes(p.to)) ids.push(p.to); });
      const nodeOf = id => byKey.get(id);
      const nodes = [...byKey.values()].filter(n => ids.includes(n.key)).map(n => n.key); // relate order: paid, high first
      const count = new Map(); for (const p of pts) { const k = p.from + '>' + p.to; count.set(k, (count.get(k) || 0) + 1); }
      const links = [...count].map(([k, w]) => { const [a, b] = k.split('>'); return {a, b, w}; });
      const starts = new Map(); pts.forEach(p => starts.set(p.from, (starts.get(p.from) || 0) + 1));
      const nTo = new Set(pts.filter(p => p.f).map(p => p.to)).size;
      const full = id => { const n = nodeOf(id); return n ? n.name : id; };
      let W0 = 900; // card width, set on each draw
      const nm = id => { if (id === 'none') return 'Nobody'; const n = full(id); if (id.startsWith('provider:')) return /^Dr\. /.test(n) ? n.split(' ').pop() : n.split(' ')[0]; return K.short(n, W0 < 420 ? 14 : 20); };
      const NEXT = 'office or outpatient visit';
      const lead = !pts.length ? `No patient had ${EV.art} ${EV.one} early enough to judge.`
        : (nG ? `${nG} of ${pts.length} had no ${NEXT} within ${WIN} days` : `All ${pts.length} had an ${NEXT} within ${WIN} days`)
        + (nF && nG ? `; the other ${nF} ${nF === 1 ? 'was' : 'were'} seen next by ${nTo} ${nTo === 1 ? TK.one : TK.many}.` : nF ? `, ${nF === 1 ? 'seen' : 'all seen'} next by ${nTo} ${nTo === 1 ? TK.one : TK.many}.` : '.')
        + (late ? ` ${late} more came too late to watch for ${WIN} days.` : '');
      // greedy word wrap for svg text (about 5.9 px per character at 10.5 px)
      const wrap = (txt, w, cw = 5.9) => { const out = []; let line = ''; for (const word of txt.split(' ')) { const t = line ? line + ' ' + word : word; if (t.length * cw > w && line) { out.push(line); line = word; } else line = t; } if (line) out.push(line); return out; };
      // the strip legend: the event, other claims of its kind, then every other kind drawn
      const kinds = [...new Set(pts.flatMap(p => p.rs.map(q => q.kg)))].filter(g => g !== EV.kg).sort((a, b) => a - b);
      const legItems = [[`<tspan fill="${K.KCOL[EV.kg]}">■</tspan> first ${EV.one}`, 8 + EV.one.length], [`<tspan fill="${K.KCOL[EV.kg]}">●</tspan> other ${EV.claim} claim`, 14 + EV.claim.length]]
        .concat(kinds.map(g => [`<tspan fill="${K.KCOL[g]}">●</tspan> ${g === 2 ? 'ER' : K.KNAMES[g].toLowerCase()}`, 3 + K.KNAMES[g].length]));
      let focus = null, pin = null, key = '', pos = null;
      const hit = (p, f) => !f ? true : f.t === 'pt' ? p.m === f.m : f.t === 'from' ? p.from === f.id : f.t === 'to' ? p.to === f.id : (p.from === f.a && p.to === f.b);

      const svg = K.stage(el, (svg, W, H) => {
        W0 = W; const wide = W >= 620, f = pin || focus;
        const SW = wide ? Math.round(W * .52) - 8 : W - 16;
        const capL = wrap(lead, SW), legL = []; let cur = [], cw = 0;
        for (const [m, n] of legItems) { if (cw && (cw + n + 2) * 4.9 > SW) { legL.push(cur); cur = []; cw = 0; } cur.push(m); cw += n + 2; }
        if (cur.length) legL.push(cur);
        const extra = (capL.length - 1 + legL.length - 1) * 14, y0 = (wide ? 80 : 78) + extra;
        const S = wide ? {x0: 8, x1: Math.round(W * .52), y0, y1: H - 14} : {x0: 8, x1: W - 8, y0, y1: 78 + Math.round((H - 14) * .54) - 64};
        const N = wide ? {x0: S.x1 + 28, x1: W - 12, y0: 76, y1: H - 24} : {x0: 14, x1: W - 14, y0: S.y1 + 64, y1: H - 14};
        const tx = t => S.x0 + 4 + t / end * (S.x1 - S.x0 - 12), rh = Math.min(16, (S.y1 - S.y0 - 44) / Math.max(1, pts.length));
        const ry = i => S.y0 + 20 + (i < nF ? 0 : 22) + i * rh;
        const inc = id => links.filter(l => l.b === id).reduce((s, l) => s + l.w, 0);
        const nodeR = id => id === 'none' ? 9 + Math.sqrt(nG) * 2.6 : 5 + Math.sqrt(count.size && (starts.get(id) || inc(id))) * 3;
        const items = [...nodes, 'none'], rad = items.map(nodeR);
        const nk = [W, H].join();
        if (nk !== key) {
          key = nk;
          const nodeObjs = items.map(id => ({key: 'n' + id, id}));
          const ix = new Map(items.map((id, i) => [id, nodeObjs[i]]));
          const L = links.filter(l => l.a !== l.b).map(l => ({a: ix.get(l.a), b: ix.get(l.b), w: l.w}));
          const box = {x0: N.x0 + 28, x1: N.x1 - 28, y0: N.y0 + 8, y1: N.y1 - 8};
          // count arrows that run through the middle of a node they don't belong to; if any do, try other starting layouts and keep the cleanest
          const cross = P => { let c = 0; for (const l of L) { const a = P[nodeObjs.indexOf(l.a)], b = P[nodeObjs.indexOf(l.b)], dx = b.x - a.x, dy = b.y - a.y, dd = dx * dx + dy * dy || 1;
            P.forEach((q, i) => { if (nodeObjs[i] === l.a || nodeObjs[i] === l.b) return; const t = Math.max(0, Math.min(1, ((q.x - a.x) * dx + (q.y - a.y) * dy) / dd)); if (Math.hypot(a.x + t * dx - q.x, a.y + t * dy - q.y) < rad[i] * .7) c++; }); } return c; };
          let P = K.force(nodeObjs, L, box, null, rad, 400, {rep: 1.2, gx: .01, gy: .02}), best = cross(P);
          for (let seed = 1; best && seed <= 16; seed++) {
            const rnd = K.seeded(seed * 7919), prev = new Map(nodeObjs.map(o => [o.key, {x: box.x0 + rnd() * (box.x1 - box.x0), y: box.y0 + rnd() * (box.y1 - box.y0)}]));
            const Q = K.force(nodeObjs, L, box, prev, rad, 400, {rep: 1.2, gx: .01, gy: .02}), c = cross(Q);
            if (c < best) { best = c; P = Q; }
          }
          pos = new Map(items.map((id, i) => [id, P[i]]));
        }
        let s = '';
        // month axis
        const mstep = wide ? 3 : 6;
        for (let i = 0; i < K.NM; i += mstep) s += `<text x="${tx(i * 31)}" y="${S.y0 + 4}" text-anchor="${i ? 'middle' : 'start'}" style="fill:var(--muted);font-size:10px">${K.mLab(i).replace(/ 20/, " '")}</text><line x1="${tx(i * 31)}" x2="${tx(i * 31)}" y1="${S.y0 + 10}" y2="${S.y1 - 2}" stroke="var(--line)" stroke-dasharray="2 4"/>`;
        let ly = 20;
        s += `<text x="${S.x0}" y="${ly}" style="font-weight:600;fill:var(--ink)">${pts.length} patients, one row each, from their first ${K.esc(EV.one)}</text>`;
        for (const t of capL) s += `<text x="${S.x0}" y="${ly += 14}" style="fill:var(--ink2);font-size:10.5px">${K.esc(t)}</text>`;
        s += `<text x="${S.x0}" y="${ly += 14}" style="fill:var(--muted);font-size:10.5px">${wide || W >= 560 ? `band = the next ${WIN} days (dashed: no visit in it) · ◯ first office or outpatient visit` : `band = ${WIN} days after · ◯ next office/outpatient visit`}</text>`;
        for (const l of legL) s += `<text x="${S.x0}" y="${ly += 14}" style="fill:var(--ink2);font-size:10.5px">${l.join('  ')}</text>`;
        // group labels
        if (nF) s += `<text x="${S.x1 - 4}" y="${ry(0) - 4}" text-anchor="end" style="font-weight:600;fill:var(--ink);font-size:11px">${nF} followed up</text>`;
        if (nG) s += `<text x="${S.x1 - 4}" y="${ry(nF) - 5}" text-anchor="end" style="font-weight:600;fill:var(--ink);font-size:11px">${nG} with no follow-up</text>`;
        // rows
        pts.forEach((p, i) => {
          const y = ry(i) + rh / 2, on = hit(p, f), dim = on ? 1 : .14, h = Math.min(10, Math.max(4, rh - 2));
          s += `<g data-pt="${i}" style="cursor:pointer" opacity="${dim}">`;
          s += `<rect x="${S.x0}" y="${ry(i)}" width="${S.x1 - S.x0}" height="${rh}" fill="transparent"/>`;
          s += `<rect x="${tx(p.eT)}" y="${y - h / 2}" width="${tx(p.eT + WIN) - tx(p.eT)}" height="${h}" rx="2" fill="${p.f ? 'var(--accent-soft)' : 'none'}" stroke="${p.f ? 'none' : 'var(--muted)'}" stroke-dasharray="${p.f ? '' : '2 2'}" stroke-opacity=".7"/>`;
          for (const q of p.rs) { if (q === p.e) continue; const c = K.KCOL[q.kg]; s += `<circle cx="${tx(tOf(q))}" cy="${y}" r="${q === p.f ? 3.4 : 2}" fill="${q === p.f ? 'var(--panel)' : c}" stroke="${q === p.f ? K.KCOL[0] : 'none'}" stroke-width="1.6"/>`; }
          s += `<rect x="${tx(p.eT) - 3.2}" y="${y - 3.2}" width="6.4" height="6.4" fill="${K.KCOL[EV.kg]}"/>`;
          s += `</g>`;
        });
        // network
        const nx = N.x0 - (wide ? 0 : 6);
        s += `<text x="${nx}" y="${N.y0 - 46}" style="font-weight:600;fill:var(--ink)">Which ${K.esc(TK.one)} saw them next</text>`;
        s += `<text x="${nx}" y="${N.y0 - 32}" style="fill:var(--muted);font-size:10.5px">arrow = next visit, not a referral · width = patients</text>`;
        s += `<text x="${nx}" y="${N.y0 - 18}" style="fill:var(--ink2);font-size:10px"><tspan fill="${K.KCOL[EV.kg]}">◯</tspan> ${K.esc(EV.fac)} · ${dot ? 'main payer' : 'ring'}: ${K.payers().map(j => `<tspan fill="${K.payCol(j)}">■</tspan> ${K.esc(K.payName(j))}`).join(' ')}</text>`;
        for (const l of links) {
          const fe = f && f.t === 'pt' ? pts.find(p => p.m === f.m) : null, on = !f || hit({m: -1, from: l.a, to: l.b}, fe ? {t: 'edge', a: fe.from, b: fe.to} : f);
          const a = pos.get(l.a), b = pos.get(l.b), gap = l.b === 'none', col = gap ? 'var(--muted)' : K.KCOL[0], sw = 1 + l.w * (gap ? .55 : 1.4);
          if (l.a === l.b) { // seen next at the same place: a loop above the node
            const rr = nodeR(l.a), x1 = a.x - rr * .6, x2 = a.x + rr * .6, yy = a.y - rr * .8;
            s += `<g data-e="${l.a}>${l.b}" style="cursor:pointer" opacity="${on ? 1 : .12}"><path d="M${x1} ${yy}C${x1 - 14} ${yy - 30} ${x2 + 14} ${yy - 30} ${x2} ${yy}" fill="none" stroke="${col}" stroke-opacity=".7" stroke-width="${sw}"/></g>`;
            continue;
          }
          const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1, ra = nodeR(l.a), rb = nodeR(l.b);
          const x1 = a.x + dx / d * ra, y1 = a.y + dy / d * ra, x2 = b.x - dx / d * (rb + 4), y2 = b.y - dy / d * (rb + 4);
          s += `<g data-e="${l.a}>${l.b}" style="cursor:pointer" opacity="${on ? 1 : .12}"><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-opacity="${gap ? .55 : .7}" stroke-width="${sw}" stroke-dasharray="${gap ? '4 3' : ''}" stroke-linecap="round"/><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="transparent" stroke-width="12"/><path d="M${x2} ${y2}l${-dx / d * 7 - dy / d * 3.5} ${-dy / d * 7 + dx / d * 3.5}l${dy / d * 7} ${-dx / d * 7}z" fill="${col}" opacity=".8"/></g>`;
        }
        // labels: first free spot of below, above, right, left; avoid other labels and nodes
        const boxes = items.map(id => { const p = pos.get(id), q = nodeR(id) + (starts.has(id) ? 3 : 0); return {x0: p.x - q, x1: p.x + q, y0: p.y - q, y1: p.y + q}; });
        const over = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1, placed = [], labAt = new Map();
        for (const id of [...items].sort((a, b) => starts.has(b) - starts.has(a))) {
          const p = pos.get(id), q = nodeR(id) + (starts.has(id) ? 3 : 0), w = nm(id).length * 6.2 + 2, me = items.indexOf(id);
          const cand = [[p.x, p.y + q + 13, 'middle'], [p.x, p.y - q - 5, 'middle'], [p.x + q + 4, p.y + 4, 'start'], [p.x - q - 4, p.y + 4, 'end'], [p.x, p.y + q + 25, 'middle'], [p.x, p.y - q - 17, 'middle']];
          const bx = ([x, y, a]) => { const x0 = a === 'middle' ? x - w / 2 : a === 'start' ? x : x - w; return {x0, x1: x0 + w, y0: y - 10, y1: y + 2}; };
          const ok = c => { const b = bx(c); return b.x0 >= 2 && b.x1 <= W - 2 && b.y0 >= N.y0 - 10 && b.y1 <= H - 2 && !placed.some(o => over(b, o)) && !boxes.some((o, i) => i !== me && over(b, o)); };
          let c = cand.find(ok);
          if (!c) { c = cand[0].slice(); const b = bx(c); c[0] += Math.max(0, 2 - b.x0) - Math.max(0, b.x1 - (W - 2)); } // keep a label that has no free spot inside the card
          placed.push(bx(c)); labAt.set(id, c);
        }
        for (const id of items) {
          const p = pos.get(id), rr = nodeR(id), isE = starts.has(id), nOn = !f || pts.some(q => hit(q, f) && (q.from === id || q.to === id));
          const n = id === 'none' ? null : nodeOf(id);
          s += `<g data-n="${id}" style="cursor:pointer" opacity="${nOn ? 1 : .2}">`;
          s += id === 'none' ? `<circle cx="${p.x}" cy="${p.y}" r="${rr}" fill="var(--panel)" stroke="var(--muted)" stroke-width="1.4" stroke-dasharray="3 3"/><text x="${p.x}" y="${p.y + 3.5}" text-anchor="middle" style="fill:var(--ink2);font-weight:600;font-size:11px">${nG}</text>`
            : dot ? `<circle cx="${p.x}" cy="${p.y}" r="${rr}" fill="${K.payCol(n.mainPy)}" stroke="var(--panel)"/>` : K.payRing(p.x, p.y, rr, n);
          if (isE) s += `<circle cx="${p.x}" cy="${p.y}" r="${rr + 3}" fill="none" stroke="${K.KCOL[EV.kg]}" stroke-width="1.8"/>`;
          s += `<circle cx="${p.x}" cy="${p.y}" r="${rr + 6}" fill="transparent"/>`;
          const [lx, ly2, la] = labAt.get(id);
          s += `<text x="${lx}" y="${ly2}" text-anchor="${la}" style="fill:var(--ink);font-size:10.5px;font-weight:${isE ? 700 : 500};paint-order:stroke;stroke:var(--panel);stroke-width:3px">${K.esc(nm(id))}</text></g>`;
        }
        K.mount(svg, s);
      });
      const tipFor = (e, t) => {
        if (t.pt != null) { const p = pts[t.pt]; K.tip(e, `<b>${K.esc(K.KEYS.member.name(p.m))}</b>${K.esc(EV.claim)} ${K.mLab(p.e.mo)} at ${K.esc(full(p.from))} (facility)<br>${p.f ? 'Next: ' + K.esc(full(p.to)) + ' after ' + (p.fT - p.eT) + ' days' : 'No office or outpatient visit in ' + WIN + ' days'}<br>${p.rs.length} claims in all`); }
        else if (t.e) { const [a, b] = t.e.split('>'), w = count.get(t.e); K.tip(e, `<b>${K.esc(full(a))} → ${b === 'none' ? 'nobody' : K.esc(full(b))}</b>${w} patient${w > 1 ? 's' : ''} ${b === 'none' ? 'with no office or outpatient visit in ' + WIN + ' days' : 'seen next there (a next visit, not a recorded referral)'}`); }
        else { const id = t.n, out = pts.filter(p => p.from === id), inn = pts.filter(p => p.to === id); K.tip(e, id === 'none' ? `<b>No follow-up</b>${nG} of ${pts.length} patients` : `<b>${K.esc(full(id))}</b>${out.length ? K.esc(EV.fac) + ' for ' + out.length + ' first visits · ' + out.filter(p => !p.f).length + ' without follow-up' : ''}${out.length && inn.length ? '<br>' : ''}${inn.length ? 'Saw ' + inn.length + ' patient' + (inn.length > 1 ? 's' : '') + ' next' : ''}`); }
      };
      const read = e => { const g = e.target.closest('[data-pt],[data-e],[data-n]'); if (!g) return null; const d = g.dataset; return d.pt != null ? {t: {pt: +d.pt}, f: {t: 'pt', m: pts[+d.pt].m}} : d.e ? {t: {e: d.e}, f: (([a, b]) => ({t: 'edge', a, b}))(d.e.split('>'))} : {t: {n: d.n}, f: d.n === 'none' ? {t: 'to', id: 'none'} : (starts.has(d.n) ? {t: 'from', id: d.n} : {t: 'to', id: d.n})}; };
      const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
      svg.addEventListener('pointermove', e => { const h = read(e); if (!same(h && h.f, focus)) { focus = h && h.f; svg.redraw(); } if (h) tipFor(e, h.t); else K.hideTip(); });
      svg.addEventListener('pointerleave', () => { focus = null; K.hideTip(); svg.redraw(); });
      svg.addEventListener('click', e => { const h = read(e); pin = h && !same(pin, h.f) ? h.f : null; svg.redraw(); });
    },
  };
})());
