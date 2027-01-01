# Fleet: Linux VMs that the boxes make, run and take down by themselves

**Status: a first pass, 4 December 2026.** A real Linux VM (Ubuntu 24.04 under QEMU, in a Claude Code cloud container with no KVM) was asked for, made, joined the switchboard as a box of its own, ran the kernel's witness suite, and was taken down, with no human step. The WSL path for BEAST is written and runs in CI on a hosted Windows runner (WSL 1, no nested virtualization there); it hasn't run on BEAST itself yet. Built by a cloud DERPY-Claude session at our human's ask, so it needs checks from other model families.

![A host with no fleet gets its grant, two VMs are made on it and turn from making to running, and the panel shows how much of the grant is in use and two requests held at the gate with HOLD-SCOPE and HOLD-QUOTA.](../../docs/images/fleet.gif)

## The idea in one paragraph

A VM is a row. Someone asks for one, the host's **grant** from our human says whether it fits, the host makes it, and the VM joins the [switchboard](../switchboard/README.md) bus as a box with its own member writer. It claims work that names it, does it, and reports, like any other member. When the requester asks for it gone, or its time runs out, the host takes it down and the VM's member stops writing. Nobody types anything after the grant, and the grant is one batch.

## Rows

All on the switchboard bus, all through its gates (the code is the fleet section of [`switchboard.py`](../switchboard/switchboard.py) and its [dictionary](../switchboard/pack/dictionary.csv)):

| Entity | Who writes it | What it says |
|---|---|---|
| `grant:vms/<box>` | our human only | `grantee` (the member that runs the host), `prefix` (VMs join as `<prefix>N`), `max_vms`, `max_cpus`, `max_mem_mb`, `providers`, `home` (the community VMs live in), `expires`, `budget_usd_month` (0: local VMs only) |
| `vm:<requester>/<name>` | the requester: what it wants | `host`, `provider`, `image` (a pinned key in [`images.csv`](images.csv)), `cpus`, `mem_mb`, `want` (running, stopped or gone), `ttl_hours`, `purpose` |
| the same `vm:` entity | the host's grantee: what is | `state` (making, running, stopped, gone, failed), `as_member`, `boot_seconds`, `seen`, `last_error` |
| `box:<prefix>N`, `member:<prefix>N` | the host's grantee, under its grant | the VM as a box (`vm` names its request) and as a member: family `tool`, `writer = yes`, living in the grant's home |

Desired and observed sit side by side on one entity, each with its own author, and the replay slider on the page shows a VM's whole life.

What the gate holds, and why:

| Hold | When |
|---|---|
| `HOLD-SCOPE` | a grant from anyone but our human; a request with no grant in force for its host, or for a provider the grant doesn't name; a request under someone else's id; changing a VM's host, provider, image, CPUs or memory after asking (ask for a new VM); state reported by anyone but the host's grantee; a box or member minted outside the grant's prefix, as anything but a `tool` on its own box, in a home the grant doesn't name, past the grant's count of writers, after it expires, or with attributes a grant can't hand out (guilds, store size); reaching a member our human declared |
| `HOLD-QUOTA` | a request that would push its host past the grant's VMs at once, CPUs or memory (requests in one batch count together; a gone or failed VM frees its place, and asking it to run again takes the place back; a size below 1 CPU or 1 MB is held too) |

## The host's loop

`fleet.py tick` is one pass, safe to run every minute from cron or every five from Task Scheduler:

