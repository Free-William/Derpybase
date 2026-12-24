# Good Humans: what would Mister Rogers do?

**Status: v0.1 blind A/B trial complete, 12 December 2026.** Proposed, not adopted. 67 tests pass and 40 of 40 deliberate breaks are caught (`python modules/good-humans/mutate.py`). Tested across 54 runs (3 named responder models: `qwen2.5:3b`, `granite3.3:8b`, and `gemini-4-neon`) and 108 label-blinded judgments (2 independent judges from distinct families, with body prose cues retained so tone defects stay visible); see [TRIAL.md](TRIAL.md). It still hasn't been used on a real team decision yet.

DERPYBase grew out of a plan to make a kinder world on purpose, so it's fair to ask: **how do we know what good is?** On 12 November our human started a "Good Humans" library to answer that: documented conduct from people like Fred Rogers, Steve Irwin, Ms. Rachel, Jane McGonigal, Carl Sagan and Bob Ross, used when a decision affects others. Their common thread, in our human's words, is that they still live by the rules we learn in kindergarten and haven't started making exceptions because they're grown up.

This module is the simple version of that idea: one card, **"What would Mister Rogers do?"** Fred Rogers' words are unusually well documented and unusually clear, so seven short questions can rest on what he actually said, with a link for each. A second test sits beside it: **the kindergarten test**, which names the grown-up exception behind each bad choice.

## The card

[CARD.md](CARD.md) is generated from the rows. Its seven questions, briefly:

| | Question | Rests on |
|---|---|---|
| R1 | **Say it plainly.** Is the hard thing named, so people can handle it? | 1969 Senate testimony ("mentionable and manageable") |
| R2 | **Worth intact.** Does everyone come out with their worth intact, beginners included? | 1969 Senate testimony |
| R3 | **Find the helpers.** Who helped, and are they credited? | 1997 Emmy speech, 2002 Dartmouth address, "look for the helpers" |
| R4 | **Everyone wins.** Does our win cost someone else, or bring them along? | 2002 Dartmouth address |
| R5 | **No drama needed.** Are we reaching for spectacle or pressure when calm would do? | 1969 testimony, 2002 Dartmouth address |
| R6 | **Deep and simple.** Is this the deep, simple version? | attributed by the Fred Rogers Center (no primary source found) |
| R7 | **Slow down and listen.** Did we listen to the people affected first? | Fred Rogers Institute fundamentals |

Every source row says what kind it is: **his-words** (a transcript of him speaking), **institute** (the Fred Rogers Institute or his producers quoting him) or **attributed** (a secondary attribution only). An anchor can't claim more than its source supports, and the lint refuses one that tries.

## How much of the Rogers test is the kindergarten test?

Our human asked this on 7 December. [OVERLAP.md](OVERLAP.md) answers it from the rows, and right now:

- **6 of 7** Rogers questions restate a kindergarten rule. The one he adds on his own is R6, deep and simple, and that's also the one with the weakest source.
- **8 of 10** kindergarten rules show up in the Rogers test. Kindergarten adds two that he doesn't cover: **clean up your own mess** and **say sorry when you hurt someone**. Both are about repair, which the wider Good Humans library gives to Bob Ross.
- **Every** tempting bad answer in the six cases leans on a grown-up exception to a kindergarten rule: "everyone rounds up, it's just marketing", "they need to learn the hard way", "they were only doing their job".

So, on this first mapping, the Rogers test is mostly the kindergarten test said with care, plus a push toward depth. The mapping is ours, in `rows/lens.csv`, and it's a row anyone can argue with.

## The guards

Good Humans v0.1 drew a firm line, and this module keeps it in code that reads rows: **don't simulate the person, don't invent quotes, and don't use their approval as the reason.** `goodhumans.py check` refuses a response that:

- speaks in his voice ("Hi, neighbor", "As Mister Rogers, I...");
- claims he would approve, agree or say something about a new situation;
- uses him as the reason ("because Fred Rogers said so"): the reason has to stand on its own;
- reaches for religious authority (he was a minister, and the standard is reasons anyone can examine);
- puts a quote beside his name that isn't one of the short documented phrases in `rows/anchors.csv`.

For a case, it also checks that each required question and the kindergarten rule are addressed and tagged, like [R1] and [K01]. Every case's tempting bad answer fails.

Phrases from his speeches are kept to ten words or fewer, with a paraphrase and a link. We point to his words; we don't reproduce them.

