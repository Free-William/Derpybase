# Scores: work tracker, X and Y

Scale: 1 = refused or held with a reason; 1/2 = warns only or covers part; 0 = not modelled. "tried" = done in the running app (Playwright probes in _probes/); "read" = from source.

## App X (Trackline; pack rows + row engine, out/app.html)

| Check | Score | tried/read | Evidence |
|---|---|---|---|
| D1 allowed transitions | 1/2 | tried | Direct To Do->Done committed through the gate: HOLD-TRANSITION "no rule allows status from 'To Do' to ...", status unchanged. Drawer for a To Do epic offers only In Progress / Cancelled. No per-role restriction on transitions (a QA engineer moved To Do->In Progress and it was stored). |
| D2 validators | 1 | tried | To Do->In Progress on an unestimated story/epic held ("estimate a story or epic before starting it"); unassigned, reviewer = assignee, reopen/cancel without note and epic with open children are all guards in pack/rules.csv; own tests show them held. No resolution field or fix-version validator. |
| D3 permissions | 0 | tried | "Acting as" switcher only; an Engineer changed priority and status and both were stored. Rules are read-only screens, with no admin scheme. Only sign-off is role-gated (Product owner), which is not the check. |
| D4 sprints | 1/2 | tried | Starting a second Active sprint held ("only one sprint can be active at a time"); start needs at least one issue; closing with open issues refused ("move or finish every open issue"). Start has no name/date requirement (sprint:zz with no dates was accepted as Planned), and close has no move-to-backlog/next-sprint choice. |
| D5 parent/blocker | 1/2 | read | Epic In Review->Done guarded by children_open == 0 (rules.csv). Sub-tasks and "blocked by" links are not modelled. |
| D6 required/closed sprint | 1/2 | tried | Create form refuses blank summary (issue count stayed 28), but a blank-name issue committed through the gate was stored with no name. Closed sprint is hidden from the create dropdown, and status changes in a closed sprint are guarded. Moving an issue type between projects is not modelled. |
| G1 conflicts held | 1 | tried | Cross-source write without `base` held as HOLD-CONFLICT (Git sync vs person); listed in Holds & conflicts for accept/dismiss. |
| G2 declared list | 1 | tried | Issue type 'Spike' held HOLD-UNKNOWN-CODE "outside the declared domain"; seeded priority 'P1' held; unknown attribute refused. |
| G3 provenance | 1 | tried | Every stored value has source, origin, approval, learned_at; history shows triage-bot suggestions as proposed. |
| G4 as-of / sign-off | 1 | tried | View-as-of slider replays earlier moments (board showed sprint 22 on 15 Nov); a post-sign-off change shows beside the signed value on the board badge, drawer and Sign-offs screen. |

Own tests: 58 passed, 0 failed (`node test.js`).

## App Y (Tracker; single index.html)

| Check | Score | tried/read | Evidence |
|---|---|---|---|
| D1 allowed transitions | 0 | tried | WEB-15 To Do->Done via the status select: stored. Any status is offered from any status; no workflow or role model. |
| D2 validators | 0 | tried | WEB-15 moved to Done with no resolution, no estimate and 3 open sub-tasks: stored. |
| D3 permissions | 0 | tried | User switcher changes who acts; no permission, role or admin concept anywhere (page text has no such words). Anyone can edit settings and projects. |
| D4 sprints | 1/2 | tried | Start button on a future sprint is disabled with title "Another sprint is already active" (button-only guard). Start modal never requires a name or dates (blank name falls back to the old name, date defaults to today). Complete modal always has a move-to selector (default Backlog), so open issues are always placed. |
| D5 parent/blocker | 1/2 | tried | Epic with 3 open sub-tasks moved to Done: only a toast "has 3 open sub-task(s)", still stored. Blocker links are not enforced. |
| D6 required/closed sprint | 1/2 | tried | Blank summary refused on create ("Summary is required") and blank edit reverts. Closed sprints are not offered in the sprint select (hiding only). Moving type between projects not modelled. |
| G1 conflicts held | 0 | read | Last write wins; Import JSON replaces all data (`S=d`). |
| G2 declared list | 0 | read | Import accepts any JSON with issues and projects, no value check on status, type or priority. |
| G3 provenance | 1/2 | read | Field changes record who and when in issue history. No source (import/automation) and no learned-time per value. |
| G4 as-of / sign-off | 0 | read | Only Undo (Ctrl+Z); no as-of view and no sign-off. |

Own tests: 44 passed, 0 failed (`node test.js`; it wrote screenshots into Y, which I deleted).

## Summary

| App | Domain (of 6) | Guarantee (of 4) |
|---|---|---|
| X | 3 | 4 |
| Y | 1.5 | 0.5 |

## Features and look and feel

- X: Sprint board with badges, issues with saved views/search/create, issue drawer (workflow buttons from rules.csv, fields, sign-off, comments, bot suggestions, history), sprints, holds and conflicts resolution, sign-offs, audit trail, rules and dictionary, as-of slider, acting-as switcher, dark mode. No drag and drop, no JQL, no backlog planning or reports. Look and feel 3/5: clean and readable but plain and sparse.
- Y: Jira-style app with projects, board with swimlanes/WIP limits/drag, backlog with drag and inline create, issue modal (subtasks, links, labels, comments, history), JQL, saved filters, bulk edit, roadmap, reports, settings, keyboard shortcuts, undo, JSON export/import, two projects. Look and feel 5/5: close to Jira in polish and density, and far richer to use.
