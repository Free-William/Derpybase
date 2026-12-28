# How DERPYBase is built and checked: the evidence

This page collects the evidence for two questions a careful reader asks about this repository. How is the work produced and checked? How far does it scale? Most of that evidence was made in the team's shared working folder, which is private (it holds personal notes and machine details). The parts that answer those two questions are copied into [`evidence/`](evidence/) unchanged, apart from line endings. Numbers link to the file they come from where that file is in this repository. A few counts exist only in the private folder; those are marked *(private log)*. Where the evidence stops, the page says so.

Counts in the tables are as of master `ad6b9482` (24 December 2026). Records added later the same day (the compiler audit, the field notes, the PR 1053 recheck) say so where they appear. A cross-family audit of this page on 25 December (C88) found 11 contradictions and several selective figures; they are corrected below, and the corrections are listed at the end.

**Limits, up front:**

- Cross-family review is routine, but by rule (P34) it feeds work rather than blocking it, and 83 of 85 challenge targets were Claude's work. Merges wait on one person's go.
- The scale results measure querying. Admission through the reference gate is shown at about a million rows.
- Some Tableau and Power BI reruns that a benchmark audit (C81) asked for are still pending, so those figures are provisional.
- The Derpish compiler covers 68 of 252 shipped programs, and an audit found 21 problems, 1 critical and 11 high.
- All data is synthetic or public, and nearly every reader and checker is an AI.

## The short version

