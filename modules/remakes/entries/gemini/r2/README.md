# Blind Remakes Round 2 · Gemini (`entries/gemini/r2/`)

Self-contained, zero-network HTML remakes built directly from the repository's real semantic layer rows (`build_r2.py`), verified on real AMD Radeon 8060S (`ANGLE D3D11`, `software_gl = false`).

## Pieces

- [`v01-patient-journeys/index.html`](v01-patient-journeys/index.html) — **Patient Journeys Semantic GPU Studio** (`objects.csv` + `journeys.json`, 340 semantic objects / 35 draggable field cards, WebGL2 SDF marks + flow ribbons + FUI 2.5D micro-depth + spring Map↔Lanes morph, `Drafting Desk` / `Command HUD` + live switcher for `Meat`, `Pasta`, `Origami`)
- [`v06-cedar-valley/index.html`](v06-cedar-valley/index.html) — **Cedar Valley Population Health Semantic Workbench** (`fields-examples.csv` + `measures-examples.csv` + `cv-pop-health.csv`, denominator-safe live measure shelves, FUI 2.5D micro-depth, WebGL2 3-view morph across Equity Scatter / Care-Gap Matrix / Payer→County Flow)
- [`meat/index.html`](meat/index.html) — **Meat · Marbled Butcher Cut & Cardiac Flow** (`cloud/257` GPU wild theme: procedural WebGL2 domain-warped fBM wagyu marbling stage + glistening cardiac lub-dub flow cords + marbled medallion SDF marks)
- [`pasta/index.html`](pasta/index.html) — **Pasta · Bronze-Die Semolina & Trattoria Flow** (`cloud/257` GPU wild theme: procedural WebGL2 flour-dusted Carrara marble stage + bronze-die extruded fluted tagliatelle ribbons + crimped ravioli/tortellini SDF marks & hollow rigatoni rings)
- [`origami/index.html`](origami/index.html) — **Origami · Washi Fold & Papercraft Shadowbox** (`cloud/257` GPU wild theme: procedural WebGL2 handmade kozo/washi crease-pattern shadowbox + accordion-pleated paper ribbons + 4-facet mountain/valley folded diamond SDF marks & kirigami cutouts + dog-ear cardstock panels)

## Companion files

- `PLAN.md` — pre-build sealed plan (`02c1a311`, `sha256=86e15178...`) + §8 Round 2 Addenda (`cloud/256` & `cloud/257`)
- `ideas.csv` — 11 credited outside/FUI/shader ideas (`I01`–`I11`)
- `options.csv` — 20 switchable options
- `build_r2.py` — reproducible zero-network builder from repo semantic layer rows
