# Checks: a work tracker, like Jira

## Domain checks
1. An issue can't move to a status that the workflow doesn't allow from its current status. Only the defined transitions are available, and transitions can be restricted to specific roles or groups.
D2. A transition can't be completed while its validators fail: for example Done requires a resolution, a required field (such as an estimate or fix version) must be filled, or a sub-task or linked blocker must be resolved first.
D3. A user without the Transition Issues or Edit Issues permission in the project can't change status or fields, and the project, workflow and permission schemes can only be changed by admins.
D4. A sprint can't be started without a name, start and end dates, and can't be started while another sprint on the same board is active. A sprint can't be completed without deciding what happens to its incomplete issues (move to backlog or to the next sprint).
D5. A parent issue (epic/story) can't be resolved while it has unresolved sub-tasks, and an issue can't be closed if it's blocked by an open linked issue, where the workflow is configured to require this.
D6. A required field (such as summary or issue type) can't be left blank on create, an issue type can't be moved to a project where its workflow or status doesn't map without status mapping, and a closed sprint's issues can't be added back to the closed sprint.

## Guarantee checks

- **G1.** Two sources giving different values for one fact are held for a person, not resolved by whichever came last.
- **G2.** A value outside a declared list (status, category, code), including in imported or seeded data, is held or refused with a reason, not stored.
- **G3.** Every value shows where it came from (person, import or automation) and when it was learned.
- **G4.** The app can be viewed as of an earlier moment, and a value changed after sign-off or approval stays visible beside what was signed.

