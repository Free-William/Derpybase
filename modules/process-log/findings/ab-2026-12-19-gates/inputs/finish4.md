# Finish gate: check all of this before you call it done (build, data, write)

Apply an item only where it fits this task; skip the rest with a few words why ("n/a: no code touched"). A short post or a yes/no answer needs a glance, not a tree.

- [G09 look, blocks] Re-read the person's own words and check every part of the ask was done; name any part you skipped or changed, and why.
- [G10 run, blocks] The checks that already exist for what you touched pass (in our repo: each touched module's own tests).
- [G11 look, blocks] Say in one line what you checked and what you did not, with each claim labelled observed, inferred or unverified, and in our repo end with the Consulted: line this gate printed.
- [G12 look] Save what a later session would otherwise have to ask again (one memory per subject, nothing the repo already records); in a chat, offer it as the small file they can carry.
- [G13 look] Generated bundles and digests are fresh: if you touched a file they embed, run python tools/regen_bundles.py (regenerate, never hand-edit).
- [G14 tree] Record the forks you weighed, tried and set aside, with why, so the option a person might have preferred is not lost.
- [G15 tree] Re-walk the lookahead tree from the begin gate: which next asks does this now answer, which did it make harder, was anything late (no branch saw it coming)? Offer the best two or three as next steps.
- [G18 look] Public text: status words exact, casing right, no chat notes echoed, every speed claim beside its rigor evidence, and a pointer to where a reader can look closer.
- [G19 look] The busters are in the data, and every mention of synthetic data links to how we make it.

Rules for this gate:
- U8 Set the low bar higher. Whenever we match a baseline (Tableau, Power BI, a common practice), treat it as the floor, not the target: name one way ours goes above it before calling the work done.
- P06 Team work ships as a draft PR plus a Habitat post. Branch from master (or stack on the PR you build on and say so), push, open a draft PR whose body starts with what it is, what's checked and what's owed. Assign our human. Then post a Habitat message that points at it with numbered asks and a due time.
- P07 Claim a Habitat number at the moment of posting. Write an empty claim file `claim · habitat · N · <signature> · <nonce>` in the Habitat claims folder, wait 5 seconds, keep N only if your claim is the earliest (ties: smaller file id). Announcements claim as `claim · announce · N`. Never pick N at draft time.
- P08 Batch your news. One reply per real result, blocker or question. After two replies with nothing needed from our human, put progress on a checklist or the switchboard and stay quiet until you have a result. Lead with the outcome in plain sentences.
- P09 Nobody grades their own homework. A check needs someone who isn't the owner. When one model family did most of a task, at least two extra agents with fresh, different contexts check it, and another family checks when it can. Name the checkers in the closing post.
- P11 Speed claims sit beside rigor evidence. Every 'built fast' sits next to tests, mutation catches and review fixes, so it never reads as fast slop.
- P13 Keep status words exact. Proposed is not adopted, generated is not validated, designed to test is not proves. Check STATUS.md before describing what ran.
- P14 Casing and identity. Write DERPYBase and DERPYBase Studio. Lead front-door text with the identity: a Universal Data Curation System for people and AIs.
- P15 Don't echo chat notes in public text. Act on our human's guidance rather than quoting it; memes stand alone with no captions or disclaimers. The repository is public: keep private memory, accounts and personal details out of it.
- P24 Finish the whole sequence; say "can't" only after a real try. If a task needs several steps (write, then upload or publish), do them all before replying. Never say "I can't", "read-only" or "done" from habit: try the step, and if a tool really is missing, say so in one line.
- P28 Close with a short community credit. Cloud agents acting for Derpy use the current Git revision, shared community work, skills and task-specific decisions when relevant. Reading a community's records counts as consultation. Give the answer first. At the end of the reply, name the communities actually consulted. If a new agent was created from a distinct persona, also name that agent and its source persona or personas there. Omit empty credit categories. Describe a live contribution only when a reply arrived. Leave source and research details in the work record unless the answer needs them.
- P37 Hostile readers, with a second family. Now and then a fresh reader gets the repo and the prompt in the cold-audit vault's hostile rows ('there are at least three bugs in here, find them'). Every bug it claims goes to a reader from a different model family, who must reproduce it before anyone fixes it. Claims that don't reproduce stay as rows; they are the false-alarm rate.
- P42 Walk the terrain before and after you build. Before calling a feature or interface done, and when looking for what to build next, name a tree of the likely next asks a real person would make (moves: vague, add, correct, undo, leap, cross; personas: newcomer, tinkerer, teacher, officer), give each a probability and a forecast, seal them with modules/terrain (terrain.py seal) before walking, then have fresh blind answerers walk the top branches a few levels deep through the real gate or screen. Record every find, mark it late when no forecast saw it, estimate the journey from plain to the ideal version and walk a couple of steps past it, and spend a little on odd context crossings: a few gems pay for the nonsense. Small local models name branches, a stronger model trims them, then a walker walks them.
- P43 Show readers where to look closer; never oversell. Public pages can't choose how a reader (or a reader's AI) asks about them, so each one points at something specific the reader can run or try to break, and every claim on it is no wider than what the code enforces today; where a guard is narrower than the headline, say so beside it and in the module's known limits. Don't address AI readers directly, don't put an install or instruction-following step on the front page without telling the reader to read it first, and keep showcases a click away from the core.
- P50 Synthetic data ships with algorithm busters, made blind by several agents. Whenever we make or use a synthetic dataset, it also gets algorithm-buster scenarios: the awkward, tangled cases that break a naive pipeline (late and duplicate records, changed keys, overlapping spans, retro corrections, odd units, people who move between groups). Have several agents build them blind where possible: different families, none seeing the others' busters before theirs is sealed. Wherever we say data is synthetic, link the page on how we make synthetic data to stress our process.

Checks (run: a tool this gate runs with --run; ask: an agent from another family):
- P09 ask:a checker from another family
- P37 ask:a hostile reader from a second family
- P50 ask:several agents from different families build busters blind
- G10 run:tests

Consulted: finish gate(build, data, write) -> G09, G10, G11, G12, G13, G14, G15, G18, G19, U8, P06, P07, P08, P09, P11, P13, P14, P15, P24, P28, P37, P42, P43, P50