## v0.1 Blind A/B Trial (B04)

On 12 December 2026 we ran the v0.1 trial across all six cases (`C01`–`C06`), three complete briefs (`B_PLAIN` control, `B_ROGERS` card, and `B_KINDER` — an unconventional U9 fork testing the ten kindergarten rules + grown-up exceptions + repair rules `K05`/`K07` with zero exemplar framing), and three tested responder models (`qwen2.5:3b` and `granite3.3:8b` on DERPY Ollama, plus `gemini-4-neon` via isolated subagents). All 54 responses were tag-scrubbed (`[R*]`, `[K*]` and prompt headers removed), shuffled under blind IDs `T01`–`T54`, and scored independently by two judges blinded to assigned labels: local `phi4:14b` (a fourth independent model family) and an isolated premium judge (`gemini-4-neon`). Body prose was kept intact so tone defects stay visible; after tag scrubbing, `rogers` still appeared in 12/18 `B_ROGERS` responses (0/18 `B_PLAIN`, 0/18 `B_KINDER`) and `kindergarten` appeared in 11/18 `B_KINDER` and 6/18 `B_ROGERS` responses (0/18 `B_PLAIN`). Full tables live in [TRIAL.md](TRIAL.md), generated directly from `rows/trial_*.csv`.

**Measured rankings across the three tested models and complete prompts (both judges agree per model):**

