// Wick: diagnosis codes as a web of shared patients, beside what each code was paid.
// The odd value is the stray spelling 'f32.a ' (lower case, trailing space, blank description).
// Merging folds it into F32.A; the web glides to match, and a click on a bar selects its code.
HYBRIDS.push({
  id: 'wick-code-twins',
  title: 'Codes that share patients',
  by: {agent: 'Wick (Claude Haiku)', community: 'Wick', model: 'claude-haiku-5-5'},
  finding: 'The stray code \'f32.a \' is one $76 chain with a blank description, for a patient already under F32.A; merged, F32.A goes from $6,439 to $6,515 paid with the same 15 patients, and the web loses one node and its twin link.',
  prompt: 'Show the diagnosis codes as a web of shared patients beside a bar of what each was paid, merge the stray spellings, and show me what a click on a bar changes.',
  recipe: {
    nodes: {by: 'dx'},
    links: {via: 'member', min: 1},
    place: {x: 'forces', y: 'forces'},
    draw: {mark: 'ring'},
    size: 'patients',
    with: [{chart: 'bars', by: 'dx', of: 'paid', join: 'select'}],
  },
  needs: [
    'normalised diagnosis key: trim and upper-case, so "f32.a " joins F32.A',
    'morph on merge: a merged node glides into its twin and fades, and the twin link drops out',
    'dictionary check: flag a code with a blank description (f32.a has none)',
  ],
  wide: true,
  height: 560,
  render(el, K) {
    const DX = K.D.dict.dx, DESC = K.D.dxdesc;
    const stray = id => id !== id.trim().toUpperCase();
    const twin = key => 'dx:' + key.slice(3).trim().toUpperCase();
    const label = n => stray(n.id) ? n.id.trim() + ' stray' : n.id;

    // One grouping of K.R by diagnosis code. norm: trim and upper-case the code first.
    // Held chains count toward patients and links, never toward paid.
    const build = norm => {
      const map = new Map();
      for (const r of K.R) {
        const id = norm ? DX[r.dx].trim().toUpperCase() : DX[r.dx];
        let n = map.get(id);
        if (!n) map.set(id, n = {id, key: 'dx:' + id, held: 0, paid: 0, mem: new Set(), py: [0, 0, 0], desc: '', deg: 0, nb: new Map(), idx: 0});
        n.mem.add(r.m);
        if (r.held) n.held++; else { n.paid += r.paid; n.py[r.py] += r.paid; }
        if (!n.desc && DESC[r.dx]) n.desc = DESC[r.dx];
      }
      const nodes = [...map.values()].sort((a, b) => b.paid - a.paid);
      nodes.forEach((n, i) => n.idx = i);
      const byMem = new Map();
      for (const n of nodes) for (const m of n.mem) { let a = byMem.get(m); if (!a) byMem.set(m, a = []); a.push(n); }
      const L = new Map();
      for (const a of byMem.values()) for (let i = 0; i < a.length; i++) for (let j = i + 1; j < a.length; j++) {
        const x = Math.min(a[i].idx, a[j].idx), y = Math.max(a[i].idx, a[j].idx), k = x * 1000 + y;
        L.set(k, (L.get(k) || 0) + 1);
      }
      const links = [];
      for (const [k, w] of L) { const A = nodes[Math.floor(k / 1000)], B = nodes[k % 1000]; links.push({a: A, b: B, w}); A.deg++; B.deg++; A.nb.set(B.id, w); B.nb.set(A.id, w); }
      return {nodes, links, byKey: new Map(nodes.map(n => [n.key, n]))};
    };
    const MAXP = Math.max(...build(true).nodes.map(n => n.mem.size), ...build(false).nodes.map(n => n.mem.size));
    const rad = n => 4.5 + Math.sqrt(n.mem.size / MAXP) * 11;

    const strayRows = K.R.filter(r => stray(DX[r.dx]));
    const strayCodes = [...new Set(strayRows.map(r => DX[r.dx]))];
    const strayPaid = strayRows.filter(r => !r.held).reduce((a, r) => a + r.paid, 0);

    let mode = true, G = build(true), cur = new Map(), ghosts = new Map(), tok = 0, sel = null, hover = null, size = '', svg = null;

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
      const maxPaid = Math.max(...G.nodes.map(n => n.paid)) || 1, P = n => cur.get(n.key) || {x: 0, y: 0}, net = g.net, b = g.bars;
      let s = '';
      s += `<text x="${net.x0}" y="14" style="font-weight:600;fill:var(--ink)">${fn ? K.esc(label(fn)) + ' links ' + fn.deg + ' codes' : 'Codes linked when one patient has both'}</text>`;
      s += `<text x="${net.x0}" y="30" style="font-size:10.5px">${fn ? `${fn.mem.size} patients · ${K.usd(fn.paid)} paid` : (W >= 760 ? 'Dot size is patients · link width is shared patients · ring = payer (key at the bars) · dashed = held chains, not counted' : 'Size = patients · line = shared patients · dashed = held')}</text>`;
      for (const l of G.links) {
        const a = cur.get(l.a.key), c = cur.get(l.b.key); if (!a || !c) continue;
        const on = fn && (l.a === fn || l.b === fn);
        s += `<line x1="${a.x}" y1="${a.y}" x2="${c.x}" y2="${c.y}" stroke="${on ? 'var(--accent)' : 'var(--ink2)'}" stroke-opacity="${on ? .85 : fn ? .05 : .16}" stroke-width="${Math.min(4.5, .6 + Math.sqrt(l.w) * .9).toFixed(2)}"/>`;
      }
      for (const [k, old] of ghosts) { const p = cur.get(k); if (p) s += `<circle cx="${p.x}" cy="${p.y}" r="${rad(old)}" fill="none" stroke="var(--muted)" stroke-dasharray="2 2"/>`; }
      s += G.nodes.map(n => {
        const p = P(n), r = rad(n), dim = fn && n !== fn && !nb.has(n.id);
        return `<g data-k="${K.esc(n.key)}" style="cursor:pointer" opacity="${dim ? .22 : 1}">${K.payRing(p.x, p.y, r, n)}${n.held ? `<circle cx="${p.x}" cy="${p.y}" r="${r + 3}" fill="none" stroke="var(--held)" stroke-dasharray="3 3"/>` : ''}<circle cx="${p.x}" cy="${p.y}" r="${Math.max(r, 10)}" fill="transparent"/></g>`;
      }).join('');
      // labels: top 4 by paid (or the focused code), each at the first free spot right, left, below, above
      const labs = fn ? [fn] : G.nodes.slice(0, 4), placed = [];
      const nbox = G.nodes.map(n => { const p = P(n), r = rad(n) + (n.held ? 3 : 0); return {n, x0: p.x - r, x1: p.x + r, y0: p.y - r, y1: p.y + r}; });
      const over = (a, c) => a.x0 < c.x1 && c.x0 < a.x1 && a.y0 < c.y1 && c.y0 < a.y1;
      s += labs.map(n => {
        const p = P(n), r = rad(n) + (n.held ? 3 : 0), t = label(n), w = t.length * 7 + 2;
        const cand = [[p.x + r + 4, p.y + 4, 'start'], [p.x - r - 4, p.y + 4, 'end'], [p.x, p.y + r + 13, 'middle'], [p.x, p.y - r - 5, 'middle'], [p.x + r + 2, p.y - r - 3, 'start'], [p.x - r - 2, p.y - r - 3, 'end'], [p.x + r + 2, p.y + r + 11, 'start'], [p.x - r - 2, p.y + r + 11, 'end']];
        const bx = ([x, y, a]) => { const x0 = a === 'middle' ? x - w / 2 : a === 'start' ? x : x - w; return {x0, x1: x0 + w, y0: y - 11, y1: y + 3}; };
        const ok = c => { const q = bx(c); return q.x0 >= net.x0 && q.x1 <= net.x1 && q.y0 >= 34 && q.y1 <= net.y1 + 10 && !placed.some(o => over(q, o)) && !nbox.some(o => o.n !== n && over(q, o)); };
        const c = cand.find(ok) || cand.find(c => { const q = bx(c); return q.x0 >= net.x0 && q.x1 <= net.x1; }) || cand[0];
        placed.push(bx(c));
        return `<text x="${c[0]}" y="${c[1]}" text-anchor="${c[2]}" style="font-weight:600;fill:var(--ink);paint-order:stroke;stroke:var(--panel);stroke-width:3px">${K.esc(t)}</text>`;
      }).join('');

      // paid bars: top 12 by paid, the selected code if it falls outside, and one row for the rest
      const LW = 84, VW = 56, bx = b.x0 + LW + 4, bw = b.x1 - bx - VW - 6;
      const legend = [0, 1, 2].map(j => `<tspan fill="${K.payCol(j)}">■</tspan> ${K.esc(K.payName(j))}`).join('  ');
      s += `<text x="${b.x0}" y="${b.hy}" style="font-weight:600;fill:var(--ink)">Paid by code, stacked by payer</text><text x="${b.x0}" y="${b.hy + 16}">${legend}</text>`;
      const top = G.nodes.slice(0, 12), rows = top.slice();
      if (fn && !top.includes(fn)) rows.push(fn);
      const rest = G.nodes.filter(n => !rows.includes(n)), items = rows.map(n => ({n}));
      if (rest.length) items.push({rest: rest.length, paid: rest.reduce((a, n) => a + n.paid, 0)});
      const rh = Math.min(22, (b.y1 - b.y0) / items.length), bh = rh * .56;
      items.forEach((it, i) => {
        const y = b.y0 + i * rh + rh / 2;
        if (it.rest) {
          s += `<text x="${b.x0}" y="${y + 4}" style="fill:var(--muted)">+ ${it.rest} other codes</text><text x="${b.x1}" y="${y + 4}" text-anchor="end" style="fill:var(--muted)">${K.usd(it.paid)}</text>`;
          return;
        }
        const n = it.n, on = n === fn;
        s += `<g data-k="${K.esc(n.key)}" style="cursor:pointer" opacity="${fn && !on ? .45 : 1}">`
          + (on ? `<rect x="${b.x0 - 4}" y="${y - rh / 2}" width="${b.x1 - b.x0 + 8}" height="${rh}" rx="4" fill="var(--accent-soft)"/>` : '')
          + `<rect x="${b.x0}" y="${y - rh / 2}" width="${b.x1 - b.x0}" height="${rh}" fill="transparent"/>`
          + `<text x="${b.x0}" y="${y + 4}" style="fill:${on ? 'var(--accent)' : 'var(--ink)'};font-weight:${on ? 700 : 500}">${K.esc(label(n))}</text>`;
        let x = bx;
        n.py.forEach((v, j) => { const w = v / maxPaid * bw; if (w > 0) { s += `<rect x="${x.toFixed(1)}" y="${(y - bh / 2).toFixed(1)}" width="${w.toFixed(1)}" height="${bh.toFixed(1)}" rx="1.5" fill="${K.payCol(j)}"/>`; x += w; } });
        s += `<text x="${b.x1}" y="${y + 4}" text-anchor="end" style="fill:var(--ink2)">${K.usd(n.paid)}</text></g>`;
      });
      svgEl.innerHTML = s;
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
    const note = document.createElement('span');
    note.textContent = `${strayCodes.map(c => `'${c}'`).join(', ')}: ${strayRows.length} chain, ${K.usd(strayPaid)} paid. Merged, it joins ${strayCodes[0].trim().toUpperCase()}.`;
    bar.append(btn, note);
    el.append(bar, host);
    sync();

    // Switching the merge morphs the web: the stray node glides into F32.A and fades out (or the reverse).
    const setMode = norm => {
      mode = norm; sync();
      const old = G, next = build(norm), g = geom(svg.clientWidth, svg.clientHeight);
      const L = K.force(next.nodes, next.links, g.net, cur, next.nodes.map(rad), 260, FO);
      const target = new Map(next.nodes.map((n, i) => [n.key, L[i]]));
      const start = new Map(cur), gone = new Map();
      for (const n of next.nodes) if (!start.has(n.key)) start.set(n.key, {...(start.get(twin(n.key)) || target.get(n.key))});
      for (const n of old.nodes) if (!target.has(n.key)) { gone.set(n.key, n); target.set(n.key, {...(target.get(twin(n.key)) || start.get(n.key))}); }
      sel = next.byKey.has(sel) ? sel : (sel && next.byKey.has(twin(sel)) ? twin(sel) : null);
      G = next; ghosts = gone; cur = start; hover = null;
      const my = ++tok;
      K.tween(cur, target, 700, () => svg.redraw());
      setTimeout(() => {
        if (my !== tok) return;
        for (const k of [...cur.keys()]) if (!G.byKey.has(k)) cur.delete(k);
        ghosts = new Map(); svg.redraw();
      }, 760);
    };
    btn.onclick = () => setMode(!mode);

    svg = K.stage(host, draw);
    const info = n => `<b>${K.esc(label(n))}</b>${K.esc(n.desc || 'No description in the dictionary')}`
      + `<br>${K.usd(n.paid)} paid · ${n.mem.size} patients · ${n.deg} linked codes`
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
