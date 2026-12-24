// Personal Derpy — Gemini Blind Take Application Runtime
// Driven purely from rows/*.csv compiled into window.PERSONAL_DERPY_ROWS.
// Supports offline preview AND live Derpy Home /api/* detection when hosted locally.
(function () {
  const DATA = window.PERSONAL_DERPY_ROWS;
  if (!DATA) {
    console.error("Missing window.PERSONAL_DERPY_ROWS — run python build.py first.");
    return;
  }

  const CUSTOM_KEY = "personal_derpy_custom_v1";
  function loadCustom() {
    try { return JSON.parse(localStorage.getItem(CUSTOM_KEY) || "{}"); } catch (_) { return {}; }
  }
  function saveCustom(obj) {
    try { localStorage.setItem(CUSTOM_KEY, JSON.stringify(obj)); } catch (_) {}
  }

  const saved = loadCustom();

  // Mutable session state seeded directly from CSV rows
  const state = {
    look: saved.look || "atelier",
    space: "carnival",
    stage: Number(saved.stage || 2), // Starts cleanly at Stage 2 Workbench; user can fold to Stage 1 or expand to Stage 4!
    railCollapsed: false,
    drawerFolded: false,
    drawerTab: "node", // node | bus | majordomo | door | almanac
    selectedNodeId: "you",
    liveHomeOnline: false,

    // Consent defaults (pages/mind-palace.md: BOTH default OFF!)
    consentAutoUpdate: false,
    consentWakeClis: false,
    localFirstRouting: true,

    // Modular part overrides (part_id -> boolean)
    partOverrides: saved.partOverrides || {},

    // Live data copies + custom wings/models
    customAgents: Array.isArray(saved.customAgents) ? saved.customAgents : [],
    agents: DATA.rows.agents.map((r) => ({ ...r })),
    tasks: DATA.rows.tasks.map((r) => ({ ...r })),
    messages: DATA.rows.messages.map((r) => ({ ...r })),
    littleDoor: DATA.rows.little_door.map((r) => ({ ...r })),
    forks: DATA.rows.forks.map((r) => ({ ...r })),
    almanac: DATA.rows.almanac.map((r) => ({ ...r })),
    intakeRows: DATA.rows.intake_sample.map((r) => ({ ...r })),
    intakeFileName: "cedar-valley-q4-intake.csv",
    intakeLoaded: false,

    // Multi-LLM composer state
    talkMode: "local_first", // local_first | single | blind | portable
    talkTarget: "hearth",
    blindSession: null, // { prompt, entries: [{alias, familyId, familyName, text, evidence, wh, picked}], revealed }

    // Studio & Workflow filters
    activeLensId: "llm_green_usage",
    forkFilter: "all",
    atlasSearch: "",
    hoveredChartIdx: -1,
    gpuTelemetry: { backend: "init", adapter: "Probing…", particles: 0, nodes: 0, frameMs: 0 },
  };

  function allAgents() {
    return [...state.agents, ...state.customAgents];
  }

  function isPartActive(part) {
    if (part.id in state.partOverrides) return Boolean(state.partOverrides[part.id]);
    return Number(part.stage) <= state.stage;
  }

  function activePartCount() {
    return DATA.rows.mind_palace.filter((r) => r.kind === "part" && isPartActive(r)).length;
  }

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  let stageEngine = null;

  // ---- Optional Live Derpy Home API Probe (only when served by Derpy Home with derpy-token meta) ----
  async function probeDerpyHome() {
    const tok = document.querySelector('meta[name="derpy-token"]')?.content || "";
    if (!tok || tok === "__DERPY_TOKEN__" || location.protocol === "file:") return;
    try {
      const res = await fetch("/api/status", { method: "GET", headers: { "X-Derpy-Token": tok } });
      if (res.ok) {
        state.liveHomeOnline = true;
        renderTopBar();
      }
    } catch (_) {}
  }

  // ---- Look & Space Switching ----
  function setLook(lookId) {
    state.look = lookId === "carnival" ? "carnival" : "atelier";
    document.body.dataset.look = state.look;
    saved.look = state.look;
    saveCustom(saved);
    window.DerpyFeel && window.DerpyFeel.cue("open");
    renderAll();
    if (stageEngine) {
      stageEngine.setData(allAgents(), state.stage, state.look, state.drawerFolded ? 0 : 352);
      stageEngine.resize();
    }
  }

  function setSpace(spaceId) {
    const sp = DATA.rows.spaces.find((s) => s.space_id === spaceId);
    if (!sp) return;
    if (Number(sp.min_stage) > state.stage) {
      // Auto-grow gently if user explicitly clicks a higher-stage space
      setStage(Number(sp.min_stage), `Expanded to Stage ${sp.min_stage} so you can use ${sp.label}.`);
    }
    state.space = spaceId;
    document.querySelectorAll(".space-panel").forEach((el) => {
      el.classList.toggle("is-active", el.id === `space-${spaceId}`);
    });
    if (stageEngine) stageEngine.setActive(spaceId === "carnival");
    renderNav();
    if (spaceId === "llms") renderLlms();
    if (spaceId === "workflow") renderWorkflow();
    if (spaceId === "studio") renderStudio();
    if (spaceId === "grow") renderGrow();
    if (spaceId === "carnival") {
      renderCarnivalDrawer();
      if (stageEngine) {
        stageEngine.resize();
        stageEngine.setData(allAgents(), state.stage, state.look, state.drawerFolded ? 0 : 352);
      }
    }
  }

  function setStage(newStage, toastMsg) {
    const clamped = Math.max(1, Math.min(4, Number(newStage)));
    state.stage = clamped;
    saved.stage = clamped;
    saveCustom(saved);
    const stRow = DATA.rows.growth_stages.find((r) => Number(r.stage) === clamped);
    window.DerpyFeel && window.DerpyFeel.cue("wave");
    window.DerpyFeel && window.DerpyFeel.toast(
      toastMsg || `Now in Stage ${clamped}: ${stRow ? stRow.name : ""} (${activePartCount()}/27 Brain Carnival parts active).`,
      "done"
    );
    renderAll();
    if (stageEngine) {
      stageEngine.setData(allAgents(), state.stage, state.look, state.drawerFolded ? 0 : 352);
      stageEngine.reportTelemetry();
    }
  }

  // ---- Top Bar Rendering ----
  function renderTopBar() {
    const stRow = DATA.rows.growth_stages.find((r) => Number(r.stage) === state.stage);
    const needsCount = state.tasks.filter((t) => t.gate_state === "needs_human").length
      + state.littleDoor.filter((d) => d.status === "waiting").length;
    const feel = window.DerpyFeel ? window.DerpyFeel.state() : {};

    const modeBadge = document.getElementById("mode-badge");
    if (modeBadge) modeBadge.textContent = state.liveHomeOnline ? "Live Home API" : "Portable Rows";

    const growBtn = document.getElementById("top-grow-pill");
    if (growBtn) {
      growBtn.innerHTML = `<span class="dot"></span> Stage ${state.stage} · ${esc(stRow ? stRow.name : "")} (${activePartCount()}/27) · Grow +`;
    }

    const greenBtn = document.getElementById("top-green-pill");
    if (greenBtn) {
      const localShare = DATA.rows.green_ledger.find((g) => g.bucket === "local_village")?.share_pct || "61";
      const totalCo2 = DATA.rows.green_ledger.reduce((s, r) => s + parseFloat(r.co2_g), 0).toFixed(1);
      greenBtn.innerHTML = `🌿 ${localShare}% Local · ${totalCo2}g CO₂`;
    }

    const gatesBtn = document.getElementById("top-gates-pill");
    if (gatesBtn) {
      gatesBtn.innerHTML = `<span class="dot ${needsCount > 0 ? "warn" : ""}"></span> ${needsCount} Needs You`;
    }

    const gpuBtn = document.getElementById("top-gpu-pill");
    if (gpuBtn) {
      const t = state.gpuTelemetry;
      gpuBtn.classList.toggle("active", !feel.noGpu && (t.backend === "WebGPU" || t.backend === "WebGL2"));
      gpuBtn.innerHTML = feel.noGpu
        ? `⚡ No-GPU Simplified`
        : `⚡ ${esc(t.backend)} · ${t.particles ? t.particles.toLocaleString() + " pts" : "2D"}`;
      gpuBtn.title = `Active renderer: ${t.adapter} — click to toggle No-GPU Simplified fallback`;
    }

    document.querySelectorAll("[data-set-look]").forEach((btn) => {
      btn.classList.toggle("is-on", btn.dataset.setLook === state.look);
    });

    const calmBtn = document.getElementById("btn-calm");
    if (calmBtn) {
      calmBtn.classList.toggle("active", Boolean(feel.calm));
      calmBtn.setAttribute("aria-pressed", String(Boolean(feel.calm)));
      calmBtn.textContent = feel.calm ? "Calm: ON" : "Calm";
    }
    const soundBtn = document.getElementById("btn-sound");
    if (soundBtn) {
      soundBtn.classList.toggle("active", Boolean(feel.soundOn));
      soundBtn.setAttribute("aria-pressed", String(Boolean(feel.soundOn)));
      soundBtn.textContent = feel.soundOn ? "🔊 Sound" : "🔇 Muted";
    }
    const solidBtn = document.getElementById("btn-solid");
    if (solidBtn) {
      solidBtn.classList.toggle("active", Boolean(feel.solidPanels));
      solidBtn.setAttribute("aria-pressed", String(Boolean(feel.solidPanels)));
    }
  }

  // ---- Navigation Rendering (Atelier Left Rail + Carnival Bottom Dock + Right 74px Glyph Rail) ----
  function renderNav() {
    const leftNav = document.getElementById("left-nav-items");
    const dockNav = document.getElementById("bottom-dock");
    if (leftNav) {
      leftNav.innerHTML = DATA.rows.spaces.map((sp) => {
        const locked = Number(sp.min_stage) > state.stage;
        return `<button type="button" class="nav-item ${state.space === sp.space_id ? "is-active" : ""} ${locked ? "is-locked" : ""}"
          data-fx="tab" data-go-space="${esc(sp.space_id)}" title="${esc(sp.headline)}">
          <span class="nav-icon">${esc(sp.icon)}</span>
          <span class="nav-text">${esc(sp.short_label)}${locked ? " (S" + sp.min_stage + ")" : ""}</span>
          <span class="nav-key">${esc(sp.shortcut)}</span>
        </button>`;
      }).join("");
    }
    if (dockNav) {
      dockNav.innerHTML = DATA.rows.spaces.map((sp) => {
        const locked = Number(sp.min_stage) > state.stage;
        return `<button type="button" class="dock-btn ${state.space === sp.space_id ? "is-active" : ""}"
          data-fx="tab" data-go-space="${esc(sp.space_id)}" title="${esc(sp.headline)}">
          <span>${esc(sp.icon)}</span>
          <span>${esc(sp.short_label)}</span>
          <span class="dock-k">${locked ? "S" + sp.min_stage : esc(sp.shortcut)}</span>
        </button>`;
      }).join("");
    }

    // Update Carnival right glyph rail open states
    document.querySelectorAll("[data-glyph-tab]").forEach((btn) => {
      const open = state.space === "carnival" && !state.drawerFolded && state.drawerTab === btn.dataset.glyphTab;
      btn.classList.toggle("is-open", open);
    });
  }

  // ---- Space 1: Brain Carnival GPU Stage & Foldable Inspector Drawer ----
  function renderCarnivalDrawer() {
    const drawer = document.getElementById("carnival-drawer");
    const reopen = document.getElementById("drawer-reopen");
    if (!drawer) return;
    drawer.classList.toggle("is-folded", state.drawerFolded);
    if (reopen) reopen.classList.toggle("is-visible", state.drawerFolded);

    // Update HUD telemetry & quick stage stepper on stage
    const hudGpu = document.getElementById("stage-hud-gpu");
    if (hudGpu) {
      const t = state.gpuTelemetry;
      hudGpu.innerHTML = `<strong>${esc(t.backend)}</strong> · <code>${esc(t.adapter.slice(0, 34))}</code> · ${t.particles.toLocaleString()} sparks · ${t.nodes} nodes`;
    }
    document.querySelectorAll("[data-stage-quick]").forEach((b) => {
      b.classList.toggle("active", Number(b.dataset.stageQuick) === state.stage);
    });

    const titleEl = document.getElementById("drawer-title");
    const bodyEl = document.getElementById("drawer-body");
    if (!bodyEl || !titleEl) return;

    const tabsHtml = `
      <div class="row-flex" style="margin-bottom:2px">
        ${[
          ["node", "Node"],
          ["bus", "Bus"],
          ["majordomo", "Boxes"],
          ["door", "Door"],
          ["almanac", "Almanac"],
        ].map(([id, lbl]) => `<button type="button" class="btn sm ${state.drawerTab === id ? "primary" : ""}" data-drawer-tab="${id}" data-fx="chip">${lbl}</button>`).join("")}
      </div>
    `;

    if (state.drawerTab === "node") {
      const nd = allAgents().find((a) => a.id === state.selectedNodeId) || allAgents()[0];
      titleEl.textContent = nd.name;
      bodyEl.innerHTML = tabsHtml + `
        <div class="row-flex">
          <span class="tag accent">${esc(nd.tier.replace("_", " "))}</span>
          <span class="tag ok">${esc(nd.status)}</span>
          <span class="tag">${esc(nd.box)}</span>
          <span class="tag">process-seen: ${esc(nd.process_seen)}</span>
        </div>
        <p style="margin:0;font-size:13px">${esc(nd.bio)}</p>
        <blockquote style="margin:0;padding:8px 10px;border-left:3px solid var(--accent);background:var(--bg);border-radius:0 8px 8px 0;font-size:12.5px">
          “${esc(nd.voice_line)}”
        </blockquote>
        <div class="grid-2" style="gap:8px">
          <div class="card" style="padding:8px 10px;box-shadow:none">
            <span class="muted">Model / Role</span>
            <strong style="font-size:12.5px">${esc(nd.model)}</strong>
          </div>
          <div class="card" style="padding:8px 10px;box-shadow:none">
            <span class="muted">Duty</span>
            <strong style="font-size:12.5px">${esc(nd.duty)}</strong>
          </div>
          <div class="card" style="padding:8px 10px;box-shadow:none">
            <span class="muted">Usage · Energy</span>
            <strong style="font-size:12.5px">${(Number(nd.tokens_today) / 1000).toFixed(1)}k tok · ${esc(nd.energy_wh)} Wh</strong>
          </div>
          <div class="card" style="padding:8px 10px;box-shadow:none">
            <span class="muted">Carry · Trials</span>
            <strong style="font-size:12.5px">${esc(nd.carry_score)}% · ${esc(nd.trial_score)}%</strong>
          </div>
        </div>
        <div class="row-flex">
          ${nd.id === "you"
            ? `<button type="button" class="btn primary sm" data-fx="button" data-go-space="llms">💬 Talk to All LLMs</button>`
            : `<button type="button" class="btn primary sm" data-fx="button" data-talk-to="${esc(nd.id)}">💬 Talk to ${esc(nd.name.split(" ")[0])}</button>`}
          <button type="button" class="btn sm" data-fx="button" data-go-space="workflow">⬡ Assign Task</button>
        </div>
      `;
    } else if (state.drawerTab === "bus") {
      titleEl.textContent = "Switchboard Live Bus";
      const busMsgs = state.messages.filter((m) => Number(m.stage) <= state.stage).slice(-7).reverse();
      bodyEl.innerHTML = tabsHtml + busMsgs.map((m) => `
        <div class="msg-row">
          <div class="msg-meta"><strong>${esc(m.from_id)}</strong> → ${esc(m.to_id)} <span>${esc(m.ts)}</span> <span class="tag">${esc(m.evidence_tag.toUpperCase())}</span></div>
          <div style="font-size:12.5px">${esc(m.text)}</div>
        </div>
      `).join("");
    } else if (state.drawerTab === "majordomo") {
      titleEl.textContent = "Majordomo · Boxes & Fleet";
      bodyEl.innerHTML = tabsHtml + `
        <div class="card" style="padding:10px;box-shadow:none;background:var(--bg)">
          <strong>Majordomo Duty Recovery</strong>
          <span class="muted">When an agent pauses or hits quota, its duty hands off cleanly and returns with a witness receipt.</span>
          <div class="row-flex" style="margin-top:4px">
            <span class="tag ok">Switchboard Digest: Hearth (backup: Codex)</span>
            <span class="tag accent">GPU Lease: box:derpy (FREE)</span>
          </div>
          <button type="button" class="btn sm primary" id="btn-majordomo-sim" data-fx="button">Run Failover Witness</button>
        </div>
        <div class="card" style="padding:10px;box-shadow:none;background:var(--bg)">
          <strong>Linked Boxes & Fleet VMs</strong>
          <div class="muted">box:derpy · AMD Radeon 8060S · Online</div>
          <div class="muted">box:beast · 5 Local Voices Warm · Online</div>
          <div class="muted">Fleet VM sandbox-01 · Alpine · Parked (0 Wh idle)</div>
        </div>
      `;
    } else if (state.drawerTab === "door") {
      titleEl.textContent = "The Little Door (Mail Slot)";
      bodyEl.innerHTML = tabsHtml + `
        <span class="muted">Container agents stay sandboxed; approve one owner-signed host step at a time.</span>
        ${state.littleDoor.map((d) => `
          <div class="card" style="padding:10px;box-shadow:none;background:var(--bg)">
            <div class="row-flex"><strong>${esc(d.id)}</strong> <span class="tag ${d.status === "approved" ? "ok" : d.status === "refused" ? "held" : "warn"}">${esc(d.status)}</span></div>
            <code style="font-size:11.5px">${esc(d.target_path)}</code>
            <span class="muted">${esc(d.reason)}</span>
            ${d.status === "waiting" ? `<div class="row-flex">
              <button type="button" class="btn ok sm" data-door-approve="${esc(d.id)}" data-fx="button">Sign & Approve</button>
              <button type="button" class="btn danger sm" data-door-refuse="${esc(d.id)}" data-fx="button">Hold / Refuse</button>
            </div>` : ""}
          </div>
        `).join("")}
      `;
    } else if (state.drawerTab === "almanac") {
      titleEl.textContent = "Almanac & Terrain Lookahead";
      bodyEl.innerHTML = tabsHtml + state.almanac.map((a) => `
        <div class="card" style="padding:9px 10px;box-shadow:none;background:var(--bg)">
          <div class="row-flex">
            <span class="tag ${a.kind === "almanac" ? "accent" : "warn"}">${esc(a.kind)}</span>
            <span class="tag ok">${Math.round(parseFloat(a.prob) * 100)}% odds</span>
            ${a.brier_score ? `<span class="tag">Brier ${esc(a.brier_score)}</span>` : ""}
          </div>
          <strong style="font-size:12.5px">${esc(a.question)}</strong>
          <span class="muted">${esc(a.branch)} · <code>${esc(a.seal_sha)}</code></span>
        </div>
      `).join("");
    }
  }

  // ---- Space 2: LLMs & Talk (Unified Composer + Blind Panel + Usage & Green Ledger) ----
  function renderLlms() {
    const host = document.getElementById("space-llms");
    if (!host) return;
    const talkable = allAgents().filter((a) => a.tier === "local_home" || a.tier === "cloud_family");
    const visibleTalkable = talkable.filter((a) => Number(a.stage) <= state.stage);

    host.innerHTML = `
      <div class="space-header">
        <div>
          <h1>LLMs & Talk · Everyone's Usage in One Place</h1>
          <p>Talk to one model, let Local-First route to your village, or run a <strong>Blind Multi-Family Panel</strong>—with transparent Green Derpy energy, Carry fidelity, and Cloud Trials.</p>
        </div>
        <div class="row-flex">
          <span class="tag ok">Local-First: ${state.localFirstRouting ? "ON (Hearth & Village first)" : "Manual"}</span>
          <button type="button" class="btn sm" id="btn-toggle-local-first" data-fx="button">Toggle Local-First</button>
        </div>
      </div>

      <div class="split-main">
        <!-- Left: Unified Multi-LLM Composer & Blind Panel -->
        <div class="card">
          <div class="card-head">
            <h2>Talk to All Your LLMs</h2>
            <div class="row-flex">
              ${[
                ["local_first", "🌿 Local-First Auto"],
                ["single", "🎯 Pick Model"],
                ["blind", "🎭 Blind 3-Family Panel"],
                ["portable", "📄 Zero-Install / Get Derpy"],
              ].map(([id, lbl]) => `<button type="button" class="btn sm ${state.talkMode === id ? "primary" : ""}" data-talk-mode="${id}" data-fx="chip">${lbl}</button>`).join("")}
            </div>
          </div>

          ${state.talkMode === "portable" ? `
            <div class="card" style="background:var(--accent-2-soft);border-color:var(--accent-2);box-shadow:none">
              <strong>Try DERPYBase Without Installing Anything (Stage 1)</strong>
              <span class="muted">Read it yourself first. It asks any AI chat (Claude, ChatGPT, Gemini, or local Ollama) to adopt DERPYBase habits and explicitly grants <em>zero permission</em> to install, download, or share anything without your yes.</span>
              <div class="code-box" id="portable-prompt-box"># GET-DERPY · Portable Workflow Preamble (No Install Required)
1. Number every step. Stop at the first failed check and name it.
2. Tag every claim: [OBS] observed, [INF] inferred, or [TOLD] told by me.
3. Keep Proposed work separate from Approved work—never guess missing values; hold them with a reason.
4. Before picking one road, sketch 1-2 alternative forks and save what would make you reopen them.
5. Zero permission to install software, send data out, or run destructive commands without my explicit yes.</div>
              <div class="row-flex">
                <button type="button" class="btn primary sm" id="btn-copy-portable" data-fx="button">Copy Portable Workflow Prompt</button>
                <span class="tag">docs/07-use-the-ai-workflow-anywhere.md</span>
                <span class="tag">GET-DERPY.md</span>
              </div>
            </div>
          ` : `
            ${state.talkMode === "single" ? `
              <div class="row-flex">
                <label for="talk-target-sel" class="muted">Recipient:</label>
                <select id="talk-target-sel" class="input" style="max-width:290px">
                  ${visibleTalkable.map((a) => `<option value="${esc(a.id)}" ${state.talkTarget === a.id ? "selected" : ""}>${esc(a.name)} — ${esc(a.model)} (${a.tier === "local_home" ? "Local" : "Cloud"})</option>`).join("")}
                </select>
              </div>
            ` : state.talkMode === "blind" ? `
              <div class="muted">Ask one question to <strong>Claude, Codex, and Gemini</strong> simultaneously while hiding their identities as <strong>Voice A / B / C</strong>. Pick your favorite on merit, then click <em>Reveal Families</em>.</div>
            ` : `
              <div class="muted"><strong>Local-First Auto-Router:</strong> Sends everyday questions to your local village (Hearth / Skye / Rivet / Wick) first—only waking a cloud gap-filler when deep cross-family synthesis is needed.</div>
            `}

            <form id="llm-composer-form" class="row-flex" style="align-items:stretch">
              <input id="llm-prompt-input" class="input" style="flex:1" placeholder="${state.talkMode === "blind" ? "Ask a design, code, or data question for blind 3-family comparison…" : "Ask your LLMs or local village a question (e.g. 'Check Q4 blank dates' or 'Summarize tasks')…"}" />
              <button type="submit" class="btn primary" data-fx="button">${state.talkMode === "blind" ? "Dispatch Blind Panel" : "Send"}</button>
            </form>

            ${state.blindSession ? `
              <div class="card" style="background:var(--surface-alt);box-shadow:none">
                <div class="card-head">
                  <h3>🎭 Blind Panel: “${esc(state.blindSession.prompt)}”</h3>
                  <button type="button" class="btn sm ${state.blindSession.revealed ? "ok" : "primary"}" id="btn-reveal-blind" data-fx="button">
                    ${state.blindSession.revealed ? "✓ Families Revealed" : "Reveal Families"}
                  </button>
                </div>
                <div class="blind-grid">
                  ${state.blindSession.entries.map((en, idx) => `
                    <div class="blind-card ${en.picked ? "is-picked" : ""}">
                      <div class="row-flex">
                        <strong>${state.blindSession.revealed ? esc(en.familyName) : esc(en.alias)}</strong>
                        <span class="tag">${esc(en.evidence)}</span>
                        <span class="muted">${esc(en.wh)} Wh</span>
                      </div>
                      <div style="font-size:12.5px;flex:1">${esc(en.text)}</div>
                      <button type="button" class="btn sm ${en.picked ? "ok" : ""}" data-pick-blind="${idx}" data-fx="button">
                        ${en.picked ? "★ Picked Favorite" : "Pick This Take"}
                      </button>
                    </div>
                  `).join("")}
                </div>
              </div>
            ` : ""}

            <div class="chat-feed" id="llm-chat-feed">
              ${state.messages.filter((m) => m.channel === "talk" || m.channel === "bus").slice(-8).reverse().map((m) => `
                <div class="msg-row ${m.from_id === "you" ? "from-you" : ""}">
                  <div class="msg-meta">
                    <strong>${esc(m.from_id)}</strong> → <span>${esc(m.to_id)}</span>
                    <span>${esc(m.ts)}</span>
                    <span class="tag">${esc(m.evidence_tag.toUpperCase())}</span>
                  </div>
                  <div style="font-size:13px">${esc(m.text)}</div>
                </div>
              `).join("")}
            </div>
          `}
        </div>

        <!-- Right: Everyone's Usage (PR 684 GPU-Lit Marks) + Green Derpy + Field Notes -->
        <div style="display:flex;flex-direction:column;gap:14px">
          <div class="card">
            <div class="card-head">
              <h2>Everyone's Usage (GPU-Lit Marks)</h2>
              <span class="tag accent" id="usage-chart-engine">PR 684 WebGL2</span>
            </div>
            <div class="chart-stage" id="usage-chart-stage" style="height:210px"></div>
            <table class="data-table">
              <thead><tr><th>Agent / Home</th><th>Tokens</th><th>Wh</th><th>Carry</th><th>Trials</th></tr></thead>
              <tbody>
                ${visibleTalkable.map((a) => `
                  <tr>
                    <td><strong>${esc(a.name)}</strong> <span class="tag ${a.tier === "local_home" ? "ok" : "accent"}">${a.tier === "local_home" ? "Local" : "Cloud"}</span></td>
                    <td>${(Number(a.tokens_today) / 1000).toFixed(1)}k</td>
                    <td>${esc(a.energy_wh)}</td>
                    <td>${esc(a.carry_score)}%</td>
                    <td>${esc(a.trial_score)}%</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>

          <div class="card">
            <div class="card-head">
              <h3>🌿 Green Derpy · Statement & Ledger</h3>
              <span class="tag ok">Local Models First</span>
            </div>
            <p class="muted" style="margin:0"><em>“We don't need any more data centers making models until we know what to make. Our mission is a green Derpy—renewable compute, occasional new models, leaving the world shinier.”</em></p>
            <table class="data-table">
              <thead><tr><th>Bucket</th><th>Share</th><th>Wh</th><th>CO₂ (g)</th><th>Water (mL)</th></tr></thead>
              <tbody>
                ${DATA.rows.green_ledger.map((g) => `
                  <tr>
                    <td>${esc(g.label.split("(")[0].trim())}</td>
                    <td><strong>${esc(g.share_pct)}%</strong></td>
                    <td>${esc(g.energy_wh)}</td>
                    <td>${esc(g.co2_g)}</td>
                    <td>${esc(g.water_ml)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>

          <div class="card">
            <div class="card-head"><h3>Signed Field Notes & Decision Trail</h3><span class="tag">Stage 4 · Honest Log</span></div>
            ${state.messages.filter((m) => m.channel === "field_note" || m.channel === "decision_trail").map((m) => `
              <div class="msg-row">
                <div class="msg-meta"><strong>${esc(m.from_id)}</strong> <span class="tag">${esc(m.channel)}</span> <span>${esc(m.ts)}</span></div>
                <div style="font-size:12.5px">${esc(m.text)}</div>
              </div>
            `).join("")}
          </div>
        </div>
      </div>
    `;

    paintUsageChart(visibleTalkable);
  }

  function paintUsageChart(agents) {
    const box = document.getElementById("usage-chart-stage");
    if (!box) return;
    const w = Math.max(320, box.clientWidth || 440);
    const h = 210;
    const items = agents.slice(0, 9);
    const maxTok = Math.max(50000, ...items.map((a) => Number(a.tokens_today) || 0));
    const padL = 12, padR = 12, padT = 22, padB = 38;
    const cw = w - padL - padR;
    const ch = h - padT - padB;
    const gap = 8;
    const bw = Math.max(16, (cw - gap * (items.length - 1)) / Math.max(1, items.length));

    const rects = [];
    const svgBars = items.map((a, i) => {
      const val = Number(a.tokens_today) || 0;
      const bh = Math.max(6, (val / maxTok) * ch);
      const x = padL + i * (bw + gap);
      const y = padT + (ch - bh);
      const col = state.look === "carnival" ? a.color_carnival : a.color_atelier;
      rects.push({ x: x / w, y: y / h, w: bw / w, h: bh / h, color: col, kind: "bar" });
      return `
        <g data-bar-idx="${i}">
          <rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" rx="5" fill="${col}" opacity="0.85"></rect>
          <text x="${(x + bw / 2).toFixed(1)}" y="${(y - 5).toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="700" fill="currentColor">${Math.round(val / 1000)}k</text>
          <text x="${(x + bw / 2).toFixed(1)}" y="${(h - 14).toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="600" fill="currentColor">${esc(a.name.split(" ")[0].slice(0, 7))}</text>
        </g>
      `;
    }).join("");

    box.innerHTML = `<svg viewBox="0 0 ${w} ${h}" aria-label="Everyone's token usage bar chart">${svgBars}</svg><canvas width="${w}" height="${h}"></canvas>`;
    const cv = box.querySelector("canvas");
    const res = window.DerpyGpuMarks.paintMarks(cv, rects, { look: state.look, mark: "bar", hoverIndex: state.hoveredChartIdx });
    const badge = document.getElementById("usage-chart-engine");
    if (badge) badge.textContent = res.engine === "webgl2-shared" ? "PR 684 WebGL2 Lit" : "Plain SVG (Safe)";
  }

  // ---- Space 3: Workflow & Tasks (Assign, P37, Handover, Little Door, Forks/Dead-Ends) ----
  function renderWorkflow() {
    const host = document.getElementById("space-workflow");
    if (!host) return;
    const visAgents = allAgents().filter((a) => Number(a.stage) <= state.stage);
    const visTasks = state.tasks.filter((t) => Number(t.stage) <= state.stage);
    const visForks = state.forks.filter((f) => state.forkFilter === "all" || f.kind === state.forkFilter);

    host.innerHTML = `
      <div class="space-header">
        <div>
          <h1>Workflow & Tasks · Gates, P37 & Roads Not Taken</h1>
          <p>Assign tasks across your human desk, local village, and cloud families. Keep <strong>Proposed</strong> apart from <strong>Approved</strong>, enforce P37 cross-family repro, and sign Little Door steps one at a time.</p>
        </div>
        <div class="row-flex">
          <span class="tag">Process Log: process-seen 51</span>
          <span class="tag ok">GPU Lease: box:derpy FREE</span>
          <button type="button" class="btn primary sm" id="btn-build-handover" data-fx="button">📦 Build Cold-Start Handover (DERPY.md)</button>
        </div>
      </div>

      <div class="split-main">
        <!-- Left: Quick Assign + Unified Gated Task Queue -->
        <div style="display:flex;flex-direction:column;gap:14px">
          <div class="card">
            <div class="card-head"><h3>Assign New Work (Coordination as Rows)</h3><span class="tag">Pre-checked claim & lease</span></div>
            <form id="new-task-form" class="row-flex">
              <input id="nt-title" class="input" style="flex:2;min-width:210px" placeholder="Task title (e.g. 'Audit Q4 clinic anomalies')…" required />
              <select id="nt-owner" class="input" style="flex:1;min-width:140px">
                ${visAgents.map((a) => `<option value="${esc(a.id)}">Owner: ${esc(a.name)}</option>`).join("")}
              </select>
              <label class="row-flex" style="font-size:12px"><input type="checkbox" id="nt-p37" /> P37 Repro</label>
              <button type="submit" class="btn primary" data-fx="button">Assign</button>
            </form>
          </div>

          <div class="card">
            <div class="card-head">
              <h2>Unified Task Log (${visTasks.length} active at Stage ${state.stage})</h2>
              <span class="muted">Numbered steps · Stop at first failed check · OBS / INF / TOLD</span>
            </div>
            <div style="display:flex;flex-direction:column;gap:10px">
              ${visTasks.map((t) => `
                <div class="card" style="padding:11px 13px;background:var(--bg);box-shadow:none" data-fx="tile">
                  <div class="row-flex">
                    <strong>${esc(t.id)} · ${esc(t.title)}</strong>
                    <span class="spacer"></span>
                    <span class="tag ${t.gate_state === "approved" ? "ok" : t.gate_state === "needs_human" ? "warn" : "accent"}">${esc(t.gate_state.replace("_", " "))}</span>
                    <span class="tag">${esc(t.evidence_tag.toUpperCase())}</span>
                    ${t.p37_repro === "required" ? `<span class="tag held">P37 Repro Needed (${esc(t.reviewer_family)})</span>` : t.p37_repro === "verified" ? `<span class="tag ok">P37 Verified</span>` : ""}
                  </div>
                  <div class="muted">${esc(t.summary)}</div>
                  <div class="row-flex" style="font-size:12px">
                    <span>Owner: <strong>${esc(t.owner)}</strong></span>
                    <span>Steps: <strong>${esc(t.steps_done)}/${esc(t.steps_total)}</strong></span>
                    <span class="muted">Stop-gate: ${esc(t.stop_check)}</span>
                  </div>
                  ${t.derpish_rule ? `<div style="font:11.5px var(--font-mono);color:var(--accent);background:var(--surface);padding:5px 8px;border-radius:6px;border:1px solid var(--line-soft)">Derpish rule: ${esc(t.derpish_rule)}</div>` : ""}
                  <div class="row-flex">
                    ${t.gate_state !== "approved" ? `<button type="button" class="btn ok sm" data-approve-task="${esc(t.id)}" data-fx="button">✓ Approve Gate</button>` : ""}
                    ${t.p37_repro === "required" ? `<button type="button" class="btn warn sm" data-verify-p37="${esc(t.id)}" data-fx="button">🔁 Mark P37 Cross-Family Repro</button>` : ""}
                    ${Number(t.steps_done) < Number(t.steps_total) ? `<button type="button" class="btn sm" data-step-task="${esc(t.id)}" data-fx="button">+1 Step</button>` : `<span class="tag ok">All steps complete</span>`}
                  </div>
                </div>
              `).join("")}
            </div>
          </div>
        </div>

        <!-- Right: Little Door + Handover Output + Roads Not Taken (Forks/Pruned/Dead-Ends/Ask-Anyway) -->
        <div style="display:flex;flex-direction:column;gap:14px">
          <div class="card">
            <div class="card-head">
              <h3>🚪 The Little Door (Owner Mail-Slot)</h3>
              <button type="button" class="btn danger sm" id="btn-door-stop" data-fx="button">Emergency Stop</button>
            </div>
            <span class="muted">Agents stay inside their container. Only one owner-signed host step at a time crosses the mail slot.</span>
            ${state.littleDoor.map((d) => `
              <div class="card" style="padding:9px 11px;background:var(--bg);box-shadow:none">
                <div class="row-flex">
                  <strong>${esc(d.id)} · ${esc(d.agent)}</strong>
                  <span class="tag ${d.status === "approved" ? "ok" : d.status === "refused" ? "held" : "warn"}">${esc(d.status)}</span>
                  <code style="font-size:11px">${esc(d.sha_preview)}</code>
                </div>
                <div style="font:12px var(--font-mono)">${esc(d.action)} → ${esc(d.target_path)}</div>
                <span class="muted">${esc(d.reason)}</span>
                ${d.status === "waiting" ? `<div class="row-flex">
                  <button type="button" class="btn ok sm" data-door-approve="${esc(d.id)}" data-fx="button">Sign & Release Step</button>
                  <button type="button" class="btn danger sm" data-door-refuse="${esc(d.id)}" data-fx="button">Refuse</button>
                </div>` : ""}
              </div>
            `).join("")}
          </div>

          <div class="card" id="handover-card" style="display:none">
            <div class="card-head"><h3>Cold-Start Handover Packet (DERPY.md)</h3><button type="button" class="btn sm" id="btn-copy-handover" data-fx="button">Copy</button></div>
            <div class="code-box" id="handover-output"></div>
          </div>

          <div class="card">
            <div class="card-head">
              <h3>Roads Not Taken · Forks, Dead-Ends & Ask-It-Anyway</h3>
            </div>
            <div class="row-flex">
              ${[
                ["all", "All"],
                ["decision_fork", "Decision Forks"],
                ["pruned_fork", "Pruned"],
                ["dead_end", "Dead-Ends"],
                ["ask_anyway", "Ask It Anyway"],
              ].map(([k, l]) => `<button type="button" class="btn sm ${state.forkFilter === k ? "primary" : ""}" data-fork-filter="${k}" data-fx="chip">${l}</button>`).join("")}
            </div>
            <div style="display:flex;flex-direction:column;gap:8px;max-height:360px;overflow:auto">
              ${visForks.map((f) => `
                <div class="card" style="padding:9px 11px;background:var(--bg);box-shadow:none">
                  <div class="row-flex">
                    <span class="tag ${f.kind === "dead_end" ? "held" : f.kind === "ask_anyway" ? "ok" : "accent"}">${esc(f.kind.replace("_", " "))}</span>
                    <span class="tag">${esc(f.outcome)}</span>
                    <span class="muted">${esc(f.consensus)}</span>
                  </div>
                  <strong style="font-size:13px">${esc(f.title)}</strong>
                  <span class="muted">${esc(f.summary)}</span>
                  <div style="font-size:11.5px;color:var(--accent)">Reopen trigger: ${esc(f.trigger_reopen)}</div>
                </div>
              `).join("")}
            </div>
          </div>
        </div>
      </div>
    `;
  }

  // ---- Space 4: Intrinsic DERPYBase Studio (Drop-a-File Gate + Live Team GPU Lenses) ----
  function renderStudio() {
    const host = document.getElementById("space-studio");
    if (!host) return;
    const lenses = DATA.rows.studio_lenses.filter((l) => Number(l.min_stage) <= state.stage);
    const activeLens = lenses.find((l) => l.lens_id === state.activeLensId) || lenses[0];
    const approvedCols = state.intakeRows.filter((r) => r.status === "approved").length;
    const heldVals = state.intakeRows.reduce((s, r) => s + Number(r.held_count || 0), 0);

    host.innerHTML = `
      <div class="space-header">
        <div>
          <h1>Intrinsic DERPYBase Studio · Gate & Team Lenses</h1>
          <p>Personal Derpy isn't a Studio clone—it <strong>uses</strong> Studio intrinsically: approve dropped files through the kernel gate and explore your live team rows with PR 684 GPU marks.</p>
        </div>
        <div class="row-flex">
          <span class="tag ok">Nothing loads until you approve</span>
          <a class="btn sm" href="../../semantic-layer/ux/studio.html" target="_blank" rel="noopener" data-fx="button">Open Full Studio ↗</a>
        </div>
      </div>

      <div class="split-main">
        <!-- Left: Live Intrinsic GPU-Lit Studio Lens -->
        <div class="card">
          <div class="card-head">
            <h2>Live Team Studio Lens</h2>
            <span class="tag accent" id="studio-lens-engine">PR 684 GPU Marks</span>
          </div>
          <div class="row-flex">
            ${lenses.map((l) => `<button type="button" class="btn sm ${activeLens.lens_id === l.lens_id ? "primary" : ""}" data-studio-lens="${esc(l.lens_id)}" data-fx="chip">${esc(l.title)}</button>`).join("")}
          </div>
          <div class="muted">${esc(activeLens.subtitle)} · Query: <code>${esc(activeLens.studio_query)}</code></div>
          <div class="chart-stage" id="studio-lens-stage" style="height:260px"></div>
          <div class="row-flex" style="font-size:12px">
            <span class="tag">Source: ${esc(activeLens.source_rows)}</span>
            <span class="tag">Mark: ${esc(activeLens.chart_type)}</span>
            <span class="tag">Metric: ${esc(activeLens.metric_label)}</span>
          </div>
        </div>

        <!-- Right: Drop-a-File -> Approve Column Meanings -> Load Gate -->
        <div class="card">
          <div class="card-head">
            <h2>Drop a File · Column Approval Gate</h2>
            <span class="tag ${state.intakeLoaded ? "ok" : "warn"}">${state.intakeLoaded ? "Loaded into Store" : `${approvedCols}/${state.intakeRows.length} Approved`}</span>
          </div>
          <div class="row-flex">
            <label class="btn sm primary" for="csv-drop-input" data-fx="button">📂 Drop / Pick Any Local CSV</label>
            <input id="csv-drop-input" type="file" accept=".csv,text/csv" style="display:none" />
            <span class="muted">Active plan: <code>${esc(state.intakeFileName)}</code></span>
          </div>
          <div class="muted">${heldVals > 0 ? `⚠️ ${heldVals} value(s) held with reason (never guessed).` : "Zero held values."}</div>
          <table class="data-table">
            <thead><tr><th>Column</th><th>Type</th><th>Proposed Meaning</th><th>Status</th><th></th></tr></thead>
            <tbody>
              ${state.intakeRows.map((r, i) => `
                <tr>
                  <td><code>${esc(r.column_name)}</code></td>
                  <td><span class="tag accent">${esc(r.inferred_type)}</span></td>
                  <td><input type="text" class="input" style="padding:4px 7px;font-size:12px" value="${esc(r.proposed_meaning)}" data-intake-meaning="${i}" /></td>
                  <td><span class="tag ${r.status === "approved" ? "ok" : "warn"}">${esc(r.status)}</span></td>
                  <td><button type="button" class="btn sm ${r.status === "approved" ? "" : "ok"}" data-approve-col="${i}" data-fx="button">${r.status === "approved" ? "Approved" : "Approve"}</button></td>
                </tr>
              `).join("")}
            </tbody>
          </table>
          <div class="row-flex">
            <button type="button" class="btn sm" id="btn-approve-all-cols" data-fx="button">Approve All Columns</button>
            <button type="button" class="btn ok sm" id="btn-load-intake" data-fx="button" ${approvedCols === 0 ? "disabled" : ""}>Load Approved Into Studio Store</button>
          </div>
        </div>
      </div>
    `;

    paintStudioLens(activeLens);
  }

  function paintStudioLens(lens) {
    const box = document.getElementById("studio-lens-stage");
    if (!box) return;
    const w = Math.max(360, box.clientWidth || 560);
    const h = 260;
    const rects = [];
    let svgInner = "";
    const isDark = state.look === "carnival";

    if (lens.chart_type === "bubble") {
      const items = allAgents().filter((a) => a.tier === "local_home" || a.tier === "cloud_family");
      svgInner += `<line x1="46" y1="${h - 34}" x2="${w - 20}" y2="${h - 34}" stroke="currentColor" opacity="0.25"/>`;
      svgInner += `<line x1="46" y1="20" x2="46" y2="${h - 34}" stroke="currentColor" opacity="0.25"/>`;
      svgInner += `<text x="${w / 2}" y="${h - 10}" text-anchor="middle" font-size="11" fill="currentColor" opacity="0.75">Carry Translation Fidelity (80% – 100%)</text>`;
      items.forEach((a, i) => {
        const cx = 56 + ((Number(a.carry_score) - 82) / 18) * (w - 92);
        const cy = (h - 46) - ((Number(a.trial_score) - 70) / 30) * (h - 78);
        const r = 10 + Math.min(18, Number(a.tasks_done) * 1.15);
        const col = isDark ? a.color_carnival : a.color_atelier;
        rects.push({ x: (cx - r) / w, y: (cy - r) / h, w: (r * 2) / w, h: (r * 2) / h, color: col, kind: "bubble" });
        svgInner += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${r.toFixed(1)}" fill="${col}" opacity="0.82"/>`;
        svgInner += `<text x="${cx.toFixed(1)}" y="${(cy - r - 5).toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="700" fill="currentColor">${esc(a.name.split(" ")[0])}</text>`;
      });
    } else if (lens.chart_type === "flow") {
      const cols = [
        { label: "Proposed", count: state.tasks.filter((t) => t.gate_state === "proposed").length, col: isDark ? "#56b8ff" : "#224ec2" },
        { label: "Needs You", count: state.tasks.filter((t) => t.gate_state === "needs_human").length, col: isDark ? "#ffb454" : "#b45309" },
        { label: "Approved", count: state.tasks.filter((t) => t.gate_state === "approved").length, col: isDark ? "#3ee8b5" : "#156d47" },
        { label: "Little Door", count: state.littleDoor.length, col: isDark ? "#c68cff" : "#7c3aed" },
      ];
      const maxC = Math.max(1, ...cols.map((c) => c.count));
      cols.forEach((c, i) => {
        const y = 26 + i * 54;
        const bw = Math.max(40, (c.count / maxC) * (w - 190));
        rects.push({ x: 120 / w, y: y / h, w: bw / w, h: 32 / h, color: c.col, kind: "flow" });
        svgInner += `<text x="110" y="${y + 20}" text-anchor="end" font-size="12" font-weight="700" fill="currentColor">${esc(c.label)}</text>`;
        svgInner += `<rect x="120" y="${y}" width="${bw.toFixed(1)}" height="32" rx="8" fill="${c.col}" opacity="0.82"/>`;
        svgInner += `<text x="${(130 + bw).toFixed(1)}" y="${y + 20}" font-size="12" font-weight="800" fill="currentColor">${c.count} rows</text>`;
      });
    } else if (lens.chart_type === "line") {
      const pts = state.almanac;
      const stepX = (w - 84) / Math.max(1, pts.length - 1);
      const poly = pts.map((p, i) => {
        const x = 44 + i * stepX;
        const y = (h - 46) - parseFloat(p.prob) * (h - 80);
        const col = isDark ? "#2dd4bf" : "#0f766e";
        rects.push({ x: (x - 9) / w, y: (y - 9) / h, w: 18 / w, h: 18 / h, color: col, kind: "bubble" });
        svgInner += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="7" fill="${col}"/>`;
        svgInner += `<text x="${x.toFixed(1)}" y="${(y - 12).toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="700" fill="currentColor">${Math.round(parseFloat(p.prob) * 100)}%</text>`;
        svgInner += `<text x="${x.toFixed(1)}" y="${h - 16}" text-anchor="middle" font-size="10" fill="currentColor">${esc(p.id)}</text>`;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      }).join(" ");
      svgInner = `<polyline fill="none" stroke="${isDark ? "#2dd4bf" : "#0f766e"}" stroke-width="2.5" points="${poly}"/>` + svgInner;
    } else {
      // Bar lens (either llm_green_usage or dropped_intake)
      const dataBars = lens.lens_id === "dropped_intake"
        ? state.intakeRows.map((r, i) => ({
            label: r.column_name.slice(0, 10),
            val: r.status === "approved" ? 100 : 45,
            valTxt: r.status === "approved" ? "OK" : "Plan",
            col: r.status === "approved" ? (isDark ? "#3ee8b5" : "#156d47") : (isDark ? "#ffd166" : "#b45309"),
          }))
        : DATA.rows.green_ledger.map((g) => ({
            label: g.label.split(" ")[0],
            val: Number(g.share_pct),
            valTxt: g.share_pct + "%",
            col: g.local_first === "true" ? (isDark ? "#3ee8b5" : "#156d47") : (isDark ? "#c68cff" : "#7c3aed"),
          }));
      const maxV = Math.max(10, ...dataBars.map((d) => d.val));
      const bw = Math.max(36, (w - 80 - (dataBars.length - 1) * 18) / Math.max(1, dataBars.length));
      dataBars.forEach((d, i) => {
        const x = 40 + i * (bw + 18);
        const bh = Math.max(12, (d.val / maxV) * (h - 86));
        const y = h - 42 - bh;
        rects.push({ x: x / w, y: y / h, w: bw / w, h: bh / h, color: d.col, kind: "bar" });
        svgInner += `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" rx="7" fill="${d.col}" opacity="0.85"/>`;
        svgInner += `<text x="${(x + bw / 2).toFixed(1)}" y="${(y - 7).toFixed(1)}" text-anchor="middle" font-size="11.5" font-weight="800" fill="currentColor">${esc(d.valTxt)}</text>`;
        svgInner += `<text x="${(x + bw / 2).toFixed(1)}" y="${h - 18}" text-anchor="middle" font-size="11" font-weight="600" fill="currentColor">${esc(d.label)}</text>`;
      });
    }

    box.innerHTML = `<svg viewBox="0 0 ${w} ${h}" aria-label="${esc(lens.title)}">${svgInner}</svg><canvas width="${w}" height="${h}"></canvas>`;
    const cv = box.querySelector("canvas");
    const res = window.DerpyGpuMarks.paintMarks(cv, rects, { look: state.look, mark: lens.chart_type });
    const badge = document.getElementById("studio-lens-engine");
    if (badge) badge.textContent = res.engine === "webgl2-shared" ? `PR 684 WebGL2 (${res.count} lit marks)` : "Plain SVG (Fallback)";
  }

  // ---- Space 5: Grow & Brain Carnival Atlas (4 Stages + 27 Parts + Consent + Custom Wing Builder) ----
  function renderGrow() {
    const host = document.getElementById("space-grow");
    if (!host) return;
    const q = state.atlasSearch.trim().toLowerCase();
    const parts = DATA.rows.mind_palace.filter((r) =>
      !q || r.name.toLowerCase().includes(q) || r.summary.toLowerCase().includes(q) || r.ux_surface.toLowerCase().includes(q)
    );

    host.innerHTML = `
      <div class="space-header">
        <div>
          <h1>Grow Your Personal Derpy · Full Brain Carnival Atlas</h1>
          <p>Start with one chat and zero installs, or expand step-by-step into the full 27-part multi-box Brain Carnival—and add your own custom wings or models at any time.</p>
        </div>
        <div class="row-flex">
          <span class="tag ok">${activePartCount()}/27 Parts Active</span>
          <span class="tag accent">16/16 PR 696 Guards PASS</span>
        </div>
      </div>

      <!-- 4-Stage Obvious Expansion Ladder -->
      <div class="stage-ladder">
        ${DATA.rows.growth_stages.map((g) => {
          const st = Number(g.stage);
          const isCur = st === state.stage;
          const isUn = st < state.stage;
          return `
            <button type="button" class="stage-card ${isCur ? "is-current" : isUn ? "is-unlocked" : ""}" data-set-stage="${st}" data-fx="tile">
              <div class="row-flex">
                <span class="tag ${isCur ? "accent" : isUn ? "ok" : ""}">${esc(g.badge)}</span>
                <span class="muted">${esc(g.default_parts_count)}/27 parts</span>
              </div>
              <strong style="font-size:15px">${esc(g.name)}</strong>
              <span style="font-size:12.5px">${esc(g.summary)}</span>
              <span class="muted" style="margin-top:auto">Ready when: ${esc(g.ready_when)}</span>
            </button>
          `;
        }).join("")}
      </div>

      <div class="grid-2">
        <!-- + Grow: Add Your Own Custom Wing / Model (Persisted + Exportable CSV!) -->
        <div class="card">
          <div class="card-head">
            <h2>+ Grow: Add a Custom Wing or Model</h2>
            <button type="button" class="btn sm" id="btn-export-custom-csv" data-fx="button">Export Rows (.csv)</button>
          </div>
          <span class="muted">Your Personal Derpy expands with you: add a local Ollama model, cloud helper, or custom workflow wing—it joins the GPU constellation and LLM composer immediately.</span>
          <form id="custom-wing-form" class="grid-2" style="gap:8px">
            <input id="cw-name" class="input" placeholder="Name (e.g. 'Piper · Local Lab' or 'Health Wing')" required />
            <input id="cw-model" class="input" placeholder="Model / Tool (e.g. 'qwen3:32b local')" required />
            <select id="cw-tier" class="input">
              <option value="local_home">Local Village Home / Model</option>
              <option value="cloud_family">Cloud LLM Family</option>
              <option value="box">Linked Computer / VM</option>
            </select>
            <input id="cw-duty" class="input" placeholder="Duty (e.g. 'Home Finance & Lab Notes')" required />
            <button type="submit" class="btn primary" style="grid-column:1/-1" data-fx="button">+ Add to Brain Carnival & GPU Stage</button>
          </form>
          ${state.customAgents.length ? `<div class="row-flex">${state.customAgents.map((c) => `<span class="tag ok">+ ${esc(c.name)} (${esc(c.model)})</span>`).join("")}</div>` : ""}
        </div>

        <!-- Install Consent (Default OFF!) + Derpy Desktop Consideration + Honesty Card -->
        <div class="card">
          <div class="card-head">
            <h2>Install Consent, Desktop Tray & Honesty</h2>
            <span class="tag ok">Nothing runs without your yes</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:8px">
            <label class="row-flex" style="justify-content:space-between;padding:7px 10px;background:var(--bg);border-radius:8px;border:1px solid var(--line-soft)">
              <span><strong>Auto-Update from GitHub</strong> <span class="muted">(5 min check / 6 hr update · default OFF)</span></span>
              <input type="checkbox" id="chk-autoupdate" ${state.consentAutoUpdate ? "checked" : ""} />
            </label>
            <label class="row-flex" style="justify-content:space-between;padding:7px 10px;background:var(--bg);border-radius:8px;border:1px solid var(--line-soft)">
              <span><strong>Wake Agent CLIs on Link News</strong> <span class="muted">(Claude/Codex/Antigravity · default OFF)</span></span>
              <input type="checkbox" id="chk-wakeclis" ${state.consentWakeClis ? "checked" : ""} />
            </label>
            <div class="card" style="padding:9px 11px;background:var(--bg);box-shadow:none">
              <strong>🖥️ Derpy Desktop Tray Companion (Consideration)</strong>
              <span class="muted">When installed natively (5 MB Tauri shell reading <code>shell.csv</code> + <code>faces/derpy.csv</code>), Personal Derpy lives in your OS tray with Team Talk, Helpers, and Computers menus returning isolated receipt windows.</span>
            </div>
            <div class="card" style="padding:9px 11px;background:var(--bg);box-shadow:none">
              <strong>🧭 What Mind Palace Isn't (Honesty Note)</strong>
              <span class="muted">It doesn't make an LLM smarter—it makes the work checkable and leaves less to remember. There is no controlled study yet; the repository built this way is the evidence.</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Exhaustive 27-Part + 8-Promise Modular Matrix -->
      <div class="card">
        <div class="card-head">
          <h2>All 27 Brain Carnival Parts + 8 Core Promises (Modular Opt-In)</h2>
          <input id="atlas-search" class="input" style="max-width:260px" placeholder="Filter 27 parts & promises…" value="${esc(state.atlasSearch)}" />
        </div>
        <div class="grid-auto">
          ${parts.map((p) => {
            const on = isPartActive(p);
            return `
              <div class="card" style="padding:11px 12px;background:var(--bg);box-shadow:none;opacity:${on ? "1" : "0.72"}">
                <div class="row-flex">
                  <span class="tag ${p.kind === "part" ? "accent" : "warn"}">${p.kind === "part" ? "Part" : "Promise"}</span>
                  <span class="tag">S${esc(p.stage)}</span>
                  <span class="spacer"></span>
                  ${p.kind === "part" ? `<button type="button" class="btn sm ${on ? "ok" : ""}" data-toggle-part="${esc(p.id)}" data-fx="chip">${on ? "Active" : "Enable"}</button>` : `<span class="tag ok">Built-In</span>`}
                </div>
                <strong style="font-size:13.5px">${esc(p.name)}</strong>
                <span class="muted">${esc(p.summary)}</span>
                <div class="row-flex" style="margin-top:auto;font-size:11.5px">
                  <span class="muted">Lives in: <strong>${esc(p.ux_surface)}</strong></span>
                  <span class="spacer"></span>
                  <button type="button" class="btn sm" data-go-space="${esc(p.space)}" data-fx="button">Open →</button>
                </div>
              </div>
            `;
          }).join("")}
        </div>
      </div>

      <!-- Gamer Check Receipts -->
      <div class="card">
        <div class="card-head"><h3>🎮 Gamer Check Receipts (6 Games Benchmarked)</h3><span class="tag ok">Sound muted by default · Visible flow lines</span></div>
        <div class="grid-3">
          ${DATA.rows.gamer_check.map((g) => `
            <div class="card" style="padding:10px 12px;background:var(--bg);box-shadow:none">
              <div class="row-flex"><strong>${esc(g.game)}</strong> <span class="tag">${esc(g.genre)}</span></div>
              <span class="muted">${esc(g.how_personal_derpy_uses_it)}</span>
            </div>
          `).join("")}
        </div>
      </div>
    `;
  }

  function renderAll() {
    renderTopBar();
    renderNav();
    if (state.space === "carnival") renderCarnivalDrawer();
    if (state.space === "llms") renderLlms();
    if (state.space === "workflow") renderWorkflow();
    if (state.space === "studio") renderStudio();
    if (state.space === "grow") renderGrow();
  }

  // ---- Interactive Event Delegation ----
  function bindEvents() {
    document.addEventListener("click", (e) => {
      const lookBtn = e.target.closest("[data-set-look]");
      if (lookBtn) { setLook(lookBtn.dataset.setLook); return; }

      const spaceBtn = e.target.closest("[data-go-space]");
      if (spaceBtn) { setSpace(spaceBtn.dataset.goSpace); return; }

      const stageBtn = e.target.closest("[data-set-stage]");
      if (stageBtn) { setStage(Number(stageBtn.dataset.setStage)); return; }

      const quickStage = e.target.closest("[data-stage-quick]");
      if (quickStage) { setStage(Number(quickStage.dataset.stageQuick)); return; }

      const drawerTab = e.target.closest("[data-drawer-tab]");
      if (drawerTab) {
        state.drawerTab = drawerTab.dataset.drawerTab;
        state.drawerFolded = false;
        renderCarnivalDrawer();
        renderNav();
        return;
      }

      const glyphBtn = e.target.closest("[data-glyph-tab]");
      if (glyphBtn) {
        const tab = glyphBtn.dataset.glyphTab;
        if (tab === "grow") { setSpace("grow"); return; }
        if (state.space !== "carnival") setSpace("carnival");
        if (!state.drawerFolded && state.drawerTab === tab) {
          state.drawerFolded = true;
          window.DerpyFeel && window.DerpyFeel.cue("close");
        } else {
          state.drawerTab = tab;
          state.drawerFolded = false;
          window.DerpyFeel && window.DerpyFeel.cue("open");
        }
        renderCarnivalDrawer();
        renderNav();
        return;
      }

      const talkTo = e.target.closest("[data-talk-to]");
      if (talkTo) {
        state.talkMode = "single";
        state.talkTarget = talkTo.dataset.talkTo;
        setSpace("llms");
        return;
      }

      const talkModeBtn = e.target.closest("[data-talk-mode]");
      if (talkModeBtn) {
        state.talkMode = talkModeBtn.dataset.talkMode;
        renderLlms();
        return;
      }

      if (e.target.id === "btn-toggle-local-first") {
        state.localFirstRouting = !state.localFirstRouting;
        window.DerpyFeel && window.DerpyFeel.commit(e.target, "mark");
        renderLlms();
        return;
      }

      if (e.target.id === "btn-copy-portable") {
        const txt = document.getElementById("portable-prompt-box")?.textContent || "";
        if (navigator.clipboard) navigator.clipboard.writeText(txt).catch(() => {});
        window.DerpyFeel && window.DerpyFeel.commit(e.target, "done");
        window.DerpyFeel && window.DerpyFeel.toast("Portable Workflow prompt copied—read it yourself before pasting into any chat.", "done");
        return;
      }

      const pickBlind = e.target.closest("[data-pick-blind]");
      if (pickBlind && state.blindSession) {
        const idx = Number(pickBlind.dataset.pickBlind);
        state.blindSession.entries.forEach((en, i) => { en.picked = (i === idx); });
        window.DerpyFeel && window.DerpyFeel.commit(pickBlind, "done");
        renderLlms();
        return;
      }

      if (e.target.id === "btn-reveal-blind" && state.blindSession) {
        state.blindSession.revealed = true;
        window.DerpyFeel && window.DerpyFeel.commit(e.target, "wave");
        renderLlms();
        return;
      }

      const appTask = e.target.closest("[data-approve-task]");
      if (appTask) {
        const t = state.tasks.find((x) => x.id === appTask.dataset.approveTask);
        if (t) {
          t.gate_state = "approved";
          t.status = Number(t.steps_done) >= Number(t.steps_total) ? "done" : "in_progress";
          window.DerpyFeel && window.DerpyFeel.commit(appTask, "done");
          window.DerpyFeel && window.DerpyFeel.toast(`Approved gate for ${t.id}.`, "done");
          renderAll();
        }
        return;
      }

      const p37Btn = e.target.closest("[data-verify-p37]");
      if (p37Btn) {
        const t = state.tasks.find((x) => x.id === p37Btn.dataset.verifyP37);
        if (t) {
          t.p37_repro = "verified";
          t.stop_check = "Cross-family P37 repro verified — cleared for patch";
          window.DerpyFeel && window.DerpyFeel.commit(p37Btn, "done");
          window.DerpyFeel && window.DerpyFeel.toast(`P37 cross-family reproduction logged for ${t.id}.`, "done");
          renderWorkflow();
        }
        return;
      }

      const stepBtn = e.target.closest("[data-step-task]");
      if (stepBtn) {
        const t = state.tasks.find((x) => x.id === stepBtn.dataset.stepTask);
        if (t && Number(t.steps_done) < Number(t.steps_total)) {
          t.steps_done = String(Number(t.steps_done) + 1);
          if (Number(t.steps_done) >= Number(t.steps_total) && t.gate_state === "approved") t.status = "done";
          window.DerpyFeel && window.DerpyFeel.commit(stepBtn, "mark");
          renderWorkflow();
        }
        return;
      }

      const doorOk = e.target.closest("[data-door-approve]");
      if (doorOk) {
        const d = state.littleDoor.find((x) => x.id === doorOk.dataset.doorApprove);
        if (d) {
          d.status = "approved";
          window.DerpyFeel && window.DerpyFeel.commit(doorOk, "done");
          window.DerpyFeel && window.DerpyFeel.toast(`Owner signed Little Door step ${d.id} (${d.target_path}).`, "done");
          renderAll();
        }
        return;
      }

      const doorNo = e.target.closest("[data-door-refuse]");
      if (doorNo) {
        const d = state.littleDoor.find((x) => x.id === doorNo.dataset.doorRefuse);
        if (d) {
          d.status = "refused";
          window.DerpyFeel && window.DerpyFeel.refuse(doorNo, `Little Door step ${d.id} held & refused. Agent remains isolated.`);
          renderAll();
        }
        return;
      }

      if (e.target.id === "btn-door-stop") {
        state.littleDoor.forEach((d) => { if (d.status === "waiting") d.status = "refused"; });
        window.DerpyFeel && window.DerpyFeel.refuse(e.target, "Emergency Little Door Stop engaged: all pending host steps held until reopened.");
        renderAll();
        return;
      }

      if (e.target.id === "btn-build-handover") {
        const card = document.getElementById("handover-card");
        const out = document.getElementById("handover-output");
        if (card && out) {
          card.style.display = "flex";
          const openTasks = state.tasks.filter((t) => t.status !== "done").map((t) => `- ${t.id} [${t.gate_state}] (${t.owner}): ${t.title}`).join("\n");
          out.textContent = `# DERPY.md Cold-Start Handover (${new Date().toISOString().slice(0, 16)}Z)\nStage: ${state.stage} (${activePartCount()}/27 Brain Carnival parts)\nprocess-seen: 51 | Local-First: ${state.localFirstRouting}\n\n## Active Gated Tasks\n${openTasks}\n\n## Next Action\nRead rows/*.csv first; never load unapproved columns or cross the Little Door without owner sign-off.`;
          window.DerpyFeel && window.DerpyFeel.commit(e.target, "done");
        }
        return;
      }

      if (e.target.id === "btn-copy-handover") {
        const txt = document.getElementById("handover-output")?.textContent || "";
        if (navigator.clipboard) navigator.clipboard.writeText(txt).catch(() => {});
        window.DerpyFeel && window.DerpyFeel.toast("Cold-start handover packet copied.", "done");
        return;
      }

      if (e.target.id === "btn-majordomo-sim") {
        window.DerpyFeel && window.DerpyFeel.commit(e.target, "done");
        window.DerpyFeel && window.DerpyFeel.toast("Majordomo witness PASS: Hearth duty handed to Codex and returned cleanly with signed receipt.", "done");
        return;
      }

      const ff = e.target.closest("[data-fork-filter]");
      if (ff) { state.forkFilter = ff.dataset.forkFilter; renderWorkflow(); return; }

      const lensBtn = e.target.closest("[data-studio-lens]");
      if (lensBtn) { state.activeLensId = lensBtn.dataset.studioLens; renderStudio(); return; }

      const appCol = e.target.closest("[data-approve-col]");
      if (appCol) {
        const idx = Number(appCol.dataset.approveCol);
        if (state.intakeRows[idx]) {
          state.intakeRows[idx].status = state.intakeRows[idx].status === "approved" ? "proposed" : "approved";
          window.DerpyFeel && window.DerpyFeel.commit(appCol, "done");
          renderStudio();
        }
        return;
      }

      if (e.target.id === "btn-approve-all-cols") {
        state.intakeRows.forEach((r) => { r.status = "approved"; });
        window.DerpyFeel && window.DerpyFeel.commit(e.target, "done");
        renderStudio();
        return;
      }

      if (e.target.id === "btn-load-intake") {
        state.intakeLoaded = true;
        state.activeLensId = "dropped_intake";
        window.DerpyFeel && window.DerpyFeel.commit(e.target, "wave");
        window.DerpyFeel && window.DerpyFeel.toast(`Loaded ${state.intakeRows.filter((r) => r.status === "approved").length} approved columns from ${state.intakeFileName} into Studio store (held blanks preserved).`, "done");
        renderStudio();
        return;
      }

      const togPart = e.target.closest("[data-toggle-part]");
      if (togPart) {
        const pid = togPart.dataset.togglePart;
        const pRow = DATA.rows.mind_palace.find((r) => r.id === pid);
        if (pRow) {
          state.partOverrides[pid] = !isPartActive(pRow);
          saved.partOverrides = state.partOverrides;
          saveCustom(saved);
          window.DerpyFeel && window.DerpyFeel.commit(togPart, "mark");
          renderTopBar();
          renderGrow();
        }
        return;
      }

      if (e.target.id === "btn-export-custom-csv") {
        const rows = [
          "id,name,tier,model,duty,stage",
          ...state.customAgents.map((c) => `${c.id},"${c.name}",${c.tier},"${c.model}","${c.duty}",${c.stage}`),
        ].join("\n");
        const blob = new Blob([rows], { type: "text/csv" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "personal-derpy-custom-wings.csv";
        a.click();
        URL.revokeObjectURL(url);
        window.DerpyFeel && window.DerpyFeel.toast("Exported custom wings as CSV rows.", "done");
        return;
      }
    });

    // Form submissions (Composer, Assign Task, Custom Wing Builder)
    document.addEventListener("submit", (e) => {
      if (e.target.id === "llm-composer-form") {
        e.preventDefault();
        const inp = document.getElementById("llm-prompt-input");
        const text = (inp && inp.value || "").trim();
        if (!text) return;
        inp.value = "";
        const now = new Date().toISOString().slice(11, 16) + "Z";

        if (state.talkMode === "blind") {
          const pool = [
            { familyId: "claude", familyName: "Claude", wh: "0.42", evidence: "OBS", text: `Structured row-first approach for "${text}": separate proposed vs approved state, check PR 696 guards first, and keep every rule inspectable in CSV.` },
            { familyId: "codex", familyName: "Codex", wh: "0.39", evidence: "OBS", text: `Verification-first reply to "${text}": lock down deterministic regression checks, reproduce edge cases independently (P37), and confirm fallback behavior.` },
            { familyId: "gemini", familyName: "Gemini", wh: "0.36", evidence: "INF", text: `Spatial & GPU-first take on "${text}": visualize live flow states directly on the WebGPU/WebGL2 stage while keeping controls tucked away and labels razor-sharp.` },
          ];
          // Deterministic shuffle per prompt length so blind labels aren't fixed
          const rot = text.length % 3;
          const entries = [0, 1, 2].map((i) => ({
            ...pool[(i + rot) % 3],
            alias: `Voice ${["A", "B", "C"][i]}`,
            picked: false,
          }));
          state.blindSession = { prompt: text, entries, revealed: false };
          state.messages.push({ id: "M-" + Date.now(), ts: now, from_id: "you", to_id: "blind-panel", channel: "talk", evidence_tag: "told", stage: "1", text: `[Blind 3-Family Panel] ${text}`, decision_link: "" });
          window.DerpyFeel && window.DerpyFeel.cue("wave");
          renderLlms();
          return;
        }

        const recipient = state.talkMode === "single"
          ? state.talkTarget
          : (state.localFirstRouting ? "hearth" : "gemini");
        const agent = allAgents().find((a) => a.id === recipient) || allAgents()[1];
        state.messages.push({ id: "M-" + Date.now(), ts: now, from_id: "you", to_id: agent.id, channel: "talk", evidence_tag: "told", stage: "1", text, decision_link: "" });
        state.messages.push({
          id: "M-" + (Date.now() + 1),
          ts: now,
          from_id: agent.id,
          to_id: "you",
          channel: "talk",
          evidence_tag: "observed",
          stage: "1",
          text: `[${agent.model}] Received “${text}”. Routed ${agent.tier === "local_home" ? "locally (0 cloud Wh)" : "via cloud gap-filler"}—checked rows and logged under process-seen 51.`,
          decision_link: "",
        });
        window.DerpyFeel && window.DerpyFeel.cue("done");
        renderLlms();
        return;
      }

      if (e.target.id === "new-task-form") {
        e.preventDefault();
        const title = document.getElementById("nt-title")?.value.trim();
        const owner = document.getElementById("nt-owner")?.value || "hearth";
        const p37 = document.getElementById("nt-p37")?.checked;
        if (!title) return;
        const id = "T-" + (109 + state.tasks.length);
        state.tasks.unshift({
          id, title, owner,
          reviewer_family: owner === "gemini" ? "codex" : "gemini",
          stage: String(state.stage),
          status: "proposed",
          gate_state: owner === "you" ? "needs_human" : "proposed",
          p37_repro: p37 ? "required" : "n/a",
          evidence_tag: "told",
          steps_done: "0",
          steps_total: "3",
          stop_check: p37 ? "Awaiting cross-family P37 repro" : "Awaiting human gate approval",
          fork_ref: "",
          derpish_rule: `when ${id} assigned to ${owner} -> keep proposed until human approves`,
          summary: `Assigned from Personal Derpy Workflow desk to ${owner}.`,
        });
        window.DerpyFeel && window.DerpyFeel.toast(`Assigned ${id} to ${owner}.`, "done");
        renderAll();
        return;
      }

      if (e.target.id === "custom-wing-form") {
        e.preventDefault();
        const name = document.getElementById("cw-name")?.value.trim();
        const model = document.getElementById("cw-model")?.value.trim();
        const tier = document.getElementById("cw-tier")?.value || "local_home";
        const duty = document.getElementById("cw-duty")?.value.trim();
        if (!name || !model) return;
        const idx = state.customAgents.length;
        const newNode = {
          id: "custom_" + Date.now(),
          name,
          family: "custom",
          tier,
          stage: String(state.stage),
          status: "active",
          box: "box:derpy",
          model,
          process_seen: "51",
          tokens_today: "18400",
          tasks_done: "1",
          energy_wh: tier === "local_home" ? "2.4" : "9.5",
          co2_g: tier === "local_home" ? "0.4" : "2.7",
          water_ml: tier === "local_home" ? "2" : "15",
          carry_score: "92",
          trial_score: "86",
          ring: String(Math.min(4, state.stage)),
          angle_deg: String((95 + idx * 42) % 360),
          color_atelier: "#0e7c86",
          color_carnival: "#38f2ff",
          duty: duty || "Custom User Wing",
          voice_line: `Custom wing ${name} online and synced with your rows.`,
          bio: `User-added ${tier.replace("_", " ")} (${model}) created directly inside Personal Derpy.`,
        };
        state.customAgents.push(newNode);
        saved.customAgents = state.customAgents;
        saveCustom(saved);
        if (stageEngine) stageEngine.setData(allAgents(), state.stage, state.look);
        window.DerpyFeel && window.DerpyFeel.toast(`Added "${name}" to your Brain Carnival & GPU Stage!`, "done");
        renderAll();
      }
    });

    // Inputs & Checkboxes
    document.addEventListener("input", (e) => {
      if (e.target.id === "atlas-search") {
        state.atlasSearch = e.target.value;
        renderGrow();
        const el = document.getElementById("atlas-search");
        if (el) { el.focus(); el.setSelectionRange(el.value.length, el.value.length); }
      }
      if (e.target.dataset.intakeMeaning !== undefined) {
        const idx = Number(e.target.dataset.intakeMeaning);
        if (state.intakeRows[idx]) state.intakeRows[idx].proposed_meaning = e.target.value;
      }
    });

    document.addEventListener("change", (e) => {
      if (e.target.id === "talk-target-sel") { state.talkTarget = e.target.value; return; }
      if (e.target.id === "chk-autoupdate") {
        state.consentAutoUpdate = e.target.checked;
        window.DerpyFeel && window.DerpyFeel.toast(`Auto-update set to ${state.consentAutoUpdate ? "ON (opt-in saved)" : "OFF"}.`, "info");
        return;
      }
      if (e.target.id === "chk-wakeclis") {
        state.consentWakeClis = e.target.checked;
        window.DerpyFeel && window.DerpyFeel.toast(`Wake agent CLIs set to ${state.consentWakeClis ? "ON (opt-in saved)" : "OFF"}.`, "info");
        return;
      }
      if (e.target.id === "csv-drop-input" && e.target.files && e.target.files[0]) {
        const f = e.target.files[0];
        const reader = new FileReader();
        reader.onload = () => {
          const lines = String(reader.result || "").split(/\r?\n/).filter((l) => l.trim());
          if (lines.length < 1) return;
          const headers = lines[0].split(",").map((h) => h.trim().replace(/^"|"$/g, ""));
          const sampleRows = lines.slice(1, 20).map((l) => l.split(","));
          state.intakeFileName = f.name;
          state.intakeLoaded = false;
          state.intakeRows = headers.slice(0, 12).map((col, idx) => {
            const vals = sampleRows.map((r) => (r[idx] || "").trim());
            const blanks = vals.filter((v) => !v).length;
            const allNum = vals.filter(Boolean).length > 0 && vals.filter(Boolean).every((v) => !isNaN(Number(v)));
            return {
              column_name: col || `col_${idx + 1}`,
              inferred_type: allNum ? "number" : "text",
              proposed_meaning: `Proposed meaning for ${col}`,
              sample_values: vals.filter(Boolean).slice(0, 3).join(", "),
              blank_ok: "false",
              held_count: String(blanks),
              status: "proposed",
            };
          });
          window.DerpyFeel && window.DerpyFeel.toast(`Planned ${state.intakeRows.length} columns from ${f.name} — approve meanings before loading.`, "done");
          renderStudio();
        };
        reader.readAsText(f);
      }
    });

    // Top bar & chrome buttons
    document.getElementById("rail-toggle")?.addEventListener("click", () => {
      state.railCollapsed = !state.railCollapsed;
      document.getElementById("left-rail")?.classList.toggle("is-collapsed", state.railCollapsed);
      setTimeout(() => stageEngine && stageEngine.resize(), 220);
    });
    document.getElementById("drawer-fold")?.addEventListener("click", () => {
      state.drawerFolded = true;
      window.DerpyFeel && window.DerpyFeel.cue("close");
      renderCarnivalDrawer();
      renderNav();
      if (stageEngine) stageEngine.setData(allAgents(), state.stage, state.look, 0);
    });
    document.getElementById("drawer-reopen")?.addEventListener("click", () => {
      state.drawerFolded = false;
      window.DerpyFeel && window.DerpyFeel.cue("open");
      renderCarnivalDrawer();
      renderNav();
      if (stageEngine) stageEngine.setData(allAgents(), state.stage, state.look, 352);
    });

    document.getElementById("top-grow-pill")?.addEventListener("click", () => setSpace("grow"));
    document.getElementById("top-green-pill")?.addEventListener("click", () => setSpace("llms"));
    document.getElementById("top-gates-pill")?.addEventListener("click", () => setSpace("workflow"));
    document.getElementById("top-gpu-pill")?.addEventListener("click", async () => {
      const next = !window.DerpyFeel.noGpu;
      window.DerpyFeel.setNoGpu(next);
      if (stageEngine) await stageEngine.init(next);
      renderAll();
    });
    document.getElementById("btn-calm")?.addEventListener("click", () => {
      window.DerpyFeel.setCalm(!window.DerpyFeel.calm);
      renderTopBar();
      if (stageEngine) stageEngine.renderOnceOrLoop();
    });
    document.getElementById("btn-sound")?.addEventListener("click", () => {
      window.DerpyFeel.setSound(!window.DerpyFeel.soundOn);
      renderTopBar();
    });
    document.getElementById("btn-solid")?.addEventListener("click", () => {
      window.DerpyFeel.setSolidPanels(!window.DerpyFeel.solidPanels);
      renderTopBar();
    });

    // Keyboard shortcuts 1-5 and Escape
    document.addEventListener("keydown", (e) => {
      if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
      if (e.key === "Escape" && !state.drawerFolded && state.space === "carnival") {
        state.drawerFolded = true;
        renderCarnivalDrawer();
        renderNav();
        return;
      }
      const sp = DATA.rows.spaces.find((s) => s.shortcut === e.key);
      if (sp) setSpace(sp.space_id);
    });

    window.addEventListener("resize", () => {
      if (stageEngine) stageEngine.resize();
      if (state.space === "llms") renderLlms();
      if (state.space === "studio") renderStudio();
    });
    document.addEventListener("visibilitychange", () => {
      if (stageEngine) stageEngine.renderOnceOrLoop();
    });
    window.addEventListener("derpy:feelchange", () => {
      renderTopBar();
      if (stageEngine) stageEngine.renderOnceOrLoop();
    });
  }

  // ---- Boot ----
  async function boot() {
    window.DerpyFeel.init();
    document.body.dataset.look = state.look;
    bindEvents();
    renderAll();

    const cv = document.getElementById("carnival-canvas");
    const lbls = document.getElementById("stage-labels");
    stageEngine = new window.BrainCarnivalStage(cv, lbls, {
      onSelect: (nd) => {
        state.selectedNodeId = nd.id;
        state.drawerTab = "node";
        state.drawerFolded = false;
        renderCarnivalDrawer();
        renderNav();
      },
      onTelemetry: (t) => {
        state.gpuTelemetry = t;
        renderTopBar();
        renderCarnivalDrawer();
      },
    });
    stageEngine.setData(allAgents(), state.stage, state.look);
    await stageEngine.init(window.DerpyFeel.noGpu);
    stageEngine.reportTelemetry();
    probeDerpyHome();

    // Expose clean test hook for Playwright verification
    window.__PERSONAL_DERPY__ = {
      state,
      setLook,
      setSpace,
      setStage,
      getTelemetry: () => state.gpuTelemetry,
      getEngine: () => stageEngine,
      activePartCount,
    };
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
