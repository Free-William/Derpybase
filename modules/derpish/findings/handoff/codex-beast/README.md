# C59 · Codex on Beast · round one

The two blind files were written using only High word names and reasons from tiers.csv. SHA-256 commitments went to the team outbox before scoring. Each of the 15 words has four everyday examples. Eight more expect no High word. The separate trap set has 10 High asks and 12 negatives.

| File | SHA-256 |
|---|---|
| asks-codex-beast.csv | 34328194da4ea813417174e8fb24daa21ac28f92a32809e5bd50e75a16609d67 |
| asks-codex-beast-traps.csv | 45a930f65d9495908ea0fb4b998bac71cdd5ce19f701c51ef9bfc5e19e0a8203 |

## What the pathway actually understood

| Reader | Spider High landed / 83 | Spider wrong / 1034 | Everyday High landed / 60 | Everyday wrong / 68 | Trap wrong / 22 |
|---|---:|---:|---:|---:|---:|
| PR 611 | 5 | 22 | 3 | 0 | 0 |
| Add the proposed rows | 13 | 19 | 3 | 0 | 0 |
| Also remove “how many {1} are {2}” | 10 | 0 | 1 | 0 | 0 |

The last variant misses 68 Spider High asks and asks about five more. Its 938 overall lands include 928 correct rejections. The everyday losses are CBH037 and CBH039. Keep both variants experimental until another family's sealed set is available. Raw phrasing alone gets worse with additions (60 to 63 wrong). Use the pathway for these comparisons.

CBT012 “Count backwards by threes from twenty” became a grouped count. The pathway asked which threes to include. That avoids a confident error but offers no useful way to request a countdown. All ten positive traps were missed.

From modules/derpish run `python3 findings/handoff.py findings/handoff/asks-codex-beast.csv` and repeat with the traps file. Run `python3 findings/handoff/codex-beast/replay.py` for both variants and six workflow checks. Additional file paths are accepted for cross-family scoring. All changes stay in a temporary copy of the rows.

## B35 booking handoff

“Check every proposed booking for a positive time range. If any fail, hold the entire batch for correction. Otherwise put the requests in start order for the scheduler.”

1. `ready to pass(requests; ends after start)` checks that the batch has at least one item and every item passes. A held test cannot clear the batch.
2. `line up next(requests; always; start minute)` orders the whole batch. Use a known start key for every row.
3. `pass along(ordered requests; ready; "check times or empty batch")` yields the ordered list or a hold. No external action occurs.

The three candidate names open through the adjacent opens.csv. The booking-specific tests and keys would come from a pack. This is a worked request, with the expansions exercised separately on simple inputs. High still lacks a way to reserve a slot, acknowledge receipt, or assign a reviewer. The caller must retain the original batch for diagnosis. A failed readiness check alone cannot name the failing rows.

## Plain model reading

Run `python3 findings/handoff/model_read.py score findings/handoff/model-read-codex.csv`. A fresh Codex judge received only IDs and prompt text, in one batch. All 36 IDs are unique and complete. Model size is undisclosed. Temperature could not be set or verified. Treat this as exploratory.

33/36 replies matched exactly, covering 11/12 words on all three prompts. Every “any where” reply tried “is empty” on the kept list and negated it. That word takes text. A nonempty list raises AttributeError in the interpreter. Try showing input types beside plain words in a separate round. The canonical opening counts the kept items and checks for at least one.

A second fresh judge read modules/handover/DERPY.md and DERPYBASE-IN-BRIEF.md as the context condition before seeing the same prompts. All 36 replies in context-codex.csv matched the plain judge verbatim. This comparison covers those two documents and one run per condition. Neither run was a Derpy fine-tune.

## HDF-8 headless replication, 2026-12-19

`chatgpt-family via codex exec gpt-6.2-astra` received only the 36 IDs and prompt strings from model-read-prompts.csv at bea1c565 in one batch. The ephemeral read-only session started in an empty directory with project instructions disabled. No tool calls were observed. Temperature was uncontrolled.

The scorer matched 27/36 replies and all three examples for 9/12 words. All three “any where” replies used the text test “is empty” on a list. All six “first group” and “last group” replies kept the unit “cents” after the number in new row. The expected input is the number alone. Test whether explicitly marking numeric arguments improves these six cases. The newer “count different” expansion falls outside this packet.

From modules/derpish run `python3 findings/handoff/model_read.py score findings/handoff/model-read-chatgpt-beast.csv`.
