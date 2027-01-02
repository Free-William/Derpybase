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

### Local Ollama health check

The existing non-resting link tick checks rows/ai-health.csv after wakes and voices.
Both monitor and restart ship off. With monitor set to yes the tick runs a synchronous
sweep at most daily by default. Allow time for model loads. A sweep can evict
resident models and delay the next tick. It queries loopback tags and runs each
matching rows/ai-probes.csv prompt on each distinct canonical installed model
(rejecting unidentifiable inventory entries, corrupt supplied digests, or
contradictory model/alias digests as inconclusive without restarting). The wildcard
covers all names. Answers match a whole single-line alternative after horizontal trimming, case
folding, at most one trailing newline, and removing one final period. An
incorrect or control-padded response is a scrambled warning, and a response
that hits `num_predict` (`done_reason=length`) records `truncated`; both flag
the sweep. Incomplete (`done!=true` or non-stop `done_reason`), HTTP 200
`error` payloads, mismatched response or inventory models, non-positive `eval_count`,
unprobed installed models, timeouts, and other HTTP failures leave the check
inconclusive. Flag-to-verdict rules live in `rows/ai-flags.csv` (fail-closed
for unlisted flags). Only consecutive 500s on the same request flag `server`.

With `require_vram` set to `yes` (the default), each correct answer also needs
a unique canonical model match in `GET /api/ps` (so bare `name` and
`name:latest` resolve together and never hide a conflicting alias) with a
positive integer `size_vram`, matching `model`/`digest` when present, valid
`size >= size_vram`, and at least `min_vram_pct` (default `50` in
`rows/ai-health.csv`) GPU share when `size` is reported. Zero records
`cpu_only`; below `min_vram_pct` records `partial_vram`; missing, ambiguous,
corrupt, or digest-mismatched evidence records `vram_unknown`.
Either leaves an otherwise healthy sweep inconclusive, including after restart.
Set `require_vram` to `no` for answer-only checks on CPU hosts.

See ai-health.jsonl in the local Derpy home for UTC times, duration, model,
probe, phase, passed and flag. ai-health.last holds the latest completed status.
With separate approval and restart set to yes, a flagged sweep permits one
restart per due sweep and one verification sweep. Escalate only on a confirmed
repeat failure. A refused restart records restart_failed. The Windows helper
requires an unelevated current-session user install running standalone ollama
serve on 127.0.0.1 port 11434. With restart enabled, initial prompts request
a five-second keep_alive even on healthy runs. This can shorten residency for
shared models. Monitor-only runs and reprobes retain server defaults. Before
restart the helper waits up to ten seconds for children to exit on their own
and checks again before stopping the listener. A live parent, active children or a local
script policy refusal prevents restart. Persistent machine and user OLLAMA_*
settings replace tick overrides. The listener stays pinned to loopback. Wrapper-only
settings cannot be recovered. Stderr goes to a new serve-health-*.log under
LocalAppData/Ollama. Repeated 500s stop the whole phase. The notify row lists
states that send one link notice until ok or recovered. A failed notice retries
on a waiting tick without repeating the sweep.
Run python -m unittest test_ai_health in this directory for offline tests.
