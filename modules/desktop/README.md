# DERPYBase Studio as a desktop app

A real app window for DERPYBase: its own icon on the taskbar, a File / View / Help menu, keyboard shortcuts,
and double-click a CSV, Excel, Parquet or Tableau file to bring it in. Everything inside the window is the
same Derpy Home and the same Studio pages the browser shows, drawn from the same rows.

![Studio in its own app window](shots/studio-in-app-window.png)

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
| Downloads | routed to `~/Downloads` by a `save,folder` row (not yet exercised end to end) |

Installers for Windows (.msi/.exe), Mac (.dmg) and Linux (.deb/.AppImage) build in
[`.github/workflows/desktop.yml`](../../.github/workflows/desktop.yml), unsigned.

## Known gaps

1. Home's "See your data in Studio" button opens `about:blank` first and sets its address after; the shell
   refuses `about:blank`, so that button needs Home to open the real address directly (one-line change in
   `installer/home/index.html`) or a rule for it.
2. Signing: unsigned installers trigger SmartScreen / Gatekeeper warnings. Signing needs Will's accounts
   (Windows certificate or Azure Trusted Signing, Apple Developer ID). Human-only step.
3. Bundling Python: today the app expects the normal install (`derpy` on PATH). A one-download app would
   ship the uv-made Python as a Tauri sidecar (~30-40 MB). Next fork.
4. Single instance, auto-update, tray icon and remembering window size are Tauri plugins; not added yet.
5. Real Windows and Mac runs have not happened yet (BEAST can run the .msi from the CI artifact).
