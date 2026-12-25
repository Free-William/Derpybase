# Review of modules/accounts: changes requested

Please don't ship this yet. The 38 tests and 8 HUD tests pass, and the mutation run catches 21 of 21. But a staff member's "forget" destroys other people's records, "see" hands those records to the staff member, and anyone at all can approve a correction.

## Reproduction setup

Run from the repository root, then paste any block below into the same session. Each block starts from a fresh demo.

```python
import sys; sys.path.insert(0, "modules/accounts")
import accounts as ac; rt, k = ac.rt, ac.k
NOW, T = "2026-12-12T06:00Z", "2026-12-12"
def start(acct, kind, asked_by, **kw):
    c = ac.demo()
    if acct == "acct:frank":   # reactivate Frank first
        ac.change_status(c, acct, "active", "user:sam", NOW); ac.approve(c, acct, "user:carol", "r", NOW)
    ac.ask(c, "req:x", acct, kind, asked_by, NOW, **kw)
    return c, ac.handle(c, "req:x", "user:pat", NOW, on=T)
```

## Must fix

**1. "Forget" for a staff member erases other people's claims.** `gather_records` counts a row as "about" someone if any value equals their principal or login (`v in (p, login)`). Frank is the care manager on other members' claims, so the whole claim counts as Frank's.

```python
c, s = start("acct:frank", "forget", "user:frank")
print(len(s["ctx"]["records"]), sorted({r.get("claim.member") for r in s["ctx"]["records"].values()}))
# 13 ['m01', 'm02', 'm04', 'm05', 'm06', 'm07', 'm09', 'm11']
ac.resume_request(c, s, "user:dana", approve_it=True, decision_id="f", digest=s["ctx"]["erase_digest"])
print(rt.Rights(c, NOW, T).data["claim"]["claim:c02"])
# claim.dx, claim.member, claim.region, claim.vip and claim.care_manager are now "[erased]"
```

The approver sees a digest and a list that includes these rows, but nothing flags them as other people's. A mention should affect only the field that names the person, if it is erased at all. Only subject links should bring in a whole row.

**2. "See" and "export" give that staff member other members' data.** The cause is the same. `mask_others` masks only principals and logins, so diagnosis, member id and amount come through.

```python
c, s = start("acct:frank", "see", "user:frank")
print(s["ctx"]["answer"]["records"]["claim:c02"])
# {..., 'claim.dx': 'asthma', 'claim.member': 'm02', 'claim.amount': '83.91', ...}
```

**3. Anyone can approve a correction.** `decide_correction` only checks that `by` isn't the requester or the subject. It checks no capability, and `resume_request` checks none either. The step table and docstring say a data owner decides.

```python
c, s = start("acct:m06", "correct", "user:member-m06", target="claim:c01.claim.amount", value="999999")
ac.resume_request(c, s, "user:nobody-at-all", approve_it=True, decision_id="x")
print(c.execute("SELECT value, approval FROM current WHERE entity='claim:c01' AND attr='claim.amount'").fetchall())
# [('999999', 'approved')]
```

**4. The rights module's `approve` skips the accounts checks.** `rt.approve` accepts `acct:` rows from anyone with `set_rights`. That bypasses `set_accounts` and `lifecycle.csv`, so a closed account can come back and sign in. `signin:` and `link:` rows go through the same function.

```python
c = ac.demo()
ac.change_status(c, "acct:bob", "closed", "user:sam", NOW); ac.approve(c, "acct:bob", "user:carol", "k1", NOW)
ac.change_status(c, "acct:bob", "active", "user:sam", NOW, batch="b1")
rt.approve(c, "acct:bob", "user:pat", "k2", NOW)
print(ac.sign_in(c, "https://login.heronwood.example", "77c1-bob", NOW)["principal"])   # user:bob
```

The fix may need the rights module to refuse prefixes it doesn't own, although the README says that module is unchanged.

**5. "Forget" leaves personal data behind but reports done.**
- `acct.label`, `acct.subject` (an email address for Frank), `rights.label` and `rights.login` all survive. The account also stays active.
- An earlier correction request keeps `req.value` and `req.why` in `store`, `intake` and `outcomes`. The receipt detail also quotes the proposed value.

