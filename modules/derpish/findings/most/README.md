# Most Derpish

Will (2026-12-22) asked for a third register, Most Derpish. It's a human-facing skin that maps exactly onto plain Derpish (the little voice) or High Derpish (the butler voice). Models don't need to read it, so it can trade exact wording for charm, but it must never lose context.

Will, 20:33Z: no kaiju-specific bits. The words should flow better coming out of the mouth of someone childlike: simple, warm, curious, easy to say aloud. So "First," instead of "Step 1,", and "written down for" instead of "recorded for".

## What it's made of
- `rows/most.csv`: the same shape as `rows/skins.csv` (`skin, voice, from, to, why`), as phrase swaps plus an optional line ending (`@end`). It's made of data.
  - Two branches (Will, 20:37Z), each over both bases:
    - Branch 1, `most-kid` (over Derpish) and `most-kid-high` (over High Derpish): childlike English with made-up contractions and words you can work out from their parts ("pile'd up", "you telled me", "flip-side of").
    - Branch 2, `most-kid-fun` and `most-kid-high-fun`: fun to say first, more derived words and a few made-up ones ("plopped in plops", "blurbles about", "Oobly!"). Each one stacks on branch 1.
  - A home's flavour is `<branch over High>-<home>`, such as `most-kid-high-hearth` or `most-kid-high-fun-hearth`.
  - A skin named `<base>-<more>` stacks on `<base>` when `<base>` has the same voice: the base's rows come first, then its own.
  - A `from` that starts with `^` matches only at the start of a line, such as a step number.
  - Unlike skins, its swaps may use any word, because Most Derpish is cosmetic. The T1 core-words check doesn't apply to it.
  - Swaps never touch names (`*like this*`) or quoted text.
- The gate is T8: every program at every scope must read back through the skin as exactly the same step rows. Test t63 also shows that a lossy swap gets caught.
- Claude wrote the rows here as a first full set (137 rows, both branches). The box forks try to beat them.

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

## Home lexicons and misses
- Will (20:48Z): each home can grow its own lexicon on top of the shared one. Since it maps exactly, no model ever has to speak or know it: models get the crosswalked Derpish or High Derpish line, and the lexicon is only what people see. Hearth and Lantern have the first lexicons, in `most-kid-high-fun-hearth` and `most-kid-high-fun-lantern`.
- Will (20:50Z): there can be as many Most Derpish versions as we like, as long as they map cleanly. Words that don't map show where Derpish may need to grow. `most_misses(T, skin, line)` names them, and they're logged in `rows/most-misses.csv` (source, skin, fragment, nearest word, proposed, where). That feeds the usual word admission: a word joins core only if it recurs across unrelated fields. Otherwise it's a Dialect pack term or a home's lexicon word.

## Will's pick
Will (2026-12-22 21:32Z): "Branch one over High Derpish seem to be consistent winners from my perspective." So `most-kid-high` is the default, and the home word lists grow on it first (`most-kid-high-<home>`; Hearth and Lantern so far). The other variants stay saved as rows and fork options. The blind box entries can still beat it within this combination. Recorded on fork `tongue-most-derpish` as option kid-over-high.

## Bringed, goed, peoples
Will (2026-12-22 22:06Z): the "bringed instead of brought" kind of word, which linguists call overregularization. It's a rule, not a hand list. `rows/overreg.csv` holds irregular words with a kid form and a kind (past, plural, more), and a skin row `@overreg` with kinds such as `past|plural|more` applies them to whole words outside names and quoted text, keeping capitals. Branch 1 (most-kid and most-kid-high) has it on. Each kid form is unique, so it reads back to one word. High Derpish lines hold few irregular words (mostly "taken away from", which becomes "taked away from"), so it shows most in the little ones' questions and in what people bring to it.

## Gentle by default, kid words as a switch
Will (2026-12-23, card): gentle wording is the default, and kid words are a switch any home or person can turn on. Blind judges preferred Codex on BEAST's gentler version (PR 973): 0 kindness flags, curious-kid voice 28 of 30, all 7 homes named. They read the made-up kid words (telled, writ-down, same-same) as baby talk on 15 of 30 lines. `rows/most-defaults.csv` names the two settings:
- default: `most-kid-high-gentle`, with homes at `most-kid-high-gentle-<home>`.
- kid words on: `most-kid-high`, with homes at `most-kid-high-<home>`.
The gentle layer has a `@kidwords,off` row, which also turns off the bringed rule. "found in" replaces "put down for", because the small 4B model read "put down for" as writing into a field.
