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
