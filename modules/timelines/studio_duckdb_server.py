# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Local Studio HTTP + DuckDB server for I1-I8 snappy ceiling measurements (cloud/316, cloud/317).

Serves a real 4-tile interactive Studio dashboard (county bar chart, monthly trend, top-N table,
KPI cards, filter card, cross-highlight, day/member drill, measure swap, hover sparkline tooltip,
as-of date slider with held counts, and late-file refresh) backed by plain DuckDB.

Two modes:
  --mode live   : plain DuckDB live SQL directly against coded tables (zero pre-built rollups)
  --mode rolled : Studio's current DuckDB stack (pre-built rollup surface for I1/I2/I3/I5/I6,
                  live DuckDB for I4 drill, I7 as-of slider, and I8 late-file refresh + re-roll)

Usage:
  python studio_duckdb_server.py --data DIR --mode live --port 0
"""
import argparse
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import duckdb

LOCK = threading.Lock()
CON = None
MODE = 'live'
DATASET = 'gearwell'
APPENDED = False
BUILD_ROLL_MS = 0.0

HTML_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>DERPYBase Studio · DuckDB Ceiling (I1–I8)</title>
<style>
  :root { --bg:#0f1419; --card:#171f27; --ink:#e8eef5; --muted:#8fa2b7; --acc:#4db8ff; --hi:#ffb84d; --held:#ff6b6b; --line:#273442; }
  * { box-sizing:border-box; }
  body { margin:0; font:13px/1.4 system-ui,Segoe UI,sans-serif; background:var(--bg); color:var(--ink); }
  header { display:flex; gap:12px; align-items:center; padding:10px 16px; border-bottom:1px solid var(--line); background:#121820; flex-wrap:wrap; }
  header h1 { font-size:15px; margin:0; font-weight:600; }
  .ctrl { display:flex; align-items:center; gap:6px; background:var(--card); padding:4px 8px; border-radius:6px; border:1px solid var(--line); }
  select, button, input[type=range] { background:#0f1419; color:var(--ink); border:1px solid var(--line); border-radius:4px; padding:3px 7px; font-size:12px; cursor:pointer; }
  button.active { border-color:var(--acc); color:var(--acc); }
  .kpis { display:grid; grid-template-columns:repeat(4,1fr); gap:10px; padding:10px 16px 0; }
  .kpi { background:var(--card); border:1px solid var(--line); border-radius:8px; padding:10px 12px; }
  .kpi .lbl { color:var(--muted); font-size:11px; text-transform:uppercase; }
  .kpi .val { font-size:20px; font-weight:700; margin-top:2px; font-variant-numeric:tabular-nums; }
  .grid { display:grid; grid-template-columns:1.1fr 1.1fr 0.8fr; gap:10px; padding:10px 16px; }
  .tile { background:var(--card); border:1px solid var(--line); border-radius:8px; padding:10px 12px; min-height:310px; position:relative; }
  .tile h2 { margin:0 0 8px; font-size:13px; color:var(--muted); display:flex; justify-content:space-between; }
  canvas { display:block; width:100%; height:250px; }
  table { width:100%; border-collapse:collapse; font-size:12px; font-variant-numeric:tabular-nums; }
  th, td { text-align:right; padding:3px 5px; border-bottom:1px solid var(--line); }
  th:first-child, td:first-child { text-align:left; }
  tr.hl { background:rgba(255,184,77,0.18); }
  #tooltip { position:fixed; display:none; pointer-events:none; background:#0b1015; border:1px solid var(--acc); border-radius:6px; padding:8px; z-index:99; width:240px; box-shadow:0 6px 20px rgba(0,0,0,0.5); }
  #tooltip .tt-title { font-weight:600; margin-bottom:4px; }
  #asof-bar { margin:0 16px 12px; background:var(--card); border:1px solid var(--line); border-radius:8px; padding:8px 12px; display:flex; align-items:center; gap:12px; }
  #asof-bar canvas { width:520px; height:42px; }
  .badge { font-size:11px; padding:2px 6px; border-radius:4px; background:rgba(255,107,107,0.16); color:var(--held); }
</style>
</head>
<body>
<header>
  <h1>DERPYBase Studio · DuckDB</h1>
  <div class="ctrl">County:
    <select id="filter-county"><option value="all">All counties</option></select>
  </div>
  <div class="ctrl">Measure:
    <button id="m-paid" class="active" data-m="paid">Paid ($)</button>
    <button id="m-pmpm" data-m="pmpm">PMPM ($)</button>
    <button id="m-mms" data-m="mms">Member-Months</button>
  </div>
  <div class="ctrl">
    <button id="btn-drill">Drill Month 24 → Days</button>
    <button id="btn-back" style="display:none">← Back</button>
    <button id="btn-refresh">Late File Refresh (I8)</button>
  </div>
  <div class="ctrl" id="status-line">loading…</div>
</header>

<div class="kpis" id="tile-kpi">
  <div class="kpi"><div class="lbl">Total Paid</div><div class="val" id="k-paid">—</div></div>
  <div class="kpi"><div class="lbl">Member-Months</div><div class="val" id="k-mms">—</div></div>
  <div class="kpi"><div class="lbl">Overall PMPM</div><div class="val" id="k-pmpm">—</div></div>
  <div class="kpi"><div class="lbl">Unmappable / Held</div><div class="val" id="k-held" style="color:var(--held)">—</div></div>
</div>

<div class="grid">
  <div class="tile" id="tile-county">
    <h2><span>County Breakdown</span><span id="c-meta"></span></h2>
    <canvas id="cv-county" width="520" height="250"></canvas>
  </div>
  <div class="tile" id="tile-trend">
    <h2><span id="trend-title">Monthly Trend</span><span id="t-meta"></span></h2>
    <canvas id="cv-trend" width="520" height="250"></canvas>
  </div>
  <div class="tile" id="tile-top">
    <h2><span>Top Counties</span><span id="top-meta"></span></h2>
    <table id="tbl-top"><thead><tr><th>County</th><th>Paid</th><th>MMs</th><th>PMPM</th></tr></thead><tbody></tbody></table>
  </div>
</div>

<div id="asof-bar">
  <strong>As-Of Slider (I7):</strong>
  <input id="asof-slider" type="range" min="19000" max="20050" step="30" value="19523" style="width:220px">
  <span id="asof-day">day 19523</span>
  <span class="badge" id="asof-held">held: —</span>
  <span id="asof-total" style="color:var(--muted)">entities: —</span>
  <canvas id="cv-asof" width="520" height="42"></canvas>
</div>

<div id="tooltip">
  <div class="tt-title" id="tt-title"></div>
  <div id="tt-val" style="font-size:11px;color:var(--muted);margin-bottom:4px"></div>
  <canvas id="cv-tt" width="220" height="58"></canvas>
</div>

<script>
window.__studio = {
  measure: 'paid',
  county: 'all',
  highlightCounty: null,
  drilledMonth: null,
  lastData: null,
  lastAsOf: null,
  lastDrill: null,
  lastTooltip: null,
  firstTileMs: null,
  allTilesMs: null,
  ready: false,
  log: [],
};

const fmtMoney = c => '$' + (c / 100).toLocaleString('en-US', { maximumFractionDigits: 0 });
const fmtPmpm = (c, m) => m > 0 ? '$' + (c / 100 / m).toFixed(2) : '—';
const nextPaint = () => new Promise(r => requestAnimationFrame(r));

function metricVal(row) {
  if (window.__studio.measure === 'paid') return row.paid_cents / 100;
  if (window.__studio.measure === 'mms') return row.mms;
  return row.mms > 0 ? (row.paid_cents / 100 / row.mms) : 0;
}

function drawCountyBars(counties, hlCounty) {
  const cv = document.getElementById('cv-county');
  const ctx = cv.getContext('2d');
  ctx.clearRect(0, 0, cv.width, cv.height);
  const top = counties.slice(0, 30);
  const maxV = Math.max(1, ...top.map(metricVal));
  const bw = Math.max(4, Math.floor((cv.width - 20) / Math.max(1, top.length)) - 2);
  top.forEach((r, i) => {
    const v = metricVal(r);
    const h = Math.max(2, (v / maxV) * (cv.height - 28));
    const x = 10 + i * (bw + 2);
    const y = cv.height - 18 - h;
    ctx.fillStyle = (hlCounty !== null && r.county === hlCounty) ? '#ffb84d' : (r.county < 0 ? '#ff6b6b' : '#4db8ff');
    if (hlCounty !== null && r.county !== hlCounty) ctx.globalAlpha = 0.32;
    ctx.fillRect(x, y, bw, h);
    ctx.globalAlpha = 1.0;
  });
  document.getElementById('c-meta').textContent = `${counties.length} counties`;
}

function drawTrend(months, hlMonths) {
  const cv = document.getElementById('cv-trend');
  const ctx = cv.getContext('2d');
  ctx.clearRect(0, 0, cv.width, cv.height);
  const maxV = Math.max(1, ...months.map(metricVal));
  const pad = 16;
  const w = cv.width - pad * 2, h = cv.height - 28;
  ctx.strokeStyle = '#4db8ff';
  ctx.lineWidth = 2;
  ctx.beginPath();
  months.forEach((r, i) => {
    const x = pad + (i / Math.max(1, months.length - 1)) * w;
    const y = cv.height - 18 - (metricVal(r) / maxV) * h;
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();
  if (hlMonths && hlMonths.length) {
    ctx.strokeStyle = '#ffb84d';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    hlMonths.forEach((r, i) => {
      const x = pad + (i / Math.max(1, months.length - 1)) * w;
      const y = cv.height - 18 - (metricVal(r) / maxV) * h;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  document.getElementById('t-meta').textContent = `${months.length} periods`;
}

function drawTopTable(counties, hlCounty) {
  const tb = document.querySelector('#tbl-top tbody');
  tb.innerHTML = counties.slice(0, 10).map(r =>
    `<tr class="${hlCounty === r.county ? 'hl' : ''}"><td>${r.county < 0 ? 'HELD (-1)' : 'C' + String(r.county).padStart(2,'0')}</td><td>${fmtMoney(r.paid_cents)}</td><td>${r.mms.toLocaleString()}</td><td>${fmtPmpm(r.paid_cents, r.mms)}</td></tr>`
  ).join('');
  document.getElementById('top-meta').textContent = window.__studio.measure;
}

function drawKPIs(kpi) {
  document.getElementById('k-paid').textContent = fmtMoney(kpi.paid_cents);
  document.getElementById('k-mms').textContent = kpi.mms.toLocaleString();
  document.getElementById('k-pmpm').textContent = fmtPmpm(kpi.paid_cents, kpi.mms);
  document.getElementById('k-held').textContent = fmtMoney(kpi.held_paid_cents || 0);
}

function drawAsOf(data) {
  document.getElementById('asof-day').textContent = 'day ' + data.day;
  document.getElementById('asof-held').textContent = 'held: ' + (data.held_count || 0).toLocaleString();
  document.getElementById('asof-total').textContent = 'entities: ' + data.total_entities.toLocaleString() + ' (' + data.server_ms + ' ms)';
  const cv = document.getElementById('cv-asof');
  const ctx = cv.getContext('2d');
  ctx.clearRect(0, 0, cv.width, cv.height);
  const top = data.rows.slice(0, 44);
  const maxV = Math.max(1, ...top.map(r => r[2]));
  const bw = Math.max(3, Math.floor(cv.width / Math.max(1, top.length)) - 1);
  top.forEach((r, i) => {
    const h = Math.max(2, (r[2] / maxV) * (cv.height - 4));
    ctx.fillStyle = r[1] === 1 ? '#4db8ff' : '#ffb84d';
    ctx.fillRect(i * (bw + 1), cv.height - h, bw, h);
  });
}

function drawTooltip(county, data) {
  const tt = document.getElementById('tooltip');
  tt.style.display = 'block';
  tt.style.left = '220px';
  tt.style.top = '180px';
  document.getElementById('tt-title').textContent = 'County C' + String(county).padStart(2, '0');
  document.getElementById('tt-val').textContent = `${data.rows.length} months · ${fmtMoney(data.total_paid)} (${data.server_ms} ms)`;
  const cv = document.getElementById('cv-tt');
  const ctx = cv.getContext('2d');
  ctx.clearRect(0, 0, cv.width, cv.height);
  const maxV = Math.max(1, ...data.rows.map(r => r[1]));
  ctx.strokeStyle = '#ffb84d';
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  data.rows.forEach((r, i) => {
    const x = 4 + (i / Math.max(1, data.rows.length - 1)) * (cv.width - 8);
    const y = cv.height - 4 - (r[1] / maxV) * (cv.height - 8);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();
}

async function loadDashboard(county, measure, measureFirst = false) {
  const t0 = performance.now();
  const r = await fetch(`/api/dashboard?county=${encodeURIComponent(county)}&measure=${encodeURIComponent(measure)}`);
  const data = await r.json();
  window.__studio.lastData = data;
  drawKPIs(data.kpi);
  let firstMs;
  if (measureFirst) {
    await nextPaint();
    firstMs = performance.now() - t0;
  }
  drawCountyBars(data.counties, window.__studio.highlightCounty);
  drawTrend(data.months, null);
  drawTopTable(data.counties, window.__studio.highlightCounty);
  await nextPaint();
  const allMs = performance.now() - t0;
  if (!measureFirst) firstMs = allMs;
  document.getElementById('status-line').textContent = `mode=${data.mode} · db=${data.server_ms}ms · paint=${allMs.toFixed(1)}ms`;
  return { server_ms: data.server_ms, first_ms: firstMs, all_ms: allMs, kpi: data.kpi };
}

window.runI1Open = async () => {
  const t0 = performance.now();
  const res = await loadDashboard('all', 'paid', true);
  // populate filter options once
  const sel = document.getElementById('filter-county');
  if (sel.options.length <= 1 && window.__studio.lastData) {
    window.__studio.lastData.counties.slice(0, 88).forEach(c => {
      if (c.county >= 0) {
        const o = document.createElement('option');
        o.value = String(c.county);
        o.textContent = 'C' + String(c.county).padStart(2, '0');
        sel.appendChild(o);
      }
    });
  }
  window.__studio.firstTileMs = res.first_ms;
  window.__studio.allTilesMs = performance.now() - t0;
  window.__studio.ready = true;
  return { server_ms: res.server_ms, first_ms: res.first_ms, total_ms: window.__studio.allTilesMs, kpi: res.kpi };
};

window.runI2Filter = async (countyVal) => {
  const t0 = performance.now();
  window.__studio.county = String(countyVal);
  document.getElementById('filter-county').value = String(countyVal);
  const res = await loadDashboard(window.__studio.county, window.__studio.measure);
  return { server_ms: res.server_ms, total_ms: performance.now() - t0, kpi: res.kpi };
};

window.runI3CrossHighlight = async (countyVal) => {
  const t0 = performance.now();
  window.__studio.highlightCounty = Number(countyVal);
  const r = await fetch(`/api/highlight?county=${encodeURIComponent(countyVal)}`);
  const data = await r.json();
  drawCountyBars(window.__studio.lastData.counties, window.__studio.highlightCounty);
  drawTrend(window.__studio.lastData.months, data.months);
  drawTopTable(window.__studio.lastData.counties, window.__studio.highlightCounty);
  await nextPaint();
  return { server_ms: data.server_ms, total_ms: performance.now() - t0, rows: data.months.length };
};

window.runI4Drill = async (monthVal) => {
  const t0 = performance.now();
  window.__studio.drilledMonth = Number(monthVal);
  const r = await fetch(`/api/drill?month=${encodeURIComponent(monthVal)}&county=${encodeURIComponent(window.__studio.county)}`);
  const data = await r.json();
  window.__studio.lastDrill = data;
  document.getElementById('trend-title').textContent = `Drilled Month ${monthVal} → Daily`;
  document.getElementById('btn-back').style.display = 'inline-block';
  drawTrend(data.days, null);
  await nextPaint();
  const drillMs = performance.now() - t0;
  // Drill back
  const tb0 = performance.now();
  window.__studio.drilledMonth = null;
  document.getElementById('trend-title').textContent = 'Monthly Trend';
  document.getElementById('btn-back').style.display = 'none';
  drawTrend(window.__studio.lastData.months, null);
  await nextPaint();
  return { server_ms: data.server_ms, total_ms: drillMs, back_ms: performance.now() - tb0, days: data.days.length, paid: data.total_paid };
};

window.runI5SwapMeasure = async (m) => {
  const t0 = performance.now();
  window.__studio.measure = m;
  document.querySelectorAll('[data-m]').forEach(b => b.classList.toggle('active', b.dataset.m === m));
  const res = await loadDashboard(window.__studio.county, m);
  return { server_ms: res.server_ms, total_ms: performance.now() - t0 };
};

window.runI6Tooltip = async (countyVal) => {
  const t0 = performance.now();
  const r = await fetch(`/api/tooltip?county=${encodeURIComponent(countyVal)}`);
  const data = await r.json();
  window.__studio.lastTooltip = data;
  drawTooltip(countyVal, data);
  await nextPaint();
  return { server_ms: data.server_ms, total_ms: performance.now() - t0, points: data.rows.length, paid: data.total_paid };
};

window.runI7AsOfSlider = async (dayVal) => {
  const t0 = performance.now();
  document.getElementById('asof-slider').value = String(dayVal);
  const r = await fetch(`/api/asof?day=${encodeURIComponent(dayVal)}`);
  const data = await r.json();
  window.__studio.lastAsOf = data;
  drawAsOf(data);
  await nextPaint();
  return { server_ms: data.server_ms, total_ms: performance.now() - t0, entities: data.total_entities, held: data.held_count };
};

window.runI8Refresh = async () => {
  const t0 = performance.now();
  const r = await fetch('/api/refresh', { method: 'POST' });
  const ref = await r.json();
  const dash = await loadDashboard('all', window.__studio.measure);
  return {
    refresh_server_ms: ref.server_ms,
    dash_server_ms: dash.server_ms,
    total_ms: performance.now() - t0,
    delta_paid_cents: ref.delta_paid_cents,
    kpi: dash.kpi,
  };
};

window.runI8Reset = async () => {
  await fetch('/api/reset', { method: 'POST' });
};
</script>
</body>
</html>
"""


