# Derpish gap speedrun: what gets lost going through Derpish

Will (2026-12-19): High Derpish should have been the language of process and workflow, and that only became visible
when small models wrote readable Derpish that didn't add up to the task. This fork looks for more gaps of that kind.

**Method.** First, 35 asks that people will plausibly bring, walked up to 3 hops out from 9 seeds: BI developer,
food pantry, teacher, small business, a team lead running AI agents, health plan analyst, game master, musician and
office worker. Each ask is split into meaning points (89 in all), and each point carries a sealed prediction, kept or
lost, under one of 18 categories. The rows were sealed in `rows/seals.csv`, commit 33919e1, before any model saw a
prompt. Then three blind legs ran, each by a different reader:
forward (write the ask as Derpish, core + High words only, with `missing:` lines), back (another family reads only the
steps and restates the ask), judge (marks each point kept or lost). `gaps.py` builds every packet and scores it.

## Round 1: Claude leg (Haiku forward, Sonnet back, Haiku judge)

- **60 of 89 meaning points were lost** going through Derpish, and **11 of them silently**. Silent means the model
  wrote no `missing:` line, so the Derpish reads fine and is wrong, which is the failure Will spotted.
- 65 `missing:` lines, 0 invented words: Haiku keeps to the word list and says what it can't say.
- **31 mismatches against the sealed predictions**, the data this run was for:
  - Lost where we predicted kept (17). Strict thresholds (>1%, over $500, above 70: `at least` is wrong at the edge).
    Dropping the lowest of three (`smaller of` only takes two). Dedupe via `once` (it was written, but the
    back-reader didn't see it as dropping duplicates). Ranking by rate. `unsure as` not found for "note an open
    question".
  - Kept where we predicted lost (14). The model turned workflow state into data inputs:
    `count("sends back to Codex")` for "at most twice", `count(days from(...))` for a 45-day gap, a "version date"
    input for "the version before the tempo change". That's the data-first instinct: much of workflow can be state
    held as data, if Derpish gives it a name.
- Silent losses: order of actions 3, schedules 2, sign-off gate 2, plus single cases in fallbacks, ranking,
  conditions and vague words.

| category | points | lost | silent |
|---|---|---|---|
| acts toward people (C20) | 7 | 6 | 0 |
| who owns a step (C02) | 7 | 5 | 0 |
| order of actions (C01) | 4 | 4 | 3 |
| triggers and schedules (C03) | 6 | 5 | 2 |
| time spans and deadlines (C04) | 11 | 6 | 0 |
| conditions and exceptions (C05) | 8 | 5 | 1 |
| undo and versions (C08) | 5 | 4 | 0 |
| at the same time (C15) | 3 | 3 | 0 |
| ranking and top N (C11) | 10 | 5 | 1 |
| how sure we are (C07) | 7 | 4 | 0 |
| rounding and units (C13) | 2 | 2 | 0 |

## Structural gaps (rows/proposals.csv)

1. **Acts and doers** (G1, G4, G13). Derpish computes answers, but nobody *does* anything. The biggest cluster
   matches Will's workflow call: hand to, ask, tell, remind, then, wait for. Each act is a row (who, act, what, when,
   after), and provenance comes free.
2. **"Now" and moving forward in time** (G2): `today`, `days after`, `days between`. This hit last week, last year,
   overdue, by the 5th, and within 30 days.
3. **Schedules and triggers** (G3): `every`, `when`.
4. **Strict comparisons** (G5): `more than`, `less than`.
5. **List building blocks** (G6): first n of, last n of, smallest in, largest in.
6. **Versions and undo** (G7): `as it was at`. The store is append-only, so undo is a read plus a new row, never a
   delete.
7. **Guesses and "about"** (G8): `is within`, plus an unsure kind for a person's guess to check.
8. **Bounded repeats and turns** (G9), **rounding** (G10), **whole-unit share out** (G11).
9. **Findability, not missing words** (G12). `in order of`, `your way`, `unsure as` and `once` exist, but a model
   didn't reach for them, or a reader didn't read them back. These need phrasing rows, not new words.

## Next

Other families run the same legs blind (bus cloud.000214: Codex, Gemini, ChatGPT, BEAST locals), plus a non-Claude
re-judge of this round. Then a round 2 after the Derpish thread lands any of G1-G12, with the same sealed asks,
to see which losses close.

## Round 2: same sealed asks on PR 611's words (7013f93, 89 words)

Same legs and readers as round 1: Haiku forward, Sonnet back, Haiku judge. **65 of 89 kept (73%, up from 33%), 9
silent (down from 11).** The train bar is 85% and 2 silent, so it isn't met yet. Points lost now:
- **Deadline vs trigger.** "by Friday noon" was written as `when("Friday noon"; ...)`, so a deadline read as a
  start time (silent). This needs a deadline word, `by`.
- **Purpose.** 3 of 3 "why" points were lost: the audit purpose, the misread dice, the summary. Nothing carries a
  reason. This needs `because` / `so that` (a why column on act rows).
- **Order and gates across acts.** "Publish waits for Priya's check" and "build, then review, then merge" were lost
  silently. `then` and `wait for` exist, but Haiku didn't chain the acts with them, and "Codex builds" had no act
  (it wrote "no build word" where `hand to(Codex; build the fix)` would do). Worked examples in the word list
  would help, since the prompt shows only each word's says line.
- **once vs put together.** For dedupe Haiku picked `put together`, whose says line also says "each one only once",
  and the reader lost the dedupe.
- **unsure as misused.** The kind slot got a topic, and disagree / cannot judge weren't found for "keep both" and
  "open question" (2 silent). A check that the first slot is a kind, plus phrasings like "open question" -> cannot
  judge, would catch these.
- Loop "until the end" and the music words: `until` (bounded by an event) is a High candidate, and the music
  words belong to the music Dialect pack.
