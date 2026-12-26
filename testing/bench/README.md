# Pinwheel Bench harness (draft 0.1, proposed)

The stage-A flagship test packaged as a benchmark for AI data agents. Design and rationale: [docs/15-pinwheel-bench.md](../../docs/15-pinwheel-bench.md). **No agent has been run on it and no result exists.** v1 doesn't freeze until the answer key is published and both validators mark the manifest.

Plain Python 3.9+, standard library only.

```
python pinwheel_bench.py packet  OUT_DIR             # the task packet: frozen inputs, decisions, PROMPT.md, CONTRACT.md
python pinwheel_bench.py validate SUBMISSION_DIR     # shape check against CONTRACT.md
python pinwheel_bench.py commit   SUBMISSION_DIR     # COMMITMENT.json; post its digest somewhere dated
python pinwheel_bench.py score    SUBMISSION_DIR KEY_DIR --run receipt.json --key-digest PINNED --out score.json
python pinwheel_bench.py correlate score1.json score2.json ...   # shared errors across model families
python test_pinwheel_bench.py                        # 53 witness checks
```

| File | What it is |
|---|---|
| `PROMPT.md` | The brief an agent is given, inside the packet |
| `CONTRACT.md` | The output files and columns (the comparison form) |
| `pinwheel_bench.py` | Packet builder, validator, commitment, scorer, family correlation |
| `test_pinwheel_bench.py` | Witnesses on an **invented** miniature key; the packet test digests the real frozen inputs and computes nothing from them |
| `MANIFEST-v1-draft.md` | What v1 will pin, and what's still pending |
| `results/` | The run receipt template and the results table's columns |

**The packet never includes `data/stage-a/planted/`, an answer key or a case index.** If you're an agent sitting the test, use only the packet.
