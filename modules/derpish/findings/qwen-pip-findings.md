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

## Run 2 (2026-12-17 01:20Z): prompt v2, the Hugging Face sandbox Space (qwen3-1.7b, llama.cpp b13360)

Same cases. Walk-through: `qwen-pip.md` (run 1's is kept as `qwen-pip-run1.md`). Rows: `trials.csv`, run `run2-space-qwen3-1.7b-v2`.

- **Up leg: right program 3 of 4 (run 1: 2 of 4), right input 0 of 4 (run 1: 1 of 4).** The pick list stopped the copying: it chose *folder for*, *safe to give* and *came by ambulance* correctly, and *sent to room* for the snare, a near miss next to *goes to*. But it dropped the JSON line and echoed the placeholder ("says for <the file>"). Next change (prompt v3): only ask it to choose the program, and let Pip ask for each value it takes, in Derpish, one at a time.
- **Pip: 4 of 4 again.**
- **Down leg: 1 of 4 passes.** Case 4 quoted Pip whole and added nothing. Case 3 is a real catch: the explanation said the box was "cold enough" and that 3 days weren't enough for 2, both wrong, and the check flagged its numbers. Cases 1 and 2 swapped Pip's marks for single quotes ('answer' is 'Photos'), so they fail the word-for-word rule. That's left as a failure, since an apostrophe can be part of a word.
- **Teaching: the new check caught a real slip.** Qwen added *music* and *folder*, but *answer* never uses *folder*, so music would still not move. Pip now asks: "*folder* goes nowhere. Big one, where does it go?" In run 1 Pip would have said yes.

## Run 3 (2026-12-17 21:45Z): prompt v3, the big agent picks the program and Pip asks for each value

The cloud trials (PR 444) ran prompt v2 on Claude Haiku, Sonnet and Opus. All three picked the right program 4 of 4 but sent the right input only 1 of 4, as Qwen did, because the prompt never shows the input's fields. So v3 asks the big agent for the program only. Pip then asks for each value it needs, one at a time ("What is the *warmth* of the *box*?"), and reads everything else from its own rows.

- **Values: 3 of 5 right (v2: 0 of 4 inputs).** Qwen answered *file*, the channel's *name* ("snare") and *days left*. It said "not said" for *warmth* when the person said "7 degrees": nothing tells it that warmth is measured in degrees. That is a relatedness gap, the kind a pack's terms should fill (warmth, degrees, cold). It also said "not said" for *visit* when the question named V015: it didn't take an id as the visit.
- **Programs: 3 of 4** (it chose *sent to room* for the snare again).
- Down leg and teaching are unchanged from run 2: the new checks still catch the same slips.

Next: pack terms carry units and look-alikes ("warmth: in degrees"), Pip's question shows them ("What is the *warmth* of the *box*, in degrees?"), and an id named in the question counts as the thing it names.

## Run 4 (2026-12-17 22:10Z): the same asks, handed over in their pieces (fork tongue-clauses, option split-ask)

Will: "the process of making the context clear is doing some of the work for us." Test: the same model (Qwen3-1.7B on the Space), prompt v3, the same 4 asks, but each ask is handed over split at its punctuation and joining words ("[1] Can we give out this box. [2] It's at 7 degrees. [3] has 3 days left.").

| | Whole ask (run 3) | Ask in pieces (run 4) |
|---|---|---|
| Right program | 3 of 4 | 3 of 4 |
| Right values Pip asked for | 3 of 5 | **5 of 5** |
| Cases fully right (program and values) | 1 of 4 | **3 of 4** |

Splitting didn't change which program it picked; the snare went to *sent to room* both times. But every value came through. "7 degrees" became the warmth once it stood alone as its own piece, and "V015" became the visit. Caveats: 4 asks, one model, temperature 0. This shows the effect is real enough to scale up, not how big it is. Next: the same comparison on the 128 dialogue-set conversations' value slots, and on Haiku through the cloud trials.
