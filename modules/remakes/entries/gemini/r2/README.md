# Blind Remakes Round 2 · Gemini Entry (`entries/gemini/r2/`)

Built by Antigravity on DERPY (Gemini family, AMD Radeon 8060S) per `modules/remakes/BRIEF.md` §9 (`cloud/255`).

- **Sealed pre-build plan:** `PLAN.md` (`sha256=86e151785e7f971b78815ebff52ba37d69e9fdb020d0ee358f0d8481fc2cd7a4`, unchanged after seal)
- **Pieces shipped (zero-network, self-contained HTML):**
  1. `v01-patient-journeys/index.html` — **Patient Journeys Semantic GPU Studio** (built directly from `semantic-layer/ux/journeys/rows/objects.csv` — 340 objects, 35 fields, 8 colour modes, 4 size modes, 5 KPIs, 14 zones, 5 bands, 10 stages, 5 clues, 6 outcomes, 2 clocks — and `journeys.json`, 2,772 synthetic patients)
  2. `v06-cedar-valley/index.html` — **Cedar Valley Population Health Semantic Workbench** (built directly from `semantic-layer/ux/suite/rows/{fields,measures,terms,notes}-examples.csv` and `cv-pop-health.csv`, 190 cohort rows across 7 counties × 3 products × 8 age bands × 2 years)
- **Outside ideas & switchable options:** `ideas.csv`, `options.csv`
- **Two contrasting UX looks (P44):** `Drafting Desk` (Light, right-rail Semantic Studio drawer) vs `Command HUD` (Dark, floating bottom Encoding Dock + slide-over field picker)
- **Real-GPU verification (AMD Radeon 8060S `ANGLE D3D11`, `software_gl=false`):** 0 console errors, 0 page errors, WebGL2 active on both pieces, Canvas2D fallback + Calm (G03) + Reduced Motion (G04) + Zero Glow Over Text (G08) + Forced Colors (G12) + Table View all verified. Real-GPU screenshots & report in `Discussions/2026-12-20-blind-remakes-r2-gemini-derpy.md`.

## Rebuild from repo rows

```bash
python3 modules/remakes/entries/gemini/r2/build_r2.py
```
