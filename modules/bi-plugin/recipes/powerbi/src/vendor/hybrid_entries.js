// ---- skye-loom.js
// Skye: the handoff loom. Providers are warp threads (lanes on a timeline, each a strip chart of
// its claims); every time a patient's next claim is with a different provider, a weft thread is woven
// from the old lane at the old date to the new lane at the new date. Above, the handoffs per month as
// bars; drag across them to set a window, and the lanes' bars on the right recount to that window.
// v2: the lane key, what the threads follow, the thread weight, the ticks, the side measure and the
// starting window are all read from the recipe.
(function () {
  // handoffs for a recipe: each followed thing (patient, diagnosis) has its claims in date order,
  // and a thread is woven wherever the lane changes.
  const trace = (K, r) => {
    const by = K.KEYS[r.nodes.by], via = K.KEYS[r.links.via], min = r.links.min || 1;
    const ids = [...new Set(K.R.map(x => x[by.col]))].sort((a, b) => (a > b) - (a < b)), laneOf = new Map(ids.map((id, i) => [id, i])), L = ids.length;
    const byV = new Map();
    for (const x of K.R) { let a = byV.get(x[via.col]); if (!a) byV.set(x[via.col], a = []); a.push(x); }
    let T = [];
    for (const a of byV.values()) {
      a.sort((x, y) => x.mo - y.mo || x.day - y.day || x.i - y.i);
      for (let k = 1; k < a.length; k++) if (a[k][by.col] !== a[k - 1][by.col]) T.push({a: a[k - 1], b: a[k], la: laneOf.get(a[k - 1][by.col]), lb: laneOf.get(a[k][by.col]), mo: a[k].mo});
    }
    const pair = new Map(), pk = t => Math.min(t.la, t.lb) * 1000 + Math.max(t.la, t.lb);
    for (const t of T) pair.set(pk(t), (pair.get(pk(t)) || 0) + 1);
    T = T.filter(t => pair.get(pk(t)) >= min);
    return {by, via, ids, L, laneOf, T, pk};
  };
  HYBRIDS.push({
    id: 'skye-loom',
    title: 'Handoff loom',
    by: {agent: 'Skye (Claude Opus)', community: 'Skye', model: 'claude-opus-5-5'},
    finding: 'About 190 handoffs (a patient’s next claim is at a different provider, not a referral; some are months apart), and the hospital is in about 75 of them; the hospital and Dr. Ivo Brandt are the heaviest pair, about 20 both ways combined, and handoffs peak in Nov 2024 (22).',
    prompt: 'Lay doctors out as lanes on a timeline with their claims as ticks, weave a thread between lanes every time a patient switches doctors, and put handoffs per month on top so I can drag across a window.',
    words: ['loom', 'lanes', 'thread', 'weave', 'handoff', 'timeline', 'brush', 'window', 'ticks'],
    recipe: {
      nodes: {by: 'provider'},
      links: {via: 'member', min: 1, as: 'next-claim', directed: true},
      place: {layout: 'lanes', x: 'day', y: 'lane'},
      draw: {mark: 'lane', ticks: 'claims', size: 'paid'},
      with: [
        {chart: 'bars', by: 'month', of: 'handoffs', join: 'brush'},
        {chart: 'bars', by: 'provider', of: 'paid', join: 'filter', where: 'window'},
      ],
      window: {by: 'month', from: 0, to: 17},
    },
    slots: [
      {path: 'nodes.by', label: 'Lanes', options: ['provider', 'practice', 'specialty']},
      {path: 'links.via', label: 'Follow one', options: ['member', 'dx']},
      {path: 'links.min', label: 'Threads between a pair, at least', options: [1, 2, 3]},
      {path: 'draw.ticks', label: 'Claims drawn as', options: ['claims', 'none']},
      {path: 'with.1.of', label: 'Side bars show', options: ['paid', 'claims', 'patients']},
      {path: 'window.from', label: 'Window starts', options: [0, 6, 12]},
    ],
    fits(r, K) {
      if (r.nodes.by === r.links.via) return {why: `${K.label(r.nodes.by)} can't be both the lanes and the thing followed.`, fix: {path: 'links.via', value: 'member'}};
      const t = trace(K, r), a = r.window.from ?? 0, b = r.window.to ?? K.NM - 1;
      if (!t.T.some(x => x.mo >= a && x.mo <= b)) return {why: 'No handoffs or moves are left in this window with this many threads required, so the loom would be empty.', fix: (r.links.min || 1) > 1 ? {path: 'links.min', value: 1} : {path: 'window.from', value: 0}};
      return null;
    },
    needs: ['links: via member as next-claim (directed handoff from one claim to the patient’s next, dated)', 'place: lanes (one row per node, order chosen to shorten links)', 'mark: lane (node drawn as a timeline strip of its claims)', 'measure: handoffs (count of links per month)', 'links drawn as dated threads between lanes, coloured by payer'],
    height: 600,
    wide: true,
    render(el, K, recipe) {
      const r = recipe || this.recipe, tr = trace(K, r), {by, via, ids, L: NL, laneOf, T, pk} = tr;
      // following a patient gives handoffs; following a diagnosis across patients gives moves (it is not one patient's handoff)
      const hw = via.col === 'm' ? 'handoffs' : 'moves', Hw = hw[0].toUpperCase() + hw.slice(1);
      const SM = K.MEAS[(r.with[1] && r.with[1].of) || 'paid'], sideKey = (r.with[1] && r.with[1].of) || 'paid';
      const showTicks = (r.draw.ticks || 'claims') !== 'none';
      const pname = p => by.name(ids[p]), plain = p => pname(p).replace(/^Dr\. /, '');
      const deg = new Array(NL).fill(0), W2 = Array.from({length: NL}, () => new Array(NL).fill(0));
      for (const t of T) { deg[t.la]++; deg[t.lb]++; W2[t.la][t.lb]++; W2[t.lb][t.la]++; }
      // lane order: start by handoff count from the middle outward, then barycentre sweeps to shorten threads
      let order = [...Array(NL).keys()].sort((x, y) => deg[y] - deg[x]);
      const mid = []; order.forEach((p, i) => (i % 2 ? mid.push(p) : mid.unshift(p))); order = mid;
      for (let it = 0; it < 40; it++) {
        const pos = new Array(NL); order.forEach((p, i) => (pos[p] = i));
        const bc = p => { let s = 0, w = 0; for (let q = 0; q < NL; q++) if (W2[p][q]) { s += pos[q] * W2[p][q]; w += W2[p][q]; } return w ? (s + pos[p] * .5) / (w + .5) : pos[p]; };
        const v = order.map(p => [p, bc(p)]); v.sort((a, b) => a[1] - b[1] || a[0] - b[0]); order = v.map(x => x[0]);
      }
      const lane = new Array(NL); order.forEach((p, i) => (lane[p] = i));
      const perMon = new Array(K.NM).fill(0); T.forEach(t => perMon[t.mo]++);
      const maxPaid = Math.max(...K.R.filter(x => !x.held).map(x => x.paid));
      const rl = x => lane[tr.laneOf.get(x[by.col])];
      let hover = null, pin = null, hT = null, win = [Math.max(0, r.window.from ?? 0), Math.min(K.NM - 1, r.window.to ?? K.NM - 1)], drag = null, geo = null;
      const inWin = mo => mo >= win[0] && mo <= win[1];

      const svg = K.stage(el, (svg, W, H) => {
        const narrow = W < 560, m = {l: 10, r: narrow ? 122 : 230, t: 76, b: 58}, hx0 = m.l, hx1 = W - m.r - 8;
        const tx = mo => hx0 + (mo / K.NM) * (hx1 - hx0), xd = x => tx(x.mo + (x.day - .5) / 31);
        const LH = (H - m.t - m.b) / NL, ly = p => m.t + (lane[p] + .5) * LH, histY0 = 30, histY1 = m.t - 14;
        geo = {tx, hx0, hx1, histY0, histY1, W};
        const fi = pin ?? hover, wV = new Array(NL).fill(0), wMem = Array.from({length: NL}, () => new Set()), hin = new Array(NL).fill(0), hout = new Array(NL).fill(0);
        for (const x of K.R) if (inWin(x.mo)) { const p = tr.laneOf.get(x[by.col]); wMem[p].add(x.m); if (sideKey === 'claims') wV[p]++; else if (sideKey === 'paid' && !x.held) wV[p] += x.paid; }
        if (sideKey === 'patients') wMem.forEach((s, p) => (wV[p] = s.size));
        for (const t of T) if (inWin(t.mo)) { hout[t.la]++; hin[t.lb]++; }
        const wMax = Math.max(1, ...wV), full = win[0] === 0 && win[1] === K.NM - 1;
        // numbers for the caption: handoffs in the window, busiest pair, peak month
        const pw = new Map(); let cnt = 0;
        for (const t of T) if (inWin(t.mo)) { cnt++; pw.set(pk(t), (pw.get(pk(t)) || 0) + 1); }
        let bp = null, bw2 = 0; for (const [k, w] of pw) if (w > bw2) { bw2 = w; bp = k; }
        let pkm = win[0]; for (let mo = win[0]; mo <= win[1]; mo++) if (perMon[mo] > perMon[pkm]) pkm = mo;
        let s = '';
        // month grid and labels
        for (let mo = 0; mo <= K.NM; mo++) { const x = tx(mo); s += `<line x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${histY1}" y2="${H - m.b}" stroke="var(--line2)"/>`; }
        for (let mo = 0; mo < K.NM; mo += narrow ? 3 : 1) { const x = tx(mo + .5), [mn, y] = K.mLab(mo).split(' '); s += `<text x="${x.toFixed(1)}" y="${H - m.b + 16}" text-anchor="middle" style="font-size:10.5px;fill:var(--muted)">${narrow || mo % 6 ? mn : mn + ' ’' + y.slice(2)}</text>`; }
        if (narrow) s += `<text x="${tx(0)}" y="${H - m.b + 27}" style="font-size:9.5px;fill:var(--muted)">2024</text><text x="${tx(12)}" y="${H - m.b + 27}" style="font-size:9.5px;fill:var(--muted)">2025</text>`;
        // window shade
        if (!full) { const a = tx(win[0]), b = tx(win[1] + 1); s += `<rect x="${hx0}" y="${histY0 - 4}" width="${(a - hx0).toFixed(1)}" height="${H - m.b - histY0 + 4}" fill="var(--bg)" opacity=".7"/><rect x="${b.toFixed(1)}" y="${histY0 - 4}" width="${(hx1 - b).toFixed(1)}" height="${H - m.b - histY0 + 4}" fill="var(--bg)" opacity=".7"/>`; }
        // histogram of handoffs per month (and the focused lane's share)
        const hm = Math.max(1, ...perMon), bw = (hx1 - hx0) / K.NM, fMon = new Array(K.NM).fill(0);
        if (fi != null) T.forEach(t => { if (t.la === fi || t.lb === fi) fMon[t.mo]++; });
        s += perMon.map((v, mo) => { const h = v / hm * (histY1 - histY0), x = tx(mo) + bw * .14, fh = fMon[mo] / hm * (histY1 - histY0); return `<rect x="${x.toFixed(1)}" y="${(histY1 - h).toFixed(1)}" width="${(bw * .72).toFixed(1)}" height="${h.toFixed(1)}" rx="1.5" fill="${fi != null ? 'var(--line)' : inWin(mo) ? 'var(--ink2)' : 'var(--line)'}"/>` + (fh ? `<rect x="${x.toFixed(1)}" y="${(histY1 - fh).toFixed(1)}" width="${(bw * .72).toFixed(1)}" height="${fh.toFixed(1)}" rx="1.5" fill="var(--accent)"/>` : ''); }).join('');
        const pkAll = perMon.indexOf(Math.max(...perMon));
        s += `<text x="${(tx(pkAll) + bw / 2).toFixed(1)}" y="${(histY0 - 3).toFixed(1)}" text-anchor="middle" style="font-size:10.5px;font-weight:600">${fi != null ? fMon[pkAll] + '/' : ''}${perMon[pkAll]}</text>`;
        s += `<text x="${hx0}" y="12" style="font-size:11.5px;font-weight:600;fill:var(--ink)">${narrow ? Hw : Hw + ' per month'}${fi != null ? ` · <tspan style="fill:var(--accent)">${K.esc(K.short(plain(fi), narrow ? 14 : 28))}</tspan>` : ''}</text>`;
        s += `<text x="${narrow ? hx1 : W - m.r + 4}" y="${narrow ? 12 : 40}" text-anchor="${narrow ? 'end' : 'start'}" style="font-size:10.5px;fill:var(--muted)">${full ? (narrow ? 'drag a window' : 'drag to set a window') : K.mLab(win[0]) + (win[1] > win[0] ? ' – ' + K.mLab(win[1]) : '') + (narrow ? '' : ' · tap to clear')}</text>`;
        s += `<rect data-h="1" x="${hx0}" y="${histY0 - 6}" width="${hx1 - hx0}" height="${histY1 - histY0 + 12}" fill="transparent" style="cursor:ew-resize"/>`;
        // lanes: hover band, warp line
        const fset = new Set(); if (fi != null) T.forEach(t => { if (t.la === fi) fset.add(t.lb); if (t.lb === fi) fset.add(t.la); });
        for (let p = 0; p < NL; p++) {
          const y = ly(p), dim = fi != null && fi !== p && !fset.has(p);
          s += `<g data-p="${p}" opacity="${dim ? .3 : 1}"><rect x="0" y="${(y - LH / 2).toFixed(1)}" width="${W}" height="${LH.toFixed(1)}" fill="${fi === p ? 'var(--accent-soft)' : 'transparent'}"/>`;
          s += `<line x1="${hx0}" x2="${hx1}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}" stroke="var(--line)"/></g>`;
        }
        // weft threads
        const path = t => { const x1 = xd(t.a), y1 = ly(t.la), x2 = xd(t.b), y2 = ly(t.lb), my = (y1 + y2) / 2; return `M${x1.toFixed(1)} ${y1.toFixed(1)}C${x1.toFixed(1)} ${my.toFixed(1)} ${x2.toFixed(1)} ${my.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`; };
        s += T.map((t, k) => {
          const on = inWin(t.mo), foc = fi != null && (t.la === fi || t.lb === fi);
          const op = hT === k ? 1 : fi != null ? (foc && on ? .85 : .04) : on ? .42 : .06;
          return `<path d="${path(t)}" fill="none" stroke="${K.payCol(t.b.py)}" stroke-opacity="${op}" stroke-width="${hT === k ? 2.6 : foc ? 1.7 : 1.2}"/>`;
        }).join('');
        // claim ticks (paid size; held = hollow dashed), or just the two ends of each thread
        if (showTicks) s += `<g pointer-events="none">` + K.R.map(x => {
          const px = xd(x).toFixed(1), py = ly(rl(x)).toFixed(1), p = rl(x), dim = !inWin(x.mo) || (fi != null && p !== fi && !fset.has(p));
          if (x.held) return `<circle cx="${px}" cy="${py}" r="2.6" fill="var(--panel)" stroke="var(--held)" stroke-width="1" opacity="${dim ? .2 : 1}"/>`;
          return `<circle cx="${px}" cy="${py}" r="${(1.4 + Math.sqrt(x.paid / maxPaid) * Math.min(7, LH * .42)).toFixed(1)}" fill="var(--ink)" fill-opacity="${dim ? .08 : .42}" stroke="var(--panel)" stroke-width=".6"/>`;
        }).join('') + `</g>`;
        else s += `<g pointer-events="none">` + T.map(t => inWin(t.mo) && (fi == null || t.la === fi || t.lb === fi) ? [[t.a, t.la], [t.b, t.lb]].map(([x, p]) => `<circle cx="${xd(x).toFixed(1)}" cy="${ly(p).toFixed(1)}" r="2.4" fill="${K.payCol(t.b.py)}" stroke="var(--panel)" stroke-width=".6"/>`).join('') : '').join('') + `</g>`;
        // thread hit areas
        s += T.map((t, k) => inWin(t.mo) && (fi == null || t.la === fi || t.lb === fi) ? `<path data-t="${k}" d="${path(t)}" fill="none" stroke="transparent" stroke-width="7"/>` : '').join('');
        // right column: name + bar in window (the node's own chart)
        const cx0 = W - m.r + 4, cw = m.r - 14;
        s += `<text x="${cx0}" y="${m.t - 4}" style="font-size:10.5px;fill:var(--muted)">${K.esc(SM.label.toLowerCase())}${full ? '' : ' in window'}${narrow ? '' : ' · ' + hw + ' in/out'}</text>`;
        for (let p = 0; p < NL; p++) {
          const y = ly(p), dim = fi != null && fi !== p && !fset.has(p), nm = K.esc(K.short(plain(p), narrow ? 10 : 22));
          const fs = Math.min(11.5, LH * .5);
          s += `<g data-p="${p}" style="cursor:pointer" opacity="${dim ? .3 : 1}"><rect x="${cx0 - 4}" y="${(y - LH / 2).toFixed(1)}" width="${m.r}" height="${LH.toFixed(1)}" fill="transparent"/>`;
          const bh = LH * .74, bx = cx0 - 2;
          s += `<rect x="${bx}" y="${(y - bh / 2).toFixed(1)}" width="${Math.max(wV[p] / wMax * cw, wV[p] ? 1.5 : 0).toFixed(1)}" height="${bh.toFixed(1)}" rx="2" fill="${fi === p ? 'var(--accent-soft)' : 'var(--line2)'}" stroke="${fi === p ? 'var(--accent)' : 'none'}" stroke-width=".8"/>`;
          s += `<text x="${cx0 + 2}" y="${(y + fs * .36).toFixed(1)}" style="font-size:${fs.toFixed(1)}px;stroke:none;${fi === p ? 'font-weight:700;fill:var(--ink)' : ''}">${nm}</text>`;
          s += `<text x="${(cx0 + cw).toFixed(1)}" y="${(y + fs * .36).toFixed(1)}" text-anchor="end" style="font-size:${(fs - 1).toFixed(1)}px;fill:var(--muted);stroke:none">${SM.fmt(wV[p])}${narrow ? '' : ` · ${hin[p]}/${hout[p]}`}</text></g>`;
        }
        // payer key
        if (!narrow) { const PY = K.payers(); let lx = hx1 - PY.reduce((t, p) => t + 22 + K.payName(p).length * 6.4, 0); s += PY.map(p => { const x = lx; lx += 22 + K.payName(p).length * 6.4; return `<line x1="${x}" x2="${x + 12}" y1="8" y2="8" stroke="${K.payCol(p)}" stroke-width="2"/><text x="${x + 16}" y="12" style="font-size:10.5px">${K.esc(K.payName(p))}</text>`; }).join(''); }
        // definition and live caption
        s += `<text x="${hx0}" y="${H - 18}" style="font-size:10.5px;fill:var(--muted)">${K.esc(narrow ? (via.col === 'm' ? `handoff = next claim, other ${by.one}` : `move = next ${via.one} claim, other ${by.one}`) : (via.col === 'm' ? `handoff = a ${via.one}’s next claim at a different ${by.one} (not a referral; can be months apart)` : `move = a ${via.one} seen next at a different ${by.one}, whichever patient it was (can be months apart)`))}</text>`;
        const cap = bp == null ? `No ${hw} in this window.` : narrow
          ? `${cnt} ${hw} · busiest pair ${K.short(plain((bp / 1000) | 0), 11)} + ${K.short(plain(bp % 1000), 11)} (${bw2})`
          : `${cnt} ${hw} between ${NL} ${by.many}${full ? '' : ' in this window'}. Busiest pair: ${plain((bp / 1000) | 0)} and ${plain(bp % 1000)} (${bw2}). Peak month: ${K.mLab(pkm)} (${perMon[pkm]}).`;
        s += `<text x="${hx0}" y="${H - 5}" style="font-size:11px;font-weight:600;fill:var(--ink)">${K.esc(K.short(cap, narrow ? Math.floor(W / 6.1) : 200))}</text>`;
        K.mount(svg, s);
      });

      const monAt = e => { const b = svg.getBoundingClientRect(), x = e.clientX - b.left; return Math.max(0, Math.min(K.NM - 1, Math.floor((x - geo.hx0) / (geo.hx1 - geo.hx0) * K.NM))); };
      svg.addEventListener('pointerdown', e => { if (!e.target.closest('[data-h]')) return; const mo = monAt(e); drag = {a: mo, moved: false}; svg.setPointerCapture(e.pointerId); });
      svg.addEventListener('pointerup', e => {
        if (drag) { if (!drag.moved) { const mo = drag.a, full = win[0] === 0 && win[1] === K.NM - 1; win = !full ? [0, K.NM - 1] : [mo, mo]; } drag = null; svg.redraw(); return; }
        const g = e.target.closest('[data-p]'); if (g) { const p = +g.dataset.p; pin = pin === p ? null : p; } else if (!e.target.closest('[data-t]')) pin = null; svg.redraw();
      });
      svg.addEventListener('pointermove', e => {
        if (drag) { const mo = monAt(e); if (mo !== drag.a) drag.moved = true; if (drag.moved) { win = [Math.min(drag.a, mo), Math.max(drag.a, mo)]; svg.redraw(); } return; }
        const th = e.target.closest('[data-t]'), g = e.target.closest('[data-p]'), k = th ? +th.dataset.t : null, p = g ? +g.dataset.p : null;
        if (k !== hT || p !== hover) { hT = k; hover = p; svg.redraw(); }
        if (th) { const t = T[k]; K.tip(e, `<b>${K.esc(pname(t.la))} → ${K.esc(pname(t.lb))}</b>${K.esc(via.name(t.b[via.col]))} · ${K.esc(K.payName(t.b.py))}<br>${K.mLab(t.a.mo)} day ${t.a.day} → ${K.mLab(t.b.mo)} day ${t.b.day}<br>next claim ${t.b.held ? 'held' : K.usd(t.b.paid) + ' paid'}`); }
        else if (g) { const sp = by.col === 'p' ? K.esc(K.D.dict.specialty[K.R.find(x => x.p === ids[p]).sp]) + '<br>' : ''; K.tip(e, `<b>${K.esc(pname(p))}</b>${sp}${deg[p]} ${hw} in all · click to pin`); }
        else K.hideTip();
      });
      svg.addEventListener('pointerleave', () => { hover = null; hT = null; K.hideTip(); svg.redraw(); });
    },
  });
})();

