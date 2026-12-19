# PP3 synthetic planning examples

Run `python3 build.py` here to regenerate steps.jsonl. The builder joins
plans.csv to pocket-kin by kind ID, checks each complete plan with
conditions.pip (default tables scope, no packs), and rejects partial reads,
duplicate prompts and duplicate plans before writing.

Each JSON line contains a synthetic ask, its kind ID and label, a pattern
ID and numbered Derpish steps. Only kind metadata comes from pocket-kin.
All inputs are symbolic. These are planning targets, with no source records
or gold answers. The 60 patterns each have five project variants. Keep a
kind together across train/test splits to avoid testing on renamed examples.
For family holdouts, exclude any supplemental kinds that overlap the held-out
family. No training split is assigned here.

Of 300 plans, 240 end in “done your way” after structured preparation.
The other 60 use named operations throughout. A whole read checks syntax,
not the meaning of a plan or whether a model can execute it. These rows
have not been converted to PR 559's picked-step format.
