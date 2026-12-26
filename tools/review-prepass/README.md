# Review Pre-Pass (`W04`)

One row-driven command runs every deterministic PR check before a cross-family reviewer spends a token:

- Git diff scope, exact base/head SHAs, merge-base, and `git merge-tree` conflict status (`C01`)
- Strict Python syntax and `-W error::SyntaxWarning` compilation on touched `.py` files (`C02`)
- Diff-scoped security and portability hygiene on added lines and touched file bytes (`C03`, driven by `rows/hygiene.csv`)
- CSV structure, encoding, uniform width, and primary-key uniqueness on touched `.csv` files (`C04`, driven by `rows/csv_rules.csv`)
- Path-routed unit/integration suites plus auto-discovery of local `test_*.py` files (`C05`, driven by `rows/suites.csv`)
- Path-routed mutation suites via `tools/mutate/run.py` (`C06`, driven by `rows/suites.csv` and local `mutants.csv`)
- Repo-wide ratchets (`tools/dup-scan/check.py`, `tools/core-line/check.py`) and domain checkers (`process.py`, `gates.py`, `determinism.py`, `forks.py`, `derpish.py`) when relevant paths change (`C07`–`C13`)
- Pasteable Markdown or JSON **review header** with a canonical SHA-256 receipt and path-mapped **AI-Edge Focus** handoff (`rows/ai_edges.csv`, `rows/header_sections.csv`)

## Try it or break it

```bash
python tools/review-prepass/prepass.py check
python tools/review-prepass/prepass.py --dry-run
python tools/review-prepass/prepass.py --base master
python tools/review-prepass/prepass.py --base master --format json
python tools/review-prepass/test_prepass.py
python tools/mutate/run.py tools/review-prepass
```

## Files

| File | Purpose |
|---|---|
| `rows/checks.csv` | Ordered deterministic checks, trigger path globs, blocking flags, timeouts |
| `rows/suites.csv` | Path-glob -> test command and mutant folder routes |
| `rows/hygiene.csv` | Diff-scoped security (XSS, CSP, `shell=True`, SQL interpolation, secrets, deserialization, archive traversal, git flag injection) and portability (`open()` encoding, CRLF, UTF-8 BOM, non-UTF-8, conflict markers, raw `sum()` in Derpish) rules |
| `rows/csv_rules.csv` | Structural and primary-key rules for touched CSV tables |
| `rows/ai_edges.csv` | Non-deterministic reviewer checklist mapped by touched subsystem (`T13`/`G10`) |
| `rows/header_sections.csv` | Ordered Markdown header sections |
| `prepass.py` | Stdlib-only runner and row validator |
| `test_prepass.py` | Unit, git integration, security/hygiene, CSV, receipt, and rendering tests |
| `mutate.csv`, `mutants.csv` | Self-proving planted breaks verified by `tools/mutate/run.py` |

## Known limits

- Added-line hygiene scans are regex-based and line-scoped; multi-line obfuscated sinks or subtle semantic bugs belong in the named AI-edge review (and new bug classes become rows here or property tests under `W15`).
- File-content checks (`C02`–`C04`) and receipts always read commit blobs via `git show` for explicit `--head <ref>` runs and disk files only in `--head WORKTREE` mode. Subprocess checks (`C05`–`C13`) execute against the checked-out working tree at `--root`; if `--head` is an explicit commit and the checkout is dirty or on a different `HEAD`, subprocess checks are marked `INCOMPLETE` and the verdict never reports `READY`.
- `C06` runs `tools/mutate/run.py` without `--allow-skips` by default; pass `--no-mutants` for a quick pre-check (explicitly marked `SKIPPED` in the header so reviewers see the gap).
- Standard library only; no network access.

### Mixed Python runners

S21–S23 run the three custom kernel scripts alongside S01 discovery. S24 runs the B35 corpus for Derpish changes. Automatic routes run direct unittest subclasses as modules from their own directory with the repository root on the import path. Other files run as scripts, including custom runners next to discovered cases. A unittest result reporting zero tests blocks C05. Indirect subclasses and dynamic test factories need explicit suite rows.
