# Keep the usable Qwen answers

Reject the sealed token-overlap ensemble. It produced valid records at a considerable cost to correctness. The D1 forecast was .62 with a minimum gain of .03 and maximum Pip fraction drop of .05. Both thresholds failed.

| Archive | Arm | Auto | Cut | Invalid JSON | Pip read / numbered | Recorded source seconds |
|---|---|---:|---:|---:|---:|---:|
| D1 | Qwen 3.5 4B | .5042 | 8 | 19 | 159/425 | 1882.2 |
| D1 | six writers | .4576 | 0 | 0 | 98/401 | 8365.6 |
| D2 pairing | Qwen 3.5 4B | .5087 | 3 | 3 | 202/534 | 376.5 |
| D2 pairing | six writers | .3997 | 0 | 0 | 254/580 | 2344.3 |

The suite scored ten keyed tasks per packet. Format counts cover all twelve and can overlap. D1 has 16 packets and D2 pairing has 3 pairings × 4 conditions. These repeat tasks. D2 pairing differs from the six-task d00–d23 stand-in set. Neither archive contains matching savant replies. Qwen 4B is a paired control only. No direct comparison with the .57 leaders or new 80B measurement.

Exploratory check after unsealing, using the archived task scores joined by writer, packet and task. On the 143 D1 keyed records where Qwen passed the format filter, switching to consensus took 79.168 summed points down to 68.359. On the other 17, consensus gained 3.359 points. Retaining valid Qwen records would score .5252 overall. On D2 pairing the same fallback left .5087 unchanged, with zero gain on three failed records. Test selective escalation on fresh packets before spending time generating six answers for every task.

## Reproduce

Use the archive at 8b465b5e with the seal at a8e325c3. Run python3 test_replay.py and python3 replay.py from this directory in a disposable Linux environment. The suite executes submitted code. The latter calls conditions.score and writes scores.csv with writer names in tasks.csv order. Source seconds sum the recorded times for all candidates, without parallelism or measured model loading. No weights were loaded. Historical inference memory and weight hashes are unavailable. The entire rerun took 65.44 s, with peak Python process RSS 180340 KiB excluding children. Qwen means agree with archived scores. Selection uses ASCII letters and digits and the archive's json_ok and finish flags. Ties follow MODELS order.
