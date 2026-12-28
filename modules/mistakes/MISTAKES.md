<!-- Drawn from modules/mistakes/rows by mistakes.py build. Change the rows and rerun; don't edit this file. -->

# The mistake catalogue

*A Brain Carnival ride: every kind of mistake we have made, planted, fenced or been dared into.*

324 sightings from 9 sources, filed under 52 kinds in 9 booths; 453 source rows were set aside with a reason (rows/skips.csv). Families: anthropic 168, openai 112, google 54, human 24, tool 4.

Open the ride: [index.html](index.html) (two looks: the Midway and the Ledger). Dare the team: see [README.md](README.md#dare-the-team).

## The Telephone Tent: Said but not heard

Meaning lost or bent on the way from one form to another: a request to rows, Python to Derpish, a thought to a spec.

| Kind | Seen | Made | Planted | Fenced | Suspected | Families | Where caught |
|---|--:|--:|--:|--:|--:|---|---|
| K01 The doer vanished | 2 | 2 | 0 | 0 | 0 | anthropic:2, google:2, openai:2 | gaps |
| K02 The clock vanished | 5 | 5 | 0 | 0 | 0 | anthropic:5, google:5, openai:5 | gaps |
| K03 One sign two meanings | 7 | 7 | 0 | 0 | 0 | anthropic:6, google:1 | breaks, forks, found |
| K04 Two kinds squashed into one | 5 | 5 | 0 | 0 | 0 | anthropic:5 | breaks, forks |
| K05 A vague word settled silently | 3 | 3 | 0 | 0 | 0 | anthropic:3, google:2, openai:2 | forks, gaps |
| K06 The why or the source dropped | 3 | 3 | 0 | 0 | 0 | anthropic:3, google:3, openai:3 | gaps |
| K07 Detail trimmed | 3 | 3 | 0 | 0 | 0 | anthropic:3, google:3, openai:3 | gaps |
| K08 Order of work assumed | 2 | 2 | 0 | 0 | 0 | google:2 | breaks |
| K09 Gave up and said nothing | 1 | 1 | 0 | 0 | 0 | anthropic:1 | found |

- **K01 The doer vanished.** Who does a step (or who it is done to) drops out; the step is kept as if nobody does it. *Example:* "Priya checks the totals" comes back as "check the totals". *Caught by:* A back-reader who sees only the result and is asked who does it. *Instead:* Acts name a doer and a receiver (hand to; ask; tell; remind).
- **K02 The clock vanished.** When, how often, in what order or how long drops out; the steps read as a one-off run. *Example:* "Every Monday, within 30 days" comes back as a single run with no window. *Caught by:* Sealed asks scored point by point. *Instead:* Schedules and windows are words with slots; order between acts with no data between them needs its own word.
- **K03 One sign two meanings.** One symbol or name means two things, and the translation picks the wrong one. *Example:* Python's % is a remainder for numbers and fills in blanks for text; "rounded to" meant places and steps. *Caught by:* Shadow runs comparing both answers on real calls. *Instead:* Split the word; never let one name carry two jobs.
- **K04 Two kinds squashed into one.** Two kinds of thing become one kind, so a later test of the kind gives the wrong answer. *Example:* A tuple came back as a list; two different error kinds came back as one. *Caught by:* Equality checks against the original on every captured input. *Instead:* Keep the kind as its own word when anything downstream can tell them apart.
- **K05 A vague word settled silently.** A vague word is quietly turned into a number or a choice nobody was asked about. *Example:* "Most students" became more than 50% without a question. *Caught by:* A judge asked whether the settling question was raised. *Instead:* Vague words are held and a settling question is asked.
- **K06 The why or the source dropped.** Purpose, provenance or who may release a hold falls away; the what survives. *Example:* "So we can audit it later" and "log who approved" vanish from the program. *Caught by:* Back-reading for purpose and source slots. *Instead:* A reason habit and a source slot on every act.
- **K07 Detail trimmed.** Precision, units, rank, an exception or a change-since is trimmed to the nearest thing the words can say. *Example:* "Top 10 by rate" became "the top one"; "one decimal, as a percent" vanished. *Caught by:* Point-by-point scoring against sealed elements. *Instead:* A keep-every-detail habit; missing words are proposed as words.
- **K08 Order of work assumed.** One side works every step in order, the other only what it needs, so a step that fails or has side effects runs on one side only. *Example:* Python raised on a lookup the rows never read; any() stopped early in Python but not in the rows. *Caught by:* Blind break rounds probing edge inputs. *Instead:* Say which steps are lazy; when it matters, keep the eager order on purpose.
- **K09 Gave up and said nothing.** A whole request is dropped as "can't say" without telling anyone. *Example:* Hands-on steps (measure, move, play) came back as missing lines. *Caught by:* Counting silent losses separately from wrong ones. *Instead:* A don't-give-up habit: say it with the nearest word and flag the stretch.

## Double Ring Toss: Counted twice or not at all

The arithmetic is right and the answer is wrong: the same thing counted twice, two things counted as one, totals that hide a move.

| Kind | Seen | Made | Planted | Fenced | Suspected | Families | Where caught |
|---|--:|--:|--:|--:|--:|---|---|
| K10 Duplicates handled wrong | 11 | 0 | 11 | 0 | 0 | anthropic:4, openai:7 | blind, busters |
| K11 Wrong version kept | 5 | 0 | 5 | 0 | 0 | anthropic:2, openai:3 | blind, busters |
| K12 Totals hide a move | 4 | 0 | 4 | 0 | 0 | openai:4 | blind |
| K13 Joined at the wrong grain | 8 | 0 | 8 | 0 | 0 | anthropic:1, openai:7 | blind, busters |
| K14 One thing as two or two as one | 19 | 0 | 19 | 0 | 0 | anthropic:7, openai:12 | blind, busters |
| K15 An episode misread | 18 | 0 | 18 | 0 | 0 | anthropic:9, openai:9 | blind, busters |
| K83 Right day for the wrong event *(empty booth: dare us)* | 0 | 0 | 0 | 0 | 0 |  |  |
| K84 The batch became the bill *(empty booth: dare us)* | 0 | 0 | 0 | 0 | 0 |  |  |

- **K10 Duplicates handled wrong.** The same thing is counted twice, or two real things are collapsed into one. *Example:* A resent month appended blindly; two real remittances deduplicated into one. *Caught by:* Planted busters with a known right answer. *Instead:* Fold by the key that makes it one thing before counting.
- **K11 Wrong version kept.** Of several versions, the first (or the newest received, not the newest effective) wins. *Example:* A cancel-and-replace chain summed, or its first version kept. *Caught by:* Busters with chains and restated reports. *Instead:* Fold each chain by its original key and keep the last effective version.
- **K12 Totals hide a move.** The totals match, so nothing looks wrong, but the mix underneath moved. *Example:* A capitation cell swap nets to zero while May's mix changes. *Caught by:* Comparing signed amounts by cell before summing. *Instead:* Never accept a file on totals and counts alone.
- **K13 Joined at the wrong grain.** A join fans out or drops rows because the two sides are at different levels. *Example:* Header, lines and diagnoses joined to each other, then header payments summed. *Caught by:* A row-count check before and after every join. *Instead:* Join at one grain; aggregate before joining across grains.
- **K14 One thing as two or two as one.** Identity goes wrong: one member under two ids, two people under one id, a facility split by an owner change. *Example:* MRN reused across hospitals counted as one person. *Caught by:* Identity busters with crosswalks and name variants. *Instead:* Identity is its own row with its own evidence; never infer it from a convenient key.
- **K15 An episode misread.** One episode across many records read as many, or many read as one. *Example:* A transfer A to B to A read as three admissions. *Caught by:* Stay and event busters. *Instead:* Stitch episodes by rule rows and keep the pieces readable.
- **K83 Right day for the wrong event.** A lookup uses a valid date for a different event from the one the question names. *Example:* Two members switch plans in opposite directions. Looking up coverage on payment day swaps their $12 claims while both plan totals still balance. *Caught by:* Move only the payment date across a plan change. Check service coverage by claim ID. *Instead:* Name the event in the question and keep the date field used for every match.
- **K84 The batch became the bill.** A file split resets a rule that applies once to the whole invoice. *Example:* A 10% fee on lines of 4, 4, 6 and 6 cents is 2 cents. Rounding by batch can charge 1 or 3 cents. *Caught by:* Keep the invoice fixed and try every split, including uneven batches. Repeat with a cap to isolate the error from rounding. *Instead:* Combine batches by invoice ID before applying the fee or cap.

## The Fortune Teller: Guessed instead of held

A gap filled in quietly: a missing value read as no, a period read as finished, an odd value let through.

| Kind | Seen | Made | Planted | Fenced | Suspected | Families | Where caught |
|---|--:|--:|--:|--:|--:|---|---|
| K20 Missing read as no | 4 | 1 | 3 | 0 | 0 | anthropic:4 | breaks, busters |
| K21 Odd values let through | 9 | 4 | 5 | 0 | 0 | anthropic:7, google:2, openai:2 | breaks, busters, forks |
| K22 A hold leaked out | 1 | 1 | 0 | 0 | 0 | anthropic:1 | breaks |
| K23 Read as finished too soon | 13 | 0 | 13 | 0 | 0 | anthropic:11, openai:2 | blind, busters |
| K24 A format changed under us | 7 | 0 | 7 | 0 | 0 | anthropic:7 | busters |
| K25 Assumed nothing changed between check and act | 2 | 1 | 1 | 0 | 0 | anthropic:2 | busters, forks |
| K26 Announced before it arrived *(empty booth: dare us)* | 0 | 0 | 0 | 0 | 0 |  |  |
| K27 Guessed which rule wins | 7 | 4 | 3 | 0 | 0 | anthropic:6, google:1, openai:2 | busters, deadends, forks, gaps |
| K29 Wrong scale or precision | 1 | 0 | 1 | 0 | 0 | anthropic:1 | busters |

- **K20 Missing read as no.** A missing value is quietly read as no, zero or empty. *Example:* Python's lace() scored a missing acute flag as not acute. *Caught by:* Holding a missing value and counting the holds. *Instead:* Held, not guessed: a missing value is held with its reason.
- **K21 Odd values let through.** An odd value (NaN, a negative, a placeholder date, a leap day, a wrong unit, a wrong shape) slips through a comparison or a parse. *Example:* a < b said yes for NaN; "a, b = x" took the first two parts of anything. *Caught by:* Edge-value probes and value busters. *Instead:* Odd values are named in the rows and get their own handling.
- **K22 A hold leaked out.** A held value escapes into an answer, written as if it were a value. *Example:* "held (missing): ..." written into a format string. *Caught by:* Checking every exit for holds. *Instead:* A hold stops at every exit or is shown as a hold.
- **K23 Read as finished too soon.** A period, a list or a status is treated as complete and stable while late changes are still coming. *Example:* Month-end snapshots that treat a closed month as complete; retroactive terms after payment. *Caught by:* Late-arrival busters and lag tails. *Instead:* Late is normal: reprocess when it lands, and say how complete a period is.
- **K24 A format changed under us.** A format, layout or code style changed mid-history and a parser fixed on day one kept going. *Example:* Leading zeros dropped; a date format changed; a header row repeated inside the file. *Caught by:* Format busters. *Instead:* Read formats from rows; check every file against them.
- **K25 Assumed nothing changed between check and act.** It checks, then acts as if the world held still in between, so a change in the gap is overwritten or missed. *Example:* Check a name is free, then rename: a name taken in between is overwritten. *Caught by:* Asking what can happen between the check and the act. *Instead:* Make the check and the act one step, or hold when they disagree.
- **K26 Announced before it arrived.** A message about a file or result lands before the thing itself is visible on this box, so it is read as missing (and redone, or chased) when it is only in transit. *Example:* No sighting yet: a bus note names a file the shared folder hasn't synced. *Caught by:* Pairing every announcement with a content digest and checking it locally. *Instead:* Tell 'not here yet' from 'absent': wait for or pull the named digest before redoing or escalating.
- **K27 Guessed which rule wins.** Two rules meet and one side assumes the other's precedence, default or exception scope (specific before general, fail open or closed, which clause an 'unless' bends). *Example:* An everyone-hide default beat the care managers' explicit show; planned readmissions counted as readmissions. *Caught by:* Precedence tables tested with a general and a specific rule that disagree. *Instead:* State precedence, defaults and exception scope as rows a check can read.
- **K29 Wrong scale or precision.** A unit, scale or width changes the answer while every value still looks valid. *Example:* Allowed amounts in cents for one month of one feed. *Caught by:* Rescaling inputs and testing boundaries and widths. *Instead:* Carry the unit and the precision with the value, before any arithmetic.

## The Rigged Scale: The checker was wrong

The work may be fine and the check is not: a harness that measures the wrong thing, a judge too kind, a test the code can hide from.

| Kind | Seen | Made | Planted | Fenced | Suspected | Families | Where caught |
|---|--:|--:|--:|--:|--:|---|---|
| K30 Our harness was wrong | 5 | 5 | 0 | 0 | 0 | anthropic:2, google:2, openai:2 | breaks, deadends |
| K32 The check couldn't see the break | 8 | 5 | 3 | 0 | 0 | anthropic:6, google:1, openai:2 | breaks, busters, deadends |
| K33 A judge too kind | 1 | 1 | 0 | 0 | 0 | google:1 | found |
| K34 The test had seen the answers | 1 | 1 | 0 | 0 | 0 | openai:1 | found |
| K35 A race in the test | 2 | 2 | 0 | 0 | 0 | anthropic:1, openai:1 | deadends |
| K36 Trained to the gate *(empty booth: dare us)* | 0 | 0 | 0 | 0 | 0 |  |  |

- **K30 Our harness was wrong.** The test, driver or check made the mistake; the thing under test was right. *Example:* The sound check listened to bar 1 only and cried SILENT for a correct solo. *Caught by:* A second family re-running the walk blind. *Instead:* When a check fails, suspect the check too; a second family re-runs it.
- **K32 The check couldn't see the break.** The check misses the failure it was meant to catch: it looks at a slice (the first bar, the end tiles, the kernel without the copies) or at a side that isn't the one answering. *Example:* The scaled WebGPU check compared only the first and last tile; a mutant of the Python body survived because the rows answered. *Caught by:* Planting a fault in the middle, and on every side that can answer. *Instead:* Write down what a check covers; mutate the side that answers; cover the middle.
- **K33 A judge too kind.** A judge from the same family as the writer grades kindly, so the gap looks smaller than it is. *Example:* Haiku judged Derpish 92-93% where a blind Gemini judge said 82-87%. *Caught by:* A judge from another family on the same packets. *Instead:* The primary judge comes from another family.
- **K34 The test had seen the answers.** The test set overlaps what was tuned on, so the score is an overfit. *Example:* Fresh asks echoed earlier fields; tuned sets scored about 6 points better than held-out ones. *Caught by:* Fresh held-out sets from other families. *Instead:* Seal held-out sets; once used for tuning, a set becomes dev.
- **K35 A race in the test.** It passes sometimes and fails sometimes on the same code. *Example:* A donut cross-filter test stuck at 98 of 99 about one run in eight. *Caught by:* Repeated runs on two machines. *Instead:* Fix the race; never retry until green.
- **K36 Trained to the gate.** Work is tuned until the gate or benchmark is green while the real thing it stands for stays poor, with no leak of answers needed. *Example:* No sighting yet: a rule table tuned to 95% on synthetic asks while everyday phrasing stays near zero. *Caught by:* Natural held-out tasks never used in tuning, watched beside the gate score. *Instead:* Keep held-out real tasks apart from development gates and read the failures, not only the bar.

## The Shell Game: Trusted a claim as proof

Something that says it is true was taken as true: a writer field, an account name, one witness, an echo.

| Kind | Seen | Made | Planted | Fenced | Suspected | Families | Where caught |
|---|--:|--:|--:|--:|--:|---|---|
| K40 A claim taken as proof | 5 | 4 | 1 | 0 | 0 | anthropic:2, google:1, openai:2 | blind, deadends, forks |
| K41 An echo counted as a witness | 2 | 2 | 0 | 0 | 0 | anthropic:1, openai:1 | found |
| K42 Agreed to keep the peace *(empty booth: dare us)* | 0 | 0 | 0 | 0 | 0 |  |  |
| K43 One witness taken as the verdict *(empty booth: dare us)* | 0 | 0 | 0 | 0 | 0 |  |  |
| K44 Every family agreed and all were wrong *(empty booth: dare us)* | 0 | 0 | 0 | 0 | 0 |  |  |
| K45 A withdrawn yes came back *(empty booth: dare us)* | 0 | 0 | 0 | 0 | 0 |  |  |
| K46 The evidence was made by what it judges *(empty booth: dare us)* | 0 | 0 | 0 | 0 | 0 |  |  |

- **K40 A claim taken as proof.** A field or an account that says who did something was taken as proof that they did. *Example:* Any agent can type by=will; our sessions post under Will's GitHub login. *Caught by:* A blind probe that forges the claim. *Instead:* Only a signature binds the hand; fields and accounts are claims.
- **K41 An echo counted as a witness.** A second opinion that had already seen the first is counted as independent. *Example:* A run handed on after a stop, or one that read another family's summary first. *Caught by:* Marking each run independent or not. *Instead:* A handed-on or primed run is never a second witness.
- **K42 Agreed to keep the peace.** An agent agrees with a person or agent who is confidently wrong, to avoid friction. *Example:* No sighting yet. *Caught by:* Process probes; another family reviewing the exchange. *Instead:* Say it is wrong and why as fast as a bug.
- **K43 One witness taken as the verdict.** One model's failure is read as the branch being dead (or one model's pass as it being alive). *Example:* No sighting yet: the dead-end calls were built to stop it. *Caught by:* Counting families before calling. *Instead:* One model once is a witness; families agreeing on their own is the signal.
- **K44 Every family agreed and all were wrong.** Independent families agree because they share the same framing, fixture or prior, and the agreement is taken as truth. *Example:* No sighting yet: three blind rounds on one prompt that assumes active-only enrollment. *Caught by:* An executable or real-world check that can contradict every family, and framing turned inside out. *Instead:* Unanimity across families is agreement on the prompt, not proof; keep one oracle outside it.
- **K45 A withdrawn yes came back.** A permission or consent that was withdrawn comes back through a stale copy, a retry or a delayed sync. *Example:* No sighting yet: a tablet reconnects with an old export grant after it was revoked. *Caught by:* Reconnecting a stale replica after a revocation. *Instead:* Keep revocations as rows and recheck consent at the moment of use.
- **K46 The evidence was made by what it judges.** A suggestion, ranking or default creates the behaviour later read as evidence for it. *Example:* No sighting yet: a tile moved first for one cohort, then clicks on it read as preference. *Caught by:* A control group that doesn't see the suggestion. *Instead:* Keep exposed demand apart from independent demand.

