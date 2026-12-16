# Does Derpish get less "Derpy" as bigger models retell it? (2026-12-16)

Will asked whether Derpish sentences start out simple and get less so as bigger models translate them. This is a quick test: one run per cell, so treat the results as anecdotes, not a measurement.

**Setup.** The source was the `explain` text of three programs: `came by ambulance` (healthcare/returns/any leg), `families served` (business/food pantry) and `last covered day` (healthcare/heronwood/eligibility). Every model got the same instruction: "rewrite in plain English for a colleague who will act on it; keep every rule exact". There were two conditions:
- **One hop:** Haiku, Sonnet and Opus each retold the source.
- **Chain:** Haiku retold the source, Sonnet retold Haiku's version, and Opus retold Sonnet's.

No local small model was run, because this container can't download weights. BEAST can run them through Ollama.

**Register.** For a matching sample of each retelling's prose, we counted the share of words that fall outside the Derpish core (lexicon plus terms). The source itself is 0%, as check T1 requires.

| Retelling | Words outside the core |
|---|---|
| Haiku, one hop | 3.9% (8 of 205) |
| Opus, one hop | 8.5% (18 of 212): arrival, broader, transfer, currently, describes... |
| Chain end (Opus after Sonnet after Haiku) | 7.7% (15 of 195) |

Haiku left the text almost as it was. Sonnet tidied the layout: "x = ...", and brackets became "(here 15)". Opus rewrote the most: "Set *how* to...", "multiplied by", "whichever is smaller".

**Meaning.** Every step, value and source survived in all five retellings. Two quieter losses did not:
1. Opus (one hop) changed "[here: 15]" to "currently 15". In Derpish, *here* means "set at this scope", so the retelling turned a place into a time.
2. In the chain, Haiku kept "under the other reading". Sonnet dropped it. Opus then stated the rule as plain fact, so the reader no longer learns that this is one of two readings (14 vs 19, see `unsure.py`). That is the uncertainty loss `rows/unsure.csv` names: *readings*, where one is chosen without the question being asked.

**Answer to the question.** Yes, the register gets more polished as the models get bigger, and the drift accumulates along a chain. The rules themselves stayed exact. What slipped were the small scope and uncertainty words ("here", "the other reading"), which carry the most meaning per word.

**Next fix (not built yet):** treat "here" and "reading" as words a retelling must keep, and have `kept()` check them. Better still, parse each retelling back into rows, as T3 already does for the source, so any drift shows up as a diff.
