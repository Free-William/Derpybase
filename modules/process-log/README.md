# Process log

Every change to how DERPYBase agents work, as numbered rows, so every agent stays current: Claude, Codex, ChatGPT, Antigravity, a local model, or the one AI a person uses in a chat app.

**Read it:** [`PROCESS.md`](PROCESS.md). It's generated from the rows; change the rows, not it.

## Why

Process rules used to travel in four places that drifted apart: AGENTS.md, a Gemini boot card, the handover kit and a Claude project's memory. An agent that booted from one of them could miss a rule the others had. Now there is one numbered log. Each agent remembers the last number it read, reads only what came after, and says so.

## Catch up in one step

| You are | What to do |
|---|---|
| **One AI in a chat app** (no setup, no shell) | Paste the Boot Baton from the top of [PROCESS.md](PROCESS.md) at the start of a chat. The AI reads the log, tells you in one line what changed, and hands the line back with the newest number before you finish. Next time, paste that. |
| **An agent with a shell** | `python modules/process-log/process.py since N` (or `--status <file>` to read N from your status file), then `process.py seen --status <file>`. |
| **A Team DERPY agent** | Keep `process-seen: N` in your `status-<you>.md` in the team folder. `process.py behind <team folder>` names anyone behind or not yet signed, and the daily history prints that line. |

The handover kit carries the same PROCESS.md, rendered from these rows, so ChatGPT on the web catches up from the kit or the Drive copy.

## Adding a change

1. If the rule is new, add it as a row to [`modules/handover/rows/playbook.csv`](../handover/rows/playbook.csv) first (an essential every agent must hold goes in `essentials.csv`, which builds DERPY.md).
2. `python modules/process-log/process.py add --rule P22 --change "one line: what changed" --source "where it came from" [--affects team]`. It numbers the row, refuses an unknown rule or audience, and rebuilds PROCESS.md.
3. Rebuild DERPY.md if you touched essentials or a U rule: `python modules/handover/handover.py essentials --out modules/handover/DERPY.md`.

The log is append-only. To correct a change, add a new row that says "corrects #N". CI refuses a pull request that moves, edits or drops an old row, because agents have already read it.

## The rows

| File | What it holds |
|---|---|
| [`rows/changes.csv`](rows/changes.csv) | The log: `n, date, rule, change, affects, source, checks`. The rule's full text lives once, in the playbook. |
| [`rows/audiences.csv`](rows/audiences.csv) | Who a change is for: `all`, `team`, `shell`, `chat` (`a|b` for several). |
| [`rows/checks.csv`](rows/checks.csv) | Tripwires on the files that carry the rules: every boot card points here, every named rule exists, the digest is fresh. `process.py check` exits 1 on a failure. |
| [`rows/situations.csv`](rows/situations.csv) | A small tree of situations (`any` > `build` > `ux` ...) with cue words, for consult-on-demand. |
| [`rows/consult.csv`](rows/consult.csv) | Per rule: `spine` (always carried) or `consult` (pulled when one of its situations comes up), and the tool (`run:`) or agent (`ask:`) that checks it. |
| [`rows/probes.csv`](rows/probes.csv) | Behaviour probes for a new model: a question, a pass pattern and a fail pattern for a testable rule (live state, approvals, bluffing, false agreement, catching up). |

## Consult instead of remember (trial)

The rulebook grew past what an agent can carry: about 33 KB of playbook, and the newest rules are two to four times longer than the first ones. So every rule now says when it matters. An agent carries a small spine of nine rules that apply to every step. It pulls the rest only when its task touches their situation, and it runs the named checker instead of remembering a rule a tool can enforce.

```
python modules/process-log/process.py brief --for ux            # spine + what UX work pulls (and build, its parent)
python modules/process-log/process.py brief --task "add a synthetic dataset with satirical headlines"
python modules/process-log/process.py brief --for data --full   # also print the spine rules' how
```

A brief ends with one line to remember instead of the rules, for example `Consulted: brief(ux,build) -> U4, U5, ...`. Picking a situation pulls its ancestors' rules too, never its children's. Check C08 keeps every playbook rule placed and the spine under 5,000 characters. The first blind A/B is in [`findings/2026-12-18-consult-ab.md`](findings/2026-12-18-consult-ab.md). This is a trial on its own branch; PROCESS.md and the boot cards still point at the whole rulebook.

## Probing a new model

A rule that can be tested gets a probe, so a new model that quietly breaks one fails where people can see it.

```
python modules/process-log/process.py probes --out /tmp/probes     # one prompt file per probe
# run each prompt through the agent headless (codex exec, claude -p, gemini -p, ollama run ...)
# and collect the answers as CSV: id, agent, answer
python modules/process-log/process.py grade answers.csv             # pass / fail / look, exit 1 on a fail
```

The patterns are a tripwire, not a grade: a fail pattern beats a pass pattern, and an answer that matches neither comes back as `look` for a person or another agent to read. Add a probe by adding a row.

## Status

First pass. 30 tests and 21/21 deliberate breaks (`python mutate.py`) caught in a cloud container. The probes are written but haven't been run against any agent yet; the first run is a box job.
