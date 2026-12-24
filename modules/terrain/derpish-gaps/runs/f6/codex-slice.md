# F6 blind Codex slice at 11aa00fc47

Three fresh Codex workers each judged 70 shuffled blocks containing only an opaque ID, original, restatement and points. Each marked each point kept for the same meaning in any wording, lost otherwise. No other judge results were consulted. Each block has one judge. The coordinator prepared the batches and verified the replies against back.csv.

Python Random(260599) sampled 15 sorted node IDs from each 60-node half (judge-c then judge-g), reused across control, full-a/b/c and rare-a/b/c. Shuffle the run-major list with the same generator and assign ID modulo three. This gives a paired comparison on 30 asks, not 210 independent asks. Other writers await back legs.

Before mapping back, SHA-256 of the sorted verdicts was d96de4eca13a4e018954be376cbacfd1dbb931d532f733a67cacdf93c174c3d9. To reproduce, join codex-order.csv to each run's judge-codex.csv by node. Write each three-digit ID, one space, the sequence of K or L in element order, then LF.

Points kept of 101 per run were control 100, full 89/93/90 and rare 93/69/89. The rare-b result warrants checking on the full set before attributing a difference to vocabulary.