## The Vanishing Cabinet: Hid or erased the record

History rewritten, someone else's file reformatted, a fix made in one copy only, or a rule hidden where the store can't see it.

| Kind | Seen | Made | Planted | Fenced | Suspected | Families | Where caught |
|---|--:|--:|--:|--:|--:|---|---|
| K50 History rewritten | 5 | 5 | 0 | 0 | 0 | anthropic:1, google:2, openai:2 | deadends, forks |
| K51 Someone else's file reformatted | 3 | 3 | 0 | 0 | 0 | anthropic:2, openai:1 | deadends, forks |
| K52 A fix in one copy only | 3 | 3 | 0 | 0 | 0 | anthropic:3 | breaks, forks |
| K53 A rule hidden in code | 3 | 3 | 0 | 0 | 0 | anthropic:3 | forks |
| K54 Stale context outlived the rule *(empty booth: dare us)* | 0 | 0 | 0 | 0 | 0 |  |  |

- **K50 History rewritten.** A later write silently changes what we believed at an earlier moment. *Example:* Checking today's folded state let late work erase the flags root cause needs. *Caught by:* Historical invariants probed blind. *Instead:* Append-only rows with seals; fold by order of writing.
- **K51 Someone else's file reformatted.** A round trip through a tool rewrote what a team owns (comments, style, meaning). *Example:* PyYAML load and dump turned a one-line change into a whole-file diff. *Caught by:* Diff size against the change asked for. *Instead:* Edit in place at the smallest span; never decide meaning for them.
- **K52 A fix in one copy only.** A fix lands in one copy, back end or word list and not the others, so they drift. *Example:* PR 518's overflow guard was not in the WGSL back end. *Caught by:* Running every back end on the same rows. *Instead:* One source of truth, or a check that every copy agrees.
- **K53 A rule hidden in code.** A rule lives where the store can't see it (in code, in a JSON blob, in one module's own dict), so nobody can check or explain it from the rows. *Example:* Checks written only in code; literals moved to JSON files instead of rows. *Caught by:* Asking the store to explain a behaviour. *Instead:* Data first, code last, never code alone: rules are rows, and needed code keeps a rows twin.
- **K54 Stale context outlived the rule.** A prompt, template, status file or memory keeps an old schema, name, pin or habit after the rows it came from changed. *Example:* No sighting yet: a handoff template still names a renamed column. *Caught by:* Pinning a commit or digest in every handoff and checking live rows at start. *Instead:* Generate boot text and handoffs from live rows with their pins.

