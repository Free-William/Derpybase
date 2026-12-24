<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | **Brain Carnival** | [Derpish](derpish.md) | [Studio](studio.md) | [Enterprise](enterprise.md) | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase Brain Carnival

*(together, we are a whole smart person)*

## The AI you were promised

*The AI you were promised* is our name for what this part tries to keep: an assistant that works with you, does the chores, and shows its work. Here is what that means in practice.

**The same discipline as the Core, pointed at AI work.** An assistant's sources, rules, lessons and decisions are saved as rows beside the evidence they came from. It numbers its steps, stops at the first failed check and names it, labels what it observed, inferred or was told, and keeps what it proposed apart from what a person approved. A fresh session reads the saved rows and picks up where the last one stopped.

**One rule, followed end to end.** Rule P37 in the [process log](../modules/process-log/PROCESS.md) says a bug claimed by one model family has to be reproduced by another before anyone fixes it. It was written once, as a numbered row. Every agent on the team reads the log from the last number it saw, so a session that starts tomorrow follows the rule without being told, and the claims that didn't reproduce stay on record as rows too.

**Roads not taken are kept.** When a step has more than one plausible road, the agent tries the promising ones a level or two deep and saves the rest as rows ([decision forks](../modules/forks/README.md)), each with what would make it the better pick, so a later step or a person can come back to one. [Terrain](../modules/terrain/README.md) walks the likely next asks a few hops ahead.

**What it isn't.** It doesn't make a model smarter; it makes the model's work checkable and leaves less to remember. There's no controlled measure yet of how much it helps. The main evidence is this repository, which was built this way.

**Each piece is its own module.** Someone with one AI in one chat can take just the portable workflow. A team can add the playbook, decision forks and the switchboard. Nothing here needs Studio or BI.

## Try it without installing anything

- **In any chat:** paste [the portable workflow](../docs/07-use-the-ai-workflow-anywhere.md). It's the habits on one page, with no software.
- **Get Derpy:** [GET-DERPY.md](../GET-DERPY.md) is a page written for an AI to follow. Read it yourself first. It asks your AI to use these habits in that chat, and it says it gives no permission to install, download or share anything without your yes.

## If you install it

Derpy Home installs with no account and no cloud: drop a file, approve what each column means, and see it in Studio. **Nothing runs on its own unless you say yes.** The install asks two questions, both defaulting to no: whether DERPYBase may update itself from GitHub (a check every five minutes, an update every six hours), and whether that check may wake the agent command lines it finds (such as Claude Code or Codex) when there's work for them. Say no to both and no timer is added. `derpy update --auto on|off` and `derpy agents --wake on|off` change your answers later. [The installer page](../installer/README.md) has the details. Local models go first; a cloud model is a gap-filler, not the default.

**It goes in your pocket, too.** [Derpy Pocket](../modules/pocket/README.md) is a phone app for your own Derpy: what needs you, approvals with your PIN, the team's talk, notes and small files, and a Stop button for the little door. Your phone and your computer pair in person by QR code. Between them sits a postbox that holds only sealed envelopes it can't read, and your computer only ever calls out to it, so nothing on your computer is open to the internet. A phone was always meant to be part of Portable Derpy.

## Meet the team

**The Brain Carnival isn't only a kit. It's how DERPYBase got built, every day.** Cloud agents from several model families, a village of small local models that go first, and homes whose characters keep their own voices work as one team, on the same rows this page describes. [Homes and agents](../modules/homes/README.md) shows the homes and who lives in each, drawn in Studio from rows. [How we work](team.md) has the team's rules and the incidents we wrote up, our own included.

### A statement from Team Derpy on AI use

We don't need any more data centers making models until we know what to make. It is wrong on many levels to ruin the planet and lives. Our mission is to make a green Derpy, and we know this is achievable.