def build_rollups(con):
    """Build Studio's rollup surface once (same pattern as scale/h2h/server.py)."""
    t0 = time.perf_counter()
    con.execute("""
      CREATE OR REPLACE TEMP TABLE _roll_mc AS
      WITH k AS (SELECT robot, county, valid_from, valid_to FROM tall WHERE attr = 0 AND approved = 1 AND held = 0 AND county >= 0),
           c AS (SELECT cl.month, coalesce(k.county, -1) AS county, sum(cl.paid_cents) AS paid_cents, count(*) AS claims
                 FROM claims cl LEFT JOIN k ON k.robot = cl.robot AND cl.service_day >= k.valid_from AND cl.service_day < k.valid_to
                 GROUP BY ALL),
           m AS (SELECT mm.month, coalesce(k.county, -1) AS county, count(*) AS mms
                 FROM mm LEFT JOIN k ON k.robot = mm.robot AND mm.month_day >= k.valid_from AND mm.month_day < k.valid_to
                 GROUP BY ALL)
      SELECT coalesce(c.month, m.month) AS month, coalesce(c.county, m.county) AS county,
             coalesce(c.paid_cents, 0) AS paid_cents, coalesce(c.claims, 0) AS claims, coalesce(m.mms, 0) AS mms
      FROM c FULL JOIN m ON c.month = m.month AND c.county = m.county
    """)
    return (time.perf_counter() - t0) * 1000.0


