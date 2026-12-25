# R4: review of modules/accounts (commit 3ce0312e)

Method: the repro scripts are /tmp/r4/a.py, b.py, c.py and d.py (shared setup in h.py). Each case starts from a fresh `ac.demo()`. Run with `python3 /tmp/r4/a.py`. T = 2026-12-12T06:00Z and D = 2026-12-12. "Observed" means I ran it. "Inferred" means I only read the code.

Test state (observed): the 38 accounts tests pass. They also pass alongside every defect below. test_hud plus test_rights ran 39 tests, OK, with 1 skip (`test_tom_loads_the_roles`, DERPY_TOMCHECK not set). `tools/mutate/run.py modules/accounts` stopped with "the repository root itself can't be the mutated folder", so the 21 mutants did **not** run.

## Findings (most severe first)

1. **Anyone can approve a correction. There is no capability check.**
   - Why it matters: `decide_correction` only excludes the requester and the subject. An AI agent or any user can rewrite payment data as "data owner".
   - Repro (observed, a.py `correct_anyone`): m06 asks to set `claim:c01.claim.amount` to "1". After `handle`, call `resume_request(c, s, "agent:savant", approve_it=True, decision_id="x1")`.
   - Result: `done`, with value `('1','approved','x1')`.

2. **Requests are trusted on `req.asked_by` text, not on who wrote the row. One insider can forge a request and approve it.**
   - Why it matters: an `erase_data` holder can erase any person's data alone. That defeats "the requester can't approve".
   - Repro (observed, a.py `forged`): `propose(..., by="user:dana")` a `req:f1` with kind forget, subject `acct:m06` and `asked_by="user:member-m06"`. `handle` waits, then `resume_request(c, s, "user:dana", approve_it=True, ...)`.
   - Result: `done`, "64 stored values erased".

3. **Anyone can change another person's open request.** Proposed `req:` rows override earlier ones, and none are ever approved or checked.
   - Why it matters: the target, value or subject of a data request can be swapped before it is handled. The rights audit also omits `req:`, so it leaves no trace there.
   - Repro (observed, b.py `overwrite_req`): m06 asks to correct the amount to 100. `user:bob` proposes `req.value=999999` on the same entity.
   - Result: the handler's run proposes `'999999'`. d.py `audit_req` shows 0 `req:` rows in `rights_audit`.

4. **A correction approval approves whatever is proposed at that moment, not what was reviewed.** (The erase path has a digest; this path does not.)
   - Repro (observed, b.py `swap_proposal`): after the run is waiting on 100, bob proposes 999999 on `claim:c01.claim.amount`. Dana approves.
   - Result: `('999999','user:bob','approved')`.

5. **Re-proposing the same row launders the proposer, so the author approves their own change.**
   - Why it matters: four-eyes is bypassed. `approve` looks only at the current row's `source`, and `propose` has no permission check.
   - Repro (observed, a.py `launder`): sam proposes `signin:evil` (their own subject `sam-second` on `acct:alice`), and self-approval is refused. bob then proposes identical rows, and sam approves.
   - Result: `sign_in(IDP,"sam-second")` returns `user:alice`.

6. **A later suspension silently fails after a dated reactivation.**
   - Why it matters: an account that looks suspended keeps signing in.
   - Repro (observed, a.py `dated_status`): suspend bob. Propose `acct.status=active` with `valid_from=2026-12-01` and approve. Then `change_status(..."suspended")`, and `approve` says "nothing proposed".
   - Result: the store holds both `suspended` (undated) and `active` (dated), and bob still signs in.
   - Cause: rows are keyed by `valid_from`, the snapshot takes the last one, and the lifecycle check reads an unordered `approved[-1]`.

7. **Expired grants and sign-in methods still work.** Snapshots are taken with `on=None` in `approve`, `approve_erase`, `rights_audit` and `sign_in` by default.
   - Why it matters: an ex-approver or ex-auditor keeps their powers, and an expired login still signs in.
   - Repro (observed, b.py `expired2`): give alice an `audit_rights` grant that ended 2026-01-31. `can(on=D)` is False, but `rights_audit` returns 640 changes. A sign-in method that expired the same day returns `user:bob` with `on=None`, and is refused with `on=D`.
   - Also observed (a.py `expired`): an expired `set_accounts` holder approved a suspension.

