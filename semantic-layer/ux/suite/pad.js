/* The suite with a game controller (Will, 2026-12-16: "show the controller moving the UX around ... radial menus a lot").
   Built on forms/pad.js (its polling loop, edge detection, held-direction repeat and spatial focus scoring), cut to the
   suite and read from objects, not CSV tables: every button is a padbinding: object whose fires row names a padaction:,
   the hint strip is padhint: objects inside padcontext: objects (the first context whose pad_when holds wins), and every
   number is a padtune: object (rows/objects.csv). Remap a button by changing its fires row.

   What the controller does is what a person does with a mouse, sent as the same events: the left stick moves a pointer
   of its own (dead zone, a response curve, and acceleration when leaned a while), and what it passes over gets the same
   pointerover/enter/move events a mouse gives, so hover tips and the top-edge menu work unchanged; A sends
   pointerdown/up/click (on a field it sends a drag, so drag and drop runs through app.js dragSource unchanged); X sends
   contextmenu, so the ranked behaviour list of whatever is under the pointer opens, and always as a ring while the
   controller is in use, even in the Desk look (actions.js asks SUITE_PAD.rings()). The right stick picks a wedge;
   letting go (or A) runs it. LB and LT are left free for the voice module: when window.VOICE is there, they go to
   VOICE.padButton(name, down).

   It also draws itself: #padpad is an original drawing of a generic controller (no maker's marks) that lights each
   button and leans each stick as it is used, so a recording shows what the hands are doing; #padhints says what each
   button does right now. Nothing is drawn and no loop runs until a controller is connected. */
