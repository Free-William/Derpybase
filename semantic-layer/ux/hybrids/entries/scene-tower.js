// The tall-table tower, rebuilt from pieces. The original page (tall_table_app.html) animates intake rows into one tall
// table with seven columns, then shows the reports that read them. Here the same counts (read from pipeline.json the way
// tall_table_bridge.py reads them) are drawn from a recipe: how far the stack goes, which tag colours the rows, whether a
// mark is one row or a block of rows, and which picture draws it (the tower, baggage tags or index cards).
// "Build it" replays the stacking from empty. With prefers-reduced-motion the picture is simply final.
HYBRIDS.push({
  id: 'scene-tower',
  title: 'Tall-table tower',
  data: 'pipeline',
  by: {agent: 'Claude (Sonnet)', community: 'Pipeline scenes', model: 'claude-sonnet-5-5'},
  finding: 'Of 22,388 intake rows, 21,897 were admitted to the tall table; the rest were 441 rows of a file sent back, 40 repeats of facts already known and 10 held for a person.',
  prompt: 'Show the tall table as a tower: stack the incoming rows through the gate into one tall table, coloured by where they came from, with the reports that read its columns.',
  words: ['tower', 'stack', 'tall table', 'tall rows', 'intake', 'tags', 'reports', 'report columns', 'baggage', 'index cards', 'build it'],
  hint: '“stack intake rows into tags coloured by source” or “same but drawn as baggage tags”.',
  glyph: [[3, 15, 8], [3, 11, 14], [3, 7, 10]].map(([x, y, w]) => `<rect x="${x}" y="${y}" width="${w + 4}" height="2.6" fill="currentColor" opacity=".55"/>`).join('') + '<rect x="21" y="3" width="4" height="14" fill="currentColor"/>',
  recipe: {data: 'pipeline', stage: {upto: 'reports'}, tag: {by: 'source'}, scale: {per: 1}, scene: {as: 'tower'}},
  slots: [
    {path: 'stage.upto', label: 'Stack up to', options: ['intake', 'tags', 'table', 'reports']},
    {path: 'tag.by', label: 'Coloured by', options: ['none', 'source', 'origin', 'time', 'approval']},
    {path: 'scale.per', label: 'Grouping', options: [1, 100, 1000]},
    {path: 'scene.as', label: 'Drawn as', options: ['tower', 'bags', 'cards']},
  ],
  fits(r, K) {
    const fixes = [], why = [];
    if (r.scene.as !== 'tower' && r.scale.per === 1) { fixes.push({path: 'scale.per', value: 100}); why.push(`${r.scene.as === 'bags' ? 'Bags' : 'Cards'} are drawn one per block of rows, because one for each of the 22,388 rows would not fit.`); }
    if (r.scene.as === 'cards' && r.tag.by === 'none') { fixes.push({path: 'tag.by', value: 'source'}); why.push('Cards need a tag to split by: the coloured tab on each card says which.'); }
    if (r.stage.upto === 'intake' && (r.tag.by === 'time' || r.tag.by === 'approval')) { fixes.push({path: 'stage.upto', value: 'tags'}); why.push(`${r.tag.by === 'time' ? 'The date a row was learned' : 'The gate result'} is a tag a row gains at the gate, so intake rows don't have it yet.`); }
    if (!fixes.length) return null;
    return fixes.length === 1 ? {why: why[0], fix: fixes[0]} : {why: why.join(' '), label: 'Use ' + fixes.map(f => f.path === 'scale.per' ? 'blocks of 100 rows' : f.path === 'tag.by' ? 'source colours' : 'the stack up to the tags').join(' and '), fix: {set: fixes}};
  },
  needs: ['data: pipeline.json (files, gate outcomes, log), not claim rows', 'mark: a block of N rows, coloured by the majority tag', 'scene: the same stages drawn as a tower, baggage tags or index cards', 'replay: build from empty, respecting reduced motion'],
  height: 520,
  wide: true,
  render(el, K, recipe) {
    const r = recipe || this.recipe, S = K.scene;
    if (!K.PIPE) { K.mount(el, '<p style="padding:12px;color:var(--held)">This form needs pipeline.json (window.PIPE).</p>'); return; }
    const F = S.facts(K.PIPE), STAGES = ['intake', 'tags', 'table', 'reports'], nst = STAGES.indexOf(r.stage.upto) + 1;
    const tag = r.tag.by, per = r.scale.per, scene = r.scene.as, int = S.int, uid = 'tw' + Math.random().toString(36).slice(2, 7);
    const RI = S.runs(F, tag, false), RT = S.runs(F, tag, true);
    const col = R => k => (R.key.find(e => e.k === k) || {color: S.MUTE}).color;
    const LANES = ['about', 'word', 'value', 'from', 'true from', 'learned', 'approved?'], HOT = {source: 3, origin: 0, time: 5, approval: 6};
    const NAMES = {tower: ['Intake', 'The gate', 'The tall table', 'Reports'], bags: ['Unpacked bags', 'Security', 'The carousel', 'Reports read tags'], cards: ['Cards', 'The desk', 'One drawer', 'Layouts']}[scene], SHORT = {tower: ['Intake', 'Gate', 'Tall table', 'Reports'], bags: ['Bags', 'Security', 'Carousel', 'Reports'], cards: ['Cards', 'Desk', 'Drawer', 'Layouts']}[scene];
    const unit = per === 1 ? 'Each mark is one row.' : `Each ${scene === 'bags' ? 'bag' : scene === 'cards' ? 'card' : 'block'} holds up to ${int(per)} rows of one kind: ${S.cellNote(RI, per, nst >= 3 ? RT : null)}.`;
    const reports = [
      {t: 'Back to a wide table', s: 'Wide table', lane: 'about, word, value', n: `${F.dictKeys} words`, b: `the ${F.dictKeys} dictionary words become the columns`},
      {t: 'What did we know then?', s: 'Known then', lane: 'learned', n: `${int(F.known[F.known.length - 1].claims)} claims`, b: F.known.map(k => `${int(k.claims)} by ${k.asOf}`).join(' · ')},
      {t: 'Approved facts only', s: 'Approved', lane: 'approved?', n: F.approvals ? `${int(F.approvals.approved)} rows` : 'no split', b: S.approvedLine(F)},   // the store's own split, as tall_table_bridge.py counts it
      {t: 'Trace a number home', s: 'Trace home', lane: 'from', n: `${F.nBatches} batches`, b: `every row names its batch and source row: ${F.nBatches} batches, ${F.files} files`},
      {t: 'What does each word mean?', s: 'Word meanings', lane: 'word', n: `${F.dictRows} rows`, b: `the ${F.dictRows} dictionary rows become a ${F.wiki}-page wiki`},
    ];
    const caption = [`${int(F.intake)} intake rows, every one the same shape`, `${int(F.intake)} rows reach the gate; ${int(F.admitted)} are admitted and gain their tags`,
      `${int(F.intake)} intake rows become ${int(F.tall)} tall rows, all with the same columns`, `${int(F.intake)} intake rows become ${int(F.tall)} tall rows, and every report reads one column of them`][nst - 1];
    let prog = 1, cancel = null;
    const svg = K.stage(el, (svg, W, H0) => {
      const narrow = W < 640, m = 12, gap = narrow ? 12 : 22, px = narrow ? 10.5 : 12;
      const cap = S.wrap(caption, W - 2 * m - 92, 12.5), hy = 18 + cap.length * 16 + 12, wideTable = !narrow && nst >= 3;
      const y0 = hy + (wideTable ? 62 : 30);
      // the key under the stacks
      const items = RI.key.map(e => ({e, w: 22 + `${e.label} ${int(e.n)}`.length * 6.1}));
      const kr = []; { let row = [], used = 0; for (const it of items) { if (used + it.w > W - 2 * m && row.length) { kr.push(row); row = []; used = 0; } row.push(it); used += it.w; } if (row.length) kr.push(row); }
      const note = narrow && nst >= 3 && scene === 'tower' ? S.wrap('Table columns: ' + LANES.join(', '), W - 2 * m, 10) : [];
      const keyLines = S.wrap((tag === 'none' ? 'Colour is off. ' : `Colour: ${S.tagLabel[tag]}. `) + unit, W - 2 * m, 11), keyH = 8 + keyLines.length * 14 + (tag === 'none' ? 0 : kr.length * 17) + note.length * 13 + 4;
      // a narrow drawing grows until the five report cards (and the key under them) fit, instead of squeezing them
      const h0 = el.__h0 || (el.__h0 = H0), H = narrow ? Math.max(h0, y0 + (nst >= 4 ? 5 * 60 : 150) + keyH + 12) : h0;
      if (narrow) el.style.height = H + 'px'; else if (el.__h0) el.style.height = h0 + 'px';
      const yB = H - keyH - 6, hh = Math.max(80, yB - y0);
      // column widths: the stages that are in, shares of the width
      const base = narrow ? [64, 76, 124, 118] : [150, 170, 400, 320], inc = base.slice(0, nst), avail = W - 2 * m - gap * (nst - 1), k = Math.min(avail / inc.reduce((a, b) => a + b, 0), nst === 1 ? 1.6 : 1.5);
      const wd = inc.map(b => b * k); let x = m; const X = wd.map(w => { const v = x; x += w + gap; return v; });
      let s = `<defs><clipPath id="${uid}i"><rect class="ci" x="0" y="0" width="${W}" height="${H}"/></clipPath><clipPath id="${uid}t"><rect class="ct" x="0" y="0" width="${W}" height="${H}"/></clipPath>`;
      s += `<pattern id="${uid}h" width="8" height="${per === 1 ? 2 : Math.max(3, hh / Math.ceil(F.tall / per) * 0 + 6)}" patternUnits="userSpaceOnUse"><rect width="8" height="${per === 1 ? .7 : 1.2}" fill="var(--panel)" opacity=".75"/></pattern></defs>`;
      cap.forEach((l, i) => { s += S.text(K, m, 18 + i * 16, l, {px: 12.5, w: 700, c: 'var(--ink)'}); });
      const head = (i, name, sub) => { name = narrow ? SHORT[i] : name; s += S.text(K, X[i], hy + 4, name, {px: narrow ? 12 : 13.5, w: 750, c: 'var(--ink)'}); S.wrap(sub, wd[i], 10.5).slice(0, 2).forEach((l, j) => { s += S.text(K, X[i], hy + 18 + j * 12, l, {px: 10.5, w: 500, c: 'var(--muted)'}); }); };
      const panel = (xx, w, extra) => `<rect x="${xx}" y="${y0}" width="${w}" height="${hh}" rx="${scene === 'bags' && extra ? Math.min(w / 2, 40) : 8}" fill="var(--line2)" stroke="${extra === 'ink' ? 'var(--ink)' : 'var(--line)'}" stroke-width="${extra === 'ink' ? 1.8 : 1}"/>`;
      // units for the bags and the cards: one glyph per block of rows
      const glyphs = (R, xx, w, pad) => {
        const cells = S.cells(R, per), g = S.grid(cells, xx + pad, y0 + pad, w - 2 * pad, hh - 2 * pad), c = col(R);
        return g.map(u => { const sz = Math.max(2, Math.min(u.w, u.h) - 1.6), cx = u.x + (u.w - sz) / 2, cy = u.y + (u.h - sz) / 2, cc = tag === 'none' ? S.MUTE : c(u.cell.k);
          if (scene === 'bags') return `<path d="M${(cx + sz * .3).toFixed(1)} ${(cy + sz * .3).toFixed(1)} q${(sz * .2).toFixed(1)} ${(-sz * .32).toFixed(1)} ${(sz * .4).toFixed(1)} 0" fill="none" stroke="${cc}" stroke-width="${Math.max(.8, sz * .08).toFixed(1)}"/><rect x="${cx.toFixed(1)}" y="${(cy + sz * .28).toFixed(1)}" width="${sz.toFixed(1)}" height="${(sz * .72).toFixed(1)}" rx="${(sz * .16).toFixed(1)}" fill="${cc}"/>${sz > 9 ? `<rect x="${(cx + sz * .3).toFixed(1)}" y="${(cy + sz * .5).toFixed(1)}" width="${(sz * .4).toFixed(1)}" height="${(sz * .22).toFixed(1)}" rx="1.5" fill="var(--panel)" opacity=".85"/>` : ''}`;
          return `<rect x="${cx.toFixed(1)}" y="${cy.toFixed(1)}" width="${sz.toFixed(1)}" height="${(sz * .8).toFixed(1)}" rx="2" fill="var(--panel)" stroke="var(--line)"/><rect x="${cx.toFixed(1)}" y="${cy.toFixed(1)}" width="${sz.toFixed(1)}" height="${(sz * .3).toFixed(1)}" rx="2" fill="${cc}"/>${sz > 10 ? `<rect x="${(cx + sz * .12).toFixed(1)}" y="${(cy + sz * .5).toFixed(1)}" width="${(sz * .76).toFixed(1)}" height="1.2" fill="var(--muted)" opacity=".6"/><rect x="${(cx + sz * .12).toFixed(1)}" y="${(cy + sz * .64).toFixed(1)}" width="${(sz * .5).toFixed(1)}" height="1.2" fill="var(--muted)" opacity=".6"/>` : ''}`; }).join('');
      };
      const blocks = (R, xx, yy, w, h, colorOf) => {
        const g = S.grid(S.cells(R, per), xx, yy, w, h);
        return g.map(u => `<rect x="${(u.x + .6).toFixed(1)}" y="${(u.y + .6).toFixed(1)}" width="${Math.max(1, u.w - 1.2).toFixed(1)}" height="${Math.max(1, u.h - 1.2).toFixed(1)}" rx="1" fill="${colorOf(u.cell.k)}"/>`).join('');
      };
      const stack = (R, xx, w) => scene !== 'tower' ? glyphs(R, xx, w, scene === 'bags' ? w * .1 + 5 : 6)
        : tag === 'none' && per > 1 ? blocks(R, xx + 5, y0 + 5, w - 10, hh - 10, () => S.MUTE)
        : tag === 'none' ? `<rect x="${xx + 5}" y="${y0 + 5}" width="${w - 10}" height="${hh - 10}" fill="${S.MUTE}" opacity=".55"/><rect x="${xx + 5}" y="${y0 + 5}" width="${w - 10}" height="${hh - 10}" fill="url(#${uid}h)"/>`
        : per === 1 ? S.mosaic(R, xx + 5, y0 + 5, w - 10, hh - 10, col(R)).svg : blocks(R, xx + 5, y0 + 5, w - 10, hh - 10, col(R));
      // 1. intake
      head(0, NAMES[0], narrow ? `${int(F.intake)} rows` : `${int(F.intake)} tall rows`);
      s += panel(X[0], wd[0], 'bag') + `<g clip-path="url(#${uid}i)">${stack(RI, X[0], wd[0])}</g>`;
      // 2. the gate
      if (nst >= 2) {
        const gx = X[1], gw = wd[1];
        s += `<g class="gg"><path d="M${X[0] + wd[0] + gap / 2 - 3} ${y0 + hh / 2 - 4} l6 4 l-6 4z" fill="var(--muted)"/>`;
        head(1, NAMES[1], narrow ? 'tags, checks' : scene === 'tower' ? 'adds tags, checks, admits' : 'checks every one');
        s += `<line x1="${gx + 2}" x2="${gx + 2}" y1="${y0}" y2="${y0 + hh}" stroke="${S.OK}" stroke-width="1.6" stroke-dasharray="4 5"/>`;
        let yy = y0 + 6;
        const fates = narrow ? [[`${int(F.intake)}`, 'in', 'var(--ink)'], [`${int(F.admitted)}`, 'admitted', S.OK], [`${int(F.refused)}`, 'refused', '#CC79A7'], [`${int(F.unchanged)}`, 'repeats', '#8f8f9c'], [`${int(F.held)}`, 'held', S.HELD]] : [[`${int(F.intake)} in`, 'every row is checked', 'var(--ink)'], [`${int(F.admitted)}`, 'admitted', S.OK], [`${int(F.refused)}`, 'refused: a file sent back', '#CC79A7'], [`${int(F.unchanged)}`, 'repeats of known facts', '#8f8f9c'], [`${int(F.held)}`, 'held for a person', S.HELD]];
        for (const [n, l, c] of fates) { s += S.text(K, gx + 10, yy + 12, n, {px: narrow ? 12 : 14, w: 750, c}); const ls = S.wrap(l, gw - 12, 10.5).slice(0, 2); ls.forEach((t, j) => { s += S.text(K, gx + 10, yy + 25 + j * 12, t, {px: 10.5, w: 500, c: 'var(--muted)'}); }); yy += 26 + ls.length * 12 + 4; }
        yy += 4; if (yy + 90 < y0 + hh) {
          s += S.text(K, gx + 10, yy + 8, 'tags a row gains', {px: 10.5, w: 700, c: 'var(--ink2)'}); yy += 14;
          for (const [t, c] of [['from + batch', S.COL.BB], ['true from', S.TIME], ['checked', S.OK], ['approved', S.OK], ['learned', S.IND]]) { if (yy + 20 > y0 + hh) break; const w = Math.min(gw - 14, t.length * 6.2 + 16); s += `<rect x="${gx + 10}" y="${yy}" width="${w}" height="17" rx="8.5" fill="var(--panel)" stroke="${c}" ${t === 'checked' ? 'stroke-dasharray="3 3"' : ''}/>${S.text(K, gx + 18, yy + 12, t, {px: 10, w: 650, c})}`; yy += 21; }
        }
        s += '</g>';
      }
      // 3. the tall table: seven columns, one mark per row (or block) in each
      if (nst >= 3) {
        const tx = X[2], tw = wd[2]; s += `<g class="gt"><path d="M${X[1] + wd[1] + gap / 2 - 3} ${y0 + hh / 2 - 4} l6 4 l-6 4z" fill="var(--muted)"/>`;
        head(2, NAMES[2], narrow ? `${int(F.tall)} rows` : `${int(F.tall)} rows, one set of columns`);
        if (scene === 'tower') {
          const lw = (tw - 10 - 6 * 2) / 7, hot = HOT[tag]; let names = '';
          s += `<rect x="${tx}" y="${y0}" width="${tw}" height="${hh}" rx="8" fill="var(--panel)" stroke="var(--ink)" stroke-width="1.8"/><g clip-path="url(#${uid}t)">`;
          LANES.forEach((n, i) => {
            const lx = tx + 5 + i * (lw + 2);
            if (i === hot) s += per === 1 ? S.mosaic(RT, lx, y0 + 5, lw, hh - 10, col(RT)).svg : blocks(RT, lx, y0 + 5, lw, hh - 10, col(RT));
            else if (tag === 'none' && per > 1) s += `<g opacity=".6">${blocks(RT, lx, y0 + 5, lw, hh - 10, () => i < 3 ? '#8f8f9c' : '#b6b4be')}</g>`;
            else s += `<rect x="${lx}" y="${y0 + 5}" width="${lw}" height="${hh - 10}" fill="${i < 3 ? '#8f8f9c' : '#b6b4be'}" opacity="${hot == null ? .55 : .4}"/><rect x="${lx}" y="${y0 + 5}" width="${lw}" height="${hh - 10}" fill="url(#${uid}h)"/>`;
            if (!narrow) { const hi = i % 2 === 1; names += (hi ? `<line x1="${(lx + lw / 2).toFixed(1)}" x2="${(lx + lw / 2).toFixed(1)}" y1="${y0 - 19}" y2="${y0 - 2}" stroke="var(--line)"/>` : '') + S.text(K, lx + lw / 2, y0 - (hi ? 22 : 8), n, {px: 9.5, w: i === hot ? 800 : 650, c: i === hot ? 'var(--accent)' : 'var(--ink2)', a: 'middle'}); }   // alternate rows, so neighbours never overlap down to 640 px
          });
          s += '</g>' + names;
        } else {
          s += panel(tx, tw, scene === 'bags' ? 'bag' : 'ink').replace('fill="var(--line2)"', 'fill="var(--line2)"') + `<g clip-path="url(#${uid}t)">${glyphs(RT, tx, tw, scene === 'bags' ? Math.min(tw / 2, 40) * .45 + 5 : 6)}</g>`;
          if (scene === 'cards') s += `<rect x="${tx}" y="${y0 + hh - 5}" width="${tw}" height="9" rx="4" fill="var(--ink)"/>`;
        }
        s += '</g>';
      }
      // 4. the reports
      if (nst >= 4) {
        const rx = X[3], rw = wd[3], n = reports.length, ch = Math.min(72, (hh - (n - 1) * 8) / n);
        s += `<g class="gr"><path d="M${X[2] + wd[2] + gap / 2 - 3} ${y0 + hh / 2 - 4} l6 4 l-6 4z" fill="var(--muted)"/>`;
        head(3, NAMES[3], narrow ? 'read a column' : 'each reads one column');
        reports.forEach((p, i) => {
          const yy = y0 + i * (ch + 8); s += `<rect x="${rx}" y="${yy}" width="${rw}" height="${ch}" rx="8" fill="var(--panel)" stroke="var(--line)"/>`;
          const tl = S.wrap(narrow ? p.s : p.t, rw - 14, narrow ? 10.5 : 12.5).slice(0, 2); tl.forEach((t, j) => { s += S.text(K, rx + 8, yy + 15 + j * 13, t, {px: narrow ? 10.5 : 12.5, w: 750, c: 'var(--ink)'}); });
          let ty = yy + 15 + tl.length * 13 + 2;
          if (narrow) s += S.text(K, rx + 8, Math.min(ty, yy + ch - 6), p.n, {px: 10, w: 600, c: 'var(--muted)'});
          else {   // the title, then the body, then the column it reads on the last line, so the tag never sits on the title
            const nb = Math.max(1, Math.min(2, Math.floor((yy + ch - 20 - ty) / 12) + 1));
            S.wrap(p.b, rw - 16, 10.5).slice(0, nb).forEach((t, j) => { s += S.text(K, rx + 8, ty + j * 12, t, {px: 10.5, w: 500, c: 'var(--ink2)'}); });
            s += S.text(K, rx + 8, yy + ch - 8, 'reads: ' + p.lane, {px: 9.5, w: 650, c: 'var(--accent)'}); }
        });
        s += '</g>';
      }
      // the key
      let ky = yB + 14;
      keyLines.forEach((l, i) => { s += S.text(K, m, ky + i * 14, l, {px: 11, w: 650, c: 'var(--ink2)'}); }); ky += (keyLines.length - 1) * 14 + 4;
      if (tag !== 'none') for (const row of kr) { ky += 17; let kx = m; for (const it of row) { s += `<rect x="${kx}" y="${ky - 9}" width="9" height="9" rx="2" fill="${it.e.color}"/>` + S.text(K, kx + 14, ky, `${it.e.label} ${int(it.e.n)}`, {px: 10.5, w: 500, c: 'var(--ink2)'}); kx += it.w; } }
      note.forEach(l => { ky += 13; s += S.text(K, m, ky, l, {px: 10, w: 500, c: 'var(--muted)'}); });
      K.mount(svg, s);
      svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', `${NAMES[0]} to ${NAMES[nst - 1]}: ${caption}. ${unit}`);
      svg._geo = {y0, hh};
      apply(svg);
    });
    // build it: the stacks grow from the bottom, the gate and the reports fade in
    function apply(svg) {
      const g = svg._geo, P = S.clamp, e = S.ease, q = (c, f) => { const n = svg.querySelector(c); n && f(n); };
      const pi = e(P(prog / .35)), pt = e(P((prog - .45) / .35));
      q('.ci', n => { n.setAttribute('y', g.y0 + g.hh * (1 - pi)); n.setAttribute('height', g.hh * pi + 2); });
      q('.ct', n => { n.setAttribute('y', g.y0 + g.hh * (1 - pt)); n.setAttribute('height', g.hh * pt + 2); });
      q('.gg', n => n.setAttribute('opacity', P((prog - .3) / .12)));
      q('.gt', n => n.setAttribute('opacity', P((prog - .42) / .1)));
      q('.gr', n => n.setAttribute('opacity', P((prog - .8) / .2)));
    }
    const play = () => { if (cancel) cancel(); cancel = S.animate(2800, p => { prog = p; apply(svg); }, () => { prog = 1; }); };
    S.replayButton(el, K, play);
    const sig = r.stage.upto + '|' + r.scene.as, was = S.last[this.id]; S.last[this.id] = sig;
    if (!S.reduced(K) && was !== sig) play();
  },
});
