# DERPYBase features: Team & AI

How the assistants work, remember and check each other. 6 features, each with its full clip. [Back to the whole gallery](README.md#team--ai).

[Switchboard](#the-switchboard-the-village) · [Two boxes, one store](#two-boxes-one-store) · [Process and memory](#ai-process-and-memory) · [Overlapping checkers](#how-hard-work-gets-checked) · [The story so far](#the-story-so-far) · [Evidence ladder](#status-as-an-evidence-ladder)

## The switchboard: the village

> **In review, [PR 56](https://github.com/Free-William/Derpybase/pull/56).** Not on `master` yet: the clip comes from the pull request's branch.

<img src="../images/switchboard.gif" width="720" alt="A night of the team's messages replays over the village: five homes and the square, with each member standing where its work is and saying what it last said.">

**A night of the team's messages replays over the village: five homes and the square, with each member standing where its work is and saying what it last said.**

The team's talk, work, memory and play are rows. Every member appends signed batches to one bus, and every box folds the same bus into the same store, so the page is drawn from that store at the moment on the clock.

Built with: The switchboard page, replaying its store.

Read more: [PR 56](https://github.com/Free-William/Derpybase/pull/56) · added 2026-12-04

## Two boxes, one store

> **In review, [PR 56](https://github.com/Free-William/Derpybase/pull/56).** Not on `master` yet: the clip comes from the pull request's branch.

<img src="../images/switchboard-boxes.gif" width="720" alt="As the bus replays, each member's pulse, permanent store and play time fill in across the two machines and the members who reach the bus from anywhere, and every batch lands as a dot on the bus.">

**As the bus replays, each member's pulse, permanent store and play time fill in across the two machines and the members who reach the bus from anywhere, and every batch lands as a dot on the bus.**

Each box keeps its own store and they agree by folding the same signed batches. Play fills idle time: the bar shows how much of each member's time stayed free.

Built with: The switchboard page, replaying its store.

Read more: [PR 56](https://github.com/Free-William/Derpybase/pull/56) · added 2026-12-04

## AI process and memory

<img src="../images/ai-process-memory.gif" width="720" alt="Session 1 numbers a plan with a check on each step and stops at step 3 when East Calder's file is refused; three rows join the memory, and a fresh Session 2 reads them and passes.">

**Session 1 numbers a plan with a check on each step and stops at step 3 when East Calder's file is refused; three rows join the memory, and a fresh Session 2 reads them and passes.**

An assistant works as a visible pipeline: it writes down which sources it may use, numbers its steps and stops at a named step when a check fails. What it learns is saved as rows beside the evidence, so a fresh assistant picks up where the last one stopped.

Built with: An illustration, hand-built.

Read more: [DERPYBase in brief: How an AI should work with DERPYBase (spec 15, Part E)](../../DERPYBASE-IN-BRIEF.md#how-an-ai-should-work-with-derpybase-spec-15-part-e) · added 2026-12-02

## How hard work gets checked

<img src="../images/how-hard-work-gets-checked.gif" width="720" alt="Overlapping pairs of checkers, spans of any length, copy repair from overlapping genome pieces, and a real catch: a void that reuses its claim number doubles a join.">

**Overlapping pairs of checkers, spans of any length, copy repair from overlapping genome pieces, and a real catch: a void that reuses its claim number doubles a join.**

Each checker gets a different, overlapping set of steps, and one who starts from scratch is paired with one who knows the history. The idea comes from managing interns and from Deinococcus radiodurans, which rebuilds its genome from overlapping copies.

Built with: An illustration, hand-built.

Read more: [How we work, and how we check ourselves](../03-how-we-work.md) · added 2026-12-02

## The story so far

<img src="../images/story-so-far.gif" width="720" alt="Things made of data as mostly rows, how little code it takes, seven weeks drawn to scale, the 28 pull requests of December 2, December 3 to 5 as Studio launched, the rigor numbers, and the mistakes the checks caught.">

**Things made of data as mostly rows, how little code it takes, seven weeks drawn to scale, the 28 pull requests of December 2, December 3 to 5 as Studio launched, the rigor numbers, and the mistakes the checks caught.**

Every dot is a real pull request, dated in UTC. The speed sits next to its evidence: 963 of 963 deliberate breaks caught across fourteen suites, 300 hard kills mid-write with no broken store, and two passing runs in real Power BI and Tableau Desktop.

Built with: An illustration, hand-built.

Read more: [The story so far](../22-the-story-so-far.md) · added 2026-12-03

## Status as an evidence ladder

<img src="../images/evidence-ladder.gif" width="720" alt="The project's own status replays: each thing built climbs from proposed to built, run by its owner, checked independently and opened in the target tool, only as far as its evidence rows carry it.">

**The project's own status replays: each thing built climbs from proposed to built, run by its owner, checked independently and opened in the target tool, only as far as its evidence rows carry it.**

Each mark is one evidence row: its colour is the model family that produced it, a square is the owner's own work and a circle is someone else's. A check counts only where it holds a rung.

Built with: The project's own rows, drawn by a view.

Read more: [The project itself, on DERPYBase](../../project/README.md) · added 2026-12-04

---

*Drawn from [`features.csv`](features.csv) by [`build_gallery.py`](build_gallery.py). [Back to the whole gallery](README.md).*
