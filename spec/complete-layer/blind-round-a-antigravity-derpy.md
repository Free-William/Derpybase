# Blind Attack Plan — `complete-layer-A` (`antigravity-derpy`)

> **Status (synthesis, 2026-12-22):** all four confirmed breaks are fixed on `claude/complete-semantic-layer` and recorded as built rows CL16 to CL19 (renumbered from CL11 to CL14, which were taken). The held attacks stay in `t30_blind_round_a_mart_stitch_trace_breaks` as controls.

- **Timestamp (UTC):** 2026-12-22T19:13:00Z
- **Author:** `antigravity on derpy`
- **Target branch:** `claude/complete-semantic-layer` (PR 950)
- **Blind inputs read (strictly limited to allowed set):**
  - `spec/complete-layer/CHALLENGE.md`
  - `spec/complete-layer/README.md`
  - `docs/05-glossary.md` (complete-layer terms span)
  - `spec/candidate-semantic-layer.md` (sections 18 and 19)
- **Unread before seal:** `kernel/test_semantic_layer.py` (including t25–t29), `kernel/semantic_layer.py`, `spec/complete-layer/rows/*`.

---

## Attack 1 (CL1 / §19.5): Data Mart Field Boundary Bypass via `key_set`, `filters`, `via()`, or `anyattr()`

- **Claim attacked:** "At Q1c a question asked in a mart is refused if it reads a field the mart doesn't publish (never widened to the whole layer)."
- **Question expected to break the layer:** Inside a data mart that publishes only a subset of fields (e.g., `paid_amount` and `plan`), ask for `paid_amount` by `plan` while passing an **unpublished** attribute in:
  1. `filters`
  2. `key_set` equality / `has` / `lacks` / `held` / `origin` / `approval` atom
  3. `key_set` `via(step/.../unpublished_attr)` path (either an intermediate link attr or leaf attr)
  4. `key_set` `anyattr(...)` wildcard
- **Expected failure mode (known-bad):** Q1c checks only `measures` and `dimensions`, letting a caller inside a mart filter by and infer values of unpublished attributes (widening outside the mart's published field set).

## Attack 2 (CL1 / §19.5 / §18.4): Data Mart Surface Containment & Fallback to `surface:tall`

- **Claim attacked:** "the surfaces it may answer from (`mart_surfaces`, listing `surface:tall` only if the tall store may answer)... At Q7 only the mart's own surfaces are eligible."
- **Question expected to break the layer:** Define a mart whose `mart_surfaces` lists ONLY a star or wide surface (explicitly omitting `surface:tall`). Make that surface ineligible (e.g., stale after a new admission, unwitnessed, or blocked by a key set on a rollup), then ask a question in the mart.
- **Expected failure mode (known-bad):** Q7 silently falls back to `surface:tall` (S0) despite `surface:tall` not being in `mart_surfaces`, or routes to the ineligible surface.

## Attack 3 (CL1 + CL3 / §18.14 / §19.5): Chasm-Trap / Stitched-Ratio + Mart Scope & Key-Set Disagreement

- **Claim attacked:** "a star, a data mart and a key set work together on one question, and match the tall store" AND "Two facts that share a dimension are each answered at their own grain, on their own surface, then stitched on the shared dimension (spec 18.14)."
- **Question expected to break the layer:** Ask a stitched ratio / two-fact chasm-trap question (numerator on `claim`, denominator on `member` / `member_month`, grouped by conformed dimension `plan`) with:
  1. a caller `key_set` on one kind (e.g., members who saw a cardiologist), and/or
  2. a data mart carrying `mart_scope` and restricted `mart_surfaces`.
- **Expected failure mode (known-bad):** One stitched leg drops or fails to translate the `key_set` or `mart_scope` (causing numerator/denominator cohort mismatch vs S0), or routes a leg outside `mart_surfaces`, or fails to stitch when star + mart + key set are combined.

## Attack 4 (CL4 + CL7 / §18.2 / §18.3 / §19.6): Explorable Middle (Intake Reads) Audience & Deny-by-Default Bypass

- **Claim attacked:** "Analysts read the raw middle without waiting on a load, labelled exploration and behind the audience check" and "A result without a receipt isn't served" and deny-by-default.
- **Question expected to break the layer:** Stage raw intake rows containing (a) a column mapped to a `restricted` dictionary attribute, and (b) an unmapped/unapproved column with no approved audience level. Query the raw middle as a lower audience (`public` / `external` / `standard`).
- **Expected failure mode (known-bad):** Exploration exposes restricted or unapproved raw intake columns to a lower audience (violating deny-by-default), omits the `exploration` label, or returns rows without a query receipt.

## Attack 5 (CL0 + CL5 + CL6 / §18.7 / §19.6): Self-Explanation (`trace()`, `object_page()`, `field_page()`) Audience Leak & Lineage Gaps

- **Claim attacked:** "A layer only counts as complete if it can explain every answer, every object and every row's origin... `trace(entity, attr)` walks any value back to every stored version, its origin and approval, its batch, the delivery row it arrived on, the admission receipt, open holds and links."
- **Question expected to break the layer:**
  1. Call `trace(entity, attr)` on a `restricted` attribute (or an entity whose delivery row / open holds / links contain restricted attributes) as a lower audience — testing whether `trace()` enforces audience checks at all (or leaks full raw delivery rows, held values, and restricted links).
  2. Call `object_page()` / `field_page()` as a lower audience on a restricted field, a surface covering restricted attributes, or a mart with unpublished scope attributes — checking for restricted value/caveat/scope leakage.
  3. Call `trace(entity, attr)` on a held-only value (never admitted) or multi-version superseded value to verify whether delivery row, admission receipt, and open holds are faithfully returned.

## Attack 6 (CL2 / §19.1–§19.4): Fan-Trap Key Set (`via()` / `not` / `lacks`) vs Knowledge Cutoff, Restricted Hops, and Star Type-2 Anchor

- **Claim attacked:** "`via(step/step/attr) = v`... Every attribute on the path passes the audience check before anything runs. The graph surface answers the walk when it may serve (18.13), else the tall store; equality atoms likewise use the inverted index... `not` and `lacks` are exact where absence is a missing row... the same key set gives the same rows on S0 to S3 and the star."
- **Question expected to break the layer:**
  1. Run a multi-hop `via(step1/step2/attr)` and `not via(...)` key set where an intermediate hop attribute is `restricted`, or where matching links/values were admitted after `known_as_of` or are held/proposed, with graph & inverted-index surfaces built and active.
  2. Run a star (`star_anchor`) + key-set query where a Type 2 dimension attribute changed over valid time, comparing star + key-set against S0.
- **Expected failure mode (known-bad):** Restricted intermediate hop leaks through `via()` or graph surface; graph/inverted-index serves post-cutoff or proposed rows; `not via(...)` miscomputes universe; or star + key_set drifts from S0.