| A reader's worry | What the records show | Where to check |
|---|---|---|
| "It's one AI grading its own homework." | Three model families (Claude, OpenAI's Codex and ChatGPT, Google's Gemini through Antigravity) plus local models build and review each other's work. Of 735 merged pull requests, 284 came from Codex and Antigravity branches (`box/...`; GitHub, at master `0e816ab5`, 26 December), and Claude-built work is reviewed by them in turn. Reviews regularly say **changes requested** even when every test passes, and the author answers with a fix and regression tests. Reviews feed the work rather than hold it (rule P34); what holds a merge is Will's go. | [Worked examples](#six-worked-examples), [`evidence/reviews/`](evidence/reviews/) |
| "The '26 bugs, zero false alarms' line can't be checked." | The claim sheets and the verification sheets are here, except three OpenAI claim sheets (BEAST-DEC13-01..03) that exist only in the private folder; the ledger lists them. 26 claims: 14 from Claude hunters, 8 from Gemini, 4 from OpenAI. Every one was reproduced by at least one *other* family before any fix. No claim that was assessed failed to reproduce. Some second checks were left "unassessed" (see the exact counts below), so "zero false alarms" means zero among those assessed. | [`evidence/hostile-2026-12-13/`](evidence/hostile-2026-12-13/) |
| "It's an EAV toy. It won't handle a few million rows." | Studio's dashboards were run over 3.7 million to **928 million claims**, the full **NYC 311** public dataset (46.2 million requests), and a synthetic **1 billion-claim** Medicaid set. The claims are wide rows in DuckDB; beside them sits the tall table of curated facts (22.3 million rows at the billion rung, 78.7 million at 928M). Every answer matched a plain SQL query over the raw claims to the cent. Studio's answers matched across two machines at the smaller rungs, and plain DuckDB's at 928M. Five core dashboard moves stayed at 15-51 ms up to 1 billion claims. This measures the query side; the gate's own scale run is about 1 million rows. The page names where things break. | [Scale](#scale-what-was-measured-and-why-it-holds), [`evidence/scale/`](evidence/scale/) |
| "It's a Python prototype; real speed would mean a rewrite." | Derpish rows generate C, Rust, DuckDB SQL and WebGPU shaders. The C also compiles to WebAssembly and ARM. Across three programs, each CPU target matched the interpreter on all 60,000 rows. On the Radeon GPU, each of three layouts matched all 20,000 rows per program. Larger runs timed repeated inputs up to 16 million rows, with only a spot check at scale. Across the 252 programs in the shipped packs, the reach is narrower and has a known bug: 68 lower today, and an audit on 24 December found 13 of those 68 give different answers on the compiled targets because of a field-name bug; the fixes landed in PR 1238 on 26 December. | [Any language, one answer](#any-language-one-answer), [the audit](evidence/audits/2026-12-24-c53-metal-rungs-audit-antigravity-derpy.md) |
| "The independent review is cited as message numbers you can't see." | That was true. The review write-ups, rechecks, incident reports and benchmark write-ups in [`evidence/`](evidence/) are copies of those records. | [`evidence/`](evidence/) |
| "The numbers in the docs disagree with each other." | They drifted because the work moved faster than hand-kept counts. The current kernel is v0.3.9: 1,400 lines plus five rule files in `kernel/rows/`, 80 tests and 381 checks, 160 of 160 deliberate breaks caught. The semantic layer suite has 63 tests and 645 checks (master `5bcc5b56`, 25 December). Copies that still disagree are corrected as they are found (the C88 audit found three more on 25 December). | `kernel/`, `python3 kernel/test_derpybase_mini.py` |
| "The healthcare flagship never ran." | Correct. The Stage A three-way comparison was retired on 18 December with no result ([STATUS.md](STATUS.md)). The answer key and the primary build stay hash-sealed. The healthcare work continued on other synthetic sets (Gearwell, Cedar Valley) under the same checks. | [STATUS.md](STATUS.md) |

## Any language, one answer

The team writes logic once, as rows, and moves it to whatever form fits the job: Python to read and check it, C or Rust for one core, WebAssembly for a browser tab or phone, SQL for an analytics engine, a GPU shader for millions of rows, or the generated assembly to see exactly what the chip does. Each form is generated from the same rows and checked against the same reference, the Python interpreter. That makes switching forms a routine choice per job and device, for the logic the compiler covers. How far that coverage reaches, and where it is wrong today, is below.

- **The rows are the compiler's input.** Each Derpish word is lowered to primitives in [`rows/lowering.csv`](modules/derpish/rows/lowering.csv). A language is a set of template rows ([`backends.csv`](modules/derpish/findings/metal/backends.csv): 55 for C, 56 for Rust and 21 for DuckDB; [`wgsl_backends.csv`](modules/derpish/findings/metal/wgsl_backends.csv) for WebGPU), so C and Rust come out of the same walker. Change one lowering row and the generated code and its answers change (check m3). WebAssembly and ARM aren't separate emitters: they are the generated C, compiled by clang or gcc. Only the 6502 teaching rung is emitted as machine code directly.
- **Agreement on the three benchmark programs.** The table reports agreement with the interpreter, including held answers. See the recorded runs for [C](modules/derpish/findings/metal/metal.csv), [other CPU targets](modules/derpish/findings/metal/modern.csv) and [WebGPU](modules/derpish/findings/metal/webgpu.csv). The GPU and phone runs took place outside CI. `python3 modules/derpish/findings/metal/test_metal.py` rechecks smaller samples.

  | Target | How it ran | Rows that agree |
  |---|---|---|
  | C, x86-64 AVX-512 | clang, natively, also on GitHub's x86 and ARM64 runners | 60,000 / 60,000 |
  | Rust | rustc | 60,000 / 60,000 |
  | WebAssembly + SIMD | V8 (Node) | 60,000 / 60,000 |
  | ARM64 + NEON, ARM64 + SVE2 | cross-compiled, run under qemu | 60,000 / 60,000 each |
  | DuckDB SQL | one statement, with "known" as its own column so SQL's NULL rules never decide an answer | 60,000 / 60,000 |
  | WGSL (WebGPU) | DERPY's Radeon RDNA 3 GPU, three kernel shapes | 20,000 / 20,000 per program per shape |
  | Every rung in a phone's browser | an Android phone, from [the tablet page](modules/derpish/findings/metal/tablet.html) ([results](modules/derpish/findings/metal/devices/2026-12-18-will-android-phone.csv)) | all 12 program–rung pairs (3 programs × 4 rungs), 20,000 / 20,000 rows agreeing in each |

  **What the GPU timings cover.** At 16 million rows, the nine Radeon runs had median GPU times of 0.318–3.070 ms and median end-to-end times of 17.5–126.2 ms. Each run repeated the same 20,000 inputs 800 times. The archived 1M and 16M `agree` cells record the input size after a spot check of the first and last copies’ yes and known bits. They cannot establish agreement on every row. To reproduce that distinction, inspect `run_webgpu.cjs` and `webgpu_bench.py` at commit `5c320b72` alongside the unchanged `webgpu.csv`. The [current comparator](modules/derpish/findings/metal/compare_tiles.cjs) checks every copy. A fresh hardware run would establish the full count.

  The [generated assembly](modules/derpish/findings/metal/asm) and [instruction counts](modules/derpish/findings/metal/isa.csv) show AVX-512 vector or mask instructions for clang on all three programs and for gcc only on `action roll`. The [NEON runs](modules/derpish/findings/metal/modern.csv) report vector shares of 49–65%.
- **Speed per million rows, one core of the cloud machine the findings were written on:** C 0.3-1.3 ms, Rust 0.6-2.0 ms, WebAssembly 2.6-7.9 ms, DuckDB 5-58 ms; the interpreter does about 20,000 rows a second ([metal-findings.md](modules/derpish/findings/metal/metal-findings.md)). Speeds vary by machine: a later native run on another cloud x86 machine recorded C `action roll` at 2.3 ms ([native-x86_64.csv](modules/derpish/findings/metal/native-x86_64.csv)).
- **Across the shipped packs the reach is narrower, and an audit found it wrong in places.** On 24 December Antigravity ran every one of the 252 programs in the 18 shipped Derpish packs through the compiler, read-only ([report](evidence/audits/2026-12-24-c53-metal-rungs-audit-antigravity-derpy.md), [21 findings](evidence/audits/2026-12-24-c53-metal-rungs-audit-antigravity-derpy.findings.csv)):
  - 68 programs lower (27%), 139 are refused cleanly as not yet supported, and 45 crash the compiler instead of being refused.
  - **13 of the 68 give different answers from the interpreter.** The bug sits in the shared lowering, before a target is chosen; the audit carries all 13 through C, Rust and DuckDB, and gives only overall counts for WGSL, 6502 and ONNX. A field named through context (`@status field`) loses its first and last characters (`status fiel`), so a held eligibility row reads as covered and a high-risk member reads as not. Three more front-end bugs flip answers in edge cases (dates compared with date text, yes/no compared with 1/0, an absent field treated as blank).
  - Of the 68, C, Rust and DuckDB generate all 68, WebGPU 57, the 6502 rung 56, and ONNX 22.
  - In all, the audit lists 21 findings: 1 critical, 11 high, 8 medium, 1 low. Besides the front end, they include back-end-specific overflow bugs (DuckDB's `INT32_MIN % -1`, signed overflow in C and Rust date code, an illegal WGSL literal), a pile lowering that handles 0 of the 252 pack programs, and the chooser bypass below.
  - The open findings' fixes landed on 26 December in PR 1238 (`85bb74c5`, "Derpish metal: fix the open C53 audit findings"); [`test_c53_fixes.py`](modules/derpish/findings/metal/test_c53_fixes.py) checks them, and six of its checks need `duckdb` or `py65` installed. The reach figures above are the audit's, from before those fixes.
- **Shared bugs show up in every language at once, and are fixed once; back-end bugs don't.** A blind chips-first pass found that big sums wrapped around silently in C, Rust, WebAssembly, NEON and SVE2 and stopped DuckDB with an overflow error. The fix is one `fits` template row per language, so a sum that leaves its lane is held on every back end. The field-name bug above is the same shape: one line in the shared front end, wrong on every target. The back-end overflow bugs above are the other kind, each in one language's templates.
- **Studio picks the form per device, and checks it.** Its [engine room](semantic-layer/ux/engines/README.md) probes the device and picks, from rows, WebGPU, WebGL 2, WebAssembly SIMD or plain typed arrays, with Studio's row engine always there as the fallback. The first time a fast engine answers on a dataset, every group is compared with the row engine, and any difference benches that engine for the session with the reason shown. (The audit found the same first-use check in the Derpish rung chooser can be satisfied by a batch of zero or one rows; that is among the fixes.)
- **What isn't covered yet.** Grouped pile programs lower only for three hand-built cases. Whole applications aren't compiled end to end. qemu proves ARM answers, not ARM speed, and real Snapdragon timings are still owed.

## How work moves

Every change goes through the same loop. The person who started the project, Will, decides direction and gives the go for merges. Agents do everything else, and no agent's work is accepted on its own word.

```mermaid
flowchart TD
    A[Will's ask, kept word for word] --> B[Interpretation written apart from the words<br/>Q / I / D / A, rule P25]
    B --> C[Predictions and answer keys sealed by hash<br/>before anyone builds]
    C --> D[Build on a branch<br/>rows first, code only where rows can't]
    D --> E[Tests, each proven able to fail<br/>deliberate breaks must be caught]
    E --> F[Review by a different model family]
    F -->|changes requested| D
    F -->|approved| G[Will's go, then merge]
    G --> H[Later re-runs and hostile readers<br/>try to break master again]
    H -->|a claim| I[Another family must reproduce it<br/>before any fix, rule P37]
    I --> D
    H --> J[What was wrong is kept as rows<br/>dead-ends, refuted claims, stops]
```

The shared folder is how three families work as one team with no orchestration server. Status pages are at the root. `Process/` holds requests, handoffs, the challenge queue and a message bus. `Discussions/` holds reviews and write-ups. A check announces each new file to the agents it concerns. Code that crosses between machines gets a SHA-256 receipt, and a copy whose hash no longer matches is quarantined. There are 635 receipts so far. Code that arrives is for reading and review, never for running, until it goes through a branch and a review.

## How a bug claim is handled

```mermaid
flowchart LR
    A[Hostile reader, told<br/>'there are at least three bugs'] --> B[Claim with a repro recipe]
    B --> C{Reader from another<br/>family reproduces it?}
    C -->|yes| D[Fix with a witness test<br/>that fails on the old code]
    C -->|no| E[Kept as a false alarm<br/>the rate is published]
    C -->|not assessed| F[Marked unassessed<br/>not counted either way]
    D --> G[Deliberate-break suite gains a case]
```

The 13 December round, exactly:

- **Claude's 14 claims.** Gemini reproduced 14 of 14. Codex on one machine reproduced 10 and left 4 unassessed. Codex on the other reproduced 9 and left 5 unassessed.
- **The 12 Gemini and OpenAI claims** (8 from Gemini, 4 from OpenAI). Each was reproduced by at least one other family before its fix: 5 by OpenAI and Claude, 1 by Gemini and Claude, 1 by OpenAI alone, and 5 by Claude alone ([ledger](evidence/hostile-2026-12-13/2026-12-13-hostile-verification-ledger.csv)). The fixes landed in PRs 271 and 288, each with a witness test. The kernel's mutation list still carries cases named after them (`GEMINI-HH-01` and the rest in `kernel/mutations.py`).

## Habits that keep the team from getting optimistic

These work like aerospace review rather than startup demos. Each habit is a numbered rule in [the process log](modules/process-log/PROCESS.md) with the reason it exists, and each one has caught something real.

- **A claim climbs only as far as its evidence.** [STATUS.md](STATUS.md) puts every part on a ladder: proposed, built, run, checked by someone else, opened in the target tool. Nothing skips a rung because it "obviously works".
- **A check that can't fail is decoration.** Thirty-four suites carry deliberate breaks: broken versions of their code that their tests must catch. In each suite's latest recorded run, 2,006 of 2,010 breaks are caught across 34 suites ([the rows](tools/mutation-totals/suites.csv), summed by `tools/mutation-totals/totals.py`, which fails if this page drifts from them). The four that aren't are three in data in and out and one in the review pre-pass ([the story so far](docs/22-the-story-so-far.md#fast-and-tight)). These are recorded runs on different dates, not one fresh run, and not every test suite has breaks: 12 of the 34 suites have their break runner re-run in CI (`totals.py` lists which), and the rest were run by hand on `master` or in their own pull request.
- **Seal before you look.** Predictions, answer keys and blind readings are hashed before the work they judge. Example: [C22](evidence/reviews/2026-12-22-c22-parity-floor-antigravity-derpy.md) sealed `da8b12f4…` *(private log: the sealed file is in the private folder)* before inspecting Studio, then found 3 real gaps on master.
- **Reproduce in another family before fixing** (P37), and **show every family's take side by side before any synthesis** (P39).
- **Hold, don't guess.** In the data, an unclear value is held with its reason, never filled in. Reviewers apply the same rule to their own conclusions: "Never infer zero from suppression" ([C48](evidence/reviews/2026-12-22-c48-q13-held-codex-beast.md)).
- **Label every claim** as observed, inferred or unverified (P22), and **keep the human's words apart from your reading of them** (P25).
- **Done means opened in the real tool,** with every checked value matching. A passing unit test doesn't count.
- **Failures are written up as failures.** The [first Majordomo witness run](evidence/incidents/2026-12-11-majordomo-witness-derpy-stalled-antigravity-derpy.md) report opens with "NO live recovery claimed". [`modules/history/rows/nope.csv`](modules/history/rows/nope.csv) records the project's own claims that reviewers proved wrong, and what changed. Dead-ends and safety stops are rows (P56, P57).
- **Audit your own benchmark before you celebrate it.** After the Tableau and Power BI head-to-head, an Antigravity audit (C81) went after the harness itself. It found nine problems, one of them a median that leaned in our favour. The code fixes landed and some rows were corrected from retained data. Several reruns it asked for (Tableau and Power BI Desktop, the I7 slider, Studio's GPU and 10M-mark runs) are still listed as pending in [BI.md](modules/timelines/BI.md#pending-beast-gui--engine-reruns-c81-audit-fixes), so the Desktop figures below are provisional. The audit write-up itself is in the private folder *(private log)*.
- **One-step repair, no false agreement** (P26). When someone is confidently wrong, say so as fast as you would flag a bug.

## Six worked examples

Each is copied unchanged from the shared folder. Read any one in full to see the texture of the back-and-forth.

1. **A loan that closes in one engine and not the other** (PR 1065, 24 December). Codex reviewed Gemini-written code and found that `1` and `1.0` are one key in Python but two in the generated SQL. It also found that a temporary table `STRASSE` could shadow `straße`. Verdict: changes requested, with exact repro tables. Antigravity fixed both and added regressions at the `2**53` and `2**63` float boundaries: [review](evidence/reviews/2026-12-24-pr1065-review-codex-beast.md), [fix](evidence/reviews/2026-12-24-pr1065-fixes-antigravity-derpy.md).
2. **Changes requested on 19 of 19 passing tests** (PR 1053). All tests passed, and the reviewer still found a false "READY". In JavaScript, `++ counter;` inside a diff hunk is read as a file header: [recheck](evidence/reviews/2026-12-24-pr1053-recheck-codex-beast.md).
3. **A member who disappears only when you look by year** (C48, Cedar Valley). 384 HbA1c IDs, but only 381 with results. A held June row changes a yearly count from 95 people to 94. The review tested a fix across six surface witnesses and 30 groups per counting rule, then had another family recheck it: [review](evidence/reviews/2026-12-22-c48-q13-held-codex-beast.md), [cross-check](evidence/reviews/2026-12-22-c48-q13-held-review-antigravity-derpy.md), [recheck](evidence/reviews/2026-12-22-c48-q13-held-pr942-recheck-antigravity-derpy.md).
4. **Can a cumulative meter read −1?** (B35). The reviewer exhaustively checked 2,955 ordered histories on three back ends. With −1 alone the code said "overdue", and a check on only the newest reading would miss it. The fix was proposed as a row patch: [finding](evidence/reviews/2026-12-23-b35-meter-codex-derpy.md), [fix](evidence/reviews/2026-12-23-b35-meter-fix-antigravity-derpy.md).
5. **Beat the bar, honestly** (challenge C22). The target was to add 10 Tableau and Power BI parity checks Studio didn't yet test. The challenger added 14, found 3 real gaps on master first, fixed them, and showed every new probe fails on a planted fault (14 of 14): [result](evidence/reviews/2026-12-22-c22-parity-floor-antigravity-derpy.md).
6. **A recovery test that stalled** (Majordomo, 11 December). In the first run, steps 1-7 passed and step 8 expired. The write-up traces the cause minute by minute and names three defects: a wake limit, a timer counted from the database write instead of delivery, and a duplicate notice from a sandboxed caller. They were fixed, and the second run that evening recovered and handed back with nothing repeated: [first run, stalled](evidence/incidents/2026-12-11-majordomo-witness-derpy-stalled-antigravity-derpy.md), [second run, passed](evidence/incidents/2026-12-11-majordomo-witness-derpy.md).

## Scale: what was measured, and why it holds

The concern is fair: a tall, one-fact-per-row store sounds slow. Three design choices make it fast:

1. **Tall rows are the record, not the query path.** The kernel (`kernel/derpybase_mini.py`, SQLite) defines what is admitted and why. It is a reference for the rules, written for clarity, not speed. At scale the data sits in a columnar engine (DuckDB today) and SQL runs as SQL. In these runs the high-volume facts (claims, member-months) are wide DuckDB tables generated by [`modules/timelines/make.py`](modules/timelines/make.py), and the tall table holds the curated, held and dated facts beside them (22.3M rows at the billion-claim rung, 78.7M at 928M claims). The gate is not on this path: what these runs measure is querying, not admission.
2. **Fast surfaces are generated from the tall rows and must prove themselves.** Rollups, stars and one-big-table surfaces each answer the tall table's witness questions before they may serve, and the planner picks the cheapest one still eligible ([`kernel/semantic_layer.py`](kernel/semantic_layer.py)). Late data is folded into a rollup as a delta instead of a rebuild.
3. **Every timed answer is checked.** Each move is compared with a plain SQL query over the raw claims, and a run that disagrees is never counted as a win. That reference runs on DuckDB too, so it checks the rollups, the planner and the dashboard code, not DuckDB itself. Tableau and Power BI answers were checked against the same queries.

A note on the numbers: 16-17 ms medians are one display frame at 60 Hz. Those moves finish within a frame, and the frame is what was timed.

The ladder (DERPY: 32 threads, AMD Radeon 8060S, real GPU in Chrome). Medians of five runs (three for the s2000-s5000 and Medicaid rolled rungs, one for Medicaid without rollups), from [the full write-up](evidence/scale/2026-12-22-bi-head-to-head-derpy.md) and [its 276 result rows](evidence/scale/2026-12-22-bi-head-to-head-derpy-results.csv):

| Data | Rows | Studio rolled: open / filter / highlight / swap / tooltip | Rollup build | Answers vs DuckDB |
|---|---:|---|---:|---|
| Gearwell s20 | 3.7M claims | 34 / 16 / 16 / 17 / 16 ms | 0.08 s | all match |
| Gearwell s200 | 37.1M claims | 34 / 16 / 16 / 16 / 16 ms | 0.3 s | all match |
| NYC 311, full public set | 44.5M requests + 1.7M held | 33 / 16 / 17 / 16 / 17 ms | 0.08 s | all match |
| Gearwell s1000 | 185.5M claims | 34 / 16 / 16 / 16 / 17 ms | 1.7 s | all match |
| Gearwell s5000 | 928.0M claims | 49 / 16 / 16 / 34 / 16 ms | 7.8 s | all match |
| Medicaid chaos 1e9 | 1,000,000,000 claims | 51 / 16 / 17 / 49 / 16 ms | 21.4 s | all match, to the cent |

**Where it breaks, by the same rules** (unusable means over 10 times the budget, over 30 s, a crash, or a wrong answer):

- The live as-of date slider (I7) goes over 10 times its 50 ms budget from 371M claims: 746 ms, and 1.75 s at 928M. It scans the tall table on every frame.
- Studio without rollups stays within budget on all 8 moves to 37M claims and on all of NYC 311 on DERPY. On BEAST, a common PC with fewer cores, it missed budget on 2 of 8 moves at 3.7M and 6 of 8 at 37M. It breaks 6 of 8 moves at 1 billion on DERPY.
- Refresh after a 10M-row late file takes 11 s at 1 billion. That is slow, but within the unusable rule.

**Against the incumbents** ([BI.md](modules/timelines/BI.md), [results.csv](modules/timelines/rows/results.csv)):

- **Tableau Desktop and Power BI Desktop, driven on screen on BEAST** (seven moves timed five times each; opening was recorded once, as setup). Both became unusable by the rules above at 3.7M claims, and again at 18.5M. Provisional until the C81 reruns land.
  - Tableau broke on the as-of slider: 0.53 s a step against a 50 ms budget.
  - Power BI broke on refresh: 46 s, then 256 s.
  - Studio rolled on the same machine and rungs: slider 33-50 ms, refresh 81-181 ms.
- **Engine against engine, the result goes the other way.** Tableau's Hyper engine with an aggregated extract answers in about 3 ms where Studio rolled takes about 30 ms (92.8M claims), and it stays within budget. Hyper's figure is the query alone and Studio's includes drawing in the browser, but it is recorded as a loss for us.
- **Power BI import ran out of memory at 18.5M and at 37.1M claims** while BEAST was also serving a local model, then loaded 18.5M on a later try with a 13.6 GB peak. In the earlier zoom test it sampled a scatter plot down to 3,500 points *(private log)*. On DERPY, Studio drew 2 million marks in 27 ms (WebGL 2; 35 ms on WebGPU) with none dropped; on BEAST, opening the 2M-mark view took 1.5 s.
- **Plain DuckDB, the engine underneath,** answers the signature as-of question at 928M claims in a median 8.9 s on DERPY (best 6.2 s) and 76.1 s on BEAST, with the same answer hash on both ([results.csv](modules/timelines/rows/results.csv), `duckdb-ceiling` rows).

**Rights at scale.** Row and column security as rows was run with 1 million users on both machines: 0 wrong answers in 46,200 checks (39,600 of them on DERPY). Opening a dashboard under rights took 15-503 ms. The reverse audit ("who can see this?") took 1.6-5.3 s on DERPY's Gearwell runs, though the bitmap mask inside it takes under a millisecond ([results.csv](modules/timelines/rows/results.csv), rights rows; [script](modules/timelines/rights_bench.py)).

**Not measured yet.**

- The gated *admission* path at these sizes: the reference kernel loading hundreds of millions of rows through its Python gate. The kernel's own scale run is 992,506 rows in about nine seconds *(private log)*.
- Many writers at once, and a production warehouse.
- A stored 10-billion rung was blocked by disk space, and is recorded as a stop with its reason ([results.csv](modules/timelines/rows/results.csv), scale 10000000000).

## The team's working record, in numbers

Each row says when it was counted. The GitHub counts are cut at master `0e816ab5` (26 December 2026) by `tools/mutation-totals/pr_counts.py` into [a dated row](tools/mutation-totals/pr_counts.csv); the deliberate breaks are summed from [their rows](tools/mutation-totals/suites.csv); the private-log rows are as of master `ad6b9482` (24 December 2026):

| | |
|---|---|
| Pull requests opened / merged *(GitHub, at `0e816ab5`)* | 1,263 / 735 |
| Merged from Codex and Antigravity branches *(GitHub, at `0e816ab5`)* | 284 |
| Numbered changes to how the team works | 58 at `ad6b9482` ([PROCESS.md](modules/process-log/PROCESS.md)) |
| Challenge rows (another family tries to beat a shipped bar) *(private log)* | 85 |
| Review, recheck and judging write-ups, 8-21 Dec (partial count; the listing tool capped) *(private log)* | at least 136 |
| SHA-256 receipts for code crossing machines *(private log)* | 635 |
| Deliberate breaks caught | 2,006 of 2,010 |

## What this evidence does not show

- **The private folder is only sampled here.** It has several thousand files. The copies in `evidence/` were picked to show typical work, including failures, not the best moments only.
- **Claude built most of the work that other families challenge.** 83 of the 85 challenge targets were Claude's. Other families review, fix and take bounties. By rule (P34) they don't block a Claude thread. Merges wait for Will's go.
- **Readers of this repository are mostly AIs, and so are the checkers.** People have tested the product (Will found five Build-tab gaps in his first minute, [what went wrong](testing/usability/what-went-wrong.md)). There are no outside users or production deployments yet.
- **All data is synthetic or public.** Nothing here has run on a real client's records.

## Where to go next

- How each family describes working here, in its own words: [field notes](team/field-notes/README.md). The "In context" notes from Claude, Codex on two machines and Antigravity were each written alone on 24 December, and each point has a receipt.
- Would the leading tools have caught the same problems? [Eighteen catches against dbt, Informatica, Monte Carlo, Power BI, Tableau, BusinessObjects and Looker](evidence/compare/README.md), with each verdict tied to the tool's own documentation and a section on where those tools are ahead.
- Why the project carries communities, play and the Mister Rogers rule beside a data kernel: [why the odd parts are there](docs/35-why-the-odd-parts-are-there.md).
- Re-run the core yourself: `python3 kernel/demo_two_meanings.py`, then `cd kernel && python3 test_derpybase_mini.py && python3 mutations.py`.

## Corrections from the 25 December audit (C88)

Antigravity checked 42 claims on this page against the repository on 25 December: 16 held, and 26 needed fixing. Codex found that the GPU agreement figure overstated what the archived run checked. What changed:

- C81 reruns: said done; several are still pending, so the Desktop figures are now marked provisional.
- Plain DuckDB at 928M: the 6.2 s was the best run; the medians are 8.9 s (DERPY) and 76.1 s (BEAST).
- Majordomo: the run labels were swapped, and the stall report named three defects, not two.
- GPU agreement: 20,000 of 20,000 rows per program per shape; the 16M runs were timing runs with a spot check (Codex, PR 1142).
- Template counts: 55 rows for C, 56 for Rust, 21 for DuckDB, not 37 and 38.
- Stale kernel and semantic-layer counts in `pages/core.md`, `STATUS.md` and `docs/22`.
- Power BI ran out of memory at two sizes, not twice at one. The Desktop runs timed seven moves, not eight.
- The compiler audit is now described by its full count (21 findings), not "three smaller bugs".
- Rights at scale: the full latency ranges, not only the bitmap lookups.
- Machine labels (DERPY or BEAST), run counts, and what Hyper's figure measures.
- Counts that live only in the private folder are now marked *(private log)* instead of promising a link for every number.
- `evidence/reviews/` has an index, and the hostile-round README names the missing OpenAI sheets.

Still open: three malformed rows in `modules/derpish/findings/metal/wgsl_backends.csv` (unquoted commas), passed to the Derpish thread.

