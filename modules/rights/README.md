# Rights: row and column security and capabilities, as rows

Tableau and Power BI both answer "who may see which rows, which columns, and do what" behind the scenes: user filters, entitlement tables and data policies in Tableau; roles, dynamic RLS and object-level security in Power BI; permission capabilities and workspace roles in both. This module does the same job as rows that come through the kernel's gate, enforced by one small evaluator, and carried out to both tools. It's a pack: nothing in the kernel changes.

**What we checked them against:** 30 rows in [`rows/parity.csv`](rows/parity.csv), each with the vendor's own documentation as its source, what they do, where it stops, what we do, and the test that proves ours. Today: 9 meet, 16 go beyond, 5 are open (said plainly below).

## Where ours goes past both tools

| | Tableau / Power BI | Here |
|---|---|---|
| Admins and authors | Power BI RLS and OLS "don't apply to workspace Admin, Member, or Contributor roles"; Tableau admins and owners hold every capability | No bypass. The site admin approves rights changes and sees no claims at all (S09, S20) |
| AI agents | Service principals can't be in Power BI RLS roles | Agents are principals like people. An agent acting for a person gets the intersection: rows both may see, each column at the stricter treatment (S10) |
| Deny | Power BI roles add up; no deny | Allow and deny rules, deny wins, with a named exception (`unless`): staff members' claims are seen only by the privacy office (S07) |
| Columns | Visible or gone (OLS); Tableau has none in the model | show, mask, aggregate_only, hide per user, group or everyone; user beats group beats everyone, and deny wins among groups; a rule naming the column beats a `*` rule, and a `*` rule can tighten it but never relax it (S14, S16) |
| Small numbers | Shown | Cells under `min_cell` suppressed, plus a complementary cell so the total can't give one away (S17) |
| Changes | One admin clicks save | Every rights row starts proposed. Proposed allows grant nothing; proposed denies already deny. Approval is four-eyes: someone with `set_rights` who didn't propose it (S22, S23) |
| Expiry | Access lasts until removed | Entitlements and memberships carry valid dates: Bob's November cover for North ends by itself (S24) |
| Audit | Logs say who opened what | Two clocks: "who could see claim c07 on 3 November, and by which rule?" is a query. Every read writes a receipt with the rules applied (S25) |
| Testing | Test as role uses your own UPN for dynamic rules | `view_as()` uses each real identity, for someone who may audit or set rights, with a receipt; `explain()` names the rule behind every row; `who_can_see()` answers the reverse (S12, S13) |
| Bad input | A typo in a role applies as written | The gate holds unknown operators, effects and codes; a held row never grants; a Power BI rule we can't translate denies until a person translates it (S27, S28) |

## The rows

All rights rows are ordinary store rows (`rights.*` attributes in [`rows/terms.csv`](rows/terms.csv)), admitted under a strict policy so every one starts proposed.

| Entity | Attributes | Example |
|---|---|---|
| `user:`, `grp:`, `agent:` | kind, label, login | `agent:savant` is the Ask box helper |
| `edge:` | from, kind `member_of` or `reports_to`, to | groups nest; the management tree is edges |
| `ent:` | principal, key, value (+ valid dates) | East analysts get `claim.region = East` |
| `rule:` | principal, applies_to, effect, attr, op (`all eq entitled self under held`), arg, unless | managers see claims of everyone under them |
| `col:` | principal, applies_to, attr, treatment | diagnoses hidden by default, shown to care managers |
| `grant:` | principal, object path, capability, effect | Bob can't view the PMPM workbook |
| `setting:` | setting | `default_effect=deny`, `deny_wins=yes`, `min_cell`, `four_eyes`... the evaluation order is data too |

Capability names, with their Tableau and Power BI equivalents, are rows in [`rows/capabilities.csv`](rows/capabilities.csv). The demo world ([`rows/demo-claims.csv`](rows/demo-claims.csv), [`rows/demo-rights.csv`](rows/demo-rights.csv)) is invented: 24 claims, eight people, one AI helper.

