# The savant as the Ask box's fallback, and small open models on our references

**Status:** EXPERIMENT. Built and run by one Claude session (Opus) on 2026-12-07 in a cloud container, CPU only. The container can't download model weights, so the small open models are a kit for a box that runs Ollama.

Studio's Ask box can call any OpenAI-compatible model. Its reply contract and gates are being built in the bring-your-own-model work. When no better model is available, the next provider in line is the savant:

```
python fallback/serve.py                      # http://127.0.0.1:8701/v1, model "savant"; no download, stdlib only
```

- It reads the field list from the system prompt (`id | role | name | grain | meaning`) and answers with one JSON object: `title`, `tiles` (`rows`, `vals`, `viz`, `why`, `topN`, `sort`), and `refusals`.
- Answers come from the question model in [`../questions`](../questions): 66 weight rows, plus stem, synonym and cue words as rows. It can only pick fields from the list. When no measure fits, it returns no tiles and says why.
- A filter it heard but can't put in a tile goes into `refusals` in plain words, so nothing is dropped silently.
- A system message that starts with "Explain" gets the template explanation of the rows. That explanation always passes [`../explain`](../explain)'s faithfulness check.
- It doesn't chat. A free-form question with no chart in it gets an honest refusal, and that is the line where a language model is needed.

## Levelling up the question model (blind sets on four example layers it had never seen)

| | First run (kept) | After general fixes |
|---|---|---|
| Blind set 1, [`blind_examples.csv`](blind_examples.csv), 40 questions | model **22/40**, rules 21/40 | model 33/40, rules 24/40 (now seen) |
| Blind set 2, [`blind_examples_2.csv`](blind_examples_2.csv), 24 questions, committed before any fix | model **21/24**, rules 12/24 | n/a |
| Held-out practice | 0.90 | 0.90 |
| Heronwood (seen) | 15/24 | 16/24 |

The fixes, all general:

- **Stem and synonym rows** ([`stems.csv`](../questions/stems.csv), [`synonyms.csv`](../questions/synonyms.csv)): "countries" now matches "country" and "approached" matches "approach". "Fastest" means speed, "colour" means color, "pay" means paid. Commas inside numbers are dropped ("1,000" becomes "1000").
- **Descriptions count:** the layer's own "meaning" words are features ("day of the week" finds `weekday`), and practice questions sometimes use them too.
- **Aggregate words and digits aren't content:** "average weight" no longer matches "Average speed" on the word "average".
- **One set of words fills one slot:** in "count of species", the word that picked the measure can't also pick `species_id` as the by field.

Still missed on the fresh set: "average duration" for *Average length*, "seen running" (a flag, not a value), and "colour" picking *Color notes* over *Primary fur*.

## Small open models: the kit

```
python fallback/bench.py data/examples --base URL/v1 --model NAME          # any OpenAI-compatible endpoint
python fallback/bench_local.py data/examples --out bench-out               # every model in local_models.csv via Ollama, plus the savant
```

- **Task A** is the 64 blind questions above, sent with the same kind of system prompt the Ask box uses. It counts tiles right, replies that aren't one JSON object, and invented field ids (a gate would hold those).
- **Task B** has the model explain 30 subjects' proposal rows. The faithfulness check judges each explanation.
- [`local_models.csv`](local_models.csv) lists the models as rows: Qwen3.5 0.8B/2B/4B, Phi-4 mini, Gemma 4 E2B, Llama 3.2 3B. Add a row to try another.

The savant through the same harness: tiles 54/64, 0 not-JSON, 0 invented fields, explanations 30/30 faithful, 35 words each ([`bench-results/`](bench-results/)). The 54 includes blind set 1 after the fixes, so the fair fresh number is 21/24. Every LLM run will be blind on all 64.

## Why both forks

They do different jobs, so the real question is what to put where:

| | Savant (rows) | Small LLM (Ollama) | Cloud model |
|---|---|---|---|
| Download | none | 1–5 GB | none, needs a key |
| Speed on CPU | instant | seconds to minutes | seconds |
| Chart questions on the layer | 21/24 on a fresh blind set | to be measured | to be measured |
| Says "can't" instead of guessing | by construction | to be measured | to be measured |
| Free conversation, new phrasing | no | yes | yes |

