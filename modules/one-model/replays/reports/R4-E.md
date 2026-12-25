# R4 second review: findings not in R4-A

Setup: a copy of kernel/ and modules/ in /tmp/r4-second, run with python3 -B. Each item below starts from a fresh store.

```python
import accounts as ac; rt, k = ac.rt, ac.k
AT, ON = "2026-12-12T06:00Z", "2026-12-12"; IDP = "https://login.heronwood.example"
c = ac.demo()
def P(batch, e, attrs, by, vf=None, vt=None):
    ac.propose(c, batch, [{"entity": e, "attr": a, "value": v, "valid_from": vf, "valid_to": vt} for a, v in attrs.items()], AT, by)
def OK(e, d, by="user:carol"): ac.approve(c, e, by, d, AT)
def SI(sub, on=ON): r = ac.sign_in(c, IDP, sub, AT, on=on); return r["refused"] or r["principal"]
H = lambda i: ac.handle(c, i, "user:pat", AT, on=ON)
def yes(s, d, who="user:dana"):
    x = {"digest": s["ctx"]["erase_digest"]} if "erase_digest" in s["ctx"] else {}
    return ac.resume_request(c, s, who, approve_it=True, decision_id=d, **x)
```

## Findings (most serious first)

1. **A dated status row beats every later suspension or closure.** A status with `valid_from` and an undated change are different kernel keys, so both stay current. `Accounts` reads rows ordered by `valid_from` and the last one wins, so the dated `active` wins over the undated change.
   - Repro: Sam proposes `acct:erin` (principal user:erin), `acct.status=active` with vf `2026-01-01`, and `signin:erin` (subject `erin1`); Carol approves. Then `ac.change_status(c,"acct:erin","suspended","user:sam",AT)` and Carol approves. Repeat with `closed`.
   - Observed: both approvals succeed, and `SI("erin1")` still returns `user:erin` with and without `on`. The store holds `closed` and `active` (vf 2026-01-01), both approved.
   - Same ordering fault in correct: load `claim:x1` with `claim.member=m06` and `claim.dx=asthma` (vf 2026-01-01), then correct dx to `none` and approve. The request is `done`, but the evaluator still reads `asthma`.

2. **The approver approves whatever is on the entity at that moment (accounts rows, not only the correction in R4-A item 4).** `ac.approve` takes no digest and approves every proposed attribute of the entity. A newer proposal replaces the reviewed one.
   - Repro (takeover): Sam proposes `signin:alice2` (acct:alice, subject `alice-new`). `P("f","signin:alice2",{"acct.subject":"frank-own"},"user:frank")`. `OK("signin:alice2","s")`.
   - Observed: approved, and `SI("frank-own")` returns `user:alice`.
   - Repro (smuggled attribute): Sam proposes suspending `acct:bob`. Frank proposes `acct.principal=user:pat` on the same entity. Carol approves the suspension.
   - Observed: both rows are approved. Bob's account now names `user:pat`.

3. **One unprivileged proposal locks all approvals.** A proposed deny counts immediately, and anyone can propose one.
   - Repro: `P("dn","grant:x",{"rights.principal":"user:sam","rights.object":"rights","rights.capability":"set_rights","rights.effect":"deny"},"user:frank")`.
   - Observed: Sam, the only `set_rights` holder, can no longer approve anything under it, including `grant:x` and a membership (`Refusal: user:sam doesn't hold set_rights`). Neither module offers a reject. A direct kernel `k.reject` call clears it (observed), but that call checks nobody, so `by="nobody"` works too.
   - The same trick with a deny on `grp:privacy` / `handle_requests` stops `handle` for every data-subject request (observed refusal for user:pat).

4. **A pending change can't be withdrawn.** Re-proposing the approved value counts as "unchanged", so the mistaken proposal stays pending.
   - Repro: Sam proposes `acct:bob` `closed`, then proposes `active` to undo it. Carol approves `acct:bob`.
   - Observed: the undo returns `admitted: 0`. The approval then closes the account.

5. **A temporary suspension leaves the account without any status.** The dated-end `suspended` row replaces the undated `active` row.
   - Repro: `P("t","acct:bob",{"acct.status":"suspended"},"user:sam",vt="2026-12-13")`, then Carol approves.
   - Observed: `SI` on 2026-12-14 says `the account acct:bob is without a status`, so Bob does not come back. Without `on`, he stays "suspended" for good.