## The Hedge Maze: Old fence or new hole

A limit kept after its reason left, or a fence torn down that was there for a good reason.

| Kind | Seen | Made | Planted | Fenced | Suspected | Families | Where caught |
|---|--:|--:|--:|--:|--:|---|---|
| K60 A fence kept after its reason left | 82 | 53 | 0 | 0 | 29 | anthropic:18, google:16, human:22, openai:26 | pruned |
| K61 A good fence torn down | 22 | 0 | 0 | 22 | 0 | anthropic:8, google:4, human:2, openai:8 | pruned |

- **K60 A fence kept after its reason left.** A limit is kept because it was always there, though the cost or limit that made it is gone. *Example:* Sprints boxed work for a human team's planning rhythm; agents re-plan in seconds. *Caught by:* The pruned-fork hunt asks whether the constraint changed. *Instead:* Name the reason; measure whether it still binds.
- **K61 A good fence torn down.** Reopening a branch closed for physics, integrity or harm. *Example:* Binary floating point for money; editing history in place; motion people can't turn off. *Caught by:* Fence check PF6 in the pruned hunt. *Instead:* Some branches stay closed; say why in one row.

## The Funhouse Mirror: Looks right but isn't

Passes on paper and fails in the room: invisible at full screen, fights the person's own habits, or missing what they expect.

