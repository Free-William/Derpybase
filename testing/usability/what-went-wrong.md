# Why our UX checks missed basic usability (2026-12-05)

Will flagged five gaps in Studio's Build tab that he found in his first minute of use. You had to scroll down to reach
the view and back up to reach the shelves. The left object panel couldn't pop out. There were no right-click menus.
The drop zones weren't a thin strip above the view the way Tableau's are. And the panel couldn't cope with hundreds of
objects from several semantic layers. We had run a gamer check, three BI-practitioner reviews, snap and picker
reviews, a tab-by-tab sweep and 1,502 browser checks. None of them caught any of this. He's right: usability is not
a secret. The failure was in our process, not in what anyone knows.

## What the page measures today

`probe_workspace.js` runs real tasks on master (fc609d43) in Chromium. It never decides anything from a screenshot.

| Probe | 1280x800 | 1440x900 | 1920x1080 | Tableau / Power BI |
|---|---|---|---|---|
| P1 Share of the view on screen at rest | 10% (top at 735 px) | 41% | 74% | the whole view |
| P2 Height of the drop zones above the view | 45% of the window | 30% | 23% | about three thin strips |
| P3 Height of the field list | 55% (18 rows) | 60% (22 rows) | 67% (29 rows) | nearly full height |
| P4 The field pane can collapse | no control | no control | no control | 1 click |
| P5a-c Right-click menu on a field, a piece or a mark | none | none | none | everywhere |
| P6 Drag the last field to Rows and see the result | 1 forced scroll | 1 | 1 | 0 |
| P7 Size of the layer under test | 38 fields, 1 layer | same | same | hundreds, several sources |
| P8 Typing in field search narrows the list | yes | yes | yes | yes |

To prove the probe isn't simply failing everything, it also runs on `fixture_conventional.html`. That page is laid out
the way a Tableau author expects, with 320 fields from 2 layers, and it passes all 10 probes at all three sizes. The
numbers above are in `results/master-fc609d43.json`.

## Where it went wrong

1. **We had the requirement and dropped it.** On 2026-11-30 Will set Studio's floor as "BO 2005 universes plus 20
   years of improvement", and that floor included "a familiar Tableau/Power BI layout". It never became a row, a test
   or a review item. Over time Build grew into a vertical stack: toolbar, mode row, snap board, key set, chart
   gallery, options row, and the chart last. No check looked at the whole stack.
2. **The gamer check only covered feel.** The rule lists feedback for every action, sound with captions, flow lines,
   state at a glance, juice and accessibility (`modules/handover/DERPY.md`). The workshop's "look" step says the same
   thing ("feedback per action and sound with captions"). The feel review's own table rules layout out: "Layout is the
   same in every theme". So navigation, real estate, context menus and scale had no owner in the game check. And
   games have solved exactly those problems: inventories with hundreds of items, HUDs that keep the play area clear,
   and right-click everywhere.
3. **We compared from memory instead of from use.** The feel check says "from how they are known to work, not from a
   play session". The picker's check says "I did not play them for this check." No reviewer ever opened Tableau's or
   Power BI's authoring workspace next to ours, even though BEAST can run both. The BI practitioner reviews checked
   that the semantics were right (conformed dimensions, the PMPM guard, the date table), not what it's like to work
   in the tool.
4. **Every review looked at a piece and nobody owned the screen.** The snap reviews covered teeth, refusals, the
   keyboard inside the board, and undo. The picker review covered checkboxes and search. Each module passed its own
   review. The PR 93 sweep fixed cramped tabs, but it measured readability (sideways scroll, contrast), not the flow
   of a task.
5. **We tested at toy scale.** The whole semantic layer is 38 fields in 12 tables in one layer, and every suite and
   review ran on it. A 22-row field list looks fine when there are only 38 fields. We never loaded hundreds of fields,
   so nothing showed us a real workspace.
6. **The evidence counts measure what the builders chose to test.** All 1,502 checks and 417 deliberate breaks
   assert properties the builders designed: a refusal works, there's no sideways scroll, contrast passes. Not one
   encodes a competitor's convention, so a big count said nothing about parity. Our parity table, `DViz.NATIVE`,
   covers chart types (what you can produce) and has nothing for the authoring workspace (how you produce it).
7. **We reviewed screenshots and GIFs.** Captures at 1440 to 1600 px hide what scrolling costs, because the recorder
   scrolls for the camera. Reviewers judged the frames they were shown.

## What changes

These are all in this folder, and the details are in [README.md](README.md):

- **Will's line, as a gate.** "We should never have less functionality or capability than the competition, and the
  features should not be nested more deeply." `parity_floor.csv` maps each authoring feature to where it lives and
  how many actions it takes from rest, in Tableau, in Power BI and in Studio. There are 42 rows, covering workspace,
  menus, navigation, analysis, sheets, files and scale. `check_floor.py --gate` fails unless every row meets the
  floor, and a row that is unmeasured or only claimed counts as a fail. (The CI ratchet is looser: it lets known
  gaps stand but blocks new ones.) Until the gate is clean, no surface may claim
  parity or better. In CI it works as a ratchet: today's 27 known gaps can't grow, and the list can only shrink.
- **Measured, not looked at.** `probe_workspace.js` measures at three window sizes. A row's probe overrides whatever
  depth the row claims.
- **A real usability checklist.** `heuristics.csv` holds Nielsen's 10 heuristics, the BI workspace conventions, the
  game-UI patterns that matter for this (inventories, HUDs) and WCAG. Every line has a concrete pass test and says
  how it's checked.
- **Reviewers do real tasks at real scale.** `tasks.csv` has seven tasks with 300+ fields from 2+ layers, at laptop
  size. For each one, reviewers record actions, forced scrolls and wrong turns, next to the competitor's count. A
  screenshot can only back up a problem that was measured, never decide a verdict.
- **One owner.** A usability-floor specialist in Rivet's workshop owns the map, the probe and the gate (see the
  README). The gamer check keeps feel; the floor covers layout, navigation and scale. Both have to pass before UX is
  called done.

Not done here: Studio's code is untouched (the launch thread is fixing Build). Still open: a 300+ field,
two-layer fixture for Studio itself; probes for N03 to N05 and S02; and confirming the competitor depths in the real
Desktop tools on BEAST.
