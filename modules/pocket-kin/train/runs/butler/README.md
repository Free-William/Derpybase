# Butler variant, trained on BEAST (2026-12-20 UTC)

Same settings as the plain translator's round 1: 1,900 steps, 4,173 seconds. Data: train cfbca759abd0, held f3877c82f111. **Forks files taken from pip-pairing**, in a scratch merge that is never pushed. Adapter SHA-256 `313a5682900172327af98c8d1012a58b3b4c922e6e12d0da95b01dec35d490c7` (weights not committed).

| check | of | plain, round 1 | butler |
|---|---|---|---|
| English to steps, pathway steps | 124 | 60 | 60 |
| English to steps, Pip reads it | 124 | 111 | 100 |
| Pathway: High opens to its plain part | 124 | 108 | 95 |
| Home voices, each of 14 | 47 | 44 to 47 | 46 or 47 |

The other checks (write 7, little voice 6, read 30, core to High 3 of 10) are the strict kind that count line numbers and sample values the question never gives, so don't set them beside round 1's fair scores. Butler neither helps nor hurts plan steps. One run, no untrained comparison.