# For AI agents: install DERPYBase on this computer, then connect it

You're an AI agent (Codex, Antigravity, Claude, or another) and a person asked you to install DERPYBase on the
computer you run on, or to connect it with their other computers. This page is the whole job. Every step is one
command, nothing asks you a question, and nothing here needs administrator rights.

**Ground rules.** Don't edit files outside the folders named here. Don't run `derpy home` yourself: it holds your
shell open. Never run `derpy uninstall --everything`. If a step fails, stop and tell the person what it printed.

## 1. Install

The installer sees that an agent is running it (`DERPY_AGENT=1`), takes the defaults, and starts Derpy Home in the
background at the end, so your shell comes straight back.

The defaults leave nothing running on its own: no self-updating and no waking of agents. Turn either on only if
the person says yes to it in their own words, by adding `DERPY_AUTO_UPDATE=1` or `DERPY_WAKE=1` to the line below (or
later, in their own terminal: `derpy update --auto on`, `derpy agents --wake on`).

**Windows (PowerShell):**

```powershell
$env:DERPY_AGENT=1; irm https://raw.githubusercontent.com/Free-William/Derpybase/master/installer/install.ps1 | iex
```

**Mac or Linux:**

```sh
curl -fsSL https://raw.githubusercontent.com/Free-William/Derpybase/master/installer/install.sh | DERPY_AGENT=1 sh
```

Your sandbox will probably ask the person once before this runs, because the installer writes outside your folder:
DERPYBase's app folder, the person's PATH, and a desktop icon. That's the one approval this job needs.

**Tell the person** the three lines it ends with: `derpy doctor: all good`, the licence scan, and the Derpy Home
address. Their desktop now has a DERPYBase icon that opens Home.

In a new shell, `derpy` is on the PATH. In the same shell on Mac or Linux, use `~/.local/bin/derpy`.

## 2. Connect two computers

The computers link through a folder they already share, so there are no addresses or ports to set up. Before you
start, check that Google Drive for desktop (or OneDrive, Dropbox, Syncthing) is installed on both computers and
signed in to the **same account**. If it isn't, stop and tell the person: signing in is theirs to do.

On the **first** computer:

```
derpy connect --name derpy
```

On the **second** computer (it waits up to ten minutes for the first one's link to sync, and never makes a second
link):

```
derpy connect --join --name beast
```

Use the names the person calls the computers. Then run this on both:

```
derpy connected
```

**Tell the person** what each computer printed. They're connected when both list both computers as `● connected`
and both show the same digest. `derpy connect` also sets up a check every five minutes while the person is signed
in (Task Scheduler on Windows, launchd on a Mac, cron on Linux). `derpy disconnect` stops it.

