# Brain Carnival: The Little Door & Mail Slot (Prototype)

A stdlib-only, row-driven prototype answering [Will / Astra's Brain Carnival direction](../../../team/Discussions/2026-12-15-brain-carnival-portable-desktop-astra.md) on baseline `02055d5`.

## What to run or try to break

```bash
# Run the full 4-part First Team Challenge in a disposable temp folder (zero host/desktop changes)
python modules/desktop/door/door.py

# Run all 15 unit, adversarial, receipt-parity, and breaking-case checks
python modules/desktop/door/test_door.py

# Regenerate or verify the offline Home Activity prototype (Work / Watch / Play)
python modules/desktop/door/render.py --check
```

Open [`home_activity.html`](home_activity.html) locally in any browser (zero external network calls) to switch between **Work**, **Watch** (explicitly labelled headless activity), and **Play** (toggleable crew, muteable sound, reduced motion, and an external **Stop / Revoke** bar outside the stage).

## What is rows (`rows/`)

- [`profiles.csv`](rows/profiles.csv): `personal` vs `client` install defaults keeping **available at install**, **enabled on this PC**, and **authorized for this action** as three separate facts.
- [`actions.csv`](rows/actions.csv): separates container-only actions (`isolated_plan`, `isolated_export`), narrow mail-slot actions (`mail_slot_move`, `mail_slot_undo`), and explicit interactive piloting (`desktop_pilot_app`).
- [`event_kinds.csv`](rows/event_kinds.csv): authoritative states (`requested`, `granted`, `acting`, `blocked`, `completed`, `revoked`, `undone`, `undo_conflict`) kept strictly apart from `antics` (`idle`, `slapstick`).
- [`views.csv`](rows/views.csv): Work, Watch, and Play views driven from the exact same event rows.
- [`crew.csv`](rows/crew.csv): aligns Odalys (`Odalys Paperclip` -> `Odalyzard`) and Nell (`Nell Halfrest` -> `Nellgulp`) with [`modules/tabletop/rows/theme_names.csv`](../../tabletop/rows/theme_names.csv), plus Tally as the non-LLM verifier and community slots.
- [`six_files.csv`](rows/six_files.csv): the six invented messy files plus a bolted `Recycle Bin` sentinel.
- [`task_catalog.csv`](rows/task_catalog.csv): 10-task benchmark comparing inside-only (3), mail-slot (4), and interactive-pilot (3) paths.

## Known limits and the breaking case

1. **Simulated host boundary, not OS kernel enforcement yet.** `HostGate` runs in-process Python during prototype tests. In production, the mail-slot executor must run in a separate host process (e.g. the Tauri desktop shell or host `derpy` daemon) with its own OS-protected revocation file and secret key outside the container mount.
2. **Breaking case — live concurrent host mutation (`SOURCE_DRIFT_TOCTOU`).** Because the container seals each file's SHA-256 during planning, if a user or another app edits file #3 on disk after planning and before move #3 executes, the mail-slot gate refuses to move the drifted file and halts the remaining batch (2 moved, 4 unmoved). Similarly, an exclusively locked file on Windows (e.g. open in Excel) or a legacy GUI modal with no file/CLI API cannot complete through the mail slot and requires either re-planning after the file closes or an explicit `desktop_pilot_app` grant.
3. **No live desktop piloting driver.** `attempt_desktop_pilot` validates and enforces scope/expiry/app separation, but does not drive real mouse/keyboard events or hook into live OS accessibility APIs.
4. **Offline HTML replay.** `home_activity.html` embeds real receipts computed in a disposable folder; wiring it to live `derpy home` `/api/door/*` endpoints is the next integration step.

## Gamer check (`U4`)

Checked against *Little Computer People* (lived-in autonomous room), *Johnny Castaway* (ambient story that stays out of the way), *Papers, Please* (crisp badge/grant verification), *Into the Breach* (deterministic preview and safe undo telegraphing), and *Mini Metro* (visible container -> mail-slot -> folder flow lines and state at a glance).
