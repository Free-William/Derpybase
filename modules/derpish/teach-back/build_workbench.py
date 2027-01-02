#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build the standalone interactive Teach-Back Workbench HTML from packet rows.

Gamer-check design references:
  - Baba Is You: visible rule contracts govern state transitions directly.
  - Factorio: signal/flow pipeline shows which guard passed, held, or mutated state.
  - Into the Breach: explicit state-before vs state-after diff + rollback badge.
  - Slay the Spire: predict-first + confidence lock (Low/Med/High) with live calibration HUD.
Zero external URLs or CDN dependencies; optional WebAudio tactile chimes with remembered mute.
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from typing import Any

from reconstruct import emit_js, emit_python, emit_sql, list_packets, load_packet, packet_cases_parsed

EXTERNAL_URL_RE = re.compile(r"\bhttps?://|(?:src|href)\s*=\s*['\"]//", re.I)
_REPO_ROOT = Path(__file__).resolve().parents[3]
_PAGEKIT_PATH = _REPO_ROOT / "semantic-layer" / "ux" / "pagekit" / "pagekit.py"
_SPEC = importlib.util.spec_from_file_location("_derpy_pagekit", _PAGEKIT_PATH)
assert _SPEC and _SPEC.loader
pagekit = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(pagekit)


def build_payload(packets_dir: Path | None = None) -> dict[str, Any]:
    names = list_packets() if packets_dir is None else list_packets(packets_dir)
    concepts = []
    for name in names:
        pkt = load_packet(name) if packets_dir is None else load_packet(name, packets_dir)
        concepts.append(
            {
                "concept_id": pkt["concept_id"],
                "meta": pkt["meta"],
                "steps": [
                    {
                        "order": s["order_int"],
                        "step_id": s["step_id"],
                        "kind": s["kind"],
                        "op": s["op"],
                        "hold_code": s["hold_code"],
                        "rollback_scope": s["rollback_scope"],
                        "core_lowering": s["core_lowering"],
                        "gap_id": s["gap_id"],
                        "core_only": s["core_text"],
                        "high_contract": s["high_contract"],
                        "high_verbose": s["high_verbose"],
                    }
                    for s in pkt["steps"]
                ],
                "holds": pkt["holds"],
                "effects": pkt["effects"],
                "gaps": pkt["gaps"],
                "learner": pkt["learner"],
                "cases": [
                    {**c, "input_json": raw["input_json"]}
                    for c, raw in zip(packet_cases_parsed(pkt), pkt["cases"])
                ],
                "code": {
                    "python": emit_python(pkt),
                    "js": emit_js(pkt),
                    "sql": emit_sql(pkt),
                },
            }
        )
    return {"concepts": concepts}


def render_workbench_html(packets_dir: Path | None = None) -> str:
    payload = build_payload(packets_dir)
    payload_json = pagekit.js(payload, separators=(",", ":"))
    template = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DERPYBase · C52 High Derpish Teach-Back Workbench</title>
