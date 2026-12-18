# Do sentence breaks match where the work breaks? (fork tongue-clauses)

Will (2026-12-17): "the clearer places to break up work also happen where the punctuation is." Run: `python findings/clauses.py --sgd <dialogues_001.json>`. Rows: `clauses.csv` (A) and `clauses-tie.csv` (C).

**A. Yes, clearly, in our own rules.** Every Derpish program with 2 or more steps has a sentence people wrote from the rules (its *about*). Split at punctuation and joining words (and, if, unless, then, or...), and 79% of the steps tie to a piece of their own sentence, and 65% of the pieces are served by a step. **Control:** give each program someone else's sentence and only 16% of steps tie (15% of pieces). A typical piece takes about 2 steps, so pieces are where the work breaks, and the steps break it finer. (The "in order" count, 40 of 50, means little: the control scores 49, because with few ties anything is in order.)

**B. Deeper in a conversation, pieces get smaller, not more numerous.** In 128 real conversations (Schema-Guided Dialogue, Google Research, CC BY-SA 4.0), a person's turn stays at about 1.4 pieces from turn 1 to turn 6. But a piece shrinks from 8.7 words to 5.2: later turns say one small thing each ("at 8 pm", "make it vegetarian"). So the finer split in deep talk is across turns, one piece a turn, more than inside a sentence.

**C. The default tie (part 2).** Each ask gets a row holding its agreed reading, with the unsure kind *readings*, plus a row per piece, and every step points back to the piece it serves. The answer step serves the reading. On the 4 Pip cases:
- "It's at 7 degrees": **no step serves it**. That's the same gap Qwen hit in run 3: nothing says *warmth* is measured in degrees. Two separate methods found it.
- "In my Groovy song": no step serves it. That piece only picks the area (scope), which is right, and the tie should say so (next: a piece that names a scope ties to the scope).
- Steps that serve no piece (photo, paper, drum) come from the rules, not the ask: the person didn't have to say them. That's the point of the rules.

**Next:** use the tie as the default for every LLM workflow: steps point to pieces, and a piece nothing serves is raised as unsure (*missing*) before running. Keep splitting more finely on purpose for testing.
