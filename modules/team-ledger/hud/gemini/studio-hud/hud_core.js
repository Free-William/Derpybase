// SPDX-License-Identifier: Apache-2.0
// DERPYBase Studio HUD Core: row-driven looks, tokens, persisted preferences, SVG/DOM helpers, procedural avatars.
(function (root) {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  var StudioHud = root.StudioHud = root.StudioHud || {};

  var store = {
    get: function (k) { try { return root.localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { root.localStorage.setItem(k, v); } catch (e) {} }
  };

  function rows() {
    return root.STUDIO_HUD_ROWS || { looks: [], tokens: [], components: [], sound_packs: [], cues: [], gamer_check: [] };
  }

  function looksList() { return rows().looks || []; }
  function lookById(id) {
    var ls = looksList();
    for (var i = 0; i < ls.length; i++) if (ls[i].look === id) return ls[i];
    return ls[0] || null;
  }

  function tokensFor(lookId) {
    var out = {};
    (rows().tokens || []).forEach(function (r) {
      if (r.look === lookId) out[r.var] = r.value;
    });
    return out;
  }

  function applyLookTokens(lookId, targetEl) {
    var el = targetEl || document.documentElement;
    var tok = tokensFor(lookId);
    Object.keys(tok).forEach(function (k) {
      el.style.setProperty('--' + k, tok[k]);
    });
    if (document.body) {
      document.body.setAttribute('data-hud-look', lookId);
      document.body.setAttribute('data-feel-look', lookId);
    }
    return tok;
  }

  function el(tag, attrs, kids) {
    var n = tag.indexOf('svg:') === 0
      ? document.createElementNS(NS, tag.slice(4))
      : document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        if (attrs[k] === undefined || attrs[k] === null) return;
        if (k === 'text') n.textContent = attrs[k];
        else if (k === 'className') n.setAttribute('class', attrs[k]);
        else n.setAttribute(k, String(attrs[k]));
      });
    }
    if (kids) {
      kids.forEach(function (c) {
        if (!c) return;
        if (typeof c === 'string') n.appendChild(document.createTextNode(c));
        else n.appendChild(c);
      });
    }
    return n;
  }

  function hexToRgb01(hex) {
    var s = String(hex || '#5ef2e6').replace('#', '').trim();
    if (s.length === 3) s = s[0] + s[0] + s[1] + s[1] + s[2] + s[2];
    var v = parseInt(s, 16);
    if (isNaN(v)) return [0.37, 0.95, 0.9];
    return [((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255];
  }

  function fmtNum(n) {
    n = +n || 0;
    if (n >= 1e9) return (n / 1e9).toFixed(1) + 'G';
    if (n >= 1e6) return (n / 1e6).toFixed(1) + 'M';
    if (n >= 1e3) return (n / 1e3).toFixed(1) + 'k';
    return String(Math.round(n * 10) / 10);
  }

  function fmtHours(sec) {
    return ((+sec || 0) / 3600).toFixed(1) + ' h';
  }

  // Deterministic procedural geometric emblem/avatar SVG for any member/entity id
  function avatarSvg(id, color, lookId) {
    var h = 2166136261;
    var s = String(id || 'entity');
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    var sides = id === 'claude' ? 6 : id === 'chatgpt' ? 8 : id === 'gemini' ? 4 : (5 + (Math.abs(h) % 4));
    var cx = 12, cy = 12, r = 9.2;
    var pts = [];
    for (var k = 0; k < sides; k++) {
      var a = -Math.PI / 2 + (2 * Math.PI * k) / sides + (id === 'gemini' ? Math.PI / 4 : 0);
      pts.push((cx + r * Math.cos(a)).toFixed(2) + ',' + (cy + r * Math.sin(a)).toFixed(2));
    }
    var inner = [];
    var r2 = 4.6;
    for (var j = 0; j < sides; j++) {
      var a2 = -Math.PI / 2 + (2 * Math.PI * (j + 0.5)) / sides;
      inner.push((cx + r2 * Math.cos(a2)).toFixed(2) + ',' + (cy + r2 * Math.sin(a2)).toFixed(2));
    }
    var svg = el('svg:svg', { viewBox: '0 0 24 24', className: 'hud-avatar', 'aria-hidden': 'true' });
    svg.appendChild(el('svg:polygon', {
      points: pts.join(' '),
      fill: 'none',
      stroke: color || 'var(--f-accent)',
      'stroke-width': lookId === 'kinetic-prism' ? '2' : '1.5'
    }));
    svg.appendChild(el('svg:polygon', {
      points: inner.join(' '),
      fill: color || 'var(--f-accent)',
      'fill-opacity': '0.28',
      stroke: color || 'var(--f-accent)',
      'stroke-width': '1'
    }));
    svg.appendChild(el('svg:circle', { cx: cx, cy: cy, r: 1.9, fill: color || 'var(--f-accent)' }));
    return svg;
  }

  function osReducedMotion() {
    try { return !!(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches); }
    catch (e) { return false; }
  }

  function readQuery() {
    try { return new URLSearchParams(root.location.search); }
    catch (e) { return new URLSearchParams(''); }
  }

  function initialPrefs() {
    var qs = readQuery();
    var qLook = qs.get('look');
    var savedLook = store.get('derpy-hud-look');
    var look = (qLook && lookById(qLook) && lookById(qLook).look === qLook)
      ? qLook
      : (savedLook && lookById(savedLook) && lookById(savedLook).look === savedLook)
        ? savedLook
        : (looksList()[0] ? looksList()[0].look : 'tactical-vector');

    var qNoGpu = qs.get('nogpu') === '1' || qs.get('fallback') === '1';
    var qReduced = qs.get('reduced') === '1' || qs.get('calm') === '1';
    var qFolded = qs.get('folded') === '1';

    return {
      look: look,
      sound: store.get('derpy-hud-sound') === 'on', // muted by default
      captions: store.get('derpy-hud-captions') !== 'off',
      volume: (function (v) { var n = parseFloat(v); return isNaN(n) ? 0.12 : Math.max(0.02, Math.min(0.4, n)); })(store.get('derpy-hud-volume')),
      lessMotion: qReduced || store.get('derpy-hud-motion') === 'less',
      forceFallback: qNoGpu || store.get('derpy-hud-fallback') === 'on',
      drawerFolded: qFolded || store.get('derpy-hud-drawer') === 'folded'
    };
  }

  StudioHud.Core = {
    NS: NS,
    store: store,
    rows: rows,
    looksList: looksList,
    lookById: lookById,
    tokensFor: tokensFor,
    applyLookTokens: applyLookTokens,
    el: el,
    hexToRgb01: hexToRgb01,
    fmtNum: fmtNum,
    fmtHours: fmtHours,
    avatarSvg: avatarSvg,
    osReducedMotion: osReducedMotion,
    initialPrefs: initialPrefs
  };
})(window);
