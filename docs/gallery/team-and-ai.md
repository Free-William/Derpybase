# DERPYBase features: Team & AI

How the assistants work, remember and check each other. 10 features, each with its full clip. [Back to the whole gallery](README.md#team--ai).

[Switchboard](#the-switchboard-the-village) · [Two boxes, one store](#two-boxes-one-store) · [Process and memory](#ai-process-and-memory) · [Work as slices and trees](#slices-and-their-trees) · [Slices and trees, inline](#slices-and-their-trees-chips-in-place) · [Typed: the process trees](#slices-and-their-trees-built-from-a-sentence) · [Typed trees, right rail](#slices-and-their-trees-built-from-a-sentence-right-rail) · [Overlapping checkers](#how-hard-work-gets-checked) · [The story so far](#the-story-so-far) · [Evidence ladder](#status-as-an-evidence-ladder)

## The switchboard: the village

<img src="../images/switchboard.gif" width="720" alt="A night of the team's messages replays over the village: five homes and the square, with each member standing where its work is and saying what it last said.">

**A night of the team's messages replays over the village: five homes and the square, with each member standing where its work is and saying what it last said.**

The team's talk, work, memory and play are rows. Every member appends signed batches to one bus, and every box folds the same bus into the same store, so the page is drawn from that store at the moment on the clock.

Built with: The switchboard page, replaying its store.

Read more: [PR 56](https://github.com/Free-William/Derpybase/pull/56) · added 2026-12-04

## Two boxes, one store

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

## Slices and their trees

> **In review, [PR 348](https://github.com/Free-William/Derpybase/pull/348).** Not on `master` yet: the clip comes from the pull request's branch.

<img src="../images/process-forest.gif" width="720" alt="Fifteen slices of work grow as lanes, each decision recorded with decision forks sprouting a small tree of the options it named, tried, built or shipped. The slices drop into master through their pull requests, other families' checks and our human's go; then a later step asks the forest which roads changed later and which saved roads wait on work that has since landed.">

**Fifteen slices of work grow as lanes, each decision recorded with decision forks sprouting a small tree of the options it named, tried, built or shipped. The slices drop into master through their pull requests, other families' checks and our human's go; then a later step asks the forest which roads changed later and which saved roads wait on work that has since landed.**

A form on the hybrids bench drawn from the team's own rows: the decision-forks log (56 decisions, 161 options) plus two small tables of slices and waits in semantic-layer/ux/rows/process. Taken roads are blue, saved roads are dashed orange with the reason to come back, and a later step reads them instead of starting cold. Nothing in the picture is typed in by hand.

Built with: Studio's Hybrids tab, in the Tinkerer work style and the Right rail look: the key and build notes slide over from the rail, then Present and Build it pop the found cards out and back in.

Read more: [Decision forks](../../modules/forks/README.md) · added 2026-12-15

## Slices and their trees, chips in place

> **In review, [PR 348](https://github.com/Free-William/Derpybase/pull/348).** Not on `master` yet: the clip comes from the pull request's branch.

<img src="../images/process-forest-inline.gif" width="720" alt="Fifteen slices of work grow as lanes, each decision recorded with decision forks sprouting a small tree of the options it named, tried, built or shipped. The slices drop into master through their pull requests, other families' checks and our human's go; then a later step asks the forest which roads changed later and which saved roads wait on work that has since landed.">

**Fifteen slices of work grow as lanes, each decision recorded with decision forks sprouting a small tree of the options it named, tried, built or shipped. The slices drop into master through their pull requests, other families' checks and our human's go; then a later step asks the forest which roads changed later and which saved roads wait on work that has since landed.**

The same scene in a second, very different layout, because good interface tastes exclude each other. The forms, tips, key and build notes wait in chips and pop out over the picture; the cards a later step finds name the rows they came from.

Built with: The same clip in the Storyteller work style and the Chips in place look: each part waits as a pill where it belongs and drops down as a solid card.

Read more: [Decision forks](../../modules/forks/README.md) · added 2026-12-15

## Slices and their trees, built from a sentence

> **In review, [PR 348](https://github.com/Free-William/Derpybase/pull/348).** Not on `master` yet: the clip comes from the pull request's branch.

<img src="../images/build-forest.gif" width="720" alt="Someone types &quot;show how the team works: slices of work and the trees they grew&quot;, then &quot;same but only the saved roads, up to the joins&quot;, then &quot;same but up to later steps, finding roads waiting on other work&quot;, and the sentence snaps to match each time.">

**Someone types "show how the team works: slices of work and the trees they grew", then "same but only the saved roads, up to the joins", then "same but up to later steps, finding roads waiting on other work", and the sentence snaps to match each time.**

The words are planned in the page, with no language model, and the step list says which word set which piece. The last ask finds the three saved roads in one slice whose reason to come back named two other slices that have since joined master.

Built with: Studio's Hybrids tab, in the Cockpit work style and the Chips in place look: three typed sentences, then Ctrl K finds a saved road by name.

Read more: [Decision forks](../../modules/forks/README.md) · added 2026-12-15

## Slices and their trees, built from a sentence (right rail)

> **In review, [PR 348](https://github.com/Free-William/Derpybase/pull/348).** Not on `master` yet: the clip comes from the pull request's branch.

<img src="../images/build-forest-rail.gif" width="720" alt="Someone types &quot;show how the team works: slices of work and the trees they grew&quot;, then &quot;same but only the saved roads, up to the joins&quot;, then &quot;same but up to later steps, finding roads waiting on other work&quot;, and the sentence snaps to match each time.">

**Someone types "show how the team works: slices of work and the trees they grew", then "same but only the saved roads, up to the joins", then "same but up to later steps, finding roads waiting on other work", and the sentence snaps to match each time.**

The same three asks in a second, very different layout. Ctrl K search reaches every form, tucked part and fact in the forest, so nothing put away is lost.

Built with: The same typed clip in the Presenter work style and the Right rail look: the build notes slide over from the rail while each sentence builds, then step back.

Read more: [Decision forks](../../modules/forks/README.md) · added 2026-12-15

## How hard work gets checked

<img src="../images/how-hard-work-gets-checked.gif" width="720" alt="Overlapping pairs of checkers, spans of any length, copy repair from overlapping genome pieces, and a real catch: a void that reuses its claim number doubles a join.">

**Overlapping pairs of checkers, spans of any length, copy repair from overlapping genome pieces, and a real catch: a void that reuses its claim number doubles a join.**

Each checker gets a different, overlapping set of steps, and one who starts from scratch is paired with one who knows the history. The idea comes from managing interns and from Deinococcus radiodurans, which rebuilds its genome from overlapping copies.

Built with: An illustration, hand-built.

Read more: [How we work, and how we check ourselves](../03-how-we-work.md) · added 2026-12-02

## The story so far

<img src="../images/story-so-far.gif" width="720" alt="Things made of data as mostly rows, how little code it takes, seven weeks drawn to scale, the 28 pull requests of December 2, December 3 to 7 as Studio launched and outside reviewers went through it, the week after with hostile readers, the rigor numbers, and the mistakes the checks caught.">

**Things made of data as mostly rows, how little code it takes, seven weeks drawn to scale, the 28 pull requests of December 2, December 3 to 7 as Studio launched and outside reviewers went through it, the week after with hostile readers, the rigor numbers, and the mistakes the checks caught.**

Every dot is a real pull request, dated in UTC. The speed sits next to its evidence: 1,968 of 1,972 deliberate breaks caught across thirty-three suites, 300 hard kills mid-write with no broken store, and the real Power BI and Tableau Desktop runs.

Built with: An illustration, hand-built.

Read more: [The story so far](../22-the-story-so-far.md) · added 2026-12-03

## Status as an evidence ladder

<img src="../images/evidence-ladder.gif" width="720" alt="The project's own status replays: each thing built climbs from proposed to built, run by its owner, checked independently and opened in the target tool, only as far as its evidence rows carry it.">

**The project's own status replays: each thing built climbs from proposed to built, run by its owner, checked independently and opened in the target tool, only as far as its evidence rows carry it.**

Each mark is one evidence row: its colour is the model family that produced it, a square is the owner's own work and a circle is someone else's. A check counts only where it holds a rung.

Built with: The project's own rows, drawn by a view.

Read more: [The project itself, on DERPYBase](../../team/project/README.md) · added 2026-12-04

---

*Drawn from [`features.csv`](features.csv) by [`build_gallery.py`](build_gallery.py). [Back to the whole gallery](README.md).*
