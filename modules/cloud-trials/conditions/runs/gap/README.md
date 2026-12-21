# BEAST CPU replay on 8b465b5ee8

Codex sealed at 92c6683e. ChatGPT-family proxy via independent headless codex exec gpt-6.2-astra sealed at e2fce539. Both had the challenge baseline. No other family's entry was consulted. Routes froze at 79b01585 before conditions.score. Valid means json_ok, no length stop and nonblank answer. Consensus compares only answer text, serializing objects with json.dumps. Every selected record retains its own Derpish lines.

From modules/cloud-trials/conditions run `python3 runs/gap/replay.py freeze` then `python3 runs/gap/replay.py score`. Add --full to both for the exploratory D1 extension frozen at a84b1e7b. Compare routes.csv to verify selections. tasks.csv preserves individual scores. summary.csv counts output faults and Pip reads per condition. Each condition has 12 replies and 10 keyed tasks. Seconds sum recorded calls including rejected candidates, excluding model swaps. Original inference memory is unavailable. Primary CPU selection took 0.162 s at 11860 KiB peak RSS, scoring 16.877 s at 27732 KiB peak parent RSS.

| arm | D1 free | D2 pairing p1 | pooled | recorded seconds |
|---|---:|---:|---:|---:|
| Qwen3.5 4B | .5078 | .4997 | .5037 | 520.8 |
| Codex fallback | .5078 | .4997 | .5037 | 532.5 |
| ChatGPT-family consensus | .4789 | .3997 | .4393 | 2463.1 |

Reject both as accuracy upgrades. Fallback fixed all three JSON failures including one cutoff at 2.2% more recorded time. Consensus had zero output faults but lost 6.4 points. Its largest deficit was D2 p1 c04 (.2833 vs .4643). Surface agreement is a poor selector here.

These are repeated tasks in c00/02/04/06. D2 here means the pairing branch's schema replay of D1 tasks. The distinct six-task d-series on claude/derpish-conditions has only Claude replies in the mirror. No matched savant replies were present. The .57 challenge reference uses different models and coverage. No fresh inference, GPU use or claim of generalization.

Across all 16 D1 conditions (exploratory, includes the original four), Qwen scored .5042, fallback .5243 and consensus .4558. Fallback reduced malformed outputs from 19 to 1 for 9.7% more recorded time, still below the three-point gain threshold. Selection took 0.342 s at 12624 KiB, scoring 58.487 s at 179236 KiB peak parent RSS.
