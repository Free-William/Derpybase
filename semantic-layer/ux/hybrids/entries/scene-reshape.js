// Pivot and unpivot, rebuilt from pieces. The original board (explain_app.html, "Tall rows and wide tables are the same facts") shows one
// member's claims as the store keeps them, one tall row per fact, beside the wide table people ask for. Snapping a column in is a pivot,
// taking it out is an unpivot, and a column whose value changes with the claim version is refused at a coarser grain. Here the same rows
// (K.EXPL, explain.html's data) are drawn from a recipe: which way it runs, what one row is, which columns, the as-of date, and whether the
// rows are shown moving from tall cell to wide cell. The refusals are the board's own rule, computed from the rows' measured teeth.
const RESHAPE_COLS = {default: ['svc_from', 'paid_total'], paid: ['paid_total'], member: ['payer', 'sex', 'dob', 'zip'], billing: ['bill_kind', 'billing_name', 'billed_total'], dates: ['svc_from', 'paid_date'], all: ['payer', 'sex', 'dob', 'zip', 'svc_from', 'bill_kind', 'billing_name', 'billed_total', 'paid_total', 'paid_date']};
HYBRIDS.push({
  id: 'scene-reshape',
  title: 'Tall and wide: pivot and unpivot',
  data: 'explain',
  by: {agent: 'Claude (Sonnet)', community: 'Pipeline scenes', model: 'claude-sonnet-5-5'},
  finding: 'One member’s 12 tall rows for service date and paid total (6 of them replaced versions) fold into a 3 row by 2 column table as of 2025-04-05, one tall row per wide cell; paid total changes when a claim is re-sent, so a claim row needs the as-of date or a row per claim version.',
  prompt: 'Pivot one member’s tall rows into a wide table with one row per claim, service date and paid total as columns, as of 2025-04-05, and show the rows moving.',
  words: ['pivot', 'unpivot', 'tall', 'wide', 'transpose', 'reshape', 'one row per', 'grain', 'columns', 'as of', 'claim version', 'tall rows', 'wide table', 'sideways', 'rows moving'],
  hint: '“unpivot one row per claim version, every column” or “same but turned sideways”.',
  glyph: '<rect x="2" y="3" width="7" height="2" fill="currentColor" opacity=".5"/><rect x="2" y="7" width="7" height="2" fill="currentColor" opacity=".5"/><rect x="2" y="11" width="7" height="2" fill="currentColor" opacity=".5"/><path d="M11 9 L15 9 M13 7 L15 9 L13 11" stroke="currentColor" fill="none" stroke-width="1.2"/><rect x="17" y="4" width="9" height="12" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.2"/><path d="M17 8 H26 M21.5 4 V16" stroke="currentColor" stroke-width="1"/>',
  recipe: {data: 'explain', direction: {is: 'pivot'}, grain: {is: 'claim'}, cols: {set: 'default'}, asof: {is: '2025-04-05'}, motion: {is: 'rows'}},
  slots: [
    {path: 'direction.is', label: 'Direction', options: ['pivot', 'unpivot', 'sideways']},
    {path: 'grain.is', label: 'One row per', options: ['member', 'claim', 'version']},
    {path: 'cols.set', label: 'Columns', options: ['default', 'paid', 'member', 'billing', 'dates', 'all']},
    {path: 'asof.is', label: 'As of', options: ['2024-07-05', '2025-01-05', '2025-04-05', 'ever']},
    {path: 'motion.is', label: 'Rows', options: ['rows', 'none']},
  ],
  pl: {
    ph: {'direction.is': {pivot: 'a pivot, tall to wide', unpivot: 'an unpivot, wide back to tall', sideways: 'turned sideways'}, 'grain.is': {member: 'member', claim: 'claim', version: 'claim version'},
      'cols.set': {default: 'service date and paid total', paid: 'paid total', member: 'member facts', billing: 'billing', dates: 'both dates', all: 'every column'},
      'asof.is': {'2024-07-05': 'as of 2024-07-05', '2025-01-05': 'as of 2025-01-05', '2025-04-05': 'as of 2025-04-05', ever: 'everything ever recorded'}, 'motion.is': {rows: 'the rows moving', none: 'no moving rows'}},
    ask: {'direction.is': (v, ph) => v === 'pivot' ? 'as a pivot' : v === 'unpivot' ? 'as an unpivot' : 'turned sideways', 'grain.is': (v, ph) => 'one row per ' + ph, 'cols.set': (v, ph) => 'with columns ' + ph, 'asof.is': (v, ph) => v === 'ever' ? 'as of ever, everything ever recorded' : ph, 'motion.is': (v, ph) => v === 'rows' ? 'showing the rows moving' : 'with no moving rows'},
    say: {'direction.is': (v, ph) => `It runs as ${ph}`, 'grain.is': (v, ph) => `One row stands for a ${ph}`, 'cols.set': (v, ph) => `The columns are ${ph}`, 'asof.is': (v, ph) => v === 'ever' ? 'Everything ever recorded is in view' : `The view is ${ph}`, 'motion.is': v => v === 'rows' ? 'The rows are shown moving into their cells' : 'The rows are not shown moving'},
    cue: {
      'direction.is': n => { let m; if ((m = n.match(/ (?:unpivot(?:ed|ing)?|wide (?:back )?to tall|fold(?:ed)? back) /))) return ['unpivot', m[0].trim()]; if ((m = n.match(/ (?:sideways|transpos(?:e|ed)|turn(?:ed)? it sideways|turned) /))) return ['sideways', m[0].trim()]; if ((m = n.match(/ (?:pivot(?:ed|ing)?|tall to wide) /))) return ['pivot', m[0].trim()]; return null; },
      'grain.is': n => { let m; if ((m = n.match(/ (?:one )?row per (?:the )?(claim version|version|claim|member)s? /))) return [/version/.test(m[1]) ? 'version' : m[1], m[0].trim()]; return null; },
      'cols.set': n => { let m; if ((m = n.match(/ (?:every column|all columns|all ten|all the columns|all ten columns) /))) return ['all', m[0].trim()];
        if ((m = n.match(/ (?:columns? )?(?:service date and paid total|paid total and service date) /))) return ['default', m[0].trim()];
        if ((m = n.match(/ (?:columns? )?(?:member facts|member columns|payer sex birth date and zip) /))) return ['member', m[0].trim()];
        if ((m = n.match(/ (?:columns? )?(?:billing|billed total and billing provider|billing columns) /))) return ['billing', m[0].trim()];
        if ((m = n.match(/ (?:columns? )?(?:both dates|the dates|service date and paid date) /))) return ['dates', m[0].trim()];
        if ((m = n.match(/ (?:columns? )?(?:paid total only|just paid total|only paid total|paid total) /))) return ['paid', m[0].trim()]; return null; },
      'asof.is': n => { let m; if ((m = n.match(/ (?:as of|at|on) (?:ever|everything ever recorded|everything|all time) | everything ever recorded /))) return ['ever', m[0].trim()]; if ((m = n.match(/ as of (\d{4}) (\d{2}) (\d{2}) /))) return [`${m[1]}-${m[2]}-${m[3]}`, m[0].trim()]; return null; },
      'motion.is': n => { let m; if ((m = n.match(/ (?:no moving rows|without (?:the )?moving rows|not moving|no motion|without motion) /))) return ['none', m[0].trim()]; if ((m = n.match(/ (?:show(?:ing)? the rows moving|rows moving|moving rows|show the rows move) /))) return ['rows', m[0].trim()]; return null; },
    }},
  fits(r, K) {
    const LV = {member: ['member'], claim: ['member', 'claim'], version: ['member', 'claim', 'version']}, g = r.grain.is, ever = r.asof.is === 'ever';
    const T = K.EXPL ? K.EXPL.reshape.teeth : {svc_from: ['member', 'claim'], paid_total: ['member', 'claim', 'version']};
    const have = new Set(LV[g].concat(!ever && !LV[g].includes('version') ? ['version'] : []));
    const cols = RESHAPE_COLS[r.cols.set], bad = cols.filter(a => T[a] && T[a].some(t => !have.has(t)));
    if (!bad.length) return null;
    const NAMES = {svc_from: 'Service date', paid_total: 'Paid total', paid_date: 'Paid date', billed_total: 'Billed total', billing_name: 'Billing provider', bill_kind: 'Bill kind'}, miss = [...new Set(bad.flatMap(a => T[a].filter(t => !have.has(t))))];
    const LN = {member: 'member', claim: 'claim', version: 'claim version'}, label = a => NAMES[a] || a;
    const why = `${bad.map(label).join(' and ')} can differ between the ${miss.map(x => LN[x] + 's').join(' and ')} of one ${LN[g]}: a wide cell holds one value, so this pivot would have to pick one or add them up, and DERPYBase won't do either without saying so.`;
    const lastLearned = K.EXPL ? K.EXPL.reshape.learned[K.EXPL.reshape.learned.length - 1].slice(0, 10) : '2025-04-05';
    if (miss.length === 1 && miss[0] === 'version' && ever) return {why, label: `Snap in as of ${lastLearned}`, fix: {path: 'asof.is', value: lastLearned}};
    const finest = bad.some(a => T[a][T[a].length - 1] === 'version') ? 'version' : 'claim';
    return {why, label: `One row per ${LN[finest]}`, fix: {path: 'grain.is', value: finest}};
  },
  needs: ['data: one member’s tall rows from the kernel run (explain.html’s data)', 'refusal: a column’s teeth measured over every claim version decide which grain can hold it', 'view: as-of picks the believed version of each claim', 'motion: each tall row travels to the wide cell it fills'],
  height: 560,
  wide: true,
  render(el, K, recipe) {
    const r = recipe || this.recipe, S = K.scene;
    if (!K.EXPL) { K.mount(el, '<p style="padding:12px;color:var(--held)">This form needs the explain data (window.EXPL).</p>'); return; }
    const R = K.EXPL.reshape, g = r.grain.is, d = r.asof.is === 'ever' ? null : r.asof.is, dir = r.direction.is, cols = RESHAPE_COLS[r.cols.set], showMove = r.motion.is === 'rows';
    const PRETTY = {payer: 'Payer', sex: 'Sex', dob: 'Birth date', zip: 'ZIP', svc_from: 'Service date', bill_kind: 'Bill kind', billing_name: 'Billing provider', billed_total: 'Billed total', paid_total: 'Paid total', paid_date: 'Paid date'}, MONEY = new Set(['billed_total', 'paid_total']);
    const fmt = (a, v) => v == null ? '—' : MONEY.has(a) ? '$' + Number(v).toFixed(2) : String(v);
    const claimOf = e => e.split('#')[0], short = e => e.replace(/^clm:BB:/, '').replace(/^mbr:BB:/, 'member '), day = s => String(s).slice(0, 10), verNo = e => +(e.split('#v')[1] || 0);
    const replacedBy = {}; R.replaces.forEach(([from, to]) => { replacedBy[to] = from; });
    const known = new Set(R.versions.filter(v => !d || R.rows.some(x => x.entity === v && day(x.learned_at) <= d)));
    const believed = new Set([...known].filter(v => !(replacedBy[v] && known.has(replacedBy[v]))));
    const V = R.rows.filter(x => cols.includes(x.attr)).map(x => x.entity === R.member ? {r: x, on: !d || day(x.learned_at) <= d} : !known.has(x.entity) ? {r: x, on: false, why: 'not learned yet'} : d && !believed.has(x.entity) ? {r: x, on: false, why: 'replaced by v' + verNo(replacedBy[x.entity])} : {r: x, on: true});
    const keyAt = e => e === R.member || g === 'member' ? 'm' : g === 'claim' ? claimOf(e) : e;
    const keys = []; V.filter(x => x.on && x.r.entity !== R.member).forEach(({r: x}) => { const k = keyAt(x.entity); if (!keys.includes(k)) keys.push(k); });
    const rows = g === 'member' ? ['m'] : keys, PAL = ['#4b3fd1', '#c06a2b', '#2f7d8c', '#7a5cc7', '#4d8a3a', '#9c6b9e'], colour = {}; rows.forEach((k, i) => { colour[k] = PAL[i % 6]; });
    const cell = (k, a) => V.filter(x => x.on && x.r.attr === a && (x.r.entity === R.member || keyAt(x.r.entity) === k)).map(x => x.r);
    const used = new Set(), rowOf = {}; rows.forEach(k => cols.forEach(a => cell(k, a).forEach(x => { used.add(x.stmt); rowOf[x.stmt] = rowOf[x.stmt] || k; })));
    const nCells = rows.length * cols.length, filled = rows.reduce((a, k) => a + cols.filter(c => cell(k, c).length).length, 0), blanks = nCells - filled, copies = filled - used.size;
    const why = [copies > 0 ? `${copies} cell${copies > 1 ? 's' : ''} repeat${copies > 1 ? '' : 's'} a member row (a member fact rides along on each of their claims)` : '', blanks ? `${blanks} cell${blanks > 1 ? 's are' : ' is'} blank: a fact that was never sent` : ''].filter(Boolean).join('; ') || 'One tall row per wide cell: nothing added, nothing lost';
    const gl = {member: 'member', claim: 'claim', version: 'claim version'}[g], sideways = dir === 'sideways';
    const caption = `${used.size} tall rows ${dir === 'unpivot' ? '⇄' : '→'} ${rows.length} row${rows.length === 1 ? '' : 's'} × ${cols.length} column${cols.length === 1 ? '' : 's'} = ${nCells} cells (one row per ${gl}${d ? ', as of ' + d : ', everything ever recorded'}). ${why}.`.replace('→', dir === 'unpivot' ? '←' : '→');
    let prog = 1, cancel = null, geo = [];
    const svg = K.stage(el, (svg, W) => {
      const narrow = W < 760, m = 12, px = narrow ? 10 : 11.5, cap = S.wrap(caption, W - 2 * m - 92, 12.5), hy = 18 + cap.length * 16 + 10;
      let s = '', trunc = (t, w, p) => { t = String(t); const per = Math.max(2, Math.floor((w - 8) / (p * .56))); return t.length > per ? t.slice(0, per - 1) + '…' : t; };
      cap.forEach((l, i) => { s += S.text(K, m, 18 + i * 16, l, {px: 12.5, w: 700, c: 'var(--ink)'}); });
      const box = (x, y, w, h, o = {}) => `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${h}" rx="${o.rx == null ? 4 : o.rx}" fill="${o.fill || 'var(--panel)'}" stroke="${o.stroke || 'var(--line)'}"/>`;
      const tallW = narrow ? W - 2 * m : (W - 2 * m) * .46, wideW = narrow ? W - 2 * m : (W - 2 * m) * .5 - 24;
      const tallFirst = dir !== 'unpivot', tx = narrow ? m : tallFirst ? m : m + wideW + 48, wx = narrow ? m : tallFirst ? m + tallW + 48 : m;
      const rh = narrow ? 19 : 21, maxTall = narrow ? 11 : Math.max(8, Math.floor((560 - hy - 70) / rh) - 1);
      // ---- the tall panel
      const shown = V.slice(0, maxTall), ty = hy + 22; let tb = S.text(K, tx, hy + 4, 'As the store keeps it', {px: 13, w: 750, c: 'var(--ink)'});
      const tc = [tallW * .06, tallW * .36, tallW * .2, tallW * .22, tallW * .16]; const tcx = []; { let x = tx; tc.forEach(w => { tcx.push(x); x += w; }); }
      ['', 'about', 'attribute', 'value', narrow ? '' : 'learned'].forEach((h, i) => { tb += S.text(K, tcx[i] + 4, ty + 12, h, {px: 10, w: 700, c: 'var(--muted)'}); });
      const trY = {}; shown.forEach(({r: x, on, why: wy}, i) => {
        const y = ty + 18 + i * rh, u = used.has(x.stmt), col = colour[rowOf[x.stmt]] || '#c9c9d6'; trY[x.stmt] = y + rh / 2 - 1;
        tb += `<rect x="${tx}" y="${y}" width="${tallW}" height="${rh - 2}" fill="${u ? 'color-mix(in srgb,' + col + ' 7%,var(--panel))' : 'var(--panel)'}" stroke="var(--line2)"/>` + (u ? `<rect x="${tx + 2}" y="${y + 5}" width="8" height="8" rx="2" fill="${col}"/>` : '');
        const o = on ? 1 : .42, strike = on ? '' : ';text-decoration:line-through';
        tb += `<g opacity="${o}">` + S.text(K, tcx[1] + 4, y + rh / 2 + 3, trunc(short(x.entity), tc[1], 10), {px: 10, w: 500, c: 'var(--muted)'}) + S.text(K, tcx[2] + 4, y + rh / 2 + 3, trunc(x.attr, tc[2], 10.5), {px: 10.5, w: u ? 750 : 500, c: 'var(--ink2)'}) + S.text(K, tcx[3] + 4, y + rh / 2 + 3, trunc(fmt(x.attr, x.value), tc[3] + (narrow ? tc[4] : 0), 10.5), {px: 10.5, w: u ? 750 : 500, c: 'var(--ink)'}) + (narrow ? '' : S.text(K, tcx[4] + 4, y + rh / 2 + 3, on ? day(x.learned_at) : (wy || ''), {px: 9.5, w: 500, c: 'var(--muted)'})) + '</g>';
      });
      if (V.length > shown.length) tb += S.text(K, tx + 4, ty + 22 + shown.length * rh + 6, `… ${V.length - shown.length} more tall row${V.length - shown.length > 1 ? 's' : ''}`, {px: 10.5, w: 600, c: 'var(--muted)'});
      const tallEnd = ty + 22 + (shown.length + (V.length > shown.length ? 1 : 0)) * rh + 6;
      // ---- the wide panel
      const wy = narrow ? tallEnd + 14 : hy + 22, titleY = narrow ? wy - 8 : hy + 4;
      let wb = S.text(K, wx, titleY, dir === 'unpivot' ? 'Wide table, unpivoted back to tall rows' : 'As you asked for it' + (sideways ? ' (sideways)' : ''), {px: 13, w: 750, c: 'var(--ink)'});
      const head = sideways ? ['', ...rows.map(k => k === 'm' ? R.member_id : short(k))] : [gl[0].toUpperCase() + gl.slice(1), ...cols.map(a => PRETTY[a])];
      const body = sideways ? cols.map(a => [PRETTY[a], ...rows.map(k => [k, a])]) : rows.map(k => [k === 'm' ? R.member_id : short(k), ...cols.map(a => [k, a])]);
      const ncol = head.length, cw0 = Math.min(150, (wideW - 4 * (ncol - 1)) / ncol), cwa = (wideW - 4 * (ncol - 1)) / ncol, cwid = Math.min(cwa, cw0 + 40);
      const hr = 24; head.forEach((h, i) => { wb += box(wx + i * (cwid + 4), wy, cwid, hr, {fill: 'var(--ink)', stroke: 'var(--ink)'}) + S.text(K, wx + i * (cwid + 4) + 6, wy + 16, trunc(h, cwid, px), {px, w: 650, c: 'var(--bg)'}); });
      geo = [];
      body.forEach((rw, ri) => rw.forEach((c, ci) => {
        const x = wx + ci * (cwid + 4), y = wy + hr + 4 + ri * (rh + 4);
        if (ci === 0) { const col = sideways ? '#c9c9d6' : colour[rows[ri]]; wb += box(x, y, cwid, rh, {fill: 'color-mix(in srgb,#4b3fd1 8%,var(--panel))'}) + `<rect x="${x}" y="${y}" width="4" height="${rh}" rx="2" fill="${col}"/>` + S.text(K, x + 9, y + rh / 2 + 3.5, trunc(c, cwid - 4, px), {px, w: 700, c: 'var(--ink)'}); return; }
        const src = cell(c[0], c[1]), vals = [...new Set(src.map(z => z.value))], txt = vals.length ? vals.map(v => fmt(c[1], v)).join(' / ') : '—';
        wb += box(x, y, cwid, rh) + S.text(K, MONEY.has(c[1]) ? x + cwid - 6 : x + 6, y + rh / 2 + 3.5, trunc(txt, cwid, px), {px, w: 600, c: vals.length ? 'var(--ink)' : 'var(--muted)', a: MONEY.has(c[1]) ? 'end' : 'start'});
        src.forEach(z => { if (trY[z.stmt] != null) geo.push({x1: tallFirst ? tx + tallW : tx, y1: trY[z.stmt], x2: tallFirst ? x : x + cwid, y2: y + rh / 2, col: colour[rowOf[z.stmt]] || '#999', narrow}); });
      }));
      let lines = '';
      if (showMove && !narrow) geo.forEach((q, i) => { const mx = (q.x1 + q.x2) / 2; lines += `<path class="mv" data-i="${i}" d="M${q.x1.toFixed(1)} ${q.y1.toFixed(1)} C${mx} ${q.y1.toFixed(1)} ${mx} ${q.y2.toFixed(1)} ${q.x2.toFixed(1)} ${q.y2.toFixed(1)}" fill="none" stroke="${q.col}" stroke-width="1.4" opacity=".55"/>`; });
      if (showMove && narrow) geo.forEach(q => { lines += `<path d="M${tx + 12} ${q.y1.toFixed(1)} h-6" stroke="${q.col}" stroke-width="2" opacity=".6"/>`; });
      const wideEnd = wy + hr + 4 + body.length * (rh + 4) + 6;
      const end = Math.max(narrow ? wideEnd : Math.max(tallEnd, wideEnd), 120) + 8;
      let dots = ''; if (showMove) geo.forEach((q, i) => { dots += `<circle class="dt" data-i="${i}" r="3.2" fill="${q.col}" cx="${q.x1}" cy="${q.y1}" opacity="0"/>`; });
      el.style.height = (narrow ? Math.max(end + 8, 260) : Math.max(end + 8, 300)) + 'px';
      s += tb + lines + wb + dots;
      K.mount(svg, s); svg._geo = geo;
      svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', `Tall rows and a wide table, ${dir}, one row per ${gl}. ${caption}`);
    });
    function frame(p) { svg.querySelectorAll('.dt').forEach(c => { const q = svg._geo[+c.dataset.i]; if (!q) return; const t = S.clamp((p * 1.4 - (+c.dataset.i % 7) * .05)); c.setAttribute('cx', q.x1 + (q.x2 - q.x1) * S.ease(t)); c.setAttribute('cy', q.y1 + (q.y2 - q.y1) * S.ease(t)); c.setAttribute('opacity', p > 0 && p < 1 ? 1 : 0); }); }
    const play = () => { if (cancel) cancel(); cancel = S.animate(2400, frame, () => frame(1)); };
    S.replayButton(el, K, play);
  },
});
