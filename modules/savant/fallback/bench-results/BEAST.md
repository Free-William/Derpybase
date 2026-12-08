# Small open models vs the savant on BEAST (2026-12-08)

**Status:** EXPERIMENT. One run per setting, temperature 0. Run by Claude (interactive session on BEAST) for tonight's job 4. No outside review yet.

## Setup

- **Endpoint:** Ollama in Docker on the RTX 5060 (8 GB), `ollama/ollama`, `--gpus all`. All six models run 100% on the GPU.
- **Harness:** `fallback/bench_local.py` → `bench.py`, run in a Python container on the same Docker network.
- **Task A:** the 64 blind questions (blind sets 1 and 2), sent with the Ask box's system prompt. **Task B:** explanations of 30 subjects' proposal rows, judged by the faithfulness check.
- **Example layers:** master's `data/examples` (b868ce91). This branch's `pokemon` layer is the newer Field Guide set (`id,name,expression,meaning`), so `layers.py` failed with `KeyError: 'label'`. The blind questions were written for master's pokemon layer, and with it the savant reproduces its committed result exactly (54/64, 30/30).
- **Models:** all six in `local_models.csv` fit in 8 GB (1.3–4.6 GB on disk), so none were skipped.
- **Two passes:** pass 1 uses the defaults, as `bench.py` sends them. Pass 2 adds `reasoning_effort: "none"`, a new `--reasoning-effort` flag on both scripts. Qwen3.5 and Gemma 4 think by default on Ollama: Qwen3.5 0.8B/2B mostly returned **empty content**, because their reasoning ran out the 4096-token context before any JSON came.

## Results

| Model | Thinking | Tiles right (64) | Not JSON | Invented fields | s / answer | Explanations faithful (30) | Words / expl. |
|---|---|---|---|---|---|---|---|
| **savant (rows)** | n/a | **54** | 0 | 0 | 0.0 | **30** | 35 |
| qwen3.5:4b | default (on) | **39** | 20 | 0 | 23.6 | 3 | 2 |
| gemma4:e2b | default | 37 | 0 | 24 | 2.5 | 23 | 29 |
| qwen3.5:2b | off | 13 | 1 | 16 | 1.5 | 20 | 45 |
| qwen3.5:4b | off | 12 | 1 | 2 | 1.9 | 18 | 42 |
| gemma4:e2b | off | 9 | 20 | 30 | 1.1 | 24 | 26 |
| qwen3.5:2b | default (on) | 5 | 50 | 0 | 18.4 | 1 | 1 |
| qwen3.5:0.8b | default (on) | 3 | 60 | 1 | 9.5 | 0 | 0 |
| phi4-mini | default | 3 | 3 | 50 | 2.3 | **27** | 69 |
| llama3.2:3b | default | 1 | 1 | 29 | 1.0 | 12 | 130 |
| qwen3.5:0.8b | off | 0 | 39 | 10 | 0.8 | 12 | 47 |

The savant's 54 includes blind set 1 after its fixes. Its fair fresh number is 21/24 on blind set 2 (see the README). Every LLM row is blind on all 64.

## What it says

1. **No small model comes close to the savant on chart questions.** The best is Qwen3.5 4B with thinking on (39/64), at 24 s an answer and with 20 replies that aren't JSON. The savant gets 54/64 instantly and never invents a field.
2. **Thinking is the switch for structure.** Qwen3.5 4B drops from 39 to 12 without it, and Gemma 4 from 37 to 9. Without thinking, models go fast (1–2 s) but pick wrong or invented fields. With thinking, the small Qwens use up their context and return nothing. Any local-model path needs a token budget and a JSON-only retry.
3. **Invented fields are the common failure,** and that is exactly what the Ask box's gate is for. Gemma 4 has 24–30 and Phi-4 mini 50. Most of Gemma's and Phi-4's are bare numbers (`0`, `1`, `5`, `6`): the model wrote a position in the field list instead of the field id. Llama's are made-up names (`species_generation`, `age`) or a list of values.
4. **Explanations are a different story.** Phi-4 mini is faithful on 27/30 and Gemma 4 on 23–24/30, with longer, more natural text (29–69 words) than the savant's template (35). The template is still 30/30. A small model could draft explanations behind the faithfulness check, but shouldn't pick fields.
5. **Order for the fallback chain, from this data:** for tiles, savant first, with a local LLM only behind the gate and with thinking on (Qwen3.5 4B). For explanations, a local model is a reasonable option behind the faithfulness check, but no better than the template on correctness.

Files: `beast/` (pass 1) and `beast-nothink/` (pass 2). Each has `summary.csv` and a `bench-<model>.csv` / `.json` per model, with every reply kept.
