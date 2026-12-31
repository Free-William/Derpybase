# Accounts and people's rights, as rows

The [rights](../rights/README.md) module answers who may see which rows and columns and do what, and it held at a million users with no leaks. A business letting many people in needs the parts around it too: who can sign in at all, who looks after the roles, who changed which right, what a change would do before anyone makes it, and what each person can ask about their own data. This pack adds those as rows on the same gate. Nothing in the kernel or the rights module changes.

Everything that decides anything starts proposed and needs a second person who holds the right capability ([`rows/approvers.csv`](rows/approvers.csv)): `set_accounts` for accounts and sign-in methods, `set_rights` for memberships and rules. The new capabilities and their nearest Tableau and Power BI equivalents are rows in the rights module's [`capabilities.csv`](../rights/rows/capabilities.csv).

## What's here

| | What it does | Refuses |
|---|---|---|
| **Sign-in** (`sign_in`) | Maps your identity provider's issuer and subject (OIDC, SAML, a passkey or a service key) to a principal. We never hold a password. | An unknown identity, a wrong issuer, a method or account still proposed, a suspended or closed account, one identity tied to two accounts. Every attempt writes a receipt. |
| **Signed-in reads** (`read_signed_in`) | Signs in, then reads through `rights.read` as that person | A refused sign-in reads nothing |
| **Account life** (`change_status`) | Moves an account along [`rows/lifecycle.csv`](rows/lifecycle.csv): invited, active, suspended, closed | Any move the table doesn't list (closed accounts don't come back); approving your own change |
| **Role admin** (`add_member`, `end_member`, `role_admin`) | Proposes a membership or its last day; the admin screen lists each group's members as approved, waiting to be added or waiting to end | A membership counts only once someone else approves it, and an ending takes effect only once approved and after its last day |
| **What if** (`what_if`) | What a person would gain or lose by joining or leaving groups: rows, columns, capabilities | Anyone without `audit_rights` or `set_rights`; groups that don't exist. It writes nothing and shows no values |
| **Rights audit** (`rights_audit`) | Every version of every rights and accounts row: who proposed it, who decided, what it replaced; then every sign-in attempt | Anyone without `audit_rights` or `set_rights` |
| **People's requests** (`ask`, `handle`, `resume_request` with the time the person acted, `due`) | See, export, correct or forget, each run as the step rows in [`rows/steps.csv`](rows/steps.csv), with deadlines from [`rows/request-kinds.csv`](rows/request-kinds.csv) | Someone asking for another person without `handle_requests`; a correction to someone else's record; the requester approving their own correction or erase |

**Forget** is the one place a value changes in place. Once someone holding `erase_data` (who didn't ask) approves, the values are overwritten in every version: the store, intake, holds and outcomes. Values a [retention row](rows/retention.csv) says must be kept stay, each with its law named in a receipt. The person's subject link is erased too, so a second request finds nothing, and the outside copies to chase are listed from [`rows/copies.csv`](rows/copies.csv). A law beats our never-overwrite rule, and the decision row says who allowed it.

## Adaptable tasks

Each request kind is a list of step rows: what the step does, who can do it (`can_do`: person, tool, agent or several), who does it now (`done_by`), the registered tool, its check and a known-bad case. One row in [`rows/handoffs.csv`](rows/handoffs.csv) hands a step from a tool to a person or back; the runner ([`steps.py`](steps.py)) refuses a handoff the step's `can_do` leaves out, stops at a person's step as a waiting row, and stops at the first failed step by name. A row can only call a tool registered in `accounts.TOOLS`, so rows choose and code doesn't import.

```sh
python modules/accounts/accounts.py                    # sign-ins and a what-if on the demo
python -m unittest modules/accounts/test_accounts.py   # 38 tests, each with the known-bad case it must refuse
python tools/mutate/run.py modules/accounts            # 21 deliberate breaks (mutants.csv), each must fail a test
python modules/accounts/hud.py --out accounts-hud.html # the game-HUD screen (see HUD-README.md)
```

The demo builds on the rights module's invented Heronwood world (eight people, one AI helper, 24 claims) and adds accounts for them, plus a robot member, m06, with an account of their own and a link to their claims.

## Open, said plainly

- **Attacked, and the holes closed.** Antigravity's break-it round (12-24) and audit (12-29) found 37 holes. All are fixed on master, each with a failing test first, and Codex and Antigravity reviewed the fixes. There are 42 deliberate breaks.
- **No real identity provider in the loop.** `sign_in` trusts the (issuer, subject) the host hands it; checking the provider's token signature is the host's job and isn't built here.
- **A screen, read-only.** [The game-HUD screen](HUD-README.md) shows role admin, what-if and the audit in two looks; proposing a change from it needs a hosted backend.
- **Retention is a demo.** The two rows in `retention.csv` are invented examples, not legal advice.
- **"Who could see it"** lists who could see each record by the rules, not who actually opened it: reads write receipts with counts, not row ids.
