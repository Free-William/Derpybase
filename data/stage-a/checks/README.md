# Stage-A static checks, run from outside

[`static_checks.py`](static_checks.py) runs checks 1 to 8 of the [validation request](../../../team/decision-trail/validation-request-stage-a.md) (Part 2) on the frozen inputs, r6, every bullet included. It reads the inputs, the frozen decisions and the planted-case list, and never writes. Standard library only:

```
cd data/stage-a/checks
python3 -I static_checks.py      # prints the report; add --write-report to save it as static_checks_report.md
```

Each bullet lists every exception it finds and compares them with the exceptions the request says to expect, identified from `planted_cases.csv`. Each bullet also has a known-bad control, a small in-memory change to the data that it must reject, so a check that can't fail shows up.

## The run of 2026-12-02

Written and run in a Claude Code cloud session by a fresh-context agent that hadn't written the scenario, the generator or the data. It's a Claude model like the steward, so it is outside the steward's work but not outside its model family. Full output: [`static_checks_report.md`](static_checks_report.md).

- **Digests:** all 56 entries in `SHA256SUMS` match. From r5 to r6 only `rules.csv`, `payer_precedence.csv` and `status_domains.csv` changed, as the data README says.
- **Checks 1 to 8:** every bullet but 8d passes (8d is partial; see below), and wherever the request expects planted exceptions, exactly those are found (for example OCC-028 and OCC-052 in the stays, OCC-035 for the Heronwood orphan reversal, OCC-055 for the paid claim on the first uncovered day). All 24 controls are rejected.
- **Two bullets test less than they say:**
  - 5b, the Penhallow half: Arthur Penhallow Sr. has no claim inside his August to September 2024 overlap, so only P016's overlap is really tested.
  - 8d, "r3 to r4 changed only line end dates": the per-file digests in `history/` agree with it (claim line files, one header file holding the added claim, and the reference tables the data README lists), but r3's and r4's file contents are no longer in this repository's history, so the column-level claim can't be re-checked from here.
- **One anomaly that isn't a planted case:** in `hw_claims_lines_2025Q1.csv`, line 2 of `HW-0500383` (the non-covered days of P028's 112-day nursing stay, OCC-023) carries `dx1` S72.001A, an initial-encounter code, and no `dx2`. Every other line of that stay carries S72.001D with Z96.641, the subsequent-encounter coding the r5 correction gave the nursing stays. The line pays nothing, so no paid amount changes, but a query by diagnosis would split the stay. The inputs are frozen and never edited by hand, so this is a finding for the next numbered revision.
- **Observations, not scored:** three cast given names appear inside invented provider names ("Dr. Tobias Quillon", "Juniper Physical Therapy", "Hollin Street Primary Care"). The full names, name variants and family names of the cast appear nowhere.

How the agent read the ambiguous bullets is written beside each one in the report.
