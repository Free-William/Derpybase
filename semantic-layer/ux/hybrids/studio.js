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
  const STEP_MS = 450;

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
    const parts = [0, 1, 2, 3].map(i => t.includes(i) ? `<path class="${kind === 'meas' ? 't need' : 's reach'}${clash ? ' clash' : ''}" d="${cup(2 + i * 18)}"/>` : '').join('');
    return `<svg class="hs-teeth" viewBox="0 0 74 9" width="74" height="9" aria-hidden="true" focusable="false">${parts}</svg>`;
  }
  const HUE = {dim: 'var(--accent, #4b3fd1)', meas: '#009E73', plain: '#9c9ca8'};
  // a tiny picture of each form for the picker, read off its recipe
  function glyph(h) {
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
    const S = {h: first, recipe: clone(first.recipe), history: [], busy: false, stop: false, ghost: new Set(), uid: 'hs' + Math.random().toString(36).slice(2, 8)};
    const u = S.uid;
    rootEl.classList.add('hstudio');
    K.mount(rootEl, `
      <div class="hs-forms" role="tablist" aria-label="Forms you can build">${list.map((h, i) => `<button type="button" role="tab" class="hs-tab" id="${u}-t${i}" data-form="${esc(h.id)}" aria-selected="false" tabindex="-1"><svg class="hs-glyph" viewBox="0 0 28 20" width="28" height="20" aria-hidden="true" focusable="false">${glyph(h)}</svg><span>${esc(h.title)}</span>${h.slots && h.slots.length ? '' : '<span class="hs-soon">pieces coming</span>'}</button>`).join('')}</div>
      <form class="hs-ask" autocomplete="off"><label class="hs-sr" for="${u}-q">Describe a view</label><span class="hs-askicon" aria-hidden="true">✦</span><input id="${u}-q" class="hs-q" type="text" placeholder="Describe a view…" aria-describedby="${u}-hint"><button type="submit" class="hs-btn hs-go">Build it</button><button type="button" class="hs-btn hs-how" title="Rebuild the view below piece by piece, in front of you. You end with the same view.">▶ Show me how</button></form>
      <p class="hs-hint" id="${u}-hint">Try “doctors linked by shared diagnoses, claims against paid” or, once a form is open, “same but drawn as dots”. Planned in the page from your words, with no language model.</p>
      <section class="hs-board" role="tabpanel" aria-labelledby="${u}-title">
        <div class="hs-head"><h3 class="hs-title" id="${u}-title"></h3><span class="hs-tools"><button type="button" class="hs-btn hs-small hs-undo" disabled>Undo</button><button type="button" class="hs-btn hs-small hs-reset">Start over</button></span></div>
        <div class="hs-sentence" role="group" aria-label="Pieces"></div>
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
    const sleep = ms => new Promise(r => setTimeout(r, reduced() ? Math.min(ms, 60) : ms));
    const slotOf = path => (S.h.slots || []).find(s => s.path === path);
    const fitsOf = r => S.h.fits ? S.h.fits(r, K) : null;

    // ---------------------------------------------------------------- drawing
    function draw() {
      const h = S.h, d = document.createElement('div');
      d.className = 'hs-canvas'; d.style.height = (+h.height || 420) + 'px';
      drawEl.replaceChildren(d);
      try { h.render(d, K, clone(S.recipe)); }
      catch (e) { K.mount(d, `<div class="hs-err">This view failed to draw: ${esc(e && e.message || e)}</div>`); if (root.console) console.error(h.id, e); }
      $('.hs-json').textContent = J(S.recipe, null, 2);
    }

    // ---------------------------------------------------------------- the sentence of pieces
    function renderSentence(fresh, clashes) {
      closeMenu();
      const h = S.h;
      $('.hs-title').textContent = h.title;
      $$('.hs-tab').forEach(t => { const on = t.dataset.form === h.id; t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1;
        if (on) { const strip = t.parentElement; if (strip.scrollWidth > strip.clientWidth) strip.scrollLeft = Math.max(0, t.offsetLeft - strip.offsetLeft - 8); } });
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
        const label = ghost ? '…' : phrase(v, t.path, t.mod);
        return `<button type="button" class="hs-piece${ghost ? ' hs-ghost' : ''}${fresh && fresh.includes(t.path) ? ' hs-snapin' : ''}${cl ? ' hs-clash' : ''}" data-path="${esc(t.path)}" data-kind="${kind}" aria-haspopup="listbox" aria-expanded="false" aria-label="${esc(s.label)}: ${esc(ghost ? 'empty' : label)}. Enter changes it." title="${esc(s.label)}"><span class="hs-cb" style="background:${HUE[kind]}"></span><span class="hs-pv">${esc(label)}</span><span class="hs-caret" aria-hidden="true">▾</span>${ghost ? '' : teeth(v, K, cl)}</button>`;
      }
      K.mount(sentence, parts.join(''));
      $('.hs-undo').disabled = !S.history.length || S.busy; $('.hs-reset').disabled = S.busy || same(S.recipe, h.recipe);
    }

    // ---------------------------------------------------------------- moves: change a piece, refuse, fix, undo
    function push() { S.history.push(clone(S.recipe)); if (S.history.length > 60) S.history.shift(); }
    function setPiece(path, value, o = {}) {
      const s = slotOf(path); if (!s) return {ok: false, why: `This form has no ${path} piece.`};
      let r = K.set(S.recipe, path, value); if (o.fix) r = K.set(r, o.fix.path, o.fix.value);
      const f = fitsOf(r);
      if (f && !o.force) { refuse(path, value, f); return {ok: false, why: f.why, fix: f.fix}; }
      if (!o.quiet) push();
      const before = S.recipe; S.recipe = r; hideRefusal();
      renderSentence([path].concat(o.fix ? [o.fix.path] : []));
      if (!same(before, r) && !f) draw();
      if (!o.quiet) say(`${s.label} is now ${phrase(value, path)}${o.fix ? `, and ${(slotOf(o.fix.path) || {label: o.fix.path}).label} is ${phrase(o.fix.value, o.fix.path)}` : ''}. The drawing is updated.`);
      if (!o.keepFocus && !S.busy) { const c = sentence.querySelector(`.hs-piece[data-path="${cssq(path)}"]`); c && c.focus(); }
      if (opts.onChange) opts.onChange({form: S.h.id, recipe: clone(S.recipe)});
      return {ok: true};
    }
    const cssq = s => (root.CSS && CSS.escape) ? CSS.escape(s) : s.replace(/"/g, '\\"');
    function refuse(path, value, f) {
      const s = slotOf(path), fx = f.fix, fs = fx && (slotOf(fx.path) || {label: fx.path});
      const fixLabel = fx ? (fx.path === path ? `Use ${phrase(fx.value, fx.path)} instead` : `Snap it in and change ${fs.label} to ${phrase(fx.value, fx.path)}`) : '';
      K.mount(refuseEl, `<b>${esc(s.label)}: ${esc(phrase(value, path))} won’t fit.</b><p>${esc(f.why)}</p><div class="hs-acts">${fx ? `<button type="button" class="hs-btn hs-fix">${esc(fixLabel)}</button>` : ''}<button type="button" class="hs-btn hs-leave">Leave it</button></div>`);
      refuseEl.hidden = false;
      refuseEl._fix = fx ? {path, value, fix: fx} : null; refuseEl._from = path;
      renderSentence(null, [path].concat(fx ? [fx.path] : []));
      refuseEl.hidden = false;
      const b = refuseEl.querySelector('button'); b && !S.busy && b.focus();
      say(`${s.label} ${phrase(value, path)} won’t fit. ${f.why}${fx ? ' ' + fixLabel + ' is one button away.' : ''}`);
    }
    function hideRefusal() { refuseEl.hidden = true; refuseEl._fix = null; $$('.hs-piece.hs-clash').forEach(c => c.classList.remove('hs-clash')); }
    refuseEl.addEventListener('click', e => {
      if (e.target.closest('.hs-fix') && refuseEl._fix) { const {path, value, fix} = refuseEl._fix; fix.path === path ? setPiece(path, fix.value) : setPiece(path, value, {fix}); return; }
      if (e.target.closest('.hs-leave')) { const p = refuseEl._from; hideRefusal(); const c = sentence.querySelector(`.hs-piece[data-path="${cssq(p)}"]`); c && c.focus(); say('Left as it was.'); }
    });
    function undo() { if (S.busy || !S.history.length) return; S.recipe = S.history.pop(); hideRefusal(); renderSentence(); draw(); say('Undone.'); }
    function select(id, o = {}) {
      const h = list.find(x => x.id === id); if (!h) return false;
      S.h = h; S.recipe = clone(o.recipe || h.recipe); S.history = []; S.ghost = new Set(o.ghost ? (h.slots || []).map(s => s.path) : []);
      hideRefusal(); renderSentence(); draw();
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
        const f = same(o, cur) ? null : fitsOf(K.set(S.recipe, path, o)), lab = phrase(o, path);
        return `<li role="option" tabindex="-1" id="${u}-o${i}" data-i="${i}" aria-selected="${same(o, cur)}" class="${f ? 'hs-locked' : ''}" aria-label="${esc(lab)}${f ? '. Won’t fit as the board stands: ' + esc(f.why) : ''}"><span class="hs-ol">${esc(lab)}</span>${f ? `<span class="hs-lock" title="${esc(f.why)}">won’t fit</span>` : same(o, cur) ? '<span class="hs-tick" aria-hidden="true">✓</span>' : ''}</li>`;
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
      setPiece(path, o);
    }
    rootEl.addEventListener('click', e => {
      if (menu && !menu.contains(e.target) && !e.target.closest('.hs-piece')) closeMenu();
      const li = e.target.closest('.hs-menu li'); if (li) { choose(li); return; }
      const pc = e.target.closest('.hs-piece'); if (pc) { if (menu && menu._btn === pc) closeMenu(true); else openMenu(pc); return; }
      const tab = e.target.closest('.hs-tab'); if (tab && !S.busy) { select(tab.dataset.form); return; }
      if (e.target.closest('.hs-undo')) { undo(); return; }
      if (e.target.closest('.hs-reset') && !S.busy) { push(); S.recipe = clone(S.h.recipe); hideRefusal(); renderSentence(); draw(); say(`${S.h.title} is back as it starts.`); return; }
      if (e.target.closest('.hs-how')) { S.busy ? (S.stop = true) : showHow(); }
    });
    document.addEventListener('click', e => { if (menu && !rootEl.contains(e.target)) closeMenu(); });
    rootEl.addEventListener('keydown', e => {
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
      if (!fromEl || !to || reduced()) return;
      const a = fromEl.getBoundingClientRect(), b = to.getBoundingClientRect();
      if (b.bottom < 0 || b.top > innerHeight) return;
      const f = document.createElement('div'); f.className = 'hs-fly'; f.textContent = text;
      f.style.left = (a.left + 20) + 'px'; f.style.top = a.top + 'px'; rootEl.appendChild(f);
      await sleep(20); f.style.left = b.left + 'px'; f.style.top = b.top + 'px'; await sleep(300); f.remove();
    }
    async function run(steps, title, o = {}) {
      if (S.busy) { S.stop = true; await new Promise(r => { const t = setInterval(() => { if (!S.busy) { clearInterval(t); r(); } }, 30); }); }
      S.busy = true; S.stop = false; rootEl.classList.add('hs-busy'); closeMenu(); hideRefusal();
      const how = $('.hs-how'); how.textContent = '■ Stop'; $('.hs-undo').disabled = true;
      const start = {form: S.h.id, recipe: clone(S.recipe)}, sayEl = $('.hs-say');
      const fh = list.find(x => x.id === (steps.find(x => x.op === 'form') || {}).value);
      // a plan that sets every piece builds from empty pieces; a "same but" plan changes only the pieces it names
      const full = o.ghost || !!(fh && fh.slots && fh.slots.length && fh.slots.every(sl => steps.some(x => x.op === 'slot' && x.path === sl.path)));
      narrate(title, steps);
      let i = 0, n = 0;
      for (const st of steps) {
        if (S.stop) break;
        addStep(st, n); if (st.op !== 'note') n++;
        sayEl.textContent = st.say; sayEl.classList.remove('on'); void sayEl.offsetWidth; sayEl.classList.add('on');
        if (st.op === 'form') {
          const h = list.find(x => x.id === st.value);
          if (h && (h.id !== S.h.id || full)) select(h.id, {quiet: true, ghost: full, recipe: !full && o.base && h.id === o.base.form ? o.base.recipe : null});
          say(st.say);
        } else if (st.op === 'slot') {
          await fly($('.hs-q'), st.path, phrase(st.value, st.path));
          let r = K.set(S.recipe, st.path, st.value); if (st.fix) r = K.set(r, st.fix.path, st.fix.value);
          const changed = !same(r, S.recipe), ok = !fitsOf(r);
          S.recipe = r; S.ghost.delete(st.path); if (st.fix) S.ghost.delete(st.fix.path);
          renderSentence([st.path].concat(st.fix ? [st.fix.path] : []));
          if (changed && ok) draw();
          say(st.say);
        } else {
          if (/won’t fit/.test(st.say)) { const m = steps[i + 1]; if (m && m.path) { const c = sentence.querySelector(`.hs-piece[data-path="${cssq(m.path)}"]`); if (c) { c.classList.remove('hs-clash'); void c.offsetWidth; c.classList.add('hs-clash'); } } }
          say(st.say);
        }
        i++;
        await sleep(STEP_MS);
      }
      const stopped = S.stop; sayEl.classList.remove('on');
      S.ghost.clear();
      renderSentence();
      if (fitsOf(S.recipe) == null && !same(start, {form: S.h.id, recipe: S.recipe}) && start.form === S.h.id) S.history.push(start.recipe);
      S.busy = false; S.stop = false; rootEl.classList.remove('hs-busy'); how.textContent = '▶ Show me how';
      $('.hs-undo').disabled = !S.history.length; $('.hs-reset').disabled = !(S.h.slots && S.h.slots.length) || same(S.recipe, S.h.recipe);
      draw();
      addStep({op: 'note', say: stopped ? 'Stopped. The pieces built so far are on the board.' : o.end || 'Done. Every piece is yours to change.'}, n);
      stepsEl.querySelectorAll('.hs-now').forEach(x => x.classList.replace('hs-now', 'hs-done'));
      say(stopped ? 'Stopped.' : 'Done.');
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
      return run(P.explain(S.h, S.recipe, K), `How ${S.h.title} is built`, {ghost: true, end: 'Done. That is the view you had, built piece by piece.'});
    }
    $('.hs-ask').addEventListener('submit', e => { e.preventDefault(); ask(); });

    select(first.id, {quiet: true});
    K.mount(stepsEl, `<li class="hs-done"><span class="hs-n">i</span><span>Click a piece to change it, or describe a view above and watch the pieces snap in.</span></li>`);
    return {el: rootEl, select: id => { if (!S.busy) select(id); }, set: (p, v) => setPiece(p, v, {keepFocus: true}), recipe: () => clone(S.recipe), form: () => S.h.id, ask, showHow, undo,
      busy: () => S.busy};
  }
  root.HStudio = {mount, sentenceOf, SENTENCES};
})(typeof window !== 'undefined' ? window : globalThis);
