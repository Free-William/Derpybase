# Install DERPYBase (no AI agents needed)

<img src="home/derpy.png" width="96" align="right" alt="Derpy, the DERPYBase tiger">

One command, or one double-click, and DERPYBase runs on your own computer: Studio, the pipeline, the architecture, the BI modules and data in and out. No account, no cloud, no admin rights, no Python to install first. Nothing leaves your computer except the downloads listed below and the periodic GitHub update check described under [Five-minute check and automatic updates](#five-minute-check-and-automatic-updates).

**Mac or Linux:** open Terminal and paste

```sh
curl -fsSL https://raw.githubusercontent.com/Free-William/Derpybase/master/installer/install.sh | sh
```

**Windows:** open PowerShell and paste

```powershell
irm https://raw.githubusercontent.com/Free-William/Derpybase/master/installer/install.ps1 | iex
```

**Rather download something?** Grab the zip for your computer from the [latest release](https://github.com/Free-William/Derpybase/releases) (or the `DERPYBase-installers` artifact of the newest [installer run](https://github.com/Free-William/Derpybase/actions/workflows/installer.yml)), unzip it, and double-click **Install DERPYBase** inside. The launchers aren't signed yet, so the first time: on Windows, SmartScreen wants **More info**, then **Run anyway**; on a Mac, macOS 15 and later say it can't check the file, so open **System Settings > Privacy & Security**, scroll down and click **Open Anyway** (older macOS: right-click, **Open**). On a Mac the one-line command above skips all of that.

It asks two questions (both have sensible defaults, so pressing Return all the way is fine), then opens **Derpy Home** in your browser. Next time, type `derpy` in a terminal, or double-click DERPYBase: on your desktop and Start menu (Windows), in the Applications folder inside your home folder (Mac), or in your apps menu (Linux). If you close the window that runs it, the page says so and how to reopen it.

![Derpy says hello, then members.csv is planned: one proposed meaning per column and nothing loads. The first approve is stopped because five meanings are still first drafts; the second loads the rows and offers Studio and exports.](../docs/images/derpy-home.gif)

**What it leaves running: nothing, unless you say yes.** The install asks two questions, and both default to no. *Keep DERPYBase up to date by itself?* adds a check that runs every five minutes while you're signed in (Task Scheduler, launchd or cron, no administrator needed); every six hours it asks GitHub for the newest commit of the branch you installed from and, if there is one, updates in the background. *Let that check wake your AI helpers?* lets the same check wake the agent command lines it finds on this computer (Claude Code, Codex and the others in [`agent-apps.csv`](agent-apps.csv)) when there's news for them. Say no to both and no timer is added. Change your mind later with `derpy update --auto on|off` and `derpy agents --wake on|off`. For an install with nobody at the keyboard, `DERPY_AUTO_UPDATE=1` and `DERPY_WAKE=1` answer yes; `DERPY_NO_SCHEDULE=1` skips the timer whatever the answers. A copy installed before these questions keeps doing what it did until you reinstall or change it.

## Rather have your AI agent do it?

Tell Codex (in the ChatGPT app), Antigravity or Claude: *"Read installer/FOR-AGENTS.md from github.com/Free-William/Derpybase and do what it says on this computer."* [That page](FOR-AGENTS.md) is the whole job: the install asks the agent nothing, starts Derpy Home in the background so the agent's shell comes straight back, and ends with three lines for it to tell you. Your agent app will ask you once before it runs the installer, because the installer writes outside the agent's folder. That's the one approval it needs.

Not sure you want an install at all? *"Read GET-DERPY.md from github.com/Free-William/Derpybase and get Derpy for me"* turns the habits on in your chat first and lays out every option, smallest first ([`GET-DERPY.md`](../GET-DERPY.md)).

Not sure which agent app, which folder or which mode? `derpy agents` says, for each one ([`agent-apps.csv`](agent-apps.csv)).

## Five-minute check and automatic updates

Step 6 of both installers runs `derpy agents --setup`, which registers a user-level scheduled job running `derpy link-tick` every five minutes while you are signed in (Windows Task Scheduler, macOS `launchd`, or Linux `crontab`; no administrator rights needed) — even if you never run `derpy connect`. Set `DERPY_NO_SCHEDULE=1` before installing to skip the scheduled job, or remove it later with `derpy disconnect` or `derpy uninstall`.

For installs fetched from GitHub, `derpy link-tick` checks GitHub every six hours (`maybe_update`) for a newer commit on the installed branch — **`master` by default, not pinned to a release tag or digest** — and runs `derpy self-update` in the background when a newer commit appears, replacing the app folder while keeping your workspace and database. When computers are linked with `derpy connect`, it also honors update requests posted on the bus by the configured `update_from` writers (`will` and `cloud` by default). To turn automatic updates off, set `"auto_update": false` in `config.json` (copies installed with `--source` or from a release zip never auto-update).

## Connect your computers

`derpy connect` on one computer and `derpy connect --join` on the other link them through a folder they already share (Google Drive for desktop, OneDrive, Dropbox or Syncthing, signed in to the same account). Nothing listens on the network: each computer writes small hash-chained batch files into that folder, and each folds all of them through the kernel's gate, so both end with the same store. `derpy connected` lists the computers with a ● when they've checked in lately, plus a digest, and two computers are in step when their digests match. It keeps in step every five minutes while you're signed in (Task Scheduler, launchd or cron, no administrator needed). `derpy disconnect` stops it. Where it looks for a shared folder is rows in [`link-places.csv`](link-places.csv). The bus itself is the [Switchboard](../modules/switchboard/README.md).

**A small PC as the front door.** On a low-power computer that's mostly your screen and keyboard for the bigger ones, install with `-Core` (a few MB, no data tools) and run `derpy front`. It joins the link, shows as `[front]`, wakes no helpers of its own, and hands heavy work to a bigger computer with `derpy ask beast -- what you need`: that computer's helpers wake for it and the answer comes back in `derpy inbox`. Still nothing listens on the network. Settings: [`profiles.csv`](profiles.csv).

**Seeing the big computer live from the small one** is the LAN view, off until you ask for it: `derpy share on --for smallpc` on the big computer opens one port, for that one address on your home network, with its own pairing code and a firewall rule for that address on Private networks only. `derpy view beast` on the small PC opens it, and `derpy share off` closes it all. It says what it opens before it opens it; the limits are rows in [`share-rows.csv`](share-rows.csv).

## Rather keep it in a sandbox?

Derpy can live inside a Linux VM of its own, so everything it installs (and anything you try alongside it) stays in there: [Derpy in a box](../modules/fleet/README.md#derpy-in-a-box-anyones-whole-derpybase-in-a-vm-of-its-own). One script per computer; Home still opens in your browser.

## What Derpy Home does

| | |
|---|---|
| **Explore** | A tile for every piece this copy has (a piece appears as soon as it's on master): Studio, the whole road, the whole architecture, the tower, patient journeys, the BI modules, data in and out, apps made of rows. Each opens in its own tab and runs in your browser. Studio, the pipeline and the architecture have **Rebuild from rows**, which regenerates the page from the kernel. |
| **Your data** | Drop a CSV, Excel, Parquet, JSON lines or SQLite file. Derpy drafts a meaning for every column and marks each one *proposed*. Edit the meanings, tick the columns you approve, and load: the kernel's gate admits what fits and holds what doesn't (a blank, a code it hasn't seen) with its reason. Then send your store out to Excel, CSV with CSVW sidecars, Parquet, SQLite or Postgres. Every export is read back and its totals checked. |
| **Demos and BI** | Start your private Postgres, run the whole data road (five invented sources, one gate, every target read back), or build a Tableau workbook from rows (the invented Heronwood warehouse with folders, drill paths and meanings in order; open the `.twb` with Tableau Desktop). |
| **Badges** | Nine of them. Purely for bragging rights. |

![Your data: every column proposed until you approve it, the blank held, the export read back](../docs/images/installer-your-data.png)

Derpy Home listens only on `127.0.0.1`, refuses requests for any other host name, and needs a token (made once, then saved in `config.json` so a bookmarked Home keeps working; delete that line to get a new one). Closing the terminal closes it.

## The two questions

| Option | Adds | Default |
|---|---|---|
| **Data tools** (`everything`) | DuckDB, Arrow/Parquet, Excel, dlt, the Singer SDK: about 150 MB | yes |
| **Postgres** (`postgres`) | A private PostgreSQL 16 that only this computer can reach, for the Tableau demo and Postgres exports: about 60 MB, no admin rights, no Docker | no |

Without either, DERPYBase runs on the Python standard library alone: every page, bring in CSV/JSON lines/SQLite, send out CSV/SQLite.

## What gets downloaded, and why each licence is fine

The installer follows the rule data in and out set ([doc 20](../docs/20-data-in-and-out.md)): a tool's licence decides how close it gets. Every package is a row in [`packages.csv`](packages.csv), and [`extras.py`](extras.py) checks each one with the same `io_core.license_ok()` that guards [`connectors.csv`](../modules/data-io/connectors.csv). Where a package has a row there, both files must agree on its licence. GPL and ELv2 tools (Sling, Airbyte's connectors) can't pass, so they're never installed. After installing, `extras.py --scan` reads the licence of every distribution in the environment, transitive ones included, and fails on GPL, AGPL, ELv2, SSPL or BUSL; the installer workflow runs it on all three systems.

| Download | Licence | From | Why |
|---|---|---|---|
| uv (only if you don't have it) | MIT or Apache-2.0 | astral.sh | Fetches Python and the packages |
| Python 3.12 | PSF-2.0 | python-build-standalone, through uv | A private Python; yours is left alone. 3.12 because pgserver's wheels stop there |
| DERPYBase | Apache-2.0 | github.com/Free-William/Derpybase | This repository |
| `duckdb` | MIT | PyPI | Parquet without pyarrow, and dlt's local warehouse |
| `pyarrow` | Apache-2.0 | PyPI | Parquet and Arrow in and out |
| `openpyxl` | MIT | PyPI | Excel in and out |
| `dlt[duckdb]` | Apache-2.0 | PyPI | dlt pipelines in, any dlt destination out |
| `singer-sdk` | Apache-2.0 | PyPI | The demo's provider-directory tap, run as its own process |
| `pgserver` (Postgres option) | Apache-2.0, ships PostgreSQL (PostgreSQL License) | PyPI | `initdb`, `pg_ctl` and `psql`; derpy runs the server itself |
| `psycopg2-binary` (Postgres option) | LGPL-3.0-or-later | PyPI | dlt's Postgres driver. Weak copyleft: installed on your computer from PyPI, unmodified, only when you pick the option |

The downloadable zips hold this repository and a launcher script, nothing else, so they redistribute no third-party binary.

## Where things go

| | Mac and Linux | Windows |
|---|---|---|
| DERPYBase, its Python and packages | `~/.derpybase` | `%LOCALAPPDATA%\DERPYBase` |
| Your workspace: drop folder, intake plans, your store, exports, demos, your Postgres data | `~/DERPYBase` | `%USERPROFILE%\DERPYBase` |
| The `derpy` command | `~/.local/bin/derpy` (added to your PATH) | `%LOCALAPPDATA%\DERPYBase\bin\derpy.cmd` (added to your user PATH) |

Change them with `DERPY_HOME` and `DERPY_WORK` before installing (and `DERPY_BIN` on Mac and Linux). Besides these, the installer adds one PATH line (your shell's startup file on Mac and Linux, your user PATH on Windows), the shortcuts above, and the five-minute scheduled job (`derpy link-tick`, unless `DERPY_NO_SCHEDULE=1`). `derpy uninstall` removes all of it and keeps your workspace, including your database.

## Everything Home does is also a command

```
derpy                       open Derpy Home
derpy list                  what this copy can open
derpy open studio           open one piece directly
derpy rebuild pipeline      regenerate a page from its rows
derpy bring-in FILE         plan a file; nothing loads until approved
derpy approve NAME          approve every column (or: derpy approve NAME STREAM.COLUMN --meaning "...")
derpy load NAME             load the approved columns through the gate
derpy send-out xlsx         or csv, parquet, sqlite, postgres; every target read back
derpy studio                your own data as a Studio page (once Studio's generator is in your version)
derpy demo io               the whole data road
derpy demo blend            a Tableau workbook from rows (needs Postgres)
derpy postgres start        your private Postgres (stop, status, url)
derpy doctor                one line per check
derpy update                the newest DERPYBase; your workspace and database are kept
derpy uninstall             removes DERPYBase; your workspace stays (add --everything to remove it too)
```

Already run Postgres? `DERPY_PG_URL=postgresql://user:password@host:5432/db derpy` uses yours instead.

## Installer options

`curl ... | sh -s -- OPTIONS` on Mac and Linux, or `powershell -ExecutionPolicy Bypass -File install.ps1 OPTIONS` (or environment variables before `irm | iex`) on Windows:

| sh | PowerShell | Environment |
|---|---|---|
| `--yes` | `-Yes` | `DERPY_YES=1` |
| `--core` | `-Core` | `DERPY_CORE=1` |
| `--with postgres` / `--no-postgres` | `-With postgres` / `-NoPostgres` | `DERPY_WITH=postgres` |
| `--ref BRANCH` | `-Ref BRANCH` | `DERPY_REF` |
| `--source DIR` | `-Source DIR` | `DERPY_SOURCE` |
| `--no-open` | `-NoOpen` | `DERPY_NO_OPEN=1` |
| *(env only)* | *(env only)* | `DERPY_NO_SCHEDULE=1` (skip the 5-minute scheduled job) |

## How it's checked

- [`test_installer.py`](test_installer.py), standard library only: the licence gate (with GPL, ELv2, AGPL, proprietary and mismatched-licence rows that must be refused), the launcher importing only the standard library, Home's guards (no token, a cookie without the header, another host name, paths that climb out, an upload name that climbs out), the whole flow through Home's API (plan, approve with an edited meaning, load with the blank held as `HOLD-BLANK`, export read back), the private Postgres (listens on 127.0.0.1 only), and the bundles.
- [`.github/workflows/installer.yml`](../.github/workflows/installer.yml) installs for real on macOS, Ubuntu, Windows PowerShell 5.1 and PowerShell 7 (the last into a folder whose name has a space and an accent), then drives `derpy` through bring in, approve, load, every export, the private Postgres, the Tableau demo, the data road, a rebuild, the licence scan, the tests and an uninstall that must keep the workspace and the database. Another job runs the actual `curl | sh` against the branch on GitHub. A tag attaches the three zips to a release. Not covered by CI: `irm | iex` itself, the double-click launchers, and `derpy update`.
- Both installers also run the licence scan on your computer right after installing, so a package that picked up a refused licence in a new release stops the install instead of being used.

## Files

| File | What it is |
|---|---|
| [`install.sh`](install.sh), [`install.ps1`](install.ps1) | The installers: six visible steps, each with its check. If one stops, fix what it says and run it again |
| [`derpy.py`](derpy.py) | The launcher and Home's local server (standard library only) |
| [`home/index.html`](home/index.html) | Derpy Home |
| [`packages.csv`](packages.csv), [`extras.py`](extras.py) | What each option installs, and the licence gate |
| [`build_bundles.py`](build_bundles.py), [`launchers/`](launchers/) | The per-OS zips and their double-click launchers |
| [`home/derpy.svg`](home/derpy.svg) | Derpy, an original tiger drawn for DERPYBase |