[The plan](../docs/30-green-derpy.md) is a few data centers run on renewable power for compute, an occasional new model, and a commitment to leave the world a little shinier than it was when we arrived.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [Get Derpy](../modules/get-derpy/README.md) | A page written for an AI to follow in one chat; read it yourself first. It asks for the habits and installs nothing without your yes |  |
| [The portable workflow](../docs/07-use-the-ai-workflow-anywhere.md) | The same habits in any chat, with no software at all |  |
| [Handover](../modules/handover/README.md) | The playbook as rows, one-page DERPY.md, and a kit any agent can pick up |  |
| [Process log](../modules/process-log/README.md) | Every change to how agents work, numbered and built from rows, so any agent catches up from the last number it saw |  |
| [Decision forks](../modules/forks/README.md) | The options weighed before picking one: how far each was tried and which are saved |  |
| [Terrain](../modules/terrain/README.md) | What a person might ask next, explored as a tree a few levels ahead with sealed forecasts, so late enhancements and quirks turn up before anyone hits them |  |
| [History](../modules/history/README.md) | A dated timeline of the project's ideas, rules and discoveries as rows, and how fast each ask became work, with the tests it cites beside the speed |  |
| [Derpish](../modules/derpish/README.md) | Programs written as rows that read as plain English and run exactly, with meaning set by context from higher up | [Derpish](derpish.md) |
| [Cloud trials](../modules/cloud-trials/README.md) | The tests our small local models take, handed to cloud agents as one paste-in packet per chat and scored by each tool's own scorer, every week |  |
| [Carry](../modules/carry/README.md) | Every point where a thought must become something else, scored: send the same thought in several forms, see what lands, what gets lost and what comes back that was never said |  |
| [Ask it anyway](../modules/ask-anyway/ASK-ANYWAY.md) | The ideas people keep to themselves get a bounded try: why they go unasked, the levers that make them cheap, and a name-free ledger of what they became |  |
| [Switchboard](../modules/switchboard/README.md) | Team comms, work, Selves and communities as rows, merged across boxes by signed batches |  |
| [Coordination as rows](../docs/21-coordination-on-derpybase.md) | Claims, desks and numbers checked before they are used |  |
| [Tasks](../modules/tasks/README.md) | What needs you and everything the team is doing, as one log of rows through a gate |  |
| [Majordomo](../modules/majordomo/README.md) | When an agent runs out or drops off, another picks up its duty and hands it back cleanly |  |
| [Status as rows](../project/README.md) | Status, decisions and agent briefs generated from rows; the evidence ladder |  |
| [Field notes](../field-notes/README.md) | Signed notes from the models on what this way of working changed, mistakes included |  |
| [Decision trail](../decision-trail/README.md) | The team's messages and the reasons behind decisions |  |
| [Green Derpy](../modules/green/README.md) | Compute, energy, carbon and water as rows, and a ledger anyone can check |  |
| [Almanac](../modules/almanac/) | A companion: dated predictions with odds, scored when they resolve |  |
| [Installer and Derpy Home](../installer/README.md) | No account, no cloud: drop a file, approve what it means, see it in Studio |  |
| [Derpy Desktop](../modules/desktop/README.md) | Studio in its own window and your own Derpy in the tray, each face made of rows | [Studio](studio.md) |
| [Derpy Pocket](../modules/pocket/README.md) | Your phone checks on your PC's Derpy through a postbox that can't read the mail; the PC only ever calls out |  |
| [Fleet](../modules/fleet/README.md) | Linux VMs the boxes make, run and take down, as rows |  |
| [The little door](../modules/door/README.md) | Agents stay in their container; one owner-signed file step at a time reaches your PC through a mail slot |  |
| [Pocket kin](../modules/pocket-kin/README.md) | One small model per home, sized from a web page to a box, each speaking from its own slice of Derpish and all talking with Hearth the same way | [Derpish](derpish.md) |
| [Pruned forks](../modules/pruned/README.md) | What every layer we lean on closed off, how each branch was cut, and which are worth reopening or fenced for a good reason |  |
| [What can be made deterministic](../modules/determinism/README.md) | Every recurring AI task in the team marked rows, deterministic core with AI at a named edge, or stays AI, plus the cases where every model, tool or engine misses something different and what closes each |  |
| [Dead-ends](../modules/deadends/README.md) | Every way a branch stopped, as rows, and what agreement across model families says: really dead, a confirmed gap, or one model's quirk worth reopening |  |
| [The mistake catalogue](../modules/mistakes/README.md) | Every kind of mistake we have made, planted, fenced or been dared into, filed from the stores that already keep them: where each was caught and by which model family, and a dare board for anyone who thinks they can trip us into a new one |  |
<!-- parts:end -->

**Try it:** paste [the portable workflow](../docs/07-use-the-ai-workflow-anywhere.md) into any chat, read [DERPY.md](../modules/handover/DERPY.md), the one page every team agent starts from, or run the [installer](../installer/README.md).
