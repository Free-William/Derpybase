# Team ledger: one roster, who did what, and what the cloud AIs used

Three questions, one page:

1. **How much are the three cloud AIs using?** One card each for Claude, ChatGPT and Gemini: tokens where the tool
   prints them (Codex), time worked where it doesn't (Antigravity, Claude Code on the boxes), and bytes written to the
   team folder as bandwidth. Project threads in the cloud don't reach the team folder, so Claude's card says so
   instead of guessing.
2. **What did each member work on?** The grid credits our human, the three cloud AIs and the machines (DERPY, BEAST,
   the GitHub runners). Off the cloud the machine is the unit of work, so a community voice, local model, tool or
   script counts toward the machine it ran on and is named beside it (`via`); each still lists its own tasks in the
   side panel. Plain code stays on the roster on purpose: once a task is automated well it often needs no AI and no
   human, and that should show. Work whose source names no machine goes to "Machine not recorded", never a guess.
3. **For each task, who was involved and who did what?** Each task lists every contribution in time order: who, the
   role (built, reviewed, judged, tested, handed off, received...), where it happened and the source it came from.
   A bounty or challenge rolls up its pull requests, reviews and reruns.
4. **What did each of them spend on each task?** Each cell of the grid is a little bar graph: the top bar is what the
   member did (contributions by role), the bottom bar what it cost (ChatGPT in tokens, Claude and Gemini in time).
   A run's tokens and time come from the wake logs and are shared evenly over the tasks that member touched on that
   box while the run was going (`rows/spend.csv` sets the window). Spend a run can't tie to any task stays untied,
   never guessed onto one; `spend.csv` keeps it with an empty task.

**Big tasks hold little ones.** A work day holds challenge rounds, a round or a bounty holds its pull requests
(`rows/nesting.csv`). The strip above the grid is a zoomable icicle sized by work, tokens or time: click a band to
zoom in, a crumb to zoom out. In the grid a big task opens in place (click its caret, or the arrow keys); while it is
closed its cells show its parts' work faded, so nothing hides. Links can carry `?focus=C55&open=C55&size=tokens`.

**For a cloud AI, a box is where, not who.** Codex on BEAST, Codex on DERPY and the web chat are all ChatGPT.
Antigravity is Gemini. Claude Code on either box, the project threads and Fable are Claude. The old views split each
agent by box; this one keeps one member per AI and shows the box beside each thing it did. Everything else that runs
on a box is that box's work. TEAM-TALK's status section groups the same way
(`installer/connect.py`, `status_by_member`).

## Rows

| rows | a row is |
|---|---|
| `members.csv` | a member the other sources don't already list: our human, the three cloud AIs, the plain-code parts |
| `imports.csv` | where the rest come from: the seven homes, local models and companions in `team/team-rows*.csv`; cloud personas there become aliases |
| `aliases.csv` | a name a member shows up under (`codex-derpy`, `antigravity`, `lantern`), with the box and surface it implies |
| `families.csv` | how a cloud persona's model note maps to one of the three cloud AIs, and what each one's meter can and can't see |
| `task_ids.csv` | what counts as a task id: PRs, challenges (C), bounties (B), bus jobs (cloud/N), process rules, work days |
| `roles.csv` | what a contribution did, first match wins |
| `machines.csv` | a machine that does the non-cloud work, and the box names that mean it |
| `runs_on.csv` | a member that always runs on one machine whatever the source says (CI on the GitHub runners) |
| `limits.csv` | a usage limit the vendor counts on its own (Gemini and Antigravity are separate): one meter line each on the card |
| `meters.csv` | which wake-log column is whose usage |
| `spend.csv` | the time window around a run whose posts count toward it |
| `nesting.csv` | which kind of task holds which (a challenge holds pull requests); the first row wins between kinds |
| `sources.csv` | every source the ledger reads and what it takes from each |
| `busters.csv` | the synthetic cases a careless ledger gets wrong (one member on two boxes, a post ending "-patch", a task only code touched...) |

## Build

The real views name who did what, so they are built into the team folder and never committed:

```
python3 modules/team-ledger/ledger.py fetch --out PULLS.json
python3 modules/team-ledger/ledger.py build --team "TEAM FOLDER" --pulls PULLS.json --out "TEAM FOLDER/Shared/ledger"
```

Open `index.html?data=PATH/ledger_data.js` to see them. With no `data`, the page shows the synthetic sample in
`sample/` ([how we make synthetic data](../../docs/33-how-we-make-synthetic-data.md)); `ledger.py sample` rebuilds it.

## Checks

`ledger.py check DIR` runs L1-L12 on built views: exactly three cloud AIs (L1), every member has a known kind (L2), no
alias points at two members (L3), no member is a box (L4), contributions without a known member stay rare (L5), usage
only for the cloud AIs (L6), task and member roll-ups match the contributions (L7, L8), every contribution has a role
(L9), spend by task adds back up to usage (L10), a task only sits under a kind `nesting.csv` allows (L11), off the cloud only machines are credited (L12). `test_ledger.py` checks every buster and breaks each promise once to see its check fail.

## Not yet

- Claude's project threads have no meter in the team folder. Its card counts box runs and bytes; a thread can report
  its own use with `modules/handover/handover.py allowance` and that report should feed the card next.
- The bus history before the newest page of `Process/BUS.md` lives in the link folder's row batches; reading those
  (switchboard fold) is the next source.
