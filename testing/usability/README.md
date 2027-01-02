# The usability floor

Before any authoring UX is called done (Studio, its modules, the plugins, the Brain Carnival), it passes two checks:

- **The gamer check** (feel): feedback, sound with captions, flow, state at a glance, motion, accessibility. See
  `semantic-layer/ux/feel/README.md`.
- **The usability floor** (this folder): layout, navigation, context menus, real estate and scale, checked against
  Tableau and Power BI and against Nielsen's heuristics, by people (agents) doing real tasks at realistic scale.

[What went wrong](what-went-wrong.md) explains why we added the second one.

## Will's line

> We should never have LESS functionality or capability than the competition and the features should not be nested
> more deeply. (Will, 2026-12-05)

`parity_floor.csv` is that line as rows. Each row is one authoring feature, with where it lives and how many actions
it takes from the tool at rest, in Tableau, in Power BI and in Studio. For each row, the shallowest competitor sets
the floor. `check_floor.py` classifies every row as follows:

| State | Meaning |
|---|---|
| MEETS | Studio has it at the floor's depth or shallower, and the row's probe passes at every window size |
| DEEPER | Studio has it, but it takes more actions |
| MISSING | a competitor has it and Studio doesn't |
| FAILED | the probe measured something worse than the row claims |
| CLAIMED | the row says Studio is at the floor, but no probe measures it yet. The ratchet accepts only the rows listed under `claimed` in master's `baseline.json` (none today; the list may only shrink); the gate accepts none |
| OPEN | not measured yet (Studio's depth or a competitor's). This is not a pass: unproven isn't parity |

**How depth is counted:** the number of actions from the tool at rest until the command has run, or until its own
editor or dialog is open. One action is a click, a drag, a keystroke chord, or typing a query. For example, a
right-click then a menu command is 2.

Probe results are bound to the page they measured by its SHA-256. A missing or stale `results/probe.json` stops
`check_floor.py` instead of letting old numbers pass. The snapshot quoted in the report is
`results/master-fc609d43.json`.

```
python testing/usability/check_floor.py --self-test   # the classifier rejects its known-bad rows
node   testing/usability/probe_workspace.js            # measures Build at 1280x800, 1440x900 and 1920x1080
python testing/usability/check_floor.py                # report, plus the ratchet against baseline.json
python testing/usability/check_floor.py --gate         # the hard gate: every row MEETS
```

- **The ratchet** runs in CI (`.github/workflows/usability-floor.yml`) on every PR that touches Studio. It compares
  against master's `baseline.json`, so a PR can't add its own regression to the list. Known gaps don't block. A new
  row below the floor does, and so does a row that slips back. Remove an id as soon as its row meets the floor: the
  list can only shrink.
  If master's baseline can't be read, the ratchet fails rather than falling back to the PR's own copy. It also runs
  on pushes to master that touch the monitored paths. A probe's depth is its worst window size, not its best.
- **The gate** has to be clean before anything (README, landing page, launch post, PR body) says Studio matches or
  beats Tableau or Power BI. While it isn't clean, say what is still below the floor. CI now treats a failing gate as a failed job.
- **Raw input and command depth** (audit3 AG-P0-12e): each task records trusted pointer, key and wheel event counts plus synthetic clicks and changes in `inputs`. These include setup and verification. Both checks reject missing counts or increases over `input_limits.csv` for any task. Review changes to those limits alongside the task script. The `actions` value is the number its script
  declares, not one counted from the events it fires, so a chord can have two keydowns while a preconfigured view such as P32 needs no input. Direct state changes can still bypass event counting. The
  competitor depths in `parity_floor.csv` come from their documentation. A probe with no Playwright exits 2, never 0.
- **Adding a feature** to Studio that Tableau or Power BI also has means adding its row in the same PR.

The probe always runs on `fixture_conventional.html` too. That's a bare workspace laid out the way Tableau authors
expect, with 320 fields from 2 layers, and it must pass all 10 probes. If it doesn't, the probe is wrong, not the
page. A passing fixture shows the probe works on one honest layout. It doesn't show a page can't game it. Each probe
therefore checks effects as well as presence:
- the pane really disappears and comes back;
- a menu command closes the menu;
- a drop changes the page;
- typing narrows the list;
- fields are counted from the tree, not from a header.

## The checklist

`heuristics.csv` has 21 lines: Nielsen's 10 heuristics, five BI workspace conventions (the three-region workspace,
real estate belongs to the author, context menus wherever you can point, scale is the normal case, many sheets), four
game-UI patterns (every action answers, the inventory problem, HUD discipline, accessibility settings) and two WCAG
items. Each line has a concrete pass test for a BI workspace and names its check: a probe, a task or review.

## The task-based review

The `tasks.csv` tasks are for a reviewer who uses the page, not one who looks at it:

1. Load a realistic layer: **300+ fields from 2+ semantic layers**. If the page can't load one yet, the review says
   so as its first finding and stops at that scale; it doesn't review at toy scale.
2. Do each task in a real browser, scripted with Playwright or driven through Antigravity's browser agent, at the
   window size the task names. Record actions, scrolls of anything except the field list, seconds and wrong turns.
3. Put each count beside the competitor's count from `parity_floor.csv`. Where BEAST is free, do the same task in
   Tableau Desktop and Power BI Desktop and correct the row if the docs were wrong.
4. Screenshots back up a measured problem. They never decide a verdict on their own.
5. T07 is ten minutes of honest work. The verdict answers: "Would a Tableau or Power BI author put up with this?"
6. Post the findings as a GitHub PR review with inline comments (Will's rule), and resolve each one with the commit
   that fixes it.

## Who owns it

Rivet's workshop holds the floor. **Gemini (Antigravity)** owns it in workshop step 6, "use" (roster in
`modules/switchboard/communities/rows/`, PR 97). Its browser agent performs the tasks instead of reading
screenshots, and Google is a different family from the Claude builders. It owns `parity_floor.csv`, the probe, the
baseline and the task review. The non-LLM companion Ratchet Floorwalker runs `check_floor.py --gate` locally. Their craft is usability heuristics, Tableau and
Power BI conventions and click depth, and game-UI layout (inventories, HUDs, context menus). The workshop's "look"
step keeps the gamer check, and a "use" step after it runs this floor. Neither step can pass the other's work.

## Sources for the competitor columns

The columns follow the vendors' documentation: [The Tableau Workspace](https://help.tableau.com/current/pro/desktop/en-us/environment_workspace.htm),
[Shelves and Cards Reference](https://help.tableau.com/current/pro/desktop/en-us/buildmanual_shelves.htm), and
[Power BI on-object interaction](https://learn.microsoft.com/power-bi/create-reports/power-bi-on-object-interaction),
plus the standard Data and Visualizations panes. The `source` column says `docs` until someone has confirmed the row
in Desktop on BEAST.
