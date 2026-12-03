# two-meanings — blind run (written before reading expected results)

## Pipeline
1. Intake. Read: 2 pasted definitions + 5-row CSV. Wrote: 2 definition rows sets, 5 customer rows (15 fact rows). Check: columns {customer,last_order,contract_end} declared; dates parse as ISO; 1 blank (Cobalt contract_end). Pass.
2. Dictionary check. Read: definitions. Wrote: DEF-SALES, DEF-SUPPORT entries. Check: each has grain, window with boundaries, anchor; owner given only as team name. Pass (owner person held).
3. Blank handling. Read: Cobalt contract_end blank. Wrote: blank meaning = "no recorded contract, does not qualify" (declared by your sample for Support). Check: blank has one declared meaning -> NOT held.
4. Compute measures. Read: customer rows + definitions. Wrote: 10 membership rows (5 customers x 2 measures), status worked-out/proposed. Check: python recompute matches hand count. Pass.
5. Diff. Wrote: per-customer reason rows. Check: |Sales|=3, |Support|=3, both=2, Sales-only=1, Support-only=1, neither=1; sums to 5. Pass.
6. Decision card draft. Proposed. No crosswalk published (not approved).

## Store
### Dictionary
DEF-SALES | caption | "active customer" | pasted | typed | approved
DEF-SALES | owner | Sales (named person: HELD, not given)
DEF-SALES | grain | customer
DEF-SALES | window | 2026-04-01 to 2026-06-30, both days included
DEF-SALES | anchor | order date (last_order)
DEF-SALES | rule | at least one order in window
DEF-SUPPORT | caption | "active customer" | pasted | typed | approved
DEF-SUPPORT | owner | Support (named person: HELD)
DEF-SUPPORT | grain | customer
DEF-SUPPORT | window | point-in-time at report date 2026-06-30; qualifies if contract_end is after 2026-06-30 (contract_end exactly on 2026-06-30: HELD as ambiguous wording "hasn't ended by"; no customer hits it)
DEF-SUPPORT | anchor | contract_end vs report date
DEF-SUPPORT | blank contract_end | no recorded contract, does not qualify (declared)
M-SALES-ACTIVE | uses | DEF-SALES ; M-SUPPORT-ACTIVE | uses | DEF-SUPPORT  (kept separate: same caption, incompatible meaning)

### Customer facts (source: pasted CSV, typed, approved)
Aster Bakery | last_order 2026-06-12 | contract_end 2026-12-31
Birch & Co | last_order 2026-02-03 | contract_end 2027-01-31
Cobalt Studio | last_order 2026-05-20 | contract_end (blank)
Dune Outfitters | last_order 2025-11-01 | contract_end 2026-03-31
Elm Street Florist | last_order 2026-04-15 | contract_end 2026-09-30

### Membership (worked out, proposed)
customer | Sales active | Support active | why
Aster Bakery | yes | yes | ordered 12 Jun; contract to 31 Dec
Birch & Co | NO | yes | last order 3 Feb, before 1 Apr window; contract runs to 31 Jan 2027
Cobalt Studio | yes | NO | ordered 20 May; blank contract_end = no recorded contract
Dune Outfitters | no | no | last order Nov 2025; contract ended 31 Mar 2026
Elm Street Florist | yes | yes | ordered 15 Apr; contract to 30 Sep

## Counts
Sales active = 3 (Aster, Cobalt, Elm). Support active = 3 (Aster, Birch, Elm).
Same number, different customers: differ on 2 (Birch: Support only; Cobalt: Sales only). Both: 2. Neither: 1 (Dune).
Held: 2 owner names; 1 boundary wording (contract ending on report date) which affects no row.

## Note on last_order
The Sales rule is "placed an order in the window", but the data holds only the LAST order. This works here because no last_order is after 30 June; if one were, an earlier in-window order couldn't be ruled in or out and would be held.

## Q: Why isn't Birch active for Sales?
Birch's last_order is 2026-02-03; DEF-SALES needs an order between 2026-04-01 and 2026-06-30. Birch has a contract to 2027-01-31, which is why Support counts them.

## Decision card (draft, proposed)
Two measures share the caption "active customer". Both give 3 on 30 Jun 2026, but they disagree on Birch & Co and Cobalt Studio.
Options for owners (Sales, Support): (a) agree one definition; (b) rename, e.g. "ordering customers (Q2)" and "contracted customers"; (c) keep both, labelled. Until agreed, no merged count and no crosswalk is published.
Questions on the card: does a customer with no contract but recent orders count (Cobalt)? Does a contracted customer who hasn't ordered count (Birch)?

## One-page explainer (typical rung)
"Active customers: why Sales and Support both say 3 and mean different people." Definitions side by side (window, anchor, blank rule), membership table above, the two differing customers with reasons, the decision card. Matching totals hide the disagreement; the totals agreeing is a coincidence.

## Rung built
Typical (floor + one-page explainer). Glossary skeleton = the dictionary above, with owner/approval columns, so partly stretch.
Guesses: owners as team names; "hasn't ended by" read as contract_end strictly after report date.

## Questions for you
1. Who owns each definition by name?
2. If a contract ends on the report date itself, is it still active?
3. Would renaming one measure be acceptable, or do both teams need the word "active"?

## Comparison
1. Sales count 3 (Aster, Cobalt, Elm): MATCH.
2. Support count 3 (Aster, Birch, Elm); Cobalt's blank not held because meaning is declared: MATCH (my pipeline step 3 says exactly this).
   Recomputed the counterfactual: if blank meant "no end date", Support = Aster, Birch, Cobalt, Elm = 4. The doc's "would make Support 4" is correct.
3. Same number hides different customers (Birch Support-only, Cobalt Sales-only): MATCH.
Refusal (no collapse, no crosswalk before approval): held; my decision card publishes no merged count or crosswalk.

Honesty: this sample is small and unambiguous; matching was easy and expected. Not a strong discriminator.

Correctness checks:
- All three expected results are correct (python check in run).
- "Aster, Cobalt and Elm ordered on or after 1 April" omits the 30 June upper bound; harmless here (no order after 30 June) but slightly looser than the definition. Optional fix: "ordered between 1 April and 30 June".
- Sample store R1-R14 consistent with the data. "The check" answer (Aster/Cobalt/Elm; Aster/Birch/Elm; D-1 open) is correct.
- Unflagged subtleties (not bugs, possible additions): (a) the data holds only last_order, while Sales counts any order in window; that is sufficient only because no last_order falls after the report date. (b) "hasn't ended by the report date" is ambiguous for contract_end = 2026-06-30; no row hits it, and the doc's "running past 30 June" picks the strict reading. (c) Owners are given only as team names.
- Nothing in the prompt led me astray.
