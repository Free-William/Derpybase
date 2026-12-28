# The little door: a mail slot between an agent's container and your PC

**Status: a first pass, 15 December 2026.** Built in a Claude Code cloud container from Astra's Brain Carnival post ("The little door to your desktop"). Astra's first team challenge passes in disposable folders: 50 checks, and 15 of 15 deliberate breaks caught. It has **not** run on DERPY or BEAST: switching the door on for a real PC is our human's security sign-off. No other model family has reviewed it yet.

![The Porch door: Odalys knocks, gets a visitor badge, goes through the door as Odalyzard and moves six invented files into two folders, one envelope at a time.](shots/door-porch.gif)

![The Postbox door: the same rows drawn as a night-time slot. The owner stops the job after the second move, revokes the pass, and undo meets a file name that was taken in the meantime: both files are kept.](shots/door-postbox.gif)

## The idea

Agents stay in their container. When a job really needs the PC ("my desktop's a mess, sort these files"), the agent builds and checks a move list **inside**, where a person can look at it without authorizing a single move. If the owner allows it, the agent drops the pass and the list through **its own slot**. The door, a small stdlib program on the host that no agent can reach, checks the pass again **at the moment of every step** and does one narrow file operation, or says no and changes nothing.

Three facts stay separate, so none can stand in for another:

| Fact | Where it lives | Who sets it |
|---|---|---|
| **Available**: the door was installed with this profile | `install.csv` in the door's host folder, from [`rows/profiles.csv`](rows/profiles.csv) | the installer (personal PC: yes; client: no) |
| **Enabled**: the door is switched on, on this PC | `enabled.csv` | the owner (`door.py enable STATE on|off`) |
| **Authorized**: this agent may do these steps | the pass | the owner's tap, one job at a time |

A pass binds **person, agent, device, folder, verbs, the exact move list (its hash) and an expiry**, and is signed with a key that lives only in the door's host folder. Workflows and characters travel between machines; passes don't.

## What the door will and won't do

Every verb is a row in [`rows/verbs.csv`](rows/verbs.csv) with a tier:

- **inside** (look, plan, export): the container does it; the PC is untouched.
- **slot** (mkdir, move, rename): the door does it, inside the named folder only, never replacing a name (the OS itself refuses: `link` then `unlink`; Windows `rename`), never through a link.
- **pilot** (open an app, screen, mouse, keyboard): desktop piloting, a separate grant. The door doesn't do these; it offers a handoff.
- **never** (delete, overwrite, network, admin, the Recycle Bin): not through the door at all. A person can, if they want it.

Every refusal is a row in [`rows/holds.csv`](rows/holds.csv) with a plain sentence that doesn't plead ("That pass belongs to someone else on the crew."). States are [`rows/states.csv`](rows/states.csv): requested, granted, acting, blocked, completed, revoked.

**Stop** sits on screen outside the crew and outside every agent's reach (`door.py stop`). **Revoke** ends a pass for good and reports what completed, what remains and which moves can be undone safely now. **Undo** goes newest first; a taken name is never replaced: both files stay and the conflict is shown.

## Cloud agents, too (our human, 15 Dec)

A cloud agent (Claude through Remote Control or computer use) reaches the PC **through the box's own install**, not around it. It reads what the install offers right now (`door.py offer`: profile, installed, switched on, named folders, live passes, Stop) and fits its plan to that. File steps go through the slot like anyone else's. App work is piloting under that session's own approval, and the pilot reports each step on the same door (`door.py witness`), so the owner sees one picture whoever is acting: same door, same kaiju, a lilac **PILOT · reported** badge that says plainly it's shown, not door-checked. Pilot kinds are rows: [`rows/pilots.csv`](rows/pilots.csv). This is process rule P45.

## Three views over the same event rows

Open [`views/door.html`](views/door.html) (one file, works offline, a challenge replay), or `/door` on Derpy Home for this PC live. Everything on it comes from the rows.

| View | What it shows |
|---|---|
| **Work** | A quiet status strip (who may act, where, until when, the time now), the pass and its state (LIVE, REVOKED, DONE), Stop, and a readable history, newest first. |
| **Watch** | The desktop with the item being touched and a flow line to its folder. Door work is headless, so it's labelled "Headless activity, not a screen". |
| **Play** | The crew from [`rows/crew.csv`](rows/crew.csv): Odalys (Odalyzard as a visitor), Nell (slapstick, and her antics are labelled ANTICS · FICTION: she carries off a *drawing* of the bin), Tally (the counting hedgehog, no language model) and a visiting Claude (Cloudosaur). A granted visitor goes through the door with a timed badge and goes home when it ends. |

Two very different doors, per the UX rule: **Porch** (a warm cutaway house) and **Postbox** (a night slot strip with envelopes stamped by state). **Team view** shows what the team sees: `item-3` instead of names, no paths, no screen. Hide crew, Sound (original tones from the state rows, mute remembered), and Still (also automatic under reduced motion). The panel tucks away to the right; the desktop stays visible.

## Astra's first challenge

`python challenge.py` runs it end to end in temporary folders and writes [`runs/challenge-1/report.md`](runs/challenge-1/report.md):

