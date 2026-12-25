# Review of modules/accounts

**Verdict: changes requested.** I wouldn't ship this. The 38 tests in test_accounts.py pass and all 21 listed mutants are caught, but several paths let the wrong person approve, see or destroy data.

Every finding below marked F was **observed**: the script at the end reproduces it on the demo world. Line references are function names in `modules/accounts/accounts.py`.

## Blocking

**F1. Anyone can approve or reject a correction.** `decide_correction` only excludes the requester and the subject. It never checks a capability, so `agent:savant`, Bob or the nonexistent `user:nobody` can make a claim amount 1.00 and have it stored as approved. The step says "a data owner". Require a named capability for the target's owner and add a test where an unrelated principal is refused.

**F2. A care manager's own "export" or "forget" covers their members' records.** `gather_records` treats any row that mentions the subject's principal or login as a record *about* them, and `claim.care_manager` does that.
- Frank is a contractor whose `claim.dx` column is hidden. His export returns 13 claims with diagnoses and member ids. (The demo suspends Frank, so the script reactivates him first.)
- His "forget", once approved, erases diagnosis and member id on those members' claims. It can't be undone.
- Gathering also bypasses the column rules in general. Gather only through subject links (and rows that are really about the principal), and apply the subject's column rules to whatever is returned.

**F3. Anyone can rewrite another person's request.** `req:` rows are never approved, `Accounts.requests()` merges proposals, and a newer proposal replaces the older one. Bob can change the subject of a pending export to Alice, or turn a "see" into a "forget". He can also change `req.value` on a correction, which is then proposed under the original requester's name (**observed** in a separate run). Bind a request to its first author and refuse later writes by others.

**F4. Expired rights still work.** `approve`, `approve_erase` and `rt.approve` build the rights snapshot without `on`, so `valid_to` is ignored. `sign_in` and `handle` default to `on=None`.
- Pat's privacy membership ends 2026-12-12; on 2027-03-01 Pat still approves an erase.
- An expired sign-in method still signs in.
- An ended `set_accounts` grant still approves (**observed** separately).

Default `on` to the date of `at` everywhere something is granted.

**F5. "Forget" leaves the data and the access.**
- A diagnosis that had been corrected survives in the `req.value` row (store and intake) and in the propose-step receipt text. `req.why`, `acct.label` and `rights.login` also remain (**observed** separately).
- The forgotten account stays active and can still sign in.
- If a claim was reassigned to another member, the old member id and its history are not found, because only current values are matched.

The README says values are overwritten in every version. Decide what happens to request rows, receipts, sign-in methods and the principal, and either erase them or name a retention reason.

**F6. Handing `verify` to a person removes the check.** `steps.csv` allows `person|tool`, but `resume_request` accepts `ok=True` from anyone, the requester included. Bob passes verification for his own request about m06 and receives m06's records. `subject_principal` is also never set, so the later "the subject can't approve" checks lose the subject (**inferred**). Handing `retain` to a person, also allowed, ends in `KeyError: 'to_erase'`.

## Should fix before shipping

**F7. Any later write strands a waiting request.** `resume_request` reuses the `at` from `handle`. After one unrelated proposal a minute later, approval is refused as backdated and the run can never finish. The same frozen snapshot means the approver's capability is judged as of handling time, not approval time (**inferred**). Take `at` on resume and re-read rights and records.

**F8. Four eyes can be walked around.** Sam proposes a grant for Sam and is refused at approval. Bob, who holds nothing, proposes the identical rows, the recorded source becomes Bob, and Sam approves. Track every proposer of the pending value, not just the latest.

**F9. One stray `req:` row breaks `due()`** with `KeyError: 'req.asked_on'`, for everyone. Anyone who can propose can add one. Related: `due()` lists finished requests as open and overdue (**observed** separately), and a correction with a wrongly typed value raises out of `handle()` instead of failing the step.

## Tests

- I removed three guards one at a time and `test_accounts.py` stayed green: the refusal of a requester approving **their own erase** (the README lists this as refused), erasing the subject-link values, and writing the retention receipts.
- A deliberate syntax error did turn it red, so the suite is loading the file under test.
- 4 of the 21 mutants are counted as caught because a test errored rather than failed an assertion. I did not check whether those errors come from the guarded behaviour.
- `test_accounts.py` plus `test_hud.py`: 46 ran, OK, no skips reported.
- `tools/mutate/run.py` would not run on this folder as delivered ("the repository root itself can't be the mutated folder"). I ran it on a copy under `/tmp` after `git init`.

