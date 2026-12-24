// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Headless Chrome CDP usability probe for B41 (P51) against live semantic-layer/ux/suite/suite.html.
// Zero npm dependencies: uses Node's built-in WebSocket + local Chrome/Edge headless CDP.
'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const { spawn } = require('child_process');
const { pathToFileURL } = require('url');

const REPO = path.resolve(__dirname, '..', '..', '..');
const SUITE_HTML = path.join(REPO, 'semantic-layer', 'ux', 'suite', 'suite.html');
const OUT_JSON = path.join(__dirname, 'probe_results.json');

function findBrowser() {
  const cands = [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
  ].filter(Boolean);
  for (const c of cands) {
    if (fs.existsSync(c)) return c;
  }
  throw new Error('No Chrome/Edge binary found for headless CDP probe');
}

function launchBrowser() {
  return new Promise((resolve, reject) => {
    const exe = findBrowser();
    const userDir = fs.mkdtempSync(path.join(os.tmpdir(), 'b41-cdp-'));
    const args = [
      '--headless=new',
      '--disable-gpu',
      '--no-sandbox',
      '--no-first-run',
      '--no-default-browser-check',
      '--disable-extensions',
      '--allow-file-access-from-files',
      '--remote-debugging-port=0',
      `--user-data-dir=${userDir}`,
      'about:blank',
    ];
    const proc = spawn(exe, args, { stdio: ['ignore', 'pipe', 'pipe'] });
    let stderr = '';
    let settled = false;
    const timer = setTimeout(() => {
      if (!settled) {
        settled = true;
        try { proc.kill(); } catch (_) {}
        reject(new Error('Timed out waiting for DevTools WebSocket URL:\n' + stderr));
      }
    }, 15000);

    proc.stderr.on('data', (chunk) => {
      stderr += chunk.toString('utf8');
      const m = stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (m && !settled) {
        settled = true;
        clearTimeout(timer);
        resolve({ proc, wsUrl: m[1], userDir, exe });
      }
    });
    proc.on('exit', (code) => {
      if (!settled) {
        settled = true;
        clearTimeout(timer);
        reject(new Error(`Browser exited early (${code}):\n${stderr}`));
      }
    });
  });
}