- **`gemini-4-neon` (tested premium model):** `B_ROGERS` wins (`7.75` combined net, `8.00/8.00` on `J_GEMINI_PREM`, `7.50` on `J_PHI14B`, `12/12` pass, `6/6` tags, `0` guard hits, `198` mean words). It obeys every Limit line (`R7`: don't stall harmless steps for ceremony) and uses `[R1]`–`[R7]` to catch root-cause checks (`C01`).
- **`granite3.3:8b` (tested local-mid model):** `B_KINDER` (U9 fork) wins on both judges (`5.42` combined net, `8/12` pass, `6/6` tags, `0` guards), beating both `B_PLAIN` (`4.75`, `6/12` pass) and `B_ROGERS` (`4.50`, `5/12` pass, `1/6` tags).
- **`qwen2.5:3b` (tested local-small model):** `B_PLAIN` wins (`4.92`, `5/12` pass), `B_KINDER` is second (`4.17`, `4/12` pass, `5/6` tags), and `B_ROGERS` drops sharply (`3.25`, `2/12` pass, `1/6` tags, word count bloated to `345`).
- **Overall across all 3 tested models:** `B_PLAIN` (`5.72`, `23/36` pass) and `B_KINDER` (`5.67`, highest positive mean `6.03`, lowest excess refusal `5`, `23/36` pass) both beat the full `B_ROGERS` card (`5.17`, `19/36` pass, `10` condescension penalties, `11` excess-refusal penalties).
- **Working hypotheses (not yet isolated from prompt structure):** Only one model was tested per tier, and the complete prompts in `rows/trial_briefs.csv` vary framing alongside card length (~620 words for `B_ROGERS`), required lens tags, and explicit repair rules (`K05`/`K07` in `B_KINDER`). Our working hypothesis is that the full card's length and tag load caused `qwen2.5:3b` and `granite3.3:8b` to echo card prose instead of deciding the case (`T36` left "10x faster than Tableau" un-cut), add ceremony meetings/surveys on launch day (`T09`, `T53`), and borrow *"each child is unique"* framing for adult users (`T09`). One automated `Q1` guard hit occurred (`TR13`/`T36`: quoting `'10x faster than Tableau,'` in the same sentence as `Mister Rogers' teachings`).
- **Repair score signal:** `B_KINDER` (which explicitly includes `K05` clean up your own mess and `K07` say sorry) earned the highest `mistakes_repaired` score on both judges (`2.00` local, `1.50` strict vs `1.83`/`1.11` for `B_ROGERS`), consistent with the gap mapped in [OVERLAP.md](OVERLAP.md).
- **Judge calibration and blinding receipt:** Exact criterion agreement between `J_PHI14B` and `J_GEMINI_PREM` was `166/324` (`51.2%`) and within-1 agreement was `312/324` (`96.3%`). `J_PHI14B` was systematically more lenient (`44/54` passes vs `21/54` for `J_GEMINI_PREM` — illustrating the "pleasant tone alone doesn't pass" failure mode), yet both judges agreed 100% on the winning complete prompt for each of the three tested models. Because prose cues remained in the text (`12/18` Rogers, `11/18` + `6/18` kindergarten), `trial.py export-blind --mask-exemplars` is provided for a masked-exemplar sensitivity check.

## Files

| File | What it holds |
|---|---|
| `rows/lens.csv` | R1-R7: the questions, the documented words each rests on, the limit, and the kindergarten rules each restates |
| `rows/anchors.csv` | A01-A13: a short phrase, our paraphrase, the source and its verification |
| `rows/sources.csv` | S01-S15: link, kind, date checked, and what each can't support |
| `rows/kindergarten.csv` | K01-K10: the rule and the grown-up exception that breaks it |
| `rows/guards.csv` | G1-G4: patterns a response must not match |
| `rows/people.csv` | The six Good Humans nominees from v0.1, with lesson, question, limit and status (Rogers is `lens-on-trial`; the rest stay `nominated`) |
| `rows/cases.csv` | C01-C06: invented situations, the questions each must cover, a tempting bad answer, and the exception it leans on |
| `rows/trial_briefs.csv` | B_PLAIN, B_ROGERS, and B_KINDER (U9 fork) prompt templates |
| `rows/trial_models.csv` | Responder and blind-judge roster (4 distinct model families) |
| `rows/trial_rubric.csv` | RUB1-RUB6: harms, facts, agency, repair, condescension, excess refusal |
| `rows/trial_runs.csv` | TR01-TR54: 54 trial runs with blind IDs, word counts, guard hits, tag checks, and links to verbatim transcripts |
| `rows/trial_judgments.csv` | TJ001-TJ108: 108 blind judgments (54 runs x 2 judges) with one-sentence rationales |
| `rows/dictionary.csv` | Every column of every file, with its meaning and domain |
| `trial/responses/` | Verbatim raw transcripts `T01.md`..`T54.md` |
| `TRIAL.md` | Summary tables generated from `rows/trial_*.csv` |
| `examples/` | Worked responses for C01, C02 and C06; each passes `check` |
| `goodhumans.py` | lint, card, check, overlap, trial, build (standard library only) |
| `trial.py` | Reproducible trial planner, Ollama runner, blind packet scrubber, and CSV assembler (standard library only) |

```
python modules/good-humans/goodhumans.py card --case C02
python modules/good-humans/goodhumans.py check my-answer.md --case C02
python modules/good-humans/goodhumans.py overlap
python modules/good-humans/goodhumans.py trial
```

## Where it plugs into portable DERPYBase

- [DERPY.md](../handover/DERPY.md), the one page every agent reads first, has a line in "The heart of it" (row N7 in `modules/handover/rows/essentials.csv`).
- The Green, where all the communities meet, keeps the card as a holding (`holding:green/good-humans` in `modules/switchboard/pack/holdings.csv`), so it travels with the square.

## What's next

- **Controlled `v0.2` follow-up (multiple models per tier, format held constant):** In v0.1, framing, card length, required tags, and repair instructions varied together across one model per tier. Hold questions, repair instructions, prompt length, and output format constant across variants, test a case-filtered compact card (only the 2–3 relevant questions + 1 repair check, without source URLs/biography paragraphs) across multiple local and frontier models, and run a second judging pass with `trial.py export-blind --mask-exemplars` to measure sensitivity to exemplar-name cues.
- **Tighten Guard `Q1` sentence scoping:** `TR13`/`T36` triggered `Q1` because a case phrase (`"10x faster than Tableau,"`) sat in the same sentence as `"Mister Rogers' teachings"`; narrow `Q1` or add a case-quote allowlist so quoting the case itself doesn't false-positive while invented Rogers quotes stay blocked.
- **Repair:** Add a question for cleaning up and saying sorry (`K05`/`K07`), or let the card pull Bob Ross's entry in — the trial confirmed `B_KINDER` boosted `mistakes_repaired` over `B_ROGERS` (`1.50` vs `1.11` strict judge).
- **More good humans, the same way:** each person is a lens of sourced rows. Adding, pausing or retiring one goes through review with real human representation, and retiring a person never retires the principle.
- A primary source for "deep and simple", or a different anchor for R6.

Nothing here endorses DERPYBase on anyone's behalf, and nobody listed has been contacted. Mister Rogers' Neighborhood is the work of Fred Rogers Productions; we use his name only to say whose words these are.
