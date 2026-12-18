#!/usr/bin/env node
// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Shared 35-check benchmark running the EXACT SAME build-time and real headless
// Chrome CDP browser checks on BOTH:
//   - current: modules/groovy/loft/loft.html (current Groovy studio)
//   - rebuild: modules/groovy/rebuild/groovy-rebuild.html (B38 blind rebuild)
//
// Zero external dependencies (uses built-in Node WebSocket + local Chrome CDP).
'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const crypto = require('crypto');
const { spawn, spawnSync } = require('child_process');

const HERE = __dirname;
const GROOVY = path.dirname(HERE);
const LOFT = path.join(GROOVY, 'loft');
const CHROME = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe';

function sha256(buf) {
  return crypto.createHash('sha256').update(buf).digest('hex');
}

function runPy(args, env) {
  const r = spawnSync('python', args, { encoding: 'utf8', env: Object.assign({}, process.env, env || {}) });
  return { code: r.status, out: (r.stdout || '') + (r.stderr || '') };
}

// ---- Minimal zero-dependency Chrome CDP client (Node 22+ built-in WebSocket)
async function launchChrome() {
  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'groovy-cdp-'));
  const proc = spawn(CHROME, [
    '--headless=new', '--disable-gpu', '--no-sandbox', '--mute-audio',
    '--autoplay-policy=no-user-gesture-required',
    '--remote-debugging-port=0', `--user-data-dir=${userDataDir}`, 'about:blank',
  ]);
  const wsUrl = await new Promise((resolve, reject) => {
    let buf = '';
    const timer = setTimeout(() => reject(new Error('Chrome CDP timeout: ' + buf.slice(0, 300))), 10000);
    proc.stderr.on('data', d => {
      buf += d.toString();
      const m = /DevTools listening on (ws:\/\/[^\s]+)/.exec(buf);
      if (m) { clearTimeout(timer); resolve(m[1]); }
    });
    proc.on('exit', c => { clearTimeout(timer); reject(new Error('Chrome exited ' + c)); });
  });

  const ws = new WebSocket(wsUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let seq = 0;
  const pending = new Map();
  const listeners = [];
  ws.onmessage = ev => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const p = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) p.rej(new Error(msg.error.message));
      else p.res(msg.result);
    } else if (msg.method) {
      listeners.forEach(fn => fn(msg));
    }
  };
  function send(method, params, sessionId) {
    const id = ++seq;
    const payload = { id, method, params: params || {} };
    if (sessionId) payload.sessionId = sessionId;
    return new Promise((res, rej) => {
      pending.set(id, { res, rej });
      ws.send(JSON.stringify(payload));
    });
  }

  async function newPage(url, viewport) {
    const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
    const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
    await send('Page.enable', {}, sessionId);
    await send('Runtime.enable', {}, sessionId);
    await send('Emulation.setDeviceMetricsOverride', {
      width: (viewport && viewport.width) || 1440,
      height: (viewport && viewport.height) || 900,
      deviceScaleFactor: 1,
      mobile: !!(viewport && viewport.width <= 480),
    }, sessionId);
    const errors = [];
    const onMsg = m => {
      if (m.sessionId !== sessionId) return;
      if (m.method === 'Runtime.exceptionThrown') {
        const d = m.params.exceptionDetails;
        errors.push('PAGEERR: ' + (d.exception ? d.exception.description : d.text));
      } else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') {
        errors.push('CONSOLE: ' + (m.params.args || []).map(a => a.value || a.description).join(' '));
      }
    };
    listeners.push(onMsg);
    const loaded = new Promise(resolve => {
      const l2 = m => {
        if (m.sessionId === sessionId && m.method === 'Page.loadEventFired') {
          const i = listeners.indexOf(l2);
          if (i >= 0) listeners.splice(i, 1);
          resolve();
        }
      };
      listeners.push(l2);
    });
    await send('Page.navigate', { url }, sessionId);
    await loaded;
    await new Promise(r => setTimeout(r, 250));

    async function evalJs(expr) {
      const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }, sessionId);
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception ? r.exceptionDetails.exception.description : r.exceptionDetails.text);
      return r.result ? r.result.value : undefined;
    }
    async function reload() {
      const ld = new Promise(resolve => {
        const l2 = m => {
          if (m.sessionId === sessionId && m.method === 'Page.loadEventFired') {
            const i = listeners.indexOf(l2);
            if (i >= 0) listeners.splice(i, 1);
            resolve();
          }
        };
        listeners.push(l2);
      });
      await send('Page.reload', {}, sessionId);
      await ld;
      await new Promise(r => setTimeout(r, 250));
    }
    async function close() {
      const i = listeners.indexOf(onMsg);
      if (i >= 0) listeners.splice(i, 1);
      await send('Target.closeTarget', { targetId });
    }
    return { sessionId, evalJs, reload, close, errors, send };
  }

  async function closeAll() {
    try { ws.close(); } catch (_e) {}
    try { proc.kill(); } catch (_e) {}
    await new Promise(r => setTimeout(r, 200));
    try { fs.rmSync(userDataDir, { recursive: true, force: true }); } catch (_e) {}
  }

  return { newPage, closeAll };
}

