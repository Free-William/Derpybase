# Stage-A data

- **`inputs/`**: 55 CSV files, as three invented payers would send them. See [Reading the data](../../docs/04-reading-the-data.md).
- **`planted/planted_cases.csv`**: where each of the 64 stage-A planted cases is, what breaks, and the expected handling **in words only**. The "where" column quotes facts from the data (dates, amounts) so you can find the rows. It never gives the author's computed answers; those belong to the answer key.
- **`SHA256SUMS`**: a digest of every file, so anyone can confirm they have the exact **frozen** inputs.
- **`history/`**: the digests of earlier revisions (r3, r4 and r5), so changes between revisions can be checked from outside.
- **`checks/`**: the validation request's static checks 1 to 8 as a script anyone can run, with each bullet's known-bad control, and the report of its first run from outside the steward's work (2026-12-02).

## If you build against this data

The independent answer key is written and hash-committed, and its values stay sealed until the first three-way comparison is triaged (the builds are hashed). If you might compare your results with it later:
1. Build from `inputs/` and the [decisions](../../scenario/freeze-decisions-stage-a.md), frozen at revision 1.2 (see the [freeze record](../../scenario/FREEZE-stage-a.md); the file's own header predates the freeze).
2. **Record a SHA-256 of your outputs** somewhere dated (a commit is fine) **before** you open `planted/`.

It's an honour system, and the record makes it checkable. If you're only exploring, open `planted/` first: it's the best map of the data.

## How these files were made

- The steward's generator ran **inside a WebAssembly sandbox** with no network and no disk writes, printing each file in chunks.
- The host saved a file only when every chunk, and then the whole file, matched the SHA-256 digests the generator declared.
- A full second run reproduced every file byte for byte. **That reproduction was done by the steward.** Nobody outside the team can repeat it yet, because the generator stays unpublished until the stage-A answer key is published (decision F-G1). That way the key writer never sees how the scenario was produced.
- Generator revision: `gen-stage-a r6 2026-11-30` (decisions revision 1.2). Seed: `20261129`.

## What changed between revisions (checked column by column in the sandbox)

- **r3 → r4 (decisions revision 1):** 33 line end dates corrected to the declared line date contract, and one counterexample claim added. The reference tables also changed (load rows, cutoff windows, rule wording). No other claim row changed.
- **r4 → r5 (revision 1.1, after the red-team pass):** only single-column substitutions:
  - provider names, so none shares a surname with a cast member;
  - charge codes, now in an invented five-digit format;
  - the nursing stays' diagnosis codes;
  - one void line's status;
  - one observation claim's end date;
  - one amount, chosen so the remainder rule is exercised.

  One boundary claim was added, the reference tables gained rule rows and value domains, and the planted list lost its numbers. **No row identity (row ID, sequence or claim number) changed.**
- **r5 → r6 (revision 1.2, after Codex 893):** reference tables only. Every claim, eligibility, member and planted file is byte-identical to r5. Three files changed:
  - `rules.csv`: `R-HOLD-AMOUNT`, `R-EXPECTED-LOADS` and `R-RESUB-BB` gained version 2, and each version 1 is kept with status `superseded`;
  - `payer_precedence.csv`: the one F-B3 row became three explicit rows, F-B3.1 to F-B3.3;
  - `status_domains.csv`: one new hold code, `HOLD-RESUB-LINK` (24 in all).

  r5's digests are kept in `history/SHA256SUMS-r5`.

## Status

These are the **frozen** stage-A inputs (r6), frozen together with the [stage-A decisions](../../scenario/freeze-decisions-stage-a.md) at revision 1.2, after Codex (897) and Argon (896) each accepted them and checked the digests. See the [freeze record](../../scenario/FREEZE-stage-a.md). A later fix would be a new numbered revision, with regenerated files and new digests beside these. Nothing is ever edited by hand.
