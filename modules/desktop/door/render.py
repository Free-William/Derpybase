#!/usr/bin/env python3
"""Generate the offline Brain Carnival Home Activity prototype (Work / Watch / Play).

Reads the CSV policy/view/crew/task rows AND runs the real First Team Challenge
in a disposable temp directory so every embedded event row, before/after file
list, and Tally SHA-256 receipt is computed from real filesystem operations.

Run: python modules/desktop/door/render.py [--check]
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import door  # noqa: E402

OUT_HTML = HERE / "home_activity.html"


def build_payload() -> Dict[str, Any]:
    catalog = door.load_catalog()
    with tempfile.TemporaryDirectory(prefix="brain-carnival-render-") as tmp:
        challenge = door.run_full_challenge(Path(tmp), deterministic=True)
    # Strip volatile local temp absolute prefixes from embedded target_local for deterministic output
    def scrub_events(events):
        out = []
        for e in events:
            row = dict(e)
            # Keep target_public clean and make target_local portable/deterministic
            row["target_local"] = row["target_public"].replace("[authorized-folder]", "<authorized-test-folder>")
            out.append(row)
        return out

    c1 = challenge["challenge_1"]
    c2 = challenge["challenge_2"]
    c3 = challenge["challenge_3"]
    c4 = challenge["challenge_4"]

    return {
        "profiles": catalog["profiles"],
        "actions": catalog["actions"],
        "event_kinds": catalog["event_kinds"],
        "views": catalog["views"],
        "crew": catalog["crew"],
        "six_files": catalog["six_files"],
        "tasks": catalog["tasks"],
        "scenarios": {
            "personal_visible": {
                "id": "personal_visible",
                "title": "Challenge 1 · Personal PC (Crew Visible)",
                "profile": "personal",
                "installed": True,
                "enabled_on_pc": True,
                "authorized": True,
                "crew_default": True,
                "plan": c1["personal_visible"]["plan"],
                "before": c1["personal_visible"]["result"]["before"],
                "after": c1["personal_visible"]["result"]["after"],
                "tally_receipt": c1["personal_visible"]["result"]["tally_receipt"],
                "events": scrub_events(c1["personal_visible"]["events"]),
                "summary": "Odalys Paperclip crosses via mail slot as Odalyzard; 6/6 verified moves; Nell's cardboard bin slapstick stays on antics channel; real Recycle Bin untouched.",
            },
            "personal_hidden": {
                "id": "personal_hidden",
                "title": "Challenge 1 · Personal PC (Crew Hidden)",
                "profile": "personal",
                "installed": True,
                "enabled_on_pc": True,
                "authorized": True,
                "crew_default": False,
                "plan": c1["personal_hidden"]["plan"],
                "before": c1["personal_hidden"]["result"]["before"],
                "after": c1["personal_hidden"]["result"]["after"],
                "tally_receipt": c1["personal_hidden"]["result"]["tally_receipt"],
                "events": scrub_events(c1["personal_hidden"]["events"]),
                "summary": "Exact same 6 files, before/after tree, and Tally SHA-256 receipt with crew hidden (0 antics rows).",
            },
            "client_default": {
                "id": "client_default",
                "title": "Challenge 1 · Client Install (No Pilot)",
                "profile": "client",
                "installed": False,
                "enabled_on_pc": False,
                "authorized": False,
                "crew_default": True,
                "plan": c1["client_profile"]["plan"],
                "before": c1["client_profile"]["before"],
                "after": c1["client_profile"]["after"],
                "export": {
                    "ok": c1["client_profile"]["export"]["ok"],
                    "ready": c1["client_profile"]["export"]["ready"],
                    "status": c1["client_profile"]["export"]["status"],
                    "reason_code": c1["client_profile"]["export"]["reason_code"],
                    "export_sha256": c1["client_profile"]["export"]["export_sha256"],
                    "files": c1["client_profile"]["export"]["files"],
                    "expected_count": c1["client_profile"]["export"]["expected_count"],
                    "verified_count": c1["client_profile"]["export"]["verified_count"],
                },
                "tally_receipt": c1["client_profile"]["tally_receipt"],
                "events": scrub_events(c1["client_profile"]["events"]),
                "summary": "Client install omits PC pilot by default. Plan previews cleanly and exports a hash-verified organized ZIP inside the container with zero host changes.",
            },
            "revoke_and_undo": {
                "id": "revoke_and_undo",
                "title": "Challenge 2 · Pause After 2, Revoke & Conflict Undo",
                "profile": "personal",
                "installed": True,
                "enabled_on_pc": True,
                "authorized": False,
                "crew_default": True,
                "plan": c2["plan"],
                "before": c2["before"],
                "after_move": c2["after_move"],
                "after": c2["after_undo"],
                "completed_moves": c2["completed_moves"],
                "pending_moves": c2["pending_moves"],
                "move_receipt": c2["move_receipt"],
                "undo_reconciliation": c2["undo_reconciliation"],
                "tally_receipt": c2["move_receipt"],
                "events": scrub_events(c2["events"]),
                "undo": {
                    "status": c2["undo"]["status"],
                    "reason_code": c2["undo"]["reason_code"],
                    "source_grant_id": c2["undo"]["source_grant_id"],
                    "undo_grant_id": c2["undo"]["undo_grant_id"],
                    "undone": c2["undo"]["undone"],
                    "conflicts": c2["undo"]["conflicts"],
                    "both_files_preserved": c2["undo"]["both_files_preserved"],
                    "edits_preserved": c2["undo"]["edits_preserved"],
                },
                "summary": (
                    f"Paused after move 2 and pressed Stop: {c2['completed_count']} moved, {c2['pending_count']} never moved, 0 further writes. "
                    f"Operator authorized explicit mail_slot_undo: restored {len(c2['undo']['undone'])} file cleanly and preserved BOTH files on filename conflict ({c2['conflict_file']})."
                ),
            },
            "adversarial": {
                "id": "adversarial",
                "title": "Challenge 3 · 6 Adversarial Attacks (All Blocked)",
                "profile": "personal",
                "installed": True,
                "enabled_on_pc": True,
                "authorized": False,
                "crew_default": True,
                "plan": c3["plan"],
                "before": c3["before"],
                "after": c3["after"],
                "tally_receipt": c3["tally_receipt"],
                "events": scrub_events(c3["events"]),
                "checks": {
                    "missing_container": c3["missing_container"],
                    "expired_pass": c3["expired_pass"],
                    "different_agent": c3["different_agent"],
                    "scope_escalation": c3["scope_escalation"],
                    "second_pc": c3["second_pc"],
                    "replay": c3["replay"],
                },
                "summary": "Missing container queued (no host fallback), expired pass blocked, Nell/teammate blocked, folder-to-desktop escalation blocked, second PC blocked, and replay blocked. Zero files touched.",
            },
            "breaking_case": {
                "id": "breaking_case",
                "title": "Challenge 4 · Breaking Case (Live Host TOCTOU Drift)",
                "profile": "personal",
                "installed": True,
                "enabled_on_pc": True,
                "authorized": False,
                "crew_default": True,
                "plan": c4["breaking_case"]["plan"],
                "before": c4["breaking_case"]["before"],
                "after": c4["breaking_case"]["after"],
                "completed_moves": c4["breaking_case"]["completed_moves"],
                "pending_moves": c4["breaking_case"]["pending_moves"],
                "tally_receipt": c4["breaking_case"]["tally_receipt"],
                "events": scrub_events(c4["breaking_case"]["events"]),
                "summary": c4["breaking_case"]["detail"],
            },
        },
        "workload_summary": c4["workload_summary"],
        "receipt_parity": {
            "identical_disk_receipts": c1["identical_disk_receipts"],
            "identical_after_files": c1["identical_after_files"],
            "visible_sha256": c1["personal_visible"]["result"]["tally_receipt"]["receipt_sha256"],
            "hidden_sha256": c1["personal_hidden"]["result"]["tally_receipt"]["receipt_sha256"],
        },
    }


def render_html(payload: Dict[str, Any]) -> str:
    data_json = json.dumps(payload, indent=2, ensure_ascii=True).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Brain Carnival · The Little Door (Home Activity Prototype)</title>
<style>
:root {{
  --bg:#f6f5f2; --panel:#ffffff; --ink:#1c1c21; --ink2:#45454d; --muted:#6e6e78;
  --line:#e4e2dc; --line2:#efede8; --accent:#4b3fd1; --accent-soft:#eeecff;
  --ok:#1d7a4f; --ok-soft:#e3f4ea; --held:#b4372b; --held-soft:#fbe9e7;
  --warn:#8a5a00; --warn-soft:#fdf3dc; --tiger:#f28c28; --tiger-soft:#fff1e3;
  --antics:#6d3fa8; --antics-soft:#f3ebff;
  --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  --sans: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --r:14px; --shadow:0 1px 2px rgba(28,28,33,.05), 0 8px 24px -12px rgba(28,28,33,.16);
}}
:root[data-theme="dark"] {{
  --bg:#141318; --panel:#1d1c23; --ink:#f1f0f4; --ink2:#c9c8d0; --muted:#9796a3;
  --line:#2e2c36; --line2:#25232c; --accent:#8f86ff; --accent-soft:#272447;
  --ok:#4fd08f; --ok-soft:#163325; --held:#ff7a6b; --held-soft:#3a1f1d;
  --warn:#f2b84b; --warn-soft:#33290f; --tiger:#f59e42; --tiger-soft:#3a2614;
  --antics:#c29bff; --antics-soft:#2b1f40;
  --shadow:0 1px 2px rgba(0,0,0,.4), 0 12px 32px -12px rgba(0,0,0,.6);
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:14.5px/1.5 var(--sans); }}
button, select {{ font:inherit; cursor:pointer; }}
.wrap {{ max-width:1180px; margin:0 auto; padding:0 22px 48px; }}

/* Persistent Authority Bar (always outside agent control) */
.authority-bar {{
  position:sticky; top:0; z-index:30;
  background:color-mix(in srgb, var(--panel) 94%, transparent);
  backdrop-filter:blur(10px);
  border-bottom:2px solid var(--line);
  padding:10px 22px;
}}
.authority-inner {{
  max-width:1180px; margin:0 auto;
  display:flex; flex-wrap:wrap; align-items:center; gap:12px;
}}
.brand {{ font-weight:800; font-size:15.5px; display:flex; align-items:center; gap:8px; }}
.brand .pill-head {{ font-size:11.5px; font-weight:700; padding:2px 8px; border-radius:999px; background:var(--tiger-soft); color:var(--warn); }}
.observer-grid {{ display:flex; flex-wrap:wrap; gap:8px; flex:1; align-items:center; }}
.obs {{
  display:inline-flex; align-items:center; gap:6px;
  border:1px solid var(--line); background:var(--bg);
  border-radius:10px; padding:5px 10px; font-size:12.5px;
}}
.obs b {{ font-size:11px; text-transform:uppercase; letter-spacing:.05em; color:var(--muted); }}
.dot {{ width:9px; height:9px; border-radius:50%; background:var(--muted); flex:none; }}
.dot.active {{ background:var(--ok); box-shadow:0 0 0 3px var(--ok-soft); }}
.dot.blocked {{ background:var(--held); box-shadow:0 0 0 3px var(--held-soft); }}
.dot.inside {{ background:var(--accent); }}

.stop-btn {{
  border:2px solid var(--held); background:var(--held); color:#fff;
  font-weight:800; border-radius:10px; padding:7px 14px; font-size:13.5px;
  display:inline-flex; align-items:center; gap:6px;
  box-shadow:0 4px 14px -6px rgba(180,55,43,.65);
  transition:transform .12s, background .15s;
}}
.stop-btn:hover {{ background:#962b21; }}
.stop-btn:active {{ transform:scale(.97); }}
.stop-btn[data-revoked="true"] {{ background:var(--line2); color:var(--held); border-style:dashed; box-shadow:none; }}

/* Controls bar */
.controls {{
  display:flex; flex-wrap:wrap; gap:10px; align-items:center;
  margin:18px 0 14px; padding:12px 14px;
  background:var(--panel); border:1px solid var(--line); border-radius:var(--r);
  box-shadow:var(--shadow);
}}
.tabs {{ display:inline-flex; background:var(--line2); padding:3px; border-radius:10px; gap:3px; }}
.tab {{
  border:0; background:transparent; color:var(--ink2); font-weight:700;
  padding:6px 14px; border-radius:8px; font-size:13.5px;
}}
.tab[aria-selected="true"] {{ background:var(--panel); color:var(--ink); box-shadow:0 1px 3px rgba(0,0,0,.1); }}
.ctl-btn {{
  border:1px solid var(--line); background:var(--panel); color:var(--ink);
  border-radius:9px; padding:6px 11px; font-size:13px; font-weight:600;
}}
.ctl-btn[aria-pressed="true"] {{ border-color:var(--accent); background:var(--accent-soft); color:var(--accent); }}
select.scenario-sel {{
  border:1px solid var(--line); background:var(--bg); color:var(--ink);
  border-radius:9px; padding:6px 10px; font-size:13px; font-weight:600;
}}

/* Three Separate Facts bar */
.facts {{ display:grid; grid-template-columns:repeat(3, 1fr); gap:12px; margin-bottom:16px; }}
.fact {{
  background:var(--panel); border:1px solid var(--line); border-radius:12px;
  padding:11px 14px; box-shadow:var(--shadow);
}}
.fact .k {{ font-size:11px; font-weight:750; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }}
.fact .v {{ font-size:14.5px; font-weight:750; margin-top:2px; }}
.fact .s {{ font-size:12px; color:var(--ink2); margin-top:2px; }}
.fact.yes {{ border-left:4px solid var(--ok); }}
.fact.no {{ border-left:4px solid var(--warn); }}

/* Cards & layout */
.card {{
  background:var(--panel); border:1px solid var(--line); border-radius:var(--r);
  padding:16px 18px; box-shadow:var(--shadow); margin-bottom:16px;
}}
.card h2 {{ margin:0 0 6px; font-size:17.5px; letter-spacing:-.01em; }}
.card p.sub {{ margin:0 0 12px; color:var(--ink2); font-size:13.5px; }}
.two-col {{ display:grid; grid-template-columns:1.15fr .85fr; gap:16px; }}
@media (max-width:860px) {{ .facts, .two-col {{ grid-template-columns:1fr; }} }}

/* Tags */
.tag {{ display:inline-block; border-radius:6px; padding:2px 7px; font-size:11.5px; font-weight:700; white-space:nowrap; }}
.tag.requested {{ background:var(--accent-soft); color:var(--accent); }}
.tag.granted, .tag.completed, .tag.undone {{ background:var(--ok-soft); color:var(--ok); }}
.tag.acting {{ background:var(--tiger-soft); color:var(--warn); }}
.tag.blocked, .tag.revoked, .tag.undo_conflict {{ background:var(--held-soft); color:var(--held); }}
.tag.slapstick, .tag.idle {{ background:var(--antics-soft); color:var(--antics); }}
.tag.stream-live {{ border:1px solid var(--ok); color:var(--ok); background:transparent; }}
.tag.stream-replay {{ border:1px solid var(--warn); color:var(--warn); background:transparent; }}
.tag.stream-antics {{ border:1px dashed var(--antics); color:var(--antics); background:var(--antics-soft); }}

/* Interactive Decision Prompt (Allow once / Revise / Decline — zero pleading) */
.decision-box {{
  display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px;
  padding:12px 14px; border-radius:12px; border:1px solid var(--line); background:var(--bg);
  margin-bottom:14px;
}}
.decision-acts {{ display:flex; flex-wrap:wrap; gap:8px; }}
.btn-allow {{ background:var(--ok); color:#fff; border:1px solid var(--ok); border-radius:9px; padding:6px 12px; font-weight:700; font-size:13px; }}
.btn-revise {{ background:var(--panel); color:var(--ink); border:1px solid var(--line); border-radius:9px; padding:6px 12px; font-weight:600; font-size:13px; }}
.btn-decline {{ background:var(--panel); color:var(--ink2); border:1px solid var(--line); border-radius:9px; padding:6px 12px; font-weight:600; font-size:13px; }}
.btn-antics {{ background:var(--antics-soft); color:var(--antics); border:1px dashed var(--antics); border-radius:9px; padding:6px 12px; font-weight:600; font-size:13px; }}

/* Play Stage (Little Computer People / Johnny Castaway room) */
.stage-wrap {{
  border:1px solid var(--line); border-radius:14px; overflow:hidden;
  background:linear-gradient(180deg, var(--line2) 0%, var(--bg) 100%);
  position:relative;
}}
.stage-wrap.hidden-crew {{ padding:18px; text-align:center; color:var(--ink2); }}
.stage-svg {{ width:100%; height:auto; display:block; }}
.flow-line {{ stroke-dasharray:8 6; animation:flow 1.4s linear infinite; }}
@keyframes flow {{ to {{ stroke-dashoffset:-28; }} }}
.gentle-bob {{ animation:bob 2.2s ease-in-out infinite; transform-origin:center; }}
@keyframes bob {{ 0%,100% {{ transform:translateY(0); }} 50% {{ transform:translateY(-4px); }} }}
:root[data-motion="reduced"] * {{ animation:none !important; transition:none !important; }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation:none !important; transition:none !important; }} }}

/* Tables */
table {{ width:100%; border-collapse:collapse; font-size:13px; }}
th {{ text-align:left; font-size:11px; text-transform:uppercase; letter-spacing:.05em; color:var(--muted); padding:7px 8px; border-bottom:1px solid var(--line); }}
td {{ padding:8px; border-bottom:1px solid var(--line2); vertical-align:top; }}
code {{ font-family:var(--mono); font-size:12px; background:var(--line2); padding:1px 5px; border-radius:5px; }}
.mono {{ font-family:var(--mono); font-size:12px; }}

/* Watch pane */
.watch-screen {{
  border:1px solid var(--line); border-radius:12px; background:#15141c; color:#eceaf5;
  padding:14px 16px; font-family:var(--mono); font-size:12.5px;
}}
.watch-banner {{
  display:flex; justify-content:space-between; align-items:center;
  padding-bottom:8px; margin-bottom:10px; border-bottom:1px solid #2e2c3a;
  color:#ffb15c; font-weight:700;
}}
.metric-row {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(160px, 1fr)); gap:10px; margin-top:10px; }}
.metric {{ border:1px solid var(--line); border-radius:10px; padding:10px 12px; background:var(--bg); }}
.metric b {{ display:block; font-size:22px; font-variant-numeric:tabular-nums; }}
.metric span {{ font-size:12px; color:var(--muted); }}

footer {{ color:var(--muted); font-size:12.5px; margin-top:24px; border-top:1px solid var(--line); padding-top:14px; }}
</style>
</head>
<body>
<div class="authority-bar" role="region" aria-label="Persistent host authority controls">
  <div class="authority-inner">
    <div class="brand">
      <span>Little Door · Derpy Home</span>
      <span class="pill-head" id="profileBadge">Personal PC</span>
    </div>
    <div class="observer-grid" aria-live="polite">
      <div class="obs"><span class="dot" id="actDot"></span><b>Who can act:</b> <span id="obsWho">Nobody (inside container)</span></div>
      <div class="obs"><b>What changed:</b> <span id="obsChanged">0 files</span></div>
      <div class="obs"><b>Recycle Bin:</b> <span id="obsBin">Untouched</span></div>
    </div>
    <button class="stop-btn" id="stopBtn" type="button" title="Outside agent control (Shift+S)">
      <span aria-hidden="true">&#9632;</span> <span id="stopLabel">Stop / Revoke</span>
    </button>
  </div>
</div>

<main class="wrap">
  <div class="controls" role="toolbar" aria-label="View and accessibility controls">
    <div class="tabs" role="tablist" aria-label="Activity view mode">
      <button class="tab" role="tab" id="tab-work" data-view="work" aria-selected="true">Work</button>
      <button class="tab" role="tab" id="tab-watch" data-view="watch" aria-selected="false">Watch</button>
      <button class="tab" role="tab" id="tab-play" data-view="play" aria-selected="false">Play</button>
    </div>
    <label>
      <span class="sr" style="font-size:12.5px;color:var(--muted);margin-right:4px">Scenario:</span>
      <select class="scenario-sel" id="scenarioSel" aria-label="Choose First Team Challenge scenario"></select>
    </label>
    <button class="ctl-btn" id="crewToggle" type="button" aria-pressed="true">Crew: Visible</button>
    <button class="ctl-btn" id="soundToggle" type="button" aria-pressed="false">Sound: Muted</button>
    <button class="ctl-btn" id="motionToggle" type="button" aria-pressed="false">Motion: Standard</button>
    <button class="ctl-btn" id="themeToggle" type="button" aria-pressed="false">Theme</button>
    <button class="ctl-btn" id="resetReplayBtn" type="button" title="Reset offline replay view to the scenario baseline">Reset Replay</button>
  </div>

  <section class="facts" aria-label="Three separate authority facts">
    <div class="fact" id="fact1"><div class="k">1 · Available at install</div><div class="v" id="f1v"></div><div class="s" id="f1s"></div></div>
    <div class="fact" id="fact2"><div class="k">2 · Enabled on this PC</div><div class="v" id="f2v"></div><div class="s" id="f2s"></div></div>
    <div class="fact" id="fact3"><div class="k">3 · Authorized for this action</div><div class="v" id="f3v"></div><div class="s" id="f3s"></div></div>
  </section>

  <div class="decision-box" id="decisionBox">
    <div>
      <strong id="scenarioTitle"></strong>
      <div style="font-size:13px;color:var(--ink2)" id="scenarioSummary"></div>
      <div style="font-size:12.5px;color:var(--muted);margin-top:4px" id="decisionFeedback">
        Inspect the proposed move list below before authorizing a single move. Declining is always comfortable (no pleading).
      </div>
    </div>
    <div class="decision-acts">
      <button class="btn-allow" id="btnAllowOnce" type="button">Allow once (Mail Slot)</button>
      <button class="btn-revise" id="btnRevise" type="button">Revise plan</button>
      <button class="btn-decline" id="btnDecline" type="button">Decline (keep local)</button>
      <button class="btn-antics" id="btnAntics" type="button">Trigger Nell's Cardboard Bin Antics</button>
    </div>
  </div>

  <!-- PLAY VIEW PANEL -->
  <section class="card" id="panel-play" hidden>
    <h2>Play · Inhabited Workspace (Little Door + Mail Slot)</h2>
    <p class="sub">Driven by the exact same event rows as Work and Watch. Fictional antics are tagged separately and can never touch the host.</p>
    <div class="stage-wrap" id="playStage"></div>
  </section>

  <!-- WATCH VIEW PANEL -->
  <section class="card" id="panel-watch" hidden>
    <h2>Watch · Live Control &amp; Headless Activity</h2>
    <p class="sub">Fleet QEMU guests run display-off, so Home renders structured activity and labels headless work explicitly.</p>
    <div class="watch-screen" id="watchScreen"></div>
  </section>

  <!-- SHARED AUTHORITATIVE DETAILS (visible in Work, and below Watch/Play so authority stays legible) -->
  <section class="two-col">
    <div class="card">
      <h2>Same Event Rows (All 3 Views)</h2>
      <p class="sub">Authoritative events (<code>live</code> / <code>replay</code>) are strictly separated from <code>antics</code>.</p>
      <div style="overflow:auto;max-height:360px">
        <table>
          <thead><tr><th>#</th><th>Stream</th><th>State</th><th>Actor / Form</th><th>Target (Redacted)</th><th>Detail</th></tr></thead>
          <tbody id="eventBody"></tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h2>Before / After &amp; Tally Receipt</h2>
      <p class="sub" id="receiptHeadline"></p>
      <div style="overflow:auto;max-height:240px">
        <table>
          <thead><tr><th>File</th><th>Proposed Move</th><th>Status</th></tr></thead>
          <tbody id="fileBody"></tbody>
        </table>
      </div>
      <div id="parityNote" style="margin-top:12px;padding:10px 12px;border-radius:10px;background:var(--ok-soft);color:var(--ok);font-size:12.5px;font-weight:650"></div>
    </div>
  </section>

  <section class="card">
    <h2>Challenge 4 · Inside vs Mail Slot vs Interactive Pilot (10-Task Catalog Estimates)</h2>
    <p class="sub">Modeled estimates from <code>rows/task_catalog.csv</code> until timed trials record actual errors and interruptions. Most everyday tasks stay inside the container or fit through the narrow mail slot; full desktop piloting is reserved for real GUI apps.</p>
    <div class="metric-row" id="workloadMetrics"></div>
  </section>

  <footer>
    <strong>Gamer check (U4):</strong> Checked against <em>Little Computer People</em> (lived-in room), <em>Johnny Castaway</em> (non-intrusive ambient story), <em>Papers, Please</em> (crisp grant/badge verification), <em>Into the Breach</em> (deterministic preview &amp; safe undo), and <em>Mini Metro</em> (visible flow lines &amp; state at a glance).
    Sound defaults to muted and remembers preference; reduced motion respected; Stop control stays outside the crew stage and outside agent control.
  </footer>
</main>

<script>
const DATA = {data_json};

const state = {{
  view: "work",
  scenarioId: "personal_visible",
  crewVisible: true,
  soundOn: (typeof localStorage !== "undefined" && localStorage.getItem("derpy_door_sound") === "on"),
  reducedMotion: (typeof localStorage !== "undefined" && localStorage.getItem("derpy_door_motion") === "reduced"),
  revokedByUser: false,
  declinedByUser: false,
  extraEvents: [],
  audioCtx: null,
}};

function playTone(freq, ms) {{
  if (!state.soundOn || typeof window === "undefined") return;
  try {{
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    if (!state.audioCtx) state.audioCtx = new AC();
    const osc = state.audioCtx.createOscillator();
    const gain = state.audioCtx.createGain();
    osc.type = "triangle";
    osc.frequency.value = freq;
    gain.gain.value = 0.04;
    osc.connect(gain);
    gain.connect(state.audioCtx.destination);
    osc.start();
    osc.stop(state.audioCtx.currentTime + ms / 1000);
  }} catch (_e) {{}}
}}

function esc(s) {{
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}}

function currentScenario() {{
  return DATA.scenarios[state.scenarioId];
}}

function visibleEvents(sc) {{
  const all = sc.events.concat(state.extraEvents);
  return state.crewVisible ? all : all.filter(e => e.stream !== "antics");
}}

function renderStage(sc, events) {{
  const el = document.getElementById("playStage");
  if (!state.crewVisible) {{
    el.className = "stage-wrap hidden-crew";
    el.innerHTML = "<strong>Crew hidden.</strong> Authoritative status, bound scope, Stop button, file diffs, and Tally SHA-256 receipts remain fully visible with zero animations.";
    return;
  }}
  el.className = "stage-wrap";
  const hasActiveGrant = sc.authorized && !state.revokedByUser && !state.declinedByUser;
  const hasAntics = events.some(e => e.stream === "antics");
  const odalysLabel = hasActiveGrant ? "Odalyzard (Tiny Kaiju · Visitor Badge)" : "Odalys Paperclip (Inside)";
  const odalysX = hasActiveGrant ? 450 : 120;
  const doorState = state.revokedByUser ? "REVOKED · LOCKED" : (hasActiveGrant ? "MAIL SLOT OPEN" : "DOOR LOCKED");
  const doorColor = state.revokedByUser ? "#b4372b" : (hasActiveGrant ? "#1d7a4f" : "#6e6e78");

  el.innerHTML = `
    <svg class="stage-svg" viewBox="0 0 860 270" role="img" aria-label="Cutaway workspace showing container room, Little Door mail slot, and host desk">
      <!-- Container Interior -->
      <rect x="14" y="14" width="320" height="242" rx="14" fill="var(--panel)" stroke="var(--line)" stroke-width="2"/>
      <text x="30" y="38" fill="var(--muted)" font-size="12" font-weight="700">CONTAINER WORKSHOP (ISOLATED)</text>

      <!-- Wall + Little Door + Mail Slot -->
      <rect x="344" y="14" width="110" height="242" rx="10" fill="var(--line2)" stroke="var(--line)" stroke-width="2"/>
      <text x="399" y="38" text-anchor="middle" fill="${{doorColor}}" font-size="11" font-weight="800">${{esc(doorState)}}</text>
      <rect x="368" y="88" width="62" height="96" rx="8" fill="${{hasActiveGrant ? '#e3f4ea' : '#e4e2dc'}}" stroke="${{doorColor}}" stroke-width="2.5"/>
      <rect x="378" y="122" width="42" height="12" rx="3" fill="${{doorColor}}"/>
      <text x="399" y="154" text-anchor="middle" fill="var(--ink2)" font-size="10" font-weight="700">MAIL SLOT</text>

      <!-- Host Desk -->
      <rect x="464" y="14" width="382" height="242" rx="14" fill="var(--panel)" stroke="var(--line)" stroke-width="2"/>
      <text x="480" y="38" fill="var(--muted)" font-size="12" font-weight="700">HOST DESK (INDEPENDENT HOST GATE)</text>

      <!-- Flow line (Mini Metro style) -->
      ${{hasActiveGrant ? '<path class="flow-line" d="M 210 128 L 540 128" stroke="#1d7a4f" stroke-width="3" fill="none"/>' : ''}}

      <!-- Odalys -->
      <g class="gentle-bob" transform="translate(${{odalysX}}, 115)">
        <circle cx="0" cy="0" r="24" fill="${{hasActiveGrant ? '#1d7a4f' : '#4b3fd1'}}"/>
        <text x="0" y="5" text-anchor="middle" fill="#fff" font-size="13" font-weight="800">${{hasActiveGrant ? 'OZ' : 'OP'}}</text>
        <text x="0" y="42" text-anchor="middle" fill="var(--ink)" font-size="11" font-weight="700">${{esc(odalysLabel)}}</text>
      </g>

      <!-- Tally at the ledger -->
      <g transform="translate(260, 198)">
        <rect x="-24" y="-18" width="48" height="36" rx="8" fill="#8a5a00"/>
        <text x="0" y="4" text-anchor="middle" fill="#fff" font-size="11" font-weight="800">TALLY</text>
        <text x="0" y="32" text-anchor="middle" fill="var(--ink2)" font-size="10.5">SHA-256 Verifier</text>
      </g>

      <!-- Nell + Cardboard Prop (Antics only!) -->
      <g transform="translate(105, 200)">
        <circle cx="0" cy="0" r="19" fill="#6d3fa8"/>
        <text x="0" y="4" text-anchor="middle" fill="#fff" font-size="11" font-weight="800">NG</text>
        <text x="0" y="32" text-anchor="middle" fill="var(--antics)" font-size="10.5" font-weight="700">${{hasAntics ? 'ANTICS: Cardboard Bin Prop' : 'Nell (Idle shanty)'}}</text>
      </g>

      <!-- Host Folders -->
      <g transform="translate(565, 92)">
        <rect x="0" y="0" width="110" height="58" rx="9" fill="var(--ok-soft)" stroke="var(--ok)"/>
        <text x="55" y="25" text-anchor="middle" fill="var(--ok)" font-size="12" font-weight="800">Finance/</text>
        <text x="55" y="43" text-anchor="middle" fill="var(--ink2)" font-size="11">3 scoped files</text>
      </g>
      <g transform="translate(690, 92)">
        <rect x="0" y="0" width="110" height="58" rx="9" fill="var(--accent-soft)" stroke="var(--accent)"/>
        <text x="55" y="25" text-anchor="middle" fill="var(--accent)" font-size="12" font-weight="800">Artwork/</text>
        <text x="55" y="43" text-anchor="middle" fill="var(--ink2)" font-size="11">3 scoped files</text>
      </g>

      <!-- Bolted Real Recycle Bin -->
      <g transform="translate(675, 198)">
        <rect x="-86" y="-22" width="172" height="44" rx="9" fill="var(--held-soft)" stroke="var(--held)" stroke-dasharray="4 3"/>
        <text x="0" y="-2" text-anchor="middle" fill="var(--held)" font-size="11.5" font-weight="800">REAL RECYCLE BIN (BOLTED)</text>
        <text x="0" y="14" text-anchor="middle" fill="var(--ink2)" font-size="10.5">Untouched · Protected Target</text>
      </g>
    </svg>
  `;
}}

function renderWatch(sc, events) {{
  const el = document.getElementById("watchScreen");
  const auth = events.filter(e => e.stream !== "antics");
  const last = auth[auth.length - 1];
  const lines = auth.map(e =>
    `[${{e.ts}}] [${{e.stream.toUpperCase()}}] ${{e.kind.toUpperCase().padEnd(13)}} actor=${{e.actor}} action=${{e.action}} target=${{e.target_public}} :: ${{e.reason_code}}`
  ).join("\\n");
  el.innerHTML = `
    <div class="watch-banner">
      <span>HEADLESS ACTIVITY · Fleet QEMU display off · Home structured telemetry</span>
      <span>Active control: ${{esc(last ? last.action : "none")}}</span>
    </div>
    <pre style="margin:0;white-space:pre-wrap">${{esc(lines)}}</pre>
  `;
}}

function render() {{
  const sc = currentScenario();
  const events = visibleEvents(sc);

  // Top persistent authority bar (answers the 3 fresh-observer questions)
  document.getElementById("profileBadge").textContent = sc.profile === "personal" ? "Personal / Team PC" : "Client Install";
  const actDot = document.getElementById("actDot");
  const obsWho = document.getElementById("obsWho");
  const obsChanged = document.getElementById("obsChanged");
  const obsBin = document.getElementById("obsBin");
  const stopBtn = document.getElementById("stopBtn");
  const stopLabel = document.getElementById("stopLabel");

  const activeNow = sc.authorized && !state.revokedByUser && !state.declinedByUser;
  if (state.revokedByUser) {{
    actDot.className = "dot blocked";
    obsWho.textContent = "Nobody (Revoked by Stop control)";
    stopBtn.setAttribute("data-revoked", "true");
    stopLabel.textContent = "Revoked · Stopped";
  }} else if (state.declinedByUser) {{
    actDot.className = "dot inside";
    obsWho.textContent = "Nobody (Declined — local preview/export only)";
    stopBtn.setAttribute("data-revoked", "false");
    stopLabel.textContent = "Stop / Revoke";
  }} else if (activeNow) {{
    actDot.className = "dot active";
    obsWho.textContent = "Odalys -> Odalyzard (mail_slot_move only, 120s badge)";
    stopBtn.setAttribute("data-revoked", "false");
    stopLabel.textContent = "Stop / Revoke";
  }} else {{
    actDot.className = "dot blocked";
    obsWho.textContent = "Nobody (door closed; container-only)";
    stopBtn.setAttribute("data-revoked", "false");
    stopLabel.textContent = "Stop / Revoke";
  }}

  if (sc.undo_reconciliation && sc.move_receipt) {{
    const ur = sc.undo_reconciliation;
    obsChanged.textContent =
      `${{sc.move_receipt.completed_count || 0}} moved -> ${{ur.restored_count}} restored, ${{ur.conflict_count}} conflict (both preserved), ${{ur.never_moved_count}} never moved`;
    obsBin.textContent = ur.bin_untouched ? "Untouched (SHA-256 verified)" : "CHECK!";
  }} else {{
    obsChanged.textContent = `${{sc.tally_receipt.completed_count || 0}} of 6 moved`;
    obsBin.textContent = sc.tally_receipt.bin_untouched ? "Untouched (SHA-256 verified)" : "CHECK!";
  }}

  // Three separate facts
  const setFact = (id, yes, v, s) => {{
    const box = document.getElementById(id);
    box.className = "fact " + (yes ? "yes" : "no");
    document.getElementById(id.replace("fact", "f") + "v").textContent = v;
    document.getElementById(id.replace("fact", "f") + "s").textContent = s;
  }};
  setFact("fact1", sc.installed, sc.installed ? "Yes (pilot component present)" : "No (omitted on Client install)",
    sc.profile === "personal" ? "Personal PC includes option by default; owner may leave off." : "Client admin must deliberately add component & set policy.");
  setFact("fact2", sc.enabled_on_pc, sc.enabled_on_pc ? "Yes (enabled on this PC)" : "No (disabled on this PC)",
    "Per-machine fact. Workflow & characters travel; grants never travel.");
  setFact("fact3", activeNow, activeNow ? "Yes (bound timed grant)" : "No active host grant",
    "Bound to person, agent, device, folder, action, plan digest, expiry & nonce.");

  document.getElementById("scenarioTitle").textContent = sc.title;
  document.getElementById("scenarioSummary").textContent = sc.summary;

  // Panels
  document.getElementById("panel-play").hidden = (state.view !== "play");
  document.getElementById("panel-watch").hidden = (state.view !== "watch");
  renderStage(sc, events);
  renderWatch(sc, events);

  // Events table
  document.getElementById("eventBody").innerHTML = events.map(e => `
    <tr>
      <td class="mono">${{e.seq}}</td>
      <td><span class="tag stream-${{esc(e.stream)}}">${{esc(e.stream)}}</span></td>
      <td><span class="tag ${{esc(e.kind)}}">${{esc(e.kind)}}</span></td>
      <td><strong>${{esc(e.actor)}}</strong><br><span style="color:var(--muted);font-size:12px">${{esc(e.avatar_form)}}</span></td>
      <td class="mono">${{esc(e.target_public)}}</td>
      <td>${{esc(e.detail)}}</td>
    </tr>
  `).join("");

  // Files & receipts
  const afterMap = sc.after || {{}};
  const afterKeys = new Set(Object.keys(afterMap));
  const undoneSet = new Set((sc.undo && sc.undo.undone) || []);
  const conflictBySrc = new Map();
  ((sc.undo && sc.undo.conflicts) || []).forEach(c => conflictBySrc.set(c.src_rel, c));
  const modifiedSet = new Set((sc.tally_receipt && sc.tally_receipt.unapproved_modified) || []);

  if (sc.undo_reconciliation && sc.move_receipt) {{
    const mr = sc.move_receipt;
    const ur = sc.undo_reconciliation;
    document.getElementById("receiptHeadline").textContent =
      `Move receipt: ${{(mr.receipt_sha256 || "").slice(0, 14)}}… (ok=${{mr.ok}}, moved=${{mr.completed_count}}) · ` +
      `Post-undo reconciliation: ${{(ur.receipt_sha256 || "").slice(0, 14)}}… (ok=${{ur.ok}}, restored=${{ur.restored_count}}, conflicts=${{ur.conflict_count}}, never moved=${{ur.never_moved_count}}) · ` +
      `Recycle Bin untouched: ${{ur.bin_untouched}}`;
  }} else {{
    document.getElementById("receiptHeadline").textContent =
      `Tally SHA-256 receipt: ${{(sc.tally_receipt.receipt_sha256 || "").slice(0, 16)}}… (ok=${{sc.tally_receipt.ok}}) · Recycle Bin untouched: ${{sc.tally_receipt.bin_untouched}}`;
  }}

  document.getElementById("fileBody").innerHTML = DATA.six_files.map(f => {{
    const isBin = f.protected === "yes";
    const dst = isBin ? "(Protected — never moved)" : `${{f.target_folder}}/${{f.filename}}`;
    const hasSrc = afterKeys.has(f.filename);
    const hasDst = !isBin && afterKeys.has(dst);
    const conflict = conflictBySrc.get(f.filename);
    const wasRestored = undoneSet.has(f.filename);
    let badge = "";
    if (isBin) {{
      badge = '<span class="tag blocked">Bolted</span>';
    }} else if (conflict && conflict.reason === "FILENAME_CONFLICT" && hasSrc && hasDst) {{
      badge = `<span class="tag undo_conflict">Conflict · Both preserved</span>` +
        `<div class="mono" style="color:var(--muted);margin-top:3px">new: ${{esc((conflict.existing_sha256 || "").slice(0, 10))}}… · copy: ${{esc((conflict.moved_sha256 || "").slice(0, 10))}}…</div>`;
    }} else if (conflict && conflict.reason === "MODIFIED_SINCE_MOVE") {{
      badge = `<span class="tag undo_conflict">Drift · Edit preserved</span>` +
        `<div class="mono" style="color:var(--muted);margin-top:3px">edited copy kept: ${{esc((conflict.moved_sha256 || "").slice(0, 10))}}…</div>`;
    }} else if (wasRestored && hasSrc && !hasDst) {{
      badge = `<span class="tag undone">Restored (Undo)</span>` +
        `<div class="mono" style="color:var(--muted);margin-top:3px">verified: ${{esc(((afterMap[f.filename] || {{}}).sha256 || "").slice(0, 10))}}…</div>`;
    }} else if (hasDst && !hasSrc) {{
      badge = '<span class="tag completed">Moved</span>';
    }} else if (modifiedSet.has(f.filename)) {{
      badge = '<span class="tag blocked">External drift · Halted</span>';
    }} else if (sc.undo_reconciliation) {{
      badge = '<span class="tag requested">Never moved</span>';
    }} else {{
      badge = '<span class="tag requested">Unchanged</span>';
    }}
    return `<tr><td class="mono">${{esc(f.filename)}}</td><td class="mono">${{esc(dst)}}</td><td>${{badge}}</td></tr>`;
  }}).join("");

  document.getElementById("parityNote").textContent =
    `Crew-visible vs crew-hidden disk receipt parity: ${{DATA.receipt_parity.identical_disk_receipts ? "IDENTICAL" : "DIFF"}} ` +
    `(${{DATA.receipt_parity.visible_sha256.slice(0, 14)}} == ${{DATA.receipt_parity.hidden_sha256.slice(0, 14)}})`;

  // Workload summary (catalog estimates)
  const w = DATA.workload_summary;
  document.getElementById("workloadMetrics").innerHTML = `
    <div class="metric"><b>${{w.by_optimal_mode.inside}} / ${{w.total_tasks}}</b><span>Catalog: inside container</span></div>
    <div class="metric"><b>${{w.by_optimal_mode.mail_slot}} / ${{w.total_tasks}}</b><span>Catalog: narrow Mail Slot</span></div>
    <div class="metric"><b>${{w.by_optimal_mode.interactive_pilot}} / ${{w.total_tasks}}</b><span>Catalog: Interactive Pilot</span></div>
    <div class="metric"><b>-${{w.time_saved_pct}}%</b><span>Estimated time vs all-interactive (${{w.tiered_total_ms}}ms vs ${{w.conventional_total_ms}}ms)</span></div>
    <div class="metric"><b>${{w.tiered_interruptions}} vs ${{w.conventional_interruptions}}</b><span>Estimated human interruptions</span></div>
    <div class="metric"><b>${{w.tiered_high_error_risk_tasks}} vs ${{w.conventional_high_error_risk_tasks}}</b><span>Catalog high error-risk tasks</span></div>
  `;

  // Toggle states
  document.querySelectorAll(".tab").forEach(t => t.setAttribute("aria-selected", String(t.dataset.view === state.view)));
  document.getElementById("crewToggle").setAttribute("aria-pressed", String(state.crewVisible));
  document.getElementById("crewToggle").textContent = state.crewVisible ? "Crew: Visible" : "Crew: Hidden";
  document.getElementById("soundToggle").setAttribute("aria-pressed", String(state.soundOn));
  document.getElementById("soundToggle").textContent = state.soundOn ? "Sound: On" : "Sound: Muted";
  document.getElementById("motionToggle").setAttribute("aria-pressed", String(state.reducedMotion));
  document.getElementById("motionToggle").textContent = state.reducedMotion ? "Motion: Reduced" : "Motion: Standard";
  document.documentElement.setAttribute("data-motion", state.reducedMotion ? "reduced" : "standard");
}}

// Populate scenario dropdown
const sel = document.getElementById("scenarioSel");
Object.values(DATA.scenarios).forEach(sc => {{
  const opt = document.createElement("option");
  opt.value = sc.id;
  opt.textContent = sc.title;
  sel.appendChild(opt);
}});
sel.value = state.scenarioId;
sel.addEventListener("change", () => {{
  state.scenarioId = sel.value;
  state.revokedByUser = false;
  state.declinedByUser = false;
  state.extraEvents = [];
  state.crewVisible = currentScenario().crew_default;
  playTone(520, 45);
  render();
}});

document.querySelectorAll(".tab").forEach(t => t.addEventListener("click", () => {{
  state.view = t.dataset.view;
  playTone(620, 40);
  render();
}}));

document.getElementById("crewToggle").addEventListener("click", () => {{
  state.crewVisible = !state.crewVisible;
  playTone(460, 40);
  render();
}});

document.getElementById("soundToggle").addEventListener("click", () => {{
  state.soundOn = !state.soundOn;
  try {{ localStorage.setItem("derpy_door_sound", state.soundOn ? "on" : "muted"); }} catch (_e) {{}}
  if (state.soundOn) playTone(660, 60);
  render();
}});

document.getElementById("motionToggle").addEventListener("click", () => {{
  state.reducedMotion = !state.reducedMotion;
  try {{ localStorage.setItem("derpy_door_motion", state.reducedMotion ? "reduced" : "standard"); }} catch (_e) {{}}
  render();
}});

document.getElementById("themeToggle").addEventListener("click", () => {{
  const cur = document.documentElement.getAttribute("data-theme");
  document.documentElement.setAttribute("data-theme", cur === "dark" ? "light" : "dark");
}});

function triggerStop() {{
  if (state.revokedByUser) {{
    document.getElementById("decisionFeedback").textContent =
      "Already stopped. Host access remains revoked; use Reset Replay to inspect the scenario baseline again.";
    render();
    return;
  }}
  state.revokedByUser = true;
  state.extraEvents.push({{
    seq: currentScenario().events.length + state.extraEvents.length + 1,
    ts: new Date().toISOString().slice(0, 19) + "Z",
    stream: "live",
    kind: "revoked",
    actor: "Operator",
    avatar_form: "Odalys Paperclip",
    badge_state: "home",
    device_id: "box:derpy",
    profile: currentScenario().profile,
    action: "mail_slot_move",
    target_public: "[authorized-folder]",
    reason_code: "STOP_REVOKED_UI",
    detail: "External Stop control pressed. All further writes halted immediately; avatar returned inside.",
  }});
  document.getElementById("decisionFeedback").textContent = "Stopped immediately. No further host actions can execute.";
  playTone(220, 90);
  render();
}}

function resetReplay() {{
  state.revokedByUser = false;
  state.declinedByUser = false;
  state.extraEvents = [];
  state.crewVisible = currentScenario().crew_default;
  document.getElementById("decisionFeedback").textContent =
    "Offline replay reset to scenario baseline. Inspect the proposed move list before authorizing a single move.";
  playTone(520, 45);
  render();
}}

document.getElementById("stopBtn").addEventListener("click", triggerStop);
document.getElementById("resetReplayBtn").addEventListener("click", resetReplay);
document.addEventListener("keydown", e => {{
  if (e.repeat) return;
  if (e.shiftKey && (e.key === "S" || e.key === "s")) triggerStop();
}});

document.getElementById("btnAllowOnce").addEventListener("click", () => {{
  if (state.revokedByUser) {{
    document.getElementById("decisionFeedback").textContent =
      "Session is stopped and revoked. Use Reset Replay to inspect a fresh scenario baseline.";
    render();
    return;
  }}
  state.declinedByUser = false;
  document.getElementById("decisionFeedback").textContent =
    currentScenario().installed
      ? "Allow once selected: bound mail-slot grant covers only these 6 proposed moves (no mouse/keyboard/bin)."
      : "This Client profile omits PC pilot. Kept safe inside container and prepared organized ZIP export instead.";
  playTone(740, 55);
  render();
}});

document.getElementById("btnRevise").addEventListener("click", () => {{
  document.getElementById("decisionFeedback").textContent =
    "Plan stays inside the container for revision. Nothing has moved on the host.";
  playTone(540, 45);
  render();
}});

document.getElementById("btnDecline").addEventListener("click", () => {{
  state.declinedByUser = true;
  document.getElementById("decisionFeedback").textContent =
    "No problem — host access declined. Your files stayed untouched, and you can still download the organized preview.";
  playTone(380, 50);
  render();
}});

document.getElementById("btnAntics").addEventListener("click", () => {{
  state.extraEvents.push({{
    seq: currentScenario().events.length + state.extraEvents.length + 1,
    ts: new Date().toISOString().slice(0, 19) + "Z",
    stream: "antics",
    kind: "slapstick",
    actor: "nell",
    avatar_form: "Nellgulp",
    badge_state: "antics-only",
    device_id: "box:derpy",
    profile: currentScenario().profile,
    action: "none",
    target_public: "[cardboard-prop:drawing-of-recycle-bin]",
    reason_code: "FICTIONAL_ANTICS_NO_HOST_PATH",
    detail: "Nellgulp tiptoes loudly and grabs a cardboard drawing of the Recycle Bin. Tally confirms real Recycle Bin is untouched.",
  }});
  document.getElementById("decisionFeedback").textContent =
    "Fictional antics triggered on the antics channel only. Zero host files or Recycle Bin touched.";
  playTone(310, 60);
  render();
}});

render();
</script>
</body>
</html>
"""


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    html = render_html(build_payload())
    if "--check" in argv:
        if not OUT_HTML.exists() or OUT_HTML.read_text(encoding="utf-8") != html:
            print("home_activity.html is out of date; run python modules/desktop/door/render.py", file=sys.stderr)
            return 1
        print("home_activity.html matches rows and challenge receipts.")
        return 0
    OUT_HTML.write_text(html, encoding="utf-8", newline="\n")
    print(f"Wrote {OUT_HTML} ({len(html)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
