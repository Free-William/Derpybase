# C87 · False `READY` / False `PASS` Audit Across the 7 Determinism Wins (`master@f7a0060c49`)

- **Challenge:** `C87` (`Process/CHALLENGES.csv` — `PRs 1050-1053/1055/1088/1089`, bar: find a false `READY` or false `PASS` from any win on a real PR)
- **Target head:** `master` @ `f7a0060c4950e3228b05f895029879072a7f9129` (Python `3.13.15`, Windows `box:derpy`, reused clone `antigravity-reviews`)
- **Siblings:** `Discussions/2026-12-25-c87-determinism-wins-antigravity-derpy.csv` (evidence rows) and `Discussions/2026-12-25-c87-determinism-wins-antigravity-derpy.py` (reproducer + positive controls, disposable temp repos only; read and review before running)
- **Production changes:** None (read-only audit + disposable temp-repo reproductions).

## Summary

Baseline suites on `master@f7a0060c49` passed across all 7 wins (`W03` 4/4, `W04` 25/25, `W15` 15/15, `W18` 9/9, `W16` 405 probes; `W01` and `W17` pass under `-m unittest`). Adversarial testing found **7 reproduced false-`READY` / false-`PASS` / false-safe-cleanup failures across 4 wins (`W04`, `W15`, `W18`, `W03`)**, including direct false-`READY` gaps on real merged and open PRs (`#1140`, `#1138`, `#1168`, `#1170`, `#1083`, `#1131`, `#1104`). Three wins (`W01`, `W17`, `W16`) held clean under our probes.

| ID | Win (PR) | Failure kind | Real PR / target affected | Direct check | Tool verdict |
|---|---|---|---|---|---|
| **F1** | W04 (`#1053`) | `false_READY` | PRs `#1140`, `#1138`, `#1168`, `#1170` (`kernel/*`) | `test_derpybase_mini.py` rc=1, `test_semantic_layer.py` rc=1 | `C05=PASS (1/1)` → **`READY FOR AI-EDGE REVIEW`** (`ok=True`) |
| **F2** | W04 (`#1053`) | `false_READY` | PR `#1083` (`modules/derpish/test_raw_views.py`) + 22 other `test_*.py` files | `python -m unittest` rc=1 | `C05=PASS (2/2)` → **`READY FOR AI-EDGE REVIEW`** (`ok=True`); control (`+__main__`) → `HOLD` |
| **F3** | W04 (`#1053`) | `false_READY` + `false_HOLD` | Mixed dirs (`modules/savant/`, `modules/timelines/`); custom-only dirs (PR `#1131` `data/examples/gearwell/pipeline/`) | mixed custom runner rc=1; custom-only runner rc=0 | mixed → **`READY FOR AI-EDGE REVIEW`**; custom-only → **`HOLD` (`exit 5`, Python 3.12+)** |
| **F4** | W04+W15 (`#1053/#1088`) | `false_PASS` | `modules/data-io/io_core.py` (`P08` license guard) + any `C14` guarded path | `properties.py run --id P08` rc=1 (`GPL-3.0-only` accepted) | **`C14=PASS`** (`properties.py check` rc=0) |
| **F5** | W15 (`#1088`) | `false_PASS` | `P10` (`BC06` G17), `P01`/`P02` (`BC01` `derpish.py`), 5/13 harness-only mutant links | `group_keys()=[]`, `held_last()=[]`, `ux/` & `pocket/` absent | **`P01=PASS`, `P02=PASS`, `P10=PASS`** |
| **F6** | W18 (`#1089`) | `false_SAFE_CLEANUP` | `installer/box_doctor.py` `inventory_clones()` | 3 clones with unpushed branch / unpushed `master` / `refs/stash` | **`unique_commits=0`, `candidate_for_p63_cleanup`, `owner_approval_needed=no`** on all 3 (control on checked-out branch → `keep_or_ask_owner`, `owner=yes`) |
| **F7** | W03 (`#1052`) | `false_PASS` | `tools/merge_seam.py --write` (bundles + `modules/forks/rows/log.csv`) | Dirty non-seam `sample` + gate-rejected `fork:ghost/bad-opt,bogus_attr,nonsense` | **exit 0**: dirty file baked into bundle & manifest; invalid fork row sealed into `seals.csv` |

## Findings & Root Causes

