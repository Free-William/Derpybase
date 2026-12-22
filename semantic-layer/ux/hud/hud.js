/* HUD kit: theme layers as rows, chosen from dropdowns. Load hud_rows.js first (build.py writes it).
   Each layer (colour, shape, visualization, frame, type, hover, motion, sound, density) is picked on its own; a
   loadout picks one option per layer. Picking a shape brings its first suggested colour unless you chose a colour
   yourself (suggests.csv ranks them), and the same for any other suggestion row. A page says how to reach it with
   HUD.mount({ base, repaint, toast, calm, frameIn }); without mount the kit still sets variables and attributes. */
(function () {
  'use strict';
  var R = window.HUD_ROWS; if (!R) return;
  var KEY = 'derpy-hud', doc = document, root = doc.documentElement;
  var store = { get: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) { } } };
  var LAYERS = R.layers.filter(function (l) { return l.layer !== 'preset'; }).sort(function (a, b) { return a.order - b.order; });
  var OPT = {}, VARS = {}, SUG = {}, PRE = {}, TAKE = {};
  R.options.forEach(function (o) { (OPT[o.layer] = OPT[o.layer] || []).push(o); });
  R.option_vars.forEach(function (v) { var k = v.layer + '/' + v.option; (VARS[k] = VARS[k] || {})[v.var] = v.value; });
  R.suggests.slice().sort(function (a, b) { return a.rank - b.rank; }).forEach(function (s) { var k = s.from_layer + '/' + s.from; (SUG[k] = SUG[k] || []).push(s); });
  R.presets.forEach(function (p) { PRE[p.id] = p; });
  R.takes.forEach(function (t) { TAKE[t.take] = t; });
  function opt(layer, id) { return (OPT[layer] || []).filter(function (o) { return o.id === id; })[0]; }

  var saved = (function () { try { return JSON.parse(store.get(KEY) || '{}') || {}; } catch (e) { return {}; } })();
  var ask = new URLSearchParams(location.search).get('hud');   /* ?hud=<loadout> opens in a loadout without saving (recorders, links) */
  var st = { preset: 'desk', pick: {}, pinned: {} };
  function fromPreset(id) { var p = PRE[id] || PRE.desk || R.presets[0]; st.preset = p.id; st.pinned = {}; LAYERS.forEach(function (l) { st.pick[l.layer] = opt(l.layer, p[l.layer]) ? p[l.layer] : 'look'; }); }
  if (ask && PRE[ask]) fromPreset(ask);
  else if (saved.pick) { fromPreset(saved.preset in PRE ? saved.preset : 'desk'); st.preset = saved.preset || 'custom'; LAYERS.forEach(function (l) { if (opt(l.layer, saved.pick[l.layer])) st.pick[l.layer] = saved.pick[l.layer]; }); st.pinned = saved.pinned || {}; }
  else fromPreset('desk');
  var keep = !(ask && PRE[ask]);
  function save() { if (keep) store.set(KEY, JSON.stringify(st)); }

  var host = { base: null, repaint: null, toast: null, calm: null, frameIn: null }, setVars = [];
  function calm() { return (host.calm && host.calm()) || (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches); }
  function matching() { var hit = 'custom'; R.presets.forEach(function (p) { if (hit === 'custom' && LAYERS.every(function (l) { return (p[l.layer] || 'look') === st.pick[l.layer]; })) hit = p.id; }); return hit; }

  /* ---- paint: variables on <html>, one data attribute per layer on <body> ---- */
  function reapply() {
    setVars.forEach(function (k) { root.style.removeProperty(k); }); setVars = [];
    LAYERS.forEach(function (l) {
      var id = st.pick[l.layer], v = VARS[l.layer + '/' + id] || {};
      Object.keys(v).forEach(function (k) {
        if (k.indexOf('--') !== 0) return;
        var val = v[k]; if (k === '--ms' && calm()) val = '0ms';
        root.style.setProperty(k, val); setVars.push(k);
      });
      if (doc.body) doc.body.setAttribute('data-hud-' + l.layer, id);
    });
    if (doc.body) doc.body.setAttribute('data-hud', st.preset);
    if (calm() && setVars.indexOf('--ms') < 0) { /* the page's own --ms already follows its calm switch */ }
    frame();
  }
  function sound() { var v = VARS['sound/' + st.pick.sound] || {}; if (window.FEEL && FEEL.setPack) FEEL.setPack(v.pack || ''); }
  function changed(what, quiet) {
    keep = true;   /* a ?hud= link alone is never saved; the first change you make there is */
    st.preset = matching(); save(); reapply();
    if (what.base) { var p = PRE[st.preset]; if (p && host.base) host.base(p.base); }
    if (what.sound) sound();
    if (host.repaint) host.repaint();
    paintBench();
    if (!quiet && window.FEEL) FEEL.play('snap');
  }

  /* ---- choosing ---- */
  function choose(layer, id, byPerson) {
    if (!opt(layer, id)) return false;
    st.pick[layer] = id; if (byPerson) st.pinned[layer] = 1;
    var follow = [];
    (SUG[layer + '/' + id] || []).forEach(function (s) {   /* rank 1 wins; a layer the person chose stays theirs */
      if (st.pinned[s.to_layer] || follow.indexOf(s.to_layer) >= 0) return;
      st.pick[s.to_layer] = s.to; follow.push(s.to_layer);
    });
    changed({ sound: layer === 'sound' || follow.indexOf('sound') >= 0 });
    if (host.toast) host.toast(label(layer) + ': ' + opt(layer, id).name + (follow.length ? ' · brought ' + follow.map(function (L) { return label(L).toLowerCase() + ' ' + opt(L, st.pick[L]).name; }).join(', ') : ''));
    return true;
  }
  function loadout(id, quiet) {
    if (!PRE[id]) return false; fromPreset(id); changed({ base: true, sound: true }, quiet);
    if (host.toast && !quiet) host.toast('Loadout: ' + PRE[id].name + ' · ' + PRE[id].line);
    return true;
  }
  function roll() {   /* a coherent random loadout: shape first, then what it suggests, then the rest at random */
    var pick = function (L) { var o = (OPT[L] || []).filter(function (x) { return x.id !== 'look'; }); return o[Math.floor(Math.random() * o.length)].id; };
    st.pinned = {}; LAYERS.forEach(function (l) { st.pick[l.layer] = pick(l.layer); });
    ['shape', 'viz', 'type'].forEach(function (L) { var s = SUG[L + '/' + st.pick[L]] || [], seen = {}; s.forEach(function (x) { if (!seen[x.to_layer] && Math.random() < 0.8) { st.pick[x.to_layer] = x.to; } seen[x.to_layer] = 1; }); });
    st.pick.sound = st.pick.sound === 'silent' ? 'mallets' : st.pick.sound;
    changed({ sound: true });
    if (host.toast) host.toast('Rolled: ' + LAYERS.map(function (l) { return opt(l.layer, st.pick[l.layer]).name; }).join(' · '));
  }
  function label(L) { return (R.layers.filter(function (l) { return l.layer === L; })[0] || {}).name || L; }

  /* ---- defs the visualization layer points at (one hidden SVG; filters stay on the CPU) ---- */
  function defs() {
    if (doc.getElementById('hud-defs')) return;
    var d = doc.createElement('div'); d.id = 'hud-defs'; d.setAttribute('aria-hidden', 'true');
    d.innerHTML = '<svg width="0" height="0" style="position:absolute;width:0;height:0"><defs>'
      + '<filter id="hud-glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur in="SourceGraphic" stdDeviation="2.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
      + '<filter id="hud-wire" x="-5%" y="-5%" width="110%" height="110%"><feMorphology in="SourceGraphic" operator="erode" radius="1.5" result="e"/><feComposite in="SourceGraphic" in2="e" operator="out" result="edge"/><feComponentTransfer in="SourceGraphic" result="faint"><feFuncA type="linear" slope=".22"/></feComponentTransfer><feMerge><feMergeNode in="faint"/><feMergeNode in="edge"/></feMerge></filter>'
      + '<filter id="hud-ink" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".045" numOctaves="2" seed="7" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="3" xChannelSelector="R" yChannelSelector="G"/></filter>'
      + '<pattern id="hud-cells" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="5" height="5" fill="#fff"/></pattern>'
      + '<mask id="hud-seg" maskUnits="userSpaceOnUse" x="-10000" y="-10000" width="20000" height="20000"><rect x="-10000" y="-10000" width="20000" height="20000" fill="url(#hud-cells)"/></mask>'
      + '</defs></svg>';
    doc.body.appendChild(d);
  }

  /* ---- the frame overlay: edges only, never takes a click ---- */
  function frame() {
    if (!doc.body) return;
    var f = doc.getElementById('hud-frame'), where = (host.frameIn && doc.querySelector(host.frameIn)) || doc.body;
    if (!f) { f = doc.createElement('div'); f.id = 'hud-frame'; f.setAttribute('aria-hidden', 'true'); f.innerHTML = '<i class="c tl"></i><i class="c tr"></i><i class="c bl"></i><i class="c br"></i><i class="tk top"></i><i class="tk left"></i>'; }
    if (f.parentNode !== where) where.appendChild(f);
  }
  function many() {   /* filters cost per mark: past this many the glow and the ink step aside (rows of rules could own the number) */
    var v = doc.querySelector('#view'); if (!v || !doc.body) return;
    doc.body.toggleAttribute('data-hud-many', v.querySelectorAll('.mk').length > 1500);
  }

  /* ---- the bench: one dropdown per layer, a loadout dropdown, roll and reset; it sits on the right ---- */
  var bench = null, lastFocus = null;
  function el(tag, cls, text, parent) { var e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  function preview(layer, id, into) {
    into.textContent = ''; var v = VARS[layer + '/' + id] || {}, box = el('span', 'hud-pv', null, into);
    box.setAttribute('data-hud-' + layer, id);
    if (layer === 'color') {
      if (!v.cat) { box.textContent = 'look'; return; }
      box.style.background = v['--bg']; box.style.color = v['--ink']; box.style.borderColor = v['--line'];
      v.cat.split('|').slice(0, 6).forEach(function (c) { var dot = el('i', null, null, box); dot.style.background = c; });
      return;
    }
    if (layer === 'shape' || layer === 'hover') { el('b', 'hud-plate', layer === 'hover' ? 'Aa' : '', box); return; }
    if (layer === 'viz') {
      var NS = 'http://www.w3.org/2000/svg', svg = doc.createElementNS(NS, 'svg'); svg.setAttribute('viewBox', '0 0 48 22'); svg.setAttribute('width', '48'); svg.setAttribute('height', '22');
      var cat = ((VARS['color/' + st.pick.color] || {}).cat || '#2a5bd7|#c2410c|#0f8a5f|#8a3ffc').split('|');
      [9, 15, 6, 19].forEach(function (hgt, i) { var r = doc.createElementNS(NS, 'rect'); r.setAttribute('x', 3 + i * 11); r.setAttribute('y', 21 - hgt); r.setAttribute('width', 8); r.setAttribute('height', hgt); r.setAttribute('fill', cat[i % cat.length]); r.setAttribute('class', 'mk'); svg.appendChild(r); });
      box.appendChild(svg); return;
    }
    el('b', null, opt(layer, id) ? opt(layer, id).hud_word : '', box);
  }
  function fillSelect(sel, layer) {
    sel.textContent = '';
    var sug = [], seen = {};
    LAYERS.forEach(function (l) { (SUG[l.layer + '/' + st.pick[l.layer]] || []).forEach(function (s) { if (s.to_layer === layer && !seen[s.to]) { seen[s.to] = 1; sug.push([s, l.layer]); } }); });
    if (sug.length) {
      var g = el('optgroup', null, null, sel); g.label = 'Goes with your ' + label(sug[0][1]).toLowerCase() + ' (' + opt(sug[0][1], st.pick[sug[0][1]]).name + ')';
      sug.forEach(function (x) { var o = el('option', null, '★ ' + opt(layer, x[0].to).name + ' · ' + opt(layer, x[0].to).hud_word, g); o.value = x[0].to; });
    }
    var all = el('optgroup', null, null, sel); all.label = sug.length ? 'Every ' + label(layer).toLowerCase() : label(layer);
    (OPT[layer] || []).forEach(function (o) { if (seen[o.id]) return; var e = el('option', null, o.name + (o.id === 'look' ? '' : ' · ' + o.hud_word) + (o.gpu !== 'none' ? ' (' + o.gpu + ' effects)' : ''), all); e.value = o.id; });
    sel.value = st.pick[layer];
  }
  function build() {
    if (bench || !doc.body) return bench;
    bench = el('aside', null, null, doc.body); bench.id = 'hud-bench'; bench.hidden = true;
    bench.setAttribute('role', 'dialog'); bench.setAttribute('aria-label', 'HUD loadout: every theme layer on its own');
    var head = el('div', 'hud-head', null, bench);
    el('h2', null, 'HUD loadout', head);
    var x = el('button', 'hud-x', '✕', head); x.setAttribute('aria-label', 'Close the loadout (Esc)'); x.onclick = close;
    el('p', 'hud-lede', 'Pick a whole loadout, or change one layer at a time. Shapes bring their own colours unless you chose one.', bench);
    var pr = el('label', 'hud-row hud-loadout', null, bench); el('span', 'hud-l', 'Loadout', pr);
    var ps = el('select', null, null, pr); ps.id = 'hud-preset';
    ps.onchange = function () { if (ps.value !== 'custom') loadout(ps.value); };
    el('span', 'hud-about', '', pr).id = 'hud-preset-about';
    var acts = el('div', 'hud-acts', null, bench);
    var rb = el('button', 'hud-chip', '🎲 Roll a loadout', acts); rb.onclick = roll; rb.title = 'A random loadout that still hangs together: shape first, then what it suggests';
    var db = el('button', 'hud-chip', '↺ Desk', acts); db.onclick = function () { loadout('desk'); }; db.title = 'Back to the plain loadout (Ctrl+0 also resets the whole suite)';
    var list = el('div', 'hud-layers', null, bench); list.id = 'hud-layers';
    LAYERS.forEach(function (l) {
      var row = el('div', 'hud-row', null, list); row.setAttribute('data-layer', l.layer);
      var lab = el('label', null, null, row), id = 'hud-sel-' + l.layer;
      el('span', 'hud-l', l.name, lab); el('small', 'hud-w', l.hud_word, lab); lab.htmlFor = id;
      var pin = el('button', 'hud-pin', '', row); pin.title = 'You chose this: suggestions from other layers leave it alone. Click to let them change it again.'; pin.setAttribute('aria-label', 'Let suggestions change ' + l.name.toLowerCase() + ' again');
      pin.onclick = function () { delete st.pinned[l.layer]; save(); paintBench(); };
      var sel = el('select', null, null, row); sel.id = id; sel.onchange = function () { choose(l.layer, sel.value, true); };
      el('span', 'hud-mini', null, row);
      el('span', 'hud-about', '', row);
    });
    el('p', 'hud-foot', 'Every option is a row in semantic-layer/ux/hud/rows. Colours are contrast-checked when built; reduced motion always wins; sound stays off until you turn it on.', bench);
    bench.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.stopPropagation(); close(); } });
    return bench;
  }
  function paintBench() {
    if (!bench) return;
    var ps = bench.querySelector('#hud-preset'); ps.textContent = '';
    if (st.preset === 'custom') { var c = el('option', null, 'Custom (your own mix)', ps); c.value = 'custom'; }
    R.takes.forEach(function (t) {
      var ps_ = R.presets.filter(function (p) { return p.take === t.take; }); if (!ps_.length) return;
      var g = el('optgroup', null, null, ps); g.label = t.name;
      ps_.forEach(function (p) { var o = el('option', null, p.name + (p.genre ? ' · ' + p.genre : ''), g); o.value = p.id; });
    });
    ps.value = st.preset;
    bench.querySelector('#hud-preset-about').textContent = PRE[st.preset] ? PRE[st.preset].line : 'Your own mix. Pick a loadout to start again from one.';
    LAYERS.forEach(function (l) {
      var row = bench.querySelector('[data-layer="' + l.layer + '"]'), o = opt(l.layer, st.pick[l.layer]);
      fillSelect(row.querySelector('select'), l.layer);
      row.querySelector('.hud-about').textContent = o ? o.about : '';
      row.querySelector('.hud-pin').hidden = !st.pinned[l.layer];
      row.querySelector('.hud-pin').textContent = '📌';
      preview(l.layer, st.pick[l.layer], row.querySelector('.hud-mini'));
    });
  }
  function open() { build(); lastFocus = doc.activeElement; bench.hidden = false; paintBench(); requestAnimationFrame(function () { doc.body.classList.add('hud-open'); bench.querySelector('#hud-preset').focus(); }); if (window.FEEL) FEEL.play('open'); }
  function close() { if (!bench || bench.hidden) return; doc.body.classList.remove('hud-open'); bench.hidden = true; if (lastFocus && lastFocus.focus) lastFocus.focus(); }
  function toggle() { if (bench && !bench.hidden) close(); else open(); }

  function mount(h) {
    Object.keys(h || {}).forEach(function (k) { host[k] = h[k]; });
    defs(); reapply();
    var p = PRE[st.preset]; if (p && host.base && !saved.pick && st.preset !== 'desk') host.base(p.base);
    if (ask && PRE[ask] && host.base) host.base(PRE[ask].base);
    sound();
  }
  doc.addEventListener('keydown', function (e) {
    var t = e.target || {}; if (/INPUT|TEXTAREA|SELECT/.test(t.tagName) || t.isContentEditable || e.ctrlKey || e.metaKey || e.altKey) return;
    if ((e.key === 'h' || e.key === 'H') && !(host.keyTaken && host.keyTaken('h'))) { e.preventDefault(); toggle(); }
  });
  if (doc.body) { defs(); reapply(); } else doc.addEventListener('DOMContentLoaded', function () { defs(); reapply(); });

  window.HUD = {
    rows: R, state: function () { return JSON.parse(JSON.stringify(st)); }, mount: mount, reapply: reapply, many: many,
    choose: function (L, id) { return choose(L, id, true); }, loadout: loadout, roll: roll, open: open, close: close, toggle: toggle,
    palette: function (role) { var v = VARS['color/' + st.pick.color]; return v && v[role] ? v[role].split('|') : null; },
    sig: function () { return LAYERS.map(function (l) { return st.pick[l.layer]; }).join('.'); },
    options: function (L) { return (OPT[L] || []).slice(); }, layers: function () { return LAYERS.slice(); }
  };
})();
