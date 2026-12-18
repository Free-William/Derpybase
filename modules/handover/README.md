# Handover: any premium agent can pick up the work

**Status: multi-pool discovery & cross-family fanout added, 13 December 2026.** Tests: `python modules/handover/test_handover.py` (44 tests) and `python modules/handover/mutate.py` (36 deliberate breaks, each caught).

When one premium agent runs out of allowance, another should carry on as if nothing happened: Claude, Codex or ChatGPT (OpenAI), and Antigravity (Gemini). They need the same memory, the same rules, the same view of the work, and a shared place to claim and report. This module gives them that, as rows:

- **[PROCESS.md](../process-log/PROCESS.md)** (`modules/process-log/PROCESS.md`), the numbered log of every change to how agents work. Read it from the last number you saw at the start of a session, say in one line what changed, and record the newest number (`process-seen: N` in your status file). The kit carries a copy rendered from the same rows. See [modules/process-log](../process-log/README.md).
- **[DERPY.md](DERPY.md)**, one page any LLM reads at startup (about 900 words): who we are and the principles behind the team, our human's universal rules, the green commitments (PR 73), how we work, and the communities. It's generated from [rows](rows/essentials.csv), the playbook and the switchboard's genesis (`handover.py essentials`), it leads the kit and every adapter, and Derpy in a box ships the same file.
- **The kit**, a folder of markdown any agent can read: `START-HERE.md`, `PLAYBOOK.md` (how the team works), `STATE.md` (the work board and open pull requests), `memory/` (the project memory, one file per subject), `adapters/` (the few lines each agent's own rules file gets), and `ALL-IN-ONE.md` (everything in one upload). It's generated from rows and carries a manifest with the digest of every input, so a reader can tell a stale copy.
- **The switchboard** ([modules/switchboard](../switchboard/README.md)) is the shared place. Codex, ChatGPT and Gemini are writer members from its genesis batch, so they claim, report and check work exactly as Claude sessions do, under their own ids.
- **A budget** for time and tokens, below.

## Why the kit isn't in the repository

The repository is public. Project memory holds private working notes, so the built kit and `memory.csv` live in the team's private Drive folder "Handover Kit". Only the code, [the playbook](rows/playbook.csv) and [the agent table](rows/agents.csv) are committed.

## How it stays fresh

| Part | Rows it comes from | Who rebuilds it, and when |
|---|---|---|
| `memory/` | `memory.csv`: the project memory, one row per memory file (`snapshot` turns a folder of memory files into it) | The Claude coordinator's scheduled refresh, which copies the Claude project memory into `memory.csv` in the Drive folder. Memories other agents keep on the switchboard (`remember`) are folded in at every build, so nothing waits on Claude |
| `STATE.md` | The switchboard bus (work, claims, messages, play menu, allowances) and, when given, a pull-request listing | BEAST's scheduled task, every 5 minutes ([windows/kit-tick.cmd](windows/kit-tick.cmd)), straight into the synced Drive folder. A file is rewritten only when its rows changed |
| `PLAYBOOK.md`, `adapters/` | `rows/playbook.csv`, `rows/agents.csv`, and the memories of type `feedback` | Every build |

```
python modules/handover/handover.py snapshot --memory-dir DIR --out memory.csv
python modules/handover/handover.py build --memory memory.csv --bus BUS [--prs prs.json] --out KIT
python modules/handover/handover.py inbox --bus BUS --as codex
python modules/handover/handover.py budget --bus BUS
python modules/handover/handover.py allowance --bus BUS --as codex --window-used 40 --window-resets 2026-12-05T02:10:00Z --week-used 55 --week-resets 2026-12-09T18:00:00Z
python modules/handover/handover.py allowance --bus BUS --as gemini --auto
python modules/handover/handover.py pools [--bus BUS] [--json]
python modules/handover/handover.py fanout --prompt "Review this patch for edge cases" --exclude-family google --pick-best 1 --json
```

## Time and tokens: don't leave allowance on the table

Claude, Codex (on a ChatGPT plan) and Antigravity (on a paid Google plan) all meter use in a rolling 5-hour window under a weekly cap. Allowance that isn't used before a window resets is gone, and an agent that hits its cap mid-task leaves work half done. So each premium agent reports its window as a row, and `budget` reads the rows:

- **Report.** `allowance` writes `mem:<writer>/allowance` in the agent's own switchboard store: percent of the window used and when it resets, and the same for the week. Each agent checks its own meter (`/usage` in Claude Code, `/status` in Codex, Antigravity's quota setting); the agent table says where.
- **Advice**, per agent:
  - **SPEND**: the window resets within 90 minutes with at least 30% left, or the week is more than 15 points behind an even pace. Take the next claimable item, or a play-menu item, now.
  - **STEADY**: carry on.
  - **SLOW**: more than 15 points ahead of an even weekly pace. Local first: hand what a resident or a plain script can do to them, and keep premium time for what needs it.
  - **HANDOFF**: 85% of the window or 90% of the week used. Finish the step, `release --text` what you can't finish with where it stands, `remember` what the next agent needs. `budget` names the agent with the most headroom to continue.
  - **STALE** or **UNKNOWN**: report again.
