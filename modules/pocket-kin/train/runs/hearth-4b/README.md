# Hearth 4B, trained on BEAST (2026-12-20 UTC)

Qwen/Qwen3.5-4B with a small adapter (4-bit base), 640 steps in batches of 4, about two passes over 1,275 examples, 36 minutes on an RTX 5060 8 GB. Data from `claude/pip-pairing` 3b75c6b8; hashes match the RESUME handoff. Adapter SHA-256 `42e05ef6ae6b141e7993bb11a6d023c133f1debf27615b08328bdd69c4d53aeb` (weights not committed). Asked plain and wearing Hearth's web pack, trained and untrained.

[`scores.csv`](scores.csv) has the comparison. `fair` rows ([`fair.py`](fair.py)) ignore line numbers, sample values and, for voice, which of Hearth's two greetings came first: the question gives none of them. The kit's own check gives voice 0 of 47 for that reason, and 8 and 10 of 47 for write and little voice.

- **The kit's "plan steps" (100 of 124) counts plans Pip can read, not right plans.** The same steps as an accepted plan: 60 of 124.
- **The pack made the trained model's plans worse:** 39 of 65 against 60 without it. It was trained without the pack.
- **Character got worse, 7 of 12 against 11 and 12.** It's only four questions asked three times each, so treat it as a hint. One of the four answers is a training line about something else.
- The untrained model was never told what Derpish words mean, so its zeros are a weak comparison.
- Not done yet: H4-3, the served adapter in pairing p3.
