/* One object concept (objects-spec fork). Every object of the suite is an entity with rows of one shape,
   [entity, attr, value, origin/approval], as the kernel holds them (rows.js SUITE_OBJECTS, written by build.py after
   the kernel's gate). An attribute declared by a rel: object is a relationship: its value is another object (C5).
   A kind is an object too (kind:calc); its isa rows name its parents; a behaviour's on rows name kinds, so every
   object gets its kind's behaviours and its parents' (spec 2, standing rules and scoped overrides).

   The tables the rest of the suite reads (SUITE_ROWS.calcs, .fields, .behaviors, .holders, ...) are spin-offs drawn
   here from spinoff: objects (C4), so no per-feature file is kept. The same spin-off read backwards turns a wide row
   into object rows: that is how a person's own calculations, sets and groups are stored (semantic.js put/model).
   Page state (the view, sheets, dashboards, lines on the view, the board) is made into object rows live (ofState),
   and back (toState), so it can be read like everything else. Load after rows.js, before everything else. */
(function () {
  'use strict';
  var T0 = Date.now(), DRAWN = {}, SRC = window.SUITE_OBJECTS || { rows: [], codes: {} }, R = window.SUITE_ROWS = window.SUITE_ROWS || {};
  var CODES = SRC.codes || {};

  function Index(rows, base) {   /* base: another index whose relationship kinds this one uses (a person's rows use the pack's) */
    var by = Object.create(null), order = [], rel = base ? base.rel : Object.create(null), ins = Object.create(null), refsIn = Object.create(null);   /* no inherited keys: an object called constructor is not there (Codex DERPY 12-17) */
    rows.forEach(function (r) { if (!by[r[0]]) { by[r[0]] = []; order.push(r[0]); } by[r[0]].push(r); });
    if (!base) order.forEach(function (e) { if (e.indexOf('rel:') === 0) rel[e.slice(4)] = one(e, 'many') === '1'; });
    rows.forEach(function (r) { if (r[1] in rel) { (refsIn[r[2]] = refsIn[r[2]] || []).push([r[0], r[1]]); if (r[1] === 'in') (ins[r[2]] = ins[r[2]] || []).push(r[0]); } });
    function one(e, a) { var rs = by[e] || []; for (var i = 0; i < rs.length; i++) if (rs[i][1] === a) return rs[i][2]; return ''; }
    function all(e, a) { return (by[e] || []).filter(function (r) { return r[1] === a; }).map(function (r) { return r[2]; }); }
    /* named connections (Codex PR 404's follow, kept as rows): every rel: object names its backward reading in an
       inverse row, so 'contains', 'read_by', 'sheets' are walked the same way as 'in', 'reads', 'of_dataset' */
    var inv = base ? base.inv : Object.create(null);
    if (!base) order.forEach(function (e) { if (e.indexOf('rel:') === 0) { var n = one(e, 'inverse'); if (n) (inv[n] = inv[n] || []).push(e.slice(4)); } });
    function follow(e, name) {
      if (name in rel) return all(e, name);
      var out = [];
      (inv[name] || []).forEach(function (r) { (refsIn[e] || []).forEach(function (x) { if (x[1] === r && out.indexOf(x[0]) < 0) out.push(x[0]); }); });
      return out;
    }
    function names(e) {   /* the connections this object has, forward and backward, with how many each */
      var o = Object.create(null);
      (by[e] || []).forEach(function (r) { if (r[1] in rel) o[r[1]] = (o[r[1]] || 0) + 1; });
      Object.keys(inv).forEach(function (n) { var hit = follow(e, n); if (hit.length) o[n] = hit.length; });
      return o;
    }
    return { rows: rows, by: by, order: order, rel: rel, inv: inv, one: one, all: all, follow: follow, names: names,
      contents: function (e) { return ins[e] || []; }, refsIn: function (e) { return refsIn[e] || []; } };
  }
  var X = Index(SRC.rows);
  function kindOf(e) { return 'kind:' + e.split(':')[0]; }
  function originOf(r) { var c = typeof r[3] === 'string' && Object.prototype.hasOwnProperty.call(CODES, r[3]) && CODES[r[3]]; return c ? { origin: c[0], approval: c[1] } : { origin: typeof r[3] === 'string' && Object.prototype.hasOwnProperty.call({ observed: 1, inferred: 1, inherited: 1 }, r[3]) ? r[3] : 'supplied', approval: 'approved' }; }   /* a literal origin is kept (Codex DERPY 12-17 r3) */
  /* the gate a person's own rows cross before they are kept (the same rules as objects_lib.gate, C3 and C5): every object's
     kind is declared, every attribute is a term or a relationship, and a relationship points at an object that exists
     (shipped, already the person's, or made in the same edit). Returns the reasons, none when the rows may be kept. */
  /* Since the 12-17 break-it round (Antigravity AG2-01, Codex DERPY and Codex BEAST B157-01) it also checks what
     objects_lib.gate checks: a malformed row is a reason, never a crash; the name after kind: is filled; values are text; the
     origin is one of the spec's; a relationship has a target of the kind its rel: object names; a one-value relationship
     (one container) and a one-value word hold one value across the edit AND the rows already kept; no containment loop and
     no isa cycle, counting what ships. What ships may be overridden: a person's row for a shipped object replaces it. */
  var ORIGINS = { observed: 1, inferred: 1, inherited: 1, supplied: 1 };
  function own(o, k) { return typeof k === 'string' && Object.prototype.hasOwnProperty.call(o, k); }   /* "constructor" or "toString" is never an object or an origin (Codex DERPY, Codex BEAST B158-03) */
  var SEED = { meaning: 1, type: 1, unit: 1, allowed: 1, blank_meaning: 1, owner: 1, grain: 1, period_anchor: 1 };   /* the kernel's own dictionary words: a term: object may carry them (Antigravity AG3-04) */
  /* known: rows that only say what exists (a person's other tables: a bin on their own calc, AG3-02); never counted for one value */
  function gate(rows, have, known) {
    var made = Object.create(null), bad = [], all = [], seen = [], facts = Object.create(null);
    function no(w) { if (bad.indexOf(w) < 0) bad.push(w); }
    function good(r) { return Array.isArray(r) && r.length >= 3 && typeof r[0] === 'string' && typeof r[1] === 'string' && typeof r[2] === 'string' && (r[3] == null || typeof r[3] === 'string'); }   /* a non-text origin is a malformed row, not a crash (Codex BEAST B159-02) */
    rows = Array.isArray(rows) ? rows : []; have = Array.isArray(have) ? have : [];
    rows.forEach(function (r) { if (good(r)) { made[r[0]] = 1; all.push(r); seen.push(r); } });
    have.forEach(function (r) { if (good(r)) { made[r[0]] = 1; if (seen.indexOf(r) < 0) { all.push(r); facts[r[0] + '\u0001' + r[1] + '\u0001' + r[2]] = 1; } } });   /* a fact already kept, written again, is a repeat (AG3-03c) */
    (Array.isArray(known) ? known : []).forEach(function (r) { if (good(r)) made[r[0]] = 1; });
    rows.forEach(function (r, i) {
      if (!good(r)) { no('row ' + (i + 1) + ' is not [entity, attribute, value, origin] in text'); return; }
      var e = r[0], a = r[1], v = r[2], o = r[3], c = e.indexOf(':'), why = null;
      var f = e + '\u0001' + a + '\u0001' + v;
      if (c < 1 || c === e.length - 1) why = '"' + e + '" is not an object id (kind:name)';
      else if (f in facts) why = e + ' ' + a + ' ' + v + ': the same fact is written twice';   /* as objects_lib.gate (Codex BEAST B158-02, Codex DERPY) */
      else if (!own(X.by, kindOf(e))) why = e + ': its kind ' + kindOf(e) + ' is not declared';
      else if (!own(X.by, 'term:' + a) && !own(X.by, 'rel:' + a) && !(e.indexOf('term:') === 0 && own(SEED, a))) why = e + ': "' + a + '" is neither a term nor a relationship';
      else if (o != null && o !== '' && !own(ORIGINS, o) && !own(CODES, o)) why = e + ' ' + a + ': origin "' + o + '" is not observed, inferred, inherited or supplied';
      else if (a === 'isa' && e.indexOf('kind:') !== 0) why = e + ' isa ' + v + ': isa only connects kind: objects';   /* as objects_lib (Codex DERPY, AG3-03a) */
      else if (own(X.rel, a) && !v) why = e + ' ' + a + ': a relationship needs an object to point at';
      else if (own(X.rel, a) && !own(X.by, v) && !made[v]) why = e + ' ' + a + ' ' + v + ': nothing called ' + v + ' exists';
      else if (own(X.rel, a)) { var want = X.one('rel:' + a, 'target'), k = kindOf(v);
        if (want && want !== '*' && k !== 'kind:' + want && ancestors(k).indexOf('kind:' + want) < 0) why = e + ' ' + a + ' ' + v + ': ' + a + ' takes a ' + want + ', not a ' + k.slice(5); }
      facts[f] = 1; if (why) no(why);
    });
    /* one value: a one-value word, or a relationship whose rel: says nothing about many, across this edit and what is kept */
    var one = Object.create(null), mine = Object.create(null); rows.forEach(function (r) { if (good(r)) mine[r[0]] = 1; });
    all.forEach(function (r) { var a = r[1]; if (!mine[r[0]]) return;
      var single = own(X.rel, a) ? !X.rel[a] : ((own(X.by, 'term:' + a) && X.one('term:' + a, 'many') !== '1') || (r[0].indexOf('term:') === 0 && own(SEED, a))); if (!single) return;
      var k = r[0] + '\u0001' + a;
      if (k in one && one[k] !== r[2]) no(r[0] + ': two values for ' + a + ' (' + one[k] + ', ' + r[2] + ')' + (a === 'in' ? ': one container only' : '')); else if (!(k in one)) one[k] = r[2]; });
    /* containment is a tree and isa has no cycles, counting the shipped objects these rows sit in */
    /* every parent, not the first: isa may repeat, so a cycle can run through a second parent (Codex BEAST B158-01, Codex DERPY) */
    /* an edit that touches a shipped object but names no parent keeps its shipped parents (Antigravity AG3-01, Codex DERPY 5) */
    function up(e, a) { var ps = all.filter(function (r) { return r[0] === e && r[1] === a; }).map(function (r) { return r[2]; });
      if (a === 'isa') X.all(e, a).forEach(function (p) { if (ps.indexOf(p) < 0) ps.push(p); });   /* isa repeats: a new parent adds to the shipped ones (Antigravity AG4-02a) */
      return ps.length ? ps : X.all(e, a); }
    /* isa: a cycle anywhere above an edited kind, found by a depth-first walk that tells a cycle from a diamond (AG4-02b) */
    function isaCycle(e) { var state = Object.create(null), hit = null;
      (function walk(k) { if (hit) return; state[k] = 1; up(k, 'isa').forEach(function (p) { if (hit) return; if (state[p] === 1) hit = p; else if (!state[p]) walk(p); }); state[k] = 2; })(e);
      return hit; }
    Object.keys(mine).forEach(function (e) { var cy = isaCycle(e); if (cy) no(e + ': isa cycle' + (cy !== e ? ' above it (' + cy + ')' : '')); });
    Object.keys(mine).forEach(function (e) { ['in'].forEach(function (a) {
      var todo = up(e, a).slice(), seenUp = Object.create(null);
      while (todo.length) { var p = todo.shift(); if (p === e) { no(e + ': ' + (a === 'in' ? 'containment loop (it would sit inside itself)' : 'isa cycle')); break; }
        if (seenUp[p]) { if (a === 'in') { no(e + ': containment loop above it (' + p + ')'); break; } continue; }   /* one container: meeting one twice is a loop (AG3-03b) */ seenUp[p] = 1; todo = todo.concat(up(p, a)); } }); });
    return bad;
  }
  function parents(k) { return X.all(k, 'isa'); }
  function ancestors(k, seen) { seen = seen || []; parents(k).forEach(function (p) { if (seen.indexOf(p) < 0) { seen.push(p); ancestors(p, seen); } }); return seen; }
  function children(k) { return X.order.filter(function (e) { return e.indexOf('kind:') === 0 && parents(e).indexOf(k) >= 0; }); }
  function container(e, I) { return (I || X).one(e, 'in'); }
  function chain(e, I) { var out = [], c = container(e, I); while (c && out.indexOf(c) < 0) { out.push(c); c = container(c, I); } return out; }

  /* ---- templates and spin-offs: the same rows as objects_lib.py, read both ways ---- */
  function reEsc(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
  var RX = {};
  function tplRx(t) {
    if (RX[t]) return RX[t];
    var names = [], parts = [], i = 0, toks = [], re = /\{([^}]*)\}|^\*/g, m;
    while ((m = re.exec(t))) toks.push(m);
    toks.forEach(function (m, j) {
      parts.push(reEsc(t.slice(i, m.index)));
      if (m[0] === '*') parts.push('[^:]+'); else { names.push(m[1]); parts.push(j === toks.length - 1 ? '(.*)' : '([^/]*)'); }
      i = m.index + m[0].length;
    });
    parts.push(reEsc(t.slice(i)));
    return (RX[t] = { rx: new RegExp('^' + parts.join('') + '$'), names: names });
  }
  function parse(t, e) { var x = tplRx(t), m = x.rx.exec(e); if (!m) return null; var o = {}; x.names.forEach(function (n, i) { o[n] = m[i + 1]; }); return o; }
  function fill(t, v) { return t.replace(/\{([^}]*)\}/g, function (_, n) { return v[n] == null ? '' : String(v[n]); }); }
  function cols(spec) {
    return (spec ? spec.split('|') : []).map(function (c) {
      var i = c.indexOf('='), name = i < 0 ? c : c.slice(0, i), src = i < 0 ? '' : c.slice(i + 1), d = { col: name, parent: false, first: false, idVar: false, ref: null, attr: name };
      if (src) {
        if (src[0] === '^') { d.parent = true; src = src.slice(1); }
        if (/!first$/.test(src)) { d.first = true; src = src.slice(0, -6); }
        if (/!id$/.test(src)) { d.idVar = true; src = src.slice(0, -3); }
        if (src[0] === '>') { var j = src.indexOf('='); d.attr = j < 0 ? src.slice(1) : src.slice(1, j); d.ref = j < 0 ? '*' : src.slice(j + 1); } else d.attr = src;
      }
      return d;
    });
  }
  var FIELDLIKE = ['field', 'calc', 'set', 'bin', 'group', 'param'];
  function resolver(I) { return function (ds, name) { for (var i = 0; i < FIELDLIKE.length; i++) { var e = FIELDLIKE[i] + ':' + ds + '/' + name; if (I.by[e]) return e; } return 'field:' + ds + '/' + name; }; }
  function Spinoff(e) {
    var self = { id: e, name: e.slice(8), tpl: X.one(e, 'id'), inTpl: X.one(e, 'in_tpl'), each: X.one(e, 'each_id'), pairs: X.one(e, 'pairs'), cols: cols(X.one(e, 'columns')),
      only: X.one(e, 'only_with').split('|').filter(Boolean), kinds: X.one(e, 'kinds').split('|').filter(Boolean).map(function (k) { return 'kind:' + k; }),
      ordered: X.one(e, 'ordered') !== '0', numbers: X.one(e, 'numbers').split('|').filter(Boolean) };
    var vars = {}; (self.tpl + self.each).replace(/\{([^}]*)\}/g, function (_, n) { vars[n] = 1; });
    function isVar(d) { return vars[d.col] && d.attr === d.col && !d.ref && !d.parent; }
    function keyOf(t, tpl, ctx) { var p = parse(fill(tpl.replace('{}', '\u0000'), ctx).replace('\u0000', '{key}'), t); return p && 'key' in p ? p.key : t.split(':').slice(1).join(':').split('/').pop(); }
    function matches(I, e) { if (!parse(self.tpl, e)) return false; if (self.kinds.length && self.kinds.indexOf(kindOf(e)) < 0) return false; return !self.only.length || self.only.some(function (a) { return I.one(e, a); }); }
    function row(I, e, child, vals, first, pair) {
      var o = {}, pi = 0;
      self.cols.forEach(function (d) {
        var src = d.parent || !child ? e : child, v;
        if (isVar(d) || d.idVar) v = vals[d.col] || '';
        else if (d.first && !first) v = '';
        else if (pair && d.ref && d.attr === self.pairs) v = pi < pair.length ? keyOf(pair[pi++], d.ref, vals) : '';
        else if (d.ref) v = I.all(src, d.attr).map(function (t) { return keyOf(t, d.ref, vals); }).join('|');
        else v = I.one(src, d.attr);
        o[d.col] = self.numbers.indexOf(d.col) >= 0 && v !== '' ? +v : v;
      });
      return o;
    }
    var fieldValue = self.inTpl === '*:{dataset}/{field}' && self.tpl.endsWith('/{value}');
    self.matches = matches;
    self.project = function (I, only) {
      var out = [];
      (only || I.order).forEach(function (e) {
        if (!matches(I, e)) return;
        var base = parse(self.tpl, e);
        if (fieldValue) {
          /* The container preserves the field boundary even in legacy unescaped ids. */
          var parent = parse(self.inTpl, container(e, I));
          if (parent) {
            var prefix = fill(self.tpl, parent);
            if (!e.startsWith(prefix)) prefix = self.entity(parent);
            if (e.startsWith(prefix)) base = Object.assign(parent, { value: e.slice(prefix.length) });
          }
        }
        if (self.each) {
          I.contents(e).filter(function (c) { return parse(self.each, c); }).forEach(function (c, i) {
            var r = row(I, e, c, Object.assign({}, base, parse(self.each, c)), i === 0); Object.defineProperty(r, '_e', { value: e }); out.push(r);
          });
        } else if (self.pairs) {
          var xs = I.all(e, self.pairs);
          for (var i = 0; i + 1 < xs.length; i++) {
            var r = row(I, e, null, base, i === 0, [xs[i], xs[i + 1]]); Object.defineProperty(r, '_e', { value: e }); out.push(r);
          }
        } else { var r = row(I, e, null, base, true); Object.defineProperty(r, '_e', { value: e }); out.push(r); }
      });
      return out;
    };
    self.entity = function (w, res) {
      if (fieldValue) w = Object.assign({}, w, { field: String(w.field == null ? '' : w.field).replace(/%/g, '%25').replace(/\//g, '%2F') });
      if (self.tpl.indexOf('*:') === 0) { var p = fill(self.tpl.slice(2), w).split('/'); return res(p[0], p.slice(1).join('/')); }
      return fill(self.tpl, w);
    };
    /* a wide row -> object rows (the spin-off read backwards) */
    self.transpose = function (wide, origin, res) {
      var rows = [], seen = Object.create(null), seenRow = Object.create(null), counts = Object.create(null);
      function add(r) { var k = r[0] + '\u0001' + r[1] + '\u0001' + r[2]; if (!seenRow[k]) { seenRow[k] = 1; rows.push(r); } }
      var paths = self.pairs && new Map();
      var pairCols = self.pairs && self.cols.filter(function (d) { return d.ref && d.attr === self.pairs; });
      wide.forEach(function (w0) {
        var start = rows.length, w = Object.assign({}, w0);
        if (self.tpl.indexOf('{#}') >= 0) { var k = fill(self.tpl.replace('{#}', ''), w); counts[k] = (counts[k] || 0) + 1; w['#'] = counts[k]; }
        var ent = self.entity(w, res), child = self.each ? fill(self.each, w) : null, isNew = !seen[ent]; seen[ent] = 1;
        if (self.pairs) {
          // A flat list projects every neighbour as an edge. Never invent one.
          var pair = pairCols.map(function (d) { return w[d.col]; }), path = paths.get(ent) || [];
          if (!pair.every(function (x) { return typeof x === 'string' && x && x.indexOf('|') < 0; }))
            throw new Error(ent + ': expected two single ' + self.pairs + ' references');
          var a = pair[0], b = pair[1];
          if (!path.some(function (x, i) { return x === a && path[i + 1] === b; })) {
            if ((path.length && path[path.length - 1] !== a) || a === b || path.indexOf(b) >= 0)
              throw new Error(ent + ': expected one continuous ' + self.pairs + ' path in order');
            if (!path.length) path.push(a);
            path.push(b);
            paths.set(ent, path);
          }
        }
        if (isNew && self.inTpl) add([ent, 'in', self.inTpl.indexOf('*:') === 0 ? (function () { var p = fill(self.inTpl.slice(2), w).split('/'); return res(p[0], p.slice(1).join('/')); })() : fill(self.inTpl, w), origin]);
        if (child) add([child, 'in', ent, origin]);
        self.cols.forEach(function (d) {
          if (isVar(d)) return; var v = w[d.col] == null ? '' : String(w[d.col]); if (v === '') return;
          var tgt = d.parent || !child ? ent : child;   /* every distinct value reaches the gate (Codex BEAST AG-13); the same fact twice is written once (Antigravity AG-11) */
          if (d.ref) v.split('|').filter(Boolean).forEach(function (x) { add([tgt, d.attr, d.ref.indexOf('*:') === 0 ? res(w.dataset || '', x) : fill(d.ref.replace('{}', '\u0000'), w).replace('\u0000', x), origin]); });
          else add([tgt, d.attr, v, origin]);
        });
        if (rows.length === start && self.only.indexOf('edited') >= 0) rows.push([ent, 'edited', '1', origin]);
      });
      return rows;
    };
    return self;
  }
  var SP = {}; X.order.forEach(function (e) { if (e.indexOf('spinoff:') === 0) SP[e.slice(8)] = Spinoff(e); });

  /* ---- behaviours come with the kind ---- */
  /* every behaviour an object has, and where it comes from: its own kind (supplied) or a parent kind (inherited).
     A kind's behaviours are its 'behaviors' connection (rel:on read backwards), so this is one follow per kind */
  function behaviors(e) {
    var k = e.indexOf('kind:') === 0 ? e : kindOf(e), ks = [k].concat(ancestors(k)), out = [];
    ks.forEach(function (kk, i) { X.follow(kk, 'behaviors').forEach(function (b) { out.push({ behavior: b, from: kk, origin: i ? 'inherited' : 'supplied' }); }); });
    return out;
  }
  var HAS = {};   /* the behaviours a kind has, its own and its parents' (cached: kinds do not change while the page runs) */
  function has(k, b) { if (!HAS[k]) { HAS[k] = {}; behaviors(k).forEach(function (x) { HAS[k][x.behavior] = 1; }); } return !!HAS[k][b]; }

  /* ---- an object read directly: the objects of a kind, and one object's rows as a record ---- */
  function of(kind, I) { I = I || X; var p = kind + ':'; return I.order.filter(function (e) { return e.indexOf(p) === 0; }); }
  function rec(e, I) { I = I || X; var o = { id: e.slice(e.indexOf(':') + 1), e: e }; (I.by[e] || []).forEach(function (r) { if (!(r[1] in o)) o[r[1]] = r[2]; }); return o; }
  /* what a click lands on is an object of the kind whose surface row names it (kind:mark has surface mark) */
  var SURFACE = {}; of('kind').forEach(function (k) { var t = X.one(k, 'surface'); if (t) SURFACE[t] = k; });

  /* ---- page state as objects: the view, its sheets and dashboard, what is drawn on it, the board ---- */
  var STATE_KIND = { 'ext.dash': 'dashboard', 'ext.dash.sheets': 'sheet', 'ext.ov': 'state', 'ext.ov.list': 'fn', 'ext.board': 'state', 'ext.board.pieces': 'piece' };
  function ofState(st) {
    var rows = [], ds = st.ds;
    function walk(v, id, path) {
      Object.keys(v).forEach(function (k) {
        var x = v[k], p = path ? path + '.' + k : k;
        if (x === undefined) return;
        if (x !== null && typeof x === 'object') {
          var kind = (!Array.isArray(x) && STATE_KIND[p]) || 'state', ek = encodeURIComponent(k), cid = kind + ':' + (id.split(':')[1] || 'view') + '/' + ek;
          if (Array.isArray(x) && STATE_KIND[p]) {   /* a list of objects: each item an object inside, in order */
            rows.push([cid, 'in', id, 'supplied']); rows.push([cid, 'path', p, 'supplied']); rows.push([cid, 'key', k, 'supplied']); rows.push([cid, 'json', '[]', 'supplied']);
            x.forEach(function (it, i) { var iid = STATE_KIND[p] + ':' + cid.split(':')[1] + '/' + i; rows.push([iid, 'in', cid, 'supplied']); rows.push([iid, 'path', p + '.' + i, 'supplied']); rows.push([iid, 'key', String(i), 'supplied']); if (it !== null && typeof it === 'object') { rows.push([iid, 'json', Array.isArray(it) ? '[]' : '{}', 'supplied']); item(it, iid, p + '.' + i); } else rows.push([iid, 'value', JSON.stringify(it), 'supplied']); });
            return;
          }
          rows.push([cid, 'in', id, 'supplied']); rows.push([cid, 'path', p, 'supplied']); rows.push([cid, 'key', k, 'supplied']); rows.push([cid, 'json', Array.isArray(x) ? '[]' : '{}', 'supplied']); walk(x, cid, p);
        } else rows.push([id, 'state.' + k, JSON.stringify(x), 'supplied']);
      });
    }
    function item(it, iid, p) { walk(it, iid, p); var sd = it.ds || ds; if (it.enc) uses(iid, sd, it.enc); if (it.ds) rows.push([iid, 'of_dataset', 'dataset:' + it.ds, 'supplied']); if (it.viz) rows.push([iid, 'of_viz', 'viz:' + it.viz, 'supplied']); }
    function uses(id, sd, enc) { Object.keys(enc || {}).forEach(function (s) { String(enc[s]).split(',').forEach(function (f) { if (f && f !== '-') rows.push([id, 'uses_field', (window.SUITE_SEM && SUITE_SEM.resolve ? SUITE_SEM.resolve : resolver(X))(sd, f), 'supplied']); }); }); }
    var root = 'canvas:view', top = { ds: st.ds, viz: st.viz, enc: st.enc, filters: st.filters, year: st.year, sort: st.sort, ext: st.ext };
    rows.push([root, 'of_dataset', 'dataset:' + st.ds, 'supplied']); rows.push([root, 'of_viz', 'viz:' + st.viz, 'supplied']); uses(root, st.ds, st.enc);
    walk(top, root, '');
    return rows;
  }
  function toState(rows) {   /* object rows back to the state they came from (only path, json and state.* rows are read) */
    var I = Index(rows, X), out = {}, at = new Map(); rows.forEach(function (r, i) { at.set(r, i); });
    function build(e) {
      var o = I.one(e, 'json') === '[]' ? [] : {};
      var put = [];   /* keys come back in the order their rows were written */
      I.by[e].forEach(function (r) { if (r[1].indexOf('state.') === 0) put.push([at.get(r), r[1].slice(6), function () { return JSON.parse(r[2]); }]); });
      I.contents(e).forEach(function (c) { var k = I.one(c, 'key'); if (k === '') { var p = I.one(c, 'path').split('.'); k = p[p.length - 1]; } put.push([at.get(I.by[c][0]), Array.isArray(o) ? +k : k, function () { return I.one(c, 'value') ? JSON.parse(I.one(c, 'value')) : build(c); }]); });
      put.sort(function (a, b) { return a[0] - b[0]; }).forEach(function (x) { o[x[1]] = x[2](); });
      return o;
    }
    out = build('canvas:view');
    return out;
  }

  /* ---- what one object's little graph shows: its kind chain, what it sits in, what sits in it, what it points at, what points at it ---- */
  function graph(e, I) {
    I = I || X;
    return { id: e, kind: kindOf(e), kinds: [kindOf(e)].concat(ancestors(kindOf(e))), up: chain(e, I), down: I.contents(e),
      out: (I.by[e] || []).filter(function (r) { return (r[1] in I.rel) && r[1] !== 'in'; }).map(function (r) { return { rel: r[1], to: r[2], origin: originOf(r).origin, approval: originOf(r).approval }; }),
      into: I.refsIn(e).filter(function (x) { return x[1] !== 'in'; }).map(function (x) { return { rel: x[1], from: x[0] }; }),
      behaviors: e.indexOf('kind:') === 0 || X.by[kindOf(e)] ? behaviors(e) : [] };
  }

  /* the tables the rest of the suite reads, drawn now */
  /* drawn when first read, so a table no code reads any more is never drawn */
  Object.keys(SP).forEach(function (n) { var v; Object.defineProperty(R, n, { configurable: true, enumerable: true, get: function () { DRAWN[n] = 1; return v || (v = SP[n].project(X)); }, set: function (x) { v = x; } }); });

  /* one object you can keep walking: SUITE_OBJ.obj('dataset:world').follow('contains')[0].follow('read_by') */
  function obj(e, I) { I = I || X; return { id: e, kind: kindOf(e), get: function (a) { return I.one(e, a); }, all: function (a) { return I.all(e, a); },
    names: function () { return I.names(e); }, follow: function (n) { return I.follow(e, n).map(function (t) { return obj(t, I); }); } }; }
  window.SUITE_OBJ = { obj: obj, follow: function (e, n, I) { return (I || X).follow(e, n); }, X: X, Index: Index, kindOf: kindOf, originOf: originOf, parents: parents, ancestors: ancestors, children: children,
    chain: chain, SP: SP, resolver: resolver, behaviors: behaviors, has: has, of: of, rec: rec, surface: SURFACE, drawn: DRAWN, ofState: ofState, toState: toState, gate: gate,
    graph: graph, label: function (e, I) { I = I || X; var p = e.split(':').slice(1).join(':').split('/'); return I.one(e, 'label') || I.one(e, 'name') || I.one(e, 'title') || I.one(e, 'text') || X.one(e, 'label') || X.one(e, 'name') || X.one(e, 'title') || X.one(e, 'text') || p.pop() || p.filter(Boolean).slice(-2).join(' '); },   /* a drum note has no pitch: kick 0 */
    glyph: function (e) { return X.one(kindOf(e), 'glyph') || X.one(e, 'glyph') || '·'; }, receipt: SRC.receipt, ms: 0 };
  window.SUITE_OBJ.ms = Date.now() - T0;   /* what drawing every table from the objects costs at load */
})();
