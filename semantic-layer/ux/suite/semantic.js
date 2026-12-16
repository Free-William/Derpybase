/* DERPYBase Studio suite — Semantic Layer Engine (rows-first, code-last).
   Reads universes.csv, joins.csv, contexts.csv, folders.csv, attributes.csv, formats.csv, functions.csv,
   predefined_filters.csv, rls_profiles.csv, table_calcs.csv from window.SUITE_ROWS.
   Powers: multi-table universes & joins (SL01/SL02), folders (SL03), dim/measure/detail types (SL04),
   hierarchies (SL05), calculated fields & formula editor (SL06), LOD & BO context calcs (SL07),
   chasm/fan/loop trap detection & contexts (SL08), default agg & number formats (SL09),
   aliases (SL11), groups (SL12), sets & combined sets (SL13), bins (SL14), parameters (SL15),
   predefined filters (SL16), full LOV/wildcard/condition/top-N filters (SL17/VW01/VW11),
   row-level security & object restrictions (SL18), replace references (SL19),
   multi-source blending (SL20), and quick table calculations (VW04). */
(function () {
  'use strict';
  var S = window.SUITE, R = S.R;
  var STORE_KEY = 'suite.sem.v1';
  var BASE_FIELDS = R.fields.map(function (f) { return Object.assign({}, f); });
  var BASE_DATA = {};
  Object.keys(S.D).forEach(function (k) { BASE_DATA[k] = S.D[k].map(function (r) { return Object.assign({}, r); }); });

  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function blankState() {
    return {
      calcs: {}, aliases: {}, groups: {}, sets: {}, bins: {},
      params: [], hierarchies: {}, folders: {}, groupBy: 'folder',
      types: {}, aggOverrides: {}, formatOverrides: {},
      predefActive: {}, customPredefs: {}, rlsProfile: 'all',
      joins: null, activeContext: {}, workspaceSources: [], blends: [],
      querySpecs: {}, quickFilters: {}, formatCfg: {}, tooltipTpl: {},
      tableOpts: {}, tableCalc: {}, sortOpts: {}, pagesField: {}
    };
  }
  function loadState() {
    try {
      var raw = localStorage.getItem(STORE_KEY);
      if (!raw) return blankState();
      return Object.assign(blankState(), JSON.parse(raw));
    } catch (e) { return blankState(); }
  }
  var ST = loadState();
  function saveState() { try { localStorage.setItem(STORE_KEY, JSON.stringify(ST)); } catch (e) {} }
  function resetState() { ST = blankState(); saveState(); Object.keys(BASE_DATA).forEach(syncDataset); }
  function exportState() { return clone(ST); }
  function importState(obj) { ST = Object.assign(blankState(), obj || {}); saveState(); Object.keys(BASE_DATA).forEach(syncDataset); }

  /* ---- Aggregation helpers ---- */
  function aggValues(vals, fn) {
    fn = (fn || 'sum').toLowerCase();
    var nums = vals.filter(function (v) { return typeof v === 'number' && !isNaN(v); });
    if (fn === 'count') return vals.filter(function (v) { return v !== '' && v != null; }).length;
    if (fn === 'countd') { var s = {}; vals.forEach(function (v) { if (v !== '' && v != null) s[String(v)] = 1; }); return Object.keys(s).length; }
    if (!nums.length) return 0;
    if (fn === 'sum') return nums.reduce(function (a, b) { return a + b; }, 0);
    if (fn === 'mean' || fn === 'avg') return nums.reduce(function (a, b) { return a + b; }, 0) / nums.length;
    if (fn === 'min') return Math.min.apply(null, nums);
    if (fn === 'max') return Math.max.apply(null, nums);
    if (fn === 'median') {
      var sr = nums.slice().sort(function (a, b) { return a - b; }), m = sr.length >> 1;
      return sr.length % 2 ? sr[m] : (sr[m - 1] + sr[m]) / 2;
    }
    return nums.reduce(function (a, b) { return a + b; }, 0);
  }

  /* ---- Number Formatting (rows/formats.csv + per-field & view overrides) ---- */
  function getFormatRow(id) {
    return (R.formats || []).filter(function (r) { return r.id === id; })[0] || { id: 'auto', prefix: '', suffix: '', decimals: 'auto', thousands: '1', scale_mult: '1' };
  }
  function fieldFormat(ds, fieldName, viewFmtOverride) {
    if (viewFmtOverride && viewFmtOverride.id && viewFmtOverride.id !== 'inherit') return viewFmtOverride;
    var ov = (ST.formatOverrides[ds] || {})[fieldName];
    if (ov) return ov;
    var f = S.fieldOf(ds, fieldName);
    if (f && f.format) return getFormatRow(f.format);
    if (f && f.unit === '%') return getFormatRow('percent_raw');
    if (f && /^\$/.test(f.unit || '')) return getFormatRow('currency');
    return getFormatRow('auto');
  }
  function formatNumber(v, fmtSpec) {
    if (typeof v !== 'number' || isNaN(v)) return v == null ? '' : String(v);
    var sp = typeof fmtSpec === 'string' ? getFormatRow(fmtSpec) : (fmtSpec || getFormatRow('auto'));
    if (!sp || sp.id === 'auto') {
      var a = Math.abs(v);
      if (a >= 1e9) return (v / 1e9).toFixed(1) + 'B';
      if (a >= 1e6) return (v / 1e6).toFixed(1) + 'M';
      if (a >= 1e4) return (v / 1e3).toFixed(0) + 'k';
      if (a >= 100) return Math.round(v).toLocaleString('en-US');
      return (Math.round(v * 100) / 100).toString();
    }
    var mult = sp.scale_mult != null && sp.scale_mult !== '' ? +sp.scale_mult : 1;
    var val = v * mult;
    var pre = sp.prefix || '', suf = sp.suffix || '';
    if (sp.id === 'compact') {
      var aa = Math.abs(val);
      if (aa >= 1e9) return pre + (val / 1e9).toFixed(1) + 'B' + suf;
      if (aa >= 1e6) return pre + (val / 1e6).toFixed(1) + 'M' + suf;
      if (aa >= 1e3) return pre + (val / 1e3).toFixed(1) + 'k' + suf;
      return pre + val.toFixed(1) + suf;
    }
    if (sp.id === 'scientific') return pre + val.toExponential(sp.decimals != null ? +sp.decimals : 2) + suf;
    var dec = sp.decimals === 'auto' || sp.decimals == null || sp.decimals === '' ? (Math.abs(val) >= 100 ? 0 : 2) : +sp.decimals;
    var s = Number(val).toFixed(dec);
    if (String(sp.thousands) === '1' || sp.thousands === true) {
      var parts = s.split('.');
      parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
      s = parts.join('.');
    }
    return pre + s + suf;
  }

  /* ---- Aliases (SL11) ---- */
  function aliasOf(ds, fieldName, rawVal) {
    var m = ((ST.aliases[ds] || {})[fieldName] || {});
    var k = String(rawVal);
    return Object.prototype.hasOwnProperty.call(m, k) && m[k] !== '' ? m[k] : rawVal;
  }
  function setAlias(ds, fieldName, rawVal, displayVal) {
    ST.aliases[ds] = ST.aliases[ds] || {};
    ST.aliases[ds][fieldName] = ST.aliases[ds][fieldName] || {};
    if (displayVal == null || displayVal === '' || displayVal === String(rawVal)) delete ST.aliases[ds][fieldName][String(rawVal)];
    else ST.aliases[ds][fieldName][String(rawVal)] = String(displayVal);
    saveState();
  }
  function getAliases(ds, fieldName) { return Object.assign({}, (ST.aliases[ds] || {})[fieldName] || {}); }

  /* ---- Safe Formula + LOD + BO Context Parser & Evaluator (SL06, SL07) ---- */
  function tokenize(src) {
    var i = 0, n = src.length, out = [];
    while (i < n) {
      var ch = src[i];
      if (/\s/.test(ch)) { i++; continue; }
      if (ch === '[') {
        var j = src.indexOf(']', i + 1);
        if (j < 0) throw new Error('Unclosed [field] bracket at position ' + i);
        out.push({ t: 'ref', v: src.slice(i + 1, j).trim() }); i = j + 1; continue;
      }
      if (ch === "'" || ch === '"') {
        var q = ch, s = ''; i++;
        while (i < n && src[i] !== q) { if (src[i] === '\\' && i + 1 < n) { s += src[i + 1]; i += 2; } else { s += src[i++]; } }
        if (i >= n) throw new Error('Unclosed string literal');
        out.push({ t: 'str', v: s }); i++; continue;
      }
      if (/[0-9]/.test(ch) || (ch === '.' && /[0-9]/.test(src[i + 1] || ''))) {
        var m = src.slice(i).match(/^[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?/);
        out.push({ t: 'num', v: parseFloat(m[0]) }); i += m[0].length; continue;
      }
      if (ch === '@' && /^@Prompt\b/i.test(src.slice(i))) {
        out.push({ t: 'id', v: 'PROMPT' }); i += 7; continue;
      }
      if (/[A-Za-z_]/.test(ch)) {
        var im = src.slice(i).match(/^[A-Za-z_][A-Za-z0-9_]*/);
        out.push({ t: 'id', v: im[0] }); i += im[0].length; continue;
      }
      var two = src.slice(i, i + 2);
      if (['>=', '<=', '!=', '<>', '==', '&&', '||'].indexOf(two) >= 0) {
        out.push({ t: 'op', v: two === '<>' ? '!=' : two === '==' ? '=' : two }); i += 2; continue;
      }
      if ('+-*/%^=<>!(),:{}:'.indexOf(ch) >= 0) { out.push({ t: 'op', v: ch }); i++; continue; }
      throw new Error('Unexpected character "' + ch + '" at position ' + i);
    }
    return out;
  }

  function parseFormula(src) {
    var toks = tokenize(String(src || '').trim()), pos = 0;
    if (!toks.length) throw new Error('Formula is empty');
    function peek() { return toks[pos]; }
    function eat(v) { var t = toks[pos]; if (!t || (v && t.v !== v)) throw new Error('Expected "' + v + '"'); pos++; return t; }
    function match(v) { if (peek() && peek().v === v) { pos++; return true; } return false; }
    function matchId(w) { if (peek() && peek().t === 'id' && peek().v.toUpperCase() === w) { pos++; return true; } return false; }

    function expr() { return parseOr(); }
    function parseOr() {
      var l = parseAnd();
      while (peek() && (peek().v === '||' || (peek().t === 'id' && peek().v.toUpperCase() === 'OR'))) { pos++; l = { k: 'bin', op: 'OR', l: l, r: parseAnd() }; }
      return l;
    }
    function parseAnd() {
      var l = parseCmp();
      while (peek() && (peek().v === '&&' || (peek().t === 'id' && peek().v.toUpperCase() === 'AND'))) { pos++; l = { k: 'bin', op: 'AND', l: l, r: parseCmp() }; }
      return l;
    }
    function parseCmp() {
      var l = parseAdd();
      while (peek() && ['=', '!=', '<', '<=', '>', '>='].indexOf(peek().v) >= 0) { var op = pos++, v = toks[op].v; l = { k: 'bin', op: v, l: l, r: parseAdd() }; }
      return l;
    }
    function parseAdd() {
      var l = parseMul();
      while (peek() && (peek().v === '+' || peek().v === '-')) { var op = toks[pos++].v; l = { k: 'bin', op: op, l: l, r: parseMul() }; }
      return l;
    }
    function parseMul() {
      var l = parseUnary();
      while (peek() && (peek().v === '*' || peek().v === '/' || peek().v === '%')) { var op = toks[pos++].v; l = { k: 'bin', op: op, l: l, r: parseUnary() }; }
      return l;
    }
    function parseUnary() {
      if (match('-')) return { k: 'un', op: '-', a: parseUnary() };
      if (match('+') ) return parseUnary();
      if (match('!') || matchId('NOT')) return { k: 'un', op: 'NOT', a: parseUnary() };
      return parsePrimary();
    }
    function parsePrimary() {
      var t = peek();
      if (!t) throw new Error('Unexpected end of formula');
      // Tableau LOD: { FIXED [d1], [d2] : AGG(expr) }
      if (t.v === '{') {
        pos++;
        var modeTok = peek();
        if (!modeTok || modeTok.t !== 'id' || ['FIXED', 'INCLUDE', 'EXCLUDE'].indexOf(modeTok.v.toUpperCase()) < 0)
          throw new Error('LOD expression must start with FIXED, INCLUDE or EXCLUDE');
        var mode = modeTok.v.toUpperCase(); pos++;
        var dims = [];
        while (peek() && peek().v !== ':') {
          if (peek().t === 'ref') dims.push(toks[pos++].v);
          else if (peek().t === 'id') dims.push(toks[pos++].v);
          else throw new Error('Expected dimension name inside LOD before ":"');
          match(',');
        }
        eat(':');
        var body = expr();
        eat('}');
        return { k: 'lod', mode: mode, dims: dims, body: body };
      }
      if (t.v === '(') { pos++; var e = expr(); eat(')'); return e; }
      if (t.t === 'num') { pos++; return { k: 'num', v: t.v }; }
      if (t.t === 'str') { pos++; return { k: 'str', v: t.v }; }
      if (t.t === 'ref') { pos++; return { k: 'ref', v: t.v }; }
      if (t.t === 'id') {
        var name = t.v.toUpperCase(); pos++;
        if (name === 'TRUE') return { k: 'num', v: 1 };
        if (name === 'FALSE') return { k: 'num', v: 0 };
        if (name === 'NULL') return { k: 'null' };
        if (match('(')) {
          var args = [];
          if (!match(')')) { do { args.push(expr()); } while (match(',')); eat(')'); }
          var node = { k: 'call', fn: name, args: args };
          // Business Objects context suffix: AGG(x) IN ([d]) / FORALL ([d]) / FOREACH ([d])
          if (peek() && peek().t === 'id' && ['IN', 'FORALL', 'FOREACH'].indexOf(peek().v.toUpperCase()) >= 0) {
            var boMode = toks[pos++].v.toUpperCase();
            eat('(');
            var bdims = [];
            if (!match(')')) {
              do {
                if (peek() && (peek().t === 'ref' || peek().t === 'id')) bdims.push(toks[pos++].v);
                else throw new Error('Expected dimension inside ' + boMode + '(...)');
              } while (match(','));
              eat(')');
            }
            return { k: 'lod', mode: boMode === 'IN' ? 'FIXED' : boMode === 'FORALL' ? 'EXCLUDE' : 'INCLUDE', dims: bdims, body: node };
          }
          return node;
        }
        return { k: 'ref', v: t.v };
      }
      throw new Error('Unexpected token "' + t.v + '"');
    }
    var ast = expr();
    if (pos < toks.length) throw new Error('Unexpected trailing token "' + toks[pos].v + '"');
    return ast;
  }

  function resolveRefName(ds, ref) {
    var fs = S.fieldsOf(ds), lo = String(ref).toLowerCase();
    for (var i = 0; i < fs.length; i++) if (fs[i].field.toLowerCase() === lo) return { kind: 'field', field: fs[i].field };
    for (var j = 0; j < fs.length; j++) if ((fs[j].label || '').toLowerCase() === lo) return { kind: 'field', field: fs[j].field };
    for (var p = 0; p < ST.params.length; p++) if (ST.params[p].name.toLowerCase() === lo || ST.params[p].id.toLowerCase() === lo) return { kind: 'param', param: ST.params[p] };
    return null;
  }

  function evalAstOnRows(ast, ds, rows, viewDims) {
    var AGGS = { SUM: 'sum', AVG: 'mean', MEAN: 'mean', MIN: 'min', MAX: 'max', MEDIAN: 'median', COUNT: 'count', COUNTD: 'countd' };
    var lodCache = new Map();

    function evalScalar(node, row, idx) {
      if (!node) return null;
      if (node.k === 'num' || node.k === 'str') return node.v;
      if (node.k === 'null') return null;
      if (node.k === 'ref') {
        var r = resolveRefName(ds, node.v);
        if (!r) return row[node.v];
        if (r.kind === 'param') return r.param.type === 'number' ? Number(r.param.value) : r.param.value;
        return row[r.field];
      }
      if (node.k === 'un') {
        var a = evalScalar(node.a, row, idx);
        return node.op === '-' ? -Number(a) : (!a ? 1 : 0);
      }
      if (node.k === 'bin') {
        var l = evalScalar(node.l, row, idx), r2 = evalScalar(node.r, row, idx);
        if (node.op === '+') return (typeof l === 'string' || typeof r2 === 'string') ? String(l) + String(r2) : Number(l) + Number(r2);
        if (node.op === '-') return Number(l) - Number(r2);
        if (node.op === '*') return Number(l) * Number(r2);
        if (node.op === '/') return Number(r2) === 0 ? 0 : Number(l) / Number(r2);
        if (node.op === '%') return Number(r2) === 0 ? 0 : Number(l) % Number(r2);
        if (node.op === '=') return String(l) === String(r2) ? 1 : 0;
        if (node.op === '!=') return String(l) !== String(r2) ? 1 : 0;
        if (node.op === '<') return Number(l) < Number(r2) ? 1 : 0;
        if (node.op === '<=') return Number(l) <= Number(r2) ? 1 : 0;
        if (node.op === '>') return Number(l) > Number(r2) ? 1 : 0;
        if (node.op === '>=') return Number(l) >= Number(r2) ? 1 : 0;
        if (node.op === 'AND') return (l && r2) ? 1 : 0;
        if (node.op === 'OR') return (l || r2) ? 1 : 0;
      }
      if (node.k === 'lod') {
        var map = lodCache.get(node);
        if (!map) {
          map = computeLod(node);
          lodCache.set(node, map);
        }
        var gkey = map.keyFn(row);
        return map.values[gkey];
      }
      if (node.k === 'call') {
        var fn = node.fn, args = node.args;
        if (fn === 'PROMPT') {
          var pn = evalScalar(args[0], row, idx);
          var pr = resolveRefName(ds, pn);
          return pr && pr.kind === 'param' ? (pr.param.type === 'number' ? Number(pr.param.value) : pr.param.value) : '';
        }
        if (fn === 'IF') return evalScalar(args[0], row, idx) ? evalScalar(args[1], row, idx) : evalScalar(args[2], row, idx);
        if (fn === 'ABS') return Math.abs(Number(evalScalar(args[0], row, idx)));
        if (fn === 'ROUND') { var d = args[1] ? Number(evalScalar(args[1], row, idx)) : 0, p = Math.pow(10, d); return Math.round(Number(evalScalar(args[0], row, idx)) * p) / p; }
        if (fn === 'LOG') return Math.log10(Math.max(1e-9, Number(evalScalar(args[0], row, idx))));
        if (fn === 'SQRT') return Math.sqrt(Math.max(0, Number(evalScalar(args[0], row, idx))));
        if (fn === 'COALESCE') { for (var ci = 0; ci < args.length; ci++) { var cv = evalScalar(args[ci], row, idx); if (cv !== null && cv !== undefined && cv !== '' && !(typeof cv === 'number' && isNaN(cv))) return cv; } return 0; }
        if (fn === 'UPPER') return String(evalScalar(args[0], row, idx) || '').toUpperCase();
        if (fn === 'LOWER') return String(evalScalar(args[0], row, idx) || '').toLowerCase();
        if (fn === 'LEFT') return String(evalScalar(args[0], row, idx) || '').slice(0, Number(evalScalar(args[1], row, idx)));
        if (fn === 'RIGHT') { var st_ = String(evalScalar(args[0], row, idx) || ''), ln = Number(evalScalar(args[1], row, idx)); return st_.slice(Math.max(0, st_.length - ln)); }
        if (fn === 'CONCAT') return args.map(function (a2) { return String(evalScalar(a2, row, idx) == null ? '' : evalScalar(a2, row, idx)); }).join('');
        if (fn === 'RANK') {
          var rkMap = lodCache.get(node);
          if (!rkMap) {
            var vs = rows.map(function (r3, i3) { return { i: i3, v: Number(evalScalar(args[0], r3, i3)) || 0 }; }).sort(function (a3, b3) { return b3.v - a3.v; });
            rkMap = new Array(rows.length);
            vs.forEach(function (x, rki) { rkMap[x.i] = rki + 1; });
            lodCache.set(node, rkMap);
          }
          return rkMap[idx];
        }
        if (fn === 'RUNNING_SUM') {
          var rsMap = lodCache.get(node);
          if (!rsMap) { var acc = 0; rsMap = rows.map(function (r3, i3) { acc += Number(evalScalar(args[0], r3, i3)) || 0; return acc; }); lodCache.set(node, rsMap); }
          return rsMap[idx];
        }
        if (fn === 'PCT_OF_TOTAL') {
          var ptMap = lodCache.get(node);
          if (!ptMap) { var raw = rows.map(function (r3, i3) { return Number(evalScalar(args[0], r3, i3)) || 0; }), tot = raw.reduce(function (a3, b3) { return a3 + b3; }, 0) || 1; ptMap = raw.map(function (x) { return 100 * x / tot; }); lodCache.set(node, ptMap); }
          return ptMap[idx];
        }
        if (AGGS[fn]) {
          // Bare aggregate outside LOD computes over all rows in current scope
          var agMap = lodCache.get(node);
          if (agMap === undefined) {
            var vals = rows.map(function (r3, i3) { return evalScalar(args[0], r3, i3); });
            agMap = aggValues(vals, AGGS[fn]);
            lodCache.set(node, agMap);
          }
          return agMap;
        }
        throw new Error('Unknown function: ' + fn);
      }
      return null;
    }

    function computeLod(lodNode) {
      var dimFields = lodNode.dims.map(function (d) { var r = resolveRefName(ds, d); return r && r.kind === 'field' ? r.field : d; });
      var vdims = (viewDims || []).slice();
      var groupDims;
      if (lodNode.mode === 'FIXED') groupDims = dimFields;
      else if (lodNode.mode === 'INCLUDE') groupDims = vdims.concat(dimFields.filter(function (d) { return vdims.indexOf(d) < 0; }));
      else groupDims = vdims.filter(function (d) { return dimFields.indexOf(d) < 0; });

      var keyFn = function (r) { return groupDims.length ? groupDims.map(function (d) { return String(r[d]); }).join('\u0001') : '__ALL__'; };
      var buckets = {};
      rows.forEach(function (r, idx) {
        var k = keyFn(r);
        if (!buckets[k]) buckets[k] = [];
        buckets[k].push({ row: r, idx: idx });
      });
      var body = lodNode.body;
      var aggName = (body.k === 'call' && AGGS[body.fn]) ? AGGS[body.fn] : 'mean';
      var innerAst = (body.k === 'call' && AGGS[body.fn]) ? body.args[0] : body;
      var values = {};
      Object.keys(buckets).forEach(function (k) {
        var vs = buckets[k].map(function (it) { return evalScalar(innerAst, it.row, it.idx); });
        values[k] = aggValues(vs, aggName);
      });
      return { keyFn: keyFn, values: values };
    }

    return rows.map(function (r, idx) { return evalScalar(ast, r, idx); });
  }

  function validateFormula(ds, formulaStr) {
    try {
      var ast = parseFormula(formulaStr);
      var sample = (S.D[ds] || []).slice(0, 40);
      var out = sample.length ? evalAstOnRows(ast, ds, sample, []) : [];
      var isNum = out.length && out.every(function (v) { return typeof v === 'number' && !isNaN(v); });
      return { ok: true, preview: out[0], inferredKind: isNum ? 'measure' : 'dim', ast: ast };
    } catch (e) {
      return { ok: false, error: e.message || String(e) };
    }
  }

  /* ---- Calculated fields (SL06, SL07), Groups (SL12), Sets (SL13), Bins (SL14), Blends (SL20) ---- */
  function slug(s) { return String(s || 'field').toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '') || 'f_' + Date.now(); }

  function addCalc(ds, spec) {
    var v = validateFormula(ds, spec.formula);
    if (!v.ok) throw new Error(v.error);
    ST.calcs[ds] = ST.calcs[ds] || [];
    var id = spec.id || ('calc_' + slug(spec.label));
    var rec = { id: id, field: id, label: spec.label || 'Calculated field', kind: spec.kind || v.inferredKind || 'measure', formula: spec.formula, agg: spec.agg || 'mean', format: spec.format || 'auto', about: 'Formula: ' + spec.formula };
    ST.calcs[ds] = ST.calcs[ds].filter(function (c) { return c.id !== id; }).concat([rec]);
    saveState(); syncDataset(ds); return rec;
  }
  function removeCalc(ds, id) {
    ST.calcs[ds] = (ST.calcs[ds] || []).filter(function (c) { return c.id !== id; });
    saveState(); syncDataset(ds);
  }

  function addGroup(ds, spec) {
    ST.groups[ds] = ST.groups[ds] || [];
    var id = spec.id || ('grp_' + slug(spec.label || (spec.baseField + '_group')));
    var rec = { id: id, field: id, baseField: spec.baseField, label: spec.label || (spec.baseField + ' (group)'), map: spec.map || {}, otherLabel: spec.otherLabel || '' };
    ST.groups[ds] = ST.groups[ds].filter(function (g) { return g.id !== id; }).concat([rec]);
    saveState(); syncDataset(ds); return rec;
  }

  function addSet(ds, spec) {
    ST.sets[ds] = ST.sets[ds] || [];
    var id = spec.id || ('set_' + slug(spec.label || (spec.baseField + '_set')));
    var rec = Object.assign({ id: id, field: id, mode: 'list', label: spec.label || (spec.baseField + ' Set') }, spec, { id: id, field: id });
    ST.sets[ds] = ST.sets[ds].filter(function (s) { return s.id !== id; }).concat([rec]);
    saveState(); syncDataset(ds); return rec;
  }

  function addBin(ds, spec) {
    ST.bins[ds] = ST.bins[ds] || [];
    var size = Math.max(1e-9, Number(spec.size) || 10);
    var id = spec.id || ('bin_' + slug(spec.label || (spec.baseField + '_bin')));
    var rec = { id: id, field: id, baseField: spec.baseField, label: spec.label || (spec.baseField + ' (bin)'), size: size, param: spec.param || '' };
    ST.bins[ds] = ST.bins[ds].filter(function (b) { return b.id !== id; }).concat([rec]);
    saveState(); syncDataset(ds); return rec;
  }

  function upsertParam(spec) {
    var id = spec.id || ('param_' + slug(spec.name));
    var rec = {
      id: id, name: spec.name || 'Parameter', type: spec.type || 'number',
      value: spec.type === 'number' ? Number(spec.value) : String(spec.value == null ? '' : spec.value),
      min: spec.min != null ? Number(spec.min) : 0, max: spec.max != null ? Number(spec.max) : 100,
      step: spec.step != null ? Number(spec.step) : 1, choices: spec.choices || [], shown: spec.shown !== false
    };
    ST.params = ST.params.filter(function (p) { return p.id !== id; }).concat([rec]);
    saveState();
    Object.keys(BASE_DATA).forEach(syncDataset);
    return rec;
  }
  function setParamValue(id, val) {
    var p = ST.params.filter(function (x) { return x.id === id || x.name === id; })[0];
    if (!p) return null;
    p.value = p.type === 'number' ? Number(val) : String(val);
    saveState();
    Object.keys(BASE_DATA).forEach(syncDataset);
    return p;
  }

  function addHierarchy(ds, name, levels) {
    ST.hierarchies[ds] = ST.hierarchies[ds] || [];
    var id = 'hier_' + slug(name);
    var rec = { id: id, name: name, levels: levels.slice() };
    ST.hierarchies[ds] = ST.hierarchies[ds].filter(function (h) { return h.id !== id; }).concat([rec]);
    saveState(); return rec;
  }
  function hierarchiesOf(ds) {
    var out = [];
    // Include row-defined drill chains as default hierarchies
    var dr = (R.drill || []).filter(function (r) { return r.dataset === ds; });
    var byH = {};
    dr.forEach(function (r) {
      byH[r.hierarchy] = byH[r.hierarchy] || [];
      if (byH[r.hierarchy].indexOf(r.from_field) < 0) byH[r.hierarchy].push(r.from_field);
      if (byH[r.hierarchy].indexOf(r.to_field) < 0) byH[r.hierarchy].push(r.to_field);
    });
    Object.keys(byH).forEach(function (k) { out.push({ id: 'row_' + slug(k), name: k, levels: byH[k], fromRows: true }); });
    (ST.hierarchies[ds] || []).forEach(function (h) { out.push(h); });
    return out;
  }

  /* ---- Folders (SL03) & Types/Attributes (SL04) ---- */
  function folderOf(ds, fieldName) {
    var ov = (ST.folders[ds] || {})[fieldName];
    if (ov !== undefined) return ov;
    var r = (R.folders || []).filter(function (x) { return x.dataset === ds && x.field === fieldName; })[0];
    return r ? r.folder : '';
  }
  function setFolder(ds, fieldName, folderName) {
    ST.folders[ds] = ST.folders[ds] || {};
    ST.folders[ds][fieldName] = folderName || '';
    saveState();
  }
  function attrParentOf(ds, fieldName) {
    var ov = (ST.types[ds] || {})[fieldName];
    if (ov) return ov.kind === 'detail' ? (ov.parentDim || '') : '';
    var r = (R.attributes || []).filter(function (x) { return x.dataset === ds && x.field === fieldName; })[0];
    return r ? r.parent_dim : '';
  }
  function effectiveRole(ds, f) {
    var ov = (ST.types[ds] || {})[f.field];
    if (ov) return ov.kind;
    if (attrParentOf(ds, f.field)) return 'detail';
    if (f.kind === 'measure' || f.kind === 'geo') return 'measure';
    return 'dim';
  }
  function setFieldRole(ds, fieldName, role, parentDim) {
    ST.types[ds] = ST.types[ds] || {};
    ST.types[ds][fieldName] = { kind: role, parentDim: parentDim || '' };
    saveState(); syncDataset(ds);
  }
  function setDefaultAgg(ds, fieldName, aggName) {
    ST.aggOverrides[ds] = ST.aggOverrides[ds] || {};
    ST.aggOverrides[ds][fieldName] = aggName;
    saveState(); syncDataset(ds);
  }
  function setDefaultFormat(ds, fieldName, fmtObj) {
    ST.formatOverrides[ds] = ST.formatOverrides[ds] || {};
    ST.formatOverrides[ds][fieldName] = typeof fmtObj === 'string' ? getFormatRow(fmtObj) : fmtObj;
    saveState();
  }

  /* ---- Multi-Source Data Blending (SL20) ---- */
  function ensureWorkspaceSource(ds) {
    if (ST.workspaceSources.indexOf(ds) < 0) { ST.workspaceSources.push(ds); saveState(); }
  }
  function addBlend(primary, primaryKey, secondary, secondaryKey, secField) {
    ensureWorkspaceSource(primary); ensureWorkspaceSource(secondary);
    var rec = ST.blends.filter(function (b) { return b.primary === primary && b.secondary === secondary; })[0];
    if (!rec) {
      rec = { primary: primary, primaryKey: primaryKey, secondary: secondary, secondaryKey: secondaryKey, active: true, fields: [] };
      ST.blends.push(rec);
    } else {
      rec.primaryKey = primaryKey; rec.secondaryKey = secondaryKey; rec.active = true;
    }
    if (secField && rec.fields.indexOf(secField) < 0) rec.fields.push(secField);
    saveState(); syncDataset(primary); return rec;
  }

  /* ---- Materialize derived columns (groups, bins, sets, calcs, blends) into S.D[ds] and R.fields ---- */
  function evalSetMembership(ds, rows, sSpec, resolvedSets) {
    if (sSpec.mode === 'list') {
      var allow = {}; (sSpec.values || []).forEach(function (v) { allow[String(v)] = 1; });
      return rows.map(function (r) { return allow[String(r[sSpec.baseField])] ? 'In' : 'Out'; });
    }
    if (sSpec.mode === 'cond') {
      var ast = parseFormula(sSpec.cond);
      var out = evalAstOnRows(ast, ds, rows, [sSpec.baseField]);
      return out.map(function (v) { return v ? 'In' : 'Out'; });
    }
    if (sSpec.mode === 'top') {
      var g = {}, m = sSpec.topMeasure, aggFn = sSpec.topAgg || 'sum';
      rows.forEach(function (r) { var k = String(r[sSpec.baseField]); (g[k] = g[k] || []).push(r[m]); });
      var scored = Object.keys(g).map(function (k) { return [k, aggValues(g[k], aggFn)]; });
      scored.sort(function (a, b) { return sSpec.topDir === 'bottom' ? a[1] - b[1] : b[1] - a[1]; });
      var n = sSpec.param ? Number((ST.params.filter(function (p) { return p.id === sSpec.param || p.name === sSpec.param; })[0] || {}).value || sSpec.topN || 5) : Number(sSpec.topN || 5);
      var topKeys = {}; scored.slice(0, Math.max(1, n)).forEach(function (x) { topKeys[x[0]] = 1; });
      return rows.map(function (r) { return topKeys[String(r[sSpec.baseField])] ? 'In' : 'Out'; });
    }
    if (sSpec.mode === 'combined') {
      var L = resolvedSets[sSpec.left] || rows.map(function () { return 'Out'; });
      var Rg = resolvedSets[sSpec.right] || rows.map(function () { return 'Out'; });
      return rows.map(function (_, i) {
        var a = L[i] === 'In', b = Rg[i] === 'In', ok = false;
        if (sSpec.op === 'UNION') ok = a || b;
        else if (sSpec.op === 'INTERSECT') ok = a && b;
        else if (sSpec.op === 'LEFT_EXCEPT') ok = a && !b;
        else if (sSpec.op === 'RIGHT_EXCEPT') ok = b && !a;
        return ok ? 'In' : 'Out';
      });
    }
    return rows.map(function () { return 'Out'; });
  }

  function syncDataset(ds) {
    if (!BASE_DATA[ds]) return;
    var rows = BASE_DATA[ds].map(function (r) { return Object.assign({}, r); });
    // Restore base fields for ds with type/agg overrides
    var baseF = BASE_FIELDS.filter(function (f) { return f.dataset === ds; }).map(function (f) {
      var copy = Object.assign({}, f);
      var tOv = (ST.types[ds] || {})[f.field];
      if (tOv) {
        if (tOv.kind === 'measure') { copy.kind = 'measure'; copy.agg = copy.agg || 'sum'; }
        else if (tOv.kind === 'dim') copy.kind = 'dim';
        copy.semRole = tOv.kind; copy.parentDim = tOv.parentDim || '';
      } else {
        copy.semRole = effectiveRole(ds, copy);
        copy.parentDim = attrParentOf(ds, copy.field);
      }
      var aOv = (ST.aggOverrides[ds] || {})[f.field];
      if (aOv) copy.agg = aOv;
      return copy;
    });
    var extraF = [];

    // 1. Groups (SL12)
    (ST.groups[ds] || []).forEach(function (g) {
      rows.forEach(function (r) {
        var raw = String(r[g.baseField]);
        r[g.field] = Object.prototype.hasOwnProperty.call(g.map, raw) ? g.map[raw] : (g.otherLabel || raw);
      });
      extraF.push({ dataset: ds, field: g.field, kind: 'dim', semRole: 'dim', derivedKind: 'group', label: g.label, unit: '', about: 'Group of ' + g.baseField, source_field: g.baseField + ' (group)', synthetic: '0', agg: '' });
    });

    // 2. Bins (SL14)
    (ST.bins[ds] || []).forEach(function (b) {
      var sz = b.size;
      if (b.param) { var pr = ST.params.filter(function (p) { return p.id === b.param || p.name === b.param; })[0]; if (pr && Number(pr.value) > 0) sz = Number(pr.value); }
      rows.forEach(function (r) {
        var v = Number(r[b.baseField]);
        if (isNaN(v)) { r[b.field] = 'Other'; return; }
        var lo = Math.floor(v / sz) * sz, hi = lo + sz;
        r[b.field] = (Math.round(lo * 100) / 100) + '–' + (Math.round(hi * 100) / 100);
      });
      extraF.push({ dataset: ds, field: b.field, kind: 'dim', semRole: 'dim', derivedKind: 'bin', label: b.label, unit: '', about: 'Equal-width bins (size ' + sz + ') of ' + b.baseField, source_field: b.baseField + ' (bin ' + sz + ')', synthetic: '0', agg: '' });
    });

    // 3. Sets & Combined Sets (SL13)
    var resolvedSets = {};
    (ST.sets[ds] || []).filter(function (s) { return s.mode !== 'combined'; }).forEach(function (s) {
      var vals = evalSetMembership(ds, rows, s, resolvedSets);
      resolvedSets[s.id] = vals;
      rows.forEach(function (r, i) { r[s.field] = vals[i]; });
      extraF.push({ dataset: ds, field: s.field, kind: 'dim', semRole: 'dim', derivedKind: 'set', label: s.label, unit: '', about: 'Set (' + s.mode + ') on ' + s.baseField, source_field: s.baseField + ' (set)', synthetic: '0', agg: '' });
    });
    (ST.sets[ds] || []).filter(function (s) { return s.mode === 'combined'; }).forEach(function (s) {
      var vals = evalSetMembership(ds, rows, s, resolvedSets);
      resolvedSets[s.id] = vals;
      rows.forEach(function (r, i) { r[s.field] = vals[i]; });
      extraF.push({ dataset: ds, field: s.field, kind: 'dim', semRole: 'dim', derivedKind: 'set', label: s.label, unit: '', about: 'Combined set (' + s.op + ': ' + s.left + ', ' + s.right + ')', source_field: 'combined set', synthetic: '0', agg: '' });
    });

    // 4. Blended fields from secondary data sources (SL20)
    (ST.blends || []).filter(function (b) { return b.primary === ds && b.active && BASE_DATA[b.secondary]; }).forEach(function (b) {
      var secRows = BASE_DATA[b.secondary];
      // Check if both datasets have a year column for tighter time-aware blending
      var hasYear = rows[0] && rows[0].year !== undefined && secRows[0] && secRows[0].year !== undefined;
      b.fields.forEach(function (sf) {
        var sfMeta = BASE_FIELDS.filter(function (f) { return f.dataset === b.secondary && f.field === sf; })[0];
        if (!sfMeta) return;
        var aggFn = sfMeta.agg || 'mean';
        var byKey = {};
        secRows.forEach(function (r) {
          var k = String(r[b.secondaryKey]).toLowerCase() + (hasYear ? '|' + String(r.year) : '');
          (byKey[k] = byKey[k] || []).push(r[sf]);
          var kNoYr = String(r[b.secondaryKey]).toLowerCase();
          (byKey[kNoYr] = byKey[kNoYr] || []).push(r[sf]);
        });
        var colId = 'blend_' + slug(b.secondary) + '_' + sf;
        rows.forEach(function (r) {
          var k = String(r[b.primaryKey]).toLowerCase() + (hasYear ? '|' + String(r.year) : '');
          var arr = byKey[k] || byKey[String(r[b.primaryKey]).toLowerCase()];
          r[colId] = arr ? aggValues(arr, aggFn) : 0;
        });
        extraF.push({ dataset: ds, field: colId, kind: sfMeta.kind || 'measure', semRole: sfMeta.kind === 'measure' ? 'measure' : 'dim', derivedKind: 'blend', label: sfMeta.label + ' [' + b.secondary + ']', unit: sfMeta.unit || '', about: 'Blended from ' + b.secondary + ' via ' + b.primaryKey + ' = ' + b.secondaryKey, source_field: b.secondary + '.' + sf, synthetic: sfMeta.synthetic || '0', agg: aggFn });
      });
    });

    // Update R.fields & S.D before evaluating calcs so calcs can see groups/sets/bins/blends
    R.fields = R.fields.filter(function (f) { return f.dataset !== ds; }).concat(baseF, extraF);
    S.D[ds] = rows;

    // 5. Calculated fields & LODs (SL06, SL07)
    (ST.calcs[ds] || []).forEach(function (c) {
      try {
        var ast = parseFormula(c.formula);
        var vals = evalAstOnRows(ast, ds, rows, []);
        rows.forEach(function (r, i) { r[c.field] = vals[i]; });
      } catch (e) {
        rows.forEach(function (r) { r[c.field] = 0; });
      }
      var fObj = { dataset: ds, field: c.field, kind: c.kind || 'measure', semRole: c.kind === 'measure' ? 'measure' : 'dim', derivedKind: 'calc', formula: c.formula, label: c.label, unit: '', about: 'Formula: ' + c.formula, source_field: 'calc: ' + c.formula, synthetic: '0', agg: (ST.aggOverrides[ds] || {})[c.field] || c.agg || 'mean', format: c.format || 'auto' };
      R.fields.push(fObj);
    });
  }

  /* ---- Row-Level Security & Object Restrictions (SL18) ---- */
  function activeRLS() {
    return (R.rls_profiles || []).filter(function (p) { return p.id === ST.rlsProfile; })[0] || (R.rls_profiles || [])[0] || { id: 'all', label: 'All Access', dataset: '*', row_predicate: '', hidden_fields: '' };
  }
  function setRLS(id) { ST.rlsProfile = id || 'all'; saveState(); }
  function rlsApplies(p, ds) {
    if (!p || p.id === 'all') return false;
    return p.dataset === '*' || p.dataset.split('|').indexOf(ds) >= 0;
  }
  function applyRLS(ds, rows) {
    var p = activeRLS();
    if (!rlsApplies(p, ds) || !p.row_predicate) return rows;
    if (p.row_predicate === '__no_synthetic__') return rows;
    var clauses = p.row_predicate.split('|');
    return rows.filter(function (r) {
      return clauses.some(function (cl) {
        var m = /^([a-zA-Z0-9_]+)\s*(>=|<=|!=|=|>|<)\s*(.+)$/.exec(cl.trim());
        if (!m) return true;
        var k = m[1], op = m[2], val = m[3].trim();
        if (!(k in r)) return false;
        var rv = r[k];
        if (op === '=') return String(rv) === val;
        if (op === '!=') return String(rv) !== val;
        if (op === '>') return Number(rv) > Number(val);
        if (op === '>=') return Number(rv) >= Number(val);
        if (op === '<') return Number(rv) < Number(val);
        if (op === '<=') return Number(rv) <= Number(val);
        return true;
      });
    });
  }
  function restrictedFields(ds) {
    var p = activeRLS(), out = {};
    if (!rlsApplies(p, ds) || !p.hidden_fields) return out;
    if (p.hidden_fields === '__synthetic_fields__') {
      S.fieldsOf(ds).forEach(function (f) { if (f.synthetic === '1') out[f.field] = 1; });
      return out;
    }
    p.hidden_fields.split('|').forEach(function (f) { if (f) out[f] = 1; });
    return out;
  }

  /* ---- Predefined Filters (SL16) ---- */
  function predefinedFor(ds) {
    var rows = (R.predefined_filters || []).filter(function (p) { return p.dataset === ds; });
    var custom = ST.customPredefs[ds] || [];
    return rows.concat(custom);
  }
  function togglePredefined(ds, pfId) {
    ST.predefActive[ds] = ST.predefActive[ds] || [];
    var idx = ST.predefActive[ds].indexOf(pfId);
    if (idx >= 0) ST.predefActive[ds].splice(idx, 1);
    else ST.predefActive[ds].push(pfId);
    saveState();
    return idx < 0;
  }
  function addCustomPredefined(ds, label, expr, about) {
    var v = validateFormula(ds, expr);
    if (!v.ok) throw new Error(v.error);
    ST.customPredefs[ds] = ST.customPredefs[ds] || [];
    var rec = { id: 'pf_user_' + slug(label), dataset: ds, label: label, expr: expr, about: about || ('Saved filter: ' + expr) };
    ST.customPredefs[ds] = ST.customPredefs[ds].filter(function (x) { return x.id !== rec.id; }).concat([rec]);
    saveState(); return rec;
  }

  /* ---- Advanced Filter Engine (SL17, VW01, VW02, VW11) ---- */
  function applyAllFilters(ds, rows, filters) {
    var out = applyRLS(ds, rows);
    // Apply active predefined filters (SL16)
    var pfs = predefinedFor(ds), activePfs = ST.predefActive[ds] || [];
    activePfs.forEach(function (pfId) {
      var pf = pfs.filter(function (x) { return x.id === pfId; })[0];
      if (!pf) return;
      try {
        var ast = parseFormula(pf.expr), flags = evalAstOnRows(ast, ds, out, []);
        out = out.filter(function (_, i) { return !!flags[i]; });
      } catch (e) {}
    });
    // Apply Query Panel query filters if applied (OS04)
    var qspec = ST.querySpecs[ds];
    if (qspec && qspec.applied && qspec.queryFilters && qspec.queryFilters.length) {
      out = applyFilterList(ds, out, qspec.queryFilters);
    }
    return applyFilterList(ds, out, filters || []);
  }

  function applyFilterList(ds, rows, filters) {
    var out = rows;
    (filters || []).forEach(function (f) {
      if (Array.isArray(f)) {
        if (f[0] === '!') out = out.filter(function (r) { return r[f[1]] !== f[2]; });
        else if (f[0] === 'in') out = out.filter(function (r) { return f[2].indexOf(r[f[1]]) >= 0; });
        else out = out.filter(function (r) { return r[f[0]] === f[1]; });
        return;
      }
      if (!f || !f.type) return;
      if (f.type === 'in') {
        var set = {}; (f.values || []).forEach(function (v) { set[String(v)] = 1; });
        out = out.filter(function (r) { var hit = !!set[String(r[f.field])]; return f.exclude ? !hit : hit; });
      } else if (f.type === 'wildcard') {
        var q = String(f.text || '').toLowerCase();
        out = out.filter(function (r) {
          var s = String(aliasOf(ds, f.field, r[f.field])).toLowerCase(), hit = false;
          if (f.op === 'contains') hit = s.indexOf(q) >= 0;
          else if (f.op === 'starts') hit = s.indexOf(q) === 0;
          else if (f.op === 'ends') hit = s.slice(-q.length) === q;
          else hit = s === q;
          return f.exclude ? !hit : hit;
        });
      } else if (f.type === 'range') {
        out = out.filter(function (r) {
          var v = Number(r[f.field]);
          if (isNaN(v)) return false;
          if (f.min != null && f.min !== '' && v < Number(f.min)) return false;
          if (f.max != null && f.max !== '' && v > Number(f.max)) return false;
          return true;
        });
      } else if (f.type === 'condition') {
        var groups = {};
        out.forEach(function (r) { var k = String(r[f.field]); (groups[k] = groups[k] || []).push(r[f.measure]); });
        var cmpVal = f.param ? Number((ST.params.filter(function (p) { return p.id === f.param || p.name === f.param; })[0] || {}).value || 0) : Number(f.value);
        var keep = {};
        Object.keys(groups).forEach(function (k) {
          var v = aggValues(groups[k], f.agg || 'sum'), ok = false;
          if (f.op === '>=') ok = v >= cmpVal; else if (f.op === '>') ok = v > cmpVal;
          else if (f.op === '<=') ok = v <= cmpVal; else if (f.op === '<') ok = v < cmpVal;
          else if (f.op === '=') ok = v === cmpVal; else if (f.op === '!=') ok = v !== cmpVal;
          if (ok) keep[k] = 1;
        });
        out = out.filter(function (r) { return !!keep[String(r[f.field])]; });
      } else if (f.type === 'top') {
        var nVal = f.param ? Number((ST.params.filter(function (p) { return p.id === f.param || p.name === f.param; })[0] || {}).value || f.n || 5) : Number(f.n || 5);
        var part = f.partitionBy || '';
        if (!part) {
          var g1 = {};
          out.forEach(function (r) { var k = String(r[f.field]); (g1[k] = g1[k] || []).push(r[f.measure]); });
          var arr1 = Object.keys(g1).map(function (k) { return [k, aggValues(g1[k], f.agg || 'sum')]; });
          arr1.sort(function (a, b) { return f.dir === 'bottom' ? a[1] - b[1] : b[1] - a[1]; });
          var allow1 = {}; arr1.slice(0, Math.max(1, nVal)).forEach(function (x) { allow1[x[0]] = 1; });
          out = out.filter(function (r) { return !!allow1[String(r[f.field])]; });
        } else {
          // Top / Bottom N PER GROUP (VW11)
          var byPart = {};
          out.forEach(function (r) {
            var pk = String(r[part]), k = String(r[f.field]);
            byPart[pk] = byPart[pk] || {};
            (byPart[pk][k] = byPart[pk][k] || []).push(r[f.measure]);
          });
          var allowPair = {};
          Object.keys(byPart).forEach(function (pk) {
            var arr2 = Object.keys(byPart[pk]).map(function (k) { return [k, aggValues(byPart[pk][k], f.agg || 'sum')]; });
            arr2.sort(function (a, b) { return f.dir === 'bottom' ? a[1] - b[1] : b[1] - a[1]; });
            arr2.slice(0, Math.max(1, nVal)).forEach(function (x) { allowPair[pk + '\u0001' + x[0]] = 1; });
          });
          out = out.filter(function (r) { return !!allowPair[String(r[part]) + '\u0001' + String(r[f.field])]; });
        }
      } else if (f.type === 'expr') {
        try {
          var ast2 = parseFormula(f.expr), flags2 = evalAstOnRows(ast2, ds, out, []);
          out = out.filter(function (_, i) { return !!flags2[i]; });
        } catch (e) {}
      }
    });
    return out;
  }

  /* ---- Table Calculations (VW04) ---- */
  function applyTableCalc(items, calcId) {
    if (!calcId || calcId === 'none' || !items.length) return items;
    var vs = items.map(function (it) { return Number(it.v) || 0; });
    var tot = vs.reduce(function (a, b) { return a + b; }, 0) || 1;
    var sortedDesc = vs.slice().sort(function (a, b) { return b - a; });
    var run = 0;
    return items.map(function (it, i) {
      var v = vs[i], out = v;
      if (calcId === 'pct_total') out = 100 * v / tot;
      else if (calcId === 'running_sum') { run += v; out = run; }
      else if (calcId === 'rank') out = sortedDesc.indexOf(v) + 1;
      else if (calcId === 'diff_prev') out = i === 0 ? 0 : v - vs[i - 1];
      else if (calcId === 'pct_diff') out = i === 0 || !vs[i - 1] ? 0 : 100 * (v - vs[i - 1]) / Math.abs(vs[i - 1]);
      else if (calcId === 'moving_avg') { var sl = vs.slice(Math.max(0, i - 1), i + 2); out = sl.reduce(function (a, b) { return a + b; }, 0) / sl.length; }
      return Object.assign({}, it, { rawV: v, v: out });
    });
  }

  /* ---- Universes, Joins, Cardinality Detection, Traps & Contexts (SL01, SL02, SL08) ---- */
  function getJoins(universeId) {
    var list = ST.joins || (R.joins || []).map(function (j) { return Object.assign({}, j); });
    return universeId ? list.filter(function (j) { return j.universe === universeId; }) : list;
  }
  function upsertJoin(j) {
    if (!ST.joins) ST.joins = (R.joins || []).map(function (x) { return Object.assign({}, x); });
    var id = j.id || ('j_user_' + Date.now());
    var rec = Object.assign({ id: id, join_type: 'left', ref_integrity: 'some', context: '', about: '' }, j, { id: id });
    ST.joins = ST.joins.filter(function (x) { return x.id !== id; }).concat([rec]);
    saveState(); return rec;
  }
  function detectCardinality(leftDs, leftKey, rightDs, rightKey) {
    var L = BASE_DATA[leftDs] || [], Rg = BASE_DATA[rightDs] || [];
    var lCounts = {}, rCounts = {};
    L.forEach(function (r) { var k = String(r[leftKey]); lCounts[k] = (lCounts[k] || 0) + 1; });
    Rg.forEach(function (r) { var k = String(r[rightKey]); rCounts[k] = (rCounts[k] || 0) + 1; });
    var lMax = Math.max.apply(null, [0].concat(Object.keys(lCounts).map(function (k) { return lCounts[k]; })));
    var rMax = Math.max.apply(null, [0].concat(Object.keys(rCounts).map(function (k) { return rCounts[k]; })));
    var matched = Object.keys(lCounts).filter(function (k) { return rCounts[k]; }).length;
    var card = (lMax <= 1 ? '1' : 'n') + '-' + (rMax <= 1 ? '1' : 'n');
    return { cardinality: card, leftDistinct: Object.keys(lCounts).length, rightDistinct: Object.keys(rCounts).length, matchedKeys: matched };
  }
  function detectTraps(universeId) {
    var js = getJoins(universeId), traps = [];
    // Loop detection (cycle in undirected join graph)
    var adj = {};
    js.forEach(function (j) {
      (adj[j.left_table] = adj[j.left_table] || []).push({ to: j.right_table, j: j });
      (adj[j.right_table] = adj[j.right_table] || []).push({ to: j.left_table, j: j });
    });
    var nodes = Object.keys(adj);
    if (js.length >= nodes.length && nodes.length >= 3) {
      traps.push({ type: 'loop', severity: 'high', tables: nodes, message: 'Join loop across ' + nodes.join(', ') + ' (' + js.length + ' joins on ' + nodes.length + ' tables). Pick a Business Objects Context to break the cycle.' });
    }
    js.forEach(function (j) {
      if (j.cardinality === 'n-n') {
        traps.push({ type: 'chasm', severity: 'high', tables: [j.left_table, j.right_table], joinId: j.id, message: 'Chasm / M:N trap between ' + j.left_table + ' and ' + j.right_table + ' on ' + j.left_key + '. Direct row join multiplies measures; resolve via Context or pre-aggregated merged query.' });
      }
    });
    // Fan trap: A (1-n) B (1-n) C
    js.forEach(function (j1) {
      js.forEach(function (j2) {
        if (j1.id !== j2.id && j1.right_table === j2.left_table && j1.cardinality === '1-n' && j2.cardinality === '1-n') {
          traps.push({ type: 'fan', severity: 'medium', tables: [j1.left_table, j1.right_table, j2.right_table], message: 'Fan trap along ' + j1.left_table + ' → ' + j1.right_table + ' → ' + j2.right_table + '.' });
        }
      });
    });
    return traps;
  }

  /* Build a real queryable multi-table universe dataset using either a chosen Context or safe merged-dimension split */
  function buildUniverseDataset(universeId, contextId) {
    var u = (R.universes || []).filter(function (x) { return x.id === universeId; })[0];
    if (!u) return null;
    var ctx = (R.contexts || []).filter(function (c) { return c.id === contextId && c.universe === universeId; })[0] || (R.contexts || []).filter(function (c) { return c.universe === universeId; })[0];
    ST.activeContext[universeId] = ctx ? ctx.id : '';
    saveState();
    var tables = (ctx ? ctx.tables : u.tables).split('|').filter(function (t) { return BASE_DATA[t]; });
    if (tables.length < 2) return null;
    var tA = tables[0], tB = tables[1];
    var j = getJoins(universeId).filter(function (x) { return (x.left_table === tA && x.right_table === tB) || (x.left_table === tB && x.right_table === tA); })[0];
    var kA = j ? (j.left_table === tA ? j.left_key : j.right_key) : Object.keys(BASE_DATA[tA][0])[0];
    var kB = j ? (j.left_table === tA ? j.right_key : j.left_key) : Object.keys(BASE_DATA[tB][0])[0];
    // Safe merged-dimension aggregation (prevents chasm/fan row multiplication!)
    var fA = BASE_FIELDS.filter(function (f) { return f.dataset === tA; });
    var fB = BASE_FIELDS.filter(function (f) { return f.dataset === tB; });
    var mA = fA.filter(function (f) { return f.kind === 'measure'; }), mB = fB.filter(function (f) { return f.kind === 'measure'; });
    var gA = {}, gB = {}, keys = {};
    BASE_DATA[tA].forEach(function (r) { var k = String(r[kA]); keys[k] = 1; (gA[k] = gA[k] || []).push(r); });
    BASE_DATA[tB].forEach(function (r) { var k = String(r[kB]); if (j && j.join_type === 'full') keys[k] = 1; (gB[k] = gB[k] || []).push(r); });
    var outKeys = Object.keys(keys).filter(function (k) { return !j || j.join_type !== 'inner' || (gA[k] && gB[k]); });
    var outFields = [{ field: kA, kind: 'dim', label: (fA.filter(function (x) { return x.field === kA; })[0] || { label: kA }).label, unit: '', about: 'Merged dimension (' + tA + '.' + kA + ' = ' + tB + '.' + kB + ')', source_field: tA + '.' + kA, synthetic: '0', agg: '' }];
    mA.slice(0, 3).forEach(function (m) { outFields.push({ field: 'a_' + m.field, kind: 'measure', label: m.label + ' (' + tA + ')', unit: m.unit || '', about: m.about, source_field: tA + '.' + m.field, synthetic: m.synthetic || '0', agg: m.agg || 'mean' }); });
    mB.slice(0, 3).forEach(function (m) { outFields.push({ field: 'b_' + m.field, kind: 'measure', label: m.label + ' (' + tB + ')', unit: m.unit || '', about: m.about, source_field: tB + '.' + m.field, synthetic: m.synthetic || '0', agg: m.agg || 'sum' }); });
    var outRows = outKeys.map(function (k) {
      var row = {}; row[kA] = k;
      mA.slice(0, 3).forEach(function (m) { row['a_' + m.field] = gA[k] ? aggValues(gA[k].map(function (r) { return r[m.field]; }), m.agg || 'mean') : 0; });
      mB.slice(0, 3).forEach(function (m) { row['b_' + m.field] = gB[k] ? aggValues(gB[k].map(function (r) { return r[m.field]; }), m.agg || 'sum') : 0; });
      return row;
    });
    var dsId = 'univ_' + universeId;
    S.adopt(dsId, u.title + (ctx ? ' · ' + ctx.label : ''), outFields, outRows);
    var dObj = S.byId('datasets', dsId);
    if (dObj) { dObj.hidden = ''; dObj.kind = 'mixed'; dObj.n = outRows.length; dObj.best_for = 'bar|scatter|table'; dObj.blurb = u.about + (ctx ? ' (' + ctx.why + ')' : ''); dObj.credit = 'Universe: ' + tables.join(' + '); dObj.licence = 'Inherited from member tables'; dObj.grain = 'Merged on ' + kA; }
    BASE_DATA[dsId] = outRows.map(function (r) { return Object.assign({}, r); });
    BASE_FIELDS = BASE_FIELDS.filter(function (f) { return f.dataset !== dsId; }).concat(S.fieldsOf(dsId).map(function (f) { return Object.assign({}, f); }));
    return { dsId: dsId, rows: outRows, fields: outFields, context: ctx, join: j };
  }

  /* ---- Replace References (SL19) ---- */
  function replaceReferences(ds, oldField, newField) {
    var count = 0;
    // 1. Rewrite calculated field formulas
    (ST.calcs[ds] || []).forEach(function (c) {
      var re = new RegExp('\\[' + oldField.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\]', 'g');
      if (re.test(c.formula)) { c.formula = c.formula.replace(re, '[' + newField + ']'); count++; }
    });
    // 2. Rewrite current view shelves & filters via SUITE_APP
    if (window.SUITE_APP && SUITE_APP.st.ds === ds) {
      var enc = SUITE_APP.st.enc || {};
      Object.keys(enc).forEach(function (k) {
        if (enc[k] === oldField) { enc[k] = newField; count++; }
        else if (String(enc[k]).split(',').indexOf(oldField) >= 0) {
          enc[k] = String(enc[k]).split(',').map(function (x) { return x === oldField ? newField : x; }).join(',');
          count++;
        }
      });
      (SUITE_APP.st.filters || []).forEach(function (f) {
        if (Array.isArray(f)) {
          if (f[0] === '!' || f[0] === 'in') { if (f[1] === oldField) { f[1] = newField; count++; } }
          else if (f[0] === oldField) { f[0] = newField; count++; }
        } else if (f && f.field === oldField) { f.field = newField; count++; }
      });
    }
    // 3. Rewrite sheets if workspace is loaded
    if (window.SUITE_WORK && SUITE_WORK.rewriteFieldInSheets) {
      count += SUITE_WORK.rewriteFieldInSheets(ds, oldField, newField);
    }
    saveState(); syncDataset(ds);
    return count;
  }

  // Initial sync of all datasets so persisted calcs/groups/sets/bins/blends load immediately
  Object.keys(BASE_DATA).forEach(syncDataset);

  window.SUITE_SEM = {
    st: function () { return ST; }, save: saveState, reset: resetState, exportState: exportState, importState: importState,
    aggValues: aggValues, getFormatRow: getFormatRow, fieldFormat: fieldFormat, formatNumber: formatNumber,
    aliasOf: aliasOf, setAlias: setAlias, getAliases: getAliases,
    parseFormula: parseFormula, evalAstOnRows: evalAstOnRows, validateFormula: validateFormula,
    addCalc: addCalc, removeCalc: removeCalc, addGroup: addGroup, addSet: addSet, addBin: addBin,
    upsertParam: upsertParam, setParamValue: setParamValue,
    addHierarchy: addHierarchy, hierarchiesOf: hierarchiesOf,
    folderOf: folderOf, setFolder: setFolder, attrParentOf: attrParentOf, effectiveRole: effectiveRole, setFieldRole: setFieldRole,
    setDefaultAgg: setDefaultAgg, setDefaultFormat: setDefaultFormat,
    ensureWorkspaceSource: ensureWorkspaceSource, addBlend: addBlend, syncDataset: syncDataset,
    activeRLS: activeRLS, setRLS: setRLS, applyRLS: applyRLS, restrictedFields: restrictedFields,
    predefinedFor: predefinedFor, togglePredefined: togglePredefined, addCustomPredefined: addCustomPredefined,
    applyAllFilters: applyAllFilters, applyFilterList: applyFilterList, applyTableCalc: applyTableCalc,
    getJoins: getJoins, upsertJoin: upsertJoin, detectCardinality: detectCardinality, detectTraps: detectTraps, buildUniverseDataset: buildUniverseDataset,
    replaceReferences: replaceReferences, baseData: function (ds) { return BASE_DATA[ds] || []; }
  };
})();
