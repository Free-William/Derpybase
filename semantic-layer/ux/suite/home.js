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
    get: function (k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { } }
  };
  var reduce = function () { return (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) || document.body.classList.contains('less') || !!(window.FEEL && FEEL.less); };
  function play(cue) { if (window.FEEL) try { FEEL.play(cue); } catch (e) { } }
  var ord = function (a, b) { return (+a.order || 0) - (+b.order || 0); };
  var qs = new URLSearchParams(A.search0 || '');
  var ui = { el: null, take: qs.get('hometake') || store.get('suite.home.take') || 'board' };
  if (qs.get('hometake')) store.set('suite.home.take', ui.take);   /* a take from the address is remembered like a pick */

  function sections() { return (R.homesections || []).slice().sort(ord); }
  function takes() { return (R.hometakes || []).slice().sort(ord); }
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
    play('open');
    if (g.indexOf('do:') === 0) {
      var w = g.slice(3); close();
      if (w === 'close') return;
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
    b.onclick = function () { go(c); };
    return b;
  }
  function render() {
    var first = !ui.el;
    if (first) { ui.el = h('div', 'home', null, document.body); ui.el.id = 'home'; ui.el.setAttribute('role', 'dialog'); ui.el.setAttribute('aria-label', 'Where do you want to start?'); }
    var el = ui.el; el.innerHTML = '';
    el.className = 'home take-' + ui.take + (first && !reduce() ? ' in' : '');
    document.body.classList.add('homing'); document.body.classList.toggle('home-board', ui.take === 'board');
    var head = h('header', 'hmhead', null, el), tt = h('div', 'hmtitle', null, head);
    h('small', 'hmkick', 'DERPYBase Studio', tt); h('h1', null, 'Where do you want to start?', tt);
    if (ui.take === 'board') h('p', 'hmsub', 'Every layer, the trace and the team’s own rows. The menus stay tucked away: the views do the navigating, and right-click on anything shows what it can do.', tt);
    var tools = h('div', 'hmtools', null, head);
    takes().forEach(function (t) {
      var b = h('button', 'hmtake' + (t.id === ui.take ? ' on' : ''), t.glyph + ' ' + t.label, tools); b.type = 'button'; b.title = t.about; b.setAttribute('aria-pressed', t.id === ui.take);
      b.onclick = function () { ui.take = t.id; store.set('suite.home.take', t.id); if (t.id === 'quest' && ui.open == null) ui.open = 'closer'; play('morph'); render(); };
    });
    var x = h('button', 'hmx', '×', tools); x.type = 'button'; x.title = 'Close and build (Esc). ⌂ beside the view title brings this back'; x.setAttribute('aria-label', 'Close'); x.onclick = close;
    var body = h('div', 'hmbody', null, el), n = 0;
    sections().forEach(function (s) {
      var cs = cards(s.id); if (!cs.length) return;
      var sec = h('section', 'hmsec' + (ui.take === 'quest' && ui.open === s.id ? ' open' : ''), null, body); sec.dataset.sec = s.id;
      var sh = h(ui.take === 'quest' ? 'button' : 'div', 'hmsech', null, sec); if (ui.take === 'quest') { sh.type = 'button'; sh.setAttribute('aria-expanded', ui.open === s.id); sh.onclick = function () { ui.open = ui.open === s.id ? null : s.id; play('tick'); render(); }; }
      h('i', null, s.glyph, sh); h('b', null, s.label, sh); h('span', 'hmcount', String(cs.length), sh);
      if (ui.take === 'board') h('small', null, s.about, sh);
      var grid = h('div', 'hmgrid', null, sec);
      if (ui.take === 'quest' && ui.open !== s.id) return;
      cs.forEach(function (c) { door(c, grid, n++); });
    });
    if (first) { var f = el.querySelector('.hmcard, .hmsech'); if (f && f.focus) setTimeout(function () { try { f.focus({ preventScroll: true }); } catch (e) { } }, 30); }
  }
  function open(take) { if (take) ui.take = take; if (ui.take === 'quest' && ui.open == null) ui.open = 'closer'; render(); play('open'); }
  function close() {
    if (!ui.el) return; var el = ui.el; ui.el = null;
    document.body.classList.remove('homing', 'home-board');
    if (reduce()) el.remove(); else { el.classList.add('out'); setTimeout(function () { el.remove(); }, 200); }
  }
  function button() {   /* ⌂ beside the view title: home is one press away, with the menus hidden */
    var vh = document.getElementById('vhead'); if (!vh || vh.querySelector('.hmhome')) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'hmhome'; b.textContent = '⌂'; b.title = 'Studio home: every layer, the trace, the team’s own rows'; b.setAttribute('aria-label', 'Studio home');
    b.onclick = function () { if (ui.el) close(); else open(); };
    vh.insertBefore(b, vh.firstChild);
  }
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && ui.el) { e.stopPropagation(); close(); } }, true);
  var once = false;
  function afterPaint() {
    button();
    if (!once) { once = true; if (wanted()) { ui.ds = A.st.ds; open(); } return; }
    if (ui.el && ui.ds && A.st.ds !== ui.ds) close();   /* something else opened a dataset (a dropped file, a link): get out of its way */
    ui.ds = A.st.ds;
  }
  window.SUITE_HOME = { afterPaint: afterPaint, open: open, close: close, state: function () { return ui; }, cards: cards, sections: sections, wanted: wanted };
})();
