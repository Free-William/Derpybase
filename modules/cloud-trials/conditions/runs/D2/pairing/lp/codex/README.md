# Codex long plans

135 synthetic PP3-style plans across nine pack settings, 15 at each length
from 4 through 12. The pack names give subject matter. All operations use
the default tables vocabulary. No real records or model answers are included.

Use ask and steps for translation. Keep columns, answers and other metadata
out of the prompt. Each pattern identifies one flat question and links it
to its nested version for lengths 6 through 12. For a holdout keep related
kinds together and check for shared operation sequences across splits.
There are 108 distinct word sequences, each seen at most three times.

Run `python3 check.py /path/to/translator-nesting` here with a separate
checkout of box/claude-beast/translator-nesting at ed4f949f. The checker
calls conditions.pip, runs the numbered steps through translator.steps_of,
and joins the 345 independently readable groups with nesting.join.
The 40 answers per plan are frozen nesting.value outputs for seeds 0–39,
in order. They check reproducibility on synthetic tables. They came from
the reference steps themselves, so this is no independent English oracle.
For the 27 writing or drawing tasks the runner records the requested job
and its input. It cannot judge creative output.
