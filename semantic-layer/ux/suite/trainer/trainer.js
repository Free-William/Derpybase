/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.

   The coach: the suite's AI as a visible trainer (Will, 2026-12-24). Three promises:
   1. The AI works the suite the way a person does. A plan is a list of steps (rows/verbs.csv), and each step is a list of
      ordinary moves on the real controls (rows/moves.csv): open a menu, pick a card, drag a chip onto a shelf, tick a box.
      A drag is sent as the same pointer events a mouse sends, so app.js's own drag and drop runs; only if that drop is
      refused does it fall back to the same dropOn() the mouse ends in, and the step says so.
   2. It works fast, then lets you rewind. Every step keeps the state before and after it, so you can jump to any step,
      replay from there at a pace you can follow (a ghost cursor or a filmstrip, rows/styles.csv), or take your turn:
      the coach points at the control and waits for you to do it.
   3. The same steps read as code. The Code tab shows each step as a Derpish sentence and the workbook rows it changes,
      exports both as plain text, and lets you edit the rows and apply them directly, with no buttons pressed.
   The chat floats and gets out of the way: a bubble or an edge tab (rows/styles.csv) that goes back to rest when idle.
   Which planner writes the steps is a row too (rows/brains.csv): rules by default, a small model where there is one,
   or an outside AI over the sandbox's MCP door (?pilot=CODE), whose steps play here, visibly, the same way. */