<style>
:root {
  --bg:#0f1419; --panel:#182028; --card:#1f2a35; --ink:#e8eef5; --muted:#95a7b8;
  --accent:#4fd1c5; --ok:#38d39f; --hold:#f6ad55; --err:#fc8181; --replay:#63b3ed; --line:#2d3b49;
}
* { box-sizing:border-box; }
body { margin:0; font:14px/1.5 system-ui,-apple-system,Segoe UI,sans-serif; background:var(--bg); color:var(--ink); }
header { display:flex; flex-wrap:wrap; align-items:center; gap:12px; padding:12px 18px; background:var(--panel); border-bottom:1px solid var(--line); }
header h1 { margin:0; font-size:16px; letter-spacing:.02em; }
.hud { display:flex; gap:10px; margin-left:auto; flex-wrap:wrap; align-items:center; }
.pill { padding:4px 10px; border-radius:999px; background:var(--card); border:1px solid var(--line); font-size:12px; }
.pill strong { color:var(--accent); }
button,select { background:var(--card); color:var(--ink); border:1px solid var(--line); border-radius:6px; padding:6px 10px; cursor:pointer; font:inherit; }
button:hover,select:hover { border-color:var(--accent); }
button.primary { background:#1d4e4f; border-color:var(--accent); font-weight:600; }
button[aria-pressed="true"] { background:#263b4d; border-color:var(--accent); color:var(--accent); }
main { display:grid; grid-template-columns:1.1fr 1fr; gap:14px; padding:14px 18px; max-width:1440px; margin:0 auto; }
@media (max-width:960px) { main { grid-template-columns:1fr; } }
section { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:14px; }
h2 { margin:0 0 10px; font-size:14px; text-transform:uppercase; letter-spacing:.05em; color:var(--muted); }
.flow { display:flex; flex-direction:column; gap:6px; }
.step { position:relative; padding:8px 10px 8px 34px; background:var(--card); border:1px solid var(--line); border-left:4px solid var(--line); border-radius:6px; transition:border-color .15s,background .15s; }
.step::before { content:attr(data-order); position:absolute; left:8px; top:8px; width:20px; height:20px; border-radius:50%; background:var(--panel); color:var(--muted); font-size:11px; display:flex; align-items:center; justify-content:center; border:1px solid var(--line); }
.step.hit { border-left-color:var(--ok); }
.step.held { border-left-color:var(--hold); background:#2b2318; }
.step.replay { border-left-color:var(--replay); background:#182735; }
.badge { display:inline-block; font-size:11px; padding:1px 6px; border-radius:4px; margin-left:6px; background:var(--panel); border:1px solid var(--line); color:var(--muted); }
.badge.gap { color:var(--hold); border-color:#6b4c1e; }
.badge.ok { color:var(--ok); border-color:#1f6e52; }
pre { margin:6px 0; padding:10px; background:#0b1015; border:1px solid var(--line); border-radius:6px; overflow:auto; font:12px/1.45 ui-monospace,Consolas,monospace; max-height:240px; }
.controls { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:10px; }
.diff-box { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
.status-banner { padding:8px 10px; border-radius:6px; margin-top:8px; font-weight:600; }
.status-banner.ok { background:#133529; color:var(--ok); border:1px solid #256d53; }
.status-banner.err { background:#3a191c; color:var(--err); border:1px solid #7d3238; }
.status-banner.ce { background:#4a1616; color:#feb2b2; border:2px solid var(--err); }
.cards { display:grid; gap:8px; margin-top:10px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:6px; padding:8px 10px; }
.tabs { display:flex; gap:6px; margin-top:10px; }
</style>
</head>
<body>
<header>
  <h1>C52 · High Derpish Teach-Back Workbench</h1>
  <label>Concept <select id="conceptSel" aria-label="Concept"></select></label>
  <label>Register <select id="regSel" aria-label="Word register">
    <option value="high_contract">Fork B · High Contract (Rows)</option>
    <option value="high_verbose">Fork A · High Verbose (Prose)</option>
    <option value="core_only">Core-Only (Minimal)</option>
  </select></label>
  <button id="learnerBtn" aria-pressed="false" type="button">Learner Package: Off</button>
  <button id="muteBtn" aria-pressed="true" type="button">Sound: Muted</button>
  <div class="hud" aria-live="polite">
    <span class="pill">First-Pred: <strong id="hudAcc">0/0</strong></span>
    <span class="pill">Confident Errors: <strong id="hudCE">0</strong></span>
    <span class="pill">Brier: <strong id="hudBrier">—</strong></span>
  </div>
</header>
<main>
  <section>
    <h2>1. Single Packet · Guard &amp; Effect Flow</h2>
    <div id="flow" class="flow"></div>
    <div id="learnerArea" class="cards" hidden></div>
    <h2 style="margin-top:14px">Reconstructed Code (Generated From Same Packet)</h2>
    <div class="tabs">
      <button type="button" class="langTab" data-lang="python" aria-pressed="true">Python</button>
      <button type="button" class="langTab" data-lang="js" aria-pressed="false">JavaScript</button>
      <button type="button" class="langTab" data-lang="sql" aria-pressed="false">SQLite SQL</button>
    </div>
    <pre id="codeView"></pre>
  </section>
  <section>
    <h2>2. Predict First, Lock Confidence, Reveal Trace</h2>
    <div class="controls">
      <label>Case <select id="caseSel" aria-label="Case"></select></label>
    </div>
    <div><strong>Input</strong><pre id="inPre"></pre></div>
    <div><strong>State Before</strong><pre id="beforePre"></pre></div>
    <div class="controls">
      <label>Predicted Status <select id="predStatus"><option>OK</option><option>HOLD</option><option>REPLAY</option></select></label>
      <label>Hold Code <select id="predHold"></select></label>
      <label>Confidence <select id="predConf"><option value="low">Low (45%)</option><option value="med" selected>Med (70%)</option><option value="high">High (95%)</option></select></label>
      <button id="revealBtn" class="primary" type="button">Lock Prediction &amp; Run</button>
    </div>
    <div id="verdict" aria-live="polite"></div>
    <div id="resultArea" hidden>
      <div class="diff-box">
        <div><strong>Output</strong><pre id="outPre"></pre></div>
        <div><strong>State After <span id="rbBadge" class="badge"></span></strong><pre id="afterPre"></pre></div>
      </div>
    </div>
  </section>
</main>
<script>
const DATA = __C52_PAYLOAD__;
const MUTE_KEY = 'derpy_c52_mute';
let muted = true;
try { muted = localStorage.getItem(MUTE_KEY) !== '0'; } catch (_) {}
let showLearner = false;
let activeLang = 'python';
const stats = { n: 0, ok: 0, ce: 0, brierSum: 0 };
const CONF_P = { low: 0.45, med: 0.70, high: 0.95 };

function chime(kind) {
  if (muted || typeof AudioContext === 'undefined') return;
  try {
    const ctx = new AudioContext();
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.frequency.value = kind === 'ok' ? 520 : kind === 'ce' ? 180 : 300;
    g.gain.value = 0.05;
    osc.connect(g); g.connect(ctx.destination);
    osc.start(); osc.stop(ctx.currentTime + 0.12);
  } catch (_) {}
}

function currentConcept() {
  return DATA.concepts.find(c => c.concept_id === document.getElementById('conceptSel').value) || DATA.concepts[0];
}

function execConceptJS(concept, stateBefore, inpJson) {
  const fn = new Function(concept.code.js + '\\nreturn runJson;');
  return fn()(JSON.stringify(stateBefore), inpJson);
}

function renderConcept() {
  const c = currentConcept();
  const reg = document.getElementById('regSel').value;
  const flow = document.getElementById('flow');
  flow.innerHTML = '';
  for (const s of c.steps) {
    const div = document.createElement('div');
    div.className = 'step';
    div.dataset.order = String(s.order);
    div.dataset.stepId = s.step_id;
    const tag = s.core_lowering === 'lowered'
      ? '<span class="badge ok">core lowered</span>'
      : `<span class="badge gap">core gap: ${s.gap_id}</span>`;
    div.innerHTML = `${s[reg].replace(/</g,'&lt;')} ${tag}`;
    flow.appendChild(div);
  }
  const la = document.getElementById('learnerArea');
  la.hidden = !showLearner;
  la.innerHTML = c.learner.map(card =>
    `<div class="card"><strong>${card.title}</strong><div>${card.body}</div></div>`
  ).join('');
  document.getElementById('codeView').textContent = c.code[activeLang];
  const caseSel = document.getElementById('caseSel');
  caseSel.innerHTML = c.cases.map(x => `<option value="${x.case_id}">${x.case_id} · ${x.title}</option>`).join('');
  const holdSel = document.getElementById('predHold');
  holdSel.innerHTML = '<option value="">(none)</option>' + c.holds.map(h => `<option value="${h.hold_code}">${h.hold_code}</option>`).join('');
  renderCase();
}

function renderCase() {
  const c = currentConcept();
  const item = c.cases.find(x => x.case_id === document.getElementById('caseSel').value) || c.cases[0];
  document.getElementById('inPre').textContent = JSON.stringify(item.input, null, 2);
  document.getElementById('beforePre').textContent = JSON.stringify(item.state_before, null, 2);
  document.getElementById('resultArea').hidden = true;
  document.getElementById('verdict').innerHTML = '';
  document.querySelectorAll('.step').forEach(el => el.classList.remove('hit', 'held', 'replay'));
}

function runAndReveal() {
  const c = currentConcept();
  const item = c.cases.find(x => x.case_id === document.getElementById('caseSel').value) || c.cases[0];
  const res = execConceptJS(c, item.state_before, item.input_json || JSON.stringify(item.input));
  const ps = document.getElementById('predStatus').value;
  const ph = ps === 'HOLD' ? document.getElementById('predHold').value : '';
  const conf = document.getElementById('predConf').value;
  const exact = (ps === res.status) && (ph === res.hold_code);
  const ce = (!exact) && (conf === 'high');
  stats.n += 1;
  if (exact) stats.ok += 1;
  if (ce) stats.ce += 1;
  stats.brierSum += Math.pow(CONF_P[conf] - (exact ? 1 : 0), 2);
  document.getElementById('hudAcc').textContent = `${stats.ok}/${stats.n}`;
  document.getElementById('hudCE').textContent = String(stats.ce);
  document.getElementById('hudBrier').textContent = (stats.brierSum / stats.n).toFixed(3);

  const traceSet = new Set(res.trace || []);
  const lastStep = (res.trace || []).slice(-1)[0];
  document.querySelectorAll('.step').forEach(el => {
    el.classList.remove('hit', 'held', 'replay');
    const sid = el.dataset.stepId;
    if (!traceSet.has(sid)) return;
    if (sid === lastStep && res.status === 'HOLD') el.classList.add('held');
    else if (sid === lastStep && res.status === 'REPLAY') el.classList.add('replay');
    else el.classList.add('hit');
  });

  const unchanged = JSON.stringify(item.state_before) === JSON.stringify(res.state);
  document.getElementById('rbBadge').textContent = unchanged ? 'STATE UNCHANGED / ROLLED BACK' : 'STATE MUTATED';
  document.getElementById('outPre').textContent = JSON.stringify({ status: res.status, hold_code: res.hold_code, output: res.output }, null, 2);
  document.getElementById('afterPre').textContent = JSON.stringify(res.state, null, 2);
  document.getElementById('resultArea').hidden = false;
  const v = document.getElementById('verdict');
  if (exact) {
    v.innerHTML = `<div class="status-banner ok">ACCURATE FIRST PREDICTION · ${res.status} ${res.hold_code}</div>`;
    chime('ok');
  } else if (ce) {
    v.innerHTML = `<div class="status-banner ce">CONFIDENT ERROR (High conf) · Predicted ${ps} ${ph} vs Actual ${res.status} ${res.hold_code}</div>`;
    chime('ce');
  } else {
    v.innerHTML = `<div class="status-banner err">MISSED (Hedged) · Predicted ${ps} ${ph} vs Actual ${res.status} ${res.hold_code}</div>`;
    chime('miss');
  }
}

function init() {
  const cs = document.getElementById('conceptSel');
  cs.innerHTML = DATA.concepts.map(c => `<option value="${c.concept_id}">${c.meta.title}</option>`).join('');
  cs.addEventListener('change', renderConcept);
  document.getElementById('regSel').addEventListener('change', renderConcept);
  document.getElementById('caseSel').addEventListener('change', renderCase);
  document.getElementById('revealBtn').addEventListener('click', runAndReveal);
  const lb = document.getElementById('learnerBtn');
  lb.addEventListener('click', () => {
    showLearner = !showLearner;
    lb.setAttribute('aria-pressed', String(showLearner));
    lb.textContent = showLearner ? 'Learner Package: On' : 'Learner Package: Off';
    document.getElementById('learnerArea').hidden = !showLearner;
  });
  const mb = document.getElementById('muteBtn');
  const syncMute = () => {
    mb.setAttribute('aria-pressed', String(muted));
    mb.textContent = muted ? 'Sound: Muted' : 'Sound: On';
  };
  syncMute();
  mb.addEventListener('click', () => {
    muted = !muted;
    try { localStorage.setItem(MUTE_KEY, muted ? '1' : '0'); } catch (_) {}
    syncMute();
  });
  document.querySelectorAll('.langTab').forEach(btn => btn.addEventListener('click', () => {
    activeLang = btn.dataset.lang;
    document.querySelectorAll('.langTab').forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
    document.getElementById('codeView').textContent = currentConcept().code[activeLang];
  }));
  renderConcept();
}
init();
</script>
</body>
</html>
"""
    return pagekit.fill(template, {"__C52_PAYLOAD__": payload_json}, name="teach_back_workbench")


def check_workbench_html(html: str) -> list[str]:
    problems = []
    if EXTERNAL_URL_RE.search(html):
        problems.append("TB12: workbench HTML contains external URL")
    for token in ("muteBtn", "learnerBtn", "predConf", "revealBtn", "rbBadge", "hudCE", "aria-live"):
        if token not in html:
            problems.append(f"TB12: missing gamer-check control {token}")
    return problems
