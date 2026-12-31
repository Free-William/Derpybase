// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Zero-dependency Node verification + live mutation check for dash/watch.js, dash/watch.css, and dash/watch_words.csv.
// Covers B17 r15 cross-mark West label (W1), B17 r16 full 32-case semantic-origin preservation across replacement tiles,
// colliding-caption qualifiers, second-reconnect comparison against original, return to region East after reload,
// dash.js JSON data-cfk keys, unverified-origin handling for older rebound/legacy rows, B17 r17 per-tile applied
// cross-filter scope + separate slicer tracking + dimension-name preservation + order invariance + reload persistence +
// unknown legacy/corrupt scope flagging + human-readable filter reasons (W4), negative currency parsing (W2),
// tile-level filter bindings (W3), pending rebind cleanup & reversibility (W5), corrupt localStorage resilience (W6),
// watch.css focus/rebind/unverified/scope-unknown styles (W7), and watch_words.csv parity (U6).
// Run: node semantic-layer/ux/dash/test_watch_rebind.js
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm'), assert = require('node:assert/strict');

const DASH = __dirname;
const WATCH_JS = fs.readFileSync(path.join(DASH, 'watch.js'), 'utf8');
const WATCH_CSS = fs.readFileSync(path.join(DASH, 'watch.css'), 'utf8');

function parseCsv(text) {
  const lines = text.trim().split(/\r?\n/);
  const hdr = lines[0].split(',');
  return lines.slice(1).map(line => {
    const out = [], cur = []; let inQ = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"' && line[i + 1] === '"') { cur.push('"'); i++; }
      else if (ch === '"') inQ = !inQ;
      else if (ch === ',' && !inQ) { out.push(cur.join('')); cur.length = 0; }
      else cur.push(ch);
    }
    out.push(cur.join(''));
    return Object.fromEntries(hdr.map((k, i) => [k, out[i] ?? '']));
  });
}

const WORDS_ROWS = parseCsv(fs.readFileSync(path.join(DASH, 'watch_words.csv'), 'utf8'));
const REBIND_CASES = parseCsv(fs.readFileSync(path.join(DASH, 'watch_rebind.csv'), 'utf8'));
const REPLAY_CASES = parseCsv(fs.readFileSync(path.join(DASH, 'watch_replay.csv'), 'utf8'));
const SCOPE_CASES = parseCsv(fs.readFileSync(path.join(DASH, 'watch_scope.csv'), 'utf8'));

const DIM_MAP = {
  payer: {member_month: true, claim_event: true, claim_held: true},
  plan: {member_month: true, claim_event: true},
  year: {member_month: true, claim_event: true, claim_held: true},
  month: {member_month: true, claim_event: true, claim_held: true, intake: true}
};
const MEAS_MAP = {pmpm: ['claim_event', 'member_month'], paid_amount: ['claim_event'], intake_rows: ['intake']};
const MEMBER_FACTS = ['member_month', 'claim_event', 'claim_held'];
const KEY_ATTRS_MAP = {payer: 'Payer', plan: 'Plan', year: 'Year', month: 'Month'};
const RANGE_DOMAINS = {
  year: ['2023', '2024', '2025'],
  month: ['2024-01', '2024-02', '2024-03', '2024-06', '2025-01', '2025-02', '2025-03']
};

function makeDashPlanner(state, custom) {
  const DS = {};
  const dims = (custom && custom.dims) || DIM_MAP;
  const meas = (custom && custom.meas) || MEAS_MAP;
  const domains = (custom && custom.domains) || RANGE_DOMAINS;
  DS.factsOf = spec => [...new Set((spec.vals || []).flatMap(v => meas[v] || []))];
  DS.reach = (spec, d) => {
    const facts = DS.factsOf(spec), miss = facts.filter(f => !(dims[d] && dims[d][f]));
    return {ok: facts.length > 0 && !miss.length, miss, none: !facts.length};
  };
  DS.active = s => {
    if (!s || !s.dim) return false;
    if (domains[s.dim]) {
      const v = domains[s.dim];
      return !!(s.lo && s.hi) && v.length > 0 && (s.lo > v[0] || s.hi < v[v.length - 1]);
    }
    return !!((s.values && s.values.length) || (s.lo && s.hi) || (s.from && s.to));
  };
  DS.focus = F => {
    F = F === undefined ? state.dashFocus : F;
    if (!F) return null;
    if (F.kind === 'members' || (!F.picks && F.attr && KEY_ATTRS_MAP[F.attr])) {
      if (!KEY_ATTRS_MAP[F.attr]) return null;
      const values = (F.values || [F.value]).filter(v => v != null).map(String);
      return values.length ? {kind: 'members', attr: F.attr, values, label: F.label || null, dims: [F.attr], src: F.src} : null;
    }
    if (F.picks && F.picks.length) {
      return {kind: 'rows', picks: F.picks, dims: [...new Set(F.picks.flatMap(p => Object.keys(p)))], src: F.src};
    }
    return null;
  };
  DS.plan = spec => {
    const out = {filters: [], on: [], notOn: [], held: [], cf: null, src: false, cfNot: null};
    for (const s of state.slicers || []) {
      if (!DS.active(s)) continue;
      const r = DS.reach(spec, s.dim);
      if (r.ok) { out.filters.push('dsl:' + s.dim); out.on.push(s.dim); }
      else out.notOn.push({dim: s.dim, miss: r.miss, none: r.none});
    }
    const f = DS.focus();
    if (f && f.kind === 'rows') {
      if (f.src != null && spec.id === f.src) out.src = true;
      else {
        const bad = f.dims.map(d => [d, DS.reach(spec, d)]).filter(x => !x[1].ok);
        if (bad.length) out.cfNot = {dims: bad.map(x => x[0])};
        else { out.cf = f; out.filters.push('dsl:cf'); }
      }
    } else if (f && f.kind === 'members') {
      if (f.src != null && spec.id === f.src) out.src = true;
      else {
        const facts = DS.factsOf(spec), miss = facts.filter(x => !MEMBER_FACTS.includes(x));
        if (!facts.length || miss.length) out.cfNot = {dims: [f.attr], miss, members: true};
        else out.cf = f;
      }
    }
    return out;
  };
  return DS;
}

function parseSlicersSpec(spec) {
  if (!spec || spec === 'none') return [];
  return spec.split(';').map(part => {
    const [dim, rhs] = part.split('=');
    if (rhs.includes('..')) {
      const [lo, hi] = rhs.split('..');
      return {dim, lo, hi};
    }
    return {dim, values: rhs.split('|')};
  });
}

function parseFocusSpec(spec) {
  if (!spec || spec === 'none') return null;
  if (spec.startsWith('rows-multi:')) {
    const rest = spec.slice('rows-multi:'.length);
    const idx = rest.indexOf(':');
    const src = rest.slice(0, idx), pickStr = rest.slice(idx + 1);
    const picks = pickStr.split(';').map(p => Object.fromEntries(p.split('&').map(kv => kv.split('='))));
    return {src, picks};
  }
  if (spec.startsWith('rows:')) {
    const [, src, kv] = spec.split(':');
    const [d, v] = kv.split('=');
    return {src, picks: [{[d]: v}]};
  }
  if (spec.startsWith('members:')) {
    const parts = spec.split(':');
    const src = parts[1], [attr, vals] = parts[2].split('='), label = parts.slice(3).join(':');
    const values = vals.split('|');
    return {kind: 'members', src, attr, values, value: values[0], label};
  }
  throw new Error('Unknown focus spec: ' + spec);
}