8. **A person's principal appearing anywhere in a record counts as "data about them". A staff member's export or forget takes other people's records.**
   - Why it matters: a care manager's request erases members' diagnoses and member ids.
   - Repro (observed, c.py `staff`): give `user:erin` an account, then export. 11 claims come out, including m06's diagnosis and amount. Then forget, with dana approving.
   - Result: 55 values on 11 claims are queued, and `claim:c01` `dx`, `member` and `region` become `[erased]`.

9. **Forget leaves the person identifiable and able to sign in.** `req`, `acct`, `signin`, `link` and principal rows are excluded and not reported as retained.
   - Why it matters: the module says it erases "what you hold about me".
   - Repro (observed, a.py `forged`): after forget, the store still holds `member-m06` as login and `signin` subject, plus the label "Member m06 ...". `sign_in` still returns `user:member-m06`.
   - Inferred: `req.value` and `req.why` also survive.

10. **A proposed deny from anyone locks out approvers.** `propose` is unrestricted, and proposed denies count.
    - Why it matters: a user with no rights can stop all suspensions and all rights approvals. Only `set_rights` could clear it, and that is the thing denied.
    - Repro (observed, b.py `lockout`): alice proposes deny `set_accounts` for carol, and carol is refused. Alice proposes deny `set_rights` for sam.
    - Result: "user:sam doesn't hold set_rights", so sam can't approve anything.
    - The rule itself lives in modules/rights (a documented fail-closed choice). The missing permission check on proposing is the gap.

11. **Suspended or closed accounts keep every power.** `approve`, `handle` and `approve_erase` never check the actor's account status.
    - Repro (observed, d.py `closed_handler`): close `acct:pat`. Sign-in is refused, but `handle(..., by="user:pat")` returns `done`. In a.py `suspended_acts`, a suspended sam still approves.
    - Inferred caveat: the host must pass only signed-in principals, but nothing here enforces it.

12. **Handing `verify` to a person (allowed by steps.csv) skips `subject_principal`, so the subject can approve their own erase.**
    - Repro (observed, c.py `self_erase`): pat files forget for `acct:dana` and passes verify with `ok=True`. Dana approves.
    - Result: `done`.
    - Inferred: with no principal, `v in (p, login)` is `v in (None, None)`, which would match any blank value. Not reproduced.

13. **A waiting request cannot be resumed once anything else has been written.** `resume` reuses the `at` from `handle`.
    - Why it matters: legal deadlines. The same stale time also means a revoked `erase_data` holder is still accepted (inferred).
    - Repro (observed, b.py `stale_resume`): `handle` at T, change another account at 12-13, then resume.
    - Result: Refusal "recorded time ... is earlier than the latest recorded time".

14. **One malformed `req:` row from anyone crashes `due()`.**
    - Why it matters: the whole deadline list is lost.
    - Repro (observed, b.py `junk_req`): propose `req:junk` with only `req.why`.
    - Result: `KeyError: 'req.asked_on'`.

15. **Smaller items.**
    - Two status changes for one account in the same minute collide on the batch id `status-<acct>-<at>` and are refused. Observed in a.py `expired`.
    - The person who benefits from a link or sign-in can approve it, as long as they didn't propose it. In d.py `proposer_is_beneficiary`, carol approved alice's row giving `carol-as-alice` access as `user:alice`. Observed; possibly by design, but four-eyes does not cover it.
    - `steps.csv` says the answer must carry a receipt id, but `deliver` returns none. Inferred.
    - `role_admin` takes no asker, so anyone can list group membership. Inferred.

## Not checked
- hud.py and hud_template.html beyond a skim (I saw no `innerHTML`).
- File-backed stores and concurrency.
- The Tableau and Power BI exports.
- Real identity provider integration (stated as out of scope).

## Verdict: changes requested
Findings 1, 2, 5, 6, 8 and 9 each let the wrong person approve, see or keep data.