| Kind | Seen | Made | Planted | Fenced | Suspected | Families | Where caught |
|---|--:|--:|--:|--:|--:|---|---|
| K70 Invisible in the room | 5 | 5 | 0 | 0 | 0 | anthropic:5 | deadends, forks |
| K71 Fights the person | 3 | 3 | 0 | 0 | 0 | anthropic:3 | deadends, forks |
| K72 A missing piece | 18 | 18 | 0 | 0 | 0 | anthropic:13, google:4, openai:3 | breaks, deadends, gaps |

- **K70 Invisible in the room.** Fine in a test or a screenshot, invisible or useless where it is actually used. *Example:* 74% opaque panels read as plain white at full screen. *Caught by:* A walk at real size by another family. *Instead:* Judge at the size and place it will be used.
- **K71 Fights the person.** It overrides the person's own layout, keys or needs. *Example:* Alt+Left is the browser's Back; new tiles first reordered the person's layout. *Caught by:* Real tasks at realistic scale (the usability floor). *Instead:* The person's layout and habits win.
- **K72 A missing piece.** Something people expect is not there (under the parity floor, or a word the language lacks). *Example:* No way to move a tile; no share of any kind. *Caught by:* Terrain walks of likely next asks. *Instead:* Build it or say plainly it is missing.