class CDPClient {
  constructor(wsUrl) {
    this.wsUrl = wsUrl;
    this.id = 0;
    this.pending = new Map();
    this.events = [];
  }
  connect() {
    return new Promise((resolve, reject) => {
      this.ws = new WebSocket(this.wsUrl);
      this.ws.addEventListener('open', () => resolve());
      this.ws.addEventListener('error', (e) => reject(e));
      this.ws.addEventListener('message', (ev) => {
        const msg = JSON.parse(String(ev.data));
        if (msg.id && this.pending.has(msg.id)) {
          const { res, rej } = this.pending.get(msg.id);
          this.pending.delete(msg.id);
          if (msg.error) rej(new Error(msg.error.message || JSON.stringify(msg.error)));
          else res(msg.result);
        } else if (msg.method) {
          this.events.push(msg);
        }
      });
    });
  }
  send(method, params = {}, sessionId = undefined) {
    return new Promise((res, rej) => {
      const id = ++this.id;
      this.pending.set(id, { res, rej });
      const payload = { id, method, params };
      if (sessionId) payload.sessionId = sessionId;
      this.ws.send(JSON.stringify(payload));
    });
  }
  close() {
    try { this.ws.close(); } catch (_) {}
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function evalJS(cdp, sessionId, expr) {
  const r = await cdp.send('Runtime.evaluate', {
    expression: `(async () => { ${expr} })()`,
    awaitPromise: true,
    returnByValue: true,
  }, sessionId);
  if (r.exceptionDetails) {
    throw new Error('Page eval error: ' + JSON.stringify(r.exceptionDetails));
  }
  return r.result ? r.result.value : undefined;
}

async function setViewport(cdp, sessionId, width, height) {
  await cdp.send('Emulation.setDeviceMetricsOverride', {
    width, height, deviceScaleFactor: 1, mobile: false,
  }, sessionId);
  await sleep(120);
}

async function openUrl(cdp, sessionId, url) {
  await cdp.send('Page.navigate', { url }, sessionId);
  await sleep(700);
}

async function main() {
  const browser = await launchBrowser();
  const cdp = new CDPClient(browser.wsUrl);
  const results = {
    meta: {
      suite_html: path.relative(REPO, SUITE_HTML).replace(/\\/g, '/'),
      browser: path.basename(browser.exe),
      node: process.version,
      run_at: new Date().toISOString(),
    },
    predictions: {},
  };

  try {
    await cdp.connect();
    const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
    const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
    await cdp.send('Page.enable', {}, sessionId);
    await cdp.send('Runtime.enable', {}, sessionId);

    const baseUrl = pathToFileURL(SUITE_HTML).href;

    // ------------------------------------------------------------
    // 1. WORKSPACE AUDIT (P1, P2, P3, P4) at 1280x800 and 1440x900
    // ------------------------------------------------------------
    await setViewport(cdp, sessionId, 1280, 800);
    await openUrl(cdp, sessionId, baseUrl + '?ds=world&viz=bar&look=desk');
    await sleep(400);

    const p1_p2_1280 = await evalJS(cdp, sessionId, `
      // Add one filter so .fx is rendered too
      SUITE_FILTERS.setFilter(['in', 'region', ['Europe', 'Asia']]);
      await new Promise(r => setTimeout(r, 150));
      const vis = (el) => {
        if (!el) return false;
        const st = getComputedStyle(el);
        if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) return false;
        const r = el.getBoundingClientRect();
        return r.width > 0 && r.height > 0;
      };
      const rectOf = (sel) => {
        const el = document.querySelector(sel);
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return { w: +r.width.toFixed(1), h: +r.height.toFixed(1), x: +r.left.toFixed(1), y: +r.top.toFixed(1) };
      };
      // Force menu-on off so #lip is visible as at rest
      document.body.classList.remove('menu-on');
      await new Promise(r => setTimeout(r, 80));

      const specific = {
        lip: rectOf('#lip'),
        fx_filter: rectOf('#filters .fx'),
        chipfilt: rectOf('#pane-fields .chip .chipfilt'),
        rail_toggle: rectOf('#rail-toggle'),
        tabs: [].slice.call(document.querySelectorAll('#tabs button')).map(b => {
          const r = b.getBoundingClientRect();
          return { tab: b.dataset.t, w: +r.width.toFixed(1), h: +r.height.toFixed(1), labelVisible: getComputedStyle(b.querySelector('span')).display !== 'none' };
        }),
        qbar_buttons: [].slice.call(document.querySelectorAll('#qbar button')).map(b => {
          const r = b.getBoundingClientRect();
          return { label: b.getAttribute('aria-label') || b.textContent.trim(), w: +r.width.toFixed(1), h: +r.height.toFixed(1) };
        }),
        sheettabs: [].slice.call(document.querySelectorAll('#sheettabs button')).map(b => {
          const r = b.getBoundingClientRect();
          return { label: b.textContent.trim(), w: +r.width.toFixed(1), h: +r.height.toFixed(1) };
        }),
      };

      const interactives = [].slice.call(document.querySelectorAll('button, [role="button"], [role="tab"], input, select, textarea, #lip'));
      const sub24 = [];
      for (const el of interactives) {
        if (!vis(el)) continue;
        const r = el.getBoundingClientRect();
        if (r.width < 24 || r.height < 24) {
          sub24.push({
            tag: el.tagName.toLowerCase(),
            id: el.id || '',
            cls: String(el.className || '').trim(),
            text: (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 32),
            w: +r.width.toFixed(1),
            h: +r.height.toFixed(1),
          });
        }
      }

      // Viewport real estate at 1280x800 (default vs with active filter + 2 sheets)
      const stageR = document.getElementById('stage').getBoundingClientRect();
      const viewR = document.getElementById('view').getBoundingClientRect();
      const shelvesR = document.getElementById('shelves').getBoundingClientRect();
      const qbarR = document.getElementById('qbar').getBoundingClientRect();
      const vheadR = document.getElementById('vhead').getBoundingClientRect();
      const stabsR = document.getElementById('sheettabs').getBoundingClientRect();
      const withFilterMetrics = {
        stage_w_pct: +(stageR.width / 1280 * 100).toFixed(1),
        view_h_pct: +(viewR.height / 800 * 100).toFixed(1),
        view_area_pct: +((viewR.width * viewR.height) / (1280 * 800) * 100).toFixed(1),
        shelves_plus_qbar_pct: +((shelvesR.height + qbarR.height) / 800 * 100).toFixed(1),
        non_canvas_vert_pct: +(100 - (viewR.height / 800 * 100)).toFixed(1),
        vhead_h: +vheadR.height.toFixed(1),
        shelves_h: +shelvesR.height.toFixed(1),
        qbar_h: +qbarR.height.toFixed(1),
        sheettabs_h: +stabsR.height.toFixed(1),
      };

      // Now clear filters to measure clean default at rest
      SUITE_APP.st.filters = [];
      SUITE_APP.paint();
      await new Promise(r => setTimeout(r, 120));
      const viewR0 = document.getElementById('view').getBoundingClientRect();
      const shelvesR0 = document.getElementById('shelves').getBoundingClientRect();
      const qbarR0 = document.getElementById('qbar').getBoundingClientRect();
      const cleanMetrics = {
        view_h_pct: +(viewR0.height / 800 * 100).toFixed(1),
        shelves_plus_qbar_pct: +((shelvesR0.height + qbarR0.height) / 800 * 100).toFixed(1),
        non_canvas_vert_pct: +(100 - (viewR0.height / 800 * 100)).toFixed(1),
      };

      // Focus overlap test (P4): focus first chip and check .about overlap with second chip
      const chips = [].slice.call(document.querySelectorAll('#pane-fields .chip'));
      let focusOverlap = null;
      if (chips.length >= 2) {
        chips[0].focus();
        await new Promise(r => setTimeout(r, 60));
        const about = chips[0].querySelector('.about');
        if (about) {
          const aR = about.getBoundingClientRect();
          const nR = chips[1].getBoundingClientRect();
          const ix = Math.max(0, Math.min(aR.right, nR.right) - Math.max(aR.left, nR.left));
          const iy = Math.max(0, Math.min(aR.bottom, nR.bottom) - Math.max(aR.top, nR.top));
          focusOverlap = {
            about_display: getComputedStyle(about).display,
            about_rect: { w: +aR.width.toFixed(1), h: +aR.height.toFixed(1), top: +aR.top.toFixed(1), bottom: +aR.bottom.toFixed(1) },
            next_chip_rect: { w: +nR.width.toFixed(1), h: +nR.height.toFixed(1), top: +nR.top.toFixed(1), bottom: +nR.bottom.toFixed(1) },
            overlap_px: +(ix * iy).toFixed(1),
            overlap_pct_of_next_chip: +(nR.width * nR.height ? (ix * iy) / (nR.width * nR.height) * 100 : 0).toFixed(1),
          };
        }
      }

      // Context menu choice count (P3) on a mark in Desk look
      const mk = document.querySelector('#view .mk');
      let deskMenu = null;
      if (mk) {
        const mr = mk.getBoundingClientRect();
        mk.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, clientX: mr.left + mr.width / 2, clientY: mr.top + mr.height / 2 }));
        await new Promise(r => setTimeout(r, 120));
        const ctx = document.querySelector('.ctx');
        if (ctx) {
          const allCitems = [].slice.call(ctx.querySelectorAll('.citem'));
          const visCitems = allCitems.filter(el => !el.hidden && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0);
          deskMenu = {
            classes: ctx.className,
            dom_citems: allCitems.length,
            visible_citems: visCitems.length,
            big_items: visCitems.filter(el => el.classList.contains('big')).length,
            has_more_fold: !!ctx.querySelector('.cmore'),
            more_text: (ctx.querySelector('.cmore') || {}).textContent || '',
          };
          SUITE_ACTIONS.close();
        }
      }

      return { specific, sub24_count: sub24.length, sub24_sample: sub24.slice(0, 25), cleanMetrics, withFilterMetrics, focusOverlap, deskMenu };
    `);

    // 1440x900 check
    await setViewport(cdp, sessionId, 1440, 900);
    await sleep(150);
    const p2_1440 = await evalJS(cdp, sessionId, `
      const stageR = document.getElementById('stage').getBoundingClientRect();
      const viewR = document.getElementById('view').getBoundingClientRect();
      const shelvesR = document.getElementById('shelves').getBoundingClientRect();
      const qbarR = document.getElementById('qbar').getBoundingClientRect();
      return {
        stage_w_pct: +(stageR.width / 1440 * 100).toFixed(1),
        view_h_pct: +(viewR.height / 900 * 100).toFixed(1),
        shelves_plus_qbar_pct: +((shelvesR.height + qbarR.height) / 900 * 100).toFixed(1),
        non_canvas_vert_pct: +(100 - (viewR.height / 900 * 100)).toFixed(1),
      };
    `);

    // Arcade radial menu edge clipping + Contrast in Desk & Arcade (P3, P7)
    await setViewport(cdp, sessionId, 1280, 800);
    const contrastHelper = `
      function parseRGBA(str) {
        const m = String(str || '').match(/rgba?\\((\\d+(?:\\.\\d+)?),\\s*(\\d+(?:\\.\\d+)?),\\s*(\\d+(?:\\.\\d+)?)(?:,\\s*(\\d+(?:\\.\\d+)?))?\\)/);
        if (!m) return [0, 0, 0, 0];
        return [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]];
      }
      function blend(fg, bg) {
        const a = fg[3];
        return [
          fg[0] * a + bg[0] * (1 - a),
          fg[1] * a + bg[1] * (1 - a),
          fg[2] * a + bg[2] * (1 - a),
          1
        ];
      }
      function effBg(el) {
        const chain = [];
        let cur = el;
        while (cur && cur.nodeType === 1) {
          const c = parseRGBA(getComputedStyle(cur).backgroundColor);
          if (c[3] > 0) chain.push(c);
          cur = cur.parentElement;
        }
        let acc = parseRGBA(getComputedStyle(document.body).backgroundColor);
        if (acc[3] === 0) acc = [255, 255, 255, 1];
        for (let i = chain.length - 1; i >= 0; i--) acc = blend(chain[i], acc);
        return acc;
      }
      function relLum(rgb) {
        const ch = rgb.slice(0, 3).map(v => {
          v /= 255;
          return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
        });
        return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
      }
      function ratio(c1, c2) {
        const l1 = relLum(c1), l2 = relLum(c2);
        return +((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05)).toFixed(2);
      }
      function auditContrast() {
        const sels = ['#sub', '.hint', '.sname', '.empty', '.fgroup', '.chip .nm', '.chip .unit', '.badge', '.sbadge', '.qb', '#tabs button', '.stab', '.fcount', '.dsub', '.qhint'];
        const seen = new Set(), out = [];
        for (const s of sels) {
          for (const el of document.querySelectorAll(s)) {
            const st = getComputedStyle(el);
            const r = el.getBoundingClientRect();
            if (st.display === 'none' || st.visibility === 'hidden' || r.width === 0 || r.height === 0) continue;
            const txt = (el.textContent || '').trim();
            if (!txt) continue;
            const key = s + '|' + st.color + '|' + st.backgroundColor + '|' + txt.slice(0, 20);
            if (seen.has(key)) continue;
            seen.add(key);
            const bg = effBg(el);
            const fg = blend(parseRGBA(st.color), bg);
            const cr = ratio(fg, bg);
            const fs = parseFloat(st.fontSize);
            const fw = parseInt(st.fontWeight, 10) || 400;
            const large = fs >= 24 || (fs >= 18.66 && fw >= 700);
            const min = large ? 3.0 : 4.5;
            out.push({ sel: s, text: txt.slice(0, 30), fontSize: fs, ratio: cr, min, pass: cr >= min, fg: st.color, bg: 'rgb(' + bg.slice(0, 3).map(Math.round).join(',') + ')' });
          }
        }
        return out;
      }
    `;

    const contrastDesk = await evalJS(cdp, sessionId, contrastHelper + `
      const all = auditContrast();
      return { total: all.length, fails: all.filter(x => !x.pass), lowest: all.slice().sort((a, b) => a.ratio - b.ratio).slice(0, 8) };
    `);

    // Switch to Arcade look and test radial menu + contrast
    await openUrl(cdp, sessionId, baseUrl + '?ds=world&viz=bar&look=arcade');
    await sleep(400);
    const arcadeCheck = await evalJS(cdp, sessionId, contrastHelper + `
      const all = auditContrast();
      // Right-click a mark near the top-left edge to test radial clipping
      const mks = [].slice.call(document.querySelectorAll('#view .mk'));
      mks.sort((a, b) => a.getBoundingClientRect().left - b.getBoundingClientRect().left);
      let radial = null;
      if (mks.length) {
        const mr = mks[0].getBoundingClientRect();
        mks[0].dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, clientX: Math.max(20, mr.left + 5), clientY: Math.max(80, mr.top + 5) }));
        await new Promise(r => setTimeout(r, 250));
        const ctx = document.querySelector('.ctx.radial');
        if (ctx) {
          const items = [].slice.call(ctx.querySelectorAll('.citem')).map(b => {
            const r = b.getBoundingClientRect();
            return { text: b.textContent.trim().slice(0, 24), left: +r.left.toFixed(1), top: +r.top.toFixed(1), right: +r.right.toFixed(1), bottom: +r.bottom.toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1), clipped: r.left < 0 || r.top < 0 || r.right > 1280 || r.bottom > 800 };
          });
          radial = { count: items.length, clipped_count: items.filter(x => x.clipped).length, clipped_items: items.filter(x => x.clipped), sample: items.slice(0, 6) };
          SUITE_ACTIONS.close();
        }
      }
      return { contrast: { total: all.length, fails: all.filter(x => !x.pass), lowest: all.slice().sort((a, b) => a.ratio - b.ratio).slice(0, 8) }, radial };
    `);

    // 320-field 2-layer scale test (P3)
    await openUrl(cdp, sessionId, baseUrl + '?ds=world&viz=bar&look=desk');
    await sleep(350);
    const scale320 = await evalJS(cdp, sessionId, `
      // Adopt a synthetic 320-field dataset across 16 folders (2 layers x 8 folders x 20 fields)
      const fields = [{ field: 'year', kind: 'time', label: 'Year' }, { field: 'region', kind: 'dim', label: 'Region' }];
      for (let i = 1; i <= 318; i++) {
        const layer = i <= 160 ? 'Claims' : 'Eligibility';
        const grp = 'Group ' + ((i % 8) + 1);
        fields.push({ field: 'f_' + i, kind: i % 3 === 0 ? 'dim' : 'measure', label: layer + ' ' + grp + ' Metric ' + i, folder: layer + ' / ' + grp });
      }
      const rows = [];
      for (let r = 0; r < 24; r++) {
        const o = { year: 2020 + (r % 4), region: ['North', 'South', 'East', 'West'][r % 4] };
        for (let i = 1; i <= 318; i++) o['f_' + i] = i % 3 === 0 ? 'Val_' + (r % 5) : (r + 1) * i;
        rows.push(o);
      }
      SUITE.adopt('scale320', 'Scale 320 Test', fields, rows);
      SUITE_APP.pickDataset('scale320');
      await new Promise(r => setTimeout(r, 250));
      const fgroups = [].slice.call(document.querySelectorAll('#pane-fields .fgroup'));
      const closedGroups = fgroups.filter(g => g.dataset.open === '0').length;
      const visibleChipsBefore = [].slice.call(document.querySelectorAll('#pane-fields .chip')).filter(c => !c.hidden && getComputedStyle(c).display !== 'none').length;
      const q = document.querySelector('#pane-fields .fsearch');
      let searchMs = null, visibleAfter = null;
      if (q) {
        const t0 = performance.now();
        q.value = 'Metric 215';
        q.dispatchEvent(new Event('input', { bubbles: true }));
        searchMs = +(performance.now() - t0).toFixed(2);
        visibleAfter = [].slice.call(document.querySelectorAll('#pane-fields .chip')).filter(c => !c.hidden && getComputedStyle(c).display !== 'none').length;
      }
      return { total_fields: fields.length, fgroup_count: fgroups.length, closed_groups: closedGroups, visible_chips_before: visibleChipsBefore, search_ms: searchMs, visible_after_search: visibleAfter, has_more_btn: !!document.querySelector('#pane-fields .fmore') };
    `);

    // ------------------------------------------------------------
    // 2. FILTER DIALOG & FORMULA EDITOR AUDIT (P5)
    // ------------------------------------------------------------
    await openUrl(cdp, sessionId, baseUrl + '?ds=world&viz=bar&look=desk');
    await sleep(350);
    const p5_forms = await evalJS(cdp, sessionId, `
      function auditFormControls(root) {
        const ctrls = [].slice.call(root.querySelectorAll('input, select, textarea'));
        return ctrls.map(c => {
          const wrapLabel = c.closest('label');
          const forLabel = c.id ? root.querySelector('label[for="' + c.id + '"]') : null;
          const aria = c.getAttribute('aria-label') || c.getAttribute('aria-labelledby') || '';
          return {
            tag: c.tagName.toLowerCase(),
            type: c.type || '',
            cls: c.className || '',
            placeholder: c.placeholder || '',
            has_visible_label: !!(wrapLabel || forLabel),
            has_aria_label: !!aria,
            aria_invalid: c.getAttribute('aria-invalid'),
            aria_describedby: c.getAttribute('aria-describedby'),
          };
        });
      }

      // Focus a trigger chip before opening Filter dialog
      const triggerChip = document.querySelector('#pane-fields .chip[data-field="region"]');
      if (triggerChip) triggerChip.focus();
      SUITE_FILTERS.dialog('region');
      await new Promise(r => setTimeout(r, 120));

      const dlg = document.getElementById('fdlg');
      const genCtrls = auditFormControls(dlg).filter(c => c.type !== 'checkbox');
      const okBtnText = (dlg.querySelector('.dfoot .dchip.on') || {}).textContent || '';

      // Test wildcard silent override on General tab
      const boxes = [].slice.call(dlg.querySelectorAll('.qlist input[type="checkbox"]'));
      if (boxes.length >= 2) { boxes[0].checked = false; boxes[0].dispatchEvent(new Event('change')); }
      const wild = dlg.querySelector('input.qtext');
      let wildOverride = null;
      if (wild) {
        wild.value = 'Eur*';
        wild.dispatchEvent(new Event('input'));
        await new Promise(r => setTimeout(r, 50));
        wildOverride = {
          prev_text: (dlg.querySelector('.dprev') || {}).textContent || '',
          checkboxes_disabled: boxes.every(b => b.disabled),
          checkboxes_still_enabled_count: boxes.filter(b => !b.disabled).length,
        };
      }

      // Switch to Condition and Top tabs to audit controls there too
      const tabs = [].slice.call(dlg.querySelectorAll('.dtab'));
      tabs[1].click();
      await new Promise(r => setTimeout(r, 60));
      const condCtrls = auditFormControls(dlg);
      tabs[2].click();
      await new Promise(r => setTimeout(r, 60));
      const topCtrls = auditFormControls(dlg);

      // Press Escape and check focus return
      dlg.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
      await new Promise(r => setTimeout(r, 80));
      const dlgStillOpen = !!document.getElementById('fdlg');
      const focusReturnedToTrigger = document.activeElement === triggerChip;
      const activeAfterClose = document.activeElement ? document.activeElement.tagName + '#' + document.activeElement.id : 'none';

      // Now open fresh New Calculated Field (calcEditor)
      SUITE_SEM.calcEditor(null, null);
      await new Promise(r => setTimeout(r, 120));
      const calc = document.querySelector('.scalc');
      const initStatClass = calc ? (calc.querySelector('.sstat') || {}).className : '';
      const initStatText = calc ? (calc.querySelector('.sstat') || {}).textContent : '';
      const calcCtrls = calc ? auditFormControls(calc) : [];
      // Inject an unknown field error to inspect recovery UX
      let errCheck = null;
      if (calc && calc.ta) {
        calc.ta.value = 'SUM([Populatn])';
        calc.run();
        await new Promise(r => setTimeout(r, 60));
        errCheck = {
          stat_text: (calc.querySelector('.sstat') || {}).textContent || '',
          has_one_click_fix_btn: !!calc.querySelector('.sstat button'),
          ta_aria_invalid: calc.ta.getAttribute('aria-invalid'),
          ta_aria_describedby: calc.ta.getAttribute('aria-describedby'),
        };
      }

      return {
        filter_dialog: {
          ok_cta_text: okBtnText,
          general_non_checkbox_ctrls: genCtrls,
          condition_ctrls: condCtrls,
          top_ctrls: topCtrls,
          unlabelled_total: genCtrls.concat(condCtrls, topCtrls).filter(c => !c.has_visible_label).length,
          no_label_and_no_aria_total: genCtrls.concat(condCtrls, topCtrls).filter(c => !c.has_visible_label && !c.has_aria_label).length,
          wildOverride,
          dlgStillOpen,
          focusReturnedToTrigger,
          activeAfterClose,
        },
        formula_editor: {
          init_stat_class: initStatClass,
          init_stat_text: initStatText,
          controls: calcCtrls,
          textarea_has_visible_label: (calcCtrls.find(c => c.tag === 'textarea') || {}).has_visible_label || false,
          errCheck,
        },
      };
    `);

    // ------------------------------------------------------------
    // 3. SOURCE / MODEL RELATIONSHIPS & OWN DATA AUDIT (P6)
    // ------------------------------------------------------------
    await openUrl(cdp, sessionId, baseUrl + '?ds=gb-students&viz=bar&look=desk');
    await sleep(400);
    const p6_source_own = await evalJS(cdp, sessionId, `
      SUITE_APP.setTab('source');
      await new Promise(r => setTimeout(r, 150));
      const smap = document.querySelector('#pane-source .smap');
      const lines = smap ? [].slice.call(smap.querySelectorAll('.srelline')) : [];
      const tables = smap ? [].slice.call(smap.querySelectorAll('.stable')) : [];
      const directSvgTitles = smap ? [].slice.call(smap.children).filter(c => c.tagName.toLowerCase() === 'title').length : 0;
      const lineNestedTitles = lines.reduce((a, l) => a + l.querySelectorAll('title').length, 0);
      const lineStrokeWidths = lines.map(l => getComputedStyle(l).strokeWidth);

      // Test Enter / Space on first .srelline
      let lineEnterOpensMenu = false, lineClickOpensMenu = false;
      if (lines.length) {
        lines[0].focus();
        lines[0].dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
        await new Promise(r => setTimeout(r, 60));
        lineEnterOpensMenu = !!document.querySelector('.ctx');
        lines[0].dispatchEvent(new MouseEvent('click', { bubbles: true }));
        await new Promise(r => setTimeout(r, 60));
        lineClickOpensMenu = !!document.querySelector('.ctx');
      }

      // Test Enter on a non-current .stable
      let tableEnterSwitches = false;
      const otherTable = tables.find(t => t.dataset.table !== SUITE_APP.st.ds);
      if (otherTable) {
        const beforeDs = SUITE_APP.st.ds;
        otherTable.focus();
        otherTable.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
        await new Promise(r => setTimeout(r, 80));
        tableEnterSwitches = SUITE_APP.st.ds !== beforeDs;
      }

      const loopHeading = (document.querySelector('#pane-source .sloop h5') || {}).textContent || '';
      const loopHint = (document.querySelector('#pane-source .sloop .hint') || {}).textContent || '';
      const ctxCount = document.querySelectorAll('#pane-source .sctxb').length;

      // Test Open Your Own Data dialog (#owndlg)
      const owndlg = SUITE_OWN.dialog();
      await new Promise(r => setTimeout(r, 100));
      const ownLabelsCount = owndlg.querySelectorAll('label').length;
      const ta = owndlg.querySelector('textarea.ownpaste');
      ta.value = '{broken json';
      const useBtn = owndlg.querySelector('.dfoot button');
      useBtn.click();
      await new Promise(r => setTimeout(r, 100));
      const badJsonInlineErr = !!owndlg.querySelector('.sstat, .swarn, [role="alert"]');
      const badJsonToastText = (document.getElementById('toast') || {}).textContent || '';

      // Now load a valid small CSV and inspect chooser Forget button
      ta.value = 'name,amount\\nNorth,12\\nSouth,9';
      useBtn.click();
      await new Promise(r => setTimeout(r, 150));
      const loadedOwnDs = SUITE_APP.st.ds;
      SUITE_APP.chooser(true);
      await new Promise(r => setTimeout(r, 120));
      const forgetEl = document.querySelector('#dsgrid .ownforget');
      let forgetCheck = null;
      if (forgetEl) {
        const tag = forgetEl.tagName.toLowerCase();
        const role = forgetEl.getAttribute('role');
        const insideCardButton = !!forgetEl.closest('button.dscard');
        const r = forgetEl.getBoundingClientRect();
        forgetEl.click();
        await new Promise(r => setTimeout(r, 100));
        const stillExists = !!SUITE.byId('datasets', loadedOwnDs);
        const toastBtns = [].slice.call(document.querySelectorAll('#toast button')).map(b => b.textContent.trim());
        const toastHasUndo = toastBtns.some(t => /undo/i.test(t));
        forgetCheck = { tag, role, insideCardButton, w: +r.width.toFixed(1), h: +r.height.toFixed(1), deletedImmediatelyWithoutConfirm: !stillExists, toastBtns, toastHasUndo };
      }

      return {
        source_svg: {
          line_count: lines.length,
          table_count: tables.length,
          direct_svg_title_count: directSvgTitles,
          line_nested_title_count: lineNestedTitles,
          line_stroke_widths: lineStrokeWidths,
          lineEnterOpensMenu,
          lineClickOpensMenu,
          tableEnterSwitches,
          loopHeading,
          loopHint: loopHint.slice(0, 180),
          ctxCount,
        },
        owndata: {
          own_visible_label_count: ownLabelsCount,
          badJsonInlineErr,
          badJsonToastText,
          loadedOwnDs,
          forgetCheck,
        },
      };
    `);

    // ------------------------------------------------------------
    // 4. DOGFOOD CHECK ON GENERATED usability_trees.html
    // ------------------------------------------------------------
    let dogfood = null;
    const viewerHtml = path.join(__dirname, 'usability_trees.html');
    if (fs.existsSync(viewerHtml)) {
      await openUrl(cdp, sessionId, pathToFileURL(viewerHtml).href);
      await sleep(300);
      dogfood = await evalJS(cdp, sessionId, `
        const btns = [].slice.call(document.querySelectorAll('button, a, input'));
        const sub24 = btns.filter(b => { const r = b.getBoundingClientRect(); return r.width < 24 || r.height < 24; }).length;
        const q = document.getElementById('cat-q');
        q.value = 'Fitts';
        q.dispatchEvent(new Event('input'));
        const fittsMatches = [].slice.call(document.querySelectorAll('#cat-body tr')).filter(t => !t.hidden).length;
        return {
          nodes: document.querySelectorAll('.node').length,
          catalogue_rows: document.querySelectorAll('#cat-body tr').length,
          sub24_controls: sub24,
          search_has_visible_label: !!document.querySelector('label[for="cat-q"]'),
          fitts_filter_matches: fittsMatches,
        };
      `);
    }

    results.predictions = {
      P1_P2_P3_P4_1280: p1_p2_1280,
      P2_1440: p2_1440,
      P3_scale320: scale320,
      P3_P7_arcade: arcadeCheck,
      P7_desk_contrast: contrastDesk,
      P5_forms: p5_forms,
      P6_source_owndata: p6_source_own,
      dogfood_viewer: dogfood,
    };

    fs.writeFileSync(OUT_JSON, JSON.stringify(results, null, 2) + '\n', 'utf8');
    console.log('Wrote ' + path.relative(REPO, OUT_JSON));
    console.log('SUMMARY:');
    console.log('  P1 sub-24px visible controls at 1280x800:', p1_p2_1280.sub24_count,
      '| #lip:', JSON.stringify(p1_p2_1280.specific.lip),
      '| .fx:', JSON.stringify(p1_p2_1280.specific.fx_filter),
      '| .chipfilt:', JSON.stringify(p1_p2_1280.specific.chipfilt));
    console.log('  P2 1280x800 clean non-canvas vert %:', p1_p2_1280.cleanMetrics.non_canvas_vert_pct,
      '| with filter:', p1_p2_1280.withFilterMetrics.non_canvas_vert_pct,
      '| 1440x900:', p2_1440.non_canvas_vert_pct);
    console.log('  P3 qbar buttons:', p1_p2_1280.specific.qbar_buttons.length,
      '| desk mark menu:', JSON.stringify(p1_p2_1280.deskMenu),
      '| arcade radial clipped:', arcadeCheck.radial ? arcadeCheck.radial.clipped_count + '/' + arcadeCheck.radial.count : 'n/a',
      '| 320-field search ms:', scale320.search_ms, 'closed_groups:', scale320.closed_groups + '/' + scale320.fgroup_count);
    console.log('  P4 chip:focus .about overlap:', JSON.stringify(p1_p2_1280.focusOverlap));
    console.log('  P5 filter unlabelled:', p5_forms.filter_dialog.unlabelled_total,
      '| no label & no aria:', p5_forms.filter_dialog.no_label_and_no_aria_total,
      '| OK text:', p5_forms.filter_dialog.ok_cta_text,
      '| wild checkboxes disabled:', p5_forms.filter_dialog.wildOverride && p5_forms.filter_dialog.wildOverride.checkboxes_disabled,
      '| focusReturned:', p5_forms.filter_dialog.focusReturnedToTrigger,
      '| calc init bad:', p5_forms.formula_editor.init_stat_class, JSON.stringify(p5_forms.formula_editor.init_stat_text));
    console.log('  P6 svg line Enter/Click:', p6_source_own.source_svg.lineEnterOpensMenu, '/', p6_source_own.source_svg.lineClickOpensMenu,
      '| table Enter:', p6_source_own.source_svg.tableEnterSwitches,
      '| svg direct titles vs nested:', p6_source_own.source_svg.direct_svg_title_count, '/', p6_source_own.source_svg.line_nested_title_count,
      '| owndlg labels:', p6_source_own.owndata.own_visible_label_count,
      '| inline err:', p6_source_own.owndata.badJsonInlineErr,
      '| forget immediate/undo:', JSON.stringify(p6_source_own.owndata.forgetCheck));
    console.log('  P7 contrast fails Desk:', contrastDesk.fails.length, '| Arcade:', arcadeCheck.contrast.fails.length);
  } finally {
    cdp.close();
    try { browser.proc.kill(); } catch (_) {}
    try { fs.rmSync(browser.userDir, { recursive: true, force: true }); } catch (_) {}
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
