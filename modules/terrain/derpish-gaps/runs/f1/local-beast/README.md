# Gaps f1: the forward leg on a local model

2026-12-19, BEAST. Model: qwen3.5:9b, untuned. Requests: `asks/fresh1/rows`; words from `modules/derpish` at 13c8fc53.

**The leg is complete (208 replies) but weak: 56 of 208 are cleanly formed steps, and 86 give no steps at all.** It is
ready for back-reading and judging. Expect a low score.

| leg | replies | steps | "missing" lines | no steps | cleanly formed |
|---|---|---|---|---|---|
| local qwen3.5:9b | 208 | 323 | 393 | 86 | 56 |
| Codex | 208 | 617 | 31 | 0 | 208 |
| ChatGPT family | 208 | 671 | 11 | 5 | 203 |
| Gemini | 208 | 1,266 | 127 | 0 | 208 |

"Cleanly formed" means it has steps, every line can be read, every word is in the list, and each `#n` points to an earlier
step. It says nothing about meaning.

- **It gives up early.** Most replies flag something as missing, often something the words can say.
- **It points at steps that don't exist.** 134 steps refer to themselves or to a later step, usually `#1` in the first line.
- **It keeps to the words.** It invented only one.
- **73 steps have the wrong number of inputs,** and 4 replies hit the length limit.

## How it was run

- One prompt per request, not one batch file. Temperature 0, seed 1, thinking off, 600 tokens at most.
- **The prompt differs from the other legs':** two worked examples were added before the request, as the job suggested. One of
  them has a `missing:` line, which may encourage more of them. `run.py` has the exact text.
- qwen3.5:9b was picked after trying the first 16 requests on four models, judged on form only. hermes3:8b, gemma4:e2b and
  gpt-oss:20b all left unreadable lines; gpt-oss:20b gave 9 clean replies of 16 to qwen's 6, but took 9 times as long.
- The run and the choice of model used neither the categories nor the meaning points.