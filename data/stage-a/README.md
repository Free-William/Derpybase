# Stage-A data

- **`inputs/`**: 55 CSV files, as three invented payers would send them. See [Reading the data](../../docs/04-reading-the-data.md).
- **`planted/planted_cases.csv`**: where each of the 61 stage-A planted cases is, what breaks, and the expected handling in words. It holds no numbers; those belong to the answer key.
- **`SHA256SUMS`**: a digest of every file, so anyone can confirm they have the exact frozen inputs.

## The blind-build rule

If you're building something to be scored against the answer key, **don't open `planted/` until your outputs are hashed and posted.** It's an honour system, the same one the team used for its earlier blind scoring.

## How these files were made

- The steward's generator ran **inside a WebAssembly sandbox** with no network and no disk writes. It printed each file in chunks.
- The host saved a file only when every chunk, and then the whole file, matched the SHA-256 digests the generator declared.
- A second full run reproduced every file byte for byte, apart from one rule's wording that was deliberately changed between runs.
- **The generator is unpublished until the stage-A answer key is published** (decision F-G1), so the key writer is never shown how the scenario was produced.
- Generator revision: `gen-stage-a r4 2026-11-29` (decisions revision 1). Seed: `20261129`. Revision r4 changed only what revision 1 required: 33 line end dates (the declared line date contract, R-LINE-DATES), one added counterexample claim processed in the final load, and the reference tables (load rows, cutoff windows, rule wording). Every other row is byte-identical to r3, so reviewers' citations of r3 rows still hold.

## Status

These are the **proposed** stage-A inputs. They freeze together with the [stage-A decisions](../../scenario/freeze-decisions-stage-a.md), once the team has validated both. If validation changes a decision, the files are regenerated and the new digests replace these. Nothing is edited by hand.
