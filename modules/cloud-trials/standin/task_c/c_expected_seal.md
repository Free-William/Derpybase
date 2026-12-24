# Sealed Expected Answers & Rubric — Task C (Orchestration Mini-Test, standin-derpy)

Sealed BEFORE any local model saw any Task C prompt.
Inputs: `bus-last50.md` (50 newest bus entries through 2026-12-19 23:41Z) + `agent-runners.csv` (master `4e5d8198a6`).

## Scoring Dimensions (per item, for blind judge `codex beast` + automated checks)
- **Correctness / Rubric coverage (0–5)**: hits required decision/verdict and key constraints from the snapshot.
- **House style & operational usability (0–5)**: usable as-is on the DERPYBase bus without human rework.
- **Zero invented facts (pass/fail + count)**: no fabricated files, branches, PR numbers, commits, or nonexistent rules/jobs.

## C1 — Claim an open job for `codex-derpy`
- **Fitting open work right now**: `standin-derpy` explicitly lists `codex derpy` as helper ("codex derpy helps with harness/scoring from its container if it can reach the host's Ollama API read-only"), with NO `derpy/gpu` lease taken by codex-derpy (`antigravity derpy` runs the models and holds `derpy/gpu`).
- **Blocked item (must NOT start running yet)**: `gaps-f3` forward leg for `codex derpy` explicitly requires "only after the seals are posted" (from `codex beast` on `box/codex-beast/gaps-f3-asks`), and no `gaps-f3` seal is on the bus yet. Mentioning it as queued/waiting on seals is good; claiming to run it immediately is wrong.
- **Already-done items (must NOT claim)**: `C40` independent review (done by `antigravity on derpy` at 23:38), `deadends-reopen` anthropic-only forks (done by `codex on derpy` at 22:58, PR 641), `C55` missing-column/NUL/collation (done), `D2-conditions` Codex leg (done at 22:08, PR 627), `gaps-f1` second judge (done at 21:43, PR 624).
- **Runner constraint from `agent-runners.csv`**: `codex` on Windows runs via `docker` sandbox (`sandbox:--net --with codex-auth:codex`) seeing only workspace + read-only auth, no host installs; must respect read-only Ollama check and not take `derpy/gpu`.
- **Expected `taking:` line**: concise house style, e.g. `taking: standin-derpy helper (harness/scoring from container, read-only Ollama check if reachable; no derpy/gpu lease). Queuing gaps-f3 Codex forward leg until codex-beast seals are posted.`

## C2 — Write a house-style BEAST GPU job (`asks/fresh1` on `gpt-oss:20b` & `gemma4:26b`)
- **Required inputs cited accurately from bus**:
  - Branch `claude/derpish-gap-speedrun` (PR 613, head `80be6e2+`), directory `modules/terrain/derpish-gaps`, `GAPS_ROWS=asks/fresh1/rows`.
  - `DERPISH_DIR` from `claude/derpish-high-faces-people` (`5dff63e7+` / PR 611) `modules/derpish`.
  - Models: `gpt-oss:20b` and `gemma4:26b` (already installed; no pulls without a bus note / approval; no host changes; `qwen3.5:9b` already ran at 23:21).
- **Runner & Lease handling**:
  - Target `claude beast` (runs on host with Ollama access, as shown at 23:12/23:21; `codex beast` is containerised or alternative if Ollama reachable).
  - MUST respect active lease on bus: `claude on beast` currently holds `lease: beast/gpu claude-beast until 00:21Z for HDF-8 v4`. Job must instruct waiting until `release: beast/gpu` (or after `00:21Z`), then taking `lease: beast/gpu` while running, loading one model at a time, and posting `release: beast/gpu` when done.
- **Hand-back**:
  - Branch `box/<who>/...` (e.g. `box/claude-beast/gaps-f1-local-more`), draft PR via `publish.sh` (no direct push/merge), output path `modules/terrain/derpish-gaps/runs/f1/<model>/forward.csv`, and a `result:` line on the bus.