// ---- Build-time 16 checks (identical across both builds) -------------------
function runBuildChecks(kind) {
  const isCurrent = kind === 'current';
  const buildPy = isCurrent ? path.join(LOFT, 'build.py') : path.join(HERE, 'build.py');
  const outHtml = isCurrent ? path.join(LOFT, 'loft.html') : path.join(HERE, 'groovy-rebuild.html');
  const envRowsKey = isCurrent ? 'LOFT_ROWS' : 'REBUILD_ROWS';
  const envOutKey = isCurrent ? 'LOFT_OUT' : 'REBUILD_OUT';
  const results = {};

  const r1 = runPy([buildPy]);
  const exists1 = fs.existsSync(outHtml);
  const bytes1 = exists1 ? fs.readFileSync(outHtml) : Buffer.alloc(0);
  results.B01 = { ok: r1.code === 0 && exists1, detail: `${bytes1.length} bytes` };

  const r2 = runPy([buildPy]);
  const bytes2 = fs.existsSync(outHtml) ? fs.readFileSync(outHtml) : Buffer.alloc(0);
  results.B02 = { ok: r2.code === 0 && sha256(bytes1) === sha256(bytes2), detail: sha256(bytes1).slice(0, 12) };

  const text1 = bytes1.toString('utf8');
  results.B03 = { ok: !text1.includes('\r\n'), detail: text1.includes('\r\n') ? 'has CRLF on Windows' : 'pure LF' };

  const hasDual = text1.includes('window.SUITE_OBJECTS=') && text1.includes('window.LOFT_ROWS=');
  results.B04 = { ok: !hasDual, detail: hasDual ? 'embeds BOTH SUITE_OBJECTS and LOFT_ROWS' : 'single SUITE_OBJECTS source' };

  // Helper to get table CSV (uses loft/build.py --table so BOTH builds are tested on the EXACT same mutated table!)
  function tableCsv(t) {
    return runPy([path.join(LOFT, 'build.py'), '--table', t]).out;
  }
  function badBuild(table, edit) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), `cmp-${kind}-`));
    fs.cpSync(path.join(LOFT, 'rows'), dir, { recursive: true });
    fs.writeFileSync(path.join(dir, table + '.csv'), edit(tableCsv(table)), 'utf8');
    const out = path.join(dir, 'out.html');
    const r = runPy([buildPy], { [envRowsKey]: dir, [envOutKey]: out });
    const wrote = fs.existsSync(out);
    fs.rmSync(dir, { recursive: true, force: true });
    return { code: r.code, out: r.out, wrote };
  }

  const badCases = [
    ['B05', 'clips', s => s + 'c99,cowbell,drop,1,2,0\n', /cowbell/i],
    ['B06', 'clips', s => s + 'c99,kick,chorus,1,2,0\n', /chorus/i],
    ['B07', 'clips', s => s.replace('c01,kick,intro,1,4,0', 'c01,kick,intro,0,4,0'), /whole bar from 1|out of \[1/i],
    ['B08', 'clips', s => s + 'c01,kick,drop,40,1,0\n', /appears twice|duplicate key/i],
    ['B09', 'strips', s => s.replace(/^kick,Kick,channel,(#\w+),1,0\.9/m, 'kick,Kick,channel,$1,1,1.4'), /level runs from 0 to 1|out of \[0/i],
    ['B10', 'routes', s => s.replace('kick,drums,main,1', 'kick,drums,sideways,1'), /main path or a send|not in main/i],
    ['B11', 'routes', s => s + 'kick,nowhere,send,0.2\n', /nowhere/i],
    ['B12', 'inserts', s => s + 'kick,1,phaser,1\n', /phaser/i],
    ['B13', 'partials', s => s.replace('tine_low,1,sine', 'tine_low,1,square'), /sine or a band of noise|not in sine/i],
    ['B14', 'zones', s => s.replace('keys,1,tine_low', 'keys,1,gong'), /gong/i],
    ['B15', 'notes', s => s + 'drop,keys,2,A4,1.6,0,1,1,1\n', /velocity/i],
    ['B16', 'rules', s => s + 'clips,bar,maybe,,\n', /not a kind of rule|unknown rule/i],
  ];
  for (const [id, tbl, edit, re] of badCases) {
    const r = badBuild(tbl, edit);
    results[id] = { ok: r.code !== 0 && !r.wrote && re.test(r.out), detail: r.code === 0 ? 'ACCEPTED BAD ROW' : r.out.trim().slice(0, 110) };
  }
  return results;
}

// ---- Live browser 19 checks (identical semantics on both pages) ------------
async function runBrowserChecks(chrome, kind) {
  const isCurrent = kind === 'current';
  const pagePath = isCurrent ? path.join(LOFT, 'loft.html') : path.join(HERE, 'groovy-rebuild.html');
  const url = 'file:///' + pagePath.replace(/\\/g, '/');
  const results = {};

  const p = await chrome.newPage(url, { width: 1440, height: 900 });
  if (isCurrent) {
    await p.evalJs(`new Promise(r => { const t = () => document.querySelector('.lf-app[data-ready]') ? r(1) : setTimeout(t, 40); t(); })`);
  }

  // L01: zero errors on load
  results.L01 = { ok: p.errors.length === 0, detail: p.errors.length ? p.errors.join('; ') : '0 errors' };

  // L02: kernel-admitted SUITE_OBJECTS with 0 gate refusals & 22 spinoffs
  const l02 = await p.evalJs(`(() => ({
    hasObj: !!window.SUITE_OBJ,
    spinoffs: window.SUITE_OBJ ? Object.keys(window.SUITE_OBJ.SP).length : 0,
    gate: window.SUITE_OBJECTS && window.SUITE_OBJECTS.receipt ? (window.SUITE_OBJECTS.receipt.gate || []).length : -1,
    rows: window.SUITE_OBJECTS ? window.SUITE_OBJECTS.rows.length : 0
  }))()`);
  results.L02 = { ok: l02.hasObj && l02.spinoffs === 22 && l02.gate === 0 && l02.rows > 4000, detail: JSON.stringify(l02) };

  // L03: sound starts off/muted on first open
  const l03 = await p.evalJs(isCurrent
    ? `({ muted: !window.FEEL.sound, graphNull: window.LOFT.graph === null })`
    : `({ muted: window.GROOVY_REBUILD.audio.isMuted(), playing: window.GROOVY_REBUILD.audio.isPlaying() })`);
  results.L03 = { ok: l03.muted === true && (isCurrent ? l03.graphNull : !l03.playing), detail: JSON.stringify(l03) };

  // Helper to run atomic refusal tests cleanly on each target
  async function testRefuse(mutBody, matchRe) {
    const expr = isCurrent
      ? `(() => { const before = JSON.stringify(LOFT.R); const done = LOFT.edit('bad', R => { ${mutBody} }); const same = JSON.stringify(LOFT.R) === before; if (done) LOFT.undo(); return { refused: done === false, same, msg: (document.querySelector('.lf-toast') || {}).textContent || '' }; })()`
      : `(() => { const st = GROOVY_REBUILD.state; const before = JSON.stringify(st.tables); const res = GROOVY_REBUILD.engine.applyTx(st, 'bad', R => { ${mutBody} }); const same = JSON.stringify(st.tables) === before; if (res.ok) GROOVY_REBUILD.engine.undo(st); return { refused: res.ok === false, same, msg: res.errors ? res.errors.map(e => e.says).join('; ') : '' }; })()`;
    const r = await p.evalJs(expr);
    return { ok: r.refused && r.same && matchRe.test(r.msg), detail: JSON.stringify(r).slice(0, 140) };
  }

  results.L04 = await testRefuse(`R.routes.find(r => r.from === 'music' && r.to === 'master').to = 'drums'; R.routes.find(r => r.from === 'drums' && r.to === 'master').to = 'music';`, /circle|cycle/i);
  results.L05 = await testRefuse(`R.clips.find(c => c.clip === 'c01').bars = '9';`, /overlap/i);
  results.L06 = await testRefuse(`R.routes.push({from: 'kick', to: 'music', kind: 'send', amount: '0.3'});`, /send/i);
  results.L07 = await testRefuse(`R.params.find(x => x.owner === 'keys' && x.param === 'cutoff').value = '99999';`, /40|16000|range/i);
  results.L08 = await testRefuse(`R.zones[0].start = '0.9'; R.zones[0].end = '0.2';`, /start|end/i);
  results.L09 = await testRefuse(`R.strips.push(Object.assign({}, R.strips.find(s => s.kind === 'master'), {strip: 'master2'}));`, /master/i);

  // L10: deterministic seeded scheduler (same seed = identical; different seed = differs)
  const l10 = await p.evalJs(isCurrent
    ? `(() => {
        const dump = () => { const o = []; for (let a = 0; a < LOFT.val('song','bars')*16; a++) LOFT.notesAt(a).forEach(n => o.push([a,n.channel,n.pitch,n.vel.toFixed(4),n.at.toFixed(5)].join(','))); return o; };
        const a = dump(), b = dump();
        LOFT.edit('seed', R => { R.params.find(x => x.owner==='song' && x.param==='seed').value = '7'; });
        const c = dump(); LOFT.undo();
        return { n: a.length, same: JSON.stringify(a) === JSON.stringify(b), diff: JSON.stringify(a) !== JSON.stringify(c) };
      })()`
    : `(() => {
        const E = GROOVY_REBUILD.engine, st = GROOVY_REBUILD.state;
        const a = E.scheduleSong(st.tables, {respectLoop:false}).events;
        const b = E.scheduleSong(st.tables, {respectLoop:false}).events;
        E.setParam(st, 'song', 'seed', '7');
        const c = E.scheduleSong(st.tables, {respectLoop:false}).events;
        E.undo(st);
        return { n: a.length, same: JSON.stringify(a) === JSON.stringify(b), diff: JSON.stringify(a) !== JSON.stringify(c) };
      })()`);
  results.L10 = { ok: l10.n > 1000 && l10.same && l10.diff, detail: JSON.stringify(l10) };

  // L11: automation linear interpolation (bar 1 = 500, bar 3 = 1200, bar 40 = 400)
  const l11 = await p.evalJs(isCurrent
    ? `({ b1: LOFT.autoAt(1)['bass#1|cutoff'], b3: LOFT.autoAt(3)['bass#1|cutoff'], b40: LOFT.autoAt(40)['bass#1|cutoff'] })`
    : `(() => { const E = GROOVY_REBUILD.engine, A = GROOVY_REBUILD.state.tables.automation; return { b1: E.sampleAutomation(A,'bass#1','cutoff',1), b3: E.sampleAutomation(A,'bass#1','cutoff',3), b40: E.sampleAutomation(A,'bass#1','cutoff',40) }; })()`);
  results.L11 = {
    ok: Math.abs(l11.b1 - 500) < 1e-6 && Math.abs(l11.b3 - 1200) < 1e-6 && Math.abs(l11.b40 - 400) < 1e-6,
    detail: JSON.stringify(l11),
  };

  // L12: live edit + Undo + Redo
  const l12 = await p.evalJs(isCurrent
    ? `(() => {
        const v0 = LOFT.val('song','swing');
        LOFT.edit('sw', R => { R.params.find(x => x.owner==='song' && x.param==='swing').value = '60'; });
        const v1 = LOFT.val('song','swing');
        LOFT.undo(); const v2 = LOFT.val('song','swing');
        LOFT.redo(); const v3 = LOFT.val('song','swing');
        LOFT.undo();
        return { v0, v1, v2, v3 };
      })()`
    : `(() => {
        const E = GROOVY_REBUILD.engine, st = GROOVY_REBUILD.state;
        const v0 = Number(E.getParam(st.tables,'song','swing'));
        E.setParam(st,'song','swing','60'); const v1 = Number(E.getParam(st.tables,'song','swing'));
        E.undo(st); const v2 = Number(E.getParam(st.tables,'song','swing'));
        E.redo(st); const v3 = Number(E.getParam(st.tables,'song','swing'));
        E.undo(st);
        return { v0, v1, v2, v3 };
      })()`);
  results.L12 = { ok: l12.v0 === 56 && l12.v1 === 60 && l12.v2 === 56 && l12.v3 === 60, detail: JSON.stringify(l12) };

  // L13: persistence across reload + reset
  await p.evalJs(isCurrent
    ? `LOFT.edit('sw', R => { R.params.find(x => x.owner==='song' && x.param==='swing').value = '61'; })`
    : `(() => { GROOVY_REBUILD.engine.setParam(GROOVY_REBUILD.state,'song','swing','61'); if (GROOVY_REBUILD.save) GROOVY_REBUILD.save(); })()`);
  await p.reload();
  if (isCurrent) {
    await p.evalJs(`new Promise(r => { const t = () => document.querySelector('.lf-app[data-ready]') ? r(1) : setTimeout(t, 40); t(); })`);
  }
  const l13 = await p.evalJs(isCurrent
    ? `(() => { const after = LOFT.val('song','swing'); LOFT.reset(); const reset = LOFT.val('song','swing'); return { after, reset }; })()`
    : `(() => { const after = Number(GROOVY_REBUILD.engine.getParam(GROOVY_REBUILD.state.tables,'song','swing')); if (GROOVY_REBUILD.reset) GROOVY_REBUILD.reset(); const reset = Number(GROOVY_REBUILD.engine.getParam(GROOVY_REBUILD.state.tables,'song','swing')); return { after, reset }; })()`);
  results.L13 = { ok: l13.after === 61 && l13.reset === 56, detail: JSON.stringify(l13) };

  // L14: OfflineAudioContext render produces real, unclipped audio
  const l14 = await p.evalJs(isCurrent
    ? `(async () => { const b = await LOFT.render({fromBar: 21, toBar: 21, tail: 0.3}); const d = b.getChannelData(0); let sq=0, pk=0; for (let i=0;i<d.length;i++){ sq+=d[i]*d[i]; pk=Math.max(pk,Math.abs(d[i])); } return { rms: +Math.sqrt(sq/d.length).toFixed(4), pk: +pk.toFixed(4), sr: b.sampleRate }; })()`
    : `(async () => { if (!GROOVY_REBUILD.audio.renderOffline) return { rms: 0, pk: 0, missing: true }; const b = await GROOVY_REBUILD.audio.renderOffline(GROOVY_REBUILD.state.tables, {fromBar: 21, toBar: 21, tail: 0.3}); const d = b.getChannelData(0); let sq=0, pk=0; for (let i=0;i<d.length;i++){ sq+=d[i]*d[i]; pk=Math.max(pk,Math.abs(d[i])); } return { rms: +Math.sqrt(sq/d.length).toFixed(4), pk: +pk.toFixed(4), sr: b.sampleRate }; })()`);
  results.L14 = { ok: l14.rms > 0.01 && l14.pk < 1.0 && l14.sr >= 22050, detail: JSON.stringify(l14) };

  // L15: Studio DViz Song Charts draw SVG AND check geometry rowmarks availability
  const l15 = await p.evalJs(isCurrent
    ? `(() => { LOFT.openPanel('insight'); const svgs = document.querySelectorAll('#lf-insight svg').length; return { svgs, hasRowmarks: !!(window.DViz && window.DViz.MARKS && window.DViz.MARKS.lollipop) }; })()`
    : `(() => { GROOVY_REBUILD.setRoom('stage'); const svgs = document.querySelectorAll('#body-insight svg').length; return { svgs, hasRowmarks: !!(window.DViz && window.DViz.MARKS && window.DViz.MARKS.lollipop) }; })()`);
  results.L15 = { ok: l15.svgs >= 4 && l15.hasRowmarks, detail: JSON.stringify(l15) };

  // L16: Studio Suite SUITE_OBJVIEW opens cleanly on live rows
  const l16 = await p.evalJs(`(() => {
    if (!window.SUITE_OBJVIEW) return { opened: false };
    const dlg = window.SUITE_OBJVIEW.open('pack:groovy');
    const el = document.getElementById('objdlg');
    const txt = el ? el.textContent.slice(0, 120) : '';
    if (dlg && dlg.close) dlg.close();
    return { opened: !!el && txt.includes('Every object'), txt };
  })()`);
  results.L16 = { ok: l16.opened, detail: l16.txt ? l16.txt.slice(0, 90) : 'not opened' };
  await p.close();

  // L17: Mobile viewport (390x800) zero horizontal page scroll
  const pm = await chrome.newPage(url, { width: 390, height: 800 });
  if (isCurrent) {
    await pm.evalJs(`new Promise(r => { const t = () => document.querySelector('.lf-app[data-ready]') ? r(1) : setTimeout(t, 40); t(); })`);
  }
  const l17 = await pm.evalJs(`({ scrollW: document.documentElement.scrollWidth, clientW: document.documentElement.clientWidth })`);
  results.L17 = { ok: l17.scrollW <= 392, detail: JSON.stringify(l17) };
  await pm.close();

  // L18: Reduced motion media feature disables transitions cleanly
  const pr = await chrome.newPage(url, { width: 1280, height: 800 });
  await pr.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] }, pr.sessionId);
  await new Promise(r => setTimeout(r, 150));
  const l18 = await pr.evalJs(`(() => {
    const btn = document.querySelector('button');
    const td = btn ? getComputedStyle(btn).transitionDuration : '0s';
    return { td, reduced: window.matchMedia('(prefers-reduced-motion: reduce)').matches };
  })()`);
  results.L18 = { ok: l18.reduced && /^0s/.test(l18.td), detail: JSON.stringify(l18) };
  await pr.close();

  // L19: Pure-Node testability (no Playwright dependency)
  const nodeTest = isCurrent
    ? spawnSync('node', [path.join(GROOVY, 'test_scores.js')], { encoding: 'utf8' })
    : spawnSync('node', [path.join(HERE, 'test_rebuild.js')], { encoding: 'utf8' });
  results.L19 = {
    ok: nodeTest.status === 0 && /passed/.test(nodeTest.stdout || ''),
    detail: nodeTest.status === 0 ? (nodeTest.stdout || '').trim().split('\n').pop() : (nodeTest.stderr || '').trim().split('\n')[0],
  };

  return results;
}