def query_dashboard(con, county_filter):
    t0 = time.perf_counter()
    where_mc = ""
    params = []
    if county_filter != 'all':
        where_mc = "WHERE county = ?"
        params = [int(county_filter)]

    if MODE == 'rolled':
        rows = con.execute(f"SELECT month, county, paid_cents, mms FROM _roll_mc {where_mc}", params).fetchall()
    else:
        if county_filter == 'all':
            sql = """
            WITH k AS (SELECT robot, county, valid_from, valid_to FROM tall WHERE attr = 0 AND approved = 1 AND held = 0 AND county >= 0),
                 c AS (SELECT cl.month, coalesce(k.county, -1) AS county, sum(cl.paid_cents) AS paid_cents
                       FROM claims cl LEFT JOIN k ON k.robot = cl.robot AND cl.service_day >= k.valid_from AND cl.service_day < k.valid_to
                       GROUP BY ALL),
                 m AS (SELECT mm.month, coalesce(k.county, -1) AS county, count(*) AS mms
                       FROM mm LEFT JOIN k ON k.robot = mm.robot AND mm.month_day >= k.valid_from AND mm.month_day < k.valid_to
                       GROUP BY ALL)
            SELECT coalesce(c.month, m.month), coalesce(c.county, m.county), coalesce(c.paid_cents, 0), coalesce(m.mms, 0)
            FROM c FULL JOIN m ON c.month = m.month AND c.county = m.county
            """
            rows = con.execute(sql).fetchall()
        else:
            cval = int(county_filter)
            sql = """
            WITH k AS (SELECT robot, county, valid_from, valid_to FROM tall WHERE attr = 0 AND approved = 1 AND held = 0 AND county = ?),
                 c AS (SELECT cl.month, k.county, sum(cl.paid_cents) AS paid_cents
                       FROM claims cl JOIN k ON k.robot = cl.robot AND cl.service_day >= k.valid_from AND cl.service_day < k.valid_to
                       GROUP BY ALL),
                 m AS (SELECT mm.month, k.county, count(*) AS mms
                       FROM mm JOIN k ON k.robot = mm.robot AND mm.month_day >= k.valid_from AND mm.month_day < k.valid_to
                       GROUP BY ALL)
            SELECT coalesce(c.month, m.month), coalesce(c.county, m.county), coalesce(c.paid_cents, 0), coalesce(m.mms, 0)
            FROM c FULL JOIN m ON c.month = m.month AND c.county = m.county
            """
            rows = con.execute(sql, [cval]).fetchall()

    by_c = {}
    by_m = {}
    tot_paid = 0
    tot_mms = 0
    held_paid = 0
    for mo, co, paid, mms in rows:
        paid = int(paid)
        mms = int(mms)
        tot_paid += paid
        tot_mms += mms
        if co < 0:
            held_paid += paid
        bc = by_c.get(co)
        if bc is None:
            by_c[co] = [paid, mms]
        else:
            bc[0] += paid
            bc[1] += mms
        bm = by_m.get(mo)
        if bm is None:
            by_m[mo] = [paid, mms]
        else:
            bm[0] += paid
            bm[1] += mms

    counties = [{'county': k, 'paid_cents': v[0], 'mms': v[1]} for k, v in sorted(by_c.items(), key=lambda kv: -kv[1][0])]
    months = [{'month': k, 'paid_cents': v[0], 'mms': v[1]} for k, v in sorted(by_m.items())]
    return {
        'mode': MODE,
        'server_ms': round((time.perf_counter() - t0) * 1000.0, 2),
        'kpi': {'paid_cents': tot_paid, 'mms': tot_mms, 'held_paid_cents': held_paid},
        'counties': counties,
        'months': months,
    }


