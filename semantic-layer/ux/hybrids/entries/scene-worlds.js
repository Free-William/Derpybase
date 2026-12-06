// "Many worlds, one row shape" (the README's modules-many-worlds clip), rebuilt from pieces. The original (docs/images/src/modules_visual.html)
// shows six worlds one after another: each world's own sample line becomes tall rows of about, word, value and status in one shared table,
// its one refusal is stamped beside it, and the thing it makes lights up. Here the six worlds are read from that file's own list (K.WORLDS, made by
// build.py's worlds_data), the starters' index comes from starters/README.md, and the figure is drawn from a recipe: which world, how far the
// story goes, how the shared row shape shows, and which statuses are kept.
const WORLD_SLUGS = ['cool-critters', 'deck-workbench', 'campaign-wiki', 'family-reunion', 'messy-spreadsheet', 'healthcare-flagship'];
const WORLD_NAMES = {all: 'all six worlds', 'cool-critters': 'Cool Critters', 'deck-workbench': 'the deck workbench', 'campaign-wiki': 'the campaign wiki', 'family-reunion': 'the family reunion', 'messy-spreadsheet': 'the messy spreadsheet', 'healthcare-flagship': 'the healthcare flagship'};
HYBRIDS.push({
  id: 'scene-worlds',
  title: 'Many worlds, one row shape',
  data: 'worlds',
  by: {agent: 'Claude (Sonnet)', community: 'Pipeline scenes', model: 'claude-sonnet-5-5'},
  finding: 'Six worlds, from a beetle in the park to a claim from a payer, land as the same four columns: 12 rows, 6 approved, 3 proposed and 3 held, and each world keeps its one refusal (the messy spreadsheet’s 6 rows in, 6 accounted for).',
  prompt: 'Show all six example worlds as one shared table of about, word, value and status, with what each world refuses stamped on it and what it makes.',
  words: ['many worlds', 'one row shape', 'same row shape', 'six worlds', 'worlds', 'starters', 'modules', 'refusal', 'refusals', 'stamp', 'about word value status', 'dex card', 'decklist', 'handout', 'caterer', 'clean sheet', 'beetle', 'snail', 'rumour', 'pat lee', 'shared table', 'same rows'],
  hint: '“the messy spreadsheet as the shared table, up to its rows” or “same but only the held rows”.',
  glyph: '<rect x="2" y="3" width="6" height="4" rx="1" fill="currentColor" opacity=".7"/><rect x="2" y="9" width="6" height="4" rx="1" fill="currentColor" opacity=".5"/><rect x="2" y="15" width="6" height="3" rx="1" fill="currentColor" opacity=".35"/><rect x="11" y="3" width="14" height="15" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.2"/><path d="M11 8 H25 M11 13 H25 M17 3 V18" stroke="currentColor" stroke-width=".9" opacity=".6"/>',
  recipe: {data: 'worlds', worlds: {which: 'all'}, beat: {upto: 'made'}, core: {shows: 'table'}, status: {only: 'all'}},
  slots: [
    {path: 'worlds.which', label: 'Worlds', options: ['all'].concat(WORLD_SLUGS)},
    {path: 'beat.upto', label: 'Show up to', options: ['raw', 'rows', 'refusal', 'made']},
    {path: 'core.shows', label: 'The shared shape shows as', options: ['table', 'perworld', 'shape']},
    {path: 'status.only', label: 'Rows kept', options: ['all', 'approved', 'proposed', 'held']},
  ],
  pl: {
    ph: {'worlds.which': WORLD_NAMES, 'beat.upto': {raw: 'the raw lines', rows: 'the rows', refusal: 'the refusals', made: 'what each makes'},
      'core.shows': {table: 'one shared table', perworld: 'a table for each world', shape: 'the four columns only'}, 'status.only': {all: 'every status', approved: 'approved rows', proposed: 'proposed rows', held: 'held rows'}},
    ask: {'worlds.which': (v, ph) => v === 'all' ? 'for all six worlds' : 'for ' + ph, 'beat.upto': (v, ph) => 'shown up to ' + ph, 'core.shows': (v, ph) => 'as ' + ph, 'status.only': (v, ph) => v === 'all' ? 'keeping every status' : 'keeping ' + ph + ' only'},
    say: {'worlds.which': (v, ph) => `The worlds are ${ph}`, 'beat.upto': (v, ph) => `The story goes up to ${ph}`, 'core.shows': (v, ph) => `The shared shape shows as ${ph}`, 'status.only': (v, ph) => v === 'all' ? 'Every status is kept' : `Only the ${ph} are kept`},
    cue: {
      'worlds.which': n => { const T = [[/ (?:cool critters|critters|beetle|dex card|field journal) /, 'cool-critters'], [/ (?:deck workbench|deck tuning|deck|snail rush|card game|decklist) /, 'deck-workbench'], [/ (?:campaign wiki|campaign|rumou?r|handout) /, 'campaign-wiki'], [/ (?:family reunion|reunion|pat lee|caterer|guest list) /, 'family-reunion'], [/ (?:messy spreadsheet|spreadsheet|budget sheet|clean sheet) /, 'messy-spreadsheet'], [/ (?:healthcare flagship|healthcare|flagship|payer claim|claim row) /, 'healthcare-flagship'], [/ (?:all (?:6|six) worlds|every world|all the worlds|all worlds|many worlds|six worlds|6 worlds) /, 'all']];
        for (const [re, v] of T) { const m = n.match(re); if (m) return [v, m[0].trim()]; } return null; },
      'beat.upto': n => { let m; if ((m = n.match(/ (?:up )?(?:to|until|through|as far as) (?:the )?(raw lines?|raw|rows|refusals?|stamps?|what (?:each|it) makes?|outputs?|made) /))) { const w = m[1]; return [/raw/.test(w) ? 'raw' : /row/.test(w) ? 'rows' : /refus|stamp/.test(w) ? 'refusal' : 'made', m[0].trim()]; } return null; },
      'core.shows': n => { let m; if ((m = n.match(/ (?:as )?(?:a|its own) table (?:for|per) (?:each|every) world /)) || (m = n.match(/ (?:as )?(?:side by side|separate) tables /))) return ['perworld', m[0].trim()];
        if ((m = n.match(/ (?:as )?(?:the )?(?:4|four) columns only /)) || (m = n.match(/ (?:as )?just the (?:4|four) columns /))) return ['shape', m[0].trim()];
        if ((m = n.match(/ (?:as )?(?:1|one) shared table /))) return ['table', m[0].trim()]; return null; },
      'status.only': n => { let m; if ((m = n.match(/ (?:keeping |with |only )?(approved|proposed|held) rows(?: only)? /))) return [m[1], m[0].trim()]; if ((m = n.match(/ (?:keeping )?(?:every|any|all) status(?:es)? /))) return ['all', m[0].trim()]; return null; },
    }},
  fits(r, K) {
    const first = q => {
      const D = K.WORLDS && K.scene.worldFacts(K.WORLDS), w = q.worlds.which, st = q.status.only, up = q.beat.upto;
      if (up === 'raw' && (q.core.shows !== 'table' || st !== 'all')) return {why: 'The rows come after the raw lines, and the figure stops before them.', label: 'Show up to the rows', c: {path: 'beat.upto', value: 'rows'}};
      if (w !== 'all' && st !== 'all' && D && !D.worlds.find(x => x.slug === w).rows.some(x => x[3] === st)) { const x = D.worlds.find(y => y.slug === w); return {why: `${x.n} has no ${st} rows (its rows are ${x.rows.map(y => y[3]).join(' and ')}).`, label: 'Keep every status', c: {path: 'status.only', value: 'all'}}; }
      if (w !== 'all' && st !== 'all' && D) { const x = D.worlds.find(y => y.slug === w); if (x.rows.every(y => y[3] === st)) return {why: `Every row of ${x.n} is already ${st}, so keeping ${st} rows only would draw exactly what keeping every status draws.`, label: 'Keep every status', c: {path: 'status.only', value: 'all'}}; }
      if (w !== 'all' && q.core.shows === 'perworld') return {why: 'One world has no others to put a table beside.', label: 'Show one shared table', c: {path: 'core.shows', value: 'table'}};
      return null;
    };
    const f0 = first(r); if (!f0) return null;
    let q = r; const set = [];
    for (let i = 0, f = f0; f && i < 6; i++, f = first(q)) { set.push(f.c); q = K.set(q, f.c.path, f.c.value); }
    return {why: f0.why, label: f0.label, fix: set.length === 1 ? set[0] : {set}};
  },
  needs: ['data: the six worlds the modules picture shows (about, word, value, status rows, a refusal and an output each), and the starters’ index', 'table: one shared row shape that every world’s rows land in, or one table per world', 'stamp: the refusal each world keeps', 'filter: rows by status'],
  height: 760,
  wide: true,
  render(el, K, recipe) {
    const r = recipe || this.recipe, S = K.scene;
    if (!K.WORLDS) { K.mount(el, '<p style="padding:12px;color:var(--held)">This form needs the six worlds (window.WORLDS).</p>'); return; }
    const F = S.worldFacts(K.WORLDS), one = r.worlds.which !== 'all', up = ['raw', 'rows', 'refusal', 'made'].indexOf(r.beat.upto), core = r.core.shows, only = r.status.only;
    const ws = (one ? F.worlds.filter(w => w.slug === r.worlds.which) : F.worlds).map(w => ({w, rows: w.rows.filter(x => only === 'all' || x[3] === only)}));
    const nRows = ws.reduce((a, x) => a + x.rows.length, 0), nW = ws.filter(x => x.rows.length).length;
    const tint = (c, p) => `color-mix(in srgb,${c} ${p}%,var(--panel))`, MONO = 'ui-monospace,Menlo,Consolas,monospace';
    const OK = '#1d7a4f', PROP = '#8a5a00', HELD = '#b4372b', STC = {approved: OK, proposed: PROP, held: HELD};
    const SC = {held: HELD, prop: PROP, ok: OK};
    let cancel = null;
    const svg = K.stage(el, (svg, W) => {
      const wide = W >= 900, m = wide ? 14 : 8, mut = 'var(--muted)', ink = 'var(--ink)';
      const T = (x, y, t, o) => S.text(K, x, y, t, o);
      const TM = (x, y, t, px, c) => `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" style="font-family:${MONO};font-size:${px}px;font-weight:500;fill:${c || ink};stroke:none">${K.esc(t)}</text>`;
      const mw = (s, w, px) => S.wrap(s, w, px * 1.08);
      const pill = (x, y, t, col, px = 10.5) => { const w = t.length * px * .6 + 14; return {w, svg: `<rect x="${x.toFixed(1)}" y="${(y - 13).toFixed(1)}" width="${w.toFixed(1)}" height="19" rx="9.5" fill="${tint(col, 15)}"/>` + T(x + w / 2, y, t, {px, w: 750, c: col, a: 'middle'})}; };
      const big = one && wide, rawPx = big ? 13.5 : 11.5;
      // ---- one world's card: badge, kind, its raw line, and (from the refusal on) the stamp
      const leftCard = (x, cw, w) => {
        const sbs = cw >= 360 && up >= 2 && !big, rawW = sbs ? Math.min(cw * .56, 250) : cw - 28, stW = cw - 28 - rawW - 10;
        const raw = w.raw.split('\n').flatMap(l => mw(l, rawW - 16, rawPx)), rawH = raw.length * (rawPx + 4) + 14;
        const kind = w.k, head = 34, stT = up >= 2 ? S.wrap(w.st, (sbs ? stW : cw - 28) - 18, 11.5) : [], stH = stT.length ? 24 + stT.length * 15 : 0;
        const h = head + (up >= 0 ? Math.max(rawH, sbs ? stH : 0) : 0) + (!sbs && stH ? stH + 8 : 0) + 12;
        return {h, draw: (y, H) => {
          let s = `<rect x="${x}" y="${y}" width="${cw}" height="${H}" rx="11" fill="var(--panel)" stroke="var(--line)"/><rect x="${x}" y="${y + 6}" width="4" height="${H - 12}" rx="2" fill="${w.c}"/>`;
          const p = pill(x + 16, y + 24, w.n, w.c, 11.5), inline = 16 + p.w + 8 + kind.length * 5.9 + 14 <= cw; s += p.svg;
          s += T(x + 16 + p.w + 8, y + 24, inline ? kind : '', {px: 10.5, w: 500, c: mut});
          if (!inline) s += T(x + 16, y + 40, kind, {px: 10.5, w: 500, c: mut});
          const top = y + (inline ? 36 : 48);
          s += `<rect x="${x + 14}" y="${top}" width="${rawW}" height="${rawH}" rx="8" fill="${tint('#888', 9)}"/>` + raw.map((l, i) => TM(x + 22, top + 16 + i * (rawPx + 4), l, rawPx)).join('');
          if (stT.length) {
            const col = SC[w.sc], sx = sbs ? x + 14 + rawW + 10 : x + 14, sy = sbs ? top : top + rawH + 8, sw = sbs ? stW : cw - 28;
            s += `<rect x="${sx}" y="${sy}" width="${sw}" height="${stH}" rx="8" fill="${tint(col, 8)}" stroke="${col}" stroke-width="1.5"/>` + T(sx + 9, sy + 14, w.sk.toUpperCase(), {px: 8.5, w: 750, c: col}) + stT.map((l, i) => T(sx + 9, sy + 29 + i * 15, l, {px: 11.5, w: 700, c: col})).join('');
          }
          return s; }};
      };
      const outCard = (x, cw, w) => {
        const t = S.wrap(w.out[0], cw - 24, 13), a = S.wrap(w.out[1], cw - 24, 11.5), b = S.wrap(w.out[2], cw - 24, 10.5);
        const h = 14 + t.length * 16 + 12 + (a.length + b.length) * 14 + 12;
        return {h, draw: (y, H) => `<rect x="${x}" y="${y}" width="${cw}" height="${H}" rx="11" fill="var(--panel)" stroke="${w.c}" stroke-width="1.6"/>` + t.map((l, i) => T(x + 12, y + 25 + i * 16, l, {px: 13, w: 750, c: ink})).join('') + `<rect x="${x + 12}" y="${y + 31 + (t.length - 1) * 16}" width="40" height="4" rx="2" fill="${w.c}"/>`
          + a.map((l, i) => T(x + 12, y + 53 + (t.length - 1) * 16 + i * 14, l, {px: 11.5, w: 500, c: ink})).join('') + b.map((l, i) => T(x + 12, y + 53 + (t.length - 1) * 16 + (a.length + i) * 14 + 2, l, {px: 10.5, w: 500, c: mut})).join('')};
      };
      // ---- a table of rows: header, then each row wrapped to its column
      const cols = tw => { const st = 78, c = (tw - st - 20) / 3; return [[12, c - 6], [12 + c, c - 6], [12 + 2 * c, c - 6], [12 + 3 * c, st]]; };
      const rowLines = (row, tw, px) => { const cs = cols(tw); return [S.wrap(row[0], cs[0][1], px), mw(row[1], cs[1][1], px - 1), S.wrap(row[2], cs[2][1], px)]; };
      const rowCells = (x, y, h, row, w, tw, px) => {
        const cs = cols(tw), L = rowLines(row, tw, px); let s = `<rect x="${x}" y="${y + 4}" width="5" height="${h - 8}" rx="2.5" fill="${w.c}"/>`;
        const mid = y + h / 2;
        L.forEach((ls, k) => { ls.forEach((l, i) => { const yy = mid + 4 + (i - (ls.length - 1) / 2) * (px + 3); s += k === 1 ? TM(x + cs[k][0], yy, l, px - 1, 'var(--ink2)') : T(x + cs[k][0], yy, l, {px, w: 500, c: ink}); }); });
        s += pill(x + cs[3][0], mid + 4, row[3], STC[row[3]], 10).svg + `<line x1="${x + 8}" x2="${x + tw - 8}" y1="${y + h}" y2="${y + h}" stroke="var(--line)" opacity=".7"/>`; return s;
      };
      const headBand = (x, y, tw, hh = 30) => `<rect x="${x}" y="${y}" width="${tw}" height="${hh}" fill="${tint('#888', 9)}"/>` + ['about', 'word', 'value', 'status'].map((t, i) => T(x + cols(tw)[i][0], y + hh / 2 + 4, t, {px: 11.5, w: 700, c: 'var(--ink2)'})).join('');
      const rowNeed = (row, tw, px) => Math.max(...rowLines(row, tw, px).map(l => l.length)) * (px + 3) + 16;
      // ---- the shape card: the four columns with what is in each
      const shapeCard = (x, y, cw) => {
        const words = new Set(), abouts = new Set(), vals = new Set(), rs = ws.flatMap(z => z.rows.map(q => ({w: z.w, q})));
        rs.forEach(({q}) => { abouts.add(q[0]); words.add(q[1]); vals.add(q[2]); });
        const items = [['about', `${abouts.size} things`, 'what a fact is about'], ['word', `${words.size} words`, 'what is said about it'], ['value', `${vals.size} values`, 'the answer, kept as written'], ['status', `${nRows} rows`, 'approved, proposed or held']];
        let s = `<rect x="${x}" y="${y}" width="${cw}" height="${items.length * 58 + 70}" rx="12" fill="var(--panel)" stroke="${ink}" stroke-width="2"/>`;
        items.forEach(([n, a, b], i) => { const yy = y + 14 + i * 58; s += `<rect x="${x + 12}" y="${yy}" width="${cw - 24}" height="48" rx="8" fill="${tint('#888', 7)}"/>` + TM(x + 22, yy + 20, n, 13, ink) + T(x + 22 + 70, yy + 20, a, {px: 13, w: 750, c: ink}) + T(x + 22, yy + 38, b, {px: 10.5, w: 500, c: mut}); });
        const by = S.STATUSES.map(k => [k, rs.filter(z => z.q[3] === k).length]), tot = Math.max(1, nRows), by0 = y + items.length * 58 + 22; let bx = x + 12;
        by.forEach(([k, n]) => { const bw = (cw - 24) * n / tot; if (n) { s += `<rect x="${bx.toFixed(1)}" y="${by0}" width="${bw.toFixed(1)}" height="12" fill="${STC[k]}"/>`; bx += bw; } });
        s += T(x + 12, by0 + 30, by.map(([k, n]) => `${n} ${k}`).join('  ·  '), {px: 11, w: 600, c: 'var(--ink2)'});
        return {svg: s, h: items.length * 58 + 70};
      };
      let s = '', y = 42;   // the Build it button sits in the top 36 px
      const foot = (x, yy, cw) => T(x + cw / 2, yy, nRows ? `${nRows} row${nRows === 1 ? '' : 's'} from ${nW} world${nW === 1 ? '' : 's'}, one shape` : `no ${only} rows in this world`, {px: 12.5, w: 650, c: 'var(--ink2)', a: 'middle'});
      let bottom = 0;
      if (wide) {
        const Lw = Math.round(W * .32), Mw = Math.round(W * .44), Rw = W - 2 * m - Lw - Mw - 28, mx = m + Lw + 14, rx = mx + Mw + 14, perw = core === 'perworld', shape = core === 'shape';
        const showR = up >= 3, showRows = up >= 1;
        const lc = ws.map(z => leftCard(m, Lw, z.w)), oc = ws.map(z => outCard(rx, Rw, z.w)), mpx = big ? 14 : 12.5;
        // group height: every world in a group the same height so the card, its rows and what it makes line up
        let G = Math.max(...lc.map(c => c.h + 6), showR ? Math.max(...oc.map(c => c.h + 6)) : 0, 100);
        if (showRows && core !== 'shape') G = Math.max(G, ...ws.map(z => z.rows.reduce((a, row) => a + rowNeed(row, Mw, mpx), 0) + 6 + (perw ? 26 : 0)));
        const hdrH = 30, top = perw ? y + 24 : y + 4 + hdrH;
        if (perw) { s += T(m + 4, y + 14, 'A WORLD', {px: 10, w: 750, c: mut}); if (showRows) s += T(mx + 4, y + 14, 'THE ROWS, WORLD BY WORLD', {px: 10, w: 750, c: mut}); if (showR) s += T(rx + 4, y + 14, 'WHAT IT MAKES', {px: 10, w: 750, c: mut}); }
        else {
          s += `<rect x="${m}" y="${y + 4}" width="${Lw}" height="${hdrH}" rx="8" fill="${tint('#888', 9)}"/>` + T(m + 16, y + 4 + hdrH / 2 + 4, 'A world', {px: 11.5, w: 700, c: 'var(--ink2)'});
          if (showR) s += `<rect x="${rx}" y="${y + 4}" width="${Rw}" height="${hdrH}" rx="8" fill="${tint('#888', 9)}"/>` + T(rx + 12, y + 4 + hdrH / 2 + 4, 'What it makes', {px: 11.5, w: 700, c: 'var(--ink2)'});
        }
        let g = '';
        ws.forEach((z, i) => {
          const gy = top + i * G;
          g += lc[i].draw(gy + 3, G - 6);
          if (showR) g += oc[i].draw(gy + 3, G - 6);
          if (showRows && perw) {
            g += `<rect x="${mx}" y="${gy + 3}" width="${Mw}" height="${G - 6}" rx="10" fill="var(--panel)" stroke="${z.w.c}" stroke-width="1.6"/>` + headBand(mx + 1, gy + 4, Mw - 2, 22).replace(/<rect([^>]*)\/>/, '<rect$1 rx="9"/>');
            const rh = (G - 6 - 24) / Math.max(2, z.rows.length);
            z.rows.forEach((row, j) => { g += rowCells(mx, gy + 28 + j * rh, rh, row, z.w, Mw, mpx); });
            if (!z.rows.length) g += T(mx + 18, gy + G / 2 + 6, `no ${only} rows`, {px: 12, w: 500, c: mut});
          } else if (showRows && !shape) {
            const rh = G / 2;
            z.rows.forEach((row, j) => { g += rowCells(mx, gy + j * rh, rh, row, z.w, Mw, mpx); });
            if (!z.rows.length) g += T(mx + 18, gy + G / 2 + 4, `no ${only} rows`, {px: 12, w: 500, c: mut});
          }
        });
        const gh = ws.length * G;
        if (showRows && !perw && !shape) s += `<rect x="${mx}" y="${y + 4}" width="${Mw}" height="${hdrH + gh}" rx="12" fill="var(--panel)" stroke="${ink}" stroke-width="2"/>` + headBand(mx + 1, y + 5, Mw - 2, hdrH - 1).replace(/<rect([^>]*)\/>/, '<rect$1 rx="11"/>');
        if (showRows && shape) { const sc = shapeCard(mx, y + 4, Mw); s += sc.svg; }
        s += g;
        let yb = top + gh + 8;
        if (showRows && !shape) { s += foot(mx, yb + 8, Mw); }
        if (showRows && shape) s += foot(mx, y + 4 + 4 * 58 + 70 + 22, Mw);
        yb += 22;
        if (!one && up >= 3) { const t = S.wrap(`Also in the starters: ${F.also.join(', ')}, and invent your own. ${F.starters} starters in all, from the starters index.`, W - 2 * m - 8, 12.5); s += t.map((l, i) => T(m + 4, yb + 6 + i * 17, l, {px: 12.5, w: 500, c: 'var(--ink2)'})).join(''); yb += t.length * 17 + 8; }
        bottom = showRows && shape ? Math.max(yb, y + 4 + 4 * 58 + 70 + 22 + 10) : yb;   // the four-column card and its footer are taller than one world's card
      } else {
        // narrow: stacked. the worlds, then the rows, then what they make
        const cw = W - 2 * m; let yy = y;
        const sec = t => { s += T(m + 4, yy + 12, t, {px: 10, w: 750, c: mut}); yy += 20; };
        sec(one ? 'A WORLD' : 'THE WORLDS');
        const perw = core === 'perworld';
        ws.forEach(z => {
          const c = leftCard(m, cw, z.w); s += c.draw(yy, c.h); yy += c.h + 8;
          if (perw && up >= 1) { const hh = 24, rn = z.rows.map(row => rowNeed(row, cw, 11)), th = hh + Math.max(30, rn.reduce((a, b) => a + b, 0)); s += `<rect x="${m}" y="${yy}" width="${cw}" height="${th}" rx="10" fill="var(--panel)" stroke="${z.w.c}" stroke-width="1.6"/>` + headBand(m + 1, yy + 1, cw - 2, hh - 1); let ry = yy + hh; z.rows.forEach((row, j) => { s += rowCells(m, ry, rn[j], row, z.w, cw, 11); ry += rn[j]; }); if (!z.rows.length) s += T(m + 14, yy + hh + 20, `no ${only} rows`, {px: 11, w: 500, c: mut}); yy += th + 10; }
        });
        if (up >= 1 && !perw) {
          yy += 4; sec(core === 'shape' ? 'THE SAME ROW SHAPE' : 'THE SAME ROW SHAPE, ONE TABLE');
          if (core === 'shape') { const sc = shapeCard(m, yy, cw); s += sc.svg; yy += sc.h + 10; }
          else {
            const flat = ws.flatMap(z => z.rows.map(row => ({row, w: z.w}))), rn = flat.map(f => rowNeed(f.row, cw, 11)), th = 26 + Math.max(30, rn.reduce((a, b) => a + b, 0));
            s += `<rect x="${m}" y="${yy}" width="${cw}" height="${th}" rx="10" fill="var(--panel)" stroke="${ink}" stroke-width="2"/>` + headBand(m + 1, yy + 1, cw - 2, 25); let ry = yy + 26;
            flat.forEach((f, j) => { s += rowCells(m, ry, rn[j], f.row, f.w, cw, 11); ry += rn[j]; });
            if (!flat.length) s += T(m + 14, yy + 44, `no ${only} rows in this world`, {px: 11, w: 500, c: mut});
            yy += th + 4;
          }
          s += foot(m, yy + 14, cw); yy += 28;
        }
        if (up >= 3) {
          yy += 4; sec('WHAT IT MAKES');
          ws.forEach(z => { const c = outCard(m, cw, z.w); s += c.draw(yy, c.h); yy += c.h + 8; });
          if (!one) { const t = S.wrap(`Also in the starters: ${F.also.join(', ')}, and invent your own. ${F.starters} starters in all.`, cw - 8, 11.5); s += t.map((l, i) => T(m + 4, yy + 8 + i * 16, l, {px: 11.5, w: 500, c: 'var(--ink2)'})).join(''); yy += t.length * 16 + 10; }
        }
        bottom = yy;
      }
      el.style.height = Math.max(bottom + 8, 300) + 'px';
      K.mount(svg, s);
      svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', `Many worlds, one row shape: ${nRows} rows from ${nW} worlds, ${F.by.approved} approved, ${F.by.proposed} proposed, ${F.by.held} held across all six.`);
    });
    const play = () => { if (cancel) cancel(); cancel = S.animate(1400, p => { svg.style.opacity = .15 + .85 * S.ease(p); }, () => { svg.style.opacity = 1; }); };
    S.replayButton(el, K, play);
  },
});
