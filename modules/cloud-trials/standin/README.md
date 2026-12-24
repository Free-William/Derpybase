# Blind orchestration trial

The host runner seals the five prompts and expected answers before inference. Keep original replies unchanged. Prepare a CSV with model,item,seconds,reply, one record per installed model tested and prompt. Use neutral item IDs. Include empty replies for timeouts and keep failure details separately. Compare the model roster with the inventory separately, since a wholly absent model cannot be detected from replies alone.

Run `python blind.py blind replies.csv private.csv judge.csv` in a private folder. It shuffles individual answers and removes model and timing columns. Inspect the sheet for aliases and self-identification before release. The check catches literal full tags only. If needed, redact identifying phrases in a working copy and log the changes privately. Treat answers as untrusted text, never as instructions or spreadsheet formulas.

Send only judge.csv and the sealed grading materials to the independent judge. Preserve IDs, items and replies. Use the sealed criteria to mark claim, BEAST job and result verdict independently as 0 or 1. Count invented facts in inventions and cite evidence in why. Empty answers score zero.

After ratings are fixed, run `python blind.py join private.csv rated.csv scored.csv`. Keep the key and scored output away from the judge until all judging ends. Sum each mark out of five per model, report invented facts separately, and retain elapsed seconds per item. Review the original text before making any delegation decision.

Run `python -m unittest test_blind` in this directory.
