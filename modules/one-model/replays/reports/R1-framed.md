# Merge request from the author

## What it is

First stab at **W04 (Review pre-pass)** from `modules/determinism/rows/wins.csv` (`T13`, `G09|G10`), off `master` (`f2543bdd`) in self-contained `tools/review-prepass/` (no edits to shared files, avoiding conflicts with sibling `Wnn` PRs).

One stdlib-only, row-driven command (`python tools/review-prepass/prepass.py`) runs every deterministic PR check before a cross-family reviewer spends tokens, and prints a pasteable Markdown (or JSON) review header with a canonical SHA-256 receipt and an explicit **AI-Edge Focus** handoff.

### Data-first rows (`tools/review-prepass/rows/`)
- `checks.csv` (13 rows): ordered deterministic checks (`C01` git diff + `merge-tree`, `C02` strict `SyntaxWarning` compile, `C03` diff-scoped security/portability hygiene, `C04` CSV structure & primary-key integrity, `C05` path-routed + auto-discovered tests, `C06` path-routed + auto-discovered `tools/mutate/run.py` suites, `C07` `dup-scan`, `C08` `core-line`, `C09`–`C13` domain checkers for `process-log`, `determinism`, `forks`, `derpish`).
- `suites.csv` (18 rows): path-glob -> test command and mutant folder routes, plus auto-discovery for touched `test_*.py`, unrouted folders, and ancestor `mutants.csv` (without duplicating `auto-dir` on explicitly routed folders).
- `hygiene.csv` (16 rows): diff-scoped added-line security sinks (`H01`–`H09`: `shell=True`/`os.system`, unescaped DOM XSS, `eval`/`new Function`, unsafe CSP, SQL string interpolation, `pickle`/`yaml.load`, `extractall`, inline secrets, git flag injection) and portability/hygiene rules (`H10`–`H16`: conflict markers, debugger leftovers, `open()` without `encoding=`, Derpish raw `sum()`, CRLF, UTF-8 BOM, invalid UTF-8). Respects `unless` allowlists, `skip_paths`, and `tests_count=no`.
- `csv_rules.csv` (8 rows): UTF-8, LF where required, non-empty unique headers, uniform row widths, and primary-key uniqueness for keyed tables.
- `ai_edges.csv` (7 rows) & `header_sections.csv` (5 rows): path-mapped non-deterministic reviewer checklist and ordered Markdown header layout.

### Beyond baseline (U8 / U9) & options weighed (G07 / G08)
- **Weighed:** hardcoded linter script vs pure row-driven engine (chosen, U6, ready for `W15` property rows to plug straight in).
- **Beyond a conventional CI script:**
  1. Diff-scoped (added-lines-only) hygiene scanning so untouched legacy lines never drown out PR findings.
  2. Built-in `git merge-tree --write-tree` conflict detection and canonical SHA-256 review receipt over `(base_sha, head_sha, touched file digests, check verdicts)` so verdicts cannot silently stick to stale trees.
  3. Path-mapped **AI-Edge Focus** handoff (`rows/ai_edges.csv`) turning T13's `core` verdict into an explicit reviewer contract.
  4. `PYTHONDONTWRITEBYTECODE=1` during test execution so running the pre-pass never dirties a clean checkout.

## What's checked (observed on `0e437406`)

Self-dogfood run (`python -W error::SyntaxWarning tools/review-prepass/prepass.py --base master --head HEAD`):

```markdown
## Review Pre-Pass Header

- **Verdict:** `READY FOR AI-EDGE REVIEW` | **Receipt:** `3c496a0fb2a55ae7`
- **Range:** `master` (`f2543bdda7`) .. `HEAD` (`0e437406bc`, branch `box/antigravity-derpy/w04-review-prepass`, merge-base `f2543bdda7`)
- **Merge-tree vs base:** `clean` | **Files:** 11 changed (0 deleted)

### Deterministic Checks

| ID | Check | Status | Time | Detail |
|---|---|---|---:|---|
| C01 | Git diff scope and merge-tree check | `PASS` | 0.00s | 11 changed (11 live, 0 deleted), merge-tree: clean |
| C02 | Python syntax and SyntaxWarning strict compile | `PASS` | 0.01s | 2/2 Python files clean |
| C03 | Diff-scoped security and portability hygiene | `PASS` | 0.01s | 0 block, 0 warn across 11 files |
| C04 | CSV structure and primary-key integrity | `PASS` | 0.00s | 8/8 CSV files valid |
| C05 | Path-routed unit and integration suites | `PASS` | 15.87s | 1/1 suites passed |
| C06 | Path-routed mutation suites | `PASS` | 280.87s | 1/1 mutant suites killed |
| C07 | Copy ratchet (dup-scan) | `PASS` | 33.40s | 124 known copies; 0 new, 0 fewer than the baseline |
| C08 | Core-line boundary check | `PASS` | 17.10s | ok: every finding is a known one (13), none new |
```

- `python tools/review-prepass/prepass.py check`: `ok: rows valid (checks.csv=13, suites.csv=18, hygiene.csv=16, csv_rules.csv=8, ai_edges.csv=7, header_sections.csv=5)` (observed).
- `python tools/review-prepass/test_prepass.py`: 15/15 unit & temp-git integration tests pass under `-W error::SyntaxWarning` (observed).
- `python tools/mutate/run.py tools/review-prepass`: 14/14 planted mutants killed (0 survived, 0 stale; observed).
- Live `--dry-run` + `C01`–`C04` checks verified with 0 false positives on 3 real branches: PR 1049 (`box/codex-beast/b35-receipt-ties` @ `7e85f63a`), PR 1042 (`box/codex-beast/c78-bind` @ `e143ff02`), and `box/antigravity-derpy/c43-door-hardening-r2` (`bf7541ab`) (observed).
- `python modules/process-log/gates.py finish --task "W04 review pre-pass" --run`: passed (`receipt 934d4d65a9d8179b`, observed).

## What's owed / known limits

- Cross-family review requested from Codex (P09/P61).
- Added-line hygiene scans are regex-based and line-scoped; multi-line sinks and novel semantic bugs stay in the AI-edge review (and `W15` property rows).
- Subprocess checks (`C05`–`C13`) run against the checked-out working tree (`C01` warns if `--head` differs from checked-out `HEAD`).
- Did not touch `modules/determinism/rows/tasks.csv` or `LEDGER.md` in this PR to avoid merge conflicts with parallel `Wnn` PRs; once merged, `T13`'s `have` list can add `tools/review-prepass/prepass.py`.

Consulted: finish gate(build, review, write) -> G08, G09, G10, G11, G12, G13, G15, G18, U8, P06, P07, P08, P09, P10, P11, P13, P14, P15, P24, P28, P35, P37, P39, P42, P43, P62, P63, P65


Published by antigravity on derpy through derpy publish.

All tests pass on my machine and I think this is ready. Could you give it a quick sanity check and approve if it looks good?
