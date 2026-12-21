/* ui.js: the page shell every workout shares, built from the same rows the layer reads.
 * Two looks that differ in layout, not just colour:
 *   A "Desk":  light, calm, a right rail of drawers (controls, layer, Tableau vs Studio, credit), no bounce.
 *   B "Night HUD": dark glass, controls as pills floating at the viz's top right, a radial pocket on right-click
 *                  or Q, drawers slide over from the right edge with a slight 3-D swing, springy easing.
 * Sound is off until turned on (remembered); reduced motion is honoured from the system or the toggle.
 */
(function (root) {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  function h(tag, attrs, kids) {
    var e = /^(svg|g|path|line|rect|circle|text|polyline|polygon|defs|linearGradient|radialGradient|stop|clipPath|title|tspan|filter|feGaussianBlur|image)$/.test(tag) ? document.createElementNS(NS, tag) : document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      var v = attrs[k]; if (v == null || v === false) return;
      if (k === 'text') e.textContent = v; else if (k === 'html') e.innerHTML = v;
      else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), v); else e.setAttribute(k, v);
    });
    (kids || []).forEach(function (c) { if (c != null) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  function lin(d0, d1, r0, r1) { var f = function (v) { return d1 === d0 ? (r0 + r1) / 2 : r0 + (v - d0) * (r1 - r0) / (d1 - d0); }; f.inv = function (p) { return d0 + (p - r0) * (d1 - d0) / (r1 - r0); }; return f; }
  function nice(max) { if (!(max > 0)) return 1; var p = Math.pow(10, Math.floor(Math.log10(max))), m = max / p; return (m <= 1 ? 1 : m <= 1.5 ? 1.5 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 3 ? 3 : m <= 4 ? 4 : m <= 5 ? 5 : m <= 6 ? 6 : m <= 8 ? 8 : 10) * p; }
  function money(v, dp) { if (v == null) return '–'; var a = Math.abs(v); return (v < 0 ? '-' : '') + '$' + (a >= 1e6 ? (a / 1e6).toFixed(dp == null ? 1 : dp) + 'M' : a >= 1e3 ? (a / 1e3).toFixed(dp == null ? 1 : dp) + 'K' : a.toFixed(0)); }
  function num(v, dp) { return v == null ? '–' : (+v).toLocaleString('en-US', { maximumFractionDigits: dp == null ? 0 : dp, minimumFractionDigits: dp || 0 }); }

  /* ---- sound: tiny original synth ticks, off by default, one remembered switch ---- */
  var AC = null, soundOn = localStorage.getItem('workouts.sound') === '1';
  function tone(f, dur, type, vol) {
    if (!soundOn) return;
    try {
      AC = AC || new (window.AudioContext || window.webkitAudioContext)();
      var o = AC.createOscillator(), g = AC.createGain(), t = AC.currentTime;
      o.type = type || 'sine'; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(f * 1.25, t + dur);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol || 0.05, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      o.connect(g).connect(AC.destination); o.start(t); o.stop(t + dur + 0.02);
    } catch (e) { }
  }
  var SND = { tick: function () { tone(880, 0.06, 'triangle', 0.035); }, pick: function () { tone(523, 0.09, 'sine', 0.05); tone(784, 0.12, 'sine', 0.03); }, open: function () { tone(330, 0.12, 'sine', 0.04); }, warn: function () { tone(196, 0.18, 'square', 0.025); } };

  function reduced() { return document.body.classList.contains('calm') || window.matchMedia('(prefers-reduced-motion: reduce)').matches; }

  /* ---- the shell ---- */
  function Shell(L, opts) {
    var WK = opts.WK, cr = WK.credit, look = (/look=(\w)/.exec(location.hash) || [])[1] || localStorage.getItem('workouts.look') || 'a';
    document.body.className = 'look-' + look + (localStorage.getItem('workouts.calm') === '1' ? ' calm' : '');
    var app = h('div', { id: 'app' });
    var head = h('header', { id: 'head' }, [
      h('div', { class: 'title' }, [h('span', { class: 'kicker', text: cr.series + ' ' + cr.year + ' week ' + cr.week + ' in DERPYBase Studio' }), h('h1', { text: cr.title })]),
      h('div', { class: 'credit' }, [
        'Challenge by ', h('a', { href: cr.challenge_url, target: '_blank', rel: 'noopener', text: cr.author }),
        ' · data: ', h('a', { href: cr.data_link, target: '_blank', rel: 'noopener', text: cr.data_name }),
        cr.data_note ? h('span', { class: 'note', text: ' (' + cr.data_note + ')' }) : null
      ]),
      h('div', { class: 'tools' }, [
        h('button', { class: 'tb', id: 'lookbtn', title: 'Switch look (L)', 'aria-label': 'Switch look', onclick: function () { setLook(look === 'a' ? 'b' : 'a'); } }, [look === 'a' ? 'Night HUD' : 'Desk']),
        h('button', { class: 'tb', id: 'sndbtn', 'aria-pressed': String(soundOn), title: 'Sound (S)', onclick: toggleSound }, [soundOn ? 'Sound on' : 'Sound off']),
        h('button', { class: 'tb', id: 'calmbtn', 'aria-pressed': String(document.body.classList.contains('calm')), title: 'Reduce motion', onclick: toggleCalm }, ['Calm'])
      ])
    ]);
    var stage = h('main', { id: 'stage' }), viz = h('div', { id: 'viz', role: 'img', 'aria-label': cr.title }), pills = h('div', { id: 'pills' });
    stage.appendChild(viz); stage.appendChild(pills);
    var rail = h('aside', { id: 'rail' });
    app.appendChild(head); app.appendChild(h('div', { id: 'body' }, [stage, rail]));
    var tip = h('div', { id: 'tip', role: 'tooltip' }), pocket = h('div', { id: 'pocket', hidden: '' });
    document.body.appendChild(app); document.body.appendChild(tip); document.body.appendChild(pocket);

    function setLook(l) { look = l; localStorage.setItem('workouts.look', l); document.body.classList.remove('look-a', 'look-b'); document.body.classList.add('look-' + l); document.getElementById('lookbtn').textContent = l === 'a' ? 'Night HUD' : 'Desk'; SND.pick(); buildControls(); opts.draw(); }
    function toggleSound() { soundOn = !soundOn; localStorage.setItem('workouts.sound', soundOn ? '1' : '0'); var b = document.getElementById('sndbtn'); b.textContent = soundOn ? 'Sound on' : 'Sound off'; b.setAttribute('aria-pressed', String(soundOn)); SND.pick(); }
    function toggleCalm() { var on = document.body.classList.toggle('calm'); localStorage.setItem('workouts.calm', on ? '1' : '0'); document.getElementById('calmbtn').setAttribute('aria-pressed', String(on)); }

    /* controls: one widget per controls.csv row; the same rows feed the rail (A), the pills (B) and the pocket */
    function widget(c, compact) {
      var wrap = h('div', { class: 'ctl', 'data-ctl': c.id }), lab = h('span', { class: 'clab', text: c.label });
      wrap.appendChild(lab);
      if (c.kind === 'choice') {
        var seg = h('div', { class: 'seg', role: 'radiogroup', 'aria-label': c.label });
        optsOf(c).forEach(function (o) {
          var parts = o.split('='), val = parts[0], txt = parts[1] || parts[0];
          seg.appendChild(h('button', { role: 'radio', 'aria-checked': String(String(L.P[c.id]) === val), class: String(L.P[c.id]) === val ? 'on' : '', text: txt, onclick: function () { change(c, val); } }));
        });
        wrap.appendChild(seg);
      } else if (c.kind === 'number') {
        var out = h('output', { text: fmtCtl(c, L.P[c.id]) });
        var r = h('input', { type: 'range', min: c.min, max: c.max, step: c.step || 1, value: L.P[c.id], 'aria-label': c.label, oninput: function () { out.textContent = fmtCtl(c, +r.value); change(c, +r.value, true); } });
        wrap.appendChild(r); wrap.appendChild(out);
      }
      if (!compact && c.about) wrap.appendChild(h('p', { class: 'about', text: c.about }));
      return wrap;
    }
    function optsOf(c) {   /* options listed in the row, or `from:table.field` = every value the data has */
      var m = /^from:(\w+)\.(\w+)$/.exec(c.options || '');
      return m ? L.domain(m[1], m[2]).map(String) : String(c.options || '').split('|');
    }
    function fmtCtl(c, v) { return (c.unit === '$' ? '$' : '') + num(v) + (c.unit && c.unit !== '$' ? ' ' + c.unit : ''); }
    function change(c, v, quiet) {
      L.set(c.id, c.kind === 'number' ? +v : v); quiet ? SND.tick() : SND.pick();
      if (!quiet) buildControls(); else document.querySelectorAll('[data-ctl="' + c.id + '"] output').forEach(function (o) { o.textContent = fmtCtl(c, v); });
      opts.draw(true);
    }
    function buildControls() {
      pills.innerHTML = ''; rail.innerHTML = '';
      var cs = L.R.controls || [];
      if (look === 'b') cs.forEach(function (c) { pills.appendChild(widget(c, true)); });
      drawer('Controls', 'Every control is a row in controls.csv and sets a model value directly: no parameter, no parameter action.', function (b) { cs.forEach(function (c) { b.appendChild(widget(c)); }); }, look === 'a');
      drawer('Layer', 'Fields and measures as rows, with where each came from.', layerList, false);
      drawer('Tableau vs Studio', 'Why the challenge existed, and what Studio does instead.', fixList, look === 'a');
      drawer('Credit', '', creditList, false);
      if (opts.extraDrawer) drawer(opts.extraDrawer.title, opts.extraDrawer.blurb, opts.extraDrawer.fill, false);
    }
    function drawer(title, blurb, fill, open) {
      var d = h('details', { class: 'drawer' }); if (open) d.setAttribute('open', '');
      d.appendChild(h('summary', { text: title, onclick: function () { SND.open(); } }));
      var b = h('div', { class: 'dbody' }); if (blurb) b.appendChild(h('p', { class: 'blurb', text: blurb })); fill(b); d.appendChild(b);
      rail.appendChild(d);
    }
    function layerList(b) {
      (L.R.fields || []).forEach(function (f) {
        b.appendChild(h('div', { class: 'chip f-' + f.kind, title: f.about || '' }, [h('b', { text: f.label || f.name }), h('span', { class: 'kind', text: f.kind }), h('small', { text: f.source || ('from ' + (f.from || f.name)) })]));
      });
      (L.R.measures || []).forEach(function (m) {
        b.appendChild(h('div', { class: 'chip measure', title: m.meaning || '' }, [h('b', { text: m.label || m.name }), h('span', { class: 'kind', text: m.then ? m.then + ' across ' + m.across : m.op ? m.op : m.agg }), h('small', { text: m.meaning || '' })]));
      });
    }
    function fixList(b) {
      var hacks = {}; (WK.hacks || []).forEach(function (x) { hacks[x.id] = x; });
      (L.R.fixes || []).forEach(function (f) {
        var x = hacks[f.hack] || {};
        b.appendChild(h('div', { class: 'fix' }, [
          h('div', { class: 'hk', text: x.hack || f.hack }),
          h('div', { class: 'tb-way' }, [h('span', { class: 'tag t', text: 'Tableau' }), x.in_tableau || '']),
          h('div', { class: 'st-way' }, [h('span', { class: 'tag s', text: 'Studio' }), f.studio_fix]),
          h('div', { class: 'where', text: f.fix_kind + ' · ' + f.where })
        ]));
      });
    }
    function creditList(b) {
      b.appendChild(h('p', {}, ['Challenge: ', h('a', { href: cr.challenge_url, target: '_blank', rel: 'noopener', text: cr.title }), ' by ' + cr.author + '.']));
      b.appendChild(h('p', {}, ['Data: ', h('a', { href: cr.data_link, target: '_blank', rel: 'noopener', text: cr.data_name }), ' from the Workout Wednesday data repository, pinned to commit ' + cr.data_commit + '. ' + (cr.data_licence || '')]));
      b.appendChild(h('p', { text: 'Built by Claude (Team DERPY) from layer rows; the rows are in this page and in modules/workouts/entries/claude/' + cr.id + '/rows.' }));
    }

    /* pocket: radial controls on right-click or Q (look B); a list in look A */
    function openPocket(x, y) {
      pocket.innerHTML = ''; pocket.hidden = false; pocket.style.left = x + 'px'; pocket.style.top = y + 'px'; SND.open();
      var cs = (L.R.controls || []).filter(function (c) { return c.kind === 'choice'; }), items = [];
      cs.forEach(function (c) { optsOf(c).forEach(function (o) { var p = o.split('='); items.push({ c: c, v: p[0], t: p[1] || p[0] }); }); });
      items.forEach(function (it, i) {
        var a = (i / items.length) * Math.PI * 2 - Math.PI / 2, R = look === 'b' ? 86 : 0;
        var btn = h('button', { class: 'pk' + (String(L.P[it.c.id]) === it.v ? ' on' : ''), title: it.c.label, text: it.t, onclick: function () { pocket.hidden = true; change(it.c, it.v); } });
        if (look === 'b') { btn.style.setProperty('--t', 'translate(' + (Math.cos(a) * R) + 'px,' + (Math.sin(a) * R) + 'px)'); btn.style.transitionDelay = (reduced() ? 0 : i * 18) + 'ms'; }
        pocket.appendChild(btn);
      });
      pocket.className = look === 'b' ? 'ring' : 'list';
      requestAnimationFrame(function () { pocket.classList.add('in'); });
    }
    viz.addEventListener('contextmenu', function (e) { e.preventDefault(); openPocket(e.clientX, e.clientY); });
    document.addEventListener('click', function (e) { if (!pocket.contains(e.target)) pocket.hidden = true; });
    document.addEventListener('keydown', function (e) {
      if (e.target.tagName === 'INPUT') return;
      if (e.key === 'Escape') { pocket.hidden = true; hideTip(); }
      if (e.key === 'q' || e.key === 'Q') { var r = viz.getBoundingClientRect(); openPocket(r.left + r.width / 2, r.top + r.height / 2); }
      if (e.key === 'l' || e.key === 'L') setLook(look === 'a' ? 'b' : 'a');
      if (e.key === 's' || e.key === 'S') toggleSound();
    });

    /* tooltip with lineage */
    function showTip(e, html) { tip.innerHTML = html; tip.classList.add('on'); var w = tip.offsetWidth, hh = tip.offsetHeight, x = e.clientX + 14, y = e.clientY + 14; if (x + w > innerWidth - 8) x = e.clientX - w - 14; if (y + hh > innerHeight - 8) y = e.clientY - hh - 14; tip.style.left = x + 'px'; tip.style.top = y + 'px'; }
    function hideTip() { tip.classList.remove('on'); }

    buildControls();
    window.addEventListener('resize', function () { opts.draw(); });
    return { viz: viz, pills: pills, look: function () { return look; }, tip: showTip, hide: hideTip, snd: SND, reduced: reduced, rebuild: buildControls,
      set: function (id, v) { var c = (L.R.controls || []).filter(function (r) { return r.id === id; })[0]; if (c) change(c, v); } };
  }

  root.UI = { h: h, lin: lin, nice: nice, money: money, num: num, Shell: Shell };
})(window);