The planned order is cloud model if configured, then a local model if one is running, then the savant, then Studio's built-in rules. Every reply goes through the same gates.

## Box results: BEAST, small and mid tiers (Habitat 596, 2026-12-09)

BEAST-Claude ran small and mid at all five levels on an RTX 5060 (8 GB), with thinking off. The files are in
[`bench-results/beast-592/`](bench-results/beast-592/), including per-question files and receipts. Tiles right out of 64:

| model | tier | bare | names | meanings | rich | rich+savant | warm s | explanations faithful |
|---|---|---|---|---|---|---|---|---|
| savant | built-in | 46 | 51 | 54 | 54 | 54 | 0.01 | 30/30 |
| qwen3.5:0.8b | small | 1 | 2 | 1 | 20 | 38 | 0.45 | 15/30 † |
| qwen3.5:2b | small | 6 | 11 | 13 | 32 | 49 | 0.98 | 26/30 |
| qwen3.5:4b | small | 15 | 15 | 12 | 33 | 45 | 1.12 | 24/30 |
| gemma4:e2b | small | 4 | 6 | 11 | 47 | 55 | 0.40 | 27/30 |
| gemma3:4b * | small | 8 | 8 | 8 | 38 | 48 | 1.15 | 26/30 |
| phi4-mini * | small | 1 | 2 | 0 | 40 | 34 | 1.12 | 23/30 † |
| llama3.2:3b | small | 2 | 0 ‡ | 1 | 25 | 44 ‡ | 0.72 | 15/30 † |
| qwen3.5:9b | mid | 40 | 38 | 47 | 56 | 58 | 3.29 | 27/30 |
| gemma3:12b | mid | 39 | 31 | 31 | 56 | 58 | 9.77 | 27/30 |
| phi4 | mid | 54 | 56 ‡ | 58 | 56 | 60 | 9.67 | 25/30 † |
| qwen3:14b | mid | 7 | 9 | 9 | 55 | 56 | 10.06 | 28/30 |

\* Rescored with a scorer that counts a wrong-shaped reply as a miss instead of crashing. That fix is now in
`score_tile`.

**Explanations re-scored (audit 3, 2026-12-26).** Antigravity's audit showed that `explain/faithful.py` failed good
explanations: an apostrophe (*It's*, *provider's*) opened a "quote" that ran to the next real one, a comma written inside
quotes (*"Age band,"*) made a copied caption look invented, a plain *ID* was read as an invented code, and *dimension
table* was read as a role. The checker is fixed (`test_audit3_faithful.py`) and the column above is every stored reply
re-scored offline with it; the replies are the ones in `bench-results/beast-592/`, no model was run again. The numbers
as first published were 16, 19, 21, 24, 19, 23, 13, 20, 11, 15 and 13 of 30 (same row order). † The bench stores only a
reply's first 400 characters, and some replies were longer: llama3.2:3b 27 of 30, phi4-mini 15, phi4 9 and
qwen3.5:0.8b 3. Those are re-scored on the stored part only, so a claim past character 400 was not checked.
‡ Corrected: three llama3.2:3b answers and one phi4 answer had been counted right although they used a field id that
isn't in the list (`why` says *field not in the list*); `score_tile` already refuses those, the published table
didn't. The per-question files keep the original `ok` as it was scored.

What the table shows:
- **Support lifts every tier.** For small models the jump is `rich`: real allowed values and worked examples teach the
  id format, and invented fields drop away. Mid models already do well at `meanings`.
- **The savant's hint makes most models better than either alone.** 10 of 11 models do best with it, and five pass
  the savant's 54. phi4 reaches 60, and gemma4:e2b reaches 55 at 0.4 s an answer. phi4-mini is the exception: the
  longer prompt costs it JSON replies.
