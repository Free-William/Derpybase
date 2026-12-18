# P51 Usability Groundwork & Exploratory Trees (`B41`)

Data-first groundwork for team rule **P51** (use proven usability principles enthusiastically, and say where we bend them), built on the same append-only seal and lookahead-tree pattern as `modules/terrain/`.

## Files (all rows first, small code last)

| File | What a row is |
|---|---|
| `principles.csv` | **48 proven usability principles** (`id,family,principle,source,what it says,how to check it,typical bends,maps_to`) covering Nielsen's 10 heuristics (`N01`–`N10`), Fitts's law & steering (`F01`–`F05`), Hick-Hyman law & chunking (`HK01`–`HK05`), Gestalt grouping (`G01`–`G07`), WCAG 2.2 Level AA (`W01`–`W10`), Plain Language (`PL01`–`PL05`), and Form Design (`FM01`–`FM06`), cross-linked to `testing/usability/heuristics.csv` and `semantic-layer/ux/feel/`. |
| `trees_nodes.csv` | **25 terrain-compatible exploratory tree nodes** across 3 existing Studio Suite screens (`suite-workspace`, `suite-filter-formula`, `suite-source-owndata`), spanning depth 0 (shipped baseline), depth 1 (conventional, principle-first, and deliberate-bend `cross`/`leap` branches), and depth 2 lookahead follow-ups. |
| `decisions.csv` | **60 P51 `follows\|bends` decision rows** (`node,screen,piece,principle,follows\|bends,why`) auditing every baseline piece and candidate branch for a third-family judge. |
| `checks.csv` | **10 declarative checks** (`T1`–`T5` terrain invariants + `U1`–`U5` P51 catalogue/decision/seal checks). |
| `seals.csv` | Append-only SHA-256 pre-test seals (`S01` sealed before running any live browser probe). |
| `walks.csv` & `finds.csv` | Live headless Chrome CDP measurements (`probe_suite_usability.js` → `probe_results.json`) against the sealed predictions, marking unexpected discoveries as `late=1`. |
| `usability_trees.py` | Pure-stdlib validator (`check`), sealer (`seal`), 10/10 deliberate-break self-tester (`--self-test`), and interactive HTML viewer builder (`build` → `usability_trees.html`). |

## Commands

```bash
python testing/usability/groundwork/usability_trees.py check
python testing/usability/groundwork/usability_trees.py --self-test
python testing/usability/groundwork/usability_trees.py build
node   testing/usability/groundwork/probe_suite_usability.js
```

## Raising the bar & Gamer Check

- **Set the low bar higher:** Tableau and Power BI treat accessibility/usability as an opaque manual checklist (and force 3–4 step import wizards on local CSVs). Here, proven principles, deliberate bends, and pre-test falsifiable predictions live as versioned, SHA-sealed, machine-validated rows paired with a zero-dependency headless Chrome probe—and our expected winner on `suite-source-owndata` (`S2`) preserves Studio's 1-drop instant-chart speed while adding non-blocking column-inference checks.
- **Go beyond the conventional concept:** Every tree includes at least one deliberate-bend (`cross`/`leap`) branch (`W3` Game-HUD radial + hotbar, `W4` Command-first hidden shelves, `F3` Non-modal live canvas-linked drawer, `S3` Living Row-Count X-Ray subway/circuit map) kept as data whether or not it wins.
- **Gamer check (games checked against):** *Factorio* (hotbar inventory at 300+ items, flow lines on belt/pipe placement), *Diablo IV* / *Path of Exile* (searchable/filtered dense inventories with pinned favourites), *Hades* (equidistant radial/boon choices with crisp contrast and immediate feedback), *Civilization VI* (edge-docked collapsible HUD with maximal map real estate), and *Stardew Valley* (plain, calm, non-punitive feedback and optional sound with remembered mute).
