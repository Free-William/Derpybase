# Jira lens: our workflow as tickets, on our terms

**Status: a first pass, 31 December 2026.** Built in a Claude Code cloud container at our human's ask. 29 checks and 23 of 23 deliberate breaks caught. The export hasn't been imported into a real Jira site yet, and no other model family has checked it.

Our workflow already was a kind of Jira. A ticket is a status, the steps taken, the decisions, who picked it up and what's left open, all moving through a gate. The [Tasks](../tasks/README.md) log holds items that way, and the [Forks](../forks/README.md) log holds every decision with every road: the road taken, the ones saved in case a person prefers them, the ones tried and kept as data, the ones dropped.

This module makes that explicit, **compatible but not tethered**. Jira is treated the way we treat Tableau and Power BI: a reporting interface people know and care about, not a set of rules to follow. Our rows stay the truth. Jira gets a projection that says plainly what it left out, and anything that comes back from Jira is a proposal our own gate decides on.

The best use so far is analysis: push the forks into Jira and slice them there. All 472 roads become sub-tasks. The saved ones stay open on purpose, so they show up in backlog reports as roads still on the table.

Open [`index.html`](index.html) in a browser. It's one generated file with nothing to fetch.

## Two takes on the same rows

| Take | Key | What it shows |
|---|---|---|
| **Board (Jira's view)** | <kbd>1</kbd> | The tickets as Jira would show them after the import, in three status categories. Each fork's card has a bar of its roads, split into taken, saved, kept as data and dropped. Our lanes that Jira lacks (claimed, blocked, done but waiting for a check) travel as labels. Each card says how many rows of its history stay with us. |
| **River (our view)** | <kbd>2</kbd> | Every decision as a trunk with its roads branching off. Road length is how far it was explored, from named to shipped. The taken road glows, a saved road keeps flowing, a road kept as data is dotted, and a dropped road is a faint stub. **Flatten to Jira** dims the roads and labels each with what it becomes on their side: a sub-task with a status and two labels. |

The side panel is a tab on the right edge. It slides out with a ticket's full description, the loss contract (what Jira can't hold and why), where each of our fields lands, and the generated files. Sound and the feel menu come from the shared feel layer (`feel.js`, folded in at build time): sound is off until you turn it on (<kbd>m</kbd>), and one remembered switch covers every DERPYBase page. Every sound also shows as a caption. Reduced motion (the OS setting or `?motion=less`) stops every animation. Each card and fork has a key and a focus ring. `?take=river` opens the second take.

## What it makes

`python3 modules/jira-lens/jira_lens.py build` writes `views/`:

| File | For |
|---|---|
| `jira-import.csv` | Jira Cloud's CSV importer. Parents come before children, and `Parent` holds the parent's `Issue Id`. Labels and links use repeated columns. In the wizard, map `Issue Id`, `Parent`, `Labels` and `Link: Blocks` / `Link: Relates` to the fields of the same name. Mapping links needs a Jira admin. |
| `jira-plan.json` | The same tickets for the REST API, for an agent that has a token. They're created in waves (epics, then tasks and bugs, then sub-tasks), and each parent's ref is swapped for the key the wave before returned. The links go in last. Nothing here calls Jira. |
| `loss.csv` | Per ticket: how many of our rows stay behind and anything not carried (a summary cut at 255 characters, a link to something outside the export). |
| `workflow.csv` | Our gate (`modules/tasks/rows/moves.csv`) as the Jira workflow an admin could build: one transition per move, with who may make it and what it needs first. Jira enforces none of it unless someone builds it. |
| `summary.json` | Counts, plus the logs and digests this snapshot was built from. A view that has gone stale says so. Rebuild the views; never edit them. |

Today's build: 745 tickets. That's 9 epics, 256 tasks (118 Tasks items and 138 decisions), 472 sub-tasks (the roads) and 8 bugs (incidents), with 4,040 rows of history staying with us.

## Bringing Jira back

```
python3 modules/jira-lens/jira_lens.py back export.csv     # a Jira CSV export, or a REST search response (.json)
python3 modules/tasks/tasks.py import jira-proposals.csv    # our gate decides
```

`back` never writes to our logs. It matches tickets to our rows by the `derpy:<id>` label every exported ticket carries.

- **A Tasks item whose Jira status category changed** comes back as a proposed move, using [`rows/return.csv`](rows/return.csv). Done in Jira is proposed as *done*, with "Marked Done in Jira as KEY" as the result. It still waits for a check by someone who isn't the owner. If the importer isn't the owner, the gate holds the move with its reason, exactly as it would in our own page.
- **A road or decision changed in Jira** goes to `views/drift.csv` for a person. A fork is only ever changed in the Forks log.
- **A ticket we never exported** comes back as a proposed new item, open, with a note naming the key, status and assignee. A `goal-<area>` label puts it under that goal.
- **A status name the rows don't know** is named in the drift file, never guessed. Add it to [`rows/jira-statuses.csv`](rows/jira-statuses.csv) and run `back` again.

## Rows, not code

The mapping lives in [`rows/`](rows/), and `jira_lens.py` only reads it:

- `types.csv`: which kind of row becomes which issue type, and what it hangs off.
- `status.csv`: which lane or verdict becomes which Jira status, category and resolution, and the label that carries what Jira's lanes can't.
- `fields.csv`: where each of our attributes lands: a native field, a person, a label, a flag, a description section or checklist, a link or a date.
- `links.csv`: which of our relations become which link type, and in which direction.
- `kept.csv`: what Jira can't hold at all, why, and where it stays (history, held rows, the gate, two clocks, roads not taken, human picks).
- `jira-statuses.csv`, `return.csv`: reading Jira's statuses back, and what each category is proposed as.
- `app.csv`, `sources.csv`, `people.csv`: project key, Issue Id ranges, the importer's id, and Jira account names for our people. These start blank, so tickets go unassigned and the description names the owner.

The build stops when a Tasks lane, a fork verdict or any attribute either log can write has no row saying where it goes. A new attribute can't silently vanish on the way to Jira.

## Why these choices

- **Done is not Done until checked.** Our *done* means finished and waiting for someone other than the owner to agree. In Jira it stays In Progress with the label `awaiting-check`. Only *checked* becomes Jira's Done.
- **Saved roads stay open.** A saved road is a real option someone may still prefer, so it's To Do, not Won't Do. Roads kept as data or dropped are Won't Do, with a label that says which.
- **Jira's limits stay on Jira's side.** Their one-level sub-tasks, 255-character summaries and spaceless labels shape the projection only. Nothing in our rows changes to fit them.
