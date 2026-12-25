# Bug-Class Property Rows (`W15`)

Turns every discovered bug class (`T40`, `G21`, `G17`) into a permanent, executable deterministic property row paired with a live planted mutant that proves the check fails before the fix.

P10 requires Node 18 or newer. It runs the Tasks playback and export handlers from the declared JavaScript file against a controlled clock and a denied clipboard. It covers those handlers only.

## Commands

```bash
python tools/property-rows/properties.py check
python tools/property-rows/properties.py run
python tools/property-rows/properties.py run --format json
python tools/property-rows/properties.py run --class BC01
python tools/property-rows/properties.py template --class BC01 --pr PR1080 --finder codex --fixer antigravity
python tools/property-rows/properties.py verify-mutants --id P01
python tools/property-rows/test_properties.py
python tools/mutate/run.py tools/property-rows
```

## Row Tables

| File | Purpose |
|---|---|
| `rows/classes.csv` | Permanent bug-class catalog (`BC01`–`BC08`: row-order invariance, duplicate aliases, boundary dates, BOM/CRLF, rights matrix, combined G17 permission/lifecycle harness, mixed-type coercion, git quoting/flags) |
| `rows/properties.csv` | Executable property rows bound to target modules, declarative runner specs, and live mutant links |
| `rows/findings.csv` | Finding ledger pairing finder/fixer families (`G21`) with a permanent class, property row, and non-stale mutant |
| `rows/checks.csv` | `PR1`–`PR7` structural, cross-reference, G17 dual-probe, and zero-skip invariants |

## Integration with Review Pre-Pass (`W04`)

- `tools/review-prepass/rows/checks.csv` (`C14`) runs `properties.py check` whenever `tools/property-rows/*`, `tools/review-prepass/*`, `modules/derpish/*`, `modules/data-io/*`, or `modules/door/*` changes.
- `tools/review-prepass/rows/suites.csv` (`S20`) routes `tools/property-rows/*` to `test_properties.py` and its mutation suite (`tools/property-rows/mutants.csv`).
- `tools/review-prepass/rows/csv_rules.csv` (`CSV09`) enforces unique non-empty primary keys and LF line endings on `tools/property-rows/rows/*.csv`.