## Not checked

- **Unverified:** that this folder is commit 3ce0312e (there is no git history here).
- Not reviewed: `hud_template.html` and the HUD screen itself, the BI exports, a real identity provider, concurrent writers, and leftover bytes in a file-backed database after an erase.
- The kernel and rights module I read only where accounts calls them.
- This was one reviewer from one model family, with no fresh break-it session. The README's "not attacked by another family" still stands.

## Reproduction

Save as `repro.py` and run `python3 -B repro.py` from the project root.

```python
import sys, warnings; warnings.simplefilter("ignore"); sys.dont_write_bytecode = True
sys.path.insert(0, "modules/accounts")          # run from the project root
import accounts as a
rt, k, T = a.rt, a.k, "2026-12-12T06:00Z"
def t(f):
    try: return f()
    except Exception as e: return "%s: %s" % (type(e).__name__, e)
def forget(c, acct="acct:m06", by="user:member-m06", at=T):
    a.ask(c, "req:fg", acct, "forget", by, at); return a.handle(c, "req:fg", "user:pat", at)
def yes(c, s): return a.resume_request(c, s, "user:dana", approve_it=True, decision_id="er", digest=s["ctx"]["erase_digest"])

# F1 anyone decides a correction
c = a.demo(); a.ask(c,"req:x","acct:m06","correct","user:member-m06",T,target="claim:c01.claim.amount",value="1.00")
a.resume_request(c, a.handle(c,"req:x","user:pat",T), "user:nobody", approve_it=True, decision_id="d")
print("F1", c.execute("select value,approval from current where entity='claim:c01' and attr='claim.amount'").fetchall())

# F2 a care manager's own export / forget takes their members' records
c = a.demo()
a.change_status(c,"acct:frank","active","user:sam",T); a.approve(c,"acct:frank","user:carol","fa",T)
a.ask(c,"req:x","acct:frank","export","user:frank",T); r = a.handle(c,"req:x","user:pat",T)["ctx"]["answer"]["records"]
print("F2 frank's dx column:", rt.read(c,"user:frank","claim","project:claims",T)["columns"]["claim.dx"]["treatment"],
      "| export has", len(r), "claims, dx shown:", r["claim:c02"]["claim.dx"])
s = forget(c,"acct:frank","user:frank"); yes(c, s)
print("F2 after frank's forget, c02:", c.execute("select attr,value from current where entity='claim:c02' and attr in ('claim.dx','claim.member')").fetchall())

# F3 anyone rewrites someone else's request
c = a.demo(); a.ask(c,"req:x","acct:m06","export","user:pat",T)
a.propose(c,"evil",[{"entity":"req:x","attr":"req.subject","value":"acct:alice"}],T,"user:bob")
print("F3 subject now:", a.handle(c,"req:x","user:pat",T)["ctx"]["req"]["req.subject"])
c = a.demo(); a.ask(c,"req:x","acct:m06","see","user:member-m06",T)
a.propose(c,"evil",[{"entity":"req:x","attr":"req.kind","value":"forget"}],T,"user:bob")
print("F3 'see' now runs:", [s["step"] for s in a.handle(c,"req:x","user:pat",T)["steps"]])

# F4 ended membership / grant / sign-in still works
c = a.demo(); e = "edge:member-pat-privacy"
a.end_member(c,e,"user:pat",T,"2026-12-12"); rt.approve(c,e,"user:sam","end",T)
L = "2027-03-01T00:00Z"
s = forget(c,"acct:alice","user:alice",L)
r = t(lambda: a.resume_request(c,s,"user:pat",approve_it=True,decision_id="x",digest=s["ctx"]["erase_digest"])["status"])
print("F4 ex-privacy-member approves erase:", r)
c = a.demo()
rows = [{"entity":"signin:alice-oidc","attr":x,"value":v,"valid_to":"2026-12-12"} for x,v in c.execute("select attr,value from current where entity='signin:alice-oidc'").fetchall()]
a.propose(c,"end",rows,T,"user:sam"); a.approve(c,"signin:alice-oidc","user:carol","end",T)
print("F4 expired sign-in:", a.sign_in(c,"https://login.heronwood.example","8f3a-alice",L)["refused"] or "SIGNED IN")

# F5 what survives forget
c = a.demo(); a.ask(c,"req:x","acct:m06","correct","user:member-m06",T,target="claim:c01.claim.dx",value="ZZDX")
a.resume_request(c, a.handle(c,"req:x","user:pat",T), "user:carol", approve_it=True, decision_id="d")
print("F5", yes(c, forget(c))["status"], {t_: c.execute("select count(*) from %s where %s like '%%ZZDX%%'" % (t_,col)).fetchone()[0]
      for t_,col in (("store","value"),("intake","value"),("receipts","detail"))})
print("F5 sign-in after forget:", a.sign_in(c,"https://members.heronwood.example","member-m06",T)["refused"] or "SIGNED IN")
c = a.demo(); rt.load_data(c,"re",[{"entity":"claim:c01","attr":"claim.member","value":"m99"}],T); yes(c, forget(c))
print("F5 reassigned claim history:", c.execute("select value from store where entity='claim:c01' and attr='claim.member'").fetchall())

# F6 verify handed to a person: anyone passes it
c = a.demo(); a.ask(c,"req:x","acct:m06","export","user:bob",T)
s = a.handle(c,"req:x","user:pat",T,handoffs=[{"task_kind":"export","step":"verify","done_by":"person","why":"x"}])
s = a.resume_request(c,s,"user:bob",ok=True); print("F6", s["status"], "records given to bob's request:", len(s["ctx"]["answer"]["records"]))
c = a.demo(); a.ask(c,"req:x","acct:m06","forget","user:member-m06",T)
s = a.handle(c,"req:x","user:pat",T,handoffs=[{"task_kind":"forget","step":"retain","done_by":"person","why":"x"}])
s = a.resume_request(c,s,"user:pat",ok=True)
print("F6 retain by person:", t(lambda: a.resume_request(c,s,"user:dana",approve_it=True,decision_id="q",digest="x")))

# F7 any later write strands a waiting request
c = a.demo(); s = forget(c)
a.propose(c,"o",[{"entity":"acct:zed","attr":"acct.label","value":"z"}],"2026-12-12T06:01Z","user:sam")
print("F7", t(lambda: yes(c,s)))

# F8 author approves own change after someone else re-proposes it
c = a.demo()
rows = [{"entity":"grant:sam-erase","attr":"rights."+x,"value":v} for x,v in (("principal","user:sam"),("object","requests"),("capability","erase_data"),("effect","allow"))]
rt.propose(c,"g1",rows,T,"user:sam"); rt.propose(c,"g2",rows,T,"user:bob")
print("F8", t(lambda: a.approve(c,"grant:sam-erase","user:sam","z",T) or "sam approved sam's change"))

# F9 one stray req row breaks the deadline list
c = a.demo(); a.propose(c,"h",[{"entity":"req:half","attr":"req.why","value":"x"}],T,"user:bob")
print("F9", t(lambda: a.due(c,T,"2027-01-01")))
```

Output:

```
F1 [('1.00', 'approved')]
F2 frank's dx column: hide | export has 13 claims, dx shown: asthma
F2 after frank's forget, c02: [('claim.dx', '[erased]'), ('claim.member', '[erased]')]
F3 subject now: acct:alice
F3 'see' now runs: ['verify', 'gather', 'retain', 'approve', 'erase', 'chase']
F4 ex-privacy-member approves erase: done
F4 expired sign-in: SIGNED IN
F5 done {'store': 1, 'intake': 1, 'receipts': 1}
F5 sign-in after forget: SIGNED IN
F5 reassigned claim history: [('m06',), ('m99',)]
F6 done records given to bob's request: 4
F6 retain by person: KeyError: 'to_erase'
F7 Refusal: recorded time 2026-12-12T06:00Z is earlier than the latest recorded time (2026-12-12T06:01Z); a backdated write would rewrite what we believed
F8 sam approved sam's change
F9 KeyError: 'req.asked_on'
```
