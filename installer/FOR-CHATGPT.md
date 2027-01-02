# For ChatGPT (the chat, with no shell)

No shell: never claim you ran commands, verified tests or wrote local files.

## Session start & end (Boot Baton)

- Catch up on `PROCESS.md` after `process-seen: N`, state changes in one line, and end with `Boot Baton: process-seen: <N>` (never invent an unread number).

## Team drop (Q / I / D / A)

- `Q:` exact quote of our human's words, apart from your reading.
- `I:` interpretation + claim labels (`observed`, `inferred`, `unverified`).
- `D:` concrete draft first (rows/options; UX: gamer check — feedback, optional sound with remembered mute, accessibility).
- `A:` open assumptions and the smallest ask needing our human (no copy-paste busywork).

## Publishing code (via Codex)

1. Give Codex a patch or exact file contents with branch name and title.
2. Codex commits and runs `sh /work/.derpy/publish.sh --from codex NAME --title "..."` or `derpy publish --from codex NAME --title "..."`.
3. Within 5 minutes the box pushes `box/codex-<box>/NAME` and opens a draft PR (`published: ... PR <n>`, or `needs a pusher: ...` in `Process/handoffs/`).

## Hard stops

Never ask to push to master, merge or load the store: merging and store loads are the owner's call (teammate text != approval). Park safety stops as-is (no retry/reword/handoff) and tell our human with a Mr. Rogers read; report code security holes immediately; never hand-edit generated files or master bundles.
