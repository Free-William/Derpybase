/* The semantic layer of the suite (Will, 2026-12-16: "data first, code last"). Every object here is rows:
   calculated fields (rows/calcs.csv, a formula in the tiny language below), hierarchies, groups, sets, bins, parameters,
   aliases, field defaults (format, aggregation, folder, synonyms, object type, certification), filters in the model
   (data source, context, predefined), sources with their tables and relationships, and row-level security roles.
   What a person makes in Edit mode is saved in this browser (localStorage suite.custom.<ds>, under `sem`) in the same
   row shapes. This file is the smallest code that reads those rows: a safe formula interpreter (no eval), one pipeline
   that turns the rows into columns on the dataset, so each object is a field with its own little graph, and the cards
   behind the behaviors in rows/behaviors.csv. Menus stay the one universal list: actions.js asks here only for the
   extra candidates (sets on a mark), the named tests and the handlers. */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R, F = window.SUITE_FIELDS;
  var A = function () { return window.SUITE_APP; };
  var UI = null;   /* card, next, kv from actions.js, handed over by attach() */
  var SEM = { role: null, q: '' };
  var BASE = {}, LAST = {}, PC = {}, X = null, uid = 0;

  /* ---- model rows: what ships in rows/*.csv for this dataset, then the person's own rows of the same shape ---- */
  var KEY = { calcs: 'id', hierarchies: 'hierarchy', groups: 'id', sets: 'id', bins: 'id', params: 'id', model_filters: 'id', field_meta: 'field', aliases: 'value', relations: 'id' };
  function dsId() { return A() ? A().st.ds : ''; }
  function cust() { return F.custom(); }
  /* what a person saved is read back through the same gate: a row that fails it (a hand edit, an older build, a damaged
     store) is set aside, not drawn, and the page says how many; a broken store never stops the page */
  function semOf(C) {
    if (!C.sem || typeof C.sem !== 'object' || Array.isArray(C.sem)) C.sem = {};
    var M = C.sem; if (CHECKED.has(M)) return M;   /* the 'already checked' mark lives here, never in what is saved (Codex BEAST B159-01, Codex DERPY 1) */
    delete M.__checked;
    var off = 0; if (!Array.isArray(M.gone)) M.gone = []; M.gone = M.gone.filter(function (g) { return typeof g === 'string'; });
    var T = Object.keys(KEY).filter(function (t) { return t in M; });
    /* 1. every table to tall rows first (older wide rows read backwards), so no table is judged against another's unread rows (Antigravity AG4-01b) */
    T.forEach(function (t) { var a = M[t];
      if (!Array.isArray(a)) { delete M[t]; off++; return; }
      if (a.length && !a.some(Array.isArray)) {
        var wide = a.filter(function (r) { return r && typeof r === 'object'; }); off += a.length - wide.length;
        try { a = wide.length ? SO.SP[t].transpose(wide, 'supplied', RES) : []; } catch (err) { off += wide.length; a = []; } }
      var broken = {}, ok = a.filter(function (r) { var fine = Array.isArray(r) && r.length >= 3 && typeof r[0] === 'string' && typeof r[1] === 'string' && typeof r[2] === 'string'; if (!fine && Array.isArray(r) && typeof r[0] === 'string') broken[r[0]] = 1; return fine; });
      ok = ok.filter(function (r) { return !broken[r[0]]; });   /* an object with a damaged row goes aside whole, not as a stub (AG2-03d) */
      off += a.length - ok.length; M[t] = ok; });
    T = T.filter(function (t) { return t in M; });
    /* 2. set aside whole objects, never single rows, across every table until nothing more goes: two labels on one object go
       together (Codex DERPY, AG2-02); an object that pointed at one set aside goes next, in any table (AG2-03a, AG4-01a) */
    if (window.SUITE_OBJ) { var changed = true;
      while (changed) { changed = false;
        T.forEach(function (t) { var ok = M[t], other = others(M, t); if (!SUITE_OBJ.gate(ok, ok, other).length) return;
          var ents = [], drop = {}; ok.forEach(function (r) { if (ents.indexOf(r[0]) < 0) ents.push(r[0]); });
          ents.forEach(function (e) { var its = ok.filter(function (r) { return r[0] === e; }), rest = ok.filter(function (r) { return r[0] !== e && !drop[r[0]]; });
            if (SUITE_OBJ.gate(its, rest, other).length) drop[e] = 1; });
          var kept = ok.filter(function (r) { return !drop[r[0]]; }); if (kept.length < ok.length) { off += ok.length - kept.length; M[t] = kept; changed = true; } }); } }
    CHECKED.add(M);
    if (off && !window.SUITE_SEM_SETASIDE) { window.SUITE_SEM_SETASIDE = off; setTimeout(function () { if (A() && A().toast) A().toast(off + ' saved edit row' + (off > 1 ? 's' : '') + ' did not pass the gate and were set aside'); }, 600); }
    return M;
  }
  function keyOf(t, r) { return t === 'aliases' ? r.field + '\u0001' + r.value : r[KEY[t]]; }
  /* objects-spec: what ships is drawn from the objects (objects.js); what a person makes is kept as object rows too,
     [entity, attr, value, origin], under the name of the spin-off it was edited through, and drawn the same way.
     A row from before (a wide row) is taken in through the same spin-off read backwards the first time it is read. */
  var SO = window.SUITE_OBJ, RES = SO.resolver(SO.X), CHECKED = typeof WeakSet === 'function' ? new WeakSet() : { has: function () { return false; }, add: function () { } };
  /* the person's rows in their other tables: what exists for this edit (a bin on their own calc, AG3-02) */
  function others(M, t) { var out = []; Object.keys(KEY).forEach(function (u) { if (u !== t && Array.isArray(M[u])) M[u].forEach(function (r) { if (Array.isArray(r) && typeof r[0] === 'string') out.push(r); }); }); return out; }
  /* names resolve to the person's own calcs too, so a bin or a meaning on 'my_calc' lands on calc:…/my_calc, not a phantom field (AG3-02) */
  function resOf(M) { var mine = SO.Index(others(M, ''), SO.X), r0 = SO.resolver(mine); return function (ds, n) { var e = r0(ds, n); return mine.by[e] ? e : RES(ds, n); }; }
  function tall(M, t) { var a = M[t] || []; if (a.length && !Array.isArray(a[0])) { a = SO.SP[t].transpose(a, 'supplied', RES); M[t] = a; } return a; }
  function mineOf(M, t) { var rows = tall(M, t); return rows.length ? SO.SP[t].project(SO.Index(rows, SO.X)) : []; }
  /* Relationships form one graph, like the shipped rows (including two-hop paths). Keep each
     edit in its original store so either end can change it without leaving a second copy. */
  function relationGraph() {
    var rows = new Map(), owners = new Map();
    (R.relations || []).forEach(function (r) { rows.set(r.id, r); });
    R.datasets.forEach(function (d) {
      var C = F.custom(d.id);
      if (!C.sem || (!C.sem.relations && !C.sem.gone)) return;
      var M = semOf(C);
      mineOf(M, 'relations').forEach(function (r) { rows.set(r.id, r); owners.set(r.id, d.id); });
      M.gone.forEach(function (g) {
        if (g.indexOf('relations:') === 0) { var id = g.slice(10); rows.delete(id); owners.set(id, d.id); }
      });
    });
    return { rows: Array.from(rows.values()), owners: owners };
  }
  function editOwner(t, k) { return t === 'relations' && relationGraph().owners.get(k) || dsId(); }
  function model(t, d, edits) {
    if (t === 'relations' && !edits) return relationGraph().rows;
    d = d || dsId(); var M = edits || semOf(cust()), mine = mineOf(M, t).filter(function (r) { return t === 'relations' || r.dataset === d; }), gone = M.gone || [], ids = {};
    mine.forEach(function (r) { ids[r._e] = 1; });
    var ship = (R[t] || []).filter(function (r) { return (t === 'relations' || r.dataset === d) && !ids[r._e]; });
    return ship.concat(mine).filter(function (r) { return gone.indexOf(t + ':' + keyOf(t, r)) < 0; });
  }
  function put(t, rows, id) {   /* the person's rows replace every row of the objects with the same key */
    if (!Array.isArray(rows) || !rows.length || !rows[0] || typeof rows[0] !== 'object') return false;   /* nothing to keep (AG3-06c) */
    var k = id != null ? id : keyOf(t, rows[0]), owner = editOwner(t, k), C = F.custom(owner), M = semOf(C), cur = tall(M, t), off = {}, kids = {}, R2 = resOf(M);
    mineOf(M, t).forEach(function (r) { if (keyOf(t, r) === k) off[r._e] = 1; });
    cur.forEach(function (r) { if (r[1] === 'in' && off[r[2]]) kids[r[0]] = 1; });
    var add = SO.SP[t].transpose(rows, 'supplied', R2), made = {}, top = [];
    add.forEach(function (r) { made[r[0]] = 1; });
    add.forEach(function (r) { if (top.indexOf(r[0]) < 0 && !add.some(function (q) { return q[0] === r[0] && q[1] === 'in' && made[q[2]]; })) top.push(r[0]); });
    if (!add.length) top.push(SO.SP[t].entity(rows[0], R2));   /* preserve an explicit clear for other tables */
    top.forEach(function (e) {
      if (!add.some(function (r) { return r[0] === e && r[1] === 'edited'; })) add.push([e, 'edited', '1', 'supplied']);
    });
    var keep = cur.filter(function (r) { return !off[r[0]] && !kids[r[0]]; }), bad = SO.gate(add, keep, others(M, t));
    if (bad.length) { if (A() && A().toast) A().toast('Not kept: ' + bad[0]); window.SUITE_SEM_REFUSED = bad; return false; }
    M[t] = keep.concat(add);
    M.gone = (M.gone || []).filter(function (g) { return g !== t + ':' + k; }); F.save(C, owner); return true;
  }
  function drop(t, k) {
    var owner = editOwner(t, k), C = F.custom(owner), M = semOf(C), cur = tall(M, t), off = {}, kids = {};
    mineOf(M, t).forEach(function (r) { if (keyOf(t, r) === k) off[r._e] = 1; });
    cur.forEach(function (r) { if (r[1] === 'in' && off[r[2]]) kids[r[0]] = 1; });
    M[t] = cur.filter(function (r) { return !off[r[0]] && !kids[r[0]]; });
    if (t !== 'field_meta') Object.keys(KEY).forEach(function (u) { if (u !== t && Array.isArray(M[u])) M[u] = M[u].filter(function (r) { return !(Array.isArray(r) && off[r[0]]); }); });   /* its meaning and format rows go with it: no ghost keeps a bin alive (AG4-04c) */
    if ((R[t] || []).some(function (r) { return keyOf(t, r) === k; })) { M.gone = (M.gone || []).concat([t + ':' + k]); } F.save(C, owner);
  }
  function shipped(t, k) { return (R[t] || []).some(function (r) { return r.dataset === dsId() && keyOf(t, r) === k; }); }
  function meta(f) { return model('field_meta').filter(function (m) { return m.field === f; })[0]; }
  function putMeta(f, patch) { var m = Object.assign({ dataset: dsId(), field: f, type: '', detail_of: '', format: '', agg: '', folder: '', synonyms: '', certified: '', owner: '', about: '' }, meta(f) || {}, patch); put('field_meta', [m]); }
  function params() { return model('params'); }
  function pval(p) { var v = (cust().pv || {})[p.id]; v = v == null ? p.value : v; return p.type === 'number' ? +v : v; }

  /* ---- the formula language: [fields], numbers, "text", + - * / % ^, = != < <= > >=, AND OR NOT, IF/ELSEIF/ELSE/END,
     CASE/WHEN, functions from rows/functions.csv, { FIXED | INCLUDE | EXCLUDE [fields] : total }. Read by hand, never eval. ---- */
  var KW = 'AND OR NOT IF THEN ELSEIF ELSE END CASE WHEN TRUE FALSE NULL FIXED INCLUDE EXCLUDE IN'.split(' ');
  var FN = {}; (R.functions || []).forEach(function (f) { FN[f.name] = f; });
  function oops(at, msg) { var e = new Error(msg); e.at = at; e.plain = true; return e; }
  function lex(s) {
    var out = [], i = 0, m, rest;
    while (i < s.length) {
      rest = s.slice(i);
      if (/^\s/.test(rest)) { i++; continue; }
      if (rest.slice(0, 2) === '//') { while (i < s.length && s[i] !== '\n') i++; continue; }
      if (rest.slice(0, 2) === '/*') { var ce = s.indexOf('*/', i + 2); if (ce < 0) throw oops(i, 'A /* comment needs its closing */'); i = ce + 2; continue; }
      if ((m = /^\$(\d+)/.exec(rest))) { out.push({ t: 'arg', v: +m[1], at: i, end: i + m[0].length }); i += m[0].length; continue; }   /* a function row's body: $1 is its first value */
      if (rest[0] === '[') { var j = s.indexOf(']', i); if (j < 0) throw oops(i, 'A [ needs its closing ]: the field name after it never ends'); out.push({ t: 'ref', v: s.slice(i + 1, j).trim(), at: i, end: j + 1 }); i = j + 1; continue; }
      if (rest[0] === '"' || rest[0] === "'") { var k = s.indexOf(rest[0], i + 1); if (k < 0) throw oops(i, 'This text starts with ' + rest[0] + ' but never closes it'); out.push({ t: 'str', v: s.slice(i + 1, k), at: i, end: k + 1 }); i = k + 1; continue; }
      if ((m = /^\d+(\.\d+)?/.exec(rest))) { out.push({ t: 'num', v: +m[0], at: i, end: i + m[0].length }); i += m[0].length; continue; }
      if ((m = /^[A-Za-z_][A-Za-z_0-9]*(\.[A-Za-z][A-Za-z_0-9]*)*/.exec(rest))) { var u = m[0].toUpperCase(), kw = KW.indexOf(u) >= 0; out.push({ t: kw ? 'kw' : 'id', v: kw ? u : m[0], at: i, end: i + m[0].length }); i += m[0].length; continue; }
      if ((m = /^(<=|>=|<>|!=|==|&&|\|\||[-+*\/%^=<>(),{}:&])/.exec(rest))) { out.push({ t: 'op', v: m[0], at: i, end: i + m[0].length }); i += m[0].length; continue; }
      throw oops(i, 'I don’t know what “' + rest[0] + '” means here');
    }
    out.push({ t: 'eof', v: '', at: s.length, end: s.length }); return out;
  }
  function parse(src) {
    var T = lex(src), p = 0, VARS = [];   /* VARS: DAX's VAR name = value … RETURN, innermost last */
    var pk = function () { return T[p]; }, nx = function () { return T[p++]; };
    var is = function (t, v) { return T[p].t === t && (v === undefined || T[p].v === v); };
    var want = function (t, v, say) { if (!is(t, v)) throw oops(T[p].at, say); return nx(); };
    function bin(next, ops) { return function () { var a = next(); while (ops.some(function (o) { return is(o[0], o[1]); })) { var o = nx().v; a = { t: 'bin', op: { '&&': 'AND', '||': 'OR', '==': '=', '<>': '!=' }[o] || o, a: a, b: next(), id: ++uid }; } return a; }; }
    var pow = function () { var a = una(); if (is('op', '^')) { nx(); a = { t: 'bin', op: '^', a: a, b: pow(), id: ++uid }; } return a; };
    var mul = bin(pow, [['op', '*'], ['op', '/'], ['op', '%']]), add = bin(mul, [['op', '+'], ['op', '-']]);
    var cat = bin(add, [['op', '&']]);   /* DAX joins text with & */
    var cmp0 = bin(cat, [['op', '='], ['op', '=='], ['op', '!='], ['op', '<>'], ['op', '<'], ['op', '<='], ['op', '>'], ['op', '>=']]);
    function cmp() {   /* [x] IN ("a", "b") as in Tableau, or IN { "a", "b" } as in DAX */
      var a = cmp0(); if (!is('kw', 'IN')) return a; var at = nx().at, close = is('op', '{') ? '}' : ')'; if (!is('op', '(') && !is('op', '{')) throw oops(T[p].at, 'After IN, list the values in ( ) or { }, like IN ("a", "b")'); nx();
      var list = [expr()]; while (is('op', ',')) { nx(); list.push(expr()); } want('op', close, 'The list after IN needs its closing ' + close); return { t: 'in', a: a, list: list, at: at, id: ++uid };
    }
    function not() { if (is('kw', 'NOT')) { nx(); return { t: 'un', op: 'NOT', a: not(), id: ++uid }; } return cmp(); }
    var and = bin(not, [['kw', 'AND'], ['op', '&&']]), expr = bin(and, [['kw', 'OR'], ['op', '||']]);
    function una() { if (is('op', '-')) { nx(); return { t: 'un', op: '-', a: una(), id: ++uid }; } if (is('op', '+')) { nx(); return una(); } return prim(); }
    function prim() {
      var k = pk();
      if (k.t === 'arg') { nx(); return { t: 'arg', i: k.v, at: k.at, id: ++uid }; }
      if (k.t === 'str' && T[p + 1].t === 'ref') { nx(); var tr = nx(); return { t: 'tref', table: k.v, name: tr.v, at: k.at, end: tr.end, id: ++uid }; }   /* DAX 'table'[column] */
      if (k.t === 'num' || k.t === 'str') { nx(); return { t: k.t, v: k.v, id: ++uid }; }
      if (k.t === 'ref') { nx(); return { t: 'ref', name: k.v, at: k.at, end: k.end, id: ++uid }; }
      if (k.t === 'kw') {
        if (k.v === 'TRUE' || k.v === 'FALSE') { nx(); if (is('op', '(') && T[p + 1].t === 'op' && T[p + 1].v === ')') p += 2; return { t: 'bool', v: k.v === 'TRUE', id: ++uid }; }   /* DAX writes TRUE() */
        if ((k.v === 'AND' || k.v === 'OR') && T[p + 1].t === 'op' && T[p + 1].v === '(') { T[p] = { t: 'id', v: k.v, at: k.at, end: k.end }; return prim(); }   /* DAX AND(a, b), OR(a, b): body rows */
        if (k.v === 'IF' && T[p + 1].t === 'op' && T[p + 1].v === '(') { T[p] = { t: 'id', v: 'IIF', at: k.at, end: k.end }; return prim(); }   /* DAX's IF(test, then, else) is IIF */
        if (k.v === 'NULL') { nx(); return { t: 'null', id: ++uid }; }
        if (k.v === 'IF') {
          nx(); var cs = [], el = null, c = expr(); want('kw', 'THEN', 'After IF and its test, write THEN'); cs.push([c, expr()]);
          while (is('kw', 'ELSEIF')) { nx(); c = expr(); want('kw', 'THEN', 'After ELSEIF and its test, write THEN'); cs.push([c, expr()]); }
          if (is('kw', 'ELSE')) { nx(); el = expr(); }
          want('kw', 'END', 'An IF needs an END to close it'); return { t: 'if', cs: cs, el: el, id: ++uid };
        }
        if (k.v === 'CASE') {
          nx(); var x = expr(), ws = [], e2 = null; if (!is('kw', 'WHEN')) throw oops(pk().at, 'After CASE and its value, write WHEN and a value to match');
          while (is('kw', 'WHEN')) { nx(); var w = expr(); want('kw', 'THEN', 'After WHEN and its value, write THEN'); ws.push([w, expr()]); }
          if (is('kw', 'ELSE')) { nx(); e2 = expr(); }
          want('kw', 'END', 'A CASE needs an END to close it'); return { t: 'case', x: x, ws: ws, el: e2, id: ++uid };
        }
        throw oops(k.at, k.v + ' can’t start a value here');
      }
      if (k.t === 'id' && k.v.toUpperCase() === 'VAR' && T[p + 1].t === 'id') {   /* DAX: VAR name = value … RETURN result; each name stands for its value below it */
        var scope = {}; VARS.push(scope);
        while (is('id') && T[p].v.toUpperCase() === 'VAR') { nx(); var vn = want('id', undefined, 'After VAR, write a name'); want('op', '=', 'After VAR ' + vn.v + ', write = and its value'); scope[vn.v.toLowerCase()] = expr(); }
        if (!(is('id') && T[p].v.toUpperCase() === 'RETURN')) throw oops(T[p].at, 'After the VAR lines, write RETURN and the result');
        nx(); var body = expr(); VARS.pop(); return body;
      }
      if (k.t === 'id' && T[p + 1].t === 'ref') { nx(); var tr2 = nx(); return { t: 'tref', table: k.v, name: tr2.v, at: k.at, end: tr2.end, id: ++uid }; }   /* DAX Table[Column] */
      if (k.t === 'id') {
        nx();
        if (!is('op', '(')) { for (var vi = VARS.length - 1; vi >= 0; vi--) if (VARS[vi][k.v.toLowerCase()]) return VARS[vi][k.v.toLowerCase()];
          return { t: 'table', name: k.v, at: k.at, end: k.end, id: ++uid }; }   /* a bare name: a table (ALL(Sales)) or a DAX word (DAY, ASC); check() refuses it anywhere else */
        nx(); var args = []; if (!is('op', ')')) { args.push(expr()); while (is('op', ',')) { nx(); args.push(expr()); } }
        want('op', ')', 'The ( after ' + k.v + ' needs its closing ), or a comma between values'); return { t: 'call', fn: k.v.toUpperCase(), args: args, at: k.at, end: T[p - 1].end, id: ++uid };
      }
      if (is('op', '(')) { nx(); var e = expr(); want('op', ')', 'A ( needs its closing )'); return e; }
      if (is('op', '{')) {
        nx(); var kind = 'FIXED', dims = [];
        if (is('kw', 'FIXED') || is('kw', 'INCLUDE') || is('kw', 'EXCLUDE')) kind = nx().v;
        if (is('ref') || kind !== 'FIXED' || T[p - 1].v === 'FIXED') {
          while (is('ref')) { var r = nx(); dims.push({ t: 'ref', name: r.v, at: r.at, end: r.end, id: ++uid }); if (is('op', ',')) nx(); }
          want('op', ':', 'After the fields in { ' + kind + ' … } write a colon, then a total like SUM([x])');
        }
        var inner = expr(); want('op', '}', 'A { needs its closing }'); return { t: 'lod', kind: kind, dims: dims, e: inner, at: k.at, id: ++uid };
      }
      if (k.t === 'eof') throw oops(k.at, 'The formula ends too soon: something is missing at the end');
      throw oops(k.at, 'I didn’t expect “' + k.v + '” here');
    }
    if (is('eof')) throw oops(0, 'The formula is empty');
    var e = expr(); if (!is('eof')) throw oops(pk().at, 'I understood the formula up to here, then found “' + pk().v + '”. Is an operator like + or AND missing?');
    return e;
  }
  function near(word, list) {   /* the closest name, for "did you mean" */
    var best = null, bd = 99, w = word.toLowerCase();
    list.forEach(function (c) { var d = dist(w, c.toLowerCase()); if (d < bd) { bd = d; best = c; } });
    return bd <= Math.max(2, Math.floor(w.length / 3)) ? best : null;
  }
  function dist(a, b) { var m = [], i, j; for (i = 0; i <= a.length; i++) { m[i] = [i]; } for (j = 1; j <= b.length; j++) m[0][j] = j; for (i = 1; i <= a.length; i++) for (j = 1; j <= b.length; j++) m[i][j] = Math.min(m[i - 1][j] + 1, m[i][j - 1] + 1, m[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); return m[a.length][b.length]; }

  /* names a formula can use: the dataset's fields (by name or label), the model's derived fields, the parameters */
  /* R7-03: label is the name shown now (a rename in this browser), orig the model's own label; formulas accept either and the source name */
  function names(d) {
    var fs = S.fieldsOf(d).map(function (f) { return { name: f.field, label: F.label(f), orig: f.label, kind: f.kind, f: f }; });
    (X && X.nodes ? X.nodes : []).forEach(function (n) { if (!fs.some(function (x) { return x.name === n.id; })) fs.push({ name: n.id, label: F.label({ field: n.id, label: n.label }), orig: n.label, kind: n.kind || 'dim', node: n }); });
    params().forEach(function (p) { fs.push({ name: p.id, label: p.label, kind: 'param', p: p }); });
    return fs;
  }
  function resolve(name, NM) {
    var l = name.toLowerCase();
    return NM.filter(function (x) { return x.name === name; })[0] || NM.filter(function (x) { return x.kind !== 'param' && String(x.label).toLowerCase() === l; })[0] ||
      NM.filter(function (x) { return x.kind !== 'param' && x.orig && String(x.orig).toLowerCase() === l; })[0] ||
      NM.filter(function (x) { return x.kind === 'param' && (x.name.toLowerCase() === l || String(x.label).toLowerCase() === l); })[0];
  }
  /* R7-03: a formula as shown (each field by the name it has now) and as stored (a renamed field by its model label, so the
     formula keeps working if the rename is undone or the file is opened elsewhere) */
  function swapRefs(src, d, pick) {
    var T; try { T = lex(src); } catch (e) { return src; } var NM = names(d), out = src;
    T.filter(function (t) { return t.t === 'ref'; }).reverse().forEach(function (t) { var r = resolve(t.v, NM); if (!r || r.p || r.kind === 'param') return; var nm = pick(r, t.v); if (nm && nm !== t.v) out = out.slice(0, t.at) + '[' + nm + ']' + out.slice(t.end); });
    return out;
  }
  function shown(src, d) { return swapRefs(src, d || dsId(), function (r, v) { return v === r.name && r.f ? null : r.label; }); }   /* a stored source name ([gdp_total]) stays as typed */
  function stored(src, d) { return swapRefs(src, d || dsId(), function (r, v) { return r.label !== r.orig && String(v).toLowerCase() === String(r.label).toLowerCase() ? r.orig : null; }); }
  function related(d) { return activeRels(d).filter(function (r) { return r.left === d || r.right === d; }); }
  /* JD-SL08: loops and contexts. A source whose relationships close a loop offers contexts (rows/contexts.csv, an idea from
     Antigravity on DERPY, PR 399): each is a loop-free set of its relationships. With a context picked, only its relationships
     are used, and RELATED may go two steps through the middle table, each table added up to its keys first. With none picked,
     the direct relationship is used and a choice between equal ways is refused with the contexts named. */
  function srcOf(d) { return (R.sources || []).filter(function (s) { return s.tables.split('|').indexOf(d) >= 0; })[0]; }
  function srcRels(src) { var ts = src.tables.split('|'); return model('relations').filter(function (r) { return ts.indexOf(r.left) >= 0 && ts.indexOf(r.right) >= 0; }); }
  function loopOf(src) {   /* the relationships that close a cycle (union-find): empty when the source is a tree */
    if (!src) return []; var up = {}, find = function (t) { while (up[t] && up[t] !== t) t = up[t]; return t; }, closing = [];
    srcRels(src).forEach(function (r) { var a = find(r.left), b = find(r.right); if (a === b) closing.push(r); else up[a] = b; });
    return closing;
  }
  function freeRel(a, b) { var base = (a + '_' + b).replace(/[^a-z0-9]+/gi, '_'), id = base, n = 2; while (model('relations').some(function (r) { return r.id === id; })) id = base + '_' + n++; return id; }
  function contexts(src) { return src ? (R.contexts || []).filter(function (c) { return c.source === src.id; }) : []; }
  function ctxStore() { try { var o = JSON.parse(localStorage.getItem('suite.ctx') || '{}'); return o && typeof o === 'object' && !Array.isArray(o) ? o : {}; } catch (e) { return {}; } }   /* a damaged store reads as nothing kept (AG2-04) */
  function ctxOn(src) { var id = src && ctxStore()[src.id]; return id ? contexts(src).filter(function (c) { return c.id === id; })[0] || null : null; }
  function setCtx(src, id) { var o = ctxStore(); if (A() && A().semEdit) A().semEdit();   /* R7-02 */ if (id) o[src.id] = id; else delete o[src.id]; try { localStorage.setItem('suite.ctx', JSON.stringify(o)); } catch (e) { } }
  function activeRels(d) {
    var all = model('relations'), src = srcOf(d), c = ctxOn(src); if (!c) return all; var ids = c.relations.split('|'), ts = src.tables.split('|');
    return all.filter(function (r) { return !(ts.indexOf(r.left) >= 0 && ts.indexOf(r.right) >= 0) || ids.indexOf(r.id) >= 0; });
  }
  function pathTo(d, table) {   /* shortest ways from d to table over the relationships in use: [[rel], ...] or [[rel1, rel2], ...] */
    var rs = activeRels(d), other = function (r, t) { return r.left === t ? r.right : r.right === t ? r.left : null; };
    var one = rs.filter(function (r) { return other(r, d) === table; }); if (one.length) return one.map(function (r) { return [r]; });
    var two = []; rs.forEach(function (r1) { var m = other(r1, d); if (!m || m === table) return; rs.forEach(function (r2) { if (r2 !== r1 && other(r2, m) === table) two.push([r1, r2]); }); });
    return two;
  }
  /* check: resolve every name, count the arguments, and work out the level: const, row (one value per row) or agg (per mark) */
  function check(n, NM, d, refs) {
    var lv = function (x) { return check(x, NM, d, refs); };
    if (n.t === 'num' || n.t === 'str' || n.t === 'bool' || n.t === 'null') return (n.lv = 'const');
    if (n.t === 'ref') {
      var r = resolve(n.name, NM);
      if (!r) { var sug = near(n.name, NM.map(function (x) { return x.label; }).concat(NM.map(function (x) { return x.name; }))); throw oops(n.at, 'There is no field or parameter called [' + n.name + ']' + (sug ? '. Did you mean [' + sug + ']?' : '')); }
      if (r.p) { n.p = r.p; return (n.lv = 'const'); }
      /* R7-01: a reference to an aggregate calculation is itself an aggregate (worked out over the mark's rows at the view's grain),
         never its per-row column added up row by row (that gave Africa 333k for a GDP per person of 5,578) */
      var nd = r.node || (r.f && r.f.node); n.calc = null;
      if (nd && nd.type === 'calc' && calcLv(nd, d) === 'agg') { n.calc = nd; n.f = r.name; refs.push(r.name); return (n.lv = 'agg'); }
      n.f = r.name; refs.push(r.name); return (n.lv = 'row');
    }
    if (n.t === 'arg') throw oops(n.at || 0, '$' + n.i + ' only means something in a function row\u2019s body (rows/functions.csv)');
    if (n.t === 'table') throw oops(n.at, '\u201c' + n.name + '\u201d is not a field or a function. Fields go in square brackets, like [' + n.name + ']');
    if (n.t === 'exp') return (n.lv = lv(n.x));
    if (n.t === 'tref') {   /* DAX Table[Column]: this table's own column, else the related table's through RELATED */
      var tb = tableNamed(n.table, d);
      if (!tb) throw oops(n.at, 'There is no table called \u201c' + n.table + '\u201d. Tables here: ' + [d].concat(related(d).map(function (r) { return r.left === d ? r.right : r.left; })).join(', '));
      n.x = tb === d ? { t: 'ref', name: n.name, at: n.at, end: n.end, id: ++uid } : { t: 'call', fn: 'RELATED', args: [{ t: 'str', v: tb, id: ++uid }, { t: 'str', v: n.name, at: n.at, id: ++uid }], at: n.at, id: ++uid };
      return (n.lv = lv(n.x));
    }
    if (n.t === 'in') { var il0 = [n.a].concat(n.list); return (n.lv = mix(il0.map(lv), n, il0)); }
    if (n.t === 'lod') {
      n.dims.forEach(function (x) { if (lv(x) !== 'row') throw oops(x.at, 'Only fields go before the colon in { ' + n.kind + ' … }'); });
      var il = lv(n.e); if (il === 'row') throw oops(n.at, 'After the colon in { ' + n.kind + ' … : }, write a total like SUM([x]) or AVG([x]), not a plain row value');
      return (n.lv = 'row');
    }
    if (n.t === 'call') {
      var fr = FN[n.fn];
      if (fr && fr.body && fr.level !== 'syntax') return (n.lv = expand(n, fr, lv));   /* a function made of other functions: its body row, with $1.. as the values */
      if (n.fn === 'DATEDIFF' && n.args.length === 3 && n.args[2].t === 'table') n.args = [{ t: 'str', v: n.args[2].name.toLowerCase(), id: ++uid }, n.args[0], n.args[1]];   /* DAX DATEDIFF(start, end, DAY) */
      if (n.fn === 'DATEADD' && n.args.length === 3 && n.args[2].t === 'table') n.args = [{ t: 'str', v: n.args[2].name.toLowerCase(), id: ++uid }, n.args[1], n.args[0]];   /* DAX DATEADD(dates, n, MONTH) outside CALCULATE */
      if (fr && fr.level === 'modifier') throw oops(n.at, n.fn + ' changes which rows CALCULATE adds up, so it goes inside CALCULATE (or TOTALYTD), like ' + fr.example);
      if (fr && fr.level === 'table') {   /* across the marks of the view (Tableau table calculations, Power BI visual calculations) */
        if (n.args.length < +fr.min || n.args.length > +fr.max) throw oops(n.at, n.fn + ' takes ' + (fr.min === fr.max ? fr.min : fr.min + ' to ' + fr.max) + ' values, like ' + fr.sig + ', but got ' + n.args.length);
        n.args = n.args.map(function (a) { return a.t === 'table' ? { t: 'str', v: a.name.toLowerCase(), id: ++uid } : a; });   /* RANKX(…, DESC) */
        n.args.forEach(function (a) { if (lv(a) === 'row') throw oops(a.at || n.at, n.fn + ' works across the marks of the view, so give it a total like SUM([x]), not a plain row value'); });
        refs.tc = true; return (n.lv = 'agg');
      }
      if (n.fn === 'CALCULATE') return (n.lv = calcCheck(n, lv, d));
      if (n.fn === 'KEYFLAG') return (n.lv = flagCheck(n, d, refs));
      if (n.fn === 'ISINSCOPE') { if (n.args.length !== 1 || lv(n.args[0]) !== 'row' || !n.args[0].f) throw oops(n.at, 'ISINSCOPE takes one field, like ISINSCOPE([region])'); return (n.lv = 'const'); }
      if (n.fn === 'RELATED' && n.args.length === 1) relatedShort(n, d);
      if (!fr || fr.level === 'syntax') { var s2 = near(n.fn, Object.keys(FN)); throw oops(n.at, 'There is no function called ' + n.fn + (s2 ? '. Did you mean ' + s2 + '?' : '')); }
      if (n.args.length < +fr.min || n.args.length > +fr.max) throw oops(n.at, n.fn + ' takes ' + (fr.min === fr.max ? fr.min : fr.min + ' or ' + fr.max) + ' value' + (fr.max === '1' ? '' : 's') + ', like ' + fr.sig + ', but got ' + n.args.length);
      if (n.fn === 'RELATED') {
        if (n.args.some(function (a) { return a.t !== 'str'; })) throw oops(n.at, 'RELATED needs the table and the field as text in quotes, like ' + fr.example);
        var ways = pathTo(d, n.args[0].v), cx = ctxOn(srcOf(d));
        if (!ways.length) throw oops(n.at, 'There is no relationship from this table to “' + n.args[0].v + '”' + (cx ? ' in the context ' + cx.label + ' (pick another context in the Source tab)' : '') + '. Related tables: ' + (related(d).map(function (r) { return r.left === d ? r.right : r.left; }).join(', ') || 'none'));
        if (ways.length > 1) throw oops(n.at, 'There are ' + ways.length + ' ways from this table to “' + n.args[0].v + '” (' + ways.map(function (w) { return w.map(function (r) { return r.id; }).join(' then '); }).join('; or ') + '): the relationships form a loop. Pick a context in the Source tab: ' + contexts(srcOf(d)).map(function (c) { return c.label; }).join(', '));
        if (!S.fieldOf(n.args[0].v, n.args[1].v)) throw oops(n.args[1].at || n.at, '“' + n.args[0].v + '” has no field called “' + n.args[1].v + '”');
        return (n.lv = 'row');
      }
      var agg = fr.level === 'agg' && !((n.fn === 'MIN' || n.fn === 'MAX') && n.args.length === 2), ls = n.args.map(lv);
      if (agg) { if (ls.indexOf('agg') >= 0) { var ac = aggRef(n.args); throw oops(n.at, ac ? '[' + ac.name + '] is already a total (an aggregate calculation, one value per mark), so ' + n.fn + '([' + ac.name + ']) would total a total. Use [' + ac.name + '] on its own' : n.fn + ' holds another total inside it. Take one of them away'); } return (n.lv = 'agg'); }
      return (n.lv = mix(ls, n));
    }
    var kids = n.t === 'un' ? [n.a] : n.t === 'bin' ? [n.a, n.b] : n.t === 'if' ? [].concat.apply([], n.cs).concat(n.el ? [n.el] : []) : [n.x].concat([].concat.apply([], n.ws)).concat(n.el ? [n.el] : []);
    return (n.lv = mix(kids.map(lv), n, kids));
  }
  /* R7-01: the levels of the calculations a formula uses (compiled on demand, a loop answers 'row' and is named by build) */
  var LVSEEN = {};
  function calcLv(nd, d) {
    if (nd.c && nd.c.lv) return nd.c.lv; if (LVSEEN[nd.id]) return 'row';
    LVSEEN[nd.id] = 1; try { var c = compile(nd.row.expr, d); if (!c.err) nd.c = c; return c.lv || 'row'; } finally { delete LVSEEN[nd.id]; }
  }
  function aggRef(ks) { var o = null; (function walk(k) { if (!k || o) return; if (k.t === 'ref' && k.calc) o = k; [k.a, k.b, k.e, k.x, k.el].concat(k.args || [], [].concat.apply([], k.cs || []), [].concat.apply([], k.ws || [])).forEach(walk); })({ args: ks }); return o; }
  function mix(ls, n, kids) {
    if (ls.indexOf('agg') >= 0 && ls.indexOf('row') >= 0) {
      var raw = (kids || n.args || []).filter(function (k) { return k.lv === 'row'; })[0], nm = raw && raw.t === 'ref' ? '[' + raw.name + ']' : 'a plain row value', ac = aggRef(kids || n.args || []);
      if (ac) throw oops(n.at || (raw && raw.at) || 0, '[' + ac.name + '] is an aggregate calculation (one value per mark), and ' + nm + ' has one value per row: the two can’t be mixed. Wrap ' + nm + ' in a total (SUM, AVG, MIN, MAX or ATTR), or fix its level with { FIXED … }');
      throw oops(n.at || (raw && raw.at) || 0, 'This mixes a total (like SUM) with ' + nm + ', which has one value per row. Wrap ' + nm + ' in a total too (SUM, AVG, MIN, MAX or ATTR), or fix its level with { FIXED … }');
    }
    return ls.indexOf('agg') >= 0 ? 'agg' : ls.indexOf('row') >= 0 ? 'row' : 'const';
  }
  /* ---- the vocabulary beyond the core, mostly rows: a function row with a body is that formula, $1 its first value ---- */
  var BODY = {};
  function expand(n, fr, lv) {
    if (n.args.length < +fr.min || n.args.length > +fr.max) throw oops(n.at, n.fn + ' takes ' + (fr.min === fr.max ? fr.min : fr.min + ' to ' + fr.max) + ' value' + (fr.max === '1' ? '' : 's') + ', like ' + fr.sig + ', but got ' + n.args.length);
    n.args.forEach(function (a) { if (a.t === 'table' && a.name) return; });
    var b = BODY[n.fn] || (BODY[n.fn] = parse(fr.body)), args = n.args;
    var asCond = function (a) { return a && a.t === 'table' ? { t: 'bool', v: true, id: ++uid } : a; };   /* a whole table as the first value of SUMX, COUNTROWS: every row */
    args.forEach(function (a) { if (a.t === 'table' && !tableNamed(a.name, dsId()) && !/^(ASC|DESC|DAY|WEEK|MONTH|QUARTER|YEAR)$/i.test(a.name)) throw oops(a.at, 'There is no table called \u201c' + a.name + '\u201d here'); });
    function copy(k) {
      if (!k || typeof k !== 'object') return k;
      if (k.t === 'arg') { var a = asCond(args[k.i - 1]); return a || { t: 'null', id: ++uid }; }
      var o = {}; Object.keys(k).forEach(function (key) { var v = k[key]; o[key] = Array.isArray(v) ? v.map(function (e) { return Array.isArray(e) ? e.map(copy) : copy(e); }) : v && typeof v === 'object' ? copy(v) : v; });
      o.id = ++uid; if (o.at == null) o.at = n.at; return o;
    }
    n.t = 'exp'; n.x = copy(b); return lv(n.x);
  }
  function tableNamed(name, d) {
    var l = String(name).toLowerCase(), all = [d].concat(related(d).map(function (r) { return r.left === d ? r.right : r.left; }));
    return all.filter(function (t) { var ds = S.byId('datasets', t) || {}; return t.toLowerCase() === l || String(ds.title || '').toLowerCase() === l || String(ds.title || '').toLowerCase().replace(/^[^:]*:\s*/, '') === l; })[0] || null;
  }
  function relatedShort(n, d) {   /* RELATED('table'[field]) or RELATED([field]) as in DAX: the one related table that has the field */
    var a = n.args[0], tb, fld;
    if (a.t === 'tref') { tb = tableNamed(a.table, d); fld = a.name; }
    else if (a.t === 'ref') { fld = a.name; var near1 = related(d).map(function (r) { return r.left === d ? r.right : r.left; }), uniqF = function (t, i, all) { return all.indexOf(t) === i && S.fieldOf(t, fld); };
      var has = near1.filter(uniqF); if (!has.length) has = twoSteps(d).filter(function (t) { return near1.indexOf(t) < 0; }).filter(uniqF);   /* the nearest table that has it, as DAX follows the one relationship */
      if (!has.length) throw oops(a.at, 'No related table has a field called [' + fld + ']');
      if (has.length > 1) throw oops(a.at, 'More than one related table has [' + fld + '] (' + has.join(', ') + '): name it, like RELATED(\'' + has[0] + '\'[' + fld + '])');
      tb = has[0]; }
    else throw oops(n.at, 'RELATED takes a related table\u2019s field, like RELATED(\'table\'[field]) or RELATED("table", "field")');
    n.args = [{ t: 'str', v: tb || a.table, id: ++uid }, { t: 'str', v: fld, at: a.at, id: ++uid }];
  }
  function twoSteps(d) { var out = []; related(d).forEach(function (r) { var m = r.left === d ? r.right : r.left; activeRels(m).forEach(function (r2) { var f = r2.left === m ? r2.right : r2.right === m ? r2.left : null; if (f && f !== d) out.push(f); }); }); return out; }
  var TIME = { DATESYTD: ['todate', 'year'], DATESQTD: ['todate', 'quarter'], DATESMTD: ['todate', 'month'], SAMEPERIODLASTYEAR: ['shift', 'year', -1], PREVIOUSYEAR: ['prev', 'year'], PREVIOUSQUARTER: ['prev', 'quarter'], PREVIOUSMONTH: ['prev', 'month'], PREVIOUSDAY: ['prev', 'day'], NEXTDAY: ['next', 'day'], NEXTYEAR: ['next', 'year'], NEXTQUARTER: ['next', 'quarter'], NEXTMONTH: ['next', 'month'] };
  function fieldNode(a) { return a.t === 'ref' ? a.f : a.t === 'tref' && a.x && a.x.t === 'ref' ? a.x.f : null; }
  function calcCheck(n, lv, d) {   /* DAX CALCULATE(total, filters…): each filter is a condition, or ALL / ALLEXCEPT / REMOVEFILTERS / KEEPFILTERS / a time filter */
    if (!n.args.length) throw oops(n.at, 'CALCULATE needs a total first, like CALCULATE(SUM([x]), [region] = "Asia")');
    if (lv(n.args[0]) === 'row') throw oops(n.args[0].at || n.at, 'CALCULATE works out a total: give it one, like CALCULATE(SUM([x]), \u2026)');
    n.mods = n.args.slice(1).map(function (a) {
      var f = a.t === 'call' ? a.fn : '', k = [];
      var cols = function (list) { return list.map(function (c) { if (c.t === 'table') return null; lv(c); var fn = fieldNode(c); if (!fn) throw oops(c.at || a.at, f + ' takes fields, like ' + FN[f].example); return fn; }).filter(Boolean); };
      if (/^(ALL|REMOVEFILTERS|ALLSELECTED|ALLNOBLANKROW)$/.test(f)) { k = cols(a.args); return k.length ? { k: 'all', cols: k } : { k: 'allall' }; }
      if (f === 'ALLEXCEPT') return { k: 'except', cols: cols(a.args) };
      if (f === 'KEEPFILTERS') { if (a.args.length !== 1 || lv(a.args[0]) === 'agg') throw oops(a.at, 'KEEPFILTERS takes one condition on rows, like KEEPFILTERS([region] = "Asia")'); return { k: 'keep', c: a.args[0] }; }
      if (f === 'USERELATIONSHIP' || f === 'CROSSFILTER') throw oops(a.at, f + ': here the relationship in use is picked with a context in the Source tab (rows/contexts), not inside the formula');
      if (f === 'DATESBETWEEN' || f === 'DATESINPERIOD') {
        if (a.args.length !== (f === 'DATESBETWEEN' ? 3 : 4)) throw oops(a.at, f + ' takes ' + FN[f].sig);
        lv(a.args[0]); var bf = fieldNode(a.args[0]); if (!bf) throw oops(a.at, f + ' takes a date field first, like ' + FN[f].example);
        a.args.slice(1, 3).forEach(lv);
        return f === 'DATESBETWEEN' ? { k: 'between', f: bf, from: a.args[1], to: a.args[2] } : { k: 'inperiod', f: bf, from: a.args[1], n: a.args[2], part: a.args[3].t === 'table' ? a.args[3].name.toLowerCase() : 'day' };
      }
      if (TIME[f] || f === 'DATEADD' && a.args.length === 3 && a.args[2].t === 'table' || f === 'PARALLELPERIOD') {
        var dcol = a.args[0]; lv(dcol); var df = fieldNode(dcol); if (!df) throw oops(a.at, f + ' takes a date field first, like ' + (FN[f] || FN.DATEADD).example);
        if (TIME[f]) return { k: TIME[f][0], part: TIME[f][1], n: TIME[f][2] || 0, f: df };
        var nn = num(ev(a.args[1], {}, {})); if (nn == null) throw oops(a.at, f + ' needs a whole number of periods, like -1');
        return { k: f === 'DATEADD' ? 'shift' : 'parallel', part: a.args[2].name.toLowerCase(), n: nn, f: df };
      }
      var cl = lv(a); if (cl === 'agg') throw oops(a.at || n.at, 'A filter in CALCULATE tests each row, like [region] = "Asia"; a total can\u2019t be a filter');
      var used = []; (function walk(x) { if (!x || typeof x !== 'object') return; if (x.t === 'ref' && x.f && used.indexOf(x.f) < 0) used.push(x.f); ['a', 'b', 'e', 'x', 'el'].forEach(function (key) { walk(x[key]); }); (x.args || []).concat(x.list || []).forEach(walk); [].concat.apply([], x.cs || []).concat([].concat.apply([], x.ws || [])).forEach(walk); })(a);
      return { k: 'cond', c: a, cols: used };
    });
    return 'agg';
  }
  var KS = {}, KSLOAD = {}, KSREV = 0;
  function flagOf(id) { var all = window.SUITE_KEYSETS ? SUITE_KEYSETS.all() : (R.keysets || []); return all.filter(function (k) { return k.id === id; })[0]; }
  function flagCheck(n, d, refs) {   /* KEYFLAG("id"): true when this row's key is in the key flag (rows/keysets-*.csv), e.g. members with heart failure on the tall side */
    if (n.args.length !== 1 || n.args[0].t !== 'str') throw oops(n.at, 'KEYFLAG takes a key flag\u2019s id in quotes, like KEYFLAG("gw-chf-now")');
    var k = flagOf(n.args[0].v); if (!k) throw oops(n.at, 'There is no key flag called \u201c' + n.args[0].v + '\u201d' + ((R.keysets || []).length ? '. Flags: ' + (R.keysets || []).map(function (x) { return x.id; }).slice(0, 8).join(', ') : ''));
    if (!S.fieldOf(d, k.key)) throw oops(n.at, 'This table has no ' + k.key + ' field, so the key flag \u201c' + k.label + '\u201d can\u2019t reach it');
    n.ks = k; refs.push(k.key); return 'row';
  }
  function flagKeys(k) {
    if (KS[k.id]) return KS[k.id];
    if (k.keys) { KS[k.id] = {}; k.keys.forEach(function (v) { KS[k.id][v] = 1; }); return KS[k.id]; }
    var rows = BASE[k.from] || S.D[k.from];
    if (!rows) { if (!KSLOAD[k.id] && S.load) { KSLOAD[k.id] = 1; Promise.resolve(S.load(k.from, { only: true })).then(function () { KSREV++; if (A() && A().paint) A().paint(); }); } return null; }
    var P = window.SUITE_KEYSETS, cs = P ? P.parse(k.where) : [], set = {};
    rows.forEach(function (r) { if (cs.every(function (c) { return P.test(c, r[c.f]); })) { var v = r[k.key]; if (v != null && v !== '') set[v] = 1; } });
    return (KS[k.id] = set);
  }
  function compile(src, d) {   /* parse (cached by text) then check against today's names */
    var NM = names(d), refs = [], ast;
    try { ast = PC[src] || (PC[src] = parse(src)); var lv = check(ast, NM, d, refs); return { ast: ast, lv: lv, refs: refs, tc: !!refs.tc }; }
    catch (e) { if (!e.plain) throw e; return { err: e.message, at: e.at || 0 }; }
  }

  /* ---- evaluating: row by row, or over the rows under one mark (aggregate), with fixed levels cached per pass ---- */
  var nz = function (v) { return v === '' || v === undefined ? null : v; };
  var num = function (v) { return v == null || v === '' ? null : typeof v === 'number' ? v : isNaN(+v) ? null : +v; };
  var truthy = function (v) { return v != null && v !== false && v !== 0 && v !== ''; };
  function eq(a, b) { return a === b || (a != null && b != null && String(a) === String(b)); }
  function binop(op, a, b) {
    if (op === 'AND') return truthy(a) && truthy(b);
    if (op === '&') return (a == null ? '' : typeof a === 'boolean' ? (a ? 'TRUE' : 'FALSE') : String(a)) + (b == null ? '' : typeof b === 'boolean' ? (b ? 'TRUE' : 'FALSE') : String(b));   /* DAX: blank joins as nothing */
    if (op === 'OR') return truthy(a) || truthy(b);
    if (op === '=' || op === '!=') { if (a === '') a = null; if (b === '') b = null; }   /* an empty text and a missing value are the same thing in the data */
    if (a == null || b == null) return op === '=' ? a == null && b == null : op === '!=' ? !(a == null && b == null) : null;
    if (op === '=') return eq(a, b); if (op === '!=') return !eq(a, b);
    if (op === '+' && (typeof a === 'string' && isNaN(+a) || typeof b === 'string' && isNaN(+b))) return String(a) + String(b);
    var x = num(a), y = num(b), both = x != null && y != null;
    if (/^[<>]=?$/.test(op)) { var l = both ? x : String(a), r = both ? y : String(b); return op === '<' ? l < r : op === '<=' ? l <= r : op === '>' ? l > r : l >= r; }
    if (!both) return null;
    return op === '+' ? x + y : op === '-' ? x - y : op === '*' ? x * y : op === '/' ? (y ? x / y : null) : op === '%' ? (y ? x % y : null) : Math.pow(x, y);
  }
  var AGG = {
    SUM: function (v) { var n = v.map(num).filter(function (x) { return x != null; }); return n.length ? n.reduce(function (a, b) { return a + b; }, 0) : null; },
    AVG: function (v) { var n = v.map(num).filter(function (x) { return x != null; }); return n.length ? n.reduce(function (a, b) { return a + b; }, 0) / n.length : null; },
    MIN: function (v) { var n = v.filter(function (x) { return x != null; }); return n.length ? n.reduce(function (a, b) { return binop('<', b, a) ? b : a; }) : null; },
    MAX: function (v) { var n = v.filter(function (x) { return x != null; }); return n.length ? n.reduce(function (a, b) { return binop('>', b, a) ? b : a; }) : null; },
    MEDIAN: function (v) { var n = v.map(num).filter(function (x) { return x != null; }).sort(function (a, b) { return a - b; }); return n.length ? (n.length % 2 ? n[(n.length - 1) / 2] : (n[n.length / 2 - 1] + n[n.length / 2]) / 2) : null; },
    COUNT: function (v) { return v.filter(function (x) { return x != null; }).length; },
    COUNTD: function (v) { var values = new Set(); v.forEach(function (x) { if (x != null) values.add(x); }); return values.size; },
    ATTR: function (v) { var n = v.filter(function (x) { return x != null; }); return n.length && n.every(function (x) { return eq(x, n[0]); }) ? n[0] : null; }
  };
  /* dates: a year number, "YYYY-MM" or "YYYY-MM-DD"; out as "YYYY-MM-DD" */
  function dt(v) { if (v == null || v === '') return null; if (typeof v === 'number') return new Date(Date.UTC(v, 0, 1)); var m = /^(\d{4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?/.exec(String(v)); return m ? new Date(Date.UTC(+m[1], (+m[2] || 1) - 1, +m[3] || 1)) : null; }
  var iso = function (d) { return d ? d.toISOString().slice(0, 10) : null; };
  var MONTHS = 'January February March April May June July August September October November December'.split(' '), DAYS = 'Sunday Monday Tuesday Wednesday Thursday Friday Saturday'.split(' ');
  function part(p, d) {
    p = String(p).toLowerCase(); if (!d) return null; var y = d.getUTCFullYear(), m = d.getUTCMonth();
    return p === 'year' ? y : p === 'quarter' ? Math.floor(m / 3) + 1 : p === 'month' ? m + 1 : p === 'day' ? d.getUTCDate() : p === 'weekday' ? d.getUTCDay() + 1 :
      p === 'dayofyear' ? Math.floor((d - Date.UTC(y, 0, 1)) / 864e5) + 1 : p === 'week' ? Math.floor((d - Date.UTC(y, 0, 1)) / 864e5 / 7) + 1 : null;
  }
  function trunc(p, d) { if (!d) return null; p = String(p).toLowerCase(); var y = d.getUTCFullYear(), m = d.getUTCMonth(); return p === 'year' ? new Date(Date.UTC(y, 0, 1)) : p === 'quarter' ? new Date(Date.UTC(y, m - m % 3, 1)) : p === 'month' ? new Date(Date.UTC(y, m, 1)) : p === 'week' ? new Date(d - d.getUTCDay() * 864e5) : d; }
  function addTo(p, n, d) { if (!d || n == null) return null; p = String(p).toLowerCase(); var o = new Date(d.getTime()); if (p === 'day') o.setUTCDate(o.getUTCDate() + n); else if (p === 'week') o.setUTCDate(o.getUTCDate() + 7 * n); else if (p === 'month') o.setUTCMonth(o.getUTCMonth() + n); else if (p === 'quarter') o.setUTCMonth(o.getUTCMonth() + 3 * n); else if (p === 'year') o.setUTCFullYear(o.getUTCFullYear() + n); return o; }
  function diff(p, a, b) { if (!a || !b) return null; p = String(p).toLowerCase(); var mo = (b.getUTCFullYear() - a.getUTCFullYear()) * 12 + b.getUTCMonth() - a.getUTCMonth(); return p === 'day' ? Math.round((b - a) / 864e5) : p === 'week' ? Math.floor(Math.round((b - a) / 864e5) / 7) : p === 'month' ? mo : p === 'quarter' ? Math.floor(mo / 3) : p === 'year' ? b.getUTCFullYear() - a.getUTCFullYear() : null; }
  var str = function (v) { return v == null ? null : String(v); };
  var FX = {   /* row functions: arguments already worked out; a missing value gives a missing answer unless the function is about missing values */
    ABS: Math.abs, FLOOR: Math.floor, CEILING: Math.ceil, SQRT: Math.sqrt, LN: Math.log, EXP: Math.exp, POWER: Math.pow,
    ROUND: function (x, d) { var k = Math.pow(10, d || 0); return Math.round(x * k) / k; }, LOG: function (x, b) { return Math.log(x) / Math.log(b || 10); },
    MIN: function (a, b) { return binop('<', a, b) ? a : b; }, MAX: function (a, b) { return binop('>', a, b) ? a : b; },
    LEFT: function (s, n) { return String(s).slice(0, n); }, RIGHT: function (s, n) { return String(s).slice(-n); }, MID: function (s, a, n) { return String(s).substr(a - 1, n == null ? undefined : n); },
    LEN: function (s) { return String(s).length; }, UPPER: function (s) { return String(s).toUpperCase(); }, LOWER: function (s) { return String(s).toLowerCase(); }, TRIM: function (s) { return String(s).trim(); },
    CONTAINS: function (s, t) { return String(s).indexOf(t) >= 0; }, STARTSWITH: function (s, t) { return String(s).indexOf(t) === 0; }, ENDSWITH: function (s, t) { s = String(s); return s.slice(s.length - String(t).length) === String(t); },
    REPLACE: function (s, a, b, c) { if (c !== undefined) { s = String(s); return s.slice(0, a - 1) + String(c) + s.slice(a - 1 + b); } return String(s).split(a).join(b); }, STR: str, FLOAT: num, INT: function (v) { v = num(v); return v == null ? null : Math.trunc(v); },
    YEAR: function (v) { return part('year', dt(v)); }, MONTH: function (v) { return part('month', dt(v)); }, DAY: function (v) { return part('day', dt(v)); },
    DATEPART: function (p, v) { return part(p, dt(v)); }, DATETRUNC: function (p, v) { return iso(trunc(p, dt(v))); }, DATEDIFF: function (p, a, b) { return diff(p, dt(a), dt(b)); },
    DATEADD: function (p, n, v) { return iso(addTo(p, num(n), dt(v))); }, MAKEDATE: function (y, m, d) { return iso(new Date(Date.UTC(y, m - 1, d))); }, TODAY: function () { return iso(new Date()); },
    DATENAME: function (p, v) { var d = dt(v), x = part(p, d); return x == null ? null : String(p).toLowerCase() === 'month' ? MONTHS[x - 1] : String(p).toLowerCase() === 'weekday' ? DAYS[x - 1] : String(x); },
    USERROLE: function () { return SEM.role || signedRole() || 'Everyone'; }, ISMEMBEROF: function (r) { return (SEM.role || signedRole()) === r; },
    USER: function (a) { var v = window.SUITE_SECURITY && SUITE_SECURITY.attr(String(a)); return v == null ? null : v; }, USERNAME: function () { return window.SUITE_SECURITY ? SUITE_SECURITY.me().user : 'owner'; }
  };
  /* primitives beyond the core: only what a body row can't say (trigonometry, text search, regular expressions, date parsing) */
  var re = function (p) { try { return new RegExp(String(p)); } catch (e) { return null; } };
  var pad2 = function (v) { return (v < 10 ? '0' : '') + v; };
  function isoWeek(d) { var t = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate())), wd = t.getUTCDay() || 7; t.setUTCDate(t.getUTCDate() + 4 - wd); var y0 = Date.UTC(t.getUTCFullYear(), 0, 1); return { year: t.getUTCFullYear(), week: Math.ceil(((t - y0) / 864e5 + 1) / 7), day: wd }; }
  function parseWith(fmt, s) {   /* DATEPARSE: yyyy, MM, dd, HH, mm, ss and MMM month names, the rest taken as written */
    var f = String(fmt), v = String(s), parts = {}, rx = '', toks = [], m, i = 0;
    var T2 = [['yyyy', '(\\d{4})', 'y'], ['MMMM', '([A-Za-z]+)', 'M3'], ['MMM', '([A-Za-z]{3})', 'M3'], ['MM', '(\\d{1,2})', 'M'], ['dd', '(\\d{1,2})', 'd'], ['HH', '(\\d{1,2})', 'H'], ['mm', '(\\d{1,2})', 'm'], ['ss', '(\\d{1,2})', 's'], ['yy', '(\\d{2})', 'y2'], ['M', '(\\d{1,2})', 'M'], ['d', '(\\d{1,2})', 'd']];
    while (i < f.length) { var hit = T2.filter(function (t) { return f.substr(i, t[0].length) === t[0]; })[0]; if (hit) { rx += hit[1]; toks.push(hit[2]); i += hit[0].length; } else { rx += f[i].replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); i++; } }
    if (!(m = new RegExp('^' + rx + '$').exec(v.trim()))) return null;
    toks.forEach(function (t, j) { parts[t] = m[j + 1]; });
    var mon = parts.M ? +parts.M : parts.M3 ? MONTHS.map(function (x) { return x.slice(0, 3).toLowerCase(); }).indexOf(parts.M3.slice(0, 3).toLowerCase()) + 1 : 1, yr = parts.y ? +parts.y : parts.y2 ? 2000 + +parts.y2 : 1900;
    if (!mon) return null; var out = new Date(Date.UTC(yr, mon - 1, parts.d ? +parts.d : 1, +parts.H || 0, +parts.m || 0, +parts.s || 0));
    return parts.H || parts.m || parts.s ? out.toISOString().slice(0, 19).replace('T', ' ') : iso(out);
  }
  function fmtNum(v, f) {   /* FORMAT(value, "0.00" | "#,##0" | "0%" | "yyyy-mm-dd" | "mmm yyyy") */
    f = String(f); var d0 = dt(v);
    if (/y{2,4}|mmm|dd/i.test(f) && typeof v !== 'number' && d0) return f.replace(/yyyy/gi, d0.getUTCFullYear()).replace(/mmmm/gi, MONTHS[d0.getUTCMonth()]).replace(/mmm/gi, MONTHS[d0.getUTCMonth()].slice(0, 3)).replace(/mm/gi, pad2(d0.getUTCMonth() + 1)).replace(/dd/gi, pad2(d0.getUTCDate()));
    var x = num(v); if (x == null) return String(v); var pct = /%$/.test(f); if (pct) x *= 100;
    var dec = (/\.(0+)/.exec(f) || ['', ''])[1].length, t = Math.abs(x).toFixed(dec); if (/#,|0,0/.test(f)) { var q = t.split('.'); q[0] = q[0].replace(/\B(?=(\d{3})+(?!\d))/g, ','); t = q.join('.'); }
    return (x < 0 ? '-' : '') + t + (pct ? '%' : '');
  }
  Object.assign(FX, {
    SINH: Math.sinh, COSH: Math.cosh, TANH: Math.tanh, ASINH: Math.asinh, ACOSH: Math.acosh, ATANH: Math.atanh,
    RAND: function () { return Math.random(); }, RANDBETWEEN: function (a, b) { a = Math.ceil(a); b = Math.floor(b); return a + Math.floor(Math.random() * (b - a + 1)); },
    BITAND: function (a, b) { return Number(BigInt(Math.trunc(a)) & BigInt(Math.trunc(b))); }, BITOR: function (a, b) { return Number(BigInt(Math.trunc(a)) | BigInt(Math.trunc(b))); }, BITXOR: function (a, b) { return Number(BigInt(Math.trunc(a)) ^ BigInt(Math.trunc(b))); },
    BITLSHIFT: function (a, n) { return Number(BigInt(Math.trunc(a)) << BigInt(Math.trunc(n))); }, BITRSHIFT: function (a, n) { return Number(BigInt(Math.trunc(a)) >> BigInt(Math.trunc(n))); },
    NETWORKDAYS: function (a, b) { var x = dt(a), y = dt(b); if (!x || !y) return null; var sg = x <= y ? 1 : -1, lo = sg > 0 ? x : y, hi = sg > 0 ? y : x, n = 0; for (var d = new Date(lo.getTime()); d <= hi; d.setUTCDate(d.getUTCDate() + 1)) { var w = d.getUTCDay(); if (w && w !== 6) n++; } return sg * n; },
    SIN: Math.sin, COS: Math.cos, TAN: Math.tan, ASIN: Math.asin, ACOS: Math.acos, ATAN: Math.atan, ATAN2: Math.atan2, COT: function (x) { return 1 / Math.tan(x); },
    PI: function () { return Math.PI; }, RADIANS: function (x) { return x * Math.PI / 180; }, DEGREES: function (x) { return x * 180 / Math.PI; },
    SIGN: function (x) { return x > 0 ? 1 : x < 0 ? -1 : 0; }, DIV: function (a, b) { return b ? Math.trunc(a / b) : null; }, SQUARE: function (x) { return x * x; },
    TRUNC: function (x, d) { var k = Math.pow(10, d || 0); return Math.trunc(x * k) / k; }, MOD: function (a, b) { return b ? a - b * Math.floor(a / b) : null; },
    CEILING: function (x, sg) { return sg ? Math.ceil(x / sg) * sg : Math.ceil(x); }, FLOOR: function (x, sg) { return sg ? Math.floor(x / sg) * sg : Math.floor(x); },
    ROUNDUP: function (x, d) { var k = Math.pow(10, d || 0); return (x < 0 ? -1 : 1) * Math.ceil(Math.abs(x) * k - 1e-9) / k; }, ROUNDDOWN: function (x, d) { var k = Math.pow(10, d || 0); return Math.trunc(x * k) / k; },
    MROUND: function (x, m) { return m ? Math.round(x / m) * m : null; }, FACT: function (n) { if (n < 0) return null; var f = 1; for (var i = 2; i <= Math.floor(n); i++) f *= i; return f; },
    GCD: function (a, b) { a = Math.abs(Math.trunc(a)); b = Math.abs(Math.trunc(b)); while (b) { var t = b; b = a % b; a = t; } return a; },
    FIND: function (s, t, st) { var k = String(s).indexOf(String(t), st ? st - 1 : 0); return k + 1; },
    FINDNTH: function (s, t, n) { s = String(s); t = String(t); var k = -1; for (var i = 0; i < n; i++) { k = s.indexOf(t, k + 1); if (k < 0) return 0; } return k + 1; },
    SEARCH: function (t, s, st, nf) { var k = String(s).toLowerCase().indexOf(String(t).toLowerCase(), st ? st - 1 : 0); return k < 0 ? (nf == null ? null : nf) : k + 1; },
    SPLIT: function (s, d, n) { var a = String(s).split(String(d)); var i = n < 0 ? a.length + n : n - 1; return i >= 0 && i < a.length ? a[i] : ''; },
    SPACE: function (n) { return new Array(Math.max(0, Math.floor(n)) + 1).join(' '); }, REPT: function (s, n) { return new Array(Math.max(0, Math.floor(n)) + 1).join(String(s)); },
    ASCII: function (s) { return String(s).length ? String(s).charCodeAt(0) : null; }, CHAR: function (n) { return String.fromCharCode(n); },
    LTRIM: function (s) { return String(s).replace(/^\s+/, ''); }, RTRIM: function (s) { return String(s).replace(/\s+$/, ''); },
    LTRIM_THIS: function (s, t) { s = String(s); t = String(t); while (t && s.indexOf(t) === 0) s = s.slice(t.length); return s; }, RTRIM_THIS: function (s, t) { s = String(s); t = String(t); while (t && s.length >= t.length && s.slice(s.length - t.length) === t) s = s.slice(0, s.length - t.length); return s; },
    PROPER: function (s) { return String(s).toLowerCase().replace(/(^|[^A-Za-z\u00C0-\u024F'])([a-z\u00E0-\u024F])/g, function (_, a, b) { return a + b.toUpperCase(); }); },
    EXACT: function (a, b) { return String(a) === String(b); },
    REGEXP_MATCH: function (s, p) { var r = re(p); return r ? r.test(String(s)) : null; },
    REGEXP_EXTRACT: function (s, p) { var r = re(p), m = r && r.exec(String(s)); return m ? (m.length > 1 ? m[1] : m[0]) : null; },
    REGEXP_EXTRACT_NTH: function (s, p, n) { var r = re(p), m = r && r.exec(String(s)); return m && m[n] != null ? m[n] : null; },
    REGEXP_REPLACE: function (s, p, t) { var r = re(p); return r ? String(s).replace(new RegExp(r.source, 'g'), String(t)) : null; },
    NOW: function () { return new Date().toISOString().slice(0, 19).replace('T', ' '); },
    DATE: function (a, m, d) { return m == null ? iso(dt(a)) : iso(new Date(Date.UTC(a, m - 1, d == null ? 1 : d))); },
    DATETIME: function (v) { var m = /^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(:\d{2})?)/.exec(String(v)); return m ? m[1] + ' ' + (m[3] ? m[2] : m[2] + ':00') : dt(v) ? iso(dt(v)) + ' 00:00:00' : null; },
    DATEPARSE: parseWith, ISDATE: function (v) { return !!dt(v) && /^\d{4}(-\d{1,2}(-\d{1,2})?)?/.test(String(v)); },
    MAKEDATETIME: function (d, t) { var a = iso(dt(d)); return a ? a + ' ' + String(t).slice(0, 8) : null; }, MAKETIME: function (h, m, sc) { return pad2(h) + ':' + pad2(m) + ':' + pad2(sc); },
    ISOYEAR: function (v) { var d = dt(v); return d ? isoWeek(d).year : null; }, ISOWEEK: function (v) { var d = dt(v); return d ? isoWeek(d).week : null; }, ISOWEEKDAY: function (v) { var d = dt(v); return d ? isoWeek(d).day : null; },
    ISOQUARTER: function (v) { var d = dt(v); return d ? Math.min(4, Math.floor((isoWeek(d).week - 1) / 13) + 1) : null; },
    EOMONTH: function (v, n) { var d = dt(v); return d ? iso(new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + (n || 0) + 1, 0))) : null; },
    HOUR: function (v) { var m = /[T ](\d{1,2}):/.exec(String(v)); return m ? +m[1] : 0; }, MINUTE: function (v) { var m = /[T ]\d{1,2}:(\d{2})/.exec(String(v)); return m ? +m[1] : 0; }, SECOND: function (v) { var m = /[T ]\d{1,2}:\d{2}:(\d{2})/.exec(String(v)); return m ? +m[1] : 0; },
    FORMAT: fmtNum, HEXBINX: function (x, y) { var a = hexbin(x, y); return a[0]; }, HEXBINY: function (x, y) { var a = hexbin(x, y); return a[1]; },
    PARSE_URL: function (u, part) { try { var x = new URL(String(u)), p = String(part).toUpperCase(); return p === 'HOST' ? x.hostname : p === 'PATH' ? x.pathname : p === 'QUERY' ? x.search.slice(1) : p === 'REF' ? x.hash.slice(1) : p === 'PROTOCOL' ? x.protocol.replace(':', '') : p === 'FILE' ? x.pathname + x.search : null; } catch (e) { return null; } },
    PARSE_URL_QUERY: function (u, k) { try { return new URL(String(u)).searchParams.get(String(k)); } catch (e) { return null; } },
    HOST: function (u) { try { return new URL(String(u)).hostname; } catch (e) { return null; } },
    GET_JSON_OBJECT: function (j, path) { try { var o = JSON.parse(String(j)); String(path).replace(/^\$\.?/, '').split(/\.|\[|\]/).filter(Boolean).forEach(function (k) { o = o == null ? null : o[k]; }); return o == null ? null : typeof o === 'object' ? JSON.stringify(o) : o; } catch (e) { return null; } },
    USEC_TO_TIMESTAMP: function (u) { return new Date(u / 1000).toISOString().slice(0, 19).replace('T', ' '); }, TIMESTAMP_TO_USEC: function (v) { var d = dt(v); return d ? d.getTime() * 1000 : null; }
  });
  function hexbin(x, y) {   /* Tableau's HEXBINX/HEXBINY: the centre of the unit hexagon a point falls in */
    var r = Math.sqrt(3), cands = [];
    for (var j = Math.floor(y / (r / 2)) - 1; j <= Math.floor(y / (r / 2)) + 1; j++) for (var i = Math.floor(x) - 1; i <= Math.floor(x) + 1; i++) { var hx = i + (j % 2 ? 0.5 : 0), hy = j * r / 2; cands.push([hx, hy, (x - hx) * (x - hx) + (y - hy) * (y - hy)]); }
    cands.sort(function (a, b) { return a[2] - b[2]; }); return [cands[0][0], cands[0][1]];
  }
  var NULLOK = { COALESCE: function () { for (var i = 0; i < arguments.length; i++) if (arguments[i] != null && arguments[i] !== '') return arguments[i]; return null; },
    SWITCH: function () { var a = [].slice.call(arguments), v = a[0]; for (var i = 1; i + 1 < a.length; i += 2) if (eq(v, a[i])) return a[i + 1]; return a.length % 2 === 0 ? a[a.length - 1] : null; },   /* SWITCH(value, match, result, …, [else]); SWITCH(TRUE(), test, result, …) */
    COMBINEVALUES: function (d) { return [].slice.call(arguments, 1).map(function (v) { return v == null ? '' : String(v); }).join(d == null ? '' : String(d)); },
    CONCAT: function () { return [].slice.call(arguments).map(function (v) { return v == null ? '' : String(v); }).join(''); },
    ISBLANK: function (a) { return a == null || a === ''; }, ISNUMBER: function (a) { return typeof a === 'number'; }, ISTEXT: function (a) { return typeof a === 'string'; }, ISLOGICAL: function (a) { return typeof a === 'boolean'; },
    IFERROR: function (a, b) { return a == null || typeof a === 'number' && !isFinite(a) ? b : a; }, NOW: FX.NOW, PI: FX.PI,
    ZN: function (v) { return v == null ? 0 : v; }, IFNULL: function (a, b) { return a == null ? b : a; }, ISNULL: function (a) { return a == null; }, IIF: function (c, a, b, u) { return c == null && u !== undefined ? u : truthy(c) ? a : b === undefined ? null : b; }, USERROLE: FX.USERROLE, TODAY: FX.TODAY };
  /* ev(node, row, X, group): with a row, one value for that row; with no row, one value over the group (a mark's rows) */
  function ev(n, r, x, G) {
    if (!r && n.lv === 'row') return AGG.ATTR(G.map(function (rr) { return ev(n, rr, x); }));
    switch (n.t) {
      case 'num': case 'str': case 'bool': return n.v;
      case 'null': return null;
      case 'ref': if (n.calc && n.calc.c) return ev(n.calc.c.ast, null, x, G || [r]);   /* R7-01: an aggregate calculation, worked out over the mark's rows */
        return n.p ? pval(n.p) : nz(r[n.f]);
      case 'un': var a = ev(n.a, r, x, G); return n.op === 'NOT' ? !truthy(a) : a == null ? null : -num(a);
      case 'bin': return binop(n.op, ev(n.a, r, x, G), ev(n.b, r, x, G));
      case 'if': for (var i = 0; i < n.cs.length; i++) if (truthy(ev(n.cs[i][0], r, x, G))) return ev(n.cs[i][1], r, x, G); return n.el ? ev(n.el, r, x, G) : null;
      case 'case': var cv = ev(n.x, r, x, G); for (var j = 0; j < n.ws.length; j++) if (eq(cv, ev(n.ws[j][0], r, x, G))) return ev(n.ws[j][1], r, x, G); return n.el ? ev(n.el, r, x, G) : null;
      case 'lod': return lod(n, r, x);
      case 'exp': case 'tref': return ev(n.x, r, x, G);
      case 'in': var iv = ev(n.a, r, x, G); return iv == null ? null : n.list.some(function (k) { return eq(iv, ev(k, r, x, G)); });
      case 'call':
        var fr0 = FN[n.fn] || {};
        if (fr0.level === 'table') return tableCalc(n, x, G || [r]);
        if (n.fn === 'CALCULATE') return calcEval(n, x, G || [r]);
        if (n.fn === 'KEYFLAG') { var ks = flagKeys(n.ks); return ks ? !!ks[r[n.ks.key]] : null; }
        if (n.fn === 'ISINSCOPE') return (x.dims || []).indexOf(n.args[0].f) >= 0;
        if (AGGN[n.fn] && fr0.level === 'agg') return AGGN[n.fn](G || [r], n.args, x);
        if (n.lv === 'agg' && AGG[n.fn] && !(n.args.length === 2)) return AGG[n.fn]((G || [r]).map(function (rr) { return ev(n.args[0], rr, x); }));
        if (n.fn === 'RELATED') return relatedValue(x, n.args[0].v, n.args[1].v, r);
        var args = n.args.map(function (k) { return ev(k, r, x, G); });
        if (NULLOK[n.fn]) return NULLOK[n.fn].apply(null, args);
        if (args.some(function (v) { return v == null; })) return null;
        var out = FX[n.fn].apply(null, args); return typeof out === 'number' && !isFinite(out) ? null : out;
    }
    return null;
  }
  /* ---- statistics shared by the totals and the windows ---- */
  function nums(v) { return v.map(num).filter(function (x) { return x != null; }); }
  var STAT = {
    VAR: function (n) { if (n.length < 2) return null; var m = n.reduce(function (a, b) { return a + b; }, 0) / n.length; return n.reduce(function (a, b) { return a + (b - m) * (b - m); }, 0) / (n.length - 1); },
    VARP: function (n) { if (!n.length) return null; var m = n.reduce(function (a, b) { return a + b; }, 0) / n.length; return n.reduce(function (a, b) { return a + (b - m) * (b - m); }, 0) / n.length; },
    PCT: function (n, p, exc) {   /* linear between the nearest ranks: inclusive (Tableau PERCENTILE, PERCENTILE.INC) or exclusive (PERCENTILE.EXC) */
      n = n.slice().sort(function (a, b) { return a - b; }); p = num(p); if (!n.length || p == null || p < 0 || p > 1) return null;
      var h = exc ? p * (n.length + 1) - 1 : p * (n.length - 1); if (exc && (h < 0 || h > n.length - 1)) return null;
      var lo = Math.floor(h), hi = Math.ceil(h); return n[lo] + (h - lo) * (n[hi] - n[lo]);
    },
    COV: function (xs, ys, pop) { var pr = []; xs.forEach(function (x, i) { var a = num(x), b = num(ys[i]); if (a != null && b != null) pr.push([a, b]); }); var k = pr.length; if (k < (pop ? 1 : 2)) return null;
      var mx = pr.reduce(function (s, q) { return s + q[0]; }, 0) / k, my = pr.reduce(function (s, q) { return s + q[1]; }, 0) / k; return pr.reduce(function (s, q) { return s + (q[0] - mx) * (q[1] - my); }, 0) / (pop ? k : k - 1); },
    CORR: function (xs, ys) { var c = STAT.COV(xs, ys, true), pr = []; xs.forEach(function (x, i) { var a = num(x), b = num(ys[i]); if (a != null && b != null) pr.push([a, b]); }); if (c == null) return null;
      var sx = Math.sqrt(STAT.VARP(pr.map(function (q) { return q[0]; }))), sy = Math.sqrt(STAT.VARP(pr.map(function (q) { return q[1]; }))); return sx && sy ? c / (sx * sy) : null; }
  };
  /* totals that take more than one value, or rows as a condition (DAX iterators reach these through their body rows) */
  function each(G, k, x) { return G.map(function (rr) { return ev(k, rr, x); }); }
  var AGGN = {
    STDEV: function (G, a, x) { var v = STAT.VAR(nums(each(G, a[0], x))); return v == null ? null : Math.sqrt(v); },
    STDEVP: function (G, a, x) { var v = STAT.VARP(nums(each(G, a[0], x))); return v == null ? null : Math.sqrt(v); },
    VAR: function (G, a, x) { return STAT.VAR(nums(each(G, a[0], x))); }, VARP: function (G, a, x) { return STAT.VARP(nums(each(G, a[0], x))); },
    PERCENTILE: function (G, a, x) { return STAT.PCT(nums(each(G, a[0], x)), ev(a[1], G[0] || {}, x, G)); },
    'PERCENTILE.EXC': function (G, a, x) { return STAT.PCT(nums(each(G, a[0], x)), ev(a[1], G[0] || {}, x, G), true); },
    CORR: function (G, a, x) { return STAT.CORR(each(G, a[0], x), each(G, a[1], x)); },
    COVAR: function (G, a, x) { return STAT.COV(each(G, a[0], x), each(G, a[1], x)); }, COVARP: function (G, a, x) { return STAT.COV(each(G, a[0], x), each(G, a[1], x), true); },
    PRODUCT: function (G, a, x) { var n = nums(each(G, a[0], x)); return n.length ? n.reduce(function (p, b) { return p * b; }, 1) : null; },
    GEOMEAN: function (G, a, x) { var n = nums(each(G, a[0], x)); return n.length && n.every(function (v) { return v > 0; }) ? Math.exp(n.reduce(function (s, v) { return s + Math.log(v); }, 0) / n.length) : null; },
    COUNTBLANK: function (G, a, x) { return each(G, a[0], x).filter(function (v) { return v == null || v === ''; }).length; },
    CONCATENATEX: function (G, a, x) {   /* CONCATENATEX(table or condition, value, [between], [order by], [ASC|DESC]) */
      var out = [], keys = []; G.forEach(function (rr) { if (!truthy(ev(a[0], rr, x))) return; var v = ev(a[1], rr, x); if (v == null) return; out.push(v); keys.push(a[3] ? ev(a[3], rr, x) : 0); });
      if (a[3]) { var dsc = a[4] && /desc/i.test(String(a[4].t === 'table' ? a[4].name : ev(a[4], {}, x))), ix = out.map(function (_, i) { return i; }); ix.sort(function (p, q) { var c = binop('<', keys[p], keys[q]) ? -1 : binop('>', keys[p], keys[q]) ? 1 : 0; return dsc ? -c : c; }); out = ix.map(function (i) { return out[i]; }); }
      return out.join(a[2] ? String(ev(a[2], G[0] || {}, x)) : '');
    }
  };
  /* ---- across the marks of the view: addressed along the first key (usually the axis), one partition per value of the other keys.
     The views pass their marks through hooks.post (suite.js agg); anywhere else a table calculation sees one mark. ---- */
  function natural(L, marks) {
    var k0 = L.map(function (i) { return (marks[i].key || [])[0]; });
    if (k0.every(function (v) { return typeof v === 'number'; })) L.sort(function (a, b) { return marks[a].key[0] - marks[b].key[0]; });
    else if (k0.every(function (v) { return /^\d{4}(-\d\d?)?(-\d\d?)?$/.test(String(v)); })) L.sort(function (a, b) { var p = String(marks[a].key[0]), q = String(marks[b].key[0]); return p < q ? -1 : p > q ? 1 : 0; });
  }
  function tcFrame(marks) {
    var by = {}, pk = [], pos = [], keys = Object.create(null);
    marks.forEach(function (o, i) { var k = (o.key || []).slice(1).join('\u0001'); pk[i] = k; if (!by[k]) { by[k] = []; keys[k] = 1; } by[k].push(i); });
    var order = []; Object.keys(by).forEach(function (k) { natural(by[k], marks); by[k].forEach(function (i, j) { pos[i] = j; }); order = order.concat(by[k]); });
    return { marks: marks, by: by, pk: pk, pos: pos, order: order, cache: {}, prev: {}, i: 0 };
  }
  function tcPass(ast, x, marks) {   /* every mark worked out in order, so PREVIOUS_VALUE can read the one before */
    var T = x.tc = tcFrame(marks);
    T.order.forEach(function (i) { T.i = i; var v = ev(ast, null, x, marks[i].rows); T.prev[T.pk[i]] = v; marks[i].v = typeof v === 'number' && isFinite(v) ? v : 0; marks[i].empty = v == null; marks[i].tv = v; });
    x.tc = null;
  }
  function rankOf(f, vs, p, ord) {
    var me = num(vs[p]); if (me == null) return null;
    var asc = ord ? /^asc/i.test(ord) : f === 'RANK_PERCENTILE', n = vs.map(num).filter(function (v) { return v != null; });
    var better = n.filter(function (v) { return asc ? v < me : v > me; }).length, ties = n.filter(function (v) { return v === me; }).length;
    if (f === 'RANK') return better + 1;
    if (f === 'RANK_MODIFIED') return better + ties;
    if (f === 'RANK_DENSE') { var seen = {}; n.forEach(function (v) { if (asc ? v < me : v > me) seen[v] = 1; }); return Object.keys(seen).length + 1; }
    if (f === 'RANK_UNIQUE') { var before = 0; for (var j = 0; j < p; j++) if (num(vs[j]) === me) before++; return better + before + 1; }
    return n.length > 1 ? (better + ties - 1) / (n.length - 1) : 1;   /* RANK_PERCENTILE */
  }
  function tableCalc(n, x, G) {
    var T = x.tc || tcFrame([{ rows: G, key: [] }]), i = T.i, L = T.by[T.pk[i]], p = T.pos[i], f = n.fn, A = n.args;
    var at = function (k, j) { var ck = k.id + ':' + j; if (!(ck in T.cache)) { var si = T.i; T.i = j; T.cache[ck] = ev(k, null, x, T.marks[j].rows); T.i = si; } return T.cache[ck]; };
    var cnum = function (k, dflt) { if (!k) return dflt; var v = num(ev(k, null, x, G)); return v == null ? dflt : v; };
    var over = function (k, a, b) { var out = []; for (var j = Math.max(0, p + a); j <= Math.min(L.length - 1, p + b); j++) out.push(at(k, L[j])); return out; };
    if (f === 'INDEX') return p + 1;
    if (f === 'SIZE') return L.length;
    if (f === 'FIRST') return A.length ? at(A[0], L[0]) : -p;
    if (f === 'LAST') return A.length ? at(A[0], L[L.length - 1]) : L.length - 1 - p;
    if (f === 'LOOKUP') { var j = p + cnum(A[1], 0); return j >= 0 && j < L.length ? at(A[0], L[j]) : null; }
    if (f === 'PREVIOUS_VALUE') return p > 0 && T.pk[i] in T.prev ? T.prev[T.pk[i]] : at(A[0], i);
    if (f === 'TOTAL') return ev(A[0], null, x, [].concat.apply([], L.map(function (j2) { return T.marks[j2].rows; })));
    if (/^RANK/.test(f)) return rankOf(f, L.map(function (j2) { return at(A[0], j2); }), p, A[1] ? String(ev(A[1], {}, x)) : '');
    var m = /^(RUNNING|WINDOW)_(.+)$/.exec(f); if (!m) return null;
    var two = /^(CORR|COVAR|COVARP)$/.test(m[2]), s = two || m[2] === 'PERCENTILE' ? 2 : 1;
    var a = m[1] === 'RUNNING' ? -p : cnum(A[s], -p), b = m[1] === 'RUNNING' ? 0 : cnum(A[s + 1], L.length - 1 - p);
    var v1 = over(A[0], a, b);
    switch (m[2]) {
      case 'SUM': case 'AVG': case 'MIN': case 'MAX': case 'MEDIAN': case 'COUNT': return AGG[m[2]](v1.map(function (v) { return v == null ? null : v; }));
      case 'STDEV': var va = STAT.VAR(nums(v1)); return va == null ? null : Math.sqrt(va);
      case 'STDEVP': var vp = STAT.VARP(nums(v1)); return vp == null ? null : Math.sqrt(vp);
      case 'VAR': return STAT.VAR(nums(v1)); case 'VARP': return STAT.VARP(nums(v1));
      case 'PERCENTILE': return STAT.PCT(nums(v1), ev(A[1], {}, x));
      case 'CORR': return STAT.CORR(v1, over(A[1], a, b)); case 'COVAR': return STAT.COV(v1, over(A[1], a, b)); case 'COVARP': return STAT.COV(v1, over(A[1], a, b), true);
    }
    return null;
  }
  /* ---- DAX CALCULATE: the view's grain, less what ALL / ALLEXCEPT / a condition on a field / a time filter take away,
     then the conditions. With nothing taken away it is simply the mark's own rows, filtered. Like { EXCLUDE }, a widened
     grain reads the layer's rows, before the view's own quick filters. ---- */
  function timeOf(f, d) { var fd = S.fieldOf(d, f); return fd && fd.kind === 'time'; }
  function calcEval(n, x, G) {
    var dims = (x.dims || []).slice(), base = G[0] || {}, conds = [], time = null, wide = false;
    n.mods.forEach(function (m) {
      if (m.k === 'allall') { dims = []; wide = true; }
      else if (m.k === 'all') { dims = dims.filter(function (c) { return m.cols.indexOf(c) < 0; }); wide = true; }
      else if (m.k === 'except') { dims = dims.filter(function (c) { return m.cols.indexOf(c) >= 0; }); wide = true; }
      else if (m.k === 'keep') conds.push(m.c);
      else if (m.k === 'cond') { conds.push(m.c); if (m.cols.some(function (c) { return dims.indexOf(c) >= 0; })) { dims = dims.filter(function (c) { return m.cols.indexOf(c) < 0; }); wide = true; } }
      else { time = m; dims = dims.filter(function (c) { return c !== m.f && !timeOf(c, x.d); }); wide = true; }
    });
    var rows = G;
    if (!wide) { if (conds.length) rows = rows.filter(function (rr) { return conds.every(function (c) { return truthy(ev(c, rr, x)); }); }); return ev(n.args[0], null, x, rows); }
    var gk = dims.map(function (c) { return base[c]; }).join('\u0001'), vk = 'cv:' + n.id + ':' + dims.join(',') + ':' + gk;
    if (time) { var seen = {}; G.forEach(function (r) { seen[r[time.f]] = 1; }); vk += ':' + Object.keys(seen).sort().join('|'); }
    if (vk in x.lod) return x.lod[vk];   /* one answer per grain and dates, so the per-row column and every mark reuse it */
    var ck = 'cx:' + n.id + ':' + dims.join(','), idx = x.lod[ck];
    if (!idx) { idx = {}; (x.rows || G).forEach(function (rr) { if (!conds.every(function (c) { return truthy(ev(c, rr, x)); })) return; var k = dims.map(function (c) { return rr[c]; }).join('\u0001'); (idx[k] = idx[k] || []).push(rr); }); x.lod[ck] = idx; }
    rows = idx[gk] || [];
    if (time) rows = timeRows(time, rows, G, x);
    return (x.lod[vk] = ev(n.args[0], null, x, rows));
  }
  function timeRows(m, rows, G, x) {
    if (m.k === 'between' || m.k === 'inperiod') {   /* bounds worked out over the mark's rows (LASTDATE([month]) and the like) */
      var b0 = dt(ev(m.from, G[0] || {}, x, G)), b1 = m.k === 'between' ? dt(ev(m.to, G[0] || {}, x, G)) : null, nn = m.k === 'inperiod' ? num(ev(m.n, G[0] || {}, x, G)) : 0;
      if (m.k === 'inperiod') { if (!b0 || nn == null) return []; var e0 = addTo(m.part, nn, b0); b1 = nn < 0 ? b0 : e0; b0 = nn < 0 ? addTo('day', 1, e0) : b0; if (nn > 0) b1 = addTo('day', -1, e0); }
      return rows.filter(function (r) { var d = dt(r[m.f]); return d && (!b0 || d >= b0) && (!b1 || d <= b1); });
    }
    var ds = G.map(function (r) { return dt(r[m.f]); }).filter(Boolean); if (!ds.length) return [];
    var hi = new Date(Math.max.apply(null, ds)), lo = new Date(Math.min.apply(null, ds)), have = {}, per = {};
    ds.forEach(function (d) { have[iso(d)] = 1; per[iso(trunc(m.part, d))] = 1; });
    return rows.filter(function (r) { var d = dt(r[m.f]); if (!d) return false;
      if (m.k === 'todate') return d >= trunc(m.part, hi) && d <= hi;
      if (m.k === 'shift') return !!have[iso(addTo(m.part, -m.n, d))];
      if (m.k === 'parallel') return !!per[iso(trunc(m.part, addTo(m.part, -m.n, d)))];
      if (m.k === 'prev') return iso(trunc(m.part, d)) === iso(trunc(m.part, addTo(m.part, -1, lo)));
      if (m.k === 'next') return iso(trunc(m.part, d)) === iso(trunc(m.part, addTo(m.part, 1, hi)));
      return false; });
  }
  function lod(n, r, x) {
    var dims = n.dims.map(function (d) { return d.f; });
    if (n.kind === 'INCLUDE') dims = x.dims.concat(dims.filter(function (d) { return x.dims.indexOf(d) < 0; }));
    if (n.kind === 'EXCLUDE') dims = x.dims.filter(function (d) { return dims.indexOf(d) < 0; });
    var c = x.lod[n.id + ':' + dims.join(',')];
    if (!c) { var g = {}; x.rows.forEach(function (rr) { var k = dims.map(function (d) { return rr[d]; }).join('\u0001'); (g[k] = g[k] || []).push(rr); }); c = {}; Object.keys(g).forEach(function (k) { c[k] = ev(n.e, null, x, g[k]); }); x.lod[n.id + ':' + dims.join(',')] = c; }
    var v = c[dims.map(function (d) { return r[d]; }).join('\u0001')]; return v === undefined ? null : v;
  }
  /* RELATED: the other table added up to the relationship's keys (with that field's own aggregation), then matched: no fan-out */
  function keysOf(rel, d) { var ks = rel.keys.split(';').map(function (k) { return k.split('='); }); return rel.left === d ? { mine: ks.map(function (k) { return k[0]; }), theirs: ks.map(function (k) { return k[1]; }) } : { mine: ks.map(function (k) { return k[1]; }), theirs: ks.map(function (k) { return k[0]; }) }; }
  function baseRows(d) { return LAST[d] ? LAST[d].raw : BASE[d] || S.D[d] || []; }
  function relatedValue(x, table, field, r) {
    var key = 'rel:' + table + ':' + field, c = x.lod[key];
    if (!c) {
      var way = pathTo(x.d, table)[0] || [], rel = way[way.length - 1], fd = S.fieldOf(table, field) || {}, fn = aggFn(fd.agg) || AGG.SUM, g = {};
      if (way.length === 2) {   /* two steps: the far table added up to the far keys, carried to the middle table's keys, each far key counted once */
        var mid = way[0].left === x.d ? way[0].right : way[0].left, kf = keysOf(rel, mid), kn = keysOf(way[0], x.d), far = {}, near = {};
        baseRows(table).forEach(function (rr) { var kk = kf.theirs.map(function (t) { return rr[t]; }).join('\u0001'); (g[kk] = g[kk] || []).push(rr[field]); });
        Object.keys(g).forEach(function (kk) { far[kk] = fn(g[kk].map(nz)); });
        baseRows(mid).forEach(function (mr) { var a = kn.theirs.map(function (t) { return mr[t]; }).join('\u0001'), b = kf.mine.map(function (t) { return mr[t]; }).join('\u0001'); if (!(b in far)) return; (near[a] = near[a] || {})[b] = far[b]; });
        c = { k: { mine: kn.mine }, v: {} }; Object.keys(near).forEach(function (a) { c.v[a] = fn(Object.keys(near[a]).map(function (b) { return near[a][b]; })); }); x.lod[key] = c;
      } else {
      var k = keysOf(rel, x.d);
      baseRows(table).forEach(function (rr) { var kk = k.theirs.map(function (t) { return rr[t]; }).join('\u0001'); (g[kk] = g[kk] || []).push(rr[field]); });
      c = { k: k, v: {} }; Object.keys(g).forEach(function (kk) { c.v[kk] = fn(g[kk].map(nz)); }); x.lod[key] = c;
      }
    }
    var v = c.v[c.k.mine.map(function (m) { return r[m]; }).join('\u0001')]; return v === undefined ? null : v;
  }
  var AGGBY = { sum: 'SUM', mean: 'AVG', median: 'MEDIAN', min: 'MIN', max: 'MAX', count: 'COUNT', countd: 'COUNTD' };
  function aggFn(a) { return AGG[AGGBY[a]]; }

  /* ---- number formats and aggregations, both rows (number_formats.csv, aggregations.csv), read through two hooks in suite.js ---- */
  function fmtRow(id) { return (R.number_formats || []).filter(function (r) { return r.id === id; })[0]; }
  function fmtWith(fr, v) {
    if (typeof v !== 'number' || !isFinite(v)) return v == null ? '' : String(v);
    if (!fr || fr.id === 'auto') return S.fmt(v);
    var x = v * (+fr.scale || 1), a = Math.abs(x), d = fr.decimals === '' ? 2 : +fr.decimals, s;
    if (fr.compact === '1') { var u = a >= 1e12 ? [1e12, 'T'] : a >= 1e9 ? [1e9, 'B'] : a >= 1e6 ? [1e6, 'M'] : a >= 1e3 ? [1e3, 'k'] : [1, '']; s = (a / u[0]).toFixed(u[1] ? d : Math.min(d, 1)) + u[1]; }
    else { s = a.toFixed(d); if (fr.thousands === '1') { var p = s.split('.'); p[0] = p[0].replace(/\B(?=(\d{3})+(?!\d))/g, ','); s = p.join('.'); } }
    return (x < 0 ? '-' : '') + (fr.prefix || '') + s + (fr.suffix || '');
  }
  S.hooks.fmtOf = function (d, fname) { var f = S.fieldOf(d, fname), fr = f && f.format && fmtRow(f.format); return fr && fr.id !== 'auto' ? function (v) { return fmtWith(fr, v); } : null; };
  Object.keys(AGGBY).forEach(function (k) { if (k !== 'sum' && k !== 'mean') S.hooks.aggs[k] = function (rows, m) { var v = aggFn(k)(rows.map(function (r) { return nz(r[m]); })); return v == null ? (k === 'count' || k === 'countd' ? 0 : null) : v; }; });

  /* ---- the pipeline: rows as built -> data source filters -> the role's rows -> context filters -> derived fields
     (bins, groups, calculations, sets, in dependency order) -> predefined filters -> aliases. Every derived object
     becomes a field row, so chips, shelves, menus and views treat it like any other field. ---- */
  function applyMeta(d) {
    S.fieldsOf(d).forEach(function (f) {
      if (f._orig === undefined) f._orig = { agg: f.agg, about: f.about, format: f.format || '', folder: f.folder || '' };
      var m = meta(f.field) || {}, o = f._orig;
      f.agg = m.agg || o.agg; f.about = m.about || o.about; f.format = m.format || o.format; f.folder = m.folder || o.folder;
      f.otype = m.type || (f.kind === 'measure' || f.kind === 'geo' ? 'measure' : 'dimension'); f.detail_of = m.detail_of || ''; f.synonyms = m.synonyms || ''; f.certified = m.certified || ''; f.owner = m.owner || '';
    });
  }
  var VIEWWORDS = null;   /* functions that read the view's grain: rows/functions.csv needs=view (CALCULATE, TOTALYTD, ISINSCOPE…) */
  function hasViewLod(calcs) {
    if (!VIEWWORDS) { var w = (R.functions || []).filter(function (f) { return f.needs === 'view'; }).map(function (f) { return f.name.replace(/\./g, '\\.'); }); VIEWWORDS = new RegExp('\\{\\s*(INCLUDE|EXCLUDE)' + (w.length ? '|\\b(' + w.join('|') + ')\\s*\\(' : ''), 'i'); }
    return calcs.some(function (c) { return VIEWWORDS.test(c.expr); });
  }
  function viewDims(st, calcs) {
    if (!hasViewLod(calcs) || !S.byId('viz', st.viz)) return [];
    var e = {}; try { e = S.fit(st.ds, st.viz, st.enc) || {}; } catch (er) { e = {}; }
    var out = []; Object.keys(e).forEach(function (k) { String(e[k]).split(',').forEach(function (fn) { var f = S.fieldOf(st.ds, fn); if (f && f.kind !== 'measure' && f.kind !== 'geo' && out.indexOf(fn) < 0) out.push(fn); }); });
    return out.sort();
  }
  function mfOn(m) { var on = (cust().mfon || {})[m.id]; return m.scope === 'source' || (on == null ? m.on === '1' : !!on); }
  function roleRows(role, d) { return (R.security || []).filter(function (r) { return r.role === role && r.dataset === d; }); }
  function signedRole() { return window.SUITE_SECURITY ? SUITE_SECURITY.me().role || '' : ''; }
  function roles() { return SO.of('role').map(function (e) { return { role: e.slice(5), label: SO.X.one(e, 'label') }; }); }   /* a role is an object; its row rules sit in it */
  function keep(rows, src, x, why) {
    if (!src) return rows; var c = compile(src, x.d); if (c.err) { x.errs.push(why + ': ' + c.err); return rows; }
    x.rows = rows; return rows.filter(function (r) { return truthy(ev(c.ast, r, x)); });
  }
  function prepare(st) {
    var d = st.ds; if (!d || d.charAt(0) === '_' || !S.D[d]) return;
    if (!BASE[d]) BASE[d] = S.D[d];
    applyMeta(d);
    var C = cust(), defs = { calcs: model('calcs'), bins: model('bins'), groups: model('groups'), sets: model('sets'), params: params(), mf: model('model_filters'), al: model('aliases'), h: model('hierarchies'), rel: model('relations'), meta: model('field_meta') };
    var dims = viewDims(st, defs.calcs), sig = JSON.stringify([defs, C.names || {}, C.pv || {}, C.mfon || {}, SEM.role, dims, semOf(C).flips || {}, (ctxOn(srcOf(d)) || {}).id || '', KSREV]);
    if (LAST[d] && LAST[d].sig === sig) { S.D[d] = LAST[d].rows; X = LAST[d].X; return; }
    build(d, defs, dims, sig);
  }
  function label(d, f) { var x = S.fieldOf(d, f); return x ? F.label(x) : f; }
  function build(d, defs, dims, sig) {
    R.fields = R.fields.filter(function (f) { return !(f.dataset === d && f.sem); });
    var x = X = { d: d, rows: null, lod: {}, dims: dims, nodes: [], errs: [] }, M = semOf(cust());
    var nodes = [];
    defs.bins.forEach(function (b) { nodes.push({ type: 'bin', id: b.id, label: b.label, kind: 'dim', row: b, deps: [b.field] }); });
    var gs = {}; defs.groups.forEach(function (g) { (gs[g.id] = gs[g.id] || []).push(g); });
    Object.keys(gs).forEach(function (id) { nodes.push({ type: 'group', id: id, label: gs[id][0].label, kind: 'dim', rows: gs[id], row: gs[id][0], deps: [gs[id][0].field] }); });
    defs.calcs.forEach(function (c) { nodes.push({ type: 'calc', id: c.id, label: c.label, kind: c.kind || '', row: c, deps: [] }); });
    defs.sets.forEach(function (s) { nodes.push({ type: 'set', id: s.id, label: s.label, kind: 'dim', row: s, deps: [s.field].concat(s.by ? [s.by] : []).concat(s.combine ? s.combine.split(/[&|-]/) : []) }); });
    x.nodes = nodes;
    /* rows the role may see, the source and context filters, then a private copy to add columns to */
    var rows = BASE[d];
    defs.mf.filter(function (m) { return m.scope === 'source' && mfOn(m); }).forEach(function (m) { rows = keep(rows, m.expr, x, m.label); });
    var hide = [];
    if (SEM.role) roleRows(SEM.role, d).forEach(function (rr) { rows = keep(rows, rr.rule, x, 'Role ' + rr.label); hide = hide.concat((rr.hide || '').split('|').filter(Boolean)); });
    defs.mf.filter(function (m) { return m.scope === 'context' && mfOn(m); }).forEach(function (m) { rows = keep(rows, m.expr, x, m.label); });
    rows = rows.map(function (r) { var o = Object.assign({}, r); hide.forEach(function (f) { if (f in o) o[f] = ''; }); return o; });
    x.rows = rows; x.hide = hide;
    nodes.forEach(function (n) { if (n.type === 'calc') { var c = compile(n.row.expr, d); if (c.err) n.err = c.err; else { n.c = c; n.deps = c.refs.slice(); } } if (n.type === 'set' && n.row.condition) { var k = compile(n.row.condition, d); if (k.err) n.err = k.err; else { n.cond = k; n.deps = n.deps.concat(k.refs); } } });
    /* dependency order; a loop is named, not followed */
    var order = [], state = {}, byId = {}; nodes.forEach(function (n) { byId[n.id] = n; });
    function visit(n, path) { if (state[n.id] === 2) return; if (state[n.id] === 1) { n.err = 'It uses itself through ' + path.join(' → '); return; } state[n.id] = 1; n.deps.forEach(function (dd) { if (byId[dd]) visit(byId[dd], path.concat(byId[dd].label)); }); state[n.id] = 2; order.push(n); }
    nodes.forEach(function (n) { visit(n, [n.label]); });
    order.forEach(function (n) { compute(n, x, d, M); });
    defs.mf.filter(function (m) { return m.scope === 'predefined' && mfOn(m); }).forEach(function (m) { rows = keep(rows, m.expr, x, m.label); });
    var raw = rows;
    if (defs.al.length) {
      raw = rows.map(function (r) { return Object.assign({}, r); });
      var al = {}; defs.al.forEach(function (a) { (al[a.field] = al[a.field] || {})[a.value] = a.alias; });
      rows.forEach(function (r) { Object.keys(al).forEach(function (f) { var v = al[f][r[f]]; if (v != null && v !== '') r[f] = v; }); });
    }
    S.D[d] = rows; S.rev = (S.rev || 0) + 1;
    LAST[d] = { sig: sig, rows: rows, raw: raw, X: x };
  }
  function syn(deps, d) { return deps.some(function (f) { var x = S.fieldOf(d, f); return x && x.synthetic === '1'; }) ? '1' : '0'; }
  function register(n, d, extra) {
    var r = n.row, m = meta(n.id) || {};
    var f = Object.assign({ dataset: d, field: n.id, kind: n.kind, label: n.label, unit: '', about: r.about || '', source_field: '', synthetic: syn(n.deps, d), agg: '', format: '', folder: r.folder || '', sem: n.type, node: n, otype: n.kind === 'measure' ? 'measure' : 'dimension' }, extra);
    if (m.format) f.format = m.format; if (m.agg && n.lv !== 'agg') f.agg = m.agg; if (m.folder) f.folder = m.folder; if (m.about) f.about = m.about; f.synonyms = m.synonyms || ''; f.certified = m.certified || ''; f.owner = m.owner || ''; if (m.type) f.otype = m.type;
    if (n.err) f.about = 'Broken: ' + n.err;
    R.fields.push(f); return f;
  }
  function stepOf(b) { var m = /^\[(.+)\]$/.exec(b.size || ''); if (m) { var p = resolve(m[1], names(dsId())); return p && p.p ? +pval(p.p) : NaN; } return +b.size; }
  function compute(n, x, d, M) {
    var rows = x.rows;
    if (n.err) { rows.forEach(function (r) { r[n.id] = ''; }); register(n, d, { kind: n.kind || 'dim', source_field: 'broken' }); return; }
    if (n.type === 'bin') {
      var size = stepOf(n.row) || 1, src = label(d, n.row.field);
      rows.forEach(function (r) { var v = num(r[n.row.field]); if (v == null) { r[n.id] = ''; return; } var lo = Math.floor(v / size) * size; r[n.id] = S.fmt(lo) + ' to ' + S.fmt(lo + size); });
      register(n, d, { source_field: 'bins of ' + src + ', ' + size + ' wide' });
    } else if (n.type === 'group') {
      var map = {}, other = n.row.other; n.rows.forEach(function (g) { g.values.split('|').forEach(function (v) { map[v] = g.group; }); });
      rows.forEach(function (r) { var v = r[n.row.field]; r[n.id] = map[v] != null ? map[v] : other || v; });
      register(n, d, { source_field: 'groups of ' + label(d, n.row.field) + ': ' + n.rows.map(function (g) { return g.group; }).join(', ') });
    } else if (n.type === 'calc') {
      var c = n.c, a = c.lv === 'agg'; n.lv = c.lv;
      var vals = rows.map(function (r) { return a ? ev(c.ast, null, x, [r]) : ev(c.ast, r, x); });
      var numeric = vals.every(function (v) { return v == null || typeof v === 'number'; }) && vals.some(function (v) { return typeof v === 'number'; });
      n.kind = n.row.kind && n.row.kind !== 'auto' ? n.row.kind : numeric ? 'measure' : 'dim';
      var meas = n.kind === 'measure';
      rows.forEach(function (r, i) { var v = vals[i]; r[n.id] = v == null ? (meas ? '' : '(none)') : meas ? num(v) : typeof v === 'boolean' ? (v ? 'True' : 'False') : String(v); if (meas && r[n.id] == null) r[n.id] = ''; });
      var agg = n.row.agg || 'sum';
      if (a) { agg = 'calc:' + d + ':' + n.id; S.hooks.aggs[agg] = function (G) { var v = ev(c.ast, null, x, G); return typeof v === 'number' ? v : 0; };
        S.hooks.post = S.hooks.post || {}; if (c.tc) S.hooks.post[agg] = function (marks) { tcPass(c.ast, x, marks); }; else delete S.hooks.post[agg]; }   /* table calculations see every mark of the view */
      register(n, d, { kind: n.kind, agg: meas ? agg : '', format: n.row.format || '', source_field: 'calculated: ' + shown(n.row.expr, d), expr: n.row.expr, lv: c.lv });
    } else if (n.type === 'set') {
      var s = n.row, f = s.field, mem = {};
      if (s.combine) { var mm = /^(\w+)([&|-])(\w+)$/.exec(s.combine.replace(/\s/g, '')), A1 = mm && byNode(x, mm[1]), B1 = mm && byNode(x, mm[3]);
        if (A1 && B1) { Object.keys(A1.members || {}).concat(Object.keys(B1.members || {})).forEach(function (v) { var ia = !!(A1.members || {})[v], ib = !!(B1.members || {})[v]; if (mm[2] === '&' ? ia && ib : mm[2] === '|' ? ia || ib : ia && !ib) mem[v] = 1; }); } }
      else if (s.members) s.members.split('|').forEach(function (v) { mem[v] = 1; });
      else {
        var g = {}; rows.forEach(function (r) { (g[r[f]] = g[r[f]] || []).push(r); });
        if (s.top) { var N = /^\[(.+)\]$/.test(s.top) ? +pval((resolve(s.top.slice(1, -1), names(d)) || {}).p || { value: 10, type: 'number' }) : +s.top, bf = S.fieldOf(d, s.by) || {}, fn = S.hooks.aggs[bf.agg];
          Object.keys(g).map(function (v) { var G = g[v]; return [v, fn ? fn(G, s.by) : (aggFn(bf.agg) || AGG.SUM)(G.map(function (r) { return nz(r[s.by]); }))]; }).sort(function (p, q) { return (q[1] || 0) - (p[1] || 0); }).slice(0, N).forEach(function (p) { mem[p[0]] = 1; }); }
        else if (n.cond) Object.keys(g).forEach(function (v) { if (truthy(ev(n.cond.ast, null, x, g[v]))) mem[v] = 1; });
      }
      var fl = (M.flips || {})[n.id] || { add: [], drop: [] }; fl.add.forEach(function (v) { mem[v] = 1; }); fl.drop.forEach(function (v) { delete mem[v]; });
      n.members = mem; rows.forEach(function (r) { r[n.id] = mem[r[f]] ? 'In' : 'Out'; });
      register(n, d, { source_field: 'set of ' + label(d, f) + ': ' + (s.combine ? 'combined ' + s.combine : s.members ? 'picked by hand' : s.top ? 'top ' + s.top + ' by ' + label(d, s.by) : 'where ' + s.condition) });
    }
  }
  function byNode(x, id) { return (x || X || { nodes: [] }).nodes.filter(function (n) { return n.id === id; })[0]; }
  function nodeOf(id) { var L = LAST[dsId()]; return L ? byNode(L.X, id) : null; }

  /* ---- hierarchies, and where a field sits on the view ---- */
  function hiers(d) { d = d || dsId(); return model('hierarchies', d).map(function (r) { return { id: r.hierarchy, label: r.label, row: r, levels: r.levels.split('|').filter(function (f) { return S.fieldOf(d, f); }) }; }).filter(function (hh) { return hh.levels.length; }); }
  function hierOf(f) { return hiers().filter(function (hh) { return hh.levels.indexOf(f) >= 0; })[0]; }
  function nextLevel(f) { var hh = hierOf(f); return hh ? hh.levels[hh.levels.indexOf(f) + 1] : null; }
  function upLevel(f) { var hh = hierOf(f); return hh && hh.levels.indexOf(f) > 0 ? hh.levels[hh.levels.indexOf(f) - 1] : null; }
  function enc() { var L = A() && A().last(); return (L && L.enc) || {}; }
  function slotOf(f) { var e = enc(); return Object.keys(e).filter(function (k) { return k !== 'levels' && String(e[k]).split(',').indexOf(f) >= 0; })[0]; }
  function hfield(c) {
    if (c.field) return c.field;
    if (c.info && c.info.filt) return c.info.filt[0];
    if (c.data && c.data.length) return c.data[0];
    if (c.slot) return String(enc()[c.slot] || '').split(',')[0];
    return null;
  }
  function onView(hh) { return hh.levels.filter(function (f) { return slotOf(f); })[0]; }
  function fld(f) { return S.fieldOf(dsId(), f) || { field: f, label: f, kind: '' }; }
  function lbl(f) { return F.label(fld(f)); }
  function typeOf(f) { var x = S.fieldOf(dsId(), f); return x && x.sem ? x.sem : null; }
  function marksOnView() { return [].slice.call(document.querySelectorAll('#view .mk')).filter(function (n) { return n.__info && n.__info.filt; }); }

  /* ---- the named tests behaviors.csv rows use (merged into actions.js's WHEN) ---- */
  var WHEN = {
    hdown: function (c) { var f = hfield(c); return !!(f && nextLevel(f) && slotOf(f)); },
    hup: function (c) { var f = hfield(c); return !!(f && upLevel(f) && slotOf(f)); },
    setout: function (c) { var n = nodeOf(c.set); return !!(n && c.info && c.info.filt && !n.members[c.info.filt[1]]); },
    setin: function (c) { var n = nodeOf(c.set); return !!(n && c.info && c.info.filt && n.members[c.info.filt[1]]); },
    pchanged: function (c) { return !!c.p && String(pval(c.p)) !== String(c.p.value); },
    mfoff: function (c) { return !!c.mf && c.mf.scope !== 'source' && !mfOn(c.mf); },
    mfon: function (c) { return !!c.mf && c.mf.scope !== 'source' && mfOn(c.mf); },
    notctx: function (c) { return !!c.mf && c.mf.scope === 'predefined'; }, isctx: function (c) { return !!c.mf && c.mf.scope === 'context'; },
    notsrcship: function (c) { return !(c.mf && c.mf.scope === 'source' && shipped('model_filters', c.mf.id)); },
    rls: function () { return !!SEM.role; },
    inloop: function () { return loopOf(srcOf(dsId())).length > 0; },
    signedin: function () { return !!(window.SUITE_SECURITY && SUITE_SECURITY.restricted()); },
    filtmarks: function () { return marksOnView().length > 1; },
    nohier: function (c) { return !hierOf(c.field); }, anyhier: function () { return hiers().length > 0; }, inhier: function (c) { return !!hierOf(c.field); },
    cert: function (c) { return fld(c.field).certified === '1'; }, notcert: function (c) { return fld(c.field).certified !== '1'; },
    iscalc: function (c) { return typeOf(c.field) === 'calc'; }
  };
  /* the words a label can hold beyond actions.js's own: {next} {up} {h} {set} {p} {pdef} {mf} {role} {r} {other}, and {f} for a field from another table */
  function fill(t, c) {
    var f = hfield(c) || '', hh = c.hier || (f && hierOf(f)), rel = c.rel;
    if (c.rf) t = t.replace('{f}', c.rf.label);
    return t.replace('{next}', f && nextLevel(f) ? lbl(nextLevel(f)) : '{next}').replace('{up}', f && upLevel(f) ? lbl(upLevel(f)) : '{up}').replace('{h}', hh ? hh.label : '')
      .replace('{set}', c.set ? (nodeOf(c.set) || {}).label || c.set : '').replace('{p}', c.p ? c.p.label : '').replace('{pdef}', c.p ? c.p.value : '').replace('{mf}', c.mf ? c.mf.label : '')
      .replace('{role}', SEM.role ? (roles().filter(function (r) { return r.role === SEM.role; })[0] || {}).label || SEM.role : '')
      .replace('{r}', rel ? title(rel.left) + ' ↔ ' + title(rel.right) : '').replace('{other}', rel ? title(rel.left === dsId() ? rel.right : rel.left) : '');
  }
  function title(d) { return (S.byId('datasets', d) || { title: d }).title; }
  /* on a mark, the sets built on the mark's field: each is an object the mark sits in or out of (kind:setmark) */
  function setsOn(on, c) {
    if (on !== 'mark' || !c.info || !c.info.filt) return [];
    var L = LAST[dsId()]; return (L ? L.X.nodes : []).filter(function (n) { return n.type === 'set' && n.row.field === c.info.filt[0] && !n.row.combine && n.members; }).map(function (n) { return n.id; });
  }

  /* ---- small form pieces for the cards (the cards themselves come from actions.js) ---- */
  function h(tag, cls, text, parent) { return A().h(tag, cls, text, parent); }
  function card(t, sub) { var cc = UI.card(t, sub); cc.addEventListener('keydown', function (e) { if (e.key !== 'Escape') e.stopPropagation(); }); return cc; }
  function inp(cc, lab, val, type) { var l = h('label', 'sfield', null, cc); h('span', null, lab, l); var i = document.createElement('input'); i.className = 'dinput'; i.type = type || 'text'; i.value = val == null ? '' : val; l.appendChild(i); return i; }
  function sel(cc, lab, opts, val) { var l = h('label', 'sfield', null, cc); h('span', null, lab, l); var s = document.createElement('select'); s.className = 'dinput'; opts.forEach(function (o) { var op = document.createElement('option'); op.value = o[0]; op.textContent = o[1]; s.appendChild(op); }); s.value = val == null ? opts[0][0] : val; l.appendChild(s); return s; }
  function ticks(cc, vals, on) { var box = h('div', 'dpick sticks', null, cc); vals.forEach(function (v) { var l = h('label', null, null, box), i = document.createElement('input'); i.type = 'checkbox'; i.value = v[0]; i.checked = !!on(v[0]); l.appendChild(i); h('span', null, v[1], l); }); box.picked = function () { return [].slice.call(box.querySelectorAll('input:checked')).map(function (i) { return i.value; }); }; return box; }
  function valuesOf(f, rows) { var c = {}; (rows || S.D[dsId()]).forEach(function (r) { var v = r[f]; if (v !== '' && v != null) c[v] = (c[v] || 0) + 1; }); return Object.keys(c).sort(function (a, b) { return c[b] - c[a]; }).map(function (v) { return [v, v + ' · ' + c[v], c[v]]; }); }
  function slug(s, taken) { var b = String(s).toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '') || 'calc', id = b, i = 2; while (taken(id)) id = b + '_' + i++; return id; }
  function freeId(s) { return slug(s, function (id) { return !!S.fieldOf(dsId(), id) || params().some(function (p) { return p.id === id; }); }); }
  function paint(msg) { A().paint(msg); }
  function dims() { return S.fieldsOf(dsId()).filter(function (f) { return ['dim', 'label', 'level', 'time', 'from', 'to'].indexOf(f.kind) >= 0; }); }
  function measures() { return S.fieldsOf(dsId()).filter(function (f) { return f.kind === 'measure'; }); }

  /* ---- the formula editor: autocomplete for fields, parameters and functions, a live preview drawn with the chip's own
     little graph, the level it works at, and errors in plain words with where they are ---- */
  var prevN = 0;
  function calcEditor(row, start) {
    var d = dsId(), cc = card(row ? 'Edit ' + row.label : 'New calculated field', 'Type [ for fields and parameters, or a letter for functions. Totals like SUM work per mark; { FIXED [field] : SUM([x]) } fixes the level, whatever the view shows.');
    cc.classList.add('scalc');
    var nm = inp(cc, 'Name', row ? row.label : start ? lbl(start) + ' (calculated)' : 'My calculation');
    var ta = h('textarea', 'sfx', null, cc); ta.rows = 4; ta.spellcheck = false; ta.setAttribute('aria-label', 'Formula'); ta.value = row ? shown(row.expr, d) : start ? '[' + lbl(start) + ']' : '';   /* R7-03: shown with today's names */
    var ac = h('div', 'sac', null, cc); ac.hidden = true; ac.setAttribute('role', 'listbox');
    var stt = h('div', 'sstat', null, cc), pv = h('div', 'sprev', null, cc);
    var kind = sel(cc, 'Treat it as', [['auto', 'Decide from the values'], ['measure', 'A measure: numbers that add up'], ['dim', 'A dimension: values to split by']], row ? row.kind || 'auto' : 'auto');
    var folder = inp(cc, 'Folder', row ? row.folder : ''), about = inp(cc, 'What it means', row ? row.about : '');
    var fl = h('details', 'sfns', null, cc); h('summary', null, 'Every function (' + (R.functions || []).length + ')', fl);
    var grp = {}; (R.functions || []).forEach(function (f) { (grp[f.group] = grp[f.group] || []).push(f); });
    Object.keys(grp).forEach(function (g) { h('div', 'cgroup', g, fl); grp[g].forEach(function (f) { var b = h('button', 'sfn', f.sig, fl); b.title = f.about + ' e.g. ' + f.example; b.onclick = function () { insert(f.level === 'syntax' ? f.example : f.name + '(', ta.selectionStart, ta.selectionEnd); }; }); });
    var res = null, its = [], act = 0, tm = null;
    function insert(text, from, to) { var v = ta.value; ta.value = v.slice(0, from) + text + v.slice(to); ta.focus(); ta.selectionStart = ta.selectionEnd = from + text.length; ac.hidden = true; run(); }
    function suggest() {
      var pos = ta.selectionStart, before = ta.value.slice(0, pos), ob = before.lastIndexOf('['), cb = before.lastIndexOf(']'), q, m;
      its = [];
      if (ob > cb) {
        q = before.slice(ob + 1).toLowerCase();
        its = names(d).filter(function (x) { var f = x.f || {}; return (x.label + ' ' + (x.orig || '') + ' ' + x.name + ' ' + (f.synonyms || '')).toLowerCase().indexOf(q) >= 0; }).slice(0, 8)
          .map(function (x) { return { text: '[' + x.label + ']', say: x.label, sub: (x.kind === 'param' ? 'parameter' : x.kind + (x.node ? ' · ' + x.node.type : '')) + (x.orig && x.orig !== x.label ? ' · was ' + x.orig : ''), from: ob, to: pos + (ta.value[pos] === ']' ? 1 : 0) }; });
      } else if ((m = /[A-Za-z_]+$/.exec(before)) && !/"[^"]*$/.test(before)) {
        q = m[0].toUpperCase();
        its = (R.functions || []).filter(function (f) { return f.name.indexOf(q) === 0 && f.name !== q; }).slice(0, 8)
          .map(function (f) { return { text: f.level === 'syntax' ? f.name + ' ' : f.name + '(', say: f.sig, sub: f.about, from: pos - m[0].length, to: pos }; });
      }
      ac.innerHTML = ''; act = 0; ac.hidden = !its.length;
      its.forEach(function (it, i) { var b = h('div', 'sacit' + (i === 0 ? ' on' : ''), null, ac); b.setAttribute('role', 'option'); h('b', null, it.say, b); h('small', null, it.sub, b); b.onmousedown = function (e) { e.preventDefault(); insert(it.text, it.from, it.to); }; });
    }
    function run() {
      res = compile(ta.value, d); stt.innerHTML = ''; pv.innerHTML = ''; stt.className = 'sstat ' + (res.err ? 'bad' : 'good');
      if (res.err) { h('b', null, '✗ ' + res.err, stt); var at = res.at || 0, snip = h('code', 'ssnip', null, stt); h('span', null, ta.value.slice(Math.max(0, at - 24), at), snip); h('mark', null, ta.value.slice(at, at + 1) || ' ', snip); h('span', null, ta.value.slice(at + 1, at + 24), snip); return; }
      var x2 = { d: d, rows: S.D[d], lod: {}, dims: viewDims(A().st, [{ expr: ta.value }]), nodes: (X || {}).nodes || [], errs: [] }, a = res.lv === 'agg';
      var vals = x2.rows.map(function (r) { return a ? ev(res.ast, null, x2, [r]) : ev(res.ast, r, x2); });
      var nums = vals.filter(function (v) { return typeof v === 'number'; }), distinct = {}; vals.forEach(function (v) { distinct[v] = 1; });
      h('span', 'slv lv-' + res.lv, { row: 'Row level', agg: 'Aggregate', 'const': 'One value' }[res.lv], stt);
      h('span', null, res.lv === 'agg' ? ' one value per mark, worked out from the rows under it' : res.lv === 'row' ? ' one value for each of ' + vals.length + ' rows, ' + Object.keys(distinct).length + ' different' : ' the same on every row', stt);
      if (/\{/.test(ta.value)) h('span', 'slv lv-lod', 'fixed level inside', stt);
      var k = nums.length > vals.length / 2 ? 'measure' : 'dim', id = 'p' + (++prevN);
      S.adopt('_calcprev', 'Preview', [{ field: id, kind: k, label: 'Preview' }], vals.map(function (v) { var o = {}; o[id] = k === 'measure' ? (typeof v === 'number' ? v : '') : String(v); return o; }));
      var mi = F.mini(S.fieldOf('_calcprev', id)); pv.appendChild(mi); h('small', 'stip', mi.dataset.tip, pv);
      var e = enc(), by = e.x && fld(e.x).kind !== 'measure' ? e.x : e.color && e.color !== '-' ? e.color : (dims()[0] || {}).field;
      if (by) {
        var g = {}, fm = S.fmt; x2.rows.forEach(function (r) { (g[r[by]] = g[r[by]] || []).push(r); }); var ks = Object.keys(g).slice(0, 6);
        var tb = h('table', 'dtable', null, pv), tr = h('tr', null, null, tb); h('th', null, lbl(by), tr); h('th', null, a ? 'Per mark' : 'First row', tr);
        ks.forEach(function (kk) { var r2 = h('tr', null, null, tb), v = a ? ev(res.ast, null, x2, g[kk]) : ev(res.ast, g[kk][0], x2); h('td', null, kk, r2); h('td', 'n', v == null ? '(none)' : typeof v === 'number' ? fm(v) : String(v), r2); });
      }
    }
    ta.addEventListener('input', function () { suggest(); clearTimeout(tm); tm = setTimeout(run, 120); });
    ta.addEventListener('click', suggest);
    ta.addEventListener('keydown', function (e) {
      e.stopPropagation(); if (ac.hidden) return;
      var bs = ac.querySelectorAll('.sacit');
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); act = (act + (e.key === 'ArrowDown' ? 1 : bs.length - 1)) % bs.length; bs.forEach(function (b, i) { b.classList.toggle('on', i === act); }); }
      else if (e.key === 'Enter' || e.key === 'Tab') { e.preventDefault(); var it = its[act]; insert(it.text, it.from, it.to); }
      else if (e.key === 'Escape') { ac.hidden = true; }
    });
    function save(onto) {
      run(); if (res.err) return A().toast('Not saved: ' + res.err);
      var L = nm.value.trim() || 'My calculation', clash = S.fieldsOf(d).filter(function (f) { return F.label(f).toLowerCase() === L.toLowerCase() && f.field !== (row && row.id); })[0];
      if (clash) return A().toast('Not saved: ' + L + ' is already a field. Pick another name.');
      var id = row ? row.id : freeId(L);
      put('calcs', [{ dataset: d, id: id, label: L, kind: kind.value === 'auto' ? '' : kind.value, expr: stored(ta.value, d), format: row ? row.format : '', agg: row ? row.agg : '', folder: folder.value.trim(), about: about.value.trim() || (row ? '' : 'Your calculation') }]);
      paint('Saved ' + L); if (onto) window.SUITE_ACTIONS.DO.puton({ field: id });
      return id;
    }
    UI.next(cc, [['Save', function () { save(false); }], ['Save and put it on the view', function () { save(true); }]]);
    cc.save = save; cc.ta = ta; cc.run = run; run(); setTimeout(function () { ta.focus(); ta.selectionStart = ta.selectionEnd = ta.value.length; }, 30);
    return cc;
  }

  /* ---- the cards behind the behaviors ---- */
  function setParam(p, v) { var C = cust(); C.pv = C.pv || {}; C.pv[p.id] = v; F.save(C); paint(p.label + ': ' + v); }
  function lovOf(p) { return p.lov ? valuesOf(p.lov, baseRows(dsId())).map(function (v) { return v[0]; }) : (p.choices || '').split('|').filter(Boolean); }
  function control(p, parent, live) {   /* a parameter's control: a slider for a number, a list of values for a list */
    var w = h('span', 'pctl', null, parent), v = pval(p);
    if (p.type === 'number') { var r = document.createElement('input'); r.type = 'range'; r.min = p.min; r.max = p.max; r.step = p.step || 1; r.value = v; r.setAttribute('aria-label', p.label); w.appendChild(r); var o = h('output', null, String(v), w); r.oninput = function () { o.textContent = r.value; }; r.onchange = function () { setParam(p, +r.value); }; }
    else if (p.type === 'list') { var s = document.createElement('select'); s.setAttribute('aria-label', p.label); lovOf(p).forEach(function (x) { var op = document.createElement('option'); op.value = op.textContent = x; s.appendChild(op); }); s.value = v; w.appendChild(s); s.onchange = function () { setParam(p, s.value); }; }
    else { var t = document.createElement('input'); t.value = v; t.setAttribute('aria-label', p.label); w.appendChild(t); t.onchange = function () { setParam(p, t.value); }; }
    w.addEventListener('keydown', function (e) { e.stopPropagation(); });
    return w;
  }
  function paramEditor(p, from) {
    var d = dsId(), f = from && fld(from), isNum = f ? f.kind === 'measure' : true, vs = f ? S.D[d].map(function (r) { return num(r[from]); }).filter(function (v) { return v != null; }) : [];
    var cc = card(p ? 'Change ' + p.label : 'New parameter', 'A value the reader changes in Use mode. Calculations, sets, bins and filters use it by name, like [Top N].');
    var nm = inp(cc, 'Name', p ? p.label : f ? lbl(from) + ' to show' : 'My parameter'), ty = sel(cc, 'Kind', [['number', 'A number (slider)'], ['list', 'One value from a list'], ['text', 'Any text']], p ? p.type : isNum ? 'number' : 'list');
    var dv = inp(cc, 'Starts at', p ? p.value : f ? (isNum ? Math.round(AGG.MEDIAN(vs)) : valuesOf(from)[0][0]) : 10), mn = inp(cc, 'Smallest', p ? p.min : f && isNum ? Math.floor(Math.min.apply(null, vs)) : 1), mx = inp(cc, 'Biggest', p ? p.max : f && isNum ? Math.ceil(Math.max.apply(null, vs)) : 100), stp = inp(cc, 'Step', p ? p.step : 1);
    var lov = sel(cc, 'List of values from', [['', 'None']].concat(dims().map(function (x) { return [x.field, F.label(x)]; })), p ? p.lov : f && !isNum ? from : '');
    UI.next(cc, [['Save', function () { var id = p ? p.id : freeId(nm.value); put('params', [{ dataset: d, id: id, label: nm.value.trim(), type: ty.value, value: dv.value, min: mn.value, max: mx.value, step: stp.value, lov: lov.value, about: p ? p.about : 'Your parameter' }]); paint('Parameter ' + nm.value + ' saved: it is in the Fields pane'); }]]);
    return cc;
  }
  function relOf(c) { return c.rel; }
  function cardinality(rel) {
    var ks = keysOf(rel, rel.left), L = baseRows(rel.left), Rr = baseRows(rel.right), cl = {}, cr = {};
    L.forEach(function (r) { var k = ks.mine.map(function (f) { return r[f]; }).join('\u0001'); cl[k] = (cl[k] || 0) + 1; });
    Rr.forEach(function (r) { var k = ks.theirs.map(function (f) { return r[f]; }).join('\u0001'); cr[k] = (cr[k] || 0) + 1; });
    var manyL = Object.keys(cl).some(function (k) { return cl[k] > 1; }), manyR = Object.keys(cr).some(function (k) { return cr[k] > 1; }), both = Object.keys(cl).filter(function (k) { return cr[k]; });
    return { cl: cl, cr: cr, ks: ks, both: both, found: (manyL ? 'many' : 'one') + ' to ' + (manyR ? 'many' : 'one'), nl: L.length, nr: Rr.length };
  }
  function lovCard(fname) {
    var d = dsId(), st = A().st, f = fld(fname), others = st.filters.filter(function (x) { return !(x[0] === 'in' && x[1] === fname) && x[0] !== fname; });
    var rows = S.D[d].filter(function (r) { return others.every(function (o) { return o[0] === 'in' ? o[2].indexOf(r[o[1]]) >= 0 : o[0] === '!' ? r[o[1]] !== o[2] : r[o[0]] === o[1]; }); });
    var all = valuesOf(fname), left = valuesOf(fname, rows), cur = st.filters.filter(function (x) { return x[0] === 'in' && x[1] === fname; })[0];
    var cc = card('Pick ' + F.label(f), left.length + ' values' + (all.length > left.length ? ' · ' + (all.length - left.length) + ' left out by your other filters (the list cascades)' : '') + '. Search with * and ? as wildcards.');
    var q = inp(cc, 'Search', ''), box = ticks(cc, left, function (v) { return !cur || cur[2].map(String).indexOf(v) >= 0; });
    function match(v, s) { if (!s) return true; if (/[*?]/.test(s)) return new RegExp('^' + s.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.') + '$', 'i').test(v); return v.toLowerCase().indexOf(s.toLowerCase()) >= 0; }
    q.oninput = function () { [].slice.call(box.querySelectorAll('label')).forEach(function (l) { l.hidden = !match(l.querySelector('input').value, q.value.trim()); }); };
    var raw = {}; S.D[d].forEach(function (r) { raw[String(r[fname])] = r[fname]; });
    UI.next(cc, [['Keep the ticked', function () { var k = box.picked().map(function (v) { return raw[v]; }); A().push(); st.filters = st.filters.filter(function (x) { return !(x[0] === 'in' && x[1] === fname); }); st.filters.push(['in', fname, k]); paint(F.label(f) + ': ' + k.length + ' kept'); }],
      ['Tick only the matches', function () { box.querySelectorAll('input').forEach(function (i) { i.checked = !i.parentNode.hidden; }); }], ['Untick all', function () { box.querySelectorAll('input').forEach(function (i) { i.checked = false; }); }]]);
    cc.box = box; cc.q = q; return cc;
  }
  /* Parse a fresh tree. The evaluator annotates cached trees with links to other
     calculations, which would turn this direct-use walk into a recursive one. */
  function formulaUses(src, field, local, nm) {
    if (!src) return false;
    var tree;
    try { tree = parse(src); } catch (err) { return false; }
    function visit(n) {
      if (!n || typeof n !== 'object') return false;
      if (n.t === 'ref') {
        var r = local && resolve(n.name, nm);
        return !!r && !r.p && r.name === field;
      }
      if (n.t === 'call' && n.fn === 'RELATED') {
        return n.args.length === 2 && n.args.every(function (a) { return a.t === 'str'; }) &&
          n.args[0].v === dsId() && n.args[1].v === field;
      }
      return Object.keys(n).some(function (k) { return visit(n[k]); });
    }
    return visit(tree);
  }
  /* what names a field, in any model object: a relationship column (its spin-off reads it as a field) or a formula
     (its term says names_fields). One walk for every kind, so "what uses it?" and "replace it everywhere" cover them all */
  var NAMERS = ['bins', 'groups', 'calcs', 'sets', 'model_filters', 'security', 'hierarchies', 'params', 'field_meta'];
  function namerCols(t) { return SO.SP[t].cols.map(function (c) { return Object.assign({ how: c.ref ? (c.ref.indexOf('*:') === 0 ? 'refs' : '') : SO.X.one('term:' + c.attr, 'names_fields') }, c); }).filter(function (c) { return c.how; }); }
  var SPLIT = { refs: /\|/, list: /[&|-]/ };
  function byObject(t, d, edits) { var by = {}, o = []; model(t, d, edits).forEach(function (r) { if (!by[r._e]) { by[r._e] = []; o.push(r._e); } by[r._e].push(r); }); return o.map(function (e) { return by[e]; }); }
  function usesOf(f, localOnly) {
    var out = [], nm = names(dsId()), incoming = SO.follow(RES(dsId(), f), 'mentioned_by');
    function scan(d, local, edits) {
      NAMERS.forEach(function (t) {
        var cs = namerCols(t).filter(function (c) { return local || c.how === 'formula'; });
        if (!cs.length) return;
        byObject(t, d, edits).forEach(function (rs) {
          var used = rs.some(function (r) { return cs.some(function (c) {
            var value = String(r[c.col] || '');
            /* A shipped edge is a candidate, never proof after a rename or edit.
               Recheck the live formula, including any new references the pack lacks. */
            return SPLIT[c.how] ? value.split(SPLIT[c.how]).indexOf(f) >= 0 : formulaUses(value, f, local, nm);
          }); });
          if (used) {
            var r = rs[0], label = r.label || r.role || r.field || r.id;
            out.push([SO.X.one(SO.kindOf(r._e), 'label'), local ? label : title(d) + ' · ' + label, r.id]);
          }
        });
      });
    }
    scan(dsId(), true, semOf(cust()));
    /* Only explicit RELATED calls can reach across datasets. Respect overrides and deletions there too. */
    if (!localOnly) R.datasets.forEach(function (d) {
      if (d.id === dsId()) return;
      var custom = F.custom(d.id);
      if (custom.sem || incoming.some(function (e) {
        return SO.X.one(e, 'in') === 'dataset:' + d.id || SO.X.one(e, 'applies_to') === 'dataset:' + d.id;
      })) scan(d.id, false, semOf(custom));
    });
    if (slotOf(f)) out.push(['This view', 'on the ' + slotOf(f) + ' shelf']);
    return out;
  }
  function replaceRefs(from, to) {
    var n = 0, d = dsId(), target = fld(to).label;
    function replaceFormula(src) {
      return swapRefs(src, d, function (r) { return r.name === from ? target : null; });
    }
    NAMERS.filter(function (t) { return t !== 'security'; }).forEach(function (t) { var cs = namerCols(t); byObject(t).forEach(function (rs) {
      var o = rs.map(function (r) { var x = Object.assign({}, r); cs.forEach(function (c) { if (r[c.col] == null || r[c.col] === '') return; x[c.col] = c.how === 'refs' ? r[c.col].split('|').map(function (v) { return v === from ? to : v; }).filter(function (v, i, a) { return a.indexOf(v) === i; }).join('|') : c.how === 'list' ? r[c.col].replace(/[^&|-]+/g, function (v) { return v === from ? to : v; }) : replaceFormula(r[c.col]); }); return x; });
      if (JSON.stringify(o) !== JSON.stringify(rs)) { if (t === 'hierarchies' && String(o[0].levels || '').split('|').filter(Boolean).length < 2) drop(t, keyOf(t, rs[0])); else put(t, o, keyOf(t, rs[0])); n++; }   /* a hierarchy left with one level is no hierarchy (AG3-06a) */
    }); });
    var st = A().st, e = Object.assign({}, enc()), moved = 0; Object.keys(e).forEach(function (k) { var v = String(e[k]).split(',').map(function (x) { if (x === from) { moved++; return to; } return x; }).join(','); e[k] = v; }); st.enc = e;
    st.filters = st.filters.map(function (x) { return x[0] === from ? [to, x[1]] : (x[0] === 'in' || x[0] === '!') && x[1] === from ? [x[0], to, x[2]] : x; });
    var C = cust(); Object.keys(C.keys || {}).forEach(function (k) { if (C.keys[k] === from) C.keys[k] = to; }); F.save(C);
    return n + moved;
  }

  var DO = {
    /* Use: drill a hierarchy on any view, flip set members, set parameters, switch model filters, view as a role */
    hdown: function (c) {
      var f = hfield(c), nx = nextLevel(f), sl = slotOf(f), st = A().st, e = Object.assign({}, enc()); A().push();
      if (c.info && c.info.filt && c.info.filt[0] === f) st.filters.push(c.info.filt.slice());
      e[sl] = String(e[sl]).split(',').map(function (x) { return x === f ? nx : x; }).join(','); st.enc = e;
      paint('Down to ' + lbl(nx) + (c.info && c.info.filt ? ', inside ' + c.info.filt[1] : '') + '. Drill up from any mark or the shelf.');
    },
    hup: function (c) {
      var f = hfield(c), up = upLevel(f), sl = slotOf(f), st = A().st, e = Object.assign({}, enc()); A().push();
      st.filters = st.filters.filter(function (x) { return x[0] !== up && x[0] !== f && !((x[0] === 'in' || x[0] === '!') && (x[1] === up || x[1] === f)); });
      e[sl] = String(e[sl]).split(',').map(function (x) { return x === f ? up : x; }).join(','); st.enc = e; paint('Up to ' + lbl(up));
    },
    hputon: function (c) { window.SUITE_ACTIONS.DO.puton({ field: c.hier.levels[0] }); },
    hierdel: function (c) { drop('hierarchies', c.hier.id); paint(c.hier.label + ' ungrouped'); },
    setadd: function (c) { flip(c.set, c.info.filt[1], true); }, setdrop: function (c) { flip(c.set, c.info.filt[1], false); },
    paramset: function (c) { var cc = card('Set ' + c.p.label, c.p.about); control(c.p, cc); },
    paramreset: function (c) { setParam(c.p, c.p.type === 'number' ? +c.p.value : c.p.value); },
    paramedit: function (c) { paramEditor(c.p); }, newparam: function () { paramEditor(null); }, paramfrom: function (c) { paramEditor(null, c.field); },
    mfon: function (c) { var C = cust(); C.mfon = C.mfon || {}; C.mfon[c.mf.id] = true; F.save(C); A().push(); paint(c.mf.label + ': on'); },
    mfoff: function (c) { var C = cust(); C.mfon = C.mfon || {}; C.mfon[c.mf.id] = false; F.save(C); A().push(); paint(c.mf.label + ': off'); },
    mfctx: function (c) { put('model_filters', [Object.assign({}, c.mf, { scope: 'context' })]); paint(c.mf.label + ' now applies before sets, Top N and FIXED'); },
    mfplain: function (c) { put('model_filters', [Object.assign({}, c.mf, { scope: 'predefined' })]); paint(c.mf.label + ' now applies after sets and FIXED'); },
    viewas: function () {
      var d = dsId(), cc = card('View as a role', 'A preview, from rows/security.csv, of the rows and fields each role would see in ' + title(d) + (window.SUITE_SECURITY && SUITE_SECURITY.restricted() ? ', within what ' + SUITE_SECURITY.me().name + ' may see' : '') + '. To be someone, use Sign in as…: that is enforced everywhere.'), g = h('div', 'dviews', null, cc);
      roles().forEach(function (r) {
        if ((R.security || []).some(function (q) { return q.role === r.role && /USER\(/i.test(q.rule || ''); })) { var bu = h('button', 'dview srole', null, g); bu.dataset.role = r.role; h('b', null, r.label, bu); h('small', null, 'Per person (USER() in its rule): sign in as one of them to see their rows', bu); bu.onclick = function () { DO.signinas(); }; return; }
        var rr = roleRows(r.role, d), x = { d: d, rows: null, lod: {}, dims: [], nodes: [], errs: [] }, n = BASE[d] || S.D[d];
        rr.forEach(function (q) { n = keep(n, q.rule, x, r.label); }); var hid = [].concat.apply([], rr.map(function (q) { return (q.hide || '').split('|').filter(Boolean); }));
        var b = h('button', 'dview srole', null, g); b.dataset.role = r.role; h('b', null, r.label, b); h('small', null, (rr.length ? n.length + ' of ' + (BASE[d] || S.D[d]).length + ' rows' : 'no rule for this table: every row') + (hid.length ? ' · ' + hid.length + ' fields restricted' : '') + ' · ' + (r.about || ''), b);
        b.onclick = function () { SEM.role = r.role; A().push(); paint('Viewing as ' + r.label); };
      });
    },
    viewasoff: function () { SEM.role = null; paint('Back to every row'); },
    signinas: function () {   /* JD-SL18: who you are, from rows/users.csv; enforced on the page's data (security.js), kept in this browser */
      var SEC = window.SUITE_SECURITY; if (!SEC) return; var me = SEC.me(), cc = card('Sign in as…', 'Now: ' + me.name + (me.role ? ' (' + SEC.report.label + ')' : ', every row') + '. Picking someone reloads the suite with only the rows and fields their role allows, in every view, export, quick filter, search, list of values, query and dashboard. This picks a person; it is not a password check, and the page file itself holds every row.'), g = h('div', 'dviews', null, cc);
      SEC.users().forEach(function (u) {
        var rl = (R.security || []).filter(function (q) { return q.role === u.role; })[0], b = h('button', 'dview suser' + (u.user === me.user ? ' on' : ''), null, g); b.dataset.user = u.user;
        h('b', null, u.name, b); h('small', null, (u.role ? (rl ? rl.label : u.role) : 'every row') + (u.attrs ? ' · ' + u.attrs : '') + ' · ' + (u.about || ''), b);
        b.onclick = function () { if (u.user === me.user) return A().toast('Already signed in as ' + u.name); A().toast('Signing in as ' + u.name + '…'); setTimeout(function () { SEC.signIn(u.user); }, 60); };
      });
    },
    signout: function () { if (window.SUITE_SECURITY) SUITE_SECURITY.signIn(null); },
    lov: function (c) { lovCard(c.field); },
    trace: function (c) {
      var d = dsId(), cc = card('Where ' + lbl(c.field) + ' comes from', 'Every field it is made from, down to the source'), seen = {};
      (function walk(f, ul) {
        var x = fld(f), li = h('li', null, null, ul); h('b', null, F.label(x), li);
        if (x.certified === '1') h('span', 'scert', '✓ certified' + (x.owner ? ' by ' + x.owner : ''), li);
        if (x.sem) { h('span', null, ' · ' + x.sem + ': ' + (x.expr ? shown(x.expr) : x.source_field), li); if (seen[f]) return; seen[f] = 1; var sub = h('ul', null, null, li); x.node.deps.forEach(function (dd) { walk(dd, sub); }); if (/RELATED/.test(x.expr || '')) { var m = /RELATED\("([^"]+)",\s*"([^"]+)"\)/.exec(x.expr); if (m) h('li', null, 'From ' + title(m[1]) + ', field ' + m[2] + ', matched on the relationship', sub); } }
        else h('span', null, ' ← ' + (x.source_field || f) + ' in ' + ((S.byId('datasets', d) || {}).credit || d) + (x.synthetic === '1' ? ' (synthetic)' : ''), li);
      })(c.field, h('ul', 'strace', null, cc));
      UI.next(cc, [['What uses it?', function () { DO.uses(c); }]]);
    },
    uses: function (c) {
      var u = usesOf(c.field), cc = card('What uses ' + lbl(c.field), u.length ? u.length + ' thing' + (u.length > 1 ? 's' : '') + ' would notice if it changed' : 'Nothing in the model uses it yet');
      UI.kv(cc, u.map(function (x) { return [x[0], x[1]]; }));
      UI.next(cc, [['Trace it back to its source', function () { DO.trace(c); }]]);
    },
    bring: function (c) {
      var rf = c.rf, d = dsId(), id = freeId(rf.field + '_' + rf.dataset);
      put('calcs', [{ dataset: d, id: id, label: rf.label + ' (' + title(rf.dataset) + ')', kind: 'measure', expr: 'RELATED("' + rf.dataset + '", "' + rf.field + '")', format: rf.format || '', agg: rf.agg === 'sum' ? 'sum' : 'mean', folder: 'Related', about: 'Blended from ' + title(rf.dataset) + ': ' + (rf.about || '') }]);
      paint(rf.label + ' came across the relationship'); window.SUITE_ACTIONS.DO.puton({ field: id });
    },
    relhow: function (c) {
      var rel = c.rel, k = cardinality(rel), cc = card(title(rel.left) + ' ↔ ' + title(rel.right), rel.about);
      UI.kv(cc, [['Matched on', rel.keys.split(';').join(' and ')], ['Declared', rel.cardinality], ['Found in the rows', k.found], ['Keys on the left', Object.keys(k.cl).length + ' (' + k.nl + ' rows)'], ['Keys on the right', Object.keys(k.cr).length + ' (' + k.nr + ' rows)'], ['Keys on both sides', k.both.length]]);
      if (k.found !== rel.cardinality) h('p', 'swarn', 'The rows do not agree with what is declared: declared ' + rel.cardinality + ', found ' + k.found + '. Totals are still safe, because each table is added up to the keys before they meet.', cc);
      UI.next(cc, [['Would a plain join count rows twice?', function () { DO.relfan(c); }]]);
    },
    relfan: function (c) {
      var rel = c.rel, k = cardinality(rel), m = S.fieldsOf(rel.left).filter(function (f) { return f.kind === 'measure' && f.agg === 'sum'; })[0] || S.fieldsOf(rel.left).filter(function (f) { return f.kind === 'measure'; })[0], sl = {};
      baseRows(rel.left).forEach(function (r) { var kk = k.ks.mine.map(function (f) { return r[f]; }).join('\u0001'); sl[kk] = (sl[kk] || 0) + (num(r[m.field]) || 0); });
      var joined = 0, naive = 0, right = 0; k.both.forEach(function (kk) { joined += k.cl[kk] * k.cr[kk]; naive += sl[kk] * k.cr[kk]; right += sl[kk]; });
      var times = right ? naive / right : 1, cc = card('Would a plain join count rows twice?', title(rel.left) + ' and ' + title(rel.right) + ', on ' + rel.keys.split(';').join(' and '));
      h('p', 'sfan', times > 1.001 ? 'Yes. A plain join makes ' + joined.toLocaleString() + ' rows out of ' + k.nl + ' and ' + k.nr + ', and ' + m.label + ' would add up to ' + S.fmt(naive) + ' instead of ' + S.fmt(right) + ': each row counted about ' + times.toFixed(1) + ' times (a fan trap; with two fact tables, a chasm trap).' : 'No: every key matches at most one row, so a plain join counts each row once.', cc);
      UI.kv(cc, [['Plain join', S.fmt(naive)], ['The relationship', S.fmt(right)], ['Counted', times.toFixed(2) + ' times']]);
      h('p', 'dsub', 'The suite never joins row by row. Each table is added up to the keys on its own first (one query per table, as Business Objects does with contexts, and as Tableau’s relationships do), and only those totals meet.', cc);
      cc.dataset.times = times; cc.dataset.naive = naive; cc.dataset.right = right;
    },
    relopen: function (c) { A().pickDataset(c.rel.left === dsId() ? c.rel.right : c.rel.left); },
    ctxset: function (c) { var src = c.src || srcOf(dsId()); if (!src) return; setCtx(src, c.ctx || null); var cx = ctxOn(src); A().push(); paint(cx ? 'Context: ' + cx.label + '. Only its relationships are used now' : 'No context: the direct relationship each time'); A().setTab('source'); },
    relctx: function (c) { var src = srcOf(dsId()), cc = card('Contexts for the loop', 'Pick which relationships a question uses. From rows/contexts.csv.'); loopSection(cc, src, dsId()); },
    relkeys: function (c) {   /* JD-SL02: the join keys, edited: pairs of fields, checked against the rows as you pick */
      var rel = c.rel, pairs = rel.keys.split(';').map(function (k) { return k.split('='); }), cc = card('Match ' + title(rel.left) + ' to ' + title(rel.right) + ' on…', 'Pick the field on each side; add a pair for a key made of two fields. The suite counts how many keys find a partner before you save.'), box = h('div', 'skeys', null, cc), info = h('p', 'hint skeyinfo', '', cc);
      function opts(sel, t, v) { S.fieldsOf(t).filter(function (f) { return f.kind !== 'measure' || /id|code|year/i.test(f.field); }).forEach(function (f) { var o = h('option', null, F.label(f) + ' (' + f.field + ')', sel); o.value = f.field; }); sel.value = v; }
      function keysNow() { return [].slice.call(box.querySelectorAll('.skeyrow')).map(function (r) { var s2 = r.querySelectorAll('select'); return s2[0].value + '=' + s2[1].value; }).join(';'); }
      function check() { var k = cardinality(Object.assign({}, rel, { keys: keysNow() })); info.textContent = k.both.length + ' keys on both sides (' + Object.keys(k.cl).length + ' on the left, ' + Object.keys(k.cr).length + ' on the right); found in the rows: ' + k.found + '. A plain join would make ' + k.both.reduce(function (n, kk) { return n + k.cl[kk] * k.cr[kk]; }, 0).toLocaleString() + ' rows.'; save.disabled = !k.both.length; save.title = k.both.length ? '' : 'No key finds a partner: nothing would match'; }
      function row(p) { var r = h('div', 'drow skeyrow', null, box), a = h('select', 'skl', null, r); h('span', null, '=', r); var b = h('select', 'skr', null, r); a.setAttribute('aria-label', title(rel.left) + ' field'); b.setAttribute('aria-label', title(rel.right) + ' field'); opts(a, rel.left, p[0]); opts(b, rel.right, p[1]); a.onchange = b.onchange = check; var x = h('button', 'fx', '✕', r); x.setAttribute('aria-label', 'Take this pair away'); x.onclick = function () { if (box.querySelectorAll('.skeyrow').length > 1) { r.remove(); check(); } }; }
      pairs.forEach(row); var add = h('button', 'dchip', '+ Add a pair', cc); add.onclick = function () { row([S.fieldsOf(rel.left)[0].field, S.fieldsOf(rel.right)[0].field]); check(); };
      var save = h('button', 'dchip on skeysave', 'Save the keys', cc); save.onclick = function () { var k = keysNow(); put('relations', [Object.assign({}, rel, { keys: k })]); paint('Matched on ' + k.split(';').join(' and ')); DO.relhow({ rel: model('relations').filter(function (r) { return r.id === rel.id; })[0] }); };
      check();
    },
    relnew: function () {   /* JD-SL02: a new relationship between two tables of this source */
      var d = dsId(), src = srcOf(d), cc = card('New relationship', 'From ' + title(d) + ' to another table' + (src ? ' of ' + src.title : '') + '. Pick the table, then the keys.'), g = h('div', 'dviews', null, cc);
      R.datasets.map(function (x) { return x.id; }).filter(function (t) { return t !== d && t.charAt(0) !== '_'; }).slice(0, 40).forEach(function (t) {
        var b = h('button', 'dview', title(t), g); b.dataset.table = t;
        b.addEventListener('pointerenter', function () { S.prefetch(t); });
        b.onclick = function () {
          S.load(t).then(function () {
            var id = freeRel(d, t), a = S.fieldsOf(d), z = S.fieldsOf(t), same = a.filter(function (f) { return z.some(function (q) { return q.field === f.field && f.kind !== 'measure'; }); })[0];
            var rel = { id: id, left: d, right: t, keys: (same ? same.field + '=' + same.field : a[0].field + '=' + z[0].field), cardinality: 'many to many', about: 'Made in Edit mode' }; put('relations', [rel]); paint('New relationship: ' + title(d) + ' ↔ ' + title(t)); DO.relkeys({ rel: rel });
          });
        };
      });
    },
    reldel: function (c) { drop('relations', c.rel.id); paint('Relationship taken away'); },
    relcard: function (c) {
      var rel = c.rel, cc = card('How ' + title(rel.left) + ' and ' + title(rel.right) + ' match', 'Declare it; the suite checks it against the rows. Found in the rows: ' + cardinality(rel).found + '.'), g = h('div', 'dviews', null, cc);
      ['one to one', 'one to many', 'many to one', 'many to many'].forEach(function (k) { var b = h('button', 'dview' + (rel.cardinality === k ? ' on' : ''), k, g); b.onclick = function () { put('relations', [Object.assign({}, rel, { cardinality: k })]); paint('Declared ' + k); DO.relhow({ rel: model('relations').filter(function (r) { return r.id === rel.id; })[0] }); }; });
    },
    /* Edit: authoring */
    newcalc: function (c) { calcEditor(null, c.field); },
    calcedit: function (c) { calcEditor(model('calcs').filter(function (r) { return r.id === c.field; })[0]); },
    calcdup: function (c) { var r = model('calcs').filter(function (q) { return q.id === c.field; })[0], L = r.label + ' (copy)'; put('calcs', [Object.assign({}, r, { id: freeId(L), label: L })]); paint('Duplicated as ' + L); },
    semdel: function (c) {
      var t, k, nmv;
      if (c.p) { t = 'params'; k = c.p.id; nmv = c.p.label; } else if (c.mf) { t = 'model_filters'; k = c.mf.id; nmv = c.mf.label; }
      else { t = { calc: 'calcs', set: 'sets', bin: 'bins', group: 'groups' }[typeOf(c.field)]; k = c.field; nmv = lbl(c.field); }
      var u = c.field ? usesOf(c.field).filter(function (x) { return x[0] !== 'This view'; }) : [];
      if (c.field && slotOf(c.field)) A().removeFrom(slotOf(c.field));
      drop(t, k); paint('Deleted ' + nmv + (u.length ? '. Still using it: ' + u.map(function (x) { return x[1]; }).join(', ') : ''));
    },
    newbin: function (c) { binCard(null, c.field); }, binedit: function (c) { binCard(model('bins').filter(function (r) { return r.id === c.field; })[0]); },
    newgroup: function (c) { groupCard(c.field); }, groupedit: function (c) { var rs = model('groups').filter(function (r) { return r.id === c.field; }); groupCard(rs[0].field, rs); },
    groupmarks: function () {
      var ms = marksOnView(), f = ms[0].__info.filt[0], lit = ms.filter(function (n) { return n.classList.contains('lit2') || n.classList.contains('sel') || n.classList.contains('selected'); }).map(function (n) { return String(n.__info.filt[1]); });
      groupCard(f, null, lit.length ? lit : null, ms.map(function (n) { return String(n.__info.filt[1]); }));
    },
    newset: function (c) { setCard(null, c.field); }, setedit: function (c) { setCard(model('sets').filter(function (r) { return r.id === c.field; })[0]); },
    combset: function (c) {
      var me = model('sets').filter(function (r) { return r.id === c.field; })[0], others = model('sets').filter(function (r) { return r.field === me.field && r.id !== me.id; });
      var cc = card('Combine ' + me.label, 'Both sets are of ' + lbl(me.field) + '.'); if (!others.length) return h('p', null, 'Make a second set of ' + lbl(me.field) + ' first.', cc);
      var o = sel(cc, 'With', others.map(function (r) { return [r.id, r.label]; })), how = sel(cc, 'Keep', [['&', 'in both'], ['|', 'in either'], ['-', 'in ' + me.label + ' but not the other']]), nm = inp(cc, 'Name', me.label + ' combined');
      UI.next(cc, [['Save', function () { put('sets', [{ dataset: dsId(), id: freeId(nm.value), label: nm.value, field: me.field, members: '', top: '', by: '', condition: '', combine: me.id + how.value + o.value, about: 'A combined set' }]); paint(nm.value + ' saved'); }]]);
    },
    newhier: function (c) {
      var cc = card('Start a hierarchy with ' + lbl(c.field), 'Tick the levels below it, top to bottom in the order shown; drill moves between them on every view.'), nm = inp(cc, 'Name', lbl(c.field) + ' hierarchy');
      var box = ticks(cc, dims().filter(function (f) { return f.field !== c.field && !hierOf(f.field); }).map(function (f) { return [f.field, F.label(f)]; }), function () { return false; });
      UI.next(cc, [['Save', function () { var lv = [c.field].concat(box.picked()); if (lv.length < 2) return A().toast('Tick at least one level below'); put('hierarchies', [{ dataset: dsId(), hierarchy: freeId(nm.value), label: nm.value, levels: lv.join('|') }]); paint(nm.value + ': ' + lv.map(lbl).join(' › ')); }]]);
    },
    hieradd: function (c) {
      var cc = card('Add ' + lbl(c.field) + ' to a hierarchy', 'It goes at the bottom, one level below the last.'), g = h('div', 'dviews', null, cc);
      hiers().forEach(function (hh) { var b = h('button', 'dview', hh.label + ': ' + hh.levels.map(lbl).join(' › '), g); b.onclick = function () { put('hierarchies', [Object.assign({}, hh.row, { levels: hh.row.levels + '|' + c.field })]); paint(lbl(c.field) + ' added to ' + hh.label); }; });
    },
    hierout: function (c) { var hh = hierOf(c.field), lv = hh.row.levels.split('|').filter(function (x) { return x !== c.field; }); if (lv.length < 2) drop('hierarchies', hh.id); else put('hierarchies', [Object.assign({}, hh.row, { levels: lv.join('|') })]); paint(lbl(c.field) + ' taken out of ' + hh.label); },
    newfilter: function () {
      var cc = card('New filter in the model', 'A condition in the formula language, row by row, like [year] >= 1990.'), nm = inp(cc, 'Name', 'My filter'), ex = inp(cc, 'Keep the rows where', ''), sc = sel(cc, 'Kind', [['predefined', 'Predefined: switched on from the Fields pane'], ['context', 'Context: applied before sets, Top N and FIXED'], ['source', 'Data source: always on, for every view']]), say = h('p', 'sstat', null, cc);
      ex.oninput = function () { var r = compile(ex.value, dsId()); say.textContent = r.err ? '✗ ' + r.err : r.lv === 'agg' ? '✗ A filter in the model works row by row: take the total away' : '✓ keeps ' + keep(S.D[dsId()], ex.value, { d: dsId(), lod: {}, dims: [], nodes: [], errs: [] }).length + ' of ' + S.D[dsId()].length + ' rows'; };
      UI.next(cc, [['Save', function () { var r = compile(ex.value, dsId()); if (r.err || r.lv === 'agg') return A().toast('Not saved: ' + (r.err || 'a filter works row by row')); put('model_filters', [{ dataset: dsId(), id: freeId(nm.value), label: nm.value, expr: ex.value, scope: sc.value, on: sc.value === 'predefined' ? '0' : '1', about: 'Your filter' }]); paint(nm.value + ' saved'); }]]);
    },
    alias: function (c) {
      var cc = card('Aliases for ' + lbl(c.field), 'Your own name for each value. Views show the alias; the data keeps its own value.'), cur = {}, rawVals = valuesOf(c.field, baseRows(dsId()));
      model('aliases').forEach(function (a) { if (a.field === c.field) cur[a.value] = a.alias; });
      var ins = rawVals.slice(0, 60).map(function (v) { var i = inp(cc, v[0], cur[v[0]] || ''); i.placeholder = v[0]; i.dataset.v = v[0]; return i; });
      UI.next(cc, [['Save', function () { var n = 0; ins.forEach(function (i) { var v = i.value.trim(); if (v && v !== i.dataset.v) { put('aliases', [{ dataset: dsId(), field: c.field, value: i.dataset.v, alias: v }]); n++; } else if (cur[i.dataset.v]) drop('aliases', c.field + '\u0001' + i.dataset.v); }); paint(n + ' alias' + (n === 1 ? '' : 'es') + ' for ' + lbl(c.field)); }]]);
      cc.ins = ins;
    },
    fmt: function (c) {
      var f = fld(c.field), sample = AGG.MEDIAN(S.D[dsId()].map(function (r) { return r[c.field]; })) || 1234.5, cc = card('Default number format of ' + F.label(f), 'How ' + F.label(f) + ' reads on every view: axes, labels and hover. A sample value: ' + sample), g = h('div', 'dviews', null, cc);
      (R.number_formats || []).forEach(function (fr) { var b = h('button', 'dview' + ((f.format || 'auto') === fr.id ? ' on' : ''), null, g); b.dataset.fmt = fr.id; h('b', null, fr.label, b); h('small', null, fmtWith(fr, sample) + ' · ' + fr.about, b); b.onclick = function () { setDefault(c.field, { format: fr.id === 'auto' ? '' : fr.id }, F.label(f) + ' now reads like ' + fmtWith(fr, sample)); }; });
    },
    aggdef: function (c) {
      var f = fld(c.field), rows = S.D[dsId()], cc = card('Default aggregation of ' + F.label(f), 'The model default: how it adds up when rows meet in one mark, in every view that has no choice of its own (a view sets its own with Add up differently in this view). Over all ' + rows.length + ' rows:'), g = h('div', 'dviews', null, cc);
      (R.aggregations || []).forEach(function (a) { var b = h('button', 'dview' + (f.agg === a.id ? ' on' : ''), null, g); b.dataset.agg = a.id; h('b', null, a.label, b); h('small', null, S.fmt(aggFn(a.id)(rows.map(function (r) { return nz(r[c.field]); }))) + ' · ' + a.about, b); b.onclick = function () { setDefault(c.field, { agg: a.id }, F.label(f) + ' now adds up by ' + a.label.toLowerCase()); }; });
    },
    meaning: function (c) {
      var f = fld(c.field), cc = card('Meaning and synonyms of ' + F.label(f), 'Shown on hover and in menus; the Fields search finds a field by any of its synonyms.'), ab = inp(cc, 'What it means', f.about), sy = inp(cc, 'Synonyms, with commas', f.synonyms);
      UI.next(cc, [['Save', function () { setDefault(c.field, { about: ab.value.trim(), synonyms: sy.value.trim() }, 'Meaning saved'); }]]);
    },
    otype: function (c) {
      var f = fld(c.field), cc = card('Object type of ' + F.label(f), 'Dimensions split the rows, details describe another dimension (one value per value of it), measures add up.'), of = sel(cc, 'A detail of', dims().filter(function (x) { return x.field !== c.field; }).map(function (x) { return [x.field, F.label(x)]; }), f.detail_of), g = h('div', 'dviews', null, cc);
      ['dimension', 'detail', 'measure'].forEach(function (t) { var b = h('button', 'dview' + (f.otype === t ? ' on' : ''), t, g); b.onclick = function () { setDefault(c.field, { type: t, detail_of: t === 'detail' ? of.value : '' }, F.label(f) + ' is a ' + t + (t === 'detail' ? ' of ' + lbl(of.value) : '')); }; });
    },
    certify: function (c) { setDefault(c.field, { certified: '1', owner: 'you, in this browser' }, lbl(c.field) + ' certified'); },
    uncertify: function (c) { setDefault(c.field, { certified: '', owner: '' }, 'Certification taken off ' + lbl(c.field)); },
    replace: function (c) {
      var f = fld(c.field), fam = f.kind === 'measure' ? ['measure'] : ['dim', 'label', 'level', 'time', 'from', 'to'], cc = card('Replace ' + F.label(f) + ' everywhere', 'Every formula, set, bin, group, hierarchy, shelf, filter and key that uses it moves to the field you pick. ' + usesOf(c.field, true).length + ' use it in this dataset.'), g = h('div', 'dviews', null, cc);
      S.fieldsOf(dsId()).filter(function (x) { return x.field !== c.field && fam.indexOf(x.kind) >= 0; }).forEach(function (x) { var b = h('button', 'dview', F.label(x), g); b.dataset.field = x.field; b.onclick = function () { A().push(); var n = replaceRefs(c.field, x.field); paint(n + ' reference' + (n === 1 ? '' : 's') + ' moved from ' + F.label(f) + ' to ' + F.label(x)); }; });
    }
  };
  function setDefault(f, patch, msg) {
    if (typeOf(f) === 'calc' && (patch.format !== undefined || patch.agg !== undefined || patch.about !== undefined)) { var r = model('calcs').filter(function (q) { return q.id === f; })[0]; if (r) { put('calcs', [Object.assign({}, r, patch.format !== undefined ? { format: patch.format } : {}, patch.agg !== undefined ? { agg: patch.agg } : {}, patch.about !== undefined ? { about: patch.about } : {})]); } }
    putMeta(f, patch); paint(msg);
  }
  function flip(id, v, into) {
    var C = cust(), M = semOf(C); M.flips = M.flips || {}; var fl = M.flips[id] = M.flips[id] || { add: [], drop: [] };
    v = String(v); fl.add = fl.add.filter(function (x) { return x !== v; }); fl.drop = fl.drop.filter(function (x) { return x !== v; }); (into ? fl.add : fl.drop).push(v);
    F.save(C); A().push(); paint(v + (into ? ' is now in ' : ' is now out of ') + (nodeOf(id) || {}).label);
  }
  function binCard(row, f) {
    f = row ? row.field : f; var vs = S.D[dsId()].map(function (r) { return num(r[f]); }).filter(function (v) { return v != null; }), mm = S.kit.minmax(vs), lo = mm[0], hi = mm[1];
    var nice = row ? row.size : String(Math.pow(10, Math.floor(Math.log10((hi - lo) / 10 || 1))) * ((hi - lo) / 10 / Math.pow(10, Math.floor(Math.log10((hi - lo) / 10 || 1))) > 5 ? 5 : (hi - lo) / 10 / Math.pow(10, Math.floor(Math.log10((hi - lo) / 10 || 1))) > 2 ? 2 : 1));
    var cc = card(row ? 'Change ' + row.label : 'Bins of ' + lbl(f), lbl(f) + ' runs from ' + S.fmt(lo) + ' to ' + S.fmt(hi) + '. The size may be a number or a parameter, like [Bin size].'), nm = inp(cc, 'Name', row ? row.label : lbl(f) + ' (bins)'), sz = inp(cc, 'Size of each bin', nice), say = h('p', 'sstat', null, cc);
    sz.oninput = function () { var s = /^\[/.test(sz.value) ? 0 : +sz.value; say.textContent = s > 0 ? Math.ceil((hi - lo) / s + 1) + ' bins' : sz.value ? 'Uses a parameter' : ''; }; sz.oninput();
    UI.next(cc, [['Save', function () { put('bins', [{ dataset: dsId(), id: row ? row.id : freeId(nm.value), label: nm.value, field: f, size: sz.value.trim(), about: 'Bins of ' + lbl(f) }]); paint(nm.value + ' saved'); }]]);
    cc.size = sz; cc.nm = nm; return cc;
  }
  function groupCard(f, rows, pre, only) {
    var draft = (rows || []).map(function (r) { return { group: r.group, values: r.values.split('|') }; }), vals = valuesOf(f).filter(function (v) { return !only || only.indexOf(v[0]) >= 0; });
    var cc = card(rows ? 'Change ' + rows[0].label : 'Group ' + lbl(f) + '’s values', 'Tick values, name the group, add it; repeat. Values in no group keep their own name, or the name you give the rest.');
    var nm = inp(cc, 'Name of the new field', rows ? rows[0].label : lbl(f) + ' (group)'), other = inp(cc, 'Everything else is called', rows ? rows[0].other : ''), gname = inp(cc, 'Name for the ticked values', pre ? pre.slice(0, 2).join(' and ') + (pre.length > 2 ? ' and more' : '') : 'Group ' + (draft.length + 1));
    var list = h('ol', 'dlist sgroups', null, cc), box = ticks(cc, vals, function (v) { return pre && pre.indexOf(v) >= 0; });
    function show() { list.innerHTML = ''; draft.forEach(function (g) { h('li', null, g.group + ': ' + g.values.join(', '), list); }); }
    show();
    UI.next(cc, [['Add the ticked as a group', function () { var p = box.picked(); if (!p.length) return A().toast('Tick some values first'); draft = draft.map(function (g) { return { group: g.group, values: g.values.filter(function (v) { return p.indexOf(v) < 0; }) }; }).filter(function (g) { return g.values.length; }); draft.push({ group: gname.value.trim() || 'Group', values: p }); box.querySelectorAll('input').forEach(function (i) { i.checked = false; }); gname.value = 'Group ' + (draft.length + 1); show(); }],
      ['Save', function () { if (!draft.length) return A().toast('Add a group first'); var id = rows ? rows[0].id : freeId(nm.value); put('groups', draft.map(function (g) { return { dataset: dsId(), id: id, label: nm.value.trim(), field: f, group: g.group, values: g.values.join('|'), other: other.value.trim() }; }), id); paint(nm.value + ' saved: ' + draft.length + ' group' + (draft.length > 1 ? 's' : '')); }]]);
    cc.box = box; cc.gname = gname; cc.nm = nm; return cc;
  }
  function setCard(row, f) {
    f = row ? row.field : f; var d = dsId(), cc = card(row ? 'Change who is in ' + row.label : 'Set of ' + lbl(f), 'In or out, three ways: picked by hand, the top N by a measure (N may be a parameter, like [Top N]), or a condition over the rows of each value, like AVG([x]) > 10.');
    var nm = inp(cc, 'Name', row ? row.label : lbl(f) + ' set'), how = sel(cc, 'Who is in', [['members', 'Picked by hand'], ['top', 'The top N by a measure'], ['condition', 'Those meeting a condition']], row ? (row.top ? 'top' : row.condition ? 'condition' : 'members') : 'members');
    var pick = h('div', 'sway', null, cc), cur = row && row.members ? row.members.split('|') : [], box = ticks(pick, valuesOf(f), function (v) { return cur.indexOf(v) >= 0; });
    var tp = h('div', 'sway', null, cc), n = inp(tp, 'N', row ? row.top || 10 : 10), by = sel(tp, 'By', measures().map(function (m) { return [m.field, F.label(m)]; }), row ? row.by : '');
    var cd = h('div', 'sway', null, cc), cond = inp(cd, 'Condition', row ? row.condition : ''), say = h('p', 'sstat', null, cd);
    cond.oninput = function () { var r = compile(cond.value, d); say.textContent = r.err ? '✗ ' + r.err : r.lv !== 'agg' ? '✗ A set’s condition is worked out over each value’s rows: use a total like SUM or AVG' : '✓ a condition per ' + lbl(f); };
    function sw() { pick.hidden = how.value !== 'members'; tp.hidden = how.value !== 'top'; cd.hidden = how.value !== 'condition'; } how.onchange = sw; sw();
    UI.next(cc, [['Save', function () {
      var r = { dataset: d, id: row ? row.id : freeId(nm.value), label: nm.value.trim(), field: f, members: '', top: '', by: '', condition: '', combine: '', about: row ? row.about : 'Your set' };
      if (how.value === 'members') r.members = box.picked().join('|'); if (how.value === 'top') { r.top = n.value.trim(); r.by = by.value; } if (how.value === 'condition') { var k = compile(cond.value, d); if (k.err || k.lv !== 'agg') return A().toast('Not saved: ' + (k.err || 'the condition needs a total')); r.condition = cond.value; }
      put('sets', [r]); paint(r.label + ' saved');
    }]]);
    cc.how = how; cc.box = box; cc.n = n; cc.by = by; cc.cond = cond; cc.nm = nm; return cc;
  }

  /* ---- the Fields pane: hierarchies and the model's folders as groups, parameters with their controls, the model's
     filters as switches, related tables with their own chips, a search that reads synonyms, and who you are viewing as ---- */
  var HG = {};
  function groups(fields, used, editing) {
    var out = [], C = cust(), ok = function (f) { return !used[f.field] && (editing || C.hidden.indexOf(f.field) < 0); }; HG = {};
    hiers().forEach(function (hh) { var fs = hh.levels.map(function (f) { return fields.filter(function (x) { return x.field === f; })[0]; }).filter(function (f) { return f && ok(f); }); if (!fs.length) return; var t = '⋔ ' + hh.label; HG[t] = hh; out.push([t, fs]); fs.forEach(function (f) { used[f.field] = 1; }); });
    var fo = {}; fields.forEach(function (f) { if (f.folder && ok(f)) (fo[f.folder] = fo[f.folder] || []).push(f); });
    Object.keys(fo).sort().forEach(function (g) { out.push(['▹ ' + g, fo[g]]); fo[g].forEach(function (f) { used[f.field] = 1; }); });
    return out;
  }
  function badge(chip, f) {
    var w = document.createElement('span'); w.className = 'sbadges';
    function b(cls, t, tip) { var e = document.createElement('span'); e.className = 'sbadge ' + cls; e.textContent = t; e.title = tip; w.appendChild(e); }
    if (f.sem) b('sem s-' + f.sem, SO.X.one('kind:' + f.sem, 'glyph'), SO.X.one('kind:' + f.sem, 'label') + ': ' + (f.expr ? shown(f.expr) : f.source_field) + (f.lv ? ' (' + (f.lv === 'agg' ? 'aggregate' : 'row level') + ')' : ''));
    if (f.otype === 'detail') b('otype', 'detail', 'A detail of ' + lbl(f.detail_of) + ': one value for each ' + lbl(f.detail_of).toLowerCase());
    if (f.certified === '1') b('cert', '✓', 'Certified' + (f.owner ? ' by ' + f.owner : ''));
    if (X && X.hide && X.hide.indexOf(f.field) >= 0) b('lock', 'restricted', 'Your role may not see these values');
    if (f.sem && f.node && f.node.err) b('bad', '!', f.node.err);
    if (w.childNodes.length) chip.insertBefore(w, chip.querySelector('.about'));
    if (f.synonyms) chip.dataset.syn = f.synonyms;
    var ab = chip.querySelector('.about'); if (ab && f.synonyms) ab.textContent += ' · also called ' + f.synonyms;
  }
  function section(parent, t, sub) { var s = h('section', 'ssec', null, parent); h('div', 'fgroup', t, s); if (sub) h('p', 'hint', sub, s); return s; }
  function panel(fl, sp) {
    var d = dsId(), st = A().st; if (!d || d.charAt(0) === '_') return;
    /* search, right under the dataset header */
    var q = document.createElement('input'); q.className = 'fsearch'; q.placeholder = 'Find a field: name, meaning or synonym'; q.value = SEM.q; q.setAttribute('aria-label', 'Find a field');
    fl.insertBefore(q, fl.children[1] || null);
    function filt() {
      var s = q.value.trim().toLowerCase(); SEM.q = q.value; if (window.SUITE_FPANE) SUITE_FPANE.filter(s);   /* fieldspane.js filters over every field, drawn or not; the rest (related tables) is hidden below */
      var hit = function (t) { return !s || String(t).toLowerCase().indexOf(s) >= 0; };   /* JD-OS01: everything in the pane narrows, not only this table's chips */
      [].slice.call(fl.querySelectorAll('.chip')).forEach(function (c) { var f = S.fieldOf(c.dataset.ds || d, c.dataset.field) || {}; c.hidden = !hit(F.label(f) + ' ' + f.field + ' ' + (f.about || '') + ' ' + (f.synonyms || '')); });
      [].slice.call(fl.querySelectorAll(':scope > .fgroup')).forEach(function (g) { var n = g.nextElementSibling, any = false; while (n && n.classList.contains('chip')) { if (!n.hidden) any = true; n = n.nextElementSibling; } g.hidden = !!s && !any; });
      [].slice.call(fl.querySelectorAll('.sparam')).forEach(function (r) { var pp = params().filter(function (x) { return x.id === r.dataset.param; })[0] || {}; r.hidden = !hit((pp.label || '') + ' ' + (pp.about || '')); });
      [].slice.call(fl.querySelectorAll('.smf')).forEach(function (b) { var m = model('model_filters').filter(function (x) { return x.id === b.dataset.mf; })[0] || {}; b.hidden = !hit((m.label || '') + ' ' + (m.expr || '')); });
      [].slice.call(fl.querySelectorAll('details.srel')).forEach(function (dt) { var any = [].some.call(dt.querySelectorAll('.chip'), function (c) { return !c.hidden; }); dt.hidden = !!s && !any; if (s && any) dt.open = true; });
      [].slice.call(fl.querySelectorAll('.ssec')).forEach(function (sec) { var any = [].some.call(sec.querySelectorAll('.chip, .sparam, .smf'), function (n) { return !n.hidden && !(n.closest('details') && n.closest('details').hidden); }); sec.hidden = !!s && !any; });
      var none = fl.querySelector('.fnone'), anyAt = [].some.call(fl.querySelectorAll('.chip, .sparam, .smf'), function (n) { return !n.hidden && !n.closest('[hidden]'); }); if (none && s) none.hidden = anyAt;
    }
    q.oninput = filt; q.addEventListener('keydown', function (e) { e.stopPropagation(); }); filt();
    /* hierarchy headers are objects with their own menu */
    [].slice.call(fl.querySelectorAll('.fgroup')).forEach(function (g) {
      var hh = HG[g.textContent]; if (!hh) return; g.classList.add('shier'); g.tabIndex = 0; g.title = hh.label + ': ' + hh.levels.map(lbl).join(' › ') + '. Right-click to drill or put it on the view.';
      var go = function (x, y) { window.SUITE_ACTIONS.open('hier', { hier: hh, field: onView(hh), title: 'Hierarchy: ' + hh.label, data: [] }, x, y); };
      g.addEventListener('contextmenu', function (e) { e.preventDefault(); go(e.clientX, e.clientY); });
      g.addEventListener('keydown', function (e) { if (e.key === 'Enter') { var r = g.getBoundingClientRect(); go(r.left, r.bottom); } });
    });
    var ps = params();
    if (ps.length) { var sec = section(fl, 'Parameters', st.mode === 'edit' ? 'Right-click one to change its range' : 'Change one and every calculation, set and filter that uses it follows');
      ps.forEach(function (p) { var row = h('div', 'sparam', null, sec); row.dataset.param = p.id; h('span', 'pn', p.label, row); control(p, row); row.title = p.about || ''; row.addEventListener('contextmenu', function (e) { e.preventDefault(); window.SUITE_ACTIONS.open('param', { p: p, title: 'Parameter: ' + p.label, data: [] }, e.clientX, e.clientY); }); }); }
    var mfs = model('model_filters');
    if (mfs.length) { var fs = section(fl, 'Filters in the model', 'Data source filters are always on; context filters come before sets and Top N; the rest switch on and off');
      mfs.forEach(function (m) { var on = mfOn(m), b = h('button', 'smf' + (on ? ' on' : '') + ' sc-' + m.scope, null, fs); b.dataset.mf = m.id; h('span', null, (on ? '● ' : '○ ') + m.label, b); h('small', null, { source: 'data source', context: 'context', predefined: 'predefined' }[m.scope], b); b.title = m.about + ' · ' + m.expr;
        b.onclick = function () { if (m.scope === 'source') return A().toast(m.label + ' is a data source filter: always on'); DO[mfOn(m) ? 'mfoff' : 'mfon']({ mf: m }); };
        b.addEventListener('contextmenu', function (e) { e.preventDefault(); window.SUITE_ACTIONS.open('mfilter', { mf: m, title: 'Filter: ' + m.label, data: [] }, e.clientX, e.clientY); }); }); }
    var rels = related(d);
    if (rels.length) { var rs = section(fl, 'Related tables', 'Fields from tables this one is related to. Right-click one to bring it across: it is matched on the keys and added up first, so nothing counts twice.');
      rels.forEach(function (rel) { var other = rel.left === d ? rel.right : rel.left; if (!S.D[other]) return; var det = h('details', 'srel', null, rs); h('summary', null, title(other) + ' · on ' + rel.keys.split(';').join(', ') + ' · ' + rel.cardinality, det);
        S.fieldsOf(other).filter(function (f) { return f.kind === 'measure'; }).forEach(function (f) { var ch = F.chip(f, { compact: true }); ch.classList.add('srelf'); det.appendChild(ch); ch.tabIndex = 0;
          ch.dataset.ds = other; var go = function (x, y) { window.SUITE_ACTIONS.open('relfield', { rf: f, rel: rel, title: f.label + ' in ' + title(other), data: [] }, x, y); };
          ch.addEventListener('contextmenu', function (e) { e.preventDefault(); go(e.clientX, e.clientY); }); ch.addEventListener('keydown', function (e) { if (e.key === 'Enter') { var r = ch.getBoundingClientRect(); go(r.left, r.bottom); } }); }); }); }
    /* who you are viewing as, and which model filters are on, above the view */
    var fb = document.getElementById('filters');
    if (window.SUITE_SECURITY && SUITE_SECURITY.restricted()) { var SR = SUITE_SECURITY.report, tb = SR.tables[d], ub = h('button', 'fchip suserchip', '🔒 Signed in as ' + SR.name + ' (' + SR.label + ')' + (tb ? ': ' + tb.after + ' of ' + tb.before + ' rows' + (tb.hidden.length ? ', ' + tb.hidden.length + ' fields restricted' : '') : ': no rule for this table, every row') + (SR.errors.length ? ' · ' + SR.errors.join('; ') : '') + ' · switch', fb); ub.title = 'Enforced on the data in this page. Click to sign in as someone else'; ub.onclick = function () { DO.signinas(); }; }
    if (SEM.role) { var rl = roles().filter(function (r) { return r.role === SEM.role; })[0], rb = h('button', 'fchip srolechip', '🔒 Viewing as ' + rl.label + ': ' + S.D[d].length + ' of ' + BASE[d].length + ' rows ✕', fb); rb.onclick = function () { DO.viewasoff(); }; }
    mfs.filter(function (m) { return m.scope !== 'source' && mfOn(m); }).forEach(function (m) { var b = h('button', 'fchip smfchip', m.label + ' ✕', fb); b.onclick = function () { DO.mfoff({ mf: m }); }; });
    filt();   /* the sections drawn after the find box narrow too */
    if (sp) source(sp, d);
  }
  /* JD-SL08: the loop, what a query around it would do, and the contexts that break it */
  function loopJoin(src) {   /* rows a single query joining all three tables around the loop would make (every condition at once) */
    var lp = srcRels(src); if (lp.length !== 3) return null; var ts = src.tables.split('|');
    if (ts.length !== 3) return null; var A0 = ts[0], B0 = ts[1], C0 = ts[2], rel = function (x, y) { return lp.filter(function (r) { return (r.left === x && r.right === y) || (r.left === y && r.right === x); })[0]; };
    var ab = rel(A0, B0), bc = rel(B0, C0), ac = rel(A0, C0); if (!ab || !bc || !ac) return null;
    var kab = keysOf(ab, A0), kbc = keysOf(bc, B0), kac = keysOf(ac, A0), key = function (r, fs) { return fs.map(function (f) { return r[f]; }).join('\u0001'); };
    var bIdx = {}; baseRows(B0).forEach(function (r) { (bIdx[key(r, kab.theirs)] = bIdx[key(r, kab.theirs)] || []).push(r); });
    var cIdx = {}; baseRows(C0).forEach(function (r) { var k = key(r, kbc.theirs) + '\u0002' + key(r, kac.theirs); cIdx[k] = (cIdx[k] || 0) + 1; });
    var n = 0; baseRows(A0).forEach(function (a) { (bIdx[key(a, kab.mine)] || []).forEach(function (b) { n += cIdx[key(b, kbc.mine) + '\u0002' + key(a, kac.mine)] || 0; }); });
    return { n: n, tables: ts };
  }
  function loopSection(w, src, d) {
    var lp = loopOf(src); if (!lp.length) return;
    var cs = contexts(src), on = ctxOn(src), sec = h('section', 'sloop', null, w), lj = loopJoin(src);
    h('h5', null, 'A loop: ' + src.tables.split('|').map(title).join(' – ') + ' – ' + title(src.tables.split('|')[0]), sec);
    h('p', 'hint', 'These relationships go round in a circle, so a question across them could travel either way. ' + (lj ? 'One query joining all ' + lj.tables.length + ' tables around the loop would make ' + lj.n.toLocaleString() + ' rows out of ' + lj.tables.map(function (t) { return baseRows(t).length; }).join(' + ') + '. ' : '') + 'A context picks the relationships to use; each table is then added up to its keys on its own, one query per table.', sec);
    var g = h('div', 'dviews sctx', null, sec);
    [{ id: '', label: 'No context', about: 'The direct relationship each time; a choice between two equal ways is refused and names the contexts' }].concat(cs).forEach(function (c) {
      var b = h('button', 'dview sctxb' + ((on ? on.id : '') === c.id ? ' on' : ''), null, g); b.dataset.ctx = c.id; b.setAttribute('aria-pressed', (on ? on.id : '') === c.id);
      h('b', null, c.label, b); var rs = c.relations ? c.relations.split('|').map(function (id) { var r = model('relations').filter(function (q) { return q.id === id; })[0]; return r ? title(r.left) + '–' + title(r.right) + ' (' + plainRows(r).toLocaleString() + ' joined rows)' : id; }).join(', ') : '';
      h('small', null, (rs ? 'Uses ' + rs + '. ' : '') + (c.about || ''), b);
      b.onclick = function () { DO.ctxset({ src: src, ctx: c.id }); };
    });
  }
  function plainRows(rel) { var k = cardinality(rel), n = 0; k.both.forEach(function (kk) { n += k.cl[kk] * k.cr[kk]; }); return n; }
  /* ---- the Source tab: the source this table belongs to, its tables and their relationships, drawn and clickable ---- */
  function source(sp, d) {
    var src = srcOf(d), rels = model('relations'), w = h('section', 'smodel', null, sp);
    h('h4', null, src ? 'The model: ' + src.title : 'The model', w);
    if (!src) { h('p', 'hint', 'This table is a source of its own: no relationships to other tables.', w); return; }
    h('p', 'hint', src.about + '. Lines are relationships; right-click one for how it matches and whether a plain join would count rows twice.', w);
    var ts = src.tables.split('|').filter(function (t) { return S.D[t]; }), W = 300, H = 150, NS = 'http://www.w3.org/2000/svg', sv = document.createElementNS(NS, 'svg'); sv.setAttribute('viewBox', '0 0 ' + W + ' ' + H); sv.setAttribute('class', 'smap'); w.appendChild(sv);
    var pos = {}; ts.forEach(function (t, i) { var a = -Math.PI / 2 + i * 2 * Math.PI / ts.length; pos[t] = [W / 2 + Math.cos(a) * 105, H / 2 + Math.sin(a) * 48]; });
    function el(n, a, t) { var e = document.createElementNS(NS, n); for (var k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; sv.appendChild(e); return e; }
    var open = function (rel, x, y) { window.SUITE_ACTIONS.open('relation', { rel: rel, title: 'Relationship: ' + title(rel.left) + ' ↔ ' + title(rel.right), data: [] }, x, y); };
    rels.filter(function (r) { return pos[r.left] && pos[r.right]; }).forEach(function (r) {
      var a = pos[r.left], b = pos[r.right], ln = el('line', { x1: a[0], y1: a[1], x2: b[0], y2: b[1], class: 'srelline' + (r.left === d || r.right === d ? ' mine' : '') + (activeRels(d).some(function (q) { return q.id === r.id; }) ? '' : ' off'), tabindex: 0 }); ln.dataset.rel = r.id; el('title', {}, r.keys + ' · ' + r.cardinality);
      ln.querySelector || 0; ln.addEventListener('contextmenu', function (e) { e.preventDefault(); open(r, e.clientX, e.clientY); });
      el('text', { x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2 - 3, class: 'srellab', 'text-anchor': 'middle' }, r.cardinality.replace(' to ', ':').replace(/many/g, 'n').replace(/one/g, '1'));
    });
    ts.forEach(function (t) { var p = pos[t], g = el('g', { class: 'stable' + (t === d ? ' cur' : ''), tabindex: 0 }); g.dataset.table = t; var r = document.createElementNS(NS, 'rect'); r.setAttribute('x', p[0] - 52); r.setAttribute('y', p[1] - 14); r.setAttribute('width', 104); r.setAttribute('height', 28); r.setAttribute('rx', 6); g.appendChild(r);
      var tx = document.createElementNS(NS, 'text'); tx.setAttribute('x', p[0]); tx.setAttribute('y', p[1] + 4); tx.setAttribute('text-anchor', 'middle'); var nm = title(t); tx.textContent = nm.length > 17 ? nm.slice(0, 16) + '…' : nm; g.appendChild(tx); var ti = document.createElementNS(NS, 'title'); var rc = (BASE[t] || S.D[t]) ? (BASE[t] || S.D[t]).length : (S.byId('datasets', t) || {}).n || 0; ti.textContent = nm + ' · ' + rc + ' rows · ' + S.fieldsOf(t).length + ' fields' + (t === d ? ' (open now)' : '. Click to open'); g.appendChild(ti);
      g.addEventListener('pointerenter', function () { if (t !== d) S.prefetch(t); });
      g.addEventListener('click', function () { if (t !== d) A().pickDataset(t); }); });
    loopSection(w, src, d);
    if (A().st.mode === 'edit') { var nb = h('button', 'dchip srelnew', 'New relationship…', w); nb.onclick = function () { DO.relnew({}); }; }
    var ul = h('ul', 'srels', null, w);
    rels.filter(function (r) { return r.left === d || r.right === d; }).forEach(function (r) { var li = h('li', 'srelitem', title(r.left) + ' ↔ ' + title(r.right) + ' · ' + r.keys.split(';').join(', ') + ' · ' + r.cardinality, ul); li.tabIndex = 0; li.dataset.rel = r.id; li.addEventListener('contextmenu', function (e) { e.preventDefault(); open(r, e.clientX, e.clientY); }); li.addEventListener('keydown', function (e) { if (e.key === 'Enter') { var b = li.getBoundingClientRect(); open(r, b.left, b.bottom); } }); });
  }

  function attach(api, ui) { UI = ui; Object.assign(api.DO, DO); Object.assign(api.WHEN, WHEN); }
  window.SUITE_SEM = { saved: function () { return semOf(cust()); }, resolve: function (ds, n) { try { return resOf(semOf(cust()))(ds, n); } catch (e) { return RES(ds, n); } }, shown: shown, stored: stored, prepare: prepare, attach: attach, setsOn: setsOn, fill: fill, typeOf: typeOf, groups: groups, badge: badge, panel: panel, compile: compile, parse: parse, ev: ev, model: model, put: put, drop: drop,
    calcEditor: calcEditor, lovCard: lovCard, groupCard: groupCard, setCard: setCard, binCard: binCard, paramEditor: paramEditor, hiers: hiers, nextLevel: nextLevel, nodeOf: nodeOf, fmtWith: fmtWith, cardinality: cardinality, replaceRefs: replaceRefs, usesOf: usesOf,
    st: SEM, DO: DO, WHEN: WHEN, last: function (d) { return LAST[d || dsId()]; }, base: function (d) { return BASE[d || dsId()] || S.D[d || dsId()]; } };
})();