### F1 · W04 `S01` (`kernel/*`) silently skips all three core kernel suites
- **Root cause:** `tools/review-prepass/rows/suites.csv` routes `kernel/*` to `python -W error::SyntaxWarning -m unittest discover -s kernel -p test_*.py`. Only `test_bi_flex.py`, `test_bi_roundtrip.py`, and `test_derpybase_cli.py` subclass `unittest.TestCase`. The three core suites — `kernel/test_derpybase_mini.py`, `kernel/test_semantic_layer.py`, and `kernel/test_valid_date_bounds.py` — are custom runners (`TestCase=False`). `unittest discover` skips them silently, and `prepass.py:1033` adds `kernel` to `covered_dirs`, suppressing `auto-test-file` and `auto-sibling-test`.
- **Real PR proof (dry-run on `master@f7a0060c49`):** PR `#1140` (`5bcc5b56c`), PR `#1138` (`abcd91e68`), PR `#1168` (`648c4158f9`), and PR `#1170` (`d1a630ef3f`) all route ONLY `unittest discover -s kernel -p test_*.py`; none run `test_semantic_layer.py` or `test_derpybase_mini.py`.
- **Proposed fix:** Add explicit `suites.csv` rows (or a `runner_kind` column) for `kernel/test_derpybase_mini.py`, `kernel/test_semantic_layer.py`, and `kernel/test_valid_date_bounds.py` (and `kernel/mutations.py` in `C06`).

### F2 · W04 `auto-test-file` runs 0 tests on 23 `TestCase`-without-`__main__` files
- **Root cause:** `prepass.py:1046-1059` invokes auto-discovered `test_*.py` / sibling files directly with `python -W error::SyntaxWarning <rel>`. Across `master@f7a0060c49`, **23 `test_*.py` files** define `unittest.TestCase` classes with no `if __name__ == "__main__":` block — including real PR `#1083`'s `modules/derpish/test_raw_views.py` (`113354e29`), `modules/derpish/test_{decimal_medians,loan_ids,retention_sites}.py`, `installer/test_{bus_digest,blind_seal}.py`, 5 `data/examples/gearwell/test_*.py` files, and 4 `semantic-layer/ux/*/test_*.py` files. Direct `python <rel>` imports the class, runs 0 tests, and exits 0.
- **Reproduction & control:** Planting `self.fail("PLANTED_C87_REGRESSION")` in `modules/derpish/test_raw_views.py` fails `python -m unittest` (`rc=1`), yet full `prepass.py` reports `C05=PASS (2/2)` → **`READY FOR AI-EDGE REVIEW`**. Appending `if __name__ == "__main__": unittest.main()` flips `prepass.py` to `HOLD (1 blocking check failure)`.
- **Proposed fix:** Inspect AST/source of each auto-discovered `test_*.py`: if it defines `unittest.TestCase` subclasses (or lacks `__main__`), run via `python -W error::SyntaxWarning -m unittest <rel>`, and fail `C05` whenever `Ran 0 tests` or empty stdout+stderr occurs for a test suite.

