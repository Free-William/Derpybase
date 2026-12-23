# The Enterprise proof ledger

The [Enterprise page](../../pages/enterprise.md) makes claims about scale, the Tableau and Power BI head-to-head, rights at a million users and the new accounts pack. Each claim is a row in [`rows/claims.csv`](rows/claims.csv): its result, the reference it had to match, the machine it ran on, the evidence, and the latest ruling (stands, softened, on hold, withdrawn or not yet run) with why and what happens next. [`rows/stages.csv`](rows/stages.csv) lists the pipeline stages Enterprise covers, from process documents to adaptable tasks, and for each one whether people can try a what-if, fail safely and test against reality.

`build.py` draws both tables into the page and refuses rows that break the rules: a claim can't stand or be softened without a reference, a machine and evidence; one that doesn't stand must name its next step; every part a stage names must be a part on the site.

```sh
python modules/enterprise/build.py            # redraw the tables in pages/enterprise.md
python modules/enterprise/build.py --check    # fail if a row breaks a rule or the page is stale
python -m unittest modules/enterprise/test_build.py
```

When a rerun lands or an audit rules on a number, change the claim's row, not the page.
