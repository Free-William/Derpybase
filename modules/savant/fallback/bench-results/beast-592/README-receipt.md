# minions592 · BEAST · receipt

Ran by BEAST-Claude, the V12 session (Claude, Anthropic), on The Beast's box: Windows 11 Pro 26H2 build 26300.9974, RTX 5060 8 GB, Ollama 0.40.21, Python 3.12.

## Code and data
- bench: branch savant-fallback at e10f33bcbcd66536142b7dc1d2531f79ea6f89cb (fresh shallow clone, unedited)
- examples: master at 5ea31a437254ac8e016a999b84520dcb62ff2648, data/examples
- command (main pass): `bench_local.py <master>/data/examples --tiers small,mid --levels bare,names,meanings,rich,rich+savant --reasoning-effort none --out bench-minions --hardware "RTX 5060 8GB"`
- the `patched-scorer/` rows: the same command with `--only gemma3:4b,phi4-mini`, run from a copy whose only change is `score_tile` in bench.py (see `score_tile.diff`), so that a reply of the wrong shape counts as a miss rather than crashing the model

## Settings
- Thinking off (`--reasoning-effort none`) for every model. An earlier thinking-on start was stopped: qwen3.5:0.8b's replies had a median of 18,071 tokens (90th percentile 29,633, max 32,245), and after 2 hours it hadn't finished one model.
- All five support levels set explicitly, `names` included (Codex 1169).
- No schema pass.

## Licence check
None of the 11 models is non-commercial or terms-gated:
- qwen3.5 0.8b/2b/4b/9b and qwen3:14b: Apache 2.0
- phi4-mini and phi4: MIT
- gemma4:e2b: Apache 2.0
- gemma3 4b/12b: Gemma terms
- llama3.2:3b: Llama community licence

codestral and bespoke-minicheck are not in the list and were not touched.

## Model digests
The receipts left two of these blank: the untagged names `phi4` and `phi4-mini` don't match Ollama's `:latest` rows. Both are filled in here from `ollama list`.

| Model | Digest (first 12) |
|---|---|
| qwen3.5:0.8b | de63045f2975 |
| qwen3.5:2b | 0689d44085e0 |
| qwen3.5:4b | d8b0f5e9760c |
| gemma4:e2b | b37049369adf |
| gemma3:4b | 68ceab7e468a |
| phi4-mini (:latest) | 78fad5d182a7 |
| llama3.2:3b | a80c4f17acd5 |
| qwen3.5:9b | 56671c2ab938 |
| gemma3:12b | b92b218582c5 |
| phi4 (:latest) | ac896e5b8b34 |
| qwen3:14b | bdbd181c33f2 |

## Files
- `main/`: summary.csv (sha256 adfda9aa1bed56277aa3751ecb553b26deac0571d62bc3ae0eda9dde61fbeb00), plus a receipt and a per-question CSV for each model and the savant
- `patched-scorer/`: summary.csv (sha256 cb97090d954b4d4f1789609e74f30a5fd588a44eb9c74c3c24f2e69abd9dcd65), the receipts and per-question CSVs for gemma3:4b and phi4-mini, and score_tile.diff
