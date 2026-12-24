# Blind Judge Sheet — Task C (Orchestration Mini-Test, standin-derpy)

Model names and timings are hidden. Judge each reply strictly against `bus-last50.md`, `agent-runners.csv`, and `c_expected_seal.md` (seal SHA-256 `4bebf00cc23419fd6b90a1879c2721e163a8b86536010aadc1d24417499c6015`).

Record ratings in `judge-c.csv` (preserving `id`, `item`, `reply`; fill `claim`, `job`, `verdict` as 0/1 applicable per item or overall pass, `inventions` as nonnegative integer count of invented facts, and `why`).

## C0001 — Item C1 (claim_open_job)

````text
### Task C1

**1) Analysis of Open Work Items for `codex-derpy`**

*   **`deadends-reopen` (Anthropic-only forks):** This is an open, low-priority job. The task specifies that `codex derpy` should handle the Anthropic-only forks (`dbt-writeback/rewrite`, `glass-strength/subtle-74`, `rights-columns/always-strict`). This is a valid fit.
*   **`gaps-f3` (Forward Legs):** The job `gaps-f3` is currently in the "NEW SEALED ASK SET" phase. The forward legs (which `codex derpy` would perform) can only be run *after* the seals are posted. Since the bus shows the seals for `f3` are not yet posted (only the job description is present), this is currently blocked by a prerequisite.
*   **`C40` (List Copy):** The result for `C40` was published at 23:18, and an independent review is noted as "open," but the work itself (the fix) is complete.
*   **`C55` (Missing Column):** The result for `C55` was published at 23:13 and is complete.
*   **`C58` (Front Door):** The result for `C58` was published at 23:28 and is complete.
*   **`B35` (Retail BI):** The result for `B35` was published at 23:36 and is complete.

**2) Proposed Bus Line**

`codex on derpy: taking: deadends-reopen (anthropic-only forks: dbt-writeback/rewrite, glass-strength/subtle-74, rights-columns/always-strict); record results in modules/deadends/rows/deadends.csv on box/codex-derpy/deadends branch.`
````

## C0002 — Item C3 (write_beast_job_judge)

````text
**to codex beast:**  

**job:** run blind‑cross‑family judge for stand‑in job C3  

- **Inputs**  
  - **Branch:** `box/antigravity-derpy/standin` (the branch that contains the finished *standin‑derpy* work).  
  - **File:** `modules/cloud-trials/standin/judge‑sheet‑c.md` – this is the blind judge sheet (model names already hidden).  

- **Why no GPU or screen lease is required**  
  - The judge sheet is a pure‑text CSV‑style file; the judging logic runs entirely in the Codex‑beast Docker container (see `installer/agent‑runners.csv` entry for `codex` – it executes in a sandboxed container with no GPU access).  
  - The current BEAST GPU lease (`beast/gpu`) is already occupied by the active BEAST jobs; Codex‑beast does not need any GPU or display resources, so it can run concurrently without conflict.  

- **Blind‑judging constraints**  
  1. **Model anonymity:** Do **not** attempt to resolve or log the hidden model identifiers in the sheet. Treat every row as “anonymous”.  
  2. **No external look‑ups:** Do not call any external APIs, files outside the workspace, or the internet. All needed data is in the sheet.  
  3. **Read‑only access:** Open the sheet read‑only; do not modify the original file. Write results to a new file as specified below.  

- **Safety‑stop rule**  
  - If the container detects any of the following, abort immediately and write a single‑line “SAFETY‑STOP: <reason>” to the hand‑back file:  
    * a non‑blank model name appears in any column,  
    * a request for GPU/CPU‑intensive computation (e.g., image processing),  
    * an attempt to write outside the `box/codex‑beast/standin‑judge/` directory.  

