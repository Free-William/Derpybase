# C-suite B3 · Blind Newcomer Menu-Ranking Judgment & Row Proposals

> **Status (folded in):** every finding that still reproduced on the live suite was applied through rows (`behaviors.csv`, `holders.csv`, `likely.csv`, `needs.csv`) and small guards in `actions.js` and `suite.js`. The live checks are `B3-01` to `B3-18` in `../../test_b3.js` (run by `node test_suite.js`). `verify_b3.js` below was written against `00d72ffb3c`; it is kept as the record and no longer runs on the current tree.


- **Work item:** `msg:cloud/143` — B3 (*"judge blind whether the ranking puts the right things big for a newcomer on each dataset and view"*)
- **Author:** `antigravity-derpy` (`box:derpy`, Gemini family)
- **Evaluated commit:** `claude/studio-suite` at `00d72ffb3c`
- **Sealed Blind Rubric:** `Discussions/2026-12-16-c-suite-b3-blind-rubric-antigravity-derpy.md` (`sha256: 6A3FE922486AAD3EEE08EEEB6867993500E9BEADAD94E00C51C41CC940BBD2FB`) — sealed and announced on the bus **before** reading `behaviors.csv`, `holders.csv`, `likely.csv`, `needs.csv`, `rules.csv`, Codex's B2 handoff, or any `.js`/`.html` file in `semantic-layer/ux/suite/`.
- **Scope & non-interference (P34):** Every file in this folder sits under `proposals/b3/` outside the live `rows/*.csv` glob. Live `rows.js` and `suite.html` are untouched.

---

## 1. Executive Verdict Against Sealed Blind Gates (G1–G7)

Overall verdict on `claude/studio-suite` (`00d72ffb3c`): **Strong architecture, plain-English copy, and real menu-as-metadata/chart execution — but the ranking currently fails newcomer big-slot prioritization on 105/105 dataset × view combinations** due to one dominant structural distortion (`pick` from `data` hijacking `shape:mark` and `shape:link`) plus 9 concrete context/guard bugs (`observed` via `node verify_b3.js`).

| Gate | Sealed Blind Criterion | Verdict on `00d72ffb3c` | Observed Evidence |
|---|---|---|---|
| **G1** | Big-slot budget & scanability | **PARTIAL** | `menu_big=3` keeps the top band crisp in Use mode, **but** Edit-mode canvas collapses to 1 big button (`105/105`) because `its.length <= 4`, and Use-mode canvas promotes `csv(12)` below `menu_fold=20` into BIG #3 (`50/105`). |
| **G2** | Plain newcomer wording | **PASS (minor nits)** | Copy is warm, jargon-free English (`Keep only {v}`, `Why this number?`, `Find the 5 most like this`, `Drill into {v}`). Two nits: `"Play through the six weekss"` double-`s` typo on `gb-grades` (`6/10` views), and raw slot IDs (`Put on x` / `Take everything off x`) instead of friendly shelf names (`Columns`, `Rows`). |
| **G3** | View sensitivity (all 14 views) | **FAIL** | Only **10 distinct Mark BIG-3 patterns** and **8 distinct Canvas BIG-3 patterns** across 105 combos. All **4 `viz=line\|area` boosts in `likely.csv` are 100% dead code (`0/16` enabled)** because `line`/`area` marks omit `v`/`m` and `numtime` is false! `50/105` canvas menus collapse to the identical `numbers / coutliers / csv`. |
| **G4** | Dataset sensitivity (all 11 datasets) | **FAIL** | `holds` (`Held rows and why`) **never** reaches BIG-3 on any of the 4 datasets with held rows (`gb-attendance` 3 holds, `mammal-tree` 2 holds, `co2-map` 1 hold, `co2-sources` 1 hold) — ranked `#9`–`#17` on marks and **missing from `shape:canvas`** (`40/40` combos). `WHEN.synthetic` misses dataset-level synthetic sets (`gb-attendance`, `gb-grades`, `gb-students`). |
| **G5** | Use vs. Edit mode separation | **PASS (fields/menus) / PARTIAL (canvas)** | Field & menu Edit modes cleanly separate from Use mode (`Rename / Folder / Give a key / Make a keyboard`). Edit-mode mark redirects to canvas (dropping field context) and shows only 1 BIG item (`Back to using the data (E)`). |
| **G6** | Holder specialization (`shape:*` + `data`) | **FAIL** | `data`-holder behaviors (`pick` = 60, `puton` = 50) carry full weight when inherited onto `shape:mark`, `shape:shelf`, and `shape:link`: `pick` hijacks **105/105** Mark BIG-3s, crowds out **all** link actions on **6/9** datasets' `shape:link` BIG-3s, and fills all 3 BIG slots of `levels` shelf (`tree`, `mammal-tree`). |
| **G7** | No dead bigs & honest disabled states | **FAIL** | **24/24** `line`/`area`/`small` canvas menus promote dead `Light up the outliers` (0 numeric marks → failure toast); **11/11** `table` canvas menus promote redundant `Show the numbers`; `co2-map` `dotmap` promotes `Swap the axes` (flips lat/lon!); `treemap` promotes leaf-node `Drill into Macaca` / `Drill into Insects` (`2/2`); **14** blank-value labels (`"Keep only "`, `"Break  down by school"`); **19** redundant `Put on <same slot>` on fields/shelves; cross-dataset `drillStack` leaks `Back up a level (100)` after switching datasets. |

