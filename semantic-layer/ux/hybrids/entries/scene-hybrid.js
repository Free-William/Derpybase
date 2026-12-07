// The hybrid semantic layer, rebuilt from pieces. The original clip (record/hybrid.html, "The whole hybrid layer") starts with 160 members,
// looks up two attribute atoms on the tall side, combines them into a key set, semi-joins that set into the star's facts,
// lets the semantic layer guard immature months, then supplies PMPM by payer. Here every number is recomputed from the clip's own rows
// (K.HD: the member sets and the two fact arrays), so a different operator or guard gives a different, equally real answer.
HYBRIDS.push({
  id: 'scene-hybrid',
  title: 'Hybrid layer',
  data: 'hybrid',
  by: {agent: 'Claude (Sonnet)', community: 'Pipeline scenes', model: 'claude-sonnet-5-5'},
  finding: 'On the tall side, 65+ (52 members) AND heart failure (14) leave 8 keys; semi-joined into the star they light 146 of 2,646 member-month rows and 61 of 727 claim events, and PMPM comes out $985 for Bluebonnet and $1,081 for Heronwood.',
  prompt: 'Show the mixed setup: a long list of facts like 65+ and heart failure on the tall side, joined to the main tables, with rules that skip months that aren\'t finished yet and give cost per member per month (PMPM) by insurance plan.',
  words: ['hybrid', 'hybrid layer', 'tall side', 'star', 'semi-join', 'key set', 'atoms', 'pmpm', 'maturity', 'immature', 'guard', 'member months', 'claim events', 'who', 'how much', 'heart failure', '65+', 'semantic layer'],
  hint: '“run the hybrid layer up to the semi-join” or “same but 65+ or heart failure, with no maturity guard”.',
  glyph: '<circle cx="5" cy="5" r="1.7" fill="currentColor"/><circle cx="9" cy="5" r="1.7" fill="currentColor"/><circle cx="5" cy="9" r="1.7" fill="currentColor"/><circle cx="9" cy="9" r="1.7" fill="currentColor" opacity=".5"/><path d="M12 7 L16 7" stroke="currentColor" stroke-width="1.2"/><rect x="17" y="3" width="3" height="12" fill="currentColor" opacity=".5"/><rect x="21" y="7" width="3" height="8" fill="currentColor"/>',
  recipe: {data: 'hybrid', run: {upto: 'measure'}, keys: {op: 'and'}, guard: {is: 'on'}, view: {by: 'payer'}},
  slots: [
    {path: 'run.upto', label: 'Run up to', options: ['members', 'atoms', 'keyset', 'semijoin', 'guard', 'measure']},
    {path: 'keys.op', label: 'Combine 65+ and heart failure with', options: ['and', 'or', 'a_not_b']},
    {path: 'guard.is', label: 'Maturity guard', options: ['on', 'off']},
    {path: 'view.by', label: 'PMPM by', options: ['payer', 'all']},
  ],
  pl: {
    ph: {'run.upto': {members: 'the members', atoms: 'the atoms', keyset: 'the key set', semijoin: 'the semi-join', guard: 'the maturity guard', measure: 'the measure'},
      'keys.op': {and: 'AND', or: 'OR', a_not_b: 'AND NOT'}, 'guard.is': {on: 'on', off: 'off'}, 'view.by': {payer: 'payer', all: 'everyone together'}},
    ask: {'run.upto': (v, ph) => 'run up to ' + ph, 'keys.op': (v, ph) => v === 'and' ? '65+ and heart failure' : v === 'or' ? '65+ or heart failure' : '65+ and not heart failure', 'guard.is': v => v === 'on' ? 'with the maturity guard on' : 'with no maturity guard', 'view.by': v => v === 'payer' ? 'PMPM by payer' : 'PMPM for everyone together'},
    say: {'run.upto': (v, ph) => `The run goes up to ${ph}`, 'keys.op': v => v === 'and' ? 'The atoms are combined with AND' : v === 'or' ? 'The atoms are combined with OR' : 'Heart failure is taken out of 65+ (AND NOT)', 'guard.is': v => v === 'on' ? 'The maturity guard is on' : 'The maturity guard is off', 'view.by': v => v === 'payer' ? 'PMPM is split by payer' : 'PMPM is for everyone together'},
    cue: {
      'run.upto': n => { let m; if ((m = n.match(/ (?:run |go |up )?(?:up )?(?:to|until|through|as far as) (?:the )?(members?|atoms?|key set|keys?|semi join|semijoin|join|maturity guard|guard|measure|pmpm) /))) { const w = m[1]; return [/^member/.test(w) ? 'members' : /^atom/.test(w) ? 'atoms' : /key/.test(w) ? 'keyset' : /join/.test(w) ? 'semijoin' : /guard/.test(w) ? 'guard' : 'measure', m[0].trim()]; }
        if ((m = n.match(/ (?:just|only) (?:the )?(members?|atoms?|key set|semi join|semijoin) /))) return [/^member/.test(m[1]) ? 'members' : /^atom/.test(m[1]) ? 'atoms' : /key/.test(m[1]) ? 'keyset' : 'semijoin', m[0].trim()]; return null; },
      'keys.op': n => { let m; if ((m = n.match(/ 65 and not heart failure | 65 not heart failure | without heart failure /))) return ['a_not_b', m[0].trim()];
        if ((m = n.match(/ 65 or heart failure | either 65 or heart failure | or heart failure /))) return ['or', m[0].trim()];
        if ((m = n.match(/ 65 and heart failure /))) return ['and', m[0].trim()]; return null; },
      'guard.is': n => { let m; if ((m = n.match(/ (?:no maturity guard|without (?:the )?(?:maturity )?guard|guard off|no guard|maturity guard off|with the guard off) /))) return ['off', m[0].trim()];
        if ((m = n.match(/ (?:maturity )?guard on | with the (?:maturity )?guard /))) return ['on', m[0].trim()]; return null; },
      'view.by': n => { let m; if ((m = n.match(/ pmpm (?:for )?(?:everyone|all|everybody|all payers|everyone together|all together) /) || n.match(/ (?:everyone|all payers|all together) together /) || n.match(/ pmpm for everyone /))) return ['all', m[0].trim()];
        if ((m = n.match(/ pmpm by payer | by payer | per payer /))) return ['payer', m[0].trim()]; return null; },
    }},
  fits(r, K) {
    const STEPS = ['members', 'atoms', 'keyset', 'semijoin', 'guard', 'measure'], up = STEPS.indexOf(r.run.upto);
    // each piece that is not at its default needs the run to reach a step; the fix jumps to the furthest step any of them needs
    const rules = [[r.keys.op !== 'and', 2, `There is no key set to combine until the run reaches it, and it stops at ${up ? 'the atoms' : 'the members'}.`],
      [r.guard.is !== 'on', 4, 'The maturity guard acts after the semi-join, so there are no months to guard yet.'],
      [r.view.by !== 'payer', 5, 'PMPM is the last step of the run, so there is nothing to split yet.']].filter(([on, step]) => on && up < step);
    if (!rules.length) return null;
    const to = Math.max(...rules.map(x => x[1]));
    return {why: rules.map(x => x[2]).join(' '), label: 'Run up to ' + {2: 'the key set', 4: 'the guard', 5: 'the measure'}[to], fix: {path: 'run.upto', value: STEPS[to]}};
  },
  needs: ['data: the real member sets and fact rows behind the hybrid clip (record/hybrid-data.js)', 'join: a key set from the tall side semi-joined into every star fact that carries the key', 'semantic layer: a maturity guard on the measure, and PMPM = paid per member month'],
  height: 520,
  wide: true,
  render(el, K, recipe) {
    const r = recipe || this.recipe, S = K.scene;
    if (!K.HD) { K.mount(el, '<p style="padding:12px;color:var(--held)">This form needs the hybrid-layer rows (window.HD).</p>'); return; }
    const H = K.HD, up = ['members', 'atoms', 'keyset', 'semijoin', 'guard', 'measure'].indexOf(r.run.upto), guard = r.guard.is === 'on', byPayer = r.view.by === 'payer';
    const L = S.layerFacts(H, r.keys.op, guard), int = S.int, usd = S.usdc, FIN = '#4b3fd1', CARE = '#e76f51', GREY = '#9a9ab4', KEEP = FIN;
    const nM = H.members.length, nPay = Object.keys(H.payers).filter(p => p !== 'RF').length, pays = Object.keys(H.payers).filter(p => p !== 'RF');
    const opText = {and: '65+ AND heart failure', or: '65+ OR heart failure', a_not_b: '65+ AND NOT heart failure'}[r.keys.op];
    const pm = p => { const x = p === 'all' ? L.all : L.by[p]; return x.mm ? x.paid / x.mm : 0; };
    const inc = H.incMonths, caption = [`${nM} members across ${nPay} payers`,
      `Each attribute value is an atom, a set of member keys: age band 65+ holds ${H.A.keys.length} members (Finance layer), heart failure ${H.B.keys.length} (Care layer)`,
      `${opText} leaves ${L.keys.length} member keys`,
      `The semi-join lights ${int(L.keepM.length)} of ${int(H.mm.length)} member-month rows and ${int(L.keepC.length)} of ${int(H.ce.length)} claim events`,
      guard ? `${inc[0]} to ${inc[inc.length - 1]} are incomplete at this cutoff, so ${int(L.nIncM)} member months and ${int(L.nIncC)} claim events sit out`
        : `With the guard off, the incomplete months ${inc[0]} to ${inc[inc.length - 1]} stay in: ${int(L.nIncM)} member months and ${int(L.nIncC)} claim events that are incomplete at this cutoff (R-LAG-90)`,
      byPayer ? `PMPM by payer: ${pays.filter(p => L.by[p].mm).map(p => `${K.PNAME[p] || H.payers[p]} ${usd(pm(p))}`).join(' and ')}${pays.some(p => !L.by[p].mm) ? `; ${pays.filter(p => !L.by[p].mm).map(p => K.PNAME[p] || H.payers[p]).join(' and ')} has no members in the set` : ''}`
        : `PMPM for everyone together: ${usd(pm('all'))} over ${int(L.all.mm)} member months`][up];
    let prog = 1, cancel = null;
    const svg = K.stage(el, (svg, W, H00) => {
      const narrow = W < 640; let H0 = narrow ? 740 : H00;   // narrow: the height follows the content, set below
      const _n = narrow, m = 12, cap = S.wrap(caption, W - 2 * m - 92, 12.5), hy = 18 + cap.length * 16 + 6;
      let s = '';
      cap.forEach((l, i) => { s += S.text(K, m, 18 + i * 16, l, {px: 12.5, w: 700, c: 'var(--ink)'}); });
      const dot = (x, y, rr, c, a = 1, ring) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${rr}" fill="${c}"${a < 1 ? ` opacity="${a}"` : ''}${ring ? ` stroke="${ring}" stroke-width="1.6"` : ''}/>`;
      const zone = (x, y, w, h, t) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="12" fill="none" stroke="var(--line)" stroke-width="1.4" stroke-dasharray="5 4"/>` + S.text(K, x + 12, y + 4, t.toUpperCase(), {px: 9.5, w: 750, c: 'var(--muted)'});
      const lw = narrow ? W - 2 * m : Math.min(W * .34, 470), rx0 = narrow ? m : m + lw + 24, rw = narrow ? W - 2 * m : W - rx0 - m;
      const sp = narrow ? 9 : 17, pr = narrow ? 2.6 : 5, ca = narrow ? 8 : 13, cr = narrow ? 2.4 : 4.2;
      const poolCols = Math.max(10, Math.floor((lw - 24) / sp)), poolRows = Math.ceil(nM / poolCols);
      let y = hy + 18, g1 = '', g2 = '', g3 = '', g4 = '', g5 = '';
      const y0 = hy + 4, leftH = narrow ? 230 : H0 - y0 - 8;
      // members
      const py = y0 + 34; g1 += S.text(K, m + 14, py - 8, `${nM} members`, {px: 12, w: 750, c: 'var(--ink)'});
      const onPool = new Set(); const faint = up >= 1; let cEnd = py + 8 + Math.ceil(nM / poolCols) * sp;   // where the tall side's content ends
      for (let i = 0; i < nM; i++) { const inK = L.keys.includes(i), a = up >= 2 ? (inK ? 1 : .25) : faint ? .45 : 1; g1 += dot(m + 18 + (i % poolCols) * sp, py + 8 + Math.floor(i / poolCols) * sp, pr, up >= 2 && inK ? FIN : GREY, a); }
      // atoms
      const ay = py + 8 + poolRows * sp + (narrow ? 14 : 40), acol = Math.max(10, Math.floor((lw - 30) / ca)), arow = (n0) => Math.ceil(n0 / acol);
      if (up >= 1) {
        const rowOf = (arr, y1, col, label, layer) => { let o = S.text(K, m + 14, y1 - 6, label, {px: narrow ? 10.5 : 12, w: 750, c: 'var(--ink)'}) + `<rect x="${m + 14 + label.length * (narrow ? 5.6 : 6.6) + 6}" y="${y1 - 15}" width="8" height="8" rx="2.4" fill="${col}"/>` + S.text(K, m + 14 + label.length * (narrow ? 5.6 : 6.6) + 18, y1 - 6.5, layer, {px: 10, w: 500, c: 'var(--muted)'});
          [...arr].sort((a, b) => a - b).forEach((mi, j) => { const inK = up >= 2 && L.keys.includes(mi); o += dot(m + 20 + (j % acol) * ca, y1 + 6 + Math.floor(j / acol) * ca, cr, col, up >= 2 && !inK ? .3 : 1, inK ? 'var(--ink)' : null); }); return o; };
        const A = L.mi && H.A.keys.map(k => L.mi[k]), B = H.B.keys.map(k => L.mi[k]);
        g2 += rowOf(A, ay, FIN, 'Age band = 65+', `Finance · ${A.length}`);
        const by2 = ay + 18 + arow(A.length) * ca + (narrow ? 12 : 26);
        cEnd = by2 + 18 + Math.ceil(H.B.keys.length / acol) * ca;
        g2 += rowOf(B, by2, CARE, narrow ? 'Heart failure' : 'Diagnosis = I50.9 heart failure', `Care · ${B.length}`);
        if (up >= 2) {
          const ky = by2 + 18 + arow(B.length) * ca + (narrow ? 8 : 30), kc = Math.min(L.keys.length, narrow ? 12 : 8), ks = narrow ? 10 : 14, kw = kc * ks + 16, kh = Math.ceil(L.keys.length / kc) * ks + 12, kx = m + 14 + (narrow ? 0 : 20);
          cEnd = ky + kh;
          g3 += S.text(K, kx, ky - 6, `Key set: ${opText}`, {px: narrow ? 10.5 : 12, w: 750, c: 'var(--ink)'});
          g3 += `<rect x="${kx}" y="${ky}" width="${kw}" height="${kh}" rx="7" fill="none" stroke="${FIN}" stroke-width="2" stroke-dasharray="7 4"/>` + L.keys.map((mi, j) => dot(kx + 10 + (j % kc) * ks, ky + 11 + Math.floor(j / kc) * ks, narrow ? 3.2 : 4.6, FIN, 1, 'var(--ink)')).join('');
          g3 += S.text(K, kx + kw + 10, ky + 18, `${L.keys.length}`, {px: 20, w: 750, c: 'var(--ink)'}) + S.text(K, kx + kw + 10, ky + 34, 'member keys', {px: 10.5, w: 500, c: 'var(--muted)'});
          g3 = `<g>${g3}</g>`;
        }
      }
      // the star
      // the tall side's box grows to hold its content (an OR key set of 58 keys is several rows), and the star sits below it
      const leftBox = narrow ? Math.max(230, cEnd + 14 - y0) : Math.max(leftH, cEnd + 14 - y0);
      g1 = zone(m, y0, lw, leftBox, 'Tall side · attribute index') + g1;
      const sy0 = narrow ? y0 + leftBox + 14 : y0, sh = narrow ? 496 : leftBox;
      if (narrow) { H0 = sy0 + sh + 8; el.style.height = H0 + 'px'; } else { const hb = el.__h0 || (el.__h0 = H00); el.style.height = Math.max(hb, y0 + leftBox + 8) + 'px'; }
      if (up >= 2) g4 += zone(rx0, sy0, rw, sh, 'Star · dimension and facts');
      const fsp = narrow ? 3 : 5, fcols = Math.floor((rw - 28) / fsp), fr = narrow ? 1.1 : 1.9;
      const gridY = sy0 + 34, mmRows = Math.ceil(H.mm.length / fcols), ceRows = Math.ceil(H.ce.length / fcols);
      const lit = (a, ok) => up < 3 ? .85 : a ? (up >= 4 && guard && !ok ? .16 : 1) : .07;
      const inKs = new Set(L.keys);
      if (up >= 3) {
        g4 += S.text(K, rx0 + 14, gridY - 8, `member_month · ${int(H.mm.length)} rows`, {px: 11.5, w: 750, c: 'var(--ink)'}) + (up >= 3 ? S.text(K, rx0 + 14 + 24 + 6.4 * `member_month · ${int(H.mm.length)} rows`.length * (narrow ? .9 : 1), gridY - 8, `${int(L.keepM.length)} kept`, {px: 11.5, w: 750, c: FIN}) : '');
        H.mm.forEach((x, i) => { const k = inKs.has(x[0]); g4 += dot(rx0 + 16 + (i % fcols) * fsp, gridY + Math.floor(i / fcols) * fsp, fr, up >= 3 && k ? (up >= 4 && guard && !x[2] ? '#b9b9c8' : KEEP) : GREY, lit(k, x[2])); });
        const cy = gridY + mmRows * fsp + (narrow ? 22 : 34);
        g4 += S.text(K, rx0 + 14, cy - 8, `claim_event · ${int(H.ce.length)} claim events`, {px: 11.5, w: 750, c: 'var(--ink)'}) + (up >= 3 ? S.text(K, rx0 + 14 + 24 + 6.4 * `claim_event · ${int(H.ce.length)} claim events`.length * (narrow ? .9 : 1), cy - 8, `${int(L.keepC.length)} kept`, {px: 11.5, w: 750, c: FIN}) : '');
        H.ce.forEach((x, i) => { const k = inKs.has(x[0]); g4 += dot(rx0 + 16 + (i % fcols) * fsp, cy + Math.floor(i / fcols) * fsp, fr, up >= 3 && k ? (up >= 4 && guard && !x[3] ? '#b9b9c8' : KEEP) : GREY, lit(k, x[3])); });
        if (up >= 5) {
          const by0 = cy + ceRows * fsp + (narrow ? 30 : 34), bottom = sy0 + sh - (narrow ? 26 : 30), maxH = Math.max(40, bottom - by0 - (narrow ? 34 : 40));
          const list = byPayer ? pays : ['all'], bw = Math.min(narrow ? 70 : 120, (rw - 40) / list.length - 10), gap = (rw - 28 - bw * list.length) / list.length, top = Math.max(1, ...list.map(pm));
          g5 += S.text(K, rx0 + 14, by0 - 8, narrow ? 'PMPM = paid per member month' : `PMPM = total paid per member month${guard ? ' · mature months' : ' · all months'}${byPayer ? ' · by payer' : ''}`, {px: narrow ? 10.5 : 11.5, w: 750, c: 'var(--ink)'});
          list.forEach((p, i) => {
            const x = rx0 + 14 + gap / 2 + i * (bw + gap), v = pm(p), h = v / top * maxH, d = p === 'all' ? L.all : L.by[p], col = p === 'all' ? FIN : K.PCOL[p] || FIN, nm = p === 'all' ? 'Everyone' : (narrow ? (K.PNAME[p] || H.payers[p]) : H.payers[p]);
            if (d.mm) g5 += `<rect x="${x.toFixed(1)}" y="${(bottom - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" rx="5" fill="${col}" opacity=".9"/>` + S.text(K, x + bw / 2, bottom - h - (narrow ? 20 : 26), `${usd(v)} PMPM`, {px: narrow ? 10.5 : 12.5, w: 750, c: 'var(--ink)', a: 'middle'}) + S.text(K, x + bw / 2, bottom - h - (narrow ? 8 : 12), `${int(d.mm)} mm · ${int(d.claims)} claims`, {px: narrow ? 9 : 10.5, w: 500, c: 'var(--muted)', a: 'middle'});
            else g5 += S.text(K, x + bw / 2, bottom - 8, 'no members in the set', {px: narrow ? 9.5 : 11, w: 650, c: 'var(--muted)', a: 'middle'});
            g5 += S.text(K, x + bw / 2, bottom + 14, nm, {px: narrow ? 9.5 : 11.5, w: 650, c: 'var(--ink2)', a: 'middle'});
          });
          g5 += `<line x1="${rx0 + 14}" x2="${rx0 + rw - 14}" y1="${bottom}" y2="${bottom}" stroke="var(--line)"/>`;
        }
      }
      s += `<g>${g1}</g><g class="h2">${g2}</g><g class="h3">${g3}</g><g class="h4">${g4}</g><g class="h5">${g5}</g>`;
      K.mount(svg, s);
      svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', `The hybrid layer, run up to ${r.run.upto}. ${caption}.`);
      apply(svg);
    });
    function apply(svg) { [['.h2', .2], ['.h3', .4], ['.h4', .6], ['.h5', .85]].forEach(([c, at]) => { const g = svg.querySelector(c); if (g) g.setAttribute('opacity', S.clamp((prog - at) / .12)); }); }
    const play = () => { if (cancel) cancel(); cancel = S.animate(3200, p => { prog = p; apply(svg); }, () => { prog = 1; apply(svg); }); };
    S.replayButton(el, K, play);
    const sig = r.run.upto, was = S.last[this.id]; S.last[this.id] = sig;
    if (!S.reduced(K) && was !== sig) play();
  },
});
