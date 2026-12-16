/* Dashboards, further (BEAST GUI test): present one sheet at a time, maximize a sheet and go back, move a sheet (drag its grip, or
   arrows), an image of the whole dashboard (SVG, PNG), a PowerPoint file of it (pptx.js), and Enter on a focused mark filters the
   other sheets. Every control is a behavior row in group Dashboard or Export; this file holds only their handlers. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, DO = AC.DO, WHEN = AC.WHEN, DS = window.SUITE_DASH, st = A.st, h = A.h, FL = window.SUITE_FILTERS;
  var $ = function (q) { return document.querySelector(q); }, NS = 'http://www.w3.org/2000/svg';
  var D = DS.state, on = DS.on;
  function download(name, blob) { var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }
  var sync = DS.sync;   /* dash.js: the active sheet's record = { ds, viz, enc, agg } */
  function ttl(sh, i) { var v = S.byId('viz', sh.viz) || {}; if (sh.name) return sh.name;   /* R7-07: the sheet's own name */ return (S.byId('datasets', DS.sdsOf(sh, i)) || {}).title + ' · ' + (v.title || sh.viz); }
  /* r3: every sheet in order, each drawn fresh at slide shape (16:9, SLIDE_W x SLIDE_H) in a hidden holder with room on the right for end labels, so a
     picture of a sheet is the same whatever size the screen tile was. Its title and the svg it is drawn in. The holder is cleared on each call. */
  var SLIDE_W = 1280, SLIDE_H = 720;
  function holder() { var x = $('#exporthost'); if (!x) { x = h('div', null, null, document.body); x.id = 'exporthost'; x.setAttribute('aria-hidden', 'true'); } x.innerHTML = ''; return x; }
  function slideSvg(host, sh, i) {
    var svg = document.createElementNS(NS, 'svg'); svg.setAttribute('class', 'still slidesheet');   /* not 'sheet': that is the dialog class, whose fade-in left exports blank (BEAST r4) */ host.appendChild(svg);
    var opt = { W: SLIDE_W, H: SLIDE_H, big: true, B: 66, T: 72 }, tries = 0;   /* big: the draw code knows its text is 18 px; B and T: room under and over the plot for two-line labels and the legend row */
    for (;;) {   /* draw, measure every text with getBBox, and widen the margin that clips (end labels on the right, axis labels on the left) until none does */
      DS.drawSheet(svg, sh, i, opt); var worst = { r: 0, l: 0 };
      [].slice.call(svg.querySelectorAll('text')).forEach(function (t) { var b; try { b = t.getBBox(); } catch (e) { return; } worst.r = Math.max(worst.r, b.x + b.width - SLIDE_W); worst.l = Math.max(worst.l, -b.x); });
      if ((worst.r <= 0 && worst.l <= 0) || ++tries > 3) break;
      if (worst.r > 0) opt.Rm = Math.min(190, Math.ceil((opt.Rm != null ? opt.Rm : 28) + worst.r + 10)); if (worst.l > 0) opt.L = Math.min(190, Math.ceil((opt.L != null ? opt.L : 64) + worst.l + 6));
    }
    [].slice.call(svg.querySelectorAll('text')).forEach(function (t) {   /* a label too long even for the widest margin is cut with an ellipsis, never clipped by the edge */
      var b; try { b = t.getBBox(); } catch (e) { return; } if (b.x + b.width <= SLIDE_W) return;
      var full = t.textContent; t.setAttribute('data-full', full); for (var n = full.length - 1; n > 3; n--) { t.textContent = full.slice(0, n) + '\u2026'; if (t.getBBox().x + t.getBBox().width <= SLIDE_W - 2) break; }
    });
    /* anything still outside the picture (a sunburst's top and bottom rings) widens the viewBox so nothing is clipped (BEAST r4) */
    try { var bb = svg.getBBox(), x0 = Math.min(0, bb.x - 4), y0 = Math.min(0, bb.y - 4), x1 = Math.max(SLIDE_W, bb.x + bb.width + 4), y1 = Math.max(SLIDE_H, bb.y + bb.height + 4);
      if (x0 < 0 || y0 < 0 || x1 > SLIDE_W || y1 > SLIDE_H) { var vw = x1 - x0, vh = y1 - y0, k = SLIDE_W / SLIDE_H;   /* grow the short side too, so the picture stays 16:9 */
        if (vw / vh > k) { y0 -= (vw / k - vh) / 2; vh = vw / k; } else { x0 -= (vh * k - vw) / 2; vw = vh * k; } svg.setAttribute('viewBox', [x0, y0, vw, vh].join(' ')); } } catch (e) { /* not laid out */ }
    return svg;
  }
  function sheets() {
    var host = holder(), list;
    if (!on()) list = [{ i: 0, sh: DS.cur(), ix: -1 }]; else { sync(); list = D().sheets.map(function (sh, i) { return { i: i, sh: sh, ix: i }; }); }
    return list.map(function (x) { return { i: x.i, title: ttl(x.sh, x.ix < 0 ? null : x.ix), svg: slideSvg(host, x.sh, x.ix) }; });
  }

  /* ---- pictures: a styled clone of an svg (views.js), drawn on a canvas ---- */
  function raster(text, w, h, k) {
    return new Promise(function (res, rej) {
      var im = new Image(); im.onload = function () { var cv = document.createElement('canvas'); cv.width = Math.round(w * k); cv.height = Math.round(h * k); var g = cv.getContext('2d'); g.scale(k, k); g.drawImage(im, 0, 0, w, h); cv.toBlob(function (b) { b ? b.arrayBuffer().then(function (ab) { res({ png: new Uint8Array(ab), blob: b, w: w, h: h }); }) : rej(new Error('no png')); }, 'image/png'); };
      im.onerror = function () { rej(new Error('image failed')); }; im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(text);
    });
  }
  function svgPng(svg, k) { var c = SUITE_VIEWS.styled(svg), vb = svg.viewBox.baseVal; return raster(new XMLSerializer().serializeToString(c), vb.width, vb.height, k || 2); }
  /* all sheets in one picture: a grid of cells, each sheet scaled to the cell's width, its title above it */
  function composite() {
    var list = sheets(), n = list.length, cols = n <= 1 ? 1 : n <= 4 ? 2 : 3, CW = 960, PAD = 12, HEAD = 26, ink = getComputedStyle(document.body).color, bg = getComputedStyle(document.body).backgroundColor;
    var cells = list.map(function (x) { var vb = x.svg.viewBox.baseVal; return { x: x, h: Math.round(CW * (vb.height || 500) / (vb.width || 800)) }; }), y = PAD, rows = [];
    for (var r = 0; r < cells.length; r += cols) { var row = cells.slice(r, r + cols), rh = Math.max.apply(null, row.map(function (c) { return c.h; })) + HEAD; row.forEach(function (c, j) { c.px = PAD + j * (CW + PAD); c.py = y; }); y += rh + PAD; }
    var W = PAD + cols * (CW + PAD) - (cells.length < cols ? (cols - cells.length) * (CW + PAD) : 0), H = y;
    var root = document.createElementNS(NS, 'svg'); root.setAttribute('xmlns', NS); root.setAttribute('width', W); root.setAttribute('height', H); root.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    var back = document.createElementNS(NS, 'rect'); back.setAttribute('width', W); back.setAttribute('height', H); back.setAttribute('fill', bg); root.appendChild(back);
    cells.forEach(function (c) {
      var t = document.createElementNS(NS, 'text'); t.setAttribute('x', c.px + 4); t.setAttribute('y', c.py + 17); t.setAttribute('fill', ink); t.setAttribute('font-size', '14'); t.setAttribute('font-weight', '700'); t.setAttribute('font-family', 'sans-serif'); t.textContent = c.x.title; root.appendChild(t);
      var inner = SUITE_VIEWS.styled(c.x.svg); inner.setAttribute('x', c.px); inner.setAttribute('y', c.py + HEAD); inner.setAttribute('width', CW); inner.setAttribute('height', c.h); root.appendChild(inner);
    });
    return { svg: root, w: W, h: H, text: new XMLSerializer().serializeToString(root) };
  }
  var base = function () { return st.ds + (on() ? '-dashboard' : '-' + st.viz); };
  DO.dashsvg = function () { download(base() + '.svg', new Blob([composite().text], { type: 'image/svg+xml' })); A.toast(on() ? 'Saved every sheet as one picture (SVG)' : 'Saved the view as a picture (SVG)'); };
  DO.dashpng = function () { var c = composite(); raster(c.text, c.w, c.h, 2).then(function (r) { download(base() + '.png', r.blob); A.toast((on() ? 'Saved every sheet as one picture (PNG, ' : 'Saved the view as a picture (PNG, ') + Math.round(r.blob.size / 1024) + ' kB)'); }, function () { A.toast('The browser would not draw the picture; use the SVG'); }); };
  /* PowerPoint: one slide per sheet, each with its picture */
  function pptxBytes() {
    return Promise.all(sheets().map(function (x) { return svgPng(x.svg, 2).then(function (r) { return { title: x.title, png: r.png, w: r.w, h: r.h, alt: x.title }; }); })).then(function (sl) { return SUITE_PPTX.build(sl); });
  }
  DO.pptx = function () {
    pptxBytes().then(function (u8) { download(base() + '.pptx', new Blob([u8], { type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation' })); A.toast('Saved as PowerPoint: ' + sheets().length + ' slide' + (sheets().length > 1 ? 's' : '') + ' (' + Math.round(u8.length / 1024) + ' kB)'); }, function () { A.toast('The browser would not draw the pictures for PowerPoint'); });
  };

  /* ---- present: one sheet at a time, full screen; arrows, Space, Home, End, Esc ---- */
  var pres = null;
  function showSlide(i) {
    var d = D(); sync(); var n = d.sheets.length; i = Math.max(0, Math.min(n - 1, i)); pres.i = i;
    var sh = d.sheets[i], svg = pres.svg; svg.removeAttribute('class');
    DS.drawSheet(svg, sh, i);
    svg.classList.add('still'); pres.tip.hidden = true; pres.t.textContent = ttl(sh, i); pres.n.textContent = (i + 1) + ' of ' + n; pres.prev.disabled = i === 0; pres.next.disabled = i === n - 1;
  }
  /* r3: Present asks the browser for the real full screen (the Fullscreen API) and falls back to filling the window where it is refused or missing; Esc leaves either way */
  function endPresent() {
    if (!pres) return; var ov = pres.ov, was = pres.full; pres = null; ov.remove(); document.body.classList.remove('presenting');
    if (was && document.fullscreenElement && document.exitFullscreen) { try { var q = document.exitFullscreen(); if (q && q.catch) q.catch(function () { }); } catch (e) { } }
  }
  document.addEventListener('fullscreenchange', function () { if (!pres) return; if (document.fullscreenElement === pres.ov) { pres.full = true; showSlide(pres.i); } else if (pres.full) endPresent(); });   /* leaving the full screen (Esc, the browser's own exit) ends the show */
  window.addEventListener('resize', function () { if (pres) showSlide(pres.i); });
  DO.dashpresent = function () {
    if (pres) return; var d = D(); sync();
    var ov = h('div', null, null, document.body); ov.id = 'present'; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', 'Presenting the dashboard');
    var bar = h('header', null, null, ov), t = h('b', null, '', bar), n = h('span', 'pn', '', bar); n.setAttribute('aria-live', 'polite');
    var prev = h('button', 'sact', '‹ Previous', bar), next = h('button', 'sact', 'Next ›', bar), x = h('button', 'sact', 'Exit (Esc)', bar);
    var svg = document.createElementNS(NS, 'svg'); svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', 'The sheet on show'); ov.appendChild(svg);
    var tip = h('div', 'ptip', null, ov); tip.hidden = true; tip.setAttribute('role', 'status');   /* R7-07: the value of the mark under the pointer (or focused), while presenting */
    var show = function (n, x, y) { if (!n || !n.__info) { tip.hidden = true; return; } tip.textContent = (window.SUITE_VIEWS && SUITE_VIEWS.tipText(n.__info)) || n.__info.say;
      var P = n.__info.pts, m = P && n.getScreenCTM(); if (m) { var q = new DOMPoint(x, y).matrixTransform(m.inverse()), b = P.reduce(function (a, p) { return Math.abs(p.x - q.x) < Math.abs(a.x - q.x) ? p : a; }); tip.textContent = (n.__info.cat != null ? n.__info.cat + ' · ' : '') + b.k + ': ' + S.fmt(b.v); }   /* a line: the point nearest the pointer */ tip.hidden = false; tip.style.left = Math.min(x + 14, innerWidth - tip.offsetWidth - 8) + 'px'; tip.style.top = Math.min(y + 14, innerHeight - tip.offsetHeight - 8) + 'px'; };
    svg.addEventListener('pointermove', function (e) { show(e.target.closest && e.target.closest('.mk'), e.clientX, e.clientY); });
    svg.addEventListener('pointerleave', function () { tip.hidden = true; });
    svg.addEventListener('focusin', function (e) { var n = e.target.closest && e.target.closest('.mk'), r = n && n.getBoundingClientRect(); if (r) show(n, r.left + r.width / 2, r.top); });
    pres = { ov: ov, svg: svg, t: t, n: n, prev: prev, next: next, i: d.active, tip: tip }; document.body.classList.add('presenting');
    prev.onclick = function () { showSlide(pres.i - 1); }; next.onclick = function () { showSlide(pres.i + 1); }; x.onclick = endPresent;
    showSlide(d.active); next.focus();
    try { var rq = ov.requestFullscreen && ov.requestFullscreen(); if (rq && rq.then) rq.then(function () { if (pres) { pres.full = true; showSlide(pres.i); } }, function () { pres && (pres.full = false); }); } catch (e) { }   /* refused: the window-filling overlay stays */
  };
  document.addEventListener('keydown', function (e) {
    if (!pres) return; var k = e.key, hit = true;
    if (k === 'Escape') endPresent(); else if (k === 'ArrowRight' || k === 'PageDown' || (k === ' ' && !/BUTTON/.test(e.target.tagName))) showSlide(pres.i + 1); else if (k === 'ArrowLeft' || k === 'PageUp') showSlide(pres.i - 1);
    else if (k === 'Home') showSlide(0); else if (k === 'End') showSlide(1e6); else hit = k !== 'Tab' && k !== 'Enter' && k !== ' ';
    if (hit) { e.preventDefault(); e.stopPropagation(); }
  }, true);

  /* ---- maximize and back ---- */
  WHEN.dashmaxed = function () { return on() && D().max != null; }; WHEN.dashnotmax = function () { return on() && D().max == null; };
  DO.dashmax = function (c) { A.push(); var d = D(); d.max = c && c.sheet != null ? c.sheet : d.active; A.paint('Sheet ' + (d.max + 1) + ' fills the area. Back to all sheets from the dashboard bar.'); };
  DO.dashrestore = function () { A.push(); D().max = null; A.paint('All sheets again'); };

  /* ---- move a sheet: reorder by dropping, or arrow keys on its grip ---- */
  WHEN.dashleft = function () { return on() && D().sheets.length > 1 && D().active > 0; }; WHEN.dashright = function () { return on() && D().sheets.length > 1 && D().active < D().sheets.length - 1; };
  function move(from, to) {
    var d = D(); to = Math.max(0, Math.min(d.sheets.length - 1, to)); if (from === to) return false;
    A.push(); sync(); var sh = d.sheets.splice(from, 1)[0]; d.sheets.splice(to, 0, sh);
    var re = function (i) { if (i === from) return to; if (from < to && i > from && i <= to) return i - 1; if (from > to && i >= to && i < from) return i + 1; return i; };
    d.active = re(d.active); if (d.sel) d.sel.from = re(d.sel.from); if (d.max != null) d.max = re(d.max);
    A.paint('Sheet moved to place ' + (to + 1)); return true;
  }
  DO.dashmove = function (c) { return move(c.sheet, c.to); };
  DO.dashleft = function () { move(D().active, D().active - 1); }; DO.dashright = function () { move(D().active, D().active + 1); };
  function idxOf(node) { var t = node && node.closest && node.closest('.tile'); return t ? +t.dataset.i : D().active; }
  document.addEventListener('keydown', function (e) {
    if (!on() || pres) return; var n = e.target;
    var onGrip = n.classList && n.classList.contains('grip');
    if (/^Arrow(Left|Right|Up|Down)$/.test(e.key) && !e.altKey && !e.shiftKey && (onGrip || ((e.ctrlKey || e.metaKey) && n.closest && n.closest('#tiles')))) {   /* an arrow on a sheet's grip, or Ctrl and an arrow anywhere on a sheet: it moves one place (Alt is the menu's key) */
      e.preventDefault(); e.stopPropagation(); var i = idxOf(n), dir = /Left|Up/.test(e.key) ? -1 : 1; if (move(i, i + dir)) refocus('grip' + (i + dir)); return;
    }
    /* Enter on a focused mark filters (or highlights) the other sheets, like a click; Shift+Enter opens its menu */
    if (e.key === 'Enter' && n.classList && n.classList.contains('mk') && n.__info && !e.altKey) {
      var info = n.__info, r = n.getBoundingClientRect();
      if (e.shiftKey) { e.preventDefault(); e.stopPropagation(); return AC.open('mark', { info: info, node: n }, r.left + r.width / 2, r.top + r.height / 2); }
      if (D().act !== 'none' && info.filt) { e.preventDefault(); e.stopPropagation(); var idx = idxOf(n), say = info.say; DS.click({ ctrlKey: e.ctrlKey, metaKey: e.metaKey }, n, info); refocus('mark', idx, say); }
    }
  }, true);
  function refocus(kind, idx, say) {   /* a repaint replaces every node: put focus back on the same mark or grip */
    var d = D(), box = idx === d.active || idx == null ? $('#view') : $('#tiles .tile[data-i="' + idx + '"]');
    if (kind === 'mark' && box) { var m = [].slice.call(box.querySelectorAll('.mk')).filter(function (q) { return q.getAttribute('aria-label') === say; })[0]; if (m) m.focus(); }
    else { var g = document.getElementById(kind); if (g) g.focus(); }
  }

  /* ---- what each tile and the bar carry after every paint: a grip and a maximize button ---- */
  var seen = -1, fixing = false;
  function decorate() {
    var d = D(), host = $('#tiles'); if (!on()) { seen = -1; $('#view').classList.remove('max'); return; }
    host.classList.toggle('hasmax', d.max != null); $('#view').classList.toggle('max', d.max === d.active);
    [].slice.call(host.querySelectorAll('.tile')).forEach(function (t) {
      var i = +t.dataset.i, hd = t.querySelector('header');
      var g = h('button', 'grip', '⠿', hd); g.id = 'grip' + i; g.title = 'Move this sheet: drag it, or press an arrow key while this has focus'; g.setAttribute('aria-label', 'Move sheet ' + (i + 1) + ' (drag, or arrow keys)'); hd.insertBefore(g, hd.firstChild); grab(g, i);
      var rm = hd.querySelector('.fx'), m = h('button', 'fx', d.max === i ? '⤡' : '⤢', hd); m.setAttribute('aria-label', d.max === i ? 'Back to all sheets' : 'Maximize this sheet'); m.title = m.getAttribute('aria-label'); m.onclick = function () { d.max === i ? DO.dashrestore() : DO.dashmax({ sheet: i }); };
      hd.insertBefore(m, rm);
    });
    var bar = $('#dashbar'); if (bar) { var g2 = h('button', 'grip', '⠿', bar); g2.id = 'grip' + d.active; g2.title = 'Move the sheet you are editing: drag it onto another sheet, or press an arrow key while this has focus'; g2.setAttribute('aria-label', 'Move sheet ' + (d.active + 1) + ' (drag, or arrow keys)'); bar.insertBefore(g2, bar.firstChild); grab(g2, d.active); }
    var cur = d.max == null ? -1 : d.max; if (seen !== cur && !fixing) { seen = cur; fixing = true; try { A.paint(); } finally { fixing = false; } }   /* the big sheet was drawn before the layout changed: once more at the new size */
  }
  function grab(g, from) {
    g.addEventListener('pointerdown', function (e) {
      if (e.button !== 0) return; e.preventDefault(); e.stopPropagation(); var sx = e.clientX, sy = e.clientY, on2 = false;
      function mv(ev) { if (!on2 && Math.hypot(ev.clientX - sx, ev.clientY - sy) > 6) { on2 = true; document.body.classList.add('moving'); } if (on2) { [].slice.call(document.querySelectorAll('.droptile')).forEach(function (n) { n.classList.remove('droptile'); }); var t = tgt(ev); if (t) t.classList.add('droptile'); } }
      function tgt(ev) { var n = document.elementFromPoint(ev.clientX, ev.clientY); return n && n.closest ? (n.closest('.tile') || n.closest('#view')) : null; }
      function up(ev) {
        document.removeEventListener('pointermove', mv); document.removeEventListener('pointerup', up); document.body.classList.remove('moving');
        [].slice.call(document.querySelectorAll('.droptile')).forEach(function (n) { n.classList.remove('droptile'); });
        if (!on2) return; var t = tgt(ev); if (t) { var to = t.id === 'view' ? D().active : +t.dataset.i; move(from, to); }
      }
      document.addEventListener('pointermove', mv); document.addEventListener('pointerup', up);
    });
  }
  var prevAfter = DS.afterPaint; DS.afterPaint = function () { prevAfter(); decorate(); };
  window.SUITE_DASHPLUS = { composite: composite, pptxBytes: pptxBytes, sheets: sheets, move: move, present: function () { return pres; }, endPresent: endPresent };
})();