(function () {
  'use strict';
  var T = window.TRAINER_ROWS, S = window.SUITE, A = window.SUITE_APP;
  if (!T || !S || !A) return;
  var R = S.R, st = A.st, qs = new URLSearchParams(A.search0 || location.search);   /* search0: the address before the first paint rewrote it */
  var TUNE = {}; T.tune.forEach(function (r) { TUNE[r.key] = isNaN(+r.value) ? r.value : +r.value; });
  var VERB = {}; T.verbs.forEach(function (v) { VERB[v.verb] = v; v.argl = v.args ? v.args.split('|') : []; });
  var MOVES = {}; T.moves.forEach(function (m) { (MOVES[m.verb] = MOVES[m.verb] || []).push(m); });
  Object.keys(MOVES).forEach(function (k) { MOVES[k].sort(function (a, b) { return +a.n - +b.n; }); });
  var store = {
    get: function (k, d) { try { var v = localStorage.getItem(k); return v == null ? d : v; } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) { } }
  };
  function styleOf(part) { var want = qs.get(part === 'coach' ? 'coach' : 'replay') || store.get('trainer.' + part, ''); var ok = T.styles.filter(function (s) { return s.part === part; }); return (ok.filter(function (s) { return s.style === want; })[0] || ok.filter(function (s) { return s.default === '1'; })[0]).style; }
  var ui = { coach: styleOf('coach'), replay: styleOf('replay') };
  function calm() { return !!st.calm; }
  function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function frame() { return new Promise(function (r) { requestAnimationFrame(function () { r(); }); }); }
  function h(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  function cue(name) { if (window.FEEL) try { window.FEEL.play(name, { force: true }); } catch (e) { } }

  /* ---- the familiar shell: File first, Help last (rows/shell.csv), plus Edit and Help items (rows/menu.csv) ---- */
  window.SUITE_MENU_ORDER = T.shell.slice().sort(function (a, b) { return +a.order - +b.order; }).map(function (r) { return r.menu; });
  T.menu.forEach(function (m) { if (!R.menu.some(function (x) { return x.menu === m.menu && x.item === m.item; })) R.menu.push(m); });

  /* ---- labels for the placeholders a sentence or caption uses ---- */
  function shelfLabel(slot) { var n = document.querySelector('.shelf[data-slot="' + slot + '"] .sname'); return n ? n.textContent : ({ x: 'Columns', y: 'Rows', color: 'Colour', pages: 'Pages', size: 'Size', detail: 'Label' }[slot] || slot); }
  function fieldLabel(ds, f) { var d = S.fieldOf(ds, f); return d ? d.label : f; }
  function fill(t, a, ds) {
    return String(t || '').replace(/\{(\w+)\}/g, function (_, k) {
      if (k === 'ds_label') return (S.byId('datasets', a.ds) || {}).title || a.ds;
      if (k === 'viz_label') return (S.byId('viz', a.viz) || {}).title || a.viz;
      if (k === 'field_label') return fieldLabel(ds, a.field);
      if (k === 'shelf_label') return shelfLabel(a.shelf);
      if (k === 'look_label') return (S.byId('looks', a.look) || {}).title || a.look;
      return a[k] == null ? '' : a[k];
    });
  }

  /* ---- finding a control: "css" or "css @ text" (the element whose own text is that text) ---- */
  function norm(s) { return String(s || '').replace(/\s+/g, ' ').trim().toLowerCase(); }
  function visible(e) { var r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }
  function find(spec) {
    var at = spec.indexOf(' @ '), css = at < 0 ? spec : spec.slice(0, at), text = at < 0 ? null : norm(spec.slice(at + 3));
    var list = [].slice.call(document.querySelectorAll(css));
    if (text != null) list = list.filter(function (e) { var own = e.querySelector('span') ? e.querySelector('span').textContent : e.textContent; var o = norm(own).replace(/^[●○]\s*/, ''); return o === text || o.indexOf(text) === 0; });
    return list.filter(visible)[0] || list[0] || null;
  }
  function centre(e) { var r = e.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, r: r }; }

  /* ---- the ghost cursor, spotlight and caption (cinema), or a pulse on the control (film) ---- */
  var ghost, spot, cap, pos = { x: innerWidth - 80, y: innerHeight - 80 };
  function overlays() {
    if (ghost) return;
    ghost = h('div', 'tr-ghost', null, document.body); ghost.setAttribute('aria-hidden', 'true');
    ghost.innerHTML = '<svg viewBox="0 0 24 24" width="26" height="26"><path d="M4 2l15 10-7 1.6L9 21z" fill="currentColor" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/></svg>';
    spot = h('div', 'tr-spot', null, document.body); spot.setAttribute('aria-hidden', 'true');
    cap = h('div', 'tr-cap', null, document.body); cap.setAttribute('role', 'status'); cap.setAttribute('aria-live', 'polite');
  }
  function hideOverlays() { if (!ghost) return; ghost.classList.remove('on'); spot.classList.remove('on'); cap.classList.remove('on'); document.querySelectorAll('.tr-hit').forEach(function (n) { n.classList.remove('tr-hit'); }); }
  async function point(el, text, ms, press) {
    overlays();
    var c = centre(el), quick = ms < 120 || calm();
    document.querySelectorAll('.tr-hit').forEach(function (n) { n.classList.remove('tr-hit'); });
    if (ui.replay === 'cinema') {
      ghost.classList.add('on'); ghost.style.transitionDuration = (quick ? 0 : ms) + 'ms';
      ghost.style.transform = 'translate(' + c.x + 'px,' + c.y + 'px)'; pos = { x: c.x, y: c.y };
      spot.style.transitionDuration = (quick ? 0 : Math.round(ms * 0.8)) + 'ms';
      spot.style.transform = 'translate(' + (c.r.left - 6) + 'px,' + (c.r.top - 6) + 'px)'; spot.style.width = (c.r.width + 12) + 'px'; spot.style.height = (c.r.height + 12) + 'px'; spot.classList.add('on');
      if (text) { cap.textContent = text; cap.style.transform = 'translate(' + Math.min(innerWidth - 300, Math.max(8, c.r.left)) + 'px,' + (c.r.bottom + 12 > innerHeight - 60 ? c.r.top - 46 : c.r.bottom + 12) + 'px)'; cap.classList.add('on'); }
    } else {
      el.classList.add('tr-hit');
      if (text) film.say(text);
    }
    await sleep(quick ? Math.max(ms, 16) : ms);
    if (press && ui.replay === 'cinema') { ghost.classList.add('press'); setTimeout(function () { ghost && ghost.classList.remove('press'); }, 160); }
  }

  /* ---- the moves: the only code that touches controls ---- */
  function pev(type, x, y, target) {
    var o = { bubbles: true, cancelable: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, pointerId: 77, pointerType: 'mouse', isPrimary: true };
    (target || document.elementFromPoint(x, y) || document).dispatchEvent(new PointerEvent(type, o));
  }
  function payloadOf(src) { var p = { field: src.dataset.field }; var sh = src.closest('.shelf'); if (sh) p.from = sh.dataset.slot; return p; }
  async function doMove(m, a, ds, ms, rec) {
    var t = fill(m.target, a, ds), cap0 = fill(m.caption, a, ds);
    if (m.move === 'ensure') {
      if (m.target === 'menu') { document.body.classList.add('menu-on'); await frame(); }
      if (m.target === 'panel' && st.panel !== 'open') { var rt = document.getElementById('rail-toggle'); await point(rt, cap0, ms, true); rt.click(); await sleep(calm() ? 0 : 280); }
      return { move: m.move, target: m.target, how: 'ui' };
    }
    if (m.move === 'wait') { await sleep(+m.target || ms); return { move: 'wait', how: 'ui' }; }
    var el = find(t);
    if (!el) throw new Error('could not find ' + (cap0 || t) + ' on the screen');
    if (el.scrollIntoView) el.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    if (m.move === 'click') { await point(el, cap0, ms, true); el.click(); await frame(); return { move: 'click', target: t, how: 'ui' }; }
    if (m.move === 'tick') {
      await point(el, cap0, ms, true); var box = el.querySelector('input[type=checkbox]') || el;
      if (!box.checked) box.click(); await frame(); return { move: 'tick', target: t, how: 'ui' };
    }
    if (m.move === 'drag') {
      var to = find(fill(m.to, a, ds)); if (!to) throw new Error('could not find where to drop: ' + fill(m.to, a, ds));
      var c0 = centre(el); await point(el, cap0, ms, true);
      var before = A.snap();
      document.body.classList.add('tr-moving');
      pev('pointerdown', c0.x, c0.y, el); pev('pointermove', c0.x + 14, c0.y + 6);
      var c1 = centre(to), n = calm() || ms < 120 ? 2 : 10;
      for (var i = 1; i <= n; i++) {
        var x = c0.x + (c1.x - c0.x) * i / n, y = c0.y + (c1.y - c0.y) * i / n;
        pev('pointermove', x, y);
        if (ui.replay === 'cinema' && ghost) { ghost.style.transitionDuration = '0ms'; ghost.style.transform = 'translate(' + x + 'px,' + y + 'px)'; }
        await sleep(Math.max(8, ms / n));
      }
      pev('pointerup', c1.x, c1.y);
      document.body.classList.remove('tr-moving');
      await frame();
      if (A.snap() === before && !document.getElementById('fdlg')) {   /* the synthetic drop did nothing (covered, off screen): end the same way the mouse does, and say so */
        A.dropOn(to, payloadOf(el)); rec.fallback = true;
        return { move: 'drag', target: t, to: fill(m.to, a, ds), how: 'dropOn' };
      }
      return { move: 'drag', target: t, to: fill(m.to, a, ds), how: 'ui' };
    }
    throw new Error('unknown move ' + m.move);
  }

  /* ---- checks: did the step do what it says? (rows/verbs.csv expect) ---- */
  function slotHas(slot, f) { return String(st.enc[slot] || '').split(',').indexOf(f) >= 0; }
  var CHECK = {
    ds_is: function (ds) { return st.ds === ds; },
    viz_is: function (v) { return st.viz === v; },
    enc_has: function (slot, f) { return slot === 'pages' ? !!(st.ext && st.ext.pages && st.ext.pages.f === f) : slotHas(slot, f); },
    enc_empty: function (slot) { return !st.enc[slot] || st.enc[slot] === '-'; },
    filter_only: function (f, v) { return (st.filters || []).some(function (x) { return (x[0] === 'in' && x[1] === f && x[2].length === 1 && String(x[2][0]) === String(v)) || (x.length === 2 && x[0] === f && String(x[1]) === String(v)); }); },
    no_filters: function () { return !(st.filters || []).length; },
    pages_is: function (f) { return !!(st.ext && st.ext.pages && st.ext.pages.f === f); },
    look_is: function (l) { return st.look === l; }
  };
  function passes(v, a) { if (!v.expect) return true; var p = v.expect.split(' '), fn = CHECK[p[0]]; return fn ? !!fn.apply(null, p.slice(1).map(function (t) { return fill(t, a, st.ds); })) : true; }
  async function settled() { for (var i = 0; i < 100 && document.body.classList.contains('loading'); i++) await sleep(50); await frame(); }

  /* ---- ledgers: every run, its steps, and the state around each ---- */
  var ledgers = [], cur = null, busy = false;
  try { ledgers = JSON.parse(sessionStorage.getItem('trainer.ledgers') || '[]'); } catch (e) { ledgers = []; }
  function keep() { try { sessionStorage.setItem('trainer.ledgers', JSON.stringify(ledgers.slice(-TUNE.keep_ledgers))); } catch (e) { } }
  function says(stp) { return fill(VERB[stp.verb].says, stp.args, stp.ds); }
  function plainOf(stp) { return fill(VERB[stp.verb].plain, stp.args, stp.ds || st.ds); }

  async function runStep(stp, ms) {
    var v = VERB[stp.verb]; stp.moves = []; stp.ds = st.ds;
    if (!v) { stp.ok = false; stp.why = 'no such step: ' + stp.verb; return false; }
    var miss = v.argl.filter(function (k) { return stp.args[k] == null || stp.args[k] === ''; });
    if (miss.length) { stp.ok = false; stp.why = 'missing ' + miss.join(', '); return false; }
    stp.before = A.snap();
    try {
      for (var i = 0; i < MOVES[stp.verb].length; i++) { stp.moves.push(await doMove(MOVES[stp.verb][i], stp.args, st.ds, ms, stp)); await settled(); }
    } catch (e) { stp.ok = false; stp.why = e.message; var dlg = document.getElementById('fdlg'); if (dlg) dlg.remove(); return false; }
    await settled();
    stp.ok = passes(v, stp.args); if (!stp.ok) stp.why = 'the step ran but ' + fill(v.says, stp.args, stp.ds).replace(/\*/g, '') + ' is not true afterwards';
    stp.after = A.snap(); stp.said = says(stp);
    if (ms >= 120) await sleep(calm() ? 0 : TUNE.dwell_ms);
    return stp.ok;
  }
  async function run(plan, opts) {
    if (busy) return null; busy = true; opts = opts || {};
    var led = { id: Date.now().toString(36), ask: plan.ask || '', say: plan.say || '', brain: plan.brain || 'rules', from: plan.from || 'you', at: new Date().toISOString(), start: A.snap(), steps: plan.steps.map(function (s, i) { return { n: i + 1, verb: s.verb, args: s.args || {} }; }) };
    cur = led; ledgers.push(led); coach.status('working'); cue('start'); document.body.classList.add('tr-running');
    var ms = opts.ms || TUNE.ff_ms;
    for (var i = 0; i < led.steps.length; i++) {
      film.draw(led, i); steps.draw(led, i);
      if (!(await runStep(led.steps[i], ms))) { led.stopped = i + 1; break; }
    }
    led.end = A.snap(); led.done = !led.stopped; keep(); hideOverlays(); document.body.classList.remove('tr-running');
    film.draw(led, led.steps.length); steps.draw(led, led.steps.length - 1); code.draw(led); coach.status('');
    cue(led.done ? 'done' : 'refuse');
    busy = false; return led;
  }
  /* rewind: the state after step k (0 = before the first) */
  function goTo(led, k) { if (busy || !led) return; A.restore(k <= 0 ? led.start : (led.steps[k - 1].after || led.steps[k - 1].before || led.start)); film.draw(led, k); steps.draw(led, k - 1); hideOverlays(); }
  /* replay from step k at a pace you can follow, through the same controls */
  async function replay(led, k, oneOnly) {
    if (busy || !led) return; busy = true; document.body.classList.add('tr-running'); coach.status('replaying');
    k = Math.max(1, k || 1); A.restore(led.steps[k - 1].before || led.start); await settled();
    for (var i = k - 1; i < led.steps.length && led.steps[i].ok !== undefined; i++) {
      var s = led.steps[i], copy = { n: s.n, verb: s.verb, args: s.args }; film.draw(led, i); steps.draw(led, i);
      if (!(await runStep(copy, TUNE.play_ms))) { steps.note('Step ' + s.n + ' did not replay: ' + copy.why); break; }
      if (s.after && copy.after !== s.after) steps.note('Step ' + s.n + ' landed somewhere a little different this time (the data or layout changed).');
      if (oneOnly) break;
      if (paused) { break; }
    }
    paused = false; hideOverlays(); document.body.classList.remove('tr-running'); coach.status(''); busy = false; film.draw(led, led.steps.length); steps.draw(led, led.steps.length - 1);
  }
  var paused = false;
  /* your turn: the coach points at each control and waits for you to make the step true */
  var practice = null;
  async function teach(led, k) {
    if (!led || busy) return; k = Math.max(1, k || 1); var s = led.steps[k - 1]; if (!s) { coach.say('coach', 'That was every step. You did it.'); stopTeach(); cue('done'); return; }
    stopTeach(); A.restore(s.before || led.start); await settled();
    var v = VERB[s.verb], first = (MOVES[s.verb] || []).filter(function (m) { return m.move !== 'ensure'; }), idx = 0;
    if (st.panel !== 'open' && /panel|chip|tabs|vcard/.test(first.map(function (m) { return m.target; }).join(' '))) document.getElementById('rail-toggle').click();
    practice = { led: led, k: k, t: 0 }; document.body.classList.add('tr-practice');
    steps.draw(led, k - 1); film.draw(led, k - 1);
    coach.say('coach', 'Your turn, step ' + k + ' of ' + led.steps.length + ': ' + fill(v.person_does, s.args, s.ds) + '.');
    function show() {
      var m = first[Math.min(idx, first.length - 1)], el = m && find(fill(m.target, s.args, s.ds));
      if (el) point(el, 'Your turn: ' + fill(m.caption, s.args, s.ds), calm() ? 0 : 300, false);
    }
    show();
    practice.t = setInterval(function () {
      if (passes(v, s.args)) { clearInterval(practice.t); cue('done'); coach.say('coach', 'Yes! ' + fill(v.says, s.args, s.ds).replace(/\*/g, '')); var next = k + 1; setTimeout(function () { teach(led, next); }, calm() ? 0 : 700); return; }
      var m = first[idx], el = m && find(fill(m.target, s.args, s.ds));   /* move the pointer on once the person has done this part (a menu opened, a dialog showed) */
      var nm = first[idx + 1], nel = nm && find(fill(nm.target, s.args, s.ds));
      if (nel && visible(nel) && (!el || !visible(el) || m.move === 'click')) { idx++; show(); }
    }, TUNE.practice_poll_ms);
  }
  function stopTeach() { document.body.classList.remove('tr-practice'); if (practice) { clearInterval(practice.t); practice = null; hideOverlays(); } }

  /* ---- planners: words to steps (rows/brains.csv). Rules first; a model's steps must pass the same checks ---- */
  var STOP = { a: 1, an: 1, the: 1, me: 1, my: 1, to: 1, of: 1, on: 1, in: 1, it: 1, this: 1, that: 1, please: 1, can: 1, you: 1, show: 1, make: 1, give: 1, i: 1, want: 1, see: 1, put: 1, and: 1, with: 1, as: 1, chart: 1, view: 1, graph: 1, plot: 1, how: 1, what: 1, is: 1, are: 1, do: 1, for: 1 };
  function words(s) { return norm(s).match(/[a-z0-9%]+/g) || []; }
  function wordRows(role) { return T.words.filter(function (w) { return w.role === role; }); }
  function mentions(text, items, key) {   /* where each item is named in the text: [{item, at, len}] */
    var tw = words(text), out = [];
    items.forEach(function (it) {
      var ws = words(key(it)).filter(function (w) { return !STOP[w]; }); if (!ws.length) return;
      for (var i = 0; i < tw.length; i++) {
        var n = 0; while (n < ws.length && i + n < tw.length && (tw[i + n] === ws[n] || (ws[n].length > 3 && tw[i + n].replace(/s$/, '') === ws[n].replace(/s$/, '')))) n++;
        if (n === ws.length || (n >= 1 && n >= Math.ceil(ws.length * 0.6) && ws[0].length > 3)) { out.push({ item: it, at: i, len: n, full: n === ws.length }); break; }
      }
    });
    return out;
  }
  function best(list) { return list.sort(function (a, b) { return (b.full - a.full) || (b.len - a.len) || (a.at - b.at); })[0]; }
  function bestView(ds) { var ok = S.fits(ds).map(function (v) { return v.id; }); return ((S.byId('datasets', ds) || {}).best_for || '').split('|').filter(function (v) { return ok.indexOf(v) >= 0; })[0] || ok[0]; }
  async function planRules(text) {
    var tw = words(text), steps = [], ds = st.ds, why = [];
    if (/\b(clear|remove|take off|drop)\b.*\bfilters?\b/.test(norm(text))) return { steps: [{ verb: 'clear_filters', args: {} }], say: 'Clearing every filter.' };
    var lk = best(mentions(text, R.looks, function (l) { return l.title + ' look'; }).filter(function (m) { return m.full; }));
    if (lk && /\blook\b/.test(norm(text))) return { steps: [{ verb: 'set_look', args: { look: lk.item.id } }], say: 'Switching to the ' + lk.item.title + ' look.' };
    var dm = best(mentions(text, R.datasets.filter(function (d) { return d.id[0] !== '_'; }), function (d) { return d.title; }).filter(function (m) { return m.full || m.len >= 2; }));
    if (dm && dm.item.id !== ds) { steps.push({ verb: 'open_dataset', args: { ds: dm.item.id } }); ds = dm.item.id; }
    if (!S.isLoaded(ds)) { try { await S.load([ds]); } catch (e) { } }
    var fields = S.fieldsOf(ds), fm = mentions(text, fields, function (f) { return f.label; }).concat(mentions(text, fields, function (f) { return f.field.replace(/_/g, ' '); }));
    var seen = {}; fm = fm.sort(function (a, b) { return a.at - b.at || b.len - a.len; }).filter(function (m) { if (seen[m.item.field]) return false; seen[m.item.field] = 1; return true; });
    /* a value to keep: "only Hilltop", "just maths" */
    var filt = null;
    if (wordRows('cue').some(function (w) { return w.value === 'filter' && tw.indexOf(w.word) >= 0; })) {
      var rows = S.D[ds] || [];
      fields.filter(function (f) { return f.kind !== 'measure'; }).some(function (f) {
        var vals = {}; rows.forEach(function (r) { if (r[f.field] != null && r[f.field] !== '') vals[String(r[f.field])] = 1; });
        return Object.keys(vals).sort(function (a, b) { return b.length - a.length; }).some(function (v) { var vw = words(v); if (!vw.length) return false; var s = ' ' + tw.join(' ') + ' '; if (s.indexOf(' ' + vw.join(' ') + ' ') >= 0 && vw.join('').length > 2) { filt = { field: f.field, value: v }; return true; } });
      });
      if (!filt) fields.filter(function (f) { return f.kind !== 'measure'; }).some(function (f) {   /* "only Middle": a word that tells one value of a field apart from the rest */
        var vals = {}; rows.forEach(function (r) { if (r[f.field] != null && r[f.field] !== '') vals[String(r[f.field])] = 1; });
        var vs = Object.keys(vals), cnt = {}; vs.forEach(function (v) { words(v).forEach(function (w) { cnt[w] = (cnt[w] || 0) + 1; }); });
        var hit = vs.filter(function (v) { return words(v).some(function (w) { return cnt[w] === 1 && w.length > 3 && !STOP[w] && tw.indexOf(w) >= 0; }); });
        if (hit.length === 1) { filt = { field: f.field, value: hit[0] }; return true; }
      });
    }
    if (filt) fm = fm.filter(function (m) { return !(m.item.field === filt.field && !/\bby\b/.test(norm(text))); });
    /* the view: named, or kept, or the first that fits every field named */
    var vm = null; wordRows('viz').forEach(function (w) { var i = tw.indexOf(w.word); if (i >= 0 && (!vm || i < vm.at) && S.fit(ds, w.value)) vm = { viz: w.value, at: i }; });
    var named = vm ? vm.viz : null, viz = named || (ds !== st.ds ? bestView(ds) : st.viz);
    function slotsFor(vid) { return S.slotsOf(S.byId('viz', vid)); }
    function canHold(vid, list) { var sl = slotsFor(vid).map(function (s) { return s.kinds; }); return list.every(function (m) { return sl.some(function (k) { return k.indexOf(m.item.kind) >= 0; }); }); }
    if (!named && fm.length && !canHold(viz, fm)) { var alt = S.fits(ds).filter(function (v) { return canHold(v.id, fm); })[0]; if (alt) viz = alt.id; else why.push('no single view takes all of ' + fm.map(function (m) { return m.item.label; }).join(', ')); }
    if (viz !== (ds !== st.ds ? bestView(ds) : st.viz) || (named && named !== st.viz)) steps.push({ verb: 'show_view', args: { viz: viz } });
    /* each field to the shelf its words and kind suggest */
    var slots = slotsFor(viz), used = {};
    function cueBefore(m) { var c = null; for (var i = m.at - 1; i >= Math.max(0, m.at - 3); i--) { var w = wordRows('cue').filter(function (x) { return x.word === tw[i]; })[0]; if (w) { c = w.value; break; } } return c; }
    fm.forEach(function (m) {
      var f = m.item, c = cueBefore(m), pick = null;
      var fit = slots.filter(function (s) { return s.kinds.indexOf(f.kind) >= 0 && !used[s.slot]; });
      if (c === 'color') pick = fit.filter(function (s) { return s.slot === 'color'; })[0];
      if (c === 'pages') { steps.push({ verb: 'page_by', args: { field: f.field } }); return; }
      if (!pick && f.kind === 'measure') pick = fit.filter(function (s) { return s.slot === 'y'; })[0];
      if (!pick && f.kind === 'time') pick = fit.filter(function (s) { return s.slot === 'x'; })[0];
      if (!pick) pick = fit.filter(function (s) { return s.slot === 'x' || s.slot === 'rows' || s.slot === 'levels' || s.slot === 'from'; })[0] || fit[0];
      if (!pick) { why.push(f.label + ' has no free shelf on ' + S.byId('viz', viz).title); return; }
      used[pick.slot] = 1;
      if (!(ds === st.ds && viz === st.viz && slotHas(pick.slot, f.field))) steps.push({ verb: 'put_field', args: { field: f.field, shelf: pick.slot } });
    });
    if (filt) steps.push({ verb: 'filter_to', args: filt });
    var say = steps.length ? 'Here is how I would do it, in ' + steps.length + ' step' + (steps.length > 1 ? 's' : '') + ' you could do yourself.' : '';
    if (why.length) say += (say ? ' ' : '') + 'I left out: ' + why.join('; ') + '.';
    return { steps: steps, say: say };
  }
  function brainRow(id) { return T.brains.filter(function (b) { return b.brain === id; })[0] || T.brains[0]; }
  function brainNow() { var b = store.get('trainer.brain', ''); if (!b) b = /\.hf\.space$/.test(location.hostname) ? 'space' : 'rules'; return brainRow(b); }
  function prompt() {
    var ds = st.ds, verbs = T.verbs.map(function (v) { return '- ' + v.verb + (v.args ? '(' + v.argl.join(', ') + ')' : '()') + ': ' + v.person_does; }).join('\n');
    var fields = S.fieldsOf(ds).map(function (f) { return f.field + ': ' + f.kind + ', ' + f.label; }).join('; ');
    var shelves = S.fits(ds).map(function (v) { return v.id + ' [' + S.slotsOf(v).map(function (s) { return s.slot + '=' + s.kinds.join('/'); }).join(' ') + ']'; }).join('; ');
    var dss = R.datasets.filter(function (d) { return d.id[0] !== '_'; }).map(function (d) { return d.id + ' (' + d.title + ')'; }).join('; ');
    var state = 'dataset ' + ds + ', view ' + st.viz + ', shelves ' + JSON.stringify(st.enc) + ', filters ' + JSON.stringify(st.filters);
    return T.contract.map(function (c) { return c.line; }).join('\n').replace('{verbs}', verbs).replace('{fields}', fields).replace('{shelves}', shelves).replace('{datasets}', dss).replace('{state}', state);
  }
  function vet(steps) {   /* a model's steps pass the same checks as anyone's: known verb, its arguments, real names */
    var ok = [], held = [], ds = st.ds;
    (steps || []).forEach(function (s) {
      var v = VERB[s && s.verb]; if (!v) return held.push('unknown step ' + (s && s.verb));
      var a = {}; v.argl.forEach(function (k) { a[k] = s[k] != null ? String(s[k]) : s.args && s.args[k] != null ? String(s.args[k]) : ''; });
      if (a.ds) { if (!S.byId('datasets', a.ds)) return held.push('no dataset ' + a.ds); ds = a.ds; }
      if (a.field && !S.fieldOf(ds, a.field)) return held.push('no field ' + a.field + ' in ' + ds);
      if (a.viz && !S.byId('viz', a.viz)) return held.push('no view ' + a.viz);
      if (a.look && !S.byId('looks', a.look)) return held.push('no look ' + a.look);
      ok.push({ verb: v.verb, args: a });
    });
    return { steps: ok, held: held };
  }
  async function planModel(text, b) {
    var url = (b.brain === 'custom' ? store.get('trainer.url', '') : b.url).replace(/\/$/, ''); if (!url) throw new Error('no address for ' + b.label);
    var ctl = new AbortController(), to = setTimeout(function () { ctl.abort(); }, 25000);
    try {
      var r = await fetch(url + '/chat/completions', { method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: ctl.signal, body: JSON.stringify({ model: b.model || 'local', temperature: 0, max_tokens: 400, messages: [{ role: 'system', content: prompt() }, { role: 'user', content: text }] }) });
      if (!r.ok) throw new Error(b.label + ' answered ' + r.status);
      var j = await r.json(), txt = (((j.choices || [])[0] || {}).message || {}).content || '', m = txt.match(/\{[\s\S]*\}/);
      if (!m) throw new Error(b.label + ' did not answer with steps');
      var o = JSON.parse(m[0]), v = vet(o.steps);
      return { steps: v.steps, say: (o.say || '') + (v.held.length ? ' Held back: ' + v.held.join('; ') + '.' : ''), brain: b.brain };
    } finally { clearTimeout(to); }
  }
  async function plan(text) {
    var b = brainNow();
    if (b.brain !== 'rules') {
      try { var p = await planModel(text, b); if (p.steps.length) return p; coach.say('coach', b.label + ' found no steps; trying the rules.'); }
      catch (e) { coach.say('coach', b.label + ': ' + e.message + '. Using the rules instead.'); }
    }
    var q = await planRules(text); q.brain = 'rules'; return q;
  }
  async function ask(text) {
    text = String(text || '').trim(); if (!text || busy) return;
    stopTeach(); coach.say('you', text); coach.status('thinking');
    var p = await plan(text); p.ask = text;
    if (!p.steps.length) { coach.status(''); coach.say('coach', (p.say ? p.say + ' ' : '') + 'I could not turn that into steps here. Try naming a field and a view, like: ' + suggestions().slice(0, 2).join(' / ')); return; }
    coach.say('coach', p.say);
    var led = await run(p);
    coach.say('coach', led.done ? 'Done in ' + led.steps.length + ' step' + (led.steps.length > 1 ? 's' : '') + '. Rewind, step through, or take your turn in Steps.' : 'Stopped at step ' + led.stopped + ': ' + led.steps[led.stopped - 1].why + '. Everything before it stays; rewind to undo it.', led.done ? [['Replay', function () { replay(cur, 1); }], ['Your turn', function () { teach(cur, 1); }], ['Code', function () { coach.tab('code'); }]] : null);
    return led;
  }
  function suggestions() {
    var ds = st.ds, f = S.fieldsOf(ds), m = f.filter(function (x) { return x.kind === 'measure'; }), d = f.filter(function (x) { return x.kind === 'dim'; }), t = f.filter(function (x) { return x.kind === 'time'; }), out = [];
    if (m[0] && d[0]) out.push('Bars of ' + m[0].label.toLowerCase() + ' by ' + d[0].label.toLowerCase());
    if (m[1] && t[0]) out.push(m[1].label + ' over ' + t[0].label.toLowerCase() + (d[1] ? ', colour by ' + d[1].label.toLowerCase() : ''));
    if (m[0] && m[1]) out.push('Scatter of ' + m[0].label.toLowerCase() + ' and ' + m[1].label.toLowerCase());
    out.push('Clear filters');
    return out;
  }

  /* ---- the workbook as rows (the code the steps change), and back ---- */
  function asRows(json) {
    var s = JSON.parse(json), out = [['sheet:1', 'dataset', s.ds], ['sheet:1', 'view', s.viz]];
    Object.keys(s.enc || {}).sort().forEach(function (k) { if (s.enc[k] && s.enc[k] !== '-') out.push(['sheet:1', 'shelf:' + k, s.enc[k]]); });
    (s.filters || []).forEach(function (f, i) { out.push(['sheet:1', 'filter:' + (i + 1), JSON.stringify(f)]); });
    if (s.ext && s.ext.pages) out.push(['sheet:1', 'pages', s.ext.pages.f]);
    if (s.year != null) out.push(['sheet:1', 'year', String(s.year)]);
    return out;
  }
  function csvCell(v) { v = String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }
  function rowsText(rows) { return 'entity,attr,value\n' + rows.map(function (r) { return r.map(csvCell).join(','); }).join('\n'); }
  function parseCsv(text) {
    var out = [], row = [], cell = '', q = false;
    for (var i = 0; i < text.length; i++) { var c = text[i]; if (q) { if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; } else if (c === '"') q = false; else cell += c; } else if (c === '"') q = true; else if (c === ',') { row.push(cell); cell = ''; } else if (c === '\n' || c === '\r') { if (c === '\r' && text[i + 1] === '\n') i++; row.push(cell); out.push(row); row = []; cell = ''; } else cell += c; }
    if (cell || row.length) { row.push(cell); out.push(row); }
    return out.filter(function (r) { return r.join('').trim(); });
  }
  function fromRows(text) {   /* rows -> a state the suite can restore, or the reasons it can't */
    var rows = parseCsv(text), s = JSON.parse(A.snap()), bad = [];
    if (rows[0] && rows[0][0] === 'entity') rows.shift();
    s.enc = {}; s.filters = []; s.ext = s.ext || {}; delete s.ext.pages;
    rows.forEach(function (r, i) {
      var at = r[1] || '', v = r[2] == null ? '' : r[2];
      if (r[0] !== 'sheet:1') return bad.push('line ' + (i + 2) + ': only sheet:1 for now');
      if (at === 'dataset') s.ds = v; else if (at === 'view') s.viz = v; else if (at.indexOf('shelf:') === 0) s.enc[at.slice(6)] = v;
      else if (at.indexOf('filter:') === 0) { try { s.filters.push(JSON.parse(v)); } catch (e) { bad.push('line ' + (i + 2) + ': a filter is written as JSON'); } }
      else if (at === 'pages') s.ext.pages = { f: v, i: 0 }; else if (at === 'year') s.year = isNaN(+v) ? v : +v;
      else bad.push('line ' + (i + 2) + ': unknown attr ' + at);
    });
    if (!S.byId('datasets', s.ds)) bad.push('no dataset ' + s.ds);
    else {
      if (!S.fit(s.ds, s.viz)) bad.push('view ' + s.viz + ' does not fit ' + s.ds);
      Object.keys(s.enc).forEach(function (k) { s.enc[k].split(',').forEach(function (f) { if (f && f !== '-' && !S.fieldOf(s.ds, f)) bad.push('no field ' + f + ' in ' + s.ds); }); });
    }
    return { json: JSON.stringify(s), bad: bad };
  }
  function diff(a, b) {
    var ka = {}, kb = {}, out = [];
    asRows(a).forEach(function (r) { ka[r[0] + '|' + r[1]] = r[2]; }); asRows(b).forEach(function (r) { kb[r[0] + '|' + r[1]] = r[2]; });
    Object.keys(kb).forEach(function (k) { if (ka[k] !== kb[k]) out.push((k in ka ? '~ ' : '+ ') + k.split('|').concat(kb[k]).map(csvCell).join(',') + ',inferred'); });
    Object.keys(ka).forEach(function (k) { if (!(k in kb)) out.push('- ' + k.split('|').concat(ka[k]).map(csvCell).join(',')); });
    return out;
  }
  function derpish(led) {
    var lines = ['# ' + (led.ask ? 'Asked: ' + led.ask : 'Steps') + ' (' + (led.from === 'you' ? 'planned by ' + brainRow(led.brain).label : 'sent by ' + led.from) + ')', '# Each step is what a person does in the suite, and the rows it writes. Rows the AI writes start inferred.', ''];
    led.steps.forEach(function (s) {
      if (s.ok === undefined) return;
      lines.push(s.n + '. ' + (s.said || says(s)) + (s.ok ? '' : '   [held: ' + s.why + ']'));
      lines.push('   by hand: ' + fill(VERB[s.verb].person_does, s.args, s.ds));
      var dd = s.before && s.after ? diff(s.before, s.after) : [];
      dd.forEach(function (d) { lines.push('   ' + d); }); if (s.ok && !dd.length) lines.push('   (no rows changed: it was already so)');
    });
    return lines.join('\n');
  }

  /* ---- the coach's card: Chat, Steps, Code; floating bubble or edge tab; back to rest when idle ---- */
  var root, card, log, input, tabs = {}, idleT = 0, statusEl;
  var coach = {
    build: function () {
      root = h('div', 'tr-coach style-' + ui.coach, null, document.body); root.id = 'coach';
      var orb = h('button', 'tr-orb', null, root); orb.type = 'button'; orb.setAttribute('aria-label', 'Ask the coach (Ctrl+.)'); orb.title = 'Ask the coach (Ctrl+.): it works the suite with the same buttons you would, then you can replay every step';
      orb.innerHTML = ui.coach === 'edge' ? '<span class="tr-tablabel">Coach</span>' : '<span class="tr-orbglyph">✦</span>';
      orb.onclick = function () { coach.open(true); };
      card = h('section', 'tr-card', null, root); card.setAttribute('role', 'dialog'); card.setAttribute('aria-label', 'Coach');
      var head = h('header', 'tr-head', null, card), grip = h('span', 'tr-grip', '⠿', head); grip.title = 'Drag to move' + (ui.coach === 'bubble' ? '; let go at the right edge to dock' : '');
      h('b', 'tr-title', 'Coach', head); statusEl = h('span', 'tr-status', '', head);
      var tb = h('div', 'tr-tabs', null, head); tb.setAttribute('role', 'tablist');
      [['chat', 'Chat'], ['steps', 'Steps'], ['code', 'Code'], ['pilot', 'Pilot']].forEach(function (t) { var b = h('button', null, t[1], tb); b.type = 'button'; b.dataset.c = t[0]; b.setAttribute('role', 'tab'); b.onclick = function () { coach.tab(t[0]); }; });
      var gear = h('button', 'tr-gear', '⚙', head); gear.type = 'button'; gear.title = 'Coach settings: style, replay, which AI plans'; gear.onclick = function () { coach.tab('set'); };
      var min = h('button', 'tr-min', '–', head); min.type = 'button'; min.title = 'Put the coach away (Esc)'; min.setAttribute('aria-label', 'Put the coach away'); min.onclick = function () { coach.open(false); };
      var body = h('div', 'tr-body', null, card);
      tabs.chat = h('div', 'tr-pane', null, body); tabs.chat.dataset.c = 'chat';
      log = h('div', 'tr-log', null, tabs.chat); log.setAttribute('aria-live', 'polite');
      var ideas = h('button', 'tr-ideas', 'Ideas for this dataset', tabs.chat); ideas.type = 'button'; ideas.onclick = function () { coach.suggest(); document.getElementById('trsug').classList.toggle('tucked'); };
      var sug = h('div', 'tr-sug', null, tabs.chat); sug.id = 'trsug';
      var form = h('form', 'tr-form', null, tabs.chat); input = h('input', null, null, form); input.placeholder = 'Say what you want to see…'; input.setAttribute('aria-label', 'Ask the coach');
      var send = h('button', null, '➤', form); send.type = 'submit'; send.setAttribute('aria-label', 'Send');
      form.onsubmit = function (e) { e.preventDefault(); var v = input.value; input.value = ''; ask(v); };
      input.addEventListener('keydown', function (e) { e.stopPropagation(); if (e.key === 'Escape') coach.open(false); });
      tabs.steps = h('div', 'tr-pane', null, body); tabs.steps.dataset.c = 'steps';
      tabs.code = h('div', 'tr-pane', null, body); tabs.code.dataset.c = 'code';
      tabs.set = h('div', 'tr-pane', null, body); tabs.set.dataset.c = 'set';
      tabs.pilot = h('div', 'tr-pane', null, body); tabs.pilot.dataset.c = 'pilot';
      coach.settings(); coach.tab('chat', true); coach.suggest();
      coach.say('coach', 'Hi! Tell me what you want to see. I will do it with the same menus and drags you would use, fast, and then you can rewind and step through it, or try it yourself.');
      /* moving the card; at the right edge a bubble docks into the edge tab */
      grip.addEventListener('pointerdown', function (e) {
        var r = card.getBoundingClientRect(), dx = e.clientX - r.left, dy = e.clientY - r.top; grip.setPointerCapture(e.pointerId);
        function mv(ev) { card.style.left = Math.max(0, Math.min(innerWidth - r.width, ev.clientX - dx)) + 'px'; card.style.top = Math.max(0, Math.min(innerHeight - 60, ev.clientY - dy)) + 'px'; card.style.right = 'auto'; card.style.bottom = 'auto'; root.classList.toggle('near-edge', ev.clientX > innerWidth - 40); }
        function up(ev) { grip.removeEventListener('pointermove', mv); grip.removeEventListener('pointerup', up); root.classList.remove('near-edge'); if (ev.clientX > innerWidth - 40) { coach.setStyle('edge'); A.toast('Docked at the right edge (Help › Coach style switches back)'); } }
        grip.addEventListener('pointermove', mv); grip.addEventListener('pointerup', up);
      });
      ['pointerenter', 'focusin', 'pointerdown', 'keydown'].forEach(function (ev) { root.addEventListener(ev, function () { coach.awake(); }); });
      root.addEventListener('pointerleave', function () { coach.awake(); });
    },
    open: function (on) { root.classList.toggle('open', !!on); A.blip(on ? 'open' : 'undo'); if (on) { setTimeout(function () { if (!tabs.chat.hidden) input.focus(); }, 30); coach.awake(); } },
    awake: function () { clearTimeout(idleT); idleT = setTimeout(function () { if (busy || practice || root.matches(':hover') || root.contains(document.activeElement) && document.activeElement !== document.body) return coach.awake(); if (root.classList.contains('open')) { root.classList.remove('open'); root.classList.add('rested'); setTimeout(function () { root.classList.remove('rested'); }, 900); } }, TUNE.idle_ms); },
    tab: function (c, quiet) { Object.keys(tabs).forEach(function (k) { tabs[k].hidden = k !== c; }); root.querySelectorAll('.tr-tabs button').forEach(function (b) { b.setAttribute('aria-selected', b.dataset.c === c); }); if (c === 'steps') steps.draw(cur, cur ? cur.steps.length - 1 : -1); if (c === 'code') code.draw(cur); if (c === 'pilot') doors.draw(); if (!quiet && !root.classList.contains('open')) coach.open(true); },
    say: function (who, text, buttons) {
      if (!text) return; if (who === 'you') { var sg = document.getElementById('trsug'); if (sg) sg.classList.add('tucked'); } var p = h('div', 'tr-msg ' + who, null, log); h('span', null, text, p);
      (buttons || []).forEach(function (b) { var x = h('button', 'tr-chipb', b[0], p); x.type = 'button'; x.onclick = b[1]; });
      log.scrollTop = log.scrollHeight;
      if (!root.classList.contains('open') && who !== 'you') root.classList.add('news');
    },
    status: function (s) { if (statusEl) { statusEl.textContent = s ? s + '…' : ''; root.classList.toggle('busy', !!s); } },
    suggest: function () { var box = document.getElementById('trsug'); if (!box) return; box.innerHTML = ''; suggestions().forEach(function (s) { var b = h('button', 'tr-chipb', s, box); b.type = 'button'; b.onclick = function () { ask(s); }; }); },
    setStyle: function (sty) { store.set('trainer.coach', sty); ui.coach = sty; var was = root.classList.contains('open'); root.remove(); coach.build(); if (was) coach.open(true); },
    settings: function () {
      var p = tabs.set; p.innerHTML = '';
      T.styles.forEach(function (s) {
        if (!p.querySelector('[data-part=' + s.part + ']')) { var g = h('fieldset', 'tr-set', null, p); g.dataset.part = s.part; h('legend', null, s.part === 'coach' ? 'How the coach sits' : 'How replays show', g); }
        var fs = p.querySelector('[data-part=' + s.part + ']'), l = h('label', null, null, fs), r = h('input', null, null, l); r.type = 'radio'; r.name = 'tr-' + s.part; r.checked = ui[s.part] === s.style;
        h('b', null, s.label, l); h('small', null, s.about, l);
        r.onchange = function () { if (s.part === 'coach') { coach.setStyle(s.style); coach.tab('set'); } else { ui.replay = s.style; store.set('trainer.replay', s.style); hideOverlays(); film.draw(cur, cur ? cur.steps.length : 0); } };
      });
      var g2 = h('fieldset', 'tr-set', null, p); h('legend', null, 'Who plans the steps', g2);
      T.brains.forEach(function (b) { var l = h('label', null, null, g2), r = h('input', null, null, l); r.type = 'radio'; r.name = 'tr-brain'; r.checked = brainNow().brain === b.brain; h('b', null, b.label, l); h('small', null, b.about, l); r.onchange = function () { store.set('trainer.brain', b.brain); }; });
      var u = h('input', 'tr-url', null, g2); u.placeholder = 'Your own endpoint, like http://127.0.0.1:8080/v1'; u.value = store.get('trainer.url', ''); u.onchange = function () { store.set('trainer.url', u.value.trim()); }; u.addEventListener('keydown', function (e) { e.stopPropagation(); });
      h('p', 'tr-note', 'Whichever plans, the steps are the same rows and pass the same checks: a step naming a field, view or dataset that is not here is held back with the reason. Only the rules run with no AI at all.', p);
    }
  };
  /* Steps tab: the transport and every step, each a place to rewind to */
  var steps = {
    draw: function (led, at) {
      var p = tabs.steps; if (!p) return; p.innerHTML = '';
      if (!led) { h('p', 'tr-note', 'Nothing yet. Ask the coach for something, and every step it takes shows here.', p); return; }
      var tr = h('div', 'tr-transport', null, p);
      [['⏮', 'Before the first step', function () { goTo(led, 0); }], ['◀', 'One step back', function () { goTo(led, Math.max(0, stepAt() - 1)); }], ['▶', 'Replay from here at a pace you can follow', function () { replay(led, Math.max(1, stepAt())); }], ['❚❚', 'Pause after this step', function () { paused = true; }], ['▶|', 'Do the next step', function () { replay(led, stepAt() + 1, true); }], ['⏭', 'After the last step', function () { goTo(led, led.steps.length); }], ['🖐', 'Your turn: the coach points, you do it', function () { teach(led, Math.max(1, stepAt() + (stepAt() >= led.steps.length ? 1 - led.steps.length : 1))); }]].forEach(function (b) { var x = h('button', null, b[0], tr); x.type = 'button'; x.title = b[1]; x.setAttribute('aria-label', b[1]); x.onclick = b[2]; });
      h('p', 'tr-ask', (led.from === 'you' ? '“' + led.ask + '” · ' + brainRow(led.brain).label : 'Sent by ' + led.from + (led.ask ? ': “' + led.ask + '”' : '')), p);
      var ol = h('ol', 'tr-steps', null, p);
      led.steps.forEach(function (s, i) {
        var li = h('li', (i === at ? 'cur ' : '') + (s.ok === false ? 'held' : s.ok ? 'ok' : 'todo'), null, ol), b = h('button', null, null, li); b.type = 'button';
        h('b', null, plainOf(s), b); h('small', null, fill(VERB[s.verb].person_does, s.args, s.ds || st.ds) + (s.fallback ? ' · the drop was finished by the same code a mouse ends in' : '') + (s.ok === false ? ' · held: ' + s.why : ''), b);
        b.title = 'Rewind to just after this step'; b.onclick = function () { goTo(led, i + 1); };
      });
      var past = ledgers.slice(-TUNE.keep_ledgers).reverse().filter(function (l) { return l !== led; });
      if (past.length) { var d = h('details', 'tr-past', null, p); h('summary', null, 'Earlier runs (' + past.length + ')', d); past.forEach(function (l) { var b = h('button', 'tr-chipb', (l.ask || l.from) + ' · ' + l.steps.length, d); b.type = 'button'; b.onclick = function () { cur = l; steps.draw(l, l.steps.length - 1); }; }); }
      steps.noteEl = h('p', 'tr-note', '', p);
      function stepAt() { var j = led.steps.map(function (s) { return s.after; }).lastIndexOf(A.snap()); return j < 0 ? (A.snap() === led.start ? 0 : led.steps.length) : j + 1; }
    },
    note: function (t) { if (steps.noteEl) steps.noteEl.textContent = t; coach.say('coach', t); }
  };
  /* Code tab: Derpish, the rows it writes, plain text out, rows in */
  var code = {
    draw: function (led) {
      var p = tabs.code; if (!p) return; p.innerHTML = '';
      h('p', 'tr-note', 'The same work without the buttons: each step as a Derpish sentence and the workbook rows it writes (+ new, ~ changed, − gone). Edit the rows and apply them, and the suite redraws from the rows alone.', p);
      var pre = h('pre', 'tr-derpish', led ? derpish(led) : '# No steps yet: ask the coach for something.', p); pre.tabIndex = 0;
      h('b', 'tr-sub', 'The workbook now, as rows', p);
      var ta = h('textarea', 'tr-rows', null, p); ta.value = rowsText(asRows(A.snap())); ta.spellcheck = false; ta.setAttribute('aria-label', 'The workbook as rows'); ta.addEventListener('keydown', function (e) { e.stopPropagation(); });
      var bar = h('div', 'tr-codebar', null, p), msg = h('p', 'tr-note', '', p);
      function btn(t, title, fn) { var b = h('button', 'tr-chipb', t, bar); b.type = 'button'; b.title = title; b.onclick = fn; }
      btn('Apply rows', 'Write the workbook straight from these rows: no buttons pressed', function () { var r = fromRows(ta.value); if (r.bad.length) { msg.textContent = 'Held, nothing changed: ' + r.bad.join('; '); cue('refuse'); return; } A.restore(r.json); msg.textContent = 'Applied from rows.'; cue('done'); });
      btn('Copy', 'Copy the Derpish and the rows as plain text', function () { var t = pre.textContent + '\n\n' + ta.value; if (navigator.clipboard) navigator.clipboard.writeText(t).then(function () { msg.textContent = 'Copied.'; }, function () { msg.textContent = 'Your browser kept the clipboard closed; use Export.'; }); });
      btn('Export .txt', 'Download the Derpish and the rows as one plain-text file', function () { var t = pre.textContent + '\n\n' + ta.value + '\n', a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([t], { type: 'text/plain' })); a.download = 'coach-steps-' + (led ? led.id : 'now') + '.txt'; document.body.appendChild(a); a.click(); a.remove(); });
      if (led) btn('Write it directly', 'Jump to the end of these steps from the rows, with no moves shown', function () { var r = fromRows(rowsText(asRows(led.end || A.snap()))); if (!r.bad.length) { A.restore(r.json); ta.value = rowsText(asRows(A.snap())); msg.textContent = 'Written from rows: the same end as the steps.'; } });
    }
  };
  /* Pilot tab: four doors for someone's own AI to drive this tab (Will 12-24: variety before anyone installs) */
  var served = /^https?:$/.test(location.protocol);
  function encodeSteps(o) { return btoa(unescape(encodeURIComponent(JSON.stringify(o)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); }
  function decodeSteps(t) { t = t.replace(/-/g, '+').replace(/_/g, '/'); while (t.length % 4) t += '='; return JSON.parse(decodeURIComponent(escape(atob(t)))); }
  function replayLink(led) {   /* the address of the state the run started from, plus its steps */
    var now = A.snap(); A.restore(led.start); var u = new URL(location.href); A.restore(now);
    ['pilot', 'ask', 'steps', 'pilotbase'].forEach(function (k) { u.searchParams.delete(k); });
    u.searchParams.set('steps', encodeSteps({ say: led.ask || led.say || '', from: 'a replay link', steps: led.steps.filter(function (x) { return x.ok; }).map(function (x) { return Object.assign({ verb: x.verb }, x.args); }) }));
    return u.toString();
  }
  function pastePrompt() { return prompt() + '\n\nWhat I want: <write it here>'; }
  var doors = {
    draw: function () {
      var p = tabs.pilot; if (!p) return; p.innerHTML = '';
      h('p', 'tr-note', 'Let your own AI drive this tab. Whatever door it uses, it sends the same steps the coach takes, they play here on the real controls, and you can rewind or take your turn. Pick the door that fits your AI.', p);
      function door(title, about, fill) { var d = h('section', 'tr-door', null, p); h('b', null, title, d); h('small', null, about, d); fill(d); }
      var mcp = (served ? location.origin : 'https://freewilliam-derpybase-sandbox.hf.space') + '/mcp';
      door('1. Connector: your AI hands you a link', 'Add ' + mcp + ' as a custom connector (Claude) or a developer-mode app (ChatGPT), then say "pilot DERPYBase Studio for me". It calls pilot_open and gives you a link to open here.', function (d) { var c = h('code', 'tr-code', mcp, d); c.tabIndex = 0; var b = h('button', 'tr-chipb', 'Copy the address', d); b.type = 'button'; b.onclick = function () { navigator.clipboard && navigator.clipboard.writeText(mcp); A.toast('Copied ' + mcp); }; });
      door('2. Pairing code: this tab first', 'Get a code for this tab and read it to your AI (connected as in door 1): "join pilot code ...". Only the conversation that joins it can drive this tab, for an hour.', function (d) {
        var b = h('button', 'tr-chipb', pilot.code ? 'Paired: ' + pilot.code : 'Let my AI pilot this tab', d); b.type = 'button'; b.disabled = !served || !!pilot.code;
        if (!served) h('small', 'tr-warn', 'Needs the online sandbox (or serve.py on your computer); a page opened from disk has nowhere to meet your AI.', d);
        b.onclick = async function () { try { var r = await fetch(pilot.base + '/pilot/new', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }); var j = await r.json(); if (!r.ok) throw new Error(j.error || r.status); pilot.code = j.code; history.replaceState(null, '', (function () { var u = new URL(location.href); u.searchParams.set('pilot', j.code); return u; })()); postState(); pilotTick(); coach.say('coach', 'Tell your AI: ' + j.tell_your_ai); doors.draw(); } catch (e) { coach.say('coach', 'No code: ' + e.message); } };
      });
      door('3. Any AI, no connector: copy and paste', 'Copy a prompt into any chat AI, add what you want, and paste its answer back here. The steps it wrote are checked against this dataset before anything plays.', function (d) {
        var c = h('button', 'tr-chipb', 'Copy the prompt', d); c.type = 'button'; c.onclick = function () { var t = pastePrompt(); if (navigator.clipboard) navigator.clipboard.writeText(t).then(function () { A.toast('Prompt copied: add what you want at the end'); }, function () { ta.value = t; }); else ta.value = t; };
        var ta = h('textarea', 'tr-rows', null, d); ta.placeholder = 'Paste the AI\'s answer here: {"say": ..., "steps": [...]}'; ta.addEventListener('keydown', function (e) { e.stopPropagation(); });
        var go = h('button', 'tr-chipb', 'Play its steps', d); go.type = 'button';
        go.onclick = async function () { var m = ta.value.match(/\{[\s\S]*\}/); if (!m) return A.toast('No steps found in that answer'); var o; try { o = JSON.parse(m[0]); } catch (e) { return A.toast('That answer is not valid JSON'); } var v = vet(o.steps); coach.tab('chat'); coach.say('pilot', 'Pasted from your AI: ' + (o.say || v.steps.length + ' steps') + (v.held.length ? ' (held back: ' + v.held.join('; ') + ')' : '')); await run({ steps: v.steps, say: o.say, ask: o.say || 'pasted steps', from: 'an AI you pasted from', brain: 'pilot' }, { ms: TUNE.play_ms }); };
      });
      door('4. A replay link: steps in the address', 'Share what the coach did as a link, or have any AI write one (?steps= holds the steps). Opening it plays them here, watchably.', function (d) {
        var b = h('button', 'tr-chipb', cur ? 'Copy a replay link of the last run' : 'Ask the coach for something first', d); b.type = 'button'; b.disabled = !cur;
        b.onclick = function () { var u = replayLink(cur); if (navigator.clipboard) navigator.clipboard.writeText(u); A.toast('Replay link copied'); doors.lastLink = u; };
      });
    }
  };
  /* the filmstrip (film style): numbered steps along the bottom of the view, hides itself */
  var filmEl = null, filmT = 0;
  var film = {
    draw: function (led, at) {
      if (ui.replay !== 'film' || !led) { if (filmEl) filmEl.hidden = true; return; }
      if (!filmEl) { filmEl = h('div', 'tr-film', null, document.body); filmEl.setAttribute('aria-label', 'Steps the coach took'); filmEl.addEventListener('pointerenter', function () { clearTimeout(filmT); filmEl.classList.add('on'); }); filmEl.addEventListener('pointerleave', film.rest); }
      filmEl.hidden = false; filmEl.innerHTML = ''; filmEl.classList.add('on'); film.rest();
      var go = h('button', 'tr-fbtn', '⏮', filmEl); go.title = 'Before the first step'; go.onclick = function () { goTo(led, 0); };
      led.steps.forEach(function (s, i) { var b = h('button', 'tr-frame' + (i === at ? ' cur' : '') + (s.ok === false ? ' held' : s.ok ? ' ok' : ''), null, filmEl); b.type = 'button'; h('i', null, String(s.n), b); h('span', null, plainOf(s), b); b.title = 'Rewind to just after step ' + s.n + '; double-click replays it'; b.onclick = function () { goTo(led, i + 1); }; b.ondblclick = function () { replay(led, i + 1, true); }; });
      var pl = h('button', 'tr-fbtn', '▶', filmEl); pl.title = 'Replay from the start'; pl.onclick = function () { replay(led, 1); };
      var me = h('button', 'tr-fbtn', '🖐', filmEl); me.title = 'Your turn'; me.onclick = function () { teach(led, 1); };
      film.capEl = h('span', 'tr-fcap', '', filmEl);
    },
    say: function (t) { if (film.capEl) film.capEl.textContent = t; },
    rest: function () { clearTimeout(filmT); filmT = setTimeout(function () { if (filmEl && !busy && !practice) filmEl.classList.remove('on'); }, TUNE.film_idle_ms); }
  };

  /* ---- piloted from outside: an AI connected to the sandbox's MCP door sends steps for this tab (?pilot=CODE) ---- */
  var pilot = { code: (qs.get('pilot') || '').replace(/[^A-Za-z0-9-]/g, ''), after: 0, base: qs.get('pilotbase') || '' };
  function tabState() {
    var ds = st.ds;
    return { dataset: ds, view: st.viz, shelves: st.enc, filters: st.filters, rows: rowsText(asRows(A.snap())),
      fields: S.fieldsOf(ds).map(function (f) { return f.field + ':' + f.kind + ':' + f.label; }),
      views: S.fits(ds).map(function (v) { return v.id + ' [' + S.slotsOf(v).map(function (x) { return x.slot + '=' + x.kinds.join('/'); }).join(' ') + ']'; }),
      datasets: R.datasets.filter(function (d) { return d.id[0] !== '_'; }).map(function (d) { return d.id + ': ' + d.title; }) };
  }
  function postState() { if (!pilot.code) return; fetch(pilot.base + '/pilot/' + pilot.code + '/state', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(tabState()) }).catch(function () { }); }
  async function pilotTick() {
    if (!pilot.code || busy) return setTimeout(pilotTick, TUNE.watch_ms);
    try {
      var r = await fetch(pilot.base + '/pilot/' + pilot.code + '?after=' + pilot.after, { cache: 'no-store' });
      if (r.ok) {
        var j = await r.json();
        for (var i = 0; i < (j.batches || []).length; i++) {
          var b = j.batches[i]; pilot.after = Math.max(pilot.after, b.n);
          var v = vet(b.steps); coach.open(true); coach.say('pilot', (b.from || 'Your AI') + ': ' + (b.say || 'sending ' + v.steps.length + ' steps') + (v.held.length ? ' (held back: ' + v.held.join('; ') + ')' : ''));
          var led = await run({ steps: v.steps, say: b.say, ask: b.say, from: b.from || 'your AI over MCP', brain: 'pilot' }, { ms: TUNE.play_ms });
          postState();
          await fetch(pilot.base + '/pilot/' + pilot.code + '/report', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ n: b.n, done: !!(led && led.done), held: v.held, steps: led ? led.steps.map(function (s) { return { n: s.n, verb: s.verb, ok: !!s.ok, why: s.why || '', says: (s.said || '').replace(/\*/g, ''), plain: plainOf(s) }; }) : [], rows: rowsText(asRows(A.snap())) }) }).catch(function () { });
        }
        coach.pilotOk(true);
      } else coach.pilotOk(false, r.status);
    } catch (e) { coach.pilotOk(false, e.message); }
    setTimeout(pilotTick, TUNE.watch_ms);
  }
  coach.pilotOk = function (ok, why) { if (!root) return; root.classList.toggle('piloted', ok); if (statusEl && !busy) statusEl.textContent = ok ? 'piloted · ' + pilot.code : 'pilot link lost (' + why + ')'; };

  /* ---- wiring: Help menu rows, Ctrl+., Esc ---- */
  var DO = window.SUITE_ACTIONS && SUITE_ACTIONS.DO;
  if (DO) {
    DO.coach_open = function () { coach.open(true); coach.tab('chat'); };
    DO.coach_replay = function () { if (!cur) return A.toast('Nothing to replay yet: ask the coach for something first'); coach.tab('steps'); replay(cur, 1); };
    DO.coach_teach = function () { if (!cur) return A.toast('Ask the coach for something first; then it can teach you the same steps'); coach.open(true); coach.tab('chat'); teach(cur, 1); };
    DO.coach_code = function () { coach.tab('code'); };
    DO.coach_style = DO.coach_replaystyle = function () { coach.tab('set'); };
  }
  document.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key === '.') { e.preventDefault(); var on = !root.classList.contains('open'); coach.open(on); if (on) coach.tab('chat'); }
    if (e.key === 'Escape' && practice) { stopTeach(); coach.say('coach', 'Stopped. The Steps tab still has every step.'); }
  });
  coach.build(); A.buildMenu();
  if (ledgers.length) { cur = ledgers[ledgers.length - 1]; }
  window.TRAINER = { encodeSteps: encodeSteps, decodeSteps: decodeSteps, replayLink: function () { return cur ? replayLink(cur) : ''; }, pastePrompt: pastePrompt, tabState: tabState, ask: ask, plan: plan, planRules: planRules, run: run, goTo: goTo, replay: replay, teach: teach, stopTeach: stopTeach, vet: vet, prompt: prompt, asRows: asRows, fromRows: fromRows, rowsText: rowsText, derpish: derpish, coach: coach, ui: ui, cur: function () { return cur; }, busy: function () { return busy; }, practicing: function () { return !!practice; } };
  if (qs.get('steps')) setTimeout(async function () { var o; try { o = decodeSteps(qs.get('steps')); } catch (e) { coach.say('coach', 'That replay link is damaged: no steps could be read from it.'); return; } var v = vet(o.steps); coach.open(true); coach.say('pilot', 'From ' + (o.from || 'a link') + ': ' + (o.say || v.steps.length + ' steps') + (v.held.length ? ' (held back: ' + v.held.join('; ') + ')' : '')); await run({ steps: v.steps, say: o.say, ask: o.say || 'a replay link', from: o.from || 'a replay link', brain: 'pilot' }, { ms: TUNE.play_ms }); }, 600);
  if (qs.get('ask')) setTimeout(function () { coach.open(true); ask(qs.get('ask')); }, 600);
  if (pilot.code) { postState(); coach.open(true); coach.say('coach', 'This tab is paired with code ' + pilot.code + '. Steps your AI sends will play here, one control at a time, and stay in Steps so you can rewind.'); pilotTick(); }
})();