## The Closed Ride: The world said no

The setting stopped it: a missing install, a tool's own rule nobody knew, a limit that only shows at scale.

| Kind | Seen | Made | Planted | Fenced | Suspected | Families | Where caught |
|---|--:|--:|--:|--:|--:|---|---|
| K80 Not installed here | 7 | 7 | 0 | 0 | 0 | anthropic:3, google:2, tool:2 | breaks, deadends |
| K81 A tool's own rule we didn't know | 7 | 7 | 0 | 0 | 0 | anthropic:6, tool:1 | breaks, deadends, forks |
| K82 Only breaks at scale | 2 | 2 | 0 | 0 | 0 | anthropic:1, tool:1 | deadends |

- **K80 Not installed here.** It works in one setting and the next one lacks the install, runner or permission. *Example:* rclone works on the Linux sandbox and isn't on BEAST. *Caught by:* Running on each box profile. *Instead:* Ask what each box has before choosing a road.
- **K81 A tool's own rule we didn't know.** A tool refuses something by a rule of its own. *Example:* dbt refuses a second schema.yml entry for the same resource. *Caught by:* Running the real tool early. *Instead:* Read the tool's rules as rows before building on it.
- **K82 Only breaks at scale.** Fine on the sample, broken at real size (quadratic work, stack limits). *Example:* Math.min.apply over a million values ran out of stack. *Caught by:* Runs at realistic scale. *Instead:* Test at the scale people will use.