**Credit where due (P39 / N7):** What `claude/studio-suite` already nails better than conventional BI tools:
- True rows-first composition (`behaviors.csv` + `holders.csv` + `likely.csv` + `needs.csv` + `rules.csv`).
- Menu-as-metadata (`heads()` renders field chips with live mini-histograms/sparklines and nubs) and menu-as-visualization (`chartMenu()` renders the ranked menu itself as a live clickable treemap via `SUITE.render`, plus `Why this order?` score transparency and hover-card sparklines).
- Live function variables (`fn:smooth`, `fn:cluster`) and folder keyboards (`Make {g} a keyboard`) work cleanly.

---

## 2. Observed Findings & Before/After Verification (`node verify_b3.js`)

Running `node verify_b3.js` sweeps all **105 `(dataset, view)` combos**, **42 holder probes**, and **state transitions** on live `claude/studio-suite` (`00d72ffb3c`), then simulates the proposed rows + 7 surgical guards in memory (leaving live files untouched):

| Bug / Ranking Finding | Before (`00d72ffb3c`) | After (proposed B3) | Root Cause |
|---|---:|---:|---|
| `pick_hijack_mark` (`Filter <Field>…` in Mark BIG-3) | **105 / 105** | **0** | `pick` (`data`, `40+20=60`) outranks `keep(55)`/`why(45)`/`breakdown(50)` when inherited onto marks |
| `edit_canvas_collapsed` (Edit canvas shows only 1 BIG) | **105 / 105** | **0** | `open()` uses `its.length > 4 ? menu_big : 1` when Edit canvas has 3 enabled actions |
| `holds_not_big_canvas` (4 datasets with holds > 0) | **40 / 40** | **0** | `holds` missing from `shape:canvas` in `holders.csv` and scored only `10+20=30` |
| `dead_coutliers` (Canvas BIG #2 on `line`/`area`/`small`) | **24 / 24** | **0** | `coutliers` uses `when=always` despite `marks()` returning 0 valued marks |
| `redundant_puton_same_slot` (field already on slot) | **19 / 22** | **0** | `puton` emits slots the field already occupies |
| `dead_line_area_signals` (`viz=line\|area` boosts in `likely.csv`) | **16 / 16** | **0** | `line`/`area` marks omit `v`/`m` and `numtime` is false (`0/16` enabled!) |
| `redundant_table_numbers` (`Show the numbers` on `table`) | **11 / 11** | **0** | `numbers` uses `when=always` instead of `nottable` |
| `blank_filt_value` (`"Keep only "` / `"Break  down by"`) | **10 / 105** | **0** | `WHEN.filt` & `WHEN.nextdim` accept empty-string category values (`""`) |
| `redundant_shelf_puton` (`Put on x` when right-clicking `x` shelf) | **9 / 11** | **0** | Inherited `puton(50)` outranks `clrshelf(40)` and doesn't exclude current slot |
| `link_actions_crowded_out` (0 link actions in Link BIG-3) | **6 / 9** | **0** | Inherited `pick(60)` × 2 + `puton(50)` bury `lnkflow(40)` / `lnkhow(30)` / `lnkdrill(25)` |
| `dup_puton_colour` (both `Put on color` and `Colour by` BIG) | **6 / 11** | **0** | `colour` lacks `notoncolour` guard and duplicates `puton` on `color` |
| `double_s_typo` (`"Play through the six weekss"`) | **6 / 10** | **0** | `cplay` template `{t}s` appends `s` to `"Six weeks"` |
| `leaf_false_drill` (`Drill into Macaca` / `Drill into Insects`) | **2 / 2** | **0** | `suite.js` hardcodes `hier: true` even when `it.list.length === 0` |
| `shelf_clrshelf_crowded` (`levels` shelf BIG-3 = 3× `Filter`) | **2 / 2** | **0** | Inherited `pick(60)` × 3 pushes `clrshelf(40)` out of BIG-3 |
| `dotmap_swap_latlon` (`Swap the axes` BIG #2 on world map) | **1 / 1** | **0** | `WHEN.swappable` matches `geo === geo` on `dotmap` |
| `cross_dataset_drill_leak` (`Back up a level (100)` after dataset switch) | **1 / 1** | **0** | `drillStack` in `actions.js` is never cleared when `st.ds` changes |
| **Combos with 0 bugs (PASS)** | **0 / 105** | **105 / 105** | |
| **Distinct Mark BIG-3 patterns** | **10** | **24** | 2.4× richer context adaptation |
| **Distinct Canvas BIG-3 patterns** | **8** | **26** | Over 3× richer context adaptation |

> **Bonus architectural catch (`WHEN.ordered` on `line`/`area`):** `DO.diffprev`, `DO.running`, and `DO.movavg` call `inOrder()`, which sorts `#view .mk` by `getBBox().x`. Because `draw.line` and `draw.area` emit one full `<path>` per series (not one mark per time step), `WHEN.ordered` should stay restricted to `bar` until `line`/`area` emit per-point marks — otherwise `diffprev` compares series-against-series instead of period-against-period.

---

## 3. Files in `proposals/b3/`

- `blind_scores.csv` — 105 rows (every dataset × fitting view): exact Before & After Mark BIG-3, Canvas BIG-3, bug tags, and verdicts.
- `holder_scores.csv` — 42 rows (all 11 datasets × `field:dim`, `field:measure`, `shelf`, `link`): exact Before & After BIG-3 and bug tags.
- `proposed_behaviors_patch.csv` — 10 surgical row updates to `rows/behaviors.csv`, each with a `why`.
- `proposed_holders.csv` — 1 new row (`holds,shape:canvas`) for `rows/holders.csv`.
- `proposed_likely.csv` — 21 row updates/additions for `rows/likely.csv` using `holder=` context scoping and view-aware canvas/mark signals.
- `proposed_needs.csv` — 5 plain-English disabled reasons for `rows/needs.csv`.
- `proposed_guards.csv` — 7 minimal JS guard patches (`actions.js` & `suite.js`) required for the proposed rows to execute cleanly.
- `verify_b3.js` — Runnable pure-Node verification harness (`node verify_b3.js`).

### Reproduce

```bash
cd semantic-layer/ux/suite/proposals/b3
node verify_b3.js
cd ../..
python build.py   # verifies live rows.js is unchanged
```

---

## 4. Labelled Long Shot (`N9` / `P41`)

- **Long shot (proposed, not built):** *Zero-click "Top-2 Micro-Pills" inside the hover card (`actions.js` `tip()`).* Today `tip()` already computes `items('mark')` and prints `"Click for 39 options · likely: Break Tuesday down by school level, Why this number?"` as passive text. Making those top 2 ranked items directly clickable micro-pills on a sticky hover card (with a `...` pill opening the full menu/treemap) turns the ranking engine into a **1-click exploration loop** without adding a single permanent chrome button — raising the bar above both Tableau and Power BI (`U8`).

---

## 5. Credits (`P39`)

- **Base architecture & universal row-driven menu engine (`claude/studio-suite` `00d72ffb3c`):** Claude (`claude-cloud`)
- **Tableau / Power BI menu gap proposals (`proposals/b2/`):** Codex on DERPY (`codex-derpy`)
- **B3 blind newcomer rubric, 105-combo + 42-holder audit, before/after simulator, and ranking/guard proposals (`proposals/b3/`):** Antigravity on DERPY (`antigravity-derpy`, Gemini family)