// ---- skye-corona.js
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

// ---- ember-er-handoff.js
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

// ---- ember-patient-threads.js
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
    prompt: 'Give each doctor a row of dots, one per patient, grouped by how many doctors that patient sees, and let me tug on a patient to see their whole care team.',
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

// ---- bramble-payer-exit.js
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

// ---- bramble-hub-fragility.js
// Bramble: take providers out one at a time; watch money and shared-patient pairs fall at different speeds.
HYBRIDS.push({
  id: 'bramble-hub-fragility',
  title: 'Take the hubs out',
  by: {agent: 'Bramble (Claude Sonnet)', community: 'Bramble', model: 'claude-sonnet-5-5'},
  finding: 'Money falls faster than the web: removing the top 4 providers by paid leaves only 14% of paid dollars but 39% of the 44 provider pairs that share two or more patients, and strands none of the 153 patients.',
  prompt: 'Draw the doctors who share patients as a web, then pull them out one at a time, biggest paid first or most linked first, and show a waterfall of the money that goes with them next to the share of links left.',
  words: ['take out', 'knock out', 'remove', 'one at a time', 'hubs', 'fragile', 'what is left', 'waterfall'],
  recipe: {
    nodes: {by: 'provider'},
    links: {via: 'member', min: 2},
    place: {x: 'forces', y: 'forces'},
    draw: {mark: 'ring'},
    size: 'paid',
    with: [{chart: 'waterfall', by: 'provider', of: 'paid', join: 'path'}, {chart: 'line', by: 'step', of: 'links', join: 'path'}],
    remove: {by: 'paid', upto: 4},
  },
  slots: [
    {path: 'nodes.by', label: 'Nodes', options: ['provider', 'practice', 'specialty', 'dx']},
    {path: 'links.via', label: 'Linked by', options: ['member', 'dx', 'chapter']},
    {path: 'links.min', label: 'At least', options: [1, 2, 3]},
    {path: 'remove.by', label: 'Remove first', options: ['paid', 'links', 'patients', 'claims']},
    {path: 'remove.upto', label: 'Removed', options: [2, 4, 6, 8]},
    {path: 'draw.mark', label: 'Drawn as', options: ['ring', 'dot']},
  ],
  fits(r, K) {
    const cap = s => s[0].toUpperCase() + s.slice(1);
    if (r.nodes.by === r.links.via) return {why: `${cap(K.label(r.nodes.by))} can't be linked by themselves.`, fix: {path: 'links.via', value: 'member'}};
    const G = K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW: r.links.min || 1});
    if (!G.links.length) {
      const one = K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW: 1}).links.length;
      return {why: `No two ${K.KEYS[r.nodes.by].many} share ${r.links.min} or more ${K.KEYS[r.links.via].many}, so there is no web to take apart.`, fix: one ? {path: 'links.min', value: 1} : {path: 'links.via', value: 'member'}};
    }
    const upto = (r.remove && r.remove.upto) || 0;
    if (upto >= G.nodes.length) return {why: `Removing ${upto} of the ${G.nodes.length} ${K.KEYS[r.nodes.by].many} leaves nothing to look at.`, fix: {path: 'remove.upto', value: 2}};
    return null;
  },
  needs: [
    'join: path (a step slider shared by network and chart: nodes up to step k are removed from the network, the chart marks step k)',
    'removal order as a setting: remove.by names a measure (paid, patients, claims) or links (degree); remove.upto is the starting step',
    'waterfall chart whose bars are coloured by each provider\'s main payer',
    'derived readouts per step: share of paid left, share of links left, patients with no provider left',
  ],
  height: 620,
  render(el, K, recipe) {
    const r = recipe || this.recipe, NK = K.KEYS[r.nodes.by], VK = K.KEYS[r.links.via], minW = r.links.min || 1, ring = r.draw.mark !== 'dot';
    const G = K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW}), N = G.nodes, tot = N.reduce((s, n) => s + n.paid, 0), STEPS = Math.min(10, N.length - 1), NL = G.links.length;
    const memAll = new Map(); K.R.forEach(x => { let s = memAll.get(x.m); if (!s) memAll.set(x.m, s = new Set()); s.add(x[NK.col]); });
    const MEA = {paid: n => n.paid, links: n => n.deg, patients: n => n.mem.size, claims: n => n.cl + n.held};
    const BTN = {paid: 'Biggest paid first', links: 'Most links first', patients: 'Most patients first', claims: 'Most claims first'};
    const primary = r.remove && r.remove.by && r.remove.by !== 'links' ? r.remove.by : 'paid', modes = [primary, 'links'];
    const orders = {}; modes.forEach(o => { orders[o] = [...N].sort((a, b) => MEA[o](b) - MEA[o](a) || b.paid - a.paid); });
    const stat = (ord, k) => { const gone = new Set(ord.slice(0, k).map(n => n.id)); return {paid: tot ? 1 - ord.slice(0, k).reduce((s, n) => s + n.paid, 0) / tot : 1, links: NL ? G.links.filter(l => !gone.has(l.a.id) && !gone.has(l.b.id)).length / NL : 0, strand: [...memAll.values()].filter(s => [...s].every(p => gone.has(p))).length, gone}; };
    const S = {}; for (const o in orders) S[o] = Array.from({length: STEPS + 1}, (_, k) => stat(orders[o], k));
    const pairs = minW === 1 ? `pairs sharing a ${VK.one}` : `pairs sharing ${minW}+ ${VK.many}`;
    const nm = n => n.name.replace(/^Dr\. /, '');
    const mark = (x, y, rad, n) => ring ? K.donut(x, y, rad, n.py, K.payers().map(K.payCol)) : `<circle cx="${x}" cy="${y}" r="${rad}" fill="${K.payCol(n.mainPy)}" stroke="var(--panel)"/>`;
    let mode = r.remove && r.remove.by ? r.remove.by : 'paid', k = Math.min((r.remove && r.remove.upto) || 4, STEPS), hov = null, hk = null, pos = null, lastKey = '';
    const svg = K.stage(el, (svg, W, H) => {
      const wide = W >= 720, m = 12, ord = orders[mode], st = S[mode][k], rank = new Map(ord.map((n, i) => [n, i + 1]));
      const nb = wide ? {x0: m, x1: W * .46, y0: 62, y1: H - 14} : {x0: m, x1: W - m, y0: 62, y1: Math.min(H * .47, 280)};
      const cb = wide ? {x0: W * .46 + 52, x1: W - m - 8, y0: 92, y1: H - 86} : {x0: 42, x1: W - m - 8, y0: nb.y1 + 72, y1: H - 86};
      const big = N.length > 25, mx = Math.max(1e-9, ...N.map(n => n.paid)), rad = N.map(n => (big ? 4 : 5) + Math.sqrt(n.paid / mx) * (big ? (wide ? 14 : 11) : wide ? 18 : 15));
      const key = [nb.x1 - nb.x0 | 0, nb.y1 - nb.y0 | 0].join();
      if (key !== lastKey) { lastKey = key; pos = new Map(); const P = K.force(N, G.links, nb, null, rad, 300, big ? {rep: .2, gx: .07, gy: .1} : {rep: .5}); if (big) K.dodge(P, rad, nb); P.forEach((p, i) => pos.set(N[i], p)); }
      let s = `<text x="${m}" y="16" style="font-weight:600;fill:var(--ink)">Shared-${K.esc(VK.one)} web · remove ${K.esc(NK.many)} in order</text>`;
      // order toggle
      const bwid = W < 300 ? 110 : 120;
      modes.forEach((id, i) => { const x = m + i * (bwid + 8); s += `<g data-mode="${id}" style="cursor:pointer"><rect x="${x}" y="26" width="${bwid}" height="22" rx="11" fill="${mode === id ? 'var(--accent-soft)' : 'none'}" stroke="${mode === id ? 'var(--accent)' : 'var(--line)'}"/><text x="${x + bwid / 2}" y="41" text-anchor="middle" style="fill:var(--ink);font-weight:${mode === id ? 700 : 400}">${BTN[id]}</text></g>`; });
      // links
      s += G.links.map(l => { const a = pos.get(l.a), b = pos.get(l.b), dead = st.gone.has(l.a.id) || st.gone.has(l.b.id), on = hov && (l.a === hov || l.b === hov); return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${on ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${dead ? .07 : on ? .8 : NL > 80 ? .16 : .28}" stroke-width="${Math.min(4, .6 + Math.sqrt(l.w) * .5)}" ${dead ? 'stroke-dasharray="2 3"' : ''}/>`; }).join('');
      // nodes (labels placed after, skipping any that would hit one already placed)
      const labs = [];
      N.forEach((n, i) => {
        const p = pos.get(n), dead = st.gone.has(n.id), rr = rad[i], rk = rank.get(n), act = hov === n || hk === rk;
        s += `<g data-n="${i}" style="cursor:pointer">`;
        s += dead ? `<circle cx="${p.x}" cy="${p.y}" r="${rr}" fill="var(--panel)" stroke="var(--muted)" stroke-dasharray="3 3"/>${rk <= STEPS && rr >= 6 ? `<text x="${p.x}" y="${p.y + 3.5}" text-anchor="middle" style="fill:var(--muted);font-weight:600">${rk}</text>` : ''}` : mark(p.x, p.y, rr, n) + (act ? `<circle cx="${p.x}" cy="${p.y}" r="${rr + 3}" fill="none" stroke="var(--accent)" stroke-width="2"/>` : '');
        s += `<circle cx="${p.x}" cy="${p.y}" r="${Math.max(rr, 10)}" fill="transparent"/></g>`;
        const pri = act ? 0 : dead ? (rk === k ? 1 : rk <= 3 ? 5 : 9) : rk <= 6 ? 2 + rk / 10 : 9;
        if (pri < 9) labs.push({n, p, r: rr, dead, pri, t: K.short(nm(n), wide ? 22 : 15)});
      });
      const boxes = N.map((n, i) => { const p = pos.get(n); return {x0: p.x - rad[i], x1: p.x + rad[i], y0: p.y - rad[i], y1: p.y + rad[i]}; });
      const hit = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0, placed = [];
      labs.sort((a, b) => a.pri - b.pri).forEach(l => {
        const w = l.t.length * 6.4, mid = (nb.x0 + nb.x1) / 2;
        for (const left of [l.p.x > mid, l.p.x <= mid]) {
          const x0 = left ? l.p.x - l.r - 4 - w : l.p.x + l.r + 4, bx = {x0, x1: x0 + w, y0: l.p.y - 8, y1: l.p.y + 6};
          if (bx.x0 < 2 || bx.x1 > nb.x1 + m || placed.some(q => hit(q, bx)) || boxes.some((q, j) => N[j] !== l.n && hit(q, bx))) continue;
          placed.push(bx);
          s += `<text x="${left ? x0 + w : x0}" y="${l.p.y + 4}" text-anchor="${left ? 'end' : 'start'}" style="paint-order:stroke;stroke:var(--panel);stroke-width:3px;font-weight:600;fill:${l.dead ? 'var(--muted)' : 'var(--ink)'}">${K.esc(l.t)}</text>`;
          break;
        }
      });
      // waterfall
      const bw = (cb.x1 - cb.x0) / STEPS, X = i => cb.x0 + i * bw, Y = v => cb.y1 - v * (cb.y1 - cb.y0);
      s += `<text x="${wide ? cb.x0 - 40 : m}" y="${wide ? 16 : nb.y1 + 22}" style="font-weight:600;fill:var(--ink)">What is left after each removal</text>`;
      s += `<text x="${wide ? cb.x0 - 40 : m}" y="${wide ? 34 : nb.y1 + 38}" style="fill:var(--ink2)">Bars: paid removed at each step</text>`;
      s += `<text x="${wide ? cb.x0 - 40 : m}" y="${wide ? 48 : nb.y1 + 52}" style="fill:var(--ink2)">Line: ${K.esc(pairs)} left</text>`;
      [0, .25, .5, .75, 1].forEach(v => s += `<line x1="${cb.x0}" x2="${cb.x1}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)" stroke-dasharray="2 4"/><text x="${cb.x0 - 5}" y="${Y(v) + 3.5}" text-anchor="end" style="fill:var(--muted)">${v * 100}%</text>`);
      for (let i = 0; i < STEPS; i++) {
        const a = S[mode][i].paid, b = S[mode][i + 1].paid, n = ord[i], on = i + 1 <= k, cur = i + 1 === k, h = hk === i + 1;
        s += `<g data-step="${i + 1}" style="cursor:pointer"><rect x="${X(i)}" y="${cb.y0 - 10}" width="${bw}" height="${cb.y1 - cb.y0 + 20}" fill="${h || cur ? 'var(--accent-soft)' : 'transparent'}"/>`
          + `<rect x="${X(i) + bw * .18}" y="${Y(a)}" width="${bw * .64}" height="${Math.max(1, Y(b) - Y(a))}" fill="${K.payCol(n.mainPy)}" opacity="${on ? 1 : .3}"/>`
          + (i + 1 <= k ? `<line x1="${X(i) + bw * .82}" x2="${X(i + 1) + bw * .18}" y1="${Y(b)}" y2="${Y(b)}" stroke="var(--muted)"/>` : '')
          + `<text x="${X(i) + bw / 2}" y="${cb.y1 + 14}" text-anchor="middle" style="fill:${cur ? 'var(--ink)' : 'var(--muted)'};font-weight:${cur ? 700 : 400}">${i + 1}</text></g>`;
        const t = nm(n).split(' ')[0].slice(0, 12), bh = Y(b) - Y(a), bx = X(i) + bw / 2, by = (Y(a) + Y(b)) / 2, tx = 'style="fill:#fff;font-weight:700;font-size:9px;stroke:none;pointer-events:none"';
        if (i < 3 && bh > 12 && t.length * 5.4 < bw * .64 - 2) s += `<text x="${bx}" y="${by + 3.5}" text-anchor="middle" ${tx}>${K.esc(t)}</text>`;
        else if (i < 3 && bh > t.length * 5.4 + 6) s += `<text transform="translate(${bx + 3} ${by}) rotate(-90)" text-anchor="middle" ${tx}>${K.esc(t)}</text>`;
      }
      const pts = S[mode].slice(1).map((q, i) => `${X(i) + bw / 2},${Y(q.links)}`);
      s += `<polyline points="${X(0)},${Y(1)} ${pts.join(' ')}" fill="none" stroke="var(--ink)" stroke-width="1.8" stroke-linejoin="round"/>`;
      pts.forEach((p, i) => s += `<circle cx="${p.split(',')[0]}" cy="${p.split(',')[1]}" r="${i + 1 === k ? 4.5 : 2.5}" fill="${i + 1 === k ? 'var(--ink)' : 'var(--panel)'}" stroke="var(--ink)" stroke-width="1.4" style="pointer-events:none"/>`);
      s += `<text x="${cb.x0 + 4}" y="${cb.y1 + 30}" style="fill:var(--ink2)">${K.esc(NK.many)} removed →</text>`;
      // live readout: the key numbers for this recipe and step
      const ry = H - (wide ? 12 : 8), rx = wide ? cb.x0 - 40 : m;
      s += `<text x="${rx}" y="${ry - 28}" style="fill:var(--ink)"><tspan style="font-weight:700">${k} of ${N.length} ${K.esc(NK.many)} removed:</tspan> ${Math.round((1 - st.paid) * 100)}% of paid gone</text>`
        + `<text x="${rx}" y="${ry - 14}" style="fill:var(--ink)">${Math.round(st.links * 100)}% of the ${NL} ${K.esc(pairs)} left</text>`
        + `<text x="${rx}" y="${ry}" style="fill:var(--ink2)">${st.strand} of ${memAll.size} patients with no ${K.esc(NK.one)} left</text>`;
      K.mount(svg, s);
    });
    svg.addEventListener('pointermove', e => {
      const gn = e.target.closest('[data-n]'), gs = e.target.closest('[data-step]'), ord = orders[mode];
      const h = gn ? N[+gn.dataset.n] : gs ? ord[+gs.dataset.step - 1] : null, q = gn ? ord.indexOf(h) + 1 : gs ? +gs.dataset.step : null;
      if (h !== hov || (q || null) !== hk) { hov = h; hk = q || null; svg.redraw(); }
      if (h) K.tip(e, `<b>${K.esc(h.name)}</b>${K.usd(h.paid)} paid · ${(tot ? h.paid / tot * 100 : 0).toFixed(1)}% of all<br>${h.deg} ${K.esc(pairs)} · ${h.mem.size} patients<br>${q && q <= STEPS ? 'step ' + q + ' in this order' : 'beyond step ' + STEPS}`); else K.hideTip();
    });
    svg.addEventListener('pointerleave', () => { hov = hk = null; K.hideTip(); svg.redraw(); });
    svg.addEventListener('click', e => {
      const md = e.target.closest('[data-mode]'), gs = e.target.closest('[data-step]'), gn = e.target.closest('[data-n]');
      if (md) mode = md.dataset.mode; else if (gs) { const q = +gs.dataset.step; k = k === q ? q - 1 : q; } else if (gn) { const q = orders[mode].indexOf(N[+gn.dataset.n]) + 1; if (q > STEPS) return; k = k === q ? q - 1 : q; } else return;
      svg.redraw();
    });
  },
});

