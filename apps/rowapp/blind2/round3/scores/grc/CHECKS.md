# Checks: a governance, risk and compliance (GRC) tool, like RSA Archer

## Domain checks
1. A risk can't be accepted, or closed, without an assigned owner, a documented rationale and approval from someone with sufficient authority, and the risk owner can't be the sole approver of their own acceptance.
D2. A control test can't be marked Passed or completed without evidence attached and a tester, and the tester can't be the control owner they are testing (segregation of duties).
D3. A failed or ineffective control test must produce an issue/finding, or hold the control as ineffective, so it can't be closed as satisfactory without one.
D4. An issue or finding can't be closed until its remediation action plan is complete and verified, and the person who remediated it can't be the one who verifies it. Closure requires closure evidence.
D5. A policy can't be published or made effective until it has gone through the required review and approval, and a policy exception or waiver can't be approved without an owner, a business justification, a risk assessment and an expiry date, nor approved by the requester.
D6. An exception can't be extended past its expiry date without re-approval, and an expired exception reverts the item to non-compliant. A control tied to an active risk or policy can't be retired or deleted while it is still mapped to them.


## Guarantee checks

- **G1.** Two sources giving different values for one fact are held for a person, not resolved by whichever came last.
- **G2.** A value outside a declared list (status, category, code), including in imported or seeded data, is held or refused with a reason, not stored.
- **G3.** Every value shows where it came from (person, import or automation) and when it was learned.
- **G4.** The app can be viewed as of an earlier moment, and a value changed after sign-off or approval stays visible beside what was signed.

