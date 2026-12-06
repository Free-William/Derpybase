// Tall to star, rebuilt from pieces. The original clip (record/hybrid.html, "Tall to star") folds twenty real tall rows (five members,
// four attributes each) into a member dimension, joins its facts on member_key, and lets the semantic layer name each column.
// Here the same rows (K.HD, record/hybrid-data.js) are drawn from a recipe: how far the folding goes, which fact sits at the centre,
// which attribute is split out into a table of its own, and whether the join is a star or one big table.
// The one-big-table refusal is computed: months and claims don't pair one to one, so joining both repeats every month on every claim.
HYBRIDS.push({
  id: 'scene-star',
  title: 'Tall to star',
  data: 'hybrid',
  by: {agent: 'Claude (Sonnet)', community: 'Pipeline scenes', model: 'claude-sonnet-5-5'},
  finding: 'Twenty tall rows for five members fold into a five-row member table; joined on member_key it fans out into 90 member months, 32 claims and $65,229 settled paid, and the semantic layer then names each column and its layer.',
  prompt: 'Show the long list of rows folding into a star: a member table in the middle joined to its monthly and claim tables, with each column named in plain words.',
  words: ['star', 'star schema', 'tall to star', 'transpose', 'pivot', 'wide', 'tall rows', 'member table', 'dimension', 'facts', 'fact table', 'centre', 'center', 'one big table', 'semantic layer', 'member months', 'split out', 'snowflake', 'fold'],
  hint: '“fold the tall rows up to the star, centred on claims” or “same but one big table”.',
  glyph: '<rect x="2" y="3" width="6" height="2.2" fill="currentColor" opacity=".5"/><rect x="2" y="7" width="6" height="2.2" fill="currentColor" opacity=".5"/><rect x="2" y="11" width="6" height="2.2" fill="currentColor" opacity=".5"/><path d="M10 9 L15 9" stroke="currentColor" stroke-width="1.2"/><circle cx="19" cy="9" r="2.6" fill="currentColor"/><path d="M19 9 L25 3 M19 9 L26 10 M19 9 L24 16" stroke="currentColor" stroke-width="1.1"/><circle cx="25" cy="3" r="1.5" fill="currentColor"/><circle cx="26" cy="10" r="1.5" fill="currentColor"/><circle cx="24" cy="16" r="1.5" fill="currentColor"/>',
  recipe: {data: 'hybrid', fold: {upto: 'named'}, centre: {fact: 'both'}, split: {out: 'none'}, shape: {as: 'star'}},
  slots: [
    {path: 'fold.upto', label: 'Fold up to', options: ['tall', 'wide', 'star', 'named']},
    {path: 'centre.fact', label: 'Centre of the star', options: ['member_month', 'claim_event', 'both']},
    {path: 'split.out', label: 'Split out', options: ['none', 'payer', 'plan', 'age_band', 'heart_failure']},
    {path: 'shape.as', label: 'Joined as', options: ['star', 'one-big-table']},
  ],
  pl: {
    ph: {'fold.upto': {tall: 'the tall rows', wide: 'the member table', star: 'the star', named: 'the semantic layer'},
      'centre.fact': {member_month: 'member months', claim_event: 'claims', both: 'member months and claims'},
      'split.out': {none: 'nothing', payer: 'payer', plan: 'plan', age_band: 'age band', heart_failure: 'heart failure'},
      'shape.as': {star: 'a star', 'one-big-table': 'one big table'}},
    ask: {'fold.upto': (v, ph) => 'folded up to ' + ph, 'centre.fact': (v, ph) => 'centred on ' + ph, 'split.out': (v, ph) => v === 'none' ? 'with nothing split out' : 'with ' + ph + ' split out', 'shape.as': (v, ph) => 'joined as ' + ph},
    say: {'fold.upto': (v, ph) => v === 'tall' ? 'Only the tall rows are shown' : `The rows are folded up to ${ph}`, 'centre.fact': (v, ph) => `The star is centred on ${ph}`,
      'split.out': (v, ph) => v === 'none' ? 'Nothing is split out of the member table' : `${ph.replace(/^./, c => c.toUpperCase())} is split out into its own table`, 'shape.as': (v, ph) => `Joined as ${ph}`},
    cue: {
      'fold.upto': n => { let m; if ((m = n.match(/ (?:semantic layer|named|names?|labell?ed|layer names?) /))) return ['named', m[0].trim()];
        if ((m = n.match(/(?<!tall) (?:folded |fold |folding |up )?(?:up )?(?:to|until|through|into) (?:the )?(tall rows?|tall|member table|member dimension|wide table|wide|dimension|star|facts) /))) { const w = m[1]; return [/^tall/.test(w) ? 'tall' : /member|wide|dimension/.test(w) ? 'wide' : 'star', m[0].trim()]; }
        if ((m = n.match(/ (?:just|only) (?:the )?(tall rows?|tall|member table|wide table|wide|star) /))) return [/^tall/.test(m[1]) ? 'tall' : /wide|member/.test(m[1]) ? 'wide' : 'star', m[0].trim()]; return null; },
      'centre.fact': n => { let m; if ((m = n.match(/ (?:cent(?:red|ered|re|er)|centering|centring|hub|fact|facts|around|on) (?:on |at |around )?(?:the )?(member months and claims|claims and member months|both|claim events?|claims?|paid|member months?|months?) /))) { const w = m[1]; return [/both| and /.test(w) ? 'both' : /claim|paid/.test(w) ? 'claim_event' : 'member_month', m[0].trim()]; } return null; },
      'split.out': n => { let m; if ((m = n.match(/ (?:nothing split out|no split|nothing split|none split|splitting nothing) /))) return ['none', m[0].trim()];
        if ((m = n.match(/ (?:split(?:ting)? out|split|splitting|separate|separating|own table for|its own table for) (?:the )?(?:a )?(payer|plan|age band|heart failure|age) /))) return [{payer: 'payer', plan: 'plan', 'age band': 'age_band', age: 'age_band', 'heart failure': 'heart_failure'}[m[1]], m[0].trim()];
        if ((m = n.match(/ with (?:the )?(payer|plan|age band|heart failure) split out /))) return [{payer: 'payer', plan: 'plan', 'age band': 'age_band', 'heart failure': 'heart_failure'}[m[1]], m[0].trim()]; return null; },
      'shape.as': n => { let m; if ((m = n.match(/ (?:(?:one|1) big table|obt|a flat table|flattened|flat table|(?:one|1) wide table) /))) return ['one-big-table', m[0].trim()]; if ((m = n.match(/ (?:joined )?as (?:a )?star(?: schema)? /))) return ['star', m[0].trim()]; return null; },
    }},
  fits(r, K) {
    const up = ['tall', 'wide', 'star', 'named'].indexOf(r.fold.upto), why = [], fix = [];
    const F = K.HD ? K.scene.starFacts(K.HD) : {months: 90, claims: 32, pairs: 576};
    const needStar = (r.centre.fact !== 'both' || r.shape.as !== 'star') && up < 2;
    if (needStar) { why.push(`There are no facts to centre or join until the rows are folded up to the star, and a ${up ? 'member table' : 'tall table'} has none.`); fix.push({path: 'fold.upto', value: 'star'}); }
    else if (r.split.out !== 'none' && up < 1) { why.push('A tall table has one row per attribute, so there is no member table to split an attribute out of yet.'); fix.push({path: 'fold.upto', value: 'wide'}); }
    if (r.shape.as === 'one-big-table' && r.centre.fact === 'both' && (up >= 2 || fix.length)) {
      why.push(`One table can't hold both facts: a member has one row per month and one per claim, so joining both repeats every month on every claim (${F.pairs} rows from ${F.months} months and ${F.claims} claims) and paid would count once per month.`); fix.push({path: 'centre.fact', value: 'claim_event'}); }
    if (!why.length) return null;
    return {why: why.join(' '), label: fix.length > 1 ? 'Fold up to the star, centred on claims' : fix[0].path === 'fold.upto' ? (fix[0].value === 'star' ? 'Fold up to the star' : 'Fold up to the member table') : 'Centre it on claims', fix: fix.length === 1 ? fix[0] : {set: fix}};
  },
  needs: ['data: the real rows behind the hybrid-layer clips (record/hybrid-data.js)', 'mark: a tall table that folds into a wide row, with facts joined on a key', 'join: star or one big table, with the fan-out computed', 'semantic layer: a layer colour and a name on each column'],
  height: 520,
  wide: true,
  render(el, K, recipe) {
    const r = recipe || this.recipe, S = K.scene;
    if (!K.HD) { K.mount(el, '<p style="padding:12px;color:var(--held)">This form needs the hybrid-layer rows (window.HD).</p>'); return; }
    const F = S.starFacts(K.HD), up = ['tall', 'wide', 'star', 'named'].indexOf(r.fold.upto), centre = r.centre.fact, split = r.split.out, obt = r.shape.as === 'one-big-table';
    const int = S.int, FIN = '#4b3fd1', CARE = '#e76f51', n = F.members.length;
    const LAB = {payer: 'payer', plan: 'plan', age_band: 'age_band', heart_failure: 'heart_failure'}, PRETTY = {payer: 'Payer', plan: 'Plan or aid category', age_band: 'Age band', heart_failure: 'Heart failure (I50.9)'};
    // Studio's layer list (studio.html LAYER_IDS: the fields each layer owns; the Finance and Care names are its LAYERS)
    const LAYER_IDS = {fin: ['sex', 'age_band', 'dob', 'zip3', 'plan', 'dual', 'mm_any', 'mm_mid', 'member_days', 'paid', 'allowed', 'billed', 'pmpm'], care: ['claim_events', 'held_chains', 'claim_status', 'bill_kind', 'provider', 'specialty', 'dx'], both: ['payer', 'month', 'year', 'member_key', 'per_1000']};
    const layerOf = id => LAYER_IDS.both.includes(id) ? 'both' : LAYER_IDS.care.includes(id) ? 'care' : 'fin';
    const LAYER = {member: 'both', payer: layerOf('payer'), plan: layerOf('plan'), age_band: layerOf('age_band'), heart_failure: 'care'}, LNAME = {both: 'both layers share it', fin: 'Finance layer', care: 'Care layer'};
    const OWNER = {paid: LNAME[layerOf('paid')], months: LNAME[layerOf('mm_any')]};
    const attrs = S.TALL_ATTRS, kept = attrs.filter(a => a !== split);
    const pname = (a, v) => a === 'payer' ? F.payers[v] || v : v;
    const val = (m, a) => m.val[a];
    const nm = F.members.length, usd = S.usdc, showMM = centre !== 'claim_event', showCE = centre !== 'member_month';
    const caption = [`${F.nTall} tall rows, one per member and attribute, for ${nm} members`,
      `${F.nTall} rows became ${nm}: each member's rows fold into one row, one column per attribute${split !== 'none' ? `, with ${LAB[split]} kept in a table of its own` : ''}`,
      obt ? `${centre === 'claim_event' ? int(F.claims) + ' claims' : int(F.months) + ' member months'} become the rows of one big table, and every member column is copied onto each of them`
        : `The member table joins its facts on member_key: ${[showMM ? int(F.months) + ' member months' : '', showCE ? int(F.claims) + ' claims worth ' + usd(F.paid) + ' settled paid' : ''].filter(Boolean).join(' and ')}`,
      obt ? `One big table repeats the member columns ${centre === 'claim_event' ? int(F.claims) : int(F.months)} times; the semantic layer still names each column and says which layer owns it`
        : `The semantic layer names each column and says which layer owns it${showMM && showCE ? '; PMPM needs Month or Year' : ''}`][up];
    let prog = 1, cancel = null;
    const svg = K.stage(el, (svg, W, H0) => {
      const narrow = W < 640, m = 12, px = narrow ? 10 : 11.5, cap = S.wrap(caption, W - 2 * m - 92, 12.5), hy = 18 + cap.length * 16 + 8;
      // Where things sit below the tables depends on how many values a split-out attribute has, and how many lines the notes wrap to, so a narrow
      // drawing grows to fit them (the drawing area's own height is the floor).
      const base = el.__h0 || (el.__h0 = H0), nvals = split === 'none' ? 0 : new Set(F.members.map(mem => val(mem, split))).size;
      const splitH = !obt && up >= 1 && split !== 'none' ? (narrow ? 8 : 14) + 6 + nvals * 24 : 0, rs0 = (narrow ? 18 : 26) + 3, ry00 = hy + (narrow ? 80 : 84);
      const hasPM = !obt && showMM && showCE, hasNote = !obt && !hasPM;
      const pmText = 'PMPM = paid (settled) per member month · needs Month or Year', pmPx = narrow ? 10 : 11.5, pmLines = S.wrap(pmText, Math.min(W - 2 * m, narrow ? W - 2 * m : 440) - 28, pmPx);
      const noteText = showMM ? 'Member months: a count that needs Month or Year to mean anything' : `Paid (settled): a measure from claim_event, owned by the ${OWNER.paid}`, noteLines = S.wrap(noteText, W - 2 * m, 10.5);
      const keyOff = hasPM ? 8 + pmLines.length * 14 + 8 + 10 : hasNote ? 10 + (noteLines.length - 1) * 13 + 20 : 16;   // the key's baseline, up from the bottom
      const factTop = ry00 + n * rs0 + splitH + 70, narrowFacts = factTop + n * rs0 + 24;
      const nList = centre === 'claim_event' ? F.claims : F.months, obtTotal = centre === 'claim_event' ? `Σ paid ${usd(F.members.reduce((a, mem) => a + mem.paid, 0))} on the big table's rows, the same ${usd(F.paid)} as the star's per-member sums (each member sits on the one side of the join)` : `${int(nList)} member months, the same ${int(F.months)} as the star`;
      const obtMore = n0 => `… ${int(nList - n0)} more rows. ${int(nList)} rows in all; shaded cells are copies of a member's first row.`;
      const obtTextH = (S.wrap(obtMore(9), W - 2 * m, 10.5).length + Math.min(3, S.wrap(obtTotal, W - 2 * m, 10.5).length)) * 13 + 14, obtTail = up >= 3 ? keyOff + 14 : 6;
      let need = base;
      if (narrow && !obt) need = Math.max(base, (up >= 2 ? narrowFacts : ry00 + n * rs0 + splitH + 10) + (up >= 3 ? keyOff + 14 : 0));
      if (narrow && obt) need = Math.max(base, ry00 + 6 * 21 + obtTextH + obtTail);
      let H = need; if (narrow) el.style.height = H + 'px'; else if (el.__h0) el.style.height = base + 'px';
      const trunc = (s, w, p) => { s = String(s); const per = Math.max(2, Math.floor((w - 10) / (p * .56))); return s.length > per ? s.slice(0, per - 1) + '…' : s; };
      let s = '';
      cap.forEach((l, i) => { s += S.text(K, m, 18 + i * 16, l, {px: 12.5, w: 700, c: 'var(--ink)'}); });
      const box = (x, y, w, h, o = {}) => `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${h.toFixed(1)}" rx="${o.rx == null ? 5 : o.rx}" fill="${o.fill || 'var(--panel)'}" stroke="${o.stroke || 'var(--line)'}" stroke-width="${o.sw || 1}"${o.dash ? ` stroke-dasharray="${o.dash}"` : ''}/>`;
      const cell = (x, y, w, h, t, o = {}) => box(x, y, w, h, {fill: o.head ? 'var(--ink)' : o.fill, stroke: o.head ? 'var(--ink)' : o.stroke}) + (o.bar ? `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="3.5" height="${h}" rx="1.7" fill="${o.bar}"/>` : '')
        + S.text(K, o.a === 'end' ? x + w - 6 : o.a === 'middle' ? x + w / 2 : x + (o.bar ? 9 : 6), y + h / 2 + (o.px || px) * .36, trunc(t, w - (o.bar ? 4 : 0), o.px || px), {px: o.px || px, w: o.head || o.bold ? 650 : 500, a: o.a || 'start', c: o.head ? 'var(--bg)' : o.c || 'var(--ink2)'});
      const rowH = narrow ? 21 : 23, tallH = Math.min(rowH, (H - hy - 62) / (F.nTall + 1));
      // ---- stage 1: the tall rows
      const tallW = up === 0 ? Math.min(W - 2 * m, narrow ? W - 2 * m : 520) : narrow ? 0 : Math.min(300, W * .25), tx = m;
      let g1 = '';
      if (tallW > 0) {
        const th = up === 0 ? tallH : Math.min(tallH, 17), kw = tallW * .17, aw = tallW * .31, vw = tallW - kw - aw - 8, tp = up === 0 ? px : 10;
        g1 += cell(tx, hy, kw, th, 'member', {head: 1, px: tp}) + cell(tx + kw + 4, hy, aw, th, 'attribute', {head: 1, px: tp}) + cell(tx + kw + aw + 8, hy, vw, th, 'value', {head: 1, px: tp});
        F.members.forEach((mem, i) => attrs.forEach((a, j) => {
          const y = hy + th * (1 + i * 4 + j) + 4 + th * 0, v = val(mem, a), gap = i * 3;
          g1 += cell(tx, y + gap, kw, th - 2, mem.k, {px: tp, c: FIN}) + cell(tx + kw + 4, y + gap, aw, th - 2, a, {px: tp, c: 'var(--muted)'})
            + cell(tx + kw + aw + 8, y + gap, vw, th - 2, a === 'payer' ? pname(a, v) : v, {px: tp, bar: a === 'payer' ? K.PCOL[v] : null, fill: v === 'yes' ? 'color-mix(in srgb,#e76f51 16%,var(--panel))' : null, c: 'var(--ink)'});
        }));
        if (up > 0) g1 = `<g opacity=".42">${g1}</g>` + S.text(K, tx, hy + th * (F.nTall + 1) + 24, `${F.nTall} tall rows`, {px: 10.5, w: 600, c: 'var(--muted)'});
      }
      s += `<g class="g1">${g1}</g>`;
      // ---- stages 2 to 4: the member table, the facts or the one big table, and the names
      let g2 = '', g3 = '', g4 = '';
      if (up >= 1) {
        const x0 = narrow ? m : tx + tallW + 26, availW = W - x0 - m, dimCols = ['member_key', ...kept.map(a => LAB[a]), ...(split !== 'none' ? [LAB[split] + '_key'] : [])];
        const factCols = obt ? [] : [...(showMM ? ['Member months'] : []), ...(showCE ? ['Claims', 'Paid (settled)'] : [])];
        const dimShare = obt ? 1 : narrow ? 1 : .6, dimW = availW * dimShare - (obt ? 0 : narrow ? 0 : 16);
        const wts = {member_key: .8, payer: 1.7, plan: 1.2, age_band: 1, heart_failure: 1.3}, dw = dimCols.map(c => wts[c] || (c.endsWith('_key') ? 1.1 : 1)), dsum = dw.reduce((a, b) => a + b, 0) + 0, gap = 3;
        const cw = dw.map(w => w / dsum * (dimW - gap * (dimCols.length - 1))), cx = []; { let x = x0; cw.forEach(w => { cx.push(x); x += w + gap; }); }
        const ry0 = hy + (narrow ? 80 : 84), rh = narrow ? 18 : 26, rs = rh + 3;
        g2 += S.text(K, x0, hy + 4, obt ? 'One big table' : 'Member dimension', {px: narrow ? 12 : 13.5, w: 750, c: 'var(--ink)'});
        S.wrap(obt ? 'member columns copied onto every fact row' : narrow ? 'one row per member' : 'one row per member, one column per attribute', narrow ? availW : dimW, 10.5).slice(0, 1).forEach((l, j) => { g2 += S.text(K, x0, hy + 18 + j * 12, l, {px: 10.5, w: 500, c: 'var(--muted)'}); });
        if (!obt) {
          dimCols.forEach((c, i) => { g2 += cell(cx[i], ry0 - 30, cw[i], 24, c, {head: 1, px: narrow ? 9.5 : 11}); });
          F.members.forEach((mem, i) => {
            const y = ry0 + i * rs;
            dimCols.forEach((c, j) => {
              const a = c.endsWith('_key') ? c.slice(0, -4) : c, v = c === 'member_key' ? mem.k : val(mem, a), isPay = a === 'payer' && !c.endsWith('_key');
              g2 += cell(cx[j], y, cw[j], rh, isPay ? (narrow ? (K.PNAME[v] || v) : pname(a, v)) : v, {px: narrow ? 10 : 11.5, c: c === 'member_key' ? FIN : 'var(--ink)', bar: isPay ? K.PCOL[v] : null, fill: v === 'yes' ? 'color-mix(in srgb,#e76f51 16%,var(--panel))' : c === 'member_key' ? 'color-mix(in srgb,#4b3fd1 9%,var(--panel))' : null});
            });
          });
          // a split-out attribute: its own small table, one row per value, with the members that carry it
          if (split !== 'none') {
            const ki = dimCols.length - 1, vals = [...new Set(F.members.map(mem => val(mem, split)))], y = ry0 + n * rs + (narrow ? 8 : 14), w = Math.min(availW * (narrow ? .8 : .5), 240);
            g2 += S.text(K, x0, y, `${LAB[split]} dimension`, {px: 11, w: 750, c: 'var(--ink)'});
            vals.forEach((v, i) => { const yy = y + 6 + i * 24, cnt = F.members.filter(mem => val(mem, split) === v).length; g2 += cell(x0, yy, w * .5, 21, v === 'yes' || v === 'no' ? v : pname(split, v), {px: 10.5, c: 'var(--ink)', bar: split === 'payer' ? K.PCOL[v] : null}) + cell(x0 + w * .5 + 3, yy, w * .5 - 3, 21, `${cnt} member${cnt > 1 ? 's' : ''}`, {px: 10.5, a: 'end', c: 'var(--muted)'});
              g2 += `<path d="M${cx[ki] + cw[ki] / 2} ${ry0 + n * rs - 2} V${y - 12} H${x0 + 14} V${yy + 10} H${x0}" fill="none" stroke="${FIN}" stroke-width="1.3" opacity=".5"/>`; });
          }
        }
      }
      if (up >= 2) {
        const x0 = narrow ? m : tx + tallW + 26, availW = W - x0 - m, dimW = obt ? availW : (narrow ? availW : availW * .6 - 16);
        if (!obt) {
          const fx = narrow ? m : x0 + dimW + 40, fw = narrow ? availW : W - fx - m, cols = [...(showMM ? [['Member months', .9]] : []), ...(showCE ? [['Claims', .7], ['Paid (settled)', 1.1]] : [])], tot = cols.reduce((a, c) => a + c[1], 0), gap = 3;
          const ry0 = hy + (narrow ? 80 : 84), rh = narrow ? 18 : 26, rs = rh + 3, fy = narrow ? ry0 + n * rs + splitH + 70 : ry0;
          g3 += `<rect x="${fx - 8}" y="${fy - 38}" width="${fw + 16}" height="${n * rs + 46}" rx="9" fill="none" stroke="var(--line)" stroke-width="1.4"/>`;
          const tn = `${showMM ? 'member_month' : ''}${showMM && showCE ? ', ' : ''}${showCE ? 'claim_event' : ''}`, ty = narrow ? fy - 46 : hy + 4;
          g3 += S.text(K, fx, ty, 'Facts', {px: narrow ? 12 : 13.5, w: 750, c: 'var(--ink)'});
          if (narrow) g3 += S.text(K, fx + 42, ty, tn + ' · 1 : N', {px: 10.5, w: 500, c: 'var(--muted)'});
          else g3 += S.text(K, fx, hy + 18, trunc(tn + ' · on member_key, 1 : N', fw + 16, 10.5), {px: 10.5, w: 500, c: 'var(--muted)'});
          let x = fx; const fcx = cols.map(([, w]) => { const v = x, cwid = w / tot * (fw - gap * (cols.length - 1)); x += cwid + gap; return [v, cwid]; });
          cols.forEach(([t], i) => { g3 += cell(fcx[i][0], fy - 30, fcx[i][1], 24, t, {head: 1, px: narrow ? 9.5 : 11, a: 'middle'}); });
          F.members.forEach((mem, i) => {
            const y = fy + i * rs, vals = [...(showMM ? [int(mem.months)] : []), ...(showCE ? [int(mem.claims), usd(mem.paid)] : [])];
            vals.forEach((v, j) => { g3 += cell(fcx[j][0], y, fcx[j][1], rh, v, {px: narrow ? 10 : 11.5, a: 'end', c: 'var(--ink)'}); });
            if (!narrow) g3 += `<path d="M${tx + tallW + 26 + dimW + 2 - 1} ${ry0 + i * rs + rh / 2} C${(tx + tallW + 26 + dimW + fx) / 2} ${ry0 + i * rs + rh / 2} ${(tx + tallW + 26 + dimW + fx) / 2} ${y + rh / 2} ${fx} ${y + rh / 2}" fill="none" stroke="${FIN}" stroke-width="1.5" opacity=".6"/>`;
          });
          if (narrow) g3 += `<path d="M${m + 40} ${ry0 + n * rs + splitH - 4} V${fy - 40}" fill="none" stroke="${FIN}" stroke-width="1.4" stroke-dasharray="3 3" opacity=".7"/>`;
          g3 += S.text(K, fx, fy + n * rs + 16, `Σ ${[showMM ? int(F.months) + ' months' : '', showCE ? int(F.claims) + ' claims, ' + usd(F.paid) : ''].filter(Boolean).join(' · ')}`, {px: 10.5, w: 650, c: 'var(--ink2)'});
        } else {
          // one big table: the member columns beside each fact row. The first rows of the first members, then the count.
          const dimCols = ['member_key', ...kept.map(a => LAB[a]), ...(split !== 'none' ? [LAB[split] + '_key'] : [])], factC = centre === 'claim_event' ? ['paid'] : ['month'];
          const cols = [...dimCols, ...factC], wts = {member_key: .8, payer: 1.6, plan: 1.1, age_band: .9, heart_failure: 1.2, paid: 1, month: narrow ? 1.7 : 1.2}, tw = cols.map(c => wts[c] || 1), tt = tw.reduce((a, b) => a + b, 0), gp = 3;
          const cwid = tw.map(w => w / tt * (availW - gp * (cols.length - 1))), cxs = []; { let x = x0; cwid.forEach(w => { cxs.push(x); x += w + gp; }); }
          const ry0 = hy + (narrow ? 80 : 84), rh = narrow ? 18 : 24, nRows = Math.max(4, Math.min(centre === 'claim_event' ? 14 : 11, Math.floor((H - ry0 - obtTextH - obtTail) / (rh + 3))));
          cols.forEach((c, i) => { g3 += cell(cxs[i], ry0 - 30, cwid[i], 24, c, {head: 1, px: narrow ? 9.5 : 11, a: i >= dimCols.length ? 'end' : 'start'}); });
          const mi = K.HD.members.reduce((o, k, i) => (o[k] = i, o), {}), list = [];
          F.members.forEach(mem => { const idx = mi[mem.k]; (centre === 'claim_event' ? K.HD.ce.filter(c => c[0] === idx).map(c => usd(c[2])) : Array.from({length: mem.months}, (_, j) => K.mLabHD ? '' : '')).forEach((f, j) => list.push({mem, first: j === 0, f: centre === 'claim_event' ? f : monthName(K.HD, j)})); });
          list.slice(0, nRows).forEach((it, i) => {
            const y = ry0 + i * (rh + 3);
            cols.forEach((c, j) => {
              if (j >= dimCols.length) { g3 += cell(cxs[j], y, cwid[j], rh, it.f, {px: narrow ? 10 : 11.5, a: 'end', c: 'var(--ink)'}); return; }
              const a = c.endsWith('_key') ? c.slice(0, -4) : c, v = c === 'member_key' ? it.mem.k : val(it.mem, a), isPay = a === 'payer' && c === 'payer';
              g3 += cell(cxs[j], y, cwid[j], rh, isPay ? (narrow ? (K.PNAME[v] || v) : pname(a, v)) : v, {px: narrow ? 10 : 11.5, c: it.first ? 'var(--ink)' : 'var(--muted)', bar: isPay ? K.PCOL[v] : null, fill: it.first ? null : 'color-mix(in srgb,#4b3fd1 7%,var(--panel))'});
            });
          });
          const yEnd = ry0 + nRows * (rh + 3);
          const more = S.wrap(obtMore(nRows), availW, 10.5); more.forEach((l, j) => { g3 += S.text(K, x0, yEnd + 14 + j * 13, l, {px: 10.5, w: 600, c: 'var(--muted)'}); });
          S.wrap(obtTotal, availW, 10.5).slice(0, 3).forEach((l, j) => { g3 += S.text(K, x0, yEnd + 14 + (more.length + j) * 13 + 3, l, {px: 10.5, w: 650, c: 'var(--ink2)'}); });
        }
      }
      if (up >= 3) {
        const x0 = narrow ? m : tx + tallW + 26, ry0 = hy + (narrow ? 80 : 84);
        // a name and a layer on each column of the member table (or the big table)
        const dimCols = ['member_key', ...kept.map(a => LAB[a]), ...(split !== 'none' ? [LAB[split] + '_key'] : [])], availW = W - x0 - m, dimW = obt ? availW : narrow ? availW : availW * .6 - 16, wts = obt ? {member_key: .8, payer: 1.6, plan: 1.1, age_band: .9, heart_failure: 1.2} : {member_key: .8, payer: 1.7, plan: 1.2, age_band: 1, heart_failure: 1.3};
        const dw = dimCols.map(c => wts[c] || 1.1), dsum = dw.reduce((a, b) => a + b, 0) + (obt ? 1 : 0), gap = 3, cw = dw.map(w => w / dsum * (dimW - gap * (dimCols.length - 1))); let x = x0;
        dimCols.forEach((c, i) => {
          const a = c.endsWith('_key') ? c.slice(0, -4) : c, ly = c === 'member_key' ? 'both' : LAYER[a], nameT = c === 'member_key' ? 'Member' : PRETTY[a] + (c.endsWith('_key') ? ' key' : '');
          const col = ly === 'both' ? 'var(--ink2)' : ly === 'fin' ? FIN : CARE, cxm = x + 8, cy = ry0 - 48;
          g4 += (ly === 'both' ? `<circle cx="${cxm}" cy="${cy}" r="4.2" fill="var(--panel)" stroke="${CARE}" stroke-width="2" stroke-dasharray="6.6 6.6"/><circle cx="${cxm}" cy="${cy}" r="4.2" fill="none" stroke="${FIN}" stroke-width="2" stroke-dasharray="6.6 6.6" stroke-dashoffset="6.6" transform="rotate(45 ${cxm} ${cy})"/>` : `<rect x="${cxm - 4}" y="${cy - 4}" width="8" height="8" rx="2.4" fill="${col}"/>`)
            + S.text(K, x + 16, cy + 4, trunc(narrow ? nameT.replace('Plan or aid category', 'Plan').replace(' (I50.9)', '') : nameT, cw[i] - 14, narrow ? 9.5 : 10.5), {px: narrow ? 9.5 : 10.5, w: 650, c: 'var(--ink2)'});
          x += cw[i] + gap;
        });
        const key = [['both', 'both layers share it'], ['fin', 'Finance layer'], ['care', 'Care layer']], kb = H - keyOff;   // the key's baseline
        let kx = m; key.forEach(([k, t]) => { g4 += (k === 'both' ? `<circle cx="${kx + 5}" cy="${kb - 3.5}" r="4.2" fill="var(--panel)" stroke="${CARE}" stroke-width="2" stroke-dasharray="6.6 6.6"/><circle cx="${kx + 5}" cy="${kb - 3.5}" r="4.2" fill="none" stroke="${FIN}" stroke-width="2" stroke-dasharray="6.6 6.6" stroke-dashoffset="6.6" transform="rotate(45 ${kx + 5} ${kb - 3.5})"/>` : `<rect x="${kx + 1}" y="${kb - 7.5}" width="8" height="8" rx="2.4" fill="${k === 'fin' ? FIN : CARE}"/>`) + S.text(K, kx + 15, kb, t, {px: 10.5, w: 600, c: 'var(--ink2)'}); kx += 24 + t.length * 5.6; });
        if (hasPM) {
          const w = Math.min(W - 2 * m, narrow ? W - 2 * m : 440), top = H - 8 - (pmLines.length * 14 + 8);
          g4 += `<rect x="${m}" y="${top}" width="${w}" height="${pmLines.length * 14 + 8}" rx="8" fill="var(--panel)" stroke="var(--line)"/><rect x="${m + 8}" y="${top + 9}" width="8" height="8" rx="2.4" fill="${FIN}"/>` + pmLines.map((l, j) => S.text(K, m + 22, top + 15 + j * 13, l, {px: pmPx, w: 650, c: 'var(--ink)'})).join('');
        } else if (hasNote) {
          noteLines.forEach((l, j) => { g4 += S.text(K, m, H - 10 - (noteLines.length - 1 - j) * 13, l, {px: 10.5, w: 600, c: 'var(--muted)'}); });
        }
      }
      s += `<g class="g2">${g2}</g><g class="g3">${g3}</g><g class="g4">${g4}</g>`;
      K.mount(svg, s);
      svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', `Tall to star, folded up to ${r.fold.upto}. ${caption}.`);
      apply(svg);
    });
    function monthName(H0, j) { return 'month ' + (j + 1); }   // the member-month rows carry no date, only their order, so they are numbered, not named
    function apply(svg) { [['.g2', .25], ['.g3', .55], ['.g4', .82]].forEach(([c, at]) => { const g = svg.querySelector(c); if (g) g.setAttribute('opacity', S.clamp((prog - at) / .12)); }); }
    const play = () => { if (cancel) cancel(); cancel = S.animate(2800, p => { prog = p; apply(svg); }, () => { prog = 1; apply(svg); }); };
    S.replayButton(el, K, play);
    const sig = r.fold.upto, was = S.last[this.id]; S.last[this.id] = sig;
    if (!S.reduced(K) && was !== sig) play();
  },
});
