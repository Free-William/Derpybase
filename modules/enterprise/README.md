# The Enterprise proof ledger

The [Enterprise page](../../pages/enterprise.md) makes claims about scale, the Tableau and Power BI head-to-head, rights at a million users and the new accounts pack. Each claim is a row in [`rows/claims.csv`](rows/claims.csv): its result, the reference it had to match, the machine it ran on, the evidence, and the latest ruling (stands, softened, on hold, withdrawn or not yet run) with why and what happens next. [`rows/stages.csv`](rows/stages.csv) lists the pipeline stages Enterprise covers, from process documents to adaptable tasks, and for each one whether people can try a what-if, fail safely and test against reality.

`build.py` draws both tables into the page and refuses rows that break the rules: a claim can't stand or be softened without a reference, a machine and evidence; one that doesn't stand must name its next step; every part a stage names must be a part on the site.

```sh
python modules/enterprise/build.py            # redraw the tables in pages/enterprise.md
python modules/enterprise/build.py --check    # fail if a row breaks a rule or the page is stale
python -m unittest modules/enterprise/test_build.py
```

When a rerun lands or an audit rules on a number, change the claim's row, not the page.

## The Gearwell monthly close

The whole pipeline on one invented health plan, from a [process doc](PROCESS.md) to a tracker app made of rows, with rights. The input is [Gearwell](../../data/examples/gearwell/README.md)'s default 400-member build. Run from the repository root with the build's output folder in place of GW:

```sh
python -m unittest modules/enterprise/test_close.py
python modules/enterprise/check_sample.py GW
python modules/enterprise/close.py GW 2024-06 user:relay OUT          # stops at sign-off with a digest
python modules/enterprise/close.py GW 2024-06 user:relay OUT --sign DIGEST \
    --accounts ACCOUNTS.db --issuer ISSUER --subject SUBJECT   # who signs comes from your sign-in
```

**What runs.** The steps are rows ([`rows/close-steps.csv`](rows/close-steps.csv)): receive, roster, reconcile, refresh and sign.
- **Receive** checks every listed byte of one delivery against the manifest.
- **Roster** reads the 834, and **reconcile** pairs the 820 with it. Matched rows, tickets and holds must account for every line of both feeds, or the run fails at that step. A row with an unreadable date is held, not fatal. A current-month hold prevents automatic clearance, including an 834 termination or an 820 void, adjustment or late payment for this coverage month. Unreadable or inverted eligibility dates also prevent clearance. If the member has an active roster row or a valid current payment, the ticket lists the held lines. If every row is held, the holds alone account for that member.
- **Refresh** asks the kernel's semantic layer for matched capitation, member months and PMPM, in total and by rate cell. Each answer is checked again in decimal, half-even rounded, and the cells must add back to the total.
- **Sign** takes the digest and the sign-in of the person deciding it: their identity provider's issuer and subject, checked by [accounts](../accounts/README.md) sign-in against the accounts store. A refused sign-in stops the run, and the command line never takes a principal's name on its word. Like `sign_in`, it trusts the issuer and subject it is handed. Checking the identity provider's token is the host's job, so run the command only where the host has done that, such as a runner behind the provider's sign-in. That check is an integration requirement and isn't built here (Will, 12-27: identity through the customer's IdP). The signed-in principal must hold `sign_close` from [`rows/signers.csv`](rows/signers.csv), and each decision is kept with its digest, who made it and their sign-in receipt, in close.json too. A step handed to a person works the same way, and the sign-off covers those earlier decisions too.
- The tickets go into [apps/rowapp](../../apps/rowapp/README.md)'s service-desk pack. [Rights](../rights/README.md) decides which tickets each principal sees and how the member column is treated before any row enters the app: care managers see their own caseload, a contractor sees every ticket with member ids masked, and the admin sees none.
- The answer key's planted busters are reported as separate audit holds; they never feed the calculation.

**Handoffs.** One row in [`rows/close-handoffs.csv`](rows/close-handoffs.csv) moves a step between a tool and a person, such as refresh to a person who wants to look first. A person's step waits with a digest of the exact replayed state, and the decision must name that digest. A changed input means a new digest, so it goes back for review. Sign-off is a person's step, and handing it to a tool is refused. The accounts pack uses the same idea for an erase: the approver signs the digest of the exact list to erase.

**Credit.** Codex (BEAST) and Antigravity (DERPY) built this blind, as PR 1038 and PR 1031. The core here is Codex's: the replayed run, the digest-signed steps, the access and measure rows, and the tests. The rate-cell PMPM is Antigravity's. Antigravity's Close Brief, its waiting rows stored in the kernel and its conformed rate-cell dimension are saved as fork options (decision `fork:enterprise-close` in [modules/forks](../forks/README.md)).

| Part | Real or invented |
|---|---|
| File checks, the 834/820 accounting, semantic-layer plans, rights decisions, the generated row-app store | Real code, run on invented data |
| Gearwell, its robot members, ids, rates and staff; the close process and who does which step | Invented |
| Sign-in for the tracker pages | Not here: the pages are static exports for a chosen principal. Signing in is the [accounts](../accounts/README.md) pack's job |