function esc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function makeEnv(src, init) {
  let saved = init.saved === undefined ? null : init.saved;
  let box = null, liveEl = null;
  const timers = [];
  const state = init.state;
  const tiles = init.tiles;
  const menu = {sel: '#tiles .tile[data-ti]', of: () => ({items: ['-']})};
  const window = {DOCK: {MENUS: [menu]}, DASH: init.DASH || {}, WATCH_WORDS: init.useWords ? WORDS_ROWS : undefined};
  const document = {
    readyState: 'complete',
    querySelector: s => s === '#watchlive' ? liveEl : null,
    querySelectorAll: s => s === '#tiles .tile[data-ti]' ? tiles : [],
    body: {appendChild(el) { if (el.id === 'watchbox') box = el; if (el.id === 'watchlive') liveEl = el; }},
    createElement(tag) {
      return {
        tag,
        classList: {toggle() {}, add() {}, remove() {}},
        setAttribute() {},
        querySelector() { return {setAttribute() {}, focus() {}}; },
        addEventListener(k, f) { this[k] = f; },
        textContent: '',
        innerHTML: ''
      };
    }
  };
  const localStorage = {getItem: () => saved, setItem: (k, v) => { saved = v; }};
  vm.runInNewContext(src, {
    state, window, document, esc, KEY_ATTRS: init.KEY_ATTRS || KEY_ATTRS_MAP,
    setTimeout: fn => { timers.push(fn); },
    clearTimeout() {},
    matchMedia: () => ({matches: true}),
    MutationObserver: class { observe() {} },
    localStorage
  });
  const flush = () => { while (timers.length) timers.shift()(); };
  return {
    watch: window.WATCH,
    getBox: () => box,
    getSaved: () => saved,
    getLive: () => { flush(); return liveEl && liveEl.textContent; },
    menu,
    choose: (tile, mark) => menu.of(tile, mark).items[0].run(),
    clickRebind: id => box.click({target: {closest: () => ({dataset: {wbind: id}})}}),
    flush
  };
}

function mkTile(ti, title, marks, cutoffText) {
  const tile = {
    dataset: {ti: String(ti)},
    textContent: cutoffText || 'CUT-2024-03',
    scrollIntoView() {},
    classList: {add() {}, remove() {}},
    querySelector: s => s === 'h5' ? {textContent: title} : null,
    querySelectorAll: s => s === '[data-cfk]' ? marks : []
  };
  for (const m of marks) m._tile = tile;
  return tile;
}

function mkMark(cfk, aria, txt) {
  const m = {
    dataset: {cfk},
    textContent: txt || '',
    classList: {add() {}, remove() {}},
    getAttribute: k => k === 'aria-label' ? aria : null,
    closest: s => s === '[data-cfk]' ? m : s === '#tiles .tile[data-ti]' ? m._tile : null
  };
  return m;
}

