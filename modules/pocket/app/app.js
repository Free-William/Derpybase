// SPDX-License-Identifier: Apache-2.0
// Derpy Pocket: the phone side. Screens, verbs, tiers, looks and limits all come from rows (rows.js, baked from
// modules/pocket/rows/*.csv). Every request is sealed on the phone, waits in a postbox that can't read it, and
// is opened only by the PC it was paired with.
(function () {
  'use strict';
  var R = window.POCKET_ROWS, S = window.PocketSeal, D = window.PocketDemo;
  var VERBS = {}, TIERS = {}, LOOKS = {};
  R.verbs.forEach(function (v) { VERBS[v.verb] = v; });
  R.tiers.forEach(function (t) { TIERS[t.tier] = t; });
  R.looks.forEach(function (l) { LOOKS[l.look] = l; });
  var SCREENS = R.screens.slice().sort(function (a, b) { return a.order - b.order; });
  var $ = function (s, el) { return (el || document).querySelector(s); };
  function h(tag, attrs, kids) {
    var el = document.createElement(tag);
    for (var k in attrs || {}) {
      if (k === 'text') el.textContent = attrs[k];
      else if (k.slice(0, 2) === 'on') el.addEventListener(k.slice(2), attrs[k]);
      else if (attrs[k] !== false && attrs[k] != null) el.setAttribute(k, attrs[k] === true ? '' : attrs[k]);
    }
    if (attrs && attrs['data-keep']) keep(el, attrs['data-keep']);
    (kids || []).forEach(function (c) { if (c != null) el.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return el;
  }

  // What you type survives a redraw (answers from the PC redraw the screen while you're mid-sentence).
  var drafts = {};
  function keep(el, key) {
    var box = el.type === 'checkbox', file = el.type === 'file';
    if (drafts[key] != null && !file) { if (box) el.checked = drafts[key]; else el.value = drafts[key]; }
    el.addEventListener(file || box ? 'change' : 'input', function () { drafts[key] = file ? el.files[0] : box ? el.checked : el.value; });
  }
  function forget(key) { delete drafts[key]; }

  // ------------------------------------------------------------------ preferences (this phone only)
  var prefs = Object.assign({ look: 'dock', mute: false, calm: false, screen: 'home', box: null },
    JSON.parse(localStorage.getItem('pocket.prefs') || '{}'));
  function savePrefs() { localStorage.setItem('pocket.prefs', JSON.stringify(prefs)); }
  var reduced = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function still() { return reduced || prefs.calm; }

  // ------------------------------------------------------------------ sound: original, tiny, mutable (remembered)
  var ac = null;
  function tone(kind) {
    if (prefs.mute) return;
    try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { return; }
    var t = ac.currentTime, wood = prefs.look === 'orbit';
    var notes = { tap: [660], ok: [523, 784], no: [196, 147], open: [440, 660], stop: [330, 220, 165] }[kind] || [440];
    notes.forEach(function (f, i) {
      var o = ac.createOscillator(), g = ac.createGain();
      o.type = wood ? 'triangle' : 'sine';
      o.frequency.value = wood ? f / 2 : f;
      g.gain.setValueAtTime(0.0001, t + i * 0.09);
      g.gain.exponentialRampToValueAtTime(wood ? 0.22 : 0.12, t + i * 0.09 + 0.01);
      g.gain.exponentialRampToValueAtTime(0.0001, t + i * 0.09 + (wood ? 0.07 : 0.16));
      o.connect(g).connect(ac.destination); o.start(t + i * 0.09); o.stop(t + i * 0.09 + 0.2);
    });
  }
  function buzz(p) { if (!still() && navigator.vibrate) try { navigator.vibrate(p); } catch (e) {} }

  // ------------------------------------------------------------------ storage: keys stay non-extractable in IndexedDB
  // Where a browser has no IndexedDB (a sandboxed preview), pairings last only while the page is open.
  var mem = {};
  var idb = new Promise(function (ok, bad) {
    var r;
    try { r = indexedDB.open('derpy-pocket', 1); } catch (e) { return bad(e); }
    r.onupgradeneeded = function () { r.result.createObjectStore('boxes', { keyPath: 'id' }); };
    r.onsuccess = function () { ok(r.result); }; r.onerror = function () { bad(r.error); };
  });
  function tx(mode, fn) {
    return idb.then(function (db) { return new Promise(function (ok, bad) {
      var t = db.transaction('boxes', mode), st = t.objectStore('boxes'), out = fn(st);
      t.oncomplete = function () { ok(out && out.result !== undefined ? out.result : out); }; t.onerror = function () { bad(t.error); };
    }); });
  }
  var Boxes = {
    all: function () { return tx('readonly', function (s) { return s.getAll(); }).catch(function () { return Object.values(mem); }); },
    put: function (b) { return tx('readwrite', function (s) { s.put(b); }).catch(function () { mem[b.id] = b; }); },
    del: function (id) { return tx('readwrite', function (s) { s.delete(id); }).catch(function () { delete mem[id]; }); }
  };

  // ------------------------------------------------------------------ couriers: a real postbox, or the in-page demo one
  function Relay(base) { this.base = base.replace(/\/+$/, ''); }
  Relay.prototype.j = async function (method, path, body) {
    var r = await fetch(this.base + path, { method: method, headers: body ? { 'Content-Type': 'application/json' } : {},
      body: body ? JSON.stringify(body) : undefined, cache: 'no-store' });
    var d = await r.json().catch(function () { return {}; });
    if (!r.ok) throw new Error(d.error || ('postbox said ' + r.status));
    return d;
  };
  Relay.prototype.put = function (mb, env) { return this.j('POST', '/m/' + mb, env).then(function (d) { return d.id; }); };
  Relay.prototype.get = function (mbs, after, wait) { return this.j('GET', '/m/' + mbs.join(',') + '?after=' + after + '&wait=' + wait).then(function (d) { return d.items; }); };
  Relay.prototype.ack = function (mb, upto) { return this.j('POST', '/ack/' + mb, { upto: upto }); };
  Relay.prototype.seen = function (mbs) { return this.j('GET', '/seen/' + mbs.join(',')).then(function (d) { return d.seen; }); };
  var demoPostbox = null, demoData = null;
  async function demoCourier(box) {
    demoPostbox = demoPostbox || new D.Postbox();
    demoData = demoData || await fetch('demo.json').then(function (r) { return r.json(); });
    if (box && !box.fake) {
      box.fake = new D.FakeBox(demoPostbox, S.unb64u(box.demoSecret), demoData);
      await box.fake.ready;
      if (box.paired) box.fake.dev = { seq: box.seq, misses: 0, locked: false, name: box.device || 'this phone', pinKey: S.unb64u(box.demoPin) };
    }
    return demoPostbox;
  }

  // ------------------------------------------------------------------ the link to one PC
  function Link(box, courier) { this.box = box; this.c = courier; this.pending = {}; this.after = 0; this.polling = false; this.closed = false; }
  Link.prototype.close = function () { this.closed = true; this.pending = {}; };
  Link.prototype.nextSeq = function () { this.box.seq = Math.max((this.box.seq || 0) + 1, Date.now()); return this.box.seq; };
  Link.prototype.send = async function (verb, args, pin, opts) {
    opts = opts || {};
    // One envelope at a time, in sequence order: if a later request (no PIN to stretch) overtook an earlier one
    // on its way to the postbox, the PC would open the later first and refuse the earlier as a replay.
    var self = this, seq;
    var sent = this.chain = (this.chain || Promise.resolve()).catch(function () {}).then(async function () {
      seq = self.nextSeq();
      var req = { seq: seq, at: Date.now(), verb: verb, args: args || {} };
      await saveBox(self.box);
      flight(verb, 'seal');
      if (pin != null) req.pin = await S.pinProof(await S.pinKeyBytes(self.box.k, pin, R.limits.pin_rounds), seq, verb);
      await self.c.put(self.box.k.toBox, await S.seal(self.box.k, 'p2b', req));
      flight(verb, 'postbox');
    });
    try { await sent; } catch (e) { return { ok: false, verb: verb, error: 'The postbox is out of reach: ' + e.message }; }
    var p = new Promise(function (ok) {
      self.pending[seq] = ok;
      setTimeout(function () {
        if (self.pending[seq]) {
          delete self.pending[seq];
          ok({ ok: false, waiting: true, verb: verb, error: 'Your PC hasn\'t collected it yet. It waits in the postbox for a day' + (TIERS[(VERBS[verb] || {}).tier] && VERBS[verb].tier === 'sure' ? ', but PIN actions lapse after 10 minutes.' : ' and runs when your PC checks in.') });
        }
      }, opts.timeout || 45000);
    });
    this.poll();
    return p;
  };
  Link.prototype.poll = async function () {
    if (this.polling || this.closed) return;
    this.polling = true;
    try {
      while (!this.closed && Object.keys(this.pending).length) {
        if (this.deadline && Date.now() >= this.deadline) {
          this.close();
          if (this.onExpire) this.onExpire();
          break;
        }
        var items = await this.c.get([this.box.k.toPhone], this.after, 20);
        if (this.closed) break;
        for (var i = 0; i < items.length; i++) {
          this.after = Math.max(this.after, items[i].id);
          var rep;
          try { rep = await S.open(this.box.k, 'b2p', items[i].e); } catch (e) { continue; }   // not ours: ignore
          if (state.link === this) {
            flight(rep.verb, 'back');
            state.locked = !!rep.locked; state.tries = rep.pin_tries_left;
          }
          var ok = this.pending[rep.re];
          delete this.pending[rep.re];
          if (ok) ok(rep); else if (rep.verb !== 'hello' && state.link === this) toast('Your PC answered an earlier ' + label(rep.verb) + (rep.ok ? '.' : ': ' + rep.error), !rep.ok);
        }
        if (items.length) await this.c.ack(this.box.k.toPhone, this.after);
        if (!this.closed && Object.keys(this.pending).length && this.deadline && Date.now() >= this.deadline) {
          this.close();
          if (this.onExpire) this.onExpire();
          break;
        }
      }
    } catch (e) {
      var self = this;
      Object.keys(this.pending).forEach(function (s) { self.pending[s]({ ok: false, error: 'The postbox is out of reach: ' + e.message }); delete self.pending[s]; });
    } finally { this.polling = false; }
  };

  // ------------------------------------------------------------------ app state
  var state = { boxes: [], box: null, link: null, data: {}, err: {}, locked: false, tries: R.limits.pin_tries, seenAge: null };
  async function saveBox(b) {
    var copy = {}; for (var k in b) if (k !== 'fake') copy[k] = b[k];
    await Boxes.put(copy);
  }
  async function useBox(b) {
    if (state.link) state.link.close();
    state.box = b; state.data = {}; state.err = {}; state.locked = false; state.tries = R.limits.pin_tries; state.seenAge = null;
    prefs.box = b ? b.id : null; savePrefs();
    if (!b) { state.link = null; $('.who').textContent = 'No PC yet'; return render(); }
    var courier = b.demo ? await demoCourier(b) : new Relay(b.relay);
    state.link = new Link(b, courier);
    $('.who').textContent = b.name;
    render();
    refresh('glance');
  }
  function label(verb) { return (VERBS[verb] || {}).label || verb; }

  // ------------------------------------------------------------------ the flow strip: always visible, always honest
  var flightTimer = null;
  function flight(verb, stage) {
    var el = $('#flight'), tier = (VERBS[verb] || {}).tier || 'look', lbl = String(label(verb) || '');
    el.textContent = '';
    if (stage === 'seal') { el.appendChild(document.createTextNode('Sealing ')); el.appendChild(h('b', { text: lbl })); el.appendChild(document.createTextNode(' on this phone')); }
    else if (stage === 'postbox') { el.appendChild(h('b', { text: lbl })); el.appendChild(document.createTextNode(' is in the postbox, waiting for your PC')); }
    else if (stage === 'back') { el.appendChild(document.createTextNode('Your PC answered ')); el.appendChild(h('b', { text: lbl })); }
    clearTimeout(flightTimer); if (stage === 'back') flightTimer = setTimeout(function () { el.textContent = ''; }, 2600);
    if (still()) return;
    var wire = $('#wire'), len = wire.getTotalLength(), envs = $('#envs');
    var dot = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    dot.setAttribute('class', 'env'); dot.setAttribute('r', 5); dot.style.fill = 'var(--' + tier + ')';
    envs.appendChild(dot);
    var from = stage === 'seal' ? 0 : stage === 'postbox' ? 0 : 1, to = stage === 'seal' ? 0.02 : stage === 'postbox' ? 0.5 : 0;
    if (stage === 'back') { from = 1; to = 0; }
    var t0 = performance.now(), dur = stage === 'back' ? 900 : 600;
    (function step(now) {
      var p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 3), pt = wire.getPointAtLength(len * (from + (to - from) * e));
      dot.setAttribute('cx', pt.x); dot.setAttribute('cy', pt.y);
      if (p < 1) requestAnimationFrame(step);
      else setTimeout(function () { dot.style.opacity = 0; setTimeout(function () { dot.remove(); }, 300); }, stage === 'postbox' ? 900 : 200);
    })(t0);
  }
  async function watchSeen() {
    if (state.box && state.link) {
      try {
        var s = await state.link.c.seen([state.box.k.toBox]), age = s[state.box.k.toBox];
        state.seenAge = age == null ? null : age;
      } catch (e) { state.seenAge = null; }
      var b = document.body;
      b.classList.toggle('alive', state.seenAge != null && state.seenAge < 90);
      b.classList.toggle('stale', state.seenAge != null && state.seenAge >= 90 && state.seenAge < 900);
      b.classList.toggle('gone', state.seenAge == null || state.seenAge >= 900);
      $('#seen').textContent = state.seenAge == null ? 'PC: not seen yet' : 'PC checked in ' + ago(state.seenAge);
    }
    setTimeout(watchSeen, 8000);
  }
  function ago(s) { return s < 60 ? Math.round(s) + ' s ago' : s < 3600 ? Math.round(s / 60) + ' min ago' : Math.round(s / 3600) + ' h ago'; }

  // ------------------------------------------------------------------ doing a verb
  async function run(verb, args, opts) {
    var row = VERBS[verb];
    if (!row || !state.link) return null;
    if (row.tier === 'never') return null;
    if (state.locked && TIERS[row.tier].when_locked !== 'allowed') { toast('This phone is locked to look-only. Pair it again at your PC.', true); return null; }
    var pin = null;
    if (row.tier === 'sure') { pin = await askPin(row); if (pin == null) return null; }
    tone(row.tier === 'brake' ? 'stop' : 'tap'); buzz(row.tier === 'brake' ? [30, 40, 30] : 12);
    var rep = await state.link.send(verb, args, pin);
    if (rep.ok) { if (!(opts && opts.quiet)) { tone('ok'); toast((opts && opts.done) || (label(verb) + ': done')); } }
    else if (opts && opts.silent) { state.err[verb] = rep.error; }
    else { tone('no'); buzz([60, 40, 60]); toast(rep.error || 'refused', true); var m = $('#panel'); m.classList.remove('shake'); void m.offsetWidth; m.classList.add('shake'); }
    return rep;
  }
  async function refresh(verb, args) {
    var rep = await run(verb, args, { quiet: true, silent: true });
    if (rep && rep.ok) { delete state.err[verb]; state.data[verb] = rep.data; }
    if (rep) render(true);
    return rep;
  }

  // ------------------------------------------------------------------ building blocks that describe themselves
  function tierChip(tier) {
    var t = TIERS[tier] || {};
    var txt = { look: 'look', do: 'do', sure: 'PIN', brake: 'stop', never: 'at your PC' }[tier] || tier;
    return h('span', { class: 'chip t-' + tier, title: t.meaning || '' }, [txt]);
  }
  function act(verb, args, opts) {
    opts = opts || {};
    var row = VERBS[verb], tier = row.tier;
    var b = h('button', { class: 'act ' + (opts.cls || '') + (tier === 'brake' ? ' brake' : '') + (tier === 'never' ? ' never' : ''),
      title: row.meaning, disabled: tier === 'never' || (state.locked && TIERS[tier].when_locked !== 'allowed') ? true : false,
      'data-verb': verb, onclick: async function (ev) {
        ripple(b, ev);
        var a = await (typeof args === 'function' ? args() : args);
        if (a === false) return;
        var rep = await run(verb, a, { done: opts.done });
        if (rep && rep.ok && opts.then) opts.then(rep);
      } }, [h('span', { class: 'lbl' }, [opts.text || row.label]), tierChip(tier)]);
    return b;
  }
  function ripple(b, ev) {
    if (still()) return;
    var r = b.getBoundingClientRect(), s = h('span', { class: 'ripple' });
    var size = Math.max(r.width, r.height) / 2;
    s.style.width = s.style.height = size + 'px';
    s.style.left = ((ev.clientX || r.left + r.width / 2) - r.left - size / 2) + 'px'; s.style.top = ((ev.clientY || r.top + r.height / 2) - r.top - size / 2) + 'px';
    b.appendChild(s); setTimeout(function () { s.remove(); }, 520);
  }
  function source(text) { return h('div', { class: 'src' }, [text]); }
  var toastT = null;
  function toast(msg, bad) {
    var t = $('#toast'); t.textContent = msg; t.className = 'toast on' + (bad ? ' bad' : '');
    clearTimeout(toastT); toastT = setTimeout(function () { t.className = 'toast'; }, bad ? 4200 : 2400);
  }

  // ------------------------------------------------------------------ sheets: PIN, pairing, PC switcher
  var activeSheetClose = null;
  function openSheet(kids, onClose) {
    if (activeSheetClose) activeSheetClose();
    var sh = $('#sheet'), scrim = h('div', { class: 'scrim', onclick: function () { close(); } }), gone = false;
    sh.innerHTML = ''; kids.forEach(function (k) { sh.appendChild(k); }); sh.hidden = false;
    document.body.appendChild(scrim);
    function close() {
      if (gone) return;
      gone = true;
      if (activeSheetClose === close) activeSheetClose = null;
      sh.hidden = true; scrim.remove(); if (onClose) onClose();
    }
    activeSheetClose = close;
    return close;
  }
  function pinPad(title, sub, onDone, extra) {
    var pin = '', dots = h('div', { class: 'dots', 'aria-label': 'PIN digits entered' }), pad = h('div', { class: 'pad' });
    function draw() { dots.innerHTML = ''; for (var i = 0; i < Math.max(4, pin.length); i++) dots.appendChild(h('i', { class: i < pin.length ? 'on' : '' })); }
    '1 2 3 4 5 6 7 8 9 ⌫ 0 ✓'.split(' ').forEach(function (k) {
      pad.appendChild(h('button', { 'aria-label': k === '⌫' ? 'Delete' : k === '✓' ? 'Done' : k, onclick: function () {
        tone('tap'); buzz(8);
        if (k === '⌫') pin = pin.slice(0, -1);
        else if (k === '✓') { if (pin.length >= 4) onDone(pin); else toast('At least 4 digits', true); return; }
        else if (pin.length < 8) pin += k;
        draw();
      } }, [k]));
    });
    draw();
    return [h('h2', { text: title }), h('p', { class: 'muted', text: sub }), dots, pad].concat(extra || []);
  }
  function askPin(row) {
    return new Promise(function (ok) {
      var done = false;
      var close = openSheet(pinPad('PIN for ' + row.label, row.meaning, function (pin) { done = true; close(); ok(pin); },
        [h('p', { class: 'tries', text: state.tries + ' tries left before this phone locks to look-only' })]),
        function () { if (!done) ok(null); });
    });
  }
  function okRelay(url, demo) {
    if (demo && url === 'demo') return true;
    try {
      var u = new URL(String(url || ''));
      if (u.protocol === 'https:') return true;
      if (u.protocol === 'http:' && (u.hostname === '127.0.0.1' || u.hostname === 'localhost' || u.hostname === '[::1]')) return true;
    } catch (e) {}
    return false;
  }
  function parsePairText(raw) {
    var s = String(raw || '').trim();
    var m = /#pair=([A-Za-z0-9_-]+)/.exec(s);
    var tok = m ? m[1] : (/^[A-Za-z0-9_-]{20,}$/.test(s) ? s : null);
    if (!tok) throw new Error('no pairing payload');
    return JSON.parse(new TextDecoder().decode(S.unb64u(tok)));
  }
  function openPastePair() {
    var inp = h('input', { type: 'text', placeholder: 'Paste pairing link from pocket.py pair', 'aria-label': 'Pairing link' });
    var close = openSheet([
      h('h2', { text: 'Pair a PC' }),
      h('p', { class: 'muted', text: 'Run pocket.py pair --run on your PC. Either scan its QR code or paste the pairing link here (best when Derpy Pocket is on your Home Screen).' }),
      inp,
      h('button', { class: 'act primary', onclick: function () {
        try { var info = parsePairText(inp.value); close(); pairWith(info); }
        catch (e) { toast('That pairing link didn\'t read: copy the full link from your PC', true); }
      } }, [h('span', { class: 'lbl', text: 'Continue' })])
    ]);
  }
  function switcher() {
    var list = state.boxes.map(function (b) {
      return h('button', { class: 'act', onclick: function () { close(); useBox(b); } },
        [h('span', { class: 'lbl', text: b.name + (b.demo ? ' (demo)' : '') }), h('span', { class: 'muted', text: b === state.box ? 'open' : '' })]);
    });
    var close = openSheet([h('h2', { text: 'Your PCs' })].concat(list).concat([
      h('button', { class: 'act primary', onclick: function () { close(); openPastePair(); } }, [h('span', { class: 'lbl', text: 'Pair a PC (paste link)' }), h('span', { class: 'muted', text: 'or scan QR' })]),
      h('button', { class: 'act', onclick: function () { close(); startDemo(); } }, [h('span', { class: 'lbl', text: 'Try the demo PC' }), h('span', { class: 'muted', text: 'invented data' })])
    ]));
  }

  // pairing: from a scanned QR (#pair=...) or the demo PC
  async function pairWith(info) {
    if (!info || info.v !== 1 || typeof info.s !== 'string') { toast('That pairing code didn\'t read: scan it again', true); return; }
    if (!okRelay(info.relay, !!info.demo)) { toast('Refused: postbox must use https:// (or localhost for local tests)', true); return; }
    if (info.exp && info.exp * 1000 <= Date.now()) { toast('That pairing code has expired. Run pair again on your PC.', true); return; }
    var secret = S.unb64u(info.s), k = await S.keysFrom(secret);
    if (secret.length !== 32) { toast('That pairing code didn\'t read: scan it again', true); return; }
    var deadline = info.exp ? info.exp * 1000 : (Date.now() + ((R.limits && R.limits.pair_minutes) || 10) * 60000);
    if (Date.now() >= deadline) { toast('That pairing code has expired. Run pair again on your PC.', true); return; }
    var box = { id: 'b' + Date.now().toString(36), name: info.box || 'My PC', relay: info.relay, k: k, seq: 0, demo: !!info.demo, paired: false };
    if (info.demo) { box.demoSecret = info.s; }
    var nameIn = h('input', { type: 'text', value: 'My phone', 'aria-label': 'Name this phone', maxlength: 40 });
    var first = null, busy = false, closed = false, paired = false, pairLink = null, expireTimer = null;
    function stopPair() {
      if (expireTimer) { clearTimeout(expireTimer); expireTimer = null; }
      if (pairLink) { pairLink.close(); pairLink = null; }
    }
    function expirePair() {
      if (closed || paired) return;
      stopPair();
      var pw = $('#pairwait');
      if (pw) {
        pw.textContent = 'That pairing code expired. Run pair again on your PC and try again.';
      } else {
        var w = $('#pinwrap');
        if (w) {
          w.innerHTML = '';
          w.appendChild(h('p', { class: 'muted', id: 'pairwait', text: 'That pairing code expired. Run pair again on your PC and try again.' }));
        }
      }
      tone('no');
    }
    var close = openSheet([h('h2', { text: 'Pair with ' + box.name }),
      h('p', { class: 'muted', text: 'Name this phone as your PC will see it, then choose a PIN (4 to 8 digits). PIN actions like approving columns ask for it every time. The PIN never leaves this phone; your PC gets a key made from it.' }),
      nameIn, h('div', { id: 'pinwrap' })], function () {
      closed = true;
      stopPair();
    });
    expireTimer = setTimeout(expirePair, Math.max(0, deadline - Date.now()));
    function buildInto(w, title, sub) {
      var nodes = pinPad(title, sub, async function (pin) { await onPin(pin); });
      nodes.forEach(function (n) { w.appendChild(n); });
    }
    // the PIN pad is rebuilt between the two entries, so its handler lives apart from it
    var onPin = async function (pin) {
      if (closed || paired || busy) return;
      if (Date.now() >= deadline) { expirePair(); return; }
      var w = $('#pinwrap');
      if (!first) { first = pin; w.innerHTML = ''; return buildInto(w, 'Again, to be sure', 'Type the same PIN again.'); }
      if (pin !== first) { first = null; toast('Those didn\'t match. Try again.', true); w.innerHTML = ''; return buildInto(w, 'Choose a PIN', 'Choose a PIN.'); }
      busy = true;
      w.innerHTML = '';
      var pk = await S.pinKeyBytes(k, pin, R.limits.pin_rounds);
      if (closed || paired) return;
      if (Date.now() >= deadline) { expirePair(); return; }
      var courier = box.demo ? await demoCourier(box) : new Relay(box.relay);
      if (closed || paired) return;
      if (Date.now() >= deadline) { expirePair(); return; }
      var link = new Link(box, courier);
      link.deadline = deadline;
      link.onExpire = expirePair;
      var seq = link.nextSeq(), hello = await S.seal(k, 'p2b', { seq: seq, at: Date.now(), verb: 'hello', args: { name: nameIn.value.slice(0, 40), pin_key: S.b64u(pk) } });
      if (closed || paired) { link.close(); return; }
      if (Date.now() >= deadline) { link.close(); expirePair(); return; }
      var code = await S.confirmCode(k, hello);
      if (closed || paired) { link.close(); return; }
      if (Date.now() >= deadline) { link.close(); expirePair(); return; }
      if (box.demo) box.demoPin = S.b64u(pk);
      pairLink = link;
      w.appendChild(h('p', { text: box.demo ? 'The demo PC would show this code and ask you to say yes. It says yes by itself.' : 'Your PC now shows a code. Say yes there only if it matches this one:' }));
      w.appendChild(h('div', { class: 'code', id: 'paircode', text: code.slice(0, 3) + ' ' + code.slice(3) }));
      w.appendChild(h('p', { class: 'muted', id: 'pairwait', text: 'Waiting for your PC…' }));
      link.pending[seq] = async function (rep) {
        if (closed || paired) return;
        if (!rep.ok) { stopPair(); $('#pairwait').textContent = rep.error || 'Not paired.'; tone('no'); return; }
        paired = true;
        stopPair();
        box.paired = true; box.device = rep.data.device;
        await saveBox(box);
        state.boxes = state.boxes.filter(function (b) { return b.id !== box.id; }).concat([box]);
        tone('open'); buzz([20, 30, 20]); close(); toast('Paired with ' + box.name);
        if (location.hash) history.replaceState(null, '', location.pathname + location.search);
        useBox(box);
      };
      try { await courier.put(k.toBox, hello); } catch (e) { stopPair(); if (!closed) $('#pairwait').textContent = 'The postbox is out of reach: ' + e.message; return; }
      if (closed || paired) { stopPair(); return; }
      if (Date.now() >= deadline) { expirePair(); return; }
      flight('hello', 'postbox');
      link.poll();
    };
    buildInto($('#pinwrap'), 'Choose a PIN', 'Choose a PIN.');
  }
  async function startDemo() {
    var s = crypto.getRandomValues(new Uint8Array(32));
    var data = demoData || await fetch('demo.json').then(function (r) { return r.json(); });
    pairWith({ v: 1, relay: 'demo', s: S.b64u(s), box: data.box, demo: true });
  }

  // ------------------------------------------------------------------ screens (rows/screens.csv)
  function needsCount() {
    var g = state.data.glance; if (!g || !g.plans) return 0;
    return g.plans.reduce(function (n, p) { return n + (p.rows || []).filter(function (r) { return r.status !== 'approved' && r.role !== 'skip'; }).length; }, 0);
  }
  var draw = {
    home: function (m) {
      var g = state.data.glance;
      if (!g) return m.appendChild(h('div', { class: 'empty', text: state.err.glance ? 'Your PC says: ' + state.err.glance : 'Asking your PC…' }));
      var agents = (g.agents || []).filter(function (a) { return a.here; });
      m.appendChild(h('div', { class: 'stats' }, [
        stat(needsCount(), 'columns need you', function () { go('needs'); }),
        stat(agents.filter(function (a) { return a.wakes; }).length + '/' + agents.length, 'agents waking', null),
        stat((g.exports || []).length, 'recent exports', null)]));
      m.appendChild(source('From your PC\'s Derpy Home (' + (g.user || '?') + ', version ' + (g.version || '?') + '), just now, through the postbox.'));
      m.appendChild(h('h3', { text: 'Agents on this PC' }));
      agents.forEach(function (a) {
        m.appendChild(h('div', { class: 'card' }, [h('div', { class: 'row' }, [
          h('div', {}, [h('b', { text: a.app }), h('div', { class: 'muted', text: a.tool ? 'a helper tool' : (a.wakes ? 'wakes every five minutes' : 'sleeps until asked') + (a.signed_in ? ' · signed in' : '') })]),
          a.tool ? null : act('wake', function () { return { app: a.app, on: a.wakes ? 'off' : 'on' }; }, { text: a.wakes ? 'Let it sleep' : 'Wake it', then: function () { refresh('glance'); } })])]));
      });
      m.appendChild(h('h3', { text: 'On your PC' }));
      m.appendChild(act('studio', {}, { done: 'Studio is rebuilt on your PC' }));
      var fmt = h('select', { 'aria-label': 'Export format' }, ['xlsx', 'csv', 'parquet', 'sqlite'].map(function (f) { return h('option', { value: f }, [f]); }));
      m.appendChild(h('div', { class: 'row' }, [fmt, act('export', function () { return { format: fmt.value }; }, { done: 'Exported on your PC' })]));
      (g.exports || []).slice(0, 3).forEach(function (x) { m.appendChild(h('div', { class: 'card' }, [h('b', { text: x.format || x.name }), h('div', { class: 'muted', text: (x.rows ? x.rows + ' rows · ' : '') + (x.files || []).join(', ') })])); });
      m.appendChild(act('glance', {}, { text: 'Ask again', then: function (r) { state.data.glance = r.data; render(true); }, done: 'Up to date' }));
    },
    needs: function (m) {
      var g = state.data.glance;
      if (!g) return m.appendChild(h('div', { class: 'empty', text: 'Asking your PC…' }));
      var plans = (g.plans || []).filter(function (p) { return (p.rows || []).some(function (r) { return r.status !== 'approved' && r.role !== 'skip'; }); });
      if (!plans.length) return m.appendChild(h('div', { class: 'empty', text: scr('needs').empty }));
      plans.forEach(function (p) {
        var picks = [], load = h('input', { type: 'checkbox', id: 'load-' + p.name, checked: true });
        var card = h('div', { class: 'card' }, [h('b', { text: p.name })]);
        (p.rows || []).forEach(function (r) {
          var waiting = r.status !== 'approved' && r.role !== 'skip';
          var cb = h('input', { type: 'checkbox', disabled: !waiting, checked: waiting, 'data-keep': 'pick:' + p.name + ':' + r.stream + '.' + r.column, 'aria-label': 'Approve ' + r.column });
          var mean = waiting ? h('input', { type: 'text', value: r.meaning || '', 'data-keep': 'mean:' + p.name + ':' + r.stream + '.' + r.column, 'aria-label': 'Meaning of ' + r.column, title: r.note || 'What this column means, in your words' }) : null;
          if (waiting) picks.push({ cb: cb, target: r.stream + '.' + r.column, mean: mean });
          card.appendChild(h('div', { class: 'col' }, [cb, h('div', {}, [
            h('div', { class: 'name', text: r.column }), mean,
            h('div', { class: 'muted', text: (waiting ? '' : (r.meaning || 'no meaning') + ' · ') + (r.type ? ' · ' + r.type : '') + (r.blanks ? ' · ' + r.blanks + ' blank' : '') + (r.allowed ? ' · ' + r.allowed.split('|').join(' ') : '') })]),
            h('span', { class: 'state ' + (r.status || ''), text: r.role === 'skip' ? 'skipped' : r.status })]));
        });
        card.appendChild(h('label', { class: 'muted', for: 'load-' + p.name }, [load, ' and load the approved columns through the kernel\'s gate']));
        card.appendChild(act('approve', function () {
          var a = picks.filter(function (x) { return x.cb.checked; }).map(function (x) { return { target: x.target, meaning: x.mean.value.trim() }; });
          if (!a.length) { toast('Pick at least one column', true); return false; }
          return { name: p.name, approvals: a, load: load.checked };
        }, { cls: 'primary', done: 'Approving on your PC', then: function (rep) { state.data.job = rep.data; watchJob(rep.data); } }));
        card.appendChild(source('Proposed by Derpy from ' + (p.source || p.name) + '. Origin: inferred until you approve. Nothing loads until you do.'));
        m.appendChild(card);
      });
      if (state.data.job) m.appendChild(h('div', { class: 'card' }, [h('b', { text: state.data.job.title || 'Last job' }), h('div', { class: 'lines', text: (state.data.job.lines || []).join('\n') })]));
    },
    talk: function (m) {
      var lines = (state.data.inbox || {}).lines;
      if (!lines && !state.err.inbox && !state.asking) { state.asking = true; refresh('inbox').then(function () { state.asking = false; }); }
      var list = h('div', {});
      (lines || []).forEach(function (ln) {
        var mm = /^(.*?\d\d:\d\d)\s+(.+?):\s(.*)$/.exec(ln);
        list.appendChild(h('div', { class: 'msg' + (mm && /^pocket\b/.test(mm[2]) ? ' mine' : '') }, mm ?
          [h('div', { class: 'who', text: mm[2] }), h('div', { text: mm[3] }), h('div', { class: 'muted', text: mm[1] })] : [ln]));
      });
      if (!lines && state.err.inbox) list.appendChild(h('div', { class: 'empty', text: 'Your PC says: ' + state.err.inbox }));
      if (lines && !lines.length) list.appendChild(h('div', { class: 'empty', text: scr('talk').empty }));
      m.appendChild(list);
      if (lines) m.appendChild(source('The link between your computers and agents, read on your PC with derpy inbox.'));
      var ta = h('textarea', { 'data-keep': 'say', 'aria-label': 'Say something to the team', placeholder: 'Say something to the team…' });
      m.appendChild(ta);
      var Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
      var row = h('div', { class: 'row' }, [
        Rec ? h('button', { class: 'act', style: 'width:auto', title: 'Dictate (your phone\'s own speech service)', onclick: function () {
          var r = new Rec(); r.lang = navigator.language || 'en-US'; r.onresult = function (e) { ta.value += (ta.value ? ' ' : '') + e.results[0][0].transcript; }; r.start(); tone('tap');
        } }, ['🎙']) : null,
        act('say', function () { var t = ta.value.trim(); if (!t) { toast('Nothing to say yet', true); return false; } return { text: t }; },
          { cls: 'primary', done: 'Said on the link', then: function () { ta.value = ''; forget('say'); setTimeout(function () { refresh('inbox'); }, 300); setTimeout(function () { refresh('inbox'); }, 3500); } })]);
      m.appendChild(row);
      m.appendChild(act('inbox', {}, { text: 'Fetch new messages', then: function (r) { state.data.inbox = r.data; render(true); }, done: 'Up to date' }));
    },
    drop: function (m) {
      var ta = h('textarea', { 'data-keep': 'note', 'aria-label': 'Note for your PC', placeholder: 'A note for you or your agents. It lands in pocket-inbox on your PC and never runs.' });
      m.appendChild(h('div', { class: 'card' }, [h('b', { text: 'Leave a note' }), ta,
        act('note', function () { var t = ta.value.trim(); if (!t) { toast('Write something first', true); return false; } return { text: t }; }, { done: 'Note left on your PC', then: function () { ta.value = ''; forget('note'); } })]));
      var file = h('input', { type: 'file', 'data-keep': 'file', 'aria-label': 'Choose a small file', accept: '.csv,.tsv,.json,.jsonl,.txt,.xlsx' });
      m.appendChild(h('div', { class: 'card' }, [h('b', { text: 'Send a small file' }),
        h('p', { class: 'muted', text: 'Up to ' + Math.round(R.limits.file_bytes / 1024) + ' KB through the postbox. Derpy only plans it; nothing loads until you approve columns.' }), file,
        act('send-file', function () {
          var f = file.files[0] || drafts.file; if (!f) { toast('Choose a file first', true); return false; }
          if (f.size > R.limits.file_bytes) { toast('That file is over ' + Math.round(R.limits.file_bytes / 1024) + ' KB: send big files at your PC', true); return false; }
          return f.arrayBuffer().then(function (b) { return { name: f.name, data: S.b64u(new Uint8Array(b)) }; });
        }, { done: 'Sent. Derpy is planning it', then: function () { forget('file'); refresh('glance'); } })]));
      if (drafts.file) m.lastChild.insertBefore(h('div', { class: 'muted', text: 'Chosen: ' + drafts.file.name }), m.lastChild.lastChild);
    },
    door: function (m) {
      var d = state.data.door;
      if (!d && state.err.door) return m.appendChild(h('div', { class: 'empty', text: 'Your PC says: ' + state.err.door }));
      if (!d) { if (!state.askingDoor) { state.askingDoor = true; refresh('door').then(function () { state.askingDoor = false; }); } return m.appendChild(h('div', { class: 'empty', text: 'Asking your PC…' })); }
      if (!d.installed) return m.appendChild(h('div', { class: 'empty', text: scr('door').empty }));
      var o = d.offer || {};
      m.appendChild(h('div', { class: 'card' }, [
        h('div', { class: 'row' }, [h('b', { text: o.stopped ? 'Stopped' : o.enabled ? 'Open for passes' : 'Switched off' }), h('span', { class: 'chip ' + (o.stopped ? 't-brake' : o.enabled ? 't-do' : 't-never'), text: o.profile || '' })]),
        h('div', { class: 'muted', text: (o.targets || []).length ? 'Folders: ' + o.targets.join(', ') : 'No folders named' }),
        source('The little door on your PC: one narrow file step at a time, each checked against an owner-signed pass.')]));
      (o.live_passes || []).forEach(function (p) {
        m.appendChild(h('div', { class: 'card' }, [h('b', { text: p.agent + ' holds a pass' }), h('div', { class: 'muted', text: p.target + ' · until ' + p.expires })]));
      });
      m.appendChild(o.stopped ? act('door-resume', {}, { done: 'The door is open again', then: function (r) { state.data.door = r.data; render(true); } })
        : act('stop', {}, { text: 'Stop the door now', done: 'Stopped. Nothing more goes through.', then: function (r) { state.data.door = r.data; render(true); } }));
    },
    me: function (m) {
      m.appendChild(h('h3', { text: 'Look' }));
      m.appendChild(h('div', { class: 'seg' }, R.looks.map(function (l) {
        return h('button', { 'aria-pressed': prefs.look === l.look ? 'true' : 'false', title: l.meaning, onclick: function () { prefs.look = l.look; savePrefs(); applyLook(); render(); tone('open'); } }, [l.label]);
      })));
      m.appendChild(h('p', { class: 'muted', text: LOOKS[prefs.look].meaning }));
      m.appendChild(h('div', { class: 'seg' }, [
        h('button', { 'aria-pressed': prefs.mute ? 'false' : 'true', onclick: function () { prefs.mute = !prefs.mute; savePrefs(); render(); tone('tap'); } }, [prefs.mute ? 'Sound off' : 'Sound on']),
        h('button', { 'aria-pressed': prefs.calm ? 'true' : 'false', onclick: function () { prefs.calm = !prefs.calm; savePrefs(); applyLook(); render(); } }, [prefs.calm ? 'Motion: still' : 'Motion: on'])]));
      if (state.box) {
        m.appendChild(h('h3', { text: 'This phone with ' + state.box.name }));
        m.appendChild(h('div', { class: 'card' }, [h('div', { text: state.locked ? 'Locked to look-only. Pair again at your PC to unlock.' : 'Unlocked. ' + state.tries + ' PIN tries before it locks.' }),
          source('Paired in person by QR code. Its keys live only in this browser and can\'t be read out, even by this page.')]));
        m.appendChild(act('devices', {}, { text: 'Which phones are paired', then: function (r) { state.data.devices = r.data; render(true); }, done: 'Listed' }));
        (state.data.devices || []).forEach(function (d) { m.appendChild(h('div', { class: 'card' }, [h('b', { text: d.name + (d.you ? ' (this one)' : '') }), h('div', { class: 'muted', text: 'paired ' + d.paired + (d.locked ? ' · locked' : '') })])); });
        m.appendChild(act('lock-me', {}, { text: 'Lock this phone to look-only', done: 'Locked', then: function () { state.locked = true; render(true); } }));
        m.appendChild(h('button', { class: 'act', onclick: async function () {
          await Boxes.del(state.box.id); state.boxes = state.boxes.filter(function (b) { return b !== state.box; });
          toast('Forgotten on this phone. To end it on the PC too: pocket.py revoke'); useBox(state.boxes[0] || null);
        } }, [h('span', { class: 'lbl', text: 'Forget this PC on this phone' })]));
      }
      m.appendChild(h('h3', { text: 'Only at your PC' }));
      R.verbs.filter(function (v) { return v.tier === 'never'; }).forEach(function (v) { m.appendChild(act(v.verb)); });
      m.appendChild(h('h3', { text: 'What each mark means' }));
      R.tiers.forEach(function (t) { m.appendChild(h('div', { class: 'row', style: 'margin:6px 0' }, [tierChip(t.tier), h('span', { class: 'muted', style: 'flex:1', text: t.meaning })])); });
    }
  };
  async function watchJob(job, tries) {
    tries = tries || 0;
    render(true);
    if (!job || job.state !== 'running' || tries > 20) { refresh('glance'); return; }
    await new Promise(function (r) { setTimeout(r, 1500); });
    var rep = await run('job', { id: job.id, since: 0 }, { quiet: true, silent: true });
    if (rep && rep.ok) { state.data.job = Object.assign({ title: job.title }, rep.data); if (rep.data.state === 'done') { tone('ok'); toast('Done on your PC'); } if (rep.data.state === 'failed') { tone('no'); toast('The job stopped on your PC: see its steps', true); } }
    watchJob(state.data.job, tries + 1);
  }
  function stat(n, what, onclick) {
    return h('div', { class: 'stat' + (onclick ? ' tap' : ''), role: onclick ? 'button' : null, tabindex: onclick ? 0 : null, onclick: onclick }, [h('div', { class: 'big', text: String(n) }), h('div', { class: 'muted', text: what })]);
  }
  function scr(id) { return SCREENS.filter(function (s) { return s.screen === id; })[0]; }

  // ------------------------------------------------------------------ navigation in two looks
  function go(id) { prefs.screen = id; savePrefs(); $('#orbit').classList.remove('open'); $('#wheel').setAttribute('aria-expanded', 'false'); tone('tap');
    // Talk and Door ask the PC as they draw (once); clearing what they showed makes them ask afresh.
    if (id === 'talk') { delete state.err.inbox; delete state.data.inbox; } if (id === 'door') { delete state.err.door; delete state.data.door; }
    if (id === 'needs' || id === 'home') refresh('glance');
    render(); }
  function nav() {
    var dock = $('#dock'), fan = $('#fan'), n = needsCount();
    dock.innerHTML = ''; fan.innerHTML = '';
    SCREENS.forEach(function (s, i) {
      var cur = prefs.screen === s.screen ? 'page' : null;
      dock.appendChild(h('button', { 'aria-current': cur, title: s.shows, onclick: function () { go(s.screen); } },
        [h('span', { class: 'ic', 'aria-hidden': 'true', text: s.icon }), s.label, s.screen === 'needs' && n ? h('span', { class: 'badge', text: String(n) }) : null]));
      // two rings of three, so a thumb never hits a neighbour (52 px chips need ~70 px between centres)
      var half = Math.ceil(SCREENS.length / 2), ring = i < half ? 0 : 1, j = ring ? i - half : i, per = ring ? SCREENS.length - half : half;
      var ang = (Math.PI / 2) * (0.08 + 0.84 * (per > 1 ? j / (per - 1) : 0.5)), rad = ring ? 178 : 100;
      var b = h('button', { 'aria-current': cur, 'aria-label': s.label, title: s.shows, onclick: function () { go(s.screen); } },
        [h('span', { 'aria-hidden': 'true', text: s.icon }), h('span', { class: 'l', text: s.label })]);
      b.style.setProperty('--x', (-Math.cos(ang) * rad) + 'px'); b.style.setProperty('--y', (-Math.sin(ang) * rad) + 'px');
      b.style.transitionDelay = (i * 30) + 'ms';
      fan.appendChild(b);
    });
    var open = $('#orbit').classList.contains('open');
    [].forEach.call(fan.children, function (b) { b.style.transform = open ? 'translate(var(--x), var(--y)) scale(1)' : ''; });
  }
  $('#wheel').addEventListener('click', function () {
    var o = $('#orbit'), open = !o.classList.contains('open');
    o.classList.toggle('open', open); this.setAttribute('aria-expanded', open ? 'true' : 'false'); tone(open ? 'open' : 'tap'); buzz(10); nav();
  });
  function applyLook() {
    document.body.dataset.look = document.documentElement.dataset.look = prefs.look; document.body.classList.toggle('calm', !!prefs.calm);
    var pal = (LOOKS[prefs.look].palette || '').split(','); if (pal[0]) $('meta[name=theme-color]').setAttribute('content', pal[0]);
  }

  function render(soft) {
    var m = $('#panel');
    m.innerHTML = '';
    if (!soft && !still()) { m.classList.remove('enter'); void m.offsetWidth; m.classList.add('enter'); }
    nav();
    if (!state.box) {
      m.appendChild(h('h2', { text: 'Derpy in your pocket' }));
      m.appendChild(h('p', { text: 'Check on your PC\'s Derpy from anywhere: what needs you, the team\'s talk, approvals with your PIN, and a Stop button for the little door.' }));
      m.appendChild(h('div', { class: 'card' }, [h('b', { text: 'How it stays safe' }),
        h('p', { class: 'muted', text: 'Your PC never opens a door to the internet. It checks a postbox now and then. Everything this phone sends is sealed with keys only your phone and your PC have, so the postbox can\'t read it, and your PC does only what its rows allow.' })]));
      m.appendChild(h('p', { class: 'muted', text: 'To pair in one step: on your PC, run  python modules/pocket/pocket.py pair --relay POSTBOX --app THIS-PAGE --run  and scan the QR or paste the link below.' }));
      m.appendChild(h('button', { class: 'act primary', onclick: openPastePair }, [h('span', { class: 'lbl', text: 'Pair a PC (paste link)' }), h('span', { class: 'chip', text: 'QR or link' })]));
      m.appendChild(h('button', { class: 'act', onclick: startDemo }, [h('span', { class: 'lbl', text: 'Try the demo PC' }), h('span', { class: 'chip', text: 'invented data' })]));
      draw.me(m);
      return;
    }
    var s = scr(prefs.screen) || SCREENS[0];
    m.appendChild(h('h2', { text: s.label }));
    draw[s.screen](m);
  }

  // ------------------------------------------------------------------ start
  $('#boxname').addEventListener('click', switcher);
  (async function start() {
    applyLook();
    try { if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(function () {}); } catch (e) {}
    state.boxes = (await Boxes.all()).filter(function (b) { return b.paired; });
    var m = /#pair=([A-Za-z0-9_-]+)/.exec(location.hash);
    if (m) history.replaceState(null, '', location.pathname + location.search);
    var b = state.boxes.filter(function (x) { return x.id === prefs.box; })[0] || state.boxes[0] || null;
    await useBox(b);
    if (m) { try { pairWith(parsePairText(m[1])); } catch (e) { toast('That pairing code didn\'t read: scan it again', true); } }
    else if ((/[?&]demo\b/.test(location.search) || location.hash === '#demo') && !b) startDemo();
    watchSeen();
  })();
  window.PocketApp = { state: state, run: run, go: go, prefs: prefs };
})();
