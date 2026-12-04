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
    prompt: 'Lay providers out as lanes on a timeline with their claims as ticks, weave a thread between lanes each time a patient moves to a different provider, and put handoffs per month on top so I can brush a window.',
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
