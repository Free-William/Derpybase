# Rehearse a merge (W03)

In a disposable, trusted checkout, start a normal two-parent Git merge with the
target checked out. At the first conflict run `python tools/merge_seam.py`.
Read the proposed paths, then run the same command with `--write`. This replaces
conflict contents, including any hand edits there. Use it before manual resolution.
The index stays unmerged so you can inspect the result. Discard a failed rehearsal.

The allowlist in merge_seams.csv names the only supported conflict paths. Append
tables must keep the original header and row prefix. Identical additions coalesce,
target order comes first, and divergent keys stop the entire plan. Fork logs use
a different rule because later facts supersede earlier ones. Both histories and
their seals must validate. Independent decisions append after HEAD, retaining
HEAD's seals and rebuilding the combined seal and views. Overlapping decisions
need review. Generated bundle conflicts reuse HEAD's layout and rebuild from
working files. Even a manifest-only conflict checks both bundle layouts
and file lists. Use a full checkout. Missing tracked inputs stop the plan
and the standalone generator before either bundle is rewritten.

Inspect all outputs, run the affected suites, rebuild other dependent views
(such as the determinism ledger), stage the reviewed results and run
`python modules/process-log/gates.py finish --task "merge rehearsal" --run`.
Cleanly merged files still need review. This command gives no merge approval.
Run `python tools/test_merge_seam.py` for a disposable conflict rehearsal.