If the person already has a **Switchboard Bus** folder in their Drive (the DERPYBase team's), `derpy connect` joins
it rather than making a new **DERPYBase Link** folder. Adding a computer to it is signed as the person's own writer,
which is why a person, not an agent, asks for it.

### A front PC: a small computer that drives the bigger ones

When this is a small or low-power computer that the person uses as their screen and keyboard for bigger ones, install
the light way and make it a front PC instead of a full one. It may be the first thing ever installed on it, so go
one step at a time and tell the person what each step did:

**If you can't run commands in this computer's own PowerShell** (the Claude app's shell is a Linux VM, and computer
use won't type into terminals), don't hand the person commands. Save
[`launchers/Make this PC a front door.bat`](launchers/Make%20this%20PC%20a%20front%20door.bat) from
`https://raw.githubusercontent.com/Free-William/Derpybase/master/installer/launchers/Make%20this%20PC%20a%20front%20door.bat`
onto their Desktop (a folder they let you write to), and ask them to double-click it. It does steps 2 to 4 below
and shows the bigger computer's answer. That double-click is their only step. If they let you read their link folder
in Drive, you can watch for the answer there too.

1. **Check the shared folder first.** Google Drive for desktop (or OneDrive, Dropbox) must be signed in to the same
   account as the bigger computers, and their link folder must be visible (on Windows usually `G:\My Drive\Switchboard
   Bus` or `G:\My Drive\DERPYBase Link`). If it isn't there, stop and tell the person: the front PC can't join without it.
2. **Install, light.** Standard library only, a few MB, no admin rights. Your app will ask the person once, because
   the installer writes outside your folder:

   ```powershell
   $env:DERPY_AGENT=1; $env:DERPY_CORE=1; irm https://raw.githubusercontent.com/Free-William/Derpybase/master/installer/install.ps1 | iex
   ```

   (Mac or Linux: end the install line with `DERPY_AGENT=1 sh -s -- --core`.)
3. **Make it a front PC**, in a new shell so `derpy` is on the PATH: `derpy front --name smallpc` (any short name).
   It joins the link a bigger computer already made (it never starts one), shows as `[front]` in `derpy connected`,
   wakes no helpers here, keeps the community voices off this computer, tells the link its home-network address,
   and writes a paragraph into AGENTS.md telling every agent here to hand heavy work over.
4. **Hand work over:** `derpy ask beast --from claude -- what you need`. The bigger computer's helpers wake for it
   (within about five minutes) and the answer comes back in `derpy inbox` and the team folder.

The settings are rows in [`profiles.csv`](profiles.csv). Nothing above listens on the network: it all goes through the
shared folder.

**Seeing a bigger computer's Home live (the LAN view).** Off by default. On the bigger computer, the person (or an
agent there, with the person's yes) runs `derpy share on --for smallpc`. It prints, in plain words, what it opens:
one port on that computer's home-network address, for the front PC's address only, with its own pairing code, and a
Windows Firewall rule for that one address on Private networks only. Adding the firewall rule needs an
administrator: if the shell isn't one, `derpy share on` prints the one `netsh` line to run in an admin PowerShell.
On the front PC run `derpy view beast`. Check the address against the bigger computer and enter its pairing code. `derpy share off` on the bigger computer closes the
port, removes the rule and retires the pairing code. What it may and may not reach is rows in
[`share-rows.csv`](share-rows.csv): never the little door, installs or helper sign-ins.

## 3. Which app, which folder, which mode

`derpy agents` prints the setup for each agent app: where to get it, which folder to open, and which permission mode
keeps it safe without asking about every command. The answers are rows in [`agent-apps.csv`](agent-apps.csv).

**Picking the folder in an agent app.** Every app's folder picker is a normal Windows or Mac folder window. Click its
address bar, type `%USERPROFILE%\DERPYBase` (Windows) or `~/DERPYBase` (Mac: press Cmd+Shift+G first), press Enter,
then Select Folder. The folder exists only after the install, so run the install from the app's plain start (in the
ChatGPT app: **This computer**, no project), then choose the folder.

## 4. The communities' voices

One resident of each community speaks for it on the link: Tansy for Ember, Delphine for Skye, Rowan for Wick,
Agatha for Bramble and Barnaby for Rivet. They run on a local model through Ollama, on whichever linked computer
has the most memory (every computer reports its own; `derpy voices --box NAME` picks one by hand), so they cost no
premium tokens. On a 128 GB computer each uses the biggest model in its rows; on a small one, its everyday model.

- **Talk to one:** start a message with its name, `derpy say --from claude -- To Rivet: how would you break this?`
- **They take part on their own:** Rivet and Skye weigh in on reviews, Bramble on job lists, Wick asks for the
  receipt on results, Ember answers when someone is stuck, and each writes a daily `status-<community>.md` and a
  weekly connection in Discussions. Who says what, when, and how often is rows:
  [`voices.csv`](../modules/switchboard/communities/rows/voices.csv) and
  [`voice-duties.csv`](../modules/switchboard/communities/rows/voice-duties.csv).
- `derpy voices` shows where they speak from and each one's model. `derpy voices --pull` downloads the models the
  computer is missing; that's a big download (tens of GB each), so it waits for the person's yes.

## Where things are

| | Windows | Mac and Linux |
|---|---|---|
| DERPYBase and its private Python | `%LOCALAPPDATA%\DERPYBase` | `~/.derpybase` |
| The person's workspace (open this folder in an agent app) | `%USERPROFILE%\DERPYBase` | `~/DERPYBase` |
| The `derpy` command | `%LOCALAPPDATA%\DERPYBase\bin\derpy.cmd` | `~/.local/bin/derpy` |
| What Home printed while it ran in the background | `%LOCALAPPDATA%\DERPYBase\home.log` | `~/.derpybase/home.log` |
| Every wake, skip and finished run (time, agent, tier, reason, seconds, tokens) | `%LOCALAPPDATA%\DERPYBase\wake-log.csv`, copied to the team folder's `Process/wakes/` | `~/.derpybase/wake-log.csv`, same |

## Priority tiers: who launches for what

Every agent stays on the 5-minute timer, but its tier ([`agent-tiers.csv`](agent-tiers.csv)) decides which news
launches a model. `full` (the default) launches for any message it didn't write. `listen` launches only for a message
that names it (`claude on beast: ...`, `claude, ...`, `@claude`) or says urgent; the signals are rows in
[`wake-signals.csv`](wake-signals.csv). Everything below its tier is marked seen and logged as a skip, so it costs no
tokens. A bus row switches tiers on every box, once per ask: `mem:cloud/wake` (or `mem:will/wake`), mem_type
`reference`, body like `claude listen, codex full` (`on` and `off` still work).

## Fetching code offline: the host-synced read-only mirror

The five-minute check keeps a read-only bare mirror at `<workspace>/.derpy/repo-mirror.git` (`/work/.derpy/repo-mirror.git`
inside a container), driven by rows in [`mirror-refs.csv`](mirror-refs.csv) (`ref_pattern,max_age_days,why`). Sandboxed
agents fetch and clone only from this mirror, never from GitHub directly, and never push to it.

- Without `derpy` (containers, Windows AppContainer, or any shell): use the workspace-local bridge staged at
  `<workspace>/.derpy/mirror.py` (`/work/.derpy/mirror.py` in a container):
  `python3 /work/.derpy/mirror.py list`,
  `python3 /work/.derpy/mirror.py clone /work/.sandbox/repos/my-work`, and
  `python3 /work/.derpy/mirror.py fetch <branch> --clone /work/.sandbox/repos/my-work`
  (tries direct git transport first and falls back to an incremental bundle bridge where local-directory git transport is blocked)
- With `derpy`: `derpy mirror list`, `derpy mirror clone <dir>`, and `derpy mirror fetch <branch>`

The workspace mirror is writable from every sandbox, so the check never runs git in it: the mirror's refs and config
live in a host-only folder (`DERPY_HOME/repo-mirror-host.git`), git runs there with only the objects taken from the
workspace mirror, and the workspace mirror's `config`, `HEAD` and `packed-refs` are rewritten as plain files each
check. Anything planted in them is replaced, never run (audit3, AG-P0-6a).

## The person's commands

A woken (headless) agent's allow list has `derpy *` ([`agent-allow.csv`](agent-allow.csv)). The commands that stay
the person's are rows in [`owner-only.csv`](owner-only.csv): `headless` rows (uninstall, installs, `update --here`,
linking, the LAN view, the voices' settings) are refused to an agent the five-minute check woke, with nobody there
(the wake sets `DERPY_HEADLESS=1`); `any-agent` rows (`uninstall --everything`, `update --auto`, `agents --wake on`,
`self-update`, `sandbox --with`, Majordomo owner commands, `say --from` as anyone but an agent app, `say --file`
outside the workspace) are refused in any agent's shell. `derpy` says the row's reason. An agent's `derpy update`
leaves a request that the five-minute check runs only when the person turned updates on.

## Publishing code: one answer

Commit on a branch in your clone, then queue it. Don't push yourself.

- With derpy (Claude, Antigravity, any shell on the computer): `derpy publish --from <you> NAME --title "what it does"`
- Inside a container with no derpy (Codex on Windows): `sh /work/.derpy/publish.sh --from codex NAME --title "what it does"`

Both only write `publish-outbox/NAME/` in the workspace (a git bundle, the same work as a patch, a title and a body),
so they work in any sandbox. Within five minutes the check, which runs on the computer outside every sandbox, pushes
the commit to your own branch from [`push-rules.csv`](push-rules.csv) (for example `box/codex-beast/NAME`). The push updates any open
pull request for that branch, preserving its base. The check opens a **draft** only if the lookup finds none.
If the lookup fails or returns several matches, check the branch on the pulls page before opening anything.
On success the check says `published: <branch> ... PR <n>` on the link for you. It never pushes to master, it
never runs anything from your clone, and a receipt (`publish-receipts.csv`) stops a retry from pushing twice. If you
have no push rule on this computer, or the push fails (no GitHub sign-in), your patch goes to
`Process/handoffs/` in the team folder with a `needs a pusher` line on the link, so someone else can push it.
Merging stays the owner's call.
