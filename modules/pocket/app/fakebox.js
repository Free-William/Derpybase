// SPDX-License-Identifier: Apache-2.0
// The demo PC: a pretend Derpy that lives in this page, speaks the same sealed envelopes through an in-page
// postbox, and follows the same rows (tiers, PIN, lock, replay) as the real bridge in pocket.py. Its data is
// invented (demo.json). It exists so anyone can try the app, and so the app's tests exercise the seal both ways.
(function (root) {
  'use strict';
  var S = root.PocketSeal, R = root.POCKET_ROWS;
  var VERBS = {}, TIERS = {};
  R.verbs.forEach(function (v) { VERBS[v.verb] = v; });
  R.tiers.forEach(function (t) { TIERS[t.tier] = t; });

  function DemoPostbox() { this.items = []; this.n = 0; this.seenAt = {}; this.listeners = []; }
  DemoPostbox.prototype.put = async function (mb, env) {
    var it = { id: ++this.n, mb: mb, e: JSON.parse(JSON.stringify(env)) };
    this.items.push(it);
    this.listeners.forEach(function (f) { f(it); });
    return it.id;
  };
  DemoPostbox.prototype.get = async function (mbs, after, wait) {
    var self = this, end = Date.now() + Math.min(wait || 0, 20) * 1000;
    mbs.forEach(function (m) { self.seenAt[m] = Date.now(); });
    while (true) {
      var got = this.items.filter(function (i) { return i.id > after && mbs.indexOf(i.mb) >= 0; });
      if (got.length || Date.now() >= end) return got;
      await new Promise(function (r) { setTimeout(r, 120); });
    }
  };
  DemoPostbox.prototype.ack = async function (mb, upto) { this.items = this.items.filter(function (i) { return !(i.mb === mb && i.id <= upto); }); };
  DemoPostbox.prototype.seen = async function (mbs) {
    var o = {}, self = this; mbs.forEach(function (m) { if (self.seenAt[m]) o[m] = (Date.now() - self.seenAt[m]) / 1000; }); return o;
  };

  function FakeBox(postbox, secretBytes, demo) {
    this.pb = postbox; this.demo = JSON.parse(JSON.stringify(demo)); this.dev = null; this.delay = 650;
    var self = this;
    this.ready = S.keysFrom(secretBytes).then(function (k) {
      self.k = k;
      postbox.listeners.push(function (it) { if (it.mb === k.toBox) setTimeout(function () { self.take(it); }, self.delay); });
      setInterval(function () { postbox.seenAt[k.toBox] = Date.now() - Math.random() * 3000; }, 4000);
      postbox.seenAt[k.toBox] = Date.now();
    });
  }
  FakeBox.prototype.take = async function (it) {
    var reply = await this.handle(it.e);
    await this.pb.ack(it.mb, it.id);
    if (reply) await this.pb.put(this.k.toPhone, reply);
  };
  FakeBox.prototype.handle = async function (env) {
    var req;
    try { req = await S.open(this.k, 'p2b', env); } catch (e) { return null; }
    var seq = +req.seq || 0, verb = String(req.verb || ''), row = VERBS[verb], tier = row ? row.tier : '?';
    var dev = this.dev || { seq: 0, misses: 0, locked: false }, reply = { re: seq, verb: verb };
    try {
      if (seq <= dev.seq) throw new Error('that envelope was already opened (replay refused)');
      if (Math.abs(Date.now() - (+req.at || 0)) > R.limits.clock_skew_seconds * 1000) throw new Error('that envelope is too old or from the future; check the phone\'s clock');
      dev.seq = seq;
      if (verb === 'hello') {
        if (this.dev) throw new Error('already paired');
        dev.name = (req.args || {}).name || 'a phone';
        dev.pinKey = S.unb64u((req.args || {}).pin_key || '');
        this.dev = dev;
        reply.ok = true; reply.data = { box: this.demo.box, device: 'ph-demo' };
      } else if (!row) throw new Error('this PC doesn\'t know the verb ' + verb);
      else if (tier === 'never') throw new Error(row.meaning);
      else {
        if (dev.locked && TIERS[tier].when_locked !== 'allowed') throw new Error('this phone is locked to look-only; pair it again at the PC to unlock');
        if (tier === 'sure') {
          var want = await S.pinProof(dev.pinKey, seq, verb);
          if (want !== String(req.pin || '')) {
            dev.misses++;
            if (dev.misses >= R.limits.pin_tries) { dev.locked = true; throw new Error('wrong PIN: this phone is now locked to look-only. Pair it again at the PC to unlock.'); }
            throw new Error('wrong PIN (' + (R.limits.pin_tries - dev.misses) + ' tries left)');
          }
          dev.misses = 0;
        }
        reply.data = this.verb(verb, req.args || {}, dev); reply.ok = true;
      }
    } catch (e) { reply.ok = false; reply.error = e.message; }
    reply.pin_tries_left = R.limits.pin_tries - dev.misses; reply.locked = !!dev.locked;
    return S.seal(this.k, 'b2p', reply);
  };
  FakeBox.prototype.verb = function (verb, a, dev) {
    var d = this.demo, now = new Date();
    function stamp() { return ('0' + (now.getMonth() + 1)).slice(-2) + '-' + ('0' + now.getDate()).slice(-2) + ' ' + ('0' + now.getHours()).slice(-2) + ':' + ('0' + now.getMinutes()).slice(-2); }
    switch (verb) {
      case 'glance': return d.status;
      case 'plan': var p = d.status.plans.filter(function (x) { return x.name === a.name; })[0]; if (!p) throw new Error('nothing planned under that name'); return p;
      case 'approve':
        var plan = d.status.plans.filter(function (x) { return x.name === a.name; })[0];
        if (!plan) throw new Error('nothing planned under that name');
        if (!(a.approvals || []).length) throw new Error('pick at least one column');
        (a.approvals || []).forEach(function (ap) { plan.rows.forEach(function (r) { if (r.stream + '.' + r.column === ap.target) r.status = 'approved'; }); });
        return { id: 'job-demo', title: 'Approve and load ' + a.name, state: 'done', lines: d.job, next: d.job.length };
      case 'job': return { id: a.id, state: 'done', lines: d.job, next: d.job.length };
      case 'door': return d.door;
      case 'stop': d.door.offer.stopped = true; return d.door;
      case 'door-resume': d.door.offer.stopped = false; return d.door;
      case 'inbox': return { lines: d.inbox.slice(-30) };
      case 'say':
        if (!String(a.text || '').trim()) throw new Error('nothing to say');
        d.inbox.push(stamp() + '  pocket on demo-pc: ' + a.text);
        var self = this;
        setTimeout(function () { d.inbox.push(stamp() + '  Hearth on demo-pc: Got it! I\'ll pass that along. (This is the demo PC answering.)'); }, 2500);
        return { lines: ['said: ' + a.text] };
      case 'note': if (!String(a.text || '').trim()) throw new Error('an empty note'); return { saved: 'pocket-inbox/demo-note.md' };
      case 'send-file':
        if (S.unb64u(String(a.data || '')).length > R.limits.file_bytes) throw new Error('files through the postbox stop at ' + (R.limits.file_bytes / 1024) + ' KB');
        d.status.plans.unshift({ name: a.name, source: 'drop-files-here/' + a.name, rows: [{ stream: a.name.replace(/\..*$/, ''), column: '(planning…)', status: 'proposed', meaning: 'Derpy is planning this file on the PC', blanks: 0 }] });
        return { id: 'job-plan', title: 'Plan ' + a.name, state: 'running', lines: ['▶ plan ' + a.name] };
      case 'studio': return { id: 'job-studio', title: 'Studio on your data', state: 'done', lines: ['✓ Studio rebuilt from approved rows'] };
      case 'export': return { id: 'job-export', title: 'Send out: ' + a.format, state: 'done', lines: ['✓ wrote ' + a.format + ' and read it back'] };
      case 'wake': d.status.agents.forEach(function (g) { if (g.app === a.app) g.wakes = a.on === 'on'; }); return { lines: [a.app + ' wakes: ' + a.on] };
      case 'devices': return [{ name: dev.name, paired: 'just now (demo)', last_seen: Date.now() / 1000, locked: dev.locked, you: true }];
      case 'lock-me': dev.locked = true; return { locked: true };
    }
    throw new Error('the demo PC has no ' + verb);
  };

  root.PocketDemo = { Postbox: DemoPostbox, FakeBox: FakeBox };
})(typeof window !== 'undefined' ? window : globalThis);
