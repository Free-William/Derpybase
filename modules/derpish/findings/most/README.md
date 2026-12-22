# Most Derpish

Will (2026-12-22) asked for a third register, Most Derpish. It's a human-facing skin that brings back tiny-kaiju "Derpy" energy and maps exactly onto plain Derpish (the little voice) or High Derpish (the butler voice). Models don't need to read it, so it can trade plain wording for charm, but it must never lose context.

## What it's made of
- `rows/most.csv`: the same shape as `rows/skins.csv` (`skin, voice, from, to, why`), as phrase swaps plus an optional line ending (`@end`). It's made of data.
  - `skin` is `most` over the little voice, `most-high` over the butler voice, and `most-high-<home>` for a home's flavour over High Derpish.
  - Unlike skins, its swaps may use any word, because Most Derpish is cosmetic. The T1 core-words check doesn't apply to it.
  - Swaps never touch names (`*like this*`) or quoted text.
- The gate is T8: every program at every scope must read back through the skin as exactly the same step rows. Test t63 also shows that a lossy swap gets caught.
- The rows here are seed rows. They prove the frame works, and they aren't the register itself.

## The question
Which base gives the best results? The options are recorded as fork `tongue-most-derpish`:
- over-derpish
- over-high
- over-high-homes
- model-reads-most

The bars are in `score.csv`: lossless, reach, charm, kind, still clear, short and homes.

## Writing rows that read back
- A `to` must not already occur in plain lines. If it does, reading back turns that ordinary text into the `from`. For example, `of` to an empty string fails.
- Swaps apply in row order and undo in reverse order, so a later row may build on an earlier one.
- `@end` adds a few words to the end of each line. Keep it short, and keep it free of `*` and quotes.
- To check your rows, run `python3 derpish.py build && python3 test_derpish.py`. T8 lists any line that no longer reads back.
