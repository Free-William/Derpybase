# HDF-1 round 2 · PR 619 at 832c8ac081

The butler lines matched zero of 108 fresh positive asks and zero of 60 repeated positives. All 27 lines matched when supplied with literal sample slots. This tests whether people can use those lines as input. It leaves open how well people understand them as output.

The fresh author was **chatgpt-family via codex exec gpt-6.2-astra** in one ephemeral, read-only session in an empty folder with project instructions disabled. No tool calls observed. Temperature uncontrolled. Only names and reasons from tiers.csv were supplied with the task in prompt.txt. Four asks per operation plus eight negatives, sealed in 64866d63 before scoring. SHA-256 of asks.csv is 9e9e204c5a8984330936adecdb9edc2654372e261d4e1a87a695d4a56d48be42. The repeat set is the original 68 Codex Beast asks. Both use author intent as the key. Some asks combine actions, so an alternative partial reading can score as wrong.

| Set and reader | Landed | Clarifying question | Not understood | Misread |
|---|---:|---:|---:|---:|
| Fresh · butler | 8 | 0 | 108 | 0 |
| Fresh · words baseline | 8 | 0 | 108 | 0 |
| Fresh · phrasings | 21 | 0 | 80 | 15 |
| Fresh · pathway | 18 | 13 | 80 | 5 |
| Repeat · butler | 8 | 0 | 60 | 0 |
| Repeat · words baseline | 8 | 0 | 60 | 0 |
| Repeat · phrasings | 11 | 0 | 44 | 13 |
| Repeat · pathway | 11 | 9 | 44 | 4 |

All readers correctly rejected all eight negatives per set. Round one's scorer counts those as landed. The butler reader substitutes the 27 High bodies from voices.csv into handoff.read with the same specificity and verdict rules. No wrappers or paraphrases were added. The pathway uses its own input phrases and settling questions.

## Where the misreads came from

The pathway took “by T-shirt size” as a deadline (B2058). All four repeat errors also read grouping or ordering as deadlines, including “Tally these cars by colour.” Three fresh asks triggered sequencing on “after” (B2067, B2084, B2105). B2088 assigned work to a recipient named “the” from “Have the greenhouse logger take a reading every fifteen minutes.”

Removing only the generic deadline phrasing in memory gave pathway tallies of 18/5/89/4 fresh and 11/1/56/0 repeat in table order. That trades some questions for misses. Test asking whether “by” means a deadline, grouping or ordering before accepting an unrestricted deadline. Keep the explicit deadline forms. No production rows changed.

## Replay

Run python3 replay.py with the path to modules/derpish from commit 832c8ac081 as the sole argument. It verifies all 27 controls, regenerates fresh.csv and repeat.csv and prints the separate deadline experiment. The results branch retains its round one source so use the indicated PR 619 directory for scoring.
