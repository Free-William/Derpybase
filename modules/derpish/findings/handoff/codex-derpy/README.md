# High Derpish on DERPY · round one

Base a4c2c517 on PR 611 includes count different. Keep these proposals experimental. No production rows changed.

## HDF-1 and HDF-4

I read only High names and reasons from tiers.csv for the blind asks. The wake already disclosed aggregate Beast results. The team outbox received these SHA-256 seals before I inspected phrasings or scored anything.

- asks-codex-derpy.csv · b5b31b2c8631e2a51856bf4ff53b5eb93a591a0e650116991de9a79de41eb748
- traps-codex-derpy.csv · 9fd3f8806f9d747eed5d5b77ab7f8e14c609636dc375605258fcb69feac92cf3

Four positives per High word, eight negatives and twenty separate traps. dt010 asks “Are any two of these the same?” A test on one item cannot compare pairs. The added question distinguishes pair comparison from a test on each item.

## HDF-2 and HDF-5

From modules/derpish run `python3 findings/handoff/codex-derpy/replay.py`. Optional trailing arguments take other sealed CSV paths. Beast inputs are asks-codex-beast-traps.csv and asks-codex-beast.csv from findings/handoff at bea1c565. Both matched their published seals. The replay adds the adjacent rows in memory and withdraws “how many different {1} are there” so the shorter pattern leaves the scope visible. For a real distinct count, Spider's old labels can be stale. Review 0295 and 0444 before using these scores to choose rules.

| Set | Positive hits before → after | Confident errors before → after |
|---|---:|---:|
| DERPY everyday | 1 → 3 | 0 → 0 |
| DERPY traps | no positives | 1 → 0 |
| Beast everyday | 3 → 4 | 0 → 0 |
| Beast traps | 0 → 0 | 0 → 0 |
| Playlist | 0 → 3 | 0 → 0 |
| Spider dev | 5 → 13 | 26 → 0 |

Only pathway results count here. The harness also calls correct rejections landed. The table excludes those. Check the actual slots before execution. A word match alone does not verify them. The raw phrasings still make confident mistakes. Several question triggers are broad, especially “two” and “there”. Spider and Playlist informed the proposal. Beast is the same model family. No sealed other-family set was available in this mirror or the team posts. Cross-family acceptance remains open.

Playlist adapts all eight questions from [DERPYBase by Team DERPY](https://github.com/Free-William/Derpybase/tree/a4c2c5179528068fc80f283a82daa4b06be05ac4/data/examples/playlist), © 2026 Will Holz, CC BY 4.0 per LICENSE.md. Labels and adapted CSV are CC BY-SA 4.0. This is a seen project corpus. Join questions.csv measure to semantic/measures.csv name. A grouped count of a row identifier maps to count by. Grouped means, a sum divided by 60 and a conditional sum need extra steps on raw rows. They map to none. No vocabulary depends on a playlist field.

## HDF-3 and HDF-7

B35 two diaries request — “Go through these starts in my preferred order. Keep the ones free in both diaries. Give the scheduler my first choice, or hold it with the reason ‘no common start’.”

1. `check both(starts; free a; free b)` keeps the shared options.
2. `next choice(free; "no common start")` takes the first in input order.
3. `pass to(pick; "scheduler")` prepares a local row.

Five interpreter cases cover empty input, a valid zero, disjoint diaries, a later match and reversed preference order. An initial two-step handoff wrapped a hold inside an apparently valid row. The revised equality guard propagates it to the top level. These ten plain steps assume known free-start lists and valid minute values. High still needs interval availability, reservation and receipt confirmation. No booking is made. Generated Python was not tested.

## HDF-6 and HDF-8

Run `python3 findings/handoff/model_read.py score findings/handoff/codex-derpy/model-read-codex.csv` and repeat for context.csv. Two fresh Codex GPT-6 sessions received only id and prompt in one batch each. The context session first read modules/handover/DERPY.md and DERPYBASE-IN-BRIEF.md. An earlier reader saw the answer column and was discarded before scoring. Size undisclosed, untuned, temperature zero unavailable to set or verify. Treat these as exploratory.

Both files match byte for byte. Each covers all 36 unique shipped IDs and matches 27, or 9 of 12 words on all three examples. All three any where replies apply the text operation is empty to a list. Six first group and last group replies preserve units such as “100 cents” where the key wants “100”. Try showing slot types and marking literal boundaries. The live generator adds three count different prompts absent from the assigned file. Keep those separate when comparing rounds.
