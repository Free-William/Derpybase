# Translator round 1, trained on BEAST (2026-12-20 UTC)

Qwen/Qwen3.5-4B with a small adapter (4-bit base), 1,900 steps in batches of 4, about two passes over 3,795 examples, 70 minutes on an RTX 5060 8 GB. Data from `claude/pip-pairing` 3b75c6b8; all hashes match the RESUME handoff. Adapter SHA-256 `704c10b772539504e8efe39e464d674b0f2e021e0b241720a7adad2dbc427339` (weights not committed).

Scores on 1,088 unseen examples are in [`scores.csv`](scores.csv), under the round-1 check and the fairer one from 82945907. For the new check, line numbers and sample values were taken off the model's write and say-little answers as well as the expected ones, because round 1 was taught to write them.

What to hold against it:
- **The untrained model is a weak opponent.** Its prompt names Derpish but never shows a word's meaning, so 0 of 124 says it was never told, not that it can't. The `sheet` and `rows` arms of the length test give it the words.
- **"Unseen" means new wording, not new kinds.** 60 of the 65 one-plan questions follow a few sentence patterns across five themes.
- **59 of the 124 English questions are three questions repeated,** each with many accepted plans. The trained model got none of the three. They are also a kind of question left out of training, and need columns the question never shows.
- One training run, one seed.
