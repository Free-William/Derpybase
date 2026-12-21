// SPDX-License-Identifier: Apache-2.0
// pocket-seal-1 on the phone: the same seal as pocket.py, with WebCrypto's HMAC and PBKDF2 only.
// Keystream = HMAC-SHA256(enc, nonce || counter); tag = HMAC-SHA256(mac, "pocket-seal-1|" dir "|" nonce || cipher).
// The phone keeps its keys as non-extractable CryptoKeys: script on the page can use them but never read them out.
(function (root) {
  'use strict';
  var subtle = (root.crypto || globalThis.crypto).subtle;
  var te = new TextEncoder(), td = new TextDecoder();

  function b64u(bytes) {
    var s = '', b = new Uint8Array(bytes);
    for (var i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
    return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function unb64u(s) {
    s = s.replace(/-/g, '+').replace(/_/g, '/');
    while (s.length % 4) s += '=';
    var bin = atob(s), out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }
  function cat() {
    var n = 0, i, parts = arguments;
    for (i = 0; i < parts.length; i++) n += parts[i].length;
    var out = new Uint8Array(n), o = 0;
    for (i = 0; i < parts.length; i++) { out.set(parts[i], o); o += parts[i].length; }
    return out;
  }
  function hex(b) { return Array.prototype.map.call(new Uint8Array(b), function (x) { return ('0' + x.toString(16)).slice(-2); }).join(''); }
  function eq(a, b) { if (a.length !== b.length) return false; var d = 0; for (var i = 0; i < a.length; i++) d |= a[i] ^ b[i]; return d === 0; }

  function hmacKey(raw, extractable) {
    return subtle.importKey('raw', raw, { name: 'HMAC', hash: 'SHA-256' }, !!extractable, ['sign']);
  }
  async function sign(key, data) { return new Uint8Array(await subtle.sign('HMAC', key, data)); }

  // Keys from the pairing secret. The secret's bytes are used once here and dropped.
  async function keysFrom(secretBytes) {
    var root_ = await hmacKey(secretBytes, false);
    async function kdf(label) { return sign(root_, te.encode('pocket1:' + label)); }
    var k = { enc: {}, mac: {} };
    k.enc.p2b = await hmacKey(await kdf('enc:p2b'));
    k.enc.b2p = await hmacKey(await kdf('enc:b2p'));
    k.mac.p2b = await hmacKey(await kdf('mac:p2b'));
    k.mac.b2p = await hmacKey(await kdf('mac:b2p'));
    k.toBox = hex((await kdf('mbox:to-box')).slice(0, 16));
    k.toPhone = hex((await kdf('mbox:to-phone')).slice(0, 16));
    k.pinSalt = (await kdf('pin-salt')).slice(0, 16);
    return k;
  }

  async function stream(key, nonce, n) {
    var out = new Uint8Array(Math.ceil(n / 32) * 32);
    for (var i = 0; i * 32 < n; i++) {
      var ctr = new Uint8Array([(i >>> 24) & 255, (i >>> 16) & 255, (i >>> 8) & 255, i & 255]);
      out.set(await sign(key, cat(nonce, ctr)), i * 32);
    }
    return out.subarray(0, n);
  }
  function pad(b, block) {
    block = block || 256;
    var n = b.length + 1; n += (block - n % block) % block;
    var out = new Uint8Array(n); out.set(b); out[b.length] = 0x80; return out;
  }
  function unpad(b) {
    var i = b.length - 1;
    while (i >= 0 && b[i] === 0) i--;
    if (i < 0 || b[i] !== 0x80) throw new Error('bad padding');
    return b.subarray(0, i);
  }
  function label(dir) { return te.encode('pocket-seal-1|' + dir + '|'); }

  async function seal(k, dir, obj, nonce, block) {
    var p = pad(te.encode(JSON.stringify(obj)), block);
    var n = nonce || (root.crypto || globalThis.crypto).getRandomValues(new Uint8Array(16));
    var ks = await stream(k.enc[dir], n, p.length), c = new Uint8Array(p.length);
    for (var i = 0; i < p.length; i++) c[i] = p[i] ^ ks[i];
    var t = await sign(k.mac[dir], cat(label(dir), n, c));
    return { v: 1, n: b64u(n), c: b64u(c), t: b64u(t) };
  }
  async function open(k, dir, env) {
    if (!env || env.v !== 1) throw new Error('not a pocket envelope');
    var n = unb64u(env.n), c = unb64u(env.c), t = unb64u(env.t);
    var want = await sign(k.mac[dir], cat(label(dir), n, c));
    if (n.length !== 16 || !eq(want, t)) throw new Error('seal broken');
    var ks = await stream(k.enc[dir], n, c.length), p = new Uint8Array(c.length);
    for (var i = 0; i < c.length; i++) p[i] = c[i] ^ ks[i];
    return JSON.parse(td.decode(unpad(p)));
  }

  // The PIN becomes a key on the phone (PBKDF2); the PC gets that key once, sealed, at pairing.
  async function pinKeyBytes(k, pin, rounds) {
    var base = await subtle.importKey('raw', te.encode(String(pin)), 'PBKDF2', false, ['deriveBits']);
    return new Uint8Array(await subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: k.pinSalt, iterations: rounds || 150000 }, base, 256));
  }
  async function pinProof(pinKey, seq, verb) {
    return hex(await sign(await hmacKey(pinKey), te.encode('pin|' + seq + '|' + verb)));
  }
  async function confirmCode(k, helloEnv) {
    var d = await sign(k.mac.p2b, cat(te.encode('confirm|'), te.encode(helloEnv.t)));
    var v = ((d[0] << 24) >>> 0) + (d[1] << 16) + (d[2] << 8) + d[3];
    return ('000000' + (v % 1000000)).slice(-6);
  }

  root.PocketSeal = { b64u: b64u, unb64u: unb64u, keysFrom: keysFrom, seal: seal, open: open,
    pinKeyBytes: pinKeyBytes, pinProof: pinProof, confirmCode: confirmCode, hex: hex };
})(typeof window !== 'undefined' ? window : globalThis);