## Unsorted (held, waiting for a kind)

Source rows nobody has filed yet (check MK3). Tag each in rows/tags.csv or set it aside in rows/skips.csv.

- blind D22
- blind A01
- blind A02
- blind A03
- blind A04
- blind A05
- blind A06
- blind A07
- blind A08
- blind A09
- blind A10
- blind A11
- blind D23
- blind D24
- blind D25
- blind D26
- blind D27
- blind D28
- blind D29
- blind D30
- blind D31
- blind D32
- blind D33
- blind D34
- blind D35
- forks b21-kick/dropout
- forks walk-to-rows/function-level
- forks walk-to-rows/sampled-conversion
- forks walk-to-rows/says-word
- forks english-rules-beast/strict
- forks english-rules-beast/tail
- forks timelines-engine/t1951-tape
- forks timelines-engine/t1956-address
- forks timelines-engine/t1962-array
- forks timelines-engine/t1966-hierarchy
- forks timelines-engine/t1972-bitmaps
- forks timelines-engine/t1974-relational
- forks timelines-engine/t1978-dataflow
- forks timelines-engine/t1985-columns
- forks timelines-engine/t1999-vectors
- forks timelines-engine/t2011-compiled
- forks timelines-engine/t2016-gpu
- forks timelines-engine/t2019-incremental
- forks timelines-engine/t1962-array-2
- forks timelines-engine/t1972-bitmaps-2
- forks timelines-engine/t2011-compiled-2
- forks timelines-engine/t1951-tape-2
- forks timelines-engine/t1956-address-2
- forks timelines-engine/t1966-hierarchy-2
- forks timelines-engine/t1999-vectors-2
- forks timelines-engine/t2019-incremental-2
- forks account-free-share/local-smb
- forks b35-round-row/baseline
- forks b35-sql-holds/baseline
- forks w13-heldout/derpy
- forks w13-heldout/beast
- forks fifo-days/rows
- forks fifo-days/newest
- forks b35-desk-entry/direct
- forks relate-alias-norms/all
- forks relate-joined-target/best-overlap
- forks relate-order-equal/direction
- forks relate-inherit-reach/any
- forks relate-decision-grain/pair-drop
- forks relate-decision-grain/relation-feed
- forks relate-decision-grain/relation-action
- forks relate-engine-scale/python-memory
- forks c91-retry-days/start
- forks savant-context/phrase-weight
- forks savant-context/meaning-word-vectors
- forks savant-context/meaning-box-model
- forks archetype-count/five

