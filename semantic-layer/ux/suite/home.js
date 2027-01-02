/* Studio's home: one page that reaches everything Studio carries (Will 12-30: "start at a page that gives us access
   to everything"). Studio's menus stay tucked away; the doors here and the views themselves do the navigating.
   Rows: rows/homesections.csv (the sections), rows/homecards.csv (each door: a suite address, do:<action> or
   link:<page>), rows/hometakes.csv (two takes: a start page, or a quest log beside the view). The "Start with a layer"
   section is drawn from rows/layers.csv, so a new layer shows up here with no new row.
   Opens on a bare address; ?home=1 forces it, ?home=0 skips it, ?hometake=board|quest. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, R = S.R, h = A.h;
  var store = {
    ok: true,
    get: function (k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { store.ok = false; return null; } },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { store.ok = false; } }
  };
  var reduce = function () { return (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) || document.body.classList.contains('less') || !!(window.FEEL && FEEL.less); };
  function play(cue) { if (window.FEEL) try { FEEL.play(cue); } catch (e) { } }
  var ord = function (a, b) { return (+a.order || 0) - (+b.order || 0); };
  var qs = new URLSearchParams(A.search0 || '');
  var ui = { el: null, closing: null, shield: null, closeTimer: null, opener: null, inertEls: [], lastCard: store.get('suite.home.lastCard'), take: qs.get('hometake') || store.get('suite.home.take') || 'board' };
  if (qs.get('hometake')) store.set('suite.home.take', ui.take);   /* a take from the address is remembered like a pick */

  var DEFAULT_ESCAPE_DEFERS = '.palette, #owndlg, .dcard, .ctx, .ov, #chooser:not([hidden]), [role="dialog"], [role="menu"], [role="listbox"], #sres:not([hidden]), input, textarea, select, [contenteditable]:not([contenteditable="false"])';
  function sections() { return (R.homesections || []).slice().sort(ord); }
  function takes() { return (R.hometakes || []).slice().sort(ord); }
  function takeMeta(id) { var k = id || ui.take; return takes().filter(function (t) { return t.id === k; })[0] || { id: k, modal: k === 'board' ? 'yes' : 'no', initial_focus: k === 'board' ? '.hmtake.on' : '.hmsec.open .hmsech', restore_opener: 'yes', remember_card: k === 'board' ? 'yes' : 'no', capture_keys: k === 'board' ? 'yes' : 'no', scroll_focus: 'yes', exit_shield: 'yes', escape_defers: k === 'board' ? '' : DEFAULT_ESCAPE_DEFERS }; }
  function isModal() { return String(takeMeta().modal || (ui.take === 'board' ? 'yes' : 'no')).toLowerCase() === 'yes'; }
  function capturesKeys() { var m = takeMeta(); return String(m.capture_keys != null ? m.capture_keys : (isModal() ? 'yes' : 'no')).toLowerCase() === 'yes'; }
  function scrollFocus() { return String(takeMeta().scroll_focus || 'yes').toLowerCase() !== 'no'; }
  function exitShield() { var m = takeMeta(); return String(m.exit_shield != null ? m.exit_shield : 'yes').toLowerCase() !== 'no'; }
  function escapeDefers() { var m = takeMeta(); return m.escape_defers != null ? String(m.escape_defers).trim() : (isModal() ? '' : DEFAULT_ESCAPE_DEFERS); }
  function shouldDeferEscape(target) {
    var sel = escapeDefers();
    if (!sel || !ui.el) return false;
    var t = target && target.nodeType === 1 ? target : document.activeElement;
    if (!t || !t.closest || ui.el.contains(t)) return false;
    try { return !!t.closest(sel); } catch (e) { return false; }
  }
  function clearClosing() {
    if (ui.closeTimer) { clearTimeout(ui.closeTimer); ui.closeTimer = null; }
    if (ui.closing) { if (ui.closing.parentNode) ui.closing.remove(); ui.closing = null; }
    if (ui.shield) { if (ui.shield.parentNode) ui.shield.remove(); ui.shield = null; }
  }
  function makeShield(take) {
    var s = h('div', 'home-shield take-' + (take || ui.take), null, document.body);
    s.setAttribute('aria-hidden', 'true');
    ['pointerdown', 'mousedown', 'mouseup', 'click', 'contextmenu', 'auxclick'].forEach(function (ev) {
      s.addEventListener(ev, function (e) { e.preventDefault(); e.stopPropagation(); }, true);
    });
    return s;
  }
  function focusNode(n, reveal) {
    if (!n || !n.focus) return;
    try { n.focus(reveal ? { preventScroll: false } : { preventScroll: true }); }
    catch (e) { try { n.focus(); } catch (e2) { } }
    if (reveal && n.scrollIntoView) {
      try { n.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } catch (e) { }
    }
  }
  function syncInert(on) {
    ui.inertEls.forEach(function (n) { n.inert = false; });
    ui.inertEls = [];
    if (!on || !ui.el) return;
    Array.prototype.slice.call(document.body.children).forEach(function (c) {
      if (c === ui.el || c.inert || /^(SCRIPT|STYLE|LINK)$/.test(c.tagName)) return;
      c.inert = true; ui.inertEls.push(c);
    });
  }
  function tabbables(root) {
    if (!root) return [];
    return Array.prototype.slice.call(root.querySelectorAll('button:not([disabled]),a[href],input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')).filter(function (n) {
      return n.getClientRects().length > 0 && getComputedStyle(n).visibility !== 'hidden';
    });
  }
  function cardById(root, id) {
    if (!root || !id) return null;
    var list = root.querySelectorAll('.hmcard');
    for (var i = 0; i < list.length; i++) if (list[i].dataset.id === id) return list[i];
    return null;
  }
  function rememberCard(id) { if (!id) return; ui.lastCard = id; store.set('suite.home.lastCard', id); }
  function savedCard() { var v = store.get('suite.home.lastCard'); return store.ok ? v : ui.lastCard; }
  function focusInitial() {
    if (!ui.el) return;
    var meta = takeMeta(), target = null;
    if (String(meta.remember_card || 'no').toLowerCase() === 'yes') {
      var saved = savedCard();
      if (saved) target = cardById(ui.el, saved);
    }
    if (!target && meta.initial_focus) target = ui.el.querySelector(meta.initial_focus);
    if (!target) target = tabbables(ui.el)[0] || ui.el;
    focusNode(target, scrollFocus());
  }
  function origins() { return R.origins || []; }
  function cueOf(ds) {   /* the source colour of a dataset (rows/origins.csv), else the layer's own */
    if (!ds) return '';
    if (/^#[0-9a-f]{6}$/i.test(ds)) return ds;
    var o = origins().filter(function (o) { return String(o.datasets || '').split('|').indexOf(ds) >= 0; })[0];
    return o ? o.colour : '';
  }
  function grainOf(ds) { var g = (R.grains || []).filter(function (g) { return g.dataset === ds; })[0]; return g ? g.short : ''; }
  function titleOf(ds) { var d = S.byId && S.byId('datasets', ds); return d ? d.title : ds; }
  function layerCard(l, sec, order, extra) {   /* a door onto one layer: its first table, the layer turned on */
    var tabs = window.SUITE_LAYERS.tablesOf(l), first = tabs[0];
    return Object.assign({ id: 'layer-' + l.id, section: sec, order: order, title: l.label, glyph: '◫', go: '?ds=' + encodeURIComponent(first || '') + '&layers=' + encodeURIComponent(l.id), cue: first, about: l.about, tables: tabs }, extra || {});
  }
  function placed() { return (R.homecards || []).filter(function (c) { return /^layer:/.test(c.go); }).map(function (c) { return c.go.slice(6); }); }
  function layerCards() {   /* every layer not placed by a row gets a door in "Start with a layer", from rows/layers*.csv */
    var L = window.SUITE_LAYERS; if (!L) return []; var p = placed();
    return L.all().filter(function (l) { return p.indexOf(l.id) < 0; }).map(function (l) { return layerCard(l, 'layers', 100 + (+l.order || 0)); }).filter(function (c) { return c.tables.length; });
  }
  function cards(sec) {
    var L = window.SUITE_LAYERS;
    var rows = (R.homecards || []).filter(function (c) { return c.section === sec; }).map(function (c) {   /* go=layer:<id> places that layer's door here, with the row's title and glyph */
      if (!/^layer:/.test(c.go) || !L) return c; var l = L.all().filter(function (x) { return x.id === c.go.slice(6); })[0];
      return l ? layerCard(l, sec, c.order, { id: c.id, title: c.title || l.label, glyph: c.glyph || '◫', about: c.about || l.about }) : null;
    }).filter(Boolean);
    return rows.concat(sec === 'layers' ? layerCards() : []).sort(ord);
  }
  function wanted() {
    if (qs.get('home') === '1') return true;
    if (qs.get('home') === '0') return false;
    var keys = []; qs.forEach(function (v, k) { if (k !== 'hometake') keys.push(k); });
    return keys.length === 0;   /* only a bare address opens home: any other address (a view, a look, a link from a page) opens as asked; ?home=1 adds it */
  }

  function go(c) {
    var g = String(c.go || '');
    rememberCard(c.id);
    play('open');
    if (g.indexOf('do:') === 0) {
      var w = g.slice(3);
      if (w === 'close') { close({ restore: true }); return; }
      close({ restore: false, immediate: true });
      if (w === 'own') return window.SUITE_OWN ? SUITE_OWN.dialog() : A.chooser();
      var D = window.SUITE_ACTIONS && SUITE_ACTIONS.DO[w]; if (D) return D({});
      return;
    }
    if (g.indexOf('link:') === 0) { location.href = g.slice(5); return; }
    if (g.charAt(0) === '?') {
      var look = qs.get('look'); location.href = location.pathname + g + (look ? '&look=' + encodeURIComponent(look) : '');
    }
  }
  function door(c, into, i) {
    var b = h('button', 'hmcard', null, into); b.type = 'button'; b.dataset.id = c.id;
    var cue = cueOf(c.cue); if (cue) b.style.setProperty('--hc', cue);
    if (!reduce()) b.style.animationDelay = Math.min(i, 12) * 28 + 'ms';
    var top = h('span', 'hmtop', null, b); h('i', 'hmglyph', c.glyph || '•', top); h('b', null, c.title, top);
    if (ui.take === 'board' || ui.open === c.section) h('small', 'hmabout', c.about, b);
    if (c.tables && ui.take === 'board') {   /* the layer's tables: source on top of each chip, grain below (the object cue language) */
      var tb = h('span', 'hmtabs', null, b);
      c.tables.slice(0, 6).forEach(function (t) { var s = h('span', 'hmtab', null, tb), tc = cueOf(t); if (tc) s.style.setProperty('--tc', tc); h('em', null, titleOf(t).replace(/^[^:]*:\s*/, ''), s); var g = grainOf(t); if (g) h('u', null, g, s); });
      if (c.tables.length > 6) h('span', 'hmmore', '+' + (c.tables.length - 6), tb);
    }
    b.title = c.about || '';
    b.addEventListener('focus', function () { rememberCard(c.id); });
    b.onclick = function () { go(c); };
    return b;
  }
  function syncQuest() {
    if (!ui.el) return;
    ui.el.querySelectorAll('.hmsec').forEach(function (sec) {
      var sid = sec.dataset.sec, openNow = ui.open === sid;
      sec.classList.toggle('open', openNow);
      var sh = sec.querySelector('button.hmsech');
      if (sh) sh.setAttribute('aria-expanded', openNow);
      var grid = sec.querySelector('.hmgrid');
      if (grid) {
        grid.innerHTML = '';
        if (openNow) cards(sid).forEach(function (c, i) { door(c, grid, i); });
      }
    });
  }
  function render() {
    var first = !ui.el;
    if (first) { ui.el = h('div', 'home', null, document.body); ui.el.id = 'home'; ui.el.setAttribute('aria-label', 'Where do you want to start?'); }
    var el = ui.el, modal = isModal(); el.innerHTML = '';
    el.className = 'home take-' + ui.take + (first && !reduce() ? ' in' : '');
    if (modal) { el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.tabIndex = -1; }
    else { el.setAttribute('role', 'complementary'); el.removeAttribute('aria-modal'); el.removeAttribute('tabindex'); }
    document.body.classList.add('homing'); document.body.classList.toggle('home-board', ui.take === 'board');
    var head = h('header', 'hmhead', null, el), tt = h('div', 'hmtitle', null, head);
    h('small', 'hmkick', 'DERPYBase Studio', tt); h('h1', null, 'Where do you want to start?', tt);
    if (ui.take === 'board') h('p', 'hmsub', 'Every layer, the trace and the team’s own rows. The menus stay tucked away: the views do the navigating, and right-click on anything shows what it can do.', tt);
    var tools = h('div', 'hmtools', null, head);
    takes().forEach(function (t) {
      var b = h('button', 'hmtake' + (t.id === ui.take ? ' on' : ''), t.glyph + ' ' + t.label, tools); b.type = 'button'; b.dataset.take = t.id; b.title = t.about; b.setAttribute('aria-pressed', t.id === ui.take);
      b.onclick = function () {
        ui.take = t.id; store.set('suite.home.take', t.id);
        if (t.id === 'quest' && ui.open == null) ui.open = 'closer';
        play('morph'); render();
        var activeBtn = ui.el && ui.el.querySelector('.hmtake[data-take="' + t.id + '"]');
        focusNode(activeBtn, scrollFocus());
      };
    });
    var x = h('button', 'hmx', '×', tools); x.type = 'button'; x.title = 'Close and build (Esc). ⌂ beside the view title brings this back'; x.setAttribute('aria-label', 'Close'); x.onclick = function () { close({ restore: true }); };
    var body = h('div', 'hmbody', null, el), n = 0;
    sections().forEach(function (s) {
      var cs = cards(s.id); if (!cs.length) return;
      var sec = h('section', 'hmsec' + (ui.take === 'quest' && ui.open === s.id ? ' open' : ''), null, body); sec.dataset.sec = s.id;
      var sh = h(ui.take === 'quest' ? 'button' : 'div', 'hmsech', null, sec); if (ui.take === 'quest') { sh.type = 'button'; sh.setAttribute('aria-expanded', ui.open === s.id); sh.onclick = function () { ui.open = ui.open === s.id ? null : s.id; play('tick'); syncQuest(); }; }
      h('i', null, s.glyph, sh); h('b', null, s.label, sh); h('span', 'hmcount', String(cs.length), sh);
      if (ui.take === 'board') h('small', null, s.about, sh);
      var grid = h('div', 'hmgrid', null, sec);
      if (ui.take === 'quest' && ui.open !== s.id) return;
      cs.forEach(function (c) { door(c, grid, n++); });
    });
    syncInert(modal);
    if (first) focusInitial();
  }
  function open(take) {
    clearClosing();
    if (!ui.el) {
      var ae = document.activeElement;
      ui.opener = (ae && ae !== document.body && ae !== document.documentElement) ? ae : null;
    }
    if (take) ui.take = take;
    if (ui.take === 'quest' && ui.open == null) ui.open = 'closer';
    render(); play('open');
  }
  function close(opts) {
    if (!ui.el) return;
    var el = ui.el, meta = takeMeta(), restore = !opts || opts.restore !== false;
    var immediate = !!(opts && opts.immediate);
    var ae = document.activeElement;
    var hadFocus = !ae || ae === document.body || ae === document.documentElement || el.contains(ae);
    ui.el = null;
    clearClosing();
    syncInert(false);
    document.body.classList.remove('homing', 'home-board');
    if (reduce() || immediate) el.remove();
    else {
      ui.closing = el;
      el.inert = true;
      el.setAttribute('aria-hidden', 'true');
      el.removeAttribute('aria-modal');
      el.classList.add('out');
      if (exitShield()) ui.shield = makeShield(meta.id || ui.take);
      ui.closeTimer = setTimeout(function () {
        if (ui.closing === el) clearClosing();
        else if (el.parentNode) el.remove();
      }, 200);
    }
    var tgt = (ui.opener && ui.opener.isConnected && !ui.opener.disabled && ui.opener.getClientRects().length > 0) ? ui.opener : document.querySelector('#vhead .hmhome');
    ui.opener = null;
    if (restore && hadFocus && String(meta.restore_opener || 'yes').toLowerCase() !== 'no') {
      focusNode(tgt, false);
    }
  }
  function button() {   /* ⌂ beside the view title: home is one press away, with the menus hidden */
    var vh = document.getElementById('vhead'); if (!vh || vh.querySelector('.hmhome')) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'hmhome'; b.textContent = '⌂'; b.title = 'Studio home: every layer, the trace, the team’s own rows'; b.setAttribute('aria-label', 'Studio home');
    b.onclick = function () { if (ui.el) close({ restore: true }); else open(); };
    vh.insertBefore(b, vh.firstChild);
  }
  var STUDIO_MOD_KEYS = { o: 1, s: 1, k: 1, a: 1, z: 1, y: 1, '0': 1 };
  var NAV_KEYS = { ArrowUp: 1, ArrowDown: 1, ArrowLeft: 1, ArrowRight: 1, PageUp: 1, PageDown: 1, Home: 1, End: 1 };
  window.addEventListener('keydown', function (e) {
    if (!ui.el) return;
    if (e.key === 'Escape') {
      if (shouldDeferEscape(e.target)) return;
      e.preventDefault(); e.stopPropagation(); close({ restore: true }); return;
    }
    if (!capturesKeys()) return;
    if (e.key === 'Tab') {
      var list = tabbables(ui.el), reveal = scrollFocus();
      e.stopPropagation();
      if (!list.length) { e.preventDefault(); focusNode(ui.el, false); return; }
      var first = list[0], last = list[list.length - 1], ae = document.activeElement;
      if (!ui.el.contains(ae)) { e.preventDefault(); focusNode(e.shiftKey ? last : first, reveal); return; }
      if (e.shiftKey && ae === first) { e.preventDefault(); focusNode(last, reveal); return; }
      if (!e.shiftKey && ae === last) { e.preventDefault(); focusNode(first, reveal); return; }
      return;
    }
    if (!e.ctrlKey && !e.metaKey && !e.altKey) {
      if ((e.key === 'Enter' || e.key === ' ') && ui.el.contains(document.activeElement)) { e.stopPropagation(); return; }
      if (NAV_KEYS[e.key]) { e.stopPropagation(); return; }
    }
    e.stopPropagation();
    var k = String(e.key || '').toLowerCase();
    var inHomeInput = ui.el.contains(e.target) && /INPUT|TEXTAREA|SELECT/.test((e.target || {}).tagName);
    if ((e.ctrlKey || e.metaKey) && !e.altKey && STUDIO_MOD_KEYS[k]) {
      if (!(inHomeInput && (k === 'a' || k === 'z' || k === 'y'))) e.preventDefault();
      return;
    }
    if (e.key === 'Alt' || e.key === 'ContextMenu' || (e.shiftKey && e.key === 'F10')) { e.preventDefault(); return; }
    if (!e.ctrlKey && !e.metaKey && !e.altKey && !inHomeInput && e.key && e.key.length === 1) { e.preventDefault(); }
  }, true);
  var once = false;
  function afterPaint() {
    button();
    if (!once) { once = true; if (wanted()) { ui.ds = A.st.ds; open(); } return; }
    if (ui.el && ui.ds && A.st.ds !== ui.ds) close({ restore: false, immediate: true });   /* something else opened a dataset (a dropped file, a link): get out of its way */
    ui.ds = A.st.ds;
  }
  window.SUITE_HOME = { afterPaint: afterPaint, open: open, close: close, state: function () { return ui; }, cards: cards, sections: sections, wanted: wanted };
})();
