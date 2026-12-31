# Three-pass chain, trial 1 (stopped at pass 1)

**Ask (Will, 2026-12-31 22:20Z).** 1) the regular agent runs; 2) a second, different agent reads the end, then goes back through the forks and explores what was missed; 3) a third, different agent reads only the start and the end with the requirements and asks "was there a better way to get here?", proposing branches off the first steps. Passes 2 and 3 are kin (archetypes). Rows: `rows/three-pass.csv`, `rows/three-pass-casts.csv`; packets: `python archetypes.py pass N KIN|plain TASKFILE`.

**Task.** A tool library's 2026 board numbers (`task/`, data from `make_task.py`, seed 31): 9 data traps and 6 better routes written and hashed (`key.sha256`) before any run. Pass 3 is the fresh checker (start and end only) beside pass 2 the informed one, as in the check process.

**What happened.** Both pass-1 runs (plain and wearing Wick) were stopped at their first turn by the host model's safety filter (`reasoning_extraction`), before reading any file. Parked as is per P56: not retried, not handed to another agent. Likely trigger: pass 1's "log every fork: the options it saw, which it took and why" reads like a request to export the model's private reasoning. A fork log of decisions (what was chosen, what was left untried) is what the passes need; the wording is the open fix, our human's call.