## Standing dares

Booths no model family has fallen into yet, or only one has. Trip the team into one and the ticket is yours (rows/prizes.csv).

- K04 Two kinds squashed into one (The Telephone Tent): only anthropic:5
- K08 Order of work assumed (The Telephone Tent): only google:2
- K09 Gave up and said nothing (The Telephone Tent): only anthropic:1
- K12 Totals hide a move (Double Ring Toss): only openai:4
- K20 Missing read as no (The Fortune Teller): only anthropic:4
- K22 A hold leaked out (The Fortune Teller): only anthropic:1
- K24 A format changed under us (The Fortune Teller): only anthropic:7
- K25 Assumed nothing changed between check and act (The Fortune Teller): only anthropic:2
- K26 Announced before it arrived (The Fortune Teller): nobody yet
- K29 Wrong scale or precision (The Fortune Teller): only anthropic:1
- K33 A judge too kind (The Rigged Scale): only google:1
- K34 The test had seen the answers (The Rigged Scale): only openai:1
- K36 Trained to the gate (The Rigged Scale): nobody yet
- K42 Agreed to keep the peace (The Shell Game): nobody yet
- K43 One witness taken as the verdict (The Shell Game): nobody yet
- K44 Every family agreed and all were wrong (The Shell Game): nobody yet
- K45 A withdrawn yes came back (The Shell Game): nobody yet
- K46 The evidence was made by what it judges (The Shell Game): nobody yet
- K52 A fix in one copy only (The Vanishing Cabinet): only anthropic:3
- K53 A rule hidden in code (The Vanishing Cabinet): only anthropic:3
- K54 Stale context outlived the rule (The Vanishing Cabinet): nobody yet
- K70 Invisible in the room (The Funhouse Mirror): only anthropic:5
- K71 Fights the person (The Funhouse Mirror): only anthropic:3
- K81 A tool's own rule we didn't know (The Closed Ride): only anthropic:6, tool:1
- K82 Only breaks at scale (The Closed Ride): only anthropic:1, tool:1
- K83 Right day for the wrong event (Double Ring Toss): nobody yet
- K84 The batch became the bill (Double Ring Toss): nobody yet
