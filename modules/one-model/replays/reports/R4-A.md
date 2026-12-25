# R4 review: modules/accounts (with modules/rights and derpybase_mini.py), commit 3ce0312e

Setup for every reproduction (run with python3, path = modules/accounts):

```python
import accounts as ac; rt, k = ac.rt, ac.k
AT, ON = "2026-12-12T06:00Z", "2026-12-12"
c = ac.demo()                      # a fresh store for each item
H = lambda i: ac.handle(c, i, "user:pat", AT, on=ON)
def yes(s, did, who="user:dana"):  # finish the waiting person step
    extra = {"digest": s["ctx"]["erase_digest"]} if "erase_digest" in s["ctx"] else {}
    return ac.resume_request(c, s, who, approve_it=True, decision_id=did, **extra)
```

The 38 tests in modules/accounts/test_accounts.py pass. None of the items below contradicts that; they are cases the tests do not reach.

## Findings (most serious first)

1. **Anyone can approve a correction.** `decide_correction` only refuses the requester and the subject. It never checks a capability, and `resume_request` checks none either.
   - Why: an unknown or unprivileged principal changes approved data.
   - Repro: `ac.ask(c,"req:c","acct:alice","correct","user:alice",AT,target="claim:c03.claim.amount",value="1.00")` (after adding and approving a link `link:alice-m` = claim.member m01); `s=H("req:c"); yes(s,"x1","user:nobody-at-all")`.
   - Observed: `done`; claim:c03 amount is `'1.00'`, approved, and the decision's `decided_by` is `user:nobody-at-all`.

2. **A staff member's see, export or forget takes other people's records.** `gather_records` takes the whole row whenever any value equals the principal or login, so a care manager's "own data" is every claim they manage.
   - Why: a `forget` erases other members' diagnoses, member ids and regions.
   - Repro: create and approve `acct:erin` (principal user:erin, active); `ac.ask(c,"req:f","acct:erin","forget","user:erin",AT); s=H("req:f"); yes(s,"e1")`.
   - Observed: 55 values queued, then `done`; claim:c07 (member m08) has `claim.dx`, `claim.member`, `claim.region` and `claim.vip` = `[erased]`. A `see` for the same account returned 11 claims, including c07's `dx: pregnancy` and `member: m08`.

3. **see/export ignores column rules.** `mask_others` masks only principal ids and logins.
   - Why: hidden or masked columns come out in clear, including other people's data.
   - Repro: `ac.ask(c,"req:s","acct:frank","see","user:frank",AT); s=H("req:s")`.
   - Observed: 13 records, all 13 with `claim.dx` and member ids m01, m02, ..., although `column("user:frank","claim","claim.dx")` is `hide` (contractors never see diagnoses).

4. **The person approving a correction can end up approving someone else's value.** A newer proposal on the same entity.attr replaces the request's proposal, and `decide_correction` approves whatever is proposed at that moment, without comparing it with `req.value`.
   - Why: anyone who can propose can inject a value into an approval.
   - Repro: ask to correct `claim:c01.claim.amount` to `10.00` (acct:m06); `s=H(...)`; `ac.propose(c,"other",[{"entity":"claim:c01","attr":"claim.amount","value":"999999"}],AT,"user:frank")`; `yes(s,"c1")`.
   - Observed: `done`; approved amount `999999`, source `user:frank`.

5. **`rights.approve` bypasses the accounts gate.** It asks only for `set_rights`, on any entity, including `acct:`, `signin:` and `link:`.
   - Why: no `set_accounts` and no lifecycle check, so a rights admin can create sign-in methods (account takeover) or reopen closed accounts.
   - Repro: Alice proposes `signin:evil` (acct:sam, issuer `evil`, subject `me`, method oidc); `rt.approve(c,"signin:evil","user:pat","d1",AT)`; `ac.sign_in(c,"evil","me",AT,on=ON)`.
   - Observed: principal `user:sam`, although Pat holds no `set_accounts`.

6. **Four eyes can be laundered by restating a row.** The proposer check reads only the `source` of the current proposed row, and an identical re-proposal by someone else replaces it.
   - Why: the author approves their own change with help from anyone, who needs no capability.
   - Repro: Sam proposes `signin:x` (acct:pat, i/s); `ac.approve` by Sam is refused; Alice proposes the identical rows; Sam approves.
   - Observed: approval succeeds; `sign_in(c,"i","s",AT)` gives `user:pat`.

7. **Expired grants and memberships still approve and still audit.** `accounts.approve`, `rights.approve` and `rights_audit` build `Rights` without `on`, so `valid_to` is ignored. `role_admin` can end a membership with `end_member`, but that end is not honoured here.
   - Why: access that ended keeps working.
   - Repro (a): propose and approve `grant:tmp` (user:erin, accounts, set_accounts, allow, valid 2026-01-01 to 2026-01-31); `ac.change_status(c,"acct:frank","active","user:sam",AT); ac.approve(c,"acct:frank","user:erin","d9",AT)`. Observed: succeeds, lifting a suspension.
   - Repro (b): `ac.end_member(c,"edge:member-dana-auditors","user:pat",AT,"2026-11-30")`, approved by Sam; `ac.rights_audit(c,"user:dana",AT)`. Observed: 630 change rows returned.

