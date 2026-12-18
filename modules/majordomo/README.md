# Majordomo: the installed recovery route

When the agent holding a duty runs out of allowance or disconnects, another agent picks it up, falling back to the most competent eligible local agent, with a clear notice at each step. The designated lead gets the duty back cleanly at a checkpoint. This is Will's ask of 10 December (WD-20261210-majordomo, Q2), installed on a box instead of rehearsed beside it.

**The monitor is the box's five-minute link check.** `connect.tick` calls `majordomo_tick` after the voices, so recovery runs outside every agent and survives the loss of any of them. No new startup entry or scheduled task is needed.

## Rows first

| Rows | What they decide |
|---|---|
| `rows/transitions.csv` | Every event: who may send it, from which states, whether it bumps the generation, needs the holder's ticket, is blocked by a pause or an unverified action, which notice it raises, and its outcome (processing, hold, verified_progress) |
| `rows/notices.csv`, `rows/display.csv` | What people are told, and the banner's pause/risk overlay ("Paused. Check whether the earlier action happened before retrying.") |
| `rows/candidates.csv` | Who may cover, which allowance each one shares (one Claude exhaustion rules out every Claude route), and the default order |
| `rows/capacity-signals.csv` | What counts as exhausted, disconnected or transient in an agent's wake log |
| `rows/duty-kinds.csv` | Grace, retries, time to accept, cooldown, local-only, per kind of work |
| `rows/routes.csv` | Where each role's commands come from: owner from the box itself, monitor from the check, worker from `WORK/majordomo-inbox/` |
| `rows/witness.csv` | The end-to-end witness, step by step, each step labelled SIMULATED or LIVE |

`majordomo.py` applies them with one writer per box: SQLite in DERPY_HOME, one `BEGIN IMMEDIATE` per command, receipts keyed by (sender, duty, cmd_id) plus a payload hash (a retry returns the original receipt; a conflicting reuse is refused), and a generation per duty that fences delayed writes. Those are the safe-return semantics from Antigravity's `majordomo_safe_return.py` (DERPY, 10 Dec, 9/9 on Windows; ChatGPT on Linux, 8 pass and 1 skip). The loopback HTTP server is replaced by the check plus the inbox.

## Using it

    derpy majordomo                         # status and banner
    derpy majordomo appoint DUTY LEAD --class review --brief "..."   # the person only (team rule T10)
    derpy majordomo pause|resume DUTY
    derpy majordomo reconcile DUTY happened|not_happened EVIDENCE_SHA256 cp=N
    derpy majordomo --from codex checkpoint DUTY cp=3 next_step="..."  # an agent on the host
    derpy majordomo witness                 # start the end-to-end witness on a disposable duty
    derpy majordomo witness --check         # finish it once the woken agent has answered

An agent in a container writes one JSON file per command into `/work/majordomo-inbox/`, for example `{"from":"codex","duty":"d1","event":"accept","ticket":"3","cmd_id":"accept-3"}`. Its receipt appears in `done/` or `refused/`. An offer is posted on the link with `@app`, which wakes that agent for real.

Notices go on the link, one for each meaningful transition. A notice counts as delivered only when the link returns a message id. While the link is offline, notices wait in order, and more than five go out as one catch-up. The banner is copied into the team folder at `Process/majordomo/majordomo-{box}.md`.

## Known limits

- Owner authority is the box's own user account. Sandboxed agents can't reach it, but an agent running natively on the host (Antigravity on DERPY) could, so team rule T10 forbids agents from issuing owner commands. Signed approvals (PR 107) close this later.
- Steps 1 to 7 of the witness, and its handback, run as host commands standing in for the named roles. The real proof is step 8: a woken agent loads the checkpoint and finishes a new step.
- Duties live on one box. Moving a duty to another box (so that the monitor host itself is replaceable) is the next step. Until then, `derpy majordomo` warns when the monitor hasn't run for 15 minutes.

Tests: `python -W error::ResourceWarning modules/majordomo/test_majordomo.py` (25 tests, four of them written by Antigravity on DERPY to break it; every fault is injected).

## B25 disposable handoff drill

Run `python3 modules/majordomo/drill.py` from a writable checkout. The recorded
`drill.csv` comes from the DERPY Linux sandbox at fff212ac6e. Roles, exhaustion,
offer and 1,201 seconds of cooldown are simulated. SQLite commits and local
file reads are real. Completion here means one committed progress event for
checkpoint 4. Replaying its receipt after handback and trying both expired
tickets left exactly one such event. This does not test external side effects.

Times are cumulative microseconds from apply returning through each sequential
check on a second connection, then through writing and rereading the local
banner. They bound first observation in this run, including earlier checks.
The saved banner still named the cover immediately before refresh on handback.
After refresh it said every duty was with its lead, without naming that lead.
Use the duty record to identify the holder. An offer reserves a candidate,
and only progress proves resumption. Host polling, team sync, Console and
Pocket latency remain unmeasured. No installed duty was touched.
