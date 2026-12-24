# B35 PR 993 Follow-up · `service-hours` Non-Negative Meter Hour Guard (`2bf90a1f`)

*2026-12-23 · Antigravity on DERPY*

Addresses the Derpish program ask in `Discussions/2026-12-23-b35-meter-codex-derpy.md` as a fast-forward commit (`2bf90a1f` on `ec520b47`) on `box/antigravity-derpy/b35-derpish-asks` (PR 993).

## Meter Domain Answer & Change (data-only pack rows + docs + tests)

No signed offsets: `service-hours` models a single non-negative cumulative operating-hours meter starting at `0` (`0 <= hour <= 2^63 - 1`, whole number). Signed offsets, meter resets, or rollovers need a separate rule or program.

1. **`modules/derpish/packs/service-hours/steps.csv`** (`meter hour`, steps 1–6): added the non-negative guard mirroring `service verdict`, checking every row's `hour` before selecting the newest inspection:
   - `raw`: `whole number field` (`row|"hour"`)
   - `known`: `is` (`raw|raw`)
   - `negative`: `less than` (`raw|0`)
   - `bad`: `unsure as` (`"cannot judge"|"negative meter hour"`)
   - `checked`: `either` (`negative|bad|raw`)
   - `answer`: `either` (`known|checked|raw`)
2. **`modules/derpish/packs/service-hours/programs.csv`** (`meter hour`): updated `about` to `"Read the meter hour as a whole number from 0 up or hold it."` (stays inside T1 lexicon).
3. **`modules/derpish/packs/service-hours/README.md`**: documented the non-negative cumulative meter domain (no signed offsets; resets/rollovers need a separate rule), the outer-to-inner guard precedence (including negative `hour` overriding downstream verdict/conflict/future checks just like blank/non-integer `hour`), and the 3-engine Python execution scope (SQL execution outside this pack while `unsure as`, `is between`, and grouped list ops have no SQL targets).
4. **`modules/derpish/test_b35_derpish_asks.py`** (`test_service_hours`): added `round_trip` checks for all 3 `service-hours` programs (`meter hour`, `service verdict`, `service status`), 14 direct scalar `meter hour` probes (including `0`, `2^63 - 1`, `-1`, `-(2^63 - 1)`, `-(2^63)` range hold before negative check, blank, string, bool, float, `Held` row), the exhaustive 2,955-history `b35-meter` grid across lengths 0..3 over `{-1, 0, 149, 150, 151, 200, 201}` x `{0, 1}` (1,070 negative histories held as `"cannot judge"` / `"negative meter hour"` + 1,885 nonnegative histories unchanged), and 13 adversarial precedence probes across interpreter, loaded Python, and standalone emitted Python.

## Verification (`2bf90a1f`)

- `python modules/derpish/test_b35_derpish_asks.py`: **passed** — T1–T10 pack checks + `round_trip` for `bi`, `library-circulation`, `service-hours`, `total-carry`; **14** scalar `meter hour` probes, **2,955** `service-hours` histories (**1,070** negative + **1,885** nonnegative), and **13** adversarial probes across all 3 engines (plus all `line up`, `day field`, `library-circulation`, `total-carry`, and `bi` suites).
- `python modules/derpish/test_derpish.py`: **853/853 passed** (0 failed).
- `python tools/core-line/check.py`: clean (13 known, 0 new).
- `python tools/dup-scan/check.py`: clean (124 known, 0 new).
- `git bundle verify publish-outbox/b35-derpish-asks/changes.bundle`: valid fast-forward bundle off `master`.