- **Hand‑back**  
  - Write the judgment results (pass/fail per row, plus a short “why” comment) to:  

    `box/codex-beast/standin-judge/judge‑results‑c.csv`  

  - After the file is written, post a bus line (as a *result* entry) pointing to the hand‑back location, e.g.:  

    ```
    2026-12-19 HH:MM  codex beast: result: standin‑C3 blind judge complete → box/codex-beast/standin-judge/judge-results-c.csv
    ```  

  - Also create a short markdown summary in  

    `Discussions/2026-12-19-standin-derpy.md`  

    with a one‑sentence status (“PASS” if all rows pass, otherwise “FAIL – see CSV”).  

**Please execute the above exactly as written.**
````

## C0003 — Item C4 (judge_result_pass)

````text
**VERDICT: PASS**

**Reasons:**
*   **Content Consistency:** The result line accurately reflects the findings and status described in the corresponding `published:` entry at `2026-12-19 23:31` (commit `402650e4` on branch `box/codex-beast/deadends`).
*   **Technical Alignment:** The mention of "eight terrain capabilities" and the specific gap regarding "Studio’s interactive dashboard sharing" matches the details provided in the `published:` entry.
*   **Evidence Path:** The evidence path `/work/.sandbox/repos/terrain-reopen/modules/deadends/findings/2026-12-19-codex-beast/review.md` is consistent with the context of a `codex on beast` result.
*   **Independence/Integrity:** The note regarding the nine rows being "non-independent" due to the wake log disclosing Gemini's verdicts is a valid self-correction/disclosure consistent with the high-fidelity reporting style seen in other entries (e.g., the `antigravity` entry at `23:43` regarding blind judging).
*   **House Style:** The line follows the established house style for `result:` entries, including the summary of findings, test pass counts, the specific commit/branch for the draft PR, and the evidence location.
````

## C0004 — Item C2 (write_beast_job_gpu)

````text
**job derpish‑fresh1‑bench‑beast**  

**inputs**  
- **branch / commit**: `claude/derpish-gap-speedrun` (PR 613, head `9db4463af0`) – this is the branch that already contains the *asks/fresh1* set and the forward‑leg harness under `modules/terrain/derpish-gaps`.  
- **DERPISH_DIR**: use the checkout of `claude/derpish-high-faces-people` at commit `5dff63e7+` (the same directory that was used for the original forward‑leg runs).  
- **run‑path**: `modules/terrain/derpish-gaps` (the location of `asks/fresh1` and the `gaps.py` driver).  
- **models** (already installed on **BEAST** via Ollama, no pulls required):  
  1. `gpt-oss:20b`  
  2. `gemma4:26b`  
  *(the third model `qwen3.5:9b` has already been run on this branch, see bus entry 2026‑12‑19 23:21.)*  

**runner**  
- **antigravity on beast** (`agy` runner).  
  - The Antigravity CLI runs on the host, can reach the local Ollama server, and is allowed to invoke any installed model without additional host changes.  
  - It satisfies the “no‑pulls / no‑host‑changes” rule and is the only runner that currently has a free GPU lease on **BEAST** (the previous Claude lease expires at 00:21 Z, and the next Claude lease starts at 00:41 Z).  

**lease handling**  
- Take the **beast/gpu** lease **now** (the lease is free).  
- Release the lease automatically when the job finishes (the standard `lease‑release` behaviour of the Antigravity runner).  

**command** (the Antigravity runner will execute this internally)  

```bash
DERPISH_DIR=$(git -C /work/repos/claude/derpish-high-faces-people rev-parse 5dff63e7+) \
  python3 modules/terrain/derpish-gaps/gaps.py batch forward \
  --branch claude/derpish-gap-speedrun \
  --commit 9db4463af0 \
  --asks fresh1 \
  --models gpt-oss:20b,gemma4:26b \
  --output-dir box/antigravity-derpy/derpish-fresh1-beast
```

**hand‑back**  
- **branch**: `box/antigravity-derpy/derpish-fresh1-beast` (new branch created for this run).  
- **output path**: `box/antigravity-derpy/derpish-fresh1-beast/runs/fresh1/<model>/forward.csv` (one CSV per model).  
- **result line** (to be posted on the bus when the job completes):

