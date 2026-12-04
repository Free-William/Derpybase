# How DERPYBase works, in pieces

DERPYBase Studio's Build tab got snap pieces in [PR 52](../semantic-layer/ux/snap/README.md): a piece's teeth are read from the model, so a piece that won't fit is refused for the same reason the store would refuse it, and the fix is a button. The same pieces now reach the start and middle of the road, and they explain how DERPYBase works inside.

- **[`explain.html`](../semantic-layer/ux/explain.html)** is a new page with four boards, built from one run of the reference kernel on the stage-A inputs: tall rows and wide tables, star or one big table, the gate, and the two clocks.
- **[`pipeline.html`](../semantic-layer/ux/pipeline.html)** gets pieces on the **Staging** tab (columns snap onto dictionary keys by the shape of their values) and the **Curate** tab (choices snap into the gate, and their teeth are the holds they release).

All of it runs on one small kit, [`snap/kit.js`](../semantic-layer/ux/snap/kit.js). It loads Studio's own `snap.css` and draws the same tooth, so there's one piece language across the product rather than a copy per page. A test checks that the kit's tooth is the same path as the Build tab's.

## Tall rows and wide tables are the same facts

![Pivot and unpivot as snap pieces: the as-of comes out and Paid total needs two values in one cell; the fix puts it back; one row per member is refused; the board rebuilds itself](images/explain-reshape.gif)

One member's claims, as the store keeps them (one tall row per fact) and as people usually read them (one wide row per something). Snapping a column in is a pivot. Taking it out is an unpivot. **Turn it sideways** transposes the table, flying each cell to its new place, and hovering a wide cell lights the tall row it came from.

Words differ between tools, so the page says which is which. Here, pivot is tall to wide, which is Power Query's Pivot Column; Tableau's Pivot is this page's unpivot. A column's tabs say what its value really changes with, **measured over every claim version in the store**, not declared. Birth date changes per member, service date per claim, and paid total per version, because claims get re-sent. One row per claim has no Version socket, so Paid total won't fit, unless you snap in an **as of** date. As of picks, for each claim, the version DERPYBase believed on that day, by following the store's own `replaces` links. As of July 2024, the member's only claim shows its third version. By April 2025 it has three claims, and one of them was re-sent with $0.00 paid.

The check that matters: for every grain, every as-of and every column, a column the board lets you snap never needs two values in one cell. A deliberately wrong tooth is caught.

## Star or one big table: what a join repeats

![Star or one big table: joining raw lines is refused; rolled up, both shapes agree on the total; with lines as the fact, one big table shows the copied totals](images/explain-shape.gif)

The same claim the [tower](../semantic-layer/ux/tall_table.html) follows: three versions, two lines each. Member and payer join many-to-one, so star and one big table have the same rows, and the paid totals agree. The board computes the total two ways (each version's own row, and every row one big table drew) and shows both. Joining raw lines is refused, because it would copy each version's paid total onto both lines. **Roll lines up first** joins a line count and summed line paid instead, and each version's summed lines equal its paid total. **Make lines the fact** is allowed, but one big table then shows the copied totals in red and says not to sum them at that grain.

## The gate: four checks, and a hold when one fails

A staged value's sockets are the checks it passed in the real kernel run: it parses, it's in its domain, a blank has a declared meaning, the sources agree. The board starts where the kernel left it: the 10 holds and 3 intake holds sit in Held, each with its missing check marked in red. Dragging one into the store is refused with the kernel's code and reason. The fix is the decision that would release it, the same choices the Curate tab re-runs. Take the decision out and its values walk back to the holds. A test checks that each decision releases the same holds the Curate tab's gate releases. That gate is itself checked against nine real kernel runs.

## The two clocks

Snap in a cutoff, or drag the red cutoff line along the months, and the chart shows claim versions per service month as known on that date. The counts are the kernel's own, from `believed()`. The rows don't change; only the learned-at clock moves, and recent months fill in later.

## Staging and Curate

On **Staging**, a column's tabs are the shapes its values come in, counted over every row of the file: YYYY-MM-DD, MM/DD/YYYY, $ amounts, numbers, other text. A key takes the shapes its type admits. East Calder's dates fit only while **D-PIPE-01**, its declared format, is snapped in. Take it out and the date and money columns turn red. Those are exactly the columns the page gate's type check refuses, which is why undoing D-PIPE-01 on Curate refuses the whole unit. A column with no dictionary key is refused too: it stays in intake.

On **Curate**, the choices are pieces whose tabs are the kinds of hold they release, read from the page's own gate. A choice that blocks more data than it frees, such as undoing D-PIPE-01 or the strict policy, is refused with what it would break, and **snap it in anyway** is the fix. Pieces and cards are one state. ▶ Snap it together replays your choices one at a time, and the gate re-routes after each.

## Evidence

- `node semantic-layer/ux/snap/test_kit.js`: 72 checks in Chromium on both pages, with real drag and drop.
- `node semantic-layer/ux/snap/mutations_kit.js`: 32 known-bad versions, one broken rule each. Every one is caught.
- `python semantic-layer/ux/test_snap_kit.py`: the bridge's data checks plus both of the above. The existing pipeline, tall-table and architecture tests still pass.
- Three fresh reviews ran on different models: a code review, an expert walkthrough (Tableau and Power BI practitioner, and gamer), and a cold first-timer. Every in-scope finding is fixed and has a test. The list is in the [snap README](../semantic-layer/ux/snap/README.md#the-kit-on-other-pages).

This is the reference kernel, not the flagship build. Nothing on these boards computes a number a new way: they rearrange rows the kernel wrote. The samples (the member, the claim) are picked by a rule in `explain_bridge.py`, never by hand.
