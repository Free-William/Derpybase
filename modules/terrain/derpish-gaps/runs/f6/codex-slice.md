# F6 independent Codex slice

Cloud 260/262, source 11aa00fc47, fresh6 seal 599d9cf2 verified. Only the seven runs below had back.csv in the mirror. PR 716 supplied forward steps only. Use the same back-readings as the primary judge when extending this comparison.

| Run | Points kept | Percent | Flagged losses | Silent losses |
| --- | ---: | ---: | ---: | ---: |
| control | 101/101 | 100.0 | 0 | 0 |
| full-a | 87/99 | 87.9 | 3 | 9 |
| full-b | 95/104 | 91.3 | 0 | 9 |
| full-c | 92/98 | 93.9 | 0 | 6 |
| rare-a | 95/103 | 92.2 | 0 | 8 |
| rare-b | 70/103 | 68.0 | 14 | 19 |
| rare-c | 93/103 | 90.3 | 1 | 9 |

The full sheet kept 274/301 (91.0%). The reduced sheet kept 258/309 (83.5%). Rare-b accounts for 33 of the 51 reduced-sheet losses across 22 of its 30 replies. The other two reduced runs together kept 188/206 (91.3%). Keep rare-b in the estimate. Check its 14 flagged losses against the primary judge before attributing the difference to vocabulary. Flagging uses the harness overlap heuristic. Samples differ across runs. Compare judges only on matching model, node and element.

## Reproduction

CPython 3.11 random.Random(0x599d9cf2). In lexicographic run order (control, full-a through full-c, rare-a through rare-c), sample 15 blocks without replacement from judge-c.md then 15 from judge-g.md in file order per run. Shuffle the concatenated 210 blocks once. For offsets 0, 1, 2 in order, take every third block starting at that offset and assign each the next getrandbits(32) as eight lowercase hex digits.

Three fresh Codex workers each read 70 blocks with only opaque ID, original, restatement and numbered points. Each marked same meaning in any wording K, missing or changed L. No other judge files were consulted. All blocks matched fresh6 and back.csv. Commit 9bb5a6db sealed codex-blind.csv before mapping, SHA-256 7af36612a1255acec08d1ae4d88cbadc5610c45870d838d0409c74b1eccfd89c. Join codex-key.csv by opaque ID, reading verdicts from e1 onward. All seven judge-codex.csv files round-tripped through gaps.py score as judge.csv in scratch directories with GAPS_ROWS=asks/fresh6/rows. All 711 model/node/element verdicts matched. test_gaps.py passed.
