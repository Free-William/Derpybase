/* Several semantic layers at once (Will, 2026-12-30: "Studio should have the ability to select multiple semantic layers").
   A layer is a row of rows/layers.csv: its tables come from its own `tables` or from its source row (rows/sources-*.csv).
   A person turns layers on in the Fields pane; each one shows its tables, coloured by where its rows come from
   (rows/origins.csv), and any table opens with one press while the other layers stay on. Where two layers meet is a row
   of rows/bridges.csv (a field both carry with the same meaning, such as the calendar year), and "Side by side" opens a
   dashboard with one sheet per layer, so a pick on the bridge field of one sheet filters the others (dash.js matches a
   field of the same name and kind). Layers that share no bridge still sit side by side; the dashboard says a pick
   can't reach them. Kept in st.ext.layers, so undo, saved views and links carry it; ?layers=world,gearwell turns them on, &side=1 also opens them side by side. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, R = S.R, st = A.st, h = A.h;
  function tablesOf(L) {
    var t = L.tables || ((R.sources || []).filter(function (s) { return String(s.id).replace(/^source:/, '') === L.source; })[0] || {}).tables || '';
    return String(t).split('|').map(function (x) { return x.replace(/^dataset:/, ''); }).filter(function (x) { return x && S.byId('datasets', x); });
  }
  function all() { return (R.layers || []).filter(function (L) { return tablesOf(L).length; }).sort(function (a, b) { return (+a.order || 999) - (+b.order || 999); }); }   /* rows/layers*.csv order */
  function layerOf(ds) { return all().filter(function (L) { return tablesOf(L).indexOf(ds) >= 0; })[0]; }
  function colourOf(L) {
    var t = tablesOf(L), o = (R.origins || []).filter(function (o) { var ds = String(o.datasets || '').split('|'); return t.some(function (x) { return ds.indexOf(x) >= 0; }); })[0];
    return o ? o.colour : 'var(--acc)';
  }
  function active() {
    var cur = layerOf(st.ds), list = ((st.ext && st.ext.layers) || []).filter(function (id) { return all().some(function (L) { return L.id === id; }); });
    if (cur) { list = list.filter(function (x) { return x !== cur.id; }); list.unshift(cur.id); }   /* the open table's layer leads */
    return list;
  }
  function set(list) { st.ext = st.ext || {}; if (list.length > 1) st.ext.layers = list; else delete st.ext.layers; }
  function byId(id) { return all().filter(function (L) { return L.id === id; })[0]; }
  /* the bridges two or more active layers share: each with the tables it touches in those layers */
  function bridges(list) {
    return (R.bridges || []).map(function (b) {
      var ts = String(b.tables).split('|').filter(function (t) { var L = layerOf(t); return L && list.indexOf(L.id) >= 0; });
      var ls = S.kit.uniq(ts.map(function (t) { return layerOf(t).id; }));
      return { b: b, tables: ts, layers: ls };
    }).filter(function (x) { return x.layers.length > 1; });
  }
  function short(t) { var d = S.byId('datasets', t); return d ? d.title.replace(/^[^:]+:\s*/, '') : t; }
  function grainOf(t) { var g = (R.grains || []).filter(function (g) { return g.dataset === t; })[0]; return g ? g.short : ((S.byId('datasets', t) || {}).grain || ''); }
  /* the sheet a layer gets on the side-by-side dashboard: its table on a bridge, else the one open now, else its first */
  function sheetTable(L, br) {
    var ts = tablesOf(L), on = br.map(function (x) { return x.tables; }).reduce(function (a, b) { return a.concat(b); }, []).filter(function (t) { return ts.indexOf(t) >= 0; });
    return ts.indexOf(st.ds) >= 0 && (!on.length || on.indexOf(st.ds) >= 0) ? st.ds : on[0] || ts[0];
  }
  function bestView(t, timeFirst) {
    var fits = S.fits(t).map(function (v) { return v.id; }), best = String((S.byId('datasets', t) || {}).best_for || '').split('|').filter(function (v) { return fits.indexOf(v) >= 0; });
    if (timeFirst && fits.indexOf('line') >= 0) return 'line';
    return best[0] || fits[0] || 'table';
  }
  function toggle(id) {
    var list = active(), cur = layerOf(st.ds);
    if (cur && id === cur.id) return A.toast && A.toast('The open table is in ' + cur.label + ', so that layer stays on');
    A.push(); set(list.indexOf(id) >= 0 ? list.filter(function (x) { return x !== id; }) : list.concat([id]));
    S.load(tablesOf(byId(id))[0]).catch(function () { }).then(function () { A.paint((list.indexOf(id) >= 0 ? 'Layer off: ' : 'Layer on: ') + byId(id).label); });
    A.blip && A.blip('drop');
  }
  function sideBySide() {
    var list = active(); if (list.length < 2) return;
    var br = bridges(list), time = br.some(function (x) { return S.fieldOf(x.tables[0], x.b.field) && S.fieldOf(x.tables[0], x.b.field).kind === 'time'; });
    var sheets = list.map(function (id) { var t = sheetTable(byId(id), br); return { ds: t, viz: bestView(t, time), enc: {}, agg: {}, name: byId(id).label }; });
    S.load(sheets.map(function (s) { return s.ds; }), { only: true }).catch(function () { }).then(function () {
      A.push(); st.ext = st.ext || {};
      st.ds = sheets[0].ds; st.viz = sheets[0].viz; st.enc = {}; st.filters = []; st.year = null; delete st.ext.agg;
      st.ext.dash = { on: 1, sheets: sheets, active: 0, act: 'filter', sel: null }; st.ext.sname = sheets[0].name;
      set(list);
      A.paint(br.length ? 'Side by side: ' + list.length + ' layers. Pick a ' + br.map(function (x) { return x.b.meaning || x.b.field; }).join(' or ') + ' on one sheet and the others follow'
        : 'Side by side: ' + list.length + ' layers. They share no field, so a pick on one leaves the others as they are');
    });
  }
  var qs = (function () { try { return new URLSearchParams(A.search0 != null ? A.search0 : location.search); } catch (e) { return { get: function () { return null; } }; } })();
  var fromLink = qs.get('layers'), sideLink = qs.get('side') === '1';   /* ?layers=world,gearwell&side=1 opens them side by side */
  function afterPaint() {
    if (fromLink) { var want = fromLink.split(',').filter(byId); fromLink = null; if (want.length) { set(S.kit.uniq(active().concat(want))); if (sideLink) { sideLink = false; return sideBySide(); } return A.paint(); } }
    var fl = document.querySelector('#pane-fields'); if (!fl) return;
    var old = fl.querySelector('.layers'); if (old) old.remove();
    var list = active(), cur = layerOf(st.ds); if (!all().length) return;
    var box = h('section', 'layers', null, null); box.setAttribute('aria-label', 'Semantic layers'); fl.insertBefore(box, fl.children[1] || null);
    var head = h('div', 'lyhead', null, box); h('span', 'lyt', 'Semantic layers', head); h('small', null, list.length > 1 ? list.length + ' on' : 'turn on more to work across them', head);
    var row = h('div', 'lychips', null, box); row.setAttribute('role', 'group');
    all().forEach(function (L) {
      var on = list.indexOf(L.id) >= 0, b = h('button', 'lychip' + (on ? ' on' : '') + (cur && cur.id === L.id ? ' cur' : ''), null, row);
      b.type = 'button'; b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.style.setProperty('--ly', colourOf(L));
      h('i', 'lydot', null, b); h('span', null, L.label, b); h('small', null, String(tablesOf(L).length), b);
      var join = on ? null : list.length ? wouldJoin(L.id, list) : [], linked = on && list.length > 1 ? bridges(list).some(function (x) { return x.layers.indexOf(L.id) >= 0; }) : null;
      if (linked === true) { h('i', 'lylink yes', '⇄', b).title = 'Linked to another layer that is on'; }
      else if (linked === false) { h('i', 'lylink no', '⊘', b).title = 'Shares no field with the other layers that are on'; }
      else if (join && join.length) { h('i', 'lylink could', '⇄', b).title = 'Turn on to link on ' + S.kit.uniq(join).join(', '); }
      b.title = L.about + (join && join.length ? '\nWould link to what is on, on ' + S.kit.uniq(join).join(', ') : '') + '\n' + tablesOf(L).length + ' tables' + (cur && cur.id === L.id ? ' (the open table is here)' : on ? ' · press to turn off' : ' · press to turn on');
      b.onclick = function () { toggle(L.id); };
    });
    list.filter(function (id) { return !cur || id !== cur.id; }).forEach(function (id) {
      var L = byId(id), sec = h('div', 'lylayer', null, box); sec.style.setProperty('--ly', colourOf(L));
      h('b', null, L.label, sec);
      tablesOf(L).forEach(function (t) {
        var b = h('button', 'lytable', null, sec); b.type = 'button'; h('span', null, short(t), b); h('small', null, grainOf(t), b);
        b.title = (S.byId('datasets', t) || {}).blurb || ''; b.onclick = function () { A.pickDataset(t); };
        b.addEventListener('pointerenter', function () { S.prefetch(t); });
      });
    });
    if (list.length > 1) {
      var br = bridges(list), take = takeNow(), conn = h('div', 'lyconn', null, null); box.insertBefore(conn, row.nextSibling);   /* right under the chips, so whether they connect is the first thing seen */
      var tk = h('div', 'lytakes', null, conn); tk.setAttribute('role', 'group'); tk.setAttribute('aria-label', 'How to show which layers are connected');
      (R.layertakes || []).slice().sort(function (a, b) { return a.order - b.order; }).forEach(function (t) {
        var b = h('button', 'lytake' + (t.id === take ? ' on' : ''), t.glyph + ' ' + t.label, tk); b.type = 'button'; b.title = t.about; b.setAttribute('aria-pressed', t.id === take);
        b.onclick = function () { try { localStorage.setItem('suite.layers.take', t.id); } catch (e) { } A.blip && A.blip('pick'); afterPaint(); };
      });
      if (take === 'map') map(conn, list, br);
      var meet = h('div', 'lymeet' + (take === 'map' ? ' sr' : ''), null, conn);
      br.forEach(function (x) { h('span', 'lybridge', '⇄ ' + x.layers.map(function (id) { return byId(id).label; }).join(' ↔ ') + ' meet on ' + (x.b.meaning || x.b.field), meet).title = x.b.about; });
      alone(list, br).forEach(function (id) { h('span', 'lybridge none', '⊘ ' + byId(id).label + ' shares no field with the others: a pick there leaves them alone', meet); });
      var go = h('button', 'lyside', '⧉ Side by side', conn); go.type = 'button'; go.title = 'A dashboard with one sheet per layer'; go.onclick = sideBySide;
    }
  }
  function takeNow() { var t = null; try { t = localStorage.getItem('suite.layers.take'); } catch (e) { } var ts = (R.layertakes || []).map(function (x) { return x.id; }); return ts.indexOf(t) >= 0 ? t : (ts[0] || 'list'); }
  /* the active layers no bridge joins to any other active layer */
  function alone(list, br) { return list.filter(function (id) { return !br.some(function (x) { return x.layers.indexOf(id) >= 0; }); }); }
  /* which active layers a layer that is off would join, and on what */
  function wouldJoin(id, list) {
    return bridges(list.concat([id])).filter(function (x) { return x.layers.indexOf(id) >= 0; }).map(function (x) { return x.b.meaning || x.b.field; });
  }
  /* take "map": each layer that is on is a dot in a column; each shared field (a bridge) is a hub on the left with a line
     to every layer it joins, named on the hub; a layer no hub reaches gets a broken ring and says it stands alone */
  var NS = 'http://www.w3.org/2000/svg';
  function sv(tag, a, p) { var n = document.createElementNS(NS, tag); Object.keys(a || {}).forEach(function (k) { n.setAttribute(k, a[k]); }); if (p) p.appendChild(n); return n; }
  function map(box, list, br) {
    var W = 260, gap = 30, T = 16, n = list.length, H = T * 2 + (n - 1) * gap + 6, LX = 138, HX = 44;
    var y = {}; list.forEach(function (id, i) { y[id] = T + i * gap; });
    var svg = sv('svg', { class: 'lymap', viewBox: '0 0 ' + W + ' ' + H, width: '100%', role: 'img', 'aria-label': 'Which semantic layers that are on share a field' }, null); box.appendChild(svg);
    br.forEach(function (x, bi) {
      var ys = x.layers.map(function (id) { return y[id]; }), hy = ys.reduce(function (s, v) { return s + v; }, 0) / ys.length + bi * 4, g = sv('g', { class: 'lyedge' }, svg);
      sv('title', {}, g).textContent = (x.b.meaning || x.b.field) + ': ' + (x.b.about || '');
      x.layers.forEach(function (id) {
        var d = 'M' + HX + ' ' + hy + ' C' + (HX + 50) + ' ' + hy + ' ' + (LX - 50) + ' ' + y[id] + ' ' + (LX - 10) + ' ' + y[id];
        sv('path', { d: d, class: 'lyline' }, g); sv('path', { d: d, class: 'lyflow' }, g);
      });
      sv('rect', { x: HX - 7, y: hy - 7, width: 14, height: 14, rx: 3, transform: 'rotate(45 ' + HX + ' ' + hy + ')', class: 'lyhub' }, g);
      var words = String(x.b.meaning || x.b.field).split(' '), t = sv('text', { x: HX, y: hy + 20, 'text-anchor': 'middle', class: 'lyelab' }, g);
      words.forEach(function (w, i) { var ts = sv('tspan', { x: HX, dy: i ? 12 : 0 }, t); ts.textContent = w; });
    });
    var lone = alone(list, br), cur = layerOf(st.ds);
    list.forEach(function (id) {
      var L = byId(id), isLone = lone.indexOf(id) >= 0, g = sv('g', { class: 'lynode' + (isLone ? ' lone' : '') + (cur && cur.id === id ? ' cur' : ''), tabindex: 0, role: 'button', 'aria-label': L.label + (isLone ? ', shares no field with the other layers' : ', linked') }, svg);
      g.style.setProperty('--ly', colourOf(L));
      if (isLone) sv('circle', { cx: LX, cy: y[id], r: 13, class: 'lyhalo' }, g);
      sv('circle', { cx: LX, cy: y[id], r: 8, class: 'lydotb' }, g);
      var t = sv('text', { x: LX + 16, y: y[id] + 4, class: 'lynlab' }, g); t.textContent = L.label.length > 19 ? L.label.slice(0, 18) + '…' : L.label;
      if (isLone) { var s2 = sv('text', { x: LX - 18, y: y[id] + 4, 'text-anchor': 'end', class: 'lyalone' }, g); s2.textContent = 'stands alone'; }
      sv('title', {}, g).textContent = L.label + (isLone ? ': shares no field with the other layers that are on' : '') + '\n' + L.about;
      var go = function () { A.pickDataset(tablesOf(L)[0]); };
      g.addEventListener('click', go); g.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } });
    });
  }
  window.SUITE_LAYERS = { afterPaint: afterPaint, all: all, tablesOf: tablesOf, layerOf: layerOf, active: active, bridges: bridges, sideBySide: sideBySide, toggle: toggle };
})();