def query_highlight(con, county):
    t0 = time.perf_counter()
    cval = int(county)
    if MODE == 'rolled':
        rows = con.execute("SELECT month, sum(paid_cents), sum(mms) FROM _roll_mc WHERE county = ? GROUP BY 1 ORDER BY 1", [cval]).fetchall()
    else:
        sql = """
        WITH k AS (SELECT robot, valid_from, valid_to FROM tall WHERE attr = 0 AND approved = 1 AND held = 0 AND county = ?),
             c AS (SELECT cl.month, sum(cl.paid_cents) AS paid_cents
                   FROM claims cl JOIN k ON k.robot = cl.robot AND cl.service_day >= k.valid_from AND cl.service_day < k.valid_to
                   GROUP BY ALL),
             m AS (SELECT mm.month, count(*) AS mms
                   FROM mm JOIN k ON k.robot = mm.robot AND mm.month_day >= k.valid_from AND mm.month_day < k.valid_to
                   GROUP BY ALL)
        SELECT coalesce(c.month, m.month) AS month, coalesce(c.paid_cents, 0), coalesce(m.mms, 0)
        FROM c FULL JOIN m ON c.month = m.month ORDER BY 1
        """
        rows = con.execute(sql, [cval]).fetchall()
    return {
        'server_ms': round((time.perf_counter() - t0) * 1000.0, 2),
        'months': [{'month': int(r[0]), 'paid_cents': int(r[1]), 'mms': int(r[2])} for r in rows],
    }