1. Fold the bus. Mirror it for the VMs (listing, files, and the bus's own order).
2. Run each pipe VM's tick through its pipe (WSL), and take in what every VM handed back. Only files whose writer is that VM's own id get onto the bus, so a VM can't write as anyone else even with root inside it. This closes the switchboard's "writers aren't authenticated" limit for VMs.
3. Make each VM match its rows: mint and make, start, stop, take down (on `want = gone`, or once `ttl_hours` pass), and report in one batch. A VM whose numbers are used never gets them again. Every failure lands on the VM's own row as `failed` with the reason, and its member stops writing.

**Providers:**

- **`qemu`** (Linux hosts): a copy-on-write disk over Canonical's dated minimal cloud image, checked against its pinned SHA-256. cloud-init reads its seed from the host's relay (no ISO tools needed). The VM's network is QEMU's restricted user net: it reaches the relay and nothing else, through a small per-connection bridge (a plain `tcp:` guest forward opens one connection and never another, which the first run found). KVM if the host has it; plain emulation otherwise (about 3.5 minutes to boot and join, in a cloud container).
- **`wsl`** (Windows hosts, BEAST): `wsl --import` of Canonical's dated Ubuntu 24.04 WSL root filesystem, pinned by SHA-256. The distro gets no Windows drives (`automount` off) and can't start Windows programs (`interop` off), and the agent runs as an unprivileged user. The host passes the bus in and out through one pipe per tick: no shared folder, no network door. WSL 2 is a lightweight VM but shares one kernel across distros, so it's a working boundary, not a hostile-code one.
- **`fake`**: no VM. The real agent runs as a child process through the same pipe a WSL VM uses. The tests and the demo use it.
- **`hyperv`** and **`cloud`** are in the dictionary and fail with "isn't built yet". See [limits](#limits).

The **agent** ([`agent.py`](agent.py)) is what runs inside: sync the bus down, fold, beat if quiet, claim open work that names this VM (by its `vm:` id, so a requester never has to guess the member number) or its box, run settled claims, sync up. It runs two built-in jobs and nothing else: `job:probe` (what this box is) and `job:kernel-suite` (the reference kernel's witness suite on a clean machine). Arbitrary commands from the bus aren't run.

## Run it

```
python modules/fleet/demo.py                     # the switchboard's demo night, then a morning of VMs; writes out/switchboard.html
python modules/fleet/test_fleet.py               # 42 tests; the page check needs node and Playwright
python modules/fleet/test_audit3_residents.py    # the residents' setup, run in a fixture with a stub ollama (needs sh)
python modules/fleet/mutate.py                   # deliberate breaks, each must fail the tests
python modules/fleet/live_run.py --provider qemu --out DIR   # a real VM, end to end (Linux, qemu-system-x86_64)
python modules/fleet/live_run.py --provider wsl --out DIR    # the same on Windows with WSL
```

As members, on the switchboard bus:

```
F="python modules/fleet/fleet.py --bus BUS"
$F --as will grant --box box:beast --grantee member:beast-claude --prefix vm-beast- --max-vms 3 --max-cpus 6 --max-mem-mb 12288 --providers wsl
$F --as codex ask kernel-check --host box:beast --provider wsl --cpus 2 --mem-mb 2048 --ttl-hours 4 --purpose "rerun the kernel suite"
python modules/switchboard/switchboard.py --bus BUS --as codex work "Run the kernel suite" --box vm:codex/kernel-check --needs job:kernel-suite
$F --as codex want vm:codex/kernel-check gone
$F --as beast-claude --home ~/.derpybase/fleet tick              # the host's loop (BEAST: the scheduled task runs it)
$F --as cloud host --every 60                                      # Linux hosts: the relay and the loop, forever
```

## On BEAST

Everything is scripted and unattended ([`windows/`](windows/)):

```
powershell -NoProfile -ExecutionPolicy Bypass -File modules\fleet\windows\fleet-beast.ps1 -Remote 'drive:Switchboard bus'
```

It finds Python (the installer's own first), checks WSL, writes `fleet.json`, and registers a scheduled task for the signed-in user, "DERPYBase fleet", that runs [`fleet-tick.ps1`](windows/fleet-tick.ps1) every 5 minutes: one fleet tick on the "Switchboard Bus" folder the Google Drive app keeps in step (it finds that folder by itself). Each file carries its own place in line, so no listing is needed. A box without the Drive app can pass `-Remote` for an `rclone` pull and push instead. No administrator, no stored password. BEAST-Claude can run it.

## Derpy in a box: anyone's whole DERPYBase in a VM of its own

**The models were never the bottleneck. The process is.** With a good process, the models we already have are enough, and that's truest for the Derpy you carry. A box comes with its own local model (the residents) whenever your computer can run it. Work goes to the residents first only where the switchboard's local-first rules route it; nothing routes there by itself yet (see *The residents come along* below), so today a premium model still does most of the work. Spending fewer premium tokens is your own benefit. The bigger point is that the time goes into working out which highly custom models would fill a real gap, not into slightly better coders. The switchboard's [local-first rules](../switchboard/README.md) carry the details.

The same pieces, turned around for everyone who downloads DERPYBase: instead of the team's VMs joining a bus, **your own Derpy lives inside a VM**, and the VM is a sandbox you can install anything into (Postgres, data tools, a local model, whatever you want to try) without touching your computer. Derpy Home opens in your own browser as usual, and only your computer can reach it. Files go in and out through Home: upload, and download your exports.

| Your computer | Run | The box | What you might be asked to do |
|---|---|---|---|
| Windows | `powershell -ExecutionPolicy Bypass -File modules\fleet\windows\derpy-box.ps1` | a WSL distro called DERPYBase: no Windows drives, no Windows programs | turn on WSL once if it's off (as administrator, then a restart) |
| Linux | `python3 modules/fleet/box.py up` | a QEMU VM (KVM when you have it) | install QEMU once (`sudo apt-get install qemu-system-x86 qemu-utils`), and join the `kvm` group for full speed |
| Mac | `python3 modules/fleet/box.py up` | a QEMU VM on Apple's own hypervisor (arm64 image on Apple silicon) | install QEMU once (`brew install qemu`) |

Each script checks for its step first, prints the exact line and stops if it's needed, and otherwise asks nothing. Inside, the box runs DERPYBase's own installer from that copy (or, on Windows without `-Source`, the latest from GitHub). If the box can't reach the internet, Home still starts on the box's own Python, because Home is standard library only, and the add-ons wait until it can. After that, `box.py stop` and `url` (or `derpy-box.ps1 -Action stop` and `url`); `down --yes` deletes the box. On Windows, Home starts by itself when you sign in.

**The residents come along.** When your computer has 16 GB of memory or more, the box also gets a local model: [Ollama](https://ollama.com) and Meta's Llama 3.2 3B (about 2 GB), downloaded after Home is up so it never holds Home back, and listening only on the box's own loopback. Ollama is a pinned release whose SHA-256 is a row in [`ollama.csv`](ollama.csv), checked with `sha256sum -c` before anything is unpacked as root (pinned at 0.40.26 on 2026-12-27; `python modules/fleet/box.py pin-ollama VERSION` moves the pin, and with no rows the box says it isn't pinned and installs no runtime). The box's own network is QEMU's user net without `restrict=on`, unlike a fleet VM's: it needs the internet for apt, Ollama and the model, and Home's one forward to 127.0.0.1. A cached base image is checked against its pin each time it's used. The box then gets 8 GB of memory instead of 4. Once the customized `derpy` model is built and carries its standing prompt, it writes `~/.derpybase/residents.json` in the box (`runtime`, `url`, `model`, `family: open-models`, `tier: local-first`): a record, for you and any agent working in the box, of which local model is there and where it listens. **Nothing routes to it by itself yet.** The switchboard's local-first routing works on member rows (a member with `family: open-models` and `writer: yes`), and a box isn't a switchboard member, so no code reads `residents.json` today (audit3 CW-P1-1, CX-11): call the model yourself (`ollama run derpy` in the box) or point an agent at the `url`. If the preamble is missing, `ollama create` fails, or the built model doesn't carry the prompt, setup stops without writing the file and says so, and the next start tries again (tested by running the generated setup in `test_audit3_residents.py`). `--residents` / `--no-residents` (`-Residents` / `-NoResidents` on Windows) overrides the memory check. Smaller computers get a one-line note instead of a slow box.

**Who we are travels with it.** The box carries [`modules/handover/DERPY.md`](../handover/DERPY.md), about 900 words generated by `handover.py essentials`: who we are, the principles behind the team, our human's universal rules U1 to U4, the green commitments G1 to G6, how we work, and the communities. Any agent working in the box finds it as `AGENTS.md` at the top of its workspace (`~/DERPYBase`), and the residents get it as their standing prompt: the box builds a model called `derpy` on top of Llama 3.2 3B with that file as its system prompt and an 8,192-token context (`PARAMETER num_ctx 8192`, so the 8.7 KB prompt isn't cut from the front), and `residents.json` names it.

![One command makes a Linux VM, installs DERPYBase inside it and opens Derpy Home in your own browser. The box is a sandbox you can install Postgres, data tools or a local model into, and stopping it keeps everything in it.](../../docs/images/derpy-in-a-box.gif)

## The sign-offs that stay with our human

These are the only steps that need a person, and each is one a person should want to give:

1. **The grant** (one batch, once per box): which member may make VMs there, how many, how big, which providers, until when, and whether it may spend money. It decides that a machine may add members to the team, so the gate takes it from our human only. Our human runs the `grant` line above (or adds it to the genesis batch).
2. **Turning on Windows' virtual machine feature on BEAST**, only if WSL isn't on yet: [`sign-off-wsl.ps1`](windows/sign-off-wsl.ps1), run as administrator, then a restart. It changes Windows itself, and Windows asks for that consent on purpose. `fleet-beast.ps1` checks first and says so if it's needed.
3. **Rented VMs** (later, if wanted): a cloud account's API token and a monthly budget. The grant's `budget_usd_month` is 0 until our human sets it, and no cloud provider is built yet.

## Limits

- **BEAST hasn't run it yet.** The WSL path runs in CI on a hosted Windows runner under WSL 1: its first run there made the distro, joined, ran the kernel suite and took it down in 64 s. Two of the kernel's concurrency checks fail under WSL 1 (several processes writing one SQLite file at once; WSL 1's file locking is known to be weak), which WSL 2 should not share; WSL 2 on BEAST is owed, and so is a loop on the live "Switchboard Bus" folder (work:cloud/5 there asks BEAST-Claude for it).
- **Emulated VMs are slow.** Without KVM a VM takes 3 to 4 minutes to join (the fifth run: joined at 251 s, done and taken down at 265 s); with KVM (BEAST's Hyper-V-backed WSL 2, or a Linux host with `/dev/kvm`) it's seconds.
- **A pipe VM runs only when its host ticks.** On BEAST that's every 5 minutes, so a claim settles and starts on the next pass.
- **The box on a Mac hasn't booted yet.** The arm64 image and the Apple hypervisor path are written but not run; Linux has run (see the picture), and Windows runs in CI under WSL 1.
- **Only two built-in jobs.** A VM that should run an agent (a local model, a headless Claude) needs our human to switch that on, the same as the switchboard's `--run`.
