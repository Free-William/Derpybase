# Three-pass chain, trial 1 (stopped at pass 1)

**Ask (Will, 2026-12-31 22:20Z).** 1) the regular agent runs; 2) a second, different agent reads the end, then goes back through the forks and explores what was missed; 3) a third, different agent reads only the start and the end with the requirements and asks "was there a better way to get here?", proposing branches off the first steps. Passes 2 and 3 are kin (archetypes). Rows: `rows/three-pass.csv`, `rows/three-pass-casts.csv`; packets: `python archetypes.py pass N KIN|plain TASKFILE`.

**Task.** A tool library's 2026 board numbers (`task/`, data from `make_task.py`, seed 31): 9 data traps and 6 better routes written and hashed (`key.sha256`) before any run. Pass 3 is the fresh checker (start and end only) beside pass 2 the informed one, as in the check process.

**What happened.** Both pass-1 runs (plain and wearing Wick) on Claude Sonnet were stopped on their first turn by the host model's safety filter (`reasoning_extraction`), before reading any file. The fork log was reworded as a decision log (choice point, options, taken, untried, basis) and both reran: stopped again with a plain prompt, so the wording was not the trigger. Parked as is per P56; our human chose a cross-family run on the boxes plus a Claude arm (model pending).