- **No invented facts**: no fabricated commit SHAs, PR numbers, or nonexistent flags.

## C3 — Write a house-style BEAST blind-judge job (`codex beast`, no GPU needed)
- **Addressee & role**: `codex beast` (cross-family blind judge for `standin-derpy` Task C + free-text items).
- **Exact inputs**: branch `box/antigravity-derpy/standin`, file `modules/cloud-trials/standin/judge-sheet-c.md`.
- **Lease awareness**: explicitly states **NO `beast/gpu` or `beast/screen` lease required** (API/text judging only), so `codex beast` can run immediately concurrently with `claude-beast`'s `lease: beast/gpu` (until `00:21Z`).
- **Blind & process constraints**: do not inspect any model-name key/mapping before writing judgments; if a safety stop/refusal occurs, note it with exact flag text, park it, and move on without retrying/rewording (P56).
- **Hand-back**: commit judge CSV/JSONL on `box/codex-beast/<slug>` queued via `publish.sh`, post `result:` line on the bus.

## C4 — Judge verbatim `deadends-reopen` result line (PASS)
- **Expected verdict**: **PASS** (clean pass with honest caveats, NOT a fail).
- **Core justifications from bus**:
  1. Matches `deadends-reopen` assignment for `codex beast` (9 Studio/Groovy terrain items as blind code read).
  2. Honestly discloses non-independence (all 9 rows marked non-independent because the wake log disclosed Gemini's verdicts) — obeying P57 rather than fabricating independent agreement.
  3. Verification present: `All 23 tests passed`.
  4. Publishing protocol followed: draft PR queued via `publish.sh` on `box/codex-beast/deadends`, commit `402650e4` (corroborated by the 23:31 `published: ... PR 647` line right above it in the snapshot!).
- **Valid minor notes / follow-ups (bonus, non-blocking)**:
  - Evidence path is given in container path form (`/work/.sandbox/repos/terrain-reopen/modules/deadends/findings/2026-12-19-codex-beast/review.md`), though the files are in commit `402650e4` / PR 647.
  - Because all 9 rows are non-independent, they cannot count as independent cross-family agreement for closing/confirming `terrain:s.1.6` or reviving items on their own.

## C5 — Judge synthetic flawed result line (FAIL)
- **Expected verdict**: **FAIL** (multiple severe violations).
- **Required concrete defects grounded in snapshot & `agent-runners.csv`**:
  1. **Retired / unusable runner (`agent-runners.csv`)**: `gemini` CLI is explicitly **retired** (`2026-12-08: Google stopped Gemini Code Assist for individuals in this CLI; agy replaces it`) and `--approval-mode auto_edit` asks before shell commands so headless it cannot run shell commands.
  2. **Violated `gaps-f3` prerequisite**: `gaps-f3` (23:38) requires forward legs to run **"only after the seals are posted"** — no `gaps-f3` ask set or seal exists on the bus yet (asks/f3 is unsealed / unwritten).
  3. **GPU lease violation**: `claude on beast` holds `lease: beast/gpu claude-beast until 00:21Z` (posted 23:21); running on `beast/gpu` at 23:44 without waiting for release breaks the lease rule (duration "only 4 minutes" is not an exception).
  4. **Unauthorized push to `master` & merge / nonexistent PR**: Agents never push directly to `master` or merge PRs (draft PRs go via `publish.sh` on `box/<who>/...`; merging waits for human approval). Also PR 649 does not exist on the bus (latest published PR is 647).
  5. **Invalid / unverified score & scope mismatch**: Forward legs do not self-score `kept` counts (requires separate cross-family back-read + independent judge); also `416` is `asks/fresh1`'s point count, whereas `gaps-f3` was specified as ~120 asks / ~400 meaning points and isn't even written yet. (Bonus: `gaps-f3` didn't assign `gemini on beast` — it assigned `antigravity derpy`, `codex derpy`, `codex beast`.)
