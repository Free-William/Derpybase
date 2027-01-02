// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The browser's writers for bi-your-layer: the person's choices become the files Tableau and Power BI open.
//
//   YLW.tableau(xmlText, inv, approved, order)  -> {text, rep}   T1b's write-back (improve.py write_back + _rebuild_pane)
//   YLW.tmdl(files, def, inv, approved)          -> {files, rep}  P1b's write-back (pbi_improve.py _approved + edit_table)
//   YLW.tableauDashboard(twbText, dash)         -> text          a real <dashboard> with tiled zones, unused sheets gone
//   YLW.pbiDashboard(files, page, ids, dash)     -> files         the dashboard page laid out, unused visuals gone
//   YLW.zip(files)                               -> Uint8Array    a stored zip (no compression), fixed dates
//
// The two write-backs are ports of the Python modules, line for line where it matters. They are twins, not
// replacements: test_your_layer.js makes random choices in the page and twin.py applies the same approved rows with
// the Python modules; the canonical XML (Tableau) and the TMDL text (Power BI) must match exactly.
(function (root) {
  'use strict';
  const YLW = {};

  // ------------------------------------------------------------------------------------------- shared
  const unbr = s => (s && s.startsWith('[') && s.endsWith(']') ? s.slice(1, -1) : s);
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  function sortedKeysEqual(a, b) {
    const ka = Object.keys(a || {}).sort(), kb = Object.keys(b || {}).sort();
    return same(ka, kb) && ka.every(k => a[k] === b[k]);
  }

  // SHA-1 (for uuid5, which P1b uses for a new hierarchy's lineage tags)
  function sha1(bytes) {
    const ml = bytes.length * 8, withPad = ((bytes.length + 9 + 63) >> 6) << 6, m = new Uint8Array(withPad);
    m.set(bytes); m[bytes.length] = 0x80;
    const dv = new DataView(m.buffer); dv.setUint32(withPad - 4, ml >>> 0); dv.setUint32(withPad - 8, Math.floor(ml / 2 ** 32));
    let h0 = 0x67452301, h1 = 0xEFCDAB89, h2 = 0x98BADCFE, h3 = 0x10325476, h4 = 0xC3D2E1F0;
    const w = new Uint32Array(80);
    for (let o = 0; o < withPad; o += 64) {
      for (let i = 0; i < 16; i++) w[i] = dv.getUint32(o + i * 4);
      for (let i = 16; i < 80; i++) { const x = w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16]; w[i] = (x << 1) | (x >>> 31); }
      let a = h0, b = h1, c = h2, d = h3, e = h4;
      for (let i = 0; i < 80; i++) {
        const f = i < 20 ? (b & c) | (~b & d) : i < 40 ? b ^ c ^ d : i < 60 ? (b & c) | (b & d) | (c & d) : b ^ c ^ d;
        const k = i < 20 ? 0x5A827999 : i < 40 ? 0x6ED9EBA1 : i < 60 ? 0x8F1BBCDC : 0xCA62C1D6;
        const t = (((a << 5) | (a >>> 27)) + f + e + k + w[i]) >>> 0;
        e = d; d = c; c = (b << 30) | (b >>> 2); b = a; a = t;
      }
      h0 = (h0 + a) >>> 0; h1 = (h1 + b) >>> 0; h2 = (h2 + c) >>> 0; h3 = (h3 + d) >>> 0; h4 = (h4 + e) >>> 0;
    }
    const out = new Uint8Array(20), ov = new DataView(out.buffer);
    [h0, h1, h2, h3, h4].forEach((h, i) => ov.setUint32(i * 4, h));
    return out;
  }
  const utf8 = s => new TextEncoder().encode(s);
  function uuid5url(name) {          // uuid.uuid5(uuid.NAMESPACE_URL, name)
    const ns = '6ba7b8119dad11d180b400c04fd430c8'.match(/../g).map(x => parseInt(x, 16));
    const h = sha1(new Uint8Array([...ns, ...utf8(name)])).slice(0, 16);
    h[6] = (h[6] & 0x0f) | 0x50; h[8] = (h[8] & 0x3f) | 0x80;
    const x = [...h].map(v => v.toString(16).padStart(2, '0')).join('');
    return `${x.slice(0, 8)}-${x.slice(8, 12)}-${x.slice(12, 16)}-${x.slice(16, 20)}-${x.slice(20)}`;
  }
  YLW.uuid5url = uuid5url;

  // ------------------------------------------------------------------------------------------- Tableau (T1b)
  const baseTag = tag => { const t = tag.split('}').pop(); const i = t.lastIndexOf('...'); return i >= 0 ? t.slice(i + 3) : t; };
  const kids = el => [...el.children];
  const all = (ds, name) => kids(ds).filter(e => baseTag(e.tagName) === name);
  function one(ds, name) { const xs = all(ds, name); return xs.find(e => e.tagName.includes('.true...')) || xs[0] || null; }
  function place(ds, el, ORDER) {     // where Tableau's schema puts the tag
    const rank = ORDER.indexOf(baseTag(el.tagName));
    for (const k of kids(ds)) { const kt = baseTag(k.tagName); if (ORDER.includes(kt) && ORDER.indexOf(kt) > rank) { ds.insertBefore(el, k); return el; } }
    ds.appendChild(el); return el;
  }
  function findDs(doc) {
    const dss = [...doc.getElementsByTagName('datasource')].filter(d => kids(d).some(k => k.tagName === 'connection') && d.getAttribute('name') !== 'Parameters');
    return dss[0];
  }
  const NUM = ['int64', 'double', 'decimal', 'integer', 'real'];
  function aliasKey(datatype, k) {
    k = String(k);
    if (NUM.includes(datatype)) return k;
    if (datatype === 'date' || datatype === 'datetime') return k.startsWith('#') && k.endsWith('#') ? k : `#${k}#`;
    if (datatype === 'boolean') return k.toLowerCase();
    if (k.length >= 2 && k.startsWith('"') && k.endsWith('"')) return k;
    return `"${k.replace(/"/g, '""')}"`;
  }
  const XML_BAD = /[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]/;
  function checkValueT(attr, v) {
    if (typeof v === 'string') v = v.trim();
    if (attr === 'hidden') {
      if (v === true || v === false) return [v, null];
      if (['true', 'false'].includes(String(v).toLowerCase())) return [String(v).toLowerCase() === 'true', null];
      return [null, `hidden takes true or false, not ${v}`];
    }
    if (attr === 'position') {
      if (typeof v === 'boolean' || v === '' || v == null) return [null, `position takes a number, not ${v}`];
      if (typeof v === 'string' && /^[-+]?0[xXbBoO]/.test(v)) return [null, `position takes a number, not ${v}`];
      const n = Number(v);
      return Number.isFinite(n) ? [n, null] : [null, `position takes a finite number, not ${v}`];
    }
    if (attr === 'value_labels') {
      if (typeof v === 'string') { try { v = JSON.parse(v); } catch (e) { return [null, 'value_labels takes a JSON object']; } }
      if (!v || typeof v !== 'object' || Array.isArray(v) || !Object.values(v).every(x => typeof x === 'string')) return [null, 'value_labels takes a JSON object of key to label'];
      const out = Object.fromEntries(Object.entries(v).map(([k, x]) => [String(k), x]));
      if (Object.entries(out).some(([k, x]) => XML_BAD.test(k) || XML_BAD.test(x))) return [null, "value_labels holds a control character an XML file can't carry"];
      return [out, null];
    }
    if (attr === 'levels') {
      if (!Array.isArray(v) || !v.length || !v.every(x => typeof x === 'string' && x.trim())) return [null, 'levels takes a non-empty list of field names'];
      if (v.some(x => XML_BAD.test(x) || /[\r\n]/.test(x))) return [null, "levels holds a character an XML file can't carry"];
      return [v, null];
    }
    if (typeof v !== 'string' || !v.trim()) return [null, `${attr} takes text`];
    // a .tds is XML 1.0: these characters can't be written, and Tableau would refuse the file (C103-F08; twin of improve.check_value)
    if (XML_BAD.test(v)) return [null, `${attr} holds a control character an XML file can't carry`];
    if ((attr === 'caption' || attr === 'folder') && /[\r\n]/.test(v)) return [null, `${attr} is one line`];
    return [v, null];
  }
  YLW.checkValueT = checkValueT;

  // their own rows (improve.their_rows), then the person's approvals, latest wins (blend.current)
  function theirRowsT(inv) {
    const out = [];
    inv.fields.forEach(f => {
      const s = 'field:' + f.name;
      out.push({subject: s, attr: '_exists', value: f.kind, origin: 'tableau'});
      ['caption', 'description', 'folder'].forEach(a => { if (f[a]) out.push({subject: s, attr: a, value: f[a], origin: 'tableau'}); });
      if (f.hidden) out.push({subject: s, attr: 'hidden', value: true, origin: 'tableau'});
      if (f.value_labels && Object.keys(f.value_labels).length) out.push({subject: s, attr: 'value_labels', value: f.value_labels, origin: 'tableau'});
    });
    inv.drills.forEach(d => out.push({subject: 'drill:' + d.name, attr: 'levels', value: d.levels, origin: 'tableau'}));
    return out;
  }
  function current(rows) {
    const cur = new Map();
    rows.forEach(r => { if (!cur.has(r.subject)) cur.set(r.subject, new Map()); cur.get(r.subject).set(r.attr, r); });   // a Python dict: an update keeps its place
    return cur;
  }
  const WRITABLE_T = ['caption', 'description', 'folder', 'hidden', 'position', 'value_labels'];
  function approvedT(cur, inv, rep) {
    const byname = Object.fromEntries(inv.fields.map(f => [f.name, f]));
    const want = new Map(); let touched = false;
    const key = (kind, name) => (kind === 'field' ? name : '\u0000drill\u0000' + name);
    for (const [s, attrs] of cur) {
      const i = s.indexOf(':'), kind = i < 0 ? s : s.slice(0, i), name = i < 0 ? '' : s.slice(i + 1);
      for (const [a, r] of attrs) {
        if (a.startsWith('_')) continue;
        if (kind === 'field' && !(name in byname)) { rep.held.push({subject: s, attr: a, why: `no field named [${name}] in this data source`}); continue; }
        if ((kind === 'field' && !WRITABLE_T.includes(a)) || (kind === 'drill' && !['levels', 'folder'].includes(a)) || !['field', 'drill'].includes(kind)) {
          rep.refused.push({subject: s, attr: a, why: `${a} isn't something this module writes`}); continue;
        }
        const [v, why] = checkValueT(a, r.value);
        if (why) { rep.refused.push({subject: s, attr: a, why}); continue; }
        const k = key(kind, name);
        if (!want.has(k)) want.set(k, {});
        want.get(k)[a] = v;
        touched = touched || (r.origin !== 'tableau' && (kind === 'drill' || ['folder', 'hidden', 'position'].includes(a)));
      }
    }
    return [want, touched];
  }
  const isDrillKey = k => k.startsWith('\u0000drill\u0000');
  const drillName = k => k.slice(7);
  function desc(doc, parent, text) {      // bi_roundtrip._desc
    if (!text) return;
    const d = parent.appendChild(doc.createElement('desc')), ft = d.appendChild(doc.createElement('formatted-text'));
    const lines = text.split('\n'), HEADS = ['How to use', 'Caveat', 'What breaks', 'Held', 'Unit', 'Use with', 'Needs'];
    lines.forEach((line, i) => {
      const at = line.indexOf(': '), head = at >= 0 ? line.slice(0, at) : line, rest = at >= 0 ? line.slice(at + 2) : '';
      const nl = i < lines.length - 1 ? '\n' : '';
      if (at >= 0 && (HEADS.includes(head) || head.startsWith("Don't use with"))) {
        const r = ft.appendChild(doc.createElement('run')); r.setAttribute('bold', 'true'); r.textContent = head + ': ';
        const r2 = ft.appendChild(doc.createElement('run')); r2.textContent = rest + nl;
      } else { const r = ft.appendChild(doc.createElement('run')); r.textContent = line + nl; }
    });
  }
  const tableauFolder = p => p.split('/').filter(Boolean).join(' / ');
  const TYPE = {int64: 'integer', double: 'real', decimal: 'real', string: 'string', date: 'date', datetime: 'datetime', boolean: 'boolean', integer: 'integer', real: 'real'};
  const serialize = doc => "<?xml version='1.0' encoding='utf-8' ?>\n" + new XMLSerializer().serializeToString(doc.documentElement) + '\n';
  YLW.serialize = serialize;

  YLW.tableau = function (text, inv, approved, ORDER) {
    const doc = new DOMParser().parseFromString(text, 'application/xml');
    const ds = findDs(doc);
    const rep = {changed: [], refused: [], held: [], warnings: []};
    const byname = Object.fromEntries(inv.fields.map(f => [f.name, f]));
    const [want, paneTouched] = approvedT(current(theirRowsT(inv).concat(approved)), inv, rep);
    const used = new Set(inv.used);
    for (const [n, w] of want) {
      if (!isDrillKey(n) && w.hidden === true && !byname[n].hidden && used.has(n)) {
        rep.refused.push({subject: 'field:' + n, attr: 'hidden', why: `a sheet in this workbook uses [${n}]; hiding it would break that sheet`}); delete w.hidden;
      }
    }
    // C118-F03: reserve unchanged visible captions first so an earlier rename can never hijack a later field's caption
    const caps = {};
    const changing = [];
    inv.fields.forEach(f => {
      const w = want.get(f.name) || {};
      if (('hidden' in w ? w.hidden : f.hidden) === true) return;
      const baseCap = f.caption || f.name;
      if ('caption' in w && w.caption !== baseCap) changing.push([f, w, baseCap]);
      else if (!(baseCap in caps)) caps[baseCap] = f.name;
    });
    changing.forEach(([f, w, baseCap]) => {
      const cap = w.caption;
      if (cap in caps) {
        rep.refused.push({subject: 'field:' + f.name, attr: 'caption', why: `caption '${cap}' is already used by [${caps[cap]}]`});
        delete w.caption;
        if (!(baseCap in caps)) caps[baseCap] = f.name;
      } else {
        caps[cap] = f.name;
      }
    });
    const cols = {}; kids(ds).filter(c => baseTag(c.tagName) === 'column' && c.tagName === 'column').forEach(c => { cols[unbr(c.getAttribute('name'))] = c; });
    inv.fields.forEach(f => {
      const w = want.get(f.name) || {};
      const labels = {}; Object.entries(w.value_labels || {}).forEach(([k, v]) => { labels[aliasKey(f.datatype, k)] = v; });
      const need = {}; ['caption', 'description', 'hidden'].forEach(k => { if (k in w) need[k] = w[k]; });
      if (w.caption === (f.caption || undefined)) delete need.caption;
      if ('description' in need && need.description === f.description) delete need.description;
      if ('hidden' in need && need.hidden === f.hidden) delete need.hidden;
      if (Object.keys(labels).length && !sortedKeysEqual(labels, f.value_labels)) need.value_labels = labels;
      if (!Object.keys(need).length) return;
      let c = cols[f.name];
      if (!c) {
        if (!(f.datatype in TYPE)) { rep.refused.push({subject: 'field:' + f.name, attr: '*', why: `a ${f.datatype} field has no <column> to carry this`}); return; }
        c = doc.createElement('column');
        c.setAttribute('datatype', TYPE[f.datatype]); c.setAttribute('name', `[${f.name}]`); c.setAttribute('role', f.role);
        c.setAttribute('type', f.role === 'measure' ? 'quantitative' : (['string', 'boolean'].includes(f.datatype) ? 'nominal' : 'ordinal'));
        const last = kids(ds).filter(e => baseTag(e.tagName) === 'column');
        if (last.length) ds.insertBefore(c, last[last.length - 1].nextSibling); else place(ds, c, ORDER);
        cols[f.name] = c;
      }
      const changed = [];
      if ('caption' in need) { c.setAttribute('caption', need.caption); changed.push('caption'); }
      if ('hidden' in need) { if (need.hidden) c.setAttribute('hidden', 'true'); else c.removeAttribute('hidden'); changed.push('hidden'); }
      if (need.value_labels) {
        kids(c).filter(e => e.tagName === 'aliases').forEach(e => c.removeChild(e));
        const al = doc.createElement('aliases');
        Object.entries(need.value_labels).forEach(([k, v]) => { const a = al.appendChild(doc.createElement('alias')); a.setAttribute('key', k); a.setAttribute('value', v); });
        const calc = kids(c).find(e => e.tagName === 'calculation');
        c.insertBefore(al, calc ? calc.nextSibling : c.firstChild);
        changed.push('value labels');
      }
      if ('description' in need) { kids(c).filter(e => e.tagName === 'desc').forEach(e => c.removeChild(e)); desc(doc, c, need.description); changed.push('description'); }
      rep.changed.push({field: f.name, what: changed, caption_before: f.caption || f.name, caption_after: c.getAttribute('caption') || f.name});
    });
    if (paneTouched) rebuildPane(doc, ds, inv, want, rep, ORDER);
    if (!rep.changed.length) return {text: null, rep};
    return {text: serialize(doc), rep};
  };

  function rebuildPane(doc, ds, inv, want, rep, ORDER) {
    const byname = Object.fromEntries(inv.fields.map(f => [f.name, f]));
    const oldDp = all(ds, 'drill-paths');
    const have = new Set(inv.drills.map(d => d.name));
    let adds = [...want].filter(([k, w]) => isDrillKey(k) && w.levels && w.levels.length).map(([k, w]) => [drillName(k), w]);
    adds = adds.filter(([, w]) => w.levels.every(l => l in byname));
    if (adds.length) {
      const dps = oldDp.length ? oldDp : [place(ds, doc.createElement('drill-paths'), ORDER)];
      dps.forEach(dp => {
        adds.forEach(([n, w]) => {
          let e = kids(dp).find(x => x.tagName === 'drill-path' && x.getAttribute('name') === n);
          if (!e) { e = dp.appendChild(doc.createElement('drill-path')); e.setAttribute('name', n); }
          while (e.firstChild) e.removeChild(e.firstChild);
          w.levels.forEach(l => { e.appendChild(doc.createElement('field')).textContent = `[${l}]`; });
        });
      });
      rep.changed.push({field: '(data pane)', what: [`${adds.length} drill paths added or changed`]});
    }
    const fc0 = one(ds, 'folders-common');
    const folders = [];   // [name, attrs, [[name, type]]]
    (fc0 ? kids(fc0).filter(f => f.tagName === 'folder') : []).forEach(f => {
      const attrs = {}; [...f.attributes].forEach(a => { attrs[a.name] = a.value; });
      folders.push([f.getAttribute('name'), attrs, kids(f).filter(i => i.tagName === 'folder-item').map(i => [i.getAttribute('name'), i.getAttribute('type')])]);
    });
    const had = new Set(folders.filter(fo => fo[2].length).map(fo => fo[0]));
    const eq = (x, y) => x[0] === y[0] && x[1] === y[1];
    const take = item => folders.forEach(fo => { fo[2] = fo[2].filter(x => !eq(x, item)); });
    function put(fname, item, front) {
      let fo = folders.find(x => x[0] === fname);
      if (!fo) { fo = [fname, {name: fname}, []]; folders.push(fo); }
      if (front) fo[2].unshift(item); else fo[2].push(item);
    }
    for (const [n, w] of want) {
      if (!isDrillKey(n) && w.folder && w.folder !== byname[n].folder) { const item = [`[${n}]`, 'field']; take(item); put(tableauFolder(w.folder), item); }
    }
    adds.forEach(([n, w]) => { if (!have.has(n)) w.levels.forEach(l => take([`[${l}]`, 'field'])); });
    for (const [k, w] of want) {
      if (isDrillKey(k) && w.folder) { const item = [`[${drillName(k)}]`, 'drillpath']; take(item); put(tableauFolder(w.folder), item, true); }
    }
    const positions = {};
    for (const [n, w] of want) if (!isDrillKey(n) && 'position' in w) positions[n] = w.position;
    const npos = Object.keys(positions).length;
    const rank = f => (f.name in positions ? positions[f.name] : 1e9 + f.order);
    if (npos) {
      const key = it => { const n = unbr(it[0]); return n in positions ? positions[n] : 1e9 + (n in byname ? byname[n].order : 0); };
      folders.forEach(fo => { fo[2] = fo[2].filter(x => x[1] !== 'field').concat(fo[2].filter(x => x[1] === 'field').sort((a, b) => key(a) - key(b))); });
    }
    let kept = folders.filter(fo => fo[2].length || !had.has(fo[0]));
    const first = {}; let nfirst = 0;
    inv.fields.slice().sort((a, b) => rank(a) - rank(b)).forEach(f => {
      kept.forEach(fo => { if (fo[2].some(x => eq(x, [`[${f.name}]`, 'field'])) && !(fo[0] in first)) first[fo[0]] = nfirst++; });
    });
    kept = kept.slice().sort((a, b) => (a[0] in first ? first[a[0]] : 1e9) - (b[0] in first ? first[b[0]] : 1e9));
    let targets = all(ds, 'folders-common');
    if (!targets.length && kept.length) targets = [place(ds, doc.createElement('folders-common'), ORDER)];
    targets.forEach(fc => {
      while (fc.firstChild) fc.removeChild(fc.firstChild);
      kept.forEach(([name, attrs, items]) => {
        const fe = fc.appendChild(doc.createElement('folder'));
        Object.entries(Object.assign({}, attrs, {name})).forEach(([k, v]) => fe.setAttribute(k, v));
        items.forEach(([it, t]) => { const x = fe.appendChild(doc.createElement('folder-item')); x.setAttribute('name', it); x.setAttribute('type', t); });
      });
    });
    if (targets.length) rep.changed.push({field: '(data pane)', what: [`${kept.length} folders`]});
    if (npos) {
      const shown = inv.fields.filter(f => ((want.get(f.name) || {}).hidden !== undefined ? want.get(f.name).hidden : f.hidden) !== true)
        .sort((a, b) => rank(a) - rank(b));
      let lay = one(ds, 'layout');
      if (!lay) { lay = doc.createElement('layout'); lay.setAttribute('show-structure', 'true'); place(ds, lay, ORDER); }
      lay.setAttribute('dim-ordering', 'ordinal'); lay.setAttribute('measure-ordering', 'ordinal');
      all(ds, 'field-sort-info').forEach(e => ds.removeChild(e));
      const fsi = doc.createElement('field-sort-info');
      fsi.setAttribute('field-sort-order-type', 'custom-order'); fsi.setAttribute('field-sort-order', 'ascending');
      place(ds, fsi, ORDER);
      shown.forEach(f => { fsi.appendChild(doc.createElement('field-sort-custom-order')).setAttribute('field', `[${f.name}]`); });
      rep.changed.push({field: '(data pane)', what: ['Data Source Order', 'custom field order']});
    }
  }

  // ------------------------------------------------------------------------------------------- Power BI (P1b)
  const DECL = /^(\t*)(table|column|measure|hierarchy|level|partition|calculationGroup|calculationItem|variation|expression|relationship|annotation|extendedProperty|changedProperty|perspective|role|cultureInfo)(?:\s+(.*?))?\s*$/;
  const depth = line => line.length - line.replace(/^\t+/, '').length;
  function tname(rest) {
    rest = rest || '';
    if (rest.startsWith("'")) {
      let i = 1; const out = [];
      while (i < rest.length) {
        if (rest[i] === "'") { if (rest[i + 1] === "'") { out.push("'"); i += 2; continue; } return [out.join(''), rest.slice(i + 1)]; }
        out.push(rest[i]); i++;
      }
      throw new Error('unclosed quote');
    }
    const m = rest.match(/^([^\s=.]+)([\s\S]*)$/);
    return m ? [m[1], m[2]] : ['', ''];
  }
  const qn = name => (/^[A-Za-z_][A-Za-z0-9_]*$/.test(name) ? name : `'${name.replace(/'/g, "''")}'`);
  const TMDL_BOOL_FLAGS = new Set([
    'isHidden', 'isPrivate', 'isKey', 'isNullable', 'isUnique',
    'isNameInferred', 'isDataTypeInferred', 'isAvailableInMdx',
    'isDefaultLabel', 'isDefaultImage', 'isSimpleMeasure',
    'keepUniqueRows', 'showAsVariationsOnly', 'isActive',
    'relyOnReferentialIntegrity', 'isDefault',
  ]);
  const AMBIGUOUS_WHY = 'expression boundary is ambiguous; edit held to avoid splitting DAX';
  function daxScan(text) {
    let par = 0, brc = 0, inBrk = false, inBlock = false, i = 0, quote = null;
    const out = [], n = text.length;
    while (i < n) {
      const ch = text[i];
      if (quote) {
        if (ch === quote) {
          if (i + 1 < n && text[i + 1] === quote) { i += 2; continue; }
          out.push(ch); quote = null;
        }
        i++; continue;
      }
      if (inBrk) {
        if (ch === ']') {
          if (i + 1 < n && text[i + 1] === ']') { i += 2; continue; }
          out.push(ch); inBrk = false;
        }
        i++; continue;
      }
      if (ch === "'" || ch === '"') { quote = ch; out.push(ch); i++; continue; }
      if (ch === '[') { inBrk = true; out.push(ch); i++; continue; }
      if ((ch === '/' && text[i + 1] === '/') || (ch === '-' && text[i + 1] === '-')) {
        const nl = text.indexOf('\n', i + 2);
        if (nl < 0) break;
        out.push('\n'); i = nl + 1; continue;
      }
      if (ch === '/' && text[i + 1] === '*') {
        const end = text.indexOf('*/', i + 2);
        out.push(' ');
        if (end < 0) { inBlock = true; break; }
        i = end + 2; continue;
      }
      if (ch === '(') par++;
      else if (ch === ')' && par > 0) par--;
      else if (ch === '{') brc++;
      else if (ch === '}' && brc > 0) brc--;
      out.push(ch);
      i++;
    }
    return [par > 0 || inBrk || brc > 0 || inBlock || quote !== null, out.join('')];
  }
  function daxIncomplete(text) {
    if (!text) return false;
    const [openCtx, cleaned] = daxScan(text);
    if (openCtx) return true;
    const tail = cleaned.trimEnd();
    if (/\bRETURN\s*$/i.test(tail)) return true;
    if (/(?:&&|\|\||[+\-*/^&=<>!,]|\b(?:IN|NOT))\s*$/i.test(tail)) return true;
    return false;
  }
  function isTmdlPropOrDecl(line, d) {
    const stripped = line.replace(/\r$/, '');
    if (depth(stripped) !== d + 1) return false;
    const body = stripped.replace(/^\t+/, '');
    if (body.startsWith('///')) return true;
    if (DECL.test(stripped)) return true;
    if (/^[A-Za-z][A-Za-z0-9_]*:(?!=)/.test(body)) return true;
    const bm = /^([A-Za-z][A-Za-z0-9_]*)[ \t]*$/.exec(body);
    return !!(bm && TMDL_BOOL_FLAGS.has(bm[1]));
  }
  function parseObjects(lines) {
    const objs = []; let i = 0; const n = lines.length;
    while (i < n) {
      const line = lines[i], m = line.match(DECL);
      if (!m || line.trim().startsWith('///')) {
        const st = line.replace(/\s+$/, '');
        if (st.endsWith('=') || st.endsWith('```') || /^\t*(?:source|expression)\s*=\s*\S/.test(st)) {
          const d0 = depth(line); i++;
          if (st.endsWith('```')) { while (i < n && lines[i].trim() !== '```') i++; i++; }
          else { while (i < n && (!lines[i].trim() || depth(lines[i]) > d0 || (depth(lines[i]) === d0 && lines[i].trim() === 'in'))) i++; }
          continue;
        }
        i++; continue;
      }
      const d = m[1].length, kind = m[2];
      const [name, after] = m[3] ? tname(m[3]) : ['', ''];
      let expr = null, ambiguousExpr = false, j = i + 1;
      if (after.includes('=')) {
        const first = after.split('=').slice(1).join('=').trim();
        if (first.startsWith('```')) { const body = []; while (j < n && lines[j].trim() !== '```') { body.push(lines[j]); j++; } j++; expr = body.map(x => x.trim()).join('\n'); }
        else if (first) {
          if (['measure', 'column', 'expression', 'calculationItem'].includes(kind)) {
            let kNext = j;
            while (kNext < n && !lines[kNext].trim()) kNext++;
            let startsCont = false;
            if (kNext < n) {
              const nd = depth(lines[kNext]);
              startsCont = nd >= d + 2
                || (nd === d + 1 && !isTmdlPropOrDecl(lines[kNext], d))
                || (nd === d && ')]}'.includes(lines[kNext].trim()[0]) && !DECL.test(lines[kNext]));
            }
            if (startsCont) {
              const body = [first];
              while (j < n) {
                const ln = lines[j], stLn = ln.trim();
                if (!stLn) { body.push(ln); j++; continue; }
                const ld = depth(ln);
                if (ld >= d + 2) { body.push(ln); j++; continue; }
                if (ld === d + 1 && !isTmdlPropOrDecl(ln, d)) { body.push(ln); j++; continue; }
                if (ld === d && ')]}'.includes(stLn[0]) && !DECL.test(ln)) { body.push(ln); j++; continue; }
                break;
              }
              while (body.length && !body[body.length - 1].trim()) { body.pop(); j--; }
              expr = body.map(x => x.trim()).join('\n');
            } else {
              expr = first;
            }
            if (daxIncomplete(expr)) {
              ambiguousExpr = true;
            } else {
              let sNext = j;
              while (sNext < n && !lines[sNext].trim()) sNext++;
              if (sNext < n && depth(lines[sNext]) === d + 1) {
                const bm = /^([A-Za-z][A-Za-z0-9_]*)[ \t]*$/.exec(lines[sNext].replace(/\r$/, '').replace(/^\t+/, ''));
                if (bm && TMDL_BOOL_FLAGS.has(bm[1])) {
                  const vars = new Set();
                  const [, cleanedExpr] = daxScan(expr);
                  const vre = /\bVAR\s+([A-Za-z_][A-Za-z0-9_]*)\b/gi;
                  let vm; while ((vm = vre.exec(cleanedExpr))) vars.add(vm[1].toLowerCase());
                  if (vars.has(bm[1].toLowerCase())) ambiguousExpr = true;
                }
              }
            }
          } else {
            expr = first;
          }
        }
        else {
          const body = [];
          while (j < n && (!lines[j].trim() || depth(lines[j]) >= d + 2)) { body.push(lines[j]); j++; }
          while (body.length && !body[body.length - 1].trim()) { body.pop(); j--; }
          expr = body.map(x => x.trim()).join('\n');
        }
      }
      const exprEnd = j;
      let k = i - 1;
      while (k >= 0 && lines[k].startsWith('\t'.repeat(d) + '///') && depth(lines[k]) === d) k--;
      let end = exprEnd;
      while (end < n && (!lines[end].trim() || depth(lines[end]) > d)) end++;
      while (end > exprEnd && !lines[end - 1].trim()) end--;
      const props = {}, pre = new RegExp(`^\\t{${d + 1}}([A-Za-z][A-Za-z0-9_]*)(?::\\s*(.*)|[ \\t]*)$`);
      for (let x = exprEnd; x < end; x++) {
        const pm = lines[x].replace(/\r$/, '').match(pre);
        if (pm) {
          let v = pm[2] === undefined ? null : pm[2];
          if (v === null && !TMDL_BOOL_FLAGS.has(pm[1])) continue;
          if ((pm[1] === 'dataType' || pm[1] === 'summarizeBy') && v !== null) v = v.replace(/[ \t]+$/, '');
          props[pm[1]] = [x, v];
        }
      }
      const dl = []; for (let x = k + 1; x < i; x++) dl.push(lines[x].replace(/\r$/, '').replace(/^\t*\/\/\/ ?/, ''));
      objs.push({kind, name, depth: d, decl: i, desc_from: k + 1, expr, expr_end: exprEnd, end, props, ambiguous_expr: ambiguousExpr, description: dl.join('\n') || null});
      i = exprEnd > i + 1 ? exprEnd : i + 1;
    }
    return objs;
  }
  YLW.parseObjects = parseObjects;
  const children = (objs, p) => objs.filter(o => o.depth === p.depth + 1 && p.decl < o.decl && o.decl < p.end);
  function parseSubject(s) {
    const colon = s.indexOf(':');
    const kind = colon >= 0 ? s.slice(0, colon) : '', rest = colon >= 0 ? s.slice(colon + 1) : '';
    if (!['table', 'column', 'measure', 'hierarchy'].includes(kind) || !rest) throw new Error(`not a subject: ${s}`);
    if (kind === 'table') return [kind, rest, null];
    if (rest.endsWith(']')) {
      let bal = 0;
      for (let i = rest.length - 1; i >= 0; i--) {
        if (rest[i] === ']') bal++;
        else if (rest[i] === '[') {
          bal--;
          if (bal === 0) {
            if (i > 0 && i < rest.length - 2) return [kind, rest.slice(0, i), rest.slice(i + 1, -1)];
            break;
          }
        }
      }
    }
    return [kind, rest, null];
  }
  const SUMMARIZE = ['none', 'sum', 'count', 'distinctCount', 'min', 'max', 'average'];
  function checkValueP(attr, v) {
    if (typeof v === 'string') v = v.trim();
    if (attr === 'hidden') {
      if (v === true || v === false) return [v, null];
      if (['true', 'false'].includes(String(v).toLowerCase())) return [String(v).toLowerCase() === 'true', null];
      return [null, `hidden takes true or false, not ${v}`];
    }
    if (attr === 'summarize') return SUMMARIZE.includes(v) ? [v, null] : [null, `summarize takes one of ${SUMMARIZE.join(', ')}`];
    if (attr === 'levels') {
      if (typeof v === 'string') { try { v = JSON.parse(v); } catch (e) { return [null, 'levels takes a JSON list of column names']; } }
      return Array.isArray(v) && v.length && v.every(x => typeof x === 'string') ? [v, null] : [null, 'levels takes a list of column names'];
    }
    if (typeof v !== 'string' || !v.trim()) return [null, `${attr} takes text`];
    v = v.replace(/\r\n/g, '\n').replace(/\r/g, '\n');
    if (['folder', 'format', 'sort_by'].includes(attr) && v.includes('\n')) return [null, `${attr} is one line`];
    return [v, null];
  }
  YLW.checkValueP = checkValueP;
  const WRITABLE_P = ['description', 'folder', 'hidden', 'format', 'summarize', 'sort_by', 'levels'];
  const PROP = {folder: 'displayFolder', format: 'formatString', summarize: 'summarizeBy', sort_by: 'sortByColumn', hidden: 'isHidden'};

  function approvedP(approved, inv, rep) {
    const cur = current(approved);
    const byTable = Object.fromEntries(inv.tables.map(t => [t.name, t]));
    const want = new Map();
    const put = (s, a, v) => { if (!want.has(s)) want.set(s, {}); want.get(s)[a] = v; };
    for (const [s, attrs] of cur) {
      const ordered = [...attrs.entries()];
      if (attrs.has('levels') && attrs.has('folder')) ordered.sort((x, y) => (x[0] === 'levels' ? -1 : y[0] === 'levels' ? 1 : 0));
      for (const [a, r] of ordered) {
        if (a.startsWith('_') || r.origin === 'powerbi') continue;
        if (a === 'suggested_name') { rep.refused.push({subject: s, attr: a, why: "a rename breaks every report that uses the field, so it's the owner's change to make in Desktop"}); continue; }
        if (!WRITABLE_P.includes(a)) { rep.refused.push({subject: s, attr: a, why: 'not a writable attribute'}); continue; }
        let kind, tn, name;
        try { [kind, tn, name] = parseSubject(s); } catch (e) { rep.refused.push({subject: s, attr: a, why: e.message}); continue; }
        const t = byTable[tn];
        if (!t || t.auto_date) { rep.refused.push({subject: s, attr: a, why: 'no such table in the model'}); continue; }
        const [v, why] = checkValueP(a, r.value);
        if (why) { rep.refused.push({subject: s, attr: a, why}); continue; }
        if (kind === 'hierarchy') {
          const hv = t.hierarchies.find(h => h.name === name);
          if (a === 'levels') {
            if (hv) { if (!same(hv.levels, v)) rep.refused.push({subject: s, attr: a, why: "changing an existing hierarchy's levels can break visuals that drill it"}); continue; }
            const colset = new Set(t.columns.map(c => c.name));
            if (colset.has(name) || t.measures.some(m => m.name === name)) { rep.refused.push({subject: s, attr: a, why: 'a column or measure already has that name'}); continue; }
            const bad = v.filter(l => !colset.has(l));
            if (bad.length) { rep.refused.push({subject: s, attr: a, why: `no column ${bad[0]} in ${tn}`}); continue; }
          } else if (a !== 'folder') { rep.refused.push({subject: s, attr: a, why: 'a hierarchy takes levels and folder'}); continue; }
          else if (hv && hv.folder === v) continue;
          else if (!hv && !(want.has(s) && 'levels' in want.get(s))) { rep.refused.push({subject: s, attr: a, why: `no hierarchy ${name} in ${tn}, and no approved levels to make one`}); continue; }
          put(s, a, v); continue;
        }
        const items = kind === 'column' ? t.columns : kind === 'measure' ? t.measures : null;
        const f = items ? items.find(x => x.name === name) : t;
        if (!f) { rep.refused.push({subject: s, attr: a, why: `no such ${kind} in ${tn}`}); continue; }
        if (kind === 'table' && a !== 'description') { rep.refused.push({subject: s, attr: a, why: 'a table takes a description only'}); continue; }
        if (kind === 'measure' && ['summarize', 'sort_by'].includes(a)) { rep.refused.push({subject: s, attr: a, why: `${a} is a column property`}); continue; }
        if (a === 'sort_by') {
          const tgt = t.columns.find(c => c.name === v);
          if (!tgt || v === name) { rep.refused.push({subject: s, attr: a, why: `sort_by names another column of ${tn}`}); continue; }
        }
        const have = f[a] || (a === 'hidden' ? false : null);
        if (same(have, v)) continue;
        put(s, a, v);
      }
    }
    return want;
  }
  const descBlock = (text, d) => text.split('\n').map(x => (x ? `${'\t'.repeat(d)}/// ${x}` : `${'\t'.repeat(d)}///`));
  function propLine(a, v, d) {
    if (a === 'hidden') return v ? '\t'.repeat(d + 1) + 'isHidden' : null;
    if (a === 'sort_by') v = qn(v);
    return `${'\t'.repeat(d + 1)}${PROP[a]}: ${v}`;
  }
  function editTable(text, tn, changes) {
    const lines = text.split('\n'), objs = parseObjects(lines);
    const top = objs.find(o => o.depth === 0 && ['table', 'calculationGroup'].includes(o.kind));
    const ops = [], newH = [];
    for (const [s, attrs] of changes) {
      const [kind, , name] = parseSubject(s);
      if (kind === 'hierarchy' && 'levels' in attrs) { newH.push([name, attrs]); continue; }
      const o = kind === 'table' ? top : children(objs, top).find(x => x.kind === kind && x.name === name);
      const d = o.depth;
      for (const [a, v] of Object.entries(attrs)) {
        if (a === 'description') { ops.push([o.desc_from, 'replace_range', [o.decl, descBlock(v, d)]]); continue; }
        if (o.ambiguous_expr) continue;
        const prop = PROP[a];
        if (prop in o.props) { const idx = o.props[prop][0], line = propLine(a, v, d); ops.push(line === null ? [idx, 'delete', null] : [idx, 'replace', line]); }
        else { const line = propLine(a, v, d); if (line !== null) ops.push([o.expr_end, 'insert', [line]]); }
        if (a === 'summarize') {
          const ann = children(objs, o).find(x => x.kind === 'annotation' && x.name === 'SummarizationSetBy');
          if (ann) ops.push([ann.decl, 'replace', lines[ann.decl].replace(/=\s*\w+\s*$/, '= User')]);
        }
      }
    }
    if (newH.length) {
      const ks = children(objs, top);
      const atObj = ks.find(x => ['partition', 'annotation'].includes(x.kind));
      const at = atObj ? atObj.desc_from : top.end;
      const block = [];
      newH.sort((x, y) => (x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : 0)).forEach(([name, attrs]) => {
        block.push(`\thierarchy ${qn(name)}`);
        if (attrs.folder) block.push(`\t\tdisplayFolder: ${attrs.folder}`);
        block.push(`\t\tlineageTag: ${uuid5url(`derpybase-pbi-improve:${tn}|${name}`)}`, '');
        attrs.levels.forEach(lv => block.push(`\t\tlevel ${qn(lv)}`, `\t\t\tlineageTag: ${uuid5url(`derpybase-pbi-improve:${tn}|${name}|${lv}`)}`, `\t\t\tcolumn: ${qn(lv)}`, ''));
      });
      ops.push([at, 'insert', block]);
    }
    const rk = {insert: 0, replace: 1, delete: 1, replace_range: 2};
    ops.sort((x, y) => (y[0] - x[0]) || (rk[y[1]] - rk[x[1]]));
    // Python sorts (index, rank) with reverse=True, which stays stable: ties keep their insertion order, as here
    for (const [idx, kind, payload] of ops) {
      if (kind === 'insert') lines.splice(idx, 0, ...payload);
      else if (kind === 'replace') lines[idx] = payload;
      else if (kind === 'delete') lines.splice(idx, 1);
      else { const [end, block] = payload; lines.splice(idx, end - idx, ...block); }
    }
    return lines.join('\n');
  }

  YLW.tmdl = function (files, def, inv, approved) {
    const rep = {changed: [], refused: [], hidden: []};
    const want = approvedP(approved, inv, rep);
    const byT = new Map();
    for (const [s, attrs] of want) { const tn = parseSubject(s)[1]; if (!byT.has(tn)) byT.set(tn, new Map()); byT.get(tn).set(s, attrs); }
    const out = Object.assign({}, files);
    inv.tables.forEach(t => {
      const ch = byT.get(t.name);
      if (!ch) return;
      const p = def + t.file.replace(/\\/g, '/');
      const objs = parseObjects(files[p].split('\n'));
      const top = objs.find(o => o.depth === 0 && ['table', 'calculationGroup'].includes(o.kind));
      const kids = new Map(children(objs, top).map(x => [`${x.kind}|${x.name}`, x]));
      const filtered = new Map();
      for (const [s, attrs] of ch) {
        const [kind, , name] = parseSubject(s);
        const o = kind === 'table' ? top : kids.get(`${kind}|${name}`);
        const kept = {};
        for (const [a, v] of Object.entries(attrs)) {
          if (a !== 'description' && o && o.ambiguous_expr) rep.refused.push({subject: s, attr: a, why: AMBIGUOUS_WHY});
          else kept[a] = v;
        }
        if (Object.keys(kept).length) filtered.set(s, kept);
      }
      if (!filtered.size) return;
      out[p] = editTable(files[p], t.name, filtered);
      [...filtered.keys()].sort().forEach(s => Object.keys(filtered.get(s)).sort().forEach(a => {
        rep.changed.push({subject: s, attr: a, value: filtered.get(s)[a]});
        if (a === 'hidden' && filtered.get(s)[a]) rep.hidden.push(s);
      }));
    });
    return {files: out, rep};
  };

  // ------------------------------------------------------------------------------------------- dashboards
  function guid(seed) {
    const u = uuid5url('derpybase-your-layer:' + seed).toUpperCase();
    return `{${u}}`;
  }
  YLW.guid = guid;
  const MARGIN = [['border-color', '#000000'], ['border-style', 'none'], ['border-width', '0'], ['margin', '4']];
  function zoneStyle(doc, z, margin) {
    const st = z.appendChild(doc.createElement('zone-style'));
    MARGIN.forEach(([k, v]) => { const f = st.appendChild(doc.createElement('format')); f.setAttribute('attr', k); f.setAttribute('value', k === 'margin' ? String(margin) : v); });
  }
  // dash = {title, slots: [[x, y, w, h] in 0..1], sheets: [worksheet name per slot]}
  YLW.dashboardTitle = function (title, sheetNames) {
    let t = (title || '').replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]/g, '').trim() || 'Dashboard';
    while (sheetNames.includes(t)) t += ' (dashboard)';
    return t;
  };
  YLW.tableauDashboard = function (text, dash) {
    const doc = new DOMParser().parseFromString(text, 'application/xml');
    const wb = doc.documentElement;
    const wss = kids(wb).find(e => e.tagName === 'worksheets');
    const keep = new Set(dash.sheets);
    kids(wss).forEach(w => { if (!keep.has(w.getAttribute('name'))) wss.removeChild(w); });
    const names = kids(wss).map(w => w.getAttribute('name'));
    const title = YLW.dashboardTitle(dash.title, names);
    const win = kids(wb).find(e => e.tagName === 'windows');
    kids(win).forEach(w => { if (w.getAttribute('class') === 'worksheet' && !keep.has(w.getAttribute('name'))) win.removeChild(w); else w.removeAttribute('maximized'); });
    kids(wb).filter(e => e.tagName === 'dashboards').forEach(e => wb.removeChild(e));
    const dbs = doc.createElement('dashboards');
    wb.insertBefore(dbs, wss.nextSibling);
    const db = dbs.appendChild(doc.createElement('dashboard'));
    // no enable-sort-zone-taborder: Tableau 2026.3 refuses it bare (D2E8DA72, BEAST 559); it wants a feature-flagged form
    // declared in the manifest, and the workbook's manifest is the round trip's 2025.1 one
    db.setAttribute('name', title);
    db.appendChild(doc.createElement('style'));
    const size = db.appendChild(doc.createElement('size'));
    [['maxheight', '800'], ['maxwidth', '1280'], ['minheight', '800'], ['minwidth', '1280'], ['sizing-mode', 'fixed']].forEach(([k, v]) => size.setAttribute(k, v));
    const zones = db.appendChild(doc.createElement('zones'));
    let id = 1;
    const zone = (parent, a) => { const z = parent.appendChild(doc.createElement('zone')); Object.entries(a).forEach(([k, v]) => z.setAttribute(k, String(v))); return z; };
    const rootZ = zone(zones, {h: 100000, id: id++, 'type-v2': 'layout-basic', w: 100000, x: 0, y: 0});
    const P = 800, TOP = 8000, U = 100000;      // outer padding, title band, Tableau's 100000 units
    const titleZ = zone(rootZ, {forceUpdate: 'true', h: TOP - P, id: id++, 'type-v2': 'text', w: U - 2 * P, x: P, y: P});
    const ft = titleZ.appendChild(doc.createElement('formatted-text'));
    const run = ft.appendChild(doc.createElement('run'));
    run.setAttribute('bold', 'true'); run.setAttribute('fontsize', '18'); run.textContent = title;
    titleZ.removeChild(ft); titleZ.insertBefore(ft, titleZ.firstChild);
    zoneStyle(doc, titleZ, 4);
    const W = U - 2 * P, H = U - TOP - P;
    dash.sheets.forEach((name, i) => {
      const [sx, sy, sw, sh] = dash.slots[i];
      const x = P + Math.round(sx * W), y = TOP + Math.round(sy * H);
      const x2 = P + Math.round((sx + sw) * W), y2 = TOP + Math.round((sy + sh) * H);
      const z = zone(rootZ, {h: y2 - y, id: id++, name, w: x2 - x, x, y});
      zoneStyle(doc, z, 4);
    });
    zoneStyle(doc, rootZ, 8);
    db.appendChild(doc.createElement('simple-id')).setAttribute('uuid', guid('dashboard|' + title));
    const w = win.appendChild(doc.createElement('window'));
    w.setAttribute('class', 'dashboard'); w.setAttribute('maximized', 'true'); w.setAttribute('name', title);
    const vps = w.appendChild(doc.createElement('viewpoints'));
    dash.sheets.slice().sort().forEach(n => { vps.appendChild(doc.createElement('viewpoint')).setAttribute('name', n); });
    w.appendChild(doc.createElement('active')).setAttribute('id', '-1');
    w.appendChild(doc.createElement('simple-id')).setAttribute('uuid', guid('window|' + title));
    return serialize(doc);
  };

  YLW.pbiDashboard = function (files, report, page, visualIds, dash) {
    const out = {};
    const pdir = `${report}definition/pages/${page}/`;
    const keep = new Map(dash.tiles.map((t, i) => [visualIds[t], i]));
    Object.entries(files).forEach(([k, v]) => {
      if (!k.startsWith(pdir + 'visuals/')) { out[k] = v; return; }
      const vid = k.slice((pdir + 'visuals/').length).split('/')[0];
      if (!keep.has(vid)) return;
      const i = keep.get(vid), [sx, sy, sw, sh] = dash.slots[i];
      const j = JSON.parse(v);
      const PW = 1280, PH = 720, P = 16, TOP = 16, G = 8, W = PW - 2 * P, H = PH - TOP - P;
      j.position = {x: P + Math.round(sx * W) + G / 2, y: TOP + Math.round(sy * H) + G / 2, z: i * 1000,
        width: Math.round(sw * W) - G, height: Math.round(sh * H) - G, tabOrder: i * 1000};
      out[k] = JSON.stringify(j, null, 2) + '\n';
    });
    const pj = JSON.parse(out[pdir + 'page.json']);
    pj.displayName = (dash.title || '').trim() || 'Dashboard';
    out[pdir + 'page.json'] = JSON.stringify(pj, null, 2) + '\n';
    const pages = JSON.parse(out[`${report}definition/pages/pages.json`]);
    // the laid-out page opens first only when something is on it; an empty layout leaves the model's own first page (C103-F08)
    if (dash.tiles.length) pages.activePageName = page;
    out[`${report}definition/pages/pages.json`] = JSON.stringify(pages, null, 2) + '\n';
    return out;
  };

  // ------------------------------------------------------------------------------------------- zip (stored)
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  const crc32 = b => { let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xFF] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; };
  // put back what P1b's _read set aside: a byte-order mark and the file's own line ends ({path: [bom, nl]})
  YLW.eol = function (files, eol) {
    const out = Object.assign({}, files);
    Object.entries(eol || {}).forEach(([k, [bom, nl]]) => { if (k in out) out[k] = (bom ? '\ufeff' : '') + (nl === '\n' ? out[k] : out[k].split('\n').join(nl)); });
    return out;
  };
  YLW.zip = function (files) {
    const parts = [], central = []; let off = 0;
    const DATE = ((2026 - 1980) << 9) | (12 << 5) | 6, TIME = 0;
    Object.keys(files).sort().forEach(name => {
      const data = typeof files[name] === 'string' ? utf8(files[name]) : files[name];
      const nb = utf8(name), crc = crc32(data);
      const h = new DataView(new ArrayBuffer(30));
      h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, 0, true);
      h.setUint16(10, TIME, true); h.setUint16(12, DATE, true); h.setUint32(14, crc, true); h.setUint32(18, data.length, true);
      h.setUint32(22, data.length, true); h.setUint16(26, nb.length, true); h.setUint16(28, 0, true);
      parts.push(new Uint8Array(h.buffer), nb, data);
      const c = new DataView(new ArrayBuffer(46));
      c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(10, 0, true);
      c.setUint16(12, TIME, true); c.setUint16(14, DATE, true); c.setUint32(16, crc, true); c.setUint32(20, data.length, true); c.setUint32(24, data.length, true);
      c.setUint16(28, nb.length, true); c.setUint32(42, off, true);
      central.push(new Uint8Array(c.buffer), nb);
      off += 30 + nb.length + data.length;
    });
    const csize = central.reduce((s, x) => s + x.length, 0), n = Object.keys(files).length;
    const e = new DataView(new ArrayBuffer(22));
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, n, true); e.setUint16(10, n, true); e.setUint32(12, csize, true); e.setUint32(16, off, true);
    const all_ = parts.concat(central, [new Uint8Array(e.buffer)]);
    const out = new Uint8Array(all_.reduce((s, x) => s + x.length, 0)); let p = 0;
    all_.forEach(x => { out.set(x, p); p += x.length; });
    return out;
  };

  root.YLW = YLW;
  if (typeof module !== 'undefined') module.exports = YLW;
})(typeof window !== 'undefined' ? window : globalThis);
