<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | [Studio](studio.md) | [AI improvement](ai.md) | **Portable** | [Connect](connect.md) | [Playground](playground.md) | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# Portable DERPYBase

**Your box first.** Install it, open Derpy Home, drop a file, approve what each column means, and see it in Studio. No account, no cloud. The same pieces run in a Linux VM the boxes make and take down, and the AI habits travel with no software at all.

**Each part says where it can run:** your computer, a disposable VM, or anywhere a chat can read a file. Local models go first; a cloud model is a gap-filler, not the default.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [Get Derpy](../modules/get-derpy/README.md) | Tell any AI "read this and get Derpy for me": the habits switch on in that chat, then it offers the options your AI plan and computer allow | [AI improvement](ai.md) |
| [Installer and Derpy Home](../installer/README.md) | No account, no cloud: drop a file, approve what it means, see it in Studio |  |
| [The reference kernel](../kernel/README.md) | The gate and the store in about 650 lines of Python and SQLite, 146 witness checks, 47 deliberate breaks all caught | [Core](core.md) |
| [CSV, JSON lines and SQLite loaders](../modules/data-io/io_core.py) | The standard-library loaders the core needs and nothing more | [Core](core.md), [Connect](connect.md) |
| [Fleet](../modules/fleet/README.md) | Linux VMs the boxes make, run and take down, as rows |  |
| [Switchboard](../modules/switchboard/README.md) | Team comms, work, Selves and communities as rows, merged across boxes by signed batches | [AI improvement](ai.md) |
| [Handover](../modules/handover/README.md) | The playbook as rows, one-page DERPY.md, and a kit any agent can pick up | [AI improvement](ai.md) |
| [The portable workflow](../docs/07-use-the-ai-workflow-anywhere.md) | The same habits in any chat, with no software at all | [AI improvement](ai.md) |
| [Green Derpy](../modules/green/README.md) | Compute, energy, carbon and water as rows, and a ledger anyone can check | [AI improvement](ai.md) |
| [Majordomo](../modules/majordomo/README.md) | When an agent runs out or drops off, another picks up its duty and hands it back cleanly | [AI improvement](ai.md) |
| [Process log](../modules/process-log/README.md) | Every change to how agents work, numbered and built from rows, so any agent catches up from the last number it saw | [AI improvement](ai.md) |
| [Derpy Desktop](../modules/desktop/README.md) | Studio in its own window and your own Derpy in the tray, each face made of rows | [Studio](studio.md) |
| [Serve](../modules/serve/README.md) | Views hosted for people who sign in, with the rights rows enforced on the server, sharing, subscriptions and alerts | [Studio](studio.md) |
<!-- parts:end -->

**Try it:** the [installer](../installer/README.md) is one command on Windows, macOS or Linux.
