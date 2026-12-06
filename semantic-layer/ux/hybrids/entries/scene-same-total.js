// "Same total, different people" (the README's try-it-in-a-minute figure), rebuilt from pieces. The original (docs/images/same-total.svg,
// drawn by docs/images/src/make_front_figures.py) shows two tiles that both say 3, a crosstab of five customers by two definitions, a tooltip
// that drills into the rows behind one cell (R8, R9 and the rule R2) and a decision card. Here the five rows and the store rows R1 to R14
// come from starters/two-meanings.md (K.TWO), the two definitions run as code from R1 and R2, and the crosstab is drawn the way Studio's
// crosstab drills: pick the measures, which way the table runs, and which cell to open.
const SAME_CELLS = ['none'].concat(['aster', 'birch', 'cobalt', 'dune', 'elm'].flatMap(c => ['sales', 'support'].map(m => c + ':' + m)));
// One refusal at a time; `fits` below follows the fixes until the recipe fits, and offers them together as a `set` when one is not enough.
const sameCheck = r => {
  const up = ['tiles', 'crosstab', 'drill', 'decision'].indexOf(r.figure.upto), cell = r.drill.cell, def = 'cobalt:support';
  if (cell !== 'none' && cell !== def && up < 2) return {why: `A drill opens from a crosstab cell, and the figure stops at ${up ? 'the crosstab' : 'the tiles'}, before the drill.`, label: 'Show up to the drill', fix: {path: 'figure.upto', value: 'drill'}};
  if (up === 0 && (r.layout.is !== 'down')) return {why: 'The tiles have no table to turn sideways; the crosstab comes next.', label: 'Show up to the crosstab', fix: {path: 'figure.upto', value: 'crosstab'}};
  // a drilled cell only matters from the drill stage on; before it the cell is not drawn
  if (up >= 2 && cell !== 'none' && r.measures.show !== 'both' && cell.split(':')[1] !== r.measures.show) return {why: `That cell sits under ${cell.split(':')[1] === 'sales' ? 'Sales' : 'Support'}, which isn’t one of the measures shown.`, label: 'Show both measures', fix: {path: 'measures.show', value: 'both'}};
  if (up === 3 && r.measures.show !== 'both') return {why: 'The decision is between the two definitions, so it needs both measures on the board.', label: 'Show both measures', fix: {path: 'measures.show', value: 'both'}};
  return null;
};
HYBRIDS.push({
  id: 'scene-same-total',
  title: 'Same total, different people',
  data: 'two-meanings',
  by: {agent: 'Claude (Sonnet)', community: 'Pipeline scenes', model: 'claude-sonnet-5-5'},
  finding: 'Sales and Support both count 3 active customers, but Birch counts only for Support and Cobalt only for Sales; Cobalt’s blank contract_end is read through rule R2 (rows R8, R9 and R2), and without R2 Support would say 4.',
  prompt: 'Show the two different counts of active customers as a table of the five customers, drill into Cobalt under Support to its rows R9 and R2, and finish with the decision card.',
  words: ['same total', 'active customers', 'two meanings', 'sales', 'support', 'crosstab', 'drill', 'cobalt', 'birch', 'definition', 'definitions', 'tiles', 'decision card', 'rows behind', 'five customers', 'blank'],
  hint: '“crosstab of the five customers, drill into Birch under Sales” or “same but customers across”.',
  glyph: '<rect x="2" y="3" width="10" height="6" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.2"/><rect x="14" y="3" width="10" height="6" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.2"/><text x="7" y="8" font-size="5.5" text-anchor="middle" fill="currentColor" stroke="none">3</text><text x="19" y="8" font-size="5.5" text-anchor="middle" fill="currentColor" stroke="none">3</text><path d="M3 12 H25 M3 16 H25 M12 12 V18" stroke="currentColor" stroke-width="1" opacity=".6"/>',
  recipe: {data: 'two-meanings', figure: {upto: 'decision'}, measures: {show: 'both'}, layout: {is: 'down'}, drill: {cell: 'cobalt:support'}},
  slots: [
    {path: 'figure.upto', label: 'Show up to', options: ['tiles', 'crosstab', 'drill', 'decision']},
    {path: 'measures.show', label: 'Measures', options: ['both', 'sales', 'support']},
    {path: 'layout.is', label: 'Customers', options: ['down', 'across']},
    {path: 'drill.cell', label: 'Drill into', options: SAME_CELLS},
  ],
  pl: {
    ph: {'figure.upto': {tiles: 'the tiles', crosstab: 'the crosstab', drill: 'the drill', decision: 'the decision card'},
      'measures.show': {both: 'Sales and Support', sales: 'Sales only', support: 'Support only'}, 'layout.is': {down: 'down the rows', across: 'across the columns'},
      'drill.cell': Object.fromEntries(SAME_CELLS.map(c => [c, c === 'none' ? 'no cell' : c.split(':').map((x, i) => i ? ' under ' + x.replace(/^./, y => y.toUpperCase()) : x.replace(/^./, y => y.toUpperCase())).join('')]))},
    ask: {'figure.upto': (v, ph) => 'shown up to ' + ph, 'measures.show': (v, ph) => v === 'both' ? 'with Sales and Support' : v === 'sales' ? 'with Sales only' : 'with Support only', 'layout.is': v => v === 'down' ? 'with customers down the rows' : 'with customers across the columns', 'drill.cell': (v, ph) => v === 'none' ? 'with no cell drilled' : 'drill into ' + ph},
    say: {'figure.upto': (v, ph) => `The figure goes up to ${ph}`, 'measures.show': (v, ph) => `The measures shown are ${ph}`, 'layout.is': v => `Customers run ${v === 'down' ? 'down the rows' : 'across the columns'}`, 'drill.cell': (v, ph) => v === 'none' ? 'No cell is drilled into' : `The drill opens ${ph}`},
    cue: {
      'figure.upto': n => { let m; if ((m = n.match(/ (?:up )?(?:to|until|through|as far as) (?:the )?(tiles?|crosstab|cross tab|drill|drill down|rows behind|decision card|decision) /))) { const w = m[1]; return [/tile/.test(w) ? 'tiles' : /cross/.test(w) ? 'crosstab' : /drill|rows/.test(w) ? 'drill' : 'decision', m[0].trim()]; }
        if ((m = n.match(/ (?:just|only) (?:the )?(tiles?|crosstab|cross tab) /))) return [/tile/.test(m[1]) ? 'tiles' : 'crosstab', m[0].trim()]; return null; },
      'measures.show': n => { let m; if ((m = n.match(/ (?:with )?(sales|support) only /))) return [m[1], m[0].trim()]; if ((m = n.match(/ (?:with )?(?:sales and support|both measures|both definitions|both) /))) return ['both', m[0].trim()]; return null; },
      'layout.is': n => { let m; if ((m = n.match(/ customers (?:across|as columns|in columns|across the columns) | (?:turned |turn it )?sideways | customers across /))) return ['across', m[0].trim()]; if ((m = n.match(/ customers (?:down|as rows|in rows|down the rows) /))) return ['down', m[0].trim()]; return null; },
      'drill.cell': n => { let m; if ((m = n.match(/ (?:no cell drilled|no drill|nothing drilled|with no cell drilled|without a drill) /))) return ['none', m[0].trim()];
        if ((m = n.match(/ (?:drill(?:ing)?(?: down)?(?: into| on| to)?|open|into|rows behind) (?:the )?(aster|birch|cobalt|dune|elm)(?: studio| bakery| and co| outfitters| street florist)?(?: (?:under|for|in|by|on) (?:the )?(sales|support))? /))) return [m[1] + ':' + (m[2] || 'support'), m[0].trim()]; return null; },
    }},
  fits(r, K) {
    const first = sameCheck(r); if (!first) return null;
    const set = [first.fix], why = [first.why], labels = [first.label]; let cur = K.set(r, first.fix.path, first.fix.value);
    for (let i = 0; i < 4; i++) { const f = sameCheck(cur); if (!f) break; set.push(f.fix); why.push(f.why); labels.push(f.label); cur = K.set(cur, f.fix.path, f.fix.value); }
    return set.length === 1 ? first : {why: why.join(' '), label: labels.join(' and ').replace(/ and Show/g, ' and show'), fix: {set}};
  },
  needs: ['data: the five-row sample and its store rows R1 to R14 (starters/two-meanings.md)', 'measure: a definition read from a rule row and run over the customers', 'crosstab: customers by measures, turnable, with a cell that drills to the rows behind it', 'card: the decision row D-1 with its options'],
  height: 700,
  wide: true,
  render(el, K, recipe) {
    const r = recipe || this.recipe, S = K.scene;
    if (!K.TWO) { K.mount(el, '<p style="padding:12px;color:var(--held)">This form needs the five-row sample (window.TWO).</p>'); return; }
    const F = S.twoFacts(K.TWO), up = ['tiles', 'crosstab', 'drill', 'decision'].indexOf(r.figure.upto), both = r.measures.show === 'both', ms = both ? ['sales', 'support'] : [r.measures.show], across = r.layout.is === 'across', cell = r.drill.cell;
    const BLUE = '#1f6fb2', GREEN = '#0f9f6e', INDIGO = '#4f46e5', AMBER = '#c98a06', RED = '#c2412d';
    const COL = {sales: BLUE, support: GREEN}, NAME = {sales: 'Sales', support: 'Support'}, RULE = {sales: F.sales, support: F.support};
    const tint = (c, p) => `color-mix(in srgb,${c} ${p}%,var(--panel))`;
    const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], dm = d => `${+d.slice(8, 10)} ${MON[+d.slice(5, 7) - 1]}`, mo = d => MON[+d.slice(5, 7) - 1];
    const longDate = d => `${+d.slice(8, 10)} ${['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;
    const active = (c, m) => c[m], names = m => F.customers.filter(c => c[m]).map(c => c.short);
    const reason = (c, m) => m === 'sales' ? (c.sales ? 'ordered ' + dm(c.last_order) : 'last order ' + dm(c.last_order)) : c.blank ? 'blank = none (R2)' : c.support ? 'runs to ' + mo(c.contract_end) : 'ended ' + dm(c.contract_end);
    const differs = c => c.sales !== c.support, custRows = F.store.filter(x => x.thing.startsWith('cust:')), rowSpan = `${custRows[0].id}–${custRows[custRows.length - 1].id}`;
    const [dc, dmz] = cell === 'none' ? [null, null] : cell.split(':'), dcust = dc && F.customers.find(c => c.short.toLowerCase() === dc);
    let prog = 1, cancel = null;
    const svg = K.stage(el, (svg, W, H0) => {
      const narrow = W < 760, m = narrow ? 8 : 14, ink = 'var(--ink)', mut = 'var(--muted)';
      let s = '', y = 42;   // the Build it button sits in the top 36 px
      const T = (x, yy, t, o) => S.text(K, x, yy, t, o);
      const card = (x, yy, w, h, edge) => `<rect x="${x}" y="${yy}" width="${w}" height="${h}" rx="11" fill="var(--panel)" stroke="${edge || 'var(--line)'}" stroke-width="${edge ? 1.8 : 1}"/>`;
      const chip = (x, yy, t, col, o = {}) => { const w = t.length * 6.3 + 16; return {svg: `<rect x="${x}" y="${yy - 12}" width="${w}" height="18" rx="9" fill="${o.fill || tint(col, 14)}" stroke="${o.stroke || tint(col, 40)}"/>` + T(x + w / 2, yy + 1, t, {px: 10.5, w: 700, c: col, a: 'middle'}), w: w + 5}; };
      const wrapT = (x, yy, t, w, px, o = {}) => S.wrap(t, w, px).map((l, i) => T(x, yy + i * (px + 4), l, Object.assign({px, w: 500, c: ink}, o))).join('');
      // 1. tiles
      const tw = narrow ? (W - 2 * m - 8) / ms.length : 250; let tx = m;
      const so = F.customers.filter(c => c.sales && !c.support).map(c => c.short), su = F.customers.filter(c => c.support && !c.sales).map(c => c.short);
      const hideText = `Same caption, same number, different customers. ${su.join(', ')} counts only for Support, and ${so.join(', ')} only for Sales. A dashboard that just said “${F.total.sales}” would hide both. The two measures stay apart, each naming its definition, until their owners decide (${F.decision.thing.replace('decision:', '')}).`;
      const hideW = W - (m + ms.length * (tw + 12) + 6) - m - 36, hideL = both && !narrow ? S.wrap(hideText, hideW, 12.5) : [];
      const tilesH = Math.max(126, 46 + hideL.length * 16.5 + 16);
      ms.forEach(k => {
        const rule = RULE[k], col = COL[k], a = K.TWO.store.find(x => x.id === rule.id).approval;
        s += card(tx, y, tw, tilesH, col) + T(tx + 14, y + 24, (narrow ? 'ACTIVE · ' : 'ACTIVE CUSTOMERS · ') + NAME[k].toUpperCase(), {px: 9.5, w: 750, c: mut})
          + T(tx + 14, y + 68, String(F.total[k]), {px: 40, w: 750, c: ink}) + T(tx + 50, y + 66, narrow ? 'as of ' + longDate(F.report).replace(/ 20\d\d$/, '') : 'as of ' + longDate(F.report), {px: 11.5, w: 500, c: mut});
        let cx = tx + 14; for (const [t, c] of [[a, GREEN], ...(narrow ? [] : [['owner: ' + rule.owner.replace(' owner', ''), mut]]), [rule.id, INDIGO]]) { const q = chip(cx, y + 90, t, c); s += q.svg; cx += q.w; }
        s += T(tx + 14, y + 114, names(k).join(' · '), {px: 12, w: 500, c: ink});
        tx += tw + (narrow ? 8 : 12);
      });
      if (both && !narrow) {
        const cx = tx + 6, cw = W - cx - m;
        s += card(cx, y, cw, tilesH, AMBER).replace('fill="var(--panel)"', `fill="${tint(AMBER, 6)}"`) + T(cx + 18, y + 24, 'WHAT MATCHING CAPTIONS HIDE', {px: 9.5, w: 750, c: mut})
          + wrapT(cx + 18, y + 46, hideText, cw - 36, 12.5, {c: ink});
      }
      y += tilesH + 14;
      let g2 = '', g3 = '', g4 = '';
      // 2. the crosstab and 3. the drill
      let tableY = y, tableH = 0;
      if (up >= 1) {
        const showTip = up >= 2 && cell !== 'none', askTip = up === 2 && cell === 'none', tabW = narrow || !(showTip || askTip) ? W - 2 * m : Math.round((W - 2 * m) * .6), n = F.customers.length;
        const rh = narrow ? 44 : 56, head = 30;
        g2 += T(m + 18, y + 26, `WHO COUNTS, AND WHY · REPORT DATE ${longDate(F.report).toUpperCase()}`, {px: 9.5, w: 750, c: mut});
        const hit = (c, k) => dc && dcust && c.key === dcust.key && k === dmz;
        const mark = (x, yy, yes) => `<circle cx="${x}" cy="${yy}" r="7" fill="${yes ? GREEN : 'none'}" stroke="${yes ? GREEN : mut}" stroke-width="1.5"/>` + (yes ? `<path d="M${x - 3} ${yy} l2.4 2.6 l4.2 -5" fill="none" stroke="#fff" stroke-width="1.8"/>` : `<path d="M${x - 2.6} ${yy - 2.6} l5.2 5.2 M${x + 2.6} ${yy - 2.6} l-5.2 5.2" stroke="${mut}" stroke-width="1.4"/>`);
        if (!across) {
          const tc = narrow || W < 1010;   // too tight for the two date columns beside the names
          const cols = [['Customer', 0], ...(tc ? [] : [['last_order', .27], ['contract_end', .45]]), ...ms.map((k, i) => [`${NAME[k]}  (${RULE[k].id})`, (tc ? .34 : .62) + i * (tc ? .3 : .19)])];
          const cx = c => 18 + c * (tabW - 36);
          cols.forEach(([h, f], i) => { g2 += T(m + cx(f), y + 52, h, {px: 11.5, w: 700, c: mut}); });
          g2 += `<line x1="${m + 14}" x2="${m + tabW - 14}" y1="${y + 62}" y2="${y + 62}" stroke="var(--line)"/>`;
          F.customers.forEach((c, i) => {
            const yy = y + head + 36 + i * rh, d = differs(c) && both;
            if (d) g2 += `<rect x="${m + 8}" y="${yy - 2}" width="${tabW - 16}" height="${rh - 4}" rx="7" fill="${tint(INDIGO, 8)}"/>`;
            g2 += T(m + cx(0), yy + 22, tc ? c.short : c.name, {px: 13, w: d ? 750 : 500, c: ink});
            if (d && !tc) g2 += chip(m + cx(0), yy + 40, 'differs', INDIGO, {fill: 'var(--panel)'}).svg;
            if (!tc) g2 += T(m + cx(.25), yy + 22, c.last_order, {px: 12, w: 500, c: ink}) + T(m + cx(.42), yy + 22, c.contract_end || '(blank)', {px: 12, w: 500, c: c.blank ? mut : ink});
            ms.forEach((k, j) => { const x = m + cx(cols[cols.length - ms.length + j][1]), yes = c[k]; if (hit(c, k)) g2 += `<rect x="${x - 8}" y="${yy - 1}" width="${tc ? 104 : 132}" height="${rh - 6}" rx="7" fill="none" stroke="${INDIGO}" stroke-width="2" stroke-dasharray="5 3"/>`;
              g2 += mark(x + 7, yy + 15, yes) + T(x + 20, yy + 19.5, yes ? 'yes' : 'no', {px: 12.5, w: yes ? 750 : 500, c: yes ? ink : mut}) + T(x, yy + 36, reason(c, k), {px: narrow ? 9.5 : 10.5, w: 500, c: mut}); });
          });
          tableH = head + 36 + n * rh + 28;
        } else {
          // customers across: a column per customer, a row per column of the sample and per measure
          const cw = (tabW - 36 - (narrow ? 64 : 110)) / n, x0 = m + 18 + (narrow ? 64 : 110), rows = [['last_order', c => narrow ? dm(c.last_order) : c.last_order], ['contract_end', c => c.contract_end ? (narrow ? dm(c.contract_end) : c.contract_end) : '(blank)'], ...ms.map(k => [`${NAME[k]} (${RULE[k].id})`, null, k])];
          F.customers.forEach((c, i) => { const d = differs(c) && both; if (d) g2 += `<rect x="${x0 + i * cw - 3}" y="${y + 36}" width="${cw}" height="${52 + rows.length * 56 - 8}" rx="7" fill="${tint(INDIGO, 8)}"/>`; g2 += T(x0 + i * cw + cw / 2 - 3, y + 54, c.short, {px: narrow ? 10.5 : 12.5, w: d ? 750 : 650, c: ink, a: 'middle'}); if (d) g2 += T(x0 + i * cw + cw / 2 - 3, y + 68, 'differs', {px: 9.5, w: 700, c: INDIGO, a: 'middle'}); });
          rows.forEach(([lab, f, k], j) => { const yy = y + 96 + j * (k ? 56 : 30); g2 += T(m + 18, yy + 4, lab, {px: narrow ? 9.5 : 11, w: 700, c: mut});
            F.customers.forEach((c, i) => { const x = x0 + i * cw + cw / 2 - 3; if (!k) g2 += T(x, yy + 4, f(c), {px: narrow ? 9 : 11, w: 500, c: c.blank && lab === 'contract_end' ? mut : ink, a: 'middle'});
              else { if (hit(c, k)) g2 += `<rect x="${x - cw / 2 + 2}" y="${yy - 18}" width="${cw - 4}" height="48" rx="7" fill="none" stroke="${INDIGO}" stroke-width="2" stroke-dasharray="5 3"/>`; g2 += mark(x - (narrow ? 14 : 18), yy - 2, c[k]) + T(x - (narrow ? 4 : 8), yy + 2, c[k] ? 'yes' : 'no', {px: 11.5, w: c[k] ? 750 : 500, c: c[k] ? ink : mut}) + S.wrap(reason(c, k).replace(/^(ordered|last order) /, '').replace('blank = none (R2)', 'blank (R2)'), cw - 6, 9).slice(0, 2).map((l, q) => T(x, yy + 18 + q * 11, l, {px: 9, w: 500, c: mut, a: 'middle'})).join(''); } }); });
          tableH = 96 + rows.length * 56 + 6 + 20;
        }
        g2 = card(m, y, tabW, tableH) + g2 + T(m + 18, y + tableH - 10, `Totals: ${ms.map(k => `${NAME[k]} ${F.total[k]}`).join('  ·  ')}.   Rows ${rowSpan} in the saved store.`, {px: 10.5, w: 500, c: mut});
        // the drill card
        if (showTip) {
          const c = dcust, k = dmz, rule = RULE[k], tx0 = narrow ? m : m + tabW + 16, tw0 = narrow ? W - 2 * m : W - tx0 - m, ty = narrow ? y + tableH + 14 : y, yes = c[k];
          const rowsB = [['last_order', c.rows.last_order, c.last_order], ['contract_end', c.rows.contract_end, c.blank ? '(blank)' : c.contract_end]].map(([a, id, v]) => [id, c.key, a, v]).concat([[rule.id, F.store.find(x => x.id === rule.id).thing, 'meaning', k === 'sales' ? 'from ' + F.sales.from : (F.support.blank === 'none' ? 'blank = none' : 'blank held')]]);
          const why = k === 'sales' ? `Sales counts an order from ${longDate(F.sales.from)} to the report date. ${c.short}'s last order was ${c.last_order}, ${yes ? 'inside' : 'outside'} that window.`
            : c.blank ? `Support counts a contract that hasn't ended by the report date. ${c.short}'s contract_end is blank, and ${rule.id} says a blank means no recorded contract. A declared meaning isn't a guess.` : `Support counts a contract that hasn't ended by the report date. ${c.short}'s contract ${yes ? 'runs to' : 'ended on'} ${c.contract_end}, ${yes ? 'after' : 'before'} it.`;
          const wl = S.wrap(why, tw0 - 36, 12.5), noteBlank = k === 'support' && c.blank, otherK = k === 'sales' ? 'support' : 'sales';
          const note = noteBlank ? `Without ${rule.id}, ${c.rows.contract_end} would be held, not guessed: a blank could also mean “no end date”, which would make Support ${F.total.support + 1}.`
            : differs(c) ? `${S.sameClause(c, k)}: this is one of the people the two “${F.total[k]}”s hide.` : `${c.short} counts the same under both definitions.`;
          const nl = S.wrap(note, tw0 - 60, 12), th = 86 + wl.length * 17 + 26 + rowsB.length * (tw0 < 460 ? 40 : 30) + 6 + nl.length * 16 + 14 + 16;
          g3 += card(tx0, ty, tw0, th) + T(tx0 + 18, ty + 30, `${c.name}  ·  ${NAME[k]}`, {px: 16, w: 750, c: ink});
          let cx = tx0 + 18; for (const [t, col] of [[yes ? 'active' : 'not active', yes ? GREEN : RED], [tw0 < 420 ? rule.id + ' approved' : `rule ${rule.id} approved`, GREEN], [(tw0 < 420 ? 'row ' : 'source: sample row ') + K.TWO.customers.find(z => z.name === c.name).row, BLUE]]) { const q = chip(cx, ty + 56, t, col); g3 += q.svg; cx += q.w; }
          g3 += wl.map((l, i) => T(tx0 + 18, ty + 86 + i * 17, l, {px: 12.5, w: 500, c: ink})).join('');
          let ry = ty + 86 + wl.length * 17 + 16; g3 += T(tx0 + 18, ry, 'ROWS BEHIND IT', {px: 9.5, w: 750, c: mut}); ry += 10;
          // wide: id, thing, attribute and value on one line. Narrow (the card is under 460 wide): the attribute and value drop to a second line, so no two collide.
          const two = tw0 < 460, rhB = two ? 40 : 30, thingEnd = tx0 + 54 + Math.max(...rowsB.map(z => String(z[1]).length)) * 11 * .6 + 12;
          rowsB.forEach(([id, th0, a, v], i) => { const yy = ry + i * rhB, px3 = two ? 10.5 : 11;
            g3 += `<rect x="${tx0 + 18}" y="${yy}" width="${tw0 - 36}" height="${rhB - 4}" rx="5" fill="${tint('#888', 6)}" stroke="var(--line)"/>` + T(tx0 + 26, yy + 17.5, id, {px: 11, w: 750, c: INDIGO}) + T(tx0 + 54, yy + 17.5, th0, {px: px3, w: 500, c: ink});
            g3 += two ? T(tx0 + 54, yy + 32, a, {px: 10, w: 500, c: mut}) + T(tx0 + tw0 - 26, yy + 32, v, {px: 10, w: 500, c: ink, a: 'end'})
              : T(Math.max(thingEnd, tx0 + tw0 * .46), yy + 17.5, a, {px: 11, w: 500, c: mut}) + T(tx0 + tw0 - 26, yy + 17.5, v, {px: 11, w: 500, c: ink, a: 'end'}); });
          ry += rowsB.length * rhB + 6;
          g3 += `<rect x="${tx0 + 18}" y="${ry}" width="${tw0 - 36}" height="${nl.length * 16 + 14}" rx="6" fill="${tint(AMBER, 12)}"/><rect x="${tx0 + 18}" y="${ry}" width="3" height="${nl.length * 16 + 14}" rx="1.5" fill="${AMBER}"/>` + nl.map((l, i) => T(tx0 + 30, ry + 18 + i * 16, l, {px: 12, w: 500, c: ink})).join('');
          tableH = narrow ? tableH + 14 + th : Math.max(tableH, th);
        } else if (askTip) {
          // the drill stage with no cell chosen: the card is there, empty, and says how to fill it
          const tx0 = narrow ? m : m + tabW + 16, tw0 = narrow ? W - 2 * m : W - tx0 - m, ty = narrow ? y + tableH + 14 : y;
          const wl = S.wrap('No cell is drilled into. Pick one in the crosstab (the “Drill into” piece) and its card opens here with the rows behind it: the customer’s own rows and the rule that counts them.', tw0 - 36, 12.5), th = 74 + wl.length * 17 + 16;
          g3 += `<rect x="${tx0}" y="${ty}" width="${tw0}" height="${th}" rx="11" fill="none" stroke="${INDIGO}" stroke-width="1.6" stroke-dasharray="6 4"/>` + T(tx0 + 18, ty + 30, 'ROWS BEHIND A CELL', {px: 9.5, w: 750, c: mut}) + T(tx0 + 18, ty + 54, 'Nothing drilled yet', {px: 16, w: 750, c: ink})
            + wl.map((l, i) => T(tx0 + 18, ty + 78 + i * 17, l, {px: 12.5, w: 500, c: ink})).join('');
          tableH = narrow ? tableH + 14 + th : Math.max(tableH, th);
        }
        y += tableH + 14;
      }
      // 4. decision card
      if (up >= 3 && both) {
        const opts = [['A', 'Adopt Sales’s rule', 'Support tile becomes ' + names('sales').join(', ')], ['B', 'Adopt Support’s rule', 'Sales tile becomes ' + names('support').join(', ')], ['C', 'Keep both, renamed', '“Ordering” and “Contracted” customers']];
        const cols = narrow ? 1 : 3, ow = (W - 2 * m - 36 - (cols - 1) * 10) / cols, hdr = `proposed by the ${F.decision.source}, for the ${NAME.sales} and ${NAME.support} owners:  adopt one definition, or rename one measure?`, hl = S.wrap(hdr, narrow ? W - 2 * m - 36 : W - 2 * m - 120, 13.5), dh = (narrow ? 64 : 40) + hl.length * 17 + (narrow ? 3 * 66 : 66) + 16;
        g4 += card(m, y, W - 2 * m, dh, INDIGO) + chip(m + 18, y + 28, `${F.decision.thing.replace('decision:', '')}  ·  open`, INDIGO, {}).svg + hl.map((l, i) => T(narrow ? m + 18 : m + 112, y + (narrow ? 52 : 28) + i * 17, l, {px: 13.5, w: 750, c: ink})).join('');
        opts.forEach(([k, h, sub], i) => { const x = m + 18 + (i % cols) * (ow + 10), yy = y + (narrow ? 52 : 24) + hl.length * 17 + 8 + Math.floor(i / cols) * 66; g4 += `<rect x="${x}" y="${yy}" width="${ow}" height="58" rx="7" fill="${tint('#888', 5)}" stroke="var(--line)"/>` + T(x + 12, yy + 26, k, {px: 14, w: 750, c: INDIGO}) + T(x + 32, yy + 18, h, {px: 12.5, w: 750, c: ink}) + S.wrap(sub, ow - 40, narrow ? 10.5 : 11.5).slice(0, 2).map((l, j) => T(x + 32, yy + 34 + j * 13, l, {px: narrow ? 10.5 : 11.5, w: 500, c: mut})).join(''); });
        y += dh + 8;
      }
      if (up < 2) {   // before the drill step the drill target is not drawn, so say what is set (and that it opens later), or that nothing is
        const hidden = dc && up === 1 && !ms.includes(dmz), t = cell === 'none' ? 'No cell is set to drill into.' : `Drill target set: ${dcust.short} under ${NAME[dmz]}. It opens from the drill step${hidden ? `, and ${NAME[dmz]} is not one of the measures shown` : ''}.`;
        const tl = S.wrap(t, W - 2 * m - 8, 11); tl.forEach((l, i) => { s += T(m + 4, y + 8 + i * 14, l, {px: 11, w: 500, c: mut}); }); y += tl.length * 14 + 14;
      }
      s += g2 + g3 + g4;
      const need = Math.max(y + 8, 300); el.style.height = need + 'px';
      K.mount(svg, s);
      svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', `Same total, different people: Sales ${F.total.sales}, Support ${F.total.support}; ${F.differ.join(' and ')} differ.`);
    });
    const play = () => { if (cancel) cancel(); cancel = S.animate(1400, p => { svg.style.opacity = .15 + .85 * S.ease(p); }, () => { svg.style.opacity = 1; }); };
    S.replayButton(el, K, play);
  },
});
