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
