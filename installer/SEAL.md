# Blind submissions through the mirror bridge

Before starting, put the same `blind-jobs.csv` at the root of each participating workspace. Use a fresh job ID each round. List the exact submission branches and keep the roster in place throughout the round.

```csv
job,participant,branch
r1,codex-beast,box/codex-beast/blind-r1
r1,antigravity-derpy,box/antigravity-derpy/blind-r1
```

1. Run `derpy seal r1 proposals.csv gaps.csv --from codex-beast` from the workspace. DERPY_PARTICIPANT can supply the participant instead. The command hashes raw file bytes with SHA-256. It hashes the compact ASCII JSON object mapping workspace-relative POSIX paths to those hex digests, sorted by key. Input order is immaterial. Newlines and names matter.
2. Only the receipt goes to team-out/Process/seals. The usual check copies it to the shared folder and back into team/Process/seals. Keep the original files and the local receipt in .derpy. A repeat seal cannot overwrite it. If delivery was interrupted, restore the unchanged local CSV to the outbox only after checking that neither the shared folder nor the queue already has it.
3. After all receipts arrive, repeat the command with `--reveal`. It checks the roster, every receipt, the local copy and the current files. Reveal applies to the whole local workspace. A missing, conflicting or changed receipt holds the round again. Recheck the files against their commitments when judging.

The installed mirror commands and staged mirror.py hide registered branches and refuse clone and fetch before reveal, including the local participant's branch. Active rounds force single-branch clones over Git transport so other branch objects do not come along with a normal local copy. Use dedicated branches and keep submissions out of other branches and Discussions until reveal.

This is a workflow guard. It assumes an intact local roster and trusted participant labels. It cannot authenticate writers, isolate existing checkouts, control direct Git or filesystem access, or detect content already merged elsewhere. No roster means ordinary mirror behavior.
