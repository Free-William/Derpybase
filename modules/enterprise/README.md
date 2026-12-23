# Gearwell monthly close

[Process](PROCESS.md) · [Steps](rows/steps.csv) · [Access](rows/access.csv) · [Measures](rows/measures.csv)

The input is the invented robot plan from [Gearwell](../../data/examples/gearwell/README.md). Use its default 400-member build. Run from the repository root with the build output directory in place of GW.

```sh
python3 modules/enterprise/test_close.py
python3 modules/enterprise/check_sample.py GW
python3 modules/enterprise/close.py GW 2024-06 user:relay OUT
```

Open OUT/2024-06/user-relay/app.html for the service desk and PMPM. The sibling close.json records the waiting row and counts by hold reason. Run again with the same paths and --sign DIGEST after reviewing the evidence. The local operator can inspect run(Path("GW"), "2024-06") in close.py for the complete holds, tickets and source lines. Keep this state private. Distribute only the intended principal's output folder.

## What runs

The runner verifies all listed bytes for one delivery, reads the 834 and 820 from those verified bytes and checks that matched rows, tickets and holds account for both feeds. Each ticket carries the original line numbers in operator state. The separate answer-key ledger contributes one audit hold per planted entry for that month or without a date. These are reported examples, not independent detection of all clinical busters. The last runout folder cannot start a new close.

The kernel plans a ratio over one fact per accepted pair. Its numerator is current matched capitation in USD. Its denominator is matched member months. A separate decimal calculation checks both totals and the half-even rounded ratio. An empty match has no PMPM. This is an operational subset. Retro adjustments, rate pricing and claim spending are outside this metric.

The tracker uses apps/rowapp's service-desk pack. The requester field carries the permitted member value. modules/rights evaluates ticket ownership and columns before any rows enter the app. Cog and Bolt split the fictional caseload by member ID byte sum parity. Relay is a contractor with all tickets and fully masked member IDs. Sam has no tickets. The aggregate is shared across the four demo views. These static exports assume a trusted operator choosing a recipient. They provide no login or production identity verification.

## Handoffs and limits

Change only refresh.done_by to person to wait before refreshing. Pass the waiting digest as decisions={"refresh": digest} to run. The same calculation checks the handoff, so both paths produce identical results. Sign remains a person step. The digest ties the acknowledgment to the replayed inputs and output, without authenticating a signer. All stores are disposable and the proposed workflow confers no real-world approval.

The process, assignments, review policy and metric are invented. The files, SHA-256 checks, semantic plans, rights decisions and generated RowApp store are real. No authoring parity claim.
