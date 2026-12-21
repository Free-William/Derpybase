# Translator evaluation preflight at 20fb6b7d

The 124 English-to-steps rows represent 68 distinct prompts. Three prompts have mutually incompatible references after Pip normalizes step names. For a fixed answer per prompt the maximum is 69/124 (55.6%). This is the sum of the largest reference multiplicity for each prompt. Row-by-row gold replay gets 124/124 because it supplies different answers to identical inputs.

Report the original scores alongside first-answer coverage over 68 prompts. Coverage gives each prompt one vote for matching any recorded plan. It does not prove that a recorded plan solves the task. Pip readability remains separate. The two controls scored 955/955 and 0/955 overall, with coverage 68/68 and 0/68. No model ran.

Run from the repository root with Python 3.11. The recorded run cached immutable CSV reads and pack lookups in memory to reduce shared filesystem traffic. Both SHA-256 prefixes match the bounty. Keep the pinned receipt separate from the regenerated one.

```sh
python3 modules/pocket-kin/train/translator.py build --out runs/translator/data
python3 runs/translator/preflight.py
python3 runs/translator/score_pair.py base.jsonl tuned.jsonl
```

Supply one ordered answer per held row. The wrapper verifies the held digest and answer counts and types. It cannot detect reordered answers. Use the same base revision and held file for both runs.
