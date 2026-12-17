# What the real Qwen run showed

Run: Qwen3-1.7B, local llama.cpp b6500 on BEAST (Codex ran it 2026-12-16 23:18Z), temperature 0, thinking off, 9 prompts, replies kept raw in `qwen-pip-replies.csv`. The Hugging Face Space was still answering 503, so this is the same model on a box. Full walk-through: `qwen-pip.md`.

**Up leg (person to Pip): 2 of 4 right programs, 1 of 4 fully right.** Case 1 named the right program and input, without the stars and wrapped in "line 1:/line 2:" labels (the parser now accepts that). Case 3 named *safe to give* but on the wrong line and with the wrong input. Cases 2 and 4 copied case 1's template ("what folder for says for file", `notes.txt`) instead of choosing goes to, safe to give or came by ambulance. A 1.7B model echoes the example in the prompt. Fix to try: give it the program list as a pick list (the pack shelf), not one worked example.

**Pip (rows, not a model): 4 of 4 right.** Pip's thoughts, actions and answers come from the rows, so they don't depend on Qwen. In case 3 Pip stopped at "not cold enough" and never worked out freshness (steps are lazy). In case 4 Pip caught the two readings and asked which one was meant.

**Down leg (Pip to person): 4 of 4 right answers, 3 slips in the explanations.**
- Case 3: the explanation says the box was "too warm and not fresh". Pip only found it too warm; with 3 days left it was fresh.
- Case 4: Pip's line was quoted word for word, then the explanation invented a visit V016 that isn't in the data. This is the "late fix" kind of uncertainty the unsure rows are meant to catch.
- Case 2: the explanation says Pip asked the question, when the person did.
The relay check first marked all four "not quoted whole" because Qwen wrapped the quote in quote marks and dropped Pip's "~". It now treats those as wrapping, so it passes cases 1 and 2, fails case 3 (Qwen quoted the person, not Pip) and catches V016 in case 4. Still missed, so still to build: a gloss that gets the meaning wrong without a new number (case 3's "not fresh", case 2's "Pip was asking").

**Teaching (Qwen tells Pip a new rule): good Derpish, and one real gap found.** Qwen wrote seven lines that Pip parsed as steps, adding *music* and *move to* for mp3/wav. But *move to* never feeds *answer*, so music files would still "stay". Pip accepted it without asking back. Now Pip asks: "*move to* goes nowhere. Big one, where does it go?" (unsure.unused, test t27).

**The code the words write**: every case's Derpish compiles to the Python and SQL shown in `qwen-pip.md`, one function per step, each commented with its Derpish line.

## The loop (Will, 2026-12-17)

Every run is kept as rows in `trials.csv` (run, model, where, prompt version, leg, case, ok, kind of failure). Failures are the point: each one becomes a check or a change, and the next run is scored against the same cases. Run 1 led to prompt v2 (a pick list with placeholders, not a worked example), the looser relay check and the unused-step check. Next: run v2 (`/mnt/project-files/derpish/qwen-pip/prompts-v2.csv`), then widen the cases with real human requests and requirement-gathering talk from openly licensed sets.

Re-score a run: `python findings/qwen_pip.py --replies <replies.csv> --prompt v1|v2 --run <new name>` (trials.csv is append-only: a run name can't be reused).
