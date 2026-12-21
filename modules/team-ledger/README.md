# Team ledger: one roster, who did what, and what the cloud AIs used

Three questions, one page:

1. **How much are the three cloud AIs using?** One card each for Claude, ChatGPT and Gemini: tokens where the tool
   prints them (Codex), time worked where it doesn't (Antigravity, Claude Code on the boxes), and bytes written to the
   team folder as bandwidth. Project threads in the cloud don't reach the team folder, so Claude's card says so
   instead of guessing.
2. **What did each member work on?** Every member, grouped by kind: our human, the cloud AIs, the communities, local
   models, tools and plain code. Plain code is on the roster on purpose: once a task is automated well it often needs
   no AI and no human, and that should show.
3. **For each task, who was involved and who did what?** Each task lists every contribution in time order: who, the
   role (built, reviewed, judged, tested, handed off, received...), where it happened and the source it came from.
   A bounty or challenge rolls up its pull requests, reviews and reruns.

**A box is where, not who.** Codex on BEAST, Codex on DERPY and the web chat are all ChatGPT. Antigravity is Gemini.
Claude Code on either box, the project threads and Fable are Claude. The old views split each agent by box; this one
keeps one member per AI and shows the box beside each thing it did. TEAM-TALK's status section groups the same way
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
| `meters.csv` | which wake-log column is whose usage |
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

`ledger.py check DIR` runs L1-L9 on built views: exactly three cloud AIs (L1), every member has a known kind (L2), no
alias points at two members (L3), no member is a box (L4), contributions without a known member stay rare (L5), usage
only for the cloud AIs (L6), task and member roll-ups match the contributions (L7, L8), every contribution has a role
(L9). `test_ledger.py` checks every buster and breaks each promise once to see its check fail.

## Not yet

- Claude's project threads have no meter in the team folder. Its card counts box runs and bytes; a thread can report
  its own use with `modules/handover/handover.py allowance` and that report should feed the card next.
- The bus history before the newest page of `Process/BUS.md` lives in the link folder's row batches; reading those
  (switchboard fold) is the next source.