(function () {
  'use strict';
  var O = window.SUITE_OBJ; if (!O || !O.X.by['padtune:deadzone']) return;
  var X = O.X, body = document.body;
  var APP = function () { return window.SUITE_APP; }, ACT = function () { return window.SUITE_ACTIONS; };
  function tune(k) { return X.one('padtune:' + k, 'value'); }
  function N(k) { return +tune(k); }

  /* ---- the rows, read once ---- */
  var BIND = O.of('padbinding').map(function (e) {
    var d = X.one(e, 'pad_dir');
    return { e: e, name: e.slice(11), index: +X.one(e, 'pad_index'), input: X.one(e, 'pad_input'), label: X.one(e, 'label'), glyph: X.one(e, 'glyph'),
      act: X.one(e, 'fires').slice(10), dir: d ? d.split(',').map(Number) : null };
  });
  var BY = {}; BIND.forEach(function (b) { BY[b.name] = b; });
  var BUTTONS = BIND.filter(function (b) { return b.input === 'button'; }), STICKS = BIND.filter(function (b) { return b.input === 'stick'; });
  var CTX = O.of('padcontext').map(function (e) {
    return { id: e.slice(11), when: X.one(e, 'pad_when'), label: X.one(e, 'label'),
      hints: X.contents(e).map(function (h) { return { b: X.one(h, 'hint_for').slice(11), label: X.one(h, 'label') }; }) };
  });

  /* ---- state ---- */
  var S = { on: false, using: false, raf: 0, lastT: 0, prev: {}, held: {}, x: innerWidth / 2, y: innerHeight / 2, leanSince: 0, hover: null, cur: null,
    down: null, carry: null, swallowUp: false, armed: null, lit: {}, glide: null, overlay: true, ctx: '', sig: '', frame: 0, pad: null, log: [] };
  try { S.overlay = localStorage.getItem('suite.padoverlay') !== 'off'; } catch (e) { }
  var still = function () { return body.dataset.calm === '1' || !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches); };
  var cue = function (c) { if (window.FEEL && FEEL.play) try { FEEL.play(c, { force: true }); } catch (e) { } };   /* off until the person turns sound on (feel.js) */
  var say = function (t) { var a = APP(); if (a && a.toast) a.toast(t); };
  function visible(el) { if (!el || !el.isConnected) return false; if (el.checkVisibility) return el.checkVisibility({ checkVisibilityCSS: true }); var r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; }
  var OURS = '#padptr,#padfocus,#padpad,#padhints';

  /* ---- what we draw: the pointer, the focus ring, the controller and its hints ---- */
  var ptr, fring, pad, hints;
  var SVGNS = 'http://www.w3.org/2000/svg';
  /* An original generic controller: two grips, offset sticks, a cross, four lettered face buttons, two small middle
     buttons and a round middle button, bumpers and triggers. Each part carries its standard-layout index (data-i), each
     stick its first axis (data-s), so lighting follows the hardware whatever the rows map it to. */
  var DRAW = '<svg viewBox="0 0 300 196" aria-hidden="true">' +
    '<g class="trig"><rect class="tr" data-i="6" x="56" y="4" width="52" height="16" rx="7"/><rect class="tf" data-f="6" x="56" y="4" width="52" height="16" rx="7"/><text x="82" y="16">LT</text>' +
    '<rect class="tr" data-i="7" x="192" y="4" width="52" height="16" rx="7"/><rect class="tf" data-f="7" x="192" y="4" width="52" height="16" rx="7"/><text x="218" y="16">RT</text></g>' +
    '<rect class="bump" data-i="4" x="44" y="24" width="72" height="14" rx="7"/><text class="bt" x="80" y="35">LB</text>' +
    '<rect class="bump" data-i="5" x="184" y="24" width="72" height="14" rx="7"/><text class="bt" x="220" y="35">RB</text>' +
    '<path class="shell" d="M74 40C108 31 192 31 226 40C262 49 282 74 292 114C301 152 291 186 264 188C243 190 229 172 215 153C203 137 186 132 150 132C114 132 97 137 85 153C71 172 57 190 36 188C9 186 -1 152 8 114C18 74 38 49 74 40Z"/>' +
    '<g class="stick" data-s="0"><circle class="well" cx="82" cy="80" r="23"/><circle class="knob" data-i="10" cx="82" cy="80" r="14"/><text x="82" y="85">L</text></g>' +
    '<g class="stick" data-s="2"><circle class="well" cx="186" cy="126" r="21"/><circle class="knob" data-i="11" cx="186" cy="126" r="13"/><text x="186" y="131">R</text></g>' +
    '<g class="dpad"><circle class="well" cx="114" cy="126" r="25"/>' +
    '<path class="dp" data-i="12" d="M107 105h14v14l-7 6-7-6z"/><path class="dp" data-i="13" d="M107 147h14v-14l-7-6-7 6z"/>' +
    '<path class="dp" data-i="14" d="M93 119v14h14l6-7-6-7z"/><path class="dp" data-i="15" d="M135 119v14h-14l-6-7 6-7z"/></g>' +
    '<g class="face"><circle class="fb" data-i="3" cx="220" cy="60" r="11"/><text x="220" y="65">Y</text>' +
    '<circle class="fb" data-i="2" cx="198" cy="81" r="11"/><text x="198" y="86">X</text>' +
    '<circle class="fb" data-i="1" cx="242" cy="81" r="11"/><text x="242" y="86">B</text>' +
    '<circle class="fb" data-i="0" cx="220" cy="102" r="11"/><text x="220" y="107">A</text></g>' +
    '<rect class="mid" data-i="8" x="124" y="72" width="16" height="10" rx="5"/><rect class="mid" data-i="9" x="160" y="72" width="16" height="10" rx="5"/>' +
    '<circle class="home" data-i="16" cx="150" cy="54" r="9"/><circle class="homering" cx="150" cy="54" r="4.5"/>' +
    '</svg>';
  function build() {
    if (ptr) return;
    ptr = document.createElement('div'); ptr.id = 'padptr'; ptr.setAttribute('aria-hidden', 'true'); ptr.innerHTML = '<i></i>'; body.appendChild(ptr);
    fring = document.createElement('div'); fring.id = 'padfocus'; fring.setAttribute('aria-hidden', 'true'); body.appendChild(fring);
    pad = document.createElement('div'); pad.id = 'padpad'; pad.setAttribute('aria-hidden', 'true'); pad.innerHTML = DRAW; body.appendChild(pad);
    hints = document.createElement('div'); hints.id = 'padhints'; hints.setAttribute('role', 'status'); hints.setAttribute('aria-label', 'What the controller buttons do here'); body.appendChild(hints);
    placePointer();
  }
  function show() { build(); body.classList.add('pad-on'); body.classList.toggle('pad-using', S.using); pad.hidden = !S.overlay; hints.hidden = !S.overlay; }
  function hide() { body.classList.remove('pad-on', 'pad-using', 'pad-carry'); if (fring) fring.classList.remove('on'); }

  /* ---- who is driving: a real mouse that really moves hands the page back to it ---- */
  function using(on) {
    if (S.using === on) return; S.using = on; body.classList.toggle('pad-using', on);
    if (!on) { S.cur = null; if (fring) fring.classList.remove('on'); }
  }
  var lastReal = null;
  addEventListener('pointermove', function (e) { if (!e.isTrusted || e.pointerType === 'touch') return; var p = lastReal; lastReal = [e.clientX, e.clientY]; if (p && Math.hypot(p[0] - e.clientX, p[1] - e.clientY) > 3) using(false); }, { capture: true, passive: true });
  addEventListener('pointerdown', function (e) { if (e.isTrusted) using(false); }, { capture: true, passive: true });

  /* ---- the pointer, and the events a mouse would send ---- */
  function placePointer() {
    if (!ptr) return; ptr.style.transform = 'translate3d(' + Math.round(S.x) + 'px,' + Math.round(S.y) + 'px,0)';
    [pad, hints].forEach(function (n) { if (!n || n.hidden) return; var r = n.getBoundingClientRect(); n.classList.toggle('dodge', (S.x > r.left - 24 && S.x < r.right + 24 && S.y > r.top - 24 && S.y < r.bottom + 24)); });
  }
  function under() { var el = document.elementFromPoint(S.x, S.y); return el && el.closest && el.closest(OURS) ? null : el; }
  function fire(el, type, o) {
    var init = Object.assign({ bubbles: true, cancelable: true, composed: true, view: window, clientX: S.x, clientY: S.y, screenX: S.x, screenY: S.y,
      pointerId: 7, pointerType: 'mouse', isPrimary: true, button: 0, buttons: S.down || S.carry ? 1 : 0, detail: 1 }, o || {});
    var ev = /^pointer/.test(type) && window.PointerEvent ? new PointerEvent(type, init) : new MouseEvent(type, init);
    (el || body).dispatchEvent(ev); return ev;
  }
  function chain(el) { var out = []; for (var n = el; n && n.nodeType === 1; n = n.parentNode) out.push(n); return out; }
  function hover() {
    var el = under(); fire(el, 'pointermove'); fire(el, 'mousemove');
    if (el === S.hover) return;
    var old = chain(S.hover), now = chain(el), was = S.hover; S.hover = el;
    if (was && was.isConnected) { fire(was, 'pointerout', { relatedTarget: el }); fire(was, 'mouseout', { relatedTarget: el }); }
    old.filter(function (n) { return now.indexOf(n) < 0 && n.isConnected; }).forEach(function (n) { fire(n, 'pointerleave', { bubbles: false }); fire(n, 'mouseleave', { bubbles: false }); });
    if (el) { fire(el, 'pointerover', { relatedTarget: was }); fire(el, 'mouseover', { relatedTarget: was }); }
    now.filter(function (n) { return old.indexOf(n) < 0; }).reverse().forEach(function (n) { fire(n, 'pointerenter', { bubbles: false }); fire(n, 'mouseenter', { bubbles: false }); });
    var hot = el && el.closest && el.closest(tune('focusable') + ',.mk,.chip,' + tune('draggable'));
    document.querySelectorAll('.padhover').forEach(function (n) { if (n !== hot) n.classList.remove('padhover'); });
    if (hot) hot.classList.add('padhover');
    if (ptr) ptr.classList.toggle('hot', !!hot);
  }
  function setPointer(x, y) {
    S.x = Math.max(2, Math.min(innerWidth - 2, x)); S.y = Math.max(2, Math.min(innerHeight - 2, y));
    placePointer(); hover();
  }
  function glideTo(x, y) {   /* the pointer follows focus with a short eased glide (none with reduced motion) */
    if (still() || !N('glide_ms')) { S.glide = null; return setPointer(x, y); }
    S.glide = { x0: S.x, y0: S.y, x1: x, y1: y, t0: performance.now(), ms: N('glide_ms') };
  }
  function stepGlide(t) {
    var g = S.glide; if (!g) return; var k = Math.min(1, (t - g.t0) / g.ms), e = 1 - Math.pow(1 - k, 3);
    setPointer(g.x0 + (g.x1 - g.x0) * e, g.y0 + (g.y1 - g.y0) * e); if (k >= 1) S.glide = null;
  }
  function lean(ax, ay, dt, t) {   /* the left stick: dead zone, a response curve, and speed that builds while fully leaned */
    var m = Math.hypot(ax, ay), dz = N('deadzone');
    if (m <= dz) { S.leanSince = 0; return false; }
    if (!S.leanSince) S.leanSince = t;
    var k = Math.pow((Math.min(1, m) - dz) / (1 - dz), N('pointer_curve')), ramp = Math.min(1, (t - S.leanSince) / N('pointer_ramp_ms'));
    var v = (N('pointer_speed') + (N('pointer_max') - N('pointer_speed')) * ramp * ramp * k) * k;
    S.glide = null; S.cur = null; if (fring) fring.classList.remove('on');
    setPointer(S.x + ax / m * v * dt, S.y + ay / m * v * dt);
    if (S.carry) fire(under(), 'pointermove', { buttons: 1 });
    return true;
  }

  /* ---- spatial focus (forms/pad.js pick(), without its regions): the nearest thing that way ---- */
  function scope() {
    var ch = document.getElementById('chooser'); if (ch && !ch.hidden) return ch;
    var dl = [].slice.call(document.querySelectorAll('[role=dialog],[aria-modal=true],#objdlg')).filter(function (d) { return !d.hidden && visible(d) && d.id !== 'chooser'; }).pop();
    return dl || document;
  }
  function pool() {
    var sc = scope();
    return [].slice.call(sc.querySelectorAll(tune('focusable'))).filter(function (e) { return !e.disabled && !e.closest('[inert],' + OURS) && visible(e) && !(e.closest('#menubar') && !body.classList.contains('menu-on')); });
  }
  function pick(a, dx, dy, els, from) {
    var ac = [a.left + a.width / 2, a.top + a.height / 2], best = null, bs = Infinity, vw = innerWidth, vh = innerHeight;
    els.forEach(function (el) {
      if (el === from || (from && (el.contains(from) || from.contains(el)))) return;
      var b = el.getBoundingClientRect(); if (b.width <= 0 || b.height <= 0) return;
      if (!(b.right > 0 && b.bottom > 0 && b.left < vw && b.top < vh)) return;
      var bc = [b.left + b.width / 2, b.top + b.height / 2], along = (bc[0] - ac[0]) * dx + (bc[1] - ac[1]) * dy; if (along < 1) return;
      var T = 4; if (dx > 0 ? b.left < a.right - T : dx < 0 ? b.right > a.left + T : dy > 0 ? b.top < a.bottom - T : b.bottom > a.top + T) return;
      var gap = dx > 0 ? Math.max(0, b.left - a.right) : dx < 0 ? Math.max(0, a.left - b.right) : dy > 0 ? Math.max(0, b.top - a.bottom) : Math.max(0, a.top - b.bottom);
      var cross = dx ? Math.max(0, b.top - a.bottom, a.top - b.bottom) : Math.max(0, b.left - a.right, a.left - b.right), off = dx ? Math.abs(bc[1] - ac[1]) : Math.abs(bc[0] - ac[0]);
      var sc = gap + .25 * along + 3 * cross + .5 * off; if (sc < bs) { bs = sc; best = el; }
    });
    return best;
  }
  function placeRing(el) {
    if (!fring || !el || !el.isConnected) return; var r = el.getBoundingClientRect(), p = 4;
    fring.style.transitionDuration = still() ? '0ms' : N('glide_ms') + 'ms';
    fring.style.left = Math.round(r.left - p) + 'px'; fring.style.top = Math.round(r.top - p) + 'px';
    fring.style.width = Math.round(r.width + 2 * p) + 'px'; fring.style.height = Math.round(r.height + 2 * p) + 'px'; fring.classList.add('on');
  }
  function focusOn(el) {
    S.cur = el; try { el.focus({ preventScroll: false }); } catch (e) { }
    var r = el.getBoundingClientRect(); placeRing(el); glideTo(r.left + r.width / 2, r.top + r.height / 2);
  }
  function step(dx, dy) {
    var rg = ring();
    if (rg) { var k = { '0,-1': 'ArrowUp', '0,1': 'ArrowDown', '-1,0': 'ArrowLeft', '1,0': 'ArrowRight' }[dx + ',' + dy]; (rg.contains(document.activeElement) ? document.activeElement : rg).dispatchEvent(new KeyboardEvent('keydown', { key: k, code: k, bubbles: true, cancelable: true })); cue('tick'); return true; }
    var from = S.cur && S.cur.isConnected && visible(S.cur) ? S.cur : null, a = from ? from.getBoundingClientRect() : { left: S.x, right: S.x, top: S.y, bottom: S.y, width: 0, height: 0 };
    var n = pick(a, dx, dy, pool(), from);
    if (n) { focusOn(n); cue('tick'); return true; }
    if (fring && !still() && fring.animate) fring.animate([{ transform: 'translate(0,0)' }, { transform: 'translate(' + dx * 6 + 'px,' + dy * 6 + 'px)' }, { transform: 'translate(0,0)' }], { duration: 160, easing: 'ease-out' });
    cue('refuse'); return false;
  }

  /* ---- ring menus: the suite's own (actions.js draws it as a ring while the controller drives) and the Start ring ---- */
  function ring() { var m = document.querySelector('.ctx.radial'); return m && m.isConnected ? m : null; }
  function wedges(m) { return [].slice.call(m.querySelectorAll('.citem')).filter(function (b) { return !b.disabled && b.getAttribute('aria-disabled') !== 'true'; }); }
  function nearest(m, x, y) {
    var ang = Math.atan2(y, x), best = null, bd = Infinity;
    wedges(m).forEach(function (b) {
      var dx = parseFloat(b.style.getPropertyValue('--dx')) || 0, dy = parseFloat(b.style.getPropertyValue('--dy')) || 0; if (!dx && !dy) return;
      var d = Math.abs(Math.atan2(dy, dx) - ang); d = Math.min(d, 2 * Math.PI - d); if (d < bd) { bd = d; best = b; }
    });
    return best;
  }
  function arm(b) {
    if (b === S.armed) return; var m = ring(); if (m) m.querySelectorAll('.padpick').forEach(function (n) { n.classList.remove('padpick'); });
    S.armed = b; if (b) { b.classList.add('padpick'); b.focus(); cue('tick'); }
  }
  function runWedge(b) { if (!b || !b.isConnected) return false; S.armed = null; b.classList.add('padpress'); cue('tap'); b.click(); return true; }
  function openRing() {
    if (ring()) { closeRings(); return; }
    var el = under() || document.getElementById('view');
    fire(el, 'contextmenu', { button: 2, buttons: 2 });
    if (!ring() && ACT()) ACT().open('canvas', {}, S.x, S.y);   /* nothing of its own here: the view's list */
    if (ring()) { cue('open'); hideTip(); }
  }
  function hideTip() { var tp = document.getElementById('tip'); if (tp) tp.hidden = true; }
  function closeRings() { var t = document.querySelector('.padtop'); if (t) t.remove(); if (ACT()) ACT().close(); S.armed = null; cue('close'); }
  function placeWedges(bs, r) { bs.forEach(function (b, i) { var a = -Math.PI / 2 + i * 2 * Math.PI / bs.length; b.style.setProperty('--dx', (Math.cos(a) * r).toFixed(1) + 'px'); b.style.setProperty('--dy', (Math.sin(a) * r).toFixed(1) + 'px'); }); }
  function topMenu() {   /* Start: the top menu (rows menu) as a ring of its menus, each opening into a ring of its items */
    if (scope() !== document) return cue("refuse");   /* Start respects the same dialog boundary as D-pad focus (AG-19). */
    if (ring()) closeRings();
    var R = window.SUITE_ROWS || {}, A = APP(), st = A.st, groups = [];
    (R.menu || []).forEach(function (m) { if (groups.indexOf(m.menu) < 0) groups.push(m.menu); });
    var m = document.createElement('div'); m.className = 'ctx radial padtop'; m.setAttribute('role', 'menu');
    var stg = document.getElementById('stage').getBoundingClientRect();
    m.style.left = Math.round(stg.left + stg.width / 2) + 'px'; m.style.top = Math.round(Math.max(230, Math.min(innerHeight - 240, stg.top + stg.height / 2))) + 'px';
    var t = document.createElement('div'); t.className = 'ctitle'; t.textContent = 'Menu'; m.appendChild(t);
    function btn(label, cls, fn, title) { var b = document.createElement('button'); b.className = 'citem' + (cls ? ' ' + cls : ''); b.setAttribute('role', 'menuitem'); b.textContent = label; if (title) b.title = title; b.onclick = fn; m.appendChild(b); return b; }
    function items(g) {
      var out = [];
      R.menu.filter(function (x) { return x.menu === g; }).forEach(function (x) {
        if (x.do === 'looks') (R.looks || []).forEach(function (L) { out.push([(st.look === L.id ? '● ' : '') + L.title, function () { A.setLook(L.id); }, L.about]); });
        else if (x.do === 'zonecue' && window.SUITE_ACTIONS) { var Z = SUITE_ACTIONS.zones; Z.cues.forEach(function (q) { out.push([(Z.cue() === q[0] ? '● ' : '') + q[1], function () { Z.setCue(q[0]); A.toast(q[1]); }, q[2]]); }); }   /* rows zonecue:* */
        else if (x.do === 'mode') out.push([st.mode === 'edit' ? 'Use the data' : 'Edit the suite', function () { A.act('mode'); }, x.about]);
        else if (x.label) out.push([x.label.replace(/…$/, ''), function () { A.act(x.do); }, x.about]);
      });
      return out;
    }
    function first() {
      [].slice.call(m.querySelectorAll('.citem')).forEach(function (b) { b.remove(); }); t.textContent = 'Menu';
      var bs = groups.map(function (g) { return btn(g + ' ▸', 'cgroupb', function () { open(g); }, items(g).map(function (i) { return i[0]; }).join(' · ')); });
      placeWedges(bs, 150); again(bs[0]);
    }
    function open(g) {
      [].slice.call(m.querySelectorAll('.citem')).forEach(function (b) { b.remove(); }); t.textContent = g;
      var back = btn('◂ ' + g, 'cback', first), bs = items(g).map(function (i) { return btn(i[0], '', function () { m.remove(); i[1](); }, i[2]); });
      placeWedges([back].concat(bs), bs.length > 8 ? 190 : 150); again(bs[0] || back); cue('open');
    }
    function again(f) { m.classList.remove('in'); requestAnimationFrame(function () { requestAnimationFrame(function () { m.classList.add('in'); f && f.focus(); }); }); S.armed = null; }
    m.addEventListener('keydown', function (e) {
      var bs = wedges(m), i = bs.indexOf(document.activeElement);
      if (e.key === 'Escape') { m.remove(); return; }
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight') { e.preventDefault(); bs[(i + 1) % bs.length].focus(); }
      if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') { e.preventDefault(); bs[(i - 1 + bs.length) % bs.length].focus(); }
    });
    body.appendChild(m); first(); cue('open'); hideTip();
    return m;
  }
  document.addEventListener('pointerdown', function (e) { var t = document.querySelector('.padtop'); if (t && !t.contains(e.target)) t.remove(); }, true);

  /* ---- the actions a binding fires (padaction: objects) ---- */
  function under0() { return under() || body; }
  function clickEl(el) {
    if (el.tagName === 'SELECT') { el.focus(); el.selectedIndex = (el.selectedIndex + 1) % el.options.length; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); return; }
    if (/INPUT|TEXTAREA/.test(el.tagName) && !/checkbox|radio|button|submit/.test(el.type)) { el.focus(); return; }
    fire(el, 'click');
  }
  function drop() { var el = under0(); fire(el, 'pointerup', { buttons: 0 }); fire(el, 'mouseup', { buttons: 0 }); S.carry = null; body.classList.remove('pad-carry'); }
  function putBack() { S.carry = null; body.classList.remove('pad-carry'); fire(body, 'pointerup', { buttons: 0, clientX: -80, clientY: -80 }); cue('close'); }   /* let go off the page: app.js drops on nothing */
  var DO = {
    use: function (down) {
      if (down) {
        var rg = ring();
        if (rg) { var b = rg.contains(document.activeElement) && document.activeElement.classList.contains('citem') ? document.activeElement : (under() && under().closest('.citem')); runWedge(b); S.swallowUp = true; return; }
        if (S.carry) { drop(); S.swallowUp = true; return; }
        if (S.glide) { var g = S.glide; S.glide = null; setPointer(g.x1, g.y1); }
        var el = under(); if (!el) return;
        var dr = el.closest(tune('draggable'));
        if (ptr) ptr.classList.add('press');
        fire(el, 'pointerdown', { buttons: 1 }); fire(el, 'mousedown', { buttons: 1 });
        if (dr) {   /* pick it up: past app.js's 6 px threshold at once, so the ghost shows */
          S.carry = { el: dr, x0: S.x, y0: S.y };
          fire(el, 'pointermove', { buttons: 1, clientX: S.x + 8, clientY: S.y + 2 }); fire(el, 'pointermove', { buttons: 1 });
          body.classList.add('pad-carry'); return;
        }
        S.down = { el: el }; return;
      }
      if (ptr) ptr.classList.remove('press');
      if (S.swallowUp) { S.swallowUp = false; return; }
      if (S.carry) { if (Math.hypot(S.x - S.carry.x0, S.y - S.carry.y0) > N('drag_hold_px')) drop(); return; }   /* a held drag drops on letting go; a tap keeps carrying */
      if (!S.down) return; var d = S.down; S.down = null; var u = under() || d.el;
      fire(u, 'pointerup'); fire(u, 'mouseup');
      if (d.el.isConnected) clickEl(d.el); cue('tap');
      setTimeout(function () { if (S.cur && !S.cur.isConnected) S.cur = null; }, 80);
    },
    back: function () {
      if (S.carry) return putBack();
      if (document.querySelector('.padtop') || ring()) return closeRings();
      var a = document.activeElement; if (a && /INPUT|TEXTAREA|SELECT/.test(a.tagName)) { a.blur(); return cue('close'); }
      var ch = document.getElementById('chooser'); if (ch && !ch.hidden) { APP().chooser(false); return cue('close'); }
      (a && a !== body ? a : document).dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', code: 'Escape', bubbles: true, cancelable: true })); cue('close');
    },
    ring: openRing,
    sheet_next: function () {
      var D = window.SUITE_DASH, AC = ACT(); if (ring()) closeRings();
      if (!D || !D.on()) { say('One sheet so far: the + beside it makes another'); return cue('refuse'); }
      var s = D.state(); AC.DO.dashactive({ sheet: (s.active + 1) % s.sheets.length }); cue('tab');
    },
    panel_next: function () {
      var bs = [].slice.call(document.querySelectorAll('#tabs button[data-t]')), i = bs.map(function (b) { return b.dataset.t; }).indexOf(APP().st.tab);
      var nb = bs[(i + 1) % bs.length]; if (nb) { nb.click(); cue('tab'); }
    },
    topmenu: function () { if (document.querySelector('.padtop')) return closeRings(); topMenu(); },
    undo: function () { APP().undo(); },
    voice: function () { },
    overlay: function () { S.overlay = !S.overlay; try { localStorage.setItem('suite.padoverlay', S.overlay ? 'on' : 'off'); } catch (e) { } show(); },
    pointer: function () { }, pick: function () { }, focus: function () { }
  };
  function run(act, down, b) {
    if (S.carry && down && /^(ring|mode|sheet_next|panel_next|topmenu|undo)$/.test(act)) { cue('refuse'); return say('Drop it first (A), or B to put it back'); }   /* nothing else moves while a field is in hand */
    if (act === 'voice') { if (window.VOICE && typeof VOICE.padButton === 'function') try { VOICE.padButton(b.name, down); } catch (e) { } return; }
    if (act === 'use') return DO.use(down);
    if (!down) return;
    if (scope() !== document && !/^(focus|use|back|voice|overlay)$/.test(act)) { cue('refuse'); return; }   /* behind an open dialog only the dialog moves (Antigravity AG4-05) */
    var beh = X.one('padaction:' + act, 'runs');   /* an action that is also a suite behaviour runs that behaviour's handler */
    if (beh && ACT() && ACT().DO[X.one(beh, 'do')]) { if (ring()) closeRings(); return ACT().DO[X.one(beh, 'do')]({}); }
    if (act === 'focus' && b.dir) return step(b.dir[0], b.dir[1]);
    if (DO[act]) return DO[act]();
  }

  /* ---- the hint strip: the first situation that holds, from rows ---- */
  function holds(w) {
    if (w === 'always') return true; if (w === 'ring') return !!ring(); if (w === 'carry') return !!S.carry;
    var i = w.indexOf(':'), k = w.slice(0, i), sel = w.slice(i + 1);
    if (k === 'open') { var e = document.querySelector(sel); return !!(e && !e.hidden && visible(e)); }
    if (k === 'over') { var u = S.cur && S.cur.isConnected ? S.cur : under(); return !!(u && u.closest && u.closest(sel)); }
    return false;
  }
  function context() { for (var i = 0; i < CTX.length; i++) if (holds(CTX[i].when)) return CTX[i]; return null; }
  function glyphOf(b) { return b.dir ? '✛' : b.glyph; }
  function paintHints() {
    if (!hints || hints.hidden) return;
    var c = context(); if (!c) return; var st = APP() && APP().st, voice = !!(window.VOICE && VOICE.padButton);
    var list = c.hints.filter(function (h) { var b = BY[h.b]; return b && (b.act !== 'voice' || voice); });
    var sig = c.id + '|' + (st && st.mode) + '|' + voice; if (sig === S.sig) return; S.sig = sig; S.ctx = c.id;
    hints.dataset.context = c.id;
    hints.innerHTML = list.map(function (h) {
      var b = BY[h.b], lab = h.label.replace('{mode}', st && st.mode === 'edit' ? 'Use mode' : 'Edit mode');
      return '<span class="ph" data-b="' + b.name + '" data-i="' + (b.input === 'button' ? b.index : 's' + b.index) + '"><i class="pg pg-' + (b.dir ? 'dpad' : b.input === 'stick' ? 'stick' : b.name.length > 1 ? 'pill' : 'face') + '">' + glyphOf(b) + '</i><b>' + lab + '</b></span>';
    }).join('');
  }

  /* ---- lighting the drawing (and the hints) from the controller as it is ---- */
  function light(p, t) {
    if (!pad || pad.hidden) return;
    var ms = N('press_ms');
    p.buttons.forEach(function (bt, i) {
      var on = !!bt && (bt.pressed || bt.value > .5); if (on) S.lit[i] = t + ms;
      var lit = on || (S.lit[i] || 0) > t;
      pad.querySelectorAll('[data-i="' + i + '"]').forEach(function (n) { n.classList.toggle('on', lit); });
      if (hints) hints.querySelectorAll('.ph[data-i="' + i + '"]').forEach(function (n) { n.classList.toggle('on', lit); });
      var f = pad.querySelector('[data-f="' + i + '"]'); if (f) f.style.transform = 'scaleX(' + Math.max(0, Math.min(1, bt ? bt.value || (bt.pressed ? 1 : 0) : 0)).toFixed(2) + ')';
    });
    var dz = N('deadzone');
    [0, 2].forEach(function (s) {
      var x = p.axes[s] || 0, y = p.axes[s + 1] || 0, g = pad.querySelector('.stick[data-s="' + s + '"]'), k = g && g.querySelector('.knob'); if (!k) return;
      var on = Math.hypot(x, y) > dz; g.classList.toggle('lean', on);
      k.style.transform = 'translate(' + (x * 9).toFixed(1) + 'px,' + (y * 9).toFixed(1) + 'px)';
      if (hints) hints.querySelectorAll('.ph[data-i="s' + s + '"]').forEach(function (n) { n.classList.toggle('on', on); });
    });
  }

  /* ---- the polling loop (runs only while a controller is connected) ---- */
  var down = function (b) { return !!b && (b.pressed || b.value > .5); };
  function readPad() { var l = navigator.getGamepads ? navigator.getGamepads() : []; for (var i = 0; i < (l || []).length; i++) if (l[i] && l[i].connected) return l[i]; return null; }
  function repeat(key, t, fire_) { var h = S.held[key]; if (!h) { S.held[key] = { next: t + N('repeat_delay') }; fire_(); return; } if (t >= h.next) { h.next = t + N('repeat_rate'); fire_(); } }
  function tick(t) {
    var p = readPad(); if (!p) { stop(); return; }
    S.raf = requestAnimationFrame(tick); S.pad = p;
    var dt = S.lastT ? Math.min(.1, (t - S.lastT) / 1000) : 0; S.lastT = t; S.frame++;
    var touched = false, dirs = {};
    BUTTONS.forEach(function (b) {
      var on = down(p.buttons[b.index]), was = !!S.prev[b.name]; S.prev[b.name] = on;
      if (b.dir) { if (on) { dirs[b.name] = b; touched = true; } return; }
      if (on !== was) { if (b.act !== 'voice') touched = true; S.log.push([Math.round(t), b.name, on ? 1 : 0]); if (S.log.length > 200) S.log.shift(); run(b.act, on, b); }
    });
    Object.keys(S.held).forEach(function (k) { if (!dirs[k]) delete S.held[k]; });
    Object.keys(dirs).forEach(function (k) { repeat(k, t, function () { run('focus', true, dirs[k]); }); });
    STICKS.forEach(function (b) {
      var x = p.axes[b.index] || 0, y = p.axes[b.index + 1] || 0, m = Math.hypot(x, y);
      if (b.act === 'pointer') { if (lean(x, y, dt, t)) touched = true; }
      if (b.act === 'pick') {
        var rg = ring();
        if (rg) {
          if (m >= N('ring_arm')) { touched = true; arm(nearest(rg, x, y)); }
          else if (S.armed && m < N('ring_release') && N('ring_release') > 0) runWedge(S.armed);
        } else {
          S.armed = null; var dz = N('deadzone');
          if (m > dz) { touched = true; var el = under(), sc = el; while (sc && sc !== body && !(sc.scrollHeight > sc.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(sc).overflowY))) sc = sc.parentElement;
            var v = N('scroll_speed') * dt * (m - dz) / (1 - dz) / m; (sc && sc !== body ? sc : document.scrollingElement).scrollBy(x * v, y * v); }
        }
      }
    });
    stepGlide(t);
    if (touched) using(true);
    if (S.cur && S.frame % 6 === 0) { if (S.cur.isConnected && visible(S.cur)) placeRing(S.cur); else { S.cur = null; fring.classList.remove('on'); } }
    if (S.frame % 4 === 0) paintHints();
    light(p, t);
  }
  function start() { if (!S.raf) { S.on = true; S.lastT = 0; using(true); show(); paintHints(); S.raf = requestAnimationFrame(tick); } }
  function stop() { if (S.raf) cancelAnimationFrame(S.raf); S.raf = 0;
    // Unplugging ends a held voice input without a final button-up frame.
    BUTTONS.forEach(function (b) { if (b.act === 'voice' && S.prev[b.name]) run(b.act, false, b); });
    S.prev = {}; S.held = {}; if (S.carry) putBack(); if (S.on && !readPad()) { S.on = false; using(false); hide(); } }
  addEventListener('gamepadconnected', function () { start(); say('Controller connected: the left stick moves the pointer, X opens the ring'); });
  addEventListener('gamepaddisconnected', function () { setTimeout(function () { if (!readPad()) stop(); }, 0); });
  if (readPad()) setTimeout(start, 0);   /* a controller already awake when the page loads */

  /* ---- for actions.js, tests and the recorder ---- */
  window.SUITE_PAD = {
    rings: function () { return S.on && S.using; },   /* actions.js: while the controller drives, every right-click list is a ring */
    running: function () { return !!S.raf; }, bindings: BIND, contexts: CTX, context: function () { var c = context(); return c && c.id; },
    pointer: function () { return { x: S.x, y: S.y }; }, moveTo: function (x, y) { S.glide = null; setPointer(x, y); }, focus: function (el) { focusOn(el); },
    carrying: function () { return !!S.carry; }, log: S.log, overlay: function () { return S.overlay; }, topMenu: topMenu
  };
})();
