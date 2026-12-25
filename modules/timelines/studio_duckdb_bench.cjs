// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Drives real Chrome (GPU) via Playwright against studio_duckdb_server.py (spawned in-process so Windows
// sandbox localhost works cleanly) and measures every I1-I8 move against rows/interactions.csv budgets.
//
// Usage: node studio_duckdb_bench.cjs --data DIR --mode live|rolled [--reps 3] [--scale 20] [--screenshot PATH]
const fs = require('fs');
const path = require('path');
const os = require('os');
const { spawn } = require('child_process');
// Local tool paths come from the environment, falling back to the DERPYBase layout under your home folder.
const { chromium } = require(process.env.PLAYWRIGHT_PATH || path.join(os.homedir(), 'DERPYBase/.sandbox/site-deps/node_modules/playwright'));

const PY = process.env.DERPY_PYTHON || path.join(os.homedir(), 'AppData/Local/DERPYBase/venv/Scripts/python.exe');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const SERVER = path.join(__dirname, 'studio_duckdb_server.py');

const BUDGETS = { I1: 1000, I2: 300, I3: 150, I4: 500, I5: 500, I6: 100, I7: 50, I8: 2000 };

function parseArgs(argv) {
  const o = { mode: 'live', reps: 3, threads: 32, scale: 20, screenshot: '' };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    if (k === '--data') o.data = argv[++i];
    else if (k === '--mode') o.mode = argv[++i];
    else if (k === '--reps') o.reps = Number(argv[++i]);
    else if (k === '--threads') o.threads = Number(argv[++i]);
    else if (k === '--scale') o.scale = Number(argv[++i]);
    else if (k === '--screenshot') o.screenshot = argv[++i];
  }
  return o;
}

