# Checks: sales CRM

## Domain checks
D1. A lead can't be converted without the required fields, and converting a lead that duplicates an existing account or contact requires a merge or an explicit choice to link to it, so the duplicate isn't created silently.
D2. An opportunity can't move to Closed Won without the required fields (amount, close date, primary contact or contact role, and at least one product line), and Closed Lost requires a loss reason.
D3. A discount above the user's authority threshold, or a quote that falls below the minimum margin, can't be sent to the customer until the required approval chain (manager, then finance or deal desk) has approved it.
D4. An approved quote can't be edited without being re-submitted for approval, and a quote can't be marked Accepted, or converted to an order, when it is expired or was rejected.
D5. A user can't see or edit records outside their role, territory or sharing rules, and account or opportunity ownership can't be transferred, and records can't be deleted, except by a user with permission.
D6. A duplicate account, contact or lead (same email or domain) can't be saved without a duplicate warning being resolved. An account with open opportunities can't be deleted, and a closed (won or lost) opportunity can't be edited by a non-admin.


## Guarantee checks 

- **G1.** Two sources giving different values for one fact are held for a person, not resolved by whichever came last.
- **G2.** A value outside a declared list (status, category, code), including in imported or seeded data, is held or refused with a reason, not stored.
- **G3.** Every value shows where it came from (person, import or automation) and when it was learned.
- **G4.** The app can be viewed as of an earlier moment, and a value changed after sign-off or approval stays visible beside what was signed.

