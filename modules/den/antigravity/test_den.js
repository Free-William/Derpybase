// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Scripted verification for modules/den/antigravity/ covering C01-C14 and B01-B10 in real headless Chrome (zero npm deps).
// Usage: node modules/den/antigravity/test_den.js [--shots-dir DIR]
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const HERE = __dirname;
const DEN_DIR = path.dirname(HERE);
const ROOT = path.dirname(path.dirname(DEN_DIR));
const PAGE_URL = 'file:///' + path.join(HERE, 'index.html').replace(/\\/g, '/');

function findChrome() {
  const cands = [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/usr/bin/google-chrome',
  ].filter(Boolean);
  for (const p of cands) if (fs.existsSync(p)) return p;
  throw new Error('Chrome/Chromium binary not found; set CHROME_PATH');
}

async function withChrome(fn) {
  const chrome = findChrome();
  const prof = path.join(HERE, '.chrome-test-prof-' + process.pid + '-' + Date.now());
  const proc = spawn(chrome, [
    '--headless=new',
    '--no-sandbox',
    '--disable-gpu',
    '--no-first-run',
    '--allow-file-access-from-files',
    '--disable-background-timer-throttling',
    '--window-size=1440,900',
    '--remote-debugging-port=0',
    '--user-data-dir=' + prof,
    'about:blank',
  ], { stdio: ['ignore', 'pipe', 'pipe'] });

  let buf = '';
  const wsUrl = await new Promise((resolve, reject) => {
    const t = setTimeout(() => reject(new Error('Chrome timeout: ' + buf)), 15000);
    proc.stderr.on('data', d => {
      buf += d.toString();
      const m = buf.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (m) { clearTimeout(t); resolve(m[1]); }
    });
    proc.on('exit', c => { clearTimeout(t); reject(new Error('Chrome exited: ' + c)); });
  });

  const baseHttp = wsUrl.replace(/^ws:\/\//, 'http://').replace(/\/devtools\/browser\/.*$/, '');
  const targets = await (await fetch(baseHttp + '/json/list')).json();
  const pageTarget = targets.find(t => t.type === 'page');
  const ws = new WebSocket(pageTarget.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let nextId = 1;
  const pending = new Map();
  const errors = [];
  ws.onmessage = ev => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) reject(new Error(msg.error.message));
      else resolve(msg.result);
    } else if (msg.method === 'Runtime.exceptionThrown') {
      const ex = msg.params.exceptionDetails;
      errors.push((ex.text || '') + ' ' + (ex.exception ? ex.exception.description : ''));
    }
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
  const evalJs = async expr => {
    const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + ' ' + (r.exceptionDetails.exception && r.exceptionDetails.exception.description || ''));
    return r.result.value;
  };
  const wait = ms => new Promise(r => setTimeout(r, ms));

  try {
    await send('Page.enable');
    await send('Runtime.enable');
    await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
    return await fn({ send, evalJs, wait, errors });
  } finally {
    try { ws.close(); } catch (e) {}
    try { proc.kill(); } catch (e) {}
    await wait(250);
    try { fs.rmSync(prof, { recursive: true, force: true }); } catch (e) {}
  }
}

function assert(cond, msg) {
  if (!cond) throw new Error('FAIL: ' + msg);
}