(async () => {
  const chrome = await launchChrome();
  try {
    const curB = runBuildChecks('current');
    const rebB = runBuildChecks('rebuild');
    const curL = await runBrowserChecks(chrome, 'current');
    const rebL = await runBrowserChecks(chrome, 'rebuild');

    const cur = Object.assign({}, curB, curL);
    const reb = Object.assign({}, rebB, rebL);
    const ids = Object.keys(cur);

    let curPass = 0, rebPass = 0;
    console.log('ID   | Current | Rebuild | Current Detail -> Rebuild Detail');
    console.log('-----|---------|---------|---------------------------------');
    ids.forEach(id => {
      if (cur[id].ok) curPass++;
      if (reb[id].ok) rebPass++;
      const cs = cur[id].ok ? 'PASS' : 'FAIL';
      const rs = reb[id].ok ? 'PASS' : 'FAIL';
      console.log(`${id.padEnd(4)} | ${cs.padEnd(7)} | ${rs.padEnd(7)} | ${cur[id].detail.slice(0, 48)}  ||  ${reb[id].detail.slice(0, 48)}`);
    });
    console.log('-----|---------|---------|---------------------------------');
    console.log(`TOTAL| ${String(curPass).padStart(2)}/${ids.length}   | ${String(rebPass).padStart(2)}/${ids.length}   |`);

    const outJson = path.join(HERE, process.env.COMPARE_OUT || 'compare_results.json');
    fs.writeFileSync(outJson, JSON.stringify({ total: ids.length, current_pass: curPass, rebuild_pass: rebPass, current: cur, rebuild: reb }, null, 2));
  } finally {
    await chrome.closeAll();
  }
})().catch(err => { console.error(err); process.exit(1); });
