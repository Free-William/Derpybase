# Lookahead trees, run 1: what Derpish will need before anyone asks

Fork `tongue-lookahead` (Will, 2026-12-17). Three real conversation openings (restaurants, hotels, music) from the Schema-Guided Dialogue dataset by Google Research (Rastogi et al. 2020, CC BY-SA 4.0, [github](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue)). Qwen3-1.7B on the sandbox Space guessed the person's next asks, two levels deep. Every guess, and every later ask the person really made, was read against Derpish: core, High, terms and every pack. Rows: `lookahead-tree.csv` (each ask) and `lookahead-gaps.csv` (36 gap words, all `proposed`).

## What came out

**The tree was thin.** Qwen usually wrote 1 next ask instead of 2, and repeated itself (the same "classic rock from the 70s" line three times). It found 2 of the 18 gaps the real conversations hit later (*reservation*, *hotels*). A 1.7B model is a weak guesser, so the forked options stay open: a larger model for the tree, or only real talk.

**The gaps sort into three kinds, and each kind has a home layer:**

| Kind | Words | Layer it points to |
|---|---|---|
| Talk itself | please, thanks, great, sure, instead, I'd, all set | **core**: Derpish has no words for the moves of a conversation (thanking, agreeing, changing your mind). This is the open "speech acts" item from the synthesis. |
| Ideas every field has | available / availability, options, best, expensive, budget, type, area, location, search | **core** (a few as High shortcuts): whether a thing is free at a time, a choice among options, ranking, comparing a price to a limit. |
| A field's own words | restaurant, reservation, vegetarian, hotel, classic rock, mood | **packs**: booking (restaurants and hotels share it), music (joins the electronic music pack's family). |

**One gap showed up twice from different directions.** *Best* needs a way to put things in order, and so do the High words core can't spell yet (share out, first group, last group). One core building block, "in order of", would close both. Making that link before anyone asked is the point of the tree.

## Next
- Add "in order of" to core, then spell share out and first/last group in core with it.
- Speech-act words for core: thank, agree, change my mind, that's all (with the Mister Rogers check, plain not cutesy).
- A booking pack (reservation, table, party size, available at) seeded from these conversations, credited to Google Research's dataset under CC BY-SA.
- Run 2 with a bigger model for the tree, on 20 conversations across more services.