function runChecks(src, css) {
  let checks = 0;
  const ok = (cond, msg) => { if (!cond) throw new Error(msg); checks++; };

  // 1. watch_words.csv <-> inline DEF_W parity (zero drift without embed.py)
  {
    const envNoRows = makeEnv(src, {state: {dashboardId: 'D', dash: []}, tiles: [], useWords: false});
    const envRows = makeEnv(src, {state: {dashboardId: 'D', dash: []}, tiles: [], useWords: true});
    const csvMap = Object.fromEntries(WORDS_ROWS.map(r => [r.key, r.text]));
    ok(Object.keys(csvMap).length >= 40, 'watch_words.csv has all 40 word rows');
    assert.deepEqual(Object.assign({}, envNoRows.watch.WORDS), csvMap, 'watch.js inline fallback matches watch_words.csv');
    assert.deepEqual(Object.assign({}, envRows.watch.WORDS), csvMap, 'watch.js loaded WATCH_WORDS matches watch_words.csv');
    checks += 2;
  }

  // 2. Row-driven 32-case B17 r16 matrix + renamed + XSS (verified both immediately after rebind AND after reload)
  for (const c of REBIND_CASES) {
    const mE = mkMark('East', 'East: $10');
    const tile = mkTile(0, 'Paid', [mE], 'CUT-1');
    const state = {dashboardId: 'D', dash: [{id: 'original', rows: ['region'], vals: ['paid'], filters: [], vfil: [], keyset: []}], cutoff: 'CUT-1'};
    let app = makeEnv(src, {state, tiles: [tile], useWords: true});
    app.choose(tile, mE);
    const pin = JSON.parse(app.getSaved())[0];
    state.dash[0] = {
      id: 'replacement',
      rows: [c.dimension],
      vals: [c.measure],
      filters: c.scope === 'inpatient' ? ['inpatient'] : [],
      vfil: [], keyset: []
    };
    const mT = mkMark(c.target, `${c.target}: ${c.value}`); mT._tile = tile;
    tile.querySelectorAll = () => [mT];
    app.watch.paint();
    ok(app.getBox().innerHTML.includes('tile missing or changed'), `${c.case}: missing tile reported`);
    app.clickRebind(pin.id);
    app.choose(tile, mT);
    const phases = c.phase === 'reloaded' ? ['rebound', 'reloaded'] : ['rebound'];
    for (const ph of phases) {
      if (ph === 'reloaded') app = makeEnv(src, {state, tiles: [tile], saved: app.getSaved(), useWords: true});
      const row = JSON.parse(app.getSaved())[0];
      for (const k of ['id', 'what', 'value', 'at', 'cutoff', 'filters']) assert.equal(row[k], pin[k], `${c.case}/${ph}: ${k}`);
      assert.deepEqual(row.origin, pin.origin, `${c.case}/${ph}: immutable origin preserved`);
      assert.equal(row.target, c.target);
      const html = app.getBox().innerHTML;
      const gotLabel = html.match(/watch-what">([^<]+)/)[1];
      const gotStatus = html.match(/watch-(?:same|now|rebound|unverified)">([^<]+)/)[1];
      assert.equal(gotLabel, c.expect_label, `${c.case}/${ph}: label`);
      assert.equal(gotStatus, c.expect_status, `${c.case}/${ph}: status`);
      if (c.forbid_same_now === 'true') ok(!html.includes('same now'), `${c.case}/${ph}: must not say same now`);
      const hasBind = html.includes(`data-wbind="${pin.id}"`);
      assert.equal(hasBind, c.rebind_visible === 'true', `${c.case}/${ph}: rebind button visibility`);
      if (c.target.includes('<')) ok(!html.includes('<img'), `${c.case}/${ph}: target HTML-escaped`);
      checks += 3;
    }
  }

  // 3. Indistinguishability test (B17 r16): region East vs plan East both reconnected to replacement plan East
  {
    function pinAndReconnect(startDim, useJsonKey) {
      const k0 = useJsonKey ? JSON.stringify({[startDim]: 'East'}) : 'East';
      const k1 = useJsonKey ? JSON.stringify({plan: 'East'}) : 'East';
      const m0 = mkMark(k0, 'East: $10');
      const tile = mkTile(0, 'Paid', [m0], 'CUT-1');
      const state = {dashboardId: 'D', dash: [{id: 'orig', rows: [startDim], vals: ['paid'], filters: [], vfil: [], keyset: []}], cutoff: 'CUT-1'};
      let app = makeEnv(src, {state, tiles: [tile], useWords: true});
      app.choose(tile, m0);
      const pinId = app.watch.rows()[0].id;
      state.dash[0] = {id: 'rep', rows: ['plan'], vals: ['paid'], filters: [], vfil: [], keyset: []};
      const m1 = mkMark(k1, 'East: $10'); m1._tile = tile; tile.querySelectorAll = () => [m1];
      app.watch.paint();
      app.clickRebind(pinId);
      app.choose(tile, m1);
      app = makeEnv(src, {state, tiles: [tile], saved: app.getSaved(), useWords: true});
      const row = JSON.parse(app.getSaved())[0];
      return {row, html: app.getBox().innerHTML};
    }
    for (const useJsonKey of [false, true]) {
      const fromRegion = pinAndReconnect('region', useJsonKey);
      const fromPlan = pinAndReconnect('plan', useJsonKey);
      // Even holding id and at fixed, saved rows MUST remain distinct via origin
      const norm = r => Object.assign({}, r, {id: 'fixed', at: 'fixed'});
      assert.notDeepEqual(norm(fromRegion.row), norm(fromPlan.row), `saved rows distinct (jsonKey=${useJsonKey})`);
      ok(fromRegion.html.includes('Pinned East (region)') && fromRegion.html.includes('Connected to East (plan): $10') && !fromRegion.html.includes('same now') && fromRegion.html.includes('data-wbind='), `region->plan stays connected after reload (jsonKey=${useJsonKey})`);
      ok(fromPlan.html.includes('>East<') && fromPlan.html.includes('same now') && !fromPlan.html.includes('data-wbind='), `plan->plan compares cleanly after reload (jsonKey=${useJsonKey})`);
    }
  }

  // 4. Multi-hop reconnects compared against ORIGINAL + returning to region East after reload
  {
    const m0 = mkMark('{"region":"East"}', 'East: $10');
    const tile = mkTile(0, 'Paid', [m0], 'CUT-1');
    const state = {dashboardId: 'D', dash: [{id: 't1', rows: ['region'], vals: ['paid'], filters: [], vfil: [], keyset: []}], cutoff: 'CUT-1'};
    let app = makeEnv(src, {state, tiles: [tile], useWords: true});
    app.choose(tile, m0);
    const pin = app.watch.rows()[0];
    // Mutating tile arrays in place must NOT mutate saved origin
    state.dash[0].rows.push('MUTATED');
    assert.deepEqual(Array.from(app.watch.rows()[0].origin.rows), ['region'], 'origin is deep-cloned and immutable');
    // Rebind #1: plan East $10, then reload
    state.dash[0] = {id: 't2', rows: ['plan'], vals: ['paid'], filters: [], vfil: [], keyset: []};
    const mPlan = mkMark('{"plan":"East"}', 'East: $10'); mPlan._tile = tile; tile.querySelectorAll = () => [mPlan];
    app.watch.paint();
    app.clickRebind(pin.id);
    app.choose(tile, mPlan);
    app = makeEnv(src, {state, tiles: [tile], saved: app.getSaved(), useWords: true});
    ok(app.getBox().innerHTML.includes('Pinned East (region)') && app.getBox().innerHTML.includes('Connected to East (plan): $10'), 'hop 1 persisted after reload');
    // Rebind #2 (after reload): plan cost inpatient East $99 -> compared against ORIGINAL (region, paid, all), NOT hop 1 (plan, paid, all)
    state.dash[0] = {id: 't3', rows: ['plan'], vals: ['cost'], filters: ['inpatient'], vfil: [], keyset: []};
    const mHop2 = mkMark('{"plan":"East"}', 'East: $99'); mHop2._tile = tile; tile.querySelectorAll = () => [mHop2];
    app.watch.paint();
    app.clickRebind(pin.id);
    app.choose(tile, mHop2);
    app = makeEnv(src, {state, tiles: [tile], saved: app.getSaved(), useWords: true});
    ok(app.getBox().innerHTML.includes('Pinned East (region · paid · all)') && app.getBox().innerHTML.includes('Connected to East (plan · cost · inpatient): $99'), 'hop 2 compares against original after reload');
    // Rebind #3 (after reload): return to region paid all East $10 on replacement tile t4 -> restores comparability
    state.dash[0] = {id: 't4', rows: ['region'], vals: ['paid'], filters: [], vfil: [], keyset: []};
    const mBack = mkMark('{"region":"East"}', 'East: $10'); mBack._tile = tile; tile.querySelectorAll = () => [mBack];
    app.watch.paint();
    app.clickRebind(pin.id);
    app.choose(tile, mBack);
    ok(app.getBox().innerHTML.includes('>East<') && app.getBox().innerHTML.includes('same now') && !app.getBox().innerHTML.includes('data-wbind='), 'return to region East restores same now');
    // Reload again after returning -> stays comparable
    app = makeEnv(src, {state, tiles: [tile], saved: app.getSaved(), useWords: true});
    ok(app.getBox().innerHTML.includes('>East<') && app.getBox().innerHTML.includes('same now') && !app.getBox().innerHTML.includes('data-wbind='), 'return to region East persists across reload');
    // Return at $99 -> now $99
    mBack.getAttribute = () => 'East: $99';
    app.watch.paint();
    ok(app.getBox().innerHTML.includes('>East<') && app.getBox().innerHTML.includes('now $99') && !app.getBox().innerHTML.includes('data-wbind='), 'returned region East compares updated $99');
  }

  // 5. Additional semantic collisions: aggregation, cross-dashboard, vfil/keyset scope, key-only collision, canonical JSON key order
  {
    // Aggregation change on replacement tile with same caption East
    const m0 = mkMark('East', 'East: $10');
    const tile = mkTile(0, 'Paid', [m0], 'CUT-1');
    const state = {dashboardId: 'D1', dash: [{id: 't1', rows: ['region'], vals: ['paid'], agg: {paid: 'sum'}, filters: [], vfil: [], keyset: []}], cutoff: 'CUT-1'};
    let app = makeEnv(src, {state, tiles: [tile], useWords: true});
    app.choose(tile, m0);
    const pin = app.watch.rows()[0];
    state.dash[0] = {id: 't2', rows: ['region'], vals: ['paid'], agg: {paid: 'avg'}, filters: [], vfil: [], keyset: []};
    app.watch.paint();
    app.clickRebind(pin.id);
    app.choose(tile, m0);
    ok(app.getBox().innerHTML.includes('Pinned East (sum(paid))') && app.getBox().innerHTML.includes('Connected to East (avg(paid)): $10') && !app.getBox().innerHTML.includes('same now'), 'agg difference qualifies colliding caption');
    // Cross-dashboard change with same caption East
    state.dashboardId = 'D2';
    state.dash[0] = {id: 't3', rows: ['region'], vals: ['paid'], agg: {paid: 'sum'}, filters: [], vfil: [], keyset: []};
    app.watch.paint();
    app.clickRebind(pin.id);
    app.choose(tile, m0);
    ok(app.getBox().innerHTML.includes('Pinned East (dashboard D1)') && app.getBox().innerHTML.includes('Connected to East (dashboard D2): $10'), 'dashboard difference qualifies colliding caption');
    // vfil & keyset tile scope collision with same caption East + XSS in dimension name
    state.dashboardId = 'D1';
    state.dash[0] = {id: 't3v', rows: ['region'], vals: ['paid'], agg: {paid: 'sum'}, filters: [], vfil: [{col: 'paid', op: 'gt', val: 100}], keyset: []};
    app.watch.paint();
    app.clickRebind(pin.id);
    app.choose(tile, m0);
    ok(app.getBox().innerHTML.includes('Pinned East (all)') && app.getBox().innerHTML.includes('Connected to East (paid gt 100): $10'), 'vfil scope qualifies colliding caption');
    state.dash[0] = {id: 't3k', rows: ['<img src=x>'], vals: ['paid'], agg: {paid: 'sum'}, filters: [], vfil: [], keyset: [{op: 'AND', attr: 'payer', value: 'P1'}]};
    app.watch.paint();
    app.clickRebind(pin.id);
    app.choose(tile, m0);
    ok(app.getBox().innerHTML.includes('&lt;img src=x&gt;') && !app.getBox().innerHTML.includes('<img') && app.getBox().innerHTML.includes('payer = P1'), 'keyset scope qualified and dimension HTML-escaped');
    // Same semantics + same caption East, ONLY key differs
    state.dashboardId = 'D1';
    state.dash[0] = {id: 't4', rows: ['region'], vals: ['paid'], agg: {paid: 'sum'}, filters: [], vfil: [], keyset: []};
    const mKey = mkMark('{"region":"East","tier":"B"}', 'East: $10'); mKey._tile = tile; tile.querySelectorAll = () => [mKey];
    app.watch.paint();
    app.clickRebind(pin.id);
    app.choose(tile, mKey);
    ok(app.getBox().innerHTML.includes('Pinned East (key East)') && app.getBox().innerHTML.includes('Connected to East (key {&quot;region&quot;:&quot;East&quot;,&quot;tier&quot;:&quot;B&quot;}): $10'), 'key-only collision qualifies both keys');
    // Canonical JSON key order equality ({"b":"2","a":"1"} === {"a":"1","b":"2"})
    const mJ1 = mkMark('{"region":"East","month":"2024-01"}', 'East: $10');
    const tileJ = mkTile(0, 'Paid', [mJ1], 'CUT-1');
    const stJ = {dashboardId: 'D1', dash: [{id: 'j1', rows: ['region', 'month'], vals: ['paid'], filters: [], vfil: [], keyset: []}], cutoff: 'CUT-1'};
    const appJ = makeEnv(src, {state: stJ, tiles: [tileJ], useWords: true});
    appJ.choose(tileJ, mJ1);
    const pinJ = appJ.watch.rows()[0];
    stJ.dash[0].id = 'j2';
    const mJ2 = mkMark('{"month":"2024-01","region":"East"}', 'East: $10'); mJ2._tile = tileJ; tileJ.querySelectorAll = () => [mJ2];
    appJ.watch.paint();
    appJ.clickRebind(pinJ.id);
    appJ.choose(tileJ, mJ2);
    ok(appJ.getBox().innerHTML.includes('>East<') && appJ.getBox().innerHTML.includes('same now') && !appJ.getBox().innerHTML.includes('data-wbind='), 'reordered JSON data-cfk key treated as same mark');
  }

  // 6. Older rows with target and no recoverable origin -> Unverified connection
  {
    const mE = mkMark('East', 'East: $10');
    const tile = mkTile(0, 'Paid', [mE], 'CUT-1');
    const state = {dashboardId: 'D', dash: [{id: 'rep', rows: ['plan'], vals: ['paid'], filters: [], vfil: [], keyset: []}], cutoff: 'CUT-1'};
    const b8 = JSON.stringify(['D', 'rep', ['plan'], ['paid'], [null], [], [], []]);
    // 6a. Older r15 rebound row (has target='East', no origin) at $10 and $99
    const oldRebound = JSON.stringify([{id: 'old-r15', binding: b8, tile: 'Paid', key: 'East', what: 'East', target: 'East', value: '$10', cutoff: 'CUT-1', filters: '', at: '2026-12-31 17:00'}]);
    let app = makeEnv(src, {state, tiles: [tile], saved: oldRebound, useWords: true});
    let html = app.getBox().innerHTML;
    ok(html.includes('Pinned East') && html.includes('Unverified connection to East: $10') && !html.includes('same now') && html.includes('data-wbind="old-r15"'), 'older rebound row with target and no origin shows unverified at $10');
    mE.getAttribute = () => 'East: $99';
    app.watch.paint();
    html = app.getBox().innerHTML;
    ok(html.includes('Unverified connection to East: $99') && !html.includes('now $99') && html.includes('data-wbind="old-r15"'), 'older rebound row shows unverified at $99');
    // Jump announces unverified connection
    app.watch.jump('old-r15');
    const jMsg = app.getLive();
    ok(jMsg.includes('unverified connection') && jMsg.includes('pinned East'), 'jump announces unverified connection: ' + jMsg);
    // Hidden under filters names target with unverified wording
    tile.querySelectorAll = () => [];
    app.watch.paint();
    ok(/Unverified connection to East: not drawn under today(?:'|&#39;)s filters/.test(app.getBox().innerHTML), 'hidden unverified watch names target');
    // Rebinding an unverified row again keeps it unverified (never invents an origin)
    const mE2 = mkMark('East', 'East: $10'); mE2._tile = tile; tile.querySelectorAll = () => [mE2];
    state.dash[0] = {id: 'rep2', rows: ['region'], vals: ['paid'], filters: [], vfil: [], keyset: []};
    app.watch.paint();
    app.clickRebind('old-r15');
    app.choose(tile, mE2);
    ok(app.getBox().innerHTML.includes('Unverified connection to East: $10') && !app.getBox().innerHTML.includes('same now') && !app.watch.rows()[0].origin, 'rebinding unverified row stays unverified');
    // 6b. Pre-PR222 legacy row (no binding, no origin, no target) -> choose a tile, then unverified after manual Rebind
    const legacy = JSON.stringify([{id: 'old-leg', tile: 'Paid', value: '$10', what: 'East', key: 'East', filters: '', at: 'then', cutoff: 'CUT-old'}]);
    app = makeEnv(src, {state, tiles: [tile], saved: legacy, useWords: true});
    ok(app.getBox().innerHTML.includes('choose a tile to reconnect'), 'legacy row prompts reconnect');
    app.clickRebind('old-leg');
    app.choose(tile, mE2);
    const legRow = app.watch.rows()[0];
    ok(legRow.binding && legRow.value === '$10' && legRow.at === 'then' && legRow.cutoff === 'CUT-old', 'legacy row keeps snapshot after manual rebind');
    ok(app.getBox().innerHTML.includes('Unverified connection to East: $10') && !app.getBox().innerHTML.includes('same now') && app.getBox().innerHTML.includes('data-wbind="old-leg"'), 'legacy row stays unverified after rebind');
    // 6c. Older PR222 5-element binding (no tile scope recorded, no target) -> stays unverified after rebind
    const b5 = JSON.stringify(['D', 'old-t', ['region'], ['paid'], [null]]);
    const old5 = JSON.stringify([{id: 'old-5', binding: b5, tile: 'Paid', key: 'East', what: 'East', value: '$10', filters: '', at: 'then', cutoff: 'CUT-old'}]);
    app = makeEnv(src, {state, tiles: [tile], saved: old5, useWords: true});
    ok(app.getBox().innerHTML.includes('tile missing or changed'), '5-element binding asks to rebind');
    app.clickRebind('old-5');
    app.choose(tile, mE2);
    ok(app.getBox().innerHTML.includes('Unverified connection to East: $10') && !app.getBox().innerHTML.includes('same now'), '5-element binding without tile scope stays unverified after rebind');
    // 6d. Never-rebound 8-element row (no target, no origin, full 8-element binding) -> faithfully recovers origin on first rebind
    const b8Orig = JSON.stringify(['D', 'orig-8', ['region'], ['paid'], [null], [], [], []]);
    const old8 = JSON.stringify([{id: 'old-8', binding: b8Orig, tile: 'Paid', key: 'East', what: 'East', value: '$10', filters: '', at: 'then', cutoff: 'CUT-1'}]);
    state.dash[0] = {id: 'rep-plan', rows: ['plan'], vals: ['paid'], filters: [], vfil: [], keyset: []};
    app = makeEnv(src, {state, tiles: [tile], saved: old8, useWords: true});
    app.clickRebind('old-8');
    app.choose(tile, mE2);
    ok(app.getBox().innerHTML.includes('Pinned East (region)') && app.getBox().innerHTML.includes('Connected to East (plan): $10') && app.watch.rows()[0].origin.rows[0] === 'region', 'never-rebound 8-element row recovers origin cleanly');
    // 6e. Corrupt origin object with target -> fails closed to unverified
    const badOrig = JSON.stringify([{id: 'bad-o', binding: b8, origin: {rows: 'nope'}, tile: 'Paid', key: 'East', what: 'East', target: 'East', value: '$10', filters: '', at: 'then', cutoff: 'CUT-1'}]);
    state.dash[0] = {id: 'rep', rows: ['plan'], vals: ['paid'], filters: [], vfil: [], keyset: []};
    app = makeEnv(src, {state, tiles: [tile], saved: badOrig, useWords: true});
    ok(app.getBox().innerHTML.includes('Unverified connection to East: $10') && !app.getBox().innerHTML.includes('same now'), 'corrupt origin fails closed to unverified');
  }

  // 7. Rebind reversibility: cross-mark East -> West -> back to East + jump + hidden target
  {
    const mE = mkMark('East', 'East: $10');
    const tile = mkTile(0, 'Paid', [mE], 'CUT-1');
    const state = {dashboardId: 'D', dash: [{id: 't1', rows: ['region'], vals: ['paid'], filters: [], vfil: [], keyset: []}], cutoff: 'CUT-1'};
    const app = makeEnv(src, {state, tiles: [tile], useWords: true});
    app.choose(tile, mE);
    const pin = app.watch.rows()[0];
    state.dash[0].id = 't2';
    const mW = mkMark('West', 'West: $99'); mW._tile = tile;
    tile.querySelectorAll = () => [mW];
    app.watch.paint();
    app.clickRebind(pin.id);
    app.choose(tile, mW);
    ok(app.getBox().innerHTML.includes('Connected to West: $99'), 'cross-mark connected');
    app.watch.jump(pin.id);
    const jumpMsg = app.getLive();
    ok(jumpMsg.includes('West') && jumpMsg.includes('pinned East'), 'jump announces target and pinned label: ' + jumpMsg);
    tile.querySelectorAll = () => [];
    app.watch.paint();
    ok(/Connected to West: not drawn under today(?:'|&#39;)s filters/.test(app.getBox().innerHTML), 'hidden cross-mark names target');
    const mE2 = mkMark('East', 'East: $15'); mE2._tile = tile;
    tile.querySelectorAll = () => [mW, mE2];
    app.watch.paint();
    app.clickRebind(pin.id);
    app.choose(tile, mE2);
    const html = app.getBox().innerHTML;
    ok(html.includes('>East<') && html.includes('now $15') && !html.includes('Connected to') && !html.includes('data-wbind'), 'rebound back to East cleanly');
  }

  // 8. Negative currency parsing (W2)
  {
    const tile = mkTile(0, 'Var', []);
    const app = makeEnv(src, {state: {dashboardId: 'D', dash: []}, tiles: [tile], useWords: true});
    assert.equal(app.watch.read(mkMark('v1', 'Variance: -$45.00', '')).value, '-$45.00');
    assert.equal(app.watch.read(mkMark('v2', 'Variance: $-45.00', '')).value, '$-45.00');
    assert.equal(app.watch.read(mkMark('v3', 'Variance: \u2212$45.00', '')).value, '\u2212$45.00');
    assert.equal(app.watch.read(mkMark('v4', '', 'Loss -$12.50')).value, '-$12.50');
    assert.equal(app.watch.read(mkMark('v5', '2024-01 · Bluebonnet, PMPM: $102.32, = Paid', '')).value, '$102.32');
    checks += 5;
  }

  // 9. Tile-level filters / vfil / keyset changes break binding (W3)
  for (const [field, val] of [['filters', ['inpatient']], ['vfil', [{col: 'paid', op: 'gt', val: 100}]], ['keyset', [{op: 'AND', attr: 'payer', value: 'P1'}]]]) {
    const mE = mkMark('East', 'East: $10');
    const tile = mkTile(0, 'Paid', [mE]);
    const state = {dashboardId: 'D', dash: [{id: 't1', rows: ['region'], vals: ['paid'], filters: [], vfil: [], keyset: []}]};
    const app = makeEnv(src, {state, tiles: [tile], useWords: true});
    app.watch.add(mE);
    state.dash[0][field] = val;
    mE.getAttribute = () => 'East: $4';
    app.watch.paint();
    const html = app.getBox().innerHTML;
    ok(html.includes('tile missing or changed') && !html.includes('now $4'), `tile ${field} change withholds comparison`);
  }

  // 10. B17 r17 per-tile applied cross-filter scope + separate slicer tracking + reload + unknown legacy/corrupt scope (W4)
  for (const c of SCOPE_CASES) {
    const baseSpec = c.tile_kind === 'intake'
      ? {id: 'A', rows: ['month'], vals: ['intake_rows'], filters: [], vfil: [], keyset: []}
      : {id: 'A', rows: ['region'], vals: ['pmpm'], filters: [], vfil: [], keyset: []};
    const mE = mkMark('East', 'East: $10');
    const tA = mkTile(0, 'Paid', [mE], 'CUT-1');
    const tB = mkTile(1, 'Other B', [], 'CUT-1');
    const tC = mkTile(2, 'Other C', [], 'CUT-1');
    const state = {
      dashboardId: 'D', cutoff: 'CUT-1',
      dash: [baseSpec, Object.assign({}, baseSpec, {id: 'B'}), Object.assign({}, baseSpec, {id: 'C'})],
      slicers: parseSlicersSpec(c.slicers_before),
      dashFocus: parseFocusSpec(c.focus_before)
    };
    const DASH = makeDashPlanner(state);
    let app = makeEnv(src, {state, tiles: [tA, tB, tC], DASH, useWords: true});
    app.watch.add(mE);
    state.slicers = parseSlicersSpec(c.slicers_after);
    state.dashFocus = parseFocusSpec(c.focus_after);
    mE.getAttribute = k => k === 'aria-label' ? `East: $${c.amount}` : null;
    if (c.reload === 'true') {
      app = makeEnv(src, {state, tiles: [tA, tB, tC], DASH, saved: app.getSaved(), useWords: true});
    } else if (c.reload === 'legacy') {
      const legacyRows = JSON.parse(app.getSaved());
      delete legacyRows[0].scope;
      app = makeEnv(src, {state, tiles: [tA, tB, tC], DASH, saved: JSON.stringify(legacyRows), useWords: true});
    } else if (c.reload === 'corrupt-cf') {
      const badRows = JSON.parse(app.getSaved());
      badRows[0].scope = {slicers: [], cf: {kind: 'bogus'}};
      app = makeEnv(src, {state, tiles: [tA, tB, tC], DASH, saved: JSON.stringify(badRows), useWords: true});
    } else if (c.reload === 'corrupt-slicers') {
      const badRows = JSON.parse(app.getSaved());
      badRows[0].scope = {slicers: [{dim: ''}], cf: null};
      app = makeEnv(src, {state, tiles: [tA, tB, tC], DASH, saved: JSON.stringify(badRows), useWords: true});
    } else {
      app.watch.paint();
    }
    const html = app.getBox().innerHTML;
    const obsDrift = html.includes('watch-drift');
    assert.equal(obsDrift, c.expected_drift === 'true', `${c.case}: drift mismatch (html=${html})`);
    ok(html.includes(c.expect_sub), `${c.case}: expected "${c.expect_sub}" in ${html}`);
    if (c.reload === 'legacy' || c.reload.startsWith('corrupt')) {
      ok(html.includes('watch-scope-unknown'), `${c.case}: uses watch-scope-unknown class`);
    }
    checks += 2;
  }

  // 10b. Multi-tile simultaneous watches, scope immutability, fallback without DASH.plan, dedup under changed scope, and rebind preserves pinned scope
  {
    const mA = mkMark('East', 'East: $10'), mB = mkMark('East', 'East: $20');
    const tA = mkTile(0, 'Tile A', [mA], 'CUT-1'), tB = mkTile(1, 'Tile B', [mB], 'CUT-1'), tC = mkTile(2, 'Tile C', [], 'CUT-1');
    const baseSpec = {id: 'A', rows: ['region'], vals: ['pmpm'], filters: [], vfil: [], keyset: []};
    const state = {
      dashboardId: 'D', cutoff: 'CUT-1',
      dash: [baseSpec, Object.assign({}, baseSpec, {id: 'B'}), Object.assign({}, baseSpec, {id: 'C'})],
      slicers: [], dashFocus: {src: 'A', picks: [{payer: 'P1'}]}
    };
    const DASH = makeDashPlanner(state);
    const app = makeEnv(src, {state, tiles: [tA, tB, tC], DASH, useWords: true});
    app.watch.add(mA);
    app.watch.add(mB);
    // In-place mutation of dashFocus / slicers must NOT mutate saved w.scope
    state.dashFocus.picks[0].payer = 'MUTATED';
    assert.equal(app.watch.rows()[1].scope.cf.picks[0].payer, 'P1', 'saved w.scope is deep-cloned and immutable');
    // Move selection to B: Tile A gains filter, Tile B loses filter
    state.dashFocus = {src: 'B', picks: [{payer: 'P1'}]};
    app.watch.paint();
    const itemsB = app.getBox().innerHTML.split('<li>').slice(1);
    ok(itemsB[0].includes('Payer filter now applies'), 'multi-tile: source A gains filter when selection moves to B');
    ok(itemsB[1].includes('Payer filter no longer applies'), 'multi-tile: target B loses filter when selection moves to B');
    // Pinning East on Tile A again now that its applied scope changed must succeed (not falsely rejected as duplicate)
    app.watch.add(mA);
    assert.equal(app.watch.rows().length, 3, 'different applied scope allows pinning second watch on same mark');
    // Move selection to C: Tile A still has filter drift, Tile B matches its pinned scope again (no drift!)
    state.dashFocus = {src: 'C', picks: [{payer: 'P1'}]};
    app.watch.paint();
    const itemsC = app.getBox().innerHTML.split('<li>').slice(1);
    ok(itemsC[0].includes('Payer filter now applies'), 'multi-tile: A still drifted under C');
    ok(!itemsC[1].includes('watch-drift'), 'multi-tile: B has no drift when selection moves from A to C');
    // Rebind must NOT overwrite pinned w.scope
    const pinB = app.watch.rows()[1];
    state.dash[1] = Object.assign({}, baseSpec, {id: 'B2'});
    state.dashFocus = {src: 'B2', picks: [{payer: 'P1'}]};
    app.watch.paint();
    app.clickRebind(pinB.id);
    app.watch.add(mB);
    assert.deepEqual(JSON.parse(JSON.stringify(app.watch.rows()[1].scope.cf.picks)), [{payer: 'P1'}], 'rebind preserves pinned w.scope');
    ok(app.getBox().innerHTML.split('<li>').slice(1)[1].includes('Payer filter no longer applies'), 'rebound watch still flags drift against pinned scope');

    // Fallback without DASH.plan: source-tile check + member focus + legacy attr/value focus still work
    const mF = mkMark('East', 'East: $10');
    const tF = mkTile(0, 'Paid', [mF], 'CUT-1');
    const stF = {dashboardId: 'D', cutoff: 'CUT-1', dash: [{id: 'A', rows: ['region'], vals: ['paid']}], slicers: [], dashFocus: {src: 'A', picks: [{payer: 'P1'}]}};
    const appF = makeEnv(src, {state: stF, tiles: [tF], DASH: {}, useWords: true});
    appF.watch.add(mF);
    assert.equal(appF.watch.rows()[0].scope.cf, null, 'fallback without DASH.plan treats source tile cf as null');
    stF.dashFocus = {src: 'B', picks: [{payer: 'P1'}]};
    appF.watch.paint();
    ok(appF.getBox().innerHTML.includes('Payer filter now applies'), 'fallback without DASH.plan detects source-to-target transition');
    stF.dashFocus = {attr: 'payer', value: 'BB'};
    appF.watch.paint();
    ok(appF.getBox().innerHTML.includes('Payer member filter now applies'), 'fallback handles legacy attr/value member focus');
    checks += 6;
  }

  // 10c. B17 r18 24-case slicer matrix (year/month lo-hi ranges + full-domain inactive + payer reorder + unreachable tile)
  //      + second pin after reload under shifted year range + unrelated-tile control + duplicate-dim active slicer pick
  {
    const r18Domains = {year: ['2023', '2024', '2025'], month: ['2025-01', '2025-02', '2025-03'], payer: ['P1', 'P2']};
    const r18Dims = {year: {claims: true}, month: {claims: true}, payer: {claims: true}};
    const r18Meas = {claims_paid: ['claims'], other_metric: ['other']};
    for (const [dim, v] of Object.entries(r18Domains)) {
      const mkS = (i, j) => dim === 'payer' ? {dim, values: i === null ? [] : i} : {dim, lo: v[i], hi: v[j]};
      const cases = dim === 'payer'
        ? [['change', mkS(['P1']), mkS(['P2']), true], ['reorder', mkS(v), mkS([...v].reverse()), false]]
        : [
            ['enter', null, mkS(0, 1), true],
            ['shift', mkS(0, 1), mkS(1, 2), true],
            ['reset', mkS(1, 2), mkS(0, 2), true],
            ['full', null, mkS(0, 2), false],
            ['same', mkS(1, 1), mkS(1, 1), false]
          ];
      for (const fact of ['claims', 'other']) {
        for (const [cname, sBefore, sAfter, claimsDrift] of cases) {
          const expectDrift = fact === 'claims' ? claimsDrift : false;
          const m = mkMark('East', 'East: $10');
          const tile = mkTile(0, fact === 'claims' ? 'Claims' : 'Other', [m], 'CUT-A');
          const st = {
            dashboardId: 'D', cutoff: 'CUT-A',
            dash: [{id: 'T1', rows: ['region'], vals: [fact === 'claims' ? 'claims_paid' : 'other_metric'], filters: [], vfil: [], keyset: []}],
            slicers: sBefore ? [sBefore] : [], dashFocus: null
          };
          const DASH = makeDashPlanner(st, {dims: r18Dims, meas: r18Meas, domains: {year: r18Domains.year, month: r18Domains.month}});
          const app = makeEnv(src, {state: st, tiles: [tile], DASH, useWords: true});
          app.watch.add(m);
          st.slicers = sAfter ? [sAfter] : [];
          app.watch.paint();
          assert.equal(app.getBox().innerHTML.includes('watch-drift'), expectDrift, `r18 ${dim}/${cname}/${fact}`);
          checks++;
        }
      }
    }

    // Reload + second pin under shifted year range (2023-24 -> reload -> 2024-25) + unrelated-tile control
    const mC = mkMark('East', 'East: $10'), mO = mkMark('East', 'East: $20');
    const tC = mkTile(0, 'Claims', [mC], 'CUT-A'), tO = mkTile(1, 'Other', [mO], 'CUT-A');
    const stR = {
      dashboardId: 'D', cutoff: 'CUT-A',
      dash: [
        {id: 'C1', rows: ['region'], vals: ['claims_paid'], filters: [], vfil: [], keyset: []},
        {id: 'O1', rows: ['region'], vals: ['other_metric'], filters: [], vfil: [], keyset: []}
      ],
      slicers: [{dim: 'year', lo: '2023', hi: '2024'}], dashFocus: null
    };
    const DASHR = makeDashPlanner(stR, {dims: r18Dims, meas: r18Meas, domains: {year: r18Domains.year, month: r18Domains.month}});
    let appR = makeEnv(src, {state: stR, tiles: [tC, tO], DASH: DASHR, useWords: true});
    appR.watch.add(mC);
    appR.watch.add(mO);
    assert.equal(appR.watch.rows()[0].filters, 'Year = 2023 to 2024', 'r18 pin records Year range caption');
    assert.equal(appR.watch.rows()[1].filters, '', 'r18 unrelated tile records no applied year slicer');
    // Reload from localStorage, then slide year range 2023-24 -> 2024-25
    stR.slicers = [{dim: 'year', lo: '2024', hi: '2025'}];
    appR = makeEnv(src, {state: stR, tiles: [tC, tO], DASH: DASHR, saved: appR.getSaved(), useWords: true});
    const itemsR = appR.getBox().innerHTML.split('<li>').slice(1);
    ok(itemsR[0].includes('Year slicer changed'), 'r18 reload: claims watch flags Year slicer changed');
    ok(!itemsR[1].includes('watch-drift'), 'r18 reload: unrelated tile control has zero drift');
    // Fresh second pin on claims under 2024-25 MUST succeed (not falsely rejected as duplicate!)
    appR.watch.add(mC);
    assert.equal(appR.watch.rows().length, 3, 'r18 reload: second pin under 2024-25 succeeds');
    assert.equal(appR.watch.rows()[2].filters, 'Year = 2024 to 2025', 'r18 reload: second pin records 2024-25');
    // Third pin under the SAME 2024-25 range MUST be rejected as duplicate
    appR.watch.add(mC);
    assert.equal(appR.watch.rows().length, 3, 'r18 reload: duplicate under same 2024-25 rejected');
    // Re-pinning unrelated tile (whose applied scope did not change) MUST be rejected as duplicate
    appR.watch.add(mO);
    assert.equal(appR.watch.rows().length, 3, 'r18 reload: unrelated tile duplicate rejected');
    // Duplicate-dim array with an inactive full-domain year entry before an active year entry picks the active one
    stR.slicers = [{dim: 'year', lo: '2023', hi: '2025'}, {dim: 'year', lo: '2023', hi: '2024'}];
    appR.watch.paint();
    const itemsDup = appR.getBox().innerHTML.split('<li>').slice(1);
    ok(!itemsDup[0].includes('watch-drift'), 'r18 inactive-before-active duplicate dim picks active 2023-24 for first pin');
    ok(itemsDup[2].includes('Year slicer changed'), 'r18 inactive-before-active duplicate dim flags drift for 2024-25 pin');
    // Dedup must compare structured scope, NOT display filters text (even if saved filters text is blank/stale)
    const savedStale = JSON.parse(appR.getSaved());
    savedStale[0].filters = '';
    const appStale = makeEnv(src, {state: stR, tiles: [tC, tO], DASH: DASHR, saved: JSON.stringify(savedStale), useWords: true});
    appStale.watch.add(mC);
    assert.equal(appStale.watch.rows().length, 3, 'r18 dedup compares structured scope rather than stale filters text');
    checks += 10;
  }

  // 11. Duplicate rejection clears pending rebind mode (W5)
  {
    const mE = mkMark('East', 'East: $10'), mW = mkMark('West', 'West: $20');
    const t1 = mkTile(0, 'Paid', [mE]), t2 = mkTile(1, 'Other', [mW]);
    const state = {dashboardId: 'D', dash: [{id: 't1', rows: ['region'], vals: ['paid']}, {id: 't2', rows: ['region'], vals: ['paid']}]};
    const app = makeEnv(src, {state, tiles: [t1, t2], useWords: true});
    app.watch.add(mE); app.watch.add(mW);
    const pinE = app.watch.rows()[0];
    state.dash[0].id = 't1-gone';
    app.watch.paint();
    app.clickRebind(pinE.id);
    app.watch.add(mW);
    ok(app.menu.of(t2, mW).items[0].t.startsWith('Watch this number'), 'duplicate rejection clears pending');
  }

  // 12. Corrupt localStorage resilience & missing filters field (W6)
  for (const bad of ['null', '{}', '42', '[null, 123, {"id":"x"}]', '{broken']) {
    const app = makeEnv(src, {state: {dashboardId: 'D', dash: []}, tiles: [], saved: bad, useWords: true});
    assert.equal(app.watch.rows().length, 0);
    checks++;
  }
  {
    const noFiltersRow = JSON.stringify([{id: 'old', tile: 'Paid', value: '$10', what: 'East', key: 'East', at: 'then', cutoff: 'CUT-old'}]);
    const app = makeEnv(src, {state: {dashboardId: 'D', dash: []}, tiles: [], saved: noFiltersRow, useWords: true});
    ok(!app.getBox().innerHTML.includes('filters changed') && app.getBox().innerHTML.includes('pinned filter scope unknown'), 'legacy row without scope flags unknown scope without claiming filters changed');
  }

  // 13. Cutoff change flagged without mutating pinned cutoff
  {
    const mE = mkMark('East', 'East: $10');
    const tile = mkTile(0, 'Paid', [mE], 'CUT-2024-03');
    const state = {dashboardId: 'D', dash: [{id: 't1', rows: ['region'], vals: ['paid']}], cutoff: 'CUT-2024-03'};
    const app = makeEnv(src, {state, tiles: [tile], useWords: true});
    app.watch.add(mE);
    tile.textContent = 'CUT-2024-06';
    app.watch.paint();
    ok(app.getBox().innerHTML.includes('cutoff changed (CUT-2024-06)') && app.watch.rows()[0].cutoff === 'CUT-2024-03', 'cutoff change flagged');
  }

  // 14. Existing B17 r12 7 replay cases exact match
  for (const c of REPLAY_CASES) {
    const state = {dashboardId: 'D', dash: [], cutoff: 'CUT-1'};
    const tiles = [];
    const app = makeEnv(src, {state, tiles, useWords: true});
    function draw(defs) {
      state.dash = defs;
      tiles.length = 0;
      for (let i = 0; i < defs.length; i++) {
        const d = defs[i];
        const m = mkMark(d.rows[0], `East: $${d.value}`);
        tiles.push(mkTile(i, d.title, [m], 'CUT-1'));
      }
      app.watch.paint();
      return tiles[0].querySelectorAll('[data-cfk]')[0];
    }
    const first = {id: 1, title: 'Paid', rows: ['region'], vals: ['paid'], value: 10};
    app.watch.add(draw([first]));
    const next = {id: +c.id, title: c.title, rows: [c.dimension], vals: ['paid'], value: +c.value};
    const mark = draw(+c.id === 1 ? [next] : [next, first]);
    const stText = (app.getBox().innerHTML.match(/watch-state">([\s\S]*?)<\/span><\/button>/)[1]).replace(/<[^>]+>/g, '').trim();
    app.watch.add(mark);
    assert.deepEqual([stText, app.watch.rows().length, app.watch.rows()[0].value], [c.live, +c.pins, '$10'], `replay ${c.case}`);
    checks++;
  }

  // 15. CSS styling & focus-visible coverage (W7)
  ok(css.includes('.watch-bind:focus-visible'), 'watch.css styles .watch-bind:focus-visible');
  ok(css.includes('.watch-rebound{'), 'watch.css styles .watch-rebound');
  ok(css.includes('.watch-unverified{'), 'watch.css styles .watch-unverified');
  ok(css.includes('.watch-cutoff{'), 'watch.css styles .watch-cutoff');
  ok(css.includes('.watch-scope-unknown{'), 'watch.css styles .watch-scope-unknown');

  return checks;
}

const totalChecks = runChecks(WATCH_JS, WATCH_CSS);

// Live mutation verification: every planted r15 + r16 bug must be caught by runChecks
const MUTANTS = [
  ['M01_cross_claims_same_now', 'js',
    ": isCross ? `<span class=\"watch-rebound\">${esc(W('connected_to', {target: id.liveLabel, value: now}))}</span>`\n        : same ? `<span class=\"watch-same\">${esc(W('same_now'))}</span>`",
    ": same ? `<span class=\"watch-same\">${esc(W('same_now'))}</span>`\n        : isCross ? `<span class=\"watch-rebound\">${esc(W('connected_to', {target: id.liveLabel, value: now}))}</span>`"],
  ['M02_cross_hides_target', 'js', 'isCross ? `<span class="watch-rebound">${esc(W(\'connected_to\', {target: id.liveLabel, value: now}))}</span>`', 'false ? ``'],
  ['M03_cross_hides_pinned_prefix', 'js', 'const whatText = notSame ? W(\'pinned_prefix\', {what: id.origLabel}) : w.what;', 'const whatText = w.what;'],
  ['M04_cross_hides_rebind_btn', 'js', 'const showBind = !f.tile || notSame || pending === w.id;', 'const showBind = !f.tile || pending === w.id;'],
  ['M05_lab_re_neg_currency_drop', 'js', 'const LAB_RE = /^(.*?):\\s*((?:[-+\\u2212]\\s*[$€£]|[$€£]\\s*[-+\\u2212]|[-+\\u2212$€£])?\\d[\\d,]*(?:\\.\\d+)?[%kKmM]?)/;', 'const LAB_RE = /^(.*?):\\s*([-$€£]?\\d[\\d,]*(?:\\.\\d+)?[%kKmM]?)/;'],
  ['M06_num_re_neg_currency_drop', 'js', 'const NUM_RE = /(?:[-+\\u2212]\\s*[$€£]|[$€£]\\s*[-+\\u2212]|[-+\\u2212$€£])?\\d[\\d,]*(?:\\.\\d+)?[%kKmM]?/;', 'const NUM_RE = /[-$€£]?\\d[\\d,]*(?:\\.\\d+)?[%kKmM]?/;'],
  ['M07_tile_filters_ignored', 'js', 'filters: clone(t.filters || []), vfil: clone(t.vfil || []), keyset: clone(t.keyset || [])', 'filters: [], vfil: [], keyset: []'],
  ['M08_r17_ignore_source_tile_fallback', 'js', 'if (F && !(F.src != null && spec.id != null && F.src === spec.id)) cf = normCf(F);', 'if (F) cf = normCf(F);'],
  ['M09_r17_drop_dash_plan_cf', 'js', 'if (P && knownFacts) cf = normCf(P.cf);', 'if (false) cf = normCf(P.cf);'],
  ['M10_dup_reject_leaks_pending', 'js', 'if (pending){ pending = null; paint(); }', ''],
  ['M11_corrupt_storage_crashes', 'js', 'if (Array.isArray(parsed)) rows = parsed.filter(x => x && typeof x === \'object\' && typeof x.id === \'string\' && typeof x.what === \'string\' && typeof x.value === \'string\');', 'rows = parsed;'],
  ['M12_css_drops_bind_focus', 'css', '#watchbox .watch-bind:focus-visible,', ''],
  ['M13_r16_overwrite_origin_on_rebind', 'js', 'Object.assign(old, {binding: b, key: w.key, target: r.what, tile: w.tile});', 'Object.assign(old, {binding: b, key: w.key, target: r.what, tile: w.tile, origin: w.origin});'],
  ['M14_r16_ignore_rows_diff', 'js', 'const dRows = !sameVal(orig.rows, live.rows);', 'const dRows = false;'],
  ['M15_r16_ignore_vals_diff', 'js', 'const dVals = !sameVal(orig.vals, live.vals);', 'const dVals = false;'],
  ['M16_r16_ignore_agg_diff', 'js', 'const dAgg = !sameVal(orig.agg, live.agg);', 'const dAgg = false;'],
  ['M17_r16_ignore_scope_diff', 'js', 'const dScope = !sameVal([orig.filters, orig.vfil, orig.keyset], [live.filters, live.vfil, live.keyset]);', 'const dScope = false;'],
  ['M18_r16_ignore_key_diff', 'js', 'const dKey = canonKey(orig.key) !== canonKey(live.key);', 'const dKey = false;'],
  ['M19_r16_ignore_dashboard_diff', 'js', 'const dDash = orig.dashboardId !== live.dashboardId;', 'const dDash = false;'],
  ['M20_r16_older_target_claims_same', 'js', 'if (w.target != null) return null;', 'if (false) return null;'],
  ['M21_r16_unverified_claims_same_now', 'js', 'isUnv ? `<span class="watch-unverified">${esc(W(\'unverified_to\', {target: id.liveLabel, value: now}))}</span>`', 'false ? ``'],
  ['M22_css_drops_unverified_style', 'css', '#watchbox .watch-unverified{background:#ffedd5;color:#9a3412}', ''],
  ['M23_r17_bypass_slicers_in_diff', 'js', 'for (const d of allDims){', 'for (const d of []){'],
  ['M24_r17_drop_dim_name_in_picks', 'js', 'const obj = Object.fromEntries(ks.map(k => [k, String(p[k])]));', 'const obj = Object.fromEntries(ks.map((k, i) => [\'_\' + i, String(p[k])]));'],
  ['M25_r17_include_member_label_in_cf', 'js', 'const raw = Array.isArray(c.values) ? c.values : (c.value != null ? [c.value] : []);\n      const values = [...new Set(raw.filter(v => v != null).map(String))].sort();\n      return values.length ? {kind: \'members\', attr: c.attr, values} : null;', 'const raw = Array.isArray(c.values) ? c.values : (c.value != null ? [c.value] : []);\n      const values = [...new Set(raw.filter(v => v != null).map(String))].sort();\n      return values.length ? {kind: \'members\', attr: c.attr, values, label: c.label || \'\'} : null;'],
  ['M26_r17_ignore_member_values_in_cf', 'js', 'const raw = Array.isArray(c.values) ? c.values : (c.value != null ? [c.value] : []);\n      const values = [...new Set(raw.filter(v => v != null).map(String))].sort();', 'const raw = Array.isArray(c.values) ? c.values : (c.value != null ? [c.value] : []);\n      const values = [c.label || \'any\'];'],
  ['M27_r17_conflate_rows_and_members', 'js', 'return picks.length ? {kind: \'rows\', picks} : null;', 'return picks.length ? {kind: \'members\', attr: Object.keys(picks[0])[0], values: picks.map(p => Object.values(p)[0]).sort()} : null;'],
  ['M28_r17_unsorted_slicer_values', 'js', 'const values = [...new Set(s.values.filter(v => v != null).map(String))].sort();', 'const values = s.values.filter(v => v != null).map(String);'],
  ['M29_r17_drop_range_slicer_lo_hi', 'js', 'const lo = s.lo != null ? String(s.lo) : (s.from != null ? String(s.from) : \'\');', 'const lo = s.from != null ? String(s.from) : \'\';'],
  ['M30_r17_legacy_scope_not_flagged', 'js', 'if (!validScope(w.scope)){', 'if (false){'],
  ['M31_r17_corrupt_scope_accepted', 'js', '&& Array.isArray(sc.slicers) && sc.slicers.every(validSlicer)', '&& true'],
  ['M32_r17_generic_reason_only', 'js', 'text: W(\'filters_changed_why\', {reason: reasons.join(\'; \')}),', 'text: W(\'filters_changed\'),'],
  ['M33_r17_overwrite_scope_on_rebind', 'js', 'Object.assign(old, {binding: b, key: w.key, target: r.what, tile: w.tile});', 'Object.assign(old, {binding: b, key: w.key, target: r.what, tile: w.tile, scope: w.scope});'],
  ['M34_css_drops_scope_unknown_style', 'css', '#watchbox .watch-scope-unknown{background:#ffedd5;color:#9a3412}', ''],
  ['M35_r18_drop_hi_range_endpoint', 'js', 'const hi = s.hi != null ? String(s.hi) : (s.to != null ? String(s.to) : \'\');', 'const hi = s.to != null ? String(s.to) : \'\';'],
  ['M36_r18_dedup_uses_filters_text_not_scope', 'js', 'if (xv && wv) return sameVal(normScope(x.scope), normScope(want.scope));', 'if (xv && wv) return (x.filters || \'\') === (want.filters || \'\');'],
  ['M37_r18_pick_inactive_duplicate_slicer', 'js', 'find(s => s && s.dim === dim && (typeof D.active !== \'function\' || D.active(s, cut)))', 'find(s => s && s.dim === dim)']
];

let killed = 0;
for (const [name, kind, find, repl] of MUTANTS) {
  const base = kind === 'js' ? WATCH_JS : WATCH_CSS;
  assert.equal(base.split(find).length - 1, 1, `mutant anchor unique: ${name}`);
  const mutated = base.replace(find, repl);
  let caught = false;
  try {
    runChecks(kind === 'js' ? mutated : WATCH_JS, kind === 'css' ? mutated : WATCH_CSS);
  } catch (e) {
    caught = true;
  }
  assert.ok(caught, `MUTANT SURVIVED: ${name}`);
  killed++;
}

console.log(`${totalChecks} watch rebind checks passed; ${killed}/${MUTANTS.length} mutants killed`);