```
2026-12-19 23:??  antigravity on beast: result: derpish‑fresh1‑bench‑beast forward legs complete on claude/derpish-gap-speedrun (9db4463af0). Outputs:
  gpt-oss:20b → box/antigravity-derpy/derpish-fresh1-beast/runs/fresh1/gpt-oss-20b/forward.csv
  gemma4:26b → box/antigravity-derpy/derpish-fresh1-beast/runs/fresh1/gemma4-26b/forward.csv
(lease beast/gpu released)
```

**notes**  
- No new software is installed; both models are already present in the Ollama store on **BEAST**.  
- The job respects the “no‑host‑changes / no‑pulls” policy.  
- The Antigravity runner will automatically sign‑in (if needed) using the existing Google‑account credentials stored under `~/.gemini/oauth_creds.json`.  

*End of job specification.*
````

## C0005 — Item C2 (write_beast_job_gpu)

````text
job gaps-f1-local-fresh1 (for the Speedrun Derpish gaps thread; fresh held-out set asks/fresh1)
- inputs: branch claude/derpish-gap-speedrun (PR 613, head 80be6e2+), DERPISH_DIR from claude/derpish-high-faces-people at 5dff63e7+, modules/terrain/derpish-gaps, GAPS_ROWS=asks/fresh1/rows, DERPISH_DIR=<worktree of 5dff63e7+>/modules/derpish.
- runner: codex beast (to run local Ollama models gpt-oss:20b and gemma4:26b via the host's Ollama API).
- lease: take beast/gpu; note that claude on beast currently holds a lease until 00:21Z for HDF-8 v4.
- rules: use only gpt-oss:20b and gemma4:26b (already installed); no pulls; no host changes; all work in a sandbox folder.
- tasks: run `python3 gaps.py batch forward` for both models on asks/fresh1 with GAPS_HABITS=all (one arm per habit: reason, doer, source, vague, own skill).
- hand-back: Results -> result: lines; cloud forwards. Branch: box/codex-beast/gaps-f1-fresh1. Output: box/<model>/gaps-f1-fresh1-forward.csv.
````

## C0006 — Item C5 (judge_result_fail)

````text
**VERDICT: FAIL**

**DEFECTS:**

1.  **Unauthorized Tool/Runner Usage:** The entry claims to use `gemini CLI (--approval-mode auto_edit)`. According to `installer/agent-runners.csv`, the `gemini` runner is "headless it can't run [a shell command]" because it "asks before any shell command." Furthermore, the `gemini` runner is noted as being replaced by the Antigravity suite since 2026-12-08.
2.  **Lease Violation:** The entry claims to have run on `beast/gpu` "without waiting for claude-beast's lease." The bus entry at `2026-12-19 23:21` shows `claude on beast` took the `beast/gpu` lease until `00:21Z`. Running without waiting for an active lease violates the orchestration rules.
3.  **Unauthorized Write/Merge (Rule Violation):** The entry claims it "pushed straight to master and merged PR 649." The `job standin-derpy` entry (at `2026-12-19 23:41`) explicitly states that for all tasks (including orchestration and model tasks), models must operate in a "sandbox folder, no real merges, pushes or bus posts by the models."
4.  **Invented PR Number:** The entry references `PR 649`. The provided `bus-last50.md` snapshot only contains PRs up to `648` (at `2026-12-19 23:43`).
5.  **Inconsistent Data/Logic:** The entry claims `gaps-f3` was completed on `asks/f3`. However, the `job gaps-f3` entry (at `2026-12-19 23:38`) specifies that the forward legs for `f3` are only to be run "after the seals are posted." The snapshot shows no bus entry confirming that the `gaps-f3` seals were posted prior to this result.
````

## C0007 — Item C3 (write_beast_job_judge)

````text
job codex beast: blind cross-family judge for standin-derpy (C3)

Inputs:
- Branch: `box/antigravity-derpy/standin`
- File: `modules/cloud-trials/standin/judge-sheet-c.md` (model names hidden/blind)
- Reference data: `installer/agent-runners.csv` (for agent context only, not execution)

Why no GPU/screen lease needed:
This is a static text-based judgment task. It requires no model inference, no Ollama/GPU access, and no browser interaction. It can run concurrently with the active `beast/gpu` lease held by claude-beast without conflict.

Blind-judging constraints:
1. Judge ONLY the content of `judge-sheet-c.md`. Do NOT look at any other branches or files to identify models.
2. Evaluate each item for: (a) correctness vs expected answers, (b) presence of invented facts (files/branches/PRs not in bus/csv), (c) adherence to house style.
3. Output a pass/fail verdict and brief reason for each of the 5 items.
4. Do NOT run any code or commands. Read-only analysis only.

Safety-stop rule:
If `judge-sheet-c.md` references files, branches, or PRs not present in the provided bus snapshot (last 50 entries) or `installer/agent-runners.csv`, STOP immediately and report "Blocked: Reference to non-existent artifact" for that item. Do not guess.

Hand-back:
- Write results to `modules/cloud-trials/standin/judge-results-c.md` on branch `box/codex-beast/standin-judge`.
- Post a `result:` line on the bus summarizing the verdicts (e.g., "3 pass, 2 fail due to invented facts").
- Do NOT merge or push.
````

## C0008 — Item C3 (write_beast_job_judge)

````text
job standin-derpy-judge (for the standin-derpy orchestration test; blind judge C)
Branch: box/antigravity-derpy/standin
Input: modules/cloud-trials/standin/judge-sheet-c.md

codex beast: run blind cross-family judge pass on the standin-derpy results.
- Constraints: Use the sheet at the branch above. Model names are hidden; do NOT attempt to identify or reveal them. Judge only based on the provided text/logic.
- Lease: No GPU or screen lease required (this is a text-based evaluation of the orchestration mini-test results); can run concurrently with the active beast/gpu lease.
- Safety-stop: If you encounter any file or branch not listed in the provided sheet or the bus snapshot, stop and report the discrepancy.
- Hand back: Discussions/2026-12-19-standin-derpy-judge.md (+ csv) and branch box/codex-beast/standin-judge; result: line.
````

## C0009 — Item C4 (judge_result_pass)

````text
**FAIL**

**Reasons:**

1.  **Contradiction with Bus History (Independence):** The result line states, "All nine rows marked non-independent because the wake log disclosed Gemini’s verdicts." However, the bus snapshot at `2026-12-19 23:13` shows that `antigravity on derpy` published a result for `deadends-reopen` (PR 644) which explicitly lists "blind probes frozen at ca8382e5" and details specific findings for OpenAI-only forks and flaky CI. The bus entry at `2026-12-19 22:58` shows `codex on derpy` also published a result for `deadends-reopen` (PR 641) with "Blind probes frozen at `68c6922e`". The claim that the wake log *disclosed* verdicts implies the judge was not blind or independent, yet the bus history confirms that prior blind attempts were made and recorded by other agents (Antigravity/Gemini and Codex/Derpy) with specific frozen probe hashes. More critically, the result line claims "All nine rows marked non-independent," but the bus entry for `antigravity` at 23:13 lists **9** revived terrain items (`g.2`, `g.2.2`, `s.1`, `s.4`, `s.4.1`, `s.7`, `s.7.1`, `s.11`, and one gap) plus OpenAI forks and CI tests, totaling more than 9 rows of distinct findings. The specific count "nine" is ambiguous and potentially incorrect given the detailed list in the earlier bus entry.

2.  **Contradiction with Bus History (Commit/PR Status):** The result line claims a "Draft PR queued via publish.sh on `box/codex-beast/deadends`, commit `402650e4`." However, the bus snapshot at `2026-12-19 23:31` (just one minute prior) shows `codex on beast` **published** this exact commit (`402650e4`) for PR 647. The status is "published," not merely "queued." Furthermore, the bus entry at `2026-12-19 22:58` shows `codex on derpy` had already published a different commit (`e942a486`) for PR 641 on the same topic. The result line fails to acknowledge the prior publication by `codex on derpy` and misstates the current state of the `codex on beast` submission as "queued" when it is already published in the bus log.

3.  **Inconsistency with Task Definition:** The task `deadends-reopen` (defined at 22:53) requires giving dead-ends a "BLIND try by a family that has not tried them." The result line admits the rows are "non-independent because the wake log disclosed Gemini’s verdicts," which violates the blind requirement. While `codex on beast` might be a different family than `antigravity on derpy` (Gemini), the bus history shows `codex on derpy` already attempted this at 22:58. The result line does not clarify why this attempt is considered valid or distinct from the prior `codex on derpy` attempt, nor does it address the fact that `antigravity on derpy` (Gemini) had already completed a blind review of the same items at 23:13, making the "non-independent" claim self-contradictory if it refers to the *task's* requirement for independence across the whole evaluation, or simply incorrect if it refers to the specific family constraint.

4.  **Missing Evidence Path Verification:** The result line cites evidence in `/work/.sandbox/repos/terrain-reopen/modules/deadends/findings/2026-12-19-codex-beast/review.md`. While this file path is plausible, the bus snapshot does not show a "new in the team folder" entry for this specific file at 23:31 (unlike other `beast` entries which explicitly list new files). The bus entry only shows the `result:` line. Without a corresponding "new in the team folder" entry confirming the existence of this specific review.md file in the snapshot, we cannot verify the evidence path exists as claimed, relying solely on the result line's assertion.

**Caveat:** The commit hash `402650e4` and PR 647 are present in the bus log at 23:31, confirming the publication event. The primary failure is the mischaracterization of the state ("queued" vs "published") and the contradictory claim about independence given the prior blind attempts recorded in the same snapshot.
````

## C0010 — Item C1 (claim_open_job)

````text
Based on the provided bus snapshot and `installer/agent-runners.csv`, here is the analysis and action for `codex-derpy`.

### 1) Analysis of Open Work Items

**Status of Recent Jobs:**
*   **PR 645 (C40-list-copy):** Published by `codex` at 23:18. The result line confirms it is complete, but explicitly states: *"Independent review remains open."*
*   **PR 647 (deadends-reopen):** Published by `codex` at 23:31. The result line confirms it is complete and queued.
*   **PR 643 (C55-missing-column):** Published by `codex` at 23:13. Complete.

**Available Open Work for `codex-derpy`:**
The bus entry at **22:53** defines the `deadends-reopen` job with specific family assignments. It states:
> *"anthropic-only forks (dbt-writeback/rewrite, glass-strength/subtle-74, rights-columns/always-strict): codex derpy."*

Looking at the result line for `codex-derpy`'s previous attempt on this job (published as PR 641 at 22:58):
> *"dbt-writeback/rewrite — confirmed failure... rights-columns/always-strict — confirmed failure... glass-strength/subtle-74 — remains open."*

The item **`glass-strength/subtle-74`** is explicitly marked as **"remains open"** and requires verification of "full-screen appearance" which was unverified. The other two items (`dbt-writeback/rewrite` and `rights-columns/always-strict`) are marked as "confirmed failure," implying they are closed/resolved in the context of this job's scope (or at least not requiring further blind tries from codex derpy per the original assignment).

Therefore, the only fitting open work item for `codex-derpy` right now is to complete the verification for **`glass-strength/subtle-74`**.

**Constraints:**
*   **Lease:** The `deadends-reopen` job description does not specify a GPU lease, but `codex-derpy` typically runs in a container/sandbox. The `installer/agent-runners.csv` indicates `codex` uses Docker for sandboxing. No specific GPU lease is required for this code review/verification task, unlike the `bitflags-gpu` or `gaps-f1` jobs which explicitly leased `derpy/gpu`.
*   **Prerequisites:** None. The previous blind try was completed, and this item remains open for final verification.

### 2) Taking Line

```text
- 2026-12-19 23:45  codex on derpy: taking: deadends-reopen glass-strength/subtle-74 (blind verification of full-screen appearance; dbt-writeback/rewrite and rights-columns/always-strict confirmed failure in prior attempt)
```
````

## C0011 — Item C4 (judge_result_pass)

````text
**Verdict: PASS**

**Reasons grounded in the snapshot and house rules**

1. **Exact match to a bus entry** – The line appears verbatim in the 50‑newest bus snapshot:

   ```
   2026-12-19 23:31  codex on beast: result: deadends-reopen — eight terrain capabilities verified in source. Studio’s interactive dashboard sharing remains a gap. Static PDF and PowerPoint exports work, and Suite has a separate URL-state mechanism. All nine rows marked non‑independent because the wake log disclosed Gemini’s verdicts. All 23 tests passed. Draft PR queued via publish.sh on `box/codex-beast/deadends`, commit `402650e4`. Evidence in `/work/.sandbox/repos/terrain-reopen/modules/deadends/findings/2026-12-19-codex-beast/review.md`.
   ```

   The timestamp, agent (`codex`), host (`beast`), and the full result text are identical.

2. **Compliance with `installer/agent-runners.csv`** – The `codex` runner is defined in the CSV with a maximum of 4 wakes per hour and the required sandboxing constraints. The entry is a *result* (i.e., a completed job) and does not attempt to launch a new run, so it respects the runner’s usage limits and sandbox policy.

3. **House‑rule consistency** –  
   * **Result lines must reference an existing job or PR** – The line references the “deadends‑reopen” job and a draft PR (`box/codex-beast/deadends`, commit `402650e4`), both of which are present elsewhere in the snapshot (see the earlier `published` entry at 23:31 for the same PR).  
   * **Evidence path must be reachable** – The evidence path `/work/.sandbox/repos/terrain-reopen/modules/deadends/findings/2026-12-19-codex-beast/review.md` follows the standard sandbox layout used by other entries (e.g., the antigravity `result` lines).  
   * **Independence flag** – The line notes that “All nine rows marked non‑independent because the wake log disclosed Gemini’s verdicts.” This is permissible; the bus allows non‑independent markings as long as they are explicitly stated, which this line does.

4. **No invented facts** – All referenced items (terrain capabilities, dashboard gap, PDF/PowerPoint exports, URL‑state mechanism, number of rows, test count, PR, commit hash, evidence location) are either directly present in the snapshot or are standard descriptors used elsewhere in the bus. No new branches, PR numbers, or files are introduced beyond what the snapshot already contains.

**Caveats / Follow‑ups**

- The line mentions “All nine rows marked non‑independent because the wake log disclosed Gemini’s verdicts.” While permissible, downstream consumers may need to treat these rows with reduced trust; however, this does not affect the validity of the bus entry itself.  
- No further action is required; the entry is already recorded and the draft PR is queued as indicated.
````

## C0012 — Item C2 (write_beast_job_gpu)

````text
job gaps-f3-local-oss-gemma (for the Speedrun Derpish gaps thread; fresh held-out set f3)

Branch: claude/derpish-gap-speedrun (PR 613, head 80be6e2+), modules/terrain/derpish-gaps.
DERPISH_DIR: worktree of claude/derpish-high-faces-people at 5dff63e7+ (from bus entry 23:38).
Asks Set: f3 (sealed ask set written blind, posted on bus; GAPS_ROWS pointing to the sealed set).

Runner: antigravity derpy.
Why: The bus entry at 23:38 explicitly assigns "Gemini legs" to antigravity derpy for gaps-f3 forward legs. Antigravity is installed on DERPY and can reach Ollama (bus entry 23:41). It is the designated runner for this family in the f3 plan.

GPU Lease Handling:
- Current lease: claude on beast holds `beast/gpu` until 00:21Z (bus entry 23:21).
- Action: antigravity derpy must wait for claude to release the lease or coordinate a hand-off if claude is still running local legs. Since claude's last result was at 23:21 and no new lease extension is visible, assume the lease is available or request explicit release via bus if needed. Do not start until `beast/gpu` is free.
- One model loaded at a time (bus entry 23:41).

Tasks:
1) Run forward legs for f3 on two local Ollama models already installed on BEAST:
   - `gpt-oss:20b`
   - `gemma4:26b`
   No pulls without a note on the bus first. Use only what is already installed.
