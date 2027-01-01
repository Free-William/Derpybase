/* Derpish blocks: a block view over the same rows (modules/derpish-blocks).
   The rows are the state: every edit changes step rows, and the blocks are redrawn from them with the nesting rules in
   rows/nesting.csv. blocks.py does the same in Python; test_editor.js checks the two agree on every program.
   Original design: block coding (Scratch, Snap!, MIT App Inventor) and node editors inspired the interaction, the look
   is our own, and no code or art from them is used. */
(function (root) {
  'use strict';

  // ------------------------------------------------------------------ the view logic (shared with node tests)
  function makeCore(D) {
    const C = {};
    const RX_NUM = /^-?\d+$/;
    C.argKind = (a, slot) => a === '' ? 'empty' : a[0] === '@' ? 'ctx' : (a.length >= 2 && a[0] === '"' && a[a.length - 1] === '"') ? 'text'
      : RX_NUM.test(a) ? 'number' : slot === 'program' ? 'prog' : 'ref';
    C.rulesOn = new Set((D.rows.nesting || []).filter(r => r.on === 'yes').map(r => r.rule));
    C.chain = scope => {
      const out = [], todo = [scope];
      while (todo.length) {
        let s = todo.shift();
        while (s) {
          if (!out.includes(s)) { out.push(s); (D.scopes[s] || '').split('|').filter(Boolean).forEach(u => todo.push(u)); }
          s = s.includes('/') ? s.slice(0, s.lastIndexOf('/')) : '';
        }
      }
      return out.concat(['']);
    };
    C.ctxShow = (key, scope) => { for (const s of C.chain(scope)) if (D.ctx[s] && key in D.ctx[s]) return D.ctx[s][key]; return null; };
    C.progIndex = {};
    D.programs.forEach((p, i) => { C.progIndex[p.program + '\u0000' + p.scope] = i; });
    C.findProgram = (name, scope) => { for (const s of C.chain(scope)) { const i = C.progIndex[name + '\u0000' + s]; if (i != null) return D.programs[i]; } return null; };
    // a word at a scope: a program there wins over a core word of the same name (derpish Language.word)
    C.wordInfo = (w, scope) => {
      const p = C.findProgram(w, scope);
      if (p) return {kind: 'program', takes: p.takes.map(() => 'thing'), gives: 'thing', says: p.says, family: p.family, prog: p};
      const c = D.words[w];
      if (c) return {kind: 'core', takes: c.takes, gives: c.gives, says: c.says, family: c.family, word: c};
      return null;
    };
    // rows -> blocks (blocks.py to_tree). unfolded: names a person chose to keep as their own cards
    C.nest = (steps, prog, unfolded) => {
      const gives = new Set(prog.gives), uses = {}, R = C.rulesOn;
      steps.forEach(s => (s.args ? s.args.split('|') : []).forEach((a, i) => {
        const info = C.wordInfo(s.word, prog.scope);
        if (C.argKind(a, info && info.takes[i]) === 'ref') uses[a] = (uses[a] || 0) + 1;
      }));
      const top = [];
      steps.forEach(s => {
        const info = C.wordInfo(s.word, prog.scope) || {takes: []};
        const args = (s.args ? s.args.split('|') : []).map((a, i) => {
          const k = C.argKind(a, info.takes[i]);
          if (k === 'ctx') return {k, v: a.slice(1), show: C.ctxShow(a.slice(1), prog.scope)};
          return {k, v: a};
        });
        for (let i = args.length - 1; i >= 0; i--) {
          const a = args[i];
          if (a.k !== 'ref' || !top.length) continue;
          const last = top[top.length - 1];
          if (last.name === a.v && (!R.has('N1') || uses[a.v] === 1) && (!R.has('N2') || !gives.has(a.v)) && !(unfolded && unfolded.has(a.v))) {
            a.k = 'nest'; a.n = top.pop();
          } else break;
        }
        top.push({name: s.name, word: s.word, args});
      });
      return top;
    };
    C.flatten = tree => {
      const out = [];
      const walk = b => {
        const parts = b.args.map(a => { if (a.k === 'nest') { walk(a.n); return a.n.name; } return a.k === 'ctx' ? '@' + a.v : a.k === 'empty' ? '' : a.v; });
        out.push([b.name, b.word, parts.join('|')]);
      };
      tree.forEach(walk);
      return out;
    };
    C.fill = (says, parts) => says.replace(/\{(\d)\}/g, (m, n) => parts[+n - 1] == null ? '{' + n + '}' : parts[+n - 1]);
    C.argText = (a, mk) => a.k === 'ctx' ? '*' + a.v + '* ' + (a.show != null ? mk['@here'].replace('{v}', a.show) : mk['@lower'])
      : (a.k === 'text' || a.k === 'number') ? a.v : a.k === 'nest' ? '*' + a.n.name + '*' : a.k === 'empty' ? '___' : '*' + a.v + '*';
    C.saysFor = (w, scope, voice) => { const i = C.wordInfo(w, scope); return i ? i.says[String(voice)] : w + ' {1}'; };
    C.lines = (tree, scope, voice) => {
      const mk = D.marks[String(voice)], out = [];
      const walk = b => {
        b.args.forEach(a => { if (a.k === 'nest') walk(a.n); });
        const body = C.fill(C.saysFor(b.word, scope, voice), b.args.map(a => C.argText(a, mk)));
        out.push(mk['@line'].replace('{n}', String(out.length + 1)).replace('{name}', b.name).replace('{body}', body));
      };
      tree.forEach(walk);
      return out;
    };
    // what a name gives (for fits): a step gives its word's gives; a program input could be anything
    C.givesOf = (steps, name, scope) => { const s = steps.find(x => x.name === name); if (!s) return 'thing'; const i = C.wordInfo(s.word, scope); return i ? i.gives : 'thing'; };
    C.fits = (slot, gives) => { const r = (D.rows.fits || []).find(x => x.slot === slot); if (!r) return true; const acc = r.accepts.split('|'); return acc.includes('*') || acc.includes(gives); };
    C.fitsWhy = slot => ((D.rows.fits || []).find(x => x.slot === slot) || {}).why || '';
    C.problems = (steps, prog) => {
      const out = [], seen = new Set(prog.takes);
      steps.forEach((s, si) => {
        const info = C.wordInfo(s.word, prog.scope);
        if (!info) { out.push({step: s.name, kind: 'error', says: 'no word or program "' + s.word + '" here'}); return; }
        const args = s.args ? s.args.split('|') : [];
        info.takes.forEach((slot, i) => {
          const a = args[i] == null ? '' : args[i], k = C.argKind(a, slot);
          if (k === 'empty') out.push({step: s.name, slot: i, kind: 'warn', says: 'slot ' + (i + 1) + ' of ' + s.name + ' is empty'});
          else if (k === 'ref' && !seen.has(a)) out.push({step: s.name, slot: i, kind: 'error', says: s.name + ' reads ' + a + ', which no earlier step or input makes'});
          else if (k === 'ref' && !C.fits(slot, C.givesOf(steps.slice(0, si), a, prog.scope))) out.push({step: s.name, slot: i, kind: 'warn', says: s.name + ': ' + a + ' gives ' + C.givesOf(steps.slice(0, si), a, prog.scope) + ', and this slot takes ' + slot});
        });
        seen.add(s.name);
      });
      prog.gives.forEach(g => { if (!seen.has(g)) out.push({kind: 'error', says: 'the program gives ' + g + ', but no step makes it'}); });
      return out;
    };
    // ---- filters (kernel key-set grammar) as nested blocks, blocks.py filter_text
    C.filterText = node => {
      if (node.t === 'atom') { let t = node.text; (node.hops || []).forEach((h, k) => { t = t.replace('{#' + k + '}', '{' + C.filterText(h) + '}'); }); return t; }
      if (node.t === 'not') { const kid = node.kids[0], inner = C.filterText(kid); return 'not ' + (kid.t === 'atom' || kid.t === 'not' ? inner : '(' + inner + ')'); }
      return node.kids.map(k => { const s = C.filterText(k); return k.t === 'or' && node.t === 'and' ? '(' + s + ')' : s; }).join(' ' + node.t + ' ');
    };
    C.atomRow = id => (D.filter_atoms || []).find(r => r.atom === id);
    C.atomText = node => {   // parts -> text, the pattern's own order (only for atoms a person edited)
      const P = node.parts, id = node.atom;
      const T = {has: 'has({a})', lacks: 'lacks({a})', held: 'held({a})', origin: 'origin({a}) = {v}', approval: 'approval({a}) = {v}', anyattr: 'anyattr({a}={v})',
        flag: 'flag({a})', first_seen: 'first_seen({a}, {v})', under: 'under({a}, {v})', valueset: '{a} in valueset({v})', within: '{a} within {v}',
        in: '{a} in ( {v} )', via_cmp: '{a}({p}) {op} {v}', via: 'via({p})', cmp: '{a} {op} {v}'}[id];
      return T ? T.replace(/\{(\w+)\}/g, (m, k) => P[k] || '') : node.text;
    };
    C.filterSays = node => {
      const J = {}; (D.filter_joins || []).forEach(r => { J[r.join] = r.says; });
      if (node.t === 'atom') {
        const r = C.atomRow(node.atom);
        let s = r ? r.says.replace(/\{(\w+)\}/g, (m, k) => node.parts[k] || '') : node.text;
        (node.hops || []).forEach(h => { s += ' [' + J.hop.replace('...', C.filterSays(h)) + ']'; });
        return s;
      }
      return J[node.t] + ': (' + node.kids.map(C.filterSays).join('; ') + ')';
    };
    // ---- effects (feel library pattern rows)
    C.effectBack = t => ({does: t.does.map(x => x.ch + '=' + x.v).join(' '), reduced: t.reduced.map(x => x.ch + '=' + x.v).join(' ')});
    C.effectRefusals = (t, extra) => {
      const out = [];
      t.on.forEach(e => { const r = (D.feel.elements || []).find(x => x.element === e); const never = ((r && r.never) || '').split(/\s+/);
        t.does.concat(extra ? [extra] : []).forEach(x => { if (never.includes(x.ch)) out.push({element: e, channel: x.ch, why: r.why}); }); });
      return out;
    };
    return C;
  }
  if (typeof module !== 'undefined' && module.exports) { module.exports = {makeCore}; }
  if (typeof document === 'undefined') return;

  // ------------------------------------------------------------------ the page
  const D = root.DBLOCKS, C = makeCore(D), FX = root.FX;
  root.DB_CORE = C;
  const $ = (q, r) => (r || document).querySelector(q), $$ = (q, r) => Array.from((r || document).querySelectorAll(q));
  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    Object.entries(attrs || {}).forEach(([k, v]) => {
      if (v == null || v === false) return;
      if (k === 'text') e.textContent = v; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'dataset') Object.assign(e.dataset, v); else e.setAttribute(k, v === true ? '' : v);
    });
    kids.flat().forEach(k => { if (k != null) e.append(k.nodeType ? k : document.createTextNode(String(k))); });
    return e;
  }
  const store = {get: (k, d) => { try { const v = localStorage.getItem(k); return v == null ? d : v; } catch (e) { return d; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} }};
  const LOOKS = {};
  (D.rows.looks || []).forEach(r => { (LOOKS[r.look] = LOOKS[r.look] || {})[r.key] = r.value; });
  const FEELROWS = {}; (D.rows.feel || []).forEach(r => { FEELROWS[r.event] = r; });
  const feel = (event, el) => { const r = FEELROWS[event]; if (!r || !el || !FX) return; FX.play(el, r.pattern, {look: LOOKS[S.look].fx_look}); if (r.sound && FX.sound && FX.tone) FX.tone(r.sound, el); };
  const say = msg => { const l = $('#live'); if (l) { l.textContent = ''; setTimeout(() => { l.textContent = msg; }, 20); } };

  const S = {
    mode: store.get('dblocks.mode', 'programs'), look: store.get('dblocks.look', 'a'), voice: store.get('dblocks.voice', 'little'),
    prog: null, steps: [], unfolded: new Set(), undo: [], redo: [], run: null, at: -1, peek: new Set(),
    filter: 0, ftree: null, effect: 0, etree: null, flow: 0, zoom: 'steps', hold: null, drawer: store.get('dblocks.drawer', 'words'), open: store.get('dblocks.open', '1') === '1',
  };
  const voiceKey = () => S.voice;

  // ---------------------------------------------------------------- look
  function applyLook() {
    const L = LOOKS[S.look], r = document.documentElement.style;
    ['bg', 'panel', 'ink', 'muted', 'line', 'accent', 'refuse', 'ok', 'block_ink', 'flow', 'tests', 'piles', 'days', 'numbers', 'things', 'made', 'dialect'].forEach(k => r.setProperty('--' + k.replace('_', '-'), L[k]));
    r.setProperty('--radius', L.radius + 'px'); r.setProperty('--font', L.font);
    document.body.dataset.look = L.fx_look; document.body.dataset.take = S.look; document.body.dataset.layout = L.layout; document.body.dataset.wires = L.wires; document.body.dataset.palette = L.palette;
    $$('[data-pick-look]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.pickLook === S.look)));
  }

  // ---------------------------------------------------------------- programs
  function openProgram(p, keep) {
    S.prog = p; S.steps = D.programs.length && p.tree ? C.flatten(p.tree).map(([name, word, args]) => ({name, word, args})) : [];
    if (!keep) { S.undo = []; S.redo = []; S.unfolded = new Set(); S.peek = new Set(); }
    S.run = null; S.at = -1;
    store.set('dblocks.prog', p.program + '\u0000' + p.scope);
    render();
  }
  function snapshot() { S.undo.push(JSON.stringify(S.steps)); if (S.undo.length > 200) S.undo.shift(); S.redo = []; }
  function undo() { if (!S.undo.length) return; S.redo.push(JSON.stringify(S.steps)); S.steps = JSON.parse(S.undo.pop()); render(); say('Undone'); }
  function redo() { if (!S.redo.length) return; S.undo.push(JSON.stringify(S.steps)); S.steps = JSON.parse(S.redo.pop()); render(); say('Redone'); }
  function freshName(base) { let n = base.replace(/[^a-z0-9 ]/gi, '').trim() || 'step', k = 1, name = n; const used = new Set(S.steps.map(s => s.name).concat(S.prog.takes)); while (used.has(name)) name = n + ' ' + (++k); return name; }
  function emptyArgs(w) { const i = C.wordInfo(w, S.prog.scope); return i ? i.takes.map(() => '').join('|') : ''; }

  // the value a slot would hold, with what it gives
  function payloadGives(p) {
    if (p.kind === 'word') { const i = C.wordInfo(p.word, S.prog.scope); return i ? i.gives : 'thing'; }
    if (p.kind === 'ref') return C.givesOf(S.steps, p.name, S.prog.scope);
    if (p.kind === 'prog') return 'program';
    return 'thing';
  }
  function slotAccepts(slot, p) {
    if (slot === 'program') return p.kind === 'prog' || (p.kind === 'word' && !!C.findProgram(p.word, S.prog.scope)) || (p.kind === 'word' && D.words[p.word] && D.words[p.word].takes.length <= 1);
    if (p.kind === 'prog') return false;
    return C.fits(slot, payloadGives(p));
  }
  function fillSlot(stepName, i, p) {
    const si = S.steps.findIndex(s => s.name === stepName); if (si < 0) return false;
    const s = S.steps[si], info = C.wordInfo(s.word, S.prog.scope), slot = info.takes[i];
    if (!slotAccepts(slot, p)) return false;
    if (p.kind === 'ref') {
      const from = S.steps.findIndex(x => x.name === p.name);
      if (from >= si) return 'order';
    }
    snapshot();
    const args = s.args ? s.args.split('|') : info.takes.map(() => '');
    while (args.length < info.takes.length) args.push('');
    if (p.kind === 'word' && slot !== 'program') {
      const name = freshName(p.word);
      S.steps.splice(si, 0, {name, word: p.word, args: emptyArgs(p.word)});
      args[i] = name;
    } else if (p.kind === 'word' || p.kind === 'prog') args[i] = p.word || p.name;
    else if (p.kind === 'ref') args[i] = p.name;
    else if (p.kind === 'ctx') args[i] = '@' + p.key;
    s.args = args.join('|');
    return true;
  }
  function addStep(p, beforeName) {
    snapshot();
    const name = freshName(p.word), at = beforeName ? S.steps.findIndex(s => s.name === beforeName) : S.steps.length;
    S.steps.splice(at < 0 ? S.steps.length : at, 0, {name, word: p.word, args: emptyArgs(p.word)});
    return name;
  }
  function removeStep(name) {
    snapshot();
    const gone = new Set([name]);
    // a nested block takes its own nested pieces with it
    const tree = C.nest(S.steps, S.prog, S.unfolded), collect = b => b.args.forEach(a => { if (a.k === 'nest') { gone.add(a.n.name); collect(a.n); } });
    const find = (list) => { for (const b of list) { if (b.name === name) return b; for (const a of b.args) if (a.k === 'nest') { const f = find([a.n]); if (f) return f; } } return null; };
    const b = find(tree); if (b) collect(b);
    S.steps = S.steps.filter(s => !gone.has(s.name)).map(s => ({name: s.name, word: s.word, args: (s.args ? s.args.split('|') : []).map(a => gone.has(a) ? '' : a).join('|')}));
  }
  function moveStep(name, beforeName) {
    const from = S.steps.findIndex(s => s.name === name); if (from < 0) return 'gone';
    const trial = S.steps.slice(); const [s] = trial.splice(from, 1);
    let to = beforeName ? trial.findIndex(x => x.name === beforeName) : trial.length; if (to < 0) to = trial.length;
    trial.splice(to, 0, s);
    const seen = new Set(S.prog.takes);
    for (const x of trial) { for (const a of (x.args ? x.args.split('|') : [])) if (S.steps.some(y => y.name === a) && !seen.has(a)) return x.name + ' would read ' + a + ' before it is made'; seen.add(x.name); }
    snapshot(); S.steps = trial; return true;
  }
  function setLiteral(stepName, i, text) {
    const s = S.steps.find(x => x.name === stepName); if (!s) return;
    const info = C.wordInfo(s.word, S.prog.scope), args = s.args ? s.args.split('|') : info.takes.map(() => '');
    let v = text.trim();
    if (v && !/^-?\d+$/.test(v) && v[0] !== '@' && !(v[0] === '"' && v[v.length - 1] === '"')) {
      // a bare word: a name already in the program, else typed text
      v = S.steps.some(x => x.name === v) || S.prog.takes.includes(v) ? v : '"' + v.replace(/"/g, '') + '"';
    }
    snapshot(); args[i] = v; s.args = args.join('|'); render();
  }
  function renameStep(old, nu) {
    nu = nu.trim(); if (!nu || nu === old || S.steps.some(s => s.name === nu) || /[|@"*]/.test(nu)) return false;
    snapshot();
    S.steps.forEach(s => { if (s.name === old) s.name = nu; s.args = (s.args ? s.args.split('|') : []).map(a => a === old ? nu : a).join('|'); });
    if (S.prog.gives.includes(old)) S.prog = Object.assign({}, S.prog, {gives: S.prog.gives.map(g => g === old ? nu : g)});
    return true;
  }

  // ---------------------------------------------------------------- drawing a program
  const famOf = w => { const i = C.wordInfo(w, S.prog.scope); return i ? i.family : 'things'; };
  const shapeOfGives = g => { const r = (D.rows.shapes || []).find(x => x.kind === g); return r ? r.shape : 'round'; };
  function sentence(b, nested) {
    const info = C.wordInfo(b.word, S.prog.scope) || {takes: [], says: {}};
    const says = info.says[voiceKey()] || b.word;
    const out = [];
    says.split(/(\{\d\})/).forEach(piece => {
      const m = /^\{(\d)\}$/.exec(piece);
      if (!m) { if (piece) out.push(h('span', {class: 'w', text: piece.replace(/\*/g, '')})); return; }
      const i = +m[1] - 1, a = b.args[i] || {k: 'empty', v: ''}, slot = info.takes[i] || 'thing';
      out.push(slotView(b, i, a, slot));
    });
    return out;
  }
  function slotView(b, i, a, slot) {
    const wrap = h('span', {class: 'slot', dataset: {slot, shape: shapeOfGives(slot === 'program' ? 'program' : slot), step: b.name, i: String(i)}, title: 'takes ' + slot});
    if (a.k === 'nest') wrap.append(blockView(a.n, true));
    else if (a.k === 'ref') {
      const g = C.givesOf(S.steps, a.v, S.prog.scope), ok = C.fits(slot, g);
      wrap.append(h('span', {class: 'ref' + (ok ? '' : ' misfit'), tabindex: '0', dataset: {ref: a.v, fam: 'ref', grab: 'ref', fx: 'chip'}, title: a.v + ' (gives ' + g + ')' + (ok ? '' : ': does not fit a ' + slot + ' slot')}, a.v));
    } else if (a.k === 'prog') {
      const p = C.findProgram(a.v, S.prog.scope), open = S.peek.has(b.name + '#' + i);
      const chip = h('button', {class: 'mouth-chip', type: 'button', 'aria-expanded': String(open), dataset: {fam: p ? p.family : (D.words[a.v] || {}).family || 'things', fx: 'chip'},
        onclick: () => { const k = b.name + '#' + i; S.peek.has(k) ? S.peek.delete(k) : S.peek.add(k); render(); }}, (open ? '▾ ' : '▸ ') + a.v);
      wrap.append(chip);
      if (open && p) wrap.append(subroutine(p));
    } else if (a.k === 'ctx') {
      wrap.append(h('span', {class: 'tag', tabindex: '0', title: 'a setting looked up from ' + S.prog.scope + ' upward'}, '@' + a.v, h('b', {text: a.show != null ? ' ' + a.show : ' (lower down)'})));
    } else {
      const inp = h('input', {class: 'lit', value: a.k === 'empty' ? '' : a.v, placeholder: slot, 'aria-label': b.name + ', slot ' + (i + 1) + ' (' + slot + ')', size: String(Math.max(3, Math.min(18, (a.v || slot).length)))});
      inp.addEventListener('change', () => setLiteral(b.name, i, inp.value));
      inp.addEventListener('keydown', e => e.stopPropagation());
      wrap.append(inp);
      if (a.k === 'empty') wrap.classList.add('empty');
    }
    return wrap;
  }
  function subroutine(p) {
    const box = h('div', {class: 'sub', role: 'group', 'aria-label': 'inside ' + p.program});
    const lines = C.lines(p.tree, p.scope, voiceKey());
    box.append(h('div', {class: 'sub-h'}, h('span', {text: p.program}), h('span', {class: 'at', text: p.scope || 'everywhere'}),
      h('button', {type: 'button', class: 'mini', onclick: () => openProgram(p)}, 'open')));
    lines.forEach(l => box.append(h('div', {class: 'sub-l', text: l.replace(/\*/g, '')})));
    return box;
  }
  function blockView(b, nested) {
    const fam = famOf(b.word), info = C.wordInfo(b.word, S.prog.scope) || {gives: 'thing'};
    const el = h('div', {class: 'blk' + (nested ? ' nested' : ' card'), tabindex: '0', role: 'group', 'aria-label': b.name + ': ' + b.word,
      dataset: {fam, shape: nested ? shapeOfGives(info.gives) : 'card', step: b.name, fx: 'tile', grab: 'step'}});
    const tag = h('span', {class: 'nm', dataset: {out: b.name, grab: 'ref'}, title: nested ? 'Click to unfold ' + b.name + ' into its own card' : 'Drag this name into a slot to use ' + b.name + ' there'}, b.name);
    if (nested) tag.addEventListener('click', e => { e.stopPropagation(); S.unfolded.add(b.name); render(); say(b.name + ' unfolded into its own card'); });
    else if (S.unfolded.has(b.name)) tag.addEventListener('dblclick', e => { e.stopPropagation(); S.unfolded.delete(b.name); render(); say(b.name + ' folded back in'); });
    tag.addEventListener('dblclick', e => { if (nested) return; e.stopPropagation(); const nu = prompt('New name for ' + b.name, b.name); if (nu && renameStep(b.name, nu)) render(); });
    el.append(tag);
    if (!nested) el.append(h('span', {class: 'is', text: S.voice === 'butler' ? ':' : 'is'}));
    el.append(h('span', {class: 'body'}, sentence(b, nested)));
    const sub = C.findProgram(b.word, S.prog.scope);
    if (sub) { const k = b.name + '#w', open = S.peek.has(k);
      el.append(h('button', {type: 'button', class: 'mouth-chip', 'aria-expanded': String(open), title: 'open the subroutine ' + b.word + ' in place', dataset: {fam: sub.family},
        onclick: e => { e.stopPropagation(); open ? S.peek.delete(k) : S.peek.add(k); render(); }}, open ? '▾ inside' : '▸ inside'));
      if (open) el.append(subroutine(sub)); }
    if (S.prog.gives.includes(b.name)) el.append(h('span', {class: 'out', title: 'the program gives this'}, '⇥'));
    const w = D.words[b.word];
    el.title = (w ? w.why : 'program ' + b.word) + (w && w.example ? '\nExample: ' + w.example : '');
    return el;
  }
  function hat() {
    const p = S.prog;
    const el = h('div', {class: 'hat', dataset: {fam: p.pack ? 'dialect' : 'made'}},
      h('div', {class: 'hat-t'}, h('strong', {text: p.program}), h('span', {class: 'at', text: p.scope || 'everywhere'}), p.pack ? h('span', {class: 'pack', text: 'pack: ' + p.pack}) : null),
      h('div', {class: 'hat-in'}, h('span', {class: 'w', text: S.look === 'a' ? 'takes' : ''}), p.takes.map(t => h('span', {class: 'input', tabindex: '0', dataset: {out: t, grab: 'ref', fx: 'chip'}, title: 'an input: drag into a slot'}, t)),
        h('span', {class: 'w', text: ' gives '}), p.gives.map(g => h('span', {class: 'give', text: g}))));
    if (p.about) el.title = p.about;
    return el;
  }
  function svgLayer() { const e = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); e.setAttribute('class', 'wires'); e.setAttribute('aria-hidden', 'true'); return e; }
  function layoutNodes(tree) {
    // columns by what a card reads: inputs at 0, then 1 + the latest column of anything it reads (node-editor view)
    const col = {}; S.prog.takes.forEach(t => { col[t] = 0; });
    const reads = b => { const out = []; const walk = x => x.args.forEach(a => { if (a.k === 'ref') out.push(a.v); if (a.k === 'nest') walk(a.n); }); walk(b); return out; };
    tree.forEach(b => { col[b.name] = 1 + Math.max(0, ...reads(b).map(r => col[r] || 0)); });
    return col;
  }
  function renderProgram(canvas) {
    const tree = C.nest(S.steps, S.prog, S.unfolded);
    const L = LOOKS[S.look];
    canvas.append(svgLayer());
    if (L.layout === 'nodes') {
      const col = layoutNodes(tree), n = Math.max(1, ...Object.values(col)) + 1;
      const grid = h('div', {class: 'nodes', style: '--cols:' + n});
      const cols = Array.from({length: n}, (_, i) => h('div', {class: 'col', dataset: {col: String(i)}}));
      cols[0].append(hat());
      tree.forEach(b => cols[col[b.name]].append(blockView(b, false)));
      cols.forEach(c => grid.append(c));
      grid.append(h('div', {class: 'drop-end', dataset: {drop: 'end'}, text: '+ drop a word here for a new step'}));
      canvas.append(grid);
    } else {
      const stack = h('div', {class: 'stack'});
      stack.append(hat());
      tree.forEach(b => stack.append(blockView(b, false)));
      stack.append(h('div', {class: 'drop-end', dataset: {drop: 'end'}, text: '+ drop a word here for a new step'}));
      canvas.append(stack);
    }
    requestAnimationFrame(() => drawWires(canvas));
    renderRows();
    renderProblems();
    renderRun();
  }
  function drawWires(canvas, focus) {
    const svg = $('.wires', canvas); if (!svg) return;
    const box = canvas.getBoundingClientRect(), L = LOOKS[S.look];
    svg.setAttribute('width', canvas.scrollWidth); svg.setAttribute('height', canvas.scrollHeight);
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    const src = {}; $$('[data-out]', canvas).forEach(e => { src[e.dataset.out] = e; });
    $$('.ref[data-ref]', canvas).forEach(r => {
      const s = src[r.dataset.ref]; if (!s) return;
      const card = r.closest('.card') || r.closest('.hat'), from = s.closest('.card') || s.closest('.hat');
      const on = L.wires === 'always' || (S.mode === 'programs' && S.zoom === 'routines') || (focus && (focus === card || focus === from));
      if (!on) return;
      // node style: out of the source card's right edge at its name, into the reading card's left edge at the slot's height
      const a = s.getBoundingClientRect(), b = r.getBoundingClientRect(), fa = (from || s).getBoundingClientRect(), tb = (card || r).getBoundingClientRect();
      const same = from && card && from === card;
      const x1 = (same ? a.right : fa.right) - box.left + canvas.scrollLeft, y1 = a.top + a.height / 2 - box.top + canvas.scrollTop;
      const x2 = (same || tb.left < fa.right ? b.left : tb.left) - box.left + canvas.scrollLeft, y2 = b.top + b.height / 2 - box.top + canvas.scrollTop;
      const dx = Math.max(40, Math.abs(x2 - x1) / 2);
      const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      p.setAttribute('d', 'M' + x1 + ',' + y1 + ' C' + (x1 + dx) + ',' + y1 + ' ' + (x2 - dx) + ',' + y2 + ' ' + x2 + ',' + y2);
      p.setAttribute('class', 'wire' + (r.classList.contains('misfit') ? ' bad' : '') + (r.classList.contains('back') ? ' back' : ''));
      svg.append(p);
    });
  }
  function renderRows() {
    const pre = $('#rowsOut'); if (!pre) return;
    const lines = ['program,scope,step,name,word,args'].concat(S.steps.map((s, i) => [S.prog.program, S.prog.scope, i + 1, s.name, s.word, s.args].map(csvCell).join(',')));
    pre.textContent = lines.join('\n');
    const say = $('#saysOut'); say.textContent = '';
    C.lines(C.nest(S.steps, S.prog, S.unfolded), S.prog.scope, voiceKey()).forEach(l => say.append(h('div', {text: l.replace(/\*/g, '')})));
  }
  const csvCell = v => { v = String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
  function renderProblems() {
    const P = C.problems(S.steps, S.prog), err = P.filter(p => p.kind === 'error').length, warn = P.length - err;
    const b = $('#counter'); if (!b) return;
    b.textContent = ''; b.append(h('span', {class: 'c-warn', title: 'warnings'}, '⚠ ' + warn), h('span', {class: 'c-err', title: 'errors'}, '✖ ' + err));
    b.title = P.map(p => p.says).join('\n') || 'No problems';
    b.dataset.state = err ? 'err' : warn ? 'warn' : 'ok';
  }
  // ---------------------------------------------------------------- runs (recorded by blocks.py from the real interpreter)
  function runsHere() { return (D.runs || []).filter(r => r.program === S.prog.program && r.scope === S.prog.scope); }
  function renderRun() {
    const bar = $('#runbar'); bar.textContent = '';
    const runs = runsHere();
    if (!runs.length) { bar.append(h('span', {class: 'muted', text: 'No recorded run for this program. Export the rows and run them with blocks.py run.'})); return; }
    const r = S.run || runs[0];
    const own = r.trace.filter(t => t[0] === S.prog.program);
    bar.append(h('select', {'aria-label': 'recorded run', onchange: e => { S.run = runs[+e.target.value]; S.at = -1; render(); }},
      runs.map((x, i) => h('option', {value: String(i), selected: x === r ? true : null, text: x.run + ': ' + x.says}))));
    bar.append(h('button', {type: 'button', class: 'mini', 'aria-label': 'step back', onclick: () => stepRun(-1)}, '◀'),
      h('button', {type: 'button', class: 'mini', 'aria-label': 'step', onclick: () => stepRun(1)}, '▶ step'),
      h('button', {type: 'button', class: 'mini', onclick: () => playRun()}, '⏵ play'),
      h('span', {class: 'muted', text: ' ' + Math.max(0, S.at + 1) + ' / ' + own.length + (S.at >= own.length - 1 && S.at >= 0 ? '  answer: ' + short(r.answer) : '')}));
    S.run = r;
    $$('.bubble').forEach(b => b.remove());
    own.slice(0, S.at + 1).forEach((t, k) => {
      const blk = $('.blk[data-step="' + cssq(t[1]) + '"]'); if (!blk) return;
      blk.append(h('span', {class: 'bubble' + (k === S.at ? ' now' : ''), title: JSON.stringify(t[2])}, short(t[2])));
    });
  }
  const cssq = s => String(s).replace(/["\\]/g, '\\$&');
  const short = v => { const s = typeof v === 'string' ? v : JSON.stringify(v); return s.length > 42 ? s.slice(0, 40) + '…' : s; };
  function stepRun(d) {
    if (!S.run) return; const own = S.run.trace.filter(t => t[0] === S.prog.program);
    S.at = Math.max(-1, Math.min(own.length - 1, S.at + d)); renderRun();
    const t = own[S.at]; if (t) { const blk = $('.blk[data-step="' + cssq(t[1]) + '"]'); feel('run step', blk); say(t[1] + ' is ' + short(t[2])); }
  }
  let playing = null;
  function playRun() { clearInterval(playing); S.at = -1; const own = (S.run || runsHere()[0]).trace.filter(t => t[0] === S.prog.program); let k = 0;
    playing = setInterval(() => { if (k++ >= own.length) return clearInterval(playing); stepRun(1); }, FX && FX.reduced() ? 250 : 650); }

  // ---------------------------------------------------------------- filters
  function renderFilter(canvas) {
    const f = D.filters[S.filter]; if (!S.ftree) S.ftree = JSON.parse(JSON.stringify(f.tree));
    const wrap = h('div', {class: 'ftree'});
    wrap.append(h('div', {class: 'hat', dataset: {fam: 'tests'}}, h('div', {class: 'hat-t'}, h('strong', {text: 'keys where'}), h('span', {class: 'at', text: f.source}))));
    wrap.append(fnode(S.ftree, []));
    canvas.append(wrap);
    const text = C.filterText(S.ftree);
    $('#rowsOut').textContent = text;
    const sayEl = $('#saysOut'); sayEl.textContent = ''; sayEl.append(h('div', {text: C.filterSays(S.ftree)}));
    const same = text === f.back; const b = $('#counter'); b.textContent = ''; b.dataset.state = 'ok';
    b.append(h('span', {text: same ? '= kernel text' : 'edited'})); b.title = 'The text under the blocks is what the kernel\'s keyset() reads.';
    $('#runbar').textContent = ''; $('#runbar').append(h('span', {class: 'muted', text: 'Drag a piece into another group. Focus a piece and press A (all of), O (any of), N (not), U (unwrap) or Delete.'}));
  }
  const fget = path => path.reduce((n, i) => n.kids ? n.kids[i] : n.hops[i - 1000], S.ftree);
  function fnode(n, path) {
    if (n.t === 'atom') {
      const row = C.atomRow(n.atom), el = h('div', {class: 'blk nested fatom', tabindex: '0', dataset: {fam: 'tests', shape: 'point', fpath: path.join('.'), fx: 'tile', grab: 'fnode'}, title: row ? row.why : n.text});
      const says = row ? row.says : n.text;
      says.split(/(\{\w+\})/).forEach(piece => {
        const m = /^\{(\w+)\}$/.exec(piece);
        if (!m) { if (piece) el.append(h('span', {class: 'w', text: piece})); return; }
        const k = m[1], inp = h('input', {class: 'lit', value: (n.parts[k] || '').replace(/\{#\d+\}/g, '{…}'), size: String(Math.max(3, Math.min(30, (n.parts[k] || '').length + 1))), 'aria-label': k});
        inp.addEventListener('keydown', e => e.stopPropagation());
        inp.addEventListener('change', () => { n.parts[k] = inp.value; const hops = n.hops; n.text = C.atomText(n); if (hops) n.hops = hops; render(); });
        if (k === 'p' && n.hops) inp.readOnly = true;
        el.append(inp);
      });
      (n.hops || []).forEach((hp, j) => { const m = h('div', {class: 'mouth hop', dataset: {fam: 'flow'}}, h('div', {class: 'mouth-h', text: 'where the step reaches'})); m.append(fnode(hp, path.concat([1000 + j]))); el.append(m); });
      return el;
    }
    const J = {}; (D.filter_joins || []).forEach(r => { J[r.join] = r.says; });
    const el = h('div', {class: 'mouth', tabindex: '0', dataset: {fam: n.t === 'not' ? 'flow' : 'tests', join: n.t, fpath: path.join('.'), grab: 'fnode', drop: 'fgroup'}});
    el.append(h('div', {class: 'mouth-h'}, h('span', {text: J[n.t]}), n.t !== 'not' ? h('button', {type: 'button', class: 'mini', title: 'switch between all of and any of',
      onclick: e => { e.stopPropagation(); n.t = n.t === 'and' ? 'or' : 'and'; render(); }}, '⇄') : null));
    n.kids.forEach((k, i) => el.append(fnode(k, path.concat([i]))));
    return el;
  }
  function fDetach(path) { const parent = fget(path.slice(0, -1)), i = path[path.length - 1]; const [n] = parent.kids.splice(i, 1); fTidy(); return n; }
  function fTidy() {   // a group of one is just its piece; a group inside the same kind of group merges
    const t = n => { if (n.t === 'atom') { (n.hops || []).forEach(t); return n; } n.kids = n.kids.map(t).flatMap(k => k.t === n.t && n.t !== 'not' ? k.kids : [k]); if (n.t !== 'not' && n.kids.length === 1) return n.kids[0]; return n; };
    S.ftree = t(S.ftree);
  }
  function fKey(e) {
    const el = e.target.closest('[data-fpath]'); if (!el) return false;
    const path = el.dataset.fpath ? el.dataset.fpath.split('.').map(Number) : [], n = fget(path);
    const wrap = t => { const copy = JSON.parse(JSON.stringify(n)); if (!path.length) S.ftree = {t, kids: [copy]}; else { const par = fget(path.slice(0, -1)); par.kids[path[path.length - 1]] = {t, kids: [copy]}; } };
    const k = e.key.toLowerCase();
    if (k === 'a') wrap('and'); else if (k === 'o') wrap('or'); else if (k === 'n') wrap('not');
    else if (k === 'u' && n.kids && path.length) { const par = fget(path.slice(0, -1)); par.kids.splice(path[path.length - 1], 1, ...n.kids); }
    else if (k === 'u' && n.kids && !path.length && n.kids.length === 1) S.ftree = n.kids[0];
    else if ((e.key === 'Delete' || e.key === 'Backspace') && path.length) fDetach(path);
    else return false;
    fTidy(); render(); say('Filter now reads: ' + C.filterText(S.ftree)); return true;
  }

  // ---------------------------------------------------------------- effects
  function renderEffect(canvas) {
    const src = D.effects[S.effect]; if (!S.etree) S.etree = JSON.parse(JSON.stringify(src));
    const t = S.etree, wrap = h('div', {class: 'etree'});
    const hatEl = h('div', {class: 'hat', dataset: {fam: 'flow'}}, h('div', {class: 'hat-t'}, h('strong', {text: 'when ' + t.trigger}), h('span', {class: 'w', text: ' on '}), t.on.map(e => h('span', {class: 'input', text: e})),
      h('span', {class: 'at', text: t.pattern + ' · ' + t.status})));
    wrap.append(hatEl);
    const stack = (list, label, key) => {
      const m = h('div', {class: 'mouth', dataset: {fam: 'numbers', drop: 'effect', list: key}}, h('div', {class: 'mouth-h', text: label}));
      list.forEach((x, i) => {
        const inp = h('input', {class: 'lit', value: x.v, size: '5', 'aria-label': x.ch});
        inp.addEventListener('keydown', e => e.stopPropagation());
        inp.addEventListener('change', () => { x.v = inp.value; render(); });
        m.append(h('div', {class: 'blk card', tabindex: '0', dataset: {fam: 'numbers', fx: 'tile', eidx: String(i), elist: key}}, h('span', {class: 'w', text: 'set ' + x.ch + ' to '}), inp,
          h('button', {type: 'button', class: 'mini', 'aria-label': 'remove ' + x.ch, onclick: () => { list.splice(i, 1); render(); }}, '×')));
      });
      return m;
    };
    wrap.append(stack(t.does, 'do', 'does'));
    wrap.append(h('div', {class: 'blk card', dataset: {fam: 'days'}}, h('span', {class: 'w', text: 'over ' + t.duration + ' with ' + t.curve + ', ' + t.repeat + (t.stagger && t.stagger !== '0' ? ', stagger ' + t.stagger : '')})));
    wrap.append(stack(t.reduced, 'when motion is reduced, instead', 'reduced'));
    canvas.append(wrap);
    // stage: one sample of each element kind the pattern applies to
    const stage = h('div', {class: 'stage', 'aria-label': 'preview'}, h('div', {class: 'stage-h'}, h('strong', {text: 'Preview'}), h('button', {type: 'button', class: 'mini', onclick: () => playEffect()}, '⏵ play')));
    t.on.forEach(k => stage.append(sample(k)));
    canvas.append(stage);
    const back = C.effectBack(t);
    $('#rowsOut').textContent = 'pattern,trigger,applies_to,does,reduced\n' + [t.pattern, t.trigger, t.on.join(' '), back.does, back.reduced].map(csvCell).join(',');
    const sy = $('#saysOut'); sy.textContent = ''; sy.append(h('div', {text: t.label + ': ' + t.why}));
    const bad = C.effectRefusals(t), b = $('#counter'); b.textContent = ''; b.dataset.state = bad.length ? 'err' : 'ok'; b.append(h('span', {text: bad.length ? '✖ ' + bad.length : '✓ fits every element'}));
    b.title = bad.map(x => x.element + ' never takes ' + x.channel + ': ' + x.why).join('\n');
    $('#runbar').textContent = ''; $('#runbar').append(h('span', {class: 'muted', text: 'Drag a channel from the palette into "do". A channel an element never takes is refused.'}));
  }
  function sample(kind) {
    const map = {bar: () => h('div', {class: 's-bar', dataset: {fx: 'bar'}}), bubble: () => h('div', {class: 's-bubble', dataset: {fx: 'bubble'}}), node: () => h('div', {class: 's-bubble', dataset: {fx: 'node'}}),
      chip: () => h('span', {class: 's-chip', dataset: {fx: 'chip'}, text: 'chip'}), button: () => h('button', {type: 'button', class: 's-btn', dataset: {fx: 'button'}, text: 'Button'}),
      tile: () => h('div', {class: 's-tile', dataset: {fx: 'tile'}, text: 'Tile'})};
    const f = map[kind] || (() => h('div', {class: 's-tile', dataset: {fx: kind}, text: kind}));
    return h('div', {class: 's-cell'}, f(), h('small', {text: kind}));
  }
  function playEffect() {
    if (!FX) return; const t = S.etree, back = C.effectBack(t), id = 'dblocks_edit';
    FX.P[id] = Object.assign({}, FX.P[t.pattern] || {}, {pattern: id, does: back.does, reduced: back.reduced, status: 'use'});
    $$('.stage [data-fx]').forEach((el, i) => FX.play(el, id, {index: i, count: 1, look: LOOKS[S.look].fx_look}));
  }

  // ---------------------------------------------------------------- business workflow (process flows as nodes)
  function renderFlow(canvas) {
    const f = D.flows[S.flow] || D.flows[0], L = LOOKS[S.look];
    const looks = {}; (D.rows['flow-looks'] || []).forEach(r => { looks[r.level] = r; });
    const backs = new Set(f.back_edges.map(e => e[0] + '>' + e[1]));
    const col = {}; f.steps.forEach(s => { if (s.kind === 'start') col[s.step] = 0; });
    if (!Object.keys(col).length && f.steps.length) col[f.steps[0].step] = 0;
    for (let k = 0; k < f.steps.length + 1; k++) f.edges.forEach(([a, b]) => { if (backs.has(a + '>' + b) || col[a] == null) return; col[b] = Math.max(col[b] == null ? 0 : col[b], col[a] + 1); });
    f.steps.forEach(s => { if (col[s.step] == null) col[s.step] = 0; });
    canvas.append(svgLayer());
    const n = Math.max(0, ...Object.values(col)) + 1;
    const grid = h('div', {class: L.layout === 'nodes' ? 'nodes' : 'stack flowstack', style: '--cols:' + n});
    const cols = L.layout === 'nodes' ? Array.from({length: n}, (_, i) => h('div', {class: 'col', dataset: {col: String(i)}})) : null;
    grid.append(h('div', {class: 'hat', dataset: {fam: 'made'}}, h('div', {class: 'hat-t'}, h('strong', {text: f.title}), h('span', {class: 'at', text: f.flow})),
      h('div', {class: 'hat-in'}, h('span', {class: 'verdict-big', dataset: {v: f.verdict}, text: f.verdict === 'blocks' ? 'folds into blocks' : f.verdict === 'blocks with until' ? 'folds into blocks, with until' : 'nodes only'}))));
    if (cols) { cols[0].prepend(grid.lastChild); }
    f.steps.slice().sort((a, b) => col[a.step] - col[b.step]).forEach(s => {
      const lk = looks[s.level] || looks.none || {family: 'things', says: s.level};
      const card = h('div', {class: 'blk card flowbox', tabindex: '0', role: 'group', 'aria-label': s.step + ': ' + s.label, dataset: {fam: lk.family, shape: s.kind, level: s.level, fx: 'tile'}, title: lk.says + (s.enforced_by ? '\nheld by: ' + s.enforced_by : '')});
      card.append(h('span', {class: 'nm', dataset: {out: s.step}}, s.step), h('span', {class: 'kind', text: s.kind}), h('span', {class: 'w flab', text: s.label.replace(/ \/\/ /g, ' · ')}));
      const meta = h('span', {class: 'fmeta'}, s.doer ? h('span', {class: 'tag', text: s.doer.replace(/_/g, ' ')}) : null, s.freedom ? h('span', {class: 'at', text: s.freedom.replace(/_/g, ' ')}) : null, h('span', {class: 'at', text: s.level}));
      card.append(meta);
      const ins = f.edges.filter(e => e[1] === s.step);
      if (ins.length) card.append(h('span', {class: 'fins'}, ins.map(([a, b, c]) => h('span', {class: 'ref' + (backs.has(a + '>' + b) ? ' back' : ''), dataset: {ref: a}, title: (backs.has(a + '>' + b) ? 'loops back from ' : 'from ') + a + (c ? ' when ' + c : '')}, (backs.has(a + '>' + b) ? '↺ ' : '← ') + a + (c ? ' · ' + c : '')))));
      (cols ? cols[col[s.step]] : grid).append(card);
    });
    if (cols) cols.forEach(c => grid.append(c));
    canvas.append(grid);
    requestAnimationFrame(() => drawWires(canvas));
    $('#rowsOut').textContent = f.outline.join('\n') || '(no reading)';
    const sy = $('#saysOut'); sy.textContent = '';
    sy.append(h('div', {text: f.verdict === 'nodes only' ? 'Nodes only: ' + f.problems.join('; ') : 'Reads as Derpish workflow words (above).'}));
    const b = $('#counter'); b.textContent = ''; b.dataset.state = f.verdict === 'nodes only' ? 'warn' : 'ok';
    const tally = {}; D.flows.forEach(x => { tally[x.verdict] = (tally[x.verdict] || 0) + 1; });
    b.append(h('span', {text: Object.entries(tally).map(([k, v]) => v + ' ' + k).join(' · ')})); b.title = 'Across all ' + D.flows.length + ' process flows';
    $('#runbar').textContent = ''; $('#runbar').append(h('span', {class: 'muted', text: 'Business workflow from modules/process-log/flows. Colour = what holds each box. ↺ = a loop back. Rows tab: the flow read in Derpish workflow words.'}));
  }
  // zoomed out: each routine (program) is one node; a wire runs from a routine to each routine that uses it
  function renderRoutines(canvas) {
    const root0 = S.prog, top = (root0.scope || '').split('/')[0];
    const key = p => p.program + '@' + p.scope;
    const callees = p => { const out = new Set(); (function walk(list) { list.forEach(b => { const q = C.findProgram(b.word, p.scope); if (q) out.add(q); b.args.forEach(a => { if (a.k === 'nest') walk([a.n]); if (a.k === 'prog') { const r = C.findProgram(a.v, p.scope); if (r) out.add(r); } }); }); })(p.tree); return [...out]; };
    // the routines near this one: everything in its top scope, what they use (all the way down) and who uses this one
    const set = new Map();
    const add = p => { if (set.has(key(p))) return; set.set(key(p), p); callees(p).forEach(add); };
    D.programs.forEach(p => { if ((p.scope || '').split('/')[0] === top && (!p.pack) === (!root0.pack)) add(p); });
    add(root0);
    D.programs.forEach(p => { if (callees(p).includes(root0)) add(p); });
    if (set.size > 60) { set.clear(); add(root0); D.programs.forEach(p => { if (callees(p).includes(root0)) set.set(key(p), p); }); }
    // column = how far down its uses go (a routine that uses nothing sits on the left)
    const lvl = new Map();
    const level = (p, path) => { const k = key(p); if (lvl.has(k)) return lvl.get(k); if (path.has(k)) return 0; path.add(k);
      const v = 1 + Math.max(-1, ...callees(p).filter(q => set.has(key(q))).map(q => level(q, path))); path.delete(k); lvl.set(k, v); return v; };
    set.forEach(p => level(p, new Set()));
    const n = Math.max(0, ...lvl.values()) + 1;
    canvas.append(svgLayer());
    const grid = h('div', {class: 'nodes routines', style: '--cols:' + n});
    const cols = Array.from({length: n}, () => h('div', {class: 'col'}));
    const plain = p => (p.says.core || '').replace(/\{(\d)\}/g, (m, i) => p.takes[+i - 1] || '…').replace(/\*/g, '');
    [...set.values()].sort((x, y) => x.program.localeCompare(y.program)).forEach(p => {
      const card = h('div', {class: 'hat card routine' + (p === root0 ? ' here' : ''), tabindex: '0', dataset: {fam: p.family, fx: 'tile'}, title: p.about || ''},
        h('div', {class: 'hat-t'}, h('strong', {dataset: {out: p.program}, text: p.program}), h('span', {class: 'at', text: p.scope || 'everywhere'})),
        h('div', {class: 'w small', text: plain(p)}),
        h('div', {class: 'hat-in'}, h('span', {class: 'at', text: C.flatten(p.tree).length + ' steps'}), callees(p).map(q => h('span', {class: 'ref', dataset: {ref: q.program}, text: q.program}))));
      const go = () => { S.zoom = 'steps'; openProgram(p); };
      card.addEventListener('click', go);
      card.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
      cols[lvl.get(key(p))].append(card);
    });
    cols.forEach(c => grid.append(c));
    canvas.append(grid);
    requestAnimationFrame(() => drawWires(canvas));
    renderRows(); renderProblems();
    $('#runbar').textContent = ''; $('#runbar').append(h('span', {class: 'muted', text: 'Zoomed out: ' + set.size + ' routines near ' + root0.program + '. Each is one node; a flow line runs from a routine to every routine that uses it. Click one to zoom in to its blocks.'}));
  }

  // ---------------------------------------------------------------- palette (right drawer / dock)
  const FAMS = ['flow', 'tests', 'piles', 'days', 'numbers', 'things'];
  function famLabel(f) { const r = (D.rows.families || []).find(x => x.family === f); return r ? r.says : f; }
  function renderPalette() {
    const pal = $('#palette'); pal.textContent = '';
    const tabs = S.mode === 'flows' ? ['flows', 'rows', 'walk'] : S.mode === 'filters' ? ['atoms', 'filters', 'rows', 'walk'] : S.mode === 'effects' ? ['channels', 'effects', 'rows', 'walk'] : ['words', 'programs', 'packs', 'rows', 'walk'];
    if (!tabs.includes(S.drawer)) S.drawer = tabs[0];
    const L = LOOKS[S.look];
    const bar = h('div', {class: 'tabs', role: 'tablist'});
    tabs.forEach(t => bar.append(h('button', {type: 'button', role: 'tab', 'aria-selected': String(S.drawer === t), dataset: {fx: 'tab', tab: t}, title: t,
      onclick: () => { if (S.drawer === t && S.open) S.open = false; else { S.drawer = t; S.open = true; } store.set('dblocks.drawer', S.drawer); store.set('dblocks.open', S.open ? '1' : '0'); renderPalette(); feel(S.open ? 'new block' : 'press', pal); }},
      L.palette === 'dock' ? h('span', {class: 'ico', text: {words: '◆', programs: '⌂', packs: '▦', rows: '≡', walk: '⌖', atoms: '⬡', filters: '⟦', channels: '∿', effects: '✦', flows: '⇶'}[t]}) : null, h('span', {class: 'tl', text: t}))));
    pal.append(bar);
    pal.dataset.open = S.open ? '1' : '0';
    const body = h('div', {class: 'pbody', role: 'tabpanel'});
    pal.append(body);
    if (!S.open) return;
    const search = h('input', {class: 'search', type: 'search', placeholder: 'search…', 'aria-label': 'search the palette'});
    search.addEventListener('keydown', e => e.stopPropagation());
    const list = h('div', {class: 'plist'});
    const fill = () => {
      const q = search.value.toLowerCase(); list.textContent = '';
      if (S.drawer === 'words') {
        FAMS.forEach(f => {
          const ws = Object.keys(D.words).filter(w => D.words[w].family === f && (!q || w.includes(q) || D.words[w].says.core.toLowerCase().includes(q)));
          if (!ws.length) return;
          const det = h('details', {open: q || f === 'flow' || L.palette === 'drawer' ? true : null}, h('summary', {dataset: {fam: f}}, famLabel(f) + ' (' + ws.length + ')'));
          ws.sort().forEach(w => det.append(pchip(w, f, D.words[w].says[voiceKey()], D.words[w].tier)));
          list.append(det);
        });
      } else if (S.drawer === 'programs' || S.drawer === 'packs') {
        const want = S.drawer === 'packs';
        const groups = {};
        D.programs.forEach(p => { if (!!p.pack !== want) return; if (q && !(p.program.includes(q) || p.scope.includes(q) || p.pack.includes(q))) return; (groups[want ? p.pack : (p.scope.split('/')[0] || 'everywhere')] = groups[want ? p.pack : (p.scope.split('/')[0] || 'everywhere')] || []).push(p); });
        Object.keys(groups).sort().forEach(g => {
          const det = h('details', {open: q ? true : null}, h('summary', {dataset: {fam: want ? 'dialect' : 'made'}}, g + ' (' + groups[g].length + ')'));
          if (want && D.packs[g]) det.append(h('p', {class: 'muted small', text: D.packs[g].says || ''}));
          groups[g].forEach(p => det.append(h('div', {class: 'prow'}, pchip(p.program, p.family, p.says[voiceKey()], p.scope),
            h('button', {type: 'button', class: 'mini', title: 'open ' + p.program + ' at ' + p.scope, onclick: () => openProgram(p)}, 'open'))));
          list.append(det);
        });
      } else if (S.drawer === 'rows') {
        list.append(h('p', {class: 'muted small', text: S.mode === 'programs' ? 'The step rows are the program. Blocks are drawn from them; every edit changes them.' : 'The row under the blocks.'}),
          h('pre', {id: 'rowsOut', class: 'rows'}), h('div', {class: 'btns'},
            h('button', {type: 'button', class: 'mini', onclick: copyRows}, 'copy'), S.mode === 'programs' ? h('button', {type: 'button', class: 'mini', onclick: downloadRows}, 'download for blocks.py run') : null),
          h('h4', {text: 'Read back'}), h('div', {id: 'saysOut', class: 'says'}));
      } else if (S.drawer === 'walk') {
        list.append(h('p', {class: 'muted small', text: 'Where blocks would have served our semantic layers better (rows/walk.csv).'}));
        (D.rows.walk || []).filter(r => !q || JSON.stringify(r).toLowerCase().includes(q)).forEach(r => list.append(h('details', {class: 'walk'},
          h('summary', {}, h('b', {text: r.id + ' '}), r.place, h('span', {class: 'verdict', dataset: {v: r.verdict.split(' ')[0]}, text: r.verdict})),
          h('p', {}, h('b', {text: 'Now: '}), r.now), h('p', {}, h('b', {text: 'As blocks: '}), r.block_version), h('p', {}, h('b', {text: 'Gain: '}), r.gain), h('p', {class: 'muted'}, h('b', {text: 'Cost: '}), r.cost), h('p', {class: 'muted small', text: r.files}))));
      } else if (S.drawer === 'atoms') {
        (D.filter_atoms || []).forEach(r => list.append(h('div', {class: 'pchip', tabindex: '0', dataset: {fam: 'tests', grab: 'atom', atom: r.atom, fx: 'chip'}, title: r.why}, h('b', {text: r.atom.replace('_', ' ')}), ' ' + r.says.replace(/\{(\w+)\}/g, '▢'))));
        ['and', 'or', 'not'].forEach(j => list.append(h('div', {class: 'pchip', tabindex: '0', dataset: {fam: j === 'not' ? 'flow' : 'tests', grab: 'join', join: j, fx: 'chip'}}, (D.filter_joins.find(x => x.join === j) || {}).says)));
      } else if (S.drawer === 'filters') {
        D.filters.forEach((f, i) => { if (q && !f.text.toLowerCase().includes(q)) return; list.append(h('button', {type: 'button', class: 'prow pick' + (i === S.filter ? ' on' : ''), onclick: () => { S.filter = i; S.ftree = null; render(); }}, h('code', {text: f.text}))); });
      } else if (S.drawer === 'flows') {
        D.flows.forEach((f, i) => { if (q && !(f.title + f.flow).toLowerCase().includes(q)) return; list.append(h('button', {type: 'button', class: 'prow pick' + (i === S.flow ? ' on' : ''), onclick: () => { S.flow = i; render(); }}, f.title, h('span', {class: 'verdict', dataset: {v: f.verdict.split(' ')[0] === 'nodes' ? 'finding' : 'built'}, text: f.verdict}))); });
      } else if (S.drawer === 'channels') {
        (D.feel.channels || []).forEach(c => list.append(h('div', {class: 'pchip', tabindex: '0', dataset: {fam: 'numbers', grab: 'channel', ch: c.channel, fx: 'chip'}, title: c.why}, 'set ' + c.channel + (c.unit ? ' (' + c.unit + ')' : ''))));
      } else if (S.drawer === 'effects') {
        D.effects.forEach((e, i) => { if (q && !(e.pattern + e.label).toLowerCase().includes(q)) return; list.append(h('button', {type: 'button', class: 'prow pick' + (i === S.effect ? ' on' : ''), onclick: () => { S.effect = i; S.etree = null; render(); }}, e.label, h('span', {class: 'muted small', text: ' ' + e.status}))); });
      }
    };
    search.addEventListener('input', fill);
    if (!['rows', 'walk'].includes(S.drawer)) body.append(search);
    body.append(list);
    fill();
  }
  function pchip(w, fam, says, note) {
    return h('div', {class: 'pchip', tabindex: '0', dataset: {fam, grab: 'word', word: w, fx: 'chip'}, title: (D.words[w] ? D.words[w].why : note || '') + '\n' + (says || '').replace(/\*/g, '')},
      h('span', {class: 'pw', text: w}), note === 'high' ? h('span', {class: 'tier', text: 'High'}) : null);
  }
  function copyRows() { const t = $('#rowsOut').textContent; try { navigator.clipboard.writeText(t); } catch (e) {} say('Rows copied'); feel('rows saved', $('#rowsOut')); }
  function downloadRows() {
    const head = [S.prog.program, S.prog.scope, 0, S.prog.takes.join('|'), S.prog.gives.join('|'), JSON.stringify(Object.fromEntries(S.prog.takes.map(t => [t, null])))].map(csvCell).join(',');
    const text = $('#rowsOut').textContent.split('\n'); text.splice(1, 0, head);
    const a = h('a', {href: URL.createObjectURL(new Blob([text.join('\n') + '\n'], {type: 'text/csv'})), download: S.prog.program.replace(/\W+/g, '-') + '.csv'});
    document.body.append(a); a.click(); a.remove(); feel('rows saved', $('#rowsOut'));
  }

  // ---------------------------------------------------------------- drag and drop (pointer, touch and keyboard)
  let drag = null;
  function payloadOf(el) {
    const g = el.dataset.grab;
    if (g === 'word') return {kind: C.findProgram(el.dataset.word, S.prog.scope) && !D.words[el.dataset.word] ? 'word' : 'word', word: el.dataset.word, label: el.dataset.word};
    if (g === 'ref') return {kind: 'ref', name: el.dataset.out || el.dataset.ref, label: el.dataset.out || el.dataset.ref};
    if (g === 'step') return {kind: 'step', name: el.dataset.step, label: el.dataset.step};
    if (g === 'atom') return {kind: 'atom', atom: el.dataset.atom, label: el.textContent};
    if (g === 'join') return {kind: 'join', join: el.dataset.join, label: el.textContent};
    if (g === 'fnode') return {kind: 'fnode', path: el.dataset.fpath, label: el.textContent.slice(0, 30)};
    if (g === 'channel') return {kind: 'channel', ch: el.dataset.ch, label: el.textContent};
    return null;
  }
  function targetAt(x, y, p) {
    const el = document.elementFromPoint(x, y); if (!el) return null;
    if (S.mode === 'programs') {
      const slot = el.closest('.slot'); if (slot && p.kind !== 'step') return {el: slot, kind: 'slot'};
      const card = el.closest('.card'); if (card && (p.kind === 'step' || p.kind === 'word')) return {el: card, kind: 'before'};
      const end = el.closest('[data-drop="end"]'); if (end && (p.kind === 'step' || p.kind === 'word')) return {el: end, kind: 'end'};
    } else if (S.mode === 'filters') {
      const g = el.closest('[data-drop="fgroup"]'); if (g && ['atom', 'join', 'fnode'].includes(p.kind)) return {el: g, kind: 'fgroup'};
    } else if (S.mode === 'effects') {
      const g = el.closest('[data-drop="effect"]'); if (g && p.kind === 'channel') return {el: g, kind: 'effect'};
    }
    return null;
  }
  function wouldFit(t, p) {
    if (!t) return false;
    if (t.kind === 'slot') {
      const info = C.wordInfo(t.el.dataset.step ? S.steps.find(s => s.name === t.el.dataset.step).word : '', S.prog.scope);
      return !!info && slotAccepts(info.takes[+t.el.dataset.i], p);
    }
    if (t.kind === 'effect') return !C.effectRefusals(S.etree, {ch: p.ch}).length;
    if (t.kind === 'fgroup' && p.kind === 'fnode') { const dst = t.el.dataset.fpath; return !(dst + '.').startsWith(p.path + '.') || p.path === ''; }
    return true;
  }
  function drop(t, p) {
    if (!t) return false;
    if (!wouldFit(t, p)) return refuse(t, p);
    if (t.kind === 'slot') {
      const r = fillSlot(t.el.dataset.step, +t.el.dataset.i, p);
      if (r === 'order') return refuse(t, p, p.name + ' is made after ' + t.el.dataset.step + ': move it above first, so the rows keep reading top to bottom.');
      if (!r) return refuse(t, p);
    } else if (t.kind === 'before' || t.kind === 'end') {
      const before = t.kind === 'before' ? t.el.dataset.step : null;
      if (p.kind === 'step') { const r = moveStep(p.name, before); if (r !== true) return refuse(t, p, r); }
      else if (p.kind === 'word') addStep(p, before);
    } else if (t.kind === 'fgroup') {
      const dst = t.el.dataset.fpath ? t.el.dataset.fpath.split('.').map(Number) : [];
      let node;
      if (p.kind === 'atom') node = {t: 'atom', atom: p.atom, text: '', parts: {}};
      else if (p.kind === 'join') node = {t: p.join, kids: []};
      else { const src = p.path ? p.path.split('.').map(Number) : []; if (!src.length) return false; const par = fget(src.slice(0, -1)); node = par.kids.splice(src[src.length - 1], 1)[0];
        // the destination path may have shifted when the piece left an earlier sibling
        const same = src.slice(0, -1).join('.'), dpre = dst.slice(0, src.length - 1).join('.');
        if (dst.length >= src.length && same === dpre && dst[src.length - 1] > src[src.length - 1]) dst[src.length - 1]--; }
      const g = fget(dst); if (g.t === 'not' && g.kids.length) { g.kids = [{t: 'and', kids: g.kids.concat([node])}]; } else g.kids.push(node);
      if (node.t === 'atom' && !node.text) node.text = C.atomText(node);
      fTidy();
    } else if (t.kind === 'effect') {
      S.etree[t.el.dataset.list].push({ch: p.ch, v: '1'});
    }
    render();
    const landed = t.kind === 'slot' ? $('.slot[data-step="' + cssq(t.el.dataset.step) + '"][data-i="' + t.el.dataset.i + '"]') : $('#canvas');
    feel('drop that fits', landed && landed.firstElementChild || landed);
    say('Placed ' + p.label);
    return true;
  }
  function refuse(t, p, why) {
    const slot = t && t.el && t.el.dataset.slot;
    const msg = why || (t.kind === 'effect' ? C.effectRefusals(S.etree, {ch: p.ch}).map(x => x.element + ' never takes ' + x.channel + ': ' + x.why).join(' ')
      : slot ? p.label + ' gives ' + payloadGives(p) + '; this slot takes ' + slot + '. ' + C.fitsWhy(slot) : 'That does not fit here.');
    toast(msg, 'refuse');
    if (t && t.el) { t.el.dataset.fx = t.el.dataset.fx || 'tile'; feel('refused', t.el); }
    say('Refused: ' + msg);
    return false;
  }
  function toast(msg, kind) {
    const el = h('div', {class: 'toast ' + (kind || ''), role: 'status', dataset: {fx: 'toast'}}, msg);
    $('#toasts').append(el); setTimeout(() => el.remove(), 6000);
  }
  document.addEventListener('pointerdown', e => {
    const src = e.target.closest('[data-grab]'); if (!src || e.button !== 0 || e.target.closest('input,button,select,summary')) return;
    if (src.dataset.grab === 'step' && !e.target.closest('.nm') && e.target.closest('.slot')) return;
    const p = payloadOf(src); if (!p) return;
    drag = {p, x: e.clientX, y: e.clientY, src, on: false, ghost: null, t: null};
  });
  document.addEventListener('pointermove', e => {
    if (!drag) return;
    if (!drag.on && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 5) return;
    if (!drag.on) { drag.on = true; drag.ghost = h('div', {class: 'ghost', dataset: {fam: drag.src.dataset.fam || 'things'}}, drag.p.label); document.body.append(drag.ghost); feel('pick up', drag.ghost); document.body.classList.add('dragging'); }
    drag.ghost.style.transform = 'translate(' + (e.clientX + 8) + 'px,' + (e.clientY + 8) + 'px)';
    const t = targetAt(e.clientX, e.clientY, drag.p);
    if (drag.t && (!t || t.el !== drag.t.el)) drag.t.el.classList.remove('hot', 'cold');
    drag.t = t;
    if (t) { const ok = wouldFit(t, drag.p); t.el.classList.toggle('hot', ok); t.el.classList.toggle('cold', !ok); drag.ghost.dataset.ok = ok ? '1' : '0'; }
  });
  document.addEventListener('pointerup', () => {
    if (!drag) return; const d = drag; drag = null;
    document.body.classList.remove('dragging');
    if (d.ghost) d.ghost.remove();
    if (d.t) d.t.el.classList.remove('hot', 'cold');
    if (d.on) drop(d.t, d.p);
  });
  // keyboard: Enter on a palette piece or a name picks it up; Enter on a slot, card or group puts it down; Esc lets go
  document.addEventListener('keydown', e => {
    if (e.target.matches('input,select,textarea')) return;
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); e.shiftKey ? redo() : undo(); return; }
    if (S.mode === 'filters' && !S.hold && fKey(e)) { e.preventDefault(); return; }
    if (e.key === 'Escape' && S.hold) { S.hold = null; document.body.classList.remove('holding'); say('Let go'); return; }
    if ((e.key === 'Delete' || e.key === 'Backspace') && S.mode === 'programs') { const b = e.target.closest('.blk[data-step]'); if (b) { e.preventDefault(); removeStep(b.dataset.step); render(); say(b.dataset.step + ' removed'); return; } }
    if (e.key === 'Enter' || e.key === ' ') {
      const src = e.target.closest('[data-grab]');
      if (S.hold) {
        const el = e.target.closest('.slot,.card,[data-drop]');
        if (el) { e.preventDefault(); const t = el.classList.contains('slot') ? {el, kind: 'slot'} : el.dataset.drop === 'end' ? {el, kind: 'end'} : el.dataset.drop === 'fgroup' ? {el, kind: 'fgroup'} : el.dataset.drop === 'effect' ? {el, kind: 'effect'} : {el, kind: 'before'};
          const p = S.hold; S.hold = null; document.body.classList.remove('holding'); drop(t, p); return; }
      }
      if (src && !e.target.matches('button')) { e.preventDefault(); S.hold = payloadOf(src); document.body.classList.add('holding'); say('Holding ' + S.hold.label + '. Move to a slot, card or group and press Enter; Escape lets go.'); feel('pick up', src); }
    }
    if (S.mode === 'programs' && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) {
      const cards = $$('.card'), i = cards.indexOf(e.target.closest('.card'));
      if (i >= 0) { e.preventDefault(); const n = cards[Math.max(0, Math.min(cards.length - 1, i + (e.key === 'ArrowDown' ? 1 : -1)))]; n.focus(); }
    }
  });
  // take A: a card's flow lines show while it is hovered or focused
  ['pointerover', 'focusin'].forEach(ev => document.addEventListener(ev, e => {
    if (S.mode !== 'programs' || LOOKS[S.look].wires !== 'hover') return;
    const c = e.target.closest && (e.target.closest('.card') || e.target.closest('.hat')); const cv = $('#canvas'); if (c && cv) drawWires(cv, c);
  }));

  // ---------------------------------------------------------------- top bar and whole page
  function render() {
    const canvas = $('#canvas'); canvas.textContent = '';
    $$('[data-pick-mode]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.pickMode === S.mode)));
    $$('[data-pick-voice]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.pickVoice === S.voice)));
    renderPalette();
    if (!$('#rowsOut')) { const hid = h('div', {hidden: true}, h('pre', {id: 'rowsOut'}), h('div', {id: 'saysOut'})); $('#palette').append(hid); }
    $('#title').textContent = S.mode === 'programs' ? S.prog.program + (S.prog.scope ? '  ·  ' + S.prog.scope : '') : S.mode === 'filters' ? 'Key-set filter' : S.mode === 'flows' ? 'Workflow: ' + (D.flows[S.flow] || D.flows[0]).title : 'Effect: ' + D.effects[S.effect].label;
    $$('[data-zoom]').forEach(b => { b.hidden = S.mode !== 'programs'; b.setAttribute('aria-pressed', String((S.zoom || 'steps') === b.dataset.zoom)); });
    if (S.mode === 'programs') (S.zoom === 'routines' ? renderRoutines : renderProgram)(canvas); else if (S.mode === 'filters') renderFilter(canvas); else if (S.mode === 'flows') renderFlow(canvas); else renderEffect(canvas);
    if (FX) FX.bind(document);
    $$('.card', canvas).forEach((c, i) => { if (!c.dataset.seen) { c.dataset.seen = '1'; } });
  }
  function boot() {
    const last = store.get('dblocks.prog', ''), [pn, ps] = last.split('\u0000');
    const start = C.findProgram(pn, ps) || D.programs.find(p => p.program === 'pour big into small') || D.programs[0];
    $$('[data-pick-look]').forEach(b => b.addEventListener('click', () => { S.look = b.dataset.pickLook; store.set('dblocks.look', S.look); S.open = S.look === 'a'; store.set('dblocks.open', S.open ? '1' : '0'); applyLook(); render(); }));
    $$('[data-pick-mode]').forEach(b => b.addEventListener('click', () => { S.mode = b.dataset.pickMode; store.set('dblocks.mode', S.mode); render(); }));
    $$('[data-pick-voice]').forEach(b => b.addEventListener('click', () => { S.voice = b.dataset.pickVoice; store.set('dblocks.voice', S.voice); render(); }));
    const snd = $('#sound'); const showSnd = () => { snd.setAttribute('aria-pressed', String(!!(FX && FX.sound))); snd.textContent = FX && FX.sound ? '♪ on' : '♪ off'; };
    snd.addEventListener('click', () => { if (FX) FX.setSound(!FX.sound); showSnd(); if (FX && FX.sound) FX.tone('tap', snd); }); showSnd();
    const rm = $('#reduce'); const showRm = () => rm.setAttribute('aria-pressed', String(document.body.dataset.fxReduced === '1'));
    if (store.get('dblocks.reduce', '0') === '1') document.body.dataset.fxReduced = '1';
    rm.addEventListener('click', () => { const on = document.body.dataset.fxReduced !== '1'; document.body.dataset.fxReduced = on ? '1' : '0'; store.set('dblocks.reduce', on ? '1' : '0'); showRm(); }); showRm();
    $$('[data-zoom]').forEach(b => b.addEventListener('click', () => { S.zoom = b.dataset.zoom; render(); feel('press', b); }));
    S.filter = D.filters.reduce((best, f, i) => (JSON.stringify(f.tree).length > JSON.stringify(D.filters[best].tree).length && f.tree.t !== 'atom' ? i : best), 0);
    $('#undo').addEventListener('click', undo); $('#redo').addEventListener('click', redo);
    $('#reset').addEventListener('click', () => { if (S.mode === 'programs') openProgram(C.findProgram(S.prog.program, S.prog.scope) || S.prog); else if (S.mode === 'filters') { S.ftree = null; render(); } else { S.etree = null; render(); } });
    window.addEventListener('resize', () => { const cv = $('#canvas'); if (cv && S.mode === 'programs') drawWires(cv); });
    $('#canvas').addEventListener('scroll', () => { const cv = $('#canvas'); if (LOOKS[S.look].wires === 'always') drawWires(cv); });
    applyLook();
    S.prog = start; openProgram(start);
    $('#stats').textContent = D.programs.length + ' programs · ' + Object.keys(D.words).length + ' words · ' + Object.keys(D.packs).length + ' packs · ' + D.filters.length + ' filters · ' + D.effects.length + ' effects';
  }
  root.DB_UI = {S, render, openProgram, drop, fillSlot, addStep, removeStep, moveStep, renameStep, undo, targetAt, refuse, fget, playEffect};
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})(typeof window !== 'undefined' ? window : globalThis);