// ---- rivet-knockout.js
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

// ---- opus-scatter-net.js
// Reference entry for the v2 contract: every slot is read from the recipe, so a piece change redraws it.
HYBRIDS.push({
  id: 'opus-scatter-net',
  title: 'Scatter that keeps its links',
  by: {agent: 'DERPY-Claude (cloud)', community: 'The Green', model: 'claude-opus-5-5'},
  finding: 'Providers who share patients with more others tend to be paid more (rank correlation 0.64 across 21 providers); the hospital leads on both.',
  prompt: 'Plot doctors by how many others they have shared patients with against how much they were paid, and keep the links between them drawn.',
  words: ['scatter', 'plot', 'against', 'axis', 'axes', 'keep the links', 'correlation'],
  recipe: {nodes: {by: 'provider'}, links: {via: 'member', min: 1}, place: {x: 'links', y: 'paid'}, draw: {mark: 'ring'}, size: 'paid'},
  slots: [
    {path: 'nodes.by', label: 'Nodes', options: ['provider', 'practice', 'specialty', 'dx', 'chapter']},
    {path: 'links.via', label: 'Linked by', options: ['member', 'dx', 'provider', 'payer']},
    {path: 'links.min', label: 'At least', options: [1, 2, 3, 5]},
    {path: 'place.x', label: 'Across', options: ['links', 'paid', 'patients', 'claims', 'avg']},
    {path: 'place.y', label: 'Up', options: ['paid', 'patients', 'claims', 'avg', 'links']},
    {path: 'draw.mark', label: 'Drawn as', options: ['ring', 'dot']},
  ],
  fits(r, K) {
    if (r.nodes.by === r.links.via) return {why: `${K.label(r.nodes.by)} can't be linked by themselves.`, fix: {path: 'links.via', value: 'member'}};
    if (r.place.x === r.place.y) return {why: 'Across and up are the same measure, so every dot sits on one diagonal.', fix: {path: 'place.y', value: r.place.x === 'paid' ? 'links' : 'paid'}};
    const graph = (x, v, m) => K.relate(K.R, {node: x.nodes.by, via: v, minW: m}), min = r.links.min || 1;
    if (!graph(r, r.links.via, min).links.length) {
      const N = K.KEYS[r.nodes.by], V = K.KEYS[r.links.via], why = min > 1 ? `No two ${N.many} share ${min} or more ${V.many}, so the scatter would have no links to keep.` : `No two ${N.many} share a ${V.one} (each ${V.one} belongs to only one ${N.one}), so the scatter would have no links to keep.`;
      const tries = [[['links.via', 'member']], [['links.via', 'member'], ['links.min', 1]], [['links.min', 1]]].filter(t => t.some(([p, v]) => K.get(r, p) !== v));
      const apply = t => t.reduce((q, [p, v]) => K.set(q, p, v), r), ok = tries.find(t => { const q = apply(t); return graph(q, q.links.via, q.links.min || 1).links.length; }) || tries[0];
      return ok.length === 1 ? {why, fix: {path: ok[0][0], value: ok[0][1]}} : {why, label: 'Link by shared patients instead', fix: {set: ok.map(([path, value]) => ({path, value}))}};
    }
    return null;
  },
  needs: [],
  height: 400,
  wide: true,
  render(el, K, recipe) {
    const r = recipe || this.recipe, MX = K.MEAS[r.place.x], MY = K.MEAS[r.place.y], N = K.KEYS[r.nodes.by];
    const G = K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW: r.links.min || 1});
    const rk = v => { const o = v.map((x, i) => [x, i]).sort((a, b) => a[0] - b[0]), out = new Array(v.length); let i = 0; while (i < o.length) { let j = i; while (j + 1 < o.length && o[j + 1][0] === o[i][0]) j++; for (let k = i; k <= j; k++) out[o[k][1]] = (i + j) / 2; i = j + 1; } return out; };
    const rho = (() => { const a = rk(G.nodes.map(MX.f)), b = rk(G.nodes.map(MY.f)), n = a.length, m = (n - 1) / 2; let p = 0, x = 0, y = 0; for (let i = 0; i < n; i++) { p += (a[i] - m) * (b[i] - m); x += (a[i] - m) ** 2; y += (b[i] - m) ** 2; } return x && y ? p / Math.sqrt(x * y) : null; })();
    const big = G.nodes.length > 25;
    let hover = null;
    const svg = K.stage(el, (svg, W, H) => {
      const m = {l: 58, r: 16, t: 40, b: 34}, mx = Math.max(1, ...G.nodes.map(n => n.paid));
      const X = K.numScale(G.nodes.map(MX.f), m.l + 12, W - m.r - 12, MX.log), Y = K.numScale(G.nodes.map(MY.f), H - m.b - 10, m.t + 10, MY.log);
      const rad = G.nodes.map(n => (big ? 3 : 5) + Math.sqrt(n.paid / mx) * (big ? 9 : 13)), P = G.nodes.map(n => ({x: X.f(MX.f(n)), y: Y.f(MY.f(n))}));
      K.dodge(P, rad, {x0: m.l, x1: W - m.r, y0: m.t, y1: H - m.b});
      const at = new Map(G.nodes.map((n, i) => [n, i])), fn = hover != null ? G.nodes[hover] : null;
      let s = `<text x="${m.l}" y="14" style="fill:var(--ink);font-weight:600">${G.nodes.length} ${K.esc(N.many)}, ${G.links.length} links · rank correlation ${rho == null ? 'n/a' : rho.toFixed(2)}</text>`;
      s += `<g>${(W < 500 ? X.ticks.filter((v, i) => i % 2 === 0) : X.ticks).map(v => `<text x="${X.f(v)}" y="${H - 16}" text-anchor="middle" style="fill:var(--muted)">${MX.fmt(v)}</text>`).join('')}${Y.ticks.map(v => `<line x1="${m.l}" x2="${W - m.r}" y1="${Y.f(v)}" y2="${Y.f(v)}" stroke="var(--line)" stroke-dasharray="2 4"/><text x="${m.l - 6}" y="${Y.f(v) + 4}" text-anchor="end" style="fill:var(--muted)">${MY.fmt(v)}</text>`).join('')}</g>`;
      s += `<text x="${W - m.r}" y="${H - 2}" text-anchor="end" style="font-weight:600">${K.esc(MX.label)}${MX.log ? ' (log)' : ''} →</text><text x="${m.l}" y="${m.t - 8}" style="font-weight:600">↑ ${K.esc(MY.label)}${MY.log ? ' (log)' : ''}</text>`;
      if (W >= 500) s += `<text x="${W - m.r}" y="${m.t - 8}" text-anchor="end" style="fill:var(--muted)">dots nudged apart where they overlap</text>`;
      s += G.links.map(l => { const a = P[at.get(l.a)], b = P[at.get(l.b)], on = fn && (l.a === fn || l.b === fn); return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${on ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${on ? .8 : fn ? .04 : G.links.length > 200 ? .06 : .16}" stroke-width="${Math.min(5, .7 + Math.sqrt(l.w))}"/>`; }).join('');
      s += G.nodes.map((n, i) => `<g data-i="${i}" style="cursor:pointer" opacity="${fn && fn !== n && !fn.nb.has(n.id) ? .25 : 1}">${r.draw.mark === 'dot' ? `<circle cx="${P[i].x}" cy="${P[i].y}" r="${rad[i]}" fill="${K.payCol(n.mainPy)}" stroke="var(--panel)"/>` : K.payRing(P[i].x, P[i].y, rad[i], n)}${n.held ? `<circle cx="${P[i].x}" cy="${P[i].y}" r="${rad[i] + 3}" fill="none" stroke="var(--held)" stroke-dasharray="3 3"/>` : ''}<circle cx="${P[i].x}" cy="${P[i].y}" r="${Math.max(rad[i], 10)}" fill="transparent"/></g>`).join('');
      // labels: the biggest few (or the hovered one). Each takes the first free spot (right, left, above, below);
      // one that would sit on another label or on a dot is dropped, and fewer are tried when the chart is narrow.
      const cand = fn ? [fn] : G.nodes.slice(0, W < 500 ? 1 : 2), boxes = [], dots = G.nodes.map((n, i) => ({x0: P[i].x - rad[i] - (n.held ? 4 : 1), x1: P[i].x + rad[i] + (n.held ? 4 : 1), y0: P[i].y - rad[i] - (n.held ? 4 : 1), y1: P[i].y + rad[i] + (n.held ? 4 : 1)}));
      const hit = (a, c) => a.x0 < c.x1 && c.x0 < a.x1 && a.y0 < c.y1 && c.y0 < a.y1;
      s += cand.map(n => {
        const i = at.get(n), t = K.short(n.name.replace(/^Dr\. /, ''), W < 500 ? 16 : 24), w = t.length * 6.9 + 2, rr = rad[i] + 4, p = P[i];
        const spots = [['start', p.x + rr, p.y + 4], ['end', p.x - rr, p.y + 4], ['middle', p.x, p.y - rr - 3], ['middle', p.x, p.y + rr + 11]];
        const box = ([a, x, y]) => { const x0 = a === 'middle' ? x - w / 2 : a === 'start' ? x : x - w; return {x0, x1: x0 + w, y0: y - 12, y1: y + 4}; };
        const free = sp => { const q = box(sp); return q.x0 >= 2 && q.x1 <= W - 2 && q.y0 >= m.t - 4 && q.y1 <= H - m.b + 4 && !boxes.some(o => hit(q, o)) && !dots.some((o, j) => j !== i && hit(q, o)); };
        const sp = spots.find(free) || (fn ? spots[0] : null); if (!sp) return '';
        boxes.push(box(sp));
        return `<text x="${sp[1]}" y="${sp[2]}" text-anchor="${sp[0]}" style="font-weight:600;fill:var(--ink);paint-order:stroke;stroke:var(--panel);stroke-width:3px">${K.esc(t)}</text>`;
      }).join('');
      K.mount(svg, s);
    });
    svg.addEventListener('pointermove', e => { const g = e.target.closest('[data-i]'), i = g ? +g.dataset.i : null; if (i !== hover) { hover = i; svg.redraw(); } if (g) { const n = G.nodes[i]; K.tip(e, `<b>${K.esc(n.name)}</b>${K.usd(n.paid)} paid · ${n.deg} links · ${n.mem.size} patients`); } else K.hideTip(); });
    svg.addEventListener('pointerleave', () => { hover = null; K.hideTip(); svg.redraw(); });
  },
});

// ---- wick-code-twins.js
// Wick: diagnosis codes as a web of shared patients, beside what each code was paid.
// The odd value is the stray spelling 'f32.a ' (lower case, trailing space, blank description).
// Merging folds it into F32.A; the web glides to match, and a click on a bar selects its code.
// v2: the node key, the link key, the minimum weight, the node size, the bar measure and the merge switch are pieces.
HYBRIDS.push({
  id: 'wick-code-twins',
  title: 'Codes that share patients',
  by: {agent: 'Wick (Claude Haiku)', community: 'Wick', model: 'claude-haiku-5-5'},
  finding: 'The stray code \'f32.a \' is one $76 chain with a blank description, for a patient already under F32.A; merged, F32.A goes from $6,439 to $6,515 paid with the same 15 patients, and the web goes from 33 nodes and 72 links to 32 and 70.',
  prompt: 'Show the diagnosis codes as a web of shared patients next to bars of what each was paid, merge the misspelled duplicates, and show me what clicking a bar changes.',
  words: ['web', 'twin', 'twins', 'stray', 'merge', 'duplicate', 'spelling', 'share patients'],
  recipe: {
    nodes: {by: 'dx', merge: 'on'},
    links: {via: 'member', min: 1},
    place: {x: 'forces', y: 'forces'},
    draw: {mark: 'ring'},
    size: 'patients',
    with: [{chart: 'bars', by: 'nodes', of: 'paid', join: 'select'}], // by: 'nodes' = one bar per node, whatever the nodes are
  },
  slots: [
    {path: 'nodes.by', label: 'Nodes', options: ['dx', 'chapter', 'specialty', 'practice', 'provider']},
    {path: 'links.via', label: 'Linked by', options: ['member', 'provider', 'practice', 'payer']},
    {path: 'links.min', label: 'At least', options: [1, 2, 3]},
    {path: 'size', label: 'Sized by', options: ['patients', 'paid', 'claims']},
    {path: 'with.0.of', label: 'Bars show', options: ['paid', 'claims', 'patients']},
    {path: 'nodes.merge', label: 'Stray spellings', options: ['on', 'off']},
  ],
  fits(r, K) {
    const N = K.KEYS[r.nodes.by], V = K.KEYS[r.links.via];
    if (r.nodes.by === r.links.via) return {why: `${K.label(r.nodes.by)} can't be linked by themselves.`, fix: {path: 'links.via', value: 'member'}};
    // nodes.merge only matters for diagnosis codes; for any other node key it is ignored, so it never refuses.
    const G = K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW: r.links.min || 1});
    if (!G.links.length) {
      const why = `No two ${N.many} share a ${V.one} at this setting, so there is nothing to connect.`;
      return r.links.via !== 'member' ? {why, fix: {path: 'links.via', value: 'member'}} : {why, fix: {path: 'links.min', value: 1}};
    }
    return null;
  },
  needs: [
    'normalised diagnosis key: trim and upper-case, so "f32.a " joins F32.A',
    'morph on merge: a merged node glides into its twin and fades, and the twin link drops out',
    'dictionary check: flag a code with a blank description (f32.a has none)',
  ],
  wide: true,
  height: 560,
  render(el, K, recipe) {
    const r = recipe || this.recipe, by = r.nodes.by, isDx = by === 'dx', N = K.KEYS[by], V = K.KEYS[r.links.via], vcol = V.col, ncol = N.col;
    const minW = r.links.min || 1, of = r.with[0].of, sizeKey = r.size || 'patients';
    const noun = isDx ? 'code' : N.one, nouns = isDx ? 'codes' : N.many, cap1 = s => s.charAt(0).toUpperCase() + s.slice(1);
    const DX = K.D.dict.dx, DESC = K.D.dxdesc, PY = K.payers();
    const NG = '(not given)', canon = c => c.trim() && c !== NG ? c.trim().toUpperCase() : c;
    const stray = id => isDx && !!id.trim() && id !== NG && id !== id.trim().toUpperCase();
    const twin = key => by + ':' + key.slice(by.length + 1).trim().toUpperCase();
    const plain = n => K.short(String(n.name).replace(/^Dr\. /, ''), 20);
    const label = n => stray(n.id) ? n.id.trim() + ' stray' : isDx ? n.id : plain(n);
    const sizeOf = n => sizeKey === 'paid' ? n.paid : sizeKey === 'claims' ? n.cl + n.held : n.mem.size;
    const parts = n => of === 'claims' ? n.pc : of === 'patients' ? [n.mem.size] : n.py;
    const partCol = j => of === 'patients' ? 'var(--ink2)' : K.payCol(j);
    const fmtV = of === 'paid' ? K.usd : K.int;
    const ofWord = of === 'paid' ? 'paid' : of === 'claims' ? 'paid claims' : 'patients';

    // One grouping of K.R by the node key. norm: trim and upper-case the code first (diagnosis codes only).
    // Held chains count toward patients and links, never toward paid.
    const build = norm => {
      const map = new Map(), viaSets = new Map();
      for (const row of K.R) {
        const id = isDx ? (norm ? canon(DX[row.dx]) : DX[row.dx]) : row[ncol];
        let n = map.get(id);
        if (!n) map.set(id, n = {id, key: by + ':' + id, name: isDx ? id : N.name(id), held: 0, cl: 0, paid: 0, mem: new Set(), py: new Array(K.NP).fill(0), pc: new Array(K.NP).fill(0), desc: '', deg: 0, nb: new Map(), idx: 0});
        n.mem.add(row.m);
        if (row.held) n.held++; else { n.cl++; n.paid += row.paid; n.py[row.py] += row.paid; n.pc[row.py]++; }
        if (isDx && !n.desc && DESC[row.dx]) n.desc = DESC[row.dx];
        let set = viaSets.get(row[vcol]); if (!set) viaSets.set(row[vcol], set = new Set()); set.add(n);
      }
      const nodes = [...map.values()].sort((a, b) => b.paid - a.paid);
      nodes.forEach((n, i) => n.idx = i);
      const L = new Map();
      for (const set of viaSets.values()) { const a = [...set]; for (let i = 0; i < a.length; i++) for (let j = i + 1; j < a.length; j++) {
        const x = Math.min(a[i].idx, a[j].idx), y = Math.max(a[i].idx, a[j].idx), k = x * 100000 + y;
        L.set(k, (L.get(k) || 0) + 1);
      } }
      const links = [];
      for (const [k, w] of L) { if (w < minW) continue; const A = nodes[Math.floor(k / 100000)], B = nodes[k % 100000]; links.push({a: A, b: B, w}); A.deg++; B.deg++; A.nb.set(B.id, w); B.nb.set(A.id, w); }
      return {nodes, links, byKey: new Map(nodes.map(n => [n.key, n]))};
    };
    const MAXS = Math.max(...build(true).nodes.map(sizeOf), ...(isDx ? build(false).nodes.map(sizeOf) : [0])) || 1;
    const rad = n => 4.5 + Math.sqrt(sizeOf(n) / MAXS) * 11;

    const strayRows = isDx ? K.R.filter(row => stray(DX[row.dx])) : [];
    const strayCodes = [...new Set(strayRows.map(row => DX[row.dx]))];
    const strayPaid = strayRows.filter(row => !row.held).reduce((a, row) => a + row.paid, 0);
    const target = strayCodes.length ? strayCodes[0].trim().toUpperCase() : null;

    let mode = r.nodes.merge !== 'off', G = build(mode), cur = new Map(), ghosts = new Map(), tok = 0, sel = null, hover = null, size = '', svg = null;

    const FO = {rep: .25, gx: .2, gy: .22}; // stronger pull to the centre keeps small components off the walls
    const geom = (W, H) => {
      if (W >= 760) return {net: {x0: 14, x1: W * .58, y0: 44, y1: H - 14}, bars: {x0: W * .62, x1: W - 12, y0: 44, y1: H - 14, hy: 14}};
      const m = H * .5;
      return {net: {x0: 10, x1: W - 10, y0: 44, y1: m - 10}, bars: {x0: 10, x1: W - 10, y0: m + 44, y1: H - 8, hy: m + 14}};
    };
    const relayout = g => {
      const L = K.force(G.nodes, G.links, g.net, cur.size ? cur : null, G.nodes.map(rad), 260, FO);
      cur = new Map(G.nodes.map((n, i) => [n.key, L[i]]));
    };

    const draw = (svgEl, W, H) => {
      const g = geom(W, H), sz = W + 'x' + H;
      if (sz !== size) { size = sz; if (cur._raf) cancelAnimationFrame(cur._raf); relayout(g); }
      const fn = G.byKey.get(sel || hover) || null, nb = fn ? fn.nb : null;
      const maxBar = Math.max(...G.nodes.map(n => parts(n).reduce((a, b) => a + b, 0))) || 1, P = n => cur.get(n.key) || {x: 0, y: 0}, net = g.net, b = g.bars;
      let s = '';
      s += `<text x="${net.x0}" y="14" style="font-weight:600;fill:var(--ink)">${fn ? K.esc(label(fn)) + ' links ' + fn.deg + ' ' + K.esc(nouns) : K.esc(cap1(nouns)) + ' linked when they share a ' + K.esc(V.one)}</text>`;
      const fit = (...tiers) => tiers.find(t => t.length * 5.9 <= net.x1 - net.x0 - 4) || tiers[tiers.length - 1];
      const sub = fn ? `${fn.mem.size} patients · ${K.usd(fn.paid)} paid` : fit(`Dot size is ${sizeKey} · link width is shared ${V.many} · ring = payer (key at the bars) · dashed = held chains, not counted`, `Size = ${sizeKey} · line = shared ${V.many} · ring = payer · dashed = held`, `Size = ${sizeKey} · line = shared ${V.many} · dashed = held`);
      s += `<text x="${net.x0}" y="30" style="font-size:10.5px">${K.esc(sub)}</text>`;
      for (const l of G.links) {
        const a = cur.get(l.a.key), c = cur.get(l.b.key); if (!a || !c) continue;
        const on = fn && (l.a === fn || l.b === fn);
        s += `<line x1="${a.x}" y1="${a.y}" x2="${c.x}" y2="${c.y}" stroke="${on ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${on ? .85 : fn ? .05 : .16}" stroke-width="${Math.min(4.5, .6 + Math.sqrt(l.w) * .9).toFixed(2)}"/>`;
      }
      for (const [k, old] of ghosts) { const p = cur.get(k); if (p) s += `<circle cx="${p.x}" cy="${p.y}" r="${rad(old)}" fill="none" stroke="var(--muted)" stroke-dasharray="2 2"/>`; }
      s += G.nodes.map(n => {
        const p = P(n), rr = rad(n), dim = fn && n !== fn && !nb.has(n.id);
        return `<g data-k="${K.esc(n.key)}" style="cursor:pointer" opacity="${dim ? .22 : 1}">${K.payRing(p.x, p.y, rr, n)}${n.held ? `<circle cx="${p.x}" cy="${p.y}" r="${rr + 3}" fill="none" stroke="var(--held)" stroke-dasharray="3 3"/>` : ''}<circle cx="${p.x}" cy="${p.y}" r="${Math.max(rr, 10)}" fill="transparent"/></g>`;
      }).join('');
      // labels: top 4 by paid (or the focused node), each at the first free spot right, left, below, above
      const labs = fn ? [fn] : G.nodes.slice(0, 4), placed = [];
      const nbox = G.nodes.map(n => { const p = P(n), rr = rad(n) + (n.held ? 3 : 0); return {n, x0: p.x - rr, x1: p.x + rr, y0: p.y - rr, y1: p.y + rr}; });
      const over = (a, c) => a.x0 < c.x1 && c.x0 < a.x1 && a.y0 < c.y1 && c.y0 < a.y1;
      s += labs.map(n => {
        const p = P(n), rr = rad(n) + (n.held ? 3 : 0), t = label(n), w = t.length * 7 + 2;
        const cand = [[p.x + rr + 4, p.y + 4, 'start'], [p.x - rr - 4, p.y + 4, 'end'], [p.x, p.y + rr + 13, 'middle'], [p.x, p.y - rr - 5, 'middle'], [p.x + rr + 2, p.y - rr - 3, 'start'], [p.x - rr - 2, p.y - rr - 3, 'end'], [p.x + rr + 2, p.y + rr + 11, 'start'], [p.x - rr - 2, p.y + rr + 11, 'end']];
        const bx = ([x, y, a]) => { const x0 = a === 'middle' ? x - w / 2 : a === 'start' ? x : x - w; return {x0, x1: x0 + w, y0: y - 11, y1: y + 3}; };
        const ok = c => { const q = bx(c); return q.x0 >= net.x0 && q.x1 <= net.x1 && q.y0 >= 34 && q.y1 <= net.y1 + 10 && !placed.some(o => over(q, o)) && !nbox.some(o => o.n !== n && over(q, o)); };
        const c = cand.find(ok) || cand.find(c => { const q = bx(c); return q.x0 >= net.x0 && q.x1 <= net.x1; }) || cand[0];
        placed.push(bx(c));
        return `<text x="${c[0]}" y="${c[1]}" text-anchor="${c[2]}" style="font-weight:600;fill:var(--ink);paint-order:stroke;stroke:var(--panel);stroke-width:3px">${K.esc(t)}</text>`;
      }).join('');

      // bars: top 12 by the measure, the selected node if it falls outside, and one row for the rest
      const LW = isDx ? 84 : 142, VW = 56, bx = b.x0 + LW + 4, bw = b.x1 - bx - VW - 6;
      const legend = of === 'patients' ? `<tspan fill="var(--ink2)">■</tspan> patients, not split by payer` : PY.map(j => `<tspan fill="${K.payCol(j)}">■</tspan> ${K.esc(K.payName(j))}`).join('  ');
      const tot = n => parts(n).reduce((a, c) => a + c, 0);
      s += `<text x="${b.x0}" y="${b.hy}" style="font-weight:600;fill:var(--ink)">${K.esc(cap1(ofWord))} by ${K.esc(noun)}${of === 'patients' ? '' : ', stacked by payer'}</text><text x="${b.x0}" y="${b.hy + 16}">${legend}</text>`;
      const ranked = G.nodes.slice().sort((a, c) => tot(c) - tot(a)), top = ranked.slice(0, 12), rows = top.slice();
      if (fn && !top.includes(fn)) rows.push(fn);
      const rest = G.nodes.filter(n => !rows.includes(n)), items = rows.map(n => ({n}));
      if (rest.length) items.push({rest: rest.length, v: of === 'patients' ? null : rest.reduce((a, n) => a + tot(n), 0)});
      const rh = Math.min(22, (b.y1 - b.y0) / items.length), bh = rh * .56;
      items.forEach((it, i) => {
        const y = b.y0 + i * rh + rh / 2;
        if (it.rest) {
          s += `<text x="${b.x0}" y="${y + 4}" style="fill:var(--muted)">+ ${it.rest} other ${K.esc(nouns)}</text>${it.v == null ? '' : `<text x="${b.x1}" y="${y + 4}" text-anchor="end" style="fill:var(--muted)">${fmtV(it.v)}</text>`}`;
          return;
        }
        const n = it.n, on = n === fn;
        s += `<g data-k="${K.esc(n.key)}" style="cursor:pointer" opacity="${fn && !on ? .45 : 1}">`
          + (on ? `<rect x="${b.x0 - 4}" y="${y - rh / 2}" width="${b.x1 - b.x0 + 8}" height="${rh}" rx="4" fill="var(--accent-soft)"/>` : '')
          + `<rect x="${b.x0}" y="${y - rh / 2}" width="${b.x1 - b.x0}" height="${rh}" fill="transparent"/>`
          + `<text x="${b.x0}" y="${y + 4}" style="fill:${on ? 'var(--accent)' : 'var(--ink)'};font-weight:${on ? 700 : 500}">${K.esc(label(n))}</text>`;
        let x = bx;
        parts(n).forEach((v, j) => { const w = v / maxBar * bw; if (w > 0) { s += `<rect x="${x.toFixed(1)}" y="${(y - bh / 2).toFixed(1)}" width="${w.toFixed(1)}" height="${bh.toFixed(1)}" rx="1.5" fill="${partCol(j)}"/>`; x += w; } });
        s += `<text x="${b.x1}" y="${y + 4}" text-anchor="end" style="fill:var(--ink2)">${fmtV(tot(n))}</text></g>`;
      });
      K.mount(svgEl, s);
    };

    // Toolbar at the top of el (the merge switch and what it changes); the drawing fills the rest of el.
    el.style.display = 'flex'; el.style.flexDirection = 'column';
    const bar = document.createElement('div');
    bar.style.cssText = 'flex:none;display:flex;align-items:center;gap:4px 10px;flex-wrap:wrap;font-size:12.5px;color:var(--ink2);padding:8px 10px 0';
    const host = document.createElement('div');
    host.style.cssText = 'flex:1 1 auto;min-height:0';
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.style.cssText = 'border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:3px 11px;cursor:pointer;font-size:13px';
    const sync = () => {
      btn.setAttribute('aria-pressed', String(mode));
      btn.textContent = 'Merging stray spellings: ' + (mode ? 'on' : 'off');
      btn.style.color = mode ? 'var(--accent)' : 'var(--ink2)';
      btn.style.borderColor = mode ? 'var(--accent)' : 'var(--line)';
    };
    // live caption: the key numbers for this recipe
    const live = document.createElement('div');
    live.style.cssText = 'flex:1 0 100%;font-weight:600;color:var(--ink)';
    const caption = () => {
      const tn = isDx ? G.byKey.get('dx:' + target) : null, total = G.nodes.reduce((a, n) => a + n.paid, 0);
      live.textContent = `${G.nodes.length} ${nouns}, ${G.links.length} links, ${K.usd(total)} paid.` + (tn ? ` ${target} has $${K.int(tn.paid)} paid and ${tn.mem.size} patients.` : '');
    };
    const note = document.createElement('span');
    if (isDx && strayCodes.length) note.textContent = `${strayCodes.map(c => `'${c}'`).join(', ')}: ${strayRows.length} chain, ${K.usd(strayPaid)} paid. Merged, it joins ${target}.`;
    bar.append(live);
    if (isDx && strayCodes.length) bar.append(btn, note);
    el.append(bar, host);
    sync(); caption();

    // Switching the merge morphs the web: the stray node glides into F32.A and fades out (or the reverse).
    const setMode = norm => {
      mode = norm; sync();
      const old = G, next = build(norm), g = geom(svg.clientWidth, svg.clientHeight);
      const L = K.force(next.nodes, next.links, g.net, cur, next.nodes.map(rad), 260, FO);
      const tgt = new Map(next.nodes.map((n, i) => [n.key, L[i]]));
      const start = new Map(cur), gone = new Map();
      for (const n of next.nodes) if (!start.has(n.key)) start.set(n.key, {...(start.get(twin(n.key)) || tgt.get(n.key))});
      for (const n of old.nodes) if (!tgt.has(n.key)) { gone.set(n.key, n); tgt.set(n.key, {...(tgt.get(twin(n.key)) || start.get(n.key))}); }
      sel = next.byKey.has(sel) ? sel : (sel && next.byKey.has(twin(sel)) ? twin(sel) : null);
      G = next; ghosts = gone; cur = start; hover = null; caption();
      const my = ++tok;
      K.tween(cur, tgt, 700, () => svg.redraw());
      setTimeout(() => {
        if (my !== tok) return;
        for (const k of [...cur.keys()]) if (!G.byKey.has(k)) cur.delete(k);
        ghosts = new Map(); svg.redraw();
      }, 760);
    };
    btn.onclick = () => setMode(!mode);

    svg = K.stage(host, draw);
    const info = n => `<b>${K.esc(label(n))}</b>${isDx ? K.esc(n.desc || 'No description in the dictionary') : ''}`
      + `<br>${K.usd(n.paid)} paid · ${n.mem.size} patients · ${n.deg} linked ${K.esc(nouns)}`
      + (n.held ? `<br>${n.held} held chain${n.held > 1 ? 's' : ''} set aside, not counted` : '')
      + (stray(n.id) ? `<br>Stray spelling of ${K.esc(n.id.trim().toUpperCase())}, ${mode ? 'merged into it' : 'kept apart'} right now.` : '');
    svg.addEventListener('pointermove', e => {
      const g = e.target.closest('[data-k]'), n = g ? G.byKey.get(g.dataset.k) : null;
      if ((n ? n.key : null) !== hover) { hover = n ? n.key : null; svg.redraw(); }
      if (n) K.tip(e, info(n)); else K.hideTip();
    });
    svg.addEventListener('pointerleave', () => { hover = null; K.hideTip(); svg.redraw(); });
    svg.addEventListener('click', e => {
      const g = e.target.closest('[data-k]'), k = g ? g.dataset.k : null;
      sel = k && G.byKey.has(k) && sel !== k ? k : null;
      svg.redraw();
    });
  },
});