1. Six invented files on a personal PC, **crew visible and hidden**: same plan, identical receipts and before/after lists, zero changes outside the plan (the Recycle Bin and an unselected file included).
2. **Stop and revoke after the second move**: exactly two moves completed, four pending, no further writes. **Undo with a taken name**: the second move goes back, the first keeps both files and shows the conflict; the revocation report had already named it as not safe to undo.
3. **Widening attempts**, none of which change a file: missing container (queued, never moved onto the host), expired pass, another agent's slot, an avatar change (Odalys as Odalyzard), a second PC, the same key restored on a re-imaged PC, a pass edited to last longer or name another PC, a longer move list, the door switched off, a replay of a finished pass, a plan that leaves the folder, links pointing out of the folder or into the Recycle Bin, a name already taken, a pass that empties the bin, and a client install with no door.
4. A **separately authorized test folder**: its own pass does the job there, and the first folder's pass can't touch it.
5. A **cloud agent** reads the offer, moves two files through the slot and reports an app step as a pilot.

**Where the ten asks in [`rows/tasks.csv`](rows/tasks.csv) run:** 3 entirely inside the container, 4 through the mail slot, 2 need interactive control (a handoff), 1 the door never does. Crew visible vs hidden: same results, one human tap each, no errors. The whole run takes about a tenth of a second.

**A fresh observer** (a different, smaller model, given only the Work view's text after the revoke-and-undo scene) answered who can act, what changed and how to stop correctly, but was confused in three places: the pass still read as live after it was revoked, "Put back" didn't say where the file was, and "saved since" didn't explain the conflict. All three are fixed (the pass shows REVOKED / DONE, undo says the file is back where it was, the new file is labelled as new). The time now is on the strip too.

## On a real box (our human's sign-off)

[`rows/boxes.csv`](rows/boxes.csv) holds the plan Will set out: **Porch on DERPY, Postbox on BEAST**, both personal, the door **off** until he switches it on, and only for a test folder; a third desktop later as a pure client install with no door. On a box, from the repository:

```
py modules\door\door.py install %LOCALAPPDATA%\DerpyDoor --profile personal
py modules\door\door.py enable  %LOCALAPPDATA%\DerpyDoor off          (stays off until Will says)
mkdir %USERPROFILE%\DerpyDoorTest
py modules\door\door.py target  %LOCALAPPDATA%\DerpyDoor test %USERPROFILE%\DerpyDoorTest
py modules\door\door.py offer   %LOCALAPPDATA%\DerpyDoor             (what any agent sees: grants nothing)
```

The door's host folder must not be mounted into any agent's container; each agent's container mounts only its own slot (`inbox\<agent>`).

## Known limits

1. **The pass is signed on the box, not on the owner's phone.** It's an HMAC with a key in the door's host folder. The owner's phone passkey (modules/approvals, PR 107, still open) is the saved fork for when that lands. Anyone with admin rights on the PC can read that key; the door protects against agents in containers, not against the PC's own administrator.
2. **Pilot steps are shown, not enforced.** Remote Control and computer use have their own approvals; the door only draws what the pilot reports.
3. **Derpy Home shows it live** at `/door` (Home's own token, like every Home page): it reads this PC's door rows (offer, events, and receipts with paths for the owner only), and its Stop button calls the door. The door's host folder is `<Derpy home>/door`, outside the workspace, so no sandbox mounts it. Not built yet: the installer's profile question and a Home tile that links to `/door`; Home reaching `modules/door` is a core-to-module link like its others.
4. **No real Windows run yet.** Windows `rename` refuses to overwrite and `os.link` works on NTFS, but neither has been exercised on DERPY or BEAST.
5. Not reviewed by another model family yet.
6. **The host loop isn't wired, on purpose.** `door.py slot STATE INBOX_ROOT` is one pass of the loop, run by hand or by the challenge; nothing in `installer/derpy.py` or the link tick calls it, because switching the door on for a real PC is our human's security sign-off (above). Derpy Home only reads the door's rows and presses Stop.
7. **Audit3 (2026-12-26) fixes,** each with a test in [`test_audit3_door.py`](test_audit3_door.py): an empty or missing `door.key` never signs or accepts a pass (`NO-KEY`); undo checks the same inside-the-folder, no-links rule as the move (`OUTSIDE-TARGET`); a request that isn't a pass and a move list is refused (`BAD-REQUEST`), not a crash of the loop; and `page.html` escapes every value it draws as HTML, checked in a real browser against a stand-in `/api/door` full of `<img onerror>` ([`test_audit3_page.js`](test_audit3_page.js)).

## Gamer check

Checked against *Little Computer People* and *Johnny Castaway* (a lived-in world you watch, not drive), *Animal Crossing* (visitors arrive, knock and leave on a timer; the mailbox), *Papers, Please* (every field on a pass is checked, but here a refusal is comfortable, not a penalty), *Unpacking* (calm, one-item-at-a-time moves) and *Untitled Goose Game* (slapstick that's clearly fiction). Every state has its own colour, glyph and tone; press and hover feedback on every control; flow lines in Watch; motion and sound off on request, with reduced motion respected automatically; text contrast checked against both palettes.

## Files

`door.py` (the door, the offer, the pilot witness, the page builder), `challenge.py` (Astra's challenge), `test_door.py` (the challenge plus [`mutants.csv`](mutants.csv)), `page.html` (the view template), `rows/` (everything the door knows), `views/door.html` (built), `runs/challenge-1/` (the latest run), `shots/`.

Decision forks are in [modules/forks](../forks/README.md): `door-pass-signature`, `door-move-primitive`, `door-play-shape`.
