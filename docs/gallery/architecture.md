# DERPYBase features: Architecture

One tall table, told several ways, and the shapes it turns into. 7 features, each with its full clip. [Back to the whole gallery](README.md#architecture).

[The tall table](#one-tall-table-the-tower) · [The hourglass](#the-whole-architecture-the-hourglass) · [Baggage tags](#the-tall-table-as-baggage-tags) · [Index cards](#the-tall-table-as-index-cards) · [Tall and wide](#tall-rows-and-wide-tables-are-the-same-facts) · [Star or one big table](#star-or-one-big-table-what-a-join-repeats) · [The core line](#the-core-line)

## One tall table: the tower

<img src="../images/tall-table-tower.gif" width="720" alt="A spreadsheet row from Bluebonnet's claims file tips on its side into tall rows, collects tags at the door and the gate, and lands in one tall table of 21,897 rows that every report reads.">

**A spreadsheet row from Bluebonnet's claims file tips on its side into tall rows, collects tags at the door and the gate, and lands in one tall table of 21,897 rows that every report reads.**

Every fact, definition, rule, link and decision is a row in one tall table, saying where it came from, when it was true, when it was learned and whether it's approved. One real row is followed through one run of the reference kernel, and every count comes from that run.

Built with: An explainer page, drawn from a kernel run.

Read more: [The whole architecture in one picture: the hourglass](../17-the-whole-architecture.md) · added 2026-12-02

## The whole architecture: the hourglass

<img src="../images/architecture-hourglass.gif" width="720" alt="Messy files arrive, go through one funnel, burst into single facts, pass one gate, land in one store, and fan out into fast copies and team views.">

**Messy files arrive, go through one funnel, burst into single facts, pass one gate, land in one store, and fan out into fast copies and team views.**

Narrow where it must agree, wide where it can vary. Many formats come in, one gate checks every fact and holds odd ones for a person, one store keeps the single source of truth, and copies shaped for speed are rebuilt from it.

Built with: An explainer page, drawn from a kernel run.

Read more: [The whole architecture in one picture: the hourglass](../17-the-whole-architecture.md) · added 2026-12-02

## The tall table as baggage tags

<img src="../images/tall-table-bags.gif" width="720" alt="One packed file row is unpacked into a bag per fact, checked at security, ridden on one carousel of 21,897 bags, and read by reports through their tags.">

**One packed file row is unpacked into a bag per fact, checked at security, ridden on one carousel of 21,897 bags, and read by reports through their tags.**

The same story as the tower, told with a metaphor most people have lived: each fact gets tags in the dictionary's words, its batch, its approval and dates, and every report reads the tags without opening a bag.

Built with: An explainer page, drawn from a kernel run.

Read more: [The whole architecture in one picture: the hourglass](../17-the-whole-architecture.md) · added 2026-12-02

## The tall table as index cards

<img src="../images/tall-table-cards.gif" width="720" alt="A ledger line is copied onto a card per fact, stamped at the desk, filed in one long drawer of 21,897 cards, and laid out four ways.">

**A ledger line is copied onto a card per fact, stamped at the desk, filed in one long drawer of 21,897 cards, and laid out four ways.**

A telling for people who think in paper: one card per fact with who, what and value, and a footer saying where and when it came from. A table, a timeline, one pile per word and a trail home are all layouts of the same cards.

Built with: An explainer page, drawn from a kernel run.

Read more: [The whole architecture in one picture: the hourglass](../17-the-whole-architecture.md) · added 2026-12-02

## Tall rows and wide tables are the same facts

<img src="../images/explain-reshape.gif" width="720" alt="Pivot and unpivot as snap pieces: taking out the as-of gives Paid total two values in one cell, the fix puts it back, and one row per member is refused.">

**Pivot and unpivot as snap pieces: taking out the as-of gives Paid total two values in one cell, the fix puts it back, and one row per member is refused.**

Snapping a column in is a pivot and taking it out is an unpivot. A column's tabs say what its value really changes with, measured over every claim version in the store, so a column the board lets you snap never needs two values in one cell.

Built with: Snap boards.

Read more: [How DERPYBase works, in pieces: Tall rows and wide tables are the same facts](../28-how-it-works-in-pieces.md#tall-rows-and-wide-tables-are-the-same-facts) · added 2026-12-03

## Star or one big table: what a join repeats

<img src="../images/explain-shape.gif" width="720" alt="Joining raw claim lines is refused; rolled up, star and one big table agree on the total; with lines as the fact, one big table shows the copied totals in red.">

**Joining raw claim lines is refused; rolled up, star and one big table agree on the total; with lines as the fact, one big table shows the copied totals in red.**

The board computes the total two ways, each version's own row and every row one big table drew, and shows both. A join that would copy a version's paid total onto each of its lines is refused, with the roll-up as the fix.

Built with: Snap boards.

Read more: [How DERPYBase works, in pieces: Star or one big table: what a join repeats](../28-how-it-works-in-pieces.md#star-or-one-big-table-what-a-join-repeats) · added 2026-12-03

## The core line

> **In review, [PR 62](https://github.com/Free-William/Derpybase/pull/62).** Not on `master` yet: the clip comes from the pull request's branch.

<img src="../images/core-line.gif" width="720" alt="The map builds up: the core in the middle, packs on the left, adapters on the right, Studio as the workbench over all of it, then the red arrows that point the wrong way today, and the known crossings, each with its fix.">

**The map builds up: the core in the middle, packs on the left, adapters on the right, Studio as the workbench over all of it, then the red arrows that point the wrong way today, and the known crossings, each with its fix.**

What needs only the rows and the spec is core; what reaches an outside tool, account or heavy runtime is an adapter; packs are rows, rules and pages on the core. The map is drawn from the same rows a checker reads, and a new crossing fails the check.

Built with: The checker's own map page, drawn from its rows.

Read more: [PR 62](https://github.com/Free-William/Derpybase/pull/62) · added 2026-12-04

---

*Drawn from [`features.csv`](features.csv) by [`build_gallery.py`](build_gallery.py). [Back to the whole gallery](README.md).*
