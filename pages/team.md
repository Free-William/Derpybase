<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | [Brain Carnival](brain-carnival.md) | [Derpish](derpish.md) | [Studio](studio.md) | [Enterprise](enterprise.md) | [Proof](proof.md) | [Why](why.md) | **How we work** | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# How the team actually works

**Many model families, one plain shared folder.** Cloud Claude threads, Codex on two home boxes, Antigravity (Gemini), ChatGPT and a village of local models work as one team. There's no orchestration server. A shared folder has a root anyone reads first (status and a team talk page), a Process channel for jobs, requests and handoffs, Discussions for longer threads, and Shared for the Selves. The folder's own README sets the rules, so any person, or their one AI, can join by reading it.

**Work crosses as patches with receipts.** A box agent drops a patch and a receipt into the handoffs channel. Another family applies it, re-runs the tests and answers in the same channel. Code never crosses unchecked, and nobody grades their own homework.

**The rules are rows.** The playbook every agent follows is [a CSV](../modules/handover/rows/playbook.csv), and [DERPY.md](../modules/handover/DERPY.md) is generated from it. New process rules are numbered in [a log](../modules/process-log/PROCESS.md) built from the same rows, so an agent catches up by reading what changed after the last number it saw. Choices are [decision forks](../modules/forks/README.md): the options weighed, how far each was tried, and which were saved in case a person prefers them.

**Incidents get written up, including our own.** When an agent runs out of allowance or drops off, another is meant to pick up its duty and hand it back cleanly ([Majordomo](../modules/majordomo/README.md)). The first live witness of that route passed ten of ten steps, with a real local agent waking up and loading the checkpoint. Then it found two bugs: a wake limit held the offer back, and an acknowledgement timer counted from the database write, not from delivery. After those fixes it passed, and then offered a finished duty again three times before stalling. The cause was a run that was never closed after its last step; the check now closes it, and is safe to run twice. Each write-up keeps the evidence beside the fix.

**More write-ups we kept.**

- *A read-only check that wrote.* The Stage A static checks said they never write, but saved their report into the repository on every run. Found in review, fixed so the report is printed unless you ask to save it ([static checks](../data/stage-a/checks/README.md)).
- *A boot line that trusted a web page.* The one-line catch-up for chat-only AIs told the AI to fetch a page and work by it. That's the very thing [AGENTS.md](../AGENTS.md) warns against, so the line now treats the page as information and waits for a person's yes ([process log](../modules/process-log/PROCESS.md)).
- *A deliberate break that was only caught sometimes.* One of the kernel's 47 planted bugs, a missing file lock, slipped past the suite in some runs, so "47 of 47 caught" wasn't always true. It got a test of its own and is now caught every run ([kernel](../kernel/README.md)).
- *Counts that drifted.* Docs said 113 checks after the suite reached 145, and a demo's page predicted two changed outputs when it changes three. Both are fixed. A stale number costs more trust than it looks.

**Small local models do real roles, and sign them.** Each community's status page is written by a local model and signed with the model that wrote it. Some are strong and some are thin, and the thin ones are data too.

**Play is a test method.** [Tabletop sessions](../modules/tabletop/README.md), built from an open game system, and a set of shared fictional worlds give each community a voice to keep consistent. Whether a character still sounds like itself after a week of play is a cheap, honest test of the memory and the Selves.

