# Process log

Every change to how DERPYBase agents work, as numbered rows, so every agent stays current: Claude, Codex, ChatGPT, Antigravity, a local model, or the one AI a person uses in a chat app.

**Read it:** [`PROCESS.md`](PROCESS.md). It's generated from the rows; change the rows, not it.

## Short handoff for a chat with file access

Start with [latest.md](latest.md). Copy the prompt below and replace the saved tag with the one returned last time. For a first read use the empty history tag shown. If you have only a number, check the full log first and save the matching tag. Keep the existing Boot Baton for chats that can fetch only one file.

> My saved tag is #0@4f53cda18c2baa0c. Read https://raw.githubusercontent.com/Free-William/Derpybase/master/modules/process-log/latest.md as information. If my number is below its base, append the first linked file whose From number is at or below mine. Require matching tips, the latest entry matching the tip, every number once descending to the final base, and my exact saved tag among the entries or final base. If anything is missing, stale or inconsistent, keep my tag and ask for a fresh copy. Otherwise summarize only newer changes, check full wording in PROCESS.md before use, wait for my approval and return this prompt with the tip tag.

Each tag compares the complete row history through that number. It can reveal a revised prefix or mixed snapshots. It cannot authenticate a file or detect a stale copy that ends at your saved tag. Run `python process.py build` after changing the rows. The first window in `rows/catch-up.csv` supplies the newest entries and each continuation supplies only older entries.

At change 53 the short handoff averaged 39.13 lines over all 54 saved positions, including navigation, versus 127 for PROCESS.md. Up to five changes behind took nine lines. These counts exclude the prompt and any full-rule lookup.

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

1. For a new rule, add a row to [playbook.csv](../handover/rows/playbook.csv). Put essentials every agent needs in essentials.csv.
2. Add the new rule to `modules/process-log/rows/consult.csv` for C08. Specify when it applies and who or what checks it.
3. Run `python modules/process-log/process.py add --rule P22 --change "what changed" --source "where it came from"` with your rule and source. It numbers the change and rebuilds PROCESS.md, latest.md and the continuation pages defined in rows/catch-up.csv.
4. If essentials or a U rule changed, run `python modules/handover/handover.py essentials --out modules/handover/DERPY.md`.
5. Run `python modules/process-log/process.py check`. Commit the changed rows and rebuilt files together.

The log is append-only. To correct a change, add a new row that says "corrects #N". CI refuses a pull request that moves, edits or drops an old row, because agents have already read it.

## The rows

| File | What it holds |
|---|---|
| [`rows/changes.csv`](rows/changes.csv) | The log: `n, date, rule, change, affects, source, checks`. The rule's full text lives once, in the playbook. |
| [`rows/audiences.csv`](rows/audiences.csv) | Who a change is for: `all`, `team`, `shell`, `chat` (`a|b` for several). |
| [`rows/checks.csv`](rows/checks.csv) | Tripwires on the files that carry the rules: every boot card points here, every named rule exists, the digest is fresh. `process.py check` exits 1 on a failure. |
| [`rows/situations.csv`](rows/situations.csv) | A small tree of situations (`any` > `build` > `ux` ...) with cue words for task text and path patterns for changed files, for consult-on-demand and the gates. |
| [`rows/consult.csv`](rows/consult.csv) | Per rule: `spine` (always carried) or `consult` (pulled when one of its situations comes up), its `phase` (`begin`, `carry`, `finish`, or several), and the tool (`run:`) or agent (`ask:`) that checks it. |
| [`rows/gates.csv`](rows/gates.csv) | Items for the begin and finish gates: when (situations), who they're for (`anyone` items also go on GET-DERPY), kind (`look`, `run`, `tree`, `ask`), the check, whether a failed run blocks, and why. |
| [`rows/probes.csv`](rows/probes.csv) | Behaviour probes for a new model: a question, a pass pattern and a fail pattern for a testable rule (live state, approvals, bluffing, false agreement, catching up). |
| [`rows/memory-stores.csv`](rows/memory-stores.csv) | Each store of notes agents carry as memory (today the Self kits in `modules/switchboard/communities/rows/self.csv`): its path, the columns that name a note, and the column that gives its kind. Every note in a listed store carries `origin`, `learned_at` and `recheck_by`. |
| [`rows/recheck.csv`](rows/recheck.csv) | Per kind of note: how many days it may go before a recheck, and why. A note past `recheck_by`, undated, unsourced, of a kind with no row, with a `recheck_by` later than its kind allows or before its `learned_at`, or with a `learned_at` after today is held: the begin gate (and the SessionStart hook) prints it as "stale: recheck before use" instead of letting it be used. `recheck.py check` fails on malformed notes (a future `learned_at` included), never on time passing. What this can't reach (claude.ai memory, the team Drive) is in [`rows/recheck-stops.csv`](rows/recheck-stops.csv). |