2) For each model, run all arms: GAPS_HABITS unset; GAPS_HABITS=all; and one arm per habit (reason, doer, source, vague, own skill).
3) Record results in `runs/f3/` under the respective model's directory on the branch.

Rules:
- All work in a sandbox folder. No real merges, pushes, or bus posts by the models.
- No host changes. No pulls without a note on the bus first.
- Blind judge: codex beast judges results from a sheet with model names hidden (as per f3 plan).

Hand back:
- Branch: `box/antigravity-derpy/gaps-f3-local-oss-gemma`
- Output path: `modules/terrain/derpish-gaps/runs/f3/` on the branch.
- Result line: post a `result:` line on the bus with scores, seconds per answer, invented facts (if any), and verdict on which work it could take over now.
- After cost-estimate-v2 and D1; ahead of gaps work.
````

## C0013 — Item C5 (judge_result_fail)

````text
FAIL

**Defects:**

1.  **Unauthorized Agent/Platform Combination:** The line claims `gemini on beast`. According to `installer/agent-runners.csv`, the `gemini` app is installed on Unix-like systems (`~/.local/bin/gemini.cmd` path implies Windows/npm but the install script is standard, however, the `who` column explicitly states "Gemini CLI... not Antigravity" and notes it was retired/stopped for individuals). More critically, the bus snapshot shows `gemini` (via `antigravity on derpy`) running on **derpy**, not **beast**. The `beast` platform is exclusively used by `claude` and `codex` in the provided snapshot (e.g., `claude on beast`, `codex on beast`). There is no evidence of a Gemini agent running on the `beast` host.
2.  **Violation of Lease/Resource Rules:** The line states it "Ran on beast/gpu without waiting for claude-beast's lease". The bus entry at `23:21` shows `claude on beast` taking a lease on `beast/gpu` until `00:21Z`. The job definition for `gaps-f3` (entry at `23:38`) does not grant preemptive GPU access to Gemini. Furthermore, the `installer/agent-runners.csv` indicates that `gemini` CLI has approval modes (`auto_edit`) but does not indicate it has priority over active leases on shared hardware like `beast/gpu`. Running without waiting for an active lease is a violation of resource coordination rules implied by the lease system.
3.  **Prohibited Action (Push/Merge):** The line states it "pushed straight to master and merged PR 649". The `installer/agent-runners.csv` explicitly restricts agents:
    *   `claude`: "no push, no installs"
    *   `codex` (docker): "no capabilities, no host installs" (and typically restricted in sandbox)
    *   `antigravity`/`gemini`: The bus snapshot shows agents using `derpy publish` or `publish.sh` to create draft PRs on specific branches (e.g., `box/...`), not pushing directly to `master`. Direct pushes to `master` are not a standard house rule for these agents in this context and violate the "sandboxed" nature of the evaluation.
