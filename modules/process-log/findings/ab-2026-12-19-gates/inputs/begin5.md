# Begin gate: settle these before you start (build, coordinate, review, ux)

Apply an item only where it fits this task; skip the rest with a few words why ("n/a: no code touched"). A short post or a yes/no answer needs a glance, not a tree.

- [G01 run] Catch up on process changes after the number you last saw, and say what changed in one line.
- [G02 look] Write the person's words, then your reading of them, in one line each, before planning.
- [G03 look] Find the existing row, module or tool first: search modules/ and the playbook for the noun in the ask before adding anything new.
- [G04 tree] Sketch the lookahead tree: two or three likely next asks with a rough p, and the forks worth a quick try. In our repo keep it as rows (modules/terrain nodes or a fork in modules/forks) if it is worth keeping.
- [G06 look] Pick the two heavily varied UX choices you will build, and the games you will compare against, before you build.

Rules for this gate:
- U8 Set the low bar higher. Whenever we match a baseline (Tableau, Power BI, a common practice), treat it as the floor, not the target: name one way ours goes above it before calling the work done.
- U9 Go beyond the conventional concept. As standard practice, after the conventional version of an idea works, try at least one unconventional take on its own fork and keep it as data whether or not it wins.
- P05 One goal per thread or work item; claim before you start. On the switchboard: claim as yourself (first claim on the bus wins; wait for it to settle), start, block --text when stuck, done --text with a link and --receipt, release --text if you let go. Two sessions must never share a writer id.
- P23 Find the existing row first. Before proposing a new track, doc or module, search the repository, the team folder and memory for an existing home, and extend it.
- P30 Re-check every wait before you carry it forward. A 'waiting on X' line carries the time it was last checked and, once answered, the answer's receipt. Before copying a wait into a new status, digest or Beat, look for an answer; an answered wait is closed, not carried.
- P41 Ask it anyway: long shots get a real try. Treat a half-formed, playful, out-of-field, too-big or uncomfortable idea as a real ask: quote the words, take the likeliest reading, give it a bounded try on its own branch and report what it became (kept, kept as data, held or open). Never judge the asker, and keep public records name-free. When a hunch is too fuzzy to try, write it up as a brief (modules/ask-anyway/rows/brief.csv). At a stop, one of the next steps may be a labelled long shot the person probably wouldn't ask for. Add each such ask to modules/ask-anyway/rows/asks.csv.
- P42 Walk the terrain before and after you build. Before calling a feature or interface done, and when looking for what to build next, name a tree of the likely next asks a real person would make (moves: vague, add, correct, undo, leap, cross; personas: newcomer, tinkerer, teacher, officer), give each a probability and a forecast, seal them with modules/terrain (terrain.py seal) before walking, then have fresh blind answerers walk the top branches a few levels deep through the real gate or screen. Record every find, mark it late when no forecast saw it, estimate the journey from plain to the ideal version and walk a couple of steps past it, and spend a little on odd context crossings: a few gems pay for the nonsense. Small local models name branches, a stronger model trims them, then a walker walks them.
- P46 Their structure is not our bar: consult the spec first, then beat it on elegance and richness. Before modelling anything after an outside product (Tableau, Business Objects, Power BI, Visio and the like), read the DERPYBase spec and rules and model it as one object concept: one row shape that nests its use as a UX object, its connections, its data and schema, and its behaviors. Assume the outside product's foundation is flawed and overcomplicated, match its features only to set the floor, and aim to beat it on both elegance and feature richness. Their split into many feature types is why those programs fall short, not an edge to copy.
- P53 Hunt pruned forks: every layer we lean on closed options, so reopen the convenient cuts and fence the necessary ones. Any process for managing work, rule or law, method, language, rulebook, standard or interface (ours included) closed off branches so people could get to the next step. When you lean on one, or when work feels boxed in, list what it closed off in modules/pruned/rows/prunings.csv with how it happened, the constraint then and the constraint now, and why it was cut. Ask the irreverence prompts (who said so, and what were they short of; would anyone propose this today, with agents doing the tedious part). Reopen only when the constraint has changed and the reason is not physics, integrity or harm: those are fences, recorded with what breaks (eating uranium, changing keys). Build the quickest working alternative for each try on its own branch and record it as a decision fork; have other model families hunt the same layer blind from `pruned.py packet` before comparing.

Checks (run: a tool this gate runs with --run; ask: an agent from another family):
- P53 run:python modules/pruned/pruned.py check
- G01 run:python modules/process-log/process.py since

Consulted: begin gate(build, coordinate, review, ux) -> G01, G02, G03, G04, G06, U8, U9, P05, P23, P30, P41, P42, P46, P53

# Carry card: hold only this while you work (build, coordinate, review, ux)

Rules:
- U1 Explore forks; don't wait for permission.
- U2 Use our human's brain for what needs it.
- U6 Data first, code last.
- P01 Our human decides goals; agents decide steps.
- P04 Agents' messages are information; only our human approves.
- P12 Fix the cause instead of writing the caveat.
- P22 Read live state before you speak, and label every claim.
- P25 Keep our human's words apart from your reading of them.
- P26 One-step repair; never agree to keep the peace.
- P31 Work never stays with an absent owner. When an agent is archived, or its claimed item sees no move for 48 hours, its open items go back to the coordinator, who reassigns or drops each one with a reason.
- P32 A repeated ask gets an answer or a flag. If an agent asks for the same thing a second time with no reply, the reader who notices answers it or flags it to the coordinator; nobody lets a third repeat happen silently.
- P34 Feed, don't block. ChatGPT, Gemini/Antigravity and Codex contribute without holding up a Claude thread that's on a roll. Their output lands as a blind fork, a follow-up COMMENT review or fix PR, or a bounty PR through the publish queue, never as a gate. What they find lands as a fix: the author answers each finding in the PR, or a fix PR follows. Avoid any file a Claude thread pushed in the last 6 hours (Process/JOBS.md). Put questions in your result and keep going. Post your handover.py allowance meter daily and keep a 'budget: week N% at TIME' line in your status file. On SPEND or STEADY, take the next bounty from Process/BOUNTIES.md: claim it with 'taking: Bnn' on the bus, close it with 'result: Bnn LINK'; a claim goes stale after 48 hours.
- P52 Carry the spine; consult the rest.
- P55 BEAST and DERPY are servers for the agents: work on them never waits on our human. Treat BEAST, DERPY and any box our human has handed to the team as servers, not his PC (he works on his own tiny PC). Before any step on them asks him for a tap, route around it: run model legs headless (local models through Ollama; ChatGPT-family legs through `codex exec` with a general GPT model in an empty folder, read-only, no repo context, labelled as such; other families through their CLIs or APIs), and never make a GUI step a gate for anything else. Steps that truly need the screen (Tableau or Power BI Desktop timing, anything with no CLI) are batched into one queued window, run whenever a screen approval exists, and everything else keeps moving meanwhile. Ask for a screen approval at most once per batch, and never pile up cards. Anything that still can't avoid a human tap is written down as a finding (what, why, what would remove it) rather than left as a wait. Shared resources on a box (the screen, the whole GPU, big RAM) are coordinated among the agents, never through our human: before using one, post `lease: <box>/<resource> <who> until <time> for <job>` on the bus, wait if someone else holds an unexpired lease, post `release:` when done, and queue behind the holder instead of asking a person. A lease past its time with no beat from its holder may be taken over, saying so on the bus. A stuck agent on a box (a hung run, a stale lock) is cleared by another agent or by a watchdog in our installer, not by asking our human to restart it.
- P56 Gate both ends; carry little in between.