```python
c, s = start("acct:m06", "correct", "user:member-m06", target="claim:c01.claim.dx", value="SECRET-DX", why="I have SECRET-DX")
ac.resume_request(c, s, "user:pat", approve_it=True, decision_id="c1")
ac.ask(c, "req:f", "acct:m06", "forget", "user:member-m06", NOW)
s = ac.handle(c, "req:f", "user:pat", NOW, on=T)
s = ac.resume_request(c, s, "user:dana", approve_it=True, decision_id="f1", digest=s["ctx"]["erase_digest"])
print(s["status"], c.execute("SELECT attr, value FROM store WHERE value LIKE '%SECRET-DX%'").fetchall())
# done [('req.value', 'SECRET-DX'), ('req.why', 'I have SECRET-DX')]
print(c.execute("SELECT entity, attr, value FROM current WHERE entity IN ('user:member-m06','signin:m06-oidc')").fetchall())
```

"See" has the matching gap. It skips account, sign-in, link and membership rows, although it promises every record held about the person.

**6. The erase digest doesn't cover what the README and docstring say it does.** It hashes entity and attribute names, not values. It is also checked against the list saved at `handle` time, not against the store. A value changed after review is erased under the old approval. A new record added after review survives, and the request still says done.

```python
c, s = start("acct:m06", "forget", "user:member-m06")
k.stage(c, "chg", [{"source_row": str(i), "entity": e, "attr": a, "value": v, "source": "wh", "origin": "supplied"}
  for i, (e, a, v) in enumerate([("claim:c01","claim.dx","unreviewed"), ("claim:c999","claim.member","m06"), ("claim:c999","claim.dx","hiv")])])
k.admit(c, "chg", NOW)
s = ac.resume_request(c, s, "user:dana", approve_it=True, decision_id="d", digest=s["ctx"]["erase_digest"])
print(s["status"], c.execute("SELECT attr, value FROM current WHERE entity='claim:c999'").fetchall())
# done, and claim:c999 is untouched
```

Gather again at approval time, hash the values too, and compare.

## Should fix

**7. Handing `verify` to a person removes the self-approval guard.** `steps.csv` allows this handoff. Only the tool sets `ctx["subject_principal"]`, so it stays `None`. Pat can then approve the erase of Pat's own account when someone else asked for it.

```python
c = ac.demo()
ac.ask(c, "req:w", "acct:pat", "forget", "user:sam", NOW)
s = ac.handle(c, "req:w", "user:pat", NOW, on=T, handoffs=[{"task_kind":"forget","step":"verify","done_by":"person","why":"x"}])
s = ac.resume_request(c, s, "user:pat", ok=True)
s = ac.resume_request(c, s, "user:pat", approve_it=True, decision_id="w", digest=s["ctx"]["erase_digest"])
print(s["status"])   # done
```

`gather_records` and `mask_others` also run without the subject's principal in this case. Resolve the subject in `handle`, not inside a step that can be handed off.

**8. A waiting request can't be approved once anything else has been written.** `resume_request` reuses the `at` time from `handle`. Any later admission makes both `forget` and `correct` raise "a backdated write would rewrite what we believed". Running `handle` again gets `forget` through. When nothing intervenes, the decision is recorded at the handling time, not the approval time, and `erase_data` is checked as of that earlier time. `resume_request` should take its own `at`.

```python
c, s = start("acct:m06", "forget", "user:member-m06")
k.stage(c, "u", [{"source_row":"1","entity":"claim:c500","attr":"claim.dx","value":"flu","source":"wh","origin":"supplied"}])
k.admit(c, "u", "2026-12-12T09:00Z")
ac.resume_request(c, s, "user:dana", approve_it=True, decision_id="d", digest=s["ctx"]["erase_digest"])   # Refusal
```

## Smaller points
- The `deliver` step's check says the answer carries a receipt id. The answer has only `digests`, `origins`, `records`, `request` and `viewers`.
- In the mutation run, 4 of the 21 catches are test errors rather than failed assertions ("proposed sign-in counts", "verify bypass", "erase without a decision", "failed step ignored"). Check that each one fails for the reason it is meant to.
- The mutation command in the README failed in this copy, which has no `.git` ("the repository root itself can't be the mutated folder"). It ran in a scratch copy after `git init`.

## Not covered
I didn't review the HUD (`hud.py`, `hud_template.html`) beyond running its tests. I didn't review the rights module or the kernel except where accounts calls them.

For each fix, please add a test that fails today. The current "see" and "forget" tests only use m06, a member who is never named in anyone else's row, which is why 1 and 2 pass.
