# Gearwell Monthly Close Process

**Plan:** Gearwell Integrated Care (invented Medicaid managed care plan for robots; every member, clinician, facility, and staff name is invented).
**Cadence:** Monthly, within five business days of the state drop (`staging/YYYY-MM/`).

## Cast of characters (invented robot staff)

| Principal | Robot name | Role in monthly close |
|---|---|---|
| `user:clara_gear` | Clara Gear | Close Lead (Finance Operations) — approves close sign-off, reviews all tickets unmasked |
| `user:owen_latch` | Owen Latch | Revenue Ops Analyst — second pair of eyes for rights proposals, triages capitation breaks |
| `user:cm01` | Bolt Mercer (`CM01`) | Care Manager — resolves exceptions only for members on CM01's caseload |
| `user:cm02` | Rivet Solis (`CM02`) | Care Manager — resolves exceptions only for members on CM02's caseload |
| `user:cm03` | Sprocket Vale (`CM03`) | Care Manager — resolves exceptions only for members on CM03's caseload |
| `user:cm04` | Toggle Vance (`CM04`) | Care Manager — resolves exceptions only for members on CM04's caseload |
| `user:kestrel` | Kestrel Audit | External Reconciliation Contractor — triages open tickets with member identifiers masked |
| `user:piston_admin` | Piston Root | Site Admin — holds `set_rights` only; sees zero member tickets (no admin bypass) |
| `user:rust_outsider` | Rust Stray | Unassigned staff account — sees zero tickets |
| `agent:triage_bot` | Triage Bot | AI helper — drafts triage summaries under masked-member rights; never approves |

## Monthly close steps (authoritative order in `rows/steps.csv`)

1. **Receive drop and verify `MANIFEST.csv` SHA-256 digests (`receive_manifest`)**
   - Inspect `staging/MANIFEST.csv` for the close month.
   - Verify that every listed file exists, matches its recorded byte size and SHA-256 checksum, and that the required feeds (`MCD_ROSTER` 834 and `CAP_820` 820) are present.
   - **Stop condition:** Any missing file or SHA-256 mismatch fails the close immediately at `receive_manifest` with a named failure receipt. Nothing silent.

2. **Load 834 Medicaid roster (`load_834_roster`)**
   - Read `GWIC_834_FULL_{ym}.csv` (stripping UTF-8 BOM if present) and load current care-manager assignments from `GWIC_CARE_MGMT_{ym}.csv` (falling back to deterministic caseload assignment when a member has no care-management contact in the drop).
   - Stage roster rows through the kernel gate and flag every planted feed buster:
     - **B12 (late death on active span):** `death_date` populated before or during the close month while `eligibility_end` remains open.
     - **B31 (date format shift):** non-ISO dates (`MM/DD/YYYY`, etc.) normalized only into a hold with reason, never silently coerced.
     - **B42 (stripped leading zeros / bad Medicaid ID):** Medicaid IDs shorter than 12 digits or non-numeric.
     - **Missing / unknown `rate_cell`** or **duplicate `medicaid_id`** in the same full roster file.

3. **Reconcile 820 capitation remittance against 834 roster (`reconcile_820`)**
   - Read `GWIC_820_{ym}.csv` and match each remittance against the active 834 roster on `(medicaid_id, coverage_month)`.
   - Classify every reconciliation break:
     - **Orphan 820 payment:** remittance received for a `medicaid_id` not active on the 834 roster.
     - **Missing 820 capitation:** active 834 member with zero 820 remittance for the close month.
     - **Rate-cell mismatch:** 820 `rate_cell` disagrees with the 834 roster `rate_cell`.
     - **Negative recoupment / retro adjustment:** negative `capitation_amount` or populated `adjustment_reason` / prior `coverage_month`.
     - **Invalid capitation amount:** blank, zero, or non-numeric `capitation_amount`.

4. **Hold mismatches with reasons and open exception tickets (`emit_exceptions`)**
   - Every anomaly from Steps 2 and 3 is recorded through the kernel gate:
     - Data-integrity breaks (malformed dates, invalid IDs, invalid amounts) become **kernel holds** with explicit reason codes **and** linked exception tickets.
     - Operational/financial mismatches (orphan 820, missing capitation, rate-cell mismatch, recoupments, late deaths) become **exception tickets** in the `apps/rowapp` Gearwell Close Tracker (`pack/`).
   - **Zero-vanish invariant:** `anomalies_detected == accounted_tickets + accounted_holds + step_failures` (every anomaly ID maps to a ticket, a hold with reason, or a named step failure; zero vanish).

5. **Enforce and verify `modules/rights` on tickets (`enforce_rights`)**
   - Admit Gearwell principals, groups, entitlements, row rules, and column rules from `rows/rights.csv` under strict four-eyes approval (`user:owen_latch` proposes, `user:piston_admin` approves).
   - Verify every principal against `rights.Rights` and `rights.read`:
     - Care managers (`CM01`–`CM04`) see **only** tickets for their own assigned members.
     - Contractors (`user:kestrel`) see operational tickets with `ticket.member` and `ticket.medicaid_id` **masked**.
     - Close Lead (`user:clara_gear`) sees all tickets unmasked.
     - Site Admin (`user:piston_admin`) and Outsider (`user:rust_outsider`) see **zero** tickets.
   - **Stop condition:** Any leak fails the step immediately by name.

6. **Refresh PMPM dashboard from the semantic layer (`refresh_pmpm`)**
   - Admit reconciled capitation and active member-month facts into the semantic layer (`kernel/semantic_layer.py`).
   - Run `semantic_layer.plan()` for the stitched ratio measure `pmpm = capitation_paid / member_months` overall and by `rate_cell`.
   - Compile the interactive `apps/rowapp` exception tracker (`app.html`, including the generated Close Brief document from `docs.csv`) and render the semantic-layer PMPM view (`pmpm_view.html`) with its query receipt.

7. **Monthly close sign-off (`sign_off`)**
   - Person-only step (`can_do=person`, `done_by=person`).
   - Runner stops here and writes a waiting row (`close_step:*`) to the store.
   - Close Lead (`user:clara_gear`) reviews the zero-vanish ledger, zero-leak rights audit, and semantic-layer PMPM receipt, then records sign-off via `resume()`.
