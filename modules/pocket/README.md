# Derpy Pocket: your PC's Derpy, from your phone

**Status: first pass, 16 December 2026.** Built and checked in a Claude Code cloud container against a real Derpy Home in temporary folders. It has **not** yet run on a real phone, a real PC or a hosted postbox, and no other model family has reviewed it. Turning it on for a real PC is our human's security sign-off.

A phone was always meant to be part of Portable Derpy. Derpy Pocket lets you check on the Derpy running on your own computer from anywhere. You can see what needs you, approve columns with your PIN, read and post to the team's talk, leave a note or send a small file, and stop the little door with one tap.

**Try it now, with invented data:** open `app/index.html#demo` from any static server, for example `python -m http.server -d modules/pocket/app` and then `http://127.0.0.1:8000/#demo`. A pretend PC lives in the page and speaks the same sealed envelopes and rows as a real one.

![The Dock look: Glance with the flow strip on top, Needs you with editable meanings, the PIN pad, and the door's Stop.](shots/pocket-dock.jpg)

![The Orbit look: the same screens on warm paper with a one-thumb wheel; a locked phone; the six-digit pairing code.](shots/pocket-orbit.jpg)

## Something safe in the middle

```
 phone ──sealed envelope──▶  postbox  ◀──checks every few seconds── your PC
 (keys never leave it)      (can't read it,              (calls out only; opens envelopes from
                             keeps it a day at most)      paired phones; does what the rows allow)
```

- **Your PC never opens a door to the internet.** The bridge (`pocket.py run`) only makes outbound requests to the postbox, then talks to Derpy Home on `127.0.0.1` with Home's own token, like any other local client.
- **The postbox is dumb on purpose.** It stores envelopes under random mailbox names for at most a day, hands them out, forgets them once collected, and remembers when each mailbox was last checked, so your phone can say "PC checked in 4 s ago". It can't read anything. Every envelope is padded to 256-byte blocks, so the size doesn't give away the action. Everyone shares one by default. Anyone can also run their own: the reference postbox (`pocket.py relay`) or one PHP file on ordinary hosting ([`relay/relay.php`](relay/relay.php)). Both share the same API and both pass the same browser run.
- **Pairing happens in person.** Your PC writes a private page with a QR code (`pocket.py pair`). Your phone scans it, you choose a PIN, and both screens show the same six digits. Nothing is paired until you say yes at the PC. Each phone gets its own secret, and the phone keeps its keys as non-extractable browser keys.
- **The seal** (`pocket-seal-1`) uses HMAC-SHA256 as a keystream, then encrypt-then-MAC with a separate key that also binds the direction, so a request can't be reflected back as an answer. It needs only the standard library on the PC and WebCrypto on the phone. The two sides are checked against the same test vectors ([`test_seal.mjs`](test_seal.mjs)). A test also shows why the tag matters: without it, someone who guessed the plaintext could flip `door` into `stop`.
- **Replays and stale envelopes are refused.** Each request carries a sequence number that only goes up and its time. An old envelope, a repeated one, or one more than ten minutes off the PC's clock is refused. A PIN action that waits too long in the postbox lapses.

## What the phone may do: rows, not code

Every verb is a row in [`rows/verbs.csv`](rows/verbs.csv) with a tier from [`rows/tiers.csv`](rows/tiers.csv). The phone draws each button with its tier's mark, so the buttons explain themselves.

| Tier | Needs | Verbs |
|---|---|---|
| **look** | a paired phone | glance, open a plan, watch a job, door status, team talk, paired phones |
| **do** | a paired phone | say to the team, leave a note, send a small file (planned, never loaded), rebuild Studio, send out |
| **sure** | the phone + your PIN | approve columns (and load), wake or rest an agent, lift a Stop on the door |
| **brake** | a paired phone, even a locked one | stop the door, lock this phone |
| **never** | your own hands at the PC | install, delete, run a command, open files, change keys or settings |

Five wrong PINs lock the phone to look-only, though Stop still works. The phone can lock itself, and `pocket.py revoke` makes the PC forget a phone for good. Replies carry only the fields the row names. A row with `agents[app|here|wakes|signed_in|tool]`, for example, keeps program paths and install lines on the PC. The PC logs each verb with its tier and outcome in `events.csv`, never its contents. Limits such as envelope size, file size, how long the postbox keeps things, PIN tries and the clock window are rows in [`rows/limits.csv`](rows/limits.csv). Screens and looks are [`rows/screens.csv`](rows/screens.csv) and [`rows/looks.csv`](rows/looks.csv). `pocket.py bake` turns all of these into `app/rows.js` for the phone, and a check fails if that file is stale.

## Carriers

[`rows/relays.csv`](rows/relays.csv) is the shared table of the ways your boxes and phone can reach each other. Nobody needs hosting of their own: the default is one shared DERPYBase postbox that everyone uses and nobody signs up for. It only ever sees sealed, padded envelopes, so sharing it gives nothing away. At home, the phone will talk to the PC directly on your own network and use the postbox only when you're away ([`rows/lan_checks.csv`](rows/lan_checks.csv) holds the checks that path must pass; it's being built). Anyone who wants their own postbox can run the reference one, the one PHP file on ordinary hosting, or a Space of their own. ntfy.sh can't be the carrier: since 16 December 2026 it refuses messages sent from web pages, so the PC may use it only for a "your PC has news" ping. Slow-lane history goes through a private repository or dataset of signed row batches. Syncthing is an optional box-to-box mirror. One row is marked refused: anything that puts a box at a public address. A large shared drive is never required.