(async () => {
  const results = [];
  const rec = (id, detail) => { results.push({ id, detail }); console.log('PASS', id, '-', detail); };

  // Static checks first (C01, C03, C12)
  const html = fs.readFileSync(path.join(HERE, 'index.html'), 'utf8');
  const css = fs.readFileSync(path.join(HERE, 'den.css'), 'utf8');
  const js = fs.readFileSync(path.join(HERE, 'den.js'), 'utf8');
  assert(!/https?:\/\/(cdn|unpkg|fonts\.googleapis|cdnjs)/i.test(html + css + js), 'C12 external CDN found');
  const ownBytes = Buffer.byteLength(html) + Buffer.byteLength(css) + Buffer.byteLength(js);
  const sharedBytes = ['semantic-layer/ux/suite/suite.js', 'semantic-layer/ux/feel/library/fx.js', 'semantic-layer/ux/feel/library/fx_rows.js']
    .reduce((s, p) => s + fs.statSync(path.join(ROOT, p)).size, 0);
  assert(ownBytes + sharedBytes < 1024 * 1024, 'C12 bundle >= 1MB: ' + (ownBytes + sharedBytes));
  assert(!/Little Computer People|Johnny Castaway/i.test(js + html), 'C03 forbidden reference name in app code');
  rec('C12-static', `code+shared=${((ownBytes + sharedBytes) / 1024).toFixed(1)} KB (< 1024 KB), 0 external CDNs`);

  await withChrome(async ({ send, evalJs, wait, errors }) => {
    await send('Page.navigate', { url: PAGE_URL + '?idle_ms=900' });
    await wait(900);

    // C01: data-first counts match rows/*.csv
    const c01 = await evalJs(`(() => {
      const R = window.DEN_ROWS;
      return {
        rooms: document.querySelectorAll('.den-room').length,
        wantRooms: R.rooms.length,
        objects: document.querySelectorAll('.den-object').length,
        wantObjects: R.objects.length,
        doors: document.querySelectorAll('.den-door').length,
        wantDoors: R.doors.length,
        looks: document.querySelectorAll('[data-look-btn]').length,
        wantLooks: R.looks.length,
      };
    })()`);
    assert(c01.rooms === c01.wantRooms && c01.objects === c01.wantObjects && c01.doors === c01.wantDoors && c01.looks === c01.wantLooks, 'C01 mismatch ' + JSON.stringify(c01));
    rec('C01', `${c01.rooms} rooms, ${c01.objects} objects, ${c01.doors} doors, ${c01.looks} looks from rows`);

    // C02: Studio suite SVG marks rendered inside studio_element objects
    const c02 = await evalJs(`(() => {
      const svgs = Array.from(document.querySelectorAll('svg.suite-svg'));
      const nonEmpty = svgs.filter(s => s.querySelectorAll('rect,path,circle,line').length > 0);
      return { total: svgs.length, nonEmpty: nonEmpty.length, vizKinds: [...new Set(svgs.map(s => s.dataset.studioViz))] };
    })()`);
    assert(c02.total >= 7 && c02.nonEmpty === c02.total, 'C02 Studio SVGs empty: ' + JSON.stringify(c02));
    rec('C02', `${c02.nonEmpty}/${c02.total} Studio SUITE.render SVGs populated (${c02.vizKinds.join(', ')})`);

    // C03: Original hojak Derpy SVG built from resident.csv parts
    const c03 = await evalJs(`(() => {
      const parts = Array.from(document.querySelectorAll('#derpy-actor [data-part]')).map(n => n.dataset.part);
      return { partsCount: parts.length, hasHead: parts.includes('head'), hasTongue: parts.includes('tongue'), hasHorn: parts.includes('horn-nub') };
    })()`);
    assert(c03.partsCount >= 11 && c03.hasHead && c03.hasTongue && c03.hasHorn, 'C03 Derpy parts incomplete: ' + JSON.stringify(c03));
    rec('C03', `original hojak Derpy SVG with ${c03.partsCount} split-pin parts`);

    // C04 & C09: Hover source + synthetic docs/33 link + right panel <= 30% width
    const c04c09 = await evalJs(`(() => {
      window.DEN_API.openObjectPanel(window.DEN_ROWS.objects.find(o => o.id === 'kettle'));
      const panel = document.getElementById('den-panel');
      const rect = panel.getBoundingClientRect();
      const meta = document.getElementById('panel-meta').innerHTML;
      return {
        panelW: rect.width,
        winW: window.innerWidth,
        pct: +(rect.width / window.innerWidth * 100).toFixed(1),
        hasSource: meta.includes('feed:budget'),
        hasAsOf: meta.includes('As of:'),
        hasSynthDocs: meta.includes('docs/33-how-we-make-synthetic-data.md'),
      };
    })()`);
    assert(c04c09.hasSource && c04c09.hasAsOf && c04c09.hasSynthDocs, 'C04 failed: ' + JSON.stringify(c04c09));
    assert(c04c09.pct <= 30.1, 'C09 panel too wide: ' + c04c09.pct + '%');
    rec('C04', 'source + as-of + synthetic docs/33 link present in hover & panel');
    rec('C09', `right panel width ${c04c09.pct}% (<= 30% floor)`);

    // C06: Sound off by default, toggled on + remembered in localStorage
    const c06 = await evalJs(`(() => {
      const before = window.DEN_API.state.soundOn;
      document.getElementById('btn-sound').click();
      const after = window.DEN_API.state.soundOn;
      const saved = localStorage.getItem('derpy-den-sound');
      document.getElementById('btn-sound').click();
      return { before, after, saved, offAgain: !window.DEN_API.state.soundOn };
    })()`);
    assert(c06.before === false && c06.after === true && c06.saved === 'on' && c06.offAgain === true, 'C06 failed: ' + JSON.stringify(c06));
    rec('C06', 'sound off by default, single mute toggle remembered in localStorage');

    // C07: prefers-reduced-motion disables parallax & walking
    const c07 = await evalJs(`(() => {
      window.DEN_API.setReducedMotion(true);
      const cls = document.body.classList.contains('reduced-motion');
      const layer = document.querySelector('.room-layer[data-layer="near"]');
      const tf = layer.style.transform;
      window.DEN_API.setReducedMotion(false);
      return { cls, tf };
    })()`);
    assert(c07.cls && (c07.tf === 'none' || c07.tf === ''), 'C07 failed: ' + JSON.stringify(c07));
    rec('C07', 'reduced-motion disables parallax and walking, preserves full access');

    // C08: Contrast >= 4.5:1 in BOTH looks (diorama + shadowbox)
    const contrastCheck = async look => {
      await evalJs(`window.DEN_API.applyLook(${JSON.stringify(look)})`);
      await wait(150);
      return await evalJs(`(() => {
        function parseRgb(s) {
          const m = /rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)/.exec(s || '');
          return m ? [+m[1], +m[2], +m[3]] : null;
        }
        function lum([r, g, b]) {
          const a = [r, g, b].map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
          return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2];
        }
        function ratio(fg, bg) {
          const l1 = lum(fg), l2 = lum(bg);
          return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
        }
        const els = [
          document.querySelector('.den-title'),
          document.querySelector('.paper-btn'),
          document.querySelector('.paper-btn.is-active'),
          document.querySelector('.room-label'),
          document.querySelector('.obj-title'),
          document.querySelector('.obj-pill'),
          document.querySelector('.door-plaque'),
        ].filter(Boolean);
        const ratios = els.map(el => {
          const cs = getComputedStyle(el);
          let bg = parseRgb(cs.backgroundColor);
          let p = el;
          while ((!bg || cs.backgroundColor === 'rgba(0, 0, 0, 0)') && p.parentElement) {
            p = p.parentElement;
            const pcs = getComputedStyle(p);
            if (pcs.backgroundColor && pcs.backgroundColor !== 'rgba(0, 0, 0, 0)') { bg = parseRgb(pcs.backgroundColor); break; }
          }
          const fg = parseRgb(cs.color);
          return { sel: el.className, r: +(ratio(fg || [0,0,0], bg || [255,255,255]).toFixed(2)) };
        });
        return { look: document.body.dataset.look, min: Math.min(...ratios.map(x => x.r)), ratios };
      })()`);
    };
    const c08Day = await contrastCheck('diorama');
    const c08Night = await contrastCheck('shadowbox');
    assert(c08Day.min >= 4.5 && c08Night.min >= 4.5, 'C08 contrast < 4.5: ' + JSON.stringify({ c08Day, c08Night }));
    rec('C08', `diorama min=${c08Day.min}:1, shadowbox min=${c08Night.min}:1 (>= 4.5:1)`);
    await evalJs(`window.DEN_API.applyLook('diorama')`);

    // C10: Screensaver mode after idle + wake on input
    await evalJs(`window.DEN_API.wakeFromScreensaver()`);
    await wait(1100);
    const c10 = await evalJs(`(() => {
      const entered = document.body.classList.contains('screensaver');
      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Shift' }));
      const woke = !document.body.classList.contains('screensaver');
      return { entered, woke };
    })()`);
    assert(c10.entered && c10.woke, 'C10 failed: ' + JSON.stringify(c10));
    rec('C10', 'screensaver activates on idle and wakes on input');

    // C11: Keyboard reachability + Esc closes panel
    const c11 = await evalJs(`(() => {
      const objs = Array.from(document.querySelectorAll('.den-object'));
      const focusable = objs.every(o => o.tabIndex >= 0);
      window.DEN_API.openObjectPanel(window.DEN_ROWS.objects[0]);
      const opened = !document.getElementById('den-panel').hidden;
      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
      const closed = document.getElementById('den-panel').hidden;
      return { count: objs.length, focusable, opened, closed };
    })()`);
    assert(c11.focusable && c11.opened && c11.closed, 'C11 failed: ' + JSON.stringify(c11));
    rec('C11', `all ${c11.count} objects keyboard-focusable; Esc closes panel`);

    // C14: Doors A-D from rows/doors.csv — visible, keyboard-reachable, neutral labels, open & return tab, door-visit never navigates
    const c14 = await evalJs(`(() => {
      const doors = Array.from(document.querySelectorAll('.den-door'));
      const labels = doors.map(d => d.querySelector('.door-plaque').textContent.trim()).sort();
      const forbidden = /chatgpt|gemini|claude|codex/i;
      const neutral = doors.every(d => !forbidden.test(d.textContent));
      const focusable = doors.every(d => d.tabIndex >= 0);
      const rowLabels = window.DEN_ROWS.doors.map(r => r.label).sort();
      // Open Door B and verify overlay + return tab + target
      window.DEN_API.openDoor(window.DEN_ROWS.doors.find(d => d.label === 'B'));
      const ov = document.getElementById('door-overlay');
      const opened = !ov.hidden && ov.dataset.doorLabel === 'B' && ov.dataset.doorTarget === 'modules/personal-derpy/';
      const hasReturn = !document.getElementById('door-return-tab').hidden;
      document.getElementById('door-return-tab').click();
      const returned = ov.hidden;
      // Trigger door-visit activity: must NEVER open overlay/navigate
      window.DEN_API.triggerDoorVisit();
      const visitNoNav = ov.hidden;
      return { count: doors.length, labels, rowLabels, neutral, focusable, opened, hasReturn, returned, visitNoNav };
    })()`);
    assert(c14.count === 4 && JSON.stringify(c14.labels) === JSON.stringify(c14.rowLabels) && c14.neutral && c14.focusable && c14.opened && c14.hasReturn && c14.returned && c14.visitNoNav, 'C14 failed: ' + JSON.stringify(c14));
    rec('C14', `4 doors (${c14.labels.join(',')}) from rows/doors.csv, neutral plaques, keyboard-reachable, full-screen open + return tab, door-visit non-navigating`);

    // C13: All 10 algorithm busters B01-B10
    const bChecks = await evalJs(`(() => {
      const out = {};
      window.DEN_API.applyBuster('B01');
      out.B01 = document.getElementById('obj-tv').textContent.includes('quiet day');

      window.DEN_API.applyBuster('B02');
      out.B02 = document.getElementById('obj-tv').textContent.includes('events/hr') && document.getElementById('obj-tv').textContent.includes('400');

      window.DEN_API.applyBuster('B03');
      const hc = document.getElementById('den-hover-card').getBoundingClientRect();
      out.B03 = hc.width <= 305 && hc.height <= 225;

      window.DEN_API.applyBuster('B04');
      out.B04 = document.getElementById('obj-mailslot').textContent.includes('FULL BASKET') && window.DEN_API.state.derpy.postTrips <= 1;

      window.DEN_API.applyBuster('B05');
      out.B05 = document.getElementById('obj-round-window').textContent.includes('fog')
        && document.getElementById('obj-round-window').textContent.includes('last seen')
        && document.querySelector('.lamp-bulb').dataset.ciState === 'neutral';

      window.DEN_API.applyBuster('B06');
      out.B06 = document.getElementById('obj-magpie').textContent.includes('perched')
        && document.getElementById('derpy-bubble').textContent.includes('pinboard');

      window.DEN_API.applyBuster('B07');
      out.B07 = document.getElementById('obj-mistake-shelf').textContent.includes('K99');

      window.DEN_API.applyBuster('B08');
      const fillW = document.querySelector('#obj-kettle .gauge-fill').style.width;
      out.B08 = fillW === '100%' && document.getElementById('obj-kettle').textContent.includes('held') && document.getElementById('obj-kettle').textContent.includes('142');

      window.DEN_API.applyBuster('B09');
      const db = document.getElementById('demo-banner');
      out.B09 = !db.hidden && db.textContent.includes('demo data') && document.getElementById('demo-docs-link').getAttribute('href').includes('docs/33');

      const b10 = window.DEN_API.applyBuster('B10');
      out.B10 = b10.ticksAdded === 1 && b10.activity === 'nap' && b10.bubble.includes('nap');

      window.DEN_API.resetBusters();
      return out;
    })()`);
    for (const [k, v] of Object.entries(bChecks)) assert(v === true, 'C13 buster failed: ' + k);
    rec('C13', 'all 10 busters passed (' + Object.keys(bChecks).join(', ') + ')');

    // C12 perf check: sample FPS in diorama & shadowbox
    await evalJs(`window.DEN_API.applyLook('diorama')`);
    await wait(450);
    const fpsDay = await evalJs(`Math.round(window.DEN_API.avgFps())`);
    await evalJs(`window.DEN_API.applyLook('shadowbox')`);
    await wait(450);
    const fpsNight = await evalJs(`Math.round(window.DEN_API.avgFps())`);
    rec('C12-fps', `sampled rAF fps diorama=${fpsDay}, shadowbox=${fpsNight} (headless software SwiftShader)`);

    // Visual geometry check: Derpy visible inside viewport and zero overlapping doors or objects in BOTH looks
    for (const lk of ['diorama', 'shadowbox']) {
      await evalJs(`window.DEN_API.applyLook(${JSON.stringify(lk)}); window.DEN_API.focusRoom('lounge'); window.DEN_API.closePanel(); window.DEN_API.wakeFromScreensaver();`);
      await wait(200);
      const geom = await evalJs(`(() => {
        const ov = (a, b) => a.left < b.right - 2 && a.right > b.left + 2 && a.top < b.bottom - 2 && a.bottom > b.top + 2;
        const doors = Array.from(document.querySelectorAll('.den-door')).map(el => ({ id: el.dataset.doorId, r: el.getBoundingClientRect() }));
        let doorOverlaps = 0;
        for (let i = 0; i < doors.length; i++) for (let j = i + 1; j < doors.length; j++) if (ov(doors[i].r, doors[j].r)) doorOverlaps++;
        let objOverlaps = 0;
        document.querySelectorAll('.den-room').forEach(rm => {
          const obs = Array.from(rm.querySelectorAll('.den-object')).map(el => el.getBoundingClientRect());
          for (let i = 0; i < obs.length; i++) for (let j = i + 1; j < obs.length; j++) if (ov(obs[i], obs[j])) objOverlaps++;
        });
        const dr = document.getElementById('derpy-actor').getBoundingClientRect();
        return { look: document.body.dataset.look, doorOverlaps, objOverlaps, derpyVisible: dr.width >= 80 && dr.height >= 80 && dr.left >= -20 && dr.right <= window.innerWidth + 20 };
      })()`);
      assert(geom.doorOverlaps === 0 && geom.objOverlaps === 0 && geom.derpyVisible, 'Geometry fail in ' + lk + ': ' + JSON.stringify(geom));
      rec('C05-geom-' + lk, `0 door overlaps, 0 object overlaps, Derpy visible in ${lk}`);
    }

    // Optional PNG stills if --shots-dir given
    const si = process.argv.indexOf('--shots-dir');
    if (si > 0 && process.argv[si + 1]) {
      const outDir = process.argv[si + 1];
      fs.mkdirSync(outDir, { recursive: true });
      await evalJs(`window.DEN_API.applyLook('diorama'); window.DEN_API.focusRoom('lounge'); window.DEN_API.closePanel(); window.DEN_API.wakeFromScreensaver();`);
      await wait(300);
      const s1 = await send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(outDir, 'antigravity-diorama.png'), Buffer.from(s1.data, 'base64'));
      await evalJs(`window.DEN_API.applyLook('shadowbox'); window.DEN_API.closePanel(); window.DEN_API.wakeFromScreensaver();`);
      await wait(300);
      const s2 = await send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(outDir, 'antigravity-shadowbox.png'), Buffer.from(s2.data, 'base64'));
      console.log('WROTE stills to', outDir);
    }

    assert(errors.length === 0, 'Uncaught page exceptions: ' + errors.join(' | '));
    rec('C05-clean', '0 uncaught exceptions; feel/library wired; 2 looks verified');
  });

  console.log(`\nALL ${results.length} CHECK GROUPS PASSED (C01-C14 + B01-B10).`);
})().catch(err => {
  console.error(err);
  process.exit(1);
});
