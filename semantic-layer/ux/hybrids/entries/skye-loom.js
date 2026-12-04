// Skye: the handoff loom. Providers are warp threads (lanes on a timeline, each a strip chart of
// its claims); every time a patient's next claim is with a different provider, a weft thread is woven
// from the old lane at the old date to the new lane at the new date. Above, the handoffs per month as
// bars; drag across them to set a window, and the lanes' paid bars on the right recount to that window.
HYBRIDS.push({
  id: 'skye-loom',
  title: 'Handoff loom',
  by: {agent: 'Skye (Claude Opus)', community: 'Skye', model: 'claude-opus-5-5'},
  finding: 'About 190 handoffs (a patient’s next claim is at a different provider, not a referral; some are months apart), and the hospital is in about 70 of them; the hospital and Dr. Ivo Brandt are the heaviest pair, about 20 both ways combined, and handoffs peak in Nov 2024 (22).',
  prompt: 'Lay providers out as lanes on a timeline with their claims as ticks, weave a thread between lanes each time a patient moves to a different provider, and put handoffs per month on top so I can brush a window.',
  recipe: {
    nodes: {by: 'provider'},
    links: {via: 'member', as: 'next-claim', directed: true},
    place: {layout: 'lanes', x: 'day', y: 'lane'},
    draw: {mark: 'lane', ticks: 'claims', size: 'paid'},
    with: [
      {chart: 'bars', by: 'month', of: 'handoffs', join: 'brush'},
      {chart: 'bars', by: 'provider', of: 'paid', join: 'filter', where: 'window'},
    ],
    window: {by: 'month', from: 0, to: 17},
  },
  needs: ['links: via member as next-claim (directed handoff from one claim to the patient’s next, dated)', 'place: lanes (one row per node, order chosen to shorten links)', 'mark: lane (node drawn as a timeline strip of its claims)', 'measure: handoffs (count of links per month)', 'links drawn as dated threads between lanes, coloured by payer'],
  height: 600,
  wide: true,
  render(el, K) {
    const NP = K.D.dict.provider.length, pname = id => K.D.dict.provider[id];
    // handoffs: each patient's claims in date order, a thread wherever the provider changes
    const byM = new Map();
    for (const r of K.R) { let a = byM.get(r.m); if (!a) byM.set(r.m, a = []); a.push(r); }
    const T = [];
    for (const a of byM.values()) {
      a.sort((x, y) => x.mo - y.mo || x.day - y.day || x.i - y.i);
      for (let k = 1; k < a.length; k++) if (a[k].p !== a[k - 1].p) T.push({a: a[k - 1], b: a[k], mo: a[k].mo});
    }
    const deg = new Array(NP).fill(0), W2 = Array.from({length: NP}, () => new Array(NP).fill(0));
    for (const t of T) { deg[t.a.p]++; deg[t.b.p]++; W2[t.a.p][t.b.p]++; W2[t.b.p][t.a.p]++; }
    // lane order: start by handoff count from the middle outward, then barycentre sweeps to shorten threads
    let order = [...Array(NP).keys()].sort((x, y) => deg[y] - deg[x]);
    const mid = []; order.forEach((p, i) => (i % 2 ? mid.push(p) : mid.unshift(p))); order = mid;
    for (let it = 0; it < 40; it++) {
      const pos = new Array(NP); order.forEach((p, i) => (pos[p] = i));
      const bc = p => { let s = 0, w = 0; for (let q = 0; q < NP; q++) if (W2[p][q]) { s += pos[q] * W2[p][q]; w += W2[p][q]; } return w ? (s + pos[p] * .5) / (w + .5) : pos[p]; };
      const v = order.map(p => [p, bc(p)]); v.sort((a, b) => a[1] - b[1] || a[0] - b[0]); order = v.map(x => x[0]);
    }
    const lane = new Array(NP); order.forEach((p, i) => (lane[p] = i));
    const perMon = new Array(K.NM).fill(0); T.forEach(t => perMon[t.mo]++);
    const maxPaid = Math.max(...K.R.filter(r => !r.held).map(r => r.paid));
    let hover = null, pin = null, hT = null, win = [0, K.NM - 1], drag = null, geo = null;
    const inWin = mo => mo >= win[0] && mo <= win[1];

    const svg = K.stage(el, (svg, W, H) => {
      const narrow = W < 560, m = {l: 10, r: narrow ? 122 : 230, t: 76, b: 42}, hx0 = m.l, hx1 = W - m.r - 8;
      const tx = mo => hx0 + (mo / K.NM) * (hx1 - hx0), xd = r => tx(r.mo + (r.day - .5) / 31);
      const LH = (H - m.t - m.b) / NP, ly = p => m.t + (lane[p] + .5) * LH, histY0 = 30, histY1 = m.t - 14;
      geo = {tx, hx0, hx1, histY0, histY1, W};
      const fi = pin ?? hover, wPaid = new Array(NP).fill(0), wCl = new Array(NP).fill(0), hin = new Array(NP).fill(0), hout = new Array(NP).fill(0);
      for (const r of K.R) if (inWin(r.mo)) { wCl[r.p]++; if (!r.held) wPaid[r.p] += r.paid; }
      for (const t of T) if (inWin(t.mo)) { hout[t.a.p]++; hin[t.b.p]++; }
      const wMax = Math.max(1, ...wPaid), full = win[0] === 0 && win[1] === K.NM - 1;
      let s = '';
      // month grid and labels
      for (let mo = 0; mo <= K.NM; mo++) { const x = tx(mo); s += `<line x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${histY1}" y2="${H - m.b}" stroke="var(--line2)"/>`; }
      for (let mo = 0; mo < K.NM; mo += narrow ? 3 : 1) { const x = tx(mo + .5), [mn, y] = K.mLab(mo).split(' '); s += `<text x="${x.toFixed(1)}" y="${H - 26}" text-anchor="middle" style="font-size:10.5px;fill:var(--muted)">${narrow || mo % 6 ? mn : mn + ' ’' + y.slice(2)}</text>`; }
      if (narrow) s += `<text x="${tx(0)}" y="${H - 15}" style="font-size:9.5px;fill:var(--muted)">2024</text><text x="${tx(12)}" y="${H - 15}" style="font-size:9.5px;fill:var(--muted)">2025</text>`;
      // window shade
      if (!full) { const a = tx(win[0]), b = tx(win[1] + 1); s += `<rect x="${hx0}" y="${histY0 - 4}" width="${(a - hx0).toFixed(1)}" height="${H - m.b - histY0 + 4}" fill="var(--bg)" opacity=".7"/><rect x="${b.toFixed(1)}" y="${histY0 - 4}" width="${(hx1 - b).toFixed(1)}" height="${H - m.b - histY0 + 4}" fill="var(--bg)" opacity=".7"/>`; }
      // histogram of handoffs per month (and the focused provider's share)
      const hm = Math.max(...perMon), bw = (hx1 - hx0) / K.NM, fMon = new Array(K.NM).fill(0);
      if (fi != null) T.forEach(t => { if (t.a.p === fi || t.b.p === fi) fMon[t.mo]++; });
      s += perMon.map((v, mo) => { const h = v / hm * (histY1 - histY0), x = tx(mo) + bw * .14, fh = fMon[mo] / hm * (histY1 - histY0); return `<rect x="${x.toFixed(1)}" y="${(histY1 - h).toFixed(1)}" width="${(bw * .72).toFixed(1)}" height="${h.toFixed(1)}" rx="1.5" fill="${fi != null ? 'var(--line)' : inWin(mo) ? 'var(--ink2)' : 'var(--line)'}"/>` + (fh ? `<rect x="${x.toFixed(1)}" y="${(histY1 - fh).toFixed(1)}" width="${(bw * .72).toFixed(1)}" height="${fh.toFixed(1)}" rx="1.5" fill="var(--accent)"/>` : ''); }).join('');
      const pk = perMon.indexOf(hm);
      s += `<text x="${(tx(pk) + bw / 2).toFixed(1)}" y="${(histY0 - 3).toFixed(1)}" text-anchor="middle" style="font-size:10.5px;font-weight:600">${fi != null ? fMon[pk] + '/' : ''}${hm}</text>`;
      s += `<text x="${hx0}" y="12" style="font-size:11.5px;font-weight:600;fill:var(--ink)">${narrow ? 'Handoffs' : 'Handoffs per month'}${fi != null ? ` · <tspan style="fill:var(--accent)">${K.esc(K.short(pname(fi).replace(/^Dr\. /, ''), narrow ? 14 : 28))}</tspan>` : ''}</text>`;
      s += `<text x="${narrow ? hx1 : W - m.r + 4}" y="${narrow ? 12 : 40}" text-anchor="${narrow ? 'end' : 'start'}" style="font-size:10.5px;fill:var(--muted)">${full ? (narrow ? 'drag a window' : 'drag to set a window') : K.mLab(win[0]) + (win[1] > win[0] ? ' – ' + K.mLab(win[1]) : '') + (narrow ? '' : ' · tap to clear')}</text>`;
      s += `<rect data-h="1" x="${hx0}" y="${histY0 - 6}" width="${hx1 - hx0}" height="${histY1 - histY0 + 12}" fill="transparent" style="cursor:ew-resize"/>`;
      // lanes: hover band, warp line, claim ticks
      const fset = new Set(); if (fi != null) T.forEach(t => { if (t.a.p === fi) fset.add(t.b.p); if (t.b.p === fi) fset.add(t.a.p); });
      for (let p = 0; p < NP; p++) {
        const y = ly(p), dim = fi != null && fi !== p && !fset.has(p);
        s += `<g data-p="${p}" opacity="${dim ? .3 : 1}"><rect x="0" y="${(y - LH / 2).toFixed(1)}" width="${W}" height="${LH.toFixed(1)}" fill="${fi === p ? 'var(--accent-soft)' : 'transparent'}"/>`;
        s += `<line x1="${hx0}" x2="${hx1}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}" stroke="var(--line)"/></g>`;
      }
      // weft threads
      s += T.map((t, k) => {
        const on = inWin(t.mo), foc = fi != null && (t.a.p === fi || t.b.p === fi), x1 = xd(t.a), y1 = ly(t.a.p), x2 = xd(t.b), y2 = ly(t.b.p), my = (y1 + y2) / 2;
        const op = hT === k ? 1 : fi != null ? (foc && on ? .85 : .04) : on ? .42 : .06;
        return `<path d="M${x1.toFixed(1)} ${y1.toFixed(1)}C${x1.toFixed(1)} ${my.toFixed(1)} ${x2.toFixed(1)} ${my.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}" fill="none" stroke="${K.payCol(t.b.py)}" stroke-opacity="${op}" stroke-width="${hT === k ? 2.6 : foc ? 1.7 : 1.2}"/>`;
      }).join('');
      // claim ticks (paid size; held = hollow dashed)
      s += `<g pointer-events="none">` + K.R.map(r => {
        const x = xd(r).toFixed(1), y = ly(r.p).toFixed(1), dim = !inWin(r.mo) || (fi != null && r.p !== fi && !fset.has(r.p));
        if (r.held) return `<circle cx="${x}" cy="${y}" r="2.6" fill="var(--panel)" stroke="var(--held)" stroke-width="1" opacity="${dim ? .2 : 1}"/>`;
        return `<circle cx="${x}" cy="${y}" r="${(1.4 + Math.sqrt(r.paid / maxPaid) * Math.min(7, LH * .42)).toFixed(1)}" fill="var(--ink)" fill-opacity="${dim ? .08 : .42}" stroke="var(--panel)" stroke-width=".6"/>`;
      }).join('') + `</g>`;
      // thread hit areas
      s += T.map((t, k) => { const x1 = xd(t.a), y1 = ly(t.a.p), x2 = xd(t.b), y2 = ly(t.b.p), my = (y1 + y2) / 2; return inWin(t.mo) && (fi == null || t.a.p === fi || t.b.p === fi) ? `<path data-t="${k}" d="M${x1.toFixed(1)} ${y1.toFixed(1)}C${x1.toFixed(1)} ${my.toFixed(1)} ${x2.toFixed(1)} ${my.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}" fill="none" stroke="transparent" stroke-width="7"/>` : ''; }).join('');
      // right column: name + paid bar in window (the node's own chart)
      const cx0 = W - m.r + 4, cw = m.r - 14;
      s += `<text x="${cx0}" y="${m.t - 4}" style="font-size:10.5px;fill:var(--muted)">paid${full ? '' : ' in window'}${narrow ? '' : ' · handoffs in/out'}</text>`;
      for (let p = 0; p < NP; p++) {
        const y = ly(p), dim = fi != null && fi !== p && !fset.has(p), nm = K.esc(K.short(pname(p).replace(/^Dr\. /, ''), narrow ? 10 : 22));
        const fs = Math.min(11.5, LH * .5);
        s += `<g data-p="${p}" style="cursor:pointer" opacity="${dim ? .3 : 1}"><rect x="${cx0 - 4}" y="${(y - LH / 2).toFixed(1)}" width="${m.r}" height="${LH.toFixed(1)}" fill="transparent"/>`;
        const bh = LH * .74, bx = cx0 - 2;
        s += `<rect x="${bx}" y="${(y - bh / 2).toFixed(1)}" width="${Math.max(wPaid[p] / wMax * cw, wPaid[p] ? 1.5 : 0).toFixed(1)}" height="${bh.toFixed(1)}" rx="2" fill="${fi === p ? 'var(--accent-soft)' : 'var(--line2)'}" stroke="${fi === p ? 'var(--accent)' : 'none'}" stroke-width=".8"/>`;
        s += `<text x="${cx0 + 2}" y="${(y + fs * .36).toFixed(1)}" style="font-size:${fs.toFixed(1)}px;stroke:none;${fi === p ? 'font-weight:700;fill:var(--ink)' : ''}">${nm}</text>`;
        s += `<text x="${(cx0 + cw).toFixed(1)}" y="${(y + fs * .36).toFixed(1)}" text-anchor="end" style="font-size:${(fs - 1).toFixed(1)}px;fill:var(--muted);stroke:none">${K.usd(wPaid[p])}${narrow ? '' : ` · ${hin[p]}/${hout[p]}`}</text></g>`;
      }
      // payer key
      if (!narrow) { let lx = hx1 - [0, 1, 2].reduce((t, p) => t + 22 + K.payName(p).length * 6.4, 0); s += [0, 1, 2].map(p => { const x = lx; lx += 22 + K.payName(p).length * 6.4; return `<line x1="${x}" x2="${x + 12}" y1="8" y2="8" stroke="${K.payCol(p)}" stroke-width="2"/><text x="${x + 16}" y="12" style="font-size:10.5px">${K.payName(p)}</text>`; }).join(''); }
      s += `<text x="${hx0}" y="${H - 3}" style="font-size:10.5px;fill:var(--muted)">${narrow ? 'handoff = next claim, other provider' : 'handoff = a patient’s next claim at a different provider (not a referral; can be months apart)'}</text>`;
      svg.innerHTML = s;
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
      if (th) { const t = T[k]; K.tip(e, `<b>${K.esc(pname(t.a.p))} → ${K.esc(pname(t.b.p))}</b>${K.esc(K.KEYS.member.name(t.b.m))} · ${K.esc(K.payName(t.b.py))}<br>${K.mLab(t.a.mo)} day ${t.a.day} → ${K.mLab(t.b.mo)} day ${t.b.day}<br>next claim ${t.b.held ? 'held' : K.usd(t.b.paid) + ' paid'}`); }
      else if (g) K.tip(e, `<b>${K.esc(pname(p))}</b>${K.esc(K.D.dict.specialty[K.R.find(r => r.p === p).sp])}<br>${deg[p]} handoffs in all · click to pin`);
      else K.hideTip();
    });
    svg.addEventListener('pointerleave', () => { hover = null; hT = null; K.hideTip(); svg.redraw(); });
  },
});
