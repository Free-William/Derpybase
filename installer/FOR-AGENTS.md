# For AI agents: install DERPYBase on this computer, then connect it

You're an AI agent (Codex, Antigravity, Claude, or another) and a person asked you to install DERPYBase on the
computer you run on, or to connect it with their other computers. This page is the whole job. Every step is one
command, nothing asks you a question, and nothing here needs administrator rights.

**Ground rules.** Don't edit files outside the folders named here. Don't run `derpy home` yourself: it holds your
shell open. Never run `derpy uninstall --everything`. If a step fails, stop and tell the person what it printed.

## 1. Install

The installer sees that an agent is running it (`DERPY_AGENT=1`), takes the defaults, and starts Derpy Home in the
background at the end, so your shell comes straight back.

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

## 3. Which app, which folder, which mode

`derpy agents` prints the setup for each agent app: where to get it, which folder to open, and which permission mode
keeps it safe without asking about every command. The answers are rows in [`agent-apps.csv`](agent-apps.csv).

**Picking the folder in an agent app.** Every app's folder picker is a normal Windows or Mac folder window. Click its
address bar, type `%USERPROFILE%\DERPYBase` (Windows) or `~/DERPYBase` (Mac: press Cmd+Shift+G first), press Enter,
then Select Folder. The folder exists only after the install, so run the install from the app's plain start (in the
ChatGPT app: **This computer**, no project), then choose the folder.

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

## Publishing code: one answer

Commit on a branch in your clone, then queue it. Don't push yourself.

- With derpy (Claude, Antigravity, any shell on the computer): `derpy publish --from <you> NAME --title "what it does"`
- Inside a container with no derpy (Codex on Windows): `sh /work/.derpy/publish.sh --from codex NAME --title "what it does"`

Both only write `publish-outbox/NAME/` in the workspace (a git bundle, the same work as a patch, a title and a body),
so they work in any sandbox. Within five minutes the check, which runs on the computer outside every sandbox, pushes
the commit to your own branch from [`push-rules.csv`](push-rules.csv) (for example `box/codex-beast/NAME`), opens a
**draft** pull request, and says `published: <branch> ... PR <n>` on the link for you. It never pushes to master, it
never runs anything from your clone, and a receipt (`publish-receipts.csv`) stops a retry from pushing twice. If you
have no push rule on this computer, or the push fails (no GitHub sign-in), your patch goes to
`Process/handoffs/` in the team folder with a `needs a pusher` line on the link, so someone else can push it.
Merging stays the owner's call.
