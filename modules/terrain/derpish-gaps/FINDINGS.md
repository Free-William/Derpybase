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

## Round 3: PR 611 at cf087b8 (93 words), three Haiku samples

Kept 57, 63 and 50 of 89 (mean 64%), with 17, 9 and 11 silent. Round 2's single sample kept 65 of 89,
two more than the best Round 3 sample. Even that closest pair disagreed on 18 points. Round 2 alone kept 10
and Round 3 B alone kept 8. Across the three Round 3 samples, 33 points were always kept, 15 were always lost
and 41 varied. The train bar uses the mean of at least three samples per family.

For a historical replay, point `DERPISH_DIR` at `modules/derpish` from `cf087b8` and score copies of
`runs/r3/haiku` and `runs/r3/bc`. Both results files reproduce exactly. Using the vocabulary from `26f9257e`
instead marks `once` in n01 (all samples) and `rounded to` in n13 (C) as invented. That changes 14 element
rows across four replies, with no change to kept points or silent losses.

(The harness also missed steps written as `#1 word(...)`. That's fixed, and the round was rerun.)

Lost in all three samples, i.e. real gaps:
- **`once` reads as "one time".** Readers restate `once(claims)` as "go through the claims once", so the dedupe is
  lost silently 3 of 3. The word's name misleads, whatever its says line says. Proposal: rename it, or add a
  display phrase, "without repeats".
- **share out still reads as cents-only.** Its says line says "cents", so Haiku refuses to share boxes 3 of 3.
- **At the same time (C15)** was never given a word. Proposal: `together(a; b)`, ending when both are done.
- **Reasons said in passing** ("I misread the dice", "so we can audit"): `because` exists, but nobody used it.
  Purpose clauses need a phrasing nudge, or a worked example in the says line.
- **`wait for(x; 1)`.** The bare number reads as a count, not a time. Make the unit part of the says line
  ("for {2} days").
- **The publish gate** (ask Priya, then publish only after): `then` chained the wrong pair in 2 of 3 samples.
- **Rubric artifact.** "Kept as an open question" vs `unsure as(cannot judge)` is judged lost 3 of 3. That reading
  is arguably fine, so this is a scoring issue, not a word gap.

## Round 4: PR 611 at bedc25a (94 words), three Haiku samples

72, 72 and 62 of 89 kept (mean **77%**), 10, 10 and 13 silent. Lost in all three:
- **Unnamed acts.** "publish", "summarize" and "send a text" have no doer, and `hand to` needs one, so Haiku writes
  "no word publishes" and leaves them out. A doer-free act (`do(what)`) and a channel on `tell` are needed.
- **Reasons and waits.** `because` and `wait for` exist but weren't used for "since I misread the dice" or "wait a
  day for the lead", 3/3.
- **At the same time.** `together` exists but wasn't used for the A/B split or for "wait for both".
- **"About 200", "keep both values".** is within and unsure disagree weren't found.

## Other families on the round-1 words (master), Sonnet back + Haiku judge

These are the box agents' blind forward runs (bus cloud.000214). Read them beside Haiku's round 1 (29 of 89).

| writer | kept of 89 | silent | note |
|---|---|---|---|
| Codex | 63 | 7 | quotes the acts as values: `hand`-like steps written as text inputs |
| ChatGPT | 57 | 8 | |
| ChatGPT (codex exec, gpt-6.2) | 52 | 7 | 4 asks with no steps |
| qwen3.5:4b | 22 | 3 | 195 missing lines; wrote the says lines filled in, not word(input) |
| qwen3.5:9b | 16 | 7 | same shape problem |
| gpt-oss:20b | 6 | 1 | gave up: every ask written as missing lines only |

The GPT family kept roughly twice what Haiku kept on the same words: it carries the meaning in free-text inputs
("check the totals against finance") instead of declaring it missing. That's honest-looking, but it hides the gap.
Local models can't produce the word(input) shape from a says-line list at all, which matches HDF-8 (0/360). PR 619's
butler lines plus a worked example are the fix to test next.

## Round 5: butler fork (PR 619, 832c8ac) and the plain-English control

**Control.** Haiku wrote each ask as plain-English steps (any words), then the same Sonnet reader and Haiku judge
scored them: **87 of 89 kept (97.8%)**, 2 lost (the vague "most" and "about 200", which arguably should be
questions back anyway). That's the ceiling of this instrument. **99.3% can't be measured against these 89 points
with one reader and one judge**, because plain English itself scores 97.8%. Proposal: measure Derpish as the gap
to the control on the same asks (target: within 0.7 points of plain English), over 1,000+ points from fresh
sealed asks, with two judges from different families and a third breaking ties.

**Butler arm.** Butler lines plus one example per word: 67, 55 and 67 kept (mean **71%**), silent 12, 6 and 12.
That's no gain over 611's says lines (77%, within the noise), so the register of the word list isn't what limits
Haiku. Lost in all 3 butler samples:
- Acts with no named doer or with a channel: "text each lead", "email the code", "reopen the task", "summarize
  the notes". The model has no doer-free act and no channel on tell.
- "Within 30 days after discharge": is within was used, but the "after" direction is lost.
- "But nothing this year": the set difference got dropped (it was kept in earlier rounds, so this is new to watch).
- "At the same time, half each" (together not used for a split).

## Round 6: PR 611 at 2b82efa (98 words), three Haiku samples

81, 78 and 74 of 89 kept (mean **87.3%**), silent 5, 10 and 8. The plain-English control on the same instrument is
97.8%, so the gap is now about 10 points (round 4: 21). Lost in all three:
- **"Nearest open site"**: written as `next after` (next in a list), not nearest. Proposal: High `nearest of(list;
  thing; by)` = first of in order of distance, or a phrasing.
- **"Wait for both"**: `together(A; B)` reads back as "run them together" with no wait, because the reader sees only
  the step names, never the says lines. A word's NAME has to carry its meaning for a reader who never saw the
  list. Proposal: rename to `both at once`, or pair it with `wait for(both)` in the example.
- **"Summarize the notes"**: still "no word", because phrasings.csv never reaches the writer (the prompt shows says
  lines only). So phrasing rows only help a pipeline that runs meet() first. Proposal: put "summarize, explain,
  draw" in your way's says line or example.
- "Most students" is lost in the control too, so it's a should-ask point, not a Derpish gap.

## Fresh sealed asks (f1): 208 asks, 416 points, written blind by Codex and ChatGPT (PR 620)

Run on PR 611 at b6f1ea2 (the words after six rounds tuned on the first 35 asks). Three Haiku samples, Sonnet
reader, Haiku judge, and a plain-English control through the same reader and judge.

| run | kept | silent losses |
|---|---|---|
| Derpish sample a | 78.4% | 46 |
| Derpish sample b | 83.7% | 48 |
| Derpish sample c | 76.4% | 52 |
| **Derpish mean** | **79.5%** | 49 |
| plain-English control | 95.2% | 20 |

**Gap to plain English on fresh asks: about 16 points** (10 on the tuned 35, so roughly 6 points were fitting to
those asks). The workflow categories hold up on fresh asks: acts toward people 4% lost, repeats 3%, sign-off
gates 5%, who does a step 11%. What still loses most (Derpish lost % vs control lost %):
- purpose / why: 72% vs 39% (hard even in English; `because` is rarely used)
- rounding and units: 33% vs 8%. There's no round down/up ("how many full 30 cm strips"), and lengths in words or bars
- time spans: 31% vs 0%. Durations and offsets: "hold the price for ten days", "two bars before I come in"
- order of actions: 23% vs 3%. "Before we list them online" was dropped where `do` would fit
- undo: 22% vs 0%. "Undo the hint without refunding the coin": there is still no `undo(act)`
- conditions: 21% vs 4%. A new kind showed up: **assignment under constraints** ("keep siblings apart even if
  one kid works alone"), which nothing in Derpish can say

## Held-out set 2 (Gemini's 124 asks, 423 points, never used for any fix), PR 611 at 13c8fc5

| writer | kept | silent |
|---|---|---|
| Haiku a / b / c | 75.2% / 77.1% / 68.3% (mean **73.5%**) | 69 / 63 / 90 |
| Haiku with one prompt line: "add because() when the request gives a reason" | **81.3%** | 36 |
| plain-English control | 93.4% | 28 |

The held-out gap is about 20 points (12 with the because line). One added sentence in the writer's instructions
was worth +8 points and halved the silent losses. **Purpose went from 70% lost to 21%** (control 29%), and
conditions, durations and retries all improved too. That's the strongest single result so far: guidance on how
to write matters as much as which words exist, so it belongs in the training data.

Still lost most on the held-out set, writer-independent: vague words (control loses them too: they should become
questions), rounding/units 52% (control 0%), where a fact came from 43% (control 0%), who owns a step 33%
(control 3%), undo 28%.

## Other families on fresh set 1, same reader and judge (words: PR 611, around 13c8fc5)

| writer | kept | silent | gap to plain English (95.2%) |
|---|---|---|---|
| Codex | **91.6%** | 25 | 3.6 |
| ChatGPT family (gpt-6.2) | **90.9%** | 25 | 4.3 |
| Gemini | 85.1% | 41 | 10.1 |
| Haiku (3-run mean, b6f1ea2) | 79.5% | 49 | 15.7 |
| qwen3.5:9b (local, untuned) | 34.1% | 57 | 61.1 |

**The words are close to enough for strong writers**: Codex and ChatGPT land within 4 points of plain English on
asks they never saw. Most of what's left is the writer, which is exactly what training the 4B model is for. An
untuned 9B local model gives up early (393 missing lines) and loses 61 points. Haiku sits in the middle and is
the most useful canary.

## Held-out f3 (asks/fresh3 = f3-codex-beast d4926222 + f3-chatgpt-beast fd250ce5; 120 asks, 400 points; PR 611 5dff63e7)

Claude legs (Haiku writes, Sonnet reads back, Haiku judges), three samples per arm, arm names hidden from reader and judge.

| arm | samples kept | mean | silent (mean) | missing lines |
|---|---|---|---|---|
| no habits | 79.6 / 70.5 / 92.2 | 80.8% | 27 | 47 / 50 / 10 |
| all 5 habits (rows/habits.csv) | 69.0 / 91.0 / 75.0 | 78.3% | 20 | 44 / 10 / 69 |
| plain English (do(any words)) | 99.5 | 99.5% | 2 | 0 |

- The swing between samples (69 to 92) follows how often the writer gives up: samples with about 10 `missing:` lines score 91-92%, samples with 44-69 score 69-80%. Whole asks were written as only `missing:` (17-24 per bad sample), almost all hands-on steps: measure a gap, move a clapper, play middle C, pair two people, call off practice. `do()` covers these, but its says line lists only desk actions (publish, list, post, file).
- The reason habit holds on new asks: purpose lost 54% without it, 23% with it. Silent losses drop from 27 to 20.
- Skill (who can do what, e.g. "I can bind thatch but can't drive the punt") is the worst category: 64% lost without habits, 49% with them.
- Per-habit arms (one habit at a time) come from the box families' forward legs.

### f3 rerun on PR 611 ddda6f84 (do() reads as any action, hands-on habit, can / who can)

All six habits, 3 Haiku samples: 95.0 / 91.2 / 95.0, mean 93.7% (was 78.3% on 5dff63e7). Missing lines fell from 10-69 per sample to 2-12, and the samples now sit within 4 points of each other. Silent losses (about 20 per sample) are now most of what's left: reason 19% lost (short purposes like "for the newsletter", "for the tally"), quantity 17% (nearest gram, nearest five minutes, one decimal place written as whole numbers), skill 15%, condition 12%. f3 fed these fixes, so it is now dev data: the next bar needs a fresh set.

## Held-out f4 (asks/fresh4 = f4-codex-derpy 9b4e0e0f + f4-gemini-derpy 498f27cf; 120 asks, 400 points; PR 611 1eb70fce, GAPS_HABITS=all)

Never used for a fix. Haiku writes, Sonnet reads back, Haiku judges; 3 samples: 92.8 / 91.2 / 92.0, mean 92.0%. Plain English 99.5%. Gap 7.5 points, samples within 1.6 points. Missing lines 0-12, silent losses 29-32 per sample (now nearly all the loss).

Biggest losses (share of points lost across the 3 samples):
- Who is allowed to do something ("only the duty manager may change it", "only a certified crane superintendent may authorize"): 19-33%. New gap; no word says permission.
- Matching two lists by a key (gate tickets to the release list by bill of lading): 23%.
- Time windows ("deposit due within 10 days", "parked over 72 hours"): 20%.
- Units and precision (kilometres, kilograms, Celsius to 0.1, inches to hundredths): 15-17%.
- Who does a step, named in passing ("the linen cart runner handles the diversion"): 16%.

## Held-out f5 (asks/fresh5 = f5-chatgpt-beast 06311304 + f5-gemini-derpy 1bef2af7; 120 asks, 393 points; PR 611 9c857d89, GAPS_HABITS=all)

Never used for a fix. Haiku, 3 samples: 92.1 / 96.2 / 90.6, mean 93.0%. Plain English 99.5%. Gap 6.5 points (f4: 7.5, f2: 20).

The f4 fixes hold on new asks: matching two lists 1-4% lost, units and precision 5%, hands-on steps 3%, time windows 8%. What's left is spread thin:
- Conditions and small qualifiers (18%): "start at row three", "include the appendix", "Saturday postal returns included", "for my view".
- Reasons (24% in one half): "one spot can spoil a shelf", "twins share one costume", "allow time for recasting".
- Counting and positions (20%): every fifth row, number starting at one, count characters, one code per line.

## Word-removal (shrink) runs on f5, PR 611 d7e5dc79 (R40-R42 in), GAPS_HABITS=all, GAPS_DROP=<list>

f5 fed R40-R42, so these numbers compare arms against each other, not against the bar. Haiku, 3 samples per arm; shrink/usage.csv counts each word's uses in 1,800 Haiku replies on f3-f5.

| arm | words shown | samples kept | mean | silent | share of steps that are do() |
|---|---|---|---|---|---|
| all words | 123 | 96.2 / 96.2 / 97.5 | 96.6% | 14 / 13 / 10 | 12% |
| cut never-used (shrink/cut-unused.txt) | 94 | 93.1 / 95.7 / 96.7 | 95.2% | 14 / 13 / 7 | 13% |
| cut used 3 times or fewer (shrink/cut-rare.txt) | 80 | 95.9 / 98.0 / 99.0 | 97.6% | 15 / 8 / 2 | 12% |

- Showing the writer 80 words instead of 123 costs no measurable meaning (both within the ±2-point sample noise), and writers don't fall back on do() more often.
- This measures meaning kept, not what compiles: the cut words (share out, divide each, undo, without repeats, first n of ...) may still matter for exact programs. They are candidates to keep in the language but leave off the writer's default sheet, opening on demand.
- R40-R42 (detail habit, position words, reasons as facts) took f5 from 93.0% to 96.6% with all words; needs a fresh set to confirm.

## Held-out f6 (asks/fresh6 = f6-codex-derpy 2e01258a + f6-gemini-derpy 27fc0aba; 120 asks, 400 points; PR 611 d7e5dc79, GAPS_HABITS=all)

Judges: Gemini primary, blind, all runs (PR 725); Codex slices on BEAST (PR 723) and DERPY (PR 722). No Claude judge. 4 of the Codex half's 10 fields echo earlier sets (README); "no echo" leaves them out.

| arm | Gemini judge, samples | mean | without echo fields |
|---|---|---|---|
| all 123 words | 90.0 / 91.8 / 92.8 | 91.5% | 93.4% |
| 80-word writer sheet | 91.2 / 73.8 / 89.8 | 84.9% | 85.6% |
| plain English | 100.0 | 100% | 100% |

- Strict-judge gap to plain English: f4 16.8, f5 12.2, f6 8.5 points.
- The 80-word sheet isn't cleared: one of three samples (rare-b) fell to 73.8% with 39 flagged and 66 silent losses. Its missing lines include ordering and position asks ("longest hull first", "the next three lockings") that cut words like first n of and next after would cover. The other two samples match the full list. Codex's slices agree: full about 91%, reduced 83.5%, with rare-b the outlier. The Haiku-judged shrink result on f5 was too lenient to show this.
- Remaining losses on the full list are spread out: requested actions such as play, draw and plot (12%), exceptions and preservation such as "retain unmatched recordings" and "no intervening cut" (19%), thresholds (13%), aggregates such as median and rate per supplier (13%), and before/after comparisons (16%).

## Held-out f7, freeze measurement (asks/fresh7 = f7-codex-beast ed757aa4 + f7-local-derpy 88d49216, qwen3.6:35b; 120 asks, 400 points; PR 611 f0b15816, every word shown, GAPS_HABITS=all)

Gemini primary judge, blind and arm-shuffled (PR 756); Codex DERPY slice (PR 751). Haiku writes, Sonnet reads back.

| arm | samples | mean |
|---|---|---|
| all words | 92.0 / 91.0 / 89.5 | 90.8% |
| plain English | 100.0 | 100% |

Strict-judge gap to plain English by fresh set: f4 16.8, f5 12.2, f6 8.5, f7 9.2. The last fix round held the line but did not move it, so per Will's pick (one more round, then freeze) the words freeze at 611 f0b15816.

Codex paired quarter slice on f7 (PR 751, 30 asks x 4 runs, 99 points each): control 99, full-a 88, full-b 85, full-c 88 kept, in line with the Gemini judge.

Cross-family check at the freeze (PRs 765, 768): Gemini wrote the f7 steps on the same words, Codex back-read them blind and Gemini judged: 383/400 = 95.8%, against 90.8% for the Claude Haiku writer. So the words carry most asks when the writer is stronger; much of the remaining gap is the writer, which supports resuming training on the frozen words.

Known gaps at freeze (f7, share of points lost): ranking and top-n with direction ("sort by descending conflicts", "top three high-risk") 35%; conditional tie-breaks 29%; exceptions ("exclude the timeout whistle", "omit patient names") 23%; relations like "descending median delay" 20%. Nearly all losses are silent: the writer drops a detail without flagging it, which is writer behaviour for training to teach.

Driver: runs/drive.py (one shared copy; GAPS_PAIR names the two sealed halves and their id prefixes). Pairs used: f3 asks/f3-codex-beast/rows,asks/f3-chatgpt-beast/rows,F3C,F3G; f4 f4-codex-derpy,f4-gemini-derpy,f4cd,fg; f5 and shrink f5-chatgpt-beast,f5-gemini-derpy,F5B,f5g; f6 f6-codex-derpy,f6-gemini-derpy,D6,f6g; f7 f7-codex-beast,f7-local-derpy,f7cb,f7ld.