def query_drill(con, month, county):
    """I4 drill: month -> individual service days (always hits raw claims, cannot come from monthly rollup!)."""
    t0 = time.perf_counter()
    mval = int(month)
    if county == 'all':
        rows = con.execute(
            "SELECT service_day, sum(paid_cents) AS paid_cents, count(*) AS mms FROM claims WHERE month = ? GROUP BY 1 ORDER BY 1",
            [mval]
        ).fetchall()
    else:
        cval = int(county)
        rows = con.execute("""
          WITH k AS (SELECT robot, valid_from, valid_to FROM tall WHERE attr = 0 AND approved = 1 AND held = 0 AND county = ?)
          SELECT cl.service_day, sum(cl.paid_cents) AS paid_cents, count(*) AS mms
          FROM claims cl JOIN k ON k.robot = cl.robot AND cl.service_day >= k.valid_from AND cl.service_day < k.valid_to
          WHERE cl.month = ? GROUP BY 1 ORDER BY 1
        """, [cval, mval]).fetchall()
    days = [{'month': int(r[0]), 'paid_cents': int(r[1]), 'mms': int(r[2])} for r in rows]
    return {
        'server_ms': round((time.perf_counter() - t0) * 1000.0, 2),
        'days': days,
        'total_paid': sum(d['paid_cents'] for d in days),
    }


