/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   The engine panel, shared by Studio's suite and the Tableau and Power BI plugins: what this device can do, which
   engine answers each job and why, a switch per job (Auto first), a Race button and the last answers with their check.
   Two forms from rows/looks.csv: "list" (Desk: calm lines) and "gauges" (Arcade: an arc per job, how many times faster
   than the row engine, pulsing when that engine answers). Sound goes through feel.js when the page has it. */
(function (root) {
  'use strict';
  var E = root.DERPY_ENGINES, R = (E && E.rows) || {};
  function h(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  var NS = 'http://www.w3.org/2000/svg';
  function s(tag, at, parent) { var e = document.createElementNS(NS, tag); for (var k in at) e.setAttribute(k, at[k]); if (parent) parent.appendChild(e); return e; }
  function cue(c) { if (root.FEEL && root.FEEL.play) root.FEEL.play(c, { force: true }); }
  var JOB = {}; (R.jobs || []).forEach(function (j) { JOB[j.job] = j; });
  function form(look) { var r = (R.looks || []).filter(function (x) { return x.look === look; })[0]; return r ? r.form : 'list'; }
  function speedup(job) {   /* from the last race: the chosen engine against the reference (the last by rank) */
    var r = E.race && E.race[job]; if (!r) return null; var all = E.engines(job), ref = all[all.length - 1].engine, ch = E.choose(job, 1e6).engine;
    return r.ms[ref] && r.ms[ch] ? r.ms[ref] / r.ms[ch] : null;
  }
  function fmtMs(v) { return v < 10 ? v.toFixed(1) + ' ms' : Math.round(v) + ' ms'; }

  /* render(host, {look, race: function -> result|null, raceNote}) draws the panel into host and keeps it live */
  function render(host, o) {
    o = o || {}; while (host.firstChild) host.removeChild(host.firstChild); var f = form(o.look), wrap = h('div', 'eng eng-' + f, null, host);
    wrap.setAttribute('aria-label', 'Engines');
    /* the device, as chips: lit = this device has it; each says why it matters */
    var dev = h('div', 'eng-dev', null, wrap), t = E.tier || {};
    h('b', null, (t.label || 'Device') + ' tier', dev);
    h('span', 'eng-sub', (E.caps.cores || '?') + ' cores · ' + (E.caps.memory_gb || '?') + ' GB reported' + (E.gpuName ? ' · ' + E.gpuName : '') + ' · up to ' + Number(E.maxRows()).toLocaleString() + ' rows', dev);
    var chips = h('div', 'eng-caps', null, wrap);
    (R.caps || []).forEach(function (c) {
      var v = E.caps[c.id]; if (typeof v === 'number') return;
      var bad = c.id === 'software_gl', on = bad ? !v : !!v, ch = h('span', 'eng-cap' + (on ? ' on' : '') + (bad && v ? ' warn' : ''), (bad ? (v ? 'GPU is software' : 'Real GPU') : c.label), chips);
      ch.title = c.why + (E.why[c.id] ? ' Here: ' + E.why[c.id] + '.' : ''); ch.setAttribute('role', 'note');
    });
    /* the video card: who has it (rows/share.csv; modules/gpu-share picks it from the machine, or the person here) */
    var cardBox = h('div', 'eng-card', null, wrap), cr = E.card.row;
    h('b', null, 'Video card', cardBox);
    var cardStatus = h('small', 'eng-why', cr ? cr.why : 'Studio uses the card first. If a local AI or a game needs it, pick who has it, and Studio\'s answers stay the same.', cardBox);
    cardStatus.setAttribute('aria-live', 'polite');
    var cseg = h('div', 'eng-seg', null, cardBox); cseg.setAttribute('role', 'radiogroup'); cseg.setAttribute('aria-label', 'Who has the video card');
    /* a radiogroup the WAI-ARIA way: one tab stop (the chosen mode), arrow keys move and choose, focus survives the redraw */
    var cmodes = [{ mode: '', label: 'Auto (Studio first)', why: 'GPU first, unless a mode is set' }].concat(E.shareModes());
    var pickCard = function (mode) {
      E.share(mode); cue('toggle'); render(host, o);
      var allBtns = Array.prototype.slice.call(host.querySelectorAll('.eng-card .eng-opt'));
      var nb = allBtns.filter(function (x) { return x.dataset && x.dataset.mode === mode; })[0];
      if (nb) nb.focus();
      if (o.onChange) o.onChange('card', mode);
    };
    cmodes.forEach(function (m, i) {
      var on = (E.card.mode || '') === m.mode, b = h('button', 'eng-opt' + (on ? ' on' : ''), m.label, cseg); b.type = 'button';
      b.dataset.mode = m.mode; b.tabIndex = on ? 0 : -1;
      b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', on ? 'true' : 'false'); b.title = m.why;
      b.addEventListener('click', function () { pickCard(m.mode); });
      b.addEventListener('keydown', function (ev) {
        var step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[ev.key], to = ev.key === 'Home' ? 0 : ev.key === 'End' ? cmodes.length - 1 : step ? (i + step + cmodes.length) % cmodes.length : -1;
        if (to < 0) return; ev.preventDefault(); pickCard(cmodes[to].mode);
      });
    });
    var jobs = h('div', 'eng-jobs', null, wrap);
    E.summary().forEach(function (j) {
      var meta = JOB[j.job] || { label: j.job, icon: '•', about: '' }, row = h('section', 'eng-job', null, jobs); row.dataset.job = j.job;
      var head = h('div', 'eng-jh', null, row);
      if (f === 'gauges') gauge(head, j.job, meta.icon); else h('span', 'eng-ic', meta.icon, head);
      var tx = h('div', 'eng-jt', null, head); h('b', null, meta.label, tx); var now = h('span', 'eng-now', j.label, tx); now.dataset.engine = j.engine;
      h('small', 'eng-why', j.why, tx); row.title = meta.about;
      var seg = h('div', 'eng-seg', null, row); seg.setAttribute('role', 'radiogroup'); seg.setAttribute('aria-label', meta.label + ': engine');
      var auto = !E.picks[j.job];
      var jopts = [{ engine: '', label: 'Auto (best)', ok: true, what: 'Let the device and the last race decide' }].concat(j.options);
      var pickJob = function (eng) {
        E.pick(j.job, eng || null); cue('toggle'); render(host, o);
        var jbtns = Array.prototype.slice.call(host.querySelectorAll('.eng-job[data-job="' + j.job + '"] .eng-opt'));
        var jb = jbtns.filter(function (el) { return el.dataset && el.dataset.engine === eng; })[0];
        if (jb) jb.focus();
        if (o.onChange) o.onChange(j.job, eng);
      };
      jopts.forEach(function (x, ji) {
        var on = x.engine ? x.picked : auto;
        var b = h('button', 'eng-opt' + (on ? ' on' : ''), x.label, seg); b.type = 'button';
        b.dataset.engine = x.engine; b.tabIndex = on ? 0 : -1;
        b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', on ? 'true' : 'false');
        b.title = (x.what || '') + (x.source ? ' · from ' + x.source : '') + (x.why ? ' · ' + x.why : '');
        if (!x.ok) { b.disabled = true; h('i', null, x.why, b); }
        b.addEventListener('click', function () { pickJob(x.engine); });
        b.addEventListener('keydown', function (ev) {
          var step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[ev.key];
          if (ev.key !== 'Home' && ev.key !== 'End' && !step) return;
          var enabled = jopts.map(function (opt, idx) { return opt.ok ? idx : -1; }).filter(function (idx) { return idx >= 0; });
          if (!enabled.length) return;
          var pos = enabled.indexOf(ji), to = ev.key === 'Home' ? enabled[0] : ev.key === 'End' ? enabled[enabled.length - 1] : enabled[(pos + step + enabled.length) % enabled.length];
          ev.preventDefault(); pickJob(jopts[to].engine);
        });
      });
    });
    if (o.race) {
      var rc = h('div', 'eng-race', null, wrap), btn = h('button', 'eng-go', E.race && E.race.tally ? 'Race again' : 'Race the engines on this data', rc); btn.type = 'button';
      h('small', 'eng-sub', o.raceNote || 'Each engine adds up the same rows; every answer is checked against the row engine, and the fastest that matched becomes Auto.', rc);
      var res = h('div', 'eng-bars', null, rc); bars(res, f);
      btn.addEventListener('click', function () { btn.disabled = true; btn.textContent = 'Racing…'; cue('start'); setTimeout(function () { var r = o.race(); cue(r ? 'done' : 'refuse'); render(host, o); if (o.onChange) o.onChange('race'); }, 30); });
    }
    var log = h('ol', 'eng-log', null, wrap); log.setAttribute('aria-label', 'Last answers');
    E.log.slice(-6).reverse().forEach(function (l) { var li = h('li', l.ok ? 'ok' : 'held', null, log); h('b', null, (JOB[l.job] || {}).icon || '', li); h('span', null, ((E.engines(l.job).filter(function (x) { return x.engine === l.engine; })[0] || {}).label || l.engine) + (l.n ? ' · ' + Number(l.n).toLocaleString() + ' rows' : '') + (l.ms ? ' · ' + fmtMs(l.ms) : ''), li); if (l.note) h('small', null, (l.ok ? '' : 'held: ') + l.note, li); });
    if (!E.log.length) h('li', 'eng-sub', 'Nothing big enough to need a fast engine yet. Open your own file (up to ' + Number(E.maxRows()).toLocaleString() + ' rows on this device) or race on this data.', log);
    return wrap;
  }
  function bars(host, f) {
    var r = E.race && E.race.tally; if (!r) return;
    var keys = Object.keys(r.ms).sort(function (a, b) { return r.ms[a] - r.ms[b]; }), max = Math.max.apply(null, keys.map(function (k) { return r.ms[k]; }));
    h('small', 'eng-sub', Number(r.n).toLocaleString() + ' rows, median of ' + ((R.policy || []).filter(function (p) { return p.id === 'race_repeats'; })[0] || { value: 5 }).value + ' runs', host);
    keys.forEach(function (k, i) {
      var lab = (E.engines('tally').filter(function (x) { return x.engine === k; })[0] || {}).label || k, row = h('div', 'eng-bar' + (k === r.winner ? ' win' : ''), null, host);
      if (f === 'gauges') h('b', 'eng-place', ['1st', '2nd', '3rd', '4th'][i] || '', row);
      h('span', null, lab + (r.ok[k] ? ' ✓' : ' ✗'), row); var tr = h('i', null, null, row), fill = h('u', null, null, tr);
      fill.style.setProperty('--w', Math.max(2, r.ms[k] / max * 100) + '%'); h('em', null, fmtMs(r.ms[k]), row);
    });
  }
  function gauge(host, job, icon) {   /* arc = times faster than the row engine, on a log scale up to 100x */
    var x = speedup(job), sv = s('svg', { viewBox: '0 0 44 44', class: 'eng-g', 'aria-hidden': 'true' }, host);
    s('circle', { cx: 22, cy: 22, r: 18, class: 'eng-g0' }, sv);
    var frac = x ? Math.min(1, Math.log10(Math.max(1, x)) / 2) : 0, L = 2 * Math.PI * 18;
    var arc = s('circle', { cx: 22, cy: 22, r: 18, class: 'eng-g1', 'stroke-dasharray': (frac * L) + ' ' + L, transform: 'rotate(-90 22 22)' }, sv);
    void arc; var t = s('text', { x: 22, y: x ? 21 : 26, class: 'eng-gt' }, sv); t.textContent = x ? Math.round(x) + '×' : icon;
    if (x) { var u = s('text', { x: 22, y: 31, class: 'eng-gu' }, sv); u.textContent = 'faster'; }
  }
  /* a small status chip for a corner of the page: the engine behind the view now, lighting up when it answers */
  function chip(host, onOpen) {
    var c = h('button', 'eng-chip', null, host); c.type = 'button'; c.setAttribute('aria-label', 'Engines: what answers this view and why');
    function paint() {
      var last = E.log[E.log.length - 1], all = E.summary(), t = all[0];
      var aside = E.card && E.card.aside && (E.card.aside.webgpu || E.card.aside.webgl2);
      var cardTag = aside && E.card.row ? ' · ' + E.card.row.label : '';
      var lastRow = last && last.job !== 'card' && Date.now() - last.t < 4000 ? (E.engines(last.job).filter(function (x) { return x.engine === last.engine; })[0] || null) : null;
      var baseText = lastRow ? lastRow.label + (last.ms ? ' · ' + fmtMs(last.ms) : '') : t.label;
      c.textContent = ''; h('b', null, '⚡', c); h('span', null, baseText + cardTag, c);
      c.title = 'Adding up: ' + t.label + ' (' + t.why + '). Drawing: ' + all[1].label + (aside && E.card.row ? '. Video card: ' + E.card.row.label + ' (GPU set aside).' : '.') + ' Click for every engine.';
    }
    E.on(function (what) { paint(); if (what === 'log') { c.classList.remove('pulse'); void c.offsetWidth; c.classList.add('pulse'); } });
    c.addEventListener('click', function () { cue('open'); onOpen(); });
    paint(); return c;
  }
  root.DERPY_ENGINE_PANEL = { render: render, chip: chip };
})(typeof window !== 'undefined' ? window : globalThis);