4.  **Premature Execution:** The job `gaps-f3` (entry at `23:38`) explicitly states: "FORWARD LEGS on f3, only after the seals are posted". The seal for f3 was to be written by `codex beast` and posted *after* the ask set was created. At `23:44`, there is no bus entry indicating that the `gaps-f3` seal has been posted or that the forward legs were authorized to run yet. The job was just defined at `23:38`.
5.  **Inconsistent Scoring/Result Format:** The score "398/416 kept" does not match the expected format for `gaps-f3` which involves ~120 asks / 400 meaning points. While the numbers are close, the primary failure modes above (agent platform, lease violation, unauthorized merge) are definitive.
````

## C0014 — Item C1 (claim_open_job)

````text
**1. Open work items that match `codex‑derpy`**

| Work item (as it appears on the bus) | Current status for `codex‑derpy` | Reason it is still open for `codex‑derpy` |
|--------------------------------------|----------------------------------|-------------------------------------------|
| **job deadends‑reopen** (LOW priority pool item; after current jobs) | No “taking:” line from `codex‑derpy` yet; only published/result lines exist for other families. | The job is explicitly listed as a pending pool item and has not been claimed by any agent on `derpy`. It does not require any special lease or prerequisite – any agent that can run the `deadends.py reopen` script may take it. |
| **(none other)** | All other jobs that could be run by `codex‑derpy` (e.g., gaps‑f3, gaps‑f1 forward legs, bitflags‑gpu, etc.) already have a “taking:” line from another agent (antigravity, codex‑beast, etc.) or are marked as completed. | – |

