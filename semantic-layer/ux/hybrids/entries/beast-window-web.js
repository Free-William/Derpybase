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