def query_tooltip(con, county):
    t0 = time.perf_counter()
    cval = int(county)
    if MODE == 'rolled':
        rows = con.execute("SELECT month, sum(paid_cents), sum(mms) FROM _roll_mc WHERE county = ? GROUP BY 1 ORDER BY 1", [cval]).fetchall()
    else:
        sql = """
        WITH k AS (SELECT robot, valid_from, valid_to FROM tall WHERE attr = 0 AND approved = 1 AND held = 0 AND county = ?)
        SELECT cl.month, sum(cl.paid_cents), count(*)
        FROM claims cl JOIN k ON k.robot = cl.robot AND cl.service_day >= k.valid_from AND cl.service_day < k.valid_to
        GROUP BY 1 ORDER BY 1
        """
        rows = con.execute(sql, [cval]).fetchall()
    out_rows = [[int(r[0]), int(r[1]), int(r[2])] for r in rows]
    return {
        'server_ms': round((time.perf_counter() - t0) * 1000.0, 2),
        'rows': out_rows,
        'total_paid': sum(r[1] for r in out_rows),
    }


def query_asof(con, day):
    """I7 as-of date slider: authoritative county on day (W2 shape) + held row count."""
    t0 = time.perf_counter()
    dval = int(day)
    rows = con.execute("""
      WITH c AS (
        SELECT robot, county, approved,
               row_number() OVER (PARTITION BY robot ORDER BY approved DESC, valid_from DESC, rowno DESC) AS r
        FROM tall
        WHERE attr = 0 AND held = 0 AND valid_from <= ? AND ? < valid_to
      )
      SELECT county, approved, count(*) FROM c WHERE r = 1 GROUP BY ALL ORDER BY 3 DESC
    """, [dval, dval]).fetchall()
    held = con.execute(
        "SELECT count(*) FROM tall WHERE attr = 0 AND held = 1 AND valid_from <= ? AND ? < valid_to",
        [dval, dval]
    ).fetchone()[0]
    out_rows = [[int(r[0]), int(r[1]), int(r[2])] for r in rows]
    return {
        'day': dval,
        'server_ms': round((time.perf_counter() - t0) * 1000.0, 2),
        'rows': out_rows,
        'total_entities': sum(r[2] for r in out_rows),
        'held_count': int(held),
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_json(self, code, obj):
        body = json.dumps(obj).encode('utf-8')
        self.send_response(code)
        self.send_header('content-type', 'application/json')
        self.send_header('content-length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == '/':
            body = HTML_PAGE.encode('utf-8')
            self.send_response(200)
            self.send_header('content-type', 'text/html; charset=utf-8')
            self.send_header('content-length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path == '/api/health':
            return self.send_json(200, {'ok': True, 'mode': MODE, 'build_roll_ms': round(BUILD_ROLL_MS, 2)})
        with LOCK:
            try:
                if u.path == '/api/dashboard':
                    return self.send_json(200, query_dashboard(CON, q.get('county', 'all')))
                if u.path == '/api/highlight':
                    return self.send_json(200, query_highlight(CON, q.get('county', '17')))
                if u.path == '/api/drill':
                    return self.send_json(200, query_drill(CON, q.get('month', '24'), q.get('county', 'all')))
                if u.path == '/api/tooltip':
                    return self.send_json(200, query_tooltip(CON, q.get('county', '17')))
                if u.path == '/api/asof':
                    return self.send_json(200, query_asof(CON, q.get('day', '19523')))
            except Exception as e:
                return self.send_json(500, {'error': str(e)})
        self.send_json(404, {'error': 'not found'})

    def do_POST(self):
        global APPENDED
        u = urlparse(self.path)
        with LOCK:
            if u.path == '/api/refresh':
                t0 = time.perf_counter()
                if not APPENDED:
                    CON.execute("BEGIN")
                    CON.execute("INSERT INTO claims SELECT * FROM claims_append")
                    APPENDED = True
                    if MODE == 'rolled':
                        build_rollups(CON)
                delta = CON.execute("SELECT sum(paid_cents) FROM claims_append").fetchone()[0]
                return self.send_json(200, {
                    'server_ms': round((time.perf_counter() - t0) * 1000.0, 2),
                    'delta_paid_cents': int(delta or 0),
                })
            if u.path == '/api/reset':
                if APPENDED:
                    CON.execute("ROLLBACK")
                    APPENDED = False
                    if MODE == 'rolled':
                        build_rollups(CON)
                return self.send_json(200, {'ok': True})
        self.send_json(404, {'error': 'not found'})


def main():
    global CON, MODE, BUILD_ROLL_MS
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--mode', choices=['live', 'rolled'], default='live')
    ap.add_argument('--threads', type=int, default=32)
    ap.add_argument('--memory-limit', default='64GB')
    ap.add_argument('--port', type=int, default=0)
    a = ap.parse_args()
    MODE = a.mode
    db = os.path.join(a.data, 'coded.duckdb')
    CON = duckdb.connect(db)
    CON.execute(f"SET threads = {a.threads}")
    CON.execute(f"SET memory_limit = '{a.memory_limit}'")
    if MODE == 'rolled':
        BUILD_ROLL_MS = build_rollups(CON)
    srv = ThreadingHTTPServer(('127.0.0.1', a.port), Handler)
    port = srv.server_address[1]
    print(json.dumps({'ready': True, 'port': port, 'mode': MODE, 'build_roll_ms': round(BUILD_ROLL_MS, 2)}), flush=True)
    srv.serve_forever()


if __name__ == '__main__':
    main()