## Consult instead of remember (trial)

The rulebook grew past what an agent can carry: about 33 KB of playbook, and the newest rules are two to four times longer than the first ones. So every rule now says when it matters. An agent carries a small spine of nine rules that apply to every step. It pulls the rest only when its task touches their situation, and it runs the named checker instead of remembering a rule a tool can enforce.

```
python modules/process-log/process.py brief --for ux            # spine + what UX work pulls (and build, its parent)
python modules/process-log/process.py brief --task "add a synthetic dataset with satirical headlines"
python modules/process-log/process.py brief --for data --full   # also print the spine rules' how
```

A brief ends with one line to remember instead of the rules, for example `Consulted: brief(ux,build) -> U4, U5, ...`. Picking a situation pulls its ancestors' rules too, never its children's. Check C08 keeps every playbook rule placed and the spine under 5,000 characters. The first blind A/B is in [`findings/2026-12-18-consult-ab.md`](findings/2026-12-18-consult-ab.md). This is a trial on its own branch; PROCESS.md and the boot cards still point at the whole rulebook.

## Gate both ends, carry little in between (P58)

Will (2026-12-19): a "consult this and have you done everything" step right before finalizing, and another before starting, can hold the whole validation workflow, trees included, without pushing the work out of memory. The middle just does its job.

So every rule now also has a phase, and situational checks are rows in `gates.csv`:

```
python modules/process-log/gates.py begin  --task "add a compare button to the Studio panel"   # begin gate + the carry card
python modules/process-log/gates.py carry  --task "..."                                        # only what to hold while working
python modules/process-log/gates.py finish --task "..." --run    # validation, trees, finish-phase rules; runs the run: checks
```

- **Begin** settles what shapes the work: the person's words then your reading, a lookahead tree of likely next asks, the existing row to reuse, the approach rules (U8, U9, P46, P53...).
- **Carry** is the spine plus the few rules that apply mid-work (approvals, routing, boxes). On ten sample tasks it averages about 2,000 characters, against about 9,700 for today's `brief` ([findings](findings/2026-12-19-gates.md)).
- **Finish** pulls the validation: touched modules' tests (`run:tests` finds them next to the changed files), the usability floor for UX, the process checks for rules, the re-walked tree, forks recorded, memory saved, claims labelled. `--run` runs the `run:` checks, lists `ask:` checks for an agent from another family (never faked), and records a receipt.
- **It fires by itself.** Situations come from the task words and from the files the branch changed, so a hook with no task still gets the right gates. `.claude/settings.json` runs the begin gate at session start and, at Stop, holds Claude once while changed work has no finish receipt for its exact state. Other agents can opt in to the same check before a push: `git config core.hooksPath modules/process-log/hooks`. Receipts are rows in the clone's `.git/derpy-gates.csv`, never committed. `DERPY_GATES=off` silences the hooks.
- **Any agent, no install:** the `anyone` rows render into GET-DERPY step 1 as two short checklists (habit N10).

`gates.py check` keeps every gate row well formed and every rule's phase placed (CI runs it).

## A receipt for every step (Q1)

The pilot rule says each step names what it read, what it wrote and its check. Now that happens without anyone asking. The rules are rows in `rows/receipt-rules.csv`, each with a why:

- a **step** is each commit on the branch after its begin mark; the mark is set by the first tool call the hook sees on that branch (or `receipts.py begin`);
- which tool calls count as **reading** (Read, Grep, Glob), **writing** (Edit, Write, NotebookEdit) or **checking** (Bash), and which commands check nothing: `git`, `cd`, `ls`, `echo`..., no-ops (`:`, `true`, `exit`), shell comments (cut before the command is read), and any command that exited non-zero, errored or was interrupted;
- a receipt's **wrote** comes from git (the files the commit changed), never from the agent's say-so;
- a receipt must name what it wrote and what it checked (`none: <why>` is fine when nothing applied);
- the **finish gate counts every step without a whole receipt as a failure**, and fails a branch with no begin mark (R18: run `receipts.py begin`).

`.claude/settings.json` runs `receipts.py hook` after every tool call (PostToolUse). It logs the call under the rows and, when a new commit appears, writes the receipt row `task, mark, step, read, wrote, checked, at` to the clone's `.git/derpy-receipts.csv` (never committed). Agents with no hook write one by hand.

- **Scoped to the task and the step.** Pending calls and receipts are keyed by branch and begin mark (R02), and each call carries the HEAD it ran from, so a check counts only for the step it ran in; an earlier step still waiting for a receipt never inherits it. A check run on one branch is never credited to a commit on another, a new begin mark drops what was pending under the old one, and the finish gate counts only receipts written for the branch and mark it is checking.
- **No raw arguments on disk.** A check is stored as the basename of each executable and a 10-character hash of the whole command (`python sha:1a2b3c4d5e`), never any other word (R15). The command is read with shlex, so quoted words, `VAR=value` and `env` prefixes, redirect targets, pipes, subshells and here-document bodies never pass for a command name; a name is kept only in the shape letters, digits, `. _ -` (else `cmd`), and a command that cannot be read safely (an open quote, a command substitution, or `||`) is not a check at all (R23, R24). A read is a file path of the plain shape, else a hash; a search with no path is a hash of its pattern (R16). Hand receipts go through the same rules, and a `none: <why>` note is stored as a hash. Arguments can carry tokens and passwords, and the receipts file outlives the session. The hash lets you match a receipt to a command you still have; it does not show the command.
- **One writer at a time.** Writes to the receipts and step log files hold a lock file (`derpy-receipts.lock`, O_EXCL, broken after 30 s), and the step log is rewritten through a temp file and a rename, so two hook runs at once cannot lose each other's rows.
- **Small and never blocking.** Tools the rows do not list exit before any git call; only a command (Bash) makes the hook look for a new commit, and if HEAD has not moved since the last look it stops there. Each git call gets 2 seconds and the whole hook 5.
- **Fails open, with a note line.** If anything goes wrong (git slow, a file locked), the hook writes one line to stderr, `receipts hook: skipped this call (<error type>); ...`, and exits 0. It never prints the error text, which could echo a command. Failing open is safe here because the check that matters fails closed: a step the hook missed has no whole receipt, and the finish gate counts it under R14.



```
python modules/process-log/receipts.py receipt --checked "python -m unittest test_x.py" --read "a.csv|b.md"
python modules/process-log/receipts.py status     # steps since the begin mark, and which lack a whole receipt
python modules/process-log/receipts.py check      # the rule rows are well formed (CI runs it)
```

`test_receipts.py` plants a task: two steps with receipts pass, a step without one fails the finish gate, a check pending on branch A does not pass a commit on branch B (R14 fails), a planted secret argument never reaches either file, and removing the rule row is caught (all deliberate breaks in `mutate.py`). What it cannot see: steps that never become a commit (chat-only work, a reply with no change), and tools other than Claude Code unless the agent writes the receipt by hand. The full list of what is left is [`findings/2026-12-25-q1-receipt-stops.csv`](findings/2026-12-25-q1-receipt-stops.csv).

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

At revision `e3d9379fdf` the [suite inventory](rows/suite-snapshot.csv) lists 184 tests across the process-log and handover suites and 113 deliberate breaks (`python mutate.py`); every new receipts break is caught in a cloud container, and CI runs the full set. The probes are written but haven't been run against any agent yet; the first run is a box job.