const median = arr => {
  const s = [...arr].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

async function startServer(opts) {
  return new Promise((resolve, reject) => {
    const proc = spawn(PY, [SERVER, '--data', opts.data, '--mode', opts.mode, '--threads', String(opts.threads), '--port', '0'], {
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    let buf = '';
    let errBuf = '';
    proc.stderr.on('data', d => { errBuf += d.toString(); });
    proc.stdout.on('data', d => {
      buf += d.toString();
      const idx = buf.indexOf('\n');
      if (idx !== -1) {
        try {
          const info = JSON.parse(buf.slice(0, idx));
          resolve({ proc, info });
        } catch (e) {
          reject(new Error('Bad server banner: ' + buf + ' ' + errBuf));
        }
      }
    });
    proc.on('exit', code => {
      reject(new Error(`Server exited early (${code}): ${errBuf}`));
    });
  });
}

(async () => {
  const opts = parseArgs(process.argv);
  const { proc, info } = await startServer(opts);
  const url = `http://127.0.0.1:${info.port}/`;
  let browser;
  try {
    browser = await chromium.launch({
      executablePath: CHROME,
      headless: true,
      args: ['--mute-audio', '--enable-unsafe-webgpu'],
    });
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    const pageErrors = [];
    page.on('pageerror', e => pageErrors.push(String(e)));

    await page.goto(url, { waitUntil: 'domcontentloaded' });
    const gpuInfo = await page.evaluate(() => {
      const c = document.createElement('canvas');
      const gl = c.getContext('webgl2');
      const dbg = gl && gl.getExtension('WEBGL_debug_renderer_info');
      return dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'unknown';
    });

    const stats = {};
    const record = (id, runs, extra = {}) => {
      const totals = runs.map(r => r.total_ms);
      const dbMs = runs.map(r => r.server_ms !== undefined ? r.server_ms : (r.refresh_server_ms + r.dash_server_ms));
      const med = Number(median(totals).toFixed(2));
      const best = Number(Math.min(...totals).toFixed(2));
      const dbMed = Number(median(dbMs).toFixed(2));
      stats[id] = {
        budget_ms: BUDGETS[id],
        best_ms: best,
        median_ms: med,
        db_median_ms: dbMed,
        snappy: med <= BUDGETS[id],
        runs_ms: totals.map(x => Number(x.toFixed(2))),
        ...extra,
      };
    };

    // I1: Open 4-tile dashboard
    const rI1 = [];
    for (let i = 0; i < opts.reps; i++) rI1.push(await page.evaluate(() => window.runI1Open()));
    record('I1', rI1, { first_tile_med_ms: Number(median(rI1.map(x => x.first_ms)).toFixed(2)), kpi: rI1[0].kpi });

    if (opts.screenshot) {
      await page.screenshot({ path: opts.screenshot, fullPage: true });
    }

    // I2: Filter county C17 (then reset to all between reps)
    const rI2 = [];
    const counties = ['17', '23', '42'];
    for (let i = 0; i < opts.reps; i++) {
      rI2.push(await page.evaluate(c => window.runI2Filter(c), counties[i % counties.length]));
    }
    await page.evaluate(() => window.runI2Filter('all'));
    record('I2', rI2, { filtered_kpi_c17: rI2[0].kpi });

    // I3: Cross-highlight county share across tiles
    const rI3 = [];
    for (let i = 0; i < opts.reps; i++) {
      rI3.push(await page.evaluate(c => window.runI3CrossHighlight(c), counties[i % counties.length]));
    }
    record('I3', rI3);

    // I4: Drill month 24 -> daily and back
    const rI4 = [];
    const months = [24, 30, 36];
    for (let i = 0; i < opts.reps; i++) {
      rI4.push(await page.evaluate(m => window.runI4Drill(m), months[i % months.length]));
    }
    record('I4', rI4, { back_med_ms: Number(median(rI4.map(x => x.back_ms)).toFixed(2)), days: rI4[0].days });

    // I5: Swap measure (paid -> pmpm -> mms -> paid)
    const rI5 = [];
    const meas = ['pmpm', 'mms', 'paid'];
    for (let i = 0; i < opts.reps; i++) {
      rI5.push(await page.evaluate(m => window.runI5SwapMeasure(m), meas[i % meas.length]));
    }
    record('I5', rI5);

    // I6: Hover tooltip with embedded sparkline
    const rI6 = [];
    for (let i = 0; i < opts.reps; i++) {
      rI6.push(await page.evaluate(c => window.runI6Tooltip(c), counties[i % counties.length]));
    }
    record('I6', rI6, { points: rI6[0].points });

    // I7: As-of date slider drag (6 distinct days -> median frame time & FPS)
    const rI7 = [];
    const days = [19100, 19250, 19400, 19523, 19650, 19800];
    for (const d of days) {
      rI7.push(await page.evaluate(x => window.runI7AsOfSlider(x), d));
    }
    const i7Med = Number(median(rI7.map(x => x.total_ms)).toFixed(2));
    record('I7', rI7, {
      fps: Number((1000 / Math.max(0.01, i7Med)).toFixed(1)),
      sample_entities_19523: rI7[3].entities,
      sample_held_19523: rI7[3].held,
    });

    // I8: Late-file refresh
    const rI8 = [];
    const i8Reps = Math.min(2, opts.reps);
    for (let i = 0; i < i8Reps; i++) {
      rI8.push(await page.evaluate(() => window.runI8Refresh()));
      await page.evaluate(() => window.runI8Reset());
    }
    record('I8', rI8, {
      delta_paid_cents: rI8[0].delta_paid_cents,
      post_refresh_paid_cents: rI8[0].kpi.paid_cents,
    });

    const allSnappy = Object.values(stats).every(s => s.snappy);
    const failedMoves = Object.entries(stats).filter(([, s]) => !s.snappy).map(([k, s]) => `${k}(${s.median_ms}ms>${s.budget_ms}ms)`);
    console.log(JSON.stringify({
      scale: opts.scale,
      mode: opts.mode,
      threads: opts.threads,
      build_roll_ms: info.build_roll_ms,
      gpu: gpuInfo,
      all_snappy: allSnappy,
      failed_moves: failedMoves,
      page_errors: pageErrors,
      interactions: stats,
    }));
  } finally {
    if (browser) await browser.close();
    proc.kill();
  }
})().catch(e => {
  console.error(e);
  process.exit(1);
});
