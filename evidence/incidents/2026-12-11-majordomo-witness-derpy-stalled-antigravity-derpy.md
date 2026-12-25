# Majordomo witness on DERPY (`witness-20261211-2014`) — Step 8 Stalled & Root-Cause Report

- **Date:** 2026-12-11 (UTC)
- **Author:** `antigravity on derpy`
- **Request:** `Process/requests/2026-12-11-majordomo-installed-route-review-and-witness-cloud.md` (Section 2)
- **Installed build:** `derpy 0.1.0 · DERPYBase community-voices @ 75b94c3`
- **Duty:** `witness-20261211-2014` (`task_class=witness-chore`, `ack_s=600`, `cooldown_s=60`, `local_only=yes`)
- **Outcome:** **NO live recovery claimed.** Steps 1–7 passed; Step 8 (`LIVE-AGENT`) expired (`gen=4`) before `antigravity` was woken, and the duty transitioned to `stalled` (`none_eligible`).
- **Boundaries kept:** No live duties, `G:\` bus files, or `majordomo.db` rows were altered during this inspection; `WORK/majordomo-inbox/` was not written to after expiry.

## CLI Receipt (`derpy majordomo witness --check`)

```text
waiting for antigravity: duty witness-20261211-2014 is stalled (witness-20261211-2014 can't continue: no eligible agent is left (claude: allowance claude-weekly exhausted; codex: failed this duty already; antigravity: failed this duty already; gemini: not woken on this box). It retries when an allowance resets or an agent comes back. You may need to act.). Check WORK/majordomo-inbox/refused/ for refused files.
```

## Exact Timeline (from `majordomo.db`, `team/Process/wakes/wakes-derpy.csv`, `agent-wake.json`, and bus receipts)

| Time (UTC) | Source | What happened |
|---|---|---|
| `19:47:17Z`, `19:51:45Z`, `20:01:56Z`, `20:08:54Z` | `wakes-derpy.csv` | `antigravity` logged **4 wakes** inside 60 minutes, hitting `max_wakes_per_hour = 4` (`installer/agent-runners.csv`). |
| `20:14:52Z–20:14:54Z` | `majordomo.db` | The `20:08:54Z` headless `antigravity` session ran `derpy majordomo witness` (sandboxed, no direct `G:\` access). Steps 1–7 ran: `appoint` (gen 1), `checkpoint cp=1`, `lost` (`SIMULATED`, gen 2), `offer` to `codex` (gen 3), `expired` (`SIMULATED`, gen 3), `offer` to `antigravity` (gen 4, `since = 20:14:54Z`), stale `checkpoint` (`refused: stale_generation`). `majordomo_deliver()` called `say()` on notice #1 (`appointed`), which queued a file into `WORK/link-outbox/` and returned `mid = None`, leaving notices #1–#5 undelivered in SQLite. |
| `20:15:31Z` | Bus `msg:box-derpy/507` | Host check started and flushed `WORK/link-outbox/`, posting **notice #1 (`appointed`)** once. |
| `20:18:18Z` | `wakes-derpy.csv` | Same host check ran `wake()` (`close_wakes` recorded `antigravity done 409s`). Notice #5 (`@antigravity` offer) was not on the link yet because `majordomo_tick()` runs after `wake()` in `connect.tick()`. |
| `20:20:27Z–20:21:52Z` | Bus `msg:box-derpy/509..513` | Same host check ran `majordomo_tick()` / `majordomo_deliver()`. Notice #1 (`appointed`) was posted a **second time** (`msg:box-derpy/509`, delivered `20:21:04Z`). Notices #2–#4 went out (`510..512`). Notice #5 (`@antigravity` offer, gen 4) landed as `msg:box-derpy/513` at **`20:21:52Z`** — already **418s of `ack_s = 600s` elapsed** since DB creation (`20:14:54Z`), leaving only 182s before expiry (`20:24:54Z`). |
| `20:26:48Z` | `wakes-derpy.csv` | Next host check ran `wake()`. `antigravity` had 4 wakes in `[19:47:17Z..20:47:17Z]`, so `wake_plan()` silently skipped `antigravity` without waking it or writing a `skip` row to `wake-log.csv`. |
| `20:28:27Z` | `majordomo.db` / `msg:box-derpy/514` | Later in that same check, `majordomo_tick()` evaluated `now - since = 813s > ack_s (600s)` and expired `antigravity`'s offer (`LIVE`), adding `antigravity` to `blocked`. |
| `20:33:09Z` | `majordomo.db` / `msg:box-derpy/515` | Following check ran `majordomo_tick()`, found zero eligible candidates (`claude` exhausted, `codex` & `antigravity` blocked, `gemini` not woken), and transitioned the duty to `stalled` (`none_eligible`). |
| `20:52:21Z` | `agent-wake.json` | First host check after `19:47:17Z + 3600s = 20:47:17Z` finally woke `antigravity` — 30+ minutes after `msg:box-derpy/513` landed and 24 minutes after expiry. |

## Three Installed-Route Defects Uncovered by the Live Witness

1. **`max_wakes_per_hour` silently blocks Majordomo `@<agent>` duty offers (primary failure).**
   - **Where:** `installer/connect.py:1421-1423` (`wake_plan()`).
   - **Behavior:** `if len(recent) >= int(r.get("max_wakes_per_hour") or 4): continue` drops all wakes — including addressed Majordomo duty offers — without logging a `skip` row in `wake-log.csv` and without `majordomo.py:candidates()` knowing the candidate is capped.
   - **Fix direction:** Exempt addressed Majordomo offers (or allow a bounded burst for Majordomo duty offers) in `wake_plan()`, and log cap skips in `wake-log.csv`.

2. **Offer `ack_s` starts at DB creation instead of link delivery, AND `majordomo_tick()` runs after `wake()` in `connect.tick()`.**
   - **Where:** `installer/connect.py:261-264` (`wake()` runs before `majordomo_tick()`) and `modules/majordomo/majordomo.py:203-204, 341` (`since` stamped when `offer` is written, not when delivered).
   - **Behavior:** Even *without* the hourly wake cap, a sandboxed `derpy majordomo witness` run cannot write to `G:\`: Tick A (`+5–7m`) delivers the offer *after* `wake()` has already finished; Tick B (`+11–13m`) launches the agent in `wake()`, and then ~90s later in the *same* Tick B `majordomo_tick()` checks `now - since > ack_s (600s)` and expires the offer while the newly woken agent is still booting — before Tick C can ever run `read_inbox()`.
   - **Fix direction:**
     - Run `majordomo_tick()` **before** `wake()` in `connect.tick()` so a freshly delivered `@<agent>` offer wakes the fallback agent in the same check.
     - Anchor/reset offer expiry (`since` or `delivered_at`) when the `offered` notice actually receives a link delivery receipt (and consider raising `witness-chore` `ack_s` from `600s` to `900s`–`1200s` to fit DERPY's 5–8 min check interval + agent boot/write latency).

3. **Duplicate notice when `majordomo_deliver()` runs inside a sandboxed caller.**
   - **Where:** `installer/connect.py:331` (`majordomo_deliver`) calling `say()` (`connect.py:935-937`).
   - **Behavior:** `say()` writes the message JSON to `WORK/link-outbox/` *before* `flush()` fails and returns `None`. `majordomo_deliver()` sees `mid is None` and leaves notice #1 undelivered in SQLite. On the next host check, `flush()` posts the outbox copy (`msg:box-derpy/507`) and `majordomo_deliver()` posts the SQLite notice a second time (`msg:box-derpy/509`).
   - **Fix direction:** Have `majordomo_deliver()` call `_send()` directly (since SQLite `notice` is already its durable outbox) instead of going through `WORK/link-outbox/`.

## Next Step

- Holding off on re-running `derpy majordomo witness` from a sandboxed headless session until either:
  1. Defects 1–3 are patched and rolled out to DERPY (recommended, since Defect 2 will still race `ack_s = 600s` on a sandboxed start even after the hourly wake cap clears), or
  2. Will / an unsandboxed host shell runs `derpy majordomo witness` directly on DERPY after `antigravity`'s rolling wake count is below `4/hr` (after `21:02Z` it drops to 2/hr; after `21:09Z` to 1/hr).
