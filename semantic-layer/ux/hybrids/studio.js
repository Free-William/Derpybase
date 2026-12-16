// HStudio: a workbench that builds any v2 hybrid from Studio-style snap pieces, or from a typed prompt that drives
// those same pieces. Mountable from any page that has loaded kit.js (HK), plan.js (HPlan) and the entries, and
// styled by tab.css (everything scoped under .hstudio, colours from Studio's CSS variables).
//
// HStudio.mount(root, {K, hybrids, start, plan}) -> api
//   K        the initialised kit (HK.init(rows))
//   hybrids  the entries (HYBRIDS); an entry without slots shows "pieces coming" and no board
//   start    the id of the form to open first (default: the first entry with pieces)
//   plan     optional: replaces HPlan.plan. It may be async, with the same return shape {form, recipe, steps, why}.
// api: select(id), set(path, value), recipe(), form(), ask(text) -> Promise, showHow() -> Promise, undo(), el
//
// The rules it keeps, from Studio's snap board: a refusal leaves the board exactly as it was and offers the fix as
// one button; every move works from the keyboard; a live region says what changed; a replay builds the view piece by
// piece in front of you and ends on exactly the recipe it shows.
(function (root) {
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const J = JSON.stringify, clone = o => JSON.parse(J(o)), same = (a, b) => J(a) === J(b);
  const reduced = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  const STEP_MS = 110, FLY_MS = 140;   // with the flight, about 250 ms a step
  // a refusal's fix is one change, {path, value}, or several, {set: [{path, value}, ...], label?}: always read it as a list
  const fixList = fix => !fix ? [] : Array.isArray(fix.set) ? fix.set.filter(x => x && x.path) : fix.path ? [{path: fix.path, value: fix.value}] : [];

  // ---------------------------------------------------------------- sentences, one per form
  // Clauses are split by '|'. A clause names at most one piece as {path} (or {path:plain} for the bare noun).
  // A clause whose piece the entry doesn't have is dropped; a piece no clause names is added at the end with its label.
  const SENTENCES = {
    'opus-scatter-net': 'Show {nodes.by}| linked by {links.via}| at least {links.min} in common|, placed by {place.x} across| and {place.y} up|, drawn as {draw.mark}',
    'rivet-knockout': 'Knock out one of the {nodes.by}| in a web linked by {links.via}| at least {links.min} in common|, sized by {size}|, with a chart of {with.0.of}| by {with.0.by} under it',
    'bramble-payer-exit': 'Link the {links.from:plain}| to the {links.to:plain} they pay|, measured by {links.of}|, take out {remove.upto} first|, from {window.from} on|, drawn as {draw.mark}',
    'bramble-hub-fragility': 'Show {nodes.by}| linked by {links.via}| at least {links.min} in common|, then take out {remove.upto}| by {remove.by}|, sized by {size}|, drawn as {draw.mark}',
    'ember-er-handoff': 'Start from {window.after}|, watch the next {window.days}|, and show which {links.to:plain} saw them next|, drawn as {draw.mark}',
    'ember-patient-threads': 'Give each of the {nodes.by:plain} a row|, in columns by {place.x}|, drawn as {draw.mark}|, with arcs between rows sharing at least {links.min}| {links.via:plain}',
    'opus-bars-open': 'Show bars of {with.0.of}| by {with.0.by}| that open into {nodes.by}| linked by {links.via}| at least {links.min} in common|, from {window.from} on|, drawn as {draw.mark}',
    'skye-corona': 'Put {nodes.by} around a circle| as bars of {draw.of}| stacked by {draw.stack}|, with chords for {links.via}| at least {links.min} in common|, dots sized by {size}',
    'skye-loom': 'Lay out {nodes.by} as lanes|, follow {links.via:plain} from one to the next| with at least {links.min} threads between a pair|, draw {draw.ticks}|, side bars of {with.1.of}|, from {window.from} on',
    'scene-tower': 'Stack up to {stage.upto}| coloured by {tag.by}|, showing {scale.per}|, drawn as {scene.as}',
    'scene-hourglass': 'Draw the hourglass: {layers.show}|, its width showing {width.by}|, the gate showing {gate.show}|, running {orient.is}',
    'scene-star': 'Fold the tall rows up to {fold.upto}|, centred on {centre.fact}|, with {split.out} split out|, joined as {shape.as}',
    'scene-hybrid': 'Run the hybrid layer up to {run.upto}|, combining 65+ and heart failure with {keys.op}|, with the maturity guard {guard.is}|, PMPM by {view.by}',
    'scene-same-total': 'Show the two counts up to {figure.upto}|, for {measures.show}|, with customers {layout.is}|, drilling into {drill.cell}',
    'scene-reshape': 'Run {direction.is}|, one row per {grain.is}|, with columns {cols.set}|, {asof.is}|, with {motion.is}',
    'scene-forest': 'Show the slices up to {story.upto}|, each tree showing {sprigs.show}|, spaced by {axis.as}|, later steps finding {later.which}',
    'scene-worlds': 'Show {worlds.which}| up to {beat.upto}|, with the shared shape as {core.shows}|, keeping {status.only}',
    'wick-code-twins': 'Show {nodes.by}| linked by {links.via}| at least {links.min} in common|, sized by {size}|, bars of {with.0.of} beside them|, stray spellings {nodes.merge}',
  };
  function sentenceOf(h) {
    const slots = h.slots || [], has = p => slots.some(s => s.path === p), used = new Set(), out = [];
    const tpl = SENTENCES[h.id] || 'Show {nodes.by}| linked by {links.via}';
    for (const clause of tpl.split('|')) {
      const m = clause.match(/\{([\w.]+)(?::(\w+))?\}/);
      if (m && !has(m[1])) continue;
      if (m) { used.add(m[1]); out.push({text: clause.slice(0, m.index)}, {path: m[1], mod: m[2] || ''}, {text: clause.slice(m.index + m[0].length)}); }
      else out.push({text: clause});
    }
    for (const s of slots) if (!used.has(s.path)) out.push({text: (out.length ? ', ' : '') + s.label.toLowerCase() + ' '}, {path: s.path, mod: ''});
    if (out.length && out[0].text != null) out[0].text = out[0].text.replace(/^[,\s]+/, '').replace(/^./, c => c.toUpperCase());
    out.push({text: '.'});
    // adjacent words join into one run, so a comma or the full stop sits against the word before it
    const merged = [];
    for (const t of out) { if (!t.path && !t.text) continue; const last = merged[merged.length - 1]; if (!t.path && last && !last.path) last.text += t.text; else merged.push({...t}); }
    merged.forEach(t => { if (!t.path) t.text = t.text.replace(/\s+/g, ' ').replace(/\s+([,.])/g, '$1'); });
    return merged.filter(t => t.path || t.text.trim());
  }

  // ---------------------------------------------------------------- piece shapes: the same tooth path as SnapKit
  const cup = x => `M${x},0 V3 Q${x},8 ${x + 5},8 H${x + 9} Q${x + 14},8 ${x + 14},3 V0`;
  const TEETH = {provider: [0], practice: [0, 1], specialty: [1], dx: [2], chapter: [2, 3], payer: [3], member: [0, 3], month: [1, 2], kind: [1, 3],
    paid: [0], patients: [1], claims: [2], avg: [0, 2], links: [3], held: [1, 3]};
  const kindOf = (v, K) => K.KEYS[v] ? 'dim' : K.MEAS[v] ? 'meas' : 'plain';
  function teeth(v, K, clash) {
    const kind = kindOf(v, K), t = TEETH[v]; if (kind === 'plain' || !t) return '';
    const parts = [0, 1, 2, 3].map(i => t.includes(i) ? `<path class="${kind === 'meas' ? 't need' : 's reach'}${clash ? ' clash' : ''}"${window.SnapKit ? SnapKit.tooth(2 + i * 18, {slot: i, role: kind === 'meas' ? 'tab' : 'socket'}) : ` d="${cup(2 + i * 18)}"`}/>` : '').join('');
    return `<svg class="hs-teeth" viewBox="0 0 74 9" width="74" height="9" aria-hidden="true" focusable="false">${parts}</svg>`;
  }
  const HUE = {dim: 'var(--accent, #4b3fd1)', meas: '#009E73', plain: '#9c9ca8'};
  // a tiny picture of each form for the picker, read off its recipe
  function glyph(h) {
    if (h.glyph) return h.glyph;
    const r = h.recipe || {}, pl = r.place || {}, w = (r.with || [])[0] || {}, c = 'currentColor';
    if (pl.layout === 'radial') return `<circle cx="14" cy="10" r="7" fill="none" stroke="${c}" stroke-width="1.4"/><path d="M9 6 Q14 11 19 6 M9 14 Q14 9 18 15" fill="none" stroke="${c}" stroke-width="1" opacity=".7"/>`;
    if (pl.layout === 'lanes') return [4, 9, 14].map(y => `<line x1="3" x2="25" y1="${y}" y2="${y}" stroke="${c}" stroke-width="1.2"/>`).join('') + `<path d="M8 4 C10 9 12 9 13 14 M17 4 C19 9 20 9 22 9" fill="none" stroke="${c}" opacity=".7"/>`;
    if (pl.layout === 'bipartite') return [5, 15].map(y => `<circle cx="5" cy="${y}" r="2.6" fill="${c}"/>`).join('') + [3, 8, 13, 17].map(y => `<circle cx="23" cy="${y}" r="1.8" fill="${c}"/>`).join('') + `<path d="M7 5 L21 3 M7 5 L21 8 M7 15 L21 13 M7 15 L21 17 M7 5 L21 13" stroke="${c}" stroke-width=".8" opacity=".7"/>`;
    if ((r.draw || {}).mark === 'unit') return [0, 1, 2].map(row => [0, 1, 2, 3, 4].slice(0, 5 - row).map(i => `<circle cx="${5 + i * 4.5}" cy="${4 + row * 6}" r="1.6" fill="${c}"/>`).join('')).join('');
    if (pl.x && pl.x !== 'forces' && pl.x !== 'team') return `<path d="M3 2 V18 H26" fill="none" stroke="${c}" stroke-width="1" opacity=".6"/><path d="M8 14 L13 9 L20 6 M13 9 L18 13" stroke="${c}" stroke-width=".8" opacity=".6"/>` + [[8, 14], [13, 9], [20, 6], [18, 13]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="2.2" fill="${c}"/>`).join('');
    if (w.chart === 'bars' || w.chart === 'waterfall' || w.chart === 'lorenz') return [[3, 9], [8, 5], [13, 11], [18, 7]].map(([x, hh]) => `<rect x="${x}" y="${18 - hh}" width="3.5" height="${hh}" fill="${c}" opacity=".55"/>`).join('') + `<circle cx="23" cy="5" r="2.2" fill="${c}"/><circle cx="19" cy="3" r="1.4" fill="${c}"/><line x1="19" y1="3" x2="23" y2="5" stroke="${c}"/>`;
    return `<path d="M6 6 L14 10 L22 5 M14 10 L10 16 M14 10 L21 15" stroke="${c}" stroke-width="1" opacity=".7"/>` + [[6, 6, 2], [14, 10, 3], [22, 5, 2], [10, 16, 1.8], [21, 15, 2.2]].map(([x, y, rr]) => `<circle cx="${x}" cy="${y}" r="${rr}" fill="${c}"/>`).join('');
  }

  // ---------------------------------------------------------------- mount
  function mount(rootEl, opts) {
    const K = opts.K, list = (opts.hybrids || root.HYBRIDS || []).slice();
    const P = root.HPlan, phrase = (v, path, mod) => P ? P.phrase(v, mod ? mod : path, K) : String(v);
    if (!list.length) throw new Error('HStudio.mount needs at least one hybrid.');
    const first = list.find(h => h.id === opts.start) || list.find(h => h.slots && h.slots.length) || list[0];
    const S = {h: first, recipe: clone(first.recipe), history: [], busy: false, stop: false, skip: false, ghost: new Set(), uid: 'hs' + Math.random().toString(36).slice(2, 8)};
    const u = S.uid;
    rootEl.classList.add('hstudio');
    K.mount(rootEl, `
      <div class="hs-forms" role="tablist" aria-label="Forms you can build">${list.map((h, i) => `<button type="button" role="tab" class="hs-tab" id="${u}-t${i}" data-form="${esc(h.id)}" aria-selected="false" tabindex="-1"><svg class="hs-glyph" viewBox="0 0 28 20" width="28" height="20" aria-hidden="true" focusable="false">${glyph(h)}</svg><span>${esc(h.title)}</span>${h.slots && h.slots.length ? '' : '<span class="hs-soon">pieces coming</span>'}</button>`).join('')}</div>
      <form class="hs-ask" autocomplete="off"><label class="hs-sr" for="${u}-q">Describe a view</label><span class="hs-askicon" aria-hidden="true">✦</span><input id="${u}-q" class="hs-q" type="text" placeholder="Describe a view…" aria-describedby="${u}-hint"><button type="submit" class="hs-btn hs-go">Build it</button><button type="button" class="hs-btn hs-how" title="Rebuild the view below piece by piece, in front of you. You end with the same view.">▶ Show me how</button></form>
      <p class="hs-hint" id="${u}-hint"><span class="hs-ht"></span></p>
      <section class="hs-board" role="tabpanel" aria-labelledby="${u}-title">
        <div class="hs-head"><h3 class="hs-title" id="${u}-title"></h3><a class="hs-back" href="#" hidden>← Back to the card</a><span class="hs-tools"><button type="button" class="hs-btn hs-small hs-present" aria-pressed="false" title="Show the picture alone, as large as the window allows. Esc or this button comes back.">⤢ Present</button><button type="button" class="hs-btn hs-small hs-undo" disabled>Undo</button><button type="button" class="hs-btn hs-small hs-reset">Start over</button></span></div>
        <div class="hs-sentence" role="group" aria-label="Pieces"></div>
        <p class="hs-key" aria-hidden="true">Tabs under a piece are the facts it measures; notches on top are what it can group by.</p>
        <div class="hs-refuse" role="alert" hidden></div>
        <p class="hs-say" aria-hidden="true"></p>
      </section>
      <div class="hs-main">
        <div class="hs-draw" aria-label="Drawing"></div>
        <aside class="hs-side">
          <div class="hs-narr" aria-label="How it was built"><h4>How it was built</h4><ol class="hs-steps"></ol></div>
          <details class="hs-recipe"><summary>Recipe</summary><pre class="hs-json"></pre></details>
        </aside>
      </div>
      <div class="hs-sr hs-live" aria-live="polite"></div>`);
    const $ = s => rootEl.querySelector(s), $$ = s => [...rootEl.querySelectorAll(s)];
    const live = $('.hs-live'), sentence = $('.hs-sentence'), refuseEl = $('.hs-refuse'), drawEl = $('.hs-draw'), stepsEl = $('.hs-steps');
    const say = t => { live.textContent = ''; setTimeout(() => { live.textContent = t; }, 30); };
    const sleep = ms => new Promise(r => (S.skip || (S.busy && S.skip)) ? r() : setTimeout(r, reduced() ? Math.min(ms, 40) : ms));
    const slotOf = path => (S.h.slots || []).find(s => s.path === path);
    const fitsOf = r => S.h.fits ? S.h.fits(r, K) : null;
    // the parts that wait in chips and pop out (hybrids/tuck.csv): the forms, the tips, the key and the build notes
    const tk = root.TUCK ? root.TUCK.parts(rootEl, (opts.tuck || root.HTUCK || []).filter(r => r.scope === 'bench'), {say: t => say(t), buildBelow: '.hs-main'}) : null;
    // the look switch: the same parts, a very different way of waiting and coming out (tuck_looks.csv)
    if (tk && tk.looks.length > 1) {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'hs-btn hs-small hs-look';
      const paintLook = () => { const i = tk.looks.findIndex(l => l.look === tk.look().look), nx = tk.looks[(i + 1) % tk.looks.length]; b.innerHTML = `<span aria-hidden="true">${esc(nx.icon)}</span> ${esc(nx.title)}`; b.title = `Switch to ${nx.title}: ${nx.about}.`; b._nx = nx.look; };
      paintLook(); b.addEventListener('click', e => { e.stopPropagation(); tk.setLook(b._nx); paintLook(); });
      $('.hs-tools').append(b); S.paintLook = paintLook;
    }

    // Present: the picture alone, as large as the window allows (the forms, the sentence and the side notes step out of
    // the way), so a view built here can stand in for a hand-made explainer. Esc or the same button comes back.
    function present(on) {
      rootEl.classList.toggle('hs-presenting', !!on); if (!on) { drawEl.style.height = ''; drawEl.style.overflow = ''; } const b = $('.hs-present'); b.setAttribute('aria-pressed', !!on); b.textContent = on ? '⤡ Back to building' : '⤢ Present';
      if (on) rootEl.scrollIntoView({block: 'start'}); draw(); if (on) rootEl.scrollIntoView({block: 'start'}); say(on ? `${S.h.title}, presented. Escape comes back.` : 'Back to building.');
    }
    // ---------------------------------------------------------------- drawing
    function draw() {
      const h = S.h, d = document.createElement('div');
      d.className = 'hs-canvas'; d.style.height = (rootEl.classList.contains('hs-presenting') ? Math.max(+h.height || 420, Math.round(((root.innerHeight || 800) - 90))) : (+h.height || 420)) + 'px';
      drawEl.replaceChildren(d);
      try { h.render(d, K, clone(S.recipe)); }
      catch (e) { K.mount(d, `<div class="hs-err">This view failed to draw: ${esc(e && e.message || e)}</div>`); if (root.console) console.error(h.id, e); }
      $('.hs-json').textContent = J(S.recipe, null, 2);
      if (rootEl.classList.contains('hs-presenting')) fit(d);
    }
    // In Present the whole picture fits one screen, the way Groovy's lanes shrink to make room: a picture taller than
    // the window is drawn again wider and scaled down until it fits, so nothing waits below the fold.
    function fit(d) {
      // the bench is scrolled to its top first; inside Studio's Hybrids tab the header stays above it, so the room left is measured from where the canvas really sits
      const dt = drawEl.getBoundingClientRect().top, rt = rootEl.getBoundingClientRect().top;
      const room = Math.max(240, (root.innerHeight || 800) - Math.max(dt, dt - rt) - 16), W = drawEl.clientWidth;
      // how tall the picture really is: the lowest edge of anything drawn, which can run past the canvas's own box
      const tall = () => { const t = d.getBoundingClientRect().top; let m = 0; d.querySelectorAll('*').forEach(e => { const r = e.getBoundingClientRect(); if (r.height && r.bottom - t > m) m = r.bottom - t; }); [...d.querySelectorAll('*')].forEach(e => { if (e.scrollHeight > e.clientHeight + 2 && getComputedStyle(e).overflowY !== 'visible') m = Math.max(m, e.getBoundingClientRect().top - t + e.scrollHeight); }); return Math.ceil(m); };
      let H = tall(); if (H <= room + 1) return;
      // the largest scale at which the picture, drawn that much wider, fits the window (a wider picture is shorter)
      const at = k => { d.style.width = Math.round(W / k) + 'px'; d.style.height = Math.round(room / k) + 'px';
        d.replaceChildren(); try { S.h.render(d, K, clone(S.recipe)); } catch (e) {} return tall() * k <= room + 1; };
      let k = .4;
      for (let t = .95; t > .4; t -= .05) if (at(t)) { k = t; break; }
      if (k === .4) at(k);
      d.style.transformOrigin = '0 0'; d.style.transform = `scale(${k})`;
      drawEl.style.height = Math.ceil(d.offsetHeight * k) + 'px'; drawEl.style.overflow = 'hidden';
    }

    // ---------------------------------------------------------------- the sentence of pieces
    function renderSentence(fresh, clashes) {
      closeMenu();
      const h = S.h;
      $('.hs-title').textContent = h.title;
      { let ex = ''; const sl = (h.slots || []).find(x => x.path === 'links.via') || (h.slots || [])[0];
        if (sl && P && P.askFor) { const alt = sl.options.find(o => !same(o, K.get(h.recipe, sl.path))); if (alt != null) ex = ` or “same but ${P.askFor(sl, alt, K)}”`; }
        $('.hs-hint .hs-ht').textContent = h.hint ? `Try ${h.hint} Planned in the page from your words, with no language model.` : `Try “doctors linked by shared diagnoses, claims against paid”${ex}. Planned in the page from your words, with no language model.`; }
      $$('.hs-tab').forEach(t => { const on = t.dataset.form === h.id; t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1;
      });
      if (!h.slots || !h.slots.length) {
        K.mount(sentence, `<p class="hs-coming"><b>Pieces for this form are coming.</b> Its drawing below is the gallery’s view. A prompt can still open it.</p>`);
        $('.hs-undo').disabled = true; $('.hs-reset').disabled = true;
        return;
      }
      const parts = [];
      // one span per word so the sentence wraps like text; a bare comma or full stop stays glued to the piece before it
      sentenceOf(h).forEach(t => {
        if (!t.path) { for (const w of t.text.trim().split(/\s+/)) {
          if (/^[,.]+$/.test(w) && parts.length && parts[parts.length - 1].startsWith('<button')) parts[parts.length - 1] = `<span class="hs-pair">${parts[parts.length - 1]}<span class="hs-word hs-punct">${esc(w)}</span></span>`;
          else parts.push(`<span class="hs-word">${esc(w)}</span>`); } return; }
        parts.push(chip(t));
      });
      function chip(t) {
        const s = slotOf(t.path), v = K.get(S.recipe, t.path), ghost = S.ghost.has(t.path), kind = kindOf(v, K), cl = (clashes || []).includes(t.path);
        const label = ghost ? s.label : phrase(v, t.path, t.mod);
        return `<button type="button" class="hs-piece${ghost ? ' hs-ghost' : ''}${fresh && fresh.includes(t.path) ? ' hs-snapin' : ''}${cl ? ' hs-clash' : ''}" data-path="${esc(t.path)}" data-kind="${kind}" aria-haspopup="listbox" aria-expanded="false" aria-label="${esc(s.label)}: ${esc(ghost ? 'empty' : label)}. Enter changes it." title="${esc(s.label)}"><span class="hs-cb" style="background:${HUE[kind]}"></span><span class="hs-pv">${esc(label)}</span><span class="hs-caret" aria-hidden="true">▾</span>${ghost ? '' : teeth(v, K, cl)}</button>`;
      }
      K.mount(sentence, parts.join(''));
      $('.hs-undo').disabled = !S.history.length || S.busy; $('.hs-reset').disabled = S.busy || same(S.recipe, h.recipe);
    }

    // ---------------------------------------------------------------- moves: change a piece, refuse, fix, undo
    function push() { S.history.push(clone(S.recipe)); if (S.history.length > 60) S.history.shift(); }
    function setPiece(path, value, o = {}) {
      const s = slotOf(path); if (!s) return {ok: false, why: `This form has no ${path} piece.`};
      const fl = fixList(o.fix);
      let r = K.set(S.recipe, path, value); for (const x of fl) r = K.set(r, x.path, x.value);
      const f = fitsOf(r);
      if (f && !o.force) { refuse(path, value, f); return {ok: false, why: f.why, fix: f.fix}; }
      if (!o.quiet) push();
      const before = S.recipe; S.recipe = r; hideRefusal();
      renderSentence([path].concat(fl.map(x => x.path)));
      if (!same(before, r) && !f) draw();
      feel('snap', sentence.querySelector(`.hs-piece[data-path="${cssq(path)}"]`));
      if (!o.quiet) say(`${s.label} is now ${phrase(value, path)}${fl.filter(x => x.path !== path).map(x => `, and ${(slotOf(x.path) || {label: x.path}).label} is ${phrase(x.value, x.path)}`).join('')}. The drawing is updated.`);
      if (!o.keepFocus && !S.busy) { const c = sentence.querySelector(`.hs-piece[data-path="${cssq(path)}"]`); c && c.focus(); }
      if (opts.onChange) opts.onChange({form: S.h.id, recipe: clone(S.recipe)});
      return {ok: true};
    }
    // Studio's feel rows (game-feel thread): a sound cue when the person has sound on; silent otherwise or outside Studio.
    const feel = (cue, el) => { try { root.FEEL && FEEL.play && FEEL.play(cue, {el}); } catch (e) {} };
    const cssq = s => (root.CSS && CSS.escape) ? CSS.escape(s) : s.replace(/"/g, '\\"');
    // plain words for one change, for a fix button: "put paid across", "move links up", "set linked by to shared patients"
    function changeWords(path, value, first) {
      const ph = phrase(value, path), sl = slotOf(path) || {label: path};
      if (path === 'place.x') return `${first ? 'put' : 'move'} ${ph} across`;
      if (path === 'place.y') return `${first ? 'put' : 'move'} ${ph} up`;
      return `set ${sl.label.toLowerCase()} to ${ph}`;
    }
    // what the fix does to the board as it stands: the changes that really differ, in order
    function realFix(path, value, f) {
      const fl = fixList(f.fix); if (!fl.length) return null;
      let r = K.set(S.recipe, path, value); for (const x of fl) r = K.set(r, x.path, x.value);
      if (same(r, S.recipe) || fitsOf(r)) return null;           // a fix that changes nothing, or still doesn't fit, is not offered
      return {list: fl, label: f.label || (fl.length === 1 && fl[0].path === path ? `Use ${phrase(fl[0].value, path)} instead` : cap([{path, value: (fl.find(x => x.path === path) || {value}).value}].concat(fl.filter(x => x.path !== path)).map((x, i) => changeWords(x.path, x.value, i === 0)).join(' and ')))};
    }
    const cap = t => t.charAt(0).toUpperCase() + t.slice(1);
    function refuse(path, value, f) {
      const s = slotOf(path), rf = realFix(path, value, f), fixLabel = rf ? rf.label : '';
      K.mount(refuseEl, `<b>${esc(s.label)}: ${esc(phrase(value, path))} won’t fit.</b><p>${esc(f.why)}</p><div class="hs-acts">${rf ? `<button type="button" class="hs-btn hs-fix">${esc(fixLabel)}</button>` : ''}<button type="button" class="hs-btn hs-leave">${rf ? 'Leave it' : 'Got it'}</button></div>`);
      refuseEl.hidden = false; feel('refuse', refuseEl);
      refuseEl._fix = rf ? {path, value, list: rf.list} : null; refuseEl._from = path;
      renderSentence(null, [path].concat(rf ? rf.list.map(x => x.path) : []));
      refuseEl.hidden = false;
      const b = refuseEl.querySelector('button'); b && !S.busy && b.focus();
      say(`${s.label} ${phrase(value, path)} won’t fit. ${f.why}${rf ? ' ' + fixLabel + ' is one button away.' : ''}`);
    }
    function hideRefusal() { refuseEl.hidden = true; refuseEl._fix = null; $$('.hs-piece.hs-clash').forEach(c => c.classList.remove('hs-clash')); }
    refuseEl.addEventListener('click', e => {
      if (e.target.closest('.hs-fix') && refuseEl._fix) { const {path, value, list} = refuseEl._fix; setPiece(path, value, {fix: {set: list}}); return; }
      if (e.target.closest('.hs-leave')) { const p = refuseEl._from; hideRefusal(); const c = sentence.querySelector(`.hs-piece[data-path="${cssq(p)}"]`); c && c.focus(); say('Left as it was.'); }
    });
    function undo() { if (S.busy || !S.history.length) return; S.recipe = S.history.pop(); hideRefusal(); renderSentence(); draw(); say('Undone.'); }
    function select(id, o = {}) {
      const h = list.find(x => x.id === id); if (!h) return false;
      S.h = h; S.recipe = clone(o.recipe || h.recipe); S.history = []; S.ghost = new Set(o.ghost ? (h.slots || []).map(s => s.path) : []);
      hideRefusal(); renderSentence(); draw();
      if (tk) { tk.label('forms', h.title); tk.pop('forms', false); }
      if (!o.quiet) say(`${h.title}. ${h.slots && h.slots.length ? h.slots.length + ' pieces.' : 'Pieces for this form are coming.'}`);
      if (opts.onChange) opts.onChange({form: h.id, recipe: clone(S.recipe)});
      return true;
    }

    // ---------------------------------------------------------------- a piece's options
    let menu = null;
    function openMenu(btn) {
      closeMenu(); if (S.busy) return;
      const path = btn.dataset.path, s = slotOf(path), cur = K.get(S.recipe, path);
      const items = s.options.map((o, i) => {
        const f = same(o, cur) ? null : fitsOf(K.set(S.recipe, path, o)), lab = phrase(o, path), dead = f && !realFix(path, o, f);
        return `<li role="option" tabindex="-1" id="${u}-o${i}" data-i="${i}" aria-selected="${same(o, cur)}"${dead ? ' aria-disabled="true"' : ''} class="${f ? 'hs-locked' : ''}${dead ? ' hs-nofix' : ''}" aria-label="${esc(lab)}${f ? '. Won’t fit as the board stands: ' + esc(f.why) : ''}"><span class="hs-ol">${esc(lab)}</span>${f ? `<span class="hs-lock" title="${esc(f.why)}">won’t fit</span>` : same(o, cur) ? '<span class="hs-tick" aria-hidden="true">✓</span>' : ''}</li>`;
      }).join('');
      menu = document.createElement('div'); menu.className = 'hs-menu';
      K.mount(menu, `<div class="hs-menuhd">${esc(s.label)}</div><ul role="listbox" aria-label="${esc(s.label)}">${items}</ul>`);
      $('.hs-board').appendChild(menu);
      const bb = $('.hs-board').getBoundingClientRect(), cb = btn.getBoundingClientRect();
      menu.style.top = (cb.bottom - bb.top + 12) + 'px';
      menu.style.left = Math.max(6, Math.min(cb.left - bb.left, bb.width - menu.offsetWidth - 6)) + 'px';
      btn.setAttribute('aria-expanded', 'true'); menu._btn = btn; menu._path = path;
      const sel = menu.querySelector('[aria-selected="true"]') || menu.querySelector('li'); sel && sel.focus();
    }
    function closeMenu(refocus) { if (!menu) return; const b = menu._btn; menu.remove(); menu = null; if (b && document.contains(b)) { b.setAttribute('aria-expanded', 'false'); refocus && b.focus(); } }
    function choose(li) {
      const path = menu._path, s = slotOf(path), o = s.options[+li.dataset.i], cur = K.get(S.recipe, path);
      closeMenu(true);
      if (same(o, cur)) { say(`${s.label} stays ${phrase(o, path)}.`); return; }
      const f = fitsOf(K.set(S.recipe, path, o));
      if (f && !realFix(path, o, f)) { say(`${phrase(o, path)} is not available here: ${f.why}`); return; }   // no useful fix: the option stays disabled with its reason
      setPiece(path, o);
    }
    rootEl.addEventListener('click', e => {
      if (menu && !menu.contains(e.target) && !e.target.closest('.hs-piece')) closeMenu();
      const li = e.target.closest('.hs-menu li'); if (li) { choose(li); return; }
      const pc = e.target.closest('.hs-piece'); if (pc) { if (menu && menu._btn === pc) closeMenu(true); else openMenu(pc); return; }
      const tab = e.target.closest('.hs-tab'); if (tab && !S.busy) { select(tab.dataset.form); backEl.hidden = true; return; }
      if (e.target.closest('.hs-present')) { present(!rootEl.classList.contains('hs-presenting')); return; }
      if (e.target.closest('.hs-undo')) { undo(); return; }
      if (e.target.closest('.hs-reset') && !S.busy) { push(); S.recipe = clone(S.h.recipe); hideRefusal(); renderSentence(); draw(); say(`${S.h.title} is back as it starts.`); return; }
      if (e.target.closest('.hs-how')) { S.busy ? (S.skip = true) : showHow(); return; }
      if (S.busy && e.target.closest('.hs-board,.hs-draw,.hs-side')) S.skip = true;
    });
    document.addEventListener('click', e => { if (menu && !rootEl.contains(e.target)) closeMenu(); });
    rootEl.addEventListener('keydown', e => {
      if (e.key === 'Escape' && S.busy) { S.skip = true; return; }
      if (e.key === 'Escape' && rootEl.classList.contains('hs-presenting')) { present(false); return; }
      if (menu && menu.contains(e.target)) {
        const lis = [...menu.querySelectorAll('li')], i = lis.indexOf(e.target);
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); lis[(i + (e.key === 'ArrowDown' ? 1 : -1) + lis.length) % lis.length].focus(); }
        else if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); lis[e.key === 'Home' ? 0 : lis.length - 1].focus(); }
        else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(e.target); }
        else if (e.key === 'Escape') { e.preventDefault(); closeMenu(true); }
        else if (e.key === 'Tab') closeMenu();
        return;
      }
      if (e.key === 'Escape' && !refuseEl.hidden) { const p = refuseEl._from; hideRefusal(); const c = sentence.querySelector(`.hs-piece[data-path="${cssq(p)}"]`); c && c.focus(); return; }
      const pc = e.target.closest && e.target.closest('.hs-piece');
      if (pc && (e.key === 'ArrowDown' || e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); openMenu(pc); return; }
      const tab = e.target.closest && e.target.closest('.hs-tab');
      if (tab && ['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(e.key)) {
        e.preventDefault(); const ts = $$('.hs-tab'), i = ts.indexOf(tab);
        const n = ts[e.key === 'Home' ? 0 : e.key === 'End' ? ts.length - 1 : (i + (e.key === 'ArrowRight' ? 1 : -1) + ts.length) % ts.length];
        n.focus(); if (!S.busy) select(n.dataset.form);
      }
    });

    // ---------------------------------------------------------------- prompts and replays
    function narrate(title, steps) {
      K.mount(stepsEl, '');
      $('.hs-narr h4').textContent = title;
      rootEl.classList.add('hs-narrating');
    }
    function addStep(st, i) {
      const li = document.createElement('li'); li.className = 'hs-now' + (st.op === 'note' ? ' hs-note' : '');
      K.mount(li, `<span class="hs-n">${st.op === 'note' ? 'i' : i + 1}</span><span>${esc(st.say)}</span>`);
      stepsEl.querySelectorAll('.hs-now').forEach(x => { x.classList.remove('hs-now'); x.classList.add('hs-done'); });
      stepsEl.appendChild(li); stepsEl.scrollTop = stepsEl.scrollHeight;
    }
    async function fly(fromEl, path, text) {
      const to = sentence.querySelector(`.hs-piece[data-path="${cssq(path)}"]`);
      if (!fromEl || !to || reduced() || S.skip) return;
      const a = fromEl.getBoundingClientRect(), b = to.getBoundingClientRect();
      if (b.bottom < 0 || b.top > innerHeight) return;
      const f = document.createElement('div'); f.className = 'hs-fly'; f.textContent = text;
      f.style.left = (a.left + 20) + 'px'; f.style.top = (a.bottom + 4) + 'px'; rootEl.appendChild(f);   // starts below the box, never over the typed text
      await sleep(20); f.style.left = b.left + 'px'; f.style.top = b.top + 'px'; await sleep(FLY_MS); f.remove();
    }
    async function run(steps, title, o = {}) {
      if (S.busy) { S.skip = true; await new Promise(r => { const t = setInterval(() => { if (!S.busy) { clearInterval(t); r(); } }, 20); }); }
      S.busy = true; S.stop = false; S.skip = false; rootEl.classList.add('hs-busy'); closeMenu(); hideRefusal();
      const stepBack = tk ? tk.during('side') : () => {};   // the build notes come out while it runs, then step back
      const how = $('.hs-how'); how.textContent = 'Skip to end'; how.title = 'Finish building now. A click on the board or Esc does the same.'; $('.hs-undo').disabled = true;
      const start = {form: S.h.id, recipe: clone(S.recipe)}, sayEl = $('.hs-say');
      const fh = list.find(x => x.id === (steps.find(x => x.op === 'form') || {}).value);
      const named = new Set(); steps.forEach(x => { if (x.op === 'slot') { named.add(x.path); fixList(x.fix).forEach(y => named.add(y.path)); } else if (x.op === 'slots') x.items.forEach(y => named.add(y.path)); });
      // a plan that sets every piece builds from empty pieces; a "same but" plan changes only the pieces it names
      const full = o.ghost || !!(fh && fh.slots && fh.slots.length && fh.slots.every(sl => named.has(sl.path)));
      narrate(title, steps);
      let i = 0, n = 0;
      for (const st of steps) {
        addStep(st, n); if (st.op !== 'note') n++;
        if (!S.skip) { sayEl.textContent = st.say; sayEl.classList.remove('on'); void sayEl.offsetWidth; sayEl.classList.add('on'); }
        if (st.op === 'form') {
          const h = list.find(x => x.id === st.value);
          if (h && (h.id !== S.h.id || full)) select(h.id, {quiet: true, ghost: full, recipe: !full && o.base && h.id === o.base.form ? o.base.recipe : null});
          say(st.say);
        } else if (st.op === 'slot' || st.op === 'slots') {
          const items = st.op === 'slots' ? st.items : [{path: st.path, value: st.value}].concat(fixList(st.fix));
          if (st.op === 'slot') await fly($('.hs-q'), st.path, phrase(st.value, st.path));
          let r = S.recipe; for (const it of items) r = K.set(r, it.path, it.value);
          const changed = !same(r, S.recipe), ok = !fitsOf(r);
          S.recipe = r; items.forEach(it => S.ghost.delete(it.path));
          renderSentence(items.map(it => it.path));
          if (changed && ok && !S.skip) draw();
          say(st.say);
        } else {
          if (/won’t fit/.test(st.say) && !S.skip) { const m = steps[i + 1]; if (m && m.path) { const c = sentence.querySelector(`.hs-piece[data-path="${cssq(m.path)}"]`); if (c) { c.classList.remove('hs-clash'); void c.offsetWidth; c.classList.add('hs-clash'); } } }
          say(st.say);
        }
        i++;
        await sleep(o.ms || STEP_MS);
      }
      const skipped = S.skip; sayEl.classList.remove('on');
      S.ghost.clear();
      renderSentence();
      if (fitsOf(S.recipe) == null && !same(start, {form: S.h.id, recipe: S.recipe}) && start.form === S.h.id) S.history.push(start.recipe);
      S.busy = false; S.stop = false; S.skip = false; rootEl.classList.remove('hs-busy'); stepBack(); how.textContent = '▶ Show me how'; how.title = 'Rebuild the view below piece by piece, in front of you. You end with the same view.';
      $('.hs-undo').disabled = !S.history.length; $('.hs-reset').disabled = !(S.h.slots && S.h.slots.length) || same(S.recipe, S.h.recipe);
      draw();
      addStep({op: 'note', say: o.end || 'Done. Every piece is yours to change.'}, n);
      stepsEl.querySelectorAll('.hs-now').forEach(x => x.classList.replace('hs-now', 'hs-done'));
      say(skipped ? 'Skipped to the end. Done.' : 'Done.');
      if (opts.onChange) opts.onChange({form: S.h.id, recipe: clone(S.recipe)});
    }
    async function ask(text) {
      text = String(text == null ? $('.hs-q').value : text).trim();
      if (!text) { say('Type what you want to see first.'); $('.hs-q').focus(); return null; }
      const planFn = opts.plan || (P && P.plan);
      if (!planFn) { say('No planner is loaded on this page.'); return null; }
      const ctx = {form: S.h.id, recipe: clone(S.recipe)};
      let p;
      try { p = await planFn(text, list, K, ctx); } catch (e) { p = {form: null, steps: [{op: 'note', say: 'The planner failed: ' + (e && e.message || e)}]}; }
      if (!p || !p.steps) return null;
      if (!p.form) { await run(p.steps, `Nothing built for “${text}”`); return p; }
      await run(p.steps, `Building “${text}”`, {base: ctx});
      return p;
    }
    function showHow() {
      if (!P) return Promise.resolve();
      return run(P.explain(S.h, S.recipe, K), `How ${S.h.title} is built`, {ghost: true, ms: 190, end: 'Done. That is the view you had, built piece by piece.'});
    }
    $('.hs-ask').addEventListener('submit', e => { e.preventDefault(); ask(); });

    select(first.id, {quiet: true});
    K.mount(stepsEl, `<li class="hs-done"><span class="hs-n">i</span><span>Click a piece to change it, or describe a view above and watch the pieces snap in.</span></li>`);
    const backEl = $('.hs-back');
    backEl.addEventListener('click', e => { e.preventDefault(); const t = backEl._to; if (t) t(); });
    return {el: rootEl, select: id => { if (!S.busy) { select(id); backEl.hidden = true; } },
      // opened from a card: say so (flash the board) and offer the way back
      arrive(id, back) { if (S.busy) return; select(id); backEl._to = back || null; backEl.hidden = !back; const b = $('.hs-board'); b.classList.remove('hs-flash'); void b.offsetWidth; b.classList.add('hs-flash'); clearTimeout(S.flashT); S.flashT = setTimeout(() => b.classList.remove('hs-flash'), 1200); }, set: (p, v) => setPiece(p, v, {keepFocus: true}), recipe: () => clone(S.recipe), form: () => S.h.id, ask, showHow, undo,
      busy: () => S.busy, tuck: tk, setLook(n) { if (!tk) return null; const L = tk.setLook(n); S.paintLook && S.paintLook(); return L; }};
  }
  root.HStudio = {mount, sentenceOf, SENTENCES};
})(typeof window !== 'undefined' ? window : globalThis);
