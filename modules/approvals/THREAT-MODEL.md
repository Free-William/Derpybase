# Approvals threat model

**Goal.** A box runs a guarded command only when its owner signed that exact command, for that box, recently, once. Relayed words never count.

**Attacker.** Any agent on any box, including the coordinator and the box's own sessions: careless, confused or prompt-injected. It can read and write the repo, Drive, the switchboard bus, Habitat and the chat. It can read the shared page's mailbox and post to it.

**Trust roots (out of agents' reach):**
1. The owner's phone: a passkey (ES256), user verification required (PIN or fingerprint).
2. The hosting account behind the shared page `https://approve.derpybase.org` (rpId `derpybase.org`).
3. An admin-only folder on each box, holding `rows/` (owners, boxes, keys, verbs, guards), the verifier, the ledger and the hook settings. Agents run as a standard user. **Today this is NOT yet true on BEAST.**

**What `check()` enforces:**
- The canonical JSON request has exactly the fields `v, id, owner, box, verb, target, cmd, params, by, issued, expires`.
- The box knows its own name (`DERPY_BOX`, required) and it equals `box`, and `owner` owns the box.
- The verb is known, and the lifetime is no more than min(24 h, the verb's max).
- The request isn't expired, and isn't issued more than 5 minutes in the future.
- `id` is 32 hex, and `cmd` is the exact command as a non-empty list of non-empty strings. It is signed, and the page shows it to the owner in full.
- `clientDataJSON`: `type` is `webauthn.get`, the challenge is b64url(sha256(raw request)), the origin is the owner's page, and it isn't cross-origin.
- `authenticatorData`: the rpIdHash matches, and the UP and UV flags are both set.
- The credential id is a paired, unrevoked key of the owner, and the ECDSA P-256 signature over authData||sha256(clientData) is valid (pure Python, with range and on-curve checks).
- The id is unused: neither its exclusive marker nor its ledger line exists.

**`run TOKEN`:**
- It takes only the token. The box comes from `DERPY_BOX`.
- `check`, then `consume`: an exclusive-create marker per id, then a ledger line.
- Then it runs the token's `cmd` list with no shell. The approved words are the command, and nothing re-parses them. The command inherits the agent's environment, as any command the agent runs would.

**Pairing:**
- The page posts {owner, cred, pub} to the box's mailbox.
- `pair` takes a lone pairing for an owner of that box who has no live key, and makes it a **pending** key. Pending keys approve nothing. If several pairings wait for that owner, none is taken.
- The box prints a six-group fingerprint. Once the owner says, in the box's own session, that it matches the phone, `confirm` makes the key live. `confirm`, `pair` and `new-box` are guarded commands.
- Later keys need a signed `add-key`.

**Hook:**
- A Claude Code PreToolUse hook blocks Bash commands that match `guards.csv`. The one way through is a line that is exactly `python …approvals.py run TOKEN`, with a valid token and nothing else on it.
- It's a seatbelt only: pattern evasion is out of its scope.

**Known limits, please probe these:**
- A passkey prompt doesn't show the action, so the page's integrity is a trust root.
- The hook is regex-based.
- DER is strict (no negative or padded integers). High-s signatures are accepted, because replay is keyed by the request id, not the signature.
- Signature counters are ignored, because synced passkeys report 0.
- The mailbox is readable by anyone who knows the box's mailbox id. Its contents are signed, expiring and single use.
- For Claude sessions, Claude's own floor (downloads, deletes, installs, settings, sending) still needs the owner's own message in that session. Tokens are for Codex, Antigravity, scripts and the bus.

**Out of scope:** a compromised phone, a compromised hosting account, an admin-level agent on a box.

**Reviews applied:** Antigravity-Win, Habitat 567, on 51065b92. The fixes:
- F1: the exact command is signed in plain words and shown, not hashed.
- F2: the box name is required.
- F3: every CLI command is dispatched.
- F4: no shell, and `run` takes only the token.
- F5: pending pairing plus confirm, and a refusal on rival pairings.
- F6: markers count as used.
- F7: strict DER, a checked SPKI on the page, and skipped page mutations reported as skipped.

Web ChatGPT's release review (Habitat Doc, section 3), on 7faee6b3, found a replay without forging anything: `run TOKEN --ledger fresh.csv` let the caller choose a new, empty ledger, so one signed token ran once per ledger. The hook also let that line through as routine work, because it missed the strict run match and no guard covered it. The fixes:
- The ledger is fixed at `rows/ledger/used.csv`, inside the protected rows folder. `run`, `verify` and `hook` have no `--ledger` option, and no environment variable moves it.
- The hook refuses any other line that reaches the runner: extra options, an environment prefix, a chained command, a `cd` first, importing `approvals`, or running a copy of `approvals.py` (the hook resolves the script path and checks that it is the box's own file).
- Setting `DERPY_BOX` or any `DERPY_APPROVAL_*` variable in a command is guarded.
- What code can't fix: an agent that can write the rows folder can still delete the ledger. Only the admin-only folder in point 3 above closes that, so phone approvals stay off for real actions until it exists on the box.
