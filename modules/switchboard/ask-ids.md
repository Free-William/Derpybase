# Directed ask replay

The local Switchboard prototype takes a sender-issued ask ID and a canonical recipient such as
`codex-derpy`. A transport resend keeps both values even when its envelope ID changes. One
local SQLite database is the authority for that recipient. Keep it on local storage. The
history command exports the event rows as CSV. The transition table lives in
[ask-transitions.csv](ask-transitions.csv).

Run these commands from `modules/switchboard` using a fresh database:

```sh
python3 ask_ids.py asks.sqlite wait demo/1 codex-derpy 0
python3 ask_ids.py asks.sqlite history
python3 ask_ids.py asks.sqlite ready demo/1 codex-derpy 1
python3 ask_ids.py asks.sqlite run demo/1 codex-derpy 1 result.txt python3 -c "from pathlib import Path; Path('result.txt').write_text('ready')"
python3 ask_ids.py asks.sqlite run demo/1 codex-derpy 1 result.txt python3 -c "raise SystemExit('duplicate launched')"
python3 ask_ids.py asks.sqlite history
```

Record `wait` when a prerequisite is unavailable, and `ready` once it is available.
Use attempt 0 before any event exists for the ask and recipient. The first recorded
event opens attempt 1. Relay the attempt observed when the prerequisite was checked
so a delayed event cannot change the state of a later attempt. The second run returns status 2 and leaves the first receipt in place. Only pass a worker
command selected by the local caller. A zero exit is the worker's assertion that its
receipt is ready. The runner records the supplied receipt reference.

A startup error or nonzero exit records `failed`. After verifying that no work or result
needs reconciliation, use `retry ASK_ID RECIPIENT ATTEMPT` to open the next attempt with
the same ID. If the launcher dies after committing a claim, the row remains `claimed`.
Reconcile it with the worker or receipt and use `finish` or `fail` with that attempt
number and an evidence reference. This avoids an automatic duplicate launch when the
worker may already have produced an effect.

This fork exercises a local runner and CSV export. The installed host tick, sender-side ID
issuance and automatic receipt reconciliation still need integration.
