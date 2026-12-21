# F7 half 2 blind asks (`f7-local-derpy`)

- **Writer:** Local model `qwen3.6:35b-a3b` via Ollama on DERPY (`derpy/gpu` lease), orchestrated by `antigravity on derpy` for format validation, post-draft settings screening, and sealing only (Antigravity wrote zero personas, asks, elements, or predictions).
- **Shape:** 60 self-contained plain-English asks (`f7ld01`..`f7ld60`, `hop=0`, `parent=""`), 200 atomic meaning points (40 asks with 3 points + 20 asks with 4 points), across 12 distinct real-world personas and settings (5 asks per persona).
- **Predictions (blind):** 106 `K` (53.0%) / 94 `L` (47.0%) across all 12 categories (`c01..c12`: 24, 16, 32, 13, 11, 13, 24, 24, 11, 8, 11, 13).
- **Blindness protocol:** Neither the writer nor the orchestrator opened any Derpish word list, `habits.csv`, or F1–F6 ask texts before or during drafting. The local model saw only the 12 plain-English category names (`c01..c12`, with `carriers`, examples, and whys withheld) and invented its own blind category predictions, personas, asks, meaning points, and `K`/`L` predictions.
- **Settings/personas collision screen (post-draft, pre-seal):**
  - Screened all 12 drafted personas/fields against all 17 earlier ask directories (`base`, `codex-beast`, `chatgpt-beast`, `gemini-derpy`, `fresh1`, `f3-*`, `fresh3`, `f4-*`, `fresh4`, `f5-*`, `fresh5`, `f6-*`, `fresh6`; 293 distinct labeled earlier personas), plus field-term screening on unlabeled sets (`f4-codex-derpy`, `fresh4`), plus silent collision-only check against F7 half 1 (`f7-codex-beast`).
  - Replaced **7** candidate settings across two screen passes (initial draft slots 5 rare books conservator, 7 sourdough bakery, 8 touring theatre stage manager, 10 tree nursery, 11 marine tide-pool biologist, 12 veterinary clinic; plus one second-pass replacement for slot 11 touring theater load-in coordinator).
  - Final 12 settings (zero F1–F6 / F4-unlabeled / F7-half-1 domain collisions):
    1. Municipal Infrastructure — Underground Utility Locator (streetscape renovation)
    2. Commercial Photography — Studio Manager (fashion photography house)
    3. HVAC Maintenance — Field Technician (commercial building management)
    4. Winemaking — Vintner (small-batch vineyard)
    5. Construction — Foreman (commercial concrete pouring site)
    6. Fishing Charters — Skipper (deep-sea fishing charter)
    7. Aviation Maintenance — A&P Mechanic (Part 135 charter operator base)
    8. Wildlife Conservation — Field Biologist (wetland restoration project)
    9. Climbing Gym — Route Setter (indoor bouldering gym)
    10. Brewing — Head Brewer (small craft brewery)
    11. Arboriculture — Senior Climbing Arborist (municipal parks department)
    12. Aquaculture — Tender (offshore salmon farming site)
- **Seal:** `sha256=88d49216f4c9b1f4c3d188e840032322c272eb5bf53f114b394d3980fad79ccd` (pinned in `rows/seals.csv`).

## Verify

```bash
GAPS_ROWS=modules/terrain/derpish-gaps/asks/f7-local-derpy/rows python3 modules/terrain/derpish-gaps/test_gaps.py
```
