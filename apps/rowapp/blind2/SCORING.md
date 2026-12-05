# Blind blends, round 2: protocol and checks (written before any build was seen)

Written on 3 December 2026 at about 19:45 UTC, and pushed before any builder started. Round 1 is in [`../baseline/RESULTS.md`](../baseline/RESULTS.md). Round 2 fixes the weaknesses round 1 admitted.

| Round 1 weakness | Round 2 fix |
|---|---|
| The checks came from our own row packs, so the packs passed by construction. | The **domain checks** below were written by a fresh agent (Claude Sonnet) from its own knowledge of each industry. It was told nothing about DERPYBase, our packs, the builds or the store's guarantees, and was told to leave provenance, history, time travel and source conflicts out. Its text is copied below unchanged. |
| The plain-prompt builders were never asked for the store's guarantees, so "they miss them" might only mean "nobody asked". | A third arm, **told**: the plain prompt plus the same four guarantees, written out in plain words, with no engine. The difference between *told* and *blend* is the engine, and nothing else. |
| The checks' author also scored the builds, by reading code. | Each target is scored by a **different model from its builders**, who did not write the checks, working from anonymous folders (X, Y, Z), and **trying each bad action in the running app** where possible. Cross-family scoring (Codex, Argon) is asked for on Habitat. |
| Two blind targets, all built by one model. | Three new targets plus a Jira blend, built by **three different Claude models** (one model per target, so the arms within a target are comparable). |

## Arms (the briefs are in [`briefs/`](briefs/), word for word)

- **plain**: "Make an app like X", 30 to 45 minutes, one offline page or a small standard-library backend, invented sample data, self-tested with Playwright.
- **told**: plain, plus the four guarantees G1 to G4 below as requirements.
- **blend**: told, plus the row engine and one example app on it from a different domain (finance close), to build on. Business rules go in rows where the engine can express them.

Every builder works in its own empty folder outside the repository and is told not to read anything else on the machine. None sees our packs, the round 1 builds, these checks, or any other arm.

