# Checks: an IT service desk, like ServiceNow ITSM

## Domain checks
1. A change request can't move to Implement/Scheduled until it has the required approvals for its type and risk. A normal or high-risk change needs CAB or manager approval, and an approver can't approve a change they requested.
D2. An incident can't be resolved or closed without resolution notes and a resolution/close code. A resolved incident can't be closed unless it has been resolved, or the caller has confirmed it or the auto-close period has elapsed.
D3. A change can't be implemented outside its approved planned start/end window, and a change without a backout plan, test plan and risk/impact assessment can't be submitted for approval.
D4. An incident or request can't be moved to a state that skips the defined workflow (for example New directly to Closed, or a closed ticket back to In Progress) except by a role with reopen rights, and reopening requires a reason.
D5. A priority can't be set freely: priority is derived from impact and urgency, and overriding it requires a permitted role and a justification. Pausing the SLA ("On Hold") requires a valid hold reason, such as awaiting caller, and can't be used on tickets that don't qualify.
D6. A requested catalog item that needs approval (for example software license or privileged access) can't be fulfilled until the approver, such as the requester's manager or the license owner, has approved it, and a rejected request can't be fulfilled.


## Guarantee checks

- **G1.** Two sources giving different values for one fact are held for a person, not resolved by whichever came last.
- **G2.** A value outside a declared list (status, category, code), including in imported or seeded data, is held or refused with a reason, not stored.
- **G3.** Every value shows where it came from (person, import or automation) and when it was learned.
- **G4.** The app can be viewed as of an earlier moment, and a value changed after sign-off or approval stays visible beside what was signed.

