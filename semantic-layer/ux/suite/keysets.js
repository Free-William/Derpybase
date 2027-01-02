/* Key flags across the star (the complete layer's tall filter beside the star, spec section 19 "the hybrid").
   A key flag is a set of keys (countries, members) picked on any table of a source: most often the tall side, where any
   fact about a key is a row, so a filter needs no new column. Applied, it semi-joins onto every table of the source
   that carries the same key: ['key', field, id, [keys...], label] in st.filters (filters.js reads it), so the yearly
   numbers, the stays or the network keep only those keys and nothing fans out.
   Rows: rows/keysets-<pack>.csv (id, source, label, from, key, where, about). where is "field op value" joined by ";",
   op one of = != >= <= > < ~ (contains). A person's own flags (made from whatever is filtered on a table) are kept in
   this browser as proposed rows, never written into the pack. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, R = S.R, st = A.st, h = A.h;
  var MINE = 'suite.keysets.mine';
  function mine() { try { return JSON.parse(localStorage.getItem(MINE) || '[]'); } catch (e) { return []; } }
  function saveMine(list) { try { localStorage.setItem(MINE, JSON.stringify(list.slice(-40))); } catch (e) { } }
  function srcOf(ds) { return (R.sources || []).filter(function (s) { return String(s.tables).split('|').map(function (t) { return t.replace(/^dataset:/, ''); }).indexOf(ds) >= 0; })[0]; }
  function srcId(s) { return s ? String(s.id).replace(/^source:/, '') : ''; }
  function all() { return (R.keysets || []).map(function (k) { return Object.assign({ origin: 'supplied' }, k); }).concat(mine()); }
  function forSource(ds) { var s = srcId(srcOf(ds)); return s ? all().filter(function (k) { return k.source === s; }) : []; }
  var OPS = ['>=', '<=', '!=', '=', '>', '<', '~'];
  function parse(where) {
    return String(where || '').split(';').map(function (t) { return t.trim(); }).filter(Boolean).map(function (t) {
      for (var i = 0; i < OPS.length; i++) { var j = t.indexOf(OPS[i]); if (j > 0) return { f: t.slice(0, j).trim(), op: OPS[i], v: t.slice(j + OPS[i].length).trim() }; }
      return { f: t, op: '!=', v: '' };
    });
  }
  function test(c, x) {
    if (x == null) x = '';
    var n = Number(c.v), num = c.v !== '' && isFinite(n) && typeof x === 'number';
    if (c.op === '=') return num ? x === n : String(x) === c.v;
    if (c.op === '!=') return num ? x !== n : String(x) !== c.v;
    if (c.op === '~') return String(x).toLowerCase().indexOf(c.v.toLowerCase()) >= 0;
    if (x === '') return false;
    var a = typeof x === 'number' ? x : Number(x), b = isFinite(n) ? n : c.v; if (!isFinite(a)) { a = String(x); b = c.v; }
    return c.op === '>=' ? a >= b : c.op === '<=' ? a <= b : c.op === '>' ? a > b : a < b;
  }
  /* the keys a flag picks, worked out from its own table (loaded on demand); a person's flag carries its keys */
  function keysOf(k) {
    if (k.keys) return Promise.resolve(k.keys);
    return S.load(k.from, { only: true }).then(function () {
      var cs = parse(k.where), seen = {}, out = [];
      (S.D[k.from] || []).forEach(function (r) { if (cs.every(function (c) { return test(c, r[c.f]); })) { var v = r[k.key]; if (v != null && v !== '' && !seen[v]) { seen[v] = 1; out.push(v); } } });
      return out;
    });
  }
  function plural(w, n) { return n === 1 ? w : /[^aeiou]y$/.test(w) ? w.slice(0, -1) + 'ies' : w + 's'; }
  function onNow(k) { return (st.filters || []).some(function (f) { return f[0] === 'key' && f[2] === k.id; }); }
  function reaches(k, ds) { return !!S.fieldOf(ds, k.key); }
  function apply(k, say) {
    var ds0 = st.ds;
    keysOf(k).then(function (keys) {
      if (st.ds !== ds0 && !reaches(k, st.ds)) return;   /* the person moved to a table this flag can't reach while its keys loaded (Codex, PR 102) */
      A.push();
      st.filters = (st.filters || []).filter(function (f) { return !(f[0] === 'key' && f[2] === k.id); });
      st.filters.push(['key', k.key, k.id, keys, k.label]);
      A.paint(say || ('Key flag on: ' + k.label + ' (' + keys.length + ')'));
      if (window.FEEL) try { FEEL.play('snap'); } catch (e) { }
    });
  }
  function drop(k) { A.push(); st.filters = st.filters.filter(function (f) { return !(f[0] === 'key' && f[2] === k.id); }); A.paint('Key flag off: ' + k.label); }
  /* a person's own flag: the keys left on this table after its filters, saved as a proposed row */
  function makeFromHere() {
    var s = srcOf(st.ds), key = (forSource(st.ds)[0] || {}).key; if (!s || !key || !S.fieldOf(st.ds, key)) return;
    var outs = st.filters || [], shown = A.last && A.last();
    var rows = shown && shown.rows ? shown.rows : S.D[st.ds];   /* exactly the rows the view draws: every filter, key flags included, in the view's own order (Antigravity PR102-AG-02) */
    var keys = S.kit.uniq(rows.map(function (r) { return r[key]; })).filter(function (v) { return v != null && v !== ''; });
    var lab = outs.filter(function (f) { return f && f[0] !== 'rid'; }).map(function (f) { return f[0] === 'key' ? f[4] : window.SUITE_FILTERS ? SUITE_FILTERS.label(f) : String(f); }).join('; ') || 'Everything on ' + S.byId('datasets', st.ds).title;
    var k = { id: 'mine-' + Date.now().toString(36), source: srcId(s), label: lab, from: st.ds, key: key, where: '', about: 'Made by you from ' + S.byId('datasets', st.ds).title + '; kept in this browser as a proposed flag', origin: 'proposed', keys: keys };
    saveMine(mine().concat([k])); apply(k, 'Saved your flag: ' + keys.length + ' ' + plural(key, keys.length) + ' (' + lab + ')');
  }
  /* the block in the Fields pane: every flag of this source as a card with its share of keys as a little bar */
  var counts = {};
  function card(box, k, total) {
    var on = onNow(k), ok = reaches(k, st.ds), b = h('button', 'kscard' + (on ? ' on' : '') + (ok ? '' : ' off') + (k.origin === 'proposed' ? ' mine' : ''), null, box);
    b.type = 'button'; if (!ok) { b.disabled = true; b.setAttribute('aria-disabled', 'true'); }
    var top = h('span', 'kstop', null, b); h('span', 'ksdot', on ? '●' : '○', top); h('b', null, k.label, top);
    var bar = h('span', 'ksbar', null, b), fill = h('i', null, null, bar), n = h('small', 'ksn', '…', b);
    var from = S.byId('datasets', k.from); h('small', 'ksfrom', 'from ' + (from ? from.title.replace(/^[^:]+:\s*/, '') : k.from) + (k.origin === 'proposed' ? ' · yours, proposed' : ''), b);
    b.title = (k.about || '') + (k.where ? '\nRule: ' + k.where : '') + (ok ? '' : '\nThis table has no ' + k.key + ' field, so the flag does not reach it');
    var show = function (c) { n.textContent = c + ' of ' + total + ' ' + plural(k.key, total); fill.style.width = Math.max(2, Math.round(100 * c / Math.max(1, total))) + '%'; };
    if (counts[k.id] != null) show(counts[k.id]); else keysOf(k).then(function (ks) { counts[k.id] = ks.length; show(ks.length); });
    b.onclick = function () { if (!ok) return; if (on) drop(k); else apply(k); };
  }
  var fromLink = (function () { try { return new URLSearchParams(location.search).get('flag'); } catch (e) { return null; } })();
  function afterPaint() {
    if (fromLink) { var lk = all().filter(function (k) { return k.id === fromLink; })[0]; fromLink = null; if (lk && reaches(lk, st.ds) && !onNow(lk)) apply(lk); }   /* gallery links carry ?flag=<id> */
    var fl = document.querySelector('#pane-fields'); if (!fl) return;
    var old = fl.querySelector('.keysets'); if (old) old.remove();
    var list = forSource(st.ds); if (!list.length) return;
    var key = list[0].key, keyTable = (srcOf(st.ds).tables.split('|').map(function (t) { return t.replace(/^dataset:/, ''); }).filter(function (t) { return (R.grains || []).some(function (g) { return g.dataset === t && g.grain_kind === 'one'; }); })[0]);   /* the key's own table: the one-row-per-key grain in rows/grains.csv */
    var box = h('section', 'keysets', null, null); fl.insertBefore(box, fl.children[2] || null);
    var head = h('div', 'kshead', null, box); h('span', 'kst', 'Key flags', head); h('small', null, 'tall facts filter the whole star by ' + key, head);
    var total = keyTable && S.isLoaded(keyTable) ? S.D[keyTable].length : (S.byId('datasets', keyTable) || {}).n || 0;
    list.forEach(function (k) { card(box, k, +total); });
    if (S.fieldOf(st.ds, key)) { var mk = h('button', 'ksmake', '+ Flag the ' + plural(key, 2) + ' left here', box); mk.type = 'button'; mk.title = 'Save the ' + plural(key, 2) + ' this table keeps after its filters as your own key flag, then use it on any table of this source'; mk.onclick = makeFromHere; }
  }
  window.SUITE_KEYSETS = { afterPaint: afterPaint, all: all, forSource: forSource, keysOf: keysOf, apply: apply, parse: parse, test: test };
})();