## Two looks, and the gamer check

The two looks are deliberately far apart, because people's preferences differ:

- **Dock:** calm and dark, with tabs along the bottom and stacked cards.
- **Orbit:** warm paper with a one-thumb wheel at the bottom right. The screens fan out on two rings, so a thumb never hits a neighbour, and panels slide up without covering the flow strip.

Both keep the **flow strip** at the top, which is always visible. It shows the phone, the postbox and the PC, with each envelope travelling the line in its tier's colour, and it says when the PC last checked in.

Here's how it compares with the game and consumer interfaces it borrows from:

- **The wire and envelopes** work like a delivery route in a factory game: you can see where your request is.
- **The pulse ring** works like a party member's heartbeat in an MMO frame.
- **The PIN pad** shakes on a wrong guess and shows the tries left as a counter.
- **Haptics** fire on taps, refusals and Stop.
- **Sound** is short, original WebAudio tones, softer in Dock and woody in Orbit, with a mute the phone remembers.
- **Ripples and springs** give press feedback.
- **Accessibility:** under reduced motion, or "Motion: still", every animation stops. Contrast holds in both looks.

Whatever you type survives the redraws that answers from the PC cause. The end-to-end run caught that bug, and it's fixed.

## Run it

```bash
# on a server (or your PC, for a test): the postbox
python modules/pocket/pocket.py relay --port 8790            # or upload relay/relay.php + relay/.htaccess
# on your PC, with Derpy Home running (derpy start):
python modules/pocket/pocket.py pair --relay https://POSTBOX --app https://APP-PAGE/
python modules/pocket/pocket.py run  --relay https://POSTBOX
python modules/pocket/pocket.py devices | revoke DEVICE
```

The app is the static folder [`app/`](app/). Serve it over HTTPS (or `localhost`) and add it to your phone's Home Screen. It's an installable web app, so there's no app store. A store app could wrap the same folder later, through the Tauri shell that [Derpy Desktop](../desktop/README.md) already uses.

## Checks

- `python test_pocket.py` runs 22 checks: the seal and its vectors, bit flipping, the postbox's refusals, caps and expiry, the PHP postbox under 180 requests at once, every tier, PIN lockout, replay and the clock window, argv slots (never a shell), field picking, the PC's yes at pairing, and stale rows. It then runs the 19 deliberate breaks in [`mutants.csv`](mutants.csv), all caught.
- `node test_seal.mjs` checks that the phone's WebCrypto seal matches the PC's, byte for byte.
- `node e2e.mjs [--php] [--shots DIR]` runs a real Derpy Home in temporary folders, with one planned file and the little door installed on an empty test folder, plus a postbox, the bridge and the app in a phone-sized Chromium. It pairs from the link, then: Glance, a wrong PIN and then the right one (the approval lands in `mapping.csv` with the meaning typed on the phone), Talk, a note, a small file, Stop, Orbit, and a locked phone. It also checks that the postbox's database never holds a readable word. Results: 19 of 19 with the Python postbox and 18 of 18 with the PHP one (the plaintext check needs the Python postbox's file).
- `node e2e-demo.mjs` walks the demo PC.

## Not yet

- A real phone, PC and hosted postbox: the box agents' run, after our human's sign-off.
- Push notifications when the app is closed: the ntfy row, or Web Push.
- Fingerprint in place of the PIN, through the platform authenticator (the passkey work in the approvals draft).
- Team talk needs the computers linked (`derpy connect`). Until then the phone shows the PC's own reason.
- Big files go through the PC. The postbox stops at 32 KB a file by design.
- A review by another model family.
