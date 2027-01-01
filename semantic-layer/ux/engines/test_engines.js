/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   The engine room's checks in node: every tally engine (WebAssembly SIMD, plain, typed-array columns) against the row
   engine Studio has always used, on seeded data and on the busters below (B1-B7); planes against plain JavaScript;
   the choosing rules against the rows. Run: node test_engines.js [--bench N] */
'use strict';
const path = require('path'), fs = require('fs');
global.window = globalThis;
/* --build: compile engines.c and the rows first (the mutation runner uses it, so a broken C loop is really built) */
if (process.argv.includes('--build')) require('child_process').execFileSync(process.env.PYTHON || 'python3', [path.join(__dirname, 'build.py')], { stdio: 'inherit' });
require(path.join(__dirname, 'engines_data.js'));
const E = require(path.join(__dirname, 'engines.js'));

/* Studio's row engine, as suite.js agg() groups and adds (keys joined as text, only numbers added, in row order) */
function refGroup(rows, keys, m) {
  const g = {}, order = [];
  rows.forEach(r => {
    const k = keys.map(x => r[x]).join('\u0001');
    if (!g[k]) { g[k] = { key: keys.map(x => r[x]), s: 0, n: 0, rows: [] }; order.push(k); }
    if (typeof r[m] === 'number') { g[k].s += r[m]; g[k].n++; } g[k].rows.push(r);
  });
  return order.map(k => g[k]);
}
let seed = 7; const rnd = () => ((seed = (seed * 1103515245 + 12345) >>> 0) / 4294967296);
function make(n) {
  const out = [], counties = ['Ash', 'Birch', 'Cedar', 'Dogwood', 'Elm', 'Fir', 'Gum'], kinds = ['ip', 'op', 'ed', 'rx'];
  for (let i = 0; i < n; i++) out.push({ county: counties[Math.floor(rnd() * 7)], kind: kinds[Math.floor(rnd() * 4)], year: 2019 + Math.floor(rnd() * 6), paid: Math.round(rnd() * 1e6) / 100 * (rnd() < 0.02 ? -1 : 1), member: 'm' + Math.floor(rnd() * n / 4) });
  return out;
}
let pass = 0, fail = 0;
const ok = (c, what) => { if (c) pass++; else { fail++; console.log('FAIL', what); } };

const BUST = [   /* what each buster is for is in rows/busters.csv; the same ids */
  ['B1', 'mixed types in a key: 1 and "1" are one group, as the row engine joins text', [{ k: 1, v: 2 }, { k: '1', v: 3 }, { k: 2, v: 4 }]],
  ['B2', 'null, undefined and empty text are one group', [{ k: null, v: 1 }, { k: undefined, v: 2 }, { k: '', v: 3 }, { v: 4 }]],
  ['B3', 'text, null and missing values are rows but not numbers', [{ k: 'a', v: 'x' }, { k: 'a', v: null }, { k: 'a' }, { k: 'a', v: 5 }]],
  ['B4', 'negative zero and float order: sums in row order, to the bit', [{ k: 'a', v: -0 }, { k: 'a', v: 0.1 }, { k: 'a', v: 0.2 }, { k: 'a', v: 0.3 }, { k: 'b', v: 1e16 }, { k: 'b', v: 1 }, { k: 'b', v: -1e16 }]],
  ['B5', 'a group with no numbers at all', [{ k: 'drums', v: '' }, { k: 'bass', v: 3 }]],
  ['B6', 'Infinity is a number', [{ k: 'a', v: Infinity }, { k: 'a', v: 1 }]],
  ['B7', 'keys that look alike after String()', [{ k: true, v: 1 }, { k: 'true', v: 1 }, { k: [1, 2], v: 1 }, { k: '1,2', v: 1 }]]
];