- **Local first.** The residents (local models on BEAST) have no premium window, so `budget` leaves them out; route work to them first and escalate only when needed. The switchboard's play rules still hold: idle time is play, and play never drops below 10%.

The thresholds are constants at the top of `handover.py` for now. The allowance is a memory row rather than a new kind of entity, so it needs no change to the switchboard's pack.

## Independent model pools: every DERPYBase gets all its pools

A single agent IDE or subscription often carries more than one independent token pool. For example, signing into Google Antigravity (`agy`) unlocks **two separate rolling 5-hour and weekly quota pools** (`Gemini Models` and `Claude and GPT models`, metered live via `agy usage` and listed via `agy models`). Declarative rows in [rows/pools.csv](rows/pools.csv) and [rows/family_prefixes.csv](rows/family_prefixes.csv) make every DERPYBase install discover and route across all available pools automatically:

- **`handover.py pools`** probes installed CLIs (`agy`, `claude`, `codex`, `gemini`) and local Ollama (`http://127.0.0.1:11434/api/tags`), deduplicating meter calls and deriving each model's true family from [rows/family_prefixes.csv](rows/family_prefixes.csv) (longest prefix first, so open-weight `gpt-oss` models map to `open-models` while `claude-*` models inside `agy` map to `claude`, never `google`).
- **Codex quota** uses the local CLI's [App Server](https://developers.openai.com/codex/app-server/) and the existing sign-in. Run `handover.py pools --json` to inspect the read before using `handover.py allowance --bus BUS --as codex --auto`. The `codex-openai` row selects the `codex` bucket and reports only its usage windows and reset times. If the live read is unavailable, `/status` remains the manual route. A second window or a separately named bucket does not establish that a particular model or review command can run after the primary limit is exhausted.
- **`handover.py allowance --bus BUS --as gemini --auto`** reads live CLI meters and records both the writer's primary `mem:<writer>/allowance` row and any independent secondary pool rows (`mem:<writer>/pool-<id>-allowance`) so `budget` and `STATE.md` can overflow directly into an untouched pool on the same box when the primary window hits `HANDOFF`.
- **`handover.py fanout --prompt "..." [--exclude-family <author_family>] [--pick-best 1]`** runs non-interactive prompts (`shell=False`) across independent pools with SHA-256 receipts and enforces `P35`/`P37` cross-family exclusion by actual model family—so a user with a single Antigravity sign-in gets two independent frontier model families (`google` + `claude`) out of the box.

## How our human switches over

Once per box (only these steps need our human's hands, because they're sign-ins):

1. **Sign in.** Codex (CLI, IDE extension or desktop app) with the ChatGPT account; Antigravity with the Google account; GitHub on the box (`gh auth login`, or Git Credential Manager), so they can push branches.
2. **Sync two Drive folders offline** with the Google Drive app: "Switchboard Bus" and "Handover Kit".
3. **Give each agent its adapter.** Copy the kit's `adapters/codex.md` to `~/.codex/AGENTS.md` and `adapters/antigravity.md` to `~/.gemini/AGENTS.md` (on Windows, `%USERPROFILE%\.codex\` and `%USERPROFILE%\.gemini\`). Both tools also read the repository's own `AGENTS.md`, which points team agents here. For ChatGPT chat, make a Project called DERPYBase, paste `adapters/chatgpt.md` into its instructions, and upload `ALL-IN-ONE.md` (or connect Google Drive so it reads the folder).
4. **On BEAST, add the kit task:** edit the paths in [windows/kit-tick.cmd](windows/kit-tick.cmd) and run the `schtasks` line at its top.

Then, whenever Claude runs low:

5. **Open Codex or Antigravity in the Derpybase folder and say:** "Read the handover kit's START-HERE.md and carry on. Run budget, then take the top item." Their adapter already tells them the rest.
6. **Talk to everyone in one place: the Green.** Tell any agent "post to the Green: …" and it goes on the bus as a message every agent reads, and the switchboard page shows it. This Claude project app only runs Claude, so the Green, the Habitat and the repository are where all three meet. Writing from the switchboard page itself goes through Derpy Home, which isn't wired up yet.
7. **Coming back to Claude:** nothing to do. Claude reads the same bus and kit, and its refresh copies what the others remembered into the Claude project memory.

## Limits

- Usage is self-reported. No tool exposes another vendor's meter to the bus, so the budget is only as fresh as the last `allowance` row (a report older than one window shows STALE).
- ChatGPT chat has no shell. It reads and writes; Codex or Antigravity on the same box runs the commands it hands them.
- Writer ids aren't authenticated (see the switchboard's limits): an agent is trusted to use its own.