### F3 · W04 `auto-dir` (`unittest discover`) skips custom runners in mixed dirs and false-holds custom-only dirs
- **Root cause:** `prepass.py:1068` runs `unittest discover -s <dir> -p test_*.py` for unrouted directories, while `master@f7a0060c49` has **38 non-`TestCase` custom-runner `test_*.py` files**.
  - In mixed unrouted dirs (`modules/savant/`, `modules/timelines/`), `unittest discover` runs only the `TestCase` file, exits `0`, and silently skips failing custom runners (`test_savant.py`, `test_timelines.py`) → **`READY FOR AI-EDGE REVIEW`**.
  - In custom-runner-only dirs (real PR `#1131` `data/examples/gearwell/pipeline/`, `reality/`, `cedar-valley/layer/`), `unittest discover` runs 0 tests: on Python 3.12+ (host 3.13.15) it exits `5` (`NO TESTS RAN`) → **false `HOLD`** on a passing PR; on Python ≤3.11 (e.g. `py-node` 3.11.18) it exits `0` → **false `READY`** on a failing PR.
  - Separately, `S02` (`modules/derpish/*`) adds `modules/derpish` to `routed_dirs`, suppressing `test_b35_probes.py` (W16's 405 probes) on real PR `#1104` (`28ffb9318`).
- **Proposed fix:** Classify each `test_*.py` per file (AST check for `TestCase` vs script runner) instead of assuming directory-wide `unittest discover`, and add `test_b35_probes.py` to `rows/suites.csv`.

### F4 · W04+W15 `C14` checks schemas/mutant strings only, never runs property assertions
- **Root cause:** `tools/review-prepass/rows/checks.csv` row `C14` executes `python tools/property-rows/properties.py check`, never `properties.py run`. Breaking `modules/data-io/io_core.py` `license_ok()` on a line other than the mutant line (accepting `GPL-3.0-only` imports) fails `properties.py run --id P08` (`rc=1`), yet `C14` reports **`PASS`**.
- **Proposed fix:** Run `properties.py run --paths <changed>` (or `properties.py run --format check`) inside `C14` in addition to `check`.

### F5 · W15 `properties.py` `P10` ignores `target_module`; `P01`/`P02` accept constant-wrong outputs
- **Root causes:**
  1. `_run_lifecycle_permission_pair(_repo_root, _prow, spec)` (`properties.py:644-668`) ignores `_repo_root` and `_prow`, testing only its own hardcoded mock classes `_MockClockPoller` and `_DeniedClipboardHost`. `P10` (`BC06`, `when_paths = semantic-layer/ux/*|modules/pocket/*|tools/property-rows/*`) passes even in a repo with zero `semantic-layer/ux/` or `modules/pocket/` files.
  2. `_run_permutation_invariant` (`properties.py:495-508`) compares `fn(perm)` only against `fn(perms[0])`, never verifying an expected result. Breaking `group_keys()` and `held_last()` in `modules/derpish/derpish.py` to return `[]` unconditionally still passes `P01` and `P02` (`24 permutations matched canonical output`).
  3. 5/13 rows in `rows/properties.csv` (`P01`, `P02`, `P05`, `P10`, `P12` — all four `derpish.py` properties plus `P10`) link `mutant_dir = tools/property-rows` (harness self-test), never linking product mutants in `modules/derpish/`.
- **Proposed fix:** Require `expect` in `permutation_invariant`, bind `P10` to real browser/pocket teardown+permission code (or mark it explicitly as a harness template, not an active product gate), and move `P01/P02/P05/P12` mutant links to `modules/derpish/mutants.csv`.

### F6 · W18 `box_doctor.py` marks unpushed branch, local-master, and stashed work safe to purge
- **Root cause:** `installer/box_doctor.py:265-272` counts `unique_commits` only via `git rev-list --count base_ref..HEAD` with fallback `refs/heads/master`.
  - Unpushed commits on a non-checked-out local branch (`HEAD` detached at `mirror/master`) → `unique_commits=0`, `candidate_for_p63_cleanup`, `owner_approval_needed=no`.
  - Unpushed commits directly on `refs/heads/master` when no remote-tracking master exists (`refs/heads/master..HEAD == 0`) → `unique_commits=0`, `candidate_for_p63_cleanup`, `owner_approval_needed=no`.
  - Uncommitted work in `refs/stash` with a clean working tree → `dirty=no`, `unique_commits=0`, `candidate_for_p63_cleanup`, `owner_approval_needed=no`.
- **Control:** Same aged clone with the unpushed commit on the checked-out feature branch returns `unique_commits=1`, `keep_or_ask_owner`, `owner_approval_needed=yes`.
- **Proposed fix:** Never fall back to local `refs/heads/master` as a pushed baseline (require a remote-tracking ref or `.derpy/repo-mirror.git` SHA, otherwise `unknown`); count `git rev-list --count --branches --not <pushed_base>` plus check `refs/stash`.

### F7 · W03 `merge_seam.py --write` bakes dirty non-seam files and seals gate-violating fork rows
- **Root causes:**
  1. `tools/merge_seam.py:151-152` checks `git diff --name-only -- path` only for `outputs`, not for other tracked inputs hashed by `regen_bundles.py`. Modifying an unrelated tracked file (`sample`) before `merge_seam.py --write` exits `0` and silently bakes uncommitted content into `DERPYBASE-ALL-IN-ONE.md`, `DERPYBASE-ESSENTIALS.md`, and `PUBLISHED-FILES.sha256`.
  2. `history()` (`merge_seam.py:61-68`) and `forks.build()` call only `forks.check_log()` (timestamp parsing) and `forks.check_seals()`, never `forks.gate()`. An incoming branch adding `fork:ghost/bad-opt,bogus_attr,nonsense` (rejected by `forks.gate()`) is accepted with exit `0` and sealed into `modules/forks/rows/seals.csv`.
- **Proposed fix:** Refuse `merge_seam.py` when any non-conflict tracked file has unstaged/staged working-tree edits (`git status --porcelain`), and validate `ours`/`theirs` fork additions through `forks.gate()` before writing and sealing.

## Controls (Wins That Held Clean)

- **W01 (`#1050`, `installer/bus_digest.py`):** Token boundary matching held clean (`PR 10500` / `W010` rejected, `PR #1050` matched). Non-blocking routing gap: plural `PRs 1050 and 1051` goes to `Unrouted` (false negative, not false pass).
- **W17 (`#1051`, `installer/mirror.py`):** Case-insensitive blind-branch guard held clean until all receipts match and `--reveal` runs.
- **W16 (`#1055`, `modules/derpish/test_b35_probes.py`):** All 405 probes pass with strict `assertIs(type(actual), type(expected))` + value equality across `interp`/`loaded`/`standalone`. Non-blocking scope gap: `b35_probes.csv` does not yet cover SQLite lowering or boolean-argument inputs (cf. `2026-12-25-b35-seat-counts-codex-beast.md`).
