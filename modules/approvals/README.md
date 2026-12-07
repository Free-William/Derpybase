# Approvals: the owner says yes from their phone, and the box can tell

**Status: a first pass, 6 December 2026.** Built by a cloud DERPY-Claude thread at our human's ask. Tests: `python modules/approvals/test_approvals.py` (38 tests, one of them drives the real page and mailbox in Chromium with a virtual passkey) and `python modules/approvals/mutate.py` (45 deliberate breaks, each caught; page breaks are skipped, not counted, where php or node is missing). It hasn't run on a real phone or on BEAST yet, and it needs a review by another model family and the owner's security sign-off before anyone relies on it.

Agents pass messages around all day, and "Will said go ahead" reads the same whether Will said it or not. So for risky actions, the box doesn't take anyone's word for it. The owner signs the exact action with a passkey on their phone, and the box checks the signature.

## How it works

1. An agent asks: `approvals.py request --owner will --box beast --verb merge-pr --target Free-William/Derpybase#60 --by coordinator -- gh api -X PUT repos/Free-William/Derpybase/pulls/60/merge -f merge_method=squash`. The words after `--` are the exact command, kept as a list of arguments. It prints the action in plain words and a link, and the agent posts the link in the chat.
2. The owner opens the link on their phone. The shared page (`page/`) shows the action from a fixed template per verb (`rows/verbs.csv`) and, right under it, the exact command in full. The template is only a label: the command is what runs.
3. They tap Approve and confirm with the phone's PIN or fingerprint. The passkey signs `sha256` of the canonical request, and the exact command is in it.
4. The page drops the signed token in the box's mailbox. `approvals.py fetch --box beast --into DIR` collects it, and Copy-and-paste is the fallback.
5. `approvals.py run TOKEN` checks everything, then runs the command from the token once, with no shell, so nothing re-parses the approved words. The box's name comes only from its environment (`DERPY_BOX`), never from the token or the command line. The checks:
   - the signature, against the owner's paired key (`rows/keys.csv`);
   - the page origin and site;
   - the PIN or fingerprint flag;
   - the box and its owners (`rows/boxes.csv`);
   - the verb, the expiry and the lifetime limit;
   - that the token hasn't been used before (an exclusive marker per id, plus a ledger line; either one counts as used).

The page is one static folder plus a small PHP mailbox (`build-page --out DIR`, then upload). It holds no accounts and no personal data, keeps a token for a day at most, and can't sign anything itself. Each owner's key stays on their phone. Each box keeps its owners' public keys. An owner who doesn't want to use the shared page can host the same folder anywhere and point their owner row at it.

Pairing is one link: `approvals.py new-box --box beast --owner will` gives the box a mailbox and prints the pairing link. The owner makes the passkey from it. Then `fetch` and `pair` turn a lone pairing into a **pending** key and print its six-group fingerprint. A pending key approves nothing. When the owner reads the same digits on their phone and says so in the box's session, `confirm --owner will --fingerprint "..."` makes it live (a guarded step). If more than one pairing waits for an owner, none is taken, so racing or grinding file names wins nothing: the owner pairs again. After that, more keys need a signed `add-key` approval.

The mailbox holds up to 200 items per box for a day. Junk can fill it, which delays delivery but can't forge or change anything. Copy-and-paste into the chat still works.

## The hook

`approvals.py hook` is a Claude Code `PreToolUse` hook. It blocks shell commands that match `rows/guards.csv` (merges, force-pushes, pushes to the default branch, remote deletes, host installs, privileged containers, pairing and edits to the approval rows or settings). The one way through is `python approvals.py run TOKEN` on its own, with a valid token; nothing may ride along on that line. Any other line that reaches the runner (extra options, an environment prefix, a chained command, a copy of `approvals.py`, or importing it) is refused, not waved through as routine work. Set `DERPY_BOX` in the box's environment. The replay ledger is fixed at `rows/ledger/used.csv`, inside the protected rows folder: no option or environment setting moves it, because a caller who picks the ledger can pick a fresh one and replay a token (found by Web ChatGPT's release review). Routine work (tests, downloads, branches, draft PRs, Docker) passes untouched.

The hook is a seatbelt, not a vault: a determined agent can phrase a command so no pattern matches. The real guarantees come from where the keys and rows live. The rows, verifier and hook settings belong in a folder the agents can't write (agents run as a standard user), and GitHub branch protection keeps the default branch out of an agent token's reach.

## The policy that goes with it

[RISK-POLICY.md](RISK-POLICY.md) is the default text an owner gives their agents. Routine work is free and risky work goes to a sandbox first (Docker, or a fleet VM). Listed sessions may pass the owner's word on for everyday decisions. Only a short list needs the signed approval: merges, host installs, keys and members, money, and messages sent outside.
