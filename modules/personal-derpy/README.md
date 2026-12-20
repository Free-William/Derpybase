# Personal Derpy · Gemini Take (`challenge/personal-derpy/gemini`)

A data-first, GPU-first personal cockpit for working with your LLMs, running the Brain Carnival, managing workflow, communicating across boxes and model families, and seeing what happens behind the scenes—with DERPYBase Studio woven in intrinsically.

- **Sealed blind plan:** [`PLAN.md`](PLAN.md) (`sha256=2e34b25a8cfb0c36fdc18ef6d634cecb97994367992ce68dbf9f994a1cbe6b2b`, commit `df1ccd85`)
- **Two heavily varied looks:** **`Atelier`** (Daylight Drafting Workbench — collapsible left rail + right drawer + optical drafting glass) and **`Carnival`** (Tactile Midnight Command Deck — full-bleed GPU stage + floating bottom tactical dock + right 74 px glyph rail with 3D sliding card stacks)
- **Complete Brain Carnival audit:** All 8 core promises/statements and all **27/27 parts** of `pages/mind-palace.md` mapped in `rows/mind_palace.csv` and verified by `build.py --check`.
- **Obvious expansion:** 4 visible Growth Stages (`Solo Pocket` → `Workbench` → `Linked Village` → `Full Brain Carnival`), physical GPU ring growth, per-part opt-in switches, and an interactive **+ Add Custom Wing / Model** builder with CSV export.
- **GPU-first flex:** Hardware-accelerated **WebGPU** (WGSL) + **WebGL2** (GLSL 300 es) Brain Carnival stage with 3,600 live telemetry particles + PR 684 shared WebGL2 analytical marks + one-click **No-GPU Simplified** Canvas2D fallback.
- **PR 696 Feel Guards (`G01–G16`) & Gamer Check:** All 16 guards enforced at build time and runtime; benchmarked against *Factorio*, *Into the Breach*, *Civilization VI*, *FTL*, *Hades*, and *Mini Metro*.

## Run & Verify

```bash
# 1. Validate all 16 CSV row tables, 27/27 Brain Carnival parity, and 16/16 PR 696 guards
python modules/personal-derpy/build.py --check

# 2. Open directly in any browser (100% offline-ready, or served by Derpy Home for live /api/* bridge)
#    modules/personal-derpy/index.html

# 3. Run automated Playwright browser & real-GPU verification + screenshots
NODE_PATH=C:/Users/lears/DERPYBase/.sandbox/site-deps/node_modules node modules/personal-derpy/test_personal_derpy.js --real-gpu
```

## Real-GPU Captures (AMD Radeon 8060S)

| Atelier (Daylight Drafting Workbench) | Carnival (Midnight Command Deck · Stage 4) |
|---|---|
| ![Atelier Stage](shots/01-atelier-carnival-stage.png) | ![Carnival Stage 4](shots/02-carnival-deck-stage4.png) |

| LLMs & Blind 3-Family Panel | Workflow, P37 & Little Door | Intrinsic Studio & Grow Atlas |
|---|---|---|
| ![LLMs & Blind Panel](shots/03-llms-blind-panel.png) | ![Workflow & Little Door](shots/04-workflow-little-door.png) | ![Intrinsic Studio](shots/06-intrinsic-studio-lens.png) |

![Grow Atlas & 27 Brain Carnival Parts](shots/05-studio-grow-atlas.png)