E.detect().ready.then(async () => {
  ok(E.mods.wasm_simd && E.mods.wasm, 'both WebAssembly builds load in node');
  const engines = ['wasm_simd', 'wasm', 'columns'];
  /* seeded data, one and two keys, whole and filtered */
  const data = make(50000), half = data.filter((r, i) => i % 3 !== 0);
  for (const eng of engines) for (const [keys, m] of [[['county'], 'paid'], [['county', 'kind'], 'paid'], [['year'], 'paid'], [['member'], 'paid'], [['kind'], null]]) for (const rows of [data, half]) {
    const f = E.group(rows, keys, m, { engine: eng }), r = refGroup(rows, keys, m), d = f ? E.compare(f, r) : 'declined';
    ok(!d, `${eng} ${keys} ${m} ${rows === data ? 'all' : 'filtered'}: ${d}`);
  }
  /* lazy rows: the same row objects, in the same order */
  const f = E.group(data, ['county'], 'paid', { engine: 'wasm' }), r = refGroup(data, ['county'], 'paid');
  ok(f[3].rows.length === r[3].rows.length && f[3].rows.every((x, i) => x === r[3].rows[i]), 'rows behind a group are the same objects in order');
  /* busters */
  for (const [id, what, rows] of BUST) for (const eng of engines) {
    const g = E.group(rows, ['k'], 'v', { engine: eng }), d = g ? E.compare(g, refGroup(rows, ['k'], 'v')) : 'declined';
    ok(!d, `${id} ${eng} (${what}): ${d}`);
  }
  /* declines: out of order, mixed tables, a real NaN */
  const rev = data.slice(0, 30000).reverse();
  const rv = E.group(rev, ['county'], 'paid', { engine: 'wasm' });
  ok(rv && !E.compare(rv, refGroup(rev, ['county'], 'paid')), 'rows in another order: a new table, still exact');
  const back = E.group(data, ['county'], 'paid', { engine: 'wasm' });
  ok(back && !E.compare(back, refGroup(data, ['county'], 'paid')), 'and back to the whole set: exact again');
  ok(E.group([{ k: 'a', v: 1 }, 7, { k: 'b', v: 2 }], ['k'], 'v', { engine: 'wasm' }) === null, 'a row that is not an object: declines');
  ok(E.group([{ k: 'a', v: NaN }, { k: 'a', v: 1 }].concat(make(10)), ['k'], 'v', { engine: 'wasm' }) === null, 'a real NaN value: declines');
  /* a part of a table in another order than the table's: the order the caller gave wins */
  const base = make(25000); E.group(base, ['county'], 'paid', { engine: 'wasm' });
  const part = base.filter((r, i) => i % 2).reverse(), pr = E.group(part, ['county'], 'paid', { engine: 'wasm' });
  ok(pr && !E.compare(pr, refGroup(part, ['county'], 'paid')), 'part of a table, reversed: groups in the order given');
  /* keys edited in place are noticed */
  const ke = make(20000); E.group(ke, ['county'], 'paid', { engine: 'wasm' }); for (let i = 0; i < ke.length; i++) ke[i].county = i % 2 ? 'Zed' : 'Yew';
  const k2 = E.group(ke, ['county'], 'paid', { engine: 'wasm' }); ok(k2 && !E.compare(k2, refGroup(ke, ['county'], 'paid')), 'keys edited in place after the lanes were made: rebuilt');
  /* edits in place are noticed */
  const ed = make(20000); E.group(ed, ['county'], 'paid', { engine: 'wasm' }); for (let i = 0; i < ed.length; i++) ed[i].paid = 1;
  const e2 = E.group(ed, ['county'], 'paid', { engine: 'wasm' }); ok(!E.compare(e2, refGroup(ed, ['county'], 'paid')), 'values edited in place after the lanes were made: rebuilt');
  /* the wrapper: check on first use, hold on a difference */
  const lying = (rows, keys, m) => { const x = refGroup(rows, keys, m); x[0].s += 1; return x; };
  E.verified = {}; E.held = {};
  const w = E.wrapGroup(lying), big = make(30000), got = w(big, ['county'], 'paid');
  ok(Object.keys(E.held).length === 1 && got[0].s === lying(big, ['county'], 'paid')[0].s, 'a difference holds the engine and the reference answer is shown');
  E.held = {}; E.verified = {};
  /* choosing */
  ok(E.choose('tally', 10).engine === 'rows', 'small: the row engine');
  ok(E.choose('tally', 1e6).engine === 'wasm_simd', 'big: WebAssembly SIMD');
  E.held['tally:wasm_simd'] = 'test'; ok(E.choose('tally', 1e6).engine === 'wasm', 'SIMD held: plain WebAssembly'); E.held = {};
  E.caps.wasm = false; ok(E.choose('tally', 1e6).engine === 'columns', 'no WebAssembly: typed-array columns'); E.caps.wasm = true;
  E.pick('tally', 'columns'); ok(E.choose('tally', 1e6).engine === 'columns', 'the person\'s pick wins'); E.pick('tally', null);
  ok(E.choose('draw', 1e6).engine === 'density', 'node has no GPU: density dots');
  /* sharing the video card (rows/share.csv, modules/gpu-share): a mode sets GPU capabilities aside; answers stay the same engines */
  E.caps.webgl2 = true; E.caps.webgpu = true;
  ok(E.choose('draw', 1e6).engine === 'webgpu', 'card: with a GPU, WebGPU draws');
  ok(E.share('ai_holds').mode === 'ai_holds', 'card: the local AI takes the card');
  ok(E.choose('draw', 1e6).engine === 'density', 'card: the AI has the card, so dots go to the CPU density picture');
  ok(/set aside/.test(E.why_pick('draw', 1e6)), 'card: the panel says why the GPU engines were skipped');
  ok(E.choose('tally', 1e6).engine === 'wasm_simd', 'card: adding up stays on WebAssembly');
  E.share('card_to_pc'); ok(E.choose('draw', 1e6).engine === 'webgpu', 'card: given back, the GPU draws again');
  E.share('cpu_only'); ok(E.choose('draw', 1e6).engine === 'density', 'card: no usable card, CPU dots');
  E.share('no_such_mode'); ok(E.card.mode === '' && E.choose('draw', 1e6).engine === 'webgpu', 'card: an unknown mode clears, GPU first again');
  ok(E.shareModes().length >= 6 && E.shareModes().every(r => /^(on|off)$/.test(r.gpu_light) && /^(low-power|high-performance)$/.test(r.power_preference)), 'card: every share row is well formed');
  /* C117: invalid ?card= query param must not wipe a valid saved card mode in localStorage */
  {
    const mem = { 'derpy.card': 'ai_holds' };
    const prevLS = global.localStorage, prevLoc = global.location;
    try {
      global.localStorage = { getItem: k => mem[k] || null, setItem: (k, v) => { mem[k] = String(v); }, removeItem: k => { delete mem[k]; } };
      global.location = { search: '?card=ai_hold_typo' };
      await E.detect().ready;
      ok(E.card.mode === 'ai_holds' && mem['derpy.card'] === 'ai_holds', 'card: typo in ?card= keeps saved localStorage mode instead of failing open');
    } finally {
      global.localStorage = prevLS; global.location = prevLoc;
    }
    E.share('');
  }
  /* C117: switching to a GPU-aside / gpu_light=off card mode detaches live WebGL2 marks and cancels rAF */
  {
    const prevDoc = global.document, prevRAF = global.requestAnimationFrame, prevCAF = global.cancelAnimationFrame;
    const prevAdd = global.addEventListener, prevRem = global.removeEventListener;
    let rafSeq = 0, cancelled = 0;
    const gl = new Proxy({}, { get: (_, k) => k === 'getShaderParameter' || k === 'getProgramParameter' ? () => true : k === 'getAttribLocation' ? () => 0 : (typeof k === 'string' && k === k.toUpperCase() ? 1 : () => ({})) });
    const ctx2d = new Proxy({}, { get: (_, k) => (typeof k === 'string' && /^(clearRect|drawImage|beginPath|roundRect|rect|fill|moveTo|lineTo|stroke)$/.test(k)) ? () => {} : undefined });
    const mkCanvas = () => ({ dataset: {}, style: {}, width: 0, height: 0, parentNode: null, setAttribute() {}, addEventListener() {}, removeEventListener() {}, remove() { if (this.parentNode) this.parentNode.removeChild(this); }, getContext: k => k === 'webgl2' ? gl : ctx2d });
    const parent = { children: [], style: {}, appendChild(el) { el.parentNode = this; this.children.push(el); return el; }, removeChild(el) { const i = this.children.indexOf(el); if (i >= 0) this.children.splice(i, 1); el.parentNode = null; return el; }, getBoundingClientRect: () => ({ left: 0, top: 0, right: 400, bottom: 200, width: 400, height: 200 }) };
    const bar = { getAttribute: k => ({ x: '20', y: '20', width: '40', height: '120', fill: '#2b5bd7' }[k] || null) };
    const svg = { parentNode: parent, isConnected: true, dataset: {}, style: {}, clientWidth: 400, clientHeight: 200, viewBox: { baseVal: { x: 0, y: 0, width: 400, height: 200 } }, getBoundingClientRect: () => ({ left: 0, top: 0, right: 400, bottom: 200, width: 400, height: 200 }), querySelector: () => null, querySelectorAll: s => /rect/.test(s) ? [bar] : [], addEventListener() {}, removeEventListener() {}, contains: el => el === bar };
    try {
      global.document = { hidden: false, body: null, createElement: () => mkCanvas(), addEventListener() {}, removeEventListener() {} };
      global.requestAnimationFrame = () => ++rafSeq;
      global.cancelAnimationFrame = id => { if (id) cancelled++; };
      global.addEventListener = () => {};
      global.removeEventListener = () => {};
      E.caps.webgl2 = true;
      E.share('card_to_pc');
      const attached = E.marks(svg, { look: 'arcade', pin: true });
      ok(attached.ok && !!svg.__derpyGpuMarks && svg.__derpyGpuMarks.animating && rafSeq > 0 && parent.children.length === 1, 'card: live WebGL2 marks attach and animate while PC holds the card');
      E.share('ai_holds');
      ok(!svg.__derpyGpuMarks && svg.dataset.gpuMarks === 'fallback' && cancelled > 0 && parent.children.length === 0, 'card: switching card to local AI detaches live WebGL2 marks and stops rAF');
      const blocked = E.marks(svg, { look: 'arcade', pin: true });
      ok(!blocked.ok && blocked.fallback && svg.dataset.gpuMarks === 'fallback', 'card: new WebGL2 marks stay in fallback while local AI holds the card');
    } finally {
      if (svg.__derpyGpuMarks && E.marks && E.marks.detach) E.marks.detach(svg);
      global.document = prevDoc; global.requestAnimationFrame = prevRAF; global.cancelAnimationFrame = prevCAF;
      global.addEventListener = prevAdd; global.removeEventListener = prevRem;
      E.share('');
    }
  }
  E.caps.webgl2 = false; E.caps.webgpu = false;
  /* planes: assert WebAssembly SIMD is active so plane checks exercise engines.c, not the JS fallback */
  ok(E.mods.wasm_simd && E.mods.wasm && E.choose('planes', 1e9).engine === 'wasm_simd', 'planes: WebAssembly SIMD module is active before plane checks');
  /* planes */
  const a = new Uint32Array(1000).map(() => rnd() * 4294967296 >>> 0), b = new Uint32Array(1000).map(() => rnd() * 4294967296 >>> 0);
  const and = E.planes.and(a, b), an = E.planes.andNot(a, b), or = E.planes.or(a, b);
  ok(and.every((v, i) => v === (a[i] & b[i]) >>> 0) && an.every((v, i) => v === (a[i] & ~b[i]) >>> 0) && or.every((v, i) => v === (a[i] | b[i]) >>> 0), 'planes and / and not / or');
  let pc = 0; for (const v of a) for (let k = 0; k < 32; k++) pc += (v >>> k) & 1; ok(E.planes.count(a) === pc, 'popcount');
  /* rows */
  const R = E.rows; ok(R.engines.every(e => !e.needs || e.needs.split('|').every(c => R.caps.some(x => x.id === c))), 'every need names a capability');

  /* Springs are cut into 4 ms pieces, so a slow 20 fps frame lands where many fast ones would (PR 709). Found
     untested by the story-so-far mutation re-run of 22 December: one big step overshoots and the kick vanishes. */
  const spring = (dt, steps) => { const o = { x: 1.3, v: 0 }; for (let i = 0; i < steps; i++) E.springStep(o, 'x', 'v', 1, 340, 17, dt, -5, 5); return o; };
  const slow = spring(0.05, 4), fine = spring(0.001, 200);
  ok(Math.abs(slow.x - fine.x) < 0.01 && Math.abs(slow.v - fine.v) < 0.1, `a stiff spring on four 50 ms frames lands where 200 1 ms steps do (${slow.x.toFixed(4)} vs ${fine.x.toFixed(4)})`);
  const bi = process.argv.indexOf('--bench');
  if (bi > 0) {
    const N = +process.argv[bi + 1] || 1000000, big = make(N), out = { n: N };
    for (const [keys, m] of [[['county'], 'paid'], [['county', 'year'], 'paid'], [['member'], 'paid']]) {
      const lab = keys.join('+');
      const t = (fn) => { const ts = []; for (let k = 0; k < 5; k++) { const t0 = performance.now(); fn(); ts.push(performance.now() - t0); } ts.sort((x, y) => x - y); return +ts[2].toFixed(1); };
      out[lab] = { rows: t(() => refGroup(big, keys, m)) };
      for (const eng of engines) out[lab][eng] = t(() => E.group(big, keys, m, { engine: eng }));
    }
    console.log(JSON.stringify(out));
  }
  console.log(`${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
}).catch(e => { console.error(e); process.exit(1); });
