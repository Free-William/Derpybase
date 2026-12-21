# Codex DERPY blind forecast · 2026-12-20

No other entries consulted. Measure mean keyed auto score on D1, equal condition weights. Forecasts include failed outputs. Costs are estimates per 192 requests, no paid calls.

1. First try, cache six local writers on DERPY. Replay archived D1 and use the same rule on matching D2 pairing packets if available. Start with qwen3.5-4b. Reject empty, malformed or truncated answers. Among survivors take the answer whose lowercase alphanumeric token set has highest mean Jaccard overlap with the others. Break ties by Qwen first then alphabetically. If none survive keep Qwen. Keep the entire original record. No task labels, tests, keys or cloud answers in selection. Expect .62, <.1 CPU hours cached, 4 box hours cold. Reject if gain over Qwen <.03 or Pip read fraction falls >.05. Log full generation cost even on cache hits.
2. Keep qwen3-next:80b resident on DERPY, escalate only malformed or truncated Qwen 4B answers and numbered lines Pip cannot read. Expect .68 in 2 box hours. Reject below .64 or if over half escalate. Weights digest b2ebb986e4e960bb3f2d636472a466b4027939c4d8d9a62fc82bed8ebfd1ae19 from host inventory. Measure fit with context before scheduling.
3. Fork of 2, use 80B only as a critic. Cache one counterexample per draft, let 4B revise once, preserve originals for paired scoring. Expect .72 in 5 box hours. Reject if fewer errors fixed than introduced or gain over 2 below .03.

Compare with savant on identical packets where present. D2 pairing and D2 stand-in are separate cohorts. No inference from replay to larger weights or unseen tasks.