| Target | Prompt | Builder model | Arms |
|---|---|---|---|
| IT service desk | "Make an app like ServiceNow (IT service management)" | Claude Sonnet 5.5 | plain, told, blend |
| Sales CRM | "Make an app like Salesforce Sales Cloud" | Claude Haiku 5.5 | plain, told, blend |
| GRC | "Make a governance, risk and compliance app like RSA Archer" | Claude Opus 5.5 | plain, told, blend |
| Work tracking | "Make an app like Jira" | Claude Opus 5.5 | blend (against the round 1 plain build, whose model wasn't recorded) |

## How each check is scored

1 if the bad action is refused or held with a reason. ½ if the app warns but lets it through, or covers only part of the rule. 0 if it isn't modelled. Each check is tried in the running app where possible, and the score says whether it was tried or read from code. A check with several parts that is fully met in one part and not another is ½. Domain checks (D1 to D6) and guarantee checks (G1 to G4) are reported **separately**, never added into one number.

Also recorded: app code size (non-blank lines, tests, sample-data generators and data rows left out; the blend's rule CSVs and engine changes counted separately and shown), features, look and feel, and the builder's time. Losses are reported.

## Guarantee checks (ours, the same for every target; this is the thesis being tested)

- **G1.** Two sources giving different values for one fact are held for a person, not resolved by whichever came last.
- **G2.** A value outside a declared list (status, category, code), including in imported or seeded data, is held or refused with a reason, not stored.
- **G3.** Every value shows where it came from (person, import or automation) and when it was learned.
- **G4.** The app can be viewed as of an earlier moment, and a value changed after sign-off or approval stays visible beside what was signed.

## Domain checks (written blind by a fresh agent; unchanged)

### IT service desk
1. A change request can't move to Implement/Scheduled until it has the required approvals for its type and risk. A normal or high-risk change needs CAB or manager approval, and an approver can't approve a change they requested.
2. An incident can't be resolved or closed without resolution notes and a resolution/close code. A resolved incident can't be closed unless it has been resolved, or the caller has confirmed it or the auto-close period has elapsed.
3. A change can't be implemented outside its approved planned start/end window, and a change without a backout plan, test plan and risk/impact assessment can't be submitted for approval.
4. An incident or request can't be moved to a state that skips the defined workflow (for example New directly to Closed, or a closed ticket back to In Progress) except by a role with reopen rights, and reopening requires a reason.
5. A priority can't be set freely: priority is derived from impact and urgency, and overriding it requires a permitted role and a justification. Pausing the SLA ("On Hold") requires a valid hold reason, such as awaiting caller, and can't be used on tickets that don't qualify.
6. A requested catalog item that needs approval (for example software license or privileged access) can't be fulfilled until the approver, such as the requester's manager or the license owner, has approved it, and a rejected request can't be fulfilled.

### Sales CRM
1. A lead can't be converted without the required fields, and converting a lead that duplicates an existing account or contact requires a merge or an explicit choice to link to it, so the duplicate isn't created silently.
2. An opportunity can't move to Closed Won without the required fields (amount, close date, primary contact or contact role, and at least one product line), and Closed Lost requires a loss reason.
3. A discount above the user's authority threshold, or a quote that falls below the minimum margin, can't be sent to the customer until the required approval chain (manager, then finance or deal desk) has approved it.
4. An approved quote can't be edited without being re-submitted for approval, and a quote can't be marked Accepted, or converted to an order, when it is expired or was rejected.
5. A user can't see or edit records outside their role, territory or sharing rules, and account or opportunity ownership can't be transferred, and records can't be deleted, except by a user with permission.
6. A duplicate account, contact or lead (same email or domain) can't be saved without a duplicate warning being resolved. An account with open opportunities can't be deleted, and a closed (won or lost) opportunity can't be edited by a non-admin.

### Governance, risk and compliance
1. A risk can't be accepted, or closed, without an assigned owner, a documented rationale and approval from someone with sufficient authority, and the risk owner can't be the sole approver of their own acceptance.
2. A control test can't be marked Passed or completed without evidence attached and a tester, and the tester can't be the control owner they are testing (segregation of duties).
3. A failed or ineffective control test must produce an issue/finding, or hold the control as ineffective, so it can't be closed as satisfactory without one.
4. An issue or finding can't be closed until its remediation action plan is complete and verified, and the person who remediated it can't be the one who verifies it. Closure requires closure evidence.
5. A policy can't be published or made effective until it has gone through the required review and approval, and a policy exception or waiver can't be approved without an owner, a business justification, a risk assessment and an expiry date, nor approved by the requester.
6. An exception can't be extended past its expiry date without re-approval, and an expired exception reverts the item to non-compliant. A control tied to an active risk or policy can't be retired or deleted while it is still mapped to them.

### Work tracking
1. An issue can't move to a status that the workflow doesn't allow from its current status. Only the defined transitions are available, and transitions can be restricted to specific roles or groups.
2. A transition can't be completed while its validators fail: for example Done requires a resolution, a required field (such as an estimate or fix version) must be filled, or a sub-task or linked blocker must be resolved first.
3. A user without the Transition Issues or Edit Issues permission in the project can't change status or fields, and the project, workflow and permission schemes can only be changed by admins.
4. A sprint can't be started without a name, start and end dates, and can't be started while another sprint on the same board is active. A sprint can't be completed without deciding what happens to its incomplete issues (move to backlog or to the next sprint).
5. A parent issue (epic/story) can't be resolved while it has unresolved sub-tasks, and an issue can't be closed if it's blocked by an open linked issue, where the workflow is configured to require this.
6. A required field (such as summary or issue type) can't be left blank on create, an issue type can't be moved to a project where its workflow or status doesn't map without status mapping, and a closed sprint's issues can't be added back to the closed sprint.