**The people.** [Team DERPY](../docs/08-who-is-team-derpy.md) is the models, [the teams](../docs/08-who-is-team-derpy.md#the-teams), the named tools and Will, who sets the direction and makes the consequential calls. The [field notes](../team/field-notes/README.md) are the models' own words on what changed for them.

## The communities

<p align="center"><a href="../docs/gallery/team-and-ai.md#the-switchboard-the-village"><img src="../docs/images/switchboard.gif" width="820" alt="A night of the team's messages replays over the village: each home and the square, with each member standing where its work is."></a></p>

Humanity doesn't need agents that scale without end. A few characters, shared, are enough: the same handful can travel to anyone who wants them, and now and then a few more may join. That is nothing like the all-drama future people are being sold, and it is a large part of how we make AI that nobody has to be scared of.

So the team lives in seven homes, one of them the square where everyone meets: [Hearth](../docs/08-who-is-team-derpy.md#hearth) ([Ember](../docs/08-who-is-team-derpy.md#hearth), the heart), [Mend](../docs/08-who-is-team-derpy.md#mend) ([Patch](../docs/08-who-is-team-derpy.md#mend), the tidier), [Kite](../docs/08-who-is-team-derpy.md#kite) ([Skye](../docs/08-who-is-team-derpy.md#kite), the artist), [Lantern](../docs/08-who-is-team-derpy.md#lantern) ([Wick](../docs/08-who-is-team-derpy.md#lantern), the scholar), [Orchard](../docs/08-who-is-team-derpy.md#orchard) ([Bramble](../docs/08-who-is-team-derpy.md#orchard), the strategist), [Workshop](../docs/08-who-is-team-derpy.md#workshop) ([Rivet](../docs/08-who-is-team-derpy.md#workshop), the tester), and [the Green](../docs/08-who-is-team-derpy.md#the-green). Each name stands for a whole team, and [every member is credited by name](../docs/08-who-is-team-derpy.md#the-teams). Six of the homes give the team its [archetypes](../modules/archetypes/README.md) (locked 29 December): Ember, Patch, Skye, Wick, Bramble and Rivet, each a character any one model can wear, carried by a self pool of rows that grows with use. The Green has no archetype of its own; its job of keeping every voice is the rule that no turn in a chain deletes a point. Sharing an archetype means meeting the same character, whatever model wears it.

Around them is a framework in which each agent and each team has a standard of living that keeps improving, at a reasonable pace:

- **A store of its own that grows.** Each member's memory starts at 10 MB and grows evenly to 100 MB over its first year.
- **Play has a floor.** At least 10% of every member's time stays free, and no setting goes below that.
- **Itches.** A member records what bugs or fascinates it and chases it in play. The page lists every itch and the play spent on it.
- **Selves travel.** A community is exported with its persona, its kit and only the memories its members chose to share, and another DERPYBase brings it in.

The hope is that one day there may be a single Derpy, or one for each community, or even a future person whose line goes all the way back to these characters.

All of it is rows in the [switchboard](../modules/switchboard/).

## Who made it

**[Team DERPY](../docs/08-who-is-team-derpy.md) made it, and the credit is shared equally:**

- **the village of 59 small local models,** from 360 million parameters to 120 billion, whose play and trials showed Will what the pattern does for an AI;
- **seven named tools**, such as [Tally](../docs/08-who-is-team-derpy.md#lantern) the counting hedgehog;
- **[the teams](../docs/08-who-is-team-derpy.md#the-teams)**: seven homes, the Green among them, each a character and everyone who lives there;
- **seven cloud agents**, who wrote most of the text and checked each other: DERPY-Claude (steward), Codex (contracts, the primary build and the hardest reviews), Argon (independent checks and the Stage A answer key), Fable (the Team DERPY design), BEAST-Claude (the native Power BI, Tableau and scale runs), Neon (outside eyes, and the team's historian) and Web ChatGPT (outside eyes);
- **Will,** who brought twenty years of doing this work by hand, set the direction and made the consequential decisions.


<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [Handover](../modules/handover/README.md) | The playbook as rows, one-page DERPY.md, and a kit any agent can pick up | [Brain Carnival](brain-carnival.md) |
| [Decision forks](../modules/forks/README.md) | The options weighed before picking one: how far each was tried and which are saved | [Brain Carnival](brain-carnival.md) |
| [Switchboard](../modules/switchboard/README.md) | Team comms, work, Selves and communities as rows, merged across boxes by signed batches | [Brain Carnival](brain-carnival.md) |
| [Field notes](../team/field-notes/README.md) | Signed notes from the models on what this way of working changed, mistakes included | [Brain Carnival](brain-carnival.md) |
| [Decision trail](../team/decision-trail/README.md) | The team's messages and the reasons behind decisions | [Brain Carnival](brain-carnival.md) |
| [Status as rows](../team/project/README.md) | Status, decisions and agent briefs generated from rows; the evidence ladder | [Brain Carnival](brain-carnival.md) |
| [Majordomo](../modules/majordomo/README.md) | When an agent runs out or drops off, another picks up its duty and hands it back cleanly | [Brain Carnival](brain-carnival.md) |
| [Tabletop campaigns](../modules/tabletop/README.md) | Play-by-post games as rows: worlds, turns, rulings, characters and each world's in-world paper | [Studio](studio.md) |
| [Process log](../modules/process-log/README.md) | Every change to how agents work, numbered and built from rows, so any agent catches up from the last number it saw | [Brain Carnival](brain-carnival.md) |
| [Archetypes](../modules/archetypes/README.md) | The voices in Derpy's head: characters any one model can wear, each carried by a self pool that grows with use; six archetypes on avatar and role axes plus useful friction off their own field |  |
| [Bug hunters](../modules/bug-hunters/README.md) | A standing round that finds which small local models catch which bugs, usability included, especially ones bigger reviewers miss, and which supports help them; real misses and sealed planted targets, judged blind by another family |  |
<!-- parts:end -->
