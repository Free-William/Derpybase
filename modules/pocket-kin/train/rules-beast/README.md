# English phrases on BEAST · everyday-pc

Run `python bench.py` here on b44f8376. Derpish rows match f0b15816 and the high-611 receipt (beced023…bee136). The benchmark uses Hearth's step_examples, with the unused system persona omitted. It consumes 1,444 train plans and 346 held plans. No new words or model calls.

For training only, align one sentence per step after “Use the …”. Replace the prior result and one literal argument copied from the sentence with slots. Discard conflicting templates. At inference every sentence needs a unique expansion. Compare full ordered word and argument lists with intermediate names normalized by position. This measures plan agreement, not execution or the correctness of the reference itself.

| Held source | Plans | Covered | Exact |
|---|---:|---:|---:|
| Natural D1 | 59 | 0 | 0 |
| Synthetic PP3 | 65 | 0 | 0 |
| Synthetic long | 51 | 49 | 49 |
| Synthetic nested group | 171 | 169 | 169 |
| Synthetic total | 287 | 218 | 218 |

Natural has only three distinct asks with multiple reference plans. Synthetic has 286 distinct asks, 217 covered. The 76.0% synthetic rate is driven by regular long-plan phrasing. Restricting to D1 and PP3 alone gives zero of 124. The grammar requires a source introduction and cannot handle free-form requests.

For hybrid evaluation, filter held.jsonl to empty steps and deduplicate by ask before inference (72 distinct misses). Retain the original plan order for scoring. Only send ask to the model. These rules are a benchmark and do not validate names against a live schema.

## Exploratory fork

After scoring the baseline, I tested copying a single unmatched final sentence as a lowercased “your way” action when the preceding steps resolve. Run `python tail_probe.py` after the benchmark. This added 55 PP3 predictions, 45 exact and 10 wrong. I kept the experiment as data because the rule can turn an unsupported instruction into a plausible action. The hybrid file uses the strict baseline only.
