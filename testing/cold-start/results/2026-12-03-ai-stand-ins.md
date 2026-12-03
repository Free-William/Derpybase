# Run AI1, 2026-12-03: AI stand-ins before the first real people

**Who:** five fresh-context Claude agents, each given only a persona, a read-only copy of the repository and the instruction to behave like a newcomer. They were given no project history and no hypotheses about what would break. All five are one model family, so this run checks reading, not independence. The human runs are the real test.

| Agent | Persona | Path | Copy read |
|---|---|---|---|
| 1 | BI analyst (Tableau, Power BI, Snowflake), not a developer, 30 minutes | README, then Studio, then the kernel | the `data-io` branch, the tip with most of the Studio stack, as a stand-in for post-merge `master` |
| 2 | Tabletop game master who doesn't code, 30 minutes | README, then the Campaign Wiki starter, pasted into a simulated generic chat assistant | same |
| 3 | Data engineer (Python, dbt, Postgres), skeptical, 20 minutes | every documented command, then Studio in headless Chromium | same |
| 2b | A second game master, after the starter fixes below | the fixed Campaign Wiki starter only | this branch |
| 4 | Three readers (data engineer, BI analyst, hobbyist) | the current landing page only | `caveats-pay-off` (PR 21) |

Agent 1's and 2's README notes were on an older README than `master`'s, so README findings below come from agent 4 only.

## What they could say after a few minutes

- **Analyst, 5 minutes:** "A design document written by AI agents. There's a demo app called Studio that claims to stand in for a Power BI or Tableau semantic layer, and the GIFs look amazing. Today I can open a demo page with fake healthcare data, paste a prompt into an AI, or run a Python test file. I can't point it at my own warehouse or model."
- **Game master, 1 minute:** "Some AI tool for company spreadsheets that can apparently also keep my campaign notes straight."
- **Engineer:** "It's real: every documented command passes, the kernel is small and readable, Studio loads with no errors, and the Power BI export is a genuine file." Would star it, not adopt it: "an in-memory reference plus a static demo, wrapped in lore."
- **Landing page, 2 minutes:** none of the three readers got past line 60; none found a first thing to do in 2 minutes, and the analyst found none in 5.

## Quit points

| Persona | Where they'd have left | The one change they named |
|---|---|---|
| Analyst | Studio's Power BI · Tableau tab says "Read a .pbip/TMDL, .bim…" and has no file picker | Say what works today, or make import work |
| Game master | The first screen of the assistant's reply: "Step 1 – Intake… Step 2 – Dictionary" and a table of row IDs, before any recap or character page | Ask for the things a GM wants first, machinery after |
| Engineer | Studio's AI box ignored "revenue by zip code for last week" and built its scripted plan under a caption saying "planned from your words" | Make it use the words, or say it doesn't |
| Landing page | Before finding anything to run or try | A "what you can do today" block and a 3-row "pick your path" near the top |

## What was fixed here (this pull request)

Every starter prompt (eleven of them, plus "invent your own"):
- **Outputs first.** Each reply now shows the things asked for, in plain words, before the dictionary, the new or changed rows and the step log. The whole store comes only when the person says "save", as one text block, and the assistant reminds them to save before stopping. Before, the prompt asked for "the whole store as a file" at the end of a reply, which most browser chats can't make and which buried the useful part.
- **No prior knowledge assumed.** The prompt now says the assistant doesn't need to know DERPYBase: the rules are all it needs. (A generic assistant spent its first line saying it had never heard of it.)
- **"Next time"** under every prompt: where to keep the saved block, and that carrying on means pasting the prompt, then the block, then new material. Agent 2b named the missing next-session step as the biggest practical gap for a non-coder.
- **Plain status lines.** Each starter's status now opens with what a newcomer needs (proposed, tried once by a fresh AI assistant, no outside person yet, and where to tell us how it went). The team's provenance notes (message numbers, homes, spec sections) are kept in a fold-out below it.
- The starters page's "check the receipts" now says what a receipt is.

The Campaign Wiki starter, in particular:
- The sample names the player characters (Mira and Bren) and says Mira told the party about the key and Vell hasn't noticed; the expected results now check that no player view says Vell knows.
- Narrated events and GM notes are canon; "maybe" means rumour. One page per character, player and non-player, with what each player character knows, then the GM view.
- "Published rules" became "the game's published rules".

**Re-run (agent 2b) after the fixes:** the reply opened with session recaps and character pages, player view then GM view. All of the doc's expected results were met except the house rule's "kept apart from the published rules", which can't be checked when no published rules are recorded. The persona said she'd read the recaps aloud at the table. The remaining gaps it named (the saved block's home and the next-session step, events having no status, "maybe") are the fixes above, made after that run.

## Routed to the work that owns those files

- **Kernel** (to the kernel durability work, PR to follow): `python3` and `py` instead of `python`; a "Run it in a minute" block before the review history; the in-memory limit on the first screen (its file-backed store fixes the cause); count drift inside `kernel/`; test headers in the suite's output.
- **Studio and the semantic layer** (to the stack merge, then a follow-up PR on merged `master`): the AI box should plan from the words typed; the import step needs a real file picker; a fresh Dashboard should open with tiles, so the hover-links GIF can be reproduced on first open; `studio_bridge.py` rewrites the committed `studio.html` and a tracked `.pyc`; `open studio.html` is macOS-only.
- **Landing page** (to the README and STATUS alignment): the single-file bundles are about 140,000 and 80,000 tokens, not 80,000 and 35,000; the status box and STATUS.md disagree on whether reconciliation has started; a "what you can do today" block and a 3-row "pick your path" near the top; the five-row example sits about 120 lines down; the tower's alt text is about 130 words; two different runs' row counts read as clashing; after the merge, nothing should still say Studio is "in an open pull request".

Each finding is a row in [`findings.csv`](findings.csv) with its status.

## What they liked

- "Same total, different people": the analyst has sat in that meeting, and the kernel demo reproducing it in a terminal "felt real".
- Studio's wiring lines, trust and hold markers and as-of picker: "things Power BI doesn't give her". It loaded instantly, with no install and no console errors.
- The game master's player view beside the GM view, and the disproved sighting kept as what the party believed then: "what he came for".
- Honest status notes. Annoying, but trusted.