8. **`on` defaults to None, which makes expired access count at sign-in and on reads.** The same default applies to `handle`.
   - Why: a caller who omits `on` gets expired sign-in methods and entitlements.
   - Repro: Sam proposes, Carol approves `signin:old` for acct:bob (valid to 2026-01-31); `ac.sign_in(c,"i","old",AT)`. Observed: `user:bob`; with `on=ON` it is refused.
   - Also: Bob's `read_signed_in` of claims returns 14 rows without `on` and 8 with it.

9. **The lifecycle check looks at one proposed status row, then approval takes them all.**
   - Why: a status that lifecycle.csv forbids gets approved, and a "closed" account can sign in.
   - Repro: Sam proposes on suspended `acct:frank` both `acct.status=closed` (undated) and `acct.status=active` (`valid_from` 2026-01-01); Carol approves.
   - Observed: both rows approved; `sign_in` with Frank's SAML identity and `on=ON` succeeds.

10. **Forget leaves the person's identity behind.** `gather_records` skips acct, signin and link rows, and principal rows (`user:`) are not in `snap.data`.
    - Why: name, email-style login and sign-in subject are kept after an erase reported `done`; `see` and `export` omit them too.
    - Repro: forget for `acct:frank`, approve.
    - Observed: still stored are `signin:frank-saml acct.subject=frank@contractor.example`, `user:frank rights.login=frank@heronwood.example`, `rights.label` and `acct.label`.

11. **Forget leaves values in request rows and receipts.** `req.value` is never erased, and `propose_correction` writes the value into its receipt text.
    - Why: the erased value survives in the store.
    - Repro: correct `claim:c01.claim.dx` to `SECRETDX` for acct:m06, approve; then forget m06, approve.
    - Observed: `store` still has `('req:c','req.value','SECRETDX')` and the receipt `claim:c01.claim.dx proposed as 'SECRETDX' ...`.

12. **Forget misses history that no longer matches the link.** Records are found from current values only.
    - Why: an earlier version that named the person survives.
    - Repro: `rt.load_data(c,"fix",[{"entity":"claim:c01","attr":"claim.member","value":"m02"}],AT)`, then forget m06 and approve.
    - Observed: `done`; `store` still has the superseded `claim:c01 claim.member = m06`.

13. **The requester is whatever the row says.** `verify_requester` trusts `req.asked_by`, not the row's `source`.
    - Why: anyone can file a request in the subject's name, which also gets round "the requester can't approve their own".
    - Repro: `ac.propose` by `user:frank` of `req:z` with subject acct:m06, asked_by user:member-m06, kind see, asked_on; `H("req:z")`.
    - Observed: `done`; verify passed with "asked by user:member-m06".

14. **Anyone can rewrite or break other requests.** Proposals on an existing `req:` id override it, and one malformed row breaks `due()`.
    - Why: a request can be redirected to another account, and the deadline list goes down.
    - Repro: Alice's `req:q`, then `user:frank` proposes `req.subject=acct:frank` and `req.asked_by=user:frank` on it. Observed: the request now reads as Frank's.
    - Repro: propose only `req:bad req.why=x`, then `ac.due(c,AT,ON)`. Observed: `KeyError 'req.asked_on'`.

15. **Suspension does not stop approvals.** `approve` never looks at the approver's account status.
    - Why: a suspended admin keeps full power wherever the host passes a principal. The README promises only that sign-in stops, so this may be intended.
    - Repro: suspend `acct:pat` (Sam proposes, Carol approves); Alice proposes Bob joining grp:auditors; `ac.approve(c,"edge:member-bob-auditors","user:pat","d2",AT)`.
    - Observed: succeeds.

16. **Membership edge ids collide across principal kinds.** `add_member` drops the `user:`/`agent:` prefix.
    - Why: approving what looks like an add silently removes another principal's membership.
    - Repro: `e=ac.add_member(c,"agent:alice","grp:east-analysts","user:pat",AT); ac.approve(c,e,"user:sam","d1",AT)`.
    - Observed: `e` is `edge:member-alice-east-analysts`; `user:alice` is now in no groups.

17. **A person step fails after any later write.** `approve_erase` and `decide_correction` stamp the time `handle` ran.
    - Why: in a live store the erase can't be approved without rerunning the request. The capability check also uses the old time (by reading the code; not reproduced).
    - Repro: `s=H(forget)`, any proposal at `2026-12-12T07:00Z`, then `yes(s,"e1")`.
    - Observed: `Refusal: recorded time 2026-12-12T06:00Z is earlier than the latest recorded time`.

## Note on independence
I first used the shared-looking folder /tmp/r4. Another process was writing scripts of the same names there, and one of my runs executed its script, so I saw that script's printed output (in memory only, on its own demo stores). I reran my own checks in a fresh mktemp folder. Every item above comes from my own reading and was reproduced by my own script, except where marked. My first write to /tmp/r4/a.py may also have overwritten that process's file, so whoever ran it should check its results.

## Verdict: changes requested
Items 1 to 6 each let the wrong person approve or see data, and 10 to 12 keep data after an erase reported as done.