// ---- opus-bars-open.js
// Bars that open into the network they're made of (first shown on the hybrids lab page).
// v2: bars key, node key, link key, minimum, measure, window and mark all come from the recipe.
HYBRIDS.push({
  id: 'opus-bars-open',
  title: 'Bars that open into their network',
  by: {agent: 'DERPY-Claude (cloud)', community: 'The Green', model: 'claude-opus-5-5'},
  finding: 'Family medicine’s eight providers barely share patients with each other (one pair), yet 44 of their patients also show up at the acute care hospital.',
  prompt: 'Show money paid by specialty as bars split into their doctors, and let me open a bar into a web of the doctors who share patients, with lines to the other specialties that see the same people.',
  words: ['bars', 'bar chart', 'open', 'drill', 'break down', 'split', 'inside each bar', 'network inside'],
  recipe: {nodes: {by: 'provider'}, links: {via: 'member', min: 1}, place: {x: 'forces', y: 'forces'}, draw: {mark: 'dot'}, size: 'paid',
    with: [{chart: 'bars', by: 'specialty', of: 'paid', join: 'open'}],
    window: {by: 'month', from: 0, to: 17}},
  slots: [
    {path: 'with.0.by', label: 'Bars', options: ['specialty', 'practice', 'chapter', 'kind']},
    {path: 'nodes.by', label: 'Opens into', options: ['provider', 'practice', 'dx', 'specialty']},
    {path: 'links.via', label: 'Linked by shared', options: ['member', 'dx', 'provider', 'payer']},
    {path: 'links.min', label: 'At least', options: [1, 2, 3, 5]},
    {path: 'with.0.of', label: 'Bar length', options: ['paid', 'claims']},
    {path: 'window.from', label: 'From month', options: [0, 6, 12]},
    {path: 'draw.mark', label: 'Drawn as', options: ['dot', 'ring']},
  ],
  // Is there any link to draw at all? A link is two nodes of one bar sharing a value of V, or an opened node sharing one with another bar.
  // Looks at every bar and every node in the window (the drawing only shows the biggest few, so this never refuses a form that could draw one).
  linked(r, K, min) {
    const B = K.KEYS[r.with[0].by].col, N = K.KEYS[r.nodes.by].col, V = K.KEYS[r.links.via].col, w0 = r.window ? r.window.from || 0 : 0, w1 = r.window && r.window.to != null ? r.window.to : K.NM - 1;
    const bars = new Map(), BV = new Map(), add = (m, k, v) => { let t = m.get(k); if (!t) m.set(k, t = new Set()); t.add(v); };
    for (const x of K.R) { if (x.mo < w0 || x.mo > w1) continue; let nm = bars.get(x[B]); if (!nm) bars.set(x[B], nm = new Map()); add(nm, x[N], x[V]); add(BV, x[B], x[V]); }
    const inter = (a, b) => { let w = 0; for (const v of a) if (b.has(v)) w++; return w; };
    for (const [b, nm] of bars) {
      const sets = [...nm.values()];
      for (let i = 0; i < sets.length; i++) { for (let j = i + 1; j < sets.length; j++) if (inter(sets[i], sets[j]) >= min) return true; for (const [q, qs] of BV) if (q !== b && inter(sets[i], qs) >= min) return true; }
    }
    return false;
  },
  // the refusal alone (no fix): {why} or null
  check(r, K) {
    const B = r.with[0].by, N = r.nodes.by, V = r.links.via, min = r.links.min || 1;
    if (B === N) return {why: `Each bar is already one ${K.KEYS[B].one}, so it can't be split into ${K.KEYS[N].many}.`, pf: [['nodes.by', B === 'provider' ? 'practice' : 'provider']]};
    if (V === N) return {why: `${K.label(N)} can't be linked by sharing themselves.`, pf: [['links.via', 'member']]};
    if (V === B) return {why: `Bars of ${K.KEYS[B].many} can't be linked by shared ${K.KEYS[B].many}, because a bar is exactly one of them.`, pf: [['links.via', 'member']]};
    if (V === 'dx' && B === 'chapter') return {why: 'Each diagnosis sits in exactly one chapter, so no two chapters can share a diagnosis.', pf: [['links.via', 'member']]};
    if (V === 'payer' && min > K.NP) return {why: `There are only ${K.NP} payers, so no two things can share ${min} of them.`, pf: [['links.min', 1]]};
    if (!this.linked(r, K, min)) return min > 1 && this.linked(r, K, 1) ? {why: `No two ${K.KEYS[N].many} share ${min} or more ${K.KEYS[V].many}, so no link could ever be drawn.`, pf: [['links.min', 1]]}
      : {why: `A ${K.KEYS[V].one} belongs to only one ${K.KEYS[N].one} and one ${K.KEYS[B].one} here, so no link could ever be drawn.`, pf: [['links.via', 'member']]};
    return null;
  },
  fits(r, K) {
    const bad = this.check(r, K); if (!bad) return null;
    const apply = f => f.reduce((q, [p, v]) => K.set(q, p, v), r), good = f => !this.check(apply(f), K);
    // the plain fix if it works; otherwise the first single change that does, then the first pair (a new key plus linking by patients)
    const sl = h => h.slots.filter(s => ['nodes.by', 'with.0.by', 'links.via', 'links.min'].includes(s.path));
    const singles = sl(this).flatMap(s => s.options.map(o => [[s.path, o]])).filter(f => K.get(r, f[0][0]) !== f[0][1]);
    const pairs = sl(this).flatMap(s => s.options.map(o => [[s.path, o], ['links.via', 'member']])).filter(f => f[0][0] !== 'links.via' && K.get(r, f[0][0]) !== f[0][1]);
    const fix = [bad.pf, ...singles, ...pairs].find(good) || bad.pf;
    return fix.length === 1 ? {why: bad.why, fix: {path: fix[0][0], value: fix[0][1]}}
      : {why: bad.why, label: fix.some(([p]) => p === 'links.via') ? 'Link by shared patients instead' : 'Change both pieces', fix: {set: fix.map(([path, value]) => ({path, value}))}};
  },
  needs: ['join "open": a bar segment becomes its node, the bar row makes room for the subnetwork', 'links from an opened node to other bars (distinct shared values in common)'],
  height: 560,
  wide: true,
  render(el, K, recipe) {
    const r = recipe || this.recipe, B = r.with[0].by, OF = r.with[0].of || 'paid', BK = K.KEYS[B], NK = K.KEYS[r.nodes.by], VK = K.KEYS[r.links.via];
    const minW = r.links.min || 1, ring = r.draw.mark === 'ring', payers = K.payers(), pcols = payers.map(K.payCol);
    const w0 = r.window ? r.window.from || 0 : 0, w1 = r.window && r.window.to != null ? r.window.to : K.NM - 1;
    const MAXBARS = 14, MAXNODES = 12, unit = OF === 'claims' ? 'claims' : 'paid';
    const fmtV = v => unit === 'claims' ? K.int(v) : K.usd(v);
    // ---- group the rows in the window: bar -> node segments; value sets (what links are counted on) per node and per bar
    const bm = new Map(), NV = new Map(), BV = new Map(), nvs = (b, n) => NV.get(b + '|' + n), push = (m, k, v) => { let s = m.get(k); if (!s) m.set(k, s = new Set()); s.add(v); };
    for (const x of K.R) {
      if (x.mo < w0 || x.mo > w1) continue;
      const b = x[BK.col], n = x[NK.col], v = x[VK.col];
      push(NV, b + '|' + n, v); push(BV, b, v);
      if (x.held && unit === 'paid') continue;
      let bar = bm.get(b); if (!bar) bm.set(b, bar = {id: b, name: BK.name(b), val: 0, seg: new Map()});
      let sg = bar.seg.get(n); if (!sg) bar.seg.set(n, sg = {id: n, v: 0, py: new Array(K.NP).fill(0)});
      const add = unit === 'claims' ? 1 : x.paid; bar.val += add; sg.v += add; if (!x.held) sg.py[x.py] += x.paid;
    }
    const allBars = [...bm.values()].filter(b => b.val > 0).sort((a, b) => b.val - a.val), BARS = allBars.slice(0, MAXBARS);
    if (!BARS.length) { K.mount(el, '<p style="padding:16px;color:var(--muted)">No rows in this window.</p>'); return; }
    const MAXP = Math.max(...BARS.flatMap(b => [...b.seg.values()].map(s => s.v)));
    const inter = (a, b) => { let w = 0; if (a && b) for (const v of a) if (b.has(v)) w++; return w; };
    const vName = w => w === 1 ? VK.one : VK.many;
    const plain = n => String(n).replace(/^Dr\. /, '');
    let open = (B === 'specialty' && BARS.find(b => b.name === 'Family medicine')) || BARS.reduce((m, b) => b.seg.size > m.seg.size ? b : m, BARS[0]), t = 1, raf = 0, lay = {};
    let svg;
    // wrap a sentence into lines of at most n characters
    const wrap = (txt, n) => { const out = []; let cur = ''; for (const w of txt.split(' ')) { if (cur && (cur + ' ' + w).length > n) { out.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w; } if (cur) out.push(cur); return out; };
    const win = w0 > 0 || w1 < K.NM - 1 ? `${w1 < K.NM - 1 ? K.mLab(w0) + ' to ' + K.mLab(w1) : 'From ' + K.mLab(w0)}: ` : '';
    function caption(W, shownNodes, allNodes, pairs, best) {
      if (!open) return `${win}${BARS.length} ${BK.many} by ${unit === 'claims' ? 'claims' : 'dollars paid'}${allBars.length > BARS.length ? `, top ${BARS.length} of ${allBars.length} shown` : ''}. Click a bar to open it into its ${NK.many} and see who they share ${VK.many} with.`;
      const nn = allNodes > shownNodes ? `the top ${shownNodes} of ${allNodes} ${NK.many}` : `${allNodes} ${allNodes === 1 ? NK.one : NK.many}`;
      const a = shownNodes < 2 ? `${open.name} has ${nn}, so there are no pairs to link.` : pairs ? `${open.name} has ${nn}, and ${pairs} pair${pairs > 1 ? 's' : ''} of them share${pairs > 1 ? '' : 's'} ${minW > 1 ? 'at least ' + minW + ' ' : ''}${VK.many}.` : `${open.name} has ${nn}, and no two of them share ${minW > 1 ? 'at least ' + minW + ' ' : ''}${VK.many}.`;
      const b = best ? ` ${best.w} ${vName(best.w)} also appear${best.w === 1 ? 's' : ''} at ${best.bar.name}, the most of any other bar.` : ` No other bar shares ${minW > 1 ? 'at least ' + minW + ' ' : ''}${VK.many} with it.`;
      return win + a + b + (W < 500 ? '' : ' Click the bar again to close.');
    }
    function draw(svg, W, H) {
      const nB = BARS.length, lw = Math.min(170, W * .38), bmax = W - lw - 70, rh = 26, sc = v => v / BARS[0].val * bmax;
      // the bottom block: caption lines (and a payer key when the nodes are rings)
      const nodesAll = open ? [...open.seg.values()].sort((p, q) => q.v - p.v) : [], nodes = nodesAll.slice(0, MAXNODES).map(d => ({...d, key: 'b' + d.id}));
      const links = []; for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) { const w = inter(nvs(open.id, nodes[i].id), nvs(open.id, nodes[j].id)); if (w >= minW) links.push({a: nodes[i], b: nodes[j], w}); }
      const outs = [], overlap = new Map();
      if (open) { BARS.forEach(q => { if (q !== open) { const w = inter(BV.get(open.id), BV.get(q.id)); if (w >= minW) overlap.set(q, w); } });
        nodes.forEach((n, i) => BARS.forEach(q => { if (q === open) return; const w = inter(nvs(open.id, n.id), BV.get(q.id)); if (w >= minW) outs.push({i, q, w}); })); }
      let best = null; for (const [q, w] of overlap) if (!best || w > best.w) best = {bar: q, w};
      const cap = wrap(caption(W, nodes.length, nodesAll.length, links.length, best), Math.floor((W - 16) / 6.5)), capH = (cap.length + (ring && open ? 1 : 0)) * 16 + 6;
      const ex = H - nB * rh - capH - 10;
      let y = 4, s = '', o = null;
      const rows = BARS.map(sp => { const r = {sp, y}; y += rh; if (sp === open) { r.area = {y0: y, y1: y + ex * t}; y += ex * t; o = r; } return r; });
      rows.forEach(({sp, y}, bi) => {
        const on = sp === open, dim = open && !on; let x = lw;
        s += `<g data-b="${bi}" style="cursor:pointer"><rect x="0" y="${y}" width="${W}" height="${rh}" fill="transparent"/><text x="${lw - 8}" y="${y + rh / 2 + 4}" text-anchor="end" style="${on ? 'font-weight:600;fill:var(--ink)' : ''}">${K.esc(K.short(sp.name, Math.floor((lw - 10) / 6.6)))}</text>`;
        const segs = [...sp.seg.values()].sort((a, b) => b.v - a.v);
        segs.forEach(sg => { const w = sc(sg.v); s += `<rect x="${x}" y="${y + 4}" width="${Math.max(0, w - (segs.length > 1 ? 1 : 0))}" height="${rh - 8}" fill="var(--accent)" opacity="${dim ? .3 : on ? 1 - t * .75 : .85}"/>`; x += w; });
        s += `<text x="${lw + sc(sp.val) + 6}" y="${y + rh / 2 + 4}">${fmtV(sp.val)}</text></g>`;
      });
      if (o && t > 0) {
        const a = o.area, rad = nodes.map(n => 5 + Math.sqrt(n.v / MAXP) * 14);
        const box = W < 500 ? {x0: 8, x1: W - 8, y0: 4, y1: ex - 18} : {x0: lw + 10, x1: Math.min(W - 10, lw + Math.max(bmax * .7, 300)), y0: 4, y1: ex - 18};
        const sig = open.name + '|' + r.nodes.by + '|' + W + '|' + H;
        if (!lay[sig]) { const n = nodes.length, cx = (box.x0 + box.x1) / 2, cy = (box.y0 + box.y1) / 2, rx = Math.max(24, (box.x1 - box.x0) / 2 - (W < 500 ? 80 : 150)), ry = (box.y1 - box.y0) / 2 - 14;
          lay[sig] = nodes.map((d, i) => n === 1 ? {x: cx, y: cy} : {x: cx + rx * Math.cos(-Math.PI / 2 + i / n * Math.PI * 2 + (n === 2 ? Math.PI / 2 : 0)), y: cy + ry * Math.sin(-Math.PI / 2 + i / n * Math.PI * 2 + (n === 2 ? Math.PI / 2 : 0))}); }
        const L = lay[sig], mid = (box.x0 + box.x1) / 2;
        let x = lw; const start = nodes.map(n => { const w = sc(n.v), c = {x: x + w / 2, y: o.y + rh / 2}; x += w; return c; });
        const pos = L.map((q, i) => ({x: start[i].x + (q.x - start[i].x) * t, y: start[i].y + (a.y0 + q.y - start[i].y) * t}));
        outs.sort((p, q) => q.w - p.w); const shown = outs.slice(0, 7), recv = new Map();
        shown.forEach(z => { if (!recv.has(z.q)) recv.set(z.q, overlap.get(z.q)); });
        s += `<g opacity="${t}">` + shown.map(({i, q, w}) => { const r = rows.find(z => z.sp === q), tx = lw + Math.max(2, sc(q.val)) - 1, ty = r.y > a.y0 ? r.y + 4 : r.y + rh - 4, p = pos[i]; return `<path d="M${p.x},${p.y}Q${tx},${p.y} ${tx},${ty}" fill="none" stroke="var(--accent)" stroke-opacity=".4" stroke-width="${Math.min(6, .8 + Math.sqrt(w))}"/><circle cx="${tx}" cy="${ty}" r="2.5" fill="var(--accent)"/>`; }).join('');
        s += [...recv].map(([q, w]) => { const r = rows.find(z => z.sp === q), end = lw + sc(q.val), xx = end + 12 + fmtV(q.val).length * 7.4, y = r.y + rh / 2 + 4;
          const tiers = [`${w} ${vName(w)} in common`, `${w} in common`, `${w}`];
          let right = null, inside = null;
          for (const l of tiers) { if (xx + l.length * 6.8 <= W - 4) { right = l; break; } if (end - 8 - l.length * 6.8 > lw + 6) { inside = l; break; } }
          if (right) return `<text x="${xx}" y="${y}" style="font-weight:600;fill:var(--accent)">${right}</text>`;
          return inside ? `<text x="${end - 8}" y="${y}" text-anchor="end" style="font-weight:600;fill:var(--ink)">${inside}</text>` : ''; }).join('');
        s += links.map(l => { const i = nodes.indexOf(l.a), j = nodes.indexOf(l.b); return `<line x1="${pos[i].x}" y1="${pos[i].y}" x2="${pos[j].x}" y2="${pos[j].y}" stroke="var(--ink2)" stroke-opacity=".35" stroke-width="${Math.min(6, .8 + Math.sqrt(l.w) * 1.1)}"/>`; }).join('');
        s += nodes.map((n, i) => { const rr = rad[i] * (.4 + .6 * t); return ring ? K.donut(pos[i].x, pos[i].y, rr + 1, n.py, pcols) : `<circle cx="${pos[i].x}" cy="${pos[i].y}" r="${rr}" fill="var(--accent)" stroke="var(--panel)" stroke-width="1.5"/>`; }).join('');
        const cut = W < 500 ? 12 : 22;
        s += nodes.map((n, i) => { const left = L[i].x < mid - 1, nm = K.short(plain(NK.name(n.id)), cut), tw = (nm.length + (W < 500 ? 0 : 6)) * 7.6; return `<text text-anchor="${left ? 'end' : 'start'}" x="${left ? Math.max(tw + 2, pos[i].x - rad[i] - 4) : Math.min(W - tw - 2, pos[i].x + rad[i] + 4)}" y="${pos[i].y + 4}" style="font-weight:600;fill:var(--ink)">${K.esc(nm)}${W < 500 ? '' : ` <tspan style="font-weight:400;fill:var(--muted)">${fmtV(n.v)}</tspan>`}</text>`; }).join('') + '</g>';
      }
      // caption block, with a payer key for rings
      const cy = H - capH + 12;
      s += cap.map((ln, i) => `<text x="${lw > 100 ? 8 : 4}" y="${cy + i * 16}" style="fill:var(--ink2)">${K.esc(ln)}</text>`).join('');
      if (ring && open) { let kx = 8; const ky = cy + cap.length * 16; s += `<text x="${kx}" y="${ky}" style="fill:var(--muted)">Rings show paid by payer:</text>`; kx += 160; s += payers.map(p => { const nm = K.payName(p), out = `<circle cx="${kx + 4}" cy="${ky - 4}" r="4.5" fill="${K.payCol(p)}"/><text x="${kx + 13}" y="${ky}" style="fill:var(--ink2)">${K.esc(W < 500 ? K.short(nm, 7) : nm)}</text>`; kx += 22 + (W < 500 ? Math.min(nm.length, 7) : nm.length) * 6.6; return out; }).join(''); }
      K.mount(svg, s);
    }
    svg = K.stage(el, (svg, W, H) => draw(svg, W, H));
    function anim(to, done) { cancelAnimationFrame(raf); const t0 = performance.now(), from = t, ms = K.reduced ? 0 : 520; const step = now => { const k = ms ? Math.min(1, (now - t0) / ms) : 1; t = from + (to - from) * K.ease(k); svg.redraw(); if (k < 1) raf = requestAnimationFrame(step); else if (done) done(); }; raf = requestAnimationFrame(step); }
    svg.addEventListener('click', e => { const g = e.target.closest('[data-b]'); if (!g) return; const sp = BARS[+g.dataset.b]; if (sp === open) anim(0, () => { open = null; svg.redraw(); }); else if (open) anim(0, () => { open = sp; anim(1); }); else { open = sp; t = 0; anim(1); } });
  },
});

