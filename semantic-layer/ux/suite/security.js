/* Row-level security per user (SL18, judged round). Loaded after rows.js and before suite.js, so the rules run on the data
   before anything else in the page reads it.

   Who you are: a person from rows/users.csv, picked with Sign in as… and kept in this browser (localStorage suite.user).
   What they see: their role's rules in rows/security.csv, a formula per table ([region] = "Europe", or per person
   [region] = USER("region") with the value from their own user row), and the fields that role may not see.

   Enforced, not previewed: the rows a person may not see are removed from the page's data (SUITE_DATA) and the restricted
   columns and their field rows are dropped, before the suite builds anything. So every view, export, quick filter, search
   result, list of values, query panel count, dashboard sheet and related table works from the same reduced rows. Signing in
   as someone else reloads the page, so the removed rows are never held by the running page.

   What a browser-only tool cannot do, said plainly: this is not authentication (anyone can pick any name), and the dataset
   chunk files (data-js/*.js) still contain every row on disk, so a person who opens them directly can read them. Real
   enforcement needs a server that sends each person only their rows. A rule the code cannot read shows no rows (it fails closed). */
(function () {
  'use strict';
  var R = window.SUITE_ROWS, DATA = window.SUITE_DATA, KEY = 'suite.user';
  var users = R.users || [], rules = R.security || [];
  var stored = null; try { stored = localStorage.getItem(KEY); } catch (e) { }
  var me = users.filter(function (u) { return u.user === stored; })[0] || users[0] || { user: 'owner', name: 'Owner', role: '' };
  var attrs = Object.create(null); String(me.attrs || '').split(';').forEach(function (p) { var i = p.indexOf('='); if (i > 0) attrs[p.slice(0, i).trim()] = p.slice(i + 1).trim(); });

  /* the rule language: [field] op value, joined by AND / OR (AND binds first); value is "text", a number, USER("attr") or ("a", "b") after IN */
  function val(s) {
    s = s.trim(); var m;
    if ((m = /^"((?:[^"]|"")*)"$/.exec(s))) return m[1].replace(/""/g, '"');
    if ((m = /^USER\(\s*"([^"]+)"\s*\)$/i.exec(s))) { if (!(m[1] in attrs)) throw new Error('USER("' + m[1] + '") is not on ' + me.name + "'s user row"); return attrs[m[1]]; }
    if (/^-?\d+(\.\d+)?$/.test(s)) return +s;
    throw new Error('cannot read the value ' + s);
  }
  function atom(s) {
    var m = /^\s*\[([^\]]+)\]\s*(<>|!=|<=|>=|=|<|>|IN)\s*(.+?)\s*$/i.exec(s); if (!m) throw new Error('cannot read ' + s.trim());
    var f = m[1], op = m[2].toUpperCase(), rhs = m[3];
    if (op === 'IN') { var inner = /^\((.*)\)$/.exec(rhs); if (!inner) throw new Error('IN needs ( )'); var list = inner[1].match(/"(?:[^"]|"")*"|[^,]+/g).map(val); return function (r) { return list.indexOf(r[f]) >= 0; }; }
    var v = val(rhs);
    return function (r) { var x = r[f]; return op === '=' ? x === v : op === '<>' || op === '!=' ? x !== v : op === '<' ? x < v : op === '>' ? x > v : op === '<=' ? x <= v : x >= v; };
  }
  function compile(expr) {
    var ors = String(expr).split(/\s+OR\s+/i).map(function (o) { var ands = o.split(/\s+AND\s+/i).map(atom); return function (r) { return ands.every(function (t) { return t(r); }); }; });
    return function (r) { return ors.some(function (t) { return t(r); }); };
  }

  var report = { user: me.user, name: me.name, role: me.role || '', label: '', tables: {}, errors: [] };
  var mine = rules.filter(function (r) { return me.role && r.role === me.role; });
  report.label = (mine[0] || {}).label || (me.role ? me.role : 'every row');
  var hiddenBy = Object.create(null);
  mine.forEach(function (r) {
    var h = hiddenBy[r.dataset] = hiddenBy[r.dataset] || [];
    (r.hide || '').split('|').filter(Boolean).forEach(function (f) { if (h.indexOf(f) < 0) h.push(f); });
  });
  /* drop restricted fields up front so fits(), field lists and views never see them, even before a dataset's chunk loads */
  Object.keys(hiddenBy).forEach(function (d) {
    var hide = hiddenBy[d];
    if (hide.length) R.fields = R.fields.filter(function (f) { return !(f.dataset === d && hide.indexOf(f.field) >= 0); });
  });

  function apply(d, t) {
    if (!t || t._secApplied) return t;
    var rr = mine.filter(function (r) { return r.dataset === d; }); if (!rr.length) return t;
    var before = t.rows.length, hide = hiddenBy[d] || [], tests = [];
    rr.forEach(function (r) {
      if (r.rule) { try { tests.push(compile(r.rule)); } catch (e) { report.errors.push(d + ': ' + e.message + ' (no rows shown)'); tests.push(function () { return false; }); } }
    });
    var cols = t.cols, keepCol = cols.map(function (c) { return hide.indexOf(c) < 0; });
    var rows = t.rows.filter(function (row) { var o = {}; cols.forEach(function (c, i) { o[c] = row[i]; }); return tests.every(function (tt) { return tt(o); }); });
    t.rows = rows.map(function (row) { return row.filter(function (v, i) { return keepCol[i]; }); });   /* the page's data now holds only what this person may see */
    t.cols = cols.filter(function (c, i) { return keepCol[i]; });
    t._secApplied = true;
    R.datasets.forEach(function (x) { if (x.id === d) x.n = t.rows.length; });
    report.tables[d] = { before: before, after: t.rows.length, hidden: hide };
    return t;
  }
  Object.keys(DATA || {}).forEach(function (d) { apply(d, DATA[d]); });

  window.SUITE_SECURITY = {
    me: function () { return me; }, users: function () { return users.slice(); }, report: report, attr: function (a) { return attrs[a]; },
    apply: apply,
    signIn: function (id) { if (window.SUITE_APP && SUITE_APP.semEdit) { SUITE_APP.semEdit(); SUITE_APP.keepStacks(); }   /* R7-02: signing in is one undo step, kept over the reload */ try { if (id && id !== (users[0] || {}).user) localStorage.setItem(KEY, id); else localStorage.removeItem(KEY); } catch (e) { } location.reload(); },
    restricted: function () { return !!me.role; }
  };
})();