```sh
python modules/rights/rights.py                # what each principal sees in the demo
python modules/rights/rights.py kit DIR        # Desktop check kit: data, both exports, expected numbers, CHECKS.md
python -m unittest modules/rights/test_rights.py   # 25 tests (one needs DERPY_TOMCHECK)
python modules/rights/mutate.py                # 117 deliberate breaks, each must fail a test
```

## Out to the tools, and back

- **Power BI** (`write_powerbi`): an `Entitlements` table (login, key, value, effect) with groups, nesting, the management tree and exceptions already flattened, and one dynamic RLS filter that tests it with `USERPRINCIPALNAME()`, deny included. Because OLS can't vary per person inside one role, and Microsoft forbids mixing RLS and OLS across roles, there is one role per column profile and every exported person is in exactly one. Mask and aggregate-only have no native form, so they go over as hidden (stricter) and the receipt names each one. Microsoft's TOM loaded the demo's five roles (historical: the export before C86-R3); a dangling column is refused. The demo now exports four, `DERPYBase rights 1`-`4` (see the next point), not yet rerun in TOM.
- **Only people who read rows go over.** Both exports carry exactly the people `read()` would answer: the read capability and at least one column the BI tool can show (neither tool can mask, so masked columns alone don't count: C86-R3-B1). Someone who may only aggregate every column (the demo's auditor, dana) gets no role, no Entitlements rows and no Tableau pairs, because row keys and `COUNTROWS` would give away the small cells `aggregate()` suppresses. Each receipt lists them under `not_exported` (C86-R3).
- **Tableau** (`write_tableau`): the textbook entitlement pattern, exact: one row per (login, claim) a person may see, related on the key, with the data source filter `USERNAME() = [Login]`. Exact pairs carry deny and the tree, which one calculated field can't. Columns other than shown are listed per login for hiding.
- **Back from Power BI** (`import_powerbi_roles`): each role becomes a group; `[col] = "x"`, `IN {...}` and `[col] = USERPRINCIPALNAME()` become rules; `columnPermission ... none` becomes hide, whatever properties sit between them; a filter over several lines or clauses, and a whole table set to `metadataPermission: none`, are kept verbatim as a held rule that denies its members until a person translates it, like anything else it can't read.
- **The twin:** both exports are checked against the evaluator with an independent reading of what the tool-side filter does, for every person in the demo and in 12 random worlds with deny rules, nested groups and trees.

## Decisions weighed

Four forks are recorded in [modules/forks](../forks/README.md): where enforcement lives (one evaluator over rows, with graph walks inside; SQL push-down saved for big warehouses), how rules travel (exact pairs for Tableau, compact table for Power BI), what a proposed row does (fail closed both ways), and which column rule wins (most specific, then most restrictive; "always most restrictive" took diagnoses away from the care managers who need them).

## Open, said plainly

- Not yet opened in Power BI Desktop or Tableau Desktop. The kit's [checks](rows/desktop-checks.csv) RK-1 to RK-8 are for BEAST. RK-5 asks a real question: Microsoft says calculations that reference a secured column are restricted, so a role that hides `region` may break the RLS filter that reads it.
- Database-native RLS, embedded identities (JWT user attributes, `CUSTOMDATA()`), and Tableau user-filter import aren't built (S05, S06, S30).
- Studio doesn't call `read()` yet, and there is no panel for rights rows. The planner's existing audience check (public/internal/restricted) still stands beside this.
- The evaluator scans the store; fine for the demo, and SQL push-down is the saved fork for warehouse scale.
- Small-number suppression (S17) is one-dimensional: it hides cells under `min_cell` plus one complementary cell in the same table. Two cross-tabs of the same rows, or two filters that differ by a few people, can still be subtracted to recover a hidden count. Treat it as a display guard that matches what Tableau and Power BI offer, not as de-identification; a release of sensitive counts needs multi-dimensional suppression, query auditing or noise. (Outside blind read, 2026-12-26.)
- Measure sums here use Python floats; exact Decimal sums are in PR 280, which rewrites `aggregate()`.