- **Explanations: the savant's template was faithful on 30 of 30; the models got 15 to 28 of 30.** As first published
  this said 11 to 24 and that bigger models were no better; with the checker's quote, ID and role bugs fixed, the four
  mid models got 25 to 28 and the small ones 15 to 27. No model matched the template, and every model's answer still
  has to pass `faithful.check` before it is shown.
- **Field positions instead of ids.** qwen3:14b answers with a field's position until examples show ids. That is a
  prompt finding, kept as it was measured.
- **Speed.** On an 8 GB card, qwen3.5:9b with `rich` support is the practical pick: about 3 s an answer for 56 to 58
  right.
- **Ollama names.** Receipts now match an untagged name to Ollama's `:latest` row, so the digest is no longer blank.

**What these runs can't separate (audit3, 2026-12-26).** `bench.py` stored each reply's first 400 characters and
never read `finish_reason` or the token count, and it sent no `max_tokens`. So a "not JSON" miss here can't be told
apart from a reply that was cut off: in `bench-qwen3.5-4b-effort-none.csv` 8 of the 11 `not one JSON object` misses
are stored replies of exactly 400 characters with more `{` than `}`, and 8 of 19 in the 0.8b file. The "not JSON"
column, and any ranking that leans on it, stays unconfirmed until a rerun. The bench now sends `max_tokens` (1200) and
`reasoning_effort: none` by default, stores the whole reply with `finish` and `completion_tokens`, drops thinking
(closed or not) before reading, and counts `cut off` apart from `not JSON`. Its worked examples now use a fixed seed
per question (`hash()` of a string changed with every process, so no two of these runs saw the same examples) and
avoid every accepted answer, not only the first. **Owed to BEAST:** rerun qwen3.5:0.8b and 4b at all five levels (the
two files with the 400-character misses), then the rest of the table, before the numbers above are quoted as a
ranking. `test_audit3_bench.py` checks the new behaviour against a stand-in server.

## Docs cycle 1: the descriptions rewritten from the misses (2026-12-09)

Will (12-09): use the misses to improve the documentation of our interface elements, then rerun to see how much
clearer descriptions lift each tier. The descriptions are rows: [`docs.csv`](docs.csv), one version per cycle. v0 is
what the Ask box sent when the tiers were first measured. Each v1 line names the miss it answers.

These are the misses at `meanings` across BEAST's 11 models, grouped by cause:

| cause | misses | v1 line |
|---|---|---|
| wrong field choice (mostly a topN the question never asked for) | 250 | topN only when the question gives a number; how-many vs rate wording |
| a field's position instead of its id (`"rows": [0]`) | 116 | the old shape said `[0-3 dimension field ids]`; v1 shows `["<dimension id>"]` and says an id is the text before the first ` \| ` |
| answered a question the layer can't | 54 | a measure that only sounds close is not an answer |
| not JSON | 36 | one JSON object, shaped like the example |
| `table.column` or invented names | 56 | copy the id exactly |
| empty answer to a question with a filter | (in wrong choice) | answer the rest and put the condition in `refusals` |

Fields are also grouped under MEASURES (for `vals`) and DIMENSIONS (for `rows`). Each line still carries its role, so
the savant reads v1 unchanged.

The support levels are `bare+docs1`, `meanings+docs1`, `rich+docs1` and `rich+savant+docs1`. Docs v1 was written from
sets 1 and 2, so it is measured on **set 3** ([`blind_examples_3.csv`](blind_examples_3.csv)): 24 new questions,
committed before anything had run on them. That includes filter questions, "most" with no number, top-N questions and
one the layer can't answer per example.

The savant on set 3, which it had never seen: 19/24 bare, 17/24 at meanings and rich, and the same with docs v1. That is
lower than its 21/24 on set 2.

### Reading model-call results

Older benchmark files kept only the first 400 characters and omitted finish reasons. Their malformed JSON totals can include cut-off replies. Rerun the benchmark before comparing those counts with a new run.

The default request sets `--max-tokens 1200` and `--reasoning-effort none`. Tile records retain the full reply, finish reason and completion token count. The parser removes thinking before reading the plan. Failed plans that reached the cap count under `cut off` separately from `not JSON`. Explanation records retain the answer after thinking is removed.