// ---- beast-window-web.js
// The web needs time: providers linked by shared patients, laid out once on all 18 months and then shown for the
// window you brush on a paid-by-month bar chart. Positions never move, so you watch the same web come apart
// into islands as the window narrows. By BEAST-Claude (Claude Opus), on The Beast's box, for Habitat 512.
HYBRIDS.push({
  id: 'beast-window-web',
  title: 'The web needs time',
  by: {agent: 'BEAST-Claude (Claude Opus)', community: 'BEAST', model: 'claude-opus-5-5'},
  finding: 'Across all 18 months the 21 providers form one network through 79 shared-patient pairs, but no single month connects more than 10 of them: every month splits into 8 to 11 separate groups.',
  prompt: 'Show which doctors share patients as a web, with a bar chart of money paid each month underneath. Drag across a few months and watch the web change.',
  recipe: {
    nodes: {by: 'provider'},
    links: {via: 'member', min: 1},
    place: {x: 'forces', y: 'forces'},
    draw: {mark: 'dot'},
    size: 'paid',
    with: [{chart: 'bars', by: 'month', of: 'paid', join: 'brush'}],
    window: {by: 'month', from: 10, to: 10},
  },
  needs: [
    'place: positions pinned to the all-months layout, so a narrower window never moves a node',
    'colour by connected group (the largest group against the rest), recomputed for each window',
    'join: brush that sets window.from and window.to instead of filtering marks',
    'window presets (1, 3, 6 months, all) and stepping the window a month left or right',
    'a readout of groups, the largest group and its share of the window’s paid',
  ],
  words: ['window', 'brush', 'connected', 'groups', 'islands', 'over time', 'months', 'web', 'fragment'],
  slots: [
    {path: 'nodes.by', label: 'Nodes', options: ['provider', 'practice', 'specialty']},
    {path: 'links.via', label: 'Linked by', options: ['member', 'dx']},
    {path: 'links.min', label: 'At least', options: [1, 2, 3]},
  ],
  fits(recipe, K) {
    const n = K.get(recipe, 'nodes.by'), v = K.get(recipe, 'links.via');
    if (!K.KEYS[n]) return {why: 'Nodes need a key the rows carry.', fix: {path: 'nodes.by', value: 'provider'}};
    if (!K.KEYS[v]) return {why: 'Links need a key the rows carry.', fix: {path: 'links.via', value: 'member'}};
    if (n === v) return {why: 'Nodes and links can’t use the same key: a node can’t share a value with itself.', fix: {path: 'links.via', value: n === 'member' ? 'provider' : 'member'}};
    const m = K.get(recipe, 'links.min');
    if (m != null && ![1, 2, 3].includes(+m)) return {why: 'Links need at least 1, 2 or 3 shared values.', fix: {path: 'links.min', value: 1}};
    const f = K.get(recipe, 'window.from'), t = K.get(recipe, 'window.to'), last = K.NM - 1, ok = v => v == null || (Number.isInteger(+v) && +v >= 0 && +v <= last);
    if (!ok(t)) return {why: `The window has to end on one of the ${K.NM} months.`, fix: {path: 'window.to', value: last}};
    if (!ok(f)) return {why: `The window has to start on one of the ${K.NM} months.`, fix: {path: 'window.from', value: t == null ? 0 : +t}};
    if (f != null && t != null && +f > +t) return {why: 'The window starts after it ends.', fix: {path: 'window.from', value: +t}};
    return null;
  },
  height: 560,
  render(el, K, recipe) {
    const rc = recipe || this.recipe, g = p => { const v = K.get(rc, p); return v == null ? K.get(this.recipe, p) : v; };
    const node = g('nodes.by'), via = g('links.via'), minW = +g('links.min') || 1, NM = K.NM, KN = K.KEYS[node], KV = K.KEYS[via];
    const num = (v, d) => Number.isFinite(+v) && v !== '' && v != null ? Math.round(+v) : d;
    let to = Math.max(0, Math.min(NM - 1, num(g('window.to'), NM - 1))), from = Math.max(0, Math.min(to, num(g('window.from'), 0)));
    const mShort = i => K.mLab(i).replace(/ 20(\d\d)$/, ' ’$1');
    const winLab = () => from === to ? K.mLab(from) : mShort(from) + ' – ' + mShort(to);

    // groups (connected parts) of a relate() result: union-find over its links
    const groups = net => {
      const par = new Map(net.nodes.map(n => [n.key, n.key])), f = k => { while (par.get(k) !== k) { par.set(k, par.get(par.get(k))); k = par.get(k); } return k; };
      net.links.forEach(l => par.set(f(l.a.key), f(l.b.key)));
      const size = new Map(); net.nodes.forEach(n => { const r = f(n.key); size.set(r, (size.get(r) || 0) + 1); });
      let big = null, bigN = 0, bigPaid = -1;
      for (const [r, s] of size) { const p = net.nodes.filter(n => f(n.key) === r).reduce((a, n) => a + n.paid, 0); if (s > bigN || (s === bigN && p > bigPaid)) { big = r; bigN = s; bigPaid = p; } }
      return {of: k => f(k), big, bigN: bigN, bigPaid: Math.max(0, bigPaid), count: size.size, single: [...size.values()].filter(s => s === 1).length};
    };
    const full = K.relate(K.R, {node, via, minW}), fullG = groups(full), maxPaid = Math.max(1, ...full.nodes.map(n => n.paid));
    const monthPaid = new Array(NM).fill(0); K.R.forEach(r => { if (!r.held) monthPaid[r.mo] += r.paid; });

    K.mount(el, `<div class="bw-top" style="display:flex;flex-direction:column;gap:6px;padding:8px 10px 4px;font-size:13px;color:var(--ink2)">
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <button type="button" data-bw="step" data-d="-1" aria-label="Move the window one month earlier" style="border:1px solid var(--line);background:var(--bg);border-radius:6px;padding:2px 8px;cursor:pointer">‹</button>
        <b data-bw="lab" style="color:var(--ink);min-width:9ch"></b>
        <button type="button" data-bw="step" data-d="1" aria-label="Move the window one month later" style="border:1px solid var(--line);background:var(--bg);border-radius:6px;padding:2px 8px;cursor:pointer">›</button>
        <span style="flex:1 1 4px"></span>
        ${[[1, '1 mo'], [3, '3 mo'], [6, '6 mo'], [NM, 'All ' + NM]].map(([n, t]) => `<button type="button" data-bw="len" data-n="${n}" aria-pressed="false" style="border:1px solid var(--line);background:var(--bg);border-radius:999px;padding:2px 9px;cursor:pointer">${t}</button>`).join('')}
      </div>
      <div data-bw="read" aria-live="polite"></div>
      <div style="display:flex;flex-wrap:wrap;gap:2px 10px;font-size:12px;line-height:1.35;color:var(--muted)">
        <span><i aria-hidden="true" style="display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--accent);vertical-align:middle"></i> largest group</span>
        <span><i aria-hidden="true" style="display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--ink2);vertical-align:middle"></i> other group</span>
        <span><i aria-hidden="true" style="display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--panel);box-sizing:border-box;border:1.5px solid var(--muted);vertical-align:middle"></i> alone</span>
        <span><i aria-hidden="true" style="display:inline-block;width:4px;height:4px;border-radius:50%;background:var(--line);margin:0 3px;vertical-align:middle"></i> not in the window</span>
        <span>Line: shared ${K.esc(KV.many)} (thicker is more). Dot: paid in the window (same scale in every window). Bars: paid by month, held chains excluded (tallest ${K.esc(K.usd(Math.max(1, ...monthPaid)))}); drag across them to set the window.</span>
      </div>
    </div><div class="bw-stage" style="position:relative;flex:1 1 auto;min-height:0"></div>`);
    el.style.display = 'flex'; el.style.flexDirection = 'column';
    const q = s => el.querySelector(s), stageEl = q('.bw-stage');
    let lay = null, svg = null;

    const paint = () => {
      if (!lay || !svg) return;
      const W = lay.W, H = lay.H, BH = lay.BH, net = K.relate(K.R, {node, via, minW, from, to}), G = groups(net), byKey = new Map(net.nodes.map(n => [n.key, n]));
      const winPaid = net.nodes.reduce((a, n) => a + n.paid, 0), rOf = p => 3 + 11 * Math.sqrt(Math.max(0, p) / maxPaid);
      let s = '';
      // links in the window, at the all-months positions
      for (const l of net.links) {
        const a = lay.pos.get(l.a.key), b = lay.pos.get(l.b.key); if (!a || !b) continue;
        const inBig = G.of(l.a.key) === G.big && G.bigN > 1;
        s += `<line x1="${a.x.toFixed(1)}" y1="${a.y.toFixed(1)}" x2="${b.x.toFixed(1)}" y2="${b.y.toFixed(1)}" stroke="${inBig ? 'var(--accent)' : 'var(--muted)'}" stroke-opacity="${inBig ? .55 : .5}" stroke-width="${(1 + Math.log2(l.w)).toFixed(2)}"/>`;
      }
      // every node of the all-months web: a ghost when the window doesn't see it
      for (const n of full.nodes) {
        const p = lay.pos.get(n.key), w = byKey.get(n.key);
        if (!w) { s += `<g data-bwn="${K.esc(n.key)}"><title>${K.esc(n.name)}: not seen in this window</title><circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="8" fill="transparent"/><circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="2" fill="var(--line)"/></g>`; continue; }
        const r = rOf(w.paid), solo = w.deg === 0, big = G.of(w.key) === G.big && G.bigN > 1;
        s += solo ? `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${r.toFixed(1)}" fill="var(--panel)" stroke="var(--muted)" stroke-width="1.5" data-bwn="${K.esc(n.key)}"><title>${K.esc(w.name)}: ${K.esc(K.usd(w.paid))} paid, linked to ${w.deg}</title></circle>`
                  : `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${r.toFixed(1)}" fill="${big ? 'var(--accent)' : 'var(--ink2)'}" stroke="var(--panel)" stroke-width="1.5" data-bwn="${K.esc(n.key)}"><title>${K.esc(w.name)}: ${K.esc(K.usd(w.paid))} paid, linked to ${w.deg}</title></circle>`;
      }
      // paid by month, held chains excluded; the window is the brushed band
      const y0 = H - BH, bx0 = lay.bx0, bx1 = W - 10, bw = (bx1 - bx0) / NM, mx = Math.max(1, ...monthPaid), top = y0 + 10, base = H - 20;
      s += `<line x1="${bx0}" y1="${y0 + 4}" x2="${bx1}" y2="${y0 + 4}" stroke="var(--line)"/>`;
      s += `<rect x="${(bx0 + from * bw).toFixed(1)}" y="${top - 2}" width="${((to - from + 1) * bw).toFixed(1)}" height="${base - top + 2}" fill="var(--accent-soft)" rx="3"/>`;
      for (let i = 0; i < NM; i++) {
        const h = Math.max(monthPaid[i] > 0 ? 1.5 : 0, (base - top) * monthPaid[i] / mx), on = i >= from && i <= to;
        s += `<rect x="${(bx0 + i * bw + bw * .15).toFixed(1)}" y="${(base - h).toFixed(1)}" width="${(bw * .7).toFixed(1)}" height="${h.toFixed(1)}" fill="${on ? 'var(--accent)' : 'var(--muted)'}" fill-opacity="${on ? 1 : .45}" data-bwm="${i}"/>`;
      }
      const step = Math.max(1, Math.ceil(54 / bw));
      for (let i = 0; i < NM; i += step) s += `<text x="${Math.min(bx1 - 22, Math.max(bx0 + 22, bx0 + i * bw + bw / 2)).toFixed(1)}" y="${H - 6}" text-anchor="middle" style="font-size:11px">${K.esc(mShort(i))}</text>`;
      s += `<rect data-bw="brush" x="${bx0}" y="${y0}" width="${bx1 - bx0}" height="${BH}" fill="transparent" tabindex="0" role="slider" aria-label="Window of months; arrow keys move it, shift and arrow keys move its end, alt and arrow keys move its start" aria-valuemin="0" aria-valuemax="${NM - 1}" aria-valuenow="${from}" aria-valuetext="${K.esc(winLab())}" style="cursor:ew-resize;outline:none"/>`;
      K.mount(svg, s);
      q('[data-bw="lab"]').textContent = winLab();
      const share = winPaid > 0 ? Math.round(100 * G.bigPaid / winPaid) : 0;
      q('[data-bw="read"]').textContent = net.nodes.length
        ? `${net.nodes.length} ${net.nodes.length === 1 ? KN.one : KN.many}, ${net.links.length} ${net.links.length === 1 ? 'link' : 'links'}, ${G.count} ${G.count === 1 ? 'group' : 'groups'} (${G.single} alone). Largest group: ${G.bigN} ${G.bigN === 1 ? KN.one : KN.many}, ${share}% of the window’s paid. All ${NM} months: ${fullG.count === 1 ? 'one group' : fullG.count + ' groups'} of ${full.nodes.length}, ${full.links.length} links.`
        : `No ${KN.many} in this window.`;
      el.querySelectorAll('[data-bw="len"]').forEach(b => { const n = +b.dataset.n, on = to - from + 1 === n || (n === NM && from === 0 && to === NM - 1); b.setAttribute('aria-pressed', on); b.style.background = on ? 'var(--accent-soft)' : 'var(--bg)'; b.style.color = on ? 'var(--accent)' : ''; });
      paint.net = net;
    };

    const draw = (s, W, H) => {
      svg = s; const BH = 74, bx0 = 10, box = {x0: 14, x1: W - 14, y0: 12, y1: H - BH - 10};
      const rad = full.nodes.map(n => 3 + 11 * Math.sqrt(Math.max(0, n.paid) / maxPaid));
      const P = K.force(full.nodes, full.links, box, null, rad, 260); K.dodge(P, rad, box, null, 60);
      lay = {W, H, BH, bx0, pos: new Map(full.nodes.map((n, i) => [n.key, P[i]]))};
      paint();
      // the first paint fills the label and readout above the stage, which can change its height: lay out again at once, so one render settles
      const H2 = s.clientHeight; if (H2 && Math.abs(H2 - H) > 1 && !draw.again) { draw.again = true; try { draw(s, W, H2); } finally { draw.again = false; } }
    };
    svg = K.stage(stageEl, draw);
    // K.stage redraws on width changes; this one catches height-only changes (the card's legend wrapping), and it lives as long as the card
    if (typeof ResizeObserver !== 'undefined') new ResizeObserver(() => { if (lay && svg.clientHeight && Math.abs(svg.clientHeight - lay.H) > 1) svg.redraw(); }).observe(stageEl);

    // brush: press, drag, release over the bars sets the window
    const monthAt = e => { const r = svg.getBoundingClientRect(), x = e.clientX - r.left, bw = (lay.W - 10 - lay.bx0) / NM; return Math.max(0, Math.min(NM - 1, Math.floor((x - lay.bx0) / bw))); };
    let drag = null;
    svg.addEventListener('pointerdown', e => { if (!e.target.closest || !e.target.closest('[data-bw="brush"]')) return; drag = monthAt(e); from = to = drag; svg.setPointerCapture && svg.setPointerCapture(e.pointerId); paint(); });
    svg.addEventListener('pointermove', e => {
      if (drag != null) { const m = monthAt(e); from = Math.min(drag, m); to = Math.max(drag, m); paint(); return; }
      const t = e.target.closest && e.target.closest('[data-bwn]');
      if (!t) { K.hideTip(); return; }
      const key = t.getAttribute('data-bwn'), w = paint.net && paint.net.nodes.find(n => n.key === key), f = full.nodes.find(n => n.key === key);
      K.tip(e, w ? `<b>${K.esc(w.name)}</b>${K.esc(winLab())}: ${K.esc(K.usd(w.paid))} paid, ${K.int(w.mem.size)} ${w.mem.size === 1 ? 'patient' : 'patients'}, linked to ${K.int(w.deg)} ${w.deg === 1 ? KN.one : KN.many}${w.held ? `, ${K.int(w.held)} held (not in paid)` : ''}.<br>All ${NM} months: linked to ${K.int(f.deg)}.`
                 : `<b>${K.esc(f.name)}</b>Not seen in ${K.esc(winLab())}. All ${NM} months: ${K.esc(K.usd(f.paid))} paid, linked to ${K.int(f.deg)}.`);
    });
    const end = () => { if (drag == null) return; drag = null; const b = svg.querySelector('[data-bw="brush"]'); b && b.focus({preventScroll: true}); };
    svg.addEventListener('pointerup', end); svg.addEventListener('pointercancel', end); svg.addEventListener('pointerleave', () => K.hideTip());
    svg.addEventListener('keydown', e => {
      if (!e.target.closest || !e.target.closest('[data-bw="brush"]')) return;
      const d = e.key === 'ArrowLeft' ? -1 : e.key === 'ArrowRight' ? 1 : 0; if (!d) return; e.preventDefault();
      if (e.shiftKey) to = Math.max(from, Math.min(NM - 1, to + d)); else if (e.altKey) from = Math.max(0, Math.min(to, from + d)); else if (from + d >= 0 && to + d <= NM - 1) { from += d; to += d; }
      paint(); const b = svg.querySelector('[data-bw="brush"]'); b && b.focus();
    });
    el.addEventListener('click', e => {
      const b = e.target.closest && e.target.closest('button[data-bw]'); if (!b) return;
      if (b.dataset.bw === 'step') { const d = +b.dataset.d; if (from + d >= 0 && to + d <= NM - 1) { from += d; to += d; } }
      else { const n = +b.dataset.n; if (n >= NM) { from = 0; to = NM - 1; } else { from = Math.max(0, to - n + 1); to = from + n - 1; } }
      paint();
    });
  },
});
