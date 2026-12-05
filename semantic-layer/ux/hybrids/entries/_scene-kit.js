// Shared helpers for the two scene forms (scene-tower, scene-hourglass). This file draws nothing and pushes no form.
// The scene forms draw from pipeline.json (K.PIPE, set by build.py as window.PIPE), not from rows.json.
// Every count comes out of S.facts(K.PIPE), the same way tall_table_bridge.py and architecture_bridge.py read it.
(function () {
  const S = HK.scene = {};
  const int = n => Math.round(n).toLocaleString('en-US');
  S.int = int;
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  S.COL = {BB: '#0072B2', EC: '#D08C00', HW: '#009E73', ALL: '#CC79A7'};
  S.NAME = {BB: 'Bluebonnet', EC: 'East Calder', HW: 'Heronwood', ALL: 'Shared lists'};
  S.OK = '#1d7a4f'; S.HELD = '#b4372b'; S.IND = '#4b3fd1'; S.TIME = '#5d6b82'; S.MUTE = '#9a98a4';
  const FATE = {admitted: ['Admitted', S.OK], unchanged: ['Repeat of a known fact', '#8f8f9c'], held: ['Held for a person', S.HELD], refused: ['Refused (file sent back)', '#CC79A7']};
  const ORIGIN = {claims: ['Claim files', '#56B4E9'], eligibility: ['Eligibility files', '#E69F00'], reference: ['Member list', '#CC79A7'], dictionary: ['The dictionary', '#4b3fd1']};

  const memo = new WeakMap();
  // Everything the scenes show, from the pipeline.json shape (the whole file works too: only these fields are read).
  S.facts = function (P) {
    if (memo.has(P)) return memo.get(P);
    const log = P.log, out = new Map();
    for (const [b, , fate, n] of P.outcomes) { const o = out.get(b) || {admitted: 0, unchanged: 0, held: 0, refused: 0}; o[fate] += n; out.set(b, o); }
    const batches = log.map(l => {
      const o = Object.assign({admitted: 0, unchanged: 0, held: 0, refused: 0}, out.get(l.batch));
      if (!l.ok) o.refused = l.rows;                                   // a refused unit: its rows reached intake but left no outcome
      return {batch: l.batch, src: l.src, kind: l.kind, ok: l.ok, month: MON[+l.at.slice(5, 7) - 1] + ' ' + l.at.slice(0, 4), at: l.at.slice(0, 10), fate: o, rows: o.admitted + o.unchanged + o.held + o.refused};
    });
    const sum = k => batches.reduce((a, b) => a + b.fate[k], 0), loaded = new Set(P.intake_batches);
    const files = P.files.filter(f => loaded.has(f.batch));
    const F = {batches, files: files.length, filesRows: files.reduce((a, f) => a + f.rows, 0),
      intake: batches.reduce((a, b) => a + b.rows, 0), tall: P.generated.store_rows,
      admitted: sum('admitted'), unchanged: sum('unchanged'), held: sum('held'), refused: sum('refused'),
      holdsGate: P.holds.length, holdsIntake: P.pre_holds.length,
      dictKeys: P.terms.length, wiki: P.wiki.length, nBatches: P.intake_batches.length,
      dictRows: log.filter(l => l.kind === 'dictionary').reduce((a, l) => a + l.admitted, 0),
      columns: new Set(files.flatMap(f => f.cols)).size,
      known: P.cutoffs.map(c => ({id: c.cutoff_id, asOf: c.as_of_utc.slice(0, 10), claims: Object.values(P.known[c.cutoff_id]).reduce((a, b) => a + b, 0)})),
      payers: ['BB', 'EC', 'HW', 'ALL'].map(code => { const fs = files.filter(f => f.src === code); return {code, name: code === 'ALL' ? 'Member list' : P.payers[code].replace(/ (Mutual|Medicaid|Advantage)$/, ''), files: fs.length, rows: fs.reduce((a, f) => a + f.rows, 0)}; }),
      arch: P.arch || null};
    F.sourceCount = F.payers.length;
    memo.set(P, F); return F;
  };

  // ------------------------------------------------------------ tags: how rows are coloured
  S.TAGS = ['none', 'source', 'origin', 'time', 'approval'];
  S.tagLabel = {none: 'nothing', source: 'source', origin: 'kind of file', time: 'date learned', approval: 'gate result'};
  // the value of a tag for one run of rows (a batch and a gate result)
  const valueOf = (tag, b, fate) => tag === 'source' ? b.src : tag === 'origin' ? b.kind : tag === 'time' ? b.month : tag === 'approval' ? fate : 'all';
  // The rows in arrival order as runs [{k, n}] for a tag, and the key: [{k, label, color, n}].
  // stage 'table' keeps only the admitted rows (the tall table); intake keeps every row.
  S.runs = function (F, tag, table) {
    const runs = [], months = [...new Set(F.batches.map(b => b.month))];
    for (const b of F.batches) for (const fate of ['admitted', 'unchanged', 'held', 'refused']) {
      const n = b.fate[fate]; if (!n || (table && fate !== 'admitted')) continue;
      const k = valueOf(tag, b, fate), last = runs[runs.length - 1];
      if (last && last.k === k) last.n += n; else runs.push({k, n});
    }
    const meta = k => {
      if (tag === 'source') return [S.NAME[k], S.COL[k]];
      if (tag === 'origin') return ORIGIN[k];
      if (tag === 'approval') return FATE[k];
      if (tag === 'time') { const i = months.indexOf(k), t = months.length > 1 ? i / (months.length - 1) : 0; return [k, `hsl(${262 - t * 18},${50 + t * 12}%,${80 - t * 46}%)`]; }
      return ['Rows', S.MUTE];
    };
    const key = [];
    for (const r of runs) { let e = key.find(x => x.k === r.k); if (!e) { const [label, color] = meta(r.k); key.push(e = {k: r.k, label, color, n: 0}); } e.n += r.n; }
    if (tag === 'time') key.sort((a, b) => months.indexOf(a.k) - months.indexOf(b.k));
    return {runs, key, total: runs.reduce((a, r) => a + r.n, 0)};
  };
  // cut the runs into cells of `per` rows; each cell takes the colour of the run that fills most of it
  S.cells = function (R, per) {
    const cells = []; let ri = 0, used = 0;
    for (let at = 0; at < R.total; at += per) {
      const take = Math.min(per, R.total - at), tally = new Map(); let need = take;
      while (need > 0 && ri < R.runs.length) {
        const room = R.runs[ri].n - used, n = Math.min(room, need);
        tally.set(R.runs[ri].k, (tally.get(R.runs[ri].k) || 0) + n); need -= n; used += n;
        if (used >= R.runs[ri].n) { ri++; used = 0; }
      }
      let best = null, bn = -1; for (const [k, n] of tally) if (n > bn) { best = k; bn = n; }
      cells.push({k: best, n: take});
    }
    return cells;
  };
  // every row as one cell of a fine mosaic filling w x h: returns the rects (merged runs, one line at a time)
  S.mosaic = function (R, x0, y0, w, h, colorOf) {
    const n = R.total, cell = Math.sqrt(w * h / n), cols = Math.max(1, Math.floor(w / cell)), lines = Math.ceil(n / cols), lh = h / lines, cw = w / cols;
    let s = '', at = 0;
    for (const r of R.runs) {
      const col = colorOf(r.k); let a = at; const b = at + r.n;
      while (a < b) {
        const line = Math.floor(a / cols), c0 = a % cols, take = Math.min(b - a, cols - c0);
        s += `<rect x="${(x0 + c0 * cw).toFixed(2)}" y="${(y0 + line * lh).toFixed(2)}" width="${(take * cw + .3).toFixed(2)}" height="${(lh + .3).toFixed(2)}" fill="${col}"/>`;
        a += take;
      }
      at = b;
    }
    return {svg: s, lines, cols};
  };
  // a grid of unit cells filling w x h, as many columns as give the squarest cells: [{x, y, s, cell}]
  S.grid = function (cells, x0, y0, w, h, minS) {
    const n = cells.length; let size = Math.sqrt(w * h / n), cols = Math.max(1, Math.floor(w / size));
    while (Math.ceil(n / cols) * (w / cols) > h && cols < n) cols++;
    const cw = w / cols, lines = Math.ceil(n / cols), ch = Math.min(cw * 1.25, h / lines);
    return cells.map((c, i) => ({x: x0 + (i % cols) * cw, y: y0 + h - (Math.floor(i / cols) + 1) * ch, w: cw, h: ch, cell: c}));
  };


  // ------------------------------------------------------------ the hybrid-layer clips' rows (K.HD = record/hybrid-data.js)
  S.TALL_ATTRS = ['payer', 'plan', 'age_band', 'heart_failure'];
  S.usdc = c => '$' + Math.round(c / 100).toLocaleString('en-US');   // the clips' dollars: cents, rounded
  // the tall rows of the five sample members, and what each member's facts add up to: all of it read from the arrays
  S.starFacts = function (H) {
    if (memo.has(H)) return memo.get(H);
    const mi = Object.fromEntries(H.members.map((k, i) => [k, i]));
    const members = H.sample.map(k => {
      const val = {}; H.tall.filter(t => t.k === k).forEach(t => { val[t.a] = t.v; });
      const ce = H.ce.filter(c => c[0] === mi[k]);
      return {k, val, months: H.mm.filter(m => m[0] === mi[k]).length, claims: ce.length, paid: ce.reduce((a, c) => a + c[2], 0)};
    });
    const sum = f => members.reduce((a, m) => a + m[f], 0);
    const F = {members, nTall: H.tall.length, months: sum('months'), claims: sum('claims'), paid: sum('paid'), cutoff: H.cutoff, asOf: H.as_of.slice(0, 10), revision: H.revision, payers: H.payers};
    // a month with no claims at all would not make a row in a month-by-claim join; every pairing is what one table holding both would repeat
    F.pairs = members.reduce((a, m) => a + m.months * m.claims, 0);
    memo.set(H, F); return F;
  };
  // the key set for an operator, and the star facts it lights, from the member sets and the two fact arrays
  const lmemo = new WeakMap();
  S.OPS = {and: 'AND', or: 'OR', a_not_b: 'AND NOT'};
  S.layerFacts = function (H, op, guard) {
    const key = op + '|' + guard; if (!lmemo.has(H)) lmemo.set(H, {}); const c = lmemo.get(H);
    if (c[key]) return c[key];
    const mi = Object.fromEntries(H.members.map((k, i) => [k, i])), A = new Set(H.A.keys.map(k => mi[k])), B = new Set(H.B.keys.map(k => mi[k]));
    const inK = m => op === 'and' ? A.has(m) && B.has(m) : op === 'or' ? A.has(m) || B.has(m) : op === 'a_not_b' ? A.has(m) && !B.has(m) : B.has(m) && !A.has(m);
    const Ks = H.members.map((_, i) => i).filter(inK), ks = new Set(Ks);
    const keepM = H.mm.filter(m => ks.has(m[0])), keepC = H.ce.filter(x => ks.has(x[0]));
    const okM = keepM.filter(m => m[2]), okC = keepC.filter(x => x[3]), useM = guard ? okM : keepM, useC = guard ? okC : keepC;
    const by = {}; Object.keys(H.payers).filter(p => p !== 'RF').forEach(p => { const m = useM.filter(x => x[1] === p), x = useC.filter(y => y[1] === p); by[p] = {mm: m.length, claims: x.length, paid: x.reduce((a, y) => a + y[2], 0)}; });
    const all = {mm: useM.length, claims: useC.length, paid: useC.reduce((a, y) => a + y[2], 0)};
    return c[key] = {A, B, keys: Ks, keepM, keepC, nIncM: keepM.length - okM.length, nIncC: keepC.length - okC.length, by, all, mi};
  };

  // ------------------------------------------------------------ the five-row sample (K.TWO = starters/two-meanings.md)
  // The two definitions as code, read from rows R1 and R2: Sales counts a last order from its window start to the report date;
  // Support counts a contract not ended by the report date, and a blank counts only as R2 declares.
  const MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];
  const iso = (d, m, y) => `${y}-${String(MONTHS.indexOf(m.toLowerCase()) + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
  S.twoFacts = function (T) {
    if (memo.has(T)) return memo.get(T);
    const row = id => T.store.find(r => r.id === id), R1 = row('R1'), R2 = row('R2'), R3 = row('R3'), R14 = row('R14');
    const m = R1.value.match(/from (\d+) (\w+) (\d{4})/), report = R3.value;
    const sales = {id: 'R1', from: iso(m[1], m[2], m[3]), text: R1.value, owner: R1.source};
    const support = {id: 'R2', blank: /blank contract_end means no recorded contract/.test(R2.value) ? 'none' : 'unknown', text: R2.value, owner: R2.source};
    const customers = T.customers.map(c => {
      const key = 'cust:' + c.name.split(/[ &]/)[0].toLowerCase(), mine = T.store.filter(r => r.thing === key);
      const out = {name: c.name, key, short: c.name.split(/[ &]/)[0], last_order: c.last_order, contract_end: c.contract_end, rows: {}};
      for (const r of mine) out.rows[r.attr] = r.id;
      out.sales = c.last_order >= sales.from && c.last_order <= report;
      out.support = c.contract_end ? c.contract_end >= report : false;   // a blank: no recorded contract (R2), so it does not qualify
      out.blank = !c.contract_end; return out;
    });
    const F = {report, sales, support, customers, store: T.store, decision: R14,
      total: {sales: customers.filter(c => c.sales).length, support: customers.filter(c => c.support).length},
      differ: customers.filter(c => c.sales !== c.support).map(c => c.name)};
    memo.set(T, F); return F;
  };

  // ------------------------------------------------------------ the modules picture's six worlds (K.WORLDS, from build.py's worlds_data)
  S.STATUSES = ['approved', 'proposed', 'held'];
  S.worldFacts = function (D) {
    if (memo.has(D)) return memo.get(D);
    const worlds = D.worlds, rows = worlds.flatMap(w => w.rows.map(r => ({w: w.slug, about: r[0], word: r[1], value: r[2], status: r[3]})));
    const by = Object.fromEntries(S.STATUSES.map(s => [s, rows.filter(r => r.status === s).length]));
    const idx = D.index.filter(x => !/^Healthcare flagship|^Invent your own/.test(x.name));
    const F = {worlds, rows, by, nRows: rows.length, nWorlds: worlds.length, starters: idx.length, also: D.also, sampleRows: D.sample_rows, claim: D.claim,
      shapes: new Set(worlds.flatMap(w => w.rows.map(r => r.length))).size};
    memo.set(D, F); return F;
  };

  // ------------------------------------------------------------ small drawing helpers
  const esc = K => K.esc;
  S.text = (K, x, y, s, o = {}) => `<text x="${(+x).toFixed(1)}" y="${(+y).toFixed(1)}" text-anchor="${o.a || 'start'}" style="font-size:${o.px || 12}px;font-weight:${o.w || 600};fill:${o.c || 'var(--ink2)'};stroke:none${o.op != null ? ';opacity:' + o.op : ''}">${K.esc(s)}</text>`;
  // greedy wrap by character width, for labels in a narrow box
  S.wrap = (s, w, px) => { const per = Math.max(4, Math.floor(w / (px * .56))), out = []; let line = ''; for (const word of String(s).split(' ')) { if ((line + ' ' + word).trim().length > per && line) { out.push(line); line = word; } else line = (line + ' ' + word).trim(); } if (line) out.push(line); return out; };
  S.reduced = K => !!K.reduced || (typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches);
  // A "Build it" button over a drawing: replays the stacking from empty. Mounted with createElement, never innerHTML.
  S.replayButton = function (el, K, play) {
    if (S.reduced(K)) return null;
    const b = document.createElement('button'); b.type = 'button'; b.textContent = '▶ Build it';
    b.setAttribute('aria-label', 'Replay: build the picture from empty');
    b.style.cssText = 'position:absolute;top:8px;right:8px;z-index:2;border:1px solid var(--line);background:var(--panel);color:var(--accent);border-radius:8px;padding:4px 10px;font:600 12.5px/1.2 inherit;font-family:inherit;cursor:pointer';
    b.addEventListener('click', () => play());
    el.appendChild(b); return b;
  };
  // run an animation 0..1 over ms; calls step(p) each frame, and returns a cancel function
  S.animate = function (ms, step, done) {
    let raf = 0, t0 = 0, dead = false;
    const f = now => { if (dead) return; if (!t0) t0 = now; const p = Math.min(1, (now - t0) / ms); step(p); if (p < 1) raf = requestAnimationFrame(f); else if (done) done(); };
    step(0); raf = requestAnimationFrame(f);
    return () => { dead = true; cancelAnimationFrame(raf); };
  };
  S.ease = t => t < .5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
  S.clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  S.last = {};   // per form: the recipe pieces of the last drawing, so a piece change that only recolours doesn't replay the build
})();