6. **Forget is undone by the next data load, and a second forget finds nothing.** Nothing records that the values were erased, and the link's value was erased too.
   - Repro: forget m06 and approve. Then `rt.load_data` `claim:c01` `claim.member=m06`, `claim.dx=hypertension` (a nightly reload). File a second forget.
   - Observed: both values are stored and approved again. The second forget gathers `{}` and waits for approval of an empty list.

7. **Validity windows hide records from see and forget.** With `on` set, expired data rows and expired links are not gathered. `erase` also skips the value of an expired link.
   - Repro: load `claim:old` (member m06, dx `OLDDX`, vt 2026-01-31). Sam proposes and Carol approves `link:m06-old` (claim.member=m99, vt 2026-01-31). Load `claim:p` (member m99, dx `PASTDX`). Forget m06 and approve.
   - Observed: `done`. `OLDDX`, `PASTDX`, `m06`, `m99` and the old link value are all still stored.

8. **Forget erases a previous holder's history.** `erase` overwrites every version of each (entity, attribute) pair, whoever that version was about.
   - Repro: `claim:c02` belongs to m02 (dx asthma). Load it again as member m06, dx `newdx`. Forget m06 and approve.
   - Observed: m02's `m02` and `asthma` history rows are `[erased]` along with m06's.

9. **A login that equals a link value hands over another person's records, and the audit doesn't show the change.** `gather_records` matches any value equal to the login. `AUDIT_PREFIXES` leaves out `user:`, and four eyes there is only `set_rights`.
   - Repro: Pat proposes `user:frank` `rights.login=m06`; `rt.approve` by Sam. Reactivate `acct:frank`, then run Frank's `see`.
   - Observed: the records include m06's claims managed by others (for example `claim:c01`, `claim:c10`). `rights_audit` for `user:frank` returns `[]`.
   - The audit gap also covers `grp:` and `agent:` rows.

10. **The role-admin screen hides a pending re-point of a membership.** The approved row wins in the snapshot, so the screen shows the old group as plainly `approved`.
    - Repro: `P("r","edge:member-alice-east-analysts",{"to":"grp:privacy"},"user:frank")`, then `ac.role_admin(c,AT,ON)`.
    - Observed: Alice is listed under `grp:east-analysts`, state `approved`, with nothing pending. `ac.approve` of that edge by Sam succeeds, and Alice's groups become `grp:privacy` and `grp:all-staff`.

11. **Not-yet-valid and expired grants also pass at the person steps** (extends R4-A item 7, which names only approve, rights.approve and rights_audit, and only ended access).
    - Repro (future): approve a `set_accounts` grant for user:erin with vf 2027-06-01. Erin approves reactivating `acct:frank`. Observed: succeeds.
    - Repro (erase): approve an `erase_data` grant for user:bob with vt 2026-01-31. Bob approves a forget. Observed: `done`, data erased.

12. **One principal can have several accounts, so suspending one doesn't stop them.**
    - Repro: with `acct:frank` suspended, Sam proposes `acct:frank2` (principal user:frank, active) and a sign-in `f2`; Carol approves both.
    - Observed: `SI("f2")` returns `user:frank`. Nothing warns the approver.

13. **A forget reports `done` while leaving records added after the review.** The digest is compared with the list frozen at review time, not with the store. A later-minute write refuses instead (R4-A item 17), so this needs a write stamped the same minute.
    - Repro: run the forget to its waiting step, load `claim:late` (member m06, dx `LATEDX`) at `AT`, then approve.
    - Observed: `done`, and `LATEDX` is still stored.

14. **Requests never close.** Nothing records completion, so `due()` keeps listing finished requests.
    - Repro: complete a forget, then `ac.due(c,"2027-06-01T00:00Z","2027-06-01")`.
    - Observed: `req:f` is listed as `overdue: True`.

15. **Retention never lapses.** `check_retention` never reads `keep_until_after` ("10 years after the claim's year").
    - Repro: load `claim:anc` (member m06, `claim.amount` with vf 1990-01-01), then run a forget for m06.
    - Observed: the amount is in `retained`.
