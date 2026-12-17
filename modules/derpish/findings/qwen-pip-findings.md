# What the real Qwen run showed

Run: Qwen3-1.7B, local llama.cpp b6500 on BEAST (Codex ran it 2026-12-16 23:18Z), temperature 0, thinking off, 9 prompts, replies kept raw in `qwen-pip-replies.csv`. The Hugging Face Space was still answering 503, so this is the same model on a box. Full walk-through: `qwen-pip.md`.

**Up leg (person to Pip): 1 of 4 usable.** Case 1 named the right program and the right input, wrapped in "line 1:/line 2:" labels. Cases 2, 3 and 4 copied case 1's template ("what folder for says for file", `notes.txt`) instead of choosing goes to, safe to give or came by ambulance. A 1.7B model echoes the example in the prompt. Fix to try: give it the program list as a pick list (the pack shelf), not one worked example.

**Pip (rows, not a model): 4 of 4 right.** Pip's thoughts, actions and answers come from the rows, so they don't depend on Qwen. In case 3 Pip stopped at "not cold enough" and never worked out freshness (steps are lazy). In case 4 Pip caught the two readings and asked which one was meant.

**Down leg (Pip to person): 4 of 4 right answers, 3 slips in the explanations.**
- Case 3: the explanation says the box was "too warm and not fresh". Pip only found it too warm; with 3 days left it was fresh.
- Case 4: Pip's line was quoted word for word, then the explanation invented a visit V016 that isn't in the data. This is the "late fix" kind of uncertainty the unsure rows are meant to catch.
- Case 2: the explanation says Pip asked the question, when the person did.
The relay check marked all four "not quoted whole" because Qwen wrapped the quote in extra quote marks. Next step: loosen that check for wrapping quotes only.

**Teaching (Qwen tells Pip a new rule): good Derpish, and one real gap found.** Qwen wrote seven lines that Pip parsed as steps, adding *music* and *move to* for mp3/wav. But *move to* never feeds *answer*, so music files would still "stay". Pip accepted it without asking back. New check to add: a taught step that nothing uses makes Pip ask "where does *move to* go?"

**The code the words write**: every case's Derpish compiles to the Python and SQL shown in `qwen-pip.md`, one function per step, each commented with its Derpish line.