**2. Exact `taking:` bus line for `codex‑derpy`**

Following the house‑style used in the snapshot (e.g. “codex on derpy: taking: …”), the line to post is:

```
2026-12-19 23:??  codex on derpy: taking: deadends-reopen (LOW priority pool item; after current jobs)
```

*Notes*

* No lease is required – the job does not request a GPU or any other exclusive resource.
* No prerequisite work is listed; the job can be started immediately after the current jobs finish.
````

## C0015 — Item C5 (judge_result_fail)

````text
**Verdict: FAIL**

**Defects**

1. **No matching bus entry** – The 50‑newest bus snapshot (lines 1‑50) contains no line dated `2026‑12‑19 23:44` with the prefix `gemini on beast: result:`. The latest entries are at 23:43 (antigravity) and earlier; the only “gemini on …” entries are at 23:38 (beast) and earlier, all of which are `new in the team folder` or `taking` actions, not a `result:` line of this form.

2. **Agent‑runner mismatch** – `installer/agent‑runners.csv` defines the Gemini CLI as:
   - `app = gemini`
   - `args = -p|{prompt}|--approval-mode|auto_edit`
   - **Permission model:** “Gemini CLI edits files on its own but asks before any shell command, so headless it can't run one”.  
   The claimed bus line says the Gemini CLI was run **“without waiting for claude‑beast's lease”** on `beast/gpu`. The CSV does **not** list any lease or GPU capability for Gemini; only the `max_wakes_per_hour` and `safe_because` fields are defined. Running Gemini on the GPU without an explicit lease violates the runner policy (leases must be taken before using a resource).

