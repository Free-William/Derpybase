// The DERPYBase hourglass, rebuilt from pieces. The original page (architecture_app.html) animates files through a funnel,
// a burst into facts, one gate, one store, then copies, team views and the tools that read them. Here the shape is drawn from
// a recipe: which stretch of the hourglass shows, what its width measures (rows, fields or sources), whether the gate
// shows the held and refused rows, and which way it runs. Counts are read from pipeline.json (the input half, as
// tall_table_bridge.py and architecture_bridge.py read it) and from architecture_bridge's output half (K.PIPE.arch).
HYBRIDS.push({
  id: 'scene-hourglass',
  title: 'Architecture hourglass',
  data: 'pipeline',
  by: {agent: 'Claude (Sonnet)', community: 'Pipeline scenes', model: 'claude-sonnet-5-5'},
  finding: 'Rows swell about tenfold when each file row bursts into facts (2,204 file rows become 21,712 facts admitted), and with the 185 dictionary rows the one store holds 21,897.',
  prompt: 'Show how data flows like an hourglass: lots of files come in, squeeze through one gate into one store, then spread out into copies and views for each team, with the width showing how many sources.',
  words: ['hourglass', 'architecture', 'funnel', 'gate', 'store', 'sources', 'copies', 'team views', 'fields', 'width', 'neck', 'held'],
  hint: '“the hourglass from sources to reports, width showing fields” or “same but running top to bottom”.',
  glyph: '<path d="M2 3 C10 3 10 8 14 8 C18 8 18 3 26 3 L26 17 C18 17 18 12 14 12 C10 12 10 17 2 17 Z" fill="none" stroke="currentColor" stroke-width="1.4"/><circle cx="6" cy="10" r="1.4" fill="currentColor"/><circle cx="22" cy="10" r="1.4" fill="currentColor"/>',
  recipe: {data: 'pipeline', layers: {show: 'whole'}, width: {by: 'sources'}, gate: {show: 'both'}, orient: {is: 'horizontal'}},
  slots: [
    {path: 'layers.show', label: 'Layers', options: ['whole', 'in', 'neck', 'out']},
    {path: 'width.by', label: 'Width shows', options: ['rows', 'fields', 'sources']},
    {path: 'gate.show', label: 'The gate shows', options: ['hide', 'held', 'both']},
    {path: 'orient.is', label: 'Runs', options: ['horizontal', 'vertical']},
  ],
  fits(r) {
    const rowsOut = r.width.by === 'rows' && (r.layers.show === 'whole' || r.layers.show === 'out'), noGate = r.gate.show !== 'hide' && r.layers.show === 'out';
    if (rowsOut && noGate) return {why: 'Rows are counted from the files to the store, and the output half has no gate to show held rows.', label: 'Show the input half instead', fix: {path: 'layers.show', value: 'in'}};
    if (rowsOut) return {why: 'Rows are counted from the files to the store. The team views and the tools that read them hold fields, not rows, so their width can’t be rows.', label: 'Show the input half instead', fix: {path: 'layers.show', value: 'in'}};
    if (noGate) return {why: 'The output half starts after the gate, so there are no held or refused rows to show.', label: 'Hide the held and refused rows', fix: {path: 'gate.show', value: 'hide'}};
    return null;
  },
  needs: ['data: pipeline.json and the output half from architecture_bridge (surfaces, layers, fields)', 'shape: a stream whose width follows a measure, layer by layer', 'replay: build from empty, respecting reduced motion'],
  height: 520,
  wide: true,
  render(el, K, recipe) {
    const r = recipe || this.recipe, S = K.scene;
    if (!K.PIPE) { K.mount(el, '<p style="padding:12px;color:var(--held)">This form needs pipeline.json (window.PIPE).</p>'); return; }
    const F = S.facts(K.PIPE), A = F.arch, int = S.int, horiz = r.orient.is === 'horizontal', measure = r.width.by, gateShow = r.gate.show;
    const uid = 'hg' + Math.random().toString(36).slice(2, 7);
    if (!A && r.layers.show !== 'in' && r.layers.show !== 'neck') { K.mount(el, '<p style="padding:12px;color:var(--held)">The output half needs the architecture data (K.PIPE.arch), which this page was built without.</p>'); return; }
    const built = A ? A.surfaces.filter(s => s.form !== 'proposed') : [], later = A ? A.surfaces.filter(s => s.form === 'proposed') : [];
    const teams = A ? Object.values(A.layers) : [], heldAll = F.holdsGate + F.holdsIntake;
    // every layer: a name, a width for each measure (null where it isn't counted), and what to call the count
    // u: what to call the count, long and (narrow) short. Fields are the 89 column names the files carry, then the 40 dictionary words each column is mapped to.
    const ALL = [
      {id: 'files', name: 'Files arrive', rows: F.filesRows, fields: F.columns, sources: F.sourceCount, u: ['file rows', 'column names', 'sources'], us: ['rows', 'names', 'sources']},
      {id: 'funnel', name: 'Funnel', rows: F.filesRows, fields: F.dictKeys, sources: F.sourceCount, u: ['rows', 'dictionary words', 'sources'], us: ['rows', 'words', 'sources']},
      {id: 'burst', name: 'Burst', rows: F.factRows, fields: F.dictKeys, sources: F.sourceCount, u: ['facts', 'dictionary words', 'sources'], us: ['facts', 'words', 'sources']},
      {id: 'gate', name: 'One gate', rows: F.factRows, fields: F.dictKeys, sources: F.sourceCount, u: ['facts pass', 'dictionary words', 'sources'], us: ['pass', 'words', 'sources']},
      {id: 'store', name: 'One store', rows: F.tall, fields: F.dictKeys, sources: 1, u: ['rows', 'dictionary words', 'store'], us: ['rows', 'words', 'store']},
      {id: 'copies', name: 'Copies for speed', rows: A ? built.reduce((a, s) => a + (s.rows || 0), 0) : null, fields: A ? A.fields : null, sources: built.length, u: ['rows', 'fields', 'copies'], us: ['rows', 'fields', 'copies']},
      {id: 'views', name: 'Team views', rows: null, fields: A ? A.fields : null, sources: teams.length, u: ['rows', 'fields', 'teams'], us: ['rows', 'fields', 'teams']},
      {id: 'outputs', name: 'Who reads it', rows: null, fields: A ? A.fields : null, sources: A ? A.outputs.length : null, u: ['rows', 'fields', 'readers'], us: ['rows', 'fields', 'readers']},
    ];
    const SHOW = {whole: ALL.map(l => l.id), in: ['files', 'funnel', 'burst', 'gate', 'store'], neck: ['funnel', 'burst', 'gate', 'store'], out: ['store', 'copies', 'views', 'outputs']}[r.layers.show];
    const L = ALL.filter(l => SHOW.includes(l.id)), n = L.length, mi = ['rows', 'fields', 'sources'].indexOf(measure);
    // a layer that doesn't count this measure keeps the width of the last one that did (only a refused recipe, such as rows through the output half, gets here)
    let lastW = 0; const carried = new Map(L.map(l => [l.id, l[measure] == null ? lastW : (lastW = l[measure])])), val = l => carried.get(l.id);
    // 2,204 file rows are compared with the 21,712 facts admitted from them (not the 22,388 intake rows, which also hold the dictionary's 185 rows and the East Calder file twice);
    // the store's 21,897 rows are those facts plus the dictionary rows.
    const burstT = `${int(F.filesRows)} file rows burst into facts, ${int(F.factRows)} of them admitted`, storeT = `with the ${int(F.dictRows)} dictionary rows they make one store of ${int(F.tall)}`;
    const caption = {whole: `${burstT}; ${storeT}, which fans out to ${built.length} copies and ${teams.length} team views`,
      in: `${burstT}; ${storeT}`,
      neck: `${int(F.factRows)} facts pass one gate (${int(heldAll)} held, ${int(F.refused)} rows sent back); ${storeT}`,
      out: A ? `One store of ${int(F.tall)} rows fans out to ${built.length} copies and ${teams.length} team views (${A.fields} fields) for ${A.outputs.length} kinds of reader` : ''}[r.layers.show];
    let prog = 1, cancel = null;
    const svg = K.stage(el, (svg, W, H) => {
      const narrow = W < 640, m = 12, px = narrow ? 10 : 12;
      const cap = S.wrap(caption, W - 2 * m - 92, 12.5), top = 14 + cap.length * 16 + 10;
      const dim = (v, a, b) => a + (b - a) * Math.sqrt(Math.max(0, v) / Math.max(1, ...L.map(val)));
      let s = '', cx, cy, flow0, flowL, maxW, labW = 0, labX = 0;
      if (horiz) { flow0 = m; flowL = W - 2 * m; const labH = narrow ? 74 : 44, avH = H - top - labH - 6; cy = top + avH / 2; maxW = Math.min(avH * (gateShow === 'hide' ? .82 : .6), 250); }
      else { const hasBox = SHOW.includes('gate') && gateShow !== 'hide', gut = hasBox ? (narrow ? 64 : 92) + 10 : 0; labW = narrow ? 120 : 200; maxW = Math.max(60, Math.min(W - labW - 2 * m - 30 - gut, 230)); cx = m + 26 + maxW / 2; labX = cx + maxW / 2 + 14 + gut; labW = Math.max(80, W - labX - m); flow0 = top + 4; flowL = H - flow0 - 8; }
      const pos = (u, v) => horiz ? [flow0 + u * flowL, cy + v] : [cx + v, flow0 + u * flowL];
      const U = i => (i + .5) / n, Wd = L.map(l => dim(val(l), maxW * .1, maxW));
      const nodes = [[0, Wd[0]], ...L.map((l, i) => [U(i), Wd[i]]), [1, Wd[n - 1]]];
      const edge = sgn => nodes.map(([u, w], i) => { const [x, y] = pos(u, sgn * w / 2); if (!i) return `M${x.toFixed(1)} ${y.toFixed(1)}`; const [pu, pw] = nodes[i - 1], mu = (pu + u) / 2, a = pos(mu, sgn * pw / 2), b = pos(mu, sgn * w / 2); return `C${a[0].toFixed(1)} ${a[1].toFixed(1)} ${b[0].toFixed(1)} ${b[1].toFixed(1)} ${x.toFixed(1)} ${y.toFixed(1)}`; }).join('');
      const back = nodes.slice().reverse().map(([u, w], i, arr) => { const [x, y] = pos(u, w / 2); if (!i) return `L${x.toFixed(1)} ${y.toFixed(1)}`; const [pu, pw] = arr[i - 1], mu = (pu + u) / 2, a = pos(mu, pw / 2), b = pos(mu, w / 2); return `C${a[0].toFixed(1)} ${a[1].toFixed(1)} ${b[0].toFixed(1)} ${b[1].toFixed(1)} ${x.toFixed(1)} ${y.toFixed(1)}`; }).join('');
      cap.forEach((l, i) => { s += S.text(K, m, 18 + i * 16, l, {px: 12.5, w: 700, c: 'var(--ink)'}); });
      s += `<defs><clipPath id="${uid}"><rect class="cs" x="0" y="0" width="${W}" height="${H}"/></clipPath></defs><g clip-path="url(#${uid})">`;
      s += `<path d="${edge(-1)}${back}Z" fill="var(--line2)" stroke="#a9a4cf" stroke-width="1.4"/>`;
      // the layers
      const idx = id => L.findIndex(l => l.id === id), at = (id, v = 0) => pos(U(idx(id)), v), seed = K.seeded(11);
      const dot = (x, y, rr, c) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${rr}" fill="${c}"/>`;
      const doc = (x, y, sz, c) => `<g><rect x="${(x - sz / 2).toFixed(1)}" y="${(y - sz * .6).toFixed(1)}" width="${sz.toFixed(1)}" height="${(sz * 1.2).toFixed(1)}" rx="2.5" fill="var(--panel)" stroke="${c}" stroke-width="1.6"/>${sz > 14 ? [-.25, 0, .25].map(d => `<line x1="${(x - sz * .28).toFixed(1)}" x2="${(x + sz * .28).toFixed(1)}" y1="${(y + sz * d * 1.2).toFixed(1)}" y2="${(y + sz * d * 1.2).toFixed(1)}" stroke="${c}" stroke-width="1.2"/>`).join('') : ''}</g>`;
      const spread = (id, k, gapMax) => { const w = Wd[idx(id)], g = Math.min(gapMax, (w - 8) / k); return Array.from({length: k}, (_, j) => (j - (k - 1) / 2) * g); };
      const q = [];   // label rows: [layer index, title, count, detail]
      if (idx('files') >= 0) { const vs = spread('files', 4, 56), sz = Math.max(9, Math.min(26, Math.abs(vs[1] - vs[0]) - 5 || 20)); F.payers.forEach((p, j) => { const [x, y] = at('files', vs[j]); s += doc(x, y, sz, S.COL[p.code]); }); }
      if (idx('funnel') >= 0) { const w = Wd[idx('funnel')]; for (let j = 0; j < 9; j++) { const [x, y] = at('funnel', (seed() - .5) * w * .8), sh = ['BB', 'EC', 'HW', 'ALL'][j % 4]; s += horiz ? `<rect x="${(x + (seed() - .5) * 26).toFixed(1)}" y="${y.toFixed(1)}" width="9" height="3" rx="1" fill="${S.COL[sh]}"/>` : `<rect x="${x.toFixed(1)}" y="${(y + (seed() - .5) * 26).toFixed(1)}" width="3" height="9" rx="1" fill="${S.COL[sh]}"/>`; } }
      if (idx('burst') >= 0) { const w = Wd[idx('burst')]; for (let j = 0; j < 44; j++) { const [x, y] = at('burst', (seed() - .5) * w * .86), [dx, dy] = horiz ? [(seed() - .5) * flowL / n * .8, 0] : [0, (seed() - .5) * flowL / n * .8]; s += dot(x + dx, y + dy, 2.2, S.COL[['BB', 'EC', 'HW', 'ALL'][Math.floor(seed() * 4)]]); } }
      if (idx('gate') >= 0) {
        const w = Wd[idx('gate')], bl = Math.max(10, Math.min(18, w * .35)), thick = 7, [gx, gy] = at('gate');
        const bar = sgn => { const [x, y] = at('gate', sgn * (w / 2 - bl / 2)); return horiz ? `<rect x="${(x - thick / 2).toFixed(1)}" y="${(y - bl / 2).toFixed(1)}" width="${thick}" height="${bl.toFixed(1)}" rx="3.5" fill="#2c2c38"/>` : `<rect x="${(x - bl / 2).toFixed(1)}" y="${(y - thick / 2).toFixed(1)}" width="${bl.toFixed(1)}" height="${thick}" rx="3.5" fill="#2c2c38"/>`; };
        const [x1, y1] = at('gate', -(w / 2 - bl)), [x2, y2] = at('gate', w / 2 - bl);
        s += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="${S.OK}" stroke-dasharray="3 4" stroke-width="1.4"/>${bar(-1)}${bar(1)}`;
        const [cxk, cyk] = at('gate', 0); /* on the passage itself, clear of the boxes' labels */ s += `<circle cx="${cxk.toFixed(1)}" cy="${cyk.toFixed(1)}" r="9" fill="${S.OK}"/><path d="M${(cxk - 4).toFixed(1)} ${cyk.toFixed(1)} l3 3.2 l5.5 -6" fill="none" stroke="#fff" stroke-width="2"/>`;
        const near = Math.max(Wd[Math.max(0, idx('gate') - 1)], w, Wd[Math.min(n - 1, idx('gate') + 1)]) / 2 + 12;
        const box = (side, label, count, c, dots) => {   // a dashed box beside the stream, with a count
          const bw = narrow ? 64 : 92, bh = 30, [x, y] = at('gate', side * (near + (side < 0 ? 22 : 0) + bh / 2)), bx = horiz ? x - bw / 2 : cx + maxW / 2 + 8;
          let by = horiz ? y - bh / 2 : (side > 0 ? gy + 4 : gy - bh - 18);
          if (horiz) by = Math.max(top + 4, Math.min(by, H - (narrow ? 66 : 34) - 20 - bh - (narrow ? 24 : 14)));   // never down into the layer labels, nor up into the caption
          let o = `<rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${bw}" height="${bh}" rx="7" fill="${c}" fill-opacity=".1" stroke="${c}" stroke-dasharray="4 3"/>`;
          if (dots) for (let j = 0; j < dots; j++) o += dot(bx + 9 + (j % 7) * ((bw - 18) / 6), by + 9 + Math.floor(j / 7) * 11, 3, c);
          else o += S.text(K, bx + bw / 2, by + 19, '✗ ' + count, {px: 11, w: 750, c, a: 'middle'});
          if (dots) { const ls = narrow || !horiz ? [`${count} held`, S.heldSplit(F)] : [S.heldLine(F)]; ls.forEach((t, j) => { o += S.text(K, bx + bw / 2, by + bh + 12 + j * 11, t, {px: 10, w: 650, c, a: 'middle'}); }); } else o += S.text(K, bx + bw / 2, by + bh + 12, label, {px: 10, w: 650, c, a: 'middle'});
          return o;
        };
        if (gateShow !== 'hide') s += box(1, '', heldAll, S.HELD, heldAll);
        if (gateShow === 'both') s += box(-1, 'sent back', int(F.refused), '#a8559a', 0);
      }
      if (idx('store') >= 0) { const [x, y] = at('store'), w = horiz ? 40 : 56, h = horiz ? 74 : 40, ww = horiz ? w : h, hh = horiz ? h : w; s += `<rect x="${(x - ww / 2).toFixed(1)}" y="${(y - hh / 2).toFixed(1)}" width="${ww}" height="${hh}" rx="9" fill="#2c2c38"/>` + Array.from({length: 7}, (_, j) => horiz ? `<line x1="${x - 12}" x2="${x + 12}" y1="${(y - 28 + j * 9.3).toFixed(1)}" y2="${(y - 28 + j * 9.3).toFixed(1)}" stroke="${j === 3 ? S.IND : '#bdbdc9'}" stroke-width="2"/>` : `<line y1="${y - 12}" y2="${y + 12}" x1="${(x - 28 + j * 9.3).toFixed(1)}" x2="${(x - 28 + j * 9.3).toFixed(1)}" stroke="${j === 3 ? S.IND : '#bdbdc9'}" stroke-width="2"/>`).join(''); }
      if (idx('copies') >= 0) {
        const items = [...built, ...later], vs = spread('copies', items.length, 34), sz = narrow ? 11 : 15;
        items.forEach((it, j) => { const [x, y] = at('copies', vs[j]), lat = it.form === 'proposed'; s += `<rect x="${(x - sz / 2).toFixed(1)}" y="${(y - sz / 2).toFixed(1)}" width="${sz}" height="${sz}" rx="3" fill="${lat ? 'none' : 'var(--panel)'}" stroke="${lat ? 'var(--muted)' : 'var(--ink2)'}" stroke-width="1.5" ${lat ? 'stroke-dasharray="3 2"' : ''}/>`;
          if (!narrow && horiz) s += S.text(K, x + sz / 2 + 4, y + 4, it.tiny, {px: 10, w: 600, c: lat ? 'var(--muted)' : 'var(--ink2)'}); });
      }
      if (idx('views') >= 0) {
        const vs = spread('views', teams.length, 70), ww = Math.max(14, Math.min(horiz ? flowL / n * .8 : 64, 72)), hh2 = Math.max(18, Math.min(44, Wd[idx('views')] / teams.length * .85));
        teams.forEach((t, j) => { const [x, y] = at('views', vs[j]), rx = horiz ? ww / 2 : Math.min(36, Wd[idx('views')] / teams.length / 2), ry = horiz ? hh2 / 2 : 18;
          s += `<ellipse cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" rx="${(horiz ? ww / 2 : rx).toFixed(1)}" ry="${(horiz ? hh2 / 2 : ry).toFixed(1)}" fill="${t.col}" fill-opacity=".14" stroke="${t.col}" stroke-width="1.6"/>`;
          if (!narrow || ww > 30) s += S.text(K, x, y - 1, narrow ? t.name.slice(0, 4) : t.name, {px: narrow ? 9 : 11, w: 750, c: t.col, a: 'middle'}) + S.text(K, x, y + 11, String(t.fields), {px: 10, w: 650, c: t.col, a: 'middle'}); });
      }
      if (idx('outputs') >= 0) { const vs = spread('outputs', A.outputs.length, 36), c = narrow ? 8 : 10; A.outputs.forEach((o, j) => { const [x, y] = at('outputs', vs[j]); s += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${c}" fill="var(--panel)" stroke="var(--ink)" stroke-width="1.5"/>` + S.text(K, x, y + 3.5, ['☺', '▦', '▤', '✦'][j] || o[0], {px: 9.5, w: 750, c: 'var(--ink)', a: 'middle'}); if (!narrow && horiz) s += S.text(K, x + c + 4, y + 4, o, {px: 10, w: 600, c: 'var(--ink2)'}); }); }
      s += '</g>';
      // labels: the layer name and its count for the measure in use
      const tight = narrow || (horiz && flowL / n < 135), countOf = (l, i) => l[measure] == null ? '' : `${int(l[measure])} ${(tight ? l.us : l.u)[mi]}`;   // short units when the labels sit closer than a long one is wide
      L.forEach((l, i) => {
        const t = l.name, c = countOf(l, i);
        if (horiz) { const [x] = pos(U(i), 0), by = H - (narrow ? 66 : 34) + (narrow && i % 2 ? 28 : 0), tt = narrow ? t.replace('Files arrive', 'Files').replace('Copies for speed', 'Copies').replace('Team views', 'Teams').replace('Who reads it', 'Readers') : t;
          const half = Math.max(tt.length * (narrow ? 10 : 12.5) * .31, c.length * (narrow ? 9.5 : 11) * .28) + 2, lx = Math.max(m + half, Math.min(W - m - half, x));   // keep the whole label inside the drawing
          s += S.text(K, lx, by, tt, {px: narrow ? 10 : 12.5, w: 750, c: 'var(--ink)', a: 'middle'}) + S.text(K, lx, by + (narrow ? 11 : 15), c, {px: narrow ? 9.5 : 11, w: 500, c: 'var(--muted)', a: 'middle'}); }
        else { const [, y] = pos(U(i), 0); s += S.text(K, labX, y - 2, t, {px: 12.5, w: 750, c: 'var(--ink)'}) + S.text(K, labX, y + 13, c, {px: 11, w: 500, c: 'var(--muted)'}); }
      });
      if (horiz && !narrow && idx('files') >= 0) { const d = F.payers.map(p => `${p.name} ${int(p.rows)}`).join(' · '); s += S.text(K, m, H - 2, narrow ? 'Files: ' + d.replace(/ /g, ' ') : 'Rows in the files: ' + d, {px: 9.5, w: 500, c: 'var(--muted)'}); }
      if (!horiz && !narrow && idx('files') >= 0) { const [, y] = pos(U(idx('files')), 0); S.wrap(F.payers.map(p => `${p.name} ${int(p.rows)}`).join(', '), labW, 10).slice(0, 4).forEach((l, j) => { s += S.text(K, labX, y + 26 + j * 11, l, {px: 9.5, w: 500, c: 'var(--muted)'}); }); }
      K.mount(svg, s);
      svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', `The architecture hourglass, ${r.layers.show}, width shows ${measure}. ${caption}.`);
      svg._geo = {W, H, horiz}; apply(svg);
    });
    function apply(svg) { const g = svg._geo, c = svg.querySelector('.cs'); if (!c) return; const p = S.ease(prog); if (g.horiz) { c.setAttribute('width', g.W * p + 1); c.setAttribute('x', 0); } else { c.setAttribute('width', g.W); c.setAttribute('height', g.H * p + 1); } }
    const play = () => { if (cancel) cancel(); cancel = S.animate(2600, p => { prog = p; apply(svg); }, () => { prog = 1; apply(svg); }); };
    S.replayButton(el, K, play);
    const sig = r.layers.show + '|' + r.orient.is, was = S.last[this.id]; S.last[this.id] = sig;
    if (!S.reduced(K) && was !== sig) play();
  },
});
