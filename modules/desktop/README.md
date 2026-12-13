# DERPYBase desktop apps: Studio and Derpy Desktop

One small shell, two faces. **DERPYBase Studio** is a window for Studio and your data. **Derpy Desktop** is your
own Derpy: Home, your AI helpers, your team folder and your linked computers, living in the tray. Both are
the same Rust file; what differs is rows: [`shell.csv`](shell.csv) (shared) plus
[`faces/studio.csv`](faces/studio.csv) or [`faces/derpy.csv`](faces/derpy.csv). A face row replaces a shared
row with the same kind and key. Build a face with `DERPY_FACE=derpy npx @tauri-apps/cli@2 build --config faces/derpy.conf.json`
(Studio is the default).

## Derpy Desktop (Windows and Linux)

| Where | What it does | How (rows) |
|---|---|---|
| Tray icon | stays when the window closes; left-click opens Derpy; hover shows `Derpy on <computer> · Home up · helpers claude, codex · voices on` | `window,close,,hide`; `tray,*`; `tooltip,*` |
| Team menu | Team talk (TEAM-TALK.md in a receipt window), open the team folder, Discussions, drop a request | `place,team` = config team_path, else beside the link, else `work/team` |
| Helpers menu | which helpers wake, let them wake / pause all, voices on/off and where they speak, Majordomo status | `allow,*` rows: the only derpy commands a menu may run; `gen.py` refuses install, update, publish, say, connect... |
| Instant receipts | slow shared-drive commands (`inbox`, `connected`, `voices`) open in `<100 ms` with a live timer and local cached snapshot (`BUS.md`, `link.log`, `voices.json`), then swap to live output; re-clicking focuses the running window | `cache,*` rows + `place,home` |
| First-run guide | 3 plain-English stages (`1. Private Python`, `2. DERPYBase core`, `3. Opening Derpy Home`) streamed from `desktop-setup.log`, plus 1-click `Copy setup log` on failure | `stage,*` rows in `shell.csv` |
| Computers menu | `derpy connected` | `allow,connected` |
| One copy | a second launch brings the first window back | single-instance plugin |

Every command's answer shows in a small receipt window of the app's own (green dot or red, Copy, Close,
Esc), never on Home's page. A request dropped in the team folder is talk for the agents, never an approval.

![Derpy Desktop: Team talk](shots/derpy-team-talk.png)

## DERPYBase Studio

A real app window for DERPYBase: its own icon on the taskbar, a File / View / Help menu, keyboard shortcuts,
and double-click a CSV, Excel, Parquet or Tableau file to bring it in. Everything inside the window is the
same Derpy Home and the same Studio pages the browser shows, drawn from the same rows.

![Studio in its own app window](shots/studio-in-app-window.png)

First run on a computer with nothing installed:

![Setting up DERPYBase](shots/first-run-setup.png)

## How it stays tight

- **The shell is rows.** [`shell.csv`](shell.csv) holds the name, window size, every menu item and shortcut,
  the file types, how Home starts, where downloads land, and what links do. [`gen.py`](gen.py) (stdlib) turns
  it into `src-tauri/tauri.conf.json` and `src-tauri/shell.json`; `test_gen.py` fails if they drift.
  A new menu item is a row, not code.
- **One small Rust file** (`src-tauri/src/main.rs`, ~170 lines) does only what rows can't: start or reuse
  Derpy Home, read its port and token from Home's own `config.json`, make windows, run menu actions.
- **No new door.** A double-clicked file goes through `derpy bring-in`, menus go to Home paths or one
  allow-listed Home POST (`/api/reveal`). The pages get no Tauri API (`withGlobalTauri: false`, no
  capabilities), so a page can do nothing in the app that it couldn't do in a browser tab.
- **A module, not core.** Users who like the browser lose nothing; the window needs only the normal install.

## What was tried (spike, 2026-12-08)

Built in the cloud on Linux with Tauri 2.13 (4.8 MB release binary), run under Xvfb against a real
`derpy home`:

| Check | Result |
|---|---|
| Starts Derpy Home itself when none is running, reuses one that is | works |
| Native menu bar from rows, shortcuts (Ctrl+Q, Ctrl+R, Ctrl+H, F11) | works |
| `derpy-studio sales.csv` (what a double-click does) | file planned into `intake/sales` |
| Home's "Open ↗" (target=_blank) | first try: nothing happened. Fixed with a `link,home,window` row: Home pages open as new app windows, other https links in your browser |
| Studio (8 MB page, sound, charts, adaptive UX) in an app window | full Studio, see shot above |
| Home's "See your data in Studio" (opens about:blank, then sets the address) | the shell refuses the blank window, `window.open` returns null, and Home's own fallback opens Studio on your data in the same window |
| Downloads | routed to `~/Downloads` by a `save,folder` row (not yet exercised end to end) |
| **First run, nothing installed** (fresh user folder, no `derpy`) | the window shows "Setting up DERPYBase", runs the normal `install.sh --yes --no-open` that ships inside the app, then opens Derpy Home: 25 s in the cloud with uv already present |
| First run that fails (cloud blocks astral.sh) | the window says "Setup stopped" and shows the installer's last lines (from `desktop-setup.log`); reopening picks up where it stopped |

Installers for Windows (.msi/.exe), Mac (.dmg) and Linux (.deb/.AppImage) build in
[`.github/workflows/desktop.yml`](../../.github/workflows/desktop.yml), unsigned.

## Known gaps

1. Signing: unsigned installers trigger SmartScreen / Gatekeeper warnings. Signing needs Will's accounts
   (Windows certificate or Azure Trusted Signing, Apple Developer ID). Human-only step.
2. One download, two ways (decision fork). Chosen: the app carries the normal installers (`setup,*` rows) and
   runs them on first run, so the app stays about 5 MB and redistributes no third-party binary, like the
   zips. Saved for later: bundle a uv-made Python as a sidecar (+30-40 MB) for offline installs.
3. Single instance, auto-update, tray icon and remembering window size are Tauri plugins; not added yet.
4. Real Windows and Mac runs have not happened yet (BEAST can run the .msi from the CI artifact).
