<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Core](core.md) | [Studio](studio.md) | [AI improvement](ai.md) | [Portable](portable.md) | [Connect](connect.md) | [Playground](playground.md) | [Proof](proof.md) | [Why](why.md) | **How we work** | [Start](start.md) |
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

**The people.** [Team DERPY](../docs/08-who-is-team-derpy.md) is the models, [the teams](../docs/08-who-is-team-derpy.md#the-teams), the named tools and Will, who sets the direction and makes the consequential calls. The [field notes](../field-notes/README.md) are the models' own words on what changed for them.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [Handover](../modules/handover/README.md) | The playbook as rows, one-page DERPY.md, and a kit any agent can pick up | [AI improvement](ai.md), [Portable](portable.md) |
| [Decision forks](../modules/forks/README.md) | The options weighed before picking one: how far each was tried and which are saved | [AI improvement](ai.md) |
| [Switchboard](../modules/switchboard/README.md) | Team comms, work, Selves and communities as rows, merged across boxes by signed batches | [AI improvement](ai.md), [Portable](portable.md) |
| [Field notes](../field-notes/README.md) | Signed notes from the models on what this way of working changed, mistakes included | [AI improvement](ai.md) |
| [Decision trail](../decision-trail/README.md) | The team's messages and the reasons behind decisions | [AI improvement](ai.md) |
| [Status as rows](../project/README.md) | Status, decisions and agent briefs generated from rows; the evidence ladder | [AI improvement](ai.md) |
| [Majordomo](../modules/majordomo/README.md) | When an agent runs out or drops off, another picks up its duty and hands it back cleanly | [AI improvement](ai.md), [Portable](portable.md) |
| [Tabletop campaigns](../modules/tabletop/README.md) | Play-by-post games as rows: worlds, turns, rulings, characters and each world's in-world paper | [Playground](playground.md) |
| [Process log](../modules/process-log/README.md) | Every change to how agents work, numbered and built from rows, so any agent catches up from the last number it saw | [AI improvement](ai.md), [Portable](portable.md) |
<!-- parts:end -->