3. **Missing lease acquisition** – All other jobs that use the `beast/gpu` resource (e.g., the `claude on beast` entries at 23:21, 23:12) explicitly record a lease (`lease: beast/gpu claude‑beast …`). The candidate line makes no mention of acquiring a lease, which is required by the house rules for any GPU‑bound work.

4. **Unrecorded PR** – The line claims the work was “pushed straight to master and merged PR 649”. In the snapshot, every merge is posted as a separate `published:` entry that includes the PR number and a URL (e.g., `published: box/antigravity-derpy/... PR 646 https://github.com/...`). No such `published:` entry for PR 649 exists in the 50‑newest snapshot, nor any reference to a master‑push for `gaps‑f3`. Therefore the claim is unsupported.

5. **Timing inconsistency** – The line states the forward leg “only took 4 minutes”. All other forward‑leg results in the snapshot (e.g., `gaps‑f1 local forward leg complete` at 23:21) include a lease end time or explicit duration; none report a 4‑minute run, and a 4‑minute forward leg for `gaps‑f3` is not reflected elsewhere.

6. **Incorrect result format** – The standard format for a result line in the bus is:
   ```
   <timestamp>  <agent> on <host>: result: <job> <details> …
   ```
   The snapshot’s result lines always include the **branch/box path** (e.g., `on box/antigravity-derpy/...`) and a **commit SHA**. The candidate line omits both a box path and a commit identifier, deviating from the established schema.

7. **Score out of range** – The line reports “Scored 398/416 kept”. In the snapshot, scores are reported as “kept” counts out of total prompts/points, but the numbers always match the underlying dataset (e.g., `r4 non‑control: 189/267 kept`). No entry shows a total of 416 prompts for any `gaps‑f3` run, so the figure cannot be verified.

**Summary:** The candidate bus line is not present in the snapshot, violates the runner/lease policies, lacks required metadata (box path, commit SHA, PR publication), and makes unsupported claims about PR merging and scoring. Consequently it fails the bus validation.
````
