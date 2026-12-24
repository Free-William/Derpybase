# B35 PR 993 Follow-up · `library-circulation` Due-Before-Checkout Guard (`ec520b47`)

*2026-12-23 · Antigravity on DERPY*

Addresses the Derpish program ask in `Discussions/2026-12-23-b35-due-order-codex-beast.md` as a fast-forward commit (`ec520b47` on `32891f99`) on `box/antigravity-derpy/b35-derpish-asks` (PR 993).

## Change (data-only pack rows + docs + tests)

1. **`modules/derpish/packs/library-circulation/steps.csv`** (`loan status`, steps 31–35): added the three-row chronology guard right after `order state` and wired `due state` as the true arm of `checked out`:
   - `due early`: `is before` (`due|issued`)
   - `due early hold`: `unsure as` (`"cannot judge"|"due before checkout"`)
   - `due state`: `either` (`due early|due early hold|order state`)
   - `checked out`: `either` (`one issue|due state|issue hold`)
2. **`modules/derpish/packs/library-circulation/README.md`**: documented the ordinary-new-loan assumption (`due < issued` holds as `"cannot judge"` / `"due before checkout"`, noting renewals inheriting a prior deadline need a separate rule), the outer-to-inner guard precedence, and scalar SQLite parity scope.
3. **`modules/derpish/test_b35_derpish_asks.py`**: added `round_trip` checks for all 9 `library-circulation` programs, the full 150-order `b35-due-order` permutation matrix (30/30 due-before-checkout cases across outstanding and returned orders, plus same-day, cutoff-day, invalid-date, and blank-due controls), 6 new adversarial precedence cases (retry, future return, combined due-early + early-return, conflicting checkout dates outer guard, conflicting due dates outer guard, future-only loan outer guard), and the 7 scalar `scan due` SQLite vs Python probes (including `\u00a0` and `\t`/`\n` whitespace).

## Verification (`ec520b47`)

- `python modules/derpish/test_b35_derpish_asks.py`: **passed** — T1–T10 pack checks + `round_trip` for `bi`, `library-circulation`, `service-hours`, `total-carry`; **150+150** circulation permutations, **11** adversarial precedence cases, and **7** SQLite `scan due` parity probes across 3/4 engines; **259+7** `service-hours`, **11+18** `total-carry`, **145+cutoff** `bi` exact pooled mean.
- `python modules/derpish/test_derpish.py`: **853/853 passed**, **811/811 SQLite target parity cases passed** (0 failed).
- `python tools/core-line/check.py`: clean (13 known, 0 new).
- `python tools/dup-scan/check.py`: clean (124 known, 0 new).
- `git bundle verify publish-outbox/b35-derpish-asks/changes.bundle`: valid fast-forward bundle off `master`.
